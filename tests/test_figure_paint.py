"""wave 18 paint lane: pydraw/figure/style_paint.py (painted portrait from the kit layout)"""
import os
import numpy as np
import pytest

from pydraw.figure import build_figure, fig_masks
from pydraw.figure import style_paint as sp

PROMPTS = ["oil painting portrait of an old man with short grey hair, three-quarter view",
           "watercolor portrait of a little girl with a blonde ponytail",
           "gouache portrait of a dark-skinned woman with curly black hair",
           "realistic portrait of a young woman with a bun, light from the right"]


@pytest.mark.parametrize("text", PROMPTS)
def test_render_contract(text):
    fig = build_figure(text, "paint", 192, 3)
    tr = []
    img = sp.render(fig, 192, 3, tr)
    assert img.shape == (192, 192, 3) and img.dtype == np.uint8
    assert img.std() > 8                       # something was painted
    assert tr and tr[0].startswith("style_paint")


def test_deterministic():
    fig = build_figure(PROMPTS[0], "paint", 160, 5)
    a = sp.render(fig, 160, 5, [])
    b = sp.render(fig, 160, 5, [])
    assert np.array_equal(a, b)


def test_face_not_brightest():
    """P-R1: the face holds few of the picture's top-3% values (the lightest light is reserved elsewhere)"""
    fig = build_figure("oil painting portrait of a pale young woman with long dark hair", "paint", 256, 2)
    img = sp.render(fig, 256, 2, [])
    m = sp.poly_mask(sp.Canvas(256, 256), fig.layout.face, 0)
    assert sp.stats(img, m) < 0.2


def test_media_words():
    assert sp.media_of("watercolour portrait of a man") == "watercolor"
    assert sp.media_of("gouache portrait") == "gouache"
    assert sp.media_of("realistic portrait of a woman") == "realistic"
    assert sp.media_of("painted portrait") == "oil"


def test_standin_path():
    img = sp.render_text("oil portrait of a boy with short red hair", seed=1, W=160, H=200)
    assert img.shape == (200, 160, 3)
