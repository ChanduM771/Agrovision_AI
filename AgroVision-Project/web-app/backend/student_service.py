import io
import json
import os
import threading
from pathlib import Path

import numpy as np
from PIL import Image

TAXONOMY_VERSION = "student-v1"

_lock = threading.Lock()
_state = {"loaded": False, "interp": None, "classes": None, "img": 224, "path": None}


def model_dir():
    raw = os.environ.get("STUDENT_MODEL_DIR", "").strip()
    return Path(raw) if raw else None


def available():
    d = model_dir()
    return bool(d and (d / "student.tflite").is_file() and (d / "class_names.json").is_file())


def min_confidence():
    try:
        return float(os.environ.get("STUDENT_MIN_CONF", "0.5"))
    except ValueError:
        return 0.5


def _interpreter_cls():
    try:
        from ai_edge_litert.interpreter import Interpreter

        return Interpreter
    except ImportError:
        import tensorflow as tf

        return tf.lite.Interpreter


def _load():
    with _lock:
        if _state["loaded"]:
            return
        d = model_dir()
        meta = json.loads((d / "class_names.json").read_text(encoding="utf-8"))
        interp = _interpreter_cls()(model_path=str(d / "student.tflite"), num_threads=int(os.environ.get("STUDENT_THREADS", "2")))
        interp.allocate_tensors()
        _state.update(loaded=True, interp=interp, classes=meta["classes"], img=int(meta.get("img_size", 224)), path=str(d))


def supported_crops():
    if not available():
        return []
    _load()
    return sorted({c["crop"] for c in _state["classes"]})


def _preprocess(image_bytes, size):
    img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    try:
        import tensorflow as tf

        arr = tf.image.resize(np.asarray(img, dtype=np.float32), (size, size), method="bilinear").numpy()
    except ImportError:
        arr = np.asarray(img.resize((size, size), Image.BILINEAR), dtype=np.float32)
    return arr[None].astype(np.float32)


def _softmax(z):
    z = z - z.max()
    e = np.exp(z)
    return e / e.sum()


def predict(image_bytes, crop=None):
    _load()
    classes = _state["classes"]
    interp = _state["interp"]
    inp = interp.get_input_details()[0]
    out = interp.get_output_details()[0]

    if crop and crop not in {c["crop"] for c in classes}:
        supported = ", ".join(sorted({c["crop"] for c in classes}))
        return {
            "status": "unknown_crop",
            "taxonomy_version": TAXONOMY_VERSION,
            "message": f"The on-device model covers {supported}. Pick one of those or leave the crop on auto-detect.",
        }

    try:
        x = _preprocess(image_bytes, _state["img"])
    except Exception:  # noqa: BLE001
        return {"status": "unknown_disease", "taxonomy_version": TAXONOMY_VERSION, "message": "That file could not be read as an image."}

    with _lock:
        interp.set_tensor(inp["index"], x)
        interp.invoke()
        logits = interp.get_tensor(out["index"])[0].astype(np.float64)

    if crop:
        mask = np.array([c["crop"] == crop for c in classes])
        logits = np.where(mask, logits, -1e9)

    probs = _softmax(logits)
    order = np.argsort(probs)[::-1]
    top = int(order[0])
    conf = float(probs[top])
    chosen = classes[top]

    if conf < min_confidence():
        return {
            "status": "low_confidence_recapture_needed",
            "taxonomy_version": TAXONOMY_VERSION,
            "confidence": round(conf, 4),
            "message": "The model is not confident about this photo. Retake it close up, in good light, with one leaf filling the frame.",
        }

    alternatives = [
        {"crop": classes[int(i)]["crop"], "disease": classes[int(i)]["disease"], "confidence": round(float(probs[int(i)]), 4)}
        for i in order[1:3]
    ]
    return {
        "status": "success",
        "taxonomy_version": TAXONOMY_VERSION,
        "crop": chosen["crop"],
        "crop_id": chosen["crop"],
        "disease": chosen["disease"],
        "disease_id": chosen["disease_id"],
        "confidence": round(conf, 4),
        "alternatives": alternatives,
        "model": "agrovision-student",
    }
