from django.shortcuts import get_object_or_404
from django.utils import timezone
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import status
from rest_framework.decorators import api_view, throttle_classes
from rest_framework.response import Response
from rest_framework import serializers as drf_serializers

from app.models import LeadCompany, LeadCompanyContactStatus
from utils.slack import notify_exception

from .constants import EMPTY_LEAD_DISCOVERY_RESPONSE, PRODUCT_PROFILES
from .serializers import (
    LeadCompanySerializer,
    LeadContactStatusSerializer,
    LeadDiscoveryListQuerySerializer,
    LeadDiscoveryRefreshSerializer,
    PreviousLeadDiscoveryQuerySerializer,
)
from .services import refresh_lead_discovery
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


@extend_schema(
    tags=["Lead Discovery"],
    parameters=[LeadDiscoveryListQuerySerializer],
    responses=LeadCompanySerializer(many=True),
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
    tags=["Lead Discovery"],
    request=LeadDiscoveryRefreshSerializer,
    responses=LeadCompanySerializer(many=True),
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

        refresh_result = refresh_lead_discovery(
            product_key=product_key,
            target_market=target_market,
            city=city,
            max_results=max_results,
            include_people=True,
        )

        saved_companies = refresh_result.get("saved_companies", [])
        companies = [company for company in saved_companies if company.id not in contacted_ids]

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
            "product_key": product_key,
            "product_name": PRODUCT_PROFILES.get(product_key, {}).get("name"),
            "target_market": target_market,
            "companies": serialize_companies(companies, request),
            "source": "web_search",
            "warnings": refresh_result.get("warnings", []),
        },
        status=status.HTTP_200_OK,
    )


@extend_schema(
    tags=["Lead Discovery"],
    parameters=[PreviousLeadDiscoveryQuerySerializer],
    responses=LeadCompanySerializer(many=True),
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


@extend_schema(
    tags=["Lead Discovery"],
    request=LeadContactStatusSerializer,
    responses=LeadCompanySerializer,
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
    tags=["Lead Discovery"],
    request=None,
    responses=inline_serializer(
        name="LeadDiscoveryDealSuggestionResponse",
        fields={
            "recommended_angle": drf_serializers.CharField(allow_null=True),
            "suggested_product": drf_serializers.CharField(allow_null=True),
            "tone": drf_serializers.CharField(allow_null=True),
            "opening_line": drf_serializers.CharField(allow_null=True),
            "warnings": drf_serializers.ListField(
                child=drf_serializers.CharField(),
                required=False,
            ),
        },
    ),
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
    tags=["Lead Discovery"],
    request=LeadDiscoveryRefreshSerializer,
    responses=LeadCompanySerializer(many=True),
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
        refresh_result = refresh_lead_discovery(
            product_key=product_key,
            target_market=target_market,
            city=city,
            max_results=max_results,
            include_people=include_people,
        )

        saved_companies = refresh_result.get("saved_companies", [])
        companies = serialize_companies(saved_companies, request)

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
            "product_key": product_key,
            "product_name": PRODUCT_PROFILES.get(product_key, {}).get("name"),
            "target_market": target_market,
            "companies": companies,
            "search_queries_used": refresh_result.get("search_queries_used", []),
            "warnings": refresh_result.get("warnings", []),
        },
        status=status.HTTP_200_OK,
    )
