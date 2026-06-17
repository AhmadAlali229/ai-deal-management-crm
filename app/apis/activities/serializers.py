from rest_framework import serializers

from app.models import Activity, ActivityGuest, ActivityLink, ActivityType


class ActivityGuestSerializer(serializers.ModelSerializer):
    class Meta:
        model = ActivityGuest
        fields = ["id", "email", "name", "created_at"]
        read_only_fields = ["id", "created_at"]


class ActivityLinkSerializer(serializers.ModelSerializer):
    class Meta:
        model = ActivityLink
        fields = ["id", "linked_type", "linked_id"]
        read_only_fields = ["id"]


class ActivitySerializer(serializers.ModelSerializer):
    guests = ActivityGuestSerializer(many=True, read_only=True)
    links = ActivityLinkSerializer(many=True, read_only=True)
    owner_username = serializers.SerializerMethodField()

    class Meta:
        model = Activity
        fields = [
            "id",
            "title",
            "type",
            "type_label",
            "status",
            "due_date",
            "duration_minutes",
            "is_busy",
            "note",
            "description",
            "location",
            "owner",
            "owner_username",
            "marked_done_at",
            "created_at",
            "updated_at",
            "guests",
            "links",
        ]
        read_only_fields = ["id", "marked_done_at", "created_at", "updated_at"]

    def get_owner_username(self, obj):
        return obj.owner.username if obj.owner else None


class ActivityWriteSerializer(serializers.Serializer):
    title = serializers.CharField(max_length=255)
    type = serializers.ChoiceField(choices=Activity.TYPE_CHOICES)
    type_label = serializers.CharField(max_length=100, required=False, allow_blank=True, allow_null=True)
    status = serializers.ChoiceField(choices=Activity.STATUS_CHOICES, default="scheduled")
    due_date = serializers.DateTimeField()
    duration_minutes = serializers.IntegerField(min_value=1, default=30)
    is_busy = serializers.BooleanField(default=False)
    note = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    description = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    location = serializers.CharField(max_length=255, required=False, allow_blank=True, allow_null=True)
    owner = serializers.IntegerField(required=False, allow_null=True)

    # primary link (required)
    linked_type = serializers.ChoiceField(choices=ActivityLink.LINKED_TYPE_CHOICES)
    linked_id = serializers.IntegerField(min_value=1)

    # optional extra link (e.g. contact when primary link is deal)
    extra_linked_type = serializers.ChoiceField(
        choices=ActivityLink.LINKED_TYPE_CHOICES, required=False, allow_null=True
    )
    extra_linked_id = serializers.IntegerField(min_value=1, required=False, allow_null=True)

    guests = serializers.ListField(
        child=serializers.DictField(), required=False, default=list
    )

    def validate_guests(self, value):
        validated = []
        seen = set()
        for item in value:
            email = item.get("email", "").strip().lower()
            if not email:
                raise serializers.ValidationError("Each guest must have an email.")
            if email in seen:
                continue
            seen.add(email)
            validated.append({"email": email, "name": item.get("name", "").strip()})
        return validated


class ActivityListQuerySerializer(serializers.Serializer):
    type = serializers.ChoiceField(choices=Activity.TYPE_CHOICES, required=False)
    status = serializers.ChoiceField(choices=Activity.STATUS_CHOICES, required=False)
    due_date_from = serializers.DateTimeField(required=False)
    due_date_to = serializers.DateTimeField(required=False)
    owner = serializers.IntegerField(required=False)
    linked_type = serializers.ChoiceField(
        choices=ActivityLink.LINKED_TYPE_CHOICES, required=False
    )
    linked_id = serializers.IntegerField(required=False)


class ActivityTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = ActivityType
        fields = ["id", "name", "icon", "color", "created_by", "created_at"]
        read_only_fields = ["id", "created_by", "created_at"]


class ActivityTypeWriteSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=100)
    icon = serializers.CharField(max_length=50, required=False, allow_blank=True)
    color = serializers.CharField(max_length=20, required=False, allow_blank=True)
