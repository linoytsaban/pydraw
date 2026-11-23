"""Sci-fi, fantasy and special vehicles: robot, astronaut, rocket, ufo, alien, hot air balloon, helicopter, tractor,
submarine, ambulance, police cruiser, spaceship, ghost, snowmobile, wheelchair.
Each is built around one signature silhouette (antenna box head, fishbowl helmet, finned cone, saucer + dome,
striped teardrop, rotor bar...) so it reads at 20-70 px in pixel art."""
from ..kit import *
from ..colorcheck import name_of

TIRE = (32, 32, 35)
HUB = (175, 178, 185)
LAMP = (255, 245, 200)
GLASS = ((200, 228, 248), (80, 115, 150))
GLOW = (120, 235, 255)


def _shadow(cv, x, y, rx, ry, a=.2):
    cv.ellipse(x, y, rx, ry, (0, 0, 0), alpha=a)


def _rrect(x0, y0, x1, y1, r, n=4):
    if x0 > x1:
        x0, x1 = x1, x0
    r = max(0.0, min(r, (x1 - x0) / 2, (y1 - y0) / 2))
    pts = []
    for cx, cy, a0 in ((x1 - r, y0 + r, -math.pi / 2), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, math.pi / 2), (x0 + r, y0 + r, math.pi)):
        for i in range(n + 1):
            a = a0 + (math.pi / 2) * i / n
            pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
    return pts


def _vgrad(L, base, top, bot, k=1.3):
    span = max(1e-6, bot - top)
    return lambda px, py: L.shade(base, 0, -.8 + k * (py - top) / span, .6)


def _glass(ctx, top, bot):
    a, b = GLASS if ctx.time != "night" else ((95, 105, 135), (40, 45, 65))
    span = max(1e-6, bot - top)
    return lambda px, py: mix(a, b, min(1, max(0, (py - top) / span)))


def _wheel(cv, L, cx, cy, r, hub=HUB, hub_k=.45):
    cv.ellipse(cx, cy, r, r, TIRE)
    lit_ellipse(cv, L, cx, cy, r * .9, r * .9, (44, 43, 42))   # rule: warm-neutral rubber, never reads as 'blue'
    lit_ellipse(cv, L, cx, cy, r * hub_k, r * hub_k, hub)
    cv.ellipse(cx, cy, r * hub_k * .35, r * hub_k * .35, scale(hub, .6))


def _night(ctx):
    return ctx.time == "night"


def _tone(c, k):
    """A darker/lighter tone of c that still reads as the same colour name (else c itself)."""
    t = scale(c, k)
    return t if name_of(t) == name_of(c) else c


def _contrast(c, a, b):
    """Pick whichever of a / b differs more from c (keeps accents visible on any prompt colour)."""
    d = lambda p: sum(abs(u - v) for u, v in zip(p, c))
    return a if d(a) >= d(b) else b


# ---------------------------------------------------------------- robot
@concept("robot", height=1.3, aspect=.62, row="front", setting="street", on_top=1.0,
         synonyms=["android", "droid", "toy robot", "humanoid robot", "mech"], default_color=(170, 178, 190))
def draw_robot(cv, ctx, inst):
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    f = -1 if inst.facing == "left" else 1
    c = color_of(inst)
    dark = scale(c, .62)
    joint = (70, 72, 80)
    glow = (255, 70, 60) if inst.color in ("blue", "cyan", "turquoise", "teal") else GLOW
    _shadow(cv, x, y, w * .42, h * .03)
    # rule: robot = boxes on stubby legs: square head + bigger square torso, chunky feet, antenna with a ball
    # legs: thick grey pistons + flat boot blocks
    for s in (-1, 1):
        lx = x + s * w * .17
        cv.capsule(lx, y - h * .36, lx, y - h * .08, w * .075, L.shade(joint, s * .4, 0, .9))
        lit_box(cv, L, lx - w * .13, y - h * .1, lx + w * .13, y, h * .02, dark if s < 0 else c, side=f)
    # arms: shoulder ball, segmented arm, pincer claw
    for s in (-1, 1):
        ax = x + s * w * .4
        col = scale(c, .78) if s == -f else c
        lit_ellipse(cv, L, ax, y - h * .62, w * .09, w * .09, col)
        cv.capsule(ax, y - h * .6, ax + s * w * .04, y - h * .4, w * .05, joint)
        cx_, cy_ = ax + s * w * .04, y - h * .37
        # rule: open pincer claws (a U) instead of hands say "machine"
        cv.capsule(cx_ - w * .05, cy_, cx_ - w * .06, cy_ + h * .07, max(.7, w * .03), dark)
        cv.capsule(cx_ + w * .05, cy_, cx_ + w * .06, cy_ + h * .07, max(.7, w * .03), dark)
        cv.capsule(cx_ - w * .05, cy_, cx_ + w * .05, cy_, max(.7, w * .035), dark)
    # torso box
    tx0, tx1, tt, tb = x - w * .34, x + w * .34, y - h * .7, y - h * .34
    lit_box(cv, L, tx0, tt, tx1, tb, h * .04, c, side=f)
    # chest panel: dark screen with coloured buttons/lights (rule: blinking panel = robot, not a box)
    px0, px1, pt, pb = x - w * .2, x + w * .2, tt + h * .06, tt + h * .2
    cv.poly(_rrect(px0, pt, px1, pb, h * .02), (40, 45, 60))
    for i, lc in enumerate(((255, 80, 70), (250, 210, 60), (90, 220, 120))):
        cv.ellipse(px0 + (px1 - px0) * (.22 + .28 * i), (pt + pb) / 2, max(.7, w * .04), max(.7, w * .04), lc)
    cv.capsule(x - w * .2, tb - h * .06, x + w * .2, tb - h * .06, max(.6, h * .012), dark)
    # neck
    cv.poly([(x - w * .07, tt), (x + w * .07, tt), (x + w * .07, tt - h * .05), (x - w * .07, tt - h * .05)], joint)
    # head box
    hx0, hx1, ht, hb = x - w * .27, x + w * .27, y - h * .93, y - h * .74
    lit_box(cv, L, hx0, ht, hx1, hb, h * .03, c, side=f)
    # ear bolts
    for s in (-1, 1):
        cv.ellipse(x + s * w * .29, (ht + hb) / 2, max(.7, w * .05), max(.8, h * .035), dark)
    # antenna + glowing ball
    cv.capsule(x, ht, x, y - h * .99, max(.6, w * .025), joint)
    cv.ellipse(x, y - h * .99, w * .07, w * .07, (255, 80, 70))
    # rule: big round glowing eyes + a grille mouth are the face; eyes glow brighter at night
    ey = ht + (hb - ht) * .4
    for s in (-1, 1):
        ex = x + f * w * .03 + s * w * .11
        cv.ellipse(ex, ey, w * .085, w * .085, (30, 34, 44))
        cv.ellipse(ex, ey, w * .06, w * .06, glow)
        if _night(ctx):
            cv.ellipse(ex, ey, w * .14, w * .14, glow, alpha=.25)
    my = ht + (hb - ht) * .78
    cv.poly([(x - w * .12, my - h * .02), (x + w * .12, my - h * .02), (x + w * .12, my + h * .015), (x - w * .12, my + h * .015)], (40, 45, 60))
    for k in (-1, 0, 1):
        cv.capsule(x + k * w * .06, my - h * .015, x + k * w * .06, my + h * .01, max(.4, w * .012), (150, 155, 165))


