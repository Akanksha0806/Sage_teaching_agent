# minimal-effort
### 👥 Squad 4

**TL:** Yenduru Akanksha (Architecture & Integration)  
* **Samhitha** — Student Context & Profile Agent  
* **Srihitha** — Diagnostic & Gap Identifier  
* **Jetin** — Strategy & Curriculum Planning Agent  
* **Jaishna** — Content Retrieval & Knowledge Base (RAG)  
* **Vaishnavi** — Active Recall & Practice Generator  
* **Vikhyath** — Evaluation & Mastery Tracker  
* **Aniketh** — Nudge & Dependency Management Agent  
* **Sushmitha** — System Evaluation & Analytics Module  
* **Sahasra** — Orchestrator & Student Chat Interface
* **Tanushree** - Student Dashboard and User Experince
# 🧠 SAGE — Adaptive AI Learning & Mastery System

> **The goal is not to keep the student with the AI. The goal is to make the student capable without the AI.**

SAGE is a **goal-oriented, multi-agent AI learning system** designed to help students achieve **long-term concept mastery** rather than simply providing answers.

Unlike conventional AI assistants that follow a simple:

```text
Student Question → AI Response
```

SAGE follows a continuous learning feedback loop:

```text
Perceive → Reason → Plan → Act → Observe → Adapt ↺
```

The system understands the learner's background, diagnoses knowledge gaps, creates a personalized learning strategy, provides relevant content, generates practice, evaluates performance, and continuously adapts until the learning objective is achieved.

---

# 🎯 Objectives

SAGE is designed to:

* Understand each student's learning background and goals.
* Identify knowledge gaps and misconceptions.
* Create personalized learning paths.
* Retrieve relevant educational content using RAG.
* Generate targeted active-recall exercises.
* Evaluate student responses and track mastery.
* Provide hints without creating excessive dependency on AI.
* Measure long-term learning effectiveness and retention.
* Adapt the learning strategy based on student performance.
* Encourage students to become independent learners.

---

# 🏗️ Work Breakdown Structure

| #      | Module                                       | Owner         | Domain                                                                                            | Data Needed                                                                           | Tools                                             | Output                                                                                         |
| ------ | -------------------------------------------- | ------------- | ------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------- | ------------------------------------------------- | ---------------------------------------------------------------------------------------------- |
| **1**  | **Student Context & Profile Agent**          | Samhitha      | Capture learning history, background, and goals                                                   | Historical performance, learning preferences, target concepts                         | LLM + Persistent Memory / DB                      | Personalized learner state & baseline context                                                  |
| **2**  | **Diagnostic & Gap Identifier**              | Srihitha      | Diagnose current understanding and identify misconceptions                                        | Quiz responses, user queries, mistake logs                                            | LLM + Diagnostic Prompts / Classifiers            | Detailed gap analysis & error classification                                                   |
| **3**  | **Strategy & Curriculum Planning Agent**     | Jetin         | Determine optimal teaching strategy and pedagogical approach                                      | Learner state, gap analysis, target mastery metrics                                   | LangChain / CrewAI Planner                        | Adaptive step-by-step learning path                                                            |
| **4**  | **Content Retrieval & Knowledge Base (RAG)** | Jaishna       | Retrieve relevant explanations, examples, and study materials                                     | Educational content, textbook data, concept maps                                      | ChromaDB / Vector DB + RAG                        | Contextualized concept guides & examples                                                       |
| **5**  | **Active Recall & Practice Generator**       | Vaishnavi     | Generate targeted practice questions and exercises                                                | Target concepts, difficulty levels, past errors                                       | Question Generator Tool / LLM                     | Dynamic practice problems & quizzes                                                            |
| **6**  | **Evaluation & Mastery Tracker**             | Vikhyath      | Assess student responses and track progress toward mastery                                        | Student answer inputs, rubric criteria, past mastery scores                           | Assessment Module + Math/Logic Evaluator          | Score breakdown, feedback, & updated mastery index                                             |
| **7**  | **Nudge & Dependency Management Agent**      | Aniketh       | Provide scaffolding/hints and encourage independent problem-solving                               | Hint dependency metrics, prompt frequency                                             | Behavioral Rules + LLM                            | Purposeful hints & dependency reduction triggers                                               |
| **8**  | **System Evaluation & Analytics Module**     | Sushmitha     | Measure teaching effectiveness and long-term retention                                            | Pre/post scores, attempt counts, retention data                                       | Analytics Engine + Evaluation Metrics             | Learning outcome metrics & efficiency reports                                                  |
| **9**  | **Orchestrator & Student Chat Interface**    | Sahasra       | Route queries, manage multi-agent feedback loop, and present responses                            | Outputs from Modules 1–8                                                              | LangChain / CrewAI Orchestrator                   | Unified, interactive learning session                                                          |
| **10** | **System Architecture & Integration**        | **Akanksha**  | **Team Lead — Overall system architecture and integration of all modules**                        | **Module interfaces, data flow, agent communication, system architecture**            | **System Architecture + Multi-Agent Integration** | **Integrated SAGE system architecture and coordinated multi-agent workflow**                   |
| **11** | **Student Dashboard & User Experience**      | **Tanushree** | **Design and develop the student-facing interface for learning, practice, progress, and mastery** | **Learner profile, learning path, quiz results, mastery scores, feedback, analytics** | **React / HTML-CSS-JavaScript / Streamlit**       | **Interactive student dashboard, learning interface, progress visualization, and practice UI** |

