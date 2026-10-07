import tempfile
import unittest
from pathlib import Path

from nudge import NudgeDependencyAgent


class NudgeTests(unittest.TestCase):
    def setUp(self):
        self.agent = NudgeDependencyAgent()
        self.request = {"student_id": "s1", "concept": "Algebra", "problem_id": "p1",
                        "hints": ["Undo addition.", "Apply the same operation to both sides."]}

    def call(self, **fields):
        return self.agent.process({**self.request, **fields})

    def test_progressive_hints_and_exhaustion(self):
        self.assertEqual(self.call()["trigger"], "attempt_first")
        self.assertEqual(self.call()["hint"], "Undo addition.")
        self.assertEqual(self.call()["hint_level"], 2)
        self.assertEqual(self.call()["trigger"], "review_concept")

    def test_no_hints_without_content(self):
        self.call(hints=[])
        result = self.call(hints=[])
        self.assertEqual(result["metrics"]["hints_delivered"], 0)
        self.assertIsNone(result["metrics"]["hint_dependency"])

    def test_assisted_completion_and_independent_fading(self):
        self.call()
        self.call()
        result = self.call(action="complete", is_correct=True)
        self.assertEqual(result["metrics"]["hint_dependency"], 1)
        self.assertEqual(result["metrics"]["independent_success_rate"], 0)
        for i in range(2, 6):
            result = self.call(problem_id=f"p{i}", action="complete", is_correct=True)
        self.assertEqual(result["trigger"], "reduce_assistance")

    def test_guided_practice_and_incorrect_independent_attempts(self):
        for i in range(3):
            self.call(problem_id=str(i))
            self.call(problem_id=str(i))
            result = self.call(problem_id=str(i), action="complete", is_correct=False)
        self.assertEqual(result["trigger"], "guided_practice")
        self.assertEqual(result["metrics"]["independent_success_rate"], 0)

    def test_student_and_concept_isolation(self):
        self.call(action="complete", is_correct=True)
        for fields in [{"student_id": "s2"}, {"concept": "Trees"}]:
            result = self.call(action="metrics", **fields)
            self.assertEqual(result["metrics"]["completed_problems"], 0)

    def test_retries_and_conflicting_events(self):
        first = self.call(event_id="e1")
        self.assertEqual(first, self.call(event_id="e1"))
        self.assertEqual(self.call(action="metrics")["metrics"]["help_requests"], 1)
        with self.assertRaises(ValueError):
            self.call(event_id="e1", action="metrics")

    def test_invalid_evaluation_and_finished_problem(self):
        for value in [None, "false", 1]:
            with self.assertRaises(ValueError):
                self.call(action="complete", is_correct=value)
        self.call(action="complete", is_correct=True)
        with self.assertRaises(ValueError):
            self.call()
        self.assertEqual(self.call(action="metrics")["metrics"]["completed_problems"], 1)

    def test_storage_survives_restart(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "nudge.json"
            first = NudgeDependencyAgent(path)
            first.process({**self.request, "event_id": "e1"})
            second = NudgeDependencyAgent(path)
            second.process({**self.request, "event_id": "e1"})
            result = second.process({**self.request, "action": "metrics"})
            self.assertEqual(result["metrics"]["help_requests"], 1)

    def test_orchestrator_style_context(self):
        result = self.agent.process({"student_id": "s1", "message": "hint please",
                                     "context": {"target_concepts": ["Algebra"]},
                                     "problem_id": "p1"})
        self.assertEqual(result["concept"], "Algebra")


if __name__ == "__main__":
    unittest.main()
