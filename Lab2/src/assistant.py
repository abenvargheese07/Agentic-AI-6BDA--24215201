"""Gemini Chat Completions assistant (via OpenAI SDK) with memory and error handling."""

from __future__ import annotations

import json
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Optional

import openai

from .config import (
    GEMINI_BASE_URL,
    GEMINI_MODEL,
    APIConfig,
    create_openai_client,
    load_api_config,
)
from .memory import ConversationMemory

# Embedded copy of the Lab 1 v2 system prompt so Lab 2 works standalone even if Lab 1 is absent.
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
    """Load the refined v2 Live Sound Troubleshooter prompt from `Lab1/persona_spec.json` if present."""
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
    """Raised when Gemini rejects the API key or lacks authorization (401/403)."""


class RateLimitExceededError(AssistantError):
    """Raised on HTTP 429 rate limits after retries are exhausted."""


class InvalidRequestError(AssistantError):
    """Raised on HTTP 400/422 malformed requests or invalid model parameters."""


class ConnectionFailureError(AssistantError):
    """Raised on network connection failures or request timeouts."""


class APIResponseError(AssistantError):
    """Raised on unexpected API errors or empty completion payloads."""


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
    """Conversational AI assistant powered by Gemini's OpenAI-compatible Chat Completions API."""

    def __init__(
        self,
        config: Optional[APIConfig] = None,
        system_prompt: Optional[str] = None,
        max_turns: int = 10,
        client: Optional[Any] = None,
        sleep_fn: Callable[[float], None] = time.sleep,
    ) -> None:
        """Initialize the assistant with credentials, sliding-window memory, and an OpenAI client.

        Args:
            config: Validated `APIConfig`. Loaded from `.env`/environment if omitted when no client is passed.
            system_prompt: System persona prompt. Defaults to Lab 1 Live Sound Troubleshooter v2.
            max_turns: Maximum recent (user, assistant) turn pairs kept in memory.
            client: Optional pre-built OpenAI-compatible client (used for tests or `--mock`).
            sleep_fn: Injectable sleep callback for deterministic retry backoff testing.
        """
        if config is None:
            if client is not None:
                # Avoid loading `.env` when a test double or mock client is injected directly.
                config = APIConfig(
                    api_key="injected-client",
                    base_url=GEMINI_BASE_URL,
                    model=GEMINI_MODEL,
                )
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

        # Reuse injected mock client if provided; otherwise construct the Gemini OpenAI client.
        self.client = client if client is not None else create_openai_client(self.config)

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
        """Execute a stateful multi-turn completion using `ConversationMemory`.

        Memory is committed only after the API call succeeds so failed requests never
        leave unanswered user turns in conversation history.
        """
        cleaned = self._validate_prompt(user_message)
        history = self.memory.get_messages()[1:]
        # Respect the max_turns window of prior completed turns before appending the new prompt.
        max_history = self.memory.max_turns * 2
        if len(history) > max_history:
            history = history[-max_history:]
        while history and history[0]["role"] != "user":
            history = history[1:]
        prospective_messages = [self.memory.get_messages()[0], *history, {"role": "user", "content": cleaned}]

        next_turn = self.memory.total_turns_completed + 1
        response = self._call_with_handling(
            messages=prospective_messages,
            temperature=temperature,
            max_tokens=max_tokens,
            turn_number=next_turn,
        )

        # Commit turn and token accounting only after receiving a valid completion.
        self.memory.add_user_message(cleaned)
        self.memory.add_assistant_message(response.content)
        self.memory.record_usage(
            prompt_tokens=response.prompt_tokens,
            completion_tokens=response.completion_tokens,
            total_tokens=response.total_tokens,
        )
        return response

    def reset_memory(self) -> None:
        """Clear multi-turn conversation history while keeping the pinned system persona."""
        self.memory.clear()

    def _call_with_handling(
        self,
        messages: list[dict[str, str]],
        temperature: Optional[float],
        max_tokens: Optional[int],
        turn_number: int,
    ) -> AssistantResponse:
        """Invoke `chat.completions.create` with retry backoff and friendly error mapping."""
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
                    "Authentication failed (401): invalid GEMINI_API_KEY. "
                    "Please check your `.env` file or environment variable."
                ) from exc

            except openai.PermissionDeniedError as exc:
                raise AuthenticationFailureError(
                    "Access denied (403): your GEMINI_API_KEY does not have permission "
                    "for this Gemini model or endpoint."
                ) from exc

            except openai.BadRequestError as exc:
                # Gemini's compatibility endpoint can report invalid API keys with HTTP 400.
                detail_lower = str(exc).lower()
                if "api key" in detail_lower or "api_key" in detail_lower:
                    raise AuthenticationFailureError(
                        "Authentication failed: invalid GEMINI_API_KEY. "
                        "Please check your `.env` file or environment variable."
                    ) from exc
                raise InvalidRequestError(
                    f"Bad request (400): please verify model name '{self.config.model}' "
                    f"or request parameters. Details: {exc}"
                ) from exc

            except openai.RateLimitError as exc:
                if attempt < attempts - 1:
                    # Exponential backoff (1s, 2s, 4s...) before retrying transient rate limits.
                    self._sleep(float(2**attempt))
                    continue
                raise RateLimitExceededError(
                    "Rate limit exceeded (429) after retries. Please wait briefly and try again, "
                    "or check your Gemini API quota."
                ) from exc

            except openai.APITimeoutError as exc:
                if attempt < attempts - 1:
                    self._sleep(float(2**attempt))
                    continue
                raise ConnectionFailureError(
                    f"Request timed out after {self.config.timeout_seconds}s while contacting "
                    "the Gemini API. Please check your network and try again."
                ) from exc

            except openai.APIConnectionError as exc:
                if attempt < attempts - 1:
                    self._sleep(float(2**attempt))
                    continue
                raise ConnectionFailureError(
                    "Could not connect to the Gemini API endpoint. "
                    "Please check your internet connection and try again."
                ) from exc

            except openai.APIStatusError as exc:
                if exc.status_code >= 500 and attempt < attempts - 1:
                    # Retry transient 5xx server/capacity errors (e.g., Gemini 503 overload).
                    self._sleep(float(2**attempt))
                    continue
                if exc.status_code == 503:
                    raise APIResponseError(
                        "Gemini API is temporarily overloaded or unavailable (HTTP 503) after retries. "
                        "Please wait briefly and try again, or set GEMINI_MODEL in .env to another "
                        "supported model (for example, gemini-3.8-flash or gemini-3.5-flash-lite)."
                    ) from exc
                raise APIResponseError(
                    f"Gemini API returned an unexpected error (HTTP {exc.status_code}). "
                    f"Please try again later. Details: {exc}"
                ) from exc

            except openai.APIError as exc:
                raise APIResponseError(
                    f"Unexpected Gemini API error: {exc}"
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
            raise APIResponseError("Gemini API returned an empty choices list.")

        message = getattr(choices[0], "message", None)
        content = getattr(message, "content", None)
        if not content:
            finish_reason = getattr(choices[0], "finish_reason", None)
            if finish_reason == "length":
                raise APIResponseError(
                    "Gemini API returned empty content because the token limit was reached during "
                    "reasoning/generation (finish_reason='length'). Increase GEMINI_MAX_TOKENS."
                )
            raise APIResponseError("Gemini API returned an empty response message.")

        usage = getattr(completion, "usage", None)
        prompt_tokens = int(getattr(usage, "prompt_tokens", 0) or 0)
        completion_tokens = int(getattr(usage, "completion_tokens", 0) or 0)
        total_tokens = int(
            getattr(usage, "total_tokens", prompt_tokens + completion_tokens) or 0
        )

        return AssistantResponse(
            content=content.strip(),
            model=str(getattr(completion, "model", None) or self.config.model),
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=total_tokens,
            latency_seconds=round(latency_seconds, 4),
            turn_number=turn_number,
        )
