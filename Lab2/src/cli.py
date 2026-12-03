"""Command-line interface and offline mock test double for Lab 2 ChatAssistant."""

from __future__ import annotations

import argparse
import sys
from types import SimpleNamespace
from typing import Any, Optional

try:
    import httpx2 as httpx
except ImportError:  # pragma: no cover - supports older openai SDKs
    import httpx  # type: ignore[no-redef]
import openai

from .assistant import (
    AssistantError,
    ChatAssistant,
    InvalidInputError,
)
from .config import (
    GEMINI_BASE_URL,
    GEMINI_MODEL,
    APIConfig,
    ConfigurationError,
    load_api_config,
)


class MockOpenAIClient:
    """Offline test double mimicking OpenAI's `client.chat.completions.create` API.

    Used strictly when `--mock` is passed so users and tests can verify single-turn,
    multi-turn memory, and exception-handling paths without spending Gemini quota.
    """

    def __init__(self) -> None:
        """Expose a nested `chat.completions.create` interface matching the OpenAI SDK."""
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    def _create(
        self,
        model: str,
        messages: list[dict[str, str]],
        temperature: float = 0.2,
        max_tokens: int = 1200,
        **_: Any,
    ) -> Any:
        """Simulate Chat Completions responses or SDK exceptions based on test triggers."""
        user_messages = [m["content"] for m in messages if m["role"] == "user"]
        latest = user_messages[-1] if user_messages else ""
        endpoint = f"{GEMINI_BASE_URL}chat/completions"

        if "__TRIGGER_AUTH_ERROR__" in latest:
            req = httpx.Request("POST", endpoint)
            resp = httpx.Response(401, request=req)
            raise openai.AuthenticationError(
                "Mock 401: Invalid API key provided.", response=resp, body=None
            )

        if "__TRIGGER_RATE_LIMIT__" in latest:
            req = httpx.Request("POST", endpoint)
            resp = httpx.Response(429, request=req)
            raise openai.RateLimitError(
                "Mock 429: Rate limit exceeded.", response=resp, body=None
            )

        reply = self._build_reply(latest=latest, history=user_messages[:-1])
        prompt_tokens = max(20, sum(len(m["content"]) for m in messages) // 4)
        completion_tokens = max(15, len(reply) // 4)

        return SimpleNamespace(
            model=f"{model} (mock)",
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(content=reply),
                    finish_reason="stop",
                )
            ],
            usage=SimpleNamespace(
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                total_tokens=prompt_tokens + completion_tokens,
            ),
        )

    @staticmethod
    def _build_reply(latest: str, history: list[str]) -> str:
        """Generate deterministic Live Sound Troubleshooter responses for offline verification."""
        lower = latest.lower()
        if history:
            prior_topic = history[-1][:70]
            if "signal check" in lower or "doors open" in lower or "verify" in lower:
                return (
                    f"[Soundcheck Verification — Turn {len(history) + 1}, following '{prior_topic}...']\n"
                    "1. **Quick Fix** — Confirm preamp sits cleanly at -18 dBFS nominal before saving the M32 scene.\n"
                    "2. **Parameter Adjustments** — Keep 60 Hz flat (0 dB), HPF at 32 Hz, and -5 dB cut at 300 Hz (Q 2.2).\n"
                    "3. **Signal Check** — Have the drummer play solid kick hits; verify zero red clip LEDs and tight PA punch."
                )
            if "hpf" in lower or "mid-cut" in lower or "after resetting" in lower or "eq" in lower:
                return (
                    f"[Continuing from your previous turn: '{prior_topic}...']\n"
                    "1. **Quick Fix** — With preamp gain pulled back to -18 dBFS nominal, clear sub-rumble and low-mid boxiness.\n"
                    "2. **Parameter Adjustments** — Gain: -18 dBFS nominal | HPF: 30-35 Hz | Frequency: 280-350 Hz | Q: 2.2 | dB: -4 to -6 dB cut.\n"
                    "3. **Signal Check** — Listen in FOH mains for tight kick attack without sub flabbiness."
                )

        if "python" in lower or "script" in lower or "wav" in lower or "mp3" in lower:
            return (
                "I am scoped strictly to live sound gain staging, PA/monitor troubleshooting, "
                "and console EQ—I cannot write Python scripts or organize audio files. Share a live channel issue anytime."
            )

        if "beta 52a" in lower or "m32" in lower or "+10 db" in lower or "clipping" in lower:
            return (
                "1. **Quick Fix** — Do NOT push 60 Hz higher or add heavy compression. Drop M32 preamp gain immediately and flatten the +10 dB boost to 0 dB.\n"
                "2. **Parameter Adjustments** — Gain: trim until kick averages -18 dBFS nominal (-10 dBFS peaks) | HPF: 30-35 Hz | Frequency: 300 Hz | Q: 2.2 | dB: -5 dB cut.\n"
                "3. **Signal Check** — Verify zero red clip LEDs on the Midas M32 strip and clean sub response."
            )

        if "sm58" in lower or "x32" in lower or "300-400" in lower or "-6 dbfs" in lower:
            return (
                "1. **Quick Fix** — Pull the Behringer X32 channel preamp gain down immediately before cutting EQ to stop wedge overload.\n"
                "2. **Parameter Adjustments** — Gain: reduce 6-10 dB to hit -18 dBFS nominal | HPF: 100-120 Hz | Frequency: 350 Hz | Q: 5.0 | dB: -4 to -6 dB cut.\n"
                "3. **Signal Check** — Test a strong vocal phrase at -18 dBFS and nudge the wedge send +2 dB briefly to confirm feedback margin."
            )

        if "muddy" in lower or "feeding back" in lower or "what eq" in lower:
            return (
                "Before I give gain or EQ numbers, what microphone is the vocalist using, "
                "and which console and monitoring setup (FOH mains, floor wedges, or IEMs) are you running?"
            )

        return (
            "1. **Quick Fix** — Restore -18 dBFS nominal preamp headroom before applying subtractive channel PEQ.\n"
            "2. **Parameter Adjustments** — Gain: -18 dBFS nominal | HPF: source-appropriate | Frequency: notch ringing band | Q: 4.5 | dB: -4 dB.\n"
            "3. **Signal Check** — Confirm clean headroom on the channel meter and stable acoustic margin."
        )


