"""Vehicles and street furniture for pydraw3d (SDF models). Vehicles face +x; the viewer sees the -z side most."""
import numpy as np
from .models import model, Part, V, darker
from . import sdf as S

TYRE = (28, 28, 30)
HUB = (196, 198, 204)
GLASS = (52, 70, 90)
CHROME = (215, 218, 224)


# ---------------- helpers ----------------
def zcyl(p, x, y, z, r, h, rr=0.0):
    """cylinder with its axis along z, centred (x, y, z), radius r, half-length h"""
    return S.cylinder(p[:, [0, 2, 1]], V(x, z, y), r, h, rr)


def xcyl(p, x, y, z, r, h, rr=0.0):
    """cylinder with its axis along x"""
    return S.cylinder(p[:, [1, 0, 2]], V(y, x, z), r, h, rr)


def ztorus(p, x, y, z, R, r):
    """ring lying in the x-y plane (axis along z)"""
    return S.torus(p[:, [0, 2, 1]], V(x, z, y), R, r)


def extrude(d2, pz, h):
    w = np.stack([d2, np.abs(pz) - h], -1)
    return np.minimum(w.max(-1), 0) + S.length(np.maximum(w, 0))


def tri2(px, py, a, b, c):
    """2D signed distance to triangle abc (iq)"""
    P = np.stack([px, py], -1)
    a, b, c = (np.asarray(v, float) for v in (a, b, c))
    e0, e1, e2 = b - a, c - b, a - c
    v0, v1, v2 = P - a, P - b, P - c
    def seg(v, e):
        h = np.clip((v @ e) / (e @ e), 0, 1)
        return v - h[:, None] * e
    pq0, pq1, pq2 = seg(v0, e0), seg(v1, e1), seg(v2, e2)
    s = np.sign(e0[0] * e2[1] - e0[1] * e2[0])
    def dd(pq, v, e):
        return np.stack([(pq * pq).sum(-1), s * (v[:, 0] * e[1] - v[:, 1] * e[0])], -1)
    d0, d1, d2 = dd(pq0, v0, e0), dd(pq1, v1, e1), dd(pq2, v2, e2)
    d = np.minimum(np.minimum(d0, d1), d2)
    return -np.sqrt(d[:, 0]) * np.sign(d[:, 1])


def octagon2(px, py, r):
    """2D regular octagon with apothem r, flat top (iq)"""
    k = np.array([-0.9238795325, 0.3826834323, 0.4142135623])
    q = np.stack([np.abs(px), np.abs(py)], -1)
    q = q - 2 * np.minimum(q @ k[:2], 0)[:, None] * k[:2]
    k2 = np.array([-k[0], k[1]])
    q = q - 2 * np.minimum(q @ k2, 0)[:, None] * k2
    q = q - np.stack([np.clip(q[:, 0], -k[2] * r, k[2] * r), np.full(len(q), r)], -1)
    return S.length(q) * np.sign(q[:, 1])


def wheels(pos, R, w, tyre=TYRE, hub=HUB, hub_k=.55, spokes=0):
    """car-style wheels at [(x, z)], radius R (centre at y=R), half-width w: a dark rounded tyre and a lighter hub disc
    that sits slightly proud of the tyre face (so it reads as a wheel from the side)"""
    def tyre_fn(p):
        return np.minimum.reduce([zcyl(p, x, R, z, R, w, w * .7) for x, z in pos])

    def hub_fn(p):
        d = np.minimum.reduce([zcyl(p, x, R, z, R * hub_k, w + .012, .01) for x, z in pos])
        return np.minimum(d, np.minimum.reduce([zcyl(p, x, R, z, R * .18, w + .03, .01) for x, z in pos]))
    return [Part(tyre_fn, tyre, spec=.15, rough=.75), Part(hub_fn, hub, spec=.9, rough=.2)]


def fold_z(p):
    """mirror the -z (front) half onto +z, so a sign/signal still shows its face when the layout turns it around"""
    q = p.copy()
    q[:, 2] = -np.abs(p[:, 2])
    return q


def shrink(parts, s):
    """scale a whole model about its base centre. Long side-view vehicles are turned ~30 degrees toward the camera, so
    their near end swings out of the layout box (and the frame); a slightly smaller body keeps it in view."""
    for pt in parts:
        pt.fn = (lambda f: (lambda p: f(p / s) * s))(pt.fn)
        pt.k *= s
    return parts


def shrunk(s):
    def deco(fn):
        return lambda col, inst=None: shrink(fn(col, inst), s)
    return deco


