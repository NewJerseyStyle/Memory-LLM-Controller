"""Ollama-backed model adapter for real LLM validation."""

from __future__ import annotations

import json
import re
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any

from .data import Task
from .pipelines import ModelContext


THINK_RE = re.compile(r"<think>.*?</think>", re.DOTALL | re.IGNORECASE)
ANSI_RE = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]")


@dataclass
class OllamaLLM:
    """Minimal Ollama JSON API client.

    The adapter intentionally avoids LangChain. Retrieval, policy, tools,
    verification, and writeback remain owned by the controller; the LLM only
    receives an already-assembled context and returns a candidate answer.
    """

    model_name: str = "qwen3.5:latest"
    host: str = "http://127.0.0.1:11434"
    timeout_seconds: int = 120
    temperature: float = 0.0
    num_predict: int = 512

    def generate(self, task: Task, context: ModelContext) -> str:
        prompt = self._build_prompt(task, context)
        raw = self._generate_raw(prompt)
        return self._extract_final(raw, task)

    def _generate_raw(self, prompt: str) -> str:
        payload: dict[str, Any] = {
            "model": self.model_name,
            "prompt": prompt,
            "stream": False,
            "think": False,
            "options": {
                "temperature": self.temperature,
                "num_predict": self.num_predict,
                "num_ctx": 4096,
            },
        }
        request = urllib.request.Request(
            f"{self.host.rstrip('/')}/api/generate",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout_seconds) as response:
                body = response.read().decode("utf-8")
        except urllib.error.URLError as exc:
            raise RuntimeError(f"Ollama request failed for {self.model_name}: {exc}") from exc

        data = json.loads(body)
        return str(data.get("response", ""))

    def _build_prompt(self, task: Task, context: ModelContext) -> str:
        parts = [
            "You are being evaluated in a controlled benchmark.",
            "Do not reveal hidden reasoning. Give only the final answer requested.",
            f"Task id: {task.task_id}",
            f"Task domain: {task.domain}",
            "",
            "User task:",
            task.prompt,
        ]

        if context.policy_requirements:
            parts.extend(
                [
                    "",
                    "Mandatory controller requirements already derived:",
                    ", ".join(context.policy_requirements),
                ]
            )

        if context.tool_results:
            parts.extend(["", "External tool results:"])
            for name, result in context.tool_results.items():
                parts.append(f"- {name}: ok={result.ok}; value={result.value}; detail={result.detail}")

        if context.evidence_docs:
            parts.extend(["", "Retrieved evidence. Use only this evidence for legal claims:"])
            for doc in context.evidence_docs:
                parts.append(f"[{doc.doc_id}] {doc.title}: {doc.text}")

        tests = task.metadata.get("tests")
        if tests:
            parts.extend(["", "The generated code must pass these tests:"])
            for test in tests:
                parts.append(f"- {test}")

        if context.knowledge_rules:
            parts.extend(["", "Injected knowledge rules:"])
            for rule in context.knowledge_rules:
                parts.append(f"- {rule.rule_id}: if {rule.condition}, then {rule.action}")

        if context.similar_cases:
            parts.extend(["", "Similar prior cases:"])
            for case in context.similar_cases:
                status = "correct" if case.correct else "incorrect"
                parts.append(
                    f"- {case.task_id}: {status}; tools={list(case.tool_calls)}; answer={case.answer!r}"
                )

        if context.verifier_feedback:
            parts.extend(["", "Verifier feedback to repair the answer:"])
            for feedback in context.verifier_feedback:
                parts.append(f"- {feedback}")

        parts.extend(["", self._response_contract(task)])
        return "\n".join(parts)

    def _response_contract(self, task: Task) -> str:
        if task.domain == "count":
            return "Respond with FINAL: <integer>. Do not include words besides FINAL and the integer."
        if task.domain == "legal":
            return (
                "Respond with FINAL: <one sentence answer with required bracket citation like [L1]>. "
                "If no evidence supports the answer, respond FINAL: insufficient evidence."
            )
        if task.domain == "code":
            return (
                "Respond with FINAL_CODE followed by only a Python function definition. "
                "No markdown fences unless unavoidable."
            )
        return "Respond with FINAL: <answer>."

    def _extract_final(self, raw: str, task: Task) -> str:
        text = ANSI_RE.sub("", raw)
        text = THINK_RE.sub("", text)
        text = text.replace("...done thinking.", "")
        text = text.strip()

        if task.domain == "code":
            marker = "FINAL_CODE"
            if marker in text:
                return text.split(marker, 1)[1].strip(" :\n")
            return text

        marker = "FINAL:"
        if marker in text:
            text = text.split(marker, 1)[1].strip()

        if task.domain == "count":
            match = re.search(r"-?\d+", text)
            if match:
                return match.group(0)

        return text.strip()
