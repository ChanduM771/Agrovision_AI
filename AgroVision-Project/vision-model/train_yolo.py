"""Train a YOLOv8 lesion detector and install its best weights for the API.

Example:
    python train_yolo.py --data D:/datasets/yolo-dataset/data.yaml
"""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path

from ultralytics import YOLO


PROJECT_ROOT = Path(__file__).parent
API_MODEL_DIR = PROJECT_ROOT / "apps" / "api" / "models"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Train the AgroVision YOLOv8 detector")
    parser.add_argument("--data", required=True, type=Path, help="Path to a YOLO data.yaml file")
    parser.add_argument("--model", default="yolov8n.pt", help="Base YOLOv8 weights")
    parser.add_argument("--epochs", default=100, type=int)
    parser.add_argument("--imgsz", default=640, type=int)
    parser.add_argument("--batch", default=8, type=int)
    parser.add_argument("--project", type=Path, default=PROJECT_ROOT / "runs")
    parser.add_argument("--name", default="agrovision-yolo")
    return parser.parse_args()


def validate_data_file(data_path: Path) -> None:
    if not data_path.is_file():
        raise SystemExit(f"Dataset config not found: {data_path}")
    text = data_path.read_text(encoding="utf-8")
    for required in ("train:", "val:", "names:"):
        if required not in text:
            raise SystemExit(f"{data_path} must define '{required}'")


def main() -> None:
    args = parse_args()
    validate_data_file(args.data)

    model = YOLO(args.model)
    result = model.train(
        data=str(args.data),
        epochs=args.epochs,
        imgsz=args.imgsz,
        batch=args.batch,
        project=str(args.project),
        name=args.name,
    )

    best_weights = Path(result.save_dir) / "weights" / "best.pt"
    if not best_weights.is_file():
        raise SystemExit(f"Training completed without best.pt: {best_weights}")

    API_MODEL_DIR.mkdir(parents=True, exist_ok=True)
    destination = API_MODEL_DIR / "yolo_lesion.pt"
    shutil.copy2(best_weights, destination)
    print(f"Installed trained detector: {destination}")


if __name__ == "__main__":
    main()