def lights(pts, r, col=(255, 248, 215)):
    return Part(lambda p: np.minimum.reduce([S.sphere(p, V(*c), r) for c in pts]), col, spec=1, rough=.08, emit=.45)


# ---------------- car ----------------
@model("car", aspect=2.35)
@shrunk(.86)
def m_car(col, inst=None):
    word = getattr(inst, "word", "") or ""
    paint = col or ((240, 190, 30) if "taxi" in word else (200, 35, 40))
    W = .38

    def cabin_shape(p, grow=0.0):
        d = S.rbox(p, V(-.12, .66, 0), (.6 + grow, .2 + grow, W - .06 + grow), .1)
        # rule: a car cabin is a box with a raked windscreen and rear window (two slanted planes)
        front = ((p[:, 0] - .3) * .78 + (p[:, 1] - .5) * .62) - grow
        back = ((-p[:, 0] - .52) * .82 + (p[:, 1] - .5) * .57) - grow
        return np.maximum(d, np.maximum(front, back))

    def body(p):
        d = S.rbox(p, V(0, .4, 0), (1.15, .2, W), .1)
        d = S.smin(d, cabin_shape(p), .06)
        for x in (-.7, .72):
            d = np.maximum(d, -zcyl(p, x, .24, 0, .3, .6))   # rule: wheel arches cut into the body
        return d

    def glass(p):
        # windows: the cabin grown slightly, limited to a band above the beltline
        g = cabin_shape(p, .012)
        return np.maximum(g, np.abs(p[:, 1] - .67) - .11)

    def pillars(p):
        # B-pillar splitting the side windows
        return S.rbox(p, V(-.08, .7, 0), (.035, .13, W - .04), .01)

    return ([Part(body, paint, spec=.9, rough=.12),
             Part(glass, GLASS, spec=1.0, rough=.05),
             Part(pillars, darker(paint, .9), spec=.9, rough=.12)]
            + wheels([(-.7, -.27), (-.7, .27), (.72, -.27), (.72, .27)], .24, .1)
            + [lights([(1.13, .46, -.25), (1.13, .46, .25)], .055),
               lights([(-1.14, .48, -.26), (-1.14, .48, .26)], .045, (220, 30, 30)),
               Part(lambda p: np.minimum(S.rbox(p, V(1.16, .27, 0), (.04, .05, W - .02), .03),
                                         S.rbox(p, V(-1.16, .27, 0), (.04, .05, W - .02), .03)), (60, 60, 64), rough=.5)])


# ---------------- bicycle ----------------
@model("bicycle", "bike", aspect=1.7)
def m_bicycle(col, inst=None):
    frame_c = col or (40, 120, 200)
    R = .31
    wx = (-.5, .52)
    rear, front = (wx[0], R, 0), (wx[1], R, 0)
    bb = (-.04, .3, 0)
    seat = (-.2, .74, 0)
    head_t, head_b = (.38, .78, 0), (.42, .62, 0)

    def frame(p):
        segs = [(bb, seat), (seat, head_t), (bb, head_b), (head_b, head_t), (bb, rear), (seat, rear),
                (head_b, front)]
        d = np.minimum.reduce([S.capsule(p, a, b, .024) for a, b in segs])
        return d

    def tyres(p):
        return np.minimum.reduce([ztorus(p, x, R, 0, R - .03, .032) for x in wx])

    def metal(p):
        d = np.minimum.reduce([ztorus(p, x, R, 0, R - .068, .012) for x in wx])           # rims
        for x in wx:
            d = np.minimum(d, zcyl(p, x, R, 0, .035, .04, .01))                            # hubs
            for i in range(8):
                a = i * np.pi / 8
                d = np.minimum(d, S.capsule(p, (x, R, 0), (x + .25 * np.cos(a * 2), R + .25 * np.sin(a * 2), 0), .006))
        d = np.minimum(d, S.capsule(p, seat, (-.21, .8, 0), .018))                         # seat post
        d = np.minimum(d, S.capsule(p, head_t, (.36, .9, 0), .02))                         # stem
        d = np.minimum(d, S.capsule(p, (.34, .9, -.2), (.34, .9, .2), .018))               # handlebar
        d = np.minimum(d, zcyl(p, bb[0], bb[1], -.04, .085, .01, .005))                    # chainring
        d = np.minimum(d, S.capsule(p, (bb[0], bb[1], -.06), (bb[0] + .1, bb[1] - .12, -.06), .015))  # crank
        return d

    def dark(p):
        d = S.ellipsoid(p, V(-.21, .82, 0), V(.13, .03, .055))                             # saddle
        d = np.minimum(d, np.minimum(S.capsule(p, (.32, .9, -.24), (.33, .9, -.15), .026),
                                     S.capsule(p, (.32, .9, .24), (.33, .9, .15), .026)))  # grips
        d = np.minimum(d, S.rbox(p, V(bb[0] + .1, bb[1] - .12, -.1), (.05, .012, .035), .008))  # pedal
        return d
    return [Part(frame, frame_c, spec=.9, rough=.15),
            Part(tyres, TYRE, spec=.1, rough=.8),
            Part(metal, CHROME, spec=1, rough=.15),
            Part(dark, (35, 30, 30), spec=.3, rough=.6)]


