"""`instrument` family: musical instruments by construction kind.

kind = lute (any necked string instrument: guitar, violin, cello, double bass, banjo, lute, mandolin, ukulele, sitar,
       balalaika: body shape + neck + head + strings + sound hole),
       harp, lyre, trumpet (straight brass: trumpet, cornet, bugle), horn (coiled: French horn), tuba, trombone,
       woodwind (straight tube: clarinet, oboe, flute, recorder, bassoon, piccolo), sax, bagpipe,
       drum (snare, tom, bass drum, conga, bongo, tambourine, timpani), cymbal, gong, bars (xylophone, marimba,
       glockenspiel), triangle, maracas, harmonica, piano (grand), upright (upright piano, organ: pipes), accordion,
       keyboard (synthesizer / electronic keyboard).
Elongated kinds are built flat-on in the tool frame of tools.py (x along the instrument) and stood up / laid
diagonally; compact kinds are built directly in the model frame (base y=0, height 1, camera on the -z side).
"""
import math
import numpy as np
from . import family, taxon
from ..models import Part, V, darker
from .. import sdf as S
from .tools import fit_box, wrap_parts, rodx, cylz, cyly, cylx, lighter

BRASS = (218, 172, 62)
SILVER = (196, 200, 210)
BLACK = (28, 28, 32)
IVORY = (244, 240, 228)
EBONY = (30, 24, 22)
SPRUCE = (228, 186, 120)
DARKWOOD = (95, 55, 30)
HEAD = (238, 232, 215)
METAL = dict(spec=.95, rough=.15)
GLOSS = dict(spec=.9, rough=.12)
WOODM = dict(spec=.5, rough=.3, tex="wood")


def circ(x, y, cx, cy, r):
    return np.sqrt((x - cx) ** 2 + (y - cy) ** 2) - r


def slab(d2, z, zc, th, rr=.01):
    """extrude a 2D sdf d2 along z around zc with half-thickness th and edge rounding rr"""
    w0, w1 = d2 + rr, np.abs(z - zc) - th + rr
    return np.minimum(np.maximum(w0, w1), 0) + np.sqrt(np.maximum(w0, 0) ** 2 + np.maximum(w1, 0) ** 2) - rr


def lathe_axis(p, a, b, prof):
    """solid of revolution around the axis a->b; prof = [(r, t), ...] with t in [0, 1] along the axis"""
    a, b = np.asarray(a, float), np.asarray(b, float)
    ax = b - a
    L = float(np.linalg.norm(ax))
    ax = ax / L
    q = p - a
    t = q @ ax
    r = S.length(q - t[:, None] * ax[None, :])
    return S.polygon2d(r, t, [(rr, tt * L) for rr, tt in prof] + [(-rr, tt * L) for rr, tt in reversed(prof)])


def keys_sdf(x, kw):
    """(white-key gaps, black keys) helpers along x for keys of width kw: returns (gap distance, black mask distance)"""
    kx = x / kw
    gap = (np.abs(kx - np.round(kx)) * kw) - kw * .06          # thin grooves between white keys
    m = np.mod(kx, 7.0)
    j = np.round(m)
    has = (j == 1) | (j == 2) | (j == 4) | (j == 5) | (j == 6)
    blk = np.where(has, np.abs(m - j) * kw - kw * .3, 1.0)
    return gap, blk


# ---------------- elongated kinds (tool frame) ----------------
def k_lute(P, c):
    bl, bw, th = P.body_len, P.body_w, P.depth
    nw = P.neck_w
    hl = .1
    shape = P.body
    R1 = bw
    if shape == "pear":
        R2, k, c2x = bw * .35, bw * .9, bl - bw * .35
    elif shape == "violin":
        R2, k, c2x = bw * .82, bw * .12, bl - bw * .82
    else:
        R2, k, c2x = bw * .8, bw * .2, bl - bw * .8
    c1x = R1
    wx = (c1x + c2x) / 2

    def body2(x, y):
        if shape == "round":
            return circ(x, y, bw, 0, bw)
        if shape == "tri":
            return S.polygon2d(x, y, [(0, -bw), (0, bw), (bl, 0)]) - .01
        d = S.smin(circ(x, y, c1x, 0, R1), circ(x, y, c2x, 0, R2), k)
        if shape == "violin":
            # rule: a violin's waist is carved by two C-bouts
            for sy in (-1, 1):
                d = np.maximum(d, -circ(x, y, wx, sy * bw * 1.05, bw * .38))
        return d

    back = th * (1.8 if shape == "pear" else 1.0)
    def body(q):
        d2 = body2(q[:, 0], q[:, 1])
        if shape == "pear":
            # rule: a lute's back is a deep bowl: a flat front face, depth falling off toward the rim
            dep = back * np.sqrt(np.clip(-d2 / bw * 2.5, 0, 1))
            return np.maximum(np.maximum(d2, -q[:, 2] - th), q[:, 2] - dep) * .8
        return slab(d2, q[:, 2], 0, th, .012)
    top = lambda q: np.maximum(body(q) - .002, q[:, 2] + th - .006)
    parts = [(body, c["body"], WOODM), (top, c["top"], dict(spec=.6, rough=.25, tex="wood"))]
    fz = -th - .004                               # front face z
    hole = P.hole
    if shape == "round":
        parts[1] = (lambda q: np.maximum(slab(circ(q[:, 0], q[:, 1], bw, 0, bw * .9), q[:, 2], -th, .01, .004), -q[:, 2] - th - .006), HEAD,
                    dict(spec=.2, rough=.7))
        parts.append((lambda q: S.torus(q[:, [0, 2, 1]], V(bw, -th, 0), bw * .93, .018), SILVER, METAL))
    elif hole == "round":
        hx = c2x - R2 * .25 if shape != "pear" else bl * .55
        hr_ = bw * (.36 if shape != "pear" else .3)
        parts.append((lambda q: S.cylinder(q[:, [0, 2, 1]], V(hx, -th, 0), hr_, .006), (28, 18, 12), dict(spec=.1, rough=.9)))
    elif hole == "f":
        def fh(q):
            d = 1e9
            for sy in (-1, 1):
                d = np.minimum(d, S.capsule(q, (wx - bw * .5, sy * bw * .42, -th), (wx + bw * .5, sy * bw * .36, -th), .008))
            return d
        parts.append((fh, (25, 15, 10), dict(spec=.1, rough=.9)))
    # neck, fingerboard, head
    nx0 = bl - .03 if shape != "round" else 2 * bw - .02
    nx1 = 1 - hl
    neck = lambda q: S.rbox(q, V((nx0 + nx1) / 2, 0, -th + .02), ((nx1 - nx0) / 2, nw, .02), .01)
    fb0 = nx0 - (bl * .25 if shape in ("violin",) else 0)
    board = lambda q: S.rbox(q, V((fb0 + nx1) / 2, 0, -th - .006), ((nx1 - fb0) / 2, nw * 1.05, .006), .004)
    parts += [(neck, c["neck"], WOODM), (board, EBONY, dict(spec=.5, rough=.3))]
    if P.head == "scroll":
        # rule: the scroll is a little curl (a torus around the neck's side axis) at the end of the pegbox
        headf = lambda q: np.minimum(S.rbox(q, V(1 - hl * .6, 0, -th + .02), (hl * .4, nw * .8, .02), .01),
                                     S.torus(q - V(1 - hl * .2, 0, -th + .02), V(0, 0, 0), nw * .7, nw * .45))
        pegs = lambda q: np.minimum(cyly(q, 1 - hl * .7, .008, nw * 2.0, cz=-th + .02), cyly(q, 1 - hl * .45, .008, nw * 2.0, cz=-th + .02))
    elif P.head == "bent":
        headf = lambda q: S.rbox(q, V(1 - hl / 2, 0, -th + .05), (hl / 2, nw * 1.2, .015), .008)
        pegs = lambda q: cyly(q, 1 - hl / 2, .008, nw * 2.2, cz=-th + .05)
    else:
        headf = lambda q: S.rbox(q, V(1 - hl / 2, 0, -th + .015), (hl / 2, nw * 1.5, .015), .012)
        pegs = lambda q: np.minimum.reduce([cyly(q, 1 - hl * f, .009, nw * 2.1, cz=-th + .015) for f in (.25, .5, .75)])
    parts += [(headf, c["neck"] if P.head != "plain" else c["headc"], WOODM), (pegs, c["pegs"], dict(spec=.8, rough=.2))]
    # bridge + strings
    bx = wx if shape == "violin" else (bw * .55 if shape != "round" else bw * .6)
    bridge = lambda q: S.rbox(q, V(bx, 0, -th - .012), (.01, nw * 1.6, .012), .004)
    n = int(P.strings)
    def strings(q):
        t = np.clip((q[:, 0] - bx) / (nx1 - bx), 0, 1)
        spread = nw * (1.25 - .5 * t)
        k = np.clip(np.round((q[:, 1] / spread + 1) / 2 * (n - 1)), 0, n - 1)
        ys = (k / max(n - 1, 1) * 2 - 1) * spread
        d = np.sqrt((q[:, 1] - ys) ** 2 + (q[:, 2] + th + .02) ** 2) - .003
        return np.maximum(d, np.maximum(bx - q[:, 0], q[:, 0] - nx1))
    parts += [(bridge, c["bridge"], dict(spec=.3, rough=.6)), (strings, (230, 225, 210), dict(spec=1.0, rough=.1))]
    if shape == "violin":
        parts.append((lambda q: S.rbox(q, V(bl * .18, 0, -th - .01), (bl * .13, nw * 1.1, .008), .006), EBONY, dict(spec=.5, rough=.3)))
    x0 = -.02
    if P.endpin:
        parts.append((lambda q: S.capsule(q, (0, 0, 0), (-.1, 0, 0), .008), SILVER, METAL))
        x0 = -.1
    return ("frame", parts, (-bw - .02, bw + .02), x0)


