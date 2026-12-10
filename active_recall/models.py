"""Data models and enums for the active_recall library.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field, asdict
from enum import Enum
from typing import Any, Dict, List, Optional


class DifficultyLevel(str, Enum):
    """Pedagogical difficulty levels based on cognitive depth and Bloom's taxonomy."""
    BEGINNER = "beginner"          # Recall, recognize, define facts
    INTERMEDIATE = "intermediate"  # Understand, apply, compare concepts
    ADVANCED = "advanced"          # Analyze, synthesize, evaluate, edge cases

    @classmethod
    def from_string(cls, value: str) -> DifficultyLevel:
        """Parse string to DifficultyLevel case-insensitively."""
        val = value.strip().lower()
        for level in cls:
            if level.value == val:
                return level
        raise ValueError(f"Unknown difficulty level: '{value}'. Valid options: {[l.value for l in cls]}")


class QuestionType(str, Enum):
    """Supported question formats for active recall practice."""
    FLASHCARD = "flashcard"
    MULTIPLE_CHOICE = "multiple_choice"
    FILL_IN_THE_BLANK = "fill_in_the_blank"
    OPEN_ENDED = "open_ended"
    TRUE_FALSE = "true_false"

    @classmethod
    def from_string(cls, value: str) -> QuestionType:
        """Parse string to QuestionType case-insensitively."""
        normalized = value.strip().lower().replace("-", "_").replace(" ", "_")
        for qtype in cls:
            if qtype.value == normalized:
                return qtype
        raise ValueError(f"Unknown question type: '{value}'. Valid options: {[t.value for t in cls]}")


@dataclass
class StudentMistake:
    """Represents a learner's previous mistake or misconception to target in practice."""
    concept: str
    incorrect_answer: str
    misconception: Optional[str] = None
    question_prompt: Optional[str] = None
    question_type: Optional[QuestionType] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert mistake instance to dictionary representation."""
        data = asdict(self)
        if self.question_type:
            data["question_type"] = self.question_type.value
        return data

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> StudentMistake:
        """Instantiate StudentMistake from dictionary."""
        data_copy = dict(data)
        if isinstance(data_copy.get("question_type"), str):
            data_copy["question_type"] = QuestionType.from_string(data_copy["question_type"])
        return cls(**data_copy)


@dataclass
class Question:
    """Represents a generated active recall question."""
    prompt: str
    question_type: QuestionType
    difficulty: DifficultyLevel
    correct_answer: str
    explanation: str
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    options: Optional[List[str]] = None
    hints: List[str] = field(default_factory=list)
    evaluation_rubric: Optional[List[str]] = None
    target_concept: Optional[str] = None
    targeted_gap: Optional[str] = None
    source_reference: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert question instance to dictionary representation."""
        data = asdict(self)
        data["question_type"] = self.question_type.value
        data["difficulty"] = self.difficulty.value
        return data

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> Question:
        """Instantiate Question from dictionary."""
        data_copy = dict(data)
        if isinstance(data_copy.get("question_type"), str):
            data_copy["question_type"] = QuestionType.from_string(data_copy["question_type"])
        if isinstance(data_copy.get("difficulty"), str):
            data_copy["difficulty"] = DifficultyLevel.from_string(data_copy["difficulty"])
        if "id" not in data_copy or not data_copy["id"]:
            data_copy["id"] = str(uuid.uuid4())
        return cls(**data_copy)


@dataclass
class RecallAssessmentRequest:
    """User submission for assessing an active recall answer."""
    question: Question
    user_answer: str
    time_taken_seconds: Optional[float] = None


@dataclass
class RecallEvaluation:
    """Evaluation result for a learner's recall answer."""
    question_id: str
    user_answer: str
    is_correct: bool
    score: float  # Normalized between 0.0 and 1.0
    feedback: str
    suggested_review: Optional[str] = None
    next_recommended_difficulty: DifficultyLevel = DifficultyLevel.INTERMEDIATE
    concept_notes: Optional[str] = None  # Brief educational note always returned after each answer

    def to_dict(self) -> Dict[str, Any]:
        """Convert evaluation instance to dictionary."""
        data = asdict(self)
        data["next_recommended_difficulty"] = self.next_recommended_difficulty.value
        return data

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> RecallEvaluation:
        """Instantiate RecallEvaluation from dictionary."""
        data_copy = dict(data)
        if isinstance(data_copy.get("next_recommended_difficulty"), str):
            data_copy["next_recommended_difficulty"] = DifficultyLevel.from_string(
                data_copy["next_recommended_difficulty"]
            )
        return cls(**data_copy)


@dataclass
class GenerationConfig:
    """Configuration options for question and practice generation."""
    difficulty: DifficultyLevel = DifficultyLevel.INTERMEDIATE
    question_types: Optional[List[QuestionType]] = None
    num_questions: int = 3
    target_concept: Optional[str] = None
    target_audience: Optional[str] = None
    focus_areas: Optional[List[str]] = None
    learning_gaps: Optional[List[str]] = None
    previous_mistakes: Optional[List[Union[StudentMistake, Dict[str, Any], str]]] = None
    exclude_questions: Optional[List[str]] = None

    def __post_init__(self):
        if self.num_questions < 1:
            raise ValueError("num_questions must be at least 1")
        if self.question_types is None:
            self.question_types = [
                QuestionType.MULTIPLE_CHOICE,
                QuestionType.FLASHCARD,
                QuestionType.OPEN_ENDED,
            ]
        # Normalize previous_mistakes if provided as dicts
        if self.previous_mistakes:
            normalized_mistakes = []
            for item in self.previous_mistakes:
                if isinstance(item, dict):
                    normalized_mistakes.append(StudentMistake.from_dict(item))
                elif isinstance(item, (str, StudentMistake)):
                    normalized_mistakes.append(item)
                else:
                    normalized_mistakes.append(str(item))
            self.previous_mistakes = normalized_mistakes
