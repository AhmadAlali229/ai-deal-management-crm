EMAIL_GENERATOR_PRIMARY_MODEL = "openai/gpt-oss-120b"

EMAIL_GENERATOR_BACKUP_MODELS = [
    "openai/gpt-oss-20b",
]

GROQ_COMPLETION_PARAMS = {
    "temperature": 0.4,
    "timeout": 20.0,
    "response_format": {"type": "json_object"},
}

EMAIL_GENERATOR_PROMPT_TASK = """
TASK:
Generate a professional sales email for Deal IQ.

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

EMPTY_EMAIL_GENERATOR_RESPONSE = {
    "subject": None,
    "email_content": None,
    "contact_email": None,
}