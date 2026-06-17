from rest_framework import status
from rest_framework import serializers
from rest_framework.decorators import api_view
from rest_framework.response import Response
from drf_spectacular.utils import OpenApiExample, extend_schema, inline_serializer


from utils.slack import notify_exception
from utils.groq_client import call_groq_json_model, create_api_usage_log


from .constants import (
    EMAIL_GENERATOR_BACKUP_MODEL,
    EMAIL_GENERATOR_PRIMARY_MODEL,
    EMAIL_GENERATOR_PROMPT_TASK,
    EMPTY_EMAIL_GENERATOR_RESPONSE,
    GROQ_COMPLETION_PARAMS,
)


@extend_schema(
    tags=["AI Email"],
    summary="Generate a sales email with Groq",
    description="AI-backed endpoint. Generates a professional sales email from the user request.",
    request=inline_serializer(
        name="EmailGeneratorRequest",
        fields={
            "user_request": serializers.CharField(),
        },
    ),
    responses={
        200: inline_serializer(
            name="EmailGeneratorResponse",
            fields={
                "subject": serializers.CharField(allow_null=True),
                "email_content": serializers.CharField(allow_null=True),
                "contact_email": serializers.EmailField(allow_null=True),
            },
        ),
        400: inline_serializer(
            name="EmailGeneratorBadRequest",
            fields={
                "subject": serializers.CharField(allow_null=True),
                "email_content": serializers.CharField(allow_null=True),
                "contact_email": serializers.EmailField(allow_null=True),
            },
        ),
    },
    examples=[
        OpenApiExample(
            "Email request",
            value={"user_request": "Write a warm follow-up email after a discovery call."},
            request_only=True,
        )
    ],
)
@api_view(["POST"])
def email_generator_api(request):
    user_request = request.data.get("user_request", "")

    if not user_request.strip():
        create_api_usage_log(
            request=request,
            feature="email_generator",
            status_code=status.HTTP_400_BAD_REQUEST,
            success=False,
            error_message="Empty user_request",
        )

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
            request=request,
            feature="email_generator",
        )

    except Exception as error:
        notify_exception("Email generator primary model failed", error)

        try:
            llm_response = call_groq_json_model(
                model_name=EMAIL_GENERATOR_BACKUP_MODEL,
                system_prompt=EMAIL_GENERATOR_PROMPT_TASK,
                user_input=user_input,
                groq_params=GROQ_COMPLETION_PARAMS,
                request=request,
                feature="email_generator",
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