# ---------------------------------------------------------------- astronaut
@concept("astronaut", height=1.85, aspect=.56, row="front", setting="field", on_top=1.0,
         synonyms=["spaceman", "cosmonaut", "spacewoman", "space explorer"], plurals={"spaceman": "spacemen"},
         default_color=(240, 240, 236))
def draw_astronaut(cv, ctx, inst):
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    f = -1 if inst.facing == "left" else 1
    suit = color_of(inst)
    seam = scale(suit, .72)
    trim = (225, 80, 50) if inst.color in (None, "white", "gray", "grey", "silver") else (240, 240, 236)
    far = lambda c: scale(c, .78)
    _shadow(cv, x, y, w * .4, h * .025)
    # rule: astronaut = puffy white suit with fat limbs, a big round helmet with a dark gold-tinted visor, life-support pack
    pack = (200, 200, 205) if inst.color not in (None, "white") else (190, 192, 200)
    cv.poly(_rrect(x - f * w * .45, y - h * .78, x - f * w * .05, y - h * .4, h * .05), L.shade(pack, -f * .4, 0, .85))
    lr = w * .12
    pose = inst.pose
    for s, col in ((-1, far(suit)), (1, suit)):
        hipx = x + s * w * .13
        if pose == "walking" or pose == "running":
            fx = x + f * s * w * .2
        else:
            fx = x + s * w * .16
        kx = (hipx + fx) / 2
        lit_capsule(cv, L, hipx, y - h * .42, kx, y - h * .22, lr, col)
        lit_capsule(cv, L, kx, y - h * .22, fx, y - h * .07, lr * .95, col)
        cv.capsule(kx - lr * .9, y - h * .22, kx + lr * .9, y - h * .22, max(.6, h * .01), seam)   # knee ring
        # rule: chunky boots
        lit_ellipse(cv, L, fx + f * w * .04, y - h * .04, w * .15, h * .045, (150, 150, 158) if s > 0 else (115, 115, 122))
    # far arm
    def arm(s, front):
        col = suit if front else far(suit)
        ax, ay = x + s * w * .3, y - h * .66
        ex, ey = ax + s * w * .06, ay + h * .15
        hx2, hy2 = ex + (f * w * .08 if front else s * w * .02), ey + h * .13
        lit_capsule(cv, L, ax, ay, ex, ey, lr * 1.05, col)
        lit_capsule(cv, L, ex, ey, hx2, hy2, lr, col)
        cv.capsule(hx2 - lr * .9, hy2 - h * .02, hx2 + lr * .9, hy2 - h * .02, max(.6, h * .012), trim)   # wrist ring
        lit_ellipse(cv, L, hx2, hy2 + h * .02, lr * 1.0, lr * 1.0, (200, 200, 205) if front else (160, 160, 168))
    arm(-f, False)
    # torso: wide puffy box
    tt, tb = y - h * .72, y - h * .38
    cv.poly(_rrect(x - w * .32, tt, x + w * .32, tb, w * .12), lambda px, py: L.shade(suit, (px - x) / (w * .5), -.2 + .4 * (py - tt) / (tb - tt), .9))
    cv.capsule(x - w * .3, tb - h * .01, x + w * .3, tb - h * .01, max(.7, h * .018), seam)
    # chest control box with lights
    bx = x + f * w * .05
    cv.poly(_rrect(bx - w * .15, tt + h * .08, bx + w * .15, tt + h * .18, h * .015), (210, 212, 218) if suit != (240, 240, 236) else (180, 185, 195))
    for i, lc in enumerate(((230, 60, 50), (60, 120, 220), (250, 200, 50))):
        cv.ellipse(bx - w * .08 + i * w * .08, tt + h * .13, max(.6, w * .028), max(.6, w * .028), lc)
    # mission patch (a small coloured square, no text)
    cv.poly([(x - f * w * .2, tt + h * .07), (x - f * w * .1, tt + h * .07), (x - f * w * .1, tt + h * .13), (x - f * w * .2, tt + h * .13)], (50, 80, 170))
    arm(f, True)
    # helmet: neck ring + big round bubble + visor
    hcx, hcy, hr = x + f * w * .02, y - h * .83, w * .29
    cv.capsule(x - w * .2, tt + h * .01, x + w * .2, tt + h * .01, max(.8, h * .025), seam)
    lit_ellipse(cv, L, hcx, hcy, hr, hr * 1.0, suit if inst.color in (None, "white") else (238, 238, 234))
    # rule: the visor is a dark reflective oval shifted to the facing side with a sky-glint highlight
    vx = hcx + f * hr * .2
    cv.ellipse(vx, hcy + hr * .05, hr * .66, hr * .58, (60, 50, 30))
    cv.ellipse(vx, hcy + hr * .05, hr * .58, hr * .5, lambda px, py: mix((235, 175, 60), (90, 60, 30), min(1, max(0, (py - hcy + hr * .5) / hr))))
    cv.ellipse(vx - f * hr * .2, hcy - hr * .18, hr * .18, hr * .1, (255, 250, 230), alpha=.75)
    cv.ellipse(hcx - f * hr * .75, hcy, max(.8, hr * .14), max(1, hr * .22), trim)   # helmet side light


# ---------------------------------------------------------------- rocket
@concept("rocket", height=14.0, aspect=.42, row="back", setting="field", on_top=1.0,
         synonyms=["rocket ship", "rocketship", "space rocket", "missile rocket"], default_color=(240, 240, 236))
