from django import forms
from django.contrib.auth.forms import AuthenticationForm, PasswordChangeForm
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import UploadedFile

from core.images import validate_image_upload
from core.models import (
    FAQ,
    Offer,
    Project,
    QuoteRequest,
    Review,
    Service,
    SiteSettings,
)


def _style_widgets(fields):
    for field in fields.values():
        widget = field.widget
        if isinstance(widget, forms.CheckboxInput):
            widget.attrs.setdefault("class", "form-checkbox")
        elif isinstance(widget, forms.ClearableFileInput):
            widget.attrs.setdefault("class", "form-file")
        elif isinstance(widget, forms.Select):
            widget.attrs.setdefault("class", "form-select")
        else:
            widget.attrs.setdefault("class", "form-input")
        if isinstance(widget, forms.Textarea):
            widget.attrs.setdefault("class", "form-input form-textarea")
            widget.attrs.setdefault("rows", 4)


class StyledModelForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _style_widgets(self.fields)


class StyledAuthenticationForm(AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _style_widgets(self.fields)

    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        if not user.is_staff:
            raise ValidationError(
                "Dit account heeft geen toegang tot het dashboard.",
                code="no_dashboard_access",
            )


class StyledPasswordChangeForm(PasswordChangeForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _style_widgets(self.fields)


def _clean_uploaded_image(field):
    image = field
    if isinstance(image, UploadedFile):
        validate_image_upload(image)
    return image


class SiteSettingsForm(StyledModelForm):
    class Meta:
        model = SiteSettings
        fields = [
            "company_name",
            "tagline",
            "phone",
            "email",
            "whatsapp",
            "street",
            "postal_code",
            "city",
            "kvk_number",
            "btw_number",
            "opening_hours",
            "google_rating",
            "google_review_count",
            "announcement_text",
            "announcement_active",
            "hero_kicker",
            "hero_title",
            "hero_highlight",
            "hero_subtitle",
            "hero_image",
            "hero_image_alt",
            "work_areas",
            "privacy_text",
            "terms_text",
        ]
        widgets = {
            "opening_hours": forms.Textarea(attrs={"rows": 3}),
            "hero_subtitle": forms.Textarea(attrs={"rows": 4}),
            "work_areas": forms.Textarea(attrs={"rows": 8}),
            "privacy_text": forms.Textarea(attrs={"rows": 14}),
            "terms_text": forms.Textarea(attrs={"rows": 14}),
            "hero_image": forms.ClearableFileInput(attrs={"accept": "image/jpeg,image/png,image/webp"}),
        }
        help_texts = {
            "hero_highlight": "Deze woorden krijgen de terracotta accentkleur.",
            "work_areas": "Eén plaats of buurt per regel.",
            "google_rating": "Wordt gebruikt in de reviewbadge en structured data.",
        }

    def clean_hero_image(self):
        return _clean_uploaded_image(self.cleaned_data.get("hero_image"))


class OfferForm(StyledModelForm):
    class Meta:
        model = Offer
        fields = [
            "title",
            "description",
            "badge",
            "valid_until",
            "image",
            "image_alt",
            "is_active",
            "sort_order",
        ]
        widgets = {
            "description": forms.Textarea(attrs={"rows": 4}),
            "valid_until": forms.DateInput(attrs={"type": "date"}),
            "image": forms.ClearableFileInput(attrs={"accept": "image/jpeg,image/png,image/webp"}),
        }
        help_texts = {
            "valid_until": "Laat leeg voor een actie zonder einddatum.",
            "badge": "Kort label op de kaart, bijvoorbeeld ‘9% BTW’ of ‘Gratis advies’.",
        }

    def clean_image(self):
        return _clean_uploaded_image(self.cleaned_data.get("image"))


class ServiceForm(StyledModelForm):
    class Meta:
        model = Service
        fields = ["title", "description", "features", "icon", "is_active", "sort_order"]
        widgets = {
            "description": forms.Textarea(attrs={"rows": 4}),
            "features": forms.Textarea(attrs={"rows": 5}),
        }
        help_texts = {
            "features": "Eén kenmerk per regel. Elke regel verschijnt met een vinkje.",
        }


class ProjectForm(StyledModelForm):
    class Meta:
        model = Project
        fields = ["title", "location", "description", "is_active", "sort_order"]
        widgets = {"description": forms.Textarea(attrs={"rows": 5})}


class ReviewForm(StyledModelForm):
    class Meta:
        model = Review
        fields = [
            "name",
            "location",
            "rating",
            "text",
            "source",
            "is_published",
            "sort_order",
        ]
        widgets = {"text": forms.Textarea(attrs={"rows": 4})}


class FAQForm(StyledModelForm):
    class Meta:
        model = FAQ
        fields = ["question", "answer", "is_active", "sort_order"]
        widgets = {"answer": forms.Textarea(attrs={"rows": 5})}


class LeadStatusForm(StyledModelForm):
    class Meta:
        model = QuoteRequest
        fields = ["status", "internal_note"]
        widgets = {"internal_note": forms.Textarea(attrs={"rows": 5})}
        labels = {"status": "Status van deze aanvraag", "internal_note": "Interne notitie"}


class LeadFilterForm(forms.Form):
    q = forms.CharField(
        required=False,
        label="Zoeken",
        widget=forms.TextInput(
            attrs={"placeholder": "Naam, e-mail of postcode", "class": "form-input"}
        ),
    )
    status = forms.ChoiceField(
        required=False,
        label="Status",
        choices=[("", "Alle statussen")] + QuoteRequest.Status.choices,
        widget=forms.Select(attrs={"class": "form-select"}),
    )
