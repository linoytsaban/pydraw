"""Features lane kit (wave 17, the atelier): what the eye, nose, mouth and ear sculpts share on top of depict's
pydraw.anatomy.core. Each feature is modelled in its OWN unit (the eye in W = lid-fissure width; nose, mouth and ear
in U = brow line to nose base, the Loomis unit) and wrapped by FeaturePart, which scales it to metres and speaks the
core Part interface (eval / bounds / landmarks / lines / albedo). Pure numpy, rules only, CPU.

Axes are core's: +y up, +z the way the face looks, +x = the subject's LEFT."""
import os
import numpy as np

from .core import (Part, Line, smin, smax, sphere, ellipsoid, round_cone, length, sabs, SKIN, LIP, SCLERA, IRIS,
                   PUPIL, LID, HAIR, BROW, TEETH, MOUTH, LASH, CORNEA, MAT)

F32 = np.float32
# adult sizes in metres: W = 25.8 mm (BOSCH, eye.md rule 3); U = head height / 3.5 (Loomis), head 0.23 m
W_ADULT = 0.0258
U_ADULT = 0.23 / 3.5


def _exp():
    return dict(kv.split("=") for kv in os.environ.get("PYDRAW_EXP", "").split(",") if "=" in kv)


def on(name):
    """wave knob: PYDRAW_EXP name=0 turns a feature rule off"""
    return _exp().get(name, "1") != "0"


def knob(name, default):
    v = _exp().get(name)
    return type(default)(v) if v is not None else default


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def rot_y(a):
    c, s = np.cos(a), np.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def rot_x(a):
    c, s = np.cos(a), np.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def rot_z(a):
    c, s = np.cos(a), np.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def tube_r(p, pts, radii):
    """a tapered tube along a polyline, a radius per point (union of exact round cones)"""
    d = None
    for i in range(len(pts) - 1):
        di = round_cone(p, pts[i], pts[i + 1], float(radii[i]), float(radii[i + 1]))
        d = di if d is None else np.minimum(d, di)
    return d


def bez3(ctrl, n=24):
    """points along a cubic Bezier"""
    c = np.asarray(ctrl, float)
    t = np.linspace(0, 1, n)[:, None]
    return (1 - t) ** 3 * c[0] + 3 * (1 - t) ** 2 * t * c[1] + 3 * (1 - t) * t * t * c[2] + t ** 3 * c[3]


class FeaturePart(Part):
    """a feature model (functions in its own unit) as a core Part in metres.
    model must offer: sdf(q) -> d, mat(q) -> int16, paint(q, n, mat) -> (n,3) or None, lo, hi (unit bounds),
    landmarks() -> {name: xyz}, lines() -> {name: (pts, kind, weight, redraw)}.
    side=-1 mirrors x (the right eye / ear). unit = metres per model unit."""

    def __init__(self, model, unit=1.0, side=1, name="feature"):
        self.model, self.u, self.side, self.name = model, float(unit), int(side), name
        self.S = np.array([side, 1.0, 1.0])
        lm = model.landmarks()
        self._lm = {k: np.asarray(v, float) * self.S * self.u for k, v in lm.items()}
        self._lines = {k: Line(np.asarray(pts, float) * self.S * self.u, kind, w, rd)
                       for k, (pts, kind, w, rd) in model.lines().items()}
        lo, hi = np.asarray(model.lo, float) * self.S, np.asarray(model.hi, float) * self.S
        self._b = (np.minimum(lo, hi) * self.u, np.maximum(lo, hi) * self.u)

    def _q(self, p):
        return np.asarray(p, float) * self.S / self.u

    def eval(self, p, want_mat=False):
        q = self._q(p)
        d = self.model.sdf(q) * self.u
        return (d, self.model.mat(q).astype(np.int16)) if want_mat else d

    def bounds(self):
        return self._b

    def albedo(self, P, N, mat):
        out = self.model.paint(self._q(P), np.asarray(N, float) * self.S, mat)
        return out

    def face_frame(self):
        return None
