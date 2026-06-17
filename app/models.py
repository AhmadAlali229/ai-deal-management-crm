from django.contrib.auth.models import User
from django.db import models
from pgvector.django import VectorField


class UserProfile(models.Model):
    ROLE_CHOICES = [
        ("sales_rep", "Sales Rep"),
        ("sales_manager", "Sales Manager"),
        ("kabi_admin", "KABI Admin"),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    role = models.CharField(max_length=50, choices=ROLE_CHOICES, default="sales_rep")
    department = models.CharField(max_length=100, blank=True, null=True)

    def __str__(self):
        return f"{self.user.username} - {self.role}"

class Client(models.Model):
    STATUS_CHOICES = [
        ("active", "Active"),
        ("upsell_ready", "Upsell Ready"),
        ("stable", "Stable"),
        ("retention_risk", "Retention Risk"),
        ("inactive", "Inactive"),
    ]

    name = models.CharField(max_length=255)
    industry = models.CharField(max_length=100, blank=True, null=True)
    segment = models.CharField(max_length=100, blank=True, null=True)
    status = models.CharField(max_length=50, choices=STATUS_CHOICES, default="active")
    main_profile = models.TextField(blank=True, null=True)

    website = models.URLField(blank=True, null=True)
    country = models.CharField(max_length=100, blank=True, null=True)
    city = models.CharField(max_length=100, blank=True, null=True)

    last_activity_date = models.DateTimeField(blank=True, null=True)
    next_activity_date = models.DateTimeField(blank=True, null=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Contact(models.Model):
    client = models.ForeignKey(Client, on_delete=models.CASCADE, related_name="contacts")

    name = models.CharField(max_length=255)
    title = models.CharField(max_length=150, blank=True, null=True)
    email = models.EmailField(blank=True, null=True)
    phone = models.CharField(max_length=50, blank=True, null=True)

    is_primary = models.BooleanField(default=False)
    is_decision_maker = models.BooleanField(default=False)

    notes = models.TextField(blank=True, null=True)

    last_activity_date = models.DateTimeField(blank=True, null=True)
    next_activity_date = models.DateTimeField(blank=True, null=True)

    class Meta:
        ordering = ["client", "name"]

    def __str__(self):
        return f"{self.name} - {self.client.name}"

class Product(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True, null=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name

class Deal(models.Model):
    PRIORITY_CHOICES = [
        ("low", "Low"),
        ("medium", "Medium"),
        ("high", "High"),
    ]

    STAGE_CHOICES = [
        ("discovery", "Discovery"),
        ("proposal", "Proposal"),
        ("technical_review", "Technical Review"),
        ("negotiation", "Negotiation"),
        ("closed_won", "Closed Won"),
        ("closed_lost", "Closed Lost"),
    ]

    client = models.ForeignKey(Client, on_delete=models.CASCADE, related_name="deals")
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name="deals")
    owner = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="owned_deals")

    name = models.CharField(max_length=255)
    value = models.DecimalField(max_digits=12, decimal_places=2, blank=True, null=True)

    stage = models.CharField(max_length=50, choices=STAGE_CHOICES, default="discovery")
    priority = models.CharField(max_length=20, choices=PRIORITY_CHOICES, default="medium")
    status = models.CharField(max_length=100, blank=True, null=True)
    outside_signal = models.CharField(max_length=255, blank=True, null=True)
    expected_close_date = models.DateField(blank=True, null=True)
    notes = models.TextField(blank=True, null=True)

    last_activity_date = models.DateTimeField(blank=True, null=True)
    next_activity_date = models.DateTimeField(blank=True, null=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.client.name} - {self.product.name} - {self.name}"

class ClientHealth(models.Model):
    client = models.OneToOneField(
        Client,
        on_delete=models.CASCADE,
        related_name="health"
    )

    health_score = models.PositiveIntegerField(default=0)
    retention_likelihood = models.PositiveIntegerField(default=0)
    churn_risk = models.PositiveIntegerField(default=0)
    expansion_potential = models.PositiveIntegerField(default=0)

    ai_summary = models.TextField(blank=True, null=True)
    risk_reason = models.TextField(blank=True, null=True)
    recommended_action = models.TextField(blank=True, null=True)

    usage_momentum = models.PositiveIntegerField(default=0)
    engagement_depth = models.PositiveIntegerField(default=0)
    support_risk = models.PositiveIntegerField(default=0)
    renewal_timing = models.PositiveIntegerField(default=0)
    commercial_value = models.PositiveIntegerField(default=0)
    health_signal = models.PositiveIntegerField(default=0)

    last_analyzed_at = models.DateTimeField(blank=True, null=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-health_score"]

    def __str__(self):
        return f"{self.client.name} - Health {self.health_score}"

class EmailDraft(models.Model):
    STATUS_CHOICES = [
        ("draft", "Draft"),
        ("ready", "Ready"),
        ("archived", "Archived"),
    ]

    TONE_CHOICES = [
        ("warm", "Warm"),
        ("consultative", "Consultative"),
        ("formal", "Formal"),
        ("follow_up", "Follow Up"),
    ]

    client = models.ForeignKey(
        Client,
        on_delete=models.CASCADE,
        related_name="email_drafts"
    )

    contact = models.ForeignKey(
        Contact,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="email_drafts"
    )

    deal = models.ForeignKey(
        Deal,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="email_drafts"
    )

    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_email_drafts"
    )

    subject = models.CharField(max_length=255, blank=True, null=True)

    objective = models.CharField(max_length=150, blank=True, null=True)
    tone = models.CharField(max_length=50, choices=TONE_CHOICES, default="warm")

    customer_context = models.TextField(blank=True, null=True)
    first_draft = models.TextField(blank=True, null=True)
    ai_generated_draft = models.TextField(blank=True, null=True)
    final_draft = models.TextField(blank=True, null=True)

    status = models.CharField(max_length=50, choices=STATUS_CHOICES, default="draft")

    saved_at = models.DateTimeField(blank=True, null=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]

    def __str__(self):
        return f"{self.client.name} - {self.subject or 'Email Draft'}"


class EmailReadinessCheck(models.Model):
    email_draft = models.ForeignKey(
        EmailDraft,
        on_delete=models.CASCADE,
        related_name="readiness_checks"
    )

    title = models.CharField(max_length=255)
    is_checked = models.BooleanField(default=False)

    checked_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="checked_email_items"
    )

    checked_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return f"{self.email_draft.client.name} - {self.title}"