# ---------------- motorcycle ----------------
@model("motorcycle", "motorbike", aspect=1.85)
@shrunk(.9)
def m_motorcycle(col, inst=None):
    paint = col or (200, 40, 40)
    R = .25
    wx = (-.62, .64)
    head = (.42, .86, 0)

    def body(p):
        d = S.ellipsoid(p, V(.14, .76, 0), V(.25, .1, .13))                       # tank on the backbone
        d = S.smin(d, S.rbox(p, V(-.48, .74, 0), (.17, .035, .09), .03), .03)     # tail
        # fenders: short arcs hugging the top of each wheel
        d = np.minimum(d, np.maximum(ztorus(p, wx[1], R, 0, R + .04, .03) * 1.0, R + .12 - p[:, 1]))
        d = np.minimum(d, np.maximum(ztorus(p, wx[0], R, 0, R + .04, .035), R + .1 - p[:, 1]))
        d = np.minimum(d, S.rbox(p, V(-.12, .5, -.0), (.08, .1, .1), .03))          # side cover
        return d

    def seat(p):
        return S.rbox(p, V(-.24, .78, 0), (.2, .04, .11), .04)

    def frame(p):
        d = S.capsule(p, head, (-.36, .7, 0), .035)                                  # backbone
        d = np.minimum(d, S.capsule(p, head, (.12, .3, 0), .035))                    # down tube
        d = np.minimum(d, S.capsule(p, (.12, .3, 0), (-.2, .32, 0), .03))           # cradle
        d = np.minimum(d, S.capsule(p, (-.2, .32, -.08), (wx[0], R, -.08), .03))    # swingarm
        d = np.minimum(d, S.capsule(p, (-.3, .72, -.08), (wx[0] + .04, R + .04, -.08), .025))  # shock
        d = np.minimum(d, S.rbox(p, V(.04, .36, 0), (.14, .09, .11), .04))          # crankcase
        return d

    def chrome(p):
        d = S.capsule(p, (.15, .3, -.13), (-.25, .26, -.15), .03)                    # exhaust header
        d = S.smin(d, S.capsule(p, (-.25, .26, -.15), (-.78, .34, -.15), .04), .03)  # muffler
        d = np.minimum(d, np.minimum(S.capsule(p, head, (wx[1], R, -.07), .024),
                                     S.capsule(p, head, (wx[1], R, .07), .024)))     # fork
        d = np.minimum(d, S.capsule(p, (.38, .97, -.22), (.38, .97, .22), .016))     # handlebar
        d = np.minimum(d, S.capsule(p, head, (.38, .97, 0), .02))
        for i in range(4):                                                            # finned cylinder
            d = np.minimum(d, S.cylinder(p, V(.06, .5 + i * .045, 0), .085, .012, .006))
        return d

    return ([Part(body, paint, spec=.95, rough=.1),
             Part(seat, (30, 28, 28), spec=.3, rough=.6),
             Part(frame, (45, 46, 50), spec=.6, rough=.3),
             Part(chrome, CHROME, spec=1, rough=.1)]
            + wheels([(wx[0], 0), (wx[1], 0)], R, .06, hub_k=.42)
            + [lights([(.53, .84, 0)], .065),
               lights([(-.66, .75, 0)], .035, (220, 30, 30)),
               Part(lambda p: np.minimum(S.capsule(p, (.38, .97, -.28), (.38, .97, -.2), .03),
                                         S.capsule(p, (.38, .97, .2), (.38, .97, .28), .03)), (30, 28, 28))])


