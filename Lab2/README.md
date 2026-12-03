# Lab 2: Gemini API Integration via OpenAI-Compatible Python SDK

**Course:** BDA403-6N – Agentic AI (B.Sc. Data Science & AI, VI Semester)  
**Campus:** School of Sciences, CHRIST (Deemed to be University), Delhi NCR Campus  
**Persona Used:** **Live Sound Gain-Staging & EQ Troubleshooter v2** (loaded from [`../Lab1/persona_spec.json`](../Lab1/persona_spec.json) with an embedded fallback)

---

## API Provider

This project uses the official **`openai` Python SDK** (`openai.OpenAI`) pointed at **Google's Gemini API** via Gemini's **OpenAI-compatible endpoint**:

- **Endpoint (`GEMINI_BASE_URL`):** `https://generativelanguage.googleapis.com/v1beta/openai/`
- **Model (`GEMINI_MODEL`):** `gemini-4-hydrogen` (from the Python example in [Google's Gemini OpenAI Compatibility documentation](https://ai.google.dev/gemini-api/docs/openai))
- **Client Setup:** Defined in `src/config.py` using `GEMINI_BASE_URL` and `GEMINI_MODEL` constants and `create_openai_client()`

### Setting Up `GEMINI_API_KEY`

1. Obtain a Gemini API key from [Google AI Studio](https://aistudio.google.com/apikey).
2. **Local Python / CLI:** Paste your key into `.env` (`GEMINI_API_KEY=your_key_here` — you can also copy `.env.example` to `.env`), or export `GEMINI_API_KEY` in your shell. `.env` is excluded by `.gitignore` and never printed or committed.
3. **Google Colab Notebook:** Open `Lab2_OpenAI_Chat_Completions.ipynb` in Colab, click the **Key icon (Secrets)** in the left sidebar, add `GEMINI_API_KEY`, and enable **Notebook access**. The notebook checks `userdata.get("GEMINI_API_KEY")` first and falls back to environment variables / `.env` when run outside Colab.

### Quick Run Commands

- **Install dependencies:**
  ```bash
  python3 -m venv .venv
  source .venv/bin/activate
  pip install -r requirements.txt
  ```
- **Run the CLI:**
  ```bash
  python -m src.cli --mode demo --mock        # Offline mock mode (no API key needed)
  python -m src.cli --mode demo               # Live Gemini demo
  python -m src.cli --mode single --prompt "Lead vocal on Shure SM58 into Behringer X32 peaking at -6 dBFS with 350 Hz wedge ringing."
  python -m src.cli --mode chat               # Interactive multi-turn chat REPL
  ```
- **Run the notebook:**
  Open `Lab2_OpenAI_Chat_Completions.ipynb` in Google Colab (with `GEMINI_API_KEY` in Secrets) or locally in Jupyter (`jupyter notebook Lab2_OpenAI_Chat_Completions.ipynb`) and run cells top-to-bottom.
- **Run the test suite (offline, mocked client, zero quota used):**
  ```bash
  pytest -v
  ```

---

## 1. Objectives

1. Integrate the official `openai` Python SDK (`OpenAI(base_url=...).chat.completions.create`) with Google's Gemini API in both a modular CLI application and a Google Colab notebook.
2. Manage `GEMINI_API_KEY` securely using **`.env` / `python-dotenv`** locally and **Google Colab Secrets** (`google.colab.userdata`) in Colab, without ever hardcoding or printing keys.
3. Implement **single-turn** (stateless) and **multi-turn** (stateful soundcheck session) Chat Completions.
4. Maintain bounded **conversational memory** (`ConversationMemory`) with a pinned system prompt, sliding-window turn limit (`max_turns`), token tracking, and JSON transcript export/import.
5. Handle API failures gracefully (`AuthenticationError`, `PermissionDeniedError`, `BadRequestError`, `RateLimitError` with exponential backoff, `APITimeoutError`, `APIConnectionError`, `APIStatusError`, and `APIError`) with friendly user-facing messages.

---

## 2. Architecture & Folder Structure

```text
Lab2/
├── .env                                 # Local secret storage (ignored by Git; contains GEMINI_API_KEY=)
├── .env.example                         # Safe template showing GEMINI_API_KEY=your_key_here
├── .gitignore                           # Excludes .env, .venv/, __pycache__/, .pytest_cache/, .ipynb_checkpoints/
├── Lab2_OpenAI_Chat_Completions.ipynb   # Google Colab / Jupyter notebook (Colab Secrets + env fallback)
├── README.md                            # Project documentation, setup & usage guide
├── pytest.ini                           # Pytest discovery and Python path configuration
├── requirements.txt                     # Python dependencies (openai, python-dotenv, pytest)
├── sample_outputs/
│   └── demo_run_output.txt              # Captured offline --mock verification transcript
├── screenshots/
│   └── README.md                        # Checklist of execution screenshots
├── src/
│   ├── __init__.py                      # Package exports
│   ├── config.py                        # GEMINI_BASE_URL, GEMINI_MODEL, .env/Colab loader & OpenAI client factory
│   ├── memory.py                        # Sliding-window ConversationMemory & JSON export/import
│   ├── assistant.py                     # ChatAssistant (single_turn, chat, retry backoff & error mapping)
│   └── cli.py                           # CLI (--mode single|chat|demo) & MockOpenAIClient
└── tests/
    └── test_assistant.py                # Automated pytest suite using mocked OpenAI clients
```

---

## 3. Execution Procedure & Interactive Commands

```bash
# 1. Create and activate a virtual environment inside Lab2/
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 2. Run automated unit & integration tests (all API calls are mocked)
pytest -v

# 3. Run offline scripted demo (--mock) to inspect single-turn, multi-turn & error handling
python -m src.cli --mode demo --mock

# 4. Run against Gemini after adding your key to .env (or exporting GEMINI_API_KEY)
python -m src.cli --mode demo
python -m src.cli --mode single --prompt "Lead vocal on Shure SM58 into Behringer X32 peaking at -6 dBFS with 350 Hz wedge ringing."
python -m src.cli --mode chat
```

Interactive `--mode chat` REPL commands: `/help`, `/history`, `/stats`, `/reset`, `/save <path>`, `/exit`.

---

## 4. Test Query Matrix & Verified Behavior

| Test Case | Mode | Purpose | Verified Outcome |
| --- | --- | --- | --- |
| Vague vocal feedback (`P1`) | Single-turn | Missing-Information Gate | Asks only for mic & console/PA context in `<40` words without premature EQ |
| Shure SM58 + Behringer X32 (`P2`) | Single-turn | Stateless console triage | Pulls preamp to `-18 dBFS` before cutting `350 Hz` in `<200` words |
| Beta 52A Kick Clipping -> HPF/EQ -> Signal Check | Multi-turn (3 turns) | Contextual soundcheck recall | Turn 2 & Turn 3 follow up on Turn 1's M32 kick-channel gain reset |
| Sliding-window overflow (`max_turns=2`) | Unit test | Context budget control | Retains pinned `system` prompt at index 0 + latest `max_turns` exchanges |
| Empty prompt / invalid key / `429` / timeout / `500` | Unit & CLI tests | Resilience & memory safety | Retries `429` and connection errors with backoff; wraps errors cleanly; never corrupts memory |

See [`sample_outputs/demo_run_output.txt`](./sample_outputs/demo_run_output.txt) for the `--mock` verification transcript.

---

## 5. Reflection & Learning Outcomes

### Reflection
While integrating the Live Sound Gain-Staging & EQ Troubleshooter with Google's Gemini API via the `openai` Python SDK, two practical edge cases stood out. First, appending a user message to `ConversationMemory` before `chat.completions.create()` succeeded left broken soundcheck turns in history whenever an API request failed. Second, sending unbounded chat history inflated prompt tokens and diluted adherence to the `< 200`-word live-sound output budget. Refactoring `ChatAssistant.chat()` to send a prospective message list first and commit turns only after a valid response returns—paired with a sliding-window trimmer that keeps the `system` persona pinned at index `0`—resolved both issues. Mapping OpenAI SDK exceptions (invalid `GEMINI_API_KEY`, rate limits with exponential backoff, network/timeout errors, and general API errors) into clear messages ensures predictable behavior under failure conditions.

### Learning Outcomes
- **OpenAI SDK Portability:** Switching from OpenAI to Gemini required only pointing `OpenAI(base_url=GEMINI_BASE_URL)` at Gemini's compatibility endpoint and selecting `gemini-4-hydrogen`.
- **Stateless API, Stateful App:** Multi-turn context is maintained client-side by replaying the bounded `messages` list on each request.
- **Security Hygiene:** `GEMINI_API_KEY` is loaded from `.env` or Colab Secrets, excluded via `.gitignore`, and never hardcoded or printed.
