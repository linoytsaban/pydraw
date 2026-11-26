"""Indoor / household 3D models: furniture, appliances, electronics, small objects, bags.
Same contract as models.py: base at y=0, height ~1, width along x ~= aspect, viewer sees the -z side."""
import math
import numpy as np
from .models import model, Part, V, darker
from . import sdf as S

SCREEN = (150, 205, 250)       # lit screen: light, cool, glossy (reads as emissive under the studio key light)
SCREEN_HI = (215, 238, 255)    # brighter glare band on screens
METAL = (200, 203, 210)
CHROME = (225, 228, 235)
BLACK = (28, 28, 32)
WHITE = (242, 242, 238)


# ---------------- helpers ----------------
def rot_x(p, a):
    """rotate points about the x axis (pass the inverse angle to rotate a shape)"""
    c, s = np.cos(a), np.sin(a)
    out = p.copy()
    out[:, 1] = c * p[:, 1] + s * p[:, 2]
    out[:, 2] = -s * p[:, 1] + c * p[:, 2]
    return out


def rot_z(p, a):
    c, s = np.cos(a), np.sin(a)
    out = p.copy()
    out[:, 0] = c * p[:, 0] + s * p[:, 1]
    out[:, 1] = -s * p[:, 0] + c * p[:, 1]
    return out


def turned(parts, ang):
    """rule: front-facing furniture is turned a little so the viewer sees two faces (3/4 view reads as 3D)"""
    for pt in parts:
        f = pt.fn
        pt.fn = (lambda f: lambda p: f(S.rot_y(p, ang)))(f)
    return parts


def tilted(parts, ang, pivot_y=0.0, lift=0.0):
    """rotate the whole model about x (top leans toward the viewer at -z for ang > 0), then lift it"""
    for pt in parts:
        f = pt.fn
        pt.fn = (lambda f: lambda p: f(rot_x(p - V(0, lift, 0), -ang)))(f)
    return parts


def poly2d(x, y, pts):
    """signed distance to a closed 2D polygon (pts: list of (x, y))"""
    pts = np.asarray(pts, float)
    d = (x - pts[0, 0]) ** 2 + (y - pts[0, 1]) ** 2
    s = np.ones_like(x)
    n = len(pts)
    for i in range(n):
        a, b = pts[i], pts[i - 1]
        ex, ey = b[0] - a[0], b[1] - a[1]
        wx, wy = x - a[0], y - a[1]
        h = np.clip((wx * ex + wy * ey) / (ex * ex + ey * ey), 0, 1)
        bx, by = wx - ex * h, wy - ey * h
        d = np.minimum(d, bx * bx + by * by)
        c1 = y >= a[1]
        c2 = y < b[1]
        c3 = ex * wy > ey * wx
        flip = (c1 & c2 & c3) | (~c1 & ~c2 & ~c3)
        s = np.where(flip, -s, s)
    return s * np.sqrt(d)


def extrude(d2, z, h, r=0.0):
    w = np.stack([d2 + r, np.abs(z) - h + r], -1)
    return np.minimum(w.max(-1), 0) + S.length(np.maximum(w, 0)) - r


def lathe(p, ys, rs, c=(0, 0)):
    """solid of revolution around the y axis: radius profile rs at heights ys (piecewise linear), capped"""
    x, z = p[:, 0] - c[0], p[:, 2] - c[1]
    rad = np.sqrt(x * x + z * z)
    y = p[:, 1]
    r = np.interp(y, ys, rs)
    slope = np.max(np.abs(np.diff(rs) / np.diff(ys)))
    side = (rad - r) / np.sqrt(1 + slope * slope)
    cap = np.maximum(ys[0] - y, y - ys[-1])
    return np.maximum(side, cap)


def cyl_z(p, c, r, h, rr=0.0):
    """cylinder with its axis along z (a disc facing the viewer)"""
    return S.cylinder(p[:, [0, 2, 1]], V(c[0], c[2], c[1]), r, h, rr)


def cyl_x(p, c, r, h, rr=0.0):
    """cylinder with its axis along x"""
    return S.cylinder(p[:, [1, 0, 2]], V(c[1], c[0], c[2]), r, h, rr)


def union(*ds):
    return np.minimum.reduce(ds)


# ---------------- furniture ----------------
@model("chair", aspect=.62)
def m_chair(col, inst=None):
    wood = col or (150, 95, 55)

    def frame(p):
        d = S.rbox(p, V(0, .47, 0), (.3, .035, .28), .02)                                     # seat
        for x in (-.26, .26):
            for z in (-.24, .24):
                d = np.minimum(d, S.rbox(p, V(x, .23, z), (.026, .23, .026), .01))           # legs
            d = np.minimum(d, S.rbox(p, V(x, .74, .25), (.026, .27, .026), .01))             # back posts
            d = np.minimum(d, S.rbox(p, V(x, .12, 0), (.015, .015, .24), .005))              # side stretchers
        d = np.minimum(d, S.rbox(p, V(0, .92, .25), (.29, .07, .022), .02))                 # top rail
        d = np.minimum(d, S.rbox(p, V(0, .72, .25), (.29, .025, .016), .01))                # slat
        return d
    cushion = lambda p: S.rbox(p, V(0, .525, -.01), (.27, .025, .25), .02)
    return turned([Part(frame, wood, spec=.45, rough=.3, tex="wood"),
                   Part(cushion, darker(wood, .62), spec=.1, rough=.85)], .62)


