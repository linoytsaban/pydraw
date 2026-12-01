"""head lane (wave 17): the head sculpt agrees with its own landmark dict (the single source of truth) and the hair
stands off the skull. CPU only, tiny probes."""
import numpy as np
import pytest

from pydraw.anatomy import head as hd
from pydraw.anatomy import hair as hr

WHO = ["woman", "man", "girl", "baby", "old man"]
SURFACE = ["crown", "stoss", "chin", "jaw_angle_L", "cheekbone_L", "zygion_L", "occiput", "chin_front"]


@pytest.mark.parametrize("who", WHO)
def test_landmarks_sit_on_the_sculpt(who):
    L = hd.landmarks(hd.HeadParams.of(who))
    names = SURFACE if who != "baby" else ["crown", "stoss", "occiput", "zygion_L"]
    P = np.stack([L[n] for n in names]).astype(np.float32)
    d = hd.skull_sdf(P, L)
    bad = {n: round(float(x), 3) for n, x in zip(names, d) if abs(x) > 0.035}
    assert not bad, f"{who}: landmarks off the surface by {bad}"


def test_eye_in_socket_and_mirror():
    L = hd.landmarks(hd.HeadParams(0.5, 30))
    for k in ("eye", "brow", "cheekbone", "jaw_angle", "ear_top", "mastoid", "zygion", "mouth"):
        a, b = L[k + "_L"], L[k + "_R"]
        assert a[0] > 0 > b[0] and np.allclose(a * [-1, 1, 1], b, atol=1e-6), k
    # the eyeball centre is inside the skull's front, the pupil (cornea front) is near the carved surface
    assert hd.skull_sdf(L["eye_L"][None].astype(np.float32), L)[0] < 0.0


def test_sex_and_age_change_construction():
    f = hd.landmarks(hd.HeadParams(0.0, 30))
    m = hd.landmarks(hd.HeadParams(1.0, 30))
    assert m["jaw_angle_L"][0] > f["jaw_angle_L"][0] + 0.02, "male jaw not wider (square vs round)"
    assert float(m["_neck_r"]) > float(f["_neck_r"])
    c = hd.landmarks(hd.HeadParams(0.5, 6))
    b = hd.landmarks(hd.HeadParams(0.5, 0.8))
    assert b["eye_L"][1] < c["eye_L"][1] < f["eye_L"][1], "eye line must drop from adult to child to baby"
    o = hd.landmarks(hd.HeadParams(0.0, 80))
    assert np.allclose(o["eye_L"], f["eye_L"]) and np.allclose(o["chin"], f["chin"]), "elder changed in construction"


def test_knobs_turn_rules_off(monkeypatch):
    L = hd.landmarks()
    p = (np.random.default_rng(0).random((2000, 3)).astype(np.float32) - 0.5) * 1.1
    d0 = hd.skull_sdf(p, L)
    for k in ("hd_sock", "hd_brow", "hd_cheek", "hd_jaw"):
        monkeypatch.setenv("PYDRAW_EXP", f"{k}=0")
        assert not np.allclose(hd.skull_sdf(p, L), d0), k
    monkeypatch.setenv("PYDRAW_EXP", "hd_tilt=0")
    a = hd.landmarks()["_neck_axis"]
    assert abs(float(a[2])) < 1e-6


@pytest.mark.parametrize("style", hr.STYLES)
def test_hair_shell_part_and_hairline(style):
    L = hd.landmarks(hd.HeadParams(0.5, 30))
    H = hr.build(L, style)
    lm = H.landmarks()
    assert lm["hair_top"][1] - L["crown"][1] >= 0.04, "helmet hair (H13)"
    assert abs(lm["parting"][0]) >= 0.03, "centred parting (H14)"
    # no hair over the face: the forehead below the hairline, the eyes, the nose and the chin are bare
    face = np.stack([L["stoss"], L["nose_tip"], L["chin_front"], L["pupil_L"], L["mouth_c"]]).astype(np.float32)
    face = face + np.array([0, 0, 0.01], np.float32)
    assert (H.sdf(face) > 0).all(), "hair covers the face"
    # the hair stands off the skull over the crown and the back
    for q in (L["crown"] + [0, 0.02, 0], L["occiput"] + [0, 0, -0.02]):
        assert H.sdf(np.asarray(q, np.float32)[None])[0] < 0, "no hair thickness off the skull"
