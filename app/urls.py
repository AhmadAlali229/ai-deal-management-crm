from django.contrib.auth.views import LoginView, LogoutView
from django.urls import include, path

from app.views import (
    ClientsPageView,
    EmailGeneratorPageView,
    HomePageView,
    ProposalGeneratorPageView,
)

urlpatterns = [
    path("login/", LoginView.as_view(template_name="auth/login.html", redirect_authenticated_user=True), name="login"),
    path("logout/", LogoutView.as_view(), name="logout"),
    path("home/", HomePageView.as_view(), name="home"),
    path("clients/", ClientsPageView.as_view(), name="clients"),
  
    path("v1/email-generator/", include("app.apis.email_generator.urls")),
    path("v1/proposal-generator/", include("app.apis.proposal_generator.urls")),
    path("v1/lead-discovery/", include("app.apis.lead_discovery.urls")),
]
    path("services/email-generator/", EmailGeneratorPageView.as_view(), name="email-generator-page"),
    path("services/proposal-generator/", ProposalGeneratorPageView.as_view(), name="proposal-generator-page"),
]