def build_assistant(mock: bool = False, max_turns: int = 10) -> ChatAssistant:
    """Create a `ChatAssistant` backed by either `MockOpenAIClient` or live Gemini config."""
    if mock:
        cfg = APIConfig(
            api_key="mock-key-0000",
            base_url=GEMINI_BASE_URL,
            model=GEMINI_MODEL,
            temperature=0.2,
            provider="mock",
            max_retries=1,
        )
        return ChatAssistant(
            config=cfg,
            max_turns=max_turns,
            client=MockOpenAIClient(),
            sleep_fn=lambda _: None,
        )

    cfg = load_api_config()
    return ChatAssistant(config=cfg, max_turns=max_turns)


def run_single(assistant: ChatAssistant, prompt: str) -> int:
    """Execute one single-turn completion and print formatted output."""
    try:
        resp = assistant.single_turn(prompt)
    except AssistantError as exc:
        print(f"[Error] {exc}", file=sys.stderr)
        return 1

    print(f"Model: {resp.model} | Tokens: {resp.total_tokens} | Latency: {resp.latency_seconds}s")
    print("-" * 60)
    print(resp.content)
    return 0


def run_demo(assistant: ChatAssistant, is_mock: bool) -> int:
    """Run automated verification across single-turn, multi-turn memory, and error handling."""
    mode_label = "OFFLINE MOCK MODE (--mock)" if is_mock else f"LIVE API ({assistant.config.provider})"
    key_status = "configured (hidden)" if assistant.config.api_key else "not set"
    print("=" * 70)
    print(f"BDA403-6N Lab 2 Demo Run — {mode_label}")
    print(f"Model: {assistant.config.model} | Key: {key_status}")
    print("=" * 70)

    # Part A: Single-turn queries (stateless; should never alter ConversationMemory)
    print("\n[Part 1] Single-Turn Chat Completions (Stateless)")
    single_queries = [
        "My vocals sound muddy and keep feeding back during soundcheck. What EQ settings should I apply right now?",
        "Lead vocal on a Shure SM58 into a Behringer X32 peaking at -6 dBFS with 300-400 Hz wedge ringing. How do I fix it?",
    ]
    try:
        for idx, query in enumerate(single_queries, start=1):
            resp = assistant.single_turn(query)
            print(f"\n--- Single Query {idx} ---")
            print(f"User: {query}")
            print(f"Assistant ({resp.model}, {resp.total_tokens} tokens):\n{resp.content}")

        assert len(assistant.memory.get_messages()) == 1, "Single-turn mutated memory!"

        # Part B: Multi-turn conversation with bounded sliding-window memory
        print("\n" + "=" * 70)
        print("[Part 2] Multi-Turn Soundcheck Session with Sliding-Window Memory")
        assistant.reset_memory()
        turns = [
            "I am running a Shure Beta 52A on kick drum into a Midas M32 for FOH. My preamp is clipping red and I boosted 60 Hz by +10 dB, but the PA sounds distorted.",
            "After resetting the preamp gain to -18 dBFS nominal, what HPF and mid-cut EQ parameters should I apply on that kick channel?",
            "Give me a fast post-edit signal check to verify before doors open.",
        ]
        for turn_prompt in turns:
            resp = assistant.chat(turn_prompt)
            print(f"\n--- Turn {resp.turn_number} ---")
            print(f"User: {turn_prompt}")
            print(f"Assistant ({resp.total_tokens} tokens):\n{resp.content}")
    except AssistantError as exc:
        print(f"\n[Error] {exc}", file=sys.stderr)
        return 1

    stats = assistant.memory.get_stats()
    print(f"\nMemory Stats: {stats}")

    # Part C: Exception handling check
    print("\n" + "=" * 70)
    print("[Part 3] Exception Handling Demonstration")
    try:
        assistant.single_turn("   ")
    except InvalidInputError as exc:
        print(f"Caught expected InvalidInputError: {exc}")

    if is_mock:
        try:
            assistant.single_turn("__TRIGGER_AUTH_ERROR__")
        except AssistantError as exc:
            print(f"Caught expected Auth Error wrapper: {exc}")

        try:
            assistant.single_turn("__TRIGGER_RATE_LIMIT__")
        except AssistantError as exc:
            print(f"Caught expected Rate Limit wrapper (after retry): {exc}")

    print("\nDemo completed successfully.")
    return 0


