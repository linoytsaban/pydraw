"""The mouth as one SDF sculpt (wave 17 features lane), neutral and closed. Rules from
docs/research17/units/nose_mouth_ear.md section 2 (M1-M20). Unit U = brow line to nose base; origin = the subnasale
(nose base), y up, z forward, +x the subject's left.

  muzzle    everything is modelled on a vertical cylinder (the dental arch, a "bloated tuna can") and wrapped back on
            it, so the corners recede and sit back .15 U from the centre [M1, M2, M10]
  upper lip three masses: two long wings and the heart-shaped tubercle, flatter and more angular [M3]
  lower lip two rounder lobes, taller than the upper (upper : lower vermilion 1 : 1.6) [M3, M5]
  slit      the mouth line, a thin carve, the darkest line, darkest at the corners; slightly lower at the corners [M8]
  corners   a dark pit with the modiolus bump beside it (soft outer edge, sharp inner) [M9]
  philtrum  two pillars from the columella to the bow with a concave groove between them; the skin of the upper lip
            set at an angle to the red [M12]
  under lip the skin slopes back into the mentolabial groove, then the chin mound with two lateral lobes and the
            under-lip arch in shadow [M14]; profile reads as a staircase of three planes [M11]
  placement slit at the base + U/3, corners under the pupils (half width .37 U) [M6, M7]
  fold      the nasolabial fold runs from the wing out and down, OUTSIDE the corner, faint [M15] (study context only)

Mouth(context=True) is the study part, a cast of the lower face; on a head the head lane's muzzle supplies the cheeks
and chin. Knob: PYDRAW_EXP mouthsculpt=0 is read by callers that place it."""
import numpy as np

from .featkit import (FeaturePart, U_ADULT, length, smin, smax, sphere, ellipsoid, round_cone, sabs, smoothstep,
                      SKIN, LIP, MOUTH)
from .core import Sculpt

P0 = dict(slit_y=-0.335, half_w=0.37, arch_r=0.55, front=0.04, upper_h=0.057, lower_h=0.08, tubercle=1.0, fullness=1.0,
          fem=0.0)


