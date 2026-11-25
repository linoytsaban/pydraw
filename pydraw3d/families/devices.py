"""Device families (boxy machines, appliances, electronics) and toy-style firearms.

device : a rounded box (or slab / cylinder / laptop / monitor-on-stand) whose FRONT (-z, the side the camera sees)
         carries the features that make it read as a kind of machine: a glowing screen, a door (full / glass /
         round porthole / split fridge doors / side door), knobs, a button grid, a round gauge dial, vents, speaker
         grilles, a lens; on top: toaster slots, hob burners, engine cylinders, an antenna, a paper slot, a carry
         handle; under it: feet, legs, a stand, wheels. Appliances, electronics, engines, pumps, generators,
         gauges, safes, slot machines, consoles...
firearm: a gun in side view facing +x: barrel, receiver, stock (rifle / none), pistol grip, magazine (box / drum /
         tube), scope, double barrel, wood or black furniture. Pistols, rifles, shotguns, muskets, machine guns.
"""
import numpy as np
from . import family, FAMILIES as _F
from . import taxon as _taxon
from ..models import Part, V, darker
from .. import sdf as S

SCREEN = (40, 140, 220)
DARKG = (28, 30, 34)
CHROME = (212, 215, 222)
GLASS = (30, 36, 46)


def _lighter(c, k):
    return tuple(min(255, v + (255 - v) * k) for v in c)


def zcyl(p, x, y, z, r, h, rr=0.0):
    """cylinder with its axis along z, centred (x, y, z), radius r, half-length h"""
    return S.cylinder(p[:, [0, 2, 1]], V(x, z, y), r, h, rr)


def xcyl(p, x, y, z, r, h, rr=0.0):
    return S.cylinder(p[:, [1, 0, 2]], V(y, x, z), r, h, rr)


def ztorus(p, x, y, z, R, r):
    return S.torus(p[:, [0, 2, 1]], V(x, z, y), R, r)


def _fin(kind):
    return {"plastic": dict(spec=.5, rough=.3), "glossy": dict(spec=.9, rough=.12), "metal": dict(spec=.8, rough=.25),
            "matte": dict(spec=.2, rough=.65), "wood": dict(spec=.25, rough=.55, tex="wood"), "cast": dict(spec=.4, rough=.55, tex="speckle")}.get(kind, dict(spec=.5, rough=.3))


def _aspect_dev(P):
    if P.shape in ("wheel", "headphones", "robot", "fan", "turbine", "pad", "watch", "gear"):
        return {"gear": 1.0, "wheel": 1.0, "headphones": .95, "robot": .85, "fan": .8, "turbine": .8, "pad": 1.6, "watch": .7}[P.shape]
    if P.shape == "laptop":
        return P.bw
    return P.bw + (.25 if P.handle == "side" else 0) + (.15 if P.pipes else 0)


# ================================================================ device
@family("device", aspect=_aspect_dev, shape="box", bw=.9, bd=.55, rad=.06, lift=0.0, top=0.0, finish="plastic", panel=None,
        screen=None, screen_col=SCREEN, door=None, door_col=None, knobs=0, knob_y=.85, knob_x=(.1, .9), knob_col=DARKG,
        buttons=None, btn_box=(.62, .25, .92, .6), btn_col=(200, 202, 206), dial=0.0, dial_xy=(.5, .55), dial_col=(245, 242, 230),
        vents=0, vent_box=(.1, .05, .9, .25), grille=0, lens=0.0, lens_xy=(.5, .5), handle=None, antenna=0, slots=0, burners=0,
        cyls=0, pipes=0, feet=1, legs=0, stand=0, wheels=0, tray=0, kbd=0, led=None, stripe=None, reels=0, horn=0, platter=0, base_col=None)
