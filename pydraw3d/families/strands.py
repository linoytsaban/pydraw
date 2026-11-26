"""Lines, meshes and hanging fixtures that open vocabulary used to draw as a fridge-sized blob (language shift 2).

coil       : rope / cord / hawser / line lying coiled on the ground (stacked rings + a loose tail)
net        : a fishing net heaped on the ground: a mesh of thin cords over a low mound, cork floats on the edge
yarnball   : a ball of yarn / wool / thread: wound strands, a loose end trailing on the ground
chandelier : a branched light hanging from the ceiling on a chain: arms with lit candles, crystal drops
feeder     : a hanging bird feeder: hook, little roof, seed tube, tray with perches

Each model also serves the pixel renderer (open vocabulary draws family models as toon-lit sprites).
Pure code: SDF geometry, hand-written parameters, WordNet as a dictionary.
"""
import math
import numpy as np
from . import family, taxon
from ..models import Part, V, darker
from .. import sdf as S
from .food import union, bounded, tube

ROPE = (196, 164, 112)
GOLD = (214, 172, 70)


def _lighter(c, k):
    return tuple(min(255, v + (255 - v) * k) for v in c)


@family("coil", aspect=3.0, rings=3, r=.075, spec=.15, rough=.85)
def f_coil(P, col, inst=None):
    """rule: a coil of rope = rings stacked a little smaller each turn (seen from the side: a low drum with grooves),
    one loose end running off over the ground. Height 1 = the stack; width 3."""
    col = col or ROPE
    n = int(P.rings)
    th = .5 / n                      # tube radius in height units (stack is 1 tall)
    R0 = 1.5 - th

    def body(p):
        ds = []
        for i in range(n):
            R = R0 * (1 - .13 * i)
            ds.append(S.torus(p, V(0, th + i * 2 * th * .92, 0), R, th))
        # rule: the loose end leaves the top ring and trails off toward the viewer's right
        ds.append(tube(p, [(R0 * .7, th * (2 * n - 1) * .9, .2), (1.1, th * 1.4, .9), (1.45, th, 1.25)], th * .9))
        return union(ds)

    def grooves(p):   # the twist of the strands: thin darker lines winding around each ring
        q = np.arctan2(p[:, 2], p[:, 0]) * 9 + p[:, 1] * 14
        return body(p) - .004 * (np.sin(q * 3.0) > .55)
    return [Part(grooves, col, spec=P.spec, rough=P.rough, pat=("bands", darker(col, .72), 2.2))]


@family("net", aspect=2.6, floats=1, spec=.1, rough=.9)
def f_net(P, col, inst=None):
    """rule: a fishing net lying heaped = a low lumpy mound you can see THROUGH in places: a mesh of thin cords
    (two crossing families of arcs) over a darker inner heap, a thicker head rope round the rim and cork floats on it."""
    col = col or (80, 120, 110)
    W, D = 1.3, .8

    def mound_y(x, z):
        return np.clip(1 - (x / W) ** 2 - (z / D) ** 2, 0, None) ** .5 * .95

    arcs = []
    for k in np.linspace(-.85, .85, 8):
        xs = np.linspace(-1, 1, 9)
        arcs.append([(k * W * (1 - .25 * t * t), float(mound_y(k * W, t * D * .95)) + .02, t * D * .95) for t in xs])
        arcs.append([(t * W * .95, float(mound_y(t * W * .95, k * D)) + .02, k * D * (1 - .2 * t * t)) for t in xs])
    mesh = bounded(lambda p: union([tube(p, a, .022) for a in arcs]), (0, .45, 0), 1.45)
    inner = lambda p: S.ellipsoid(p, V(0, 0, 0), V(W * .9, .82, D * .85))
    rim = lambda p: S.torus(p * np.array([1, 1, W / D], np.float32), V(0, .06, 0), W * .97, .05)
    parts = [Part(inner, darker(col, .45), spec=.05, rough=1.0),
             Part(mesh, col, spec=P.spec, rough=P.rough),
             Part(rim, darker(col, .8), spec=P.spec, rough=P.rough)]
    if P.floats:
        fl = [(W * .97 * math.cos(a), .08, D * .97 * math.sin(a)) for a in np.linspace(.3, 2 * math.pi + .3, 7)[:-1]]
        parts.append(Part(lambda p: union([S.ellipsoid(p, V(*c), V(.11, .08, .11)) for c in fl]), (235, 140, 40), spec=.3, rough=.5))
    return parts


