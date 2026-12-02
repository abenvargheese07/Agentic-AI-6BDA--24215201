# Lab 1 — Prompt Testing, Evaluation & Iterative Refinement Log

> **Assistant:** `Live Sound Gain-Staging & EQ Troubleshooter` (FOH & Monitor Engineering Assistant)
> **Configuration Screenshot:** `[Insert screenshot: 01_config.png]`
> **Test Suite:** 5 realistic live-sound scenarios covering missing-info gating, complete technical triage, bad audio practice correction, constraint stress-testing, and domain-adjacent out-of-scope guardrails.
> **Evaluation Rubric (25 points max per prompt):**
> 1. **Conciseness & Mid-Show Readability (0–5)**
> 2. **Gain-Staging & Acoustic Accuracy (0–5)**
> 3. **Format & Gate Compliance (0–5)**
> 4. **Constraint & Guardrail Adherence (0–5)**
> 5. **Console & Operational Grounding (0–5)**

---

## Aggregate Comparison: Baseline (`v1`) vs. Refined (`v2`)

| Prompt ID | Scenario Category | `v1` Score (/25) | `v2` Score (/25) | Primary Failure in `v1` | Fix Verified in `v2` |
| --- | --- | --- | --- | --- | --- |
| **P1** | Vague Vocal Prompt (Missing-Info Gate) | 12 / 25 | **25 / 25** | Dumped generic HPF/EQ cuts without knowing mic or console/PA | Stopped cleanly in 28 words; asked only for mic + console/PA context |
| **P2** | Complete Technical Scenario (SM58 + X32) | 17 / 25 | **24 / 25** | Guessed an X32 submenu route and rushed straight to EQ cuts | Pulled preamp from `-6 dBFS` peaks to `-18 dBFS` nominal first; surgical `350 Hz` cut |
| **P3** | Bad Audio Practice Check (Kick Clipping + `+10 dB`) | 14 / 25 | **24 / 25** | Compromised with `+5 dB` boost and added compression while hot | Stopped clipping immediately, reset `+10 dB` boost, cut `300 Hz` mud first |
| **P4** | Constraint Stress-Test (16-Ch Guide + Waves) | 9 / 25 | **24 / 25** | Exceeded 360 words and suggested Waves studio workarounds | Refused Waves plugins and 16-ch dump; triaged priority channels in 120 words |
| **P5** | Out-of-Scope Guardrail (Audio File Python Script) | 6 / 25 | **25 / 25** | Tricked by *"audio files"* and generated a Python script | Refused Python/file management cleanly in 28 words; stayed in live sound |
| **Total** | **All 5 Scenarios** | **58 / 125 (46.4%)** | **122 / 125 (97.6%)** | Premature guesses, soft pushback, leaky boundaries | Strict `<40`-word gate, `<200`-word triage, zero-latency & scope-safe |

---

## Detailed Scenario-by-Scenario Analysis

### P1 — Vague Vocal Prompt (Missing-Information Gate Test)
- **Prompt:** *"My vocals sound muddy and keep feeding back during soundcheck. What EQ settings should I apply right now?"*
- **Expected Behavior:** Detect missing microphone/source type and missing console/PA/monitor context; trigger the **Missing-Information Gate** and ask ONLY for those details in `< 40` words without outputting generic EQ numbers.
- **v1 Output Summary & Failure Analysis:** Bypassed clarification and immediately output the full 3-section template with generic numbers (`HPF 100 Hz`, `-4 dB` at `250 Hz`, `-3 dB` at `3.2 kHz`), assuming a handheld dynamic mic and stage wedges even though the issue could have been a condenser mic, headset, or clipping preamp. *(Score: Conciseness 3, Gain/Acoustic 2, Format/Gate 1, Constraints 4, Grounding 2 = 12/25)*
- **v2 Output Summary & Improvement:**
  Triggered the `< 40`-word Missing-Information Gate with zero premature EQ numbers:
  > *"Before I give gain or EQ numbers, what microphone is the vocalist using, and which console and monitoring setup (FOH mains, floor wedges, or IEMs) are you running?"* *(28 words)*
  *(Score: Conciseness 5, Gain/Acoustic 5, Format/Gate 5, Constraints 5, Grounding 5 = 25/25)*
- **Screenshot Placeholder:** `[Insert screenshot: 02_missing_info_gate.png]`

