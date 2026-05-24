from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    AuditLogViewSet,
    ClientHealthViewSet,
    ClientViewSet,
    ContactViewSet,
    DealViewSet,
    EmailDraftViewSet,
    EmailReadinessCheckViewSet,
    EngagementActionViewSet,
    EngagementAlertViewSet,
    MeetingAINoteViewSet,
    MeetingViewSet,
    ProductViewSet,
    ProposalViewSet,
    UserPermissionViewSet,
    UserProfileViewSet,
    lead_ranking_api,
    summary_email_api,
)

router = DefaultRouter()
router.register("user-profiles", UserProfileViewSet)
router.register("clients", ClientViewSet)
router.register("contacts", ContactViewSet)
router.register("products", ProductViewSet)
router.register("deals", DealViewSet)
router.register("client-health", ClientHealthViewSet)
router.register("email-drafts", EmailDraftViewSet)
router.register("email-readiness-checks", EmailReadinessCheckViewSet)
router.register("engagement-alerts", EngagementAlertViewSet)
router.register("engagement-actions", EngagementActionViewSet)
router.register("meetings", MeetingViewSet)
router.register("meeting-ai-notes", MeetingAINoteViewSet)
router.register("proposals", ProposalViewSet)
router.register("audit-logs", AuditLogViewSet)
router.register("user-permissions", UserPermissionViewSet)

urlpatterns = [
    path("", include(router.urls)),
    path("ai/summary-email/", summary_email_api, name="summary-email-api"),
    path("ai/lead-ranking/", lead_ranking_api, name="lead-ranking-api"),
]