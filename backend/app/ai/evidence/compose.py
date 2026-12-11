"""The draft as shown in the chat: checked prose plus what backs it."""

from __future__ import annotations

from app.ai.evidence.verify import Verification, reference_list


def check_warnings(checked: Verification) -> list[str]:
    warnings: list[str] = []
    if checked.unknown_citations:
        warnings.append(
            f"Removed {len(checked.unknown_citations)} citation(s) that match no recorded evidence."
        )
    if checked.removed_sentences:
        warnings.append(
            f"Removed {len(checked.removed_sentences)} sentence(s) with figures not found in the evidence."
        )
    if checked.unsupported_claims:
        warnings.append(
            f"Removed {len(checked.unsupported_claims)} statement(s) about prior work "
            "that no cited abstract supports."
        )
    if checked.uncited_figures:
        warnings.append(
            "Figures without a matching citation beside them: "
            + ", ".join(sorted(set(checked.uncited_figures)))
        )
    return warnings


def compose_draft(
    body: str,
    cited: list[str],
    entries: list[dict[str, str]],
    support: list[dict[str, str]],
    warnings: list[str],
) -> str:
    text = body
    references = reference_list(cited, entries)
    if references:
        text += f"\n\n## References\n{references}"
    if support:
        passages = dict.fromkeys(f'- [{s["id"]}] "{s["passage"]}"' for s in support)
        text += "\n\n## Abstract passages behind the paper statements\n" + "\n".join(
            passages
        )
    if warnings:
        text += "\n\n> **Check before use:** " + " ".join(warnings)
    return text
