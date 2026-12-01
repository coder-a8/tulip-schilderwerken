from django.contrib import messages
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import UploadedFile
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.utils.text import slugify
from django.views.decorators.http import require_POST
from django.views.generic import CreateView, DeleteView, ListView, UpdateView

from core.images import save_public_image, validate_image_upload
from core.models import FAQ, Offer, Project, ProjectImage, Review, Service
from dashboard.decorators import staff_required
from dashboard.forms import FAQForm, OfferForm, ProjectForm, ReviewForm, ServiceForm
from dashboard.utils import (
    DashboardContextMixin,
    StaffRequiredMixin,
    move_ordered,
    next_sort_order,
)


class ContentListMixin(StaffRequiredMixin, DashboardContextMixin):
    paginate_by = 50
    nav_active = ""


class ContentFormMixin(StaffRequiredMixin, DashboardContextMixin):
    success_url_name = ""
    success_message = "Opgeslagen."

    def get_success_url(self):
        return reverse(self.success_url_name)

    def add_success_message(self):
        messages.success(self.request, self.success_message)


class PublicImageFormMixin(ContentFormMixin):
    image_field = "image"
    image_folder = "site/content"
    image_label = "afbeelding"

    def form_valid(self, form):
        obj = form.save(commit=False)
        upload = form.cleaned_data.get(self.image_field)
        if isinstance(upload, UploadedFile):
            label = getattr(obj, "title", "") or self.image_label
            setattr(
                obj,
                self.image_field,
                save_public_image(upload, self.image_folder, label),
            )
        obj.save()
        self.object = obj
        form.save_m2m()
        self.add_success_message()
        return redirect(self.get_success_url())


class ContentDeleteView(StaffRequiredMixin, DashboardContextMixin, DeleteView):
    template_name = "dashboard/confirm_delete.html"
    nav_active = ""
    delete_message = "Het item is verwijderd."

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["cancel_url"] = self.get_success_url()
        context["delete_message"] = self.delete_message
        return context

    def form_valid(self, form):
        messages.success(self.request, self.delete_message)
        return super().form_valid(form)


# ---------------------------------------------------------------- offers
class OfferListView(ContentListMixin, ListView):
    model = Offer
    template_name = "dashboard/offers/list.html"
    context_object_name = "offers"
    nav_active = "offers"


class OfferCreateView(PublicImageFormMixin, CreateView):
    model = Offer
    form_class = OfferForm
    template_name = "dashboard/form_page.html"
    success_url_name = "offer_list"
    image_folder = "site/offers"
    form_title = "Nieuwe aanbieding"
    form_subtitle = "Maak een actie of voordeel aan dat op de website verschijnt."
    cancel_url_name = "offer_list"
    nav_active = "offers"
    success_message = "De aanbieding is toegevoegd."
    submit_label = "Aanbieding opslaan"


class OfferUpdateView(PublicImageFormMixin, UpdateView):
    model = Offer
    form_class = OfferForm
    template_name = "dashboard/form_page.html"
    success_url_name = "offer_list"
    image_folder = "site/offers"
    form_title = "Aanbieding bewerken"
    form_subtitle = "Pas de inhoud, geldigheid of zichtbaarheid aan."
    cancel_url_name = "offer_list"
    nav_active = "offers"
    success_message = "De aanbieding is bijgewerkt."
    submit_label = "Wijzigingen opslaan"


class OfferDeleteView(ContentDeleteView):
    model = Offer
    success_url = None
    nav_active = "offers"
    delete_message = "De aanbieding is verwijderd."

    def get_success_url(self):
        return reverse("offer_list")


@staff_required
@require_POST
def offer_toggle(request, pk):
    offer = get_object_or_404(Offer, pk=pk)
    offer.is_active = not offer.is_active
    offer.save(update_fields=["is_active", "updated_at"])
    messages.success(
        request,
        f"‘{offer.title}’ is nu {'actief' if offer.is_active else 'inactief'}.",
    )
    return redirect("offer_list")


@staff_required
@require_POST
def offer_move(request, pk, direction):
    if move_ordered(Offer.objects.all(), pk, direction):
        messages.success(request, "De volgorde is aangepast.")
    return redirect("offer_list")


# ---------------------------------------------------------------- services
class ServiceListView(ContentListMixin, ListView):
    model = Service
    template_name = "dashboard/services/list.html"
    context_object_name = "services"
    nav_active = "services"


class ServiceCreateView(ContentFormMixin, CreateView):
    model = Service
    form_class = ServiceForm
    template_name = "dashboard/form_page.html"
    success_url_name = "service_list"
    form_title = "Nieuwe dienst"
    form_subtitle = "Voeg een dienst toe aan het dienstenoverzicht."
    cancel_url_name = "service_list"
    nav_active = "services"
    success_message = "De dienst is toegevoegd."
    submit_label = "Dienst opslaan"

    def form_valid(self, form):
        response = super().form_valid(form)
        self.add_success_message()
        return response


