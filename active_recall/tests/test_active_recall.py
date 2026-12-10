"""Comprehensive test suite for the active_recall library.
Written with standard library unittest for seamless execution without extra dependencies.
"""

from __future__ import annotations

import json
import unittest

from active_recall.models import (
    DifficultyLevel,
    QuestionType,
    Question,
    RecallEvaluation,
    GenerationConfig,
    StudentMistake,
)
from active_recall.difficulty import DifficultyEngine
from active_recall.validator import QuestionValidator
from active_recall.generator import ActiveRecallGenerator
from active_recall.llm import CallableLLMClient, create_llm_client
from active_recall.prompts import build_generation_user_prompt
from active_recall import load_sample_dataset
from active_recall.exceptions import (
    ValidationError,
    ParsingError,
    LLMGenerationError,
    InvalidDifficultyError,
)
from active_recall.tests.mock_llm import MockLLMClient


class TestActiveRecallModels(unittest.TestCase):
    """Test data models, serialization, and enum resolution."""

    def test_difficulty_level_parsing(self):
        self.assertEqual(DifficultyLevel.from_string("beginner"), DifficultyLevel.BEGINNER)
        self.assertEqual(DifficultyLevel.from_string("INTERMEDIATE"), DifficultyLevel.INTERMEDIATE)
        self.assertEqual(DifficultyLevel.from_string(" Advanced "), DifficultyLevel.ADVANCED)
        with self.assertRaises(ValueError):
            DifficultyLevel.from_string("expert")

    def test_question_type_parsing(self):
        self.assertEqual(QuestionType.from_string("flashcard"), QuestionType.FLASHCARD)
        self.assertEqual(QuestionType.from_string("multiple-choice"), QuestionType.MULTIPLE_CHOICE)
        self.assertEqual(QuestionType.from_string("open_ended"), QuestionType.OPEN_ENDED)
        self.assertEqual(QuestionType.from_string("TRUE_FALSE"), QuestionType.TRUE_FALSE)
        with self.assertRaises(ValueError):
            QuestionType.from_string("essay_long")

    def test_question_serialization(self):
        q = Question(
            prompt="What is recursion in programming?",
            question_type=QuestionType.OPEN_ENDED,
            difficulty=DifficultyLevel.BEGINNER,
            correct_answer="A function that calls itself with a terminating base condition.",
            explanation="Base conditions prevent infinite recursion stack overflows.",
            hints=["Think of Russian nesting dolls."],
            source_reference="CS101 Algorithms",
        )
        d = q.to_dict()
        self.assertEqual(d["question_type"], "open_ended")
        self.assertEqual(d["difficulty"], "beginner")
        self.assertEqual(d["correct_answer"], q.correct_answer)

        reconstructed = Question.from_dict(d)
        self.assertEqual(reconstructed.prompt, q.prompt)
        self.assertEqual(reconstructed.question_type, QuestionType.OPEN_ENDED)
        self.assertEqual(reconstructed.difficulty, DifficultyLevel.BEGINNER)

    def test_generation_config_defaults_and_validation(self):
        cfg = GenerationConfig()
        self.assertEqual(cfg.num_questions, 3)
        self.assertIn(QuestionType.MULTIPLE_CHOICE, cfg.question_types)

        with self.assertRaises(ValueError):
            GenerationConfig(num_questions=0)

    def test_student_mistake_model_and_config(self):
        mistake = StudentMistake(
            concept="Python GIL",
            incorrect_answer="The GIL makes multithreading faster on multiple cores.",
            misconception="Believing threading utilizes multiple cores for CPU-bound tasks in CPython.",
            question_prompt="Does Python threading speed up CPU-bound tasks on 8 cores?",
            question_type=QuestionType.TRUE_FALSE,
        )
        d = mistake.to_dict()
        self.assertEqual(d["concept"], "Python GIL")
        self.assertEqual(d["question_type"], "true_false")

        reconstructed = StudentMistake.from_dict(d)
        self.assertEqual(reconstructed.concept, mistake.concept)
        self.assertEqual(reconstructed.question_type, QuestionType.TRUE_FALSE)

        # Test config auto-normalizing dict mistakes
        cfg = GenerationConfig(
            previous_mistakes=[
                {"concept": "GIL", "incorrect_answer": "Yes", "misconception": "None"},
                mistake,
                "Simple string mistake"
            ],
            learning_gaps=["Concurrency vs Parallelism"],
            target_concept="CPython Internals",
            exclude_questions=["Question 1 to avoid"],
        )
        self.assertEqual(len(cfg.previous_mistakes), 3)
        self.assertIsInstance(cfg.previous_mistakes[0], StudentMistake)
        self.assertEqual(cfg.target_concept, "CPython Internals")
        self.assertIn("Concurrency vs Parallelism", cfg.learning_gaps)
        self.assertIn("Question 1 to avoid", cfg.exclude_questions)

    def test_question_rubric_and_gap_serialization(self):
        q = Question(
            prompt="Explain the difference between concurrency and parallelism.",
            question_type=QuestionType.OPEN_ENDED,
            difficulty=DifficultyLevel.INTERMEDIATE,
            correct_answer="Concurrency is dealing with lots of things at once; parallelism is doing lots of things at once.",
            explanation="Concurrency is about structure, parallelism is about simultaneous execution.",
            target_concept="Concurrency",
            targeted_gap="Confusing concurrent task switching with simultaneous execution",
            evaluation_rubric=[
                "1.0: Accurately differentiates structure vs simultaneous physical execution.",
                "0.0: Treats terms as completely interchangeable."
            ],
        )
        d = q.to_dict()
        self.assertEqual(d["target_concept"], "Concurrency")
        self.assertEqual(d["targeted_gap"], "Confusing concurrent task switching with simultaneous execution")
        self.assertEqual(len(d["evaluation_rubric"]), 2)

        reconstructed = Question.from_dict(d)
        self.assertEqual(reconstructed.target_concept, "Concurrency")
        self.assertEqual(reconstructed.evaluation_rubric, q.evaluation_rubric)


