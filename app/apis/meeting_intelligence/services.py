import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from django.conf import settings
from django.utils import timezone
from groq import Groq

from app.models import MeetingAINote
from utils.groq_client import call_groq_json_model, create_api_usage_log
from utils.slack import notify_exception

from .constants import (
    AUDIO_DIRECT_EXTENSIONS,
    EMPTY_MEETING_SUMMARY,
    MEETING_SUMMARY_BACKUP_MODEL,
    MEETING_SUMMARY_COMPLETION_PARAMS,
    MEETING_SUMMARY_FEATURE,
    MEETING_SUMMARY_PRIMARY_MODEL,
    MEETING_SUMMARY_PROMPT,
    MEETING_TRANSCRIPTION_FEATURE,
)


def _as_list(value):
    if value is None:
        return []
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    if isinstance(value, str):
        return [line.strip() for line in value.splitlines() if line.strip()]
    return [str(value).strip()] if str(value).strip() else []


def format_bullets(value):
    return "\n".join(f"- {item}" for item in _as_list(value))


def normalize_summary_response(response_data):
    normalized = {**EMPTY_MEETING_SUMMARY}
    response_data = response_data or {}

    for key in normalized:
        value = response_data.get(key)
        if isinstance(normalized[key], list):
            normalized[key] = _as_list(value)
        else:
            normalized[key] = str(value).strip() if value not in [None, ""] else None

    return normalized


def _copy_recording_to_tempfile(meeting):
    original_name = meeting.recording_original_name or meeting.recording_file.name
    suffix = Path(original_name).suffix.lower() or ".mp4"
    temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)

    try:
        with meeting.recording_file.open("rb") as source:
            shutil.copyfileobj(source, temp_file)
    finally:
        temp_file.close()

    return temp_file.name