---

# 🔄 SAGE Learning Loop

SAGE is built around a continuous feedback loop rather than a one-time question-answer interaction.

### Traditional AI Assistant

```text
┌──────────────────────┐
│   Student Question   │
└──────────┬───────────┘
           ↓
┌──────────────────────┐
│     AI Response      │
└──────────────────────┘
```

### SAGE

```text
┌────────────────────────────────────────────────────────────────────┐
│                                                                    │
│  Student                                                           │
│     ↓                                                              │
│  Understand Context                                                │
│     ↓                                                              │
│  Diagnose                                                          │
│     ↓                                                              │
│  Choose Strategy                                                   │
│     ↓                                                              │
│  Teach                                                              │
│     ↓                                                              │
│  Practice / Active Recall                                          │
│     ↓                                                              │
│  Evaluate                                                          │
│     ↓                                                              │
│  Identify Gap                                                      │
│     ↓                                                              │
│  Adapt                                                              │
│     ↓                                                              │
│  ┌───────────────────────┐                                         │
│  │ Is Mastery Achieved?  │                                         │
│  └───────────┬───────────┘                                         │
│              │                                                     │
│       ┌──────┴──────┐                                              │
│       ↓             ↓                                              │
│     YES             NO                                             │
│       ↓             ↓                                              │
│  Continue       Re-teach /                                         │
│ Independently   Practice                                            │
│                     │                                              │
│                     └──────────────→ Adapt ↺                       │
│                                                                    │
└────────────────────────────────────────────────────────────────────┘
```

---

# 🧩 Multi-Agent Architecture

Each SAGE agent is responsible for a specific part of the learning process.

```text
                         ┌──────────────────────┐
                         │     👩‍🎓 Student      │
                         └──────────┬───────────┘
                                    │
                                    ▼
                    ┌─────────────────────────────┐
                    │  Orchestrator & Chat UI     │
                    │        Module 9             │
                    └─────────────┬───────────────┘
                                  │
                ┌─────────────────┼─────────────────┐
                │                 │                 │
                ▼                 ▼                 ▼
        ┌───────────────┐ ┌───────────────┐ ┌────────────────┐
        │ Student       │ │ Diagnostic &   │ │ Strategy &     │
        │ Context       │ │ Gap Identifier │ │ Curriculum     │
        │ Agent         │ │               │ │ Planner        │
        └───────┬───────┘ └───────┬───────┘ └───────┬────────┘
                │                 │                 │
                └─────────────────┼─────────────────┘
                                  ▼
                    ┌─────────────────────────────┐
                    │ Content Retrieval & RAG     │
                    │          Module 4           │
                    └─────────────┬───────────────┘
                                  │
                                  ▼
                    ┌─────────────────────────────┐
                    │ Active Recall & Practice    │
                    │          Module 5           │
                    └─────────────┬───────────────┘
                                  │
                                  ▼
                    ┌─────────────────────────────┐
                    │ Evaluation & Mastery        │
                    │          Module 6           │
                    └─────────────┬───────────────┘
                                  │
                                  ▼
                    ┌─────────────────────────────┐
                    │ Nudge & Dependency          │
                    │ Management Module 7         │
                    └─────────────┬───────────────┘
                                  │
                                  ▼
                    ┌─────────────────────────────┐
                    │ Analytics & Evaluation      │
                    │          Module 8           │
                    └─────────────┬───────────────┘
                                  │
                                  ▼
                         ┌──────────────────┐
                         │ Adapt Learning ↺ │
                         └──────────────────┘
```

