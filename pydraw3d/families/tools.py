"""`tool` family: anything that is a handle plus a working end (hammer, axe, sword, shovel, broom, wrench, key, pen,
torch, oar, whisk ...). One generator, a head-kind enum and a few proportions.

rule: an elongated tool only reads from its silhouette, so the tool is built flat-on to the camera in its own frame
(x along the tool from butt 0 to tip 1, y across in the picture plane, z depth) and then stood up: either leaning
almost upright (brooms, shovels, spears, staffs) or lying diagonally across the box (hammers, knives, keys, pens),
tilted back a little so its shadow shows it is a real object. The box (height 1, width = aspect) is fitted to the
rotated tool, so any length / width ratio fills the frame.
"""
import math
import numpy as np
from . import family, taxon, TAXA
from ..models import Part, V, darker
from .. import sdf as S

STEEL = (168, 174, 184)
DARK_STEEL = (82, 86, 94)
WOOD = (168, 112, 64)
DARK_WOOD = (105, 68, 40)
BRASS = (205, 165, 72)
BLACK = (32, 32, 36)
STRAW = (216, 182, 104)
LEATHER = (110, 66, 38)


def lighter(c, k):
    return tuple(min(255, v + (255 - v) * k) for v in c)


# ---------------- tool-frame helpers (all in normalised tool coordinates: length 1) ----------------
def rodx(q, prof):
    """solid of revolution around the tool axis (x). prof: [(r, x), ...] from butt to tip."""
    return S.lathe(q[:, [1, 0, 2]], prof)


def cylx(q, cx, r, h, cy=0.0, cz=0.0, rr=0.0):
    """cylinder along x centred at (cx, cy, cz), radius r, half-length h"""
    return S.cylinder(q[:, [1, 0, 2]], V(cy, cx, cz), r, h, rr)


def cyly(q, cx, r, h, cy=0.0, cz=0.0, rr=0.0):
    """cylinder along y (across the tool)"""
    return S.cylinder(q, V(cx, cy, cz), r, h, rr)


def cylz(q, cx, cy, r, h, rr=0.0):
    """cylinder along z (pointing at the camera): rings, discs, rivets"""
    return S.cylinder(q[:, [0, 2, 1]], V(cx, 0, cy), r, h, rr)


def flat(q, verts, hd):
    """polygon in the (x, y) tool plane, extruded +-hd toward the camera"""
    return S.extrude2d(q, verts, hd)


def flat_yx(q, verts, hd):
    """polygon given as (y, x) pairs (handy for heads that spread across the tool)"""
    return S.extrude2d(q[:, [1, 0, 2]], verts, hd)


def ring_z(q, cx, cy, R, r):
    """a torus lying in the picture plane (axis along z): key bows, scissor rings, D-grips"""
    return S.torus(q[:, [0, 2, 1]], V(cx, 0, cy), R, r)


def blade2d(x0, x1, w, tip=.25, curve=0.0, back=.0, n=10):
    """outline of a pointed blade from x0 (heel) to x1 (tip): spine at +w*back... edge at -w; curve bends it toward
    +y (scimitar / sabre). Returns polygon verts in (x, y)."""
    top, bot = [], []
    for i in range(n + 1):
        t = i / n
        x = x0 + (x1 - x0) * t
        bend = curve * (x1 - x0) * t * t
        # rule: a blade keeps its width, then sweeps to a point over the last `tip` of its length
        k = 1.0 if t < 1 - tip else max(0.0, (1 - t) / tip) ** .8
        hi = w * (1 if back == 0 else back) * (1.0 if t < 1 - tip else (k if back == 0 else 1 - (1 - k) * .3))
        lo = -w * k
        top.append((x, bend + hi * (1 if t < 1 else 0)))
        bot.append((x, bend + lo))
    return bot + list(reversed(top))


# ---------------- head kinds ----------------
# each returns (parts, (ylo, yhi)): parts are (fn(q), colour, kwargs) in tool coordinates; (ylo, yhi) the extent
# across the tool, used to fit the box. c = dict of colours: head, handle, accent.
METAL = dict(spec=.9, rough=.22)
WOODM = dict(spec=.35, rough=.5, tex="wood")
PLAST = dict(spec=.6, rough=.3)


def _handle(P, c, x1, r0=None, r1=None, x0=0.0, knob=0.0):
    r0 = P.hr * (1.1 if r0 is None else r0)
    r1 = P.hr * (1.0 if r1 is None else r1)
    prof = [(0, x0), (r0 * .8, x0), (r0, x0 + .02), (r1, x1 - .01), (r1 * .9, x1), (0, x1)]
    fn = lambda q: rodx(q, prof)
    parts = [(fn, c["handle"], c["hmat"])]
    if knob:
        parts.append((lambda q: S.sphere(q, V(x0, 0, 0), knob), c["handle"], c["hmat"]))
    return parts


def h_hammer(P, c):
    hw = P.hw or .19
    face = lambda q: np.minimum(cyly(q, .9, .055, .09, cy=-hw * .55, rr=.012), cyly(q, .9, .068, .02, cy=-hw + .02, rr=.01))
    claw = [(-.02, .86), (hw * .45, .87), (hw, .80), (hw * 1.02, .83), (hw * .5, .96), (-.02, .95)]
    head = lambda q: np.minimum(S.smin(face(q), flat_yx(q, claw, .035) - .006, .02), S.rbox(q, V(.905, 0, 0), (.055, .05, .045), .012))
    return _handle(P, c, .93) + [(head, c["head"], METAL)], (-hw, hw)


def h_mallet(P, c):
    hw = P.hw or .17
    head = lambda q: cyly(q, .88, .1, hw, rr=.03)
    return _handle(P, c, .86) + [(head, c["head"], c["hmat2"])], (-hw, hw)


def h_axe(P, c):
    hw = P.hw or .24
    # rule: an axe head is a heavy poll behind the handle and a thin blade fanning out to a curved edge
    edge = [(hw, .74 + .26 * (1 - (2 * t - 1) ** 2) * 0 + .2 * t + .08) for t in np.linspace(0, 1, 7)]
    edge = [(hw - .03 * (1 - (2 * t - 1) ** 2) * -1, .73 + .27 * t) for t in np.linspace(0, 1, 7)]
    verts = [(-hw * .3, .86), (-hw * .3, .99), (hw * .25, .98)] + list(reversed(edge)) + [(hw * .25, .87)]
    def head(q):
        d = flat_yx(q, verts, .045)
        # thins toward the edge: wedge cut
        th = .045 - .036 * np.clip((q[:, 1] + hw * .1) / (hw * 1.1), 0, 1)
        return np.maximum(d, np.abs(q[:, 2]) - th) * .8
    bevel = lambda q: np.maximum(head(q) - .002, hw * .72 - q[:, 1])
    return _handle(P, c, .97, r0=1.25) + [(head, c["head"], METAL), (bevel, lighter(c["head"], .35), dict(spec=1, rough=.1))], (-hw * .3, hw + .02)


def h_pick(P, c):
    hw = P.hw or .34
    def head(q):
        y = q[:, 1]
        # rule: a pickaxe head is a curved bar, pointed at both ends, bending down toward the handle
        xc = .93 - .9 * (y / hw) ** 2 * .12
        r = .035 * np.clip(1 - np.abs(y) / hw, .05, 1) + .006
        d = np.sqrt((q[:, 0] - xc) ** 2 + q[:, 2] ** 2) - r
        return np.maximum(d * .7, np.abs(y) - hw)
    return _handle(P, c, .96) + [(head, c["head"], METAL), (lambda q: S.rbox(q, V(.93, 0, 0), (.05, .045, .045), .01), c["head"], METAL)], (-hw, hw)


def h_blade(P, c):
    """knives, swords, daggers, sabres, machetes: grip, optional guard and pommel, flat blade with a point"""
    g, bw = P.grip, P.bw
    pom = P.pommel
    guard = P.guard
    verts = blade2d(g + .01, 1.0, bw, tip=P.tip, curve=P.curve, back=P.back)
    def blade(q):
        d2 = S.polygon2d(q[:, 0], q[:, 1], verts)
        th = .016 * min(1.0, bw / .05) * (1 - .6 * np.clip((q[:, 0] - g) / (1 - g), 0, 1))
        return np.maximum(d2, np.abs(q[:, 2]) - th - .002) * .9
    fuller = lambda q: np.maximum(blade(q) - .001, np.maximum(np.abs(q[:, 1] - P.curve * (1 - g) * ((q[:, 0] - g) / (1 - g)) ** 2 - bw * .1) - bw * .12, np.abs(q[:, 0] - (g + .35 * (1 - g))) - .3 * (1 - g)))
    parts = _handle(P, c, g + .015, r0=1.0, r1=1.0, knob=pom)
    parts.append((blade, c["head"], dict(spec=1.0, rough=.12)))
    if P.curve == 0 and bw > .03:
        parts.append((fuller, darker(c["head"], .8), dict(spec=1.0, rough=.12)))
    yl = -bw * 1.05 - .02
    yh = bw * 1.05 + P.curve * (1 - g)
    if guard:
        parts.append((lambda q: S.rbox(q, V(g + .01, 0, 0), (.012, guard, .022), .01), c["accent"], dict(spec=.9, rough=.2)))
        yl, yh = min(yl, -guard), max(yh, guard)
    return parts, (yl, yh)


