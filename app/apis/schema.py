AI_SWAGGER_EXACT_ENDPOINTS = {
    ("POST", "/api/v1/email-generator/"),
    ("POST", "/api/v1/proposal-generator/"),
    ("POST", "/api/v1/lead-discovery/find/"),
    ("POST", "/api/v1/lead-discovery/refresh/"),
    ("POST", "/api/v1/semantic-search/"),
    ("POST", "/api/v1/semantic-search/reindex/"),
    ("POST", "/api/v1/meeting-intelligence/upload/"),
    ("POST", "/api/v1/rag-chatbot/ask/"),
}


def is_ai_swagger_endpoint(path, method):
    normalized_path = path if path.startswith("/") else f"/{path}"
    normalized_method = method.upper()

    if (normalized_method, normalized_path) in AI_SWAGGER_EXACT_ENDPOINTS:
        return True

    return (
        normalized_method == "POST"
        and normalized_path.startswith("/api/v1/lead-discovery/")
        and normalized_path.endswith("/deal-suggestion/")
    )


def filter_ai_endpoints(endpoints):
    return [
        (path, path_regex, method, callback)
        for path, path_regex, method, callback in endpoints
        if is_ai_swagger_endpoint(path, method)
    ]
