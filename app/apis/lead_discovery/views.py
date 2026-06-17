from celery.result import AsyncResult
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework import serializers as drf_serializers
from rest_framework.decorators import api_view, throttle_classes
from rest_framework.response import Response
from drf_spectacular.utils import OpenApiExample, extend_schema, inline_serializer

from app.models import LeadCompany, LeadCompanyContactStatus
from app.tasks import run_lead_discovery_refresh_task
from deal_iq.celery import app as celery_app
from utils.slack import notify_exception

from .constants import EMPTY_LEAD_DISCOVERY_RESPONSE, PRODUCT_PROFILES
from .serializers import (
    LeadCompanySerializer,
    LeadContactStatusSerializer,
    LeadDiscoveryListQuerySerializer,
    LeadDiscoveryRefreshSerializer,
    PreviousLeadDiscoveryQuerySerializer,
)
from .throttles import LeadDiscoveryRateThrottle
from .llm import generate_deal_suggestion


def serialize_companies(companies, request):
    return LeadCompanySerializer(
        companies,
        many=True,
        context={"request": request},
    ).data


def get_contacted_company_ids(user):
    return LeadCompanyContactStatus.objects.filter(
        user=user,
        is_contacted=True,
    ).values_list("company_id", flat=True)


def get_matching_companies(product_key, target_market, city=None):
    queryset = LeadCompany.objects.prefetch_related("sources", "people").filter(
        product_key=product_key,
        target_market=target_market,
    )

    if city:
        queryset = queryset.filter(city=city)

    return queryset


lead_discovery_ai_response_serializer = inline_serializer(
    name="LeadDiscoveryAIResponse",
    fields={
        "task_id": drf_serializers.CharField(required=False),
        "status": drf_serializers.CharField(required=False),
        "product_key": drf_serializers.CharField(allow_null=True),
        "product_name": drf_serializers.CharField(allow_null=True, required=False),
        "target_market": drf_serializers.CharField(allow_null=True),
        "source": drf_serializers.CharField(required=False),
        "warnings": drf_serializers.ListField(
            child=drf_serializers.CharField(),
            required=False,
        ),
    },
)


