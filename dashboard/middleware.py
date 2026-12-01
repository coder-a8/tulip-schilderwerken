"""Render the custom dashboard in Arabic while keeping the public site Dutch."""

from django.utils import translation

ADMIN_LANGUAGE = "ar"
PUBLIC_LANGUAGE = "nl"

ADMIN_PREFIXES = ("/dashboard", "/login", "/logout")


class AdminLanguageMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        is_admin = request.path_info.startswith(ADMIN_PREFIXES)
        previous = translation.get_language()
        translation.activate(ADMIN_LANGUAGE if is_admin else PUBLIC_LANGUAGE)
        try:
            response = self.get_response(request)
        finally:
            translation.activate(previous or PUBLIC_LANGUAGE)
        if is_admin:
            # Let Arabic pages render RTL; Django sets no HTML lang itself.
            response.headers.setdefault("Content-Language", ADMIN_LANGUAGE)
        return response
