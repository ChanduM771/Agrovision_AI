# What's different in this copy

Rebuilt from https://github.com/ChanduM771/avai (main branch) with:

1. **`vision-model/apps/api/models/yolo_lesion.pt` replaced** with your
   new YOLOv8n training run (`best.pt` from `Untitled0.ipynb`).
   - Old weights: trained on PlantDoc, 19 real class names across 5 crops
     (e.g. "Tomato Early blight leaf").
   - New weights: your tomato-focused run, 10 classes, still labeled
     `class0`-`class9` — **fix these names before relying on `/predict`
     output**, or downstream code (RAG prompt, response schema) will show
     `class3` instead of a real disease name.
2. **`vision-model/training-run/`** — added, holds your `last.pt`
   checkpoint and the original `Untitled0.ipynb` notebook for provenance.
3. **Dropped `vision-model/datasets/`** (610MB raw PlantDoc data) and
   `vision-model/runs/` (49MB training logs) — not needed to run the app,
   only to retrain.
4. **Dropped root `AgroVision-V1-models/`** — verified byte-identical to
   `vision-model/apps/api/models/v1/`, so it was a duplicate already
   wired into the pipeline.

## To push this as your repo

```bash
cd avai-new
git init
git add .
git commit -m "Rebuild with new tomato-focused lesion detector"
git remote add origin https://github.com/ChanduM771/avai.git
git push -u origin main --force   # only if you intend to overwrite the existing repo
```

(`--force` will overwrite history — drop it and use a new branch/repo
name if you want to keep the original commits.)
