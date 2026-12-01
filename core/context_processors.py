from django.conf import settings

from core.models import SiteSettings


def site_settings(request):
    site = SiteSettings.get_solo()
    return {
        "site": site,
        "site_url": settings.SITE_URL,
        "work_areas": site.work_area_list,
        "whatsapp_url": site.whatsapp_url,
    }
