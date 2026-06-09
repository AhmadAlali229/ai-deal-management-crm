def filter_api_paths(endpoints):
    documented_prefixes = (
        "/api/v1/email-generator/",
        "/api/v1/proposal-generator/",
        "/api/v1/lead-discovery/",
    )

    return [
        (path, path_regex, method, callback)
        for path, path_regex, method, callback in endpoints
        if path.startswith(documented_prefixes)
    ]