def h_spear(P, c):
    hw = P.hw or .045
    L = P.tip
    verts = [(1 - L, 0)] + [(1 - L + L * t, hw * math.sin(math.pi * min(1, t * 1.6)) ** .7 * (1 - t) ** .3 * 1.3) for t in np.linspace(.05, .95, 8)] + [(1.0, 0)]
    verts = verts + [(x, -y) for x, y in reversed(verts[1:-1])]
    point = lambda q: np.maximum(flat(q, verts, .03), np.abs(q[:, 2]) - .02 * (1 - np.abs(q[:, 1]) / hw)) * .8
    sock = lambda q: rodx(q, [(0, 1 - L - .06), (P.hr * 1.15, 1 - L - .06), (P.hr * .9, 1 - L + .01), (0, 1 - L + .01)])
    return _handle(P, c, 1 - L - .04) + [(point, c["head"], METAL), (sock, c["head"], METAL)], (-hw * 1.3, hw * 1.3)


def h_shovel(P, c):
    hw = P.hw or .11
    L = P.tip
    x0 = 1 - L
    pointed = P.point
    pts = []
    for t in np.linspace(0, 1, 9):   # rounded / pointed bottom edge
        y = hw * (2 * t - 1)
        pts.append((y, 1.0 - (pointed * .35 * L) * abs(2 * t - 1) ** 1.6 - .02 * (2 * t - 1) ** 8))
    verts = [(-hw * .85, x0), (hw * .85, x0)] + list(reversed(pts))
    verts = [(-hw * .85, x0), (-hw, x0 + .03)] + [(y, x) for y, x in pts] + [(hw, x0 + .03), (hw * .85, x0)]
    def blade(q):
        zc = .35 * hw * (q[:, 1] / hw) ** 2           # dished across
        d = flat_yx(np.stack([q[:, 0], q[:, 1], q[:, 2] - zc + .02], -1), verts, .01)
        return d * .8
    sock = lambda q: rodx(q, [(0, x0 - .1), (P.hr * 1.2, x0 - .1), (P.hr * 2.2, x0 + .03), (0, x0 + .06)])
    grip = []
    if P.dgrip:
        grip = [(lambda q: np.minimum(ring_z(q, -.035, 0, .045, .014) + 0 * q[:, 0], cyly(q, -.075, .016, .05)), c["handle"], c["hmat"])]
    return _handle(P, c, x0 - .05) + grip + [(blade, c["head"], METAL), (sock, c["head"], METAL)], (-hw, hw)


def h_rake(P, c):
    hw = P.hw or .17
    n = int(P.teeth)
    def head(q):
        d = cyly(q, .955, .016, hw, rr=.008)
        ys = np.linspace(-hw * .92, hw * .92, n)
        k = np.round((np.clip(q[:, 1], ys[0], ys[-1]) - ys[0]) / max(ys[1] - ys[0], 1e-6))
        yy = ys[0] + k * (ys[1] - ys[0])
        tooth = S.capsule(np.stack([q[:, 0], q[:, 1] - yy, q[:, 2]], -1), (.955, 0, 0), (1.0, 0, .0), .008)
        return np.minimum(d, tooth)
    brace = lambda q: np.minimum(S.capsule(q, (.85, 0, 0), (.955, -hw * .6, 0), .008), S.capsule(q, (.85, 0, 0), (.955, hw * .6, 0), .008))
    return _handle(P, c, .955) + [(head, c["head"], METAL), (brace, c["head"], METAL)], (-hw, hw)


def h_fork(P, c):
    hw = P.hw or .06
    n = int(P.teeth)
    L = P.tip
    x0 = 1 - L
    def head(q):
        ys = np.linspace(-hw, hw, n)
        d = 1e9
        for y in ys:
            d = np.minimum(d, S.capsule(q, (x0 + .015, y * .8, 0), (1.0, y, -.012), .0065))
        # the U bridge joining the tines
        u = np.maximum(np.abs(np.sqrt((q[:, 1] / hw) ** 2 * hw * hw + ((q[:, 0] - x0 - .03) * 1.2) ** 2 * (q[:, 0] < x0 + .03)) - hw * .82) - .008, np.abs(q[:, 2]) - .008)
        u = np.maximum(u, q[:, 0] - x0 - .035)
        return np.minimum(d, np.maximum(u, x0 - .04 - q[:, 0]) * .8)
    sock = lambda q: rodx(q, [(0, x0 - .07), (P.hr * 1.2, x0 - .07), (P.hr, x0 - .01), (0, x0 - .01)])
    return _handle(P, c, x0 - .02) + [(head, c["head"], METAL), (sock, c["head"], METAL)], (-hw * 1.1, hw * 1.1)


def h_hoe(P, c):
    hw = P.hw or .16
    plate = [(.03, .87), (hw, .85), (hw * 1.05, .99), (.03, .99)]
    neck = lambda q: S.capsule(q, (.92, 0, 0), (.95, .04, 0), .014)
    blade = lambda q: flat_yx(q, plate, .008)
    return _handle(P, c, .95) + [(neck, c["head"], METAL), (blade, c["head"], METAL)], (-.03, hw * 1.05)


def h_broom(P, c):
    hw = P.hw or .13
    L = P.tip
    x0 = 1 - L
    # rule: bristles = a flared bundle with fine straw grooves along it
    verts = [(-hw * .35, x0), (hw * .35, x0), (hw, 1.0), (-hw, 1.0)]
    def bristle(q):
        d = flat_yx(q, verts, .045 * (1 + 0))
        d = np.maximum(d, S.length(np.stack([q[:, 2] / .05, (q[:, 0] - 1.0) / L * 0], -1)) * .05 - .05)
        groove = .004 * np.sin(q[:, 1] * 260) * np.clip((q[:, 0] - x0) / L, 0, 1)
        return (d + groove + .004 * (S.noise3(q * 40) - .5)) * .75
    band = lambda q: np.maximum(flat_yx(q, verts, .05) - .006, np.abs(q[:, 0] - x0 - L * .22) - .015)
    return _handle(P, c, x0 + .02) + [(bristle, c["head"], dict(spec=.1, rough=.9)), (band, c["accent"], dict(spec=.3, rough=.6))], (-hw, hw)


def h_mop(P, c):
    hw = P.hw or .1
    L = P.tip
    x0 = 1 - L
    def strands(q):
        y = q[:, 1]
        d = S.ellipsoid(q, V(x0 + L * .55, 0, 0), V(L * .5, hw, hw * .6))
        d = d + .012 * np.sin(y * 120 + q[:, 2] * 90) + .01 * (S.noise3(q * 30) - .5)
        return d * .7
    return _handle(P, c, x0 + .08) + [(strands, c["head"], dict(spec=.05, rough=.95, tex="fur"))], (-hw, hw)


def h_brush(P, c):
    """paint / hair / tooth brush: handle, ferrule, tuft"""
    L = P.tip
    x0 = 1 - L
    hw = P.hw or .05
    tuft = lambda q: rodx(q, [(0, x0), (hw * .8, x0), (hw, x0 + L * .4), (hw * .75, x0 + L * .8), (0, 1.0)]) + .002 * np.sin(q[:, 1] * 300)
    fer = lambda q: rodx(q, [(0, x0 - .12), (P.hr * 1.1, x0 - .12), (hw * .85, x0 + .005), (0, x0 + .005)])
    return _handle(P, c, x0 - .1, r0=.9, r1=1.15) + [(fer, STEEL, METAL), (tuft, c["accent"], dict(spec=.2, rough=.8))], (-hw, hw)


def h_wrench(P, c):
    hw = P.hw or .1
    def body(q):
        bar = flat(q, [(.08, -.035), (.86, -.045), (.86, .045), (.08, .035)], .018)
        jaw = cylz(q, .93, 0, hw, .02, .005)
        slot = S.rbox(q, V(1.0, .0, 0), (.085, .038, .05))
        ring = cylz(q, .02, 0, hw * .75, .02, .005)
        hole = cylz(q, .02, 0, hw * .42, .05)
        d = np.minimum(np.minimum(bar, np.maximum(jaw, -slot)), np.maximum(ring, -hole))
        return d
    return [(body, c["head"], dict(spec=1.0, rough=.15))], (-hw, hw)


def h_screwdriver(P, c):
    g = P.grip
    grip = lambda q: rodx(q, [(0, 0), (.05, 0), (.065, .03), (.06, g - .04), (.04, g), (0, g)]) + .004 * np.abs(np.sin(np.arctan2(q[:, 2], q[:, 1]) * 4))
    shaft = lambda q: np.minimum(cylx(q, (g + .93) / 2, .014, (.93 - g) / 2 + .01),
                                 np.maximum(rodx(q, [(0, .92), (.016, .92), (.004, 1.0), (0, 1.0)]), np.abs(q[:, 2]) - .006))
    return [(grip, c["handle"], c["hmat"]), (shaft, STEEL, METAL)], (-.07, .07)


def h_chisel(P, c):
    g = P.grip
    blade = lambda q: flat(q, [(g, -.03), (.97, -.035), (1.0, -.035), (1.0, .035), (.97, .035), (g, .03)], .012) * .9
    fer = lambda q: cylx(q, g, P.hr * 1.05, .02, rr=.005)
    return _handle(P, c, g, r0=1.0, r1=1.15) + [(fer, BRASS, METAL), (blade, c["head"], METAL)], (-.06, .06)


