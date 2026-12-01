from django.urls import path

from dashboard import auth_views, views
from dashboard import content_views as content

urlpatterns = [
    path("login/", auth_views.ThrottledLoginView.as_view(), name="login"),
    path("logout/", auth_views.DashboardLogoutView.as_view(), name="logout"),
    path("dashboard/", views.overview, name="dashboard"),
    path("dashboard/aanvragen/", views.lead_list, name="lead_list"),
    path("dashboard/aanvragen/<int:pk>/", views.lead_detail, name="lead_detail"),
    path(
        "dashboard/aanvragen/<int:pk>/foto/<int:photo_pk>/",
        views.lead_photo,
        name="lead_photo",
    ),
    path("dashboard/instellingen/", views.site_settings_view, name="settings"),
    path("dashboard/mijn-account/", auth_views.DashboardPasswordChangeView.as_view(), name="account"),
    # Offers
    path("dashboard/aanbiedingen/", content.OfferListView.as_view(), name="offer_list"),
    path("dashboard/aanbiedingen/nieuw/", content.OfferCreateView.as_view(), name="offer_create"),
    path(
        "dashboard/aanbiedingen/<int:pk>/bewerken/",
        content.OfferUpdateView.as_view(),
        name="offer_update",
    ),
    path(
        "dashboard/aanbiedingen/<int:pk>/verwijderen/",
        content.OfferDeleteView.as_view(),
        name="offer_delete",
    ),
    path(
        "dashboard/aanbiedingen/<int:pk>/wissel/",
        content.offer_toggle,
        name="offer_toggle",
    ),
    path(
        "dashboard/aanbiedingen/<int:pk>/verplaats/<str:direction>/",
        content.offer_move,
        name="offer_move",
    ),
    # Services
    path("dashboard/diensten/", content.ServiceListView.as_view(), name="service_list"),
    path("dashboard/diensten/nieuw/", content.ServiceCreateView.as_view(), name="service_create"),
    path(
        "dashboard/diensten/<int:pk>/bewerken/",
        content.ServiceUpdateView.as_view(),
        name="service_update",
    ),
    path(
        "dashboard/diensten/<int:pk>/verwijderen/",
        content.ServiceDeleteView.as_view(),
        name="service_delete",
    ),
    path(
        "dashboard/diensten/<int:pk>/wissel/",
        content.service_toggle,
        name="service_toggle",
    ),
    path(
        "dashboard/diensten/<int:pk>/verplaats/<str:direction>/",
        content.service_move,
        name="service_move",
    ),
    # Projects
    path("dashboard/projecten/", content.ProjectListView.as_view(), name="project_list"),
    path("dashboard/projecten/nieuw/", content.ProjectCreateView.as_view(), name="project_create"),
    path(
        "dashboard/projecten/<int:pk>/bewerken/",
        content.ProjectUpdateView.as_view(),
        name="project_update",
    ),
    path(
        "dashboard/projecten/<int:pk>/verwijderen/",
        content.ProjectDeleteView.as_view(),
        name="project_delete",
    ),
    path(
        "dashboard/projecten/<int:pk>/wissel/",
        content.project_toggle,
        name="project_toggle",
    ),
    path(
        "dashboard/projecten/<int:pk>/verplaats/<str:direction>/",
        content.project_move,
        name="project_move",
    ),
    path(
        "dashboard/projecten/<int:pk>/fotos/toevoegen/",
        content.project_photos_add,
        name="project_photos_add",
    ),
    path(
        "dashboard/projecten/<int:pk>/fotos/<int:photo_pk>/verwijderen/",
        content.project_photo_delete,
        name="project_photo_delete",
    ),
    path(
        "dashboard/projecten/<int:pk>/fotos/<int:photo_pk>/verplaats/<str:direction>/",
        content.project_photo_move,
        name="project_photo_move",
    ),
    # Reviews
    path("dashboard/reviews/", content.ReviewListView.as_view(), name="review_list"),
    path("dashboard/reviews/nieuw/", content.ReviewCreateView.as_view(), name="review_create"),
    path(
        "dashboard/reviews/<int:pk>/bewerken/",
        content.ReviewUpdateView.as_view(),
        name="review_update",
    ),
    path(
        "dashboard/reviews/<int:pk>/verwijderen/",
        content.ReviewDeleteView.as_view(),
        name="review_delete",
    ),
    path(
        "dashboard/reviews/<int:pk>/wissel/",
        content.review_toggle,
        name="review_toggle",
    ),
    path(
        "dashboard/reviews/<int:pk>/verplaats/<str:direction>/",
        content.review_move,
        name="review_move",
    ),
    # FAQ
    path("dashboard/faq/", content.FAQListView.as_view(), name="faq_list"),
    path("dashboard/faq/nieuw/", content.FAQCreateView.as_view(), name="faq_create"),
    path(
        "dashboard/faq/<int:pk>/bewerken/",
        content.FAQUpdateView.as_view(),
        name="faq_update",
    ),
    path(
        "dashboard/faq/<int:pk>/verwijderen/",
        content.FAQDeleteView.as_view(),
        name="faq_delete",
    ),
    path(
        "dashboard/faq/<int:pk>/wissel/",
        content.faq_toggle,
        name="faq_toggle",
    ),
    path(
        "dashboard/faq/<int:pk>/verplaats/<str:direction>/",
        content.faq_move,
        name="faq_move",
    ),
]
