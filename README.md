# Agentic AI Labs — BDA403-6N (`24215201`)

**Course:** BDA403-6N – Agentic AI (*Introduction to AI Agents and Large Language Models*)  
**Programme:** B.Sc. (Data Science & AI) – VI Semester  
**Registration No.:** `24215201`  
**Institution:** School of Sciences, CHRIST (Deemed to be University), Delhi NCR Campus  
**Faculty:** Dr. Preety (`preety@christuniversity.in`)

---

## 1. Repository Structure

```text
Agentic AI/
├── .env.example                                # Safe Gemini API environment template
├── .gitattributes                              # LF line endings for text; binary handling for PNGs
├── .github/
│   └── workflows/
│       └── ci.yml                              # Offline CI checks for Lab 1 & Lab 2
├── .gitignore                                  # Root ignores (.env, .venv/, caches, checkpoints, OS files)
├── README.md                                   # Repository overview & setup guide
├── Lab1/                                       # Prompt engineering + Streamlit/Gemini chatbot
│   ├── app.py                                  # Thin Streamlit UI entrypoint
│   ├── persona_spec.json                       # Shared persona spec (used by Lab 1 & Lab 2)
│   ├── pytest.ini                              # Lab 1 test discovery config
│   ├── requirements.txt                        # streamlit, google-genai, python-dotenv, pytest
│   ├── .env.example
│   ├── .gitignore
│   ├── .streamlit/config.toml                  # Dark-first console Streamlit theme
│   ├── configs/
│   │   ├── gpt_config_v1.md                    # Baseline v1 instructions
│   │   └── gpt_config_v2_refined.md            # Refined v2_refined gated & guardrailed instructions
│   ├── src/
│   │   ├── __init__.py
│   │   ├── prompts.py                          # Runtime prompt builder (persona_spec.json + configs/*.md)
│   │   ├── gemini_client.py                    # google-genai wrapper + transient 503 retry/fallback
│   │   └── exporter.py                         # Timestamped markdown transcript exporter
│   ├── tests/
│   │   ├── __init__.py
│   │   └── test_lab1.py                        # 8 offline unit tests
│   ├── docs/
│   │   └── prompt_evaluation_log.md            # 5-scenario eval log (v1 58/125 vs. v2_refined 117/125)
│   ├── chat_exports/
│   │   └── chat_v2_refined_20261203_131326.md  # Live Gemini Streamlit test transcript
│   └── screenshots/
│       ├── README.md                           # Index of captured chatbot screenshots
│       └── 1.png ... 5.png                     # Prompt P1–P5 live run captures
├── Lab2/                                       # Gemini OpenAI-compatible SDK CLI & Colab notebook
│   ├── Lab2_OpenAI_Chat_Completions.ipynb      # Colab/Jupyter notebook (cleared cell outputs)
│   ├── README.md                               # Lab 2 architecture, CLI & test guide
│   ├── pytest.ini                              # Lab 2 test discovery config
│   ├── requirements.txt                        # openai, python-dotenv, pytest
│   ├── .env.example
│   ├── .gitignore
│   ├── sample_outputs/
│   │   └── demo_run_output.txt                 # Offline --mock demo transcript
│   ├── screenshots/
│   │   └── README.md                           # Lab 2 screenshot checklist
│   ├── src/
│   │   ├── __init__.py
│   │   ├── config.py                           # Gemini OpenAI-compatible client & env/Colab secret loader
│   │   ├── memory.py                           # Bounded ConversationMemory & JSON export/import
│   │   ├── assistant.py                        # ChatAssistant (single_turn, chat, retry backoff)
│   │   └── cli.py                              # CLI (--mode single|chat|demo) & MockOpenAIClient
│   └── tests/
│       └── test_assistant.py                   # 20 mocked unit & integration tests
└── LCA2/                                       # Tool-calling & Semantic Kernel agent notebook
    ├── .gitignore                              # Excludes LCA2/.env and local notebook artifacts
    └── LCA_Activity_2.ipynb                    # 6-activity Colab notebook (OpenAI function calling & Semantic Kernel)
```

