# YOLOv8 training

The API expects trained detector weights at:

`apps/api/models/yolo_lesion.pt`

YOLO requires bounding-box labels. A classification folder with one disease
label per image cannot train this detector.

## Dataset layout

```text
yolo-dataset/
  images/train/
  images/val/
  labels/train/
  labels/val/
  data.yaml
```

Each image needs a matching label file. Each label line is:

```text
class_id center_x center_y width height
```

Coordinates are normalized to 0-1. Example `data.yaml`:

```yaml
path: D:/datasets/yolo-dataset
train: images/train
val: images/val
names:
  0: bacterial_spot
  1: early_blight
  2: late_blight
  3: leaf_mold
```

## Train

From the `vision-model` directory, install the API requirements and run:

```powershell
cd "D:\agrovision-organized (1)\vision-model"
.\apps\api\venv\Scripts\python.exe -m pip install -r .\apps\api\requirements.txt
.\apps\api\venv\Scripts\python.exe .\train_yolo.py --data "D:/datasets/yolo-dataset/data.yaml"
```

The script trains from `yolov8n.pt` and automatically copies the best checkpoint
to `apps/api/models/yolo_lesion.pt`.

Restart the vision API after training:

```powershell
cd "D:\agrovision-organized (1)\vision-model\apps\api"
.\venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000 --reload
```
