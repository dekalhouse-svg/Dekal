from django.urls import path
from .views import ingest_metrics
urlpatterns=[path('metrics/',ingest_metrics,name='ingest_metrics')]
