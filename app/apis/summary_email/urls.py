from django.urls import path

from .views import summary_email_api

urlpatterns = [
    path("", summary_email_api, name="summary-email-api"),
]