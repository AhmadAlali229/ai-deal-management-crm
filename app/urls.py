from django.contrib.auth.views import LoginView, LogoutView
from django.urls import include, path
from django.views.generic import TemplateView

from app.views import (
    BusinessCardPageView,
    ClientsPageView,
    deep_health_check_view,
    DirectPasswordResetView,
    EmailGeneratorPageView,
    health_check_view,
    HomePageView,
    LeadDiscoveryPageView,
    MeetingIntelligencePageView,
    ProposalGeneratorPageView,
    RAGChatbotPageView,
    SemanticSearchPageView,
)

urlpatterns = [
    path("login/", LoginView.as_view(template_name="auth/login.html", redirect_authenticated_user=True), name="login"),
    path("logout/", LogoutView.as_view(), name="logout"),
    path("password-reset/", DirectPasswordResetView.as_view(), name="password_reset"),
    path("password-reset/complete/", TemplateView.as_view(template_name="auth/password_reset_complete.html"), name="password_reset_complete"),
    path("health/deep/", deep_health_check_view, name="deep-health-check"),
    path("health/", health_check_view, name="health-check"),
    path("home/", HomePageView.as_view(), name="home"),
    path("clients/", ClientsPageView.as_view(), name="clients"),
    path("v1/email-generator/", include("app.apis.email_generator.urls")),
    path("v1/proposal-generator/", include("app.apis.proposal_generator.urls")),
    path("v1/lead-discovery/", include("app.apis.lead_discovery.urls")),
    path("v1/semantic-search/", include("app.apis.semantic_search.urls")),
    path("v1/meeting-intelligence/", include("app.apis.meeting_intelligence.urls")),
    path("v1/rag-chatbot/", include("app.apis.rag_chatbot.urls")),
    path("v1/business-card/", include("app.apis.business_card.urls")),
    path("email-generator/", EmailGeneratorPageView.as_view(), name="email-generator-page"),
    path("proposal-generator/", ProposalGeneratorPageView.as_view(), name="proposal-generator-page"),
    path("lead-discovery/", LeadDiscoveryPageView.as_view(), name="lead-discovery-page"),
    path("semantic-search/", SemanticSearchPageView.as_view(), name="semantic-search-page"),
    path("meeting-intelligence/", MeetingIntelligencePageView.as_view(), name="meeting-intelligence-page"),
    path("rag-chatbot/", RAGChatbotPageView.as_view(), name="rag-chatbot-page"),
    path("business-card/", BusinessCardPageView.as_view(), name="business-card-page"),
]
