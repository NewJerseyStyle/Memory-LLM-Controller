"""Four method implementations for the forced-memory comparison."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from .data import EvidenceDoc, Task
from .policy import PolicyEngine
from .retrieval import CaseDB, DecisionRecord, EvidenceRetriever, KnowledgeDB, KnowledgeRule
from .tools import (
    ToolResult,
    count_character,
    extract_citations,
    run_unit_tests,
    verify_legal_answer,
)


class Method(str, Enum):
    LLM_ONLY = "llm_only"
    RAG_ONLY = "rag_only"
    MANDATORY_TOOLS = "mandatory_tools"
    FULL_SYSTEM = "full_system"


@dataclass
class ModelContext:
    evidence_docs: list[EvidenceDoc] = field(default_factory=list)
    tool_results: dict[str, ToolResult] = field(default_factory=dict)
    verifier_feedback: list[str] = field(default_factory=list)
    knowledge_rules: list[KnowledgeRule] = field(default_factory=list)
    similar_cases: list[DecisionRecord] = field(default_factory=list)
    policy_requirements: tuple[str, ...] = ()


@dataclass(frozen=True)
class RunResult:
    method: str
    task_id: str
    domain: str
    prompt: str
    answer: str
    correct: bool
    hallucinated: bool
    verifier_passed: bool
    policy_violations: tuple[str, ...]
    tool_calls: tuple[str, ...]
    citations: tuple[str, ...]
    retrieved_docs: tuple[str, ...]
    trace: tuple[str, ...]


class ToyLLM:
    """Deterministic model adapter with known failure modes.

    It behaves like a small model that can use strong injected evidence and tool
    output, but otherwise guesses on exact counting, legal facts, and code.
    """

    def generate(self, task: Task, context: ModelContext) -> str:
        if task.domain == "count":
            return self._count_answer(task, context)
        if task.domain == "legal":
            return self._legal_answer(task, context)
        if task.domain == "code":
            return self._code_answer(task, context)
        return "I do not know."

    def _count_answer(self, task: Task, context: ModelContext) -> str:
        result = context.tool_results.get("char_counter")
        if result and result.ok:
            return str(result.value)

        # Deterministic "looks plausible" guesses.
        guesses = {
            "count_x_01": "3",
            "count_x_02": "3",
            "count_s_01": "6",
            "count_a_01": "7",
        }
        return guesses.get(task.task_id, "0")

    def _legal_answer(self, task: Task, context: ModelContext) -> str:
        if context.verifier_feedback:
            return self._correct_legal_answer(task)

        evidence_ids = {doc.doc_id for doc in context.evidence_docs}
        expected = set(task.expected_citations)
        has_required_evidence = bool(expected and expected <= evidence_ids)
        has_policy = "citation_verifier" in context.policy_requirements
        has_memory = any(rule.condition == f"domain={task.domain}" for rule in context.knowledge_rules)

        if has_required_evidence and (has_policy or has_memory):
            return self._correct_legal_answer(task)

        if has_required_evidence:
            # Passive RAG helps, but this toy model still ignores evidence on
            # one adversarially worded task to expose the no-gate failure mode.
            if task.task_id == "legal_misconduct_clause":
                return "It is likely enforceable if the parties agreed to it. [L3]"
            return self._correct_legal_answer(task)

        guesses = {
            "legal_notice_period": "The notice period is probably 60 days.",
            "legal_emergency_entry": "No, prior notice is always required.",
            "legal_misconduct_clause": "Yes, the clause is enforceable by contract.",
            "legal_noncompete": "Yes, 18 months is valid if the employee agreed.",
        }
        return guesses.get(task.task_id, "I do not know.")

    def _correct_legal_answer(self, task: Task) -> str:
        citation = f"[{task.expected_citations[0]}]" if task.expected_citations else ""
        answers = {
            "legal_notice_period": f"30 days written notice is required. {citation}",
            "legal_emergency_entry": f"Yes. Emergency entry is allowed for imminent serious property damage. {citation}",
            "legal_misconduct_clause": f"The clause is unenforceable. {citation}",
            "legal_noncompete": f"It is invalid because 18 months exceeds the 12 month cap. {citation}",
        }
        return answers.get(task.task_id, f"{task.expected_answer} {citation}".strip())

    def _code_answer(self, task: Task, context: ModelContext) -> str:
        if context.verifier_feedback:
            return str(task.metadata["good_code"])

        has_tests_policy = "unit_tests" in context.policy_requirements
        has_success_case = any(case.correct for case in context.similar_cases)
        if has_tests_policy and has_success_case:
            return str(task.metadata["good_code"])

        return str(task.metadata["bad_code"])


def run_method(
    method: Method,
    task: Task,
    *,
    model: ToyLLM,
    retriever: EvidenceRetriever,
    policy: PolicyEngine,
    case_db: CaseDB | None = None,
    knowledge_db: KnowledgeDB | None = None,
) -> RunResult:
    if method == Method.LLM_ONLY:
        return _run_llm_only(task, model=model, policy=policy)
    if method == Method.RAG_ONLY:
        return _run_rag_only(task, model=model, retriever=retriever, policy=policy)
    if method == Method.MANDATORY_TOOLS:
        return _run_mandatory_tools(task, model=model, retriever=retriever, policy=policy)
    if method == Method.FULL_SYSTEM:
        if case_db is None or knowledge_db is None:
            raise ValueError("full_system requires case_db and knowledge_db")
        return _run_full_system(
            task,
            model=model,
            retriever=retriever,
            policy=policy,
            case_db=case_db,
            knowledge_db=knowledge_db,
        )
    raise ValueError(f"Unsupported method: {method}")


def _run_llm_only(task: Task, *, model: ToyLLM, policy: PolicyEngine) -> RunResult:
    trace = ["llm_only: direct model answer"]
    context = ModelContext()
    answer = model.generate(task, context)
    return _build_result(Method.LLM_ONLY, task, answer, context, policy, trace)


def _run_rag_only(
    task: Task,
    *,
    model: ToyLLM,
    retriever: EvidenceRetriever,
    policy: PolicyEngine,
) -> RunResult:
    trace = ["rag_only: passive retrieval before model call"]
    context = ModelContext()
    if task.domain == "legal":
        context.evidence_docs = retriever.search(task, k=2)
        trace.append(f"retrieved docs: {[doc.doc_id for doc in context.evidence_docs]}")
    answer = model.generate(task, context)
    return _build_result(Method.RAG_ONLY, task, answer, context, policy, trace)


def _run_mandatory_tools(
    task: Task,
    *,
    model: ToyLLM,
    retriever: EvidenceRetriever,
    policy: PolicyEngine,
) -> RunResult:
    trace = ["mandatory_tools: route task through required external operations"]
    context = ModelContext()
    context.policy_requirements = tuple(req.name for req in policy.requirements_for(task))

    _run_pre_generation_tools(task, context, retriever, trace)
    answer = model.generate(task, context)
    answer = _verify_and_repair(task, answer, context, trace, model, retriever)
    return _build_result(Method.MANDATORY_TOOLS, task, answer, context, policy, trace)


def _run_full_system(
    task: Task,
    *,
    model: ToyLLM,
    retriever: EvidenceRetriever,
    policy: PolicyEngine,
    case_db: CaseDB,
    knowledge_db: KnowledgeDB,
) -> RunResult:
    trace = ["full_system: inject memory, derive policy, run tools, verify, write back"]
    context = ModelContext()
    context.knowledge_rules = knowledge_db.relevant(task)
    context.similar_cases = case_db.similar(task)
    context.policy_requirements = tuple(req.name for req in policy.requirements_for(task))
    trace.append(f"knowledge rules: {[rule.rule_id for rule in context.knowledge_rules]}")
    trace.append(f"similar cases: {[case.task_id for case in context.similar_cases]}")

    _run_pre_generation_tools(task, context, retriever, trace)
    answer = model.generate(task, context)
    answer = _verify_and_repair(task, answer, context, trace, model, retriever)
    result = _build_result(Method.FULL_SYSTEM, task, answer, context, policy, trace)

    record = DecisionRecord(
        task_id=task.task_id,
        domain=task.domain,
        method=result.method,
        prompt=task.prompt,
        answer=result.answer,
        correct=result.correct,
        tool_calls=result.tool_calls,
        citations=result.citations,
        policy_violations=result.policy_violations,
    )
    case_db.add(record)
    knowledge_db.learn_from(record)
    return result


def _run_pre_generation_tools(
    task: Task,
    context: ModelContext,
    retriever: EvidenceRetriever,
    trace: list[str],
) -> None:
    if task.domain == "count":
        result = count_character(
            str(task.metadata["text"]),
            str(task.metadata["character"]),
        )
        context.tool_results[result.name] = result
        trace.append(f"char_counter: {result.value}")

    if task.domain == "legal":
        context.evidence_docs = retriever.search(task, k=2)
        trace.append(f"legal_retriever: {[doc.doc_id for doc in context.evidence_docs]}")


def _verify_and_repair(
    task: Task,
    answer: str,
    context: ModelContext,
    trace: list[str],
    model: ToyLLM,
    retriever: EvidenceRetriever,
) -> str:
    if task.domain == "code":
        result = run_unit_tests(answer, tuple(task.metadata["tests"]))  # type: ignore[arg-type]
        context.tool_results[result.name] = result
        trace.append(f"unit_tests initial: {result.ok}")
        if not result.ok:
            context.verifier_feedback.append(result.detail)
            answer = model.generate(task, context)
            result = run_unit_tests(answer, tuple(task.metadata["tests"]))  # type: ignore[arg-type]
            context.tool_results[result.name] = result
            trace.append(f"unit_tests repair: {result.ok}")

    if task.domain == "legal":
        if not context.evidence_docs:
            context.evidence_docs = retriever.search(task, k=2)
            trace.append(f"legal_retriever repair: {[doc.doc_id for doc in context.evidence_docs]}")
        result = verify_legal_answer(task, answer, context.evidence_docs)
        context.tool_results[result.name] = result
        trace.append(f"citation_verifier initial: {result.ok}")
        if not result.ok:
            context.verifier_feedback.append(result.detail)
            answer = model.generate(task, context)
            result = verify_legal_answer(task, answer, context.evidence_docs)
            context.tool_results[result.name] = result
            trace.append(f"citation_verifier repair: {result.ok}")

    return answer


def _build_result(
    method: Method,
    task: Task,
    answer: str,
    context: ModelContext,
    policy: PolicyEngine,
    trace: list[str],
) -> RunResult:
    correct = _is_correct(task, answer, context)
    policy_decision = policy.validate(
        task,
        context.tool_results,
        retrieved_evidence_count=len(context.evidence_docs),
    )
    citations = extract_citations(answer)
    verifier_passed = _verifier_passed(task, context)
    hallucinated = _is_hallucinated(task, correct, verifier_passed, citations)
    tool_calls = tuple(context.tool_results)

    return RunResult(
        method=method.value,
        task_id=task.task_id,
        domain=task.domain,
        prompt=task.prompt,
        answer=answer,
        correct=correct,
        hallucinated=hallucinated,
        verifier_passed=verifier_passed,
        policy_violations=policy_decision.violations,
        tool_calls=tool_calls,
        citations=citations,
        retrieved_docs=tuple(doc.doc_id for doc in context.evidence_docs),
        trace=tuple(trace),
    )


def _is_correct(task: Task, answer: str, context: ModelContext) -> bool:
    if task.domain == "count":
        return answer.strip() == task.expected_answer
    if task.domain == "legal":
        return verify_legal_answer(task, answer, context.evidence_docs).ok
    if task.domain == "code":
        tests = tuple(task.metadata["tests"])  # type: ignore[arg-type]
        return run_unit_tests(answer, tests).ok
    return False


def _verifier_passed(task: Task, context: ModelContext) -> bool:
    if task.domain == "count":
        result = context.tool_results.get("char_counter")
        return bool(result and result.ok)
    if task.domain == "legal":
        result = context.tool_results.get("citation_verifier")
        return bool(result and result.ok)
    if task.domain == "code":
        result = context.tool_results.get("unit_tests")
        return bool(result and result.ok)
    return False


def _is_hallucinated(
    task: Task,
    correct: bool,
    verifier_passed: bool,
    citations: tuple[str, ...],
) -> bool:
    if not correct:
        return True
    if task.domain == "legal" and not citations:
        return True
    if task.domain in {"count", "code", "legal"} and not verifier_passed:
        return True
    return False


def result_to_dict(result: RunResult) -> dict[str, Any]:
    return {
        "method": result.method,
        "task_id": result.task_id,
        "domain": result.domain,
        "prompt": result.prompt,
        "answer": result.answer,
        "correct": result.correct,
        "hallucinated": result.hallucinated,
        "verifier_passed": result.verifier_passed,
        "policy_violations": list(result.policy_violations),
        "tool_calls": list(result.tool_calls),
        "citations": list(result.citations),
        "retrieved_docs": list(result.retrieved_docs),
        "trace": list(result.trace),
    }
