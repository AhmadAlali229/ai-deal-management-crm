from rest_framework import serializers

from .models import (
    AuditLog,
    Client,
    ClientHealth,
    Contact,
    Deal,
    EmailDraft,
    EmailReadinessCheck,
    EngagementAction,
    EngagementAlert,
    Meeting,
    MeetingAINote,
    Product,
    Proposal,
    UserPermission,
    UserProfile,
)


class UserProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserProfile
        fields = "__all__"


class ClientSerializer(serializers.ModelSerializer):
    class Meta:
        model = Client
        fields = "__all__"


class ContactSerializer(serializers.ModelSerializer):
    class Meta:
        model = Contact
        fields = "__all__"


class ProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = "__all__"


class DealSerializer(serializers.ModelSerializer):
    class Meta:
        model = Deal
        fields = "__all__"


class ClientHealthSerializer(serializers.ModelSerializer):
    class Meta:
        model = ClientHealth
        fields = "__all__"


class EmailDraftSerializer(serializers.ModelSerializer):
    class Meta:
        model = EmailDraft
        fields = "__all__"


class EmailReadinessCheckSerializer(serializers.ModelSerializer):
    class Meta:
        model = EmailReadinessCheck
        fields = "__all__"


class EngagementAlertSerializer(serializers.ModelSerializer):
    class Meta:
        model = EngagementAlert
        fields = "__all__"


class EngagementActionSerializer(serializers.ModelSerializer):
    class Meta:
        model = EngagementAction
        fields = "__all__"


class MeetingSerializer(serializers.ModelSerializer):
    class Meta:
        model = Meeting
        fields = "__all__"


class MeetingAINoteSerializer(serializers.ModelSerializer):
    class Meta:
        model = MeetingAINote
        fields = "__all__"


class ProposalSerializer(serializers.ModelSerializer):
    class Meta:
        model = Proposal
        fields = "__all__"


class AuditLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = AuditLog
        fields = "__all__"


class UserPermissionSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserPermission
        fields = "__all__"