from types import SimpleNamespace

from celery import shared_task
from django.contrib.auth import get_user_model
from django.utils import timezone

from utils.slack import notify_exception, send_message_to_slack


@shared_task
def send_slack_notification_task(title, text):
    send_message_to_slack(title, text)


@shared_task
def run_lead_discovery_refresh_task(
    product_key,
    target_market,
    city,
    max_results,
    include_people,
    user_id,
    exclude_company_ids=None,
):
    from app.apis.lead_discovery.serializers import LeadCompanySerializer
    from app.apis.lead_discovery.services import refresh_lead_discovery

    try:
        refresh_result = refresh_lead_discovery(
            product_key=product_key,
            target_market=target_market,
            city=city,
            max_results=max_results,
            include_people=include_people,
        )

        saved_companies = refresh_result.get("saved_companies", [])

        if exclude_company_ids:
            excluded_ids = set(exclude_company_ids)
            saved_companies = [
                company for company in saved_companies
                if company.id not in excluded_ids
            ]

        user = get_user_model().objects.filter(pk=user_id).first()
        context = {"request": SimpleNamespace(user=user)} if user else {}
        companies = LeadCompanySerializer(saved_companies, many=True, context=context).data

        return {
            "status": "success",
            "companies": companies,
            "search_queries_used": refresh_result.get("search_queries_used", []),
            "warnings": refresh_result.get("warnings", []),
        }
    except Exception as error:
        notify_exception("Lead discovery background task failed", error)

        return {
            "status": "error",
            "companies": [],
            "search_queries_used": [],
            "warnings": ["Lead discovery failed. Please try again later."],
        }


@shared_task
def process_meeting_recording_task(meeting_id, user_id=None):
    from app.apis.meeting_intelligence.services import (
        generate_meeting_summary,
        save_meeting_intelligence,
        transcribe_meeting_recording,
    )
    from app.apis.semantic_search.services import index_meeting
    from app.models import Meeting

    user = get_user_model().objects.filter(pk=user_id).first() if user_id else None

    try:
        meeting = Meeting.objects.select_related("client", "deal").get(pk=meeting_id)
    except Meeting.DoesNotExist:
        return {"status": "error", "message": "Meeting was not found."}

    try:
        meeting.processing_status = "processing"
        meeting.processing_error = ""
        meeting.save(update_fields=["processing_status", "processing_error", "updated_at"])

        transcript = transcribe_meeting_recording(meeting, user=user)
        meeting.transcript = transcript
        meeting.save(update_fields=["transcript", "updated_at"])

        summary_data = generate_meeting_summary(meeting, user=user)
        save_meeting_intelligence(meeting, summary_data, user=user)

        try:
            index_meeting(meeting)
        except Exception as error:
            notify_exception("Meeting semantic indexing failed", error)

        return {
            "status": "success",
            "meeting_id": meeting.id,
        }
    except Exception as error:
        notify_exception("Meeting intelligence processing failed", error)

        meeting.processing_status = "failed"
        meeting.processing_error = str(error)[:2000]
        meeting.processed_at = timezone.now()
        meeting.save(
            update_fields=[
                "processing_status",
                "processing_error",
                "processed_at",
                "updated_at",
            ]
        )

        return {
            "status": "error",
            "meeting_id": meeting.id,
            "message": "Meeting processing failed.",
        }
