"""wave 19 plan lane: pydraw/picplan.py (light key, value plan passes, claim file)."""
import json
import os
import random

import numpy as np

from pydraw import picplan, prepare


def _scene(text, seed=0):
    tr = []
    sc, _rng, _ps = prepare(text, seed, 1.0, tr)
    return sc, tr


def _set_exp(monkeypatch, v):
    monkeypatch.setenv("PYDRAW_EXP", v)


def test_knobs_default_off(monkeypatch):
    _set_exp(monkeypatch, "")
    assert not picplan.any_on()
    _set_exp(monkeypatch, "pp=1,pp_chroma=0")
    assert picplan.on("pp_values") and not picplan.on("pp_chroma")


def test_key_families():
    def fam(t):
        sc, _ = _scene(t)
        return picplan.key_record(sc)["family"]
    assert fam("a cabin in a snowy forest at night with lit windows") == "snow_night"
    assert fam("a bedroom at night with a lamp on the bedside table") == "interior_practical"
    assert fam("a lake with mountains in the fog") == "fog"
    assert fam("a desert with sand dunes at sunset") == "sunset"


def test_key_holds_unasked_time(monkeypatch):
    # some seed makes the variation layer pick sunset / night for a bare prompt; with pp_key it must stay day
    _set_exp(monkeypatch, "pp_key=1")
    for s in range(12):
        sc, tr = _scene("a white horse grazing in a meadow", s)
        assert sc["time"] == "day", (s, sc["time"])


def test_lab_roundtrip():
    rgb = np.random.RandomState(0).uniform(0, 255, (16, 16, 3))
    back = picplan.lab2rgb(picplan.rgb2lab(rgb))
    assert np.abs(back - rgb).max() < 1.0


def test_notan_widens_gap(monkeypatch):
    _set_exp(monkeypatch, "pp_notan=1")
    H = W = 64
    rgb = np.full((H, W, 3), 120.0)
    rgb[:, :20] = 100.0   # a weak two-value picture: gap ~8 L*
    sc, _ = _scene("a field")
    F = picplan.Frame(rgb, np.zeros((H, W), int), None, 32, {}, sc)
    F._lab0 = picplan.rgb2lab(rgb)
    out = picplan.apply(F, [])
    L = picplan.rgb2lab(out)[..., 0]
    L0 = picplan.rgb2lab(rgb)[..., 0]
    g0 = L0[:, 40:].mean() - L0[:, :10].mean()
    assert L[:, 40:].mean() - L[:, :10].mean() > 1.5 * g0   # widened (at most 1.8x per pass)


def test_render_and_claim(monkeypatch, tmp_path):
    _set_exp(monkeypatch, "pp=1")
    monkeypatch.setenv("PYDRAW_CLAIM", "2")
    import pydraw
    img = pydraw.plot("a red fox walking in the snow", seed=0, size=128)
    p = str(tmp_path / "fox.png")
    img.save(p)
    c = json.load(open(p + ".claim.json"))
    assert c["v"] == 1 and c["renderer"] == "pixel"
    assert c["subject"] and c["subject"]["concept"] == "fox"
    assert any(o["concept"] == "fox" and o["role"] == "subject" for o in c["objects"])
    assert c["light_key"]["family"] == "snow_day"
    assert os.path.exists(p + ".ids.png")
    assert any(t.startswith("picplan:") for t in img.trace)


def test_off_is_identical(monkeypatch):
    import pydraw
    _set_exp(monkeypatch, "")
    a = pydraw.plot("a quiet beach with a lighthouse on the cliff", seed=1, size=128).pixels
    monkeypatch.setenv("PYDRAW_CLAIM", "1")
    b = pydraw.plot("a quiet beach with a lighthouse on the cliff", seed=1, size=128).pixels
    assert a == b
