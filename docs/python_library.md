# Python Library Integration Guide

This repository now includes a small framework-neutral Python library under
`forced_memory/`. It packages the experiment's control idea for product teams:
the controller, not the LLM, decides which memory, tools, retrieval, and
verifiers must run before an answer can be released.

## Install Locally

```bash
python3 -m pip install -e .
```

Optional adapters:

```bash
python3 -m pip install -e ".[langchain]"
python3 -m pip install -e ".[langgraph]"
python3 -m pip install -e ".[fsm]"
```

The core package has no runtime dependency on those frameworks.

## Core Concepts

- `BusinessRequest`: product request, domain, prompt, and structured payload.
- `PolicyBook`: derives mandatory `Requirement` objects from business rules.
- `OperationSpec`: external tool, retriever, verifier, or business check.
- `ForcedMemoryController`: runs requirements, calls the model, repairs if a
  post-generation verifier fails, and blocks release if requirements are not
  satisfied.
- `Decision`: answer plus audit trace, evidence, operation results, policy
  violations, similar cases, and knowledge rules.

## Minimal Example

```python
from forced_memory import (
    BusinessRequest,
    DecisionContext,
    ForcedMemoryController,
    PolicyBook,
    Requirement,
    domain_rule,
    make_character_counter,
)


class Model:
    def generate(self, request: BusinessRequest, context: DecisionContext) -> str:
        return str(context.operation_results["char_counter"].value)


controller = ForcedMemoryController(
    model=Model(),
    policy=PolicyBook(
        rules=(
            domain_rule(
                "count",
                (Requirement("char_counter", "Exact counts must use a tool."),),
            ),
        )
    ),
    operations=(make_character_counter(),),
)

decision = controller.decide(
    BusinessRequest(
        request_id="count-1",
        domain="count",
        prompt="How many x characters are in x_xx?",
        payload={"text": "x_xx?", "character": "x"},
    )
)

assert decision.released
assert decision.answer == "3"
```

## Business Policy Pattern

Use policy rules for requirements that cannot be left to model discretion:

```python
from forced_memory import OperationSpec, OperationResult, Phase


def verify_refund(request, context, candidate):
    days = int(request.payload["days_since_delivery"])
    if days > 30 and "approved" in candidate.lower():
        return OperationResult(
            name="refund_policy_verifier",
            ok=False,
            detail="refund window exceeded",
            feedback=("Refund window exceeded; deny the refund.",),
        )
    return OperationResult(name="refund_policy_verifier", ok=True)


refund_verifier = OperationSpec(
    name="refund_policy_verifier",
    phase=Phase.POST_GENERATION,
    run=verify_refund,
)
```

If `refund_policy_verifier` is required but missing or failing, the controller
returns `released=False` and clears the answer.

## LangChain

LangChain Runnables can be invoked, batched, streamed, and composed. The adapter
wraps the controller as a `RunnableLambda` while keeping policy enforcement
outside the model/tool-calling loop:

```python
from forced_memory import as_langchain_runnable

runnable = as_langchain_runnable(controller)
result = runnable.invoke({
    "request_id": "count-2",
    "domain": "count",
    "prompt": "Count x.",
    "payload": {"text": "xx", "character": "x"},
})
```

## LangGraph

LangGraph nodes are Python functions over graph state. The adapter returns a
node that can be added to a `StateGraph`:

```python
from typing import TypedDict

from langgraph.graph import END, START, StateGraph
from forced_memory import make_langgraph_node


class State(TypedDict, total=False):
    request: dict
    decision: dict
    answer: str
    released: bool


builder = StateGraph(State)
builder.add_node("forced_memory", make_langgraph_node(controller))
builder.add_edge(START, "forced_memory")
builder.add_edge("forced_memory", END)
graph = builder.compile()
```

The node writes `decision`, `answer`, and `released` into graph state.

## fsm-agent-flow

`fsm-agent-flow` states declare objectives and key results. Use the controller
inside a state `execute` callable:

```python
from fsm_agent_flow import KeyResult, StateSpec
from forced_memory import make_fsm_execute

state = StateSpec(
    name="controlled_reply",
    objective="Return a policy-checked answer",
    key_results=[
        KeyResult("released", "Controller released the answer", check=lambda o: bool(o)),
    ],
    execute=make_fsm_execute(controller),
    is_initial=True,
    is_final=True,
)
```

## Production Checklist

- Replace in-memory stores with durable case and knowledge stores.
- Register business-owned operations for databases, ledgers, retrievers, and
  deterministic validators.
- Keep final answer release behind `decision.released`, not model text.
- Log `decision.to_dict()` for audit and offline error analysis.
- Add human review operations for high-risk domains.
- Treat passive RAG as evidence injection, not as policy compliance.

## Framework Notes

- LangChain integration uses `RunnableLambda`, matching LangChain's Runnable
  interface for `.invoke()` and composition.
- LangGraph integration is a plain node function over graph state, matching the
  `StateGraph` model of state, nodes, and edges.
- fsm-agent-flow integration keeps the controller inside `StateSpec.execute`,
  while key results remain responsible for workflow-level acceptance checks.
