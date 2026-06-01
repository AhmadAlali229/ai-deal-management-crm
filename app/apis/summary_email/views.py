from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from app.models import Client, Contact, Deal

from .utils import build_summary_email_prompt, generate_summary_email


@api_view(["POST"])
def summary_email_api(request):
    client_id = request.data.get("client_id")
    contact_id = request.data.get("contact_id")
    deal_id = request.data.get("deal_id")

    client = get_object_or_404(Client, id=client_id) if client_id else None
    contact = get_object_or_404(Contact, id=contact_id) if contact_id else None
    deal = get_object_or_404(Deal, id=deal_id) if deal_id else None

    client_name = (
        client.name
        if client
        else request.data.get("client_name", "Not provided")
    )
    contact_name = (
        contact.name
        if contact
        else request.data.get("contact_name", "Not provided")
    )
    deal_name = (
        deal.name
        if deal
        else request.data.get("deal_name", "Not provided")
    )

    objective = request.data.get("objective", "")
    tone = request.data.get("tone", "warm")
    context = request.data.get("context", "")

    if not objective and not context:
        return Response(
            {"error": "Please provide objective or context."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    prompt = build_summary_email_prompt(
        client_name=client_name,
        contact_name=contact_name,
        deal_name=deal_name,
        objective=objective,
        tone=tone,
        context=context,
    )

    try:
        ai_result = generate_summary_email(prompt)

    except ValueError as error:
        return Response(
            {"error": str(error)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    except RuntimeError as error:
        return Response(
            {
                "error": "Failed to generate summary email.",
                "details": str(error),
            },
            status=status.HTTP_502_BAD_GATEWAY,
        )

    response_data = {
        "client": client_name,
        "contact": contact_name,
        "deal": deal_name,
        "objective": objective,
        "tone": tone,
        "model": ai_result["model"],
        "generated_email": ai_result["generated_email"],
        "status": "email_generated",
    }

    return Response(response_data, status=status.HTTP_200_OK)