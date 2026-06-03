from django.urls import path

from .views import email_generator_api

urlpatterns = [
    path("", email_generator_api, name="email-generator"),
]