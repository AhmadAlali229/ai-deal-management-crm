PROPOSAL_GENERATOR_PRIMARY_MODEL = "openai/gpt-oss-120b"
PROPOSAL_GENERATOR_BACKUP_MODEL = "openai/gpt-oss-20b"

GROQ_COMPLETION_PARAMS = {
    "temperature": 0.4,
    "timeout": 20.0,
    "response_format": {"type": "json_object"},
}

PROPOSAL_GENERATOR_PROMPT_TASK = """
TASK:
Generate a professional business proposal for Deal IQ based only on the provided client context.

GUIDELINES:
- Return only valid JSON.
- Do not return markdown.
- Do not wrap the JSON in code fences.
- Do not add explanations.
- Do not invent facts outside the user request.
- Use null for any field that cannot be generated.
- The JSON object must contain exactly these keys:
  {
    "proposal_title": string or null,
    "client_summary": string or null,
    "problem_statement": string or null,
    "proposed_solution": string or null,
    "expected_value": string or null,
    "next_step": string or null
  }
"""

EMPTY_PROPOSAL_GENERATOR_RESPONSE = {
    "proposal_title": None,
    "client_summary": None,
    "problem_statement": None,
    "proposed_solution": None,
    "expected_value": None,
    "next_step": None,
}