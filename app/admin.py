from django.contrib import admin
from .models import (
    Activity,
    ActivityGuest,
    ActivityLink,
    ActivityType,
    APIUsageLog,
    AuditLog,
    Client,
    ClientHealth,
    Contact,
    Deal,
    EmailDraft,
    EmailReadinessCheck,
    EngagementAction,
    EngagementAlert,
    LeadCompany,
    LeadCompanyContactStatus,
    LeadPerson,
    LeadSource,
    Meeting,
    MeetingAINote,
    Product,
    Proposal,
    RAGChatMessage,
    RAGChatSession,
    RAGChatSource,
    SemanticDocument,
    UserPermission,
    UserProfile,
)
@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "role", "department")
    list_filter = ("role", "department")
    search_fields = ("user__username", "user__email", "department")


@admin.register(Client)
class ClientAdmin(admin.ModelAdmin):
    list_display = ("name", "industry", "segment", "status", "country", "city", "created_at")
    search_fields = ("name", "industry", "segment", "country", "city")
    list_filter = ("status", "industry", "segment", "country")
    readonly_fields = ("created_at", "updated_at")


@admin.register(Contact)
class ContactAdmin(admin.ModelAdmin):
    list_display = ("name", "client", "title", "email", "phone", "is_primary", "is_decision_maker")
    search_fields = ("name", "email", "phone", "client__name", "title")
    list_filter = ("is_primary", "is_decision_maker", "client")

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("name", "is_active")
    search_fields = ("name", "description")
    list_filter = ("is_active",)

@admin.register(Deal)
class DealAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "client",
        "product",
        "stage",
        "priority",
        "status",
        "value",
        "owner",
        "expected_close_date",
        "created_at",
    )
    search_fields = ("name", "client__name", "product__name", "status", "outside_signal")
    list_filter = ("stage", "priority", "product", "expected_close_date")
    readonly_fields = ("created_at", "updated_at")

@admin.register(ClientHealth)
class ClientHealthAdmin(admin.ModelAdmin):
    list_display = (
        "client",
        "health_score",
        "retention_likelihood",
        "churn_risk",
        "expansion_potential",
        "updated_at",
    )

    search_fields = (
        "client__name",
        "ai_summary",
        "risk_reason",
        "recommended_action",
    )

    list_filter = (
        "health_score",
        "retention_likelihood",
        "churn_risk",
        "expansion_potential",
    )

    readonly_fields = ("created_at", "updated_at")

class EmailReadinessCheckInline(admin.TabularInline):
    model = EmailReadinessCheck
    extra = 1


@admin.register(EmailDraft)
class EmailDraftAdmin(admin.ModelAdmin):
    list_display = (
        "subject",
        "client",
        "contact",
        "deal",
        "tone",
        "status",
        "created_by",
        "saved_at",
        "updated_at",
    )

    search_fields = (
        "subject",
        "client__name",
        "contact__name",
        "contact__email",
        "objective",
        "ai_generated_draft",
        "final_draft",
    )

    list_filter = (
        "status",
        "tone",
        "client",
        "created_by",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
    )

    inlines = [EmailReadinessCheckInline]


@admin.register(EmailReadinessCheck)
class EmailReadinessCheckAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "email_draft",
        "is_checked",
        "checked_by",
        "checked_at",
    )

    search_fields = (
        "title",
        "email_draft__subject",
        "email_draft__client__name",
    )

    list_filter = (
        "is_checked",
        "checked_by",
    )

class EngagementActionInline(admin.TabularInline):
    model = EngagementAction
    extra = 1
    readonly_fields = ("created_at",)


@admin.register(EngagementAlert)
class EngagementAlertAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "client",
        "deal",
        "alert_type",
        "priority",
        "status",
        "assigned_to",
        "completed_by",
        "due_date",
        "created_at",
    )

    search_fields = (
        "title",
        "client__name",
        "deal__name",
        "description",
        "outside_signal",
        "recommended_action",
    )

    list_filter = (
        "alert_type",
        "priority",
        "status",
        "assigned_to",
        "completed_by",
        "due_date",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
    )

    inlines = [EngagementActionInline]


