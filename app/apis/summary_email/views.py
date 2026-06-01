from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from .utils import build_summary_email_prompt, generate_summary_email


@api_view(["POST"])
def summary_email_api(request):
    user_request = request.data.get("user_request", "")
    tone = request.data.get("tone", "professional")

    if not user_request.strip():
        return Response(
            {"error": "user_request is required."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    prompt = build_summary_email_prompt(
        user_request=user_request,
        tone=tone,
    )

    try:
        generated_email = generate_summary_email(prompt)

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

    return Response(
        {"generated_email": generated_email},
        status=status.HTTP_200_OK,
    )