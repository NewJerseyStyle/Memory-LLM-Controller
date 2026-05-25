"""Hardware-constrained validation closer to an ICLR-style protocol."""

from __future__ import annotations

import argparse
import json
import math
import random
import time
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

from .extended_tasks import EXTENDED_LEGAL_DOCS, get_extended_tasks
from .metrics import summarize, summarize_by_domain
from .ollama_model import OllamaLLM
from .pipelines import Method, ToyLLM, result_to_dict, run_method
from .policy import PolicyEngine
from .retrieval import CaseDB, EvidenceRetriever, KnowledgeDB


METHODS = (
    Method.LLM_ONLY,
    Method.RAG_ONLY,
    Method.MANDATORY_TOOLS,
    Method.FULL_SYSTEM,
)


@dataclass(frozen=True)
class TimedResult:
    result: object
    elapsed_seconds: float


def run_validation(
    *,
    model_backend: str,
    ollama_model: str,
    max_per_domain: int,
) -> tuple[list[dict[str, object]], dict[str, object]]:
    tasks = get_extended_tasks(max_per_domain=max_per_domain)
    if model_backend == "ollama":
        model = OllamaLLM(model_name=ollama_model)
        model_name = ollama_model
    elif model_backend == "toy":
        model = ToyLLM()
        model_name = "ToyLLM"
    else:
        raise ValueError(f"Unsupported backend: {model_backend}")

    retriever = EvidenceRetriever(EXTENDED_LEGAL_DOCS)
    policy = PolicyEngine()
    case_db = CaseDB()
    knowledge_db = KnowledgeDB.seeded()

    records: list[dict[str, object]] = []
    started = time.monotonic()
    for method in METHODS:
        for task in tasks:
            task_started = time.monotonic()
            result = run_method(
                method,
                task,
                model=model,
                retriever=retriever,
                policy=policy,
                case_db=case_db,
                knowledge_db=knowledge_db,
            )
            record = result_to_dict(result)
            record["elapsed_seconds"] = time.monotonic() - task_started
            records.append(record)

    metadata = {
        "model_backend": model_backend,
        "model_name": model_name,
        "task_count_per_method": len(tasks),
        "method_count": len(METHODS),
        "total_method_task_runs": len(records),
        "domains": sorted({task.domain for task in tasks}),
        "max_per_domain": max_per_domain,
        "elapsed_seconds": time.monotonic() - started,
        "hardware_note": "RTX 2060 6GB observed via nvidia-smi; 30GiB system RAM observed via free -h.",
        "evidence_boundary": (
            "Small local subset under hardware constraints. Suitable as an initial "
            "GitHub report, not as a standalone ICLR empirical claim."
        ),
    }
    return records, metadata


def summarize_records(records: list[dict[str, object]]) -> dict[str, object]:
    by_method: dict[str, list[dict[str, object]]] = defaultdict(list)
    by_domain_method: dict[str, dict[str, list[dict[str, object]]]] = defaultdict(
        lambda: defaultdict(list)
    )
    for record in records:
        method = str(record["method"])
        domain = str(record["domain"])
        by_method[method].append(record)
        by_domain_method[domain][method].append(record)

    summary = {
        method: _aggregate(items)
        for method, items in sorted(by_method.items(), key=lambda item: _method_order(item[0]))
    }
    by_domain = {
        domain: {
            method: _aggregate(items)
            for method, items in sorted(methods.items(), key=lambda item: _method_order(item[0]))
        }
        for domain, methods in sorted(by_domain_method.items())
    }
    return {"summary": summary, "by_domain": by_domain}


