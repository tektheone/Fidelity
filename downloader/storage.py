import hashlib
from pathlib import Path
from urllib.parse import urlsplit


def storage_path_for_url(
    url: str,
    output_dir: Path,
    hash_length: int = 32,
) -> Path:
    if hash_length < 8:
        raise ValueError("hash_length must be at least 8")

    hostname = urlsplit(url).hostname
    if not hostname:
        raise ValueError(f"URL has no hostname: {url}")

    url_hash = hashlib.sha256(url.encode("utf-8")).hexdigest()[:hash_length]
    return output_dir / hostname.lower() / f"{url_hash}.html"