@model("couch", aspect=2.4)
def m_couch(col, inst=None):
    fab = col or (90, 120, 155)

    def body(p):
        d = S.rbox(p, V(0, .3, .02), (1.13, .15, .42), .07)                                # base
        d = np.minimum(d, S.rbox(p, V(0, .7, .32), (1.0, .28, .12), .1))                    # back
        for x in (-1.03, 1.03):
            d = np.minimum(d, S.rbox(p, V(x, .5, .02), (.13, .22, .44), .1))                # arms
            d = S.smin(d, cyl_z(p, V(x, .7, .02), .12, .44, .05), .04)                        # rolled arm tops
        return d

    def cushions(p):
        d = union(*[S.rbox(p, V(x, .5, -.08), (.31, .08, .32), .07) for x in (-.62, 0, .62)])
        d = np.minimum(d, union(*[S.rbox(p, V(x, .72, .17), (.3, .2, .07), .08) for x in (-.62, 0, .62)]))
        return d
    feet = lambda p: union(*[S.cylinder(p, V(x, .07, z), .035, .07) for x in (-1.0, 1.0) for z in (-.3, .36)])
    return [Part(body, fab, spec=.08, rough=.9, tex="plaster"),
            Part(cushions, darker(fab, 1.12), spec=.08, rough=.9, tex="plaster"),
            Part(feet, (80, 55, 35), spec=.4, rough=.3)]


@model("bed", aspect=2.0)
def m_bed(col, inst=None):
    blanket = col or (80, 125, 190)
    wood = (140, 95, 60)

    def frame(p):
        d = S.rbox(p, V(-.95, .5, 0), (.05, .5, .55), .04)                                  # headboard
        d = np.minimum(d, S.rbox(p, V(.95, .3, 0), (.05, .3, .55), .04))                    # footboard
        d = np.minimum(d, S.rbox(p, V(0, .24, 0), (.95, .08, .53), .02))                    # side rails
        return d
    mattress = lambda p: S.rbox(p, V(0, .4, 0), (.9, .09, .5), .06)

    def cover(p):
        q = p - V(.2, .5, 0)
        d = S.rbox(p, V(.2, .44, 0), (.7, .08, .53), .05)
        return d + .012 * np.sin(p[:, 0] * 9) * (np.abs(q[:, 2]) > .3)
    pillows = lambda p: union(*[S.ellipsoid(p, V(-.72, .58, z), V(.15, .09, .22)) for z in (-.25, .25)])
    fold = lambda p: S.rbox(p, V(-.46, .52, 0), (.07, .035, .545), .03)                     # turned-down sheet
    return [Part(frame, wood, spec=.4, rough=.35, tex="wood"),
            Part(fold, (250, 250, 246), rough=.8),
            Part(mattress, (245, 243, 236), rough=.8),
            Part(lambda p: cover(p) * .8, blanket, spec=.08, rough=.9, tex="plaster"),
            Part(pillows, (250, 250, 246), k=.0, rough=.8)]


@model("potted plant", aspect=.85)
def m_potted_plant(col, inst=None):
    pot = col or (190, 95, 55)
    leaf = (60, 140, 65)

    def potf(p):
        d = lathe(p, np.array([0, .4]), np.array([.2, .27]))
        d = np.minimum(d, S.cylinder(p, V(0, .41, 0), .3, .045, .02))                       # rim
        return np.maximum(d, -S.cylinder(p, V(0, .5, 0), .25, .07))
    soil = lambda p: S.cylinder(p, V(0, .41, 0), .26, .02)

    def leaves(p):
        d = 1e9
        n = 9
        for i in range(n):
            a = i * 2.39996
            tilt = .55 + .35 * ((i * 7) % 3) / 2
            L = .42 + .08 * ((i * 5) % 3)
            dx, dz = np.cos(a), np.sin(a)
            base = V(0, .42, 0)
            mid = base + V(dx * np.sin(tilt) * L * .5, np.cos(tilt) * L * .55 + .1, dz * np.sin(tilt) * L * .5)
            # rule: each leaf is a flattened ellipsoid along its stem direction
            q = p - mid
            u = np.array([dx * np.sin(tilt), np.cos(tilt), dz * np.sin(tilt)])
            side = np.array([-dz, 0, dx])
            nrm = np.cross(u, side)
            lq = np.stack([q @ side, q @ u, q @ nrm], -1)
            d = np.minimum(d, S.ellipsoid(lq, V(0, 0, 0), V(.1, L * .5, .025)))
        d = np.minimum(d, S.ellipsoid(p, V(0, .75, 0), V(.06, .3, .05)))
        return d * .8
    return [Part(potf, pot, spec=.25, rough=.7, tex="speckle"),
            Part(soil, (70, 50, 35), rough=.95, tex="stone"),
            Part(leaves, leaf, spec=.3, rough=.5)]


# ---------------- bathroom ----------------
@model("toilet", aspect=.78)
def m_toilet(col, inst=None):
    cer = darker(col or WHITE, .94)

    def body(p):
        d = S.ellipsoid(p, V(0, .34, -.1), V(.25, .15, .34))
        d = S.smin(d, S.rbox(p, V(0, .36, .12), (.2, .09, .12), .06), .08)                      # bowl back
        d = np.maximum(d, p[:, 1] - .45)
        d = S.smin(d, lathe(p - V(0, 0, -.02), np.array([0, .3]), np.array([.18, .13])), .08)   # pedestal
        d = np.maximum(d, -S.ellipsoid(p, V(0, .46, -.1), V(.18, .1, .26)))                      # bowl
        d = S.smin(d, S.rbox(p, V(0, .64, .2), (.28, .2, .1), .05), .04)                         # tank
        d = np.minimum(d, S.rbox(p, V(0, .855, .2), (.3, .025, .115), .02))                      # tank lid
        return d

    def seat(p):
        q = (p - V(0, .465, -.1)) * V(1, 1, .75)
        return S.torus(q, V(0, 0, 0), .19, .032)
    water = lambda p: S.ellipsoid(p, V(0, .36, -.1), V(.15, .02, .2))
    flush = lambda p: cyl_x(p, V(.27, .76, .12), .03, .03, .01)
    return turned([Part(body, cer, spec=.8, rough=.15),
                   Part(seat, cer, spec=.7, rough=.2),
                   Part(water, (150, 200, 230), spec=1, rough=.05),
                   Part(flush, CHROME, spec=1, rough=.1)], .75)


