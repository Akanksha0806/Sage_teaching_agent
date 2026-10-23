from dataclasses import dataclass, field
from typing import Any, Dict, List


@dataclass
class StudentContext:
    student_id: str
    goals: List[str] = field(default_factory=list)
    background: Dict[str, Any] = field(default_factory=dict)
    preferences: Dict[str, Any] = field(default_factory=dict)


@dataclass
class DiagnosticResult:
    strengths: List[str] = field(default_factory=list)
    weaknesses: List[str] = field(default_factory=list)
    skill_gaps: List[str] = field(default_factory=list)
    confidence: float = 0.0


@dataclass
class LearningPlan:
    objectives: List[str] = field(default_factory=list)
    topics: List[str] = field(default_factory=list)
    activities: List[str] = field(default_factory=list)
    duration: str = ""


@dataclass
class AgentResponse:
    agent_name: str
    status: str
    data: Dict[str, Any] = field(default_factory=dict)
    message: str = ""


@dataclass
class SAGEState:
    student: StudentContext
    diagnostic: DiagnosticResult | None = None
    learning_plan: LearningPlan | None = None
    content: Dict[str, Any] = field(default_factory=dict)
    evaluation: Dict[str, Any] = field(default_factory=dict)
    feedback: Dict[str, Any] = field(default_factory=dict)
    history: List[Dict[str, Any]] = field(default_factory=list)