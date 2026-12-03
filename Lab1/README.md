# Lab 1: Live Sound Gain-Staging & EQ Troubleshooter (Persona, Prompt Refinement & Gemini Streamlit Chatbot)

**Course:** BDA403-6N – Agentic AI (B.Sc. Data Science & AI, VI Semester)
**Campus:** School of Sciences, CHRIST (Deemed to be University), Delhi NCR Campus
**Assistant Name:** **Live Sound Gain-Staging & EQ Troubleshooter** (*FOH & Monitor Engineering Assistant*)

---

## 1. Objectives

1. Design a domain-specific assistant persona tailored to real-world live audio engineering and mid-show troubleshooting.
2. Define an explicit **persona**, **gain-staging & EQ objectives**, **3-section output format**, **missing-information gate**, and **operational safety guardrails**.
3. Build a Streamlit + Gemini API chatbot ([`app.py`](./app.py)) that constructs system prompts dynamically from [`persona_spec.json`](./persona_spec.json) and [`configs/`](./configs/), preserves multi-turn history, supports `v1` / `v2_refined` switching, and exports markdown transcripts.
4. Evaluate the assistant systematically across **5 live-sound scenarios** using a 25-point rubric (`125` points total) and document measurable improvements (`v1` -> `v2_refined`).

---

## 2. Real-World Application & Persona Design

Live FOH and monitor technicians working under show-time pressure face three critical operational pitfalls: (a) bloated, slow-to-read AI walls of text that cannot be scanned mid-set, (b) skipping `-18 dBFS` nominal preamp gain staging before reaching for EQ or dynamics, and (c) unsafe advice such as studio-only high-latency plugins, unverified console menu steps, or aggressive low-end boosts into clipping preamps.

**Live Sound Gain-Staging & EQ Troubleshooter** addresses these gaps as a disciplined live-sound specialist:
- **Persona:** Senior FOH and monitor sound engineer with 15+ years of experience on digital consoles (Behringer X32, Midas M32, Soundcraft) — calm, concise, and practical under show-time pressure.
- **Structured Output Contract:** Forces complete troubleshooting answers into 3 concise sections (`Quick Fix`, `Parameter Adjustments` [Gain, HPF, Frequency, Q, dB], and `Signal Check`) strictly under 200 words.
- **Strict Missing-Information Gate (`v2_refined`):** Stops immediately in under 40 words if microphone/instrument type or console/PA context is omitted—never guessing generic EQ numbers prematurely.
- **Guardrails:** Enforces a Zero-Latency Rule (no Waves/studio plugins), No Unverified Menu Paths, Bad-Practice Override (stops clipping & extreme boosts), Hard 200-Word Cap, and Strict Live-Audio Scope.

---

## 3. Repository Structure

```text
Lab1/
├── app.py                              # Thin Streamlit UI entrypoint
├── persona_spec.json                   # Shared persona metadata, starters, rubric & prompts (used by Lab 1 & Lab 2)
├── requirements.txt                    # Python dependencies (streamlit, google-genai, python-dotenv, pytest)
├── pytest.ini                          # Offline test discovery configuration
├── .env.example                        # Safe template for GEMINI_API_KEY and optional GEMINI_MODEL
├── .gitignore                          # Excludes .env, .venv/, caches, and .DS_Store
├── .streamlit/
│   └── config.toml                     # Dark-first console theme for Streamlit
├── configs/
│   ├── gpt_config_v1.md                # Initial baseline configuration (v1)
│   └── gpt_config_v2_refined.md        # Refined gated & guardrailed configuration (v2_refined)
├── src/
│   ├── __init__.py
│   ├── prompts.py                      # Runtime loader combining persona_spec.json + configs/*.md
│   ├── gemini_client.py                # Google GenAI chat wrapper + transient 503 retry/fallback
│   └── exporter.py                     # Timestamped markdown transcript exporter
├── tests/
│   ├── __init__.py
│   └── test_lab1.py                    # Offline unit tests (mocked Gemini client, no API cost)
├── docs/
│   └── prompt_evaluation_log.md        # 5-scenario evaluation log (v1 vs. live v2_refined export)
├── chat_exports/
│   └── chat_v2_refined_20261203_131326.md
└── screenshots/
    ├── README.md                       # Index of captured test screenshots
    ├── 1.png                           # P1 — Missing-info gate + multi-turn follow-up
    ├── 2.png                           # P2 — SM58 + X32 gain & EQ fix
    ├── 3.png                           # P3 — Beta 52A kick clipping override
    ├── 4.png                           # P4 — 16-ch & Waves plugin constraint check
    └── 5.png                           # P5 — Out-of-scope Python refusal
```

| Path | Role |
| --- | --- |
| [`app.py`](./app.py) | Streamlit chatbot UI with sidebar `v1` / `v2_refined` selector, conversation starters, and **Export chat** button |
| [`src/`](./src/) | Modular runtime logic (`prompts.py`, `gemini_client.py`, `exporter.py`) |
| [`configs/`](./configs/) | System prompt config files ([`gpt_config_v1.md`](./configs/gpt_config_v1.md), [`gpt_config_v2_refined.md`](./configs/gpt_config_v2_refined.md)) |
| [`persona_spec.json`](./persona_spec.json) | Machine-readable persona spec at `Lab1/` root for cross-lab compatibility with `Lab2/` |
| [`docs/prompt_evaluation_log.md`](./docs/prompt_evaluation_log.md) | 5-scenario evaluation comparing `v1` (`58/125`) vs. live `v2_refined` Gemini export (`117/125`) |
| [`tests/test_lab1.py`](./tests/test_lab1.py) | Offline unit tests covering prompt building, `503` fallback, and markdown exports |
| [`chat_exports/`](./chat_exports/chat_v2_refined_20261203_131326.md) | Exported timestamped markdown chat sessions |
| [`screenshots/README.md`](./screenshots/README.md) | Index of captured chatbot screenshots (`1.png`–`5.png`) |