# ---------------- bus ----------------
@model("bus", aspect=2.9)
@shrunk(.8)
def m_bus(col, inst=None):
    paint = col or (238, 180, 30)
    L, W = 1.43, .42

    def body(p):
        d = S.rbox(p, V(0, .56, 0), (L, .43, W), .08)
        for x in (-.85, .9):
            d = np.maximum(d, -zcyl(p, x, .19, 0, .24, .6))
        return d

    def windows(p):
        q = p.copy()
        q[:, 0] = np.mod(p[:, 0] + .16, .3) - .15
        d = S.rbox(q, V(0, .76, 0), (.125, .12, W + .008), .02)
        d = np.maximum(d, np.abs(p[:, 0] + .1) - 1.18)
        d = np.minimum(d, S.rbox(p, V(L, .74, 0), (.012, .15, W - .05), .03))          # windscreen
        d = np.minimum(d, S.rbox(p, V(1.18, .56, -W), (.11, .3, .012), .02))            # door
        return d

    def trim(p):
        d = S.rbox(p, V(0, .47, 0), (L + .008, .018, W + .008), .01)                    # side stripe
        d = np.minimum(d, S.rbox(p, V(0, .19, 0), (L + .02, .04, W + .01), .02))        # bumper/skirt
        return d
    return ([Part(body, paint, spec=.8, rough=.18),
             Part(windows, GLASS, spec=1, rough=.05),
             Part(trim, (35, 35, 38), spec=.4, rough=.5)]
            + wheels([(-.85, -.32), (-.85, .32), (.9, -.32), (.9, .32)], .19, .09)
            + [lights([(L + .005, .3, -.3), (L + .005, .3, .3)], .045),
               lights([(-L - .005, .32, -.3), (-L - .005, .32, .3)], .04, (220, 30, 30))])


# ---------------- truck ----------------
@model("truck", "lorry", aspect=2.45)
@shrunk(.84)
def m_truck(col, inst=None):
    paint = col or (35, 105, 185)
    W = .36

    def cab(p, g=0.0):
        d = S.rbox(p, V(.84, .5, 0), (.36 + g, .32 + g, W + g), .07)
        # rule: the cab's windscreen is raked back above the bonnet line; the lower front stays upright
        rake = (p[:, 0] - 1.2) * .89 + (p[:, 1] - .56) * .45 - g
        return np.maximum(d, np.minimum(rake, p[:, 1] - .56))

    def box(p):
        return S.rbox(p, V(-.38, .6, 0), (.82, .38, W + .03), .04)

    def glass(p):
        d = np.maximum(cab(p, .01), np.abs(p[:, 1] - .7) - .1)
        return np.maximum(d, .72 - p[:, 0])

    def chassis(p):
        d = S.rbox(p, V(-.1, .2, 0), (1.15, .05, W - .05), .02)
        d = np.minimum(d, S.rbox(p, V(1.18, .22, 0), (.04, .05, W), .02))   # bumper
        return d
    return ([Part(cab, paint, spec=.85, rough=.15),
             Part(box, darker(paint, 1.18) if max(paint) < 200 else paint, spec=.4, rough=.4),
             Part(glass, GLASS, spec=1, rough=.05),
             Part(chassis, (45, 45, 48), rough=.6)]
            + wheels([(-.9, -.29), (-.9, .29), (-.5, -.29), (-.5, .29), (.85, -.29), (.85, .29)], .17, .08)
            + [lights([(1.2, .36, -.27), (1.2, .36, .27)], .04)])


