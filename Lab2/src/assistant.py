"""OpenAI Chat Completions assistant with conversational memory and exception handling."""

from __future__ import annotations

import json
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Optional

import openai
from openai import OpenAI

from .config import APIConfig, load_api_config
from .memory import ConversationMemory

_FALLBACK_SYSTEM_PROMPT = (
    "You are Live Sound Gain-Staging & EQ Troubleshooter, a senior FOH and monitor sound "
    "engineer with 15+ years of experience on digital mixing consoles (Behringer X32, Midas M32, "
    "Soundcraft). Stay calm, concise, and practical under show-time pressure.\n\n"
    "STRICT MISSING-INFORMATION GATE (CHECK FIRST):\n"
    "Before giving ANY gain, HPF, or EQ numbers, check whether the user stated BOTH:\n"
    "(a) the microphone or instrument/source type, AND\n"
    "(b) the console or PA/monitor context.\n"
    "If EITHER is missing, STOP immediately and ask ONLY for those missing details in strictly "
    "under 40 words. Do NOT output Quick Fix, Parameter Adjustments, Signal Check, or generic EQ numbers.\n\n"
    "RESPONSE FORMAT (Only after context is complete; strictly under 200 words total):\n"
    "1. **Quick Fix** — Immediate action to stabilize feedback, clipping, or harshness.\n"
    "2. **Parameter Adjustments** — Exact values for Gain, HPF, Frequency, Q, and dB.\n"
    "3. **Signal Check** — Fast post-edit verification (-18 dBFS meter check and acoustic/wedge test).\n\n"
    "CONSTRAINTS & GUARDRAILS:\n"
    "- Enforce -18 dBFS nominal preamp headroom strictly before EQ/dynamics.\n"
    "- Zero-Latency Rule: Refuse studio-only DAW plugins (e.g., Waves linear-phase chains).\n"
    "- No unverified console submenu paths; use standard channel-strip parameter names only.\n"
    "- Strict Live-Audio Scope: Refuse coding, Python scripts, or studio DAW tasks in under 40 words."
)


def load_default_system_prompt(persona_path: Optional[Path] = None) -> str:
    """Load the refined v2 Live Sound Troubleshooter prompt from Lab1/persona_spec.json if present."""
    candidates = []
    if persona_path is not None:
        candidates.append(persona_path)
    candidates.extend(
        [
            Path(__file__).resolve().parents[2] / "Lab1" / "persona_spec.json",
            Path.cwd().parent / "Lab1" / "persona_spec.json",
        ]
    )

    for candidate in candidates:
        if candidate.is_file():
            try:
                data = json.loads(candidate.read_text(encoding="utf-8"))
                prompt = data["versions"]["v2"]["system_prompt"]
                if isinstance(prompt, str) and prompt.strip():
                    return prompt.strip()
            except (OSError, KeyError, json.JSONDecodeError):
                continue
    return _FALLBACK_SYSTEM_PROMPT


class AssistantError(Exception):
    """Base exception for all ChatAssistant errors."""


class InvalidInputError(AssistantError):
    """Raised when the user passes an empty or invalid prompt."""


class AuthenticationFailureError(AssistantError):
    """Raised on HTTP 401 authentication failure."""


class RateLimitExceededError(AssistantError):
    """Raised on HTTP 429 rate limits after retries are exhausted."""


class InvalidRequestError(AssistantError):
    """Raised on HTTP 400/422 malformed requests or invalid model parameters."""


class ConnectionFailureError(AssistantError):
    """Raised on network connection failures or request timeouts."""


class APIResponseError(AssistantError):
    """Raised on unexpected non-200 HTTP status codes from the API."""


@dataclass(frozen=True)
class AssistantResponse:
    """Structured response metadata returned from single-turn or multi-turn calls."""

    content: str
    model: str
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    latency_seconds: float
    turn_number: int = 1


