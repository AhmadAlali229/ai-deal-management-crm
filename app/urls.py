from django.contrib.auth.views import (
    LogoutView,
    PasswordResetDoneView,
    PasswordResetConfirmView,
    PasswordResetCompleteView,
    PasswordChangeView,
)
from django.urls import include, path
from django.views.generic import RedirectView, TemplateView

from app.views import (
    ActivitiesPageView,
    BusinessCardPageView,
    ClientsPageView,
    CustomLoginView,
    CustomPasswordResetView,
    SignUpView,
    deep_health_check_view,
    EmailGeneratorPageView,
    health_check_view,
    HomePageView,
    LeadDiscoveryPageView,
    MeetingIntelligencePageView,
    ProfileSettingsView,
    ProposalGeneratorPageView,
    RAGChatbotPageView,
    SemanticSearchPageView,
)

urlpatterns = [
    path("", RedirectView.as_view(url="/login/", permanent=False), name="root"),
    path("login/", CustomLoginView.as_view(template_name="auth/login.html", redirect_authenticated_user=True), name="login"),
    path("signup/", SignUpView.as_view(), name="signup"),
    path("logout/", LogoutView.as_view(), name="logout"),

    # Forgot password — email-based reset flow
    path("password-reset/", CustomPasswordResetView.as_view(
        template_name="auth/password_reset.html",
        email_template_name="auth/password_reset_email.html",
        subject_template_name="auth/password_reset_subject.txt",
    ), name="password_reset"),
    path("password-reset/done/", PasswordResetDoneView.as_view(
        template_name="auth/password_reset_done.html",
    ), name="password_reset_done"),
    path("password-reset/<uidb64>/<token>/", PasswordResetConfirmView.as_view(
        template_name="auth/password_reset_confirm.html",
    ), name="password_reset_confirm"),
    path("password-reset/complete/", PasswordResetCompleteView.as_view(
        template_name="auth/password_reset_complete.html",
    ), name="password_reset_complete"),

    # Change password (for logged-in users from profile page)
    path("password-change/", PasswordChangeView.as_view(
        template_name="auth/password_change.html",
        success_url="/profile/",
    ), name="password_change"),

    path("health/deep/", deep_health_check_view, name="deep-health-check"),
    path("health/", health_check_view, name="health-check"),
    path("home/", HomePageView.as_view(), name="home"),
    path("clients/", ClientsPageView.as_view(), name="clients"),
    path("profile/", ProfileSettingsView.as_view(), name="profile-settings"),
    path("v1/email-generator/", include("app.apis.email_generator.urls")),
    path("v1/proposal-generator/", include("app.apis.proposal_generator.urls")),
    path("v1/lead-discovery/", include("app.apis.lead_discovery.urls")),
    path("v1/semantic-search/", include("app.apis.semantic_search.urls")),
    path("v1/meeting-intelligence/", include("app.apis.meeting_intelligence.urls")),
    path("v1/rag-chatbot/", include("app.apis.rag_chatbot.urls")),
    path("v1/clients/", include("app.apis.clients.urls")),
    path("v1/activities/", include("app.apis.activities.urls")),
    path("v1/activity-types/", include("app.apis.activities.type_urls")),
    path("activities/", ActivitiesPageView.as_view(), name="activities-page"),
    path("v1/business-card/", include("app.apis.business_card.urls")),
    path("email-generator/", EmailGeneratorPageView.as_view(), name="email-generator-page"),
    path("proposal-generator/", ProposalGeneratorPageView.as_view(), name="proposal-generator-page"),
    path("lead-discovery/", LeadDiscoveryPageView.as_view(), name="lead-discovery-page"),
    path("semantic-search/", SemanticSearchPageView.as_view(), name="semantic-search-page"),
    path("meeting-intelligence/", MeetingIntelligencePageView.as_view(), name="meeting-intelligence-page"),
    path("rag-chatbot/", RAGChatbotPageView.as_view(), name="rag-chatbot-page"),
    path("business-card/", BusinessCardPageView.as_view(), name="business-card-page"),
]