class TestQuestionValidator(unittest.TestCase):
    """Test validation rules for questions and evaluation responses."""

    def test_valid_multiple_choice(self):
        q = Question(
            prompt="Which data structure operates on a FIFO basis?",
            question_type=QuestionType.MULTIPLE_CHOICE,
            difficulty=DifficultyLevel.BEGINNER,
            options=["Queue", "Stack", "Tree", "Graph"],
            correct_answer="Queue",
            explanation="A Queue operates on First-In-First-Out principles.",
        )
        QuestionValidator.validate_question(q)

    def test_invalid_short_prompt(self):
        q = Question(
            prompt="Why?",
            question_type=QuestionType.OPEN_ENDED,
            difficulty=DifficultyLevel.BEGINNER,
            correct_answer="Valid answer",
            explanation="Explanation",
        )
        with self.assertRaises(ValidationError):
            QuestionValidator.validate_question(q)

    def test_invalid_mcq_options(self):
        q = Question(
            prompt="Which planet is the closest to the Sun?",
            question_type=QuestionType.MULTIPLE_CHOICE,
            difficulty=DifficultyLevel.BEGINNER,
            options=["Mercury"],  # Need at least 2 options
            correct_answer="Mercury",
            explanation="Mercury orbits nearest to the sun.",
        )
        with self.assertRaises(ValidationError):
            QuestionValidator.validate_question(q)

    def test_invalid_mcq_answer_not_in_options(self):
        q = Question(
            prompt="Which protocol secures web traffic?",
            question_type=QuestionType.MULTIPLE_CHOICE,
            difficulty=DifficultyLevel.BEGINNER,
            options=["HTTP", "FTP", "SMTP", "Telnet"],
            correct_answer="HTTPS",  # Not in options
            explanation="HTTPS uses TLS/SSL to encrypt traffic.",
        )
        with self.assertRaises(ValidationError):
            QuestionValidator.validate_question(q)

    def test_invalid_mcq_duplicate_options(self):
        q = Question(
            prompt="What is 2 + 2?",
            question_type=QuestionType.MULTIPLE_CHOICE,
            difficulty=DifficultyLevel.BEGINNER,
            options=["4", "4", "3", "5"],
            correct_answer="4",
            explanation="2+2=4",
        )
        with self.assertRaises(ValidationError):
            QuestionValidator.validate_question(q)

    def test_answer_leak_detection(self):
        q = Question(
            prompt="The powerhouse of the cell that generates ATP is known as mitochondria.",
            question_type=QuestionType.FILL_IN_THE_BLANK,
            difficulty=DifficultyLevel.BEGINNER,
            correct_answer="mitochondria",
            explanation="Mitochondria generate ATP.",
        )
        with self.assertRaises(ValidationError):
            QuestionValidator.validate_question(q)

    def test_evaluation_validation_bounds(self):
        valid_eval = RecallEvaluation(
            question_id="123",
            user_answer="Answer",
            is_correct=True,
            score=0.9,
            feedback="Good job",
        )
        QuestionValidator.validate_evaluation(valid_eval)

        invalid_eval = RecallEvaluation(
            question_id="123",
            user_answer="Answer",
            is_correct=True,
            score=1.5,  # Out of bounds
            feedback="Good",
        )
        with self.assertRaises(ValidationError):
            QuestionValidator.validate_evaluation(invalid_eval)

    def test_validator_rubric_validation(self):
        valid_q = Question(
            prompt="What is dynamic programming?",
            question_type=QuestionType.OPEN_ENDED,
            difficulty=DifficultyLevel.INTERMEDIATE,
            correct_answer="An algorithmic paradigm solving problems by combining solutions to overlapping subproblems.",
            explanation="Requires optimal substructure and overlapping subproblems.",
            evaluation_rubric=[
                "1.0: Identifies both optimal substructure and overlapping subproblems.",
                "0.5: Mentions memoization/tabulation without core theoretical criteria.",
            ],
        )
        QuestionValidator.validate_question(valid_q)

        invalid_rubric_q = Question(
            prompt="What is dynamic programming?",
            question_type=QuestionType.OPEN_ENDED,
            difficulty=DifficultyLevel.INTERMEDIATE,
            correct_answer="Valid answer",
            explanation="Valid explanation",
            evaluation_rubric="Not a list",  # type: ignore
        )
        with self.assertRaises(ValidationError):
            QuestionValidator.validate_question(invalid_rubric_q)

        empty_rubric_q = Question(
            prompt="What is dynamic programming?",
            question_type=QuestionType.OPEN_ENDED,
            difficulty=DifficultyLevel.INTERMEDIATE,
            correct_answer="Valid answer",
            explanation="Valid explanation",
            evaluation_rubric=[],  # Empty list
        )
        with self.assertRaises(ValidationError):
            QuestionValidator.validate_question(empty_rubric_q)

    def test_anti_repetition_filtering_and_detection(self):
        q1 = Question(
            prompt="What is the primary role of the CPU in modern computers?",
            question_type=QuestionType.OPEN_ENDED,
            difficulty=DifficultyLevel.BEGINNER,
            correct_answer="Executing instructions and orchestrating computations.",
            explanation="CPU fetches, decodes, and executes machine instructions.",
        )
        # Duplicate with minor rephrasing
        q2 = Question(
            prompt="What is the primary role of the CPU in modern computer systems?",
            question_type=QuestionType.OPEN_ENDED,
            difficulty=DifficultyLevel.BEGINNER,
            correct_answer="Executing instructions.",
            explanation="CPU executes machine instructions.",
        )
        # Distinct question
        q3 = Question(
            prompt="How does RAM differ from disk storage in terms of volatile memory?",
            question_type=QuestionType.OPEN_ENDED,
            difficulty=DifficultyLevel.BEGINNER,
            correct_answer="RAM is volatile temporary storage; disk is non-volatile.",
            explanation="RAM loses data upon power down.",
        )

        # Filtering in batch: q2 is filtered out as duplicate of q1
        unique = QuestionValidator.filter_repetitive_questions([q1, q2, q3])
        self.assertEqual(len(unique), 2)
        self.assertEqual(unique[0].prompt, q1.prompt)
        self.assertEqual(unique[1].prompt, q3.prompt)

        # Filtering against seen prompts
        seen = ["What is the primary role of the CPU in modern computers?"]
        filtered_against_seen = QuestionValidator.filter_repetitive_questions([q1, q3], seen_prompts=seen)
        self.assertEqual(len(filtered_against_seen), 1)
        self.assertEqual(filtered_against_seen[0].prompt, q3.prompt)

        # Uniqueness assertion raises ValidationError
        with self.assertRaises(ValidationError):
            QuestionValidator.check_uniqueness([q1, q2])


