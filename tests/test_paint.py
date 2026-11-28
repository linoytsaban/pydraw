"""paint lane (wave 15): pigment math + every paint medium runs on a small synthetic G-buffer"""
import unittest
import numpy as np


def tiny_g(n=96):
    from pydraw.gbuf import GBuffer
    yy, xx = np.mgrid[0:n, 0:n]
    obj = (((yy - n * .6) ** 2 + (xx - n * .5) ** 2) < (n * .2) ** 2).astype(np.int32)
    rgb = np.zeros((n, n, 3), np.float32)
    rgb[:] = (150, 190, 235)
    rgb[yy > n // 2] = (90, 150, 70)
    rgb[obj > 0] = (200, 90, 40)
    nrm = np.zeros((n, n, 3), np.float32)
    nrm[..., 2] = 1
    G = GBuffer(rgb=rgb, obj=obj, part=np.zeros((n, n), np.int16), mat=np.zeros((n, n), np.int16),
                layer=np.where(obj > 0, 0, np.where(yy < n // 2, 1, 3)).astype(np.uint8),
                depth=np.where(yy < n // 2, 1.0, .5).astype(np.float32), normal=nrm,
                lightmap=np.full((n, n), .6, np.float32), focal=np.exp(-((yy - n * .6) ** 2 + (xx - n / 2) ** 2) / (n * .3) ** 2).astype(np.float32),
                edge=np.zeros((n, n), np.uint8))
    G.horizon, G.light, G.text = n / 2, {"key": (1, .95, .9), "sky": (150, 190, 235)}, "a test"
    return G


class TestPaint(unittest.TestCase):
    def test_km(self):
        from pydraw.paint import pigment as P
        c = np.array([.8, .6, .1])
        self.assertTrue(np.allclose(P.glaze(np.ones(3), c, 1), c, atol=1e-3))      # the fit reproduces the colour over white
        y, b = np.array([.9, .8, .05]), np.array([.05, .2, .7])
        m = P.mix2(y, b, .5)
        self.assertGreater(m[1], m[0])
        self.assertGreater(m[1], m[2])                                           # yellow + blue = green
        self.assertTrue((P.glaze(P.glaze(np.ones(3), c, 1), c, 1) < c).all())     # a glaze over a glaze darkens

    def test_media(self):
        from pydraw import gbuf
        gbuf._load_media()
        G = tiny_g()
        for name in ("watercolor", "oil", "gouache", "impressionist", "vangogh", "pencil", "charcoal"):
            out = np.asarray(gbuf.RENDERERS[name][0](G, 0, []))
            self.assertEqual(out.shape, (96, 96, 3), name)
            self.assertTrue(np.isfinite(out).all(), name)
            self.assertGreater(out.std(), 3, name)


if __name__ == "__main__":
    unittest.main()
