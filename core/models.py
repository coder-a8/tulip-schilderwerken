import re

from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from core.constants import (
    ICON_CHOICES,
    QUOTE_STATUSES,
    REVIEW_SOURCES,
    STATUS_CLASSES,
    WORK_AREAS_DEFAULT,
)
from core.storage import private_storage


class TimeStampedModel(models.Model):
    created_at = models.DateTimeField("aangemaakt", auto_now_add=True)
    updated_at = models.DateTimeField("bijgewerkt", auto_now=True)

    class Meta:
        abstract = True


class SiteSettings(TimeStampedModel):
    """Singleton with all editable site-wide content."""

    company_name = models.CharField("bedrijfsnaam", max_length=120, default="Tulip Schilderwerken")
    tagline = models.CharField(
        "slogan", max_length=160, default="Binnenschilderwerk & onderhoud in Groningen"
    )
    phone = models.CharField("telefoonnummer", max_length=40, default="050 - 123 4567")
    email = models.EmailField("e-mailadres", default="info@tulipschilderwerken.nl")
    whatsapp = models.CharField("WhatsApp-nummer", max_length=40, blank=True, default="06 - 12 34 56 78")
    street = models.CharField("straat & huisnummer", max_length=120, blank=True, default="Oude Boteringestraat 24")
    postal_code = models.CharField("postcode", max_length=12, blank=True, default="9712 GK")
    city = models.CharField("plaats", max_length=80, blank=True, default="Groningen")
    kvk_number = models.CharField("KvK-nummer", max_length=30, blank=True, default="01234567")
    btw_number = models.CharField("BTW-nummer", max_length=30, blank=True, default="NL001234567B01")
    opening_hours = models.TextField(
        "openingstijden",
        blank=True,
        default="Maandag t/m vrijdag: 08:00 – 17:00\nZaterdag: op afspraak",
    )

    google_rating = models.DecimalField(
        "Google-beoordeling",
        max_digits=2,
        decimal_places=1,
        default=4.9,
        validators=[MinValueValidator(0), MaxValueValidator(5)],
    )
    google_review_count = models.PositiveIntegerField("aantal Google-reviews", default=127)

    announcement_text = models.CharField(
        "aankondiging bovenin",
        max_length=220,
        blank=True,
        default="9% BTW op schilderwerk aan woningen ouder dan 2 jaar",
    )
    announcement_active = models.BooleanField("aankondiging tonen", default=True)

    hero_kicker = models.CharField(
        "hero: bovenkop", max_length=80, blank=True, default="Binnenschilderwerk in Groningen"
    )
    hero_title = models.CharField(
        "hero: kop (H1)", max_length=140, default="Binnenschilderwerk met oog voor detail"
    )
    hero_highlight = models.CharField(
        "hero: gekleurde woorden",
        max_length=80,
        blank=True,
        default="oog voor detail",
        help_text="Deze woorden krijgen de terracotta accentkleur. Laat leeg voor geen accent.",
    )
    hero_subtitle = models.TextField(
        "hero: subtekst",
        default=(
            "Van wanden en plafonds tot kozijnen, deuren en trappen. Tulip Schilderwerken "
            "zorgt voor een strakke afwerking, netjes werk en een huis waar u meteen "
            "anders binnenkomt."
        ),
    )
    hero_image = models.ImageField("hero-afbeelding", upload_to="site/hero/", blank=True)
    hero_image_alt = models.CharField(
        "hero: alternatieve tekst",
        max_length=180,
        blank=True,
        default="Lichte, pas geschilderde woonkamer met hoge ramen",
    )

    work_areas = models.TextField(
        "werkgebied (één per regel)", default=WORK_AREAS_DEFAULT
    )
    privacy_text = models.TextField("privacyverklaring", blank=True)
    terms_text = models.TextField("algemene voorwaarden", blank=True)

    class Meta:
        verbose_name = "algemene instellingen"
        verbose_name_plural = "algemene instellingen"

    def __str__(self):
        return self.company_name

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def get_solo(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj

    @property
    def phone_href(self):
        digits = re.sub(r"[^\d+]", "", self.phone or "")
        return f"tel:{digits}" if digits else ""

    @property
    def email_href(self):
        return f"mailto:{self.email}" if self.email else ""

    @property
    def whatsapp_url(self):
        digits = re.sub(r"\D", "", self.whatsapp or "")
        if not digits:
            return ""
        if digits.startswith("00"):
            digits = digits[2:]
        elif digits.startswith("0"):
            digits = "31" + digits[1:]
        elif not digits.startswith("31"):
            digits = "31" + digits
        return f"https://wa.me/{digits}"

    @property
    def whatsapp_display(self):
        return self.whatsapp or self.phone

    @property
    def rating_display(self):
        return str(self.google_rating).replace(".", ",")

    @property
    def work_area_list(self):
        return [line.strip() for line in (self.work_areas or "").splitlines() if line.strip()]

    @property
    def address_display(self):
        parts = [self.street, f"{self.postal_code} {self.city}".strip()]
        return ", ".join(part for part in parts if part)

    @property
    def full_address(self):
        return self.address_display

    @property
    def maps_url(self):
        query = f"{self.street}, {self.postal_code} {self.city}".strip(", ")
        return "https://www.google.com/maps/search/?api=1&query=" + re.sub(r"\s+", "+", query)


class Offer(TimeStampedModel):
    title = models.CharField("titel", max_length=140)
    description = models.TextField("omschrijving")
    badge = models.CharField("label", max_length=40, blank=True, default="9% BTW")
    valid_until = models.DateField("geldig tot", null=True, blank=True)
    image = models.ImageField("afbeelding", upload_to="site/offers/", blank=True)
    image_alt = models.CharField("alternatieve tekst", max_length=150, blank=True)
    is_active = models.BooleanField("actief", default=True)
    sort_order = models.PositiveIntegerField("volgorde", default=0)

    class Meta:
        ordering = ("sort_order", "pk")
        verbose_name = "aanbieding"
        verbose_name_plural = "aanbiedingen"

    def __str__(self):
        return self.title

    @property
    def is_current(self):
        if not self.is_active:
            return False
        return self.valid_until is None or self.valid_until >= timezone.localdate()


class Service(TimeStampedModel):
    title = models.CharField("titel", max_length=120)
    description = models.TextField("omschrijving")
    features = models.TextField(
        "kenmerken (één per regel)",
        help_text="Elke regel wordt een vinkje in de lijst.",
    )
    icon = models.CharField("icoon", max_length=20, choices=ICON_CHOICES, default="walls")
    is_active = models.BooleanField("actief", default=True)
    sort_order = models.PositiveIntegerField("volgorde", default=0)

    class Meta:
        ordering = ("sort_order", "pk")
        verbose_name = "dienst"
        verbose_name_plural = "diensten"

    def __str__(self):
        return self.title

    @property
    def feature_list(self):
        return [line.strip() for line in (self.features or "").splitlines() if line.strip()]


class Project(TimeStampedModel):
    title = models.CharField("titel", max_length=140)
    location = models.CharField("buurt / plaats", max_length=80, default="Groningen")
    description = models.TextField("omschrijving")
    is_active = models.BooleanField("tonen op site", default=True)
    sort_order = models.PositiveIntegerField("volgorde", default=0)

    class Meta:
        ordering = ("sort_order", "pk")
        verbose_name = "project"
        verbose_name_plural = "projecten"

    def __str__(self):
        return f"{self.title} ({self.location})"

    @property
    def cover(self):
        return self.images.first()

    @property
    def cover_image(self):
        image = self.cover
        return image.image if image else None

    @property
    def cover_alt(self):
        image = self.cover
        if not image:
            return self.title
        return image.alt_text or self.title

    def get_absolute_url(self):
        return reverse("project_update", args=[self.pk])


class ProjectImage(models.Model):
    project = models.ForeignKey(
        Project, on_delete=models.CASCADE, related_name="images", verbose_name="project"
    )
    image = models.ImageField("afbeelding", upload_to="site/projects/")
    alt_text = models.CharField("alternatieve tekst", max_length=160, blank=True)
    sort_order = models.PositiveIntegerField("volgorde", default=0)

    class Meta:
        ordering = ("sort_order", "pk")
        verbose_name = "projectfoto"
        verbose_name_plural = "projectfoto's"

    def __str__(self):
        return self.alt_text or f"Foto {self.pk}"


class Review(TimeStampedModel):
    name = models.CharField("naam klant", max_length=100)
    location = models.CharField("buurt / plaats", max_length=80, default="Groningen")
    rating = models.PositiveSmallIntegerField(
        "beoordeling",
        default=5,
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        choices=[(i, f"{i} sterren") for i in range(1, 6)],
    )
    text = models.TextField("review")
    source = models.CharField("bron", max_length=20, choices=REVIEW_SOURCES, default="Google")
    is_published = models.BooleanField("gepubliceerd", default=True)
    sort_order = models.PositiveIntegerField("volgorde", default=0)

    class Meta:
        ordering = ("sort_order", "pk")
        verbose_name = "review"
        verbose_name_plural = "reviews"

    def __str__(self):
        return f"{self.name} – {self.rating} sterren"

    @property
    def initials(self):
        parts = [part for part in self.name.split() if part]
        return "".join(part[0] for part in parts[:2]).upper()


class FAQ(TimeStampedModel):
    question = models.CharField("vraag", max_length=220)
    answer = models.TextField("antwoord")
    is_active = models.BooleanField("tonen", default=True)
    sort_order = models.PositiveIntegerField("volgorde", default=0)

    class Meta:
        ordering = ("sort_order", "pk")
        verbose_name = "veelgestelde vraag"
        verbose_name_plural = "veelgestelde vragen"

    def __str__(self):
        return self.question


class QuoteRequest(TimeStampedModel):
    class Status(models.TextChoices):
        NEW = "nieuw", _("Nieuw")
        IN_PROGRESS = "behandeling", _("In behandeling")
        QUOTE_SENT = "offerte_verstuurd", _("Offerte verstuurd")
        DONE = "afgerond", _("Afgerond")

    name = models.CharField("naam", max_length=120)
    phone = models.CharField("telefoonnummer", max_length=40)
    email = models.EmailField("e-mailadres")
    postal_code = models.CharField("postcode", max_length=12)
    house_number = models.CharField("huisnummer", max_length=12)
    service_type = models.CharField("type schilderwerk", max_length=20, blank=True)
    message = models.TextField("toelichting", blank=True)
    consent = models.BooleanField("privacyverklaring geaccepteerd", default=False)
    consent_at = models.DateTimeField("toestemming op", null=True, blank=True)
    ip_address = models.GenericIPAddressField("IP-adres", null=True, blank=True)
    status = models.CharField(
        "status", max_length=30, choices=Status.choices, default=Status.NEW
    )
    internal_note = models.TextField("interne notitie", blank=True)

    class Meta:
        ordering = ("-created_at",)
        verbose_name = "offerteaanvraag"
        verbose_name_plural = "offerteaanvragen"

    def __str__(self):
        return f"{self.name} – {self.postal_code}"

    @property
    def status_class(self):
        return STATUS_CLASSES.get(self.status, "bg-slate-100 text-slate-700 ring-slate-200")

    @property
    def service_type_label(self):
        from core.constants import SERVICE_TYPES

        return dict(SERVICE_TYPES).get(self.service_type, self.service_type or "Niet opgegeven")

    @property
    def address_display(self):
        return f"{self.postal_code} {self.house_number}".strip()

    @property
    def photo_count(self):
        return self.photos.count()


class QuotePhoto(models.Model):
    quote = models.ForeignKey(
        QuoteRequest,
        on_delete=models.CASCADE,
        related_name="photos",
        verbose_name="offerteaanvraag",
    )
    image = models.FileField("foto", upload_to="leads/%Y/%m/", storage=private_storage)
    thumb = models.CharField("miniatuur", max_length=255, blank=True)
    original_name = models.CharField("oorspronkelijke naam", max_length=180, blank=True)
    created_at = models.DateTimeField("geüpload", auto_now_add=True)

    class Meta:
        ordering = ("pk",)
        verbose_name = "klantfoto"
        verbose_name_plural = "klantfoto's"

    def __str__(self):
        return self.original_name or f"Foto {self.pk}"