YARN = [(205, 60, 70), (70, 120, 200), (235, 190, 60), (110, 170, 90), (170, 90, 170), (240, 140, 60), (235, 230, 220)]


@family("yarnball", aspect=1.7, spec=.1, rough=.95)
def f_yarnball(P, col, inst=None):
    """rule: a ball of yarn = a sphere wound with strands crossing at an angle (bands in two tilted frames), with a
    loose end trailing off on the ground. Several balls with no colour named come in different colours."""
    if col is None or (inst is not None and getattr(inst, "color", "x") is None):
        k = int(abs(getattr(inst, "x", 0) or 0) * 7.3 + abs(getattr(inst, "y", 0) or 0) * 3.1) if inst is not None else 0
        col = YARN[k % len(YARN)]
    c = V(0, .5, 0)
    ball = lambda p: S.sphere(p, c, .5)

    def wound(p):
        q = p - c
        a = q[:, 0] * .8 + q[:, 1] * .6
        b = -q[:, 0] * .5 + q[:, 2] * .86
        groove = np.minimum(np.abs(np.sin(a * 38)), np.abs(np.sin(b * 34)) + .25)
        return ball(p) + .012 * (groove < .3)
    tail = lambda p: tube(p, [(.35, .25, .25), (.62, .05, .35), (1.0, .03, .1), (1.3, .03, .3)], .035)
    return [Part(wound, col, spec=P.spec, rough=P.rough), Part(tail, col, spec=P.spec, rough=P.rough)]


@family("chandelier", aspect=1.05, arms=6, candles=1, spec=.85, rough=.15)
def f_chandelier(P, col, inst=None):
    """rule: chandelier = a chain from the top, a central stem with a bowl, a ring of curved arms each holding a
    candle (lit, glowing) and crystal drops hanging under the ring. Height 1 incl. the chain."""
    col = col or GOLD
    n = int(P.arms)
    R = .45
    ang = [2 * math.pi * i / n + .3 for i in range(n)]
    chain = lambda p: union([S.torus(p[:, [0, 2, 1]] if i % 2 else p, V(0, .98 - i * .045, 0) if not i % 2 else V(0, 0, .98 - i * .045), .02, .007)
                             for i in range(6)])
    stem = lambda p: union([S.capsule(p, (0, .72, 0), (0, .3, 0), .03), S.ellipsoid(p, V(0, .32, 0), V(.12, .07, .12)),
                            S.sphere(p, V(0, .2, 0), .05)])
    arms = lambda p: union([tube(p, [(0, .36, 0), (R * .45 * math.cos(a), .3, R * .45 * math.sin(a)),
                                     (R * .9 * math.cos(a), .36, R * .9 * math.sin(a)), (R * math.cos(a), .45, R * math.sin(a))], .018)
                            for a in ang] + [S.torus(p, V(0, .31, 0), R * .55, .015)])
    cups = lambda p: union([S.cylinder(p, V(R * math.cos(a), .465, R * math.sin(a)), .04, .018) for a in ang])
    parts = [Part(lambda p: np.minimum(chain(p), stem(p)), col, spec=P.spec, rough=P.rough, metal=.8),
             Part(arms, col, spec=P.spec, rough=P.rough, metal=.8), Part(cups, col, spec=P.spec, rough=P.rough, metal=.8)]
    if P.candles:
        parts.append(Part(lambda p: union([S.cylinder(p, V(R * math.cos(a), .53, R * math.sin(a)), .022, .06) for a in ang]),
                          (245, 240, 225), spec=.2, rough=.6))
        parts.append(Part(lambda p: union([S.ellipsoid(p, V(R * math.cos(a), .63, R * math.sin(a)), V(.018, .035, .018)) for a in ang]),
                          (255, 200, 90), emit=1.0))
    drops = [(R * .75 * math.cos(a + .26), .22, R * .75 * math.sin(a + .26)) for a in ang] + \
            [(R * .35 * math.cos(a), .16, R * .35 * math.sin(a)) for a in ang[::2]] + [(0, .08, 0)]
    parts.append(Part(lambda p: union([S.ellipsoid(p, V(*d), V(.022, .045, .022)) for d in drops]), (235, 245, 255),
                      spec=1.0, rough=.03, glass=1.0, ior=1.5))
    return parts


