"""Structured maintenance request analysis with bounded OpenAI retries."""

import logging
from html import escape
from time import perf_counter

from openai import (
    APIConnectionError,
    APITimeoutError,
    InternalServerError,
    OpenAI,
    OpenAIError,
    RateLimitError,
)
from pydantic import ValidationError
from tenacity import (
    RetryCallState,
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from app.config import Settings, get_settings
from app.exceptions import (
    InvalidRequestError,
    LLMRefusalError,
    LLMServiceError,
)
from app.prompts import PROMPT_VERSION, TRIAGE_SYSTEM_PROMPT, build_triage_user_message
from app.schemas import MaintenanceRequestAnalysis, MaintenanceRequestInput

logger = logging.getLogger(__name__)

_RETRYABLE_OPENAI_ERRORS = (
    APIConnectionError,
    APITimeoutError,
    InternalServerError,
    RateLimitError,
)


def _log_retry(retry_state: RetryCallState) -> None:
    outcome = retry_state.outcome
    exception = outcome.exception() if outcome is not None else None
    error_type = type(exception).__name__ if exception is not None else "UnknownError"
    logger.warning(
        "Retrying maintenance analysis (attempt=%d, error_type=%s, prompt_version=%s).",
        retry_state.attempt_number,
        error_type,
        PROMPT_VERSION,
    )


@retry(
    retry=retry_if_exception_type(_RETRYABLE_OPENAI_ERRORS),
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=8),
    before_sleep=_log_retry,
    reraise=True,
)
def _call_openai_parse(
    client: OpenAI,
    settings: Settings,
    user_message: str,
):
    """Call OpenAI Structured Outputs; retry bounds are set per request."""
    return client.beta.chat.completions.parse(
        model=settings.openai_model,
        messages=[
            {"role": "system", "content": TRIAGE_SYSTEM_PROMPT},
            {"role": "user", "content": user_message},
        ],
        response_format=MaintenanceRequestAnalysis,
        temperature=0,
    )


def analyze_maintenance_request(raw_text: str) -> MaintenanceRequestAnalysis:
    """Extract validated maintenance facts from untrusted request text.

    Args:
        raw_text: Untrusted maintenance request text.

    Raises:
        InvalidRequestError: If the request is empty, oversized, or invalid.
        LLMServiceError: If the OpenAI call fails after the configured retry policy.
        LLMRefusalError: If the model refuses or returns no parsed result.
    """
    try:
        validated_input = MaintenanceRequestInput(raw_text=raw_text)
    except ValidationError as exc:
        raise InvalidRequestError(
            "Maintenance request must contain 1-4000 non-whitespace characters."
        ) from exc

    settings = get_settings()
    sanitized_text = escape(validated_input.raw_text, quote=True)
    user_message = build_triage_user_message(sanitized_text)
    started_at = perf_counter()

    try:
        client = OpenAI(
            api_key=settings.openai_api_key,
            timeout=settings.request_timeout,
        )
        parse_with_settings = _call_openai_parse.retry_with(
            stop=stop_after_attempt(settings.max_retries),
            wait=wait_exponential(multiplier=1, min=1, max=8),
        )
        completion = parse_with_settings(client, settings, user_message)
    except OpenAIError as exc:
        latency_ms = (perf_counter() - started_at) * 1000
        logger.error(
            "OpenAI maintenance analysis failed after retry policy "
            "(error_type=%s, model=%s, latency_ms=%.2f, prompt_version=%s).",
            type(exc).__name__,
            settings.openai_model,
            latency_ms,
            PROMPT_VERSION,
        )
        raise LLMServiceError(
            "The maintenance analysis service failed after its retry policy."
        ) from exc

    latency_ms = (perf_counter() - started_at) * 1000
    usage = completion.usage
    tokens = (
        f"prompt_tokens={usage.prompt_tokens if usage is not None else 'unavailable'},"
        f"completion_tokens={usage.completion_tokens if usage is not None else 'unavailable'},"
        f"total_tokens={usage.total_tokens if usage is not None else 'unavailable'}"
    )

    if not completion.choices:
        logger.warning(
            "OpenAI returned no completion choices "
            "(prompt_version=%s, model=%s, latency_ms=%.2f, tokens=%s, "
            "category=unavailable, needs_clarification=unavailable).",
            PROMPT_VERSION,
            settings.openai_model,
            latency_ms,
            tokens,
        )
        raise LLMRefusalError("The model returned no maintenance analysis.")

    message = completion.choices[0].message
    if message.refusal:
        logger.warning(
            "OpenAI refused maintenance analysis "
            "(prompt_version=%s, model=%s, latency_ms=%.2f, tokens=%s, "
            "category=unavailable, needs_clarification=unavailable).",
            PROMPT_VERSION,
            settings.openai_model,
            latency_ms,
            tokens,
        )
        raise LLMRefusalError("The model refused to analyze this maintenance request.")

    if message.parsed is None:
        logger.warning(
            "OpenAI returned no parsed maintenance analysis "
            "(prompt_version=%s, model=%s, latency_ms=%.2f, tokens=%s, "
            "category=unavailable, needs_clarification=unavailable).",
            PROMPT_VERSION,
            settings.openai_model,
            latency_ms,
            tokens,
        )
        raise LLMRefusalError("The model returned no validated maintenance analysis.")

    analysis = message.parsed
    logger.info(
        "Maintenance analysis completed "
        "(prompt_version=%s, model=%s, latency_ms=%.2f, tokens=%s, "
        "category=%s, needs_clarification=%s).",
        PROMPT_VERSION,
        settings.openai_model,
        latency_ms,
        tokens,
        analysis.category,
        analysis.needs_clarification,
    )
    return analysis
