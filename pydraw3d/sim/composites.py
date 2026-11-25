"""Composite things whose shape comes from a simulation (wave 12). Each kind has
    prepare(spec) -> dict(height=metres, aspect=width/height, ...)   (runs / caches the simulation)
    parts(spec, col, inst) -> [Part] in the model frame
spec is a plain dict written by the parser post-pass (pydraw/physics.py), e.g.
    {"kind": "pile", "item": "book", "n": 7, "mode": "pile", "seed": 0}
"""
import math
import numpy as np

from .. import sdf as S
from ..models import Part, V, darker
from . import fields as Fd
from .build import cached, timed, model_parts, union, bbox, moved, normalise, jitter
from . import rigid, cloth

KINDS = {}


def kind(name):
    def deco(cls):
        KINDS[name] = cls
        return cls
    return deco


def key(spec):
    return tuple(sorted((k, v if not isinstance(v, list) else tuple(v)) for k, v in spec.items()))


def item_height(concept):
    from pydraw.registry import CONCEPTS
    return float(CONCEPTS.get(concept, {}).get("height", .1))


def recolor(base, col, rng):
    """a copy of an item's parts sharing the same shape functions (batched evaluation), main colour jittered so
    a heap is not a clone army"""
    import copy as _c
    out = [_c.copy(p) for p in base]
    out[0].color = np.asarray(jitter(out[0].color, rng, .08 if col is not None else .12), float)
    return out


def finish(items, lo, hi, extra=()):
    """items (parts, R, t, s) in metres -> instance-field parts in the model frame (+ extra parts in metres)"""
    from .build import instanced
    Hm = float(hi[1] - max(lo[1], 0.0))
    sN = 1.0 / max(Hm, 1e-6)
    c = np.array([(lo[0] + hi[0]) / 2, 0.0, (lo[2] + hi[2]) / 2])
    its = [(p, R, (np.asarray(t) - c) * sN, s * sN) for p, R, t, s in items]
    out = instanced(its) if its else []
    if extra:
        out = moved(list(extra), np.eye(3), -c * sN, sN) + out
    return out


# ---------------------------------------------------------------- piles / stacks / heaps
BOOK_COLS = [(150, 40, 45), (40, 70, 130), (40, 110, 70), (200, 160, 60), (110, 60, 120), (30, 30, 35), (190, 90, 40),
             (220, 210, 190), (70, 120, 150)]


def closed_book(col, rng):
    """a closed hardback lying flat: two cover boards and a spine around a page block that shows on three sides
    (model units = metres, spine at -x)"""
    w, d, t = rng.uniform(.15, .24), rng.uniform(.11, .17), rng.uniform(.018, .045)
    b = .0025
    def cover(p):
        top = S.rbox(p, V(0, t / 2 - b / 2, 0), (w / 2, b / 2, d / 2), .001)
        bot = S.rbox(p, V(0, -t / 2 + b / 2, 0), (w / 2, b / 2, d / 2), .001)
        spine = S.rbox(p, V(-w / 2 + b, 0, 0), (b * 1.5, t / 2, d / 2), b)
        return np.minimum(np.minimum(top, bot), spine)
    pages = lambda p: S.rbox(p, V(-.002, 0, 0), (w / 2 - .004, t / 2 - b * .9, d / 2 - .004), .0008)
    return [Part(cover, col, spec=.3, rough=.55), Part(pages, (246, 240, 222), rough=.9)], (w, t, d)


