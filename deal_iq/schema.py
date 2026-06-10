def filter_api_paths(endpoints):
    documented_paths = {
        "/api/v1/email-generator/",
        "/api/v1/proposal-generator/",
        "/api/v1/lead-discovery/refresh/",
    }

    return [
        (path, path_regex, method, callback)
        for path, path_regex, method, callback in endpoints
        if path in documented_paths
        or (
            path.startswith("/api/v1/lead-discovery/")
            and path.endswith("/deal-suggestion/")
        )
    ]
