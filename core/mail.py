from django.conf import settings
from django.core.mail import send_mail
from django.template.loader import render_to_string


def notify_new_quote(quote):
    """Send an internal notification about a new quote request.

    Uses the console backend in development (unless configured otherwise with
    environment variables). Failures never block the customer's submission.
    """
    recipient = settings.LEAD_NOTIFICATION_EMAIL
    if not recipient:
        return
    subject = f"Nieuwe offerteaanvraag: {quote.name} ({quote.postal_code})"
    body = render_to_string("emails/new_quote.txt", {"quote": quote, "site_url": settings.SITE_URL})
    send_mail(
        subject,
        body,
        settings.DEFAULT_FROM_EMAIL,
        [recipient],
        fail_silently=True,
    )
