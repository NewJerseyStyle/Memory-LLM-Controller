"""Controller that enforces external memory, tools, and verifiers."""

from __future__ import annotations

from dataclasses import dataclass

from .core import (
    BusinessRequest,
    Decision,
    DecisionContext,
    DecisionRecord,
    ModelAdapter,
    OperationSpec,
    Phase,
    PolicyBook,
    Requirement,
)
from .memory import InMemoryCaseStore, InMemoryKnowledgeStore


@dataclass
class ForcedMemoryController:
    """Fail-closed controller for product decisions and replies.

    The model never chooses whether policy operations run. Policy derives the
    requirements, the controller executes matching registered operations, and
    the decision is not released if any required operation is missing or fails.
    """

    model: ModelAdapter
    policy: PolicyBook
    operations: tuple[OperationSpec, ...]
    case_store: InMemoryCaseStore | None = None
    knowledge_store: InMemoryKnowledgeStore | None = None
    max_repairs: int = 1
    fail_closed_on_pre_generation: bool = True

    def __post_init__(self) -> None:
        self._operations_by_name = {operation.name: operation for operation in self.operations}

    def decide(self, request: BusinessRequest) -> Decision:
        context = DecisionContext()
        trace: list[str] = [f"request: {request.request_id}", "derive policy requirements"]
        requirements = self.policy.requirements_for(request)
        context.requirements = requirements

        if self.knowledge_store is not None:
            context.knowledge_rules = self.knowledge_store.relevant(request)
            trace.append(f"knowledge rules: {[rule.rule_id for rule in context.knowledge_rules]}")
        if self.case_store is not None:
            context.similar_cases = self.case_store.similar(request)
            trace.append(f"similar cases: {[case.request_id for case in context.similar_cases]}")

        self._run_required_phase(Phase.PRE_GENERATION, request, context, None, requirements, trace)
        pre_violations = self.policy.validate(requirements, context, phase=Phase.PRE_GENERATION)
        if pre_violations and self.fail_closed_on_pre_generation:
            trace.append("blocked before model generation")
            return self._finish(request, "", context, trace, requirements)

        trace.append("model.generate")
        answer = self.model.generate(request, context)

        for attempt in range(self.max_repairs + 1):
            self._run_required_phase(
                Phase.POST_GENERATION,
                request,
                context,
                answer,
                requirements,
                trace,
            )
            violations = self.policy.validate(requirements, context, phase=Phase.POST_GENERATION)
            if not violations:
                break
            if attempt >= self.max_repairs:
                break
            trace.append(f"repair attempt: {attempt + 1}")
            answer = self.model.generate(request, context)

        return self._finish(request, answer, context, trace, requirements)

    def _run_required_phase(
        self,
        phase: Phase,
        request: BusinessRequest,
        context: DecisionContext,
        candidate: str | None,
        requirements: tuple[Requirement, ...],
        trace: list[str],
    ) -> None:
        for requirement in requirements:
            if requirement.phase != phase:
                continue
            operation = self._operations_by_name.get(requirement.name)
            if operation is None:
                trace.append(f"{phase.value}: missing operation {requirement.name}")
                continue
            result = operation.run(request, context, candidate)
            context.operation_results[requirement.name] = result
            if result.feedback:
                context.verifier_feedback.extend(result.feedback)
            trace.append(f"{phase.value}: {requirement.name} ok={result.ok}")

    def _finish(
        self,
        request: BusinessRequest,
        answer: str,
        context: DecisionContext,
        trace: list[str],
        requirements: tuple[Requirement, ...],
    ) -> Decision:
        violations = self.policy.validate(requirements, context)
        released = not violations
        trace.append(f"release: {released}")
        decision = Decision(
            request=request,
            answer=answer if released else "",
            released=released,
            requirements=requirements,
            policy_violations=violations,
            operation_results=dict(context.operation_results),
            evidence=tuple(context.evidence),
            knowledge_rules=tuple(context.knowledge_rules),
            similar_cases=tuple(context.similar_cases),
            trace=tuple(trace),
        )
        if self.case_store is not None:
            record = DecisionRecord(
                request_id=request.request_id,
                domain=request.domain,
                prompt=request.prompt,
                answer=decision.answer,
                released=decision.released,
                operation_names=tuple(context.operation_results),
                policy_violations=violations,
            )
            self.case_store.add(record)
            if self.knowledge_store is not None:
                self.knowledge_store.learn_from(record)
        return decision
