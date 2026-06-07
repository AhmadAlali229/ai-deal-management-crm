from django.urls import include, path

urlpatterns = [
    path("v1/email-generator/", include("app.apis.email_generator.urls")),
    path("v1/proposal-generator/", include("app.apis.proposal_generator.urls")),
    path("v1/lead-discovery/", include("app.apis.lead_discovery.urls")),
]