# ---------------- train (steam locomotive) ----------------
@model("train", "locomotive", aspect=3.2)
@shrunk(.8)
def m_train(col, inst=None):
    paint = col or (40, 95, 60)
    W = .3

    def body(p):
        d = xcyl(p, .45, .56, 0, .22, .75, .03)                                     # boiler
        d = np.minimum(d, S.rbox(p, V(-.55, .62, 0), (.25, .32, W), .03))           # cab
        d = np.minimum(d, S.rbox(p, V(-1.22, .45, 0), (.36, .18, W - .02), .03))    # tender
        d = np.minimum(d, S.cylinder(p, V(.55, .8, 0), .09, .06, .03))               # steam dome
        return np.maximum(d, -S.rbox(p, V(-.55, .72, 0), (.13, .1, W + .1), .03))   # cab window
    def black(p):
        d = S.cylinder(p, V(.95, .86, 0), .07, .16)                                  # smokestack
        d = np.minimum(d, S.cylinder(p, V(.95, 1.0, 0), .11, .03, .01))
        d = np.minimum(d, S.rbox(p, V(-.55, .96, 0), (.31, .025, W + .05), .015))    # cab roof
        d = np.minimum(d, S.rbox(p, V(-.1, .27, 0), (1.45, .06, W - .04), .02))     # frame
        d = np.minimum(d, xcyl(p, 1.2, .56, 0, .2, .02, .01))                         # smokebox door
        d = np.minimum(d, S.rbox(p, V(-1.22, .66, 0), (.33, .04, W - .05), .02))     # coal
        return d
    def red(p):
        # rule: a cowcatcher is a wedge at the front, sloping down to the rails
        q = p - V(1.38, 0, 0)
        d = np.maximum(S.rbox(q, V(0, .17, 0), (.14, .14, W - .04)), (q[:, 0] + .14) * .7 + (q[:, 1] - .3) * .7)
        return d * .9
    drv = [(-.05, .19), (.38, .19)]
    small = [(.95, .12), (-1.0, .12), (-1.42, .12)]

    def tyre_fn(p):
        return np.minimum.reduce([zcyl(p, x, r, z, r, .04, .02) for x, r in drv + small for z in (-W + .02, W - .02)])

    def hub_fn(p):
        d = np.minimum.reduce([zcyl(p, x, r, z, r * .72, .05, .01) for x, r in drv + small for z in (-W + .02, W - .02)])
        d = np.minimum(d, S.capsule(p, (drv[0][0] + .08, .21, -W - .06), (drv[1][0] + .08, .21, -W - .06), .02))   # rod
        return d
    return [Part(body, paint, spec=.75, rough=.2),
            Part(black, (30, 30, 32), spec=.4, rough=.4),
            Part(red, (190, 40, 35), spec=.6, rough=.3),
            Part(tyre_fn, TYRE, spec=.2, rough=.6),
            Part(hub_fn, (200, 50, 45), spec=.7, rough=.25),
            lights([(1.24, .72, 0)], .05),
            Part(lambda p: S.rbox(p, V(-.55, .72, 0), (.14, .11, W - .04)), (40, 50, 60), spec=1, rough=.05)]


# ---------------- airplane ----------------
@model("airplane", "plane", "aeroplane", "jet", aspect=2.6)
def m_airplane(col, inst=None):
    paint = col or (238, 240, 244)
    accent = (30, 70, 160) if paint == (238, 240, 244) else darker(paint, .7)
    Y = .45

    def fuselage(p):
        d = S.capsule(p, (-.8, Y, 0), (1.0, Y, 0), .17)
        d = S.smin(d, S.capsule(p, (-.8, Y, 0), (-1.22, Y + .14, 0), .05), .2)      # tapered tail cone
        return d

    def wings(p):
        q = p.copy()
        q[:, 0] = p[:, 0] + .45 * np.abs(p[:, 2])                                     # rule: swept wings = shear x by |z|
        d = S.rbox(q, V(.1, Y - .08, 0), (.17, .022, 1.15), .02) * .85
        q2 = p.copy()
        q2[:, 0] = p[:, 0] + .4 * np.abs(p[:, 2])
        d = np.minimum(d, S.rbox(q2, V(-1.0, Y + .12, 0), (.09, .015, .42), .012) * .85)   # tailplane
        return d

    def fin(p):
        q = p.copy()
        q[:, 0] = p[:, 0] + .6 * (p[:, 1] - Y)
        d = S.rbox(q, V(-1.05, Y + .3, 0), (.11, .2, .018), .015) * .8
        return np.maximum(d, Y + .05 - p[:, 1])

    def engines(p):
        return np.minimum(xcyl(p, .22 - .45 * .45, Y - .17, -.45, .075, .16, .03),
                          xcyl(p, .22 - .45 * .45, Y - .17, .45, .075, .16, .03))

    def windows(p):
        d = S.rbox(p, V(-.05, Y + .05, 0), (.75, .022, .2), .02)
        d = np.maximum(d, -S.capsule(p, (-.9, Y, 0), (1.0, Y, 0), .165))           # only the strip outside the hull
        d = np.maximum(d, S.capsule(p, (-.9, Y, 0), (1.0, Y, 0), .18))
        c = np.maximum(S.ellipsoid(p, V(1.05, Y + .05, 0), V(.1, .06, .13)), S.capsule(p, (-.9, Y, 0), (1.0, Y, 0), .18))
        return np.minimum(d, np.maximum(c, -S.capsule(p, (-.9, Y, 0), (1.0, Y, 0), .165)))
    parts = [Part(fuselage, paint, spec=.8, rough=.15),
             Part(wings, darker(paint, .92), spec=.7, rough=.2),
             Part(fin, accent, spec=.8, rough=.15),
             Part(engines, (150, 155, 165), spec=.9, rough=.15),
             Part(windows, (40, 50, 70), spec=1, rough=.05)]
    return parts


