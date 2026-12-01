"""Hair as a volume on the skull (wave 17, head lane). Research: docs/research17/units/head_neck_hair.md R26-R30.

Rules (each with a knob, PYDRAW_EXP name=0 turns it off):
  hr_shell  hair is a SHELL standing off the cranium (Proko, anime guides): thickness ~.03 H at the temples, .05-.08 at
            the crown and back, tapering to nothing at the hairline so the skin join is not an outline (R27, R30)
  hr_line   the hairline is a curve round the head (front at the hairline landmark, temple corners, in front of the
            ear, over the ear, down to the nape), never a straight cut (R28)
  hr_part   an OFF-CENTRE parting groove from the front hairline toward the crown (R28, ck14)
  hr_locks  hair is grouped into LOCKS (ribbons with thickness, not strands): low-frequency grooves radiating from the
            crown whorl / the parting, deeper on hanging hair, lock ends tapered and staggered (R29, ck15)
  hr_drape  below the skull's widest line, long hair hangs by gravity: a curtain off the widest outline, framing the
            face, ending at the shoulders (shoulder) or mid-back (long)
Three styles only: short, shoulder, long. Frame and units are head.py's (H = 1, y up, z face-forward, x subject's left).
"""
import math
import numpy as np

from pydraw.anatomy.core import smin, smax, ellipsoid, HAIR    # noqa: F401
from pydraw.anatomy.head import knob, pchip, bump, F32, contours, _loft, section

STYLES = ("short", "shoulder", "long")

HAIR_RGB = dict(brown=(0.24, 0.15, 0.09), black=(0.08, 0.07, 0.07), blonde=(0.72, 0.56, 0.32), red=(0.50, 0.20, 0.09),
                grey=(0.62, 0.61, 0.60), white=(0.86, 0.85, 0.83), blue=(0.20, 0.33, 0.62))


def _hash1(i):
    x = np.sin(np.asarray(i, np.float64) * 12.9898 + 4.1414) * 43758.5453
    return (x - np.floor(x)).astype(F32)


