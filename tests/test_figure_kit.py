"""wave 18 kit lane: pydraw.figure kit / canon / layout / hair layout / value / wiring (fast, CPU)"""
import os
import numpy as np
import pytest

from pydraw.figure import kit as K, canon as C, value as V
from pydraw.figure.layout import Person, Pose, build
from pydraw.figure.hairlayout import build as build_hair
from pydraw import figure as FG


def test_shape_coverage_is_area():
    # analytic AA: a circle of radius 20 covers pi r^2 to within a pixel ring's rounding
    P = K.ellipse((50.3, 49.7), 20, 20, n=200)
    cov = K.shape_mask(P, 100, 100)
    assert abs(cov.sum() - np.pi * 400) < 6
    assert 0 < cov[49, 30] < 1 or 0 < cov[50, 30] < 1 or 0 < cov[49, 31] < 1     # fractional on the edge
    hard = K.shape_mask(P, 100, 100, aa=False)
    assert set(np.unique(hard)) <= {0.0, 1.0}


def test_offset_grows_and_shrinks():
    P = K.ellipse((50, 50), 20, 15, n=64)
    a0 = abs(K.signed_area(P))
    assert abs(K.signed_area(K.offset(P, 3))) > a0 > abs(K.signed_area(K.offset(P, -3)))
    assert abs(K.signed_area(K.offset(P[::-1], 3))) > a0       # orientation-independent


def test_stroke_taper_and_pixel_line():
    cov = K.stroke_mask(np.array([[10, 50], [90, 50]], float), 6, 100, 100, kind=None)
    assert cov[50, 50] == 1.0 and cov[50, 5] == 0
    sw = K.stroke_mask(K.resample(np.array([[10, 50], [90, 50]], float), 2), 6, 100, 100, kind="swell")
    assert sw[50, 12:16].sum() < sw[50, 48:52].sum() * 1.1
    pts = K.pixel_line([(0, 0), (10, 4), (20, 0)])
    # pixel-perfect: no L-shaped doubles (three pixels forming an elbow)
    for p, q, r in zip(pts, pts[1:], pts[2:]):
        assert not ((p[0] == q[0] or p[1] == q[1]) and (q[0] == r[0] or q[1] == r[1]) and p[0] != r[0] and p[1] != r[1])


def test_hatch_and_streamlines():
    rng = np.random.default_rng(0)
    fam = K.hatch_family([(10, 10), (50, 20), (90, 10)], 6, 4, 1.5, 0.6, (0, 0), (.3, .3), rng)
    assert 3 <= len(fam) <= 6 and all(len(p) >= 3 for p, w in fam)
    th = K.flow_field([np.array([[10, 50], [90, 50]], float)], 100, 100, 4)
    val = np.full(th.shape, 0.6, np.float32)
    ins = np.ones(th.shape, np.float32)
    S = K.streamlines(th, val, ins, 4, rng, min_space=3, length=(20, 60))
    assert len(S) > 5
    # flow along the guide: mostly horizontal strokes
    d = np.concatenate([np.diff(P, axis=0) for P, v in S])
    assert np.abs(d[:, 0]).mean() > 2 * np.abs(d[:, 1]).mean()


def test_pixcanvas():
    pc = K.PixCanvas(16, 16, [(0, 0, 0), (1, 1, 1)])
    m = pc.poly([(3, 3), (12, 3), (12, 12), (3, 12)], 1)
    pc.outline_outside(m, 0)
    pc.stamp(0, 0, ["ab", " a"], {"a": 0, "b": 1})
    img = pc.rgb(bg=(0.5, 0.5, 0.5))
    assert img.shape == (16, 16, 3) and img.dtype == np.uint8
    assert len({tuple(c) for c in img.reshape(-1, 3)}) <= 3


def test_canon_ranges_and_seed():
    for st in ("anime", "ink", "paint", "pixel"):
        T = C.table(st)
        for k, v in T.items():
            assert v[0] <= v[1], (st, k)
        a, b = C.resolve(st, 1), C.resolve(st, 2)
        assert a != b                                    # every person varies with the seed
        for k, v in T.items():
            assert v[0] - 1e-6 <= C.resolve(st, 3, age=30)[k] <= v[1] + 1e-6
    assert C.resolve("anime", 0)["eye_y"] > C.resolve("paint", 0)["eye_y"] + 0.08     # A1 vs Loomis


def test_person_and_pose_from_text():
    p = Person.from_text("portrait of an old woman with curly grey hair", 1)
    assert p.sex == 0 and p.age > 60 and p.hair_style == "curly" and p.hair_color == "grey"
    p = Person.from_text("close-up of a teenage boy with a brown bob", 1)
    assert p.sex == 1 and 13 <= p.age <= 17 and p.hair_style == "bob" and p.hair_color == "brown"
    p = Person.from_text("bust of a black man with a beard", 1)
    assert p.skin > 0.8 and p.beard
    p = Person.from_text("a woman with black hair", 1)
    assert p.hair_color == "black"
    assert abs(Pose.from_text("three-quarter view", 0).yaw) > 20
    assert abs(Pose.from_text("front view", 0).yaw) < 5


