"""More simulated composites (wave 12): growth on surfaces (frost, ivy), grown objects (coral reef), strung and
dropped things (spider web, spaghetti, crumpled paper), melting wax, liquids (pour, splash) and the particle
effects that ride on a host (smoke, steam). Same contract as composites.py: prepare(spec) / parts(spec, col, inst).
"""
import math
import numpy as np
from scipy.spatial import cKDTree

from .. import sdf as S
from ..models import Part, V
from . import fields as Fd
from . import growth as G
from .build import cached, timed, model_parts, union, bbox, moved, jitter, lin
from .composites import kind, key, item_height, finish, KINDS


def front_depth(fn, x0, x1, y0, y1, nx, ny, z0=-3.0, z1=3.0, steps=80):
    """sphere-trace the host from the front (-z towards +z) on an nx x ny grid; returns xs, ys, Z (inf = miss)"""
    xs = np.linspace(x0, x1, nx)
    ys = np.linspace(y0, y1, ny)
    X, Y = np.meshgrid(xs, ys)
    P = np.stack([X.ravel(), Y.ravel(), np.full(X.size, z0)], 1)
    t = np.zeros(len(P))
    hit = np.zeros(len(P), bool)
    for _ in range(steps):
        d = fn(P + np.array([0, 0, 1.0]) * t[:, None])
        hit |= d < 1e-3
        t = np.where(hit, t, t + np.maximum(d * .9, 1e-3))
        if (hit | (t > z1 - z0)).all():
            break
    Z = np.where(hit, z0 + t, np.inf).reshape(ny, nx)
    return xs, ys, Z


def tree_tubes(P3, parent, r, min_len=2):
    lines, radii = [], []
    for ch in G.chains(parent):
        if len(ch) < min_len:
            continue
        lines.append(P3[ch])
        radii.append(r[ch])
    return lines, radii


# ---------------------------------------------------------------- frost on a window
def window_parts(col=None):
    """a four-pane sash window (the generic 'window' family model is a lattice): painted frame and mullions in
    front, dark night glass recessed behind them, so frost has panes with edges to grow from"""
    fc = col or (236, 234, 226)
    w, h = .45, .5

    def frame(p):
        outer = S.rbox(p, V(0, h, 0), (w, h, .04), .01)
        d = outer
        for sx in (-1, 1):
            for sy in (-1, 1):
                hole = S.rbox(p, V(sx * w * .5, h + sy * h * .47, -.02), (w * .44, h * .43, .08))
                d = np.maximum(d, -hole)
        return d
    glass = lambda p: S.rbox(p, V(0, h, .025), (w * .97, h * .97, .006))
    sill = lambda p: S.rbox(p, V(0, .01, -.04), (w * 1.12, .02, .07), .005)
    return [Part(frame, fc, spec=.3, rough=.5), Part(glass, (40, 58, 92), spec=1.0, rough=.05),
            Part(sill, fc, spec=.3, rough=.5)], w * 2.24 / 1.0


