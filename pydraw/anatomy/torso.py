"""pydraw.anatomy.torso (wave 17, body lane): the torso as ONE SDF sculpt built from construction rules.

Rules: docs/research17/units/torso_limbs.md (cited R<n>, mistakes checklist ck<n>). Built on pydraw.anatomy.core
(depict's API: Sculpt / Part, metres, +x = the subject's LEFT, +y up, +z forward).

  rib cage   an EGG (R2, ck7): an ellipsoid whose top is tapered to ~.72 so it is widest a third up from its bottom,
             the front plane flattened, the thoracic arch shown as a line from the sternum tip.
  waist      the mobile middle mass (R1) narrower than the egg and the pelvis: the pinch sits ABOVE the navel on a
             woman, at / just below it on a man (ck8); the rectus slab with the front thirds pit / epigastric pit /
             navel / pubis (R3, ck17) and the flank buttress overhanging the crest (R4).
  pelvis     a rounded box pitched forward (R6, ck10), wider on a woman (R7, ck9), with the trochanters as the widest
             point of the hips (R18) and the glutes cut square at the fold (R25).
  girdle     clavicle S from the pit to the acromion (R9), the trapezius as a round cone from the back of the neck to
             the acromion (a 15-25 deg slope, R10, ck5), the scapula slab and the erector pair with the spine furrow (R5),
             pectoral plate and the two armpit walls (R12, ck4): the front (pec) wall longer, the rear (lat) wall
             thicker and lower. The deltoid caps the ARM (limbs.py) and hangs from the acromion landmark given here.
  breasts    (female) a mass on the pec, aimed ~30 deg outward, dropped by gravity, blended on the top only so the
             underside keeps its fold (R8, ck18).
  fat        one scalar 0..1: site-weighted inflation (abdomen, buttocks, breasts, flanks) and softer blends; never a
             uniform scale (R27, ck21). muscle: one scalar 0..1: the named muscle masses grow and the blends get crisper.

Construction is in head heights H in the CHEST frame (origin = the rig's neck base, the centre of the neck where it
meets the trunk) and the HIP frame (origin = the midpoint of the hip joints). Numbers marked (est) are my estimates
inside the research's ranges; everything else is quoted in the research file. Pure numpy, rules only.
Knob: PYDRAW_EXP btorso=0 makes torso() return the plain wave-16-like egg + box (no landmarks) for A/B."""
import os
import numpy as np
from .core import (Sculpt, Part, Line, ellipsoid, rbox, capsule, round_cone, sphere, smin, smax, _v, SKIN)


def knob(name, default="1"):
    ev = dict(kv.split("=") for kv in os.environ.get("PYDRAW_EXP", "").split(",") if "=" in kv)
    return ev.get(name, default) != "0"


class PadSculpt(Sculpt):
    """core.Sculpt with padded bounds: the ellipsoid SDF is an approximation that can read LESS than the distance to
    its bounding sphere far from a long thin ellipsoid; skipping it there made thin ring seams (critic9 r1, B19).
    Padding the bound (x1.3 + k) keeps the skip exact where it matters."""

    def add(self, fn, k=0.0, mat=SKIN, bound=None):
        if bound is not None:
            bound = (bound[0], float(bound[1]) * 1.3 + 2 * float(k))
        return super().add(fn, k, mat, bound)

    def carve(self, fn, k=0.0, mat=None, bound=None):
        if bound is not None:
            bound = (bound[0], float(bound[1]) * 1.3 + 2 * float(k))
        return super().carve(fn, k, mat, bound)


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return a + (b - a) * t


def rot_x(deg):
    """rows = local axes: the local +y tips toward +z by deg (a pelvis pitched forward)"""
    a = np.radians(deg)
    return np.array([[1, 0, 0], [0, np.cos(a), np.sin(a)], [0, -np.sin(a), np.cos(a)]])


def rot_z(deg):
    """rows = local axes: the local +y tips toward +x by deg"""
    a = np.radians(deg)
    return np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])


