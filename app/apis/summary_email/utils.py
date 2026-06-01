import os

from groq import Groq

from .constants import (
    SUMMARY_EMAIL_BACKUP_MODELS,
    SUMMARY_EMAIL_MAX_TOKENS,
    SUMMARY_EMAIL_PRIMARY_MODEL,
    SUMMARY_EMAIL_TEMPERATURE,
)


def build_summary_email_prompt(user_request, tone):
    return f"""
Create a professional sales email based on the user request.

User request:
{user_request}

Tone:
{tone}

Requirements:
- Return only the email content.
- Keep it clear and professional.
- Include a subject line.
- Include a clear next step if applicable.
- Do not invent facts outside the user request.
"""


def generate_summary_email(prompt):
    groq_api_key = os.environ.get("GROQ_API_KEY")

    if not groq_api_key:
        raise ValueError("GROQ_API_KEY is not configured.")

    client = Groq(api_key=groq_api_key)
    models_to_try = [SUMMARY_EMAIL_PRIMARY_MODEL] + SUMMARY_EMAIL_BACKUP_MODELS

    last_error = None

    for model_name in models_to_try:
        try:
            completion = client.chat.completions.create(
                model=model_name,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are a sales assistant for Deal IQ. "
                            "Write clear, professional sales emails."
                        ),
                    },
                    {
                        "role": "user",
                        "content": prompt,
                    },
                ],
                temperature=SUMMARY_EMAIL_TEMPERATURE,
                max_completion_tokens=SUMMARY_EMAIL_MAX_TOKENS,
            )

            return completion.choices[0].message.content

        except Exception as error:
            last_error = str(error)

    raise RuntimeError(last_error or "Failed to generate summary email.")