"""Rule-based scaffolding; correctness is supplied by the evaluation agent."""

import json
from copy import deepcopy
from pathlib import Path


class NudgeDependencyAgent:
    """Use one instance per application. Optional JSON storage survives restarts.

    Storage is intended for a single-process demo, not concurrent web workers.
    A problem_id identifies one exercise instance, not a reusable question template.
    """

    def __init__(self, storage_path=None):
        self.storage_path = Path(storage_path) if storage_path else None
        self.students = {}
        if self.storage_path and self.storage_path.exists():
            self.students = json.loads(self.storage_path.read_text(encoding="utf-8"))

    def _save(self):
        if self.storage_path:
            self.storage_path.parent.mkdir(parents=True, exist_ok=True)
            temporary = self.storage_path.with_suffix(self.storage_path.suffix + ".tmp")
            temporary.write_text(json.dumps(self.students, indent=2), encoding="utf-8")
            temporary.replace(self.storage_path)

    @staticmethod
    def _metrics(state, concept):
        problems = [p for p in state["problems"].values() if p["concept"] == concept]
        completed = [p for p in problems if p["completed"]]
        assisted = sum(p["hints_delivered"] > 0 for p in completed)
        correct = [p for p in completed if p["correct"]]
        independent = sum(p["hints_delivered"] == 0 for p in correct)
        return {
            "completed_problems": len(completed),
            "help_requests": sum(p["help_requests"] for p in problems),
            "hints_delivered": sum(p["hints_delivered"] for p in problems),
            "hint_dependency": assisted / len(completed) if completed else None,
            "independent_success_rate": independent / len(completed) if completed else None,
            "independent_correct_problems": independent,
        }

    def process(self, request):
        """Accept a dict and return a JSON-serializable decision.

        Actions: hint (default), attempt, complete, metrics.
        Evaluation actions require is_correct: bool; complete finalizes an exercise.
        hints is a list ordered from a small clue to a more specific next-step hint.
        event_id is optional and makes retries idempotent within this student's history.
        """
        if not isinstance(request, dict):
            raise ValueError("request must be a dictionary")
        student_id = request.get("student_id")
        action = request.get("action", "hint")
        context = request.get("context") or {}
        if not isinstance(context, dict):
            raise ValueError("context must be a dictionary")
        concept = request.get("concept") or request.get("topic")
        if not concept:
            targets = context.get("target_concepts", [])
            concept = targets[0] if isinstance(targets, list) and targets else None
        if not isinstance(student_id, str) or not student_id.strip():
            raise ValueError("student_id must be a non-empty string")
        if not isinstance(concept, str) or not concept.strip():
            raise ValueError("concept or topic must be a non-empty string")
        if action not in {"hint", "attempt", "complete", "metrics"}:
            raise ValueError("unsupported action")
        event_id = request.get("event_id")
        if event_id is not None and (not isinstance(event_id, str) or not event_id.strip()):
            raise ValueError("event_id must be a non-empty string")
        hints = request.get("hints", [])
        if not isinstance(hints, list) or any(not isinstance(h, str) or not h.strip() for h in hints):
            raise ValueError("hints must be a list of non-empty strings")
        if action in {"attempt", "complete"} and type(request.get("is_correct")) is not bool:
            raise ValueError("evaluation actions require is_correct as a boolean")
        problem_id = request.get("problem_id")
        if action != "metrics" and (not isinstance(problem_id, str) or not problem_id.strip()):
            raise ValueError("problem_id is required for tracking an exercise")

        state = deepcopy(self.students.get(student_id, {"problems": {}, "events": {}}))
        if event_id and event_id in state["events"]:
            previous = state["events"][event_id]
            if previous["request"] != request:
                raise ValueError("event_id was already used for a different request")
            return deepcopy(previous["response"])

        result = {"student_id": student_id, "concept": concept,
                  "action": action, "hint_level": 0, "hint": None, "trigger": None}
        if action == "metrics":
            result["message"] = "Learning assistance metrics."
        else:
            problem = state["problems"].setdefault(problem_id, {
                "concept": concept, "attempts": 0, "help_requests": 0,
                "hints_delivered": 0, "completed": False, "correct": False,
            })
            if problem["concept"] != concept:
                raise ValueError("problem_id already belongs to another concept")
            if problem["completed"]:
                raise ValueError("exercise is complete; use a new problem_id")
            if action in {"attempt", "complete"}:
                problem["attempts"] += 1
                problem["correct"] = request["is_correct"]
                problem["completed"] = action == "complete"
                result["message"] = (
                    "Try a similar problem independently."
                    if request["is_correct"] else
                    "Review your last step. You can request a hint if you need one."
                )
            else:
                problem["help_requests"] += 1
                # Give an attempt-first nudge once, then offer support even if stuck.
                if problem["attempts"] == 0 and problem["help_requests"] == 1:
                    result["message"] = "Try one step first: what do you know, and what could you do next?"
                    result["trigger"] = "attempt_first"
                elif hints and problem["hints_delivered"] < len(hints):
                    index = problem["hints_delivered"]
                    result["hint"] = hints[index]
                    result["hint_level"] = index + 1
                    problem["hints_delivered"] += 1
                    result["message"] = "Use this clue, then try the next step yourself."
                else:
                    result["message"] = "Explain where you got stuck so we can review that step together."
                    result["trigger"] = "review_concept"
                    result["hints_exhausted"] = True  # Flag for UI to show chat link

        metrics = self._metrics(state, concept)
        # Proposed demo thresholds, not measures of mastery or addiction.
        if result["trigger"] is None and metrics["completed_problems"] >= 3:
            if metrics["independent_success_rate"] >= 0.8:
                result["trigger"] = "reduce_assistance"
            elif metrics["hint_dependency"] >= 0.6:
                result["trigger"] = "guided_practice"
        result["metrics"] = metrics
        if event_id:
            state["events"][event_id] = {"request": deepcopy(request), "response": deepcopy(result)}
        old = self.students.get(student_id)
        self.students[student_id] = state
        try:
            self._save()
        except Exception:
            if old is None:
                del self.students[student_id]
            else:
                self.students[student_id] = old
            raise
        return result
