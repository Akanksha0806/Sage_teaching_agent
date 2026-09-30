from student_context.agent import StudentContextAgent
from student_context.memory import StudentMemory


class Orchestrator:
    """
    Main interaction layer for SAGE.

    Receives student requests, retrieves student context,
    routes requests to registered agents, and combines
    their responses.
    """

    def __init__(self):
        memory = StudentMemory()
        self.student_context_agent = StudentContextAgent(memory)

        # Other SAGE agents can be registered here
        self.agents = {}

    def register_agent(self, name, agent):
        """
        Register another SAGE agent with the orchestrator.
        """
        self.agents[name] = agent

    def get_student_context(self, student_id):
        """
        Retrieve the student's existing profile.
        """
        profile = self.student_context_agent.get_student_context(
            student_id
        )

        if profile is None:
            return None

        return profile.to_dict()

    def route_request(self, message):
        """
        Decide which type of SAGE agent should handle
        the student's request.
        """

        text = message.lower()

        if any(word in text for word in [
            "diagnose",
            "mistake",
            "weak",
            "gap",
            "assessment"
        ]):
            return "diagnostic"

        if any(word in text for word in [
            "learn",
            "explain",
            "teach",
            "understand"
        ]):
            return "strategy"

        if any(word in text for word in [
            "practice",
            "quiz",
            "question",
            "test"
        ]):
            return "practice"

        if any(word in text for word in [
            "material",
            "notes",
            "example",
            "content"
        ]):
            return "rag"

        if any(word in text for word in [
            "evaluate",
            "score",
            "feedback",
            "mastery"
        ]):
            return "evaluation"

        return "general"

    def call_agent(self, agent_name, request):
        """
        Call a registered agent safely.

        If an agent is not available yet, return a
        graceful response instead of crashing.
        """

        agent = self.agents.get(agent_name)

        if agent is None:
            return {
                "success": False,
                "agent": agent_name,
                "message": (
                    f"{agent_name.capitalize()} agent "
                    "is not available yet."
                )
            }

        try:
            if hasattr(agent, "process"):
                result = agent.process(request)

                return {
                    "success": True,
                    "agent": agent_name,
                    "response": result
                }

            return {
                "success": False,
                "agent": agent_name,
                "message": (
                    f"{agent_name.capitalize()} agent "
                    "does not have a process method."
                )
            }

        except Exception as error:
            return {
                "success": False,
                "agent": agent_name,
                "message": f"Agent error: {str(error)}"
            }

    def process_request(self, student_id, message):
        """
        Main entry point for student requests.
        """

        # Step 1: Retrieve student context
        context = self.get_student_context(student_id)

        if context is None:
            return {
                "success": False,
                "message": "Student profile not found."
            }

        # Step 2: Route the request
        route = self.route_request(message)

        # Step 3: Prepare request for the selected agent
        agent_request = {
            "student_id": student_id,
            "message": message,
            "context": context
        }

        # Step 4: Call selected agent
        agent_result = self.call_agent(
            route,
            agent_request
        )

        # Step 5: Return unified response
        return {
            "success": True,
            "student_id": student_id,
            "student_name": context["name"],
            "message": message,
            "route": route,
            "context": context,
            "agent_result": agent_result
        }
