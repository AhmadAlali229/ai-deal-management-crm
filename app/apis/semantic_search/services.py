import hashlib
from urllib.parse import quote

from django.conf import settings
from django.utils import timezone
from pgvector.django import CosineDistance

from app.models import Client, Deal, LeadCompany, Meeting, Proposal, SemanticDocument

from .constants import SUPPORTED_SOURCE_TYPES
from .embedding_client import generate_embedding


def clean_parts(parts):
    return [str(part).strip() for part in parts if part not in [None, ""] and str(part).strip()]


def join_labeled_parts(parts):
    return "\n".join(
        f"{label}: {value}"
        for label, value in parts
        if value not in [None, ""] and str(value).strip()
    )


def get_content_hash(content):
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


def build_client_document(client):
    title = client.name
    content = join_labeled_parts(
        [
            ("Client", client.name),
            ("Industry", client.industry),
            ("Segment", client.segment),
            ("Status", client.get_status_display()),
            ("Profile", client.main_profile),
            ("Website", client.website),
            ("Country", client.country),
            ("City", client.city),
        ]
    )
    metadata = {
        "client_id": client.id,
        "client_name": client.name,
        "url": f"/clients/?q={quote(client.name)}",
    }
    return title, content, metadata


def build_deal_document(deal):
    title = deal.name
    content = join_labeled_parts(
        [
            ("Deal", deal.name),
            ("Client", deal.client.name),
            ("Product", deal.product.name if deal.product else None),
            ("Value", deal.value),
            ("Stage", deal.get_stage_display()),
            ("Priority", deal.get_priority_display()),
            ("Status", deal.status),
            ("Outside signal", deal.outside_signal),
            ("Notes", deal.notes),
        ]
    )
    metadata = {
        "deal_id": deal.id,
        "client_id": deal.client_id,
        "client_name": deal.client.name,
        "product": deal.product.name if deal.product else None,
        "url": f"/clients/?q={quote(deal.client.name)}",
    }
    return title, content, metadata


def build_proposal_document(proposal):
    title = proposal.title
    content = join_labeled_parts(
        [
            ("Proposal", proposal.title),
            ("Client", proposal.client.name),
            ("Deal", proposal.deal.name if proposal.deal else None),
            ("Product", proposal.product.name if proposal.product else None),
            ("Client summary", proposal.client_summary),
            ("Situation summary", proposal.situation_summary),
            ("Proposed solution", proposal.proposed_solution),
            ("Next step", proposal.next_step),
            ("Status", proposal.get_status_display()),
        ]
    )
    metadata = {
        "proposal_id": proposal.id,
        "client_id": proposal.client_id,
        "client_name": proposal.client.name,
        "pdf_url": get_file_url(proposal.pdf_file),
        "url": f"/proposal-generator/?client_id={proposal.client_id}",
    }
    return title, content, metadata


def build_lead_company_document(company):
    matched_signals = company.matched_signals or []
    title = company.company_name
    content = join_labeled_parts(
        [
            ("Lead company", company.company_name),
            ("Website", company.website),
            ("Industry", company.industry),
            ("Location", company.location),
            ("Product", company.product_key),
            ("Fit score", company.fit_score),
            ("Confidence", company.get_confidence_display()),
            ("Why it fits", company.why_it_fits),
            ("Suggested pitch", company.suggested_pitch),
            ("Matched signals", ", ".join(matched_signals)),
            ("Target market", company.target_market),
            ("City", company.city),
        ]
    )
    metadata = {
        "lead_company_id": company.id,
        "company_name": company.company_name,
        "product_key": company.product_key,
        "website": company.website,
        "url": "/lead-discovery/",
    }
    return title, content, metadata


def build_meeting_document(meeting):
    title = meeting.title
    content = join_labeled_parts(
        [
            ("Meeting", meeting.title),
            ("Client", meeting.client.name),
            ("Deal", meeting.deal.name if meeting.deal else None),
            ("Scheduled at", meeting.scheduled_at),
            ("Transcript", meeting.transcript),
            ("Post-meeting summary", meeting.post_meeting_summary),
            ("Action items", meeting.action_items),
            ("Follow-up email draft", meeting.follow_up_email_draft),
            ("Client context summary", meeting.client_context_summary),
        ]
    )
    metadata = {
        "meeting_id": meeting.id,
        "client_id": meeting.client_id,
        "client_name": meeting.client.name,
        "deal_id": meeting.deal_id,
        "deal_name": meeting.deal.name if meeting.deal else None,
        "url": f"/meeting-intelligence/?meeting_id={meeting.id}",
    }
    return title, content, metadata


SOURCE_CONFIG = {
    "client": {
        "model": Client,
        "queryset": lambda: Client.objects.all(),
        "builder": build_client_document,
    },
    "deal": {
        "model": Deal,
        "queryset": lambda: Deal.objects.select_related("client", "product"),
        "builder": build_deal_document,
    },
    "proposal": {
        "model": Proposal,
        "queryset": lambda: Proposal.objects.select_related("client", "deal", "product"),
        "builder": build_proposal_document,
    },
    "lead_company": {
        "model": LeadCompany,
        "queryset": lambda: LeadCompany.objects.all(),
        "builder": build_lead_company_document,
    },
    "meeting": {
        "model": Meeting,
        "queryset": lambda: Meeting.objects.select_related("client", "deal"),
        "builder": build_meeting_document,
    },
}


def get_file_url(file_field):
    if not file_field:
        return None

    try:
        return file_field.url
    except Exception:
        return None


