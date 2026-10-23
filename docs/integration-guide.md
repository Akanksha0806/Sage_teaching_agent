# SAGE Integration Guide

## Purpose

This guide defines the standard process for connecting individual agents
to the central SAGE orchestrator.

## Agent Interface

Each agent must provide a method with the following structure:

```python
def run(self, input_data: dict) -> dict:
    pass
```

## Input and Output Requirements

Every team member should document:

- Required input fields
- Optional input fields
- Data types and expected formats
- Output fields
- Error handling behavior

## Connecting Agents

```python
from orchestrator import SAGEOrchestrator

orchestrator = SAGEOrchestrator(
    context_agent=context_agent,
    diagnostic_agent=diagnostic_agent,
    planning_agent=planning_agent,
    retrieval_agent=retrieval_agent,
    evaluation_agent=evaluation_agent,
)
```

Replace the variable names with the actual agent instances provided
by the team.

## Testing

Run the mock-agent integration tests before connecting real agents.

After integration, verify that:

1. Student input reaches the context agent.
2. Diagnostic results reach the planning agent.
3. The learning plan reaches the content retrieval agent.
4. Student responses reach the evaluation agent.
5. Evaluation results reach the adaptation layer.
6. Agent errors and invalid outputs are handled appropriately.

## Integration Status

- Common interface defined
- Data contracts defined
- Orchestration workflow implemented
- Mock integration tests provided
- Real-agent integration pending
- Final system validation pending