class EngagementAlert(models.Model):
    PRIORITY_CHOICES = [
        ("low", "Low"),
        ("medium", "Medium"),
        ("high", "High"),
    ]

    STATUS_CHOICES = [
        ("open", "Open"),
        ("in_progress", "In Progress"),
        ("completed", "Completed"),
        ("dismissed", "Dismissed"),
    ]

    ALERT_TYPE_CHOICES = [
        ("no_reply", "No Reply"),
        ("deal_stuck", "Deal Stuck"),
        ("budget_risk", "Budget Risk"),
        ("proposal_opened", "Proposal Opened"),
        ("security_checklist", "Security Checklist Pending"),
        ("meeting_follow_up", "Meeting Follow Up"),
        ("outside_system_signal", "Outside System Signal"),
    ]

    client = models.ForeignKey(
        Client,
        on_delete=models.CASCADE,
        related_name="engagement_alerts"
    )

    deal = models.ForeignKey(
        Deal,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="engagement_alerts"
    )

    alert_type = models.CharField(max_length=50, choices=ALERT_TYPE_CHOICES)
    priority = models.CharField(max_length=20, choices=PRIORITY_CHOICES, default="medium")
    status = models.CharField(max_length=50, choices=STATUS_CHOICES, default="open")

    title = models.CharField(max_length=255)
    description = models.TextField(blank=True, null=True)

    outside_signal = models.CharField(max_length=255, blank=True, null=True)
    recommended_action = models.TextField(blank=True, null=True)

    due_date = models.DateField(blank=True, null=True)

    assigned_to = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_engagement_alerts"
    )

    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_engagement_alerts"
    )

    completed_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="completed_engagement_alerts"
    )

    completed_at = models.DateTimeField(blank=True, null=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.client.name} - {self.title}"


