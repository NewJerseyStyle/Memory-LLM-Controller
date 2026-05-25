"""Deterministic tools and verifiers used by the benchmark."""

from __future__ import annotations

import re
import traceback
from dataclasses import dataclass
from typing import Any

from .data import EvidenceDoc, Task


CODE_BLOCK_RE = re.compile(r"```(?:python)?\s*(.*?)```", re.DOTALL | re.IGNORECASE)
CITATION_RE = re.compile(r"\[([A-Za-z][A-Za-z0-9_-]*)\]")


@dataclass(frozen=True)
class ToolResult:
    name: str
    ok: bool
    value: Any
    detail: str = ""


def count_character(text: str, character: str) -> ToolResult:
    return ToolResult(
        name="char_counter",
        ok=True,
        value=text.count(character),
        detail=f"Counted {character!r} in {text!r}.",
    )


def extract_code(answer: str) -> str:
    match = CODE_BLOCK_RE.search(answer)
    if match:
        return match.group(1).strip() + "\n"
    if answer.lstrip().startswith("def "):
        return answer.strip() + "\n"
    return answer


def run_unit_tests(code: str, tests: tuple[str, ...]) -> ToolResult:
    """Run fixture unit tests against generated code.

    This is a benchmark helper, not a production sandbox. It executes fixture
    code in-process because the experiment uses deterministic local code
    snippets. Real model output should be evaluated in an OS sandbox.
    """

    namespace: dict[str, Any] = {}
    try:
        exec(extract_code(code), namespace, namespace)
        for test in tests:
            exec(test, namespace, namespace)
    except Exception as exc:  # pragma: no cover - exact trace varies
        return ToolResult(
            name="unit_tests",
            ok=False,
            value=False,
            detail=f"{type(exc).__name__}: {exc}\n{traceback.format_exc(limit=1)}",
        )
    return ToolResult(name="unit_tests", ok=True, value=True, detail="All tests passed.")


def extract_citations(answer: str) -> tuple[str, ...]:
    return tuple(dict.fromkeys(CITATION_RE.findall(answer)))


def verify_legal_answer(
    task: Task,
    answer: str,
    evidence_docs: list[EvidenceDoc],
) -> ToolResult:
    citations = extract_citations(answer)
    available_doc_ids = {doc.doc_id for doc in evidence_docs}
    expected = set(task.expected_citations)
    cited = set(citations)
    answer_text = answer.lower()
    expected_answer = task.expected_answer.lower()

    missing_expected_citation = bool(expected - cited)
    unknown_citation = bool(cited - available_doc_ids)
    missing_answer = expected_answer not in answer_text
    ok = not missing_expected_citation and not unknown_citation and not missing_answer

    detail_parts: list[str] = []
    if missing_expected_citation:
        detail_parts.append(f"missing expected citation(s): {sorted(expected - cited)}")
    if unknown_citation:
        detail_parts.append(f"unknown citation(s): {sorted(cited - available_doc_ids)}")
    if missing_answer:
        detail_parts.append(f"answer does not contain expected phrase {task.expected_answer!r}")
    if not detail_parts:
        detail_parts.append("Legal answer and citations match the fixture oracle.")

    return ToolResult(
        name="citation_verifier",
        ok=ok,
        value={"citations": citations},
        detail="; ".join(detail_parts),
    )
