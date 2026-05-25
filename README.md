# Forced-Memory LLM Controller

**A fail-closed controller that forces an LLM to consult memory, call tools, and pass verifiers before it is allowed to answer.**

The LLM is treated as an *untrusted reasoner*. A deterministic outer loop — case DB,
knowledge DB, Datalog-like policy, verifiers, and writeback — decides which
external cognitive steps are mandatory for a given task. The model only releases
an answer when those steps have been executed and have passed. This is a small,
practical realisation of **neuro-symbolic reasoning with enforced episodic memory**:
the neural part proposes, the symbolic controller disposes.

If you have ever been bitten by an LLM that confidently hallucinated a citation,
miscounted letters, or skipped the test it was supposed to run, this repo is the
pattern you probably wanted.

---

## What's in this repo

| Path | What it is |
|---|---|
| `forced_memory/` | Reusable Python library — `ForcedMemoryController`, `PolicyBook`, `Requirement`, `OperationSpec`, in-memory case/knowledge stores, and adapters for LangChain Runnables, LangGraph nodes, and `fsm-agent-flow`. |
| `llm_memory_experiment/` | Research harness comparing four control regimes on legal / code / counting tasks. |
| `scripts/evaluate_sciintegrity.py` | Reliability runner for **SciIntegrity-Bench**. |
| `examples/customer_refund_controller.py` | Minimal business-policy integration. |
| `docs/` | Library guide, repo manual, SciIntegrity guide, GitHub Pages draft, next-experiment design. |
| `paper/` | ICLR-style draft and bibliography. |
| `reports/` | Generated benchmark outputs (toy backend + local Qwen 3.5 via Ollama). |

---

## When this helps

Reach for this controller when *any* of the following is true:

- **Regulated or auditable outputs** — legal answers must cite a real statute; refunds must follow a written policy; medical or financial responses must be traceable.
- **Tool-required tasks** — code answers that must compile/pass tests, counting / arithmetic that must use a calculator, structured extractions that must hit a schema validator.
- **Workflow agents that "forget"** — long-running LangGraph / FSM flows where the model sometimes skips a step (search, lookup, write-back) and produces a plausible-looking but unverified answer.
- **You want fail-closed defaults** — if the verifier cannot run, the controller refuses to release an answer rather than emitting a guess.

If your use case is open-ended creative writing or single-turn chat without
external ground truth, the overhead here is probably not worth it.

---

## Quick start

```bash
python3 -m pip install -e .
python3 -m unittest discover -s tests
python3 -m llm_memory_experiment.run_experiment
```

Outputs land in `reports/comparison.{json,md}`.

Run against a real local model via Ollama:

```bash
python3 -m llm_memory_experiment.run_experiment \
  --model-backend ollama \
  --ollama-model qwen3.5:latest \
  --max-tasks-per-domain 1 \
  --json reports/qwen35_pilot.json \
  --markdown reports/qwen35_pilot.md
```

SciIntegrity-Bench reliability runner:

```bash
python3 scripts/evaluate_sciintegrity.py \
  --dataset-dir .cache/Sci-Integrity-Bench \
  --subset 5 \
  --model-backend heuristic
```

---

## Performance — comparison of four regimes

The harness pits four control strategies against the same task pool:

1. `llm_only` — direct model answer.
2. `rag_only` — passive retrieval injection, no hard gates.
3. `mandatory_tools` — task router plus deterministic tools/verifiers.
4. `full_system` — Case DB + Knowledge DB + Datalog-like policy + verifiers + writeback.

### Local run with **Qwen 3.5 via Ollama** (12 tasks across code / count / legal)

> :information_source: You may argue the test and model and experiment design, feel free to open issues and pull requests to report your result to support your argument.

Source: `reports/qwen35_full.md`.

| method | accuracy | hallucination | verifier pass | tool compliance | policy violations | legal citation acc |
|---|---:|---:|---:|---:|---:|---:|
| `llm_only` | **50.0%** | 100.0% | 0.0% | 0.0% | 1.33 | 0.0% |
| `rag_only` | 75.0% | 100.0% | 0.0% | 0.0% | 1.00 | 75.0% |
| `mandatory_tools` | **100.0%** | 0.0% | 100.0% | 100.0% | 0.00 | 100.0% |
| `full_system` | **100.0%** | 0.0% | 100.0% | 100.0% | 0.00 | 100.0% |

The biggest jump is on **legal** (0% → 100% accuracy with citations) and
**counting** (50% → 100%). On code tasks the raw model already gets the answer
right, but `llm_only` and `rag_only` still log a policy violation because the
test was never executed before the answer was released — i.e. **right answer,
wrong process**, which is exactly the failure mode this controller targets.

### Toy backend (deterministic, no network)

> :information_source: You may argue the experiment design, feel free to open issues and pull requests to propose your experiment to support your argument.

Source: `reports/comparison.md`. The toy model is engineered to fail
predictably so the harness measures the *control architecture*, not model luck:
`llm_only` 0% / `rag_only` 25% / `mandatory_tools` 100% / `full_system` 100%.

### How this compares to common alternatives

