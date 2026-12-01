import io
import shutil
import tempfile
import time
from pathlib import Path

from django.conf import settings
from django.core import signing
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from core.forms import FORM_TOKEN_SALT, QuoteForm
from core.models import FAQ, Offer, Project, ProjectImage, QuoteRequest, Review, Service, SiteSettings


def image_upload(name="foto.jpg", size=(500, 400)):
    buffer = io.BytesIO()
    Image.new("RGB", size, (200, 180, 160)).save(buffer, format="JPEG")
    buffer.seek(0)
    return SimpleUploadedFile(name, buffer.read(), content_type="image/jpeg")


def valid_form_data(**overrides):
    data = {
        "name": "Test Klant",
        "phone": "06 12345678",
        "email": "test@example.nl",
        "postal_code": "9711 AB",
        "house_number": "12A",
        "service_type": "binnen",
        "message": "Graag de woonkamer schilderen.",
        "consent": "on",
        "form_token": signing.dumps(int(time.time()) - 10, salt=FORM_TOKEN_SALT),
        "website": "",
    }
    data.update(overrides)
    return data


class TempMediaMixin:
    @classmethod
    def setUpClass(cls):
        cls._media_root = tempfile.mkdtemp(prefix="tulip-media-")
        cls._private_root = tempfile.mkdtemp(prefix="tulip-private-")
        cls._override = override_settings(
            MEDIA_ROOT=cls._media_root, PRIVATE_MEDIA_ROOT=cls._private_root
        )
        cls._override.enable()
        super().setUpClass()

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        cls._override.disable()
        shutil.rmtree(cls._media_root, ignore_errors=True)
        shutil.rmtree(cls._private_root, ignore_errors=True)


class SiteSettingsTests(TestCase):
    def test_singleton_always_pk_one(self):
        first = SiteSettings.get_solo()
        second = SiteSettings.get_solo()
        self.assertEqual(first.pk, 1)
        self.assertEqual(second.pk, 1)
        self.assertEqual(SiteSettings.objects.count(), 1)

    def test_whatsapp_url_is_normalised(self):
        site = SiteSettings.get_solo()
        site.whatsapp = "06 - 12 34 56 78"
        self.assertEqual(site.whatsapp_url, "https://wa.me/31612345678")
        site.whatsapp = "+31 6 12345678"
        self.assertEqual(site.whatsapp_url, "https://wa.me/31612345678")


class HomePageTests(TempMediaMixin, TestCase):
    @classmethod
    def setUpTestData(cls):
        site = SiteSettings.get_solo()
        site.phone = "050 - 123 4567"
        site.save()
        Offer.objects.create(title="Testaanbieding", description="Voordeel", badge="9% BTW")
        Service.objects.create(
            title="Wanden & plafonds", description="Strak werk", features="Regel een\nRegel twee"
        )
        project = Project.objects.create(title="Project", location="Helpman", description="Mooi werk")
        ProjectImage.objects.create(project=project, image="site/projects/test.webp")
        Review.objects.create(name="Sanne", location="Groningen", text="Top werk", rating=5)
        FAQ.objects.create(question="Vraag?", answer="Antwoord.")

    def test_home_page_renders_dutch_content_and_schema(self):
        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Binnenschilderwerk met")
        self.assertContains(response, "oog voor detail")
        self.assertContains(response, "Gratis offerte")
        self.assertContains(response, "application/ld+json")
        self.assertContains(response, '"@type": "HousePainter"')
        self.assertContains(response, "<html lang=\"nl\"")
        self.assertNotContains(response, "Lorem ipsum")

    def test_expired_offer_is_not_shown(self):
        from datetime import date, timedelta

        Offer.objects.all().delete()
        Offer.objects.create(
            title="Verlopen actie", description="Oud", valid_until=date.today() - timedelta(days=1)
        )
        response = self.client.get(reverse("home"))
        self.assertNotContains(response, "Verlopen actie")

    def test_legal_pages_render(self):
        for name in ("privacy", "terms"):
            response = self.client.get(reverse(name))
            self.assertEqual(response.status_code, 200)
            self.assertContains(response, "Tulip Schilderwerken")


