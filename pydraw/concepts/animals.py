"""Large animals (GenEval classes): horse, sheep, cow, elephant, bear, zebra, giraffe, teddy bear.
Every animal is drawn in a local side-view frame (u forward toward the head, v up from the ground, both in
units of inst.h) so one recipe works at any size and mirrors with inst.facing."""
from ..kit import *

HOOF = (48, 40, 36)
EYE = (18, 14, 14)
IVORY = (240, 232, 205)
CREAM = (244, 230, 196)
PINK = (225, 150, 150)


class Frame:
    """Local frame: u forward (toward the head), v up; both in units of inst.h. Mirrors with facing."""

    def __init__(self, cv, ctx, inst):
        self.cv, self.L, self.ctx, self.inst = cv, ctx.L, ctx, inst
        self.f = -1 if inst.facing == "left" else 1
        self.x, self.y, self.s = inst.x, inst.y, inst.h
        self.px = getattr(cv, "unit", 1.0)

    def P(self, u, v):
        return (self.x + self.f * u * self.s, self.y - v * self.s)

    def uv(self, px, py):
        return ((px - self.x) * self.f / self.s, (self.y - py) / self.s)

    def ell(self, u, v, ru, rv, col, rot=0.0, pattern=None, lit=True, alpha=1.0):
        X, Y = self.P(u, v)
        # rule: local rotation is "front end up" positive; screen rotation flips with facing and y-down
        if lit:
            lit_ellipse(self.cv, self.L, X, Y, ru * self.s, rv * self.s, col, rot=-self.f * rot, alpha=alpha, pattern=pattern)
        else:
            self.cv.ellipse(X, Y, ru * self.s, rv * self.s, col, -self.f * rot, alpha)

    def cap(self, u1, v1, u2, v2, r, col, pattern=None, lit=True, alpha=1.0):
        a, b = self.P(u1, v1), self.P(u2, v2)
        if lit:
            lit_capsule(self.cv, self.L, a[0], a[1], b[0], b[1], r * self.s, col, pattern=pattern, alpha=alpha)
        else:
            self.cv.capsule(a[0], a[1], b[0], b[1], r * self.s, col, alpha)

    def taper(self, pts, r0, r1, col, pattern=None, lit=True):
        n = len(pts) - 1
        for i in range(n):
            r = r0 + (r1 - r0) * i / max(1, n - 1)
            self.cap(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], r, col, pattern, lit)

    def poly(self, pts, col, normal=(0, 0, 1)):
        nx, ny, nz = normal
        self.cv.poly([self.P(u, v) for u, v in pts], self.L.shade(col, nx * self.f, -ny, nz))

    def dot(self, u, v, r, col):
        # rule: eyes and nostrils never shrink below one pixel or they vanish in pixel art
        X, Y = self.P(u, v)
        rr = max(r * self.s, .6 * self.px)
        if col == EYE and getattr(self.inst, "pose", None) == "sleeping" and _night_on("doze2"):
            # rule (night characters 2, doze2): a sleeping side-view animal (bear, fox, deer ...) lies sunk in the grass
            # with its eye shut - a little downward arc - and z's rising from the head (it lay there wide awake)
            er = max(r * 1.25, .7 * self.px / self.s)
            w = max(.006, er * .32)
            self.cap(u - er * 1.2, v + er * .2, u, v - er * .35, w, EYE, lit=False)
            self.cap(u, v - er * .35, u + er * 1.1, v + er * .1, w, EYE, lit=False)
            if not getattr(self.inst, "_zzz", False):
                self.inst._zzz = True
                from .core import zzz
                zzz(self, u - .02, v + .1, night=self.ctx.time == "night")
            return
        self.cv.ellipse(X, Y, rr, rr, col)

    def leg(self, hip, knee, foot_u, r0, r1, col, hoof=None, hoof_h=.03, pattern=None):
        """Two-segment leg: hip -> knee (thick) -> foot on the ground (thin), optional hoof."""
        self.cap(hip[0], hip[1], knee[0], knee[1], r0, col, pattern)
        self.cap(knee[0], knee[1], foot_u, max(r1, hoof_h), r1, col, pattern)
        if hoof:
            self.cap(foot_u, hoof_h * .6, foot_u + .004, hoof_h * .6, r1 * 1.15, hoof, lit=True)

    def blob(self, parts, col, pattern=None):
        """One seamless soft body from several ellipses ("e", u, v, ru, rv) and capsules ("c", u1, v1, u2, v2, r).
        rule: a body built from overlapping primitives is shaded from ONE smooth height field (soft max of
        the parts' domes), so the torso, hump and neck read as a single mass instead of stacked balloons."""
        K = 45.0

        def heights(u, v):
            acc, hit = 0.0, False
            for p in parts:
                if p[0] == "e":
                    _, pu, pv, ru, rv = p
                    du, dv = (u - pu) / ru, (v - pv) / rv
                    r2 = du * du + dv * dv
                    if r2 < 1:
                        h = min(ru, rv) * math.sqrt(1 - r2)
                    else:
                        continue
                else:
                    _, ua, va, ub, vb, r = p
                    dx, dy = ub - ua, vb - va
                    l2 = dx * dx + dy * dy or 1e-9
                    t = ((u - ua) * dx + (v - va) * dy) / l2
                    t = 0 if t < 0 else 1 if t > 1 else t
                    ex, ey = u - ua - t * dx, v - va - t * dy
                    d2 = (ex * ex + ey * ey) / (r * r)
                    if d2 < 1:
                        h = r * math.sqrt(1 - d2)
                    else:
                        continue
                hit = True
                acc += math.exp(K * h)
            return math.log(acc) / K if hit else 0.0

        e = .006
        L, f = self.L, self.f

        def color(px, py):
            u, v = self.uv(px, py)
            h0 = heights(u, v)
            gu = (heights(u + e, v) - h0) / e
            gv = (heights(u, v + e) - h0) / e
            nx, ny, nz = -f * gu, gv, 1.0
            n = math.sqrt(nx * nx + ny * ny + 1) or 1
            b = pattern(px, py, col) if pattern else col
            return L.shade(b, nx / n, ny / n, nz / n)
        # rule: the union is filled in one pass (one colour evaluation per pixel, no overdraw)
        pad = 1.0 / self.s
        if self.cv.ss == 1:
            pad = .55 / self.s      # pixel art: thin parts stay at least one pixel wide

        def inside(px, py):
            u, v = self.uv(px, py)
            for p in parts:
                if p[0] == "e":
                    ru, rv = max(p[3], pad), max(p[4], pad)
                    du, dv = (u - p[1]) / ru, (v - p[2]) / rv
                    if du * du + dv * dv <= 1:
                        return True
                else:
                    _, ua, va, ub, vb, r = p
                    r = max(r, pad)
                    dx, dy = ub - ua, vb - va
                    l2 = dx * dx + dy * dy or 1e-9
                    t = ((u - ua) * dx + (v - va) * dy) / l2
                    t = 0 if t < 0 else 1 if t > 1 else t
                    ex, ey = u - ua - t * dx, v - va - t * dy
                    if ex * ex + ey * ey <= r * r:
                        return True
            return False
        xs, ys = [], []
        for p in parts:
            if p[0] == "e":
                for su, sv in ((-1, -1), (1, 1)):
                    X, Y = self.P(p[1] + su * p[3], p[2] + sv * p[4])
                    xs.append(X); ys.append(Y)
            else:
                for (pu, pv) in ((p[1], p[2]), (p[3], p[4])):
                    for su in (-1, 1):
                        X, Y = self.P(pu + su * p[5], pv + su * p[5])
                        xs.append(X); ys.append(Y)
        self.cv.fill(inside, (min(xs), min(ys), max(xs), max(ys)), color)


