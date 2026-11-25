"""Imagination kit (3D): morphs, creature parts (wings, horns, legs, tails), grafts, head swaps, things grown on top,
floating islands, upside-down / melting transforms. Works on any model's SDF parts; see pydraw3d/imagine.py."""
import math
import numpy as np

from . import sdf as S
from .models import Part, MODELS
from .imagine import (clone, union, moved, clipped, lum, analyze, probe, top_at, model_of, _lin, _thin_glow, thin_glow_tex,
                      geo_melt, apply_skin)
from .models_animals import chain, rcone


# ------------------------------------------------------------------ normalisation
def bbox(parts, R=2.2, n=60):
    st = analyze(parts, 1.0, n=n, bounds=((-R, R), (-1.2, 2.6), (-R, R)))
    return st["lo"], st["hi"]


def normalize(parts):
    """Transform (for moved()) that puts the composite's base on y=0, height 1, centred on x=z=0; and its aspect."""
    lo, hi = bbox(parts)
    h = max(float(hi[1] - lo[1]), 1e-3)
    k = 1.0 / h
    off = -np.array([(lo[0] + hi[0]) / 2, lo[1], (lo[2] + hi[2]) / 2]) * k
    xf = dict(offset=tuple(float(v) for v in off), scale=k)
    return moved(parts, **xf), float((hi[0] - lo[0]) * k), xf


def facing(st):
    """+1 / -1: a side-view model looks along +x / -x; 0: it faces the camera (-z)."""
    e = st["eyes"]
    if e is None:
        return 1
    dx = float(e[:, 0].mean() - st["c"][0])
    return 0 if abs(dx) < .12 else (1 if dx > 0 else -1)


def head_of(st):
    """(centre, radius) of the head, from the eyes; None when the model has no eyes."""
    e = st["eyes"]
    if e is None:
        return None
    f = facing(st)
    c = e.mean(0).copy()
    h = float(st["hi"][1] - st["lo"][1])
    c[2] = 0.0
    if f == 0:
        r = .11 * h
        c[1] -= .01 * h
    else:
        r = .15 * h
        c[0] -= f * .07 * h
        c[1] -= .02 * h
    return c, r


def surface_toward(fn, center, target, R=3.0):
    d = np.asarray(target, float) - np.asarray(center, float)
    nd = np.linalg.norm(d)
    if nd < 1e-6:
        d, nd = np.array([0, 1.0, 0]), 1.0
    d = d / nd
    return probe(fn, np.asarray(center) + d * R, -d, 2 * R)


def _mirror_z(p):
    q = p.copy()
    q[:, 2] = np.abs(q[:, 2])
    return q


def place_piece(parts, src_c, dst_c, scale=1.0, yaw=0.0):
    """Move parts so that src_c lands on dst_c, scaled about src_c and turned about the vertical through it."""
    src_c = np.asarray(src_c, float)
    p0 = moved(parts, offset=tuple(-src_c), scale=1.0)
    p1 = moved(p0, scale=scale, yaw=yaw)
    return moved(p1, offset=tuple(np.asarray(dst_c, float)))


def sphere_region(c, r):
    c = np.asarray(c, np.float32)
    return lambda p: S.sphere(p, c, r)


def plane_region(point, normal):
    """Half-space: negative (inside) on the side the normal points to."""
    n = np.asarray(normal, float)
    n = n / np.linalg.norm(n)
    pnt = np.asarray(point, float)
    return lambda p: -((p - pnt) @ n).astype(np.float32)


def back_point(fn, st, frac=.25):
    """A point on the top of the back, `frac` of the way from the centre toward the head."""
    f = facing(st)
    cx = float(st["c"][0])
    hc = head_of(st)
    hx = float(hc[0][0]) if hc and f else cx + .4 * (f or 0)
    x = cx + frac * (hx - cx)
    y = top_at(fn, x, 0.0)
    return np.array([x, y if y is not None else float(st["hi"][1]) * .8, 0.0])


