"""Run from repository root: python -m nudge.demo"""

from .agent import NudgeDependencyAgent


def main():
    agent = NudgeDependencyAgent()
    exercise = {
        "student_id": "ANIKETH_DEMO", "concept": "Linear equations",
        "problem_id": "equation-1", "question": "Solve 2x + 6 = 14",
        "hints": ["What operation undoes adding 6?",
                  "Subtract 6 from both sides, then find what undoes multiplying by 2."],
    }
    print("Problem: Solve 2x + 6 = 14")
    for label, fields in [
        ("Student: Give me a hint", {"action": "hint"}),
        ("Student: I am stuck", {"action": "hint"}),
        ("Evaluator: First attempt was incorrect", {"action": "attempt", "is_correct": False}),
        ("Student: Another hint please", {"action": "hint"}),
        ("Evaluator: Student solved it correctly", {"action": "complete", "is_correct": True}),
    ]:
        response = agent.process({**exercise, **fields})
        print("\n" + label)
        print("SAGE:", response["hint"] or response["message"])
    print("\nNext: three independently solved exercises (simulated evaluator feedback).")
    for number in range(2, 5):
        response = agent.process({**exercise, "problem_id": f"equation-{number}",
                                  "action": "complete", "is_correct": True})
    print("Metrics:", response["metrics"])
    print("Trigger:", response["trigger"])
    # A fifth independent success reaches the proposed 80% threshold.
    response = agent.process({**exercise, "problem_id": "equation-5",
                              "action": "complete", "is_correct": True})
    print("After one more independent success:", response["trigger"])


if __name__ == "__main__":
    main()
