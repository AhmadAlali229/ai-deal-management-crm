from django.urls import path

from .views import business_card_save_api, business_card_scan_api

urlpatterns = [
    path("scan/", business_card_scan_api, name="business-card-scan"),
    path("save/", business_card_save_api, name="business-card-save"),
]
