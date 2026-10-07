from pydantic import BaseModel, Field
from typing import Optional, Literal

class DiagnosticInput(BaseModel):
    student_id: str
    question: str
    student_response: str
    expected_answer: str
    topic: str
    previous_attempts: int = 0
    mistake_history: Optional[list] = None

class DiagnosticResult(BaseModel):
    student_id: str
    concept: str
    understanding_level: Literal["None", "Partial", "Adequate", "Mastered"]
    error_type: Literal[
        "CONCEPTUAL_ERROR", 
        "MISCONCEPTION", 
        "PROCEDURAL_ERROR", 
        "CALCULATION_ERROR", 
        "CONCEPT_CONFUSION", 
        "APPLICATION_GAP", 
        "INCOMPLETE_UNDERSTANDING", 
        "CARELESS_ERROR",
        "NONE"
    ]
    knowledge_gap: str
    misconception: Optional[str] = None
    recurring_error: bool = False
    error_frequency: int = 1
    severity: Literal["LOW", "MEDIUM", "HIGH"]
    confidence: float = Field(ge=0.0, le=1.0)
    diagnostic_summary: str