def coat_of(inst, default):
    """Prompt colour on the coat, else the species default."""
    return color_of(inst, default) if inst.color else color_of(inst)


def fur(F, k=.18, seed=3, base_fn=None):
    """Subtle low-frequency mottling so big coats are not flat plastic."""
    def pat(px, py, b):
        u, v = F.uv(px, py)
        b = base_fn(u, v, b) if base_fn else b
        return scale(b, 1 - k / 2 + k * fbm(u * 9, v * 9, seed))
    return pat


def stripe_pattern(F, dark, light_override=None, duty=.46):
    """Zebra stripes: vertical on the body, bending to diagonal on the haunch, horizontal on legs."""
    # rule: stripe period never drops below 3 reference pixels, so stripes survive at 128 px
    per = max(3.0 * F.px, F.s * .062)

    def pat(px, py, b):
        u, v = F.uv(px, py)
        if light_override:
            b = light_override
        du = (px - F.x) * F.f
        dv = F.y - py
        if v < .40:                         # legs: horizontal bands
            ph = dv
        elif u < -.2:                       # haunch: diagonal sweep toward the tail
            ph = du * .8 - (dv - F.s * .55) * .7
        else:                               # body, neck, head: vertical with a slight bend
            ph = du + math.sin(v * 7) * F.s * .02
        t = (ph / per) % 1.0
        return dark if t < duty else b
    return pat


