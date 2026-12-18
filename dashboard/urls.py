from django.urls import path
from . import views

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("indicateurs/<slug:metric>/", views.metric_detail, name="metric_detail"),
    path("visites/", views.metric_detail, {"metric": "visitors"}, name="visits"),
    path("avis/", views.metric_detail, {"metric": "reviews"}, name="reviews"),
    path("projets/", views.platforms, name="platforms"),
    path("projets/ajouter/", views.platform_form, name="platform_add"),
    path("projets/<int:pk>/modifier/", views.platform_form, name="platform_edit"),
    path("connexion/", views.login_view, name="login"),
    path("deconnexion/", views.logout_view, name="logout"),
]