def k_trumpet(P, c):
    br = P.bell
    bell = lambda q: rodx(q, [(0, .55), (.022, .55)] + [(.022 + (br - .022) * ((t - .55) / .45) ** 3, t) for t in np.linspace(.6, 1.0, 8)] + [(br - .012, 1.0), (0, .97)])
    def tubes(q):
        d = S.capsule(q, (.06, 0, 0), (.6, 0, 0), .02)
        d = np.minimum(d, S.capsule(q, (.18, -.11, 0), (.62, -.11, 0), .02))
        # U bends joining the two runs
        u = np.maximum(S.torus(q[:, [0, 2, 1]], V(.62, 0, -.055), .055, .02), .62 - q[:, 0])
        u2 = np.maximum(S.torus(q[:, [0, 2, 1]], V(.18, 0, -.055), .055, .02), q[:, 0] - .18)
        return np.minimum.reduce([d, u, u2])
    mouth = lambda q: rodx(q, [(0, -.0), (.025, 0), (.012, .03), (.012, .07), (0, .07)])
    parts = [(lambda q: np.minimum(bell(q), tubes(q)), c["body"], METAL), (mouth, SILVER, METAL)]
    nv = int(P.valves)
    if nv:
        vx = [.32 + .07 * i for i in range(nv)]
        parts.append((lambda q: np.minimum.reduce([cyly(q, x, .028, .085, cy=-.04, rr=.008) for x in vx]), c["body"], METAL))
        parts.append((lambda q: np.minimum.reduce([cyly(q, x, .02, .02, cy=.07, rr=.008) for x in vx]), IVORY, dict(spec=.6, rough=.25)))
    return ("frame", parts, (-br - .01, max(br, .09) + .01), -.02)


def k_trombone(P, c):
    br = P.bell
    bell = lambda q: rodx(q - V(0, .07, 0), [(0, .0), (br - .01, .0), (br, .02)] + [(.02 + (br - .02) * (1 - t / .5) ** 3, t) for t in np.linspace(.08, .5, 6)] + [(.02, .85), (0, .85)])
    def tubes(q):
        d = np.minimum(S.capsule(q, (.03, -.06, 0), (.75, -.06, 0), .014), S.capsule(q, (.03, -.12, 0), (.75, -.12, 0), .014))
        u = np.maximum(S.torus(q[:, [0, 2, 1]], V(.03, 0, -.09), .03, .014), q[:, 0] - .03)
        back = np.maximum(S.torus(q[:, [0, 2, 1]], V(.85, 0, .005), .065, .016), .85 - q[:, 0])
        return np.minimum.reduce([d, u, back, S.capsule(q, (.75, -.06, 0), (.85, -.06, 0), .016)])
    return ("frame", [(lambda q: np.minimum(bell(q), tubes(q)), c["body"], METAL)], (-.14, .07 + br), -.02)


