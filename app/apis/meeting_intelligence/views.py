from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.decorators import api_view, parser_classes, permission_classes
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from app.models import Meeting
from app.tasks import process_meeting_recording_task
from utils.slack import notify_exception

from .serializers import (
    MeetingDetailSerializer,
    MeetingListSerializer,
    MeetingStatusSerializer,
    MeetingUploadSerializer,
)


def get_accessible_meetings(user):
    queryset = Meeting.objects.select_related("client", "deal").prefetch_related("ai_notes")

    if user.is_staff:
        return queryset

    return queryset.filter(Q(created_by=user) | Q(connected_by=user)).distinct()


def get_accessible_meeting(user, meeting_id):
    return get_object_or_404(get_accessible_meetings(user), pk=meeting_id)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
@parser_classes([MultiPartParser, FormParser])
def meeting_upload_api(request):
    serializer = MeetingUploadSerializer(data=request.data, context={"request": request})

    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    try:
        meeting = serializer.save()
        task = process_meeting_recording_task.delay(meeting.id, request.user.id)
    except Exception as error:
        notify_exception("Meeting upload enqueue failed", error)

        if "meeting" in locals():
            meeting.processing_status = "failed"
            meeting.processing_error = "Processing could not be started. Please try again later."
            meeting.save(update_fields=["processing_status", "processing_error", "updated_at"])

        return Response(
            {"detail": "Meeting was uploaded but processing could not be started."},
            status=status.HTTP_502_BAD_GATEWAY,
        )

    return Response(
        {
            "meeting_id": meeting.id,
            "task_id": task.id,
            "status": "processing",
            "message": "Meeting uploaded and processing started.",
        },
        status=status.HTTP_202_ACCEPTED,
    )


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def meeting_list_api(request):
    meetings = get_accessible_meetings(request.user).order_by("-created_at")
    serializer = MeetingListSerializer(meetings, many=True)
    return Response({"meetings": serializer.data}, status=status.HTTP_200_OK)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def meeting_detail_api(request, meeting_id):
    meeting = get_accessible_meeting(request.user, meeting_id)
    serializer = MeetingDetailSerializer(meeting)
    return Response(serializer.data, status=status.HTTP_200_OK)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def meeting_status_api(request, meeting_id):
    meeting = get_accessible_meeting(request.user, meeting_id)
    serializer = MeetingStatusSerializer(meeting)
    return Response(serializer.data, status=status.HTTP_200_OK)
