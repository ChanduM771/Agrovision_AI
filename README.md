# final_project

AgroVision AI is a crop diagnosis and agronomy assistant with a React/Vite
frontend and a Flask backend. The backend runs the local Apple, Corn, Potato,
and Tomato disease models from the `AgroVision-Project/Agrovision` submodule.

## Get the code

Clone with the model submodule:

```bash
git clone --recurse-submodules https://github.com/ChanduM771/final_project.git
cd final_project
```

If you already cloned without submodules, run:

```bash
git submodule update --init --recursive
```

## Run locally on Windows

Use Python 3.12 and Node.js. Install dependencies once:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r .\AgroVision-Project\web-app\backend\requirements.txt
cd .\AgroVision-Project\web-app
npm ci
```

Copy `AgroVision-Project\web-app\backend\.env.example` to `.env` in that
backend folder. Set `GEMINI_API_KEY` to enable Ask AgroVision; photo
classification and the curated disease remedies use local files.

Start the backend in one terminal:

```powershell
cd .\AgroVision-Project\web-app\backend
python app.py
```

Start the frontend in a second terminal:

```powershell
cd .\AgroVision-Project\web-app
npm run dev -- --host 127.0.0.1
```

Open the URL Vite prints (normally `http://127.0.0.1:5173`). Keep both
terminals running. On first backend startup, the RAG pipeline may need
internet access to download its embedding model.

## Local data

The backend builds its persistent ChromaDB index under
`AgroVision-Project\web-app\backend\chroma_db` from the Markdown references
and curated remedies in `AgroVision-Project\web-app\backend\data`.
Environment files, local databases, uploads, caches, virtual environments,
and frontend build output are intentionally not committed.
