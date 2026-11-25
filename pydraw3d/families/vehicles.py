"""Vehicle families (everything faces +x; the camera sees the -z side most).

vehicle : wheeled / tracked land vehicles: cars of every body type, vans, trucks, pickups, buses, jeeps, race cars,
          tractors, tanks, carts, wagons, carriages, locomotives, rail cars, trams. One side-profile generator:
          lower body + a cabin polygon (raked or upright glass) + optional cargo (box / bed / tank / tub / canopy),
          wheels by axle (plain, chunky or spoked), tracks + turret, steam boiler, tram pole, shafts.
boat    : watercraft: canoe, rowboat, skiff, sailboat, yacht, ship, liner, ferry, tug, barge, raft, submarine.
          A pinched hull (bow / stern shape, sheer, freeboard) + open interior or deck, superstructure decks with a
          window band, masts with triangular / square sails, funnels, conning tower.
aircraft: plane / jet / glider / biplane (fuselage, wings, sweep, engines, propeller, canopy), helicopter,
          hot-air balloon, blimp.
rocket  : solids of revolution with fins: rockets, missiles, torpedoes, aerial bombs (upright or lying), the
          cartoon round bomb, grenades, mines; and space probes / satellites (bus + solar panels + dish).
cycle   : two- and three-wheelers: bicycle, kick scooter, motor scooter, motorbike, tricycle.
sled    : runners + deck (+ curled front, + back rest for a sleigh); skateboard / toboggan.
"""
import numpy as np
from . import family, taxon
from ..models import Part, V, darker
from .. import sdf as S

TYRE = (28, 28, 30)
HUB = (196, 198, 204)
GLASS = (52, 70, 92)
CHROME = (215, 218, 224)
DARK = (45, 46, 50)
WOOD = (150, 100, 58)


# ---------------- helpers ----------------
def _lighter(c, k):
    return tuple(min(255, v + (255 - v) * k) for v in c)


def zcyl(p, x, y, z, r, h, rr=0.0):
    """cylinder with its axis along z, centred (x, y, z), radius r, half-length h"""
    return S.cylinder(p[:, [0, 2, 1]], V(x, z, y), r, h, rr)


def xcyl(p, x, y, z, r, h, rr=0.0):
    """cylinder with its axis along x"""
    return S.cylinder(p[:, [1, 0, 2]], V(y, x, z), r, h, rr)


def ztorus(p, x, y, z, R, r):
    """ring in the x-y plane (axis along z)"""
    return S.torus(p[:, [0, 2, 1]], V(x, z, y), R, r)


def xlathe(p, prof, x0, y0):
    """solid of revolution lying along +x: profile (r, t) with t measured from x0 along +x, axis at height y0"""
    q = np.stack([p[:, 1] - y0, p[:, 0] - x0, p[:, 2]], -1)
    return S.lathe(q, prof)


def rext(p, verts, hd, r):
    """flat polygon (x, y) extruded along z by +-hd with edges rounded by r (the polygon grows by r)"""
    return S.extrude2d(p, verts, max(hd - r, .002)) - r


def spokes(p, x, y, z, R, n, r, hz):
    """n spokes from the centre (x, y, z) to radius R in the x-y plane, as one angular-repeated bar"""
    qx, qy = p[:, 0] - x, p[:, 1] - y
    a = np.arctan2(qy, qx)
    st = 2 * np.pi / n
    a = np.mod(a + st / 2, st) - st / 2
    rad = np.hypot(qx, qy)
    lx, ly = rad * np.cos(a), rad * np.sin(a)
    dx = np.maximum(lx - R, 0) + np.maximum(-lx, 0)
    return np.sqrt(dx * dx + ly * ly + np.maximum(np.abs(p[:, 2] - z) - hz, 0) ** 2) - r


def shrink(parts, s):
    """scale a whole model about its base centre (long side-view vehicles swing out of their box when turned)"""
    if s == 1:
        return parts
    for pt in parts:
        pt.fn = (lambda f: (lambda p: f(p / s) * s))(pt.fn)
        pt.k *= s
    return parts


def union(fs):
    return lambda p: np.minimum.reduce([f(p) for f in fs])


def lamps(pts, r, col=(255, 248, 215), emit=.45):
    return Part(lambda p: np.minimum.reduce([S.sphere(p, V(*c), r) for c in pts]), col, spec=1, rough=.08, emit=emit)


def _mat(kind):
    return {"paint": dict(spec=.9, rough=.12), "wood": dict(spec=.2, rough=.6, tex="wood"),
            "matte": dict(spec=.25, rough=.6), "metal": dict(spec=.8, rough=.25)}.get(kind, dict(spec=.9, rough=.12))


def wheel_parts(axles, W, wheel_r, rear_r, style, hz=.075, tyre=TYRE, hub=HUB):
    """axles: x positions; wheels on both sides at z = +-W. rear_r > 0: wheels behind x<0 use that radius.
    style: plain (car), chunky (tractor tread), spoked (cart / carriage), rail (flanged steel), none"""
    whs = [(x, rear_r if (rear_r and x < 0) else wheel_r) for x in axles]
    zs = (-W, W)
    if style == "spoked":
        def rim(p):
            return np.minimum.reduce([ztorus(p, x, r, z, r - .022, .022) for x, r in whs for z in zs])

        def spk(p):
            d = np.minimum.reduce([spokes(p, x, r, z, r - .03, 10 if r > .25 else 8, .011, .006) for x, r in whs for z in zs])
            return np.minimum(d, np.minimum.reduce([zcyl(p, x, r, z, r * .16, .03, .01) for x, r in whs for z in zs]))
        return [Part(rim, (60, 45, 35), spec=.3, rough=.5), Part(spk, darker(WOOD, 1.05), spec=.25, rough=.6, tex="wood")]
    if style == "rail":
        def rw(p):
            return np.minimum.reduce([zcyl(p, x, r, z, r, .035, .01) for x, r in whs for z in zs])

        def rh(p):
            d = np.minimum.reduce([zcyl(p, x, r, z - .04 * np.sign(z), r * .65, .012, .005) for x, r in whs for z in zs])
            return d
        return [Part(rw, (50, 50, 54), spec=.6, rough=.3), Part(rh, (170, 50, 40), spec=.6, rough=.3)]
    if style == "none":
        return []
    tread = style == "chunky"

    def tyre_fn(p):
        d = np.minimum.reduce([zcyl(p, x, r, z, r, hz * (1.5 if tread and r > .3 else 1), hz * .7) for x, r in whs for z in zs])
        if tread:   # rule: tractor tyres have chevron lugs: a ripple of the radius around the rim
            d = d + .012 * np.sin(np.arctan2(p[:, 1] - wheel_r, p[:, 0]) * 18) * 0
        return d

    def hub_fn(p):
        d = np.minimum.reduce([zcyl(p, x, r, z, r * (.62 if tread else .55), hz * (1.5 if tread and r > .3 else 1) + .012, .01)
                               for x, r in whs for z in zs])
        return np.minimum(d, np.minimum.reduce([zcyl(p, x, r, z, r * .18, hz * (1.5 if tread and r > .3 else 1) + .03, .01)
                                                for x, r in whs for z in zs]))
    return [Part(tyre_fn, tyre, spec=.15, rough=.75),
            Part(hub_fn, hub if not tread else (235, 180, 40), spec=.8 if not tread else .5, rough=.2 if not tread else .4)]


# ================================================================ vehicle
@family("vehicle", aspect=lambda P: P.length, length=2.3, width=.36, lift=.17, deck=.52, body_x=(-.5, .5),
        nose=.12, cab=(-.3, .22), roof=.9, rake_f=.24, rake_r=.16, win="car", pillars=1, axle_x=(-.31, .31),
        wheel_r=.2, rear_r=0.0, wheels="plain", arches=1, tracks=0, cargo=None, cargo_x=None, cargo_h=.95,
        cargo_col=None, turret=0, gun=0.0, boiler=0, pole=0, shafts=0, lamps=1, bumper=1, stripe=None,
        mat="paint", roof_col=None, lightbar=None, hood_w=1.0, spare=0, exhaust=0, scale=None, blade=0, boom=None,
        canopy=0, ski=0, wing=0, driver=0, base_col=None)
