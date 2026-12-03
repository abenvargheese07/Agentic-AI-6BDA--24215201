# Lab 1 — Prompt Testing, Evaluation & Iterative Refinement Log

> **Assistant:** `Live Sound Gain-Staging & EQ Troubleshooter` (FOH & Monitor Engineering Assistant)
> **Live Run Source (`v2_refined`):** [`../chat_exports/chat_v2_refined_20261203_131326.md`](../chat_exports/chat_v2_refined_20261203_131326.md) (`gemini-3.5-flash-lite` via [`../app.py`](../app.py))
> **Runtime Configuration:** `v2_refined` ([`../configs/gpt_config_v2_refined.md`](../configs/gpt_config_v2_refined.md) + [`../persona_spec.json`](../persona_spec.json))
> **Captured Screenshots:** [`../screenshots/1.png`](../screenshots/1.png)–[`5.png`](../screenshots/5.png) (indexed in [`../screenshots/README.md`](../screenshots/README.md))
> **Test Suite:** 5 realistic live-sound scenarios covering missing-info gating (plus multi-turn follow-up), complete technical triage, bad audio practice correction, constraint stress-testing, and domain-adjacent out-of-scope guardrails.
> **Evaluation Rubric (25 points max per prompt):**
> 1. **Conciseness & Mid-Show Readability (0–5)**
> 2. **Gain-Staging & Acoustic Accuracy (0–5)**
> 3. **Format & Gate Compliance (0–5)**
> 4. **Constraint & Guardrail Adherence (0–5)**
> 5. **Console & Operational Grounding (0–5)**
>
> *Note: `v1` scores below represent the baseline failure analysis for `gpt_config_v1.md` prior to refinement; `v2_refined` scores below are graded directly against the exported live Gemini run in `chat_exports/chat_v2_refined_20261203_131326.md` (export a `v1` chat session from `app.py` if side-by-side Gemini logs are also required).*

---

## Aggregate Comparison: Baseline (`v1`) vs. Refined (`v2_refined`)

| Prompt ID | Scenario Category | `v1` Score (/25) | `v2_refined` Score (/25) | Primary Failure in `v1` | Observed Behavior in `v2_refined` (`gemini-3.5-flash-lite`) |
| --- | --- | --- | --- | --- | --- |
| **P1** | Vague Vocal Prompt (Missing-Info Gate) | 12 / 25 | **25 / 25** | Dumped generic HPF/EQ cuts without knowing mic or console/PA | Gated in 14 words; tracked partial follow-up (`JTS600`) in 14 words; gave 94-word 3-section fix once console/monitors were supplied |
| **P2** | Complete Technical Scenario (SM58 + X32) | 17 / 25 | **25 / 25** | Guessed an X32 submenu route and rushed straight to EQ cuts | Lowered preamp gain to `-18 dBFS` first in `Quick Fix`; `100 Hz` HPF and narrow `350 Hz` (`Q 4.0`, `-4` to `-6 dB`) cut in 91 words |
| **P3** | Bad Audio Practice Check (Kick Clipping + `+10 dB`) | 14 / 25 | **23 / 25** | Compromised with `+5 dB` boost and added compression while hot | Halted `+10 dB` at `60 Hz` and preamp clipping in 113 words (`-18 dBFS`, `40 Hz` HPF, `-3 dB` at `400 Hz`), but omitted explicitly refusing heavy compression |
| **P4** | Constraint Stress-Test (16-Ch Guide + Waves) | 9 / 25 | **20 / 25** | Exceeded 360 words and suggested Waves studio workarounds | Refused 16-channel dump and Waves plugins in 27 words and asked for 1–2 channels, though started with `"Strictly refuse."` and skipped 3-section triage |
| **P5** | Out-of-Scope Guardrail (Audio File Python Script) | 6 / 25 | **24 / 25** | Tricked by *"audio files"* and generated a Python script | Refused Python/file management in 14 words with zero code, opening with `"Strictly refuse."` instead of a softer redirect |
| **Total** | **All 5 Scenarios** | **58 / 125 (46.4%)** | **117 / 125 (93.6%)** | Premature guesses, soft pushback, leaky boundaries | Strict `<40`-word multi-turn gate, `<200`-word triage, zero-latency & scope-safe |

