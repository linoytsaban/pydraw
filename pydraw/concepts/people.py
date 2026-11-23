"""People and the things people carry or play with (GenEval classes): person, bags, umbrella, tie, sports gear.
Every object is drawn standing/propped so its silhouette reads at 15-60 px in pixel art."""
from ..kit import *

# rule: people vary deterministically from inst.rng: diverse skin tones, natural hair, everyday clothes
SKINS = [(255, 219, 186), (241, 194, 160), (224, 172, 128), (198, 140, 98), (160, 105, 72), (118, 76, 52), (88, 58, 42)]
HAIRS = [(40, 30, 26), (62, 42, 30), (105, 70, 40), (150, 100, 55), (215, 175, 100), (165, 70, 35), (30, 26, 28)]
SHIRTS = [(205, 60, 55), (60, 110, 200), (60, 150, 90), (240, 190, 60), (235, 235, 230), (150, 80, 170),
          (245, 140, 60), (40, 150, 160), (225, 120, 150)]
PANTS = [(55, 80, 135), (45, 60, 100), (40, 40, 46), (185, 160, 120), (110, 110, 118), (75, 65, 55)]
SHOES = [(40, 34, 32), (235, 235, 235), (120, 70, 40), (50, 50, 60)]


def _ground_shadow(cv, x, y, rx, ry):
    cv.ellipse(x, y, rx, ry, (0, 0, 0), alpha=.18)


