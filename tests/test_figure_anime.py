"""anime portrait lane (pydraw/figure/style_anime.py): every hairstyle x pose x age renders, is deterministic, varies with
the prompt, and the knob turns it off."""
import os
import numpy as np
import pytest
from pydraw.figure import style_anime as sa

STYLES = ["short", "long", "bob", "ponytail", "curly", "bun"]


@pytest.mark.parametrize("hs", STYLES)
@pytest.mark.parametrize("yaw", [0.0, 0.52, -0.52])
def test_every_hairstyle_and_pose_renders(hs, yaw):
    p = sa.params_from_prompt("anime portrait of a woman", 3)
    p.update(hair_style=hs, yaw=yaw)
    img = sa.render_prompt("", 3, 160, params=p)
    assert img.shape == (160, 160, 3) and img.dtype == np.uint8
    assert img.std() > 20                       # not blank
    assert (img.sum(-1) < 200).mean() > 0.005   # there is ink


@pytest.mark.parametrize("prompt", ["anime portrait of a little girl", "anime portrait of a teenage boy",
                                    "anime portrait of an old man with glasses", "manga portrait of an elderly woman, smiling",
                                    "cel shaded portrait of a man with dark skin, three quarter view"])
def test_ages_and_sexes(prompt):
    img = sa.render_prompt(prompt, 1, 160)
    assert img.shape == (160, 160, 3)


def test_parse_words():
    p = sa.params_from_prompt("anime portrait of a woman with a red ponytail and green eyes, three-quarter view", 0)
    assert (p["hair_style"], p["hair_color"], p["eye_color"], p["sex"]) == ("ponytail", "red", "green", "f")
    assert abs(p["yaw"]) > .3
    p = sa.params_from_prompt("anime portrait of an old man with long blue hair, smiling", 0)
    assert (p["age"], p["sex"], p["hair_style"], p["hair_color"], p["smile"]) == ("elderly", "m", "long", "blue", 1.0)
    p = sa.params_from_prompt("portrait of a little boy with dark skin and curly hair", 0)
    assert (p["age"], p["skin"], p["hair_style"]) == ("child", "dark", "curly")


def test_deterministic_and_varies():
    a = sa.render_prompt("anime portrait of a girl", 5, 128)
    b = sa.render_prompt("anime portrait of a girl", 5, 128)
    c = sa.render_prompt("anime portrait of a girl", 6, 128)
    assert np.array_equal(a, b) and not np.array_equal(a, c)


def test_canon_in_ranges():
    for age in ("child", "teen", "adult", "elderly"):
        for sex in "mf":
            for seed in range(4):
                c = sa.canon_for(dict(age=age, sex=sex, seed=seed))
                for k, r in sa.CANON.items():
                    key = {"eye_h_ratio": "eye_hr"}.get(k, k)
                    if key in c:
                        assert r[0] - 1e-9 <= c[key] <= r[1] + 1e-9, (k, c[key], r)


def test_knob_off(monkeypatch):
    monkeypatch.setenv("PYDRAW_EXP", "anime2d=0")
    assert sa.render_prompt("anime portrait of a girl", 0, 128) is None


@pytest.mark.parametrize("prompt", ["anime portrait of a girl with a blonde ponytail, three-quarter view",
                                    "manga portrait of an elderly bald man with glasses",
                                    "cel shaded bust of a man with a beard and a buzz cut"])
def test_through_the_kit(prompt):
    """the style-module contract: pydraw.figure.render_figure picks this module for anime words"""
    from pydraw.figure import render_figure
    trace = []
    img, fig = render_figure(prompt, "anime", 192, 2, trace=trace)
    assert img.shape == (192, 192, 3) and img.std() > 20
    assert any(t.startswith("anime:") for t in trace)
