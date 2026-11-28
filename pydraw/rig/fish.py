"""Fish on the creature rig (wave 15, animals lane): a fish is a laterally flattened spindle (deepest a third back
from the snout) narrowing to the caudal peduncle, with fins as thin cards: the forked / fan tail, the dorsal fin on
the back, the anal fin under the tail stock, pectoral fins behind the gill cover. The spine bends in an S (a fish
swims by a travelling wave down its body) and arches when it leaps. Coat: dark back, pale / silver belly
(countershading), a lateral line, species marks (trout spots, koi patches, clownfish bands). Units: length = 1."""
import math
import numpy as np
from .core import V, unit, ell, tube
from .creature import rot_pitch, rot_yaw, _look, _sm, _cam, _bbox2, _lum, _mixc, _noise, composite, on
from .sdfraster import raster_sdf

F0 = dict(depth=.32, width=.15, tail="fork", tail_len=.26, dorsal=.18, col=dict(base=(120, 130, 120),
          belly=(226, 228, 220), fin=(150, 150, 130)))
FISH = {
    "fish": dict(),
    "goldfish": dict(depth=.36, tail="fan", tail_len=.34, col=dict(base=(240, 120, 30), belly=(250, 190, 90),
                                                                    fin=(250, 150, 60))),
    "koi": dict(depth=.28, col=dict(base=(246, 242, 232), belly=(250, 248, 240), patches=(226, 80, 30), fin=(240, 236, 226))),
    "trout": dict(depth=.26, width=.13, col=dict(base=(110, 120, 90), belly=(236, 226, 210), stripe=(220, 120, 120),
                                                  spots=(50, 46, 40), fin=(140, 140, 110))),
    "salmon": dict(depth=.27, width=.13, col=dict(base=(90, 110, 130), belly=(236, 236, 230), spots=(40, 44, 50),
                                                   fin=(110, 120, 130))),
    "clownfish": dict(depth=.38, tail="fan", col=dict(base=(246, 120, 30), belly=(250, 140, 50), bands=(246, 246, 240),
                                                      fin=(246, 120, 30))),
}
SYN = {"goldfish": "goldfish", "koi": "koi", "trout": "trout", "salmon": "salmon", "clownfish": "clownfish",
       "clown fish": "clownfish", "fish": "fish", "carp": "koi", "bass": "trout", "perch": "trout"}


def get(name):
    out = dict(F0)
    kw = dict(FISH.get(name, {}))
    col = dict(out["col"])
    col.update(kw.pop("col", {}))
    out.update(kw)
    out["col"] = col
    out["name"] = name
    return out


