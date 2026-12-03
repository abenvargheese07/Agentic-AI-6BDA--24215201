"""Markdown conversation exporter for Lab 1."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from .prompts import BASE_DIR, VERSION_MAP

EXPORT_DIR = BASE_DIR / "chat_exports"


def export_chat(
    messages: list[dict[str, str]],
    version: str,
    model_name: str,
    assistant_name: str,
    export_dir: Path = EXPORT_DIR,
) -> Path:
    """Save the conversation as a timestamped markdown file labeled with the prompt version."""
    export_dir.mkdir(parents=True, exist_ok=True)
    now = datetime.now()
    stem = f"chat_{version}_{now.strftime('%Y%m%d_%H%M%S')}"
    export_path = export_dir / f"{stem}.md"
    suffix = 1
    while export_path.exists():
        export_path = export_dir / f"{stem}_{suffix}.md"
        suffix += 1

    lines = [
        f"# {assistant_name} — Chat Export",
        "",
        f"- **Version:** `{version}`",
        f"- **Config File:** `{VERSION_MAP[version][1].name}`",
        f"- **Model:** `{model_name}`",
        f"- **Exported At:** {now.strftime('%Y-%m-%d %H:%M:%S')}",
        "",
        "---",
        "",
    ]
    for idx, msg in enumerate(messages, start=1):
        speaker = "User" if msg["role"] == "user" else "Assistant"
        lines.extend([f"### {idx}. {speaker}", "", msg["content"], ""])

    export_path.write_text("\n".join(lines), encoding="utf-8")
    return export_path
