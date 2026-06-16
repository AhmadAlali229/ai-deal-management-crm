ALLOWED_MEETING_UPLOAD_EXTENSIONS = {".mp4", ".mov", ".webm", ".m4a", ".mp3", ".wav"}
AUDIO_DIRECT_EXTENSIONS = {".mp4", ".webm", ".m4a", ".mp3", ".wav"}

MEETING_TRANSCRIPTION_FEATURE = "meeting_transcription"
MEETING_SUMMARY_FEATURE = "meeting_summary"

MEETING_SUMMARY_PRIMARY_MODEL = "openai/gpt-oss-120b"
MEETING_SUMMARY_BACKUP_MODEL = "openai/gpt-oss-20b"

MEETING_SUMMARY_COMPLETION_PARAMS = {
    "temperature": 0.2,
    "timeout": 30.0,
    "response_format": {"type": "json_object"},
}

MEETING_SUMMARY_PROMPT = """
TASK:
Analyze the post-meeting transcript for a CRM sales team and return structured meeting intelligence.

GUIDELINES:
- Return only valid JSON.
- Do not return markdown.
- Do not wrap the JSON in code fences.
- Do not invent facts outside the transcript and provided CRM context.
- Use empty arrays for list fields when nothing is found.
- Use null for string fields that cannot be generated.
- Keep the follow-up email concise, professional, and ready to edit.
- The JSON object must contain exactly these keys:
  {
    "post_meeting_summary": string or null,
    "key_discussion_points": array of strings,
    "action_items": array of strings,
    "risks": array of strings,
    "opportunities": array of strings,
    "customer_pain_points": array of strings,
    "objections_or_concerns": array of strings,
    "buying_signals": array of strings,
    "next_steps": array of strings,
    "follow_up_email_draft": string or null,
    "client_context_summary": string or null,
    "deal_update_suggestion": string or null,
    "client_health_signal": string or null
  }
"""

EMPTY_MEETING_SUMMARY = {
    "post_meeting_summary": None,
    "key_discussion_points": [],
    "action_items": [],
    "risks": [],
    "opportunities": [],
    "customer_pain_points": [],
    "objections_or_concerns": [],
    "buying_signals": [],
    "next_steps": [],
    "follow_up_email_draft": None,
    "client_context_summary": None,
    "deal_update_suggestion": None,
    "client_health_signal": None,
}
