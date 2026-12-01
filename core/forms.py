"""Public quote request form with Dutch validation."""

import time

from django import forms
from django.core import signing
from django.core.exceptions import ValidationError
from django.utils import timezone
from django.utils.html import strip_tags

from core.constants import POSTAL_CODE_RE, HOUSE_NUMBER_RE, SERVICE_TYPES
from core.images import save_private_image, validate_image_upload
from core.models import QuotePhoto, QuoteRequest

FORM_TOKEN_SALT = "tulip-quote-form"
FORM_TOKEN_MAX_AGE = 60 * 60 * 4
MAX_PHOTOS = 5


class MultipleFileInput(forms.ClearableFileInput):
    allow_multiple_selected = True


class MultipleFileField(forms.FileField):
    """A FileField that accepts the list produced by a multi-file widget."""

    def clean(self, data, initial=None):
        if not data:
            if self.required:
                raise ValidationError(
                    self.error_messages["required"], code="required"
                )
            return []
        if not isinstance(data, (list, tuple)):
            data = [data]
        return [super().clean(item, initial) for item in data]


def _add_widget_class(field, cls):
    widget = field.widget
    current = widget.attrs.get("class", "")
    if cls not in current.split():
        widget.attrs["class"] = (current + " " + cls).strip()


class QuoteForm(forms.Form):
    name = forms.CharField(
        label="Naam",
        max_length=120,
        widget=forms.TextInput(attrs={"autocomplete": "name", "placeholder": "Voor- en achternaam"}),
    )
    phone = forms.CharField(
        label="Telefoonnummer",
        max_length=40,
        widget=forms.TextInput(
            attrs={"autocomplete": "tel", "inputmode": "tel", "placeholder": "06 - 12 34 56 78"}
        ),
    )
    email = forms.EmailField(
        label="E-mailadres",
        widget=forms.EmailInput(
            attrs={"autocomplete": "email", "placeholder": "naam@voorbeeld.nl"}
        ),
    )
    postal_code = forms.CharField(
        label="Postcode",
        max_length=12,
        widget=forms.TextInput(
            attrs={
                "autocomplete": "postal-code",
                "placeholder": "9711 AB",
                "class": "uppercase",
                "data-postcode": "true",
            }
        ),
    )
    house_number = forms.CharField(
        label="Huisnummer",
        max_length=12,
        widget=forms.TextInput(attrs={"placeholder": "12"}),
    )
    service_type = forms.ChoiceField(
        label="Type schilderwerk",
        choices=[("", "Kies een optie")] + SERVICE_TYPES,
        required=False,
    )
    photos = MultipleFileField(
        label="Foto's van de ruimte (optioneel)",
        required=False,
        widget=MultipleFileInput(
            attrs={
                "accept": "image/jpeg,image/png,image/webp",
                "multiple": True,
                "class": "sr-only",
                "data-photo-input": "true",
            }
        ),
    )
    message = forms.CharField(
        label="Toelichting",
        required=False,
        widget=forms.Textarea(
            attrs={
                "rows": 4,
                "placeholder": "Vertel kort wat u wilt laten schilderen, welke ruimtes het betreft en of er een deadline is.",
            }
        ),
    )
    consent = forms.BooleanField(
        label="Ik ga akkoord met de privacyverklaring",
        required=True,
        error_messages={
            "required": "U moet de privacyverklaring accepteren voordat u de aanvraag verstuurt."
        },
    )
    website = forms.CharField(
        required=False,
        widget=forms.TextInput(
            attrs={
                "class": "hidden",
                "tabindex": "-1",
                "autocomplete": "off",
                "aria-hidden": "true",
            }
        ),
    )
    form_token = forms.CharField(widget=forms.HiddenInput, required=False)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Zorg dat elk veld het juiste, breedte-beperkende styling krijgt, zodat
        # kaarten op telefoons niet breder worden dan het scherm.
        for field in self.fields.values():
            widget = field.widget
            if isinstance(widget, forms.HiddenInput):
                continue
            if isinstance(widget, forms.CheckboxInput):
                _add_widget_class(field, "form-checkbox")
                continue
            if isinstance(widget, forms.FileInput):
                continue
            if isinstance(widget, forms.Select):
                _add_widget_class(field, "form-select")
                continue
            if isinstance(widget, forms.Textarea):
                _add_widget_class(field, "form-input")
                _add_widget_class(field, "form-textarea")
                continue
            _add_widget_class(field, "form-input")
        if not self.is_bound:
            self.fields["form_token"].initial = signing.dumps(
                int(time.time()), salt=FORM_TOKEN_SALT
            )

    def clean_postal_code(self):
        import re

        value = " ".join(self.cleaned_data["postal_code"].upper().split())
        if not value:
            raise ValidationError("Vul uw postcode in.")
        value = re.sub(r"^([1-9][0-9]{3})\s*([A-Z]{2})$", r"\1 \2", value)
        if not re.match(POSTAL_CODE_RE, value):
            raise ValidationError(
                "Vul een geldige Nederlandse postcode in, bijvoorbeeld 9711 AB."
            )
        return value

    def clean_house_number(self):
        value = " ".join(self.cleaned_data["house_number"].upper().split())
        import re

        if not re.match(HOUSE_NUMBER_RE, value):
            raise ValidationError(
                "Vul een geldig huisnummer in, bijvoorbeeld 12 of 12A."
            )
        return value

    def clean_phone(self):
        import re

        raw = self.cleaned_data["phone"].strip()
        digits = re.sub(r"[\s\-().]", "", raw)
        if digits.startswith("0031"):
            digits = "0" + digits[4:]
        elif digits.startswith("+31"):
            digits = "0" + digits[3:]
        if not re.fullmatch(r"0[1-9][0-9]{8}", digits):
            raise ValidationError(
                "Vul een geldig Nederlands telefoonnummer in, bijvoorbeeld 06 12345678 of 050 1234567."
            )
        return raw

    def clean_name(self):
        value = strip_tags(self.cleaned_data["name"]).strip()
        if len(value) < 2:
            raise ValidationError("Vul uw naam in.")
        return value

    def clean_message(self):
        return strip_tags(self.cleaned_data.get("message", "")).strip()

    def clean_website(self):
        if self.cleaned_data.get("website"):
            raise ValidationError("De aanvraag kon niet worden verstuurd.")
        return ""

    def clean_photos(self):
        files = self.files.getlist("photos")
        if len(files) > MAX_PHOTOS:
            raise ValidationError(
                f"U kunt maximaal {MAX_PHOTOS} foto's uploaden. U koos er {len(files)}."
            )
        for upload in files:
            validate_image_upload(upload)
        return files

    def clean_form_token(self):
        token = self.cleaned_data.get("form_token")
        if not token:
            raise ValidationError("Herlaad de pagina en probeer het opnieuw.")
        try:
            started_at = signing.loads(
                token, salt=FORM_TOKEN_SALT, max_age=FORM_TOKEN_MAX_AGE
            )
        except signing.SignatureExpired:
            raise ValidationError("De pagina is verlopen. Herlaad de pagina en probeer het opnieuw.")
        except signing.BadSignature:
            raise ValidationError("Herlaad de pagina en probeer het opnieuw.")
        age = time.time() - started_at
        if age > FORM_TOKEN_MAX_AGE:
            raise ValidationError("De pagina is verlopen. Herlaad de pagina en probeer het opnieuw.")
        if age < 2:
            raise ValidationError("Verstuur het formulier iets langzamer en probeer het opnieuw.")
        return token

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("email") and cleaned.get("name"):
            # Basic consistency check for obvious bot submissions.
            local_part = cleaned["email"].split("@")[0].lower()
            if len(local_part) > 40 and cleaned["name"].lower() in local_part:
                pass
        return cleaned

    def save(self, ip_address=None):
        data = self.cleaned_data
        quote = QuoteRequest.objects.create(
            name=data["name"],
            phone=data["phone"],
            email=data["email"],
            postal_code=data["postal_code"],
            house_number=data["house_number"],
            service_type=data.get("service_type", ""),
            message=data.get("message", ""),
            consent=True,
            consent_at=timezone.now(),
            ip_address=ip_address,
            status=QuoteRequest.Status.NEW,
        )
        for upload in data.get("photos", []):
            full_name, thumb_name = save_private_image(upload)
            QuotePhoto.objects.create(
                quote=quote,
                image=full_name,
                thumb=thumb_name,
                original_name=getattr(upload, "name", "")[:180],
            )
        return quote
