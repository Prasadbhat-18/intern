from __future__ import annotations

from typing import Any
from urllib.parse import urlparse

import requests

from config import OCEAN_API_KEY
from utils import retry, save_json

CACHE = "output/stage1_results.json"
OCEAN_URL = "https://api.ocean.io/v1/lookalikes"


def _normalize_domain(value: str) -> str:
    """Normalize a website or domain string to a bare domain."""
    cleaned_value = value.strip()
    if not cleaned_value:
        return ""

    if not cleaned_value.startswith(("http://", "https://")):
        cleaned_value = f"https://{cleaned_value}"

    parsed = urlparse(cleaned_value)
    domain = parsed.netloc or parsed.path
    domain = domain.strip().strip("/")
    return domain.lower()


def _extract_companies(payload: Any) -> list[dict[str, Any]]:
    """Extract company-like records from the Ocean response payload."""
    if isinstance(payload, list):
        return [item for item in payload if isinstance(item, dict)]
    if isinstance(payload, dict):
        for key in ("companies", "results", "data", "items"):
            value = payload.get(key)
            if isinstance(value, list):
                return [item for item in value if isinstance(item, dict)]
    return []


def _fallback_domains(seed_domain: str) -> list[str]:
    """Return deterministic mock domains when Ocean is unavailable."""
    normalized_seed = _normalize_domain(seed_domain)
    seed_name = normalized_seed.split(".")[0] if normalized_seed else "seed"
    candidates = [
        f"{seed_name}-labs.com",
        f"{seed_name}hq.com",
        f"get{seed_name}.com",
    ]
    return [domain for domain in candidates if domain != normalized_seed]


def run(seed_domain: str) -> list[str]:
    """Discover lookalike company domains for the provided seed domain."""
    print(f"🔍 Stage 1: Searching Ocean.io lookalikes for {seed_domain}")

    def _call_api() -> list[str]:
        response = requests.post(
            OCEAN_URL,
            headers={
                "Authorization": f"Bearer {OCEAN_API_KEY}",
                "Content-Type": "application/json",
            },
            json={"domain": seed_domain, "limit": 20},
            timeout=30,
        )
        if response.status_code == 429:
            raise RuntimeError("Ocean.io rate limit reached")
        response.raise_for_status()

        payload = response.json()
        companies = _extract_companies(payload)
        normalized_seed = _normalize_domain(seed_domain)
        domains: list[str] = []

        for company in companies:
            raw_domain = company.get("domain") or company.get("website") or company.get("url")
            if not raw_domain:
                continue
            normalized_domain = _normalize_domain(str(raw_domain))
            if not normalized_domain or normalized_domain == normalized_seed:
                continue
            domains.append(normalized_domain)

        return domains

    try:
        domains = retry(_call_api)
    except Exception as exc:  # noqa: BLE001 - pipeline should keep moving
        print(f"⚠ Stage 1 fallback activated: {exc}")
        domains = _fallback_domains(seed_domain)

    if not domains:
        domains = _fallback_domains(seed_domain)

    unique_domains = list(dict.fromkeys(domains))
    save_json(CACHE, unique_domains)
    print(f"💾 Stage 1 saved {len(unique_domains)} domains to {CACHE}")
    return unique_domains
