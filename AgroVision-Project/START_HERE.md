# AgroVision AI — full project

```
web-app/          frontend (React + Vite) and backend (Flask) in web-app/backend
model-training/   teacher-student distillation code and the paper draft
vision-model/     original vision service (kept as it was)
PROJECT_STATUS.md what is done and what is still pending
```

## Run the app
Frontend
```
cd web-app
npm install
npm run dev
```
Backend (second terminal)
```
cd web-app/backend
pip install -r requirements.txt
copy .env.example .env      (macOS/Linux: cp .env.example .env)
```
Edit `.env` and set `GEMINI_API_KEY`. Then:
```
python app.py
```

## Train the student model (GPU, e.g. Colab)
```
cd model-training
pip install -r requirements.txt
python -m kd.run_all --data-root <data> --models-dir <models repo>/models --mapping-dir <models repo>/class_mappings
```
Details in `model-training/README.md`. The exported student is for research and evaluation; the web app always uses the local crop classifier followed by its corresponding disease classifier.

## Needs from you
Dataset, teacher models (your `models` repo), Gemini key, licence decision. See `PROJECT_STATUS.md`.
