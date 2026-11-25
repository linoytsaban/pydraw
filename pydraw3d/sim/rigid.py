"""Rigid things coming to rest (wave 12): piles, heaps, stacks, spills.

Two approximations, both settle to rest instead of being hand-placed:
  settle_spheres  position-based dynamics for round things (fruit, balls, stones): gravity, sphere-sphere contact
                  through a k-d tree, collision with any static SDF (a tipped basket, a bowl, the ground), Coulomb-ish
                  friction and rolling resistance. Things are released one after another from a source, so a heap
                  builds up the way a real one does (angle of repose from friction, not from a formula).
  drop_boxes      flat things (books, plates, boards) dropped one by one onto a height map: each comes to rest on
                  the highest point under its footprint; if its centre of mass is not over its support it tips over
                  the support edge until its free side touches what lies below (a toppled book in a pile).
Units are metres; y is up; the ground is y = 0.
"""
import math
import numpy as np
from scipy.spatial import cKDTree

from .fields import grad


def settle_spheres(radii, source, static=None, seed=0, steps=900, dt=1 / 240., interval=10, mu=.5, spread=.25,
                   v0=None, init=None, lift=True):
    """radii (n,): sphere radii; source(i, rng) -> spawn position (3,); static(p) -> SDF of fixed obstacles
    (None = only the ground); v0(i, rng) -> initial velocity; init: optional (n,3) start positions (all at once).
    Returns final positions (n,3) and the number of steps run."""
    rng = np.random.default_rng(seed)
    r = np.asarray(radii, float)
    n = len(r)
    x = np.zeros((n, 3))
    v = np.zeros((n, 3))
    live = np.zeros(n, bool)
    if init is not None:
        x[:] = init
        live[:] = True
        if v0 is not None:
            for i in range(n):
                v[i] = v0(i, rng)
    g = np.array([0, -9.81, 0])
    nxt = 0 if init is None else n
    rmax = float(r.max())
    quiet = 0
    for step in range(steps):
        cand = None
        if nxt < n and step % interval == 0:
            for _try in range(6):
                cand = source(nxt, rng)
                if lift or not live.any() or (np.linalg.norm(x[live] - cand, axis=1) >= 2.05 * rmax).all():
                    break
                cand = None if _try < 5 or step < interval * (nxt + 1) * 3 else cand
        if cand is not None:
            # rule: release the next thing from the source (a hand dropping fruit, a basket mouth) once the last
            # one has moved away, so they arrive one by one and pile up
            # rule: (spill) wait until the mouth is clear: a release into a neighbour would be flung out by
            # the overlap correction
            x[nxt] = cand
            if live.any() and lift:
                # rule: things are let go just above what has already piled up below the source
                near = np.linalg.norm((x[live] - x[nxt])[:, [0, 2]], axis=1) < 3 * rmax
                if near.any():
                    x[nxt, 1] = max(x[nxt, 1], float(x[live][near, 1].max()) + 2.5 * rmax)
            v[nxt] = v0(nxt, rng) if v0 is not None else rng.normal(0, spread * .2, 3) * [1, 0, 1]
            live[nxt] = True
            nxt += 1
        idx = np.nonzero(live)[0]
        if len(idx) == 0:
            continue
        xl, vl, rl = x[idx], v[idx], r[idx]
        vl = vl + g * dt
        xp = xl + vl * dt
        contact = np.zeros(len(idx), bool)
        for it in range(4):
            if len(idx) > 1:
                pairs = cKDTree(xp).query_pairs(2 * rmax, output_type="ndarray")
                if len(pairs):
                    a, b = pairs[:, 0], pairs[:, 1]
                    dv = xp[b] - xp[a]
                    dist = np.linalg.norm(dv, axis=1) + 1e-9
                    pen = rl[a] + rl[b] - dist
                    hit = pen > 0
                    if hit.any():
                        a, b, dv, dist, pen = a[hit], b[hit], dv[hit], dist[hit], pen[hit]
                        corr = (dv / dist[:, None]) * (pen * .5)[:, None]
                        np.add.at(xp, a, -corr)
                        np.add.at(xp, b, corr)
                        contact[a] = contact[b] = True
            if static is not None:
                d = static(xp) - rl
                m = d < 0
                if m.any():
                    nrm = grad(static, xp[m])
                    xp[m] -= nrm * d[m, None]
                    contact |= m
            low = xp[:, 1] < rl
            xp[low, 1] = rl[low]
            contact |= low
        # rule (position-level friction): whatever touches something keeps only part of its sideways motion this
        # step; the vertical part is free, so things still drop into the pockets between those below
        if contact.any():
            c = np.nonzero(contact)[0]
            xp[np.ix_(c, [0, 2])] = xl[np.ix_(c, [0, 2])] + (xp[np.ix_(c, [0, 2])] - xl[np.ix_(c, [0, 2])]) * (1 - mu)
        vn = (xp - xl) / dt
        # rule: friction and rolling resistance: things in contact lose most of their sliding speed each step,
        # which is what lets a heap keep a slope instead of spreading into a single layer
        vn[contact] *= (1 - mu * .5)
        vn *= .998
        # rule: position corrections must not turn into launch speeds (cap at a free fall of ~10 cm)
        sp = np.linalg.norm(vn, axis=1)
        vn[sp > 1.4] *= (1.4 / sp[sp > 1.4])[:, None]
        x[idx], v[idx] = xp, vn
        if nxt >= n:
            ke = float((vn ** 2).sum(1).max())
            quiet = quiet + 1 if ke < 1e-4 else 0
            if quiet > 30:
                break
    return x, step + 1