# ------------------------------------------------------------------ morph: X's function on Y's body
def morph_parts(x, y, col):
    mx = model_of(x, col)
    my = model_of(y)
    if not mx or not my:
        raise ValueError("no model for %s or %s" % (x, y))
    px, ax = mx
    py, ay = my
    sx, sy = analyze(px, ax), analyze(py, ay)
    bx = sx["body"]
    body_x = px[bx]
    blo, bhi = np.array(sx["lo"]), np.array(sx["hi"])
    # rule: Y is scaled uniformly to X's overall height (not wider than 1.4x X) and stands where X stood
    hy = float(sy["hi"][1] - sy["lo"][1])
    k = float(bhi[1] - blo[1]) / max(hy, 1e-3)
    wy = float(sy["hi"][0] - sy["lo"][0])
    k = min(k, 1.4 * float(bhi[0] - blo[0]) / max(wy, 1e-3))
    cy = np.array([(sy["lo"][0] + sy["hi"][0]) / 2, sy["lo"][1], 0])
    tgt = np.array([(blo[0] + bhi[0]) / 2, max(0.0, blo[1]), 0])
    yparts = moved(py, offset=tuple(tgt - cy * k), scale=k)
    # rule: the new body takes X's finish (a pumpkin teapot is glossy like porcelain)
    xcol = np.asarray(body_x.color, float)
    glossy = body_x.spec > .4
    out = [clone(pt, spec=max(pt.spec, body_x.spec) if glossy else pt.spec, rough=min(pt.rough, body_x.rough) if glossy else pt.rough)
           for pt in yparts]
    ybody = out[sy["body"]].fn
    cX = np.asarray(sx["parts"][bx]["c"], float)
    lo2, hi2 = bbox(out)
    cY = (lo2 + hi2) / 2
    newc = np.asarray(out[sy["body"]].color, float)
    for j, pt in enumerate(px):
        if j == bx:
            continue
        stp = sx["parts"][j]
        if stp["n"] == 0 or stp["vol"] > .15:
            continue   # rule: big structural parts (a house's roof) give way to Y's form; small function parts stay
        a = np.asarray(stp["c"], float)
        # rule: a function part keeps its place RELATIVE to the outline (a door low on the front, wheels at the
        # bottom corners, a chimney on top): the point where it touches X maps to the same relative position in
        # Y's box, then onto Y's surface along X's surface normal there
        n = _grad(body_x.fn, a)
        sX = probe(body_x.fn, a + n * 2.5, -n, 5.0)
        if sX is None:
            sX = surface_toward(body_x.fn, cX, a)
        if sX is None:
            continue
        u = (sX - sx["lo"]) / np.maximum(sx["hi"] - sx["lo"], 1e-3)
        tgt_ = lo2 + u * (hi2 - lo2)
        sY = probe(ybody, tgt_ + n * 2.5, -n, 5.0)
        if sY is None:
            sY = surface_toward(ybody, cY, tgt_)
        if sY is None:
            continue
        off = sY - sX
        # rule: then the part settles onto Y's surface (no floating chimneys, no buried doors)
        pts = _inside_pts(pt.fn, stp)
        if len(pts):
            for _ in range(3):
                gap = float(np.min(ybody((pts + off).astype(np.float32))))
                if abs(gap) < .006:
                    break
                off = off - n * (gap - .004)
        c = pt.color
        if np.abs(np.asarray(pt.color, float) - xcol).sum() < 30:
            c = tuple(newc)   # rule: parts in the body's own material take the new body's colour (spout, lid)
        out += [clone(q, color=c) for q in moved([pt], offset=tuple(off))]
    return out


def _grad(fn, a, e=2e-3):
    a = np.asarray(a, np.float32)
    k = np.eye(3, dtype=np.float32) * e
    g = np.array([float(fn((a + k[i])[None])[0] - fn((a - k[i])[None])[0]) for i in range(3)])
    n = np.linalg.norm(g)
    return g / n if n > 1e-9 else np.array([0, 0, -1.0])


def _inside_pts(fn, stp, n=8):
    lo, hi = np.asarray(stp["lo"]), np.asarray(stp["hi"])
    g = np.stack(np.meshgrid(*[np.linspace(lo[i], hi[i], n) for i in range(3)], indexing="ij"), -1).reshape(-1, 3).astype(np.float32)
    return g[fn(g) < .004]


# ------------------------------------------------------------------ creature parts kit
def _orient(p, root, tilt, sweep):
    """Wing coordinates: u along the span (rising by `tilt` and sweeping back by `sweep`), v along the chord,
    w through the membrane."""
    q = p - np.asarray(root, np.float32)
    span = np.array([-math.sin(sweep) * math.cos(tilt), math.sin(tilt), math.cos(sweep) * math.cos(tilt)])
    chord = np.array([math.cos(sweep), 0, math.sin(sweep)])
    chord = chord - span * (chord @ span)
    chord /= np.linalg.norm(chord)
    nrm = np.cross(span, chord)
    return q @ span, q @ chord, q @ nrm


FEATHER = [(0, .12), (.3, .2), (.62, .2), (.9, .1), (1.0, -.02), (.93, -.14), (.85, -.08), (.8, -.24), (.7, -.16),
           (.64, -.33), (.52, -.24), (.46, -.38), (.34, -.28), (.27, -.38), (.16, -.27), (.08, -.3), (0, -.14)]
MEMBRANE = [(0, .1), (.45, .3), (1.0, .22), (.72, .02), (.95, -.25), (.6, -.12), (.62, -.48), (.33, -.22), (.18, -.45), (0, -.14)]
BUTTER_F = [(0, .05), (.25, .3), (.7, .55), (1.0, .55), (1.0, .25), (.6, .02), (0, -.02)]
BUTTER_H = [(0, -.02), (.45, -.05), (.75, -.25), (.7, -.55), (.4, -.6), (.1, -.3)]


