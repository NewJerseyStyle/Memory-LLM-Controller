from __future__ import annotations

import unittest

from llm_memory_experiment.data import get_tasks
from llm_memory_experiment.metrics import summarize
from llm_memory_experiment.ollama_model import OllamaLLM
from llm_memory_experiment.pipelines import Method
from llm_memory_experiment.run_experiment import run_experiment


class ExperimentTests(unittest.TestCase):
    def test_all_four_methods_are_present(self) -> None:
        results, _ = run_experiment()
        methods = {result.method for result in results}
        self.assertEqual(methods, {method.value for method in Method})

    def test_each_method_runs_every_task(self) -> None:
        results, _ = run_experiment()
        expected_count = len(get_tasks())
        for method in Method:
            self.assertEqual(
                sum(1 for result in results if result.method == method.value),
                expected_count,
            )

    def test_full_system_has_no_policy_violations(self) -> None:
        results, _ = run_experiment()
        full_system = [result for result in results if result.method == Method.FULL_SYSTEM.value]
        self.assertTrue(full_system)
        self.assertTrue(all(result.correct for result in full_system))
        self.assertTrue(all(not result.policy_violations for result in full_system))

    def test_mandatory_tools_improves_over_llm_only(self) -> None:
        results, _ = run_experiment()
        rows = {row.method: row for row in summarize(results)}
        self.assertGreater(rows[Method.MANDATORY_TOOLS.value].accuracy, rows[Method.LLM_ONLY.value].accuracy)
        self.assertLess(
            rows[Method.MANDATORY_TOOLS.value].hallucination_rate,
            rows[Method.LLM_ONLY.value].hallucination_rate,
        )

    def test_count_domain_requires_char_counter(self) -> None:
        results, _ = run_experiment(["count"])
        llm_only = [result for result in results if result.method == Method.LLM_ONLY.value]
        full_system = [result for result in results if result.method == Method.FULL_SYSTEM.value]
        self.assertTrue(all("char_counter" not in result.tool_calls for result in llm_only))
        self.assertTrue(all("char_counter" in result.tool_calls for result in full_system))
        self.assertTrue(all(result.correct for result in full_system))

    def test_max_tasks_per_domain_caps_pilot_runs(self) -> None:
        results, metadata = run_experiment(max_tasks_per_domain=1)
        self.assertEqual(metadata["task_count"], 3)
        for method in Method:
            self.assertEqual(
                sum(1 for result in results if result.method == method.value),
                3,
            )

    def test_ollama_extracts_final_count(self) -> None:
        task = next(task for task in get_tasks(["count"]) if task.task_id == "count_x_01")
        model = OllamaLLM()
        raw = "<think>I should count carefully.</think>\nFINAL: 4"
        self.assertEqual(model._extract_final(raw, task), "4")


if __name__ == "__main__":
    unittest.main()
