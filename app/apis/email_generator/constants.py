EMAIL_GENERATOR_PRIMARY_MODEL = "openai/gpt-oss-120b"

EMAIL_GENERATOR_BACKUP_MODELS = [
    "openai/gpt-oss-20b",
    "llama-3.3-70b-versatile",
]

GROQ_CLIENT_PARAMS = {
    "temperature": 0.4,
    "timeout": 20.0,
}

GROQ_RESPONSE_FORMAT = {
    "type": "json_object",
}

EMAIL_GENERATOR_PROMPT_TASK = """
TASK:
Generate a professional sales email for Deal IQ based only on the user request and selected tone.

ROLE:
You are a sales assistant for Deal IQ.

INPUT:
- user_request: The user's full request for the email.
- tone: The requested writing tone.

GUIDELINES:
- Return only valid JSON.
- Do not return markdown.
- Do not wrap the JSON in code fences.
- Do not add explanations.
- Do not invent facts outside the user request.
- Use null for any field that cannot be generated.
- The JSON object must contain exactly these keys:
  {
    "subject": string or null,
    "email_content": string or null,
    "contact_email": string or null
  }
"""

EMAIL_GENERATOR_USER_PROMPT_TEMPLATE = """
User request:
{user_request}

Tone:
{tone}
"""