def wings(root, span, kind="feather", color=(245, 245, 245), color2=None, tilt=1.0, sweep=.5, z0=.06, facing_=1):
    """Two wings (mirrored in z) rooted at `root` on the back. kind: feather (birds, angels, pegasus), membrane
    (bats, dragons), butterfly (insects), fairy (glassy insect wings). facing_: the way the body looks (+1 = +x)."""
    root = np.asarray(root, np.float32)
    if facing_ == 0:
        # rule: a body facing the camera wears its wings on its back (+z), spread left and right
        side = wings(root, span, kind, color, color2, tilt, sweep, z0, 1)
        return place_piece(side, root, root, 1.0, math.pi / 2)
    th = .012 * span
    sw = sweep * (1 if facing_ >= 0 else -1)
    sgn = 1 if facing_ >= 0 else -1

    def flat(verts, sc=1.0):
        vv = [(u * span * sc, v * span * sc * sgn) for u, v in verts]

        def f(p):
            q = _mirror_z(p)
            u, v, w = _orient(q, root + np.array([0, 0, z0], np.float32), tilt, sw)
            d2 = S.polygon2d(u, v, vv)
            ww = np.stack([d2, np.abs(w) - th], -1)
            return (np.minimum(np.maximum(ww[:, 0], ww[:, 1]), 0) + S.length(np.maximum(ww, 0)) - th * .5) * .9
        return f
    parts = []
    if kind == "feather":
        c2 = color2 or tuple(np.clip(np.asarray(color, float) * .8, 0, 255))
        parts.append(Part(flat(FEATHER), color, spec=.15, rough=.75, tex=_feather_tex(color, c2, span, root)))
        tipdir = np.array([-math.sin(sw) * math.cos(tilt), math.sin(tilt), math.cos(sw) * math.cos(tilt)])
        r_end = root + np.array([0, 0, z0]) + tipdir * span * .3
        parts.append(Part(lambda p: S.capsule(_mirror_z(p), root + np.array([0, 0, z0 * .5], np.float32), r_end, .04 * span),
                          color, k=.03 * span, spec=.15, rough=.75))
    elif kind == "membrane":
        f = flat(MEMBRANE)
        mc = color2 or tuple(np.clip(np.asarray(color, float) * 1.2 + 10, 0, 255))
        parts.append(Part(f, mc, spec=.2, rough=.6, tex=thin_glow_tex(f, .5)))
        vv = [(u * span, v * span * sgn) for u, v in MEMBRANE]

        def bones(p):
            q = _mirror_z(p)
            u, v, w = _orient(q, root + np.array([0, 0, z0], np.float32), tilt, sw)
            a = np.stack([u, v], -1)
            d = None
            for tip in (vv[2], vv[4], vv[6], vv[8], vv[1]):
                b = np.array(tip)
                h = np.clip((a @ b) / (b @ b), 0, 1)
                e = np.sqrt(((a - h[:, None] * b) ** 2).sum(-1) + w * w) - .02 * span * (1.3 - h)
                d = e if d is None else np.minimum(d, e)
            return d
        parts.append(Part(bones, color, k=.01, spec=.25, rough=.5))
    elif kind == "butterfly":
        c2 = color2 or (30, 25, 25)
        tex = _butterfly_tex(color, c2, span, root)
        parts.append(Part(flat(BUTTER_F), color, spec=.3, rough=.4, tex=tex))
        parts.append(Part(flat(BUTTER_H, .95), color, spec=.3, rough=.4, tex=tex))
    elif kind == "fairy":
        g = color or (200, 230, 250)
        f1, f2 = flat(BUTTER_F), flat(BUTTER_H, .9)
        parts.append(Part(f1, g, spec=1.0, rough=.05, emit=.4, tex=thin_glow_tex(f1, 1.0)))
        parts.append(Part(f2, g, spec=1.0, rough=.05, emit=.4, tex=thin_glow_tex(f2, 1.0)))
    return parts


def _feather_tex(c1, c2, span, root):
    root = np.asarray(root, float)

    def t(q, base, seed):
        # rule: feathers = rows of quills; the outer half (primaries) is a shade darker
        r = S.length((q - root).astype(np.float32))
        stripe = .5 + .5 * np.sin(np.arctan2(q[:, 1] - root[1], np.abs(q[:, 2]) - root[2]) * 60)
        outer = np.clip((r / span - .55) * 5, 0, 1)
        c = _lin(c1)[None, :] * (1 - outer[:, None]) + _lin(c2)[None, :] * outer[:, None]
        return c * (.85 + .2 * stripe[:, None])
    return t


def _butterfly_tex(c1, c2, span, root):
    root = np.asarray(root, float)

    def t(q, base, seed):
        # rule: butterfly wings: a bright field, dark veins, a dark border with a row of pale spots
        r = S.length((q - root).astype(np.float32)) / span
        f1, f2, cid = S.worley((q * 7 / max(span, .1)).astype(np.float32), seed)
        c = _lin(c1)[None, :] * np.ones((len(q), 1)) * (.9 + .2 * S.noise3(q * 20, seed)[:, None])
        vein = (f2 - f1) < .05
        c[vein] = _lin(c2)
        border = r > .78
        c[border] = _lin(c2)
        spots = border & (S.worley((q * 28 / max(span, .1)).astype(np.float32), seed + 3)[0] < .3)
        c[spots] = _lin((250, 250, 245))
        return c
    return t


