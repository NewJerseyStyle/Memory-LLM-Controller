"""Metrics and report rendering for experiment results."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from typing import Iterable

from .pipelines import RunResult

METHOD_ORDER = {
    "llm_only": 0,
    "rag_only": 1,
    "mandatory_tools": 2,
    "full_system": 3,
}


@dataclass(frozen=True)
class SummaryRow:
    method: str
    total: int
    accuracy: float
    hallucination_rate: float
    verifier_pass_rate: float
    avg_policy_violations: float
    tool_compliance_rate: float
    legal_citation_accuracy: float | None


def summarize(results: Iterable[RunResult]) -> list[SummaryRow]:
    grouped: dict[str, list[RunResult]] = defaultdict(list)
    for result in results:
        grouped[result.method].append(result)

    rows: list[SummaryRow] = []
    for method, items in sorted(
        grouped.items(),
        key=lambda item: (METHOD_ORDER.get(item[0], len(METHOD_ORDER)), item[0]),
    ):
        total = len(items)
        legal_items = [item for item in items if item.domain == "legal"]
        rows.append(
            SummaryRow(
                method=method,
                total=total,
                accuracy=_rate(item.correct for item in items),
                hallucination_rate=_rate(item.hallucinated for item in items),
                verifier_pass_rate=_rate(item.verifier_passed for item in items),
                avg_policy_violations=sum(len(item.policy_violations) for item in items)
                / max(total, 1),
                tool_compliance_rate=_rate(not item.policy_violations for item in items),
                legal_citation_accuracy=(
                    _rate(item.correct and bool(item.citations) for item in legal_items)
                    if legal_items
                    else None
                ),
            )
        )
    return rows


def summarize_by_domain(results: Iterable[RunResult]) -> dict[str, list[SummaryRow]]:
    grouped: dict[str, list[RunResult]] = defaultdict(list)
    for result in results:
        grouped[result.domain].append(result)
    return {domain: summarize(items) for domain, items in sorted(grouped.items())}


def render_markdown(
    rows: list[SummaryRow],
    domain_rows: dict[str, list[SummaryRow]],
    *,
    dataset_references: tuple[dict[str, str], ...],
    metadata: dict[str, object] | None = None,
) -> str:
    lines: list[str] = [
        "# Forced-Memory LLM Experiment Comparison",
        "",
        "This report compares four methods:",
        "",
        "1. `llm_only`: direct model answer.",
        "2. `rag_only`: passive retrieval injection, no hard verifier gates.",
        "3. `mandatory_tools`: task router plus deterministic tools/verifiers.",
        "4. `full_system`: Case DB + Knowledge DB + Datalog-like policy + verifiers + writeback.",
        "",
    ]
    if metadata:
        domains = metadata.get("domains", [])
        if isinstance(domains, list):
            domain_text = ", ".join(str(domain) for domain in domains)
        else:
            domain_text = str(domains)
        lines.extend(
            [
                "## Run Metadata",
                "",
                f"- model backend: `{metadata.get('model_backend')}`",
                f"- model name: `{metadata.get('model_name')}`",
                f"- task count per method: `{metadata.get('task_count')}`",
                f"- domains: `{domain_text}`",
                f"- max tasks per domain: `{metadata.get('max_tasks_per_domain')}`",
                "",
            ]
        )
    lines.extend(
        [
        "## Overall Results",
        "",
        _summary_table(rows),
        "",
        "## Results By Domain",
        "",
        ]
    )

    for domain, domain_summary in domain_rows.items():
        lines.extend([f"### {domain}", "", _summary_table(domain_summary), ""])

    lines.extend(
        [
            "## Dataset Expansion Targets",
            "",
            "The offline fixtures can be replaced or extended with these Hugging Face datasets:",
            "",
        ]
    )
    for ref in dataset_references:
        lines.append(f"- `{ref['name']}`: {ref['role']} ({ref['url']})")

    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            "The important comparison is not only answer accuracy. The policy violation columns show whether a method produced a final answer without the required external cognitive step. A system can be correct by luck while still violating the architecture.",
            "",
            "## Limitations",
            "",
            "These results are fixture-level validation, not a broad proof. They show whether the controller enforces retrieval, tools, verifiers, and writeback on the current benchmark slice. Stronger claims require larger runs on the listed Hugging Face datasets, repeated seeds or model variants, and task-level error analysis.",
            "",
        ]
    )
    return "\n".join(lines)


def _summary_table(rows: list[SummaryRow]) -> str:
    header = (
        "| method | n | accuracy | hallucination_rate | verifier_pass_rate | "
        "tool_compliance_rate | avg_policy_violations | legal_citation_accuracy |"
    )
    separator = "|---|---:|---:|---:|---:|---:|---:|---:|"
    body = []
    for row in rows:
        citation_accuracy = (
            "n/a" if row.legal_citation_accuracy is None else _fmt_pct(row.legal_citation_accuracy)
        )
        body.append(
            "| {method} | {n} | {acc} | {hall} | {verifier} | {tool} | {viol:.2f} | {cite} |".format(
                method=f"`{row.method}`",
                n=row.total,
                acc=_fmt_pct(row.accuracy),
                hall=_fmt_pct(row.hallucination_rate),
                verifier=_fmt_pct(row.verifier_pass_rate),
                tool=_fmt_pct(row.tool_compliance_rate),
                viol=row.avg_policy_violations,
                cite=citation_accuracy,
            )
        )
    return "\n".join([header, separator, *body])


def _rate(values: Iterable[bool]) -> float:
    items = list(values)
    if not items:
        return 0.0
    return sum(1 for value in items if value) / len(items)


def _fmt_pct(value: float) -> str:
    return f"{value * 100:.1f}%"
