"""
Data Models for Strategy & Curriculum Planning Agent.
Defines core data structures for Learner Profiles, Diagnostic Results, Concept Nodes,
Teaching Strategies, Learning Path Nodes, and Structured Learning Plans.
"""

from dataclasses import dataclass, field, asdict
from enum import Enum
from typing import List, Dict, Any, Optional

class ActionType(str, Enum):
    TEACH = "TEACH"
    PRACTICE = "PRACTICE"
    REVIEW = "REVIEW"
    REMEDIATE = "REMEDIATE"
    ADVANCE = "ADVANCE"
    ASSESS = "ASSESS"

class NodeStatus(str, Enum):
    LOCKED = "LOCKED"
    READY = "READY"
    IN_PROGRESS = "IN_PROGRESS"
    MASTERED = "MASTERED"
    NEEDS_REVIEW = "NEEDS_REVIEW"
    SKIPPED = "SKIPPED"

class LearningStyle(str, Enum):
    VISUAL = "VISUAL"
    SOCRATIC = "SOCRATIC"
    HANDS_ON = "HANDS_ON"
    DIRECT = "DIRECT"
    PROJECT_BASED = "PROJECT_BASED"

class PacePreference(str, Enum):
    RELAXED = "RELAXED"
    STANDARD = "STANDARD"
    FAST_TRACK = "FAST_TRACK"

class ScaffoldingLevel(str, Enum):
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"
    NONE = "NONE"

@dataclass
class LearnerProfile:
    learner_id: str
    name: str
    target_goal: str
    background_experience: str = "Beginner"
    learning_style: LearningStyle = LearningStyle.HANDS_ON
    pace_preference: PacePreference = PacePreference.STANDARD
    max_weekly_hours: float = 10.0
    prior_knowledge: Dict[str, float] = field(default_factory=dict) # concept_id -> mastery score (0.0 to 1.0)
    preferred_difficulty: int = 2 # 1 (Beginner) to 5 (Advanced)

    def to_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        data['learning_style'] = self.learning_style.value
        data['pace_preference'] = self.pace_preference.value
        return data

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "LearnerProfile":
        data_copy = dict(data)
        if isinstance(data_copy.get('learning_style'), str):
            data_copy['learning_style'] = LearningStyle(data_copy['learning_style'])
        if isinstance(data_copy.get('pace_preference'), str):
            data_copy['pace_preference'] = PacePreference(data_copy['pace_preference'])
        return cls(**data_copy)

@dataclass
class DiagnosticConceptResult:
    concept_id: str
    score: float # 0.0 to 1.0
    confidence: float = 0.8 # 0.0 to 1.0
    misconceptions: List[str] = field(default_factory=list)
    time_taken_seconds: float = 0.0
    error_tags: List[str] = field(default_factory=list)

@dataclass
class DiagnosticResult:
    learner_id: str
    assessed_concepts: Dict[str, DiagnosticConceptResult] = field(default_factory=dict)
    prerequisite_gaps: List[str] = field(default_factory=list)
    identified_strengths: List[str] = field(default_factory=list)
    overall_readiness_score: float = 0.5

    def to_dict(self) -> Dict[str, Any]:
        return {
            "learner_id": self.learner_id,
            "assessed_concepts": {k: asdict(v) for k, v in self.assessed_concepts.items()},
            "prerequisite_gaps": self.prerequisite_gaps,
            "identified_strengths": self.identified_strengths,
            "overall_readiness_score": self.overall_readiness_score
        }

@dataclass
class ConceptNode:
    concept_id: str
    title: str
    description: str
    domain: str
    prerequisites: List[str] = field(default_factory=list) # concept_ids required before this
    difficulty_level: int = 2 # 1-5
    bloom_taxonomy_level: str = "Understand" # Remember, Understand, Apply, Analyze, Evaluate, Create
    default_target_mastery: float = 0.85 # default required score (0.0 to 1.0)
    estimated_minutes: int = 30
    is_core_foundation: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

@dataclass
class LearningPathStep:
    step_id: str
    concept_id: str
    concept_title: str
    action: ActionType
    difficulty_level: int
    scaffolding: ScaffoldingLevel
    teaching_strategy: str
    target_mastery: float
    current_mastery: float
    status: NodeStatus
    estimated_minutes: int
    prerequisite_ids: List[str] = field(default_factory=list)
    resource_recommendations: List[str] = field(default_factory=list)
    assessment_criteria: str = ""
    notes_or_remediation: str = ""

    def to_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        data['action'] = self.action.value
        data['scaffolding'] = self.scaffolding.value
        data['status'] = self.status.value
        return data

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "LearningPathStep":
        data_copy = dict(data)
        if isinstance(data_copy.get('action'), str):
            data_copy['action'] = ActionType(data_copy['action'])
        if isinstance(data_copy.get('scaffolding'), str):
            data_copy['scaffolding'] = ScaffoldingLevel(data_copy['scaffolding'])
        if isinstance(data_copy.get('status'), str):
            data_copy['status'] = NodeStatus(data_copy['status'])
        return cls(**data_copy)

@dataclass
class StructuredLearningPlan:
    plan_id: str
    learner_id: str
    target_goal: str
    created_at: str
    steps: List[LearningPathStep]
    total_estimated_hours: float
    current_step_index: int = 0
    adaptation_history: List[Dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "plan_id": self.plan_id,
            "learner_id": self.learner_id,
            "target_goal": self.target_goal,
            "created_at": self.created_at,
            "total_estimated_hours": round(self.total_estimated_hours, 2),
            "current_step_index": self.current_step_index,
            "steps": [step.to_dict() for step in self.steps],
            "adaptation_history": self.adaptation_history
        }

@dataclass
class PerformanceFeedback:
    learner_id: str
    step_id: str
    concept_id: str
    score: float # 0.0 to 1.0 achieved on step
    confidence_self_rating: float = 0.8 # 0.0 to 1.0
    completion_time_seconds: float = 300.0
    hints_used: int = 0
    error_tags: List[str] = field(default_factory=list)
    user_feedback_comments: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)