def giraffe_pattern(F, patch, line):
    """Giraffe: irregular polygon patches separated by a pale network (jittered Voronoi)."""
    # rule: patch cells keep at least 5 reference pixels across so the net reads in pixel art
    cell = max(5.0 * F.px, F.s * .065)
    lw = max(1.0 * F.px, cell * .16)
    seed = F.inst.k * 17 + 5

    def pat(px, py, b):
        u, v = F.uv(px, py)
        if v < .17:                          # rule: giraffe lower legs fade to plain cream
            return line
        gx, gy = ((px - F.x) * F.f) / cell, (F.y - py) / cell
        ix, iy = math.floor(gx), math.floor(gy)
        d1 = d2 = 9.0
        best = 0
        for j in (-1, 0, 1):
            for i in (-1, 0, 1):
                cx, cy = ix + i, iy + j
                ox = noise(cx * 1.7, cy * 1.3, seed)
                oy = noise(cx * 1.1, cy * 1.9, seed + 1)
                d = math.hypot(gx - cx - .15 - ox * .7, gy - cy - .15 - oy * .7)
                if d < d1:
                    d1, d2, best = d, d1, cx * 7 + cy * 13
                elif d < d2:
                    d2 = d
        if (d2 - d1) * cell < lw:
            return line
        return scale(b, .9 + .2 * noise(best * .37, 0, seed + 2))
    return pat


# ---------------------------------------------------------------- horse + zebra
def _night_on(name):
    import os
    ev = dict(kv.split("=") for kv in os.environ.get("PYDRAW_EXP", "").split(",") if "=" in kv)
    return ev.get(name, "1") != "0"


def gallop_leg(F, hip, knee, hoof, r0, r1, col, hoof_c=None, pattern=None):
    """a leg with a free foot (running): hip -> knee -> hoof / paw anywhere, not planted on the ground"""
    F.cap(hip[0], hip[1], knee[0], knee[1], r0, col, pattern)
    F.cap(knee[0], knee[1], hoof[0], hoof[1], r1, col, pattern)
    if hoof_c:
        F.cap(hoof[0], hoof[1], hoof[0] + .006, hoof[1] - .012, r1 * 1.15, hoof_c)


def motion_marks(F, back_u, vs, ground_lift=0.0):
    """rule (night, run2): speed lines streak behind a runner (at heights vs) and dust puffs kick up on the ground"""
    sl = (236, 236, 230)
    for k, v in enumerate(vs):
        u0 = back_u - .03 * k
        F.cap(u0, v, u0 - .2 + .05 * (k % 2), v, max(.006, .55 * F.px / F.s), sl, lit=False, alpha=.75)
    for du, r in ((-.0, .045), (-.12, .035), (-.22, .025)):
        X, Y = F.P(back_u + .1 + du, 0)
        F.cv.ellipse(X, Y + ground_lift * F.s - r * F.s * .5, r * F.s * 1.3, r * F.s, (214, 200, 172), 0, .8)


def start_run(F, inst):
    """rule (night, run2): a running side-view animal is drawn mid-stride, airborne over its shadow; the frame
    shrinks a little so the longer stride fits its box. Returns True when the gallop applies."""
    if inst.pose not in ("running", "jumping") or not _night_on("run2"):
        return False   # (jumping / leaping / hopping = the same suspended phase, a little higher)
    F.s *= .9
    F.x += F.f * .04 * F.s
    F.y -= (.07 if inst.pose == "running" else .2) * F.s
    return True


def gallop(F, hip, r0, r1, col, front, near, hoof=None, pattern=None, paw=None):
    """one leg of the gallop from its hip: near fore reaches forward, far fore folds under, near hind pushes under
    the body, far hind stretches back"""
    hu, hv = hip
    if front and near:
        knee, foot = (hu + .14, hv * .8), (hu + .3, hv * .62)
    elif front:
        knee, foot = (hu + .12, hv * .66), (hu + .03, hv * .42)
    elif near:
        knee, foot = (hu - .06, hv * .55), (hu + .08, hv * .24)
    else:
        knee, foot = (hu - .16, hv * .72), (hu - .36, hv * .58)
    gallop_leg(F, hip, knee, foot, r0, r1, col, hoof, pattern)
    if paw is not None:
        F.ell(foot[0] + (.015 if front else -.015), foot[1], r1 * 1.6, r1 * .95, paw)
    return foot


