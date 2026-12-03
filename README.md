# Agentic AI Labs — BDA403-6N (`24215201`)

**Course:** BDA403-6N – Agentic AI (*Introduction to AI Agents and Large Language Models*)  
**Programme:** B.Sc. (Data Science & AI) – VI Semester  
**Registration No.:** `24215201`  
**Institution:** School of Sciences, CHRIST (Deemed to be University), Delhi NCR Campus  
**Faculty:** Dr. Preety (`preety@christuniversity.in`)

---

## 1. Repository Structure

| Folder / File | Description | Documentation |
| --- | --- | --- |
| [`Lab1/`](./Lab1/) | **Live Sound Gain-Staging & EQ Troubleshooter** — `v1`/`v2_refined` configs (`configs/`), `persona_spec.json`, modular Streamlit + Gemini (`google-genai`) chatbot (`app.py`, `src/`, `tests/`), 5-scenario eval log (`docs/`), exported chat logs (`chat_exports/`), and screenshots (`1.png`–`5.png`) | [`Lab1/README.md`](./Lab1/README.md) |
| [`Lab2/`](./Lab2/) | Python & Google Colab integration using the **`openai` Python SDK** with **Google Gemini's OpenAI-compatible endpoint** (`gemini-4-hydrogen`), secure `GEMINI_API_KEY` loading, single/multi-turn modes, sliding-window `ConversationMemory`, retry/exception handling, CLI, and mocked `pytest` suite | [`Lab2/README.md`](./Lab2/README.md) |
| [`.env.example`](./.env.example) | Safe environment variable template showing `GEMINI_API_KEY=your_key_here` | — |
| [`.gitignore`](./.gitignore) | Root Git ignore rules (plus lab-level `Lab1/.gitignore` and `Lab2/.gitignore`) excluding `.env`, `.venv/`, caches, checkpoints, and OS artifacts | — |
| [`.gitattributes`](./.gitattributes) | Normalizes text line endings to LF and marks screenshot images as binary | — |
| [`.github/workflows/ci.yml`](./.github/workflows/ci.yml) | GitHub Actions workflow running offline unit tests for `Lab1` and `Lab2` on push/PR | — |

---

## 2. Course Outcomes Alignment

- **CO1:** Understand fundamental concepts of AI agents and LLMs — distinguishing stateless single-turn completions from stateful conversational agents with memory, missing-information gates, and guardrails.
- **CO2:** Implement agent integration using the `openai` Python SDK (`OpenAI(base_url=...).chat.completions.create`) pointed at Google Gemini's OpenAI-compatible endpoint, with resilient retry and exception handling.
- **CO5:** Apply systematic prompt engineering (`v1 -> v2`), 25-point rubric evaluation, and automated offline verification to validate assistant reliability.

---

## 3. Quickstart Setup

### Lab 2 — Gemini via OpenAI-Compatible Python SDK
```bash
git clone https://github.com/abenvargheese07/Agentic-AI-6BDA--24215201.git
cd Agentic-AI-6BDA--24215201/Lab2

# 1. Create virtual environment and install dependencies
python3.13 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 2. Run offline automated verification (no API key or quota needed)
pytest -v
python -m src.cli --mode demo --mock

# 3. Configure GEMINI_API_KEY safely in Lab2/.env (NEVER commit .env)
cp .env.example .env   # or edit the existing .env and set GEMINI_API_KEY=your_key_here

# 4. Run live Chat Completions CLI
python -m src.cli --mode demo
python -m src.cli --mode chat
```

### Lab 2 — Google Colab Notebook
1. Open [`Lab2/Lab2_OpenAI_Chat_Completions.ipynb`](./Lab2/Lab2_OpenAI_Chat_Completions.ipynb) in Google Colab.
2. Open **Secrets (key icon)** in the left sidebar, add `GEMINI_API_KEY`, and enable **Notebook access**.
3. Run all cells top-to-bottom (`userdata.get("GEMINI_API_KEY")` is used in Colab with environment/local `.env` fallback).

### Lab 1 — Streamlit + Gemini Chatbot
See [`Lab1/README.md`](./Lab1/README.md) for setup, offline `unittest`/`pytest` checks, and `streamlit run app.py`.

---

## 4. Security & Credential Hygiene Checklist

- [x] `.env` and `.env.*` are excluded across root [`.gitignore`](./.gitignore), [`Lab1/.gitignore`](./Lab1/.gitignore), and [`Lab2/.gitignore`](./Lab2/.gitignore) (only `.env.example` templates are tracked).
- [x] `.venv/`, `__pycache__/`, `.pytest_cache/`, `.ipynb_checkpoints/`, and `.DS_Store` are ignored across all `.gitignore` files.
- [x] No API keys, tokens, or passwords appear in source files, notebooks, or commit history, and no runtime output prints `GEMINI_API_KEY`.
- [x] Google Colab notebook reads `GEMINI_API_KEY` via `google.colab.userdata` with environment fallback, and all saved cell outputs are cleared.

---

## 5. GitHub Submission & Collaborator Instructions

Before submitting the repository link on Google Classroom:
1. Verify captured chatbot screenshots (`Lab1/screenshots/1.png`–`5.png`) and capture/commit live Python/Colab execution screenshots (`Lab2/screenshots/`).
2. Push your repository to `origin/main` (`https://github.com/abenvargheese07/Agentic-AI-6BDA--24215201`).
3. Invite faculty collaborator **`preety@christuniversity.in`** under **Repository Settings -> Collaborators -> Add people**.
4. Submit your GitHub repository URL in the Google Classroom assignment.

---

## 6. Learning Outcomes

- Designed, tested, and iteratively refined a domain-specific assistant persona (**Live Sound Gain-Staging & EQ Troubleshooter**, improving rubric score from **58/125 in `v1`** to **117/125 (`93.6%`) in `v2_refined`** on the live Gemini Streamlit export), verified with 8 offline unit tests in `Lab1`.
- Built a modular Python wrapper around Gemini's OpenAI-compatible Chat Completions endpoint (`gemini-4-hydrogen`) using the `openai` SDK, featuring bounded sliding-window memory, token usage tracking, JSON transcript export, and exponential-backoff error handling.
- Verified code reliability in `Lab2` through 20 mocked `pytest` unit/integration tests and an offline `--mock` CLI demo.

---

## 7. Responsible AI-Use Declaration

AI coding and drafting tools were used to assist in structuring the modular Python packages, scaffolding test cases, and refining documentation. Every prompt design decision, live-sound engineering constraint, evaluation score, and reflection has been reviewed, executed, and verified for academic integrity under BDA403-6N course guidelines.
