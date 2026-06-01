import os

from groq import Groq

from .constants import (
    SUMMARY_EMAIL_BACKUP_MODELS,
    SUMMARY_EMAIL_MAX_TOKENS,
    SUMMARY_EMAIL_PRIMARY_MODEL,
    SUMMARY_EMAIL_TEMPERATURE,
)


def build_summary_email_prompt(
    client_name,
    contact_name,
    deal_name,
    objective,
    tone,
    context,
):
    return f"""
Create a professional sales follow-up email.

Client: {client_name}
Contact: {contact_name}
Deal: {deal_name}
Objective: {objective}
Tone: {tone}
Context: {context}

Requirements:
- Keep it concise.
- Make it professional and clear.
- Include a subject line.
- Include a clear next step.
- Do not invent facts outside the provided context.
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
                            "Write clear, professional, client-specific "
                            "follow-up emails."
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

            return {
                "model": model_name,
                "generated_email": completion.choices[0].message.content,
            }

        except Exception as error:
            last_error = str(error)

    raise RuntimeError(last_error or "Failed to generate summary email.")