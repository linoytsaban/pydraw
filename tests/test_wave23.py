"""Geometry, scope, prompt transfer and replay in Wave 23."""

import unittest
from unittest.mock import patch
import numpy as np
from pydraw import plot, optics, ornament


class Optics(unittest.TestCase):
    def test_refraction(self):
        u = np.linspace(-0.999, 0.999, 151)
        v = np.zeros_like(u)
        for index in (1.0, 1.51, 1.61):
            z, (x, y), b, d = optics.rays(u, v, index)
            np.testing.assert_allclose(np.linalg.norm(b, axis=0), 1, atol=1e-6)
            np.testing.assert_allclose(np.linalg.norm(d, axis=0), 1, atol=1e-6)
            np.testing.assert_allclose(d[0], -d[0][::-1], atol=1e-6)
            if index == 1:
                np.testing.assert_allclose(x, u, atol=1e-6)
                np.testing.assert_allclose(d[2], -1, atol=1e-6)
            else:
                self.assertLess(d[0][-2], 0)
                self.assertGreater(optics.caustic(170, index).max(), 0.5)

    def test_default_and_replay(self):
        with patch("PIL.Image.open", side_effect=AssertionError("loaded image")):
            for p in [
                "a glass marble containing a green cat eye",
                "a blue glass paperweight with a poppy inside",
                "a crystal ball containing a miniature scene of a red fox in snow",
                "three glass orbs containing purple butterflies",
            ]:
                i = plot(p, size=161, seed=4)
                meta = i.scene["surface"]
                self.assertEqual(len(meta["layers"]), 3 if p.startswith("three") else 1)
                self.assertEqual(i.to_png(), plot(**meta["recipe"]).to_png())
                self.assertGreater(np.asarray(i.to_pil()).std(), 20)

    def test_order_scope(self):
        def pair(t):
            return np.asarray(plot(t, size=283, seed=3).to_pil())

        a = "a glass sphere containing a green cat eye"
        b = "a glass marble containing a wet sunflower"
        image = pair(a + " beside " + b)
        edited = pair(a.replace("green", "blue") + " beside " + b)
        np.testing.assert_array_equal(image[:, 142:], edited[:, 142:])
        self.assertGreater(np.count_nonzero(image != edited), 100)
        np.testing.assert_array_equal(image, pair(b + " to the right of " + a))

    def test_decline(self):
        for p in [
            "a glass sphere containing a violin",
            "a glass marble beside a dog",
            "four glass spheres containing cat eyes",
            "a glass marble containing a sunflower beside an apple",
        ]:
            self.assertFalse(optics.plan(p), p)
        self.assertFalse(ornament.parse("a bowl containing a lemon").design)

    def test_painted(self):
        def render(color):
            return plot(
                "a porcelain teapot painted with a "
                + color
                + " butterfly beside a red apple",
                seed=12,
                style="surface",
                size=256,
            )

        a = render("blue")
        b = render("green")
        sc = a.scene["surface"]
        self.assertEqual(sc["layout"], "a porcelain teapot beside a red apple")
        self.assertEqual(sc["designs"], [("teapot", "painted", "wings")])
        from pydraw import gbuffer

        g = gbuffer(sc["layout"], seed=12, size=256)
        host = g.obj == next(
            i for i, v in g.objects.items() if v["concept"] == "teapot"
        )
        diff = (np.asarray(a.to_pil()) != np.asarray(b.to_pil())).any(-1)
        self.assertFalse(diff[~host].any())
        self.assertGreater(diff.sum(), 160)
