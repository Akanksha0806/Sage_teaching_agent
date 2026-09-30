"""Analytics event model; scores are normalized to the inclusive range [0, 1]."""

from dataclasses import asdict, dataclass, field
from datetime import datetime
import math
from typing import Any, Optional


@dataclass
class AnalyticsRecord:
    """One learner/concept/session observation assembled from existing outputs.

    Attempt and hint counts describe this record's session/event. Score fields are
    optional because diagnostics, feedback, and planner history expose different
    subsets of data. ``time_spent_seconds`` is elapsed active time, not wall-clock
    duration inferred from timestamps.
    """

    learner_id: str
    concept_id: str
    session_id: Optional[str] = None
    topic: Optional[str] = None
    pre_test_score: Optional[float] = None
    post_test_score: Optional[float] = None
    score: Optional[float] = None
    attempts: Optional[int] = 0
    correct_attempts: Optional[int] = None
    incorrect_attempts: Optional[int] = None
    hints_used: Optional[int] = None
    mastery: Optional[float] = None
    mastery_threshold: Optional[float] = None
    timestamp: Optional[datetime | str] = None
    started_at: Optional[datetime | str] = None
    completed_at: Optional[datetime | str] = None
    time_spent_seconds: Optional[float] = None
    retention_baseline_score: Optional[float] = None
    review_score: Optional[float] = None
    review_timestamp: Optional[datetime | str] = None
    error_tags: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not self.learner_id:
            raise ValueError("learner_id must not be empty")
        if not self.concept_id:
            raise ValueError("concept_id must not be empty")

        for name in (
            "pre_test_score",
            "post_test_score",
            "score",
            "mastery",
            "mastery_threshold",
            "retention_baseline_score",
            "review_score",
        ):
            value = getattr(self, name)
            if value is not None and (not math.isfinite(value) or not 0.0 <= value <= 1.0):
                raise ValueError(f"{name} must be a finite score between 0 and 1")

        for name in ("attempts", "correct_attempts", "incorrect_attempts", "hints_used"):
            value = getattr(self, name)
            if value is not None and (isinstance(value, bool) or value < 0):
                raise ValueError(f"{name} must be a non-negative integer or None")
            if value is not None and not isinstance(value, int):
                raise ValueError(f"{name} must be a non-negative integer or None")

        known_attempt_results = (self.correct_attempts or 0) + (self.incorrect_attempts or 0)
        if self.attempts is not None and known_attempt_results > self.attempts:
            raise ValueError("correct_attempts + incorrect_attempts cannot exceed attempts")

        if self.time_spent_seconds is not None and (
            not math.isfinite(self.time_spent_seconds) or self.time_spent_seconds < 0
        ):
            raise ValueError("time_spent_seconds must be finite and non-negative")

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-friendly representation, serializing datetimes as ISO text."""
        data = asdict(self)
        for name in ("timestamp", "started_at", "completed_at", "review_timestamp"):
            value = data[name]
            if isinstance(value, datetime):
                data[name] = value.isoformat()
        return data