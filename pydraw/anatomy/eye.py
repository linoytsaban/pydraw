"""The eye as one SDF sculpt (wave 17 features lane), neutral expression only. Rules from docs/research17/units/eye.md
(numbers in W = lid-fissure width; rule ids in brackets):

  ball      a sphere r = .47 W [1] with a cornea bump [10], widened toward the corners by a thin conjunctival
            ellipsoid so the fissure (1 W) can be wider than the globe (24 vs 25.8 mm) [3]
  lids      shells of the eyeball (upper t .10 W, lower t .07 W) [9] cut by planes HINGED ON THE CANTHAL AXIS [2]; the
            hinge angle twists along the axis so the upper apex sits 1/3 W from the inner corner and the lower nadir
            2/3 W [7]; the outer corner is .078 W higher than the inner [6]; the hinge angles are SOLVED so the upper
            margin hides the top of the iris (MRD1 .137 W) and the lower margin rests near the lower limbus [8]; because
            the lid is a shell of the eyeball (cornea included) the cornea bulges the upper lid [10]
  crease    a groove .10 W above the upper margin, ending before both corners, the skin above it a little fuller [11]
  brow      painted hair zone in face space: head over the inner corner, peak at .75 W, tail on the nose-wing to
            outer-corner line, lower edge .40 W above the lid [12]; thick at the head, thin at the tail
  socket    (study context only; on a head the head lane owns it) the orbit carved with smooth-max, a brow-ridge
            overhang, the nose-bridge wall and the cheek [13, 14]
  caruncle  a small pink wedge in the inner corner, a little low [14]
  lashes    one dark band on the upper margin flaring outward, no spikes [15]; the lower margin a light rim [M19]
  paint     iris (r .232 W) and pupil (.35 of the iris) PAINTED on the ball by distance from the gaze axis, so the
            ellipse rule in 3/4 and profile comes for free [23]; the iris lit on the side away from the light, limbal
            ring darker; the sclera never white, darker toward the corners and under the upper lid [26, 27]; the
            catchlight on the cornea where it mirrors the key light into the eye of the viewer [29]

build(side=+1, **params) -> featkit.Part in the eye frame: origin = ball centre, unit W, +x toward the ear for the
LEFT eye (side=+1; side=-1 mirrors), +y up, +z forward. landmarks: inner, outer, pupil, ball, ul_apex, ll_nadir,
crease_mid, brow_head, brow_peak, brow_tail. lines: upper_lid, lower_lid, crease, iris, pupil, brow, lash.
Knob: PYDRAW_EXP eyesculpt=0 is checked by callers that would place this eye on a head (none in the drawing path yet)."""
import math
import numpy as np

from .featkit import (F32, FeaturePart, W_ADULT, length, smin, smax, sphere, ellipsoid, smoothstep, rot_y, on, SKIN,
                      SCLERA, IRIS, PUPIL, LID, LASH, BROW)

LIDRIM = CARUNCLE = LID          # the wet lid rim and the caruncle are LID material, painted pink by the eye itself

P0 = dict(tilt=0.078, ball_r=0.47, pupil_y=0.145, iris_r=0.232, pupil_frac=0.35, mrd1=0.137, mrd2=0.23,
          ul_apex_x=0.37, ll_nadir_x=0.67, lid_t_up=0.10, lid_t_lo=0.07, crease=0.10, brow_gap=0.40,
          brow_peak_x=0.75, lash_t=0.022, catch_off=0.12, sclera_v=0.80, gaze=(0.0, 0.0),
          inner_z=0.10, outer_z=-0.12, fem=0.0,
          iris_col=(0.36, 0.25, 0.15), brow_col=(0.26, 0.17, 0.11), skin=(0.93, 0.76, 0.64))


def _unit(v):
    v = np.asarray(v, F32)
    return v / np.linalg.norm(v)


