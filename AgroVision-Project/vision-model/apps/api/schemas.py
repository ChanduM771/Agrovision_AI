from typing import Literal, Optional
from pydantic import BaseModel

SUPPORTED_CROPS = ["tomato", "potato", "corn", "apple", "grape"]

Status = Literal[
    "success",
    "low_quality_recapture_needed",
    "unknown_crop",
    "unknown_disease",
    "low_confidence_recapture_needed",
    "unavailable",
]


class PredictRequest(BaseModel):
    image: str  # base64-encoded JPEG/PNG
    crop: Optional[str] = None


class BoundingBox(BaseModel):
    x: float
    y: float
    w: float
    h: float
    label: str
    confidence: float


class Lesion(BoundingBox):
    pass


class ModelVote(BaseModel):
    disease: str
    confidence: float


class PredictResponse(BaseModel):
    status: Status
    message: Optional[str] = None
    crop: Optional[str] = None
    disease: Optional[str] = None
    confidence: Optional[float] = None
    severity: Optional[str] = None
    bounding_boxes: Optional[list[BoundingBox]] = None
    lesions: Optional[list[Lesion]] = None
    bounding_box_overlay: Optional[str] = None  # base64 PNG, boxes drawn on the photo
    gradcam_heatmap: Optional[str] = None
    model_comparison: Optional[dict[str, ModelVote]] = None
