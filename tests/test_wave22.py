import unittest
from unittest.mock import patch
import numpy as np
from pydraw import plot


def run(text, style="macro", seed=18):
    return plot(text, seed=seed, size=173, style=style)


def rgb(im):
    return np.asarray(im.to_pil())


class Transfer(unittest.TestCase):
    def test_shapes(self):
        with (
            patch("PIL.Image.open", side_effect=AssertionError("asset read")),
            np.errstate(invalid="raise", divide="raise"),
        ):
            for name in [
                "a wet sunflower",
                "a wet kiwi slice",
                "an opal leaf",
                "a feather with a golden iris",
                "a butterfly with a blue planet",
                "a copper daisy",
            ]:
                im = run(name, seed=-4)
                self.assertEqual(
                    im.to_png(), plot(**im.scene["macro"]["recipe"]).to_png()
                )
                self.assertEqual(rgb(im).shape, (173, 173, 3))
                self.assertGreater(rgb(im).std(), 15)

    def test_eyes(self):
        base = rgb(run("a green iris", "night"))
        for s in [
            "a green cat iris",
            "a green dragon iris",
            "a green goat iris",
            "a green iris flower",
        ]:
            self.assertFalse(np.array_equal(base, rgb(run(s, "night"))))
        self.assertIn("macro", run("a green iris flower", "night").scene)
        self.assertIn("macro", run("a garden iris").scene)
        self.assertIn("night", run("a green iris", "night").scene)

    def test_scoped_changes(self):
        a = rgb(run("a red butterfly with a green cat eye"))
        b = rgb(run("a red butterfly with a blue cat eye"))
        self.assertTrue(np.array_equal(a[:85], b[:85]))
        self.assertGreater(np.count_nonzero(a[85:] != b[85:]), 200)

    def test_general_scene(self):
        a = run("a silver teapot beside a wet red apple", "surface")
        b = run("a copper teapot beside a wet red apple", "surface")
        self.assertIn(("teapot", "silver", False), a.scene["surface"]["layers"])
        self.assertIn(("apple", "natural", True), a.scene["surface"]["layers"])
        from pydraw import gbuffer

        g = gbuffer(a.scene["surface"]["layout"], seed=18, size=173)
        mask = g.obj == next(
            k for k, v in g.objects.items() if v["concept"] == "teapot"
        )
        self.assertTrue(np.array_equal(rgb(a)[~mask], rgb(b)[~mask]))
        self.assertFalse(np.array_equal(rgb(a)[mask], rgb(b)[mask]))
        self.assertEqual(a.to_png(), plot(**a.scene["surface"]["recipe"]).to_png())

    def test_moisture_transfer(self):
        for s in ["leaf", "butterfly", "flower", "kiwi slice"]:
            a, b = rgb(run(s)), rgb(run("wet " + s))
            self.assertGreater(np.count_nonzero(a != b), 200)
            self.assertTrue(np.array_equal(a[:4, :4], b[:4, :4]))

    def test_layout(self):
        for n in range(2, 5):
            self.assertEqual(run(f"{n} wet butterflies").scene["macro"]["count"], n)
        a = run("a sunflower to the right of a green leaf")
        b = run("a green leaf beside a sunflower")
        self.assertEqual(a.to_png(), b.to_png())
        self.assertEqual(a.scene["macro"]["count"], 2)

    def test_macro_prefix(self):
        a = run("macro of a wet poppy", "pixel")
        self.assertEqual(a.to_png(), plot(**a.scene["macro"]["recipe"]).to_png())
        self.assertNotIn("macro", run("a wet poppy", "pixel").scene)

    def test_pattern_transfer(self):
        for host in ("a silver butterfly", "a leaf", "a dahlia"):
            for pattern in (
                "blood orange slices",
                "a sunflower",
                "a green cat eye",
                "a blue planet",
            ):
                result = run(host + " with " + pattern)
                self.assertTrue(
                    any(k.startswith("inlay ") for k in result.trace), result.trace
                )
                self.assertNotEqual(run(host).to_png(), result.to_png())