class ChatAssistant:
    """Conversational AI assistant powered by the OpenAI Chat Completions API."""

    def __init__(
        self,
        config: Optional[APIConfig] = None,
        system_prompt: Optional[str] = None,
        max_turns: int = 10,
        client: Optional[Any] = None,
        sleep_fn: Callable[[float], None] = time.sleep,
    ) -> None:
        """Initialize the assistant with credentials, persona memory, and an OpenAI client.

        Args:
            config: Validated APIConfig. Loaded from Colab/env if omitted (when no client given).
            system_prompt: System persona prompt. Defaults to Lab 1 Live Sound Troubleshooter v2.
            max_turns: Sliding window size for multi-turn memory.
            client: Optional pre-built OpenAI-compatible client (useful for unit tests/mocking).
            sleep_fn: Injectable sleep callback for retry backoff testing.
        """
        if config is None:
            if client is not None:
                config = APIConfig(api_key="injected-client", model="gpt-4o-mini")
            else:
                config = load_api_config()

        self.config = config
        self._sleep = sleep_fn
        self.system_prompt = (
            system_prompt.strip()
            if system_prompt and system_prompt.strip()
            else load_default_system_prompt()
        )
        self.memory = ConversationMemory(
            system_prompt=self.system_prompt,
            max_turns=max_turns,
        )

        if client is not None:
            self.client = client
        else:
            client_kwargs: dict[str, Any] = {
                "api_key": self.config.api_key,
                "timeout": self.config.timeout_seconds,
                # Disable internal SDK retries so our explicit backoff handler is deterministic.
                "max_retries": 0,
            }
            if self.config.base_url:
                client_kwargs["base_url"] = self.config.base_url
            self.client = OpenAI(**client_kwargs)

    @staticmethod
    def _validate_prompt(prompt: str) -> str:
        """Ensure user prompts are non-empty strings."""
        if not isinstance(prompt, str) or not prompt.strip():
            raise InvalidInputError("Prompt cannot be empty. Please enter a question.")
        return prompt.strip()

    def single_turn(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> AssistantResponse:
        """Execute a stateless single-turn completion without mutating conversation memory."""
        cleaned = self._validate_prompt(prompt)
        active_system = (
            system_prompt.strip()
            if system_prompt and system_prompt.strip()
            else self.system_prompt
        )
        messages = [
            {"role": "system", "content": active_system},
            {"role": "user", "content": cleaned},
        ]
        return self._call_with_handling(
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            turn_number=1,
        )

    def chat(
        self,
        user_message: str,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> AssistantResponse:
        """Execute a stateful multi-turn completion using ConversationMemory.

        Memory is updated only after the API call succeeds so failed requests never
        corrupt conversation history with unanswered user turns.
        """
        cleaned = self._validate_prompt(user_message)
        prospective_messages = self.memory.get_messages() + [
            {"role": "user", "content": cleaned}
        ]
        # Respect max_turns window before sending if memory was modified externally.
        max_history = self.memory.max_turns * 2
        if len(prospective_messages) - 1 > max_history:
            prospective_messages = [prospective_messages[0]] + prospective_messages[
                -max_history:
            ]

        next_turn = self.memory.total_turns_completed + 1
        response = self._call_with_handling(
            messages=prospective_messages,
            temperature=temperature,
            max_tokens=max_tokens,
            turn_number=next_turn,
        )

        self.memory.add_user_message(cleaned)
        self.memory.add_assistant_message(response.content)
        self.memory.record_usage(
            prompt_tokens=response.prompt_tokens,
            completion_tokens=response.completion_tokens,
            total_tokens=response.total_tokens,
        )
        return response

    def reset_memory(self) -> None:
        """Clear multi-turn conversation history while keeping the system persona."""
        self.memory.clear()

    def _call_with_handling(
        self,
        messages: list[dict[str, str]],
        temperature: Optional[float],
        max_tokens: Optional[int],
        turn_number: int,
    ) -> AssistantResponse:
        """Invoke chat.completions.create with exponential backoff and SDK error mapping."""
        effective_temp = (
            self.config.temperature if temperature is None else float(temperature)
        )
        effective_max_tokens = (
            self.config.max_tokens if max_tokens is None else int(max_tokens)
        )

        attempts = max(1, self.config.max_retries + 1)
        for attempt in range(attempts):
            started = time.perf_counter()
            try:
                completion = self.client.chat.completions.create(
                    model=self.config.model,
                    messages=messages,
                    temperature=effective_temp,
                    max_tokens=effective_max_tokens,
                )
                latency = time.perf_counter() - started
                return self._parse_completion(completion, latency, turn_number)

            except openai.AuthenticationError as exc:
                raise AuthenticationFailureError(
                    "Authentication failed (401): verify your OPENAI_API_KEY and provider settings."
                ) from exc

            except openai.BadRequestError as exc:
                raise InvalidRequestError(
                    f"Bad request (400): check model name '{self.config.model}' or parameters. Details: {exc}"
                ) from exc

            except openai.RateLimitError as exc:
                if attempt < attempts - 1:
                    self._sleep(float(2**attempt))
                    continue
                raise RateLimitExceededError(
                    "Rate limit exceeded (429) after retries. Wait briefly or check API quota."
                ) from exc

            except openai.APITimeoutError as exc:
                if attempt < attempts - 1:
                    self._sleep(float(2**attempt))
                    continue
                raise ConnectionFailureError(
                    f"Request timed out after {self.config.timeout_seconds}s: {exc}"
                ) from exc

            except openai.APIConnectionError as exc:
                if attempt < attempts - 1:
                    self._sleep(float(2**attempt))
                    continue
                raise ConnectionFailureError(
                    f"Could not connect to API endpoint: {exc}"
                ) from exc

            except openai.APIStatusError as exc:
                raise APIResponseError(
                    f"API returned HTTP {exc.status_code}: {exc}"
                ) from exc

        raise APIResponseError("Unexpected retry termination while calling Chat Completions.")

    def _parse_completion(
        self,
        completion: Any,
        latency_seconds: float,
        turn_number: int,
    ) -> AssistantResponse:
        """Extract assistant text and token usage safely from a ChatCompletion object."""
        choices = getattr(completion, "choices", None) or []
        if not choices:
            raise APIResponseError("API returned an empty choices list.")

        message = getattr(choices[0], "message", None)
        content = getattr(message, "content", None)
        if not content:
            finish_reason = getattr(choices[0], "finish_reason", None)
            if finish_reason == "length":
                raise APIResponseError(
                    "API returned empty content because token limit was reached during "
                    "reasoning/generation (finish_reason='length'). Increase OPENAI_MAX_TOKENS."
                )
            raise APIResponseError("API returned an empty response message.")

        usage = getattr(completion, "usage", None)
        prompt_tokens = int(getattr(usage, "prompt_tokens", 0) or 0)
        completion_tokens = int(getattr(usage, "completion_tokens", 0) or 0)
        total_tokens = int(
            getattr(usage, "total_tokens", prompt_tokens + completion_tokens) or 0
        )

        return AssistantResponse(
            content=content.strip(),
            model=str(getattr(completion, "model", self.config.model)),
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=total_tokens,
            latency_seconds=round(latency_seconds, 4),
            turn_number=turn_number,
        )
