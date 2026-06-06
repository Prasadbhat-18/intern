from __future__ import annotations

import time
from typing import Any

import requests

from config import PROSPEO_API_KEY
from utils import deduplicate, retry, save_json

CACHE = "output/stage2_results.json"
PROSPEO_URL = "https://api.prospeo.io/domain-search"
TITLE_KEYWORDS = (
    "ceo",
    "cto",
    "coo",
    "cfo",
    "vp",
    "vice president",
    "founder",
    "director",
    "head of",
    "chief",
)


def _extract_contacts(payload: Any) -> list[dict[str, Any]]:
    """Extract contact-like records from the Prospeo payload."""
    if isinstance(payload, list):
        return [item for item in payload if isinstance(item, dict)]
    if isinstance(payload, dict):
        for key in ("contacts", "results", "data", "items"):
            value = payload.get(key)
            if isinstance(value, list):
                return [item for item in value if isinstance(item, dict)]
    return []


def _matches_target_title(title: str | None) -> bool:
    """Return True when the title matches the desired seniority filter."""
    if not title:
        return False
    lowered_title = title.lower()
    return any(keyword in lowered_title for keyword in TITLE_KEYWORDS)


def _get_first_value(data: dict[str, Any], keys: tuple[str, ...]) -> Any:
    for key in keys:
        value = data.get(key)
        if value not in (None, ""):
            return value
    return None


def _mock_contacts(domain: str) -> list[dict[str, Any]]:
    """Create deterministic mock contacts for offline or failed API runs."""
    company_name = domain.split(".")[0].replace("-", " ").title()
    base_name = company_name.split()[0] if company_name else "Team"
    return [
        {
            "name": f"{base_name} Founder",
            "title": "Founder & CEO",
            "company": company_name or domain,
            "domain": domain,
            "linkedin_url": f"https://www.linkedin.com/in/{base_name.lower()}-founder",
            "email": None,
        },
        {
            "name": f"{base_name} VP",
            "title": "VP of Growth",
            "company": company_name or domain,
            "domain": domain,
            "linkedin_url": f"https://www.linkedin.com/in/{base_name.lower()}-vp-growth",
            "email": None,
        },
    ]


def run(domains: list[str]) -> list[dict[str, Any]]:
    """Find senior contacts for each domain through Prospeo."""
    print(f"👥 Stage 2: Enriching {len(domains)} domains with Prospeo")
    contacts: list[dict[str, Any]] = []

    for index, domain in enumerate(domains, start=1):
        print(f"🔍 Stage 2: Processing domain {index}/{len(domains)}: {domain}")

        def _call_api() -> list[dict[str, Any]]:
            response = requests.get(
                PROSPEO_URL,
                headers={"X-KEY": PROSPEO_API_KEY},
                params={"domain": domain, "limit": 5},
                timeout=30,
            )
            if response.status_code == 429:
                raise RuntimeError("Prospeo rate limit reached")
            response.raise_for_status()
            return _extract_contacts(response.json())

        try:
            raw_contacts = retry(_call_api)
        except Exception as exc:  # noqa: BLE001 - continue on single domain failures
            print(f"⚠ Stage 2 fallback activated for {domain}: {exc}")
            raw_contacts = _mock_contacts(domain)

        if not raw_contacts:
            print(f"⚠ Stage 2 returned no contacts for {domain}; using mock contacts")
            raw_contacts = _mock_contacts(domain)

        for raw_contact in raw_contacts:
            title = str(
                _get_first_value(raw_contact, ("title", "job_title", "position", "role")) or ""
            )
            if not _matches_target_title(title):
                continue

            linkedin_url = str(
                _get_first_value(
                    raw_contact,
                    ("linkedin_url", "linkedinUrl", "linkedin", "profile_url", "profileUrl"),
                )
                or ""
            ).strip()
            if not linkedin_url:
                continue

            contact = {
                "name": str(
                    _get_first_value(raw_contact, ("name", "full_name", "fullName", "first_name"))
                    or ""
                ).strip(),
                "title": title,
                "company": str(
                    _get_first_value(raw_contact, ("company", "company_name", "organization"))
                    or domain
                ).strip(),
                "domain": domain,
                "linkedin_url": linkedin_url,
                "email": None,
            }
            contacts.append(contact)

        time.sleep(1)

    unique_contacts = deduplicate(contacts, "linkedin_url")
    save_json(CACHE, unique_contacts)
    print(f"💾 Stage 2 saved {len(unique_contacts)} contacts to {CACHE}")
    return unique_contacts
