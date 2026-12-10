# Active Recall 🧠

A production-grade, modular Python framework for generating cognitive active recall questions, evaluating learner responses with nuanced grading, and adapting difficulty using Bloom's Taxonomy.

Designed with **zero external dependencies**—the built-in HTTP clients for OpenAI-compatible endpoints and Google Gemini rely exclusively on the Python standard library (`urllib.request`).

---

## 📁 Package Architecture

```text
active_recall/
│
├── __init__.py           # Public API package exports
├── generator.py          # ActiveRecallGenerator orchestrator (practice & recall)
├── models.py             # Data models (Question, StudentMistake, Evaluation, Config, Enums)
├── prompts.py            # Pedagogical prompt engineering templates
├── validator.py          # Structural, anti-leak & anti-repetition validation
├── difficulty.py         # Bloom's taxonomy engine & adaptive progression
├── llm.py                # Zero-dependency LLM clients (OpenAI, Gemini, Callables)
├── exceptions.py         # Clear domain-specific error hierarchy
├── sample_dataset.json   # Curated multi-format benchmark practice dataset
├── README.md             # Architecture guide and usage documentation
│
└── tests/
    ├── __init__.py
    ├── mock_llm.py       # Deterministic mock client for offline testing
    └── test_active_recall.py # Full test suite (32 tests)
```

---

## 🚀 Key Features

- **Multi-Format Question Generation**: Supports Multiple Choice (MCQ), Flashcards, Open-Ended synthesis, Fill-in-the-blank, and True/False questions.
- **Targeted Practice from Learning Gaps & Previous Mistakes**: Generates tailored exercises addressing specific learner misconceptions (`StudentMistake`) without repeating prior prompts.
- **Bloom's Taxonomy Progression**:
  - `BEGINNER`: Remember & Understand (definitions, basic terms).
  - `INTERMEDIATE`: Apply & Compare (mechanisms, trade-offs, real scenarios).
  - `ADVANCED`: Analyze & Synthesize (edge cases, failure modes, system optimizations).
- **Rubric Generation & Nuanced Response Evaluation**: Produces 3-tier grading rubrics for questions and evaluates student answers (0.0 to 1.0) on conceptual accuracy.
- **Anti-Repetition & Uniqueness Enforcement**: Prevents duplicate or near-identical questions from entering sessions using Jaccard word similarity and history exclusion.
- **Adaptive Difficulty Engine**: Automatically increases or lowers challenge level based on learner streaks and exponential moving average (EMA) mastery.
- **Answer-Leak Prevention & Structural Validation**: Enforces invariants (e.g. at least 2 distinct choices for MCQ, prompt length check, ensuring answers aren't leaked in the prompt).
- **Flexible Zero-Dependency LLM Integration**: Works with OpenAI, Groq, DeepSeek, Ollama, vLLM, Google Gemini, or custom function callables.

---

## ⚡ Quickstart

### 1. Generating Questions with OpenAI or Compatible Providers

```python
import os
from active_recall import (
    ActiveRecallGenerator,
    GenerationConfig,
    DifficultyLevel,
    QuestionType,
    create_llm_client,
)

# Set your API key
os.environ["OPENAI_API_KEY"] = "your-api-key"

# Initialize generator with OpenAI (or Groq, DeepSeek, Ollama)
generator = ActiveRecallGenerator(
    llm_client=create_llm_client("openai", model="gpt-4o-mini")
)

# Reference material
source_text = """
Python's Global Interpreter Lock (GIL) is a mutex that prevents multiple native threads
from executing Python bytecodes at once in CPython. While it simplifies memory management
for reference counting, it limits CPU-bound multi-threading performance.
"""

# Configure desired recall session
config = GenerationConfig(
    difficulty=DifficultyLevel.INTERMEDIATE,
    question_types=[QuestionType.MULTIPLE_CHOICE, QuestionType.OPEN_ENDED],
    num_questions=2
)

questions = generator.generate_questions(source_text, config=config)

for idx, q in enumerate(questions, start=1):
    print(f"\n[{idx}] ({q.question_type.value}) {q.prompt}")
    if q.options:
        for opt in q.options:
            print(f"  - {opt}")
    print(f"Correct Answer: {q.correct_answer}")
    print(f"Explanation: {q.explanation}")
    if q.evaluation_rubric:
        print("Rubric:")
        for r in q.evaluation_rubric:
            print(f"  * {r}")
```

---

### 2. Generating Targeted Practice (Learning Gaps & Previous Mistakes)

```python
from active_recall import ActiveRecallGenerator, StudentMistake, DifficultyLevel

# Capture learner's prior misconception
prior_mistake = StudentMistake(
    concept="CPython GIL",
    incorrect_answer="Python threads run bytecodes in parallel on 8 cores simultaneously.",
    misconception="Believing multithreading bypasses the GIL for CPU-bound tasks in standard Python.",
    question_prompt="Does threading utilize multiple CPU cores for CPU-heavy tasks?"
)

# Generate practice specifically addressing the gap and previous error
targeted_questions = generator.generate_targeted_practice(
    concept_or_source="Python concurrency, threading, and multiprocessing.",
    difficulty=DifficultyLevel.INTERMEDIATE,
    learning_gaps=["Understanding GIL constraints vs multi-core CPU parallelism"],
    previous_mistakes=[prior_mistake],
    exclude_questions=["Does threading utilize multiple CPU cores for CPU-heavy tasks?"],
    num_questions=2
)
```

---

### 3. Evaluating Learner Answers and Adaptive Progression

```python
# Student answers an open-ended question
user_answer = "The GIL allows only one thread to run Python bytecode at a time, restricting multi-core CPU scaling."

# Evaluate recall
evaluation = generator.evaluate_answer(question=targeted_questions[0], user_answer=user_answer)

print(f"Score: {evaluation.score * 100:.1f}%")
print(f"Correct: {evaluation.is_correct}")
print(f"Feedback: {evaluation.feedback}")
print(f"Next Difficulty: {evaluation.next_recommended_difficulty.value}")
```

---

### 4. Benchmark Sample Dataset

A benchmark sample dataset covering 5 question types and 3 difficulty levels with rubrics is included:

```python
from active_recall import load_sample_dataset

sample_questions = load_sample_dataset()
for q in sample_questions:
    print(f"[{q.difficulty.value.upper()}] ({q.question_type.value}) {q.prompt}")
```

---

### 5. Using with Google Gemini

```python
from active_recall import ActiveRecallGenerator, create_llm_client

gemini_client = create_llm_client(
    provider="gemini",
    api_key="your-gemini-api-key",
    model="gemini-1.5-flash"
)
generator = ActiveRecallGenerator(llm_client=gemini_client)
```

---

### 6. Custom Function / Local Offline Models

You can plug in any custom model or agent pipeline using `CallableLLMClient`:

```python
from active_recall import ActiveRecallGenerator, CallableLLMClient

def my_local_model(prompt: str, **kwargs) -> str:
    # Your custom HuggingFace / Transformers / Ollama inference here
    return '{"score": 1.0, "is_correct": true, "feedback": "Well done!"}'

generator = ActiveRecallGenerator(llm_client=CallableLLMClient(my_local_model))
```

---

## 🧪 Running Tests

The test suite contains 24 comprehensive tests covering serialization, validation edge cases, prompt building, Bloom's difficulty transitions, and mock evaluation:

```bash
python -m unittest discover -s active_recall/tests -v
```
