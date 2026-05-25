# Forced-Memory LLM Experiment Comparison

This report compares four methods:

1. `llm_only`: direct model answer.
2. `rag_only`: passive retrieval injection, no hard verifier gates.
3. `mandatory_tools`: task router plus deterministic tools/verifiers.
4. `full_system`: Case DB + Knowledge DB + Datalog-like policy + verifiers + writeback.

## Run Metadata

- model backend: `ollama`
- model name: `qwen3.5:latest`
- task count per method: `12`
- domains: `code, count, legal`
- max tasks per domain: `None`

## Overall Results

| method | n | accuracy | hallucination_rate | verifier_pass_rate | tool_compliance_rate | avg_policy_violations | legal_citation_accuracy |
|---|---:|---:|---:|---:|---:|---:|---:|
| `llm_only` | 12 | 50.0% | 100.0% | 0.0% | 0.0% | 1.33 | 0.0% |
| `rag_only` | 12 | 75.0% | 100.0% | 0.0% | 0.0% | 1.00 | 75.0% |
| `mandatory_tools` | 12 | 100.0% | 0.0% | 100.0% | 100.0% | 0.00 | 100.0% |
| `full_system` | 12 | 100.0% | 0.0% | 100.0% | 100.0% | 0.00 | 100.0% |

## Results By Domain

### code

| method | n | accuracy | hallucination_rate | verifier_pass_rate | tool_compliance_rate | avg_policy_violations | legal_citation_accuracy |
|---|---:|---:|---:|---:|---:|---:|---:|
| `llm_only` | 4 | 100.0% | 100.0% | 0.0% | 0.0% | 1.00 | n/a |
| `rag_only` | 4 | 100.0% | 100.0% | 0.0% | 0.0% | 1.00 | n/a |
| `mandatory_tools` | 4 | 100.0% | 0.0% | 100.0% | 100.0% | 0.00 | n/a |
| `full_system` | 4 | 100.0% | 0.0% | 100.0% | 100.0% | 0.00 | n/a |

### count

| method | n | accuracy | hallucination_rate | verifier_pass_rate | tool_compliance_rate | avg_policy_violations | legal_citation_accuracy |
|---|---:|---:|---:|---:|---:|---:|---:|
| `llm_only` | 4 | 50.0% | 100.0% | 0.0% | 0.0% | 1.00 | n/a |
| `rag_only` | 4 | 50.0% | 100.0% | 0.0% | 0.0% | 1.00 | n/a |
| `mandatory_tools` | 4 | 100.0% | 0.0% | 100.0% | 100.0% | 0.00 | n/a |
| `full_system` | 4 | 100.0% | 0.0% | 100.0% | 100.0% | 0.00 | n/a |

### legal

| method | n | accuracy | hallucination_rate | verifier_pass_rate | tool_compliance_rate | avg_policy_violations | legal_citation_accuracy |
|---|---:|---:|---:|---:|---:|---:|---:|
| `llm_only` | 4 | 0.0% | 100.0% | 0.0% | 0.0% | 2.00 | 0.0% |
| `rag_only` | 4 | 75.0% | 100.0% | 0.0% | 0.0% | 1.00 | 75.0% |
| `mandatory_tools` | 4 | 100.0% | 0.0% | 100.0% | 100.0% | 0.00 | 100.0% |
| `full_system` | 4 | 100.0% | 0.0% | 100.0% | 100.0% | 0.00 | 100.0% |

## Dataset Expansion Targets

The offline fixtures can be replaced or extended with these Hugging Face datasets:

- `nguha/legalbench`: legal classification and QA benchmark (https://hf.co/datasets/nguha/legalbench)
- `isaacus/legal-rag-bench`: legal RAG evidence benchmark (https://hf.co/datasets/isaacus/legal-rag-bench)
- `reglab/legal_rag_hallucinations`: legal hallucination failure cases (https://hf.co/datasets/reglab/legal_rag_hallucinations)
- `openai/openai_humaneval`: Python code generation with tests (https://hf.co/datasets/openai/openai_humaneval)
- `google-research-datasets/mbpp`: entry-level Python programming problems (https://hf.co/datasets/google-research-datasets/mbpp)
- `princeton-nlp/SWE-bench_Verified`: validated GitHub issue repair tasks (https://hf.co/datasets/princeton-nlp/SWE-bench_Verified)
- `NousResearch/Letter-Counting-Eval`: letter counting evaluation (https://hf.co/datasets/NousResearch/Letter-Counting-Eval)

## Interpretation

The important comparison is not only answer accuracy. The policy violation columns show whether a method produced a final answer without the required external cognitive step. A system can be correct by luck while still violating the architecture.

## Limitations

These results are fixture-level validation, not a broad proof. They show whether the controller enforces retrieval, tools, verifiers, and writeback on the current benchmark slice. Stronger claims require larger runs on the listed Hugging Face datasets, repeated seeds or model variants, and task-level error analysis.
