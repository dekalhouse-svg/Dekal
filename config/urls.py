from django.contrib import admin
from django.urls import path, include
urlpatterns=[path('control/',admin.site.urls),path('api/v1/',include('dashboard.api_urls')),path('',include('dashboard.urls'))]
