from django.urls import path

from core import views

urlpatterns = [
    path("", views.home, name="home"),
    path("healthz", views.healthz, name="healthz"),
    path("bedankt/", views.thank_you, name="thank_you"),
    path("privacyverklaring/", views.privacy, name="privacy"),
    path("algemene-voorwaarden/", views.terms, name="terms"),
    path("robots.txt", views.robots, name="robots"),
    path("sitemap.xml", views.sitemap, name="sitemap"),
]
