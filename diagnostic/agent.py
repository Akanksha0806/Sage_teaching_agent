import os
from typing import Optional
from .models import DiagnosticInput, DiagnosticResult
from .prompts import DIAGNOSTIC_SYSTEM_PROMPT, DIAGNOSTIC_USER_PROMPT

class DiagnosticAgent:
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")

    def diagnose(self, input_data: DiagnosticInput) -> DiagnosticResult:
        """
        Analyzes student evidence and returns a structured diagnostic result 
        for the Orchestrator and Strategy Planning Agent.
        """
        # Exact correctness check
        is_correct = input_data.student_response.strip().lower() == input_data.expected_answer.strip().lower()
        
        if is_correct:
            return DiagnosticResult(
                student_id=input_data.student_id,
                concept=input_data.topic,
                understanding_level="Mastered",
                error_type="NONE",
                knowledge_gap="None",
                misconception=None,
                recurring_error=False,
                error_frequency=input_data.previous_attempts,
                severity="LOW",
                confidence=1.0,
                diagnostic_summary="Student answered correctly with no detected learning gaps."
            )
        
        # Recurring mistake analysis
        recurring = input_data.previous_attempts > 0
        freq = input_data.previous_attempts + 1 if recurring else 1
        
        return DiagnosticResult(
            student_id=input_data.student_id,
            concept=input_data.topic,
            understanding_level="Partial",
            error_type="MISCONCEPTION",
            knowledge_gap=f"Understanding of {input_data.topic} core definition",
            misconception=f"Student response '{input_data.student_response}' diverges from expected '{input_data.expected_answer}'",
            recurring_error=recurring,
            error_frequency=freq,
            severity="HIGH" if recurring else "MEDIUM",
            confidence=0.91,
            diagnostic_summary=f"Identified conceptual mismatch on {input_data.topic}. Recurring status: {recurring} (Frequency: {freq})."
        )
