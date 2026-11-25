"""Simulated composites -> 3D model parts (wave 12). Every builder returns a list of models.Part in the usual
local frame (base y = 0, height 1, centred on x = z = 0) plus the real size in metres, so the same result serves
the ray marcher (MODELS) and the pixel renderer (toon sprite of the same parts).

Simulations are cached by key: the pixel and 3D renderers, search previews and AA passes reuse one run."""
import copy
import math
import time
import numpy as np

from .. import sdf as S
from ..models import Part, V
from . import fields as Fd

CACHE = {}
TIMINGS = {}   # sim name -> list of seconds (bench/sim_timings.py reads it)


def timed(name):
    def deco(fn):
        def run(*a, **k):
            t = time.time()
            out = fn(*a, **k)
            TIMINGS.setdefault(name, []).append(time.time() - t)
            return out
        return run
    return deco


def cached(key, make):
    if key not in CACHE:
        CACHE[key] = make()
    return CACHE[key]


class _Inst:
    """a stand-in layout instance for building a model outside a scene"""
    def __init__(self, concept, word=None, k=0):
        self.concept, self.word, self.k = concept, word or concept, k
        self.attrs, self.facing, self.pose, self.color, self.material = {}, None, None, None, None
        self.x = self.y = 0.0
        self.h = self.w = 100.0


def get_model(concept):
    from ..models import MODELS
    if concept in MODELS:
        return MODELS[concept]
    try:
        from pydraw.open_vocab import family_model
        fm = family_model(concept)
    except Exception:
        fm = None
    if fm:
        MODELS[concept] = fm
    return fm


def model_parts(concept, col, k=0, word=None):
    m = get_model(concept)
    if m is None:
        return None, 1.0
    fn, asp = m
    try:
        parts = fn(col, _Inst(concept, word, k))
    except Exception:
        parts = fn(col, None)
    return list(parts), getattr(parts, "aspect", None) or asp


def union(parts):
    return Fd.union_fn(parts)


def bbox(fn, lo=(-1.5, -.2, -1.5), hi=(1.5, 1.6, 1.5), n=36):
    """axis box of the solid (d < 0) by grid sampling"""
    ax = [np.linspace(lo[j], hi[j], n) for j in range(3)]
    g = np.stack(np.meshgrid(*ax, indexing="ij"), -1).reshape(-1, 3)
    d = fn(g)
    cell = max((hi[j] - lo[j]) / (n - 1) for j in range(3))
    m = d < cell * .4
    if not m.any():
        return np.array(lo, float), np.array(hi, float), g[:0]
    return g[m].min(0), g[m].max(0), g[m]


def moved(parts, R, t, s=1.0, color=None):
    out = []
    for pt in parts:
        q = copy.copy(pt)
        q.fn = Fd.transformed(pt.fn, R, t, s)
        if color is not None:
            q.color = np.asarray(color, float)
        q.k = pt.k * s
        out.append(q)
    return out


def normalise(parts, lo, hi):
    """move / scale composite parts (built in metres) into the model frame; returns parts, height_m, aspect"""
    Hm = float(hi[1] - max(lo[1], 0.0))
    s = 1.0 / max(Hm, 1e-6)
    c = np.array([(lo[0] + hi[0]) / 2, 0.0, (lo[2] + hi[2]) / 2])
    out = moved(parts, np.eye(3), -c * s, s)
    return out, Hm, float(hi[0] - lo[0]) / Hm


def jitter(col, rng, k=.12):
    c = np.asarray(col, float)
    f = 1 + rng.uniform(-k, k)
    h = rng.uniform(-k, k) * 40
    return tuple(np.clip(c * f + np.array([h, -h * .3, -h * .5]) * .4, 0, 255))


def lin(c):
    return (np.asarray(c, float) / 255.0) ** 2.2


def instanced(items):
    """items: list of (parts in the item frame, R, t, s). Returns a few merged Parts (one per part slot) whose
    colour per copy comes from a texture callback that asks which copy a surface point belongs to."""
    nslot = max(len(it[0]) for it in items)
    out = []
    for j in range(nslot):
        sel = [it for it in items if len(it[0]) > j]
        fns = [it[0][j].fn for it in sel]
        f = Fd.instances(fns, [it[1] for it in sel], [it[2] for it in sel], [it[3] for it in sel], k=5 if len(sel) < 60 else 8)
        cols = np.array([lin(it[0][j].color) for it in sel])
        tex0 = sel[0][0][j].tex

        def tex(q, base, seed, _f=f, _c=cols, _t=tex0):
            c = _c[_f.which(q)]
            if _t is not None and not callable(_t):
                from .. import _texture_legacy
                return _texture_legacy(_t, q * 8, c, seed)
            return c * (0.96 + .08 * S.noise3(q * 40, seed)[:, None])
        pt = copy.copy(sel[0][0][j])
        pt.fn, pt.tex = f, tex
        pt.k = 0.0
        out.append(pt)
    return out
