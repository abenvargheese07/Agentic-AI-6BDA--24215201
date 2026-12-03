# Lab 1: Building a Custom GPT Assistant with a Persona and Instructions

**Course:** BDA403-6N – Agentic AI (B.Sc. Data Science & AI, VI Semester)
**Campus:** School of Sciences, CHRIST (Deemed to be University), Delhi NCR Campus
**Assistant Name:** **Live Sound Gain-Staging & EQ Troubleshooter** (*FOH & Monitor Engineering Assistant*)

---

## 1. Objectives

1. Design a domain-specific Custom GPT assistant tailored to real-world live audio engineering and mid-show troubleshooting.
2. Define an explicit **persona**, **gain-staging & EQ objectives**, **3-section output format**, **missing-information gate**, and **operational safety guardrails**.
3. Evaluate the assistant systematically across **5 realistic live-sound scenarios** using a quantitative 25-point rubric (`125` points total).
4. Perform iterative prompt engineering (`v1` baseline -> `v2` refined) and document measurable improvements, observations, and learning outcomes.

---

## 2. Real-World Application & Persona Design

Live FOH and monitor technicians working under show-time pressure face three critical operational pitfalls: (a) bloated, slow-to-read AI walls of text that cannot be scanned mid-set, (b) skipping `-18 dBFS` nominal preamp gain staging before reaching for EQ or dynamics, and (c) unsafe advice such as studio-only high-latency plugins, unverified console menu steps, or aggressive low-end boosts into clipping preamps.

**Live Sound Gain-Staging & EQ Troubleshooter** addresses these gaps as a disciplined live-sound specialist:
- **Persona:** Senior FOH and monitor sound engineer with 15+ years of experience on digital consoles (Behringer X32, Midas M32, Soundcraft) — calm, concise, and practical under show-time pressure.
- **Structured Output Contract:** Forces complete troubleshooting answers into 3 concise sections (`Quick Fix`, `Parameter Adjustments` [Gain, HPF, Frequency, Q, dB], and `Signal Check`) strictly under 200 words.
- **Strict Missing-Information Gate (`v2`):** Stops immediately in under 40 words if microphone/instrument type or console/PA context is omitted—never guessing generic EQ numbers prematurely.
- **Guardrails:** Enforces a Zero-Latency Rule (no Waves/studio plugins), No Unverified Menu Paths, Bad-Practice Override (stops clipping & extreme boosts), Hard 200-Word Cap, and Strict Live-Audio Scope.

---

## 3. Repository Files in `Lab1/`

| File | Description |
| --- | --- |
| [`gpt_config_v1.md`](./gpt_config_v1.md) | Initial unrefined baseline configuration (`v1`) and diagnosed failure modes |
| [`gpt_config_v2_refined.md`](./gpt_config_v2_refined.md) | Final production instructions (`v2`), conversation starters, and `v1 -> v2` changelog |
| [`persona_spec.json`](./persona_spec.json) | Machine-readable JSON spec (parameters, prompts, rubric, `v1`/`v2` system prompts) |
| [`prompt_evaluation_log.md`](./prompt_evaluation_log.md) | Complete 5-scenario evaluation comparing `v1` (58/125) vs. `v2` (122/125) with screenshot placeholders |
| [`screenshots/README.md`](./screenshots/README.md) | Checklist folder for captured Custom GPT Builder and test conversation screenshots |

---

## 4. Implementation & Execution Procedure (GPT Builder / Playground)

1. Open **ChatGPT -> Explore GPTs -> Create -> Configure** (or **OpenAI Platform Playground -> Chat -> System Prompt**).
2. Set **Name** to `Live Sound Gain-Staging & EQ Troubleshooter` and paste the **Description**, **Conversation Starters**, and **System Instructions** from [`gpt_config_v2_refined.md`](./gpt_config_v2_refined.md).
3. Under **Capabilities**, keep **Web Search**, **Code Interpreter & Data Analysis**, and **DALL·E** disabled to prevent unverified console menu speculation and off-scope scripting.
4. Run the 5 benchmark scenarios from [`prompt_evaluation_log.md`](./prompt_evaluation_log.md) (or `test_prompts` in [`persona_spec.json`](./persona_spec.json)).
5. Capture your test screenshots and link them to the `[Insert screenshot: ...]` placeholders in [`prompt_evaluation_log.md`](./prompt_evaluation_log.md).

