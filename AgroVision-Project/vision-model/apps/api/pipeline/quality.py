"""Image quality gate — diagram stage: 'image quality acceptable?'.
Pure heuristics, no trained model needed: blur (Laplacian variance)
and exposure (mean brightness) checks. Runs right after preprocessing
and before any model sees the image, so a bad photo never wastes a
classification/detection pass.
"""
from dataclasses import dataclass
import numpy as np
from PIL import Image, ImageFilter

BLUR_VARIANCE_THRESHOLD = 500.0
DARK_MEAN_THRESHOLD = 40
BRIGHT_MEAN_THRESHOLD = 220


@dataclass
class QualityResult:
    ok: bool
    reason: str | None = None


def _laplacian_variance(gray: Image.Image) -> float:
    edges = gray.filter(ImageFilter.FIND_EDGES)
    arr = np.asarray(edges, dtype=np.float64)
    return float(arr.var())


def check_quality(img: Image.Image) -> QualityResult:
    gray = img.convert("L")

    variance = _laplacian_variance(gray)
    if variance < BLUR_VARIANCE_THRESHOLD:
        return QualityResult(False, "Photo looks blurry — hold steady and retake.")

    mean_brightness = float(np.asarray(gray, dtype=np.float64).mean())
    if mean_brightness < DARK_MEAN_THRESHOLD:
        return QualityResult(False, "Photo is too dark — retake in better light.")
    if mean_brightness > BRIGHT_MEAN_THRESHOLD:
        return QualityResult(False, "Photo is overexposed — avoid direct glare.")

    return QualityResult(True)
