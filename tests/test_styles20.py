"""wave 20 styles lane: the shared design stage (figure/design.py) and the paint / ink finishers (paint2.py, ink2.py),
knob-gated (st_paint, st_ink; default OFF)."""
import os

import numpy as np
import pytest

from pydraw.figure import build_figure, design as DS


def _fig(prompt, style, variant, size=256, seed=0):
    return build_figure(prompt, style, size, seed, variant=variant)


def test_knobs_default_off(monkeypatch):
    monkeypatch.delenv("PYDRAW_EXP", raising=False)
    from pydraw.figure import paint2, ink2
    assert not paint2.active() and not ink2.active()
    monkeypatch.setenv("PYDRAW_EXP", "st_paint=1,st_ink=1")
    assert paint2.active() and ink2.active()


def test_design_two_families_and_features():
    f = _fig("oil painting portrait of an old man with a grey beard, three-quarter view", "paint", "oil")
    D = DS.design(f, 0)
    S = D.S
    assert D.rgb.shape == (S, S, 3) and D.fam.shape == (S, S)
    face = D.reg == DS.REG["face"]
    sh = 1 - D.fam[face].mean()
    assert .1 < sh < .7, sh                       # a designed shadow shape, neither absent nor the whole face
    # form-003: no value in the shadow family lighter than the light family's darkest halftone (on the face)
    lit = D.val[face & (D.fam > .9)]
    dark = D.val[face & (D.fam < .1)]
    assert np.percentile(dark, 90) < np.percentile(lit, 10)
    assert D.feat[..., 3].sum() > 50 and len(D.lines) >= 6


@pytest.mark.parametrize("medium", ["oil", "watercolor", "gouache"])
def test_paint_media(medium):
    from pydraw.figure import paint2
    f = _fig("%s portrait of a young woman with long auburn hair" % medium, "paint", medium)
    img, D = paint2.MEDIA[medium](f, 0)
    assert img.dtype == np.uint8 and img.shape == (D.S, D.S, 3)
    assert img.std() > 12
    # P-R1: the face does not hold most of the picture's top-3% values
    L = img.astype(np.float32).mean(-1)
    top = L >= np.quantile(L, .97)
    face = D.reg == DS.REG["face"]
    assert (top & face).sum() / max(1, top.sum()) < .5


@pytest.mark.parametrize("medium", ["pen", "pencil", "charcoal"])
def test_ink_media(medium):
    from pydraw.figure import ink2
    word = {"pen": "pen and ink", "pencil": "pencil", "charcoal": "charcoal"}[medium]
    f = _fig("%s portrait of a bearded old man, three-quarter view" % word, "ink", word)
    img, D = ink2.MEDIA[medium](f, 0)
    assert img.dtype == np.uint8 and img.std() > 10
    if medium == "pen":
        # O2: much of the face stays paper; I1: the lit side carries less ink than the shadow side
        ink = 1 - img.astype(np.float32).mean(-1) / 255
        face = D.reg == DS.REG["face"]
        assert (ink[face] < .15).mean() > .3
        lit, shd = face & (D.fam > .5), face & (D.fam < .5)
        assert ink[lit].mean() < ink[shd].mean()


def test_render_hooks(monkeypatch):
    monkeypatch.setenv("PYDRAW_EXP", "st_paint=1,st_ink=1")
    from pydraw.figure import render_figure
    for prompt, st, var in (("gouache portrait of a girl", "paint", "gouache"), ("pencil portrait of a boy", "ink", "pencil")):
        img, fig = render_figure(prompt, st, 256, 0, "portrait", var)
        assert img.shape == (256, 256, 3)