# ---------------- boat (sailboat) ----------------
@model("boat", "sailboat", aspect=1.05)
def m_boat(col, inst=None):
    paint = col or (200, 50, 45)

    def hull(p):
        q = p.copy()
        # rule: a hull is a half-ellipsoid, pinched toward a pointed bow
        q[:, 2] = p[:, 2] / np.clip(1 - .55 * np.clip(p[:, 0] / .52, 0, 1) ** 2, .3, 1)
        d = S.ellipsoid(q, V(0, .26, 0), V(.52, .25, .17)) * .3
        return np.maximum(d, p[:, 1] - .26)

    def deck(p):
        q = p.copy()
        q[:, 2] = p[:, 2] / np.clip(1 - .55 * np.clip(p[:, 0] / .52, 0, 1) ** 2, .3, 1)
        d = np.maximum(S.ellipsoid(q, V(0, .26, 0), V(.5, .25, .16)) * .3, np.abs(p[:, 1] - .27) - .012)
        return np.minimum(d, S.rbox(p, V(-.12, .31, 0), (.14, .05, .08), .02))      # cabin

    def mast(p):
        d = S.capsule(p, (.02, .27, 0), (.02, 1.0, 0), .012)
        return np.minimum(d, S.capsule(p, (.02, .38, 0), (-.4, .38, 0), .01))       # boom

    def sails(p):
        d = extrude(tri2(p[:, 0], p[:, 1], (-.01, .4), (-.01, .97), (-.38, .4)), p[:, 2] + .0, .006)
        d = np.minimum(d, extrude(tri2(p[:, 0], p[:, 1], (.05, .93), (.46, .3), (.05, .32)), p[:, 2], .006))
        return d
    return [Part(hull, paint, spec=.8, rough=.15),
            Part(deck, (180, 135, 90), spec=.3, rough=.5, tex="wood"),
            Part(mast, (120, 90, 60), spec=.3, rough=.5),
            Part(sails, (246, 244, 236), spec=.1, rough=.7)]


# ---------------- traffic light ----------------
@model("traffic light", "traffic lights", "stoplight", aspect=.26)
def m_traffic_light(col, inst=None):
    housing = col or (45, 45, 50)
    ys = (.92, .8, .68)

    def pole(p):
        return np.minimum(S.cylinder(p, V(0, .3, .02), .028, .3), S.cylinder(p, V(0, .02, .02), .06, .02, .01))

    def box(p):
        p = fold_z(p)
        d = S.rbox(p, V(0, .8, 0), (.1, .185, .06), .03)
        for y in ys:   # rule: each lamp has a hood (half tube) shading it
            hood = np.maximum(np.abs(zcyl(p, 0, y, -.08, .06, .03)) - .0, -zcyl(p, 0, y, -.08, .05, .05))
            hood = np.maximum(hood, y - .01 - p[:, 1])
            d = np.minimum(d, hood)
        return d
    cols = [(255, 45, 35), (255, 185, 30), (40, 230, 100)]
    return ([Part(pole, (90, 92, 96), spec=.5, rough=.4), Part(box, housing, spec=.4, rough=.4)]
            + [Part(lambda p, y=y: S.sphere(fold_z(p), V(0, y, -.03), .047), c, spec=1, rough=.05, emit=.7) for y, c in zip(ys, cols)])


# ---------------- fire hydrant ----------------
@model("fire hydrant", "hydrant", aspect=.78)
def m_hydrant(col, inst=None):
    paint = col or (205, 40, 35)

    def body(p):
        d = S.cylinder(p, V(0, .04, 0), .27, .04, .015)                               # base flange
        d = np.minimum(d, S.cylinder(p, V(0, .38, 0), .19, .32, .02))                 # barrel
        d = np.minimum(d, S.cylinder(p, V(0, .7, 0), .24, .035, .015))               # bonnet flange
        d = np.minimum(d, np.maximum(S.sphere(p, V(0, .7, 0), .2), .7 - p[:, 1]))     # dome
        d = np.minimum(d, S.cylinder(p, V(0, .93, 0), .055, .04, .01))               # top nut
        d = np.minimum(d, xcyl(p, 0, .5, 0, .07, .3, .01))                            # side nozzles
        d = np.minimum(d, zcyl(p, 0, .45, -.2, .09, .1, .01))                         # pumper nozzle (front)
        return d

    def caps(p):
        d = np.minimum(xcyl(p, .32, .5, 0, .09, .03, .01), xcyl(p, -.32, .5, 0, .09, .03, .01))
        d = np.minimum(d, zcyl(p, 0, .45, -.3, .12, .03, .01))
        d = np.minimum(d, zcyl(p, 0, .45, -.34, .04, .02, .01))
        return d
    return [Part(body, paint, spec=.8, rough=.2),
            Part(caps, darker(paint, .8), spec=.8, rough=.2),
            Part(lambda p: np.minimum.reduce([S.sphere(p, V(.2 * np.cos(a), .735, .2 * np.sin(a)), .022)
                                              for a in np.linspace(0, 2 * np.pi, 9)[:-1]]), CHROME, spec=1, rough=.15)]


