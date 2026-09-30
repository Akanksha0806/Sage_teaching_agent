"""
Mastery Target & Evaluation System.
Defines algorithms for target mastery threshold assignment,
multi-factor mastery calculation, decay functions, and completion checks.
"""

import math
from typing import Dict, Any, Optional
from .models import ConceptNode, PerformanceFeedback, LearnerProfile, PacePreference

class MasteryEvaluator:
    def calculate_target_mastery(self, concept: ConceptNode, learner_profile: LearnerProfile) -> float:
        """
        Dynamically adjusts target mastery threshold based on concept criticality
        and learner goals/pace.
        """
        base_target = concept.default_target_mastery

        # Core foundation concepts demand higher mastery threshold (e.g. 90%)
        if concept.is_core_foundation:
            base_target = max(base_target, 0.90)

        # Fast-track learners might accept 80% mastery for non-core concepts
        if learner_profile.pace_preference == PacePreference.FAST_TRACK and not concept.is_core_foundation:
            base_target = max(0.75, base_target - 0.05)

        return round(base_target, 2)

    def evaluate_effective_mastery(self, feedback: PerformanceFeedback) -> float:
        """
        Computes composite effective mastery score taking into account:
        - raw score (60% weight)
        - self-reported confidence rating (20% weight)
        - hint independence penalty (20% weight)
        """
        raw_score = max(0.0, min(1.0, feedback.score))
        confidence = max(0.0, min(1.0, feedback.confidence_self_rating))

        # Penalty factor for hint usage (each hint reduces independence by 15%)
        hint_penalty = min(1.0, feedback.hints_used * 0.15)
        independence_score = 1.0 - hint_penalty

        effective_score = (raw_score * 0.60) + (confidence * 0.20) + (independence_score * 0.20)
        return round(max(0.0, min(1.0, effective_score)), 3)

    def calculate_mastery_decay(self, initial_mastery: float, days_elapsed: float, half_life_days: float = 30.0) -> float:
        """
        Computes exponential decay in mastery over time (Ebbinghaus forgetting curve approximation).
        """
        decay_constant = math.log(2) / half_life_days
        decayed = initial_mastery * math.exp(-decay_constant * days_elapsed)
        return round(max(0.0, min(1.0, decayed)), 3)

    def is_mastery_achieved(self, effective_mastery: float, target_mastery: float) -> bool:
        """Determines if current effective mastery meets or exceeds the required target."""
        return effective_mastery >= target_mastery
