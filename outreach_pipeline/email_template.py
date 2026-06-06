from __future__ import annotations

from typing import Any


def _first_name(full_name: str | None) -> str:
    """Return the first name from a full name, or a friendly fallback."""
    if not full_name:
        return "there"
    parts = full_name.strip().split()
    return parts[0] if parts else "there"


def build_email(contact: dict[str, Any]) -> dict[str, str]:
    """Build a short personalized outreach email."""
    company = str(contact.get("company") or "your team")
    title = str(contact.get("title") or "")
    first_name = _first_name(contact.get("name"))

    subject = f"Quick question about {company}'s growth"
    body = (
        f"Hi {first_name},\n\n"
        f"I saw your work at {company} and wanted to reach out directly. "
        f"As {title.lower() if title else 'a leader'} at {company}, you’re likely balancing growth goals with limited time and resources. "
        f"We help B2B teams automate their outreach pipeline so they can scale conversations without adding manual overhead.\n\n"
        f"If useful, I’d love to share a simple approach that could fit your workflow. "
        f"Would a 15-min call this week work?\n\n"
        f"Best,"
    )

    return {"subject": subject, "body": body}