def rot_y(deg):
    """rows = local axes: the local +z turns toward +x by deg"""
    a = np.radians(deg)
    return np.array([[np.cos(a), 0, -np.sin(a)], [0, 1, 0], [np.sin(a), 0, np.cos(a)]])


def axes_from(y, z_hint):
    """rows = local x, y, z with local y along `y` and local z as close to z_hint as possible"""
    y = _v(y) / (np.linalg.norm(y) + 1e-12)
    z = _v(z_hint) - y * float(np.dot(z_hint, y))
    z = z / (np.linalg.norm(z) + 1e-12)
    x = np.cross(y, z)
    return np.stack([x, y, z])


class Frame:
    """a construction frame: origin o (metres), R rows = local axes in world, H = head height in metres.
    w(x, y, z) maps a point given in head heights in this frame to world metres; s(v) scales a length."""

    def __init__(self, o, R, H):
        self.o, self.R, self.H = _v(o), np.asarray(R, float), float(H)

    def w(self, *x):
        return self.o + (_v(x) * self.H) @ self.R

    def s(self, v):
        return v * self.H

    def Rw(self, Rl):
        """a rotation given in this frame (rows = axes in frame coordinates) -> rows in world"""
        return np.asarray(Rl, float) @ self.R


def egg(p, c, r, R, top, taper=.28, taper_z=.12, y0=-.2):
    """an ellipsoid tapered toward its local +y end: x scaled by 1 - taper*t, z by 1 - taper_z*t, t rising from y0
    (in radii, below the centre) to the top. The egg is widest below its centre (R2: a third up from the bottom)."""
    q = (p - c) @ R.T
    t = smoothstep(y0 * r[1], r[1], q[:, 1])
    sx = 1 - taper * t
    sz = 1 - taper_z * t
    q2 = np.stack([q[:, 0] / sx, q[:, 1], q[:, 2] / sz], -1)
    k0 = np.sqrt(((q2 / r) ** 2).sum(-1))
    k1 = np.sqrt(((q2 / (r * r)) ** 2).sum(-1))
    return k0 * (k0 - 1) / np.maximum(k1, 1e-9) * (1 - taper * .5)


def smin_top(a, b, k, y, y0, y1):
    """smooth-min whose blend fades out below y0 (none) to full above y1: a mass melts in on its top edge only and
    keeps a crisp fold underneath (breast, glute)"""
    kk = k * (.35 + .65 * smoothstep(y0, y1, y))
    h = np.clip(.5 + .5 * (b - a) / np.maximum(kk, 1e-9), 0, 1)
    out = b + (a - b) * h - kk * h * (1 - h)
    return np.where(kk > 1e-7, out, np.minimum(a, b))


# ------------------------------------------------------------------------------------------------ construction table
# head heights, by type; (est) = my estimate inside the research ranges. Lerped by fem (0..1) and child (0..1).
#   rib_c/rib_r  the egg (R2): male cage ~1.3 H wide, ~.95 H deep; the female cage thinner (R7 Robo Bean)
#   waist        half width at the pinch (param table: male "a little over 1 H", female 1 H) and its height (ck8)
#   pel          half width of the pelvis box (Medlej 1.5-2 head widths), troch = outer trochanter half width
#                (female widest 2 H at the hips, Loomis), crest = iliac crest top above the hip joints (R7: female
#                crest at the navel, male "two or three inches" lower)
#   navel        below the neck base; the front thirds pit / epigastric / navel / pubis are equal (R3)
TYPES = {
    "m": dict(rib_c=(0, -.76, -.05), rib_r=(.64, .70, .47), waist=.535, waist_y=-1.78, waist_d=.40, pel=.60, pel_d=.42,
              troch=.75, crest=.45, pel_pitch=10, navel=-1.70, sh=.78, pec=1.0, breast=0.0, glute=(.30, -.05, .34, .40),
              glute_fold=-.42, belly=.0, trap=1.0, neck_r=.25),
    "f": dict(rib_c=(0, -.76, -.05), rib_r=(.56, .66, .43), waist=.465, waist_y=-1.55, waist_d=.36, pel=.68, pel_d=.45,
              troch=.74, crest=.58, pel_pitch=13, navel=-1.70, sh=.66, pec=.55, breast=1.0, glute=(.33, -.13, .36, .43),
              glute_fold=-.52, belly=.0, trap=.8, neck_r=.205),
    # a child of ~6-8 (canon "child" row, 6 H tall): cage and pelvis about as wide as each other, a belly, no pinch,
    # no muscle definition (figures.md rule 4: "quite chubby"; R29 ladder)
    "c": dict(rib_c=(0, -.66, -.03), rib_r=(.48, .58, .40), waist=.46, waist_y=-1.40, waist_d=.38, pel=.48, pel_d=.38,
              troch=.55, crest=.40, pel_pitch=12, navel=-1.45, sh=.56, pec=.0, breast=0.0, glute=(.24, -.05, .26, .30),
              glute_fold=-.36, belly=.15, trap=.6, neck_r=.19),
}


