"""
Strategy & Curriculum Planning Agent (Main Entry Point).
High-level agent wrapper providing API methods for path generation,
adaptation, mastery target lookup, and downstream JSON export.
"""

import json
from typing import Dict, Any, List, Union, Optional
from .models import (
    LearnerProfile,
    DiagnosticResult,
    StructuredLearningPlan,
    PerformanceFeedback,
    DiagnosticConceptResult
)
from .knowledge_graph import ConceptKnowledgeGraph, get_default_ai_ml_curriculum_graph
from .adaptive_planner import AdaptivePlanner
from .mastery_evaluator import MasteryEvaluator

class StrategyCurriculumAgent:
    """
    Adaptive Strategy & Curriculum Planning Agent assigned to Jetin.
    Converts learner profile and diagnostic results into a structured, step-by-step learning path.
    """
    def __init__(self, knowledge_graph: Optional[ConceptKnowledgeGraph] = None):
        self.graph = knowledge_graph or get_default_ai_ml_curriculum_graph()
        self.planner = AdaptivePlanner(knowledge_graph=self.graph)
        self.mastery_evaluator = MasteryEvaluator()

    def generate_learning_path(
        self,
        learner_profile: Union[LearnerProfile, Dict[str, Any]],
        target_concept_ids: List[str],
        diagnostic_result: Optional[Union[DiagnosticResult, Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        """
        Generates a personalized, step-by-step learning path.
        Accepts dicts or dataclass objects, returns dict ready for downstream modules.
        """
        profile_obj = (
            LearnerProfile.from_dict(learner_profile)
            if isinstance(learner_profile, dict)
            else learner_profile
        )

        diag_obj = None
        if diagnostic_result:
            if isinstance(diagnostic_result, dict):
                assessed = {}
                for k, v in diagnostic_result.get("assessed_concepts", {}).items():
                    assessed[k] = DiagnosticConceptResult(**v) if isinstance(v, dict) else v
                diag_obj = DiagnosticResult(
                    learner_id=diagnostic_result.get("learner_id", profile_obj.learner_id),
                    assessed_concepts=assessed,
                    prerequisite_gaps=diagnostic_result.get("prerequisite_gaps", []),
                    identified_strengths=diagnostic_result.get("identified_strengths", []),
                    overall_readiness_score=diagnostic_result.get("overall_readiness_score", 0.5)
                )
            else:
                diag_obj = diagnostic_result

        plan = self.planner.generate_learning_plan(
            learner_profile=profile_obj,
            target_concept_ids=target_concept_ids,
            diagnostic_result=diag_obj
        )

        return plan.to_dict()

    def adapt_learning_path(
        self,
        current_plan: Union[StructuredLearningPlan, Dict[str, Any]],
        feedback: Union[PerformanceFeedback, Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Adapts an existing learning plan based on real-time performance feedback.
        """
        # Reconstruct plan object if passed as dict
        if isinstance(current_plan, dict):
            # Parse dict into StructuredLearningPlan
            steps_data = current_plan.get("steps", [])
            from .models import LearningPathStep
            steps_objs = [LearningPathStep.from_dict(s) for s in steps_data]
            plan_obj = StructuredLearningPlan(
                plan_id=current_plan["plan_id"],
                learner_id=current_plan["learner_id"],
                target_goal=current_plan["target_goal"],
                created_at=current_plan["created_at"],
                steps=steps_objs,
                total_estimated_hours=current_plan.get("total_estimated_hours", 0.0),
                current_step_index=current_plan.get("current_step_index", 0),
                adaptation_history=current_plan.get("adaptation_history", [])
            )
        else:
            plan_obj = current_plan

        feedback_obj = PerformanceFeedback(**feedback) if isinstance(feedback, dict) else feedback

        adapted_plan = self.planner.adapt_learning_plan(plan_obj, feedback_obj)
        return adapted_plan.to_dict()

    def export_downstream_payload(self, plan_dict: Dict[str, Any]) -> Dict[str, Any]:
        """
        Exports standardized JSON payload format consumed by downstream delivery & assessment agents.
        """
        steps = plan_dict.get("steps", [])
        active_step = steps[plan_dict.get("current_step_index", 0)] if steps and plan_dict.get("current_step_index", 0) < len(steps) else None

        return {
            "version": "1.0",
            "agent_id": "Strategy_Curriculum_Planner_Jetin",
            "learner_id": plan_dict.get("learner_id"),
            "plan_id": plan_dict.get("plan_id"),
            "target_goal": plan_dict.get("target_goal"),
            "total_estimated_hours": plan_dict.get("total_estimated_hours"),
            "active_step": active_step,
            "next_steps": [s for s in steps if s.get("status") in ["READY", "LOCKED"] and s != active_step],
            "mastered_steps": [s for s in steps if s.get("status") == "MASTERED"],
            "adaptation_history": plan_dict.get("adaptation_history", [])
        }

    def get_available_concepts(self) -> List[Dict[str, Any]]:
        """Returns all concepts registered in the knowledge graph."""
        return [c.to_dict() for c in self.graph.nodes.values()]

    def get_mastery_targets(self, learner_profile: LearnerProfile) -> Dict[str, float]:
        """Returns defined target mastery thresholds for all concepts in the graph."""
        targets = {}
        for cid, concept in self.graph.nodes.items():
            targets[cid] = self.mastery_evaluator.calculate_target_mastery(concept, learner_profile)
        return targets