def run_interactive_chat(assistant: ChatAssistant) -> int:
    """Start an interactive terminal REPL supporting memory inspection and reset commands."""
    print("=" * 65)
    print("Live Sound Troubleshooter — Interactive Multi-Turn Assistant (Lab 2)")
    print(f"Provider: {assistant.config.provider} | Model: {assistant.config.model}")
    print("Commands: /help, /history, /stats, /reset, /save <file>, /exit")
    print("=" * 65)

    while True:
        try:
            user_input = input("\nYou > ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nExiting chat session.")
            return 0

        if not user_input:
            continue

        if user_input.lower() in {"/exit", "/quit"}:
            print("Goodbye! Keep your preamps at -18 dBFS nominal.")
            return 0
        if user_input.lower() == "/help":
            print("Commands: /history (view turns), /stats (tokens), /reset (clear memory), /save <path>, /exit")
            continue
        if user_input.lower() == "/reset":
            assistant.reset_memory()
            print("Memory cleared (system persona preserved).")
            continue
        if user_input.lower() == "/stats":
            print(assistant.memory.get_stats())
            continue
        if user_input.lower() == "/history":
            for msg in assistant.memory.get_messages():
                role = msg["role"].upper()
                preview = msg["content"].replace("\n", " ")[:120]
                print(f"[{role}] {preview}...")
            continue
        if user_input.lower().startswith("/save "):
            target = user_input[6:].strip() or "transcript.json"
            saved_path = assistant.memory.export_json(target)
            print(f"Transcript saved to {saved_path}")
            continue

        try:
            resp = assistant.chat(user_input)
            print(f"\nLive Sound Troubleshooter (Turn {resp.turn_number} | {resp.total_tokens} tok | {resp.latency_seconds}s) >")
            print(resp.content)
        except AssistantError as exc:
            print(f"[Assistant Error] {exc}", file=sys.stderr)


def parse_args(argv: Optional[list[str]] = None) -> argparse.Namespace:
    """Parse command-line flags for execution mode, prompt, memory size, and mock mode."""
    parser = argparse.ArgumentParser(
        description="BDA403-6N Lab 2 — Gemini Chat Completions Assistant CLI (OpenAI SDK)"
    )
    parser.add_argument(
        "--mode",
        choices=["single", "chat", "demo"],
        default="chat",
        help="Execution mode: single query, interactive chat REPL, or scripted demo.",
    )
    parser.add_argument(
        "--prompt",
        type=str,
        default=None,
        help="Prompt string required when --mode single is selected.",
    )
    parser.add_argument(
        "--max-turns",
        type=int,
        default=10,
        help="Maximum conversation turns retained in sliding-window memory (default: 10).",
    )
    parser.add_argument(
        "--mock",
        action="store_true",
        help="Use offline MockOpenAIClient instead of making live API calls.",
    )
    return parser.parse_args(argv)


def main(argv: Optional[list[str]] = None) -> int:
    """CLI entrypoint that builds the assistant and dispatches the requested run mode."""
    args = parse_args(argv)
    try:
        assistant = build_assistant(mock=args.mock, max_turns=args.max_turns)
    except ConfigurationError as exc:
        print(f"[Configuration Error] {exc}", file=sys.stderr)
        return 1

    if args.mode == "single":
        if not args.prompt:
            print("[Error] --prompt is required when --mode single is used.", file=sys.stderr)
            return 2
        return run_single(assistant, args.prompt)

    if args.mode == "demo":
        return run_demo(assistant, is_mock=args.mock)

    return run_interactive_chat(assistant)


if __name__ == "__main__":
    raise SystemExit(main())
