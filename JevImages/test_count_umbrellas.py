from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from PIL import Image
from typesafe_sdk import BoxCoordinates

from count_umbrellas import highlight_umbrellas, main


class BoundingTests(unittest.TestCase):
    def test_bounding_reports_the_number_of_verified_boxes(self):
        with TemporaryDirectory() as directory:
            photo = Path(directory) / "photo.png"
            Image.new("RGB", (320, 320), "white").save(photo)
            bounding = ["--bounding", str(Path(directory) / "boxes.png")]
            for flags, verified, expected in (([], [], 2), (bounding, [0.8] * 3, 3), (bounding, [], None)):
                with self.subTest(expected=expected):
                    stdout = StringIO()
                    with (
                        patch("sys.argv", ["count_umbrellas.py", str(photo), *flags]),
                        patch("count_umbrellas.read_api_key", return_value="test-key"),
                        patch("count_umbrellas.TypeSafeClient"),
                        patch(
                            "count_umbrellas.count_regions",
                            return_value={"r1_c1": {"count": 2, "probability": 0.9}},
                        ),
                        patch("count_umbrellas.highlight_umbrellas", return_value=verified),
                        redirect_stdout(stdout),
                    ):
                        main()
                    report = json.loads(stdout.getvalue())
                    self.assertEqual(report["estimated_count"], expected)
                    if verified:
                        self.assertAlmostEqual(report["probability"], 0.8 ** 3)
                    elif expected is None:
                        self.assertIsNone(report["probability"])

    def test_keeps_parent_crop_when_split_counts_disagree(self):
        photo = Image.new("RGB", (320, 320), "white")
        for probability, saved in ((0.6, True), (0.1, False)):
            with self.subTest(probability=probability), TemporaryDirectory() as directory:
                output = Path(directory) / "boxes.png"
                client = Mock()
                client.system_one.side_effect = [
                    SimpleNamespace(
                        boxes={
                            "scene": SimpleNamespace(
                                box=BoxCoordinates(left=0.25, top=0.25, right=0.75, bottom=0.75)
                            )
                        },
                        usage=SimpleNamespace(input_tokens=100),
                    ),
                    SimpleNamespace(
                        nouls={"scene": SimpleNamespace(noul=probability)},
                        usage=SimpleNamespace(input_tokens=100),
                    ),
                ]
                warnings = StringIO()
                with (
                    patch(
                        "count_umbrellas.count_regions",
                        return_value={"scene_1": {"count": 0}, "scene_2": {"count": 0}},
                    ),
                    redirect_stderr(warnings),
                ):
                    probabilities = highlight_umbrellas(
                        client, photo, {"scene": (0, 0, 320, 320)},
                        {"scene": {"count": 2}}, [], output,
                    )
                self.assertEqual(probabilities, [probability] if saved else [])
                locate, verify = client.system_one.call_args_list
                self.assertEqual(locate.kwargs["questions"]["scene"].type, "box")
                self.assertEqual(verify.kwargs["questions"]["scene"].type, "noul")
                self.assertEqual(output.exists(), saved)
                if saved:
                    with Image.open(output) as preview:
                        self.assertEqual(preview.getpixel((80, 80)), (255, 56, 56))
                else:
                    self.assertIn("No bounding PNG was written", warnings.getvalue())

    def test_skips_line_shaped_box(self):
        photo = Image.new("RGB", (320, 320), "white")
        client = Mock()
        client.system_one.return_value = SimpleNamespace(
            boxes={
                "scene": SimpleNamespace(
                    box=BoxCoordinates(left=0.25, top=0.25, right=0.256, bottom=0.75)
                )
            },
            usage=SimpleNamespace(input_tokens=100),
        )
        with TemporaryDirectory() as directory, redirect_stderr(StringIO()):
            output = Path(directory) / "boxes.png"
            highlight_umbrellas(
                client, photo, {"scene": (0, 0, 320, 320)},
                {"scene": {"count": 1}}, [], output,
            )
            client.system_one.assert_called_once()
            self.assertFalse(output.exists())
