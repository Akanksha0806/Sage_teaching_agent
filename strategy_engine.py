"""
Pedagogical Teaching Strategy Engine.
Determines optimal teaching actions (TEACH, PRACTICE, REVIEW, REMEDIATE, ADVANCE),
scaffolding levels, difficulty adjustments, and strategy directives based on
learner profile, concept metadata, and diagnostic feedback.
"""

from typing import Dict, Any, List, Tuple
from .models import (
    LearnerProfile,
    ConceptNode,
    ActionType,
    ScaffoldingLevel,
    LearningStyle,
    PacePreference,
    PerformanceFeedback
)

class StrategyEngine:
    def determine_initial_step_strategy(
        self,
        concept: ConceptNode,
        learner_profile: LearnerProfile,
        existing_mastery: float = 0.0,
        has_prereq_gaps: bool = False
    ) -> Tuple[ActionType, ScaffoldingLevel, str, List[str]]:
        """
        Determines action type, scaffolding, teaching strategy description,
        and resource recommendations for an initial path node.
        """
        # Default strategy mapping based on mastery & prerequisite health
        if has_prereq_gaps:
            action = ActionType.REVIEW
            scaffolding = ScaffoldingLevel.HIGH
            strategy_desc = f"Review foundational prerequisites before engaging with {concept.title}."
        elif existing_mastery >= concept.default_target_mastery:
            action = ActionType.ADVANCE
            scaffolding = ScaffoldingLevel.LOW
            strategy_desc = f"Concept '{concept.title}' is already mastered ({int(existing_mastery*100)}%). Move to next concept."
        elif existing_mastery >= 0.50:
            action = ActionType.PRACTICE
            scaffolding = ScaffoldingLevel.MEDIUM
            strategy_desc = f"Build mastery in '{concept.title}' through targeted problem solving and exercises."
        else:
            action = ActionType.TEACH
            scaffolding = ScaffoldingLevel.HIGH if learner_profile.background_experience in ["Beginner", "Novice"] else ScaffoldingLevel.MEDIUM
            strategy_desc = f"Introduce core principles of '{concept.title}' tailored to {learner_profile.learning_style.value} learning style."

        # Enhance strategy descriptor based on learning style
        style_notes = {
            LearningStyle.VISUAL: "Incorporate interactive visual diagrams, flowcharts, and mind maps.",
            LearningStyle.SOCRATIC: "Use question-driven discovery prompts to guide conceptual understanding.",
            LearningStyle.HANDS_ON: "Provide executable code notebooks and practical interactive exercises.",
            LearningStyle.DIRECT: "Deliver concise structured reference material and immediate practice.",
            LearningStyle.PROJECT_BASED: "Frame concepts around a mini end-to-end real-world project task."
        }
        
        full_strategy = f"{strategy_desc} {style_notes.get(learner_profile.learning_style, '')}"

        # Resources tailored to concept & style
        resources = self._generate_resource_recommendations(concept, learner_profile.learning_style, action)

        return action, scaffolding, full_strategy, resources

    def determine_adaptive_action(
        self,
        concept: ConceptNode,
        learner_profile: LearnerProfile,
        feedback: PerformanceFeedback,
        target_mastery: float
    ) -> Tuple[ActionType, ScaffoldingLevel, str, int, str]:
        """
        Adapts the next action based on real-time performance feedback on a step.
        Returns: (new_action, new_scaffolding, strategy_notes, adjusted_difficulty, notes)
        """
        score = feedback.score
        hints_used = feedback.hints_used
        difficulty = concept.difficulty_level

        # High performance -> Mastered / Advance
        if score >= target_mastery and hints_used <= 1:
            new_action = ActionType.ADVANCE
            new_scaffolding = ScaffoldingLevel.NONE
            strategy_notes = "Mastery target achieved with high independence. Advancing to next node."
            adjusted_diff = min(5, difficulty + 1 if learner_profile.pace_preference == PacePreference.FAST_TRACK else difficulty)
            notes = "Mastered successfully."

        # Severe failure -> Review Prerequisites
        elif score < 0.40:
            new_action = ActionType.REVIEW
            new_scaffolding = ScaffoldingLevel.HIGH
            strategy_notes = f"Critical score drop ({int(score*100)}%). Halting forward progression to review foundational prerequisite nodes."
            adjusted_diff = max(1, difficulty - 1)
            notes = "Prerequisite weakness identified. Re-routing path."

        # Low performance or high hint dependency -> Remediate
        elif score < 0.65 or hints_used >= 3:
            new_action = ActionType.REMEDIATE
            new_scaffolding = ScaffoldingLevel.HIGH
            strategy_notes = f"Performance score ({int(score*100)}%) below target with hint reliance. Breakdown concept into simpler sub-tasks."
            adjusted_diff = max(1, difficulty - 1)
            notes = f"Remediation triggered due to error patterns: {', '.join(feedback.error_tags) if feedback.error_tags else 'conceptual confusion'}."

        # Moderate performance -> Practice / Consolidate
        else:
            new_action = ActionType.PRACTICE
            new_scaffolding = ScaffoldingLevel.MEDIUM
            strategy_notes = f"Score of {int(score*100)}% indicates partial mastery. Provide additional application exercises with hint support."
            adjusted_diff = difficulty
            notes = "Target mastery not yet reached; continuing practice."

        return new_action, new_scaffolding, strategy_notes, adjusted_diff, notes

    def _generate_resource_recommendations(
        self,
        concept: ConceptNode,
        style: LearningStyle,
        action: ActionType
    ) -> List[str]:
        base_resources = [
            f"Interactive Module: {concept.title} Core Concepts",
            f"Cheat Sheet & Quick Reference: {concept.title}"
        ]

        if style == LearningStyle.HANDS_ON:
            base_resources.append(f"Jupyter Notebook Sandbox: {concept.title} Lab")
        elif style == LearningStyle.VISUAL:
            base_resources.append(f"Visual Diagram & Architecture Walkthrough: {concept.title}")
        elif style == LearningStyle.SOCRATIC:
            base_resources.append(f"Guided Questioning & Problem Decomposition Guide: {concept.title}")

        if action == ActionType.PRACTICE:
            base_resources.append(f"Problem Set & Automated Evaluator: {concept.title}")
        elif action == ActionType.REMEDIATE:
            base_resources.append(f"Remediation Breakdown Video: {concept.title} Step-by-Step")

        return base_resources
