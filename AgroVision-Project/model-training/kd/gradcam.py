import argparse
import json
from pathlib import Path

import keras
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import tensorflow as tf

from . import common


def heatmap(model, x, class_idx):
    layers = model.layers
    bi = next(i for i, l in enumerate(layers) if isinstance(l, keras.Model))
    pre, base, head = layers[1:bi], layers[bi], layers[bi + 1:]
    with tf.GradientTape() as tape:
        z = x
        for l in pre:
            z = l(z)
        fm = base(z, training=False)
        tape.watch(fm)
        h = fm
        for l in head:
            h = l(h, training=False)
        score = h[0, class_idx]
    grads = tape.gradient(score, fm)
    w = tf.reduce_mean(grads, axis=(1, 2), keepdims=True)
    cam = tf.nn.relu(tf.reduce_sum(w * fm, axis=-1))[0].numpy()
    return cam / (cam.max() + 1e-8)


def similarity(a, b):
    a, b = a.ravel(), b.ravel()
    corr = float(np.corrcoef(a, b)[0, 1]) if a.std() > 0 and b.std() > 0 else 0.0
    ta, tb = a >= np.quantile(a, 0.8), b >= np.quantile(b, 0.8)
    union = np.logical_or(ta, tb).sum()
    iou = float(np.logical_and(ta, tb).sum() / union) if union else 0.0
    return corr, iou


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-root", required=True)
    ap.add_argument("--models-dir", required=True)
    ap.add_argument("--mapping-dir", required=True)
    ap.add_argument("--student", required=True)
    ap.add_argument("--out", default="results")
    ap.add_argument("--per-crop", type=int, default=40)
    ap.add_argument("--figure-rows", type=int, default=6)
    ap.add_argument("--tag", default="gradcam")
    a = ap.parse_args()

    space = common.load_class_space(a.mapping_dir)
    student = keras.models.load_model(a.student, compile=False)
    teachers = {
        c: keras.models.load_model(Path(a.models_dir) / f"{c.capitalize()}_EfficientNetB0.keras", compile=False)
        for c in common.CROPS
    }
    ds = common.build_split(a.data_root, "test", space)
    seen = {c: 0 for c in range(len(common.CROPS))}
    sims, rows = {c: [] for c in common.CROPS}, []
    for x, y, c in ds:
        ci = int(c.numpy())
        if seen[ci] >= a.per_crop:
            continue
        seen[ci] += 1
        crop = common.CROPS[ci]
        y = int(y.numpy())
        xb = x[None]
        local = y - space["offsets"][crop]
        cam_t = heatmap(teachers[crop], xb, local)
        cam_s = heatmap(student, xb, y)
        t_up = tf.image.resize(cam_t[..., None], cam_s.shape[:2]).numpy()[..., 0] if cam_t.shape != cam_s.shape else cam_t
        corr, iou = similarity(t_up, cam_s)
        sims[crop].append((corr, iou))
        if len(rows) < a.figure_rows and seen[ci] == 1:
            rows.append((x.numpy().astype("uint8"), cam_t, cam_s, crop))
        if all(v >= a.per_crop for v in seen.values()):
            break

    summary = {
        crop: {
            "n": len(v),
            "pearson": float(np.mean([s[0] for s in v])) if v else None,
            "top20_iou": float(np.mean([s[1] for s in v])) if v else None,
        }
        for crop, v in sims.items()
    }
    allv = [s for v in sims.values() for s in v]
    summary["all"] = {
        "n": len(allv),
        "pearson": float(np.mean([s[0] for s in allv])),
        "top20_iou": float(np.mean([s[1] for s in allv])),
    }
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{a.tag}.json").write_text(json.dumps(summary, indent=2))

    fig, axes = plt.subplots(len(rows), 3, figsize=(7.2, 2.3 * len(rows)))
    axes = np.atleast_2d(axes)
    for r, (img, ct, cs, crop) in enumerate(rows):
        axes[r, 0].imshow(img)
        axes[r, 0].set_ylabel(crop, fontsize=9)
        for col, cam in ((1, ct), (2, cs)):
            up = tf.image.resize(cam[..., None], (common.IMG, common.IMG)).numpy()[..., 0]
            axes[r, col].imshow(img)
            axes[r, col].imshow(up, cmap="jet", alpha=0.45)
        for col in range(3):
            axes[r, col].set_xticks([])
            axes[r, col].set_yticks([])
    for col, title in enumerate(["Input", "Teacher", "Student"]):
        axes[0, col].set_title(title, fontsize=10)
    fig.tight_layout()
    fig.savefig(out / f"{a.tag}.png", dpi=200)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
