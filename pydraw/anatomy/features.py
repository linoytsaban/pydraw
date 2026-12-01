"""The features lane's assembly (wave 17): the eye x2, nose, mouth and ear x2 sculpted ONTO the head lane's head, each
placed and sized from the head's landmark dict (never a free number):

  eye    centre = eye_L/R (eyeball centre), W = _eye_w (Reilly fifth = lid-fissure width); the lids MELT into the skin
         round the head's carved socket (smooth union), the ball sits in the socket (hard union), brows painted on the
         skin in the eye's face space
  nose   root at nose_root; length, tip height and projection from nose_root / nose_tip / nose_base; U = brow -> nose base
  mouth  origin at the subnasale (nose_base); slit height from mouth_c, corners from mouth_L/R (width and how far they
         sit back give the dental-arch radius)
  ear    canal at ear_canal_L/R, length from ear_top/ear_bot

Every feature is composed on the head's distance field with its own smooth unions AND carves (nostrils, the mouth
slit and corners, the concha), so nothing is pasted on with a hard min except the eyeballs.
Knob: PYDRAW_EXP featsculpt=0 makes Face fall back to the head's own proxy features."""
import numpy as np

from .core import Part, Line, smin, smin_h, smax, SKIN, BROW, LID, LASH, SCLERA, IRIS, PUPIL
from .featkit import on

F32 = np.float32


def sculpt_compose(S, p, d0, m0):
    """run a Sculpt's ops starting from an existing surface (d0, m0) instead of empty space"""
    d, m = d0.astype(float).copy(), m0.copy()
    n = len(p)
    for kind, fn, k, mat, b in S.ops:
        if b is not None:
            from .core import length
            lb = length(p - b[0]) - b[1]
            need = (lb < d + k) if kind == "add" else ((lb < k - d) if kind == "carve" else np.ones(n, bool))
            if not need.any():
                continue
            e = lb.copy()
            e[need] = fn(p[need])
        else:
            e = fn(p)
        if kind == "add":
            dn, h = smin_h(e, d, k)
            m = np.where(h > .5, np.int16(mat), m)
            d = dn
        elif kind == "carve":
            dn = smax(d, -e, k)
            if mat is not None:
                m = np.where(-e > d, np.int16(mat), m)
            d = dn
        else:
            d = smax(d, e, k)
    return d, m


class _Placed:
    """one feature model placed in head units: q = (p - t) * S / u"""

    def __init__(self, kind, model, t, u, side=1, suffix=""):
        self.kind, self.model, self.t, self.u = kind, model, np.asarray(t, float), float(u)
        self.S = np.array([side, 1.0, 1.0])
        self.suffix = suffix
        lo, hi = np.asarray(model.lo, float), np.asarray(model.hi, float)
        c = (lo + hi) / 2
        self.c = c * self.S * self.u + self.t
        self.r = float(np.linalg.norm(hi - lo)) / 2 * self.u

    def q(self, p):
        return (np.asarray(p, float) - self.t) * self.S / self.u

    def out(self, x):
        return np.asarray(x, float) * self.S * self.u + self.t

    def near(self, p, slack=1.0):
        return np.linalg.norm(p - self.c, axis=1) < self.r * slack

    def compose(self, p, d, m):
        sel = self.near(p, 1.05)
        if not sel.any():
            return d, m
        q = self.q(p[sel])
        dd, mm = d[sel] / self.u, m[sel]
        if self.kind == "eye":
            dd, mm = self._eye(q, dd, mm)
        else:
            dd, mm = sculpt_compose(self.model.S, q, dd, mm)
            if hasattr(self.model, "post_mat"):
                mm = self.model.post_mat(q, mm)
        d = d.copy()
        m = m.copy()
        d[sel] = dd * self.u
        m[sel] = mm
        return d, m

    def _eye(self, q, d0, m0):
        E = self.model
        de = E.d_eye(q)
        up, lo, *_ = E.lids(q, de)
        lid = np.minimum(up, lo)
        car = E.d_car(q)
        # rule: the lids melt into the skin round the socket (small blend), the ball sits in the socket (hard)
        d1, h = smin_h(lid, d0, 0.07)
        d1 = smin(d1, car, 0.015)
        d2 = np.minimum(d1, de)
        own = (h > 0.5) | (de <= d1) | (car < d0)
        mm = np.where(own, E.mat(q), m0)
        # the brow is painted on whatever skin carries it (the head's brow ridge)
        bw = E.brow_w(q)
        mm = np.where((mm == SKIN) & (bw > 0.012), np.int16(BROW), mm)
        return d2, mm.astype(np.int16)