class _Eye:
    def __init__(self, context=True, **kw):
        p = dict(P0)
        p.update(kw)
        self.p = p
        self.context = context
        R = p["ball_r"]
        self.R = R
        gx, gy = p["gaze"]
        self.g = _unit([math.sin(math.radians(gx)), math.sin(math.radians(gy)), 1.0])
        self.gap = 0.006
        # the canthal axis [5, 6]: corners below the pupil centre, the outer one higher and set back
        self.I = np.array([-0.5, -p["pupil_y"], p["inner_z"]], F32)
        self.O = np.array([0.5, -p["pupil_y"] + p["tilt"], p["outer_z"]], F32)
        a = self.O - self.I
        self.half = float(np.linalg.norm(a)) / 2
        self.a = a / np.linalg.norm(a)
        self.Mc = (self.I + self.O) / 2
        ef = np.array([0, 0, 1], F32) - self.a[2] * self.a
        self.ef = ef / np.linalg.norm(ef)
        self.eu = np.cross(self.ef, self.a).astype(F32)
        # cornea bump [10]: a smaller sphere set forward on the gaze axis
        self.cc = self.g * R * 0.42
        self.cr = R * 0.62
        # conjunctival ellipsoid: lets the corners lie on the eye surface 0.5 W from the centre, lateral end set back
        self.conj_R = rot_y(math.radians(-14))
        self._solve_lids()

    # ---- eyeball ----
    def d_eye(self, q):
        ball = length(q) - self.R
        cor = sphere(q, self.cc, self.cr)
        d = smin(ball, cor, 0.03 * self.R)
        qc = q @ self.conj_R
        conj = ellipsoid(qc, (0, -0.06, -0.02), (0.535, 0.40, 0.44))
        return smin(d, conj, 0.06)

    # ---- the hinge frame ----
    def frame(self, q):
        v = q - self.Mc
        u = v @ self.a
        pf = v @ self.ef
        pu = v @ self.eu
        rho = np.sqrt(pf * pf + pu * pu)
        phi = np.arctan2(pu, pf)
        un = np.clip(u / self.half, -1, 1)
        return un, rho, phi

    def phi_u(self, un):
        A, B, C = self.cu
        return A + B * un + C * un * un

    def phi_l(self, un):
        A, B, C = self.cl
        return A + B * un + C * un * un

    def margin(self, un, phi, off=0.0):
        """points where the hinge half-plane at angle phi meets the eyeball surface (+ gap + off)"""
        un = np.asarray(un, F32)
        phi = np.asarray(phi, F32)
        base = self.Mc[None] + (un * self.half)[:, None] * self.a[None]
        d = np.cos(phi)[:, None] * self.ef[None] + np.sin(phi)[:, None] * self.eu[None]
        lo = np.zeros(len(un), F32)
        hi = np.full(len(un), 1.0, F32)
        for _ in range(28):
            mid = (lo + hi) / 2
            inside = self.d_eye((base + mid[:, None] * d).astype(F32)) < self.gap + off
            lo = np.where(inside, mid, lo)
            hi = np.where(inside, hi, mid)
        return (base + lo[:, None] * d).astype(F32)

    def _solve_lids(self):
        """solve the twisted hinge so the projected apex / nadir land where the research puts them [7, 8]"""
        p = self.p
        un = np.linspace(-0.97, 0.97, 81).astype(F32)
        xI = self.I[0]

        def curve(coef, upper):
            ph = coef[0] + coef[1] * un + coef[2] * un * un
            return self.margin(un, ph)

        def err(coef, upper):
            m = curve(coef, upper)
            if upper:
                j = int(np.argmax(m[:, 1]))
                ty, tx = p["mrd1"], xI + p["ul_apex_x"]
            else:
                j = int(np.argmin(m[:, 1]))
                ty, tx = -p["mrd2"], xI + p["ll_nadir_x"]
            # the curve must stay a single arch: penalise a margin that bends past the target height elsewhere
            return (m[j, 1] - ty) ** 2 * 40 + (m[j, 0] - tx) ** 2 * 4

        def search(upper, c0):
            best = np.array(c0, F32)
            be = err(best, upper)
            step = np.array([0.12, 0.12, 0.08], F32)
            for _ in range(40):
                improved = False
                for i in range(3):
                    for sgn in (1, -1):
                        c = best.copy()
                        c[i] += sgn * step[i]
                        e = err(c, upper)
                        if e < be:
                            best, be, improved = c, e, True
                if not improved:
                    step *= 0.5
                    if step.max() < 2e-4:
                        break
            return best

        self.cu = search(True, (0.55, -0.15, 0.0))
        self.cl = search(False, (-0.35, -0.15, 0.0))

    # ---- lids ----
    def lids(self, q, de=None):
        p = self.p
        de = self.d_eye(q) if de is None else de
        un, rho, phi = self.frame(q)
        pu = self.phi_u(un)
        pl = self.phi_l(un)
        tu, tl = p["lid_t_up"], p["lid_t_lo"]
        # upper: the fold above the crease is fuller [11]
        pc = pu + p["crease"] / 0.47
        tfold = tu + 0.05 * smoothstep(0.0, 0.25, phi - pc) * (1 - un * un)
        shell_u = np.abs(de - (self.gap + tfold / 2)) - tfold / 2
        cut_u = rho * np.sin(np.clip(pu - phi, -1.5, 1.5))
        upper = smax(shell_u, cut_u, 0.018)
        # crease groove [11]: only between the corners, fading out before them
        fade = smoothstep(0.92, 0.55, np.abs(un + 0.08))
        g = np.sqrt((de - self.gap - tu) ** 2 + (rho * np.sin(np.clip(phi - pc, -1.5, 1.5))) ** 2) - 0.012 * fade
        upper = smax(upper, -g, 0.02)
        shell_l = np.abs(de - (self.gap + tl / 2)) - tl / 2
        cut_l = rho * np.sin(np.clip(phi - pl, -1.5, 1.5))
        lower = smax(shell_l, cut_l, 0.014)
        back = -(q[:, 2]) - 0.22                      # keep the shells to the front of the globe
        return np.maximum(upper, back), np.maximum(lower, back), un, rho, phi, pu, pl, pc

    # ---- study context: socket, brow ridge, nose wall, cheek [13, 14] ----
    def context_sdf(self, q):
        d = ellipsoid(q, (0.1, -0.1, -2.62), (3.0, 3.0, 2.92))
        d = smax(d, -ellipsoid(q, (0.0, 0.06, 0.12), (0.64, 0.54, 0.52)), 0.10)
        ridge = ellipsoid(q, (0.14, 0.58, 0.10), (1.02, 0.22, 0.42))
        d = smin(d, ridge, 0.3)
        nose = ellipsoid(q, (-1.08, -0.35, 0.02), (0.32, 1.1, 0.62))
        d = smin(d, nose, 0.22)
        cheek = ellipsoid(q, (0.25, -0.82, 0.02), (0.95, 0.45, 0.44))
        d = smin(d, cheek, 0.25)
        # a plaster-cast fragment, so the profile reads (Bargue cast of the eye region)
        d = smax(d, ellipsoid(q, (-0.1, -0.05, -0.15), (1.5, 1.3, 0.95)), 0.12)
        return d

    def d_car(self, q):
        return ellipsoid(q, self.I + np.array([0.06, -0.015, 0.0], F32), (0.07, 0.045, 0.05))

    def sdf(self, q):
        de = self.d_eye(q)
        up, lo, *_ = self.lids(q, de)
        lid = np.minimum(up, lo)
        car = ellipsoid(q, self.I + np.array([0.06, -0.015, 0.0], F32), (0.07, 0.045, 0.05))
        if self.context:
            lid = smin(lid, self.context_sdf(q), 0.06)
        lid = smin(lid, car, 0.015)
        return np.minimum(de, lid)

    def mat(self, q):
        de = self.d_eye(q)
        up, lo, un, rho, phi, pu, pl, pc = self.lids(q, de)
        car = ellipsoid(q, self.I + np.array([0.06, -0.015, 0.0], F32), (0.07, 0.045, 0.05))
        cands = [de, up, lo, car]
        if self.context:
            cands.append(self.context_sdf(q))
        k = np.argmin(np.stack(cands, 0), 0)
        m = np.full(len(q), SKIN, np.int16)
        # ball: sclera / iris / pupil by distance from the gaze axis [4, 23]
        ax = q - (q @ self.g)[:, None] * self.g[None]
        rr = length(ax)
        front = (q @ self.g) > 0
        ball = k == 0
        m[ball] = SCLERA
        m[ball & front & (rr < self.p["iris_r"])] = IRIS
        m[ball & front & (rr < self.p["iris_r"] * self.p["pupil_frac"])] = PUPIL
        # lid margins: the thickness plane is a wet pink rim; a lash band on the upper margin [9, 15]
        lw = self.p["lash_t"] * (0.35 + 1.25 * smoothstep(-0.85, 0.55, un))     # thin at the inner corner, flaring out [15]
        upm = (k == 1) & (phi - pu < 0.03)
        m[upm] = LIDRIM
        lash = (k == 1) & (phi - pu < lw / np.maximum(rho, 0.2) + 0.006) & (de > self.gap + 0.7 * self.p["lid_t_up"]) \
            & (un < 0.9)                                    # never wrapping round the outer corner [M8]
        m[lash] = LASH
        m[(k == 2) & (pl - phi < 0.035)] = LIDRIM
        m[k == 3] = CARUNCLE
        # the brow: a painted hair zone on the skin [12]
        bw = self.brow_w(q)
        m[(m == SKIN) & (bw > 0.012)] = BROW
        return m

    # ---- the brow as a tapered band in face space [12] ----
    def brow_curve(self):
        p = self.p
        xI = self.I[0]
        y0 = p["mrd1"] + p["brow_gap"] + 0.06 * p["fem"]
        head = (xI - 0.02, y0 - 0.03)
        peak = (xI + p["brow_peak_x"], y0 + 0.07)
        # tail on the line from the nose wing (under the inner corner, ~1.8 W down) through the outer corner
        ala = np.array([xI, -1.8])
        O = self.O[:2]
        tail_y = y0 - 0.06
        tail_x = O[0] + (tail_y - O[1]) * (O[0] - ala[0]) / (O[1] - ala[1])
        return np.array([head, peak, (tail_x, tail_y)], F32)

    def brow_w(self, q):
        """>0 inside the brow hair zone (head thick, tail thin)"""
        c = self.brow_curve()
        x, y = q[:, 0], q[:, 1]
        h, pk, tl = c
        t1 = np.clip((x - h[0]) / (pk[0] - h[0]), 0, 1)
        t2 = np.clip((x - pk[0]) / (tl[0] - pk[0]), 0, 1)
        yc = np.where(x < pk[0], h[1] + (pk[1] - h[1]) * (1 - (1 - t1) ** 2),
                      pk[1] + (tl[1] - pk[1]) * t2 ** 1.4)
        tpos = np.where(x < pk[0], 0.6 * t1, 0.6 + 0.4 * t2)
        half = (0.10 * (1 - 0.35 * self.p["fem"]) * (1 - tpos) ** 0.8 + 0.02) * np.sqrt(smoothstep(h[0] - 0.01, h[0] + 0.16, x))
        self._brow_t = tpos
        inside_x = (x >= h[0]) & (x <= tl[0])
        # the head of the brow is rounded off, the hairs are lighter and sparser at the head
        return np.where(inside_x & (q[:, 2] > 0.2), half - np.abs(y - yc), -1)

    # ---- paint ----
    def paint(self, q, n, mat):
        """albedo in the eye frame (NaN = leave it to the renderer's material table and face zones)"""
        p = self.p
        col = np.full((len(q), 3), np.nan)
        un, rho, phi = self.frame(q)
        pu = self.phi_u(un)
        light = _unit((-0.55, 0.62, 0.56))       # the study key (upper left, in front); only steers the iris glow
        # sclera [26, 27]: off-white, darker toward the corners and under the upper lid, pinker at the corners
        s = mat == SCLERA
        if s.any():
            v = p["sclera_v"]
            base = np.array([v * 1.02, v, v * 0.96])
            side = np.clip(np.abs(q[s, 0]) / 0.5, 0, 1)
            occ = smoothstep(0.30, 0.0, pu[s] - phi[s])
            k = 1 - 0.14 * side ** 2 - 0.22 * occ
            c = base[None] * k[:, None]
            c[:, 0] += 0.05 * side
            col[s] = c
        ir = mat == IRIS
        if ir.any():
            qi = q[ir]
            ax = qi - (qi @ self.g)[:, None] * self.g[None]
            rr = length(ax) / p["iris_r"]
            e1 = _unit(np.cross([0, 1, 0], self.g))
            e2 = np.cross(self.g, e1)
            ang = np.arctan2(ax @ e2, ax @ e1)
            streak = 0.86 + 0.08 * np.sin(ang * 37) * np.sin(ang * 11 + 1.3) + 0.06 * np.sin(ang * 23 + rr * 9)
            ring = 1 - 0.55 * smoothstep(0.78, 1.0, rr)          # limbal ring
            collar = 1 + 0.25 * smoothstep(0.62, 0.42, rr)       # lighter collarette round the pupil
            # lit on the side away from the light (the cornea focuses it) [29]
            l2 = light - (light @ self.g) * self.g
            l2n = l2 / max(np.linalg.norm(l2), 1e-6)
            away = 1 + 0.45 * np.clip(-(ax @ l2n) / p["iris_r"], 0, 1)
            c = np.asarray(p["iris_col"])[None] * (streak * ring * collar * away)[:, None]
            # the upper lid's shadow across the top of the iris
            col[ir] = c * (1 - 0.35 * smoothstep(0.25, 0.0, pu[ir] - phi[ir]))[:, None]
        col[mat == PUPIL] = (0.03, 0.025, 0.02)
        lid = mat == LID
        if lid.any():
            near_I = length(q[lid] - self.I) < 0.11
            col[lid] = np.where(near_I[:, None], np.array([0.84, 0.50, 0.48]), np.array([0.86, 0.60, 0.56]))
        lm = mat == LASH
        if lm.any():
            # lashes are a dark-brown mass, lighter where they are thin at the inner third [15, M8]
            t = smoothstep(-0.9, 0.3, un[lm])
            col[lm] = np.array([0.30, 0.21, 0.17])[None] * (1 - t[:, None]) + np.array([0.13, 0.09, 0.07])[None] * t[:, None]
        b = mat == BROW
        if b.any():
            qb = q[b]
            w = self.brow_w(qb)
            tb = self._brow_t
            # hairs grow up at the head and outward along the body: stripes across the hair direction
            hx, hy = 0.15 + 0.85 * smoothstep(0.0, 0.35, tb), 1.0 - 0.7 * smoothstep(0.0, 0.35, tb)
            across = (qb[:, 0] * hy - qb[:, 1] * hx) / np.sqrt(hx * hx + hy * hy)
            hair = 0.80 + 0.20 * np.sin(across * 260 + 2 * np.sin(qb[:, 0] * 31)) * np.sin(across * 97 + 1.1)
            dens = smoothstep(0.0, 0.05, w) * (0.45 + 0.55 * smoothstep(0.0, 0.25, tb))
            skin = np.asarray(p["skin"])
            col[b] = skin[None] * (1 - dens[:, None]) + (np.asarray(p["brow_col"])[None] * hair[:, None]) * dens[:, None]
        return col

    # ---- landmarks and the drawn lines ----
    def build_lines(self):
        p = self.p
        un = np.linspace(-0.985, 0.985, 41).astype(F32)
        upper = self.margin(un, self.phi_u(un), off=p["lid_t_up"] * 0.5)
        lower = self.margin(un, self.phi_l(un), off=p["lid_t_lo"] * 0.3)
        upper = np.concatenate([self.I[None], upper, self.O[None]])
        lower = np.concatenate([self.I[None], lower, self.O[None]])
        uc = np.linspace(-0.62, 0.78, 25).astype(F32)
        crease = self.margin(uc, self.phi_u(uc) + p["crease"] / 0.47, off=p["lid_t_up"] + 0.004)
        t = np.linspace(0, 2 * np.pi, 49).astype(F32)
        e1 = _unit(np.cross([0, 1, 0], self.g))
        e2 = np.cross(self.g, e1)
        circ = lambda r: np.array([self.g * math.sqrt(max(self.R ** 2 - r * r, 0)) * 1.0 + r * (math.cos(a) * e1 + math.sin(a) * e2)
                                   for a in t], F32)
        iris = circ(p["iris_r"]) * (1 + 0.012)
        bc = self.brow_curve()
        xs = np.linspace(bc[0, 0], bc[2, 0], 20)
        qb = np.stack([xs, np.zeros_like(xs), np.full_like(xs, 0.5)], -1).astype(F32)
        yb = []
        for x in xs:
            ys = np.linspace(0.2, 1.0, 161, dtype=F32)
            qq = np.stack([np.full_like(ys, x), ys, np.full_like(ys, 0.5)], -1)
            w = self.brow_w(qq)
            yb.append(ys[np.argmax(w)])
        brow = np.stack([xs, yb, self._surface_z(xs, np.array(yb))], -1).astype(F32)
        # (pts, kind, weight, redraw): the upper lid line is the darkest of the eye with the pupil [28]; the lower
        # line lighter and thinner [M19]; the crease a soft line ending before the corners [11]
        return dict(lid_upper=(upper, "lid", 1.6, True), lid_lower=(lower, "lid", 0.55, False),
                    crease=(crease, "crease", 0.8, False), iris=(iris, "contour", 0.6, False),
                    brow=(brow, "brow", 1.0, True))

    def landmarks(self):
        L = self._lines
        up, lo = L["lid_upper"][0], L["lid_lower"][0]
        bw = L["brow"][0]
        return dict(inner_canthus=self.I, outer_canthus=self.O, ball_centre=np.zeros(3), eye=np.zeros(3),
                    pupil=self.g * (self.R * 1.07),
                    upper_apex=up[np.argmax(up[:, 1])], lower_nadir=lo[np.argmin(lo[:, 1])],
                    crease_mid=L["crease"][0][len(L["crease"][0]) // 2],
                    brow_head=bw[0], brow_peak=bw[int(np.argmax(bw[:, 1]))], brow_tail=bw[-1])

    def lines(self):
        return self._lines


    def _surface_z(self, xs, ys):
        """z of the context skin (or of a nominal face plane) along +z rays: for the brow polyline"""
        z = np.full(len(xs), 1.2, F32)
        q = np.stack([xs, ys, z], -1).astype(F32)
        for _ in range(40):
            d = self.context_sdf(q) if self.context else np.full(len(q), 0.0, F32)
            q[:, 2] -= d * 0.9
        return q[:, 2] + 0.005


class Eye(FeaturePart):
    """one eye as a core Part in metres. side=+1 the LEFT eye (landmarks *_l), -1 the right (mirrored, *_r).
    context=True adds the plaster-cast socket (orbit carve, brow ridge, nose wall, cheek) for the study sheet; on a head
    the head lane's skull supplies those. W = lid-fissure width in metres (adult 25.8 mm)."""

    def __init__(self, side=1, context=True, W=W_ADULT, suffix=True, **params):
        m = _Eye(context=context, **params)
        m._lines = m.build_lines()
        m.lo, m.hi = ((-1.62, -1.38, -1.12), (1.42, 1.26, 0.82)) if context else ((-0.62, -0.62, -0.3), (0.62, 0.62, 0.62))
        super().__init__(m, unit=W, side=side, name="eye_" + ("l" if side > 0 else "r"))
        if suffix:
            sfx = "_l" if side > 0 else "_r"
            self._lm = {k + sfx: v for k, v in self._lm.items()}
            self._lines = {k + sfx: v for k, v in self._lines.items()}
        p = m.p
        self.params = dict(W=W, iris_r=p["iris_r"] * W, mrd1=p["mrd1"] * W, lid_t_up=p["lid_t_up"] * W,
                           lid_t_lo=p["lid_t_lo"] * W, crease=p["crease"] * W, ball_r=p["ball_r"] * W,
                           tilt=p["tilt"] * W, brow_gap=p["brow_gap"] * W)


def build(side=1, context=True, W=W_ADULT, **params):
    """the eye study part (critic9's builder protocol): unsuffixed landmarks, .params in metres"""
    return Eye(side=side, context=context, W=W, suffix=False, **params)
