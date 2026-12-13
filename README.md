# AgroVision AI

AgroVision AI is a crop-diagnosis and agronomy assistant. It combines a
React/Vite frontend, a Flask backend, local crop and disease models, and a
retrieval-augmented agronomy Q&A workflow with Kannada speech support.

## Repository layout

- `AgroVision-Project/` — main project documentation and application sources.
- `AgroVision-Project/web-app/` — React frontend and Flask backend.
- `AgroVision-Project/Agrovision/` — Git submodule containing model assets.
- `AgroVision-Project/model-training/` — knowledge-distillation experiments
  and research paper.
- `AgroVision-Project/vision-model/` — vision-model code and training
  materials.
- `AgroVision-Project/paper/` — project paper assets.

## Run locally on Windows

Install Python 3.12 and Node.js. From the repository root:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r .\AgroVision-Project\web-app\backend\requirements.txt
cd .\AgroVision-Project\web-app
npm ci
```

Copy `backend\.env.example` to `backend\.env` and set `GEMINI_API_KEY` to
enable Ask AgroVision. Keep API keys and other secrets out of Git.

Start the backend in one terminal:

```powershell
cd .\AgroVision-Project\web-app\backend
python app.py
```

Start the frontend in another terminal:

```powershell
cd .\AgroVision-Project\web-app
npm run dev -- --host 127.0.0.1
```

Open the URL Vite prints (normally `http://127.0.0.1:5173`). The first backend
startup may need internet access to download the RAG embedding model.

## Push to a new GitHub repository

Create a **new empty repository** on GitHub (do not initialize it with a README,
license, or `.gitignore`). From this existing local repository, add it as a
separate remote and push the current branch:

```powershell
git status
git remote add new-origin https://github.com/<YOUR-USERNAME>/<NEW-REPO>.git
git push -u new-origin main
```

Replace the URL with your new repository URL. This preserves the existing
`origin` and does not overwrite another repository. Do not use `--force`.

The model folder `AgroVision-Project/Agrovision/` is a Git submodule pointing
to `https://github.com/ChanduM771/just_models.git`; cloning this project with
its models requires access to that repository:

```powershell
git clone --recurse-submodules https://github.com/<YOUR-USERNAME>/<NEW-REPO>.git
```

Before making the new repository public, review the license and attribution for
`vision-model/` and any included research/model assets. The project currently
does not declare an overall license. Keep local `.env` files, databases,
uploads, virtual environments, and generated indexes untracked; the root
`.gitignore` excludes these going forward, but Git does not automatically
untrack files that were committed earlier.
