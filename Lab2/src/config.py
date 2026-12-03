"""Secure Gemini API credential and OpenAI-compatible client configuration for Lab 2."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv
from openai import OpenAI

# Official Gemini OpenAI-compatible endpoint and default model from:
# https://ai.google.dev/gemini-api/docs/openai
GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"
GEMINI_MODEL = "gemini-4-hydrogen"

# Placeholder values rejected during configuration validation to catch unedited templates.
_PLACEHOLDER_KEYS = {
    "your_key_here",
    "your_api_key_here",
    "your_gemini_api_key_here",
}


class ConfigurationError(ValueError):
    """Raised when required Gemini API credentials or configuration settings are invalid."""


@dataclass(frozen=True)
class APIConfig:
    """Validated runtime settings for Gemini's OpenAI-compatible Chat Completions client."""

    api_key: str
    base_url: str = GEMINI_BASE_URL
    model: str = GEMINI_MODEL
    temperature: float = 0.2
    max_tokens: int = 1200
    provider: str = "gemini"
    max_retries: int = 2
    timeout_seconds: float = 30.0


def mask_api_key(api_key: str) -> str:
    """Return a redacted representation of an API key safe for diagnostics."""
    cleaned = (api_key or "").strip()
    if not cleaned:
        return "<not-set>"
    if len(cleaned) <= 8:
        return "***"
    prefix = cleaned[:4] if "-" not in cleaned[:6] else cleaned.split("-")[0] + "-"
    return f"{prefix}...{cleaned[-4:]}"


def _read_colab_secret(name: str) -> Optional[str]:
    """Read a secret from Google Colab `userdata` when running inside Colab."""
    try:
        from google.colab import userdata  # type: ignore[import-not-found]

        value = userdata.get(name)
        return value.strip() if isinstance(value, str) and value.strip() else None
    except Exception:
        # Outside Google Colab (or when a secret is missing), fall back cleanly to env vars.
        return None


def _get_setting(name: str, default: Optional[str] = None) -> Optional[str]:
    """Resolve a configuration value from Colab Secrets first, then environment variables."""
    colab_val = _read_colab_secret(name)
    if colab_val is not None:
        return colab_val
    env_val = os.getenv(name)
    if env_val is not None and env_val.strip():
        return env_val.strip()
    return default


def _discover_dotenv(explicit_path: Optional[Path]) -> Optional[Path]:
    """Locate `.env` at an explicit path, the working directory, or the Lab 2 root."""
    if explicit_path is not None:
        return explicit_path

    candidates = [
        Path.cwd() / ".env",
        Path(__file__).resolve().parents[1] / ".env",
    ]
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    return None


def load_api_config(env_path: Optional[Path] = None) -> APIConfig:
    """Load and validate Gemini OpenAI-compatible settings from Colab Secrets, env, or `.env`.

    Args:
        env_path: Optional explicit path to a `.env` file (primarily used in tests).

    Returns:
        A validated `APIConfig` configured for Gemini's OpenAI-compatible endpoint.

    Raises:
        ConfigurationError: If `GEMINI_API_KEY` is missing/placeholder or numeric settings are invalid.
    """
    dotenv_file = _discover_dotenv(env_path)
    if dotenv_file is not None:
        # Never override variables already exported in the active shell or test environment.
        load_dotenv(dotenv_path=dotenv_file, override=False)

    api_key = _get_setting("GEMINI_API_KEY")
    if not api_key or api_key in _PLACEHOLDER_KEYS:
        raise ConfigurationError(
            "Missing GEMINI_API_KEY. Set it in your `.env` file (copy `.env.example` to `.env`), "
            "export GEMINI_API_KEY in your shell environment, or add it to Google Colab Secrets. "
            "Never commit `.env` to Git."
        )

    base_url = _get_setting("GEMINI_BASE_URL", GEMINI_BASE_URL) or GEMINI_BASE_URL
    model = _get_setting("GEMINI_MODEL", GEMINI_MODEL) or GEMINI_MODEL

    try:
        temperature = float(_get_setting("GEMINI_TEMPERATURE", "0.2") or "0.2")
        max_tokens = int(_get_setting("GEMINI_MAX_TOKENS", "1200") or "1200")
        max_retries = int(_get_setting("GEMINI_MAX_RETRIES", "2") or "2")
        timeout_seconds = float(_get_setting("GEMINI_TIMEOUT_SECONDS", "30.0") or "30.0")
    except ValueError as exc:
        raise ConfigurationError(f"Invalid numeric setting in environment config: {exc}") from exc

    if not 0.0 <= temperature <= 2.0:
        raise ConfigurationError("GEMINI_TEMPERATURE must be between 0.0 and 2.0.")
    if max_tokens <= 0:
        raise ConfigurationError("GEMINI_MAX_TOKENS must be a positive integer.")
    if max_retries < 0:
        raise ConfigurationError("GEMINI_MAX_RETRIES must be a non-negative integer.")
    if timeout_seconds <= 0:
        raise ConfigurationError("GEMINI_TIMEOUT_SECONDS must be greater than 0.")

    return APIConfig(
        api_key=api_key,
        base_url=base_url,
        model=model,
        temperature=temperature,
        max_tokens=max_tokens,
        provider="gemini",
        max_retries=max_retries,
        timeout_seconds=timeout_seconds,
    )


def create_openai_client(config: Optional[APIConfig] = None) -> OpenAI:
    """Create an `OpenAI` SDK client pointed at Gemini's OpenAI-compatible endpoint.

    Args:
        config: Optional pre-loaded `APIConfig`. Calls `load_api_config()` when omitted.

    Returns:
        An initialized `openai.OpenAI` client using `GEMINI_BASE_URL`.
    """
    cfg = config if config is not None else load_api_config()
    return OpenAI(
        api_key=cfg.api_key,
        base_url=cfg.base_url or GEMINI_BASE_URL,
        timeout=cfg.timeout_seconds,
        # Disable internal SDK retries so ChatAssistant's exponential backoff stays deterministic.
        max_retries=0,
    )