def draw_rocket(cv, ctx, inst):
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    c = color_of(inst)
    accent = _contrast(c, (215, 45, 40), (245, 245, 240))
    if inst.color and inst.color not in ("white", "silver", "gray", "grey"):
        accent = _tone(c, .62)                    # rule: a coloured rocket keeps nose + fins in its own colour family
    # rule: in flight (pose flying, or in outer space) the rocket rises on a flame; on the ground it stands on a pad
    flying = inst.pose == "flying" or ctx.place == "space"
    bot = y - h * (.24 if flying else .1)
    top = y - h
    bw = w * .3                                   # body half width
    body_b = bot - h * .03
    nose_b = top + h * .3
    if not flying:
        # launch pad: grey slab + tower to one side
        cv.poly([(x - w * .42, y - h * .04), (x + w * .42, y - h * .04), (x + w * .42, y), (x - w * .42, y)], L.shade((120, 120, 128), 0, -.3, .9))
        tx = x + w * .46
        for k in range(6):
            yy = y - h * .05 - k * h * .11
            cv.capsule(tx - w * .05, yy, tx + w * .05, yy - h * .11, max(.5, w * .014), (110, 110, 118))
            cv.capsule(tx + w * .05, yy, tx - w * .05, yy - h * .11, max(.5, w * .014), (110, 110, 118))
        cv.capsule(tx - w * .05, y - h * .05, tx - w * .05, y - h * .7, max(.6, w * .016), (110, 110, 118))
        cv.capsule(tx + w * .05, y - h * .05, tx + w * .05, y - h * .7, max(.6, w * .016), (110, 110, 118))
        cv.capsule(tx - w * .05, y - h * .55, x + bw, y - h * .55, max(.6, w * .014), (110, 110, 118))
    else:
        # rule: flame = nested teardrops white -> yellow -> orange, plus a smoky trail
        fy = body_b
        for k, (col, a) in enumerate((((240, 120, 40), .9), ((250, 200, 60), 1.0), ((255, 250, 220), 1.0))):
            s = 1 - k * .3
            cv.poly([(x - bw * .8 * s, fy), (x + bw * .8 * s, fy), (x + bw * .35 * s, fy + (y - fy) * .55 * s),
                     (x, fy + (y - fy) * s), (x - bw * .35 * s, fy + (y - fy) * .55 * s)], col, alpha=a)
        for k in range(3):
            cv.ellipse(x + (k - 1) * w * .18, y - h * .02, w * .16, h * .03, (230, 230, 230), alpha=.4)
    # fins (behind + sides): swept triangles in the accent colour
    for s in (-1, 1):
        cv.poly([(x + s * bw * .9, body_b - h * .2), (x + s * w * .48, body_b + h * .02), (x + s * w * .45, body_b + h * .05),
                 (x + s * bw * .9, body_b)], L.shade(accent, s * .5, .1, .85))
    # body: cylinder
    def body(px, py):
        return L.shade(c, (px - x) / (bw * 1.05), 0, .8)
    cv.poly([(x - bw, nose_b), (x + bw, nose_b), (x + bw, body_b), (x - bw, body_b)], body)
    # nose cone: ogive
    pts = []
    for i in range(11):
        t = i / 10
        pts.append((x + bw * math.sin(math.pi / 2 * (1 - t)) ** .7, nose_b - (nose_b - top) * t))
    pts += [(2 * x - px, py) for px, py in reversed(pts)]
    cv.poly(pts, lambda px, py: L.shade(accent, (px - x) / (bw * 1.05), -.2, .8))
    # centre fin (front, foreshortened) + engine bell
    cv.poly([(x - bw * .12, body_b - h * .16), (x + bw * .12, body_b - h * .16), (x + bw * .14, body_b + h * .05), (x - bw * .14, body_b + h * .05)],
            L.shade(accent, 0, 0, 1))
    cv.poly([(x - bw * .55, body_b), (x + bw * .55, body_b), (x + bw * .7, body_b + h * .04), (x - bw * .7, body_b + h * .04)], (80, 82, 90))
    # band + porthole (rule: one big round window with a metal rim = classic rocket)
    cv.poly([(x - bw, nose_b), (x + bw, nose_b), (x + bw, nose_b + h * .025), (x - bw, nose_b + h * .025)], scale(accent, .85))
    wy = nose_b + h * .12
    cv.ellipse(x, wy, bw * .58, bw * .58, (150, 155, 165))
    cv.ellipse(x, wy, bw * .44, bw * .44, _glass(ctx, wy - bw * .44, wy + bw * .44) if not _night(ctx) else (255, 215, 130))
    cv.ellipse(x - bw * .15, wy - bw * .15, bw * .12, bw * .1, (255, 255, 255), alpha=.7)


# ---------------------------------------------------------------- ufo
@concept("ufo", height=3.0, aspect=2.1, row="sky", setting="field", flying=True,
         synonyms=["flying saucer", "alien spaceship", "alien ship", "unidentified flying object"],
         default_color=(185, 192, 205))
def draw_ufo(cv, ctx, inst):
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    c = color_of(inst)
    flying = inst.pose == "flying"
    # rule: saucer = wide flat lens + glass dome on top + a ring of glowing lights round the rim
    cy = y - h * (.55 if flying else .4)
    rx, ry = w * .5, h * .16
    if flying:
        # rule: tractor beam: a pale translucent cone under the saucer
        cv.poly([(x - rx * .25, cy + ry * .6), (x + rx * .25, cy + ry * .6), (x + rx * .6, y), (x - rx * .6, y)], (200, 255, 190), alpha=.28)
    else:
        for s in (-1, 1):
            cv.capsule(x + s * rx * .35, cy + ry * .4, x + s * rx * .55, y - h * .02, max(.6, h * .025), (100, 100, 108))
        _shadow(cv, x, y, rx * .7, h * .04)
    # dome
    dr = rx * .36
    cv.ellipse(x, cy - ry * .5, dr, dr * .95, (120, 200, 230))
    cv.ellipse(x, cy - ry * .5, dr, dr * .95, lambda px, py: mix((205, 240, 250), (90, 160, 200), min(1, max(0, (py - cy + ry * .5 + dr) / (dr * 1.6)))), alpha=.95)
    # little green pilot visible in the dome
    lit_ellipse(cv, L, x, cy - ry * .55, dr * .38, dr * .42, (110, 200, 90))
    for s in (-1, 1):
        cv.ellipse(x + s * dr * .15, cy - ry * .6, max(.5, dr * .1), max(.6, dr * .14), (20, 20, 25))
    cv.ellipse(x - dr * .35, cy - ry * .5 - dr * .45, dr * .25, dr * .15, (255, 255, 255), alpha=.7)
    # lower hull + rim
    cv.ellipse(x, cy + ry * .35, rx * .7, ry * .75, L.shade(scale(c, .7), 0, .6, .7))
    cv.ellipse(x, cy, rx, ry, lambda px, py: L.shade(c, (px - x) / (rx * 1.6), -.6 + 1.2 * (py - cy + ry) / (2 * ry), .7))
    cv.capsule(x - rx * .95, cy + ry * .1, x + rx * .95, cy + ry * .1, max(.6, ry * .2), scale(c, .6))
    n = 7
    lights = ((255, 220, 60), (255, 80, 80), (90, 230, 255))
    for i in range(n):
        t = -1 + 2 * (i + .5) / n
        lx = x + t * rx * .82
        ly = cy + ry * .1 + ry * .55 * (1 - t * t) ** .5 * .4
        col = lights[i % 3]
        if _night(ctx):
            cv.ellipse(lx, ly, ry * .5, ry * .5, col, alpha=.3)
        cv.ellipse(lx, ly, max(.7, ry * .22), max(.7, ry * .22), col)


# ---------------------------------------------------------------- alien
@concept("alien", height=1.0, aspect=.7, row="front", setting="field", on_top=1.0,
         synonyms=["extraterrestrial", "martian", "little green man", "green alien", "space alien"],
         plurals={"little green man": "little green men"}, default_color=(120, 205, 90))
