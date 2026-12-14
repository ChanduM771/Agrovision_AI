"""Local crop detection and crop-specific disease inference."""

import io
import json
import logging
import os
import tempfile
import threading
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageEnhance, ImageOps, UnidentifiedImageError

logger = logging.getLogger(__name__)

MODEL_DIR = (
    Path(__file__).resolve().parents[2]
    / "Agrovision"
    / "AgroVision_Models"
)
MODELS_DIR = MODEL_DIR / "models"
MAPPINGS_DIR = MODEL_DIR / "class_mappings"
CROP_CLASS_ORDER = ("apple", "corn", "potato", "tomato")
IMAGE_SIZE = (224, 224)
MAX_IMAGE_SIZE = 5 * 1024 * 1024
MIN_CONFIDENCE = 0.5
LOW_LIGHT_MEAN = 45
OVEREXPOSED_MEAN = 220
BLUR_LAPLACIAN_VARIANCE = 40

_lock = threading.Lock()
_models = None


def available() -> bool:
    """Return whether all local model files and class mappings exist."""
    required = [
        MODELS_DIR / f"{crop.title()}_EfficientNetB0.keras"
        for crop in CROP_CLASS_ORDER
    ]
    required.extend(
        MAPPINGS_DIR / f"{crop}_class_mapping.json"
        for crop in CROP_CLASS_ORDER
    )
    if not all(path.is_file() for path in required):
        return False

    crop_model_path = MODELS_DIR / "best_crop_classifier.keras"
    if crop_model_path.is_file():
        return True
    return (
        crop_model_path.is_dir()
        and (crop_model_path / "config.json").is_file()
        and (crop_model_path / "metadata.json").is_file()
        and (crop_model_path / "model.weights.h5").is_file()
    )


def _load_model(keras, model_path: Path):
    """Load a Keras bundle, repacking an extracted .keras directory if needed."""
    if not model_path.is_dir():
        return keras.models.load_model(model_path, compile=False)

    with tempfile.TemporaryDirectory(prefix="agrovision-model-") as temp_dir:
        archive_path = Path(temp_dir) / model_path.name
        with zipfile.ZipFile(archive_path, "w", zipfile.ZIP_DEFLATED) as archive:
            for item in model_path.rglob("*"):
                if item.is_file():
                    archive.write(item, item.relative_to(model_path).as_posix())
        return keras.models.load_model(archive_path, compile=False)


def _load_models():
    global _models
    with _lock:
        if _models is not None:
            return _models

        if not available():
            raise RuntimeError(
                f"AgroVision model files were not found under {MODEL_DIR}"
            )

        os.environ["KERAS_BACKEND"] = "torch"
        try:
            import keras
        except ImportError as exc:
            raise RuntimeError(
                "The local AgroVision models require Keras and PyTorch. "
                "Install the web-app backend requirements."
            ) from exc

        disease_models = {}
        feature_models = {}
        class_names = {}
        feature_sizes = []

        for crop in CROP_CLASS_ORDER:
            model_path = MODELS_DIR / f"{crop.title()}_EfficientNetB0.keras"
            model = _load_model(keras, model_path)
            if len(model.layers) < 2:
                raise RuntimeError(f"Unexpected model architecture in {model_path}")

            feature_model = keras.Model(
                inputs=model.input,
                outputs=model.layers[-2].output,
                name=f"{crop}_feature_extractor",
            )
            feature_shape = feature_model.output_shape
            if len(feature_shape) != 2 or feature_shape[-1] is None:
                raise RuntimeError(
                    f"Expected a pooled feature vector from {model_path}; "
                    f"got {feature_shape}"
                )

            mapping_path = MAPPINGS_DIR / f"{crop}_class_mapping.json"
            raw_mapping = json.loads(mapping_path.read_text(encoding="utf-8"))
            class_names[crop] = {
                int(index): name for name, index in raw_mapping.items()
            }
            if model.output_shape[-1] != len(class_names[crop]):
                raise RuntimeError(
                    f"Class mapping does not match model output for {crop}"
                )

            disease_models[crop] = model
            feature_models[crop] = feature_model
            feature_sizes.append(int(feature_shape[-1]))

        crop_model = _load_model(
            keras,
            MODELS_DIR / "best_crop_classifier.keras",
        )
        expected_features = sum(feature_sizes)
        if crop_model.input_shape[-1] != expected_features:
            raise RuntimeError(
                "The crop classifier expects "
                f"{crop_model.input_shape[-1]} features, but the four disease "
                f"models provide {expected_features}. The matching feature "
                "extractor is not available."
            )
        if crop_model.output_shape[-1] != len(CROP_CLASS_ORDER):
            raise RuntimeError(
                "The crop classifier output does not match the four supported "
                "crop labels."
            )

        _models = (
            disease_models,
            feature_models,
            class_names,
            crop_model,
            keras,
        )
        logger.info("Loaded local AgroVision models from %s", MODEL_DIR)
        return _models


