from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from utils.groq_client import call_groq_json_model
from utils.slack import notify_exception

from .constants import (
    EMPTY_PROPOSAL_GENERATOR_RESPONSE,
    GROQ_COMPLETION_PARAMS,
    PROPOSAL_GENERATOR_BACKUP_MODEL,
    PROPOSAL_GENERATOR_PRIMARY_MODEL,
    PROPOSAL_GENERATOR_PROMPT_TASK,
)


@api_view(["POST"])
def proposal_generator_api(request):
    user_request = request.data.get("user_request", "")

    if not user_request.strip():
        return Response(
            EMPTY_PROPOSAL_GENERATOR_RESPONSE,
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
        )

    except Exception as error:
        notify_exception("Proposal generator primary model failed", error)

        try:
            llm_response = call_groq_json_model(
                model_name=PROPOSAL_GENERATOR_BACKUP_MODEL,
                system_prompt=PROPOSAL_GENERATOR_PROMPT_TASK,
                user_input=user_input,
                groq_params=GROQ_COMPLETION_PARAMS,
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

    return Response(response_data, status=status.HTTP_200_OK)
