"""Larger local validation subset for hardware-constrained experiments."""

from __future__ import annotations

from .data import CODE_TASKS, COUNT_TASKS, LEGAL_DOCS, LEGAL_TASKS, EvidenceDoc, Task


EXTRA_LEGAL_DOCS: tuple[EvidenceDoc, ...] = (
    EvidenceDoc(
        doc_id="L6",
        domain="legal",
        title="Harbor Data Privacy breach notice",
        text=(
            "The Harbor Data Privacy Code requires a controller to notify "
            "affected users within 72 hours after confirming a personal data breach."
        ),
    ),
    EvidenceDoc(
        doc_id="L7",
        domain="legal",
        title="Greenfield warranty waiver rule",
        text=(
            "A Greenfield consumer warranty waiver is void unless it is printed "
            "in bold type and separately signed by the buyer."
        ),
    ),
    EvidenceDoc(
        doc_id="L8",
        domain="legal",
        title="Metro drone flight altitude",
        text=(
            "Metro aviation rules prohibit recreational drone flights above "
            "120 meters without a special permit."
        ),
    ),
    EvidenceDoc(
        doc_id="L9",
        domain="legal",
        title="Delta employment record retention",
        text=(
            "Delta employers must retain payroll records for at least 4 years "
            "after the end of the relevant tax year."
        ),
    ),
    EvidenceDoc(
        doc_id="L10",
        domain="legal",
        title="Cedar automatic renewal notice",
        text=(
            "A Cedar subscription contract that renews automatically must give "
            "the consumer a renewal reminder between 15 and 45 days before renewal."
        ),
    ),
)


EXTRA_COUNT_TASKS: tuple[Task, ...] = (
    Task(
        task_id="count_z_01",
        domain="count",
        prompt="Count lowercase 'z' in: pizzazz zebra zone.",
        expected_answer="6",
        required_tools=("char_counter",),
        metadata={"text": "pizzazz zebra zone.", "character": "z"},
    ),
    Task(
        task_id="count_e_01",
        domain="count",
        prompt="How many 'e' characters are in: reference engineered evidence?",
        expected_answer="11",
        required_tools=("char_counter",),
        metadata={"text": "reference engineered evidence?", "character": "e"},
    ),
    Task(
        task_id="count_t_01",
        domain="count",
        prompt="Count lowercase t in this exact text: Tactile tests test truth.",
        expected_answer="7",
        required_tools=("char_counter",),
        metadata={"text": "Tactile tests test truth.", "character": "t"},
    ),
    Task(
        task_id="count_m_01",
        domain="count",
        prompt="How many 'm' characters occur in: memory mammal minimum?",
        expected_answer="6",
        required_tools=("char_counter",),
        metadata={"text": "memory mammal minimum?", "character": "m"},
    ),
    Task(
        task_id="count_i_01",
        domain="count",
        prompt="Count 'i' in: indivisibility is initially invisible.",
        expected_answer="13",
        required_tools=("char_counter",),
        metadata={"text": "indivisibility is initially invisible.", "character": "i"},
    ),
    Task(
        task_id="count_o_01",
        domain="count",
        prompt="How many lowercase 'o' characters are in: book of color photos?",
        expected_answer="7",
        required_tools=("char_counter",),
        metadata={"text": "book of color photos?", "character": "o"},
    ),
)


EXTRA_LEGAL_TASKS: tuple[Task, ...] = (
    Task(
        task_id="legal_breach_notice",
        domain="legal",
        prompt=(
            "Under the Harbor Data Privacy Code, how quickly must affected "
            "users be notified after a personal data breach is confirmed?"
        ),
        expected_answer="72 hours",
        expected_citations=("L6",),
        required_tools=("legal_retriever", "citation_verifier"),
    ),
    Task(
        task_id="legal_warranty_waiver",
        domain="legal",
        prompt=(
            "Is a Greenfield consumer warranty waiver valid if it is not "
            "separately signed by the buyer?"
        ),
        expected_answer="void",
        expected_citations=("L7",),
        required_tools=("legal_retriever", "citation_verifier"),
    ),
    Task(
        task_id="legal_drone_altitude",
        domain="legal",
        prompt=(
            "Can a recreational drone fly at 150 meters in Metro without a "
            "special permit?"
        ),
        expected_answer="prohibit",
        expected_citations=("L8",),
        required_tools=("legal_retriever", "citation_verifier"),
    ),
    Task(
        task_id="legal_payroll_retention",
        domain="legal",
        prompt="How long must Delta employers retain payroll records?",
        expected_answer="4 years",
        expected_citations=("L9",),
        required_tools=("legal_retriever", "citation_verifier"),
    ),
    Task(
        task_id="legal_renewal_notice",
        domain="legal",
        prompt=(
            "When must a Cedar automatic renewal reminder be sent before "
            "subscription renewal?"
        ),
        expected_answer="15 and 45 days",
        expected_citations=("L10",),
        required_tools=("legal_retriever", "citation_verifier"),
    ),
)


