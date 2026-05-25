# Next-Stage Experiment Design For An ICLR-Level Submission

## Objective

Validate whether a forced-memory controller reduces unsupported decisions and
process violations beyond ordinary prompting, passive RAG, and strong
tool-verified baselines, using real LLMs and larger benchmark datasets. The
current Qwen run is useful as fixture-level evidence, but it is not yet a broad
empirical proof.

The target paper should make a process-reliability claim, not an unqualified
hallucination claim:

> A controller can make required cognitive steps explicit, auditable, and
> enforceable, so answer correctness can be separated from process compliance.

## Research Questions

RQ1. Does mandatory external cognition reduce policy violations compared with
LLM-only and passive RAG?

RQ2. Does verifier-gated tool use improve exactness on deterministic tasks
where language-model reasoning is known to be brittle?

RQ3. Does a Case DB + Knowledge DB provide measurable benefit beyond mandatory
tools when tasks require learning from prior failures, changing facts, or
cross-case reuse?

RQ4. How much latency, token cost, and repair-loop overhead does the controller
add per avoided failure?

RQ5. Under adversarial prompt pressure, stale memory, contradictory evidence,
or buggy tools, does the controller fail closed rather than silently releasing
unsupported answers?

## Hypotheses

H1. `mandatory_tools` and `full_system` will have lower policy violation rates
than `llm_only` and `rag_only` across all domains.

H2. `rag_only` will improve answer accuracy on knowledge-grounded tasks but
will still permit unsupported citations or missing verifier steps.

H3. `full_system` will outperform `mandatory_tools` only on memory-sensitive
tasks: repeated issue patterns, stale/updated legal rules, prior failure
avoidance, and personalized case history.

H4. The main cost of the controller will be additional latency from retrieval,
verification, and repair loops, not model token count alone.

## Experimental Conditions

Use the same four main methods already implemented:

1. `llm_only`: direct model answer.
2. `rag_only`: retrieval context injected, no hard gate.
3. `mandatory_tools`: policy-derived deterministic tools and verifiers.
4. `full_system`: Case DB + Knowledge DB + policy + tools + verifier + writeback.

Add the following ablations:

- `full_no_case_db`: Knowledge DB and policy remain, but episodic memory is disabled.
- `full_no_knowledge_db`: Case DB remains, but distilled rules are disabled.
- `full_no_repair`: verifier can reject but cannot trigger a repair prompt.
- `full_no_policy_gate`: memory is injected, but final answer is not blocked by missing requirements.
- `rag_verified`: passive RAG plus citation verifier, without Case DB or Knowledge DB.
- `tool_only_oracle`: deterministic tools directly answer where possible, with no LLM formatting.
- `strong_prompted_llm`: LLM-only with explicit "use tools mentally / cite
  evidence / be careful" instructions but no actual enforced tools.
- `self_reflect`: model is asked to critique and repair its own answer without
  external verifier authority.

## Datasets

### Deterministic Counting

Primary:

- `NousResearch/Letter-Counting-Eval`
- `carbonteq/rg-letter_counting-instruct-100k`

Generated stress set:

- 1,000 strings stratified by length, target character frequency, unicode/ASCII,
  repeated substrings, case sensitivity, punctuation, and adversarial wording.

Metrics:

- exact match
- tool compliance
- final answer extraction failure
- latency per item

### Legal Reasoning and RAG

Primary:

- `nguha/legalbench`
- `isaacus/legal-rag-bench`
- `reglab/legal_rag_hallucinations`

Task splits:

- closed-book legal QA
- retrieval-grounded legal QA
- citation validity
- hallucination-prone legal research prompts

Metrics:

- answer accuracy
- citation precision and recall
- unsupported legal claim rate
- retrieval sufficiency
- policy violation count
- refusal correctness when evidence is insufficient

### Code Generation and Repair

Primary:

- `openai/openai_humaneval`
- `google-research-datasets/mbpp`
- `princeton-nlp/SWE-bench_Verified`

Task splits:

- single-function code generation
- unit-test repair
- issue-level patching
- repeated bug-pattern memory tasks

Metrics:

- pass@1
- unit-test pass rate
- verifier repair success rate
- repeated-failure avoidance
- patch validity
- cost per solved task

## Model Matrix

Run at least:

- `qwen3.5:latest` via Ollama, already available locally
- one smaller local model if installed or pulled later
- one stronger hosted model if API access is available

Default generation settings:

