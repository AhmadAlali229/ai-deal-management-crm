import base64
import json
import os

from groq import Groq

from utils.slack import notify_exception

SYSTEM_PROMPT = (
    "You are a business card scanner. Extract all contact information from this business card image "
    "and return ONLY a valid JSON object with these keys: full_name, job_title, email, phone, "
    "company_name, website, address, linkedin. If a field is not found, set it to null."
)

PRIMARY_VISION_MODEL = "meta-llama/llama-4-scout-17b-16e-instruct"
BACKUP_VISION_MODEL = "meta-llama/llama-4-maverick-17b-128e-instruct"

MAX_FILE_SIZE = 5 * 1024 * 1024  # 5MB
ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png"}


def validate_image(image_file):
    extension = image_file.name.rsplit(".", 1)[-1].lower() if "." in image_file.name else ""
    if extension not in ALLOWED_EXTENSIONS:
        raise ValueError(f"Invalid file type. Only {', '.join(sorted(ALLOWED_EXTENSIONS))} are allowed.")
    if image_file.size > MAX_FILE_SIZE:
        raise ValueError("File size exceeds the 5MB limit.")


def _image_to_base64(image_file):
    image_file.seek(0)
    return base64.b64encode(image_file.read()).decode("utf-8")


def extract_contact_from_image(image_file):
    extension = image_file.name.rsplit(".", 1)[-1].lower()
    mime_type = "image/png" if extension == "png" else "image/jpeg"
    b64_image = _image_to_base64(image_file)

    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        raise RuntimeError("GROQ_API_KEY is not configured")

    groq_client = Groq(api_key=api_key)

    messages = [
        {
            "role": "user",
            "content": [
                {"type": "text", "text": SYSTEM_PROMPT},
                {
                    "type": "image_url",
                    "image_url": {"url": f"data:{mime_type};base64,{b64_image}"},
                },
            ],
        }
    ]

    last_error = None
    for model in (PRIMARY_VISION_MODEL, BACKUP_VISION_MODEL):
        try:
            response = groq_client.chat.completions.create(
                model=model,
                messages=messages,
                temperature=0,
                max_tokens=512,
                response_format={"type": "json_object"},
            )
            return json.loads(response.choices[0].message.content)
        except Exception as error:
            notify_exception(f"[BusinessCard] {model} extraction failed", error)
            last_error = error

    raise RuntimeError("Could not extract information from the image") from last_error


def _build_notes(extracted):
    parts = []
    for field, label in (
        ("company_name", "Company"),
        ("website", "Website"),
        ("address", "Address"),
        ("linkedin", "LinkedIn"),
    ):
        value = extracted.get(field)
        if value:
            parts.append(f"{label}: {value}")
    return "\n".join(parts) or None


def save_contact(extracted, client):
    from app.models import Contact

    name = (extracted.get("full_name") or "").strip()
    if not name:
        raise ValueError("Could not determine contact name from the business card.")

    return Contact.objects.create(
        client=client,
        name=name,
        title=extracted.get("job_title") or None,
        email=extracted.get("email") or None,
        phone=extracted.get("phone") or None,
        notes=_build_notes(extracted),
    )