def draw_equine(cv, ctx, inst, zebra=False):
    F = Frame(cv, ctx, inst)
    run = inst.pose == "running" and _night_on("run2")
    if run:
        # rule (night, run2): a galloping horse = the suspended phase - fore legs reaching / folded, hind legs
        # stretched back, body lifted over its shadow, tail and mane streaming; the frame shrinks to fit the stride
        F.s *= .9
        F.x += F.f * .07 * F.s
        F.y -= .07 * F.s
    c = coat_of(inst, None)
    if zebra:
        # rule: zebra prompt colour is the base coat, stripes stay dark (black zebra -> white stripes)
        dark = (30, 26, 30) if inst.color != "black" else (236, 234, 228)
        base = c
        # rule: coloured zebras get thinner stripes so the prompt colour owns most of the coat
        pat = stripe_pattern(F, dark, duty=.46 if inst.color in (None, "white", "black") else .36)
        mane = dark
        leg_lo = base
        muzzle = (40, 34, 36) if inst.color != "black" else (60, 56, 58)
    else:
        base = c
        pat = fur(F, .14)
        # rule: horses carry a darker mane, tail and lower legs ("points") than the coat
        mane = (38, 28, 24) if inst.color not in ("black",) else (20, 16, 16)
        if inst.color in ("white", "gray", "grey", "silver", "cream"):
            mane = scale(base, .78)
        leg_lo = mix(base, mane, .55) if not inst.color else scale(base, .78)
        muzzle = scale(base, .7)
    far = scale(base, .72)
    k = 1.06 if zebra else 1.0           # rule: zebras are stockier than horses
    # tail
    if zebra:
        F.taper([(-.47, .70), (-.53, .60), (-.55, .48)], .018, .014, base, pat)
        F.taper([(-.55, .50), (-.56, .40), (-.55, .33)], .03, .02, mane)    # rule: zebra tail ends in a dark tuft
    elif run:
        F.taper([(-.46, .7), (-.57, .69), (-.67, .64), (-.76, .6), (-.84, .58)], .06, .04, mane, fur(F, .25, 7))
    else:
        F.taper([(-.46, .7), (-.54, .6), (-.57, .46), (-.57, .32), (-.53, .2)], .06, .04, mane,
                fur(F, .25, 7))      # rule: a long flowing horse tail, the signature from behind
    # far legs (darker)
    if run:
        gallop_leg(F, (.24, .48), (.34, .33), (.27, .22), .058 * k, .03 * k, far, HOOF, pat if zebra else None)
        gallop_leg(F, (-.30, .5), (-.46, .34), (-.66, .27), .068 * k, .03 * k, far, HOOF, pat if zebra else None)
    else:
        F.leg((.24, .48), (.28, .22), .27, .058 * k, .03 * k, far, HOOF, pattern=pat if zebra else None)
        F.leg((-.30, .5), (-.38, .23), -.33, .068 * k, .03 * k, far, HOOF, pattern=pat if zebra else None)
    # body: haunch + barrel + chest
    F.blob([("e", -.28, .57, .18 * k, .18 * k), ("e", 0, .545, .34, .17 * k), ("e", .25, .57, .16 * k, .18 * k),
            ("c", .25, .6, .32, .74, .14 * k), ("c", .32, .74, .38, .85, .11 * k), ("c", .38, .85, .43, .92, .08)],
           base, pat)   # neck arched, thick at the base
    # mane along the crest
    if zebra:
        # rule: zebra mane is short and upright, striped dark/light
        for i in range(7):
            t = i / 6
            u, v = .23 + .17 * t, .76 + .2 * t
            F.cap(u - .045, v + .02, u - .065, v + .06, .018, mane if i % 2 == 0 else (236, 234, 228))
    else:
        F.taper([(.22, .76), (.29, .86), (.36, .94), (.41, .985)], .035, .03, mane, fur(F, .3, 9))
        if run:   # the mane streams back off the crest
            for t in (.2, .5, .8):
                u, v = .22 + .19 * t, .78 + .2 * t
                F.cap(u, v, u - .09, v + .025, .016, mane)
        F.cap(.45, .97, .48, .925, .02, mane)       # forelock
    # head: wedge from poll to muzzle
    F.ell(.455, .9, .075, .065, base, pattern=pat)
    F.taper([(.45, .91), (.53, .84), (.6, .77)], .062, .046, base, pat)
    F.ell(.605, .77, .048, .043, muzzle)      # rule: a long head ending in a dark soft muzzle
    # ears
    for du, sh in ((.0, .85), (-.035, 1.0)):
        F.poly([(.41 + du, .955), (.445 + du, .955), (.425 + du, 1.0 if not zebra else 1.01)], scale(base, sh) if not zebra else base,
               (0, .6, .8))
    if zebra:
        F.ell(.43, .985, .022, .03, base)     # rule: zebra ears are larger and rounder than a horse's
    F.dot(.485, .905, .013, EYE)
    F.dot(.625, .78, .009, (20, 16, 16))
    # near legs
    if run:
        gallop_leg(F, (.27, .48), (.43, .4), (.58, .33), .062 * k, .032 * k, base, HOOF, pat if zebra else None)
        gallop_leg(F, (-.26, .51), (-.33, .3), (-.2, .14), .072 * k, .032 * k, base, HOOF, pat if zebra else None)
        if not zebra:
            F.cap(.48, .37, .58, .33, .033, leg_lo)
            F.cap(-.27, .25, -.2, .14, .033, leg_lo)
        motion_marks(F, -.62, (.72, .55, .4), .07)
        return
    F.leg((.27, .48), (.31, .22), .33, .062 * k, .032 * k, base if zebra else base, HOOF, pattern=pat if zebra else None)
    F.leg((-.26, .51), (-.35, .23), -.29, .072 * k, .032 * k, base, HOOF, pattern=pat if zebra else None)
    if not zebra:
        # rule: dark lower legs (socks) over the near legs read as "horse", not "dog"
        F.cap(.31, .22, .33, .04, .033, leg_lo)
        F.cap(-.35, .23, -.29, .04, .033, leg_lo)


