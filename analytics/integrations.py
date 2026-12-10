"""Adapters from existing planner models and outputs to analytics records."""

from collections.abc import Mapping
from dataclasses import replace
from datetime import datetime
from typing import Any, Optional

from planner.mastery_evaluator import MasteryEvaluator
from planner.models import DiagnosticResult, PerformanceFeedback
from .models import AnalyticsRecord


def _as_mapping(value: Any) -> dict[str, Any]:
    if isinstance(value, Mapping):
        return dict(value)
    if hasattr(value, "to_dict"):
        return value.to_dict()
    if hasattr(value, "__dict__"):
        return vars(value)
    raise TypeError("Expected a mapping or an existing model with to_dict()")


def record_from_feedback(
    feedback: PerformanceFeedback | Mapping[str, Any],
    *,
    session_id: Optional[str] = None,
    topic: Optional[str] = None,
    pre_test_score: Optional[float] = None,
    post_test: bool = False,
    mastery_threshold: Optional[float] = None,
    timestamp: Optional[datetime | str] = None,
    correct_attempts: Optional[int] = None,
    incorrect_attempts: Optional[int] = None,
    mastery_evaluator: Optional[Any] = None,
) -> AnalyticsRecord:
    """Adapt existing performance feedback without changing its source model.

    One feedback submission is treated as one attempt. Correct/incorrect counts
    are not inferred from a fractional score; supply them when the assessment knows
    those counts. Pass ``post_test=True`` only when this feedback is the post-test.
    Effective mastery follows the existing ``MasteryEvaluator`` formula.
    """
    if isinstance(feedback, PerformanceFeedback):
        item = feedback
    else:
        values = _as_mapping(feedback)
        item = PerformanceFeedback(
            learner_id=values["learner_id"],
            step_id=values["step_id"],
            concept_id=values["concept_id"],
            score=values["score"],
            confidence_self_rating=values.get("confidence_self_rating", 0.8),
            completion_time_seconds=values.get("completion_time_seconds", 300.0),
            hints_used=values.get("hints_used", 0),
            error_tags=values.get("error_tags", []),
            user_feedback_comments=values.get("user_feedback_comments", ""),
        )

    evaluator = mastery_evaluator or MasteryEvaluator()
    effective_mastery = evaluator.evaluate_effective_mastery(item)
    return AnalyticsRecord(
        learner_id=item.learner_id,
        concept_id=item.concept_id,
        session_id=session_id,
        topic=topic,
        pre_test_score=pre_test_score,
        post_test_score=item.score if post_test else None,
        score=item.score,
        attempts=1,
        correct_attempts=correct_attempts,
        incorrect_attempts=incorrect_attempts,
        hints_used=item.hints_used,
        mastery=effective_mastery,
        mastery_threshold=mastery_threshold,
        timestamp=timestamp,
        time_spent_seconds=item.completion_time_seconds,
        error_tags=list(item.error_tags),
    )


def records_from_diagnostic(
    result: DiagnosticResult | Mapping[str, Any],
    *,
    session_id: Optional[str] = None,
    timestamp: Optional[datetime | str] = None,
) -> list[AnalyticsRecord]:
    """Adapt each existing diagnostic concept result as a pre-test observation."""
    values = _as_mapping(result)
    learner_id = values["learner_id"]
    assessed = values.get("assessed_concepts", {})
    records = []
    for concept_id, raw_result in assessed.items():
        item = _as_mapping(raw_result)
        diagnostic_score = item["score"]
        records.append(
            AnalyticsRecord(
                learner_id=learner_id,
                concept_id=concept_id,
                session_id=session_id,
                pre_test_score=diagnostic_score,
                score=diagnostic_score,
                attempts=None,
                timestamp=timestamp,
                time_spent_seconds=item.get("time_taken_seconds"),
                error_tags=list(item.get("error_tags", [])),
            )
        )
    return records


def records_from_plan(plan: Any) -> list[AnalyticsRecord]:
    """Adapt timestamped ``StructuredLearningPlan`` history or its JSON dict.

    Existing history records score and effective mastery, but not hint/time/error
    details. Those unavailable fields remain None; use ``record_from_feedback`` at
    feedback ingestion time when those details are needed.
    """
    values = _as_mapping(plan)
    learner_id = values["learner_id"]
    session_id = values.get("plan_id")
    targets = {
        step["concept_id"]: step.get("target_mastery")
        for step in values.get("steps", [])
    }
    records = []
    for event in values.get("adaptation_history", []):
        concept_id = event.get("concept_id")
        score_value = event.get("score_achieved")
        if not concept_id or score_value is None:
            continue
        records.append(
            AnalyticsRecord(
                learner_id=learner_id,
                concept_id=concept_id,
                session_id=session_id,
                score=score_value,
                attempts=1,
                mastery=event.get("effective_mastery"),
                mastery_threshold=targets.get(concept_id),
                timestamp=event.get("timestamp"),
            )
        )
    return records


def pair_pre_post(
    diagnostic_records: list[AnalyticsRecord],
    performance_records: list[AnalyticsRecord],
) -> list[AnalyticsRecord]:
    """Attach each matching diagnostic baseline to later performance records.

    Matching uses learner and concept IDs. When both records have session IDs,
    those IDs must match; otherwise the most recently supplied matching diagnostic
    is used. The performance record's observed score becomes its post-test score.
    Unmatched performance records are returned unchanged.
    """
    paired = []
    for performance in performance_records:
        matches = [
            diagnostic
            for diagnostic in diagnostic_records
            if diagnostic.learner_id == performance.learner_id
            and diagnostic.concept_id == performance.concept_id
            and not (
                diagnostic.session_id is not None
                and performance.session_id is not None
                and diagnostic.session_id != performance.session_id
            )
        ]
        baseline = matches[-1] if matches else None
        pre_score = (
            baseline.pre_test_score if baseline is not None else performance.pre_test_score
        )
        post_score = performance.post_test_score
        if post_score is None:
            post_score = performance.score
        paired.append(
            replace(
                performance,
                pre_test_score=pre_score,
                post_test_score=post_score,
            )
        )
    return paired