@admin.register(EngagementAction)
class EngagementActionAdmin(admin.ModelAdmin):
    list_display = (
        "alert",
        "action_type",
        "created_by",
        "created_at",
    )

    search_fields = (
        "alert__title",
        "alert__client__name",
        "notes",
    )

    list_filter = (
        "action_type",
        "created_by",
        "created_at",
    )

    readonly_fields = ("created_at",)

class MeetingAINoteInline(admin.TabularInline):
    model = MeetingAINote
    extra = 1
    readonly_fields = ("created_at",)


@admin.register(Meeting)
class MeetingAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "client",
        "deal",
        "processing_status",
        "status",
        "scheduled_at",
        "processed_at",
        "connected_by",
        "created_by",
        "created_at",
    )

    search_fields = (
        "title",
        "client__name",
        "deal__name",
        "meeting_link",
        "transcript",
        "pre_meeting_summary",
        "post_meeting_summary",
    )

    list_filter = (
        "status",
        "processing_status",
        "client",
        "scheduled_at",
        "processed_at",
        "connected_by",
        "created_by",
        "created_at",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
        "processed_at",
    )

    inlines = [MeetingAINoteInline]


@admin.register(MeetingAINote)
class MeetingAINoteAdmin(admin.ModelAdmin):
    list_display = (
        "meeting",
        "note_type",
        "generated_by_ai",
        "created_by",
        "created_at",
    )

    search_fields = (
        "meeting__title",
        "meeting__client__name",
        "content",
    )

    list_filter = (
        "note_type",
        "generated_by_ai",
        "created_by",
        "created_at",
    )

    readonly_fields = ("created_at",)

@admin.register(Proposal)
class ProposalAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "client",
        "deal",
        "product",
        "status",
        "generated_by",
        "downloaded_at",
        "updated_at",
    )

    search_fields = (
        "title",
        "client__name",
        "deal__name",
        "product__name",
        "client_summary",
        "situation_summary",
        "proposed_solution",
        "next_step",
    )

    list_filter = (
        "status",
        "client",
        "product",
        "generated_by",
        "downloaded_at",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
    )

@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "user",
        "action",
        "module",
        "object_repr",
        "created_at",
    )

    search_fields = (
        "title",
        "description",
        "object_repr",
        "user__username",
        "user__email",
    )

    list_filter = (
        "action",
        "module",
        "user",
        "created_at",
    )

    readonly_fields = (
        "user",
        "action",
        "module",
        "title",
        "description",
        "object_id",
        "object_repr",
        "old_value",
        "new_value",
        "ip_address",
        "user_agent",
        "created_at",
    )

@admin.register(UserPermission)
class UserPermissionAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "permission",
        "is_enabled",
        "granted_by",
        "granted_at",
    )

    search_fields = (
        "user__username",
        "user__email",
        "permission",
        "notes",
    )

    list_filter = (
        "permission",
        "is_enabled",
        "granted_by",
        "granted_at",
    )

    readonly_fields = (
        "granted_at",
    )


@admin.register(APIUsageLog)
class APIUsageLogAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "feature",
        "model_name",
        "success",
        "status_code",
        "input_tokens",
        "output_tokens",
        "total_tokens",
        "created_at",
    )

    search_fields = (
        "user__username",
        "user__email",
        "feature",
        "model_name",
        "error_message",
        "request_path",
    )

    list_filter = (
        "feature",
        "model_name",
        "success",
        "status_code",
        "created_at",
    )

    readonly_fields = (
        "user",
        "feature",
        "model_name",
        "request_path",
        "request_method",
        "status_code",
        "success",
        "input_tokens",
        "output_tokens",
        "total_tokens",
        "error_message",
        "created_at",
    )


@admin.register(SemanticDocument)
class SemanticDocumentAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "source_type",
        "source_id",
        "embedding_model",
        "embedded_at",
        "updated_at",
    )
    search_fields = (
        "title",
        "content",
        "source_type",
    )
    list_filter = (
        "source_type",
        "embedding_model",
        "embedded_at",
    )
    readonly_fields = (
        "created_at",
        "updated_at",
        "embedded_at",
    )


