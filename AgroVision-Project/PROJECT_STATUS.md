# Project status and finishing checklist

## Done
- Web app redesign (design system, light/dark, responsive, accessible).
- KD pipeline (`agrovision-kd/`): teachers, baseline, KD, ablations, TFLite benchmarks, Grad-CAM, LaTeX tables.
- Photo diagnosis in `web-app/backend`: uses the saved crop classifier and four trained disease models in `Agrovision/AgroVision_Models/`; uses an exported student model if `STUDENT_MODEL_DIR` is configured.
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

## Sign-in security (email or phone OTP)
- Signup verifies a 6-digit OTP sent to the email or phone number the person enters; sign in accepts either.
- OTPs are stored as HMACs, expire in 10 minutes, allow 5 attempts, 30 s resend cooldown, 5 sends per hour.
- Sign-in locks a contact for 15 minutes after 5 failed passwords; unknown users and wrong passwords return the same error.
- `AUTH_DEV_MODE=1` is now required to get the code back in the API response or the server log. Without it, an unconfigured channel returns 503 instead of leaking the code.
- Set `SMTP_*` for email and `SMS_PROVIDER` (`twilio` or `msg91`) with its keys for SMS. See `backend/.env.example`.
- Twilio and MSG91 calls follow the providers' docs and are unit-tested with mocked HTTP; they have not been run against live accounts. India needs DLT registration for SMS, which MSG91 walks you through.
- Existing databases migrate automatically (users keep their data; unfinished signups are dropped).
- Not covered: session tokens are issued but no API route checks them yet, so `/api/ask`, `/api/diagnose` and the TTS routes are open to anyone who can reach the server. Add token checks and rate limits before deploying publicly.
