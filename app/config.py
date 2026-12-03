"""Validated application settings and idempotent logging configuration."""

from dataclasses import dataclass
import logging
from logging.handlers import RotatingFileHandler
import math
import os
from pathlib import Path

from dotenv import load_dotenv

from app.exceptions import ConfigurationError

_PROJECT_ROOT = Path(__file__).resolve().parents[1]
_LOG_FORMAT = "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
_PLACEHOLDER_PREFIXES = (
    "your",
    "placeholder",
    "replace",
    "insert",
    "changeme",
    "change-me",
)


@dataclass(frozen=True)
class Settings:
    """Immutable runtime settings loaded from environment variables."""

    openai_api_key: str
    openai_model: str = "gpt-4o-mini"
    max_retries: int = 3
    request_timeout: float = 30.0
    log_level: str = "INFO"


def _read_api_key() -> str:
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key:
        raise ConfigurationError(
            "OPENAI_API_KEY is required. Set it in .env or the process environment."
        )
    if api_key.casefold().startswith(_PLACEHOLDER_PREFIXES):
        raise ConfigurationError(
            "OPENAI_API_KEY still contains a placeholder; replace it with a valid key."
        )
    if any(character.isspace() for character in api_key):
        raise ConfigurationError(
            "OPENAI_API_KEY is malformed because it contains whitespace."
        )
    return api_key


def _read_max_retries() -> int:
    raw_value = os.getenv("OPENAI_MAX_RETRIES", "3").strip()
    try:
        max_retries = int(raw_value)
    except ValueError as exc:
        raise ConfigurationError("OPENAI_MAX_RETRIES must be a non-negative integer.") from exc
    if max_retries < 0:
        raise ConfigurationError("OPENAI_MAX_RETRIES must be a non-negative integer.")
    return max_retries


def _read_request_timeout() -> float:
    raw_value = os.getenv("OPENAI_TIMEOUT_SECONDS", "30.0").strip()
    try:
        request_timeout = float(raw_value)
    except ValueError as exc:
        raise ConfigurationError(
            "OPENAI_TIMEOUT_SECONDS must be a positive finite number."
        ) from exc
    if not math.isfinite(request_timeout) or request_timeout <= 0:
        raise ConfigurationError(
            "OPENAI_TIMEOUT_SECONDS must be a positive finite number."
        )
    return request_timeout


def _validate_log_level(log_level: str) -> str:
    normalized = log_level.strip().upper() or "INFO"
    if logging.getLevelNamesMapping().get(normalized) is None:
        raise ConfigurationError(
            "LOG_LEVEL must be one of DEBUG, INFO, WARNING, ERROR, or CRITICAL."
        )
    return normalized


def get_settings() -> Settings:
    """Load, validate, and return immutable settings from the environment."""
    load_dotenv()

    raw_model = os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip()
    settings = Settings(
        openai_api_key=_read_api_key(),
        openai_model=raw_model or "gpt-4o-mini",
        max_retries=_read_max_retries(),
        request_timeout=_read_request_timeout(),
        log_level=_validate_log_level(os.getenv("LOG_LEVEL", "INFO")),
    )
    setup_logging(settings.log_level)
    return settings


def setup_logging(log_level: str | None = None) -> None:
    """Configure console and rotating file logging without duplicate handlers."""
    configured_level = _validate_log_level(
        log_level if log_level is not None else os.getenv("LOG_LEVEL", "INFO")
    )
    numeric_level = logging.getLevelNamesMapping()[configured_level]
    root_logger = logging.getLogger()
    root_logger.setLevel(numeric_level)
    formatter = logging.Formatter(_LOG_FORMAT)

    managed_handlers = {
        getattr(handler, "_reiq_handler_name", None): handler
        for handler in root_logger.handlers
        if getattr(handler, "_reiq_handler_name", None) is not None
    }

    console_handler = managed_handlers.get("console")
    if console_handler is None:
        console_handler = logging.StreamHandler()
        setattr(console_handler, "_reiq_handler_name", "console")
        root_logger.addHandler(console_handler)

    log_path = _PROJECT_ROOT / "logs" / "reiq.log"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    file_handler = managed_handlers.get("file")
    if file_handler is None:
        file_handler = RotatingFileHandler(
            log_path,
            maxBytes=2 * 1024 * 1024,
            backupCount=3,
            encoding="utf-8",
        )
        setattr(file_handler, "_reiq_handler_name", "file")
        root_logger.addHandler(file_handler)

    for handler in (console_handler, file_handler):
        handler.setLevel(numeric_level)
        handler.setFormatter(formatter)