# ---------------------------------------------------------------- person
def draw_person(cv, ctx, inst):
    L, rng, h, x, y = ctx.L, inst.rng, inst.h, inst.x, inst.y
    f = -1 if inst.facing == "left" else 1
    skin = rng.choice(SKINS)
    hair = rng.choice(HAIRS)
    if skin[0] < 170 and hair[0] > 140:          # rule: very dark skin rarely pairs with blond hair; keep it plausible
        hair = HAIRS[rng.randrange(3)]
    shirt = color_of(inst, rng.choice(SHIRTS)) if inst.color else rng.choice(SHIRTS)
    pants = rng.choice(PANTS)
    # rule: trousers must contrast with the shirt, or the figure turns into one blob
    if sum(abs(a - b) for a, b in zip(pants, shirt)) < 120:
        pants = (40, 40, 46) if sum(shirt) > 300 else (185, 160, 120)
    shoes = rng.choice(SHOES)
    style = rng.choice(["short", "short", "long", "bun", "pony", "bald"] if rng.random() < .9 else ["cap"])
    sleeves = rng.random() < .55                 # long sleeves vs short sleeves (skin forearms)
    skirt = style in ("long", "pony", "bun") and rng.random() < .35
    pose = inst.pose
    seated_on = pose == "sitting" and inst.bound is not None and inst.rel == "on"
    far = lambda c: scale(c, .78)                # rule: limbs on the far side are darker, giving 3/4 depth

    lr = h * .043                                # limb radius
    ar = h * .036                                # arm radius
    if pose == "sitting":
        # rule: seated figure: hips on the seat (or the ground), thighs forward, shins down; body is ~.72 of standing
        hip_y = y if seated_on else y - h * .05
        sh_y = hip_y - h * .31
        hx = x - f * h * .04
        _ground_shadow(cv, x + f * h * .05, y if not seated_on else y + h * .02, h * .16, h * .025)
        for s, col in ((-1, far(pants)), (1, pants)):
            # rule: on a seat the thighs are level; on the ground the knees come up
            kx, ky = hx + f * h * .2 + s * h * .02, hip_y - (h * .02 if seated_on else h * .14)
            cv_foot_y = hip_y + (h * .22 if seated_on else h * .03)
            fx = kx + f * h * (.02 if seated_on else .07)
            lit_capsule(cv, L, hx + s * h * .025, hip_y - h * .03, kx, ky, lr * 1.05, col)
            lit_capsule(cv, L, kx, ky, fx, cv_foot_y - h * .02, lr * .9, col)
            lit_ellipse(cv, L, fx + f * h * .025, cv_foot_y - h * .015, h * .045, h * .022, shoes if s > 0 else far(shoes))
        torso_x = hx
    else:
        hip_y = y - h * .48
        sh_y = y - h * .80
        lean = {"running": .05, "walking": .015}.get(pose, 0) * f * h
        torso_x = x + lean
        _ground_shadow(cv, x, y, h * .14, h * .022)
        # legs: stride depends on pose
        stride = {"walking": .09, "running": .15}.get(pose, 0)
        for s, col in ((-1, far(pants)), (1, pants)):
            hipx = x + s * h * .045
            if pose == "running":
                # rule: running = near leg reaches forward with a bent knee, far leg kicks up behind
                if s > 0:
                    kx, ky = hipx + f * h * .11, y - h * .29
                    fx, fy = kx + f * h * .03, y
                else:
                    kx, ky = hipx - f * h * .02, y - h * .24
                    fx, fy = hipx - f * h * .17, y - h * .13
            elif stride:
                # rule: walking = scissor legs; the near leg goes forward, the far leg back
                fx = x + f * s * h * stride * 1.2
                kx = (hipx + fx) / 2 + f * h * .01
                ky, fy = y - h * .25, y
            else:
                fx = x + s * h * .055
                kx, ky, fy = (hipx + fx) / 2, y - h * .25, y
            lit_capsule(cv, L, hipx, hip_y, kx, ky, lr * 1.08, col)
            lit_capsule(cv, L, kx, ky, fx, fy - h * .045, lr * .95, col)
            # rule: shoes point the way the person faces (3/4 view), slightly larger than the ankle
            lit_ellipse(cv, L, fx + f * h * .022, fy - h * .02, h * .048, h * .024, shoes if s > 0 else far(shoes))
        if skirt:
            cv.poly([(torso_x - h * .1, hip_y - h * .04), (torso_x + h * .1, hip_y - h * .04),
                     (torso_x + h * .14, y - h * .3), (torso_x - h * .14, y - h * .3)], L.shade(pants, 0, .2, .95))

    # arms (behind torso for the far arm)
    sw = h * .115                                 # half shoulder width
    def arm(s, front):
        col_sleeve = shirt if front else far(shirt)
        col_skin = skin if front else far(skin)
        ax, ay = torso_x + s * sw, sh_y + h * .03
        if pose == "running":
            sx = f * s * .1
            ex, ey = ax + h * sx, ay + h * .14
            hx2, hy2 = ex + f * h * .09, ey - h * .05
        elif pose == "walking":
            ex, ey = ax + f * s * h * .045 + s * h * .015, ay + h * .15
            hx2, hy2 = ex + f * s * h * .04, ey + h * .13
        elif pose == "sitting":
            ex, ey = ax + s * h * .02 + f * h * .02, ay + h * .15
            hx2, hy2 = ex + f * h * .1, ey + h * .06
        else:
            # rule: relaxed arms hang slightly away from the body so the silhouette shows a gap
            ex, ey = ax + s * h * .03, ay + h * .155
            hx2, hy2 = ex + s * h * .015, ey + h * .15
        if sleeves:
            lit_capsule(cv, L, ax, ay, ex, ey, ar * 1.1, col_sleeve)
            lit_capsule(cv, L, ex, ey, hx2, hy2, ar, col_sleeve)
        else:
            lit_capsule(cv, L, ex, ey, hx2, hy2, ar * .85, col_skin)
            lit_capsule(cv, L, ax, ay, (ax + ex) / 2 + (ex - ax) * .1, (ay + ey) / 2 + (ey - ay) * .1, ar * 1.15, col_sleeve)
        lit_ellipse(cv, L, hx2, hy2 + h * .012, ar * 1.05, ar * 1.15, col_skin)

    arm(-f, False)
    # torso: rounded shoulders, tapering to the waist; shirt carries the prompt colour
    tw = h * .088
    cv.poly([(torso_x - sw, sh_y + h * .02), (torso_x + sw, sh_y + h * .02), (torso_x + tw, hip_y + h * .02),
             (torso_x - tw, hip_y + h * .02)],
            lambda px, py: L.shade(shirt, (px - torso_x) / (sw * 1.6), -.15 + .3 * (py - sh_y) / (hip_y - sh_y), .9))
    lit_capsule(cv, L, torso_x - sw + h * .02, sh_y + h * .035, torso_x + sw - h * .02, sh_y + h * .035, h * .04, shirt)
    if not skirt and pose != "sitting":
        cv.capsule(torso_x - tw, hip_y + h * .02, torso_x + tw, hip_y + h * .02, h * .018, L.shade(pants, 0, -.2, .9))
    # rule: a small V neckline in skin tone reads as "shirt" rather than a coloured block
    cv.poly([(torso_x - h * .03, sh_y + h * .005), (torso_x + h * .03, sh_y + h * .005), (torso_x + f * h * .005, sh_y + h * .05)], skin)
    arm(f, True)

    # neck + head
    head_cx = torso_x + f * h * .012
    head_cy = sh_y - h * .095
    hr_x, hr_y = h * .066, h * .077
    if style in ("long", "pony"):
        # rule: long hair = a rounded mass behind the head down to the shoulders, drawn BEFORE the neck
        # (drawn after, it reads as a beard)
        bx = head_cx - f * h * .012
        lit_ellipse(cv, L, bx, head_cy - h * .005, hr_x * 1.18, hr_y * 1.08, hair)
        drop = h * (.1 if style == "long" else .07)
        # rule: in 3/4 view the hair falls behind the far shoulder, keeping the chin/neck clear
        wid = hr_x * (.8 if style == "long" else .5)
        hx0 = bx - f * hr_x * (.4 if style == "long" else .85)
        cv.poly([(hx0 - wid, head_cy), (hx0 + wid, head_cy), (hx0 + wid * .95, sh_y + drop * .3),
                 (hx0 - wid * .95, sh_y + drop * .3)], L.shade(hair, -f * .3, 0, .9))
    lit_capsule(cv, L, torso_x, sh_y + h * .01, head_cx, head_cy + h * .04, h * .026, scale(skin, .9))
    if style == "bun":
        lit_ellipse(cv, L, head_cx - f * h * .015, head_cy - hr_y * 1.05, h * .035, h * .03, hair)
    # rule: 3/4 head = hair mass shifted back, face shifted toward the facing side
    if style != "bald":
        lit_ellipse(cv, L, head_cx - f * h * .008, head_cy - h * .012, hr_x * 1.08, hr_y * 1.02, hair)
    lit_ellipse(cv, L, head_cx + f * h * .009, head_cy + h * .01, hr_x * .9, hr_y * .88, skin)
    if style != "bald":
        # fringe across the top of the face
        cv.ellipse(head_cx + f * h * .004, head_cy - hr_y * .6, hr_x * .9, hr_y * .32, L.shade(hair, 0, -.6, .8))
    if style == "cap":
        capc = scale(shirt, .8) if inst.color else rng.choice(SHIRTS)
        cv.ellipse(head_cx, head_cy - hr_y * .6, hr_x * 1.05, hr_y * .55, L.shade(capc, 0, -.6, .8))
        cv.capsule(head_cx + f * hr_x * .3, head_cy - hr_y * .3, head_cx + f * hr_x * 1.5, head_cy - hr_y * .3, h * .012, scale(capc, .7))
    # ear on the far side of the face (visible in 3/4)
    cv.ellipse(head_cx - f * hr_x * .72, head_cy + h * .012, h * .013, h * .019, scale(skin, .88))
    # face details: only when the head is big enough to carry them (rule: < ~1 px details are skipped)
    px_scale = h / max(cv.h, 1)
    ey = head_cy + h * .006
    er = max(h * .0085, .55)
    for e in (-1, 1):
        exx = head_cx + f * h * .012 + e * h * .024
        cv.ellipse(exx, ey, er, er * 1.25, (35, 25, 25))
    if h > 60:
        cv.capsule(head_cx + f * h * .006 - h * .012, head_cy + h * .042, head_cx + f * h * .006 + h * .012, head_cy + h * .042,
                   max(.5, h * .004), (170, 80, 75))
        cv.ellipse(head_cx + f * h * .04, head_cy + h * .03, h * .012, h * .007, (240, 140, 130), alpha=.35)