def f_device(P, col, inst=None):
    """Face features use fractions of the front face: (fx, fy) in [0,1]^2, x from left to right, y from bottom to top."""
    col = col or P.base_col
    body_c = col or (150, 152, 158)
    fin = _fin(P.finish)
    trim = P.panel or (DARKG if max(body_c) > 110 else (190, 192, 198))
    parts = []
    # ---- overall layout: body box from y0 to y1, width bw, depth bd (front at z = -bd/2)
    if P.shape == "laptop":
        return _laptop(P, body_c, fin)
    if P.shape == "fan":   # electric fan: round cage with blades on a neck and a round base
        cy, R = .62, .36
        base = lambda p: S.cylinder(p, V(0, .03, 0), .26, .03, .02)
        neck = lambda p: np.minimum(S.capsule(p, (0, .05, .05), (0, cy, .05), .03), S.ellipsoid(p, V(0, cy, .14), V(.1, .1, .13)))
        cage = lambda p: np.minimum(ztorus(p, 0, cy, 0, R, .018),
                                    np.maximum(np.abs(np.mod(np.arctan2(p[:, 1] - cy, p[:, 0]), np.pi / 8) - np.pi / 16) * np.hypot(p[:, 0], p[:, 1] - cy) - .006,
                                               np.maximum(np.hypot(p[:, 0], p[:, 1] - cy) - R, np.abs(p[:, 2] + .02 * 0) - .03 - .0)) * .8)

        def blades(p):
            a = np.arctan2(p[:, 1] - cy, p[:, 0])
            a = np.mod(a + np.pi / 3, 2 * np.pi / 3) - np.pi / 3
            r = np.hypot(p[:, 0], p[:, 1] - cy)
            lx, ly = r * np.cos(a), r * np.sin(a)
            d2 = (np.hypot((lx - .17) / .15, ly / .08) - 1) * .07
            return np.maximum(d2, np.abs(p[:, 2] + .005) - .012)
        hub = lambda p: zcyl(p, 0, cy, -.01, .06, .04, .02)
        return [Part(base, body_c, **fin), Part(neck, body_c, **fin), Part(cage, CHROME, spec=.9, rough=.2),
                Part(blades, P.panel or (90, 160, 230), spec=.5, rough=.3), Part(hub, body_c, **fin)]
    if P.shape == "headphones":   # an arched headband and two ear cups
        R = .38
        band = lambda p: np.maximum(S.torus(p[:, [0, 2, 1]], V(0, 0, .5), R, .035), .5 - p[:, 1])
        cups = lambda p: np.minimum.reduce([xcyl(p, sx * R, .38, 0, .17, .07, .05) for sx in (-1, 1)])
        pads = lambda p: np.minimum.reduce([xcyl(p, sx * (R - .09), .38, 0, .14, .03, .03) for sx in (-1, 1)])
        arms = lambda p: np.minimum.reduce([S.capsule(p, (sx * R, .5, 0), (sx * R, .56, 0), .04) for sx in (-1, 1)])
        return [Part(band, body_c, **fin), Part(cups, body_c, **fin), Part(pads, P.panel or (40, 40, 44), spec=.2, rough=.7), Part(arms, CHROME, spec=1, rough=.15)]
    if P.shape == "robot":   # toy robot: box head with glowing eyes and an antenna, box body with a panel, arms, legs
        head = lambda p: S.rbox(p, V(0, .8, 0), (.2, .13, .17), .05)
        eyes = lambda p: np.minimum(zcyl(p, -.08, .82, -.17, .045, .02, .01), zcyl(p, .08, .82, -.17, .045, .02, .01))
        ant = lambda p: np.minimum(S.capsule(p, (0, .93, 0), (0, 1.0, 0), .012), S.sphere(p, V(0, 1.0, 0), .03))
        body = lambda p: S.rbox(p, V(0, .5, 0), (.25, .16, .17), .05)
        panel = lambda p: S.rbox(p, V(0, .52, -.17), (.13, .08, .012), .02)
        arms = lambda p: np.minimum(S.capsule(p, (-.3, .6, 0), (-.36, .38, -.04), .045), S.capsule(p, (.3, .6, 0), (.36, .38, -.04), .045))
        hands = lambda p: np.minimum(S.sphere(p, V(-.37, .34, -.05), .06), S.sphere(p, V(.37, .34, -.05), .06))
        legs = lambda p: np.minimum(S.rbox(p, V(-.12, .2, 0), (.06, .14, .07), .03), S.rbox(p, V(.12, .2, 0), (.06, .14, .07), .03))
        feet = lambda p: np.minimum(S.rbox(p, V(-.12, .03, -.03), (.09, .03, .11), .02), S.rbox(p, V(.12, .03, -.03), (.09, .03, .11), .02))
        eye_c = P.screen_col
        return [Part(head, body_c, **fin), Part(eyes, eye_c, spec=1, rough=.05, emit=.7), Part(ant, CHROME, spec=1, rough=.1),
                Part(body, body_c, **fin), Part(panel, eye_c, spec=1, rough=.05, emit=.4), Part(arms, darker(body_c, .85), **fin),
                Part(hands, DARKG, spec=.5, rough=.3), Part(legs, darker(body_c, .85), **fin), Part(feet, DARKG, spec=.5, rough=.3)]
    if P.shape == "turbine":   # wind turbine: tapered white tower, nacelle, three long blades facing the camera
        hy = .62
        tower = lambda p: S.lathe(p, [(.04, 0), (.022, hy)])
        nac = lambda p: S.capsule(p, (0, hy, -.02), (0, hy, .12), .035)
        hub = lambda p: S.sphere(p, V(0, hy, -.04), .035)

        def blades(p):
            a = np.arctan2(p[:, 1] - hy, p[:, 0]) - np.pi / 2
            a = np.mod(a + np.pi / 3, 2 * np.pi / 3) - np.pi / 3
            r = np.hypot(p[:, 0], p[:, 1] - hy)
            lx, ly = r * np.cos(a), r * np.sin(a)
            d2 = np.maximum(np.abs(ly) - .025 * (1 - np.clip(lx / .38, 0, 1)) - .006, np.maximum(lx - .37, -lx))
            return np.maximum(d2, np.abs(p[:, 2] + .045) - .008)
        return [Part(tower, body_c, spec=.5, rough=.3), Part(nac, body_c, spec=.5, rough=.3), Part(hub, body_c, spec=.5, rough=.3),
                Part(blades, body_c, spec=.5, rough=.3)]
    if P.shape == "pad":   # game controller: a wide body with two handle lobes, a d-pad, four buttons, two sticks
        body = lambda p: S.smin(S.rbox(p, V(0, .55, 0), (.55, .22, .16), .15),
                                np.minimum(S.capsule(p, (-.42, .5, 0), (-.55, .2, 0), .17), S.capsule(p, (.42, .5, 0), (.55, .2, 0), .17)), .1)
        dpad = lambda p: np.minimum(S.rbox(p, V(-.38, .6, -.17), (.11, .035, .02), .01), S.rbox(p, V(-.38, .6, -.17), (.035, .11, .02), .01))
        btn_cols = [(230, 60, 60), (60, 190, 90), (60, 120, 230), (240, 200, 50)]
        bpos = [(.38, .7), (.38, .5), (.28, .6), (.48, .6)]
        sticks = lambda p: np.minimum(zcyl(p, -.15, .42, -.17, .07, .03, .02), zcyl(p, .15, .42, -.17, .07, .03, .02))
        return ([Part(body, body_c, **fin), Part(dpad, DARKG, spec=.5, rough=.3), Part(sticks, DARKG, spec=.5, rough=.4)]
                + [Part(lambda p, x=x, y=y: zcyl(p, x, y, -.17, .045, .025, .015), c, spec=.8, rough=.15) for (x, y), c in zip(bpos, btn_cols)])
    if P.shape == "watch":   # wristwatch: a round face on a vertical strap loop
        face = lambda p: zcyl(p, 0, .5, -.02, .3, .07, .04)
        dialf = lambda p: zcyl(p, 0, .5, -.07, .25, .025, .01)
        hands = lambda p: np.minimum(S.capsule(p, (0, .5, -.1), (0, .68, -.1), .015), S.capsule(p, (0, .5, -.1), (.13, .45, -.1), .015))
        strap = lambda p: S.rbox(p, V(0, .5, .04), (.15, .5, .03), .03)   # the band running up and down from the face
        crown = lambda p: xcyl(p, .32, .5, -.02, .035, .03, .01)
        return [Part(strap, P.panel or (110, 70, 40), spec=.3, rough=.6), Part(face, body_c, spec=1, rough=.12), Part(dialf, P.dial_col, spec=.6, rough=.2),
                Part(hands, (25, 25, 28)), Part(crown, body_c, spec=1, rough=.12)]
    if P.shape == "gear":   # cog wheel: a toothed disc with a hub hole, facing the camera
        R, n = .4, 12

        def cog(p):
            qx, qy = p[:, 0], p[:, 1] - .5
            a = np.arctan2(qy, qx)
            r = np.hypot(qx, qy)
            st = 2 * np.pi / n
            aa = np.mod(a + st / 2, st) - st / 2
            tooth = np.maximum(np.abs(r * np.sin(aa)) - .045, np.abs(r * np.cos(aa) - R - .03) - .06)
            d2 = np.minimum(r - R, tooth)
            d2 = np.maximum(d2, .09 - r)
            return np.maximum(d2, np.abs(p[:, 2]) - P.bd / 2) * .9
        return [Part(cog, body_c, spec=.9, rough=.2), Part(lambda p: np.maximum(zcyl(p, 0, .5, 0, .2, P.bd / 2 + .02, .02), .1 - np.hypot(p[:, 0], p[:, 1] - .5)),
                                                         darker(body_c, .8), spec=.9, rough=.2)]
    if P.shape == "wheel":   # a wheel standing on its tread: tyre, rim, hub, spokes (also brakes, pulleys, gears)
        R = .5
        tyre = lambda p: zcyl(p, 0, R, 0, R, P.bd / 2, P.bd / 2 * .8)
        rim = lambda p: np.minimum(np.maximum(zcyl(p, 0, R, 0, R * .66, P.bd / 2 + .01, .02), -zcyl(p, 0, R, 0, R * .5, 1, 0)),
                                   zcyl(p, 0, R, 0, R * .16, P.bd / 2 + .03, .02))
        sp = lambda p: np.maximum(np.minimum.reduce([np.maximum(np.abs(p[:, 0] * np.sin(a) - (p[:, 1] - R) * np.cos(a)) - .035,
                                                                np.abs(p[:, 2]) - P.bd / 2 + .02) for a in np.arange(5) * np.pi / 5]),
                                  zcyl(p, 0, R, 0, R * .55, 1, 0))
        return [Part(tyre, col or (28, 28, 30), spec=.15, rough=.75), Part(rim, P.panel or CHROME, spec=.9, rough=.2),
                Part(sp, P.panel or CHROME, spec=.9, rough=.2)]
    if P.shape == "horseshoe":   # horseshoe magnet: a red U opening downward with silver pole tips
        R, r = P.bw * .32, P.bw * .13
        cy = 1.0 - R - r

        def u(p):
            return np.minimum(np.maximum(ztorus(p, 0, cy, 0, R, r), cy - p[:, 1]),
                              np.minimum(S.capsule(p, (-R, cy, 0), (-R, .12, 0), r), S.capsule(p, (R, cy, 0), (R, .12, 0), r)))
        tips = lambda p: np.minimum(S.capsule(p, (-R, .12, 0), (-R, r * .9, 0), r * 1.02),
                                    S.capsule(p, (R, .12, 0), (R, r * .9, 0), r * 1.02))
        return [Part(u, body_c, spec=.8, rough=.2), Part(tips, CHROME, spec=1, rough=.12)]
    stand_h = .2 if P.stand else 0.0
    y0 = max(P.lift, .05 if P.feet else 0.0, stand_h, .14 if P.wheels else 0.0, .3 if P.legs else 0.0)
    y1 = 1.0 - P.top
    bw, bd, bh = float(P.bw), float(P.bd), y1 - y0
    zf = -bd / 2
    rad = min(P.rad, bw / 2 - .01, bd / 2 - .01, bh / 2 - .01)

    def F(fx, fy):
        return -bw / 2 + fx * bw, y0 + fy * bh

    if P.shape == "cyl":   # vertical drum (water heater, boiler, pump housing, washing drum on its end)
        def body(p):
            return S.cylinder(p, V(0, (y0 + y1) / 2, 0), bw / 2, bh / 2, rad)
        zf = -bw / 2 * .98
    elif P.shape == "hcyl":   # horizontal drum (motor, compressor tank, turbine)
        def body(p):
            return xcyl(p, 0, (y0 + y1) / 2, 0, bh / 2, bw / 2, rad)
        zf = -bh / 2 * .7
    elif P.shape == "round":   # pebble shape (robot vacuum, speaker, kettle-like gadget)
        def body(p):
            return S.ellipsoid(p, V(0, (y0 + y1) / 2, 0), V(bw / 2, bh / 2, bd / 2))
        zf = -bd / 2 * .8
    else:
        def body(p):
            return S.rbox(p, V(0, (y0 + y1) / 2, 0), (bw / 2, bh / 2, bd / 2), rad)
    parts.append(Part(body, body_c, **fin))
    fz = zf - .004   # front plane for features

    def plate(x0, y0_, x1, y1_, th=.012, r=.02, z=None):
        z = fz if z is None else z
        (ax, ay), (bx, by) = F(x0, y0_), F(x1, y1_)
        return lambda p: S.rbox(p, V((ax + bx) / 2, (ay + by) / 2, z), (abs(bx - ax) / 2, abs(by - ay) / 2, th), min(r, abs(bx - ax) / 2, abs(by - ay) / 2))

    # ---- door
    if P.door:
        dcol = P.door_col or darker(body_c, .96)
        if P.door == "full":
            parts.append(Part(plate(.04, .04, .96, .96, .01, .03), dcol, **fin))
        elif P.door == "split":   # fridge: freezer door on top, main door below, with a gap
            parts.append(Part(lambda p: np.minimum(plate(.03, .03, .97, .64, .01, .03)(p), plate(.03, .67, .97, .97, .01, .03)(p)), dcol, **fin))
        elif P.door in ("glass", "left"):   # oven / microwave: a dark glass window in a door
            box = (.05, .1, .95, .72) if P.door == "glass" else (.05, .1, .66, .9)
            parts.append(Part(plate(*box, .01, .03), dcol, **fin))
            parts.append(Part(plate(box[0] + .07, box[1] + .1, box[2] - .07, box[3] - .1, .016, .03), GLASS, spec=1, rough=.05))
        elif P.door == "round":   # washing machine porthole
            cx, cy = F(.5, .42)
            r = min(bw, bh) * .3
            parts.append(Part(lambda p: np.maximum(ztorus(p, cx, cy, fz - .01, r, r * .2), -(p[:, 2] - fz) - .04), (210, 212, 218), spec=.9, rough=.15))
            parts.append(Part(lambda p: zcyl(p, cx, cy, fz, r * .95, .02, .01), GLASS, spec=1, rough=.05))
    # ---- screen
    if P.screen:
        x0, y0_, x1, y1_ = P.screen
        parts.append(Part(plate(x0 - .025, y0_ - .025 * bw / bh, x1 + .025, y1_ + .025 * bw / bh, .008, .02), DARKG, spec=.7, rough=.2))
        parts.append(Part(plate(x0, y0_, x1, y1_, .012, .015), P.screen_col, spec=1, rough=.05, emit=.55))
    # ---- control features
    if P.knobs:
        n = int(P.knobs)
        xs = np.linspace(P.knob_x[0], P.knob_x[1], n) if n > 1 else [(P.knob_x[0] + P.knob_x[1]) / 2]
        kr = min(.055, bw / (n * 3.2))
        pts = [F(x, P.knob_y) for x in xs]
        parts.append(Part(lambda p: np.minimum.reduce([zcyl(p, x, y, fz - .02, kr, .025, .012) for x, y in pts]), P.knob_col, spec=.6, rough=.3))
    if P.buttons:
        nc, nr = P.buttons
        bx0, by0, bx1, by1 = P.btn_box
        ax, ay = F(bx0, by0)
        bx, by = F(bx1, by1)
        sx, sy = (bx - ax) / nc, (by - ay) / nr
        cxm, cym = (ax + bx) / 2, (ay + by) / 2

        def btn(p):
            q = p.copy()
            q[:, 0] = np.clip(np.round((p[:, 0] - ax - sx / 2) / sx), 0, nc - 1) * sx + ax + sx / 2
            q[:, 1] = np.clip(np.round((p[:, 1] - ay - sy / 2) / sy), 0, nr - 1) * sy + ay + sy / 2
            q[:, 2] = 0
            return S.rbox(p - q, V(0, 0, fz - .006), (sx * .36, sy * .36, .012), min(sx, sy) * .15)
        parts.append(Part(btn, P.btn_col, spec=.5, rough=.3))
    if P.dial:
        cx, cy = F(*P.dial_xy)
        r = P.dial * min(bw, bh)
        parts.append(Part(lambda p: np.maximum(ztorus(p, cx, cy, fz - .012, r, .025), -(p[:, 2] - fz) - .05), CHROME, spec=1, rough=.12))
        parts.append(Part(lambda p: zcyl(p, cx, cy, fz, r, .012, .005), P.dial_col, spec=.6, rough=.2))
        parts.append(Part(lambda p: np.minimum(S.capsule(p, (cx, cy, fz - .02), (cx + r * .55, cy + r * .5, fz - .02), .012),
                                               zcyl(p, cx, cy, fz - .02, .025, .008)), (200, 40, 35), spec=.5, rough=.3))
        # tick marks around the dial face
        parts.append(Part(lambda p: np.maximum(np.maximum(np.abs(np.hypot(p[:, 0] - cx, p[:, 1] - cy) - r * .82) - r * .07,
                                                          np.abs(np.mod(np.arctan2(p[:, 1] - cy, p[:, 0] - cx), np.pi / 6) - np.pi / 12) * r * .8 - .012),
                                               np.abs(p[:, 2] - fz + .014) - .004), (30, 30, 34)))
    if P.vents:
        vx0, vy0, vx1, vy1 = P.vent_box
        (ax, ay), (bx, by) = F(vx0, vy0), F(vx1, vy1)
        n = int(P.vents)
        pitch = (by - ay) / n

        def vent(p):
            q = p.copy()
            q[:, 1] = np.mod(p[:, 1] - ay, pitch) - pitch / 2
            d = S.rbox(q, V((ax + bx) / 2, 0, fz), ((bx - ax) / 2, pitch * .22, .012), .006)
            return np.maximum(d, np.abs(p[:, 1] - (ay + by) / 2) - (by - ay) / 2)
        parts.append(Part(vent, darker(body_c, .55), spec=.3, rough=.5))
    if P.grille:   # speaker cones
        n = int(P.grille)
        ys = [.7, .3] if n == 2 else [.5] if n == 1 else list(np.linspace(.2, .8, n))
        r = min(bw * .34, bh / (n * 2.3))
        pts = [F(.5 if P.screen is None else .82, y) for y in ys]
        parts.append(Part(lambda p: np.minimum.reduce([zcyl(p, x, y, fz, r, .012, .006) for x, y in pts]), (40, 40, 44), spec=.2, rough=.8, tex="speckle"))
        parts.append(Part(lambda p: np.minimum.reduce([S.sphere(p, V(x, y, fz + r * .25), r * .45) for x, y in pts]), (70, 70, 76), spec=.5, rough=.4))
    if P.lens:
        cx, cy = F(*P.lens_xy)
        r = P.lens * min(bw, bh)
        parts.append(Part(lambda p: zcyl(p, cx, cy, fz - r * .45, r, r * .45, .02), (35, 35, 38), spec=.6, rough=.3))
        parts.append(Part(lambda p: zcyl(p, cx, cy, fz - r * .92, r * .7, .012, .005), (40, 70, 120), spec=1, rough=.04))
    if P.reels:   # slot machine: three reels behind a window
        pts = [F(x, .62) for x in (.25, .5, .75)]
        parts.append(Part(lambda p: np.minimum.reduce([S.rbox(p, V(x, y, fz), (bw * .1, bh * .1, .015), .01) for x, y in pts]), (250, 250, 245), spec=.4, rough=.3))
        parts.append(Part(lambda p: np.minimum.reduce([S.sphere(p, V(x, y, fz - .01), min(bw, bh) * .05) for x, y in pts]), (220, 40, 40), spec=.6, rough=.3))
    if P.led:
        x, y = F(.9, .9)
        parts.append(Part(lambda p: S.sphere(p, V(x, y, fz), .022), P.led, spec=1, rough=.1, emit=.8))
    if P.stripe:
        parts.append(Part(lambda p: np.maximum(body(p) - .006, np.abs(p[:, 1] - (y0 + bh * .82)) - bh * .04), P.stripe, **fin))
    # ---- handle
    if P.handle == "bar_v":
        (x, ya), (_, yb) = F(.88, .35), F(.88, .8)
        parts.append(Part(lambda p: S.rbox(p, V(x, (ya + yb) / 2, fz - .035), (.018, (yb - ya) / 2, .018), .012), CHROME, spec=1, rough=.1))
    elif P.handle == "bar_h":
        (xa, y), (xb, _) = F(.2, .86), F(.8, .86)
        parts.append(Part(lambda p: np.minimum(xcyl(p, (xa + xb) / 2, y, fz - .05, .018, (xb - xa) / 2, .01),
                                               np.minimum(S.capsule(p, (xa, y, fz - .05), (xa, y, fz), .014), S.capsule(p, (xb, y, fz - .05), (xb, y, fz), .014))),
                          CHROME, spec=1, rough=.1))
    elif P.handle == "top":   # carry handle arching over the top
        parts.append(Part(lambda p: np.maximum(ztorus(p, 0, y1 - .02, 0, bw * .3, .03), y1 - p[:, 1]), trim, spec=.5, rough=.35))
    elif P.handle == "wheel":   # safe: spoked wheel handle
        cx, cy = F(.68, .5)
        parts.append(Part(lambda p: np.minimum(np.maximum(np.minimum.reduce([S.capsule(p, (cx, cy, fz - .05), (cx + .14 * np.cos(a), cy + .14 * np.sin(a), fz - .05), .016) for a in (0, 2.09, 4.19)]), -1e9),
                                               zcyl(p, cx, cy, fz - .03, .035, .03, .01)), CHROME, spec=1, rough=.1))
    elif P.handle == "side":
        parts.append(Part(lambda p: np.maximum(ztorus(p, -bw / 2, (y0 + y1) / 2, 0, bh * .22, .035), p[:, 0] + bw / 2), trim, spec=.5, rough=.35))
    # ---- top features
    if P.slots:
        zs = np.linspace(-bd * .22, bd * .22, P.slots) if P.slots > 1 else [0]
        parts.append(Part(lambda p: np.minimum.reduce([S.rbox(p, V(0, y1 + .002, z), (bw * .32, .006, .03), .006) for z in zs]), (25, 25, 28)))
    if P.burners:
        pts = [(sx * bw * .24, sz * bd * .22) for sx in (-1, 1) for sz in (-1, 1)][:P.burners]
        parts.append(Part(lambda p: np.minimum.reduce([S.cylinder(p, V(x, y1 + .006, z), min(bw, bd) * .17, .008, .004) for x, z in pts]), (35, 35, 38), spec=.4, rough=.5))
        parts.append(Part(lambda p: np.minimum.reduce([S.torus(p, V(x, y1 + .016, z), min(bw, bd) * .12, .012) for x, z in pts]), (150, 40, 30), spec=.4, rough=.4, emit=.15))
    if P.cyls:   # engine: a row of finned cylinders on top of the block
        n = int(P.cyls)
        xs = np.linspace(-bw * .32, bw * .32, n)
        ch = P.top * .9 if P.top else .2
        parts.append(Part(lambda p: np.minimum.reduce([S.cylinder(p, V(x, y1 + ch / 2, 0), min(bw / (n * 2.4), bd * .3), ch / 2, .02) for x in xs]),
                          darker(body_c, .85), spec=.7, rough=.3, tex="speckle"))
        parts.append(Part(lambda p: np.minimum.reduce([S.cylinder(p, V(x, y1 + ch + .015, 0), min(bw / (n * 2.4), bd * .3) * .8, .02, .01) for x in xs]),
                          (60, 60, 66), spec=.6, rough=.3))
    if P.pipes:
        parts.append(Part(lambda p: np.minimum(S.capsule(p, (bw / 2 - .05, y0 + bh * .6, 0), (bw / 2 + .12, y0 + bh * .6, 0), .05),
                                               S.capsule(p, (bw / 2 + .12, y0 + bh * .6, 0), (bw / 2 + .12, .03, 0), .05)), (110, 115, 120), spec=.7, rough=.3))
    if P.antenna:
        tips = [(-bw * .15, 1.0 + .0), (bw * .25, 1.0)] if P.antenna == 2 else [(bw * .3, 1.0)]
        yb = y1
        parts.append(Part(lambda p: np.minimum.reduce([S.capsule(p, (0 if P.antenna == 2 else bw * .3, yb, 0), (x * 1.6, y + .2, 0), .012) for x, y in tips]),
                          CHROME, spec=1, rough=.1))
    if P.platter:   # turntable: a black record with a label on top, and a tone arm
        rr = min(bw, bd) * .42
        parts.append(Part(lambda p: S.cylinder(p, V(-bw * .1, y1 + .012, 0), rr, .012, .004), (25, 25, 28), spec=.8, rough=.15))
        parts.append(Part(lambda p: S.cylinder(p, V(-bw * .1, y1 + .026, 0), rr * .3, .004, .002), (200, 50, 40), spec=.4, rough=.4))
        parts.append(Part(lambda p: S.capsule(p, (bw * .38, y1 + .05, bd * .3), (-bw * .05, y1 + .04, -rr * .3), .015), CHROME, spec=1, rough=.12))
    if P.horn:   # gramophone horn: a flared cone rising up and forward from the back of the box
        ang = .75
        base = V(bw * .25, y1, bd * .1)
        prof = [(.04, 0), (.05, .3), (.1, .55), (.22, .75), (.34, .82), (.33, .84), (.0, .84)]

        def hornf(p):
            q = p - base
            c, s_ = np.cos(ang), np.sin(ang)
            x = c * q[:, 0] + s_ * q[:, 1]
            y = -s_ * q[:, 0] + c * q[:, 1]
            # rotate so the cone axis (local y) tilts toward -x... then open the bell (subtract an inner cone)
            qq = np.stack([x, y, q[:, 2]], -1)
            d = S.lathe(qq, prof)
            inner = S.lathe(qq, [(.0, .3), (.08, .55), (.2, .75), (.31, .85), (.0, .9)])
            return np.maximum(d, -inner) * .8
        parts.append(Part(hornf, P.panel or (210, 170, 70), spec=.9, rough=.15))
    if P.tray:   # printer paper: a sheet standing up from the back slot
        parts.append(Part(lambda p: S.rbox(p, V(0, y1 + .12, bd * .2), (bw * .3, .14, .006), .004), (250, 250, 248), spec=.1, rough=.8))
        parts.append(Part(lambda p: S.rbox(p, V(0, y0 + bh * .25, zf - .02), (bw * .32, .012, .06), .006), DARKG))
    # ---- base
    if P.feet:
        fx, fzz = bw / 2 - .07, bd / 2 - .07
        parts.append(Part(lambda p: np.minimum.reduce([S.cylinder(p, V(sx * fx, y0 / 2, sz * fzz), .04, y0 / 2, .01) for sx in (-1, 1) for sz in (-1, 1)]), DARKG))
    if P.legs:
        fx, fzz = bw / 2 - .06, bd / 2 - .06
        parts.append(Part(lambda p: np.minimum.reduce([S.capsule(p, (sx * fx, y0, sz * fzz), (sx * (fx + .04), 0, sz * (fzz + .04)), .025) for sx in (-1, 1) for sz in (-1, 1)]),
                          (110, 80, 50) if P.finish == "wood" else DARKG, spec=.4, rough=.4))
    if P.stand:   # monitor / TV: neck + foot
        parts.append(Part(lambda p: np.minimum(S.rbox(p, V(0, y0 / 2 + .01, .03), (bw * .05, y0 / 2, .03), .01),
                                               S.rbox(p, V(0, .015, .03), (bw * .25, .015, bd * 2 + .1), .01)), darker(body_c, .85), spec=.7, rough=.2))
    if P.wheels:
        r = .12
        parts.append(Part(lambda p: np.minimum.reduce([zcyl(p, sx * (bw / 2 - .12), r, sz * (bd / 2 + .02), r, .04, .02) for sx in (-1, 1) for sz in (-1, 1)]),
                          (30, 30, 32), spec=.2, rough=.7))
        parts.append(Part(lambda p: S.rbox(p, V(0, y0 - .02, 0), (bw / 2, .02, bd / 2 - .02), .01), DARKG, spec=.5, rough=.4))
    if P.kbd:
        parts.append(Part(lambda p: S.rbox(p, V(0, .02, -bd / 2 - .35), (bw * .42, .02, .13), .015), (220, 222, 226), spec=.4, rough=.4))
    return parts


