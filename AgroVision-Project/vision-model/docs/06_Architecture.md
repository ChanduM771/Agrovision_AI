# Architecture

Each stage below is a box in the pipeline diagram, mapped to where it
lives in code and whether it's implemented yet.

| Stage | Module | Status |
|---|---|---|
| Farmer opens app / captures image | `web-app` frontend (`DiagnoseCard.tsx`) | ✅ Done |
| FastAPI receives request | `apps/api/main.py` + `apps/api/routers/` | ✅ Done |
| Image preprocessing (resize, normalize, format check) | `apps/api/pipeline/preprocessing.py` | ✅ Done |
| Image quality gate (blur / exposure check) | `apps/api/pipeline/quality.py` | ✅ Done |
| Disease classification (EfficientNetV2 + Swin Transformer) | `apps/api/pipeline/classification.py` | 🔲 Needs trained weights |
| Lesion detection (YOLO) | `apps/api/pipeline/detection.py` | 🔲 Needs trained weights |
| Severity estimation (MobileNet) | `apps/api/pipeline/severity.py` | 🔲 Needs trained weights |
| Bounding box generation | `apps/api/pipeline/detection.py` | 🔲 Depends on detection model |
| Grad-CAM heatmap | `apps/api/pipeline/gradcam.py` | 🔲 Needs trained classification model |
| YOLO visualization (box overlay) | `apps/api/pipeline/visualization.py` | ✅ Done — works once detection returns boxes |
| Micro-agent decision (proceed / flag / pause on confidence) | `apps/api/pipeline/agent.py` | ✅ Done — pure logic, no model needed |
| RAG retrieval + LLM response + Kannada TTS | `web-app/backend/app.py` | ✅ Already built — do not duplicate here |
| Save to memory (Firestore) | not started | 🔲 Phase 2 — needs a Firebase project |
| Push notification / model comparison | `apps/api/routers/compare.py` (comparison) — push not started | 🔲 Compare done, push is phase 2 |

## Routes

| Route | Router | Purpose |
|---|---|---|
| `POST /predict` | `routers/predict.py` | Full pipeline — called by `web-app/backend/app.py`'s `/api/diagnose` |
| `POST /compare` | `routers/compare.py` | Runs both classifiers only, for the "compare models" post-diagnosis action |
| `GET /health` | `routers/health.py` | Reports which model weight files are present — for startup/ops checks, not called per-request |


## Why the models are stubs, not fakes

`classification.py`, `detection.py`, and `severity.py` define the
exact input/output shape each trained model must produce, and raise a
clear `ModelNotTrainedError` until real weights are dropped into
`apps/api/models/`. That keeps the rest of the pipeline — quality
gate, agent decision, API contract, the connection to `web-app`'s
already-working RAG/TTS layer — testable end-to-end right now, without
pretending a model exists that doesn't.

## Next steps, in order

1. Collect/label the tomato/potato/corn/apple/grape leaf dataset
2. Train EfficientNetV2 (and optionally Swin Transformer for the
   comparison feature) on it, drop weights into `apps/api/models/`
3. Train a YOLO lesion detector, same drop-in path
4. Wire Grad-CAM against the trained classifier
5. Firebase project for history + push notifications (phase 2)