def _prepare_image(
    image: Image.Image, enhance: bool = False
) -> tuple[np.ndarray, list[str]]:
    source_width, source_height = image.size
    resized = image.resize(IMAGE_SIZE, Image.Resampling.LANCZOS)
    grayscale = np.asarray(resized.convert("L"), dtype=np.float32)
    warnings: list[str] = []

    if source_width < IMAGE_SIZE[0] or source_height < IMAGE_SIZE[1]:
        warnings.append("low_resolution")

    mean_luminance = float(np.mean(grayscale))
    if mean_luminance < LOW_LIGHT_MEAN:
        warnings.append("low_light")
    elif mean_luminance > OVEREXPOSED_MEAN:
        warnings.append("overexposed")

    center = grayscale[1:-1, 1:-1]
    laplacian = (
        grayscale[:-2, 1:-1]
        + grayscale[2:, 1:-1]
        + grayscale[1:-1, :-2]
        + grayscale[1:-1, 2:]
        - 4 * center
    )
    if float(np.var(laplacian)) < BLUR_LAPLACIAN_VARIANCE:
        warnings.append("possible_blur")

    if enhance:
        resized = ImageEnhance.Contrast(resized).enhance(1.1)
        resized = ImageEnhance.Sharpness(resized).enhance(1.2)

    batch = np.asarray(resized, dtype=np.float32)
    return batch, warnings


def predict(image_bytes: bytes, enhance: bool = False) -> dict:
    """Identify the crop, then route the image to its disease classifier."""
    if len(image_bytes) > MAX_IMAGE_SIZE:
        return {
            "status": "unknown_disease",
            "message": "The photo is too large. Choose an image under 5 MB.",
        }

    try:
        with Image.open(io.BytesIO(image_bytes)) as source:
            image = ImageOps.exif_transpose(source).convert("RGB")
            image.load()
    except (UnidentifiedImageError, OSError, ValueError):
        return {
            "status": "unknown_disease",
            "message": (
                "That file could not be read as an image. "
                "Choose a JPG, PNG, or WebP photo."
            ),
        }

    image_array, quality_warnings = _prepare_image(image, enhance=enhance)
    batch = np.expand_dims(image_array, axis=0)

    disease_models, feature_models, class_names, crop_model, keras = _load_models()
    feature_vectors = [
        np.asarray(
            keras.ops.convert_to_numpy(
                feature_models[crop](batch, training=False)
            )
        )[0]
        for crop in CROP_CLASS_ORDER
    ]
    crop_features = np.concatenate(feature_vectors, axis=0)[None, :]
    crop_scores = np.asarray(
        keras.ops.convert_to_numpy(crop_model(crop_features, training=False))
    )[0]
    crop_index = int(np.argmax(crop_scores))
    crop_confidence = float(crop_scores[crop_index])
    if crop_confidence < MIN_CONFIDENCE:
        return {
            "status": "low_confidence_recapture_needed",
            "confidence": round(crop_confidence, 4),
            "quality_warnings": quality_warnings,
        }
    detected_crop = CROP_CLASS_ORDER[crop_index]

    probabilities = np.asarray(
        keras.ops.convert_to_numpy(
            disease_models[detected_crop](batch, training=False)
        )
    )[0]
    class_index = int(np.argmax(probabilities))
    disease_confidence = float(probabilities[class_index])
    if disease_confidence < MIN_CONFIDENCE:
        return {
            "status": "low_confidence_recapture_needed",
            "confidence": round(disease_confidence, 4),
            "quality_warnings": quality_warnings,
        }
    disease = class_names[detected_crop].get(class_index)
    if disease is None:
        raise RuntimeError(
            f"No class mapping exists for {detected_crop} output {class_index}"
        )

    return {
        "status": "success",
        "taxonomy_version": "agrovision-efficientnet-v1",
        "crop": detected_crop,
        "crop_id": detected_crop,
        "disease": disease,
        "disease_id": disease,
        "confidence": round(disease_confidence, 4),
        "model": f"{detected_crop.title()}_EfficientNetB0.keras",
        "quality_warnings": quality_warnings,
        "enhancement_applied": enhance,
    }
