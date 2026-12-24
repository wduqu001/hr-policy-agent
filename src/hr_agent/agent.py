"""Question in, grounded answer or honest handoff out."""

import json
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path

from .answerers import Answerer, AnswererError
from .guardrails import check
from .policies import Section
from .search import Index

MIN_SCORE = 1.14  # just over one rare word in common
HANDOFF = (
    "Não encontrei essa resposta nas políticas vigentes. Para não arriscar uma informação errada, "
    "fale com o RH: rh@nimbaria.example."
)
UNAVAILABLE = (
    "Não consegui consultar as políticas agora. Tente de novo em instantes ou "
    "fale com o RH: rh@nimbaria.example."
)


@dataclass(frozen=True)
class Source:
    id: str
    citation: str
    effective: str
    text: str


@dataclass(frozen=True)
class Reply:
    status: str  # answered | blocked | handoff | error
    text: str
    reason: str | None = None
    sources: list[Source] = field(default_factory=list)
    cost_usd: float | None = 0.0  # None: unknown

    def to_dict(self) -> dict:
        return asdict(self)


class HRAgent:
    def __init__(
        self,
        sections: list[Section],
        answerer: Answerer,
        log_path: Path | None = None,
        min_score: float = MIN_SCORE,
    ):
        self.sections = sections
        self.index = Index(sections)
        self.answerer = answerer
        self.log_path = log_path
        self.min_score = min_score

    def ask(self, question: str) -> Reply:
        started = time.perf_counter()
        reply = self._reply(question.strip())
        self._log(reply, time.perf_counter() - started)
        return reply

    def _reply(self, question: str) -> Reply:
        block = check(question)
        if block:
            return Reply("blocked", block.message, block.reason)
        if self.answerer.reads_all:
            found = self.sections
        else:
            found = [s for s, score in self.index.search(question) if score >= self.min_score]
        if not found:
            return Reply("handoff", HANDOFF, "no_policy_found")
        try:
            draft = self.answerer.answer(question, found)
        except AnswererError as error:
            return Reply("error", UNAVAILABLE, f"engine_unavailable: {error}", cost_usd=None)
        if not draft.source_ids:
            return Reply("handoff", HANDOFF, "not_supported_by_policy", cost_usd=draft.cost_usd)
        by_id = {s.id: s for s in found}
        sources = [
            Source(s.id, s.citation, s.effective, s.text)
            for s in (by_id[i] for i in dict.fromkeys(draft.source_ids))
        ]
        return Reply("answered", draft.text, None, sources, draft.cost_usd)

    def _log(self, reply: Reply, seconds: float) -> None:
        """Log the outcome for auditing, never the question itself."""
        if self.log_path is None:
            return
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        entry = {
            "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "status": reply.status,
            "reason": reply.reason,
            "sources": [s.citation for s in reply.sources],
            "engine": self.answerer.name,
            "cost_usd": reply.cost_usd,
            "ms": round(seconds * 1000),
        }
        with self.log_path.open("a", encoding="utf-8") as log:
            log.write(json.dumps(entry, ensure_ascii=False) + "\n")