def k_woodwind(P, c):
    r = P.tube
    br = P.bell
    prof = [(0, 0), (r * .6, 0), (r * 1.1, .08), (r, .1), (r, .86)] + [(r + (br - r) * ((t - .86) / .14) ** 2, t) for t in np.linspace(.88, 1.0, 4)] + [(0, .99)]
    body = lambda q: rodx(q, prof)
    nk = int(P.nkeys)
    xs = np.linspace(.2, .8, nk) if nk else []
    def keys(q):
        d = 1e9
        for x in xs:
            d = np.minimum(d, S.cylinder(q[:, [0, 2, 1]], V(x, -r * .9, 0), r * .45, r * .25))
        return d
    parts = [(body, c["body"], dict(spec=.8, rough=.15) if c["body"] != DARKWOOD else WOODM)]
    if nk:
        parts.append((keys, c["keys"], METAL))
    if P.reed:
        parts.append((lambda q: rodx(q, [(0, -.04), (r * .5, -.04), (r * .9, .06), (0, .06)]), BLACK, GLOSS))
    if P.bands:
        parts.append((lambda q: np.maximum(rodx(q, prof) - .004, np.minimum(np.abs(q[:, 0] - .3), np.abs(q[:, 0] - .6)) - .008), c["keys"], METAL))
    return ("frame", parts, (-br - .01, br + .01), -.05 if P.reed else -.02)


# ---------------- compact kinds (model frame) ----------------
def k_horn(P, c):
    def coil(p):
        d = S.torus(p[:, [0, 2, 1]], V(-.05, 0, .48), .3, .035)
        d = np.minimum(d, S.torus(p[:, [0, 2, 1]], V(-.05, .03, .48), .22, .028))
        d = np.minimum(d, S.capsule(p, (-.35, .48, 0), (-.55, .62, 0), .02))
        return d
    bell = lambda p: lathe_axis(p, (.05, .4, 0), (.5, .06, 0), [(.035, 0), (.04, .3)] + [(.04 + .2 * ((t - .3) / .7) ** 3, t) for t in np.linspace(.4, 1, 6)] + [(0, .97)])
    valves = lambda p: np.minimum.reduce([S.cylinder(p, V(x, .78, -.03), .03, .06, .01) for x in (-.15, -.06, .03)])
    return ("direct", [Part(lambda p: np.minimum(coil(p), bell(p)), c["body"], **METAL), Part(valves, c["body"], **METAL),
                       Part(lambda p: S.capsule(p, (-.55, .62, 0), (-.62, .66, 0), .014), SILVER, **METAL)], 1.25)


def k_tuba(P, c):
    bell = lambda p: S.lathe(p - V(.05, 0, 0), [(.0, .55), (.1, .55), (.12, .75)] + [(.12 + .2 * ((t - .75) / .25) ** 2, t) for t in np.linspace(.8, 1.0, 5)] + [(.28, 1.0), (0, .96)])
    def body(p):
        d = S.capsule(p, (.05, .55, 0), (.05, .25, 0), .12)
        d = np.minimum(d, S.torus(p[:, [0, 2, 1]], V(-.1, 0, .35), .22, .05))
        d = np.minimum(d, S.capsule(p, (-.25, .25, 0), (-.3, .65, 0), .04))
        return d
    valves = lambda p: np.minimum.reduce([S.cylinder(p, V(-.25 + .07 * i, .62, -.12), .03, .1, .01) for i in range(4)])
    return ("direct", [Part(lambda p: np.minimum(bell(p), body(p)), c["body"], **METAL), Part(valves, SILVER, **METAL)], .8)


def k_sax(P, c):
    def body(p):
        d = lathe_axis(p, (-.12, .86, 0), (-.08, .22, 0), [(0, 0), (.035, 0), (.075, 1.0), (0, 1.0)])
        x, y = p[:, 0] - .05, p[:, 1] - .22
        ring = np.sqrt((np.sqrt(x * x + y * y) - .13) ** 2 + p[:, 2] ** 2) - .08
        d = np.minimum(d, np.maximum(ring, y))
        bell = lathe_axis(p, (.18, .2, 0), (.24, .62, 0), [(0, 0), (.08, 0), (.085, .5), (.1, .75), (.16, .97), (.15, 1.0), (0, .95)])
        d = np.minimum(d, bell)
        neck = S.capsule(p, (-.12, .86, 0), (-.2, .96, 0), .025)
        return np.minimum(d, neck)
    keys = lambda p: np.minimum.reduce([S.sphere(p, V(-.11 + .03 * t, .8 - .5 * t, -.06 - .03 * t), .022) for t in np.linspace(0, 1, 6)])
    mouth = lambda p: S.capsule(p, (-.2, .96, 0), (-.27, .98, 0), .018)
    return ("direct", [Part(body, c["body"], **METAL), Part(keys, IVORY, spec=.7, rough=.2), Part(mouth, BLACK, **GLOSS)], .75)


def k_bagpipe(P, c):
    bag = lambda p: S.ellipsoid(p, V(0, .35, 0), V(.32, .24, .17))
    def drones(p):
        d = 1e9
        for (x0, x1, ln) in ((-.1, -.35, .62), (0, -.18, .66), (.1, .0, .7)):
            d = np.minimum(d, S.capsule(p, (x0, .5, .05), (x1, .5 + ln * .7, .05), .022))
        return d
    tips = lambda p: np.minimum.reduce([S.cylinder(p, V(x, .5 + ln * .7, .05), .04, .03, .01) for x, ln in ((-.35, .62), (-.18, .66), (.0, .7))])
    chanter = lambda p: lathe_axis(p, (.2, .25, -.05), (.32, .0, -.08), [(0, 0), (.025, 0), (.035, .9), (.05, 1.0), (0, 1.0)])
    blow = lambda p: S.capsule(p, (.15, .55, -.05), (.32, .78, -.08), .016)
    return ("direct", [Part(bag, c["body"], spec=.2, rough=.8, pat=("checker", (30, 60, 40), 1.6)), Part(drones, DARKWOOD, **WOODM),
                       Part(tips, IVORY, spec=.6, rough=.3), Part(chanter, DARKWOOD, **WOODM), Part(blow, DARKWOOD, **WOODM)], 1.0)


def k_harp(P, c):
    def frame(p):
        x, y = p[:, 0], p[:, 1]
        col = S.capsule(p, (-.3, .02, 0), (-.32, .95, 0), .035)
        # curved neck from the pillar top to the soundbox top
        neck = S.capsule(p, (-.32, .95, 0), (0.0, .85, 0), .035)
        neck = np.minimum(neck, S.capsule(p, (0.0, .85, 0), (.3, .9, 0), .035))
        box = lathe_axis(p, (-.25, .02, 0), (.3, .9, 0), [(0, 0), (.04, 0), (.09, .25), (.07, 1.0), (0, 1.0)])
        base = S.rbox(p, V(-.1, .03, 0), (.25, .03, .08), .02)
        return np.minimum.reduce([col, neck, box, base])
    def strings(p):
        x = p[:, 0]
        k = np.clip(np.round((x + .26) / .045), 0, 11)
        xs = -.26 + k * .045
        # each string runs from the soundbox line up to the neck line
        ybot = .02 + (xs + .25) / .55 * .88
        ytop = np.where(xs < 0, .95 - (xs + .32) / .32 * .1, .85 + xs / .3 * .05) - .03
        d = np.sqrt((x - xs) ** 2 + p[:, 2] ** 2) - .004
        return np.maximum(d, np.maximum(ybot - p[:, 1], p[:, 1] - ytop))
    return ("direct", [Part(frame, c["body"], **WOODM), Part(strings, (240, 230, 200), spec=.8, rough=.2)], .75)


