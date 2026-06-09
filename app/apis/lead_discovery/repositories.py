from django.db import transaction

from app.models import LeadCompany, LeadPerson, LeadSource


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
            company_name=company_name,
            website=website,
            defaults={
                "product_key": product_key,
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


@transaction.atomic
def save_people_for_company(company, people):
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
                "email": person_data.get("email"),
                "phone": person_data.get("phone"),
                "confidence": person_data.get("confidence") or "low",
                "source": person_data.get("source"),
            },
        )