def plate_item(col, rng, kind="plate"):
    """a dinner plate (or a shallow disc thing) as a lathe profile, metres; rim up"""
    R = {"plate": .13, "saucer": .075, "pancake": .07, "cookie": .04, "coin": .012, "tortilla": .1, "dish": .12}.get(kind, .13)
    t = {"plate": .02, "saucer": .016, "pancake": .012, "cookie": .01, "coin": .002, "tortilla": .004, "dish": .025}.get(kind, .02)
    if kind in ("plate", "saucer", "dish"):
        prof = [(0, 0), (R * .55, 0), (R * .62, t * .35), (R * .97, t * .85), (R, t), (R * .95, t), (R * .6, t * .55), (0, t * .5)]
    else:
        prof = [(0, 0), (R * .96, 0), (R, t * .5), (R * .96, t), (0, t)]
    fn = lambda p: S.cylinder(p, V(0, t / 2, 0), R, t / 2, t * .45)   # rounded disc (pancake, cookie, coin)
    if kind in ("plate", "saucer", "dish"):
        # rule (speed): a disc with a shallow well carved in its top (rim left standing) - same look as the lathe
        # profile at a fraction of its cost
        fn = lambda p: np.maximum(S.cylinder(p, V(0, t / 2, 0), R, t / 2, t * .35),
                                  -S.ellipsoid(p, V(0, t * 1.25, 0), V(R * .78, t * .8, R * .78)))
    col = col or {"plate": (244, 244, 240), "saucer": (244, 244, 240), "dish": (240, 238, 232), "pancake": (215, 160, 80),
                  "cookie": (190, 130, 70), "coin": (220, 180, 60), "tortilla": (230, 205, 150)}.get(kind, (240, 240, 240))
    spec = .7 if kind in ("plate", "saucer", "dish", "coin") else .15
    return [Part(fn, col, spec=spec, rough=.25 if spec > .5 else .7)], (2 * R, t, 2 * R)


DISCS = ("plate", "saucer", "dish", "pancake", "cookie", "coin", "tortilla")


def item_shape(concept, col):
    """measure an item's 3D model: ('round', radius) or ('flat'|'disc', (sx, sy, sz), R0), in item model units"""
    parts, asp = model_parts(concept, col)
    if not parts:
        return None
    a = max(asp, 1.0)
    lo, hi, pts = bbox(union(parts), (-a * .8, -.15, -a * .8), (a * .8, 1.25, a * .8), 30)
    ext = hi - lo
    order = np.argsort(ext)
    if ext.min() < .45 * ext.max():
        # rule: flat things (plates, boards, bricks) lie on their biggest face; the smallest extent becomes vertical
        R0 = np.eye(3)
        if order[0] == 0:
            R0 = Fd.rot("z", math.pi / 2)
        elif order[0] == 2:
            R0 = Fd.rot("x", math.pi / 2)
        e2 = np.abs(R0) @ ext
        cx, cz = (lo[0] + hi[0]) / 2, (lo[2] + hi[2]) / 2
        y = (lo[1] + hi[1]) / 2
        corner = union(parts)(np.array([[lo[0] * .92 + cx * .08, y, lo[2] * .92 + cz * .08]]))[0]
        round_fp = corner > 0 and abs(ext[0] - ext[2]) < .2 * max(ext[0], ext[2]) and order[0] == 1
        return ("disc" if round_fp else "flat", e2, R0, parts, (lo + hi) / 2)
    return ("round", float(ext.mean()) / 2, np.eye(3), parts, (lo + hi) / 2)