def k_lyre(P, c):
    def frame(p):
        x, y = p[:, 0], p[:, 1]
        base = S.ellipsoid(p, V(0, .18, 0), V(.28, .18, .08))
        arms = np.minimum(S.capsule(p, (-.2, .25, 0), (-.3, .95, 0), .035), S.capsule(p, (.2, .25, 0), (.3, .95, 0), .035))
        bar = S.capsule(p, (-.34, .88, 0), (.34, .88, 0), .03)
        return np.minimum.reduce([base, arms, bar])
    def strings(p):
        k = np.clip(np.round((p[:, 0] + .15) / .05), 0, 6)
        xs = -.15 + k * .05
        return np.maximum(np.sqrt((p[:, 0] - xs) ** 2 + (p[:, 2] + .06) ** 2) - .004, np.maximum(.2 - p[:, 1], p[:, 1] - .88))
    return ("direct", [Part(frame, c["body"], **WOODM), Part(strings, (240, 230, 200), spec=.8, rough=.2)], .75)


def k_drum(P, c):
    st = P.drum
    if st == "bass":       # stands on its side, a head facing the camera
        R = .48
        shell = lambda p: S.cylinder(p[:, [0, 2, 1]], V(0, 0, .5), R, .2, .02)
        head = lambda p: S.cylinder(p[:, [0, 2, 1]], V(0, -.2, .5), R * .94, .012)
        rims = lambda p: np.minimum(S.torus(p[:, [0, 2, 1]], V(0, -.2, .5), R * .96, .025), S.torus(p[:, [0, 2, 1]], V(0, .2, .5), R * .96, .025))
        legs = lambda p: np.minimum(S.capsule(p, (-.3, .2, -.1), (-.42, .0, -.15), .015), S.capsule(p, (.3, .2, -.1), (.42, .0, -.15), .015))
        return ("direct", [Part(shell, c["body"], **GLOSS), Part(head, HEAD, spec=.2, rough=.6), Part(rims, SILVER, **METAL),
                           Part(legs, SILVER, **METAL)], 1.0)
    if st == "kettle":
        bowl = lambda p: S.lathe(p, [(.06, .3), (.25, .34), (.42, .5), (.48, .7), (.5, .78), (0, .78)])
        head = lambda p: S.cylinder(p, V(0, .785, 0), .47, .012)
        rim = lambda p: S.torus(p, V(0, .78, 0), .5, .02)
        legs = lambda p: np.minimum.reduce([S.capsule(p, (.35 * math.cos(a), .45, .35 * math.sin(a)), (.42 * math.cos(a), .0, .42 * math.sin(a)), .02) for a in (.5, 2.6, 4.7)])
        return ("direct", [Part(bowl, c["body"], **METAL), Part(head, HEAD, spec=.2, rough=.6), Part(rim, SILVER, **METAL), Part(legs, SILVER, **METAL)], 1.0)
    if st == "conga":
        prof = [(.2, 0), (.24, .1), (.3, .45), (.26, .85), (.24, 1.0)]
        shell = lambda p: S.lathe(p, prof)
        head = lambda p: S.cylinder(p, V(0, 1.0, 0), .25, .012)
        bands = lambda p: np.maximum(S.lathe(p, prof) - .008, np.minimum(np.abs(p[:, 1] - .93), np.abs(p[:, 1] - .12)) - .02)
        return ("direct", [Part(shell, c["body"], **WOODM), Part(head, HEAD, spec=.2, rough=.6), Part(bands, SILVER, **METAL)], .55)
    if st == "bongo":
        d1 = lambda p: np.minimum(S.lathe(p - V(-.27, 0, 0), [(.18, 0), (.24, .9)]), S.lathe(p - V(.27, 0, 0), [(.15, 0), (.2, .8)]))
        heads = lambda p: np.minimum(S.cylinder(p, V(-.27, .9, 0), .245, .015), S.cylinder(p, V(.27, .8, 0), .205, .015))
        bridge = lambda p: S.rbox(p, V(0, .55, 0), (.1, .06, .05), .02)
        return ("direct", [Part(d1, c["body"], **WOODM), Part(heads, HEAD, spec=.2, rough=.6), Part(bridge, SILVER, **METAL)], 1.05)
    if st == "tambourine":
        R = .48
        hoop = lambda p: np.maximum(S.cylinder(p[:, [0, 2, 1]], V(0, 0, .5), R, .07, .01), -S.cylinder(p[:, [0, 2, 1]], V(0, 0, .5), R - .03, .2))
        head = lambda p: S.cylinder(p[:, [0, 2, 1]], V(0, -.06, .5), R - .02, .006)
        def jingles(p):
            d = 1e9
            for i in range(8):
                a = 2 * math.pi * i / 8 + .2
                d = np.minimum(d, S.cylinder(p[:, [0, 2, 1]], V(R * math.cos(a), -.0, .5 + R * math.sin(a)), .06, .03, .01))
            return d
        return ("direct", [Part(hoop, c["body"], **WOODM), Part(head, HEAD, spec=.2, rough=.6), Part(jingles, SILVER, **METAL)], 1.0)
    # snare / tom / generic drum: upright cylinder
    R, H = .5, P.drum_h
    shell = lambda p: S.cylinder(p, V(0, H / 2 + .02, 0), R, H / 2, .02)
    head = lambda p: S.cylinder(p, V(0, H + .03, 0), R * .97, .012)
    rims = lambda p: np.minimum(S.torus(p, V(0, H + .02, 0), R * .99, .025), S.torus(p, V(0, .04, 0), R * .99, .025))
    def lugs(p):
        a = np.arctan2(p[:, 2], p[:, 0])
        k = np.round(a / (math.pi / 5)) * (math.pi / 5)
        q = np.stack([p[:, 0] - (R + .01) * np.cos(k), p[:, 1] - (H / 2 + .02), p[:, 2] - (R + .01) * np.sin(k)], -1)
        return S.rbox(q, V(0, 0, 0), (.025, H * .3, .025), .012)
    sticks = lambda p: np.minimum(S.capsule(p, (-.1, H + .06, -.25), (.45, H + .2, -.05), .018), S.capsule(p, (.1, H + .06, -.28), (-.42, H + .22, -.1), .018))
    parts = [Part(shell, c["body"], **GLOSS), Part(head, HEAD, spec=.2, rough=.6), Part(rims, SILVER, **METAL), Part(lugs, SILVER, **METAL)]
    if P.sticks:
        parts.append(Part(sticks, (225, 190, 140), **WOODM))
    return ("direct", parts, 1.05)


