from django.urls import path

from .views import client_create_api

urlpatterns = [
    path("", client_create_api, name="client-create"),
]
