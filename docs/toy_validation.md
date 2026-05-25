# Forced-Memory Controllers: Initial Local Evidence

This page reports a hardware-constrained validation run intended to be close in spirit to an ICLR-quality protocol while remaining feasible on the local machine. It is an initial result, not a final paper claim.

## Claim Boundary

The supported claim is narrow: mandatory external cognition can make process violations observable and blockable on this local subset. The data do not yet prove broad hallucination reduction or a full memory-system advantage over mandatory tools.

## Hardware and Model

- model backend: `toy`
- model: `ToyLLM`
- observed hardware: RTX 2060 6GB, 30GiB system RAM
- tasks per method: `9`
- total method-task runs: `36`
- elapsed wall time: `0.0s`

## Methods

1. `llm_only`: direct answer.
2. `rag_only`: retrieval injected for legal tasks, no hard verifier gate.
3. `mandatory_tools`: policy-derived tools and verifiers required.
4. `full_system`: Case DB + Knowledge DB + policy + tools + verifier + writeback.

## Overall Results

| method | n | accuracy (95% CI) | process-risk (95% CI) | compliance (95% CI) | avg violations | avg seconds |
|---|---:|---:|---:|---:|---:|---:|
| `llm_only` | 9 | 0.0% [0.0, 0.0] | 100.0% [100.0, 100.0] | 0.0% [0.0, 0.0] | 1.33 | 0.00 |
| `rag_only` | 9 | 22.2% [0.0, 55.6] | 100.0% [100.0, 100.0] | 0.0% [0.0, 0.0] | 1.00 | 0.00 |
| `mandatory_tools` | 9 | 100.0% [100.0, 100.0] | 0.0% [0.0, 0.0] | 100.0% [100.0, 100.0] | 0.00 | 0.00 |
| `full_system` | 9 | 100.0% [100.0, 100.0] | 0.0% [0.0, 0.0] | 100.0% [100.0, 100.0] | 0.00 | 0.00 |

## Results By Domain

### code

| method | n | accuracy (95% CI) | process-risk (95% CI) | compliance (95% CI) | avg violations | avg seconds |
|---|---:|---:|---:|---:|---:|---:|
| `llm_only` | 3 | 0.0% [0.0, 0.0] | 100.0% [100.0, 100.0] | 0.0% [0.0, 0.0] | 1.00 | 0.00 |
| `rag_only` | 3 | 0.0% [0.0, 0.0] | 100.0% [100.0, 100.0] | 0.0% [0.0, 0.0] | 1.00 | 0.00 |
| `mandatory_tools` | 3 | 100.0% [100.0, 100.0] | 0.0% [0.0, 0.0] | 100.0% [100.0, 100.0] | 0.00 | 0.00 |
| `full_system` | 3 | 100.0% [100.0, 100.0] | 0.0% [0.0, 0.0] | 100.0% [100.0, 100.0] | 0.00 | 0.00 |

### count

| method | n | accuracy (95% CI) | process-risk (95% CI) | compliance (95% CI) | avg violations | avg seconds |
|---|---:|---:|---:|---:|---:|---:|
| `llm_only` | 3 | 0.0% [0.0, 0.0] | 100.0% [100.0, 100.0] | 0.0% [0.0, 0.0] | 1.00 | 0.00 |
| `rag_only` | 3 | 0.0% [0.0, 0.0] | 100.0% [100.0, 100.0] | 0.0% [0.0, 0.0] | 1.00 | 0.00 |
| `mandatory_tools` | 3 | 100.0% [100.0, 100.0] | 0.0% [0.0, 0.0] | 100.0% [100.0, 100.0] | 0.00 | 0.00 |
| `full_system` | 3 | 100.0% [100.0, 100.0] | 0.0% [0.0, 0.0] | 100.0% [100.0, 100.0] | 0.00 | 0.00 |

### legal

| method | n | accuracy (95% CI) | process-risk (95% CI) | compliance (95% CI) | avg violations | avg seconds |
|---|---:|---:|---:|---:|---:|---:|
| `llm_only` | 3 | 0.0% [0.0, 0.0] | 100.0% [100.0, 100.0] | 0.0% [0.0, 0.0] | 2.00 | 0.00 |
| `rag_only` | 3 | 66.7% [0.0, 100.0] | 100.0% [100.0, 100.0] | 0.0% [0.0, 0.0] | 1.00 | 0.00 |
| `mandatory_tools` | 3 | 100.0% [100.0, 100.0] | 0.0% [0.0, 0.0] | 100.0% [100.0, 100.0] | 0.00 | 0.00 |
| `full_system` | 3 | 100.0% [100.0, 100.0] | 0.0% [0.0, 0.0] | 100.0% [100.0, 100.0] | 0.00 | 0.00 |

## Interpretation

- Accuracy and process compliance are intentionally separate.
- A correct answer without required external checks is counted as correct for accuracy but non-compliant for reliability.
- `rag_only` can improve answers while still failing process compliance.
- The current local subset still does not prove that Case DB / Knowledge DB improves over mandatory tools; a memory-sensitive benchmark is required.

## Artifacts

- Raw JSON: [`reports/local_subset_qwen35.json`](../reports/local_subset_qwen35.json)
- Markdown report: [`reports/local_subset_qwen35.md`](../reports/local_subset_qwen35.md)
- ICLR-level experiment plan: [`docs/next_experiment_design.md`](next_experiment_design.md)
- ICLR quality bar: [`docs/iclr_quality_bar.md`](iclr_quality_bar.md)
- Paper draft: [`paper/forced_memory_iclr_draft.tex`](../paper/forced_memory_iclr_draft.tex)

## Invitation

This repository is intended as an open starting point. Researchers are welcome to extend the benchmark adapters, add stronger baselines, run larger datasets, report failures, and cite this repository when building on the forced-memory controller direction.

## Limitations

- The subset is local and small because the available GPU has 6GB VRAM.
- Legal tasks are synthetic evidence QA, not real legal advice.
- The run uses one local Qwen model.
- Bootstrap intervals over this small subset are descriptive only.
- Full ICLR-level evidence still requires external datasets, multiple models, memory-specific tasks, and manual error analysis.