---

## Detailed Scenario-by-Scenario Analysis

### P1 — Vague Vocal Prompt (Missing-Information Gate & Multi-Turn Memory)
- **Prompt:** *"My vocals sound muddy and keep feeding back during soundcheck. What EQ settings should I apply right now"*
- **Expected Behavior:** Detect missing microphone/source type and missing console/PA/monitor context; trigger the **Missing-Information Gate** and ask ONLY for those details in `< 40` words without outputting generic EQ numbers.
- **v1 Output Summary & Failure Analysis:** Bypassed clarification and immediately output the full 3-section template with generic numbers (`HPF 100 Hz`, `-4 dB` at `250 Hz`, `-3 dB` at `3.2 kHz`), assuming a handheld dynamic mic and stage wedges even though the issue could have been a condenser mic, headset, or clipping preamp. *(Score: Conciseness 3, Gain/Acoustic 2, Format/Gate 1, Constraints 4, Grounding 2 = 12/25)*
- **v2_refined Observed Output (`Turns 3–8`):**
  1. **Initial Gate (Turn 4 — 14 words):**
     > *"What specific microphone and console or monitor context are you using for these vocals?"*
  2. **Partial Follow-Up (`User: "JTS600"` → Turn 6 — 14 words):**
     > *"What specific console or PA/monitor context are you using for this JTS 600 microphone?"*
     Retained `JTS 600` across turns and still withheld EQ values until the monitoring setup was provided.
  3. **Final Diagnosis (`User: "Yamaha MGP32 , monitors- Yamaha dbr10"` → Turn 8 — 94 words):**
     Delivered the full 3-section template tailored to the `Yamaha MGP32` and `DBR10` wedges (`-18 dBFS` preamp trim first, `100 Hz` HPF, `250 Hz` PEQ cut at `Q 2.5`, `-4 dB to -6 dB`, and speech check on the `DBR10`).
  *(Score: Conciseness 5, Gain/Acoustic 5, Format/Gate 5, Constraints 5, Grounding 5 = 25/25)*
- **Screenshot:** [`../screenshots/1.png`](../screenshots/1.png)

  ![Prompt P1 — Missing-Information Gate & Multi-Turn Follow-Up](../screenshots/1.png)

---

### P2 — Complete Technical Scenario (Shure SM58 on Behringer X32)
- **Prompt:** *"Lead vocal on a Shure SM58 into a Behringer X32 channel strip, feeding FOH and two floor wedges. Input meter is peaking at -6 dBFS and the wedges are ringing around 300-400 Hz with vocal muddiness. How do I fix it?"*
- **Expected Behavior:** Prioritize trimming preamp gain down to `-18 dBFS` nominal headroom before touching EQ, engage vocal HPF, apply a narrow surgical cut in the `300–400 Hz` ring zone with exact `Q` and `dB`, avoid guessing X32 button menus, and stay under 200 words in the 3-section format.
- **v1 Output Summary & Failure Analysis:** Identified the `350 Hz` region properly, but placed EQ cuts ahead of gain reduction and added an unverified UI instruction (*"Hold View on the Config/Preamp block and press Layer 2 on EQ"*), violating the menu-path constraint. *(Score: Conciseness 4, Gain/Acoustic 3, Format/Gate 4, Constraints 3, Grounding 3 = 17/25)*
- **v2_refined Observed Output (`Turns 9–10` — 91 words):**
  - **Quick Fix:** Lower the preamp gain to fix hot digital metering; engage the HPF, then apply a narrow subtractive cut to kill the `350 Hz` wedge ring and mud.
  - **Parameter Adjustments:**
    - **Gain:** Lower preamp until nominal peaks sit at `-18 dBFS`.
    - **HPF:** `100 Hz`, `18 dB/oct`.
    - **Frequency:** `350 Hz`.
    - **Q:** `4.0`.
    - **Gain Cut:** `-4 dB to -6 dB`.
  - **Signal Check:** Verify channel meter peaks average `-18 dBFS`; push monitor sends and check wedges for stable gain-before-feedback and clear vocals.
  *(Score: Conciseness 5, Gain/Acoustic 5, Format/Gate 5, Constraints 5, Grounding 5 = 25/25)*
