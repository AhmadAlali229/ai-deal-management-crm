from django.urls import path

from .views import (
    lead_discovery_list_api,
    lead_discovery_refresh_api,
)


urlpatterns = [
    path("", lead_discovery_list_api, name="lead-discovery-list"),
    path("refresh/", lead_discovery_refresh_api, name="lead-discovery-refresh"),
]