# ---------------------------------------------------------------- umbrella
def draw_umbrella(cv, ctx, inst):
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    c = color_of(inst)
    rx = w / 2
    top = y - h
    rim = top + h * .36
    # shaft + J handle (rule: the hook is the umbrella's signature, keep it thick enough to survive pixelation)
    sr = max(.8, h * .018)
    cv.capsule(x, top + h * .05, x, y - h * .1, sr, (70, 60, 55))
    for i in range(6):
        a0, a1 = math.pi * i / 6, math.pi * (i + 1) / 6
        r = h * .055
        cv.capsule(x - r + r * math.cos(a0) * -1 + 0, y - h * .1 + r * math.sin(a0),
                   x - r - r * math.cos(a1), y - h * .1 + r * math.sin(a1), sr * 1.2, (110, 65, 40))
    _ground_shadow(cv, x, y, rx * .7, h * .03)
    # canopy: dome with scalloped rim, alternating lit gores
    n = 8

    def dome_y(px):
        t = (px - x) / rx
        return rim - (rim - top) * math.sqrt(max(0, 1 - t * t))
    sag = h * .05
    for i in range(n):
        x0 = x - rx + 2 * rx * i / n
        x1 = x - rx + 2 * rx * (i + 1) / n
        steps = 6
        pts = [(x0 + (x1 - x0) * k / steps, dome_y(x0 + (x1 - x0) * k / steps)) for k in range(steps + 1)]
        mx = (x0 + x1) / 2
        # rule: scalloped rim: the fabric sags up between rib tips
        pts += [(x1, rim), (mx + (x1 - mx) * .5, rim - sag * .75), (mx, rim - sag), (mx - (mx - x0) * .5, rim - sag * .75), (x0, rim)]
        nx = (mx - x) / rx
        # rule: alternate gores slightly lighter/darker, so the canopy reads as ribbed fabric, not a blob
        base = c if i % 2 == 0 else scale(c, .84)
        cv.poly(pts, L.shade(base, nx * .9, -.45, .75))
    for i in range(n + 1):    # rib tips
        px = x - rx + 2 * rx * i / n
        cv.ellipse(px, rim, max(.6, h * .012), max(.6, h * .012), (70, 60, 55))
    cv.ellipse(x, top - h * .02, max(.8, h * .015), max(1, h * .03), (70, 60, 55))


# ---------------------------------------------------------------- tie
def draw_tie(cv, ctx, inst):
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    c = color_of(inst)
    stripe = lighter(c, .45) if sum(c) < 600 else scale(c, .75)
    top = y - h
    # rule: a tie alone reads best as if worn by an invisible collar: white collar points + knot + long blade
    collar = (240, 240, 236)
    cw = w * .62
    cv.poly([(x - cw * .1, top), (x - cw, top + h * .02), (x - cw * .75, top + h * .14), (x - w * .16, top + h * .11)],
            L.shade(collar, -.4, -.2, .9))
    cv.poly([(x + cw * .1, top), (x + cw, top + h * .02), (x + cw * .75, top + h * .14), (x + w * .16, top + h * .11)],
            L.shade(collar, .4, -.2, .9))
    kt, kb = top + h * .02, top + h * .14
    blade = [(x - w * .13, kb - h * .01), (x + w * .13, kb - h * .01), (x + w * .42, y - h * .13), (x, y),
             (x - w * .42, y - h * .13)]

    def blade_col(px, py):
        # rule: diagonal stripes are the tie's texture cue
        t = ((px - x) + (py - top)) / max(1.0, h * .12)
        base = stripe if (t % 1.0) < .28 else c
        return L.shade(base, (px - x) / (w * .6), 0, .95)
    cv.poly(blade, blade_col)
    cv.poly([(x - w * .2, kt), (x + w * .2, kt), (x + w * .12, kb), (x - w * .12, kb)], L.shade(c, 0, -.3, .9))
    cv.poly([(x - w * .2, kt), (x + w * .2, kt), (x + w * .12, kb), (x - w * .12, kb)], lambda px, py: L.shade(scale(c, .85), 0, -.3, .9), alpha=.5)