@pytest.mark.parametrize("style", ["anime", "ink", "paint", "pixel"])
def test_layout_front_symmetric_and_turned(style):
    P = Person(age=30, sex=0, hair_style="long", seed=1)
    L = build(P, Pose(0, 0, 0), style, 256)
    eL, eR = L.pt["eye_L"], L.pt["eye_R"]
    assert eL[0] > eR[0] and abs(eL[1] - eR[1]) < 0.5            # subject's left = viewer's right
    assert abs((eL[0] + eR[0]) / 2 - L.pt["chin"][0]) < 1.0
    assert L.pt["crown"][1] < L.pt["eye_L"][1] < L.pt["nose_base"][1] < L.pt["mouth_c"][1] < L.pt["chin"][1]
    assert L.pt["shoulder_L"][1] < 256                            # shoulders in frame (X9)
    T = build(P, Pose(35, 0, 0), style, 256)                     # face turns toward +x
    assert T.far == "L" and T.eyes["L"]["w"] < 0.85 * T.eyes["R"]["w"]
    assert T.pt["nose_tip"][0] > (T.pt["eye_L"][0] + T.pt["eye_R"][0]) / 2
    assert not T.ears["L"]["visible"] and T.ears["R"]["visible"]


@pytest.mark.parametrize("hs", ["short", "long", "bob", "ponytail", "curly", "bun", "bald"])
def test_hair_layout_styles(hs):
    P = Person(age=30, sex=0, hair_style=hs, seed=2)
    L = build(P, Pose(25, 0, 0), "anime", 256)
    HL = build_hair(L)
    if hs == "bald":
        assert HL.cap is None
        return
    assert HL.cap is not None and len(HL.cap) > 10
    assert HL.hairline.shape[1] == 2 and len(HL.guides) > 3 and HL.highlight is not None
    if hs == "ponytail":
        assert HL.tie is not None and any(l.group == "tail" for l in HL.locks)
    if hs == "bun":
        assert HL.bun is not None
    if hs in ("long", "bob"):
        assert HL.back is not None


def test_value_plan():
    P = Person(skin=0.9, hair_color="blonde", seed=1)
    pl = V.plan("paint", P, 1)
    assert V.luma(pl.materials["skin"]) < 0.3 < V.luma(pl.materials["hair"])
    s = pl.shadows["skin"]
    assert s[0] >= s[2]                       # skin shadow warm, never purple (A3, P-R9)
    R = V.ramp((0.8, 0.5, 0.3), 3)
    assert V.luma(R[0]) < V.luma(R[1]) < V.luma(R[2])
    pal = V.pixel_palette((0.9, 0.7, 0.6), (0.3, 0.2, 0.1), (0.2, 0.3, 0.6))
    assert 7 <= len(pal) <= 9


def test_portrait_detection_and_style():
    assert FG.portrait_framing("portrait of an old woman") == "portrait"
    assert FG.portrait_framing("close-up of a man with a beard") == "closeup"
    assert FG.portrait_framing("half-body portrait of a girl") == "half"
    assert FG.portrait_framing("portrait of a dog") is None
    assert FG.portrait_framing("two women talking") is None
    assert FG.portrait_framing("pen and ink portrait of a bearded man, three-quarter view") == "portrait"
    assert FG.portrait_framing("a man walking in the park") is None
    assert FG.style_for("pen and ink portrait of a man")[0] == "ink"
    assert FG.style_for("watercolor portrait of a girl") == ("paint", "watercolor")
    assert FG.style_for("anime portrait of a girl")[0] == "anime"
    assert FG.style_for("portrait of a girl")[0] == "pixel"


def test_flat_demo_and_plot_knob(monkeypatch):
    from pydraw.figure import flat
    fig = FG.build_figure("portrait of a woman with a bun", "paint", 128, 3)
    img = flat.render(fig)
    assert img.shape == (128, 128, 3) and img.dtype == np.uint8 and img.std() > 10
    img = flat.render(fig, pixel=True)
    assert img.shape == (128, 128, 3)
    import pydraw
    monkeypatch.setenv("PYDRAW_EXP", "")
    a = pydraw.plot("portrait of a woman with a bun", seed=1, size=128)
    assert not any("fig2d" in t for t in a.trace)                # knob fig2d default OFF
    monkeypatch.setenv("PYDRAW_EXP", "fig2d=1")
    b = pydraw.plot("portrait of a woman with a bun", seed=1, size=128)
    assert any("fig2d" in t for t in b.trace) and b.width == 128


def test_fig_masks():
    fig = FG.build_figure("portrait of a man with a beard and a ponytail", "ink", 96, 5)
    M = FG.fig_masks(fig)
    assert M["face"].sum() > 300 and M["hair"].sum() > 100 and M["beard"].sum() > 20
    assert M["figure"].max() == 1.0 and M["figure"].shape == (96, 96)
