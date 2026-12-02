"""wave 20 body lane (pydraw/figure/body*.py): canon ranges, pose signs, determinism, claim record, knob default OFF."""
import math
import os

import numpy as np

from pydraw.figure import body
from pydraw.figure.body_canon import canon
from pydraw.figure.body_pose import pose_for, POSES, ACTS, solve


def test_canon_ranges():
    for style in ("paint", "ink", "anime", "pixel"):
        for sex in ("m", "f"):
            for seed in range(4):
                C = canon(style, 30, sex, "normal", 400, seed)
                assert .74 <= C["hand"] <= .86              # human-338 / human-074
                assert .9 <= C["foot"] <= 1.14              # human-359 (women x .86 .. men 1.14)
                assert .225 <= C["thigh"] / C["N"] <= .26     # WAVE20 brief thigh 1.9-2.0 H of 8 (scaled by heads tall)
                assert 6.2 <= C["N"] <= 7.7
    assert canon("anime", 30, "m", "normal", 400, 0, book=True)["N"] < 6.5   # copy P4 book adult
    assert canon("paint", 5, "m", "normal", 400, 0)["N"] < 6.2                # human-398 child
    small = canon("pixel", 30, "m", "normal", 50, 0)["N"]
    assert 3.0 <= small <= 4.6                                                 # scale.md S3 small pixel figure


def test_pose_signs_and_asymmetry():
    for name in POSES:
        for seed in range(3):
            p = pose_for(name, None, seed)
            assert p.P["kn"] >= 0 and p.P["kf"] >= 0 and p.P["en"] >= 0 and p.P["ef"] >= 0
            # near and far limbs differ (copy P6)
            assert abs(p.P["sn"] - p.P["sf"]) + abs(p.P["en"] - p.P["ef"]) + abs(p.P["hn"] - p.P["hf"]) > 3
    for act in ACTS:
        p = pose_for("stand", act, 1)
        assert p.act == act


def test_bend_is_bent_and_balanced():
    C = canon("paint", 30, "f", "normal", 300, 0)
    B = body.pose_body(C, pose_for("bend", None, 2), 256, 450, 300, 1)
    neck, pel = B.J["neck"], B.J["pelvis"]
    tilt = math.degrees(math.atan2(abs(neck[0] - pel[0]), pel[1] - neck[1]))
    assert tilt > 45                                   # copy P1 torso tilt 60-120 (screen, foreshortened by yaw)
    feet = sorted([B.J["an_n"][0], B.J["an_f"][0], B.J["toe_n"][0], B.J["toe_f"][0]])
    # the head is ahead of the feet, the hips behind them (counterweight, copy P12)
    assert (B.J["head"][0] - feet[-1]) * B.facing > 0
    assert (pel[0] - feet[-1]) * B.facing < 0


def test_deterministic_and_claim():
    a, Ba = body.figure_image("walk", None, "paint", 256, seed=3)
    b, Bb = body.figure_image("walk", None, "paint", 256, seed=3)
    assert (a == b).all()
    c = Ba.claim()
    for k in ("verb", "J", "H", "heads_tall", "support", "facing", "knee", "elbow"):
        assert k in c
    for k in ("crown", "chin", "hand_n", "hand_f", "an_n", "an_f", "kn_n", "kn_f"):
        assert k in c["J"]


def test_styles_render():
    for st in ("paint", "anime", "ink", "pixel"):
        img, B = body.figure_image("sit", "hands", st, 256, seed=1)
        assert img.shape[2] == 3 and img.std() > 5


def test_hand_ik_keeps_bend_sign():
    C = canon("paint", 30, "m", "normal", 300, 0)
    B = body.pose_body(C, pose_for("stand", None, 0), 256, 450, 300, 1, targets={"hand_near": (330, 260)})
    hx, hy = B.J["wr_n"]
    assert math.hypot(hx - 330, hy - 260) < 40
    # the elbow sits below the shoulder-wrist line (elbows bend down / back)
    sh, el, wr = B.J["sh_n"], B.J["el_n"], B.J["wr_n"]
    cross = (wr[0] - sh[0]) * (el[1] - sh[1]) - (wr[1] - sh[1]) * (el[0] - sh[0])
    assert cross * B.facing >= -1e-6


def test_knob_default_off():
    os.environ.pop("PYDRAW_EXP", None)
    assert body.draw_scene_person(None, None, None, {}) is False


def test_verbs_from_text():
    from pydraw.figure.body_pose import verb_from_text as v
    assert v("three women gleaning wheat in a harvested field, oil painting") == ("bend", None)
    assert v("oil painting of a woman sitting on a chair")[0] == "sit"
    assert v("an artist painting at an easel") == (None, "paint")
    assert v("a farmer leading a donkey") == ("walk", "lead")
    assert v("a girl waving, watercolor") == (None, "wave")
