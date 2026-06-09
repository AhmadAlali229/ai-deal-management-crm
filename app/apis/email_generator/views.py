from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response


from utils.slack import notify_exception
from utils.groq_client import call_groq_json_model, create_api_usage_log


from .constants import (
    EMAIL_GENERATOR_BACKUP_MODEL,
    EMAIL_GENERATOR_PRIMARY_MODEL,
    EMAIL_GENERATOR_PROMPT_TASK,
    EMPTY_EMAIL_GENERATOR_RESPONSE,
    GROQ_COMPLETION_PARAMS,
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