class EngagementAction(models.Model):
    ACTION_TYPE_CHOICES = [
        ("note", "Note"),
        ("call", "Call"),
        ("email", "Email"),
        ("meeting", "Meeting"),
        ("task", "Task"),
        ("completed", "Completed"),
    ]

    alert = models.ForeignKey(
        EngagementAlert,
        on_delete=models.CASCADE,
        related_name="actions"
    )

    action_type = models.CharField(max_length=50, choices=ACTION_TYPE_CHOICES, default="note")
    notes = models.TextField()

    attachment = models.FileField(
        upload_to="engagement_attachments/",
        blank=True,
        null=True
    )

    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="engagement_actions"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.alert.client.name} - {self.action_type}"

class Meeting(models.Model):
    STATUS_CHOICES = [
        ("scheduled", "Scheduled"),
        ("connected", "Connected"),
        ("completed", "Completed"),
        ("cancelled", "Cancelled"),
    ]

    PROCESSING_STATUS_CHOICES = [
        ("uploaded", "Uploaded"),
        ("processing", "Processing"),
        ("completed", "Completed"),
        ("failed", "Failed"),
    ]

    client = models.ForeignKey(
        Client,
        on_delete=models.CASCADE,
        related_name="meetings"
    )

    deal = models.ForeignKey(
        Deal,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="meetings"
    )

    title = models.CharField(max_length=255)
    meeting_link = models.URLField(blank=True, null=True)
    recording_file = models.FileField(
        upload_to="meeting_recordings/",
        blank=True,
        null=True
    )
    recording_original_name = models.CharField(max_length=255, blank=True, null=True)

    status = models.CharField(
        max_length=50,
        choices=STATUS_CHOICES,
        default="scheduled"
    )
    processing_status = models.CharField(
        max_length=50,
        choices=PROCESSING_STATUS_CHOICES,
        default="uploaded"
    )
    processing_error = models.TextField(blank=True, null=True)

    scheduled_at = models.DateTimeField(blank=True, null=True)
    processed_at = models.DateTimeField(blank=True, null=True)

    pre_meeting_summary = models.TextField(blank=True, null=True)
    client_context_summary = models.TextField(blank=True, null=True)

    transcript = models.TextField(blank=True, null=True)
    post_meeting_summary = models.TextField(blank=True, null=True)

    action_items = models.TextField(blank=True, null=True)
    follow_up_email_draft = models.TextField(blank=True, null=True)

    connected_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="connected_meetings"
    )

    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_meetings"
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-scheduled_at", "-created_at"]

    def __str__(self):
        return f"{self.client.name} - {self.title}"


class MeetingAINote(models.Model):
    NOTE_TYPE_CHOICES = [
        ("live_note", "Live Note"),
        ("talking_point", "Talking Point"),
        ("objection", "Objection"),
        ("next_step", "Next Step"),
        ("risk", "Risk"),
        ("key_discussion_points", "Key Discussion Points"),
        ("risks", "Risks"),
        ("opportunities", "Opportunities"),
        ("pain_points", "Pain Points"),
        ("objections", "Objections"),
        ("buying_signals", "Buying Signals"),
        ("next_steps", "Next Steps"),
        ("deal_update_suggestion", "Deal Update Suggestion"),
        ("client_health_signal", "Client Health Signal"),
    ]

    meeting = models.ForeignKey(
        Meeting,
        on_delete=models.CASCADE,
        related_name="ai_notes"
    )

    note_type = models.CharField(
        max_length=50,
        choices=NOTE_TYPE_CHOICES,
        default="live_note"
    )

    content = models.TextField()

    generated_by_ai = models.BooleanField(default=True)

    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="meeting_notes_created"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]

    def __str__(self):
        return f"{self.meeting.title} - {self.note_type}"

class Proposal(models.Model):
    STATUS_CHOICES = [
        ("draft", "Draft"),
        ("ready", "Ready"),
        ("downloaded", "Downloaded"),
        ("archived", "Archived"),
    ]

    client = models.ForeignKey(
        Client,
        on_delete=models.CASCADE,
        related_name="proposals"
    )

    deal = models.ForeignKey(
        Deal,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="proposals"
    )

    product = models.ForeignKey(
        Product,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="proposals"
    )

    generated_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="generated_proposals"
    )

    title = models.CharField(max_length=255)

    client_summary = models.TextField(blank=True, null=True)
    situation_summary = models.TextField(blank=True, null=True)
    proposed_solution = models.TextField(blank=True, null=True)
    next_step = models.TextField(blank=True, null=True)

    pdf_file = models.FileField(
        upload_to="proposal_pdfs/",
        blank=True,
        null=True
    )

    status = models.CharField(
        max_length=50,
        choices=STATUS_CHOICES,
        default="draft"
    )

    downloaded_at = models.DateTimeField(blank=True, null=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]

    def __str__(self):
        return f"{self.client.name} - {self.title}"