def _laptop(P, col, fin):
    bw = P.bw
    tilt = .25
    hz = .36

    def lid_frame(p):
        q = p - V(0, .04, hz)
        c, s = np.cos(tilt), np.sin(tilt)
        out = q.copy()
        out[:, 1] = c * q[:, 1] - s * q[:, 2]
        out[:, 2] = s * q[:, 1] + c * q[:, 2]
        return out
    base = lambda p: S.rbox(p, V(0, .025, 0), (bw / 2, .025, hz), .02)
    keys = lambda p: S.rbox(p, V(0, .052, .08), (bw / 2 - .1, .006, hz * .5), .004)
    lid = lambda p: S.rbox(lid_frame(p), V(0, .45, 0), (bw / 2, .43, .02), .02)
    scr = lambda p: S.rbox(lid_frame(p), V(0, .47, -.022), (bw / 2 - .06, .37, .004), .01)
    return [Part(base, col, **fin), Part(keys, DARKG, rough=.6), Part(lid, col, **fin), Part(scr, P.screen_col, spec=1, rough=.04, emit=.5)]


# ================================================================ firearm
@family("firearm", aspect=lambda P: P.length if P.kind != "cannon" else 1.9, kind="gun", length=4.0, barrel=.45, bore=.045, stock="rifle", grip=1, mag="box", scope=0,
        bores=1, wood=(140, 85, 45), metal=(45, 46, 50), handguard=1, muzzle=0, bipod=0, drum_r=.2, base_col=None)
