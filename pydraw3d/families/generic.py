"""Generic families + the root of the taxonomy. Other family modules override deeper WordNet synsets.

lathe    : anything rotationally symmetric (vases, bottles, jars, bells, lamps, pots, cups, trophies, towers)
blob     : last-resort object: a rounded box with a contrasting band (better than nothing; a family should own it)
creature : last-resort organism: a round body on short legs with eyes
"""
import numpy as np
from . import family, taxon
from ..models import Part, V, darker
from .. import sdf as S


def _lighter(c, k):
    return tuple(min(255, v + (255 - v) * k) for v in c)


def _prof_w(P):
    return 2 * max(r for r, y in P.profile) + (.28 if P.handle else 0) + (.25 if P.spout else 0)


@family("lathe", aspect=_prof_w, profile=((.3, 0), (.42, .3), (.4, .7), (.25, .9), (.28, 1.0)), handle=0, spout=0,
        hollow=0.0, knob=0, spec=.5, rough=.25, tex=None, band=None, band_y=.5, emit=0.0)
def f_lathe(P, col, inst=None):
    """A solid of revolution. profile: (radius, y) pairs bottom->top, height 1. hollow>0 opens the top to that
    depth (cups, bowls). handle/spout: side handle (+x... drawn at -x so the camera sees it) / spout."""
    col = col or (200, 120, 70)
    prof = [tuple(map(float, q)) for q in P.profile]
    top_r, top_y = prof[-1]

    def body(p, prof=prof):
        d = S.lathe(p, prof)
        if P.hollow > 0:
            inner = [(max(r - .035, .01), y) for r, y in prof if y >= top_y - P.hollow]
            inner = [(max(top_r - .035, .01), top_y - P.hollow)] + inner + [(max(top_r - .035, .01), top_y + .05)]
            d = np.maximum(d, -S.lathe(p, inner))
        return d
    parts = [Part(body, col, spec=P.spec, rough=P.rough, tex=P.tex, emit=P.emit)]
    if P.band:
        by = P.band_y
        rr = max(r for r, y in prof if abs(y - by) < .2) if any(abs(y - by) < .2 for r, y in prof) else .3
        parts.append(Part(lambda p, by=by, rr=rr: np.maximum(S.lathe(p, prof) - .006, np.abs(p[:, 1] - by) - .04),
                          tuple(P.band), spec=P.spec, rough=P.rough))
    if P.handle:
        rmid = max(r for r, y in prof if .3 <= y <= .8) if any(.3 <= y <= .8 for r, y in prof) else .3
        parts.append(Part(lambda p, rmid=rmid: S.torus(p[:, [0, 2, 1]], V(-rmid - .05, 0, .55), .17, .035),
                          col, k=.02, spec=P.spec, rough=P.rough))
    if P.spout:
        rmid = max(r for r, y in prof if .2 <= y <= .6) if any(.2 <= y <= .6 for r, y in prof) else .3
        parts.append(Part(lambda p, rmid=rmid: S.capsule(p, (rmid - .05, .35, 0), (rmid + .22, .62, 0), .045),
                          col, k=.03, spec=P.spec, rough=P.rough))
    if P.knob:
        parts.append(Part(lambda p: S.sphere(p, V(0, top_y + .04, 0), .05), darker(col, .7), spec=P.spec, rough=P.rough))
    return parts


@family("blob", aspect=lambda P: P.w / P.h, w=.8, h=1.0, d=.6, r=.12, band=1, spec=.3, rough=.45, tex=None)
def f_blob(P, col, inst=None):
    col = col or (150, 140, 130)
    w, h, d = P.w / P.h, 1.0, P.d / P.h
    parts = [Part(lambda p: S.rbox(p, V(0, .5, 0), (w / 2, .5, d / 2), min(P.r, w / 2 - .01, d / 2 - .01)), col,
                  spec=P.spec, rough=P.rough, tex=P.tex)]
    if P.band:
        parts.append(Part(lambda p: S.rbox(p, V(0, .62, 0), (w / 2 + .01, .05, d / 2 + .01), .02), darker(col, .6),
                          spec=P.spec, rough=P.rough))
    return parts


