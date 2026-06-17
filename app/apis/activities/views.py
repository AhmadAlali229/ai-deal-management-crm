from django.shortcuts import get_object_or_404
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status

from app.models import Activity, ActivityLink, ActivityType

from .serializers import (
    ActivityListQuerySerializer,
    ActivitySerializer,
    ActivityTypeSerializer,
    ActivityTypeWriteSerializer,
    ActivityWriteSerializer,
)
from .services import (
    DEFAULT_ACTIVITY_TYPES,
    create_activity,
    delete_activity,
    mark_activity_done,
    update_activity,
)


# ─── Activity list / create ───────────────────────────────────────────────────

@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def activities_list_api(request):
    if request.method == "GET":
        return _list_activities(request)
    return _create_activity(request)


def _list_activities(request):
    query_ser = ActivityListQuerySerializer(data=request.query_params)
    if not query_ser.is_valid():
        return Response(
            {"status": "error", "message": query_ser.errors},
            status=status.HTTP_400_BAD_REQUEST,
        )

    params = query_ser.validated_data
    qs = Activity.objects.prefetch_related("links", "guests").select_related("owner")

    if params.get("type"):
        qs = qs.filter(type=params["type"])
    if params.get("status"):
        qs = qs.filter(status=params["status"])
    if params.get("due_date_from"):
        qs = qs.filter(due_date__gte=params["due_date_from"])
    if params.get("due_date_to"):
        qs = qs.filter(due_date__lte=params["due_date_to"])
    if params.get("owner"):
        qs = qs.filter(owner_id=params["owner"])

    if params.get("linked_type") and params.get("linked_id"):
        link_ids = ActivityLink.objects.filter(
            linked_type=params["linked_type"],
            linked_id=params["linked_id"],
        ).values_list("activity_id", flat=True)
        qs = qs.filter(id__in=link_ids)

    activities = ActivitySerializer(qs, many=True).data
    return Response({"status": "success", "activities": activities})


def _create_activity(request):
    ser = ActivityWriteSerializer(data=request.data)
    if not ser.is_valid():
        return Response(
            {"status": "error", "message": ser.errors},
            status=status.HTTP_400_BAD_REQUEST,
        )

    activity = create_activity(ser.validated_data, user=request.user)
    return Response(
        {"status": "success", "activity": ActivitySerializer(activity).data},
        status=status.HTTP_201_CREATED,
    )


# ─── Activity detail / update / delete ───────────────────────────────────────

@api_view(["GET", "PUT", "DELETE"])
@permission_classes([IsAuthenticated])
def activity_detail_api(request, pk):
    activity = get_object_or_404(
        Activity.objects.prefetch_related("links", "guests").select_related("owner"),
        pk=pk,
    )

    if request.method == "GET":
        return Response({"status": "success", "activity": ActivitySerializer(activity).data})

    if request.method == "DELETE":
        delete_activity(activity)
        return Response({"status": "success", "message": "Activity deleted."})

    # PUT
    ser = ActivityWriteSerializer(data=request.data)
    if not ser.is_valid():
        return Response(
            {"status": "error", "message": ser.errors},
            status=status.HTTP_400_BAD_REQUEST,
        )

    activity = update_activity(activity, ser.validated_data, user=request.user)
    return Response({"status": "success", "activity": ActivitySerializer(activity).data})


# ─── Mark done ────────────────────────────────────────────────────────────────

@api_view(["PATCH"])
@permission_classes([IsAuthenticated])
def activity_done_api(request, pk):
    activity = get_object_or_404(Activity, pk=pk)
    if activity.status == "done":
        return Response(
            {"status": "error", "message": "Activity is already marked as done."},
            status=status.HTTP_400_BAD_REQUEST,
        )
    activity = mark_activity_done(activity)
    return Response({"status": "success", "activity": ActivitySerializer(activity).data})


# ─── Bulk create ──────────────────────────────────────────────────────────────

@api_view(["POST"])
@permission_classes([IsAuthenticated])
def activities_bulk_api(request):
    items = request.data if isinstance(request.data, list) else request.data.get("activities", [])
    if not items:
        return Response(
            {"status": "error", "message": "Provide a list of activities."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    created = []
    errors = []
    for idx, item in enumerate(items):
        ser = ActivityWriteSerializer(data=item)
        if not ser.is_valid():
            errors.append({"index": idx, "errors": ser.errors})
            continue
        try:
            activity = create_activity(ser.validated_data, user=request.user)
            created.append(ActivitySerializer(activity).data)
        except Exception as exc:
            errors.append({"index": idx, "errors": str(exc)})

    return Response(
        {
            "status": "success",
            "created": created,
            "errors": errors,
        },
        status=status.HTTP_201_CREATED if created else status.HTTP_400_BAD_REQUEST,
    )


# ─── Activity types ───────────────────────────────────────────────────────────

@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def activity_types_api(request):
    if request.method == "GET":
        custom = ActivityTypeSerializer(
            ActivityType.objects.filter(created_by=request.user), many=True
        ).data
        return Response({
            "status": "success",
            "defaults": DEFAULT_ACTIVITY_TYPES,
            "custom": custom,
        })

    ser = ActivityTypeWriteSerializer(data=request.data)
    if not ser.is_valid():
        return Response(
            {"status": "error", "message": ser.errors},
            status=status.HTTP_400_BAD_REQUEST,
        )

    if ActivityType.objects.filter(
        name__iexact=ser.validated_data["name"], created_by=request.user
    ).exists():
        return Response(
            {"status": "error", "message": "You already have a custom type with this name."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    activity_type = ActivityType.objects.create(
        name=ser.validated_data["name"],
        icon=ser.validated_data.get("icon") or None,
        color=ser.validated_data.get("color") or None,
        created_by=request.user,
    )
    return Response(
        {"status": "success", "activity_type": ActivityTypeSerializer(activity_type).data},
        status=status.HTTP_201_CREATED,
    )


@api_view(["DELETE"])
@permission_classes([IsAuthenticated])
def activity_type_detail_api(request, pk):
    activity_type = get_object_or_404(ActivityType, pk=pk, created_by=request.user)
    activity_type.delete()
    return Response({"status": "success", "message": "Activity type deleted."})