def draw_alien(cv, ctx, inst):
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    f = -1 if inst.facing == "left" else 1
    c = color_of(inst)
    far = lambda col: scale(col, .78)
    _shadow(cv, x, y, w * .3, h * .03)
    # rule: alien = huge bulb head (~45% of height) on a tiny body, giant black almond eyes, two antennae with balls
    lr = w * .055
    for s, col in ((-1, far(c)), (1, c)):
        lx = x + s * w * .08
        cv.capsule(lx, y - h * .3, lx + s * w * .03, y - h * .04, lr, col)
        lit_ellipse(cv, L, lx + s * w * .03 + f * w * .03, y - h * .03, w * .08, h * .03, col)
    # body: small pear
    lit_ellipse(cv, L, x, y - h * .38, w * .17, h * .16, c)
    # arms: thin, three-fingered
    for s in (-1, 1):
        col = c if s == f else far(c)
        ax, ay = x + s * w * .13, y - h * .48
        hx2, hy2 = ax + s * w * .17, ay + h * .15
        cv.capsule(ax, ay, hx2, hy2, lr * .8, col)
        for k in (-1, 0, 1):
            cv.capsule(hx2, hy2, hx2 + s * w * .04 + k * w * .025, hy2 + h * .05, max(.5, lr * .45), col)
    # neck + head
    hcx, hcy = x + f * w * .02, y - h * .72
    cv.capsule(x, y - h * .52, hcx, hcy, lr, far(c))
    # antennae
    for s in (-1, 1):
        ax, ay = hcx + s * w * .3, y - h * .97
        cv.capsule(hcx + s * w * .1, hcy - h * .15, ax, ay, max(.6, w * .02), far(c))
        lit_ellipse(cv, L, ax, ay, w * .055, w * .055, (250, 225, 70))
    # head: wide at the top, pointed chin
    pts = []
    for i in range(24):
        a = 2 * math.pi * i / 24
        sx, sy = math.cos(a), math.sin(a)
        k = 1 - .45 * max(0, sy) ** 1.5           # narrower below the equator
        pts.append((hcx + sx * w * .36 * k, hcy + sy * h * .2 * (1.25 if sy > 0 else 1)))
    cv.poly(pts, lambda px, py: L.shade(c, (px - hcx) / (w * .5), (py - hcy) / (h * .4), .85))
    # eyes: big slanted black almonds with a glint
    for s in (-1, 1):
        ex, ey = hcx + f * w * .04 + s * w * .15, hcy + h * .03
        cv.ellipse(ex, ey, w * .12, h * .065, (18, 18, 24), rot=-s * .5)
        cv.ellipse(ex - w * .03, ey - h * .02, max(.5, w * .03), max(.5, h * .015), (255, 255, 255), alpha=.8)
    cv.capsule(hcx + f * w * .04 - w * .05, hcy + h * .15, hcx + f * w * .04 + w * .05, hcy + h * .15, max(.5, h * .008), scale(c, .45))


# ---------------------------------------------------------------- hot air balloon
@concept("hot air balloon", height=20.0, aspect=.72, row="sky", setting="field", flying=True,
         synonyms=["air balloon", "hot air ballon", "montgolfier"], default_color=(215, 50, 50))
def draw_hot_air_balloon(cv, ctx, inst):
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    c = color_of(inst)
    stripe = _contrast(c, (250, 205, 50), (245, 245, 240))
    if inst.color in ("yellow", "gold", "golden", "orange"):
        stripe = (220, 50, 50)
    # rule: balloon = big round envelope tapering to a narrow mouth, vertical gores in two colours, ropes, wicker basket
    ecx, ecy = x, y - h * .62
    erx, ery = w * .5, h * .36
    mouth_y = y - h * .22
    n = 9

    def env_half(py):
        # half width at height py: sphere above the equator, taper to the mouth below
        if py <= ecy:
            t = (ecy - py) / ery
            return erx * math.sqrt(max(0, 1 - t * t))
        t = (py - ecy) / (mouth_y - ecy)
        return erx * (1 - t) ** .8 * (1 - .12) + erx * .12 * t if t < 1 else erx * .12

    pts = []
    steps = 24
    top = ecy - ery
    for i in range(steps + 1):
        py = top + (mouth_y - top) * i / steps
        pts.append((x + env_half(py), py))
    pts += [(2 * x - px, py) for px, py in reversed(pts)]

    def col(px, py):
        hw = max(1e-3, env_half(py))
        u = max(-1, min(1, (px - x) / hw))
        # rule: gores follow the sphere's curvature (asin), so stripes bow outward like a real envelope
        g = int((math.asin(u) / math.pi + .5) * n)
        base = stripe if g % 3 == 1 else c        # rule: 2 of 3 gores carry the main colour so it dominates
        return L.shade(base, u * .9, (py - ecy) / (ery * 1.6), .55)
    cv.poly(pts, col)
    # skirt band at the mouth
    mw = erx * .14
    cv.poly([(x - mw, mouth_y), (x + mw, mouth_y), (x + mw * .9, mouth_y + h * .03), (x - mw * .9, mouth_y + h * .03)], scale(c, .6))
    # ropes + basket
    bt, bb = y - h * .1, y
    bw = w * .13
    for s in (-1, 1):
        cv.capsule(x + s * mw * .9, mouth_y + h * .03, x + s * bw * .9, bt, max(.4, h * .005), (90, 70, 50))
    cv.poly([(x - bw, bt), (x + bw, bt), (x + bw * .85, bb), (x - bw * .85, bb)],
            lambda px, py: L.shade((165, 115, 60) if int((py - bt) / max(1, h * .02)) % 2 else (140, 95, 50), (px - x) / (bw * 2), 0, .9))
    cv.capsule(x - bw * 1.05, bt, x + bw * 1.05, bt, max(.6, h * .012), (110, 75, 40))
    if True:
        # burner flame glow in the mouth
        cv.ellipse(x, mouth_y + h * .02, mw * .5, h * .02, (255, 190, 70), alpha=.8 if _night(ctx) else .5)


# ---------------------------------------------------------------- helicopter
@concept("helicopter", height=3.8, aspect=2.6, row="sky", setting="field", flying=True,
         synonyms=["helicoptor", "heli", "rescue helicopter"], default_color=(210, 50, 45))