class QuoteFormTests(TestCase):
    def test_valid_form_data_is_accepted(self):
        form = QuoteForm(data=valid_form_data())
        self.assertTrue(form.is_valid(), form.errors)

    def test_postcode_is_normalised_and_validated(self):
        form = QuoteForm(data=valid_form_data(postal_code="9711ab"))
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data["postal_code"], "9711 AB")

        form = QuoteForm(data=valid_form_data(postal_code="1234"))
        self.assertFalse(form.is_valid())
        self.assertIn("postal_code", form.errors)

    def test_invalid_phone_is_rejected(self):
        form = QuoteForm(data=valid_form_data(phone="123"))
        self.assertFalse(form.is_valid())
        self.assertIn("phone", form.errors)

    def test_consent_is_required(self):
        data = valid_form_data()
        data.pop("consent")
        form = QuoteForm(data=data)
        self.assertFalse(form.is_valid())
        self.assertIn("consent", form.errors)

    def test_honeypot_is_rejected(self):
        form = QuoteForm(data=valid_form_data(website="http://spam.example"))
        self.assertFalse(form.is_valid())
        self.assertIn("website", form.errors)

    def test_too_fast_submission_is_rejected(self):
        data = valid_form_data(
            form_token=signing.dumps(int(time.time()), salt=FORM_TOKEN_SALT)
        )
        form = QuoteForm(data=data)
        self.assertFalse(form.is_valid())
        self.assertIn("form_token", form.errors)

    def test_expired_token_is_rejected(self):
        data = valid_form_data(
            form_token=signing.dumps(
                int(time.time()) - 60 * 60 * 5, salt=FORM_TOKEN_SALT
            )
        )
        form = QuoteForm(data=data)
        self.assertFalse(form.is_valid())
        self.assertIn("form_token", form.errors)


@override_settings(LEAD_NOTIFICATION_EMAIL="")
class QuoteSubmissionTests(TempMediaMixin, TestCase):
    @classmethod
    def setUpTestData(cls):
        site = SiteSettings.get_solo()
        site.email = "info@example.nl"
        site.save()

    def test_quote_with_photo_is_saved(self):
        response = self.client.post(
            reverse("home"),
            valid_form_data(photos=image_upload()),
            follow=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Bedankt voor uw aanvraag")

        quote = QuoteRequest.objects.get()
        self.assertEqual(quote.status, QuoteRequest.Status.NEW)
        self.assertEqual(quote.postal_code, "9711 AB")
        self.assertTrue(quote.consent)
        self.assertIsNotNone(quote.consent_at)
        self.assertEqual(quote.photos.count(), 1)
        photo = quote.photos.first()
        self.assertTrue((Path(settings.PRIVATE_MEDIA_ROOT) / photo.image.name).exists())
        self.assertTrue(photo.thumb.endswith("-thumb.webp"))

    def test_invalid_submission_keeps_form_on_page(self):
        response = self.client.post(
            reverse("home"), valid_form_data(postal_code="999")
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "geldige Nederlandse postcode")
        self.assertEqual(QuoteRequest.objects.count(), 0)

    def test_photo_limit_is_enforced(self):
        from django.utils.datastructures import MultiValueDict

        photos = [image_upload(f"foto{i}.jpg") for i in range(6)]
        form = QuoteForm(data=valid_form_data(), files=MultiValueDict({"photos": photos}))
        self.assertFalse(form.is_valid())
        self.assertIn("photos", form.errors)


class SEOTests(TestCase):
    def test_robots_txt(self):
        response = self.client.get("/robots.txt")
        self.assertEqual(response.status_code, 200)
        self.assertIn("Disallow: /dashboard/", response.content.decode())

    def test_sitemap(self):
        response = self.client.get("/sitemap.xml")
        self.assertEqual(response.status_code, 200)
        self.assertIn("<urlset", response.content.decode())
