"""Mock LLM client for deterministic, offline testing of active_recall workflows.
"""

from __future__ import annotations

import json
from typing import Any, Dict, List, Optional
from active_recall.llm import BaseLLMClient
from active_recall.exceptions import LLMGenerationError


class MockLLMClient(BaseLLMClient):
    """Configurable mock LLM client for testing without external API calls."""

    def __init__(
        self,
        default_generation_response: Optional[str] = None,
        default_evaluation_response: Optional[str] = None,
        simulate_error: bool = False,
        error_message: str = "Simulated LLM failure",
    ):
        self.simulate_error = simulate_error
        self.error_message = error_message
        self.call_count = 0
        self.history: List[Dict[str, Any]] = []

        self.custom_responses: List[str] = []

        # Default sample generation response
        self.default_generation_response = default_generation_response or json.dumps([
            {
                "prompt": "What is the primary function of mitochondria in eukaryotic cells?",
                "question_type": "multiple_choice",
                "difficulty": "intermediate",
                "target_concept": "Cell Biology: Organelles",
                "targeted_gap": "Energy conversion mechanisms",
                "options": [
                    "ATP energy production via oxidative phosphorylation",
                    "Lipid synthesis and protein glycosylation",
                    "DNA replication and transcription regulation",
                    "Digestive enzyme storage and waste breakdown"
                ],
                "correct_answer": "ATP energy production via oxidative phosphorylation",
                "explanation": "Mitochondria generate most of the chemical energy needed to power biochemical reactions via ATP.",
                "evaluation_rubric": [
                    "1.0: Selects ATP energy production via oxidative phosphorylation.",
                    "0.0: Selects non-energy organelle functions."
                ],
                "hints": [
                    "Think about the powerhouse of the cell.",
                    "It generates cellular energy currency (ATP)."
                ],
                "source_reference": "Cell Biology: Organelles"
            },
            {
                "prompt": "Explain the difference between mutable and immutable objects in Python.",
                "question_type": "open_ended",
                "difficulty": "intermediate",
                "target_concept": "Python Data Model",
                "targeted_gap": "In-place modification vs new object allocation",
                "options": None,
                "correct_answer": "Mutable objects (like lists, dicts) can be modified in place after creation, while immutable objects (like ints, strings, tuples) cannot have their internal state altered once allocated.",
                "explanation": "Mutability dictates whether memory state can change in-place or requires new object allocation.",
                "evaluation_rubric": [
                    "1.0: Explicitly contrasts in-place mutation with new object allocation and provides accurate examples (list vs tuple/string).",
                    "0.5: Mentions changeable vs unchangeable without memory or object reference nuance.",
                    "0.0: Confuses mutability with variable scope or assignment."
                ],
                "hints": ["Consider list vs tuple behavior."],
                "source_reference": "Python Data Model"
            }
        ])

        # Default sample evaluation response
        self.default_evaluation_response = default_evaluation_response or json.dumps({
            "is_correct": True,
            "score": 0.95,
            "feedback": "Excellent answer! You accurately recalled that mitochondria produce ATP through oxidative phosphorylation.",
            "suggested_review": "Review cellular respiration stages (Krebs cycle vs Electron Transport Chain)."
        })

    def queue_response(self, response_text: str) -> None:
        """Enqueue a specific raw text response for the next generate() call."""
        self.custom_responses.append(response_text)

    def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        json_mode: bool = False,
    ) -> str:
        self.call_count += 1
        self.history.append({
            "prompt": prompt,
            "system_prompt": system_prompt,
            "json_mode": json_mode,
        })

        if self.simulate_error:
            raise LLMGenerationError(self.error_message)

        if self.custom_responses:
            return self.custom_responses.pop(0)

        # Heuristic dispatch based on prompt content
        if "Assess the following student recall response" in prompt:
            return self.default_evaluation_response
        elif "Provide a single progressive hint" in prompt:
            return "Focus on the chemical energy currency created during cellular respiration."
        else:
            return self.default_generation_response
