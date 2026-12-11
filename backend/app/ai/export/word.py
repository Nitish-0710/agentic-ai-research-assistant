"""An editable two-column .docx in IEEE conference style."""

from __future__ import annotations

import io
import re

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

from app.ai.agents.citation import format_source_reference
from app.ai.export.manuscript import Manuscript

_INLINE = re.compile(r"(\*\*.+?\*\*|(?<![\w*])\*(?!\s).+?\*(?!\w)|`[^`]+`)")
# control characters are not allowed in the XML inside a .docx
_ILLEGAL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")
_FONT = "Times New Roman"


def _runs(paragraph, text: str) -> None:
    for part in _INLINE.split(_ILLEGAL.sub("", text)):
        if not part:
            continue
        if part.startswith("**"):
            paragraph.add_run(part[2:-2]).bold = True
        elif part.startswith("`"):
            paragraph.add_run(part[1:-1]).font.name = "Courier New"
        elif part.startswith("*") and part.endswith("*") and len(part) > 2:
            paragraph.add_run(part[1:-1]).italic = True
        else:
            paragraph.add_run(part)


def _style(document, name: str, size: int, **settings) -> None:
    style = document.styles[name]
    style.font.name = _FONT
    # themed fonts override font.name unless removed
    fonts = style.element.get_or_add_rPr().get_or_add_rFonts()
    for attribute in ("w:asciiTheme", "w:hAnsiTheme", "w:cstheme", "w:eastAsiaTheme"):
        fonts.attrib.pop(qn(attribute), None)
    style.font.size = Pt(size)
    style.font.color.rgb = RGBColor(0, 0, 0)
    for key, value in settings.items():
        setattr(style.font, key, value)


def _columns(section, count: int) -> None:
    properties = section._sectPr
    cols = properties.find(qn("w:cols"))
    if cols is None:
        cols = properties.makeelement(qn("w:cols"), {})
        properties.append(cols)
    cols.set(qn("w:num"), str(count))
    cols.set(qn("w:space"), "360")


def to_docx(manuscript: Manuscript) -> bytes:
    document = Document()
    _style(document, "Normal", 10)
    _style(document, "Title", 22)
    _style(document, "Heading 1", 11, bold=True)
    _style(document, "Heading 2", 10, bold=True)
    _style(document, "Heading 3", 10, italic=True)

    # the built-in Title style draws a coloured rule under the text
    properties = document.styles["Title"].element.get_or_add_pPr()
    border = properties.find(qn("w:pBdr"))
    if border is not None:
        properties.remove(border)

    page = document.sections[0]
    page.page_width, page.page_height = Inches(8.5), Inches(11)
    page.left_margin = page.right_margin = Inches(0.65)
    page.top_margin, page.bottom_margin = Inches(0.75), Inches(1)

    title = document.add_heading(manuscript.title, level=0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for line in ("Author Name", "Affiliation"):
        document.add_paragraph(line).alignment = WD_ALIGN_PARAGRAPH.CENTER

    body = document.add_section(WD_SECTION.CONTINUOUS)
    _columns(body, 2)

    for block in manuscript.blocks:
        if block.kind == "heading":
            document.add_heading(_ILLEGAL.sub("", block.text), level=min(block.level, 3))
        elif block.kind == "paragraph":
            paragraph = document.add_paragraph()
            paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            _runs(paragraph, block.text)
        elif block.kind in ("bullet", "numbered"):
            style = "List Bullet" if block.kind == "bullet" else "List Number"
            _runs(document.add_paragraph(style=style), block.text)
        elif block.kind == "code":
            run = document.add_paragraph().add_run(_ILLEGAL.sub("", block.text))
            run.font.name, run.font.size = "Courier New", Pt(8)
        elif block.kind == "figure":
            image = io.BytesIO(manuscript.images[block.rows[0][0]])
            document.add_picture(image, width=Inches(3.3))
            document.add_paragraph(f"Fig. 1. {block.text}")
        elif block.kind == "table":
            width = max(len(row) for row in block.rows)
            table = document.add_table(rows=len(block.rows), cols=width)
            table.style = "Table Grid"
            for r, row in enumerate(block.rows):
                for c, cell in enumerate(row):
                    _runs(table.cell(r, c).paragraphs[0], cell)

    if manuscript.references:
        document.add_heading("References", level=1)
        for ref in manuscript.references:
            entry = format_source_reference(ref.paper, "IEEE", ref.number)["reference"]
            # a missing author is left out of the manuscript, not written as one
            entry = entry.replace("[Unknown Author], ", "").replace(" n.d..", "")
            paragraph = document.add_paragraph(_ILLEGAL.sub("", entry))
            paragraph.paragraph_format.left_indent = Inches(0.25)
            paragraph.paragraph_format.first_line_indent = Inches(-0.25)
            for run in paragraph.runs:
                run.font.size = Pt(8)

    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()