class Face(Part):
    """the head lane's head (head.Head, no proxies) with the features lane's sculpts on its landmarks.
    who: 'woman', 'man', 'old man', 'girl', ... (head.HeadParams.of); hair: a hair style for head's hair.py or None."""
    name = "face"

    def __init__(self, who="woman", hair=None, neck=True, parts=("eye", "nose", "mouth", "ear"), legible=0.0, **kw):
        """legible 0..1: for a head drawn small (body scale, < ~100 px tall) open the eye to the top of the research
        ranges (MRD1 .175 W, MRD2 .26 W), lift the brow a little (gap .44 W) and thin the lash, so the eye keeps its opening and a
        visible iris instead of a squinting slit (critic9 10:36). Off at 0 (portraits)."""
        from . import head as H
        from . import eye as E, nose as N, mouth as M, ear as A
        self.sculpt = on("featsculpt")
        self.head = H.Head(who, features=None, neck=neck, proxies=not self.sculpt, hair=hair)
        L = self.head.L
        self.L = L
        W = float(L["_eye_w"])
        brow_y = 0.5 * (float(L["brow_L"][1]) + float(L["brow_R"][1]))
        nb, nr, nt = L["nose_base"], L["nose_root"], L["nose_tip"]
        U = brow_y - float(nb[1])
        self.W, self.U = W, U
        self.fp = []
        if not self.sculpt:
            self._lm = dict(self.head._lm)
            self._lines = dict(self.head._lines)
            return
        fem = 1.0 - float(L["_sex"])
        if "eye" in parts:
            for side, sfx in ((1, "_L"), (-1, "_R")):
                lg = float(np.clip(legible, 0, 1)) if on("featlegible") else 0.0
                m = E._Eye(context=False, fem=fem, ball_r=min(0.5, float(L["_eye_r"]) / W),
                           mrd1=0.137 + 0.038 * lg, mrd2=0.23 + 0.03 * lg, brow_gap=0.40 + 0.04 * lg,
                           lash_t=0.022 * (1 - 0.3 * lg), crease=0.10 + 0.03 * lg)
                m._lines = m.build_lines()
                m.lo, m.hi = (-0.95, -0.62, -0.3), (0.95, 0.85, 0.62)
                self.fp.append(_Placed("eye", m, L["eye" + sfx], W, side, sfx))
        if "nose" in parts:
            length = (float(nr[1]) - float(nb[1])) / U
            m = N._Nose(context=False, length=length, base_dz=(float(nb[2]) - float(nr[2])) / U,
                        tip_up=(float(nt[1]) - float(nb[1])) / U, proj=(float(nt[2]) - float(nb[2])) / U * (1 - 0.12 * fem),
                        a=W * 0.5 / U * (1.1 - 0.14 * fem), bridge_w=0.62 - 0.1 * fem, ball_r=0.11 - 0.015 * fem,
                        wing_r=0.14 - 0.02 * fem)
            m.lo, m.hi = (-0.42, -length - 0.15, -0.35), (0.42, 0.2, 0.6)
            self.fp.append(_Placed("nose", m, nr, U))
        if "mouth" in parts:
            mc, ml = L["mouth_c"], L["mouth_L"]
            half = float(ml[0]) / U * 1.08       # corners toward the pupils (head's mouth_L is the skin corner)
            back = max((float(mc[2]) - float(ml[2])) / U, 0.05)
            R = (half * half + back * back) / (2 * back)
            m = M._Mouth(context=False, slit_y=(float(mc[1]) - float(nb[1])) / U, half_w=half, arch_r=R,
                         front=(float(mc[2]) - float(nb[2])) / U, fullness=0.8 + 0.08 * fem)
            m.lo, m.hi = (-half - 0.15, -0.75, -0.4), (half + 0.15, 0.1, 0.2)
            self.fp.append(_Placed("mouth", m, nb, U))
        if "ear" in parts:
            for side, sfx in ((1, "_L"), (-1, "_R")):
                et, eb = L["ear_top" + sfx], L["ear_bot" + sfx]
                ln = float(np.linalg.norm(et - eb)) / U
                m = A._Ear(context=False, length=ln)
                m.lo, m.hi = (-0.15, -0.6, -0.55), (0.45, 0.75, 0.3)
                self.fp.append(_Placed("ear", m, L["ear_canal" + sfx], U, side, sfx))
        # landmarks: the head's, plus each feature's (suffixed per side), lines: the features' drawn lines
        self._lm = dict(self.head._lm)
        self._lines = {}
        for f in self.fp:
            for k, v in f.model.landmarks().items():
                self._lm[k + f.suffix] = f.out(v)
            for k, (pts, kind, w, rd) in f.model.lines().items():
                self._lines[k + f.suffix] = Line(f.out(pts), kind, w, rd)

        self._snap_brows()

    def _snap_brows(self):
        """the brow lines lie ON the skin of this head: march each point from in front along -z to the surface"""
        for k, Ln in list(self._lines.items()):
            if Ln.kind != "brow":
                continue
            q = Ln.pts.copy()
            q[:, 2] = 0.8
            for _ in range(60):
                q[:, 2] -= self.eval(q) * 0.9
            q[:, 2] += 0.002
            self._lines[k] = Line(q, Ln.kind, Ln.weight, Ln.redraw)

    def eval(self, p, want_mat=False):
        p = np.asarray(p, F32)
        d, m = self.head.eval(p, True)
        if self.sculpt:
            d = d.astype(float)
            for f in self.fp:
                d, m = f.compose(p.astype(float), d, m)
        return (d.astype(F32), m) if want_mat else d.astype(F32)

    def bounds(self):
        return self.head.bounds()

    def albedo(self, P, N, mat):
        out = self.head.albedo(P, N, mat)
        out = np.full((len(P), 3), np.nan) if out is None else np.asarray(out, float)
        for f in self.fp:
            sel = f.near(P, 1.0)
            if not sel.any():
                continue
            c = f.model.paint(f.q(P[sel]), np.asarray(N[sel], float) * f.S, mat[sel])
            ok = np.isfinite(c).all(1)
            idx = np.nonzero(sel)[0][ok]
            out[idx] = c[ok]
        return out

    def face_frame(self):
        return self.head.face_frame()


def build(who="woman", **kw):
    return Face(who, **kw)
