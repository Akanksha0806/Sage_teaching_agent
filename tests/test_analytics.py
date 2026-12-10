"""Focused unit tests for analytics metrics, adapters, and edge cases."""

import unittest

from analytics import (
    AnalyticsRecord,
    accuracy,
    attempt_count,
    attempts_to_mastery,
    build_system_report,
    error_rate,
    hint_dependency,
    hints_used,
    learning_improvement,
    mastery_progression,
    mastery_rate,
    pair_pre_post,
    record_from_feedback,
    records_from_diagnostic,
    records_from_plan,
    retention_change,
    retention_rate,
    sample_dashboard_data,
    score,
    time_to_mastery,
)
from planner.models import DiagnosticConceptResult, DiagnosticResult, PerformanceFeedback


def make_record(**overrides):
    values = {
        "learner_id": "learner-1",
        "concept_id": "concept-1",
    }
    values.update(overrides)
    return AnalyticsRecord(**values)


class TestAnalyticsMetrics(unittest.TestCase):
    def test_accuracy_score_improvement_and_error_rate(self):
        record = make_record(
            pre_test_score=0.4,
            post_test_score=0.7,
            score=0.65,
            attempts=4,
            correct_attempts=3,
            incorrect_attempts=1,
        )
        self.assertEqual(accuracy(record), 0.75)
        self.assertEqual(error_rate(record), 0.25)
        self.assertEqual(score(record), 0.65)
        self.assertEqual(score(record, "pre"), 0.4)
        self.assertEqual(score(record, "post"), 0.7)
        self.assertAlmostEqual(learning_improvement(record), 0.3)
        self.assertIsNone(learning_improvement(make_record(pre_test_score=0.4)))

    def test_attempts_hints_and_hint_dependency(self):
        records = [
            make_record(attempts=2, hints_used=1),
            make_record(learner_id="learner-2", attempts=3, hints_used=2),
            make_record(learner_id="learner-3", attempts=0, hints_used=0),
        ]
        self.assertEqual(attempt_count(records), 5)
        self.assertEqual(hints_used(records), 3)
        self.assertEqual(hint_dependency(records), 0.6)
        self.assertEqual(hint_dependency([make_record(attempts=1, hints_used=0)]), 0.0)
        self.assertIsNone(hint_dependency([make_record(attempts=0, hints_used=0)]))

    def test_incomplete_counts_and_zero_attempts(self):
        incomplete = make_record(attempts=3, incorrect_attempts=1)
        self.assertIsNone(accuracy(incomplete))
        self.assertAlmostEqual(error_rate(incomplete), 1 / 3)
        self.assertIsNone(error_rate(make_record(attempts=0, incorrect_attempts=0)))
        self.assertIsNone(error_rate(make_record(attempts=2)))

    def test_mastery_progression_orders_complete_timestamps(self):
        records = [
            make_record(mastery=0.8, timestamp="2026-01-02T00:00:00"),
            make_record(mastery=0.4, timestamp="2026-01-01T00:00:00"),
            make_record(mastery=None, timestamp="2026-01-03T00:00:00"),
        ]
        self.assertEqual(
            mastery_progression(records),
            [("2026-01-01T00:00:00", 0.4), ("2026-01-02T00:00:00", 0.8)],
        )

    def test_mastery_progression_preserves_order_when_timestamp_missing(self):
        records = [
            make_record(mastery=0.8, timestamp=None),
            make_record(mastery=0.4, timestamp="2026-01-01T00:00:00"),
        ]
        self.assertEqual([value for _, value in mastery_progression(records)], [0.8, 0.4])

    def test_mastery_rate_attempts_and_time_to_mastery(self):
        records = [
            make_record(attempts=2, time_spent_seconds=60, mastery=0.5, mastery_threshold=0.8),
            make_record(
                attempts=3,
                time_spent_seconds=120,
                mastery=0.85,
                mastery_threshold=0.8,
                timestamp="2026-01-02T00:00:00",
            ),
        ]
        self.assertEqual(mastery_rate(records), 0.5)
        self.assertEqual(attempts_to_mastery(records), 5)
        self.assertEqual(time_to_mastery(records), 180)
        self.assertIsNone(attempts_to_mastery([make_record(attempts=1, mastery=0.4)]))
        self.assertIsNone(time_to_mastery([make_record(attempts=1, time_spent_seconds=5, mastery=0.4)]))

    def test_unknown_time_before_mastery_is_not_under_counted(self):
        records = [
            make_record(attempts=1, time_spent_seconds=None, mastery=0.4, mastery_threshold=0.8),
            make_record(attempts=1, time_spent_seconds=20, mastery=0.9, mastery_threshold=0.8),
        ]
        self.assertIsNone(time_to_mastery(records))

    def test_retention_rate_and_change(self):
        record = make_record(retention_baseline_score=0.8, review_score=0.6)
        self.assertAlmostEqual(retention_rate(record), 0.75)
        self.assertAlmostEqual(retention_change(record), -0.2)
        self.assertIsNone(retention_rate(make_record(retention_baseline_score=0, review_score=0.2)))
        self.assertIsNone(retention_change(make_record(retention_baseline_score=0.5)))

    def test_record_rejects_invalid_counts_and_scores(self):
        with self.assertRaises(ValueError):
            make_record(attempts=-1)
        with self.assertRaises(ValueError):
            make_record(score=1.1)
        with self.assertRaises(ValueError):
            make_record(attempts=1, correct_attempts=1, incorrect_attempts=1)