def draw_helicopter(cv, ctx, inst):
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    f = -1 if inst.facing == "left" else 1
    X = lambda d: x + f * d
    c = color_of(inst)
    flying = inst.pose == "flying"
    # rule: helicopter = round cabin bubble + thin tail boom + tail rotor + long main rotor bar on a mast + skids
    cy = y - h * .45
    cr = h * .3
    # tail boom
    cv.poly([(X(-w * .05), cy - cr * .55), (X(-w * .44), cy - cr * .35), (X(-w * .44), cy - cr * .05), (X(-w * .05), cy + cr * .2)],
            _vgrad(L, c, cy - cr * .55, cy + cr * .2))
    # tail fin + tail rotor disc
    cv.poly([(X(-w * .38), cy - cr * .3), (X(-w * .46), cy - cr * 1.05), (X(-w * .5), cy - cr * 1.0), (X(-w * .46), cy - cr * .1)],
            L.shade(scale(c, .8), 0, 0, .9))
    tr = h * .14
    cv.ellipse(X(-w * .44), cy - cr * .55, tr, tr, (60, 60, 66), alpha=.35 if flying else .0)
    cv.capsule(X(-w * .44), cy - cr * .55 - tr, X(-w * .44), cy - cr * .55 + tr, max(.6, h * .02), (50, 50, 56))
    # skids
    sk_y = y - h * .05
    for d, a in ((-w * .02, .7), (w * .03, 1.0)):
        col = scale((70, 70, 76), a)
        cv.capsule(X(-w * .2 + d), sk_y, X(w * .22 + d), sk_y, max(.7, h * .025), col)
        cv.capsule(X(w * .22 + d), sk_y, X(w * .26 + d), sk_y - h * .04, max(.7, h * .025), col)
        for sx in (-w * .1, w * .12):
            cv.capsule(X(sx + d), sk_y, X(sx + d * .5), cy + cr * .7, max(.6, h * .02), col)
    # cabin: rounded egg with the glass bubble in front
    cv.ellipse(X(w * .02), cy, w * .2, cr, lambda px, py: L.shade(c, (px - X(w * .02)) / (w * .3), (py - cy) / (cr * 1.4), .7))
    gx = X(w * .1)
    cv.ellipse(gx + f * w * .01, cy - cr * .15, w * .1, cr * .6, _glass(ctx, cy - cr * .8, cy + cr * .6))
    cv.poly([(X(w * .02), cy - cr * .6), (X(w * .04), cy - cr * .6), (X(w * .04), cy + cr * .5), (X(w * .02), cy + cr * .5)], scale(c, .8))
    cv.ellipse(gx + f * w * .03, cy - cr * .4, w * .03, cr * .12, (255, 255, 255), alpha=.6)
    cv.capsule(X(-w * .17), cy + cr * .45, X(w * .18), cy + cr * .45, max(.6, h * .025), scale(c, .65))
    # rotor mast + blades
    mt = y - h * .92
    cv.poly([(X(-w * .04), cy - cr * .9), (X(w * .06), cy - cr * .9), (X(w * .03), mt), (X(-w * .01), mt)], (70, 70, 76))
    if flying:
        # rule: a spinning rotor = faint translucent disc + one crisp blade so it still reads as a bar
        cv.ellipse(X(w * .01), mt, w * .5, h * .045, (40, 40, 45), alpha=.25)
    cv.capsule(X(-w * .48), mt + h * .01, X(w * .5), mt - h * .01, max(.7, h * .025), (45, 45, 50))
    cv.ellipse(X(w * .01), mt, h * .04, h * .03, (70, 70, 76))
    if _night(ctx):
        cv.ellipse(X(-w * .48), cy - cr * 1.0, h * .03, h * .03, (255, 60, 60))
        cv.poly([(X(w * .2), cy + cr * .6), (X(w * .45), y + h * .6), (X(w * .05), y + h * .6)], (255, 245, 200), alpha=.15)


# ---------------------------------------------------------------- tractor
@concept("tractor", height=2.8, aspect=1.45, row="mid", setting="field", on_top=1.0,
         synonyms=["farm tractor"], default_color=(55, 140, 60))
def draw_tractor(cv, ctx, inst):
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    f = -1 if inst.facing == "left" else 1
    X = lambda d: x + f * d
    c = color_of(inst)
    hub = (245, 200, 40) if inst.color not in ("yellow", "gold", "golden") else (60, 140, 60)
    if inst.color:
        hub = _tone(c, 1.15)                      # rule: coloured tractor: hubs share the paint (the tyres are a lot of black)
    _shadow(cv, x, y, w * .5, h * .04)
    # rule: tractor = HUGE rear wheel + small front wheel, a glass cab over the rear wheel, a long hood with an exhaust stack
    rr = h * .36
    rx_ = X(-w * .24)
    fr = h * .19
    fx_ = X(w * .33)
    # hood + chassis
    ht, hb = y - h * .55, y - h * .25
    cv.poly(_rrect(X(-w * .1), ht, X(w * .47), hb, h * .05), _vgrad(L, c, ht, hb))
    # grille
    cv.poly([(X(w * .44), ht + h * .05), (X(w * .48), ht + h * .05), (X(w * .48), hb - h * .03), (X(w * .44), hb - h * .03)], (50, 50, 55))
    for k in range(3):
        cv.capsule(X(w * .2 + k * w * .07), ht + h * .08, X(w * .2 + k * w * .07), hb - h * .08, max(.5, h * .01), scale(c, .7))
    # exhaust stack
    cv.capsule(X(w * .3), ht, X(w * .3), y - h * .82, max(.7, h * .025), (60, 60, 66))
    if _night(ctx) is False:
        cv.ellipse(X(w * .28), y - h * .88, h * .04, h * .03, (180, 180, 185), alpha=.4)
    # cab: frame posts + glass + roof
    ct, cb = y - h * .98, y - h * .5
    cx0, cx1 = X(-w * .42), X(-w * .02)
    cv.poly([(cx0, ct + h * .05), (cx1, ct + h * .05), (cx1, cb), (cx0, cb)], _glass(ctx, ct, cb))
    # rule: the cab's lower half is body-coloured so the glass doesn't outweigh the paint
    cv.poly([(cx0, ct + h * .2), (cx1, ct + h * .2), (cx1, cb), (cx0, cb)], L.shade(scale(c, .9), 0, 0, .95))
    for px in (cx0, cx1, X(-w * .22)):
        cv.capsule(px, ct + h * .05, px, cb, max(.7, h * .025), scale(c, .8))
    cv.poly(_rrect(X(-w * .46), ct, X(w * .02), ct + h * .07, h * .02), L.shade(c, 0, -.5, .85))
    # fenders over the rear wheel (body colour)
    cv.poly([(X(-w * .5), y - h * .5), (X(w * .02), y - h * .5), (X(w * .02), y - h * .42), (X(-w * .5), y - h * .42)], L.shade(c, 0, -.3, .9))
    # wheels with chunky treads
    for (wx, r) in ((rx_, rr), (fx_, fr)):
        for k in range(14):
            a = 2 * math.pi * k / 14
            cv.ellipse(wx + math.cos(a) * r * .97, y - r + math.sin(a) * r * .97, r * .13, r * .13, TIRE)
        _wheel(cv, L, wx, y - r, r * .95, hub=hub, hub_k=.62)
    if _night(ctx):
        cv.poly([(X(w * .48), hb - h * .1), (X(w * 1.3), hb - h * .3), (X(w * 1.3), hb + h * .15)], (255, 240, 190), alpha=.2)


# ---------------------------------------------------------------- submarine
@concept("submarine", height=4.0, aspect=3.0, row="mid", setting="water", on_top=.6,
         synonyms=["sub marine", "u boat", "yellow submarine"], default_color=(240, 195, 45))