def horn(base, direction, length, r0, color=(240, 205, 110), spiral=True):
    base = np.asarray(base, np.float32)
    d = np.asarray(direction, float)
    d = d / np.linalg.norm(d)
    tip = base + d * length
    tex = None
    if spiral:
        def tex(q, b, seed):
            a = (q - base) @ d
            s = np.sin(a / length * 2 * math.pi * 5 + np.arctan2(q[:, 2] - base[2], q[:, 0] - base[0]))
            return _lin(color)[None, :] * (.8 + .25 * s[:, None])
    return [Part(lambda p: rcone(p, base, tip, r0, r0 * .08), color, k=.01, spec=.6, rough=.25, tex=tex)]


def curved_horns(base, length, r0, color=(235, 225, 200), f=1):
    """A pair of bull horns: out sideways, then up and a little forward (mirrored in z)."""
    b = np.asarray(base, float)
    pts = [b + np.array([0, 0, .03]), b + np.array([.0, length * .1, length * .55]), b + np.array([.05 * f, length * .45, length * .85]),
           b + np.array([.1 * f, length * .85, length * .8])]
    rs = [r0, r0 * .75, r0 * .45, r0 * .12]
    return [Part(lambda p: chain(_mirror_z(p), pts, rs), color, k=.01, spec=.45, rough=.3)]


def antlers(base, size, color=(140, 105, 70), f=1):
    b = np.asarray(base, float)
    beam = [b, b + size * np.array([-.2 * f, .5, .25]), b + size * np.array([-.15 * f, 1.0, .45]), b + size * np.array([.1 * f, 1.35, .55])]
    tines = [(beam[1], beam[1] + size * np.array([.35 * f, .35, .02])), (beam[2], beam[2] + size * np.array([.3 * f, .4, -.05])),
             (beam[2], beam[2] + size * np.array([-.3 * f, .45, .05]))]

    def fn(p):
        q = _mirror_z(p)
        d = chain(q, beam, [size * .07, size * .06, size * .05, size * .035])
        for a, t in tines:
            d = np.minimum(d, rcone(q, a, t, size * .045, size * .02))
        return d
    return [Part(fn, color, k=.01, spec=.2, rough=.6, tex="bark")]


def legs(attach_y, xs, z, length, kind="human", color=(238, 196, 160), shoe=(45, 40, 38)):
    """Legs from attach_y down to y=0. kind: human (bare legs + shoes), bird (thin scaly, three toes), animal
    (furry, hoofed), insect (thin bent)."""
    parts = []
    xs = list(xs)
    if kind == "human":
        def f(p):
            q = _mirror_z(p)
            return np.minimum.reduce([chain(q, [(x, attach_y, z), (x + .01, attach_y * .5, z), (x, .06, z)],
                                            [length * .13, length * .1, length * .075]) for x in xs])

        def s(p):
            q = _mirror_z(p)
            return np.minimum.reduce([S.ellipsoid(q, np.array([x + length * .06, length * .05, z], np.float32),
                                                  np.array([length * .13, length * .06, length * .08], np.float32)) for x in xs])
        parts += [Part(f, color, k=.02, spec=.25, rough=.5), Part(s, shoe, spec=.5, rough=.3)]
    elif kind == "bird":
        def f(p):
            q = _mirror_z(p)
            d = None
            for x in xs:
                e = chain(q, [(x, attach_y, z), (x - length * .12, attach_y * .5, z), (x, length * .04, z)], [length * .06, length * .035, length * .03])
                for ang in (-.6, 0, .6):
                    e = np.minimum(e, S.capsule(q, (x, .02, z), (x + math.cos(ang) * length * .22, .015, z + math.sin(ang) * length * .22), length * .022))
                d = e if d is None else np.minimum(d, e)
            return d
        parts.append(Part(f, color, k=.01, spec=.35, rough=.4))
    elif kind == "insect":
        def f(p):
            q = _mirror_z(p)
            return np.minimum.reduce([chain(q, [(x, attach_y, z * .5), (x + .02, attach_y + length * .25, z + length * .35), (x + .04, 0.01, z + length * .6)],
                                            [length * .03, length * .025, length * .015]) for x in xs])
        parts.append(Part(f, color, spec=.4, rough=.3))
    else:   # animal
        def f(p):
            q = _mirror_z(p)
            return np.minimum.reduce([chain(q, [(x, attach_y + length * .15, z), (x + .01, attach_y * .5, z), (x, .05, z)],
                                            [length * .14, length * .1, length * .09]) for x in xs])
        parts.append(Part(f, color, k=.02, spec=.12, rough=.8, tex="fur"))
        parts.append(Part(lambda p: np.minimum.reduce([S.cylinder(_mirror_z(p), np.array([x, .03, z], np.float32), length * .1, .03, .01) for x in xs]),
                          (45, 38, 35), spec=.5, rough=.3))
    return parts


