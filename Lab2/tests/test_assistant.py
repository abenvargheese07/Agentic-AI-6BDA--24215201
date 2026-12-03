"""Unit and integration tests for Lab 2 (Gemini config, memory, ChatAssistant, CLI).

Every test mocks the OpenAI client or uses offline test doubles so the suite runs
with no GEMINI_API_KEY and spends zero API quota.
"""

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
from src.config import (
    GEMINI_BASE_URL,
    GEMINI_MODEL,
    APIConfig,
    ConfigurationError,
    create_openai_client,
    load_api_config,
    mask_api_key,
)
from src.memory import ConversationMemory


def _httpx_response(status_code: int) -> httpx.Response:
    """Build a synthetic httpx.Response for constructing OpenAI SDK exceptions."""
    req = httpx.Request("POST", f"{GEMINI_BASE_URL}chat/completions")
    return httpx.Response(status_code=status_code, request=req)


def _fake_completion(
    text: str,
    prompt_tok: int = 25,
    comp_tok: int = 15,
    model: str = GEMINI_MODEL,
    finish_reason: str = "stop",
) -> SimpleNamespace:
    """Create a minimal ChatCompletion-like object returned by a mocked client."""
    return SimpleNamespace(
        model=model,
        choices=[
            SimpleNamespace(
                message=SimpleNamespace(content=text),
                finish_reason=finish_reason,
            )
        ],
        usage=SimpleNamespace(
            prompt_tokens=prompt_tok,
            completion_tokens=comp_tok,
            total_tokens=prompt_tok + comp_tok,
        ),
    )


def _clear_gemini_env(monkeypatch: pytest.MonkeyPatch) -> None:
    """Remove Gemini environment variables so tests start from a clean slate."""
    for var in (
        "GEMINI_API_KEY",
        "GEMINI_BASE_URL",
        "GEMINI_MODEL",
        "GEMINI_TEMPERATURE",
        "GEMINI_MAX_TOKENS",
        "GEMINI_MAX_RETRIES",
        "GEMINI_TIMEOUT_SECONDS",
    ):
        monkeypatch.delenv(var, raising=False)


# ---------------------------------------------------------------------------
# Configuration & Client Factory Tests
# ---------------------------------------------------------------------------


def test_gemini_constants_match_openai_compatibility_docs():
    """Verify base URL and model name match Gemini's OpenAI compatibility docs."""
    assert GEMINI_BASE_URL == "https://generativelanguage.googleapis.com/v1beta/openai/"
    assert GEMINI_MODEL == "gemini-4-hydrogen"


def test_mask_api_key_redacts_secret():
    """Ensure API keys are redacted safely before any diagnostic output."""
    assert mask_api_key("AIzaSyTestKey1234567890abcd") == "AIza...abcd"
    assert mask_api_key("short") == "***"
    assert mask_api_key("") == "<not-set>"


def test_load_api_config_raises_when_missing_or_placeholder_key(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
):
    """Missing or unedited placeholder GEMINI_API_KEY values should raise ConfigurationError."""
    _clear_gemini_env(monkeypatch)
    empty_env = tmp_path / ".env"
    empty_env.write_text("", encoding="utf-8")

    with pytest.raises(ConfigurationError, match="Missing GEMINI_API_KEY"):
        load_api_config(env_path=empty_env)

    placeholder_env = tmp_path / "placeholder.env"
    placeholder_env.write_text("GEMINI_API_KEY=your_key_here\n", encoding="utf-8")
    with pytest.raises(ConfigurationError, match="Missing GEMINI_API_KEY"):
        load_api_config(env_path=placeholder_env)


def test_load_api_config_reads_gemini_key_from_dotenv(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
):
    """Verify python-dotenv loads GEMINI_API_KEY and sets Gemini OpenAI defaults."""
    _clear_gemini_env(monkeypatch)
    dotenv_file = tmp_path / ".env"
    dotenv_file.write_text("GEMINI_API_KEY=AIzaMockKeyForDotenvTest123\n", encoding="utf-8")

    cfg = load_api_config(env_path=dotenv_file)
    assert cfg.api_key == "AIzaMockKeyForDotenvTest123"
    assert cfg.base_url == GEMINI_BASE_URL
    assert cfg.model == GEMINI_MODEL
    assert cfg.provider == "gemini"


