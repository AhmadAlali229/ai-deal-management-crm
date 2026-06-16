from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from app.apis.semantic_search.embedding_client import EmbeddingConfigurationError
from app.models import RAGChatSession
from utils.groq_client import create_api_usage_log
from utils.slack import notify_exception

from .constants import RAG_CHATBOT_ANSWER_FEATURE
from .serializers import (
    RAGAskSerializer,
    RAGChatSessionDetailSerializer,
    RAGChatSessionListSerializer,
)
from .services import RAGSessionAccessError, ask_rag_chatbot


def get_accessible_sessions(user):
    queryset = RAGChatSession.objects.prefetch_related("messages__sources")

    if user.is_staff:
        return queryset

    return queryset.filter(user=user)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def rag_chatbot_ask_api(request):
    serializer = RAGAskSerializer(data=request.data)

    if not serializer.is_valid():
        create_api_usage_log(
            request=request,
            feature=RAG_CHATBOT_ANSWER_FEATURE,
            status_code=status.HTTP_400_BAD_REQUEST,
            success=False,
            error_message=serializer.errors,
        )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    try:
        result = ask_rag_chatbot(
            user=request.user,
            question=serializer.validated_data["question"],
            session_id=serializer.validated_data.get("session_id"),
            source_types=serializer.validated_data["source_types"],
            limit=serializer.validated_data["limit"],
            request=request,
        )
    except RAGSessionAccessError as error:
        return Response({"detail": str(error)}, status=status.HTTP_404_NOT_FOUND)
    except ValueError as error:
        return Response({"detail": str(error)}, status=status.HTTP_400_BAD_REQUEST)
    except EmbeddingConfigurationError as error:
        notify_exception("RAG chatbot embedding configuration failed", error)
        return Response(
            {"detail": str(error)},
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )
    except Exception as error:
        notify_exception("RAG chatbot ask failed", error)
        return Response(
            {"detail": "RAG chatbot failed. Please try again later."},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    answer_data = result["answer_data"]

    return Response(
        {
            "session_id": result["session"].id,
            "question": serializer.validated_data["question"],
            "answer": answer_data["answer"],
            "confidence": answer_data["confidence"],
            "used_sources": answer_data["used_sources"],
            "suggested_follow_up_questions": answer_data["suggested_follow_up_questions"],
            "sources": result["sources"],
            "message_id": result["assistant_message"].id,
            "warning": result.get("warning"),
        },
        status=status.HTTP_200_OK,
    )


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def rag_chatbot_sessions_api(request):
    sessions = get_accessible_sessions(request.user).order_by("-updated_at")
    serializer = RAGChatSessionListSerializer(sessions, many=True)
    return Response({"sessions": serializer.data}, status=status.HTTP_200_OK)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def rag_chatbot_session_detail_api(request, session_id):
    session = get_accessible_sessions(request.user).filter(pk=session_id).first()

    if not session:
        return Response({"detail": "Chat session was not found."}, status=status.HTTP_404_NOT_FOUND)

    serializer = RAGChatSessionDetailSerializer(session)
    return Response(serializer.data, status=status.HTTP_200_OK)
