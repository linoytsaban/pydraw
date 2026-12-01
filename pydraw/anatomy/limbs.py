"""pydraw.anatomy.limbs (wave 17, body lane): the arm and the leg as SDF sculpts from construction rules.

Rules: docs/research17/units/torso_limbs.md (R<n>, checklist ck<n>).
  ARM  R11 the deltoid caps the arm from the acromion to halfway down the humerus, its outer edge outside the rib
       cage (ck3); R13 overlapping blocks at angles, the upper arm deep front-to-back; R14 + R17 the forearm is two
       blocks: the top broad side FORWARD, the bottom broad side OUT (thumb up / forward), the twist happens ALONG the
       forearm and the wrist box (w = 2 t) is solid with the hand (ck15, ck16); R15 the contours alternate: the outer
       peaks (deltoid high, the ridge muscle at the elbow) and the inner peaks (biceps, flexor mass lower) are staggered
       (ck2); R16 the elbow's three knobs, the inner condyle larger.
  LEG  R18 the femur slants in to the knee (the stance is set by person.skeleton; ck12), the trochanter mass is the
       torso's; R19 vastus lateralis high outside, vastus medialis teardrop low inside, adductor fullness near the
       groin; R20 the knee box with the patella above the joint line (ck11); R21 a straight shin, the calf behind the
       knee, its outer head higher, the inner fuller and lower (ck13); R22 the inner ankle higher, the outer lower and
       further back (ck14).
  Every segment tapers (ck1); blends inside a unit are larger than at the joints (k_unit / k_joint; ck19).
  fat: site weights (upper arm back .6, inner thigh .8, calf .3, knee .1, ankle / wrist .05; R27, ck21).
  muscle: the named muscle masses grow, the blends get crisper. Children: rounder, no definition.
Units: built in head heights H on segment frames (origin at the joint, local y up the bone, local z forward, local x
OUTWARD for either side). Pure numpy, rules only."""
import numpy as np
from .core import Part, Line, ellipsoid, rbox, round_cone, sphere, capsule, _v, SKIN
from .torso import axes_from, lerp, PadSculpt


class Seg:
    """a bone frame: origin at the upper joint a, the bone runs to b; local x = outward (side s), y = up the bone,
    z = forward. at(t, out, fwd) -> world point t along the bone (0 = a, 1 = b), offsets in head heights."""

    def __init__(self, a, b, s, H, fwd=(0, 0, 1)):
        self.a, self.b, self.s, self.H = _v(a), _v(b), s, H
        self.len = float(np.linalg.norm(self.b - self.a))
        R = axes_from(self.a - self.b, _v(fwd))          # rows: x, y (up the bone), z
        R[0] = R[0] * s                                    # x outward on either side
        self.R = R
        self.Rm = np.stack([R[0] * s, R[1], R[2]])         # a proper rotation (det +1) for oriented ellipsoids

    def at(self, t, out=0.0, fwd=0.0):
        return self.a + (self.b - self.a) * t + self.R[0] * out * self.H + self.R[2] * fwd * self.H

    def ell(self, S, t, out, fwd, r, k, mat=SKIN, tilt=None):
        c = self.at(t, out, fwd)
        rr = _v(r) * self.H
        R = self.Rm if tilt is None else tilt
        S.add(lambda p, c=c, rr=rr, R=R: ellipsoid(p, c, rr, R), k=k, mat=mat, bound=(c, float(rr.max()) * 1.02))
        return c


def _cone(S, a, b, ra, rb, k, mat=SKIN):
    S.add(lambda p, a=a, b=b: round_cone(p, a, b, ra, rb), k=k, mat=mat,
          bound=((a + b) / 2, float(np.linalg.norm(b - a)) / 2 + max(ra, rb)))


def _type(fem, child, muscle, fat):
    """girth factors by type: female limbs slimmer, muscles strap-like except thighs (R27, Loomis); child rounder"""
    g = lerp(1.0, .86, fem)
    g = lerp(g, .80, child)   # a school-age child's limbs are slender (est), the softness is in the blends
    mus = (lerp(1.0, .62, fem) * (1 + (muscle - .4) * 1.1)) * (1 - child * .7)
    fa = fat - .35
    return g, mus, fa