def draw_submarine(cv, ctx, inst):
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    f = -1 if inst.facing == "left" else 1
    X = lambda d: x + f * d
    c = color_of(inst)
    under = ctx.place == "underwater"
    # rule: submarine = long cigar hull + a conning tower with a periscope + portholes + rear propeller;
    # on the surface only the upper half shows above a translucent waterline
    hr = h * .3
    cy = y - (h * .45 if under else h * .25)
    hull = lambda px, py: L.shade(c, 0, (py - cy) / (hr * 1.2), .7)
    cv.capsule(X(-w * .36), cy, X(w * .36), cy, hr, hull)
    cv.poly([(X(-w * .36), cy - hr), (X(-w * .47), cy - hr * .25), (X(-w * .47), cy + hr * .25), (X(-w * .36), cy + hr)], hull)
    # propeller + rudder fins
    cv.poly([(X(-w * .44), cy - hr * .2), (X(-w * .49), cy - hr * .95), (X(-w * .46), cy - hr * .95), (X(-w * .4), cy - hr * .2)], scale(c, .75))
    cv.ellipse(X(-w * .49), cy, h * .035, hr * .6, (90, 90, 96))
    # conning tower
    tt = cy - hr - h * .32
    cv.poly(_rrect(X(-w * .14), tt, X(w * .06), cy - hr * .6, h * .05), _vgrad(L, c, tt, cy))
    cv.poly([(X(-w * .14), tt + h * .14), (X(-w * .23), tt + h * .17), (X(-w * .23), tt + h * .2), (X(-w * .14), tt + h * .2)], scale(c, .75))
    # periscope: an inverted L
    px_ = X(w * .0)
    cv.capsule(px_, tt, px_, tt - h * .18, max(.7, h * .025), (80, 80, 88))
    cv.capsule(px_, tt - h * .18, px_ + f * h * .08, tt - h * .18, max(.7, h * .03), (80, 80, 88))
    # portholes along the hull
    for k in range(4):
        wx = X(-w * .2 + k * w * .15)
        wy = cy - hr * .15
        cv.ellipse(wx, wy, hr * .3, hr * .3, (110, 110, 118))
        cv.ellipse(wx, wy, hr * .21, hr * .21, (100, 170, 220) if not _night(ctx) else (255, 215, 130))
    cv.capsule(X(-w * .34), cy + hr * .5, X(w * .34), cy + hr * .5, max(.6, hr * .08), scale(c, .7))
    if not under:
        wc = (30, 85, 135)
        cv.poly([(X(-w * .52), cy + hr * .05), (X(w * .52), cy + hr * .05), (X(w * .52), y + h * .02), (X(-w * .52), y + h * .02)], wc, alpha=.62)
        cv.capsule(X(-w * .5), cy + hr * .05, X(w * .5), cy + hr * .05, max(.5, h * .02), (235, 245, 250), alpha=.75)
        cv.ellipse(X(w * .47), cy + hr * .05, w * .06, h * .04, (240, 248, 252), alpha=.6)   # bow wave
    else:
        for k in range(4):
            cv.ellipse(X(-w * .5) - f * k * h * .06, cy - k * h * .1, h * .025 + k * .3, h * .025 + k * .3, (220, 240, 255), alpha=.5)


# ---------------------------------------------------------------- ambulance
@concept("ambulance", height=2.7, aspect=2.25, row="mid", setting="street", on_top=1.0,
         synonyms=["ambulance van", "emergency vehicle", "paramedic van"], default_color=(245, 245, 242))
def draw_ambulance(cv, ctx, inst):
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    f = -1 if inst.facing == "left" else 1
    X = lambda d: x + f * d
    c = color_of(inst)
    red = (215, 40, 40) if inst.color not in ("red", "crimson", "maroon", "scarlet") else (245, 245, 242)
    r = h * .16
    top, bot = y - h * .93, y - h * .13
    _shadow(cv, x, y, w * .5, h * .04)
    # rule: ambulance = tall box body at the back + lower cab with a slanted windshield at the front
    cv.poly(_rrect(X(-w * .5), top, X(w * .16), bot, h * .06), _vgrad(L, c, top, bot, 1.0))
    ct = y - h * .66
    cv.poly([(X(w * .14), ct), (X(w * .34), ct), (X(w * .48), y - h * .42), (X(w * .5), bot), (X(w * .14), bot)], _vgrad(L, c, ct, bot, 1.0))
    cv.poly([(X(w * .2), ct + h * .04), (X(w * .33), ct + h * .04), (X(w * .44), y - h * .43), (X(w * .2), y - h * .43)], _glass(ctx, ct, y - h * .43))
    # rule: the red stripe along the side + a big red cross on the box read "ambulance" without any text
    cv.poly([(X(-w * .5), y - h * .4), (X(w * .5), y - h * .4), (X(w * .5), y - h * .33), (X(-w * .5), y - h * .33)], red)
    ccx, ccy, cs = X(-w * .18), y - h * .64, h * .15
    cv.poly([(ccx - cs * .33, ccy - cs), (ccx + cs * .33, ccy - cs), (ccx + cs * .33, ccy + cs), (ccx - cs * .33, ccy + cs)], red)
    cv.poly([(ccx - cs, ccy - cs * .33), (ccx + cs, ccy - cs * .33), (ccx + cs, ccy + cs * .33), (ccx - cs, ccy + cs * .33)], red)
    # rear door seam + small window
    cv.capsule(X(-w * .44), top + h * .06, X(-w * .44), bot - h * .03, max(.5, h * .01), scale(c, .7))
    # light bar on the cab roof: red + blue
    lb = top - h * .02
    for k, lc in ((0, (230, 40, 40)), (1, (50, 90, 230))):
        lx = X(-w * .1 + k * w * .12)
        cv.poly(_rrect(lx - w * .05, lb, lx + w * .05, lb + h * .07, h * .02), lc)
        if _night(ctx):
            cv.ellipse(lx, lb + h * .03, h * .2, h * .12, lc, alpha=.25)
    cv.ellipse(X(w * .48), y - h * .3, h * .04, h * .04, LAMP)
    cv.poly([(X(-w * .51), bot - h * .03), (X(w * .51), bot - h * .03), (X(w * .51), bot + h * .03), (X(-w * .51), bot + h * .03)], (55, 55, 60))
    for wx in (X(-w * .3), X(w * .3)):
        cv.ellipse(wx, y - r, r * 1.25, r * 1.15, scale(c, .3))
        _wheel(cv, L, wx, y - r, r)


# ---------------------------------------------------------------- police cruiser
@concept("police cruiser", height=1.55, aspect=2.4, row="mid", setting="street", on_top=1.0,
         synonyms=["patrol car", "squad car", "cop car", "police cruiser car", "police vehicle"], default_color=(245, 245, 242))
