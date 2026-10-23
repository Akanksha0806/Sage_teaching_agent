from typing import Any, Dict

from architecture.data_contracts import SAGEState


class SAGEOrchestrator:
    """
    Central orchestrator for the SAGE multi-agent learning system.

    Flow:
    PERCEIVE -> REASON -> PLAN -> ACT -> OBSERVE -> ADAPT
    """

    def __init__(
        self,
        context_agent=None,
        diagnostic_agent=None,
        planning_agent=None,
        retrieval_agent=None,
        evaluation_agent=None,
    ):
        self.context_agent = context_agent
        self.diagnostic_agent = diagnostic_agent
        self.planning_agent = planning_agent
        self.retrieval_agent = retrieval_agent
        self.evaluation_agent = evaluation_agent

    # ---------------------------------------------------------
    # PERCEIVE
    # ---------------------------------------------------------

    def perceive(self, student_input: Dict[str, Any]) -> Dict[str, Any]:

        print("\n[PERCEIVE] Collecting student information...")

        if self.context_agent:
            return self.context_agent.run(student_input)

        return student_input

    # ---------------------------------------------------------
    # REASON
    # ---------------------------------------------------------

    def reason(self, context: Dict[str, Any]) -> Dict[str, Any]:

        print("[REASON] Identifying learning needs...")

        if self.diagnostic_agent:
            return self.diagnostic_agent.run(context)

        return {
            "skill_gaps": [],
            "strengths": [],
            "weaknesses": []
        }

    # ---------------------------------------------------------
    # PLAN
    # ---------------------------------------------------------

    def plan(self, diagnostic: Dict[str, Any]) -> Dict[str, Any]:

        print("[PLAN] Creating personalized learning strategy...")

        if self.planning_agent:
            return self.planning_agent.run(diagnostic)

        return {
            "objectives": [],
            "topics": [],
            "activities": []
        }

    # ---------------------------------------------------------
    # ACT
    # ---------------------------------------------------------

    def act(self, learning_plan: Dict[str, Any]) -> Dict[str, Any]:

        print("[ACT] Retrieving/generating learning content...")

        if self.retrieval_agent:
            return self.retrieval_agent.run(learning_plan)

        return {
            "content": [],
            "resources": []
        }

    
    # ---------------------------------------------------------
    # OBSERVE
    # ---------------------------------------------------------

    def observe(
        self,
        content: Dict[str, Any],
        student_response: Dict[str, Any]
    ) -> Dict[str, Any]:

        print("[OBSERVE] Evaluating student response...")

        if self.evaluation_agent:
            evaluation = self.evaluation_agent.run({
                "content": content,
                "student_response": student_response
            })

            # Validate evaluation score
            score = evaluation.get("score")

            if isinstance(score, bool) or not isinstance(score, (int, float)):
                raise TypeError("Evaluation score must be a number")

            if not 0 <= score <= 100:
                raise ValueError(
                    "Evaluation score must be between 0 and 100"
                )

            return evaluation

        return {
            "score": 0,
            "feedback": "",
            "performance": "unknown"
        }

    # ---------------------------------------------------------
    # ADAPT
    # ---------------------------------------------------------

    def adapt(
        self,
        learning_plan: Dict[str, Any],
        evaluation: Dict[str, Any]
    ) -> Dict[str, Any]:

        print("[ADAPT] Updating learning strategy...")

        score = evaluation.get("score", 0)

        if score < 50:
            action = "Revise fundamentals and provide additional practice."
        elif score < 75:
            action = "Provide targeted practice for weak areas."
        else:
            action = "Increase difficulty and introduce advanced concepts."

        return {
            "previous_plan": learning_plan,
            "evaluation": evaluation,
            "adaptation": action
        }

    # ---------------------------------------------------------
    # COMPLETE WORKFLOW
    # ---------------------------------------------------------

    def run(
        self,
        student_input: Dict[str, Any],
        student_response: Dict[str, Any] | None = None
    ) -> Dict[str, Any]:

        print("\n====================================")
        print("       SAGE LEARNING WORKFLOW")
        print("====================================")

        # 1. Perceive
        context = self.perceive(student_input)

        # 2. Reason
        diagnostic = self.reason(context)

        # 3. Plan
        learning_plan = self.plan(diagnostic)

        # 4. Act
        content = self.act(learning_plan)

        # 5. Observe
        evaluation = self.observe(
            content,
            student_response or {}
        )

        # 6. Adapt
        adaptation = self.adapt(
            learning_plan,
            evaluation
        )

        return {
            "context": context,
            "diagnostic": diagnostic,
            "learning_plan": learning_plan,
            "content": content,
            "evaluation": evaluation,
            "adaptation": adaptation
        }