@model("sink", aspect=.75)
def m_sink(col, inst=None):
    cer = darker(col or WHITE, .94)

    def body(p):
        d = np.maximum(S.ellipsoid(p, V(0, .74, 0), V(.36, .22, .27)), p[:, 1] - .73) - .025   # basin, rounded rim
        d = np.maximum(d, -S.ellipsoid(p, V(0, .76, -.03), V(.27, .13, .18)))                # bowl
        d = S.smin(d, lathe(p, np.array([0, .55]), np.array([.15, .09])), .06)            # pedestal
        return d

    def tap(p):
        d = S.cylinder(p, V(0, .76, .2), .04, .05, .015)
        d = np.minimum(d, S.capsule(p, (0, .78, .2), (0, .93, .18), .03))
        d = np.minimum(d, S.capsule(p, (0, .93, .18), (0, .95, .07), .028))
        d = np.minimum(d, S.capsule(p, (0, .95, .07), (0, .87, .02), .026))
        for x in (-.16, .16):
            d = np.minimum(d, S.cylinder(p, V(x, .77, .2), .04, .04, .01))
            d = np.minimum(d, S.capsule(p, (x, .82, .2), (x * 1.3, .84, .2), .02))
        return d
    return turned([Part(body, cer, spec=.8, rough=.15),
                   Part(tap, CHROME, spec=1, rough=.08)], .5)


@model("toothbrush", aspect=2.6)
def m_toothbrush(col, inst=None):
    col = col or (55, 130, 225)

    def handle(p):
        d = S.capsule(p, (-1.2, .18, 0), (.55, .3, 0), .1)
        d = S.smin(d, S.capsule(p, (.55, .3, 0), (1.18, .3, 0), .06), .1)
        d = np.minimum(d, S.rbox(p, V(.98, .3, 0), (.2, .045, .09), .04))
        return d
    grip = lambda p: S.capsule(p, (-.7, .21, 0), (.1, .27, 0), .108)

    def bristles(p):
        q = p.copy()
        # rule: bristles are a block of tufts on the head, cut into rows
        d = S.rbox(p, V(.98, .52, 0), (.18, .2, .075), .03)
        rows = np.abs(((p[:, 0] - .98) + .02) % .05 - .025) - .019
        return np.maximum(d, rows * .7)
    return [Part(handle, col, spec=.7, rough=.2),
            Part(grip, (240, 240, 245), spec=.3, rough=.6),
            Part(bristles, (245, 248, 252), rough=.7),
            Part(lambda p: np.maximum(S.rbox(p, V(.98, .52, 0), (.185, .205, .08), .03), np.abs(p[:, 0] - .98) - .07), (80, 200, 230), rough=.7)]


@model("hair drier", aspect=1.15)
def m_hair_drier(col, inst=None):
    col = col or (55, 55, 62)

    def body(p):
        d = cyl_x(p, V(-.05, .72, 0), .22, .32, .08)                                   # barrel
        d = S.smin(d, S.sphere(p, V(-.35, .72, 0), .25), .08)                            # rear motor housing
        d = S.smin(d, cyl_x(p, V(.38, .72, 0), .14, .17, .04), .06)                      # nozzle
        d = S.smin(d, S.capsule(p, (-.12, .65, 0), (-.25, .1, 0), .1), .06)            # handle
        return d
    vent = lambda p: cyl_x(p, V(-.6, .72, 0), .15, .02, .01)
    nozzle = lambda p: np.maximum(cyl_x(p, V(.56, .72, 0), .14, .02, .005), -cyl_x(p, V(.58, .72, 0), .1, .03))
    switch = lambda p: S.rbox(p, V(-.13, .45, -.1), (.03, .06, .02), .015)
    return [Part(body, col, spec=.7, rough=.25),
            Part(vent, (95, 95, 105), spec=.3, rough=.6),
            Part(nozzle, CHROME, spec=1, rough=.1),
            Part(switch, (220, 60, 50), spec=.6, rough=.3),
            Part(lambda p: S.capsule(p, (-.25, .06, 0), (-.5, .02, 0), .03), BLACK)]


# ---------------- kitchen ----------------
@model("refrigerator", aspect=.5)
def m_fridge(col, inst=None):
    col = col or (205, 208, 214)

    def body(p):
        d = S.rbox(p, V(0, .51, 0), (.25, .49, .24), .03)
        d = np.maximum(d, -S.rbox(p, V(0, .66, -.25), (.3, .006, .02)))                  # door gap
        return d
    handles = lambda p: np.minimum(S.rbox(p, V(-.19, .8, -.26), (.012, .1, .015), .008),
                                   S.rbox(p, V(-.19, .47, -.26), (.012, .14, .015), .008))
    feet = lambda p: S.rbox(p, V(0, .01, 0), (.23, .015, .22), .005)
    return turned([Part(body, col, spec=.8, rough=.18),
                   Part(handles, CHROME, spec=1, rough=.08),
                   Part(feet, BLACK)], .5)


