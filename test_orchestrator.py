from orchestrator.orchestrator import Orchestrator


def test_student_context():
    orchestrator = Orchestrator()

    result = orchestrator.process_request(
        "STU027",
        "I want to learn Machine Learning"
    )

    assert result["success"] is True
    assert result["student_name"] == "Rahul"


def test_strategy_routing():
    orchestrator = Orchestrator()

    assert (
        orchestrator.route_request(
            "I want to learn Machine Learning"
        )
        == "strategy"
    )


def test_practice_routing():
    orchestrator = Orchestrator()

    assert (
        orchestrator.route_request(
            "Give me a quiz"
        )
        == "practice"
    )


def test_diagnostic_routing():
    orchestrator = Orchestrator()

    assert (
        orchestrator.route_request(
            "I have a weak concept"
        )
        == "diagnostic"
    )


def test_rag_routing():
    orchestrator = Orchestrator()

    assert (
        orchestrator.route_request(
            "Give me notes and examples"
        )
        == "rag"
    )


def test_missing_student():
    orchestrator = Orchestrator()

    result = orchestrator.process_request(
        "UNKNOWN",
        "I want to learn Python"
    )

    assert result["success"] is False
