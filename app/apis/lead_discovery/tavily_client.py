import os

from tavily import TavilyClient

from .constants import TAVILY_SEARCH_PARAMS


def get_tavily_client():
    api_key = os.environ.get("TAVILY_API_KEY")

    if not api_key:
        raise RuntimeError("TAVILY_API_KEY is not configured")

    return TavilyClient(api_key=api_key)


def search_tavily(query):
    tavily_client = get_tavily_client()

    return tavily_client.search(
        query=query,
        **TAVILY_SEARCH_PARAMS,
    )


def normalize_tavily_results(tavily_response):
    results = tavily_response.get("results", [])
    normalized_results = []

    for result in results:
        normalized_results.append(
            {
                "title": result.get("title"),
                "url": result.get("url"),
                "content": result.get("content"),
                "raw_content": result.get("raw_content"),
                "score": result.get("score"),
            }
        )

    return normalized_results