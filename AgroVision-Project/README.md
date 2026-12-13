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
| **Ask AgroVision** — Gemini-powered Q&A grounded in a ChromaDB RAG pipeline over the crop references in `backend/data/`, answered in Kannada TTS | ✅ Working |
| **Paste a report** — same voice pipeline applied to existing English text | ✅ Working |
| **Sign up / sign in** — real accounts, hashed passwords, and password confirmation at signup | ✅ Working |
| **Diagnose photo** — detects the crop, routes to its local disease model, and returns a Kannada explanation | ✅ Uses the trained models in `Agrovision/AgroVision_Models/` |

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

`/api/diagnose` always runs the local four-crop classifier first and
routes the image to the corresponding Apple, Corn, Potato, or Tomato
EfficientNet disease model. The saved crop-classifier head expects the
concatenated features from those four models. The app has no manual crop
selector or alternate model/service fallback; diagnosis reports an error
if the local model files are missing. On phones, the photo picker can
open the camera; uploaded and captured images use the same pipeline.

The local model files are expected at
`Agrovision/AgroVision_Models/models/` with their class mappings in
`Agrovision/AgroVision_Models/class_mappings/`. The backend requirements
include Keras and PyTorch for local inference.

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

- [ ] Calibrate crop/disease confidence and out-of-distribution abstention using held-out data
- [ ] Publish findings (targeting CVMI 2026)

## License

Not yet specified.
