import json
import os
from decimal import Decimal

from groq import Groq

from app.models import APIUsageLog


MODEL_PRICING_USD_PER_1M_TOKENS = {
    "openai/gpt-oss-120b": {
        "input": Decimal("0.15"),
        "output": Decimal("0.60"),
    },
    "openai/gpt-oss-20b": {
        "input": Decimal("0.075"),
        "output": Decimal("0.30"),
    },
}


def get_request_user(request):
    if request and request.user and request.user.is_authenticated:
        return request.user
    return None


def get_token_usage(response):
    usage = getattr(response, "usage", None)

    if not usage:
        return 0, 0, 0

    input_tokens = getattr(usage, "prompt_tokens", 0) or 0
    output_tokens = getattr(usage, "completion_tokens", 0) or 0
    total_tokens = getattr(usage, "total_tokens", 0) or input_tokens + output_tokens

    return input_tokens, output_tokens, total_tokens


def estimate_cost_usd(model_name, input_tokens, output_tokens):
    pricing = MODEL_PRICING_USD_PER_1M_TOKENS.get(model_name)

    if not pricing:
        return Decimal("0")

    input_cost = Decimal(input_tokens) / Decimal("1000000") * pricing["input"]
    output_cost = Decimal(output_tokens) / Decimal("1000000") * pricing["output"]

    return input_cost + output_cost


def create_api_usage_log(
    *,
    request=None,
    feature,
    model_name=None,
    status_code=None,
    success=False,
    input_tokens=0,
    output_tokens=0,
    total_tokens=0,
    estimated_cost_usd=Decimal("0"),
    error_message=None,
):
    APIUsageLog.objects.create(
        user=get_request_user(request),
        feature=feature,
        model_name=model_name,
        request_path=request.path if request else None,
        request_method=request.method if request else None,
        status_code=status_code,
        success=success,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        total_tokens=total_tokens,
        estimated_cost_usd=estimated_cost_usd,
        error_message=str(error_message)[:2000] if error_message else None,
    )


def call_groq_json_model(
    model_name,
    system_prompt,
    user_input,
    groq_params,
    request=None,
    feature=None,
):
    groq_client = Groq(
        api_key=os.environ.get("GROQ_API_KEY"),
    )

    input_tokens = 0
    output_tokens = 0
    total_tokens = 0
    estimated_cost_usd = Decimal("0")

    try:
        response = groq_client.chat.completions.create(
            model=model_name,
            messages=[
                {
                    "role": "system",
                    "content": system_prompt,
                },
                {
                    "role": "user",
                    "content": user_input,
                },
            ],
            **groq_params,
        )

        input_tokens, output_tokens, total_tokens = get_token_usage(response)
        estimated_cost_usd = estimate_cost_usd(
            model_name=model_name,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
        )

        response_data = json.loads(response.choices[0].message.content)

        if feature:
            create_api_usage_log(
                request=request,
                feature=feature,
                model_name=model_name,
                status_code=200,
                success=True,
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                total_tokens=total_tokens,
                estimated_cost_usd=estimated_cost_usd,
            )

        return response_data

    except Exception as error:
        if feature:
            create_api_usage_log(
                request=request,
                feature=feature,
                model_name=model_name,
                status_code=502,
                success=False,
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                total_tokens=total_tokens,
                estimated_cost_usd=estimated_cost_usd,
                error_message=error,
            )

        raise
