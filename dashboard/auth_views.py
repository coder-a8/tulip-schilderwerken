from django.contrib import messages
from django.contrib.auth import views as auth_views
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.cache import cache
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.utils.decorators import method_decorator
from django.utils.translation import gettext as _
from django.views.decorators.cache import never_cache

from dashboard.forms import StyledAuthenticationForm, StyledPasswordChangeForm
from core.models import SiteSettings

LOGIN_MAX_ATTEMPTS = 5
LOGIN_LOCKOUT_SECONDS = 15 * 60


@method_decorator(never_cache, name="dispatch")
class ThrottledLoginView(auth_views.LoginView):
    template_name = "auth/login.html"
    redirect_authenticated_user = True
    authentication_form = StyledAuthenticationForm

    def _client_ip(self, request):
        forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
        if forwarded:
            # Render/proxy stuurt "client, proxy1, ..."; neem de eerste.
            return forwarded.split(",")[0].strip()
        return request.META.get("REMOTE_ADDR", "unknown")

    def dispatch(self, request, *args, **kwargs):
        self.attempt_key = f"login-attempts:{self._client_ip(request)}"
        if request.method == "POST" and cache.get(self.attempt_key, 0) >= LOGIN_MAX_ATTEMPTS:
            form = self.get_form()
            form.add_error(
                None,
                _("Te veel mislukte inlogpogingen. Probeer het over 15 minuten opnieuw."),
            )
            return self.render_to_response(self.get_context_data(form=form))
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["site"] = SiteSettings.get_solo()
        return context

    def form_invalid(self, form):
        attempts = cache.get(self.attempt_key, 0) + 1
        cache.set(self.attempt_key, attempts, LOGIN_LOCKOUT_SECONDS)
        if attempts >= LOGIN_MAX_ATTEMPTS:
            form.add_error(
                None,
                _("Te veel mislukte inlogpogingen. Probeer het over 15 minuten opnieuw."),
            )
        return super().form_invalid(form)

    def form_valid(self, form):
        cache.delete(self.attempt_key)
        messages.success(self.request, _("Welkom terug in het beheer van Tulip Schilderwerken."))
        return super().form_valid(form)


class DashboardLogoutView(auth_views.LogoutView):
    next_page = reverse_lazy("home")


class DashboardPasswordChangeView(LoginRequiredMixin, auth_views.PasswordChangeView):
    template_name = "dashboard/account.html"
    form_class = StyledPasswordChangeForm
    success_url = reverse_lazy("account")

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated and not request.user.is_staff:
            raise PermissionDenied
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        messages.success(self.request, "Uw wachtwoord is gewijzigd.")
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(
            {
                "form_title": "Mijn account",
                "form_subtitle": "Wijzig het wachtwoord van uw beheerdersaccount.",
                "nav_active": "account",
            }
        )
        return context


def login_redirect(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    return redirect("login")
