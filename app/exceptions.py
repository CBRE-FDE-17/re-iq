"""Application-level exception hierarchy for RE-IQ."""


class REIQError(Exception):
    """Base class for expected RE-IQ application errors."""


class ConfigurationError(REIQError):
    """Raised when required environment configuration is missing or malformed."""


class InvalidRequestError(REIQError):
    """Raised when maintenance request text is empty, oversized, or invalid."""


class LLMServiceError(REIQError):
    """Raised when an OpenAI request fails after the configured retry policy."""


class LLMRefusalError(REIQError):
    """Raised when the model refuses or returns no usable structured output."""
