"""Unit and integration tests for Lab 2 (config, memory, ChatAssistant, CLI)."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

try:
    import httpx2 as httpx
except ImportError:  # pragma: no cover
    import httpx  # type: ignore[no-redef]
import openai
import pytest

from src.assistant import (
    APIResponseError,
    AuthenticationFailureError,
    ChatAssistant,
    ConnectionFailureError,
    InvalidInputError,
    InvalidRequestError,
    RateLimitExceededError,
    load_default_system_prompt,
)
from src.cli import main as cli_main
from src.config import APIConfig, ConfigurationError, load_api_config, mask_api_key
from src.memory import ConversationMemory


def _httpx_response(status_code: int) -> httpx.Response:
    req = httpx.Request("POST", "https://api.openai.com/v1/chat/completions")
    return httpx.Response(status_code=status_code, request=req)


def _fake_completion(text: str, prompt_tok: int = 25, comp_tok: int = 15) -> SimpleNamespace:
    return SimpleNamespace(
        model="gpt-4o-mini",
        choices=[SimpleNamespace(message=SimpleNamespace(content=text))],
        usage=SimpleNamespace(
            prompt_tokens=prompt_tok,
            completion_tokens=comp_tok,
            total_tokens=prompt_tok + comp_tok,
        ),
    )


# ---------------------------------------------------------------------------
# Configuration Tests
# ---------------------------------------------------------------------------


def test_mask_api_key_redacts_secret():
    assert mask_api_key("sk-proj-1234567890abcd") == "sk-...abcd"
    assert mask_api_key("short") == "***"
    assert mask_api_key("") == "<not-set>"


def _clear_provider_env(monkeypatch) -> None:
    for var in (
        "OPENAI_API_KEY",
        "NVIDIA_API_KEY",
        "OPENAI_PROVIDER",
        "OPENAI_BASE_URL",
        "OPENAI_MODEL",
        "OPENAI_TEMPERATURE",
        "OPENAI_MAX_TOKENS",
    ):
        monkeypatch.delenv(var, raising=False)


def test_load_api_config_raises_when_missing_key(monkeypatch, tmp_path: Path):
    _clear_provider_env(monkeypatch)
    empty_env = tmp_path / ".env"
    empty_env.write_text("", encoding="utf-8")

    with pytest.raises(ConfigurationError, match="Missing OPENAI_API_KEY"):
        load_api_config(env_path=empty_env)


def test_load_api_config_supports_groq_and_ollama_presets(monkeypatch, tmp_path: Path):
    _clear_provider_env(monkeypatch)

    groq_env = tmp_path / "groq.env"
    groq_env.write_text(
        "OPENAI_PROVIDER=groq\nOPENAI_API_KEY=gsk_test_123456789\n",
        encoding="utf-8",
    )
    groq_cfg = load_api_config(env_path=groq_env)
    assert groq_cfg.provider == "groq"
    assert groq_cfg.base_url == "https://api.groq.com/openai/v1"
    assert groq_cfg.model == "llama-3.3-70b-versatile"

    _clear_provider_env(monkeypatch)
    ollama_env = tmp_path / "ollama.env"
    ollama_env.write_text("OPENAI_PROVIDER=ollama\n", encoding="utf-8")
    ollama_cfg = load_api_config(env_path=ollama_env)
    assert ollama_cfg.provider == "ollama"
    assert ollama_cfg.api_key == "ollama"
    assert ollama_cfg.base_url == "http://localhost:11434/v1"


def test_load_api_config_supports_nvidia_preset_and_nvapi_autodetect(monkeypatch, tmp_path: Path):
    _clear_provider_env(monkeypatch)
    nv_env = tmp_path / "nvidia.env"
    nv_env.write_text(
        "OPENAI_PROVIDER=nvidia\nNVIDIA_API_KEY=nvapi-test-1234567890\n",
        encoding="utf-8",
    )
    nv_cfg = load_api_config(env_path=nv_env)
    assert nv_cfg.provider == "nvidia"
    assert nv_cfg.base_url == "https://integrate.api.nvidia.com/v1"
    assert nv_cfg.model == "nvidia/nemotron-3.5-bolt-e4b"
    assert nv_cfg.max_tokens == 1200

    _clear_provider_env(monkeypatch)
    auto_env = tmp_path / "auto_nv.env"
    auto_env.write_text(
        "OPENAI_API_KEY=nvapi-auto-abcdef1234\n",
        encoding="utf-8",
    )
    auto_cfg = load_api_config(env_path=auto_env)
    assert auto_cfg.provider == "nvidia"
    assert auto_cfg.base_url == "https://integrate.api.nvidia.com/v1"
    assert auto_cfg.api_key == "nvapi-auto-abcdef1234"


def test_load_api_config_rejects_invalid_temperature(monkeypatch, tmp_path: Path):
    _clear_provider_env(monkeypatch)
    bad_env = tmp_path / ".env"
    bad_env.write_text(
        "OPENAI_API_KEY=sk-test-1234567890\nOPENAI_TEMPERATURE=3.5\n",
        encoding="utf-8",
    )
    with pytest.raises(ConfigurationError, match="OPENAI_TEMPERATURE"):
        load_api_config(env_path=bad_env)


# ---------------------------------------------------------------------------
# ConversationMemory Tests
# ---------------------------------------------------------------------------


def test_memory_pins_system_prompt_and_trims_sliding_window():
    mem = ConversationMemory(
        system_prompt="You are Live Sound Gain-Staging & EQ Troubleshooter.", max_turns=2
    )
    for i in range(1, 5):
        mem.add_user_message(f"channel check {i}")
        mem.add_assistant_message(f"eq adjustment {i}")

    messages = mem.get_messages()
    assert len(messages) == 5  # 1 system + 2*2 turns
    assert messages[0] == {
        "role": "system",
        "content": "You are Live Sound Gain-Staging & EQ Troubleshooter.",
    }
    assert messages[1]["content"] == "channel check 3"
    assert messages[-1]["content"] == "eq adjustment 4"
    assert mem.total_turns_completed == 4


def test_memory_export_and_import_roundtrip(tmp_path: Path):
    mem = ConversationMemory(system_prompt="FOH Persona v2", max_turns=5)
    mem.add_user_message("SM58 on X32 ringing at 350 Hz")
    mem.add_assistant_message("Trim preamp to -18 dBFS and cut 350 Hz by -4 dB.")
    mem.record_usage(prompt_tokens=20, completion_tokens=10, total_tokens=30)

    out_file = mem.export_json(tmp_path / "transcript.json")
    restored = ConversationMemory.import_json(out_file)

    assert restored.get_messages() == mem.get_messages()
    assert restored.total_tokens == 30
    assert restored.total_turns_completed == 1


# ---------------------------------------------------------------------------
# ChatAssistant Tests
# ---------------------------------------------------------------------------


def test_loads_lab1_v2_persona_by_default():
    prompt = load_default_system_prompt()
    assert "Live Sound Gain-Staging & EQ Troubleshooter" in prompt
    assert "-18 dBFS" in prompt


def test_single_turn_does_not_mutate_memory():
    client = MagicMock()
    client.chat.completions.create.return_value = _fake_completion(
        "Trim X32 preamp to -18 dBFS and cut 350 Hz."
    )

    assistant = ChatAssistant(
        config=APIConfig(api_key="sk-test-12345678", model="gpt-4o-mini"),
        client=client,
    )
    resp = assistant.single_turn(
        "Lead vocal on Shure SM58 into Behringer X32 ringing at 350 Hz."
    )

    assert resp.content == "Trim X32 preamp to -18 dBFS and cut 350 Hz."
    assert resp.total_tokens == 40
    assert len(assistant.memory.get_messages()) == 1  # only system prompt


def test_multi_turn_chat_passes_history_and_tracks_usage():
    client = MagicMock()
    client.chat.completions.create.side_effect = [
        _fake_completion("Pull M32 preamp down to -18 dBFS first.", 30, 12),
        _fake_completion("Set kick HPF to 32 Hz and cut 300 Hz by -5 dB.", 55, 18),
    ]

    assistant = ChatAssistant(
        config=APIConfig(api_key="sk-test-12345678", model="gpt-4o-mini"),
        system_prompt="FOH sound engineer",
        client=client,
    )

    r1 = assistant.chat("Beta 52A kick on Midas M32 is clipping red.")
    r2 = assistant.chat("What HPF and mid-cut EQ should I apply next?")

    assert r1.turn_number == 1
    assert r2.turn_number == 2
    second_call_messages = client.chat.completions.create.call_args_list[1].kwargs["messages"]
    assert [m["role"] for m in second_call_messages] == [
        "system",
        "user",
        "assistant",
        "user",
    ]
    assert assistant.memory.total_tokens == 115


def test_failed_chat_does_not_corrupt_memory():
    client = MagicMock()
    client.chat.completions.create.side_effect = openai.AuthenticationError(
        "Invalid API key", response=_httpx_response(401), body=None
    )

    assistant = ChatAssistant(
        config=APIConfig(api_key="sk-bad", model="gpt-4o-mini"),
        system_prompt="System coach",
        client=client,
    )

    with pytest.raises(AuthenticationFailureError):
        assistant.chat("Hello")

    assert len(assistant.memory.get_messages()) == 1  # no dangling user message


def test_rate_limit_retries_then_succeeds():
    client = MagicMock()
    client.chat.completions.create.side_effect = [
        openai.RateLimitError("429", response=_httpx_response(429), body=None),
        _fake_completion("Recovered after backoff."),
    ]
    sleeps: list[float] = []

    assistant = ChatAssistant(
        config=APIConfig(api_key="sk-test", model="gpt-4o-mini", max_retries=2),
        client=client,
        sleep_fn=sleeps.append,
    )
    resp = assistant.single_turn("Explain gradient descent")
    assert resp.content == "Recovered after backoff."
    assert sleeps == [1.0]


def test_rate_limit_exhaustion_and_other_sdk_exceptions():
    client = MagicMock()
    sleeps: list[float] = []
    assistant = ChatAssistant(
        config=APIConfig(api_key="sk-test", model="gpt-4o-mini", max_retries=1),
        client=client,
        sleep_fn=sleeps.append,
    )

    with pytest.raises(InvalidInputError):
        assistant.single_turn("   ")

    client.chat.completions.create.side_effect = openai.RateLimitError(
        "429", response=_httpx_response(429), body=None
    )
    with pytest.raises(RateLimitExceededError):
        assistant.single_turn("Query")

    client.chat.completions.create.side_effect = openai.BadRequestError(
        "Bad model", response=_httpx_response(400), body=None
    )
    with pytest.raises(InvalidRequestError):
        assistant.single_turn("Query")

    req = httpx.Request("POST", "https://api.openai.com/v1/chat/completions")
    client.chat.completions.create.side_effect = openai.APITimeoutError(request=req)
    with pytest.raises(ConnectionFailureError, match="timed out"):
        assistant.single_turn("Query")

    client.chat.completions.create.side_effect = openai.APIConnectionError(request=req)
    with pytest.raises(ConnectionFailureError, match="Could not connect"):
        assistant.single_turn("Query")

    client.chat.completions.create.side_effect = openai.InternalServerError(
        "Server error", response=_httpx_response(500), body=None
    )
    with pytest.raises(APIResponseError, match="HTTP 500"):
        assistant.single_turn("Query")


# ---------------------------------------------------------------------------
# CLI End-to-End Mock Tests
# ---------------------------------------------------------------------------


def test_cli_demo_mock_mode_runs_cleanly(capsys):
    exit_code = cli_main(["--mode", "demo", "--mock"])
    captured = capsys.readouterr()

    assert exit_code == 0
    assert "OFFLINE MOCK MODE (--mock)" in captured.out
    assert "Multi-Turn Soundcheck Session with Sliding-Window Memory" in captured.out
    assert "Caught expected InvalidInputError" in captured.out


def test_cli_single_mock_mode_and_missing_prompt(capsys):
    ok_code = cli_main(
        [
            "--mode",
            "single",
            "--mock",
            "--prompt",
            "Lead vocal on Shure SM58 into Behringer X32 peaking at -6 dBFS.",
        ]
    )
    ok_out = capsys.readouterr().out
    assert ok_code == 0
    assert "-18 dBFS" in ok_out

    err_code = cli_main(["--mode", "single", "--mock"])
    err_out = capsys.readouterr().err
    assert err_code == 2
    assert "--prompt is required" in err_out


def test_memory_clear_and_stats():
    mem = ConversationMemory(system_prompt="Persona", max_turns=4)
    mem.add_user_message("How do I stop wedge feedback?")
    mem.add_assistant_message("Set -18 dBFS preamp gain and notch the ringing band.")
    mem.record_usage(prompt_tokens=18, completion_tokens=12, total_tokens=30)

    stats = mem.get_stats()
    assert stats["active_messages"] == 3
    assert stats["total_turns_completed"] == 1
    assert stats["estimated_context_tokens"] >= 1

    mem.clear()
    assert mem.get_messages() == [{"role": "system", "content": "Persona"}]
    assert mem.total_tokens == 0
    assert mem.total_turns_completed == 0
