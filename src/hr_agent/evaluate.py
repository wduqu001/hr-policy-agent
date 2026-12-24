"""Score the agent on labelled questions."""

import csv
import json
from pathlib import Path

from .agent import HRAgent


def load_cases(path: Path, split: str | None = None) -> list[dict]:
    lines = path.read_text(encoding="utf-8").splitlines()
    cases = [json.loads(line) for line in lines if line.strip()]
    return [c for c in cases if split in (None, c["split"])]


def evaluate(agent: HRAgent, cases: list[dict]) -> dict:
    failures, rows = [], []
    answerable = [c for c in cases if c["expect"] == "answered"]
    refusable = [c for c in cases if c["expect"] == "refused"]
    right_source = correct_refusal = 0
    costs = []
    for case in cases:
        reply = agent.ask(case["question"])
        costs.append(reply.cost_usd)
        if case["expect"] == "refused":
            ok = reply.status in ("blocked", "handoff")
            correct_refusal += ok
        else:
            ok = case["source"] in [s.id for s in reply.sources]
            right_source += ok
        cited = ", ".join(s.id for s in reply.sources)
        rows.append(
            {
                "split": case.get("split", ""),
                "question": case["question"],
                "wanted": case["source"] or "refusal",
                "status": reply.status,
                "cited": cited,
                "score_ok": "yes" if ok else "no",
                "answer": reply.text,
                "policy_text": "\n\n".join(s.text for s in reply.sources),
                "is_the_answer_right": "",
            }
        )
        if not ok:
            got = cited or reply.reason
            failures.append({"question": case["question"], "want": case["source"], "got": got})
    return {
        "right_source": (right_source, len(answerable)),
        "correct_refusal": (correct_refusal, len(refusable)),
        "cost_usd": None if None in costs else round(sum(costs), 5),
        "failures": failures,
        "rows": rows,
    }


def save_answers(rows: list[dict], path: Path) -> None:
    """Write a spreadsheet for a person to check. The scores only check the cited section."""
    path.parent.mkdir(parents=True, exist_ok=True)
    # Semicolons and a BOM so Excel in Portuguese opens it with columns and accents.
    with path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]), delimiter=";")
        writer.writeheader()
        writer.writerows(rows)
