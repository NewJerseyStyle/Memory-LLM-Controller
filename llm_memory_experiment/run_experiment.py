"""CLI entry point for the four-method comparison."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .data import HF_DATASET_REFERENCES, get_tasks
from .metrics import render_markdown, summarize, summarize_by_domain
from .ollama_model import OllamaLLM
from .pipelines import Method, ToyLLM, result_to_dict, run_method
from .policy import PolicyEngine
from .retrieval import CaseDB, EvidenceRetriever, KnowledgeDB


def run_experiment(
    domains: list[str] | None = None,
    *,
    model_backend: str = "toy",
    ollama_model: str = "qwen3.5:latest",
    max_tasks_per_domain: int | None = None,
):
    tasks = get_tasks(domains)
    if max_tasks_per_domain is not None:
        counts: dict[str, int] = {}
        filtered = []
        for task in tasks:
            seen = counts.get(task.domain, 0)
            if seen < max_tasks_per_domain:
                filtered.append(task)
                counts[task.domain] = seen + 1
        tasks = tuple(filtered)

    if model_backend == "toy":
        model = ToyLLM()
        model_name = "ToyLLM"
    elif model_backend == "ollama":
        model = OllamaLLM(model_name=ollama_model)
        model_name = ollama_model
    else:
        raise ValueError(f"Unsupported model backend: {model_backend}")

    retriever = EvidenceRetriever()
    policy = PolicyEngine()
    case_db = CaseDB()
    knowledge_db = KnowledgeDB.seeded()

    results = []
    for method in Method:
        for task in tasks:
            results.append(
                run_method(
                    method,
                    task,
                    model=model,
                    retriever=retriever,
                    policy=policy,
                    case_db=case_db,
                    knowledge_db=knowledge_db,
                )
            )
    return results, {
        "model_backend": model_backend,
        "model_name": model_name,
        "task_count": len(tasks),
        "domains": sorted({task.domain for task in tasks}),
        "max_tasks_per_domain": max_tasks_per_domain,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--domain",
        action="append",
        choices=("count", "legal", "code"),
        help="Optional domain filter. Can be passed more than once.",
    )
    parser.add_argument(
        "--model-backend",
        choices=("toy", "ollama"),
        default="toy",
        help="Model backend to evaluate.",
    )
    parser.add_argument(
        "--ollama-model",
        default="qwen3.5:latest",
        help="Ollama model name when --model-backend=ollama.",
    )
    parser.add_argument(
        "--max-tasks-per-domain",
        type=int,
        help="Optional cap for slow real-model pilot runs.",
    )
    parser.add_argument(
        "--json",
        default="reports/comparison.json",
        help="Path for machine-readable results.",
    )
    parser.add_argument(
        "--markdown",
        default="reports/comparison.md",
        help="Path for markdown summary report.",
    )
    args = parser.parse_args()

    results, metadata = run_experiment(
        args.domain,
        model_backend=args.model_backend,
        ollama_model=args.ollama_model,
        max_tasks_per_domain=args.max_tasks_per_domain,
    )
    rows = summarize(results)
    domain_rows = summarize_by_domain(results)

    json_path = Path(args.json)
    md_path = Path(args.markdown)
    json_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.parent.mkdir(parents=True, exist_ok=True)

    payload = {
        "summary": [row.__dict__ for row in rows],
        "metadata": metadata,
        "by_domain": {
            domain: [row.__dict__ for row in domain_summary]
            for domain, domain_summary in domain_rows.items()
        },
        "results": [result_to_dict(result) for result in results],
        "hf_dataset_references": list(HF_DATASET_REFERENCES),
    }
    json_path.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
    md_path.write_text(
        render_markdown(
            rows,
            domain_rows,
            dataset_references=HF_DATASET_REFERENCES,
            metadata=metadata,
        ),
        encoding="utf-8",
    )

    print(f"Wrote {json_path}")
    print(f"Wrote {md_path}")
    print()
    for row in rows:
        print(
            f"{row.method}: accuracy={row.accuracy:.3f}, "
            f"hallucination_rate={row.hallucination_rate:.3f}, "
            f"tool_compliance={row.tool_compliance_rate:.3f}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
