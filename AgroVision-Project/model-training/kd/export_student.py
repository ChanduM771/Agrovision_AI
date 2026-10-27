import argparse
import json
import re
import shutil
from pathlib import Path

import keras

from . import common
from .benchmark import to_tflite

OVERRIDES = {
    "Tomato__Tomato_YellowLeaf__Curl_Virus": "yellow leaf curl virus",
    "Tomato__Tomato_mosaic_virus": "mosaic virus",
    "Tomato_Spider_mites_Two_spotted_spider_mite": "spider mites",
    "Tomato__Target_Spot": "target spot",
    "Corn_(maize)___Cercospora_leaf_spot Gray_leaf_spot": "gray leaf spot",
    "Corn_(maize)___Common_rust_": "common rust",
}
PREFIX = re.compile(r"^(Apple|Corn_\(maize\)|Tomato)_+")


def disease_label(raw):
    if raw in OVERRIDES:
        return OVERRIDES[raw]
    tail = PREFIX.sub("", raw)
    return re.sub(r"\s+", " ", tail.replace("_", " ")).strip().lower()


def slug(text):
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--student", required=True)
    ap.add_argument("--mapping-dir", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--no-quantize", action="store_true")
    a = ap.parse_args()

    space = common.load_class_space(a.mapping_dir)
    classes = []
    for crop in common.CROPS:
        for raw in space["names"][crop]:
            label = disease_label(raw)
            classes.append({"crop": crop, "raw": raw, "disease": label, "disease_id": slug(label)})

    model = keras.models.load_model(a.student, compile=False)
    if model.output_shape[-1] != len(classes):
        raise SystemExit(f"student has {model.output_shape[-1]} outputs but class space has {len(classes)}")

    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "student.tflite").write_bytes(to_tflite(model, not a.no_quantize))
    (out / "class_names.json").write_text(json.dumps({"version": "student-v1", "img_size": common.IMG, "classes": classes}, indent=2))
    shutil.copy(a.student, out / "student.keras")
    print(f"exported {len(classes)} classes to {out}")


if __name__ == "__main__":
    main()
