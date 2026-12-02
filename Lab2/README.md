# Lab 2: OpenAI API Integration with Python for Chat Completions

**Course:** BDA403-6N – Agentic AI (B.Sc. Data Science & AI, VI Semester)
**Campus:** School of Sciences, CHRIST (Deemed to be University), Delhi NCR Campus
**Persona Used:** **Live Sound Gain-Staging & EQ Troubleshooter v2** (loaded directly from [`../Lab1/persona_spec.json`](../Lab1/persona_spec.json))

---

## 1. Objectives

1. Integrate the official `openai` Python SDK (`OpenAI().chat.completions.create`) into a modular Python application and Google Colab notebook.
2. Manage API credentials securely using **Google Colab Secrets** (`google.colab.userdata`) or **`.env` environment variables** (never committed to Git).
3. Implement both **single-turn** (stateless) and **multi-turn** (stateful soundcheck session) Chat Completions.
4. Build a bounded **conversational memory** layer with a pinned system prompt, sliding-window turn retention, token tracking, and JSON transcript export/import.
5. Implement resilient **exception handling** (`AuthenticationError`, `RateLimitError` exponential backoff, `BadRequestError`, `APITimeoutError`, `APIConnectionError`, `APIStatusError`).

---

## 2. Architecture & Folder Structure

```text
Lab2/
├── Lab2_OpenAI_Chat_Completions.ipynb   # Interactive Google Colab / Jupyter notebook
├── README.md                            # Lab 2 documentation, reflection & viva prep
├── requirements.txt                     # Python dependencies (openai, python-dotenv, pytest)
├── sample_outputs/
│   └── demo_run_output.txt              # Captured offline --mock verification transcript
├── screenshots/
│   └── README.md                        # Checklist of live execution screenshots
├── src/
│   ├── __init__.py                      # Package exports
│   ├── config.py                        # Colab Secrets + .env loader, presets & key masking
│   ├── memory.py                        # Sliding-window ConversationMemory & JSON export
│   ├── assistant.py                     # ChatAssistant (single_turn, chat, retry/exceptions)
│   └── cli.py                           # CLI (--mode single|chat|demo) & MockOpenAIClient
└── tests/
    └── test_assistant.py                # Automated pytest suite (config, memory, errors, CLI)
```

---

## 3. Secure Credential Setup

> **Never commit `.env` or paste raw API keys into Python files or notebooks.**

### Option A — Local `.env` File
```bash
# From the repository root (Agentic-AI-6BDA--24215201/)
cp .env.example .env
# Edit .env and set NVIDIA_API_KEY / OPENAI_API_KEY (or use Groq / Gemini / Ollama)
```

Supported providers via `OPENAI_PROVIDER` in `.env`:
- `nvidia` (configured default): `nvidia/nemotron-3.5-bolt-e4b` at `https://integrate.api.nvidia.com/v1` (via `NVIDIA_API_KEY` or `OPENAI_API_KEY`)
- `openai`: `gpt-4o-mini` at `https://api.openai.com/v1`
- `groq` (free tier): `llama-3.3-70b-versatile` at `https://api.groq.com/openai/v1`
- `gemini` (free tier): `gemini-2.0-flash` at `https://generativelanguage.googleapis.com/v1beta/openai/`
- `ollama` (local): `llama3.2` at `http://localhost:11434/v1` (no API key needed)

### Option B — Google Colab Secrets
1. Open [`Lab2_OpenAI_Chat_Completions.ipynb`](./Lab2_OpenAI_Chat_Completions.ipynb) in Google Colab.
2. Click the **Key icon (Secrets)** in the left sidebar.
3. Add `NVIDIA_API_KEY` or `OPENAI_API_KEY` (and optionally `OPENAI_PROVIDER`, `OPENAI_BASE_URL`, `OPENAI_MODEL`).
4. Toggle **Notebook access** ON and run all cells top-to-bottom.

---

## 4. Execution Procedure (Local Python)

