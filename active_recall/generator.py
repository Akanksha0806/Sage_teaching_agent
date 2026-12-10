"""Core generator and assessment orchestrator for active recall workflows.
"""

from __future__ import annotations

import json
import re
from typing import Any, Dict, List, Optional, Union

from active_recall.exceptions import (
    ActiveRecallError,
    ParsingError,
    ValidationError,
    LLMGenerationError,
)
from active_recall.models import (
    DifficultyLevel,
    GenerationConfig,
    Question,
    QuestionType,
    RecallEvaluation,
    StudentMistake,
)
from active_recall.difficulty import DifficultyEngine
from active_recall.validator import QuestionValidator
from active_recall.llm import BaseLLMClient, create_llm_client
from active_recall.prompts import (
    SYSTEM_GENERATOR_PROMPT,
    SYSTEM_EVALUATOR_PROMPT,
    build_generation_user_prompt,
    build_evaluation_user_prompt,
    build_hint_prompt,
)


class ActiveRecallGenerator:
    """
    Orchestrates the active recall pipeline:
    - Generates grounded questions across multiple cognitive depths and formats.
    - Evaluates student recall answers with semantic nuance and actionable feedback.
    - Adaptively recommends next difficulty levels based on learner mastery.
    - Generates targeted practice based on learning gaps and previous mistakes.
    """

    def __init__(
        self,
        llm_client: Optional[BaseLLMClient] = None,
        difficulty_engine: Optional[DifficultyEngine] = None,
        validator: Optional[QuestionValidator] = None,
    ):
        """
        Initialize the ActiveRecallGenerator.

        :param llm_client: Implementation of BaseLLMClient (e.g. OpenAI, Gemini, or Mock).
        :param difficulty_engine: Optional custom DifficultyEngine for Bloom progression.
        :param validator: Optional custom QuestionValidator for schema assertions.
        """
        self.llm_client = llm_client or create_llm_client(provider="openai")
        self.difficulty_engine = difficulty_engine or DifficultyEngine()
        self.validator = validator or QuestionValidator()

    def generate_questions(
        self,
        source_text: str,
        config: Optional[GenerationConfig] = None,
    ) -> List[Question]:
        """
        Generate a list of validated active recall questions from source content.

        :param source_text: Grounding reference material or topic explanation.
        :param config: Generation configuration (difficulty, count, question types, mistakes, gaps).
        :return: List of validated Question objects.
        """
        if not source_text or not source_text.strip():
            raise ValidationError("source_text cannot be empty.")

        cfg = config or GenerationConfig()
        prompt = build_generation_user_prompt(source_text, cfg, self.difficulty_engine)

        raw_response = self.llm_client.generate(
            prompt=prompt,
            system_prompt=SYSTEM_GENERATOR_PROMPT,
            json_mode=True,
        )

        parsed = self._extract_json(raw_response)
        if not isinstance(parsed, list):
            # Sometimes LLMs wrap the array inside a dictionary key, e.g. {"questions": [...]}
            if isinstance(parsed, dict):
                for k in ("questions", "items", "data"):
                    if k in parsed and isinstance(parsed[k], list):
                        parsed = parsed[k]
                        break
            if not isinstance(parsed, list):
                raise ParsingError(f"Expected a JSON list of questions, but received: {type(parsed).__name__}")

        questions: List[Question] = []
        errors: List[str] = []

        for idx, item in enumerate(parsed):
            if not isinstance(item, dict):
                errors.append(f"Question #{idx+1} is not a valid JSON object.")
                continue

            sanitized = self.validator.sanitize_question_dict(item, default_difficulty=cfg.difficulty)
            try:
                q_obj = Question.from_dict(sanitized)
                self.validator.validate_question(q_obj)
                questions.append(q_obj)
            except ValidationError as ve:
                errors.append(f"Validation failed for question #{idx+1}: {ve}")

        # Filter repetitive or previously seen questions
        questions = self.validator.filter_repetitive_questions(
            questions,
            seen_prompts=cfg.exclude_questions,
        )

        if not questions and errors:
            raise ValidationError(f"Failed to produce any valid questions. Errors: {'; '.join(errors)}")

        return questions

    def generate_targeted_practice(
        self,
        concept_or_source: str,
        difficulty: Union[DifficultyLevel, str] = DifficultyLevel.INTERMEDIATE,
        learning_gaps: Optional[List[str]] = None,
        previous_mistakes: Optional[List[Union[StudentMistake, Dict[str, Any], str]]] = None,
        question_types: Optional[List[QuestionType]] = None,
        num_questions: int = 3,
        exclude_questions: Optional[List[str]] = None,
        target_concept: Optional[str] = None,
        target_audience: Optional[str] = None,
        focus_areas: Optional[List[str]] = None,
    ) -> List[Question]:
        """
        Dedicated practice-generation API:
        Creates targeted questions and exercises based on the student's learning gaps,
        difficulty level, and previous mistakes.

        :param concept_or_source: Concept topic or reference study text.
        :param difficulty: Desired difficulty level (enum or string e.g. 'beginner').
        :param learning_gaps: Identified student learning gaps or weak subtopics.
        :param previous_mistakes: Student's past incorrect answers and misconceptions.
        :param question_types: List of QuestionType enums to generate.
        :param num_questions: Number of practice questions to generate.
        :param exclude_questions: List of previously seen question prompts to avoid repeating.
        :param target_concept: Specific concept title (defaults to summary of concept_or_source).
        :param target_audience: Optional learner level/audience description.
        :param focus_areas: Optional specific subtopics to focus on.
        :return: List of validated targeted Question objects.
        """
        if isinstance(difficulty, str):
            diff_level = DifficultyLevel.from_string(difficulty)
        else:
            diff_level = difficulty

        cfg = GenerationConfig(
            difficulty=diff_level,
            question_types=question_types,
            num_questions=num_questions,
            target_concept=target_concept or (concept_or_source[:80].strip() if len(concept_or_source) < 100 else None),
            target_audience=target_audience,
            focus_areas=focus_areas,
            learning_gaps=learning_gaps,
            previous_mistakes=previous_mistakes,
            exclude_questions=exclude_questions,
        )
        return self.generate_questions(concept_or_source, config=cfg)

    def evaluate_answer(
        self,
        question: Question,
        user_answer: str,
        history: Optional[List[RecallEvaluation]] = None,
    ) -> RecallEvaluation:
        """
        Evaluate a learner's recall response against the question and rubric.

        :param question: The Question that was attempted.
        :param user_answer: The student's submitted recall text.
        :param history: Optional prior evaluations for calculating next difficulty.
        :return: RecallEvaluation instance containing score, feedback, and next difficulty.
        """
        if not isinstance(question, Question):
            raise ValidationError("question must be an instance of Question.")

        prompt = build_evaluation_user_prompt(question, user_answer)

        raw_response = self.llm_client.generate(
            prompt=prompt,
            system_prompt=SYSTEM_EVALUATOR_PROMPT,
            json_mode=True,
        )

        parsed = self._extract_json(raw_response)
        if not isinstance(parsed, dict):
            raise ParsingError(f"Expected evaluation JSON dictionary, received {type(parsed).__name__}")

        score = float(parsed.get("score", 0.0))
        # Clamp score between 0.0 and 1.0
        score = max(0.0, min(1.0, score))
        is_correct = bool(parsed.get("is_correct", score >= 0.7))
        feedback = str(parsed.get("feedback", "No feedback provided.")).strip()
        suggested_review = parsed.get("suggested_review")
        concept_notes = parsed.get("concept_notes") or None

        # Determine next difficulty recommendation
        hist = list(history) if history else []
        temp_eval = RecallEvaluation(
            question_id=question.id,
            user_answer=user_answer,
            is_correct=is_correct,
            score=score,
            feedback=feedback,
            suggested_review=suggested_review,
            next_recommended_difficulty=question.difficulty,
            concept_notes=concept_notes,
        )
        hist.append(temp_eval)

        next_diff = self.difficulty_engine.calculate_next_difficulty(
            current_difficulty=question.difficulty,
            history=hist,
        )
        temp_eval.next_recommended_difficulty = next_diff

        self.validator.validate_evaluation(temp_eval)
        return temp_eval

    def get_hint(self, question: Question, hint_level: int = 1) -> str:
        """
        Retrieve or generate a hint for a question.

        :param question: The question being attempted.
        :param hint_level: 1 for subtle clue, 2 for more direct hint.
        :return: Hint text string.
        """
        if question.hints and 0 < hint_level <= len(question.hints):
            return question.hints[hint_level - 1]

        prompt = build_hint_prompt(question, hint_level=hint_level)
        hint_text = self.llm_client.generate(prompt=prompt)
        return hint_text.strip().strip('"')

    def adapt_difficulty(
        self,
        current_difficulty: DifficultyLevel,
        history: List[RecallEvaluation],
    ) -> DifficultyLevel:
        """Expose difficulty adaptation computation for external session managers."""
        return self.difficulty_engine.calculate_next_difficulty(current_difficulty, history)

    def _extract_json(self, text: str) -> Any:
        """
        Robustly extract and parse JSON from LLM responses, stripping code fences if present.
        """
        if not text or not text.strip():
            raise ParsingError("LLM returned an empty response.")

        clean = text.strip()

        # Handle ```json ... ``` markdown blocks
        match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", clean, re.IGNORECASE)
        if match:
            clean = match.group(1).strip()

        # Try direct parse
        try:
            return json.loads(clean)
        except json.JSONDecodeError:
            pass

        # Try to locate array bracket [ ... ] or object brace { ... }
        start_bracket = clean.find("[")
        end_bracket = clean.rfind("]")
        start_brace = clean.find("{")
        end_brace = clean.rfind("}")

        if start_bracket != -1 and end_bracket > start_bracket:
            try:
                return json.loads(clean[start_bracket : end_bracket + 1])
            except json.JSONDecodeError:
                pass

        if start_brace != -1 and end_brace > start_brace:
            try:
                return json.loads(clean[start_brace : end_brace + 1])
            except json.JSONDecodeError:
                pass

        raise ParsingError(f"Could not parse valid JSON from LLM output:\n{text[:200]}...")