def test_load_api_config_rejects_invalid_numeric_settings(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
):
    """Out-of-range temperature or non-positive max_tokens should raise ConfigurationError."""
    _clear_gemini_env(monkeypatch)
    bad_temp_env = tmp_path / "bad_temp.env"
    bad_temp_env.write_text(
        "GEMINI_API_KEY=AIzaMockKey1234567890\nGEMINI_TEMPERATURE=3.5\n",
        encoding="utf-8",
    )
    with pytest.raises(ConfigurationError, match="GEMINI_TEMPERATURE"):
        load_api_config(env_path=bad_temp_env)

    _clear_gemini_env(monkeypatch)
    bad_tok_env = tmp_path / "bad_tok.env"
    bad_tok_env.write_text(
        "GEMINI_API_KEY=AIzaMockKey1234567890\nGEMINI_MAX_TOKENS=0\n",
        encoding="utf-8",
    )
    with pytest.raises(ConfigurationError, match="GEMINI_MAX_TOKENS"):
        load_api_config(env_path=bad_tok_env)


def test_create_openai_client_passes_gemini_base_url(monkeypatch: pytest.MonkeyPatch):
    """Confirm create_openai_client configures OpenAI() with Gemini's OpenAI-compatible URL."""
    mock_openai_cls = MagicMock()
    monkeypatch.setattr("src.config.OpenAI", mock_openai_cls)

    cfg = APIConfig(api_key="AIzaMockClientKey12345")
    client = create_openai_client(cfg)

    mock_openai_cls.assert_called_once_with(
        api_key="AIzaMockClientKey12345",
        base_url=GEMINI_BASE_URL,
        timeout=30.0,
        max_retries=0,
    )
    assert client is mock_openai_cls.return_value


def test_chat_assistant_builds_mocked_openai_client_with_gemini_defaults(
    monkeypatch: pytest.MonkeyPatch,
):
    """Ensure ChatAssistant initializes its OpenAI client via create_openai_client."""
    mock_openai_cls = MagicMock()
    monkeypatch.setattr("src.config.OpenAI", mock_openai_cls)

    assistant = ChatAssistant(config=APIConfig(api_key="AIzaMockKey987654321"))
    assert assistant.config.model == GEMINI_MODEL
    assert assistant.config.base_url == GEMINI_BASE_URL
    mock_openai_cls.assert_called_once()
    assert mock_openai_cls.call_args.kwargs["base_url"] == GEMINI_BASE_URL


# ---------------------------------------------------------------------------
# ConversationMemory Tests
# ---------------------------------------------------------------------------


def test_memory_pins_system_prompt_and_trims_sliding_window():
    """Memory should keep index 0 pinned and retain at most max_turns recent pairs."""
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
    """Exporting and re-importing JSON transcripts should preserve history and token stats."""
    mem = ConversationMemory(system_prompt="FOH Persona v2", max_turns=5)
    mem.add_user_message("SM58 on X32 ringing at 350 Hz")
    mem.add_assistant_message("Trim preamp to -18 dBFS and cut 350 Hz by -4 dB.")
    mem.record_usage(prompt_tokens=20, completion_tokens=10, total_tokens=30)

    out_file = mem.export_json(tmp_path / "transcript.json")
    restored = ConversationMemory.import_json(out_file)

    assert restored.get_messages() == mem.get_messages()
    assert restored.total_tokens == 30
    assert restored.total_turns_completed == 1


def test_memory_clear_and_stats():
    """Clearing memory resets history and counters while preserving the system prompt."""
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


# ---------------------------------------------------------------------------
# ChatAssistant Behavior & Exception-Handling Tests (Mocked Client)
# ---------------------------------------------------------------------------


def test_loads_lab1_v2_persona_by_default():
    """Verify the default system persona loads Lab 1 v2 (or embedded fallback)."""
    prompt = load_default_system_prompt()
    assert "Live Sound Gain-Staging & EQ Troubleshooter" in prompt
    assert "-18 dBFS" in prompt


def test_single_turn_does_not_mutate_memory():
    """Single-turn calls must use GEMINI_MODEL and leave ConversationMemory untouched."""
    client = MagicMock()
    client.chat.completions.create.return_value = _fake_completion(
        "Trim X32 preamp to -18 dBFS and cut 350 Hz."
    )

    assistant = ChatAssistant(
        config=APIConfig(api_key="AIzaMockTest12345678"),
        client=client,
    )
    resp = assistant.single_turn(
        "Lead vocal on Shure SM58 into Behringer X32 ringing at 350 Hz."
    )

    assert resp.content == "Trim X32 preamp to -18 dBFS and cut 350 Hz."
    assert resp.model == GEMINI_MODEL
    assert resp.total_tokens == 40
    assert len(assistant.memory.get_messages()) == 1  # only system prompt
    assert client.chat.completions.create.call_args.kwargs["model"] == GEMINI_MODEL