@kind("frost")
class Frost:
    """ice dendrites grown by diffusion-limited aggregation on a window's glass, from the frame inwards"""

    @staticmethod
    @timed("growth: frost DLA")
    def sim(spec):
        host, seed = spec["host"], spec.get("seed", 0)
        hp, asp = window_parts() if host == "window" else model_parts(host, None)
        if not hp:
            return None
        hu = union(hp)
        a = max(asp, 1)
        lo, hi, _ = bbox(hu, (-a, -.1, -a), (a, 1.3, a), 36)
        nx = 170
        ny = int(nx * (hi[1] - lo[1]) / (hi[0] - lo[0]))
        xs, ys, Z = front_depth(hu, lo[0], hi[0], lo[1], hi[1], nx, ny, lo[2] - .2, hi[2] + .2)
        fin = np.isfinite(Z)
        zf = np.nanmin(np.where(fin, Z, np.nan))
        glass = fin & (Z > zf + .015)
        if glass.mean() < .15:
            # rule: a window with a flush pane: the glass is the inner rectangle of the front face
            g = np.zeros_like(glass)
            g[int(ny * .14):int(ny * .86), int(nx * .12):int(nx * .88)] = True
            glass = g & fin
        gl = np.argwhere(glass)

        def spawn(rng, k):
            return gl[rng.integers(0, len(gl), k)]
        rows = np.arange(ny)[:, None] * np.ones((1, nx))
        seedm = ~glass
        # rule: frost starts where the glass is coldest and has nucleation sites: the frame edges, most at the bottom
        cells, parent, age = G.dla2d(seedm, int(len(gl) * spec.get("cover", .3)), walkers=5000, seed=seed, spawn=spawn,
                                     bias=(-.06, 0.0), max_iter=6000)
        zg = np.where(glass, Z, np.nan)
        zglass = np.nanmedian(zg)
        new = parent >= 0
        P3 = np.stack([xs[cells[:, 1]], ys[::-1][cells[:, 0]] if False else ys[cells[:, 0]], np.full(len(cells), zglass - .006)], 1)
        dx = xs[1] - xs[0]
        r = np.clip(G.pipe_radii(np.where(new, parent, -1), .28 * dx, 3.0), 0, 1.1 * dx)
        return dict(P3=P3, parent=np.where(new, parent, -1), r=r, dx=dx)

    @staticmethod
    def prepare(spec):
        res = cached(("frost",) + key(spec), lambda: Frost.sim(spec))
        if res is None:
            return None
        from pydraw.registry import CONCEPTS
        c = CONCEPTS.get(spec["host"], {})
        return dict(height=c.get("height", 1.2), aspect=1.0 if spec["host"] == "window" else c.get("aspect", 1.0), res=res)

    @staticmethod
    def parts(spec, col, inst):
        res = Frost.prepare(spec)["res"]

        hp, _ = window_parts(spec.get("host_color")) if spec["host"] == "window" else model_parts(spec["host"], spec.get("host_color"))
        lines, radii = tree_tubes(res["P3"], res["parent"], res["r"])
        c = col if col is not None else (236, 246, 255)
        frost = Part(Fd.tubes(lines, radii, k=6), c, spec=.7, rough=.25, emit=.12)
        return list(hp) + [frost]


# ---------------------------------------------------------------- ivy covering a wall
def ivy_leaf(p):
    """a flat ivy leaf (three-lobed heart) in the x-y plane, stalk at the origin, ~1 unit long, facing -z"""
    a = np.arctan2(p[:, 0], p[:, 1] - .45)
    rr = np.hypot(p[:, 0], p[:, 1] - .45)
    R = .42 * (1 + .22 * np.cos(3 * a)) * (1 - .25 * np.exp(-((a - math.pi) ** 2) * 2) - .25 * np.exp(-((a + math.pi) ** 2) * 2))
    d2 = (rr - R) * .8
    return np.maximum(d2, np.abs(p[:, 2]) - .03)


def wall_parts(col=None):
    """a free-standing brick wall (2.6 x 1, 0.14 deep) with a brick-and-mortar texture (the 'wall' family model is
    a deep barrier block, which gives ivy no clean face to climb)"""
    bc = np.asarray(col or (168, 84, 60), float)

    def bricks(q, base, seed):
        row = np.floor(q[:, 1] / .075)
        off = (row % 2) * .1
        u = (q[:, 0] + off) / .2
        mort = (np.abs(q[:, 1] / .075 - np.round(q[:, 1] / .075)) < .09) | (np.abs(u - np.round(u)) < .035)
        h = S._hash(np.floor(u).astype(np.int64), row.astype(np.int64), np.zeros(len(q), np.int64), seed + 5)
        c = base * (.8 + .35 * h)[:, None]
        return np.where(mort[:, None], lin((205, 198, 185)), c)
    body = lambda p: S.rbox(p, V(0, .5, 0), (1.3, .5, .07), .01)
    cap = lambda p: S.rbox(p, V(0, 1.01, 0), (1.33, .025, .09), .008)
    return [Part(body, bc, rough=.85, tex=bricks), Part(cap, (150, 145, 138), rough=.8, tex="stone")], 2.66


