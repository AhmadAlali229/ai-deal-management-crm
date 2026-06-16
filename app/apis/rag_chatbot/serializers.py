from django.conf import settings
from rest_framework import serializers

from app.apis.semantic_search.constants import SUPPORTED_SOURCE_TYPES
from app.models import RAGChatMessage, RAGChatSession, RAGChatSource


class RAGAskSerializer(serializers.Serializer):
    question = serializers.CharField(required=True, allow_blank=False)
    session_id = serializers.IntegerField(required=False, min_value=1)
    source_types = serializers.ListField(
        child=serializers.ChoiceField(choices=SUPPORTED_SOURCE_TYPES),
        required=False,
        allow_empty=True,
    )
    limit = serializers.IntegerField(required=False, min_value=1)

    def validate_limit(self, value):
        if value > settings.RAG_MAX_LIMIT:
            raise serializers.ValidationError(f"Limit cannot exceed {settings.RAG_MAX_LIMIT}.")

        return value

    def validate(self, attrs):
        attrs["source_types"] = attrs.get("source_types") or []
        attrs["limit"] = attrs.get("limit") or settings.RAG_DEFAULT_LIMIT
        return attrs


class RAGChatSourceSerializer(serializers.ModelSerializer):
    url = serializers.SerializerMethodField()

    class Meta:
        model = RAGChatSource
        fields = [
            "id",
            "source_type",
            "source_id",
            "chunk_index",
            "title",
            "similarity",
            "preview",
            "metadata",
            "url",
            "created_at",
        ]

    def get_url(self, obj):
        return (obj.metadata or {}).get("url")


class RAGChatMessageSerializer(serializers.ModelSerializer):
    sources = RAGChatSourceSerializer(many=True, read_only=True)

    class Meta:
        model = RAGChatMessage
        fields = [
            "id",
            "role",
            "content",
            "metadata",
            "sources",
            "created_at",
        ]


class RAGChatSessionListSerializer(serializers.ModelSerializer):
    class Meta:
        model = RAGChatSession
        fields = [
            "id",
            "title",
            "created_at",
            "updated_at",
        ]


class RAGChatSessionDetailSerializer(serializers.ModelSerializer):
    messages = RAGChatMessageSerializer(many=True, read_only=True)

    class Meta:
        model = RAGChatSession
        fields = [
            "id",
            "title",
            "created_at",
            "updated_at",
            "messages",
        ]
