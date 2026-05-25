"""Built-in operations that teams can use or replace."""

from __future__ import annotations

from dataclasses import dataclass

from .core import BusinessRequest, DecisionContext, Evidence, OperationResult, OperationSpec, Phase
from .memory import overlap_score


def make_character_counter(
    *,
    name: str = "char_counter",
    text_key: str = "text",
    character_key: str = "character",
) -> OperationSpec:
    """Create a deterministic character-counting operation."""

    def run(
        request: BusinessRequest,
        context: DecisionContext,
        candidate: str | None,
    ) -> OperationResult:
        del context, candidate
        try:
            text = str(request.payload[text_key])
            character = str(request.payload[character_key])
        except KeyError as exc:
            return OperationResult(name=name, ok=False, detail=f"missing payload key: {exc.args[0]}")
        if len(character) != 1:
            return OperationResult(name=name, ok=False, detail="character must contain exactly one codepoint")
        return OperationResult(name=name, ok=True, value=text.count(character))

    return OperationSpec(
        name=name,
        phase=Phase.PRE_GENERATION,
        run=run,
        description="Count a single character in request payload text.",
    )


@dataclass
class KeywordEvidenceRetriever:
    """Tiny keyword retriever suitable for demos and offline tests."""

    docs: tuple[Evidence, ...]
    name: str = "evidence_retriever"
    k: int = 3

    def search(self, request: BusinessRequest) -> tuple[Evidence, ...]:
        scored: list[tuple[int, Evidence]] = []
        for doc in self.docs:
            if doc.domain != request.domain:
                continue
            score = overlap_score(request.prompt, f"{doc.title} {doc.text}")
            if score:
                scored.append((score, doc))
        scored.sort(key=lambda item: (-item[0], item[1].evidence_id))
        return tuple(doc for _, doc in scored[: self.k])

    def as_operation(self, *, phase: Phase = Phase.PRE_GENERATION) -> OperationSpec:
        def run(
            request: BusinessRequest,
            context: DecisionContext,
            candidate: str | None,
        ) -> OperationResult:
            del candidate
            docs = self.search(request)
            context.evidence.extend(docs)
            return OperationResult(
                name=self.name,
                ok=bool(docs),
                value=[doc.evidence_id for doc in docs],
                detail="" if docs else "no matching evidence",
                evidence=docs,
            )

        return OperationSpec(
            name=self.name,
            phase=phase,
            run=run,
            description="Retrieve keyword-matched evidence into controller context.",
        )
