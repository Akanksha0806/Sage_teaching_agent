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


def test_unknown_student():
    orchestrator = Orchestrator()

    result = orchestrator.process_request(
        "UNKNOWN",
        "I want to learn Python"
    )

    assert result["success"] is False
    assert result["message"] == "Student profile not found."
