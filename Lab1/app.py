"""Streamlit chatbot for Lab 1 using runtime prompts and the Gemini API."""

from datetime import datetime
import json
import os
from pathlib import Path
import re
import time

from dotenv import load_dotenv
from google import genai
from google.genai import types
import streamlit as st

BASE_DIR = Path(__file__).resolve().parent
PERSONA_SPEC_PATH = BASE_DIR / "persona_spec.json"
EXPORT_DIR = BASE_DIR / "chat_exports"
DEFAULT_MODEL = "gemini-3.5-flash-lite"
FALLBACK_MODEL = "gemini-3.8-flash"

VERSION_MAP = {
    "v1": ("v1", BASE_DIR / "gpt_config_v1.md"),
    "v2_refined": ("v2", BASE_DIR / "gpt_config_v2_refined.md"),
}


def load_persona_spec() -> dict:
    """Load persona metadata and conversation starters from persona_spec.json."""
    return json.loads(PERSONA_SPEC_PATH.read_text(encoding="utf-8"))


def parse_config_markdown(config_path: Path) -> tuple[str, str]:
    """Extract Builder description and System Instructions block from a config markdown file."""
    text = config_path.read_text(encoding="utf-8")
    desc_match = re.search(r"\*\*Description:\*\*\s*`([^`]+)`", text, re.DOTALL)
    description = desc_match.group(1).strip() if desc_match else ""

    instr_match = re.search(
        r"##\s*3\..*?```[^\n]*\n(.*?)\n```",
        text,
        re.DOTALL,
    )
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


def build_gemini_history(messages: list[dict]) -> list[types.Content]:
    """Convert stored Streamlit messages into Gemini Content turns."""
    history = []
    for msg in messages:
        role = "user" if msg["role"] == "user" else "model"
        history.append(
            types.Content(role=role, parts=[types.Part.from_text(text=msg["content"])])
        )
    return history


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
    history_messages: list[dict],
    user_prompt: str,
    temperature: float = 0.2,
) -> tuple[str, str]:
    """Send the user prompt with conversation history to Gemini, retrying 503 spikes."""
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


def export_chat(
    messages: list[dict],
    version: str,
    model_name: str,
    assistant_name: str,
) -> Path:
    """Save the active conversation as a timestamped markdown file in chat_exports/."""
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    now = datetime.now()
    stem = f"chat_{version}_{now.strftime('%Y%m%d_%H%M%S')}"
    export_path = EXPORT_DIR / f"{stem}.md"
    suffix = 1
    while export_path.exists():
        export_path = EXPORT_DIR / f"{stem}_{suffix}.md"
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


def main() -> None:
    """Render the Streamlit chatbot interface."""
    load_dotenv(BASE_DIR / ".env", override=True)
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    model_name = os.getenv("GEMINI_MODEL", DEFAULT_MODEL).strip() or DEFAULT_MODEL
    spec = load_persona_spec()

    st.set_page_config(
        page_title=spec["assistant_name"],
        layout="centered",
    )

    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "prev_version" not in st.session_state:
        st.session_state.prev_version = "v2_refined"

    with st.sidebar:
        st.subheader("Configuration")
        selected_version = st.selectbox(
            "Prompt version",
            options=["v1", "v2_refined"],
            index=1,
            format_func=lambda key: f"{key} ({VERSION_MAP[key][1].name})",
        )
        if selected_version != st.session_state.prev_version:
            st.session_state.prev_version = selected_version
            st.session_state.messages = []
            st.session_state.pop("last_export", None)

        system_prompt, version_label = build_system_prompt(spec, selected_version)
        config_name = VERSION_MAP[selected_version][1].name
        st.caption(f"Config: `{config_name}`")
        st.caption(f"Profile: {version_label}")
        st.caption(f"Model: `{model_name}`")

        with st.expander("View runtime system prompt"):
            st.code(system_prompt, language="text")

        st.divider()
        col1, col2 = st.columns(2)
        export_clicked = col1.button(
            "Export chat",
            use_container_width=True,
            disabled=not st.session_state.messages,
        )
        clear_clicked = col2.button(
            "Clear chat",
            use_container_width=True,
            disabled=not st.session_state.messages,
        )

        if clear_clicked:
            st.session_state.messages = []
            st.session_state.pop("last_export", None)
            st.rerun()

        if export_clicked and st.session_state.messages:
            saved_path = export_chat(
                st.session_state.messages,
                selected_version,
                st.session_state.get("last_model", model_name),
                spec["assistant_name"],
            )
            st.session_state.last_export = str(saved_path.relative_to(BASE_DIR))

        if "last_export" in st.session_state:
            st.success(f"Saved to `{st.session_state.last_export}`")

    st.title(spec["assistant_name"])
    st.caption(f"{spec['subtitle']} · Active: `{selected_version}`")

    has_valid_key = bool(api_key) and api_key != "your_gemini_api_key_here"
    if not has_valid_key:
        st.warning(
            "Missing `GEMINI_API_KEY`. Add it to a `.env` file in this folder before sending messages."
        )

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    starter_prompt = None
    if not st.session_state.messages:
        starters = spec.get("conversation_starters", [])
        if starters:
            st.caption("Conversation starters")
            cols = st.columns(2)
            for idx, starter in enumerate(starters):
                if cols[idx % 2].button(
                    starter,
                    key=f"starter_{idx}",
                    use_container_width=True,
                    disabled=not has_valid_key,
                ):
                    starter_prompt = starter

    user_input = st.chat_input(
        "Describe the mic/source, console, and live audio issue...",
        disabled=not has_valid_key,
    )
    prompt = starter_prompt or user_input

    temperature = float(spec.get("recommended_parameters", {}).get("temperature", 0.2))

    if prompt:
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            with st.spinner("Diagnosing..."):
                try:
                    reply, used_model = generate_reply(
                        api_key=api_key,
                        model_name=model_name,
                        system_prompt=system_prompt,
                        history_messages=st.session_state.messages,
                        user_prompt=prompt,
                        temperature=temperature,
                    )
                except Exception as exc:
                    if is_transient_unavailable(exc):
                        st.error(
                            "Gemini servers are temporarily busy (503 UNAVAILABLE). Wait a few seconds and send your message again."
                        )
                    else:
                        st.error(f"Gemini API error: {exc}")
                    return

        st.session_state.last_model = used_model
        st.session_state.messages.append({"role": "user", "content": prompt})
        st.session_state.messages.append({"role": "assistant", "content": reply})
        st.session_state.pop("last_export", None)
        st.rerun()


if __name__ == "__main__":
    main()
