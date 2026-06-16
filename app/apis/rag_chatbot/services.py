from django.conf import settings

from app.apis.semantic_search.services import retrieve_semantic_documents
from app.models import RAGChatMessage, RAGChatSession, RAGChatSource, SemanticDocument
from utils.groq_client import call_groq_json_model, create_api_usage_log
from utils.slack import notify_exception

from .constants import (
    EMPTY_RAG_ANSWER,
    RAG_CHATBOT_ANSWER_FEATURE,
    RAG_CHATBOT_BACKUP_MODEL,
    RAG_CHATBOT_COMPLETION_PARAMS,
    RAG_CHATBOT_PRIMARY_MODEL,
    RAG_CHATBOT_RETRIEVAL_FEATURE,
    RAG_CHATBOT_SYSTEM_PROMPT,
)


class RAGSessionAccessError(PermissionError):
    pass


def get_chat_session(user, session_id=None, question=None):
    if session_id:
        queryset = RAGChatSession.objects.filter(pk=session_id)
        if not user.is_staff:
            queryset = queryset.filter(user=user)

        session = queryset.first()
        if not session:
            raise RAGSessionAccessError("Chat session was not found.")

        return session

    title = (question or "New RAG Chat").strip()
    if len(title) > 80:
        title = f"{title[:77].rstrip()}..."

    return RAGChatSession.objects.create(user=user, title=title or "New RAG Chat")


def retrieve_context_for_question(question, source_types=None, limit=5, request=None):
    try:
        retrieval = retrieve_semantic_documents(
            query=question,
            source_types=source_types,
            limit=limit,
        )
        usage = retrieval.get("usage", {})
        create_api_usage_log(
            request=request,
            feature=RAG_CHATBOT_RETRIEVAL_FEATURE,
            model_name=settings.EMBEDDING_MODEL,
            status_code=200,
            success=True,
            input_tokens=usage.get("input_tokens", 0),
            total_tokens=usage.get("total_tokens", 0),
        )
        return retrieval
    except Exception as error:
        create_api_usage_log(
            request=request,
            feature=RAG_CHATBOT_RETRIEVAL_FEATURE,
            model_name=settings.EMBEDDING_MODEL,
            status_code=503,
            success=False,
            error_message=error,
        )
        raise


def build_context_block(documents, max_chars=None):
    max_chars = max_chars or settings.RAG_CONTEXT_MAX_CHARS
    blocks = []
    used_chars = 0

    for index, document in enumerate(documents, start=1):
        content = (document.get("content") or "").strip()
        header = (
            f"[Source {index}]\n"
            f"Title: {document.get('title')}\n"
            f"Type: {document.get('source_type')}\n"
            f"ID: {document.get('source_id')}\n"
            f"Chunk: {document.get('chunk_index')}\n"
            f"Similarity: {document.get('similarity')}\n"
            "Content:\n"
        )
        remaining = max_chars - used_chars - len(header)

        if remaining <= 0:
            break

        if len(content) > remaining:
            content = f"{content[:remaining].rstrip()}..."

        block = f"{header}{content}"
        blocks.append(block)
        used_chars += len(block)

        if used_chars >= max_chars:
            break

    return "\n\n".join(blocks)


def normalize_answer_response(response_data):
    response_data = response_data or {}
    confidence = response_data.get("confidence")
    if confidence not in ["low", "medium", "high"]:
        confidence = "low"

    used_sources = response_data.get("used_sources") or []
    if not isinstance(used_sources, list):
        used_sources = []

    follow_up_questions = response_data.get("suggested_follow_up_questions") or []
    if not isinstance(follow_up_questions, list):
        follow_up_questions = []

    return {
        "answer": response_data.get("answer") or EMPTY_RAG_ANSWER["answer"],
        "confidence": confidence,
        "used_sources": used_sources,
        "suggested_follow_up_questions": [
            str(question).strip()
            for question in follow_up_questions
            if str(question).strip()
        ],
    }


def build_answer_user_input(question, context_block):
    return f"""
User question:
{question}

Retrieved Deal IQ context:
{context_block}

Instructions:
- Use source numbers like Source 1, Source 2 when explaining where the answer came from.
- If the context is weak or unrelated, say the saved Deal IQ data does not contain enough information.
"""


