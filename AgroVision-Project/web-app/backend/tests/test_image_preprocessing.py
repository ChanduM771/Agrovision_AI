import sys
import unittest
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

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


if __name__ == "__main__":
    unittest.main()
