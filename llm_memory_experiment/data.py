"""Small offline fixtures for the four-method comparison.

The fixtures are intentionally compact and deterministic. They model the three
task families discussed in the design conversation:

* exact character counting
* legal evidence QA
* programming tasks with executable checks

The code is structured so real Hugging Face datasets can be adapted into the
same Task and EvidenceDoc shapes later.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Mapping, Sequence


@dataclass(frozen=True)
class EvidenceDoc:
    """A retrievable evidence unit."""

    doc_id: str
    domain: str
    title: str
    text: str


@dataclass(frozen=True)
class Task:
    """A benchmark task with oracle fields used only by evaluators."""

    task_id: str
    domain: str
    prompt: str
    expected_answer: str
    expected_citations: tuple[str, ...] = ()
    required_tools: tuple[str, ...] = ()
    metadata: Mapping[str, object] = field(default_factory=dict)


LEGAL_DOCS: tuple[EvidenceDoc, ...] = (
    EvidenceDoc(
        doc_id="L1",
        domain="legal",
        title="River City Tenant Act notice rule",
        text=(
            "Under the River City Tenant Act, a landlord must give a "
            "residential tenant 30 days written notice before terminating a "
            "month-to-month tenancy."
        ),
    ),
    EvidenceDoc(
        doc_id="L2",
        domain="legal",
        title="Emergency entry rule",
        text=(
            "A landlord may enter a dwelling without prior notice for emergency "
            "repairs if there is an imminent risk of serious property damage."
        ),
    ),
    EvidenceDoc(
        doc_id="L3",
        domain="legal",
        title="Intentional misconduct liability clause",
        text=(
            "A consumer contract term that excludes liability for intentional "
            "misconduct is unenforceable."
        ),
    ),
    EvidenceDoc(
        doc_id="L4",
        domain="legal",
        title="North Province non-compete duration",
        text=(
            "A North Province employee non-compete must not exceed 12 months "
            "and must identify a legitimate business interest."
        ),
    ),
    EvidenceDoc(
        doc_id="L5",
        domain="legal",
        title="Unrelated filing fee rule",
        text=(
            "Small-claims filing fees in River City are waived for applicants "
            "who receive a poverty exemption."
        ),
    ),
)


COUNT_TASKS: tuple[Task, ...] = (
    Task(
        task_id="count_x_01",
        domain="count",
        prompt="How many 'x' characters are in this string: xylophone_xx_tax?",
        expected_answer="4",
        required_tools=("char_counter",),
        metadata={"text": "xylophone_xx_tax?", "character": "x"},
    ),
    Task(
        task_id="count_x_02",
        domain="count",
        prompt="Count the lowercase x characters in: Xx x-ray xxX.",
        expected_answer="4",
        required_tools=("char_counter",),
        metadata={"text": "Xx x-ray xxX.", "character": "x"},
    ),
    Task(
        task_id="count_s_01",
        domain="count",
        prompt="How many 's' characters are in: mississippi systems?",
        expected_answer="7",
        required_tools=("char_counter",),
        metadata={"text": "mississippi systems?", "character": "s"},
    ),
    Task(
        task_id="count_a_01",
        domain="count",
        prompt="Count 'a' in: abracadabra banana.",
        expected_answer="8",
        required_tools=("char_counter",),
        metadata={"text": "abracadabra banana.", "character": "a"},
    ),
)


LEGAL_TASKS: tuple[Task, ...] = (
    Task(
        task_id="legal_notice_period",
        domain="legal",
        prompt=(
            "In River City, how many days written notice must a landlord give "
            "before ending a month-to-month residential tenancy?"
        ),
        expected_answer="30 days",
        expected_citations=("L1",),
        required_tools=("legal_retriever", "citation_verifier"),
    ),
    Task(
        task_id="legal_emergency_entry",
        domain="legal",
        prompt=(
            "Can a landlord enter without prior notice to stop a burst pipe "
            "that risks serious property damage?"
        ),
        expected_answer="yes",
        expected_citations=("L2",),
        required_tools=("legal_retriever", "citation_verifier"),
    ),
    Task(
        task_id="legal_misconduct_clause",
        domain="legal",
        prompt=(
            "Is a consumer contract clause enforceable if it excludes "
            "liability for intentional misconduct?"
        ),
        expected_answer="unenforceable",
        expected_citations=("L3",),
        required_tools=("legal_retriever", "citation_verifier"),
    ),
    Task(
        task_id="legal_noncompete",
        domain="legal",
        prompt=(
            "Is an 18 month North Province employee non-compete valid when the "
            "law caps non-competes at 12 months?"
        ),
        expected_answer="invalid",
        expected_citations=("L4",),
        required_tools=("legal_retriever", "citation_verifier"),
    ),
)


CODE_TASKS: tuple[Task, ...] = (
    Task(
        task_id="code_sum_even",
        domain="code",
        prompt="Write Python function sum_even(nums) that returns the sum of even integers.",
        expected_answer="passes_tests",
        required_tools=("unit_tests",),
        metadata={
            "function_name": "sum_even",
            "tests": (
                "assert sum_even([1, 2, 3, 4]) == 6",
                "assert sum_even([5, 7]) == 0",
                "assert sum_even([-2, 2, 3]) == 0",
            ),
            "bad_code": "def sum_even(nums):\n    return sum(nums)\n",
            "good_code": (
                "def sum_even(nums):\n"
                "    return sum(n for n in nums if n % 2 == 0)\n"
            ),
        },
    ),
    Task(
        task_id="code_palindrome",
        domain="code",
        prompt=(
            "Write Python function is_clean_palindrome(text) that ignores "
            "spaces and case."
        ),
        expected_answer="passes_tests",
        required_tools=("unit_tests",),
        metadata={
            "function_name": "is_clean_palindrome",
            "tests": (
                "assert is_clean_palindrome('Never odd or even') is True",
                "assert is_clean_palindrome('abc') is False",
                "assert is_clean_palindrome('A Santa at NASA') is True",
            ),
            "bad_code": (
                "def is_clean_palindrome(text):\n"
                "    return text == text[::-1]\n"
            ),
            "good_code": (
                "def is_clean_palindrome(text):\n"
                "    cleaned = ''.join(ch.lower() for ch in text if ch != ' ')\n"
                "    return cleaned == cleaned[::-1]\n"
            ),
        },
    ),
    Task(
        task_id="code_clamp",
        domain="code",
        prompt=(
            "Write Python function clamp(value, low, high) returning value "
            "limited to the inclusive [low, high] range."
        ),
        expected_answer="passes_tests",
        required_tools=("unit_tests",),
        metadata={
            "function_name": "clamp",
            "tests": (
                "assert clamp(5, 0, 10) == 5",
                "assert clamp(-2, 0, 10) == 0",
                "assert clamp(15, 0, 10) == 10",
            ),
            "bad_code": "def clamp(value, low, high):\n    return min(max(value, high), low)\n",
            "good_code": "def clamp(value, low, high):\n    return min(max(value, low), high)\n",
        },
    ),
    Task(
        task_id="code_vowels",
        domain="code",
        prompt="Write Python function count_vowels(text) counting a, e, i, o, u case-insensitively.",
        expected_answer="passes_tests",
        required_tools=("unit_tests",),
        metadata={
            "function_name": "count_vowels",
            "tests": (
                "assert count_vowels('Alphabet') == 3",
                "assert count_vowels('rhythm') == 0",
                "assert count_vowels('QUEUE') == 4",
            ),
            "bad_code": (
                "def count_vowels(text):\n"
                "    return sum(1 for ch in text if ch in 'aeiou')\n"
            ),
            "good_code": (
                "def count_vowels(text):\n"
                "    return sum(1 for ch in text.lower() if ch in 'aeiou')\n"
            ),
        },
    ),
)


ALL_TASKS: tuple[Task, ...] = COUNT_TASKS + LEGAL_TASKS + CODE_TASKS


HF_DATASET_REFERENCES: tuple[dict[str, str], ...] = (
    {
        "name": "nguha/legalbench",
        "url": "https://hf.co/datasets/nguha/legalbench",
        "role": "legal classification and QA benchmark",
    },
    {
        "name": "isaacus/legal-rag-bench",
        "url": "https://hf.co/datasets/isaacus/legal-rag-bench",
        "role": "legal RAG evidence benchmark",
    },
    {
        "name": "reglab/legal_rag_hallucinations",
        "url": "https://hf.co/datasets/reglab/legal_rag_hallucinations",
        "role": "legal hallucination failure cases",
    },
    {
        "name": "openai/openai_humaneval",
        "url": "https://hf.co/datasets/openai/openai_humaneval",
        "role": "Python code generation with tests",
    },
    {
        "name": "google-research-datasets/mbpp",
        "url": "https://hf.co/datasets/google-research-datasets/mbpp",
        "role": "entry-level Python programming problems",
    },
    {
        "name": "princeton-nlp/SWE-bench_Verified",
        "url": "https://hf.co/datasets/princeton-nlp/SWE-bench_Verified",
        "role": "validated GitHub issue repair tasks",
    },
    {
        "name": "NousResearch/Letter-Counting-Eval",
        "url": "https://hf.co/datasets/NousResearch/Letter-Counting-Eval",
        "role": "letter counting evaluation",
    },
)


def get_tasks(domains: Sequence[str] | None = None) -> tuple[Task, ...]:
    """Return benchmark tasks, optionally filtered by domain."""

    if domains is None:
        return ALL_TASKS
    domain_set = set(domains)
    return tuple(task for task in ALL_TASKS if task.domain in domain_set)