# ---------------- stop sign ----------------
@model("stop sign", aspect=.5)
def m_stop_sign(col, inst=None):
    red = col or (205, 30, 35)
    C = .74

    def plate(p):
        return extrude(octagon2(p[:, 0], p[:, 1] - C, .245), p[:, 2], .012)

    def face(p):
        return extrude(octagon2(p[:, 0], p[:, 1] - C, .21), fold_z(p)[:, 2] + .016, .006)
    return [Part(lambda p: S.cylinder(p, V(0, .37, .03), .022, .37), (150, 152, 158), spec=.7, rough=.3),
            Part(plate, (245, 245, 245), spec=.4, rough=.3),
            Part(face, red, spec=.5, rough=.25)]


# ---------------- parking meter ----------------
@model("parking meter", aspect=.3)
def m_parking_meter(col, inst=None):
    metal = col or (95, 100, 110)

    def pole(p):
        return np.minimum(S.cylinder(p, V(0, .32, 0), .035, .32), S.cylinder(p, V(0, .015, 0), .08, .015, .005))

    def head(p):
        d = S.rbox(p, V(0, .76, 0), (.12, .14, .09), .03)
        d = np.minimum(d, np.maximum(zcyl(p, 0, .9, 0, .12, .09, .02), .9 - p[:, 1]))   # rounded top
        d = np.minimum(d, S.rbox(p, V(0, .64, 0), (.09, .03, .07), .02))
        return d

    def window(p):
        p = fold_z(p)
        return np.maximum(np.maximum(S.sphere(p, V(0, .88, -.02), .1), .83 - p[:, 1]), (p[:, 2] + .02))

    def disp(p):
        return S.rbox(fold_z(p), V(0, .76, -.09), (.06, .035, .01), .01)
    return [Part(pole, (70, 72, 78), spec=.5, rough=.4),
            Part(head, metal, spec=.8, rough=.2),
            Part(window, (200, 215, 225), spec=1, rough=.05),
            Part(disp, (60, 190, 120), spec=.8, rough=.1, emit=.5),
            Part(lambda p: S.rbox(fold_z(p), V(.0, .69, -.09), (.012, .025, .01), .005), (20, 20, 20))]


# ---------------- bench ----------------
@model("bench", "park bench", aspect=2.1)
def m_bench(col, inst=None):
    wood = col or (165, 105, 55)

    def slats(p):
        d = np.minimum.reduce([S.rbox(p, V(0, .46, z), (.98, .02, .05), .012) for z in (-.17, -.055, .06)])
        for i, y in enumerate((.62, .74, .86)):
            q = p.copy()
            q[:, 2] = p[:, 2] - (.14 + (y - .5) * .25)
            d = np.minimum(d, S.rbox(q, V(0, y, 0), (.98, .045, .018), .012))
        return d

    def iron(p):
        d = 1e9
        for x in (-.85, .85):
            d = np.minimum(d, S.capsule(p, (x, 0, -.2), (x, .44, -.16), .025))           # front leg
            d = np.minimum(d, S.capsule(p, (x, 0, .2), (x, .9, .27), .025))              # back leg + back support
            d = np.minimum(d, S.capsule(p, (x, .43, -.22), (x, .43, .18), .022))         # seat rail
            d = np.minimum(d, S.capsule(p, (x, .62, -.22), (x, .62, .2), .022))          # armrest
            d = np.minimum(d, S.capsule(p, (x, .44, -.2), (x, .62, -.22), .02))
        return d
    return [Part(slats, wood, spec=.35, rough=.45, tex="wood"),
            Part(iron, (40, 42, 44), spec=.6, rough=.35)]


