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
from .config import APIConfig, ConfigurationError, load_api_config, mask_api_key


class MockOpenAIClient:
    """Offline test double mimicking OpenAI's `client.chat.completions.create` API.

    Used strictly when `--mock` is passed so students and graders can verify
    single-turn, multi-turn memory, and exception-handling paths without an API key.
    """

    def __init__(self) -> None:
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    def _create(
        self,
        model: str,
        messages: list[dict[str, str]],
        temperature: float = 0.4,
        max_tokens: int = 700,
    ) -> Any:
        user_messages = [m["content"] for m in messages if m["role"] == "user"]
        latest = user_messages[-1] if user_messages else ""

        if "__TRIGGER_AUTH_ERROR__" in latest:
            req = httpx.Request("POST", "https://api.openai.com/v1/chat/completions")
            resp = httpx.Response(401, request=req)
            raise openai.AuthenticationError(
                "Mock 401: Invalid API key provided.", response=resp, body=None
            )

        if "__TRIGGER_RATE_LIMIT__" in latest:
            req = httpx.Request("POST", "https://api.openai.com/v1/chat/completions")
            resp = httpx.Response(429, request=req)
            raise openai.RateLimitError(
                "Mock 429: Rate limit exceeded.", response=resp, body=None
            )

        reply = self._build_reply(latest=latest, history=user_messages[:-1])
        prompt_tokens = max(20, sum(len(m["content"]) for m in messages) // 4)
        completion_tokens = max(15, len(reply) // 4)

        return SimpleNamespace(
            model=f"{model} (mock)",
            choices=[SimpleNamespace(message=SimpleNamespace(content=reply))],
            usage=SimpleNamespace(
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                total_tokens=prompt_tokens + completion_tokens,
            ),
        )

    @staticmethod
    def _build_reply(latest: str, history: list[str]) -> str:
        lower = latest.lower()
        if history:
            prior_topic = history[-1][:70]
            if "quiz" in lower or "question" in lower or "viva" in lower:
                return (
                    f"[Memory Check — Turn {len(history) + 1}, building on '{prior_topic}...']\n"
                    "Viva Question: Why does fitting `StandardScaler` inside each CV fold prevent "
                    "optimistic accuracy bias? State your reasoning in 2 sentences."
                )
            if "follow-up" in lower or "earlier" in lower or "example" in lower or "code" in lower:
                return (
                    f"[Continuing from your previous turn: '{prior_topic}...']\n"
                    "1. **Core Intuition** — Keeping the same preprocessing pipeline inside "
                    "`cross_val_score` ensures test folds never influence training statistics.\n"
                    "2. **Runnable Python Snippet**\n"
                    "```python\n"
                    "from sklearn.pipeline import make_pipeline\n"
                    "from sklearn.preprocessing import StandardScaler\n"
                    "from sklearn.linear_model import LogisticRegression\n"
                    "pipe = make_pipeline(StandardScaler(), LogisticRegression())\n"
                    "```\n"
                    "3. **Viva Check** — What happens if you fit PCA before splitting?"
                )

        if "bias" in lower or "variance" in lower or "random forest" in lower:
            return (
                "1. **Core Intuition** — Random Forests reduce variance by averaging parallel "
                "deep trees; Gradient Boosting reduces bias by fitting shallow trees sequentially.\n"
                "2. **Formal Concept** — Bagging lowers $\\text{Var}(\\bar{f})$; Boosting updates "
                "$F_m(x) = F_{m-1}(x) + \\eta h_m(x)$.\n"
                "3. **Common Pitfall** — Setting `learning_rate` too high without early stopping.\n"
                "4. **Viva Check** — How does `max_depth` affect bias vs. variance?"
            )

        if "leakage" in lower or "standardscaler" in lower or "train_test_split" in lower:
            return (
                "1. **Core Intuition** — Calling `StandardScaler().fit_transform(X)` before "
                "`train_test_split` causes train-test data leakage.\n"
                "2. **Common Pitfall** — Global scaling leaks test mean and standard deviation.\n"
                "3. **Viva Check** — Why must `Pipeline` wrap both scaling and classification?"
            )

        if "accuracy" in lower or "98%" in lower or "imbalanced" in lower:
            return (
                "Assumption: binary classification could have severe class imbalance.\n"
                "Clarifying Questions:\n"
                "1. What is the minority class prevalence in your dataset?\n"
                "2. Have you checked Precision, Recall, F1, and PR-AUC?"
            )

        return (
            "1. **Core Intuition** — Agents combine an LLM reasoning core with memory and tools.\n"
            "2. **Common Pitfall** — Sending unbounded chat history increases token cost and drift.\n"
            "3. **Viva Check** — What is the role of the `system` message in Chat Completions?"
        )


def build_assistant(mock: bool = False, max_turns: int = 10) -> ChatAssistant:
    """Create a ChatAssistant backed by either MockOpenAIClient or live OpenAI config."""
    if mock:
        cfg = APIConfig(
            api_key="mock-key-0000",
            model="gpt-4o-mini",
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
    print("=" * 70)
    print(f"BDA403-6N Lab 2 Demo Run — {mode_label}")
    print(f"Model: {assistant.config.model} | Key: {mask_api_key(assistant.config.api_key)}")
    print("=" * 70)

    # Part A: Single-turn queries
    print("\n[Part 1] Single-Turn Chat Completions (Stateless)")
    single_queries = [
        "Explain the bias-variance tradeoff in Random Forests vs. Gradient Boosting.",
        "My binary classifier got 98% accuracy on the test set. Is it ready for production?",
    ]
    for idx, query in enumerate(single_queries, start=1):
        resp = assistant.single_turn(query)
        print(f"\n--- Single Query {idx} ---")
        print(f"User: {query}")
        print(f"Assistant ({resp.model}, {resp.total_tokens} tokens):\n{resp.content}")

    assert len(assistant.memory.get_messages()) == 1, "Single-turn mutated memory!"

    # Part B: Multi-turn conversation with memory
    print("\n" + "=" * 70)
    print("[Part 2] Multi-Turn Conversation with Sliding-Window Memory")
    assistant.reset_memory()
    turns = [
        "Why does calling StandardScaler().fit_transform(X) before train_test_split cause data leakage?",
        "Give me a follow-up Python Pipeline code example to fix that earlier leakage bug.",
        "Ask me one viva question based on our earlier discussion.",
    ]
    for turn_prompt in turns:
        resp = assistant.chat(turn_prompt)
        print(f"\n--- Turn {resp.turn_number} ---")
        print(f"User: {turn_prompt}")
        print(f"Assistant ({resp.total_tokens} tokens):\n{resp.content}")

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
    print("DataMentor AI — Interactive Multi-Turn Assistant (Lab 2)")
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
            print("Goodbye! Keep practicing for your viva.")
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
            print(f"\nDataMentor AI (Turn {resp.turn_number} | {resp.total_tokens} tok | {resp.latency_seconds}s) >")
            print(resp.content)
        except AssistantError as exc:
            print(f"[Assistant Error] {exc}", file=sys.stderr)


def parse_args(argv: Optional[list[str]] = None) -> argparse.Namespace:
    """Parse CLI arguments."""
    parser = argparse.ArgumentParser(
        description="BDA403-6N Lab 2 — OpenAI Chat Completions Assistant CLI"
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
    """CLI entrypoint."""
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