class Hair:
    """build once from the head landmarks: Hair(L, style, P, colour). sdf(p) -> d; albedo(P, N) -> rgb;
    landmarks: hair_top, parting (front end of the part), parting_back, hairline_front, hair_end"""

    def __init__(self, L, style="short", P=None, colour="brown", part_side=1.0):
        style = style if style in STYLES else "short"
        self.L, self.style = L, style
        self.colour = np.asarray(HAIR_RGB.get(colour, colour), F32)
        s = float(L["_sex"])
        old = float(L.get("_old", 0.0))
        hw = float(L["_half_w"])
        cr = L["crown"]
        occ = L["occiput"]
        st = L["stoss"]
        # the cranium as one ellipsoid the shell is offset from (fitted to crown, occiput, temples)
        self.c = np.array([0.0, float(cr[1]) - 0.42, (float(occ[2]) + float(st[2]) - 0.06) / 2], F32)
        rz = (float(st[2]) - 0.06 - float(occ[2])) / 2
        self.r = np.array([hw * 1.0, 0.42, rz], F32)
        self.C = contours(L)
        self.v_w, self.v_zf, self.v_zb, _ = section(self.C, self.C["dome0"])
        # thickness at the crown / sides / back
        self.t_top = {"short": 0.055 - 0.005 * s, "shoulder": 0.07, "long": 0.075}[style]
        self.t_side = {"short": 0.022, "shoulder": 0.045, "long": 0.05}[style]
        # hairline height round the head, by |azimuth| (deg from the face front); the elderly hairline moves up and
        # back (Loomis); men's temples recede a little
        hl = float(L["hairline"][1])
        brow = float(st[1])
        ear_t = float(L["ear_top_L"][1])
        nape = float(L["nape"][1])
        rec = 0.03 * s + 0.06 * old * s
        self.phi_k = [0.0, 28.0, 50.0, 68.0, 80.0, 92.0, 108.0, 128.0, 150.0, 180.0]
        self.h_k = [hl + 0.02 * old, hl - 0.015 + rec * 0.3, hl - 0.07 + rec, brow + 0.11, brow - 0.03, ear_t + 0.03,
                    ear_t + 0.02, ear_t - 0.10, nape + 0.06, nape - 0.01]
        if knob("hr_line") <= 0:
            self.h_k = [hl] * len(self.phi_k)
        # the parting: off-centre on the subject's left by default (R28: asymmetric)
        self.part_x = part_side * (0.075 if style != "short" else 0.06) if knob("hr_part") > 0 else 0.0
        self.sweep = {"short": 0.015, "shoulder": 0.03, "long": 0.03}[style]
        top = self.c + np.array([0.0, self.r[1], 0.0], F32)
        self.part_a = np.array([self.part_x, hl + 0.01, float(L["hairline"][2]) + 0.01], F32)
        self.part_b = np.array([self.part_x * 0.6, float(top[1]) - 0.02, float(self.c[2]) - 0.05], F32)
        # the drape (hanging hair) for the longer styles
        self.y_end = {"short": None, "shoulder": -0.92, "long": -1.55}[style]
        self.n_locks = {"short": 11, "shoulder": 8, "long": 8}[style]
        self.lm = dict(hair_top=top + np.array([0.0, self.t_top, 0.0], F32), parting=self.part_a.copy(),
                       parting_back=self.part_b.copy(),
                       hairline_front=np.array([0.0, hl, float(L["hairline"][2])], F32))
        self.lm["part"] = self.lm["parting"]
        if self.y_end is not None:
            self.lm["hair_end"] = np.array([0.0, self.y_end, float(self.c[2]) - 0.2], F32)

    # ------------------------------------------------------------------ geometry
    def _hairline(self, p):
        sphi = np.degrees(np.arctan2(p[:, 0], p[:, 2] - 0.0))
        h = pchip(self.phi_k, self.h_k, np.abs(sphi))
        if self.part_x != 0.0 and knob("hr_part") > 0:
            # the hair on the big side of the parting sweeps down over the forehead corner (asymmetric, R28)
            c = -np.sign(self.part_x) * 26.0
            h = h - self.sweep * np.exp(-((sphi - c) / 18.0) ** 2)
        return h

    def _locks(self, p, amp):
        """lock grooves: phase round a vertical axis through the crown whorl beside the parting"""
        if knob("hr_locks") <= 0:
            return 0.0
        ax = np.array([self.part_x * 0.6, 0.0, float(self.c[2]) - 0.05], F32)
        dx, dz = p[:, 0] - ax[0], p[:, 2] - ax[2]
        rr = np.sqrt(dx * dx + dz * dz)
        ph = np.arctan2(dx, dz)
        # a FEW big masses (Proko: design shapes as volumes): each a rounded lobe with one light and one shadow side,
        # narrow creases between them; irregular widths from a low-frequency phase wobble (no two alike, R29); a
        # faint secondary split at three times the frequency carries the halftone texture
        w = self._phase(p)
        sm = np.abs(np.sin(0.5 * self.n_locks * w))
        s3 = np.abs(np.sin(1.5 * self.n_locks * w + 0.7))
        g = (1.0 - np.sqrt(sm)) + 0.10 * (1.0 - np.sqrt(s3))
        return amp * g * np.clip((rr - 0.04) / 0.16, 0.0, 1.0) ** 2      # nothing at the whorl (no hole)

    def _phase(self, p):
        ax = np.array([self.part_x * 0.6, 0.0, float(self.c[2]) - 0.05], F32)
        ph = np.arctan2(p[:, 0] - ax[0], p[:, 2] - ax[2])
        return ph + 0.16 * np.sin(2.0 * ph + 1.3) + 0.06 * np.sin(5.0 * ph + 0.4)    # masses of unequal width

    def sdf(self, p):
        p = np.asarray(p, F32)
        y = p[:, 1]
        h = self._hairline(p)
        above = np.clip((y - h) / 0.16, 0.0, 1.0)
        above = above * above * (3 - 2 * above)
        # thickness: crown -> sides, tapering to nothing at the hairline (no outline at the skin join, R30)
        up = np.clip((y - float(self.c[1])) / float(self.r[1]), 0.0, 1.0)
        t = (self.t_side + (self.t_top - self.t_side) * up) if knob("hr_shell") > 0 else 0.004
        t = t * above                                   # nothing at the hairline: no shelf, no outline
        base = _loft(p, self.L, self.C) / 0.85      # offset from the real skull, not a fitted ball ...
        # near the crown the loft's sections shrink to nothing and its distance is poor: there the vault is
        # measured on a ball through the loft's widest section (two half-depths front / back)
        d0 = self.C["dome0"]
        zz = p[:, 2]
        rz = np.where(zz > 0, self.v_zf, -self.v_zb)
        q = np.stack([p[:, 0] / self.v_w, (y - d0) / (0.5 - d0), zz / rz], -1)
        k0 = np.sqrt((q * q).sum(-1))
        rr = np.stack([np.full_like(rz, self.v_w), np.full_like(rz, 0.5 - d0), rz], -1)
        k1 = np.sqrt(((q / rr) ** 2).sum(-1))
        vault = k0 * (k0 - 1.0) / np.maximum(k1, 1e-6)
        wv = np.clip((y - 0.38) / 0.10, 0.0, 1.0)                  # only right over the crown, blended in
        base = base + wv * (np.minimum(base, vault) - base)
        d = base - t
        d = d + self._locks(p, (0.008 if self.style == "short" else 0.012) * above)
        # the hairline cut (hair only above it)
        d = smax(d, (h - y), 0.012) * 0.85
        if self.y_end is not None and knob("hr_drape") > 0:
            d = smin(d, self._drape(p), 0.05)
        # the parting groove
        if knob("hr_part") > 0:
            d = d + above * bump(p, self.part_a + np.array([0.0, 0.03, -0.07], F32), self.part_b, 0.026, 0.006)
        return (0.8 * d).astype(F32)            # grooves and sweeps steepen the field: keep the tracer safe

    def _drape(self, p):
        """the hanging curtain: off the skull's widest outline, framing the face, locks staggered at the ends"""
        x, y, z = p[:, 0], p[:, 1], p[:, 2]
        y0 = float(self.c[1]) + 0.05
        ye = self.y_end
        w0, zf0, zb0, _ = section(self.C, y0)
        fall = np.clip((y0 - y) / (y0 - ye), 0.0, 1.0)
        rx = w0 * (1.0 - 0.06 * np.sin(np.pi * np.minimum(fall * 1.6, 1.0))) + self.t_side * 0.5 + 0.07 * fall ** 2.5   # narrows under the ears, rests on the shoulders       # hugs the head, flares only near the ends          # spreads a little over the shoulders as it falls
        zc = -0.05
        rzf = 0.28 - 0.04 * fall
        rzb = -zb0 - 0.05 + self.t_side + 0.03 - 0.06 * fall
        u = np.abs(x) / rx
        v = np.where(z > zc, (z - zc) / rzf, (zc - z) / rzb)
        n = 2.4
        r = (u ** n + v ** n) ** (1 / n)
        d = (r - 1.0) * np.minimum(rx, rzb) * 0.8
        # the face opening: hair frames the face (beside it, behind the cheek) and, below the chin, falls BEHIND
        # the neck and over the shoulders - it never covers the face, the throat or the chest
        xo = float(self.L["_half_w"]) * 0.84 + 0.015 * fall
        face = np.maximum(xo - np.abs(x), 0.03 - z - 0.10 * np.clip((float(self.L["mouth_c"][1]) - y) / 0.15, 0, 1))                  # >0 outside the face opening
        chin_y = float(self.L["chin"][1])
        zl = -0.07 + 0.09 * np.clip((np.abs(x) - 0.22) / 0.18, 0.0, 1.0)
        low = zl - z                                                   # >0 behind the low cut
        wy = np.clip((float(self.L["mouth_c"][1]) - y) / 0.12, 0.0, 1.0)   # below the mouth: behind the jaw
        fo = face * (1 - wy) + low * wy
        d = smax(d, -fo, 0.07)                                         # a rounded front edge, not a wall
        # top: blends into the shell; bottom: lock ends staggered and tapered
        d = smax(d, y - y0, 0.08)
        w = self._phase(p)
        k = np.floor(w / (2 * math.pi / self.n_locks) + 0.5)
        sm = np.abs(np.sin(0.5 * self.n_locks * w))
        tip = 0.13 * _hash1(k + 3) + 0.12 * (1.0 - sm) ** 1.5            # each mass ends rounded, staggered, V between
        d = d + 0.035 * np.clip((ye + tip + 0.16 - y) / 0.16, 0.0, 1.0) ** 2   # the ends thin out
        d = smax(d, (ye + tip) - y, 0.05)
        inner = np.clip((np.abs(x) - xo + 0.06) / 0.06, 0.0, 1.0)       # no grooves on the curtain's inside
        d = d + self._locks(p, (0.014 + 0.016 * fall) * np.where(z > -0.12, inner, 1.0))
        return d

    def bounds(self):
        lo = np.array([-0.52, (self.y_end - 0.05) if self.y_end is not None else -0.45, -0.62], F32)
        hi = np.array([0.52, 0.62, 0.55], F32)
        return lo, hi

    def landmarks(self):
        return dict(self.lm)

    # ------------------------------------------------------------------ paint
    def albedo(self, P, N):
        """hair colour by lock: each lock a slightly different value, darker in the grooves between locks
        (connected shadow shapes, R30); no strand texture"""
        w = self._phase(np.asarray(P, F32))
        N_ = self.n_locks
        k = np.floor(w / (2 * math.pi / N_) + 0.5)
        sm = np.abs(np.sin(0.5 * N_ * w))
        val = 0.95 + 0.12 * (_hash1(k) - 0.5) - 0.25 * (1.0 - np.sqrt(sm)) ** 2
        return np.clip(self.colour[None, :] * val[:, None], 0, 1).astype(F32)


def build(L, style="short", P=None, colour="brown"):
    """critic9 / UNITS protocol: build(L, style) -> Hair with .landmarks()"""
    return Hair(L, style, P, colour)
