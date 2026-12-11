from pathlib import Path
from uuid import uuid4

import pytest
from app.platform.knowledge.discovery import DocumentDiscoveryService
from app.platform.knowledge.domain import (
    DocumentIngestionStatus,
    SupportedDocumentType,
)
from app.platform.knowledge.exceptions import (
    DocumentNotFoundError,
    UnsupportedDocumentTypeError,
)
from app.platform.workspace.file_access import ControlledFileAccess
from app.platform.workspace.file_watcher import FileWatcherFoundation
from app.platform.workspace.validation import PathTraversalError


@pytest.fixture
def discovery_workspace(tmp_path: Path) -> Path:
    ws = tmp_path / "research_ws"
    ws.mkdir()
    (ws / "paper.pdf").write_bytes(b"%PDF-1.4 test pdf content")
    (ws / "report.docx").write_bytes(b"PK\x03\x04 test docx content")
    (ws / "data.csv").write_text("col1,col2\nval1,val2", encoding="utf-8")

    sub = ws / "chapters"
    sub.mkdir()
    (sub / "thesis.pdf").write_bytes(b"%PDF-1.4 subfolder pdf content")
    (sub / "notes.txt").write_text("plain notes", encoding="utf-8")

    return ws


def test_is_supported_document() -> None:
    service = DocumentDiscoveryService()

    assert service.is_supported_document("paper.pdf") is True
    assert service.is_supported_document("PAPER.PDF") is True
    assert service.is_supported_document("report.docx") is True
    assert service.is_supported_document("REPORT.DOCX") is True
    assert service.is_supported_document("notes.txt") is True
    assert service.is_supported_document("README.MD") is True

    assert service.is_supported_document("data.csv") is False
    assert service.is_supported_document("script.py") is True
    assert service.is_supported_document("image.png") is False
    assert service.is_supported_document("no_extension") is False


def test_get_document_type() -> None:
    service = DocumentDiscoveryService()

    assert service.get_document_type("paper.pdf") == SupportedDocumentType.PDF
    assert service.get_document_type("report.docx") == SupportedDocumentType.DOCX
    assert service.get_document_type("notes.txt") == SupportedDocumentType.TXT
    assert service.get_document_type("readme.md") == SupportedDocumentType.MD

    with pytest.raises(UnsupportedDocumentTypeError, match="not a supported research document"):
        service.get_document_type("data.csv")


def test_inspect_document_success(discovery_workspace: Path) -> None:
    file_access = ControlledFileAccess(discovery_workspace)
    service = DocumentDiscoveryService()
    ws_id = uuid4()

    doc = service.inspect_document(
        file_access=file_access,
        relative_path="paper.pdf",
        workspace_id=ws_id,
    )

    assert doc.workspace_id == ws_id
    assert doc.filename == "paper.pdf"
    assert doc.relative_path == "paper.pdf"
    assert doc.extension == ".pdf"
    assert doc.document_type == SupportedDocumentType.PDF
    assert doc.file_size > 0
    assert doc.content_hash is not None
    assert len(doc.content_hash) == 64
    assert doc.status == DocumentIngestionStatus.DISCOVERED


def test_inspect_document_unsupported_type(discovery_workspace: Path) -> None:
    file_access = ControlledFileAccess(discovery_workspace)
    service = DocumentDiscoveryService()

    with pytest.raises(UnsupportedDocumentTypeError):
        service.inspect_document(
            file_access=file_access,
            relative_path="data.csv",
        )


def test_inspect_document_missing_file(discovery_workspace: Path) -> None:
    file_access = ControlledFileAccess(discovery_workspace)
    service = DocumentDiscoveryService()

    with pytest.raises(DocumentNotFoundError, match="Document not found"):
        service.inspect_document(
            file_access=file_access,
            relative_path="missing.pdf",
        )


def test_inspect_document_path_traversal(discovery_workspace: Path) -> None:
    file_access = ControlledFileAccess(discovery_workspace)
    service = DocumentDiscoveryService()

    with pytest.raises(PathTraversalError):
        service.inspect_document(
            file_access=file_access,
            relative_path="../outside.pdf",
        )


def test_discover_workspace_documents_recursive(discovery_workspace: Path) -> None:
    file_access = ControlledFileAccess(discovery_workspace)
    service = DocumentDiscoveryService()
    ws_id = uuid4()

    batch = service.discover_workspace_documents(
        file_access=file_access,
        workspace_id=ws_id,
    )

    assert batch.workspace_id == ws_id
    assert batch.total_count == 4
    assert len(batch.documents) == 4

    rel_paths = {doc.relative_path.replace("\\", "/") for doc in batch.documents}
    assert "paper.pdf" in rel_paths
    assert "report.docx" in rel_paths
    assert "chapters/thesis.pdf" in rel_paths
    assert "chapters/notes.txt" in rel_paths

    # Confirm unsupported files like csv were not included
    assert "data.csv" not in rel_paths


def test_discover_empty_workspace(tmp_path: Path) -> None:
    empty_dir = tmp_path / "empty_ws"
    empty_dir.mkdir()
    file_access = ControlledFileAccess(empty_dir)
    service = DocumentDiscoveryService()

    batch = service.discover_workspace_documents(file_access=file_access)
    assert batch.total_count == 0
    assert len(batch.documents) == 0


def test_file_watcher_integration_boundary(discovery_workspace: Path) -> None:
    file_access = ControlledFileAccess(discovery_workspace)
    service = DocumentDiscoveryService()
    ws_id = uuid4()

    watcher = FileWatcherFoundation(
        root_path=discovery_workspace,
        event_handler=lambda event, path: service.process_file_event(
            file_access=file_access,
            relative_path=path,
            workspace_id=ws_id,
            event_type=event,
        ),
    )

    watcher.start()

    # Process supported pdf
    pdf_doc = watcher.dispatch_event("created", "paper.pdf")
    assert pdf_doc is not None
    assert pdf_doc.filename == "paper.pdf"
    assert pdf_doc.document_type == SupportedDocumentType.PDF

    # Process supported txt
    txt_result = watcher.dispatch_event("created", "chapters/notes.txt")
    assert txt_result is not None
    assert txt_result.document_type == SupportedDocumentType.TXT

    # Process unsupported csv
    csv_result = watcher.dispatch_event("created", "data.csv")
    assert csv_result is None

    # Process deletion event
    del_result = watcher.dispatch_event("deleted", "paper.pdf")
    assert del_result is None

    watcher.stop()
    assert watcher.dispatch_event("created", "paper.pdf") is None
