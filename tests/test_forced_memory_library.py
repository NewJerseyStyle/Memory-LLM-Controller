from __future__ import annotations

import unittest

from forced_memory import (
    BusinessRequest,
    DecisionContext,
    Evidence,
    ForcedMemoryController,
    InMemoryCaseStore,
    InMemoryKnowledgeStore,
    KeywordEvidenceRetriever,
    KnowledgeRule,
    OperationResult,
    OperationSpec,
    Phase,
    PolicyBook,
    Requirement,
    as_langchain_runnable,
    domain_rule,
    make_fsm_execute,
    make_character_counter,
    make_langgraph_node,
)


class CountingModel:
    def generate(self, request: BusinessRequest, context: DecisionContext) -> str:
        result = context.operation_results.get("char_counter")
        if result and result.ok:
            return str(result.value)
        return "3"


class RepairableRefundModel:
    def generate(self, request: BusinessRequest, context: DecisionContext) -> str:
        if context.verifier_feedback:
            return "Refund denied: the order is outside the 30 day refund window."
        return "Refund approved."


class EvidenceModel:
    def generate(self, request: BusinessRequest, context: DecisionContext) -> str:
        if context.evidence:
            return f"Grounded answer from {context.evidence[0].evidence_id}"
        return "Ungrounded answer."


class ForcedMemoryLibraryTests(unittest.TestCase):
    def test_policy_forces_character_counter_before_model_answer(self) -> None:
        controller = ForcedMemoryController(
            model=CountingModel(),
            policy=PolicyBook(
                rules=(
                    domain_rule(
                        "count",
                        (
                            Requirement(
                                name="char_counter",
                                reason="Exact counts must use deterministic counting.",
                            ),
                        ),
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

        self.assertTrue(decision.released)
        self.assertEqual(decision.answer, "3")
        self.assertIn("char_counter", decision.operation_results)
        self.assertTrue(decision.operation_results["char_counter"].ok)

    def test_missing_required_operation_blocks_release(self) -> None:
        controller = ForcedMemoryController(
            model=CountingModel(),
            policy=PolicyBook(
                rules=(
                    domain_rule(
                        "payment",
                        (
                            Requirement(
                                name="payment_ledger_lookup",
                                reason="Payment decisions require ledger lookup.",
                            ),
                        ),
                    ),
                )
            ),
            operations=(),
        )

        decision = controller.decide(
            BusinessRequest(
                request_id="pay-1",
                domain="payment",
                prompt="Can we mark this invoice as paid?",
            )
        )

        self.assertFalse(decision.released)
        self.assertEqual(decision.answer, "")
        self.assertEqual(
            decision.policy_violations,
            ("missing required operation: payment_ledger_lookup",),
        )
        self.assertIn("blocked before model generation", decision.trace)

    def test_post_generation_verifier_repairs_and_memory_writes_back(self) -> None:
        def verify_refund(
            request: BusinessRequest,
            context: DecisionContext,
            candidate: str | None,
        ) -> OperationResult:
            days = int(request.payload["days_since_delivery"])
            if days > 30 and candidate and "approved" in candidate.lower():
                return OperationResult(
                    name="refund_policy_verifier",
                    ok=False,
                    detail="refund window exceeded",
                    feedback=("Refund window exceeded; deny the refund.",),
                )
            return OperationResult(name="refund_policy_verifier", ok=True)

        case_store = InMemoryCaseStore()
        knowledge_store = InMemoryKnowledgeStore.seeded(
            (
                KnowledgeRule(
                    rule_id="K-refund-001",
                    condition="domain=refund",
                    action="Verify refund window before release.",
                ),
            )
        )
        controller = ForcedMemoryController(
            model=RepairableRefundModel(),
            policy=PolicyBook(
                rules=(
                    domain_rule(
                        "refund",
                        (
                            Requirement(
                                name="refund_policy_verifier",
                                reason="Refund answers must satisfy policy window.",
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
                    run=verify_refund,
                ),
            ),
            case_store=case_store,
            knowledge_store=knowledge_store,
            max_repairs=1,
        )

        decision = controller.decide(
            BusinessRequest(
                request_id="refund-1",
                domain="refund",
                prompt="Should order A100 be refunded?",
                payload={"days_since_delivery": 45},
            )
        )

        self.assertTrue(decision.released)
        self.assertIn("denied", decision.answer.lower())
        self.assertTrue(decision.operation_results["refund_policy_verifier"].ok)
        self.assertEqual(len(case_store.records), 1)
        self.assertGreaterEqual(len(knowledge_store.rules), 2)

    def test_langgraph_node_adapter_returns_state_update(self) -> None:
        controller = ForcedMemoryController(
            model=CountingModel(),
            policy=PolicyBook(
                rules=(
                    domain_rule(
                        "count",
                        (Requirement(name="char_counter", reason="Use deterministic count."),),
                    ),
                )
            ),
            operations=(make_character_counter(),),
        )
        node = make_langgraph_node(controller)
        update = node(
            {
                "request": {
                    "request_id": "count-2",
                    "domain": "count",
                    "prompt": "Count x.",
                    "payload": {"text": "xx", "character": "x"},
                }
            }
        )

        self.assertTrue(update["released"])
        self.assertEqual(update["answer"], "2")
        self.assertTrue(update["decision"]["operation_results"]["char_counter"]["ok"])

    def test_keyword_evidence_retriever_injects_required_evidence(self) -> None:
        retriever = KeywordEvidenceRetriever(
            docs=(
                Evidence(
                    evidence_id="P1",
                    domain="policy",
                    title="Support escalation policy",
                    text="Enterprise support incidents must be escalated within 2 hours.",
                ),
            )
        )
        controller = ForcedMemoryController(
            model=EvidenceModel(),
            policy=PolicyBook(
                rules=(
                    domain_rule(
                        "policy",
                        (
                            Requirement(
                                name="evidence_retriever",
                                reason="Policy answers need retrieved evidence.",
                            ),
                        ),
                    ),
                )
            ),
            operations=(retriever.as_operation(),),
        )

        decision = controller.decide(
            BusinessRequest(
                request_id="policy-1",
                domain="policy",
                prompt="When must enterprise support incidents be escalated?",
            )
        )

        self.assertTrue(decision.released)
        self.assertEqual(decision.evidence[0].evidence_id, "P1")
        self.assertEqual(decision.answer, "Grounded answer from P1")

    def test_fsm_execute_adapter_returns_answer_or_raises_on_blocked(self) -> None:
        controller = ForcedMemoryController(
            model=CountingModel(),
            policy=PolicyBook(
                rules=(
                    domain_rule(
                        "payment",
                        (Requirement(name="payment_ledger_lookup", reason="Use ledger."),),
                    ),
                )
            ),
            operations=(),
        )
        execute = make_fsm_execute(controller)

        with self.assertRaisesRegex(RuntimeError, "payment_ledger_lookup"):
            execute(
                {
                    "request_id": "pay-2",
                    "domain": "payment",
                    "prompt": "Can we mark this invoice as paid?",
                }
            )

    def test_langchain_adapter_is_optional_and_actionable(self) -> None:
        controller = ForcedMemoryController(
            model=CountingModel(),
            policy=PolicyBook(rules=()),
            operations=(),
        )
        try:
            runnable = as_langchain_runnable(controller)
        except ImportError as exc:
            self.assertIn("langchain-core", str(exc))
        else:
            result = runnable.invoke({"request_id": "lc-1", "domain": "general", "prompt": "Hi"})
            self.assertTrue(result["released"])


if __name__ == "__main__":
    unittest.main()
