import json
from pathlib import Path
from typing import List

from active_recall.exceptions import (
    ActiveRecallError,
    LLMGenerationError,
    LLMAuthenticationError,
    ValidationError,
    InvalidDifficultyError,
    ParsingError,
)
from active_recall.models import (
    DifficultyLevel,
    QuestionType,
    Question,
    StudentMistake,
    RecallAssessmentRequest,
    RecallEvaluation,
    GenerationConfig,
)
from active_recall.difficulty import DifficultyEngine
from active_recall.validator import QuestionValidator
from active_recall.llm import (
    BaseLLMClient,
    OpenAILLMClient,
    GeminiLLMClient,
    CallableLLMClient,
    create_llm_client,
)
from active_recall.generator import ActiveRecallGenerator

__version__ = "0.2.0"


def load_sample_dataset() -> List[Question]:
    """Load the built-in sample question dataset."""
    dataset_path = Path(__file__).parent / "sample_dataset.json"
    with open(dataset_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return [Question.from_dict(item) for item in data]


__all__ = [
    "ActiveRecallGenerator",
    "Question",
    "QuestionType",
    "DifficultyLevel",
    "StudentMistake",
    "RecallAssessmentRequest",
    "RecallEvaluation",
    "GenerationConfig",
    "DifficultyEngine",
    "QuestionValidator",
    "BaseLLMClient",
    "OpenAILLMClient",
    "GeminiLLMClient",
    "CallableLLMClient",
    "create_llm_client",
    "load_sample_dataset",
    "ActiveRecallError",
    "LLMGenerationError",
    "LLMAuthenticationError",
    "ValidationError",
    "InvalidDifficultyError",
    "ParsingError",
]
