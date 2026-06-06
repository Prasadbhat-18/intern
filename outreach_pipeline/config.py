from __future__ import annotations

import os
from pathlib import Path

from dotenv import find_dotenv, load_dotenv

REQUIRED_KEYS = (
    "OCEAN_API_KEY",
    "PROSPEO_API_KEY",
    "EAZYREACH_API_KEY",
    "BREVO_API_KEY",
    "FROM_EMAIL",
    "FROM_NAME",
)


def _load_environment() -> dict[str, str]:
    """Load .env values and validate the required configuration."""
    env_path = Path(__file__).with_name(".env")
    if env_path.exists():
        load_dotenv(env_path)
    else:
        load_dotenv(find_dotenv())

    missing_keys = [key for key in REQUIRED_KEYS if not os.getenv(key)]
    if missing_keys:
        raise EnvironmentError(
            "Missing required environment variables: " + ", ".join(missing_keys)
        )

    return {key: os.getenv(key, "") for key in REQUIRED_KEYS}


SETTINGS = _load_environment()
OCEAN_API_KEY = SETTINGS["OCEAN_API_KEY"]
PROSPEO_API_KEY = SETTINGS["PROSPEO_API_KEY"]
EAZYREACH_API_KEY = SETTINGS["EAZYREACH_API_KEY"]
BREVO_API_KEY = SETTINGS["BREVO_API_KEY"]
FROM_EMAIL = SETTINGS["FROM_EMAIL"]
FROM_NAME = SETTINGS["FROM_NAME"]