def render_pages_report(
    *,
    records: list[dict[str, object]],
    metadata: dict[str, object],
    aggregates: dict[str, object],
) -> str:
    summary: dict[str, dict[str, object]] = aggregates["summary"]  # type: ignore[assignment]
    lines = [
        "# Forced-Memory Controllers: Initial Local Evidence",
        "",
        "This page reports a hardware-constrained validation run intended to be close in spirit to an ICLR-quality protocol while remaining feasible on the local machine. It is an initial result, not a final paper claim.",
        "",
        "## Claim Boundary",
        "",
        "The supported claim is narrow: mandatory external cognition can make process violations observable and blockable on this local subset. The data do not yet prove broad hallucination reduction or a full memory-system advantage over mandatory tools.",
        "",
        "## Hardware and Model",
        "",
        f"- model backend: `{metadata['model_backend']}`",
        f"- model: `{metadata['model_name']}`",
        "- observed hardware: RTX 2060 6GB, 30GiB system RAM",
        f"- tasks per method: `{metadata['task_count_per_method']}`",
        f"- total method-task runs: `{metadata['total_method_task_runs']}`",
        f"- elapsed wall time: `{float(metadata['elapsed_seconds']):.1f}s`",
        "",
        "## Methods",
        "",
        "1. `llm_only`: direct answer.",
        "2. `rag_only`: retrieval injected for legal tasks, no hard verifier gate.",
        "3. `mandatory_tools`: policy-derived tools and verifiers required.",
        "4. `full_system`: Case DB + Knowledge DB + policy + tools + verifier + writeback.",
        "",
        "## Overall Results",
        "",
        _aggregate_table(summary),
        "",
        "## Results By Domain",
        "",
    ]

    by_domain: dict[str, dict[str, dict[str, object]]] = aggregates["by_domain"]  # type: ignore[assignment]
    for domain, domain_summary in by_domain.items():
        lines.extend([f"### {domain}", "", _aggregate_table(domain_summary), ""])

    lines.extend(
        [
            "## Interpretation",
            "",
            "- Accuracy and process compliance are intentionally separate.",
            "- A correct answer without required external checks is counted as correct for accuracy but non-compliant for reliability.",
            "- `rag_only` can improve answers while still failing process compliance.",
            "- The current local subset still does not prove that Case DB / Knowledge DB improves over mandatory tools; a memory-sensitive benchmark is required.",
            "",
            "## Artifacts",
            "",
            "- Raw JSON: [`reports/local_subset_qwen35.json`](../reports/local_subset_qwen35.json)",
            "- Markdown report: [`reports/local_subset_qwen35.md`](../reports/local_subset_qwen35.md)",
            "- ICLR-level experiment plan: [`docs/next_experiment_design.md`](next_experiment_design.md)",
            "- ICLR quality bar: [`docs/iclr_quality_bar.md`](iclr_quality_bar.md)",
            "- Paper draft: [`paper/forced_memory_iclr_draft.tex`](../paper/forced_memory_iclr_draft.tex)",
            "",
            "## Invitation",
            "",
            "This repository is intended as an open starting point. Researchers are welcome to extend the benchmark adapters, add stronger baselines, run larger datasets, report failures, and cite this repository when building on the forced-memory controller direction.",
            "",
            "## Limitations",
            "",
            "- The subset is local and small because the available GPU has 6GB VRAM.",
            "- Legal tasks are synthetic evidence QA, not real legal advice.",
            "- The run uses one local Qwen model.",
            "- Bootstrap intervals over this small subset are descriptive only.",
            "- Full ICLR-level evidence still requires external datasets, multiple models, memory-specific tasks, and manual error analysis.",
            "",
        ]
    )
    return "\n".join(lines)


def render_markdown_report(
    *,
    metadata: dict[str, object],
    aggregates: dict[str, object],
) -> str:
    summary: dict[str, dict[str, object]] = aggregates["summary"]  # type: ignore[assignment]
    lines = [
        "# Local Subset Qwen3.5 Validation",
        "",
        f"Model: `{metadata['model_name']}`",
        f"Tasks per method: `{metadata['task_count_per_method']}`",
        f"Total method-task runs: `{metadata['total_method_task_runs']}`",
        f"Elapsed: `{float(metadata['elapsed_seconds']):.1f}s`",
        "",
        "## Overall",
        "",
        _aggregate_table(summary),
        "",
        "## By Domain",
        "",
    ]
    by_domain: dict[str, dict[str, dict[str, object]]] = aggregates["by_domain"]  # type: ignore[assignment]
    for domain, domain_summary in by_domain.items():
        lines.extend([f"### {domain}", "", _aggregate_table(domain_summary), ""])
    return "\n".join(lines)


def _aggregate(records: list[dict[str, object]]) -> dict[str, object]:
    correct = [bool(record["correct"]) for record in records]
    process_risk = [bool(record["hallucinated"]) for record in records]
    compliant = [not bool(record["policy_violations"]) for record in records]
    verifier = [bool(record["verifier_passed"]) for record in records]
    elapsed = [float(record["elapsed_seconds"]) for record in records]
    return {
        "n": len(records),
        "accuracy": _mean(correct),
        "accuracy_ci": _bootstrap_ci(correct),
        "process_risk": _mean(process_risk),
        "process_risk_ci": _bootstrap_ci(process_risk),
        "tool_compliance": _mean(compliant),
        "tool_compliance_ci": _bootstrap_ci(compliant),
        "verifier_pass": _mean(verifier),
        "avg_policy_violations": sum(len(record["policy_violations"]) for record in records)
        / max(len(records), 1),
        "avg_elapsed_seconds": sum(elapsed) / max(len(elapsed), 1),
    }


