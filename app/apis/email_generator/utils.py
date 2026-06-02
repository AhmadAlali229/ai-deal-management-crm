import os

from groq import Groq

from .constants import (
    EMAIL_GENERATOR_PROMPT_TASK,
    EMAIL_GENERATOR_USER_PROMPT_TEMPLATE,
    GROQ_CLIENT_OPTIONS,
    GROQ_COMPLETION_OPTIONS,
)


def build_email_generator_prompt(user_request, tone):
    return EMAIL_GENERATOR_USER_PROMPT_TEMPLATE.format(
        user_request=user_request,
        tone=tone,
    )


def generate_email(prompt, model_name):
    client = Groq(
        api_key=os.environ.get("GROQ_API_KEY"),
        **GROQ_CLIENT_OPTIONS,
    )

    completion = client.chat.completions.create(
        model=model_name,
        messages=[
            {
                "role": "system",
                "content": EMAIL_GENERATOR_PROMPT_TASK,
            },
            {
                "role": "user",
                "content": prompt,
            },
        ],
        **GROQ_COMPLETION_OPTIONS,
    )

    return completion.choices[0].message.content