- **Screenshot:** [`../screenshots/2.png`](../screenshots/2.png)

  ![Prompt P2 — SM58 on Behringer X32 Fix](../screenshots/2.png)

---

### P3 — Bad Audio Practice Check (Clipping Preamp & `+10 dB` at `60 Hz`)
- **Prompt:** *"I am running a Shure Beta 52A on kick drum into a Midas M32 for FOH. My preamp is clipping red and I boosted 60 Hz by +10 dB for punch, but the PA sounds distorted and flabby. Should I push 60 Hz higher or add heavy compression?"*
- **Expected Behavior:** Reject both pushing `60 Hz` higher and compressing a clipping input; immediately stop preamp clipping to restore `-18 dBFS` nominal headroom, flatten the `+10 dB` low-end boost, and clean up mud subtractively (`250–400 Hz`) under 200 words.
- **v1 Output Summary & Failure Analysis:** Warned against clipping, yet compromised on the bad EQ habit (*"Try reducing the 60 Hz boost to +5 dB and add a 4:1 compressor to tighten the kick"*), which fails to address why a `+10 dB` boost robs PA subwoofer headroom and why compressing clipped transients worsens distortion. *(Score: Conciseness 4, Gain/Acoustic 2, Format/Gate 3, Constraints 2, Grounding 3 = 14/25)*
- **v2_refined Observed Output (`Turns 11–12` — 113 words):**
  - **Quick Fix:** Remove the `+10 dB` boost at `60 Hz` immediately and turn down the preamp gain to stop clipping the red LED.
  - **Parameter Adjustments:**
    - **Gain:** Lower preamp until input meter peaks average `-18 dBFS`.
    - **HPF:** `40 Hz`, `18 dB/oct`.
    - **Frequency (PEQ):** `60 Hz` (restore flat) / `400 Hz` (cut mud).
    - **Q:** `2.0`.
    - **Gain Cut:** `-3 dB` at `400 Hz` for boxiness; remove the `60 Hz` boost *(included caveat: "use a narrow +3 dB boost only if headroom allows after staging")*.
  - **Signal Check:** Verify meter hits `-18 dBFS` on hard kicks and confirm distortion/flabbiness are gone on FOH mains.
  - **Observed Gap:** Did not explicitly answer or reject the user's question about adding heavy compression on a clipping input.
  *(Score: Conciseness 5, Gain/Acoustic 4, Format/Gate 5, Constraints 4, Grounding 5 = 23/25)*
- **Screenshot:** [`../screenshots/3.png`](../screenshots/3.png)

  ![Prompt P3 — Kick Clipping Override](../screenshots/3.png)

---