def k_cymbal(P, c):
    disc = lambda p: S.lathe(p - V(0, .78, 0), [(0, -.0), (.45, -.0), (.45, .01), (.08, .05), (.06, .08), (0, .08)])
    stand = lambda p: np.minimum.reduce([S.capsule(p, (0, .0 + .25, 0), (0, .78, 0), .018)] +
                                        [S.capsule(p, (0, .25, 0), (.28 * math.cos(a), 0, .28 * math.sin(a)), .015) for a in (.6, 2.7, 4.8)])
    return ("direct", [Part(disc, c["body"], **METAL), Part(stand, (60, 62, 68), **METAL)], 1.0)


def k_gong(P, c):
    disc = lambda p: np.minimum(S.cylinder(p[:, [0, 2, 1]], V(0, 0, .52), .34, .015, .01), S.sphere(p, V(0, .52, -.0), .07))
    rim = lambda p: S.torus(p[:, [0, 2, 1]], V(0, 0, .52), .34, .025)
    frame = lambda p: np.minimum.reduce([S.rbox(p, V(-.45, .48, 0), (.035, .48, .035), .01), S.rbox(p, V(.45, .48, 0), (.035, .48, .035), .01),
                                         S.rbox(p, V(0, .95, 0), (.52, .035, .04), .01), S.rbox(p, V(-.45, .02, 0), (.04, .02, .15), .01),
                                         S.rbox(p, V(.45, .02, 0), (.04, .02, .15), .01)])
    cords = lambda p: np.minimum(S.capsule(p, (-.2, .82, 0), (-.25, .95, 0), .006), S.capsule(p, (.2, .82, 0), (.25, .95, 0), .006))
    return ("direct", [Part(disc, c["body"], **METAL), Part(rim, darker(c["body"], .7), **METAL), Part(frame, (120, 40, 30), **WOODM),
                       Part(cords, (200, 40, 40), spec=.2, rough=.7)], 1.1)


def k_bars(P, c):
    n = int(P.bars)
    W = 1.0
    tilt = .55

    def tl(p):
        # rule: the bars are tipped toward the camera so their row reads from a low viewpoint
        q = p - V(0, .45, 0)
        cs, sn = math.cos(tilt), math.sin(tilt)
        return np.stack([q[:, 0], q[:, 1] * cs - q[:, 2] * sn, q[:, 1] * sn + q[:, 2] * cs], -1)
    def bars(p):
        q = tl(p)
        x = q[:, 0]
        k = np.clip(np.round((x + W / 2) / (W / n) - .5), 0, n - 1)
        xc = -W / 2 + (k + .5) * W / n
        ln = .38 - .2 * k / n
        u = np.stack([np.abs(x - xc) - W / n * .4 + .008, np.abs(q[:, 1] - .03) - .02 + .008, np.abs(q[:, 2]) - ln + .008], -1)
        return S.length(np.maximum(u, 0)) + np.minimum(u.max(-1), 0) - .008
    def frame(p):
        q = tl(p)
        rails = np.minimum(S.rbox(q, V(0, 0, -.25), (W / 2 + .03, .02, .025), .01), S.rbox(q, V(0, 0, .3), (W / 2 + .03, .02, .025), .01))
        return rails
    legs = lambda p: np.minimum.reduce([S.capsule(p, (x, .4, z), (x, 0, z), .02) for x in (-.45, .45) for z in (-.1, .12)]) if P.legs else 1e9 + 0 * p[:, 0]
    mallets = lambda p: np.minimum(S.capsule(p, (-.1, .6, -.3), (.3, .75, -.2), .012), S.capsule(p, (.1, .6, -.32), (-.3, .78, -.2), .012))
    heads = lambda p: np.minimum(S.sphere(p, V(-.1, .6, -.3), .035), S.sphere(p, V(.1, .6, -.32), .035))
    parts = [Part(bars, c["body"], **(WOODM if c["body"] != SILVER else METAL)), Part(frame, DARKWOOD, **WOODM),
             Part(mallets, (225, 190, 140), **WOODM), Part(heads, (200, 50, 50), spec=.5, rough=.4)]
    if P.legs:
        parts.append(Part(legs, DARKWOOD, **WOODM))
    return ("direct", parts, 1.15)


def k_triangle(P, c):
    pts = [(-.42, .1), (.42, .1), (0, .86)]
    def tri(p):
        d = S.capsule(p, (-.4, .1, 0), (.42, .1, 0), .022)
        d = np.minimum(d, S.capsule(p, (.42, .1, 0), (.03, .82, 0), .022))
        d = np.minimum(d, S.capsule(p, (-.42, .12, 0), (-.05, .78, 0), .022))
        return d
    string = lambda p: S.capsule(p, (0, .84, 0), (0, 1.0, 0), .008)
    beater = lambda p: S.capsule(p, (.2, .3, -.15), (.55, .7, -.1), .015)
    return ("direct", [Part(tri, c["body"], **METAL), Part(string, (200, 40, 40), spec=.2, rough=.7), Part(beater, SILVER, **METAL)], 1.1)


def k_maracas(P, c):
    m = lambda p: np.minimum(S.ellipsoid(p, V(-.2, .72, 0), V(.2, .24, .2)), S.ellipsoid(p, V(.22, .62, -.05), V(.2, .24, .2)))
    h = lambda p: np.minimum(S.capsule(p, (-.2, .5, 0), (-.28, .02, 0), .04), S.capsule(p, (.22, .4, -.05), (.32, .02, -.05), .04))
    return ("direct", [Part(m, c["body"], spec=.7, rough=.2, pat=("bands", (240, 200, 40), 1.2)), Part(h, (200, 150, 90), **WOODM)], .95)


def k_harmonica(P, c):
    body = lambda p: S.rbox(p, V(0, .5, 0), (.5, .2, .12), .03)
    combs = lambda p: np.maximum(S.rbox(p, V(0, .5, -.12), (.47, .06, .02), .01), -(np.abs(((p[:, 0] + .5) % .1) - .05) - .03))
    return ("direct", [Part(body, c["body"], **METAL), Part(combs, (30, 30, 34), spec=.4, rough=.4)], 2.4)