| Folder / File | Description | Documentation |
| --- | --- | --- |
| [`Lab1/`](./Lab1/) | **Live Sound Gain-Staging & EQ Troubleshooter** — `v1`/`v2_refined` configs (`configs/`), `persona_spec.json`, modular Streamlit + Gemini (`google-genai`) chatbot (`app.py`, `src/`, `tests/`), 5-scenario eval log (`docs/`), exported chat logs (`chat_exports/`), and screenshots (`1.png`–`5.png`) | [`Lab1/README.md`](./Lab1/README.md) |
| [`Lab2/`](./Lab2/) | Python CLI & Google Colab integration using the **`openai` Python SDK** with **Google Gemini's OpenAI-compatible endpoint** (`gemini-4-hydrogen`), secure `GEMINI_API_KEY` loading, single/multi-turn modes, sliding-window `ConversationMemory`, retry/exception handling, and 20 mocked `pytest` tests | [`Lab2/README.md`](./Lab2/README.md) |
| [`LCA2/`](./LCA2/) | **Student Performance Tool-Calling Agent** ([`LCA_Activity_2.ipynb`](./LCA2/LCA_Activity_2.ipynb)) — 6-activity Google Colab notebook implementing Python function calling (`calculate_mean`, `identify_weakest_subject`, `calculate_percentage`), `semantic-kernel` (`StudentPerformancePlugin`), and batch/pandas evaluation over Groq's OpenAI-compatible endpoint (`openai/gpt-oss-120b`) | [`LCA2/LCA_Activity_2.ipynb`](./LCA2/LCA_Activity_2.ipynb) |
| [`.env.example`](./.env.example) | Safe environment variable template showing `GEMINI_API_KEY=your_key_here` and optional Lab 2 overrides | — |
| [`.gitignore`](./.gitignore) | Root Git ignore rules (complemented by [`Lab1/.gitignore`](./Lab1/.gitignore), [`Lab2/.gitignore`](./Lab2/.gitignore), and [`LCA2/.gitignore`](./LCA2/.gitignore)) excluding `.env`, `.venv/`, caches, checkpoints, and OS artifacts | — |
| [`.gitattributes`](./.gitattributes) | Normalizes text line endings to LF and marks screenshot images as binary | — |
| [`.github/workflows/ci.yml`](./.github/workflows/ci.yml) | GitHub Actions workflow running offline unit tests for `Lab1` and `Lab2` (plus Lab 2 `--mock` CLI and cleared-output notebook verification) on push/PR | — |

---

## 2. Course Outcomes Alignment

- **CO1:** Understand fundamental concepts of AI agents and LLMs — distinguishing stateless single-turn completions from stateful conversational agents with memory, missing-information gates, guardrails, and tool/function calling.
- **CO2:** Implement agent integration across both Google's `google-genai` SDK (`Lab1`) and OpenAI-compatible `OpenAI(base_url=...)` / `semantic-kernel` pipelines (`Lab2` with Gemini, `LCA2` with Groq), with resilient retry and exception handling.
- **CO5:** Apply systematic prompt engineering (`v1 -> v2_refined`), 25-point rubric evaluation, and automated offline verification to validate assistant reliability.

---

## 3. Quickstart Setup

### Lab 1 — Streamlit + Gemini Chatbot
```bash
git clone https://github.com/abenvargheese07/Agentic-AI-6BDA--24215201.git
cd Agentic-AI-6BDA--24215201/Lab1

python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

pytest -v                    # 8 offline unit tests (no API key required)
cp .env.example .env         # skip if .env already exists; set GEMINI_API_KEY
streamlit run app.py
```
See [`Lab1/README.md`](./Lab1/README.md) for the full folder breakdown and evaluation details.

### Lab 2 — Gemini via OpenAI-Compatible Python SDK & Colab
```bash
cd Agentic-AI-6BDA--24215201/Lab2

python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Offline automated verification (no API key or quota needed)
pytest -v
python -m src.cli --mode demo --mock

# Configure GEMINI_API_KEY safely in Lab2/.env (NEVER commit .env)
cp .env.example .env         # or edit existing .env and set GEMINI_API_KEY=your_key_here

# Run live Chat Completions CLI
python -m src.cli --mode demo
python -m src.cli --mode chat
```
**Google Colab (`Lab2`):** Open [`Lab2/Lab2_OpenAI_Chat_Completions.ipynb`](./Lab2/Lab2_OpenAI_Chat_Completions.ipynb), add `GEMINI_API_KEY` under **Secrets** (enable **Notebook access**), and run cells top-to-bottom.