def f_firearm(P, col, inst=None):
    """Side view, muzzle at +x. Height 1 = from the bottom of the grip / magazine to the top of the sights."""
    col = col or P.base_col
    if P.kind == "cannon":
        return _cannon(P, col)
    L = float(P.length)
    # rule: a prompt colour paints the metal; wooden furniture stays wood ("a red rifle" = red metal, wood stock)
    metal = col or P.metal
    wood = P.wood or metal
    x0, x1 = -L / 2, L / 2
    yb = .68                                  # bore height
    rx1 = x1 - P.barrel * L                   # receiver front
    if P.stock == "rifle":
        rx0 = x0 + .26 * L
    elif P.stock == "skeleton":
        rx0 = x0 + .24 * L
    else:
        rx0 = x0 + .08 * L
    parts = []
    hz = .05

    def barrel(p):
        d = xcyl(p, (rx1 + x1) / 2, yb, 0, P.bore * (1.2 if P.muzzle else 1), (x1 - rx1) / 2 + .02, .01)
        if P.bores == 2:
            d = np.minimum(d, xcyl(p, (rx1 + x1) / 2, yb - P.bore * 2.1, 0, P.bore, (x1 - rx1) / 2, .01))
        d = np.minimum(d, S.rbox(p, V(x1 - .06, yb + P.bore + .03, 0), (.02, .04, .012), .008))   # front sight
        return d

    def receiver(p):
        if P.stock == "none":   # pistol slide: long and slim, with a rear sight notch
            return S.rbox(p, V((rx0 + x1) / 2 - .02, yb + .02, 0), ((x1 - rx0) / 2 - .02, .1, hz), .035)
        return S.rbox(p, V((rx0 + rx1) / 2, yb - .02, 0), ((rx1 - rx0) / 2, .13, hz), .04)
    parts += [Part(barrel, metal, spec=.9, rough=.2), Part(receiver, metal, spec=.8, rough=.25)]
    furniture = []
    if P.stock == "rifle":
        # rule: a rifle stock drops from the receiver to a tall butt plate
        furniture.append(lambda p: S.extrude2d(p, [(rx0 + .05, yb + .08), (rx0 + .05, yb - .14), (x0 + .04, .18), (x0, .2), (x0, yb - .02),
                                                   (x0 + .04, yb + .04)], hz * .85) - .02)
    elif P.stock == "skeleton":
        furniture.append(lambda p: np.minimum(S.capsule(p, (rx0, yb, 0), (x0 + .05, yb - .05, 0), .03), S.capsule(p, (rx0, yb - .14, 0), (x0 + .05, .25, 0), .03)))
        furniture.append(lambda p: S.rbox(p, V(x0 + .04, (yb + .2) / 2 - .02, 0), (.04, (yb - .2) / 2, hz * .8), .02))
    if P.handguard and P.barrel > .2:
        hx1 = rx1 + (x1 - rx1) * .6
        furniture.append(lambda p: S.rbox(p, V((rx1 + hx1) / 2, yb - .04, 0), ((hx1 - rx1) / 2, .07, hz * .9), .04))
    gx = rx0 + (.18 if P.stock != "none" else .1) * (rx1 - rx0) + .05
    if P.grip:
        if P.stock == "none":   # pistol: a big raked grip under the back of the slide
            furniture.append(lambda p: S.extrude2d(p, [(rx0 + .0, yb - .06), (rx0 + .26, yb - .06), (rx0 + .12, .03), (rx0 - .14, .06)], hz * .9) - .025)
            furniture.append(lambda p: S.rbox(p, V((rx0 + x1) / 2 + .05, yb - .12, 0), ((x1 - rx0) / 2 - .12, .05, hz * .85), .02))   # frame
        else:
            furniture.append(lambda p: S.extrude2d(p, [(gx - .02, yb - .12), (gx + .14, yb - .12), (gx + .06, yb - .48), (gx - .1, yb - .46)], hz * .8) - .02)
    if furniture:
        # rule: metal furniture (pistol grips, polymer stocks) is a darker tone than the slide, so the parts read apart
        parts.append(Part(lambda p: np.minimum.reduce([f(p) for f in furniture]), wood if P.wood else darker(metal, .55),
                          spec=.35 if P.wood else .5, rough=.45 if P.wood else .45,
                          tex="wood" if P.wood else None))
    # trigger + guard
    tx = (rx0 + .2) if P.stock == "none" else gx + .2
    parts.append(Part(lambda p: np.minimum(np.maximum(ztorus(p, tx, yb - .2, 0, .07, .014), p[:, 1] - (yb - .15)),
                                           S.capsule(p, (tx, yb - .15, 0), (tx - .015, yb - .22, 0), .012)), (30, 30, 32), spec=.7, rough=.3))
    if P.mag == "box":
        mx = tx + .2
        parts.append(Part(lambda p: S.extrude2d(p, [(mx, yb - .12), (mx + .13, yb - .12), (mx + .2, .12), (mx + .06, .1)], hz * .7) - .012, metal, spec=.7, rough=.3))
    elif P.mag == "drum" and P.stock == "none":   # revolver cylinder, in line with the barrel
        parts.append(Part(lambda p: xcyl(p, rx0 + .4, yb - .01, 0, P.drum_r, .13, .04), metal, spec=.8, rough=.25))
    elif P.mag == "drum":
        mx = tx + .3
        parts.append(Part(lambda p: zcyl(p, mx, yb - .12 - P.drum_r, 0, P.drum_r, hz, .02), metal, spec=.7, rough=.3))
    elif P.mag == "tube":
        parts.append(Part(lambda p: xcyl(p, (rx1 + x1) / 2 - .1, yb - P.bore * 2.2, 0, P.bore * .9, (x1 - rx1) / 2 - .15, .01), metal, spec=.9, rough=.2))
    if P.scope:
        parts.append(Part(lambda p: np.minimum(xcyl(p, (rx0 + rx1) / 2 + .05, yb + .27, 0, .06, (rx1 - rx0) / 2 * .8, .02),
                                               np.minimum(S.rbox(p, V((rx0 + rx1) / 2 - .1, yb + .17, 0), (.03, .06, .02), .01),
                                                          S.rbox(p, V((rx0 + rx1) / 2 + .2, yb + .17, 0), (.03, .06, .02), .01))), (25, 25, 28), spec=.9, rough=.15))
        parts.append(Part(lambda p: xcyl(p, (rx0 + rx1) / 2 + .05 + (rx1 - rx0) / 2 * .8, yb + .27, 0, .05, .01), (60, 120, 190), spec=1, rough=.05))
    if P.bipod:
        parts.append(Part(lambda p: np.minimum(S.capsule(p, (x1 - .5, yb - .05, 0), (x1 - .35, .02, -.08), .018),
                                               S.capsule(p, (x1 - .5, yb - .05, 0), (x1 - .35, .02, .08), .018)), metal, spec=.7, rough=.3))
    return parts


