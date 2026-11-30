"""wave 15 people lane: the rig core + human rig (canon, IK, poses, raster, sdf export)."""
import numpy as np
from pydraw.rig import core, human


def test_ik2_reaches_and_keeps_lengths():
    a, t = np.array([0, 1, 0.]), np.array([.3, .5, .2])
    m, e = core.ik2(a, t, .4, .35, np.array([0, 0, -1.]))
    assert abs(np.linalg.norm(m - a) - .4) < 1e-6 and abs(np.linalg.norm(e - m) - .35) < 1e-6
    assert np.linalg.norm(e - t) < 1e-6
    assert (m - a)[2] < 0 or abs((m - a)[2]) < .2   # bends toward the pole


def test_canon_ratios():
    for age, nh in (("adult", 7.5), ("child", 6.0), ("toddler", 4.5)):   # wave 16 form: figures.md 1, 4
        C = human.canon(age)
        assert abs(C["nh"] - nh) < 1e-6
        assert C["hip_y"] > C["knee_y"] > C["ankle_y"] > 0
        assert C["W"]["sh"] > C["W"]["hipj"]
    m, f = human.canon("adult"), human.canon("adult", fem=True)
    assert m["W"]["sh"] / m["W"]["pel"] > f["W"]["sh"] / f["W"]["pel"]   # men broader at the shoulders, women at the hips


def test_poses_solve_and_feet_on_ground():
    C = human.canon()
    for name in human.POSES:
        B = human.solve(C, name, None, 1)
        ys = [float(p[1]) for p in human._all_joints(B)]
        assert min(ys) > -.05 and max(ys) < 1.3, name
    B = human.solve(C, "stand", None, 1)
    assert abs(min(float(B.ankle[s][1]) for s in (1, -1)) - C["ankle_y"]) < 1e-6


def test_raster_and_sdf():
    C = human.canon()
    B = human.solve(C, "walk", "wave", 1)
    look = dict(skin=(220, 180, 150), top=(60, 110, 200), bottom=(50, 60, 90), shoes=(30, 30, 30), hair=(60, 40, 30))
    prims = human.masses(B, look)
    cam = core.Camera(B.view, 1, 6, 120, (60, 130))
    R = core.raster(prims, cam, SS=2, blend=.06)
    assert R is not None and (R.P >= 0).sum() > 500
    parts = core.to_sdf(prims)
    q = np.zeros((1, 3), np.float32) + np.array([0, .6, 0], np.float32)
    assert min(float(p.fn(q)[0]) for p in parts) < .05   # the torso is solid at hip height