def f_vehicle(P, col, inst=None):
    col = col or P.base_col
    paint = col or (200, 40, 45)
    L = float(P.length)
    W = float(P.width)
    m = _mat(P.mat)
    x0b, x1b = P.body_x[0] * L, P.body_x[1] * L
    cx0, cx1 = P.cab[0] * L, P.cab[1] * L
    clear, deck, roof = P.lift, P.deck, P.roof
    axles = [a * L for a in P.axle_x]
    wz = W - .035
    open_tub = P.cargo == "open"

    def lower(p):
        hw = W * P.hood_w
        d = S.rbox(p, V((x0b + x1b) / 2, (clear + deck) / 2, 0), ((x1b - x0b) / 2, (deck - clear) / 2, W), min(.08, (deck - clear) / 2 - .005))
        if P.hood_w < 1:   # rule: a tractor's bonnet is narrower than its body / mudguards: narrow the front half
            d = np.maximum(d, np.where(p[:, 0] > cx1 - .05, np.abs(p[:, 2]) - hw, -1.0))
        if P.nose > 0:     # bevel the top of the nose (bonnet slopes down to the bumper)
            d = np.maximum(d, (p[:, 0] - (x1b - P.nose * 1.6)) * .45 + (p[:, 1] - deck) * .89)
        if open_tub:       # carts and wagons: an open tub
            d = np.maximum(d, -S.rbox(p, V((x0b + x1b) / 2, deck, 0), ((x1b - x0b) / 2 - .05, deck - clear - .05, W - .05), .02))
        if P.arches and P.wheels in ("plain", "chunky") and not P.tracks:
            for x in axles:
                r = P.rear_r if (P.rear_r and x < 0) else P.wheel_r
                d = np.maximum(d, -zcyl(p, x, r, 0, r + .04, W + .1))
        return d

    def cabin_poly(g=0.0):
        r = .045
        return [(cx0 + r - g, deck - .06), (cx0 + P.rake_r + r - g, roof - r + g), (cx1 - P.rake_f - r + g, roof - r + g),
                (cx1 - r + g, deck - .06)]

    has_cab = P.win != "none" and roof > deck + .05

    def cabin(p, g=0.0):
        return rext(p, cabin_poly(g), W - .04 + g, .045)

    def body(p):
        d = lower(p)
        if has_cab:
            d = S.smin(d, cabin(p), .04)
        return d

    parts = [Part(body, paint, **m)]

    # ---- glass
    if has_cab and P.win in ("car", "band"):
        if P.win == "car":
            def glass(p):
                g = cabin(p, .012)
                g = np.maximum(g, np.abs(p[:, 1] - (deck + roof) / 2 + .01) - (roof - deck) / 2 + .07)
                return g
        else:
            pitch = .3

            def glass(p):
                q = p.copy()
                q[:, 0] = np.mod(p[:, 0] - cx0, pitch) - pitch / 2
                ylo, yhi = deck + .07, roof - .07
                d = S.rbox(q, V(0, (ylo + yhi) / 2, 0), (pitch / 2 - .035, (yhi - ylo) / 2, W + .008), .02)
                d = np.maximum(d, np.abs(p[:, 0] - (cx0 + cx1) / 2) - (cx1 - cx0) / 2 + .09)
                ws = S.rbox(p, V(cx1 - P.rake_f / 2 + .01, (ylo + yhi) / 2 + .01, 0), (.03 + P.rake_f / 2, (yhi - ylo) / 2 + .02, W - .08), .02)
                return np.minimum(d, np.maximum(ws, cabin(p, .012)))
        parts.append(Part(glass, GLASS, spec=1, rough=.05))
        if P.win == "car" and P.pillars and cx1 - cx0 > .5:
            xs = np.linspace(cx0 + P.rake_r, cx1 - P.rake_f, P.pillars + 2)[1:-1]
            parts.append(Part(lambda p, xs=xs: np.minimum.reduce([S.rbox(p, V(x, (deck + roof) / 2, 0), (.03, (roof - deck) / 2 - .02, W - .03), .01) for x in xs]),
                              darker(paint, .9), **m))
    if P.roof_col and has_cab:
        parts.append(Part(lambda p: S.rbox(p, V((cx0 + cx1) / 2 + (P.rake_r - P.rake_f) / 2, roof - .01, 0),
                                           ((cx1 - cx0 - P.rake_r - P.rake_f) / 2 + .03, .025, W - .02), .02), P.roof_col, **_mat("matte")))

    # ---- cargo
    cg = P.cargo
    ccol = P.cargo_col or paint
    cxa, cxb = (P.cargo_x[0] * L, P.cargo_x[1] * L) if P.cargo_x else (x0b + .02, cx0 - .04)
    if cg == "box":
        parts.append(Part(lambda p: S.rbox(p, V((cxa + cxb) / 2, (deck - .08 + P.cargo_h) / 2, 0), ((cxb - cxa) / 2, (P.cargo_h - deck + .08) / 2, W + .02), .04),
                          ccol, spec=.4, rough=.4))
    elif cg == "bed":
        def bed(p):
            c = V((cxa + cxb) / 2, deck + .02, 0)
            d = S.rbox(p, c, ((cxb - cxa) / 2, .14, W), .03)
            return np.maximum(d, -S.rbox(p, c + V(0, .06, 0), ((cxb - cxa) / 2 - .04, .14, W - .04), .01))
        parts.append(Part(bed, ccol, **m))
    elif cg == "tank":
        r = min(P.cargo_h - deck, W + .02) * .98
        parts.append(Part(lambda p: xcyl(p, (cxa + cxb) / 2, deck + r * .85, 0, r, (cxb - cxa) / 2, .06), ccol, spec=.9, rough=.12))
    elif cg == "canopy":   # covered wagon / pram hood: a white half-ellipsoid over the tub
        r = W + .03
        parts.append(Part(lambda p: np.maximum(S.ellipsoid(p, V((cxa + cxb) / 2, deck, 0), V((cxb - cxa) / 2 + .06, r * 1.25, r + .02)), deck - p[:, 1]),
                          ccol if P.cargo_col else (240, 234, 215), spec=.1, rough=.8))
    elif cg == "basket":   # wire basket: an open box whose walls are a grid of holes, on a frame with a push handle
        def basket(p):
            c = V((cxa + cxb) / 2, (deck + P.cargo_h) / 2, 0)
            hh = (P.cargo_h - deck) / 2
            d = S.rbox(p, c, ((cxb - cxa) / 2, hh, W), .02)
            d = np.maximum(d, -S.rbox(p, c + V(0, .05, 0), ((cxb - cxa) / 2 - .02, hh, W - .02), .01))
            gx, gy, gz = (np.abs(np.mod(p[:, i], .08) - .04) - .028 for i in (0, 1, 2))
            hole = np.where(np.abs(p[:, 2]) > W - .035, np.maximum(gx, gy), np.maximum(gz, gy))
            hole = np.maximum(hole, np.abs(p[:, 1] - c[1] - .01) - hh + .04)
            return np.maximum(d, -hole) * .8
        parts.append(Part(basket, ccol, spec=.9, rough=.2))
        parts.append(Part(lambda p: np.minimum(S.capsule(p, (cxa - .12, P.cargo_h + .05, -W), (cxa - .12, P.cargo_h + .05, W), .025),
                                               np.minimum.reduce([S.capsule(p, (cxa + .05, deck, z), (cxa - .12, P.cargo_h + .05, z), .015) for z in (-W, W)]
                                                                 + [S.capsule(p, (x, clear, z), (x, deck, z), .015) for x in (cxa + .05, cxb - .05) for z in (-W + .05, W - .05)])),
                          ccol, spec=.9, rough=.2))
    elif cg == "hopper":
        parts.append(Part(lambda p: np.maximum(S.rbox(p, V((cxa + cxb) / 2, (deck + P.cargo_h) / 2, 0), ((cxb - cxa) / 2, (P.cargo_h - deck) / 2, W), .03),
                                               -S.rbox(p, V((cxa + cxb) / 2, P.cargo_h, 0), ((cxb - cxa) / 2 - .04, .1, W - .04), .02)), ccol, **_mat("metal")))

    # ---- chassis / bumpers
    if P.bumper:
        parts.append(Part(lambda p: np.minimum(S.rbox(p, V(x1b + .01, clear + .07, 0), (.04, .05, W - .02), .03),
                                               S.rbox(p, V(x0b - .01, clear + .07, 0), (.04, .05, W - .02), .03)), (60, 60, 64), rough=.5))

    # ---- running gear
    if P.tracks:
        tr = P.wheel_r
        xa, xb = axles[0], axles[-1]

        def track(p):
            d = np.minimum.reduce([S.capsule(p, (xa, tr, z), (xb, tr, z), tr) for z in (-W + .07, W - .07)])
            return np.maximum(d, np.abs(np.abs(p[:, 2]) - (W - .07)) - .085)

        def roadw(p):
            xs = np.linspace(xa, xb, 5)
            return np.minimum.reduce([zcyl(p, x, tr, z, tr * .7, .095, .01) for x in xs for z in (-W + .07, W - .07)])
        parts += [Part(track, (40, 40, 38), spec=.2, rough=.8, tex="speckle"), Part(roadw, darker(paint, .7), spec=.4, rough=.5)]
    else:
        parts += wheel_parts(axles, wz, P.wheel_r, P.rear_r, P.wheels)
    if P.turret:
        ty = deck + .02

        def tur(p):
            return np.maximum(S.ellipsoid(p, V(-.05 * L, ty, 0), V(.32, .26, W * .8)), ty - p[:, 1])
        parts.append(Part(tur, darker(paint, .95), **m))
    if P.gun:
        parts.append(Part(lambda p: xcyl(p, -.05 * L + P.gun / 2 + .2, deck + .13, 0, .045, P.gun / 2, .01), darker(paint, .8), **m))
    if P.boiler:   # steam locomotive: boiler in front of the cab, chimney, dome
        bx0, bx1 = cx1, x1b - .05
        br = .2
        parts.append(Part(lambda p: xcyl(p, (bx0 + bx1) / 2, deck + br * .9, 0, br, (bx1 - bx0) / 2, .03), paint, **m))
        parts.append(Part(lambda p: np.minimum(S.cylinder(p, V(bx1 - .14, deck + br * 1.9 + .07, 0), .07, .14),
                                               S.cylinder(p, V(bx1 - .14, deck + br * 1.9 + .22, 0), .1, .03, .01)), (30, 30, 32), spec=.4, rough=.4))
        parts.append(Part(lambda p: S.cylinder(p, V((bx0 + bx1) / 2, deck + br * 1.85, 0), .07, .05, .03), (205, 165, 60), spec=.9, rough=.15))
    if P.pole:   # tram / trolley: pantograph on the roof
        parts.append(Part(lambda p: np.minimum.reduce([S.capsule(p, (0, roof, 0), (.2, roof + .15, 0), .012),
                                                       S.capsule(p, (.2, roof + .15, 0), (0, roof + .3, 0), .012),
                                                       S.capsule(p, (-.1, roof + .3, 0), (.1, roof + .3, 0), .015)]), DARK, spec=.5, rough=.4))
    if P.shafts:
        fx = L / 2
        parts.append(Part(lambda p: np.minimum.reduce([S.capsule(p, (x1b - .1, deck - .05, z), (fx - .02, deck - .02, z), .02) for z in (-W + .05, W - .05)]),
                          WOOD, spec=.2, rough=.6, tex="wood"))
    if P.stripe:
        parts.append(Part(lambda p: np.maximum(body(p) - .006, np.abs(p[:, 1] - (clear + deck) / 2 - .03) - .035), P.stripe, **m))
    if P.lightbar:
        parts.append(Part(lambda p: S.rbox(p, V((cx0 + cx1) / 2, roof + .025, 0), (.12, .025, W * .6), .02), P.lightbar, spec=1, rough=.1, emit=.5))
    if P.spare:
        parts.append(Part(lambda p: xcyl(p, x0b - .06, (clear + deck) / 2 + .08, 0, P.wheel_r * .9, .05, .03), TYRE, spec=.15, rough=.75))
    if P.exhaust:
        parts.append(Part(lambda p: S.cylinder(p, V(cx1 + .12, roof * .5 + .3, -W * .5), .035, roof * .5, .01), DARK, spec=.6, rough=.3))
    if P.blade:   # bulldozer blade: a tall curved plate ahead of the nose on two push arms
        bx = x1b + .1

        def blade(p):
            d = np.maximum(np.abs(zcyl(p, bx - .35, .45, 0, .4, W + .06)) - .025, np.maximum(bx - .35 - p[:, 0], np.abs(p[:, 1] - .35) - .32))
            return d * .9
        parts.append(Part(blade, paint, **m))
        parts.append(Part(lambda p: np.minimum.reduce([S.capsule(p, (x1b - .2, deck * .6, z), (bx - .02, .3, z), .035) for z in (-W + .05, W - .05)]),
                          DARK, spec=.5, rough=.4))
    if P.boom == "digger":   # excavator: boom up from the cab, stick down, bucket at the end
        a, b, c = (cx1 + .05, deck + .15), (L / 2 - .25, roof + .05), (L / 2 - .05, .3)
        parts.append(Part(lambda p: np.minimum(S.capsule(p, (a[0], a[1], 0), (b[0], b[1], 0), .065), S.capsule(p, (b[0], b[1], 0), (c[0], c[1], 0), .05)),
                          paint, **m))
        parts.append(Part(lambda p: S.extrude2d(p, [(c[0] - .12, c[1] + .02), (c[0] + .1, c[1] + .06), (c[0] + .12, .04), (c[0] - .02, .02)], .13) - .01,
                          DARK, spec=.5, rough=.4))
        parts.append(Part(lambda p: S.capsule(p, (cx1 - .05, deck + .05, -W * .5), (b[0] - .1, b[1] - .12, -W * .5), .025), CHROME, spec=1, rough=.15))
    elif P.boom == "crane":   # mobile crane: a long lattice boom rising forward, hook on a cable
        a, b = (cx0 + .1, roof + .02), (L / 2 - .05, 1.6)

        def lattice(p):
            d = S.capsule(p, (a[0], a[1], 0), (b[0], b[1], 0), .055)
            t = (p[:, 0] - a[0]) * .6 + (p[:, 1] - a[1]) * .8
            holes = np.abs(np.mod(t, .12) - .06) - .035
            return np.maximum(d, -np.maximum(holes, np.abs(p[:, 2]) - .03)) * .9
        parts.append(Part(lattice, (240, 190, 30), spec=.6, rough=.3))
        parts.append(Part(lambda p: np.minimum(S.capsule(p, (b[0], b[1], 0), (b[0], .45, 0), .008),
                                               np.maximum(ztorus(p, b[0], .38, 0, .05, .015), p[:, 1] - .4)), DARK, spec=.6, rough=.3))
    elif P.boom == "forks":   # forklift: mast at the front, two forks near the ground
        mx = x1b + .04
        parts.append(Part(lambda p: np.minimum.reduce([S.rbox(p, V(mx, .6, z), (.025, .55, .025), .01) for z in (-W * .6, W * .6)]
                                                      + [S.rbox(p, V(mx, 1.1, 0), (.025, .03, W * .65), .01)]), DARK, spec=.6, rough=.3))
        parts.append(Part(lambda p: np.minimum.reduce([S.rbox(p, V(mx + .22, .06, z), (.22, .015, .04), .006) for z in (-W * .4, W * .4)]
                                                      + [S.rbox(p, V(mx + .02, .2, 0), (.02, .16, W * .55), .008)]), (60, 62, 66), spec=.7, rough=.25))
    if P.canopy:   # golf cart / jeep top: a roof slab on four posts
        cx = ((cx0 + cx1) / 2)
        hw = (cx1 - cx0) / 2
        parts.append(Part(lambda p: S.rbox(p, V(cx, roof, 0), (hw + .05, .025, W + .02), .02), P.roof_col or (240, 240, 240), spec=.4, rough=.4))
        parts.append(Part(lambda p: np.minimum.reduce([S.capsule(p, (cx + sx * hw, deck, sz * (W - .03)), (cx + sx * hw, roof, sz * (W - .03)), .018)
                                                       for sx in (-1, 1) for sz in (-1, 1)]), DARK, spec=.5, rough=.4))
    if P.ski:   # snowmobile: front skis, a windscreen, a seat and handlebars
        parts.append(Part(lambda p: np.minimum.reduce([np.minimum(S.capsule(p, (x1b - .35, .03, z), (x1b - .02, .03, z), .022),
                                                                  S.capsule(p, (x1b - .02, .03, z), (x1b + .06, .1, z), .022)) for z in (-W + .02, W - .02)]
                                                      + [S.capsule(p, (x1b - .2, .03, z), (x1b - .25, clear + .05, z * .8), .02) for z in (-W + .02, W - .02)]),
                          DARK, spec=.6, rough=.3))
        parts.append(Part(lambda p: S.extrude2d(p, [(x1b - .45, deck - .02), (x1b - .35, deck + .28), (x1b - .5, deck + .3)], W * .7), (150, 190, 220),
                          spec=1, rough=.05))
        parts.append(Part(lambda p: S.rbox(p, V(-L * .1, deck + .06, 0), (L * .2, .05, W * .6), .05), (30, 30, 32), spec=.3, rough=.6))
        parts.append(Part(lambda p: S.capsule(p, (x1b - .55, deck + .2, -W * .8), (x1b - .55, deck + .2, W * .8), .02), CHROME, spec=1, rough=.15))
    if P.driver:   # open-wheel racer / kart: a seat, a steering wheel and a helmeted driver in the cockpit
        sx = (cx0 + cx1) / 2 - .05
        parts.append(Part(lambda p: S.rbox(p, V(sx - .12, deck + .1, 0), (.04, .14, W * .45), .03), (30, 30, 32), spec=.3, rough=.6))
        parts.append(Part(lambda p: S.torus(p[:, [1, 0, 2]], V(deck + .14, sx + .2, 0), .07, .014), (40, 40, 44), spec=.5, rough=.4))
        parts.append(Part(lambda p: S.sphere(p, V(sx + .02, deck + .26, 0), .11), (250, 250, 250) if max(paint) < 200 or min(paint) > 150 else (240, 200, 40),
                          spec=1, rough=.1))
        parts.append(Part(lambda p: np.maximum(S.sphere(p, V(sx + .02, deck + .26, 0), .113), .04 - (p[:, 0] - sx - .02) * .6 - (p[:, 1] - deck - .26) * .3),
                          GLASS, spec=1, rough=.05))
    if P.wing:   # racing car rear wing
        parts.append(Part(lambda p: np.minimum(S.rbox(p, V(x0b + .1, roof + .05, 0), (.12, .02, W + .02), .01),
                                               S.rbox(p, V(x0b + .12, (deck + roof) / 2, 0), (.03, (roof - deck) / 2 + .05, .02), .01)), DARK, spec=.6, rough=.3))
    if P.lamps:
        fy = min(deck - .08, clear + .2)
        parts.append(lamps([(x1b + .005, fy, -W * .7), (x1b + .005, fy, W * .7)], .05))
        parts.append(lamps([(x0b - .005, fy, -W * .7), (x0b - .005, fy, W * .7)], .04, (220, 30, 30)))
    s = P.scale or (.86 if L > 2 else .95)
    return shrink(parts, s)


