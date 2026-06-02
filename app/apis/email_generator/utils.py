import json
import os

from groq import Groq

from .constants import (
    EMAIL_GENERATOR_PROMPT_TASK,
    GROQ_CLIENT_PARAMS,
    GROQ_RESPONSE_FORMAT,
)


EMPTY_EMAIL_GENERATOR_RESPONSE = {
    "subject": None,
    "email_content": None,
    "contact_email": None,
}


def generate_email(user_input, model_name):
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
                "content": user_input,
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