def test_multi_turn_chat_passes_history_and_enforces_turn_limit():
    """Multi-turn chat should replay prior turns and cap context at max_turns."""
    client = MagicMock()
    client.chat.completions.create.side_effect = [
        _fake_completion("Reply 1", 20, 10),
        _fake_completion("Reply 2", 30, 12),
        _fake_completion("Reply 3", 40, 15),
    ]

    assistant = ChatAssistant(
        config=APIConfig(api_key="AIzaMockTest12345678"),
        system_prompt="FOH sound engineer",
        max_turns=2,
        client=client,
    )

    r1 = assistant.chat("Turn 1 prompt")
    r2 = assistant.chat("Turn 2 prompt")
    r3 = assistant.chat("Turn 3 prompt")

    assert (r1.turn_number, r2.turn_number, r3.turn_number) == (1, 2, 3)

    # On turn 3 with max_turns=2, prospective messages contain system + turns 1 & 2 + turn 3 user.
    third_call_messages = client.chat.completions.create.call_args_list[2].kwargs["messages"]
    assert [m["role"] for m in third_call_messages] == [
        "system",
        "user",
        "assistant",
        "user",
        "assistant",
        "user",
    ]
    # Stored memory trims to system + latest 2 completed turns (5 messages total).
    stored = assistant.memory.get_messages()
    assert len(stored) == 5
    assert stored[1]["content"] == "Turn 2 prompt"
    assert stored[-1]["content"] == "Reply 3"
    assert assistant.memory.total_tokens == 127


def test_failed_chat_does_not_corrupt_memory():
    """Failed API calls must not leave dangling user messages inside memory."""
    client = MagicMock()
    client.chat.completions.create.side_effect = openai.AuthenticationError(
        "Invalid API key", response=_httpx_response(401), body=None
    )

    assistant = ChatAssistant(
        config=APIConfig(api_key="AIzaBadKey"),
        system_prompt="System coach",
        client=client,
    )

    with pytest.raises(AuthenticationFailureError, match="GEMINI_API_KEY"):
        assistant.chat("Hello")

    assert len(assistant.memory.get_messages()) == 1  # no dangling user message


def test_rate_limit_and_503_retry_then_succeed():
    """Transient 429 and 503 errors should back off exponentially and succeed once cleared."""
    client = MagicMock()
    client.chat.completions.create.side_effect = [
        openai.RateLimitError("429", response=_httpx_response(429), body=None),
        openai.InternalServerError("503", response=_httpx_response(503), body=None),
        _fake_completion("Recovered after backoff."),
    ]
    sleeps: list[float] = []

    assistant = ChatAssistant(
        config=APIConfig(api_key="AIzaTestKey", max_retries=2),
        client=client,
        sleep_fn=sleeps.append,
    )
    resp = assistant.single_turn("Shure SM58 on X32 feeding back at 350 Hz.")
    assert resp.content == "Recovered after backoff."
    assert sleeps == [1.0, 2.0]


