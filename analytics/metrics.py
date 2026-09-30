"""Per-record and collection metrics for analytics records."""

from datetime import datetime
from collections import defaultdict
from typing import Iterable, Optional

from .models import AnalyticsRecord


def score(record: AnalyticsRecord, phase: str = "performance") -> Optional[float]:
    """Return a normalized score for ``pre``, ``post``, or ``performance``.

    ``performance`` prefers the directly observed score, then the post-test score.
    """
    fields = {
        "pre": record.pre_test_score,
        "post": record.post_test_score,
        "performance": record.score if record.score is not None else record.post_test_score,
    }
    if phase not in fields:
        raise ValueError("phase must be 'pre', 'post', or 'performance'")
    return fields[phase]


def accuracy(record: AnalyticsRecord) -> Optional[float]:
    """Return correct / (correct + incorrect); unknown or zero results yield None."""
    if record.correct_attempts is None or record.incorrect_attempts is None:
        return None
    total = record.correct_attempts + record.incorrect_attempts
    return record.correct_attempts / total if total else None


def learning_improvement(record: AnalyticsRecord) -> Optional[float]:
    """Return post-test minus pre-test score in normalized score points."""
    if record.pre_test_score is None or record.post_test_score is None:
        return None
    return record.post_test_score - record.pre_test_score


def error_rate(record: AnalyticsRecord) -> Optional[float]:
    """Return incorrect attempts / attempts when the denominator is known.

    If incorrect attempts are absent but correct attempts are known, the remainder
    of the total attempt count is treated as incorrect. Incomplete counts otherwise
    produce None rather than an invented rate.
    """
    if record.attempts is None or record.attempts == 0:
        return None
    incorrect = record.incorrect_attempts
    if incorrect is None and record.correct_attempts is not None:
        incorrect = record.attempts - record.correct_attempts
    if incorrect is None or incorrect > record.attempts:
        return None
    return incorrect / record.attempts


def attempt_count(records: Iterable[AnalyticsRecord]) -> int:
    """Return the sum of known attempt counts; empty input returns zero."""
    return sum(record.attempts or 0 for record in records)


def hints_used(records: Iterable[AnalyticsRecord]) -> int:
    """Return the sum of known hints; missing counts are excluded."""
    return sum(record.hints_used or 0 for record in records)


def hint_dependency(records: Iterable[AnalyticsRecord]) -> Optional[float]:
    """Return known hints / known attempts, a hints-per-attempt dependency rate.

    This measure can exceed 1 when multiple hints are used per attempt. Records
    lacking either count are excluded; no known attempts yields None.
    """
    known = [record for record in records if record.hints_used is not None and record.attempts]
    total_attempts = sum(record.attempts or 0 for record in known)
    if total_attempts == 0:
        return None
    return sum(record.hints_used or 0 for record in known) / total_attempts


def _timestamp_key(value: Optional[datetime | str]) -> Optional[datetime]:
    if isinstance(value, datetime):
        return value
    if isinstance(value, str):
        try:
            return datetime.fromisoformat(value)
        except ValueError:
            return None
    return None


def ordered_records(records: Iterable[AnalyticsRecord]) -> list[AnalyticsRecord]:
    """Sort by timestamp when every timestamp parses; otherwise preserve input order."""
    result = list(records)
    keys = [_timestamp_key(record.timestamp) for record in result]
    if result and all(key is not None for key in keys):
        return [record for _, record in sorted(zip(keys, result), key=lambda pair: pair[0])]
    return result


def mastery_progression(records: Iterable[AnalyticsRecord]) -> list[tuple[Optional[str], float]]:
    """Return timestamp/mastery observations in known chronological order.

    If any timestamp is absent or malformed, source order is retained. Records
    without a mastery value are omitted.
    """
    progression = []
    for record in ordered_records(records):
        if record.mastery is not None:
            timestamp = record.timestamp
            if isinstance(timestamp, datetime):
                timestamp = timestamp.isoformat()
            progression.append((timestamp, record.mastery))
    return progression


def mastery_rate(records: Iterable[AnalyticsRecord]) -> Optional[float]:
    """Return mastered observations / observations with a known target."""
    assessed = [
        record for record in records
        if record.mastery is not None and record.mastery_threshold is not None
    ]
    if not assessed:
        return None
    return sum(record.mastery >= record.mastery_threshold for record in assessed) / len(assessed)


def _reached_mastery(record: AnalyticsRecord, threshold: Optional[float]) -> bool:
    target = threshold if threshold is not None else record.mastery_threshold
    return record.mastery is not None and target is not None and record.mastery >= target


def attempts_to_mastery(
    records: Iterable[AnalyticsRecord], threshold: Optional[float] = None
) -> Optional[int]:
    """Sum attempts through first mastery; return None if not achieved or unknown."""
    total = 0
    for record in ordered_records(records):
        if record.attempts is None:
            return None
        total += record.attempts
        if _reached_mastery(record, threshold):
            return total
    return None


def time_to_mastery(
    records: Iterable[AnalyticsRecord], threshold: Optional[float] = None
) -> Optional[float]:
    """Sum active seconds through first mastery; missing time yields None."""
    total = 0.0
    for record in ordered_records(records):
        if record.time_spent_seconds is None:
            return None
        total += record.time_spent_seconds
        if _reached_mastery(record, threshold):
            return total
    return None


def grouped_by_learner_concept(
    records: Iterable[AnalyticsRecord],
) -> dict[tuple[str, str], list[AnalyticsRecord]]:
    """Group events to calculate learner/concept mastery effort."""
    grouped: dict[tuple[str, str], list[AnalyticsRecord]] = defaultdict(list)
    for record in records:
        grouped[(record.learner_id, record.concept_id)].append(record)
    return dict(grouped)


def retention_rate(record: AnalyticsRecord) -> Optional[float]:
    """Return retained review/baseline score, capped at 1; zero baseline is unknown."""
    baseline, review = record.retention_baseline_score, record.review_score
    if baseline is None or review is None or baseline == 0:
        return None
    return min(1.0, review / baseline)


def retention_change(record: AnalyticsRecord) -> Optional[float]:
    """Return review score minus baseline score; negative means loss."""
    if record.retention_baseline_score is None or record.review_score is None:
        return None
    return record.review_score - record.retention_baseline_score


def average_retention_rate(records: Iterable[AnalyticsRecord]) -> Optional[float]:
    """Return the mean of available retention rates."""
    values = [value for record in records if (value := retention_rate(record)) is not None]
    return sum(values) / len(values) if values else None