from rest_framework import status
from rest_framework.decorators import api_view, throttle_classes
from rest_framework.response import Response

from app.models import LeadCompany
from utils.logging import log_exception

from .constants import EMPTY_LEAD_DISCOVERY_RESPONSE, PRODUCT_PROFILES
from .serializers import (
    LeadCompanySerializer,
    LeadDiscoveryListQuerySerializer,
    LeadDiscoveryRefreshSerializer,
)
from .services import refresh_lead_discovery
from .throttles import LeadDiscoveryRateThrottle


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
        queryset = LeadCompany.objects.prefetch_related(
            "sources",
            "people",
        ).filter(
            target_market=target_market,
        )

        if product_key:
            queryset = queryset.filter(product_key=product_key)

        if city:
            queryset = queryset.filter(city=city)

        queryset = queryset.order_by("-fit_score", "-last_verified_at")[:limit]
        companies = LeadCompanySerializer(queryset, many=True).data

    except Exception as error:
        log_exception("Lead discovery list failed", error)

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

    response_data = {
        "product_key": product_key,
        "product_name": PRODUCT_PROFILES.get(product_key, {}).get("name") if product_key else None,
        "target_market": target_market,
        "companies": companies,
        "warnings": [],
    }

    return Response(response_data, status=status.HTTP_200_OK)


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
        companies = LeadCompanySerializer(saved_companies, many=True).data

    except Exception as error:
        log_exception("Lead discovery refresh failed", error)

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

    response_data = {
        "product_key": product_key,
        "product_name": PRODUCT_PROFILES.get(product_key, {}).get("name"),
        "target_market": target_market,
        "companies": companies,
        "search_queries_used": refresh_result.get("search_queries_used", []),
        "warnings": refresh_result.get("warnings", []),
    }

    return Response(response_data, status=status.HTTP_200_OK)