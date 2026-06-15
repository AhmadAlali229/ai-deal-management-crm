from django.contrib.auth.views import LoginView, LogoutView
from django.urls import include, path
from django.views.generic import TemplateView

from app.views import (
    ClientsPageView,
    DirectPasswordResetView,
    EmailGeneratorPageView,
    HomePageView,
    LeadDiscoveryPageView,
    ProposalGeneratorPageView,
    SemanticSearchPageView,
)

urlpatterns = [
    path("login/", LoginView.as_view(template_name="auth/login.html", redirect_authenticated_user=True), name="login"),
    path("logout/", LogoutView.as_view(), name="logout"),
    path("password-reset/", DirectPasswordResetView.as_view(), name="password_reset"),
    path("password-reset/complete/", TemplateView.as_view(template_name="auth/password_reset_complete.html"), name="password_reset_complete"),
    path("home/", HomePageView.as_view(), name="home"),
    path("clients/", ClientsPageView.as_view(), name="clients"),
    path("v1/email-generator/", include("app.apis.email_generator.urls")),
    path("v1/proposal-generator/", include("app.apis.proposal_generator.urls")),
    path("v1/lead-discovery/", include("app.apis.lead_discovery.urls")),
    path("v1/semantic-search/", include("app.apis.semantic_search.urls")),
    path("email-generator/", EmailGeneratorPageView.as_view(), name="email-generator-page"),
    path("proposal-generator/", ProposalGeneratorPageView.as_view(), name="proposal-generator-page"),
    path("lead-discovery/", LeadDiscoveryPageView.as_view(), name="lead-discovery-page"),
    path("semantic-search/", SemanticSearchPageView.as_view(), name="semantic-search-page"),
]
