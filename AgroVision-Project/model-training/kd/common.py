import json
import os
import random
from pathlib import Path

import numpy as np
import tensorflow as tf
from sklearn.metrics import (balanced_accuracy_score, confusion_matrix,
                             f1_score)

CROPS = ["apple", "corn", "tomato"]
IMG = 224


def set_seed(seed):
    os.environ["PYTHONHASHSEED"] = str(seed)
    random.seed(seed)
    np.random.seed(seed)
    tf.random.set_seed(seed)


def load_class_space(mapping_dir):
    names, offsets, unified = {}, {}, []
    offset = 0
    for crop in CROPS:
        raw = json.loads((Path(mapping_dir) / f"{crop}_class_mapping.json").read_text())
        ordered = [k for k, _ in sorted(raw.items(), key=lambda kv: kv[1])]
        names[crop] = ordered
        offsets[crop] = offset
        unified += ordered
        offset += len(ordered)
    crop_of_class = np.concatenate(
        [np.full(len(names[c]), i, dtype=np.int32) for i, c in enumerate(CROPS)]
    )
    return {
        "names": names,
        "offsets": offsets,
        "unified": unified,
        "crop_of_class": crop_of_class,
        "num_classes": len(unified),
    }


def build_split(data_root, split, space, batch_size=None, shuffle=False, seed=0):
    parts = []
    for ci, crop in enumerate(CROPS):
        folder = Path(data_root) / crop / split
        if not folder.is_dir():
            raise FileNotFoundError(f"missing {folder}; expected {{data_root}}/{{crop}}/{{split}}/{{class}}/*.jpg")
        ds = tf.keras.utils.image_dataset_from_directory(
            folder,
            labels="inferred",
            label_mode="int",
            class_names=space["names"][crop],
            image_size=(IMG, IMG),
            batch_size=None,
            shuffle=False,
            interpolation="bilinear",
        )
        offset = space["offsets"][crop]

        def tag(x, y, offset=offset, ci=ci):
            return tf.cast(x, tf.float32), tf.cast(y, tf.int32) + offset, tf.constant(ci, tf.int32)

        parts.append(ds.map(tag, num_parallel_calls=tf.data.AUTOTUNE))
    ds = parts[0]
    for p in parts[1:]:
        ds = ds.concatenate(p)
    if shuffle:
        ds = ds.shuffle(4096, seed=seed, reshuffle_each_iteration=True)
    if batch_size:
        ds = ds.batch(batch_size).prefetch(tf.data.AUTOTUNE)
    return ds


def evaluate(predict, ds, space):
    coc = space["crop_of_class"]
    k = space["num_classes"]
    ys, ps, prs, cs = [], [], [], []
    for x, y, c in ds:
        s = np.asarray(predict(x, c))
        y, c = y.numpy(), c.numpy()
        routed = np.where(coc[None, :] == c[:, None], s, -np.inf)
        ys.append(y)
        cs.append(c)
        ps.append(s.argmax(-1))
        prs.append(routed.argmax(-1))
    y, p, pr, c = map(np.concatenate, (ys, ps, prs, cs))
    labels = list(range(k))
    return {
        "n": int(len(y)),
        "accuracy": float((p == y).mean()),
        "macro_f1": float(f1_score(y, p, labels=labels, average="macro", zero_division=0)),
        "weighted_f1": float(f1_score(y, p, labels=labels, average="weighted", zero_division=0)),
        "balanced_accuracy": float(balanced_accuracy_score(y, p)),
        "crop_accuracy": float((coc[p] == coc[y]).mean()),
        "routed_accuracy": float((pr == y).mean()),
        "routed_macro_f1": float(f1_score(y, pr, labels=labels, average="macro", zero_division=0)),
        "per_class_f1": f1_score(y, p, labels=labels, average=None, zero_division=0).tolist(),
        "confusion": confusion_matrix(y, p, labels=labels).tolist(),
    }
