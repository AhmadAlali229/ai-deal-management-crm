from django.urls import path

from .views import (
    meeting_detail_api,
    meeting_list_api,
    meeting_status_api,
    meeting_upload_api,
)

urlpatterns = [
    path("", meeting_list_api, name="meeting-intelligence-list"),
    path("upload/", meeting_upload_api, name="meeting-intelligence-upload"),
    path("<int:meeting_id>/", meeting_detail_api, name="meeting-intelligence-detail"),
    path("<int:meeting_id>/status/", meeting_status_api, name="meeting-intelligence-status"),
]