class ServiceUpdateView(ContentFormMixin, UpdateView):
    model = Service
    form_class = ServiceForm
    template_name = "dashboard/form_page.html"
    success_url_name = "service_list"
    form_title = "Dienst bewerken"
    form_subtitle = "Pas de titel, omschrijving of kenmerken aan."
    cancel_url_name = "service_list"
    nav_active = "services"
    success_message = "De dienst is bijgewerkt."
    submit_label = "Wijzigingen opslaan"

    def form_valid(self, form):
        response = super().form_valid(form)
        self.add_success_message()
        return response


class ServiceDeleteView(ContentDeleteView):
    model = Service
    nav_active = "services"
    delete_message = "De dienst is verwijderd."

    def get_success_url(self):
        return reverse("service_list")


@staff_required
@require_POST
def service_toggle(request, pk):
    service = get_object_or_404(Service, pk=pk)
    service.is_active = not service.is_active
    service.save(update_fields=["is_active", "updated_at"])
    messages.success(
        request,
        f"‘{service.title}’ is nu {'zichtbaar' if service.is_active else 'verborgen'}.",
    )
    return redirect("service_list")


@staff_required
@require_POST
def service_move(request, pk, direction):
    if move_ordered(Service.objects.all(), pk, direction):
        messages.success(request, "De volgorde is aangepast.")
    return redirect("service_list")


# ---------------------------------------------------------------- projects
def _project_success_url(view):
    return reverse("project_update", args=[view.object.pk])


class ProjectListView(ContentListMixin, ListView):
    model = Project
    template_name = "dashboard/projects/list.html"
    context_object_name = "projects"
    nav_active = "projects"

    def get_queryset(self):
        return Project.objects.prefetch_related("images")


class ProjectCreateView(ContentFormMixin, CreateView):
    model = Project
    form_class = ProjectForm
    template_name = "dashboard/projects/form.html"
    form_title = "Nieuw project"
    form_subtitle = "Voeg een afgerond project toe met foto's uit de praktijk."
    cancel_url_name = "project_list"
    nav_active = "projects"
    success_message = "Het project is toegevoegd."
    submit_label = "Project opslaan"

    def get_success_url(self):
        return reverse("project_update", args=[self.object.pk])

    def form_valid(self, form):
        response = super().form_valid(form)
        self.add_success_message()
        _save_project_images(self.request, self.object)
        return response


class ProjectUpdateView(ContentFormMixin, UpdateView):
    model = Project
    form_class = ProjectForm
    template_name = "dashboard/projects/form.html"
    form_title = "Project bewerken"
    form_subtitle = "Beheer de projectgegevens en foto's."
    cancel_url_name = "project_list"
    nav_active = "projects"
    success_message = "Het project is bijgewerkt."
    submit_label = "Wijzigingen opslaan"

    def get_success_url(self):
        return reverse("project_update", args=[self.object.pk])

    def form_valid(self, form):
        response = super().form_valid(form)
        self.add_success_message()
        _save_project_images(self.request, self.object)
        return response

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["photos"] = self.object.images.all()
        return context


class ProjectDeleteView(ContentDeleteView):
    model = Project
    nav_active = "projects"
    delete_message = "Het project en de bijbehorende foto's zijn verwijderd."

    def get_success_url(self):
        return reverse("project_list")


def _save_project_images(request, project):
    files = request.FILES.getlist("new_images")
    if not files:
        return
    if len(files) > 8:
        messages.warning(
            request, "U kunt maximaal 8 foto's per keer toevoegen. De eerste 8 zijn geüpload."
        )
        files = files[:8]
    order = next_sort_order(ProjectImage, project=project)
    saved = 0
    for upload in files:
        try:
            validate_image_upload(upload)
            name = save_public_image(
                upload, "site/projects", slugify(project.title) or "project"
            )
        except ValidationError as exc:
            messages.error(request, f"‘{upload.name}’: {exc.messages[0]}")
            continue
        ProjectImage.objects.create(
            project=project,
            image=name,
            alt_text=project.title,
            sort_order=order + saved * 10,
        )
        saved += 1
    if saved:
        messages.success(request, f"{saved} foto('s) toegevoegd aan het project.")


@staff_required
@require_POST
def project_toggle(request, pk):
    project = get_object_or_404(Project, pk=pk)
    project.is_active = not project.is_active
    project.save(update_fields=["is_active", "updated_at"])
    messages.success(
        request,
        f"‘{project.title}’ is nu {'zichtbaar' if project.is_active else 'verborgen'}.",
    )
    return redirect("project_list")


@staff_required
@require_POST
def project_move(request, pk, direction):
    if move_ordered(Project.objects.all(), pk, direction):
        messages.success(request, "De volgorde is aangepast.")
    return redirect("project_list")


@staff_required
@require_POST
def project_photos_add(request, pk):
    project = get_object_or_404(Project, pk=pk)
    _save_project_images(request, project)
    return redirect("project_update", pk=project.pk)