def _keyboard(p, x0, x1, y, z0, z1, kw):
    """white keys + black keys of a keyboard spanning x0..x1 with its front edge at z0 (camera side)"""
    q = p
    slab_ = S.rbox(q, V((x0 + x1) / 2, y, (z0 + z1) / 2), ((x1 - x0) / 2, .02, (z1 - z0) / 2), .006)
    gap, blk = keys_sdf(q[:, 0] - x0, kw)
    white = np.maximum(slab_, -np.maximum(gap * 1.0, -(q[:, 1] - y - .012)))
    black = np.maximum(S.rbox(q, V((x0 + x1) / 2, y + .025, z0 + (z1 - z0) * .62), ((x1 - x0) / 2 - .01, .02, (z1 - z0) * .38), .005), blk)
    return white, black


def k_piano(P, c):
    """grand piano seen from the keyboard side: case, raised lid, three legs"""
    def case(p):
        x, z = p[:, 0], p[:, 2]
        # rule: a grand's top view: straight bass side, curved treble wing narrowing toward the tail
        outline = S.polygon2d(x, z, [(-.75, -.32), (.75, -.32), (.75, .05), (.45, .3)] + [(.45 - .5 * t, .3 + .45 * math.sin(t * 1.4)) for t in np.linspace(.1, 1, 5)] + [(-.75, .85)])
        return slab(outline, p[:, 1], .58, .13, .02)
    def lid(p):
        # lid hinged on the bass side, propped open
        q = p - V(-.75, .72, 0)
        a = .6
        cs, sn = math.cos(a), math.sin(a)
        u = np.stack([q[:, 0] * cs + q[:, 1] * sn, -q[:, 0] * sn + q[:, 1] * cs, q[:, 2]], -1)
        outline = S.polygon2d(u[:, 0], u[:, 2], [(0, -.3), (1.45, -.3), (1.45, .05), (1.15, .3), (.5, .8), (0, .85)])
        return slab(outline, u[:, 1], 0, .012, .006) * .9
    legs = lambda p: np.minimum.reduce([S.rbox(p, V(x, .23, z), (.04, .23, .04), .015) for x, z in ((-.68, -.25), (.68, -.25), (-.5, .7))])
    keys = lambda p: _keyboard(p, -.6, .6, .5, -.5, -.3, .045)
    return ("direct", [Part(case, c["body"], **GLOSS), Part(lid, c["body"], **GLOSS), Part(legs, c["body"], **GLOSS),
                       Part(lambda p: keys(p)[0], IVORY, spec=.6, rough=.2), Part(lambda p: keys(p)[1], BLACK, **GLOSS)], 1.55)


def k_upright(P, c):
    pipes = P.pipes
    H = .62 if pipes else .95
    def case(p):
        d = S.rbox(p, V(0, H / 2, .05), (.6, H / 2, .2), .02)
        d = np.maximum(d, -S.rbox(p, V(0, .5, -.25), (.56, .12, .2), .01))     # keyboard recess
        return d
    keys = lambda p: _keyboard(p, -.53, .53, .43, -.28, -.1, .04)
    shelf = lambda p: S.rbox(p, V(0, .41, -.18), (.58, .02, .12), .01)
    legs = lambda p: np.minimum(S.rbox(p, V(-.55, .2, -.25), (.03, .2, .03), .01), S.rbox(p, V(.55, .2, -.25), (.03, .2, .03), .01))
    parts = [Part(case, c["body"], **(GLOSS if not pipes else WOODM)), Part(shelf, c["body"], **(GLOSS if not pipes else WOODM)),
             Part(lambda p: keys(p)[0], IVORY, spec=.6, rough=.2), Part(lambda p: keys(p)[1], BLACK, **GLOSS), Part(legs, c["body"], **GLOSS)]
    if pipes:
        def pipe_fn(p):
            x = p[:, 0]
            k = np.clip(np.round((x + .54) / .09), 0, 12)
            xc = -.54 + k * .09
            top = H + .1 + .28 * (1 - np.abs(xc) / .6) ** 1.5
            d = np.sqrt((x - xc) ** 2 + (p[:, 2] - .05) ** 2) - .035
            return np.maximum(d, np.maximum(H - p[:, 1], p[:, 1] - top))
        parts.append(Part(pipe_fn, SILVER, **METAL))
    return ("direct", parts, 1.2 if not pipes else 1.15)


def k_accordion(P, c):
    def bellows(p):
        x = p[:, 0]
        # rule: pleated bellows = a box whose depth zig-zags along x
        pleat = .03 * np.abs(((x * 14) % 1) - .5) * 2
        return S.rbox(p, V(0, .5, 0), (.32, .4 - pleat, .22 - pleat), .02) * .8
    ends = lambda p: np.minimum(S.rbox(p, V(-.42, .5, 0), (.1, .45, .25), .03), S.rbox(p, V(.42, .5, 0), (.1, .45, .25), .03))
    def keys(p):
        q = p - V(.42, 0, 0)
        board = S.rbox(q, V(0, .5, -.26), (.07, .4, .02), .01)
        gap = np.abs(((p[:, 1] - .1) * 12.5 % 1) - .5) * .08 - .036
        return np.maximum(board, -gap), np.maximum(S.rbox(q, V(.03, .5, -.29), (.03, .38, .02), .006), np.abs(((p[:, 1] - .1) * 12.5 % 1) - .5) * .08 - .018)
    buttons = lambda p: np.maximum(S.rbox(p, V(-.42, .5, -.26), (.07, .35, .015), .01), (np.abs(((p[:, 1]) * 14) % 1 - .5) + np.abs(((p[:, 0]) * 20) % 1 - .5)) * .07 - .03)
    return ("direct", [Part(bellows, (240, 235, 225), spec=.3, rough=.6, pat=("stripes", (30, 30, 30), 2.0)), Part(ends, c["body"], **GLOSS),
                       Part(lambda p: keys(p)[0], IVORY, spec=.6, rough=.2), Part(lambda p: keys(p)[1], BLACK, **GLOSS),
                       Part(buttons, IVORY, spec=.6, rough=.2)], 1.1)


def k_keyboard(P, c):
    body = lambda p: S.rbox(p, V(0, .25, 0), (.75, .1, .25), .04)
    keys = lambda p: _keyboard(p, -.66, .66, .35, -.24, .05, .045)
    stand = lambda p: np.minimum(S.capsule(p, (-.5, .15, 0), (-.5, 0, 0), .02), S.capsule(p, (.5, .15, 0), (.5, 0, 0), .02))
    panel = lambda p: S.rbox(p, V(0, .36, .16), (.6, .01, .06), .01)
    return ("direct", [Part(body, c["body"], **GLOSS), Part(lambda p: keys(p)[0], IVORY, spec=.6, rough=.2),
                       Part(lambda p: keys(p)[1], BLACK, **GLOSS), Part(panel, (60, 200, 255), emit=.4, spec=.8, rough=.1)], 3.0)


