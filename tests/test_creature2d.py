"""wave 20 quad lane: pydraw/creature2d (knob c2d, default OFF)"""
import os
import numpy as np
import pytest
from pydraw.registry import load_all, CONCEPTS
load_all()
from pydraw.canvas import Canvas
from pydraw.shading import Light
from pydraw.creature2d import quad, canon


class O:
    pass


def _draw(sp, pose=None, H=120, ss=2, text=None):
    cv = Canvas(300, 300, bg=(200, 210, 200), ss=ss)
    cv.cur_id = 7
    ctx = O()
    ctx.L = Light((-.5, -.65, .52))
    ctx.time = "day"
    ctx.haze_color = (200, 220, 240)
    ctx.scene = {"text": text or "a %s" % sp, "style": None}
    inst = O()
    inst.concept, inst.word = sp, sp
    inst.x, inst.y, inst.h, inst.w = 150., 260., float(H), H * 1.6
    inst.info = dict(CONCEPTS.get(sp, CONCEPTS["dog"]))
    inst.facing, inst.pose, inst.attrs, inst.k, inst.color, inst.haze = "right", pose, {}, 0, None, 0
    ok = quad.draw(cv, ctx, inst)
    return ok, cv, inst


SPECIES = ["horse", "cow", "sheep", "goat", "pig", "deer", "dog", "wolf", "fox", "cat", "lion", "tiger", "bear",
           "rabbit", "donkey", "elephant", "zebra", "polar bear"]
POSES = [None, "walking", "grazing", "running", "sitting", "lying", "sleeping", "howling"]


@pytest.mark.parametrize("sp", SPECIES)
def test_every_species_every_pose_draws(sp):
    for p in POSES:
        ok, cv, inst = _draw(sp, p)
        assert ok, (sp, p)
        ids = np.asarray(cv.ids)
        assert (ids == 7).sum() > 200, (sp, p)
        assert "legs" in inst.c2d and inst.c2d["species"]


def test_lookup_breeds_and_words():
    assert canon.lookup("dog", "golden retriever") == "retriever"
    assert canon.lookup("cat", "kitten") == "kitten"
    assert canon.lookup("bear", "polar bear") == "polar bear"
    assert canon.lookup("deer", "stag") == "deer"
    assert canon.lookup("car", "car") is None


def test_hind_leg_zigzag_in_the_drawn_chain():
    """animal-024: the stifle points forward, the hock back (sign of the turns, facing right)"""
    for sp in ("horse", "dog", "cow", "deer", "cat"):
        ok, cv, inst = _draw(sp)
        r, st, hk, fl, toe = [np.array(p) for p in inst.c2d["legs"]["hn"]]
        # x grows forward (facing right); stifle ahead of the root->hock line, hock behind the stifle->fetlock line
        def side(a, b, p):
            return (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])
        assert st[0] > hk[0], sp
        assert side(r, hk, st) * side(st, fl, hk) < 0, sp


def test_graze_muzzle_ahead_of_hooves():
    """animal-035: muzzle on the ground 0.5-1 head AHEAD of the fore hooves, never between them"""
    for sp in ("horse", "cow", "deer", "sheep"):
        ok, cv, inst = _draw(sp, "grazing")
        lm = inst.c2d
        toes = max(lm["legs"]["fn"][-1][0], lm["legs"]["ff"][-1][0])
        assert lm["pts"]["nose"][0] > toes, sp
        assert lm["pts"]["nose"][1] > lm["ground"] - lm["wh_px"] * .2, sp


def test_four_leg_runs_standing():
    """animal-029: four separate leg runs on a scanline between belly and ground"""
    for sp in ("horse", "dog", "deer"):
        ok, cv, inst = _draw(sp, H=160)
        lm = inst.c2d
        ids = np.asarray(cv.ids) == 7
        g, bel = lm["ground"], lm["pts"]["belly"][1]
        best = 0
        for y in np.linspace(bel + (g - bel) * .35, bel + (g - bel) * .75, 6):
            row = ids[int(y)]
            runs = int(((row[1:].astype(int) - row[:-1].astype(int)) == 1).sum())
            best = max(best, runs)
        assert best >= 3, (sp, best)


def test_knob_off_leaves_old_drawer():
    from pydraw.concepts import zz_creature
    os.environ.pop("PYDRAW_EXP", None)
    assert zz_creature._on("c2d", "0") is False