def draw_police_cruiser(cv, ctx, inst):
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    f = -1 if inst.facing == "left" else 1
    X = lambda d: x + f * d
    c = color_of(inst)
    blue = (35, 60, 150) if inst.color in (None, "white") else (245, 245, 242) if inst.color in ("blue", "navy") else (30, 30, 36)
    r = h * .2
    # rule: tinted (neutral dark) windows, so glass never outweighs the paint colour
    tint = (lambda px, py: mix((120, 125, 130), (45, 47, 50), min(1, max(0, (py - ct) / max(1e-6, bt - ct)))))
    _shadow(cv, x, y, w * .5, h * .05)
    # rule: police car = sedan with a red/blue light bar on the roof and a dark-blue door band
    bt, bb = y - h * .55, y - h * .14
    cv.poly(_rrect(X(-w * .5), bt, X(w * .5), bb, h * .1), _vgrad(L, c, bt, bb, 1.0))
    # cabin
    ct = y - h * .85
    cab = [(X(-w * .3), bt + 1), (X(-w * .2), ct), (X(w * .1), ct), (X(w * .26), bt + 1)]
    cv.poly(cab, L.shade(c, 0, -.4, .9))
    cv.poly([(X(-w * .27), bt), (X(-w * .18), ct + h * .05), (X(-w * .05), ct + h * .05), (X(-w * .05), bt)], tint)
    cv.poly([(X(-w * .02), bt), (X(-w * .02), ct + h * .05), (X(w * .09), ct + h * .05), (X(w * .22), bt)], tint)
    # door band
    cv.poly([(X(-w * .3), bt + h * .12), (X(w * .26), bt + h * .12), (X(w * .26), bb - h * .08), (X(-w * .3), bb - h * .08)], L.shade(blue, 0, 0, .95))
    cv.capsule(X(-w * .02), bt + h * .02, X(-w * .02), bb - h * .03, max(.5, h * .012), scale(c, .5))
    # star badge on the door (gold shape, no text)
    sx, sy, sr = X(w * .1), (bt + bb) / 2 + h * .02, h * .08
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        rr = sr if i % 2 == 0 else sr * .45
        pts.append((sx + math.cos(a) * rr, sy + math.sin(a) * rr))
    cv.poly(pts, (236, 190, 52))
    # light bar
    lb = ct - h * .09
    cv.poly(_rrect(X(-w * .14), lb, X(w * .04), ct + 1, h * .03), (230, 40, 40) if f > 0 else (50, 90, 230))
    cv.poly(_rrect(X(-w * .05), lb, X(w * .04), ct + 1, h * .03), (50, 90, 230) if f > 0 else (230, 40, 40))
    if _night(ctx):
        cv.ellipse(X(-w * .1), lb, h * .5, h * .25, (230, 40, 40), alpha=.2)
        cv.ellipse(X(w * .0), lb, h * .5, h * .25, (50, 90, 230), alpha=.2)
    cv.ellipse(X(w * .48), bt + h * .12, h * .05, h * .04, LAMP)
    cv.ellipse(X(-w * .49), bt + h * .12, h * .04, h * .04, (220, 40, 40))
    for wx in (X(-w * .3), X(w * .3)):
        cv.ellipse(wx, y - r, r * 1.2, r * 1.1, scale(c, .3))
        _wheel(cv, L, wx, y - r, r)


# ---------------------------------------------------------------- spaceship
@concept("spaceship", height=8.0, aspect=2.3, row="sky", setting="space", flying=True,
         synonyms=["space ship", "spacecraft", "starship", "star ship", "starfighter", "space shuttle"],
         default_color=(205, 210, 222))
def draw_spaceship(cv, ctx, inst):
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    f = -1 if inst.facing == "left" else 1
    X = lambda d: x + f * d
    c = color_of(inst)
    accent = _contrast(c, (220, 60, 50), (60, 110, 220))
    # rule: sci-fi ship = long dart pointing forward, swept delta wings, canopy near the nose, glowing engines at the back
    cy = y - h * .5
    # engine trail
    # rule: a long, bright twin thruster plume (not a faint jet glow) says "spaceship" rather than "airplane"
    for d in (-.07, .07):
        for k, (col, a) in enumerate((((70, 150, 255), .45), ((140, 220, 255), .7), ((255, 255, 255), .95))):
            s = 1 - k * .3
            cv.poly([(X(-w * .37), cy + h * d - h * .085 * s), (X(-w * .37), cy + h * d + h * .085 * s),
                     (X(-w * (.37 + .17 * s)), cy + h * d)], col, alpha=a)
    # far wing
    cv.poly([(X(w * .05), cy - h * .05), (X(-w * .25), cy - h * .45), (X(-w * .34), cy - h * .45), (X(-w * .3), cy - h * .05)],
            L.shade(scale(c, .72), 0, -.4, .8))
    cv.poly([(X(-w * .25), cy - h * .45), (X(-w * .34), cy - h * .45), (X(-w * .33), cy - h * .38), (X(-w * .26), cy - h * .38)], accent)
    # fuselage: dart
    body = [(X(w * .5), cy + h * .02), (X(w * .2), cy - h * .14), (X(-w * .36), cy - h * .16), (X(-w * .38), cy + h * .14),
            (X(w * .2), cy + h * .12)]
    cv.poly(body, lambda px, py: L.shade(c, 0, -.8 + 1.4 * (py - cy + h * .16) / (h * .3), .55))
    cv.capsule(X(-w * .3), cy + h * .02, X(w * .38), cy + h * .02, max(.6, h * .025), accent)
    # canopy
    cv.poly([(X(w * .3), cy - h * .07), (X(w * .14), cy - h * .2), (X(w * .02), cy - h * .14)], _glass(ctx, cy - h * .2, cy - h * .07))
    # rule: vertical tail fin + a row of glowing portholes along the hull
    cv.poly([(X(-w * .2), cy - h * .14), (X(-w * .36), cy - h * .42), (X(-w * .38), cy - h * .14)], L.shade(scale(c, .85), 0, -.3, .9))
    cv.poly([(X(-w * .33), cy - h * .36), (X(-w * .36), cy - h * .42), (X(-w * .37), cy - h * .3)], accent)
    for k in range(4):
        cv.ellipse(X(-w * (.2 - k * .1)), cy - h * .05, max(.6, h * .03), max(.6, h * .03), GLOW)
    # near wing
    cv.poly([(X(w * .1), cy + h * .08), (X(-w * .22), cy + h * .46), (X(-w * .34), cy + h * .46), (X(-w * .3), cy + h * .1)],
            L.shade(c, 0, .4, .9))
    cv.poly([(X(-w * .22), cy + h * .46), (X(-w * .34), cy + h * .46), (X(-w * .33), cy + h * .38), (X(-w * .24), cy + h * .38)], accent)
    # engine nozzles
    for d in (-.07, .07):
        cv.ellipse(X(-w * .38), cy + h * d, h * .04, h * .06, (60, 60, 70))
        cv.ellipse(X(-w * .385), cy + h * d, h * .025, h * .045, GLOW)


# ---------------------------------------------------------------- ghost
@concept("ghost", height=1.6, aspect=.72, row="front", setting="field", on_top=1.0,
         synonyms=["phantom", "spectre", "specter", "sheet ghost", "spook"], default_color=(245, 245, 248))
def draw_ghost(cv, ctx, inst):
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    f = -1 if inst.facing == "left" else 1
    c = color_of(inst)
    # rule: ghost floats: soft shadow on the ground, body hovers above it
    _shadow(cv, x, y, w * .3, h * .025, a=.15)
    bot = y - h * .1
    top = y - h
    rx = w * .4
    # rule: classic sheet ghost = dome head flowing into a body with a wavy, scalloped hem; little arm nubs out to the sides
    pts = []
    for i in range(13):
        a = math.pi + math.pi * i / 12
        pts.append((x + math.cos(a) * rx, top + rx + math.sin(a) * rx))
    pts.append((x + rx * 1.05, bot - h * .1))
    n = 4
    for i in range(n * 4 + 1):
        t = i / (n * 4)
        px = x + rx * 1.05 - 2 * rx * 1.05 * t
        py = bot - h * .05 + math.sin(t * n * 2 * math.pi) * h * .05
        pts.append((px, py))
    pts.append((x - rx * 1.05, bot - h * .1))
    shade = lambda px, py: L.shade(c, (px - x) / (rx * 1.8), -.3 + .4 * (py - top) / h, .9)
    # arm nubs
    for s in (-1, 1):
        cv.ellipse(x + s * rx * 1.05, top + h * .5, w * .14, h * .07, L.shade(scale(c, .92), s * .5, 0, .9), rot=-s * .5)
    cv.poly(pts, shade)
    # face: two big black ovals + an "O" mouth (rule: pale features on a dark ghost)
    fc = (25, 25, 32) if sum(c) > 300 else (235, 235, 240)
    ey = top + rx * .95
    for s in (-1, 1):
        cv.ellipse(x + f * w * .05 + s * w * .13, ey, w * .07, h * .06, fc)
    cv.ellipse(x + f * w * .05, ey + h * .13, w * .06, h * .05, fc)
    cv.ellipse(x - rx * .4, top + rx * .45, rx * .2, rx * .12, (255, 255, 255), alpha=.5)


