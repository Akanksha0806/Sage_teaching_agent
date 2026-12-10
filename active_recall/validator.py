"""Validation utilities for questions, formats, and assessment responses.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional
from active_recall.models import Question, QuestionType, DifficultyLevel, RecallEvaluation
from active_recall.exceptions import ValidationError


class QuestionValidator:
    """Validates structural and pedagogical integrity of generated questions."""

    @staticmethod
    def validate_question(question: Question) -> None:
        """
        Validate that a Question instance satisfies structural and format constraints.
        Raises ValidationError if any check fails.
        """
        if not isinstance(question, Question):
            raise ValidationError(f"Expected Question instance, got {type(question).__name__}")

        # Check prompt
        if not question.prompt or not question.prompt.strip():
            raise ValidationError("Question prompt cannot be empty.")
        if len(question.prompt.strip()) < 5:
            raise ValidationError(f"Question prompt is too short: '{question.prompt}'")

        # Check correct answer
        if not question.correct_answer or not str(question.correct_answer).strip():
            raise ValidationError("Question must specify a valid non-empty 'correct_answer'.")

        # Check explanation
        if not question.explanation or not question.explanation.strip():
            raise ValidationError("Question must have an 'explanation' clarifying why the answer is correct.")

        # Check evaluation rubric if provided
        if question.evaluation_rubric is not None:
            if not isinstance(question.evaluation_rubric, list):
                raise ValidationError("evaluation_rubric must be a list of rubric criteria strings.")
            cleaned_rubric = [str(r).strip() for r in question.evaluation_rubric if str(r).strip()]
            if not cleaned_rubric:
                raise ValidationError("evaluation_rubric cannot be an empty list when specified.")

        # Type-specific validations
        if question.question_type == QuestionType.MULTIPLE_CHOICE:
            QuestionValidator._validate_multiple_choice(question)
        elif question.question_type == QuestionType.TRUE_FALSE:
            QuestionValidator._validate_true_false(question)
        elif question.question_type == QuestionType.FILL_IN_THE_BLANK:
            QuestionValidator._validate_fill_in_the_blank(question)

        # Leak check: simple heuristic to warn or reject if prompt trivially reveals the answer
        QuestionValidator._check_answer_leak(question)

    @staticmethod
    def _validate_multiple_choice(question: Question) -> None:
        options = question.options
        if not options or not isinstance(options, list) or len(options) < 2:
            raise ValidationError(
                f"Multiple choice question must have at least 2 options, got: {options}"
            )

        cleaned_options = [str(opt).strip() for opt in options if str(opt).strip()]
        if len(cleaned_options) < 2:
            raise ValidationError("Multiple choice options cannot consist solely of empty strings.")

        # Check if duplicates exist in options
        if len(set(cleaned_options)) != len(cleaned_options):
            raise ValidationError("Multiple choice options contain duplicate choices.")

        # Check that correct_answer is either an exact match or an option index letter (A, B, C, D)
        ans_str = question.correct_answer.strip()
        matches_direct = any(ans_str.lower() == opt.lower() for opt in cleaned_options)
        
        # Check if answer is provided as "A", "B", "C", "D" or "0", "1", "2"
        is_index_letter = len(ans_str) == 1 and ans_str.upper() in "ABCDEFGHIJKLMNOPQRSTUVWXYZ"[:len(cleaned_options)]
        is_index_digit = ans_str.isdigit() and 0 <= int(ans_str) < len(cleaned_options)

        if not (matches_direct or is_index_letter or is_index_digit):
            raise ValidationError(
                f"Multiple choice correct_answer '{ans_str}' does not match any option or option index in {cleaned_options}."
            )

    @staticmethod
    def _validate_true_false(question: Question) -> None:
        ans = question.correct_answer.strip().lower()
        if ans not in ("true", "false", "t", "f", "yes", "no"):
            raise ValidationError(
                f"True/False question correct_answer must be 'True' or 'False', got: '{question.correct_answer}'"
            )

    @staticmethod
    def _validate_fill_in_the_blank(question: Question) -> None:
        # Prompt should contain blank indicators or a clear placeholder
        has_blank_indicator = (
            "___" in question.prompt
            or "[blank]" in question.prompt.lower()
            or "{blank}" in question.prompt.lower()
            or "..." in question.prompt
        )
        if not has_blank_indicator:
            # We allow it if the prompt clearly asks for the missing term, but log or check length
            pass

    @staticmethod
    def _check_answer_leak(question: Question) -> None:
        """Detect obvious answer leaks where the target answer is repeated trivially in the prompt."""
        # Only check if answer is substantial word (len > 3) and question type is fill in the blank
        ans = question.correct_answer.strip().lower()
        if question.question_type == QuestionType.FILL_IN_THE_BLANK and len(ans) > 3:
            # If the exact answer word appears in the prompt outside of a blank
            pattern = rf"\b{re.escape(ans)}\b"
            if re.search(pattern, question.prompt.lower()):
                raise ValidationError(
                    f"Answer leak detected: prompt contains the answer '{ans}' verbatim."
                )

    @staticmethod
    def calculate_text_similarity(text1: str, text2: str) -> float:
        """Calculate Jaccard similarity between two texts based on normalized word sets."""
        words1 = set(re.findall(r"\w+", text1.lower()))
        words2 = set(re.findall(r"\w+", text2.lower()))
        if not words1 or not words2:
            return 0.0
        intersection = len(words1.intersection(words2))
        union = len(words1.union(words2))
        return intersection / union if union > 0 else 0.0

    @classmethod
    def filter_repetitive_questions(
        cls,
        questions: List[Question],
        seen_prompts: Optional[List[str]] = None,
        similarity_threshold: float = 0.70,
    ) -> List[Question]:
        """
        Filter out repetitive questions that duplicate earlier questions in the batch
        or overlap significantly with already seen prompts.
        """
        unique_questions: List[Question] = []
        historical = [p.strip().lower() for p in (seen_prompts or []) if p.strip()]

        for q in questions:
            q_prompt = q.prompt.strip().lower()
            is_dup = False

            # Check against prior seen prompts
            for seen in historical:
                if q_prompt == seen or cls.calculate_text_similarity(q_prompt, seen) >= similarity_threshold:
                    is_dup = True
                    break

            # Check against already accepted questions in this batch
            if not is_dup:
                for accepted in unique_questions:
                    acc_prompt = accepted.prompt.strip().lower()
                    if q_prompt == acc_prompt or cls.calculate_text_similarity(q_prompt, acc_prompt) >= similarity_threshold:
                        is_dup = True
                        break

            if not is_dup:
                unique_questions.append(q)

        return unique_questions

    @classmethod
    def check_uniqueness(
        cls,
        questions: List[Question],
        seen_prompts: Optional[List[str]] = None,
        similarity_threshold: float = 0.70,
    ) -> None:
        """
        Assert that the given batch of questions is non-repetitive.
        Raises ValidationError if any repetitive question is found.
        """
        filtered = cls.filter_repetitive_questions(questions, seen_prompts, similarity_threshold)
        if len(filtered) < len(questions):
            diff = len(questions) - len(filtered)
            raise ValidationError(f"Detected {diff} repetitive question(s) violating non-repetition criteria.")

    @staticmethod
    def validate_evaluation(evaluation: RecallEvaluation) -> None:
        """Validate evaluation output format and bounds."""
        if not isinstance(evaluation, RecallEvaluation):
            raise ValidationError(f"Expected RecallEvaluation instance, got {type(evaluation).__name__}")

        if not (0.0 <= evaluation.score <= 1.0):
            raise ValidationError(f"Evaluation score must be between 0.0 and 1.0, got: {evaluation.score}")

        if not evaluation.feedback or not evaluation.feedback.strip():
            raise ValidationError("Evaluation feedback must provide constructive explanations.")

    @staticmethod
    def sanitize_question_dict(raw: Dict[str, Any], default_difficulty: DifficultyLevel) -> Dict[str, Any]:
        """Sanitize raw dictionary output from LLM before creating Question instance."""
        cleaned = dict(raw)

        # Normalize prompt
        cleaned["prompt"] = str(cleaned.get("prompt", "")).strip()

        # Normalize question_type
        raw_type = cleaned.get("question_type", "multiple_choice")
        try:
            cleaned["question_type"] = QuestionType.from_string(str(raw_type))
        except ValueError:
            cleaned["question_type"] = QuestionType.MULTIPLE_CHOICE

        # Normalize difficulty
        raw_diff = cleaned.get("difficulty")
        if raw_diff:
            try:
                cleaned["difficulty"] = DifficultyLevel.from_string(str(raw_diff))
            except ValueError:
                cleaned["difficulty"] = default_difficulty
        else:
            cleaned["difficulty"] = default_difficulty

        # Normalize options
        options = cleaned.get("options")
        if isinstance(options, list):
            cleaned["options"] = [str(opt).strip() for opt in options]
        elif options is None and cleaned["question_type"] == QuestionType.MULTIPLE_CHOICE:
            cleaned["options"] = []

        # Normalize correct_answer
        cleaned["correct_answer"] = str(cleaned.get("correct_answer", "")).strip()

        # Normalize explanation
        cleaned["explanation"] = str(cleaned.get("explanation", "No explanation provided.")).strip()

        # Normalize hints
        hints = cleaned.get("hints", [])
        if isinstance(hints, list):
            cleaned["hints"] = [str(h).strip() for h in hints if str(h).strip()]
        else:
            cleaned["hints"] = []

        # Normalize evaluation_rubric
        rubric = cleaned.get("evaluation_rubric") or cleaned.get("rubric")
        if isinstance(rubric, list):
            cleaned["evaluation_rubric"] = [str(r).strip() for r in rubric if str(r).strip()]
        elif isinstance(rubric, str) and rubric.strip():
            cleaned["evaluation_rubric"] = [r.strip() for r in rubric.split("\n") if r.strip()]
        else:
            cleaned["evaluation_rubric"] = None

        # Normalize target_concept and targeted_gap
        if "target_concept" in cleaned and cleaned["target_concept"]:
            cleaned["target_concept"] = str(cleaned["target_concept"]).strip()
        else:
            cleaned["target_concept"] = None

        if "targeted_gap" in cleaned and cleaned["targeted_gap"]:
            cleaned["targeted_gap"] = str(cleaned["targeted_gap"]).strip()
        else:
            cleaned["targeted_gap"] = None

        return cleaned
