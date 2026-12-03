"""Conversational memory management with pinned system prompt and sliding window."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


class ConversationMemory:
    """Maintains multi-turn chat history with a pinned system prompt and bounded turns."""

    def __init__(self, system_prompt: str, max_turns: int = 10) -> None:
        """Initialize memory with a system prompt and maximum retained user/assistant pairs.

        Args:
            system_prompt: Persona and instruction prompt pinned at index 0.
            max_turns: Number of recent (user, assistant) turn pairs to retain.
        """
        if max_turns < 1:
            raise ValueError("max_turns must be at least 1.")
        if not system_prompt or not system_prompt.strip():
            raise ValueError("system_prompt must be a non-empty string.")

        self.system_prompt = system_prompt.strip()
        self.max_turns = max_turns
        self.messages: list[dict[str, str]] = [
            {"role": "system", "content": self.system_prompt}
        ]
        self.prompt_tokens = 0
        self.completion_tokens = 0
        self.total_tokens = 0
        self.total_turns_completed = 0

    def add_user_message(self, content: str) -> None:
        """Append a user message while keeping prior completed turn pairs intact."""
        self.messages.append({"role": "user", "content": content})
        # Allow the active unanswered user prompt alongside `max_turns` completed pairs;
        # drop oldest complete pairs if extra unclosed user messages pile up.
        max_with_pending = self.max_turns * 2 + 1
        history = self.messages[1:]
        while len(history) > max_with_pending:
            drop_count = 2 if len(history) >= 2 and history[0]["role"] == "user" and history[1]["role"] == "assistant" else 1
            history = history[drop_count:]
        self.messages = [self.messages[0]] + history

    def add_assistant_message(self, content: str) -> None:
        """Append an assistant reply, increment turn counter, and trim if needed."""
        self.messages.append({"role": "assistant", "content": content})
        self.total_turns_completed += 1
        self.trim()

    def get_messages(self) -> list[dict[str, str]]:
        """Return a shallow copy of stored messages safe for API submission."""
        return [dict(msg) for msg in self.messages]

    def trim(self) -> None:
        """Retain the pinned system prompt plus at most `max_turns` recent turn pairs."""
        # Each completed turn consists of 2 messages (user + assistant) after index 0.
        max_history_messages = self.max_turns * 2
        history = self.messages[1:]
        if len(history) > max_history_messages:
            history = history[-max_history_messages:]
        # Never start trimmed history with an orphaned assistant message.
        while history and history[0]["role"] != "user":
            history = history[1:]
        # Keep index 0 (system persona) pinned and retain the latest complete exchanges.
        self.messages = [self.messages[0]] + history

    def clear(self) -> None:
        """Reset conversation history while preserving the pinned system prompt."""
        self.messages = [{"role": "system", "content": self.system_prompt}]
        self.prompt_tokens = 0
        self.completion_tokens = 0
        self.total_tokens = 0
        self.total_turns_completed = 0

    def record_usage(
        self,
        prompt_tokens: int = 0,
        completion_tokens: int = 0,
        total_tokens: int = 0,
    ) -> None:
        """Accumulate API token usage across turns."""
        self.prompt_tokens += max(0, int(prompt_tokens))
        self.completion_tokens += max(0, int(completion_tokens))
        self.total_tokens += max(0, int(total_tokens))

    def estimate_tokens(self) -> int:
        """Estimate token count locally (~4 chars per token) for pre-flight budgeting."""
        total_chars = sum(len(msg["content"]) for msg in self.messages)
        return max(1, total_chars // 4)

    def get_stats(self) -> dict[str, Any]:
        """Return summary statistics about memory window and token usage."""
        history_count = len(self.messages) - 1
        return {
            "active_messages": len(self.messages),
            "active_history_messages": history_count,
            "max_turns": self.max_turns,
            "total_turns_completed": self.total_turns_completed,
            "estimated_context_tokens": self.estimate_tokens(),
            "prompt_tokens": self.prompt_tokens,
            "completion_tokens": self.completion_tokens,
            "total_tokens": self.total_tokens,
        }

    def export_json(self, path: Path | str) -> Path:
        """Persist conversation messages and token statistics to a JSON file."""
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "max_turns": self.max_turns,
            "stats": self.get_stats(),
            "messages": self.messages,
        }
        target.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        return target

    @classmethod
    def import_json(cls, path: Path | str) -> ConversationMemory:
        """Restore a ConversationMemory instance from an exported JSON transcript."""
        source = Path(path)
        payload = json.loads(source.read_text(encoding="utf-8"))
        messages = payload.get("messages", [])
        if not messages or messages[0].get("role") != "system":
            raise ValueError("Invalid transcript JSON: first message must be a system prompt.")

        memory = cls(
            system_prompt=messages[0]["content"],
            max_turns=int(payload.get("max_turns", 10)),
        )
        memory.messages = [
            {"role": str(m["role"]), "content": str(m["content"])} for m in messages
        ]
        stats = payload.get("stats", {})
        memory.prompt_tokens = int(stats.get("prompt_tokens", 0))
        memory.completion_tokens = int(stats.get("completion_tokens", 0))
        memory.total_tokens = int(stats.get("total_tokens", 0))
        memory.total_turns_completed = int(
            stats.get("total_turns_completed", max(0, (len(memory.messages) - 1) // 2))
        )
        memory.trim()
        return memory
