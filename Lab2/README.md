# Lab 2: OpenAI API Integration with Python for Chat Completions

**Course:** BDA403-6N – Agentic AI (B.Sc. Data Science & AI, VI Semester)
**Campus:** School of Sciences, CHRIST (Deemed to be University), Delhi NCR Campus
**Persona Used:** **DataMentor AI v2** (loaded directly from [`../Lab1/persona_spec.json`](../Lab1/persona_spec.json))

---

## 1. Objectives

1. Integrate the official `openai` Python SDK (`OpenAI().chat.completions.create`) into a clean, modular Python application and Google Colab notebook.
2. Manage API credentials securely using **Google Colab Secrets** (`google.colab.userdata`) or **`.env` environment variables** (never committed to Git).
3. Implement both **single-turn** (stateless) and **multi-turn** (stateful) conversations.
4. Build a bounded **conversational memory** layer with a pinned system prompt, sliding-window turn retention, token tracking, and JSON transcript export/import.
5. Implement production-grade **exception handling** (`AuthenticationError`, `RateLimitError` exponential backoff, `BadRequestError`, `APITimeoutError`, `APIConnectionError`, `APIStatusError`).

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
# From the repository root (Agentic-AI-Labs/)
cp .env.example .env
# Edit .env and set OPENAI_API_KEY (or use Groq / Gemini / Ollama free tiers)
```

Supported providers via `OPENAI_PROVIDER` in `.env`:
- `nvidia` (configured default): `nvidia/nemotron-3.5-bolt-e4b` at `https://integrate.api.nvidia.com/v1` (via `NVIDIA_API_KEY` or `OPENAI_API_KEY`; also supports `nvidia/nemotron-3.5-lightning-30b-a3b`)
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
cd Agentic-AI-Labs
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
python -m src.cli --mode single --prompt "Explain bias-variance tradeoff in Random Forests."
python -m src.cli --mode chat
```

Interactive `/chat` commands: `/help`, `/history`, `/stats`, `/reset`, `/save <path>`, `/exit`.

---

## 5. Test Query Matrix & Verified Results

| Test Case | Mode | Purpose | Verified Outcome |
| --- | --- | --- | --- |
| Conceptual ML query (`P1`) | Single-turn | Stateless completion using `Lab1` v2 persona | Returns 5-section response without mutating `ConversationMemory` |
| Ambiguous 98% accuracy (`P5`) | Single-turn | Context-checking behavior | Flags class imbalance and asks clarifying questions |
| Data leakage -> Pipeline -> Viva quiz | Multi-turn (3 turns) | Contextual recall across turns | Turn 2 & Turn 3 reference Turn 1's scaling bug; token stats accumulate |
| Sliding-window overflow (`max_turns=2`) | Unit test | Context budget control | Retains pinned `system` prompt at index 0 + latest 2 exchanges |
| Empty prompt / `401` / `429` / `400` / Timeout | Unit & CLI tests | Resilience & memory safety | Retries `429` with backoff; wraps errors cleanly; never corrupts memory |

See [`sample_outputs/demo_run_output.txt`](./sample_outputs/demo_run_output.txt) for the `--mock` verification transcript and [`sample_outputs/live_nvidia_demo_output.txt`](./sample_outputs/live_nvidia_demo_output.txt) for the live NVIDIA Build run.

---

## 6. Portfolio Extension Beyond the Brief

- **Cross-Lab Persona Loader:** `assistant.py` loads `Lab1/persona_spec.json` (`v2`) automatically so prompt engineering in Lab 1 directly drives the Python runtime in Lab 2.
- **Multi-Provider Support:** Works seamlessly with OpenAI, Groq, Google Gemini (OpenAI-compatible endpoint), and local Ollama via `OPENAI_PROVIDER`.
- **Deterministic Retry & Test Suite:** Includes 13+ automated `pytest` tests verifying configuration, sliding-window memory, transcript JSON persistence, and all OpenAI SDK exception subclasses.

---

## 7. Reflection (~150 Words)

While building the Lab 2 Python assistant, two early design bugs emerged. First, appending the user prompt to `ConversationMemory` before calling `chat.completions.create` corrupted conversation history whenever an API request failed, leaving unanswered `user` turns in the message list. Second, sending unbounded history steadily inflated `prompt_tokens` and risked overflowing context limits during long viva practice sessions. To fix both issues, I refactored `ChatAssistant.chat()` to build a prospective message payload first and commit turns to memory only after a valid completion returns, while adding a sliding-window trimmer in `ConversationMemory` that keeps the `system` prompt pinned at index `0`. I also added explicit handlers for `AuthenticationError`, `RateLimitError` (with exponential backoff), `BadRequestError`, and network timeouts, verified via `pytest`. Next, I would integrate token-aware conversation summarization and OpenAI function calling (Unit 2).

---

## 8. Learning Outcomes & Viva Quick Notes

- **Stateless API, Stateful App:** Chat Completions has no server-side memory; multi-turn context is maintained by sending prior `messages` on every call.
- **Exception Hierarchy:** Catch `APITimeoutError` before `APIConnectionError`, and specific `APIStatusError` subclasses (`AuthenticationError`, `RateLimitError`, `BadRequestError`) before generic `APIStatusError`.
- **Security Hygiene:** Use `mask_api_key()` in logs, Colab Secrets in notebooks, and `.env` + `.gitignore` locally.

---

## 9. Responsible AI-Use Declaration

I used AI coding assistance to scaffold the modular package layout, generate unit test boilerplate, and refine documentation. All architecture decisions, credential safety guards, memory-trimming logic, and verification runs were reviewed and validated for BDA403-6N coursework requirements.
