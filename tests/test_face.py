"""wave 20 faces lane: expression parsing, the ew-unit tables, geometry, knob-off identity"""
import os
import numpy as np


def _env(v):
    os.environ["PYDRAW_EXP"] = v


def test_parse_emotion_ladders():
    from pydraw.figure import face as F
    assert F.parse_emotion("a laughing old man")[:2] == ("joy", 4)
    assert F.parse_emotion("a slight smile")[:2] == ("joy", 1)
    assert F.parse_emotion("a very angry woman")[:2] == ("anger", 4)
    assert F.parse_emotion("a man shouting")[:2] == ("anger", 5)
    assert F.parse_emotion("crying child")[:2] == ("sad", 3)
    assert F.parse_emotion("a terrified man")[:2] == ("fear", 3)
    assert F.parse_emotion("a woman not smiling")[0] == "neutral"
    assert F.parse_emotion("a bittersweet smile")[2] is not None
    assert F.parse_age("an 80 year old woman") == 80
    assert F.parse_age("a woman in her 70s") == 75


def test_tables_follow_the_rules():
    from pydraw.figure import face as F
    # human-320: inner brow higher than the outer brow in sadness; human-321: brow knot in anger
    for lv in range(1, 5):
        p = F.params("sad", lv)
        assert p["brow_in"] < p["brow_out"]
    for lv in range(1, 7):
        assert F.params("anger", lv)["brow_in"] > 0
    # human-307: white above the iris from anger level 3
    assert F.params("anger", 3)["upper_lid"] < 0
    # human-323: fear never shows the upper teeth
    assert all(F.params("fear", lv)["teeth"] in ("none", "lower") for lv in range(1, 4))


def test_mouth_geometry():
    from pydraw.figure import face as F
    g = F.mouth_geom(F.params("joy", 2), 0.75)
    assert g["kind"] == "closed" and g["slit"][0, 1] < g["slit"][8, 1]          # corners above the centre: a smile
    g = F.mouth_geom(F.params("sad", 1), 0.75)
    assert g["slit"][0, 1] > g["slit"][8, 1]                                     # corners down
    g = F.mouth_geom(F.params("surprise", 2), 0.75)
    h = g["bot"][:, 1].max() - g["top"][:, 1].min()
    w = g["top"][:, 0].max() - g["top"][:, 0].min()
    assert g["kind"] == "open" and h > 0.3 and w < 1.2                          # a relaxed oval
    g = F.mouth_geom(F.params("joy", 3), 0.75)
    assert g["teeth_up"] is not None and g["teeth_lo"] is None                    # human-308 true smile
    assert F.mouth_geom(F.params("joy", 4), 0.75)["chin_dy"] < F.mouth_geom(F.params("surprise", 3), 0.75)["chin_dy"]


def test_layout_and_render_on():
    _env("fig2d=1,fx_face=1")
    from pydraw.figure import render_figure, build_figure
    fig = build_figure("portrait of a crying old woman in a straw hat", "ink", 256, 0)
    L = fig.layout
    assert L.fx is not None and L.fx.emotion == "sad"
    assert any(c["kind"] == "tear" for c in L.creases)
    for st, v in (("anime", "anime"), ("pixel", "pixel"), ("ink", "pencil"), ("paint", "oil")):
        img, f = render_figure("portrait of a laughing knight with a beard, " + v, st, 128, 1, "portrait", v)
        assert img.shape == (128, 128, 3)
    _env("")


def test_knob_off_unchanged():
    _env("fig2d=1")
    from pydraw.figure import build_figure
    fig = build_figure("portrait of a laughing old man", "ink", 256, 0)
    assert getattr(fig.layout, "fx", None) is None and getattr(fig.person, "face_spec", None) is None