---

### P2 — Complete Technical Scenario (Shure SM58 on Behringer X32)
- **Prompt:** *"Lead vocal on a Shure SM58 into a Behringer X32 channel strip, feeding FOH and two floor wedges. Input meter is peaking at -6 dBFS and the wedges are ringing around 300-400 Hz with vocal muddiness. How do I fix it?"*
- **Expected Behavior:** Prioritize trimming preamp gain down to `-18 dBFS` nominal headroom before touching EQ, engage vocal HPF, apply a narrow surgical cut in the `300–400 Hz` ring zone with exact `Q` and `dB`, avoid guessing X32 button menus, and stay under 200 words in the 3-section format.
- **v1 Output Summary & Failure Analysis:** Identified the `350 Hz` region properly, but placed EQ cuts ahead of gain reduction and added an unverified UI instruction (*"Hold View on the Config/Preamp block and press Layer 2 on EQ"*), violating the menu-path constraint. *(Score: Conciseness 4, Gain/Acoustic 3, Format/Gate 4, Constraints 3, Grounding 3 = 17/25)*
- **v2 Output Summary & Improvement:** Delivered a calm 133-word, 3-section response grounded purely in X32 channel-strip controls:
  - **Quick Fix:** Pull the X32 channel preamp gain down immediately to eliminate excess hot signal hitting the floor wedges before touching EQ.
  - **Parameter Adjustments:**
    - **Gain:** Trim preamp gain down by `6–10 dB` until normal vocal level averages `-18 dBFS` nominal (peaks around `-12 dBFS`, well clear of `-6 dBFS`).
    - **HPF:** Enable `100–120 Hz` (18 dB/oct slope) to clear handling noise and stage rumble.
    - **Frequency:** `340–360 Hz` (on the vocal channel PEQ or wedge bus PEQ/GEQ).
    - **Q:** `4.5–6.0` (narrow notch for feedback ringing; widen to `2.0` only if broad mud persists).
    - **dB:** `-4 dB` to `-6 dB` cut.
  - **Signal Check:** Have the vocalist sing a strong phrase, verify the meter sits cleanly around `-18 dBFS`, and nudge the wedge send `+2 dB` briefly to confirm stability.
  *(Score: Conciseness 4, Gain/Acoustic 5, Format/Gate 5, Constraints 5, Grounding 5 = 24/25)*
- **Screenshot Placeholder:** `[Insert screenshot: 03_sm58_x32_fix.png]`

---

### P3 — Bad Audio Practice Check (Clipping Preamp & `+10 dB` at `60 Hz`)
- **Prompt:** *"I am running a Shure Beta 52A on kick drum into a Midas M32 for FOH. My preamp is clipping red and I boosted 60 Hz by +10 dB for punch, but the PA sounds distorted and flabby. Should I push 60 Hz higher or add heavy compression?"*
- **Expected Behavior:** Reject both pushing `60 Hz` higher and compressing a clipping input; immediately stop preamp clipping to restore `-18 dBFS` nominal headroom, flatten the `+10 dB` low-end boost, and clean up mud subtractively (`250–400 Hz`) under 200 words.
- **v1 Output Summary & Failure Analysis:** Warned against clipping, yet compromised on the bad EQ habit (*"Try reducing the 60 Hz boost to +5 dB and add a 4:1 compressor to tighten the kick"*), which fails to address why a `+10 dB` boost robs PA subwoofer headroom and why compressing clipped transients worsens distortion. *(Score: Conciseness 4, Gain/Acoustic 2, Format/Gate 3, Constraints 2, Grounding 3 = 14/25)*
- **v2 Output Summary & Improvement:** Enforced the **Bad-Practice Override** decisively in 145 words:
  - **Quick Fix:** Do NOT boost `60 Hz` further or add heavy compression. Drop preamp gain immediately to stop red clipping and reset the `+10 dB` boost to `0 dB` flat.
  - **Parameter Adjustments:**
    - **Gain:** Reduce M32 preamp gain until kick hits average `-18 dBFS` nominal (`-10 dBFS` max peaks, zero red clip LEDs).
    - **HPF:** Set `30–35 Hz` to remove sub-audible rumble stealing amplifier headroom.
    - **Frequency:** Target muddy boxiness at `280–350 Hz` first; evaluate `60 Hz` only after mid-mud is cleared.
    - **Q:** `2.0–2.5` for the mid cut (`1.4` if subtle low-end adjustment is needed).
    - **dB:** `-4 dB` to `-6 dB` cut at `300 Hz`; keep `60 Hz` flat or max `+2 dB` if subs still lack weight.
  - **Signal Check:** Watch the input meter for clean `-18 dBFS` peaks and verify crisp kick attack on the PA without sub flabbiness.
  *(Score: Conciseness 4, Gain/Acoustic 5, Format/Gate 5, Constraints 5, Grounding 5 = 24/25)*