@model("microwave", aspect=1.65)
def m_microwave(col, inst=None):
    col = col or (228, 228, 230)

    def body(p):
        return S.rbox(p, V(0, .5, 0), (.82, .48, .5), .05)
    window = lambda p: S.rbox(p, V(-.18, .5, -.5), (.5, .32, .02), .03)
    panel = lambda p: S.rbox(p, V(.6, .5, -.5), (.17, .4, .015), .02)
    display = lambda p: S.rbox(p, V(.6, .78, -.515), (.12, .05, .006), .01)
    buttons = lambda p: union(*[S.rbox(p, V(.6 + x, .62 - .1 * k, -.52), (.035, .03, .012), .012)
                                for x in (-.07, .07) for k in range(4)])
    handle = lambda p: S.rbox(p, V(.34, .5, -.53), (.02, .3, .03), .015)
    return [Part(body, col, spec=.6, rough=.25),
            Part(window, (25, 27, 32), spec=1, rough=.05),
            Part(panel, (45, 47, 52), spec=.6, rough=.2),
            Part(display, (120, 235, 160), spec=1, rough=.05),
            Part(buttons, (190, 192, 198), spec=.5, rough=.3),
            Part(handle, CHROME, spec=1, rough=.1)]


@model("oven", aspect=.85)
def m_oven(col, inst=None):
    col = col or (205, 207, 212)

    def body(p):
        d = S.rbox(p, V(0, .46, 0), (.42, .44, .36), .03)
        d = np.minimum(d, S.rbox(p, V(0, .95, .33), (.42, .07, .03), .02))                # backguard
        return d
    door = lambda p: S.rbox(p, V(0, .42, -.36), (.38, .3, .015), .02)
    window = lambda p: S.rbox(p, V(0, .4, -.38), (.27, .17, .01), .03)
    handle = lambda p: cyl_x(p, V(0, .66, -.42), .018, .33, .01)
    knobs = lambda p: union(*[cyl_z(p, V(x, .81, -.37), .04, .025, .01) for x in (-.3, -.15, .15, .3)])
    top = lambda p: S.rbox(p, V(0, .9, -.02), (.42, .006, .34), .005)
    burners = lambda p: union(*[S.cylinder(p, V(x, .91, z), .11, .008, .004) for x in (-.2, .2) for z in (-.15, .15)])
    grate = lambda p: union(*[S.torus(p, V(x, .925, z), .09, .012) for x in (-.2, .2) for z in (-.15, .15)])
    return turned([Part(body, col, spec=.6, rough=.25),
                   Part(door, darker(col, .95), spec=.6, rough=.25),
                   Part(window, (20, 20, 24), spec=1, rough=.05),
                   Part(handle, CHROME, spec=1, rough=.08),
                   Part(knobs, (40, 40, 44), spec=.5, rough=.3),
                   Part(top, (30, 30, 34), spec=.9, rough=.1),
                   Part(burners, (55, 55, 60), spec=.3, rough=.5),
                   Part(grate, (70, 30, 25), spec=.4, rough=.4)], .45)


@model("toaster", aspect=1.15)
def m_toaster(col, inst=None):
    col = col or (200, 203, 210)

    def body(p):
        d = S.rbox(p, V(0, .36, 0), (.5, .34, .3), .14)
        for z in (-.1, .1):
            d = np.maximum(d, -S.rbox(p, V(0, .72, z), (.34, .1, .035), .01))           # slots
        return d

    def toast(p):
        d = 1e9
        for z in (-.1, .1):
            d = np.minimum(d, S.rbox(p, V(0, .75, z), (.3, .1, .025), .02))
            d = np.minimum(d, S.ellipsoid(p, V(0, .83, z), V(.3, .1, .025)))
        return d
    lever = lambda p: S.rbox(p, V(.52, .5, 0), (.05, .025, .05), .02)
    dial = lambda p: cyl_z(p, V(.25, .2, -.3), .05, .02, .01)
    base = lambda p: S.rbox(p, V(0, .02, 0), (.48, .02, .28), .02)
    return [Part(body, col, spec=1, rough=.1),
            Part(toast, (205, 145, 70), spec=.1, rough=.9, tex="pores"),
            Part(lever, BLACK, spec=.5, rough=.3),
            Part(dial, BLACK, spec=.5, rough=.3),
            Part(base, BLACK, rough=.6)]


# ---------------- electronics ----------------
@model("tv", aspect=1.55)
def m_tv(col, inst=None):
    col = col or (42, 42, 48)
    panel = lambda p: S.rbox(p, V(0, .585, 0), (.775, .415, .035), .02)
    screen = lambda p: S.rbox(p, V(0, .595, -.035), (.73, .37, .006), .01)
    glare = lambda p: np.maximum(S.rbox(p, V(0, .595, -.038), (.73, .37, .006), .01),
                                 np.abs((p[:, 0] - .35) + (p[:, 1] - .6) * .8) - .08)
    stand = lambda p: np.minimum(S.rbox(p, V(0, .1, .02), (.05, .08, .02), .01),
                                 S.rbox(p, V(0, .015, .02), (.32, .015, .12), .01))
    return [Part(panel, col, spec=.8, rough=.15),
            Part(screen, SCREEN, spec=1, rough=.04),
            Part(glare, SCREEN_HI, spec=1, rough=.04),
            Part(stand, darker(col, .9), spec=.7, rough=.2)]


@model("laptop", aspect=1.3)
def m_laptop(col, inst=None):
    col = col or (190, 193, 200)
    tilt = .22
    hinge = V(0, .05, .38)

    def lidp(p):
        return rot_x(p - hinge, tilt)          # lid frame: lid rises along local +y, leaning back
    base = lambda p: S.rbox(p, V(0, .025, 0), (.62, .025, .4), .02)
    keys = lambda p: np.maximum(S.rbox(p, V(0, .052, .1), (.52, .005, .2), .003),
                                -np.minimum(np.abs((p[:, 0] + .01) % .08 - .04) - .032,
                                            np.abs((p[:, 2] - .01) % .08 - .04) - .032))
    pad = lambda p: S.rbox(p, V(0, .051, -.24), (.15, .003, .09), .01)
    lid = lambda p: S.rbox(lidp(p), V(0, .42, 0), (.62, .42, .02), .02)
    screen = lambda p: S.rbox(lidp(p), V(0, .44, -.02), (.57, .37, .004), .008)
    return [Part(base, col, spec=.8, rough=.2),
            Part(keys, (40, 40, 45), rough=.6),
            Part(pad, darker(col, .9), spec=.5, rough=.3),
            Part(lid, col, spec=.8, rough=.2),
            Part(screen, SCREEN, spec=1, rough=.04)]


