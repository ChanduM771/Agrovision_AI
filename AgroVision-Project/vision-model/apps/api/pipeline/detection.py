"""Lesion detection — diagram stages: 'Lesion detection (YOLO
Confidence)' and 'Bounding box generation'.

Drop trained weights into apps/api/models/yolo_lesion.pt to activate.
"""
from dataclasses import dataclass
from pathlib import Path
from PIL import Image
from ultralytics import YOLO

from .errors import ModelNotTrainedError

MODELS_DIR = Path(__file__).parent.parent / "models"
DEFAULT_WEIGHTS = MODELS_DIR / "yolov8n.pt"
_model: YOLO | None = None


@dataclass
class Detection:
    x: float
    y: float
    w: float
    h: float
    label: str
    confidence: float


def detect_lesions(img: Image.Image) -> list[Detection]:
    global _model
    weights_path = MODELS_DIR / "yolo_lesion.pt"
    if not weights_path.exists():
        weights_path = DEFAULT_WEIGHTS

    if _model is None:
        _model = YOLO(str(weights_path))

    result = _model.predict(source=img, verbose=False)[0]
    detections: list[Detection] = []
    if result.boxes is None:
        return detections

    width, height = img.size
    names = result.names
    for box, confidence, class_id in zip(
        result.boxes.xyxy.tolist(),
        result.boxes.conf.tolist(),
        result.boxes.cls.tolist(),
    ):
        x0, y0, x1, y1 = box
        detections.append(
            Detection(
                x=x0 / width,
                y=y0 / height,
                w=(x1 - x0) / width,
                h=(y1 - y0) / height,
                label=str(names[int(class_id)]),
                confidence=float(confidence),
            )
        )
    return detections