@kind("pile")
class Pile:
    """n copies of an item settled into a heap (round things) or dropped into a pile / stack (flat things)"""

    @staticmethod
    @timed("rigid: pile/stack")
    def sim(spec):
        item, n, mode, seed = spec["item"], spec["n"], spec["mode"], spec.get("seed", 0)
        rng = np.random.default_rng(seed + 11)
        Hi = item_height(item)
        if item in ("book", "notebook", "novel"):
            books = [closed_book(None, rng) for _ in range(n)]
            dims = [b[1] for b in books]
            poses, _ = rigid.drop_boxes(dims, seed=seed, mode=mode)
            return dict(kind="book", poses=poses, dims=dims, books=[[(p.fn) for p in b[0]] for b in books])
        if item in DISCS:
            dims = [plate_item(None, rng, item)[1] for _ in range(n)]
            poses, _ = rigid.drop_boxes(dims, seed=seed, mode=mode, disc=True, nest=.45 if item in ("plate", "saucer", "dish") else 1.0)
            return dict(kind="owndisc", poses=poses, dims=dims)
        sh = item_shape(item, None)
        if sh is None:
            return None
        if sh[0] in ("flat", "disc"):
            e = sh[1] * Hi
            dims = []
            for _ in range(n):
                f = 1 + rng.normal(0, .03) if sh[0] == "flat" else 1.0
                dims.append((e[0] * f, e[1], e[2] * f))
            poses, _ = rigid.drop_boxes(dims, seed=seed, mode=mode, disc=sh[0] == "disc")
            return dict(kind=sh[0], poses=poses, dims=dims, R0=sh[2], cen=sh[4], scale=Hi)
        r = sh[1] * Hi
        radii = r * (1 + rng.normal(0, .06, n))
        # rule: a heap is poured from one spot a little above it; friction keeps its slope
        src = lambda i, g: np.array([g.normal(0, r * .35), r * 3, g.normal(0, r * .35)])
        X, steps = rigid.settle_spheres(radii, src, seed=seed, interval=14, steps=60 * n + 600)
        rots = [Fd.rot("y", rng.uniform(0, 6.28)) @ Fd.rot("x", rng.normal(0, .7)) @ Fd.rot("z", rng.normal(0, .7)) for _ in range(n)]
        return dict(kind="round", X=X, radii=radii, rots=rots, cen=sh[4], scale=Hi, r_item=sh[1], steps=steps)

    @staticmethod
    def prepare(spec):
        res = cached(("pile",) + key(spec), lambda: Pile.sim(spec))
        if res is None:
            return None
        lo, hi = Pile.extent(res)
        return dict(height=float(hi[1]), aspect=float(hi[0] - lo[0]) / float(hi[1]), res=res)

    @staticmethod
    def extent(res):
        if res["kind"] in ("book", "flat", "disc", "owndisc"):
            pts = []
            for (R, c, _), d in zip(res["poses"], res["dims"]):
                for sx in (-.5, .5):
                    for sy in (-.5, .5):
                        for sz in (-.5, .5):
                            pts.append(c + R @ (np.array([sx, sy, sz]) * d))
            pts = np.array(pts)
            return pts.min(0), pts.max(0)
        X, r = res["X"], res["radii"]
        return (X - r[:, None]).min(0), (X + r[:, None]).max(0)

    @staticmethod
    def parts(spec, col, inst):
        P = Pile.prepare(spec)
        res = P["res"]
        rng = np.random.default_rng(spec.get("seed", 0) + 5)
        out = []
        if res["kind"] == "book":
            for i, ((R, c, _), fns) in enumerate(zip(res["poses"], res["books"])):
                bc = col if col is not None else BOOK_COLS[(i * 4 + spec.get("seed", 0)) % len(BOOK_COLS)]
                if col is not None:
                    bc = jitter(col, rng, .1)
                bp = [Part(fns[0], bc, spec=.3, rough=.55), Part(fns[1], (246, 240, 222), rough=.9)]
                out.append((bp, R, c, 1.0))
        elif res["kind"] == "owndisc":
            base, d = plate_item(col, rng, spec["item"])   # one shape shared by all copies (batched field)
            for i, (R, c, _) in enumerate(res["poses"]):
                ip = recolor(base, col, rng) if col is not None else base
                out.append((ip, R, c - R @ np.array([0, d[1] / 2, 0]), 1.0))
        elif res["kind"] in ("flat", "disc"):
            item = spec["item"]
            Hi = res["scale"]
            base, _ = model_parts(item, col)
            for i, ((R, c, _), d) in enumerate(zip(res["poses"], res["dims"])):
                ip = recolor(base, col, rng)
                Rf = R @ res["R0"]
                # the item's own centre goes to the body centre
                t = c - Rf @ (res["cen"] * Hi)
                out.append((ip, Rf, t, Hi))
        else:
            item = spec["item"]
            Hi = res["scale"]
            base, _ = model_parts(item, col)
            for i, (x, r, Rr) in enumerate(zip(res["X"], res["radii"], res["rots"])):
                ip = recolor(base, col, rng)
                s = Hi * r / (res["r_item"] * Hi)
                t = x - Rr @ (res["cen"] * s)
                out.append((ip, Rr, t, s))
        lo, hi = Pile.extent(res)
        if res["kind"] == "book":
            # rule (speed): a few books of different sizes are cheaper as plain parts than as an instance field
            from .build import normalise
            flat = []
            for bp, R, c, s_ in out:
                flat += moved(bp, R, c, s_)
            return normalise(flat, lo, hi)[0]
        return finish(out, lo, hi)