class TestDifficultyEngine(unittest.TestCase):
    """Test adaptive difficulty transitions and mastery scoring."""

    def setUp(self):
        self.engine = DifficultyEngine(streak_requirement=2)

    def test_bloom_descriptions(self):
        desc = self.engine.get_bloom_description(DifficultyLevel.BEGINNER)
        self.assertIn("Remember & Understand", desc)

    def test_invalid_difficulty_level(self):
        with self.assertRaises(InvalidDifficultyError):
            self.engine.get_bloom_description("super_hard")  # type: ignore

    def test_streak_calculation(self):
        h1 = [
            RecallEvaluation("1", "ans", True, 0.9, "fb"),
            RecallEvaluation("2", "ans", True, 0.85, "fb"),
        ]
        self.assertEqual(self.engine.calculate_streak(h1), 2)

        h2 = [
            RecallEvaluation("1", "ans", False, 0.3, "fb"),
            RecallEvaluation("2", "ans", False, 0.4, "fb"),
        ]
        self.assertEqual(self.engine.calculate_streak(h2), -2)

    def test_difficulty_promotion(self):
        high_history = [
            RecallEvaluation("1", "ans", True, 0.9, "fb"),
            RecallEvaluation("2", "ans", True, 0.85, "fb"),
        ]
        # From Beginner to Intermediate
        next_diff = self.engine.calculate_next_difficulty(DifficultyLevel.BEGINNER, high_history)
        self.assertEqual(next_diff, DifficultyLevel.INTERMEDIATE)

        # From Intermediate to Advanced
        next_diff = self.engine.calculate_next_difficulty(DifficultyLevel.INTERMEDIATE, high_history)
        self.assertEqual(next_diff, DifficultyLevel.ADVANCED)

        # Stays at Advanced
        next_diff = self.engine.calculate_next_difficulty(DifficultyLevel.ADVANCED, high_history)
        self.assertEqual(next_diff, DifficultyLevel.ADVANCED)

    def test_difficulty_demotion(self):
        low_history = [
            RecallEvaluation("1", "ans", False, 0.2, "fb"),
            RecallEvaluation("2", "ans", False, 0.3, "fb"),
        ]
        # From Advanced to Intermediate
        next_diff = self.engine.calculate_next_difficulty(DifficultyLevel.ADVANCED, low_history)
        self.assertEqual(next_diff, DifficultyLevel.INTERMEDIATE)

        # From Intermediate to Beginner
        next_diff = self.engine.calculate_next_difficulty(DifficultyLevel.INTERMEDIATE, low_history)
        self.assertEqual(next_diff, DifficultyLevel.BEGINNER)


