# Nudge & Dependency Management Agent — Aniketh

This module supports the student's independence through small hints and behavioral
rules. It does not grade answers. Correctness comes from the evaluation module.
This version uses Python's standard library and does not call an LLM.

## Run the presentation demo

From the repository root:

```console
python -m nudge.demo
python -m unittest discover -s tests -p "test_nudge.py" -v
```

The demo uses `2x + 6 = 14`: attempt-first nudge, two progressive hints,
simulated evaluation, and independent exercises that trigger reduced assistance.
Evaluation results in this demo are supplied, not calculated by this module.

## Request interface

```python
from nudge import NudgeDependencyAgent

agent = NudgeDependencyAgent()  # In-memory; optionally pass a JSON storage path.
response = agent.process({
    "student_id": "STU027",
    "concept": "Linear equations",
    "problem_id": "session-1-exercise-1",
    "action": "hint",
    "event_id": "request-1",
    "hints": ["What operation undoes adding 6?",
              "Subtract 6 from both sides, then undo multiplication."],
})
```

- `student_id` and `concept` are required; `topic` or the first
  `context.target_concepts` entry can supply the concept instead.
- `problem_id` identifies a single exercise instance and is required except for metrics.
- `action`: `hint` (default), `attempt`, `complete`, or `metrics`.
- `attempt` records evaluator feedback without ending the exercise; `complete`
  records the final evaluated attempt. Both require a real boolean `is_correct`.
  Do not send both events for the same attempt.
- `hints`: teacher/practice-agent supplied clues in increasing specificity. These
  must avoid revealing the final answer; this rule-based module cannot guarantee
  that arbitrary supplied content is answer-free. Exhausted/missing hints trigger review.
- `event_id`: optional unique request identifier. Repeated identical requests with
  the same ID return the original result without counting twice. Conflicting reuse fails.
- Responses contain `message`, `hint`, `hint_level`, `trigger`, and `metrics`.
  Callers should show both message and hint when a hint is present.

The first help request before an attempt encourages trying one step. A second
request provides a clue even if the student could not attempt the exercise.
Hints progress only when requested. Successful students receive an independent
practice prompt; guidance remains available when needed.

## Metrics and proposed rules

Metrics are tracked separately per student and concept:

- Hint dependency = completed exercises with at least one delivered hint /
  all completed exercises.
- Independent success rate = correctly completed exercises without a delivered
  hint / all completed exercises.
- Help requests and delivered hints include open and completed exercises.
- Rates are `null` before any exercise completes; a nudge alone is not a hint.
- After at least three completed exercises, independent success >= 80% triggers
  `reduce_assistance`; otherwise hint dependency >= 60% triggers `guided_practice`.

These are initial demonstration thresholds for team review. They are advisory
signals to the planner/orchestrator, not mastery scores. They summarize the full
stored history; a recent-window policy can be agreed later. Other triggers are
`attempt_first` and `review_concept`.

## Team integration

The reviewed `sahasra-orchestrator` branch registers agents and calls
`agent.process(request)`, so this class matches its calling convention:

```python
orchestrator.register_agent("nudge", agent)
# Until routing and exercise context are added to that branch:
result = orchestrator.call_agent("nudge", {
    "student_id": "STU027", "concept": "Linear equations",
    "problem_id": "session-1-exercise-1", "action": "hint",
    "hints": ["What operation undoes addition?"],
})
```

The current orchestrator does not route hint requests or carry a problem ID,
hint list, or evaluation feedback. Those fields need to be added by its owner
before end-to-end chat integration. They are not present on main yet.

Practice supplies exercise IDs and vetted hints; evaluation supplies correctness;
the profile agent supplies learner context; analytics consumes metrics; the
planner/orchestrator consumes triggers. RAG content should inform authoring hints
instead of being shown as a complete solution.

Optional JSON persistence is for a single-process demo. Use a shared transactional
store before deploying concurrent workers. Event history currently grows for the
lifetime of the store; define retention with the integration team. Default demo
execution creates no learner files and requires no network or credentials.
