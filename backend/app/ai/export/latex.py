"""IEEEtran .tex and BibTeX .bib from a manuscript."""

from __future__ import annotations

import re
from typing import Any

from app.ai.export.manuscript import Block, Manuscript, Reference

_SPECIAL = {
    "\\": r"\textbackslash{}",
    "&": r"\&",
    "%": r"\%",
    "$": r"\$",
    "#": r"\#",
    "_": r"\_",
    "{": r"\{",
    "}": r"\}",
    "~": r"\textasciitilde{}",
    "^": r"\textasciicircum{}",
    "<": r"\textless{}",
    ">": r"\textgreater{}",
    # symbols pdflatex cannot take directly
    "≤": r"$\leq$",
    "≥": r"$\geq$",
    "→": r"$\rightarrow$",
    "×": r"$\times$",
    "±": r"$\pm$",
    "≈": r"$\approx$",
    "μ": r"$\mu$",
    "α": r"$\alpha$",
    "β": r"$\beta$",
}
_INLINE = re.compile(r"\*\*(.+?)\*\*|(?<![\w*])\*(?!\s)(.+?)\*(?!\w)|`([^`]+)`|((?:\[\d+\])+)")


def escape(text: str) -> str:
    return "".join(_SPECIAL.get(char, char) for char in text)


def _inline(text: str, keys: dict[int, str]) -> str:
    parts: list[str] = []
    position = 0
    for match in _INLINE.finditer(text):
        parts.append(escape(text[position : match.start()]))
        bold, italic, code, cites = match.groups()
        if bold:
            parts.append(rf"\textbf{{{_inline(bold, keys)}}}")
        elif italic:
            parts.append(rf"\textit{{{_inline(italic, keys)}}}")
        elif code:
            parts.append(rf"\texttt{{{escape(code)}}}")
        else:
            numbers = [int(n) for n in re.findall(r"\d+", cites)]
            parts.append(rf"\cite{{{','.join(keys[n] for n in numbers if n in keys)}}}")
        position = match.end()
    parts.append(escape(text[position:]))
    return "".join(parts).replace(r" \cite", r"~\cite")


def _authors(paper: dict[str, Any]) -> list[str]:
    authors = paper.get("authors") or []
    return [authors] if isinstance(authors, str) else [str(a) for a in authors]


def citation_key(ref: Reference) -> str:
    authors = _authors(ref.paper)
    surname = authors[0].split()[-1] if authors else "ref"
    stem = re.sub(r"[^a-z]", "", surname.lower()) or "ref"
    return f"{stem}{ref.paper.get('year') or ''}_{ref.number}"


def to_bibtex(manuscript: Manuscript) -> str:
    entries = []
    for ref in manuscript.references:
        paper = ref.paper
        venue = str(paper.get("venue") or "")
        if re.search(r"conference|proceedings|symposium|workshop", venue, re.IGNORECASE):
            kind, venue_field = "inproceedings", "booktitle"
        elif venue:
            kind, venue_field = "article", "journal"
        else:
            kind, venue_field = "misc", ""

        fields = {"title": f"{{{escape(str(paper.get('title') or ref.label))}}}"}
        if _authors(paper):
            fields["author"] = " and ".join(escape(a) for a in _authors(paper))
        if venue_field:
            fields[venue_field] = escape(venue)
        for name in ("year", "doi", "url"):
            if paper.get(name):
                # BibTeX reads these two verbatim
                fields[name] = str(paper[name]).replace("{", "").replace("}", "")

        body = ",\n".join(f"  {name} = {{{value}}}" for name, value in fields.items())
        entries.append(f"@{kind}{{{citation_key(ref)},\n{body}\n}}")
    return "\n\n".join(entries) + ("\n" if entries else "")


def to_latex(manuscript: Manuscript, bib_name: str = "references") -> str:
    keys = {ref.number: citation_key(ref) for ref in manuscript.references}
    out = [
        r"\documentclass[conference]{IEEEtran}",
        r"\usepackage[T1]{fontenc}",
        r"\usepackage{cite}",
        r"\usepackage{url}",
        r"\usepackage{graphicx}",
        "",
        r"\begin{document}",
        "",
        rf"\title{{{escape(manuscript.title)}}}",
        r"\author{\IEEEauthorblockN{Author Name}",
        r"\IEEEauthorblockA{Affiliation}}",
        r"\maketitle",
    ]

    open_list = ""

    def close_list() -> None:
        nonlocal open_list
        if open_list:
            out.append(rf"\end{{{open_list}}}")
            open_list = ""

    sections = ("section", "subsection", "subsubsection")
    for block in manuscript.blocks:
        environment = {"bullet": "itemize", "numbered": "enumerate"}.get(block.kind, "")
        if environment != open_list:
            close_list()
            if environment:
                out.append(rf"\begin{{{environment}}}")
                open_list = environment

        if block.kind in ("heading", "paragraph"):
            out.append("")
        out.extend(f"% evidence {item}".replace("\n", " ") for item in block.provenance)
        if block.kind == "heading":
            command = sections[min(block.level, 3) - 1]
            out.append(rf"\{command}{{{_inline(block.text, keys)}}}")
        elif block.kind == "paragraph":
            out.append(_inline(block.text, keys))
        elif environment:
            out.append(rf"\item {_inline(block.text, keys)}")
        elif block.kind == "code":
            code = block.text.replace(r"\end{verbatim}", "")
            out += [r"\begin{verbatim}", code, r"\end{verbatim}"]
        elif block.kind == "table":
            out += _table(block, keys)
        elif block.kind == "figure":
            out += [
                "",
                r"\begin{figure}[htbp]",
                r"\centering",
                rf"\includegraphics[width=\linewidth]{{{block.rows[0][0]}}}",
                rf"\caption{{{escape(block.text)}}}",
                r"\end{figure}",
            ]
    close_list()

    if manuscript.references:
        out += ["", r"\bibliographystyle{IEEEtran}", rf"\bibliography{{{bib_name}}}"]
    out += ["", r"\end{document}", ""]
    return "\n".join(out)


def _table(block: Block, keys: dict[int, str]) -> list[str]:
    width = max(len(row) for row in block.rows)
    rows = [
        " & ".join(_inline(c, keys) for c in row + [""] * (width - len(row))) + r" \\"
        for row in block.rows
    ]
    return [
        "",
        r"\begin{center}",
        rf"\begin{{tabular}}{{|{'l|' * width}}}",
        r"\hline",
        *[f"{row} \\hline" for row in rows],
        r"\end{tabular}",
        r"\end{center}",
    ]
