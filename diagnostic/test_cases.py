import unittest
from diagnostic import DiagnosticAgent, DiagnosticInput

class TestDiagnosticAgent(unittest.TestCase):
    def setUp(self):
        self.agent = DiagnosticAgent()

    def test_correct_response(self):
        inp = DiagnosticInput(
            student_id="S101",
            question="What does K represent in K-Means?",
            student_response="K represents the number of clusters.",
            expected_answer="K represents the number of clusters.",
            topic="K-Means",
            previous_attempts=0
        )
        result = self.agent.diagnose(inp)
        self.assertEqual(result.understanding_level, "Mastered")
        self.assertEqual(result.error_type, "NONE")

    def test_misconception_recurring(self):
        inp = DiagnosticInput(
            student_id="S101",
            question="What does K represent in K-Means?",
            student_response="K represents the number of data points.",
            expected_answer="K represents the number of clusters.",
            topic="K-Means",
            previous_attempts=2
        )
        result = self.agent.diagnose(inp)
        self.assertEqual(result.error_type, "MISCONCEPTION")
        self.assertTrue(result.recurring_error)
        self.assertEqual(result.severity, "HIGH")

if __name__ == "__main__":
    unittest.main()