def h_pliers(P, c):
    piv = .6
    def arm(s):
        return lambda q: np.maximum(S.capsule(q, (piv, 0, 0), (.0, s * .11, 0), .03) * 1, 0 * q[:, 0] - 1)
    def jaws(q):
        d = flat(q, [(piv - .06, -.05), (.82, -.035), (1.0, -.006), (1.0, .006), (.82, .035), (piv - .06, .05)], .022)
        return d
    grips = lambda q: np.minimum(S.capsule(q, (piv - .12, -.025, 0), (.0, -.11, 0), .034), S.capsule(q, (piv - .12, .025, 0), (.0, .11, 0), .034))
    metal = lambda q: np.minimum(jaws(q), np.minimum(arm(1)(q), arm(-1)(q)) + .008)
    rivet = lambda q: cylz(q, piv, 0, .028, .03, .006)
    return [(metal, STEEL, METAL), (grips, c["handle"], PLAST), (rivet, DARK_STEEL, METAL)], (-.15, .15)


def h_shears(P, c):
    """scissors / shears: two crossed blades + finger rings"""
    piv = .55
    b1 = lambda q: flat(q, [(piv - .05, -.04), (1.0, .02), (1.0, .03), (piv - .05, .01)], .01)
    b2 = lambda q: flat(q, [(piv - .05, .04), (1.0, -.02), (1.0, -.03), (piv - .05, -.01)], .01) + .0
    rings = lambda q: np.minimum(S.capsule(q, (piv - .05, .02, -.012), (.18, .1, -.012), .018),
                                 S.capsule(q, (piv - .05, -.02, -.012), (.18, -.1, -.012), .018))
    loops = lambda q: np.minimum(ring_z(q, .1, .12, .085, .022), ring_z(q, .1, -.12, .085, .022))
    return [(lambda q: np.minimum(b1(q), b2(q)), STEEL, dict(spec=1.0, rough=.12)), (lambda q: np.minimum(rings(q), loops(q)), c["handle"], PLAST),
            (lambda q: cylz(q, piv, 0, .02, .02), DARK_STEEL, METAL)], (-.21, .21)


def h_key(P, c):
    hw = P.hw or .15
    def body(q):
        bow = np.maximum(cylz(q, hw, 0, hw, .02, .006), -cylz(q, hw * .9, 0, hw * .45, .05))
        shaft = flat(q, [(hw * 1.8, -.025), (1.0, -.025), (1.0, .025), (hw * 1.8, .025)], .016)
        bits = flat(q, [(.78, -.02), (.78, -.09), (.84, -.09), (.84, -.06), (.89, -.06), (.89, -.1), (.95, -.1), (.95, -.02)], .016)
        collar = cylx(q, hw * 2.0, .035, .02, rr=.008)
        return np.minimum.reduce([bow, shaft, bits, collar])
    return [(body, c["head"], dict(spec=1.0, rough=.15))], (-hw, hw)


def h_pencil(P, c):
    r = P.hr
    L0 = .78
    def body(q):
        a = np.arctan2(q[:, 2], q[:, 1])
        hexr = r * (math.cos(math.pi / 6) / np.cos(((a + math.pi / 6) % (math.pi / 3)) - math.pi / 6))
        rad = np.sqrt(q[:, 1] ** 2 + q[:, 2] ** 2)
        return np.maximum((rad - hexr) * .85, np.abs(q[:, 0] - (L0 + .1) / 2) - (L0 - .1) / 2)
    wood = lambda q: rodx(q, [(0, L0 - .01), (r * .9, L0 - .01), (r * .28, .96), (0, .96)])
    lead = lambda q: rodx(q, [(0, .955), (r * .3, .955), (0, 1.0)])
    fer = lambda q: cylx(q, .07, r * 1.02, .035, rr=.006)
    eraser = lambda q: cylx(q, .02, r * .95, .022, rr=.012)
    return [(body, c["head"], dict(spec=.6, rough=.3)), (wood, (225, 190, 140), WOODM), (lead, (50, 50, 55), METAL),
            (fer, (190, 190, 180), METAL), (eraser, (230, 130, 140), dict(spec=.1, rough=.8))], (-r, r)


def h_pen(P, c):
    r = P.hr
    body = lambda q: rodx(q, [(0, 0), (r * .9, 0), (r, .03), (r, .82), (r * .75, .9), (0, .9)])
    tip = lambda q: rodx(q, [(0, .89), (r * .6, .89), (r * .15, .99), (0, 1.0)])
    cap = lambda q: rodx(q, [(0, -.0), (r * 1.15, 0), (r * 1.15, .35), (0, .35)])
    clip = lambda q: S.rbox(q, V(.2, 0, -r * 1.25), (.13, .012, .008), .005)
    return [(body, c["head"], dict(spec=.8, rough=.15)), (tip, STEEL, METAL), (cap, darker(c["head"], .7), dict(spec=.8, rough=.15)),
            (clip, STEEL, METAL)], (-r * 1.3, r * 1.3)


def h_quill(P, c):
    hw = P.hw or .09
    # rule: a quill is a feather: a long asymmetric vane along the shaft, a bare tip, a dark nib
    vane = [(.25, 0)] + [(.25 + .73 * t, hw * math.sin(math.pi * t ** .7) * (1.15 - .3 * t)) for t in np.linspace(.05, 1, 9)] + \
           [(.25 + .73 * t, -hw * .7 * math.sin(math.pi * t ** .8)) for t in np.linspace(1, .05, 9)]
    def feather(q):
        d = flat(q, vane, .006)
        barbs = .003 * np.sin((q[:, 0] * 3 + np.abs(q[:, 1]) * 4) * 60)
        return d * .8 + barbs
    shaft = lambda q: S.capsule(q, (.02, 0, -.004), (.99, 0, -.004), .008)
    nib = lambda q: rodx(q, [(0, -.03), (.008, .0), (.012, .08), (0, .09)])
    return [(feather, c["head"], dict(spec=.15, rough=.8)), (shaft, (235, 230, 215), dict(spec=.5, rough=.3)), (nib, BLACK, METAL)], (-hw * .8, hw * 1.1)


def h_rod(P, c):
    """plain sticks: wand, staff, baton, drumstick, cane, pole. knob = end ball, crook = hooked top"""
    r = P.hr
    prof = [(0, 0), (r * .9, 0), (r, .02), (r * P.taper, .99), (0, 1.0)]
    parts = [(lambda q: rodx(q, prof), c["handle"], c["hmat"])]
    yl, yh = -r * 1.2, r * 1.2
    if P.knob:
        parts.append((lambda q: S.sphere(q, V(1.0 - P.knob * .6, 0, 0), P.knob), c["head"], c["hmat2"]))
        yl, yh = -P.knob, P.knob
    if P.crook:
        R = P.crook
        def hook(q):
            # half torus over the top, then a short drop
            x, y = q[:, 0] - (1.0 - R), q[:, 1] - R
            ring = np.sqrt((np.sqrt(x * x + y * y) - R) ** 2 + q[:, 2] ** 2) - r
            return np.maximum(ring, -x)
        parts.append((hook, c["handle"], c["hmat"]))
        parts.append((lambda q: S.capsule(q, (1.0 - R, 2 * R, 0), (1.0 - R * 1.6, 2 * R, 0), r), c["handle"], c["hmat"]))
        yl, yh = -r, 2 * R + r
    if P.tipcol:
        parts.append((lambda q: np.maximum(rodx(q, prof) - .002, .86 - q[:, 0]), tuple(P.tipcol), dict(spec=.6, rough=.3)))
    return parts, (yl, yh)


def h_crutch(P, c):
    hw = P.hw or .07
    rails = lambda q: np.minimum(S.capsule(q, (.35, 0, 0), (.95, -hw, 0), P.hr * .8), S.capsule(q, (.35, 0, 0), (.95, hw, 0), P.hr * .8))
    pad = lambda q: S.rbox(q, V(.965, 0, 0), (.03, hw * 1.5, .035), .025)
    grip = lambda q: cyly(q, .68, P.hr * 1.1, hw * .6)
    foot = lambda q: cylx(q, .02, P.hr * 1.3, .03, rr=.01)
    return _handle(P, c, .37) + [(rails, c["handle"], c["hmat"]), (pad, BLACK, PLAST), (grip, BLACK, PLAST), (foot, BLACK, PLAST)], (-hw * 1.5, hw * 1.5)


def h_umbrella(P, c):
    hw = P.hw or .5
    L = P.tip
    x0 = 1 - L
    def canopy(q):
        rad = np.sqrt(q[:, 1] ** 2 + q[:, 2] ** 2)
        a = np.arctan2(q[:, 2], q[:, 1])
        sc = 1 - .06 * np.abs(np.cos(a * 4))         # rule: 8 ribs pull the cloth into scallops
        prof = [(0, .935), (hw * .5, .88), (hw * .97, x0), (hw, x0 + .05), (hw * .85, .9), (hw * .5, .97), (0, 1.0)]
        q2 = np.stack([q[:, 0], q[:, 1] / sc, q[:, 2] / sc], -1)
        return rodx(q2, prof) * .8
    tip = lambda q: rodx(q, [(0, .98), (.012, .98), (0, 1.05)])
    hook = lambda q: np.maximum(S.torus(q[:, [0, 2, 1]], V(.0, 0, -.05), .05, .018), q[:, 0] - .0)
    return _handle(P, c, .99, r0=.6, r1=.6) + [(canopy, c["head"], dict(spec=.3, rough=.5)), (tip, DARK_STEEL, METAL),
                                               (hook, c["accent"], dict(spec=.5, rough=.3))], (-hw, hw)


