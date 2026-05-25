"""Business integration example for the forced_memory package.

Run with:

    python3 examples/customer_refund_controller.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from forced_memory import (
    BusinessRequest,
    DecisionContext,
    ForcedMemoryController,
    InMemoryCaseStore,
    InMemoryKnowledgeStore,
    KnowledgeRule,
    OperationResult,
    OperationSpec,
    Phase,
    PolicyBook,
    Requirement,
    domain_rule,
)


class RefundModel:
    """Small deterministic stand-in for a real LLM adapter."""

    def generate(self, request: BusinessRequest, context: DecisionContext) -> str:
        if context.verifier_feedback:
            return "Refund denied: the order is outside the 30 day refund window."
        return "Refund approved."


def refund_policy_verifier(
    request: BusinessRequest,
    context: DecisionContext,
    candidate: str | None,
) -> OperationResult:
    del context
    days = int(request.payload["days_since_delivery"])
    if days > 30 and candidate and "approved" in candidate.lower():
        return OperationResult(
            name="refund_policy_verifier",
            ok=False,
            detail="refund window exceeded",
            feedback=("Refund window exceeded; deny the refund.",),
        )
    return OperationResult(name="refund_policy_verifier", ok=True)


def build_controller() -> ForcedMemoryController:
    return ForcedMemoryController(
        model=RefundModel(),
        policy=PolicyBook(
            rules=(
                domain_rule(
                    "refund",
                    (
                        Requirement(
                            name="refund_policy_verifier",
                            reason="Refund replies must satisfy the 30 day policy.",
                            phase=Phase.POST_GENERATION,
                        ),
                    ),
                ),
            )
        ),
        operations=(
            OperationSpec(
                name="refund_policy_verifier",
                phase=Phase.POST_GENERATION,
                run=refund_policy_verifier,
            ),
        ),
        case_store=InMemoryCaseStore(),
        knowledge_store=InMemoryKnowledgeStore.seeded(
            (
                KnowledgeRule(
                    rule_id="K-refund-001",
                    condition="domain=refund",
                    action="Verify refund window before releasing an answer.",
                ),
            )
        ),
    )


if __name__ == "__main__":
    controller = build_controller()
    decision = controller.decide(
        BusinessRequest(
            request_id="refund-1001",
            domain="refund",
            prompt="Should order A100 receive a refund?",
            payload={"days_since_delivery": 45},
        )
    )
    print(decision.to_dict())
