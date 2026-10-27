"""POST /predict — the full pipeline, diagram end to end.
Called by web-app/backend/app.py's /api/diagnose route.
"""
from fastapi import APIRouter
from fastapi.responses import JSONResponse

from schemas import PredictRequest, PredictResponse, SUPPORTED_CROPS
from intake import intake_image
from pipeline.errors import ModelNotTrainedError
from pipeline import classification, detection, severity, gradcam, visualization
from pipeline.agent import decide

router = APIRouter()


@router.post("/predict", response_model=PredictResponse)
def predict(req: PredictRequest):
    intake = intake_image(req.image)
    if not intake.ok:
        return {"status": intake.status, "message": intake.message}
    img = intake.image

    boxes = []
    try:
        boxes = detection.detect_lesions(img)
    except ModelNotTrainedError as exc:
        return JSONResponse({"status": "unavailable", "message": str(exc)}, status_code=503)

    if req.crop and req.crop not in SUPPORTED_CROPS:
        return {"status": "unknown_crop", "message": f"'{req.crop}' isn't a supported crop yet."}

    try:
        primary = classification.classify_efficientnetv2(img)
    except ModelNotTrainedError:
        confidence = max((box.confidence for box in boxes), default=0.0)
        return {
            "status": "success",
            "crop": req.crop,
            "disease": boxes[0].label if boxes else "no_detection",
            "confidence": confidence,
            "bounding_boxes": [box.__dict__ for box in boxes] or None,
            "lesions": [box.__dict__ for box in boxes] or None,
            "bounding_box_overlay": visualization.draw_boxes(img, boxes),
            "message": "YOLOv8 result. Add classifier weights for disease-specific predictions.",
        }

    box_confidence = max((b.confidence for b in boxes), default=None)
    decision = decide(primary.confidence, box_confidence)

    try:
        sev = severity.estimate_severity(img, primary.disease)
    except ModelNotTrainedError:
        sev = None

    heatmap = None
    try:
        heatmap = gradcam.generate_heatmap(img, primary.disease)
    except ModelNotTrainedError:
        pass

    overlay = visualization.draw_boxes(img, boxes)

    comparison = None
    try:
        secondary = classification.classify_swin_transformer(img)
        comparison = {
            "efficientnetv2": {"disease": primary.disease, "confidence": primary.confidence},
            "swin_transformer": {"disease": secondary.disease, "confidence": secondary.confidence},
        }
    except ModelNotTrainedError:
        pass

    # RAG retrieval, LLM response, Kannada TTS happen next in
    # web-app/backend/app.py — not duplicated here.
    return {
        "status": "success",
        "crop": primary.crop,
        "disease": primary.disease,
        "confidence": primary.confidence,
        "severity": sev,
        "bounding_boxes": [b.__dict__ for b in boxes] or None,
        "lesions": [b.__dict__ for b in boxes] or None,
        "bounding_box_overlay": overlay,
        "gradcam_heatmap": heatmap,
        "model_comparison": comparison,
    }
