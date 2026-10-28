# AgroVision KD — teacher-student distillation pipeline

Distils the three crop-specific EfficientNet-B0 teachers (apple, corn, tomato) into one unified MobileNet student that predicts crop and disease in a single pass.

## Data layout

```
data/{apple,corn,tomato}/{train,val,test}/<class_folder>/*.jpg
```

Class folder names must match the keys in `class_mappings/*.json` from the models repo. Use the same locked splits the teachers were evaluated on.

## Setup

```
pip install -r requirements.txt
```

Use a GPU (Colab T4 is enough). CPU-only works for smoke tests; keep `--batch-size` small on low-RAM machines.

## Run everything

```
python -m kd.run_all --data-root data --models-dir ../models/models --mapping-dir ../models/class_mappings --epochs 20
```

Runs, in order: teacher evaluation, teacher benchmarks, baseline (CE only) and KD students, temperature and alpha ablations, TFLite benchmarks, Grad-CAM comparison, and LaTeX tables into `paper/tables/`. It is resumable: finished runs are skipped.

Defaults: 3 seeds for baseline and main KD config (T=4, alpha=0.5), 1 seed for ablations (T in 1,2,8; alpha in 0.3,0.7,0.9). Use `--ablation-seeds 3` if compute allows.

## Individual steps

| Step | Command |
|---|---|
| Teacher metrics | `python -m kd.teachers ...` |
| Train one student | `python -m kd.train --mode kd --temperature 4 --alpha 0.5 --seed 0 ...` |
| Benchmark | `python -m kd.benchmark --model <.keras> --name <n> ...` |
| Grad-CAM | `python -m kd.gradcam --student <.keras> ...` |
| Tables | `python -m kd.aggregate --results results` |

## After training: ship the student

```
python -m kd.export_student --student results/runs/<best_run>/student.keras --mapping-dir ../models/class_mappings --out ../web-app/backend/student_model
```

Then start the backend with `STUDENT_MODEL_DIR=student_model` (and `pip install -r requirements-student.txt`). `/api/diagnose` serves the student locally when configured; otherwise it uses the crop classifier and disease models in `Agrovision/AgroVision_Models/`, then falls back to the old `VISION_API_URL` service if those model files are absent. `/api/health` reports which backend is active.

## Method notes

- Loss: `alpha * CE(y, s) + (1 - alpha) * T^2 * KL(t_T || s_T)`. alpha is the weight on the hard-label CE; alpha=1 is the baseline.
- Teacher outputs are softmax probabilities; log-probs are used as logits. Temperature softening is applied over the teacher's own crop classes only, then embedded in the unified label space (other crops get zero mass).
- `--teacher-mode cached` (default) precomputes teacher probabilities once on un-augmented training images, which makes ablations cheap. `online` recomputes them on the augmented batch (3 teacher forward passes per step, slower, exact).
- Model selection uses validation macro-F1 only. The test set is evaluated once per run, after selection.
- Reported metrics: unified accuracy and macro-F1 (student infers crop), crop accuracy, and routed accuracy (prediction restricted to the true crop, comparable with the teachers).
- Seeds set Python, NumPy and TensorFlow RNGs. GPU kernels can still be non-deterministic, so expect small run-to-run variation.

## Status

The code was smoke-tested end to end on synthetic noise images (teacher eval, baseline and KD training, TFLite benchmarks, Grad-CAM, table generation). No real results exist until you run it on your dataset.

## Known gaps

- RAG vs no-RAG evaluation is not included (needs your Gemini key and a question set).
- The exported student model remains optional; the local crop and disease models are the default diagnosis path.
- No license file yet; pick one before making the repo public.
- Verify every citation in `paper/main.tex` before submitting.
