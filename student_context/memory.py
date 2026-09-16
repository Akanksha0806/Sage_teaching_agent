import json
from pathlib import Path

from .profile import StudentProfile


class StudentMemory:
    """Handles saving and loading student profiles."""

    def __init__(self, file_path: str = "student_profiles.json"):
        self.file_path = Path(file_path)

    def save_profile(self, profile: StudentProfile) -> None:
        """Save a student profile to the JSON file."""

        profiles = {}

        if self.file_path.exists():
            with open(self.file_path, "r", encoding="utf-8") as file:
                profiles = json.load(file)

        profiles[profile.student_id] = profile.to_dict()

        with open(self.file_path, "w", encoding="utf-8") as file:
            json.dump(profiles, file, indent=4)

    def load_profile(self, student_id: str) -> StudentProfile | None:
        """Load a student profile using the student ID."""

        if not self.file_path.exists():
            return None

        with open(self.file_path, "r", encoding="utf-8") as file:
            profiles = json.load(file)

        data = profiles.get(student_id)

        if data is None:
            return None

        return StudentProfile(
            student_id=data["student_id"],
            name=data["name"],
            academic_level=data.get("academic_level", ""),
            branch=data.get("branch", ""),
            learning_goals=data.get("learning_goals", []),
            target_concepts=data.get("target_concepts", []),
            known_concepts=data.get("known_concepts", []),
            weak_concepts=data.get("weak_concepts", []),
            learning_preferences=data.get(
                "learning_preferences", {}
            ),
            performance_history=data.get(
                "performance_history", {}
            ),
        )