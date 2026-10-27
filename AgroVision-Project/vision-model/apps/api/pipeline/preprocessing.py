"""Image preprocessing — resize, normalize, format check.
Diagram stage: 'Image preprocessing (Resize normalize format check)'.
"""
import base64
import io
from PIL import Image, UnidentifiedImageError

TARGET_SIZE = (384, 384)
ALLOWED_FORMATS = {"JPEG", "PNG"}


class InvalidImageError(Exception):
    pass


def decode_and_normalize(image_b64: str) -> Image.Image:
    """Decodes base64 input, validates format, and resizes to the
    model's expected input size. Raises InvalidImageError with a
    farmer-facing message on bad input."""
    try:
        raw = base64.b64decode(image_b64, validate=True)
    except Exception as exc:
        raise InvalidImageError("Couldn't read the uploaded image.") from exc

    try:
        img = Image.open(io.BytesIO(raw))
        img.load()
    except UnidentifiedImageError as exc:
        raise InvalidImageError("File isn't a valid JPEG or PNG.") from exc

    if img.format not in ALLOWED_FORMATS:
        raise InvalidImageError("Please upload a JPEG or PNG photo.")

    img = img.convert("RGB")
    img = img.resize(TARGET_SIZE, Image.BILINEAR)
    return img