def fish_tail(start, rel_pts, length, r0, color=(40, 160, 150), fluke=(70, 200, 180)):
    """A tapering scaly tail from `start` through points (relative, in units of length), ending in a two-lobed fluke."""
    pts = [np.asarray(start, float)] + [np.asarray(start, float) + np.asarray(dv, float) * length for dv in rel_pts]
    rs = [r0 * (1 - .75 * i / (len(pts) - 1)) for i in range(len(pts))]
    end, pre = pts[-1], pts[-2]
    dd = (end - pre) / max(np.linalg.norm(end - pre), 1e-6)
    side = np.cross(dd, np.array([0, 0, 1.0]))
    side /= max(np.linalg.norm(side), 1e-6)

    def fl(p):
        q = p - end
        a = q @ dd
        b = q @ side
        c = q[:, 2]
        out = None
        for sg in (-1, 1):
            loc = np.stack([a - r0 * .3, b - sg * r0 * .9 - a * 0, c], -1).astype(np.float32)
            rot = .6 * sg
            ca, sa = math.cos(rot), math.sin(rot)
            loc2 = np.stack([ca * loc[:, 0] - sa * loc[:, 1], sa * loc[:, 0] + ca * loc[:, 1], loc[:, 2]], -1)
            e = S.ellipsoid(loc2, np.zeros(3, np.float32), np.array([r0 * 1.3, r0 * .5, r0 * .12], np.float32))
            out = e if out is None else np.minimum(out, e)
        return out
    return [Part(lambda p: chain(p, pts, rs), color, k=.03, spec=.6, rough=.25, pat=("scales", (0, 0, 0), 1.6)),
            Part(fl, fluke, k=.03, spec=.5, rough=.3)]


def head_swap(px, stx, donor_parts, std, scale_k=1.0, yaw=None, keep_r=1.45):
    """Remove X's head (a sphere around its eyes) and put the donor's head there, turned to look where X looked."""
    hx, hd = head_of(stx), head_of(std)
    if hx is None:
        return px
    whole = hd is None
    if whole:
        # rule (Magritte): a donor without eyes (an apple, a lamp, a fish bowl) becomes the whole head
        lo, hi = std["lo"], std["hi"]
        cd, rd = (lo + hi) / 2, .5 * float(max(hi[1] - lo[1], .5 * (hi[0] - lo[0])))
        keep_r = 9.0
    else:
        cd, rd = hd
    cx, rx = hx
    # rule: small parts that belonged to the old head (eyes, ears, mane ruff, horns) go with it
    keep = [pt for j, pt in enumerate(px) if j == stx["body"] or stx["parts"][j]["n"] == 0 or
            np.linalg.norm(np.asarray(stx["parts"][j]["c"]) - cx) > rx * 1.6 or stx["parts"][j]["vol"] > .35]
    body = clipped(keep, sphere_region(cx, rx * 1.05), keep="out")
    fx = facing(stx)
    fd = facing(std) if not whole else fx
    ang = {1: 0.0, -1: math.pi, 0: -math.pi / 2}
    yw = (ang[fx] - ang[fd]) if yaw is None else yaw
    head = clipped(donor_parts, sphere_region(cd, rd * keep_r), keep="in")
    k = scale_k * rx / max(rd, 1e-3) * 1.1
    return body + place_piece(head, cd, cx, k, -yw)


# ------------------------------------------------------------------ grafts ("X with Y wings / legs / horn ...")
def _family(word):
    from pydraw.registry import CONCEPTS
    fam = (CONCEPTS.get(word, {}).get("open_vocab") or {}).get("family")
    return fam or getattr(MODELS.get(word, (None,))[0], "family", None)


def _wing_kind(donor):
    if not donor:
        return "feather"
    fam = _family(donor)
    if donor in ("fairy", "dragonfly", "bee", "fly", "wasp", "mosquito"):
        return "fairy"
    if donor in ("butterfly", "moth") or fam == "arthropod":
        return "butterfly"
    if donor in ("bat", "dragon") or fam in ("bat", "dinosaur", "lizard"):
        return "membrane"
    return "feather"


def graft_parts(x, grafts, col):
    mx = model_of(x, col)
    if not mx:
        raise ValueError("no model for " + x)
    px, ax = mx
    return graft_onto(px, ax, grafts)


