"""
Test Scenarios & Validation Suite for Strategy & Curriculum Planning Agent.
Covers diverse learner personas, gap analysis validation, prerequisite DAG enforcement,
and dynamic path adaptation behavior.
"""

import unittest
import json
from planner.models import LearnerProfile, DiagnosticResult, DiagnosticConceptResult, LearningStyle, PacePreference
from planner.agent import StrategyCurriculumAgent

class TestCurriculumPlanningAgent(unittest.TestCase):

    def setUp(self):
        self.agent = StrategyCurriculumAgent()

    def test_scenario_1_beginner_with_gaps(self):
        """
        Learner Persona: Novice / Beginner aiming for 'Transformers & Large Language Models'.
        Zero prior knowledge. Should generate full path starting from Python Fundamentals.
        """
        profile = LearnerProfile(
            learner_id="learner_001_novice",
            name="Alice Beginner",
            target_goal="Transformers & Large Language Models (LLMs)",
            background_experience="Novice",
            learning_style=LearningStyle.HANDS_ON,
            pace_preference=PacePreference.STANDARD,
            max_weekly_hours=8.0,
            prior_knowledge={}
        )

        plan = self.agent.generate_learning_path(
            learner_profile=profile,
            target_concept_ids=["transformers_llms"]
        )

        self.assertIsNotNone(plan["plan_id"])
        steps = plan["steps"]
        self.assertTrue(len(steps) >= 6, "Path must include all foundational prerequisite nodes")
        
        # Verify first step is python_basics
        first_step = steps[0]
        self.assertEqual(first_step["concept_id"], "python_basics")
        self.assertEqual(first_step["status"], "READY")
        self.assertEqual(first_step["action"], "TEACH")
        
        # Verify target concept is locked at end
        last_step = steps[-1]
        self.assertEqual(last_step["concept_id"], "transformers_llms")
        self.assertEqual(last_step["status"], "LOCKED")

    def test_scenario_2_fast_track_experienced_engineer(self):
        """
        Learner Persona: Senior Software Engineer with Python & Linear Algebra prior knowledge.
        Diagnostic result confirms python (1.0) and math (0.90).
        Should skip python and math, starting directly at data_manipulation or supervised_learning.
        """
        profile = LearnerProfile(
            learner_id="learner_002_pro",
            name="Bob Developer",
            target_goal="Deep Learning & Neural Network Architectures",
            background_experience="Advanced",
            learning_style=LearningStyle.DIRECT,
            pace_preference=PacePreference.FAST_TRACK,
            prior_knowledge={"python_basics": 1.0, "math_linear_algebra": 0.90}
        )

        diag = DiagnosticResult(
            learner_id="learner_002_pro",
            assessed_concepts={
                "python_basics": DiagnosticConceptResult(concept_id="python_basics", score=1.0, confidence=1.0),
                "math_linear_algebra": DiagnosticConceptResult(concept_id="math_linear_algebra", score=0.90, confidence=0.95)
            },
            prerequisite_gaps=[],
            identified_strengths=["python_basics", "math_linear_algebra"]
        )

        plan = self.agent.generate_learning_path(
            learner_profile=profile,
            target_concept_ids=["deep_learning_neural_nets"],
            diagnostic_result=diag
        )

        steps = plan["steps"]
        # Python basics should be MASTERED
        python_step = next(s for s in steps if s["concept_id"] == "python_basics")
        self.assertEqual(python_step["status"], "MASTERED")
        
        # First non-mastered active step should be READY
        active_index = plan["current_step_index"]
        active_step = steps[active_index]
        self.assertIn(active_step["status"], ["READY", "IN_PROGRESS"])
        self.assertIn(active_step["concept_id"], ["data_manipulation_numpy_pandas", "supervised_learning_foundations"])

    def test_scenario_3_struggling_student_remediation_trigger(self):
        """
        Learner Persona: Student takes step 1, gets score 0.45 with high hint usage.
        System must dynamically adapt path by inserting a REMEDIATE step with high scaffolding.
        """
        profile = LearnerProfile(
            learner_id="learner_003_struggling",
            name="Charlie Learner",
            target_goal="Supervised Learning Foundations & Regression",
            learning_style=LearningStyle.VISUAL,
            prior_knowledge={}
        )

        plan = self.agent.generate_learning_path(
            learner_profile=profile,
            target_concept_ids=["supervised_learning_foundations"]
        )

        # Simulate performance feedback: score 0.45, 4 hints used
        feedback = {
            "learner_id": "learner_003_struggling",
            "step_id": plan["steps"][0]["step_id"],
            "concept_id": plan["steps"][0]["concept_id"],
            "score": 0.45,
            "confidence_self_rating": 0.4,
            "completion_time_seconds": 450,
            "hints_used": 4,
            "error_tags": ["syntax_error", "variable_scope_misconception"]
        }

        adapted_plan = self.agent.adapt_learning_path(plan, feedback)
        
        self.assertTrue(len(adapted_plan["adaptation_history"]) > 0)
        latest_history = adapted_plan["adaptation_history"][-1]
        self.assertEqual(latest_history["new_action"], "REMEDIATE")
        
        # Verify remediation step is injected at current step index
        curr_step = adapted_plan["steps"][adapted_plan["current_step_index"]]
        self.assertEqual(curr_step["action"], "REMEDIATE")
        self.assertEqual(curr_step["scaffolding"], "HIGH")

    def test_scenario_4_severe_failure_prerequisite_review_trigger(self):
        """
        Learner Persona: Student severely fails a step (score 0.25).
        System must halt forward progress and inject a REVIEW step for prerequisites.
        """
        profile = LearnerProfile(
            learner_id="learner_004_failing",
            name="Diana Learner",
            target_goal="Classification Models & Evaluation Metrics",
            prior_knowledge={}
        )

        plan = self.agent.generate_learning_path(
            learner_profile=profile,
            target_concept_ids=["classification_eval_metrics"]
        )

        feedback = {
            "learner_id": "learner_004_failing",
            "step_id": plan["steps"][0]["step_id"],
            "concept_id": plan["steps"][0]["concept_id"],
            "score": 0.25,
            "confidence_self_rating": 0.2,
            "hints_used": 5,
            "error_tags": ["fundamental_prerequisite_gap"]
        }

        adapted_plan = self.agent.adapt_learning_path(plan, feedback)
        latest_history = adapted_plan["adaptation_history"][-1]
        self.assertEqual(latest_history["new_action"], "REVIEW")

    def test_downstream_payload_export(self):
        """
        Verify export format for downstream modules matches expected schema.
        """
        profile = LearnerProfile(learner_id="test_user", name="Test", target_goal="Python Fundamentals")
        plan = self.agent.generate_learning_path(profile, ["python_basics"])
        payload = self.agent.export_downstream_payload(plan)

        self.assertEqual(payload["version"], "1.0")
        self.assertEqual(payload["agent_id"], "Strategy_Curriculum_Planner_Jetin")
        self.assertIn("active_step", payload)
        self.assertIn("mastered_steps", payload)
        self.assertIn("next_steps", payload)

def run_tests():
    suite = unittest.TestLoader().loadTestsFromTestCase(TestCurriculumPlanningAgent)
    runner = unittest.TextTestRunner(verbosity=2)
    return runner.run(suite)

if __name__ == "__main__":
    run_tests()
