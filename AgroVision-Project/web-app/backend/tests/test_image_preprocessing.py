import io
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

import agrovision_service  # noqa: E402
from agrovision_service import IMAGE_SIZE, _prepare_image  # noqa: E402


class ImagePreprocessingTests(unittest.TestCase):
    def test_default_preprocessing_only_resizes_and_converts_to_float(self):
        image = Image.new("RGB", (448, 336), (80, 140, 50))

        batch, warnings = _prepare_image(image)

        expected = np.asarray(
            image.resize(IMAGE_SIZE, Image.Resampling.LANCZOS),
            dtype=np.float32,
        )
        self.assertEqual(batch.shape, (224, 224, 3))
        self.assertEqual(batch.dtype, np.float32)
        np.testing.assert_array_equal(batch, expected)
        self.assertIn("possible_blur", warnings)

    def test_experimental_enhancement_is_opt_in(self):
        image = Image.new("RGB", (224, 224), (100, 110, 120))
        ImageDraw.Draw(image).rectangle((48, 48, 176, 176), fill=(120, 130, 140))

        original, _ = _prepare_image(image)
        enhanced, _ = _prepare_image(image, enhance=True)

        self.assertFalse(np.array_equal(original, enhanced))

    def test_quality_warnings_flag_low_resolution_dark_and_blurry_images(self):
        image = Image.new("RGB", (96, 96), (15, 15, 15))

        _, warnings = _prepare_image(image)

        self.assertIn("low_resolution", warnings)
        self.assertIn("low_light", warnings)
        self.assertIn("possible_blur", warnings)

    def test_quality_warnings_flag_overexposure(self):
        image = Image.new("RGB", (224, 224), (250, 250, 250))

        _, warnings = _prepare_image(image)

        self.assertIn("overexposed", warnings)

    def test_quality_warnings_flag_blurred_detail(self):
        image = Image.new("RGB", (448, 448), "white")
        draw = ImageDraw.Draw(image)
        for x in range(0, 448, 32):
            if (x // 32) % 2 == 0:
                draw.rectangle((x, 0, x + 15, 447), fill="black")
        blurred = image.filter(ImageFilter.GaussianBlur(radius=18))

        _, warnings = _prepare_image(blurred)

        self.assertIn("possible_blur", warnings)


class PredictionAbstentionTests(unittest.TestCase):
    def _predict(self, crop_scores, disease_scores):
        image_buffer = io.BytesIO()
        Image.new("RGB", IMAGE_SIZE, (100, 120, 80)).save(
            image_buffer, format="PNG"
        )

        class FakeModel:
            def __init__(self, output):
                self.output = np.asarray(output, dtype=np.float32)

            def __call__(self, _batch, **_kwargs):
                return self.output

        feature_models = {
            crop: FakeModel([[0.1, 0.2]])
            for crop in agrovision_service.CROP_CLASS_ORDER
        }
        disease_models = {
            crop: FakeModel([disease_scores])
            for crop in agrovision_service.CROP_CLASS_ORDER
        }
        class_names = {
            crop: {0: f"{crop}_disease", 1: f"{crop}_other"}
            for crop in agrovision_service.CROP_CLASS_ORDER
        }
        crop_model = FakeModel([crop_scores])
        keras = SimpleNamespace(
            ops=SimpleNamespace(convert_to_numpy=lambda output: output)
        )

        with mock.patch.object(
            agrovision_service,
            "_load_models",
            return_value=(
                disease_models,
                feature_models,
                class_names,
                crop_model,
                keras,
            ),
        ):
            return agrovision_service.predict(image_buffer.getvalue())

    def test_abstains_when_crop_confidence_is_below_threshold(self):
        result = self._predict([0.49, 0.3, 0.15, 0.06], [0.9, 0.1])

        self.assertEqual(result["status"], "low_confidence_recapture_needed")
        self.assertEqual(result["confidence"], 0.49)

    def test_abstains_when_disease_confidence_is_below_threshold(self):
        result = self._predict([0.7, 0.1, 0.1, 0.1], [0.49, 0.3, 0.21])

        self.assertEqual(result["status"], "low_confidence_recapture_needed")
        self.assertEqual(result["confidence"], 0.49)

    def test_confidence_at_threshold_is_accepted(self):
        result = self._predict([0.5, 0.2, 0.2, 0.1], [0.5, 0.3, 0.2])

        self.assertEqual(result["status"], "success")
        self.assertEqual(result["confidence"], 0.5)


if __name__ == "__main__":
    unittest.main()
