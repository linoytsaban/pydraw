"""wave 18 ink lane: pydraw.figure.style_ink renders any person in pen / pencil / charcoal, through the kit contract
and through its own stand-in layout; knobs switch single rules off."""
import os

import numpy as np
import pytest

from pydraw.figure import style_ink as S

PROMPTS = ["a pen and ink portrait of an old man with short grey hair, three-quarter view",
           "a pencil portrait of a girl with a blond ponytail",
           "a charcoal portrait of a woman with a brown bob"]


@pytest.mark.parametrize("use_kit", [True, False])
@pytest.mark.parametrize("prompt", PROMPTS)
def test_render_shapes_and_paper(prompt, use_kit):
    img = S.render_prompt(prompt, seed=1, size=512, use_kit=use_kit)
    assert img.dtype == np.uint8 and img.shape == (512, 512, 3)
    st = S.stats(S.draw.last)
    # O2: most of the face is paper, but the face is not blank; the hair is drawn (light hair: fewer, finer lines)
    assert 0.5 < st["paper_face"] < 0.99
    assert st["ink_hair"] > 0.02


@pytest.mark.parametrize("use_kit", [True, False])
def test_dark_hair_carries_the_blacks(use_kit):
    """C1 / R2: dark hair holds more ink than the face"""
    S.render_prompt("a pen and ink portrait of a young woman with long black hair", seed=3, size=512, use_kit=use_kit)
    st = S.stats(S.draw.last)
    assert st["ink_hair"] > 1.5 * st["ink_face"]


def test_kit_contract_render():
    from pydraw import figure as FG
    img, fig = FG.render_figure("pen and ink portrait of a young woman with long dark hair", "ink", size=384, seed=2)
    assert img is not None and img.shape == (384, 384, 3)
    assert img.std() > 10


def test_lit_contour_omitted_knob():
    """I1 / O1: with inkomit on, the lit side of the face carries less ink than the shadow side; off draws a closed outline"""
    p = "a pen and ink portrait of a man with short brown hair"
    S.render_prompt(p, seed=4, size=512, use_kit=False)
    on = S.stats(S.draw.last)
    assert on["lit_shadow"] < 1.0
    os.environ["PYDRAW_EXP"] = "inkomit=0"
    try:
        S.render_prompt(p, seed=4, size=512, use_kit=False)
        off = S.stats(S.draw.last)
    finally:
        os.environ.pop("PYDRAW_EXP")
    assert off["ink_face"] > on["ink_face"]


def test_light_side_mirrors():
    """light from either side: the shadow-side ink follows the light"""
    L1 = S.build_layout(S.person_from_prompt("a woman with long hair", 0), dict(yaw=0, light=1), 512)
    L2 = S.build_layout(S.person_from_prompt("a woman with long hair", 0), dict(yaw=0, light=-1), 512)
    a = S.draw(L1, None, seed=0).astype(float).mean(-1)
    b = S.draw(L2, None, seed=0).astype(float).mean(-1)
    cx = 256
    # darker (more ink) on the side away from the light
    assert a[150:400, 140:cx].mean() < a[150:400, cx:372].mean()
    assert b[150:400, cx:372].mean() < b[150:400, 140:cx].mean()