@kind("ivy")
class Ivy:
    """ivy climbing a wall: space colonisation from a few roots at the foot of the wall up over its face, then
    leaves on the young shoots facing out"""

    @staticmethod
    @timed("growth: ivy space colonisation")
    def sim(spec):
        host, seed = spec["host"], spec.get("seed", 0)
        hp, asp = wall_parts() if host == "wall" else model_parts(host, None)
        if not hp:
            return None
        hu = union(hp)
        a = max(asp, 1)
        lo, hi, _ = bbox(hu, (-a, -.1, -a), (a, 1.3, a), 36)
        nx = 120
        ny = int(nx * (hi[1] - lo[1]) / (hi[0] - lo[0])) + 2
        xs, ys, Z = front_depth(hu, lo[0], hi[0], lo[1], hi[1], nx, ny, lo[2] - .2, hi[2] + .2)
        fin = np.isfinite(Z)
        zf = np.nanmin(np.where(fin, Z, np.nan))
        face = fin & (Z < zf + .06)
        rng = np.random.default_rng(seed)
        fc = np.argwhere(face)
        cov = spec.get("cover", .85)
        if host != "wall":
            cov = min(cov, .55)   # rule: on a building ivy climbs the walls; the roof stays clear
        # rule: attraction points over the face, thinning out towards the top (ivy climbs from the ground)
        pts = np.stack([xs[fc[:, 1]], ys[fc[:, 0]]], 1)
        hgt = (pts[:, 1] - lo[1]) / (hi[1] - lo[1])
        keep = rng.random(len(pts)) < np.clip(1.15 - hgt / cov, 0, 1) * .9
        A = pts[keep] + rng.normal(0, (xs[1] - xs[0]) * .5, (keep.sum(), 2))
        A = A[rng.permutation(len(A))[:2600]]
        W = hi[0] - lo[0]
        nroot = max(2, int(round(W / (hi[1] - lo[1]) * 1.6)))
        roots = [[lo[0] + W * (k + .5 + rng.uniform(-.25, .25)) / nroot, lo[1] + .005] for k in range(nroot)]
        sc = (hi[1] - lo[1])
        nodes, parent = G.space_colonize(A, roots, step=.018 * sc, influence=.16 * sc, kill=.035 * sc, iters=260,
                                         seed=seed, tropism=np.array([0, .35]), jitter=.35)
        zi = np.interp(nodes[:, 0], xs, np.nanmedian(np.where(face, Z, np.nan), 0))
        zi = np.where(np.isfinite(zi), zi, zf)
        r = np.clip(G.pipe_radii(parent, .0035 * sc, 2.5), 0, .016 * sc)
        P3 = np.stack([nodes[:, 0], nodes[:, 1], zi - r - .002], 1)
        # leaves: on most nodes, bigger low down
        depth = G.depth_of(parent)
        nl = rng.random(len(nodes)) < .75
        L = []
        for i in np.nonzero(nl)[0]:
            s = sc * rng.uniform(.045, .075)
            ang = rng.normal(0, .6)
            Rl = Fd.rot("x", rng.normal(-.35, .25)) @ Fd.rot("z", ang)
            # rule: leaves stand off the wall on short stalks, overlapping like shingles
            t = P3[i] + np.array([rng.normal(0, s * .3), -s * .2, -.006 * sc - rng.uniform(0, .02) * sc])
            L.append((Rl, t, s))
        if len(L) > 520:
            # rule (speed): at most ~520 leaves; fewer, proportionally larger leaves cover the same area
            keep = rng.choice(len(L), 520, replace=False)
            g = (len(L) / 520) ** .5
            L = [(L[i][0], L[i][1], L[i][2] * g) for i in sorted(keep)]
        return dict(P3=P3, parent=parent, r=r, leaves=L, sc=sc)

    @staticmethod
    def prepare(spec):
        res = cached(("ivy",) + key(spec), lambda: Ivy.sim(spec))
        if res is None:
            return None
        from pydraw.registry import CONCEPTS
        c = CONCEPTS.get(spec["host"], {})
        return dict(height=c.get("height", 1.6), aspect=c.get("aspect", 2.0), res=res)

    @staticmethod
    def parts(spec, col, inst):
        res = Ivy.prepare(spec)["res"]
        hp, _ = wall_parts(spec.get("host_color")) if spec["host"] == "wall" else model_parts(spec["host"], spec.get("host_color"))

        lines, radii = tree_tubes(res["P3"], res["parent"], res["r"])
        rng = np.random.default_rng(3)
        stems = Part(Fd.tubes(lines, radii, k=6), (95, 70, 45), rough=.8)
        lc = col if col is not None else (55, 115, 45)
        leaf = Part(ivy_leaf, lc, spec=.45, rough=.35)
        items = []
        for Rl, t, s in res["leaves"]:
            lp = Part(ivy_leaf, jitter(lc, rng, .18), spec=.45, rough=.35)
            items.append(([lp], Rl, t, s))
        from .build import instanced
        leaves = instanced(items)
        return list(hp) + [stems] + leaves


