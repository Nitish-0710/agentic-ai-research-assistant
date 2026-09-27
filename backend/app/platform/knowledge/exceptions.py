from fastapi import status

from app.core.exceptions import AppError


class KnowledgeError(AppError):
    """Base exception for Platform Knowledge layer errors."""

    def __init__(
        self,
        code: str = "KNOWLEDGE_ERROR",
        message: str = "Knowledge processing error",
        status_code: int = status.HTTP_400_BAD_REQUEST,
        details: object | None = None,
    ) -> None:
        super().__init__(
            code=code,
            message=message,
            status_code=status_code,
            details=details,
        )


class UnsupportedDocumentTypeError(KnowledgeError):
    """Raised when an unsupported file format is encountered or requested."""

    def __init__(self, message: str, details: object | None = None) -> None:
        super().__init__(
            code="UNSUPPORTED_DOCUMENT_TYPE",
            message=message,
            status_code=status.HTTP_400_BAD_REQUEST,
            details=details,
        )


class DocumentIngestionError(KnowledgeError):
    """Raised when document ingestion or discovery fails."""

    def __init__(self, message: str, details: object | None = None) -> None:
        super().__init__(
            code="DOCUMENT_INGESTION_ERROR",
            message=message,
            status_code=status.HTTP_400_BAD_REQUEST,
            details=details,
        )


class DocumentParsingError(KnowledgeError):
    """Raised when document parsing or extraction fails."""

    def __init__(self, message: str, details: object | None = None) -> None:
        super().__init__(
            code="DOCUMENT_PARSING_ERROR",
            message=message,
            status_code=status.HTTP_400_BAD_REQUEST,
            details=details,
        )


class ChunkingError(KnowledgeError):
    """Raised when document text chunking fails."""

    def __init__(self, message: str, details: object | None = None) -> None:
        super().__init__(
            code="CHUNKING_ERROR",
            message=message,
            status_code=status.HTTP_400_BAD_REQUEST,
            details=details,
        )


class EmbeddingError(KnowledgeError):
    """Raised when text vector embedding generation fails."""

    def __init__(self, message: str, details: object | None = None) -> None:
        super().__init__(
            code="EMBEDDING_ERROR",
            message=message,
            status_code=status.HTTP_400_BAD_REQUEST,
            details=details,
        )


class VectorStoreError(KnowledgeError):
    """Raised when a vector store operation (indexing, retrieval, deletion) fails."""

    def __init__(self, message: str, details: object | None = None) -> None:
        super().__init__(
            code="VECTOR_STORE_ERROR",
            message=message,
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            details=details,
        )


class DocumentNotFoundError(KnowledgeError):
    """Raised when a requested document does not exist within the workspace."""

    def __init__(self, message: str, details: object | None = None) -> None:
        super().__init__(
            code="DOCUMENT_NOT_FOUND",
            message=message,
            status_code=status.HTTP_404_NOT_FOUND,
            details=details,
        )
