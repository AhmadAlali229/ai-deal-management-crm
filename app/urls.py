from django.urls import include, path
from app.views import EmailGeneratorPageView, ProposalGeneratorPageView

urlpatterns = [
    path("v1/email-generator/", include("app.apis.email_generator.urls")),
    path("v1/proposal-generator/", include("app.apis.proposal_generator.urls")),
    path("services/email-generator/", EmailGeneratorPageView.as_view(), name="email-generator-page"),
    path("services/proposal-generator/", ProposalGeneratorPageView.as_view(), name="proposal-generator-page"),
]