def _cannon(P, col):
    """a field cannon: a tapered barrel tilted up on a wooden carriage with two spoked wheels, trail on the ground"""
    metal = col or (50, 52, 56)
    wood = P.wood or (130, 80, 45)
    ang = .3
    piv = V(-.1, .55, 0)
    prof = [(.0, -.05), (.14, -.05), (.17, .0), (.15, .1), (.12, .95), (.15, 1.05), (.13, 1.12), (.08, 1.12), (.0, 1.0)]

    def barrel(p):
        q = p - piv
        c, s_ = np.cos(ang), np.sin(ang)
        x = c * q[:, 0] + s_ * q[:, 1]
        y = -s_ * q[:, 0] + c * q[:, 1]
        # lathe along the barrel axis (x after rotation); a round breech knob at the back
        d = S.lathe(np.stack([y, x + .35, q[:, 2]], -1), prof)
        d = np.minimum(d, S.sphere(np.stack([x, y, q[:, 2]], -1), V(-.42, 0, 0), .07))
        return d

    def bore(p):
        q = p - piv
        c, s_ = np.cos(ang), np.sin(ang)
        x = c * q[:, 0] + s_ * q[:, 1]
        y = -s_ * q[:, 0] + c * q[:, 1]
        return np.maximum(np.hypot(y, q[:, 2]) - .06, np.abs(x - .77) - .01)
    R = .42
    wheel = lambda p: np.minimum.reduce([ztorus(p, -.1, R, z, R - .03, .03) for z in (-.24, .24)])
    spk = lambda p: np.minimum.reduce([np.minimum(np.maximum(_spokes(p, -.1, R, R - .05, 10), np.abs(p[:, 2] - z) - .015),
                                                  zcyl(p, -.1, R, z, .07, .05, .02)) for z in (-.24, .24)])
    trail = lambda p: S.extrude2d(p, [(.1, .62), (.1, .45), (-.85, .02), (-.95, .02), (-.95, .1), (-.2, .62)], .1) - .02
    axle = lambda p: zcyl(p, -.1, R, 0, .035, .3, .01)
    return [Part(barrel, metal, spec=.8, rough=.25), Part(bore, (15, 15, 15)), Part(trail, wood, spec=.25, rough=.6, tex="wood"),
            Part(wheel, (70, 50, 35), spec=.3, rough=.6), Part(spk, wood, spec=.25, rough=.6, tex="wood"), Part(axle, (40, 40, 44), spec=.6, rough=.3)]


def _spokes(p, x, y, R, n):
    qx, qy = p[:, 0] - x, p[:, 1] - y
    a = np.arctan2(qy, qx)
    st = 2 * np.pi / n
    a = np.mod(a + st / 2, st) - st / 2
    rad = np.hypot(qx, qy)
    lx, ly = rad * np.cos(a), rad * np.sin(a)
    dx = np.maximum(lx - R, 0) + np.maximum(-lx, 0)
    return np.sqrt(dx * dx + ly * ly) - .018


# ================================================================ taxonomy
def taxon(*keys, _p=None, **kw):
    """taxon with an optional preset: _p's parameters first, then kw (so a call can override a preset's keys).
    The default colour is also passed as the base_col parameter: a hand-made concept that borrows this model has
    no colour of its own."""
    kw = {**(_p or {}), **kw}
    if kw.get("color") and not kw.get("base_col"):
        kw["base_col"] = kw["color"]
    _taxon(*keys, **kw)


def DB(**kw):
    d = dict(_F["device"][2])
    d.update(kw)
    d["family"] = "device"
    return d


def GB(**kw):
    d = dict(_F["firearm"][2])
    d.update(kw)
    d["family"] = "firearm"
    return d


GADGET = DB(bw=1.0, bd=.45, screen=(.1, .55, .58, .88), buttons=(3, 3), btn_box=(.1, .1, .58, .45), knobs=1, knob_x=(.8, .8), knob_y=.72,
            dial=0, led=(80, 230, 120), feet=1)
MACHINE = DB(bw=1.3, bd=.7, rad=.05, finish="metal", dial=.2, dial_xy=(.28, .62), knobs=3, knob_x=(.55, .9), knob_y=.75, vents=5,
             vent_box=(.08, .08, .92, .35), buttons=(2, 1), btn_box=(.55, .48, .9, .6), btn_col=(210, 50, 40), feet=1, led=(250, 80, 60))
APPLIANCE = DB(bw=.85, bd=.75, rad=.05, finish="glossy", door="full", knobs=2, knob_x=(.15, .35), knob_y=.92, handle="bar_h", feet=1)
ELECTRONIC = DB(bw=1.2, bd=.6, rad=.04, screen=(.06, .45, .6, .9), knobs=2, knob_x=(.72, .9), knob_y=.75, buttons=(4, 2),
                btn_box=(.06, .1, .6, .32), led=(80, 230, 120), feet=1, finish="plastic")
WASHER = DB(bw=.9, bd=.8, rad=.05, finish="glossy", door="round", knobs=1, knob_x=(.2, .2), knob_y=.9, screen=(.4, .86, .7, .94),
            screen_col=(90, 220, 150), buttons=(3, 1), btn_box=(.72, .86, .92, .94), feet=1)
OVEN = DB(bw=1.0, bd=.75, rad=.04, finish="glossy", door="glass", knobs=4, knob_x=(.12, .88), knob_y=.86, handle="bar_h", burners=4, feet=1)
MONITOR = DB(bw=1.55, bd=.07, rad=.03, stand=1, feet=0, screen=(.03, .05, .97, .95), finish="glossy")
TOWER = DB(bw=.5, bd=.9, rad=.03, finish="glossy", led=(80, 160, 250), vents=8, vent_box=(.15, .1, .85, .45), buttons=(1, 2), btn_box=(.4, .75, .6, .9))
ENGINE = DB(bw=1.3, bd=.6, rad=.06, finish="cast", top=.32, cyls=4, pipes=1, feet=0, lift=.08, vents=0, dial=0, knobs=0)
GAUGE = DB(bw=1.0, bd=.25, shape="cyl", rad=.04, dial=.4, dial_xy=(.5, .5), feet=0, finish="metal")
SAFE = DB(bw=.85, bd=.8, rad=.05, finish="metal", door="full", dial=.14, dial_xy=(.3, .55), handle="wheel", feet=1)
SLOT = DB(bw=.6, bd=.55, rad=.06, finish="glossy", reels=1, screen=(.12, .82, .88, .95), screen_col=(250, 200, 60), buttons=(3, 1),
          btn_box=(.15, .38, .85, .46), btn_col=(230, 50, 40), handle="side", vents=0)
PRINTER = DB(bw=1.4, bd=.9, rad=.06, top=.3, tray=1, screen=(.65, .55, .9, .8), screen_col=(120, 200, 240), buttons=(2, 1), btn_box=(.65, .2, .9, .4),
             feet=1, finish="plastic")
SPEAKERBOX = DB(bw=.6, bd=.5, rad=.04, grille=2, finish="matte", feet=1)
GENERATOR = DB(bw=1.4, bd=.8, rad=.08, wheels=1, finish="glossy", handle="top", vents=4, vent_box=(.05, .15, .5, .6), dial=.15, dial_xy=(.75, .6),
               knobs=2, knob_x=(.62, .88), knob_y=.25)
