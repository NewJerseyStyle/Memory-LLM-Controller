"""Optional adapters for common Python agent frameworks."""

from __future__ import annotations

from typing import Any

from .controller import ForcedMemoryController
from .core import BusinessRequest, Decision


def coerce_request(value: Any) -> BusinessRequest:
    """Convert common framework payloads into a BusinessRequest."""

    if isinstance(value, BusinessRequest):
        return value
    if isinstance(value, str):
        return BusinessRequest(request_id="request", domain="general", prompt=value)
    if isinstance(value, dict):
        if "request" in value:
            return coerce_request(value["request"])
        return BusinessRequest(
            request_id=str(value.get("request_id", value.get("id", "request"))),
            domain=str(value.get("domain", "general")),
            prompt=str(value.get("prompt", value.get("input", ""))),
            payload=dict(value.get("payload", {})),
            metadata=dict(value.get("metadata", {})),
        )
    input_value = getattr(value, "input", None)
    if input_value is not None:
        return coerce_request(input_value)
    raise TypeError(f"Cannot coerce {type(value).__name__} to BusinessRequest")


def as_langchain_runnable(controller: ForcedMemoryController):
    """Wrap the controller as a LangChain RunnableLambda.

    LangChain is optional. The import happens only when this adapter is used.
    """

    try:
        from langchain_core.runnables import RunnableLambda
    except ImportError as exc:
        raise ImportError("Install langchain-core to use as_langchain_runnable().") from exc

    return RunnableLambda(lambda payload: controller.decide(coerce_request(payload)).to_dict())


def make_langgraph_node(
    controller: ForcedMemoryController,
    *,
    request_key: str = "request",
    decision_key: str = "decision",
) -> Any:
    """Return a LangGraph-compatible node function.

    LangGraph nodes are ordinary Python functions that accept state and return a
    state update, so this adapter deliberately avoids importing langgraph.
    """

    def node(state: dict[str, Any]) -> dict[str, Any]:
        request = coerce_request(state.get(request_key, state))
        decision = controller.decide(request)
        return {
            decision_key: decision.to_dict(),
            "answer": decision.answer,
            "released": decision.released,
        }

    return node


def make_fsm_execute(
    controller: ForcedMemoryController,
    *,
    return_decision: bool = False,
    raise_on_blocked: bool = True,
) -> Any:
    """Return an execute callable for fsm-agent-flow StateSpec.

    The callable accepts an ExecutionContext-like object or a raw payload.
    """

    def execute(ctx: Any) -> Decision | str:
        request = coerce_request(ctx)
        decision = controller.decide(request)
        if raise_on_blocked and not decision.released:
            detail = "; ".join(decision.policy_violations)
            raise RuntimeError(f"forced-memory decision blocked: {detail}")
        if return_decision:
            return decision
        return decision.answer

    return execute
