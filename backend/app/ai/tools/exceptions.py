from fastapi import status

from app.core.exceptions import AppError


class ToolError(AppError):
    """Base exception for AI tool layer errors per TDD §28."""

    def __init__(
        self,
        code: str = "TOOL_ERROR",
        message: str = "Tool processing error",
        status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR,
        details: object | None = None,
    ) -> None:
        super().__init__(
            code=code,
            message=message,
            status_code=status_code,
            details=details,
        )


class ToolNotFoundError(ToolError):
    """Raised when a requested tool is not registered in the ToolRegistry."""

    def __init__(self, message: str, details: object | None = None) -> None:
        super().__init__(
            code="TOOL_NOT_FOUND",
            message=message,
            status_code=status.HTTP_404_NOT_FOUND,
            details=details,
        )


class ToolPermissionError(ToolError):
    """Raised when an agent attempts to execute a tool not in its allowed_tools list."""

    def __init__(self, message: str, details: object | None = None) -> None:
        super().__init__(
            code="TOOL_PERMISSION_DENIED",
            message=message,
            status_code=status.HTTP_403_FORBIDDEN,
            details=details,
        )


class ToolExecutionError(ToolError):
    """Raised when execution of a tool fails."""

    def __init__(self, message: str, details: object | None = None) -> None:
        super().__init__(
            code="TOOL_EXECUTION_ERROR",
            message=message,
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            details=details,
        )


class AcademicSearchError(ToolError):
    """Raised when academic search provider operations or external API calls fail."""

    def __init__(self, message: str, details: object | None = None) -> None:
        super().__init__(
            code="ACADEMIC_SEARCH_ERROR",
            message=message,
            status_code=status.HTTP_502_BAD_GATEWAY,
            details=details,
        )
