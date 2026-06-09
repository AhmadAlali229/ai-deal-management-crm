import json
import os

from groq import Groq

from .slack import notify_exception


def call_groq_json_model(model_name, system_prompt, user_input, groq_params):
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

    return json.loads(response.choices[0].message.content)


def call_groq_json_model_with_fallback(
    primary_model_name,
    backup_model_name,
    system_prompt,
    user_input,
    groq_params,
    default_response,
    log_prefix,
):
    try:
        return call_groq_json_model(
            model_name=primary_model_name,
            system_prompt=system_prompt,
            user_input=user_input,
            groq_params=groq_params,
        )
    except Exception as primary_error:
        notify_exception(f"{log_prefix} primary model failed", primary_error)

        try:
            return call_groq_json_model(
                model_name=backup_model_name,
                system_prompt=system_prompt,
                user_input=user_input,
                groq_params=groq_params,
            )
        except Exception as backup_error:
            notify_exception(f"{log_prefix} backup model failed", backup_error)
            return default_response