def h_torch(P, c):
    L = P.tip
    x0 = 1 - L
    wrap = lambda q: rodx(q, [(0, x0 - .1), (P.hr * 1.1, x0 - .1), (P.hr * 2.0, x0 + .02), (P.hr * 2.1, x0 + .1), (0, x0 + .1)]) + .006 * np.sin(q[:, 0] * 200)
    def flame(q):
        x = (q[:, 0] - x0 - .1) / (L - .1)
        wob = .02 * np.sin(q[:, 0] * 40 + q[:, 1] * 30)
        r = P.hr * 2.3 * np.sin(np.pi * np.clip(x, 0, 1) ** .55) * (1 - .45 * np.clip(x, 0, 1))
        return np.maximum(np.sqrt((q[:, 1] - wob) ** 2 + q[:, 2] ** 2) - r, np.maximum(-x, x - 1) * L) * .7
    inner = lambda q: flame(np.stack([q[:, 0] * 1.5 - (x0 + .1) * .5, q[:, 1] * 1.6, q[:, 2] * 1.6], -1)) / 1.6 - .003
    return _handle(P, c, x0 - .05, r0=.8, r1=1.15) + [(wrap, (70, 52, 38), dict(spec=.05, rough=.95)),
                                                     (flame, (250, 120, 30), dict(emit=.95)), (inner, (255, 220, 90), dict(emit=1.0))], (-P.hr * 2.4, P.hr * 2.4)


def h_fishing(P, c):
    rod = lambda q: rodx(q, [(0, 0), (.018, 0), (.018, .2), (.012, .25), (.004, 1.0), (0, 1.0)])
    cork = lambda q: cylx(q, .11, .022, .1, rr=.01)
    reel = lambda q: S.cylinder(q[:, [1, 2, 0]], V(-.06, 0, .24), .045, .018, .008)
    reel_arm = lambda q: S.capsule(q, (.24, 0, 0), (.24, -.05, 0), .008)
    def line(q):
        # rule: the line hangs from the tip in a slack curve toward the bobber
        return S.capsule(q, (1.0, 0, 0), (.95, -.35, 0), .0025)
    bob = lambda q: S.sphere(q, V(.95, -.36, 0), .02)
    return [(rod, c["handle"], dict(spec=.8, rough=.15)), (cork, (205, 165, 115), dict(spec=.1, rough=.8, tex="pores")),
            (lambda q: np.minimum(reel(q), reel_arm(q)), DARK_STEEL, METAL), (line, (235, 235, 235), dict(spec=.3, rough=.5)),
            (bob, (220, 40, 40), dict(spec=.8, rough=.2))], (-.4, .05)


def h_paddle(P, c):
    hw = P.hw or .09
    L = P.tip
    x0 = 1 - L
    blade = lambda q: np.maximum(S.ellipsoid(q, V(x0 + L * .55, 0, 0), V(L * .55, hw, .1)), np.abs(q[:, 2]) - .012) * .8
    neck = lambda q: rodx(q, [(0, x0 - .05), (P.hr, x0 - .05), (P.hr * 1.5, x0 + .1), (0, x0 + .15)])
    tgrip = [(lambda q: cyly(q, .015, P.hr * 1.1, .05, rr=.015), c["handle"], c["hmat"])] if P.dgrip else []
    return _handle(P, c, x0 + .05) + tgrip + [(blade, c["head"], c["hmat2"]), (neck, c["handle"], c["hmat"])], (-hw, hw)


def h_ladle(P, c):
    hw = P.hw or .13
    cup = lambda q: np.maximum(np.maximum(S.sphere(q, V(1 - hw, hw * .35, 0), hw), -S.sphere(q, V(1 - hw, hw * .35, 0), hw - .012)), q[:, 1] - hw * .35)
    neck = lambda q: S.capsule(q, (.8, 0, 0), (1 - hw, hw * .35, 0), .012)
    hook = lambda q: np.maximum(ring_z(q, .03, .02, .03, .012), q[:, 0] - .03)
    return [(lambda q: np.minimum(np.minimum(cup(q), neck(q)), S.capsule(q, (.03, -.01, 0), (.8, 0, 0), .013)), c["head"], METAL),
            (hook, c["head"], METAL)], (-hw * .7, hw * 1.4)


def h_spatula(P, c):
    hw = P.hw or .1
    L = P.tip
    x0 = 1 - L
    def blade(q):
        d = flat(q, [(x0, -.025), (x0 + .06, -hw), (1.0, -hw), (1.0, hw), (x0 + .06, hw), (x0, .025)], .008)
        y = q[:, 1]
        slot = S.rbox(np.stack([q[:, 0], (np.mod(y + hw, hw * .5) - hw * .25), q[:, 2]], -1), V(x0 + L * .6, 0, 0), (L * .27, .008, .05), .006)
        return np.maximum(d, -np.maximum(slot, np.abs(y) - hw * .8))
    return _handle(P, c, x0 - .02) + [(blade, c["head"], METAL), (lambda q: S.capsule(q, (x0 - .05, 0, 0), (x0 + .03, 0, 0), .012), c["head"], METAL)], (-hw, hw)


def h_whisk(P, c):
    hw = P.hw or .1
    L = P.tip
    x0 = 1 - L
    def wires(q):
        rad = np.sqrt(q[:, 1] ** 2 + q[:, 2] ** 2)
        a = np.arctan2(q[:, 2], q[:, 1])
        # rule: a balloon of wire loops = a thin shell kept only near N meridian planes
        t = np.clip((q[:, 0] - x0) / L, 0, 1)
        R = hw * np.sin(np.pi * t ** .75) + .002
        shell = np.abs(rad - R) - .004
        n = 8
        mer = np.abs(((a / np.pi * n / 2) % 1) - .5) * 2 * np.pi / n * np.maximum(rad, .01) - .004
        return np.maximum(np.maximum(shell, mer), np.maximum(x0 - q[:, 0], q[:, 0] - 1.0)) * .8
    return _handle(P, c, x0 + .02, r0=1.0, r1=1.2) + [(wires, STEEL, METAL)], (-hw, hw)


def h_saw(P, c):
    hw = P.hw or .14
    g = .26
    def blade(q):
        x, y = q[:, 0], q[:, 1]
        top = flat(q, [(g - .02, -hw), (1.0, -hw * .55), (1.0, -hw * .15), (g - .02, hw * .5)], .006)
        teeth = np.maximum(-y - hw * 1.0 + .03 + .02 * np.abs(((x * 40) % 1) - .5) * 2 * 0, -1)
        return np.maximum(top, -(y + hw * .9 - (1 - x) * .08 * 0 - .018 * np.abs(((x * 45) % 1) - .5) * 2 - (x - g) * hw * .45 / (1 - g)) * 1) * .8
    def handle(q):
        outer = flat(q, [(0, -.12), (g + .04, -.15), (g + .04, .15), (.05, .14), (0, .06)], .03)
        hole = flat(q, [(.06, -.06), (g - .03, -.08), (g - .03, .07), (.08, .07)], .05)
        return np.maximum(outer, -hole) - .006
    return [(blade, STEEL, dict(spec=1.0, rough=.15)), (handle, c["handle"], c["hmat"])], (-hw - .02, .16)


def h_sickle(P, c):
    hw = P.hw or .3
    g = P.grip
    R = hw * .5
    cx, cy = g + R * .9, R * .75
    a0, a1 = -math.pi * .62, math.pi * .85
    def blade(q):
        x, y = q[:, 0] - cx, q[:, 1] - cy
        r = np.sqrt(x * x + y * y)
        # rule: a sickle blade is a C-shaped band around a circle, wide at the handle, tapering to a point
        a = np.arctan2(y, x)
        a = np.where(a < a0, a + 2 * math.pi, a)
        t = np.clip((a - a0) / (a1 - a0), 0, 1)
        w = .07 * (1 - t) ** .7 + .004
        d = np.maximum(r - R, (R - w) - r)
        ang_out = np.where((a > a1), (a - a1) * R, 0.0)
        d = np.maximum(d, ang_out)
        neck = S.capsule(q, (g, 0, 0), (cx + R * math.cos(a0) * .95, cy + R * math.sin(a0) * .95, 0), .02)
        return np.minimum(np.maximum(d, np.abs(q[:, 2]) - .008) * .8, neck)
    return _handle(P, c, g + .02) + [(blade, c["head"], METAL)], (-.06, cy + R + .02)


def h_scythe(P, c):
    hw = P.hw or .4
    def blade(q):
        t = np.clip(q[:, 1] / hw, 0, 1)
        xc = .98 - .12 * t ** 2
        w = .05 * (1 - t) ** .6 + .003
        d = np.maximum(np.abs(q[:, 0] - xc + w * .5) - w * .5, np.maximum(-q[:, 1] + .0, q[:, 1] - hw))
        return np.maximum(d, np.abs(q[:, 2]) - .008) * .8
    nib = lambda q: S.capsule(q, (.6, 0, 0), (.6, -.08, 0), P.hr * .9)
    return _handle(P, c, 1.0) + [(blade, c["head"], METAL), (nib, c["handle"], c["hmat"])], (-.09, hw)


def h_trowel(P, c):
    hw = P.hw or .12
    L = P.tip
    x0 = 1 - L
    leaf = [(x0, -hw * .6), (x0 + .05, -hw), (x0 + L * .45, -hw), (1.0, 0), (x0 + L * .45, hw), (x0 + .05, hw), (x0, hw * .6)]
    blade = lambda q: np.maximum(flat(q, leaf, .008), q[:, 0] - 2) * .9
    neck = lambda q: S.capsule(q, (x0 - .06, 0, 0), (x0 + .05, 0, 0), .014)
    return _handle(P, c, x0 - .06, r0=1.0, r1=1.2) + [(blade, c["head"], METAL), (neck, c["head"], METAL)], (-hw, hw)


