from django.urls import path

from .views import proposal_generator_api

urlpatterns = [
    path("", proposal_generator_api, name="proposal-generator"),
]