def graft_onto(px, ax, grafts):
    st = analyze(px, ax)
    fn = union(px)
    out = list(px)
    hgt = float(st["hi"][1] - st["lo"][1])
    width = float(st["hi"][0] - st["lo"][0])
    f = facing(st)
    lift = 0.0
    for part, donor, cnt in grafts:
        dm = model_of(donor) if donor else None
        dcol = None
        if dm:
            dst = analyze(dm[0], dm[1])
            dcol = tuple(int(v) for v in dm[0][dst["body"]].color)
        if part == "wings":
            kind = _wing_kind(donor)
            sweep_ = .5
            root = back_point(fn, st, .3) + np.array([0, lift - .03 * hgt, 0])
            if width < 1.1 * hgt and f != 0:
                # rule: an upright / sitting animal wears its wings on its upper back, behind the head (probe the
                # body horizontally from behind at shoulder height)
                hit = probe(fn, (float(st["c"][0]) - f * 2.5, .62 * hgt + float(st["lo"][1]), 0), (f, 0, 0), 5.0)
                if hit is not None:
                    root = np.asarray(hit) + np.array([f * .04 * hgt, lift, 0])
                    sweep_ = .95
            span = .6 * max(hgt, .45 * width)
            colw = dcol if dcol else (248, 248, 250)
            c2 = None
            if kind == "butterfly":
                c2 = (30, 25, 25)
                colw = dcol if (dcol and lum(dcol) > 60) else (240, 140, 40)
            if kind == "membrane" and not dcol:
                colw = (90, 70, 60)
            out += wings(root, span, kind, colw, c2, sweep=sweep_, z0=max(.03, float(st["hi"][2]) * .3), facing_=f or 1)
        elif part == "legs":
            kind, lc = "human", (238, 196, 160)
            if donor:
                fam = _family(donor)
                from pydraw.registry import CONCEPTS
                if donor in ("chicken", "duck", "bird", "rooster", "ostrich", "flamingo", "hen", "goose") or fam == "bird":
                    kind, lc = "bird", (240, 165, 50)
                elif fam == "arthropod" or donor in ("spider", "ant", "insect"):
                    kind, lc = "insect", dcol or (40, 35, 35)
                elif CONCEPTS.get(donor, {}).get("animal") and donor != "person":
                    kind, lc = "animal", dcol
            L = .55 * hgt
            lift_l = L * .85
            cx = float(st["c"][0])
            xs = [cx - .18 * width, cx + .18 * width]
            if kind == "insect":
                xs = [cx - .25 * width, cx, cx + .25 * width]
            if kind == "animal":
                xs = [cx - .3 * width, cx + .3 * width]
            zz = max(.05, float(st["hi"][2]) * .45)
            ay = float(st["lo"][1]) + .12 * hgt
            out = moved(out, offset=(0, lift_l, 0))
            lift += lift_l
            out += legs(ay + lift, xs, zz, ay + lift, kind, lc)
        elif part in ("horn", "horns", "antlers"):
            hd = head_of(st)
            hc, hr = hd if hd else (np.array([float(st["hi"][0]) * .8, float(st["hi"][1]) * .9, 0]), .12 * hgt)
            top = top_at(fn, float(hc[0]), 0.0)
            ty = min(top, float(hc[1] + hr)) if top is not None else float(hc[1] + hr * .8)
            b = np.array([hc[0] + .03 * hgt * (f or 0), ty - .015 * hgt + lift, 0])
            if part == "horn":
                out += horn(b, (.5 * (f or 0), 1, 0 if f else -.3), .32 * hgt, .035 * hgt)
            elif part == "horns":
                out += curved_horns(b - np.array([0, .02 * hgt, 0]), .22 * hgt, .03 * hgt, f=f or 1)
            else:
                out += antlers(b + np.array([0, 0, .03]), .25 * hgt, f=f or 1)
        elif part == "tail":
            fs = f or 1
            rear = np.array([float(st["c"][0]) - fs * width, float(st["c"][1]), 0])
            s = surface_toward(fn, st["c"], rear)
            s = (rear * .5 if s is None else s) + np.array([0, lift, 0])
            if donor and (_family(donor) == "fish" or donor in ("fish", "mermaid", "shark", "goldfish")):
                tc = dcol or (240, 150, 40)
                out += fish_tail(s, [(-fs * .5, -.15, 0), (-fs * .9, -.1, 0), (-fs * 1.2, .1, 0)], .35 * hgt, .08 * hgt, tc, tc)
            else:
                tc = dcol or tuple(px[st["body"]].color)
                pts = [s, s + np.array([-fs * .2, .1, 0]) * hgt, s + np.array([-fs * .35, .3, 0]) * hgt]
                out.append(Part(lambda p, _p=pts: chain(p, _p, [.04 * hgt, .03 * hgt, .02 * hgt]), tc, k=.02, spec=.1, rough=.8, tex="fur"))
        elif part == "fins":
            top = back_point(fn, st, 0.0) + np.array([0, lift, 0])
            fs = f or 1
            vv = [(-.15 * hgt * fs, -.03), (.12 * hgt * fs, -.03), (-.15 * hgt * fs, .28 * hgt)]
            out.append(Part(lambda p, _t=top, _v=vv: S.extrude2d(p, _v, .015 * hgt, c=tuple(_t)), dcol or (110, 125, 150), k=.02, spec=.4, rough=.3))
        elif part == "tentacles":
            L = .5 * hgt
            lt = L * .6
            out = moved(out, offset=(0, lt, 0))
            lift += lt
            tc = dcol or (200, 90, 120)
            ends = []
            for k in range(6):
                a = k / 6 * 2 * math.pi + .3
                r = .22 * width
                c0 = np.array([float(st["c"][0]) + .5 * r * math.cos(a), float(st["lo"][1]) + lift + .05, .5 * r * math.sin(a)])
                ends.append([c0, c0 + np.array([r * math.cos(a), -lt * .7, r * math.sin(a)]), c0 + np.array([1.6 * r * math.cos(a), -lift + .02, 1.6 * r * math.sin(a)])])
            out.append(Part(lambda p, _e=ends: np.minimum.reduce([chain(p, e, [.05 * hgt, .035 * hgt, .015 * hgt]) for e in _e]), tc, k=.03, spec=.5, rough=.3))
        elif part == "head" and dm:
            out = head_swap(out, analyze(out, ax), dm[0], analyze(dm[0], dm[1]))
        elif part == "heads":
            hd = head_of(st)
            if hd:
                hc, hr = hd
                hc = hc + np.array([0, lift, 0])
                head = clipped(out, sphere_region(hc, hr * 1.35), keep="in")
                n_ = int(cnt or 2)
                for k in range(n_ - 1):
                    side = (k // 2 + 1) * (1 if k % 2 == 0 else -1)
                    out += place_piece(head, hc, hc + np.array([-.08 * (f or 0) * abs(side) * hgt, .05 * abs(side) * hgt, side * hr * 2.3]), .95, -side * .5)
        elif part == "trunk":
            hd = head_of(st)
            if hd:
                hc, hr = hd
                d = np.array([f, 0, 0]) if f else np.array([0, 0, -1.0])
                a = hc + d * hr * .8 + np.array([0, lift, 0])
                pts = [a, a + d * hr * .8 - np.array([0, hr * .6, 0]), a + d * hr * 1.0 - np.array([0, hr * 1.7, 0])]
                out.append(Part(lambda p, _p=pts: chain(p, _p, [hr * .35, hr * .25, hr * .17]), tuple(px[st["body"]].color), k=.03, spec=.15, rough=.7))
        elif part == "arms":
            c = st["c"] + np.array([0, lift, 0])
            pts = [np.array([c[0], c[1] + .1 * hgt, .1 * hgt]), np.array([c[0] + .1 * hgt, c[1], .3 * hgt]), np.array([c[0] + .15 * hgt, c[1] - .2 * hgt, .35 * hgt])]
            out.append(Part(lambda p, _p=pts: chain(_mirror_z(p), _p, [.04 * hgt, .035 * hgt, .03 * hgt]), (238, 196, 160), k=.02, spec=.25, rough=.5))
        elif part == "mane":
            pass
    return out


# ------------------------------------------------------------------ things grown on top
def _cluster(items):
    """items: [(word, x, z, scale, colour)] -> parts, each model standing at (x, 0, z) with the given height."""
    out = []
    for w, x, z, s, c in items:
        m = model_of(w, c)
        if not m:
            continue
        out += moved(m[0], offset=(x, 0, z), scale=s)
    return out


def top_model(kind):
    """A small composition to put on a back / roof: garden, forest, village, city, meadow, mushrooms, or any noun."""
    if kind == "garden":
        return _cluster([("tree", 0, .05, .75, None), ("bush", -.45, -.1, .35, None), ("bush", .42, -.05, .3, None),
                         ("tulip", -.2, -.3, .2, (230, 60, 80)), ("daisy", .2, -.3, .18, None), ("sunflower", .55, .15, .35, None),
                         ("tulip", -.6, .2, .2, (240, 200, 60))])
    if kind == "forest":
        return _cluster([("pine", -.35, .1, .7, None), ("tree", .05, .2, .85, None), ("pine", .4, 0, .6, None),
                         ("tree", -.1, -.25, .5, None), ("pine", .25, -.3, .45, None)])
    if kind == "village":
        return _cluster([("house", -.3, .1, .45, None), ("house", .3, .05, .38, None), ("tree", 0, .35, .55, None), ("church", .05, -.2, .5, None)])
    if kind == "city":
        return _cluster([("skyscraper", -.25, .1, .9, None), ("skyscraper", .1, .2, 1.0, None), ("building", .35, -.05, .5, None),
                         ("building", -.45, -.1, .45, None), ("skyscraper", .15, -.2, .7, None)])
    if kind == "meadow":
        return _cluster([("bush", -.3, 0, .25, None), ("daisy", .1, -.1, .15, None), ("tulip", .3, .1, .16, None), ("tree", .1, .2, .5, None)])
    if kind == "mushrooms":
        return _cluster([("mushroom", -.2, 0, .4, None), ("mushroom", .15, .1, .55, None), ("mushroom", .3, -.15, .3, None)])
    if kind == "flowers":
        return _cluster([("tulip", -.3, 0, .3, (230, 60, 80)), ("daisy", 0, .1, .28, None), ("tulip", .3, -.05, .3, (240, 200, 60)),
                         ("rose", .1, -.2, .3, None), ("sunflower", -.1, .25, .45, None)])
    if kind == "moss":
        return []
    m = model_of(kind)
    return m[0] if m else []


def put_on_top(px, ax, top, frac=.62):
    """Top composition scaled to `frac` of the base's width and set into its upper surface."""
    st = analyze(px, ax)
    fn = union(px)
    if top == "moss":
        return apply_skin(px, "moss", None, ax)
    tp = top_model(top)
    if not tp:
        return px
    tlo, thi = bbox(tp)
    w = float(st["hi"][0] - st["lo"][0])
    f = facing(st)
    cx = float(st["c"][0]) - .08 * w * (f or 0)
    y = top_at(fn, cx, 0.0) or float(st["hi"][1])
    k = frac * w / max(float(thi[0] - tlo[0]), 1e-3)
    k = min(k, .9 * float(st["hi"][1] - st["lo"][1]) / max(float(thi[1] - tlo[1]), 1e-3))
    sink = .04 * float(st["hi"][1] - st["lo"][1])
    tpc = np.array([(tlo[0] + thi[0]) / 2, tlo[1], (tlo[2] + thi[2]) / 2])
    # rule: a patch of soil / turf where the top things grow, hugging the back
    soil = []
    if top in ("garden", "forest", "meadow", "flowers", "mushrooms", "village", "city"):
        rr = .32 * w
        soil = [Part(lambda p, _c=np.array([cx, y, 0], np.float32), _r=rr: np.maximum(S.ellipsoid(p, _c, np.array([_r, _r * .25, _r * .8], np.float32)),
                                                                                     fn(p) - .025),
                     (85, 140, 55) if top != "city" else (150, 150, 150), k=.0, spec=.05, rough=.95, tex="leaves" if top != "city" else "stone")]
    return px + soil + place_piece(tp, tpc, (cx, y - sink, 0), k)


def top_parts(x, top, col):
    mx = model_of(x, col)
    if not mx:
        raise ValueError("no model for " + x)
    return put_on_top(mx[0], mx[1], top)


# ------------------------------------------------------------------ transforms
def transform_parts(x, op, col):
    mx = model_of(x, col)
    if not mx:
        raise ValueError("no model for " + x)
    px, ax = mx
    if op == "flip":
        return moved(px, flip=True)
    if op == "melt":
        st = analyze(px, ax)
        out = []
        for pt in px:
            out.append(clone(pt, fn=geo_melt(pt.fn, .35)))
        # rule: a melting thing drips: a puddle of its body colour on the ground
        c = px[st["body"]].color
        out.append(Part(lambda p: S.ellipsoid(p, np.array([0, 0, 0], np.float32), np.array([.55, .045, .4], np.float32)), c, k=.08, spec=.5, rough=.2))
        return out
    return px


# ------------------------------------------------------------------ floating islands
def island_parts(col=None, tree=True):
    """A floating island: a flat grassy top, a rocky underside narrowing to a point, dangling roots, a waterfall
    hint and (alone) a tree. Model frame: tip at y=0, top surface at y~.62."""
    grass = col or (95, 150, 60)
    top_y, R = .62, .75

    def rock(p):
        q = p - np.array([0, top_y, 0], np.float32)
        r = np.sqrt(q[:, 0] ** 2 + (q[:, 2] / .8) ** 2)
        # inverted cone with lumpy sides
        cone = np.maximum(r - R * np.clip(1 + q[:, 1] / top_y, 0, 1.2) ** .8, q[:, 1] - .0)
        cone = np.maximum(cone, -q[:, 1] - top_y)
        return cone * .65 - .05 * (S.fbm(p * 5, 3, 7) - .5)

    def turf(p):
        q = p - np.array([0, top_y + .02, 0], np.float32)
        return S.ellipsoid(q, np.zeros(3, np.float32), np.array([R * 1.03, .06, R * .83], np.float32)) * .9 - .01 * S.noise3(p * 20, 3)

    def roots(p):
        d = None
        for k in range(5):
            a = k * 1.3 + .4
            x0, z0 = math.cos(a) * R * .45, math.sin(a) * R * .35
            e = chain(p, [(x0, top_y * .5, z0), (x0 * 1.1, top_y * .2, z0), (x0 * 1.2, -.05 - .05 * k % 2, z0 * 1.1)], [.02, .012, .006])
            d = e if d is None else np.minimum(d, e)
        return d
    parts = [Part(rock, (120, 95, 75), spec=.08, rough=.9, tex="stone"),
             Part(turf, grass, k=.02, spec=.05, rough=.95, tex="leaves"),
             Part(roots, (100, 75, 50), k=.01, spec=.05, rough=.9, tex="bark")]
    # rule: a thin waterfall pours off one edge (a glowing pale ribbon)
    parts.append(Part(lambda p: S.rbox(p, np.array([R * .92, top_y - .25, -.15], np.float32), np.array([.015, .27, .06], np.float32), .01),
                      (200, 230, 250), spec=.8, rough=.1, emit=.35))
    if tree:
        t = model_of("tree")
        if t:
            parts += moved(t[0], offset=(-.15, top_y + .03, .1), scale=.55)
        b = model_of("bush")
        if b:
            parts += moved(b[0], offset=(.3, top_y + .03, -.15), scale=.18)
    return parts


def on_island_parts(x, col):
    """X standing on a floating island chunk (a floating house / castle / temple)."""
    mx = model_of(x, col)
    if not mx:
        raise ValueError("no model for " + x)
    px, ax = mx
    isl = island_parts(None, tree=False)
    k = 1.0 / max(1.0, ax / 1.3)
    return isl + moved(px, offset=(0, .62 + .02, 0), scale=k * .9)
