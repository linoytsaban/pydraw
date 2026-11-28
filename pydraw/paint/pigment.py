"""Pigment colour (wave 15, paint lane): Kubelka-Munk mixing and glazing, numpy, per RGB channel.

Paint does not mix like light. A layer of pigment absorbs (K) and scatters (S); what we see is the reflectance R of the
pile of layers on the paper. Two rules from Kubelka-Munk (1931), as used by Curtis et al. 1997 for watercolour and
Haase-Meyer 1992 / Baxter 2004 for paint:

  opaque mixing   K/S of a mixture is the concentration-weighted sum of the K/S of its pigments; R_inf = 1 + q - sqrt(q^2 + 2q)
                  -> yellow + blue = green, any mix is darker and duller than the RGB average (no grey midpoint glow)
  glazing         a thin layer (K, S, thickness x) has its own reflectance R and transmittance T; over a substrate R2:
                  R = R1 + T1^2 R2 / (1 - R1 R2)  -> a glaze over a glaze darkens and deepens like watercolour

pigment_from(Rw, Rb) fits (K, S) to a colour seen over white (Rw) and over black (Rb) at unit thickness (Curtis 5.1):
transparent pigments have Rb << Rw, opaque ones Rb close to Rw.
All arrays: reflectance 0..1, last axis = RGB (or any broadcastable shape).
"""
import numpy as np

EPS = 1e-4


def ks(R):
    """K/S of an opaque layer of reflectance R"""
    R = np.clip(R, EPS, 1 - EPS)
    return (1 - R) ** 2 / (2 * R)


def r_inf(q):
    """reflectance of an infinitely thick layer with K/S = q"""
    q = np.maximum(q, 0)
    return 1 + q - np.sqrt(q * q + 2 * q)


def mix(colours, weights):
    """opaque Kubelka-Munk mix of reflectances (list of ...x3 arrays 0..1) with weights (scalars or ... arrays)"""
    tot = 0
    q = 0
    for c, w in zip(colours, weights):
        w = np.asarray(w, np.float32)
        if w.ndim and w.ndim < np.ndim(c):
            w = w[..., None]
        q = q + ks(c) * w
        tot = tot + w
    return r_inf(q / np.maximum(tot, 1e-6))


def mix2(a, b, t):
    """KM mix of a and b, t = amount of b (0..1, scalar or array)"""
    t = np.asarray(t, np.float32)
    if t.ndim and t.ndim < np.ndim(a):
        t = t[..., None]
    return r_inf(ks(a) * (1 - t) + ks(b) * t)


def pigment_from(Rw, Rb=None, opacity=.25):
    """(K, S) per channel of a pigment that looks Rw over white and Rb over black at thickness 1.
    Rb defaults to Rw * opacity (opacity small = transparent watercolour, ~.8 = opaque gouache)."""
    Rw = np.clip(np.asarray(Rw, np.float32), .02, .985)
    Rb = Rw * opacity if Rb is None else np.asarray(Rb, np.float32)
    Rb = np.clip(Rb, .005, Rw - .005)
    a = .5 * (Rw + (Rb - Rw + 1) / Rb)
    b = np.sqrt(np.maximum(a * a - 1, 1e-6))
    arg = (b * b - (a - Rw) * (a - 1)) / (b * (1 - Rw))
    arg = np.maximum(arg, 1 + 1e-5)
    S = np.arctanh(1 / arg) / b    # coth^-1(y) = atanh(1/y)
    K = S * (a - 1)
    return K.astype(np.float32), S.astype(np.float32)


def layer(K, S, x):
    """reflectance R and transmittance T of a pigment layer of thickness x (x broadcast against K)"""
    x = np.asarray(x, np.float32)
    if x.ndim and x.ndim < np.ndim(K):
        x = x[..., None]
    a = 1 + K / np.maximum(S, 1e-6)
    b = np.sqrt(np.maximum(a * a - 1, 1e-6))
    bsx = np.minimum(b * S * x, 30)
    sh, ch = np.sinh(bsx), np.cosh(bsx)
    c = a * sh + b * ch
    return sh / c, b / c


def over(R1, T1, R2):
    """composite a layer (R1, T1) over a substrate of reflectance R2 (Kubelka's optical compositing)"""
    return R1 + T1 * T1 * R2 / np.maximum(1 - R1 * R2, 1e-4)


def glaze(base, colour, x, opacity=.25):
    """paint a glaze of `colour` (its look over white at x = 1) with thickness x over the reflectance `base`"""
    K, S = pigment_from(colour, opacity=opacity)
    R, T = layer(K, S, x)
    return over(R, T, base)


def to_r(rgb):
    """0..255 sRGB -> linear-ish reflectance 0..1 (gamma 2.2: KM works on physical reflectance)"""
    return (np.clip(np.asarray(rgb, np.float32), 0, 255) / 255.0) ** 2.2


def to_rgb(R):
    return np.clip(R, 0, 1) ** (1 / 2.2) * 255.0
