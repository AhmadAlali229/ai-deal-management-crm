from django.db import transaction
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status

from app.models import Client, Contact

from .serializers import ClientCreateSerializer, ClientSerializer


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def client_create_api(request):
    ser = ClientCreateSerializer(data=request.data)
    if not ser.is_valid():
        return Response(
            {"status": "error", "message": ser.errors},
            status=status.HTTP_400_BAD_REQUEST,
        )

    d = ser.validated_data

    with transaction.atomic():
        client = Client.objects.create(
            name         = d["name"],
            industry     = d.get("industry")     or None,
            segment      = d.get("segment")      or None,
            status       = d.get("status", "active"),
            website      = d.get("website")      or None,
            country      = d.get("country")      or None,
            city         = d.get("city")         or None,
            main_profile = d.get("main_profile") or None,
        )

        # Create first contact if provided
        contact_name = (d.get("contact_name") or "").strip()
        if contact_name:
            Contact.objects.create(
                client     = client,
                name       = contact_name,
                title      = d.get("contact_title") or None,
                email      = d.get("contact_email") or None,
                phone      = d.get("contact_phone") or None,
                is_primary = True,
            )

    return Response(
        {"status": "success", "client": ClientSerializer(client).data},
        status=status.HTTP_201_CREATED,
    )
