from types import SimpleNamespace

from celery import shared_task
from django.contrib.auth import get_user_model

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
