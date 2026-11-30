"""wave 16 form lane: proportion / build tables, the bean SDF mass, limbs, toy blocks"""
import os
from pydraw.rig import human, body
from pydraw.rig.core import Camera, raster

LOOK = dict(skin=(220, 180, 150), top=(60, 110, 200), bottom=(55, 80, 135), shoes=(40, 34, 32), hair=(80, 50, 30),
            style="short", sleeves=True, px=150)


def test_canon_tables():
    assert abs(body.canon("toddler")["nh"] - 4.5) < 1e-6
    assert abs(body.canon("adult")["nh"] - 7.5) < 1e-6
    h = body.canon("adult", build="heavyset")
    n = body.canon("adult")
    assert h["W"]["belly"] > 0 and n["W"]["belly"] == 0
    assert h["W"]["pel"] > n["W"]["pel"] * 1.2 and h["head_k"] < n["head_k"]
    assert body.build_of(["fat"]) == "heavyset" and body.build_of(["skinny"]) == "slim"


def test_bean_and_limbs_raster():
    C = human.canon("adult", False, px=150, build="heavyset")
    B = human.solve(C, "walk", None, 1)
    P = human.masses(B, LOOK)
    assert any(p.kind == "sdf" for p in P)
    R = raster(P, Camera(B.view, 1, B.pitch, 150, (80, 160)), SS=2, blend=.06)
    assert R is not None and (R.P >= 0).sum() > 500


def test_form_off_restores_wave15():
    os.environ["PYDRAW_EXP"] = "form16=0"
    try:
        C = human.canon("adult", False)
        assert abs(C["nh"] - 7.6) < 1e-6
        P = human.masses(human.solve(C, "stand", None, 1), LOOK)
        assert not any(p.kind == "sdf" for p in P)
    finally:
        os.environ["PYDRAW_EXP"] = ""


def test_toy_blocks():
    from pydraw.understanding import parse
    from pydraw.toyscale import pre
    sc = parse("a toddler playing with blocks on the floor", [])
    pre(sc, [])
    cube = [e for e in sc["entities"] if e["concept"] == "cube"][0]
    assert cube["size"] < .5 and cube["attrs"]["fixed_scale"]


def test_loomis_landmarks_adult():
    """figures.md 2: arms hanging, the wrist sits near the crotch and the elbow near the navel"""
    C = human.canon("adult")
    B = human.solve(C, "stand", None, 1)
    crotch = C["hip_y"] - C["hh"] * .35
    assert abs(min(float(B.wri[1][1]), float(B.wri[-1][1])) - crotch) < C["hh"] * .3
    assert abs(float(B.elb[1][1]) - (C["hip_y"] + C["hh"] * .75)) < C["hh"] * .4