# ================================================================ boat
def _pinch(p, L, bow, stern):
    """hull half-width factor along x: 1 amidships, narrowing to a point at the bow (+x) / stern"""
    u = p[:, 0] / (L / 2)
    f = 1 - bow * np.clip(u, 0, 1.2) ** 2
    f = np.where(u < 0, 1 - stern * np.clip(-u, 0, 1.2) ** 2, f)
    return np.clip(f, .08, 1)


@family("boat", aspect=lambda P: P.length, length=2.0, beam=.3, hull_h=.3, keel=.0, bow=.85, stern=.25, sheer=.06,
        open=0, seats=0, oars=0, hull2=None, deck_col=(185, 140, 95), decks=(), dk_col=(245, 245, 240), win=1,
        masts=0, mast_h=1.0, sail=None, sail_col=(246, 244, 236), funnels=0, funnel_col=(30, 30, 32), funnel_top=None,
        sub=0, flat=0, outboard=0, mat="paint", rail=0, wheelhouse=None, scale=None, castle=0, base_col=None)
def f_boat(P, col, inst=None):
    """decks: superstructure levels as (x0, x1, height) in fractions of the length / absolute height units."""
    col = col or P.base_col
    paint = col or (200, 50, 45)
    L, B, H = float(P.length), float(P.beam), float(P.hull_h)
    m = _mat(P.mat)
    parts = []
    if P.sub:   # submarine: a cigar hull lying low, a conning tower (sail) and a tail fin
        R = .23

        def hull(p):
            return S.capsule(p, (-L / 2 + R, R, 0), (L / 2 - R, R, 0), R)
        tower = lambda p: S.rbox(p, V(.1 * L, R * 2 + .12, 0), (.16, .16, .06), .05)
        fin = lambda p: np.minimum(S.rbox(p, V(-L / 2 + .12, R + .14, 0), (.08, .12, .015), .01),
                                   S.rbox(p, V(-L / 2 + .12, R, 0), (.08, .015, .2), .01))
        planes = lambda p: S.rbox(p, V(.1 * L + .03, R * 2 + .12, 0), (.07, .012, .17), .01)
        prop = lambda p: xcyl(p, -L / 2 + .01, R, 0, .09, .015, .01)
        return shrink([Part(hull, paint, spec=.7, rough=.25), Part(tower, paint, k=.03, spec=.7, rough=.25),
                       Part(fin, darker(paint, .8), spec=.6, rough=.3), Part(planes, darker(paint, .8), spec=.6, rough=.3),
                       Part(prop, (190, 150, 60), spec=.9, rough=.2),
                       Part(lambda p: np.minimum.reduce([zcyl(p, .1 * L + x, R * 2 + .18, -.065, .025, .01, .005) for x in (-.07, .05)]),
                            (250, 230, 150), spec=1, rough=.1, emit=.3)], P.scale or .9)

    def hull_d(p, g=0.0):
        f = _pinch(p, L, P.bow, P.stern)
        q = p.copy()
        q[:, 2] = p[:, 2] / f
        top = H + P.sheer * (p[:, 0] / (L / 2)) ** 2 * (1 + np.sign(p[:, 0])) / 2 * 2
        if P.flat:
            d = S.rbox(q, V(0, H / 2, 0), (L / 2 + g, H / 2 + g, B + g), .04)
        else:
            # rule: a hull is the lower half of a stretched ellipsoid (round bilge), deeper amidships
            d = S.ellipsoid(q, V(0, H, 0), V(L / 2 + g, H + g, B + g))
            d = np.minimum(d, S.rbox(q, V(0, H * 1.2, 0), (L / 2 * .97 + g, H * .2, B + g), .02)) if H > .35 else d
        d = d * .55
        return np.maximum(d, p[:, 1] - top - g)

    def hull(p):
        d = hull_d(p)
        if P.open:
            # rule: an open boat is a shell: subtract the same hull shrunk, from the gunwale down
            inner = hull_d(p * np.array([1.0, 1.0, 1.0]) + V(0, -.05, 0), -.035)
            d = np.maximum(d, -inner)
        return d
    parts.append(Part(hull, paint, **m))
    if P.castle:   # galleon: a raised stern castle with a row of windows and a smaller forecastle
        parts.append(Part(lambda p: np.maximum(np.minimum(S.rbox(p, V(-L / 2 + .25, H + .1, 0), (.3, .16, B * .85), .03),
                                                          S.rbox(p, V(L / 2 - .3, H + .04, 0), (.18, .08, B * .6), .03)), -9.0),
                          paint, **m))
        parts.append(Part(lambda p: np.maximum(S.rbox(p.copy(), V(-L / 2 + .25, H + .14, 0), (.24, .04, B * .85 + .01), .01),
                                               np.abs(np.mod(p[:, 0], .1) - .05) - .03), (250, 210, 90), spec=.6, rough=.3, emit=.25))
    if P.hull2:   # bottom paint / boot stripe
        parts.append(Part(lambda p: np.maximum(hull_d(p, .004), p[:, 1] - H * .45), P.hull2, spec=.5, rough=.35))
    if not P.open:
        parts.append(Part(lambda p: np.maximum(hull_d(p, -.012), np.abs(p[:, 1] - H - .005) - .012), P.deck_col, spec=.3, rough=.5, tex="wood"))
    if P.rail:
        parts.append(Part(lambda p: np.maximum(np.abs(hull_d(p, -.01)) - .008, np.abs(p[:, 1] - H - .07) - .012), (235, 235, 235), spec=.6, rough=.3))
    if P.seats:
        xs = np.linspace(-.25, .2, P.seats) * L
        parts.append(Part(lambda p: np.maximum(np.minimum.reduce([S.rbox(p, V(x, H * .75, 0), (.05, .015, B), .01) for x in xs]), hull_d(p, -.01)),
                          WOOD, spec=.2, rough=.6, tex="wood"))
    if P.oars:
        parts.append(Part(lambda p: np.minimum.reduce([np.minimum(S.capsule(p, (0, H + .02, z * .7), (-.25, H - .12, z * 2.2), .012),
                                                                  S.ellipsoid(p, V(-.3, H - .15, z * 2.4), V(.08, .02, .045))) for z in (-B, B)]),
                          (190, 150, 100), spec=.2, rough=.6, tex="wood"))
    # superstructure
    for i, dk in enumerate(P.decks):
        x0, x1, h = dk[0] * L, dk[1] * L, dk[2]
        y0 = H + (sum(d[2] for d in P.decks[:i]))
        bw = B * (.8 - .08 * i)

        def blk(p, x0=x0, x1=x1, y0=y0, h=h, bw=bw):
            return S.rbox(p, V((x0 + x1) / 2, y0 + h / 2, 0), ((x1 - x0) / 2, h / 2, bw), .03)
        parts.append(Part(blk, P.dk_col, spec=.6, rough=.3))
        if P.win and h > .08:
            def wins(p, x0=x0, x1=x1, y0=y0, h=h, bw=bw):
                q = p.copy()
                pitch = .14
                q[:, 0] = np.mod(p[:, 0] - x0, pitch) - pitch / 2
                d = S.rbox(q, V(0, y0 + h * .55, 0), (pitch / 2 - .03, h * .22, bw + .008), .015)
                return np.maximum(d, np.abs(p[:, 0] - (x0 + x1) / 2) - (x1 - x0) / 2 + .05)
            parts.append(Part(wins, GLASS, spec=1, rough=.05))
    if P.wheelhouse:   # small cabin with a big front window (tug, fishing boat, motorboat)
        x0, x1, h = P.wheelhouse[0] * L, P.wheelhouse[1] * L, P.wheelhouse[2]
        parts.append(Part(lambda p: S.rbox(p, V((x0 + x1) / 2, H + h / 2, 0), ((x1 - x0) / 2, h / 2, B * .7), .04), P.dk_col, spec=.6, rough=.3))
        parts.append(Part(lambda p: S.rbox(p, V((x0 + x1) / 2, H + h * .65, 0), ((x1 - x0) / 2 + .01, h * .17, B * .7 + .01), .02), GLASS, spec=1, rough=.05))
    top_deck = H + sum(d[2] for d in P.decks)
    if P.funnels:
        fx = np.linspace(-.12, .08, P.funnels) * L if P.funnels > 1 else [-.05 * L]
        fh = .22
        parts.append(Part(lambda p: np.minimum.reduce([S.rbox(p, V(x, top_deck + fh / 2, 0), (.07, fh / 2 + .02, .055), .045) for x in fx]),
                          P.funnel_col, spec=.6, rough=.3))
        if P.funnel_top:
            parts.append(Part(lambda p: np.minimum.reduce([S.rbox(p, V(x, top_deck + fh + .01, 0), (.074, .04, .059), .045) for x in fx]),
                              P.funnel_top, spec=.6, rough=.3))
    if P.masts:
        mx = np.linspace(-.2, .2, P.masts) * L if P.masts > 1 else [0.04 * L]
        mh = P.mast_h
        parts.append(Part(lambda p: np.minimum.reduce([S.capsule(p, (x, H, 0), (x, mh, 0), .013) for x in mx]), (120, 90, 60), spec=.3, rough=.5))
        sc = P.sail_col
        if P.sail == "tri":   # sloop: mainsail behind the mast, jib to the bow
            x = mx[0]
            main = lambda p: S.extrude2d(p, [(x - .02, H + .12), (x - .02, mh - .03), (x - min(.55, L * .38), H + .12)], .006)
            jib = lambda p: S.extrude2d(p, [(x + .04, H + .08), (x + .04, mh - .08), (min(L / 2 - .04, x + .55), H + .06)], .006)
            boom = lambda p: S.capsule(p, (x, H + .1, 0), (x - min(.58, L * .4), H + .1, 0), .01)
            parts += [Part(main, sc, spec=.1, rough=.7), Part(jib, sc, spec=.1, rough=.7), Part(boom, (120, 90, 60), spec=.3, rough=.5)]
        elif P.sail == "square":   # square-rigged: billowing sails stacked on each mast, drawn broadside so they read
            spans = ((H + .14, H + .14 + (mh - H) * .42, .2), (H + .2 + (mh - H) * .44, mh - .06, .15))
            sp = min(.22, L / (P.masts * 2.6))

            def sq(p):
                d = 1e9
                for x in mx:
                    for y0, y1, w in spans:
                        w = min(w, sp)
                        u = np.clip((p[:, 0] - x) / w, -1, 1)
                        v = np.clip((p[:, 1] - (y0 + y1) / 2) / ((y1 - y0) / 2), -1, 1)
                        q = p.copy()
                        q[:, 2] = p[:, 2] + .07 * (1 - u * u) * (1 - .5 * v * v)   # belly toward the camera
                        d = np.minimum(d, S.rbox(q, V(x, (y0 + y1) / 2, 0), (w, (y1 - y0) / 2, .008), .005))
                return d * .7
            yards = lambda p: np.minimum.reduce([S.capsule(p, (x - min(w, sp) - .02, y, 0), (x + min(w, sp) + .02, y, 0), .01) for x in mx
                                                 for y0, y1, w in spans for y in (y1,)])
            parts += [Part(sq, sc, spec=.1, rough=.75), Part(yards, (110, 80, 55), spec=.3, rough=.5)]
        elif P.sail == "lateen":
            x = mx[0]
            parts.append(Part(lambda p: S.extrude2d(p, [(x + .3, mh + .05), (x - .35, H + .2), (x + .05, H + .15)], .006), sc, spec=.1, rough=.7))
    if P.outboard:
        parts.append(Part(lambda p: np.minimum(S.rbox(p, V(-L / 2 - .02, H + .06, 0), (.06, .09, .05), .03),
                                               S.capsule(p, (-L / 2 - .02, H, 0), (-L / 2 - .02, .02, 0), .02)), DARK, spec=.6, rough=.3))
    return shrink(parts, P.scale or (.88 if L > 1.8 else .95))


# ================================================================ aircraft
@family("aircraft", aspect=lambda P: {"balloon": .8, "saucer": 1.7, "chute": 1.1}.get(P.kind, P.length), kind="plane", length=2.4, fus_r=.15,
        span=1.1, sweep=.45, wing_y=-.06, chord=.17, engines=2, prop=0, biplane=0, canopy=0, windows=1, tail_h=.3,
        accent=None, rotor=1.2, gear=0, stripe=None, envelope_col2=None, nose_col=None, mat="paint", scale=None, base_col=None)
