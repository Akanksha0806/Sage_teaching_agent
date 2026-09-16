from .profile import StudentProfile
from .memory import StudentMemory


class StudentContextAgent:
    """Manages and updates the student's learning context."""

    def __init__(self, memory: StudentMemory):
        self.memory = memory

    def get_student_context(self, student_id: str):
        """Retrieve the student's current profile."""
        return self.memory.load_profile(student_id)

    def create_student_profile(
        self,
        student_id: str,
        name: str,
        academic_level: str = "",
        branch: str = "",
    ):
        """Create a new student profile."""

        profile = StudentProfile(
            student_id=student_id,
            name=name,
            academic_level=academic_level,
            branch=branch,
        )

        self.memory.save_profile(profile)

        return profile

    def update_learning_goal(
        self,
        student_id: str,
        goal: str,
    ):
        """Add a new learning goal to the student's profile."""

        profile = self.memory.load_profile(student_id)

        if profile is None:
            raise ValueError("Student profile not found.")

        if goal not in profile.learning_goals:
            profile.learning_goals.append(goal)

        self.memory.save_profile(profile)

        return profile

    def add_target_concept(
        self,
        student_id: str,
        concept: str,
    ):
        """Add a concept that the student wants to learn."""

        profile = self.memory.load_profile(student_id)

        if profile is None:
            raise ValueError("Student profile not found.")

        if concept not in profile.target_concepts:
            profile.target_concepts.append(concept)

        self.memory.save_profile(profile)

        return profile

    def add_known_concept(
        self,
        student_id: str,
        concept: str,
    ):
        """Add a concept that the student already knows."""

        profile = self.memory.load_profile(student_id)

        if profile is None:
            raise ValueError("Student profile not found.")

        if concept not in profile.known_concepts:
            profile.known_concepts.append(concept)

        self.memory.save_profile(profile)

        return profile