# ---------------------------------------------------------------- spilling out of a container
@kind("spill")
class Spill:
    """a container lying on its side with round things rolled out of its mouth across the ground"""

    @staticmethod
    @timed("rigid: spill")
    def sim(spec):
        item, cont, n, seed = spec["item"], spec["container"], spec["n"], spec.get("seed", 0)
        Hc = item_height(cont)
        cp, casp = model_parts(cont, None)
        sh = item_shape(item, None)
        if not cp or sh is None:
            return None
        # rule: spilled things are drawn a little larger than life (1.35x) so they read next to the container
        r = (sh[1] if sh[0] == "round" else .5) * item_height(item) * 1.35
        # rule: the container is tipped onto its side, mouth towards +x and a little up
        tip = -1.2
        Rt = Fd.rot("z", tip)
        cu = union(cp)
        lo, hi, _ = bbox(lambda p: cu(p @ Rt), (-1.5, -1.5, -1.5), (1.5, 1.5, 1.5), 34)
        t = np.array([-hi[0] * Hc * .55, -lo[1] * Hc, 0])
        cs = Fd.transformed(cu, Rt, t, Hc)
        # rule (speed): bake the tipped container once for the thousands of collision queries
        cs = Fd.Baked(cs, np.array([-1.2, -.05, -1.2]) * Hc + t * [1, 0, 1], np.array([1.2, 1.3, 1.2]) * Hc + t * [1, 0, 1], 64)
        mouth = t + Rt @ np.array([0, .9, 0]) * Hc
        rng = np.random.default_rng(seed)
        dirn = Rt @ np.array([0, 1, 0])
        inner = t + Rt @ np.array([0, .45, 0]) * Hc
        keep = 4

        def src(i, g):
            if i < keep:
                # rule: a few stay inside the tipped container (it is spilling, not empty)
                return inner + np.array([g.normal(0, r * .4), r * .5, g.normal(0, Hc * .15)])
            return mouth + dirn * r * 1.1 + np.array([0, r * .2, g.normal(0, Hc * .15)])

        def v0(i, g):
            if i < keep:
                return np.zeros(3)
            # rule: each one leaves the mouth with its own speed and heading, so they stop at different distances
            # (a fan-shaped trail, not a heap)
            sp, ang = g.uniform(.03, .38), g.normal(0, .45)
            return np.array([sp * math.cos(ang), 0, sp * math.sin(ang)])
        radii = r * (1 + rng.normal(0, .06, n))
        X, steps = rigid.settle_spheres(radii, src, static=cs, seed=seed, interval=16, v0=v0, steps=40 * n + 900, mu=.3,
                                        lift=False)
        rots = [Fd.rot("y", rng.uniform(0, 6.28)) @ Fd.rot("x", rng.normal(0, .8)) for _ in range(n)]
        return dict(Rt=Rt, t=t, Hc=Hc, X=X, radii=radii, rots=rots, cen=sh[4], r_item=sh[1], Hi=item_height(item))

    @staticmethod
    def prepare(spec):
        res = cached(("spill",) + key(spec), lambda: Spill.sim(spec))
        if res is None:
            return None
        lo, hi = Spill.extent(res, spec)
        return dict(height=float(hi[1]), aspect=float(hi[0] - lo[0]) / float(hi[1]), res=res)

    @staticmethod
    def extent(res, spec):
        cp, _ = model_parts(spec["container"], None)
        cs = Fd.transformed(union(cp), res["Rt"], res["t"], res["Hc"])
        H = res["Hc"]
        lo, hi, _ = bbox(cs, (-2 * H, -.1 * H, -1.5 * H), (2 * H, 2 * H, 1.5 * H), 30)
        X, r = res["X"], res["radii"]
        return np.minimum(lo, (X - r[:, None]).min(0)), np.maximum(hi, (X + r[:, None]).max(0))

    @staticmethod
    def parts(spec, col, inst):
        P = Spill.prepare(spec)
        res = P["res"]
        rng = np.random.default_rng(spec.get("seed", 0) + 3)
        cp, _ = model_parts(spec["container"], spec.get("container_color"))
        out = []
        base, _ = model_parts(spec["item"], col)
        for i, (x, r, Rr) in enumerate(zip(res["X"], res["radii"], res["rots"])):
            ip = recolor(base, col, rng)
            s = r / res["r_item"]
            out.append((ip, Rr, x - Rr @ (res["cen"] * s), s))
        lo, hi = Spill.extent(res, spec)
        return finish(out, lo, hi, moved(cp, res["Rt"], res["t"], res["Hc"]))


