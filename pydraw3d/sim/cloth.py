"""Mass-spring cloth (wave 12): towels and blankets draped over furniture, tablecloths, flags in the wind.

Position-based dynamics on a particle grid: Verlet integration, distance constraints (structural, shear, bending)
solved with vectorised Jacobi sweeps, collisions against any SDF (the host model) and the ground, friction on
contact, optional pinned particles and a wind field that pushes on the local cloth normal (pressure drag), with
gusts from moving noise so a flag ripples instead of standing out flat. Pure numpy.
"""
import math
import numpy as np

from .fields import grad


def grid(nu, nv, su, sv):
    """flat grid in the local (u, v) plane: vertices (nu*nv, 2) and triangles"""
    u = np.linspace(-su / 2, su / 2, nu)
    v = np.linspace(-sv / 2, sv / 2, nv)
    U, Vv = np.meshgrid(u, v, indexing="ij")
    idx = np.arange(nu * nv).reshape(nu, nv)
    a, b, c, d = idx[:-1, :-1].ravel(), idx[1:, :-1].ravel(), idx[1:, 1:].ravel(), idx[:-1, 1:].ravel()
    F = np.concatenate([np.stack([a, b, c], 1), np.stack([a, c, d], 1)])
    return np.stack([U.ravel(), Vv.ravel()], 1), F, idx


def _constraints(idx):
    nu, nv = idx.shape
    E = []
    for (di, dj), kind in (((1, 0), 0), ((0, 1), 0), ((1, 1), 1), ((1, -1), 1), ((2, 0), 2), ((0, 2), 2)):
        j0, j1 = max(0, -dj), nv - max(0, dj)
        a = idx[0:nu - di, j0:j1]
        b = idx[di:nu, j0 + dj:j1 + dj]
        E.append((a.ravel(), b.ravel(), kind))
    return E


def _vertex_normals(X, F):
    n = np.cross(X[F[:, 1]] - X[F[:, 0]], X[F[:, 2]] - X[F[:, 0]])
    vn = np.zeros_like(X)
    for j in range(3):
        np.add.at(vn, F[:, j], n)
    return vn / (np.linalg.norm(vn, axis=1, keepdims=True) + 1e-12)


def simulate(X0, F, idx, steps=400, dt=1 / 200., g=9.81, sdf=None, thick=.01, pins=None, wind=None, iters=9,
             stiff=(1.0, .8, .25), friction=.6, damp=.995, ground=0.0, seed=0, settle=True):
    """X0 (N,3) start positions; idx (nu,nv) grid index; sdf(p) obstacle; pins: index array (held fixed);
    wind(t, X, rng) -> (N,3) wind velocity. Returns final positions."""
    rng = np.random.default_rng(seed)
    X = X0.copy()
    P = X0.copy()
    E = _constraints(idx)
    rest = [np.linalg.norm(X0[a] - X0[b], axis=1) for a, b, _ in E]
    pinpos = X0[pins].copy() if pins is not None and len(pins) else None
    gv = np.array([0, -g, 0])
    quiet = 0
    for step in range(steps):
        V = (X - P) * damp
        P = X.copy()
        acc = np.broadcast_to(gv, X.shape).copy()
        if wind is not None:
            # rule: wind pushes along the cloth normal by the relative air speed across it (pressure drag), so
            # cloth turned edge-on to the wind feels nothing and the flag settles into travelling ripples
            W = wind(step * dt, X, rng)
            vn = _vertex_normals(X, F)
            rel = W - V / dt
            acc += 2.2 * (np.einsum("ij,ij->i", rel, vn))[:, None] * vn
        X = X + V + acc * dt * dt
        for it in range(iters):
            for (a, b, kind), r0 in zip(E, rest):
                d = X[b] - X[a]
                L = np.linalg.norm(d, axis=1) + 1e-12
                # rule: cloth barely stretches but bends freely (bending pairs are weak and only resist squashing)
                diff = (L - r0) / L
                if kind == 2:
                    diff = np.minimum(diff, 0)
                corr = d * (diff * .25 * stiff[kind])[:, None]
                # rule (speed): bincount scatter-add, several times faster than np.add.at
                N = len(X)
                for j in range(3):
                    X[:, j] += np.bincount(a, corr[:, j], N) - np.bincount(b, corr[:, j], N)
            if pinpos is not None:
                X[pins] = pinpos
            if sdf is not None:
                dd = sdf(X) - thick
                m = dd < 0
                if m.any():
                    X[m] -= grad(sdf, X[m]) * dd[m, None]
            low = X[:, 1] < ground + thick
            X[low, 1] = ground + thick
        # rule: friction: cloth resting on a surface keeps most of its position (it hangs, it does not slide off)
        if sdf is not None:
            touch = (sdf(X) - thick < thick * .6) | (X[:, 1] < ground + thick * 1.6)
            X[touch] = P[touch] + (X[touch] - P[touch]) * (1 - friction * .5)
        if settle and wind is None:
            mv = float(np.abs(X - P).max())
            quiet = quiet + 1 if mv < 2e-5 else 0
            if quiet > 20:
                break
    return X, step + 1


def drape(host_sdf, top, size, nu=44, nv=32, drop=.06, thick=.008, seed=0, yaw=0.0, g=9.81, steps=500, offset=(0, 0)):
    """a rectangle of cloth (size = (su, sv) in model units) released flat just above `top` (x, y, z) and left to
    fall onto the host. Returns (V, F)."""
    UV, F, idx = grid(nu, nv, *size)
    c, s = math.cos(yaw), math.sin(yaw)
    rng = np.random.default_rng(seed)
    X0 = np.stack([top[0] + offset[0] + UV[:, 0] * c - UV[:, 1] * s, np.full(len(UV), top[1] + drop),
                   top[2] + offset[1] + UV[:, 0] * s + UV[:, 1] * c], 1)
    # rule: a real throw is never perfectly flat: tiny random heights start the folds
    X0[:, 1] += rng.normal(0, .002, len(X0))
    X, n = simulate(X0, F, idx, steps=steps, sdf=host_sdf, thick=thick, g=g, seed=seed)
    return X, F, n


def flag(width=1.0, height=.66, nu=36, nv=24, wind_speed=6.0, steps=420, seed=0, g=9.81):
    """a flag pinned along its hoist (x = 0) in a gusty wind along +x. Returns (V, F) with the hoist on x = 0, the
    cloth's top edge at y = 0 (caller moves it up the pole)."""
    UV, F, idx = grid(nu, nv, width, height)
    X0 = np.stack([UV[:, 0] + width / 2, UV[:, 1] - height / 2, np.zeros(len(UV))], 1)
    X0[:, 2] += np.random.default_rng(seed).normal(0, .003, len(X0))
    pins = idx[0, :]

    def wind(t, X, rng):
        # rule: gusts are moving bands of faster air (travelling sine bands + noise) with a slight crosswind,
        # which is what makes a real flag ripple in travelling waves
        ph = X[:, 0] * 3.1 - t * 9.0
        gust = 1 + .35 * np.sin(ph) + .25 * np.sin(X[:, 1] * 4.3 + t * 5.0)
        W = np.zeros_like(X)
        W[:, 0] = wind_speed * gust
        W[:, 2] = wind_speed * .25 * np.sin(ph * .7 + 1.3)
        W[:, 1] = wind_speed * .05
        return W
    X, n = simulate(X0, F, idx, steps=steps, pins=pins, wind=wind, ground=-50, g=g, iters=10, damp=.99, seed=seed,
                    settle=False)
    return X, F, n
