from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Max
from django.http import Http404
from django.shortcuts import get_object_or_404


class StaffRequiredMixin(LoginRequiredMixin):
    """Allow access to active staff users only."""

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated and not (
            request.user.is_active and request.user.is_staff
        ):
            raise PermissionDenied
        return super().dispatch(request, *args, **kwargs)


class DashboardContextMixin:
    form_title = ""
    form_subtitle = ""
    cancel_url_name = ""
    nav_active = ""
    submit_label = "Opslaan"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.setdefault("form_title", self.form_title)
        context.setdefault("form_subtitle", self.form_subtitle)
        context.setdefault("nav_active", self.nav_active)
        context.setdefault("submit_label", self.submit_label)
        if self.cancel_url_name:
            from django.urls import reverse

            context.setdefault("cancel_url", reverse(self.cancel_url_name))
        return context


@transaction.atomic
def move_ordered(queryset, pk, direction="up"):
    """Swap one item with its neighbour and normalise sort order values."""
    ids = list(queryset.values_list("pk", flat=True))
    if pk not in ids:
        raise Http404
    index = ids.index(pk)
    target = index - 1 if direction == "up" else index + 1
    if target < 0 or target >= len(ids):
        return False
    ids[index], ids[target] = ids[target], ids[index]
    model = queryset.model
    for position, obj_id in enumerate(ids):
        model.objects.filter(pk=obj_id).update(sort_order=position * 10)
    return True


def next_sort_order(model, **filters):
    current = model.objects.filter(**filters).aggregate(value=Max("sort_order"))["value"]
    return (current or 0) + 10
