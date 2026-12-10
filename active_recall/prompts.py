"""Prompt templates and prompt generation helpers for active recall.
"""

from __future__ import annotations

import json
from typing import List, Optional
from active_recall.models import (
    DifficultyLevel,
    QuestionType,
    GenerationConfig,
    Question,
    StudentMistake,
)
from active_recall.difficulty import DifficultyEngine


SYSTEM_GENERATOR_PROMPT = """You are an expert cognitive scientist and educator specializing in Active Recall, Diagnostic Assessment, and Spaced Retrieval Practice.
Your goal is to create targeted practice questions and exercises based on the student's target concept, learning gaps, difficulty level, and previous mistakes.

Guidelines:
1. Ground every question strictly in the provided material or target domain concept.
2. Generate ACTIVE RECALL questions that require retrieval from memory, reasoning, or synthesis, rather than passive or purely explanatory text.
3. If previous mistakes or learning gaps are specified, craft targeted diagnostic questions specifically designed to uncover and remediate those misconceptions.
4. Formulate clear, unambiguous prompts. Do NOT give away the answer in the prompt.
5. Provide explicit expected answers, detailed explanations, and an evaluation rubric (grading criteria for full/partial credit).
6. Prevent repetitive, overlapping, or irrelevant questions. Vary scenarios, angles, and cognitive framing.
7. For multiple choice questions:
   - Provide 4 distinct, plausible options.
   - Avoid generic options like 'All of the above' or 'None of the above'.
   - Ensure only one answer is unmistakably correct.
8. For flashcards, open-ended, and fill-in-the-blank questions:
   - Target essential principles, causal mechanisms, definitions, comparisons, or problem solving.
9. Adhere strictly to the requested difficulty level and pedagogical depth (Bloom's Taxonomy).
10. Always return ONLY valid JSON matching the requested schema. No conversational filler or preamble.
"""

SYSTEM_EVALUATOR_PROMPT = """You are an expert tutor assessing a student's active recall performance.
Your objective is to evaluate the student's answer against the reference correct answer, explanation, and evaluation rubric fairly, objectively, and constructively.

Evaluation Criteria:
1. Conceptual Accuracy: Does the learner recall the core concept or mechanism, even if phrased in their own words?
2. Completeness & Rubric Compliance: Grade in accordance with the question's evaluation rubric if provided.
3. Misconceptions: Identify if any incorrect assumptions or hallucinations are present.
4. Scoring:
   - 1.0: Complete, accurate recall (minor stylistic differences allowed).
   - 0.7 - 0.9: Mostly accurate with minor omissions or slight imprecision.
   - 0.4 - 0.6: Partial recall, captured part of the concept but missed critical parts.
   - 0.1 - 0.3: Largely incorrect or tangential.
   - 0.0: Completely incorrect, irrelevant, or "I don't know".
5. Return strictly valid JSON with is_correct, score, feedback, suggested_review, and concept_notes.
   - concept_notes: Always include a brief (3-5 sentence) educational note about the correct concept,
     regardless of whether the student was right or wrong. This note should:
     • Reinforce the key principle tested
     • Highlight any common pitfalls or edge cases
     • Be written as a mini-lesson the student can refer back to
     If the student was correct, frame the note as a "great — here's the full picture" reinforcement.
     If incorrect, frame it as a targeted remediation note addressing the specific misconception.
"""