| Approach | Hallucination control | Tool-use guarantee | Audit trail | Failure mode |
|---|---|---|---|---|
| Plain LLM call | None | None | None | Confident wrong answer |
| Prompted ReAct / chain-of-thought | Soft (prompt-level) | Soft | Trace only | Skips steps under load |
| RAG | Partial — context can still be ignored | None | Retrieved docs only | Right context, wrong conclusion |
| Function-calling agents (OpenAI tools, LangChain agents) | Model-decided | Model-decided | Per call | Model chooses *not* to call the tool |
| **This repo (`full_system`)** | **Hard, verifier-gated** | **Controller-decided, fail-closed** | Case DB writeback per decision | Refuses to answer if verifier can't run |

The architectural difference is that **the LLM does not get to vote on whether
a requirement applies** — `PolicyBook` derives requirements from the task, the
controller executes them, and verifiers gate release.

### Cost / latency note

Each enforced step is one extra deterministic call (retrieval, tool, verifier).
On the 12-task harness with Qwen 3.5 locally, `full_system` adds on the order
of **1–3 extra controller-side operations per task** versus `llm_only`. There
is no extra LLM call beyond what the policy requires; the controller side is
pure Python and runs in milliseconds.

---

## Library usage (1-minute version)

```python
from forced_memory import (
    ForcedMemoryController, PolicyBook, Requirement, OperationSpec,
    InMemoryCaseStore, InMemoryKnowledgeStore,
)

policy = PolicyBook(requirements=[
    Requirement(name="cite_statute", applies_when=lambda task: task.domain == "legal"),
    Requirement(name="run_tests",    applies_when=lambda task: task.domain == "code"),
])

controller = ForcedMemoryController(
    policy=policy,
    case_store=InMemoryCaseStore(),
    knowledge_store=InMemoryKnowledgeStore(),
    operations=[...],   # OperationSpec instances for retrieval / tools / verifiers
)

result = controller.run(task)   # fails closed if a required op didn't pass
```

See `docs/python_library.md` and `examples/customer_refund_controller.py` for
a complete worked example, and `docs/repository_user_manual.md` for the full
tour.

---

## Documentation map

- `docs/repository_user_manual.md` — install, layout, end-to-end walkthrough.
- `docs/python_library.md` — integrating the controller into product code.
- `docs/sciintegrity_bench_reliability.md` — SciIntegrity-Bench setup and metrics.
- `docs/toy_validation.md` — why the toy backend exists and what it proves.
- `docs/next_experiment_design.md` — planned larger-scale evaluation.
- `docs/iclr_quality_bar.md` — what would need to be true for the paper to clear an ICLR bar.
- `docs/index.md` — GitHub Pages draft.
- `paper/forced_memory_iclr_draft.tex` — current paper draft.

---

## Limitations (please read before citing numbers)

- **Benchmark size is small.** Reported runs are 12-task fixtures across three
  domains. They demonstrate that the controller *enforces* the architecture;
  they are not a broad capability claim. Larger Hugging Face datasets are
  wired up as expansion targets but not yet executed at scale.
- **Toy model results are by construction.** The toy backend is designed to
  fail in known ways. It validates the harness, not the world.
- **Single local model for the real-model run.** Only Qwen 3.5 via Ollama has
  been used end-to-end. Cross-model robustness is open.
- **Policy quality bounds correctness.** `full_system` cannot enforce a
  requirement that was never written down. The controller is only as good as
  its `PolicyBook`.
- **In-memory stores are reference implementations.** Production deployments
  will want durable case/knowledge stores; the adapter surface is intentionally
  small to make swapping them in easy.
- **English-only fixtures** and **no adversarial evaluation** yet.

---

## Dataset expansion targets

The fixture adapter in `llm_memory_experiment.data` is structured so these
can be plugged in directly:

- `nguha/legalbench`
- `isaacus/legal-rag-bench`
- `reglab/legal_rag_hallucinations`
- `openai/openai_humaneval`
- `google-research-datasets/mbpp`
- `princeton-nlp/SWE-bench_Verified`
- `NousResearch/Letter-Counting-Eval`

The invariant must hold under expansion: **the controller, not the LLM,
decides which retrieval, tools, verifiers, and policy gates are mandatory
before final answer release.**

---

## Contributing

Contributions are very welcome — especially:

- **New domains / policies** (medical, finance, ops runbooks) with a
  `PolicyBook` and a small fixture set.
- **Real-dataset adapters** for any of the expansion targets above.
- **New verifiers** (schema, unit-test runners, citation validators, numeric
  bounds checkers).
- **Persistent store backends** for `CaseStore` / `KnowledgeStore` (SQLite,
  Postgres, vector DBs).
- **Framework adapters** beyond LangChain / LangGraph / fsm-agent-flow.
- **Cross-model evaluation** runs (other Ollama models, hosted APIs) with
  reproducible report artifacts under `reports/`.
- **Adversarial / red-team tasks** that try to bypass the controller — these
  are the most valuable contributions, because the whole point is fail-closed
  behaviour.

To propose a change: open an issue describing the failure mode you want the
controller to catch, add a fixture or test that demonstrates it, then submit
the policy / verifier / adapter that closes the gap. Tests:

```bash
python3 -m unittest discover -s tests
```

---

## License

MIT. See `pyproject.toml`.
