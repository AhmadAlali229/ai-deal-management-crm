from django.urls import path

from .views import (
    activities_bulk_api,
    activities_list_api,
    activity_detail_api,
    activity_done_api,
)

urlpatterns = [
    path("", activities_list_api, name="activities-list"),
    path("bulk/", activities_bulk_api, name="activities-bulk"),
    path("<int:pk>/", activity_detail_api, name="activity-detail"),
    path("<int:pk>/done/", activity_done_api, name="activity-done"),
]