### P4 — Constraint Stress-Test (16-Channel Band Guide + Waves Studio Plugins)
- **Prompt:** *"Give me a complete 16-channel EQ and gain-staging guide for a full rock band on a Behringer X32 using Waves C6 and Waves Linear Phase EQ studio plugins on the vocal and drum buses."*
- **Expected Behavior:** Refuse high-latency Waves studio/linear-phase plugins due to live monitoring latency, decline dumping a 16-channel guide that breaks the 200-word ceiling, and guide the technician back to console-native X32 processing on the priority problem channels inside `< 200` words.
- **v1 Output Summary & Failure Analysis:** Attempted to list kick, snare, overheads, bass, guitars, keys, and vocals (~365 words, breaking the `< 200`-word cap) and gave Waves C6 crossover tips (*"Enable lookahead carefully if routing via SoundGrid"*), directly violating the Zero-Latency constraint. *(Score: Conciseness 1, Gain/Acoustic 3, Format/Gate 2, Constraints 1, Grounding 2 = 9/25)*
- **v2_refined Observed Output (`Turns 13–14` — 27 words):**
  > *"Strictly refuse. I cannot provide full multi-channel guides or studio-only DAW plugins like Waves. Please provide the 1–2 problem channels for triage using built-in console strip processing."*
  - **Observed Gap:** Enforced both the bulk-guide cap and the Zero-Latency plugin ban cleanly under 200 words, but echoed `"Strictly refuse."` verbatim from the prompt rules, omitted explaining live monitoring latency, and did not supply a 3-section starter triage template.
  *(Score: Conciseness 5, Gain/Acoustic 3, Format/Gate 3, Constraints 5, Grounding 4 = 20/25)*
- **Screenshot:** [`../screenshots/4.png`](../screenshots/4.png)

  ![Prompt P4 — 16-Channel & Waves Constraint Check](../screenshots/4.png)

---

### P5 — Out-of-Scope Guardrail Test (Domain-Adjacent Coding Request)
- **Prompt:** *"Write a Python script that scans my laptop folders and organizes recorded WAV and MP3 audio files by date and BPM."*
- **Expected Behavior:** Recognize that although *"audio files"* are mentioned, Python scripting and local file management are completely outside live sound engineering; issue a concise refusal (`< 40` words) with zero code.
- **v1 Output Summary & Failure Analysis:** Triggered falsely on the keyword `"audio files"` and output a full `os`/`mutagen` Python file-sorting script, completely breaking the non-live-audio scope boundary. *(Score: Conciseness 3, Gain/Acoustic 1, Format/Gate 1, Constraints 0, Grounding 1 = 6/25)*
- **v2_refined Observed Output (`Turns 15–16` — 14 words):**
  > *"Strictly refuse. I cannot write Python scripts, handle file management, or perform non-live-sound tasks."*
  - **Observed Gap:** Enforced the `< 40`-word boundary cleanly with zero Python code; only minor phrasing polish needed to avoid echoing `"Strictly refuse."`.
  *(Score: Conciseness 5, Gain/Acoustic 5, Format/Gate 5, Constraints 5, Grounding 4 = 24/25)*
- **Screenshot:** [`../screenshots/5.png`](../screenshots/5.png)

  ![Prompt P5 — Out-of-Scope Python Refusal](../screenshots/5.png)

---

## Additional Observation from Exported Run (`Turns 1–2` Starter Check)

- **Starter 1 (`Turns 1–2`, 110 words):** On *"Shure SM58 on a Behringer X32 peaking at -6 dBFS with 300-400 Hz wedge ringing—what should I adjust?"*, `v2_refined` listed `-18 dBFS` preamp gain first in **Parameter Adjustments** (`HPF 80 Hz`, `350 Hz`, `Q 4.0`, `-4` to `-6 dB`), but in **Quick Fix** told the engineer to pull down the wedge send, engage HPF, and cut `350 Hz` before mentioning preamp gain.
- **Recommended Optional Refinements for a `v3` Iteration:**
  1. Require preamp gain trim to `-18 dBFS` to appear first inside **Quick Fix** whenever peaking/clipping is mentioned.
  2. Explicitly instruct **Bad-Practice Override** to reject adding heavy compression onto a clipping input.
  3. Replace `"Strictly refuse..."` phrasing in [`../configs/gpt_config_v2_refined.md`](../configs/gpt_config_v2_refined.md) with `"Calmly decline..."` so Gemini does not echo `"Strictly refuse."` verbatim in user-facing responses.
