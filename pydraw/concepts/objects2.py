"""Household and storybook objects, wave 2: lights (lamp, candle, lantern, fireplace, light bulb), instruments
(guitar, piano, violin, drum), containers (basket, box, gift, bucket, barrel, treasure chest), wearables (hat,
shoe, boot, sunglasses, crown, watch, headphones), kitchen things (teapot, kettle, frying pan, plate, chopsticks)
and props (balloon, mirror, door, key, bell, globe, camera, ladder, sword, shield, trophy).
Each one is built from the one or two silhouettes that name it (a shade over a stem, a figure-eight body with a
neck, a wrapped box with a bow) in 2-4 big colour masses, so it survives a 15 px pixel-art render."""
from ..kit import *

GOLD = (228, 182, 52)
BRASS = (200, 160, 70)
SILVER = (196, 202, 212)
STEEL = (165, 172, 182)
DARKWOOD = (95, 58, 32)
WOOD = (176, 116, 62)
INK = (24, 22, 26)
FLAME_O = (255, 140, 30)
FLAME_Y = (255, 215, 80)
FLAME_W = (255, 250, 215)
WARM = (255, 205, 120)


# ---------------------------------------------------------------- helpers
def U(cv):
    return getattr(cv, "unit", cv.h / 128.0)


def lw(cv, v, k=.7):
    # rule: thin parts never drop below ~0.7 output pixel or they vanish in pixel art
    return max(U(cv) * k, v)