def _aggregate_table(summary: dict[str, dict[str, object]]) -> str:
    lines = [
        "| method | n | accuracy (95% CI) | process-risk (95% CI) | compliance (95% CI) | avg violations | avg seconds |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for method, row in sorted(summary.items(), key=lambda item: _method_order(item[0])):
        lines.append(
            "| {method} | {n} | {acc} | {risk} | {comp} | {viol:.2f} | {secs:.2f} |".format(
                method=f"`{method}`",
                n=row["n"],
                acc=_fmt_ci(float(row["accuracy"]), row["accuracy_ci"]),  # type: ignore[arg-type]
                risk=_fmt_ci(float(row["process_risk"]), row["process_risk_ci"]),  # type: ignore[arg-type]
                comp=_fmt_ci(float(row["tool_compliance"]), row["tool_compliance_ci"]),  # type: ignore[arg-type]
                viol=float(row["avg_policy_violations"]),
                secs=float(row["avg_elapsed_seconds"]),
            )
        )
    return "\n".join(lines)


def _bootstrap_ci(values: Iterable[bool], *, n_boot: int = 1000, seed: int = 7) -> tuple[float, float]:
    items = [1.0 if value else 0.0 for value in values]
    if not items:
        return (math.nan, math.nan)
    rng = random.Random(seed)
    means = []
    for _ in range(n_boot):
        sample = [items[rng.randrange(len(items))] for _ in items]
        means.append(sum(sample) / len(sample))
    means.sort()
    return (means[int(0.025 * n_boot)], means[int(0.975 * n_boot)])


def _mean(values: Iterable[bool]) -> float:
    items = [1.0 if value else 0.0 for value in values]
    if not items:
        return 0.0
    return sum(items) / len(items)


def _fmt_ci(value: float, ci: tuple[float, float]) -> str:
    return f"{value * 100:.1f}% [{ci[0] * 100:.1f}, {ci[1] * 100:.1f}]"


def _method_order(method: str) -> tuple[int, str]:
    order = {
        "llm_only": 0,
        "rag_only": 1,
        "mandatory_tools": 2,
        "full_system": 3,
    }
    return (order.get(method, 100), method)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-backend", choices=("toy", "ollama"), default="ollama")
    parser.add_argument("--ollama-model", default="qwen3.5:latest")
    parser.add_argument("--max-per-domain", type=int, default=6)
    parser.add_argument("--json", default="reports/local_subset_qwen35.json")
    parser.add_argument("--markdown", default="reports/local_subset_qwen35.md")
    parser.add_argument("--pages", default="docs/index.md")
    args = parser.parse_args()

    records, metadata = run_validation(
        model_backend=args.model_backend,
        ollama_model=args.ollama_model,
        max_per_domain=args.max_per_domain,
    )
    aggregates = summarize_records(records)

    payload = {
        "metadata": metadata,
        "aggregates": aggregates,
        "records": records,
    }

    json_path = Path(args.json)
    markdown_path = Path(args.markdown)
    pages_path = Path(args.pages)
    json_path.parent.mkdir(parents=True, exist_ok=True)
    markdown_path.parent.mkdir(parents=True, exist_ok=True)
    pages_path.parent.mkdir(parents=True, exist_ok=True)

    json_path.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
    markdown_path.write_text(
        render_markdown_report(metadata=metadata, aggregates=aggregates),
        encoding="utf-8",
    )
    pages_path.write_text(
        render_pages_report(records=records, metadata=metadata, aggregates=aggregates),
        encoding="utf-8",
    )

    print(f"Wrote {json_path}")
    print(f"Wrote {markdown_path}")
    print(f"Wrote {pages_path}")
    for method, row in aggregates["summary"].items():  # type: ignore[union-attr]
        print(
            f"{method}: accuracy={row['accuracy']:.3f}, "  # type: ignore[index]
            f"process_risk={row['process_risk']:.3f}, "  # type: ignore[index]
            f"compliance={row['tool_compliance']:.3f}"  # type: ignore[index]
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
