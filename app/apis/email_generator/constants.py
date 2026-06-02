EMAIL_GENERATOR_PRIMARY_MODEL = "openai/gpt-oss-120b"

EMAIL_GENERATOR_BACKUP_MODELS = [
    "openai/gpt-oss-20b",
    "llama-3.3-70b-versatile",
]

EMAIL_GENERATOR_TIMEOUT_SECONDS = 20.0
EMAIL_GENERATOR_TEMPERATURE = 0.4

EMAIL_GENERATOR_SYSTEM_PROMPT = """
You are a sales assistant for Deal IQ.
Write clear, professional sales emails.
Return only the generated email content.
"""

EMAIL_GENERATOR_USER_PROMPT_TEMPLATE = """
Create a professional sales email using the provided input.

Input:
User Request: {user_request}
Tone: {tone}

Guidelines:
- Return only the generated email content.
- Keep it clear and professional.
- Include a subject line.
- Include a clear next step if applicable.
- Do not invent facts outside the user request.
- Match the requested tone.
"""