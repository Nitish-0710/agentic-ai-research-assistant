"""Tables and a bar chart from the figures a command actually printed."""

from __future__ import annotations

import re
from typing import Any

CAPTION = "Table 1: Measurements reported by the commands run for this paper."
_METRIC = re.compile(
    r"^\s*([A-Za-z][\w ()/@.\-]{1,50}?)\s*[:=]\s*([-+]?\d+(?:\.\d+)?)\s*(%)?"
    r"\s*(\([^)]*\))?\s*$",
    re.MULTILINE,
)
_NOT_METRICS = re.compile(r"exit code|seed|line|port|version|pid\b", re.IGNORECASE)


def measurements(ledger: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """``name: number`` lines of command output, exactly as printed."""
    found: dict[str, dict[str, Any]] = {}
    for entry in ledger:
        if entry["id"][0] != "C":
            continue
        for name, number, percent, note in _METRIC.findall(entry["text"]):
            if not _NOT_METRICS.search(name):
                found[name.strip()] = {
                    "name": name.strip(),
                    "value": f"{number}{percent}" + (f" {note}" if note else ""),
                    "number": float(number),
                    "percent": bool(percent),
                    "id": entry["id"],
                }
    return list(found.values())[:12]


def table(rows: list[dict[str, Any]]) -> str:
    lines = [CAPTION, "", "| Measure | Value | Source |", "|---|---|---|"]
    lines += [f"| {r['name']} | {r['value']} | [{r['id']}] |" for r in rows]
    return "\n".join(lines)


def chartable(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The values that share a scale: percentages, or else fractions of one."""
    for group in (
        [r for r in rows if r["percent"]],
        [r for r in rows if not r["percent"] and 0 <= r["number"] <= 1],
    ):
        group = [r for r in group if r["number"] >= 0]
        if len(group) >= 2:
            return group[:8]
    return []


def bar_chart(rows: list[dict[str, Any]]) -> bytes:
    """A horizontal bar chart as PNG, with every value printed beside its bar."""
    import pymupdf

    top = max(r["number"] for r in rows) or 1
    scale = 100 if rows[0]["percent"] and top <= 100 else max(top, 1)
    height = 24 + 26 * len(rows)
    with pymupdf.open() as document:
        page = document.new_page(width=360, height=height)
        for index, row in enumerate(rows):
            y = 14 + 26 * index
            page.insert_text((8, y + 12), row["name"][:24], fontsize=9)
            width = 170 * row["number"] / scale
            page.draw_rect(
                pymupdf.Rect(130, y, 130 + width, y + 17), color=None, fill=(0.2, 0.35, 0.6)
            )
            page.insert_text((136 + width, y + 12), row["value"].split()[0], fontsize=9)
        page.draw_line((130, 8), (130, height - 8), color=(0, 0, 0), width=0.7)
        return page.get_pixmap(dpi=220).tobytes("png")