def h_bow(P, c):
    hw = P.hw or .16
    def limb(q):
        x, y = q[:, 0] - .5, q[:, 1]
        # rule: a bow is a thin arc whose ends are joined by a straight string
        R = (.25 + hw * hw) / (2 * hw)
        cy = hw - R
        r = np.sqrt(x * x + (y - cy) ** 2)
        d = np.sqrt((r - R) ** 2 + q[:, 2] ** 2) - .015 * (1 + .6 * (1 - np.abs(x) * 2))
        return np.maximum(d, np.abs(x) - .5) * .9
    string = lambda q: S.capsule(q, (.0, 0, 0), (1.0, 0, 0), .003)
    grip = lambda q: S.sphere(q, V(.5, hw, 0), .028)
    return [(limb, c["handle"], c["hmat"]), (string, (235, 230, 215), dict(spec=.2, rough=.5)), (grip, LEATHER, dict(rough=.8))], (-.02, hw + .03)


def h_needle(P, c):
    body = lambda q: np.maximum(rodx(q, [(0, 0), (.012, .0), (.014, .03), (.013, .8), (0, 1.0)]), -flat(q, [(.02, -.0045), (.08, -.0045), (.08, .0045), (.02, .0045)], .05))
    def thread(q):
        x = q[:, 0]
        return S.capsule(q, (.05, 0, 0), (.06, 0, -.03), .005) if False else np.minimum(
            S.capsule(q, (.05, 0, -.01), (-.05, -.12, -.01), .005), S.capsule(q, (.05, 0, .01), (.18, -.15, .01), .005))
    return [(body, STEEL, dict(spec=1.0, rough=.1)), (thread, c["accent"], dict(spec=.2, rough=.7))], (-.15, .02)


def h_comb(P, c):
    hw = P.hw or .1
    n = int(P.teeth) or 22
    def body(q):
        spine = flat(q, [(0, 0), (1.0, 0), (.98, hw * .45), (.02, hw * .45)], .012)
        x = q[:, 0]
        k = np.clip(np.round(x * n), 1, n - 1) / n
        tooth = S.rbox(np.stack([x - k, q[:, 1], q[:, 2]], -1), V(0, -hw * .25, 0), (.012, hw * .5, .01), .004)
        return np.minimum(spine, tooth) - .002
    return [(body, c["head"], dict(spec=.6, rough=.25))], (-hw * .75, hw * .45)


def h_razor(P, c):
    hw = P.hw or .12
    head = lambda q: S.rbox(q, V(.95, 0, 0), (.04, hw, .02), .015)
    blade = lambda q: S.rbox(q, V(.995, 0, 0), (.006, hw * .95, .012), .003)
    return _handle(P, c, .92, r0=1.0, r1=.8) + [(head, c["head"], PLAST), (blade, STEEL, dict(spec=1.0, rough=.08))], (-hw, hw)


def h_whip(P, c):
    """whip / riding crop: a short stiff handle, then a thong that falls away in a loose S-curve"""
    def thong(q):
        x, y = q[:, 0], q[:, 1]
        t = np.clip((x - .3) / .7, 0, 1)
        yc = -.18 * np.sin(t * math.pi * 1.2) * t
        r = .02 * (1 - t) + .004
        return np.maximum((np.sqrt((y - yc) ** 2 + q[:, 2] ** 2) - r) * .7, np.maximum(.3 - x, x - 1.0))
    return _handle(P, c, .32, r0=1.2, r1=.8) + [(thong, c["head"], dict(spec=.3, rough=.6))], (-.2, .05)


def h_flashlight(P, c):
    r = P.hr
    body = lambda q: rodx(q, [(0, 0), (r * .95, 0), (r, .03), (r, .62), (r * 1.7, .8), (r * 1.75, 1.0), (0, 1.0)])
    lens = lambda q: cylx(q, 1.0, r * 1.5, .012)
    grip = lambda q: np.maximum(rodx(q, [(0, .1), (r * 1.04, .1), (r * 1.04, .5), (0, .5)]), -(np.abs(((q[:, 0] * 30) % 1) - .5) - .25) * .02)
    button = lambda q: S.sphere(q, V(.55, 0, -r * .95), r * .3)
    return [(body, c["head"], dict(spec=.8, rough=.2)), (grip, darker(c["head"], .5), dict(spec=.3, rough=.6)),
            (lens, (255, 250, 210), dict(emit=1.0)), (button, (200, 40, 40), dict(spec=.5, rough=.3))], (-r * 1.8, r * 1.8)


def h_strap(P, c):
    hw = P.hw or .05
    def band(q):
        x, y = q[:, 0], q[:, 1]
        yc = .06 * np.sin(x * math.pi * 2)
        return np.maximum(S.rbox(np.stack([x, y - yc, q[:, 2]], -1), V(.5, 0, 0), (.5, hw, .008), .006) * .8, -1e9)
    buckle = lambda q: np.maximum(S.rbox(q, V(.96, 0, 0), (.05, hw * 1.35, .012), .01), -S.rbox(q, V(.96, 0, 0), (.03, hw * 1.05, .1)))
    return [(band, c["head"], dict(spec=.3, rough=.6)), (buckle, (200, 170, 80), METAL)], (-hw * 1.4 - .06, hw * 1.4 + .06)


def h_dumbbell(P, c):
    hw = P.hw or .2
    bar = lambda q: cylx(q, .5, .03, .5, rr=.01)
    plates = lambda q: np.minimum.reduce([cylx(q, x, hw, .035, rr=.012) for x in (.12, .2, .8, .88)])
    return [(bar, (190, 195, 205), METAL), (plates, c["head"], dict(spec=.5, rough=.35))], (-hw, hw)


def h_arrow(P, c):
    head = lambda q: np.maximum(flat(q, [(.86, -.05), (1.0, 0), (.86, .05), (.88, 0)], .01), -1e9) * .9
    shaft = lambda q: S.capsule(q, (0.02, 0, 0), (.88, 0, 0), .012)
    fl = [(0.0, .0), (.04, .055), (.2, .055), (.17, 0)]
    def fletch(q):
        a = flat(q, fl, .004)
        b = flat(q, [(x, -y) for x, y in fl], .004)
        return np.minimum(a, b)
    return [(shaft, c["handle"], c["hmat"]), (head, STEEL, METAL), (fletch, c["accent"], dict(spec=.2, rough=.7))], (-.06, .06)


def h_magnifier(P, c):
    R = P.hw or .2
    ring = lambda q: S.torus(q[:, [0, 2, 1]], V(1 - R, 0, 0), R, .025)
    lens = lambda q: S.cylinder(q[:, [0, 2, 1]], V(1 - R, 0, 0), R - .01, .008, .006)
    return _handle(P, c, 1 - 2 * R + .02, r0=1.1, r1=1.0) + [(ring, (60, 62, 68), METAL), (lens, (200, 225, 240), dict(spec=1.0, rough=.03))], (-R - .03, R + .03)


def h_ruler(P, c):
    hw = P.hw or .06
    def body(q):
        d = S.rbox(q, V(.5, 0, 0), (.5, hw, .006), .004)
        # tick marks: thin grooves along the top edge, longer every fifth
        x = q[:, 0] * 40
        long_ = np.abs(((x / 5) % 1) - .5) * 2 > .9
        tick = (np.abs((x % 1) - .5) * 2 > .85) & (q[:, 1] > hw * .3 - np.where(long_, hw * .6, 0))
        return d + .002 * tick
    return [(body, c["head"], dict(spec=.4, rough=.4))], (-hw, hw)


def h_shield(P, c):
    """a shield stands on its point facing the camera: heater / round / kite outline, rim, boss, a cross emblem"""
    hw = P.hw or .42
    sh = P.shape if P.shape else "heater"
    if sh == "round":
        outline = lambda x, y: np.sqrt((x - .5) ** 2 + y ** 2) - .48
    else:
        top = 1.0
        pts = [(top, -hw), (top, hw)] + [(top - .55 * t, hw * (1 - t ** 2.2 * .12)) for t in np.linspace(.1, 1, 5)] + \
              [(.02 + .43 * (1 - t), hw * .88 * (1 - t) ** .8) for t in np.linspace(.1, 1, 6)] + \
              [(.02 + .43 * (1 - t), -hw * .88 * (1 - t) ** .8) for t in np.linspace(1, .1, 6)] + [(top - .55 * t, -hw * (1 - t ** 2.2 * .12)) for t in np.linspace(1, .1, 5)]
        outline = lambda x, y: S.polygon2d(x, y, pts)
    def face(q):
        d2 = outline(q[:, 0], q[:, 1])
        bulge = .03 * (1 - (q[:, 1] / hw) ** 2)
        return np.maximum(d2, np.abs(q[:, 2] + bulge) - .02) * .9
    rim = lambda q: np.maximum(face(q) - .008, -(outline(q[:, 0], q[:, 1]) + .035))
    emblem = lambda q: np.maximum(face(q) - .004, np.minimum(np.maximum(np.abs(q[:, 1]) - .06, np.abs(q[:, 0] - .52) - .38),
                                                              np.maximum(np.abs(q[:, 0] - .66) - .06, np.abs(q[:, 1]) - hw * .75)))
    parts = [(face, c["head"], dict(spec=.5, rough=.35)), (rim, (200, 170, 80), METAL)]
    if P.emblem:
        parts.append((emblem, c["accent"], dict(spec=.5, rough=.35)))
    if sh == "round":
        parts.append((lambda q: S.sphere(q, V(.5, 0, -.03), .09), (200, 170, 80), METAL))
    return parts, (-hw, hw)


