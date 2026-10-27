import argparse
import subprocess
import sys
from pathlib import Path


def sh(*parts):
    print(">", " ".join(map(str, parts)))
    subprocess.run([sys.executable, "-m", *map(str, parts)], check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-root", required=True)
    ap.add_argument("--models-dir", required=True)
    ap.add_argument("--mapping-dir", required=True)
    ap.add_argument("--out", default="results")
    ap.add_argument("--student", default="mobilenetv3small")
    ap.add_argument("--epochs", type=int, default=20)
    ap.add_argument("--main-seeds", type=int, default=3)
    ap.add_argument("--ablation-seeds", type=int, default=1)
    ap.add_argument("--teacher-mode", default="cached")
    ap.add_argument("--no-pretrained", action="store_true")
    ap.add_argument("--tables", default="paper/tables")
    a = ap.parse_args()

    common = ["--data-root", a.data_root, "--models-dir", a.models_dir, "--mapping-dir", a.mapping_dir, "--out", a.out, "--cache-dir", f"{a.out}/cache"]

    def train(mode, seed, T=4.0, alpha=0.5):
        cmd = ["kd.train", *common, "--student", a.student, "--mode", mode, "--seed", seed, "--epochs", a.epochs,
               "--teacher-mode", a.teacher_mode, "--temperature", T, "--alpha", alpha]
        if a.no_pretrained:
            cmd.append("--no-pretrained")
        sh(*cmd)

    sh("kd.teachers", "--data-root", a.data_root, "--models-dir", a.models_dir, "--mapping-dir", a.mapping_dir, "--out", a.out)
    for c in ("apple", "corn", "tomato"):
        sh("kd.benchmark", "--model", f"{a.models_dir}/{c.capitalize()}_EfficientNetB0.keras", "--name", f"teacher_{c}", "--out", a.out)

    for seed in range(a.main_seeds):
        train("baseline", seed)
        train("kd", seed)
    for T in (1.0, 2.0, 8.0):
        for seed in range(a.ablation_seeds):
            train("kd", seed, T=T)
    for alpha in (0.3, 0.7, 0.9):
        for seed in range(a.ablation_seeds):
            train("kd", seed, alpha=alpha)

    for name in (f"{a.student}_baseline_s0", f"{a.student}_kd_T4_a0.5_s0"):
        sh("kd.benchmark", "--model", f"{a.out}/runs/{name}/student.keras", "--name", name, "--out", a.out,
           "--data-root", a.data_root, "--mapping-dir", a.mapping_dir)

    sh("kd.gradcam", "--data-root", a.data_root, "--models-dir", a.models_dir, "--mapping-dir", a.mapping_dir,
       "--student", f"{a.out}/runs/{a.student}_kd_T4_a0.5_s0/student.keras", "--out", a.out, "--tag", "gradcam_kd")
    sh("kd.gradcam", "--data-root", a.data_root, "--models-dir", a.models_dir, "--mapping-dir", a.mapping_dir,
       "--student", f"{a.out}/runs/{a.student}_baseline_s0/student.keras", "--out", a.out, "--tag", "gradcam_baseline")
    sh("kd.aggregate", "--results", a.out, "--student", a.student, "--tables", a.tables)


if __name__ == "__main__":
    main()
