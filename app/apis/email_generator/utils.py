import json
import os

from groq import Groq

from .constants import (
    EMAIL_GENERATOR_PROMPT_TASK,
    EMAIL_GENERATOR_USER_PROMPT_TEMPLATE,
    GROQ_CLIENT_PARAMS,
    GROQ_RESPONSE_FORMAT,
)


EMPTY_EMAIL_GENERATOR_RESPONSE = {
    "subject": None,
    "email_content": None,
    "contact_email": None,
}


def build_email_generator_prompt(user_request, tone):
    return EMAIL_GENERATOR_USER_PROMPT_TEMPLATE.format(
        user_request=user_request,
        tone=tone,
    )


def generate_email(prompt, model_name):
    groq_client = Groq(
        api_key=os.environ.get("GROQ_API_KEY"),
        **GROQ_CLIENT_PARAMS,
    )

    completion = groq_client.chat.completions.create(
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
        response_format=GROQ_RESPONSE_FORMAT,
    )

    content = completion.choices[0].message.content
    parsed_response = json.loads(content)

    return {
        "subject": parsed_response.get("subject"),
        "email_content": parsed_response.get("email_content"),
        "contact_email": parsed_response.get("contact_email"),
    }