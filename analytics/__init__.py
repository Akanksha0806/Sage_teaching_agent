"""Analytics for learner assessments, practice events, mastery, and retention."""

from .integrations import (
    pair_pre_post,
    record_from_feedback,
    records_from_diagnostic,
    records_from_plan,
)
from .metrics import (
    accuracy,
    attempt_count,
    attempts_to_mastery,
    error_rate,
    hint_dependency,
    hints_used,
    learning_improvement,
    mastery_progression,
    mastery_rate,
    retention_change,
    retention_rate,
    score,
    time_to_mastery,
)
from .models import AnalyticsRecord
from .reports import SystemLearningReport, build_system_report, sample_dashboard_data

__all__ = [
    "AnalyticsRecord",
    "SystemLearningReport",
    "accuracy",
    "attempt_count",
    "attempts_to_mastery",
    "build_system_report",
    "error_rate",
    "hint_dependency",
    "hints_used",
    "learning_improvement",
    "mastery_progression",
    "mastery_rate",
    "pair_pre_post",
    "record_from_feedback",
    "records_from_diagnostic",
    "records_from_plan",
    "retention_change",
    "retention_rate",
    "sample_dashboard_data",
    "score",
    "time_to_mastery",
]