# ---------------------------------------------------------------- spider web
@kind("web")
class Web:
    """an orb web strung between two twigs: frame threads, radii and a capture spiral as a pre-tensioned spring
    network that sags under gravity and the weight of dew drops"""

    @staticmethod
    @timed("springs: spider web")
    def sim(spec):
        seed = spec.get("seed", 0)
        rng = np.random.default_rng(seed)
        hub = np.array([0.0, .56])
        # twigs: left and right, gently curved
        tw = []
        for sx in (-1, 1):
            ys = np.linspace(0, 1.0, 12)
            xs = sx * (.47 + .03 * np.sin(ys * 3 + seed) + rng.normal(0, .004, 12)) - sx * .05 * ys
            tw.append(np.stack([xs, ys], 1))
        anchors = []
        for k, (sx, ty) in enumerate(((-1, .18), (-1, .55), (-1, .93), (1, .97), (1, .6), (1, .22))):
            T = tw[0] if sx < 0 else tw[1]
            anchors.append(np.array([np.interp(ty, T[:, 1], T[:, 0]), ty]))
        anchors = np.array(anchors)
        ang_a = np.arctan2(anchors[:, 1] - hub[1], anchors[:, 0] - hub[0])
        order = np.argsort(ang_a)
        frame = anchors[order]
        nr = 26
        angs = np.sort(rng.uniform(0, 2 * math.pi, nr) * .25 + np.arange(nr) * 2 * math.pi / nr * .75 + rng.uniform(0, 6.28))
        angs = np.sort(angs % (2 * math.pi))

        def ray_frame(th):
            d = np.array([math.cos(th), math.sin(th)])
            best = None
            for i in range(len(frame)):
                a, b = frame[i], frame[(i + 1) % len(frame)]
                M = np.array([d, a - b]).T
                if abs(np.linalg.det(M)) < 1e-9:
                    continue
                t, u = np.linalg.solve(M, a - hub)
                if t > 0 and 0 <= u <= 1 and (best is None or t < best):
                    best = t
            return best or .4
        Rend = np.array([ray_frame(th) for th in angs])
        # nodes: hub, per radius nodes at the spiral crossings, frame end
        turns = 17
        nodes = [hub]
        fixed = []
        radius_nodes = []
        for j, (th, re) in enumerate(zip(angs, Rend)):
            ids = [0]
            for k in range(turns):
                f = .1 + .88 * (k + j / nr) / turns
                nodes.append(hub + f * re * np.array([math.cos(th), math.sin(th)]))
                ids.append(len(nodes) - 1)
            nodes.append(hub + re * np.array([math.cos(th), math.sin(th)]))
            ids.append(len(nodes) - 1)
            radius_nodes.append(ids)
        for a in frame:
            nodes.append(a)
            fixed.append(len(nodes) - 1)
        Pn = np.array(nodes, float)
        E = []
        for ids in radius_nodes:
            E += list(zip(ids[:-1], ids[1:]))
        spiral = []
        for k in range(1, turns + 1):
            for j in range(nr):
                spiral.append(radius_nodes[j][k])
        E += list(zip(spiral[:-1], spiral[1:]))
        # frame: radius ends connect to the frame polygon via the nearest frame segment ends
        fr_ids = fixed
        for j, ids in enumerate(radius_nodes):
            end = Pn[ids[-1]]
            dd = np.linalg.norm(Pn[fr_ids] - end, axis=1)
            E.append((ids[-1], fr_ids[int(np.argmin(dd))]))
        E = np.array(E)
        P3 = np.concatenate([Pn, np.zeros((len(Pn), 1))], 1)
        rest = np.linalg.norm(P3[E[:, 0]] - P3[E[:, 1]], axis=1) * .985   # rule: silk is laid under tension
        mass = np.ones(len(P3))
        dew = rng.random(len(P3)) < .12
        mass[dew] = 3.0
        X = P3.copy()
        Xp = X.copy()
        g = np.array([0, -.00002, .000004])
        fx = np.zeros(len(X), bool)
        fx[fixed] = True
        for it in range(240):
            Vv = (X - Xp) * .9
            Xp = X.copy()
            X = X + Vv + g * mass[:, None]
            deg = np.maximum(np.bincount(E.ravel(), minlength=len(X)), 1)
            for _ in range(8):
                d = X[E[:, 1]] - X[E[:, 0]]
                ln = np.linalg.norm(d, axis=1) + 1e-12
                c = d * ((ln - rest) / ln * .5)[:, None]
                for k in range(3):
                    # rule: Jacobi corrections averaged per node (the hub holds 26 threads)
                    X[:, k] += (np.bincount(E[:, 0], c[:, k], len(X)) - np.bincount(E[:, 1], c[:, k], len(X))) / deg * .9
                X[fx] = P3[fx]
        return dict(X=X, E=E, radius_nodes=radius_nodes, spiral=spiral, frame=fr_ids, dew=np.nonzero(dew & ~fx)[0],
                    twigs=tw, hub=hub)

    @staticmethod
    def prepare(spec):
        res = cached(("web",) + key(spec), lambda: Web.sim(spec))
        return dict(height=.45, aspect=1.05, res=res)

    @staticmethod
    def parts(spec, col, inst):
        res = Web.prepare(spec)["res"]
        X = res["X"]
        silk_c = col if col is not None else (245, 245, 250)
        lines = [X[ids] for ids in res["radius_nodes"]] + [X[res["spiral"]]]
        for a, b in zip(res["frame"], res["frame"][1:] + res["frame"][:1]):
            lines.append(X[[a, b]])
        rad = [.0036] * len(res["radius_nodes"]) + [.0024] + [.005] * len(res["frame"])
        silk = Part(Fd.tubes(lines, rad, k=6, max_seg=.03), silk_c, spec=.9, rough=.15, emit=.35)
        rng = np.random.default_rng(1)
        dews = X[res["dew"]][:60]
        dew = Part(Fd.spheres(dews + np.array([0, -.006, 0]), rng.uniform(.006, .011, len(dews))), (225, 240, 255),
                   spec=1.0, rough=.03, glass=.8, ior=1.33)
        tw = [np.concatenate([t, np.full((len(t), 1), 0.0)], 1) for t in res["twigs"]]
        twig = Part(Fd.tubes(tw, [np.linspace(.03, .014, len(t)) for t in tw], k=4), (110, 80, 50), rough=.9, tex="bark")
        out = [silk, dew, twig]
        if spec.get("spider", True):
            h = X[0] + np.array([.02, -.02, -.012])

            def spider(p):
                d = S.ellipsoid(p, V(h[0], h[1] - .035, h[2]), V(.028, .038, .022))
                d = np.minimum(d, S.sphere(p, V(h[0], h[1] + .012, h[2]), .017))
                for k in range(8):
                    sx = -1 if k < 4 else 1
                    a = (k % 4 - 1.5) * .55
                    kn = np.array([h[0] + sx * .045, h[1] + .012 + .03 * math.sin(a) + .02, h[2] - .01])
                    ft = np.array([h[0] + sx * .075, h[1] + .012 + .07 * math.sin(a) - .02, h[2] - .004])
                    d = np.minimum(d, S.capsule(p, (h[0], h[1] + .012, h[2]), kn, .0045))
                    d = np.minimum(d, S.capsule(p, kn, ft, .0035))
                return d
            out.append(Part(spider, (35, 28, 25), spec=.6, rough=.3))
        return out


