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


# ------------------------------------------------------------------------------------------- kit2 (wave 18 round 2)
def test_kit2_skin_wins_over_hair_words():
    p = Person.from_text("an old woman with a white bun and brown skin", 0)            # anime lane 15:02
    assert p.skin > 0.55 and p.hair_color == "white" and p.hair_style == "bun"
    p = Person.from_text("a woman with dark brown skin and black hair in a bun", 0)
    assert p.skin >= 0.75 and p.hair_color == "black"
    # 'light' in a lighting phrase and 'white' in 'white beard' are never skin words: word values are exact
    # (0.15, 0.12), a seeded skin carries noise
    for seed in range(8):
        assert Person.from_text("portrait of a man with dark hair, soft light from the right", seed).skin not in (0.15, 0.85)
        assert Person.from_text("an old man with a white beard, light from the left", seed).skin not in (0.15, 0.12)
    assert Person.from_text("a black woman with short hair", 0).skin > 0.8
    assert Person.from_text("a dark-skinned girl", 0).skin > 0.8


def test_kit2_wavy_ponytail_beard_glasses_parse():
    p = Person.from_text("a young man with short wavy black hair, front view", 0)
    assert p.hair_style == "short" and p.wavy and p.hair_color == "black"
    p = Person.from_text("a woman with long wavy red hair", 0)
    assert p.hair_style == "long" and p.wavy
    assert Person.from_text("a woman with curly hair", 0).hair_style == "curly"
    p = Person.from_text("an old man with a white beard and short grey hair", 0)
    assert p.beard == "full" and p.beard_color == "white" and p.hair_color == "grey"
    p = Person.from_text("an old man with a grey beard", 0)
    assert p.beard_color == "grey" and p.hair_color == "grey"            # unprompted hair follows the beard
    p = Person.from_text("a bald man with a dark beard and tan skin", 0)
    assert p.beard and p.beard_color == "dark" and p.hair_style == "bald" and abs(p.skin - 0.45) < 0.01
    p = Person.from_text("charcoal portrait of a bearded old man", 0)
    assert p.sex == 1 and p.beard == "full"
    p = Person.from_text("a man with glasses and stubble", 0)
    assert p.glasses and p.beard == "short"
    assert Person.from_text("a girl with bangs", 0).fringe == "full"
    assert Person.from_text("a woman with slicked back hair", 0).fringe == "none"


def test_kit2_pose_light_and_turn_words():
    for seed in range(5):
        assert Pose.from_text("portrait, light from the left", seed).light_side == -1
        assert Pose.from_text("portrait, lit from the upper right", seed).light_side == 1
        assert Pose.from_text("portrait, window light from the right", seed).light_side == 1
        assert Pose.from_text("portrait of a woman", seed).light_side is None
        assert Pose.from_text("portrait, head turned to the left", seed).yaw < -15
        assert Pose.from_text("portrait, turned right", seed).yaw > 15
        assert Pose.from_text("portrait, looking to the right", seed).yaw > 15
        fig = FG.build_figure("portrait of a man, three-quarter view, light from the left", "paint", 128, seed)
        assert fig.layout.light_side == -1
        fig = FG.build_figure("portrait of a man, three-quarter view, light from the right", "paint", 128, seed)
        assert fig.layout.light_side == 1


def test_kit2_beard_and_glasses_reach_the_layout_every_style():
    for st in ("pixel", "anime", "ink", "paint"):
        for t in ("portrait of an old man with a white beard", "portrait of a bald man with a dark beard",
                  "charcoal portrait of a bearded old man", "portrait of a man with glasses"):
            fig = FG.build_figure(t, st, 96, 0)
            if "glasses" in t:
                assert fig.layout.glasses is not None
            else:
                assert fig.layout.beard is not None and "beard" in fig.plan.materials
    fig = FG.build_figure("portrait of an old man with a white beard and black hair", "paint", 96, 0)
    assert V.luma(fig.plan.materials["beard"]) > V.luma(fig.plan.materials["hair"]) + 0.3


def test_kit2_fringe_odds():
    def frac(hs, sex, style, n=60):
        return np.mean([build_hair(build(Person(age=30, sex=sex, hair_style=hs, seed=s), Pose(0, 0, 0), style, 96, seed=s),
                                   style, s).fringe == "none" for s in range(n)])
    assert frac("short", 1, "ink") > 0.45                  # men's short hair mostly without a fringe
    assert frac("bun", 0, "paint") > 0.5                   # buns mostly without
    assert frac("long", 0, "anime") < 0.35                 # anime long hair mostly with bangs (A6)
    P = Person.from_text("portrait of a man with short hair and bangs", 1)
    assert build_hair(build(P, Pose(0, 0, 0), "ink", 96), "ink").fringe == "full"


def _mask(P, S=256):
    return K.shape_mask(np.asarray(P, float), S, S, aa=False) > 0.5


