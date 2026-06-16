from pathlib import Path

from django.conf import settings
from rest_framework import serializers

from app.models import Client, Deal, Meeting, MeetingAINote

from .constants import ALLOWED_MEETING_UPLOAD_EXTENSIONS


class MeetingUploadSerializer(serializers.Serializer):
    client_id = serializers.IntegerField(required=True, min_value=1)
    deal_id = serializers.IntegerField(required=False, min_value=1, allow_null=True)
    title = serializers.CharField(required=True, allow_blank=False, max_length=255)
    scheduled_at = serializers.DateTimeField(required=False, allow_null=True)
    recording_file = serializers.FileField(required=True)

    def validate_recording_file(self, uploaded_file):
        extension = Path(uploaded_file.name).suffix.lower()

        if extension not in ALLOWED_MEETING_UPLOAD_EXTENSIONS:
            allowed = ", ".join(sorted(ALLOWED_MEETING_UPLOAD_EXTENSIONS))
            raise serializers.ValidationError(f"Unsupported file type. Allowed types: {allowed}.")

        max_bytes = settings.MEETING_UPLOAD_MAX_MB * 1024 * 1024
        if uploaded_file.size > max_bytes:
            raise serializers.ValidationError(
                f"File size cannot exceed {settings.MEETING_UPLOAD_MAX_MB} MB."
            )

        return uploaded_file

    def validate(self, attrs):
        try:
            client = Client.objects.get(pk=attrs["client_id"])
        except Client.DoesNotExist as error:
            raise serializers.ValidationError({"client_id": "Selected client was not found."}) from error

        deal = None
        deal_id = attrs.get("deal_id")
        if deal_id:
            try:
                deal = Deal.objects.select_related("client").get(pk=deal_id)
            except Deal.DoesNotExist as error:
                raise serializers.ValidationError({"deal_id": "Selected deal was not found."}) from error

            if deal.client_id != client.id:
                raise serializers.ValidationError(
                    {"deal_id": "Selected deal does not belong to the selected client."}
                )

        attrs["client"] = client
        attrs["deal"] = deal
        return attrs

    def create(self, validated_data):
        request = self.context.get("request")
        uploaded_file = validated_data["recording_file"]

        return Meeting.objects.create(
            client=validated_data["client"],
            deal=validated_data.get("deal"),
            title=validated_data["title"],
            scheduled_at=validated_data.get("scheduled_at"),
            recording_file=uploaded_file,
            recording_original_name=uploaded_file.name,
            status="completed",
            processing_status="uploaded",
            created_by=request.user if request and request.user.is_authenticated else None,
            connected_by=request.user if request and request.user.is_authenticated else None,
        )


class MeetingAINoteSerializer(serializers.ModelSerializer):
    note_type_display = serializers.CharField(source="get_note_type_display", read_only=True)

    class Meta:
        model = MeetingAINote
        fields = [
            "id",
            "note_type",
            "note_type_display",
            "content",
            "generated_by_ai",
            "created_at",
        ]


class MeetingDetailSerializer(serializers.ModelSerializer):
    client_name = serializers.CharField(source="client.name", read_only=True)
    deal_name = serializers.CharField(source="deal.name", read_only=True)
    recording_url = serializers.SerializerMethodField()
    ai_notes = MeetingAINoteSerializer(many=True, read_only=True)

    class Meta:
        model = Meeting
        fields = [
            "id",
            "title",
            "client",
            "client_name",
            "deal",
            "deal_name",
            "scheduled_at",
            "status",
            "processing_status",
            "processing_error",
            "processed_at",
            "recording_original_name",
            "recording_url",
            "transcript",
            "post_meeting_summary",
            "action_items",
            "follow_up_email_draft",
            "client_context_summary",
            "ai_notes",
            "created_at",
            "updated_at",
        ]

    def get_recording_url(self, obj):
        if not obj.recording_file:
            return None

        try:
            return obj.recording_file.url
        except Exception:
            return None


class MeetingListSerializer(serializers.ModelSerializer):
    client_name = serializers.CharField(source="client.name", read_only=True)
    deal_name = serializers.CharField(source="deal.name", read_only=True)

    class Meta:
        model = Meeting
        fields = [
            "id",
            "title",
            "client_name",
            "deal_name",
            "scheduled_at",
            "status",
            "processing_status",
            "processing_error",
            "processed_at",
            "created_at",
            "updated_at",
        ]


class MeetingStatusSerializer(serializers.ModelSerializer):
    class Meta:
        model = Meeting
        fields = [
            "id",
            "processing_status",
            "processing_error",
            "processed_at",
            "updated_at",
        ]