MOTOR = DB(shape="hcyl", bw=1.4, bd=.6, rad=.05, finish="metal", feet=1, vents=6, vent_box=(.2, .2, .8, .8), lift=.1)
PUMP = DB(shape="cyl", bw=.6, bd=.6, rad=.05, finish="glossy", pipes=1, dial=.25, dial_xy=(.5, .6), feet=0, lift=.12)

taxon("device.n.01", _p=GADGET, setting="table", height=.25, color=(160, 162, 170), animal=False, root=True)
taxon("equipment.n.01", "apparatus.n.01", _p=MACHINE, setting="room", height=1.2, color=(120, 140, 130))
taxon("equipment.n.01", root=True)
taxon("machine.n.01", "machinery.n.01", "mechanism.n.05", "mechanical_device.n.01", _p=MACHINE, setting="room", height=1.4, color=(110, 135, 125))
# rule: these are too broad to say what a hand-made concept below them looks like (anchor, hammer, key...)
taxon("machine.n.01", "mechanism.n.05", "mechanical_device.n.01", root=True)
taxon("electrical_device.n.01", "electronic_device.n.01", "electronic_equipment.n.01", _p=ELECTRONIC, setting="table", height=.3, color=(55, 58, 64))
taxon("appliance.n.01", "appliance.n.02", "home_appliance.n.01", "white_goods.n.01", "durables.n.01", _p=APPLIANCE, setting="room", height=.9,
      color=(240, 240, 242))
taxon("washer.n.03", "dryer.n.01", "clothes_dryer.n.01", "washer-dryer", _p=WASHER, color=(242, 242, 244), height=.9)
taxon("dishwasher.n.01", _p=dict(APPLIANCE, knobs=0, screen=(.1, .88, .4, .95), screen_col=(90, 220, 150), handle="bar_h"), color=(205, 208, 214))
taxon("refrigerator.n.01", "electric_refrigerator.n.01", "deep-freeze.n.01", "icebox.n.01", "fridge",
      _p=dict(APPLIANCE, bw=.55, bd=.55, door="split", knobs=0, handle="bar_v"), color=(235, 236, 238), height=1.8)
taxon("deep-freeze.n.01", _p=dict(APPLIANCE, bw=1.2, bd=.6, door=None, knobs=0, handle="bar_h", rad=.06), height=.9)
taxon("stove.n.01", "range.n.04", "kitchen_range", "cooker", "gas_range", "electric_range", _p=OVEN, color=(225, 226, 228), height=.9)
taxon("kitchen_appliance.n.01", _p=dict(APPLIANCE, bw=1.2, bd=.6, door="left", handle=None, knobs=2, knob_x=(.83, .83), knob_y=.6,
                                       buttons=(2, 2), btn_box=(.74, .15, .93, .4)), setting="table", height=.35, color=(230, 230, 232))
taxon("coffee_maker.n.01", "espresso_maker.n.01", "coffeepot.n.01",
      _p=DB(bw=.6, bd=.55, rad=.06, finish="glossy", door="glass", screen=(.2, .8, .8, .9), screen_col=(250, 160, 60), knobs=0, feet=1),
      color=(40, 40, 44), height=.35, setting="table")
taxon("toaster_oven.n.01", _p=dict(OVEN, bw=1.5, burners=0, knobs=3, knob_x=(.9, .9), door="left"), setting="table", height=.3)
taxon("food_processor.n.01", "mixer.n.04", "blender", _p=DB(shape="cyl", bw=.5, rad=.06, finish="glossy", knobs=1, knob_y=.3, knob_x=(.5, .5),
                                                         top=0.0, feet=0), setting="table", height=.4, color=(230, 230, 232))
taxon("vacuum.n.04", "vacuum_cleaner", _p=DB(shape="round", bw=1.2, bd=.8, lift=.12, wheels=1, handle="top", led=(80, 200, 250)),
      color=(200, 40, 50), height=.4, setting="room")
taxon("air_conditioner.n.01", "air_cooler", _p=dict(MACHINE, bw=1.6, bd=.45, dial=0, vents=7, vent_box=(.05, .1, .95, .5), knobs=0, buttons=None,
                                                 screen=(.7, .65, .92, .85), screen_col=(90, 220, 150)), color=(240, 240, 240), height=.6)
taxon("heater.n.01", "space_heater.n.01", "radiator.n.02", _p=dict(MACHINE, bw=1.2, bd=.35, vents=8, vent_box=(.08, .1, .92, .75), dial=0,
                                                                  knobs=2, knob_x=(.7, .9), knob_y=.88, buttons=None, led=(250, 90, 40)), color=(235, 235, 232), height=.6)
taxon("sewing_machine.n.01", _p=dict(MACHINE, bw=1.4, bd=.5, top=0.0, dial=0, vents=0, knobs=1, knob_x=(.85, .85), knob_y=.7, buttons=None),
      color=(235, 235, 230), height=.35, setting="table")
taxon("calculator.n.02", "adding_machine.n.01", _p=DB(bw=.65, bd=.15, rad=.05, screen=(.1, .76, .9, .92), screen_col=(170, 200, 150),
                                                     buttons=(4, 5), btn_box=(.08, .06, .92, .68), feet=0), color=(60, 62, 70), height=.15, setting="table")
taxon("cash_register.n.01", "till.n.01", _p=DB(bw=1.1, bd=.8, rad=.04, screen=(.55, .72, .92, .92), buttons=(4, 3), btn_box=(.08, .35, .5, .85),
                                             vents=1, vent_box=(.05, .05, .95, .25), feet=0), color=(70, 72, 80), height=.35, setting="table")
# electronics
taxon("television.n.01", "television.n.02", "television_receiver.n.01", "tv_set", "monitor.n.04", "computer_monitor", "display.n.06",
      "screen.n.03", _p=MONITOR, color=(42, 42, 48), height=.7, setting="room")
taxon("computer.n.01", "personal_computer.n.01", "desktop_computer.n.01", "workstation.n.01", _p=dict(MONITOR, bw=1.3, kbd=1),
      color=(220, 222, 226), height=.5, setting="table")
taxon("laptop.n.01", "notebook.n.02", "portable_computer.n.01", _p=DB(shape="laptop", bw=1.3, feet=0), color=(190, 193, 200), height=.25,
      setting="table")
taxon("server.n.03", "mainframe.n.01", "supercomputer.n.01", _p=TOWER, color=(30, 32, 36), height=1.8, setting="room")
taxon("tablet.n.04", "tablet_computer", "e-reader", _p=dict(MONITOR, bw=.75, stand=0, screen=(.06, .04, .94, .96)), color=(30, 30, 34),
      height=.25, setting="table")
taxon("printer.n.02", "printer.n.03", "photocopier.n.01", "copier", "fax.n.02", "scanner.n.02", _p=PRINTER, color=(225, 226, 230), height=.3,
      setting="table")
taxon("photocopier.n.01", "copier", _p=dict(PRINTER, bw=1.0, top=.15, feet=0, lift=0, wheels=1), height=1.2, setting="room")
taxon("amplifier.n.01", "loudspeaker.n.01", "subwoofer.n.01", "woofer.n.01", "speaker_system", _p=SPEAKERBOX, color=(30, 30, 34), height=.5)
taxon("amplifier.n.01", _p=dict(SPEAKERBOX, bw=1.1, grille=1, knobs=5, knob_x=(.1, .9), knob_y=.85), color=(35, 35, 38), height=.4)
taxon("receiver.n.01", "tuner.n.03", "set.n.13", "radio_receiver.n.01", "stereo.n.01", "hi-fi", "boom_box", "boombox",
      _p=dict(ELECTRONIC, bw=1.6, grille=2, screen=(.38, .55, .62, .8), knobs=2, knob_x=(.42, .58), knob_y=.3, buttons=None, handle="top",
              antenna=1), color=(40, 40, 46), height=.3)
taxon("oscilloscope.n.01", "spectrometer.n.01", "mass_spectrometer.n.01", "electrocardiograph.n.01", "seismograph.n.01",
      _p=dict(ELECTRONIC, screen=(.05, .3, .55, .92), screen_col=(70, 230, 120), knobs=6, knob_x=(.65, .92), knob_y=.7, buttons=(3, 2),
              btn_box=(.62, .1, .94, .45)), color=(200, 196, 180), height=.35)
taxon("video_game.n.01", "game_console", "games_console", "console.n.03", _p=dict(ELECTRONIC, bw=1.6, bd=1.0, screen=None, knobs=0, buttons=(2, 1),
                                                                                 btn_box=(.75, .3, .95, .7), top=.6, feet=1), color=(30, 30, 34), height=.12)
taxon("camcorder.n.01", "video_camera", "television_camera.n.01", "movie_camera", _p=dict(ELECTRONIC, bw=1.4, bd=.55, screen=None, knobs=0,
                                                                                      buttons=(2, 1), lens=.32, lens_xy=(.85, .55), handle="top", feet=0),
      color=(40, 40, 44), height=.3)
taxon("projector.n.01", "projector.n.02", "slide_projector.n.01", "movie_projector", _p=dict(ELECTRONIC, bw=1.3, bd=1.0, screen=None, knobs=0,
                                                                                         buttons=(3, 1), btn_box=(.1, .7, .45, .85), lens=.26,
                                                                                         lens_xy=(.72, .5), vents=3, vent_box=(.1, .15, .45, .5)),
      color=(225, 226, 230), height=.3)
taxon("jukebox.n.01", _p=dict(SLOT, bw=.8, reels=0, screen=(.15, .45, .85, .7), screen_col=(250, 180, 80), grille=1, rad=.2), color=(170, 40, 50),
      height=1.6, setting="room")
