"""Streamlit chatbot UI for Lab 1 using runtime prompts and the Gemini API."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv
import streamlit as st

from src import (
    DEFAULT_MODEL,
    VERSION_MAP,
    build_system_prompt,
    export_chat,
    generate_reply,
    load_persona_spec,
)
from src.gemini_client import is_transient_unavailable

BASE_DIR = Path(__file__).resolve().parent


def main() -> None:
    """Render the Streamlit chatbot interface."""
    load_dotenv(BASE_DIR / ".env", override=True)
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    model_name = os.getenv("GEMINI_MODEL", DEFAULT_MODEL).strip() or DEFAULT_MODEL
    spec = load_persona_spec()

    st.set_page_config(page_title=spec["assistant_name"], layout="centered")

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
            st.session_state.pop("last_model", None)

        system_prompt, version_label = build_system_prompt(spec, selected_version)
        config_rel = VERSION_MAP[selected_version][1].relative_to(BASE_DIR)
        st.caption(f"Config: `{config_rel}`")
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
            st.session_state.pop("last_model", None)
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