class _Mouth:
    def __init__(self, context=True, **kw):
        p = dict(P0)
        p.update(kw)
        self.p = p
        self.context = context
        self.R = p["arch_r"]
        self.zc = p["front"] - self.R          # the arch axis (the front of the arch is just ahead of the subnasale)
        self.S = self._sculpt()

    def cyl(self, q):
        """(s, y, r): arc length round the arch, height, distance out from the arch surface"""
        dz = q[:, 2] - self.zc
        rad = np.sqrt(q[:, 0] ** 2 + dz * dz)
        s = self.R * np.arctan2(q[:, 0], dz)
        return np.stack([s, q[:, 1], rad - self.R], -1)

    def uncyl(self, c):
        c = np.asarray(c, float).reshape(-1, 3)
        a = c[:, 0] / self.R
        rad = self.R + c[:, 2]
        return np.stack([rad * np.sin(a), c[:, 1], self.zc + rad * np.cos(a)], -1)

    _SPL = None

    def prof(self, y, s):
        """the skin of the muzzle in profile (r offset from the arch), a smooth spline: the upper-lip skin angled
        forward to the red, the mentolabial groove, the chin, then back under the jaw [M11, M12, M14]; the muzzle
        rounds back beyond the corners into the cheeks; the nasolabial fold is a faint dip outside the corner [M15]"""
        if _Mouth._SPL is None:
            from scipy.interpolate import CubicSpline
            ys = np.array([0.40, 0.15, 0.0, -0.20, -0.33, -0.45, -0.55, -0.66, -0.80, -0.93, -1.05, -1.2])
            rs = np.array([-0.10, -0.03, -0.005, 0.02, 0.005, -0.035, -0.07, -0.05, -0.012, -0.05, -0.17, -0.38])
            _Mouth._SPL = CubicSpline(-ys, rs, bc_type="natural")
        yc = np.clip(y, -1.2, 0.4)
        r = _Mouth._SPL(-yc)
        a = np.abs(s)
        if self.context:
            t = np.clip((0.04 - y) / 0.5, 0, 1)
            sx = 0.30 + 0.17 * t ** 1.3
            on = smoothstep(0.08, 0.0, y) * smoothstep(-0.62, -0.42, y)
            r = r - 0.008 * np.exp(-((a - sx) / 0.04) ** 2) * on
        return r

    def _sculpt(self):
        p = self.p
        m = p["half_w"]
        ys = p["slit_y"]
        S = Sculpt()
        C = self.cyl

        # the lower face as masses (Reilly muzzle oval on the face front, the chin box), the mentolabial groove carved
        if self.context:
            S.add(lambda q: ellipsoid(q, (0, -0.42, -1.07), (0.88, 1.15, 1.0)), 0.0, SKIN, None)

            def muzzle(q):
                c = C(q)
                d = (c[:, 2] - self.prof(c[:, 1], 0 * c[:, 0])) * 0.9
                d = smax(d, np.abs(c[:, 0]) - 0.5, 0.25)
                return smax(d, np.abs(c[:, 1] + 0.35) - 0.55, 0.25)
            S.add(muzzle, 0.18, SKIN, None)
            S.add(lambda q: ellipsoid(q, (0, -0.84, -0.19), (0.27, 0.2, 0.19)), 0.16, SKIN, None)
        # the mentolabial groove under the lower lip [M14]
        S.carve(lambda q: ellipsoid(C(q), (0, -0.55, 0.035), (0.2, 0.05, 0.07)), 0.07, None, None)
        # philtrum pillars [M12] (on a head the head's own muzzle surface carries them; only the groove is carved)
        for sg in ((-1, 1) if self.context else ()):
            S.add(lambda q, sg=sg: round_cone(C(q), (sg * 0.045, -0.04, -0.03), (sg * 0.068, -0.225, -0.008), 0.012,
                                              0.016), 0.02, SKIN, None)
        S.carve(lambda q: round_cone(C(q), (0, -0.05, 0.05), (0, -0.21, 0.068), 0.05, 0.06), 0.03, None, None)
        f = p["fullness"]
        uh, lh = p["upper_h"] * f, p["lower_h"] * f
        # the lips as two swept sections along the arch whose height and depth THIN TO NOTHING at the corners [M9]:
        # upper = two wings + the tubercle bump (3 masses), front plane turned DOWN; lower = two lobes (a dip at the
        # middle), front plane turned UP, taller (1 : 1.6) [M3, M5, M16]; they meet on the slit line (no gap)
        tb = p["tubercle"]
        S.add(lambda q: self._lip(C(q), upper=True), 0.014, LIP, None)
        S.add(lambda q: self._lip(C(q), upper=False), 0.014, LIP, None)

        # the slit [M8]: a thin carve that ENDS in the corner pits, the corners a little lower
        def slit(q):
            c = C(q)
            e = m * 0.86
            yy = self._slit_y(c[:, 0])
            t = np.clip(np.abs(c[:, 0]) / e, 0, 1)
            d = np.abs(c[:, 1] - yy) - 0.003 * (1 - 0.7 * t ** 2)
            d = np.maximum(d, np.abs(c[:, 0]) - e)
            return np.maximum(d, -c[:, 2] - 0.05)
        S.carve(slit, 0.003, MOUTH, None)
        # corners [M9]: a small dark pit where the red ends, the modiolus bump beside it
        for sg in (-1, 1):
            S.carve(lambda q, sg=sg: sphere(C(q), (sg * m * 0.93, ys - 0.014, -0.02), 0.02), 0.012, MOUTH, None)
            if self.context:     # on a head the head's own cheek carries the modiolus (an added bump stood off it)
                S.add(lambda q, sg=sg: ellipsoid(C(q), (sg * (m + 0.06), ys - 0.01, -0.06), (0.06, 0.09, 0.05)), 0.05,
                      SKIN, None)
        # chin mound with two lateral lobes [M14]

        if self.context:
            S.inter(lambda q: ellipsoid(q, (0, -0.45, -0.45), (0.85, 0.82, 0.8)), 0.1)
        return S

    def _slit_y(self, s):
        p = self.p
        m = p["half_w"]
        return p["slit_y"] - 0.014 * (s / m) ** 2 - 0.008 * np.exp(-(s / 0.06) ** 2)

    def _lip(self, c, upper=True):
        """one lip as an elliptic section swept along the arch: height h(s) and depth t(s) fall to 0 at the corners"""
        p = self.p
        m = p["half_w"]
        f = p["fullness"]
        s, y, r = c[:, 0], c[:, 1], c[:, 2]
        u = np.clip(np.abs(s) / m, 0, 1)
        taper = np.sqrt(np.clip(1 - u ** 2, 0, 1)) ** 0.8
        y0 = self._slit_y(s)
        if upper:
            # two wings and the tubercle: the height dips a little either side of the tubercle (the bow)
            # the bow: peaks where the philtral columns land, a shallow dip between; the tubercle bulges FORWARD
            h = p["upper_h"] * f * (1.0 + 0.16 * np.exp(-((np.abs(s) - 0.06) / 0.035) ** 2)
                                    - 0.1 * np.exp(-(s / 0.025) ** 2)) * taper
            t = (0.032 + 0.014 * p["tubercle"] * np.exp(-(s / 0.055) ** 2)) * f * taper + 0.004
            yc = y0 + h
            rc = -0.016 + 0.012 * taper
            k = -0.6                                  # the front turns down
        else:
            h = p["lower_h"] * f * (1.0 - 0.06 * np.exp(-(s / 0.05) ** 2)) * taper
            t = 0.036 * f * taper + 0.004
            yc = y0 - h
            rc = -0.024 + 0.012 * taper
            k = 0.45                                  # the front turns up
        dy, dr = y - yc, r - rc
        dr = dr - k * dy * 0.5                        # shear: the section leans so its front faces down / up
        hh, tt = np.maximum(h, 1e-3) + 0.002, np.maximum(t, 1e-3)
        d = (np.sqrt((dy / hh) ** 2 + (dr / tt) ** 2) - 1.0) * np.minimum(hh, tt)
        return np.maximum(d, np.abs(s) - m)

    @staticmethod
    def _lipmass(c, ctr, rad, tilt, face=0.0):
        """an ellipsoid in arch coordinates tilted in the s-y plane (the wings slope to the corners) and in the y-r
        plane (face < 0: the front turns down, the upper lip; face > 0: turns up, the lower lip) [M16]"""
        ca, sa = np.cos(tilt), np.sin(tilt)
        q = c - np.asarray(ctr, float)
        qq = np.stack([ca * q[:, 0] + sa * q[:, 1], -sa * q[:, 0] + ca * q[:, 1], q[:, 2]], -1)
        cf, sf = np.cos(face), np.sin(face)
        qq = np.stack([qq[:, 0], cf * qq[:, 1] - sf * qq[:, 2], sf * qq[:, 1] + cf * qq[:, 2]], -1)
        return ellipsoid(qq, (0, 0, 0), rad)

    def sdf(self, q):
        return self.S.eval(q)

    def mat(self, q):
        return self.post_mat(q, self.S.eval(q, True)[1])

    def post_mat(self, q, m):
        """the wet inner red right at the slit is the dark mouth line, not a lit (specular) lip [M8]"""
        c = self.cyl(q)
        near = (m == LIP) & (np.abs(c[:, 1] - self._slit_y(c[:, 0])) < 0.007)
        return np.where(near, np.int16(MOUTH), m).astype(np.int16)

    def paint(self, q, n, mat):
        col = np.full((len(q), 3), np.nan)
        c = self.cyl(q)
        p = self.p
        m = p["half_w"]
        dy = c[:, 1] - self._slit_y(c[:, 0])
        u = np.abs(c[:, 0]) / m
        lip = mat == LIP
        if lip.any():
            # value plan [M16, L3]: the upper red is a plane facing DOWN, one value darker and cooler; the lower red faces
            # up, lighter, with a soft light on its top-front; both darken into the wet slit and toward the corners
            up = dy[lip] > 0
            k = smoothstep(0.002, 0.045, np.abs(dy[lip]))
            corner = smoothstep(0.55, 0.95, u[lip])
            upper_c, lower_c = np.array([0.58, 0.30, 0.31]), np.array([0.80, 0.47, 0.44])
            base = np.where(up[:, None], upper_c[None], lower_c[None])
            v = (0.35 + 0.65 * k) * (1 - 0.35 * corner)
            lh = p["lower_h"] * p["fullness"]
            glow = (~up) * np.exp(-((-dy[lip] - 0.65 * lh) / (0.35 * lh)) ** 2) * (1 - corner) * 0.18
            col[lip] = base * v[:, None] + glow[:, None]
        mo = mat == MOUTH
        if mo.any():
            w = smoothstep(0.002, 0.008, np.abs(dy[mo]))[:, None]
            corner = smoothstep(0.75, 0.95, u[mo])[:, None]
            w = w * (1 - corner)                               # the corner pits are the darkest dots [L5, M9]
            col[mo] = np.array([0.10, 0.03, 0.03]) * (1 - w) + np.array([0.46, 0.22, 0.2]) * w
        return col

    def lines(self):
        p = self.p
        m, ys = p["half_w"], p["slit_y"]
        s = np.linspace(-m, m, 25)
        slit = self.uncyl(np.stack([s, ys - 0.012 * (s / m) ** 2, np.full_like(s, 0.03 - 0.03 * (s / m) ** 2)], -1))
        sl = np.linspace(-0.2, 0.2, 13)
        slit = self.uncyl(np.stack([s * 0.86, self._slit_y(s * 0.86), 0.022 * (1 - (s / m) ** 2)], -1))
        under = self.uncyl(np.stack([sl, np.full_like(sl, ys - 2.0 * p["lower_h"] - 0.02),
                                     np.full_like(sl, -0.02)], -1))
        return dict(lip_line=(slit, "lip", 2.0, True), under_lip=(under, "crease", 0.6, False))

    def landmarks(self):
        p = self.p
        m, ys = p["half_w"], p["slit_y"]
        cc = self.uncyl([(0, ys, 0.03), (m, ys - 0.012, -0.0), (-m, ys - 0.012, 0.0), (0, ys + 2 * p["upper_h"], 0.03),
                         (0, ys - 2 * p["lower_h"], 0.02), (0, -0.8, 0.03), (0, 0, 0)])
        return dict(slit_mid=cc[0], mouth_c=cc[0], corner_L=cc[1], corner_R=cc[2], mouth_L=cc[1], mouth_R=cc[2],
                    upper_top=cc[3], lower_bottom=cc[4], chin_front=cc[5], subnasale=cc[6])


class Mouth(FeaturePart):
    """the mouth as a core Part in metres (U = brow line to nose base)"""

    def __init__(self, context=True, U=U_ADULT, **params):
        m = _Mouth(context=context, **params)
        m.lo, m.hi = ((-0.88, -1.32, -1.3), (0.88, 0.4, 0.42)) if context else ((-0.5, -1.05, -0.4), (0.5, 0.1, 0.2))
        super().__init__(m, unit=U, side=1, name="mouth")
        p = m.p
        self.params = dict(U=U, half_w=p["half_w"] * U, slit_y=p["slit_y"] * U, upper_h=2 * p["upper_h"] * U,
                           lower_h=2 * p["lower_h"] * U, arch_r=p["arch_r"] * U)


def build(context=True, U=U_ADULT, **params):
    return Mouth(context=context, U=U, **params)