class AuditLog(models.Model):
    ACTION_CHOICES = [
        ("created", "Created"),
        ("updated", "Updated"),
        ("deleted", "Deleted"),
        ("completed", "Completed"),
        ("generated", "Generated"),
        ("downloaded", "Downloaded"),
        ("login", "Login"),
        ("logout", "Logout"),
        ("password_reset", "Password Reset"),
        ("permission_changed", "Permission Changed"),
        ("status_changed", "Status Changed"),
        ("note_added", "Note Added"),
        ("attachment_added", "Attachment Added"),
    ]

    MODULE_CHOICES = [
        ("auth", "Authentication"),
        ("client", "Client"),
        ("contact", "Contact"),
        ("product", "Product"),
        ("deal", "Deal"),
        ("client_health", "Client Health"),
        ("email", "AI Email Drafting"),
        ("engagement", "Engagement"),
        ("meeting", "Meeting Intelligence"),
        ("proposal", "Proposal PDF"),
        ("settings", "Settings"),
        ("opportunity_radar", "Opportunity Radar"),
        ("chatbot", "Ask Joe Chatbot"),
    ]

    user = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="audit_logs"
    )

    action = models.CharField(max_length=50, choices=ACTION_CHOICES)
    module = models.CharField(max_length=50, choices=MODULE_CHOICES)

    title = models.CharField(max_length=255)
    description = models.TextField(blank=True, null=True)

    object_id = models.PositiveIntegerField(blank=True, null=True)
    object_repr = models.CharField(max_length=255, blank=True, null=True)

    old_value = models.TextField(blank=True, null=True)
    new_value = models.TextField(blank=True, null=True)

    ip_address = models.GenericIPAddressField(blank=True, null=True)
    user_agent = models.TextField(blank=True, null=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        username = self.user.username if self.user else "System"
        return f"{username} - {self.action} - {self.module}"


class APIUsageLog(models.Model):
    user = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="api_usage_logs",
    )

    feature = models.CharField(max_length=100, db_index=True)
    model_name = models.CharField(max_length=150, blank=True, null=True, db_index=True)

    request_path = models.CharField(max_length=255, blank=True, null=True)
    request_method = models.CharField(max_length=20, blank=True, null=True)

    status_code = models.PositiveIntegerField(blank=True, null=True, db_index=True)
    success = models.BooleanField(default=False, db_index=True)

    input_tokens = models.PositiveIntegerField(default=0)
    output_tokens = models.PositiveIntegerField(default=0)
    total_tokens = models.PositiveIntegerField(default=0)

    error_message = models.TextField(blank=True, null=True)

    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        username = self.user.username if self.user else "Anonymous"
        return f"{username} - {self.feature} - {self.model_name or 'No model'}"


class SemanticDocument(models.Model):
    SOURCE_TYPE_CHOICES = [
        ("client", "Client"),
        ("deal", "Deal"),
        ("proposal", "Proposal"),
        ("lead_company", "Lead Company"),
        ("meeting", "Meeting"),
    ]

    source_type = models.CharField(max_length=50, choices=SOURCE_TYPE_CHOICES, db_index=True)
    source_id = models.PositiveIntegerField(db_index=True)
    chunk_index = models.PositiveIntegerField(default=0)

    title = models.CharField(max_length=255)
    content = models.TextField()
    content_hash = models.CharField(max_length=64, db_index=True)

    embedding = VectorField(dimensions=768)
    embedding_model = models.CharField(max_length=150, db_index=True)
    metadata = models.JSONField(default=dict, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    embedded_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        ordering = ["source_type", "source_id", "chunk_index"]
        unique_together = (
            "source_type",
            "source_id",
            "chunk_index",
            "embedding_model",
        )
        indexes = [
            models.Index(fields=["source_type"]),
            models.Index(fields=["source_id"]),
            models.Index(fields=["embedding_model"]),
            models.Index(fields=["content_hash"]),
        ]

    def __str__(self):
        return f"{self.get_source_type_display()} {self.source_id} - {self.title}"


class RAGChatSession(models.Model):
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="rag_chat_sessions"
    )
    title = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]

    def __str__(self):
        return f"{self.user.username} - {self.title}"