def f_aircraft(P, col, inst=None):
    col = col or P.base_col
    paint = col or (238, 240, 244)
    accent = P.accent or ((30, 70, 160) if paint == (238, 240, 244) else darker(paint, .7))
    m = _mat(P.mat)
    L = float(P.length)
    if P.kind == "balloon":
        c2 = P.envelope_col2 or ((250, 210, 50) if paint[0] > 150 and paint[1] < 120 else (225, 50, 45))

        def env(p):
            return S.lathe(p, [(.0, .3), (.12, .34), (.3, .5), (.39, .68), (.38, .85), (.28, .97), (.0, 1.0)])

        def gore(i):
            def f(p):
                a = np.arctan2(p[:, 2], p[:, 0])
                st = 2 * np.pi / 12
                w = np.abs(np.mod(a - i * st, 2 * st) - st) - st / 2
                return np.maximum(env(p), w * np.hypot(p[:, 0], p[:, 2]))
            return f
        basket = lambda p: S.rbox(p, V(0, .07, 0), (.08, .07, .08), .02)
        ropes = lambda p: np.minimum.reduce([S.capsule(p, (sx * .07, .14, sz * .07), (sx * .12, .34, sz * .12), .005) for sx in (-1, 1) for sz in (-1, 1)])
        return [Part(gore(0), paint, spec=.4, rough=.4), Part(gore(1), c2, spec=.4, rough=.4),
                Part(basket, (165, 120, 70), spec=.2, rough=.7, tex="wood"), Part(ropes, (90, 70, 50))]
    if P.kind == "chute":   # parachute: a striped dome canopy, open underneath, lines down to a small harness
        c2 = P.envelope_col2 or (245, 245, 240)

        def canopy(i):
            def f(p):
                d = np.abs(S.ellipsoid(p, V(0, .62, 0), V(.55, .38, .55))) - .015
                d = np.maximum(d, .68 - p[:, 1]) * .8
                a = np.arctan2(p[:, 2], p[:, 0])
                st = 2 * np.pi / 10
                w = np.abs(np.mod(a - i * st, 2 * st) - st) - st / 2
                return np.maximum(d, w * np.hypot(p[:, 0], p[:, 2]))
            return f
        lines = lambda p: np.minimum.reduce([S.capsule(p, (.52 * np.cos(a), .68, .52 * np.sin(a)), (0, .14, 0), .006) for a in np.arange(6) * np.pi / 3 + .3])
        load = lambda p: S.rbox(p, V(0, .08, 0), (.07, .08, .07), .03)
        return [Part(canopy(0), paint if col else (240, 120, 30), spec=.3, rough=.5), Part(canopy(1), c2, spec=.3, rough=.5),
                Part(lines, (70, 70, 70)), Part(load, (70, 90, 60), spec=.2, rough=.7)]
    if P.kind == "saucer":   # flying saucer: a lens-shaped disc, a glass dome, a ring of glowing lights
        disc = lambda p: S.ellipsoid(p, V(0, .4, 0), V(.8, .17, .8))
        rim = lambda p: S.torus(p, V(0, .4, 0), .72, .05)
        dome = lambda p: np.maximum(S.ellipsoid(p, V(0, .52, 0), V(.33, .36, .33)), .5 - p[:, 1])
        base = lambda p: S.cylinder(p, V(0, .25, 0), .3, .05, .04)
        lights_ = lambda p: np.minimum.reduce([S.sphere(p, V(.72 * np.cos(a), .4, .72 * np.sin(a)), .055) for a in np.arange(10) * np.pi / 5])
        return [Part(disc, paint if col else (180, 186, 196), spec=.95, rough=.1), Part(rim, darker(paint if col else (180, 186, 196), .75), spec=.9, rough=.15),
                Part(dome, (150, 230, 210), spec=1, rough=.05), Part(base, (90, 95, 105), spec=.8, rough=.2),
                Part(lights_, (255, 230, 90), emit=.8)]
    if P.kind == "blimp":
        Y = .5
        hull = lambda p: S.ellipsoid(p, V(0, Y, 0), V(L / 2, .42, .42))
        fins = lambda p: np.minimum(S.extrude2d(p, [(-L / 2 + .02, Y), (-L / 2 + .32, Y), (-L / 2 + .02, Y + .48)], .015),
                                    S.extrude2d(p[:, [0, 2, 1]], [(-L / 2 + .02, 0), (-L / 2 + .32, 0), (-L / 2 + .02, .45)], .015, (0, 0, Y)))
        gond = lambda p: S.rbox(p, V(.1, .06, 0), (.22, .06, .08), .05)
        return shrink([Part(hull, paint if col else (205, 208, 214), spec=.6, rough=.25), Part(fins, accent, spec=.6, rough=.3),
                       Part(gond, (60, 62, 70), spec=.7, rough=.2)], .85)
    if P.kind == "heli":
        Y = .42
        cab = lambda p: S.smin(S.ellipsoid(p, V(.2, Y, 0), V(.42, .28, .26)), S.capsule(p, (0, Y + .05, 0), (-L / 2 + .1, Y + .12, 0), .06), .1)
        glass = lambda p: np.maximum(S.ellipsoid(p, V(.21, Y + .01, 0), V(.43, .29, .27)), .33 - p[:, 0] + (p[:, 1] - Y) * .3)
        rotor = lambda p: np.minimum(np.minimum(S.rbox(p, V(.1, Y + .38, 0), (P.rotor / 2, .01, .04), .01),
                                                S.rbox(p, V(.1, Y + .38, 0), (.04, .01, P.rotor / 2), .01)),
                                     S.cylinder(p, V(.1, Y + .3, 0), .04, .08, .02))
        tailr = lambda p: np.minimum(zcyl(p, -L / 2 + .1, Y + .14, -.08, .03, .02),
                                     np.minimum(S.rbox(p, V(-L / 2 + .1, Y + .14, -.08), (.15, .02, .008), .006),
                                                S.rbox(p, V(-L / 2 + .1, Y + .14, -.08), (.02, .15, .008), .006)))
        fin = lambda p: S.extrude2d(p, [(-L / 2 + .05, Y + .1), (-L / 2 + .2, Y + .1), (-L / 2 + .06, Y + .3)], .012)
        skids = lambda p: np.minimum.reduce([S.capsule(p, (-.25, .03, z), (.5, .03, z), .018) for z in (-.2, .2)]
                                            + [S.capsule(p, (x, .03, z), (x, Y - .15, z * .6), .014) for x in (-.05, .35) for z in (-.2, .2)])
        return shrink([Part(cab, paint if col else (220, 50, 40), spec=.9, rough=.12), Part(glass, GLASS, spec=1, rough=.05),
                       Part(rotor, (45, 45, 50), spec=.5, rough=.4), Part(tailr, (45, 45, 50), spec=.5, rough=.4),
                       Part(fin, paint if col else (220, 50, 40), spec=.9, rough=.12), Part(skids, (70, 72, 78), spec=.6, rough=.3)], .9)
    # ---- fixed wing
    Y = .45
    R = P.fus_r
    span = P.span

    def fus(p):
        d = S.capsule(p, (-L / 2 + .35, Y, 0), (L / 2 - R, Y, 0), R)
        return S.smin(d, S.capsule(p, (-L / 2 + .35, Y, 0), (-L / 2 + .04, Y + .1, 0), R * .3), .25)

    def wing(p, y, sp, ch, sw, xoff=0.0):
        q = p.copy()
        q[:, 0] = p[:, 0] + sw * np.abs(p[:, 2])
        return S.rbox(q, V(xoff, y, 0), (ch, .02, sp), .018) * .8

    def wings(p):
        d = wing(p, Y + P.wing_y, span, P.chord, P.sweep, .05 * L)
        if P.biplane:
            d = np.minimum(d, wing(p, Y + .3, span, P.chord, P.sweep, .05 * L))
        d = np.minimum(d, wing(p, Y + .1, span * .35, .08, P.sweep, -L / 2 + .14))   # tailplane
        return d

    def fin(p):
        q = p.copy()
        q[:, 0] = p[:, 0] + .7 * (p[:, 1] - Y)
        d = S.rbox(q, V(-L / 2 + .14, Y + P.tail_h * .6, 0), (.1, P.tail_h * .6, .016), .014) * .8
        return np.maximum(d, Y + .03 - p[:, 1])
    parts = [Part(fus, paint, **m), Part(wings, darker(paint, .93), **m), Part(fin, accent, **m)]
    if P.engines:
        zs = [(-.42, .42), (-.35, .35, -.7, .7)][P.engines > 2][:P.engines]
        ex = .05 * L + .05
        parts.append(Part(lambda p: np.minimum.reduce([xcyl(p, ex - P.sweep * abs(z), Y + P.wing_y - .08, z, .065, .14, .03) for z in zs]),
                          (150, 155, 165), spec=.9, rough=.15))
    if P.prop:
        parts.append(Part(lambda p: np.minimum(S.rbox(p, V(L / 2 + .01, Y, 0), (.012, .3, .03), .012),
                                               S.sphere(p, V(L / 2 + .01, Y, 0), .055)), (60, 60, 64), spec=.6, rough=.3))
    if P.biplane:
        parts.append(Part(lambda p: np.minimum.reduce([S.capsule(p, (.05 * L, Y + P.wing_y, z), (.05 * L, Y + .3, z), .012) for z in (-span * .7, span * .7)]),
                          (120, 90, 60), spec=.3, rough=.5))
    if P.canopy:
        parts.append(Part(lambda p: S.ellipsoid(p, V(L / 2 - .45, Y + R * .7, 0), V(.25, .12, R * .75)), GLASS, spec=1, rough=.05))
    if P.windows:
        def wins(p):
            q = p.copy()
            q[:, 0] = np.mod(p[:, 0], .1) - .05
            d = S.sphere(q, V(0, Y + .05, -R), .026)
            d = np.minimum(d, S.sphere(q, V(0, Y + .05, R), .026))
            d = np.maximum(d, np.abs(p[:, 0] - .05) - L / 2 + .45)
            cock = np.maximum(S.ellipsoid(p, V(L / 2 - .1, Y + .06, 0), V(.12, .06, R * .9)), -fus(p) - .02)
            return np.minimum(np.maximum(d, fus(p) - .01), cock)
        parts.append(Part(wins, (40, 50, 70), spec=1, rough=.05))
    if P.nose_col:
        parts.append(Part(lambda p: np.maximum(fus(p) - .004, L / 2 - R * 1.3 - p[:, 0]), P.nose_col, **m))
    if P.stripe:
        parts.append(Part(lambda p: np.maximum(fus(p) - .004, np.abs(p[:, 1] - Y + .02) - .025), P.stripe, **m))
    if P.gear:
        parts.append(Part(lambda p: np.minimum.reduce([zcyl(p, x, .06, z, .06, .03, .01) for x, z in ((.25 * L, 0), (0, -.15), (0, .15))]),
                          TYRE, spec=.2, rough=.7))
        parts.append(Part(lambda p: np.minimum.reduce([S.capsule(p, (x, .06, z), (x, Y - R * .6, z * .5), .015) for x, z in ((.25 * L, 0), (0, -.15), (0, .15))]),
                          (90, 92, 96), spec=.6, rough=.3))
    return shrink(parts, P.scale or .85)


# ================================================================ rocket / missile / bomb / probe
@family("rocket", aspect=lambda P: {"probe": 1.8, "bomb": .9}.get(P.kind, P.length if P.orient == "side" else
                                    2 * (max(r for r, y in P.profile) + (P.fin_w if P.fins else 0)) + .05),
        kind="rocket", orient="up", length=3.0, profile=((.0, .04), (.12, .04), (.17, .14), (.19, .45), (.17, .68), (.1, .86), (.0, 1.0)),
        profile_w=.36, fins=3, fin_w=.17, fin_h=.32, fin_col=None, nose_col=None, nose_from=.8, band=None, window=0,
        flame=0, fuse=0, mat="paint", body2=None, scale=None, base_col=None)
