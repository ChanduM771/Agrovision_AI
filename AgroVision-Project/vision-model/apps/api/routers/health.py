"""GET /health — lets web-app/backend/app.py check readiness before
sending a farmer's photo, instead of only finding out via a failed
POST /predict.
"""
from pathlib import Path
from fastapi import APIRouter

router = APIRouter()

MODELS_DIR = Path(__file__).parent.parent / "models"
V1_MODELS_DIR = MODELS_DIR / "v1"

REQUIRED_FOR_PREDICT = ["efficientnetv2.pt"]
OPTIONAL = ["swin_transformer.pt", "yolo_lesion.pt", "mobilenet_severity.pt"]


@router.get("/health")
def health():
    present = {name: (MODELS_DIR / name).exists() for name in REQUIRED_FOR_PREDICT + OPTIONAL}
    present["v1_crop_model.pt"] = (V1_MODELS_DIR / "crop_model.pt").exists()
    present["v1_disease_model.pt"] = (V1_MODELS_DIR / "disease_model.pt").exists()
    predict_ready = all(present[name] for name in REQUIRED_FOR_PREDICT)
    v1_ready = present["v1_crop_model.pt"] and present["v1_disease_model.pt"]
    return {
        "status": "ready" if predict_ready or v1_ready else "models_not_trained",
        "v1_ready": v1_ready,
        "models": present,
    }
