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
| [`Lab1/`](./Lab1/) | Custom GPT Assistant (**Live Sound Gain-Staging & EQ Troubleshooter**) with `v1` baseline, `v2` gated & guardrailed persona, `persona_spec.json`, 5-scenario evaluation log, and screenshot checklist | [`Lab1/README.md`](./Lab1/README.md) |
| [`Lab2/`](./Lab2/) | Python & Google Colab OpenAI Chat Completions integration with secure secrets, single/multi-turn soundcheck modes, sliding-window `ConversationMemory`, exception handling, CLI, and `pytest` suite | [`Lab2/README.md`](./Lab2/README.md) |
| [`.env.example`](./.env.example) | Safe environment variable template (NVIDIA Build, OpenAI, Groq, Gemini, Ollama presets) | — |
| [`.gitignore`](./.gitignore) | Excludes `.env`, `.venv/`, caches, and OS artifacts from Git | — |

---

## 2. Course Outcomes Alignment

- **CO1:** Understand fundamental concepts of AI agents and LLMs — distinguishing stateless single-turn completions from stateful conversational agents with memory, missing-information gates, and guardrails.
- **CO2:** Implement agent integration using the OpenAI Python SDK (`OpenAI().chat.completions.create`) with resilient exception handling and OpenAI-compatible provider flexibility.
- **CO5:** Apply systematic prompt engineering (`v1 -> v2`), 25-point rubric evaluation, and automated verification to optimize assistant performance.

---

## 3. Quickstart Setup

### Local Python (Python 3.10+)
```bash
git clone https://github.com/abenvargheese07/Agentic-AI-6BDA--24215201.git
cd Agentic-AI-6BDA--24215201

# 1. Create virtual environment and install dependencies
python3.13 -m venv .venv
source .venv/bin/activate
pip install -r Lab2/requirements.txt

# 2. Run offline automated verification (no API key needed)
cd Lab2
pytest -v
python -m src.cli --mode demo --mock

# 3. Configure your API key safely (NEVER commit .env)
cd ..
cp .env.example .env
# Edit .env and set NVIDIA_API_KEY / OPENAI_API_KEY (supports NVIDIA Build, OpenAI, Groq, Gemini, Ollama)

# 4. Run live Chat Completions CLI
cd Lab2
python -m src.cli --mode demo
python -m src.cli --mode chat
```

### Google Colab
1. Upload [`Lab2/Lab2_OpenAI_Chat_Completions.ipynb`](./Lab2/Lab2_OpenAI_Chat_Completions.ipynb) to Google Colab.
2. Open **Secrets (key icon)** in the left sidebar and add `NVIDIA_API_KEY` or `OPENAI_API_KEY` (and optional `OPENAI_PROVIDER` / `OPENAI_MODEL`).
3. Run all cells top-to-bottom.

---

## 4. Security & Credential Hygiene Checklist

- [x] `.env` and `.env.*` are ignored in [`.gitignore`](./.gitignore) (only `.env.example` is tracked).
- [x] No API keys, tokens, or passwords appear in source files, notebooks, or commit history.
- [x] `mask_api_key()` redacts keys (`sk-...xxxx`) in console diagnostics.
- [x] Google Colab notebook reads credentials from `google.colab.userdata` before falling back to `.env`.

---

## 5. GitHub Submission & Collaborator Instructions

Before submitting the repository link on Google Classroom:
1. Capture live Custom GPT screenshots (`Lab1/screenshots/`) and live Python/Colab execution screenshots (`Lab2/screenshots/`), then commit them.
2. Push your repository to `origin/main` (`https://github.com/abenvargheese07/Agentic-AI-6BDA--24215201`).
3. Invite faculty collaborator **`preety@christuniversity.in`** under **Repository Settings -> Collaborators -> Add people**.
4. Submit your GitHub repository URL in the Google Classroom assignment.

---

## 6. Learning Outcomes

- Designed, tested, and iteratively refined a domain-specific Custom GPT persona (**Live Sound Gain-Staging & EQ Troubleshooter**, improving rubric score from **58/125 in `v1`** to **122/125 in `v2`**).
- Built a modular Python wrapper around the OpenAI Chat Completions API featuring sliding-window memory, token usage tracking, JSON transcript export, and retry/exception handling.
- Verified code reliability through 16 automated `pytest` unit/integration tests and an offline `--mock` CLI demo.

---

## 7. Responsible AI-Use Declaration

AI coding and drafting tools were used to assist in structuring Lab 2's Python package, scaffolding test cases, and refining documentation. Every prompt design decision, live-sound engineering constraint, evaluation score, and ~150-word reflection has been reviewed, executed, and verified for academic integrity under BDA403-6N course guidelines.
