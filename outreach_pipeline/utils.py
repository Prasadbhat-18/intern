from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Any, Callable, TypeVar

from tabulate import tabulate

T = TypeVar("T")


def retry(fn: Callable[[], T], retries: int = 3, delay: int = 2) -> T:
    """Retry a zero-argument function with exponential backoff."""
    last_error: Exception | None = None
    max_attempts = retries + 1

    for attempt in range(max_attempts):
        try:
            return fn()
        except Exception as exc:  # noqa: BLE001 - intentionally retries all API failures
            last_error = exc
            if attempt == retries:
                break
            wait_seconds = delay * (2**attempt)
            print(f"⚠ Retry {attempt + 1}/{retries} after error: {exc}. Waiting {wait_seconds}s")
            time.sleep(wait_seconds)

    if last_error is not None:
        raise last_error
    raise RuntimeError("Retry failed without capturing an error")


def deduplicate(items: list[dict[str, Any]], key: str) -> list[dict[str, Any]]:
    """Deduplicate dictionaries by the specified key while preserving order."""
    seen: set[Any] = set()
    unique_items: list[dict[str, Any]] = []

    for item in items:
        value = item.get(key)
        if value is None or value in seen:
            continue
        seen.add(value)
        unique_items.append(item)

    return unique_items


def save_json(path: str | os.PathLike[str], data: Any) -> None:
    """Save JSON data to disk, creating parent directories as needed."""
    output_path = Path(path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as file_handle:
        json.dump(data, file_handle, indent=2, ensure_ascii=False)


def load_json(path: str | os.PathLike[str]) -> Any:
    """Load JSON data from disk."""
    with Path(path).open("r", encoding="utf-8") as file_handle:
        return json.load(file_handle)


def file_exists(path: str | os.PathLike[str]) -> bool:
    """Return True when the given file exists."""
    return Path(path).exists()


def pretty_table(contacts: list[dict[str, Any]]) -> None:
    """Print a formatted contact summary table."""
    rows = [
        [
            contact.get("name") or "",
            contact.get("title") or "",
            contact.get("company") or "",
            contact.get("email") or "",
        ]
        for contact in contacts
    ]
    table = tabulate(rows, headers=["Name", "Title", "Company", "Email"], tablefmt="github")
    print(table)