@staff_required
@require_POST
def project_photo_delete(request, pk, photo_pk):
    photo = get_object_or_404(ProjectImage, pk=photo_pk, project_id=pk)
    project_id = photo.project_id
    photo.delete()
    messages.success(request, "De foto is verwijderd.")
    return redirect("project_update", pk=project_id)


@staff_required
@require_POST
def project_photo_move(request, pk, photo_pk, direction):
    try:
        moved = move_ordered(
            ProjectImage.objects.filter(project_id=pk), photo_pk, direction
        )
    except Http404:
        moved = False
    if moved:
        messages.success(request, "De fotovolgorde is aangepast.")
    return redirect("project_update", pk=pk)


# ---------------------------------------------------------------- reviews
class ReviewListView(ContentListMixin, ListView):
    model = Review
    template_name = "dashboard/reviews/list.html"
    context_object_name = "reviews"
    nav_active = "reviews"


class ReviewCreateView(ContentFormMixin, CreateView):
    model = Review
    form_class = ReviewForm
    template_name = "dashboard/form_page.html"
    success_url_name = "review_list"
    form_title = "Nieuwe review"
    form_subtitle = "Voeg een klantreview toe aan de website."
    cancel_url_name = "review_list"
    nav_active = "reviews"
    success_message = "De review is toegevoegd."
    submit_label = "Review opslaan"

    def form_valid(self, form):
        response = super().form_valid(form)
        self.add_success_message()
        return response


class ReviewUpdateView(ContentFormMixin, UpdateView):
    model = Review
    form_class = ReviewForm
    template_name = "dashboard/form_page.html"
    success_url_name = "review_list"
    form_title = "Review bewerken"
    form_subtitle = "Pas de tekst, beoordeling of publicatie aan."
    cancel_url_name = "review_list"
    nav_active = "reviews"
    success_message = "De review is bijgewerkt."
    submit_label = "Wijzigingen opslaan"

    def form_valid(self, form):
        response = super().form_valid(form)
        self.add_success_message()
        return response


class ReviewDeleteView(ContentDeleteView):
    model = Review
    nav_active = "reviews"
    delete_message = "De review is verwijderd."

    def get_success_url(self):
        return reverse("review_list")


@staff_required
@require_POST
def review_toggle(request, pk):
    review = get_object_or_404(Review, pk=pk)
    review.is_published = not review.is_published
    review.save(update_fields=["is_published", "updated_at"])
    messages.success(
        request,
        f"De review van {review.name} is nu "
        f"{'gepubliceerd' if review.is_published else 'verborgen'}.",
    )
    return redirect("review_list")


@staff_required
@require_POST
def review_move(request, pk, direction):
    if move_ordered(Review.objects.all(), pk, direction):
        messages.success(request, "De volgorde is aangepast.")
    return redirect("review_list")


# ---------------------------------------------------------------- FAQ
class FAQListView(ContentListMixin, ListView):
    model = FAQ
    template_name = "dashboard/faqs/list.html"
    context_object_name = "faqs"
    nav_active = "faqs"


class FAQCreateView(ContentFormMixin, CreateView):
    model = FAQ
    form_class = FAQForm
    template_name = "dashboard/form_page.html"
    success_url_name = "faq_list"
    form_title = "Nieuwe veelgestelde vraag"
    form_subtitle = "Voeg een vraag en antwoord toe aan de FAQ."
    cancel_url_name = "faq_list"
    nav_active = "faqs"
    success_message = "De vraag is toegevoegd."
    submit_label = "Vraag opslaan"

    def form_valid(self, form):
        response = super().form_valid(form)
        self.add_success_message()
        return response


class FAQUpdateView(ContentFormMixin, UpdateView):
    model = FAQ
    form_class = FAQForm
    template_name = "dashboard/form_page.html"
    success_url_name = "faq_list"
    form_title = "Vraag bewerken"
    form_subtitle = "Pas de vraag of het antwoord aan."
    cancel_url_name = "faq_list"
    nav_active = "faqs"
    success_message = "De vraag is bijgewerkt."
    submit_label = "Wijzigingen opslaan"

    def form_valid(self, form):
        response = super().form_valid(form)
        self.add_success_message()
        return response


class FAQDeleteView(ContentDeleteView):
    model = FAQ
    nav_active = "faqs"
    delete_message = "De vraag is verwijderd."

    def get_success_url(self):
        return reverse("faq_list")


@staff_required
@require_POST
def faq_toggle(request, pk):
    faq = get_object_or_404(FAQ, pk=pk)
    faq.is_active = not faq.is_active
    faq.save(update_fields=["is_active", "updated_at"])
    messages.success(
        request,
        f"De vraag is nu {'zichtbaar' if faq.is_active else 'verborgen'}.",
    )
    return redirect("faq_list")


@staff_required
@require_POST
def faq_move(request, pk, direction):
    if move_ordered(FAQ.objects.all(), pk, direction):
        messages.success(request, "De volgorde is aangepast.")
    return redirect("faq_list")