def h_generic(P, c):
    hw = P.hw or .1
    head = lambda q: S.rbox(q, V(.9, 0, 0), (.1, hw, .05), .02)
    return _handle(P, c, .82) + [(head, c["head"], METAL)], (-hw, hw)


def h_crowbar(P, c):
    def bar(q):
        straight = S.capsule(q, (0.05, 0, 0), (.85, 0, 0), .028)
        x, y = q[:, 0] - .85, q[:, 1] - .09
        hook = np.maximum(np.sqrt((np.sqrt(x * x + y * y) - .09) ** 2 + q[:, 2] ** 2) - .028, -x)
        claw = S.capsule(q, (.85, .18, 0), (.78, .2, 0), .024)
        flatend = S.capsule(q, (.05, 0, 0), (-.0, .03, 0), .02)
        return np.minimum.reduce([straight, hook, claw, flatend])
    return [(bar, c["head"], dict(spec=.7, rough=.3))], (-.03, .23)


def h_flyswat(P, c):
    hw = P.hw or .1
    L = P.tip
    pad = lambda q: S.rbox(q, V(1 - L / 2, 0, 0), (L / 2, hw, .006), .02) + .003 * np.sin(q[:, 0] * 300) * np.sin(q[:, 1] * 300)
    return [(lambda q: S.capsule(q, (0, 0, 0), (1 - L, 0, 0), .012), c["head"], PLAST), (pad, c["head"], PLAST)], (-hw, hw)


def h_file(P, c):
    g = P.grip
    bar = lambda q: flat(q, [(g, -.025), (.96, -.03), (1.0, -.02), (1.0, .02), (.96, .03), (g, .025)], .01) + .002 * np.abs(np.sin((q[:, 0] + q[:, 1]) * 220))
    return _handle(P, c, g + .01, r0=1.0, r1=1.15) + [(bar, DARK_STEEL, dict(spec=.5, rough=.4))], (-.05, .05)


HEADS = dict(hammer=h_hammer, mallet=h_mallet, axe=h_axe, pick=h_pick, blade=h_blade, spear=h_spear, shovel=h_shovel,
             rake=h_rake, fork=h_fork, hoe=h_hoe, broom=h_broom, mop=h_mop, brush=h_brush, wrench=h_wrench,
             screwdriver=h_screwdriver, chisel=h_chisel, pliers=h_pliers, shears=h_shears, key=h_key, pencil=h_pencil,
             pen=h_pen, quill=h_quill, rod=h_rod, crutch=h_crutch, umbrella=h_umbrella, torch=h_torch, fishing=h_fishing,
             paddle=h_paddle, ladle=h_ladle, spatula=h_spatula, whisk=h_whisk, saw=h_saw, sickle=h_sickle, scythe=h_scythe,
             trowel=h_trowel, bow=h_bow, needle=h_needle, comb=h_comb, razor=h_razor, generic=h_generic, crowbar=h_crowbar,
             flyswat=h_flyswat, file=h_file, whip=h_whip, flashlight=h_flashlight, strap=h_strap,
             dumbbell=h_dumbbell, arrow=h_arrow, magnifier=h_magnifier, ruler=h_ruler, shield=h_shield)

# per-kind default pose: (orient, angle in degrees from horizontal, head at the low end?)
POSE = dict(hammer=("up", 82, 0), mallet=("up", 80, 0), axe=("up", 80, 0), pick=("up", 82, 0), blade=("diag", 40, 0),
            spear=("up", 84, 0), shovel=("up", 82, 1), rake=("up", 82, 0), fork=("up", 82, 0), hoe=("up", 82, 0),
            broom=("up", 82, 1), mop=("up", 82, 1), brush=("diag", 40, 0), wrench=("diag", 35, 0), screwdriver=("diag", 30, 0),
            chisel=("diag", 30, 0), pliers=("diag", 35, 0), shears=("diag", 40, 0), key=("diag", 30, 0), pencil=("diag", 30, 0),
            pen=("diag", 30, 0), quill=("diag", 55, 0), rod=("up", 80, 0), crutch=("up", 84, 0), umbrella=("up", 86, 0),
            torch=("up", 82, 0), fishing=("diag", 50, 0), paddle=("up", 82, 0), ladle=("up", 84, 1), spatula=("diag", 55, 0),
            whisk=("diag", 55, 0), saw=("diag", 25, 0), sickle=("up", 84, 0), scythe=("up", 86, 0), trowel=("diag", 40, 0),
            bow=("up", 90, 0), needle=("diag", 40, 0), comb=("diag", 12, 0), razor=("diag", 50, 0), generic=("up", 80, 0),
            crowbar=("up", 80, 0), flyswat=("diag", 55, 0), file=("diag", 30, 0), whip=("diag", 45, 0),
            flashlight=("diag", 25, 0), strap=("diag", 15, 0), dumbbell=("diag", 0, 0),
            arrow=("diag", 20, 0), magnifier=("diag", 50, 0), ruler=("diag", 8, 0), shield=("up", 90, 1))


def _ext(P):
    """cached head build: (parts, (ylo, yhi))"""
    return HEADS.get(P.tool, h_generic)(P, _cols(P, None))


def _pose(P):
    o, ang, flip = POSE.get(P.tool, ("up", 80, 0))
    if P.orient:
        o = P.orient
    if P.ang is not None:
        ang = P.ang
    if P.flip is not None:
        flip = P.flip
    tilt = .32 if o == "diag" else .12
    return ang, flip, tilt


def fit_box(ang, flip, tilt, ylo, yhi, x0=-.02, x1=1.02):
    """fit a flat tool-frame object (x in [x0, x1] along it, y in [ylo, yhi] across) rotated by `ang` degrees from
    horizontal (flipped: head down) and leaned back by `tilt` into the box: (Lm, ox, oy, theta, tilt, aspect)"""
    th = math.radians(ang) + (math.pi if flip else 0.0)
    ct, st = math.cos(th), math.sin(th)
    xs, ys = [], []
    for x in (x0, x1):
        for y in (ylo, yhi):
            xs.append(x * ct - y * st)
            ys.append(x * st + y * ct)
    hgt = (max(ys) - min(ys)) * math.cos(tilt)
    Lm = .97 / max(hgt, 1e-3)
    asp = Lm * (max(xs) - min(xs))
    ox = -Lm * (max(xs) + min(xs)) / 2
    oy = -Lm * min(ys) * math.cos(tilt) + .01
    return Lm, ox, oy, th, tilt, asp


def wrap_parts(heads, fit):
    """turn (fn(q), colour, kwargs) pieces in the tool frame into model Parts placed by fit_box"""
    Lm, ox, oy, th, tilt, asp = fit
    ct, st = math.cos(th), math.sin(th)
    cl, sl = math.cos(tilt), math.sin(tilt)

    def to_tool(p):
        x = p[:, 0] - ox
        y = p[:, 1] - oy
        z = p[:, 2]
        # undo the lean back (about x), then the in-plane rotation; then scale to tool units
        y2 = y * cl + z * sl
        z2 = -y * sl + z * cl
        u = x * ct + y2 * st
        v = -x * st + y2 * ct
        return np.stack([u, v, z2], -1) / Lm

    return [Part((lambda f: (lambda p: f(to_tool(p)) * Lm))(fn), colr, **kw) for fn, colr, kw in heads]


def _fit(P, ylo, yhi):
    ang, flip, tilt = _pose(P)
    return fit_box(ang, flip, tilt, ylo, yhi)


def _aspect(P):
    _, (ylo, yhi) = _ext(P)
    return max(.18, _fit(P, ylo, yhi)[5])


def _cols(P, col):
    paint = col
    c = dict(head=STEEL, handle=WOOD, accent=(190, 40, 40), hmat=WOODM, hmat2=WOODM)
    if P.handle_col:
        c["handle"] = tuple(P.handle_col)
        c["hmat"] = PLAST if P.handle_mat == "plastic" else (dict(spec=.2, rough=.7) if P.handle_mat == "leather" else WOODM)
    elif P.handle_mat == "plastic":
        c["handle"], c["hmat"] = BLACK, PLAST
    elif P.handle_mat == "leather":
        c["handle"], c["hmat"] = LEATHER, dict(spec=.2, rough=.75)
    elif P.handle_mat == "metal":
        c["handle"], c["hmat"] = STEEL, METAL
    if P.head_col:
        c["head"] = tuple(P.head_col)
    if P.accent:
        c["accent"] = tuple(P.accent)
    if paint is not None:
        c[P.paint] = tuple(paint)
        if P.paint == "handle" and P.handle_mat in ("wood", None):
            c["hmat"] = dict(spec=.5, rough=.3)
    return c


@family("tool", aspect=_aspect, tool="generic", orient=None, ang=None, flip=None, hr=.03, hw=None, grip=.3, bw=.05,
        tip=.25, curve=0.0, back=0.0, pommel=0.0, guard=0.0, teeth=12, point=0.0, dgrip=0, taper=.8, knob=0.0, crook=0.0,
        tipcol=None, shape=None, emblem=1, paint="head", handle_col=None, handle_mat="wood", head_col=None, accent=None)
