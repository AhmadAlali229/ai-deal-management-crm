import json
import os

from groq import Groq

from .slack import notify_exception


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


def create_api_usage_log(
    *,
    request=None,
    user=None,
    feature,
    model_name=None,
    request_path=None,
    request_method=None,
    status_code=None,
    success=False,
    input_tokens=0,
    output_tokens=0,
    total_tokens=0,
    error_message=None,
):
    try:
        from app.models import APIUsageLog

        APIUsageLog.objects.create(
            user=user or get_request_user(request),
            feature=feature,
            model_name=model_name,
            request_path=request_path or (request.path if request else None),
            request_method=request_method or (request.method if request else None),
            status_code=status_code,
            success=success,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            total_tokens=total_tokens,
            error_message=str(error_message)[:2000] if error_message else None,
        )
    except Exception:
        pass


def call_groq_json_model(
    model_name,
    system_prompt,
    user_input,
    groq_params,
    request=None,
    user=None,
    request_path=None,
    request_method=None,
    feature=None,
):
    input_tokens = 0
    output_tokens = 0
    total_tokens = 0

    try:
        api_key = os.environ.get("GROQ_API_KEY")

        if not api_key:
            raise RuntimeError("GROQ_API_KEY is not configured")

        groq_client = Groq(api_key=api_key)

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
        response_data = json.loads(response.choices[0].message.content)

        if feature:
            create_api_usage_log(
                request=request,
                user=user,
                feature=feature,
                model_name=model_name,
                request_path=request_path,
                request_method=request_method,
                status_code=200,
                success=True,
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                total_tokens=total_tokens,
            )

        return response_data

    except Exception as error:
        if feature:
            create_api_usage_log(
                request=request,
                user=user,
                feature=feature,
                model_name=model_name,
                request_path=request_path,
                request_method=request_method,
                status_code=502,
                success=False,
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                total_tokens=total_tokens,
                error_message=error,
            )

        raise


def call_groq_json_model_with_fallback(
    primary_model_name,
    backup_model_name,
    system_prompt,
    user_input,
    groq_params,
    default_response,
    log_prefix,
    request=None,
    user=None,
    request_path=None,
    request_method=None,
    feature=None,
):
    try:
        return call_groq_json_model(
            model_name=primary_model_name,
            system_prompt=system_prompt,
            user_input=user_input,
            groq_params=groq_params,
            request=request,
            user=user,
            request_path=request_path,
            request_method=request_method,
            feature=feature,
        )
    except Exception as primary_error:
        notify_exception(f"{log_prefix} primary model failed", primary_error)

        try:
            return call_groq_json_model(
                model_name=backup_model_name,
                system_prompt=system_prompt,
                user_input=user_input,
                groq_params=groq_params,
                request=request,
                user=user,
                request_path=request_path,
                request_method=request_method,
                feature=feature,
            )
        except Exception as backup_error:
            notify_exception(f"{log_prefix} backup model failed", backup_error)
            return default_response