def _extract_audio_with_ffmpeg(input_path):
    output_file = tempfile.NamedTemporaryFile(delete=False, suffix=".mp3")
    output_path = output_file.name
    output_file.close()

    command = [
        "ffmpeg",
        "-y",
        "-i",
        input_path,
        "-vn",
        "-acodec",
        "libmp3lame",
        output_path,
    ]

    try:
        subprocess.run(
            command,
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
    except FileNotFoundError as error:
        _cleanup_paths([output_path])
        raise RuntimeError(
            "ffmpeg is required to extract audio from this video format."
        ) from error
    except subprocess.CalledProcessError as error:
        _cleanup_paths([output_path])
        stderr = error.stderr.decode("utf-8", errors="ignore").strip()
        raise RuntimeError(f"ffmpeg could not extract audio: {stderr[:1000]}") from error

    return output_path


def _prepare_transcription_file(meeting):
    local_recording_path = _copy_recording_to_tempfile(meeting)
    temp_paths = [local_recording_path]
    suffix = Path(local_recording_path).suffix.lower()

    if suffix in AUDIO_DIRECT_EXTENSIONS:
        return local_recording_path, temp_paths

    audio_path = _extract_audio_with_ffmpeg(local_recording_path)
    temp_paths.append(audio_path)
    return audio_path, temp_paths


def _cleanup_paths(paths):
    for path in paths:
        try:
            os.remove(path)
        except OSError:
            pass


def transcribe_meeting_recording(meeting, user=None):
    model_name = settings.MEETING_TRANSCRIPTION_MODEL
    temp_paths = []

    try:
        if not model_name:
            raise RuntimeError("MEETING_TRANSCRIPTION_MODEL is not configured")

        api_key = os.environ.get("GROQ_API_KEY")
        if not api_key:
            raise RuntimeError("GROQ_API_KEY is not configured")

        if not meeting.recording_file:
            raise RuntimeError("Meeting recording file is missing")

        transcription_path, temp_paths = _prepare_transcription_file(meeting)
        groq_client = Groq(api_key=api_key)

        with open(transcription_path, "rb") as audio_file:
            response = groq_client.audio.transcriptions.create(
                model=model_name,
                file=audio_file,
                response_format="json",
                temperature=0,
                timeout=120.0,
            )

        transcript = getattr(response, "text", None) or str(response)
        transcript = transcript.strip()

        create_api_usage_log(
            user=user,
            feature=MEETING_TRANSCRIPTION_FEATURE,
            model_name=model_name,
            request_path=f"meeting:{meeting.id}",
            request_method="CELERY",
            status_code=200,
            success=True,
        )

        return transcript
    except Exception as error:
        create_api_usage_log(
            user=user,
            feature=MEETING_TRANSCRIPTION_FEATURE,
            model_name=model_name,
            request_path=f"meeting:{meeting.id}",
            request_method="CELERY",
            status_code=502,
            success=False,
            error_message=error,
        )
        raise
    finally:
        _cleanup_paths(temp_paths)


def _build_summary_user_input(meeting):
    client = meeting.client
    deal = meeting.deal
    parts = [
        f"Meeting title: {meeting.title}",
        f"Client: {client.name}",
        f"Client industry: {client.industry or 'Not specified'}",
        f"Client segment: {client.segment or 'Not specified'}",
        f"Client status: {client.get_status_display()}",
    ]

    if client.main_profile:
        parts.append(f"Client profile: {client.main_profile}")

    if deal:
        parts.extend(
            [
                f"Deal: {deal.name}",
                f"Deal stage: {deal.get_stage_display()}",
                f"Deal priority: {deal.get_priority_display()}",
                f"Deal value: {deal.value or 'Not specified'}",
                f"Deal status: {deal.status or 'Not specified'}",
            ]
        )
        if deal.notes:
            parts.append(f"Deal notes: {deal.notes}")

    parts.append(f"Transcript:\n{meeting.transcript or ''}")
    return "\n\n".join(parts)


def generate_meeting_summary(meeting, user=None):
    user_input = _build_summary_user_input(meeting)

    try:
        response_data = call_groq_json_model(
            model_name=MEETING_SUMMARY_PRIMARY_MODEL,
            system_prompt=MEETING_SUMMARY_PROMPT,
            user_input=user_input,
            groq_params=MEETING_SUMMARY_COMPLETION_PARAMS,
            user=user,
            request_path=f"meeting:{meeting.id}",
            request_method="CELERY",
            feature=MEETING_SUMMARY_FEATURE,
        )
    except Exception as primary_error:
        notify_exception("Meeting summary primary model failed", primary_error)
        response_data = call_groq_json_model(
            model_name=MEETING_SUMMARY_BACKUP_MODEL,
            system_prompt=MEETING_SUMMARY_PROMPT,
            user_input=user_input,
            groq_params=MEETING_SUMMARY_COMPLETION_PARAMS,
            user=user,
            request_path=f"meeting:{meeting.id}",
            request_method="CELERY",
            feature=MEETING_SUMMARY_FEATURE,
        )

    return normalize_summary_response(response_data)


NOTE_FIELD_MAP = {
    "key_discussion_points": "key_discussion_points",
    "risks": "risks",
    "opportunities": "opportunities",
    "pain_points": "customer_pain_points",
    "objections": "objections_or_concerns",
    "buying_signals": "buying_signals",
    "next_steps": "next_steps",
    "deal_update_suggestion": "deal_update_suggestion",
    "client_health_signal": "client_health_signal",
}


def save_meeting_intelligence(meeting, summary_data, user=None):
    summary_data = normalize_summary_response(summary_data)

    meeting.post_meeting_summary = summary_data["post_meeting_summary"]
    meeting.action_items = format_bullets(summary_data["action_items"])
    meeting.follow_up_email_draft = summary_data["follow_up_email_draft"]
    meeting.client_context_summary = summary_data["client_context_summary"]
    meeting.status = "completed"
    meeting.processing_status = "completed"
    meeting.processing_error = ""
    meeting.processed_at = timezone.now()
    meeting.save(
        update_fields=[
            "post_meeting_summary",
            "action_items",
            "follow_up_email_draft",
            "client_context_summary",
            "status",
            "processing_status",
            "processing_error",
            "processed_at",
            "updated_at",
        ]
    )

    note_types = list(NOTE_FIELD_MAP.keys())
    meeting.ai_notes.filter(
        generated_by_ai=True,
        note_type__in=note_types,
    ).delete()

    notes = []
    for note_type, field_name in NOTE_FIELD_MAP.items():
        value = summary_data.get(field_name)
        content = format_bullets(value) if isinstance(value, list) else value
        if content:
            notes.append(
                MeetingAINote(
                    meeting=meeting,
                    note_type=note_type,
                    content=content,
                    generated_by_ai=True,
                    created_by=user,
                )
            )

    if notes:
        MeetingAINote.objects.bulk_create(notes)

    return meeting
