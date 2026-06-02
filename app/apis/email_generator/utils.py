import os

from groq import APITimeoutError, Groq

from .constants import (
    EMAIL_GENERATOR_BACKUP_MODELS,
    EMAIL_GENERATOR_PRIMARY_MODEL,
    EMAIL_GENERATOR_SYSTEM_PROMPT,
    EMAIL_GENERATOR_TEMPERATURE,
    EMAIL_GENERATOR_TIMEOUT_SECONDS,
    EMAIL_GENERATOR_USER_PROMPT_TEMPLATE,
)


def build_email_generator_prompt(user_request, tone):
    return EMAIL_GENERATOR_USER_PROMPT_TEMPLATE.format(
        user_request=user_request,
        tone=tone,
    )


def generate_email(prompt):
    groq_api_key = os.environ.get("GROQ_API_KEY")

    if not groq_api_key:
        raise ValueError("GROQ_API_KEY is not configured.")

    client = Groq(
        api_key=groq_api_key,
        max_retries=0,
    )

    models_to_try = [EMAIL_GENERATOR_PRIMARY_MODEL] + EMAIL_GENERATOR_BACKUP_MODELS
    last_error = None

    for model_name in models_to_try:
        try:
            completion = client.with_options(
                timeout=EMAIL_GENERATOR_TIMEOUT_SECONDS
            ).chat.completions.create(
                model=model_name,
                messages=[
                    {
                        "role": "system",
                        "content": EMAIL_GENERATOR_SYSTEM_PROMPT,
                    },
                    {
                        "role": "user",
                        "content": prompt,
                    },
                ],
                temperature=EMAIL_GENERATOR_TEMPERATURE,
            )

            return completion.choices[0].message.content

        except APITimeoutError as error:
            last_error = f"Timeout using model {model_name}: {str(error)}"
            continue

        except Exception as error:
            last_error = f"Failed using model {model_name}: {str(error)}"
            continue

    raise RuntimeError(last_error or "Failed to generate email.")