# ---------------------------------------------------------------- snowmobile
@concept("snowmobile", height=1.2, aspect=2.3, row="front", setting="snow", on_top=.8,
         synonyms=["snow mobile", "skidoo", "ski doo", "snowmachine"], default_color=(210, 40, 45))
def draw_snowmobile(cv, ctx, inst):
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    f = -1 if inst.facing == "left" else 1
    X = lambda d: x + f * d
    c = color_of(inst)
    _shadow(cv, x, y, w * .5, h * .05)
    # rule: snowmobile = pointed nose cowl on front SKIS (curled tips) + a rubber track under the rear + seat, windshield, handlebar
    # track: long rounded dark belt with bogie wheels
    tt, tb = y - h * .26, y
    cv.poly(_rrect(X(-w * .48), tt, X(w * .08), tb, h * .15), (40, 40, 44))
    for k in range(4):
        cv.ellipse(X(-w * .4 + k * w * .14), y - h * .15, h * .09, h * .09, (100, 100, 108))
    for k in range(12):
        tx = X(-w * .46 + k * w * .046)
        cv.capsule(tx, y - h * .01, tx, y - h * .05, max(.4, h * .015), (70, 70, 76))
    # skis: long flat runner with an upturned tip, strut up to the body
    sk = y - h * .02
    cv.capsule(X(w * .08), sk, X(w * .44), sk, max(.7, h * .03), (40, 40, 44))
    cv.capsule(X(w * .44), sk, X(w * .5), sk - h * .1, max(.7, h * .03), (40, 40, 44))
    cv.capsule(X(w * .28), sk, X(w * .24), y - h * .35, max(.7, h * .03), (60, 60, 66))
    # body: low hull from the rear to a pointed nose
    body = [(X(-w * .5), y - h * .52), (X(-w * .1), y - h * .58), (X(w * .15), y - h * .74), (X(w * .4), y - h * .6),
            (X(w * .52), y - h * .36), (X(w * .38), y - h * .22), (X(-w * .5), y - h * .22)]
    cv.poly(body, lambda px, py: L.shade(c, 0, -.8 + 1.4 * (py - y + h * .7) / (h * .43), .6))
    if not inst.color:
        cv.capsule(X(-w * .48), y - h * .3, X(w * .42), y - h * .38, max(.6, h * .025), (240, 240, 236))   # side stripe
    # seat
    cv.poly(_rrect(X(-w * .45), y - h * .64, X(-w * .02), y - h * .52, h * .05), L.shade((34, 30, 28), 0, -.4, .9))
    # windshield + handlebar
    cv.poly([(X(w * .1), y - h * .68), (X(w * .2), y - h * .98), (X(w * .26), y - h * .95), (X(w * .2), y - h * .67)], (52, 52, 54))
    cv.capsule(X(w * .08), y - h * .68, X(w * .04), y - h * .82, max(.6, h * .03), (50, 50, 56))
    cv.capsule(X(w * .0), y - h * .82, X(w * .1), y - h * .83, max(.6, h * .035), (50, 50, 56))
    cv.ellipse(X(w * .45), y - h * .45, h * .05, h * .04, LAMP)


# ---------------------------------------------------------------- wheelchair
@concept("wheelchair", height=.95, aspect=1.0, row="front", setting="room", on_top=.52,
         synonyms=["wheel chair"], default_color=(50, 95, 190))
def draw_wheelchair(cv, ctx, inst):
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    f = -1 if inst.facing == "left" else 1
    X = lambda d: x + f * d
    c = color_of(inst)
    frame = _tone(c, .8)                          # rule: frame in the prompt colour too, the tyres alone are a lot of black
    _shadow(cv, x, y, w * .5, h * .04)
    # rule: wheelchair = one BIG spoked wheel at the back (hollow, so it reads as a wheel not a disc) + small front caster,
    # a coloured seat and backrest, push handles sticking out behind, footrest in front
    wr = h * .36
    wcx, wcy = X(-w * .12), y - wr
    # backrest + push handle
    bx = X(-w * .3)
    cv.capsule(bx, y - h * .5, bx - f * w * .03, y - h * .95, max(.7, h * .025), frame)
    cv.capsule(bx - f * w * .03, y - h * .95, bx - f * w * .14, y - h * .95, max(.8, h * .03), (40, 40, 45))
    cv.poly([(bx, y - h * .9), (bx + f * w * .07, y - h * .9), (bx + f * w * .07, y - h * .52), (bx, y - h * .52)], L.shade(c, f * .3, 0, .9))
    # seat
    cv.poly(_rrect(X(-w * .3), y - h * .56, X(w * .25), y - h * .47, h * .03), L.shade(c, 0, -.6, .8))
    # frame down to front caster + footrest
    cv.capsule(X(w * .22), y - h * .5, X(w * .3), y - h * .12, max(.6, h * .022), frame)
    cv.capsule(X(w * .3), y - h * .12, X(w * .42), y - h * .12, max(.7, h * .03), (40, 40, 45))
    cv.capsule(X(w * .25), y - h * .3, X(w * .25), y - h * .06, max(.5, h * .016), frame)
    cv.ellipse(X(w * .25), y - h * .06, h * .06, h * .06, TIRE)
    cv.ellipse(X(w * .25), y - h * .06, h * .025, h * .025, frame)
    # armrest
    cv.capsule(X(-w * .25), y - h * .7, X(w * .15), y - h * .7, max(.7, h * .025), (40, 40, 45))
    cv.capsule(X(w * .12), y - h * .7, X(w * .12), y - h * .52, max(.6, h * .02), frame)
    # big wheel: tyre ring + hand rim + spokes
    n = 24
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        cv.capsule(wcx + math.cos(a0) * wr, wcy + math.sin(a0) * wr, wcx + math.cos(a1) * wr, wcy + math.sin(a1) * wr, max(.7, h * .026), TIRE)
        cv.capsule(wcx + math.cos(a0) * wr * .82, wcy + math.sin(a0) * wr * .82, wcx + math.cos(a1) * wr * .82,
                   wcy + math.sin(a1) * wr * .82, max(.6, h * .02), frame)
    for i in range(8):
        a = math.pi * i / 8
        cv.capsule(wcx - math.cos(a) * wr * .9, wcy - math.sin(a) * wr * .9, wcx + math.cos(a) * wr * .9, wcy + math.sin(a) * wr * .9,
                   max(.35, h * .006), (190, 195, 205))
    cv.ellipse(wcx, wcy, h * .04, h * .04, (90, 90, 96))
