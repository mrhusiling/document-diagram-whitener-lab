import io
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

from diagram_whitener import (
    clean_diagram_image,
    crop_normalized_box,
    generate_synthetic_shaded_diagram,
    parse_bounding_box_safe,
)


class TestDiagramWhitener(unittest.TestCase):
    def test_shadow_removal_produces_pure_white_background(self):
        raw_bytes = generate_synthetic_shaded_diagram()
        before_gray = np.array(Image.open(io.BytesIO(raw_bytes)).convert("L"))
        self.assertLess(float(np.percentile(before_gray, 80)), 235.0)

        cleaned_bytes = clean_diagram_image(raw_bytes, white_point=220, contrast=1.3)
        after_gray = np.array(Image.open(io.BytesIO(cleaned_bytes)).convert("L"))

        # Paper background should be pulled cleanly to #FFFFFF while keeping dark diagram strokes
        self.assertGreaterEqual(float(np.percentile(after_gray, 80)), 250.0)
        self.assertLess(float(np.min(after_gray)), 100.0)

    def test_parse_bounding_box_safe_handles_markdown_and_clamping(self):
        raw = '```json\n{"found": true, "box_2d": [-12, 120, 880, 1045], "label": "circuit"}\n```'
        res = parse_bounding_box_safe(raw)
        self.assertTrue(res["found"])
        self.assertEqual(res["box_2d"], [0, 120, 880, 1000])

        bad = parse_bounding_box_safe('{"found": true, "box_2d": [500, 500, 200, 200]}')
        self.assertFalse(bad["found"])

    def test_crop_normalized_box(self):
        with tempfile.TemporaryDirectory() as tmp:
            sample_path = Path(tmp) / "diag.png"
            raw = generate_synthetic_shaded_diagram(sample_path)
            cropped = crop_normalized_box(raw, [100, 100, 900, 900], margin_pct=0.03)
            img = Image.open(io.BytesIO(cropped))
            self.assertGreater(img.width, 400)
            self.assertGreater(img.height, 300)


if __name__ == "__main__":
    unittest.main()
