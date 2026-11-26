"""Small playthings that open vocabulary had no model for (language shift 3).

marble : a glass marble (marble.n.02, "a small ball of glass used in games"): a clear tinted sphere with a twisted
         coloured ribbon (the cat's eye) running through it and out to the skin, so it reads in pixel sprites too.
         Several marbles with no colour named come in different colours.

The rock sense of "marble" stays a material ("made of marble", "a marble statue"); the noun alone is the toy
(open_vocab pins the word to marble.n.02). Knob: PYDRAW_LANG_OFF=marbles.
Pure code: SDF geometry, hand-written parameters, WordNet as a dictionary.
"""
import os as _os
import numpy as np
from . import family, taxon
from ..models import Part, V
from .. import sdf as S

EYE = [(220, 60, 50), (40, 110, 210), (250, 190, 40), (60, 170, 90), (150, 70, 190), (245, 120, 40)]
GLASS = [(200, 230, 240), (215, 240, 215), (240, 235, 215), (225, 215, 240)]


@family("marble", aspect=1.0, twist=7.0, spec=.95, rough=.05)
def f_marble(P, col, inst=None):
    """rule: a marble = a glass ball (slightly tinted) with a twisted ribbon of colour through its middle; the ribbon
    reaches the skin so the colour shows from outside"""
    k = 0
    if inst is not None:
        k = int(abs(getattr(inst, "x", 0) or 0) * 7.3 + abs(getattr(inst, "y", 0) or 0) * 3.1 + 5 * getattr(inst, "k", 0))
    eye = col if (col is not None and not (inst is not None and getattr(inst, "color", "x") is None)) else EYE[k % len(EYE)]
    g = GLASS[k % len(GLASS)]
    glass = tuple(int(a * .45 + b * .55) for a, b in zip(eye, g))   # tinted by its eye: small marbles read as colours
    c = V(0, .5, 0)
    ball = lambda p: S.sphere(p, c, .5)
    tw = float(P.twist)

    def ribbon(p):
        q = p - c
        a = q[:, 1] * tw
        plane = np.abs(q[:, 0] * np.cos(a) + q[:, 2] * np.sin(a)) - .07
        return np.maximum(S.sphere(p, c, .506), plane)
    return [Part(ball, glass, spec=P.spec, rough=P.rough, glass=.85, ior=1.5),
            Part(ribbon, eye, spec=.6, rough=.2)]


GOLD = (222, 180, 70)


@family("jewel", aspect=lambda P: {"ring": .9, "bracelet": 1.8, "necklace": 1.0}.get(P.kind, 1.0), kind="ring", spec=.95, rough=.12)
def f_jewel(P, col, inst=None):
    """rule: kind ring = a gold band standing up (seen face-on) with a cut stone set on top; bracelet = a band lying on
    its side; necklace = a chain loop hanging in a V with a pendant stone. col: the stone (the metal stays gold
    unless the colour is metallic grey)"""
    gem = col or (60, 120, 230)
    metal = GOLD if col is None or max(col) - min(col) > 40 else col
    k = P.kind

    def ring_xy(p, c, R, r):   # a torus standing in the x-y plane (axis toward the viewer)
        q = p - c
        x = np.sqrt(q[:, 0] ** 2 + q[:, 1] ** 2) - R
        return np.sqrt(x * x + q[:, 2] ** 2) - r
    if k == "bracelet":
        return [Part(lambda p: S.torus(p, V(0, .25, 0), .7, .2), metal, spec=P.spec, rough=P.rough, metal=1.0)]
    if k == "necklace":
        def chain(p):
            q = p - V(0, .55, 0)
            # a V-shaped loop: an ellipse squeezed toward the bottom
            x = q[:, 0] / (.42 * (1 - .35 * np.clip(-q[:, 1], 0, 1)))
            d = np.abs(np.sqrt(x * x + (q[:, 1] / .42) ** 2) - 1) * .3
            return np.maximum(d - .018, np.abs(q[:, 2]) - .02)
        return [Part(chain, metal, spec=P.spec, rough=P.rough, metal=1.0),
                Part(lambda p: S.ellipsoid(p, V(0, .08, 0), V(.07, .09, .05)), gem, spec=1.0, rough=.04, glass=.5, ior=1.8)]
    band = lambda p: ring_xy(p, V(0, .42, 0), .34, .065)
    stone = lambda p: np.maximum(S.sphere(p, V(0, .86, 0), .13), np.abs(p[:, 1] - .86) + .5 * (np.abs(p[:, 0]) + np.abs(p[:, 2])) - .12)
    prong = lambda p: S.capsule(p, V(0, .72, 0), V(0, .82, 0), .07)
    return [Part(band, metal, spec=P.spec, rough=P.rough, metal=1.0), Part(prong, metal, spec=P.spec, rough=P.rough, metal=1.0),
            Part(stone, gem, spec=1.0, rough=.03, glass=.5, ior=2.0)]


if _os.environ.get("PYDRAW_LANG", "1") != "0" and "jewels" not in _os.environ.get("PYDRAW_LANG_OFF", "").split(","):
    taxon("ring.n.08", "jewelry.n.01", family="jewel", kind="ring", height=.025, setting="table", row="front", color=None)
    taxon("bracelet.n.02", "bangle.n.02", family="jewel", kind="bracelet", height=.02, setting="table", row="front", color=None)
    taxon("necklace.n.01", "chain.n.05", "pendant.n.02", family="jewel", kind="necklace", height=.25, setting="table", row="front", color=None)
    taxon("ring", synset="ring.n.08")

if _os.environ.get("PYDRAW_LANG", "1") != "0" and "marbles" not in _os.environ.get("PYDRAW_LANG_OFF", "").split(","):
    taxon("marble.n.02", family="marble", height=.016, color=None, setting="room", row="front")
    from . import TAXA as _TAXA
    # the word-level "marble" entry was a rock (a white stone the size of a fist): the noun is the toy now
    _TAXA["marble"] = dict(synset="marble.n.02", family="marble", height=.016, setting="room", row="front", color=None)
