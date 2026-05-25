"""Forced-memory controller library.

The public API is intentionally framework-neutral. LangChain, LangGraph, and
FSM-style workflows can wrap the same controller without changing the safety
invariant: policy-derived external operations run outside the model and final
release is blocked when required evidence or verifiers are missing.
"""

from .builtins import KeywordEvidenceRetriever, make_character_counter
from .controller import ForcedMemoryController
from .core import (
    BusinessRequest,
    Decision,
    DecisionContext,
    Evidence,
    KnowledgeRule,
    OperationResult,
    OperationSpec,
    Phase,
    PolicyBook,
    PolicyRule,
    Requirement,
    domain_rule,
)
from .integrations import as_langchain_runnable, make_fsm_execute, make_langgraph_node
from .memory import InMemoryCaseStore, InMemoryKnowledgeStore

__all__ = [
    "BusinessRequest",
    "Decision",
    "DecisionContext",
    "Evidence",
    "ForcedMemoryController",
    "InMemoryCaseStore",
    "InMemoryKnowledgeStore",
    "KeywordEvidenceRetriever",
    "KnowledgeRule",
    "OperationResult",
    "OperationSpec",
    "Phase",
    "PolicyBook",
    "PolicyRule",
    "Requirement",
    "as_langchain_runnable",
    "domain_rule",
    "make_character_counter",
    "make_fsm_execute",
    "make_langgraph_node",
]
