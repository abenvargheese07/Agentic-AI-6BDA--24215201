"""Secure API credential and provider configuration loader for Lab 2."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv


class ConfigurationError(ValueError):
    """Raised when required API credentials or configuration settings are invalid."""


PROVIDER_PRESETS: dict[str, dict[str, Optional[str]]] = {
    "nvidia": {
        "base_url": "https://integrate.api.nvidia.com/v1",
        "default_model": "nvidia/nemotron-3.5-bolt-e4b",
    },
    "openai": {
        "base_url": None,  # Uses official https://api.openai.com/v1 default
        "default_model": "gpt-4o-mini",
    },
    "groq": {
        "base_url": "https://api.groq.com/openai/v1",
        "default_model": "llama-3.3-70b-versatile",
    },
    "gemini": {
        "base_url": "https://generativelanguage.googleapis.com/v1beta/openai/",
        "default_model": "gemini-2.0-flash",
    },
    "ollama": {
        "base_url": "http://localhost:11434/v1",
        "default_model": "llama3.2",
    },
}


@dataclass(frozen=True)
class APIConfig:
    """Validated runtime settings for the OpenAI-compatible Chat Completions client."""

    api_key: str
    base_url: Optional[str] = None
    model: str = "gpt-4o-mini"
    temperature: float = 0.2
    max_tokens: int = 700
    provider: str = "openai"
    max_retries: int = 2
    timeout_seconds: float = 30.0


def mask_api_key(api_key: str) -> str:
    """Return a redacted representation of an API key safe for console logs."""
    cleaned = (api_key or "").strip()
    if not cleaned:
        return "<not-set>"
    if len(cleaned) <= 8:
        return "***"
    prefix = cleaned[:4] if "-" not in cleaned[:6] else cleaned.split("-")[0] + "-"
    return f"{prefix}...{cleaned[-4:]}"


def _read_colab_secret(name: str) -> Optional[str]:
    """Read a secret from Google Colab userdata when running inside Colab."""
    try:
        from google.colab import userdata  # type: ignore[import-not-found]

        value = userdata.get(name)
        return value.strip() if isinstance(value, str) and value.strip() else None
    except Exception:
        return None


def _get_setting(name: str, default: Optional[str] = None) -> Optional[str]:
    """Resolve a configuration value from Colab Secrets first, then environment vars."""
    colab_val = _read_colab_secret(name)
    if colab_val is not None:
        return colab_val
    env_val = os.getenv(name)
    if env_val is not None and env_val.strip():
        return env_val.strip()
    return default


def _discover_dotenv(explicit_path: Optional[Path]) -> Optional[Path]:
    """Locate .env in an explicit path, Lab2/, or the parent repository root."""
    if explicit_path is not None:
        return explicit_path

    candidates = [
        Path.cwd() / ".env",
        Path(__file__).resolve().parents[1] / ".env",
        Path(__file__).resolve().parents[2] / ".env",
    ]
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    return None


def load_api_config(env_path: Optional[Path] = None) -> APIConfig:
    """Load and validate OpenAI-compatible API settings from Colab Secrets or .env.

    Args:
        env_path: Optional explicit path to a .env file.

    Returns:
        Populated APIConfig instance.

    Raises:
        ConfigurationError: If provider, numeric parameters, or API key are invalid/missing.
    """
    dotenv_file = _discover_dotenv(env_path)
    if dotenv_file is not None:
        load_dotenv(dotenv_path=dotenv_file, override=False)

    explicit_provider = _get_setting("OPENAI_PROVIDER")
    raw_openai_key = _get_setting("OPENAI_API_KEY")
    raw_nvidia_key = _get_setting("NVIDIA_API_KEY")

    if explicit_provider:
        provider = explicit_provider.lower()
    elif raw_nvidia_key or (raw_openai_key and raw_openai_key.startswith("nvapi-")):
        provider = "nvidia"
    else:
        provider = "openai"

    if provider not in PROVIDER_PRESETS:
        supported = ", ".join(sorted(PROVIDER_PRESETS))
        raise ConfigurationError(
            f"Unsupported OPENAI_PROVIDER '{provider}'. Supported providers: {supported}."
        )

    preset = PROVIDER_PRESETS[provider]
    base_url = _get_setting("OPENAI_BASE_URL", preset["base_url"])
    model = _get_setting("OPENAI_MODEL", preset["default_model"]) or "gpt-4o-mini"

    api_key = (raw_nvidia_key or raw_openai_key) if provider == "nvidia" else raw_openai_key
    if provider == "ollama" and not api_key:
        # Local Ollama servers accept any non-empty bearer token.
        api_key = "ollama"
    elif not api_key or api_key in {"your_api_key_here", "your_nvidia_api_key_here"}:
        raise ConfigurationError(
            "Missing OPENAI_API_KEY (or NVIDIA_API_KEY). Set it via Google Colab Secrets, "
            "your shell environment, or a local `.env` file (copy `.env.example` to `.env`). "
            "Never commit `.env` to Git."
        )

    default_max_tokens = "1200" if provider == "nvidia" else "700"
    try:
        temperature = float(_get_setting("OPENAI_TEMPERATURE", "0.2") or "0.2")
        max_tokens = int(
            _get_setting("OPENAI_MAX_TOKENS", default_max_tokens) or default_max_tokens
        )
        max_retries = int(_get_setting("OPENAI_MAX_RETRIES", "2") or "2")
        timeout_seconds = float(_get_setting("OPENAI_TIMEOUT_SECONDS", "30.0") or "30.0")
    except ValueError as exc:
        raise ConfigurationError(f"Invalid numeric setting in environment config: {exc}") from exc

    if not 0.0 <= temperature <= 2.0:
        raise ConfigurationError("OPENAI_TEMPERATURE must be between 0.0 and 2.0.")
    if max_tokens <= 0:
        raise ConfigurationError("OPENAI_MAX_TOKENS must be a positive integer.")

    return APIConfig(
        api_key=api_key,
        base_url=base_url,
        model=model,
        temperature=temperature,
        max_tokens=max_tokens,
        provider=provider,
        max_retries=max_retries,
        timeout_seconds=timeout_seconds,
    )