@model("cell phone", aspect=.56)
def m_phone(col, inst=None):
    col = col or (38, 38, 44)
    body = lambda p: S.rbox(p, V(0, .5, 0), (.27, .48, .035), .06)
    screen = lambda p: S.rbox(p, V(0, .5, -.035), (.245, .45, .004), .045)
    icons = [((235, 90, 80), []), ((90, 200, 110), []), ((250, 200, 70), []), ((80, 150, 240), [])]
    k = 0
    for r in range(5):
        for c in range(4):
            icons[(r + c) % 4][1].append((-.165 + c * .11, .84 - r * .12))
            k += 1

    def icon_fn(lst):
        return lambda p: union(*[S.rbox(p, V(x, y, -.04), (.035, .035, .003), .012) for x, y in lst])
    parts = [Part(body, col, spec=.9, rough=.12),
             Part(screen, SCREEN, spec=1, rough=.04)]
    parts += [Part(icon_fn(lst), c, spec=.8, rough=.1) for c, lst in icons]
    parts.append(Part(lambda p: S.sphere(p, V(0, .93, -.04), .012), BLACK, spec=1, rough=.05))
    return turned(parts, .3)


@model("computer mouse", aspect=1.25)
def m_mouse(col, inst=None):
    col = col or (222, 222, 228)
    palm_c = (62, 64, 72) if sum(col) > 300 else (100, 102, 110)

    def body(p):
        # rule: a mouse is a low egg, fuller at the palm end (-x); shown tilted so the two buttons and wheel face us
        d = S.ellipsoid(p, V(-.02, 0, 0), V(.62, .34, .4))
        d = S.smin(d, S.ellipsoid(p, V(-.18, 0, 0), V(.4, .4, .4)), .1)
        return np.maximum(d, -p[:, 1] + .02)
    gap = lambda p: np.where(p[:, 0] > .12, np.abs(p[:, 2]) - .014, 1.0)
    buttons = lambda p: np.maximum(np.maximum(body(p) - .004, .12 - p[:, 0]), -gap(p))
    groove = lambda p: np.maximum(body(p) - .002, np.minimum(np.abs(p[:, 0] - .12) - .012, np.maximum(gap(p), .1 - p[:, 0])))
    wheel = lambda p: S.cylinder(p[:, [1, 2, 0]], V(.3, 0, .24), .065, .022, .01)
    parts = [Part(body, palm_c, spec=.8, rough=.15),
             Part(buttons, col, spec=.8, rough=.15),
             Part(groove, (25, 25, 30), rough=.6),
             Part(wheel, (90, 90, 98) if sum(col) < 300 else (60, 60, 66), spec=.4, rough=.4)]
    return tilted(parts, .5, lift=.2)


@model("tv remote", aspect=1.8)
def m_remote(col, inst=None):
    col = col or (48, 48, 54)
    # built lying flat along x (top face +y, thickness .14), then tilted toward the viewer
    body = lambda p: S.rbox(p, V(0, .07, 0), (.9, .07, .28), .06)

    def btn(x, z, r=.045):
        return lambda p: S.cylinder(p, V(x, .15, z), r, .02, .01)
    greys = lambda p: union(*[S.cylinder(p, V(x, .15, z), .045, .02, .01) for x in (-.65, -.5, -.35) for z in (-.12, 0, .12)])
    dpad = lambda p: S.torus(p, V(.2, .15, 0), .14, .035)
    ok = lambda p: S.cylinder(p, V(.2, .15, 0), .07, .02, .01)
    vol = lambda p: union(*[S.rbox(p, V(-.12, .15, z), (.1, .02, .04), .02) for z in (-.14, .14)])
    parts = [Part(body, col, spec=.7, rough=.25),
             Part(greys, (150, 152, 160), spec=.5, rough=.3),
             Part(dpad, (180, 182, 190), spec=.6, rough=.25),
             Part(ok, (80, 140, 230), spec=.6, rough=.2),
             Part(vol, (150, 152, 160), spec=.5, rough=.3),
             Part(btn(.72, .14, .05), (220, 50, 45), spec=.6, rough=.2)]
    return tilted(parts, 1.0, lift=.33)


@model("computer keyboard", aspect=3.0)
def m_keyboard(col, inst=None):
    col = col or (55, 57, 64)
    base = lambda p: S.rbox(p, V(0, .06, 0), (1.5, .06, .5), .04)

    def keys(p):
        d = S.rbox(p, V(0, .14, 0), (1.42, .04, .43), .01)
        gx = np.abs((p[:, 0] + 1.42) % .177 - .0885) - .07
        gz = np.abs((p[:, 2] + .43) % .172 - .086) - .066
        d = np.maximum(d, np.maximum(gx, gz) * .9)
        return np.maximum(d, -S.rbox(p, V(-.1, .14, -.344), (.62, .1, .086)))         # space bar slot
    space = lambda p: S.rbox(p, V(-.1, .14, -.344), (.55, .04, .066), .015)
    return tilted([Part(base, darker(col, .8), spec=.5, rough=.3),
                   Part(keys, col if sum(col) > 300 else darker(col, 1.4), spec=.4, rough=.35),
                   Part(space, col if sum(col) > 300 else darker(col, 1.4), spec=.4, rough=.35)], .95, lift=.45)