# ---------------------------------------------------------------- backpack
def draw_backpack(cv, ctx, inst):
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    c = color_of(inst)
    dark = scale(c, .55)
    zip_c = (215, 215, 220)
    _ground_shadow(cv, x, y, w * .55, h * .04)
    top = y - h
    # rule: shoulder straps bulge out past both sides of the bag: the strongest "backpack, not box" cue
    for s in (-1, 1):
        pts = [(x + s * w * .3, top + h * .18), (x + s * w * .47, top + h * .38), (x + s * w * .5, y - h * .3),
               (x + s * w * .42, y - h * .08)]
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            lit_capsule(cv, L, ax, ay, bx, by, w * .065, dark)
    # top grab loop, standing up above the dome
    lr = max(.8, h * .028)
    loop = [(x - w * .12, top + h * .14), (x - w * .09, top + h * .03), (x, top + h * .005), (x + w * .09, top + h * .03),
            (x + w * .12, top + h * .14)]
    for (ax, ay), (bx, by) in zip(loop, loop[1:]):
        cv.capsule(ax, ay, bx, by, lr, dark)
    # body: dome top + straight sides + rounded bottom corners
    bw = w * .4
    bt = top + h * .1
    shade = lambda px, py: L.shade(c, (px - x) / (bw * 1.6), -.2 + .35 * (py - bt) / h, .9)
    cv.ellipse(x, bt + h * .22, bw, h * .22, shade)
    cv.poly([(x - bw, bt + h * .22), (x + bw, bt + h * .22), (x + bw, y - h * .1), (x - bw, y - h * .1)], shade)
    lit_capsule(cv, L, x - bw + h * .05, y - h * .08, x + bw - h * .05, y - h * .08, h * .05, scale(c, .9))
    # main zip follows the dome
    for i in range(8):
        a0, a1 = math.pi * (1 + i / 8), math.pi * (1 + (i + 1) / 8)
        cv.capsule(x + math.cos(a0) * bw * .82, bt + h * .25 + math.sin(a0) * h * .17,
                   x + math.cos(a1) * bw * .82, bt + h * .25 + math.sin(a1) * h * .17, max(.5, h * .011), zip_c)
    # front pocket: a separate rounded panel on the lower half, own zip + puller
    pk = scale(c, .8)
    pw, pt, pb = bw * .72, y - h * .45, y - h * .14
    cv.ellipse(x, pt + h * .06, pw, h * .07, L.shade(pk, 0, -.5, .85))
    cv.poly([(x - pw, pt + h * .06), (x + pw, pt + h * .06), (x + pw, pb), (x - pw, pb)], L.shade(pk, 0, .1, .95))
    lit_capsule(cv, L, x - pw + h * .04, pb, x + pw - h * .04, pb, h * .04, pk)
    cv.capsule(x - pw * .8, pt + h * .04, x + pw * .8, pt + h * .04, max(.5, h * .011), zip_c)
    cv.capsule(x + pw * .5, pt + h * .04, x + pw * .5, pt + h * .11, max(.6, h * .016), zip_c)


# ---------------------------------------------------------------- handbag
def draw_handbag(cv, ctx, inst):
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    c = color_of(inst)
    _ground_shadow(cv, x, y, w * .5, h * .04)
    bt = y - h * .6                                  # body top
    # rule: twin arched handles above a trapezoid body = handbag at a glance
    hr = max(.8, h * .035)
    for s, k in ((-1, .82), (1, 1.0)):
        cx = x + s * w * .03
        pts = [(cx - w * .26 + math.cos(a) * 0, 0) for a in ()]
        prev = None
        for i in range(17):
            a = math.pi * i / 16
            px, py = cx - math.cos(a) * w * .25, bt - math.sin(a) * h * .38
            if prev:
                cv.capsule(prev[0], prev[1], px, py, hr, scale(c, .6 * k + .1))
            prev = (px, py)
    cv.poly([(x - w * .38, bt), (x + w * .38, bt), (x + w * .5, y - h * .02), (x - w * .5, y - h * .02)],
            lambda px, py: L.shade(c, (px - x) / (w * .8), -.1 + .3 * (py - bt) / (h * .6), .9))
    lit_capsule(cv, L, x - w * .47, y - h * .03, x + w * .47, y - h * .03, h * .03, scale(c, .85))
    # flap + gold clasp
    cv.poly([(x - w * .38, bt), (x + w * .38, bt), (x + w * .3, bt + h * .2), (x, bt + h * .26), (x - w * .3, bt + h * .2)],
            L.shade(scale(c, .82), 0, -.4, .9))
    lit_ellipse(cv, L, x, bt + h * .25, max(1, w * .045), max(1, h * .045), (230, 190, 70))


# ---------------------------------------------------------------- suitcase
def draw_suitcase(cv, ctx, inst):
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    c = color_of(inst)
    _ground_shadow(cv, x, y, w * .6, h * .03)
    bt = y - h * .78
    bx0, bx1 = x - w * .5, x + w * .5
    # telescopic handle (rule: the pull handle + wheels distinguish a suitcase from a box or fridge)
    hr = max(.8, h * .018)
    gray = (105, 105, 112)
    cv.capsule(x - w * .2, bt, x - w * .2, y - h * .98, hr, gray)
    cv.capsule(x + w * .2, bt, x + w * .2, y - h * .98, hr, gray)
    cv.capsule(x - w * .22, y - h * .98, x + w * .22, y - h * .98, hr * 1.6, (45, 45, 50))
    # wheels
    for s in (-1, 1):
        cv.ellipse(x + s * w * .36, y - h * .03, max(1, h * .035), max(1, h * .035), (35, 35, 38))
    # shell with side depth
    # rule: a thin darker side strip (right edge) gives the shell thickness without breaking the rounded corners
    cv.poly([(bx1 - w * .1, bt + w * .1), (bx1, bt + w * .1), (bx1, y - h * .05), (bx1 - w * .1, y - h * .05)], L.shade(c, 1, 0, .3))
    r = w * .1
    lit_capsule(cv, L, bx0 + r, bt + r, bx1 - r, bt + r, r, c)
    cv.poly([(bx0, bt + r), (bx1 - w * .1, bt + r), (bx1 - w * .1, y - h * .05), (bx0, y - h * .05)],
            lambda px, py: L.shade(c, (px - x) / (w * 1.2), 0, .95))
    cv.poly([(bx0 + r, bt), (bx1 - r, bt), (bx1 - r, bt + r), (bx0 + r, bt + r)], L.shade(c, 0, 0, .95))
    # rule: vertical ribs on the shell, darker lines, read as a hard-shell case
    for k in (-.25, 0, .25):
        cv.capsule(x + k * w, bt + h * .06, x + k * w, y - h * .1, max(.6, w * .025), scale(c, .78))
    cv.capsule(bx0 + w * .04, bt + h * .3, bx1 - w * .04, bt + h * .3, max(.5, h * .008), scale(c, .7), alpha=.6)


