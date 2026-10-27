import argparse
import csv
import json
import statistics
from collections import defaultdict
from pathlib import Path


def mean_std(xs):
    if not xs:
        return None, None
    return statistics.mean(xs), (statistics.stdev(xs) if len(xs) > 1 else None)


def fmt(m, s, pct=True):
    if m is None:
        return "--"
    v = m * 100 if pct else m
    if s is None:
        return f"{v:.2f}"
    return f"{v:.2f} $\\pm$ {s * 100 if pct else s:.2f}"


def load_runs(results):
    runs = []
    for p in sorted((Path(results) / "runs").glob("*/metrics.json")):
        runs.append(json.loads(p.read_text()))
    return runs


def group(runs):
    g = defaultdict(list)
    for r in runs:
        c = r["config"]
        g[(c["student"], c["mode"], c["temperature"], c["alpha"])].append(r)
    return g


def stats(rs, split, key):
    return mean_std([r[split][key] for r in rs])


def bench(results, name):
    p = Path(results) / "benchmarks" / f"{name}.json"
    return json.loads(p.read_text()) if p.exists() else None


def esc(s):
    return s.replace("_", "\\_")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", default="results")
    ap.add_argument("--student", default="mobilenetv3small")
    ap.add_argument("--tables", default="paper/tables")
    a = ap.parse_args()

    runs = [r for r in load_runs(a.results) if r["config"]["student"] == a.student]
    g = group(runs)
    tables = Path(a.tables)
    tables.mkdir(parents=True, exist_ok=True)

    with open(Path(a.results) / "summary.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["student", "mode", "T", "alpha", "n_seeds", "test_acc", "test_acc_std", "test_macro_f1", "test_macro_f1_std", "val_macro_f1", "crop_acc", "routed_acc"])
        for (st, mode, T, al), rs in sorted(g.items(), key=lambda kv: str(kv[0])):
            am, asd = stats(rs, "test", "accuracy")
            fm, fsd = stats(rs, "test", "macro_f1")
            vm, _ = stats(rs, "val", "macro_f1")
            cm, _ = stats(rs, "test", "crop_accuracy")
            rm, _ = stats(rs, "test", "routed_accuracy")
            w.writerow([st, mode, T, al, len(rs), am, asd, fm, fsd, vm, cm, rm])

    kd_groups = {k: v for k, v in g.items() if k[1] == "kd"}
    base_rs = next((v for k, v in g.items() if k[1] == "baseline"), [])
    best_key = max(kd_groups, key=lambda k: statistics.mean(r["val"]["macro_f1"] for r in kd_groups[k])) if kd_groups else None

    teacher_path = Path(a.results) / "teacher" / "metrics.json"
    teacher = json.loads(teacher_path.read_text()) if teacher_path.exists() else None
    rows = []

    def b_cell(b, key, sub=None):
        if not b:
            return "--"
        v = b[key] if sub is None else b[key][sub]
        return f"{v:.2f}"

    if teacher:
        tm = teacher["test"]
        tb = [bench(a.results, f"teacher_{c}") for c in ("apple", "corn", "tomato")]
        tb = [x for x in tb if x]
        if tb:
            size = "/".join(f"{x['keras_mb']:.1f}" for x in tb)
            lat = f"{statistics.mean(x['latency_fp32']['median_ms'] for x in tb):.1f}"
        else:
            size, lat = "--", "--"
        params = sum(teacher["params"].values()) / 1e6
        rows.append(
            f"Teachers (3$\\times$EffNet-B0, crop given) & {params:.2f} & {size} & -- & {lat} & {tm['routed_accuracy']*100:.2f} & {tm['routed_macro_f1']*100:.2f} & -- \\\\"
        )

    def student_row(label, rs, key):
        am, asd = stats(rs, "test", "accuracy")
        fm, fsd = stats(rs, "test", "macro_f1")
        cm, _ = stats(rs, "test", "crop_accuracy")
        b = bench(a.results, rs[0]["name"]) if rs else None
        params = rs[0]["params"] / 1e6
        return (
            f"{label} & {params:.2f} & {b_cell(b, 'tflite_fp32_mb')} & {b_cell(b, 'tflite_int8_mb')} & {b_cell(b, 'latency_fp32', 'median_ms')} & {fmt(am, asd)} & {fmt(fm, fsd)} & {fmt(cm, None)} \\\\"
        )

    if base_rs:
        rows.append(student_row("Student, CE only", base_rs, None))
    if best_key:
        st, mode, T, al = best_key
        rows.append(student_row(f"Student + KD ($T$={T:g}, $\\alpha$={al:g})", kd_groups[best_key], best_key))

    main_tex = (
        "\\begin{table*}[t]\n\\centering\n\\caption{Teacher vs.\\ student on the locked test set. Teachers need the crop as input; students infer crop and disease jointly. Latency: single CPU thread, TFLite fp32, median. Mean $\\pm$ std over seeds where more than one seed was run.}\n\\label{tab:main}\n"
        "\\begin{tabular}{lrrrrrrr}\n\\hline\nModel & Params (M) & fp32 (MB) & int8 (MB) & Latency (ms) & Acc (\\%) & Macro-F1 (\\%) & Crop acc (\\%) \\\\\n\\hline\n"
        + "\n".join(rows)
        + "\n\\hline\n\\end{tabular}\n\\end{table*}\n"
    )
    (tables / "main.tex").write_text(main_tex)

    def sweep(title, label, items, col):
        lines = []
        for k, rs in items:
            am, asd = stats(rs, "test", "accuracy")
            fm, fsd = stats(rs, "test", "macro_f1")
            lines.append(f"{k:g} & {len(rs)} & {fmt(am, asd)} & {fmt(fm, fsd)} \\\\")
        return (
            f"\\begin{{table}}[t]\n\\centering\n\\caption{{{title}}}\n\\label{{{label}}}\n\\begin{{tabular}}{{rrrr}}\n\\hline\n{col} & Seeds & Acc (\\%) & Macro-F1 (\\%) \\\\\n\\hline\n"
            + "\n".join(lines)
            + "\n\\hline\n\\end{tabular}\n\\end{table}\n"
        )

    t_items = sorted(((k[2], v) for k, v in kd_groups.items() if k[3] == 0.5), key=lambda kv: kv[0])
    a_items = sorted(((k[3], v) for k, v in kd_groups.items() if k[2] == 4.0), key=lambda kv: kv[0])
    (tables / "ablation_temperature.tex").write_text(
        sweep("Effect of distillation temperature ($\\alpha=0.5$).", "tab:abl-t", t_items, "$T$")
    )
    (tables / "ablation_alpha.tex").write_text(
        sweep("Effect of the CE weight $\\alpha$ ($T=4$).", "tab:abl-a", a_items, "$\\alpha$")
    )

    macros = []
    if best_key:
        rs = kd_groups[best_key]
        fm, _ = stats(rs, "test", "macro_f1")
        am, _ = stats(rs, "test", "accuracy")
        macros += [f"\\renewcommand{{\\KDAcc}}{{{am*100:.2f}}}", f"\\renewcommand{{\\KDFone}}{{{fm*100:.2f}}}"]
        macros += [f"\\renewcommand{{\\KDTemp}}{{{best_key[2]:g}}}", f"\\renewcommand{{\\KDAlpha}}{{{best_key[3]:g}}}"]
    if base_rs:
        fm, _ = stats(base_rs, "test", "macro_f1")
        macros.append(f"\\renewcommand{{\\BaseFone}}{{{fm*100:.2f}}}")
    if teacher:
        macros.append(f"\\renewcommand{{\\TeacherFone}}{{{teacher['test']['routed_macro_f1']*100:.2f}}}")
    (tables / "macros.tex").write_text("\n".join(macros) + "\n")
    print(f"wrote tables to {tables}; best KD config: {best_key}")


if __name__ == "__main__":
    main()