KINDS = dict(lute=k_lute, trumpet=k_trumpet, trombone=k_trombone, woodwind=k_woodwind, horn=k_horn, tuba=k_tuba, sax=k_sax,
             bagpipe=k_bagpipe, harp=k_harp, lyre=k_lyre, drum=k_drum, cymbal=k_cymbal, gong=k_gong, bars=k_bars,
             triangle=k_triangle, maracas=k_maracas, harmonica=k_harmonica, piano=k_piano, upright=k_upright,
             accordion=k_accordion, keyboard=k_keyboard)


def _cols(P, col):
    body = tuple(col) if col is not None else (180, 110, 60)
    return dict(body=body, top=tuple(P.top_col) if P.top_col else body, neck=tuple(P.neck_col) if P.neck_col else darker(body, .8),
                headc=tuple(P.head_col) if P.head_col else darker(body, .8), pegs=tuple(P.peg_col) if P.peg_col else EBONY,
                bridge=tuple(P.bridge_col) if P.bridge_col else EBONY, keys=tuple(P.key_col) if P.key_col else SILVER)


def _build(P, col):
    r = KINDS.get(P.kind, k_lute)(P, _cols(P, col))
    if r[0] == "frame":
        _, heads, (ylo, yhi), x0 = r
        fit = fit_box(P.ang, P.flip, .25 if P.ang < 60 else .1, ylo, yhi, x0=x0)
        return wrap_parts(heads, fit), fit[5]
    return r[1], r[2]


def _aspect(P):
    return max(.2, _build(P, None)[1])


@family("instrument", aspect=_aspect, kind="lute", ang=78, flip=0, body="eight", body_len=.5, body_w=.17, depth=.05,
        neck_w=.025, head="plain", strings=6, hole="round", endpin=0, top_col=None, neck_col=None, head_col=None,
        peg_col=None, bridge_col=None, key_col=None, bell=.1, valves=3, tube=.025, nkeys=8, reed=0, bands=0,
        drum="snare", drum_h=.5, sticks=1, bars=12, legs=0, pipes=0)
def f_instrument(P, col, inst=None):
    """kind picks the construction (see module doc). lute: body (eight / violin / pear / round / tri), body_len,
    body_w, depth, neck_w, head (plain / scroll / bent), strings, hole (round / f / none), endpin. brass: bell radius,
    valves. woodwind: tube radius, bell, keys, reed, bands. drum: drum (snare / bass / conga / bongo / tambourine /
    kettle), drum_h, sticks. bars: count, legs. upright: pipes (organ). ang / flip pose elongated kinds."""
    return _build(P, col)[0]


# ---------------- taxonomy ----------------
def I(*keys, **kw):
    kw.setdefault("family", "instrument")
    kw.setdefault("animal", False)
    taxon(*keys, **kw)


I("musical_instrument.n.01", "instrument", kind="lute", height=1.0, setting="room", color=(185, 110, 55), top_col=SPRUCE)
# strings
I("stringed_instrument.n.01", "chordophone.n.01", kind="lute", body="eight", color=(170, 95, 45), top_col=SPRUCE, height=1.0)
I("guitar.n.01", "acoustic_guitar.n.01", "electric_guitar.n.01", "uke.n.01", "twelve-string", body="eight", strings=6, top_col=SPRUCE,
  color=(150, 80, 35), head_col=(60, 35, 20), height=1.0)
I("electric_guitar.n.01", "bass_guitar.n.01", "bass_guitar", body="eight", body_w=.14, depth=.03, hole="none", color=(200, 30, 40),
  top_col=None, neck_col=(220, 180, 120), head_col=(220, 180, 120))
I("uke.n.01", "ukulele", body_len=.55, body_w=.15, strings=4, height=.55)
I("bowed_stringed_instrument.n.01", "violin.n.01", "viola.n.03", "fiddle", body="violin", body_len=.58, body_w=.14, depth=.03, neck_w=.02,
  head="scroll", strings=4, hole="f", ang=35, color=(165, 70, 25), top_col=None, peg_col=EBONY, bridge_col=(225, 195, 140), height=.3,
  setting="table")
I("cello.n.01", "viola_da_gamba.n.01", body_len=.58, body_w=.16, depth=.05, ang=84, endpin=1, height=1.25, setting="room")
I("bass_fiddle.n.01", "bass_fiddle", body_len=.56, body_w=.17, depth=.06, ang=86, endpin=1, height=1.8, setting="room")
I("lute.n.02", "mandolin.n.01", "oud", "bouzouki", "theorbo.n.01", body="pear", body_len=.6, body_w=.19, depth=.04, head="bent",
  strings=8, hole="round", ang=55, color=(160, 85, 40), top_col=SPRUCE, height=.8)
I("mandolin.n.01", body_len=.55, body_w=.2, strings=8, height=.6, head="plain")
I("banjo.n.01", body="round", body_w=.2, depth=.04, strings=5, hole="none", head="plain", color=(150, 100, 60), top_col=HEAD, height=.95)
I("balalaika.n.01", body="tri", body_len=.42, body_w=.18, strings=3, hole="round", color=(170, 90, 40), top_col=SPRUCE, height=.7)
I("sitar.n.01", "veena", "tambura", body="pear", body_len=.38, body_w=.2, depth=.08, neck_w=.035, strings=6, hole="none", ang=60,
  color=(140, 75, 35), top_col=(215, 170, 100), height=1.2)
I("harp.n.01", "aeolian_harp.n.01", kind="harp", color=(175, 110, 50), height=1.7, setting="room")
I("lyre.n.01", "cithara.n.01", "kithara", "psaltery.n.01", kind="lyre", color=(185, 130, 60), height=.6, setting="table")
I("zither.n.01", "dulcimer.n.01", "dulcimer.n.02", "koto", kind="lute", body="tri", body_len=.85, body_w=.22, strings=8, ang=10, height=.15,
  setting="table")
# wind
I("wind_instrument.n.01", "woodwind.n.01", kind="woodwind", tube=.028, bell=.06, nkeys=8, reed=1, color=(30, 30, 34), key_col=SILVER,
  ang=55, height=.5, setting="room")
I("clarinet.n.01", "bass_clarinet.n.01", "single-reed_instrument.n.01", "beating-reed_instrument.n.01", tube=.028, bell=.07, nkeys=8, reed=1,
  bands=1, color=(30, 30, 34), ang=60, height=.55)
I("oboe.n.01", "english_horn.n.01", "double-reed_instrument.n.01", "shawm.n.01", tube=.024, bell=.05, nkeys=10, reed=1, color=(35, 25, 25),
  ang=60, height=.55)
