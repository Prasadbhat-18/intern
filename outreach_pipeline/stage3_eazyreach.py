from __future__ import annotations
from typing import Any

from utils import save_json

CACHE = "output/stage3_results.json"


def run(contacts: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Temporary mock email resolution until the API key is available."""
    print("\n📧 Stage 3 — Mocked email resolution (no API key yet)...")
    enriched_contacts: list[dict[str, Any]] = []

    for contact in contacts:
        updated_contact = dict(contact)
        name = str(updated_contact.get("name", "")).lower().replace(" ", ".")
        domain = str(updated_contact.get("domain", "")).strip()
        if name and domain:
            updated_contact["email"] = f"{name}@{domain}"
            print(f"  → Mock email: {updated_contact['email']}")
        else:
            updated_contact["email"] = None
            print("  → Mock email: unavailable")
        enriched_contacts.append(updated_contact)

    save_json(CACHE, enriched_contacts)
    return enriched_contacts