taxon("slot_machine.n.01", "one-armed_bandit", "fruit_machine", _p=SLOT, color=(200, 40, 45), height=1.6, setting="room")
taxon("pinball_machine.n.01", "arcade_game", "arcade_machine", _p=dict(SLOT, reels=0, screen=(.1, .55, .9, .92), screen_col=(80, 150, 250), handle=None),
      color=(40, 40, 120), height=1.8, setting="room")
taxon("vending_machine.n.01", "atm.n.02", "automatic_teller_machine", "cash_machine",
      _p=DB(bw=.75, bd=.65, screen=(.08, .3, .62, .92), screen_col=(200, 220, 240), buttons=(2, 4), btn_box=(.7, .45, .92, .85), feet=0),
      color=(200, 40, 40), height=1.8, setting="street")
taxon("battery.n.02", "voltaic_pile.n.01", "dry_cell", "cell.n.03", "storage_battery.n.01",
      family="lathe", profile=((.2, 0), (.2, .9), (.07, .9), (.07, 1.0)), color=(40, 40, 44), band=(230, 180, 40), band_y=.75, height=.06, setting="table")
taxon("storage_battery.n.01", "car_battery", _p=DB(bw=1.3, bd=.7, rad=.03, top=.08, cyls=2, finish="plastic", feet=0, stripe=(200, 40, 40)),
      color=(40, 40, 44), height=.2, setting="table")
taxon("transformer.n.01", "rectifier.n.01", "inverter.n.01", "converter.n.01", "power_supply", _p=dict(MACHINE, bw=1.0, dial=0, cyls=3, top=.25,
                                                                                                    knobs=0, buttons=None, vents=6),
      color=(130, 140, 135), height=1.2)
taxon("magnet.n.01", "electromagnet.n.01", "horseshoe_magnet", "bar_magnet", _p=DB(shape="horseshoe", bw=.9, feet=0), color=(210, 40, 40), height=.12,
      setting="table")
# machines
taxon("motor.n.01", "engine.n.01", "internal-combustion_engine.n.01", "gasoline_engine.n.01", "diesel.n.02", "car_engine", _p=ENGINE,
      color=(150, 155, 160), height=.7)
taxon("electric_motor.n.01", "dynamo.n.01", "generator.n.02", "alternator.n.01", "turbine.n.01", "jet_engine.n.01", _p=MOTOR, color=(60, 110, 160), height=.5)
taxon("generator.n.01", "electric_generator", "power_generator", _p=GENERATOR, color=(240, 180, 30), height=.7)
taxon("pump.n.01", "compressor.n.01", "air_pump.n.01", "water_pump", "fuel_pump", _p=PUMP, color=(40, 110, 190), height=.9)
taxon("compressor.n.01", "air_compressor.n.01", _p=dict(MOTOR, wheels=1, handle="top", dial=.2, dial_xy=(.15, .6)), color=(210, 40, 40))
taxon("aerator.n.01", "centrifuge.n.01", "ultracentrifuge.n.01", "mixer.n.02", "boiler.n.01", "still.n.03", "distillery_still",
      _p=dict(PUMP, bw=.8, dial=.2, pipes=1, knobs=2, knob_x=(.3, .7), knob_y=.25), color=(190, 195, 200), height=1.0)
taxon("gauge.n.01", "meter.n.02", "pressure_gauge.n.01", "manometer.n.01", "barometer.n.01", "speedometer.n.01", "thermostat.n.01",
      "regulator.n.01", "dial.n.02", "voltmeter.n.01", "ammeter.n.01", "tachometer.n.01", "odometer.n.01", "galvanometer.n.01",
      _p=GAUGE, color=(190, 160, 80), height=.15, setting="table")
taxon("thermostat.n.01", _p=dict(GAUGE, shape="box", bw=.8, bd=.15, rad=.15), color=(240, 240, 240))
taxon("detector.n.01", "sensor", "smoke_detector", "metal_detector.n.01", _p=dict(GADGET, bw=.7, screen=None, buttons=(1, 2), led=(250, 60, 60),
                                                                           dial=.22, dial_xy=(.5, .62), btn_box=(.3, .1, .7, .35), rad=.15),
      color=(240, 240, 242), height=.12)
taxon("trap.n.01", "mousetrap.n.01", _p=dict(GADGET, bw=1.6, bd=.8, top=.75, screen=None, buttons=None, knobs=0, dial=0, led=None, finish="wood",
                                            feet=0), color=(200, 160, 110), height=.05)
taxon("safe.n.01", "strongbox.n.01", "safe-deposit.n.01", "vault.n.03", "safe", _p=SAFE, color=(70, 75, 82), height=1.0, setting="room")
taxon("cashbox.n.01", _p=dict(SAFE, handle="top", bw=1.2, bd=.8, dial=0, door=None), height=.15, setting="table")
taxon("clock.n.01", "timer.n.01", "alarm_clock.n.01", "timepiece.n.01", _p=dict(GAUGE, shape="round", bw=1.0, bd=.5, dial=.38, dial_xy=(.5, .5),
                                                                                  feet=1, antenna=0), color=(200, 50, 45), height=.2, setting="table")
taxon("telegraph.n.01", "telegraph_key.n.01", "teleprinter.n.01", "ticker", _p=dict(MACHINE, bw=1.4, bd=.8, top=.5, finish="wood", dial=0, vents=0,
                                                                                      knobs=2, buttons=None, knob_y=.6, knob_x=(.2, .8)),
      color=(140, 95, 55), height=.15, setting="table")
taxon("robot.n.01", "automaton.n.02", "android.n.01", _p=dict(GADGET, bw=.7, bd=.6, screen=(.15, .55, .85, .85), screen_col=(90, 230, 250), antenna=2,
                                                              buttons=(3, 1), btn_box=(.2, .15, .8, .3), legs=1, rad=.12, knobs=0), color=(190, 195, 205), height=1.2)
taxon("music_box.n.01", "metronome.n.01", _p=dict(SAFE, finish="wood", dial=0, handle="side", door=None, bw=1.1), color=(150, 95, 55), height=.15, setting="table")
taxon("wheel.n.01", "brake.n.01", "brake_system.n.01", "disk_brake.n.01", "tire.n.01", "tyre", "car_wheel.n.01", "pulley.n.01",
      _p=DB(shape="wheel", bd=.35, feet=0), color=(28, 28, 30), height=.7, setting="street")
taxon("gear.n.01", "cogwheel.n.01", "gear", "cog", "sprocket.n.02", _p=DB(shape="gear", bd=.15, feet=0), color=(170, 172, 178), height=.2,
      setting="table")
taxon("cardiograph.n.01", "electroencephalograph.n.01", _p=dict(ELECTRONIC, screen=(.05, .3, .55, .92), screen_col=(70, 230, 120), knobs=6,
                                                                knob_x=(.65, .92), knob_y=.7, buttons=(3, 2), btn_box=(.62, .1, .94, .45)),
      color=(220, 222, 226), height=.35)
# phones / handhelds
taxon("telephone.n.01", "phone", "smartphone", "cellular_telephone.n.01", "mobile_phone", _p=dict(MONITOR, bw=.5, stand=0, bd=.06,
                                                                                                  screen=(.06, .05, .94, .95), rad=.06),
      color=(30, 30, 34), height=.15, setting="table")
taxon("remote_control.n.01", "remote", _p=DB(bw=.35, bd=.12, rad=.08, buttons=(2, 5), btn_box=(.15, .1, .85, .78), led=(250, 60, 60), feet=0),
      color=(35, 35, 38), height=.18, setting="table")
taxon("walkie-talkie.n.01", "two-way_radio", _p=DB(bw=.45, bd=.25, rad=.06, grille=1, antenna=1, buttons=(2, 1), btn_box=(.2, .78, .8, .9), feet=0,
                                                    knobs=0), color=(40, 42, 46), height=.25, setting="table")

# ---- weapons (toy style). Swords / shields / bows belong to the tools family module.
RIFLE = GB()
PISTOL = GB(length=1.45, barrel=.1, stock="none", mag=None, handguard=0, bore=.05, wood=None)
SHOTGUN = GB(length=4.4, barrel=.55, mag="tube", bores=1, handguard=1)
MUSKET = GB(length=5.0, barrel=.55, mag=None, handguard=1, wood=(130, 80, 40), bore=.04)
MG = GB(length=4.2, barrel=.42, stock="rifle", mag="box", wood=None, metal=(50, 52, 50), handguard=1, bipod=1, muzzle=1)
SMG = GB(length=2.8, barrel=.28, stock="skeleton", mag="box", wood=None, handguard=0)
taxon("weapon.n.01", "weaponry.n.01", "arms", "firearm.n.01", "gun.n.01", "small_arm.n.01", _p=RIFLE, height=.3, setting="table",
      color=(45, 46, 50), animal=False)
taxon("rifle.n.01", "carbine.n.01", "musket.n.01", "sniper_rifle.n.01", "assault_rifle.n.01", "repeating_firearm.n.01", "autoloader.n.01",
      "automatic_firearm.n.01", _p=RIFLE)
taxon("assault_rifle.n.01", "automatic_rifle.n.01", "autoloader.n.01", "automatic_firearm.n.01", _p=dict(RIFLE, wood=None, metal=(40, 42, 44), muzzle=1))
taxon("sniper_rifle.n.01", "rifle.n.01", scope=1)
taxon("carbine.n.01", _p=dict(RIFLE, length=3.4, scope=0))
taxon("musket.n.01", "flintlock.n.01", "muzzle_loader.n.01", "matchlock.n.01", "arquebus.n.01", "blunderbuss.n.01", _p=MUSKET)
taxon("shotgun.n.01", "scattergun", "double-barrelled_shotgun", _p=SHOTGUN)
taxon("pistol.n.01", "handgun", "revolver.n.01", "derringer.n.01", "automatic_pistol.n.01", "colt.n.03", _p=PISTOL,
      height=.15)