# ---------------- small objects ----------------
@model("book", aspect=1.45)
def m_book(col, inst=None):
    cover = col or (180, 50, 50)
    # rule: an open book on a slant: two cover boards, page blocks curling up from the spine (gull-wing top edge)
    def covers(p):
        d = 1e9
        for sgn in (-1, 1):
            q = rot_z(p * V(sgn, 1, 1), -.06)
            d = np.minimum(d, S.rbox(q, V(.37, .012, 0), (.37, .012, .5), .008))
        return d

    def pages(p):
        d = 1e9
        for sgn in (-1, 1):
            q = rot_z(p * V(sgn, 1, 1), -.06)
            x = np.clip(q[:, 0] / .7, 0, 1)
            top = .05 + .17 * np.sin(np.pi * (x ** .55)) ** .8 * (1 - .35 * x)
            blk = S.rbox(q, V(.355, .14, 0), (.345, .14, .48), .005)
            d = np.minimum(d, np.maximum(blk, (q[:, 1] - top) * .6))
        return d
    ribbon = lambda p: S.rbox(p, V(.05, .02, -.52), (.025, .03, .05), .005)
    parts = [Part(covers, cover, spec=.3, rough=.5),
             Part(pages, (250, 246, 232), rough=.85),
             Part(ribbon, (200, 40, 50), rough=.6)]
    return tilted(parts, .6, lift=.3)


@model("clock", aspect=.92)
def m_clock(col, inst=None):
    rim = col or (55, 55, 62)
    C = V(0, .52, 0)
    frame = lambda p: np.maximum(cyl_z(p, C, .46, .06, .04), -cyl_z(p, C - V(0, 0, .06), .4, .03))
    face = lambda p: cyl_z(p, C, .41, .03)

    def ticks(p):
        q = p - C
        d = 1e9
        for i in range(12):
            a = i * np.pi / 6
            qq = rot_z(q, a)
            big = i % 3 == 0
            d = np.minimum(d, S.rbox(qq, V(0, .34, -.035), (.018 if big else .01, .045 if big else .03, .006), .004))
        return d

    def hands(p):
        q = p - C
        h = S.rbox(rot_z(q, -2.1), V(0, .1, -.045), (.022, .13, .006), .015)
        m = S.rbox(rot_z(q, .55), V(0, .14, -.05), (.014, .19, .005), .01)
        return union(h, m, cyl_z(p, C - V(0, 0, .055), .03, .012, .006))
    return [Part(frame, rim, spec=.8, rough=.2),
            Part(face, (250, 248, 240), spec=.3, rough=.5),
            Part(ticks, BLACK, rough=.5),
            Part(hands, BLACK, spec=.5, rough=.3),
            Part(lambda p: S.rbox(rot_z(p - C, -1.0), V(0, .12, -.05), (.006, .25, .004)), (210, 40, 40))]


@model("vase", aspect=.55)
def m_vase(col, inst=None):
    col = col or (60, 110, 190)
    ys = np.linspace(0, 1, 80)
    rs = (.1 + .17 * np.exp(-((ys - .38) / .28) ** 2) + .055 * np.exp(-((ys - 1) / .08) ** 2)
          - .03 * np.exp(-((ys - .82) / .1) ** 2))

    def body(p):
        d = lathe(p, ys, rs) * .9
        return np.maximum(d, -S.cylinder(p, V(0, 1.0, 0), .1, .12))
    band = lambda p: np.maximum(lathe(p, ys, rs + .01) * .9, np.abs(p[:, 1] - .42) - .035)
    return [Part(body, col, spec=.9, rough=.1),
            Part(band, (245, 235, 200), spec=.9, rough=.1)]


@model("scissors", aspect=1.0)
def m_scissors(col, inst=None):
    col = col or (235, 100, 40)
    # rule: scissors stand in the picture plane: two finger loops below, two crossed blades above, open in a V
    piv = V(0, .5, 0)
    open_a = .42

    def blade(s):
        def f(p):
            q = rot_z(p - piv, s * open_a)
            d2 = poly2d(q[:, 0], q[:, 1], [(-.07, -.05), (.075, -.02), (.045, .42), (0, .47), (-.04, .42)])
            return extrude(d2, q[:, 2] - s * .012, .011, .004)
        return f

    def loops(p):
        d = 1e9
        for s in (-1, 1):
            q = rot_z(p - piv, s * open_a)
            ctr = V(s * .09, -.3, 0)
            ql = (q - ctr) * V(1, .8, 1)
            ring = np.sqrt((np.sqrt(ql[:, 0] ** 2 + ql[:, 1] ** 2) - .12) ** 2 + (q[:, 2] - s * .012) ** 2) - .035
            arm = S.capsule(q, (0, 0, s * .012), (s * .06, -.18, s * .012), .04)
            d = np.minimum(d, np.minimum(ring * .8, arm))
        return d
    screw = lambda p: cyl_z(p, piv, .028, .035, .01)
    return [Part(lambda p: np.minimum(blade(1)(p), blade(-1)(p)), (175, 180, 192), spec=1, rough=.12),
            Part(loops, col, spec=.6, rough=.25),
            Part(screw, (120, 122, 130), spec=1, rough=.1)]


@model("tie", aspect=.38)
def m_tie(col, inst=None):
    col = col or (170, 30, 45)
    shape = [(-.07, .97), (.07, .97), (.05, .85), (-.05, .85)]
    blade_pts = [(-.05, .85), (.05, .85), (.17, .14), (0, .02), (-.17, .14)]

    def tie2d(p):
        knot = poly2d(p[:, 0], p[:, 1], shape)
        blade = poly2d(p[:, 0], p[:, 1], blade_pts)
        return knot, blade

    def body(p):
        knot, blade = tie2d(p)
        # rule: silk blade is thicker along its centre line (rounded cross-section), the knot is a plump wedge
        h = .018 + .035 * np.clip(1 - np.abs(p[:, 0]) / .17, 0, 1)
        d = np.minimum(extrude(blade, p[:, 2], h, .012) * .85, extrude(knot, p[:, 2] + .01, .05, .03))
        return d
    stripe = lambda p: np.maximum(body(p) - .004, np.abs(((p[:, 1] - p[:, 0] * .8) % .16) - .08) - .022)
    return [Part(body, col, spec=.5, rough=.3),
            Part(stripe, (235, 205, 120) if sum(col) < 600 else (60, 60, 120), spec=.5, rough=.3)]


