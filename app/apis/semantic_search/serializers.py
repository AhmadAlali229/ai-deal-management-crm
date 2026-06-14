from django.conf import settings
from rest_framework import serializers

from .constants import SUPPORTED_SOURCE_TYPES


class SemanticSearchSerializer(serializers.Serializer):
    query = serializers.CharField(required=True, allow_blank=False)
    source_types = serializers.ListField(
        child=serializers.ChoiceField(choices=SUPPORTED_SOURCE_TYPES),
        required=False,
        allow_empty=True,
    )
    limit = serializers.IntegerField(
        required=False,
        min_value=1,
    )

    def validate_limit(self, value):
        if value > settings.SEMANTIC_SEARCH_MAX_LIMIT:
            raise serializers.ValidationError(
                f"Limit cannot exceed {settings.SEMANTIC_SEARCH_MAX_LIMIT}."
            )

        return value

    def validate(self, attrs):
        attrs["limit"] = attrs.get("limit") or settings.SEMANTIC_SEARCH_DEFAULT_LIMIT
        attrs["source_types"] = attrs.get("source_types") or []
        return attrs


class SemanticReindexSerializer(serializers.Serializer):
    source_type = serializers.ChoiceField(
        choices=[*SUPPORTED_SOURCE_TYPES, "all"],
        required=True,
    )
    source_id = serializers.IntegerField(required=False, min_value=1)
    limit = serializers.IntegerField(required=False, min_value=1)

    def validate_limit(self, value):
        if value > settings.SEMANTIC_SEARCH_MAX_LIMIT * 100:
            raise serializers.ValidationError(
                f"Limit cannot exceed {settings.SEMANTIC_SEARCH_MAX_LIMIT * 100}."
            )

        return value

    def validate(self, attrs):
        source_type = attrs.get("source_type")
        source_id = attrs.get("source_id")

        if source_type == "all" and source_id:
            raise serializers.ValidationError("source_id cannot be used with source_type=all.")

        if source_type != "all" and not source_id and not attrs.get("limit"):
            raise serializers.ValidationError(
                "Provide source_id for one object, or limit to reindex a source type."
            )

        return attrs
