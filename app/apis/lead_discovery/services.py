import json

from django.db import transaction

from app.apis.utils import call_groq_json_model
from app.models import LeadCompany, LeadPerson, LeadSource

from .constants import (
    EXTRACT_PEOPLE_PROMPT,
    GENERATE_SEARCH_QUERIES_PROMPT,
    GROQ_COMPLETION_PARAMS,
    LEAD_DISCOVERY_BACKUP_MODEL,
    LEAD_DISCOVERY_PRIMARY_MODEL,
    PEOPLE_SEARCH_COMPANY_LIMIT,
    PRODUCT_PROFILES,
    SCORE_COMPANIES_PROMPT,
)
from .tavily_client import normalize_tavily_results, search_tavily


def call_lead_discovery_model(system_prompt, user_input):
    try:
        return call_groq_json_model(
            model_name=LEAD_DISCOVERY_PRIMARY_MODEL,
            system_prompt=system_prompt,
            user_input=user_input,
            groq_params=GROQ_COMPLETION_PARAMS,
        )
    except Exception as error:
        print(f"Lead discovery primary model failed: {error}")

        return call_groq_json_model(
            model_name=LEAD_DISCOVERY_BACKUP_MODEL,
            system_prompt=system_prompt,
            user_input=user_input,
            groq_params=GROQ_COMPLETION_PARAMS,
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
    )

    queries = response.get("queries", [])

    return [
        query.strip()
        for query in queries
        if isinstance(query, str) and query.strip()
    ]


def run_company_searches(queries):
    all_results = []
    queries_used = []

    for query in queries:
        try:
            tavily_response = search_tavily(query)
            normalized_results = normalize_tavily_results(tavily_response)

            all_results.extend(normalized_results)
            queries_used.append(query)
        except Exception as error:
            print(f"Tavily company search failed for query '{query}': {error}")

    return all_results, queries_used


def deduplicate_results(results):
    seen_urls = set()
    deduplicated_results = []

    for result in results:
        url = result.get("url")

        if not url or url in seen_urls:
            continue

        seen_urls.add(url)
        deduplicated_results.append(result)

    return deduplicated_results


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


def find_source_detail(source_url, search_results):
    for result in search_results:
        if result.get("url") == source_url:
            return result

    return {}


@transaction.atomic
def save_company_leads(product_key, target_market, city, companies, search_results):
    saved_companies = []

    for company_data in companies:
        company_name = company_data.get("company_name")

        if not company_name:
            continue

        website = company_data.get("website")

        company, _ = LeadCompany.objects.update_or_create(
            product_key=product_key,
            company_name=company_name,
            website=website,
            defaults={
                "industry": company_data.get("industry"),
                "location": company_data.get("location"),
                "fit_score": company_data.get("fit_score") or 0,
                "confidence": company_data.get("confidence") or "low",
                "why_it_fits": company_data.get("why_it_fits"),
                "suggested_pitch": company_data.get("suggested_pitch"),
                "matched_signals": company_data.get("matched_signals") or [],
                "source_provider": "tavily",
                "target_market": target_market,
                "city": city,
            },
        )

        for source_url in company_data.get("sources", []):
            source_detail = find_source_detail(source_url, search_results)

            LeadSource.objects.update_or_create(
                company=company,
                url=source_url,
                defaults={
                    "title": source_detail.get("title"),
                    "snippet": source_detail.get("content"),
                },
            )

        saved_companies.append(company)

    return saved_companies


def build_people_search_query(product_key, company_name, target_market):
    product_profile = PRODUCT_PROFILES[product_key]
    buyer_personas = product_profile.get("buyer_personas", [])

    persona_query = " OR ".join(
        [f'"{persona}"' for persona in buyer_personas[:3]]
    )

    return f'site:linkedin.com/in "{company_name}" ({persona_query}) "{target_market}"'


def search_people_for_company(product_key, company, target_market):
    query = build_people_search_query(
        product_key=product_key,
        company_name=company.company_name,
        target_market=target_market,
    )

    try:
        tavily_response = search_tavily(query)
        results = normalize_tavily_results(tavily_response)
    except Exception as error:
        print(f"Tavily people search failed for company '{company.company_name}': {error}")
        return []

    user_input = json.dumps(
        {
            "company_name": company.company_name,
            "target_market": target_market,
            "search_results": results,
        },
        ensure_ascii=False,
    )

    try:
        response = call_lead_discovery_model(
            system_prompt=EXTRACT_PEOPLE_PROMPT,
            user_input=user_input,
        )
    except Exception as error:
        print(f"People extraction failed for company '{company.company_name}': {error}")
        return []

    return response.get("people", [])


@transaction.atomic
def save_people_for_companies(product_key, companies, target_market):
    for company in companies[:PEOPLE_SEARCH_COMPANY_LIMIT]:
        people = search_people_for_company(
            product_key=product_key,
            company=company,
            target_market=target_market,
        )

        for person_data in people:
            name = person_data.get("name")
            linkedin_url = person_data.get("linkedin_url")

            if not name and not linkedin_url:
                continue

            LeadPerson.objects.update_or_create(
                company=company,
                name=name,
                linkedin_url=linkedin_url,
                defaults={
                    "title": person_data.get("title"),
                    "confidence": person_data.get("confidence") or "low",
                    "source": person_data.get("source"),
                },
            )


def refresh_lead_discovery(product_key, target_market, city=None, max_results=10, include_people=True):
    queries = generate_company_search_queries(
        product_key=product_key,
        target_market=target_market,
        city=city,
    )

    search_results, queries_used = run_company_searches(queries)
    search_results = deduplicate_results(search_results)

    companies, warnings = score_companies(
        product_key=product_key,
        target_market=target_market,
        city=city,
        search_results=search_results,
        max_results=max_results,
    )

    saved_companies = save_company_leads(
        product_key=product_key,
        target_market=target_market,
        city=city,
        companies=companies,
        search_results=search_results,
    )

    if include_people:
        save_people_for_companies(
            product_key=product_key,
            companies=saved_companies,
            target_market=target_market,
        )
        warnings.append(
            "People results are based on public search results and should be manually verified."
        )

    return {
        "saved_companies": saved_companies,
        "search_queries_used": queries_used,
        "warnings": warnings,
    }