class Arm(Part):
    """one arm, side s (+1 = the subject's left), from the shoulder joint through the elbow to the wrist.
    J: skeleton (person.skeleton); acromion: the torso's acromion landmark (the arm's root, R9 / ck4)."""

    def __init__(self, J, s, acromion=None, fem=0.0, child=0.0, fat=.35, muscle=.4):
        super().__init__()
        self.S = PadSculpt()
        self.name = "arm_" + ("l" if s > 0 else "r")
        sd = "l" if s > 0 else "r"
        H = J["H"]
        g, mus, fa = _type(fem, child, muscle, fat)
        gd = g                                       # the deltoid keeps its size; the arm itself is thicker (critic9 r1)
        g = g * lerp(1.18, 1.0, child)
        soft = 1 + max(fa, 0) * 1.5 + child * .3
        kU = .16 * H * soft * (1 - max(muscle - .4, 0) * .4)
        kJ = .04 * H * soft
        sho, elb, wri = J["sho_" + sd], J["elb_" + sd], J["wri_" + sd]
        U = Seg(sho, elb, s, H)
        F = Seg(elb, wri, s, H)
        S = self.S
        L = self._lm
        fat_back = max(fa, -.2) * .6 * .2            # R27: the upper arm's back takes fat
        # humerus core: deep front-to-back (R13), tapering to the elbow
        fu = max(fa, -.2) * .35 * .2                  # general upper-arm fat (R27 .35-.6 weights)
        U.ell(S, .48, 0, -fu * .5, (.135 * g + fu, .62, .155 * g + fu), 0)
        # the deltoid (R11): an inverted triangle cap; the ball over the shoulder + the tail wedging into the outer
        # groove halfway down (insertion at .5); its outer edge sticks out past the rib cage (ck3)
        dm = lerp(1.0, mus ** .6, .7) * (1 - .3 * child)   # a child's shoulder is a soft round, not a muscle cap
        c_d = U.at(.06, .07, .0)
        r_d = _v((.16 * dm, .30, .22 * dm)) * H * gd
        S.add(lambda p, c=c_d, r=r_d, R=U.Rm: ellipsoid(p, c, r, R), k=kU, bound=(c_d, float(r_d.max())))
        _cone(S, U.at(.18, .08 * dm, .0), U.at(.50, .07, .0), .14 * H * gd * dm, .06 * H * g, kU)
        L["deltoid_ins_" + sd] = U.at(.5, .15 * g, 0)
        # biceps (front, peaking low ~.58) and triceps (back, peaking high ~.36): staggered contours (R15, ck2)
        U.ell(S, .58, -.01, .085, (.115 * g * mus ** .5, .30, .125 * g * mus), kU)
        U.ell(S, .36, .01, -.085 - fat_back * .5, (.13 * g * mus ** .5 + fat_back, .36, .13 * g * mus + fat_back), kU)
        # the inner (coraco-brachialis) fullness out of the armpit
        U.ell(S, .22, -.08, .0, (.10 * g, .26, .11 * g), kU)
        # the ridge (supinator longus) rises a third up the upper arm and swells to the elbow, outside (R15 Bridgman)
        c_rg = U.at(.92, .095 * g, .035)
        r_rg = _v((.085 * mus ** .5, .34, .10)) * H * g
        S.add(lambda p, c=c_rg, r=r_rg, R=F.Rm: ellipsoid(p, c, r, R), k=kU, bound=(c_rg, float(r_rg.max())))
        # the elbow (R16): olecranon at the back, the inner condyle larger than the outer; a bony, crisp blend
        S.add(lambda p, c=U.at(1.0, -.095 * g, -.01): sphere(p, c, .062 * H * g), k=kJ, bound=(U.at(1.0, -.095 * g, -.01), .1 * H))
        S.add(lambda p, c=U.at(1.0, .08 * g, -.01): sphere(p, c, .045 * H * g), k=kJ, bound=(U.at(1.0, .08 * g, -.01), .1 * H))
        S.add(lambda p, c=U.at(.98, 0, -.08 * g): sphere(p, c, .065 * H * g), k=kJ, bound=(U.at(.98, 0, -.08 * g), .1 * H))
        L["olecranon_" + sd] = U.at(.98, 0, -.145 * g)
        # forearm (R14): the top block, broad side FORWARD (wide across, x), the flexor mass inside (lower peak,
        # .32) and the extensors outside-back; the "drumstick": meaty top half, bone and tendon below (ck15)
        F.ell(S, .27, 0, -.01, (.19 * g, .36, .125 * g), kU)
        F.ell(S, .33, -.075 * g, .015, (.12 * g * mus ** .4, .34, .115 * g), kU)
        F.ell(S, .22, .06 * g, -.04, (.09 * g, .30, .095 * g), kU)
        # the bottom block, broad side OUT (deep front-to-back, z), narrow edge forward (R14): the twist is along the
        # forearm between the two blocks, never at the wrist (R17, ck16)
        F.ell(S, .72, 0, 0, (.078 * g, .32, .125 * g), kU)
        # the wrist box, w = 2t (hand_foot 16), solid with the hand; narrower than the forearm end and the palm
        c_w = F.at(.99, 0, 0)
        h_w = _v((.058, .05, .115)) * H * g
        S.add(lambda p, c=c_w, h=h_w, R=F.Rm: rbox(p, c, h, .045 * H * g, R), k=kJ, bound=(c_w, .2 * H))
        # the ulna head knob on the little-finger side, back of the wrist
        S.add(lambda p, c=F.at(.95, 0, -.10 * g): sphere(p, c, .035 * H * g), k=kJ, bound=(F.at(.95, 0, -.10 * g), .08 * H))
        L["wrist_" + sd] = wri
        L["elbow_" + sd] = elb
        self.U, self.F, self.s = U, F, s
        self._lines["elbow_crease_" + sd] = Line([U.at(.97, -.06, .09), U.at(1.0, 0, .11), U.at(.97, .05, .09)], "crease", .6)