class RAGChatMessage(models.Model):
    ROLE_CHOICES = [
        ("user", "User"),
        ("assistant", "Assistant"),
        ("system", "System"),
    ]

    session = models.ForeignKey(
        RAGChatSession,
        on_delete=models.CASCADE,
        related_name="messages"
    )
    role = models.CharField(max_length=20, choices=ROLE_CHOICES)
    content = models.TextField()
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]

    def __str__(self):
        return f"{self.session.title} - {self.role}"


class RAGChatSource(models.Model):
    message = models.ForeignKey(
        RAGChatMessage,
        on_delete=models.CASCADE,
        related_name="sources"
    )
    semantic_document = models.ForeignKey(
        SemanticDocument,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="rag_chat_sources"
    )
    source_type = models.CharField(max_length=50, db_index=True)
    source_id = models.PositiveIntegerField(db_index=True)
    chunk_index = models.PositiveIntegerField(default=0)
    title = models.CharField(max_length=255)
    similarity = models.FloatField(blank=True, null=True)
    preview = models.TextField(blank=True, null=True)
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-similarity", "created_at"]

    def __str__(self):
        return f"{self.source_type} {self.source_id} - {self.title}"


class UserPermission(models.Model):
    PERMISSION_CHOICES = [
        ("view_clients", "View Clients"),
        ("edit_clients", "Edit Clients"),
        ("view_client_health", "View Client Health"),
        ("use_opportunity_radar", "Use Opportunity Radar"),
        ("use_ai_email", "Use AI Email Drafting"),
        ("manage_engagement", "Manage Engagement"),
        ("use_meeting_intelligence", "Use Meeting Intelligence"),
        ("generate_proposals", "Generate Proposals"),
        ("download_proposals", "Download Proposals"),
        ("use_chatbot", "Use Ask Joe Chatbot"),
        ("view_audit_logs", "View Audit Logs"),
        ("manage_users", "Manage Users"),
        ("manage_permissions", "Manage Permissions"),
        ("system_settings", "System Settings"),
    ]

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="custom_permissions"
    )

    permission = models.CharField(
        max_length=100,
        choices=PERMISSION_CHOICES
    )

    is_enabled = models.BooleanField(default=True)

    granted_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="granted_permissions"
    )

    granted_at = models.DateTimeField(auto_now_add=True)

    notes = models.TextField(blank=True, null=True)

    class Meta:
        unique_together = ("user", "permission")
        ordering = ["user", "permission"]

    def __str__(self):
        status = "Enabled" if self.is_enabled else "Disabled"
        return f"{self.user.username} - {self.permission} - {status}"
    


class LeadCompany(models.Model):
    PRODUCT_CHOICES = [
        ("hyrdd", "Hyrdd"),
        ("inviews", "inviews"),
        ("jobbit", "jobbit"),
    ]

    CONFIDENCE_CHOICES = [
        ("low", "Low"),
        ("medium", "Medium"),
        ("high", "High"),
    ]

    product_key = models.CharField(max_length=50, choices=PRODUCT_CHOICES)
    company_name = models.CharField(max_length=255)
    website = models.URLField(blank=True, null=True)
    industry = models.CharField(max_length=255, blank=True, null=True)
    location = models.CharField(max_length=255, blank=True, null=True)

    fit_score = models.PositiveSmallIntegerField(default=0)
    confidence = models.CharField(
        max_length=20,
        choices=CONFIDENCE_CHOICES,
        default="low",
    )

    why_it_fits = models.TextField(blank=True, null=True)
    suggested_pitch = models.TextField(blank=True, null=True)
    matched_signals = models.JSONField(default=list, blank=True)

    source_provider = models.CharField(max_length=50, default="tavily")
    target_market = models.CharField(max_length=100, default="Saudi Arabia")
    city = models.CharField(max_length=100, blank=True, null=True)

    last_discovered_at = models.DateTimeField(auto_now_add=True)
    last_verified_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("company_name", "website")
        ordering = ["-fit_score", "-last_verified_at"]

    def __str__(self):
        return f"{self.company_name} - {self.product_key}"