# ---------------------------------------------------------------- melting candle
@kind("melt")
class Melt:
    """a candle whose wax runs down: drips start at low points of the rim, flow down under gravity, slow as
    they cool (viscosity grows) and freeze into a bulb; a pool of wax spreads at the foot"""

    @staticmethod
    @timed("flow: candle drips")
    def sim(spec):
        rng = np.random.default_rng(spec.get("seed", 0))
        R, top = .17, .72
        drips = []
        nd = 11
        for j in range(nd):
            th = rng.uniform(0, 2 * math.pi)
            y = top - .02
            v = rng.uniform(.6, 1.0)
            pts, rad = [], []
            r = rng.uniform(.022, .034)
            for k in range(90):
                pts.append([(R + r * .45) * math.cos(th), y, (R + r * .45) * math.sin(th)])
                rad.append(r)
                # rule: wax flows down while hot; it cools, gets viscous and slows; a drip leaves a thinning trail
                y -= .012 * v
                v *= rng.uniform(.95, .985)
                r = max(.009, r * .985)
                th += rng.normal(0, .02)
                if v < .12 or y < .03:
                    break
            rad[-1] = rad[-1] * 1.9   # the frozen bulb at the end
            drips.append((np.array(pts), np.array(rad)))
        crater = rng.normal(0, .015, 8)
        return dict(R=R, top=top, drips=drips, crater=crater)

    @staticmethod
    def prepare(spec):
        res = cached(("melt",) + key(spec), lambda: Melt.sim(spec))
        return dict(height=.24, aspect=.62, res=res)

    @staticmethod
    def parts(spec, col, inst):
        res = Melt.prepare(spec)["res"]
        R, top = res["R"], res["top"]
        wax = col if col is not None else (246, 240, 226)
        cr = res["crater"]

        def body(p):
            a = np.arctan2(p[:, 2], p[:, 0])
            # rule: a burning candle's top is a hollow cup with an uneven, slumping rim
            rim = top + sum(c * np.cos((k + 2) * a + k) for k, c in enumerate(cr))
            # (night wave: was rim.mean() over the QUERY BATCH - the body moved with whichever points were asked;
            # the rim's mean over the angle is `top`, the cos terms average out)
            d = S.cylinder(p, V(0, top / 2, 0), R, top / 2, .02)
            d = np.maximum(d, p[:, 1] - rim)
            cup = S.ellipsoid(p, V(0, top + .02, 0), V(R * .82, .1, R * .82))
            return np.maximum(d, -cup)
        lines = [d[0] for d in res["drips"]]
        radii = [d[1] for d in res["drips"]]
        drips = Fd.tubes(lines, radii, k=4)
        pool = lambda p: S.ellipsoid(p, V(.03, .0, -.02), V(R * 1.9, .035, R * 1.7))
        wick = lambda p: S.capsule(p, (0, top - .06, 0), (.008, top + .07, 0), .009)
        flame = lambda p: S.ellipsoid(p, V(.01, top + .16, 0), V(.045, .1, .045)) * .8
        holder = lambda p: S.cylinder(p, V(0, .012, 0), R * 2.4, .012, .006)
        return [Part(body, wax, spec=.35, rough=.4, sss=.5), Part(drips, wax, spec=.5, rough=.3, sss=.5, k=.012),
                Part(pool, wax, spec=.5, rough=.3, sss=.4, k=.02), Part(wick, (40, 30, 25), rough=.9),
                Part(flame, (255, 200, 90), emit=1.0), Part(holder, (180, 150, 90), spec=.8, rough=.25, metal=.6)]


