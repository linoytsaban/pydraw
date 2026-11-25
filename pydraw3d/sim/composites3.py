"""Grown reefs, liquids and particle effects (wave 12).

  reef    a cluster of corals grown three ways: branching coral by 3D space colonisation, brain coral by
          Gray-Scott reaction-diffusion grooves on a dome, a sea fan by planar DLA
  pour    a tipped jug with a ballistic stream (it thins as it falls: continuity), a glass that catches it, droplets
          thrown up where the stream hits the water
  splash  a drop hitting a puddle: the crown (a ring of rising sheets that break into jets with droplets at their
          tips) and the ripple rings from a 2D wave equation on the puddle surface
  fx      smoke / steam rising from a host: particles in a buoyant, curl-noise velocity field (drawn as soft
          puffs by the renderers' post passes, pydraw3d/sim/post.py)
"""
import math
import numpy as np
from scipy.spatial import cKDTree

from .. import sdf as S
from ..models import Part, V
from . import fields as Fd
from . import growth as G
from .build import cached, timed, model_parts, union, bbox, moved, jitter, lin
from .composites import kind, key, item_height, KINDS


def tree_tubes(P3, parent, r, min_len=2):
    from .composites2 import tree_tubes as _t
    return _t(P3, parent, r, min_len)


# ---------------------------------------------------------------- coral reef
CORAL_COLS = [(240, 110, 130), (250, 150, 70), (150, 80, 180), (240, 200, 90), (90, 170, 190)]


def branching_coral(seed, h=1.0):
    rng = np.random.default_rng(seed)
    n = 900
    # attraction points in a lumpy crown above a short stalk
    u = rng.normal(0, 1, (n * 3, 3))
    u /= np.linalg.norm(u, axis=1, keepdims=True)
    rr = rng.random(n * 3) ** (1 / 3)
    A = u * rr[:, None] * np.array([.42, .38, .42]) + np.array([0, .58, 0])
    A = A[A[:, 1] > .18][:n]
    nodes, parent = G.space_colonize(A, [[0, 0, 0]], step=.035, influence=.22, kill=.06, iters=120, seed=seed,
                                     tropism=np.array([0, .25, 0]), jitter=.12)
    r = np.clip(G.pipe_radii(parent, .022, 2.3), .02, .085)
    return nodes * h, parent, r * h