def draw_horse(cv, ctx, inst):
    draw_equine(cv, ctx, inst, zebra=False)


def draw_zebra(cv, ctx, inst):
    draw_equine(cv, ctx, inst, zebra=True)


# ---------------------------------------------------------------- giraffe
def draw_giraffe(cv, ctx, inst):
    F = Frame(cv, ctx, inst)
    patch = coat_of(inst, None)
    # rule: coloured giraffes keep the net pale but tinted, so the prompt colour dominates the coat
    line = CREAM if not inst.color else mix(patch, (255, 252, 240), .45)
    if inst.color == "white":
        line = (200, 190, 170)
    pat = giraffe_pattern(F, patch, line)
    far = scale(patch, .75)
    farline = scale(line, .78)
    farpat = giraffe_pattern(F, far, farline)
    mane = scale(patch, .6)
    # tail
    F.taper([(-.25, .56), (-.28, .45), (-.29, .36)], .009, .008, line)
    F.ell(-.29, .34, .015, .03, (45, 32, 26))
    # far legs: long and thin
    F.leg((.09, .52), (.11, .27), .11, .032, .018, far, HOOF, .02, farpat)
    F.leg((-.18, .49), (-.23, .25), -.19, .034, .018, far, HOOF, .02, farpat)
    # body: high shoulder, sloping back
    F.ell(-.17, .52, .1, .095, patch, pattern=pat)
    F.ell(-.05, .55, .19, .095, patch, rot=.25, pattern=pat)
    F.ell(.08, .6, .11, .115, patch, pattern=pat)
    # neck: the signature, very long and steep
    F.taper([(.07, .63), (.15, .76), (.22, .86), (.27, .92)], .07, .035, patch, pat)
    # short mane along the back of the neck
    F.taper([(.02, .72), (.11, .83), (.19, .92), (.24, .96)], .016, .014, mane)
    # head
    F.ell(.285, .935, .042, .036, patch, pattern=pat)
    F.taper([(.29, .935), (.34, .91), (.38, .88)], .033, .024, patch)
    F.ell(.385, .88, .025, .022, mix(patch, (80, 60, 45), .5))
    # ossicones (rule: two knobbed horns are what separates a giraffe from a long-necked horse)
    for du, sh in ((-.012, .8), (.01, 1.0)):
        F.cap(.275 + du, .96, .27 + du, .99, .008, scale(line, sh))
        F.ell(.27 + du, .993, .012, .01, (60, 42, 32))
    F.ell(.245, .955, .025, .011, patch, rot=.3)      # ear sticking back
    F.dot(.31, .945, .009, EYE)
    # near legs
    F.leg((.12, .52), (.14, .27), .15, .034, .019, patch, HOOF, .02, pat)
    F.leg((-.15, .49), (-.2, .25), -.16, .036, .019, patch, HOOF, .02, pat)


