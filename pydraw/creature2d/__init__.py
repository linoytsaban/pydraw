"""creature2d: animals drawn 2D-first, the way animal illustrators build them (wave 20; knob c2d, default OFF).

  draw(cv, ctx, inst) -> bool     True = drawn here; False = the old drawer (rig / sprite) takes over
Lanes: quad.py (four-legged animals, quad lane: canon.py, kit.py, this file), bird.py (bird lane).
Knobs (PYDRAW_EXP): c2d=1 turns the package on; c2d_quad=0 / c2d_bird=0 per lane; c2d_<species>=0 per species
(c2d_fox=0, c2d_polar_bear=0).
After a draw, inst.c2d holds the landmarks in canvas px for critics (bench/critic13): species, pose, facing, wh_px
(withers height px), ground, pts {nose, eye, poll, withers, croup, tailroot, chest, buttock, brisket, belly}, legs
{fn, ff, hn, hf: [root, elbow / stifle, carpus / hock, fetlock, toe]}."""
import os
from .kit import knob, on


def enabled():
    return knob("c2d", knob("astra", "0")) != "0"


def draw(cv, ctx, inst):
    if not enabled():
        return False
    try:
        try:
            from . import bird as _bird      # the bird lane's module (may not exist yet)
        except ImportError:
            _bird = None
        if _bird is not None and on("c2d_bird") and hasattr(_bird, "covers") and _bird.covers(inst):
            return bool(_bird.draw(cv, ctx, inst))
        if on("c2d_quad"):
            from . import quad
            return bool(quad.draw(cv, ctx, inst))
    except Exception:
        if os.environ.get("PYDRAW_RIG_DEBUG"):
            raise
    return False
