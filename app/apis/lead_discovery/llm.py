import json

from utils.groq_client import call_groq_json_model_with_fallback

from .constants import (
    EMPTY_EXTRACT_PEOPLE_RESPONSE,
    EMPTY_DEAL_SUGGESTION_RESPONSE,
    EMPTY_SCORE_COMPANIES_RESPONSE,
    EMPTY_SEARCH_QUERIES_RESPONSE,
    DEAL_SUGGESTION_PROMPT,
    EXTRACT_PEOPLE_PROMPT,
    GENERATE_SEARCH_QUERIES_PROMPT,
    GROQ_COMPLETION_PARAMS,
    LEAD_DISCOVERY_BACKUP_MODEL,
    LEAD_DISCOVERY_PRIMARY_MODEL,
    PRODUCT_PROFILES,
    SCORE_COMPANIES_PROMPT,
)


def call_lead_discovery_model(system_prompt, user_input, default_response, log_prefix):
    return call_groq_json_model_with_fallback(
        primary_model_name=LEAD_DISCOVERY_PRIMARY_MODEL,
        backup_model_name=LEAD_DISCOVERY_BACKUP_MODEL,
        system_prompt=system_prompt,
        user_input=user_input,
        groq_params=GROQ_COMPLETION_PARAMS,
        default_response=default_response,
        log_prefix=log_prefix,
    )


def generate_company_search_queries(product_key, target_market, city=None):
    product_profile = PRODUCT_PROFILES[product_key]

    user_input = json.dumps(
        {
            "product_key": product_key,
            "product_profile": product_profile,
            "target_market": target_market,
            "city": city,
        },
        ensure_ascii=False,
    )

    response = call_lead_discovery_model(
        system_prompt=GENERATE_SEARCH_QUERIES_PROMPT,
        user_input=user_input,
        default_response=EMPTY_SEARCH_QUERIES_RESPONSE,
        log_prefix="Lead discovery search query generation",
    )

    queries = response.get("queries", [])

    return [
        query.strip()
        for query in queries
        if isinstance(query, str) and query.strip()
    ]


def score_companies(product_key, target_market, city, search_results, max_results):
    product_profile = PRODUCT_PROFILES[product_key]

    user_input = json.dumps(
        {
            "product_key": product_key,
            "product_profile": product_profile,
            "target_market": target_market,
            "city": city,
            "max_results": max_results,
            "search_results": search_results,
        },
        ensure_ascii=False,
    )

    response = call_lead_discovery_model(
        system_prompt=SCORE_COMPANIES_PROMPT,
        user_input=user_input,
        default_response=EMPTY_SCORE_COMPANIES_RESPONSE,
        log_prefix="Lead discovery company scoring",
    )

    companies = response.get("companies", [])
    warnings = response.get("warnings", [])

    clean_companies = []

    for company in companies:
        sources = company.get("sources") or []

        if not sources:
            continue

        clean_companies.append(
            {
                "company_name": company.get("company_name"),
                "website": company.get("website"),
                "industry": company.get("industry"),
                "location": company.get("location"),
                "fit_score": company.get("fit_score") or 0,
                "confidence": company.get("confidence") or "low",
                "why_it_fits": company.get("why_it_fits"),
                "matched_signals": company.get("matched_signals") or [],
                "suggested_pitch": company.get("suggested_pitch"),
                "sources": sources,
            }
        )

    clean_companies.sort(
        key=lambda item: item.get("fit_score") or 0,
        reverse=True,
    )

    return clean_companies[:max_results], warnings


def extract_people(company_name, target_market, search_results):
    user_input = json.dumps(
        {
            "company_name": company_name,
            "target_market": target_market,
            "search_results": search_results,
        },
        ensure_ascii=False,
    )

    response = call_lead_discovery_model(
        system_prompt=EXTRACT_PEOPLE_PROMPT,
        user_input=user_input,
        default_response=EMPTY_EXTRACT_PEOPLE_RESPONSE,
        log_prefix="Lead discovery people extraction",
    )

    return response.get("people", [])


def generate_deal_suggestion(company):
    product_profile = PRODUCT_PROFILES.get(company.product_key, {})

    user_input = json.dumps(
        {
            "company_name": company.company_name,
            "industry": company.industry,
            "fit_score": company.fit_score,
            "confidence": company.confidence,
            "why_it_fits": company.why_it_fits,
            "suggested_pitch": company.suggested_pitch,
            "matched_signals": company.matched_signals,
            "product_key": company.product_key,
            "product_profile": product_profile,
        },
        ensure_ascii=False,
    )

    return call_lead_discovery_model(
        system_prompt=DEAL_SUGGESTION_PROMPT,
        user_input=user_input,
        default_response=EMPTY_DEAL_SUGGESTION_RESPONSE,
        log_prefix="Lead discovery deal suggestion",
    )