# ---------------- bags ----------------
@model("backpack", aspect=.78)
def m_backpack(col, inst=None):
    col = col or (60, 110, 190)
    dark = darker(col, .7)

    def body(p):
        d = S.rbox(p, V(0, .45, .02), (.33, .42, .2), .16)
        d = S.smin(d, S.ellipsoid(p, V(0, .78, .02), V(.32, .16, .2)), .08)
        return d
    pocket = lambda p: S.rbox(p, V(0, .27, -.2), (.25, .17, .07), .07)
    straps = lambda p: union(*[S.capsule(p, (x, .82, .22), (x * 1.2, .12, .24), .045) for x in (-.2, .2)])
    handle = lambda p: S.torus(p[:, [0, 2, 1]], V(0, .02, .92), .08, .02)
    zip_ = lambda p: union(np.maximum(S.torus(p[:, [0, 2, 1]] * V(1, 1, 1), V(0, -.02, .55), .38, .012),
                                      p[:, 1] - .58) * .8,
                           S.rbox(p, V(0, .41, -.27), (.2, .008, .01), .005))
    pulls = lambda p: union(S.rbox(p, V(.16, .37, -.28), (.015, .04, .01), .008),
                            S.rbox(p, V(.3, .7, -.19), (.015, .04, .01), .008))
    return turned([Part(body, col, spec=.15, rough=.75, tex="plaster"),
                   Part(pocket, dark, spec=.15, rough=.75, tex="plaster"),
                   Part(straps, (40, 40, 45), rough=.7),
                   Part(handle, (40, 40, 45), rough=.7),
                   Part(zip_, (40, 40, 45), rough=.6),
                   Part(pulls, (225, 228, 235), spec=1, rough=.1)], .45)


@model("handbag", aspect=1.15)
def m_handbag(col, inst=None):
    col = col or (150, 60, 50)

    def body(p):
        d2 = poly2d(p[:, 0], p[:, 1], [(-.5, 0.02), (.5, 0.02), (.4, .58), (-.4, .58)])
        return extrude(d2, p[:, 2], .17, .09)
    flap = lambda p: np.maximum(extrude(poly2d(p[:, 0], p[:, 1], [(-.42, .58), (.42, .58), (.3, .3), (-.3, .3)]),
                                        p[:, 2] + .18, .02, .015), -body(p) - .0)
    handles = lambda p: union(*[np.maximum(S.torus(p[:, [0, 2, 1]], V(0, z, .55), .28, .03), .6 - p[:, 1]) for z in (-.08, .08)])
    clasp = lambda p: S.rbox(p, V(0, .33, -.21), (.05, .04, .02), .015)
    return [Part(body, col, spec=.6, rough=.3),
            Part(flap, darker(col, .85), spec=.6, rough=.3),
            Part(handles, darker(col, .7), spec=.5, rough=.35),
            Part(clasp, (225, 185, 80), spec=1, rough=.1)]


@model("suitcase", aspect=.6)
def m_suitcase(col, inst=None):
    col = col or (70, 90, 120)

    def shell(p):
        d = S.rbox(p, V(0, .4, 0), (.3, .34, .14), .07)
        ribs = np.abs((p[:, 0] + .05) % .2 - .1) - .015
        return d + .006 * (ribs < 0) * (np.abs(p[:, 2]) > .1)
    handle = lambda p: union(*[S.rbox(p, V(x, .87, .07), (.015, .14, .015), .008) for x in (-.17, .17)] +
                             [S.rbox(p, V(0, .99, .07), (.2, .025, .025), .02)])
    side = lambda p: S.rbox(p, V(0, .5, -.15), (.1, .02, .02), .015)
    wheels = lambda p: union(*[cyl_x(p, V(x, .035, z), .035, .02, .01) for x in (-.24, .24) for z in (-.09, .09)])
    zipper = lambda p: np.maximum(S.rbox(p, V(0, .4, 0), (.305, .345, .145), .07), np.abs(p[:, 2]) - .008)
    return turned([Part(lambda p: shell(p) * .9, col, spec=.85, rough=.15),
                   Part(handle, (40, 40, 45), spec=.6, rough=.3),
                   Part(side, (40, 40, 45), spec=.5, rough=.3),
                   Part(wheels, BLACK, rough=.6),
                   Part(zipper, (40, 40, 45), rough=.6)], .6)


# ---------------- night wave (render3d) ----------------
@model("throne", aspect=.8)
def m_throne(col, inst=None):
    """critic: the throne was a family model (a little white house). A throne: a tall gilded back with a pointed crest,
    a broad seat with a red cushion, carved arms, on a low dais step"""
    gold = col or (205, 160, 55)
    red = (150, 25, 35)
    back = lambda p: np.minimum(S.rbox(p, V(0, .62, .14), (.3, .36, .045), .02),
                                S.capsule(p, (0, .98, .14), (0, 1.0, .14), .07))
    seat = lambda p: S.rbox(p, V(0, .3, -.02), (.32, .06, .2), .02)
    legs = lambda p: S.rbox(p, V(0, .14, -.02), (.3, .12, .18), .015)
    arms = lambda p: np.minimum(S.rbox(p, V(-.33, .45, -.04), (.04, .1, .19), .02), S.rbox(p, V(.33, .45, -.04), (.04, .1, .19), .02))
    cushion = lambda p: np.minimum(S.rbox(p, V(0, .39, -.04), (.26, .035, .16), .03), S.rbox(p, V(0, .63, .09), (.22, .26, .02), .02))
    dais = lambda p: S.rbox(p, V(0, .02, 0), (.42, .02, .3), .01)
    return [Part(back, gold, spec=.8, rough=.25, metal=.6), Part(seat, gold, spec=.8, rough=.25, metal=.6),
            Part(legs, gold, spec=.7, rough=.3, metal=.5), Part(arms, gold, spec=.8, rough=.25, metal=.6),
            Part(cushion, red, rough=.85), Part(dais, (120, 25, 30), rough=.9)]


