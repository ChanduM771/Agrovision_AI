# AgroVision AI — Frontend

Crop diagnosis and agronomy assistant for Karnataka farmers. Ask a
question in plain language, AgroVision answers grounded in ICAR/FAO
agronomy documents, and reads the answer aloud in Kannada.

## Pages

- `/` — landing page + the AI tool (Ask AgroVision / Paste a report tabs)
- `/signin` — sign in (standalone page)
- `/signup` — create an account (standalone page)

## Stack

- **Frontend:** React 19 + TypeScript + Vite, `react-router-dom` for routing
- **Backend:** Flask (single file, `backend/app.py`) — auth, RAG, and the
  AI/voice pipeline all live together there
- **RAG:** ChromaDB, auto-ingests everything in `backend/data/*.md` on
  first run
- **AI:** Gemini for answering and Kannada translation, gTTS for Kannada
  speech synthesis

## Running it

**Frontend:**
```
npm install
npm run dev
```

**Backend:**
1. `cd backend`
2. Copy `.env.example` to `.env`, add your Gemini key (get one free at
   https://aistudio.google.com/apikey)
3. From the project root, run `run_backend.ps1` (Windows/PowerShell) —
   it creates a venv, installs `backend/requirements.txt`, and starts
   the server on `127.0.0.1:5000`

Signup creates the account immediately after the user enters and
confirms a matching password; no email or SMS verification code is sent.

First backend startup downloads a small embedding model for the RAG
step (needs internet once, then it's cached) and indexes the reference
documents into a local ChromaDB store at `backend/chroma_db/`. The
backend checks the Markdown source files against the index when it
accesses the collection, and rebuilds the index if a file is added,
edited, or removed.

The shared ChromaDB index also includes searchable symptom, treatment,
product, and prevention text from `backend/data/disease_advice.json`.
Farmer questions can retrieve this advice semantically alongside the
Markdown references. Photo diagnosis uses the model's exact disease class
to select its curated remedy, avoiding an approximate vector match when
the classifier already provides a specific label.

Photo diagnosis applies a non-blocking image-quality check for low resolution,
poor lighting, and likely blur. These warnings are heuristic, not a guarantee
that a photo is usable. An optional experimental contrast/sharpness adjustment
is available but stays off by default because it has not been validated against
the held-out field images; it may improve or reduce a prediction.

## Adding more knowledge base documents

Drop more `.md` files into `backend/data/`; the backend automatically
updates the ChromaDB index the next time it accesses the collection.
Each `##`/`###` heading in a doc becomes its own retrievable chunk —
see the existing files in `backend/data/` for the format that works
best (one symptom → cause → action block per disease/pest).