# ---------------------------------------------------------------- spaghetti on a plate
@kind("rods")
class Rods:
    """spaghetti strands as bendable rods (Verlet chains with stretch and weak bending constraints) dropped in
    coils onto a plate; strands collide with the plate and with each other, and come to rest tangled"""

    @staticmethod
    @timed("rods: spaghetti")
    def sim(spec):
        rng = np.random.default_rng(spec.get("seed", 0))
        ns, nn, seg, r = 34, 40, .006, .0024
        from .composites import plate_item
        pp, _ = plate_item(None, rng, "plate")
        plate = Fd.Baked(pp[0].fn, (-.16, -.03, -.16), (.16, .05, .16), 64)
        X = np.zeros((ns, nn, 3))
        for s in range(ns):
            # rule: served pasta lands as twirled coils, each strand a loose helix of its own radius and tilt
            rc = rng.uniform(.012, .032)
            ph = rng.uniform(0, 6.28)
            c = rng.normal(0, .01, 3) * [1, 0, 1]
            tt = np.arange(nn) * seg / rc
            X[s, :, 0] = c[0] + rc * np.cos(tt + ph)
            X[s, :, 2] = c[2] + rc * np.sin(tt + ph)
            X[s, :, 1] = .04 + s * .006 + np.arange(nn) * .0006 + rng.normal(0, .002)
        X = X.reshape(-1, 3)
        sid = np.repeat(np.arange(ns), nn)
        nid = np.tile(np.arange(nn), ns)
        a1 = np.arange(len(X)).reshape(ns, nn)[:, :-1].ravel()
        b1 = a1 + 1
        a2 = np.arange(len(X)).reshape(ns, nn)[:, :-2].ravel()
        b2 = a2 + 2
        P = X.copy()
        g = np.array([0, -9.81, 0])
        dt = 1 / 300.
        for step in range(320):
            Vv = (X - P) * .985
            P = X.copy()
            X = X + Vv + g * dt * dt
            for it in range(5):
                for a, b, L0, w in ((a1, b1, seg, .5), (a2, b2, 2 * seg * .97, .06)):
                    d = X[b] - X[a]
                    ln = np.linalg.norm(d, axis=1) + 1e-12
                    diff = (ln - L0) / ln
                    if w < .5:
                        diff = np.minimum(diff, 0)   # bending only resists folding up
                    c = d * (diff * w * .5)[:, None]
                    for k in range(3):
                        X[:, k] += np.bincount(a, c[:, k], len(X)) - np.bincount(b, c[:, k], len(X))
                if it % 2 == 0:
                    pr = cKDTree(X).query_pairs(2 * r, output_type="ndarray")
                    if len(pr):
                        far = (sid[pr[:, 0]] != sid[pr[:, 1]]) | (np.abs(nid[pr[:, 0]] - nid[pr[:, 1]]) > 2)
                        pr = pr[far]
                        d = X[pr[:, 1]] - X[pr[:, 0]]
                        ln = np.linalg.norm(d, axis=1) + 1e-12
                        c = d * ((ln - 2 * r) / ln * .5)[:, None]
                        for k in range(3):
                            X[:, k] += np.bincount(pr[:, 0], c[:, k], len(X)) - np.bincount(pr[:, 1], c[:, k], len(X))
                dd = plate(X) - r
                m = dd < 0
                if m.any():
                    X[m] -= plate.grad(X[m]) * dd[m, None]
                    # rule: pasta is sticky: what touches the plate barely slides
                    X[m] = P[m] + (X[m] - P[m]) * .4
                low = X[:, 1] < r
                X[low, 1] = r
        return dict(X=X.reshape(ns, nn, 3), r=r, plate=pp)

    @staticmethod
    def prepare(spec):
        res = cached(("rods",) + key(spec), lambda: Rods.sim(spec))
        X = res["X"].reshape(-1, 3)
        lo = np.minimum(X.min(0), [-.13, 0, -.13])
        hi = np.maximum(X.max(0) + res["r"], [.13, .02, .13])
        return dict(height=float(hi[1]), aspect=float(hi[0] - lo[0]) / float(hi[1]), res=res, lo=lo, hi=hi)

    @staticmethod
    def parts(spec, col, inst):
        P = Rods.prepare(spec)
        res = P["res"]
        Hm = float(P["hi"][1])
        sN = 1 / Hm
        pasta = col if col is not None else (238, 205, 120)
        lines = [x * sN for x in res["X"]]
        out = [Part(Fd.tubes(lines, res["r"] * sN, k=8), pasta, spec=.45, rough=.35)]
        pc = spec.get("plate_color")
        out += moved(res["plate"], np.eye(3), np.zeros(3), sN, color=pc)
        if spec.get("sauce"):
            X = res["X"].reshape(-1, 3)
            topi = np.argsort(-X[:, 1])[:30]
            c = X[topi].mean(0)
            rng = np.random.default_rng(2)
            blobs = [c + rng.normal(0, .012, 3) * [1, .3, 1] for _ in range(7)]

            def sauce(p, _b=blobs):
                d = None
                for b in _b:
                    e = S.sphere(p, V(*(b * sN)), .016 * sN)
                    d = e if d is None else S.smin(d, e, .01 * sN)
                return d
            out.append(Part(sauce, (170, 35, 20), spec=.7, rough=.25))
        if spec.get("meatballs"):
            X = res["X"].reshape(-1, 3)
            rng = np.random.default_rng(4)
            cs = []
            for k in range(3):
                a = k * 2.1 + .4
                p0 = np.array([.035 * math.cos(a), 0, .035 * math.sin(a)])
                near = X[np.linalg.norm(X[:, [0, 2]] - p0[[0, 2]], axis=1) < .02]
                p0[1] = (near[:, 1].max() if len(near) else .02) + .012
                cs.append(p0 * sN)
            out.append(Part(Fd.spheres(np.array(cs), .02 * sN), (120, 60, 40), rough=.8, tex="stone"))
        return out


