from django.db.models import Count

from core.models import QuoteRequest


def dashboard_counts(request):
    if not request.user.is_authenticated or not request.user.is_staff:
        return {}
    return {
        "new_leads_count": QuoteRequest.objects.filter(
            status=QuoteRequest.Status.NEW
        ).count(),
        "open_leads_count": QuoteRequest.objects.exclude(
            status=QuoteRequest.Status.DONE
        ).count(),
    }