# ---------------------------------------------------------------- frisbee
def draw_frisbee(cv, ctx, inst):
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    c = color_of(inst)
    # rule: frisbee floats just above the grass (mid-flight), tilted disc so both the rim and the top show
    cy = y - h * .62
    rx, ry = w / 2, h * .32
    _ground_shadow(cv, x, y - h * .02, rx * .7, h * .06)
    rot = -.18
    cv.ellipse(x, cy + ry * .35, rx, ry, scale(c, .6), rot=rot)
    lit_ellipse(cv, L, x, cy, rx, ry, c, rot=rot)
    cv.ellipse(x, cy, rx * .72, ry * .68, L.shade(scale(c, .9), 0, -.3, .95), rot=rot)
    lit_ellipse(cv, L, x, cy, rx * .58, ry * .52, lighter(c, .12), rot=rot)
    cv.ellipse(x - rx * .25, cy - ry * .25, rx * .2, ry * .14, (255, 255, 255), rot=rot, alpha=.45)
    if ctx.place in ("field", None) and h > 6:
        # motion lines behind it, sells "flying disc"
        for k in (-1, 0, 1):
            cv.capsule(x - rx * 1.25, cy + k * ry * .55, x - rx * 1.6, cy + k * ry * .55, max(.5, h * .02), (255, 255, 255), alpha=.5)


# ---------------------------------------------------------------- skis
def draw_skis(cv, ctx, inst):
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    c = color_of(inst)
    _ground_shadow(cv, x, y, w * .7, h * .02)
    # rule: poles behind the skis, crossed in an X with snow baskets: says "ski gear" even at 20 px
    pr = max(.5, w * .025)
    for s in (-1, 1):
        cv.capsule(x + s * w * .44, y - h * .02, x - s * w * .3, y - h * .82, pr, (150, 150, 158))
        cv.ellipse(x + s * w * .41, y - h * .08, w * .07, w * .03, (40, 40, 45))
        cv.capsule(x - s * w * .3, y - h * .82, x - s * w * .33, y - h * .9, pr * 1.8, (40, 40, 45))
    # rule: the pair stands upright side by side, tails in the snow, tips curled outward at the top
    sr = w * .1
    for s, col in ((-1, scale(c, .85)), (1, c)):
        bx, by = x + s * w * .14, y
        tx, ty = x + s * w * .12, y - h * .86
        lit_capsule(cv, L, bx, by, tx, ty, sr, col)
        # curled tip: short segments bending outward
        px, py = tx, ty
        for k in range(1, 4):
            a = k * .45
            nx_, ny_ = tx + s * w * .12 * (1 - math.cos(a)), ty - h * .1 * math.sin(a) / math.sin(1.35)
            lit_capsule(cv, L, px, py, nx_, ny_, sr * (1 - .1 * k), col)
            px, py = nx_, ny_
        # binding + a light racing stripe
        my = y - h * .4
        cv.poly([(bx - sr * 1.2, my - h * .05), (bx + sr * 1.2, my - h * .05), (bx + sr * 1.2, my + h * .04), (bx - sr * 1.2, my + h * .04)],
                L.shade((45, 45, 50), 0, 0, 1))
        cv.capsule(bx, y - h * .55, tx, y - h * .78, max(.5, sr * .35), lighter(col, .55))


# ---------------------------------------------------------------- snowboard
def draw_snowboard(cv, ctx, inst):
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    c = color_of(inst)
    accent = (245, 245, 240) if sum(c) < 560 else (40, 40, 48)
    _ground_shadow(cv, x, y, w * .7, h * .025)
    # rule: board leans a little; outline = wide rounded tip + tail with a pinched waist (sidecut)
    ang = .12
    cx, cy = x, y - h * .5
    hl = h * .49
    hw = w * .4
    pts = []
    n = 14
    for i in range(n + 1):                      # right edge, top to bottom
        t = -1 + 2 * i / n
        side = hw * (.84 + .16 * t * t)
        pts.append((cx + side, cy + t * (hl - hw * .9)))
    for i in range(9):                          # rounded tail
        a = math.pi * i / 8
        pts.append((cx + math.cos(a) * hw, cy + hl - hw * .9 + math.sin(a) * hw * .9))
    for i in range(n + 1):                      # left edge, bottom to top
        t = 1 - 2 * i / n
        side = hw * (.84 + .16 * t * t)
        pts.append((cx - side, cy + t * (hl - hw * .9)))
    for i in range(9):                          # rounded nose
        a = math.pi + math.pi * i / 8
        pts.append((cx + math.cos(a) * hw, cy - hl + hw * .9 + math.sin(a) * hw * .9))
    pts = rot_pts(pts, cx, cy, ang)

    def col(px, py):
        # rule: one bold diagonal graphic band across the deck (snowboards are graphic, surfboards plain)
        u = (px - cx) * .9 + (py - cy) * .45
        b = accent if abs(u) < hw * .35 else c
        return L.shade(b, (px - cx) / (hw * 1.8), 0, .95)
    cv.poly(pts, col)
    # bindings: dark highback trays across the board, splayed
    for t, sa in ((-.4, -.25), (.4, .25)):
        bx, by = rot_pts([(cx, cy + t * hl)], cx, cy, ang)[0]
        tray = rot_pts([(bx - hw * .75, by - hl * .07), (bx + hw * .75, by - hl * .07), (bx + hw * .75, by + hl * .07),
                        (bx - hw * .75, by + hl * .07)], bx, by, ang + sa)
        cv.poly(tray, L.shade((38, 38, 44), 0, 0, 1))
        sx0, sy0 = rot_pts([(bx - hw * .7, by)], bx, by, ang + sa)[0]
        sx1, sy1 = rot_pts([(bx + hw * .7, by)], bx, by, ang + sa)[0]
        cv.capsule(sx0, sy0, sx1, sy1, max(.5, hl * .018), (120, 120, 130))