class TestActiveRecallGenerator(unittest.TestCase):
    """Test full ActiveRecallGenerator workflows using mock LLM client."""

    def setUp(self):
        self.mock_llm = MockLLMClient()
        self.generator = ActiveRecallGenerator(llm_client=self.mock_llm)

    def test_generate_questions_success(self):
        source = "Mitochondria produce ATP. Python variables point to objects."
        questions = self.generator.generate_questions(source)
        self.assertEqual(len(questions), 2)
        self.assertEqual(questions[0].question_type, QuestionType.MULTIPLE_CHOICE)
        self.assertEqual(questions[1].question_type, QuestionType.OPEN_ENDED)
        self.assertIn("mitochondria", questions[0].prompt.lower())

    def test_generate_empty_source_raises(self):
        with self.assertRaises(ValidationError):
            self.generator.generate_questions("   ")

    def test_generate_questions_with_markdown_fences(self):
        raw_json = json.dumps([
            {
                "prompt": "What does SQL stand for?",
                "question_type": "multiple_choice",
                "difficulty": "beginner",
                "options": [
                    "Structured Query Language",
                    "Simple Question Language",
                    "Server Query Logic",
                    "Standard Quick Link"
                ],
                "correct_answer": "Structured Query Language",
                "explanation": "SQL is the standard language for relational databases."
            }
        ])
        fenced_output = f"```json\n{raw_json}\n```"
        self.mock_llm.queue_response(fenced_output)

        questions = self.generator.generate_questions("SQL is Structured Query Language.")
        self.assertEqual(len(questions), 1)
        self.assertEqual(questions[0].correct_answer, "Structured Query Language")

    def test_generate_questions_wrapped_in_dict(self):
        wrapped = json.dumps({
            "questions": [
                {
                    "prompt": "What is the Big-O time complexity of binary search?",
                    "question_type": "multiple_choice",
                    "difficulty": "intermediate",
                    "options": ["O(log n)", "O(n)", "O(n^2)", "O(1)"],
                    "correct_answer": "O(log n)",
                    "explanation": "Binary search halves search space each iteration."
                }
            ]
        })
        self.mock_llm.queue_response(wrapped)
        questions = self.generator.generate_questions("Binary search runs in logarithmic time.")
        self.assertEqual(len(questions), 1)
        self.assertEqual(questions[0].correct_answer, "O(log n)")

    def test_evaluate_answer(self):
        q = Question(
            prompt="What is the primary function of mitochondria?",
            question_type=QuestionType.OPEN_ENDED,
            difficulty=DifficultyLevel.BEGINNER,
            correct_answer="ATP generation",
            explanation="Mitochondria produce ATP through cellular respiration.",
        )
        evaluation = self.generator.evaluate_answer(
            question=q,
            user_answer="It produces ATP for cell energy.",
        )
        self.assertTrue(evaluation.is_correct)
        self.assertGreaterEqual(evaluation.score, 0.7)
        self.assertIn("ATP", evaluation.feedback)

    def test_get_hint_from_question(self):
        q = Question(
            prompt="Name the process plants use to convert sunlight into sugar.",
            question_type=QuestionType.FLASHCARD,
            difficulty=DifficultyLevel.BEGINNER,
            correct_answer="Photosynthesis",
            explanation="Chlorophyll absorbs photons to drive synthesis.",
            hints=["It starts with 'Photo-'", "Photo + Synthesis"],
        )
        hint1 = self.generator.get_hint(q, hint_level=1)
        self.assertEqual(hint1, "It starts with 'Photo-'")

        hint2 = self.generator.get_hint(q, hint_level=2)
        self.assertEqual(hint2, "Photo + Synthesis")

    def test_llm_failure_simulation(self):
        error_client = MockLLMClient(simulate_error=True)
        gen = ActiveRecallGenerator(llm_client=error_client)
        with self.assertRaises(LLMGenerationError):
            gen.generate_questions("Sample source text")

    def test_callable_llm_client(self):
        def echo_custom(prompt: str) -> str:
            return json.dumps([
                {
                    "prompt": "What does CPU stand for?",
                    "question_type": "multiple_choice",
                    "difficulty": "beginner",
                    "options": [
                        "Central Processing Unit",
                        "Central Peripheral Unit",
                        "Core Program Utility",
                        "Common Power Unit"
                    ],
                    "correct_answer": "Central Processing Unit",
                    "explanation": "CPU is the primary processor."
                }
            ])

        custom_client = CallableLLMClient(echo_custom)
        gen = ActiveRecallGenerator(llm_client=custom_client)
        qs = gen.generate_questions("A CPU executes computer instructions.")
        self.assertEqual(len(qs), 1)
        self.assertEqual(qs[0].correct_answer, "Central Processing Unit")

    def test_build_generation_user_prompt_with_mistakes_and_gaps(self):
        cfg = GenerationConfig(
            target_concept="CPython GIL",
            learning_gaps=["Understanding thread safety in reference counting"],
            previous_mistakes=[
                StudentMistake(
                    concept="CPython GIL",
                    incorrect_answer="Python threads run concurrently across 8 cores.",
                    misconception="Believing multithreading bypasses the GIL for CPU-bound work.",
                )
            ],
            exclude_questions=["What is the GIL?"],
            difficulty=DifficultyLevel.INTERMEDIATE,
        )
        prompt = build_generation_user_prompt("Python reference text", cfg)
        self.assertIn("Target Concept: CPython GIL", prompt)
        self.assertIn("=== LEARNING GAPS TO TARGET ===", prompt)
        self.assertIn("Understanding thread safety in reference counting", prompt)
        self.assertIn("=== PREVIOUS MISTAKES & MISCONCEPTIONS TO REMEDIATE ===", prompt)
        self.assertIn("Believing multithreading bypasses the GIL", prompt)
        self.assertIn("=== PREVIOUSLY SEEN QUESTIONS (DO NOT REPEAT) ===", prompt)
        self.assertIn("What is the GIL?", prompt)
        self.assertIn("evaluation_rubric", prompt)

    def test_generate_targeted_practice_api(self):
        mistake = StudentMistake(
            concept="Mitochondria",
            incorrect_answer="They synthesize proteins",
            misconception="Confusing mitochondria with ribosomes",
        )
        practice_questions = self.generator.generate_targeted_practice(
            concept_or_source="Cell biology and energy production",
            difficulty="intermediate",
            learning_gaps=["ATP synthesis vs protein translation"],
            previous_mistakes=[mistake],
            exclude_questions=["Earlier question"],
            num_questions=2,
        )
        self.assertEqual(len(practice_questions), 2)
        self.assertEqual(practice_questions[0].difficulty, DifficultyLevel.INTERMEDIATE)
        self.assertIsNotNone(practice_questions[0].evaluation_rubric)
        self.assertGreaterEqual(len(practice_questions[0].evaluation_rubric), 1)

    def test_anti_repetition_in_generator(self):
        # Enqueue response containing duplicate questions
        dup_json = json.dumps([
            {
                "prompt": "What is the primary function of mitochondria?",
                "question_type": "open_ended",
                "difficulty": "beginner",
                "correct_answer": "ATP generation",
                "explanation": "Produces ATP.",
            },
            {
                "prompt": "What is the primary function of mitochondria in cells?",
                "question_type": "open_ended",
                "difficulty": "beginner",
                "correct_answer": "ATP generation",
                "explanation": "Produces ATP.",
            },
            {
                "prompt": "Which organelle contains digestive enzymes?",
                "question_type": "open_ended",
                "difficulty": "beginner",
                "correct_answer": "Lysosome",
                "explanation": "Lysosomes break down cellular waste.",
            },
        ])
        self.mock_llm.queue_response(dup_json)
        qs = self.generator.generate_questions("Cell biology text")
        # Duplicate question should be pruned out
        self.assertEqual(len(qs), 2)
        self.assertEqual(qs[0].correct_answer, "ATP generation")
        self.assertEqual(qs[1].correct_answer, "Lysosome")