@family("feeder", aspect=.7, spec=.3, rough=.6)
def f_feeder(P, col, inst=None):
    """rule: a hanging bird feeder = a hook loop, a little pitched roof, a clear tube full of seed, a round tray at
    the bottom with two perch pegs. Height 1."""
    col = col or (60, 120, 70)
    hook = lambda p: S.torus(p[:, [0, 2, 1]], V(0, 0, .95), .05, .012)
    roof = lambda p: np.maximum(S.rbox(p, V(0, .82, 0), (.33, .1, .33), .01),
                                np.maximum(np.abs(p[:, 0]) * .55 + (p[:, 1] - .9), np.abs(p[:, 2]) * .55 + (p[:, 1] - .9)))
    tube_ = lambda p: S.cylinder(p, V(0, .48, 0), .17, .26, .01)
    seeds = lambda p: S.cylinder(p, V(0, .42, 0), .155, .2) + .006 * np.sin(p[:, 0] * 160) * np.sin(p[:, 1] * 150)
    tray = lambda p: union([S.cylinder(p, V(0, .17, 0), .27, .03, .01), S.capsule(p, (-.4, .22, 0), (.4, .22, 0), .016)])
    return [Part(hook, (90, 90, 95), spec=.7, rough=.2, metal=.8),
            Part(roof, col, spec=P.spec, rough=P.rough),
            Part(seeds, (170, 130, 70), spec=.1, rough=.9),
            Part(tube_, (220, 235, 240), spec=1.0, rough=.03, glass=1.0, ior=1.4),
            Part(tray, col, spec=P.spec, rough=P.rough)]


# ---- taxonomy ---- (kill switch: PYDRAW_LANG_OFF=strands2 or PYDRAW_LANG=0 -> these words fall back to blobs)
import os as _os
_ON = _os.environ.get("PYDRAW_LANG", "1") != "0" and "strands2" not in _os.environ.get("PYDRAW_LANG_OFF", "").split(",")
if not _ON:
    taxon = lambda *a, **k: None   # noqa: E731
taxon("rope.n.01", "cord.n.01", "hawser.n.01", "line.n.18", "towline.n.01", "lanyard.n.02", "cable.n.03",
      family="coil", height=.22, setting="field", row="front", color=ROPE)
taxon("clothesline.n.01", family="coil", height=.2, color=(230, 228, 220))
taxon("net.n.02", "net.n.06", "fishnet.n.01", "seine.n.02",
      family="net", height=.4, setting="beach", row="front", color=(75, 125, 115))
taxon("thread.n.01", "yarn", family="yarnball", height=.07, color=None, setting="room", row="front")
taxon("chandelier.n.01", "candelabrum.n.01", family="chandelier", height=1.0, setting="room", row="sky", flying=True, color=GOLD)
taxon("candelabrum.n.01", flying=False, row="front", setting="table", height=.5)
taxon("bird_feeder.n.01", family="feeder", height=.4, setting="field", row="front")
taxon("net", synset="net.n.02")