def f_rocket(P, col, inst=None):
    col = col or P.base_col
    paint = col or (235, 235, 238)
    m = _mat(P.mat)
    if P.kind == "probe":   # space probe / satellite: a gold-foil bus, two solar panel wings and a dish
        bus = lambda p: S.rbox(p, V(0, .5, 0), (.16, .16, .16), .02)
        panels = lambda p: np.minimum(S.rbox(p, V(-.55, .5, 0), (.33, .012, .14), .005), S.rbox(p, V(.55, .5, 0), (.33, .012, .14), .005))
        grid = lambda p: np.maximum(np.minimum(S.rbox(p, V(-.55, .5, 0), (.34, .016, .15), .005), S.rbox(p, V(.55, .5, 0), (.34, .016, .15), .005)),
                                    -np.minimum(np.abs(np.mod(p[:, 0], .11) - .055) - .045, np.abs(np.mod(p[:, 2] + .5, .095) - .0475) - .04))
        arms = lambda p: S.capsule(p, (-.25, .5, 0), (.25, .5, 0), .015)
        dish = lambda p: np.maximum(np.abs(S.sphere(p, V(0, 1.5, 0), .62)) - .012, p[:, 1] - .98) * .9
        horn = lambda p: np.minimum(S.capsule(p, (0, .66, 0), (0, 1.0, 0), .014), S.sphere(p, V(0, 1.0, 0), .03))
        return [Part(bus, paint if col else (215, 170, 60), spec=.9, rough=.25, tex="speckle"), Part(arms, (190, 190, 196), spec=.8, rough=.2),
                Part(panels, (35, 50, 110), spec=1, rough=.1), Part(grid, (170, 175, 185), spec=.8, rough=.2),
                Part(dish, (230, 230, 232), spec=.6, rough=.3), Part(horn, (190, 190, 196), spec=.8, rough=.2)]
    if P.kind == "bomb":   # cartoon bomb: black ball, cap, fuse, spark
        ball = lambda p: S.sphere(p, V(0, .4, 0), .4)
        cap = lambda p: S.cylinder(p, V(.12, .78, 0), .09, .06, .02)
        fuse = lambda p: np.minimum(S.capsule(p, (.14, .82, 0), (.22, .92, 0), .018), S.capsule(p, (.22, .92, 0), (.3, .9, 0), .018))
        spark = lambda p: S.sphere(p, V(.32, .92, 0), .05)
        return [Part(ball, paint if col else (35, 35, 40), spec=1, rough=.15), Part(cap, (90, 90, 96), spec=.8, rough=.3),
                Part(fuse, (200, 180, 140), rough=.8), Part(spark, (255, 200, 60), emit=.9)]
    prof = [tuple(map(float, q)) for q in P.profile]
    rmax = max(r for r, y in prof)
    side = P.orient == "side"
    Lh = float(P.length) if side else 1.0    # body length in model units
    sc = Lh                                    # profile y is 0..1 along the body; radii scale with height for "up"
    # side: the body's diameter plus the fins fill the model height
    rs = 1.0 if not side else 1.0 / (2 * (rmax + (P.fin_w if P.fins else 0)))

    def frame(p):
        """map to a canonical frame: axis along +y from 0 to Lh, radius in the x-z plane"""
        if side:
            return np.stack([p[:, 1] - .5, p[:, 0] + Lh / 2, p[:, 2]], -1)
        return p

    profL = [(r * rs, y * Lh) for r, y in prof]

    def body(p):
        return S.lathe(frame(p), profL)
    parts = [Part(body, paint, **m)]
    if P.nose_col:
        parts.append(Part(lambda p: np.maximum(body(p) - .004, P.nose_from * Lh - frame(p)[:, 1]), P.nose_col, **m))
    if P.body2:
        parts.append(Part(lambda p: np.maximum(body(p) - .003, frame(p)[:, 1] - .3 * Lh), P.body2, **m))
    if P.band:
        parts.append(Part(lambda p: np.maximum(body(p) - .004, np.abs(frame(p)[:, 1] - .55 * Lh) - .035 * Lh), P.band, **m))
    if P.fins:
        n = int(P.fins)
        fw, fh = P.fin_w * (rs if side else 1), P.fin_h * Lh
        rb = float(np.interp(.12, [y for r, y in prof], [r for r, y in prof])) * rs   # body radius near the tail

        def fins(p):
            q = frame(p)
            a = np.arctan2(q[:, 2], q[:, 0]) - np.pi / 2   # one fin points straight away from the camera
            st = 2 * np.pi / n
            a = np.mod(a + st / 2, st) - st / 2
            rad = np.hypot(q[:, 0], q[:, 2])
            lx, lz = rad * np.cos(a), rad * np.sin(a)
            tri = S.polygon2d(lx, q[:, 1], [(rb * .5, 0), (rb + fw, 0), (rb + fw * .4, fh * .5), (rb * .5, fh)])
            return np.maximum(tri, np.abs(lz) - .018)
        parts.append(Part(fins, P.fin_col or ((210, 40, 40) if not col else darker(paint, .7)), spec=.8, rough=.2))
    if P.window:
        yw = .62 * Lh
        rr = np.interp(.62, [y for r, y in prof], [r for r, y in prof]) * rs
        if side:
            parts.append(Part(lambda p: zcyl(p, yw - Lh / 2, .5, -rr, .06, .03, .01), (90, 170, 220), spec=1, rough=.05))
        else:
            parts.append(Part(lambda p: zcyl(p, 0, yw, -rr, .07 * Lh, .03, .01), (90, 170, 220), spec=1, rough=.05))
            parts.append(Part(lambda p: np.maximum(ztorus(p, 0, yw, -rr + .01, .07 * Lh, .018), p[:, 2] + rr - .03), (200, 200, 206), spec=.9, rough=.2))
    if P.flame:
        if side:
            parts.append(Part(lambda p: S.ellipsoid(p, V(-Lh / 2 - .02, .5, 0), V(.25, .12, .12)), (255, 170, 50), emit=.9))
        else:
            parts.append(Part(lambda p: S.ellipsoid(p, V(0, -.05, 0), V(.1, .12, .1)), (255, 170, 50), emit=.9))
    return parts if not side else shrink(parts, P.scale or .9)


# ================================================================ cycle
@family("cycle", aspect=lambda P: {"kick": 1.4, "uni": .6}.get(P.kind, 1.75), kind="bike", wheel_r=.3, wheels=2, frame_col=None,
        basket=0, engine=0, scale=None, base_col=None)
def f_cycle(P, col, inst=None):
    col = col or P.base_col
    paint = col or (40, 120, 200)
    R = P.wheel_r
    parts = []
    if P.kind in ("bike", "trike"):
        wx = (-.5, .52)
        bb, seat, ht, hb = (-.04, .3, 0), (-.2, .74, 0), (.38, .78, 0), (.42, .62, 0)
        frame = lambda p: np.minimum.reduce([S.capsule(p, a, b, .024) for a, b in ((bb, seat), (seat, ht), (bb, hb), (hb, ht), (bb, (wx[0], R, 0)), (seat, (wx[0], R, 0)), (hb, (wx[1], R, 0)))])
        if P.kind == "trike":
            wheels_ = [(wx[1], R, 0), (wx[0], R * .7, -.25), (wx[0], R * .7, .25)]
        else:
            wheels_ = [(wx[0], R, 0), (wx[1], R, 0)]
        tyres = lambda p: np.minimum.reduce([ztorus(p, x, y, z, y - .03, .03) for x, y, z in wheels_])
        spk = lambda p: np.minimum.reduce([spokes(p, x, y, z, y - .05, 12, .006, .0) for x, y, z in wheels_]
                                          + [zcyl(p, x, y, z, .035, .04, .01) for x, y, z in wheels_])
        bits = lambda p: np.minimum.reduce([S.capsule(p, seat, (-.21, .8, 0), .018), S.capsule(p, ht, (.36, .9, 0), .02),
                                            S.capsule(p, (.34, .9, -.2), (.34, .9, .2), .018), zcyl(p, bb[0], bb[1], -.04, .08, .01, .005)])
        dark = lambda p: np.minimum(S.ellipsoid(p, V(-.21, .82, 0), V(.13, .03, .055)),
                                    np.minimum(S.capsule(p, (.33, .9, -.24), (.33, .9, -.15), .026), S.capsule(p, (.33, .9, .24), (.33, .9, .15), .026)))
        parts = [Part(frame, paint, spec=.9, rough=.15), Part(tyres, TYRE, spec=.1, rough=.8), Part(spk, CHROME, spec=1, rough=.15),
                 Part(bits, CHROME, spec=1, rough=.15), Part(dark, (35, 30, 30), spec=.3, rough=.6)]
        if P.basket:
            parts.append(Part(lambda p: np.maximum(S.rbox(p, V(.55, .85, 0), (.12, .08, .12), .02), -S.rbox(p, V(.55, .9, 0), (.1, .08, .1))), (190, 150, 95), rough=.8, tex="wood"))
        return parts
    if P.kind == "uni":   # unicycle: one big wheel, a fork, a seat post and a saddle
        r = .34
        tyre = lambda p: ztorus(p, 0, r, 0, r - .035, .035)
        spk = lambda p: np.minimum(spokes(p, 0, r, 0, r - .06, 12, .006, 0), zcyl(p, 0, r, 0, .04, .06, .01))
        frame = lambda p: np.minimum.reduce([S.capsule(p, (0, r, z), (0, r + .32, z * .6), .022) for z in (-.06, .06)]
                                            + [S.capsule(p, (0, r + .3, 0), (0, .9, 0), .025)])
        seat = lambda p: S.ellipsoid(p, V(0, .93, 0), V(.16, .045, .07))
        ped = lambda p: np.minimum(S.capsule(p, (0, r, -.08), (.1, r - .12, -.08), .015), S.rbox(p, V(.1, r - .12, -.12), (.05, .012, .035), .008))
        return [Part(tyre, TYRE, spec=.1, rough=.8), Part(spk, CHROME, spec=1, rough=.15), Part(frame, paint, spec=.9, rough=.15),
                Part(seat, (35, 30, 30), spec=.3, rough=.6), Part(ped, (60, 60, 64), spec=.6, rough=.3)]
    if P.kind == "kick":   # kick scooter: deck, T-bar, two small wheels
        r = .09
        deck = lambda p: S.rbox(p, V(-.1, .13, 0), (.45, .025, .08), .02)
        bar = lambda p: np.minimum.reduce([S.capsule(p, (.48, r, 0), (.45, .95, 0), .025), S.capsule(p, (.35, .13, 0), (.48, .2, 0), .02)])
        grips = lambda p: S.capsule(p, (.45, .95, -.25), (.45, .95, .25), .028)
        whs = lambda p: np.minimum(zcyl(p, -.52, r, 0, r, .03, .02), zcyl(p, .5, r, 0, r, .03, .02))
        return [Part(deck, (40, 40, 44), spec=.4, rough=.5), Part(bar, paint, spec=.9, rough=.15), Part(grips, (30, 30, 32), rough=.6),
                Part(whs, (230, 230, 235), spec=.5, rough=.3)]
    # motor scooter (vespa) / motorbike
    r = .22 if P.kind == "moped" else .26
    wx = (-.6, .62)
    if P.kind == "moped":
        body = lambda p: S.smin(S.ellipsoid(p, V(-.35, .48, 0), V(.33, .2, .2)), S.rbox(p, V(0, .24, 0), (.3, .04, .14), .04), .1)
        shield = lambda p: S.smin(S.rbox(p, V(.45, .55, 0), (.06, .3, .18), .06), S.capsule(p, (.45, .7, 0), (.4, .95, 0), .05), .05)
        seat = lambda p: S.ellipsoid(p, V(-.32, .7, 0), V(.27, .06, .14))
        fender = lambda p: np.maximum(ztorus(p, wx[1], r, 0, r + .04, .05), r - .02 - p[:, 1])
        bar = lambda p: S.capsule(p, (.38, .97, -.25), (.38, .97, .25), .028)
        parts = [Part(body, paint, spec=.95, rough=.1), Part(shield, paint, k=.04, spec=.95, rough=.1), Part(fender, paint, spec=.95, rough=.1),
                 Part(seat, (60, 40, 30), spec=.3, rough=.6), Part(bar, CHROME, spec=1, rough=.1), lamps([(.48, .82, 0)], .07)]
    else:
        head = (.42, .86, 0)
        body = lambda p: S.smin(S.ellipsoid(p, V(.12, .76, 0), V(.25, .11, .14)), S.rbox(p, V(-.48, .74, 0), (.17, .035, .09), .03), .03)
        frame = lambda p: np.minimum.reduce([S.capsule(p, head, (-.36, .7, 0), .035), S.capsule(p, head, (.12, .3, 0), .035),
                                             S.capsule(p, (.12, .3, 0), (-.2, .32, 0), .03), S.capsule(p, (-.2, .32, -.08), (wx[0], r, -.08), .03),
                                             S.rbox(p, V(.02, .38, 0), (.15, .1, .11), .04)])
        chrome = lambda p: np.minimum.reduce([S.smin(S.capsule(p, (.15, .3, -.13), (-.25, .26, -.15), .03), S.capsule(p, (-.25, .26, -.15), (-.78, .34, -.15), .04), .03),
                                              S.capsule(p, head, (wx[1], r, -.07), .024), S.capsule(p, head, (wx[1], r, .07), .024),
                                              S.capsule(p, (.38, .97, -.22), (.38, .97, .22), .016), S.capsule(p, head, (.38, .97, 0), .02)])
        seat = lambda p: S.rbox(p, V(-.24, .79, 0), (.2, .04, .11), .04)
        parts = [Part(body, paint, spec=.95, rough=.1), Part(frame, (45, 46, 50), spec=.6, rough=.3), Part(chrome, CHROME, spec=1, rough=.1),
                 Part(seat, (30, 28, 28), spec=.3, rough=.6), lamps([(.53, .84, 0)], .065)]
    parts += [Part(lambda p: np.minimum.reduce([zcyl(p, x, r, 0, r, .06, .04) for x in wx]), TYRE, spec=.15, rough=.75),
              Part(lambda p: np.minimum.reduce([zcyl(p, x, r, 0, r * .5, .072, .01) for x in wx]), HUB, spec=.9, rough=.2)]
    return shrink(parts, P.scale or .9)


# ================================================================ sled
@family("sled", aspect=lambda P: P.length, length=2.2, deck_h=.4, back=0, curl=1, runners=1, deck_col=None, runner_col=(190, 40, 40),
        wheels=0, seat_col=(170, 40, 40), base_col=None)
