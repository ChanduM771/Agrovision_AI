"""Convert PlantDoc CSV bounding boxes into a YOLOv8 dataset."""

from __future__ import annotations

import argparse
import csv
import io
import re
import subprocess
from collections import defaultdict
from pathlib import Path


SUPPORTED = ("Apple", "Corn", "grape", "Potato", "Tomato")
IMAGE_EXTENSIONS = (".jpg", ".jpeg", ".png", ".bmp", ".JPG", ".JPEG", ".PNG")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=Path("datasets/plantdoc-yolo"))
    return parser.parse_args()


def run_git_show(source: Path, path: str) -> bytes:
    result = subprocess.run(
        ["git", "-C", str(source), "cat-file", "--batch"],
        input=f"HEAD:{path}\n".encode("utf-8"),
        check=True,
        stdout=subprocess.PIPE,
    )
    header_end = result.stdout.find(b"\n")
    header = result.stdout[:header_end].split()
    if len(header) < 3 or header[1] != b"blob":
        raise RuntimeError(f"Git object is not a blob: {path}")
    size = int(header[2])
    content_start = header_end + 1
    return result.stdout[content_start : content_start + size]


def image_path_map(source: Path, split: str) -> dict[str, str]:
    prefix = "TRAIN" if split == "train" else "TEST"
    paths = subprocess.run(
        ["git", "-C", str(source), "ls-tree", "-r", "--name-only", "HEAD", prefix],
        check=True,
        text=True,
        stdout=subprocess.PIPE,
    ).stdout.splitlines()
    return {
        Path(path).stem.lower(): path
        for path in paths
        if Path(path).suffix in IMAGE_EXTENSIONS
    }


def safe_name(name: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", name)


def main() -> None:
    args = parse_args()
    labels_by_split: dict[str, dict[str, list[dict[str, str]]]] = {}
    class_names: set[str] = set()
    image_paths = {split: image_path_map(args.source, split) for split in ("train", "val")}

    for split in ("train", "val"):
        source_csv = "train_labels.csv" if split == "train" else "test_labels.csv"
        rows = csv.DictReader(io.StringIO(run_git_show(args.source, source_csv).decode("utf-8")))
        grouped: dict[str, list[dict[str, str]]] = defaultdict(list)
        for row in rows:
            label = row["class"]
            if not label.startswith(SUPPORTED):
                continue
            grouped[row["filename"]].append(row)
            class_names.add(label)
        labels_by_split[split] = grouped

    ordered_classes = sorted(class_names)
    class_ids = {name: index for index, name in enumerate(ordered_classes)}

    for split, grouped in labels_by_split.items():
        image_dir = args.output / "images" / split
        label_dir = args.output / "labels" / split
        image_dir.mkdir(parents=True, exist_ok=True)
        label_dir.mkdir(parents=True, exist_ok=True)

        for original_name, rows in grouped.items():
            image_path = image_paths[split].get(Path(original_name).stem.lower())
            if image_path is None:
                print(f"Skipping missing image: {split}/{original_name}")
                continue
            image_bytes = run_git_show(args.source, image_path)
            output_name = safe_name(original_name)
            if not output_name.lower().endswith(IMAGE_EXTENSIONS):
                output_name += ".jpg"
            (image_dir / output_name).write_bytes(image_bytes)

            width = float(rows[0]["width"])
            height = float(rows[0]["height"])
            if width <= 0 or height <= 0:
                print(f"Skipping invalid dimensions: {split}/{original_name}")
                continue
            label_path = label_dir / f"{Path(output_name).stem}.txt"
            with label_path.open("w", encoding="utf-8") as labels:
                for row in rows:
                    xmin = float(row["xmin"])
                    ymin = float(row["ymin"])
                    xmax = float(row["xmax"])
                    ymax = float(row["ymax"])
                    center_x = ((xmin + xmax) / 2) / width
                    center_y = ((ymin + ymax) / 2) / height
                    box_width = (xmax - xmin) / width
                    box_height = (ymax - ymin) / height
                    labels.write(
                        f"{class_ids[row['class']]} {center_x:.6f} {center_y:.6f} "
                        f"{box_width:.6f} {box_height:.6f}\n"
                    )

    names_yaml = "\n".join(f"  {index}: {name}" for name, index in class_ids.items())
    data_yaml = f"path: {args.output.resolve().as_posix()}\ntrain: images/train\nval: images/val\nnames:\n{names_yaml}\n"
    (args.output / "data.yaml").write_text(data_yaml, encoding="utf-8")
    print(f"Prepared {len(ordered_classes)} classes in {args.output}")


if __name__ == "__main__":
    main()
