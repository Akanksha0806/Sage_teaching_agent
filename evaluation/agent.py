"""Unified Evaluation & Mastery Tracker combining rubric grading, diagnostics, and mastery metrics."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional

from active_recall.generator import ActiveRecallGenerator
from active_recall.models import DifficultyLevel, Question, QuestionType, RecallEvaluation
from architecture.interfaces import AgentInterface
from diagnostic.agent import DiagnosticAgent
from diagnostic.models import DiagnosticInput
from planner.mastery_evaluator import MasteryEvaluator
from planner.models import PerformanceFeedback


@dataclass
class UnifiedEvaluationResult:
    student_id: str
    question_id: str
    concept_id: str
    score: float  # 0.0 to 1.0
    score_percent: int
    is_correct: bool
    effective_mastery: float  # 0.0 to 1.0 (score + confidence + hint independence)
    target_mastery: float
    mastery_achieved: bool
    feedback: str
    suggested_review: Optional[str]
    next_recommended_difficulty: str
    error_type: str
    understanding_level: str
    knowledge_gap: str
    misconception: Optional[str]
    severity: str
    recurring_error: bool
    error_tags: List[str] = field(default_factory=list)
    concept_notes: Optional[str] = None  # Brief educational note always included after every answer

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class EvaluationMasteryAgent(AgentInterface):
    """Evaluates student answers with rubrics, classifies misconceptions, and updates mastery."""

    def __init__(
        self,
        recall_generator: ActiveRecallGenerator,
        diagnostic_agent: Optional[DiagnosticAgent] = None,
        mastery_evaluator: Optional[MasteryEvaluator] = None,
    ):
        self.recall_generator = recall_generator
        self.diagnostic_agent = diagnostic_agent or DiagnosticAgent()
        self.mastery_evaluator = mastery_evaluator or MasteryEvaluator()

    @property
    def name(self) -> str:
        return "evaluation"

    def evaluate(
        self,
        student_id: str,
        question: Question,
        user_answer: str,
        concept_id: str,
        step_id: str = "step_1",
        target_mastery: float = 0.85,
        confidence_self_rating: float = 0.8,
        hints_used: int = 0,
        completion_time_seconds: float = 60.0,
        previous_attempts: int = 0,
        history: Optional[List[RecallEvaluation]] = None,
    ) -> UnifiedEvaluationResult:
        recall_eval = self.recall_generator.evaluate_answer(
            question=question,
            user_answer=user_answer,
            history=history,
        )

        score = recall_eval.score
        is_correct = recall_eval.is_correct

        if is_correct:
            understanding = "Mastered" if score >= 0.85 else "Adequate"
            error_type = "NONE"
            knowledge_gap = "None"
            misconception = None
            severity = "LOW"
            recurring_error = False
            error_tags: List[str] = []
        else:
            diag_res = self.diagnostic_agent.diagnose(
                DiagnosticInput(
                    student_id=student_id,
                    question=question.prompt,
                    student_response=user_answer,
                    expected_answer=question.correct_answer,
                    topic=concept_id,
                    previous_attempts=previous_attempts,
                )
            )
            understanding = "None" if score < 0.3 else diag_res.understanding_level
            error_type = diag_res.error_type
            knowledge_gap = question.targeted_gap or diag_res.knowledge_gap
            misconception = diag_res.misconception
            severity = "HIGH" if (score < 0.4 or diag_res.recurring_error) else diag_res.severity
            recurring_error = diag_res.recurring_error
            error_tags = [error_type.lower()]
            if question.targeted_gap:
                error_tags.append(question.targeted_gap.lower().replace(" ", "_")[:48])

        feedback_model = PerformanceFeedback(
            learner_id=student_id,
            step_id=step_id,
            concept_id=concept_id,
            score=score,
            confidence_self_rating=max(0.0, min(1.0, confidence_self_rating)),
            completion_time_seconds=max(0.0, completion_time_seconds),
            hints_used=max(0, hints_used),
            error_tags=error_tags,
            user_feedback_comments=recall_eval.feedback,
        )
        effective_mastery = self.mastery_evaluator.evaluate_effective_mastery(feedback_model)
        mastery_achieved = self.mastery_evaluator.is_mastery_achieved(effective_mastery, target_mastery)

        return UnifiedEvaluationResult(
            student_id=student_id,
            question_id=question.id,
            concept_id=concept_id,
            score=round(score, 3),
            score_percent=round(score * 100),
            is_correct=is_correct,
            effective_mastery=effective_mastery,
            target_mastery=target_mastery,
            mastery_achieved=mastery_achieved,
            feedback=recall_eval.feedback,
            suggested_review=recall_eval.suggested_review,
            next_recommended_difficulty=recall_eval.next_recommended_difficulty.value,
            error_type=error_type,
            understanding_level=understanding,
            knowledge_gap=knowledge_gap,
            misconception=misconception,
            severity=severity,
            recurring_error=recurring_error,
            error_tags=error_tags,
            concept_notes=getattr(recall_eval, "concept_notes", None),
        )

    def run(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """AgentInterface entrypoint supporting orchestrator dicts."""
        q_raw = input_data.get("question")
        if isinstance(q_raw, Question):
            question = q_raw
        elif isinstance(q_raw, dict):
            question = Question.from_dict(q_raw)
        else:
            content = input_data.get("content") or {}
            student_resp = input_data.get("student_response") or {}
            text = str(student_resp.get("answer") or (student_resp.get("answers") or [""])[0])
            question = Question(
                prompt=str(content.get("prompt") or "Explain the core concept."),
                question_type=QuestionType.OPEN_ENDED,
                difficulty=DifficultyLevel.INTERMEDIATE,
                correct_answer=str(content.get("expected_answer") or "Core concept definition and invariant."),
                explanation="Concept mastery check.",
                target_concept=str(input_data.get("concept_id") or "general"),
            )
            user_answer = text
            res = self.evaluate(
                student_id=str(input_data.get("student_id", "unknown")),
                question=question,
                user_answer=user_answer,
                concept_id=str(input_data.get("concept_id", "general")),
            )
            d = res.to_dict()
            d["score"] = res.score_percent
            return d

        res = self.evaluate(
            student_id=str(input_data.get("student_id", "unknown")),
            question=question,
            user_answer=str(input_data.get("user_answer", "")),
            concept_id=str(input_data.get("concept_id") or question.target_concept or "general"),
            step_id=str(input_data.get("step_id", "step_1")),
            target_mastery=float(input_data.get("target_mastery", 0.85)),
            confidence_self_rating=float(input_data.get("confidence_self_rating", 0.8)),
            hints_used=int(input_data.get("hints_used", 0)),
            completion_time_seconds=float(input_data.get("completion_time_seconds", 60.0)),
            previous_attempts=int(input_data.get("previous_attempts", 0)),
        )
        return res.to_dict()
