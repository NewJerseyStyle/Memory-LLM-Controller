"""A small Datalog-like policy gate.

This is not a full Datalog implementation. It deliberately models the same
shape: facts in, rules derive required external operations, then the final
answer is checked against those derived requirements.
"""

from __future__ import annotations

from dataclasses import dataclass

from .data import Task
from .tools import ToolResult


@dataclass(frozen=True)
class PolicyRequirement:
    name: str
    reason: str


@dataclass(frozen=True)
class PolicyDecision:
    requirements: tuple[PolicyRequirement, ...]
    violations: tuple[str, ...]

    @property
    def ok(self) -> bool:
        return not self.violations


class PolicyEngine:
    """Derive non-skippable requirements and validate execution traces."""

    def requirements_for(self, task: Task) -> tuple[PolicyRequirement, ...]:
        if task.domain == "count":
            return (
                PolicyRequirement(
                    name="char_counter",
                    reason="Exact character counts must be computed by a deterministic tool.",
                ),
            )
        if task.domain == "code":
            return (
                PolicyRequirement(
                    name="unit_tests",
                    reason="Generated code must pass executable tests before final answer.",
                ),
            )
        if task.domain == "legal":
            return (
                PolicyRequirement(
                    name="legal_retriever",
                    reason="Legal answers must be grounded in retrieved evidence.",
                ),
                PolicyRequirement(
                    name="citation_verifier",
                    reason="Legal citations must be checked against retrieved evidence.",
                ),
            )
        return ()

    def validate(
        self,
        task: Task,
        tool_results: dict[str, ToolResult],
        retrieved_evidence_count: int,
    ) -> PolicyDecision:
        requirements = self.requirements_for(task)
        violations: list[str] = []

        for requirement in requirements:
            if requirement.name == "legal_retriever":
                if retrieved_evidence_count <= 0:
                    violations.append("missing legal_retriever evidence")
                continue

            result = tool_results.get(requirement.name)
            if result is None:
                violations.append(f"missing required tool: {requirement.name}")
            elif not result.ok:
                violations.append(f"required tool failed: {requirement.name}")

        return PolicyDecision(requirements=requirements, violations=tuple(violations))
