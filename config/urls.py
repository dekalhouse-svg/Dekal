from django.urls import path, include
urlpatterns = [
    path("api/v1/", include("dashboard.api_urls")),
    path("control/", include("dashboard.urls")),
    path("", include("dashboard.urls")),
]