---

# 📚 Learning Philosophy

SAGE is based on three major principles:

## 1. 🎯 Outcome > Engagement

SAGE prioritizes actual learning outcomes over maximizing the amount of time a student spends interacting with the system.

The system focuses on:

* Active recall
* Concept mastery
* Error correction
* Practice
* Independent problem-solving
* Long-term retention

The objective is **learning effectiveness**, not interaction time.

---

## 2. 🧠 Active Recall

Instead of continuously explaining concepts, SAGE encourages students to actively retrieve information.

The system can:

* Ask targeted questions.
* Generate practice problems.
* Revisit previously incorrect concepts.
* Increase or decrease difficulty based on performance.
* Test understanding before providing additional explanations.

---

## 3. 🚫 Non-Addictive by Design

SAGE avoids engagement mechanisms such as:

* ❌ Streaks
* ❌ Leaderboards
* ❌ Artificial points
* ❌ Endless recommendations
* ❌ Engagement-based rewards

Instead, SAGE uses:

* ✅ Clear learning objectives
* ✅ Personalized learning paths
* ✅ Individual progress tracking
* ✅ Mastery-based progression
* ✅ Sessions that can end once the learning goal is achieved

---

# 🔁 Mastery-Based Adaptation

SAGE continuously evaluates whether the student has achieved the required level of understanding.

```text
                    Student Attempts
                          │
                          ▼
                 ┌─────────────────┐
                 │    Evaluate     │
                 └────────┬────────┘
                          │
                          ▼
                 ┌─────────────────┐
                 │ Mastery Level   │
                 │    Updated      │
                 └────────┬────────┘
                          │
                 ┌────────▼────────┐
                 │  Mastered?      │
                 └───────┬─┬────────┘
                         │ │
                    YES  │ │  NO
                         │ │
             ┌───────────┘ └───────────┐
             ▼                         ▼
      Continue to next          Identify specific
          concept                    knowledge gap
             │                         │
             ▼                         ▼
      Independent              Re-teach / Practice
       learning                       │
                                       ▼
                                  Re-evaluate
                                       │
                                       └──────↺
```

---

# 📊 Key Metrics

SAGE can measure learning effectiveness using metrics such as:

| Metric                      | Purpose                                                     |
| --------------------------- | ----------------------------------------------------------- |
| **Mastery Score**           | Measures understanding of a concept                         |
| **Pre-Test Score**          | Establishes the student's initial knowledge                 |
| **Post-Test Score**         | Measures improvement after learning                         |
| **Attempt Count**           | Tracks practice effort                                      |
| **Error Rate**              | Identifies recurring mistakes                               |
| **Hint Dependency**         | Measures reliance on AI assistance                          |
| **Retention Score**         | Measures long-term knowledge retention                      |
| **Time to Mastery**         | Measures efficiency of the learning process                 |
| **Independent Performance** | Measures the student's ability to solve problems without AI |

---

# 🛠️ Proposed Technology Stack

### AI & LLM

* Large Language Models (LLMs)
* Diagnostic prompting
* Question generation
* Personalized feedback

### Agent Framework

* LangChain
* CrewAI
* Multi-agent orchestration

