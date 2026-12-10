"""Exceptions for the active_recall library.
"""

class ActiveRecallError(Exception):
    """Base exception for all errors raised by the active_recall package."""
    pass


class LLMGenerationError(ActiveRecallError):
    """Raised when an LLM fails to generate a response or produces invalid output."""
    pass


class LLMAuthenticationError(ActiveRecallError):
    """Raised when LLM credentials or API keys are missing or invalid."""
    pass


class ValidationError(ActiveRecallError):
    """Raised when generated questions, answers, or evaluation payloads fail validation."""
    pass


class InvalidDifficultyError(ActiveRecallError):
    """Raised when an unsupported difficulty level is provided or configured."""
    pass


class ParsingError(ActiveRecallError):
    """Raised when the LLM output cannot be parsed into the expected structured format."""
    pass
