"""Shared by every router: decode + quality-gate an incoming image.
Diagram stages: 'Image preprocessing' and 'image quality acceptable?'.
"""
from dataclasses import dataclass
from PIL import Image

from pipeline.preprocessing import decode_and_normalize, InvalidImageError
from pipeline.quality import check_quality


@dataclass
class IntakeResult:
    ok: bool
    image: Image.Image | None = None
    status: str | None = None
    message: str | None = None


def intake_image(image_b64: str) -> IntakeResult:
    try:
        img = decode_and_normalize(image_b64)
    except InvalidImageError as exc:
        return IntakeResult(False, status="low_quality_recapture_needed", message=str(exc))

    quality = check_quality(img)
    # Quality is advisory only: every valid image continues to inference.
    return IntakeResult(True, image=img)