@family("creature", aspect=1.2, body=(.42, .26, .24), legs=.22, head=.2, color2=None)
def f_creature(P, col, inst=None):
    col = col or (150, 110, 80)
    bx, by, bz = P.body
    lg = P.legs
    parts = [Part(lambda p: S.ellipsoid(p, V(0, lg + by, 0), V(bx, by, bz)), col, spec=.15, rough=.8, tex="fur")]
    for sx in (-1, 1):
        for sz in (-1, 1):
            parts.append(Part(lambda p, sx=sx, sz=sz: S.capsule(p, (sx * bx * .6, lg + by * .5, sz * bz * .5),
                                                                (sx * bx * .6, .04, sz * bz * .5), .055), col, k=.04, rough=.8, tex="fur"))
    hx, hy = bx + P.head * .5, lg + by * 1.6
    parts.append(Part(lambda p: S.sphere(p, V(hx, hy, 0), P.head), col, k=.06, rough=.8, tex="fur"))
    for sz in (-1, 1):
        parts.append(Part(lambda p, sz=sz: S.sphere(p, V(hx + P.head * .6, hy + P.head * .25, sz * P.head * .45), P.head * .16),
                          (15, 15, 20), spec=1, rough=.05))
    return parts


# ---- taxonomy roots (deeper synsets are owned by the family modules) ----
taxon("artifact.n.01", family="blob", height=.6, root=True)
taxon("organism.n.01", family="creature", height=.6, animal=True, setting="field", root=True)
taxon("food.n.02", "food.n.01", family="blob", root=True, height=.12, setting="table", w=.9, h=.5, d=.9, r=.2, band=0, tex="pores")
taxon("container.n.01", family="lathe", height=.35, setting="table")
taxon("vessel.n.03", "jar.n.01", "vase.n.01", "urn.n.01", "pot.n.01", "bottle.n.01", family="lathe", setting="table")
taxon("bottle.n.01", height=.3, profile=((.2, 0), (.22, .05), (.22, .55), (.09, .75), (.08, .95), (.095, 1.0)), spec=.8, rough=.08)
taxon("jar.n.01", height=.22, profile=((.33, 0), (.4, .1), (.4, .8), (.3, .88), (.3, 1.0)), spec=.7, rough=.1)
taxon("urn.n.01", "amphora.n.01", height=.6, profile=((.12, 0), (.18, .04), (.38, .35), (.36, .6), (.14, .82), (.12, .95), (.2, 1.0)),
      spec=.35, rough=.4, tex="pores", color=(185, 95, 55), band=(30, 25, 20), band_y=.5)
taxon("amphora.n.01", handle=1)
taxon("teapot.n.01", height=.2, profile=((.3, 0), (.42, .1), (.48, .4), (.38, .72), (.18, .8), (.2, .86)), handle=1, spout=1,
      knob=1, spec=.7, rough=.12, color=(235, 232, 225))
taxon("pot.n.01", height=.2, profile=((.38, 0), (.42, .05), (.42, .9), (.46, 1.0)), handle=0, hollow=.5, spec=.6, rough=.2, color=(70, 70, 75))
taxon("bell.n.01", family="lathe", height=.3, profile=((.48, 0), (.42, .08), (.3, .4), (.25, .75), (.18, .92), (.06, 1.0)),
      spec=.9, rough=.12, color=(210, 165, 60))
taxon("trophy.n.01", "cup.n.03", family="lathe", height=.35, profile=((.25, 0), (.25, .08), (.06, .15), (.05, .45), (.15, .5), (.38, .75), (.42, 1.0)),
      hollow=.3, spec=.95, rough=.1, color=(225, 180, 60))
taxon("lamp.n.02", family="lathe", height=.5, setting="room", profile=((.25, 0), (.26, .04), (.05, .08), (.05, .55), (.38, .58), (.25, 1.0)),
      color=(240, 225, 190), emit=0.0)
taxon("candle.n.01", family="lathe", height=.2, profile=((.18, 0), (.18, .95), (.15, 1.0), (.02, 1.0), (.015, 1.12)), color=(245, 240, 225), rough=.6)
