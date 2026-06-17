from rest_framework import serializers

from app.models import Client, Contact


class ClientCreateSerializer(serializers.Serializer):
    # Required
    name = serializers.CharField(max_length=255)

    # Optional client fields
    industry   = serializers.CharField(max_length=100,  required=False, allow_blank=True, allow_null=True)
    segment    = serializers.CharField(max_length=100,  required=False, allow_blank=True, allow_null=True)
    status     = serializers.ChoiceField(choices=Client.STATUS_CHOICES, default="active")
    website    = serializers.URLField(required=False, allow_blank=True, allow_null=True)
    country    = serializers.CharField(max_length=100,  required=False, allow_blank=True, allow_null=True)
    city       = serializers.CharField(max_length=100,  required=False, allow_blank=True, allow_null=True)
    main_profile = serializers.CharField(required=False, allow_blank=True, allow_null=True)

    # Optional first contact
    contact_name  = serializers.CharField(max_length=255, required=False, allow_blank=True, allow_null=True)
    contact_title = serializers.CharField(max_length=150, required=False, allow_blank=True, allow_null=True)
    contact_email = serializers.EmailField(required=False, allow_blank=True, allow_null=True)
    contact_phone = serializers.CharField(max_length=50,  required=False, allow_blank=True, allow_null=True)

    def validate_name(self, value):
        if Client.objects.filter(name__iexact=value.strip()).exists():
            raise serializers.ValidationError("A client with this name already exists.")
        return value.strip()


class ClientSerializer(serializers.ModelSerializer):
    health_score = serializers.SerializerMethodField()
    deals_count  = serializers.SerializerMethodField()
    primary_contact = serializers.SerializerMethodField()

    class Meta:
        model = Client
        fields = [
            "id", "name", "industry", "segment", "status",
            "website", "country", "city", "main_profile",
            "health_score", "deals_count", "primary_contact",
            "created_at", "updated_at",
        ]

    def get_health_score(self, obj):
        health = getattr(obj, "health", None)
        return health.health_score if health else None

    def get_deals_count(self, obj):
        return obj.deals.count()

    def get_primary_contact(self, obj):
        contact = obj.contacts.filter(is_primary=True).first() or obj.contacts.first()
        if not contact:
            return None
        return {"id": contact.id, "name": contact.name, "email": contact.email}
