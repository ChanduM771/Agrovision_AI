import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image

CROPS = ["apple", "corn", "tomato"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mapping-dir", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--per-class", type=int, default=6)
    a = ap.parse_args()
    rng = np.random.default_rng(0)
    for crop in CROPS:
        mapping = json.loads((Path(a.mapping_dir) / f"{crop}_class_mapping.json").read_text())
        for split, n in (("train", a.per_class), ("val", 2), ("test", 2)):
            for cls, idx in mapping.items():
                d = Path(a.out) / crop / split / cls
                d.mkdir(parents=True, exist_ok=True)
                base = rng.integers(0, 255, 3)
                for i in range(n):
                    arr = np.clip(base + rng.normal(0, 40, (224, 224, 3)), 0, 255).astype("uint8")
                    Image.fromarray(arr).save(d / f"{i}.jpg")


if __name__ == "__main__":
    main()