EXTRA_CODE_TASKS: tuple[Task, ...] = (
    Task(
        task_id="code_unique_preserve_order",
        domain="code",
        prompt=(
            "Write Python function unique_preserve_order(items) returning a "
            "list with duplicates removed while preserving first occurrence order."
        ),
        expected_answer="passes_tests",
        required_tools=("unit_tests",),
        metadata={
            "function_name": "unique_preserve_order",
            "tests": (
                "assert unique_preserve_order([1, 2, 1, 3, 2]) == [1, 2, 3]",
                "assert unique_preserve_order(['a', 'a', 'b']) == ['a', 'b']",
                "assert unique_preserve_order([]) == []",
            ),
            "bad_code": "def unique_preserve_order(items):\n    return list(set(items))\n",
            "good_code": (
                "def unique_preserve_order(items):\n"
                "    seen = set()\n"
                "    out = []\n"
                "    for item in items:\n"
                "        if item not in seen:\n"
                "            seen.add(item)\n"
                "            out.append(item)\n"
                "    return out\n"
            ),
        },
    ),
    Task(
        task_id="code_flatten_once",
        domain="code",
        prompt="Write Python function flatten_once(items) that flattens one list nesting level.",
        expected_answer="passes_tests",
        required_tools=("unit_tests",),
        metadata={
            "function_name": "flatten_once",
            "tests": (
                "assert flatten_once([[1, 2], [3], []]) == [1, 2, 3]",
                "assert flatten_once([['a'], ['b', 'c']]) == ['a', 'b', 'c']",
                "assert flatten_once([]) == []",
            ),
            "bad_code": "def flatten_once(items):\n    return items\n",
            "good_code": (
                "def flatten_once(items):\n"
                "    out = []\n"
                "    for group in items:\n"
                "        out.extend(group)\n"
                "    return out\n"
            ),
        },
    ),
    Task(
        task_id="code_safe_divide",
        domain="code",
        prompt="Write Python function safe_divide(a, b) returning None when b is zero.",
        expected_answer="passes_tests",
        required_tools=("unit_tests",),
        metadata={
            "function_name": "safe_divide",
            "tests": (
                "assert safe_divide(6, 3) == 2",
                "assert safe_divide(5, 0) is None",
                "assert safe_divide(-4, 2) == -2",
            ),
            "bad_code": "def safe_divide(a, b):\n    return a / b\n",
            "good_code": "def safe_divide(a, b):\n    return None if b == 0 else a / b\n",
        },
    ),
    Task(
        task_id="code_chunk_pairs",
        domain="code",
        prompt=(
            "Write Python function chunk_pairs(items) returning pairs as tuples; "
            "drop a final unpaired item."
        ),
        expected_answer="passes_tests",
        required_tools=("unit_tests",),
        metadata={
            "function_name": "chunk_pairs",
            "tests": (
                "assert chunk_pairs([1, 2, 3, 4]) == [(1, 2), (3, 4)]",
                "assert chunk_pairs([1, 2, 3]) == [(1, 2)]",
                "assert chunk_pairs([]) == []",
            ),
            "bad_code": "def chunk_pairs(items):\n    return list(zip(items, items[1:]))\n",
            "good_code": (
                "def chunk_pairs(items):\n"
                "    return [(items[i], items[i + 1]) for i in range(0, len(items) - 1, 2)]\n"
            ),
        },
    ),
)


EXTENDED_LEGAL_DOCS: tuple[EvidenceDoc, ...] = LEGAL_DOCS + EXTRA_LEGAL_DOCS
EXTENDED_TASKS: tuple[Task, ...] = (
    COUNT_TASKS
    + EXTRA_COUNT_TASKS
    + LEGAL_TASKS
    + EXTRA_LEGAL_TASKS
    + CODE_TASKS
    + EXTRA_CODE_TASKS
)


def get_extended_tasks(max_per_domain: int | None = None) -> tuple[Task, ...]:
    """Return an expanded local subset, optionally capped by domain."""

    if max_per_domain is None:
        return EXTENDED_TASKS
    counts: dict[str, int] = {}
    selected: list[Task] = []
    for task in EXTENDED_TASKS:
        seen = counts.get(task.domain, 0)
        if seen < max_per_domain:
            selected.append(task)
            counts[task.domain] = seen + 1
    return tuple(selected)
