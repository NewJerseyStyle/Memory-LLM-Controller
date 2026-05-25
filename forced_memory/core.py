"""Core types for product-facing forced-memory decisions."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Protocol


class Phase(str, Enum):
    """When an external operation must run."""

    PRE_GENERATION = "pre_generation"
    POST_GENERATION = "post_generation"


@dataclass(frozen=True)
class BusinessRequest:
    """A product request that needs a controlled LLM decision or response."""

    request_id: str
    domain: str
    prompt: str
    payload: Mapping[str, Any] = field(default_factory=dict)
    metadata: Mapping[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class Evidence:
    """A retrieved evidence item that may be injected into the model context."""

    evidence_id: str
    domain: str
    title: str
    text: str
    metadata: Mapping[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class Requirement:
    """A non-skippable operation requirement derived by policy."""

    name: str
    reason: str
    phase: Phase = Phase.PRE_GENERATION
    require_success: bool = True


@dataclass(frozen=True)
class OperationResult:
    """Result returned by a tool, retriever, verifier, or business check."""

    name: str
    ok: bool
    value: Any = None
    detail: str = ""
    evidence: tuple[Evidence, ...] = ()
    feedback: tuple[str, ...] = ()


@dataclass
class DecisionContext:
    """Mutable context assembled by the controller before final release."""

    evidence: list[Evidence] = field(default_factory=list)
    operation_results: dict[str, OperationResult] = field(default_factory=dict)
    verifier_feedback: list[str] = field(default_factory=list)
    knowledge_rules: list[KnowledgeRule] = field(default_factory=list)
    similar_cases: list[DecisionRecord] = field(default_factory=list)
    requirements: tuple[Requirement, ...] = ()


class ModelAdapter(Protocol):
    """Model interface expected by the controller."""

    def generate(self, request: BusinessRequest, context: DecisionContext) -> str:
        """Return a candidate final answer."""


OperationCallable = Callable[[BusinessRequest, DecisionContext, str | None], OperationResult]


@dataclass(frozen=True)
class OperationSpec:
    """A registered external operation controlled by policy, not by the LLM."""

    name: str
    phase: Phase
    run: OperationCallable
    description: str = ""


@dataclass(frozen=True)
class PolicyRule:
    """Declarative policy rule mapping requests to required operations."""

    name: str
    applies: Callable[[BusinessRequest], bool]
    requirements: tuple[Requirement, ...]


@dataclass
class PolicyBook:
    """Small rule engine for deriving and validating mandatory operations."""

    rules: tuple[PolicyRule, ...] = ()

    def requirements_for(self, request: BusinessRequest) -> tuple[Requirement, ...]:
        requirements: list[Requirement] = []
        seen: set[tuple[str, Phase]] = set()
        for rule in self.rules:
            if not rule.applies(request):
                continue
            for requirement in rule.requirements:
                key = (requirement.name, requirement.phase)
                if key in seen:
                    continue
                seen.add(key)
                requirements.append(requirement)
        return tuple(requirements)

    def validate(
        self,
        requirements: tuple[Requirement, ...],
        context: DecisionContext,
        *,
        phase: Phase | None = None,
    ) -> tuple[str, ...]:
        violations: list[str] = []
        for requirement in requirements:
            if phase is not None and requirement.phase != phase:
                continue
            result = context.operation_results.get(requirement.name)
            if result is None:
                violations.append(f"missing required operation: {requirement.name}")
            elif requirement.require_success and not result.ok:
                violations.append(f"required operation failed: {requirement.name}: {result.detail}")
        return tuple(violations)


def domain_rule(
    domain: str,
    requirements: tuple[Requirement, ...],
    *,
    name: str | None = None,
) -> PolicyRule:
    """Create a policy rule that applies to one request domain."""

    return PolicyRule(
        name=name or f"{domain}_requirements",
        applies=lambda request: request.domain == domain,
        requirements=requirements,
    )


@dataclass(frozen=True)
class KnowledgeRule:
    """A distilled rule injected from a knowledge store."""

    rule_id: str
    condition: str
    action: str
    confidence: float = 1.0
    supporting_cases: tuple[str, ...] = ()


@dataclass(frozen=True)
class DecisionRecord:
    """A stored decision event for case memory."""

    request_id: str
    domain: str
    prompt: str
    answer: str
    released: bool
    operation_names: tuple[str, ...]
    policy_violations: tuple[str, ...]


@dataclass(frozen=True)
class Decision:
    """Final controller output and audit trace."""

    request: BusinessRequest
    answer: str
    released: bool
    requirements: tuple[Requirement, ...]
    policy_violations: tuple[str, ...]
    operation_results: Mapping[str, OperationResult]
    evidence: tuple[Evidence, ...]
    knowledge_rules: tuple[KnowledgeRule, ...]
    similar_cases: tuple[DecisionRecord, ...]
    trace: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        """Serialize the decision for logs, APIs, or agent framework state."""

        return {
            "request_id": self.request.request_id,
            "domain": self.request.domain,
            "prompt": self.request.prompt,
            "answer": self.answer,
            "released": self.released,
            "requirements": [
                {
                    "name": requirement.name,
                    "reason": requirement.reason,
                    "phase": requirement.phase.value,
                    "require_success": requirement.require_success,
                }
                for requirement in self.requirements
            ],
            "policy_violations": list(self.policy_violations),
            "operation_results": {
                name: {
                    "ok": result.ok,
                    "value": result.value,
                    "detail": result.detail,
                    "evidence": [evidence.evidence_id for evidence in result.evidence],
                    "feedback": list(result.feedback),
                }
                for name, result in self.operation_results.items()
            },
            "evidence": [
                {
                    "evidence_id": item.evidence_id,
                    "domain": item.domain,
                    "title": item.title,
                    "text": item.text,
                    "metadata": dict(item.metadata),
                }
                for item in self.evidence
            ],
            "knowledge_rules": [
                {
                    "rule_id": rule.rule_id,
                    "condition": rule.condition,
                    "action": rule.action,
                    "confidence": rule.confidence,
                    "supporting_cases": list(rule.supporting_cases),
                }
                for rule in self.knowledge_rules
            ],
            "similar_cases": [
                {
                    "request_id": case.request_id,
                    "domain": case.domain,
                    "prompt": case.prompt,
                    "answer": case.answer,
                    "released": case.released,
                    "operation_names": list(case.operation_names),
                    "policy_violations": list(case.policy_violations),
                }
                for case in self.similar_cases
            ],
            "trace": list(self.trace),
        }
