# ICLR-Level Quality Bar

This project should target an ICLR submission only after it can support a
clear, non-overclaimed contribution. The current Qwen fixture result validates
the harness, but it is not enough for ICLR-level claims.

## Submission Constraints To Respect

Based on the official ICLR 2026 author guide:

- main text should be 9 pages or fewer at submission time;
- submissions are double blind and must be anonymous;
- the official ICLR LaTeX style files should be used for the final PDF;
- references do not count toward the page limit;
- appendices are allowed but reviewers are not required to read them;
- source code can be submitted as anonymized supplementary material;
- a reproducibility statement is strongly encouraged.

Source: https://iclr.cc/Conferences/2026/AuthorGuide

## ICLR-Worthy Core Claim

The strongest defensible claim is not "we solved hallucination." A credible
ICLR-level claim is:

> LLM reliability failures can be decomposed into answer errors and process
> violations. A forced-memory controller can make process violations observable
> and enforceably blockable across deterministic, retrieval-grounded, and
> execution-verified tasks.

The current system can support this claim only after larger experiments show:

1. the controller reduces process violations across external datasets;
2. process compliance is not merely a proxy for easier tasks;
3. verifier gates do not just hide failures by refusing too often;
4. memory components improve over mandatory tools on longitudinal tasks;
5. costs are measured and are reasonable for the reliability gain.

## Reviewer-Grade Experimental Standard

An ICLR reviewer will likely ask:

- Why is this not just tool use or RAG with extra engineering?
- Does the Case DB / Knowledge DB add anything beyond mandatory tools?
- Are the legal and code results real or toy?
- Are citations actually supported by evidence?
- Are exact-counting improvements trivial because a tool directly answers?
- How does the controller behave when tools are wrong or evidence conflicts?
- What is the latency and token overhead?
- Are failures manually inspected?
- Are results robust across more than one model?

The experimental design must answer these questions directly.

## Required Experiments Before Submission

### E1: Scale-Up Across External Benchmarks

Run the four main methods on:

- at least 1,000 deterministic counting tasks;
- at least 500 legal QA/RAG tasks;
- at least 500 HumanEval/MBPP-style code tasks;
- at least 100 SWE-bench-style repair tasks for a cost-controlled pilot.

Every run must log raw prompt, raw model output, extracted answer, retrieved
documents, tool calls, verifier results, policy violations, final answer, and
latency.

### E2: Memory-Specific Benchmark

Construct tasks where `full_system` can plausibly beat `mandatory_tools`:

- repeated failure variants;
- stale rule invalidation;
- cross-case rule induction;
- counterexample retention;
- user/project preference memory;
- cases where retrieval alone surfaces conflicting evidence.

This benchmark is essential. Without it, the paper should claim only that
forced tools/verifiers help, not that memory helps.

### E3: Ablation Suite

Run:

- `llm_only`
- `rag_only`
- `rag_verified`
- `mandatory_tools`
- `full_system`
- `full_no_case_db`
- `full_no_knowledge_db`
- `full_no_repair`
- `full_no_policy_gate`
- `tool_only_oracle`

The full system must be compared to the strongest relevant ablation, not only
to weak baselines.

### E4: Negative and Stress Controls

Add:

- misleading retrieved evidence;
- missing evidence;
- contradictory legal snippets;
- stale memory rules;
- buggy tool outputs;
- verifier false positives and false negatives;
- adversarial prompts that ask the LLM to skip tools.

The controller should fail closed: no final answer without required evidence or
tool results.

### E5: Statistical Analysis

Use paired analysis because each method sees the same task.

- bootstrap 95% confidence intervals for every main metric;
- McNemar tests for paired binary outcomes;
- stratified reporting by domain and task difficulty;
- multiple-comparison correction for ablations;
- effect sizes, not just p-values.

### E6: Human Error Analysis

Manually inspect a stratified sample of at least:

- 50 LLM-only failures;
- 50 RAG-only failures;
- all full-system failures;
- all cases where answer correctness and process compliance disagree.

Annotate failure classes:

- unsupported claim;
- wrong citation;
- missing tool;
- tool execution failed;
- verifier failed to catch error;
- answer extraction failed;
- refusal when answerable;
- stale memory activation.

## Metrics To Report

Prefer precise terms over broad "hallucination":

- exact accuracy;
- Process Violation Rate (PVR);
- Unsupported Decision Rate (UDR);
- citation precision/recall;
- verifier pass rate;
- repair success rate;
- false refusal rate;
- stale memory activation rate;
- repeated error rate;
- latency and token cost;
- cost per avoided unsupported decision.

The current report field `hallucination_rate` should be described in the paper
as process-risk rate, because it intentionally marks correct-but-ungated
answers as unreliable.

## Minimum Result Needed For A Strong Paper

For an ICLR-level submission, the desired empirical pattern is:

1. `mandatory_tools` and `full_system` significantly reduce PVR versus
   `llm_only` and `rag_only` across all domains.
2. `rag_only` improves accuracy but leaves UDR/PVR materially higher than
   gated methods.
3. `full_system` significantly improves repeated-error rate, stale-rule
   handling, or counterexample retention versus `mandatory_tools`.
4. The controller's overhead is quantified and acceptable for at least one
   realistic deployment regime.
5. Failure analysis reveals remaining limits rather than hiding them.

## Paper Positioning

The contribution should be positioned as:

- a reliability-oriented controller architecture;
- a process-compliance evaluation framework;
- a benchmark suite for memory-sensitive reliability;
- empirical evidence that process gates catch failures that answer-only metrics
  miss.

It should not be positioned as:

- a new foundation model;
- a replacement for RAG;
- a proof that hallucination is solved;
- a legal or safety-critical deployment claim.