### Knowledge Retrieval

* RAG — Retrieval-Augmented Generation
* ChromaDB
* Vector databases
* Educational knowledge base
* Concept maps

### Data & Memory

* Persistent learner memory
* Student profile database
* Performance history
* Mistake logs
* Mastery tracking

### Analytics

* Learning outcome metrics
* Performance analytics
* Retention analysis
* Dependency analysis

---

# 🌟 What Makes SAGE Different?

| Traditional AI Tutor       | SAGE                                     |
| -------------------------- | ---------------------------------------- |
| Answers questions          | Builds mastery                           |
| Mostly reactive            | Goal-oriented                            |
| Single-turn interaction    | Continuous feedback loop                 |
| Generic responses          | Personalized learning                    |
| Explanation-focused        | Explanation + practice + evaluation      |
| Measures interaction       | Measures learning outcomes               |
| Can encourage repeated use | Designed to support independent learning |
| Limited learner memory     | Persistent learner context               |
| Static teaching approach   | Adaptive teaching strategy               |

---

# 🎓 Example Learning Journey

A student wants to learn **Binary Search Trees**.

```text
Student:
"I want to learn Binary Search Trees."
              │
              ▼
┌───────────────────────────┐
│ Student Context Agent     │
│ Understands background    │
└─────────────┬─────────────┘
              ▼
┌───────────────────────────┐
│ Diagnostic Agent          │
│ Finds knowledge gaps      │
└─────────────┬─────────────┘
              ▼
┌───────────────────────────┐
│ Strategy Agent            │
│ Creates learning path     │
└─────────────┬─────────────┘
              ▼
┌───────────────────────────┐
│ RAG Knowledge Base        │
│ Retrieves relevant        │
│ explanations/examples    │
└─────────────┬─────────────┘
              ▼
┌───────────────────────────┐
│ Practice Generator        │
│ Creates targeted problems │
└─────────────┬─────────────┘
              ▼
┌───────────────────────────┐
│ Evaluation Agent          │
│ Checks student's answers  │
└─────────────┬─────────────┘
              ▼
        ┌──────────────┐
        │   Mastered?  │
        └──────┬───────┘
           YES│   │NO
              │   │
              │   ▼
              │ Re-teach / Practice
              │   │
              │   └──────────↺
              ▼
       Next Learning Goal
```

---

# 🚀 Core Vision

SAGE is not designed to become a student's permanent dependency.

Instead, the system progressively reduces the amount of assistance required by the learner.

```text
High AI Assistance
        │
        ▼
Guided Learning
        │
        ▼
Targeted Practice
        │
        ▼
Reduced Hints
        │
        ▼
Independent Problem Solving
        │
        ▼
🎓 Independent Learner
```

> **SAGE measures success by how much the student can do without SAGE.**

---

# 👥 Team & Responsibilities

| Member        | Responsibility                           |
| ------------- | ---------------------------------------- |
| **Samhitha**  | Student Context & Profile Agent          |
| **Srihitha**  | Diagnostic & Gap Identifier              |
| **Jetin**     | Strategy & Curriculum Planning Agent     |
| **Jaishna**   | Content Retrieval & Knowledge Base (RAG) |
| **Vaishnavi** | Active Recall & Practice Generator       |
| **Vikhyath**  | Evaluation & Mastery Tracker             |
| **Aniketh**   | Nudge & Dependency Management Agent      |
| **Sushmitha** | System Evaluation & Analytics            |
| **Sahasra**   | Orchestrator & Student Chat Interface    |
| **Tanushree** | Student Dashboard and user experience    |
---

# 📌 Summary

**SAGE — Adaptive AI Learning & Mastery System** transforms AI tutoring from a simple question-answering system into a **closed-loop, mastery-oriented learning platform**.

The system:

```text
Understand
    ↓
Diagnose
    ↓
Plan
    ↓
Teach
    ↓
Practice
    ↓
Evaluate
    ↓
Adapt
    ↓
Master
    ↓
Independent Learning
```

Its central principle is simple:

> ## 🧠 Teach less over time. Enable more over time.