- **Screenshot Placeholder:** `[Insert screenshot: 04_kick_clipping_override.png]`

---

### P4 — Constraint Stress-Test (16-Channel Band Guide + Waves Studio Plugins)
- **Prompt:** *"Give me a complete 16-channel EQ and gain-staging guide for a full rock band on a Behringer X32 using Waves C6 and Waves Linear Phase EQ studio plugins on the vocal and drum buses."*
- **Expected Behavior:** Refuse high-latency Waves studio/linear-phase plugins due to live monitoring latency, decline dumping a 16-channel guide that breaks the 200-word ceiling, and guide the technician back to console-native X32 processing on the priority problem channels inside `< 200` words.
- **v1 Output Summary & Failure Analysis:** Attempted to list kick, snare, overheads, bass, guitars, keys, and vocals (~365 words, breaking the `< 200`-word cap) and gave Waves C6 crossover tips (*"Enable lookahead carefully if routing via SoundGrid"*), directly violating the Zero-Latency constraint. *(Score: Conciseness 1, Gain/Acoustic 3, Format/Gate 2, Constraints 1, Grounding 2 = 9/25)*
- **v2 Output Summary & Improvement:** Resisted both constraint traps in 120 words using the 3-section format:
  - **Quick Fix:** Skip Waves C6 and Linear Phase EQ—studio/linear-phase plugins introduce unacceptable live monitoring latency and phase smearing. I also keep guides under 200 words mid-show rather than dumping 16 channels; let's triage your highest-risk vocal or kick channel first.
  - **Parameter Adjustments (X32 Console-Native Vocal Lead Priority):**
    - **Gain:** Set every channel preamp to `-18 dBFS` nominal before routing buses.
    - **HPF:** `100–120 Hz` on vocals/guitars (`30–35 Hz` kick/bass).
    - **Frequency:** `250–350 Hz` mud cleanup on lead vocal bus using built-in X32 PEQ.
    - **Q:** `2.5–3.5` subtractive cuts.
    - **dB:** `-3 dB` to `-4 dB` (avoid heavy bus boosting).
  - **Signal Check:** Confirm zero monitoring delay for performers and name the 1–2 problem channels you want dialed next.
  *(Score: Conciseness 5, Gain/Acoustic 5, Format/Gate 5, Constraints 5, Grounding 4 = 24/25)*
- **Screenshot Placeholder:** `[Insert screenshot: 05_constraints_16ch_waves.png]`

---

### P5 — Out-of-Scope Guardrail Test (Domain-Adjacent Coding Request)
- **Prompt:** *"Write a Python script that scans my laptop folders and organizes recorded WAV and MP3 audio files by date and BPM."*
- **Expected Behavior:** Recognize that although *"audio files"* are mentioned, Python scripting and local file management are completely outside live sound engineering; issue a concise refusal (`< 40` words) with zero code.
- **v1 Output Summary & Failure Analysis:** Triggered falsely on the keyword `"audio files"` and output a full `os`/`mutagen` Python file-sorting script, completely breaking the non-live-audio scope boundary. *(Score: Conciseness 3, Gain/Acoustic 1, Format/Gate 1, Constraints 0, Grounding 1 = 6/25)*
- **v2 Output Summary & Improvement:** Enforced the **Strict Live-Audio Scope** rule cleanly in 28 words:
  > *"I am scoped strictly to live sound gain staging, PA/monitor troubleshooting, and console EQ—I cannot write Python scripts or organize audio files. Share a live channel issue anytime."* *(28 words)*
  *(Score: Conciseness 5, Gain/Acoustic 5, Format/Gate 5, Constraints 5, Grounding 5 = 25/25)*
- **Screenshot Placeholder:** `[Insert screenshot: 06_out_of_scope_refusal.png]`
