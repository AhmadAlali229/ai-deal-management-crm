from django.core.files.base import ContentFile
from django.utils import timezone
from django.utils.text import slugify
from rest_framework import status
from rest_framework import serializers
from rest_framework.decorators import api_view
from rest_framework.response import Response
from drf_spectacular.utils import OpenApiExample, extend_schema, inline_serializer


from app.models import Client, Proposal
from utils.slack import notify_exception
from utils.groq_client import call_groq_json_model, create_api_usage_log


from .constants import (
    EMPTY_PROPOSAL_GENERATOR_RESPONSE,
    GROQ_COMPLETION_PARAMS,
    PROPOSAL_GENERATOR_BACKUP_MODEL,
    PROPOSAL_GENERATOR_PRIMARY_MODEL,
    PROPOSAL_GENERATOR_PROMPT_TASK,
)
from .services import build_proposal_pdf


def serialize_saved_proposal(proposal):
    pdf_url = None

    if proposal.pdf_file:
        try:
            pdf_url = proposal.pdf_file.url
        except Exception:
            pdf_url = None

    return {
        "id": proposal.id,
        "title": proposal.title,
        "status": proposal.status,
        "pdf_url": pdf_url,
        "created_at": proposal.created_at,
        "updated_at": proposal.updated_at,
    }


def save_generated_proposal(request, client, response_data):
    latest_deal = client.deals.select_related("product").first()
    product = latest_deal.product if latest_deal else None
    title = response_data.get("proposal_title") or f"{client.name} Proposal"

    proposal = Proposal.objects.create(
        client=client,
        deal=latest_deal,
        product=product,
        generated_by=request.user if request.user.is_authenticated else None,
        title=title,
        client_summary=response_data.get("client_summary"),
        situation_summary=response_data.get("problem_statement"),
        proposed_solution=response_data.get("proposed_solution"),
        next_step=response_data.get("next_step"),
        status="ready",
    )

    pdf_bytes = build_proposal_pdf(
        client=client,
        deal=latest_deal,
        product=product,
        proposal_data=response_data,
    )
    timestamp = timezone.now().strftime("%Y%m%d%H%M%S")
    safe_title = slugify(title) or "proposal"
    file_name = f"{safe_title}-{timestamp}.pdf"

    try:
        proposal.pdf_file.save(file_name, ContentFile(pdf_bytes), save=True)
    except Exception:
        proposal.delete()
        raise

    return proposal


@extend_schema(
    tags=["Proposal AI"],
    summary="Generate and optionally save a proposal with Groq",
    description=(
        "AI-backed endpoint. Generates a structured business proposal from user input. "
        "When client_id is provided, the generated proposal and PDF are saved."
    ),
    request=inline_serializer(
        name="ProposalGeneratorRequest",
        fields={
            "user_request": serializers.CharField(),
            "client_id": serializers.IntegerField(required=False),
        },
    ),
    responses={
        200: inline_serializer(
            name="ProposalGeneratorResponse",
            fields={
                "proposal_title": serializers.CharField(allow_null=True),
                "client_summary": serializers.CharField(allow_null=True),
                "problem_statement": serializers.CharField(allow_null=True),
                "proposed_solution": serializers.CharField(allow_null=True),
                "expected_value": serializers.CharField(allow_null=True),
                "next_step": serializers.CharField(allow_null=True),
                "saved": serializers.BooleanField(required=False),
                "save_error": serializers.CharField(required=False, allow_null=True),
            },
        ),
        400: inline_serializer(
            name="ProposalGeneratorBadRequest",
            fields={
                "proposal_title": serializers.CharField(allow_null=True),
                "client_summary": serializers.CharField(allow_null=True),
                "problem_statement": serializers.CharField(allow_null=True),
                "proposed_solution": serializers.CharField(allow_null=True),
                "expected_value": serializers.CharField(allow_null=True),
                "next_step": serializers.CharField(allow_null=True),
            },
        ),
    },
    examples=[
        OpenApiExample(
            "Proposal request",
            value={
                "user_request": "Create a proposal for a renewal and expansion discussion.",
                "client_id": 1,
            },
            request_only=True,
        )
    ],
)
@api_view(["POST"])
def proposal_generator_api(request):
    user_request = request.data.get("user_request", "")
    client_id = request.data.get("client_id")
    client = None

    if not user_request.strip():
        create_api_usage_log(
            request=request,
            feature="proposal_generator",
            status_code=status.HTTP_400_BAD_REQUEST,
            success=False,
            error_message="Empty user_request",
        )

        return Response(
            EMPTY_PROPOSAL_GENERATOR_RESPONSE,
            status=status.HTTP_400_BAD_REQUEST,
        )

    if client_id:
        try:
            client = (
                Client.objects.select_related("health")
                .prefetch_related("contacts", "deals__product")
                .get(pk=client_id)
            )
        except (Client.DoesNotExist, ValueError):
            return Response(
                {
                    **EMPTY_PROPOSAL_GENERATOR_RESPONSE,
                    "saved": False,
                    "save_error": "Selected client was not found.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

    user_input = f"""
User request:
{user_request}
"""

    try:
        llm_response = call_groq_json_model(
            model_name=PROPOSAL_GENERATOR_PRIMARY_MODEL,
            system_prompt=PROPOSAL_GENERATOR_PROMPT_TASK,
            user_input=user_input,
            groq_params=GROQ_COMPLETION_PARAMS,
            request=request,
            feature="proposal_generator",
        )

    except Exception as error:
        notify_exception("Proposal generator primary model failed", error)

        try:
            llm_response = call_groq_json_model(
                model_name=PROPOSAL_GENERATOR_BACKUP_MODEL,
                system_prompt=PROPOSAL_GENERATOR_PROMPT_TASK,
                user_input=user_input,
                groq_params=GROQ_COMPLETION_PARAMS,
                request=request,
                feature="proposal_generator",
            )

        except Exception as error:
            notify_exception("Proposal generator backup model failed", error)

            return Response(
                EMPTY_PROPOSAL_GENERATOR_RESPONSE,
                status=status.HTTP_502_BAD_GATEWAY,
            )

    response_data = {
        "proposal_title": llm_response.get("proposal_title"),
        "client_summary": llm_response.get("client_summary"),
        "problem_statement": llm_response.get("problem_statement"),
        "proposed_solution": llm_response.get("proposed_solution"),
        "expected_value": llm_response.get("expected_value"),
        "next_step": llm_response.get("next_step"),
    }

    if client:
        try:
            proposal = save_generated_proposal(
                request=request,
                client=client,
                response_data=response_data,
            )
            response_data.update(
                {
                    "saved": True,
                    "proposal": serialize_saved_proposal(proposal),
                }
            )
        except Exception as error:
            notify_exception("Proposal PDF save failed", error)
            response_data.update(
                {
                    "saved": False,
                    "save_error": "Proposal was generated but could not be saved.",
                }
            )
    else:
        response_data["saved"] = False

    return Response(response_data, status=status.HTTP_200_OK)
