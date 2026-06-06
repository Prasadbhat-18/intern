from __future__ import annotations

from typing import Any

import requests

from config import BREVO_API_KEY, FROM_EMAIL, FROM_NAME
from email_template import build_email
from utils import pretty_table, retry

BREVO_URL = "https://api.brevo.com/v3/smtp/email"


def run(contacts: list[dict[str, Any]]) -> None:
    """Send finalized emails through Brevo after a safety checkpoint."""
    sendable_contacts = [contact for contact in contacts if contact.get("email")]

    if not sendable_contacts:
        print("⚠ Stage 4 found no contacts with email addresses. Nothing to send.")
        return

    print(f"📤 Stage 4: Preparing to send {len(sendable_contacts)} emails")
    pretty_table(sendable_contacts)
    print(f"👥 Total emails to be sent: {len(sendable_contacts)}")

    preview_email = build_email(sendable_contacts[0])
    print("📧 First email preview:")
    print(f"Subject: {preview_email['subject']}")
    print(f"Body:\n{preview_email['body']}")

    confirmation = input(f"📤 Send emails to {len(sendable_contacts)} contacts? (yes/no): ")
    if confirmation.strip() != "yes":
        print("⚠ Send cancelled by user.")
        return

    sent_count = 0
    failed_count = 0

    for contact in sendable_contacts:
        try:
            email_data = build_email(contact)
            def _send_email() -> requests.Response:
                response = requests.post(
                    BREVO_URL,
                    headers={
                        "api-key": BREVO_API_KEY,
                        "Content-Type": "application/json",
                    },
                    json={
                        "sender": {"name": FROM_NAME, "email": FROM_EMAIL},
                        "to": [{"email": contact["email"], "name": contact.get("name") or ""}],
                        "subject": email_data["subject"],
                        "textContent": email_data["body"],
                    },
                    timeout=30,
                )
                if response.status_code == 429:
                    raise RuntimeError("Brevo rate limit reached")
                response.raise_for_status()
                return response

            retry(_send_email)
            sent_count += 1
            print(f"✓ Sent to {contact.get('name') or contact.get('email')}")
        except Exception as exc:  # noqa: BLE001 - never stop on a single contact failure
            failed_count += 1
            print(f"✗ Failed for {contact.get('name') or contact.get('email')}: {exc}")

    print(f"📤 Stage 4 complete: sent {sent_count}, failed {failed_count}")