def build(Fd, bend=12, arch=0):
    col = Fd["col"]
    base, fin = col["base"], col["fin"]
    D, Wd = Fd["depth"], Fd["width"]
    prims = []
    # the spine: 6 points snout -> tail, an S-wave sideways + an arch (leap)
    n = 6
    pts, frames = [], []
    R = np.eye(3)
    p = V(0, 0, .5)
    for i in range(n):
        t = i / (n - 1)
        R2 = R @ rot_yaw(180) if i == 0 else R
        pts.append(p.copy())
        a = bend * math.sin(math.pi * 2 * t) / n
        R = R @ rot_yaw(a) @ rot_pitch(arch / n)
        frames.append(R.copy())
        p = p - R[:, 2] * (1.0 / (n - 1))
    # body sections: deepest a third back
    prof = [.45, .92, 1.0, .8, .5, .26]
    for i in range(n - 1):
        a, b = pts[i], pts[i + 1]
        r0, r1 = D * .5 * prof[i], D * .5 * prof[i + 1]
        Rs = _look(a - b, frames[i][:, 0])
        prims.append(ell("body", base, (a + b) * .5, (Wd * .5 * (r0 + r1) / D, (r0 + r1) * .5, .62 / (n - 1) + (r0 + r1) * .2),
                         R=Rs, tag="body", mark=("body",)))
    # head: a rounded snout
    Rh = _look(pts[0] - pts[1], frames[0][:, 0])
    prims.append(ell("body", base, pts[0] - Rh[:, 2] * .03, (Wd * .4, D * .26, .12), R=Rh, tag="body", mark=("head",)))
    # tail fin: two lobes (fork) or a fan
    tb = pts[-1]
    Rt = _look(pts[-1] - pts[-2], frames[-1][:, 0])
    L = Fd["tail_len"]
    for sgn in (-1, 1):
        ang = 32 * sgn
        Rl = Rt @ rot_pitch(ang)
        Rc = np.stack([Rl[:, 0], Rl[:, 1], Rl[:, 2]], 1)
        prims.append(ell("feather", fin, tb + Rc[:, 2] * L * .45, (.008, D * (.14 if Fd["tail"] == "fork" else .22), L * .5),
                         R=Rc, tag="tailfin", mark=("fin",)))
    # dorsal + anal + pectoral fins
    m = pts[2]
    Rm = _look(pts[1] - pts[3], frames[2][:, 0])
    prims.append(ell("feather", fin, m + Rm[:, 1] * D * .5 + Rm[:, 2] * -.04, (.006, Fd["dorsal"] * .55, .16),
                     R=Rm @ rot_pitch(-18), tag="dorsal", mark=("fin",)))
    m2 = pts[3]
    prims.append(ell("feather", fin, m2 - Rm[:, 1] * D * .32, (.006, .07, .08), R=Rm @ rot_pitch(20), tag="anal", mark=("fin",)))
    pc = pts[1] - Rh[:, 1] * D * .12 + Rh[:, 0] * -Wd * .5
    prims.append(ell("feather", fin, pc - Rh[:, 2] * .06, (.005, .04, .08), R=Rh @ rot_pitch(25) @ rot_yaw(-25),
                     tag="pect", mark=("fin",)))
    eyes = []
    for sd in (-1, 1):
        nrm = unit(Rh @ V(sd, .25, .25))
        eyes.append((pts[0] + Rh @ V(sd * Wd * .36, D * .06, -.05), nrm, D * .09, sd))
    return prims, eyes, Rh, pts


def paint(Fd, prims, Pm, idx, Nm, pts):
    col = Fd["col"]
    cols = np.array([p.col for p in prims], float)[idx]
    kind = np.array([(p.mark or ("",))[0] for p in prims])[idx]
    body = (kind == "body") | (kind == "head")
    nup = Nm[:, 1]
    wgt = body * _sm(.15, -.35, nup)
    cols = cols * (1 - wgt[:, None]) + np.array(col["belly"], float) * wgt[:, None]
    # lateral line / stripe
    if col.get("stripe") is not None:
        wgt = body * _sm(.18, .02, np.abs(nup - .05)) * .7
        cols = cols * (1 - wgt[:, None]) + np.array(col["stripe"], float) * wgt[:, None]
    if col.get("spots") is not None:
        nz = _noise(Pm, 40, 9)
        wgt = body * _sm(.68, .72, nz) * _sm(-.2, .2, nup)
        cols = cols * (1 - wgt[:, None]) + np.array(col["spots"], float) * wgt[:, None]
    if col.get("patches") is not None:
        nz = _noise(Pm, 7, 4)
        wgt = body * _sm(.5, .55, nz)
        cols = cols * (1 - wgt[:, None]) + np.array(col["patches"], float) * wgt[:, None]
    if col.get("bands") is not None:
        z = Pm[:, 2]
        wgt = body * (_sm(.04, .02, np.abs(z - .3)) + _sm(.04, .02, np.abs(z + .02)) + _sm(.03, .015, np.abs(z + .3)))
        cols = cols * (1 - np.clip(wgt, 0, 1)[:, None]) + np.array(col["bands"], float) * np.clip(wgt, 0, 1)[:, None]
    # scales: a faint diamond lattice of lighter rims on the flank
    s = np.sin(Pm[:, 2] * 70 + Pm[:, 1] * 70) * np.sin(Pm[:, 2] * 70 - Pm[:, 1] * 70)
    cols = cols * (1 + body[:, None] * .06 * _sm(.6, .9, s)[:, None])
    fins = kind == "fin"
    cols = cols * (1 - fins[:, None] * .1 * np.abs(np.sin(Pm[:, 2] * 120))[:, None])
    return np.clip(cols, 0, 255)