def quad(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def rrect(x0, y0, x1, y1, r, n=3):
    r = max(0.0, min(r, (x1 - x0) / 2, (y1 - y0) / 2))
    pts = []
    for cx, cy, a0 in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def cyl_shade(L, base, cx, rx, k=1.0):
    """Colour function for an upright cylinder side: the normal turns with x."""
    def f(px, py):
        t = max(-1.0, min(1.0, (px - cx) / (rx or 1)))
        return L.shade(scale(base, k), t, 0, math.sqrt(max(0.0, 1 - t * t)))
    return f


def lathe(cv, L, cx, pts, base, k=1.0):
    """Body of revolution: pts = [(y, half_width), ...] top to bottom, drawn as one cylinder-lit polygon."""
    left = [(cx - w, y) for y, w in pts]
    right = [(cx + w, y) for y, w in reversed(pts)]
    rmax = max(w for _, w in pts) or 1
    cv.poly(left + right, cyl_shade(L, base, cx, rmax, k))


def arc_pts(cx, cy, rx, ry, a0, a1, n=12):
    return [(cx + rx * math.cos(a0 + (a1 - a0) * i / n), cy + ry * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]


def chain(cv, pts, r, col, L=None):
    for a, b in zip(pts, pts[1:]):
        if L is not None:
            lit_capsule(cv, L, a[0], a[1], b[0], b[1], r, col)
        else:
            cv.capsule(a[0], a[1], b[0], b[1], r, col)


def ring(cv, cx, cy, rx, ry, r, col, n=16, L=None):
    pts = arc_pts(cx, cy, rx, ry, 0, 2 * math.pi, n)
    chain(cv, pts, r, col, L)


def glow(cv, x, y, r, col=WARM, k=1.0):
    """Soft unlit halo: concentric translucent discs (rule: emitted light ignores the scene light and haze)."""
    if cv.ss == 1:
        from .. import formlight as _fl
        _c = (getattr(cv, "id_concept", None) or {}).get(cv.cur_id)
        if _fl.on("fl_glow") and _c not in ("fireplace", "campfire", "fire", "bonfire", "fire pit", "torch", "candle"):
            # (a fire keeps its big warm glow: it is the room's light, critic5 16:52)
            # wave 13 (form): in pixel art 7 stacked discs became a big stepped disc round every lamp (critic5); the
            # halo is a tight inner glow that fades out by 3/4 of the radius - the light's colour, not a target
            for f, a in ((.75, .045), (.5, .07), (.3, .1)):
                cv.ellipse(x, y, r * f, r * f, col, alpha=min(1.0, a * k))
            return
    for i in range(7):
        f = 1.0 - i * .12
        cv.ellipse(x, y, r * f, r * f, col, alpha=min(1.0, .055 * k))


def flame(cv, x, base_y, h, w):
    """Teardrop flame: orange outside, yellow, white core (rule: pointed tip up, round bottom)."""
    for sc, col, lift in ((1.0, FLAME_O, 0), (.68, FLAME_Y, .02), (.36, FLAME_W, .03)):
        hh, ww = h * sc, w * sc
        by = base_y - h * lift
        cv.poly([(x, by - hh)] + [(x + ww * math.cos(math.pi * i / 8), by - ww * .9 + ww * .9 * math.sin(math.pi * i / 8))
                                  for i in range(9)], col)


def night(ctx):
    return ctx.time == "night"


def contrast(c, a=(245, 245, 240), b=(40, 40, 46)):
    return a if sum(c) < 430 else b


def facing(inst):
    return -1 if inst.facing == "left" else 1


# ---------------------------------------------------------------- lights
def lamp_shade(cv, ctx, inst, cx, top, bot, rt, rb, c):
    L = ctx.L
    lit = night(ctx)
    base = mix(c, WARM, .45) if lit else c
    pts = [(cx - rt, top), (cx + rt, top), (cx + rb, bot), (cx - rb, bot)]
    if lit:
        # rule: a lit shade glows from inside: bright, nearly unshaded, with a halo and a light pool below
        cv.poly([(cx - rb * .9, bot), (cx + rb * .9, bot), (cx + rb * 2.2, bot + (bot - top) * 2.6),
                 (cx - rb * 2.2, bot + (bot - top) * 2.6)], WARM, alpha=.13)
        glow(cv, cx, (top + bot) / 2, rb * 2.6, WARM, 1.3)
        cv.poly(pts, lambda px, py: mix(lighter(base, .25), base, abs(px - cx) / (rb or 1)))
    else:
        cv.poly(pts, cyl_shade(L, c, cx, rb))
    ry = rb * .22
    cv.ellipse(cx, bot, rb, ry, (255, 238, 190) if lit else L.shade(scale(c, .55), 0, 1, .4))
    cv.ellipse(cx, top, rt, ry * .7, L.shade(lighter(base, .25), 0, -1, .5))
    # rule: a darker trim band at the shade's lower edge reads as fabric shade, not a cone
    cv.poly([(cx - rb, bot - (bot - top) * .08), (cx + rb, bot - (bot - top) * .08), (cx + rb, bot), (cx - rb, bot)],
            scale(base, .8) if not lit else lighter(base, .1))


def draw_lamp(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    # base: a lit dome, then a brass stem, then the shade
    lathe(cv, L, x, [(y - h * .12, w * .12), (y - h * .09, w * .26), (y - h * .03, w * .32), (y, w * .32)], c)
    lit_capsule(cv, L, x, y - h * .1, x, y - h * .52, lw(cv, w * .045), BRASS)
    # rule: the stem bulges into a vase body just above the base: the classic table-lamp profile
    lit_ellipse(cv, L, x, y - h * .22, w * .17, h * .11, c)
    lamp_shade(cv, ctx, inst, x, y - h, y - h * .5, w * .27, w * .49, lighter(c, .55) if inst.color is None else c)


def draw_floor_lamp(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    cv.ellipse(x, y - h * .015, w * .4, h * .022, L.shade(scale(c, .6), 0, -1, .5))
    cv.ellipse(x, y - h * .025, w * .34, h * .016, L.shade(c, 0, -1, .6))
    # rule: the floor lamp is one tall thin pole: height is the identity, so the pole stays unbroken
    lit_capsule(cv, L, x, y - h * .03, x, y - h * .78, lw(cv, w * .05), scale(c, .8) if inst.color else (60, 58, 60))
    shade_c = c if inst.color else (238, 226, 196)
    lamp_shade(cv, ctx, inst, x, y - h, y - h * .76, w * .3, w * .5, shade_c)


def draw_candle(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    rx = w * .3
    top = y - h * .62
    # rule: the flame always burns, with a warm halo (bigger at night): a candle is a lit thing
    glow(cv, x, top - h * .16, h * (.55 if night(ctx) else .32), WARM, 1.6 if night(ctx) else 1.0)
    # brass saucer
    cv.ellipse(x, y - h * .03, w * .5, h * .04, L.shade(BRASS, 0, -1, .5))
    cv.ellipse(x, y - h * .05, w * .44, h * .03, L.shade(lighter(BRASS, .2), 0, -1, .8))
    ry = rx * .3
    side = cyl_shade(L, c, x, rx)
    cv.poly(quad(x - rx, top, x + rx, y - h * .06), side)
    cv.ellipse(x, y - h * .06, rx, ry, side)
    cv.ellipse(x, top, rx, ry, L.shade(lighter(c, .2), 0, -1, .7))
    # rule: one wax drip over the rim says "burning candle", not "tube"
    dx = x - rx * .45
    lit_capsule(cv, L, dx, top, dx, top + h * .14, lw(cv, rx * .16), lighter(c, .15))
    cv.capsule(x, top, x, top - h * .07, lw(cv, w * .03), (40, 30, 25))
    flame(cv, x, top - h * .05, h * .32, w * .17)


def draw_lantern(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    gx0, gx1 = x - w * .34, x + w * .34
    gt, gb = y - h * .68, y - h * .17
    glow(cv, x, (gt + gb) / 2, h * (.75 if night(ctx) else .45), WARM, 1.5 if night(ctx) else .8)
    # handle loop on top
    chain(cv, arc_pts(x, y - h * .82, w * .26, h * .16, math.pi, 2 * math.pi, 10), lw(cv, w * .035), scale(c, .7))
    # rule: glass chamber filled with warm light, flame centred: the glowing box is the lantern's identity
    cv.poly(quad(gx0, gt, gx1, gb), lambda px, py: mix((255, 240, 170), (250, 170, 60), abs(px - x) / (w * .34)))
    flame(cv, x, gb - h * .05, h * .26, w * .1)
    # cage bars
    bw = lw(cv, w * .045)
    for bx in (gx0, x - w * .12, x + w * .12, gx1):
        lit_capsule(cv, L, bx, gt, bx, gb, bw if bx in (gx0, gx1) else bw * .7, scale(c, .85))
    # roof: trapezoid + cap
    cv.poly([(x - w * .44, gt + h * .02), (x + w * .44, gt + h * .02), (x + w * .22, y - h * .8), (x - w * .22, y - h * .8)],
            cyl_shade(L, c, x, w * .44))
    lit_ellipse(cv, L, x, y - h * .82, w * .14, h * .045, c)
    # base
    cv.poly(quad(x - w * .44, gb, x + w * .44, y - h * .04), cyl_shade(L, c, x, w * .44))
    cv.poly(quad(x - w * .38, y - h * .04, x + w * .38, y), cyl_shade(L, scale(c, .7), x, w * .38))


def brick(c, x0, y0, bh, bw):
    mortar = mix(c, (225, 215, 200), .55)

    def f(px, py):
        r = math.floor((py - y0) / bh)
        off = bw * .5 if r % 2 else 0
        fy = (py - y0) / bh - r
        fx = ((px - x0 + off) / bw) % 1.0
        if fy < .16 or fx < .08:
            return mortar
        v = noise(math.floor((px - x0 + off) / bw) * 3.1, r * 1.7, 5)
        return scale(c, .85 + .3 * v)
    return f


def draw_fireplace(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    u = U(cv)
    x0, x1 = x - w * .44, x + w * .44
    top = y - h * .86
    # brick surround (rule: brick courses say "fireplace" and carry the prompt colour)
    bh = max(u * 2.2, h * .065)
    cv.poly(quad(x0, top, x1, y), lambda px, py: L.flat(brick(c, x0, top, bh, bh * 2.4)(px, py), .55))
    # mantel shelf: overhanging dark wood slab
    mt = y - h
    cv.poly(quad(x - w * .5, mt + h * .06, x + w * .5, mt + h * .14), L.shade(DARKWOOD, 0, 0, 1))
    cv.poly(quad(x - w * .5, mt, x + w * .5, mt + h * .06), L.shade(lighter(DARKWOOD, .2), 0, -1, .6))
    # firebox: arched dark opening
    ox0, ox1, ot, ob = x - w * .28, x + w * .28, y - h * .64, y - h * .06
    arch = [(ox0, ob), (ox0, ot + w * .1)] + arc_pts(x, ot + w * .1, w * .28, w * .1, math.pi, 2 * math.pi, 10) + [(ox1, ob)]
    cv.poly(arch, (32, 22, 20))
    # hearth slab
    cv.poly(quad(x - w * .48, y - h * .07, x + w * .48, y), L.shade((120, 115, 112), 0, -.5, .9))
    # logs + flames + glow (rule: the fire always burns; at night its glow spills into the room)
    glow(cv, x, ob - h * .14, w * (.6 if night(ctx) else .34), (255, 160, 70), 1.6 if night(ctx) else 1.0)
    lr = lw(cv, h * .035)
    lit_capsule(cv, L, x - w * .2, ob - h * .03, x + w * .14, ob - h * .08, lr, (110, 70, 40))
    lit_capsule(cv, L, x - w * .14, ob - h * .08, x + w * .2, ob - h * .03, lr, (130, 82, 46))
    for dx, s in ((-.12, .7), (.11, .75), (0, 1.0)):
        flame(cv, x + w * dx, ob - h * .05, h * .32 * s, w * .08 * s)


# ---------------------------------------------------------------- instruments
def draw_guitar(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    u = U(cv)
    neck_c = (92, 56, 30)
    # neck + headstock first, body over its foot
    nw = lw(cv, w * .085)
    cv.poly(quad(x - nw, y - h * .9, x + nw, y - h * .5), L.shade(neck_c, 0, 0, 1))
    for k in range(1, 6):
        fy = y - h * .52 - k * h * .065
        cv.poly(quad(x - nw, fy, x + nw, fy + max(u * .4, h * .006)), (210, 200, 180))
    hs = [(x - nw * 1.5, y - h), (x + nw * 1.5, y - h), (x + nw * 1.2, y - h * .89), (x - nw * 1.2, y - h * .89)]
    cv.poly(hs, L.shade(scale(neck_c, .8), 0, 0, 1))
    for k in range(3):
        py = y - h * .975 + k * h * .03
        cv.ellipse(x - nw * 1.8, py, lw(cv, w * .04), lw(cv, w * .03), SILVER)
        cv.ellipse(x + nw * 1.8, py, lw(cv, w * .04), lw(cv, w * .03), SILVER)
    # rule: two-bout figure-eight body (big lower bout, smaller upper bout, pinched waist) = guitar
    edge = scale(c, .6)
    lit_ellipse(cv, L, x, y - h * .2, w * .5, h * .2, edge)
    lit_ellipse(cv, L, x, y - h * .43, w * .39, h * .14, edge)
    lit_ellipse(cv, L, x, y - h * .2, w * .46, h * .185, c)
    lit_ellipse(cv, L, x, y - h * .43, w * .35, h * .125, c)
    cv.poly(quad(x - w * .3, y - h * .4, x + w * .3, y - h * .25), L.shade(c, 0, 0, 1))
    # sound hole (rule: the round black hole is the acoustic-guitar tell)
    cv.ellipse(x, y - h * .35, w * .15, w * .15, (30, 20, 16))
    ring(cv, x, y - h * .35, w * .17, w * .17, lw(cv, w * .02, .4), lighter(c, .4))
    # fingerboard over the upper bout
    cv.poly(quad(x - nw, y - h * .52, x + nw, y - h * .43), L.shade(neck_c, 0, 0, 1))
    # bridge + strings
    cv.poly(quad(x - w * .17, y - h * .14, x + w * .17, y - h * .11), (50, 32, 22))
    for dx in (-.4, 0, .4):
        cv.capsule(x + nw * dx, y - h * .125, x + nw * dx, y - h * .9, max(.3, u * .3), (235, 230, 220), alpha=.7)


def draw_violin(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    u = U(cv)
    f = -1 if inst.facing == "left" else 1
    # rule: a violin is drawn lying tilted on the table with its bow crossing it in an X -- standing upright on the
    # floor at furniture scale it reads as a cello
    ang = math.radians(32)
    dx_, dy_ = f * math.cos(ang), -math.sin(ang)
    nx_, ny_ = -dy_ * f, dx_ * f
    Lv = min(w / (math.cos(ang) + .36 * math.sin(ang)), h / (math.sin(ang) + .36 * math.cos(ang))) * .98
    ox, oy = x, y - h * .5
    P = lambda s_, t_: (ox + (dx_ * s_ + nx_ * t_) * Lv, oy + (dy_ * s_ + ny_ * t_) * Lv)
    rot = math.atan2(dy_, dx_)
    # bow behind, on the opposite diagonal
    b0, b1 = (x - f * w * .42, y - h * .92), (x + f * w * .44, y - h * .06)
    cv.capsule(*b0, *b1, lw(cv, Lv * .012), (92, 52, 28))
    cv.capsule(b0[0], b0[1] + h * .035, b1[0] - f * w * .03, b1[1], max(.4, u * .45), (240, 235, 215))
    cv.ellipse(b1[0] - f * w * .04, b1[1] - h * .03, Lv * .03, Lv * .016, INK, rot=math.atan2(b1[1] - b0[1], b1[0] - b0[0]))
    edge = scale(c, .5)
    # rule: body = two rounded bouts joined by a narrow C-waist (figure-of-eight), dark rim
    for k, col in ((1.08, edge), (1.0, c)):
        for s_, ra, rb in ((-.29, .14, .155), (-.06, .11, .125), (-.17, .09, .095)):
            X, Y = P(s_, 0)
            lit_ellipse(cv, L, X, Y, ra * Lv * k, rb * Lv * k, col, rot=rot)
    # neck + pegbox + scroll
    cv.capsule(*P(.07, 0), *P(.4, 0), lw(cv, Lv * .028), scale(c, .8))
    X, Y = P(.44, 0)
    lit_ellipse(cv, L, X, Y, Lv * .045, Lv * .04, scale(c, .85))
    cv.ellipse(X, Y, Lv * .02, Lv * .02, scale(c, .45))
    for s_ in (.37, .41):
        cv.capsule(*P(s_, -.05), *P(s_, .05), lw(cv, Lv * .012, .5), INK)
    # fingerboard, tailpiece, chinrest, bridge, f-holes, strings
    cv.capsule(*P(-.2, 0), *P(.34, 0), lw(cv, Lv * .03), (28, 24, 24))
    cv.capsule(*P(-.42, 0), *P(-.3, 0), lw(cv, Lv * .035), (28, 24, 24))
    X, Y = P(-.39, .09)
    cv.ellipse(X, Y, Lv * .05, Lv * .035, (36, 30, 28), rot=rot)
    cv.capsule(*P(-.225, -.07), *P(-.225, .07), lw(cv, Lv * .01, .5), (230, 205, 160))
    for t_ in (-.075, .075):
        cv.capsule(*P(-.24, t_), *P(-.12, t_), lw(cv, Lv * .009, .45), (35, 20, 14))
    for t_ in (-.012, .012):
        cv.capsule(*P(-.32, t_), *P(.38, t_), max(.3, u * .3), (235, 230, 220), alpha=.6)


def draw_drum(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    rx = w * .46
    ry = rx * .3
    top, bot = y - h * .72 + ry, y - ry
    side = cyl_shade(L, c, x, rx)
    cv.ellipse(x, bot, rx, ry, side)
    cv.poly(quad(x - rx, top, x + rx, bot), side)
    # rule: zigzag tension cords across the shell = classic drum
    zig = []
    n = 7
    for i in range(n * 2 + 1):
        t = i / (n * 2)
        ang = math.pi * (1 - t)
        px = x + rx * math.cos(ang)
        py = (top + ry * math.sin(ang) * .9 + h * .05) if i % 2 == 0 else (bot + ry * math.sin(ang) * .9 - h * .05)
        zig.append((px, py))
    chain(cv, zig, lw(cv, h * .014), (245, 238, 220))
    # metal hoops top and bottom
    for yy in (top, bot):
        pts = arc_pts(x, yy, rx * 1.02, ry * 1.02, 0, math.pi, 14)
        chain(cv, pts, lw(cv, h * .035), SILVER, L)
    # drum head
    cv.ellipse(x, top, rx * 1.02, ry * 1.04, L.shade(SILVER, 0, -1, .6))
    cv.ellipse(x, top, rx * .95, ry * .92, L.shade((246, 242, 232), 0, -1, .8))
    # crossed sticks resting above
    sr = lw(cv, h * .028)
    for s in (-1, 1):
        lit_capsule(cv, L, x - s * w * .42, top - h * .02, x + s * w * .2, y - h * .98, sr, (222, 190, 140))
        cv.ellipse(x + s * w * .2, y - h * .98, sr * 1.4, sr * 1.4, L.shade((222, 190, 140), 0, -1, .7))


def keys(cv, x0, x1, y0, y1, u):
    """Piano keyboard strip: white keys with grouped black keys (2-3 pattern)."""
    n = max(7, int((x1 - x0) / max(u * 2.0, 1)))
    kw = (x1 - x0) / n
    cv.poly(quad(x0, y0, x1, y1), (248, 246, 240))
    for i in range(1, n):
        kx = x0 + i * kw
        cv.poly(quad(kx - max(.3, u * .25), y0, kx + max(.3, u * .25), y1), (170, 165, 160))
    for i in range(n - 1):
        if i % 7 in (0, 1, 3, 4, 5):
            kx = x0 + (i + 1) * kw
            cv.poly(quad(kx - kw * .32, y0, kx + kw * .32, y0 + (y1 - y0) * .6), (20, 18, 20))


def draw_piano(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    u = U(cv)
    x0, x1 = x - w * .46, x + w * .46
    gloss = lambda px, py, b=c: L.shade(b, 0, 0, 1)
    # tall upright case
    cv.poly(quad(x0, y - h, x1, y - h * .5), lambda px, py: mix(L.shade(c, 0, 0, 1), lighter(c, .2),
                                                                  .25 * max(0, 1 - abs((px - x0) / w - .3) * 8)))
    cv.poly(quad(x0 - w * .02, y - h, x1 + w * .02, y - h * .95), L.shade(lighter(c, .12), 0, -1, .6))
    # rule: two recessed panels on the upper front, then the white keyboard band: the upright-piano face
    for px0 in (x - w * .38, x + w * .03):
        cv.poly(quad(px0, y - h * .88, px0 + w * .35, y - h * .6), L.shade(scale(c, .8), 0, 0, 1))
    # keyboard ledge sticking out
    kt, kb = y - h * .49, y - h * .4
    cv.poly(quad(x0 - w * .02, kt - h * .03, x1 + w * .02, kt), L.shade(scale(c, .7), 0, 0, 1))
    keys(cv, x0, x1, kt, kb, u)
    cv.poly(quad(x0 - w * .03, kb, x1 + w * .03, kb + h * .06), L.shade(c, 0, .2, 1))
    # lower case + legs + pedals
    cv.poly(quad(x0 + w * .04, kb + h * .06, x1 - w * .04, y), L.shade(scale(c, .82), 0, 0, 1))
    for lx in (x0 + w * .01, x1 - w * .01):
        lit_capsule(cv, L, lx, kb + h * .06, lx, y - h * .02, lw(cv, w * .03), c)
    for dx in (-.06, 0, .06):
        cv.poly(quad(x + w * dx - w * .018, y - h * .06, x + w * dx + w * .018, y - h * .02), GOLD)


def draw_grand_piano(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    u = U(cv)
    f = facing(inst)
    X = lambda t: x + f * t * w
    ct, cb = y - h * .58, y - h * .4
    # rule: side view with the lid propped open, tall at the keyboard end, sweeping down to the round tail
    under = mix(c, (150, 150, 160), .3) if sum(c) < 200 else lighter(c, .25)
    lid = [(X(-.34), ct - h * .03), (X(-.3), y - h)] + [(X(-.3 + .76 * t), y - h + (h * .39) * (t ** 1.4)) for t in
                                                       [i / 10 for i in range(1, 11)]]
    cv.poly(lid, L.shade(under, -f * .2, .2, .9))
    chain(cv, lid[1:], lw(cv, h * .012), lighter(under, .35))
    # prop stick
    cv.capsule(X(.02), ct, X(.0), y - h * .86, lw(cv, h * .012), (60, 52, 46))
    # gold harp/plate edge showing above the case rim
    cv.poly(quad(min(X(-.34), X(.44)), ct - h * .035, max(X(-.34), X(.44)), ct), L.shade(GOLD, 0, 0, 1))
    # legs (three, tapered) and pedal lyre
    for t in (-.32, .08, .4):
        cv.poly([(X(t) - w * .022, cb), (X(t) + w * .022, cb), (X(t) + w * .013, y - h * .02), (X(t) - w * .013, y - h * .02)],
                L.shade(c, 0, 0, 1))
        cv.ellipse(X(t), y - h * .015, w * .016, h * .015, GOLD)
    cv.poly(quad(X(-.17) - w * .022, cb, X(-.17) + w * .022, y - h * .05), L.shade(c, 0, 0, 1))
    cv.poly(quad(X(-.17) - w * .045, y - h * .05, X(-.17) + w * .045, y - h * .02), GOLD)
    # case band with rounded tail
    x0, x1 = sorted((X(-.38), X(.4)))
    cv.poly(quad(x0, ct, x1, cb), lambda px, py: L.shade(c, 0, -.4 + .8 * (py - ct) / (cb - ct), 1))
    lit_ellipse(cv, L, X(.4), (ct + cb) / 2, w * .09, (cb - ct) / 2, c)
    cv.poly(quad(x0, ct, x1, ct + h * .02), L.shade(lighter(c, .3), 0, -1, .5))
    # music stand above the keys
    cv.poly([(X(-.33), ct - h * .02), (X(-.2), ct - h * .02), (X(-.23), ct - h * .16), (X(-.34), ct - h * .14)], L.shade(scale(c, .85), 0, 0, 1))
    # keyboard sticking out at the front end: white key band + black key tops
    k0, k1 = sorted((X(-.5), X(-.37)))
    cv.poly(quad(k0, ct + h * .01, k1, ct + h * .1), L.shade(c, 0, 0, 1))
    cv.poly(quad(k0, ct - h * .005, k1, ct + h * .045), (248, 246, 240))
    for i in range(4):
        kx = k0 + (k1 - k0) * (i + .5) / 4
        cv.poly(quad(kx - w * .008, ct - h * .005, kx + w * .008, ct + h * .02), (20, 18, 20))
    ek = k0 if f > 0 else k1
    cv.poly(quad(ek - w * .012, ct - h * .03, ek + w * .012, ct + h * .1), L.shade(c, 0, 0, 1))


# ---------------------------------------------------------------- room things
def draw_mirror(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    cy, rx, ry = y - h * .58, w * .44, h * .4
    # A-frame legs
    lr = lw(cv, w * .04)
    for s in (-1, 1):
        lit_capsule(cv, L, x + s * rx * .95, cy, x + s * w * .48, y - lr, lr, scale(c, .85))
    lit_capsule(cv, L, x - w * .42, y - h * .12, x + w * .42, y - h * .12, lr * .8, scale(c, .75))
    # thick coloured frame
    lit_ellipse(cv, L, x, cy, rx, ry, c)
    ring(cv, x, cy, rx * .86, ry * .9, lw(cv, w * .02, .4), lighter(c, .35))
    # rule: the glass is a pale blue-silver gradient crossed by two bright diagonal streaks = mirror
    gx, gy = rx * .8, ry * .86
    sky = lambda px, py: mix((222, 236, 245), (150, 175, 195), max(0, min(1, (py - (cy - gy)) / (2 * gy))))
    cv.ellipse(x, cy, gx, gy, sky)
    for off, wd in ((-.25, .13), (.05, .06)):
        x0 = x + gx * off
        pts = [(x0 - gx * .15, cy + gy * .5), (x0 - gx * .15 + gx * wd * 2, cy + gy * .5),
               (x0 + gx * .45 + gx * wd * 2, cy - gy * .55), (x0 + gx * .45, cy - gy * .55)]
        cv.poly(pts, (255, 255, 255), alpha=.6)


def draw_door(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    f = facing(inst)
    trim = (232, 228, 220) if sum(c) < 600 else (120, 100, 85)
    cv.poly(quad(x - w * .5, y - h, x + w * .5, y), L.shade(trim, 0, 0, 1))
    x0, x1, t = x - w * .42, x + w * .42, y - h * .955
    cv.poly(quad(x0, t, x1, y), L.shade(c, 0, 0, 1))
    # rule: four raised panels (bevel light on top-left, dark bottom-right) = panelled door, not a board
    pw = (x1 - x0) * .34
    for px0 in (x0 + (x1 - x0) * .11, x1 - (x1 - x0) * .11 - pw):
        for py0, py1 in ((t + h * .06, y - h * .55), (y - h * .47, y - h * .06)):
            cv.poly(quad(px0, py0, px0 + pw, py1), L.shade(scale(c, .72), 0, 0, 1))
            cv.poly(quad(px0 + pw * .12, py0 + h * .015, px0 + pw * .88, py1 - h * .015), L.shade(lighter(c, .1), 0, 0, 1))
    # knob on the latch side
    kx = x + f * w * .33
    r = lw(cv, w * .055)
    cv.poly(quad(kx - r * .6, y - h * .56, kx + r * .6, y - h * .44), L.shade(GOLD, 0, 0, 1))
    lit_ellipse(cv, L, kx, y - h * .5, r, r, GOLD)


# ---------------------------------------------------------------- containers
def weave(c, x0, y0, cell):
    def f(px, py):
        r = math.floor((py - y0) / cell)
        q = math.floor((px - x0) / cell + (.5 if r % 2 else 0))
        fy = (py - y0) / cell - r
        k = .82 + .28 * math.sin(fy * math.pi)
        return scale(c, k * (1.06 if (q + r) % 2 else .86))
    return f


def draw_basket(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    u = U(cv)
    top = y - h * .55
    rt, rb = w * .5, w * .38
    ry = rt * .22
    # handle arch behind and over (rule: a big arched handle + woven body = basket)
    hr = lw(cv, h * .045)
    chain(cv, arc_pts(x, top, rt * .78, h * .43, math.pi, 2 * math.pi, 14), hr, scale(c, .85), L)
    cv.ellipse(x, top, rt, ry, (70, 45, 25))
    cell = max(u * 2.2, h * .075)
    wv = weave(c, x, top, cell)
    body = [(x - rt, top), (x + rt, top), (x + rb, y - ry * .5)] + arc_pts(x, y - ry * .5, rb, ry * .6, 0, math.pi, 8)[1:] + [(x - rb, y - ry * .5)]
    sh = cyl_shade(L, (255, 255, 255), x, rt)
    cv.poly(body, lambda px, py: tuple(a * b / 255 for a, b in zip(wv(px, py), sh(px, py))))
    # rim
    chain(cv, arc_pts(x, top, rt, ry, 0, math.pi, 12), lw(cv, h * .045), lighter(c, .1), L)
    chain(cv, arc_pts(x, top, rt, ry, math.pi, 2 * math.pi, 12), lw(cv, h * .03), scale(c, .8), L)


def box3(cv, L, x, y, w, h, depth, c, side):
    """3/4 box filling x-w/2..x+w/2, y-h..y. Returns front face rect and the receding offset."""
    dx, dy = depth * .7, depth * .45
    if side > 0:
        fx0, fx1 = x - w / 2, x + w / 2 - dx
    else:
        fx0, fx1 = x - w / 2 + dx, x + w / 2
    ft = y - h + dy
    lit_box(cv, L, fx0, ft, fx1, y, depth, c, side)
    return (fx0, ft, fx1, y), (dx * side, -dy)


def lit_side(ctx):
    return 1 if ctx.L.d[0] >= 0 else -1


def draw_box(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    s = lit_side(ctx)
    (fx0, ft, fx1, fb), (dx, dy) = box3(cv, L, x, y, w, h, w * .4, c, s)
    tape = mix(c, (225, 200, 150), .55) if inst.color else (205, 175, 120)
    # rule: a tape strip along the lid seam and down the front = cardboard box
    mx = (fx0 + fx1) / 2
    tw = (fx1 - fx0) * .07
    cv.poly([(mx - tw, ft), (mx + tw, ft), (mx + tw + dx, ft + dy), (mx - tw + dx, ft + dy)], L.shade(tape, 0, -1, .4))
    cv.poly(quad(mx - tw, ft, mx + tw, ft + (fb - ft) * .3), L.shade(tape, 0, 0, 1))
    # flap seam across the top face
    cv.capsule(fx0 + dx * .5, ft + dy * .5, fx1 + dx * .5, ft + dy * .5, max(.3, U(cv) * .35), scale(c, .6))
    # hand hole on the side face
    sx = (fx1 if s > 0 else fx0) + dx * .5
    cv.ellipse(sx, ft + dy * .5 + (fb - ft) * .3, abs(dx) * .22, (fb - ft) * .06, scale(c, .35))


def draw_gift(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    rib = (245, 210, 70) if inst.color not in ("yellow", "gold", "orange") else (240, 240, 245)
    if inst.color in ("white", "silver", "gray", "grey"):
        rib = (210, 40, 50)
    s = lit_side(ctx)
    bh = h * .74
    (fx0, ft, fx1, fb), (dx, dy) = box3(cv, L, x, y, w, bh, w * .36, c, s)
    # lid lip: darker band below the top
    cv.poly(quad(fx0, ft + bh * .14, fx1, ft + bh * .19), L.shade(scale(c, .75), 0, 0, 1))
    mx = (fx0 + fx1) / 2
    rw = (fx1 - fx0) * .09
    # rule: ribbon crosses the box on every visible face, then a two-loop bow on top = gift
    cv.poly(quad(mx - rw, ft, mx + rw, fb), L.shade(rib, 0, 0, 1))
    cv.poly([(mx - rw, ft), (mx + rw, ft), (mx + rw + dx, ft + dy), (mx - rw + dx, ft + dy)], L.shade(rib, 0, -1, .5))
    tmy = ft + dy * .5
    cv.poly([(fx0 + dx * .5, tmy - rw * .5), (fx1 + dx * .5, tmy - rw * .5), (fx1 + dx * .5, tmy + rw * .5), (fx0 + dx * .5, tmy + rw * .5)],
            L.shade(rib, 0, -1, .5))
    sx = fx1 if s > 0 else fx0
    smy = ft + (fb - ft) * .5
    cv.poly([(sx, smy - rw), (sx + dx, smy - rw + dy), (sx + dx, smy + rw + dy), (sx, smy + rw)], L.shade(rib, s, 0, .4))
    # bow
    bx, by = mx + dx * .5, tmy
    for k in (-1, 1):
        lit_ellipse(cv, L, bx + k * w * .14, by - h * .1, w * .15, h * .1, rib, rot=k * .5)
        cv.ellipse(bx + k * w * .13, by - h * .1, w * .06, h * .04, scale(rib, .6), rot=k * .5)
        cv.poly([(bx, by), (bx + k * w * .05, by), (bx + k * w * .16, by + h * .1), (bx + k * w * .1, by + h * .11)], L.shade(rib, 0, 0, 1))
    lit_ellipse(cv, L, bx, by - h * .05, w * .06, h * .055, rib)


def draw_bucket(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    rt, rb = w * .45, w * .34
    ry = rt * .25
    top = y - h * .72
    # wire handle up over the top
    chain(cv, arc_pts(x, top + ry * .2, rt * .98, h * .27, math.pi, 2 * math.pi, 14), lw(cv, h * .02), (70, 70, 75))
    cv.ellipse(x, top, rt, ry, (60, 64, 70))
    cv.ellipse(x, top + ry * .2, rt * .9, ry * .78, L.shade((90, 140, 200), 0, -1, .7))
    side = cyl_shade(L, c, x, rt)
    cv.poly([(x - rt, top), (x + rt, top), (x + rb, y - ry * .5), (x - rb, y - ry * .5)], side)
    cv.ellipse(x, y - ry * .5, rb, ry * .6, side)
    # rule: two pressed ridges around the pail
    for t in (.33, .7):
        yy = top + (y - top) * t
        hw = rt + (rb - rt) * t
        chain(cv, arc_pts(x, yy, hw, ry * .8, 0, math.pi, 10), lw(cv, h * .018), scale(c, .7))
    chain(cv, arc_pts(x, top, rt, ry, 0, math.pi, 12), lw(cv, h * .028), lighter(c, .3), L)
    for s in (-1, 1):
        cv.ellipse(x + s * rt * .98, top + ry * .2, lw(cv, w * .03), lw(cv, w * .03), (60, 60, 64))


def draw_barrel(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    u = U(cv)
    R = w * .5
    ry = R * .22
    top, bot = y - h + ry, y - ry

    def hw(yy):
        t = (yy - top) / (bot - top)
        return R * (.82 + .18 * math.sin(math.pi * t))
    n = 16
    ys = [top + (bot - top) * i / n for i in range(n + 1)]
    pts = [(yy, hw(yy)) for yy in ys]
    lathe(cv, L, x, pts, c)
    cv.ellipse(x, bot, hw(bot), ry, cyl_shade(L, c, x, R))
    # staves: dark lines following the bulge
    for s in (-.66, -.33, 0, .33, .66):
        line = [(x + s * hw(yy), yy) for yy in ys]
        chain(cv, line, max(.3, u * .35), scale(c, .62))
    # rule: dark iron hoops bowed like ellipse halves = barrel, not a drum
    for t in (.1, .3, .7, .9):
        yy = top + (bot - top) * t
        r = hw(yy) * 1.01
        bh = max(u * 1.2, h * .04)
        band = arc_pts(x, yy, r, ry, 0, math.pi, 12) + list(reversed(arc_pts(x, yy - bh, r, ry, 0, math.pi, 12)))
        cv.poly(band, cyl_shade(L, (70, 66, 64), x, r))
    # lid
    cv.ellipse(x, top, hw(top), ry, L.shade(lighter(c, .12), 0, -1, .6))
    cv.ellipse(x, top, hw(top) * .86, ry * .8, L.shade(c, 0, -1, .5))
    for s in (-.3, .3):
        cv.capsule(x + s * hw(top) * .86, top - ry * .7, x + s * hw(top) * .86, top + ry * .7, max(.3, u * .3), scale(c, .65))


def draw_chest(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    u = U(cv)
    # rule: a yellower gold (hue ~50) and a near-black lining stay out of the colour pass's red/orange/brown
    # 'confusable' pull, so a red chest keeps its gold treasure and open lid
    TGOLD = (240, 212, 52)
    x0, x1 = x - w * .45, x + w * .45
    if inst.color:
        # rule: a chest with a named colour is drawn CLOSED (domed lid + front in that colour, yellow-gold straps,
        # lock, a few coins spilled at its foot) so the colour dominates and survives the colour pass
        bt = y - h * .55
        cv.poly(quad(x0, bt, x1, y), L.shade(c, 0, 0, 1))
        dome = [(x0, bt)] + arc_pts(x, bt, w * .45, h * .42, math.pi, 2 * math.pi, 14) + [(x1, bt)]
        cv.poly(dome, lambda px, py: L.shade(c, (px - x) / w * .6, -.4 - .5 * (bt - py) / (h * .42), .8))
        cv.poly(quad(x0, bt - h * .01, x1, bt + h * .03), scale(c, .55))
        for t in (.45, .75):
            yy = bt + (y - bt) * t
            cv.poly(quad(x0, yy, x1, yy + max(u * .4, h * .008)), scale(c, .6))
        sw = w * .045
        for sx in (x0 + w * .12, x1 - w * .12):
            top_ = bt - h * .42 * math.sqrt(max(0, 1 - ((sx - x) / (w * .45)) ** 2))
            cv.poly(quad(sx - sw, top_, sx + sw, y), L.shade(TGOLD, 0, 0, 1))
        cv.poly(quad(x - w * .07, bt - h * .06, x + w * .07, bt + h * .14), L.shade(TGOLD, 0, 0, 1))
        cv.ellipse(x, bt + h * .03, lw(cv, w * .018), lw(cv, w * .018), INK)
        for dx, dy in ((-.3, 0), (-.24, 0), (-.27, -.04), (.33, 0)):
            cv.ellipse(x + dx * w, y - h * .02 + dy * h, w * .035, h * .022, L.shade(lighter(TGOLD, .2), 0, -1, .8))
        return
    bt = y - h * .5
    # open lid behind: inside lining framed by wood + gold band
    lt = y - h
    lid = [(x0, bt - h * .04)] + arc_pts(x, lt + w * .14, w * .45, w * .14, math.pi, 2 * math.pi, 12) + [(x1, bt - h * .04)]
    cv.poly(lid, L.shade(scale(c, .8), 0, 0, 1))
    lin = [(x0 + w * .05, bt)] + arc_pts(x, lt + w * .17, w * .4, w * .11, math.pi, 2 * math.pi, 12) + [(x1 - w * .05, bt)]
    # rule: dark lining when the chest itself is red-ish, so lid + lining don't merge into one bed-headboard slab
    cv.poly(lin, (120, 30, 36) if not (c[0] > 1.6 * c[1] and c[0] > 1.6 * c[2]) else (40, 26, 22))

    # rule: a heap of gold coins bulging out of the open chest = treasure, not just a box
    if night(ctx):
        glow(cv, x, bt, w * .5, (255, 220, 120), 1.2)
    cv.poly([(x0 + w * .03, bt + h * .05)] + arc_pts(x, bt + h * .02, w * .42, h * .2, math.pi, 2 * math.pi, 12) + [(x1 - w * .03, bt + h * .05)],
            lambda px, py: L.shade(TGOLD, (px - x) / w, -.5, .8))
    rng = inst.rng
    for i in range(int(14)):
        a = rng.uniform(math.pi * 1.1, math.pi * 1.9)
        rr = rng.uniform(.2, .9)
        cx, cy = x + math.cos(a) * w * .38 * rr, bt + h * .02 + math.sin(a) * h * .17 * rr
        cv.ellipse(cx, cy, w * .035, h * .022, L.shade(lighter(TGOLD, .25), 0, -1, .8))
    cv.ellipse(x - w * .12, bt - h * .08, w * .03, w * .03, (220, 40, 60))
    cv.ellipse(x + w * .15, bt - h * .05, w * .028, w * .028, (60, 120, 230))
    # front of the chest: planks + gold straps + lock
    cv.poly(quad(x0, bt, x1, y), L.shade(c, 0, 0, 1))
    for t in (.33, .66):
        yy = bt + (y - bt) * t
        cv.poly(quad(x0, yy, x1, yy + max(u * .4, h * .008)), scale(c, .6))
    sw = w * .055
    for sx in (x0 + w * .1, x1 - w * .1):
        cv.poly(quad(sx - sw, bt, sx + sw, y), L.shade(TGOLD, 0, 0, 1))
    cv.poly(quad(x0, bt, x1, bt + h * .05), L.shade(TGOLD, 0, -.3, 1))
    cv.poly(quad(x0, y - h * .04, x1, y), L.shade(scale(TGOLD, .85), 0, 0, 1))
    cv.poly(quad(x - w * .07, bt + h * .03, x + w * .07, bt + h * .2), L.shade(TGOLD, 0, 0, 1))
    cv.ellipse(x, bt + h * .1, lw(cv, w * .018), lw(cv, w * .018), INK)
    cv.poly([(x - lw(cv, w * .01), bt + h * .1), (x + lw(cv, w * .01), bt + h * .1), (x, bt + h * .16)], INK)


def draw_ladder(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    rr = lw(cv, w * .07)
    # back legs (rule: the darker rear A-frame legs give the stepladder its stance)
    for s in (-1, 1):
        lit_capsule(cv, L, x + s * w * .2, y - h * .96, x + s * w * .32, y - rr, rr * .8, scale(c, .55))
    # front rails taper toward the top
    for s in (-1, 1):
        lit_capsule(cv, L, x + s * w * .27, y - h * .98, x + s * w * .44, y - rr, rr, c)
    # rule: evenly spaced rungs (six or more) = ladder
    n = 6
    for i in range(1, n + 1):
        t = i / (n + 1)
        yy = y - h * .98 + (h * .98) * t
        half = w * (.27 + .17 * t)
        cv.poly(quad(x - half, yy - rr * .7, x + half, yy + rr * .7), L.shade(lighter(c, .08), 0, -.3, 1))
        cv.poly(quad(x - half, yy + rr * .3, x + half, yy + rr * .7), L.shade(scale(c, .7), 0, 0, 1))
    cv.poly(quad(x - w * .31, y - h, x + w * .31, y - h * .94), L.shade(scale(c, .8), 0, -1, .8))


# ---------------------------------------------------------------- wearables
def draw_hat(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    word = inst.word or "hat"
    if "cowboy" in word or "stetson" in word:
        kind, dflt = "cowboy", (150, 100, 55)
    elif "sun" in word or "straw" in word or "beach" in word:
        kind, dflt = "sun", (226, 196, 128)
    elif "witch" in word or "wizard" in word:
        kind, dflt = "witch", (60, 40, 90)
    elif "fedora" in word or "trilby" in word or "panama" in word:
        kind, dflt = "fedora", (95, 90, 88)
    elif "bowler" in word or "derby" in word:
        kind, dflt = "bowler", (35, 33, 36)
    elif "cap" in word or "baseball" in word:
        kind, dflt = "cap", (40, 80, 170)
    elif "beret" in word:
        kind, dflt = "beret", (34, 32, 38)
    elif "top" in word:
        kind, dflt = "top", (34, 32, 38)
    else:
        # rule: a plain "hat" = the classic fedora (pinched crown, band, brim all round); a bare tall cylinder on a
        # brim read as a cup
        kind, dflt = "fedora", (120, 88, 60)
    c = color_of(inst, dflt)
    if kind == "cap":
        # rule: baseball cap = round low dome + a wide flat bill sticking out toward the facing side, button on top
        f = facing(inst)
        rx, base = w * .3, y - h * .2
        cx = x - f * w * .1
        cv.ellipse(x + f * w * .25, base + h * .06, w * .26, h * .1, L.shade(scale(c, .7), 0, 1, .5))   # bill underside
        cv.ellipse(x + f * w * .25, base + h * .03, w * .25, h * .08, L.shade(c, 0, -1, .6))           # bill top
        dome = arc_pts(cx, base, rx, h * .55, math.pi, 2 * math.pi, 16) + arc_pts(cx, base, rx, h * .08, 0, math.pi, 8)
        cv.poly(dome, lambda px, py: L.shade(c, (px - cx) / rx * .7, -.6, .7))
        for k in (-.33, .33):   # rule: panel seams sell the cap crown
            cv.capsule(cx + rx * k, base - h * .03, cx + rx * k * .4, base - h * .48, max(.3, U(cv) * .35), scale(c, .72))
        cv.ellipse(cx, base - h * .55, w * .035, h * .04, scale(c, .7))
        return
    if kind == "beret":
        # rule: beret = wide soft flat disc slouched to one side with a tiny stalk on top
        f = facing(inst)
        cy = y - h * .35
        cv.ellipse(x - f * w * .06, cy, w * .46, h * .28, L.shade(c, 0, -.8, .6), rot=-f * .18)
        cv.ellipse(x - f * w * .06, cy + h * .08, w * .4, h * .16, L.shade(scale(c, .75), 0, .5, .6), rot=-f * .18)
        cv.poly(quad(x - w * .3, cy + h * .14, x + w * .3, cy + h * .26), scale(c, .6))
        cv.capsule(x - f * w * .06, cy - h * .26, x - f * w * .04, cy - h * .4, max(.4, w * .03), scale(c, .7))
        return
    band = (190, 40, 45) if sum(c) < 200 else scale(c, .35)
    if kind == "sun":
        band = (200, 70, 90) if inst.color is None else contrast(c)
    by = y - h * .16
    brim_rx = {"top": .4, "cowboy": .48, "sun": .5, "witch": .5, "fedora": .44, "bowler": .36}[kind] * w
    bry = brim_rx * (.2 if kind != "sun" else .24)
    # brim: underside thickness then the lit top (rule: wide flat ellipse = brim; the crown sits on its centre)
    if kind == "cowboy":
        # rule: cowboy brim curls up at both sides
        ang = [math.pi * i / 16 for i in range(17)]
        curl = lambda a: h * .2 * math.cos(a) ** 4
        front = [(x + brim_rx * math.cos(a), by + bry * math.sin(a) - curl(a)) for a in ang]
        back = [(x + brim_rx * math.cos(a), by - bry * .8 * math.sin(a) - curl(a)) for a in ang]
        thick = [(px, py + h * .05) for px, py in front]
        cv.poly(front + list(reversed(thick)), L.shade(scale(c, .6), 0, 1, .4))
        cv.poly(front + list(reversed(back)), L.shade(c, 0, -.7, .7))
    else:
        cv.ellipse(x, by + bry * .25, brim_rx, bry, L.shade(scale(c, .6), 0, 1, .4))
        cv.ellipse(x, by, brim_rx, bry, L.shade(lighter(c, .08), 0, -1, .55))
    if kind == "top":
        rx = w * .2
        top = y - h * .98
        side = cyl_shade(L, c, x, rx)
        cv.poly(quad(x - rx * .96, by, x + rx * .96, top + bry * .4), side)
        cv.ellipse(x, by, rx * .96, bry * .45, side)
        cv.poly(quad(x - rx, top + bry * .4, x + rx, top + bry * .4 + h * .02), side)
        cv.ellipse(x, top + bry * .4, rx, bry * .45, L.shade(lighter(c, .18), 0, -1, .6))
        cv.poly(quad(x - rx * .965, by - h * .2, x + rx * .965, by - h * .06), cyl_shade(L, band, x, rx))
        cv.ellipse(x, by - h * .06, rx * .965, bry * .45, cyl_shade(L, band, x, rx))
    elif kind in ("cowboy", "fedora"):
        rx = w * .22
        top = y - h * (.92 if kind == "cowboy" else .85)
        # rule: cowboy crown: two rounded lobes with a pinched crease in the middle
        tops = [(x + rx * .92 * t, top + h * .11 * math.exp(-(t / .28) ** 2) + h * .14 * t ** 6) for t in [i / 8 - 1 for i in range(17)]]
        crown = [(x - rx, by - h * .02)] + tops + [(x + rx, by - h * .02)]
        if kind == "fedora":
            # rule: fedora crown is LOW (about half the hat height) and tapers to a pinched, dented top
            top = y - h * .7
            crown = [(x - rx * 1.02, by - h * .02), (x - rx * .86, top + h * .08), (x - rx * .55, top + h * .01), (x - rx * .2, top + h * .03),
                     (x, top + h * .1), (x + rx * .2, top + h * .03), (x + rx * .55, top + h * .01), (x + rx * .86, top + h * .08), (x + rx * 1.02, by - h * .02)]
        cv.poly(crown, cyl_shade(L, c, x, rx))
        cv.ellipse(x, by - h * .02, rx, bry * .4, cyl_shade(L, c, x, rx))
        cv.poly(quad(x - rx * .99, by - h * .16, x + rx * .99, by - h * .06), cyl_shade(L, band, x, rx))
        cv.capsule(x, top + h * .12, x, by - h * .25, max(.3, U(cv) * .4), scale(c, .7))
    elif kind == "sun":
        rx = w * .2
        # rule: low rounded dome on a very wide brim = sun hat
        dome = arc_pts(x, by - h * .02, rx * 1.1, h * .32, math.pi, 2 * math.pi, 14) + arc_pts(x, by - h * .02, rx, bry * .35, 0, math.pi, 8)[::-1][1:]
        cv.poly(dome, lambda px, py: L.shade(c, (px - x) / rx * .8, -.5, .7))
        cv.poly(quad(x - rx, by - h * .14, x + rx, by - h * .03), cyl_shade(L, band, x, rx))
        cv.ellipse(x, by - h * .03, rx, bry * .35, cyl_shade(L, band, x, rx))
        # rule: ribbon tails trailing off the side of the brim
        tx = x + rx * .8
        cv.poly([(tx, by - h * .08), (tx + w * .12, by + h * .2), (tx + w * .06, by + h * .22), (tx - w * .02, by - h * .03)], L.shade(band, 0, 0, 1))
    elif kind == "witch":
        rx = w * .22
        cv.poly([(x - rx, by), (x + rx, by), (x + rx * .3, y - h * .62), (x + w * .28, y - h * .98), (x - rx * .25, y - h * .66)],
                cyl_shade(L, c, x, rx))
        cv.poly(quad(x - rx * .98, by - h * .12, x + rx * .98, by - h * .01), cyl_shade(L, (190, 150, 50), x, rx))
    elif kind == "bowler":
        rx = w * .23
        # rule: bowler = tall rounded half-dome on a narrow brim
        dome = arc_pts(x, by - h * .02, rx, h * .46, math.pi, 2 * math.pi, 14) + arc_pts(x, by - h * .02, rx, bry * .35, 0, math.pi, 8)[::-1][1:]
        cv.poly(dome, lambda px, py: L.shade(c, (px - x) / rx * .8, -.5, .7))
        band_pts = [(x - rx, by - h * .14), (x + rx, by - h * .14)] + arc_pts(x, by - h * .02, rx, bry * .35, 0, math.pi, 8)
        cv.poly(band_pts, cyl_shade(L, band, x, rx))


SNEAKER_SOLE = [(0, .02), (.02, .2), (.97, .2), (1.0, .12), (.97, .02)]


def draw_shoe(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    f = facing(inst)
    # local frame: u 0 (heel) -> 1 (toe) across the width, v up in units of h
    P = lambda u_, v: (x + f * (u_ - .5) * w, y - v * h)
    u = U(cv)
    word = inst.word or ""
    dress = any(k in word for k in ("dress shoe", "loafer", "oxford"))
    if dress:
        # rule: dress shoe = low dark leather profile, small opening, dark sole with a heel block
        c = color_of(inst, (62, 38, 26))
        cv.poly([P(0, 0), P(.22, 0), P(.22, .1), P(0, .1)], (30, 22, 18))
        cv.poly([P(.22, .02), P(.97, .02), P(1, .08), P(.22, .08)], (35, 26, 20))
        up = [(.01, .08), (0, .62), (.05, .8), (.3, .74), (.44, .78), (.64, .62), (.84, .46), (.96, .32), (1, .15), (.97, .08)]
        cv.poly([P(*p) for p in up], L.shade(c, 0, -.3, .95))
        cv.poly([P(.07, .78), P(.3, .73), P(.28, .66), P(.09, .69)], (25, 18, 15))
        cv.capsule(*P(.36, .74), *P(.56, .64), lw(cv, h * .03, .5), lighter(c, .3))
        cv.ellipse(*P(.86, .3), w * .06, h * .04, lighter(c, .4), alpha=.5)
        return
    # sole (white, thick, tread line)
    cv.poly([P(0, .0), P(0, .2), P(.96, .2), P(1, .13), P(.97, .0)], L.shade((245, 243, 238), 0, 0, 1))
    cv.poly([P(0, .0), P(.97, .0), P(.985, .05), P(0, .05)], (175, 170, 165))
    # upper: heel counter, collar, tongue, lacing slope, toe
    up = [(.01, .2), (0, .62), (.04, .82), (.16, .88), (.24, .8), (.34, .78), (.4, .95), (.48, .9), (.5, .74),
          (.66, .58), (.82, .45), (.95, .35), (.98, .2)]
    cv.poly([P(*p) for p in up], L.shade(c, 0, -.25, .95))
    # collar opening
    cv.poly([P(.16, .86), P(.24, .78), P(.35, .76), P(.38, .86), P(.2, .9)], (40, 34, 34))
    # rule: white toe cap + side stripe + laces = sneaker at a glance
    toe = (240, 238, 232)
    cv.poly([P(.78, .2), P(.8, .36), P(.88, .4), P(.95, .35), P(.98, .2)], L.shade(toe, 0, -.4, .9))
    stripe = contrast(c)
    cv.poly([P(.2, .32), P(.45, .5), P(.66, .55), P(.42, .4), P(.25, .26)], L.shade(stripe, 0, 0, 1))
    for k in range(4):
        t = k / 3
        a = P(.42 + .32 * t, .78 - .3 * t)
        b = P(.5 + .32 * t, .84 - .3 * t)
        cv.capsule(a[0], a[1], b[0], b[1], lw(cv, h * .03, .5), (250, 250, 250))
    # heel tab
    cv.poly([P(0, .62), P(.04, .82), P(.08, .84), P(.05, .6)], L.shade(scale(c, .7), 0, 0, 1))


def draw_boot(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    f = facing(inst)
    P = lambda u_, v: (x + f * (u_ - .5) * w, y - v * h)
    word = inst.word or ""
    # sole + heel block
    cv.poly([P(0, 0), P(.3, 0), P(.3, .06), P(.0, .08)], (40, 30, 26))
    cv.poly([P(.3, .015), P(1, .015), P(1, .07), P(.3, .07)], (45, 34, 28))
    # rule: tall shaft rising from the heel half of the foot = boot
    pts = [(.02, .07), (.04, 1.0), (.5, 1.0), (.5, .42), (.66, .3), (.86, .25), (.98, .2), (1, .07)]
    if "cowboy" in word:
        pts = [(.02, .07), (0, 1.0), (.2, .93), (.5, 1.0), (.47, .42), (.66, .3), (.86, .22), (1.0, .14), (.95, .07)]
    cv.poly([P(*p) for p in pts], lambda px, py: L.shade(c, f * .1, 0, 1))
    cv.poly([P(.04, .95), P(.5, .95), P(.5, 1.0), P(.04, 1.0)], L.shade(scale(c, .7), 0, -1, .6))
    cv.ellipse(*P(.27, .99), w * .23, h * .025, scale(c, .4))
    # toe cap shine
    cv.ellipse(*P(.85, .2), w * .09, h * .04, lighter(c, .3), alpha=.5)
    if "cowboy" not in word and "rain" not in word:
        for k in range(4):
            a = P(.48, .45 + k * .12)
            b = P(.38, .5 + k * .12)
            cv.capsule(a[0], a[1], b[0], b[1], lw(cv, h * .015, .5), (230, 210, 170))


def draw_sunglasses(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    word = inst.word or ""
    clear = not ("sun" in word or "shade" in word)
    frame = color_of(inst, (30, 28, 32))
    u = U(cv)
    fr = lw(cv, h * (.06 if clear else .09))
    cy = y - h * .42
    lr = w * .2
    # temple arms receding back (seen a little from above)
    for s in (-1, 1):
        # rule: temple arms recede inward toward the back, drawn thin and darker so they don't read as horns
        cv.capsule(x + s * w * .45, cy - h * .25, x + s * w * .36, y - h * .9, fr * .6, scale(frame, .6))
    for s in (-1, 1):
        lx = x + s * w * .25
        if clear:
            # rule: eyeglasses = round thin rims with pale see-through lenses and a glare streak
            cv.ellipse(lx, cy, lr, h * .37, (225, 238, 245), alpha=.55)
            ring(cv, lx, cy, lr, h * .37, fr, frame, n=18, L=L)
            cv.capsule(lx - lr * .4, cy + h * .1, lx + lr * .1, cy - h * .2, lw(cv, h * .04), (255, 255, 255), alpha=.7)
        else:
            # rule: sunglasses = two big dark lenses with a bright diagonal glint, thick top bar
            lens = mix((25, 30, 45), frame, .3) if inst.color else (25, 30, 45)
            pts = rrect(lx - lr, cy - h * .32, lx + lr, cy + h * .42, h * .25)
            cv.poly(pts, lambda px, py, l=lens: mix(lighter(l, .2), l, (py - (cy - h * .32)) / (h * .74)))
            chain(cv, pts + pts[:1], fr * .6, frame)
            cv.capsule(lx - lr * .5, cy + h * .12, lx - lr * .05, cy - h * .18, lw(cv, h * .05), (255, 255, 255), alpha=.55)
    # bridge + top bar
    cv.capsule(x - w * .06, cy - h * .2, x + w * .06, cy - h * .2, fr, frame)
    if not clear:
        cv.capsule(x - w * .45, cy - h * .3, x + w * .45, cy - h * .3, fr, frame)


def draw_crown(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    rx = w * .44
    ry = rx * .18
    bt, bb = y - h * .4, y - ry
    # velvet cap behind the spikes
    lit_ellipse(cv, L, x, bt + h * .02, rx * .85, h * .38, (150, 25, 40))
    # rule: five spikes tipped with pearls rising from a band = crown
    pk = [(-1, .62), (-.5, .82), (0, .95), (.5, .82), (1, .62)]
    pts = [(x - rx, bt + h * .05)]
    for i, (s, ht) in enumerate(pk):
        px = x + s * rx * .92
        pts.append((px, y - h * ht))
        if i < 4:
            mx = x + (s + .25) * rx * .92
            pts.append((mx, bt - h * .02))
    pts.append((x + rx, bt + h * .05))
    cv.poly(pts, cyl_shade(L, c, x, rx))
    for s, ht in pk:
        lit_ellipse(cv, L, x + s * rx * .92, y - h * ht - h * .02, w * .045, w * .045, (250, 245, 235) if inst.color in (None, "gold", "yellow") else lighter(c, .5))
    # band: front half of a short cylinder (top and bottom edges bow downward)
    band = arc_pts(x, bt, rx, ry, 0, math.pi, 12) + list(reversed(arc_pts(x, bb, rx, ry, 0, math.pi, 12)))
    cv.poly(band, cyl_shade(L, c, x, rx))
    gy = (bt + bb) / 2 + ry * .8
    for s, col in ((-.6, (40, 90, 220)), (0, (215, 30, 50)), (.6, (40, 170, 90))):
        gx = x + s * rx
        lit_ellipse(cv, L, gx, gy, w * .055, h * .07, col)
    chain(cv, arc_pts(x, bt, rx, ry, 0, math.pi, 12), lw(cv, h * .02, .5), lighter(c, .4))


def draw_watch(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    u = U(cv)
    cy = y - h * .5
    R = w * .46
    sw = w * .34
    # rule: strap runs up and down out of the case, with holes + buckle = wristwatch, not a clock
    cv.poly([(x - sw, cy), (x + sw, cy), (x + sw * .85, y - h), (x - sw * .85, y - h)], cyl_shade(L, c, x, sw))
    cv.poly([(x - sw, cy), (x + sw, cy), (x + sw * .85, y), (x - sw * .85, y)], cyl_shade(L, c, x, sw))
    for k in range(3):
        cv.ellipse(x, y - h * (.08 + k * .07), lw(cv, w * .04), lw(cv, w * .04), scale(c, .45))
    cv.poly(quad(x - sw * 1.05, y - h * .97, x + sw * 1.05, y - h * .9), L.shade(SILVER, 0, -.3, 1))
    # case, crown knob, face
    cv.poly(quad(x + R * .9, cy - h * .03, x + R * 1.12, cy + h * .03), L.shade(SILVER, 1, 0, .6))
    lit_ellipse(cv, L, x, cy, R, R, SILVER)
    cv.ellipse(x, cy, R * .8, R * .8, (250, 250, 246))
    for a in range(4):
        ang = a * math.pi / 2
        cv.ellipse(x + math.cos(ang) * R * .62, cy + math.sin(ang) * R * .62, lw(cv, R * .07, .45), lw(cv, R * .07, .45), (60, 60, 66))
    hr = lw(cv, R * .07, .45)
    cv.capsule(x, cy, x + R * .4, cy - R * .2, hr, INK)
    cv.capsule(x, cy, x - R * .1, cy - R * .62, hr * .8, INK)
    cv.ellipse(x - R * .35, cy - R * .38, R * .25, R * .12, (255, 255, 255), rot=-.7, alpha=.5)


def draw_headphones(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    cy = y - h * .3
    # rule: thick headband arc joining two big ear cups = headphones
    band = arc_pts(x, cy, w * .36, h * .62, math.pi, 2 * math.pi, 16)
    chain(cv, band, lw(cv, h * .07), c, L)
    pad = arc_pts(x, cy + h * .03, w * .3, h * .55, math.pi * 1.2, math.pi * 1.8, 10)
    chain(cv, pad, lw(cv, h * .05), scale(c, .55) if sum(c) > 200 else (70, 70, 76), L)
    for s in (-1, 1):
        ex = x + s * w * .36
        # yoke
        lit_capsule(cv, L, ex, cy - h * .1, ex, cy - h * .02, lw(cv, w * .05), SILVER)
        # cushion toward the head side, cup outside
        lit_ellipse(cv, L, ex - s * w * .03, cy + h * .12, w * .1, h * .22, (40, 38, 42))
        lit_ellipse(cv, L, ex + s * w * .04, cy + h * .12, w * .11, h * .22, c)
        cv.ellipse(ex + s * w * .055, cy + h * .12, w * .055, h * .12, lighter(c, .25))


# ---------------------------------------------------------------- small props
def _night_on(name):
    import os
    ev = dict(kv.split("=") for kv in os.environ.get("PYDRAW_EXP", "").split(",") if "=" in kv)
    return ev.get(name, "1") != "0"


def draw_balloon(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    # rule: flyers get a fixed sky size, so the body takes ~60% of the box and the string the rest
    rx, ry = w * .47, h * .3
    cy = y - h + ry
    # string: wavy, leaning toward the canvas centre so a bunch reads as tied together
    end_x = x + (cv.w / 2 - x) * .25
    end_y = y
    hb = getattr(inst, "bound", None)
    if hb is not None and getattr(inst, "held_by", None) is not None and getattr(hb, "hand", None) and _night_on("inter"):
        end_x, end_y = hb.hand   # rule (night): a held balloon's string ends in the holder's hand
    pts = []
    for i in range(9):
        t = i / 8
        pts.append((x + (end_x - x) * t + math.sin(t * 9) * w * .07 * (1 - t * .7), cy + ry + h * .04 + (end_y - cy - ry - h * .04) * t))
    chain(cv, pts, max(.35, U(cv) * .4), (90, 90, 95))
    # rule: egg-shaped body (narrower at the knot) + knot + strong glossy highlight = balloon
    lit_ellipse(cv, L, x, cy, rx, ry, c)
    cv.poly([(x - rx * .6, cy + ry * .55), (x + rx * .6, cy + ry * .55), (x + rx * .15, cy + ry * .98), (x - rx * .15, cy + ry * .98)],
            L.shade(c, 0, .5, .8))
    cv.poly([(x - rx * .15, cy + ry + h * .045), (x + rx * .15, cy + ry + h * .045), (x, cy + ry * .95)], scale(c, .75))
    hx = x + (-1 if ctx.L.d[0] >= 0 else 1) * -rx * .35
    cv.ellipse(hx, cy - ry * .45, rx * .18, ry * .26, (255, 255, 255), rot=.5 if hx > x else -.5, alpha=.7)


def draw_key(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    f = facing(inst)
    cy = y - h * .5
    # rule: ring bow with a real hole + long shaft + toothed bit = key
    bx = x - f * w * .3
    r = lw(cv, h * .14)
    ring(cv, bx, cy, h * .34, h * .34, r, c, n=14, L=L)
    lit_capsule(cv, L, bx + f * h * .4, cy, x + f * w * .48, cy, lw(cv, h * .12), c)
    for t, d in ((.2, .38), (.35, .3)):
        tx = x + f * w * t
        cv.poly(quad(min(tx, tx + f * w * .09), cy, max(tx, tx + f * w * .09), cy + h * d), L.shade(c, 0, 0, 1))
    cv.ellipse(x + f * w * .36, cy + h * .25, lw(cv, w * .04), h * .2, L.shade(c, 0, 0, 1))
    cv.capsule(bx + f * h * .4, cy - h * .07, x + f * w * .45, cy - h * .07, max(.3, U(cv) * .3), lighter(c, .5), alpha=.7)


def draw_bell(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    ring(cv, x, y - h * .9, w * .1, h * .08, lw(cv, h * .03), scale(c, .8), n=12, L=L)
    # rule: bell profile: dome, straight waist, strong flare to a wide lip; the clapper peeks below
    pts = [(y - h * .84, w * .14), (y - h * .82, w * .22), (y - h * .76, w * .28), (y - h * .6, w * .3), (y - h * .42, w * .33),
           (y - h * .3, w * .38), (y - h * .22, w * .46), (y - h * .17, w * .5)]
    lit_ellipse(cv, L, x, y - h * .1, w * .09, w * .09, scale(c, .6))
    lathe(cv, L, x, pts, c)
    cv.ellipse(x, y - h * .82, w * .14, h * .03, cyl_shade(L, c, x, w * .3))
    cv.ellipse(x, y - h * .17, w * .5, h * .06, cyl_shade(L, scale(c, .9), x, w * .5))
    cv.ellipse(x, y - h * .16, w * .42, h * .04, scale(c, .35))
    cv.poly(quad(x - w * .35, y - h * .3, x + w * .35, y - h * .26), cyl_shade(L, scale(c, .8), x, w * .38))
    hx = x - w * .15 if L.d[0] >= 0 else x + w * .15
    cv.capsule(hx, y - h * .7, hx - (x - hx) * .3, y - h * .3, lw(cv, w * .03), (255, 250, 230), alpha=.55)


def draw_globe(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    ocean = color_of(inst, (50, 110, 200))
    R = min(w * .42, h * .34)
    cy = y - h * .62
    tilt = .4
    stand = (60, 45, 35)
    # base + pillar
    lathe(cv, L, x, [(y - h * .1, w * .1), (y - h * .05, w * .3), (y, w * .34)], stand)
    lit_capsule(cv, L, x, y - h * .08, x, cy + R * .9, lw(cv, w * .04), stand)
    land = (100, 170, 80) if inst.color not in ("green",) else (225, 200, 130)
    co, si = math.cos(tilt), math.sin(tilt)

    def pat(px, py, base):
        dx, dy = (px - x) / R, (py - cy) / R
        rx_, ry_ = dx * co + dy * si, -dx * si + dy * co
        r2 = rx_ * rx_ + ry_ * ry_
        if r2 >= 1:
            return base
        z = math.sqrt(1 - r2)
        lon = math.atan2(rx_, z)
        lat = math.asin(max(-1, min(1, ry_)))
        # rule: continents from smooth noise in longitude/latitude, so they curve with the sphere
        v = fbm(lon * 2.2 + 3, lat * 2.6 + 1, 11)
        if abs(lat) > 1.25:
            return (240, 245, 250)
        return land if v > .55 else base
    lit_ellipse(cv, L, x, cy, R, R, ocean, pattern=pat)
    # meridian half ring (rule: the brass arc + axis pins say "desk globe", not "ball")
    arc = rot_pts(arc_pts(x, cy, R * 1.12, R * 1.12, -math.pi / 2, math.pi / 2, 14), x, cy, tilt)
    if L.d[0] < 0:
        arc = rot_pts(arc_pts(x, cy, R * 1.12, R * 1.12, math.pi / 2, math.pi * 1.5, 14), x, cy, tilt)
    chain(cv, arc, lw(cv, R * .07), BRASS, L)
    for s in (-1, 1):
        px, py = rot_pts([(x, cy + s * R * 1.12)], x, cy, tilt)[0]
        cv.ellipse(px, py, lw(cv, R * .07), lw(cv, R * .07), BRASS)


def draw_camera(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst, (40, 40, 46))
    u = U(cv)
    bt = y - h * .74
    # prism hump + shutter button
    cv.poly([(x - w * .17, bt + h * .02), (x + w * .17, bt + h * .02), (x + w * .11, y - h * .98), (x - w * .11, y - h * .98)],
            L.shade(c, 0, -.3, .95))
    cv.poly(quad(x + w * .22, bt - h * .07, x + w * .34, bt + h * .01), L.shade(SILVER, 0, -.5, .9))
    # body
    cv.poly(rrect(x - w * .48, bt, x + w * .48, y, h * .12), lambda px, py: L.shade(c, 0, -.2 + .4 * (py - bt) / (y - bt), 1))
    # rule: textured grip band + silver top plate
    cv.poly(quad(x - w * .48, bt + h * .05, x + w * .48, bt + h * .15), L.shade(lighter(c, .25) if sum(c) < 200 else scale(c, .75), 0, -.3, 1))
    cv.poly(rrect(x - w * .48, bt + h * .15, x - w * .32, y - h * .03, h * .05), L.shade(scale(c, .7), 0, 0, 1))
    # rule: one big lens with nested rings and a coloured glass glint = camera
    lx, ly = x + w * .02, y - h * .4
    R = h * .38
    lit_ellipse(cv, L, lx, ly, R, R, (70, 70, 76))
    cv.ellipse(lx, ly, R * .82, R * .82, (25, 25, 30))
    cv.ellipse(lx, ly, R * .6, R * .6, lambda px, py: mix((70, 60, 140), (30, 120, 160), (px - lx + R) / (2 * R)))
    cv.ellipse(lx, ly, R * .3, R * .3, (15, 15, 22))
    cv.ellipse(lx - R * .25, ly - R * .25, R * .16, R * .12, (255, 255, 255), alpha=.75)
    ring(cv, lx, ly, R * .92, R * .92, lw(cv, R * .05, .4), SILVER, n=18)
    # flash window
    cv.poly(quad(x + w * .28, bt + h * .2, x + w * .42, bt + h * .32), (235, 235, 225))


# ---------------------------------------------------------------- weapons, prizes
def draw_sword(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst, GOLD)
    blade = SILVER if inst.color is None else mix(SILVER, c, .35)
    grip = (90, 50, 30) if inst.color is None else scale(c, .75)
    bw = w * .14
    gy = y - h * .7
    # rule: blade points DOWN into the ground (sword stuck in the earth): hilt on top reads instantly
    cv.poly([(x - bw, gy), (x + bw, gy), (x + bw, y - h * .1), (x, y), (x - bw, y - h * .1)],
            lambda px, py: L.shade(blade, -.8 if px < x else .8, 0, .6))
    cv.capsule(x, gy + h * .02, x, y - h * .14, max(.3, U(cv) * .35), scale(blade, .7))
    if getattr(inst, "grip", None) is None:   # wave 20 (contact): a sword held in the fist has no earth mark at its point
        cv.ellipse(x, y, bw * 2.2, h * .02, (95, 80, 60), alpha=.6)
    # crossguard, grip wrapping, pommel
    lit_capsule(cv, L, x - w * .46, gy - h * .01, x + w * .46, gy - h * .01, lw(cv, h * .025), c)
    lit_capsule(cv, L, x, gy - h * .03, x, y - h * .92, lw(cv, w * .09), grip)
    for k in range(4):
        yy = gy - h * .05 - k * h * .045
        cv.capsule(x - w * .08, yy, x + w * .08, yy - h * .015, max(.3, U(cv) * .3), scale(grip, .65))
    lit_ellipse(cv, L, x, y - h * .955, w * .16, w * .16, c)


def draw_shield(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    rim = (225, 190, 70) if inst.color not in ("yellow", "gold", "orange") else (200, 205, 215)
    charge = (240, 240, 235) if inst.color not in ("white", "silver") else (200, 40, 45)

    def outline(k):
        hw, top, bot = w * .5 * k, y - h + h * (1 - k) * .5, y - h * (1 - k) * .3
        pts = [(x - hw, top), (x, top + h * .04 * k), (x + hw, top)]
        # rule: heater shape: straight sides, then two curves meeting in a point at the bottom
        for i in range(1, 11):
            t = i / 10
            pts.append((x + hw * math.cos(t * math.pi / 2) ** .7, top + (bot - top) * (.35 + .65 * math.sin(t * math.pi / 2))))
        for i in range(10, 0, -1):
            t = i / 10
            pts.append((x - hw * math.cos(t * math.pi / 2) ** .7, top + (bot - top) * (.35 + .65 * math.sin(t * math.pi / 2))))
        return pts
    cv.poly(outline(1.0), cyl_shade(L, rim, x, w * .5))
    cv.poly(outline(.86), cyl_shade(L, c, x, w * .5))
    # cross charge
    cw = w * .08
    cv.poly(quad(x - cw, y - h * .86, x + cw, y - h * .2), cyl_shade(L, charge, x, w * .5))
    cv.poly(quad(x - w * .34, y - h * .66, x + w * .34, y - h * .66 + cw * 2), cyl_shade(L, charge, x, w * .5))
    hx = x - w * .22 if L.d[0] >= 0 else x + w * .22
    cv.ellipse(hx, y - h * .7, w * .08, h * .14, (255, 255, 255), alpha=.25)


def draw_trophy(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    side = 1 if L.d[0] >= 0 else -1

    def metal(cx, rx, k=1.0):
        # rule: polished metal = a banded reflection ramp across the form (dark edge, base, bright streak toward the
        # light, mid, dark edge) instead of matte diffuse shading - that is what reads as gold/silver
        stops = [(-1.0, scale(c, .45)), (-.55, scale(c, .85)), (-.15, c), (.3 * side, lighter(c, .65)), (.45 * side, lighter(c, .3)),
                 (.75, scale(c, .7)), (1.0, scale(c, .4))]
        stops.sort()

        def f(px, py):
            u = max(-1.0, min(1.0, (px - cx) / (rx or 1)))
            for (u0, c0), (u1, c1) in zip(stops, stops[1:]):
                if u <= u1:
                    return scale(mix(c0, c1, (u - u0) / max(1e-6, u1 - u0)), k)
            return scale(stops[-1][1], k)
        return f
    cv.ellipse(x + w * .04, y - h * .01, w * .4, h * .04, (0, 0, 0), alpha=.25)
    # handles: big ear loops either side (rule: two-handled cup on a stem + plinth = trophy)
    for s_ in (-1, 1):
        chain(cv, [(x + s_ * w * .3, y - h * .9), (x + s_ * w * .45, y - h * .88), (x + s_ * w * .48, y - h * .74),
                   (x + s_ * w * .38, y - h * .62), (x + s_ * w * .2, y - h * .56)], lw(cv, w * .045), c, L)
    prof = [(y - h, w * .36), (y - h * .85, w * .34), (y - h * .7, w * .29), (y - h * .58, w * .19), (y - h * .5, w * .07),
            (y - h * .4, w * .05), (y - h * .34, w * .08), (y - h * .3, w * .05), (y - h * .25, w * .16), (y - h * .22, w * .18)]
    left = [(x - r, yy) for yy, r in prof]
    right = [(x + r, yy) for yy, r in reversed(prof)]
    cv.poly(left + right, metal(x, w * .36))
    cv.ellipse(x, y - h, w * .36, h * .045, lighter(c, .3))
    cv.ellipse(x, y - h + h * .008, w * .32, h * .032, scale(c, .45))
    # embossed star on the cup
    sx, sy, R = x, y - h * .8, w * .09
    star = [(sx + math.cos(-math.pi / 2 + k * math.pi / 5) * (R if k % 2 == 0 else R * .45),
             sy + math.sin(-math.pi / 2 + k * math.pi / 5) * (R if k % 2 == 0 else R * .45)) for k in range(10)]
    cv.poly([(px + side * R * .12, py + R * .12) for px, py in star], scale(c, .55))
    cv.poly(star, lighter(c, .45))
    # plinth: dark polished wood with a lit top edge and a brass plate
    base = (55, 40, 32)
    cv.poly(quad(x - w * .3, y - h * .22, x + w * .3, y), cyl_shade(L, base, x, w * .3))
    cv.poly(quad(x - w * .3, y - h * .22, x + w * .3, y - h * .205), lighter(base, .35))
    cv.poly(quad(x - w * .34, y - h * .05, x + w * .34, y), cyl_shade(L, scale(base, .8), x, w * .34))
    cv.poly(quad(x - w * .14, y - h * .17, x + w * .14, y - h * .09), metal(x, w * .14))
    hx = x - w * .16 * side
    cv.ellipse(x + side * w * .1, y - h * .82, w * .03, h * .06, (255, 252, 230), alpha=.85)


# ---------------------------------------------------------------- kitchen
def draw_teapot(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    f = facing(inst)
    rx, ry = w * .3, h * .36
    cy = y - h * .4
    # spout: S-curve rising from the low body to a tip above the shoulder (rule: spout + handle + lid = teapot)
    sp = [(x + f * rx * .7, cy + ry * .3), (x + f * rx * 1.15, cy + ry * .05), (x + f * rx * 1.35, cy - ry * .45),
          (x + f * rx * 1.6, cy - ry * .95)]
    for i, (a, b) in enumerate(zip(sp, sp[1:])):
        lit_capsule(cv, L, a[0], a[1], b[0], b[1], h * (.1 - .025 * i), c)
    # handle loop
    chain(cv, [(x - f * rx * .8, cy - ry * .55), (x - f * rx * 1.3, cy - ry * .6), (x - f * rx * 1.55, cy - ry * .1),
               (x - f * rx * 1.35, cy + ry * .4), (x - f * rx * .85, cy + ry * .55)], lw(cv, h * .06), c, L)
    cv.ellipse(x, y - h * .03, rx * .6, h * .04, L.shade(scale(c, .7), 0, 0, 1))
    lit_ellipse(cv, L, x, cy, rx, ry, c)
    # lid + knob
    cv.ellipse(x, cy - ry * .85, rx * .55, h * .05, L.shade(scale(c, .75), 0, -1, .6))
    lit_ellipse(cv, L, x, cy - ry * .95, rx * .45, h * .1, c)
    lit_ellipse(cv, L, x, y - h * .9, rx * .14, h * .07, c)
    if inst.color is None:
        # rule: default white porcelain gets a blue band so it reads against pale tables
        band = arc_pts(x, cy - ry * .05, rx * .99, ry * .3, 0, math.pi, 12) + list(reversed(arc_pts(x, cy - ry * .2, rx * .97, ry * .3, 0, math.pi, 12)))
        cv.poly(band, L.shade((60, 100, 190), 0, 0, 1))


def draw_kettle(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    f = facing(inst)
    # spout angled up from the low side
    lit_capsule(cv, L, x + f * w * .28, y - h * .2, x + f * w * .47, y - h * .5, h * .07, c)
    lit_capsule(cv, L, x + f * w * .4, y - h * .4, x + f * w * .48, y - h * .53, h * .045, scale(c, .8))
    # rule: dome body wide at the base + tall arched handle over the top = kettle (teapot handles sit at the side)
    pts = [(y - h * .58, w * .14), (y - h * .55, w * .24), (y - h * .48, w * .32), (y - h * .35, w * .38), (y - h * .15, w * .42),
           (y - h * .04, w * .42), (y, w * .4)]
    lathe(cv, L, x, pts, c)
    cv.ellipse(x, y - h * .02, w * .4, h * .04, cyl_shade(L, scale(c, .8), x, w * .4))
    cv.ellipse(x, y - h * .58, w * .14, h * .03, L.shade(lighter(c, .2), 0, -1, .6))
    lit_ellipse(cv, L, x, y - h * .63, w * .06, h * .05, INK)
    hd = (35, 33, 36)
    for s in (-1, 1):
        lit_capsule(cv, L, x + s * w * .2, y - h * .52, x + s * w * .22, y - h * .72, lw(cv, h * .03), SILVER)
    chain(cv, arc_pts(x, y - h * .72, w * .24, h * .24, math.pi, 2 * math.pi, 12), lw(cv, h * .055), hd, L)
    hx = x - w * .22 if L.d[0] >= 0 else x + w * .22
    cv.capsule(hx, y - h * .4, hx * .9 + x * .1, y - h * .12, lw(cv, w * .03), (255, 255, 255), alpha=.55)


def draw_frying_pan(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst, (45, 45, 50))
    f = facing(inst)
    px = x - f * w * .2
    rx, ry = w * .3, h * .38
    cy = y - h * .55
    # long handle out to the side (rule: round pan + long straight handle = frying pan)
    lit_capsule(cv, L, px + f * rx * .9, cy, x + f * w * .48, cy - h * .2, lw(cv, h * .08), (35, 32, 30) if inst.color is None else scale(c, .8))
    cv.ellipse(px, cy + h * .12, rx, ry, L.shade(scale(c, .7), 0, .5, .7))
    cv.poly(quad(px - rx, cy, px + rx, cy + h * .12), cyl_shade(L, c, px, rx))
    cv.ellipse(px, cy, rx, ry, L.shade(lighter(c, .25), 0, -1, .6))
    inner = scale(c, .55) if inst.color else (55, 55, 60)
    cv.ellipse(px, cy + ry * .04, rx * .88, ry * .86, lambda qx, qy: mix(lighter(inner, .15), inner, (qx - px + rx) / (2 * rx)))
    # fried egg
    cv.ellipse(px - rx * .1, cy, rx * .45, ry * .4, (250, 250, 245))
    cv.ellipse(px + rx * .15, cy + ry * .1, rx * .3, ry * .3, (250, 250, 245))
    lit_ellipse(cv, L, px - rx * .05, cy - ry * .02, rx * .17, ry * .2, (250, 180, 30))


def draw_plate(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    rx, ry = w * .49, h * .44
    cy = y - h * .5
    cv.ellipse(x, cy + h * .08, rx, ry, scale(c, .65))
    cv.ellipse(x, cy, rx, ry, L.shade(c, 0, -1, .7))
    # rule: a recessed inner well inside a broad flat rim = plate, not a disc
    cv.ellipse(x, cy + ry * .05, rx * .66, ry * .62, L.shade(scale(c, .86), 0, .3, .9))
    cv.ellipse(x, cy + ry * .1, rx * .6, ry * .54, L.shade(c, 0, -1, .9))
    if inst.color is None:
        ring(cv, x, cy, rx * .86, ry * .84, lw(cv, h * .025, .4), (70, 110, 190), n=24)
    cv.ellipse(x - rx * .4, cy - ry * .45, rx * .2, ry * .1, (255, 255, 255), alpha=.5)


def draw_chopsticks(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    f = facing(inst)
    P = lambda u_, v: (x + f * u_ * w, y - v * h)
    # rule: two long, THIN sticks (about 30x longer than thick) lying side by side and converging toward fine tips,
    # their square back ends resting on a small ceramic rest, with gold lacquer bands near the back. Thick tapered
    # sticks read as a baseball bat
    rx_, ry_ = P(-.3, .32)
    cv.ellipse(rx_, y - h * .04, w * .05, h * .1, (0, 0, 0), alpha=.2)
    cv.poly(rrect(rx_ - w * .045, ry_ - h * .05, rx_ + w * .045, y - h * .02, h * .12), L.shade((236, 236, 230), 0, -.4, .9))
    cv.ellipse(rx_, ry_ - h * .02, w * .025, h * .06, (90, 120, 170))
    for (u0, v0), (u1, v1) in (((-.48, .62), (.48, .38)), ((-.46, .44), (.48, .16))):   # rule: tips converge (pinch)
        ax, ay = P(u0, v0)
        bx, by = P(u1, v1)
        cv.capsule(ax, ay + h * .22, bx, by + h * .12, lw(cv, h * .04, .5), (0, 0, 0), alpha=.18)    # cast shadow
        n = 8
        for k in range(n):
            t0, t1 = k / n, (k + 1) / n
            r = h * (.075 - .05 * t0)
            p0 = (ax + (bx - ax) * t0, ay + (by - ay) * t0)
            p1 = (ax + (bx - ax) * t1, ay + (by - ay) * t1)
            lit_capsule(cv, L, p0[0], p0[1], p1[0], p1[1], lw(cv, r, .5), c)
        for t in (.12, .2):
            px, py = ax + (bx - ax) * t, ay + (by - ay) * t
            cv.capsule(px - f * w * .006, py - h * .07, px + f * w * .006, py + h * .07, lw(cv, w * .005, .5), (230, 190, 70))



def draw_lightbulb(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    tint = color_of(inst, (255, 244, 190))
    R = w * .48
    cy = y - h + R
    lit = night(ctx) or inst.color is None
    if lit:
        glow(cv, x, cy, R * (3.0 if night(ctx) else 1.9), (255, 230, 140), 1.4 if night(ctx) else .9)
    # screw base with threads (rule: grey threaded base under a round glass = light bulb)
    bt, bb = y - h * .33, y - h * .07
    cv.poly(quad(x - R * .45, bt, x + R * .45, bb), cyl_shade(L, SILVER, x, R * .45))
    for k in range(4):
        yy = bt + (bb - bt) * (k + .5) / 4
        cv.capsule(x - R * .46, yy + h * .015, x + R * .46, yy - h * .015, lw(cv, h * .012, .4), (120, 125, 132))
    cv.poly([(x - R * .3, bb), (x + R * .3, bb), (x + R * .12, y), (x - R * .12, y)], (50, 50, 55))
    # glass: round top + neck
    glass = [(x - R * .45, bt)] + arc_pts(x, cy, R, R, math.pi * .72, math.pi * 2.28, 20) + [(x + R * .45, bt)]
    gl = mix(tint, (255, 255, 240), .3) if lit else tint
    cv.poly(glass, lambda px, py: mix(lighter(gl, .5), gl, min(1, math.hypot(px - x + R * .3, py - cy + R * .3) / (R * 1.4))))
    # filament
    fc = (255, 160, 40) if lit else (120, 90, 60)
    cv.capsule(x - R * .2, bt, x - R * .2, cy, lw(cv, R * .03, .35), (130, 120, 110))
    cv.capsule(x + R * .2, bt, x + R * .2, cy, lw(cv, R * .03, .35), (130, 120, 110))
    chain(cv, [(x - R * .2, cy), (x - R * .1, cy - R * .2), (x, cy), (x + R * .1, cy - R * .2), (x + R * .2, cy)], lw(cv, R * .05, .45), fc)
    cv.ellipse(x - R * .45, cy - R * .4, R * .15, R * .25, (255, 255, 255), rot=.5, alpha=.6)


# ---------------------------------------------------------------- registration
concept("lamp", height=.55, aspect=.62, row="front", setting="table", on_top=1.0, default_color=(205, 150, 90),
        synonyms=["table lamp", "desk lamp", "bedside lamp", "reading lamp", "lampshade", "lamp shade"])(draw_lamp)
concept("floor lamp", height=1.6, aspect=.34, row="front", setting="room", on_top=1.0, default_color=(110, 90, 70),
        synonyms=["standing lamp", "standard lamp", "floorlamp"])(draw_floor_lamp)
concept("candle", height=.16, aspect=.42, row="front", setting="table", on_top=1.0, default_color=(245, 238, 222),
        synonyms=["candlestick", "pillar candle", "wax candle", "lit candle", "taper candle"],
        plurals={"candlestick": "candlesticks"})(draw_candle)
concept("lantern", height=.35, aspect=.62, row="front", setting="table", on_top=1.0, default_color=(55, 55, 60),
        synonyms=["oil lantern", "oil lamp", "camping lantern", "hurricane lamp", "storm lantern", "paraffin lamp"])(draw_lantern)
concept("fireplace", height=1.3, aspect=1.3, row="front", setting="room", on_top=1.0, default_color=(165, 78, 58),
        synonyms=["fire place", "hearth", "chimney piece", "open fire", "log fire", "fireside"])(draw_fireplace)
concept("guitar", height=1.0, aspect=.38, row="front", setting="room", on_top=1.0, default_color=(210, 140, 62),
        synonyms=["acoustic guitar", "classical guitar", "electric guitar", "bass guitar", "ukulele"])(draw_guitar)
concept("violin", height=.3, aspect=1.5, row="front", setting="table", on_top=1.0, default_color=(165, 72, 30),
        synonyms=["fiddle", "viola"])(draw_violin)
concept("drum", height=.4, aspect=1.15, row="front", setting="room", on_top=.72, default_color=(200, 40, 45),
        synonyms=["snare drum", "bass drum", "marching drum", "tom drum", "tambour"])(draw_drum)
concept("piano", height=1.3, aspect=1.25, row="front", setting="room", on_top=1.0, default_color=(30, 28, 32),
        synonyms=["upright piano", "keyboard piano", "pianoforte"])(draw_piano)
concept("grand piano", height=1.0, aspect=1.55, row="front", setting="room", on_top=.55, default_color=(30, 28, 32),
        synonyms=["baby grand", "concert grand", "baby grand piano", "concert piano"])(draw_grand_piano)
concept("mirror", height=1.7, aspect=.5, row="front", setting="room", on_top=1.0, default_color=(190, 150, 75),
        synonyms=["standing mirror", "full length mirror", "cheval mirror", "looking glass", "wall mirror", "vanity mirror"])(draw_mirror)
concept("door", height=2.1, aspect=.5, row="front", setting="room", on_top=1.0, default_color=(150, 95, 55),
        synonyms=["front door", "wooden door", "doorway", "entrance door", "house door"])(draw_door)
concept("basket", height=.35, aspect=1.15, row="front", setting="table", on_top=.45, default_color=(200, 145, 75),
        synonyms=["wicker basket", "picnic basket", "straw basket", "woven basket", "hamper", "fruit basket"])(draw_basket)
concept("box", height=.4, aspect=1.25, row="front", setting="room", on_top=1.0, default_color=(196, 150, 100),
        synonyms=["cardboard box", "carton", "shipping box", "moving box", "package", "parcel"],
        plurals={"box": "boxes", "cardboard box": "cardboard boxes", "shipping box": "shipping boxes", "moving box": "moving boxes"})(draw_box)
concept("gift", height=.3, aspect=.95, row="front", setting="table", on_top=.74, default_color=(210, 40, 52),
        synonyms=["present", "gift box", "wrapped gift", "wrapped present", "birthday present", "christmas present"],
        plurals={"gift box": "gift boxes"})(draw_gift)
concept("balloon", height=1.2, aspect=.55, row="sky", setting="sky", flying=True, default_color=(225, 35, 45),
        synonyms=["party balloon", "helium balloon", "toy balloon"])(draw_balloon)
concept("hat", height=.25, aspect=1.3, row="front", setting="table", on_top=1.0, default_color=(34, 32, 38),
        synonyms=["top hat", "cowboy hat", "stetson", "sun hat", "sunhat", "straw hat", "beach hat", "witch hat",
                  "wizard hat", "fedora", "trilby", "panama hat", "bowler hat", "derby hat", "baseball cap", "baseball hat",
                  "ball cap", "cap", "beret"])(draw_hat)
concept("shoe", height=.12, aspect=2.4, row="front", setting="room", on_top=1.0, default_color=(50, 100, 195),
        synonyms=["sneaker", "running shoe", "tennis shoe", "gym shoe", "dress shoe", "loafer", "oxford shoe"])(draw_shoe)
concept("boot", height=.3, aspect=.95, row="front", setting="room", on_top=1.0, default_color=(120, 74, 40),
        synonyms=["cowboy boot", "rain boot", "hiking boot", "wellington", "welly", "wellington boot", "ankle boot", "work boot"],
        implied_colors={"rain boot": "yellow"}, plurals={"welly": "wellies"})(draw_boot)
concept("sunglasses", height=.06, aspect=2.4, row="front", setting="table", on_top=1.0, default_color=(30, 28, 32),
        synonyms=["sun glasses", "shades", "eyeglasses", "spectacles", "reading glasses", "pair of glasses",
                  "pair of sunglasses"])(draw_sunglasses)
concept("crown", height=.2, aspect=1.15, row="front", setting="table", on_top=1.0, default_color=GOLD,
        synonyms=["royal crown", "king crown", "queen crown", "golden crown", "gold crown"])(draw_crown)
concept("key", height=.04, aspect=2.6, row="front", setting="table", on_top=1.0, default_color=(205, 168, 62),
        synonyms=["door key", "house key", "skeleton key", "old key", "brass key", "golden key"])(draw_key)
concept("bell", height=.22, aspect=.95, row="front", setting="table", on_top=1.0, default_color=(226, 180, 52),
        synonyms=["handbell", "hand bell", "church bell", "jingle bell", "christmas bell", "school bell"],
        plurals={"bell": "bells"})(draw_bell)
concept("globe", height=.42, aspect=.75, row="front", setting="table", on_top=1.0, default_color=(50, 110, 200),
        synonyms=["world globe", "desk globe", "terrestrial globe", "earth globe"])(draw_globe)
concept("camera", height=.1, aspect=1.45, row="front", setting="table", on_top=1.0, default_color=(40, 40, 46),
        synonyms=["dslr", "photo camera", "digital camera", "slr camera", "film camera", "dslr camera", "mirrorless camera"])(draw_camera)
concept("headphones", height=.2, aspect=1.0, row="front", setting="table", on_top=1.0, default_color=(45, 45, 52),
        synonyms=["headphone", "headset", "earphones", "over ear headphones", "pair of headphones"])(draw_headphones)
concept("watch", height=.1, aspect=.5, row="front", setting="table", on_top=1.0, default_color=(120, 72, 40),
        synonyms=["wristwatch", "wrist watch", "smartwatch", "pocket watch"],
        plurals={"watch": "watches", "wristwatch": "wristwatches", "wrist watch": "wrist watches"})(draw_watch)
concept("treasure chest", height=.55, aspect=1.3, row="front", setting="room", on_top=.5, default_color=(130, 80, 42),
        synonyms=["chest", "treasure box", "pirate chest", "treasure", "wooden chest"],
        plurals={"chest": "chests", "treasure chest": "treasure chests"})(draw_chest)
concept("barrel", height=.9, aspect=.68, row="front", setting="room", on_top=1.0, default_color=(155, 98, 52),
        synonyms=["wooden barrel", "keg", "cask", "wine barrel", "beer barrel", "oak barrel"])(draw_barrel)
concept("ladder", height=1.8, aspect=.45, row="front", setting="room", on_top=1.0, default_color=(196, 146, 80),
        synonyms=["stepladder", "step ladder", "wooden ladder", "a frame ladder"])(draw_ladder)
concept("bucket", height=.3, aspect=1.0, row="front", setting="field", on_top=1.0, default_color=(172, 180, 190),
        synonyms=["pail", "metal bucket", "water bucket", "tin bucket"])(draw_bucket)
concept("sword", height=1.2, aspect=.3, row="front", setting="field", on_top=1.0, default_color=GOLD,
        synonyms=["longsword", "broadsword", "blade", "katana", "sabre", "saber", "rapier", "excalibur"])(draw_sword)
concept("shield", height=.8, aspect=.8, row="front", setting="field", on_top=1.0, default_color=(40, 80, 175),
        synonyms=["knight shield", "medieval shield", "knights shield", "coat of arms"])(draw_shield)
concept("trophy", height=.35, aspect=.85, row="front", setting="table", on_top=1.0, default_color=(230, 185, 50),
        synonyms=["trophy cup", "gold cup", "golden cup", "winners cup", "championship cup", "award cup"],
        plurals={"trophy": "trophies"})(draw_trophy)
concept("teapot", height=.2, aspect=1.45, row="front", setting="table", on_top=1.0, default_color=(240, 238, 232),
        synonyms=["tea pot", "teakettle pot", "china teapot"])(draw_teapot)
concept("kettle", height=.25, aspect=1.15, row="front", setting="table", on_top=1.0, default_color=(200, 205, 212),
        synonyms=["tea kettle", "teakettle", "stovetop kettle", "whistling kettle", "electric kettle"])(draw_kettle)
concept("frying pan", height=.08, aspect=2.3, row="front", setting="table", on_top=.6, default_color=(45, 45, 50),
        synonyms=["pan", "skillet", "frypan", "fry pan", "saute pan", "cast iron pan", "cast iron skillet"])(draw_frying_pan)
concept("plate", height=.07, aspect=2.6, row="front", setting="table", on_top=.5, default_color=(244, 244, 240),
        synonyms=["dinner plate", "dish plate", "side plate", "empty plate", "ceramic plate"])(draw_plate)
concept("chopsticks", height=.05, aspect=4.4, row="front", setting="table", on_top=1.0, default_color=(185, 45, 40),
        synonyms=["chopstick", "pair of chopsticks"])(draw_chopsticks)
concept("lightbulb", height=.12, aspect=.62, row="front", setting="table", on_top=1.0, default_color=(255, 244, 190),
        synonyms=["light bulb", "bulb", "lamp bulb", "edison bulb", "incandescent bulb", "electric bulb"])(draw_lightbulb)