@api_view(["GET"])
def lead_discovery_list_api(request):
    serializer = LeadDiscoveryListQuerySerializer(data=request.query_params)

    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    product_key = serializer.validated_data.get("product_key")
    target_market = serializer.validated_data.get("target_market")
    city = serializer.validated_data.get("city")
    limit = serializer.validated_data.get("limit")

    try:
        queryset = LeadCompany.objects.prefetch_related("sources", "people").filter(
            target_market=target_market,
        )

        if product_key:
            queryset = queryset.filter(product_key=product_key)

        if city:
            queryset = queryset.filter(city=city)

        queryset = queryset.order_by("-fit_score", "-last_verified_at")[:limit]
        companies = serialize_companies(queryset, request)

    except Exception as error:
        notify_exception("Lead discovery list failed", error)

        return Response(
            {
                **EMPTY_LEAD_DISCOVERY_RESPONSE,
                "product_key": product_key,
                "product_name": PRODUCT_PROFILES.get(product_key, {}).get("name") if product_key else None,
                "target_market": target_market,
                "warnings": [
                    "Could not load saved lead discovery results."
                ],
            },
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    return Response(
        {
            "product_key": product_key,
            "product_name": PRODUCT_PROFILES.get(product_key, {}).get("name") if product_key else None,
            "target_market": target_market,
            "companies": companies,
            "warnings": [],
        },
        status=status.HTTP_200_OK,
    )


@extend_schema(
    tags=["Lead Discovery AI"],
    summary="Find leads with saved cache or AI/web discovery",
    description=(
        "AI-backed endpoint. Returns matching saved leads when available, otherwise "
        "queues a Tavily/Groq lead discovery refresh task."
    ),
    request=LeadDiscoveryRefreshSerializer,
    responses={200: lead_discovery_ai_response_serializer, 202: lead_discovery_ai_response_serializer},
    examples=[
        OpenApiExample(
            "Find leads request",
            value={
                "product_key": "hyrdd",
                "target_market": "Saudi Arabia",
                "city": "Riyadh",
                "max_results": 5,
            },
            request_only=True,
        )
    ],
)
@api_view(["POST"])
def lead_discovery_find_api(request):
    serializer = LeadDiscoveryRefreshSerializer(data=request.data)

    if not serializer.is_valid():
        return Response(
            {
                **EMPTY_LEAD_DISCOVERY_RESPONSE,
                "warnings": [serializer.errors],
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    product_key = serializer.validated_data.get("product_key")
    target_market = serializer.validated_data.get("target_market")
    city = serializer.validated_data.get("city")
    max_results = serializer.validated_data.get("max_results")

    try:
        contacted_ids = set(get_contacted_company_ids(request.user))
        existing_companies = (
            get_matching_companies(
                product_key=product_key,
                target_market=target_market,
                city=city,
            )
            .exclude(id__in=contacted_ids)
            .order_by("-fit_score", "-last_verified_at")[:max_results]
        )

        if existing_companies:
            return Response(
                {
                    "product_key": product_key,
                    "product_name": PRODUCT_PROFILES.get(product_key, {}).get("name"),
                    "target_market": target_market,
                    "companies": serialize_companies(existing_companies, request),
                    "source": "database",
                    "warnings": [],
                },
                status=status.HTTP_200_OK,
            )

        task = run_lead_discovery_refresh_task.delay(
            product_key=product_key,
            target_market=target_market,
            city=city,
            max_results=max_results,
            include_people=True,
            user_id=request.user.id,
            exclude_company_ids=list(contacted_ids),
        )

    except Exception as error:
        notify_exception("Lead discovery find failed", error)

        return Response(
            {
                **EMPTY_LEAD_DISCOVERY_RESPONSE,
                "product_key": product_key,
                "product_name": PRODUCT_PROFILES.get(product_key, {}).get("name"),
                "target_market": target_market,
                "warnings": [
                    "Lead discovery failed. Please try again later."
                ],
            },
            status=status.HTTP_502_BAD_GATEWAY,
        )

    return Response(
        {
            "task_id": task.id,
            "status": "queued",
            "product_key": product_key,
            "product_name": PRODUCT_PROFILES.get(product_key, {}).get("name"),
            "target_market": target_market,
            "source": "web_search",
            "warnings": [],
        },
        status=status.HTTP_202_ACCEPTED,
    )


@api_view(["GET"])
def lead_discovery_previous_api(request):
    serializer = PreviousLeadDiscoveryQuerySerializer(data=request.query_params)

    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    product_key = serializer.validated_data.get("product_key")
    contacted = serializer.validated_data.get("contacted")
    date_from = serializer.validated_data.get("date_from")
    date_to = serializer.validated_data.get("date_to")

    queryset = LeadCompany.objects.prefetch_related("sources", "people").all()

    if product_key:
        queryset = queryset.filter(product_key=product_key)

    if date_from:
        queryset = queryset.filter(last_discovered_at__date__gte=date_from)

    if date_to:
        queryset = queryset.filter(last_discovered_at__date__lte=date_to)

    contacted_ids = get_contacted_company_ids(request.user)

    if contacted == "yes":
        queryset = queryset.filter(id__in=contacted_ids)
    elif contacted == "no":
        queryset = queryset.exclude(id__in=contacted_ids)

    queryset = queryset.order_by("-last_discovered_at", "-fit_score")

    return Response(
        {
            "companies": serialize_companies(queryset, request),
            "warnings": [],
        },
        status=status.HTTP_200_OK,
    )


@api_view(["POST"])
def lead_discovery_contacted_api(request, company_id):
    serializer = LeadContactStatusSerializer(data=request.data)

    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    company = get_object_or_404(LeadCompany, pk=company_id)
    is_contacted = serializer.validated_data["is_contacted"]

    contact_status, _ = LeadCompanyContactStatus.objects.get_or_create(
        user=request.user,
        company=company,
    )
    contact_status.is_contacted = is_contacted
    contact_status.contacted_at = timezone.now() if is_contacted else None
    contact_status.save(update_fields=["is_contacted", "contacted_at", "updated_at"])

    return Response(
        {
            "company": LeadCompanySerializer(company, context={"request": request}).data,
        },
        status=status.HTTP_200_OK,
    )


@extend_schema(
    tags=["Lead Discovery AI"],
    summary="Generate a Groq sales approach for a discovered lead",
    description="AI-backed endpoint. Generates a concise deal suggestion for a saved lead company.",
    request=None,
    responses={
        200: inline_serializer(
            name="LeadDiscoveryDealSuggestionResponse",
            fields={
                "recommended_angle": drf_serializers.CharField(allow_null=True),
                "suggested_product": drf_serializers.CharField(allow_null=True),
                "tone": drf_serializers.CharField(allow_null=True),
                "opening_line": drf_serializers.CharField(allow_null=True),
            },
        )
    },
)
@api_view(["POST"])
def lead_discovery_deal_suggestion_api(request, company_id):
    company = get_object_or_404(LeadCompany, pk=company_id)

    try:
        suggestion = generate_deal_suggestion(company)
    except Exception as error:
        notify_exception("Lead discovery deal suggestion failed", error)
        return Response(
            {
                "recommended_angle": None,
                "suggested_product": None,
                "tone": None,
                "opening_line": None,
                "warnings": ["Could not generate deal suggestion."],
            },
            status=status.HTTP_502_BAD_GATEWAY,
        )

    return Response(suggestion, status=status.HTTP_200_OK)


@extend_schema(
    tags=["Lead Discovery AI"],
    summary="Queue a Tavily/Groq lead discovery refresh",
    description="AI-backed endpoint. Starts a background lead discovery refresh using Tavily search and Groq scoring.",
    request=LeadDiscoveryRefreshSerializer,
    responses={202: lead_discovery_ai_response_serializer},
    examples=[
        OpenApiExample(
            "Refresh leads request",
            value={
                "product_key": "inviews",
                "target_market": "Saudi Arabia",
                "city": "Riyadh",
                "max_results": 5,
                "include_people": True,
            },
            request_only=True,
        )
    ],
)
@api_view(["POST"])
@throttle_classes([LeadDiscoveryRateThrottle])
def lead_discovery_refresh_api(request):
    serializer = LeadDiscoveryRefreshSerializer(data=request.data)

    if not serializer.is_valid():
        return Response(
            {
                **EMPTY_LEAD_DISCOVERY_RESPONSE,
                "warnings": [serializer.errors],
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    product_key = serializer.validated_data.get("product_key")
    target_market = serializer.validated_data.get("target_market")
    city = serializer.validated_data.get("city")
    max_results = serializer.validated_data.get("max_results")
    include_people = serializer.validated_data.get("include_people")

    try:
        task = run_lead_discovery_refresh_task.delay(
            product_key=product_key,
            target_market=target_market,
            city=city,
            max_results=max_results,
            include_people=include_people,
            user_id=request.user.id,
        )

    except Exception as error:
        notify_exception("Lead discovery refresh failed", error)

        return Response(
            {
                **EMPTY_LEAD_DISCOVERY_RESPONSE,
                "product_key": product_key,
                "product_name": PRODUCT_PROFILES.get(product_key, {}).get("name"),
                "target_market": target_market,
                "warnings": [
                    "Lead discovery refresh failed. Please try again later."
                ],
            },
            status=status.HTTP_502_BAD_GATEWAY,
        )

    return Response(
        {
            "task_id": task.id,
            "status": "queued",
            "product_key": product_key,
            "product_name": PRODUCT_PROFILES.get(product_key, {}).get("name"),
            "target_market": target_market,
            "warnings": [],
        },
        status=status.HTTP_202_ACCEPTED,
    )


@api_view(["GET"])
def lead_discovery_task_status_api(request, task_id):
    result = AsyncResult(task_id, app=celery_app)

    if result.ready():
        return Response(
            {"state": result.state, "result": result.result},
            status=status.HTTP_200_OK,
        )

    return Response({"state": result.state}, status=status.HTTP_200_OK)
