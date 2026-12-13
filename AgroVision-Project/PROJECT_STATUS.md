# Project status and finishing checklist

## Done
- Web app redesign (design system, light/dark, responsive, accessible).
- KD pipeline (`agrovision-kd/`): teachers, baseline, KD, ablations, TFLite benchmarks, Grad-CAM, LaTeX tables.
- Photo diagnosis in `web-app/backend`: always uses the saved crop classifier followed by the corresponding trained disease model in `Agrovision/AgroVision_Models/`. The web app has no student-model or external-service fallback.
- RAG evaluation (`backend/eval/`): 52 questions, retrieval metrics, RAG vs no-RAG generation scoring, blind human rating sheet. Unit tests pass (`cd backend/eval && python -m unittest test_rag_eval`).

## Needs your data, compute or keys (cannot be done without them)
1. Run `python -m kd.run_all` on a GPU with your dataset, then `python -m kd.export_student`.
2. Run the RAG evaluation with your Gemini key:
   `python eval/rag_eval.py retrieval`, `generate`, `score`, `sheet`; have 3+ raters fill `rating_sheet.csv`.
3. Fill every `[TODO]` in `agrovision-kd/paper/main.tex`; do a real literature search; verify each citation.

## Decisions for you
- Add a LICENSE.
- `vision-model/` is a clone of another author's repo: remove it or credit and license it correctly before publishing. The backend no longer needs it once the student is exported.
- Calibrate a retrieval distance cut-off so that sources are not shown for out-of-corpus questions (the harness reports a suggested value).

## Sign-in security (email or phone and password)
- Signup accepts an email or phone number and creates an account after the user confirms a matching password; sign in accepts either contact.
- Sign-in locks a contact for 15 minutes after 5 failed passwords; unknown users and wrong passwords return the same error.
- Existing databases migrate automatically and existing users keep their data.
- Not covered: session tokens are issued but no API route checks them yet, so `/api/ask`, `/api/diagnose` and the TTS routes are open to anyone who can reach the server. Add token checks and rate limits before deploying publicly.
