import argparse
import json
from pathlib import Path

import keras
import tensorflow as tf

from . import common


class Teachers:
    def __init__(self, models_dir, space):
        self.space = space
        self.k = space["num_classes"]
        self.models = {
            c: keras.models.load_model(Path(models_dir) / f"{c.capitalize()}_EfficientNetB0.keras", compile=False)
            for c in common.CROPS
        }

    def probs(self, x, crop):
        out = tf.zeros((tf.shape(x)[0], self.k))
        for i, c in enumerate(common.CROPS):
            p = self.models[c](x, training=False)
            off = self.space["offsets"][c]
            width = p.shape[-1]
            padded = tf.pad(p, [[0, 0], [off, self.k - off - width]])
            mask = tf.cast(tf.equal(crop, i), tf.float32)[:, None]
            out += padded * mask
        return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-root", required=True)
    ap.add_argument("--models-dir", required=True)
    ap.add_argument("--mapping-dir", required=True)
    ap.add_argument("--out", default="results")
    ap.add_argument("--batch-size", type=int, default=64)
    ap.add_argument("--split", default="test")
    a = ap.parse_args()

    space = common.load_class_space(a.mapping_dir)
    teachers = Teachers(a.models_dir, space)
    ds = common.build_split(a.data_root, a.split, space, batch_size=a.batch_size)
    metrics = common.evaluate(lambda x, c: teachers.probs(x, c), ds, space)
    params = {c: int(m.count_params()) for c, m in teachers.models.items()}
    out = Path(a.out) / "teacher"
    out.mkdir(parents=True, exist_ok=True)
    (out / "metrics.json").write_text(
        json.dumps({"config": {"mode": "teacher"}, a.split: metrics, "params": params}, indent=2)
    )
    print(json.dumps({k: v for k, v in metrics.items() if k not in ("confusion", "per_class_f1")}, indent=2))


if __name__ == "__main__":
    main()
