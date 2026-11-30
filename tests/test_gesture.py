"""wave 16 gesture lane: line of action, balance and the silhouette critic (docs/research16/figures.md F10-F13, F19, F21, F22)"""
import os
import numpy as np
from pydraw.rig import human, pose, check
from pydraw.rig.core import Camera

LOOK = dict(skin=(200, 150, 120), top=(60, 110, 200), bottom=(55, 80, 135), shoes=(40, 34, 32), hair=(60, 40, 30),
            style="short", sleeves=True, fem=False, px=200)


def _solve(name, act=None):
    return human.solve(human.canon(), name, act, 1)


def test_static_com_over_support():
    for name, act in (("stand", None), ("stand", "point"), ("stand", "carry"), ("stand", "reach_up"), ("stand", "chop")):
        B = _solve(name, act)
        hull = pose._hull2([(p[0], p[2]) for p in pose.support_points(B)])
        off = pose.hull_offset(hull, (B.com[0], B.com[2]))
        assert np.linalg.norm(off) < .02, (name, act, off)


def test_run_top_ahead_of_base():
    B = _solve("run")
    fwd = B.Rp @ np.array([0, 0, 1.0])
    fwd = np.array([fwd[0], 0, fwd[2]]) / np.linalg.norm(fwd[[0, 2]])
    sup = pose.support_points(B)
    assert sup, "a run keeps a foot on the ground"
    assert float(B.head_c @ fwd) > max(float(p @ fwd) for p in sup) - .02   # F12: the top ahead of the base


def test_carry_bends_knees_and_counter_arm():
    B = _solve("stand", "carry")
    assert min(B.bend[("knee", s)][0] for s in (1, -1)) > 8            # F22
    B = _solve("stand", "point")
    assert B.gesture.get("counter")                                     # F16


def test_gesture_off_is_wave15():
    old = os.environ.get("PYDRAW_EXP", "")
    os.environ["PYDRAW_EXP"] = "gesture=0"
    try:
        B = _solve("stand", "point")
        assert getattr(B, "gesture", None) is None
    finally:
        os.environ["PYDRAW_EXP"] = old


def test_silhouette_critic():
    B = _solve("stand", "point")
    prims = human.masses(B, LOOK)
    sil = check.silhouette(prims, Camera(B.view, 1, B.pitch, 72, (0, 0)), check.HUMAN_TRUNK, check.HUMAN_ARMS + ("head",))
    assert sil["reads"] >= 2 and sil["h"] > 50
    B2, rep = check.refine_human(human.canon(), "stand", "point", 1, {}, LOOK)
    assert rep["evals"] >= 1 and np.isfinite(rep["score"])


def test_contact_parses():
    import pydraw
    tr = []
    sc, _, _ = pydraw.prepare("a woman shaping a clay pot on a potter's wheel", 0, 1.0, tr)
    cs = [e["concept"] for e in sc["entities"]]
    assert "potter's wheel" in cs and "cooking pot" not in cs
    assert not any(r == "on" and sc["entities"][a]["concept"] == "person" for a, r, b in sc["relations"])
    tr = []
    sc, _, _ = pydraw.prepare("a mother carrying her son on her shoulders", 0, 1.0, tr)
    assert any((e.get("attrs") or {}).get("shoulder_ride") for e in sc["entities"])
