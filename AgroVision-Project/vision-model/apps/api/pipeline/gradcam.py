"""Grad-CAM heatmap — diagram stage: 'Grad-CAM heatmap (highlight
disease region)'. Needs the trained classification model itself
(hooks into its conv layers), so this activates the same moment
classification.py does.
"""
from PIL import Image

from .errors import ModelNotTrainedError
from .classification import _weights_present


def generate_heatmap(img: Image.Image, disease: str) -> str:
    """Returns a base64-encoded PNG overlay."""
    if not _weights_present("efficientnetv2.pt"):
        raise ModelNotTrainedError("Grad-CAM (needs trained EfficientNetV2)")
    # TODO: register forward/backward hooks on the last conv block,
    # compute the class activation map for `disease`, overlay on img,
    # encode as base64 PNG.
    raise NotImplementedError