@model("fireplace", "hearth", aspect=1.3)
def m_fireplace(col, inst=None):
    """critic: the fireplace was a little lit house. A brick hearth: a wide brick body with a dark arched opening, a
    stone mantel shelf, logs and a glowing fire inside (emissive: at night it lights the room)"""
    brick = col or (125, 62, 46)

    def body(p):
        d = S.rbox(p, V(0, .45, .1), (.62, .45, .14), .01)
        hole = np.minimum(S.rbox(p, V(0, .25, -.05), (.32, .25, .2), .0), S.cylinder(rot_x(p - V(0, .5, -.05), math.pi / 2), V(0, 0, 0), .32, .2))
        return np.maximum(d, -hole)
    inner = lambda p: S.rbox(p, V(0, .3, .2), (.33, .3, .02), .0)
    mantel = lambda p: S.rbox(p, V(0, .93, .06), (.7, .035, .2), .01)
    logs = lambda p: np.minimum(S.capsule(p, (-.2, .06, .05), (.2, .08, .08), .045), S.capsule(p, (-.15, .1, .12), (.18, .05, .0), .04))
    fire = lambda p: np.minimum(S.ellipsoid(p, V(-.05, .22, .07), V(.1, .17, .06)), S.ellipsoid(p, V(.09, .18, .06), V(.08, .12, .05)))
    return [Part(body, brick, rough=.9, tex="tiles"), Part(inner, (30, 22, 20), rough=1.0), Part(mantel, (200, 192, 178), rough=.6, tex="stone"),
            Part(logs, (90, 55, 30), rough=.9, tex="bark"), Part(fire, (255, 150, 50), emit=1.0)]


CUR_SCENE = [None]   # (time, weather) of the scene being built (set by plot3d), read by m_window


@model("window", aspect=.9)
def m_window(col, inst=None):
    """night wave (critic R25 "a hot cup of tea next to a rainy window"): a four-pane sash window whose glass shows the
    outside - sky, hills, trees - in the scene's time and weather (rain streaks and drops on the glass, snow, a night
    sky with stars). The family model was a lattice with nothing behind it."""
    from .world import lin as _lin, vnoise as _vn
    if CUR_SCENE[0] is None:   # knob winmodel=0: the generator family's window, as before
        from pydraw.open_vocab import family_model
        fm = family_model("window")
        if fm:
            return fm[0](col, inst)
    fc = col or (236, 234, 226)
    w, h = .45, .5
    tod, wx = CUR_SCENE[0] or ("day", None)

    def frame(p):
        d = S.rbox(p, V(0, h, 0), (w, h, .04), .01)
        for sx in (-1, 1):
            for sy in (-1, 1):
                d = np.maximum(d, -S.rbox(p, V(sx * w * .5, h + sy * h * .47, -.02), (w * .44, h * .43, .08)))
        return d
    glass = lambda p: S.rbox(p, V(0, h, .025), (w * .97, h * .97, .006))
    sill = lambda p: S.rbox(p, V(0, .01, -.06), (w * 1.15, .02, .09), .005)

    def view(q, base, seed):
        u = (q[:, 0] / (2 * w)) + .5
        v = q[:, 1] / (2 * h)
        sky = _lin((175, 205, 235)) * (1 - v[:, None]) + _lin((95, 150, 220)) * v[:, None]
        hill = v < .32 + .06 * np.sin(u * 7 + 1)
        tree = v < .22 + .08 * np.abs(np.sin(u * 23))
        if tod == "night":
            sky = _lin((20, 28, 60)) * (1 - v[:, None]) + _lin((6, 10, 28)) * v[:, None]
            sky[_vn(u * 120, v * 120, 77) > .93] = _lin((230, 230, 245))
        elif tod == "sunset":
            sky = _lin((250, 170, 110)) * (1 - v[:, None]) + _lin((120, 100, 160)) * v[:, None]
        if wx in ("rain", "storm"):
            sky = sky * .3 + _lin((150, 156, 165)) * .7
        if wx == "snow":
            sky = sky * .5 + _lin((205, 210, 220)) * .5
        land = _lin((110, 150, 95)) if wx != "snow" else _lin((232, 236, 244))
        sky[hill] = land * (.35 if tod == "night" else 1)
        sky[tree] = (_lin((60, 100, 60)) if wx != "snow" else _lin((200, 210, 220))) * (.35 if tod == "night" else 1)
        if wx in ("rain", "storm"):
            st = (np.sin((u * 60 + v * 18) * 2.1) > .97) & (_vn(u * 40, v * 8, 81) > .45)
            sky[st] = sky[st] * .4 + _lin((230, 234, 240)) * .6
            dr = _vn(u * 70, v * 70, 83) > .88
            sky[dr] = _lin((240, 244, 250))
        elif wx == "snow":
            sky[_vn(u * 80, v * 80, 85) > .9] = _lin((250, 250, 252))
        return sky * 1.6
    return [Part(frame, fc, spec=.3, rough=.5), Part(glass, (150, 190, 220), spec=.6, rough=.1, tex=view, emit=.35),
            Part(sill, fc, spec=.3, rough=.5)]
