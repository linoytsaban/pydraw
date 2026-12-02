"""wave 19 compose lane: pydraw/thumbs.py (thumbnail search, horizon, placement, tangents, repeats). Knobs default OFF."""
import os
import random
import unittest


def _layout(text, exp="", seed=0, R=128):
    old = os.environ.get("PYDRAW_EXP")
    os.environ["PYDRAW_EXP"] = exp
    try:
        from pydraw import prepare
        from pydraw.layout import layout
        trace = []
        scene, rng, _ = prepare(text, seed, 1.0, trace)
        insts, y0 = layout(scene, R, R, rng, trace)
        return scene, insts, y0, trace
    finally:
        if old is None:
            os.environ.pop("PYDRAW_EXP", None)
        else:
            os.environ["PYDRAW_EXP"] = old


def _geom(trace):
    ln = [t for t in trace if t.startswith("geom:")][-1]
    y0 = float(ln.split("y0=")[1].split()[0])
    subj = None
    if "subj=" in ln:
        subj = [float(v) for v in ln.split("subj=")[1].split()[0].split(",")]
    return y0, subj


class Knobs(unittest.TestCase):
    def test_default_off(self):
        from pydraw import thumbs
        self.assertFalse(thumbs.any_on({}))
        self.assertTrue(thumbs.on("cmp_horizon", {"cmp_thumbs": "1"}))
        self.assertFalse(thumbs.on("cmp_horizon", {"cmp_thumbs": "1", "cmp_horizon": "0"}))
        self.assertFalse(thumbs.on("cmp_thumbs", {"cmp_horizon": "1"}))

    def test_off_changes_nothing(self):
        a = _layout("a red fox walking in the snow")
        self.assertFalse(any(t.startswith("thumbs:") for t in a[3]))


class Rules(unittest.TestCase):
    def test_scene_subject_and_horizon(self):
        for text in ("a red fox walking in the snow", "a white horse grazing in a meadow", "a brown bear standing in a river"):
            scene, insts, y0, trace = _layout(text, "cmp_thumbs=1")
            yh, subj = _geom(trace)
            self.assertFalse(.42 < yh < .58, (text, yh))
            h = subj[3] - subj[1]
            self.assertTrue(.2 <= h <= .38, (text, h))
            self.assertTrue(subj[0] >= 0 and subj[2] <= 1, (text, subj))

    def test_horizon_rule_alone(self):
        scene, insts, y0, trace = _layout("a white horse grazing in a meadow", "cmp_horizon=1")
        yh, _ = _geom(trace)
        self.assertFalse(.42 < yh < .58, yh)

    def test_repeat_varies_sizes(self):
        scene, insts, y0, trace = _layout("three sailboats on the sea", "cmp_repeat=1")
        hs = [it.h for it in insts if it.concept in ("sailboat", "boat") and not it.implicit]
        if len(hs) >= 2:
            mu = sum(hs) / len(hs)
            cv = (sum((h - mu) ** 2 for h in hs) / len(hs)) ** .5 / mu
            self.assertGreaterEqual(cv, .14, hs)

    def test_search_never_raises(self):
        for text in ("a cat sleeping on a windowsill", "a kite in the sky", "a castle on a hill at dusk",
                     "a cozy living room with a fireplace and an armchair", "two dogs under a big tree at sunset",
                     "a farmer leading a cow down a country road", "a bowl of fruit on a table"):
            scene, insts, y0, trace = _layout(text, "cmp_thumbs=1")
            self.assertFalse(any("thumbs skipped" in t for t in trace), (text, [t for t in trace if "skipped" in t]))

    def test_fast(self):
        import time
        t = time.time()
        _layout("a girl flying a kite on a windy hill", "cmp_thumbs=1")
        self.assertLess(time.time() - t, 5.0)


if __name__ == "__main__":
    unittest.main()
