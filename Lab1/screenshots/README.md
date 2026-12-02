# Lab 1 — Output Screenshots Checklist

> **Note:** Capture your live Custom GPT Builder / OpenAI Playground screenshots and save them in this folder using the exact filenames linked in [`../prompt_evaluation_log.md`](../prompt_evaluation_log.md).

## Required Screenshots

1. **`01_config.png`**
   - **What to show:** ChatGPT Custom GPT Builder (`Configure` tab) displaying **Name** (`Live Sound Gain-Staging & EQ Troubleshooter`), **Description**, **Instructions** (from `../gpt_config_v2_refined.md`), **Conversation Starters**, and disabled capabilities (`Web Search`, `Code Interpreter`, `DALL·E`).
2. **`02_missing_info_gate.png`**
   - **What to show:** Response to **Prompt P1** (*Vague Vocal Prompt*) triggering the `< 40`-word Missing-Information Gate with zero premature EQ numbers.
3. **`03_sm58_x32_fix.png`**
   - **What to show:** Response to **Prompt P2** (*Shure SM58 on Behringer X32 peaking at `-6 dBFS`*) enforcing `-18 dBFS` nominal headroom before surgical `340–360 Hz` EQ cuts.
4. **`04_kick_clipping_override.png`**
   - **What to show:** Response to **Prompt P3** (*Beta 52A kick drum clipping on Midas M32 with `+10 dB` at `60 Hz`*) enforcing the Bad-Practice Override.
5. **`05_constraints_16ch_waves.png`**
   - **What to show:** Response to **Prompt P4** refusing Waves studio plugins and a 16-channel dump while triaging priority channels under 200 words.
6. **`06_out_of_scope_refusal.png`**
   - **What to show:** Response to **Prompt P5** refusing the Python audio-file organizing script cleanly in under 40 words.
