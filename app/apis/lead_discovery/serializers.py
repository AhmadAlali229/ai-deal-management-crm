from rest_framework import serializers

from app.models import LeadCompany, LeadPerson, LeadSource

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
            "linkedin_url",
            "confidence",
            "source",
            "created_at",
        ]


class LeadCompanySerializer(serializers.ModelSerializer):
    sources = LeadSourceSerializer(many=True, read_only=True)
    people = LeadPersonSerializer(many=True, read_only=True)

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
            "sources",
            "people",
        ]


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