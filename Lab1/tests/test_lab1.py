"""Offline unit tests for Lab 1 prompts, Gemini wrapper, and markdown export."""

from __future__ import annotations

from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from src.exporter import export_chat
from src.gemini_client import build_gemini_history, generate_reply, is_transient_unavailable
from src.prompts import VERSION_MAP, build_system_prompt, load_persona_spec, parse_config_markdown


class Lab1PromptsTests(unittest.TestCase):
    """Verify runtime persona loading and config parsing without network calls."""

    def setUp(self) -> None:
        self.spec = load_persona_spec()

    def test_config_files_exist_in_configs_dir(self) -> None:
        for version, (_, path) in VERSION_MAP.items():
            self.assertTrue(path.is_file(), f"Missing config file for {version}: {path}")
            self.assertEqual(path.parent.name, "configs")

    def test_build_system_prompt_v1_isolates_baseline_instructions(self) -> None:
        prompt, label = build_system_prompt(self.spec, "v1")
        self.assertEqual(label, "Initial Baseline Draft")
        self.assertIn(self.spec["assistant_name"], prompt)
        self.assertIn("If the user omits mic, instrument, or console details", prompt)
        self.assertNotIn("Observed Baseline Shortcomings", prompt)
        self.assertNotIn("STRICT MISSING-INFORMATION GATE", prompt)

    def test_build_system_prompt_v2_refined_includes_gate_without_changelog(self) -> None:
        prompt, label = build_system_prompt(self.spec, "v2_refined")
        self.assertEqual(label, "Refined Gated & Guardrailed Persona")
        self.assertIn("STRICT MISSING-INFORMATION GATE", prompt)
        self.assertNotIn("Changelog: What Changed from v1 to v2", prompt)

    def test_parse_config_markdown_extracts_description_and_instructions(self) -> None:
        desc, instr = parse_config_markdown(VERSION_MAP["v2_refined"][1])
        self.assertIn("Behringer X32", desc)
        self.assertIn("RESPONSE FORMAT", instr)


class Lab1GeminiClientTests(unittest.TestCase):
    """Verify Gemini history mapping and 503 retry/fallback behavior offline."""

    def test_build_gemini_history_maps_roles(self) -> None:
        history = build_gemini_history(
            [
                {"role": "user", "content": "Mic check"},
                {"role": "assistant", "content": "Check -18 dBFS"},
            ]
        )
        self.assertEqual([turn.role for turn in history], ["user", "model"])
        self.assertEqual(history[0].parts[0].text, "Mic check")
        self.assertEqual(history[1].parts[0].text, "Check -18 dBFS")

    def test_is_transient_unavailable_detects_503_only(self) -> None:
        self.assertTrue(is_transient_unavailable(RuntimeError("503 UNAVAILABLE: high demand")))
        self.assertFalse(is_transient_unavailable(RuntimeError("401 UNAUTHORIZED: invalid key")))

    def test_generate_reply_retries_503_then_falls_back(self) -> None:
        called_models: list[str] = []

        class FakeChats:
            def create(self, model: str, config, history):
                called_models.append(model)

                class FakeSession:
                    def send_message(_, prompt: str):
                        if model == "gemini-3.5-flash-lite":
                            raise RuntimeError("503 UNAVAILABLE: high demand")
                        return SimpleNamespace(text="Fallback worked")

                return FakeSession()

        with (
            patch("src.gemini_client.genai.Client", return_value=SimpleNamespace(chats=FakeChats())),
            patch("src.gemini_client.time.sleep", return_value=None),
        ):
            reply, used_model = generate_reply(
                api_key="fake-key",
                model_name="gemini-3.5-flash-lite",
                system_prompt="sys",
                history_messages=[],
                user_prompt="hello",
            )

        self.assertEqual(reply, "Fallback worked")
        self.assertEqual(used_model, "gemini-3.8-flash")
        self.assertEqual(
            called_models,
            ["gemini-3.5-flash-lite", "gemini-3.5-flash-lite", "gemini-3.8-flash"],
        )


class Lab1ExporterTests(unittest.TestCase):
    """Verify markdown export filenames and contents in temporary directories."""

    def test_export_chat_writes_versioned_markdown(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            export_dir = Path(tmp) / "chat_exports"
            saved = export_chat(
                messages=[
                    {"role": "user", "content": "JTS600 on MGP32"},
                    {"role": "assistant", "content": "Trim preamp to -18 dBFS"},
                ],
                version="v2_refined",
                model_name="gemini-3.5-flash-lite",
                assistant_name="Live Sound Gain-Staging & EQ Troubleshooter",
                export_dir=export_dir,
            )
            self.assertTrue(saved.is_file())
            self.assertTrue(saved.name.startswith("chat_v2_refined_"))
            self.assertTrue(saved.name.endswith(".md"))
            content = saved.read_text(encoding="utf-8")
            self.assertIn("`v2_refined`", content)
            self.assertIn("`gpt_config_v2_refined.md`", content)
            self.assertIn("JTS600 on MGP32", content)


if __name__ == "__main__":
    unittest.main()
