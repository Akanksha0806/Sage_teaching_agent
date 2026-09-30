from orchestrator.orchestrator import Orchestrator


def test_existing_student_request():
    orchestrator = Orchestrator()

    result = orchestrator.process_request(
        "STU027",
        "I want to learn Machine Learning"
    )

    assert result["success"] is True
    assert result["student_id"] == "STU027"
    assert result["student_name"] == "Rahul"
    assert result["message"] == "I want to learn Machine Learning"
    assert result["route"] == "strategy"


def test_unknown_student():
    orchestrator = Orchestrator()

    result = orchestrator.process_request(
        "UNKNOWN",
        "I want to learn Python"
    )

    assert result["success"] is False
    assert result["message"] == "Student profile not found."


def test_request_routing():
    orchestrator = Orchestrator()

    assert orchestrator.route_request("I have a mistake in this topic") == "diagnostic"
    assert orchestrator.route_request("I want to learn Python") == "strategy"
    assert orchestrator.route_request("Give me a practice quiz") == "practice"
    assert orchestrator.route_request("Show me learning notes") == "rag"
    assert orchestrator.route_request("Evaluate my mastery") == "evaluation"
    assert orchestrator.route_request("Hello SAGE") == "general"


def test_unavailable_agent():
    orchestrator = Orchestrator()

    result = orchestrator.call_agent(
        "practice",
        {
            "student_id": "STU027",
            "message": "Give me practice questions"
        }
    )

    assert result["success"] is False
    assert result["agent"] == "practice"
    assert "not available yet" in result["message"]


class DummyAgent:

    def process(self, request):
        return "Practice questions generated."


def test_registered_agent():
    orchestrator = Orchestrator()

    orchestrator.register_agent(
        "practice",
        DummyAgent()
    )

    result = orchestrator.call_agent(
        "practice",
        {
            "student_id": "STU027",
            "message": "Give me practice questions"
        }
    )

    assert result["success"] is True
    assert result["agent"] == "practice"
    assert result["response"] == "Practice questions generated."


def test_process_request_with_route():
    orchestrator = Orchestrator()

    result = orchestrator.process_request(
        "STU027",
        "Give me a practice quiz"
    )

    assert result["success"] is True
    assert result["student_id"] == "STU027"
    assert result["student_name"] == "Rahul"
    assert result["route"] == "practice"
    assert result["agent_result"]["success"] is False
    assert result["agent_result"]["agent"] == "practice"