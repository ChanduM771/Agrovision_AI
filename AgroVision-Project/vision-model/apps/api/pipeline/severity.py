"""Severity estimation — diagram stage: 'Severity estimation
(MobileNet severity)'.

Drop trained weights into apps/api/models/mobilenet_severity.pt.
"""
from pathlib import Path
from PIL import Image

from .errors import ModelNotTrainedError

MODELS_DIR = Path(__file__).parent.parent / "models"

SEVERITY_LEVELS = ["mild", "moderate", "severe"]


def estimate_severity(img: Image.Image, disease: str) -> str:
    if not (MODELS_DIR / "mobilenet_severity.pt").exists():
        raise ModelNotTrainedError("MobileNet severity estimator")
    # TODO: run MobileNet inference, map output -> one of SEVERITY_LEVELS.
    raise NotImplementedError