def test_exception_handling_wraps_all_error_categories_with_friendly_messages():
    """Verify invalid key, rate limit, connection, bad request, and general API errors."""
    client = MagicMock()
    sleeps: list[float] = []
    assistant = ChatAssistant(
        config=APIConfig(api_key="AIzaTestKey", max_retries=1),
        client=client,
        sleep_fn=sleeps.append,
    )

    with pytest.raises(InvalidInputError, match="cannot be empty"):
        assistant.single_turn("   ")

    client.chat.completions.create.side_effect = openai.AuthenticationError(
        "Unauthorized", response=_httpx_response(401), body=None
    )
    with pytest.raises(AuthenticationFailureError, match="GEMINI_API_KEY"):
        assistant.single_turn("Query")

    client.chat.completions.create.side_effect = openai.PermissionDeniedError(
        "Forbidden", response=_httpx_response(403), body=None
    )
    with pytest.raises(AuthenticationFailureError, match="Access denied"):
        assistant.single_turn("Query")

    client.chat.completions.create.side_effect = openai.BadRequestError(
        "API key not valid. Please pass a valid API key.",
        response=_httpx_response(400),
        body=None,
    )
    with pytest.raises(AuthenticationFailureError, match="invalid GEMINI_API_KEY"):
        assistant.single_turn("Query")

    client.chat.completions.create.side_effect = openai.BadRequestError(
        "Unknown model", response=_httpx_response(400), body=None
    )
    with pytest.raises(InvalidRequestError, match="Bad request"):
        assistant.single_turn("Query")

    client.chat.completions.create.side_effect = openai.RateLimitError(
        "429", response=_httpx_response(429), body=None
    )
    with pytest.raises(RateLimitExceededError, match="Rate limit exceeded"):
        assistant.single_turn("Query")

    req = httpx.Request("POST", f"{GEMINI_BASE_URL}chat/completions")
    client.chat.completions.create.side_effect = openai.APITimeoutError(request=req)
    with pytest.raises(ConnectionFailureError, match="Request timed out"):
        assistant.single_turn("Query")

    client.chat.completions.create.side_effect = openai.APIConnectionError(request=req)
    with pytest.raises(ConnectionFailureError, match="Could not connect"):
        assistant.single_turn("Query")

    client.chat.completions.create.side_effect = openai.InternalServerError(
        "Server error", response=_httpx_response(500), body=None
    )
    with pytest.raises(APIResponseError, match="HTTP 500"):
        assistant.single_turn("Query")

    client.chat.completions.create.side_effect = openai.InternalServerError(
        "Service unavailable", response=_httpx_response(503), body=None
    )
    with pytest.raises(APIResponseError, match="HTTP 503"):
        assistant.single_turn("Query")

    client.chat.completions.create.side_effect = openai.APIError(
        "Malformed stream", request=req, body=None
    )
    with pytest.raises(APIResponseError, match="Unexpected Gemini API error"):
        assistant.single_turn("Query")

    client.chat.completions.create.side_effect = None
    client.chat.completions.create.return_value = _fake_completion("", finish_reason="length")
    with pytest.raises(APIResponseError, match="GEMINI_MAX_TOKENS"):
        assistant.single_turn("Query")


# ---------------------------------------------------------------------------
# CLI End-to-End Mock Tests
# ---------------------------------------------------------------------------


def test_cli_demo_mock_mode_runs_cleanly(capsys: pytest.CaptureFixture[str]):
    """Offline `--mock` demo should succeed cleanly without printing any secret."""
    exit_code = cli_main(["--mode", "demo", "--mock"])
    captured = capsys.readouterr()

    assert exit_code == 0
    assert "OFFLINE MOCK MODE (--mock)" in captured.out
    assert GEMINI_MODEL in captured.out
    assert "mock-key-0000" not in captured.out
    assert "Multi-Turn Soundcheck Session with Sliding-Window Memory" in captured.out
    assert "Caught expected InvalidInputError" in captured.out


def test_cli_single_mock_mode_and_missing_prompt(capsys: pytest.CaptureFixture[str]):
    """CLI `--mode single --mock` should output a formatted response and validate `--prompt`."""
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


def test_cli_live_mode_fails_gracefully_without_gemini_key(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    tmp_path: Path,
):
    """Running CLI without `--mock` and without GEMINI_API_KEY reports a friendly config error."""
    _clear_gemini_env(monkeypatch)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr("src.config._discover_dotenv", lambda explicit_path: None)

    code = cli_main(["--mode", "single", "--prompt", "Hello"])
    err = capsys.readouterr().err
    assert code == 1
    assert "Missing GEMINI_API_KEY" in err


def test_cli_demo_handles_api_error_without_traceback(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
):
    """Demo mode should report APIResponseError cleanly on stderr instead of crashing."""
    failing_client = MagicMock()
    failing_client.chat.completions.create.side_effect = openai.InternalServerError(
        "503", response=_httpx_response(503), body=None
    )
    assistant = ChatAssistant(
        config=APIConfig(api_key="AIzaMockKey", max_retries=0),
        client=failing_client,
        sleep_fn=lambda _: None,
    )
    monkeypatch.setattr("src.cli.build_assistant", lambda mock, max_turns: assistant)

    code = cli_main(["--mode", "demo"])
    err = capsys.readouterr().err
    assert code == 1
    assert "[Error]" in err
    assert "HTTP 503" in err
