
from orchestrator.sage_orchestrator import SAGEOrchestrator


class MockAgent:
    def __init__(self, name, score=80):
        self.name = name
        self.score = score

    def run(self, data):
        if self.name == "context":
            return {
                "student_id": "ST001",
                "goals": ["Learn Python"],
                "background": {"level": "beginner"}
            }

        if self.name == "diagnostic":
            return {
                "skill_gaps": ["Functions", "OOP"],
                "strengths": ["Variables", "Loops"]
            }

        if self.name == "planner":
            return {
                "objectives": [
                    "Understand Python functions",
                    "Understand basic OOP"
                ],
                "topics": ["Functions", "Classes"],
                "activities": ["Practice problems", "Mini project"]
            }

        if self.name == "retrieval":
            return {
                "content": [
                    "Python Functions Tutorial",
                    "Python OOP Tutorial"
                ]
            }

        if self.name == "evaluation":
            return {
                "score": self.score,
                "feedback": "Test feedback"
            }

        return {}


def create_orchestrator(score=80):
    return SAGEOrchestrator(
        context_agent=MockAgent("context"),
        diagnostic_agent=MockAgent("diagnostic"),
        planning_agent=MockAgent("planner"),
        retrieval_agent=MockAgent("retrieval"),
        evaluation_agent=MockAgent("evaluation", score)
    )


def test_complete_sage_workflow():
    orchestrator = create_orchestrator()

    result = orchestrator.run(
        {
            "student_id": "ST001",
            "message": "I want to learn Python"
        },
        {
            "answers": ["..."]
        }
    )

    assert result["context"]["student_id"] == "ST001"
    assert len(result["diagnostic"]["skill_gaps"]) > 0
    assert len(result["learning_plan"]["topics"]) > 0
    assert len(result["content"]["content"]) > 0
    assert result["evaluation"]["score"] == 80
    assert "adaptation" in result


def test_low_score_triggers_adaptation():
    orchestrator = create_orchestrator(score=40)

    result = orchestrator.run(
        {
            "student_id": "ST001",
            "message": "I want to learn Python"
        },
        {
            "answers": ["..."]
        }
    )

    assert result["evaluation"]["score"] == 40
    assert "adaptation" in result
    assert result["adaptation"] is not None


def test_invalid_evaluation_score():
    orchestrator = create_orchestrator(score=120)

    try:
        orchestrator.run(
            {
                "student_id": "ST001",
                "message": "I want to learn Python"
            },
            {
                "answers": ["..."]
            }
        )
    except (ValueError, TypeError):
        return

    assert False, "Expected an error for an invalid evaluation score"