# ---------------------------------------------------------------- cloth draped over a host
CLOTH = {"towel": ((.8, .5), (60, 130, 190), "fur"), "blanket": ((1.5, 1.2), (150, 60, 60), "fur"),
         "throw": ((1.3, 1.0), (170, 120, 80), "fur"), "sheet": ((1.8, 1.4), (240, 240, 245), None),
         "cloth": ((1.0, .8), (230, 225, 215), None), "tablecloth": ((0, 0), (240, 240, 245), None),
         "scarf": ((1.4, .25), (200, 60, 60), "fur"), "shawl": ((1.4, .6), (120, 70, 140), "fur"),
         "quilt": ((1.6, 1.4), (200, 120, 100), None), "napkin": ((.4, .4), (245, 245, 240), None),
         "jacket": ((.9, .6), (60, 70, 90), None), "coat": ((1.0, .7), (90, 70, 55), None),
         "shirt": ((.75, .55), (90, 130, 190), None), "dress": ((.9, .5), (190, 60, 90), None),
         "sweater": ((.7, .55), (180, 50, 50), "fur"), "flag": ((1.2, .8), (200, 40, 40), None),
         "tarp": ((2.0, 1.5), (40, 90, 160), None), "curtain": ((1.2, 1.0), (170, 60, 60), None)}