def f_tool(P, col, inst=None):
    """handle + working end. tool = head kind (see HEADS); hr handle radius, hw head half-width, grip = handle
    fraction for knives/screwdrivers, bw blade half-width, tip = head length fraction, curve = blade sweep, guard =
    crossguard half-width, pommel radius, teeth count, point (0 square .. 1 pointed shovel), dgrip (D-handle / T-grip),
    knob / crook (sticks), paint = which part takes the prompt colour ("head" or "handle")."""
    c = _cols(P, col)
    heads, (ylo, yhi) = HEADS.get(P.tool, h_generic)(P, c)
    return wrap_parts(heads, _fit(P, ylo, yhi))


# ---------------- taxonomy ----------------
# rule: put the shape on the most general synset where it is true, then override below.
H = dict(family="tool", setting="table", animal=False)


def T(*keys, **kw):
    """a tool taxon: every entry names the family, so branches outside implement.n.01 (weapons) reach it too"""
    kw.setdefault("family", "tool")
    kw.setdefault("animal", False)
    taxon(*keys, **kw)


T("implement.n.01", **H, tool="generic", height=.25)
T("tool.n.01", "hand_tool.n.01", tool="hammer", height=.3)
T("hammer.n.02", tool="hammer", height=.3, color=(176, 114, 58), paint="handle")
T("mallet.n.01", "mallet.n.03", "gavel.n.01", tool="mallet", height=.3, color=(150, 100, 60))
T("gavel.n.01", height=.2, color=(110, 60, 35))
T("maul.n.01", tool="hammer", hw=.15, height=.8)
T("ax.n.01", "hatchet.n.02", "tomahawk.n.01", "hand_ax.n.01", "adz.n.01", tool="axe", height=.6, color=STEEL)
T("hatchet.n.02", "tomahawk.n.01", height=.35)
T("battle-ax.n.01", tool="axe", hw=.3, height=.8)
T("pick.n.07", "pick.n.06", "mattock.n.01", tool="pick", height=.7, color=(95, 98, 105))
# edge tools / blades
B = dict(tool="blade", head_col=STEEL)
T("cutting_implement.n.01", "cutter.n.06", "edge_tool.n.01", tool="blade", grip=.4, bw=.07, tip=.35, back=.0, height=.15, color=STEEL)
T("knife.n.01", "knife.n.02", tool="blade", grip=.42, bw=.065, tip=.35, height=.15, paint="handle", color=BLACK, handle_mat="plastic")
T("knife.n.02", "dagger.n.01", "bowie_knife.n.01", "hunting_knife.n.01", "stiletto.n.01", "dirk.n.01", "poniard.n.01",
      grip=.35, bw=.06, tip=.5, guard=.1, pommel=.035, accent=BRASS, handle_mat="leather", height=.2, paint="head", color=STEEL)
T("cleaver.n.01", grip=.38, bw=.14, tip=.04, back=1.0, height=.14)
T("machete.n.01", "bolo.n.02", "parang.n.01", "barong.n.01", grip=.25, bw=.07, tip=.2, curve=.08, height=.3)
T("pocketknife.n.01", "penknife.n.01", grip=.5, bw=.06, tip=.4, height=.08, color=(200, 40, 40))
T("scalpel.n.01", "surgical_knife.n.01", grip=.6, bw=.04, tip=.5, handle_mat="metal", height=.08)
T("razor.n.01", "safety_razor.n.01", tool="razor", handle_mat="plastic", paint="handle", color=(60, 120, 200), height=.08, ang=45)
T("straight_razor.n.01", tool="blade", grip=.5, bw=.08, tip=.06, back=1.0, height=.1)
T("chisel.n.01", "gouge.n.02", "graver.n.01", "cold_chisel.n.01", tool="chisel", grip=.45, hr=.04, color=STEEL, height=.12)
T("scythe.n.01", tool="scythe", height=1.4, setting="field", color=STEEL)
T("sickle.n.01", tool="sickle", grip=.45, hr=.045, height=.25, color=STEEL)
T("scissors.n.01", "shears.n.01", "shear.n.02", "pinking_shears", "wire_cutter.n.01", tool="shears", paint="handle", color=(200, 50, 50),
      height=.1, handle_mat="plastic")
T("plane.n.05", tool="generic", hw=.08, height=.15)
# swords
T("sword.n.01", tool="blade", grip=.18, bw=.045, tip=.12, guard=.12, pommel=.03, accent=BRASS, handle_mat="leather", height=.6, ang=55,
      setting="room", paint="head", color=STEEL)
T("cavalry_sword.n.01", "cavalry_sword.n.01", "scimitar.n.01", "cutlas.n.01", "falchion.n.01", curve=.12, bw=.05, guard=.07)
T("scimitar.n.01", curve=.2, bw=.06, tip=.25, back=.0)
T("rapier.n.01", "fencing_sword.n.01", "foil.n.05", "epee.n.01", bw=.018, tip=.2, guard=.07, pommel=.03)
T("broadsword.n.01", "backsword.n.02", bw=.06, guard=.15)
T("katana", tool="blade", grip=.25, bw=.03, curve=.07, tip=.08, guard=.04, pommel=0, handle_mat="leather", handle_col=(30, 30, 40), height=.6, family="tool", setting="room")
T("lightsaber", family="tool", tool="blade", grip=.22, bw=.03, tip=.02, handle_mat="metal", head_col=(120, 220, 255), height=.6, setting="room")
# spears, pikes, staffs
T("spear.n.01", "spear.n.02", "pike.n.04", "spear.n.01", "harpoon.n.01", "javelin.n.02", "trident.n.01", "halberd.n.01",
      tool="spear", tip=.14, hw=.04, hr=.018, height=1.8, setting="field", color=STEEL)
T("trident.n.01", tool="fork", teeth=3, hw=.07, tip=.18, hr=.018)
T("halberd.n.01", "poleax.n.01", "poleax.n.02", tool="axe", hw=.15, hr=.018)
T("weapon", family="tool", animal=False, tool="blade", grip=.18, bw=.045, tip=.12, guard=.12, pommel=.03, accent=BRASS, handle_mat="leather", height=.6,
      ang=55, color=STEEL, setting="room")
T("stick.n.01", "rod.n.01", tool="rod", hr=.03, taper=.85, height=.8, color=WOOD, paint="handle")
T("staff.n.02", "quarterstaff.n.01", "alpenstock.n.01", "pikestaff.n.01", "pilgrim's_staff", tool="rod", hr=.025, knob=.04, height=1.6,
      setting="field", paint="handle", color=DARK_WOOD)
T("crook.n.03", "crosier.n.01", tool="rod", hr=.02, knob=0, crook=.07, height=1.6, setting="field")
T("walking_stick.n.01", "cane.n.01", "shillelagh.n.01", tool="rod", hr=.025, crook=.07, knob=0, height=.9, setting="room", color=DARK_WOOD)
T("crutch.n.01", tool="crutch", hr=.02, height=1.2, setting="room", color=(170, 175, 185), handle_mat="metal", paint="handle")
T("wand.n.01", "magic_wand", tool="rod", hr=.03, taper=.7, tipcol=(245, 245, 245), height=.3, color=BLACK, handle_mat="plastic",
      paint="handle", setting="table")
T("baton.n.01", "truncheon.n.01", "baton.n.03", "baton.n.04", tool="rod", hr=.015, taper=.4, knob=.03, height=.4, color=(240, 240, 235))
T("drumstick.n.02", tool="rod", hr=.025, taper=.45, knob=.02, height=.3, color=(220, 180, 120))
T("club.n.03", "cudgel.n.01", "bludgeon.n.01", "truncheon.n.01", "truncheon.n.01", "knobkerrie.n.01", "lathi.n.01", "indian_club.n.01",
      tool="rod", hr=.03, taper=2.2, height=.6, color=(140, 95, 55))
T("bat.n.05", tool="rod", hr=.025, taper=2.4, height=.8, color=(205, 160, 105))
T("paddle.n.01", tool="paddle", tip=.4, hw=.11, dgrip=1, height=1.2, color=(190, 140, 80), paint="head", setting="water")
T("paddle.n.01", setting="table")
T("oar.n.01", "scull.n.02", "sweep", tool="paddle", tip=.3, hw=.07, hr=.02, dgrip=0, height=2.0, color=(190, 140, 80), setting="field")
T("pole.n.01", tool="rod", hr=.015, taper=1.0, height=2.0, setting="field")
T("fishing_rod.n.01", tool="fishing", height=1.0, setting="field", paint="handle", color=(40, 40, 45))
T("divining_rod.n.01", tool="rod", hr=.02, taper=.6, height=.6)
T("bow.n.02", "bow.n.04", "longbow.n.01", "crossbow.n.01", "bow_and_arrow.n.01", tool="bow", hw=.14, height=1.2, color=(140, 90, 50),
      setting="room", paint="handle")
# garden / farm
T("garden_tool.n.01", tool="trowel", height=.3, color=STEEL)
T("shovel.n.01", "spade.n.02", "scoop.n.06", tool="shovel", tip=.28, hw=.12, point=.8, dgrip=1, height=1.2, setting="field",
      color=(95, 100, 110))