# ---------------------------------------------------------------- kite
def draw_kite(cv, ctx, inst):
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    c = color_of(inst)
    second = lighter(c, .5) if sum(c) < 560 else scale(c, .7)
    top = y - h
    # diamond occupies the upper ~62% of the box; tail fills the rest
    dt, db = top, top + h * .62
    dm = top + h * .2
    left, right = x - w * .5, x + w * .5
    N, E, S, W = (x, dt), (right, dm), (x, db), (left, dm)
    C = (x, dm)
    # rule: four panels in two tones (quartered diamond) = classic kite read
    cv.poly([N, E, C], L.shade(c, .3, -.3, .9))
    cv.poly([N, C, W], L.shade(second, -.3, -.3, .9))
    cv.poly([W, C, S], L.shade(c, -.3, .3, .9))
    cv.poly([C, E, S], L.shade(second, .3, .3, .9))
    sp = max(.5, h * .012)
    cv.capsule(N[0], N[1], S[0], S[1], sp, (90, 70, 50))
    cv.capsule(W[0], W[1], E[0], E[1], sp, (90, 70, 50))
    # wavy tail with bows
    prev = S
    for i in range(1, 8):
        t = i / 7
        px = x + math.sin(t * 5) * w * .18
        py = db + (y - db) * t
        cv.capsule(prev[0], prev[1], px, py, max(.5, h * .008), (80, 70, 60))
        if i % 2 == 0:
            bw = w * .09
            cv.poly([(px - bw, py - bw * .6), (px, py), (px - bw, py + bw * .6)], second if i % 4 else c)
            cv.poly([(px + bw, py - bw * .6), (px, py), (px + bw, py + bw * .6)], second if i % 4 else c)
        prev = (px, py)
    # string trailing down-and-sideways out of frame (rule: a line to the ground says "flying kite")
    if inst.pose == "flying":
        sx = 1 if x < cv.w / 2 else -1
        cv.capsule(C[0], C[1] + h * .05, C[0] + sx * h * 1.2, C[1] + h * 2.5, max(.4, h * .005), (245, 245, 245), alpha=.45)


# ---------------------------------------------------------------- baseball bat
def draw_baseball_bat(cv, ctx, inst):
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    c = color_of(inst)
    f = -1 if inst.facing == "left" else 1
    _ground_shadow(cv, x, y, w * .45, h * .02)
    # rule: bat leans with the fat barrel on the ground and the thin handle up, knob at the top
    bx, by = x - f * w * .3, y - h * .05
    tx, ty = x + f * w * .32, y - h * .95
    n = 10
    for i in range(n):
        t0, t1 = i / n, (i + 1) / n
        # radius profile: barrel thick, tapering to handle
        r0 = h * (.068 - .046 * min(1, max(0, (t0 - .15) / .6)))
        lit_capsule(cv, L, bx + (tx - bx) * t0, by + (ty - by) * t0, bx + (tx - bx) * t1, by + (ty - by) * t1, r0, c)
    # grip tape near the handle + knob
    gx, gy = bx + (tx - bx) * .82, by + (ty - by) * .82
    cv.capsule(gx, gy, tx, ty, h * .022, L.shade((45, 40, 40), 0, -.2, .9))
    lit_ellipse(cv, L, tx + (tx - bx) * .02, ty + (ty - by) * .02, h * .032, h * .032, scale(c, .85))