class Leg(Part):
    """one leg, side s, from the hip joint through the knee to the ankle (the foot hangs on the ankle frame)"""

    def __init__(self, J, s, fem=0.0, child=0.0, fat=.35, muscle=.4):
        super().__init__()
        self.S = PadSculpt()
        self.name = "leg_" + ("l" if s > 0 else "r")
        sd = "l" if s > 0 else "r"
        H = J["H"]
        g, mus, fa = _type(fem, child, muscle, fat)
        g = g * lerp(lerp(1.08, 1.16, fem), 1.0, child)   # fuller limbs (critic9 r1: female lower legs were sticks)
        mus_th = lerp(mus, 1.0 * (1 + (muscle - .4)), fem * .7) * (1 - child * .6)   # female thighs keep their mass (R27)
        soft = 1 + max(fa, 0) * 1.5 + child * .6
        kU = .15 * H * soft * (1 - max(muscle - .4, 0) * .4)
        kJ = .045 * H * soft
        hip, knee, ank = J["hip_" + sd], J["knee_" + sd], J["ankle_" + sd]
        T = Seg(hip, knee, s, H)
        Sh = Seg(knee, ank, s, H)
        S = self.S
        L = self._lm
        fin = max(fa, -.2) * .8 * .22                  # inner thigh fat (R27 .8)
        fout = max(fa, -.2) * (.3 + .4 * fem) * .2       # outer thigh / saddle (female)
        gt = g * lerp(1.0, 1.08, fem)
        # femur core: tapers from the hip to the knee (r_knee ~ .55 r_top, R18; ck1)
        _cone(S, T.at(.0, -.02, -.02), T.at(.95, 0, .0), (.31 * gt + fin * .6) * H, .155 * H * g, 0)
        # vastus lateralis: the high outer bulge (R19, .25-.35 down)
        T.ell(S, .33, .11 * gt + fout, .0, (.19 * gt * mus_th ** .4 + fout, .54, .21 * gt), kU)
        # rectus femoris down the front
        T.ell(S, .45, .0, .10, (.17 * gt, .52, .14 * gt * mus_th ** .5), kU)
        # adductors: the upper inner fullness, reaching two-thirds down (R19)
        T.ell(S, .20, -.12 * gt - fin * .5, .0, (.18 * gt + fin, .38, .20 * gt + fin * .5), kU)
        # hamstrings behind
        T.ell(S, .50, .0, -.10, (.16 * gt, .50, .15 * gt), kU)
        # vastus medialis: the teardrop low inside, overhanging the knee (R19, .8)
        T.ell(S, .80, -.085 * g, .05, (.12 * g * mus_th ** .4, .19, .12 * g), kU)
        L["vm_" + sd] = T.at(.80, -.2 * g, .05)
        L["vl_" + sd] = T.at(.33, .27 * gt, 0)
        # the knee (R20): a box bevelled forward, the cap above the joint line, the inside larger; a crisp blend
        c_k = T.at(1.0, 0, .0)
        h_k = _v((.17, .15, .13)) * H * g
        S.add(lambda p, c=c_k, h=h_k, R=T.Rm: rbox(p, c, h, .13 * H * g, R), k=kU * .6, bound=(c_k, .3 * H))
        c_pt = T.at(.955, 0, .14 * g)
        r_pt = _v((.08, .09, .045)) * H * g
        S.add(lambda p, c=c_pt, r=r_pt, R=T.Rm: ellipsoid(p, c, r, R), k=kJ * 1.5, bound=(c_pt, .15 * H))
        L["patella_" + sd] = c_pt + T.R[2] * r_pt[2]
        S.add(lambda p, c=T.at(1.0, -.075 * g, -.01): sphere(p, c, .075 * H * g), k=kJ * 1.5, bound=(T.at(1.0, -.075 * g, -.01), .15 * H))
        S.add(lambda p, c=T.at(1.0, .075 * g, -.02): sphere(p, c, .06 * H * g), k=kJ * 1.5, bound=(T.at(1.0, .075 * g, -.02), .15 * H))
        # the shin (R21): the tibia's front edge straight from the knee to the inner ankle
        _cone(S, Sh.at(.02, -.01, .03), Sh.at(.97, -.02, .0), .14 * H * g, .095 * H * g, kJ)
        # the calf, behind the shin: the outer head higher (.27), the inner fuller and lower (.36) (R21, R23, ck13)
        mc = mus ** .3 * lerp(1.0, .95, fem)
        fc = max(fa, -.2) * .3 * .15
        Sh.ell(S, .26, .07 * g, -.13, (.13 * g * mc + fc, .27, .16 * g * mc + fc), kU)
        Sh.ell(S, .35, -.075 * g, -.14, (.15 * g * mc + fc, .30, .17 * g * mc + fc), kU)
        # soleus under them, then the Achilles tendon to the heel: the thinnest part is just above the ankle
        Sh.ell(S, .56, 0, -.08, (.12 * g, .28, .11 * g), kU)
        _cone(S, Sh.at(.70, 0, -.06), Sh.at(1.02, 0, -.10 * g), .055 * H * g, .045 * H * g, kU * .6)
        L["calf_lat_" + sd] = Sh.at(.26, .155 * g, -.085)
        L["calf_med_" + sd] = Sh.at(.35, -.18 * g, -.09)
        # the malleoli (R22): the inner higher, the outer lower and further back (ck14)
        mi = Sh.at(1.0, -.075 * g, .0) + Sh.R[1] * .06 * H
        mo = Sh.at(1.0, .075 * g, -.035)
        S.add(lambda p, c=mi: sphere(p, c, .05 * H * g), k=kJ, bound=(mi, .08 * H))
        S.add(lambda p, c=mo: sphere(p, c, .045 * H * g), k=kJ, bound=(mo, .08 * H))
        L["mall_in_" + sd], L["mall_out_" + sd] = mi, mo
        L["knee_" + sd], L["ankle_" + sd], L["hip_" + sd] = knee, ank, hip
        self.T, self.Sh, self.s = T, Sh, s


def study(kind, fem=0.0, child=0.0, fat=.35, muscle=.4):
    from . import person
    J = person.skeleton(fem > .5, "child" if child > .5 else "adult")
    if kind == "arm":
        return Arm(J, 1, None, fem, child, fat, muscle)
    return Leg(J, 1, fem, child, fat, muscle)
