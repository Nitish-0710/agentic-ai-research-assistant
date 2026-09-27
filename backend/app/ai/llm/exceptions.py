from fastapi import status

from app.core.exceptions import AppError


class LLMError(AppError):
    """Base exception for AI layer LLM processing errors."""

    def __init__(
        self,
        code: str = "LLM_ERROR",
        message: str = "LLM processing error",
        status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR,
        details: object | None = None,
    ) -> None:
        super().__init__(
            code=code,
            message=message,
            status_code=status_code,
            details=details,
        )


class LLMConfigurationError(LLMError):
    """Raised when LLM configuration or credentials are missing or invalid."""

    def __init__(self, message: str, details: object | None = None) -> None:
        super().__init__(
            code="LLM_CONFIGURATION_ERROR",
            message=message,
            status_code=status.HTTP_400_BAD_REQUEST,
            details=details,
        )


class LLMProviderError(LLMError):
    """Raised when an external LLM provider API call fails."""

    def __init__(self, message: str, details: object | None = None) -> None:
        super().__init__(
            code="LLM_PROVIDER_ERROR",
            message=message,
            status_code=status.HTTP_502_BAD_GATEWAY,
            details=details,
        )
