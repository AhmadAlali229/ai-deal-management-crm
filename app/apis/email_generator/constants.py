EMAIL_GENERATOR_PRIMARY_MODEL = "openai/gpt-oss-120b"

EMAIL_GENERATOR_BACKUP_MODELS = [
    "openai/gpt-oss-20b",
    "llama-3.3-70b-versatile",
]

GROQ_CLIENT_OPTIONS = {
    "timeout": 20.0,
}

GROQ_COMPLETION_OPTIONS = {
    "temperature": 0.4,
}

EMAIL_GENERATOR_PROMPT_TASK = "TASK: Generate a professional sales email for Deal IQ based only on the user request and selected tone. ROLE: You are a sales assistant for Deal IQ. GUIDELINES: Write a clear and professional sales email. Return only the generated email content. Include a subject line. Keep the email concise and actionable. Include a clear next step when possible. Do not explain your answer. Do not add extra notes. Do not invent facts outside the user request."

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