def build_source_document(source_type, obj):
    return SOURCE_CONFIG[source_type]["builder"](obj)


def get_source_object(source_type, source_id):
    if source_type not in SOURCE_CONFIG:
        raise ValueError(f"Unsupported source_type: {source_type}")

    return SOURCE_CONFIG[source_type]["queryset"]().get(pk=source_id)


def index_source_object(source_type, obj):
    title, content, metadata = build_source_document(source_type, obj)
    content_hash = get_content_hash(content)
    embedding_model = settings.EMBEDDING_MODEL
    lookup = {
        "source_type": source_type,
        "source_id": obj.id,
        "chunk_index": 0,
        "embedding_model": embedding_model,
    }

    existing = SemanticDocument.objects.filter(
        **lookup,
        content_hash=content_hash,
    ).first()

    if existing:
        return {
            "status": "skipped",
            "document": existing,
            "usage": {},
        }

    embedding, usage = generate_embedding(content, task_type="RETRIEVAL_DOCUMENT")
    document, _ = SemanticDocument.objects.update_or_create(
        **lookup,
        defaults={
            "title": title,
            "content": content,
            "content_hash": content_hash,
            "embedding": embedding,
            "metadata": metadata,
            "embedded_at": timezone.now(),
        },
    )

    return {
        "status": "indexed",
        "document": document,
        "usage": usage,
    }


def index_client(client):
    return index_source_object("client", client)


def index_deal(deal):
    return index_source_object("deal", deal)


def index_proposal(proposal):
    return index_source_object("proposal", proposal)


def index_lead_company(company):
    return index_source_object("lead_company", company)


def index_meeting(meeting):
    return index_source_object("meeting", meeting)


def reindex_source(source_type, source_id):
    obj = get_source_object(source_type, source_id)
    return index_source_object(source_type, obj)


def reindex_all_supported_sources(limit=None, source_type="all"):
    source_types = SUPPORTED_SOURCE_TYPES if source_type == "all" else [source_type]
    counts = {
        "indexed": 0,
        "skipped": 0,
        "failed": 0,
        "errors": [],
    }
    processed = 0

    for current_source_type in source_types:
        queryset = SOURCE_CONFIG[current_source_type]["queryset"]()

        for obj in queryset.iterator():
            if limit and processed >= limit:
                return counts

            try:
                result = index_source_object(current_source_type, obj)
                counts[result["status"]] += 1
            except Exception as error:
                counts["failed"] += 1
                counts["errors"].append(
                    {
                        "source_type": current_source_type,
                        "source_id": obj.id,
                        "error": str(error),
                    }
                )

            processed += 1

    return counts


def get_similarity(distance):
    if distance is None:
        return None

    return max(0, min(1, 1 - float(distance)))


def get_preview(content, length=260):
    content = " ".join(content.split())

    if len(content) <= length:
        return content

    return f"{content[:length].rstrip()}..."


def serialize_search_result(document):
    similarity = get_similarity(document.distance)

    return {
        "title": document.title,
        "source_type": document.source_type,
        "source_id": document.source_id,
        "similarity": round(similarity, 4) if similarity is not None else None,
        "preview": get_preview(document.content),
        "metadata": document.metadata,
        "url": document.metadata.get("url"),
    }


def serialize_retrieved_document(document):
    similarity = get_similarity(document.distance)

    return {
        "semantic_document_id": document.id,
        "title": document.title,
        "source_type": document.source_type,
        "source_id": document.source_id,
        "chunk_index": document.chunk_index,
        "content": document.content,
        "similarity": round(similarity, 4) if similarity is not None else None,
        "preview": get_preview(document.content),
        "metadata": document.metadata,
        "url": document.metadata.get("url"),
    }


def retrieve_semantic_documents(query, source_types=None, limit=5):
    query = (query or "").strip()

    if not query:
        raise ValueError("Query is required.")

    if limit > settings.SEMANTIC_SEARCH_MAX_LIMIT:
        limit = settings.SEMANTIC_SEARCH_MAX_LIMIT

    if source_types:
        invalid_source_types = [
            source_type for source_type in source_types if source_type not in SUPPORTED_SOURCE_TYPES
        ]

        if invalid_source_types:
            raise ValueError(f"Unsupported source_types: {', '.join(invalid_source_types)}")

    queryset = SemanticDocument.objects.all()

    if source_types:
        queryset = queryset.filter(source_type__in=source_types)

    if not queryset.exists():
        return {
            "documents": [],
            "usage": {},
            "warning": "No indexed Deal IQ context found. Please run semantic indexing first.",
        }

    embedding, usage = generate_embedding(query, task_type="RETRIEVAL_QUERY")
    documents = (
        queryset.annotate(distance=CosineDistance("embedding", embedding))
        .order_by("distance")[:limit]
    )

    return {
        "documents": [serialize_retrieved_document(document) for document in documents],
        "usage": usage,
        "warning": None,
    }


def search_semantic_documents(query, source_types=None, limit=5):
    retrieval = retrieve_semantic_documents(
        query=query,
        source_types=source_types,
        limit=limit,
    )

    return {
        "results": [
            {
                "title": document["title"],
                "source_type": document["source_type"],
                "source_id": document["source_id"],
                "similarity": document["similarity"],
                "preview": document["preview"],
                "metadata": document["metadata"],
                "url": document["url"],
            }
            for document in retrieval["documents"]
        ],
        "usage": retrieval["usage"],
        "warning": (
            "No semantic documents are indexed yet. Run reindex first."
            if retrieval.get("warning")
            else None
        ),
    }