taxon("revolver.n.01", "six-shooter.n.01", mag="drum", drum_r=.13, barrel=.2, metal=(120, 122, 128))
taxon("machine_gun.n.01", "gatling_gun.n.01", "light_machine_gun", _p=MG, height=.35)
taxon("submachine_gun.n.01", "machine_pistol.n.01", "tommy_gun.n.01", "uzi.n.01", _p=SMG, height=.3)
taxon("tommy_gun.n.01", _p=dict(SMG, stock="rifle", wood=(140, 85, 45), mag="drum", length=3.2))
taxon("air_gun.n.01", "airgun", "bb_gun.n.01", "pellet_gun", _p=dict(RIFLE, length=3.6, mag=None))
taxon("water_gun", "water_pistol.n.01", "squirt_gun", "ray_gun", "toy_gun", _p=dict(PISTOL, wood=None, bore=.07), color=(40, 160, 230))
taxon("flare_gun", "flare_pistol", "starting_gun", _p=dict(PISTOL, wood=None, bore=.09, metal=(230, 110, 30)))
# cannons and artillery: the 2D side routes to the hand-made "cannon" concept; the 3D side (and words with no
# concept) use the firearm family's cannon
taxon("artillery.n.01", "cannon.n.01", "cannon.n.02", "howitzer.n.01", "mortar.n.01", "field_gun", "armament.n.01",
      "high-angle_gun.n.01", "carronade.n.01", "culverin.n.01", "bombard.n.01", _p=GB(kind="cannon"), alias="cannon", height=1.4, setting="field")
taxon("cannon", _p=GB(kind="cannon"), height=1.4, setting="field")

# ---- hand-made concepts with pixel art but no 3D model borrow these (word-level taxa are used ALONE there, so each
# one carries a full preset)
taxon("robot", "robot.n.01", "automaton.n.02", "android.n.01", _p=DB(shape="robot", finish="metal", screen_col=(90, 230, 250)), color=(190, 195, 205),
      height=1.3, setting="street")
taxon("fan", "electric_fan.n.01", "fan.n.01", _p=DB(shape="fan", finish="glossy"), color=(235, 235, 238), height=.6, setting="room")
taxon("headphones", "headphone.n.01", "earphone.n.01", "headset.n.01", _p=DB(shape="headphones", finish="glossy"), color=(40, 40, 46), height=.2,
      setting="table")
taxon("wind turbine", "wind_turbine.n.01", _p=DB(shape="turbine"), color=(245, 245, 245), height=30.0, setting="field")
taxon("phonograph", "record_player.n.01", "gramophone", "turntable.n.01", _p=DB(bw=.85, bd=.8, top=.45, finish="wood", platter=1, horn=1, feet=1),
      color=(140, 90, 50), height=.75, setting="room")
taxon("turntable.n.01", horn=0, top=.75, bw=1.4)
taxon("typewriter", "typewriter.n.01", _p=DB(bw=1.4, bd=.9, top=.35, tray=1, buttons=(6, 3), btn_box=(.1, .1, .9, .6), btn_col=(235, 232, 220),
                                             rad=.08, feet=1, finish="glossy"), color=(50, 55, 60), height=.16, setting="table")
taxon("camera", "camera.n.01", "photographic_camera", "digital_camera.n.01", _p=DB(bw=1.45, bd=.5, rad=.1, top=.15, lens=.34, lens_xy=(.5, .45),
                                                                               buttons=(1, 1), btn_box=(.8, .98, .92, 1.08), feet=0, led=None,
                                                                               finish="plastic", stripe=(60, 60, 64)), color=(40, 40, 44),
      height=.1, setting="table")
taxon("radio", "radio.n.01", "radio_receiver.n.01", "transistor_radio", "radio_set",
      _p=dict(ELECTRONIC, bw=1.5, bd=.5, grille=1, screen=(.08, .55, .45, .85), screen_col=(250, 200, 110), knobs=2, knob_x=(.12, .4), knob_y=.3,
              buttons=None, handle="top", antenna=1, led=None), color=(160, 40, 40), height=.22, setting="table")
taxon("speaker", "loudspeaker.n.01", _p=dict(SPEAKERBOX, bw=.62, bd=.5), color=(30, 30, 34), height=.45, setting="room")
taxon("vending machine", "vending_machine.n.01", _p=DB(bw=.6, bd=.55, screen=(.08, .3, .62, .92), screen_col=(200, 220, 240), buttons=(2, 4),
                                                       btn_box=(.7, .45, .92, .85), feet=0), color=(200, 40, 40), height=1.85, setting="street")
taxon("calculator", "calculator.n.02", _p=DB(bw=.68, bd=.15, rad=.05, screen=(.1, .76, .9, .92), screen_col=(170, 200, 150), buttons=(4, 5),
                                             btn_box=(.08, .06, .92, .68), feet=0), color=(60, 62, 70), height=.16, setting="table")
taxon("watch", "watch.n.01", "wristwatch.n.01", _p=DB(shape="watch", finish="metal"), color=(205, 208, 214), height=.1, setting="table")
taxon("clock", "alarm clock", "alarm_clock.n.01", _p=dict(GAUGE, shape="round", bw=1.0, bd=.5, dial=.38, dial_xy=(.5, .5), feet=1),
      color=(200, 50, 45), height=.2, setting="table")
# round / tube-shaped gadgets reuse the lathe (generic) and rocket families
taxon("fire extinguisher", "fire_extinguisher.n.01", family="lathe", profile=((.0, 0), (.2, 0), (.22, .05), (.22, .72), (.17, .8), (.06, .84),
                                                                            (.05, .95), (.08, .97), (.0, .98)),
      handle=0, spout=1, hollow=0.0, knob=0, spec=.9, rough=.12, tex=None, band=(30, 30, 32), band_y=.5, emit=0.0, color=(210, 30, 30),
      height=.6, setting="room")
taxon("microphone", "microphone.n.01", "mike", family="lathe", profile=((.0, 0), (.3, 0), (.3, .03), (.04, .05), (.035, .7), (.05, .72), (.06, .82),
                                                                       (.09, .85), (.1, .9), (.09, .97), (.05, 1.0), (.0, 1.0)),
      handle=0, spout=0, hollow=0.0, knob=0, spec=.8, rough=.2, tex=None, band=(160, 162, 168), band_y=.92, emit=0.0, color=(40, 40, 44),
      height=1.5, setting="room")
taxon("megaphone", "megaphone.n.01", "bullhorn.n.01", family="rocket", kind="rocket", orient="side", length=1.4, fins=0, flame=0, window=0,
      profile=((.0, 0), (.12, 0), (.14, .1), (.2, .3), (.45, .95), (.47, 1.0), (.0, 1.0)), profile_w=.9, fin_w=.0, fin_h=.0, fin_col=None,
      nose_col=(245, 245, 245), nose_from=.92, band=None, fuse=0, mat="paint", body2=None, scale=None, color=(230, 60, 40), height=.3, setting="table")
taxon("blender", "blender.n.01", "liquidizer", family="lathe", profile=((.3, 0), (.32, .05), (.3, .3), (.22, .32), (.24, .9), (.25, .95), (.0, .97)),
      handle=1, spout=0, hollow=0.0, knob=1, spec=.95, rough=.06, tex=None, band=(40, 40, 44), band_y=.15, emit=0.0, color=(200, 225, 235),
      height=.4, setting="table")
taxon("game controller", "game_controller", "gamepad", "joystick.n.01", _p=DB(shape="pad", finish="plastic"),
      color=(40, 40, 46), height=.1, setting="table")
taxon("electrode.n.01", "cathode.n.01", "anode.n.01", "conductor.n.04", family="lathe",
      profile=((.0, 0), (.09, 0), (.09, .9), (.05, .97), (.0, 1.0)), handle=0, spout=0, hollow=0.0, knob=0, spec=.9, rough=.2, tex=None,
      band=(200, 60, 40), band_y=.15, emit=0.0, color=(120, 122, 128), height=.15, setting="table")
taxon("shock_absorber.n.01", "damper.n.02", family="lathe", profile=((.0, 0), (.14, 0), (.14, .45), (.08, .48), (.06, .92), (.12, .95), (.12, 1.0), (.0, 1.0)),
      handle=0, spout=0, hollow=0.0, knob=0, spec=.9, rough=.15, tex=None, band=(220, 60, 40), band_y=.25, emit=0.0, color=(70, 72, 78), height=.4,
      setting="table")
taxon("reflector.n.01", "satellite_dish", "dish.n.05", "radio_telescope.n.01", "parabolic_reflector.n.01", family="lathe",
      profile=((.06, 0), (.2, 0), (.2, .04), (.05, .06), (.05, .4), (.1, .42), (.48, .62), (.5, .66), (.12, .5), (.0, .5)), handle=0, spout=0,
      hollow=0.0, knob=0, spec=.7, rough=.25, tex=None, band=None, band_y=.5, emit=0.0, color=(225, 226, 230), height=.5, setting="field")

# ---- pinned senses: WordNet's most frequent sense of these words is a person / organ / adjective / other thing
for _w, _s in (("monitor", "monitor.n.04"), ("pump", "pump.n.01"), ("safe", "safe.n.01"), ("still", "still.n.03"),
               ("centrifuge", "centrifuge.n.01"), ("server", "server.n.03"), ("battery", "battery.n.02"), ("meter", "meter.n.02"),
               ("mixer", "mixer.n.04"), ("printer", "printer.n.02"), ("computer", "computer.n.01"), ("generator", "generator.n.02"),
               ("engine", "engine.n.01")):
    _taxon(_w, synset=_s)
