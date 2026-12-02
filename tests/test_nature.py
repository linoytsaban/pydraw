"""wave 19 nature lane (pydraw/nature.py): knobs default OFF, each knob reaches its drawing path, geometry rules hold."""
import random

import numpy as np
import pytest

from pydraw import nature, plot


@pytest.fixture
def knobs():
    old = dict(nature._EXP)
    yield nature._EXP
    nature._EXP.clear()
    nature._EXP.update(old)


def test_defaults_off(knobs):
    knobs.clear()
    for k in ("nt_ridge", "nt_cloud", "nt_clump", "nt_water"):
        assert not nature.on(k)
    knobs["nt_ridge"] = "1"
    assert nature.on("nt_ridge")
    knobs["nature"] = "0"
    assert not nature.on("nt_ridge")


def test_gaps_cv():
    rng = random.Random(3)
    for n in (2, 3, 4, 5):
        g = nature._gaps(rng, n)
        assert abs(g.sum() - 1) < 1e-9 and (g > 0).all()
        assert g.std() / g.mean() >= .3


def test_peaks_dominant():
    rng = random.Random(1)
    for _ in range(20):
        pk = nature._peaks(rng, 200, 4, 70, 60, 1.6)
        hs = sorted((h for _, h in pk), reverse=True)
        assert hs[0] == 60 and hs[0] / hs[1] >= 1.3 - 1e-9


def test_fair_clouds_perspective():
    rng = random.Random(0)
    sp = lambda cx, by, wid, tall=1.0: [(cx, by - wid * .2, wid * .24)]
    out = nature.fair_clouds(rng, 192, 192, 100, -50, -50, "field", sp, lambda by: 0.0, [])
    assert len(out) >= 5
    by = np.array([c[1] for c in out]); r = np.array([c[0][0][2] for c in out])
    assert np.corrcoef(100 - by, r)[0, 1] > .8   # higher above the horizon = bigger
    assert r.std() / r.mean() >= .4


@pytest.mark.parametrize("knob,prompt,mark", [
    ("nt_ridge", "a mountain range at noon", "nature: designed ranges"),
    ("nt_cloud", "a white horse grazing in a meadow", "nature: fair sky in perspective"),
])
def test_knob_reaches_render(knobs, knob, prompt, mark):
    knobs.clear()
    off = plot(prompt, seed=0, size=128)
    assert not any(mark in t for t in off.trace)
    knobs[knob] = "1"
    on = plot(prompt, seed=0, size=128)
    assert any(mark in t for t in on.trace)


def test_clump_crown_runs(knobs):
    knobs.clear()
    knobs["nt_clump"] = "1"
    img = plot("a big oak tree in a meadow", seed=0, size=128)
    assert img is not None


@pytest.mark.parametrize("knob,prompt,mark", [
    ("nt_treeline", "a family of ducks on a pond", "nature: far-shore trees as"),
    ("nt_surf", "a lighthouse in a storm", "nature: storm coast"),
])
def test_knob_reaches_render_2(knobs, knob, prompt, mark):
    knobs.clear()
    knobs[knob] = "1"
    on = plot(prompt, seed=1, size=128)
    assert any(mark in t for t in on.trace)


def test_pine_runs(knobs):
    knobs.clear()
    knobs["nt_pine"] = "1"
    assert plot("a pine tree in the snow", seed=0, size=128) is not None
