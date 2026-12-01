import io
import shutil
import tempfile

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from core.models import FAQ, Offer, Project, QuoteRequest, Review, Service, SiteSettings


def image_upload(name="foto.jpg", size=(500, 400)):
    buffer = io.BytesIO()
    Image.new("RGB", size, (180, 160, 140)).save(buffer, format="JPEG")
    buffer.seek(0)
    return SimpleUploadedFile(name, buffer.read(), content_type="image/jpeg")


class TempMediaMixin:
    @classmethod
    def setUpClass(cls):
        cls._media_root = tempfile.mkdtemp(prefix="tulip-dash-media-")
        cls._private_root = tempfile.mkdtemp(prefix="tulip-dash-private-")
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


class DashboardAccessTests(TestCase):
    def setUp(self):
        cache.clear()
        User = get_user_model()
        self.staff = User.objects.create_user(
            username="beheerder", password="SterkWachtwoord123!", is_staff=True
        )
        self.normal = User.objects.create_user(
            username="klant", password="SterkWachtwoord123!", is_staff=False
        )

    def test_dashboard_requires_login(self):
        response = self.client.get(reverse("dashboard"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("login"), response.url)

    def test_non_staff_user_cannot_log_in(self):
        response = self.client.post(
            reverse("login"),
            {"username": "klant", "password": "SterkWachtwoord123!"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_staff_user_can_log_in(self):
        response = self.client.post(
            reverse("login"),
            {"username": "beheerder", "password": "SterkWachtwoord123!"},
            follow=True,
        )
        self.assertRedirects(response, reverse("dashboard"))
        self.assertContains(response, "Overzicht")

    def test_login_is_throttled_after_five_attempts(self):
        url = reverse("login")
        for _ in range(5):
            self.client.post(url, {"username": "beheerder", "password": "fout"})
        response = self.client.post(
            url, {"username": "beheerder", "password": "SterkWachtwoord123!"}
        )
        self.assertContains(response, "Te veel mislukte inlogpogingen")
        self.assertNotIn("_auth_user_id", self.client.session)


class DashboardCrudTests(TempMediaMixin, TestCase):
    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.staff = User.objects.create_user(
            username="beheerder", password="SterkWachtwoord123!", is_staff=True
        )
        SiteSettings.get_solo()
        cls.lead = QuoteRequest.objects.create(
            name="Klant",
            phone="0612345678",
            email="klant@example.nl",
            postal_code="9711 AB",
            house_number="1",
            message="Test",
            consent=True,
        )

    def setUp(self):
        self.client.force_login(self.staff)

    def test_all_dashboard_pages_render(self):
        names = [
            "dashboard",
            "lead_list",
            "lead_detail",
            "settings",
            "account",
            "offer_list",
            "offer_create",
            "service_list",
            "service_create",
            "project_list",
            "project_create",
            "review_list",
            "review_create",
            "faq_list",
            "faq_create",
        ]
        for name in names:
            if name == "lead_detail":
                url = reverse(name, args=[self.lead.pk])
            else:
                url = reverse(name)
            with self.subTest(name=name):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200)

    def test_lead_status_can_be_updated(self):
        response = self.client.post(
            reverse("lead_detail", args=[self.lead.pk]),
            {"status": QuoteRequest.Status.QUOTE_SENT, "internal_note": "Offerte gemaild."},
            follow=True,
        )
        self.assertRedirects(response, reverse("lead_detail", args=[self.lead.pk]))
        self.lead.refresh_from_db()
        self.assertEqual(self.lead.status, QuoteRequest.Status.QUOTE_SENT)
        self.assertEqual(self.lead.internal_note, "Offerte gemaild.")

    def test_offer_create_and_toggle(self):
        response = self.client.post(
            reverse("offer_create"),
            {
                "title": "Nieuwe actie",
                "description": "Omschrijving",
                "badge": "9% BTW",
                "is_active": "on",
                "sort_order": "0",
            },
            follow=True,
        )
        self.assertRedirects(response, reverse("offer_list"))
        offer = Offer.objects.get(title="Nieuwe actie")
        self.assertTrue(offer.is_active)

        self.client.post(reverse("offer_toggle", args=[offer.pk]))
        offer.refresh_from_db()
        self.assertFalse(offer.is_active)

    def test_service_create_and_delete(self):
        self.client.post(
            reverse("service_create"),
            {
                "title": "Testdienst",
                "description": "Omschrijving",
                "features": "Een\nTwee",
                "icon": "walls",
                "is_active": "on",
                "sort_order": "0",
            },
        )
        service = Service.objects.get(title="Testdienst")
        self.client.post(reverse("service_delete", args=[service.pk]))
        self.assertFalse(Service.objects.filter(pk=service.pk).exists())

    def test_project_with_photo_upload(self):
        response = self.client.post(
            reverse("project_create"),
            {
                "title": "Nieuw project",
                "location": "Groningen",
                "description": "Omschrijving",
                "is_active": "on",
                "sort_order": "0",
                "new_images": image_upload(),
            },
            follow=True,
        )
        project = Project.objects.get(title="Nieuw project")
        self.assertRedirects(response, reverse("project_update", args=[project.pk]))
        self.assertEqual(project.images.count(), 1)
        self.assertTrue(project.images.first().image.name.endswith(".webp"))

    def test_review_create_and_toggle(self):
        self.client.post(
            reverse("review_create"),
            {
                "name": "Nieuwe klant",
                "location": "Haren",
                "rating": "5",
                "text": "Prima werk.",
                "source": "Google",
                "is_published": "on",
                "sort_order": "0",
            },
        )
        review = Review.objects.get(name="Nieuwe klant")
        self.client.post(reverse("review_toggle", args=[review.pk]))
        review.refresh_from_db()
        self.assertFalse(review.is_published)

    def test_faq_create(self):
        self.client.post(
            reverse("faq_create"),
            {
                "question": "Nieuwe vraag?",
                "answer": "Antwoord.",
                "is_active": "on",
                "sort_order": "0",
            },
        )
        self.assertTrue(FAQ.objects.filter(question="Nieuwe vraag?").exists())

    def test_settings_page_updates_phone(self):
        response = self.client.post(
            reverse("settings"),
            {
                "company_name": "Tulip Schilderwerken",
                "tagline": "Test",
                "phone": "050 999 9999",
                "email": "info@example.nl",
                "whatsapp": "06 12345678",
                "street": "Straat 1",
                "postal_code": "9711 AB",
                "city": "Groningen",
                "kvk_number": "123",
                "btw_number": "NL123",
                "opening_hours": "Ma-vr",
                "google_rating": "4.9",
                "google_review_count": "10",
                "announcement_text": "Actie",
                "announcement_active": "on",
                "hero_kicker": "Kicker",
                "hero_title": "Titel",
                "hero_highlight": "Titel",
                "hero_subtitle": "Sub",
                "hero_image_alt": "Alt",
                "work_areas": "Groningen",
                "privacy_text": "",
                "terms_text": "",
            },
            follow=True,
        )
        self.assertEqual(response.status_code, 200)
        site = SiteSettings.get_solo()
        self.assertEqual(site.phone, "050 999 9999")

    def test_lead_photo_is_private(self):
        from core.models import QuotePhoto
        from core.images import save_private_image

        full, thumb = save_private_image(image_upload())
        photo = QuotePhoto.objects.create(
            quote=self.lead, image=full, thumb=thumb, original_name="foto.jpg"
        )
        url = reverse("lead_photo", args=[self.lead.pk, photo.pk])
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Cache-Control"], "private, max-age=3600")

        self.client.logout()
        response = self.client.get(url)
        self.assertEqual(response.status_code, 302)