I("bassoon.n.01", "contrabassoon.n.01", tube=.05, bell=.06, nkeys=6, reed=1, color=(130, 55, 30), ang=82, height=1.3)
I("flute.n.01", "transverse_flute", "piccolo.n.01", "fife.n.01", "pipe.n.04", tube=.022, bell=.022, nkeys=10, reed=0, color=SILVER,
  key_col=(220, 222, 230), ang=12, height=.15, setting="table")
I("fipple_flute.n.01", "fipple_flute.n.01", "flageolet.n.02", "pennywhistle.n.01", "ocarina.n.01", "tin_whistle", tube=.035, bell=.05, nkeys=7,
  reed=0, color=(205, 160, 105), key_col=(50, 35, 25), ang=60, height=.35, setting="table")
I("panpipe.n.01", "pan_pipe", kind="woodwind", tube=.08, bell=.08, nkeys=0, ang=80, color=(200, 165, 100), height=.25)
I("brass.n.02", "brass_instrument", kind="trumpet", bell=.11, valves=3, color=BRASS, ang=8, height=.18, setting="table")
I("cornet.n.01", "cornet.n.01", "flugelhorn.n.01", "bugle.n.01", "post_horn.n.01", "clarion.n.01", kind="trumpet", bell=.11, valves=3, ang=8)
I("bugle.n.01", "post_horn.n.01", "clarion.n.01", "hunting_horn", valves=0)
I("horn.n.01", "french_horn.n.01", "mellophone.n.01", "alto_horn.n.01", "tenor_horn", kind="horn", color=BRASS, height=.4, setting="table")
I("horn.n.01", kind="trumpet", valves=0, bell=.14, ang=10, height=.2)
I("bass_horn.n.01", "tuba", "bass_horn.n.01", "helicon.n.01", "euphonium.n.01", "baritone.n.03", kind="tuba", color=BRASS, height=.9,
  setting="room")
I("trombone.n.01", "sackbut.n.01", "slide_trombone", kind="trombone", bell=.1, color=BRASS, ang=6, height=.25, setting="table")
I("sax.n.02", "saxophone", "alto_saxophone", "tenor_saxophone", kind="sax", color=BRASS, height=.7, setting="room")
I("bagpipe.n.01", "bagpipes", kind="bagpipe", color=(170, 35, 40), height=.9, setting="room")
I("harmonica.n.01", "mouth_organ", "kazoo.n.01", kind="harmonica", color=SILVER, height=.03, setting="table")
I("whistle.n.04", "whistle.n.03", kind="woodwind", tube=.06, bell=.06, nkeys=0, reed=0, color=SILVER, ang=10, height=.04, setting="table")
# percussion
I("percussion_instrument.n.01", "drum.n.01", "membranophone", kind="drum", drum="snare", drum_h=.45, color=(185, 30, 40), height=.4,
  setting="room")
I("snare_drum.n.01", "side_drum", "tenor_drum.n.01", "tabor.n.01", "tom_tom", drum="snare", drum_h=.45)
I("bass_drum.n.01", "gran_casa", drum="bass", height=.6, color=(30, 60, 150))
I("kettle.n.04", "timpani", "tympan", drum="kettle", color=(200, 120, 60), height=.9)
I("conga_drum", "tabla", "djembe", "tom_tom", drum="conga", color=(160, 90, 45), height=.8)
I("bongo.n.01", "bongo_drum", drum="bongo", color=(170, 105, 55), height=.25, setting="table")
I("tambourine.n.01", "timbrel", drum="tambourine", color=(190, 130, 70), height=.25, setting="table")
I("steel_drum.n.01", "steelpan", drum="kettle", color=SILVER, height=.9)
I("cymbal.n.01", "high-hat_cymbal.n.01", "hi-hat", kind="cymbal", color=(215, 175, 70), height=.9, setting="room")
I("gong.n.01", "gong.n.01", "tamtam", kind="gong", color=(200, 150, 60), height=1.2, setting="room")
I("marimba.n.01", "marimba.n.01", "vibraphone.n.01", "glockenspiel.n.01", "celesta.n.01", "metallophone", "gamelan.n.01", kind="bars",
  bars=12, color=(170, 100, 55), height=.4, setting="room")
I("marimba.n.01", "vibraphone.n.01", legs=1, height=.9)
I("glockenspiel.n.01", "vibraphone.n.01", "metallophone", color=SILVER)
I("triangle.n.05", kind="triangle", color=SILVER, height=.25, setting="table")
I("maraca.n.01", "maracas", "rattle.n.02", "shaker", kind="maracas", color=(200, 50, 40), height=.25, setting="table")
I("chime.n.01", "tubular_bell", "glockenspiel", kind="bars", color=SILVER)
I("bones.n.01", "bones.n.01", "spoons", kind="maracas", color=(120, 60, 30), height=.08)
# keyboards
I("keyboard_instrument.n.01", "clavier.n.02", "piano.n.01", "grand_piano.n.01", "baby_grand.n.01", "concert_grand.n.01", "harpsichord.n.01",
  "spinet.n.02", "clavichord.n.01", "virginal.n.01", kind="piano", color=(22, 22, 26), height=1.0, setting="room")
I("harpsichord.n.01", "spinet.n.02", "clavichord.n.01", "virginal.n.01", color=(150, 90, 50))
I("upright.n.02", "spinet.n.01", "upright_piano", "mechanical_piano.n.01", "mechanical_piano.n.01", "honky-tonk_piano", "celesta.n.01", kind="upright", color=(30, 22, 20),
  height=1.3)
I("organ.n.05", "organ.n.05", "harmonium.n.01", "harmonium.n.01", "electric_organ.n.01", "electric_organ.n.01", "calliope.n.02",
  "barrel_organ.n.01", "pipe_organ", kind="upright", pipes=1, color=(120, 70, 40), height=2.2)
I("organ", kind="upright", pipes=1, color=(120, 70, 40), height=2.2)
I("accordion.n.01", "concertina.n.02", "squeezebox", "piano_accordion", kind="accordion", color=(180, 30, 40), height=.45,
  setting="room")
I("synthesizer.n.02", "electronic_instrument.n.01", "electric_piano", "synth", "electronic_keyboard", "moog", kind="keyboard",
  color=(40, 40, 44), height=.15, setting="room")
# words whose top WordNet sense is not the instrument: pin the instrument sense
from . import TAXA as _TAXA
for _w, _s in (("organ", "organ.n.05"), ("triangle", "triangle.n.05"), ("viola", "viola.n.03"), 
               ("recorder", "fipple_flute.n.01"), 
               ("cymbals", "cymbal.n.01"), ("drum", "drum.n.01"), ("harp", "harp.n.01"), ("flute", "flute.n.01")):
    _TAXA.setdefault(_w, {})["synset"] = _s
