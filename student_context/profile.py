from dataclasses import dataclass, field
from typing import Dict, List


@dataclass
class StudentProfile:
    """Stores the learner's background and learning context."""

    student_id: str
    name: str

    academic_level: str = ""
    branch: str = ""

    learning_goals: List[str] = field(default_factory=list)
    target_concepts: List[str] = field(default_factory=list)

    known_concepts: List[str] = field(default_factory=list)
    weak_concepts: List[str] = field(default_factory=list)

    learning_preferences: Dict[str, str] = field(default_factory=dict)

    performance_history: Dict[str, float] = field(default_factory=dict)

    def to_dict(self) -> dict:
        """Convert the profile into a dictionary."""
        return {
            "student_id": self.student_id,
            "name": self.name,
            "academic_level": self.academic_level,
            "branch": self.branch,
            "learning_goals": self.learning_goals,
            "target_concepts": self.target_concepts,
            "known_concepts": self.known_concepts,
            "weak_concepts": self.weak_concepts,
            "learning_preferences": self.learning_preferences,
            "performance_history": self.performance_history,
        }