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
- **AI:** Gemini 2.5 Flash for answering, gTTS for Kannada speech synthesis
- **Photo diagnosis:** local Keras crop classifier and crop-specific
  EfficientNet-B0 disease models from `../Agrovision/AgroVision_Models/`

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
3. (Optional) Add SMTP settings in `.env` so signup OTP codes get
   actually emailed. If you skip this, the OTP is printed to the
   backend console and also returned to the frontend directly (dev
   mode) — so signup still works end-to-end without any email setup,
   just not via a real inbox.
4. From the project root, run `run_backend.ps1` (Windows/PowerShell) —
   it creates a venv, installs `backend/requirements.txt`, and starts
   the server on `127.0.0.1:5000`

First backend startup downloads a small embedding model for the RAG
step (needs internet once, then it's cached) and indexes the reference
documents into a local ChromaDB store at `backend/chroma_db/`. The
backend checks the Markdown source files against the index when it
accesses the collection, and rebuilds the index if a file is added,
edited, or removed.

Photo diagnosis uses the crop classifier to select Apple, Corn, Potato,
or Tomato, then routes the same image to that crop's disease model.
Weights and class mappings must remain in the project-level
`Agrovision/AgroVision_Models/` directory. The backend requirements
install PyTorch and Keras to run these models locally. On a mobile
device, selecting a photo can open the rear camera; the resulting image
is processed through the same endpoint as an uploaded file.

The shared ChromaDB index also includes searchable symptom, treatment,
product, and prevention text from `backend/data/disease_advice.json`.
Farmer questions can retrieve this advice semantically alongside the
Markdown references. Photo diagnosis uses the model's exact disease class
to select its curated remedy, avoiding an approximate vector match when
the classifier already provides a specific label.

## Adding more knowledge base documents

Drop more `.md` files into `backend/data/`; the backend automatically
updates the ChromaDB index the next time it accesses the collection.
Each `##`/`###` heading in a doc becomes its own retrievable chunk —
see the existing files in `backend/data/` for the format that works
best (one symptom → cause → action block per disease/pest).
