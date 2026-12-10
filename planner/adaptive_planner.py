"""
Adaptive Learning-Path Generator & Dynamic Re-router.
Generates initial personalized learning plans from learner context and diagnostic gaps,
and dynamically adapts path structure based on student performance feedback.
"""

import time
import uuid
from typing import List, Dict, Any, Optional
from .models import (
    LearnerProfile,
    DiagnosticResult,
    StructuredLearningPlan,
    LearningPathStep,
    PerformanceFeedback,
    ActionType,
    NodeStatus,
    ScaffoldingLevel
)
from .knowledge_graph import ConceptKnowledgeGraph, get_default_sage_curriculum_graph
from .strategy_engine import StrategyEngine
from .mastery_evaluator import MasteryEvaluator

class AdaptivePlanner:
    def __init__(self, knowledge_graph: Optional[ConceptKnowledgeGraph] = None):
        self.graph = knowledge_graph or get_default_sage_curriculum_graph()
        self.strategy_engine = StrategyEngine()
        self.mastery_evaluator = MasteryEvaluator()

    def generate_learning_plan(
        self,
        learner_profile: LearnerProfile,
        target_concept_ids: List[str],
        diagnostic_result: Optional[DiagnosticResult] = None
    ) -> StructuredLearningPlan:
        """
        Builds a customized, topologically-ordered learning path from learner profile
        and diagnostic results.
        """
        # Validate graph
        if not self.graph.validate_dag():
            raise ValueError("Knowledge Graph contains circular prerequisite dependencies.")

        # Identify prerequisite gaps and concept statuses
        gap_analysis = self.graph.identify_gaps(target_concept_ids, learner_profile, diagnostic_result)
        topo_sequence = gap_analysis["all_required_nodes"]
        mastered_set = {c.concept_id for c in gap_analysis["mastered_concepts"]}

        steps: List[LearningPathStep] = []
        total_minutes = 0

        for idx, concept in enumerate(topo_sequence):
            cid = concept.concept_id

            # Determine existing mastery score
            existing_mastery = 0.0
            if cid in learner_profile.prior_knowledge:
                existing_mastery = learner_profile.prior_knowledge[cid]
            if diagnostic_result and cid in diagnostic_result.assessed_concepts:
                existing_mastery = max(existing_mastery, diagnostic_result.assessed_concepts[cid].score)

            # Check if prerequisites are met
            prereqs = concept.prerequisites
            has_unmet_prereqs = any(p not in mastered_set for p in prereqs)

            # Determine strategy
            action, scaffolding, strategy_desc, resources = self.strategy_engine.determine_initial_step_strategy(
                concept=concept,
                learner_profile=learner_profile,
                existing_mastery=existing_mastery,
                has_prereq_gaps=has_unmet_prereqs
            )

            # Calculate target mastery
            target_mastery = self.mastery_evaluator.calculate_target_mastery(concept, learner_profile)

            # Status determination
            if cid in mastered_set:
                status = NodeStatus.MASTERED
            elif not has_unmet_prereqs and len(steps) == 0:
                status = NodeStatus.READY
            elif not has_unmet_prereqs and all(
                s.status in [NodeStatus.MASTERED, NodeStatus.SKIPPED] for s in steps if s.concept_id in prereqs
            ):
                status = NodeStatus.READY
            else:
                status = NodeStatus.LOCKED

            # If first ready step, keep unlocked
            step = LearningPathStep(
                step_id=f"step_{idx+1}_{cid}",
                concept_id=cid,
                concept_title=concept.title,
                action=action,
                difficulty_level=concept.difficulty_level,
                scaffolding=scaffolding,
                teaching_strategy=strategy_desc,
                target_mastery=target_mastery,
                current_mastery=existing_mastery,
                status=status,
                estimated_minutes=concept.estimated_minutes,
                prerequisite_ids=concept.prerequisites,
                resource_recommendations=resources,
                assessment_criteria=f"Achieve >={int(target_mastery*100)}% on {concept.bloom_taxonomy_level} assessment."
            )
            steps.append(step)
            if status != NodeStatus.MASTERED:
                total_minutes += concept.estimated_minutes

        # Ensure at least the first non-mastered step is READY
        ready_found = False
        for s in steps:
            if s.status == NodeStatus.READY:
                ready_found = True
                break
        if not ready_found:
            for s in steps:
                if s.status == NodeStatus.LOCKED:
                    s.status = NodeStatus.READY
                    break

        plan = StructuredLearningPlan(
            plan_id=f"plan_{uuid.uuid4().hex[:8]}",
            learner_id=learner_profile.learner_id,
            target_goal=learner_profile.target_goal,
            created_at=time.strftime("%Y-%m-%d %H:%M:%S"),
            steps=steps,
            total_estimated_hours=total_minutes / 60.0,
            current_step_index=self._find_next_active_index(steps)
        )

        return plan

    def adapt_learning_plan(
        self,
        plan: StructuredLearningPlan,
        feedback: PerformanceFeedback
    ) -> StructuredLearningPlan:
        """
        Dynamically adjusts an existing learning plan based on real-time student performance feedback.
        """
        curr_idx = plan.current_step_index
        if curr_idx >= len(plan.steps):
            return plan

        curr_step = plan.steps[curr_idx]
        concept = self.graph.get_concept(curr_step.concept_id)

        # Calculate composite effective mastery
        effective_mastery = self.mastery_evaluator.evaluate_effective_mastery(feedback)
        curr_step.current_mastery = effective_mastery

        # Determine adaptive action
        new_action, new_scaffolding, strategy_notes, adj_diff, notes = self.strategy_engine.determine_adaptive_action(
            concept=concept,
            learner_profile=LearnerProfile(learner_id=plan.learner_id, name="", target_goal=plan.target_goal),
            feedback=feedback,
            target_mastery=curr_step.target_mastery
        )

        log_entry = {
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "step_id": curr_step.step_id,
            "concept_id": curr_step.concept_id,
            "previous_action": curr_step.action.value,
            "new_action": new_action.value,
            "score_achieved": feedback.score,
            "effective_mastery": effective_mastery,
            "notes": notes
        }
        plan.adaptation_history.append(log_entry)

        # Case 1: Concept Mastered -> Advance
        if new_action == ActionType.ADVANCE:
            curr_step.status = NodeStatus.MASTERED
            curr_step.notes_or_remediation = f"Mastered with score {int(effective_mastery*100)}%."
            
            # Unlock next steps
            self._unlock_eligible_steps(plan.steps)
            plan.current_step_index = self._find_next_active_index(plan.steps)

        # Case 2: Practice Required -> Retain Step with updated parameters
        elif new_action == ActionType.PRACTICE:
            curr_step.action = ActionType.PRACTICE
            curr_step.scaffolding = new_scaffolding
            curr_step.teaching_strategy = strategy_notes
            curr_step.status = NodeStatus.IN_PROGRESS
            curr_step.notes_or_remediation = notes

        # Case 3: Remediation Required -> Insert remediation step
        elif new_action == ActionType.REMEDIATE:
            remediation_step = LearningPathStep(
                step_id=f"remediate_{uuid.uuid4().hex[:6]}_{curr_step.concept_id}",
                concept_id=curr_step.concept_id,
                concept_title=f"Remediation: {curr_step.concept_title}",
                action=ActionType.REMEDIATE,
                difficulty_level=adj_diff,
                scaffolding=ScaffoldingLevel.HIGH,
                teaching_strategy=f"Targeted remediation focused on error patterns: {', '.join(feedback.error_tags)}",
                target_mastery=curr_step.target_mastery,
                current_mastery=effective_mastery,
                status=NodeStatus.READY,
                estimated_minutes=20,
                prerequisite_ids=curr_step.prerequisite_ids,
                resource_recommendations=[f"Guided Remediation Lab for {curr_step.concept_title}"],
                assessment_criteria=f"Re-evaluate core concept understanding for {curr_step.concept_title}.",
                notes_or_remediation=f"Inserted due to score {int(feedback.score*100)}% and error tags: {feedback.error_tags}"
            )

            curr_step.status = NodeStatus.LOCKED
            plan.steps.insert(curr_idx, remediation_step)

        # Case 4: Prerequisite Failure -> Inject Review step for missing prerequisite
        elif new_action == ActionType.REVIEW:
            failed_prereq_id = curr_step.prerequisite_ids[0] if curr_step.prerequisite_ids else curr_step.concept_id
            prereq_concept = self.graph.get_concept(failed_prereq_id)
            prereq_title = prereq_concept.title if prereq_concept else failed_prereq_id

            # Check if a review step for this concept already exists in the plan
            # to prevent duplicate "Prerequisite Review" entries
            existing_review = any(
                s.concept_id == failed_prereq_id and s.action == ActionType.REVIEW
                for s in plan.steps
            )
            
            if existing_review:
                # Just lock the current step and let the existing review step handle it
                curr_step.status = NodeStatus.LOCKED
            else:
                review_step = LearningPathStep(
                    step_id=f"review_{uuid.uuid4().hex[:6]}_{failed_prereq_id}",
                    concept_id=failed_prereq_id,
                    concept_title=f"Prerequisite Review: {prereq_title}",
                    action=ActionType.REVIEW,
                    difficulty_level=max(1, curr_step.difficulty_level - 1),
                    scaffolding=ScaffoldingLevel.HIGH,
                    teaching_strategy=f"Review foundational prerequisites for {curr_step.concept_title}.",
                    target_mastery=0.85,
                    current_mastery=0.40,
                    status=NodeStatus.READY,
                    estimated_minutes=25,
                    prerequisite_ids=[],
                    resource_recommendations=[f"Refresher Guide: {prereq_title}"],
                    assessment_criteria="Verify baseline readiness before returning to main path.",
                    notes_or_remediation="Inserted due to prerequisite failure detection."
                )

                curr_step.status = NodeStatus.LOCKED
                plan.steps.insert(curr_idx, review_step)

        return plan

    def _find_next_active_index(self, steps: List[LearningPathStep]) -> int:
        for idx, step in enumerate(steps):
            if step.status in [NodeStatus.READY, NodeStatus.IN_PROGRESS]:
                return idx
        return len(steps)

    def _unlock_eligible_steps(self, steps: List[LearningPathStep]) -> None:
        mastered_ids = {s.concept_id for s in steps if s.status == NodeStatus.MASTERED}
        for step in steps:
            if step.status == NodeStatus.LOCKED:
                if all(p in mastered_ids for p in step.prerequisite_ids):
                    step.status = NodeStatus.READY
