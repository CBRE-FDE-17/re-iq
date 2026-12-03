from logging.handlers import RotatingFileHandler
from pathlib import Path

import pytest

import app.config as config
from app.exceptions import ConfigurationError


def set_valid_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(config, "load_dotenv", lambda: None)
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test-valid")


def test_get_settings_loads_defaults_and_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    set_valid_environment(monkeypatch)
    monkeypatch.delenv("OPENAI_MODEL", raising=False)
    monkeypatch.delenv("OPENAI_MAX_RETRIES", raising=False)
    monkeypatch.delenv("OPENAI_TIMEOUT_SECONDS", raising=False)
    monkeypatch.delenv("LOG_LEVEL", raising=False)

    settings = config.get_settings()

    assert settings.openai_api_key == "sk-test-valid"
    assert settings.openai_model == "gpt-4o-mini"
    assert settings.max_retries == 3
    assert settings.request_timeout == 30.0
    assert settings.log_level == "INFO"
    assert config.Settings.__dataclass_params__.frozen


def test_get_settings_reads_configured_values(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    set_valid_environment(monkeypatch)
    monkeypatch.setenv("OPENAI_MODEL", "gpt-test-model")
    monkeypatch.setenv("OPENAI_MAX_RETRIES", "5")
    monkeypatch.setenv("OPENAI_TIMEOUT_SECONDS", "12.5")
    monkeypatch.setenv("LOG_LEVEL", "debug")

    settings = config.get_settings()

    assert settings.openai_model == "gpt-test-model"
    assert settings.max_retries == 5
    assert settings.request_timeout == 12.5
    assert settings.log_level == "DEBUG"


@pytest.mark.parametrize(
    "api_key",
    ["", "your-openai-api-key", "placeholder-key", "sk-invalid key"],
)
def test_get_settings_rejects_missing_or_placeholder_api_key(
    monkeypatch: pytest.MonkeyPatch,
    api_key: str,
) -> None:
    set_valid_environment(monkeypatch)
    monkeypatch.setenv("OPENAI_API_KEY", api_key)

    with pytest.raises(ConfigurationError):
        config.get_settings()


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("OPENAI_MAX_RETRIES", "many"),
        ("OPENAI_MAX_RETRIES", "-1"),
        ("OPENAI_TIMEOUT_SECONDS", "not-a-number"),
        ("OPENAI_TIMEOUT_SECONDS", "nan"),
        ("OPENAI_TIMEOUT_SECONDS", "0"),
        ("LOG_LEVEL", "TRACELESS"),
    ],
)
def test_get_settings_rejects_malformed_values(
    monkeypatch: pytest.MonkeyPatch,
    name: str,
    value: str,
) -> None:
    set_valid_environment(monkeypatch)
    monkeypatch.setenv(name, value)

    with pytest.raises(ConfigurationError):
        config.get_settings()


def test_setup_logging_is_idempotent_and_rotates_files() -> None:
    config.setup_logging("INFO")
    first_handlers = [
        handler
        for handler in config.logging.getLogger().handlers
        if getattr(handler, "_reiq_handler_name", None) in {"console", "file"}
    ]

    config.setup_logging("DEBUG")
    second_handlers = [
        handler
        for handler in config.logging.getLogger().handlers
        if getattr(handler, "_reiq_handler_name", None) in {"console", "file"}
    ]

    assert len(first_handlers) == 2
    assert len(second_handlers) == 2
    assert {id(handler) for handler in first_handlers} == {
        id(handler) for handler in second_handlers
    }
    file_handler = next(
        handler for handler in second_handlers if isinstance(handler, RotatingFileHandler)
    )
    assert Path(file_handler.baseFilename).name == "reiq.log"
    assert file_handler.maxBytes == 2 * 1024 * 1024
    assert file_handler.backupCount == 3
    assert file_handler.formatter is not None
    assert file_handler.formatter._fmt == (
        "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
    )