def f_sled(P, col, inst=None):
    """sled / sleigh / toboggan / skateboard (wheels=1: four small wheels instead of runners)"""
    col = col or P.base_col
    L = float(P.length)
    dcol = col or P.deck_col or WOOD
    H = P.deck_h
    parts = []
    if P.back:   # sleigh: a tall curving body with a seat
        def body(p):
            d = S.extrude2d(p, [(-L / 2 + .05, H), (L / 2 - .3, H), (L / 2 - .05, H + .55), (L / 2 - .2, H + .6), (L / 2 - .35, H + .28),
                                (-L / 2 + .3, H + .3), (-L / 2 + .1, H + .75), (-L / 2, H + .7)], .3)
            return np.maximum(d, -S.rbox(p, V(-.1, H + .5, 0), (L / 2 - .35, .25, .26), .03))
        parts.append(Part(body, col or (180, 35, 40), spec=.8, rough=.15))
        parts.append(Part(lambda p: S.rbox(p, V(-.15, H + .3, 0), (.3, .05, .25), .04), (230, 200, 120), spec=.3, rough=.6))
    elif P.runners:   # sled: wooden slats on two runners that curl up at the front
        parts.append(Part(lambda p: np.minimum.reduce([S.rbox(p, V(-.05, H, z), (L / 2 - .25, .025, .075), .015) for z in (-.18, 0, .18)]),
                          P.deck_col or WOOD, spec=.3, rough=.5, tex="wood"))
    else:   # toboggan / board: one deck with a curled-up front
        parts.append(Part(lambda p: S.rbox(p, V(0, H, 0), (L / 2 - .1, .03, .28), .02), dcol, spec=.3, rough=.5, tex="wood" if not col else None))
        if P.curl:
            parts.append(Part(lambda p: np.maximum(np.abs(zcyl(p, L / 2 - .15, H + .15, 0, .15, .28)) - .03, (L / 2 - .15) - p[:, 0]), dcol, spec=.3, rough=.5))
    if P.wheels:
        parts.append(Part(lambda p: np.minimum.reduce([zcyl(p, x, .07, z, .07, .04, .015) for x in (-L * .32, L * .32) for z in (-.2, .2)]), (240, 235, 220), spec=.5, rough=.3))
        parts.append(Part(lambda p: np.minimum.reduce([S.rbox(p, V(x, .16, 0), (.04, .04, .2), .01) for x in (-L * .32, L * .32)]), CHROME, spec=.9, rough=.2))
    elif P.runners:
        rc = (col or P.runner_col) if not P.back else P.runner_col
        R = .2

        def run(p):
            d = 1e9
            for z in (-.25, .25):
                d = np.minimum(d, S.capsule(p, (-L / 2 + .05, .03, z), (L / 2 - .3, .03, z), .03))
                d = np.minimum(d, np.maximum(ztorus(p, L / 2 - .3, .03 + R, z, R, .03), (L / 2 - .3) - p[:, 0]))      # front curl
                d = np.minimum(d, S.capsule(p, (L / 2 - .3, .03 + 2 * R, z), (L / 2 - .55, H + .02, z), .028))
                d = np.minimum(d, S.capsule(p, (-L / 2 + .05, .03, z), (-L / 2 + .02, .1, z), .03))
                for x in (-L * .3, L * .05):
                    d = np.minimum(d, S.capsule(p, (x, .03, z), (x, H, z), .022))
            return d
        parts.append(Part(run, rc, spec=.8, rough=.2))
    return parts


# ================================================================ taxonomy
from . import FAMILIES as _F
from . import taxon as _taxon


def VB(**kw):
    """a full vehicle body preset: every shape parameter reset to the family default, then kw. Used where a synset
    switches body TYPE, so nothing leaks from an ancestor's body type (a van must not inherit a truck's cargo box)."""
    d = dict(_F["vehicle"][2])
    d.update(kw)
    d["family"] = "vehicle"
    return d




def taxon(*keys, _p=None, **kw):
    """taxon with an optional preset: _p's parameters first, then kw (so a call can override a preset's keys).
    The default colour is also passed as the base_col parameter: a hand-made concept that borrows this model has
    no colour of its own."""
    kw = {**(_p or {}), **kw}
    if kw.get("color") and not kw.get("base_col"):
        kw["base_col"] = kw["color"]
    _taxon(*keys, **kw)


VEH = dict(setting="street", animal=False)
taxon("conveyance.n.03", "vehicle.n.01", "wheeled_vehicle.n.01", **VB(), setting="street", animal=False, height=1.5, color=(200, 40, 45))
taxon("car.n.01", natural_colors={"white": (238, 238, 236), "black": (35, 36, 40), "silver": (190, 194, 200)})
SEDAN = VB()
HATCH = VB(length=1.9, cab=(-.47, .2), rake_r=.06, axle_x=(-.3, .3))
COUPE = VB(length=2.3, roof=.8, deck=.48, lift=.14, cab=(-.3, .15), rake_f=.3, rake_r=.28, pillars=0)
RACE = VB(length=2.6, lift=.1, deck=.36, roof=.36, cab=(-.15, .05), rake_f=.14, rake_r=.05, pillars=0, wheel_r=.21, nose=.22,
          stripe=(245, 245, 245), arches=0, win="none", driver=1, hood_w=.55, axle_x=(-.33, .33))
VAN = VB(length=2.3, roof=1.0, deck=.5, cab=(-.48, .34), rake_f=.3, rake_r=0, pillars=1, axle_x=(-.32, .3))
MINIVAN = VB(length=2.2, roof=1.0, deck=.5, cab=(-.47, .3), rake_f=.32, rake_r=.04, pillars=2, axle_x=(-.3, .3))
SUV = VB(length=2.1, roof=1.0, deck=.58, lift=.22, cab=(-.46, .16), rake_f=.12, rake_r=.02, wheel_r=.24, nose=.05, pillars=1)
JEEP = VB(length=1.9, roof=1.0, deck=.58, lift=.24, cab=(-.47, .08), rake_f=.05, rake_r=0, wheel_r=.25, wheels="chunky", spare=1, nose=.04,
          pillars=0, axle_x=(-.3, .3))
BUS = VB(length=2.9, roof=1.0, deck=.55, lift=.12, cab=(-.5, .5), rake_f=0, rake_r=0, win="band", nose=0, axle_x=(-.3, .32), wheel_r=.17,
         stripe=(35, 35, 38))
TRUCK = VB(length=2.5, roof=.86, deck=.5, lift=.2, cab=(.22, .5), rake_f=.1, rake_r=0, cargo="box", cargo_h=1.0, axle_x=(-.36, -.2, .34),
           wheel_r=.17, nose=0, cargo_col=(235, 235, 232), exhaust=1, pillars=0)
PICKUP = VB(length=2.4, roof=.9, deck=.52, lift=.2, cab=(-.12, .2), rake_f=.18, rake_r=.02, cargo="bed", cargo_h=.7, axle_x=(-.3, .3),
            wheel_r=.21, nose=.06, pillars=0)
TRACTOR = VB(length=1.65, roof=1.0, deck=.6, lift=.3, cab=(-.45, -.04), rake_f=0, rake_r=0, axle_x=(-.25, .32), wheel_r=.2, rear_r=.42,
             wheels="chunky", hood_w=.6, nose=.05, bumper=0, exhaust=1, pillars=0, scale=.92)
TRACKED = VB(tracks=1, length=2.0, win="car", cab=(-.4, -.05), rake_f=0, rake_r=0, roof=1.0, deck=.5, lift=.25, wheel_r=.17, axle_x=(-.35, .3),
             bumper=0, pillars=0)
TANK = VB(tracks=1, win="none", length=2.3, deck=.48, lift=.28, roof=.5, wheel_r=.18, axle_x=(-.33, .33), turret=1, gun=1.0, nose=.15,
          mat="matte", bumper=0, lamps=0)
CART = VB(win="none", wheels="spoked", mat="wood", cargo="open", deck=.62, lift=.36, body_x=(-.5, .2), axle_x=(-.28,), wheel_r=.38, shafts=1,
          bumper=0, lamps=0, length=2.0, nose=0, arches=0)
WAGON = dict(CART, axle_x=(-.32, .08), wheel_r=.3, lift=.4, deck=.7)
CARRIAGE = dict(CART, cargo=None, win="car", cab=(-.45, .1), roof=1.05, deck=.6, lift=.35, rake_f=0, rake_r=0, mat="paint", axle_x=(-.3, .05),
                wheel_r=.3, pillars=0)
RAIL = VB(wheels="rail", axle_x=(-.42, -.32, .32, .42), wheel_r=.1, lift=.15, deck=.55, roof=1.0, cab=(-.5, .5), rake_f=0, rake_r=0, win="band",
          nose=0, length=3.0, arches=0, stripe=(240, 200, 40), bumper=0)
LOCO = dict(RAIL, win="car", cab=(.25, .5), cargo="box", cargo_x=(-.5, .23), cargo_h=.95, pillars=0)
STEAM = dict(RAIL, boiler=1, cab=(-.5, -.15), roof=1.0, deck=.42, axle_x=(-.38, -.15, .15, .38), wheel_r=.16, stripe=None, win="car", pillars=0)
BOXCAR = dict(RAIL, win="none", cargo="box", cargo_x=(-.5, .5), cargo_h=1.0, stripe=None)
KART = VB(length=1.6, win="none", lift=.08, deck=.24, roof=0, axle_x=(-.32, .32), wheel_r=.15, nose=.05, hood_w=.7, arches=0)

taxon("motor_vehicle.n.01", "self-propelled_vehicle.n.01", "car.n.01", _p=SEDAN, height=1.5)
taxon("hatchback.n.01", _p=HATCH)
taxon("coupe.n.01", "sports_car.n.01", _p=COUPE, color=(215, 30, 35))
taxon("convertible.n.01", _p=dict(COUPE, roof=.62, cab=(-.2, .12), rake_f=.15, rake_r=0))
taxon("racer.n.02", "racing_car.n.01", "hot_rod.n.01", _p=RACE, height=1.1, color=(220, 30, 30))
taxon("limousine.n.01", _p=dict(SEDAN, length=3.2, cab=(-.36, .18), pillars=3), color=(25, 25, 30))
taxon("station_wagon.n.01", "beach_wagon.n.01", "estate_car", _p=dict(SEDAN, cab=(-.46, .22), rake_r=.04))
taxon("minivan.n.01", _p=MINIVAN, color=(150, 160, 175), height=1.8)
taxon("jeep.n.01", "military_vehicle.n.01", _p=JEEP, color=(90, 110, 70), height=1.8)
taxon("sport_utility.n.01", _p=SUV, color=(60, 70, 85), height=1.8)
taxon("cab.n.03", color=(245, 195, 30), lightbar=(250, 250, 240))
taxon("police_cruiser.n.01", "cruiser.n.01", "patrol_car", color=(30, 40, 70), lightbar=(40, 90, 250), stripe=(245, 245, 245))
taxon("go-kart.n.01", "golf_cart.n.01", "dune_buggy.n.01", _p=KART, height=.8)
taxon("van.n.05", "minibus.n.01", "delivery_truck.n.01", "panel_truck.n.01", "van", _p=VAN, height=2.2, color=(235, 235, 232))
taxon("camper.n.02", "recreational_vehicle.n.01", "motor_home", _p=dict(VAN, length=2.6, stripe=(160, 110, 60)), color=(240, 235, 220), height=3.0)
taxon("ambulance.n.01", _p=VAN, stripe=(220, 30, 30), lightbar=(250, 60, 60), color=(245, 245, 245))
taxon("bus.n.01", "trolleybus.n.01", "school_bus.n.01", "coach.n.05", "minibus.n.01", _p=BUS, height=3.2, color=(240, 180, 30))
taxon("minibus.n.01", length=2.3, axle_x=(-.3, .3))
taxon("trolleybus.n.01", pole=1, color=(200, 40, 40))
taxon("truck.n.01", "lorry", "trailer_truck.n.01", _p=TRUCK, height=3.2, color=(35, 105, 185))
taxon("trailer_truck.n.01", length=3.0, axle_x=(-.42, -.32, .15, .36), cab=(.26, .5))
taxon("pickup.n.01", "pickup", _p=PICKUP, height=1.8, color=(170, 40, 35))
taxon("tank_car.n.01", "tanker.n.02", "tank_truck", cargo="tank", cargo_h=1.0, color=(220, 220, 225), cargo_col=(200, 202, 208))
taxon("dump_truck.n.01", cargo="hopper", cargo_h=.9, color=(240, 180, 30), cargo_col=(240, 180, 30))
taxon("fire_engine.n.01", color=(210, 30, 30), cargo_col=(210, 30, 30), lightbar=(250, 60, 60), stripe=(245, 245, 245))
taxon("garbage_truck.n.01", color=(60, 140, 70), cargo_col=(60, 140, 70))
taxon("tow_truck.n.01", cargo="bed", cargo_h=.7, color=(240, 160, 30))
taxon("tractor.n.01", "farm_machine.n.01", "tractor", _p=TRACTOR, height=2.6, color=(60, 150, 60), setting="field")
taxon("harvester.n.02", "combine.n.02", _p=dict(TRACTOR, length=2.4, cab=(.1, .4), cargo="box", cargo_x=(-.5, .05), cargo_h=.85, rear_r=.25,
                                                axle_x=(-.3, .3), hood_w=1.0), height=3.5)
taxon("tracked_vehicle.n.01", "bulldozer.n.01", "caterpillar.n.02", _p=TRACKED, color=(240, 180, 30), height=3.0)
taxon("tank.n.01", "armored_vehicle.n.01", "armored_car.n.02", "panzer", _p=TANK, color=(85, 100, 60), height=2.4)
taxon("armored_personnel_carrier.n.01", "armored_car.n.02", _p=dict(TANK, turret=0, gun=0.0, tracks=0, wheels="chunky", axle_x=(-.32, 0, .32),
                                                                     wheel_r=.2, roof=.85, win="car", cab=(.1, .4), rake_f=.15))
