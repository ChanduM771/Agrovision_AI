"""POST /compare — diagram stage: 'Model comparison (EfficientNetV2 vs
Swin Transformer)', under 'post-diagnosis actions'. Runs both
classifiers on the same photo without the rest of the pipeline
(detection/severity/Grad-CAM), for a farmer who already got a
diagnosis and taps "compare models" afterward.
"""
from fastapi import APIRouter
from fastapi.responses import JSONResponse

from schemas import PredictRequest
from intake import intake_image
from pipeline.errors import ModelNotTrainedError
from pipeline import classification

router = APIRouter()


@router.post("/compare")
def compare(req: PredictRequest):
    intake = intake_image(req.image)
    if not intake.ok:
        return {"status": intake.status, "message": intake.message}
    img = intake.image

    try:
        primary = classification.classify_efficientnetv2(img)
        secondary = classification.classify_swin_transformer(img)
    except ModelNotTrainedError as exc:
        return JSONResponse({"status": "unavailable", "message": str(exc)}, status_code=503)

    return {
        "status": "success",
        "efficientnetv2": {"disease": primary.disease, "confidence": primary.confidence},
        "swin_transformer": {"disease": secondary.disease, "confidence": secondary.confidence},
        "agree": primary.disease == secondary.disease,
    }
