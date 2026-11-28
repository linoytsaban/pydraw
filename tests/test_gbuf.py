"""G-buffer (pydraw/gbuf.py): shapes, ranges, metadata and the medium hook."""
import unittest
import numpy as np
from pydraw import gbuf, plot


PROMPTS = ["a brown horse grazing in a meadow", "a woman walking a dog in the park", "a cozy living room with an armchair",
           "a sailboat on a lake at sunset", "an owl on a branch at night", "a bowl of pears on a table"]


class GBuf(unittest.TestCase):
    def test_buffers(self):
        for p in PROMPTS:
            G = gbuf.gbuffer(p, seed=1, size=128)
            H = W = 128
            for k, shp in (("marks", (H, W)), ("seg", (H, W)), ("base", (H, W, 3)), ("zrel", (H, W)), ("fdir", (H, W, 2)), ("pointlight", (H, W)), ("region", (H, W)), ("bedge", (H, W)), ("rgb", (H, W, 3)), ("albedo", (H, W, 3)), ("normal", (H, W, 3)), ("obj", (H, W)),
                           ("part", (H, W)), ("mat", (H, W)), ("depth", (H, W)), ("plane", (H, W)),
                           ("lightmap", (H, W)), ("focal", (H, W)), ("value", (H, W)), ("layer", (H, W)),
                           ("shadow", (H, W)), ("edge", (H, W))):
                self.assertEqual(G[k].shape, shp, (p, k))
            self.assertTrue(np.isfinite(G.rgb).all() and G.rgb.min() >= 0 and G.rgb.max() <= 255, p)
            n = np.linalg.norm(G.normal, axis=-1)
            self.assertTrue(np.allclose(n, 1, atol=1e-3), p)
            for k in ("depth", "lightmap", "focal", "value", "shadow"):
                self.assertTrue(G[k].min() >= 0 and G[k].max() <= 1, (p, k))
            self.assertTrue(G.mat.max() < len(gbuf.MATERIALS))
            self.assertTrue(G.plane.max() <= 4)
            ids = set(int(v) for v in np.unique(G.obj) if v)
            self.assertEqual(ids, set(G.objects), p)
            self.assertTrue(any(o["role"] == "subject" for o in G.objects.values()), p)
            for o in G.objects.values():
                x0, y0, x1, y1 = o["bbox"]
                self.assertTrue(0 <= x0 < x1 <= W and 0 <= y0 < y1 <= H)
            self.assertEqual(G.light["dir"].__len__(), 3)

    def test_deterministic(self):
        a = gbuf.gbuffer("a red fox in the snow", seed=3, size=96)
        b = gbuf.gbuffer("a red fox in the snow", seed=3, size=96)
        self.assertTrue((a.rgb == b.rgb).all() and (a.obj == b.obj).all())

    def test_medium_hook(self):
        gbuf._load_media()   # lead: load the real media first, or the restore below leaves the registry empty for later tests
        saved = dict(gbuf.RENDERERS), dict(gbuf.PHRASES)
        try:
            @gbuf.register("testmedium", phrases=("test medium",))
            def paint(G, seed, trace):
                return np.repeat((G.obj > 0)[..., None] * 200.0, 3, -1)
            img = plot("a cat in test medium", size=96)
            self.assertEqual(img.width, 96)
            self.assertTrue(any("testmedium" in t for t in img.trace))
            px = np.array(img.pixels)
            self.assertTrue(set(np.unique(px)) <= {0, 200})
            img2 = plot("a cat", size=96, style="testmedium")
            self.assertTrue(any("testmedium" in t for t in img2.trace))
            @gbuf.register("offmedium", phrases=("off medium",), default=False)
            def paint2(G, seed, trace):
                return G.rgb * 0
            img3 = plot("a cat in off medium", size=96)
            self.assertFalse(any("offmedium" in t for t in img3.trace))
            img4 = plot("a cat", size=96, style="offmedium")
            self.assertTrue(any("offmedium" in t for t in img4.trace))
        finally:
            gbuf.OFF_BY_DEFAULT.discard("offmedium")
            gbuf.RENDERERS.clear(); gbuf.RENDERERS.update(saved[0])
            gbuf.PHRASES.clear(); gbuf.PHRASES.update(saved[1])


if __name__ == "__main__":
    unittest.main()