# ---------------------------------------------------------------- elephant
def draw_elephant(cv, ctx, inst):
    F = Frame(cv, ctx, inst)
    base = coat_of(inst, None)
    far = scale(base, .72)
    pat = fur(F, .12, 11)
    nail = mix(base, IVORY, .6)
    # tail
    F.taper([(-.48, .74), (-.54, .6), (-.55, .45)], .012, .01, base)
    F.ell(-.55, .43, .014, .03, scale(base, .5))
    # far legs: pillars
    F.cap(.25, .5, .25, .085, .085, far)
    F.cap(-.33, .5, -.34, .09, .09, far)
    # body: one huge rounded mass, back rising to the shoulder
    # (near legs and domed head belong to the same soft mass)
    F.blob([("e", -.25, .6, .26, .29), ("e", .0, .62, .38, .31), ("e", .36, .7, .19, .2), ("e", .33, .82, .14, .1),
            ("c", .3, .5, .305, .09, .09), ("c", -.27, .5, -.265, .095, .095)], base, pat)
    # trunk: long, hanging, curling forward at the tip (rule: the trunk is the signature, make it thick)
    F.taper([(.47, .64), (.54, .5), (.57, .36), (.575, .22), (.585, .12), (.62, .07), (.66, .1)],
            .07, .03, base, pat)
    # tusks
    F.taper([(.47, .5), (.53, .41), (.6, .38), (.64, .41)], .024, .012, IVORY)
    # ear: big flap over the side of the head (rule: ears drawn darker so they separate from the head)
    F.ell(.26, .63, .175, .255, scale(base, .45), rot=-.12, lit=False)
    F.ell(.265, .635, .158, .238, scale(base, .92), rot=-.12)
    F.ell(.25, .65, .1, .17, scale(base, .7), rot=-.12, lit=False, alpha=.4)
    F.dot(.475, .74, .014, EYE)
    # near legs with toenails
    for u, r in ((.3, .09), (-.27, .095)):
        for d in (-.04, 0, .04):
            F.ell(u + .005 + d + .02, .025, .016, .016, nail)


# ---------------------------------------------------------------- sheep
def draw_sheep(cv, ctx, inst):
    F = Frame(cv, ctx, inst)
    wool = coat_of(inst, None)
    # rule: sheep face and legs are dark (black-faced breed), the strongest cue next to the wool cloud
    face = (48, 40, 38) if inst.color != "black" else (22, 18, 18)
    if inst.color == "black":
        wool = (58, 54, 54)
    legc = face
    farleg = scale(face, .8)
    # far legs
    F.cap(.24, .32, .25, .03, .029, farleg)
    F.cap(-.25, .32, -.26, .03, .029, farleg)
    F.ell(.25, .025, .036, .022, HOOF)
    F.ell(-.26, .025, .036, .022, HOOF)
    # wool cloud: ring of puffs + core (rule: scalloped outline = wool)
    cx, cy, rx, ry = -.03, .5, .39, .22
    wpat = fur(F, .2, 13)
    F.ell(cx, cy, rx, ry, wool, pattern=wpat)
    n = 12
    for i in range(n):
        a = i * 2 * math.pi / n + .2
        u, v = cx + math.cos(a) * rx * .92, cy + math.sin(a) * ry * .95
        r = .1 if math.sin(a) > -.3 else .085
        F.ell(u, v, r, r * .92, wool, pattern=wpat)
    F.ell(cx - .02, cy + .02, rx * .8, ry * .8, wool, pattern=wpat)
    # tail puff
    F.ell(-.45, .58, .06, .055, wool, pattern=wpat)
    # near legs
    F.cap(.29, .32, .3, .03, .031, legc)
    F.cap(-.21, .32, -.22, .03, .031, legc)
    F.ell(.3, .025, .038, .022, HOOF)
    F.ell(-.22, .025, .038, .022, HOOF)
    # head: dark, long, nose down, with floppy sideways ears
    F.ell(.35, .7, .05, .03, face, rot=.5)          # far ear
    F.taper([(.37, .7), (.45, .6), (.49, .53)], .085, .058, face)
    F.ell(.33, .66, .07, .028, scale(face, 1.15), rot=.35)   # near ear sticking back
    F.ell(.37, .76, .075, .055, wool, pattern=wpat)      # rule: woolly topknot ties the head to the body
    F.dot(.43, .66, .011, (215, 200, 170))
    F.dot(.5, .54, .007, (15, 12, 12))