def _rect_mask(X, Z, cx, cz, hx, hz, yaw):
    c, s = math.cos(yaw), math.sin(yaw)
    u = (X - cx) * c + (Z - cz) * s
    w = -(X - cx) * s + (Z - cz) * c
    return (np.abs(u) <= hx) & (np.abs(w) <= hz)


def drop_boxes(dims, seed=0, mode="pile", disc=False, res=.004, extent=None, nest=1.0):
    """dims: list of (sx, sy, sz) full sizes (x long side, y thickness, z depth). mode 'stack' = neat (small
    offsets / turns), 'pile' = careless (big offsets, any turn, some topple). disc=True: round footprints (plates).
    Returns a list of poses (R 3x3 local->world, centre (3,)) and the height map."""
    rng = np.random.default_rng(seed)
    big = max(max(d[0], d[2]) for d in dims)
    ext = extent or big * 2.4
    n = int(ext / res)
    ax = (np.arange(n) + .5) * res - ext / 2
    X, Z = np.meshgrid(ax, ax)
    Hm = np.zeros((n, n))
    poses = []
    for k, (sx, sy, sz) in enumerate(dims):
        if mode == "stack":
            off = rng.normal(0, .025 * big, 2)
            yaw = rng.normal(0, .08) + (0 if disc else 0)
        else:
            # rule: a careless pile: each thing lands off-centre with any turn; the further up, the less room
            off = rng.normal(0, .22 * big, 2) * (1 - .4 * k / max(1, len(dims)))
            yaw = rng.uniform(0, math.pi)
        cx, cz = off
        if disc:
            m = (X - cx) ** 2 + (Z - cz) ** 2 <= (sx / 2) ** 2
        else:
            m = _rect_mask(X, Z, cx, cz, sx / 2, sz / 2, yaw)
        rest = float(Hm[m].max()) if m.any() else 0.0
        sup = m & (Hm > rest - .25 * sy - 1e-6)
        R = np.array([[math.cos(yaw), 0, -math.sin(yaw)], [0, 1, 0], [math.sin(yaw), 0, math.cos(yaw)]])
        tilt = 0.0
        if rest > 1e-6 and sup.any():
            sxs, szs = X[sup], Z[sup]
            scx, scz = sxs.mean(), szs.mean()
            u = np.array([cx - scx, cz - scz])
            un = np.linalg.norm(u)
            if un > 1e-6:
                u /= un
                reach = ((sxs - cx) * u[0] + (szs - cz) * u[1]).max()
                if reach < 0:
                    # rule: the centre of mass hangs past the support -> tip over the support edge until the free
                    # side meets what lies below (lands at an angle, the way books slump in a pile)
                    piv = np.array([cx, cz]) + u * reach
                    s_ = (X - piv[0]) * u[0] + (Z - piv[1]) * u[1]
                    beyond = m & (s_ > res)
                    if beyond.any():
                        drop = (rest - Hm[beyond]) / s_[beyond]
                        tilt = float(np.arctan(np.clip(drop.min(), 0, 1.2)))
                        tilt = min(tilt, .7)
                    ax_t = np.array([-u[1], 0, u[0]])   # horizontal tilt axis
                    # the free side (+u) goes down
                    Kx = np.array([[0, -ax_t[2], ax_t[1]], [ax_t[2], 0, -ax_t[0]], [-ax_t[1], ax_t[0], 0]])
                    Rt = np.eye(3) + math.sin(-tilt) * Kx + (1 - math.cos(-tilt)) * Kx @ Kx
                    R = Rt @ R
                    # rule: the pivot edge stays put; the centre drops by its distance from the pivot
                    dcen = -reach
                    cy = rest + sy / 2 * math.cos(tilt) - dcen * math.sin(tilt)
                    cxz = np.array([cx, cz]) - u * dcen * (1 - math.cos(tilt))
                    cx, cz = cxz
                    s2 = (X - piv[0]) * u[0] + (Z - piv[1]) * u[1]
                    top = rest + sy / math.cos(tilt) - np.maximum(s2, 0) * math.tan(tilt)
                    if disc:
                        m2 = (X - cx) ** 2 + (Z - cz) ** 2 <= (sx / 2) ** 2
                    else:
                        m2 = _rect_mask(X, Z, cx, cz, sx / 2 * math.cos(tilt) + 1e-9, sz / 2, yaw) | m
                    Hm = np.where(m2, np.maximum(Hm, top), Hm)
                    poses.append((R, np.array([cx, max(cy, sy / 2), cz]), tilt))
                    continue
        # rule: dished things (plates, bowls) nest: the next one sits inside the rim, so a stack rises by only
        # part of each one's height
        base = rest - (1 - nest) * sy if rest > 0 else rest
        Hm = np.where(m, base + sy, Hm)
        poses.append((R, np.array([cx, base + sy / 2, cz]), 0.0))
    return poses, Hm