def draw(cv, ctx, inst, leap=None):
    if leap is None:
        from ..concepts.animals2 import on_water, ripple, splash
        leap = bool(on_water(ctx, inst))
        if leap:
            # rule (kept from the old drawer): a fish in water is shown LEAPING out of it over a ripple and a splash
            f_ = -1 if getattr(inst, "facing", "right") == "left" else 1
            X0 = inst.x - f_ * inst.w * .3
            ripple(cv, ctx, inst, X0, inst.y, inst.w * .2)
            splash(cv, inst, X0, inst.y, inst.w * .16, inst.rng)
    w = (getattr(inst, "word", "") or "").lower()
    name = next((SYN[k] for k in sorted(SYN, key=len, reverse=True) if k in w), "fish")
    Fd = get(name)
    if name == "fish" and not getattr(inst, "color", None):
        # a plain "fish" keeps the concept's own colour (the old goldfish orange), with a pale belly
        from ..kit import color_of
        c = tuple(float(v) for v in color_of(inst))
        Fd["col"] = dict(Fd["col"], base=c, belly=_mixc(c, (250, 246, 236), .5), fin=_mixc(c, (255, 230, 200), .25))
    if getattr(inst, "color", None):
        from ..kit import color_of
        c = tuple(float(v) for v in color_of(inst))
        Fd["col"] = dict(Fd["col"], base=c, belly=_mixc(c, (250, 246, 236), .5), fin=_mixc(c, (255, 230, 200), .25))
        for k in ("patches", "spots", "stripe", "bands"):
            Fd["col"].pop(k, None)
    k = getattr(inst, "k", 0) or 0
    prims, eyes, Rh, pts = build(Fd, bend=[14, -10, 18][k % 3], arch=40 if leap else 0)
    f = -1 if getattr(inst, "facing", "right") == "left" else 1
    yaw, pitch = 84, 10

    class _B:
        pass
    Bx = _B()
    Bx.prims = prims
    cam = _cam(yaw, f, pitch, 1.0, (0, 0))
    x0, y0, x1, y1 = _bbox2(Bx, cam)
    bw = getattr(inst, "w", None) or inst.h * 1.5
    s = min(bw * .95 / max(x1 - x0, 1e-3), inst.h * 1.3 / max(y1 - y0, 1e-3))
    if leap:
        s *= .75
    cy = inst.y - inst.h * (.5 if not leap else .62)
    cam = _cam(yaw, f, pitch, s, (inst.x - (x0 + x1) * .5 * s, cy + (y0 + y1) * .5 * s))
    old = cv.clip_y
    cv.clip_y = None
    try:
        R = raster_sdf(prims, cam, SS=2, blend={"body": .04}, attach={"tailfin": (.01, "body"), "dorsal": (.008, "body")},
                       rect=(0, 0, cv.w, cv.h))
        if R is None:
            return False

        class BB:
            pass
        Bd = BB()
        Bd.prims, Bd.eyes, Bd.closed, Bd.Rb, Bd.Rh = prims, eyes, False, np.eye(3), Rh
        Bd.paintfn = lambda Pm, idx, Nm: paint(Fd, prims, Pm, idx, Nm, pts)
        composite(cv, ctx, inst, R, Bd, dict(eye_col=(230, 220, 160), name=name, legs="fish", coat=Fd["col"]), cam, "swim")
    finally:
        cv.clip_y = old
    return True
