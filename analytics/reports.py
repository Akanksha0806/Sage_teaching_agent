"""Structured aggregate reports for learner and topic performance."""

from dataclasses import asdict, dataclass
from statistics import mean
from typing import Any, Iterable, Optional

from .metrics import (
    accuracy,
    attempts_to_mastery,
    average_retention_rate,
    error_rate,
    grouped_by_learner_concept,
    hint_dependency,
    learning_improvement,
    mastery_rate,
    time_to_mastery,
)
from .models import AnalyticsRecord


def _average(values: Iterable[Optional[float]]) -> Optional[float]:
    known = [value for value in values if value is not None]
    return mean(known) if known else None


@dataclass
class SystemLearningReport:
    """JSON-ready aggregate report; unavailable averages are represented by None."""

    learner_count: int
    assessment_count: int
    average_pre_test_score: Optional[float]
    average_post_test_score: Optional[float]
    average_improvement: Optional[float]
    average_accuracy: Optional[float]
    average_score: Optional[float]
    average_attempts: Optional[float]
    average_error_rate: Optional[float]
    average_hint_dependency: Optional[float]
    mastery_rate: Optional[float]
    average_attempts_to_mastery: Optional[float]
    average_time_to_mastery_seconds: Optional[float]
    retention_rate: Optional[float]
    topics: dict[str, dict[str, Any]]

    def to_dict(self) -> dict[str, Any]:
        """Return standard Python values suitable for JSON serialization."""
        return asdict(self)


def _build_summary(records: list[AnalyticsRecord]) -> dict[str, Any]:
    attempts_per_mastered_group = []
    time_per_mastered_group = []
    for group in grouped_by_learner_concept(records).values():
        attempts = attempts_to_mastery(group)
        elapsed = time_to_mastery(group)
        if attempts is not None:
            attempts_per_mastered_group.append(attempts)
        if elapsed is not None:
            time_per_mastered_group.append(elapsed)

    assessed = [
        record for record in records
        if record.score is not None
        or record.pre_test_score is not None
        or record.post_test_score is not None
    ]
    return {
        "learner_count": len({record.learner_id for record in records}),
        "assessment_count": len(assessed),
        "average_pre_test_score": _average(record.pre_test_score for record in records),
        "average_post_test_score": _average(record.post_test_score for record in records),
        "average_improvement": _average(learning_improvement(record) for record in records),
        "average_accuracy": _average(accuracy(record) for record in records),
        "average_score": _average(record.score for record in records),
        "average_attempts": _average(
            float(record.attempts) if record.attempts is not None else None
            for record in records
        ),
        "average_error_rate": _average(error_rate(record) for record in records),
        "average_hint_dependency": hint_dependency(records),
        "mastery_rate": mastery_rate(records),
        "average_attempts_to_mastery": _average(
            float(value) for value in attempts_per_mastered_group
        ),
        "average_time_to_mastery_seconds": _average(time_per_mastered_group),
        "retention_rate": average_retention_rate(records),
    }


def build_system_report(records: Iterable[AnalyticsRecord]) -> SystemLearningReport:
    """Aggregate records into system-level and topic-level metrics.

    Score averages ignore missing values. Mastery rate uses records with both a
    mastery score and target. Attempts/time to mastery are averaged per learner and
    concept only when mastery is reached; incomplete active-time data is excluded.
    """
    items = list(records)
    summary = _build_summary(items)
    topics: dict[str, dict[str, Any]] = {}
    topic_names = sorted({record.topic or record.concept_id for record in items})
    for topic_name in topic_names:
        topic_records = [
            record for record in items if (record.topic or record.concept_id) == topic_name
        ]
        topics[topic_name] = _build_summary(topic_records)

    return SystemLearningReport(**summary, topics=topics)


def sample_dashboard_data() -> dict[str, Any]:
    """Return a small deterministic sample report for dashboard consumers."""
    records = [
        AnalyticsRecord(
            learner_id="learner-001", concept_id="binary_search_trees",
            topic="Binary Search Trees", pre_test_score=0.45,
            post_test_score=0.82, score=0.82, attempts=4,
            correct_attempts=3, incorrect_attempts=1, hints_used=2,
            mastery=0.82, mastery_threshold=0.8, time_spent_seconds=1800,
            retention_baseline_score=0.82, review_score=0.74,
        ),
        AnalyticsRecord(
            learner_id="learner-002", concept_id="binary_search_trees",
            topic="Binary Search Trees", pre_test_score=0.6,
            post_test_score=0.9, score=0.9, attempts=3,
            correct_attempts=3, incorrect_attempts=0, hints_used=0,
            mastery=0.9, mastery_threshold=0.85, time_spent_seconds=1200,
            retention_baseline_score=0.9, review_score=0.86,
        ),
    ]
    return build_system_report(records).to_dict()