---

## 4. How to Run the Chatbot

1. Open a terminal in `Lab1/` and create/activate a virtual environment:

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

2. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

3. Run offline unit tests (no API key or paid calls required):

   ```bash
   pytest -v
   ```

4. Create `.env` from `.env.example` (skip `cp` if `.env` already exists) and set your Google AI Studio `GEMINI_API_KEY`:

   ```bash
   cp .env.example .env
   ```

5. Launch the Streamlit chatbot:

   ```bash
   streamlit run app.py
   ```

6. Use the sidebar dropdown to switch between `v1` (`configs/gpt_config_v1.md`) and `v2_refined` (`configs/gpt_config_v2_refined.md`), run the 5 scenarios from [`docs/prompt_evaluation_log.md`](./docs/prompt_evaluation_log.md), and click **Export chat** to save timestamped transcripts to `chat_exports/`.

*(Optional Custom GPT Builder / OpenAI Playground flow: paste the Name, Description, Conversation Starters, and System Instructions from [`configs/gpt_config_v2_refined.md`](./configs/gpt_config_v2_refined.md) with Web Search, Code Interpreter, and DALL·E disabled.)*

---

## 5. Key Observations (v1 vs. v2_refined)

- **Hard stop-gates beat soft clarification hints:** Telling `v1` to offer baseline EQ even when context was missing produced blind frequency cuts on vague vocal complaints. In the live `gemini-3.5-flash-lite` export ([`chat_exports/chat_v2_refined_20261203_131326.md`](./chat_exports/chat_v2_refined_20261203_131326.md)), `v2_refined` gated `P1` in **14 words**, retained `JTS 600` across a partial follow-up in **14 words**, and only gave EQ after `Yamaha MGP32` and `DBR10` wedges were supplied (lifting total rubric score from **46.4% in `v1`** to **93.6% (`117/125`) in `v2_refined`**).
- **Bad-practice overrides must cover every unsafe follow-up:** `v2_refined` immediately removed the `+10 dB` boost at `60 Hz` and pulled preamp gain back to `-18 dBFS` on `P3`, though it did not explicitly reject the user's question about adding heavy compression while clipping—an area noted for a future `v3` refinement.
- **Refusal wording leaks into model replies:** In `P4` and `P5`, writing `"Strictly refuse..."` in the system prompt caused Gemini to open replies verbatim with `"Strictly refuse."`. Using calmer instruction phrasing (e.g., `"Calmly decline..."`) and reminding the model to keep `Quick Fix` gain-first on exploratory turns will further improve show-time readability.

---

## 6. Reflection (~150 Words)

In my baseline configuration (`v1`), Live Sound Gain-Staging & EQ Troubleshooter failed four reliability tests despite having sound domain goals. First, on an underspecified vocal feedback prompt (P1), `v1` guessed generic HPF and mid-cut values instead of asking for the microphone and console setup. Second, it compromised on a clipping kick preamp boosted `+10 dB` at `60 Hz` (P3) rather than restoring `-18 dBFS` headroom first. Third, under a 16-channel Waves plugin prompt (P4), `v1` blew past the 200-word ceiling and suggested studio plugin workarounds. Finally, asking for a Python script to sort *"audio files"* (P5) bypassed the generic scope clause. Testing `v2_refined` in the Gemini Streamlit app confirmed the `<40`-word Missing-Information Gate across multi-turn follow-ups (`JTS 600` on `Yamaha MGP32`/`DBR10`) and enforced both latency and coding guardrails (`117/125`). Next, I would refine refusal wording, explicitly ban compression while clipping, and attach console block diagrams.

---

## 7. Learning Outcomes

- Translated real-world live FOH and monitor engineering rules (`-18 dBFS` gain staging, surgical `Hz`/`Q`/`dB` cuts) into testable, constraint-driven system instructions.
- Designed a 25-point evaluation rubric to quantify conciseness, acoustic accuracy, missing-info gating, and guardrail enforcement objectively.
- Built a modular Streamlit + Gemini web application (`src/`, `app.py`, `tests/`) with runtime prompt composition, multi-turn history, resilient `503` fallback, and automated offline verification (aligned with **CO1** and **CO5**).

---

## 8. Responsible AI-Use Declaration

AI coding and drafting assistance was used to structure the Streamlit package, scaffold offline unit tests, format Markdown tables, and cross-check evaluation formatting. All live-sound domain parameters (`-18 dBFS` nominal headroom, HPF/PEQ targets, Q-factor ranges), prompt iterations (`v1` -> `v2_refined`), live chatbot test runs, rubric scores, and reflections were reviewed for BDA403-6N coursework compliance. No API keys or secrets are committed in this directory.