@kind("reef")
class Reef:
    @staticmethod
    @timed("growth: coral reef")
    def sim(spec):
        seed = spec.get("seed", 0)
        rng = np.random.default_rng(seed)
        out = {}
        out["branch"] = branching_coral(seed)
        out["branch2"] = branching_coral(seed + 7, .7)
        out["gs"] = G.gray_scott(120, steps=2200, seed=seed)
        # sea fan: planar DLA from a point at the bottom, walkers released on an arc above
        Hf, Wf = 120, 140
        sm = np.zeros((Hf, Wf), bool)
        sm[0, Wf // 2] = True

        def spawn(r_, k):
            a = r_.uniform(.15, math.pi - .15, k)
            R = r_.uniform(.6, 1.0, k) * Hf * .95
            y = np.clip((R * np.sin(a)).astype(int), 0, Hf - 1)
            x = np.clip((Wf / 2 + R * np.cos(a)).astype(int), 0, Wf - 1)
            return np.stack([y, x], 1)
        cells, par, _ = G.dla2d(sm, 1400, walkers=2500, seed=seed + 2, spawn=spawn, max_iter=5000)
        out["fan"] = (cells, par, Hf, Wf)
        return out

    @staticmethod
    def prepare(spec):
        res = cached(("reef",) + key(spec), lambda: Reef.sim(spec))
        return dict(height=.9, aspect=2.0, res=res)

    @staticmethod
    def parts(spec, col, inst):
        res = Reef.prepare(spec)["res"]
        c1 = col if col is not None else CORAL_COLS[0]
        out = []
        # branching coral, centre back
        for nm, off, cc in (("branch", (-.05, 0, .25), c1), ("branch2", (.62, 0, .05), CORAL_COLS[1] if col is None else jitter(col, np.random.default_rng(1)))):
            nodes, parent, r = res[nm]
            lines, radii = tree_tubes(nodes + np.array(off), parent, r)
            tips = nodes[np.bincount(parent[parent >= 0], minlength=len(parent)) == 0] + np.array(off)
            f = Fd.tubes(lines, radii, k=6)
            tipf = Fd.spheres(tips, .028)
            out.append(Part(lambda p, f=f, t=tipf: np.minimum(f(p), t(p)), cc, spec=.25, rough=.7, tex="pores", sss=.3))
        # brain coral dome with reaction-diffusion grooves, front left
        Vg = res["gs"]
        n = Vg.shape[0]
        cen, R = np.array([-.55, 0, -.15]), .3

        def groove(q):
            v = q - cen
            l1 = np.abs(v).sum(1) + 1e-9
            # hemi-octahedral map of the direction onto the square (low distortion on a dome)
            u_ = (v[:, 0] / l1 * .5 + .5) * (n - 1)
            w_ = (v[:, 2] / l1 * .5 + .5) * (n - 1)
            iu = np.clip(u_.astype(int), 0, n - 2)
            iw = np.clip(w_.astype(int), 0, n - 2)
            fu, fw = u_ - iu, w_ - iw
            return (Vg[iw, iu] * (1 - fu) * (1 - fw) + Vg[iw, iu + 1] * fu * (1 - fw) + Vg[iw + 1, iu] * (1 - fu) * fw
                    + Vg[iw + 1, iu + 1] * fu * fw)

        def brain(p):
            d = S.ellipsoid(p, V(*cen), V(R, R * .8, R))
            return np.maximum(d + .045 * np.clip(groove(p) * 3, 0, 1), -p[:, 1]) * .6

        def brain_tex(q, base, seed):
            g = np.clip(groove(q) * 3, 0, 1)[:, None]
            return lin((214, 190, 110)) * (1 - g) + lin((150, 120, 60)) * g
        out.append(Part(brain, (214, 190, 110), spec=.2, rough=.8, tex=brain_tex))
        # sea fan, right back, in a plane facing the camera
        cells, par, Hf, Wf = res["fan"]
        s = .9 / Hf
        # rule: a sea fan is a tall flat fan: the half-disc DLA cluster is stretched upward (fans grow into the current)
        P3 = np.stack([(cells[:, 1] - Wf / 2) * s * .55 + .35, cells[:, 0] * s * 1.25 + .05, np.full(len(cells), .45)], 1)
        rr = np.clip(G.pipe_radii(par, s * .45, 2.6), 0, s * 2.5)
        lines, radii = tree_tubes(P3, par, rr)
        out.append(Part(Fd.tubes(lines, radii, k=6), CORAL_COLS[2] if col is None else jitter(col, np.random.default_rng(2), .2), spec=.2, rough=.7))
        # rocks under it all
        rock = lambda p: S.ellipsoid(p, V(.0, -.02, .1), V(1.0, .12, .55)) + .03 * (S.fbm(p * 6, 3) - .5)
        out.append(Part(rock, (150, 140, 120), rough=.9, tex="stone"))
        return out


# ---------------------------------------------------------------- pouring
@kind("pour")
class Pour:
    @staticmethod
    @timed("fluid: pour stream")
    def sim(spec):
        host = spec["host"]
        Hj = item_height(host)
        hp, asp = model_parts(host, None)
        hu = union(hp)
        a = max(asp, 1)
        lo, hi, pts = bbox(hu, (-a, -.1, -a), (a, 1.3, a), 36)
        # rule: the spout is on the side opposite the handle: the handle sticks out further at mid height
        mid = pts[(pts[:, 1] > .3) & (pts[:, 1] < .7)]
        handle_right = mid[:, 0].max() > -mid[:, 0].min()
        sx = -1 if handle_right else 1
        top = pts[pts[:, 1] > hi[1] - .08]
        lip = top[np.argmax(top[:, 0] * sx)]
        tilt = .85 * sx * -1
        Rt = Fd.rot("z", tilt)
        # jug placed high on the left (held off-frame), glass on the ground below the spout
        tj = np.array([0, 0, 0.0])
        lipw = Rt @ lip * Hj
        # stream: ballistic from the lip, initial speed along the spout direction
        v = np.array([sx * .55, -.15, 0])
        x = lipw.copy()
        pts_, rad = [], []
        r0, v0 = .009, np.linalg.norm(v)
        dt = .004
        glass_h = .14
        # put the glass so the stream lands in it
        path = []
        xx, vv = x.copy(), v.copy()
        while True:
            path.append(xx.copy())
            vv = vv + np.array([0, -9.81, 0]) * dt
            xx = xx + vv * dt
            if xx[1] < -10:
                break
            if len(path) > 2000:
                break
            if xx[1] < lipw[1] - .45:
                break
        path = np.array(path)
        # the glass's water level sits ~0.32 m below the lip
        drop = .3
        land = path[np.argmin(np.abs(path[:, 1] - (lipw[1] - drop)))]
        sel = path[:, 1] >= land[1]
        stream = path[sel]
        speeds = np.sqrt(v0 ** 2 + 2 * 9.81 * np.maximum(lipw[1] - stream[:, 1], 0))
        # rule: continuity: a falling stream speeds up, so it gets thinner (r ~ v^-1/2)
        rad = r0 * (v0 / speeds) ** .5
        rng = np.random.default_rng(spec.get("seed", 0))
        # droplets thrown up where the stream meets the water
        dro = []
        for k in range(14):
            ang = rng.uniform(0, 2 * math.pi)
            sp = rng.uniform(.3, .9)
            vel = np.array([math.cos(ang) * sp * .5, sp, math.sin(ang) * sp * .5])
            tt = rng.uniform(.02, .12)
            dro.append(land + vel * tt + .5 * np.array([0, -9.81, 0]) * tt * tt)
        return dict(Rt=Rt, Hj=Hj, stream=stream, rad=rad, land=land, drops=np.array(dro), glass_h=glass_h, lo=lo, hi=hi)

    @staticmethod
    def prepare(spec):
        res = cached(("pour",) + key(spec), lambda: Pour.sim(spec))
        land = res["land"]
        gb = land[1] - res["glass_h"] * .75   # glass bottom
        res["gb"] = gb
        top = res["Hj"] * 1.25 - gb
        xs = [-.25 * res["Hj"], land[0] + .07]
        return dict(height=float(top), aspect=float((max(xs) - min(xs)) / top), res=res)

    @staticmethod
    def parts(spec, col, inst):
        P = Pour.prepare(spec)
        res = P["res"]
        gb = res["gb"]
        sN = 1 / P["height"]
        cx = (-.25 * res["Hj"] + res["land"][0] + .07) / 2
        sh = np.array([-cx, -gb, 0])
        hp, _ = model_parts(spec["host"], spec.get("host_color"))
        out = moved(hp, res["Rt"], sh * sN, res["Hj"] * sN)
        water = col if col is not None else (200, 225, 240)
        st = (res["stream"] + sh) * sN
        out.append(Part(Fd.tubes([st], [res["rad"] * sN], k=4), water, spec=1.0, rough=.03, glass=.9, ior=1.33))
        out.append(Part(Fd.spheres((res["drops"] + sh) * sN, .004 * sN), water, spec=1.0, rough=.03, glass=.9, ior=1.33))
        L = (res["land"] + sh) * sN
        gh = res["glass_h"] * sN
        gr = .04 * sN
        gx, gz = L[0], L[2]
        shell = lambda p: np.maximum(S.cylinder(p, V(gx, gh / 2, gz), gr, gh / 2, .002 * sN),
                                     -S.cylinder(p, V(gx, gh / 2 + .006 * sN, gz), gr - .003 * sN, gh / 2))
        wat = lambda p: S.cylinder(p, V(gx, (L[1] + .006 * sN) / 2, gz), gr - .0035 * sN, (L[1] - .006 * sN) / 2 + .0001)
        out.append(Part(shell, (235, 245, 250), spec=1.0, rough=.02, glass=1.0, ior=1.5))
        out.append(Part(wat, water, spec=1.0, rough=.05, glass=.9, ior=1.33))
        # a ring of foam where the stream enters
        out.append(Part(lambda p: S.torus(p, V(L[0], L[1], L[2]), .012 * sN, .003 * sN), (245, 250, 255), rough=.6))
        return out


# ---------------------------------------------------------------- splash in a puddle
def wave_ripples(n=110, steps=170, seed=0, c=.45, damp=.996, src=None):
    """2D wave equation on the puddle after a drop hit at the centre (Gaussian dent), reflecting puddle edge"""
    yy, xx = np.mgrid[0:n, 0:n] / (n - 1) * 2 - 1
    rr = np.hypot(xx, yy)
    u = -np.exp(-(rr / .05) ** 2)
    up = u.copy()
    mask = rr < .97
    for _ in range(steps):
        lap = np.roll(u, 1, 0) + np.roll(u, -1, 0) + np.roll(u, 1, 1) + np.roll(u, -1, 1) - 4 * u
        un = (2 * u - up + c * c * lap) * damp
        un[~mask] = 0
        up, u = u, un
    return u, rr


@kind("splash")
class Splash:
    @staticmethod
    @timed("fluid: splash crown + ripples")
    def sim(spec):
        rng = np.random.default_rng(spec.get("seed", 0))
        u, rr = wave_ripples(seed=spec.get("seed", 0))
        # crown: K jets on a ring, leaning out, each ending in a droplet; a thin sheet joins their feet
        K = 20
        Rc = .07
        jets = []
        for k in range(K):
            a = 2 * math.pi * (k + rng.uniform(-.25, .25)) / K
            hgt = rng.uniform(.07, .12)
            lean = rng.uniform(.25, .45)
            base = np.array([Rc * math.cos(a), 0, Rc * math.sin(a)])
            tip = base + np.array([math.cos(a) * hgt * lean, hgt, math.sin(a) * hgt * lean])
            jets.append((base, tip))
        drops = []
        for k in range(26):
            # rule: droplets pinch off the jet tips and fly outward on ballistic arcs
            a = rng.uniform(0, 2 * math.pi)
            t = rng.uniform(.03, .1)
            vel = np.array([math.cos(a) * rng.uniform(.6, 1.2), rng.uniform(.9, 1.6), math.sin(a) * rng.uniform(.6, 1.2)])
            p0 = np.array([Rc * math.cos(a), .08, Rc * math.sin(a)])
            pos = p0 + vel * t + .5 * np.array([0, -9.81, 0]) * t * t
            if pos[1] > .01:
                drops.append(pos)
        return dict(u=u, jets=jets, drops=np.array(drops), Rp=.42)

    @staticmethod
    def prepare(spec):
        res = cached(("splash",) + key(spec), lambda: Splash.sim(spec))
        return dict(height=.2, aspect=4.5, res=res)

    @staticmethod
    def parts(spec, col, inst):
        res = Splash.prepare(spec)["res"]
        s = 1 / .2
        Rp = res["Rp"]
        water = col if col is not None else (190, 215, 230)
        u = res["u"]
        Hs = u / (np.abs(u).max() + 1e-9) * .006
        hf = Fd.heightfield(Hs * s, -Rp * s, Rp * s, -Rp * .7 * s, Rp * .7 * s, base=.004 * s,
                            mask=lambda p: (np.hypot(p[:, 0] / (Rp * s), p[:, 2] / (Rp * .7 * s)) - .97) * Rp * .5 * s)
        surf = Part(hf, water, spec=1.0, rough=.04, glass=.85, ior=1.33)
        mud = Part(lambda p: S.ellipsoid(p, V(0, -.02 * s, 0), V(Rp * 1.08 * s, .024 * s, Rp * .76 * s)), (70, 62, 55), rough=.4, spec=.6)
        jets = []
        rad = []
        for b, t in res["jets"]:
            jets.append(np.array([b, (b + t) / 2 + np.array([0, .005, 0]), t]) * s)
            rad.append(np.array([.006, .004, .003]) * s)
        crown_sheet = lambda p: np.maximum(np.abs(np.hypot(p[:, 0], p[:, 2]) - .072 * s) - .0025 * s,
                                           np.maximum(p[:, 1] - .035 * s, -p[:, 1]))
        jf = Fd.tubes(jets, rad, k=4)
        tips = np.array([t for _, t in res["jets"]]) * s + np.array([0, .008 * s, 0])
        allf = lambda p: np.minimum(np.minimum(jf(p), crown_sheet(p)), Fd_spheres(p))
        Fd_spheres = Fd.spheres(np.concatenate([tips, res["drops"] * s]), .0055 * s)
        return [mud, surf, Part(allf, water, spec=1.0, rough=.03, glass=.8, ior=1.33, k=.0)]


# ---------------------------------------------------------------- smoke / steam on a host
def curl_noise(P, t, seed, scale):
    """divergence-free velocity from the curl of a noise vector potential (finite differences)"""
    e = .02
    q = P / scale + np.array([0, -t * .3, 0])
    def pot(x, k):
        return S.noise3(x, seed + k)
    out = np.zeros_like(P)
    for i, (a, b) in enumerate(((1, 2), (2, 0), (0, 1))):
        ea, eb = np.zeros(3), np.zeros(3)
        ea[a] = eb[b] = e
        out[:, i] = ((pot(q + ea, b) - pot(q - ea, b)) - (pot(q + eb, a) - pot(q - eb, a))) / (2 * e)
    return out


def rise(n=420, T=5.0, seed=0, buoy=.5, wind=(.12, 0, 0), spread=.03, turb=.35, scale=.25, grow=.11, r0=.03, life=None):
    """particles released from the origin over time T, carried by buoyancy + wind + curl noise. Returns positions
    (n,3), radii, opacity (0..1) at the end, in metres."""
    rng = np.random.default_rng(seed)
    birth = np.sort(rng.uniform(0, T, n))
    X = rng.normal(0, spread, (n, 3)) * [1, .2, 1]
    dt = T / 120
    alive = np.zeros(n, bool)
    t = 0.0
    W = np.array(wind)
    for k in range(120):
        t += dt
        alive = birth <= t
        if not alive.any():
            continue
        age = t - birth[alive]
        v = np.array([0, buoy, 0]) * np.exp(-age * .25)[:, None] + W * np.clip(age, 0, 1.5)[:, None] + \
            turb * curl_noise(X[alive], t, seed, scale) * np.clip(age * 1.5, .2, 1)[:, None]
        X[alive] += v * dt
    age = np.maximum(T - birth, 0)
    rad = r0 + grow * age
    life = life or T
    op = np.clip(1 - age / life, 0, 1) ** 1.3 * np.clip(age * 4, 0, 1)
    return X, rad, op


@kind("fx")
class Fx:
    """a host model + a non-solid effect above it; the 3D post pass and the pixel draw read obj.sim_fx"""

    @staticmethod
    @timed("particles: smoke/steam")
    def sim(spec):
        host = spec["host"]
        hp, asp = model_parts(host, None)
        a = max(asp, 1)
        lo, hi, pts = bbox(union(hp), (-a, -.1, -a), (a, 1.4, a), 40)
        top = pts[pts[:, 1] > hi[1] - .025]
        src = top.mean(0)
        src[1] = hi[1]
        Hh = item_height(host)
        if spec["fx"] == "steam":
            X, r, op = rise(n=260, T=2.2, seed=spec.get("seed", 0), buoy=.22, wind=(.01, 0, 0), spread=.012 * 1, turb=.08,
                            scale=.05, grow=.035, r0=.012, life=2.2)
            col = (245, 245, 250)
        else:
            X, r, op = rise(n=420, T=7.0, seed=spec.get("seed", 0), buoy=.9, wind=(.35, 0, .05), spread=.12, turb=.5,
                            scale=.8, grow=.35, r0=.15, life=8.0)
            col = (150, 148, 150) if spec["fx"] == "smoke" else (60, 60, 64)
        # into the host's model frame (height 1 = host height)
        X = X / Hh + src
        return dict(X=X, r=r / Hh, op=op, col=col, src=src)

    @staticmethod
    def prepare(spec):
        res = cached(("fx",) + key(spec), lambda: Fx.sim(spec))
        from pydraw.registry import CONCEPTS
        c = CONCEPTS.get(spec["host"], {})
        return dict(height=c.get("height", 1.0), aspect=c.get("aspect", 1.0), res=res)

    @staticmethod
    def parts(spec, col, inst):
        hp, _ = model_parts(spec["host"], col)
        return list(hp)
