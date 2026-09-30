from student_context.agent import StudentContextAgent
from student_context.memory import StudentMemory


class Orchestrator:
    """
    Main interaction layer for SAGE.

    Receives a student's request and coordinates
    communication with the different SAGE agents.
    """

    def __init__(self):
        memory = StudentMemory()
        self.student_context_agent = StudentContextAgent(memory)

    def process_request(self, student_id, message):
        """
        Process a student's request.

        Currently:
        1. Retrieves the student's profile.
        2. Returns the student's context along with the request.

        Additional agents will be connected here as their
        implementations become available.
        """

        # Get the student's existing profile
        profile = self.student_context_agent.get_student_context(student_id)

        # Handle unknown student
        if profile is None:
            return {
                "success": False,
                "message": "Student profile not found."
            }

        # Return the request together with student context
        return {
            "success": True,
            "student_id": profile.student_id,
            "student_name": profile.name,
            "message": message,
            "context": profile.to_dict()
        }
