LEAD_DISCOVERY_PRIMARY_MODEL = "openai/gpt-oss-120b"
LEAD_DISCOVERY_BACKUP_MODEL = "openai/gpt-oss-20b"

GROQ_COMPLETION_PARAMS = {
    "temperature": 0.2,
    "timeout": 30.0,
    "response_format": {"type": "json_object"},
}

TAVILY_SEARCH_PARAMS = {
    "search_depth": "basic",
    "max_results": 5,
    "include_answer": False,
    "include_raw_content": False,
}

VALID_PRODUCT_KEYS = ["hyrdd", "inviews", "jobbit"]

DEFAULT_TARGET_MARKET = "Saudi Arabia"
DEFAULT_MAX_RESULTS = 10
MAX_ALLOWED_RESULTS = 10
PEOPLE_SEARCH_COMPANY_LIMIT = 3

EMPTY_LEAD_DISCOVERY_RESPONSE = {
    "product_key": None,
    "product_name": None,
    "target_market": None,
    "companies": [],
    "search_queries_used": [],
    "warnings": [],
}
EMPTY_SEARCH_QUERIES_RESPONSE = {
    "queries": [],
}

EMPTY_SCORE_COMPANIES_RESPONSE = {
    "companies": [],
    "warnings": [
        "Lead scoring failed. No companies were generated."
    ],
}

EMPTY_EXTRACT_PEOPLE_RESPONSE = {
    "people": [],
}

EMPTY_DEAL_SUGGESTION_RESPONSE = {
    "recommended_angle": None,
    "suggested_product": None,
    "tone": None,
    "opening_line": None,
}

PRODUCT_PROFILES = {
    "hyrdd": {
        "name": "Hyrdd",
        "type": "B2B",
        "description": (
            "Employer-side hiring and recruitment platform that helps companies "
            "manage and improve the recruitment process."
        ),
        "similar_products": [
            "Workday",
            "SmartRecruiters",
            "Taleo",
        ],
        "ideal_customers": [
            "Large companies hiring frequently",
            "Government and semi-government entities",
            "Enterprise companies with structured HR teams",
            "Recruitment-heavy organizations",
            "Companies with active careers pages",
            "Companies expanding their workforce in Saudi Arabia",
        ],
        "target_industries": [
            "Enterprise",
            "Government",
            "Semi-government",
            "Healthcare",
            "Retail",
            "Hospitality",
            "Technology",
            "Banking",
            "Telecom",
            "Construction",
            "Recruitment agencies",
        ],
        "buyer_personas": [
            "Chief Human Resources Officer",
            "HR Director",
            "Head of Talent Acquisition",
            "Recruitment Manager",
            "People Operations Manager",
        ],
        "search_signals": [
            "careers page",
            "job openings",
            "talent acquisition",
            "recruitment",
            "hiring",
            "HR department",
            "applicant tracking system",
            "graduate program",
        ],
    },
    "inviews": {
        "name": "inviews",
        "type": "B2B",
        "description": (
            "Scientific people assessment and development product that helps "
            "organizations measure, evaluate, and develop people beyond hiring."
        ),
        "similar_products": [
            "Pymetrics",
            "SHL",
        ],
        "ideal_customers": [
            "Companies running employee assessments",
            "Organizations with talent development programs",
            "Companies with leadership development programs",
            "Universities and education institutions",
            "Training academies",
            "Government entities running capability-building programs",
            "HR consulting firms",
        ],
        "target_industries": [
            "Government",
            "Education",
            "Training",
            "Consulting",
            "Banking",
            "Telecom",
            "Large enterprises",
            "Human capital development",
        ],
        "buyer_personas": [
            "HR Director",
            "Learning and Development Manager",
            "Talent Management Director",
            "Assessment Manager",
            "Organizational Development Manager",
            "People Analytics Manager",
        ],
        "search_signals": [
            "assessment",
            "talent development",
            "leadership development",
            "employee development",
            "psychometric assessment",
            "graduate assessment",
            "capability building",
            "learning and development",
        ],
    },
    "jobbit": {
        "name": "jobbit",
        "type": "B2C with B2B channels",
        "description": (
            "Job seeker-focused product that helps individuals improve their job search, "
            "career readiness, and employment opportunities. It can also be sold through "
            "universities, career centers, bootcamps, and Saudization programs."
        ),
        "similar_products": [
            "Job seeker platforms",
            "Career readiness platforms",
            "University career services tools",
        ],
        "ideal_customers": [
            "Universities",
            "Colleges",
            "Career centers",
            "Bootcamps",
            "Training providers",
            "Saudization programs",
            "Graduate employment programs",
            "Government employment initiatives",
            "Organizations supporting job seekers",
        ],
        "target_industries": [
            "Education",
            "Training",
            "Government programs",
            "Career services",
            "Bootcamps",
            "Employment initiatives",
            "Nonprofits",
            "Human capital development",
        ],
        "buyer_personas": [
            "Career Services Director",
            "University Partnerships Manager",
            "Student Affairs Director",
            "Training Program Manager",
            "Employability Manager",
            "Saudization Program Manager",
            "Business Development Manager",
        ],
        "search_signals": [
            "career center",
            "graduate employment",
            "student employability",
            "job seekers",
            "career readiness",
            "Saudization program",
            "training bootcamp",
            "employment program",
        ],
    },
}

