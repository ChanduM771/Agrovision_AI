"""YOLO visualization — diagram stage: 'YOLO visualization (Overlay
bounding boxes on image)'. Pure drawing code, no model needed — takes
whatever detect_lesions() in detection.py returns and draws it.
"""
import base64
import io
from PIL import Image, ImageDraw

from .detection import Detection

BOX_COLOR = (231, 167, 60)  # matches the web-app turmeric accent


def draw_boxes(img: Image.Image, boxes: list[Detection]) -> str:
    """Returns a base64-encoded PNG with normalized boxes drawn on img."""
    overlay = img.copy()
    draw = ImageDraw.Draw(overlay)
    w, h = overlay.size

    for box in boxes:
        x0, y0 = box.x * w, box.y * h
        x1, y1 = x0 + box.w * w, y0 + box.h * h
        draw.rectangle([x0, y0, x1, y1], outline=BOX_COLOR, width=3)
        draw.text((x0, max(0, y0 - 12)), f"{box.label} {box.confidence:.0%}", fill=BOX_COLOR)

    buf = io.BytesIO()
    overlay.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("ascii")