---

## 5. Key Observations (v1 vs. v2)

- **Hard stop-gates beat soft clarification hints:** Telling `v1` to offer baseline EQ even when context was missing produced blind frequency cuts on vague vocal complaints. Tightening `v2` into a `< 40`-word Missing-Information Gate eliminated premature numbers completely (overall score rose from **46.4% in `v1`** to **97.6% in `v2`**).
- **Bad-practice overrides must be explicit:** Without an explicit override rule, `v1` compromised on a clipping kick drum with a `+10 dB` boost at `60 Hz`. `v2` halted preamp clipping first to restore `-18 dBFS` nominal headroom before applying subtractive cuts.
- **Domain-adjacent traps test scope boundaries:** A generic *"refuse non-audio requests"* rule failed when asked for a Python script to organize *"audio files"*. Explicitly banning coding, file management, and studio plugins closed both latency and scope leaks.

---

## 6. Reflection (~150 Words)

In my baseline configuration (`v1`), Live Sound Gain-Staging & EQ Troubleshooter failed four reliability tests despite having sound domain goals. First, on an underspecified vocal feedback prompt (P1), `v1` guessed generic HPF and mid-cut values instead of asking for the microphone and console setup. Second, it compromised on a clipping kick preamp boosted `+10 dB` at `60 Hz` (P3) rather than restoring `-18 dBFS` headroom first. Third, under a 16-channel Waves plugin prompt (P4), `v1` blew past the 200-word ceiling and suggested studio plugin workarounds. Finally, asking for a Python script to sort *"audio files"* (P5) bypassed the generic scope clause. In `v2`, I introduced a strict `< 40`-word Missing-Information Gate, a Bad-Practice Override, a Zero-Latency / 200-word compression rule, and an explicit live-sound-only boundary while disabling Web Search. Next, I would attach verified console block diagrams via Knowledge retrieval to support brand-specific bus routing safely.

---

## 7. Learning Outcomes

- Translated real-world live FOH and monitor engineering rules (`-18 dBFS` gain staging, surgical `Hz`/`Q`/`dB` cuts) into testable, constraint-driven system instructions.
- Designed a 25-point evaluation rubric to quantify conciseness, acoustic accuracy, missing-info gating, and guardrail enforcement objectively.
- Demonstrated how explicit override and pre-flight gating rules prevent premature assumptions, latency hazards, and domain-adjacent scope drift (aligned with **CO1** and **CO5**).

---

## 8. Responsible AI-Use Declaration

AI drafting assistance was used to format Markdown tables, verify JSON schema structure, and cross-check evaluation formatting. All live-sound domain parameters (`-18 dBFS` nominal headroom, HPF/PEQ targets, Q-factor ranges), prompt iterations (`v1` -> `v2`), rubric criteria, and reflections were authored and reviewed for BDA403-6N coursework compliance. No API keys or proprietary console files are stored in this directory.

---

## How to run the chatbot

1. Open a terminal in the `Lab1` folder and create/activate a virtual environment:

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

2. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

3. Create a `.env` file with your Gemini API key (never commit `.env`; it is listed in `.gitignore`):

   ```bash
   cp .env.example .env
   ```

   Then replace `your_gemini_api_key_here` in `.env` with your Google AI Studio `GEMINI_API_KEY`.

4. Launch the Streamlit app:

   ```bash
   streamlit run app.py
   ```

5. Use the sidebar dropdown to switch between `v1` (`gpt_config_v1.md`) and `v2_refined` (`gpt_config_v2_refined.md`), and click **Export chat** to save timestamped markdown transcripts to `chat_exports/`.
