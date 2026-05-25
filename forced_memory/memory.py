"""Small in-memory stores used by the reusable controller."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from .core import BusinessRequest, DecisionRecord, KnowledgeRule


TOKEN_RE = re.compile(r"[a-zA-Z0-9]+")


def tokenize(text: str) -> set[str]:
    return {token.lower() for token in TOKEN_RE.findall(text)}


def overlap_score(query: str, text: str) -> int:
    return len(tokenize(query) & tokenize(text))


@dataclass
class InMemoryCaseStore:
    """Episodic memory for prior decisions."""

    records: list[DecisionRecord] = field(default_factory=list)

    def add(self, record: DecisionRecord) -> None:
        self.records.append(record)

    def similar(self, request: BusinessRequest, *, k: int = 3) -> list[DecisionRecord]:
        scored: list[tuple[int, DecisionRecord]] = []
        for record in self.records:
            if record.domain != request.domain:
                continue
            score = overlap_score(request.prompt, record.prompt)
            if score:
                scored.append((score, record))
        scored.sort(key=lambda item: (-item[0], item[1].request_id))
        return [record for _, record in scored[:k]]


@dataclass
class InMemoryKnowledgeStore:
    """Distilled rules learned from successful released decisions."""

    rules: list[KnowledgeRule] = field(default_factory=list)

    @classmethod
    def seeded(cls, rules: tuple[KnowledgeRule, ...]) -> "InMemoryKnowledgeStore":
        return cls(rules=list(rules))

    def relevant(self, request: BusinessRequest) -> list[KnowledgeRule]:
        target = f"domain={request.domain}"
        return [rule for rule in self.rules if target in rule.condition]

    def learn_from(self, record: DecisionRecord) -> None:
        if not record.released or record.policy_violations:
            return
        operation_names = ", ".join(record.operation_names or ("none",))
        self.rules.append(
            KnowledgeRule(
                rule_id=f"K-case-{len(self.rules) + 1:03d}",
                condition=f"domain={record.domain}; similar_to={record.request_id}",
                action=f"Reuse successful external checks: {operation_names}.",
                confidence=0.8,
                supporting_cases=(record.request_id,),
            )
        )
