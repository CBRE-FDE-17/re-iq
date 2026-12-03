"""Environment and logging configuration for the RE-IQ application."""

import logging
import os

from dotenv import load_dotenv

load_dotenv()

OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip() or "gpt-4o-mini"


def configure_logging() -> None:
    """Configure application logging without exposing environment secrets."""
    level_name = os.getenv("LOG_LEVEL", "INFO").upper()
    level = logging.getLevelNamesMapping().get(level_name)
    if level is None:
        raise ValueError("LOG_LEVEL must be a valid Python logging level.")

    logging.basicConfig(
        level=level,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )


def get_openai_api_key() -> str:
    """Return a locally validated API key without exposing it in logs."""
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key or not api_key.strip():
        raise ValueError("OPENAI_API_KEY is missing; set it in .env or the process environment.")
    if api_key != api_key.strip() or any(character.isspace() for character in api_key):
        raise ValueError("OPENAI_API_KEY is invalid because it contains whitespace.")
    return api_key


configure_logging()
