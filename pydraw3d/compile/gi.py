"""Experimental one-bounce diffuse global illumination on top of the compiled scene (PYDRAW3D_EXP=compile=1,gi=K).

The ambient term of the numpy renderer is a hand-tuned stand-in: sky colour x (.5 + .5 Ny) x AO plus a ground-coloured
"bounce" from below. With the SDF in C, real light transport is affordable: K cosine-weighted rays per pixel gather
the sky and the sun/sky light re-emitted by whatever they hit (with that surface's colour: colour bleeding, real
occlusion, light from emissive parts). The estimate is denoised with a joint bilateral filter on the primary pass
(same object id, similar normal and depth), and anti-aliasing sub-samples reuse the filtered value of their pixel."""
import numpy as np

STATE = {}


def ground_albedo(place, studio, back, grounds, lin):
    if place == "table":
        return lin((150, 102, 64))
    if studio and place != "studio":
        return lin((160, 118, 80))
    if studio:
        return back * .95
    if place in ("water", "lake", "sea", "river"):
        return lin((30, 70, 90))
    return lin(grounds.get(place, grounds["field"])[0])


def _denoise(E, pix, ids, N, t, R, rad=3, sigma=2.0):
    n = R
    g = np.full((n * n, 3), np.nan)
    g[pix] = E
    gi = np.full(n * n, -9, np.int64)
    gi[pix] = ids
    gn = np.zeros((n * n, 3))
    gn[pix] = N
    gt = np.ones(n * n)
    gt[pix] = t
    g, gi, gn, gt = g.reshape(n, n, 3), gi.reshape(n, n), gn.reshape(n, n, 3), gt.reshape(n, n)
    P = rad
    gp = np.pad(np.nan_to_num(g), ((P, P), (P, P), (0, 0)))
    ip = np.pad(gi, P, constant_values=-9)
    np_ = np.pad(gn, ((P, P), (P, P), (0, 0)))
    tp = np.pad(gt, P, constant_values=1)
    acc = np.zeros((n, n, 3))
    ws = np.zeros((n, n))
    for dy in range(-rad, rad + 1):
        for dx in range(-rad, rad + 1):
            sl = (slice(P + dy, P + dy + n), slice(P + dx, P + dx + n))
            w = np.exp(-(dx * dx + dy * dy) / (2 * sigma * sigma)) * (ip[sl] == gi)
            w = w * np.clip((np_[sl] * gn).sum(-1), 0, 1) ** 16
            w = w * np.exp(-((tp[sl] - gt) / (.03 * gt)) ** 2)
            acc += w[..., None] * gp[sl]
            ws += w
    out = acc / np.maximum(ws, 1e-9)[..., None]
    return out.reshape(-1, 3), gi.reshape(-1)


def _pack(lights):
    return [list(np.asarray(p, float)) + list(np.asarray(c, float)) + [float(w), float(k), float(r)] for p, c, w, k, r in lights]


def indirect(ck, P, N, ids, t, pix, xs, ys, K, L, sun, sky, gnd, scl, tmax, R, ao=None, aok=.5, lights=()):
    """average incoming indirect radiance per point (n, 3). ao (the renderer's short-range AO) darkens it by
    (1 - aok) + aok * ao near contacts: the denoised K-ray estimate alone blurs contact occlusion away."""
    fac = np.array([.45, .42, .38])
    lt = _pack(lights)
    cm = (1 - aok) + aok * ao if ao is not None else 1.0
    if pix is not None:
        E = ck.gi(P, N, pix, K, L, sun, sky, gnd, fac, scl, tmax, lights=lt)
        full, gid = _denoise(E, pix, ids, N, t, R)
        STATE.update(grid=full, ids=gid, R=R)
        return full[pix] * (cm[:, None] if np.ndim(cm) else cm)
    # anti-aliasing sub-samples: the filtered value of the pixel they fall in, when it shows the same surface
    out = np.zeros((len(P), 3))
    need = np.ones(len(P), bool)
    if STATE.get("R") == R:
        xi = np.clip(np.floor(xs).astype(np.int64), 0, R - 1)
        yi = np.clip(np.floor(ys).astype(np.int64), 0, R - 1)
        k = yi * R + xi
        ok = STATE["ids"][k] == ids
        out[ok] = STATE["grid"][k[ok]]
        need = ~ok
    if need.any():
        seeds = (np.floor(xs[need] * 4).astype(np.int64) * 7919 + np.floor(ys[need] * 4).astype(np.int64) * 104729)
        out[need] = ck.gi(P[need], N[need], seeds, K, L, sun, sky, gnd, fac, scl, tmax, lights=lt)
    return out * (cm[:, None] if np.ndim(cm) else cm)
