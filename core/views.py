import json
from datetime import date

from django.conf import settings
from django.contrib import messages
from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.templatetags.static import static
from django.utils import timezone
from django.utils.safestring import mark_safe

from core.constants import PROCESS_STEPS, VALUE_PROPS
from core.forms import QuoteForm
from core.mail import notify_new_quote
from core.models import FAQ, Offer, Project, Review, Service, SiteSettings


def _client_ip(request):
    return request.META.get("REMOTE_ADDR") or None


def healthz(request):
    """Lichtgewicht healthcheck voor Render en uptime-monitors."""
    return HttpResponse("ok", content_type="text/plain")


def _absolute(path):
    if not path:
        return ""
    if path.startswith(("http://", "https://")):
        return path
    return f"{settings.SITE_URL}{path}"


def _json_ld(data):
    payload = json.dumps(data, ensure_ascii=False)
    # Prevent an accidental </script> break-out while keeping valid JSON.
    payload = payload.replace("<", "\\u003C").replace(">", "\\u003E")
    return mark_safe(payload)


def _schema(site, services):
    hero_url = _absolute(site.hero_image.url) if site.hero_image else ""
    schema = {
        "@context": "https://schema.org",
        "@type": "HousePainter",
        "@id": f"{settings.SITE_URL}/#organisatie",
        "name": site.company_name,
        "description": site.tagline,
        "url": settings.SITE_URL,
        "telephone": site.phone,
        "email": site.email,
        "priceRange": "€€",
        "image": [hero_url] if hero_url else [],
        "logo": _absolute(static("img/favicon.svg")),
        "address": {
            "@type": "PostalAddress",
            "streetAddress": site.street,
            "postalCode": site.postal_code,
            "addressLocality": site.city,
            "addressRegion": "Groningen",
            "addressCountry": "NL",
        },
        "geo": {"@type": "GeoCoordinates", "latitude": 53.2194, "longitude": 6.5665},
        "areaServed": [
            {"@type": "Place", "name": area} for area in site.work_area_list
        ],
        "openingHoursSpecification": [
            {
                "@type": "OpeningHoursSpecification",
                "dayOfWeek": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"],
                "opens": "08:00",
                "closes": "17:00",
            }
        ],
        "knowsAbout": [service.title for service in services],
    }
    if site.google_review_count:
        schema["aggregateRating"] = {
            "@type": "AggregateRating",
            "ratingValue": str(site.google_rating),
            "reviewCount": site.google_review_count,
            "bestRating": "5",
            "worstRating": "1",
        }
    return schema


def home(request):
    site = SiteSettings.get_solo()
    if request.method == "POST":
        form = QuoteForm(request.POST, request.FILES)
        if form.is_valid():
            quote = form.save(ip_address=_client_ip(request))
            notify_new_quote(quote)
            messages.success(
                request,
                "Bedankt! Uw aanvraag is goed ontvangen. We nemen binnen één werkdag contact met u op.",
            )
            return redirect("thank_you")
        messages.error(
            request,
            "Er ging iets mis bij het versturen. Controleer de gemarkeerde velden hieronder.",
        )
    else:
        form = QuoteForm()

    today = timezone.localdate()
    offers = (
        Offer.objects.filter(is_active=True)
        .filter(Q(valid_until__isnull=True) | Q(valid_until__gte=today))
        .order_by("sort_order", "pk")
    )
    services = Service.objects.filter(is_active=True).order_by("sort_order", "pk")
    projects = (
        Project.objects.filter(is_active=True)
        .prefetch_related("images")
        .order_by("sort_order", "pk")
    )
    reviews = Review.objects.filter(is_published=True).order_by("sort_order", "pk")
    faqs = FAQ.objects.filter(is_active=True).order_by("sort_order", "pk")

    context = {
        "form": form,
        "offers": offers,
        "services": services,
        "projects": projects,
        "reviews": reviews,
        "faqs": faqs,
        "value_props": VALUE_PROPS,
        "process_steps": PROCESS_STEPS,
        "json_ld": _json_ld(_schema(site, services)),
        "page_title": "Binnenschilderwerk in Groningen | Tulip Schilderwerken",
        "meta_description": (
            "Tulip Schilderwerken verzorgt binnenschilderwerk en onderhoud in Groningen. "
            "Ervaren vakmensen, 9% BTW op arbeidsloon, garantie en een offerte binnen 24 uur."
        ),
        "canonical": f"{settings.SITE_URL}/",
    }
    return render(request, "pages/home.html", context)


def thank_you(request):
    return render(
        request,
        "pages/thank_you.html",
        {
            "page_title": "Bedankt voor uw aanvraag | Tulip Schilderwerken",
            "meta_description": "Uw offerteaanvraag is ontvangen door Tulip Schilderwerken.",
            "canonical": f"{settings.SITE_URL}/bedankt/",
            "robots_noindex": True,
        },
    )


def privacy(request):
    return render(
        request,
        "pages/privacy.html",
        {
            "page_title": "Privacyverklaring | Tulip Schilderwerken",
            "meta_description": "Lees hoe Tulip Schilderwerken omgaat met uw persoonsgegevens.",
            "canonical": f"{settings.SITE_URL}/privacyverklaring/",
        },
    )


def terms(request):
    return render(
        request,
        "pages/terms.html",
        {
            "page_title": "Algemene voorwaarden | Tulip Schilderwerken",
            "meta_description": "De algemene voorwaarden van Tulip Schilderwerken.",
            "canonical": f"{settings.SITE_URL}/algemene-voorwaarden/",
        },
    )


def robots(request):
    lines = [
        "User-agent: *",
        "Disallow: /dashboard/",
        "Disallow: /login/",
        "Allow: /",
        "",
        f"Sitemap: {settings.SITE_URL}/sitemap.xml",
    ]
    return HttpResponse("\n".join(lines), content_type="text/plain; charset=utf-8")


def sitemap(request):
    today = date.today().isoformat()
    urls = [
        (f"{settings.SITE_URL}/", "1.0", "weekly"),
        (f"{settings.SITE_URL}/privacyverklaring/", "0.3", "yearly"),
        (f"{settings.SITE_URL}/algemene-voorwaarden/", "0.3", "yearly"),
    ]
    entries = "".join(
        f"<url><loc>{loc}</loc><lastmod>{today}</lastmod>"
        f"<changefreq>{freq}</changefreq><priority>{priority}</priority></url>"
        for loc, priority, freq in urls
    )
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        f"{entries}</urlset>"
    )
    return HttpResponse(xml, content_type="application/xml")
