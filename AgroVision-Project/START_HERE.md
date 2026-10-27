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
Edit `.env`: set `GEMINI_API_KEY`, and `AUTH_DEV_MODE=1` for local testing (shows the OTP on screen). Then:
```
python app.py
```

## Train the student model (GPU, e.g. Colab)
```
cd model-training
pip install -r requirements.txt
python -m kd.run_all --data-root <data> --models-dir <models repo>/models --mapping-dir <models repo>/class_mappings
```
Details in `model-training/README.md`. After training, export with `python -m kd.export_student` into `web-app/backend/student_model` and set `STUDENT_MODEL_DIR=student_model` in `.env`.

## Needs from you
Dataset, teacher models (your `models` repo), Gemini key, email/SMS provider keys, licence decision. See `PROJECT_STATUS.md`.