class TestAnalyticsIntegrationsAndReports(unittest.TestCase):
    def test_feedback_adapter_reuses_existing_mastery_evaluator(self):
        feedback = PerformanceFeedback(
            learner_id="learner-1",
            step_id="step-1",
            concept_id="concept-1",
            score=0.8,
            confidence_self_rating=0.9,
            completion_time_seconds=45,
            hints_used=2,
            error_tags=["misconception"],
        )
        record = record_from_feedback(
            feedback,
            pre_test_score=0.5,
            post_test=True,
            mastery_threshold=0.8,
        )
        self.assertEqual(record.attempts, 1)
        self.assertEqual(record.pre_test_score, 0.5)
        self.assertEqual(record.post_test_score, 0.8)
        self.assertEqual(record.time_spent_seconds, 45)
        self.assertEqual(record.error_tags, ["misconception"])
        self.assertIsNotNone(record.mastery)

    def test_diagnostic_adapter_accepts_existing_model_and_dict(self):
        diagnostic = DiagnosticResult(
            learner_id="learner-1",
            assessed_concepts={
                "concept-1": DiagnosticConceptResult(
                    concept_id="concept-1", score=0.35, time_taken_seconds=30
                )
            },
        )
        record = records_from_diagnostic(diagnostic)[0]
        self.assertEqual(record.pre_test_score, 0.35)
        self.assertEqual(record.time_spent_seconds, 30)
        self.assertIsNone(record.attempts)
        self.assertEqual(records_from_diagnostic(diagnostic.to_dict())[0].score, 0.35)

    def test_pair_diagnostic_baseline_with_later_feedback(self):
        diagnostic = DiagnosticResult(
            learner_id="learner-1",
            assessed_concepts={
                "concept-1": DiagnosticConceptResult(concept_id="concept-1", score=0.3)
            },
        )
        baseline = records_from_diagnostic(diagnostic)
        performance = record_from_feedback(
            PerformanceFeedback(
                learner_id="learner-1",
                step_id="step-1",
                concept_id="concept-1",
                score=0.7,
            )
        )
        paired = pair_pre_post(baseline, [performance])[0]
        self.assertEqual(paired.pre_test_score, 0.3)
        self.assertEqual(paired.post_test_score, 0.7)
        self.assertAlmostEqual(learning_improvement(paired), 0.4)

    def test_plan_adapter_consumes_serialized_adaptation_history(self):
        plan = {
            "learner_id": "learner-1",
            "plan_id": "plan-1",
            "steps": [{"concept_id": "concept-1", "target_mastery": 0.8}],
            "adaptation_history": [{
                "concept_id": "concept-1",
                "score_achieved": 0.75,
                "effective_mastery": 0.78,
                "timestamp": "2026-01-01T00:00:00",
            }],
        }
        record = records_from_plan(plan)[0]
        self.assertEqual(record.attempts, 1)
        self.assertEqual(record.mastery, 0.78)
        self.assertEqual(record.mastery_threshold, 0.8)
        self.assertIsNone(record.hints_used)

    def test_empty_report_and_sample_dashboard_data(self):
        report = build_system_report([])
        self.assertEqual(report.learner_count, 0)
        self.assertEqual(report.assessment_count, 0)
        self.assertIsNone(report.average_improvement)
        self.assertIsNone(report.average_error_rate)
        self.assertEqual(report.topics, {})

        sample = sample_dashboard_data()
        self.assertEqual(sample["learner_count"], 2)
        self.assertIn("Binary Search Trees", sample["topics"])
        self.assertGreater(sample["assessment_count"], 0)

    def test_system_report_aggregates_and_topic_metrics(self):
        records = [
            make_record(
                learner_id="learner-1",
                concept_id="topic-a",
                topic="Topic A",
                pre_test_score=0.4,
                post_test_score=0.8,
                score=0.8,
                attempts=2,
                correct_attempts=1,
                incorrect_attempts=1,
                hints_used=2,
                mastery=0.85,
                mastery_threshold=0.8,
                time_spent_seconds=60,
                retention_baseline_score=0.8,
                review_score=0.7,
            ),
            make_record(
                learner_id="learner-2",
                concept_id="topic-a",
                topic="Topic A",
                pre_test_score=0.5,
                post_test_score=0.7,
                score=0.7,
                attempts=1,
                correct_attempts=1,
                incorrect_attempts=0,
                hints_used=0,
                mastery=0.7,
                mastery_threshold=0.8,
                time_spent_seconds=40,
                retention_baseline_score=0.7,
                review_score=0.7,
            ),
        ]
        report = build_system_report(records)
        self.assertEqual(report.learner_count, 2)
        self.assertEqual(report.assessment_count, 2)
        self.assertAlmostEqual(report.average_pre_test_score, 0.45)
        self.assertAlmostEqual(report.average_post_test_score, 0.75)
        self.assertAlmostEqual(report.average_improvement, 0.3)
        self.assertAlmostEqual(report.average_attempts, 1.5)
        self.assertAlmostEqual(report.average_error_rate, 0.25)
        self.assertAlmostEqual(report.average_hint_dependency, 2 / 3)
        self.assertEqual(report.mastery_rate, 0.5)
        self.assertIn("Topic A", report.to_dict()["topics"])


if __name__ == "__main__":
    unittest.main()