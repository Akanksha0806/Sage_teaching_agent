"""Difficulty progression and Bloom's taxonomy pedagogical engine.
"""

from __future__ import annotations

from typing import List, Optional
from active_recall.models import DifficultyLevel, RecallEvaluation
from active_recall.exceptions import InvalidDifficultyError


class DifficultyEngine:
    """Manages cognitive difficulty tiers, pedagogical depth, and adaptive progression."""

    BLOOM_TAXONOMY_DESCRIPTIONS = {
        DifficultyLevel.BEGINNER: (
            "Remember & Understand: Tests foundational recall of facts, definitions, "
            "terminology, and key concepts without heavy inference."
        ),
        DifficultyLevel.INTERMEDIATE: (
            "Apply & Compare: Requires connecting concepts, explaining 'how' and 'why', "
            "applying rules to straightforward scenarios, and distinguishing related ideas."
        ),
        DifficultyLevel.ADVANCED: (
            "Analyze & Synthesize: Evaluates edge cases, system trade-offs, debugging, "
            "critique, cross-domain synthesis, and deep causal reasoning."
        ),
    }

    QUESTION_PROMPT_GUIDANCE = {
        DifficultyLevel.BEGINNER: (
            "- Focus on clear definitions, key terms, and core properties.\n"
            "- Avoid ambiguity or deceptive trick options.\n"
            "- Keep questions direct and verifiable."
        ),
        DifficultyLevel.INTERMEDIATE: (
            "- Use realistic mini-scenarios or code/domain examples.\n"
            "- Ask why a specific method/concept is chosen over an alternative.\n"
            "- Test cause-and-effect relationships."
        ),
        DifficultyLevel.ADVANCED: (
            "- Test complex failure modes, performance trade-offs, and subtle edge cases.\n"
            "- Formulate multi-step reasoning questions.\n"
            "- Require the student to critique or optimize a non-trivial situation."
        ),
    }

    def __init__(
        self,
        promotion_threshold: float = 0.80,
        demotion_threshold: float = 0.50,
        streak_requirement: int = 2,
    ):
        """
        Initialize the difficulty engine with customizable progression thresholds.

        :param promotion_threshold: Score (0-1) above which an answer counts towards promotion.
        :param demotion_threshold: Score (0-1) below which an answer counts towards demotion.
        :param streak_requirement: Number of consecutive scores needed to trigger difficulty change.
        """
        self.promotion_threshold = promotion_threshold
        self.demotion_threshold = demotion_threshold
        self.streak_requirement = streak_requirement

    def get_bloom_description(self, level: DifficultyLevel) -> str:
        """Return the pedagogical description for the given difficulty level."""
        if not isinstance(level, DifficultyLevel):
            try:
                level = DifficultyLevel.from_string(str(level))
            except ValueError as e:
                raise InvalidDifficultyError(str(e)) from e
        return self.BLOOM_TAXONOMY_DESCRIPTIONS[level]

    def get_guidance(self, level: DifficultyLevel) -> str:
        """Return generator prompt guidance for crafting questions at this level."""
        if not isinstance(level, DifficultyLevel):
            try:
                level = DifficultyLevel.from_string(str(level))
            except ValueError as e:
                raise InvalidDifficultyError(str(e)) from e
        return self.QUESTION_PROMPT_GUIDANCE[level]

    def calculate_streak(self, history: List[RecallEvaluation]) -> int:
        """
        Calculate the current streak of high or low performance.
        Returns a positive integer for high scores streak, negative for low scores streak, or 0.
        """
        if not history:
            return 0

        # Look from the most recent evaluation backward
        streak = 0
        is_positive: Optional[bool] = None

        for eval_item in reversed(history):
            if eval_item.score >= self.promotion_threshold:
                if is_positive is None:
                    is_positive = True
                if is_positive:
                    streak += 1
                else:
                    break
            elif eval_item.score <= self.demotion_threshold:
                if is_positive is None:
                    is_positive = False
                if not is_positive:
                    streak -= 1
                else:
                    break
            else:
                # Moderate score breaks streak
                break

        return streak

    def calculate_mastery_score(self, history: List[RecallEvaluation]) -> float:
        """
        Compute an exponential moving average (EMA) mastery score (0.0 to 1.0)
        giving higher weight to recent performance.
        """
        if not history:
            return 0.0

        alpha = 0.35
        ema = history[0].score
        for item in history[1:]:
            ema = alpha * item.score + (1 - alpha) * ema

        return round(float(ema), 3)

    def calculate_next_difficulty(
        self,
        current_difficulty: DifficultyLevel,
        history: List[RecallEvaluation],
    ) -> DifficultyLevel:
        """
        Determine the next recommended difficulty level based on recent performance history.
        """
        if not history:
            return current_difficulty

        streak = self.calculate_streak(history)

        # Check for promotion
        if streak >= self.streak_requirement:
            if current_difficulty == DifficultyLevel.BEGINNER:
                return DifficultyLevel.INTERMEDIATE
            elif current_difficulty == DifficultyLevel.INTERMEDIATE:
                return DifficultyLevel.ADVANCED
            else:
                return DifficultyLevel.ADVANCED

        # Check for demotion
        if streak <= -self.streak_requirement:
            if current_difficulty == DifficultyLevel.ADVANCED:
                return DifficultyLevel.INTERMEDIATE
            elif current_difficulty == DifficultyLevel.INTERMEDIATE:
                return DifficultyLevel.BEGINNER
            else:
                return DifficultyLevel.BEGINNER

        return current_difficulty