def table(fem=0.0, child=0.0):
    a, b, c = TYPES["m"], TYPES["f"], TYPES["c"]
    out = {}
    for k in a:
        va = np.asarray(a[k], float)
        v = va + (np.asarray(b[k], float) - va) * fem
        v = v + (np.asarray(c[k], float) - v) * child
        out[k] = v if v.ndim else float(v)
    return out


# ------------------------------------------------------------------------------------------------ the torso part
class Torso(Part):
    """the torso sculpt. J = skeleton dict in metres (see person.skeleton): neck_base, hipc, sho_l/sho_r, hip_l/hip_r,
    Rc (chest rows), Rp (pelvis rows), H. fem, child in 0..1; fat, muscle in 0..1 (.35 / .4 = average)."""
    name = "torso"

    def __init__(self, J, fem=0.0, child=0.0, fat=.35, muscle=.4):
        super().__init__()
        self.S = PadSculpt()
        H = J["H"]
        T = table(fem, child)
        self.T, self.J = T, J
        C = Frame(J["neck_base"], J["Rc"], H)      # chest frame
        Pf = Frame(J["hipc"], J["Rp"], H)          # hip frame (pelvis)
        self.C, self.Pf = C, Pf
        S = self.S
        fa = fat - .35                    # fat relative to average (R27: offsets by site)
        mu = (muscle - .4) * (1 - child)  # muscle relative to average; children carry no definition
        soft = 1 + max(fa, 0) * 1.5 + child * .6    # fat and youth soften the blends (R27: dips fill)
        crisp = 1 - max(mu, 0) * .5
        kU = .16 * H * soft * crisp       # k_unit (param table .1-.15 H; soft tissue at the top of the range+)
        kJ = .045 * H * soft * crisp      # k_joint (.03-.05 H)
        self.kU, self.kJ = kU, kJ
        L = self._lm

        def site(w):                      # fat inflation at a site, in head heights (R27 weights)
            return max(fa, -.2) * w * .16

        # ---- rib cage egg (R2): widest a third up from its bottom, top tapered, front flattened
        rc, rr = _v(T["rib_c"]), _v(T["rib_r"])
        rr = rr + _v((site(.25), 0, site(.3)))
        c_rib = C.w(*rc)
        R_rib = C.Rw(rot_x(-6))            # the cage's top plane tilts forward (R2): its axis leans back a little
        r_rib = rr * H
        front_z = rc[2] + rr[2] * .80
        nf = C.Rw(np.eye(3))[2]

        def rib(p, c=c_rib, r=r_rib, R=R_rib, fz=C.w(0, 0, front_z), n=nf):
            d = egg(p, c, r, R, top=True)
            return smax(d, (p - fz) @ n, .18 * H)          # the flat front plane (R2)
        S.add(rib, mat=SKIN, bound=(c_rib, float(r_rib.max()) * 1.05))
        rib_bot = rc[1] - rr[1]
        L["rib_bottom"] = C.w(0, rib_bot + .05, rc[2] + rr[2] * .5)
        L["rib_widest_l"] = C.w(rr[0], rib_bot + 2 * rr[1] / 3, rc[2])
        L["pit"] = C.w(0, -.10, T["neck_r"] * 1.25)
        L["nape"] = C.w(0, .08, -T["neck_r"] * 1.2)
        L["sternum_tip"] = (L["pit"] + C.w(0, rib_bot, rc[2] + rr[2] * .8)) / 2
        L["sternum_tip"] = C.w(0, (-.10 + rib_bot) / 2, front_z + .02)

        # ---- the waist: the mobile middle mass (R1) as an elliptic column, narrowest at waist_y (ck8)
        wy, ww, wd = T["waist_y"], T["waist"] + site(.9), T["waist_d"] + site(1.0)
        hip_y_c = float(((J["hipc"] - J["neck_base"]) @ J["Rc"].T)[1] / H)   # hip joints in the chest frame
        crest_y = hip_y_c + T["crest"]
        top_y, bot_y = rib_bot + .30, crest_y - .15
        c_w = C.w(0, (top_y + bot_y) / 2, -.02)
        r_w = _v((ww, (top_y - bot_y) / 2 + .18, wd)) * H
        S.add(lambda p, c=c_w, r=r_w, R=C.R: ellipsoid(p, c, r, R), k=kU, bound=(c_w, float(r_w.max())))
        # the lower belly: the rectus "bullet" whose round end sits in the pelvis (R3, Hampton); fat goes here first
        # fat spreads the belly wide and low first (a broad apron, not a ball in front: R27)
        bel = .30 + T["belly"] * .35 + site(1.0) * .7
        c_b = C.w(0, lerp(wy, crest_y, .75) - .05 - site(1.0) * .5, wd * .35 + T["belly"] * .18 + site(1.0) * .25)
        r_b = _v((.40 + site(1.0) * 1.2, .34 + T["belly"] * .1 + site(1.0) * .9, bel)) * H
        S.add(lambda p, c=c_b, r=r_b, R=C.R: ellipsoid(p, c, r, R), k=kU * .8, bound=(c_b, float(r_b.max())))
        # the flank buttress (obliques) overhanging the iliac crest (R4)
        for sx in (1, -1):
            c_f = C.w(sx * (ww - .10 + site(.4)), crest_y + .10, -.05)
            r_f = _v((.14 + site(.8), .22, .25 + site(.4))) * H
            S.add(lambda p, c=c_f, r=r_f, R=C.R: ellipsoid(p, c, r, R), k=kU * .7, bound=(c_f, float(r_f.max())))

        # ---- pelvis (R6, R7): a forward-pitched rounded box, the trochanters the widest point of the hips (R18)
        pw, pd = T["pel"], T["pel_d"]
        c_p = Pf.w(0, T["crest"] - .40, -.12)
        R_p = Pf.Rw(rot_x(T["pel_pitch"]))
        h_p = _v((pw, .40, pd * .86)) * H
        S.add(lambda p, c=c_p, h=h_p, R=R_p: rbox(p, c, h, .32 * H, R), k=kU, bound=(c_p, float(np.linalg.norm(h_p))))
        for sx in (1, -1):
            # the hip mass: gluteus medius (a wedge with its apex at the head of the femur, R25) over the trochanter,
            # ONE long mass from the crest down into the outer thigh so the hip line runs waist -> crest -> the
            # trochanters (the widest point, R18) -> the thigh without a separate knob
            c_t = Pf.w(sx * (T["troch"] - .24 + site(.5)), .0, -.05)
            r_t = _v((lerp(.21, .18, fem) + site(.8), .50 * (1 - .35 * child), .27)) * H
            R_t = Pf.Rw(rot_z(-sx * 8))
            S.add(lambda p, c=c_t, r=r_t, R=R_t: ellipsoid(p, c, r, R), k=kU * 1.1, bound=(c_t, float(r_t.max())))
        # the glutes: ellipsoids flattened below at the fold for the "rather square crease" (R25, Loomis)
        gx, gy, grx, gry = T["glute"]
        for sx in (1, -1):
            # a flattened mass (not a ball): wide, tall, shallow, set high on the pelvis back (critic9 r1)
            c_gl = Pf.w(sx * gx * .92, gy + .08, -pd * .66 - site(.6) * .3)
            r_gl = _v((grx + .05 + site(.6), gry + .08 + site(.5), .18 + site(1.0) + .02 * fem)) * H
            fold = Pf.w(0, T["glute_fold"], 0)
            ny = Pf.R[1]

            def glute(p, c=c_gl, r=r_gl, R=Pf.R, f=fold, n=ny):
                return smax(ellipsoid(p, c, r, R), (f - p) @ n, .04 * H)
            S.add(glute, k=kU, bound=(c_gl, float(r_gl.max())))
        L["glute_fold_l"] = Pf.w(gx, T["glute_fold"], -pd)
        # pubic mound
        c_pm = Pf.w(0, -.14, pd * (.55 - .12 * fem))
        r_pm = _v((.18 + .04 * fem, .13, .11 - .02 * fem)) * H
        S.add(lambda p, c=c_pm, r=r_pm, R=C.R: ellipsoid(p, c, r, R), k=kU * .6, bound=(c_pm, float(r_pm.max())))
        L["asis_l"] = Pf.w(pw - .12, T["crest"] - .12, pd * .65)
        L["asis_r"] = Pf.w(-(pw - .12), T["crest"] - .12, pd * .65)
        L["crest_l"] = Pf.w(pw, T["crest"], -.05)
        L["troch_l"] = Pf.w(T["troch"], -.02, -.02)
        L["troch_r"] = Pf.w(-T["troch"], -.02, -.02)
        L["pubis"] = Pf.w(0, -.22, pd * .7)

        # ---- the back (R5): erector pair ("two corn dogs") making the spine furrow, scapula slabs, upper trapezius
        for sx in (1, -1):
            a, b = C.w(sx * .12, -.9, rc[2] - rr[2] * .70), C.w(sx * .12, hip_y_c + .25, -pd * .80)
            S.add(lambda p, a=a, b=b: round_cone(p, a, b, .075 * H, .095 * H), k=kU * .9, bound=((a + b) / 2, float(np.linalg.norm(b - a)) / 2 + .12 * H))
            c_s = C.w(sx * .40, -.55, rc[2] - rr[2] + .14)
            R_s = C.Rw(rot_y(-sx * 25) @ np.eye(3))
            r_s = _v((.25, .31, .16)) * H
            S.add(lambda p, c=c_s, r=r_s, R=R_s: ellipsoid(p, c, r, R), k=kU, bound=(c_s, float(r_s.max())))
        a, b = C.w(0, -.1, rc[2] - rr[2] - .02), C.w(0, hip_y_c + .4, -pd - .02)
        S.carve(lambda p, a=a, b=b: capsule(p, a, b, .035 * H), k=.05 * H, bound=((a + b) / 2, float(np.linalg.norm(b - a)) / 2 + .1 * H))

        # ---- shoulder girdle (R9-R12)
        sh = T["sh"]
        nr = T["neck_r"]
        tr = T["trap"] * (1 + mu * .6)
        for sx, sd in ((1, "l"), (-1, "r")):
            sho = J["sho_" + sd]
            sho_c = (sho - J["neck_base"]) @ J["Rc"].T / H        # the shoulder joint in the chest frame
            acr = C.w(sx * (abs(sho_c[0]) - .04), sho_c[1] + .07, sho_c[2] + .0)
            L["acromion_" + sd] = acr
            # clavicle: an S of two capsules from the pit to the acromion, bowed forward at its inner half (R9)
            c0 = C.w(sx * .10, -.10, nr * 1.15)
            c1 = C.w(sx * .42, -.06, nr * 1.1)
            c2 = acr + C.R[2] * .02 * H + C.R[1] * .0
            for a, b in ((c0, c1), (c1, c2)):
                S.add(lambda p, a=a, b=b, r=lerp(.034, .026, fem) * H: capsule(p, a, b, r), k=kJ * 2.0, bound=((a + b) / 2, float(np.linalg.norm(b - a)) / 2 + .1 * H))
            L["clav_" + sd] = c0
            # trapezius: a round cone from the back of the neck down to the acromion: the slope (R10, ck5)
            # the shoulder platform the neck rises from (R10): fills the top of the cage between the neck and the
            # acromion, under the trapezius and behind the clavicle
            c_pl = C.w(sx * .40, -.24, -.06)
            r_pl = _v((.36, .20, .32)) * H
            S.add(lambda p, c=c_pl, r=r_pl, R=C.R: ellipsoid(p, c, r, R), k=kU, bound=(c_pl, float(r_pl.max())))
            t0 = C.w(sx * .08, .10, -nr * .55)
            t1 = acr - C.R[2] * .05 * H - C.R[1] * .02 * H
            S.add(lambda p, a=t0, b=t1, r0=.19 * H * tr, r1=.10 * H: round_cone(p, a, b, r0, r1), k=kU,
                  bound=((t0 + t1) / 2, float(np.linalg.norm(t1 - t0)) / 2 + .2 * H))
            # the trapezius' lower diamond over the scapulae
            # pectoral plate (male; thinner on a woman, under the breast), from the sternum to the arm (R8, R12)
            pecm = T["pec"] * (1 + mu * 1.2)
            c_pe = C.w(sx * .31, -.44, front_z - .10)
            R_pe = C.Rw(rot_z(sx * 14))
            r_pe = _v((.36, .22, (.10 + .04 * pecm) * (1 - .6 * child))) * H
            S.add(lambda p, c=c_pe, r=r_pe, R=R_pe: ellipsoid(p, c, r, R), k=kJ * 1.2, bound=(c_pe, float(r_pe.max())))
            # armpit walls (R12): the front wall from the pec's lower edge to the arm, longer (attaches further down);
            # the rear (lat) wall deeper, thicker, rounder, starting lower on the torso (ck4)
            arm_f = sho + C.R[1] * (-.40 * H) + C.R[2] * (.05 * H) - C.R[0] * (sx * .06 * H)
            a = C.w(sx * .42, -.62, front_z - .14)
            S.add(lambda p, a=a, b=arm_f: round_cone(p, a, b, lerp(.12, .07, child) * H, lerp(.10, .07, child) * H), k=kJ * (1 + child), bound=((a + arm_f) / 2, float(np.linalg.norm(arm_f - a)) / 2 + .15 * H))
            arm_b = sho + C.R[1] * (-.36 * H) + C.R[2] * (-.12 * H) - C.R[0] * (sx * .05 * H)
            a = C.w(sx * (rr[0] - .20), rib_bot + .36, rc[2] - .12)
            S.add(lambda p, a=a, b=arm_b: round_cone(p, a, b, .12 * H, .12 * H), k=kU * .8, bound=((a + arm_b) / 2, float(np.linalg.norm(arm_b - a)) / 2 + .18 * H))
            L["armpit_f_" + sd] = arm_f
            L["armpit_b_" + sd] = arm_b
            L["pec_low_" + sd] = C.w(sx * .30, -.68, front_z + .02)
            # breasts (R8): on the pec, aimed outward, dropped by gravity, blended on the top only (ck18)
            if T["breast"] > .01:
                bs = T["breast"]
                rb = (.18 + site(.8) * .8) * H * bs
                sag = .12 + max(fa, 0) * .2
                # a teardrop: the upper pole slopes from the chest, the lower pole full; aimed ~38 deg outward (Proko ~45 across the round cage)
                R_br = C.Rw(rot_x(-18) @ rot_y(sx * 38))
                c_br = C.w(sx * .29, -.78 - sag * .5, front_z - .04) + R_br[2] * rb * .45
                r_br = _v((1.0, 1.12, .76)) * rb
                self._breasts = getattr(self, "_breasts", []) + [(c_br, r_br, R_br)]
                L["nipple_" + sd] = c_br + R_br[2] * r_br[2] - C.R[1] * rb * .15
            else:
                L["nipple_" + sd] = C.w(sx * .48, -.62, front_z + .02)
        # the neck stump the head lane's neck sits on (only up to the pit level; the neck itself is the head lane's)
        a, b = C.w(0, -.3, -.02), C.w(0, .25, .04)
        S.add(lambda p, a=a, b=b, r=nr * H: round_cone(p, a, b, r * 1.05, r), k=kU, bound=((a + b) / 2, .6 * H))
        # navel (R3): carved at the second third of pit -> pubis
        pit_y = -.10
        pub_y = float(((L["pubis"] - J["neck_base"]) @ J["Rc"].T)[1] / H)
        third = (pit_y - pub_y) / 3
        L["epigastric"] = C.w(0, pit_y - third, front_z)
        nav_y = pit_y - 2 * third
        nz = float(((c_b - J["neck_base"]) @ J["Rc"].T)[2] / H) + r_b[2] / H
        L["navel"] = C.w(0, nav_y, nz)
        c_n = C.w(0, nav_y, nz + .0)
        S.carve(lambda p, c=c_n: ellipsoid(p, c, _v((.035, .05, .06)) * H), k=.03 * H, bound=(c_n, .15 * H))
        # fat roll at the flanks (R27: abdomen and flanks thicken first; knees / ankles are the limbs' business)
        # ---- breasts last, blended on the top edge only
        self._bk = kU * 1.5
        self.fem, self.child, self.fat, self.muscle = fem, child, fat, muscle
        self._lines_build()

    def eval(self, p, want_mat=False):
        r = self.S.eval(p, want_mat)
        if not getattr(self, "_breasts", None):
            return r
        d, m = (r if want_mat else (r, None))
        yax = self.C.R[1]
        for c, rr, R in self._breasts:
            lb = np.sqrt(((p - c) ** 2).sum(-1)) - rr.max()
            need = lb < d + self._bk
            if not need.any():
                continue
            e = lb.copy()
            e[need] = ellipsoid(p[need], c, rr, R)
            y = (p - c) @ yax
            d = smin_top(e, d, self._bk, y, -rr[1] * .5, rr[1] * .5)
        return (d, m) if want_mat else d

    def _lines_build(self):
        """drawn lines (R3, R12, R25): the central groove, the pec's lower edge, the rib arch from the sternum tip,
        the gluteal folds and the inguinal lines (ASIS -> pubis)"""
        L = self._lm
        C = self.C
        T = self.T
        self._lines["linea_alba"] = Line([L["sternum_tip"], L["epigastric"], L["navel"]], "crease", .6)
        rb = float(((L["rib_bottom"] - self.J["neck_base"]) @ self.J["Rc"].T)[1] / self.J["H"])
        fz = T["rib_c"][2] + T["rib_r"][2] * .8
        for sx, sd in ((1, "l"), (-1, "r")):
            self._lines["rib_arch_" + sd] = Line([L["sternum_tip"], C.w(sx * .25, rb + .12, fz - .02),
                                                  C.w(sx * .45, rb + .02, fz - .15)], "crease", .7)
            self._lines["inguinal_" + sd] = Line([L["asis_" + sd], (L["asis_" + sd] + L["pubis"]) / 2 + C.R[1] * -.05 * C.H,
                                                  L["pubis"]], "crease", .8)
            if self.T["breast"] < .01:
                self._lines["pec_" + sd] = Line([C.w(sx * .08, -.62, fz + .02), L["pec_low_" + sd],
                                                 L["armpit_f_" + sd]], "crease", .8)

    def bounds(self):
        lo, hi = self.S.bounds()
        return lo - .01, hi + .01


def torso(J, fem=0.0, child=0.0, fat=.35, muscle=.4):
    return Torso(J, fem, child, fat, muscle)
