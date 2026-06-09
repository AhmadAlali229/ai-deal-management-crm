from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response
from drf_spectacular.utils import OpenApiExample, extend_schema

from utils.groq_client import call_groq_json_model
from utils.slack import notify_exception

from .constants import (
    EMAIL_GENERATOR_BACKUP_MODEL,
    EMAIL_GENERATOR_PRIMARY_MODEL,
    EMAIL_GENERATOR_PROMPT_TASK,
    EMPTY_EMAIL_GENERATOR_RESPONSE,
    GROQ_COMPLETION_PARAMS,
)
from .serializers import (
    EmailGeneratorRequestSerializer,
    EmailGeneratorResponseSerializer,
)


@extend_schema(
    tags=["Email Generator"],
    request=EmailGeneratorRequestSerializer,
    responses={
        200: EmailGeneratorResponseSerializer,
        400: EmailGeneratorResponseSerializer,
        502: EmailGeneratorResponseSerializer,
    },
    examples=[
        OpenApiExample(
            "Email generator request",
            value={
                "user_request": "Write a follow-up email to Sarah at sarah@example.com about the HYRDD pilot.",
            },
            request_only=True,
        ),
        OpenApiExample(
            "Email generator response",
            value={
                "subject": "Follow-up on HYRDD pilot timeline",
                "email_content": "Hi Sarah, ...",
                "contact_email": "sarah@example.com",
            },
            response_only=True,
        ),
    ],
)
@api_view(["POST"])
def email_generator_api(request):
    user_request = request.data.get("user_request", "")

    if not user_request.strip():
        return Response(
            EMPTY_EMAIL_GENERATOR_RESPONSE,
            status=status.HTTP_400_BAD_REQUEST,
        )

    user_input = f"""
User request:
{user_request}
"""

    try:
        llm_response = call_groq_json_model(
            model_name=EMAIL_GENERATOR_PRIMARY_MODEL,
            system_prompt=EMAIL_GENERATOR_PROMPT_TASK,
            user_input=user_input,
            groq_params=GROQ_COMPLETION_PARAMS,
        )

    except Exception as error:
        notify_exception("Email generator primary model failed", error)

        try:
            llm_response = call_groq_json_model(
                model_name=EMAIL_GENERATOR_BACKUP_MODEL,
                system_prompt=EMAIL_GENERATOR_PROMPT_TASK,
                user_input=user_input,
                groq_params=GROQ_COMPLETION_PARAMS,
            )

        except Exception as error:
            notify_exception("Email generator backup model failed", error)

            return Response(
                EMPTY_EMAIL_GENERATOR_RESPONSE,
                status=status.HTTP_502_BAD_GATEWAY,
            )

    response_data = {
        "subject": llm_response.get("subject"),
        "email_content": llm_response.get("email_content"),
        "contact_email": llm_response.get("contact_email"),
    }

    return Response(response_data, status=status.HTTP_200_OK)
