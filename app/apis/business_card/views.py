from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from app.models import Client
from utils.slack import notify_exception

from .services import extract_contact_from_image, save_contact, validate_image


@api_view(["POST"])
def business_card_scan_api(request):
    image_file = request.FILES.get("image")
    client_id = request.data.get("client_id")

    if not image_file:
        return Response(
            {"status": "error", "message": "No image file provided."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    if not client_id:
        return Response(
            {"status": "error", "message": "client_id is required."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    client = get_object_or_404(Client, pk=client_id)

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
            },
            "raw_extracted": extracted,
        },
        status=status.HTTP_201_CREATED,
    )
