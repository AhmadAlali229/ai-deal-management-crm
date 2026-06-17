from django.conf import settings
from rest_framework import serializers as drf_serializers
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from drf_spectacular.utils import OpenApiExample, extend_schema, inline_serializer

from utils.groq_client import create_api_usage_log
from utils.slack import notify_exception, send_message_to_slack

from .constants import INDEX_FEATURE_NAME, SEARCH_FEATURE_NAME
from .embedding_client import EmbeddingConfigurationError
from .serializers import SemanticReindexSerializer, SemanticSearchSerializer
from .services import reindex_all_supported_sources, reindex_source, search_semantic_documents


def get_usage_value(usage, key):
    return usage.get(key, 0) if usage else 0


@extend_schema(
    tags=["Semantic AI"],
    summary="Search indexed Deal IQ data with Gemini embeddings",
    description="AI-backed endpoint. Embeds the query with Gemini and searches pgvector SemanticDocument rows.",
    request=SemanticSearchSerializer,
    responses={
        200: inline_serializer(
            name="SemanticSearchAIResponse",
            fields={
                "query": drf_serializers.CharField(),
                "results": drf_serializers.ListField(child=drf_serializers.DictField()),
                "warning": drf_serializers.CharField(allow_null=True),
            },
        )
    },
    examples=[
        OpenApiExample(
            "Semantic search request",
            value={
                "query": "clients with retention risk and expansion opportunity",
                "source_types": ["client", "deal", "meeting"],
                "limit": 5,
            },
            request_only=True,
        )
    ],
)
@api_view(["POST"])
@permission_classes([IsAuthenticated])
def semantic_search_api(request):
    serializer = SemanticSearchSerializer(data=request.data)

    if not serializer.is_valid():
        create_api_usage_log(
            request=request,
            feature=SEARCH_FEATURE_NAME,
            status_code=status.HTTP_400_BAD_REQUEST,
            success=False,
            error_message=serializer.errors,
        )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    query = serializer.validated_data["query"]
    source_types = serializer.validated_data["source_types"]
    limit = serializer.validated_data["limit"]

    try:
        search_result = search_semantic_documents(
            query=query,
            source_types=source_types,
            limit=limit,
        )
    except EmbeddingConfigurationError as error:
        create_api_usage_log(
            request=request,
            feature=SEARCH_FEATURE_NAME,
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            success=False,
            error_message=error,
        )
        return Response(
            {
                "query": query,
                "results": [],
                "warning": str(error),
            },
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )
    except ValueError as error:
        create_api_usage_log(
            request=request,
            feature=SEARCH_FEATURE_NAME,
            status_code=status.HTTP_400_BAD_REQUEST,
            success=False,
            error_message=error,
        )
        return Response(
            {
                "query": query,
                "results": [],
                "warning": str(error),
            },
            status=status.HTTP_400_BAD_REQUEST,
        )
    except Exception as error:
        notify_exception("Semantic search failed", error)
        create_api_usage_log(
            request=request,
            feature=SEARCH_FEATURE_NAME,
            model_name=None,
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            success=False,
            error_message=error,
        )
        return Response(
            {
                "query": query,
                "results": [],
                "warning": "Semantic search failed. Please try again later.",
            },
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    usage = search_result.get("usage", {})
    create_api_usage_log(
        request=request,
        feature=SEARCH_FEATURE_NAME,
        model_name=settings.EMBEDDING_MODEL,
        status_code=status.HTTP_200_OK,
        success=True,
        input_tokens=get_usage_value(usage, "input_tokens"),
        total_tokens=get_usage_value(usage, "total_tokens"),
    )

    return Response(
        {
            "query": query,
            "results": search_result["results"],
            "warning": search_result.get("warning"),
        },
        status=status.HTTP_200_OK,
    )


@extend_schema(
    tags=["Semantic AI"],
    summary="Index Deal IQ records into Gemini/pgvector semantic search",
    description="AI-backed endpoint. Generates Gemini embeddings for selected Deal IQ records.",
    request=SemanticReindexSerializer,
    responses={
        200: inline_serializer(
            name="SemanticReindexAIResponse",
            fields={
                "indexed": drf_serializers.IntegerField(),
                "skipped": drf_serializers.IntegerField(),
                "failed": drf_serializers.IntegerField(),
                "errors": drf_serializers.ListField(child=drf_serializers.DictField()),
            },
        )
    },
    examples=[
        OpenApiExample(
            "Reindex request",
            value={"source_type": "all", "limit": 50},
            request_only=True,
        )
    ],
)
@api_view(["POST"])
@permission_classes([IsAuthenticated])
def semantic_reindex_api(request):
    if not request.user.is_staff:
        create_api_usage_log(
            request=request,
            feature=INDEX_FEATURE_NAME,
            status_code=status.HTTP_403_FORBIDDEN,
            success=False,
            error_message="Only staff users can reindex semantic documents.",
        )
        return Response(
            {"detail": "Only staff users can reindex semantic documents."},
            status=status.HTTP_403_FORBIDDEN,
        )

    serializer = SemanticReindexSerializer(data=request.data)

    if not serializer.is_valid():
        create_api_usage_log(
            request=request,
            feature=INDEX_FEATURE_NAME,
            status_code=status.HTTP_400_BAD_REQUEST,
            success=False,
            error_message=serializer.errors,
        )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    source_type = serializer.validated_data["source_type"]
    source_id = serializer.validated_data.get("source_id")
    limit = serializer.validated_data.get("limit")

    try:
        if source_id:
            result = reindex_source(source_type, source_id)
            usage = result.get("usage", {})
            response_data = {
                "indexed": 1 if result["status"] == "indexed" else 0,
                "skipped": 1 if result["status"] == "skipped" else 0,
                "failed": 0,
                "errors": [],
            }
        else:
            response_data = reindex_all_supported_sources(
                limit=limit,
                source_type=source_type,
            )
            usage = {}

        if response_data.get("failed"):
            send_message_to_slack(
                "Semantic reindex completed with failures",
                response_data,
            )

        create_api_usage_log(
            request=request,
            feature=INDEX_FEATURE_NAME,
            model_name=settings.EMBEDDING_MODEL,
            status_code=status.HTTP_200_OK,
            success=response_data.get("failed", 0) == 0,
            input_tokens=get_usage_value(usage, "input_tokens"),
            total_tokens=get_usage_value(usage, "total_tokens"),
            error_message=response_data.get("errors") if response_data.get("failed") else None,
        )

        return Response(response_data, status=status.HTTP_200_OK)

    except EmbeddingConfigurationError as error:
        create_api_usage_log(
            request=request,
            feature=INDEX_FEATURE_NAME,
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            success=False,
            error_message=error,
        )
        return Response(
            {"detail": str(error)},
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )
    except Exception as error:
        notify_exception("Semantic reindex failed", error)
        create_api_usage_log(
            request=request,
            feature=INDEX_FEATURE_NAME,
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            success=False,
            error_message=error,
        )
        return Response(
            {"detail": "Semantic reindex failed. Please try again later."},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )
