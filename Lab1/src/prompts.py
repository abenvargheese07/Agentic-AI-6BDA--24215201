"""Runtime persona and system-instruction loader for Lab 1."""

from __future__ import annotations

import json
from pathlib import Path
import re

BASE_DIR = Path(__file__).resolve().parents[1]
CONFIG_DIR = BASE_DIR / "configs"
PERSONA_SPEC_PATH = BASE_DIR / "persona_spec.json"

VERSION_MAP: dict[str, tuple[str, Path]] = {
    "v1": ("v1", CONFIG_DIR / "gpt_config_v1.md"),
    "v2_refined": ("v2", CONFIG_DIR / "gpt_config_v2_refined.md"),
}


def load_persona_spec(spec_path: Path = PERSONA_SPEC_PATH) -> dict:
    """Load persona metadata, recommended parameters, and starters from persona_spec.json."""
    return json.loads(spec_path.read_text(encoding="utf-8"))


def parse_config_markdown(config_path: Path) -> tuple[str, str]:
    """Extract Builder description and Section 3 System Instructions from a config file."""
    text = config_path.read_text(encoding="utf-8")
    desc_match = re.search(r"\*\*Description:\*\*\s*`([^`]+)`", text, re.DOTALL)
    description = desc_match.group(1).strip() if desc_match else ""

    instr_match = re.search(r"##\s*3\..*?```[^\n]*\n(.*?)\n```", text, re.DOTALL)
    if not instr_match:
        instr_match = re.search(
            r"System Instructions.*?```[^\n]*\n(.*?)\n```",
            text,
            re.DOTALL,
        )
    instructions = instr_match.group(1).strip() if instr_match else ""
    return description, instructions


def build_system_prompt(spec: dict, version: str) -> tuple[str, str]:
    """Build the runtime system prompt from persona_spec.json and the selected config file."""
    if version not in VERSION_MAP:
        raise ValueError(f"Unsupported prompt version: {version!r}")

    spec_key, config_path = VERSION_MAP[version]
    ver_meta = spec["versions"][spec_key]
    description, instructions = parse_config_markdown(config_path)
    spec_prompt = ver_meta.get("system_prompt", "").strip()

    parts = [
        f"Assistant: {spec['assistant_name']} — {spec['subtitle']}",
        f"Profile: {version} ({ver_meta['label']})",
    ]
    if description:
        parts.append(f"Description: {description}")
    if instructions:
        parts.append(instructions)
    if spec_prompt and spec_prompt != instructions:
        parts.append(spec_prompt)

    return "\n\n".join(parts), ver_meta["label"]