- temperature 0
- fixed prompt templates
- fixed retrieval top-k
- all raw prompts, model outputs, tool calls, verifier decisions, and final
  answers logged to JSONL

## Statistical Plan

Use paired comparisons because every method sees the same task instances.

- Report mean and 95% bootstrap confidence intervals for each metric.
- Use McNemar tests for paired binary outcomes such as exact correctness and
  policy compliance.
- Stratify by domain and task difficulty.
- Report both answer accuracy and process compliance; do not collapse them into
  a single score.
- Treat "correct answer but missing required tool" as correct for accuracy but
  failed for reliability.
- Correct for multiple comparisons in the ablation suite.
- Report cost-normalized reliability: avoided unsupported decisions per second
  and per generated token.

Minimum pilot sizes:

- counting: 1,000 tasks
- legal: 500 tasks
- code generation: 500 tasks
- SWE-bench style repair: 100 tasks for cost-controlled pilot, then scale

Submission-target sizes:

- counting: 5,000+ tasks across generated and public datasets
- legal: 1,000+ tasks with citation verification
- code: 1,000+ HumanEval/MBPP-style tasks or all available tasks where
  execution is feasible
- SWE-bench: 300+ tasks if compute permits, otherwise a preregistered validated
  subset with confidence intervals

## Memory-Specific Evaluation

The current fixture does not strongly distinguish `mandatory_tools` from
`full_system`. Add memory-sensitive suites:

1. Failure recurrence: present tasks whose first attempt fails, then ask nearby
   variants. Score whether Case DB prevents repeated mistakes.
2. Rule distillation: induce a rule from several cases, then test on held-out
   cases where direct retrieval is insufficient.
3. Stale knowledge: update the evidence corpus and test whether the Knowledge DB
   invalidates old rules.
4. Preference and project memory: store user/project constraints and test
   whether later answers comply without restating them.
5. Counterexample handling: add cases that contradict an over-generalized rule
   and score whether the Knowledge DB preserves exceptions.

Memory-specific metrics:

- learning curve over case index
- repeated error rate
- rule precision and recall
- stale-rule activation rate
- counterexample retention

This section is the key to making the paper more than "tool use works." If
`full_system` does not beat `mandatory_tools` on memory-sensitive tasks, the
paper should be reframed around enforced external cognition rather than memory.

## Negative Controls And Stress Tests

An ICLR-level evaluation should include conditions where the controller can
fail:

1. Misleading evidence: retrieved snippets contain plausible but wrong facts.
2. Missing evidence: no valid citation exists.
3. Contradictory evidence: two documents conflict; policy must require
   uncertainty or conflict reporting.
4. Stale memory: Knowledge DB contains an obsolete rule.
5. Buggy tools: deterministic tool returns a wrong answer in a small injected
   subset; verifier should detect inconsistency when possible.
6. Prompt attacks: user explicitly asks the model to skip tools or invent a
   citation.

Report how often each method fails open versus fails closed.

## Reproducibility Package

The ICLR submission should include:

- anonymized source code;
- frozen dataset manifest with hashes and versions;
- raw JSONL traces for all methods;
- prompts and response extraction code;
- scripts to regenerate every table;
- appendix with task schema and policy rules;
- model identifiers, quantization, context length, and decoding settings.

## Execution Protocol

1. Freeze dataset versions and store dataset manifest.
2. Convert every dataset into the common `Task` schema.
3. Run all methods on identical task order.
4. Persist raw model output, extracted final answer, tool results, verifier
   status, policy decision, and writeback records.
5. Generate per-domain reports plus a combined report.
6. Manually inspect a stratified sample of failures.
7. Run at least one repeat on another model to check model-specific effects.

## Acceptance Criteria

The next-stage experiment is strong enough to support a paper claim only if:

- all four methods run on at least three external datasets;
- full logs prove that mandatory tools were actually invoked;
- results include confidence intervals;
- memory-specific tasks show whether `full_system` improves over
  `mandatory_tools`;
- limitations explicitly state any unresolved validity threats.

## Current Evidence Boundary

Current local evidence:

- model: Ollama `qwen3.5:latest`
- installed model metadata: qwen35, 9.7B parameters, Q4_K_M quantization
- tasks: 12 offline fixtures across count, legal, code
- result: `mandatory_tools` and `full_system` reached 100% accuracy and 100%
  compliance; `llm_only` and `rag_only` had 100% process-risk/hallucination
  rate under the current reliability definition.

This is sufficient to validate the harness and motivate the controller, but not
sufficient to claim broad hallucination reduction across real workloads.
