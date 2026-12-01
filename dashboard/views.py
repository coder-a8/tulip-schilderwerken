import os

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.db.models import Count, Q
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from core.images import save_public_image
from core.models import (
    FAQ,
    Offer,
    Project,
    QuotePhoto,
    QuoteRequest,
    Review,
    Service,
    SiteSettings,
)
from core.storage import private_storage
from dashboard.decorators import staff_required
from dashboard.forms import LeadStatusForm, SiteSettingsForm


@staff_required
def overview(request):
    today = timezone.localdate()
    status_counts = {
        value: QuoteRequest.objects.filter(status=value).count()
        for value, _label in QuoteRequest.Status.choices
    }
    latest = QuoteRequest.objects.all()[:6]
    month_count = QuoteRequest.objects.filter(
        created_at__year=today.year, created_at__month=today.month
    ).count()
    context = {
        "nav_active": "overview",
        "status_counts": status_counts,
        "total_leads": sum(status_counts.values()),
        "month_count": month_count,
        "latest_leads": latest,
        "active_offers": Offer.objects.filter(is_active=True).filter(
            Q(valid_until__isnull=True) | Q(valid_until__gte=today)
        ).count(),
        "service_count": Service.objects.filter(is_active=True).count(),
        "project_count": Project.objects.filter(is_active=True).count(),
        "review_count": Review.objects.filter(is_published=True).count(),
        "faq_count": FAQ.objects.filter(is_active=True).count(),
        "offers": Offer.objects.all()[:3],
    }
    return render(request, "dashboard/overview.html", context)


@staff_required
def lead_list(request):
    qs = QuoteRequest.objects.all()
    status = request.GET.get("status", "").strip()
    search = request.GET.get("q", "").strip()
    valid_statuses = {value for value, _label in QuoteRequest.Status.choices}
    if status in valid_statuses:
        qs = qs.filter(status=status)
    else:
        status = ""
    if search:
        qs = qs.filter(
            Q(name__icontains=search)
            | Q(email__icontains=search)
            | Q(phone__icontains=search)
            | Q(postal_code__icontains=search)
            | Q(house_number__icontains=search)
            | Q(message__icontains=search)
        )
    status_counts = {
        value: QuoteRequest.objects.filter(status=value).count()
        for value, _label in QuoteRequest.Status.choices
    }
    context = {
        "nav_active": "leads",
        "leads": qs,
        "status_counts": status_counts,
        "total_count": sum(status_counts.values()),
        "active_status": status,
        "search_query": search,
    }
    return render(request, "dashboard/leads/list.html", context)


@staff_required
def lead_detail(request, pk):
    lead = get_object_or_404(QuoteRequest.objects.prefetch_related("photos"), pk=pk)
    if request.method == "POST":
        form = LeadStatusForm(request.POST, instance=lead)
        if form.is_valid():
            form.save()
            messages.success(request, f"Aanvraag van {lead.name} is bijgewerkt.")
            return redirect("lead_detail", pk=lead.pk)
        messages.error(request, "Controleer de gemarkeerde velden.")
    else:
        form = LeadStatusForm(instance=lead)
    return render(
        request,
        "dashboard/leads/detail.html",
        {
            "nav_active": "leads",
            "lead": lead,
            "form": form,
            "photos": lead.photos.all(),
        },
    )


@staff_required
def lead_photo(request, pk, photo_pk):
    photo = get_object_or_404(QuotePhoto, pk=photo_pk, quote_id=pk)
    thumb = request.GET.get("thumb") == "1"
    download = request.GET.get("download") == "1"
    name = photo.thumb if thumb and photo.thumb else photo.image.name
    storage = private_storage()
    try:
        handle = storage.open(name, "rb")
    except (FileNotFoundError, OSError):
        raise Http404("Foto niet gevonden.")
    filename = (
        f"foto-{photo.quote.postal_code.replace(' ', '-')}-{photo.pk}.webp"
        if download
        else None
    )
    response = FileResponse(
        handle,
        content_type="image/webp",
        as_attachment=download,
        filename=filename,
    )
    response["Cache-Control"] = "private, max-age=3600"
    return response


@staff_required
def site_settings_view(request):
    site = SiteSettings.get_solo()
    if request.method == "POST":
        form = SiteSettingsForm(request.POST, request.FILES, instance=site)
        if form.is_valid():
            obj = form.save(commit=False)
            uploaded = form.cleaned_data.get("hero_image")
            if uploaded and hasattr(uploaded, "read"):
                try:
                    obj.hero_image = save_public_image(uploaded, "site/hero", "hero")
                except ValidationError as exc:
                    form.add_error("hero_image", exc)
                    messages.error(request, "De hero-afbeelding kon niet worden verwerkt.")
                    return render(
                        request,
                        "dashboard/settings.html",
                        {"nav_active": "settings", "form": form},
                    )
            obj.save()
            messages.success(request, "De instellingen zijn opgeslagen.")
            return redirect("settings")
        messages.error(request, "Controleer de gemarkeerde velden.")
    else:
        form = SiteSettingsForm(instance=site)
    return render(
        request,
        "dashboard/settings.html",
        {"nav_active": "settings", "form": form},
    )


@login_required
def download_lead_photo(request, pk, photo_pk):
    if not request.user.is_staff:
        raise PermissionDenied
    return lead_photo(request, pk, photo_pk)
