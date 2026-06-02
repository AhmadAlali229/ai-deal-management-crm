from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from .constants import (
    EMAIL_GENERATOR_BACKUP_MODELS,
    EMAIL_GENERATOR_PRIMARY_MODEL,
)
from .utils import EMPTY_EMAIL_GENERATOR_RESPONSE, generate_email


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

    models_to_try = [
        EMAIL_GENERATOR_PRIMARY_MODEL,
        *EMAIL_GENERATOR_BACKUP_MODELS,
    ]

    for model_name in models_to_try:
        try:
            generated_email = generate_email(
                user_input=user_input,
                model_name=model_name,
            )

            return Response(
                generated_email,
                status=status.HTTP_200_OK,
            )

        except Exception:
            continue

    return Response(
        EMPTY_EMAIL_GENERATOR_RESPONSE,
        status=status.HTTP_502_BAD_GATEWAY,
    )