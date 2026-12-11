"""Exporting a checked draft to .tex, .bib and .docx."""

from __future__ import annotations

import io

import pytest
from app.ai.agents.contracts import AgentResponse, ExecutionStatus
from app.ai.export.latex import to_bibtex, to_latex
from app.ai.export.manuscript import build_manuscript, title_from_goal
from app.ai.export.service import NoDraftError, export_draft
from app.ai.export.word import to_docx
from app.platform.knowledge.discovery import DocumentDiscoveryService
from app.platform.workspace.file_access import ControlledFileAccess
from docx import Document

GOAL = "Write a paper about my project: a naive Bayes spam filter. Run classify.py."

REFERENCES = [
    {"id": "C1", "label": "output of `python classify.py` (exit code 0)"},
    {
        "id": "P3",
        "label": "P Three",
        "paper": {
            "title": "Filtering 100% of Spam & More",
            "authors": ["Ann Lee", "Bo Chen"],
            "year": 2021,
            "venue": "Proceedings of the Mail Conference",
            "doi": "10.1/a_b",
        },
    },
    {"id": "P1", "label": "P One", "paper": {"title": "Older Work", "authors": []}},
]

BODY = """## 1. Results

The model_a reached 90% accuracy [C1]. It uses word counts [P3] and priors [P1][P3].

- first point [P1]
- second point

| set | size |
|-----|------|
| test | 3 |

```
print("50% done")
```

## References
[P3] should not be copied
"""


def _manuscript():
    return build_manuscript(GOAL, BODY, REFERENCES)


def test_references_are_numbered_by_first_use_and_file_markers_removed():
    manuscript = _manuscript()
    assert [r.evidence_id for r in manuscript.references] == ["P3", "P1"]
    text = " ".join(b.text for b in manuscript.blocks)
    assert "[C1]" not in text and "[P3]" not in text
    assert "word counts [1] and priors [2][1]" in text
    assert "should not be copied" not in text
    assert manuscript.blocks[0].text == "Results"
    assert title_from_goal(GOAL) == "Naive Bayes spam filter"


def test_latex_is_escaped_and_cites_the_bib_entries():
    tex = to_latex(_manuscript())
    assert r"\documentclass[conference]{IEEEtran}" in tex
    assert r"model\_a reached 90\% accuracy." in tex
    assert "% evidence C1: output of `python classify.py` (exit code 0)" in tex
    assert r"word counts~\cite{lee2021_1} and priors~\cite{ref_2,lee2021_1}" in tex
    assert r"\begin{itemize}" in tex and r"\end{itemize}" in tex
    assert r"\begin{tabular}{|l|l|}" in tex
    assert 'print("50% done")' in tex
    assert r"\bibliography{references}" in tex

    bib = to_bibtex(_manuscript())
    assert "@inproceedings{lee2021_1," in bib
    assert r"title = {{Filtering 100\% of Spam \& More}}" in bib
    assert "author = {Ann Lee and Bo Chen}" in bib
    assert "doi = {10.1/a_b}" in bib
    assert "@misc{ref_2," in bib


def test_docx_opens_with_columns_headings_and_references():
    document = Document(io.BytesIO(to_docx(_manuscript())))
    text = "\n".join(p.text for p in document.paragraphs)
    assert "Naive Bayes spam filter" in text
    assert '[1] Ann Lee, Bo Chen, "Filtering 100% of Spam & More,"' in text
    assert "Unknown Author" not in text and "[C1]" not in text
    assert 'w:num="2"' in document.sections[-1]._sectPr.xml
    assert document.tables[0].cell(1, 0).text == "test"


def test_export_never_overwrites_and_is_not_indexed(tmp_path):
    draft = AgentResponse(
        "e",
        "writing_agent",
        ExecutionStatus.COMPLETED,
        {"written_text": BODY, "body": BODY, "references": REFERENCES},
    )
    files = ControlledFileAccess(tmp_path)

    first = export_draft(GOAL, [draft], files)
    (tmp_path / first[0]).write_text("edited by hand", encoding="utf-8")
    second = export_draft(GOAL, [draft], files)

    assert [p.rsplit("/", 1)[1] for p in first] == ["paper.tex", "references.bib", "paper.docx"]
    assert set(first).isdisjoint(second)
    assert (tmp_path / first[0]).read_text(encoding="utf-8") == "edited by hand"
    indexed = DocumentDiscoveryService().discover_workspace_documents(files).documents
    assert indexed == []


def test_export_without_a_draft_is_refused(tmp_path):
    with pytest.raises(NoDraftError):
        export_draft(GOAL, [], ControlledFileAccess(tmp_path))
