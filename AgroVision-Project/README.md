# 🌾 AgroVision AI

Crop diagnosis and agronomy assistant for Karnataka farmers — ask a
farming question in plain language, get an answer grounded in real
ICAR/FAO agronomy references, spoken back in Kannada.

> Built as a final-year B.E. CSE project (VTU), with an eye toward
> publication.

---

## What works right now

| Feature | Status |
|---|---|
| **Ask AgroVision** — Gemini-powered Q&A grounded in a ChromaDB RAG pipeline over ICAR tomato/chilli documents, answered in Kannada TTS | ✅ Working |
| **Paste a report** — same voice pipeline applied to existing English text | ✅ Working |
| **Sign up / sign in** — real accounts, hashed passwords, email OTP verification (console fallback in dev) | ✅ Working |
| **Diagnose photo** — uploads to the vision model's API contract | ⚠️ Frontend ready; vision-model service not yet deployed |

## Tech stack

- **Frontend:** React 19 + TypeScript + Vite, `react-router-dom`
- **Backend:** Flask (`web-app/backend/app.py`) — auth, RAG, and the voice pipeline
- **RAG:** ChromaDB, auto-ingests everything in `backend/data/*.md`
- **AI:** Gemini 2.5 Flash for answers, gTTS for Kannada speech synthesis

## Project structure

```
web-app/            React + TypeScript frontend, Flask backend — fully working
vision-model/        Unmodified clone of Agrovision-AI, included for reference — early stage, dataset prep phase
```

`web-app/backend/app.py`'s `/api/diagnose` route calls `POST /predict`
on the separate [`Agrovision-AI`](https://github.com/Darshangowda05s/Agrovision-AI)
vision-model repo — it isn't part of this project and needs to be run
on its own (see `VISION_API_URL` in the backend, default
`http://127.0.0.1:8000/predict`). Until that service is started, the
Diagnose tab correctly shows "the vision model service isn't running"
instead of failing silently.

## Getting started

**Frontend**
```bash
cd web-app
npm install
npm run dev
```

**Backend**
```bash
cd web-app/backend
cp .env.example .env   # add your Gemini API key — free at https://aistudio.google.com/apikey
```
Then, from `web-app/`, run `run_backend.ps1` (Windows/PowerShell) — it
creates a venv, installs `requirements.txt`, and starts the server on
`127.0.0.1:5000`.

First startup downloads a small embedding model for RAG (needs
internet once, then cached) and ingests the reference docs into a
local ChromaDB store.

## Roadmap

- [ ] Build out `Agrovision-AI`'s `apps/api` into a real FastAPI service implementing the documented API contract
- [ ] Run that service alongside this backend and wire the Diagnose tab end-to-end
- [ ] Publish findings (targeting CVMI 2026)

## License

Not yet specified.
