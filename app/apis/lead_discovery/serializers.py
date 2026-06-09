from rest_framework import serializers
from drf_spectacular.utils import OpenApiTypes, extend_schema_field

from app.models import LeadCompany, LeadCompanyContactStatus, LeadPerson, LeadSource

from .constants import (
    DEFAULT_MAX_RESULTS,
    DEFAULT_TARGET_MARKET,
    MAX_ALLOWED_RESULTS,
    VALID_PRODUCT_KEYS,
)


class LeadSourceSerializer(serializers.ModelSerializer):
    class Meta:
        model = LeadSource
        fields = [
            "title",
            "url",
            "snippet",
            "created_at",
        ]


class LeadPersonSerializer(serializers.ModelSerializer):
    class Meta:
        model = LeadPerson
        fields = [
            "name",
            "title",
            "email",
            "phone",
            "linkedin_url",
            "confidence",
            "source",
            "created_at",
        ]


class LeadCompanySerializer(serializers.ModelSerializer):
    sources = LeadSourceSerializer(many=True, read_only=True)
    people = LeadPersonSerializer(many=True, read_only=True)
    is_contacted = serializers.SerializerMethodField()
    contacted_at = serializers.SerializerMethodField()

    class Meta:
        model = LeadCompany
        fields = [
            "id",
            "product_key",
            "company_name",
            "website",
            "industry",
            "location",
            "fit_score",
            "confidence",
            "why_it_fits",
            "matched_signals",
            "suggested_pitch",
            "source_provider",
            "target_market",
            "city",
            "last_discovered_at",
            "last_verified_at",
            "is_contacted",
            "contacted_at",
            "sources",
            "people",
        ]

    def get_contact_status(self, obj):
        request = self.context.get("request")

        if not request or not request.user.is_authenticated:
            return None

        return LeadCompanyContactStatus.objects.filter(
            user=request.user,
            company=obj,
        ).first()

    @extend_schema_field(OpenApiTypes.BOOL)
    def get_is_contacted(self, obj):
        contact_status = self.get_contact_status(obj)
        return bool(contact_status and contact_status.is_contacted)

    @extend_schema_field(OpenApiTypes.DATETIME)
    def get_contacted_at(self, obj):
        contact_status = self.get_contact_status(obj)

        if not contact_status or not contact_status.contacted_at:
            return None

        return contact_status.contacted_at


class LeadDiscoveryListQuerySerializer(serializers.Serializer):
    product_key = serializers.ChoiceField(
        choices=VALID_PRODUCT_KEYS,
        required=False,
    )
    target_market = serializers.CharField(
        required=False,
        default=DEFAULT_TARGET_MARKET,
        allow_blank=True,
    )
    city = serializers.CharField(
        required=False,
        allow_blank=True,
        allow_null=True,
    )
    limit = serializers.IntegerField(
        required=False,
        default=DEFAULT_MAX_RESULTS,
        min_value=1,
        max_value=MAX_ALLOWED_RESULTS,
    )


class PreviousLeadDiscoveryQuerySerializer(serializers.Serializer):
    product_key = serializers.ChoiceField(
        choices=VALID_PRODUCT_KEYS,
        required=False,
    )
    contacted = serializers.ChoiceField(
        choices=["all", "yes", "no"],
        required=False,
        default="all",
    )
    date_from = serializers.DateField(required=False)
    date_to = serializers.DateField(required=False)


class LeadDiscoveryRefreshSerializer(serializers.Serializer):
    product_key = serializers.ChoiceField(
        choices=VALID_PRODUCT_KEYS,
        required=True,
    )
    target_market = serializers.CharField(
        required=False,
        default=DEFAULT_TARGET_MARKET,
        allow_blank=True,
    )
    city = serializers.CharField(
        required=False,
        allow_blank=True,
        allow_null=True,
    )
    max_results = serializers.IntegerField(
        required=False,
        default=DEFAULT_MAX_RESULTS,
        min_value=1,
        max_value=MAX_ALLOWED_RESULTS,
    )
    include_people = serializers.BooleanField(
        required=False,
        default=True,
    )


class LeadContactStatusSerializer(serializers.Serializer):
    is_contacted = serializers.BooleanField(required=True)