@pytest.mark.parametrize("hs", ["long", "bob", "curly", "short", "ponytail", "bun"])
@pytest.mark.parametrize("style", ["real", "anime"])
def test_kit2_locks_never_cover_the_eyes(hs, style):
    for yaw in (0, 32, -32):
        for seed in range(3):
            P = Person(age=30, sex=0, hair_style=hs, seed=seed, wavy=seed == 1)
            L = build(P, Pose(yaw, 0, 0), style, 256, seed=seed)
            HL = build_hair(L, style, seed)
            eyes = _mask(L.eyes["L"]["outline"]) | _mask(L.eyes["R"]["outline"])
            for lk in HL.locks:
                if lk.group == "side":      # bangs may reach the brows in anime (A6); back / tail locks hang behind (z < -1)
                    assert not (_mask(lk.poly()) & eyes).any(), (hs, style, yaw, seed, lk)
            if HL.cap is not None and style == "real":
                assert (_mask(HL.cap) & eyes).sum() <= 2, (hs, yaw, seed)


def test_kit2_side_locks_taper_and_curve():
    P = Person(age=30, sex=0, hair_style="long", seed=4, wavy=True)
    L = build(P, Pose(0, 0, 0), "real", 256, seed=4)
    side = [lk for lk in build_hair(L, "real", 4).locks if lk.group == "side"]
    assert len(side) >= 4
    for lk in side:
        assert lk.w1 < 0.35 * lk.w0                         # tapered, not a rail
        sp = K.resample(lk.spine, 2.0)
        chord = sp[-1] - sp[0]
        n = np.array([-chord[1], chord[0]]) / np.linalg.norm(chord)
        assert np.ptp((sp - sp[0]) @ n) > 0.01 * L.H        # the spine bends
    # neighbours are not parallel copies: the gap between two locks of a side changes along the length
    a, b = side[0], side[1]
    m = min(len(a.spine), len(b.spine))
    gap = np.hypot(*(K.resample(a.spine, 1.0)[:m] - K.resample(b.spine, 1.0)[:m]).T)
    assert np.ptp(gap) > 0.02 * L.H


def test_kit2_bob_one_mass_to_the_jaw_and_3q_skull_cover():
    P = Person(age=30, sex=0, hair_style="bob", seed=2)
    L = build(P, Pose(0, 0, 0), "real", 256, seed=2)
    HL = build_hair(L, "real", 2)
    cap = _mask(HL.cap)
    face = _mask(L.face)
    # rows from the temple to the jaw: cap hair right outside the face contour on both sides (no ear-muff gap)
    for y in np.linspace(L.pt["brow_mid_L"][1], L.pt["mouth_c"][1], 6).astype(int):
        xs = np.nonzero(face[y])[0]
        for x in (xs.min() - 2, xs.max() + 2):
            assert cap[y, x], (y, x)
    assert np.nonzero(cap)[0].max() < L.pt["chin"][1] + 0.12 * L.H     # ends near the jaw, not the shoulders
    # a turned short haircut: the back of the skull on the near side is hair down to the ear row
    P = Person(age=30, sex=1, hair_style="short", seed=1)
    L = build(P, Pose(32, 0, 0), "real", 256, seed=1)
    HL = build_hair(L, "real", 1)
    cap = _mask(HL.cap)
    face = _mask(L.face)
    ear = L.ears[L.near]
    back = -1                                   # yaw > 0: the back of the head is on the image left
    eo = np.asarray(ear["outline"])
    for y in (int(eo[:, 1].min() - 0.03 * L.H), int(ear["c"][1])):     # above the ear and beside it
        xs = np.nonzero(face[y])[0]
        assert cap[y, xs.min() + 1], y                                  # just inside the back silhouette


def test_kit2_canon_neck_neckline_paint_frame():
    for seed in range(4):
        fig = FG.build_figure("oil painting portrait of a woman", "paint", 256, seed)
        L = fig.layout
        assert 0.42 <= L.H / 256 <= 0.52 + 1e-3
        chin_pit = (L.pt["pit"][1] - L.pt["chin"][1]) / L.H
        assert 0.18 < chin_pit < 0.36, chin_pit
        nlc = L.neckline[2]
        assert (nlc[1] - L.pt["pit"][1]) / L.H < 0.16          # the neckline sits near the pit: no bib
    T = C.table("ink")
    assert T["line_accent"][:2] == (0.0073, 0.0122) and T["face_paper"][:2] == (0.55, 0.65)


def test_kit2_bald_young_man_has_skull_arc():
    P = Person(age=30, sex=1, hair_style="bald", seed=0)
    HL = build_hair(build(P, Pose(-30, 0, 0), "ink", 128), "ink")
    assert HL.cap is None and len(HL.cap_outer) > 3


def test_kit2_ink_and_pixel_draw_the_beard(monkeypatch):
    t = "portrait of a bald man with a dark beard, front view"
    for st in ("pixel", "ink"):
        monkeypatch.setenv("PYDRAW_EXP", "")
        a, fig = FG.render_figure(t, st, 256, 0)
        monkeypatch.setenv("PYDRAW_EXP", "px_kitbeard=0,inkbeard=0")
        b, _ = FG.render_figure(t, st, 256, 0)
        Lb = fig.rebuild(size=256).layout
        m = _mask(Lb.beard["outline"])
        da = a.astype(float).mean(2)[m].mean()
        db = b.astype(float).mean(2)[m].mean()
        assert da < db - 15, (st, da, db)
