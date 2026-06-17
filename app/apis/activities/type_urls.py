from django.urls import path

from .views import activity_type_detail_api, activity_types_api

urlpatterns = [
    path("", activity_types_api, name="activity-types-list"),
    path("<int:pk>/", activity_type_detail_api, name="activity-type-detail"),
]