def generate_rag_answer(question, context_block, request=None):
    user_input = build_answer_user_input(question, context_block)

    try:
        response_data = call_groq_json_model(
            model_name=RAG_CHATBOT_PRIMARY_MODEL,
            system_prompt=RAG_CHATBOT_SYSTEM_PROMPT,
            user_input=user_input,
            groq_params=RAG_CHATBOT_COMPLETION_PARAMS,
            request=request,
            feature=RAG_CHATBOT_ANSWER_FEATURE,
        )
    except Exception as primary_error:
        notify_exception("RAG chatbot primary model failed", primary_error)

        try:
            response_data = call_groq_json_model(
                model_name=RAG_CHATBOT_BACKUP_MODEL,
                system_prompt=RAG_CHATBOT_SYSTEM_PROMPT,
                user_input=user_input,
                groq_params=RAG_CHATBOT_COMPLETION_PARAMS,
                request=request,
                feature=RAG_CHATBOT_ANSWER_FEATURE,
            )
        except Exception as backup_error:
            notify_exception("RAG chatbot backup model failed", backup_error)
            raise

    return normalize_answer_response(response_data)


def serialize_source(document):
    return {
        "semantic_document_id": document.get("semantic_document_id"),
        "title": document.get("title"),
        "source_type": document.get("source_type"),
        "source_id": document.get("source_id"),
        "chunk_index": document.get("chunk_index"),
        "similarity": document.get("similarity"),
        "preview": document.get("preview"),
        "metadata": document.get("metadata") or {},
        "url": document.get("url"),
    }


def save_sources_for_message(message, documents):
    semantic_documents = {
        document.id: document
        for document in SemanticDocument.objects.filter(
            id__in=[
                item.get("semantic_document_id")
                for item in documents
                if item.get("semantic_document_id")
            ]
        )
    }
    source_rows = []

    for document in documents:
        semantic_document_id = document.get("semantic_document_id")
        source_rows.append(
            RAGChatSource(
                message=message,
                semantic_document=semantic_documents.get(semantic_document_id),
                source_type=document.get("source_type"),
                source_id=document.get("source_id"),
                chunk_index=document.get("chunk_index") or 0,
                title=document.get("title") or "Untitled source",
                similarity=document.get("similarity"),
                preview=document.get("preview"),
                metadata=document.get("metadata") or {},
            )
        )

    if source_rows:
        RAGChatSource.objects.bulk_create(source_rows)


def ask_rag_chatbot(*, user, question, session_id=None, source_types=None, limit=5, request=None):
    session = get_chat_session(user=user, session_id=session_id, question=question)
    user_message = RAGChatMessage.objects.create(
        session=session,
        role="user",
        content=question,
        metadata={
            "source_types": source_types or [],
            "limit": limit,
        },
    )

    retrieval = retrieve_context_for_question(
        question=question,
        source_types=source_types,
        limit=limit,
        request=request,
    )
    documents = retrieval.get("documents", [])

    if not documents:
        answer_data = {
            **EMPTY_RAG_ANSWER,
            "answer": retrieval.get("warning") or EMPTY_RAG_ANSWER["answer"],
        }
        create_api_usage_log(
            request=request,
            feature=RAG_CHATBOT_ANSWER_FEATURE,
            model_name=None,
            status_code=200,
            success=True,
        )
    else:
        context_block = build_context_block(documents)
        answer_data = generate_rag_answer(
            question=question,
            context_block=context_block,
            request=request,
        )

    assistant_message = RAGChatMessage.objects.create(
        session=session,
        role="assistant",
        content=answer_data["answer"],
        metadata={
            "confidence": answer_data["confidence"],
            "used_sources": answer_data["used_sources"],
            "suggested_follow_up_questions": answer_data["suggested_follow_up_questions"],
            "retrieval_warning": retrieval.get("warning"),
            "user_message_id": user_message.id,
        },
    )
    save_sources_for_message(assistant_message, documents)
    session.save(update_fields=["updated_at"])

    return {
        "session": session,
        "user_message": user_message,
        "assistant_message": assistant_message,
        "answer_data": answer_data,
        "sources": [serialize_source(document) for document in documents],
        "warning": retrieval.get("warning"),
    }
