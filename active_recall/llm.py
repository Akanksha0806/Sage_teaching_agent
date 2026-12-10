"""LLM client interfaces and implementations for active recall.
Supports OpenAI-compatible endpoints, Google Gemini, Anthropic, and custom callables.
Implemented with zero external dependencies (using Python standard library urllib).
"""

from __future__ import annotations

import abc
import json
import os
import urllib.request
import urllib.error
from typing import Any, Callable, Dict, Optional
from active_recall.exceptions import LLMGenerationError, LLMAuthenticationError


class BaseLLMClient(abc.ABC):
    """Abstract interface for LLM backends."""

    @abc.abstractmethod
    def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        json_mode: bool = False,
    ) -> str:
        """
        Generate text completion from the language model.

        :param prompt: The input prompt/instructions.
        :param system_prompt: Optional system-level instructions or role framing.
        :param json_mode: Whether to request JSON output from the model.
        :return: String response from the model.
        """
        pass


class OpenAILLMClient(BaseLLMClient):
    """
    OpenAI-compatible LLM client using Python's standard library urllib.
    Supports OpenAI, Groq, DeepSeek, Together, Ollama, OpenRouter, and vLLM.
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: str = "gpt-4o-mini",
        base_url: str = "https://api.openai.com/v1",
        timeout: float = 60.0,
        temperature: float = 0.7,
    ):
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.temperature = temperature

    def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        json_mode: bool = False,
    ) -> str:
        if not self.api_key and "localhost" not in self.base_url and "127.0.0.1" not in self.base_url:
            raise LLMAuthenticationError(
                "OPENAI_API_KEY is not set. Please provide an api_key or set the environment variable."
            )

        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        payload: Dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "temperature": self.temperature,
        }

        if json_mode:
            payload["response_format"] = {"type": "json_object"}

        data_bytes = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            f"{self.base_url}/chat/completions",
            data=data_bytes,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key or 'none'}",
            },
            method="POST",
        )

        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as response:
                res_body = response.read().decode("utf-8")
                res_json = json.loads(res_body)
                return res_json["choices"][0]["message"]["content"]
        except urllib.error.HTTPError as e:
            err_msg = e.read().decode("utf-8", errors="replace")
            if e.code in (401, 403):
                raise LLMAuthenticationError(f"Authentication failed ({e.code}): {err_msg}") from e
            raise LLMGenerationError(f"HTTP Error {e.code}: {err_msg}") from e
        except Exception as e:
            raise LLMGenerationError(f"Failed to communicate with OpenAI endpoint: {e}") from e


class GeminiLLMClient(BaseLLMClient):
    """
    Google Gemini LLM client using standard library urllib.
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: str = "gemini-1.5-flash",
        timeout: float = 60.0,
        temperature: float = 0.7,
    ):
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        self.model = model
        self.timeout = timeout
        self.temperature = temperature

    def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        json_mode: bool = False,
    ) -> str:
        if not self.api_key:
            raise LLMAuthenticationError(
                "GEMINI_API_KEY is not set. Please provide an api_key or set the environment variable."
            )

        endpoint = (
            f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent?key={self.api_key}"
        )

        payload: Dict[str, Any] = {
            "contents": [
                {
                    "parts": [{"text": prompt}]
                }
            ],
            "generationConfig": {
                "temperature": self.temperature,
            }
        }

        if system_prompt:
            payload["systemInstruction"] = {
                "parts": [{"text": system_prompt}]
            }

        if json_mode:
            payload["generationConfig"]["responseMimeType"] = "application/json"

        data_bytes = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            endpoint,
            data=data_bytes,
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as response:
                res_body = response.read().decode("utf-8")
                res_json = json.loads(res_body)
                candidates = res_json.get("candidates", [])
                if not candidates:
                    raise LLMGenerationError("No candidates returned from Gemini.")
                return candidates[0]["content"]["parts"][0]["text"]
        except urllib.error.HTTPError as e:
            err_msg = e.read().decode("utf-8", errors="replace")
            if e.code in (401, 403):
                raise LLMAuthenticationError(f"Authentication failed ({e.code}): {err_msg}") from e
            raise LLMGenerationError(f"Gemini API Error {e.code}: {err_msg}") from e
        except Exception as e:
            raise LLMGenerationError(f"Failed to communicate with Gemini API: {e}") from e


class CallableLLMClient(BaseLLMClient):
    """
    Adapter allowing any Python callable function (e.g. lambda prompt: ... or custom agent)
    to serve as an LLM backend.
    """

    def __init__(self, func: Callable[..., str]):
        self.func = func

    def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        json_mode: bool = False,
    ) -> str:
        try:
            # Check if callable accepts system_prompt and json_mode or single arg
            import inspect
            sig = inspect.signature(self.func)
            params = sig.parameters
            if len(params) == 1:
                return self.func(prompt)
            kwargs = {}
            if "system_prompt" in params:
                kwargs["system_prompt"] = system_prompt
            if "json_mode" in params:
                kwargs["json_mode"] = json_mode
            return self.func(prompt, **kwargs)
        except Exception as e:
            raise LLMGenerationError(f"Callable client execution failed: {e}") from e


def create_llm_client(provider: str = "openai", **kwargs: Any) -> BaseLLMClient:
    """
    Factory function to instantiate an LLM client by provider name.

    :param provider: "openai", "gemini", or "callable".
    :param kwargs: Keyword arguments passed to the specific client constructor.
    """
    provider_clean = provider.strip().lower()
    if provider_clean in ("openai", "groq", "deepseek", "ollama", "together"):
        return OpenAILLMClient(**kwargs)
    elif provider_clean in ("gemini", "google"):
        return GeminiLLMClient(**kwargs)
    elif provider_clean == "callable":
        if "func" not in kwargs:
            raise ValueError("'func' argument is required for callable provider.")
        return CallableLLMClient(kwargs["func"])
    else:
        raise ValueError(f"Unsupported LLM provider: '{provider}'. Supported: ['openai', 'gemini', 'callable']")