@kind("drape")
class Drape:
    """a piece of cloth dropped over a host model (chair back, table top, sofa arm, fence) and left to hang"""

    @staticmethod
    @timed("cloth: drape")
    def sim(spec):
        host, cl, seed = spec["host"], spec["cloth"], spec.get("seed", 0)
        Hh = item_height(host)
        hp, hasp = model_parts(host, None)
        if not hp:
            return None
        hu = union(hp)
        a = max(hasp, 1)
        lo, hi, pts = bbox(hu, (-a, -.1, -a), (a, 1.4, a), 40)
        size, _, _ = CLOTH.get(cl, CLOTH["cloth"])
        top_y = hi[1]
        near = pts[pts[:, 1] > top_y - .12]
        tx, tz = near[:, 0].mean(), near[:, 2].mean()
        if cl == "tablecloth" or (host in ("table", "dining table", "desk", "bed") and cl in ("cloth", "sheet", "blanket", "quilt")):
            # rule: a tablecloth is a bit bigger than the top it covers and hangs down every side
            ex = near.max(0) - near.min(0)
            su, sv = ex[0] * 1.45, ex[2] * 1.6
            yaw = 0.0
        else:
            su, sv = size[0] / Hh, size[1] / Hh
            # rule: cloth is thrown across the thin top edge (a chair back, a rail): its long side crosses it
            ex = near.max(0) - near.min(0)
            yaw = 0.0 if ex[2] > ex[0] else math.pi / 2
            if su < sv:
                su, sv = sv, su
            yaw += np.random.default_rng(seed).normal(0, .12)
        nu = int(np.clip(su / max(su, sv) * 46, 14, 46))
        nv = int(np.clip(sv / max(su, sv) * 46, 8, 46))
        off = np.random.default_rng(seed + 1).normal(0, .04, 2) * [1, .5]
        # rule (speed): the host is baked into a voxel SDF once; the cloth asks it ~10^5 times
        hb = Fd.Baked(hu, lo - .25, hi + .25, 80)
        X, F, steps = cloth.drape(hb, (tx, top_y, tz), (su, sv), nu=nu, nv=nv, thick=.008, seed=seed, yaw=yaw,
                                  g=9.81 / Hh, steps=420, offset=off)
        return dict(X=X, F=F, steps=steps, hasp=hasp)

    @staticmethod
    def prepare(spec):
        res = cached(("drape",) + key(spec), lambda: Drape.sim(spec))
        if res is None:
            return None
        Hh = item_height(spec["host"])
        X = res["X"]
        top = max(1.0, float(X[:, 1].max()))
        w = max(res["hasp"], float(X[:, 0].max() - X[:, 0].min()))
        return dict(height=Hh * top, aspect=w / top, res=res)

    @staticmethod
    def parts(spec, col, inst):
        P = Drape.prepare(spec)
        res = P["res"]
        hp, _ = model_parts(spec["host"], spec.get("host_color"))
        size, dc, tex = CLOTH.get(spec["cloth"], CLOTH["cloth"])
        c = col if col is not None else dc
        # rule: towels and blankets have woven bands across them (the pattern follows height, so on a hanging
        # towel the bands run across it)
        pat = ("bands", (245, 242, 235), 1.6) if spec["cloth"] in ("towel", "blanket", "scarf") else None
        out = list(hp) + [Part(Fd.sheet_mls(res["X"], res["F"], .006), c, rough=.85, spec=.05, tex=tex, pat=pat)]
        top = max(1.0, float(res["X"][:, 1].max()))
        if top > 1.0:
            out = moved(out, np.eye(3), np.zeros(3), 1 / top)
        return out


# ---------------------------------------------------------------- flag in the wind
@kind("flag")
class Flag:
    @staticmethod
    @timed("cloth: flag")
    def sim(spec):
        X, F, steps = cloth.flag(width=.5, height=.32, wind_speed=spec.get("wind", 6.0) * .55, steps=500,
                                 seed=spec.get("seed", 0), g=9.81 / 2.4)
        return dict(X=X, F=F, steps=steps)

    @staticmethod
    def prepare(spec):
        res = cached(("flag",) + key(spec), lambda: Flag.sim(spec))
        X = res["X"]
        w = float(X[:, 0].max()) + .04
        return dict(height=2.4, aspect=w, res=res)

    @staticmethod
    def parts(spec, col, inst):
        P = Flag.prepare(spec)
        res = P["res"]
        X = res["X"].copy()
        w = P["aspect"]
        x0 = -w / 2 + .02
        X[:, 0] += x0
        X[:, 1] += .955
        c = col if col is not None else (200, 40, 45)
        pat = spec.get("pat")
        pole = Part(lambda p: S.capsule(p, (x0, 0, 0), (x0, .97, 0), .012), (200, 200, 205), spec=.8, rough=.2)
        knob = Part(lambda p: S.sphere(p, V(x0, .985, 0), .022), (220, 180, 60), spec=.9, rough=.2)
        cl = Part(Fd.sheet_mls(X, res["F"], .004), c, rough=.8, spec=.1, pat=pat)
        return [pole, knob, cl]

from . import composites2  # noqa: E402,F401  (registers the growth / fluid / effect kinds)
from . import composites3  # noqa: E402,F401