# ---------------------------------------------------------------- cow
def draw_cow(cv, ctx, inst):
    F = Frame(cv, ctx, inst)
    seed = inst.k * 7 + 21
    if inst.color in (None, "white"):
        base, spot = (238, 236, 230), (38, 34, 36)        # Holstein: white with black patches
    else:
        # rule: coloured cows keep white patches so the prompt colour stays the body colour
        base, spot = coat_of(inst, None), (240, 238, 232)
    if inst.shade != 1.0 and inst.color in (None, "white"):
        base = color_of(inst, base)

    def pat(px, py, b):
        u, v = F.uv(px, py)
        n = fbm(u * 4.2 + seed, v * 4.2, seed)
        if inst.color is None:
            hit = n > .56
        elif inst.color == "white":
            hit = n > .7                     # rule: an explicitly white cow keeps only a few small patches
        else:
            hit = n > .64                    # rule: fewer patches on coloured cows
        return spot if hit and v > .2 else b
    far = scale(base, .75)
    farspot = scale(spot, .75)

    def farpat(px, py, b):
        return scale(pat(px, py, base), .75)
    # tail with tuft
    F.taper([(-.5, .76), (-.54, .58), (-.55, .38)], .013, .011, base)
    F.ell(-.55, .36, .018, .04, (50, 40, 36))
    # far legs
    F.leg((.26, .42), (.28, .18), .27, .065, .044, far, HOOF, .035, farpat)
    F.leg((-.36, .44), (-.4, .18), -.37, .07, .044, far, HOOF, .035, farpat)
    # boxy body: thick capsule + hip bone (rule: straight back and square rump = cow, not horse)
    F.blob([("c", -.36, .57, .24, .58, .23), ("e", -.38, .71, .1, .08), ("c", .22, .62, .42, .7, .15),
            ("e", .36, .5, .07, .1)], base, pat)
    # udder
    F.ell(-.17, .36, .085, .06, PINK)
    for d in (-.04, .0, .04):
        F.cap(-.17 + d, .32, -.17 + d, .285, .012, PINK)
    # head: broad, nose down
    F.taper([(.47, .8), (.52, .68), (.56, .6)], .085, .075, base, pat)
    F.ell(.575, .565, .07, .055, (232, 160, 160))   # pink muzzle
    F.dot(.61, .565, .01, (90, 50, 50))
    # horns + ears
    F.taper([(.45, .86), (.42, .92), (.44, .96)], .02, .012, IVORY)
    F.taper([(.49, .86), (.48, .92), (.5, .955)], .02, .012, scale(IVORY, .85))
    F.ell(.4, .8, .07, .03, base, rot=.25)
    F.ell(.405, .8, .045, .017, PINK, rot=.25)
    F.dot(.5, .76, .013, EYE)
    # near legs
    F.leg((.29, .42), (.31, .18), .32, .068, .046, base, HOOF, .035, pat)
    F.leg((-.33, .44), (-.36, .18), -.32, .074, .046, base, HOOF, .035, pat)


# ---------------------------------------------------------------- bear
def draw_bear(cv, ctx, inst):
    F = Frame(cv, ctx, inst)
    base = coat_of(inst, None)
    far = scale(base, .72)
    pat = fur(F, .22, 17)
    polar = inst.color == "white"
    muzzle = mix(base, (215, 180, 140), .45) if not polar else scale(base, .96)
    if inst.color == "black":
        muzzle = (150, 115, 85)      # rule: black bears have a tan muzzle
    paw = scale(base, .55) if not polar else (60, 55, 55)
    # far legs (short, massive)
    F.cap(.25, .4, .27, .08, .085, far)
    F.cap(-.3, .4, -.32, .08, .09, far)
    # body: rump + long barrel + flat belly + shoulder hump + neck + head as one soft mass
    # rule: the hump above the front legs and a low heavy belly are the bear signature
    F.blob([("e", -.3, .54, .2, .25), ("e", -.04, .55, .4, .24), ("c", -.3, .4, .24, .4, .13),
            ("e", .14, .67, .22, .23), ("c", .28, .58, .44, .5, .15), ("e", .47, .53, .13, .125),
            ("c", .3, .42, .32, .07, .09), ("c", -.25, .42, -.23, .07, .1)], base, pat)
    F.ell(.43, .66, .045, .045, scale(base, .8))     # far ear
    F.ell(.4, .64, .05, .05, base)
    F.ell(.4, .64, .025, .025, scale(base, .6), lit=False)
    F.taper([(.54, .5), (.6, .47), (.63, .46)], .065, .05, muzzle)
    F.ell(.655, .47, .028, .024, (20, 16, 16))
    F.dot(.52, .57, .014, EYE)
    # near legs with dark paws
    for u, r in ((.3, .09), (-.25, .1)):
        F.ell(u + .045, .035, r * 1.05, .035, paw)
    F.ell(-.5, .6, .03, .03, base)                   # stub tail


