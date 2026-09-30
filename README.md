# 🗺️ Strategy & Curriculum Planning Agent

**Assignee:** Jetin  
**Module:** `curriculum_planning_agent`  
**Repository:** `vnr-agenticai-jul-2026-b3/common`  

---

## 🎯 Objective

The **Strategy & Curriculum Planning Agent** converts learner context (background experience, learning style, pace preference, prior knowledge) and diagnosed concept gaps into a personalized, step-by-step **Structured Learning Path**. 

It dynamically determines pedagogical strategies (**TEACH**, **PRACTICE**, **REVIEW**, **REMEDIATE**, **ADVANCE**), enforces prerequisite concept dependency DAGs, sets dynamic target mastery levels, and real-time adapts the learning path based on student performance feedback.

---

## 🏗️ System Architecture

```
                                  ┌───────────────────────────┐
                                  │      Learner Profile      │
                                  └─────────────┬─────────────┘
                                                │
┌───────────────────────────┐                   ▼                  ┌───────────────────────────┐
│     Diagnostic Gaps       ├─────────►┌─────────────────┐─────────►│  Structured Learning Plan │
└───────────────────────────┘          │ Adaptive Path   │          └─────────────┬─────────────┘
                                       │    Planner      │                        │
┌───────────────────────────┐          └────────┬────────┘                        ▼
│ Concept Knowledge Graph   ├───────────────────┘                  ┌───────────────────────────┐
│   (Prerequisite DAG)      │                                      │ Downstream Payload JSON   │
└───────────────────────────┘                                      └───────────────────────────┘
                                                ▲
                                                │
                                  ┌─────────────┴─────────────┐
                                  │    Performance Feedback   │
                                  │   (Score, Hints, Errors)  │
                                  └───────────────────────────┘
```

---

## 🚀 Key Deliverables & Modules

| File | Purpose |
|------|---------|
| [agent.py](file:///C:/Users/spro8/.gemini/antigravity-ide/scratch/common/curriculum_planning_agent/agent.py) | High-level `StrategyCurriculumAgent` interface. Handles plan generation, adaptation, mastery target definitions, and downstream JSON export. |
| [adaptive_planner.py](file:///C:/Users/spro8/.gemini/antigravity-ide/scratch/common/curriculum_planning_agent/adaptive_planner.py) | Core adaptive path engine. Topologically orders prerequisite DAGs, injects gaps, and dynamically re-routes paths on performance feedback. |
| [knowledge_graph.py](file:///C:/Users/spro8/.gemini/antigravity-ide/scratch/common/curriculum_planning_agent/knowledge_graph.py) | Concept Directed Acyclic Graph (DAG), cycle validator, Kahn's topological sort algorithm, and gap analyzer. |
| [strategy_engine.py](file:///C:/Users/spro8/.gemini/antigravity-ide/scratch/common/curriculum_planning_agent/strategy_engine.py) | Pedagogical decision engine. Assigns action types, scaffolding levels (`HIGH`, `MEDIUM`, `LOW`, `NONE`), and teaching style directives. |
| [mastery_evaluator.py](file:///C:/Users/spro8/.gemini/antigravity-ide/scratch/common/curriculum_planning_agent/mastery_evaluator.py) | Multi-factor mastery formula, dynamic threshold calculation, and exponential decay models. |
| [models.py](file:///C:/Users/spro8/.gemini/antigravity-ide/scratch/common/curriculum_planning_agent/models.py) | Data classes for `LearnerProfile`, `DiagnosticResult`, `ConceptNode`, `LearningPathStep`, `StructuredLearningPlan`, and `PerformanceFeedback`. |
| [test_scenarios.py](file:///C:/Users/spro8/.gemini/antigravity-ide/scratch/common/curriculum_planning_agent/test_scenarios.py) | Comprehensive test suite covering 4 distinct learner persona test scenarios. |
| [app.py](file:///C:/Users/spro8/.gemini/antigravity-ide/scratch/common/curriculum_planning_agent/app.py) | Interactive dark-mode web dashboard & REST API server for visual DAG exploration and real-time path adaptation simulation. |

---

## ⚙️ Pedagogical Teaching Strategies & Transition Logic

The system defines 5 core teaching actions based on learner performance and diagnostic gaps:

1. **`TEACH`**: Direct conceptual instruction and guided explanation. Triggered for novel concepts or unvisited nodes.
2. **`PRACTICE`**: Interactive problem-solving, code labs, and exercises. Triggered when concept mastery is emerging (50%–75%).
3. **`REVIEW`**: Foundational prerequisite review. Triggered when severe failure (score < 40%) occurs, halting forward progress to mend foundational gaps.
4. **`REMEDIATE`**: Sub-task breakdown and high-scaffolding remediation. Triggered when performance drops below target (40%–64%) or hint reliance is high.
5. **`ADVANCE`**: Move to the next concept node. Triggered when effective score meets or exceeds target mastery threshold (e.g., $\ge 85\%$).

---

## 📊 Mastery Formula & Scoring Model

The composite **Effective Mastery Score** is computed as:

$$\text{Effective Mastery} = 0.60 \times \text{Score} + 0.20 \times \text{Self-Confidence} + 0.20 \times (1.0 - \min(1.0, 0.15 \times \text{Hints Used}))$$

- **Core Foundation Concepts**: Mandatory target threshold $\ge 90\%$.
- **Standard Domain Concepts**: Default target threshold $85\%$.
- **Fast-Track Electives**: Adjusted target threshold $75\% - 80\%$.

---

## 🧪 Persona Test Scenarios

Run the automated test suite:

```bash
python -m curriculum_planning_agent.test_scenarios
```

### Covered Persona Scenarios:
1. **Scenario 1: Complete Novice with Gaps** — Generates full prerequisite path starting from Python Fundamentals up to LLM Transformers.
2. **Scenario 2: Fast-Track Senior Engineer** — Prior knowledge of Python and Linear Algebra verified; skips mastered nodes and unlocks advanced nodes directly.
3. **Scenario 3: Struggling Learner (Remediation Trigger)** — Submits score of 45% with 3 hints; agent dynamically inserts a high-scaffolding `REMEDIATE` step.
4. **Scenario 4: Severe Failure (Prerequisite Review)** — Submits score of 25%; agent halts forward progression and injects a `REVIEW` step for missing prerequisite nodes.

---

## 🌐 Web Visualization Dashboard & API

Launch the web dashboard:

```bash
python -m curriculum_planning_agent.app
```

Open [http://localhost:8080](http://localhost:8080) in your browser to interactively test persona presets, view the DAG visualizer, simulate student feedback sliders, and inspect downstream JSON payload contracts!

---

## 📦 Downstream Integration Contract Example

```json
{
  "version": "1.0",
  "agent_id": "Strategy_Curriculum_Planner_Jetin",
  "learner_id": "user_demo",
  "plan_id": "plan_a1b2c3d4",
  "target_goal": "Transformers & Large Language Models (LLMs)",
  "total_estimated_hours": 7.5,
  "active_step": {
    "step_id": "step_1_python_basics",
    "concept_id": "python_basics",
    "action": "TEACH",
    "scaffolding": "HIGH",
    "teaching_strategy": "Introduce core principles of Python Fundamentals tailored to HANDS_ON learning style.",
    "target_mastery": 0.9,
    "status": "READY"
  }
}
```
