from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from app.models import Client
from utils.slack import notify_exception

from .services import extract_contact_from_image, save_contact, validate_image


@api_view(["POST"])
def business_card_scan_api(request):
    """Extract contact info from an uploaded business card image. Does not save."""
    image_file = request.FILES.get("image")

    if not image_file:
        return Response(
            {"status": "error", "message": "No image file provided."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    try:
        validate_image(image_file)
    except ValueError as error:
        return Response(
            {"status": "error", "message": str(error)},
            status=status.HTTP_400_BAD_REQUEST,
        )

    try:
        extracted = extract_contact_from_image(image_file)
    except Exception as error:
        notify_exception("[BusinessCard] scan endpoint — extraction failed", error)
        return Response(
            {"status": "error", "message": "Could not extract information from the image."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    return Response(
        {"status": "success", "extracted": extracted},
        status=status.HTTP_200_OK,
    )


@api_view(["POST"])
def business_card_save_api(request):
    """Save extracted contact data to a Contact record.

    mode="existing"  — link to an existing Client by client_id
    mode="new"       — create a new Client from company_name, then save Contact
    """
    mode      = request.data.get("mode", "existing")
    extracted = request.data.get("extracted")

    if not extracted or not isinstance(extracted, dict):
        return Response(
            {"status": "error", "message": "extracted data is required."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    if mode == "new":
        company_name = (request.data.get("company_name") or "").strip()
        if not company_name:
            return Response(
                {"status": "error", "message": "Company name is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        website = (extracted.get("website") or "").strip() or None
        client = Client.objects.create(name=company_name, website=website)
    else:
        client_id = request.data.get("client_id")
        if not client_id:
            return Response(
                {"status": "error", "message": "client_id is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        client = get_object_or_404(Client, pk=client_id)

    try:
        contact = save_contact(extracted, client)
    except ValueError as error:
        return Response(
            {"status": "error", "message": str(error)},
            status=status.HTTP_400_BAD_REQUEST,
        )

    return Response(
        {
            "status": "success",
            "contact": {
                "id": contact.id,
                "name": contact.name,
                "title": contact.title,
                "email": contact.email,
                "phone": contact.phone,
                "company": extracted.get("company_name"),
                "client": client.id,
                "client_name": client.name,
            },
            "client_created": mode == "new",
        },
        status=status.HTTP_201_CREATED,
    )
