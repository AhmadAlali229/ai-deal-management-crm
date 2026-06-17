from django.urls import path

from .views import business_card_scan_api

urlpatterns = [
    path("scan/", business_card_scan_api, name="business-card-scan"),
]
