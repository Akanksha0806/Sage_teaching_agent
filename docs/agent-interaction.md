# SAGE Agent Interaction and Data Flow

## Workflow

```text
Student Input
     |
     v
Student Context Agent
     |
     v
Diagnostic Agent
     |
     v
Planning Agent
     |
     v
Content Retrieval / RAG
     |
     v
Student Learning Activity
     |
     v
Evaluation Agent
     |
     v
Adaptation Layer
     |
     +----> Updated Learning Plan
```

## Example Diagnostic Output

```json
{
  "strengths": ["Variables", "Loops"],
  "weaknesses": ["Functions"],
  "skill_gaps": ["Functions", "OOP"]
}
```

## Example Learning Plan

```json
{
  "objectives": ["Understand Python functions"],
  "topics": ["Functions", "Classes"],
  "activities": ["Practice problems"]
}
```

## Example Evaluation Output

```json
{
  "score": 80,
  "feedback": "Good understanding"
}
```

## Adaptation Rules

- Score below 50: Revise fundamentals.
- Score from 50 to below 75: Practice weak areas.
- Score from 75 to 100: Increase difficulty.

## Integration Contract

Agents receive dictionary-based input and return dictionary-based output
through the common `run(input_data)` method.

The orchestrator passes the output of each stage to the next stage.