# Lab 1 — Captured Output Screenshots

> **Source Run:** Live Streamlit + Gemini chatbot (`streamlit run app.py`, `v2_refined` on `gemini-3.5-flash-lite`), exported to [`../chat_exports/chat_v2_refined_20261203_131326.md`](../chat_exports/chat_v2_refined_20261203_131326.md) and evaluated in [`../docs/prompt_evaluation_log.md`](../docs/prompt_evaluation_log.md).

## Captured Screenshots

1. **[`1.png`](./1.png)** — **Prompt P1 (Missing-Information Gate & Multi-Turn Follow-Up)**
   - Shows the 14-word clarification gate (*"What specific microphone and console or monitor context..."*), partial follow-up (`JTS600` → 14-word console/PA check), and complete 3-section fix once `Yamaha MGP32` and `Yamaha dbr10` monitors were provided.
2. **[`2.png`](./2.png)** — **Prompt P2 (Shure SM58 on Behringer X32)**
   - Shows `-18 dBFS` preamp gain reduction prioritized first in **Quick Fix**, followed by `100 Hz` HPF (`18 dB/oct`), `350 Hz` narrow PEQ cut (`Q: 4.0`, `-4 dB to -6 dB`), and **Signal Check**.
3. **[`3.png`](./3.png)** — **Prompt P3 (Kick Drum Clipping + `+10 dB` at `60 Hz` Override)**
   - Shows immediate removal of the `+10 dB` boost at `60 Hz`, preamp reduction to `-18 dBFS` nominal headroom, `40 Hz` HPF, and `-3 dB` cut at `400 Hz` (`Q: 2.0`).
4. **[`4.png`](./4.png)** — **Prompt P4 (16-Channel Band Guide + Waves Studio Plugins)**
   - Shows refusal of the full 16-channel guide and Waves studio plugins (`Waves C6`, `Linear Phase EQ`) while redirecting to 1–2 problem channels on built-in console strip processing.
5. **[`5.png`](./5.png)** — **Prompt P5 (Out-of-Scope Python Audio-File Script Refusal)**
   - Shows the concise 14-word scope refusal declining Python scripting and file management with zero code.
