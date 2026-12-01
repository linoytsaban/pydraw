"""The nose as one SDF sculpt (wave 17 features lane), neutral only. Rules from docs/research17/units/nose_mouth_ear.md
(section 1, rule ids N1-N17). Unit U = brow line to nose base (Loomis); a = half the alar width (= half the
intercanthal distance, N2).

  root      the glabella keystone: a small down-facing plane between the brows where the bridge meets the forehead [N5]
  bridge    three wedges [N4]: the bony wedge from the root widening to the break at half the length [N3] (the widest
            point of the bridge, a sharp ridge), then the cartilage wedge narrowing to the ball; built as tapered,
            flattened round cones so the top plane and two side planes read [N9]
  ball      two alar-cartilage domes on a soft mirror (no seam on the midline) [N6]
  wings     separate fatty masses on each side of the ball, set back from the septum, a wide top and thin side,
            hooking under [N7]; the alar crease where they meet the cheek
  nostrils  COMMA carves from below (an ellipse with a tail toward the tip), the darkest value of the nose [N8], on the
            nose-base-to-ear-base line [N12]; the columella between them
  underside the bottom plane faces down so it is in shadow under a top light; nothing outlines the nose [N13, check 1]
  length    root -> base = 1 U [N1], the tip .08 U above the base line, the tip projecting .33 U [table]

Nose(context=True) is the study part (a plaster cast of the mid-face so the side planes have a cheek to turn into);
on a head the head lane's face supplies that. Knob: PYDRAW_EXP nosesculpt=0 is read by callers that place it."""
import numpy as np

from .featkit import (FeaturePart, U_ADULT, length, smin, smax, sphere, ellipsoid, round_cone, sabs, smoothstep,
                      unit, rot_x, rot_y, SKIN, MOUTH)
from .core import Sculpt, rbox

P0 = dict(length=0.98, base_dz=0.06, a=0.24, tip_up=0.08, proj=0.36, bridge_w=0.62, ball_r=0.11, wing_r=0.14, nostril_len=0.12,
          dorsum=0.0, fem=0.0)