# ---------------- kite ----------------
@model("kite", aspect=.62)
def m_kite(col, inst=None):
    c1 = col or (230, 50, 60)
    import colorsys
    hue = colorsys.rgb_to_hsv(*[v / 255 for v in c1])[0] * 360
    c2 = (40, 110, 210) if 18 < hue < 180 else (250, 210, 50)   # contrasting second panel colour
    T, L, Rt, B = (0, 1.0), (-.3, .74), (.3, .74), (0, .34)
    Cn = (0, .74)

    def bow(p):  # the sail bows back a little in the wind
        q = p.copy()
        q[:, 2] = p[:, 2] - .25 * p[:, 0] ** 2
        return q

    def panel(a, b):
        return lambda p: extrude(tri2(p[:, 0], p[:, 1], a, b, Cn), bow(p)[:, 2], .006) * .9

    def spars(p):
        q = bow(p)
        return np.minimum(S.capsule(q, (0, .99, .015), (0, .35, .015), .009), S.capsule(q, (-.29, .74, .015), (.29, .74, .015), .009)) * .9

    def tail(p):
        d = 1e9
        pts = [(0.03 * np.sin(i * 1.3) + .06 * i / 8 * np.sin(i * .8), .34 - i * .045, 0) for i in range(9)]
        for a, b in zip(pts[:-1], pts[1:]):
            d = np.minimum(d, S.capsule(p, a, b, .007))
        return d

    def bows(p):
        d = 1e9
        for i in (2, 5, 8):
            x, y = 0.03 * np.sin(i * 1.3) + .06 * i / 8 * np.sin(i * .8), .34 - i * .045
            d = np.minimum(d, extrude(np.minimum(tri2(p[:, 0], p[:, 1], (x, y), (x - .06, y + .03), (x - .06, y - .03)),
                                                 tri2(p[:, 0], p[:, 1], (x, y), (x + .06, y + .03), (x + .06, y - .03))), p[:, 2], .006))
        return d
    return [Part(panel(T, L), c1, spec=.4, rough=.35), Part(panel(L, B), c2, spec=.4, rough=.35),
            Part(panel(B, Rt), c1, spec=.4, rough=.35), Part(panel(Rt, T), c2, spec=.4, rough=.35),
            Part(spars, (110, 80, 50)), Part(tail, (240, 240, 240)), Part(bows, c2, spec=.4, rough=.35)]


# ---------------- umbrella ----------------
@model("umbrella", "parasol", aspect=1.15)
def m_umbrella(col, inst=None):
    c1 = col or (215, 50, 60)
    c2 = (245, 245, 240) if max(c1) < 235 or min(c1) < 200 else (40, 90, 190)
    N = 8
    C, RAD = V(0, .62, 0), V(.56, .32, .56)

    def canopy(p):
        q = p - C
        ang = np.arctan2(q[:, 2], q[:, 0])
        rr = np.sqrt(q[:, 0] ** 2 + q[:, 2] ** 2)
        # rule: an umbrella canopy is a dome shell whose rim is scalloped between the ribs
        lift = .05 * np.abs(np.sin(ang * N / 2)) * (rr / .56)
        d = np.abs(S.ellipsoid(p, C, RAD)) - .012
        return np.maximum(d, .65 - p[:, 1] + lift) * .8

    def sector(i):
        def f(p):
            q = p - C
            ang = np.arctan2(q[:, 2], q[:, 0]) - (i + .5) * 2 * np.pi / N
            ang = np.mod(ang + np.pi, 2 * np.pi) - np.pi
            rr = np.sqrt(q[:, 0] ** 2 + q[:, 2] ** 2)
            wedge = rr * np.sin(np.clip(np.abs(ang) - np.pi / N, 0, np.pi / 2))
            return np.maximum(canopy(p), wedge)
        return f

    def pole(p):
        d = S.capsule(p, (0, .2, 0), (0, 1.0, 0), .016)
        # rule: a J-hook handle at the bottom
        hook = ztorus(p, .07, .2, 0, .07, .022)
        return np.minimum(d, np.maximum(hook, p[:, 1] - .2))

    return ([Part(sector(i), c1 if i % 2 == 0 else c2, spec=.35, rough=.4) for i in range(N)]
            + [Part(pole, (60, 50, 45), spec=.6, rough=.3),
               Part(lambda p: S.sphere(p, V(0, 1.0, 0), .03), (60, 50, 45), spec=.6, rough=.3),
               Part(lambda p: np.minimum.reduce([S.sphere(p, V(.555 * np.cos(a), .655, .555 * np.sin(a)), .016)
                                                 for a in np.arange(N) * 2 * np.pi / N]), (60, 50, 45), spec=.6, rough=.3)])