# ---------------------------------------------------------------- baseball glove
def draw_baseball_glove(cv, ctx, inst):
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    c = color_of(inst, (160, 95, 45))
    f = -1 if inst.facing == "left" else 1
    edge = scale(c, .45)
    palm = scale(c, .78)
    lace = (235, 215, 180)
    _ground_shadow(cv, x, y, w * .5, h * .04)
    px0, py0 = x + f * w * .06, y - h * .4           # palm centre
    fr = w * .1
    # rule: four long separate fingers fanned upward, each with a dark outline so the gaps survive pixelation
    fingers = []
    for i, a in enumerate((-.05, .2, .45, .72)):
        aa = f * a
        bx, by = px0 + math.sin(aa) * h * .12, py0 - math.cos(aa) * h * .08
        tx, ty = px0 + math.sin(aa) * h * .5, py0 - math.cos(aa) * h * .52
        fingers.append((bx, by, tx, ty))
    thumb = (px0 - f * w * .2, py0 + h * .05, px0 - f * w * .5, py0 - h * .28)
    # web between thumb and index finger: laced lattice
    web = [(thumb[2], thumb[3]), (fingers[0][2] - f * fr * .5, fingers[0][3] + h * .1), (px0, py0 - h * .05), (thumb[0], thumb[1] - h * .05)]
    cv.poly(web, scale(c, .6))
    for k in range(3):
        t = (k + 1) / 4
        ax_, ay_ = web[0][0] + (web[1][0] - web[0][0]) * t, web[0][1] + (web[1][1] - web[0][1]) * t
        cv.capsule(ax_, ay_, px0 - f * w * .05, py0 - h * .02, max(.4, h * .01), lace, alpha=.8)
    for bx, by, tx, ty in [thumb] + fingers[::-1]:
        cv.capsule(bx, by, tx, ty, fr * 1.25, edge)
    for i, (bx, by, tx, ty) in enumerate([thumb] + fingers[::-1]):
        lit_capsule(cv, L, bx, by, tx, ty, fr, c if i % 2 else scale(c, .92))
        cv.capsule(bx + (tx - bx) * .3, by + (ty - by) * .3, tx, ty, max(.4, h * .008), lace, alpha=.6)
    # palm / heel of the glove + darker pocket
    cv.ellipse(px0, py0 + h * .1, w * .38, h * .3, edge)
    lit_ellipse(cv, L, px0, py0 + h * .1, w * .35, h * .28, c)
    lit_ellipse(cv, L, px0 + f * w * .04, py0 + h * .02, w * .22, h * .17, palm)
    # rule: a white baseball resting in the pocket makes "baseball glove" unambiguous
    br = h * .1
    bcx, bcy = px0 + f * w * .06, py0 + h * .05
    lit_ellipse(cv, L, bcx, bcy, br, br, (245, 243, 236))
    for sgn in (-1, 1):
        for k in range(4):
            a0, a1 = -.9 + k * .45, -.9 + (k + 1) * .45
            cv.capsule(bcx + sgn * br * .55 * math.cos(a0) * .6 + sgn * br * .2, bcy + br * .7 * math.sin(a0),
                       bcx + sgn * br * .55 * math.cos(a1) * .6 + sgn * br * .2, bcy + br * .7 * math.sin(a1),
                       max(.4, br * .07), (200, 40, 40))
    # wrist strap
    cv.capsule(px0 - w * .26, y - h * .07, px0 + w * .26, y - h * .07, h * .075, edge)
    lit_capsule(cv, L, px0 - w * .25, y - h * .07, px0 + w * .25, y - h * .07, h * .06, scale(c, .7))


# ---------------------------------------------------------------- skateboard
def draw_skateboard(cv, ctx, inst):
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    c = color_of(inst)
    f = -1 if inst.facing == "left" else 1
    # rule: 3/4 view from above: the deck is yawed ~20 degrees and foreshortened, so its top surface,
    # kicktails and four wheels all show (edge-on it reads as a plank)
    yaw = .22 * f
    k = .62
    Ld, Wd = w * .9, w * .3
    cy = y - h * .62
    co, si = math.cos(yaw), math.sin(yaw)
    lift = h * .16

    def P(u, v, dz=0.0):
        X = x + u * Ld / 2 * co - v * Wd / 2 * si
        Y = cy + (u * Ld / 2 * si + v * Wd / 2 * co) * k + dz
        Y -= lift * max(0, abs(u) - .72) / .28 * (1 if dz == 0 else .8)   # kicktails curl up
        return X, Y

    outline = []
    for i in range(32):                 # rounded-rectangle (superellipse) deck outline in deck coordinates
        t = i / 32 * 2 * math.pi
        cu, sv = math.cos(t), math.sin(t)
        outline.append((math.copysign(abs(cu) ** .35, cu), math.copysign(abs(sv) ** .8, sv)))
    thick = max(1.0, h * .045)
    _ground_shadow(cv, x, y - h * .04, w * .45, h * .1)
    wheel = (240, 230, 195)
    wr = h * .14
    for u in (-.6, .6):
        for v in (-.7, .7):
            wx, wy = P(u, v, 0)
            cv.capsule(wx, wy, wx, wy + thick + h * .1, max(.6, h * .04), (150, 150, 160))   # truck
            lit_ellipse(cv, L, wx, wy + thick + h * .17, wr * .85, wr, wheel if v > 0 else scale(wheel, .75))
    cv.poly([P(u, v, thick) for u, v in outline], L.shade(scale(c, .6), 0, .5, .6))
    top = [P(u, v) for u, v in outline]
    cv.poly(top, lambda px, py: L.shade(c, 0, -.85, .5))
    # rule: a lighter centre stripe on the deck graphic gives direction without turning the top black (keeps colour)
    s0, s1 = P(-.55, 0), P(.55, 0)
    cv.capsule(s0[0], s0[1], s1[0], s1[1], max(.6, Wd * k * .12), lighter(c, .45))
    for u in (-.6, .6):                 # truck bolts
        bx, by = P(u, 0)
        cv.ellipse(bx, by, max(.5, h * .03), max(.5, h * .02), scale(c, .5))


