"""Simple retrieval and memory stores for the experiment."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Iterable

from .data import EvidenceDoc, LEGAL_DOCS, Task


TOKEN_RE = re.compile(r"[a-zA-Z0-9]+")


def tokenize(text: str) -> set[str]:
    return {token.lower() for token in TOKEN_RE.findall(text)}


def overlap_score(query: str, text: str) -> int:
    query_tokens = tokenize(query)
    text_tokens = tokenize(text)
    return len(query_tokens & text_tokens)


class EvidenceRetriever:
    """Keyword retriever for offline legal evidence fixtures."""

    def __init__(self, docs: Iterable[EvidenceDoc] = LEGAL_DOCS):
        self.docs = tuple(docs)

    def search(self, task: Task, *, k: int = 2) -> list[EvidenceDoc]:
        scored: list[tuple[int, EvidenceDoc]] = []
        for doc in self.docs:
            if doc.domain != task.domain:
                continue
            score = overlap_score(task.prompt, f"{doc.title} {doc.text}")
            if score:
                scored.append((score, doc))
        scored.sort(key=lambda item: (-item[0], item[1].doc_id))
        return [doc for _, doc in scored[:k]]


@dataclass
class DecisionRecord:
    """A completed decision/answer event stored as episodic memory."""

    task_id: str
    domain: str
    method: str
    prompt: str
    answer: str
    correct: bool
    tool_calls: tuple[str, ...]
    citations: tuple[str, ...]
    policy_violations: tuple[str, ...]


@dataclass
class CaseDB:
    """In-memory case database used by the full-system pipeline."""

    records: list[DecisionRecord] = field(default_factory=list)

    def add(self, record: DecisionRecord) -> None:
        self.records.append(record)

    def similar(self, task: Task, *, k: int = 3) -> list[DecisionRecord]:
        scored: list[tuple[int, DecisionRecord]] = []
        for record in self.records:
            if record.domain != task.domain:
                continue
            score = overlap_score(task.prompt, record.prompt)
            if score:
                scored.append((score, record))
        scored.sort(key=lambda item: (-item[0], item[1].task_id))
        return [record for _, record in scored[:k]]


@dataclass
class KnowledgeRule:
    """A distilled memory/rule backed by cases or seeded policy."""

    rule_id: str
    condition: str
    action: str
    confidence: float
    supporting_cases: tuple[str, ...] = ()


@dataclass
class KnowledgeDB:
    """A tiny knowledge store for forced-memory context injection."""

    rules: list[KnowledgeRule] = field(default_factory=list)

    @classmethod
    def seeded(cls) -> "KnowledgeDB":
        return cls(
            rules=[
                KnowledgeRule(
                    rule_id="K-count-001",
                    condition="domain=count",
                    action="Use char_counter before final answer.",
                    confidence=1.0,
                ),
                KnowledgeRule(
                    rule_id="K-code-001",
                    condition="domain=code",
                    action="Run unit_tests and repair until tests pass or refuse.",
                    confidence=0.95,
                ),
                KnowledgeRule(
                    rule_id="K-legal-001",
                    condition="domain=legal",
                    action="Retrieve evidence and include verified citations.",
                    confidence=0.95,
                ),
            ]
        )

    def relevant(self, task: Task) -> list[KnowledgeRule]:
        target = f"domain={task.domain}"
        return [rule for rule in self.rules if target in rule.condition]

    def learn_from(self, record: DecisionRecord) -> None:
        if not record.correct:
            return
        learned = KnowledgeRule(
            rule_id=f"K-case-{len(self.rules) + 1:03d}",
            condition=f"domain={record.domain}; similar_to={record.task_id}",
            action=(
                "Reuse successful external checks: "
                + ", ".join(record.tool_calls or ("none",))
            ),
            confidence=0.8,
            supporting_cases=(record.task_id,),
        )
        self.rules.append(learned)
