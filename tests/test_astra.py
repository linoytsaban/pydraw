"""Wave 21 regression tests against the public plot() API and geometry."""
import os
import unittest
from unittest.mock import patch

import numpy as np

from pydraw import plot, pixelart
from pydraw.figure import build_figure
from pydraw.studio_scenes.drawing import left_to_right


class Astra(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ, PYDRAW_EXP="astra=1")
        env.start()
        self.addCleanup(env.stop)

    def test_scoped_pair_and_replay(self):
        text = "a white rabbit to the right of a black cat"
        with patch("PIL.Image.open", side_effect=AssertionError("read an image")):
            image = plot(text, seed=-2, size=129)
            meta = image.scene["studio_scene"]
            self.assertEqual(meta["animals"], ["cat", "rabbit"])
            self.assertEqual(meta["medium"], "pixel")
            self.assertEqual(plot(**meta["recipe"]).to_png(), image.to_png())
            self.assertEqual(image.to_pil().size, (129, 129))
        # The black coat sits on the left. Check the cheeks, below the eyes.
        pixels = np.asarray(image.to_pil())
        self.assertLess(pixels[85:96, 30:43].mean(), pixels[90:100, 89:102].mean())

    def test_same_species_count_and_limits(self):
        image = plot("two red foxes under the moon", size=110)
        self.assertEqual(image.scene["studio_scene"]["animals"], ["fox", "fox"])
        self.assertNotIn("astra", plot("three foxes", size=95).scene)

    def test_ordinal_constraints(self):
        self.assertEqual(left_to_right([0, 1, 1, 2], [(0, "right_of", 1), (1, "right_of", 2)]), [2, 1, 0])
        self.assertEqual(left_to_right([0, 1], [(0, "left_of", 1), (0, "right_of", 1)]), [0, 1])
        for direction, expected in [("right", ["lemon", "lemon", "teapot"]),
                                    ("left", ["teapot", "lemon", "lemon"])]:
            text = f"a red teapot to the {direction} of two lemons on a table"
            meta = plot(text, size=101, seed=4).scene["studio_scene"]
            self.assertEqual(meta["objects"], expected)
            self.assertTrue(np.all(np.diff(meta["centers"]) > 0))

    def test_setting_details(self):
        for text, key, value in [("a ginger cat sleeping on a windowsill", "window", True),
                                 ("a teapot and two cups on a tablecloth", "surface", "tablecloth"),
                                 ("a snowy owl perched on a branch", "plumage", "snowy")]:
            self.assertEqual(plot(text, size=119).scene["studio_scene"][key], value)

    def test_portrait_and_lenses(self):
        image = plot("a smiling boy in a yellow raincoat", seed=4, size=111)
        self.assertEqual(image.scene["astra"]["garment"], "yellow")
        self.assertEqual(image.scene["astra"]["expression"], "smile")
        for shape in ("round", "square"):
            fig = build_figure(f"a woman with {shape} glasses", "pixel", 100, seed=4)
            self.assertEqual(fig.layout.glasses["round"], shape == "round")

    def test_unsupported_and_explicit_requests(self):
        for text in ("a girl holding a flower", "a cat beside a teapot", "a boy running",
                     "a standing man in a green coat", "two women wearing glasses"):
            self.assertNotIn("astra", plot(text, size=95).scene)
        self.assertNotIn("astra", plot("a cat", res=86, size=172).scene)
        self.assertNotIn("astra", plot("studio scene of a cat", size=88).scene)
        with patch.dict(os.environ, PYDRAW_EXP="astra=0"):
            self.assertNotIn("astra", plot("a lighthouse in a storm", size=90).scene)

    def test_exact_size_and_mutation(self):
        for text in ("a red bus", "a bowl of apples on a table"):
            image = plot(text, size=257, res=105)
            self.assertEqual((image.width, image.height), (257, 257))
            image.pixels[0][0] = (3, 5, 7)
            self.assertEqual(image.to_pil().getpixel((0, 0)), (3, 5, 7))

    def test_fast_orphan_rejection_matches_original(self):
        rng = np.random.default_rng(13)
        colors = np.array([[12, 25, 146], [250, 211, 240], [2, 3, 5]])
        rgb = colors[rng.integers(0, 3, (55, 67))]
        rgb[0:15] = 0
        rgb[4, 7] = 255
        ids = rng.integers(0, 2, size=rgb.shape[:2])
        ids[0:15] = 1
        actual, count = pixelart._orphans(rgb, ids)
        with patch.dict(os.environ, PYDRAW_EXP="astra=0"):
            expected, before = pixelart._orphans(rgb, ids)
        self.assertGreater(count, 0)
        self.assertEqual(count, before)
        np.testing.assert_array_equal(actual, expected)