GENERATE_SEARCH_QUERIES_PROMPT = """
TASK:
Generate web search queries to find real companies or organizations in Saudi Arabia
that could be potential customers for the selected product.

GUIDELINES:
- Return only valid JSON.
- Do not return markdown.
- Do not wrap the JSON in code fences.
- Do not add explanations.
- Queries must target Saudi Arabia.
- Queries must be specific and useful for Tavily/web search.
- Keep each query under 400 characters.
- Generate exactly 3 company discovery queries.
- The JSON object must contain exactly this key:
  {
    "queries": [string, string, string]
  }
"""

SCORE_COMPANIES_PROMPT = """
TASK:
Analyze real web search results and identify companies or organizations that are likely
potential customers for the selected product.

GUIDELINES:
- Return only valid JSON.
- Do not return markdown.
- Do not wrap the JSON in code fences.
- Do not invent companies.
- Only use companies or organizations that appear in the provided search results.
- Do not return a company unless it has at least one source URL.
- fit_score must be an integer from 0 to 100.
- confidence must be one of: low, medium, high.
- If a field cannot be verified, use null.
- Return at most the requested max_results.
- The JSON object must contain exactly these keys:
  {
    "companies": [
      {
        "company_name": string,
        "website": string or null,
        "industry": string or null,
        "location": string or null,
        "fit_score": number,
        "confidence": "low" | "medium" | "high",
        "why_it_fits": string,
        "matched_signals": [string],
        "suggested_pitch": string,
        "sources": [string],
        "people": []
      }
    ],
    "warnings": [string]
  }
"""

EXTRACT_PEOPLE_PROMPT = """
TASK:
Analyze web search results and extract potential decision makers for a company.

GUIDELINES:
- Return only valid JSON.
- Do not return markdown.
- Do not wrap the JSON in code fences.
- Do not invent people.
- Only use people that appear in the provided search results.
- If name or title is unclear, use null.
- confidence must be one of: low, medium, high.
- Return at most 3 people.
- The JSON object must contain exactly this key:
  {
    "people": [
      {
        "name": string or null,
        "title": string or null,
        "email": string or null,
        "phone": string or null,
        "linkedin_url": string or null,
        "confidence": "low" | "medium" | "high",
        "source": string or null
      }
    ]
  }
"""

DEAL_SUGGESTION_PROMPT = """
TASK:
Generate a concise sales approach suggestion for a discovered lead.

GUIDELINES:
- Return only valid JSON.
- Do not return markdown.
- Do not wrap the JSON in code fences.
- Do not invent facts outside the provided company and product context.
- Keep each field short and practical.
- The JSON object must contain exactly these keys:
  {
    "recommended_angle": string or null,
    "suggested_product": string or null,
    "tone": string or null,
    "opening_line": string or null
  }
"""
