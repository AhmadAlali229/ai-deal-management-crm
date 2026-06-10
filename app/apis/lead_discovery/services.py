from utils.slack import notify_exception

from .constants import PEOPLE_SEARCH_COMPANY_LIMIT, PRODUCT_PROFILES
from .llm import (
    extract_people,
    generate_company_search_queries,
    score_companies,
)
from .repositories import save_company_leads, save_people_for_company
from .tavily_client import normalize_tavily_results, search_tavily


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
            notify_exception(
                f"Tavily company search failed for query '{query}'",
                error,
            )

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
        search_results = normalize_tavily_results(tavily_response)
    except Exception as error:
        notify_exception(
            f"Tavily people search failed for company '{company.company_name}'",
            error,
        )
        return []

    return extract_people(
        company_name=company.company_name,
        target_market=target_market,
        search_results=search_results,
    )


def save_people_for_companies(product_key, companies, target_market):
    for company in companies[:PEOPLE_SEARCH_COMPANY_LIMIT]:
        people = search_people_for_company(
            product_key=product_key,
            company=company,
            target_market=target_market,
        )

        save_people_for_company(
            company=company,
            people=people,
        )


def refresh_lead_discovery(
    product_key,
    target_market,
    city=None,
    max_results=10,
    include_people=True,
):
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