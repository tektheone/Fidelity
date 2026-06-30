from urllib.parse import parse_qsl, urlencode, urljoin, urlsplit, urlunsplit

TRACKING_QUERY_PREFIXES = ("utm_",)
TRACKING_QUERY_PARAMS = {
    "fbclid",
    "gclid",
    "mc_cid",
    "mc_eid",
}


def normalize_url(url: str, base_url: str | None = None) -> str | None:
    absolute_url = urljoin(base_url, url) if base_url else url
    parsed = urlsplit(absolute_url.strip())

    scheme = parsed.scheme.lower()
    if scheme not in {"http", "https"}:
        return None

    hostname = parsed.hostname.lower() if parsed.hostname else ""
    if not hostname:
        return None

    try:
        parsed_port = parsed.port
    except ValueError:
        return None

    port = _normalized_port(parsed.scheme, parsed_port)
    netloc = hostname if port is None else f"{hostname}:{port}"
    path = parsed.path or "/"
    query = _normalize_query(parsed.query)

    return urlunsplit((scheme, netloc, path, query, ""))


def _normalized_port(scheme: str, port: int | None) -> int | None:
    if scheme == "http" and port == 80:
        return None
    if scheme == "https" and port == 443:
        return None
    return port


def _normalize_query(query: str) -> str:
    if not query:
        return ""

    query_pairs = parse_qsl(query, keep_blank_values=True)
    filtered_pairs = [
        (key, value)
        for key, value in query_pairs
        if not _is_tracking_param(key)
    ]
    return urlencode(filtered_pairs, doseq=True)


def _is_tracking_param(key: str) -> bool:
    normalized_key = key.lower()
    return normalized_key in TRACKING_QUERY_PARAMS or normalized_key.startswith(
        TRACKING_QUERY_PREFIXES
    )
