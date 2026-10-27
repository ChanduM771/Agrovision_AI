import argparse
import json
import shutil
import tempfile
import time
from pathlib import Path

import keras
import numpy as np
import tensorflow as tf

from . import common


def to_tflite(model, quantize):
    tmp = tempfile.mkdtemp()
    try:
        model.export(tmp, verbose=False)
        conv = tf.lite.TFLiteConverter.from_saved_model(tmp)
        if quantize:
            conv.optimizations = [tf.lite.Optimize.DEFAULT]
        return conv.convert()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def interpreter(blob, threads):
    it = tf.lite.Interpreter(model_content=blob, num_threads=threads)
    it.allocate_tensors()
    return it, it.get_input_details()[0], it.get_output_details()[0]


def latency_ms(blob, runs, warmup, threads):
    it, inp, out = interpreter(blob, threads)
    x = np.random.rand(*inp["shape"]).astype(np.float32) * 255.0
    for _ in range(warmup):
        it.set_tensor(inp["index"], x)
        it.invoke()
    times = []
    for _ in range(runs):
        it.set_tensor(inp["index"], x)
        t = time.perf_counter()
        it.invoke()
        times.append((time.perf_counter() - t) * 1000.0)
    return {"median_ms": float(np.median(times)), "p95_ms": float(np.percentile(times, 95))}


def tflite_eval(blob, ds, space, limit):
    it, inp, out = interpreter(blob, 1)
    count = {"i": 0}

    def predict(x, c):
        scores = []
        for img in x.numpy():
            it.set_tensor(inp["index"], img[None].astype(np.float32))
            it.invoke()
            scores.append(it.get_tensor(out["index"])[0])
            count["i"] += 1
        return np.stack(scores)

    limited = ds.take(limit) if limit else ds
    return common.evaluate(predict, limited, space)


def benchmark(model_path, name, out_dir, runs=100, warmup=10, threads=1, data_root=None, mapping_dir=None, limit_batches=0):
    model = keras.models.load_model(model_path, compile=False)
    fp32 = to_tflite(model, False)
    int8 = to_tflite(model, True)
    result = {
        "name": name,
        "params": int(model.count_params()),
        "keras_mb": Path(model_path).stat().st_size / 1e6,
        "tflite_fp32_mb": len(fp32) / 1e6,
        "tflite_int8_mb": len(int8) / 1e6,
        "latency_fp32": latency_ms(fp32, runs, warmup, threads),
        "latency_int8": latency_ms(int8, runs, warmup, threads),
        "threads": threads,
    }
    if data_root:
        space = common.load_class_space(mapping_dir)
        ds = common.build_split(data_root, "test", space, batch_size=32)
        keep = ("accuracy", "macro_f1", "routed_accuracy", "crop_accuracy")
        for tag, blob in (("fp32", fp32), ("int8", int8)):
            m = tflite_eval(blob, ds, space, limit_batches)
            result[f"tflite_{tag}"] = {k: m[k] for k in keep}
    out = Path(out_dir) / "benchmarks"
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{name}.json").write_text(json.dumps(result, indent=2))
    print(json.dumps(result, indent=2))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--name", required=True)
    ap.add_argument("--out", default="results")
    ap.add_argument("--runs", type=int, default=100)
    ap.add_argument("--threads", type=int, default=1)
    ap.add_argument("--data-root")
    ap.add_argument("--mapping-dir")
    ap.add_argument("--limit-batches", type=int, default=0)
    a = ap.parse_args()
    benchmark(a.model, a.name, a.out, a.runs, 10, a.threads, a.data_root, a.mapping_dir, a.limit_batches)


if __name__ == "__main__":
    main()
