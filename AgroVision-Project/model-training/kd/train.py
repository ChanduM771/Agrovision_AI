import argparse
import json
import time
from pathlib import Path

import keras
import numpy as np
import tensorflow as tf

from . import common
from .models import STUDENTS, build_student
from .teachers import Teachers


def soft_targets(p, crop, crop_of_class, temperature):
    mask = tf.equal(crop_of_class[None, :], crop[:, None])
    logp = tf.math.log(tf.clip_by_value(p, 1e-8, 1.0))
    logits = tf.where(mask, logp, tf.fill(tf.shape(logp), -1e9))
    return tf.nn.softmax(logits / temperature, axis=-1)


def compute_loss(s_logits, y, p, crop, crop_of_class, temperature, alpha, use_kd):
    ce = tf.reduce_mean(keras.losses.sparse_categorical_crossentropy(y, s_logits, from_logits=True))
    if not use_kd:
        return ce, ce, tf.constant(0.0)
    t = soft_targets(p, crop, crop_of_class, temperature)
    log_s = tf.nn.log_softmax(s_logits / temperature, axis=-1)
    log_t = tf.math.log(tf.clip_by_value(t, 1e-8, 1.0))
    kd = tf.reduce_mean(tf.reduce_sum(t * (log_t - log_s), axis=-1)) * temperature**2
    return alpha * ce + (1.0 - alpha) * kd, ce, kd


def cached_teacher_probs(args, space, teachers):
    cache = Path(args.cache_dir) / "teacher_train_probs.npy"
    base = common.build_split(args.data_root, "train", space)
    n = int(sum(1 for _ in base))
    if cache.exists():
        arr = np.load(cache)
        if arr.shape == (n, space["num_classes"]):
            return arr
    chunks = []
    for x, _, c in base.batch(args.batch_size):
        chunks.append(teachers.probs(x, c).numpy())
    arr = np.concatenate(chunks).astype(np.float32)
    cache.parent.mkdir(parents=True, exist_ok=True)
    np.save(cache, arr)
    return arr


def run(args):
    common.set_seed(args.seed)
    space = common.load_class_space(args.mapping_dir)
    k = space["num_classes"]
    coc = tf.constant(space["crop_of_class"], tf.int32)
    use_kd = args.mode == "kd"
    name = f"{args.student}_baseline_s{args.seed}" if not use_kd else (
        f"{args.student}_kd_T{args.temperature:g}_a{args.alpha:g}_s{args.seed}"
    )
    out = Path(args.out) / "runs" / name
    if (out / "metrics.json").exists():
        print(f"skip {name}")
        return
    out.mkdir(parents=True, exist_ok=True)

    teachers = Teachers(args.models_dir, space) if use_kd else None
    base = common.build_split(args.data_root, "train", space)
    n_train = int(sum(1 for _ in base))
    if use_kd and args.teacher_mode == "cached":
        probs = cached_teacher_probs(args, space, teachers)
        ds = tf.data.Dataset.zip((base, tf.data.Dataset.from_tensor_slices(probs)))
        ds = ds.map(lambda b, p: (b[0], b[1], b[2], p))
    else:
        zeros = tf.zeros((k,), tf.float32)
        ds = base.map(lambda x, y, c: (x, y, c, zeros))
    train_ds = ds.shuffle(4096, seed=args.seed, reshuffle_each_iteration=True).batch(args.batch_size).prefetch(tf.data.AUTOTUNE)
    val_ds = common.build_split(args.data_root, "val", space, batch_size=args.batch_size)
    test_ds = common.build_split(args.data_root, "test", space, batch_size=args.batch_size)

    student = build_student(args.student, k, pretrained=not args.no_pretrained)
    steps = int(np.ceil(n_train / args.batch_size)) * args.epochs
    schedule = keras.optimizers.schedules.CosineDecay(args.lr, steps)
    opt = keras.optimizers.Adam(schedule)
    augment = keras.Sequential(
        [
            keras.layers.RandomFlip("horizontal"),
            keras.layers.RandomRotation(0.08),
            keras.layers.RandomZoom(0.10),
            keras.layers.RandomContrast(0.10),
        ]
    )
    online = use_kd and args.teacher_mode == "online"

    @tf.function
    def train_step(x, y, c, p):
        xa = augment(x, training=True)
        if online:
            p = teachers.probs(xa, c)
        with tf.GradientTape() as tape:
            logits = student(xa, training=True)
            loss, ce, kd = compute_loss(logits, y, p, c, coc, args.temperature, args.alpha, use_kd)
        grads = tape.gradient(loss, student.trainable_variables)
        opt.apply_gradients(zip(grads, student.trainable_variables))
        return loss, ce, kd

    predict = lambda x, c: student(x, training=False)
    history, best_f1, best_weights, best_epoch = [], -1.0, None, -1
    t0 = time.time()
    for epoch in range(args.epochs):
        losses = []
        for x, y, c, p in train_ds:
            loss, ce, kd = train_step(x, y, c, p)
            losses.append([float(loss), float(ce), float(kd)])
        val = common.evaluate(predict, val_ds, space)
        row = {
            "epoch": epoch,
            "loss": float(np.mean([l[0] for l in losses])),
            "ce": float(np.mean([l[1] for l in losses])),
            "kd": float(np.mean([l[2] for l in losses])),
            "val_accuracy": val["accuracy"],
            "val_macro_f1": val["macro_f1"],
        }
        history.append(row)
        print(json.dumps(row))
        if val["macro_f1"] > best_f1:
            best_f1, best_epoch, best_weights = val["macro_f1"], epoch, student.get_weights()
    train_seconds = time.time() - t0

    student.set_weights(best_weights)
    val = common.evaluate(predict, val_ds, space)
    test = common.evaluate(predict, test_ds, space)
    student.save(out / "student.keras")
    (out / "metrics.json").write_text(
        json.dumps(
            {
                "name": name,
                "config": {
                    "student": args.student,
                    "mode": args.mode,
                    "temperature": args.temperature if use_kd else None,
                    "alpha": args.alpha if use_kd else None,
                    "seed": args.seed,
                    "epochs": args.epochs,
                    "batch_size": args.batch_size,
                    "lr": args.lr,
                    "teacher_mode": args.teacher_mode if use_kd else None,
                    "pretrained": not args.no_pretrained,
                },
                "best_epoch": best_epoch,
                "train_seconds": train_seconds,
                "params": int(student.count_params()),
                "val": val,
                "test": test,
                "history": history,
            },
            indent=2,
        )
    )
    print(f"{name}: test acc {test['accuracy']:.4f} macro-F1 {test['macro_f1']:.4f}")


def parse(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-root", required=True)
    ap.add_argument("--models-dir", required=True)
    ap.add_argument("--mapping-dir", required=True)
    ap.add_argument("--out", default="results")
    ap.add_argument("--cache-dir", default="results/cache")
    ap.add_argument("--student", default="mobilenetv3small", choices=STUDENTS)
    ap.add_argument("--mode", default="kd", choices=["baseline", "kd"])
    ap.add_argument("--teacher-mode", default="cached", choices=["cached", "online"])
    ap.add_argument("--temperature", type=float, default=4.0)
    ap.add_argument("--alpha", type=float, default=0.5)
    ap.add_argument("--epochs", type=int, default=20)
    ap.add_argument("--batch-size", type=int, default=32)
    ap.add_argument("--lr", type=float, default=1e-3)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--no-pretrained", action="store_true")
    return ap.parse_args(argv)


if __name__ == "__main__":
    run(parse())