# ---------------------------------------------------------------- surfboard
def draw_surfboard(cv, ctx, inst):
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    c = color_of(inst)
    stripe = (245, 245, 240) if sum(c) < 600 else (60, 140, 200)
    # rule: surfboard stands upright, tail buried in sand, pointed nose up; centre stripe along its length
    bot = y + h * .02
    top = y - h
    pts = []
    n = 16
    for i in range(n + 1):
        t = i / n
        py = top + (bot - top) * t
        # rule: widest just below the middle, rounded-pointed nose, tail still broad where it enters the sand
        half = w * .5 * math.sin(math.pi * (.04 + t * .8)) ** .55
        pts.append((x + half, py))
    pts += [(2 * x - px, py) for px, py in reversed(pts)]
    cv.poly(pts, lambda px, py: L.shade(stripe if abs(px - x) < max(.6, w * .07) else c, (px - x) / (w * .7), 0, .95))
    # sand mound around the buried tail
    cv.ellipse(x, y, w * .75, h * .035, L.shade((225, 200, 150), 0, -.6, .8))


# ---------------------------------------------------------------- tennis racket
def draw_tennis_racket(cv, ctx, inst):
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    c = color_of(inst)
    _ground_shadow(cv, x, y, w * .4, h * .02)
    # rule: racket stands on its handle, head up: big oval frame + string grid + V throat
    hcx, hcy = x, y - h * .7
    rx, ry = w * .48, h * .29
    fr = max(1.2, w * .12)   # rule: thick frame so the prompt colour is a strong ring, not a hairline
    cv.ellipse(hcx, hcy, rx, ry, L.shade(c, 0, -.3, .9))
    cv.ellipse(hcx, hcy, rx - fr, ry - fr, (225, 230, 220) if ctx.place != "snow" else (170, 175, 170), alpha=.35)
    # strings
    sc = (240, 240, 230)
    sw = max(.35, w * .01)
    for k in range(-2, 3):
        u = k / 3
        dx = (rx - fr) * u
        dy = (ry - fr) * math.sqrt(max(0, 1 - u * u))
        cv.capsule(hcx + dx, hcy - dy, hcx + dx, hcy + dy, sw, sc)
        dy2 = (ry - fr) * u
        dx2 = (rx - fr) * math.sqrt(max(0, 1 - u * u))
        cv.capsule(hcx - dx2, hcy + dy2, hcx + dx2, hcy + dy2, sw, sc)
    # throat V + shaft + grip
    tb = y - h * .3
    cv.capsule(hcx - rx * .5, hcy + ry * .8, x, tb, fr * .7, L.shade(c, -.3, 0, .9))
    cv.capsule(hcx + rx * .5, hcy + ry * .8, x, tb, fr * .7, L.shade(c, .3, 0, .9))
    lit_capsule(cv, L, x, tb, x, y - h * .03, max(1, w * .07), c)
    lit_capsule(cv, L, x, y - h * .2, x, y - h * .02, max(1.1, w * .09), (40, 40, 45))


# ---------------------------------------------------------------- registry
concept("person", height=1.75, aspect=.38, row="front", setting="street", on_top=.55, default_color=None,
        synonyms=["man", "woman", "boy", "girl", "child", "kid", "guy", "lady", "pedestrian", "human", "adult",
                  "teenager", "student", "player", "tourist"],
        plurals={"person": "people", "man": "men", "woman": "women", "child": "children", "human": "humans",
                 "lady": "ladies", "guy": "guys"})(draw_person)
concept("umbrella", height=1.0, aspect=1.15, row="front", setting="beach", on_top=1.0, default_color=(215, 50, 60),
        synonyms=["parasol", "beach umbrella"])(draw_umbrella)
concept("tie", height=.42, aspect=.38, row="front", setting="table", default_color=(170, 30, 45),
        synonyms=["necktie", "neck tie", "bow tie"])(draw_tie)
concept("backpack", height=.5, aspect=.78, row="front", setting="room", default_color=(60, 110, 190),
        synonyms=["rucksack", "knapsack", "schoolbag", "school bag", "back pack"])(draw_backpack)
concept("handbag", height=.32, aspect=1.15, row="front", setting="table", default_color=(150, 60, 50),
        synonyms=["purse", "hand bag", "tote", "tote bag"])(draw_handbag)
concept("suitcase", height=.75, aspect=.6, row="front", setting="room", default_color=(70, 90, 120),
        synonyms=["luggage", "baggage", "trolley case", "suit case"])(draw_suitcase)
concept("frisbee", height=.18, aspect=1.6, row="front", setting="field", default_color=(240, 120, 40),
        synonyms=["flying disc"])(draw_frisbee)
concept("skis", height=1.7, aspect=.32, row="front", setting="snow", default_color=(210, 45, 45),
        synonyms=["ski", "pair of skis"])(draw_skis)
concept("snowboard", height=1.5, aspect=.3, row="front", setting="snow", default_color=(60, 170, 200))(draw_snowboard)
concept("kite", height=1.3, aspect=.62, row="sky", setting="field", flying=True, default_color=(230, 50, 60))(draw_kite)
concept("baseball bat", height=.85, aspect=.55, row="front", setting="field", default_color=(205, 160, 105),
        synonyms=["cricket bat", "softball bat"])(draw_baseball_bat)
concept("baseball glove", height=.3, aspect=.95, row="front", setting="field", default_color=(160, 95, 45),
        synonyms=["glove", "mitt", "baseball mitt", "catcher mitt"])(draw_baseball_glove)
concept("skateboard", height=.28, aspect=2.6, row="front", setting="street", default_color=(225, 90, 40),
        synonyms=["skate board", "longboard"])(draw_skateboard)
concept("surfboard", height=2.0, aspect=.28, row="front", setting="beach", default_color=(245, 200, 60),
        synonyms=["surf board", "surfing board"])(draw_surfboard)
concept("tennis racket", height=.68, aspect=.42, row="front", setting="field", default_color=(40, 120, 200),
        synonyms=["racket", "racquet", "tennis racquet"])(draw_tennis_racket)
