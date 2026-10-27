# Vision Model API Contract

Implements the pipeline in `docs/06_Architecture.md`. One endpoint,
`POST /predict`, called by `web-app/backend/app.py`'s `/api/diagnose`
route.

## Request

```json
{
  "image": "<base64-encoded JPEG/PNG>",
  "crop": "tomato"   // optional — one of tomato, potato, corn, apple, grape
}
```

## Response — by pipeline stage

Each `status` value corresponds to where the request exited the
pipeline in the architecture diagram:

| `status` | Exited at | Meaning |
|---|---|---|
| `low_quality_recapture_needed` | Image quality gate | Blurry / too dark / wrong format — ask the farmer to retake the photo |
| `unknown_crop` | Disease classification | Model isn't confident this is one of the 5 supported crops |
| `low_confidence_recapture_needed` | Micro-agent decision | Classification + detection confidence below threshold — agent flags for retake rather than guessing |
| `unknown_disease` | Disease classification | Crop recognized, disease pattern isn't in the known taxonomy |
| `success` | Full pipeline | All stages passed the agent's confidence check |

### `success` response

```json
{
  "status": "success",
  "crop": "tomato",
  "disease": "early_blight",
  "confidence": 0.91,
  "severity": "moderate",
  "bounding_boxes": [
    {"x": 0.12, "y": 0.31, "w": 0.22, "h": 0.18, "label": "lesion", "confidence": 0.87}
  ],
  "gradcam_heatmap": "<base64 PNG overlay>",
  "model_comparison": {
    "efficientnetv2": {"disease": "early_blight", "confidence": 0.91},
    "swin_transformer": {"disease": "early_blight", "confidence": 0.88}
  }
}
```

`web-app/backend/app.py` takes this, turns it into a question for
Gemini, and adds the grounded text + Kannada audio response before
returning it to the frontend — that RAG → LLM → TTS stage already
exists and does not need to be rebuilt here.
