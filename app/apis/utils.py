import json
import os

from groq import Groq


def call_groq_json_model(model_name, system_prompt, user_input, groq_params):
    groq_client = Groq(
        api_key=os.environ.get("GROQ_API_KEY"),
    )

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