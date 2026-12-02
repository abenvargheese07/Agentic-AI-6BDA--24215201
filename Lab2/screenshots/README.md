# Lab 2 — Output Screenshots Checklist

Capture and store live execution screenshots in this folder before final submission on Google Classroom:

1. **`01_colab_secrets_setup.png`**
   - **What to show:** Google Colab Secrets sidebar (`OPENAI_API_KEY` added safely, value hidden) or terminal showing masked key verification (`sk-...xxxx`) with `.env` excluded in `git status`.
2. **`02_single_turn_outputs.png`**
   - **What to show:** Executed single-turn query outputs from either `Lab2_OpenAI_Chat_Completions.ipynb` or `python -m src.cli --mode single --prompt "..."`.
3. **`03_multi_turn_memory.png`**
   - **What to show:** Multi-turn conversation demonstrating contextual recall across turns (e.g., Turn 2 referencing Turn 1's data leakage bug + `/stats` token count output).
4. **`04_exception_handling.png`**
   - **What to show:** Output of the exception-handling test catching invalid API key / empty prompt cleanly without traceback crashes or secret exposure.
5. **`05_pytest_verification.png`**
   - **What to show:** Terminal screenshot of `pytest -v` passing all unit and integration tests.