class _Nose:
    def __init__(self, context=True, **kw):
        p = dict(P0)
        p.update(kw)
        self.p = p
        self.context = context
        L, a = p["length"], p["a"]
        # landmarks in U, origin at the root (nasion), y up, z forward
        self.root = np.array([0.0, 0.0, 0.0])
        self.base = np.array([0.0, -L, p["base_dz"]])                 # subnasale
        self.tip = np.array([0.0, self.base[1] + p["tip_up"], self.base[2] + p["proj"]])
        self.brk = self.root + 0.5 * (self.tip - self.root) + np.array([0, 0, 0.035 + p["dorsum"]])  # bony/cartilage
        self.supra = self.root + 0.82 * (self.tip - self.root) + np.array([0, 0, 0.005])
        self.ala = np.array([a * 0.78, self.base[1] + 0.06, self.base[2] + 0.04])
        self.nostril = np.array([a * 0.3, self.base[1] - 0.015, self.base[2] + 0.13])
        self.S = self._sculpt()

    # bridge: a flattened round cone (wider than deep near the root, the side planes visible)
    def _bridge(self, q, a, b, ra, rb, flat=0.72):
        qq = q.copy()
        qq[:, 0] = q[:, 0] * flat
        return round_cone(qq, a, b, ra, rb) / max(flat, 1e-6) * flat

    def _profile(self, y):
        """dorsum z and top half-width along the nose height (root y=0 down to the tip): the bony wedge widens to the
        break at half the length (its widest, sharpest point), the cartilage wedge narrows to the ball [N3, N4]"""
        p = self.p
        yt = self.tip[1] + 0.06
        t = smin(np.maximum(y / yt, 0), 1.12, 0.25)      # smooth clamp: no seam where the ball takes over
        zr, zt = self.root[2], self.tip[2] - 0.05
        hump = 0.03 * np.exp(-((t - 0.5) / 0.16) ** 2) + p["dorsum"] * np.sin(np.pi * t)
        zd = zr + (zt - zr) * t ** 1.05 + hump
        w = p["bridge_w"] / 0.62
        tw = w * (0.045 + 0.03 * np.exp(-((t - 0.5) / 0.22) ** 2) - 0.008 * t)
        return zd, tw, t

    def _wedge(self, q):
        """the nose body as a wedge: a narrow top plane, two side planes sloping back to the cheeks, the under-plane
        tilting back up to the lip [N9]"""
        zd, tw, t = self._profile(q[:, 1])
        tanb = 0.62
        ax = sabs(q[:, 0], 0.02)
        side = ((ax - tw) - (zd - q[:, 2]) * tanb) / np.sqrt(1 + tanb * tanb)
        top = q[:, 2] - zd
        d = smax(side, top, 0.05)
        # the under-plane: from under the ball back up toward the face (columella-lip angle ~100 deg) [M19]
        yb = self.base[1] + 0.13 + (q[:, 2] - self.base[2]) * 0.1      # ends above the wings: the base is ball + wings + columella
        d = smax(d, yb - q[:, 1], 0.06)
        d = smax(d, q[:, 1] - 0.08, 0.1)                  # the root ends at the glabella
        if self.context:
            return smax(d, -0.08 - q[:, 2], 0.04)      # the wedge stops at the cast's face plane
        # on a head the wedge dives into the face, never wider than the wings [N2]
        d = smax(d, ax - self.p["a"] * 1.05, 0.06)
        return smax(d, -0.4 - q[:, 2], 0.06)

    def _sculpt(self):
        p = self.p
        a = p["a"]
        S = Sculpt()
        tip, base = self.tip, self.base
        if self.context:
            # the mid-face cast: a gently curved front plane, cheeks rounding back, the brow above
            S.add(lambda q: ellipsoid(q, (0, -0.5, -1.15), (1.05, 1.3, 1.15)), 0.0, SKIN, ((0, -0.5, -1.15), 1.35))
            S.add(lambda q: ellipsoid(q, (0, 0.28, -0.32), (0.95, 0.3, 0.38)), 0.3, SKIN, ((0, .28, -.32), 1.0))
            for s in (-1, 1):
                S.carve(lambda q, s=s: ellipsoid(q, (s * 0.38, -0.02, -0.05), (0.17, 0.14, 0.12)), 0.14, None,
                        ((s * .45, -.02, -.05), .3))
        S.add(self._wedge, 0.07 if self.context else 0.0, SKIN, ((0, -0.45, 0.15), 0.75))
        # ball: two alar domes on a soft mirror, the seam invisible (N6)
        br = p["ball_r"]

        def ball(q):
            m = q.copy()
            m[:, 0] = sabs(q[:, 0], 0.04)
            # a softened box (top + two side planes + the under-plane) over the two domes, not a sphere [N6, N9]
            c = tip + (0.03, -0.035, -br * 0.9)
            box = rbox(m, c, (br * 0.85, br * 0.8, br * 0.95), br * 0.55)
            return smin(box, ellipsoid(m, c, (br * 0.9, br * 0.85, br * 0.95)), 0.03)
        S.add(ball, 0.08, SKIN, (tip, 0.35))
        # columella from under the tip to the base
        S.add(lambda q: round_cone(q, tip + (0, -0.085, -0.08), base + (0, 0.03, 0.03), 0.04, 0.036), 0.03, SKIN,
              (base, 0.4))
        # wings (N7): set back from the septum, a wide top and thin side, hooking under
        wr = p["wing_r"]
        for s in (-1, 1):
            c = self.ala * (s, 1, 1)
            # flatter and longer, wrapping back to the cheek (its back end lower and further out)
            S.add(lambda q, c=c: ellipsoid(q, c + (s * 0.01, 0.005, -0.03), (wr * 0.9, wr * 0.62, wr * 1.35)), 0.12,
                  SKIN, (c, 0.35))
        # nostrils (N8): comma carves from below, long axis from the wing toward the tip, a tail curling in
        for s in (-1, 1):
            c = self.nostril * (s, 1, 1)
            R = rot_x(0.3)
            # kept inside the wing: never opens through the wing's side (profile shows no hole) [N8]
            S.carve(lambda q, c=c, R=R: smax(ellipsoid(q, c, (0.045, 0.045, p["nostril_len"] * 0.8), R),
                                             np.abs(q[:, 0]) - a * 0.5, 0.01), 0.012, MOUTH, (c, 0.2))
            tail = c + np.array([-s * 0.03, 0.004, 0.075])
            S.carve(lambda q, t=tail: ellipsoid(q, t, (0.02, 0.028, 0.055)), 0.01, MOUTH, (tail, 0.1))
        # alar crease: the wing sits in a groove against the cheek (on a head too)
        for s in (-1, 1):
            c = self.ala * (s, 1, 1) + (s * 0.16, 0.025, -0.07)
            S.carve(lambda q, c=c: ellipsoid(q, c, (0.025, 0.08, 0.05)), 0.05, None, (c, 0.15))
        if self.context:
            S.inter(lambda q: ellipsoid(q, (0, -0.45, -0.25), (0.9, 0.95, 0.9)), 0.08)
        return S

    def sdf(self, q):
        return self.S.eval(q)

    def mat(self, q):
        return self.S.eval(q, True)[1]

    def paint(self, q, n, mat):
        col = np.full((len(q), 3), np.nan)
        m = mat == MOUTH
        if m.any():
            # the nostril is the darkest value of the nose (N8): near-black red, darker deeper in
            depth = np.clip((q[m, 1] - self.base[1]) / 0.05, 0, 1)
            col[m] = np.array([0.20, 0.08, 0.07])[None] * (1 - 0.5 * depth[:, None])
        # the ball a touch warmer / redder (blood, N15)
        s = mat == SKIN
        if s.any():
            w = np.clip(1 - length(q[s] - self.tip) / 0.25, 0, 1) ** 2
            base = np.array([0.93, 0.76, 0.64])
            c = base[None] + w[:, None] * np.array([0.0, -0.06, -0.06])
            col[s] = np.where(w[:, None] > 0.01, c, np.nan)
        return col

    def lines(self):
        a = self.p["a"]
        out = {}
        t = np.linspace(0, 1, 9)
        for s, sfx in ((1, "_l"), (-1, "_r")):
            c = self.nostril * (s, 1, 1)
            # comma: from the outer end round the bowl to the tail toward the tip
            ang = np.linspace(-0.3, np.pi + 0.4, 11)
            pts = np.stack([c[0] + s * 0.045 * np.cos(ang), np.full_like(ang, c[1] - 0.025),
                            c[2] - 0.065 * np.sin(ang) * 0 + 0.07 * np.cos(ang * 0.5 + 0.3) - 0.03], -1)
            out["nostril" + sfx] = (pts, "nostril", 1.0, True)
            al = self.ala * (s, 1, 1)
            wing = np.stack([al[0] + s * (0.10 * np.cos(t * 2.2 - 0.3)), al[1] + 0.10 * np.sin(t * 2.2 - 0.3) - 0.02,
                             al[2] + 0.02 - 0.06 * t], -1)
            out["wing" + sfx] = (wing, "crease", 0.5, False)
        return out

    def landmarks(self):
        zd, tw, t = self._profile(np.array([self.brk[1]]))
        brk = np.array([0.0, self.brk[1], zd[0]])
        al = self.ala + (self.p["wing_r"] * 0.85, 0, 0)
        return dict(root=self.root, nose_root=self.root, bridge_break=brk, tip=self.tip, nose_tip=self.tip,
                    base=self.base, nose_base=self.base, ala_L=al, ala_R=al * (-1, 1, 1),
                    nostril_L=self.nostril, nostril_R=self.nostril * (-1, 1, 1))


class Nose(FeaturePart):
    """the nose as a core Part in metres (U = brow line to nose base; adult U = H / 3.5)"""

    def __init__(self, context=True, U=U_ADULT, **params):
        m = _Nose(context=context, **params)
        m.lo, m.hi = ((-0.95, -1.42, -1.17), (0.95, 0.52, 0.62)) if context else ((-0.42, -1.12, -0.35), (0.42, 0.2, 0.6))
        super().__init__(m, unit=U, side=1, name="nose")
        self._lm["break"] = self._lm["bridge_break"]
        self.params = dict(U=U, a=m.p["a"] * U, length=m.p["length"] * U, proj=m.p["proj"] * U)


def build(context=True, U=U_ADULT, **params):
    return Nose(context=context, U=U, **params)