class TestSampleDataset(unittest.TestCase):
    """Test loading and validation of the sample question dataset deliverable."""

    def test_load_sample_dataset(self):
        dataset = load_sample_dataset()
        self.assertGreaterEqual(len(dataset), 5)

        difficulties = {q.difficulty for q in dataset}
        self.assertIn(DifficultyLevel.BEGINNER, difficulties)
        self.assertIn(DifficultyLevel.INTERMEDIATE, difficulties)
        self.assertIn(DifficultyLevel.ADVANCED, difficulties)

        qtypes = {q.question_type for q in dataset}
        self.assertIn(QuestionType.MULTIPLE_CHOICE, qtypes)
        self.assertIn(QuestionType.OPEN_ENDED, qtypes)
        self.assertIn(QuestionType.FILL_IN_THE_BLANK, qtypes)
        self.assertIn(QuestionType.TRUE_FALSE, qtypes)
        self.assertIn(QuestionType.FLASHCARD, qtypes)

        for q in dataset:
            # All sample questions must satisfy strict structural & pedagogical validation
            QuestionValidator.validate_question(q)
            self.assertIsNotNone(q.evaluation_rubric)
            self.assertGreaterEqual(len(q.evaluation_rubric), 1)
            self.assertIsNotNone(q.target_concept)
            self.assertIsNotNone(q.targeted_gap)


if __name__ == "__main__":
    unittest.main()
