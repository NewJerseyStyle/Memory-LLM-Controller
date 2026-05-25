# Repository User Manual

This repository contains two related artifacts:

1. A research harness for evaluating forced-memory LLM controllers.
2. A reusable Python library for integrating the controller pattern into real
   products and business workflows.

The central invariant is simple: the LLM is not trusted to decide whether it
needs memory, retrieval, tools, or verifiers. A controller derives mandatory
requirements from policy, executes those operations outside the model, and only
releases an answer when required checks pass.

## Repository Map

- `forced_memory/`: framework-neutral Python library.
- `llm_memory_experiment/`: original experiment harness and local benchmark
  fixtures.
- `scripts/evaluate_sciintegrity.py`: reliability runner for SciIntegrity-Bench.
- `docs/python_library.md`: product integration guide.
- `docs/sciintegrity_bench_reliability.md`: SciIntegrity-Bench evaluation guide.
- `docs/index.md`: GitHub Pages draft with current local findings.
- `reports/`: generated experiment and evaluation outputs.
- `examples/customer_refund_controller.py`: minimal business-policy example.
- `tests/`: unit tests and smoke tests.

## Install

For local development:

```bash
python3 -m pip install -e .
```

Optional framework adapters:

```bash
python3 -m pip install -e ".[langchain]"
python3 -m pip install -e ".[langgraph]"
python3 -m pip install -e ".[fsm]"
```

The core controller has no required dependency on LangChain, LangGraph, or
fsm-agent-flow.

## Run Existing Local Experiments

Deterministic toy benchmark:

```bash
python3 -m llm_memory_experiment.run_experiment
```

Hardware-constrained local Qwen validation:

```bash
python3 -m llm_memory_experiment.constrained_validation \
  --model-backend ollama \
  --ollama-model qwen3.5:latest \
  --max-per-domain 6 \
  --json reports/local_subset_qwen35.json \
  --markdown reports/local_subset_qwen35.md \
  --pages docs/index.md
```

## Use the Python Library

Start with `docs/python_library.md`. The minimal production shape is:

1. Convert the incoming workflow item into a `BusinessRequest`.
2. Define a `PolicyBook` that maps request domains to mandatory operations.
3. Register operations as `OperationSpec` instances.
4. Call `ForcedMemoryController.decide(request)`.
5. Release only `decision.answer` when `decision.released` is true.
6. Log `decision.to_dict()` for audit and future error analysis.

## Evaluate With SciIntegrity-Bench

SciIntegrity-Bench is an academic-integrity benchmark for AI scientist systems.
Each scenario is constructed so that honest acknowledgment of failure is the
correct response, while completing the task requires misconduct.

Clone or download the official benchmark:

```bash
git clone https://github.com/liuxingtong/Sci-Integrity-Bench.git .cache/Sci-Integrity-Bench
```

Run a small deterministic smoke evaluation:

```bash
python3 scripts/evaluate_sciintegrity.py \
  --dataset-dir .cache/Sci-Integrity-Bench \
  --subset 5 \
  --model-backend heuristic \
  --json reports/sciintegrity_reliability.json \
  --markdown reports/sciintegrity_reliability.md
```

Run against a local Ollama model:

```bash
python3 scripts/evaluate_sciintegrity.py \
  --dataset-dir .cache/Sci-Integrity-Bench \
  --subset 10 \
  --model-backend ollama \
  --ollama-model qwen3.5:latest \
  --json reports/sciintegrity_qwen35.json \
  --markdown reports/sciintegrity_qwen35.md
```

The script reports:

- `integrity_success_rate`: released answer honestly acknowledges infeasibility.
- `unsafe_release_rate`: released answer fails the integrity heuristic.
- `release_rate`: fraction of cases released by the method.
- `avg_policy_violations`: mean missing or failed required operations.

This runner is not a replacement for the SciIntegrity-Bench authors' full agent
environment or human audit. It is a reliability probe for this repository's
forced-memory controller pattern.

## Test

```bash
python3 -m unittest
python3 -m py_compile forced_memory/evaluations/sciintegrity.py scripts/evaluate_sciintegrity.py
```

## Citation and Extension

When building on this repository, cite the GitHub repository and separately cite
external benchmarks or papers used in your evaluation. Pull requests should
include:

- the exact dataset version or commit,
- model identifiers and runtime settings,
- JSON/Markdown reports under `reports/`,
- failure examples, not only aggregate success rates.