# ---------------------------------------------------------------- crumpled paper
@kind("crumple")
class Crumple:
    """a sheet of paper (inextensible mass-spring mesh) squeezed by a shrinking hand (a sphere that closes in
    from all sides) with self-collision, so it buckles into ridges and folds instead of being a ball with noise"""

    @staticmethod
    @timed("cloth: crumple")
    def sim(spec):
        from . import cloth
        rng = np.random.default_rng(spec.get("seed", 0))
        nu = 30
        UV, F, idx = cloth.grid(nu, nu, 1.0, 1.3)
        X = np.stack([UV[:, 0], rng.normal(0, .01, len(UV)), UV[:, 1]], 1)
        E = cloth._constraints(idx)
        rest = [np.linalg.norm(X[a] - X[b], axis=1) for a, b, _ in E]
        P = X.copy()
        h = 1.0 / (nu - 1)
        steps = 260
        for step in range(steps):
            # rule: the squeezing hand: a sphere shrinking from the sheet's size to a fist-sized ball
            Rk = .85 * (1 - step / steps) + .2 * (step / steps)
            Vv = (X - P) * .9
            P = X.copy()
            X = X + Vv + rng.normal(0, .0015, X.shape)
            for it in range(6):
                for (a, b, kd), r0 in zip(E, rest):
                    d = X[b] - X[a]
                    L = np.linalg.norm(d, axis=1) + 1e-12
                    diff = (L - r0) / L
                    if kd == 2:
                        diff = diff * .15
                    c = d * (diff * .25)[:, None]
                    for k in range(3):
                        X[:, k] += np.bincount(a, c[:, k], len(X)) - np.bincount(b, c[:, k], len(X))
                rr = np.linalg.norm(X, axis=1)
                out = rr > Rk
                X[out] *= (Rk / rr[out])[:, None]
                if it % 2 == 0:
                    pr = cKDTree(X).query_pairs(h * .55, output_type="ndarray")
                    if len(pr):
                        d = X[pr[:, 1]] - X[pr[:, 0]]
                        ln = np.linalg.norm(d, axis=1) + 1e-12
                        c = d * ((ln - h * .55) / ln * .5)[:, None]
                        for k in range(3):
                            X[:, k] += np.bincount(pr[:, 0], c[:, k], len(X)) - np.bincount(pr[:, 1], c[:, k], len(X))
        X[:, 1] -= X[:, 1].min()
        return dict(X=X, F=F)

    @staticmethod
    def prepare(spec):
        res = cached(("crumple",) + key(spec), lambda: Crumple.sim(spec))
        X = res["X"]
        Hh = float(X[:, 1].max())
        return dict(height=.075, aspect=float(X[:, 0].max() - X[:, 0].min()) / Hh, res=res, H=Hh)

    @staticmethod
    def parts(spec, col, inst):
        P = Crumple.prepare(spec)
        res = P["res"]
        X = res["X"] / P["H"]
        X[:, 0] -= (X[:, 0].max() + X[:, 0].min()) / 2
        X[:, 2] -= (X[:, 2].max() + X[:, 2].min()) / 2
        c = col if col is not None else (226, 222, 210)
        # rule (speed): the crumpled sheet's exact distance is baked once into a voxel field (trilinear lookups
        # while marching); the paper's thickness is about one voxel, so folds stay crisp
        lo, hi = X.min(0) - .06, X.max(0) + .06
        bk = cached(("crumple_bake",) + key(spec), lambda: Fd.Baked(Fd.sheet(X, res["F"], .014, k=4), lo, hi, 100, smooth=.9))
        return [Part(bk, c, rough=.8, spec=.15)]