taxon("half_track.n.01", tracks=1)
taxon("snowmobile.n.01", _p=dict(TRACKED, length=2.0, win="none", deck=.55, lift=.2, wheel_r=.14, axle_x=(-.35, 0)), color=(30, 100, 200),
      setting="snow", height=1.2)
# horse-drawn & pushed
taxon("horse-drawn_vehicle.n.01", "cart.n.01", "handcart.n.01", "carriage.n.04", _p=CART, color=WOOD, height=1.6, setting="field")
taxon("wagon.n.01", _p=WAGON, color=WOOD)
taxon("covered_wagon.n.01", "conestoga.n.01", _p=dict(WAGON, cargo="canopy", cargo_x=(-.5, .2)), color=WOOD)
taxon("carriage.n.02", "coach.n.04", "stagecoach.n.01", "buggy.n.01", "hansom.n.01", "cab.n.02", _p=CARRIAGE, color=(40, 40, 45))
taxon("handcart.n.01", "pushcart.n.02", "barrow.n.03", _p=dict(CART, shafts=0, length=1.4, axle_x=(0,), body_x=(-.5, .5), wheel_r=.3))
taxon("buckboard.n.01", _p=CART)
taxon("child's_wagon", "wagon", _p=dict(KART, cargo="open", wheel_r=.15, lift=.2, deck=.45, body_x=(-.5, .4), shafts=0, lamps=0, bumper=0),
      color=(205, 35, 35), height=.6)
taxon("pedicab.n.01", "rickshaw.n.01", "jinrikisha.n.01", _p=dict(CART, length=1.8, axle_x=(-.2,), wheel_r=.32, body_x=(-.5, .1), mat="paint",
                                                                 cargo="canopy", cargo_x=(-.5, .1)), color=(170, 40, 40), height=1.5, setting="street")
taxon("wheelchair.n.01", _p=dict(CART, length=1.0, axle_x=(-.2, .25), wheel_r=.32, rear_r=.32, body_x=(-.4, .3), lift=.4, deck=.75, shafts=0,
                                mat="matte"), color=(50, 60, 90), height=1.0, setting="room")
taxon("baby_buggy.n.01", "pram", "stroller", _p=dict(KART, length=1.1, cargo="canopy", cargo_x=(-.45, .05), lift=.3, deck=.55, wheel_r=.14,
                                                     body_x=(-.45, .3), axle_x=(-.32, .3), lamps=0, bumper=0), color=(40, 60, 110), height=1.0)
taxon("shopping_cart.n.01", "trolley", _p=dict(KART, cargo="open", length=1.4, wheel_r=.08, lift=.35, deck=.9, mat="metal", lamps=0, bumper=0,
                                           axle_x=(-.35, .35)), color=(190, 195, 200), height=1.0)
# rail
taxon("locomotive.n.01", "railcar.n.01", "passenger_car.n.01", "streetcar.n.01", "tramcar.n.01", "train.n.01", "freight_car.n.01",
      "car.n.02", "car.n.04", _p=RAIL, height=3.8, color=(40, 95, 150), setting="field")
taxon("locomotive.n.01", "electric_locomotive.n.01", "diesel_locomotive.n.01", _p=LOCO, color=(190, 50, 40), cargo_col=(190, 50, 40))
taxon("steam_locomotive.n.01", _p=STEAM, color=(40, 90, 60))
taxon("streetcar.n.01", "tramcar.n.01", "tram", pole=1, color=(215, 50, 40), stripe=(245, 235, 200), length=2.8, setting="street")
taxon("freight_car.n.01", "boxcar.n.01", "gondola.n.01", "hopper.n.02", _p=BOXCAR, color=(140, 60, 40), cargo_col=(140, 60, 40))
taxon("gondola.n.01", "hopper.n.02", cargo="hopper", cargo_h=.8)
taxon("bullet_train.n.01", nose=.5, rake_f=.6, color=(240, 240, 245), stripe=(30, 80, 170), roof=.95)
taxon("monorail.n.01", "subway_train.n.01", color=(200, 205, 210), stripe=(30, 120, 200))
taxon("roller_coaster.n.01", _p=dict(RAIL, length=2.2, win="none", cargo="open", roof=0, wheel_r=.1, axle_x=(-.35, .35)), color=(220, 40, 40))
# boats


def BB(**kw):
    """a full boat preset (every hull / superstructure parameter reset, then kw)"""
    d = dict(_F["boat"][2])
    d.update(kw)
    d["family"] = "boat"
    return d


ROWBOAT = BB(length=1.7, hull_h=.4, beam=.33, bow=.75, stern=.2, open=1, seats=2, oars=1, sheer=.08)
CANOE = BB(length=2.6, hull_h=.36, beam=.24, bow=1.0, stern=1.0, sheer=.2, open=1, seats=2)
FLAT = BB(flat=1, bow=.0, stern=.0, length=2.4, hull_h=.25, beam=.4, mat="matte")
SLOOP = BB(length=1.5, hull_h=.24, masts=1, sail="tri", mast_h=1.0, hull2=(30, 60, 120), bow=.8, beam=.22)
TALL = BB(length=2.4, hull_h=.36, masts=3, sail="square", mast_h=1.0, mat="wood", bow=.7, stern=.1, sheer=.1, beam=.28, deck_col=(170, 125, 80), castle=1)
SHIP = BB(length=2.8, hull_h=.4, beam=.32, bow=.9, stern=.15, decks=((-.3, .2, .15), (-.2, .1, .12)), funnels=1, hull2=(170, 40, 35),
          funnel_col=(245, 180, 30), scale=.82)
LINER = dict(SHIP, length=3.0, hull_h=.42, decks=((-.38, .3, .14), (-.3, .25, .12), (-.2, .15, .1)), funnels=2, funnel_col=(220, 40, 30),
             funnel_top=(30, 30, 32), dk_col=(250, 250, 250), rail=1)
YACHT = BB(length=2.0, hull_h=.32, beam=.26, bow=.9, stern=.2, sheer=.1, decks=((-.25, .12, .18), (-.15, .02, .12)), hull2=(30, 60, 120))
SPEED = BB(length=1.8, hull_h=.3, beam=.26, bow=.9, stern=.1, sheer=.1, wheelhouse=(-.05, .1, .12), outboard=1, hull2=(250, 250, 250))
TUG = BB(length=1.8, hull_h=.36, beam=.32, bow=.75, wheelhouse=(-.15, .12, .25), funnels=1, hull2=(30, 30, 35), funnel_col=(30, 30, 32))
SUB = BB(sub=1, length=2.8)

taxon("craft.n.02", "vessel.n.02", "boat.n.01", _p=SHIP, setting="water", animal=False, height=10.0, color=(30, 35, 45))
taxon("boat.n.01", _p=dict(SHIP, length=2.0, decks=((-.2, .15, .16),), funnels=0, hull_h=.36, scale=None), color=(240, 240, 238), height=4.0)
taxon("small_boat.n.01", "rowboat.n.01", "dinghy.n.01", "skiff.n.01", "punt.n.01", "dory.n.01", _p=ROWBOAT, height=1.0, color=(70, 120, 160))
taxon("canoe.n.01", "dugout_canoe.n.01", "pirogue.n.01", _p=CANOE, color=(200, 90, 40), height=.6)
taxon("kayak.n.01", _p=dict(CANOE, open=0, seats=0, deck_col=(240, 180, 30)), color=(240, 180, 30), height=.5)
taxon("gondola.n.02", _p=dict(CANOE, length=2.8, sheer=.35, seats=1), color=(25, 25, 30))
taxon("raft.n.01", "barge.n.01", "lighter.n.01", "scow.n.01", "houseboat.n.01", "pontoon.n.01", _p=FLAT, color=(110, 70, 45), height=2.0)
taxon("barge.n.01", "scow.n.01", wheelhouse=(-.5, -.3, .3), color=(60, 60, 70), deck_col=(130, 100, 60))
taxon("houseboat.n.01", decks=((-.35, .3, .35),), dk_col=(240, 230, 200))
taxon("raft.n.01", deck_col=(170, 130, 80), hull_h=.12, color=(150, 110, 70), masts=1, sail="square", mast_h=1.0, height=1.5)
taxon("sailboat.n.01", "sailing_vessel.n.01", "yawl.n.02", "sloop.n.01", "catamaran.n.01", "dhow.n.01", _p=SLOOP, color=(245, 245, 245), height=8.0)
taxon("sailing_vessel.n.01", "galleon.n.01", "frigate.n.02", "man-of-war.n.01", "clipper.n.02", "brig.n.01", "tall_ship", "privateer.n.02",
      _p=TALL, color=(110, 70, 40), height=30.0)
taxon("schooner.n.02", "ketch.n.01", "yawl.n.02", _p=dict(SLOOP, masts=2, length=2.0), color=(245, 245, 245))
taxon("dhow.n.01", "felucca.n.01", "junk.n.02", sail="lateen", color=(150, 100, 60), mat="wood", hull2=None)
taxon("ship.n.01", _p=SHIP, color=(30, 35, 45), height=20.0)
taxon("yacht.n.01", "motorboat.n.01", "cabin_cruiser.n.01", "powerboat.n.01", _p=YACHT, color=(250, 250, 250), height=4.0)
taxon("speedboat.n.01", "jet_ski", "water_scooter.n.01", "outboard_motorboat.n.01", _p=SPEED, color=(220, 40, 40), height=1.5)
taxon("water_scooter.n.01", "jet_ski", length=1.3, color=(240, 240, 245), hull2=(30, 120, 200), outboard=0)
taxon("liner.n.04", "ocean_liner", "cruise_ship.n.01", "passenger_ship.n.01", _p=LINER, color=(25, 25, 30), height=40.0)
taxon("ferry.n.01", _p=dict(LINER, funnels=1, hull2=(30, 80, 150), decks=((-.35, .3, .16), (-.2, .2, .13))), color=(250, 250, 250), height=15.0)
taxon("tugboat.n.01", "steamboat.n.01", "towboat.n.01", _p=TUG, color=(210, 50, 40), height=6.0)
taxon("fishing_boat.n.01", "trawler.n.02", "smack.n.03", _p=dict(TUG, wheelhouse=(-.3, -.05, .28), masts=1, funnels=0), color=(60, 110, 170), height=6.0)
taxon("warship.n.01", "battleship.n.01", "destroyer.n.04", "cruiser.n.02", "frigate.n.01", "corvette.n.01", "gunboat.n.01",
      _p=dict(SHIP, mat="matte", funnel_col=(110, 115, 120), dk_col=(130, 138, 145), hull2=(130, 138, 145), win=0, masts=1), color=(130, 138, 145), height=30.0)
taxon("aircraft_carrier.n.01", _p=dict(SHIP, mat="matte", flat=1, bow=.4, decks=((.05, .2, .25),), funnels=0, dk_col=(130, 138, 145), win=0,
                                      hull2=None, deck_col=(80, 84, 90)), color=(130, 138, 145), height=60.0)
taxon("tanker.n.01", "cargo_ship.n.01", "freighter.n.01", "container_ship.n.01", "oil_tanker.n.01",
      _p=dict(SHIP, length=3.0, decks=((-.48, -.3, .25), (-.46, -.32, .15)), funnel_col=(240, 240, 240), hull2=(30, 30, 35)), color=(170, 40, 35), height=30.0)
taxon("submarine.n.01", "submersible.n.01", "u-boat.n.01", _p=SUB, color=(55, 60, 66), height=6.0)
taxon("submersible.n.01", "bathyscaphe.n.01", length=1.8, color=(240, 190, 30))
taxon("lifeboat.n.01", _p=dict(ROWBOAT, open=0, seats=0, oars=0, decks=((-.3, .3, .15),)), color=(240, 120, 30))
taxon("ark.n.02", "noah's_ark", _p=dict(FLAT, length=2.6, decks=((-.4, .4, .35),), dk_col=(150, 100, 60), mat="wood", hull_h=.35), color=(130, 85, 50))
taxon("hovercraft.n.01", "hydrofoil.n.03", _p=dict(YACHT, length=2.2, decks=((-.3, .3, .2),)), color=(240, 240, 240))
taxon("lifeboat", "pedalo", "paddleboat", _p=dict(ROWBOAT, oars=0, seats=1), color=(240, 240, 240))
# aircraft
AIR = dict(family="aircraft", setting="sky", flying=True, animal=False)
taxon("aircraft.n.01", "heavier-than-air_craft.n.01", "airplane.n.01", _p=AIR, height=8.0, color=(238, 240, 244))
taxon("airliner.n.01", "jetliner.n.01", "jumbo_jet.n.01", engines=2, stripe=(30, 70, 160))
taxon("jumbo_jet.n.01", engines=4, length=2.8)
taxon("bomber.n.01", length=2.6, engines=4, windows=0, color=(110, 118, 100), mat="matte", sweep=.3, span=1.3, height=10.0)
taxon("fighter.n.02", "jet.n.01", "warplane.n.01", "interceptor.n.01", length=2.4, fus_r=.12, span=.75, sweep=.9, chord=.25, engines=0,
      windows=0, canopy=1, color=(140, 148, 158), mat="matte", tail_h=.35, nose_col=None)