def build_generation_user_prompt(
    source_text: str,
    config: GenerationConfig,
    difficulty_engine: Optional[DifficultyEngine] = None,
) -> str:
    """Build the user prompt instructing the LLM to generate active recall questions."""
    engine = difficulty_engine or DifficultyEngine()
    diff_desc = engine.get_bloom_description(config.difficulty)
    diff_guidance = engine.get_guidance(config.difficulty)

    types_str = ", ".join(t.value for t in (config.question_types or [QuestionType.MULTIPLE_CHOICE]))
    concept_str = f"Target Concept: {config.target_concept}\n" if config.target_concept else ""
    focus_str = f"Focus Areas: {', '.join(config.focus_areas)}\n" if config.focus_areas else ""
    audience_str = f"Target Audience: {config.target_audience}\n" if config.target_audience else ""

    # Format learning gaps if provided
    gaps_section = ""
    if config.learning_gaps:
        gaps_list = "\n".join(f"- {gap}" for gap in config.learning_gaps)
        gaps_section = f"""
=== LEARNING GAPS TO TARGET ===
{gaps_list}
* Instructions: Target these specific learning gaps so the practice directly addresses areas where the learner is struggling.
"""

    # Format previous mistakes if provided
    mistakes_section = ""
    if config.previous_mistakes:
        mistake_lines = []
        for m in config.previous_mistakes:
            if isinstance(m, StudentMistake):
                line = f"- Concept: {m.concept} | Student's Previous Answer: '{m.incorrect_answer}'"
                if m.misconception:
                    line += f" | Misconception: {m.misconception}"
                if m.question_prompt:
                    line += f" | Prior Question: {m.question_prompt}"
                mistake_lines.append(line)
            elif isinstance(m, dict):
                c = m.get("concept", "General")
                ans = m.get("incorrect_answer", "")
                misc = m.get("misconception", "")
                mistake_lines.append(f"- Concept: {c} | Incorrect Answer: '{ans}' | Misconception: {misc}")
            else:
                mistake_lines.append(f"- {m}")
        mistakes_section = f"""
=== PREVIOUS MISTAKES & MISCONCEPTIONS TO REMEDIATE ===
{chr(10).join(mistake_lines)}
* Instructions: Generate questions that specifically address and remediate these previous errors. Test the underlying principles from a new perspective to ensure the student has overcome the misconception.
"""

    # Format exclude questions (anti-repetition)
    exclude_section = ""
    if config.exclude_questions:
        exclude_list = "\n".join(f"- {q}" for q in config.exclude_questions)
        exclude_section = f"""
=== PREVIOUSLY SEEN QUESTIONS (DO NOT REPEAT) ===
{exclude_list}
* Instructions: Do NOT generate questions that duplicate or closely resemble these existing questions. Formulate novel questions.
"""

    schema_example = [
        {
            "prompt": "Question text here?",
            "question_type": "multiple_choice",
            "difficulty": config.difficulty.value,
            "target_concept": config.target_concept or "Core Concept",
            "targeted_gap": "Specific misconception or learning gap addressed (or null)",
            "options": ["Option A", "Option B", "Option C", "Option D"],
            "correct_answer": "Option A",
            "explanation": "Clear explanation of why this answer is correct.",
            "evaluation_rubric": [
                "1.0: Correctly identifies Option A with sound reasoning.",
                "0.0: Selects an incorrect distractor."
            ],
            "hints": ["First gentle hint", "More direct second hint"],
            "source_reference": "Optional reference or section topic"
        }
    ]

    return f"""Please generate {config.num_questions} active recall question(s) from the following source material:

=== SOURCE MATERIAL / CONTEXT ===
{source_text}
=================================
{concept_str}{focus_str}{audience_str}{gaps_section}{mistakes_section}{exclude_section}
Requirements:
- Target Difficulty: {config.difficulty.value.upper()}
  * Description: {diff_desc}
  * Level Guidance:
{diff_guidance}
- Allowed Question Types: {types_str}
- IMPORTANT: Generate a MIX of question types. If multiple types are allowed, include at least 1-2 multiple choice questions and 1-2 open-ended questions. Vary the format across questions to keep practice engaging.
- Output Format:
Return a JSON array containing exactly {config.num_questions} question objects matching this structure:
```json
{json.dumps(schema_example, indent=2)}
```

Important:
- Return ONLY the JSON array. Do not enclose in markdown explanation outside the JSON code block.
- For flashcards, open-ended, and fill_in_the_blank, set "options" to null or omit it.
- For multiple choice, "options" must have 4 distinct options, and "correct_answer" must match one of the options verbatim.
- Provide "evaluation_rubric" containing 2-3 specific criteria for evaluating student answers.
- Ensure variety in question types - do NOT generate all questions of the same type when multiple types are allowed.
"""


def build_evaluation_user_prompt(
    question: Question,
    user_answer: str,
) -> str:
    """Build user prompt for evaluating a user's answer to a question."""
    q_dict = {
        "prompt": question.prompt,
        "question_type": question.question_type.value,
        "difficulty": question.difficulty.value,
        "target_concept": question.target_concept,
        "options": question.options,
        "correct_answer": question.correct_answer,
        "explanation": question.explanation,
        "evaluation_rubric": question.evaluation_rubric,
    }

    schema_example = {
        "is_correct": True,
        "score": 0.95,
        "feedback": "Concise, encouraging, and constructive analysis of what was right or missing.",
        "suggested_review": "Key topic or rule the student should review to master this concept.",
        "concept_notes": "A brief 3-5 sentence educational note reinforcing the concept, covering key principles, common pitfalls, or edge cases. Always include this, whether the answer was correct or not."
    }

    return f"""Assess the following student recall response:

=== QUESTION DETAILS ===
{json.dumps(q_dict, indent=2)}
========================

=== STUDENT ANSWER ===
{user_answer}
======================

Evaluate the student answer and output a JSON object with this exact schema:
```json
{json.dumps(schema_example, indent=2)}
```

Requirements:
- "is_correct" should be true if score >= 0.7, false otherwise.
- "score" must be a float between 0.0 and 1.0.
- Return ONLY the JSON object.
"""


def build_hint_prompt(question: Question, hint_level: int = 1) -> str:
    """Build a prompt to generate an adaptive hint if question doesn't already have one."""
    return f"""Provide a single progressive hint for this question without giving away the full answer.
Question: {question.prompt}
Target Answer: {question.correct_answer}
Explanation: {question.explanation}
Hint Level: {hint_level} (Level 1 is subtle, Level 2 is more direct).

Return only the hint text, nothing else.
"""