T("spade.n.02", point=.0, hw=.1)
T("hand_shovel.n.01", "trowel.n.01", "dibble.n.01", tool="trowel", tip=.5, hr=.04, height=.3, setting="table")
T("rake.n.03", tool="rake", hw=.17, teeth=12, hr=.017, height=1.5, setting="field", color=(110, 115, 120))
T("hoe.n.01", "weeder.n.02", tool="hoe", hw=.12, hr=.017, height=1.5, setting="field")
T("pitchfork.n.01", "hayfork.n.01", "fork.n.04", "garden_fork", tool="fork", teeth=3, hw=.06, tip=.22, hr=.017, height=1.5, setting="field")
T("fork.n.04", teeth=4, hw=.07)
# cleaning
T("cleaning_implement.n.01", tool="broom", height=1.3, setting="room", color=STRAW, accent=(180, 40, 40))
T("broom.n.01", "besom.n.01", "whisk.n.02", tool="broom", tip=.3, hw=.13, hr=.018, color=STRAW)
T("whisk.n.02", tip=.45, hw=.12, height=.4, setting="table")
T("swab.n.02", "swab.n.01", "mop", tool="mop", tip=.25, hw=.11, hr=.017, color=(230, 228, 215), height=1.3, setting="room")
T("squeegee.n.01", tool="generic", hw=.14, head_col=BLACK, height=.4)
T("brush.n.02", "bristle_brush.n.01", "paintbrush.n.01", tool="brush", tip=.22, hw=.045, hr=.022, accent=(40, 35, 30), height=.25,
      paint="handle", color=(200, 60, 50))
T("toothbrush.n.01", tool="brush", tip=.15, hw=.03, hr=.02, accent=(240, 240, 245), color=(70, 150, 230), handle_mat="plastic", height=.18)
T("hairbrush.n.01", "scrub_brush.n.01", "clothesbrush.n.01", "nailbrush.n.01", tool="brush", tip=.4, hw=.08, hr=.04,
      accent=(40, 35, 30), color=(150, 90, 50), height=.22)
T("comb.n.01", "comb.n.03", "currycomb.n.01", tool="comb", hw=.12, teeth=24, color=(60, 45, 40), height=.04, setting="table")
T("flyswatter", "swatter.n.01", tool="flyswat", tip=.3, hw=.12, color=(60, 170, 80), height=.4)
# workshop
T("wrench.n.03", "box_wrench.n.01", "open-end_wrench.n.01", "monkey-wrench.n.01", "pipe_wrench.n.01", "spanner", tool="wrench", hw=.1,
      color=STEEL, height=.1)
T("screwdriver.n.01", "allen_wrench", tool="screwdriver", grip=.4, paint="handle", color=(220, 40, 40), handle_mat="plastic", height=.08)
T("awl.n.01", "bradawl.n.01", "icepick.n.01", "icepick.n.01", "punch.n.03", tool="screwdriver", grip=.45, paint="handle", color=WOOD,
      handle_mat="wood", height=.08)
T("pliers.n.01", "pincer.n.01", "tongs.n.01", "wire_stripper.n.01", "vise_grip", tool="pliers", paint="handle",
      color=(200, 40, 40), height=.12)
T("saw.n.02", "handsaw.n.01", "hacksaw.n.01", "backsaw.n.01", "coping_saw.n.01", "bucksaw.n.01", "crosscut_saw.n.01", "ripsaw.n.01",
      tool="saw", hw=.14, paint="handle", color=(165, 110, 60), height=.15)
T("file.n.04", "rasp.n.02", "nail_file", "emery_board", tool="file", grip=.38, height=.08, color=DARK_STEEL)
T("crowbar.n.01", "jimmy.n.01", "tire_iron.n.01", "lever.n.01", "handspike.n.01", "bar.n.03", tool="crowbar", color=(190, 40, 40), height=.6,
      setting="room")
T("spatula.n.02", "putty_knife.n.01", "palette_knife.n.01", "scraper.n.01", "float.n.05", tool="spatula", tip=.35, hw=.07, height=.2)
T("trowel.n.01", tool="trowel", tip=.55)
# writing
T("writing_implement.n.01", tool="pencil", hr=.035, height=.08, color=(245, 200, 40))
T("pencil.n.01", "crayon.n.01", "charcoal.n.02", tool="pencil", hr=.035, color=(245, 200, 40))
T("crayon.n.01", hr=.06, color=(220, 50, 50))
T("pen.n.01", "ballpoint.n.01", "fountain_pen.n.01", "marker.n.03", "felt-tip_pen.n.01", "highlighter", tool="pen", hr=.035,
      color=(35, 60, 150))
T("marker.n.03", "felt-tip_pen.n.01", hr=.06, color=(30, 30, 35))
T("quill.n.01", "quill_pen", tool="quill", hw=.1, color=(245, 242, 232))
T("chalk.n.04", tool="pencil", hr=.06, color=(245, 245, 245))
T("stylus.n.02", tool="pen", hr=.03, color=(150, 150, 160))
T("needle.n.03", "darning_needle.n.01", "knitting_needle.n.01", "bodkin.n.03", "sewing_needle", "pin.n.09", tool="needle",
      accent=(200, 40, 40), height=.05, color=STEEL)
T("hook.n.05", "crochet_needle.n.01", "fishhook.n.01", tool="crowbar", color=STEEL, height=.08)
# kitchen utensils
T("kitchen_utensil.n.01", "cooking_utensil.n.01", tool="spatula", tip=.35, hw=.08, height=.3, color=STEEL, setting="table")
T("turner.n.08", "spatula.n.01", "fish_slice.n.01", tool="spatula", tip=.35, hw=.08, handle_mat="plastic", color=STEEL)
T("ladle.n.01", "dipper.n.01", "skimmer.n.02", tool="ladle", hw=.14, color=STEEL, height=.3, setting="table", family="tool")
T("whisk.n.01", "eggbeater.n.02", "mixer.n.04", tool="whisk", tip=.55, hw=.09, hr=.03, color=STEEL, height=.28)
T("rolling_pin.n.01", tool="rod", hr=.08, taper=1.0, height=.08, color=(215, 175, 120))
T("masher.n.02", "potato_masher", tool="generic", hw=.09, height=.25)
T("baster.n.03", tool="pen", hr=.05, color=(220, 60, 50))
T("chopstick.n.01", tool="rod", hr=.012, taper=.5, height=.1, color=(170, 120, 70))
# light / fire
T("torch.n.01", "flambeau.n.01", "brand.n.04", tool="torch", tip=.36, hr=.03, height=.6, setting="room", color=WOOD,
      paint="handle")
T("matchstick.n.01", "match.n.01", tool="rod", hr=.02, knob=.035, taper=1.0, head_col=(200, 40, 40), height=.05, color=(225, 195, 140))
T("umbrella.n.01", "parasol.n.01", "sunshade", tool="umbrella", tip=.42, hw=.48, hr=.012, paint="head", color=(200, 40, 50),
      accent=DARK_WOOD, height=1.0, setting="street")
T("parasol.n.01", color=(240, 200, 200), setting="beach")
T("whip.n.01", "quirt.n.01", "riding_crop.n.01", "bullwhip.n.01", "cat-o'-nine-tails.n.01", "horsewhip.n.01", tool="whip", hr=.03,
  handle_mat="leather", color=(90, 55, 30), head_col=(90, 55, 30), height=.25, setting="table")
T("flashlight.n.01", tool="flashlight", hr=.06, color=(40, 40, 45), height=.08, setting="table")
T("leather_strip.n.01", "strap.n.01", "belt.n.02", tool="strap", hw=.05, color=(100, 60, 35), height=.08, setting="table")
T("arrow", "arrow.n.02", "dart.n.01", "quarrel.n.03", tool="arrow", hr=.02, handle_col=(200, 160, 100), accent=(220, 50, 50),
  height=.15, color=(200, 160, 100), paint="handle", setting="table")
T("magnifying glass", "magnifier.n.01", "hand_glass.n.02", "loupe", tool="magnifier", hw=.2, hr=.04, handle_mat="plastic", paint="handle",
  color=(40, 40, 46), height=.25, setting="table")
T("ruler", "rule.n.12", "measuring_stick.n.01", "yardstick.n.02", "straightedge.n.01", tool="ruler", hw=.07, color=(235, 200, 90), height=.06)
T("shield", "shield.n.02", tool="shield", hw=.42, accent=(235, 200, 60),
  color=(40, 80, 175), height=.8, setting="field")
T("hammer", tool="hammer", height=.33, color=(176, 114, 58), paint="handle", setting="table")
T("rake", tool="rake", hw=.17, teeth=12, hr=.017, height=1.6, setting="field", color=(150, 155, 165))
T("wrench", tool="wrench", hw=.1, color=STEEL, height=.15, setting="table")
T("key.n.01", "key", "skeleton_key.n.01", "latchkey.n.01", tool="key", hw=.15, color=(205, 168, 62), height=.05, setting="table")
# words whose top WordNet sense is a person / act / verb: pin the tool sense
for _w, _s in (("spear", "spear.n.01"), ("bow", "bow.n.04"), ("staff", "staff.n.02"), ("implement", "implement.n.01"),
               ("needle", "needle.n.03"), ("rasp", "rasp.n.02"), ("hammer", "hammer.n.02"), ("rake", "rake.n.03"), ("wrench", "wrench.n.03"),
               ("key", "key.n.01"), ("crook", "crook.n.03"), 
               ("chisel", "chisel.n.01"), ("brush", "brush.n.02"), ("comb", "comb.n.01"), ("mop", "swab.n.02"),
               ("paddle", "paddle.n.01"), ("whip", "whip.n.01"), ("fork", "fork.n.04"),
               ("torch", "torch.n.01"), ("match", "match.n.01"), ("pen", "pen.n.01"), ("saber", "cavalry_sword.n.01")):
    TAXA.setdefault(_w, {})["synset"] = _s
TAXA["needle"].setdefault("family", "tool")
