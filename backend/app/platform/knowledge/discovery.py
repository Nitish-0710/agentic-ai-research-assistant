from __future__ import annotations

import hashlib
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID, uuid4

from app.platform.knowledge.domain import (
    DiscoveredDocument,
    DocumentIngestionBatch,
    DocumentIngestionStatus,
    SupportedDocumentType,
)
from app.platform.knowledge.exceptions import (
    DocumentNotFoundError,
    UnsupportedDocumentTypeError,
)
from app.platform.workspace.file_access import ControlledFileAccess
from app.platform.workspace.validation import PathTraversalError


class DocumentDiscoveryService:
    """Platform Knowledge capability service for discovering and representing

    research documents inside an authorized workspace.

    Operates strictly via ControlledFileAccess to preserve security boundaries
    and prevent path traversal or unauthorized filesystem access.
    """

    SUPPORTED_EXTENSIONS: dict[str, SupportedDocumentType] = {
        ".pdf": SupportedDocumentType.PDF,
        ".docx": SupportedDocumentType.DOCX,
        ".txt": SupportedDocumentType.TXT,
        ".md": SupportedDocumentType.MD,
        ".py": SupportedDocumentType.CODE,
        ".ts": SupportedDocumentType.CODE,
        ".tsx": SupportedDocumentType.CODE,
        ".js": SupportedDocumentType.CODE,
        ".jsx": SupportedDocumentType.CODE,
        ".rs": SupportedDocumentType.CODE,
        ".toml": SupportedDocumentType.CODE,
        ".yaml": SupportedDocumentType.CODE,
        ".yml": SupportedDocumentType.CODE,
        ".json": SupportedDocumentType.CODE,
        ".sql": SupportedDocumentType.CODE,
        ".css": SupportedDocumentType.CODE,
        ".html": SupportedDocumentType.CODE,
        ".sh": SupportedDocumentType.CODE,
        ".ps1": SupportedDocumentType.CODE,
    }

    IGNORED_FILES: frozenset[str] = frozenset(
        {
            "package-lock.json",
            "Cargo.lock",
            "pnpm-lock.yaml",
            "yarn.lock",
            "poetry.lock",
        }
    )
    MAX_CODE_FILE_BYTES: int = 512 * 1024

    IGNORED_DIRS: frozenset[str] = frozenset(
        {
            ".git",
            ".venv",
            "venv",
            "node_modules",
            "__pycache__",
            "target",
            "dist",
            "build",
            ".local",
            ".pytest_cache",
            ".ruff_cache",
            ".mypy_cache",
            "paper-exports",  # our own drafts must not become their own evidence
        }
    )

    def is_supported_document(self, path: str | Path) -> bool:
        """Check whether a path has a supported document extension (.pdf, .docx, .txt, .md)."""
        suffix = Path(path).suffix.lower()
        return suffix in self.SUPPORTED_EXTENSIONS

    def get_document_type(self, path: str | Path) -> SupportedDocumentType:
        """Return the SupportedDocumentType for a path or raise UnsupportedDocumentTypeError."""
        suffix = Path(path).suffix.lower()
        doc_type = self.SUPPORTED_EXTENSIONS.get(suffix)
        if doc_type is None:
            raise UnsupportedDocumentTypeError(
                f"File '{path}' with extension '{suffix}' is not a supported research document. "
                f"Supported types: {list(self.SUPPORTED_EXTENSIONS.keys())}"
            )
        return doc_type

    def calculate_content_hash(
        self,
        file_access: ControlledFileAccess,
        relative_path: str | Path,
    ) -> str:
        """Calculate SHA-256 hash of a document using ControlledFileAccess."""
        content_bytes = file_access.read_bytes(relative_path)
        return hashlib.sha256(content_bytes).hexdigest()

    def inspect_document(
        self,
        file_access: ControlledFileAccess,
        relative_path: str | Path,
        workspace_id: UUID | str | None = None,
        compute_hash: bool = True,
    ) -> DiscoveredDocument:
        """Inspect and return document ingestion metadata for a single file.

        Validates existence, file type, safety, and supported format via
        ControlledFileAccess.
        """
        rel_str = str(relative_path)

        if not file_access.is_safe_path(rel_str):
            raise PathTraversalError(
                f"Path '{relative_path}' escapes authorized workspace root"
            )

        if not file_access.exists(rel_str):
            raise DocumentNotFoundError(
                f"Document not found at relative path '{relative_path}'"
            )

        if not file_access.is_file(rel_str):
            raise UnsupportedDocumentTypeError(
                f"Path '{relative_path}' is a directory, not a document file"
            )

        doc_type = self.get_document_type(rel_str)
        info = file_access.get_file_info(rel_str)

        content_hash = (
            self.calculate_content_hash(file_access, rel_str)
            if compute_hash
            else None
        )

        filename = str(info["name"])
        ext = str(info["extension"]).lower()
        file_size = int(info["size"])  # type: ignore
        modified_at = float(info["modified_at"])  # type: ignore

        return DiscoveredDocument(
            document_id=uuid4(),
            workspace_id=workspace_id,
            relative_path=str(info["relative_path"]),
            filename=filename,
            extension=ext,
            document_type=doc_type,
            file_size=file_size,
            modified_at=modified_at,
            content_hash=content_hash,
            status=DocumentIngestionStatus.DISCOVERED,
            discovered_at=datetime.now(UTC),
        )

    def discover_workspace_documents(
        self,
        file_access: ControlledFileAccess,
        workspace_id: UUID | str | None = None,
        subpath: str | Path = "",
        compute_hash: bool = True,
    ) -> DocumentIngestionBatch:
        """Recursively scan an authorized workspace (or subpath within it) to discover all

        supported research documents (.pdf, .docx).

        Uses ControlledFileAccess.list_dir to maintain sandboxed navigation.
        """
        discovered_docs: list[DiscoveredDocument] = []

        def _traverse(current_path: str) -> None:
            try:
                items = file_access.list_dir(current_path)
            except (FileNotFoundError, NotADirectoryError):
                return

            for item in items:
                item_str = str(item)
                if Path(item_str).name in self.IGNORED_DIRS:
                    continue
                if file_access.is_dir(item_str):
                    _traverse(item_str)
                elif file_access.is_file(item_str):
                    if Path(item_str).name in self.IGNORED_FILES:
                        continue
                    if self.is_supported_document(item_str):
                        doc = self.inspect_document(
                            file_access=file_access,
                            relative_path=item_str,
                            workspace_id=workspace_id,
                            compute_hash=compute_hash,
                        )
                        if (
                            doc.document_type == SupportedDocumentType.CODE
                            and doc.file_size > self.MAX_CODE_FILE_BYTES
                        ):
                            continue
                        discovered_docs.append(doc)

        _traverse(str(subpath))

        return DocumentIngestionBatch(
            workspace_id=workspace_id,
            documents=discovered_docs,
            total_count=len(discovered_docs),
            discovered_at=datetime.now(UTC),
        )

    def process_file_event(
        self,
        file_access: ControlledFileAccess,
        relative_path: str | Path,
        workspace_id: UUID | str | None = None,
        event_type: str = "created",
    ) -> DiscoveredDocument | None:
        """Callable entry point for file-watcher integration.

        Processes individual file notifications (e.g. created, modified).
        Returns DiscoveredDocument if file is a supported research document,
        or None if ignored or unsupported.
        """
        if event_type.lower() in ("deleted", "removed"):
            return None

        if not self.is_supported_document(relative_path):
            return None

        try:
            return self.inspect_document(
                file_access=file_access,
                relative_path=relative_path,
                workspace_id=workspace_id,
            )
        except (DocumentNotFoundError, PathTraversalError, UnsupportedDocumentTypeError):
            return None
