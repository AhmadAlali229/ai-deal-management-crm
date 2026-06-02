import os

from groq import Groq

from .constants import (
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


def generate_email(prompt, model_name):
    client = Groq(api_key=os.environ.get("GROQ_API_KEY"))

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