class LeadCompanyContactStatus(models.Model):
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="lead_contact_statuses",
    )
    company = models.ForeignKey(
        LeadCompany,
        on_delete=models.CASCADE,
        related_name="contact_statuses",
    )
    is_contacted = models.BooleanField(default=False)
    contacted_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("user", "company")
        ordering = ["-updated_at"]

    def __str__(self):
        status = "Contacted" if self.is_contacted else "Not Contacted"
        return f"{self.user.username} - {self.company.company_name} - {status}"


class LeadSource(models.Model):
    company = models.ForeignKey(
        LeadCompany,
        related_name="sources",
        on_delete=models.CASCADE,
    )
    title = models.CharField(max_length=500, blank=True, null=True)
    url = models.URLField()
    snippet = models.TextField(blank=True, null=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("company", "url")

    def __str__(self):
        return self.url


class LeadPerson(models.Model):
    CONFIDENCE_CHOICES = [
        ("low", "Low"),
        ("medium", "Medium"),
        ("high", "High"),
    ]

    company = models.ForeignKey(
        LeadCompany,
        related_name="people",
        on_delete=models.CASCADE,
    )

    name = models.CharField(max_length=255, blank=True, null=True)
    title = models.CharField(max_length=255, blank=True, null=True)
    email = models.EmailField(blank=True, null=True)
    phone = models.CharField(max_length=50, blank=True, null=True)
    linkedin_url = models.URLField(blank=True, null=True)

    confidence = models.CharField(
        max_length=20,
        choices=CONFIDENCE_CHOICES,
        default="low",
    )

    source = models.URLField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("company", "name", "linkedin_url")

    def __str__(self):
        return f"{self.name} - {self.company.company_name}"


# ─── Activity Feature ────────────────────────────────────────────────────────

class ActivityType(models.Model):
    name = models.CharField(max_length=100)
    icon = models.CharField(max_length=50, blank=True, null=True)
    color = models.CharField(max_length=20, blank=True, null=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="custom_activity_types",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("name", "created_by")
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} ({self.created_by.username})"


class Activity(models.Model):
    TYPE_CHOICES = [
        ("call", "Call"),
        ("meeting", "Meeting"),
        ("task", "Task"),
        ("deadline", "Deadline"),
        ("email", "Email"),
        ("lunch", "Lunch"),
        ("custom", "Custom"),
    ]

    STATUS_CHOICES = [
        ("scheduled", "Scheduled"),
        ("done", "Done"),
        ("cancelled", "Cancelled"),
    ]

    title = models.CharField(max_length=255)
    type = models.CharField(max_length=50, choices=TYPE_CHOICES)
    type_label = models.CharField(max_length=100, blank=True, null=True)
    status = models.CharField(max_length=50, choices=STATUS_CHOICES, default="scheduled")

    due_date = models.DateTimeField()
    duration_minutes = models.PositiveIntegerField(default=30)
    is_busy = models.BooleanField(default=False)

    note = models.TextField(blank=True, null=True)
    description = models.TextField(blank=True, null=True)
    location = models.CharField(max_length=255, blank=True, null=True)

    owner = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="owned_activities",
    )

    marked_done_at = models.DateTimeField(blank=True, null=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["due_date"]

    def __str__(self):
        return f"{self.title} ({self.type}) - {self.status}"


class ActivityLink(models.Model):
    LINKED_TYPE_CHOICES = [
        ("deal", "Deal"),
        ("contact", "Contact"),
        ("organization", "Organization"),
        ("lead", "Lead"),
    ]

    activity = models.ForeignKey(
        Activity,
        on_delete=models.CASCADE,
        related_name="links",
    )
    linked_type = models.CharField(max_length=50, choices=LINKED_TYPE_CHOICES)
    linked_id = models.PositiveIntegerField()

    class Meta:
        unique_together = ("activity", "linked_type", "linked_id")
        indexes = [
            models.Index(fields=["linked_type", "linked_id"]),
        ]

    def __str__(self):
        return f"Activity {self.activity_id} → {self.linked_type}:{self.linked_id}"


class ActivityGuest(models.Model):
    activity = models.ForeignKey(
        Activity,
        on_delete=models.CASCADE,
        related_name="guests",
    )
    email = models.EmailField()
    name = models.CharField(max_length=255, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("activity", "email")
        ordering = ["email"]

    def __str__(self):
        return f"{self.email} → Activity {self.activity_id}"
