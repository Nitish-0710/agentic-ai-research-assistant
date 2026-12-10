import io
from pathlib import Path
from uuid import uuid4

import docx
import fitz
import pytest
from app.platform.knowledge.discovery import DocumentDiscoveryService
from app.platform.knowledge.domain import (
    DocumentParsingStatus,
    SupportedDocumentType,
)
from app.platform.knowledge.exceptions import (
    DocumentNotFoundError,
    DocumentParsingError,
    UnsupportedDocumentTypeError,
)
from app.platform.knowledge.parser import DocumentParser
from app.platform.workspace.file_access import ControlledFileAccess
from app.platform.workspace.validation import PathTraversalError


@pytest.fixture
def parsing_workspace(tmp_path: Path) -> Path:
    ws = tmp_path / "parsing_ws"
    ws.mkdir()

    # Create a valid multi-page PDF using PyMuPDF
    pdf_doc = fitz.open()
    page1 = pdf_doc.new_page()
    page1.insert_text((50, 50), "First page research abstract")
    page2 = pdf_doc.new_page()
    page2.insert_text((50, 50), "Second page methodology section")
    pdf_bytes = pdf_doc.tobytes()
    pdf_doc.close()
    (ws / "paper.pdf").write_bytes(pdf_bytes)

    # Create a valid DOCX using python-docx
    docx_doc = docx.Document()
    docx_doc.add_heading("Research Findings", level=1)
    docx_doc.add_paragraph("This is the main body paragraph of the DOCX document.")
    docx_bytes_io = io.BytesIO()
    docx_doc.save(docx_bytes_io)
    (ws / "report.docx").write_bytes(docx_bytes_io.getvalue())

    # Create text, markdown, unsupported, and corrupt files
    (ws / "notes.txt").write_text("plain text file", encoding="utf-8")
    (ws / "draft.md").write_text("# Draft Title\n\nMarkdown body text.", encoding="utf-8")
    (ws / "data.csv").write_text("a,b\n1,2", encoding="utf-8")
    (ws / "corrupt.pdf").write_bytes(b"NOT_A_VALID_PDF_STREAM_CONTENT")
    (ws / "corrupt.docx").write_bytes(b"NOT_A_VALID_DOCX_STREAM_CONTENT")

    return ws


def test_parse_pdf_document_success(parsing_workspace: Path) -> None:
    file_access = ControlledFileAccess(parsing_workspace)
    parser = DocumentParser()
    ws_id = uuid4()

    norm_doc = parser.parse_file(
        file_access=file_access,
        relative_path="paper.pdf",
        workspace_id=ws_id,
    )

    assert norm_doc.workspace_id == ws_id
    assert norm_doc.filename == "paper.pdf"
    assert norm_doc.relative_path == "paper.pdf"
    assert norm_doc.extension == ".pdf"
    assert norm_doc.document_type == SupportedDocumentType.PDF
    assert norm_doc.total_pages == 2
    assert len(norm_doc.pages) == 2
    assert norm_doc.pages[0].page_number == 1
    assert "First page research abstract" in norm_doc.pages[0].text
    assert norm_doc.pages[1].page_number == 2
    assert "Second page methodology section" in norm_doc.pages[1].text
    assert "First page research abstract" in norm_doc.full_text
    assert "Second page methodology section" in norm_doc.full_text
    assert norm_doc.word_count > 0
    assert norm_doc.parsing_status == DocumentParsingStatus.PARSED
    assert norm_doc.content_hash is not None


def test_parse_docx_document_success(parsing_workspace: Path) -> None:
    file_access = ControlledFileAccess(parsing_workspace)
    parser = DocumentParser()
    ws_id = uuid4()

    norm_doc = parser.parse_file(
        file_access=file_access,
        relative_path="report.docx",
        workspace_id=ws_id,
    )

    assert norm_doc.workspace_id == ws_id
    assert norm_doc.filename == "report.docx"
    assert norm_doc.extension == ".docx"
    assert norm_doc.document_type == SupportedDocumentType.DOCX
    assert "Research Findings" in norm_doc.full_text
    assert "main body paragraph" in norm_doc.full_text
    assert norm_doc.word_count > 0
    assert norm_doc.parsing_status == DocumentParsingStatus.PARSED


def test_parse_discovered_document_directly(parsing_workspace: Path) -> None:
    file_access = ControlledFileAccess(parsing_workspace)
    discovery = DocumentDiscoveryService()
    parser = DocumentParser(discovery_service=discovery)
    ws_id = uuid4()

    discovered = discovery.inspect_document(
        file_access=file_access,
        relative_path="paper.pdf",
        workspace_id=ws_id,
    )

    norm_doc = parser.parse_document(
        file_access=file_access,
        document=discovered,
    )

    assert norm_doc.document_id == discovered.document_id
    assert norm_doc.workspace_id == ws_id
    assert norm_doc.content_hash == discovered.content_hash
    assert norm_doc.file_size == discovered.file_size


def test_parse_txt_and_md_documents_success(parsing_workspace: Path) -> None:
    file_access = ControlledFileAccess(parsing_workspace)
    parser = DocumentParser()
    ws_id = uuid4()

    txt_doc = parser.parse_file(
        file_access=file_access,
        relative_path="notes.txt",
        workspace_id=ws_id,
    )
    assert txt_doc.document_type == SupportedDocumentType.TXT
    assert txt_doc.full_text == "plain text file"
    assert txt_doc.parsing_status == DocumentParsingStatus.PARSED

    md_doc = parser.parse_file(
        file_access=file_access,
        relative_path="draft.md",
        workspace_id=ws_id,
    )
    assert md_doc.document_type == SupportedDocumentType.MD
    assert "Draft Title" in md_doc.full_text
    assert md_doc.parsing_status == DocumentParsingStatus.PARSED


def test_parse_unsupported_document_type(parsing_workspace: Path) -> None:
    file_access = ControlledFileAccess(parsing_workspace)
    parser = DocumentParser()

    with pytest.raises(UnsupportedDocumentTypeError):
        parser.parse_file(
            file_access=file_access,
            relative_path="data.csv",
        )


def test_parse_missing_file(parsing_workspace: Path) -> None:
    file_access = ControlledFileAccess(parsing_workspace)
    parser = DocumentParser()

    with pytest.raises(DocumentNotFoundError):
        parser.parse_file(
            file_access=file_access,
            relative_path="missing.pdf",
        )


def test_parse_path_traversal(parsing_workspace: Path) -> None:
    file_access = ControlledFileAccess(parsing_workspace)
    parser = DocumentParser()

    with pytest.raises(PathTraversalError):
        parser.parse_file(
            file_access=file_access,
            relative_path="../outside.pdf",
        )


def test_parse_corrupt_pdf(parsing_workspace: Path) -> None:
    file_access = ControlledFileAccess(parsing_workspace)
    parser = DocumentParser()

    with pytest.raises(DocumentParsingError, match="Corrupt or unreadable PDF"):
        parser.parse_file(
            file_access=file_access,
            relative_path="corrupt.pdf",
        )


def test_parse_corrupt_docx(parsing_workspace: Path) -> None:
    file_access = ControlledFileAccess(parsing_workspace)
    parser = DocumentParser()

    with pytest.raises(DocumentParsingError, match="Corrupt or unreadable DOCX"):
        parser.parse_file(
            file_access=file_access,
            relative_path="corrupt.docx",
        )