@admin.register(RAGChatSession)
class RAGChatSessionAdmin(admin.ModelAdmin):
    list_display = ("title", "user", "created_at", "updated_at")
    search_fields = ("title", "user__username", "user__email")
    list_filter = ("created_at", "updated_at")
    readonly_fields = ("created_at", "updated_at")


@admin.register(RAGChatMessage)
class RAGChatMessageAdmin(admin.ModelAdmin):
    list_display = ("session", "role", "created_at")
    search_fields = ("content", "session__title")
    list_filter = ("role", "created_at")
    readonly_fields = ("created_at",)


@admin.register(RAGChatSource)
class RAGChatSourceAdmin(admin.ModelAdmin):
    list_display = (
        "message",
        "source_type",
        "source_id",
        "title",
        "similarity",
        "created_at",
    )
    search_fields = ("title", "preview", "source_type")
    list_filter = ("source_type", "created_at")
    readonly_fields = ("created_at",)


@admin.register(LeadCompany)
class LeadCompanyAdmin(admin.ModelAdmin):
    list_display = (
        "company_name",
        "product_key",
        "fit_score",
        "confidence",
        "industry",
        "location",
        "target_market",
        "city",
        "last_verified_at",
    )
    list_filter = (
        "product_key",
        "confidence",
        "target_market",
        "city",
        "source_provider",
    )
    search_fields = (
        "company_name",
        "website",
        "industry",
        "location",
    )
    ordering = ("-fit_score", "-last_verified_at")


@admin.register(LeadSource)
class LeadSourceAdmin(admin.ModelAdmin):
    list_display = (
        "company",
        "title",
        "url",
        "created_at",
    )
    search_fields = (
        "company__company_name",
        "title",
        "url",
        "snippet",
    )
    list_filter = (
        "created_at",
    )


@admin.register(LeadPerson)
class LeadPersonAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "title",
        "company",
        "confidence",
        "linkedin_url",
        "created_at",
    )
    search_fields = (
        "name",
        "title",
        "company__company_name",
        "linkedin_url",
    )
    list_filter = (
        "confidence",
        "created_at",
    )    


@admin.register(LeadCompanyContactStatus)
class LeadCompanyContactStatusAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "company",
        "is_contacted",
        "contacted_at",
        "updated_at",
    )
    search_fields = (
        "user__username",
        "company__company_name",
    )
    list_filter = (
        "is_contacted",
        "contacted_at",
        "updated_at",
    )


# ─── Activity Feature ─────────────────────────────────────────────────────────

class ActivityLinkInline(admin.TabularInline):
    model = ActivityLink
    extra = 1


class ActivityGuestInline(admin.TabularInline):
    model = ActivityGuest
    extra = 1


@admin.register(Activity)
class ActivityAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "type",
        "status",
        "due_date",
        "duration_minutes",
        "is_busy",
        "owner",
        "marked_done_at",
        "created_at",
    )
    list_filter = ("type", "status", "is_busy", "owner", "due_date")
    search_fields = ("title", "note", "description", "location", "owner__username")
    readonly_fields = ("marked_done_at", "created_at", "updated_at")
    inlines = [ActivityLinkInline, ActivityGuestInline]


@admin.register(ActivityLink)
class ActivityLinkAdmin(admin.ModelAdmin):
    list_display = ("activity", "linked_type", "linked_id")
    list_filter = ("linked_type",)
    search_fields = ("activity__title",)


@admin.register(ActivityGuest)
class ActivityGuestAdmin(admin.ModelAdmin):
    list_display = ("email", "name", "activity", "created_at")
    search_fields = ("email", "name", "activity__title")
    readonly_fields = ("created_at",)


@admin.register(ActivityType)
class ActivityTypeAdmin(admin.ModelAdmin):
    list_display = ("name", "icon", "color", "created_by", "created_at")
    list_filter = ("created_by",)
    search_fields = ("name", "created_by__username")
    readonly_fields = ("created_at", "updated_at")
