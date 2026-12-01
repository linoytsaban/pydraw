"""The ear as one SDF sculpt (wave 17 features lane). Rules from docs/research17/units/nose_mouth_ear.md section 3
(E1-E11). Unit U = brow line to nose base (Loomis); origin = the ear canal; built for the LEFT ear (+x = out of the
head), y up, z forward; side=-1 mirrors it.

  plate     the auricle is a thin cupped plate whose outline is a big upper oval and a much smaller lobe [E5]
  helix     the outer rim, a tapered tube in a question-mark hook that starts INSIDE the concha (the crus) about half
            way up, runs up the front, over the top, down the back and fades into the lobe [E4]
  antihelix the Y inside the rim: a stem rising from above the antitragus, splitting into a wide soft upper branch and a
            thin sharp lower branch [E4]
  concha    the deep bowl in front of the antihelix that pushes the ear out from the head, the canal in it [E4, E7]
  tragus    the flap overhanging the canal from the front; the antitragus smaller, behind and below; the
            intertragic notch (the keyhole) between them [E4]
  lobe      the dot of the question mark, free of the cheek [E4, E5]
  size      length 1 U (top on the brow line, bottom on the nose base) [E1]; width .55 U [E11]
  tilt      the long axis leans back, parallel to the nose dorsum (about 15-20 deg) [E3]
  flare     the back of the ear stands out from the head (front view: a rotated oval, not a flat C) [E7]

Ear(context=True) is the study part: the ear on a slab of the side of the head. Knob: PYDRAW_EXP earsculpt=0 is
read by callers that place it."""
import numpy as np

from .featkit import (FeaturePart, U_ADULT, length, smin, smax, sphere, ellipsoid, round_cone, smoothstep, bez3,
                      tube_r, rot_x, rot_y, SKIN, MOUTH)
from .core import Sculpt

P0 = dict(length=1.0, width=0.55, tilt=17.0, flare=13.0, lobe=0.31, helix_r=0.042, fem=0.0)