# ---------------------------------------------------------------- teddy bear (seated plush, 3/4 front)
def draw_teddy(cv, ctx, inst):
    F = Frame(cv, ctx, inst)
    base = coat_of(inst, None)
    pad = mix(base, (250, 232, 200), .55)
    if inst.color == "white":
        pad = (225, 205, 180)
    if inst.color == "black":
        pad = (120, 105, 95)
    pat = fur(F, .2, 23)
    t = .045      # rule: 3/4 view = face features shifted toward the facing side
    # back leg / far arm
    F.cap(-.22, .5, -.36, .33, .085, scale(base, .8))
    # legs stretched toward the viewer, round foot pads
    F.ell(-.2, .12, .15, .12, base, pattern=pat)
    F.ell(.22, .12, .15, .12, base, pattern=pat)
    # body (pear)
    F.ell(0, .34, .29, .27, base, pattern=pat)
    F.ell(t * .5, .31, .16, .16, pad, pattern=pat)     # tummy
    F.ell(-.3, .1, .075, .085, pad)
    F.ell(.33, .1, .075, .085, pad)
    # near arm
    F.cap(.24, .5, .37, .32, .085, base, pat)
    F.ell(.385, .3, .06, .06, pad)
    # ribbon bow (rule: bow contrasts with the body so it never steals the prompt colour)
    warm = inst.color in ("red", "pink", "maroon", "crimson", "scarlet", "orange", "magenta")
    bow = (55, 95, 205) if warm else (205, 40, 55)
    # head
    for e in (-1, 1):
        F.ell(e * .2 + t * .3, .88, .095, .095, base, pattern=pat)
        F.ell(e * .2 + t * .3, .875, .05, .05, pad)
    F.ell(t * .3, .7, .27, .23, base, pattern=pat)
    bx, by = t * .5, .5
    F.poly([(bx, by), (bx - .12, by + .06), (bx - .12, by - .06)], bow, (0, 0, 1))
    F.poly([(bx, by), (bx + .12, by + .06), (bx + .12, by - .06)], bow, (0, 0, 1))
    F.ell(bx, by, .035, .035, scale(bow, .9))
    F.ell(t, .64, .12, .09, pad)                      # muzzle
    F.ell(t * 1.2, .68, .045, .032, (35, 25, 22))      # nose
    F.cap(t * 1.2, .66, t * 1.2, .62, .008, (35, 25, 22), lit=False)
    for e in (-1, 1):                                  # button eyes with a glint
        F.dot(t + e * .1, .76, .028, EYE)
        F.dot(t + e * .1 + .01, .77, .008, (250, 250, 250))


# ---------------------------------------------------------------- registry
concept("horse", height=1.75, aspect=1.25, row="mid", setting="field", animal=True, on_top=.62,
        default_color=(140, 84, 44),
        synonyms=["pony", "stallion", "mare", "foal", "colt", "filly", "steed", "mustang", "stallion horse", "racehorse"],
        implied_colors={"palomino": "golden", "chestnut": "brown"},
        natural_colors={"brown": (135, 80, 42), "white": (238, 235, 228), "black": (38, 32, 30),
                        "gray": (150, 150, 155), "golden": (212, 160, 85)},
        plurals={"pony": "ponies"})(draw_horse)
concept("zebra", height=1.5, aspect=1.3, row="mid", setting="field", animal=True, on_top=.62,
        default_color=(240, 238, 232), synonyms=[])(draw_zebra)
concept("giraffe", height=5.0, aspect=.8, row="mid", setting="field", animal=True, on_top=.55,
        default_color=(196, 116, 48), synonyms=[])(draw_giraffe)
concept("elephant", height=3.1, aspect=1.32, row="mid", setting="field", animal=True, on_top=.9,
        default_color=(132, 130, 136), synonyms=["pachyderm", "mammoth"],
        natural_colors={"gray": (132, 130, 136), "white": (225, 222, 218)})(draw_elephant)
concept("sheep", height=.95, aspect=1.32, row="front", setting="field", animal=True, on_top=.75,
        default_color=(242, 240, 232), synonyms=["lamb", "ram", "ewe"],
        natural_colors={"white": (242, 240, 232)})(draw_sheep)
concept("cow", height=1.55, aspect=1.45, row="mid", setting="field", animal=True, on_top=.8,
        default_color=(238, 236, 230),
        synonyms=["calf", "bull", "ox", "cattle", "heifer", "steer", "bullock", "dairy cow"],
        natural_colors={"brown": (130, 78, 45), "black": (40, 36, 38)},
        plurals={"calf": "calves", "ox": "oxen"})(draw_cow)
concept("bear", height=1.15, aspect=1.6, row="mid", setting="field", animal=True, on_top=.85,
        default_color=(112, 70, 40), synonyms=["cub", "bear cub", "kodiak"],
        implied_colors={"polar bear": "white", "grizzly": "brown", "grizzly bear": "brown", "brown bear": "brown",
                        "black bear": "black"},
        natural_colors={"brown": (112, 70, 40), "white": (238, 235, 225), "black": (40, 36, 38)},
        plurals={"grizzly": "grizzlies"})(draw_bear)
concept("teddy bear", height=.4, aspect=.95, row="front", setting="room", on_top=.95,
        default_color=(190, 128, 66),
        synonyms=["teddy", "plush bear", "stuffed bear", "teddy bear toy", "plushie", "stuffed animal", "plush toy",
                  "teddybear"],
        natural_colors={"brown": (165, 105, 55), "white": (240, 236, 226)},
        plurals={"teddy": "teddies"})(draw_teddy)
