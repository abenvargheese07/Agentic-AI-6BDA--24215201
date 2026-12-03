"""Google GenAI chat client wrapper with transient 503 retry and model fallback."""

from __future__ import annotations

import time

from google import genai
from google.genai import types

DEFAULT_MODEL = "gemini-3.5-flash-lite"
FALLBACK_MODEL = "gemini-3.8-flash"


def build_gemini_history(messages: list[dict[str, str]]) -> list[types.Content]:
    """Convert stored Streamlit chat turns into Gemini Content objects."""
    return [
        types.Content(
            role="user" if msg["role"] == "user" else "model",
            parts=[types.Part.from_text(text=msg["content"])],
        )
        for msg in messages
    ]


def is_transient_unavailable(exc: Exception) -> bool:
    """Return True for temporary server-side 503/high-demand Gemini errors."""
    code = getattr(exc, "code", None)
    status = str(getattr(exc, "status", "")).upper()
    msg = str(exc).upper()
    return code == 503 or "503" in msg or "UNAVAILABLE" in status or "UNAVAILABLE" in msg


def generate_reply(
    api_key: str,
    model_name: str,
    system_prompt: str,
    history_messages: list[dict[str, str]],
    user_prompt: str,
    temperature: float = 0.2,
) -> tuple[str, str]:
    """Send a multi-turn prompt to Gemini, retrying and falling back on 503 capacity spikes."""
    client = genai.Client(api_key=api_key)
    history = build_gemini_history(history_messages)
    config = types.GenerateContentConfig(
        system_instruction=system_prompt,
        temperature=temperature,
    )

    candidates = [model_name]
    backup = FALLBACK_MODEL if model_name == DEFAULT_MODEL else DEFAULT_MODEL
    if backup not in candidates:
        candidates.append(backup)

    last_exc: Exception | None = None
    for candidate in candidates:
        for attempt in range(2):
            try:
                chat = client.chats.create(model=candidate, config=config, history=history)
                response = chat.send_message(user_prompt)
                text = (response.text or "").strip() or "(Empty response from Gemini.)"
                return text, candidate
            except Exception as exc:
                last_exc = exc
                if not is_transient_unavailable(exc):
                    raise
                if attempt == 0:
                    time.sleep(1.5)

    assert last_exc is not None
    raise last_exc
