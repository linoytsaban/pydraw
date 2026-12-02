"""wave 20 bird lane: pydraw/creature2d/bird.py (2D-first birds, knob c2d / c2d_bird)"""
import os
import numpy as np
import pytest

from pydraw.canvas import Canvas
from pydraw.shading import Light
from pydraw.layout import Inst
from pydraw.creature2d import bird


class _Ctx:
    pass


def _ctx(text):
    c = _Ctx()
    c.L = Light((-.5, -.6, .62))
    c.scene = {"text": text, "place": None}
    c.time, c.y0, c.haze_color = "day", 40, (200, 220, 240)
    return c


def _inst(word, pose=None, h=60, x=80, y=130, k=0, concept="bird"):
    return Inst(concept=concept, word=word, x=x, y=y, h=h, w=h * 1.3, k=k, facing="right", bound=None, rel=None,
                info={"animal": True, "aspect": 1.3}, pose=pose, color=None, haze=0.0)


@pytest.fixture(autouse=True)
def _knob(monkeypatch):
    monkeypatch.setenv("PYDRAW_EXP", "c2d=1")


def test_lookup_rows():
    assert bird.lookup("bird", "sparrow") == "sparrow"
    assert bird.lookup("bird", "pigeons") == "pigeon"
    assert bird.lookup("owl", "barn owl") == "barn owl"
    assert bird.lookup("stork", "egret") == "egret"
    assert bird.lookup("duck", "mallard") == "duck"
    assert bird.lookup("dog", "beagle") is None          # whole words: a beagle is not an eagle
    assert bird.lookup("crane", "crane") is None         # the machine


def test_canon_ranges_pick_inside():
    rng = np.random.default_rng(0)
    row = bird.get("heron")
    P = bird.pick(row, rng)
    assert row["leg"][0] <= P["leg"] <= row["leg"][1]
    assert 1.1 <= P["bill"][0] <= 1.3        # animal-062 dagger bill 1.1-1.3 skull
    d = bird.get("duck")
    assert .45 <= d["bill"][0] <= .6          # animal-060 duck bill .45-.6 head


@pytest.mark.parametrize("ss", [1, 2])
@pytest.mark.parametrize("h", [14, 48, 160])
def test_draw_every_row(ss, h):
    for name in ("songbird", "robin", "owl", "barn owl", "duck", "goose", "swan", "pigeon", "heron", "gull",
                 "chicken", "rooster", "crow", "parrot", "eagle", "flamingo", "penguin", "chick"):
        for pose in (None, "flying", "swimming", "pecking"):
            cv = Canvas(200, 200, bg=(120, 140, 160), ss=ss)
            cv.cur_id = 5
            it = _inst(name, pose, h=h, x=100, y=150 if pose != "flying" else 100)
            ok = bird.draw(cv, _ctx("a %s" % name), it)
            if not ok:
                continue
            ids = np.array(cv.ids)
            assert (ids == 5).sum() > 0, (name, pose, h)
            assert hasattr(it, "c2d") and it.c2d["species"] == name


def test_grounded_animal_086(monkeypatch):
    it = _inst("sparrow")
    assert bird.grounded({"text": "a sparrow on the ground"}, it)
    assert not bird.grounded({"text": "a sparrow flying over a field"}, it)
    assert not bird.grounded({"text": "a flock of birds over the lake"}, _inst("birds"))
    assert not bird.grounded({"text": "an eagle"}, _inst("eagle", concept="eagle"))
    monkeypatch.setenv("PYDRAW_EXP", "c2d=1,c2d_bird_ground=0")
    assert not bird.grounded({"text": "a sparrow on the ground"}, it)
    monkeypatch.setenv("PYDRAW_EXP", "")
    assert not bird.grounded({"text": "a sparrow on the ground"}, it)


def test_pose_from_verb_and_place():
    assert bird.pose_for(_ctx("a duck walking"), _inst("duck", "walking"), "duck") == "walk"
    assert bird.pose_for(_ctx("a heron wading in a river"), _inst("heron", "walking"), "heron") == "wade"
    assert bird.pose_for(_ctx("an owl"), _inst("owl"), "owl") == "perch"
    assert bird.pose_for(_ctx("a pigeon"), _inst("pigeon"), "pigeon") == "stand"
    assert bird.pose_for(_ctx("a gull flying"), _inst("gull", "flying"), "gull") == "fly"


def test_landmarks_and_owl_three_quarter():
    cv = Canvas(200, 200, bg=(120, 140, 160), ss=2)
    cv.cur_id = 9
    it = _inst("owl", None, h=120, x=100, y=170, concept="owl")
    assert bird.draw(cv, _ctx("an owl on a branch"), it)
    rec = bird.LAST[9]
    for k in ("eye", "eye_far", "bill_tip", "feet", "head_c"):
        assert k in rec, k
    # three-quarter face: the two eyes at different distances from the head centre, eye line not level
    hc, e1, e2 = np.array(rec["head_c"]), np.array(rec["eye"]), np.array(rec["eye_far"])
    assert abs(np.linalg.norm(e1 - hc) - np.linalg.norm(e2 - hc)) > 1.0
    assert abs(e1[1] - e2[1]) > .5


def test_knob_off_package_declines(monkeypatch):
    monkeypatch.setenv("PYDRAW_EXP", "")
    from pydraw import creature2d
    cv = Canvas(64, 64, ss=1)
    assert creature2d.draw(cv, _ctx("a robin"), _inst("robin")) is False
    monkeypatch.setenv("PYDRAW_EXP", "c2d=1,c2d_bird=0")
    assert not bird.on("c2d_bird_ground")