### LCA2 — Tool-Calling & Semantic Kernel Agent Notebook
1. Open [`LCA2/LCA_Activity_2.ipynb`](./LCA2/LCA_Activity_2.ipynb) in Google Colab.
2. Open **Secrets (key icon)** in the left sidebar, add `GroqAPIKey`, and enable **Notebook access**.
3. Run Activities 1–6 top-to-bottom to exercise OpenAI-compatible chat completions, tool/function calling, and `semantic-kernel` plugin invocation (`StudentPerformancePlugin`).

---

## 4. Security & Credential Hygiene Checklist

- [x] `.env` and `.env.*` are excluded across root [`.gitignore`](./.gitignore), [`Lab1/.gitignore`](./Lab1/.gitignore), [`Lab2/.gitignore`](./Lab2/.gitignore), and [`LCA2/.gitignore`](./LCA2/.gitignore) (only `.env.example` templates are tracked).
- [x] `.venv/`, `__pycache__/`, `.pytest_cache/`, `.ipynb_checkpoints/`, and `.DS_Store` are ignored across repository `.gitignore` files.
- [x] No API keys, tokens, or passwords appear in source files, notebooks, or commit history, and no runtime output prints secret keys.
- [x] [`Lab2/Lab2_OpenAI_Chat_Completions.ipynb`](./Lab2/Lab2_OpenAI_Chat_Completions.ipynb) reads `GEMINI_API_KEY` via `google.colab.userdata` (with local env fallback) and keeps cell outputs cleared (enforced by CI); [`LCA2/LCA_Activity_2.ipynb`](./LCA2/LCA_Activity_2.ipynb) reads `GroqAPIKey` via `google.colab.userdata`.

---

## 5. GitHub Submission & Collaborator Instructions

Before submitting the repository link on Google Classroom:
1. Verify captured chatbot screenshots (`Lab1/screenshots/1.png`–`5.png`) and capture/commit live Python/Colab execution screenshots (`Lab2/screenshots/`).
2. Confirm GitHub Actions [`Offline Lab Verification`](./.github/workflows/ci.yml) passes for both `Lab1` and `Lab2`.
3. Push your repository to `origin/main` (`https://github.com/abenvargheese07/Agentic-AI-6BDA--24215201`).
4. Invite faculty collaborator **`preety@christuniversity.in`** under **Repository Settings -> Collaborators -> Add people**.
5. Submit your GitHub repository URL in the Google Classroom assignment.

---

## 6. Learning Outcomes

- Designed, tested, and iteratively refined a domain-specific assistant persona (**Live Sound Gain-Staging & EQ Troubleshooter**, improving rubric score from **58/125 in `v1`** to **117/125 (`93.6%`) in `v2_refined`** on the live Gemini Streamlit export), verified with 8 offline unit tests in `Lab1`.
- Built a modular Python wrapper around Gemini's OpenAI-compatible Chat Completions endpoint (`gemini-4-hydrogen`) using the `openai` SDK, featuring bounded sliding-window memory, token usage tracking, JSON transcript export, and exponential-backoff error handling, verified through 20 mocked `pytest` tests and an offline `--mock` CLI demo in `Lab2`.
- Built a tool-calling AI agent in `LCA2` using Python function schemas and Microsoft Semantic Kernel (`StudentPerformancePlugin`) to ground numerical analysis in real function outputs rather than model guesses.

---

## 7. Responsible AI-Use Declaration

AI coding and drafting tools were used to assist in structuring the modular Python packages, scaffolding test cases, and refining documentation. Every prompt design decision, live-sound engineering constraint, evaluation score, tool-calling implementation, and reflection has been reviewed, executed, and verified for academic integrity under BDA403-6N course guidelines.