```bash
# 1. Create and activate a Python 3.10–3.13 virtual environment at repo root
cd Agentic-AI-6BDA--24215201
python3.13 -m venv .venv
source .venv/bin/activate
pip install -r Lab2/requirements.txt

# 2. Run automated unit & integration tests (offline, no key required)
cd Lab2
pytest -v

# 3. Run offline scripted demo (--mock) to inspect single-turn, multi-turn & error handling
python -m src.cli --mode demo --mock

# 4. Run against your live API key (after configuring .env)
python -m src.cli --mode demo
python -m src.cli --mode single --prompt "Lead vocal on Shure SM58 into Behringer X32 peaking at -6 dBFS with 350 Hz wedge ringing."
python -m src.cli --mode chat
```

Interactive `/chat` commands: `/help`, `/history`, `/stats`, `/reset`, `/save <path>`, `/exit`.

---

## 5. Test Query Matrix & Verified Results

| Test Case | Mode | Purpose | Verified Outcome |
| --- | --- | --- | --- |
| Vague vocal feedback (`P1`) | Single-turn | Missing-Information Gate | Asks only for mic & console/PA context in `<40` words without premature EQ |
| Shure SM58 + Behringer X32 (`P2`) | Single-turn | Stateless console triage | Pulls preamp to `-18 dBFS` before cutting `350 Hz` in `<200` words |
| Beta 52A Kick Clipping -> HPF/EQ -> Signal Check | Multi-turn (3 turns) | Contextual soundcheck recall | Turn 2 & Turn 3 follow up on Turn 1's M32 kick-channel gain reset |
| Sliding-window overflow (`max_turns=2`) | Unit test | Context budget control | Retains pinned `system` prompt at index 0 + latest 2 exchanges |
| Empty prompt / `401` / `429` / `400` / Timeout | Unit & CLI tests | Resilience & memory safety | Retries `429` with backoff; wraps errors cleanly; never corrupts memory |

See [`sample_outputs/demo_run_output.txt`](./sample_outputs/demo_run_output.txt) for the `--mock` verification transcript.

---

## 6. Portfolio Extension Beyond the Brief

- **Cross-Lab Persona Loader:** `assistant.py` loads `Lab1/persona_spec.json` (`v2`) automatically so prompt engineering in Lab 1 directly drives the Python runtime in Lab 2.
- **Multi-Provider Support:** Works seamlessly with NVIDIA Build, OpenAI, Groq, Google Gemini (OpenAI-compatible endpoint), and local Ollama via `OPENAI_PROVIDER`.
- **Deterministic Retry & Test Suite:** Includes 16 automated `pytest` tests verifying configuration, sliding-window memory, transcript JSON persistence, and all OpenAI SDK exception subclasses.

---

## 7. Reflection (~150 Words)

While integrating the Live Sound Gain-Staging & EQ Troubleshooter into the OpenAI Python API for Lab 2, two practical failures stood out. First, appending a user message to `ConversationMemory` before `chat.completions.create()` succeeded left broken soundcheck turns in history whenever an API request failed. Second, sending unbounded chat history steadily inflated prompt tokens and weakened adherence to the strict `< 200`-word mid-show output limit. To fix both issues, I refactored `ChatAssistant.chat()` to send a prospective message list first and commit turns to memory only after a valid response returns, alongside a sliding-window trimmer that keeps the `system` persona pinned at index `0` (`temperature = 0.2`). I also added explicit handlers for `AuthenticationError`, `RateLimitError` (with exponential backoff), `BadRequestError`, and timeouts, verified via `pytest`. Next, I would connect live console/RTA tool calls using OpenAI function calling (Unit 2).

---

## 8. Learning Outcomes & Viva Quick Notes

- **Stateless API, Stateful App:** Chat Completions has no server-side memory; multi-turn soundcheck context is maintained by sending prior `messages` on every call.
- **Exception Hierarchy:** Catch `APITimeoutError` before `APIConnectionError`, and specific `APIStatusError` subclasses (`AuthenticationError`, `RateLimitError`, `BadRequestError`) before generic `APIStatusError`.
- **Security Hygiene:** Use `mask_api_key()` in logs, Colab Secrets in notebooks, and `.env` + `.gitignore` locally.

---

## 9. Responsible AI-Use Declaration

I used AI coding assistance to structure the modular Python wrapper, scaffold unit test cases, and format documentation. All live-sound domain rules, persona configuration loading, credential safety checks, and verification runs were reviewed and validated for BDA403-6N coursework compliance.
