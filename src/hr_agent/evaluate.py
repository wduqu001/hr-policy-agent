"""Score the agent on labelled questions."""

import json
from pathlib import Path

from .agent import HRAgent


def load_cases(path: Path, split: str | None = None) -> list[dict]:
    lines = path.read_text(encoding="utf-8").splitlines()
    cases = [json.loads(line) for line in lines if line.strip()]
    return [c for c in cases if split in (None, c["split"])]


def evaluate(agent: HRAgent, cases: list[dict]) -> dict:
    failures = []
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
        if not ok:
            got = ", ".join(s.id for s in reply.sources) or reply.reason
            failures.append({"question": case["question"], "want": case["source"], "got": got})
    return {
        "right_source": (right_source, len(answerable)),
        "correct_refusal": (correct_refusal, len(refusable)),
        "cost_usd": None if None in costs else round(sum(costs), 5),
        "failures": failures,
    }