class _Ear:
    def __init__(self, context=True, **kw):
        p = dict(P0)
        p.update(kw)
        self.p = p
        self.context = context
        L = p["length"]
        self.k = L                           # all flat-frame numbers below are fractions of the ear length
        self.Rt = rot_x(np.radians(-p["tilt"]))
        self.Rf = rot_y(np.radians(-p["flare"]))
        self.M = self.Rf @ self.Rt           # flat ear frame (c, b, -a) -> head-side frame
        w = p["width"] / 0.55
        k = self.k
        # the flat frame: a = back from the canal, b = up, c = out of the plate (the face of the ear)
        self.helix_path = bez3([(0.02, 0.06), (-0.10, 0.30), (0.02, 0.60), (0.22, 0.56)], 10)
        self.helix_path = np.concatenate([self.helix_path,
                                          bez3([(0.22, 0.56), (0.48 * w, 0.52), (0.50 * w, 0.12), (0.44 * w, -0.06)], 10)[1:],
                                          bez3([(0.44 * w, -0.06), (0.40 * w, -0.20), (0.34 * w, -0.26), (0.30, -0.30)], 6)[1:]])
        self.anti_stem = bez3([(0.27, -0.16), (0.33, -0.05), (0.32, 0.08), (0.27, 0.18)], 6)
        self.anti_up = bez3([(0.27, 0.18), (0.27, 0.28), (0.30, 0.36), (0.33, 0.42)], 5)
        self.anti_lo = bez3([(0.27, 0.18), (0.20, 0.25), (0.12, 0.30), (0.05, 0.32)], 5)
        self.S = self._sculpt()

    def flat(self, q):
        """head-side frame -> flat ear (a, b, c)"""
        e0 = q @ self.M                     # (M^T q) for row vectors
        return np.stack([-e0[:, 2], e0[:, 1], e0[:, 0]], -1) / self.k

    def unflat(self, f):
        f = np.asarray(f, float).reshape(-1, 3) * self.k
        e0 = np.stack([f[:, 2], f[:, 1], -f[:, 0]], -1)
        return e0 @ self.M.T

    def cup(self, a, b):
        """the plate is cupped: the rim stands further out than the middle"""
        return 0.05 * ((a - 0.2) ** 2 / 0.09 + (b - 0.1) ** 2 / 0.2)

    def outline(self, a, b):
        w = self.p["width"] / 0.55
        top = ellipsoid(np.stack([a, b, np.zeros_like(a)], -1), (0.2 * w, 0.13, 0), (0.27 * w, 0.43, 1.0))
        lr = 0.36 * self.p["lobe"]
        lobe = ellipsoid(np.stack([a, b, np.zeros_like(a)], -1), (0.19, -0.3, 0), (lr, lr * 1.02, 1.0))
        return smin(top, lobe, 0.08)

    def _sculpt(self):
        p = self.p
        S = Sculpt()
        F = self.flat
        k = self.k
        if self.context:
            # the side of the head (behind the jaw, E2) as a gently curved slab
            S.add(lambda q: ellipsoid(q, (-1.1, 0.0, -0.1), (1.12, 1.6, 1.4)), 0.0, SKIN, None)

        def plate(q):
            f = F(q)
            d2 = self.outline(f[:, 0], f[:, 1])
            c0 = self.cup(f[:, 0], f[:, 1])
            return smax(d2, np.abs(f[:, 2] - c0) - 0.022, 0.02) * k
        S.add(plate, 0.05 if self.context else 0.0, SKIN, None)
        # the root: the front of the ear and the back of the concha grow out of the head
        S.add(lambda q: ellipsoid(F(q), (0.06, 0.02, -0.06), (0.12, 0.3, 0.07)) * k, 0.06, SKIN, None)
        hr = p["helix_r"]
        n = len(self.helix_path)
        radii = hr * np.concatenate([np.linspace(0.25, 1.0, 6), np.ones(n - 12), np.linspace(1.0, 0.3, 6)])
        dive = np.concatenate([np.linspace(-0.05, 0.0, 6), np.zeros(n - 12), np.linspace(0.0, -0.03, 6)])

        def helix(q):
            # the rim is a flattened band curling forward, not a round tube: squash the tube across the plate
            f = F(q) * np.array([1.0, 1.0, 1.5])
            # the root dives into the concha as a ridge and the tail fades into the lobe (no bead ends)
            pts = np.array([(a, b, (self.cup(a, b) + 0.035 + dv) * 1.5) for (a, b), dv in zip(self.helix_path, dive)])
            return tube_r(f, pts, radii) * k / 1.5
        S.add(helix, 0.025, SKIN, None)

        def anti(q):
            f = F(q)
            mk = lambda path, r0, r1: tube_r(f, np.array([(a, b, self.cup(a, b) + 0.03) for a, b in path]),
                                             np.linspace(r0, r1, len(path)))
            d = smin(mk(self.anti_stem, 0.04, 0.045), mk(self.anti_up, 0.045, 0.034), 0.03)
            return smin(d, mk(self.anti_lo, 0.03, 0.016), 0.015) * k
        S.add(anti, 0.03, SKIN, None)
        # tragus and antitragus with the intertragic notch between [E4]
        S.add(lambda q: ellipsoid(F(q), (-0.045, -0.03, 0.055), (0.03, 0.085, 0.04)) * k, 0.045, SKIN, None)   # tragus: a flap
        S.add(lambda q: ellipsoid(F(q), (0.2, -0.18, 0.06), (0.06, 0.03, 0.03)) * k, 0.04, SKIN, None)
        # lobe: a soft pad, thicker than the rim [E5]
        lr = 0.36 * p["lobe"]
        S.add(lambda q: ellipsoid(F(q), (0.19, -0.31, 0.03), (lr * 0.95, lr * 0.95, 0.05)) * k, 0.03, SKIN, None)
        # concha: the deep bowl, the canal in it [E4]
        S.carve(lambda q: ellipsoid(F(q), (0.12, -0.03, 0.06), (0.13, 0.15, 0.085)) * k, 0.03, None, None)
        S.carve(lambda q: ellipsoid(F(q), (0.21, 0.27, 0.075), (0.08, 0.07, 0.03)) * k, 0.02, None, None)  # fossa
        S.carve(lambda q: sphere(F(q), (-0.005, -0.04, -0.03), 0.032) * k, 0.015, MOUTH, None)             # canal
        if self.context:
            S.inter(lambda q: ellipsoid(q, (-0.2, 0.0, -0.15), (0.6, 0.85, 0.75)), 0.08)
        return S

    def sdf(self, q):
        return self.S.eval(q)

    def mat(self, q):
        return self.S.eval(q, True)[1]

    def paint(self, q, n, mat):
        col = np.full((len(q), 3), np.nan)
        col[mat == MOUTH] = (0.3, 0.14, 0.12)
        # the ear is warmer / redder than the face (thin cartilage, blood) [Gurney zone]
        f = self.flat(q)
        r = np.sqrt(((f[:, 0] - 0.2) / 0.45) ** 2 + ((f[:, 1] - 0.08) / 0.68) ** 2)
        w = smoothstep(1.1, 0.7, r) * (mat == SKIN)
        s = w > 0.02
        skin, warm = np.array([0.93, 0.76, 0.64]), np.array([0.92, 0.68, 0.58])
        col[s] = skin[None] * (1 - w[s, None]) + warm[None] * w[s, None]
        return col

    def lines(self):
        pts = np.array([(a, b, self.cup(a, b) + 0.035 + 0.04) for a, b in self.helix_path])
        rim = self.unflat(pts)
        anti = np.array([(a, b, self.cup(a, b) + 0.06) for a, b in np.concatenate([self.anti_stem, self.anti_up[1:]])])
        t = np.linspace(-0.4, np.pi + 0.6, 14)
        concha = np.stack([0.12 + 0.13 * np.cos(t), -0.03 + 0.15 * np.sin(t), np.full_like(t, 0.02)], -1)
        return dict(ear_rim=(rim, "ear", 1.0, False), antihelix=(self.unflat(anti), "ear", 0.6, False),
                    concha=(self.unflat(concha), "ear", 0.5, False))

    def landmarks(self):
        u = self.unflat
        pts = u([(0.2, 0.57, 0.05), (0.19, -0.42, 0.03), (0.02, -0.04, 0.0), (-0.045, -0.03, 0.1), (0.19, -0.31, 0.06)])
        return dict(top=pts[0], bottom=pts[1], ear_top=pts[0], ear_bot=pts[1], ear_canal=pts[2], tragus=pts[3],
                    lobe=pts[4])


class Ear(FeaturePart):
    """the ear as a core Part in metres; side=+1 left ear (landmarks *_l), -1 right"""

    def __init__(self, side=1, context=True, U=U_ADULT, suffix=True, **params):
        m = _Ear(context=context, **params)
        m.lo, m.hi = ((-0.82, -0.88, -0.92), (0.42, 0.88, 0.62)) if context else ((-0.1, -0.55, -0.55), (0.4, 0.75, 0.25))
        super().__init__(m, unit=U, side=side, name="ear_" + ("l" if side > 0 else "r"))
        if suffix:
            sfx = "_l" if side > 0 else "_r"
            self._lm = {k + sfx: v for k, v in self._lm.items()}
            self._lines = {k + sfx: v for k, v in self._lines.items()}
        p = m.p
        self.params = dict(U=U, length=p["length"] * U, width_frac=p["width"] / p["length"], tilt=p["tilt"],
                           flare=p["flare"])


def build(side=1, context=True, U=U_ADULT, **params):
    return Ear(side=side, context=context, U=U, suffix=False, **params)
