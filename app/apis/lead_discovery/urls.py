from django.urls import path

from .views import (
    lead_discovery_contacted_api,
    lead_discovery_deal_suggestion_api,
    lead_discovery_find_api,
    lead_discovery_list_api,
    lead_discovery_previous_api,
    lead_discovery_refresh_api,
)


urlpatterns = [
    path("", lead_discovery_list_api, name="lead-discovery-list"),
    path("find/", lead_discovery_find_api, name="lead-discovery-find"),
    path("previous/", lead_discovery_previous_api, name="lead-discovery-previous"),
    path("refresh/", lead_discovery_refresh_api, name="lead-discovery-refresh"),
    path("<int:company_id>/contacted/", lead_discovery_contacted_api, name="lead-discovery-contacted"),
    path("<int:company_id>/deal-suggestion/", lead_discovery_deal_suggestion_api, name="lead-discovery-deal-suggestion"),
]
