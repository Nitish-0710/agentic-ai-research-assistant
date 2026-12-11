"""How many invented sentences does the checker stop, and how many true ones?

Run from the backend folder:  python evaluation/run_checker_eval.py
With the checker off every sentence reaches the paper, so it stops nothing.
Edit cases.json to add your own sentences; each is labelled by a person.
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.ai.evidence.verify import verify  # noqa: E402


def evaluate(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    stopped, passed, missed, lost = Counter(), Counter(), [], []
    for case in data["cases"]:
        result = verify(case["sentence"], data["evidence"])
        # stopped means the sentence is taken out or marked for the owner to check
        caught = bool(result.faults) or not result.text
        label = "true" if case["supported"] else "invented"
        (stopped if caught else passed)[label] += 1
        if case["supported"] and caught:
            lost.append(case["sentence"])
        if not case["supported"] and not caught:
            missed.append(f"{case['kind']}: {case['sentence']}")
    return {
        "invented": stopped["invented"] + passed["invented"],
        "invented_stopped": stopped["invented"],
        "true": stopped["true"] + passed["true"],
        "true_stopped": stopped["true"],
        "missed": missed,
        "lost": lost,
    }


def main() -> None:
    r = evaluate(Path(__file__).with_name("cases.json"))
    rate = 100 * r["invented_stopped"] / r["invented"]
    false_alarm = 100 * r["true_stopped"] / r["true"]
    print(f"Invented sentences: {r['invented']}")
    print("  stopped with the checker off: 0 (0%)")
    print(f"  stopped with the checker on:  {r['invented_stopped']} ({rate:.0f}%)")
    print(f"True sentences: {r['true']}, wrongly stopped: {r['true_stopped']} ({false_alarm:.0f}%)")
    for title, items in (("Missed", r["missed"]), ("Wrongly stopped", r["lost"])):
        print(f"\n{title}:" + ("".join(f"\n  - {item}" for item in items) or " none"))


if __name__ == "__main__":
    main()