taxon("jet.n.01", color=(238, 240, 244), mat="paint")
taxon("propeller_plane.n.01", "monoplane.n.01", "seaplane.n.01", "light_aircraft", length=2.0, fus_r=.13, span=1.1, sweep=0, engines=0, prop=1, windows=0,
      canopy=1, wing_y=.12, color=(230, 60, 50), stripe=(245, 245, 245), gear=1, height=3.0)
taxon("biplane.n.01", length=1.9, fus_r=.13, span=.9, sweep=0, engines=0, prop=1, windows=0, canopy=0, biplane=1, wing_y=-.1, color=(220, 50, 40),
      gear=1, height=3.0)
taxon("glider.n.01", "sailplane.n.01", length=2.2, fus_r=.09, span=1.6, chord=.09, sweep=0, engines=0, windows=0, canopy=1, wing_y=.06,
      color=(245, 245, 245), height=1.5)
taxon("hang_glider.n.01", family="aircraft", length=1.4, fus_r=.03, span=1.2, sweep=.5, chord=.3, engines=0, windows=0, canopy=0, tail_h=.02,
      color=(230, 50, 50))
taxon("helicopter.n.01", "rotorcraft.n.01", "autogiro.n.01", kind="heli", length=2.0, color=(220, 50, 40), height=4.0)
taxon("lighter-than-air_craft.n.01", "airship.n.01", "blimp.n.02", kind="blimp", length=2.6, color=(205, 208, 214), height=15.0)
taxon("balloon.n.01", "hot-air_balloon.n.01", kind="balloon", color=(225, 50, 45), height=15.0)
taxon("drone.n.04", "unmanned_aerial_vehicle", kind="heli", length=1.4, color=(60, 60, 66), height=.3)
taxon("parachute.n.01", family="aircraft", kind="chute", color=(240, 120, 30), height=6.0, setting="sky", flying=True)
# rockets, missiles, space
ROCK = dict(family="rocket", animal=False)
taxon("rocket.n.01", "missile.n.01", _p=ROCK, setting="field", height=30.0, color=(235, 235, 238), nose_col=(210, 40, 40))
taxon("rocket.n.01", flying=False)
taxon("spacecraft.n.01", "space_shuttle.n.01", "space_capsule.n.01", family="rocket", setting="space", height=30.0, nose_col=(210, 40, 40), window=1)
taxon("missile.n.01", "guided_missile.n.01", "ballistic_missile.n.01", "intercontinental_ballistic_missile.n.01", "cruise_missile.n.01",
      profile=((.0, 0), (.16, .01), (.16, .82), (.1, .94), (.0, 1.0)), fins=4, fin_w=.14, fin_h=.15, nose_col=(200, 40, 40), color=(225, 228, 230))
taxon("missile.n.01", "guided_missile.n.01", "cruise_missile.n.01", "surface-to-air_missile.n.01", "air-to-air_missile.n.01", orient="side",
      length=4.0, flame=1, setting="sky", flying=True, height=1.0)
taxon("space_probe.n.01", "satellite.n.03", "artificial_satellite.n.01", "space_station.n.01", kind="probe", setting="space", flying=True,
      color=(215, 170, 60), height=3.0)
taxon("projectile.n.01", "missile.n.02", family="rocket", orient="side", length=3.2, setting="table", height=.2,
      profile=((.0, 0), (.18, .0), (.18, .7), (.12, .9), (.0, 1.0)), fins=0, nose_col=None, color=(190, 150, 70), mat="metal")
taxon("bullet.n.01", "slug.n.02", orient="up", length=1.0, profile=((.0, 0), (.13, .0), (.13, .55), (.1, .85), (.04, .98), (.0, 1.0)),
      color=(200, 120, 70), nose_col=None, body2=None, height=.03)
taxon("ammunition.n.01", "cartridge.n.01", "round.n.13", "shell.n.08", "shot.n.12", family="rocket", orient="up", length=1.0, fins=0,
      profile=((.0, 0), (.14, .0), (.14, .6), (.1, .7), (.1, .82), (.07, .95), (.0, 1.0)), nose_col=(185, 110, 65), nose_from=.7,
      color=(215, 175, 80), mat="metal", height=.08, setting="table")
taxon("shell.n.08", "artillery_shell", profile=((.0, 0), (.2, .0), (.2, .6), (.14, .88), (.0, 1.0)), color=(110, 115, 90), nose_col=(180, 140, 60),
      height=.4, band=(185, 110, 65))
taxon("torpedo.n.06", "torpedo.n.05", alias=None, family="rocket", kind="rocket", orient="side", length=5.0, profile=((.0, 0), (.15, .05), (.16, .3), (.16, .85), (.0, 1.0)),
      fins=4, fin_w=.1, fin_h=.08, color=(70, 75, 80), nose_col=None, setting="water", height=.6)
taxon("bomb.n.01", "explosive_device.n.01", family="rocket", kind="bomb", color=(35, 35, 40), height=.4, setting="field")
taxon("atom_bomb.n.01", "nuclear_weapon.n.01", "hydrogen_bomb.n.01", "aerial_bomb", "bomblet", family="rocket", kind="rocket", orient="side",
      length=2.4, profile=((.0, 0), (.08, .0), (.1, .2), (.18, .45), (.18, .8), (.1, .96), (.0, 1.0)), fins=4, fin_w=.08, fin_h=.2,
      color=(70, 80, 70), nose_col=None, fin_col=(60, 65, 60), height=1.5, mat="matte", band=(240, 200, 40))
taxon("grenade.n.01", "hand_grenade", family="rocket", kind="rocket", orient="up", fins=0,
      profile=((.0, 0), (.2, .02), (.3, .2), (.31, .45), (.25, .68), (.1, .74), (.09, .86), (.0, .88)), color=(80, 95, 60), mat="matte",
      nose_col=(120, 120, 110), nose_from=.72, height=.12, setting="table")
taxon("mine.n.02", "land_mine.n.01", family="rocket", kind="rocket", orient="up", fins=0, profile=((.0, 0), (.6, 0), (.62, .15), (.55, .3), (.15, .32), (.12, .4), (.0, .4)),
      color=(80, 90, 65), mat="matte", nose_col=(50, 50, 50), nose_from=.3, height=.12, setting="field")
# two-wheelers
CYC = dict(family="cycle", setting="street", animal=False)
taxon("bicycle.n.01", _p=CYC, height=1.0, color=(40, 120, 200))
taxon("tricycle.n.01", "trike", _p=CYC, kind="trike", wheel_r=.26, height=.8, color=(220, 40, 40))
taxon("scooter.n.02", "scooter", _p=CYC, kind="kick", height=.9, color=(40, 170, 120))
taxon("motor_scooter.n.01", "vespa", "moped.n.01", _p=CYC, kind="moped", height=1.2, color=(140, 200, 190))
taxon("motorcycle.n.01", "minibike.n.01", "trail_bike.n.01", _p=CYC, kind="motor", height=1.2, color=(200, 40, 40))
# sleds and boards
taxon("sled.n.01", "bobsled.n.01", "sleigh", "toboggan.n.01", family="sled", setting="snow", animal=False, height=.4, color=None)
taxon("sleigh", back=1, height=1.3, length=2.0)
taxon("bobsled.n.01", back=1, length=2.2, height=1.0, color=(30, 80, 200))
taxon("toboggan.n.01", runners=0, curl=1, length=2.2, deck_h=.06)
taxon("skateboard.n.01", "longboard", family="sled", wheels=1, curl=0, runners=0, deck_h=.2, length=3.0, deck_col=(60, 60, 66), setting="street",
      height=.12, color=None)

# ---- hand-made concepts that have pixel art but no 3D model borrow these (word-level taxa are used ALONE there,
# so each one carries a full preset)
taxon("excavator", "power_shovel.n.01", "backhoe.n.01", "digger", _p=dict(TRACKED, length=1.9, body_x=(-.5, .12), cab=(-.25, .08), axle_x=(-.38, .02),
                                                                  boom="digger", roof=.92), color=(240, 180, 30), height=3.6, setting="field")
taxon("bulldozer", "bulldozer.n.01", _p=dict(TRACKED, blade=1, length=1.8, body_x=(-.5, .3), cab=(-.4, -.05), axle_x=(-.36, .2)), color=(240, 180, 30),
      height=3.0, setting="field")
taxon("forklift", "forklift.n.01", _p=VB(length=1.45, body_x=(-.5, .32), cab=(-.4, .25), roof=1.0, deck=.48, lift=.12, win="none", canopy=1,
                                         axle_x=(-.3, .2), wheel_r=.15, rear_r=.13, boom="forks", nose=0, bumper=0, roof_col=(40, 40, 44), scale=.85),
      color=(240, 170, 30), height=2.2)
taxon("golf cart", "golfcart.n.01", _p=dict(KART, length=1.5, cab=(-.35, .2), roof=1.0, canopy=1, deck=.42, lift=.12, wheel_r=.13, nose=.08,
                                            cargo="open", cargo_x=(-.5, -.3), cargo_h=.6), color=(245, 245, 240), height=1.8, setting="field")
taxon("go kart", "go-kart.n.01", _p=dict(KART, length=1.8, wheel_r=.17, cargo=None, driver=1, cab=(-.25, .15)), color=(220, 40, 40), height=.65)
taxon("f1 car", "racer.n.02", "racing_car.n.01", _p=dict(RACE, length=3.0, wing=1, axle_x=(-.36, .36), wheel_r=.21), color=(220, 30, 30), height=1.0)
taxon("shopping cart", "shopping_cart.n.01", _p=VB(length=1.3, win="none", roof=0, cargo="basket", cargo_x=(-.34, .5), cargo_h=.95, deck=.42,
                                                   lift=.0, body_x=(-.01, .01), axle_x=(-.32, .42), wheel_r=.07, lamps=0, bumper=0, arches=0,
                                                   nose=0, cargo_col=(195, 200, 208), scale=.9), color=(195, 200, 208), height=1.0)
taxon("snowmobile", "snowmobile.n.01", _p=dict(TRACKED, length=2.2, win="none", deck=.48, lift=.22, wheel_r=.11, axle_x=(-.4, -.05),
                                               body_x=(-.5, .45), nose=.3, ski=1, lamps=1, roof=0), color=(30, 100, 200), height=1.2, setting="snow")
taxon("unicycle", "unicycle.n.01", family="cycle", kind="uni", wheel_r=.3, wheels=1, frame_col=None, basket=0, engine=0, scale=None,
      color=(220, 40, 40), height=1.3)
taxon("ufo", "flying_saucer.n.01", "unidentified_flying_object", family="aircraft", **{k: v for k, v in _F["aircraft"][2].items() if k != "kind"},
      kind="saucer", color=(180, 186, 196), height=3.0, flying=True, setting="sky")
taxon("hot air balloon", "hot-air_balloon.n.01", family="aircraft", **{k: v for k, v in _F["aircraft"][2].items() if k != "kind"},
      kind="balloon", color=(225, 50, 45), height=15.0, flying=True, setting="sky")
taxon("pirate ship", "pirate.n.03", "galleon.n.01", "galleon", _p=dict(TALL, sail_col=(240, 235, 220), deck_col=(160, 115, 70), length=1.8, scale=.85, beam=.24), color=(95, 60, 35),
      height=14.0, setting="water")
taxon("pirate ship", "pirate.n.03", sail_col=(35, 35, 38))
taxon("schooner", _p=dict(SLOOP, masts=2, length=2.0), color=(245, 245, 245), height=10.0, setting="water")
taxon("raft", "raft.n.01", setting="water")
taxon("sled", _p=dict(_F["sled"][2]), family="sled", color=(200, 40, 40), height=.3, setting="snow")
taxon("rocket", _p=dict(_F["rocket"][2]), family="rocket", color=(235, 235, 238), nose_col=(210, 40, 40), window=1, height=14.0, setting="field")
taxon("spaceship", "starship.n.01", "spaceship.n.01", _p=dict(_F["rocket"][2]), family="rocket", color=(220, 224, 230), nose_col=(40, 90, 200),
      fin_col=(40, 90, 200), window=1, flame=1, height=8.0, setting="space")
taxon("balloon", "balloon.n.02", family="lathe", profile=((.0, 0), (.04, .02), (.02, .05), (.1, .1), (.24, .2), (.33, .35), (.37, .55), (.33, .78), (.2, .94), (.0, 1.0)),
      handle=0, spout=0, hollow=0.0, knob=0, spec=.9, rough=.1, tex=None, band=None, band_y=.5, emit=0.0, color=(220, 40, 50), height=.4,
      setting="field")

# ---- pinned senses: WordNet's most frequent sense of these words is a person / abstraction / other thing
for _w, _s in (("van", "van.n.05"), ("torpedo", "torpedo.n.06"), ("satellite", "artificial_satellite.n.01"), ("schooner", "schooner.n.02"),
               ("scooter", "scooter.n.02"), ("fighter", "fighter.n.02"), ("tug", "tugboat.n.01"), ("liner", "liner.n.04"),
               ("carrier", "aircraft_carrier.n.01"), ("racer", "racer.n.02"), ("sub", "submarine.n.01"), ("cruiser", "cruiser.n.02"),
               ("tender", "tender.n.04"), ("coach", "bus.n.01"), ("camper", "camper.n.02"), ("tram", "streetcar.n.01"), ("jet", "jet.n.01"), ("bomber", "bomber.n.01")):
    _taxon(_w, synset=_s)
