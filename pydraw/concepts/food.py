"""Tabletop things: tableware, cutlery, fruit, vegetables, dishes, vase, potted plant.
Everything is seen slightly from above (3/4 view), so round things show an elliptical top and
flat things (pizza, cutlery) are drawn lying on the table as foreshortened shapes."""
from ..kit import *

SILVER = (196, 202, 212)
GLASS = (205, 228, 238)


def cyl_shade(L, base, cx, rx, k=1.0):
    """Colour function for an upright cylinder's side: the normal turns with x."""
    def f(px, py):
        u = max(-1.0, min(1.0, (px - cx) / rx))
        return L.shade(scale(base, k), u, 0, math.sqrt(max(0.0, 1 - u * u)))
    return f


def cylinder(cv, L, cx, top, bot, rx, ry, base, top_col=None):
    """Upright cylinder seen from above: side band + bottom ellipse + top ellipse."""
    side = cyl_shade(L, base, cx, rx)
    cv.ellipse(cx, bot, rx, ry, side)
    cv.poly([(cx - rx, top), (cx + rx, top), (cx + rx, bot), (cx - rx, bot)], side)
    cv.ellipse(cx, top, rx, ry, top_col or L.shade(lighter(base, .15), 0, -.6, .8))


def profile(cv, L, cx, pts, base, k=1.0):
    """Lathe body: pts = [(y, half_width), ...] top to bottom; drawn as one lit polygon."""
    left = [(cx - w, y) for y, w in pts]
    right = [(cx + w, y) for y, w in reversed(pts)]
    rmax = max(w for _, w in pts)
    cv.poly(left + right, cyl_shade(L, base, cx, rmax, k))


def flat_shape(cv, ctx, inst, pts_local, ang, squash, color, outline=None, ow=1.0):
    """Shape lying on the table: local pts (x along length), rotated by ang, then y squashed (perspective)."""
    cx, cy = inst.x, inst.y - inst.h / 2
    co, si = math.cos(ang), math.sin(ang)
    out = [(cx + x * co - y * si, cy + (x * si + y * co) * squash) for x, y in pts_local]
    cv.poly(out, color)
    return out


# ---------------------------------------------------------------- tableware
def draw_cup(cv, ctx, inst):
    L, h, x, y = ctx.L, inst.h, inst.x, inst.y
    c = color_of(inst)
    f = -1 if inst.facing == "left" else 1
    bw = h * .5                      # body half width
    ry = bw * .32
    bx = x - f * h * .1             # rule: body sits off-centre so the handle fits inside the box
    top, bot = y - h + ry, y - ry * .7
    # rule: saucer under the cup anchors it on the table and says "cup", not "jar"
    cv.ellipse(bx, y - ry * .55, bw * 1.45, ry * 1.1, L.shade(lighter(c, .55), 0, -.7, .7))
    cv.ellipse(bx, y - ry * .7, bw * 1.0, ry * .7, L.shade(lighter(c, .4), 0, .3, .9))
    # handle: thick C ring drawn as capsules (rule: chunky so it survives 128 px)
    hx = bx + f * bw
    hr = h * .055
    pts = [(hx - f * hr, top + h * .14), (hx + f * h * .16, top + h * .16), (hx + f * h * .22, top + h * .32),
           (hx + f * h * .14, top + h * .5), (hx - f * hr, top + h * .52)]
    for a, b in zip(pts, pts[1:]):
        lit_capsule(cv, L, a[0], a[1], b[0], b[1], hr, c)
    # body tapers slightly to the base
    side = cyl_shade(L, c, bx, bw)
    cv.ellipse(bx, bot, bw * .86, ry * .9, side)
    cv.poly([(bx - bw, top), (bx + bw, top), (bx + bw * .86, bot), (bx - bw * .86, bot)], side)
    # rim + coffee inside (rule: dark drink inside makes the opening read)
    cv.ellipse(bx, top, bw, ry, L.shade(lighter(c, .3), 0, -.5, .85))
    cv.ellipse(bx, top + ry * .12, bw * .84, ry * .72, (92, 55, 32))
    cv.ellipse(bx - bw * .2, top + ry * .05, bw * .3, ry * .22, (140, 95, 60), alpha=.6)


def draw_bottle(cv, ctx, inst):
    L, h, x, y = ctx.L, inst.h, inst.x, inst.y
    c = color_of(inst)
    w = h * inst.info["aspect"] / 2
    # rule: lathe silhouette (shoulder + long neck) is what makes a bottle a bottle
    pts = [(y - h * .9, w * .3), (y - h * .7, w * .32), (y - h * .6, w * .55), (y - h * .52, w * .9),
           (y - h * .47, w), (y - h * .04, w), (y, w * .9)]
    profile(cv, L, x, pts, c)
    cv.ellipse(x, y - h * .02, w * .95, w * .25, cyl_shade(L, c, x, w))
    # label band in a contrasting light colour
    lab = (238, 230, 205) if sum(c) < 560 else (60, 70, 110)
    cv.poly([(x - w, y - h * .38), (x + w, y - h * .38), (x + w, y - h * .14), (x - w, y - h * .14)], cyl_shade(L, lab, x, w))
    cv.poly([(x - w, y - h * .33), (x + w, y - h * .33), (x + w, y - h * .3), (x - w, y - h * .3)], cyl_shade(L, scale(c, .8), x, w))
    # cap
    cap = (200, 40, 40) if inst.color != "red" else (230, 200, 60)
    cv.poly([(x - w * .38, y - h), (x + w * .38, y - h), (x + w * .38, y - h * .88), (x - w * .38, y - h * .88)], cyl_shade(L, cap, x, w * .38))
    # rule: vertical glint stripe on the lit side sells glass
    gx = x + (w * .5 if L.d[0] > 0 else -w * .5)
    cv.capsule(gx, y - h * .44, gx, y - h * .08, max(.6, w * .12), (255, 255, 255), alpha=.45)
    cv.capsule(gx * .5 + x * .5, y - h * .84, gx * .5 + x * .5, y - h * .66, max(.5, w * .07), (255, 255, 255), alpha=.4)


def draw_wine_glass(cv, ctx, inst):
    L, h, x, y = ctx.L, inst.h, inst.x, inst.y
    coloured = inst.color is not None
    tint = color_of(inst) if coloured else GLASS
    w = h * inst.info["aspect"] / 2
    # foot + stem
    cv.ellipse(x, y - h * .03, w * .8, h * .045, L.shade(tint, 0, -.6, .8))
    lit_capsule(cv, L, x, y - h * .04, x, y - h * .5, max(.8, h * .03), tint)
    # bowl: tulip shape (rule: rounded bottom, slightly narrower rim)
    top, mid, bot = y - h, y - h * .7, y - h * .47
    bowl = [(x - w * .82, top), (x - w * .95, top + h * .12), (x - w, mid), (x - w * .85, mid + h * .12),
            (x - w * .45, bot), (x + w * .45, bot), (x + w * .85, mid + h * .12), (x + w, mid),
            (x + w * .95, top + h * .12), (x + w * .82, top)]
    # rule: a coloured glass is drawn as solid tinted glass (no wine) so the prompt colour owns the bowl;
    # a plain glass is clear and holds red wine
    cv.poly(bowl, cyl_shade(L, tint, x, w), alpha=.9 if coloured else .5)
    if not coloured:
        wine = (140, 20, 45)
        lvl = mid - h * .02
        wpts = [(x - w * .99, lvl), (x - w * .85, mid + h * .12), (x - w * .45, bot + h * .01),
                (x + w * .45, bot + h * .01), (x + w * .85, mid + h * .12), (x + w * .99, lvl)]
        cv.poly(wpts, cyl_shade(L, wine, x, w))
        cv.ellipse(x, lvl, w * .99, h * .035, L.shade(lighter(wine, .2), 0, -.7, .7))
    # rim ellipse + glints (rule: bright rim + highlight = glass)
    cv.ellipse(x, top, w * .82, h * .04, lighter(tint, .45), alpha=.9)
    cv.ellipse(x, top + h * .005, w * .7, h * .026, scale(tint, .6) if coloured else mix(tint, (90, 100, 110), .3), alpha=.7)
    gx = x + (w * .55 if L.d[0] > 0 else -w * .55)
    cv.capsule(gx, top + h * .08, gx * .9 + x * .1, mid, max(.6, w * .1), (255, 255, 255), alpha=.7)


def draw_bowl(cv, ctx, inst):
    L, h, x, y = ctx.L, inst.h, inst.x, inst.y
    c = color_of(inst)
    w = inst.w / 2
    ry = w * .3
    top = y - h + ry
    # rule: foot ring, then a half-ellipse body below an elliptical rim
    cv.ellipse(x + w * .05, y - h * .02, w * .7, h * .07, (0, 0, 0), alpha=.2)
    cv.ellipse(x, y - h * .07, w * .42, h * .09, L.shade(scale(c, .75), 0, .5, .8))
    body_h = (y - h * .1) - top
    side = cyl_shade(L, c, x, w)
    cv.poly([(x - w, top)] + [(x - w * math.cos(a * math.pi / 16), top + body_h * math.sin(a * math.pi / 16)) for a in range(1, 16)]
            + [(x + w, top)], lambda px, py: scale(side(px, py), 1 - .25 * ((py - top) / body_h) ** 2))
    # rim, then the inside (rule: visible dark interior = "bowl", not "ball"; back wall in shadow, front lit)
    cv.ellipse(x, top, w, ry, L.shade(lighter(c, .35), 0, -.8, .6))
    cv.ellipse(x, top + ry * .06, w * .92, ry * .8,
               lambda px, py: mix(scale(c, .5), scale(c, .85), (py - (top - ry * .8)) / (1.6 * ry)))
    # rule: glazed ceramic: a painted double pin-line following the curve under the rim (an ellipse arc, never a
    # straight band), a soft vertical glaze highlight on the lit side, a bright rim lip and a contact shadow
    band = lighter(c, .6) if sum(c) < 500 else scale(c, .6)
    for k, dy in enumerate((.2, .3)):
        yb = top + body_h * dy
        arc = [(x - w * .985 * math.cos(a * math.pi / 16) * (1 - .04 * dy), yb + ry * .85 * math.sin(a * math.pi / 16)) for a in range(17)]
        for a_, b_ in zip(arc, arc[1:]):
            cv.capsule(a_[0], a_[1], b_[0], b_[1], max(.5, h * (.018 if k == 0 else .01)), band, alpha=.9)
    gx = x + (w * .55 if L.d[0] > 0 else -w * .55)
    cv.ellipse(gx, top + body_h * .55, w * .06, body_h * .22, (255, 255, 255), alpha=.35)
    cv.ellipse(gx, top + body_h * .5, w * .025, body_h * .1, (255, 255, 255), alpha=.6)
    pts = [(x + w * math.cos(a), top + ry * math.sin(a)) for a in [k * math.pi / 16 for k in range(17)]]
    for a_, b_ in zip(pts, pts[1:]):
        cv.capsule(a_[0], a_[1], b_[0], b_[1], max(.5, h * .012), lighter(c, .55), alpha=.8)


def draw_vase(cv, ctx, inst):
    L, h, x, y = ctx.L, inst.h, inst.x, inst.y
    c = color_of(inst)
    w = inst.w / 2
    # rule: lip flare + narrow neck + round belly: the classic vase silhouette
    pts = [(y - h, w * .55), (y - h * .95, w * .42), (y - h * .82, w * .3), (y - h * .7, w * .42),
           (y - h * .55, w * .85), (y - h * .4, w), (y - h * .25, w * .92), (y - h * .1, w * .62), (y, w * .45)]
    profile(cv, L, x, pts, c)
    cv.ellipse(x, y - h, w * .55, w * .14, L.shade(lighter(c, .2), 0, -.7, .7))
    cv.ellipse(x, y - h, w * .4, w * .09, scale(c, .35))
    cv.ellipse(x, y - h * .005, w * .45, w * .1, cyl_shade(L, c, x, w))
    # rule: contrasting band of dots around the belly so it reads as ceramic
    band = (245, 240, 225) if sum(c) < 600 else (40, 70, 150)
    for yy, ww in ((y - h * .47, w * .95), (y - h * .22, w * .88)):
        cv.poly([(x - ww, yy - h * .025), (x + ww, yy - h * .025), (x + ww, yy + h * .025), (x - ww, yy + h * .025)],
                cyl_shade(L, band, x, ww))
    for k in range(-2, 3):
        cv.ellipse(x + k * w * .36, y - h * .345, w * .08, w * .08, L.shade(band, k / 3, 0, .9))
    gx = x + (w * .55 if L.d[0] > 0 else -w * .55)
    cv.capsule(gx, y - h * .5, gx, y - h * .3, max(.6, w * .07), (255, 255, 255), alpha=.4)


# ---------------------------------------------------------------- cutlery
def cutlery(cv, ctx, inst, kind):
    L, h, x, y = ctx.L, inst.h, inst.x, inst.y
    c = color_of(inst) if inst.color else SILVER
    f = -1 if inst.facing == "left" else 1
    sq = .85
    asp = inst.w / inst.h
    # rule: lying on the table on a steep diagonal (head up and away): a long thing fits a compact box,
    # so cutlery stays big in rows ("four forks") and the tines/bowl/blade spread both ways on screen
    ang = math.atan2(1.0, asp * sq)
    co, si = math.cos(ang), math.sin(ang)
    ln = min(inst.w / (co + .2 * si), inst.h / (si * sq + .2 * co * sq))
    cx, cy = x, y - h / 2

    def P(u, v):   # u along length (-.5 handle end .. .5 head end), v across (fraction of length)
        X, Y = u * ln, v * ln
        return (cx + f * (X * co + Y * si), cy + (-X * si + Y * co) * sq)
    body = L.shade(c, 0, -.3, .95)
    dark = scale(c, .55)
    lit = lighter(c, .5)
    hw = .05                         # rule: chunky handle (fraction of length) so it survives pixel art
    # shadow on the table, offset down-right
    off = (h * .05, h * .09)
    def shadow(pts):
        cv.poly([(px + off[0], py + off[1]) for px, py in pts], (40, 28, 20), alpha=.35)
    if kind == "fork":
        shape = [P(-.5, -hw), P(.05, -hw * .55), P(.2, -.1), P(.5, -.1), P(.5, .1), P(.2, .1), P(.05, hw * .55), P(-.5, hw)]
        shadow(shape)
        cv.poly([P(-.5, -hw), P(.05, -hw * .55), P(.05, hw * .55), P(-.5, hw)], body)
        cv.poly([P(.03, -hw * .55), P(.22, -.1), P(.22, .1), P(.03, hw * .55)], body)
        # rule: four fat tines with dark gaps, splayed wide so they read at 128 px
        for k in range(4):
            v = -.0775 + k * .0517
            cv.poly([P(.2, v - .023), P(.5, v - .02), P(.5, v + .02), P(.2, v + .023)], body)
        cv.poly([P(-.46, -hw * .35), P(-.02, -hw * .2), P(-.02, hw * .05), P(-.46, hw * .1)], lit)
    elif kind == "knife":
        handle = (55, 38, 30) if not inst.color else c
        blade = SILVER if not inst.color else lighter(c, .25)
        bl = [P(-.06, -hw * 1.3), P(.32, -hw * 1.6), P(.47, -hw * 1.0), P(.5, -hw * .1), P(.5, hw * .25), P(.3, hw * .9), P(-.06, hw * .9)]
        shadow([P(-.5, -hw * 1.2), P(-.5, hw * 1.2)] + bl[::-1])
        cv.poly([P(-.5, -hw * 1.2), P(-.04, -hw * 1.1), P(-.04, hw * 1.1), P(-.5, hw * 1.2)], L.shade(handle, 0, -.3, .95))
        for u in (-.4, -.25, -.12):   # rivets on the handle
            px, py = P(u, 0)
            cv.ellipse(px, py, max(.6, ln * .014), max(.6, ln * .014), (225, 225, 230))
        # bolster + blade (rule: wide bright blade vs dark handle; curved edge to the point)
        cv.poly([P(-.07, -hw * 1.35), P(-.02, -hw * 1.35), P(-.02, hw * 1.15), P(-.07, hw * 1.15)], dark if inst.color else (120, 125, 135))
        cv.poly(bl, L.shade(blade, 0, -.3, .95))
        cv.poly([P(-.02, -hw * .9), P(.4, -hw * 1.1), P(.46, -hw * .5), P(-.02, -hw * .2)], lighter(blade, .5))
    else:  # spoon
        bx, by = P(.31, 0)
        shadow([P(-.5, -hw), P(.12, -hw * .55), P(.12, hw * .55), P(-.5, hw)])
        cv.ellipse(bx + off[0], by + off[1], ln * .2, ln * .12, (40, 28, 20), rot=-f * ang * .8, alpha=.35)
        cv.poly([P(-.5, -hw), P(.14, -hw * .5), P(.14, hw * .5), P(-.5, hw)], body)
        cv.poly([P(-.46, -hw * .35), P(.05, -hw * .2), P(.05, hw * .05), P(-.46, hw * .1)], lit)
        # rule: big oval bowl with a dark hollow and a highlight = spoon
        rot = -f * math.atan2(si * sq, co)
        cv.ellipse(bx, by, ln * .2, ln * .12, body, rot=rot)
        cv.ellipse(bx + f * ln * .01, by + ln * .01, ln * .15, ln * .08, dark, rot=rot)
        cv.ellipse(bx - f * ln * .05, by - ln * .01, ln * .06, ln * .03, lit, rot=rot)


def draw_fork(cv, ctx, inst):
    cutlery(cv, ctx, inst, "fork")


def draw_knife(cv, ctx, inst):
    cutlery(cv, ctx, inst, "knife")


def draw_spoon(cv, ctx, inst):
    cutlery(cv, ctx, inst, "spoon")


# ---------------------------------------------------------------- fruit
def draw_banana(cv, ctx, inst):
    L, h, x, y = ctx.L, inst.h, inst.x, inst.y
    c = color_of(inst)
    f = -1 if inst.facing == "left" else 1
    w = inst.w / 2
    if "peel" in (inst.word or ""):
        # rule: peeled banana = standing upright, cream flesh on top, the yellow peel split into flaps hanging down
        r = h * .17
        cv.poly([(x - r * .9, y - h * .5), (x - r, y - h * .82), (x - r * .4, y - h * 1.0), (x + r * .4, y - h * 1.0),
                 (x + r, y - h * .82), (x + r * .9, y - h * .5)], lambda px, py: L.shade((246, 236, 196), (px - x) / r * .7, -.4, .7))
        cv.poly([(x - r * .9, y - h * .5), (x - r * .55, y - h * .08), (x + r * .55, y - h * .08), (x + r * .9, y - h * .5)],
                lambda px, py: L.shade(c, (px - x) / r * .7, -.2, .7))
        lit_capsule(cv, L, x, y - h * .1, x, y, max(.8, r * .3), (125, 100, 45))
        for k in (-1, 1):   # side flaps curl outward and down
            cv.poly([(x + k * r * .3, y - h * .55), (x + k * r * 1.0, y - h * .6), (x + k * r * 2.1, y - h * .38),
                     (x + k * r * 2.3, y - h * .22), (x + k * r * 1.6, y - h * .3), (x + k * r * .8, y - h * .42)],
                    L.shade(c, k * .5, -.5, .7))
        cv.poly([(x - r * .4, y - h * .52), (x + r * .4, y - h * .52), (x + r * .3, y - h * .25), (x - r * .3, y - h * .25)],
                L.shade(lighter(c, .15), 0, -.3, .8))   # front flap
        return
    # rule: banana = thick crescent "smile" (ends up, belly down) with a fat middle tapering to both ends
    n = 16
    spine = []
    for i in range(n + 1):
        t = i / n
        a = -1 + 2 * t
        spine.append((x + a * w * .8, y - h * .3 - a * a * h * .42, t))
    def thick(t):
        return h * .26 * math.sin(math.pi * (.06 + .88 * t)) ** .55
    top, bot = [], []
    for i, (sx, sy, t) in enumerate(spine):
        j0, j1 = max(0, i - 1), min(n, i + 1)
        dx, dy = spine[j1][0] - spine[j0][0], spine[j1][1] - spine[j0][1]
        ln = math.hypot(dx, dy) or 1
        nx, ny = dy / ln, -dx / ln          # points up-ish
        top.append((sx + nx * thick(t), sy + ny * thick(t)))
        bot.append((sx - nx * thick(t), sy - ny * thick(t)))

    def shade(px, py):   # lit from the top, darker underside
        k = (py - (y - h * .85)) / (h * .85)
        return L.shade(c, 0, -.9 + 1.6 * k, .7)
    cv.poly(top + bot[::-1], shade)
    # ridge line along the length (rule: one bright facet line reads as banana ridges)
    for (ax, ay), (bx, by), (sx, sy, t) in zip(top[3:-4], top[4:-3], spine[3:-4]):
        cv.capsule(ax * .55 + sx * .45, ay * .55 + sy * .45, bx * .55 + spine[spine.index((sx, sy, t)) + 1][0] * .45,
                   by * .55 + spine[spine.index((sx, sy, t)) + 1][1] * .45, max(.5, h * .03), lighter(c, .4), alpha=.8)
    # rule: brown stem on one end and a dark tip on the other are the banana signature
    s0, s1 = (spine[0], spine[-1]) if f > 0 else (spine[-1], spine[0])
    lit_capsule(cv, L, s1[0], s1[1], s1[0] + f * w * .14, s1[1] - h * .14, max(.8, h * .075), (125, 100, 45))
    cv.ellipse(s1[0] + f * w * .15, s1[1] - h * .15, max(.8, h * .08), max(.8, h * .06), (70, 50, 25))
    cv.ellipse(s0[0], s0[1], max(.8, h * .075), max(.8, h * .075), (55, 40, 25))


def draw_apple(cv, ctx, inst):
    L, h, x, y = ctx.L, inst.h, inst.x, inst.y
    c = color_of(inst)
    r = h * .43
    cy = y - r
    streak = lighter(c, .25)

    def pat(px, py, b):   # rule: faint vertical streaks + yellowish blush near the top
        s = .5 + .5 * math.sin((px - x) / r * 9 + fbm(px * .2, py * .2, 3) * 3)
        return mix(b, streak, .25 * s)
    # two overlapping lobes give the apple its heart-ish shoulders
    lit_ellipse(cv, L, x - r * .32, cy - r * .02, r * .78, r * .92, c, pattern=pat)
    lit_ellipse(cv, L, x + r * .32, cy - r * .02, r * .78, r * .92, c, pattern=pat)
    lit_ellipse(cv, L, x, cy + r * .1, r * .95, r * .88, c, pattern=pat)
    # top dimple + stem + leaf
    cv.ellipse(x, cy - r * .78, r * .25, r * .1, scale(c, .55))
    lit_capsule(cv, L, x, cy - r * .8, x + r * .12, cy - r * 1.25, max(.7, r * .07), (95, 60, 30))
    leaf = (70, 150, 50) if inst.color != "green" else (40, 100, 35)
    lit_ellipse(cv, L, x + r * .42, cy - r * 1.12, r * .3, r * .13, leaf, rot=-.45)
    cv.ellipse(x - r * .35 * (1 if L.d[0] < 0 else -1), cy - r * .35, r * .16, r * .1, (255, 255, 255), alpha=.55)


def draw_orange(cv, ctx, inst):
    L, h, x, y = ctx.L, inst.h, inst.x, inst.y
    c = color_of(inst)
    r = h / 2
    cy = y - r
    bright = lighter(c, .12)

    def pat(px, py, b):   # rule: dimpled peel = fine noise, kept bright so "orange" stays orange
        return scale(b, .95 + .14 * noise(px * 1.3, py * 1.3, 5))
    # rule: softer shading than the generic sphere (ambient lifted) so the peel never turns brown
    cv.ellipse(x, cy, r * 1.02, r, lambda px, py: mix(bright, scale(c, .8), ((px - x) * -L.d[0] + (py - cy) * .8) / r * .5 + .35))
    lit_ellipse(cv, L, x, cy, r * 1.02, r, bright, pattern=pat, alpha=.45)
    # navel / stem nub with a tiny green leaf
    cv.ellipse(x + r * .05, cy - r * .82, r * .12, r * .07, (90, 120, 40))
    leaf = (60, 140, 50) if inst.color != "green" else (35, 90, 30)
    lit_ellipse(cv, L, x + r * .3, cy - r * .92, r * .26, r * .1, leaf, rot=-.3)
    hx = x + (r * .38 if L.d[0] > 0 else -r * .38)
    cv.ellipse(hx, cy - r * .38, r * .18, r * .11, (255, 255, 240), alpha=.5)


# ---------------------------------------------------------------- vegetables
def draw_broccoli(cv, ctx, inst):
    L, h, x, y, rng = ctx.L, inst.h, inst.x, inst.y, inst.rng
    c = color_of(inst)
    # rule: the stalk stays the natural pale green-white whatever the floret colour: a pink crown on a pale green
    # stalk still says "broccoli"; a pink stalk turned it into a flower or a mushroom
    stalk = mix(c, (200, 225, 160), .8)
    crev = scale(c, .6) if sum(c) > 120 else (12, 14, 12)
    # rule: thick stalk forking into three branches, like a tiny tree
    # rule: the stalk is FAT (a third of the crown width): a thin stalk under a green crown is a tree
    lit_capsule(cv, L, x, y - h * .08, x, y - h * .45, h * .16, stalk)
    # rule: splayed branch stems stay visible under the crown: florets on stems, not a leafy tree top
    for dx in (-.3, .3):
        lit_capsule(cv, L, x, y - h * .34, x + dx * h, y - h * .56, h * .08, stalk)
    lit_capsule(cv, L, x, y - h * .4, x, y - h * .62, h * .06, stalk)
    cv.ellipse(x, y - h * .08, h * .16, h * .05, lighter(stalk, .3))
    w = inst.w / 2
    blobs = [(x - w * .6, y - h * .64, h * .19), (x + w * .6, y - h * .64, h * .19), (x - w * .3, y - h * .79, h * .22),
             (x + w * .3, y - h * .79, h * .22), (x, y - h * .7, h * .2), (x, y - h * .82, h * .2)]
    # rule: every floret cluster first gets a dark rim, so the crown keeps its lumpy cloud outline and the
    # crevices between clusters stay dark even for pale colours (pink, yellow, white)
    for bx, by, br in blobs:
        cv.ellipse(bx, by + br * .06, br * 1.1, br * 1.02, crev)
    for bx, by, br in blobs:
        lit_ellipse(cv, L, bx, by, br, br * .92, scale(c, .78))
    # rule: tight round buds with dark gaps all over the crown = the broccoli texture (smooth = tree)
    for bx, by, br in blobs:
        for i in range(7):
            a = i * 2.4 + rng.uniform(-.3, .3)
            rr = br * (.18 + .45 * ((i * .37) % 1))
            ux, uy = bx + math.cos(a) * rr, by + math.sin(a) * rr * .8 - br * .08
            cv.ellipse(ux, uy + br * .05, br * .3, br * .28, scale(c, .68) if sum(c) > 120 else (8, 8, 8))
            lit_ellipse(cv, L, ux, uy, br * .26, br * .24, c)
            cv.ellipse(ux - br * .08, uy - br * .08, br * .08, br * .07, lighter(c, .35))


def draw_carrot(cv, ctx, inst):
    L, h, x, y = ctx.L, inst.h, inst.x, inst.y
    c = color_of(inst)
    f = -1 if inst.facing == "left" else 1
    w = inst.w / 2
    # rule: carrot lies on the table, thick shoulder on one side tapering to a point, leaves fanning out
    sx, sy = x - f * w * .25, y - h * .45      # shoulder
    tx, ty = x + f * w * .97, y - h * .25      # tip
    dx, dy = tx - sx, ty - sy
    ln = math.hypot(dx, dy)
    nx, ny = -dy / ln, dx / ln
    R = h * .3
    body = [(sx + nx * R, sy + ny * R), (tx, ty), (sx - nx * R, sy - ny * R)]

    def shade(px, py):
        s = ((px - sx) * nx + (py - sy) * ny) / R
        s = max(-1, min(1, s))
        return L.shade(c, nx * s, ny * s, math.sqrt(max(0, 1 - s * s)))
    cv.ellipse(sx, sy, R * .7, R, shade)
    cv.poly(body, shade)
    # ridges across the root
    for k in (.2, .38, .55, .7):
        px, py = sx + dx * k, sy + dy * k
        rr = R * (1 - k) * .7
        cv.capsule(px + nx * rr, py + ny * rr, px + dx * .03 + nx * rr * .2, py + dy * .03 + ny * rr * .2,
                   max(.5, h * .02), scale(c, .7), alpha=.8)
    # leafy top: three fronds fanning back
    g = (60, 145, 50) if inst.color != "green" else (35, 95, 35)
    for a in (-.6, 0, .6):
        ex = sx - f * (w * .75 - h * .14) * math.cos(a) * .95
        ey = sy - h * .2 + math.sin(a) * h * .55 - h * .05
        lit_capsule(cv, L, sx - f * R * .5, sy, ex, ey, max(.7, h * .04), g)
        # rule: feathery fronds = leaflets along each stem, biggest at the tip
        for k in (.45, .7, .95):
            lx, ly = sx - f * R * .5 + (ex - sx + f * R * .5) * k, sy + (ey - sy) * k
            lit_ellipse(cv, L, lx, ly, h * (.07 + .09 * k), h * (.06 + .05 * k), g, rot=a * .5)


# ---------------------------------------------------------------- dishes
def draw_hot_dog(cv, ctx, inst):
    L, h, x, y = ctx.L, inst.h, inst.x, inst.y
    bun = color_of(inst)
    w = inst.w / 2
    # back half of the bun, sausage, front half of the bun (rule: sausage pokes out at both ends)
    # rule: capsule ends stay inside the box (w - radius) so nothing is clipped at the frame edge
    lit_capsule(cv, L, x - (w - h * .3), y - h * .55, x + (w - h * .3), y - h * .55, h * .28, scale(bun, .9))
    sausage = (175, 70, 45) if inst.color not in ("red", "brown", "maroon") else (230, 120, 90)
    lit_capsule(cv, L, x - (w - h * .22), y - h * .55, x + (w - h * .22), y - h * .55, h * .22, sausage)
    lit_capsule(cv, L, x - (w - h * .5), y - h * .33, x + (w - h * .5), y - h * .33, h * .3, bun)
    # rule: yellow mustard zigzag on top of the sausage
    mus = (245, 200, 30) if inst.color != "yellow" else (200, 40, 30)
    n = 9
    pts = [(x - w * .62 + i * w * 1.24 / n, y - h * .62 + (h * .1 if i % 2 else -h * .06)) for i in range(n + 1)]
    for a, b in zip(pts, pts[1:]):
        cv.capsule(a[0], a[1], b[0], b[1], max(.7, h * .06), mus)


def draw_pizza(cv, ctx, inst):
    L, h, x, y, rng = ctx.L, inst.h, inst.x, inst.y, inst.rng
    sauce_cheese = color_of(inst)
    w = inst.w / 2
    ry = h * .44
    cy = y - h * .5
    crust = (205, 145, 75) if inst.color not in ("brown", "orange", "tan") else (235, 205, 150)
    # rule: crust ring (thick rim edge in front), then cheese disc, then slice cuts and toppings
    cv.ellipse(x, cy + h * .08, w, ry, scale(crust, .75))
    cv.ellipse(x, cy, w, ry, L.shade(crust, 0, -.5, .85))
    cheese = sauce_cheese

    def melt(px, py):
        n = fbm(px * .15, py * .3, 4)
        return L.shade(mix(cheese, (250, 240, 200) if inst.color is None else lighter(cheese, .3), n * .6), 0, -.6, .8)
    cv.ellipse(x, cy, w * .87, ry * .82, melt)
    # slice cuts
    for k in range(4):
        a = k * math.pi / 4 + .2
        cv.capsule(x - math.cos(a) * w * .86, cy - math.sin(a) * ry * .8, x + math.cos(a) * w * .86, cy + math.sin(a) * ry * .8,
                   max(.5, h * .025), scale(cheese, .6), alpha=.8)
    # pepperoni (and green pepper bits) scattered on a jittered grid
    pep = (170, 35, 30) if inst.color not in ("red", "crimson", "maroon") else (90, 20, 20)
    for i in range(9):
        a = i * 2.4 + rng.uniform(-.2, .2)
        rr = math.sqrt((i + .5) / 9) * .72
        px, py = x + math.cos(a) * w * rr, cy + math.sin(a) * ry * rr
        lit_ellipse(cv, L, px, py, w * .1, ry * .17, pep)
        cv.ellipse(px - w * .02, py - ry * .03, w * .03, ry * .05, lighter(pep, .3), alpha=.6)
    for i in range(5):
        a = i * 1.3 + 1
        rr = .25 + .45 * ((i * 37) % 10) / 10
        cv.ellipse(x + math.cos(a) * w * rr, cy + math.sin(a) * ry * rr, w * .04, ry * .06, (60, 140, 50))


def draw_donut(cv, ctx, inst):
    L, h, x, y, rng = ctx.L, inst.h, inst.x, inst.y, inst.rng
    icing = color_of(inst)
    w = inst.w / 2
    ry = h * .42
    cy = y - h * .5
    dough = (205, 140, 70)
    # dough torus side (front edge thickness)
    cv.ellipse(x, cy + h * .1, w, ry, L.shade(scale(dough, .85), 0, .4, .8))
    cv.ellipse(x, cy, w, ry, L.shade(dough, 0, -.4, .9))
    # rule: wavy icing blob smaller than the dough, leaving a golden rim
    pts = []
    for i in range(36):
        a = i * 2 * math.pi / 36
        k = .86 + .06 * math.sin(a * 5 + 1) + .03 * math.sin(a * 11)
        pts.append((x + math.cos(a) * w * k, cy + math.sin(a) * ry * k - h * .03))
    cv.poly(pts, lambda px, py: L.shade(icing, (px - x) / w * .6, (py - cy) / ry * .6 - .3, .8))
    # hole: dark inner edge then the table showing through is approximated by shadowed wood
    cv.ellipse(x, cy - h * .02, w * .3, ry * .32, scale(icing, .6))
    cv.ellipse(x, cy, w * .24, ry * .24, (95, 62, 38))
    cv.ellipse(x, cy - ry * .05, w * .2, ry * .14, (70, 45, 28))
    # sprinkles (rule: multicoloured short strokes, contrasting with the icing)
    cols = [(250, 250, 250), (60, 120, 220), (250, 210, 40), (90, 190, 90), (230, 60, 60), (240, 130, 190)]
    for i in range(16):
        a = rng.uniform(0, 2 * math.pi)
        rr = rng.uniform(.42, .78)
        px, py = x + math.cos(a) * w * rr, cy + math.sin(a) * ry * rr - h * .03
        b = rng.uniform(0, math.pi)
        d = w * .06
        col = rng.choice([cc for cc in cols if sum(abs(cc[i2] - icing[i2]) for i2 in range(3)) > 120] or cols)
        cv.capsule(px - math.cos(b) * d, py - math.sin(b) * d * .6, px + math.cos(b) * d, py + math.sin(b) * d * .6,
                   max(.5, h * .045), col)


def draw_cake(cv, ctx, inst):
    L, h, x, y = ctx.L, inst.h, inst.x, inst.y
    frost = color_of(inst)
    w = inst.w / 2
    rx = w * .82
    ry = rx * .3
    # plate
    cv.ellipse(x, y - ry * .5, w, ry * 1.25, L.shade((236, 236, 240), 0, -.6, .8))
    top, bot = y - h * .78 + ry, y - ry * .7
    sponge = (232, 190, 120) if inst.color not in ("yellow", "tan", "beige", "cream") else (120, 70, 40)
    # rule: frosting coats the cake; a cut-out wedge shows sponge + cream layers
    cylinder(cv, L, x, top, bot, rx, ry, frost, top_col=L.shade(lighter(frost, .25), 0, -.7, .7))
    f = 1 if L.d[0] > 0 else -1
    x0, x1 = (x + rx * .15, x + rx * .75) if f > 0 else (x - rx * .75, x - rx * .15)
    layers = [sponge, lighter(frost, .55), sponge, lighter(frost, .55), sponge]
    hh = (bot - top) / len(layers)
    for i, col in enumerate(layers):
        cv.poly([(x0, top + ry * .4 + i * hh), (x1, top + ry * .4 + i * hh), (x1, top + ry * .4 + (i + 1) * hh * .98),
                 (x0, top + ry * .4 + (i + 1) * hh * .98)], L.shade(col, 0, 0, 1))
    # dripping frosting scallops along the rim
    for k in range(9):
        a = math.pi * (k + .5) / 9
        px = x - math.cos(a) * rx * .95
        py = top + math.sin(a) * ry * .95
        if not (min(x0, x1) - 1 < px < max(x0, x1) + 1):
            lit_ellipse(cv, L, px, py + h * .04, rx * .1, h * .07, frost)
    # cherries + piped dollops on top
    for k in range(5):
        a = k * 2 * math.pi / 5 + .3
        px, py = x + math.cos(a) * rx * .6, top + math.sin(a) * ry * .55
        lit_ellipse(cv, L, px, py, rx * .11, rx * .08, lighter(frost, .45))
    cherry = (200, 25, 40) if inst.color not in ("red", "crimson", "pink") else (245, 245, 240)
    lit_ellipse(cv, L, x, top - h * .1, rx * .15, rx * .15, cherry)
    cv.capsule(x, top - h * .16, x + rx * .1, top - h * .3, max(.5, h * .015), (70, 120, 40))


def draw_sandwich(cv, ctx, inst):
    L, h, x, y = ctx.L, inst.h, inst.x, inst.y
    bread = color_of(inst)
    crumb = lighter(bread, .3)
    crust = scale(bread, .62) if inst.color else (170, 105, 45)
    w = inst.w / 2
    f = -1 if inst.facing == "left" else 1
    # rule: triangle half seen from the front: the cut face is a layered strip
    # (bread / lettuce / tomato / cheese / bread), the top slice recedes as a crust-edged triangle
    x0, x1 = x - w, x + w
    t = h * .13                       # bread slice thickness
    yb = y - h * .02                  # bottom of the stack

    def strip(y0, y1, col, wave=0.0, over=0.0):
        pts = [(x0 - over, y0), (x1 + over, y0)]
        n = 12
        for i in range(n + 1):
            px = x1 + over - i * (x1 - x0 + 2 * over) / n
            pts.append((px, y1 - (wave if i % 2 else 0)))
        cv.poly(pts, L.shade(col, 0, -.15, .97))
    # bottom slice: crust line + crumb
    strip(yb, yb - t, crumb)
    cv.poly([(x0, yb), (x1, yb), (x1, yb - t * .25), (x0, yb - t * .25)], L.shade(crust, 0, .2, .95))
    yy = yb - t
    # rule: frilly lettuce pokes out past the bread; tomato red and cheese yellow give the colour stripes
    for col, th, wave, over in (((80, 170, 50), h * .12, 0, w * .04), ((220, 45, 35), h * .1, 0, w * .01),
                                ((250, 195, 40), h * .08, 0, w * .02)):
        strip(yy, yy - th, col, wave, over)
        if col[1] == 170:
            # rule: lettuce ruffles hang over the bottom slice as a scalloped edge
            n = 9
            for i in range(n):
                px = x0 - w * .02 + i * (2 * w * 1.02) / (n - 1)
                lit_ellipse(cv, L, px, yy + h * (.01 + .015 * (i % 3 == 1)), w * 1.02 / (n - 1) * (.9 + .3 * (i % 2)),
                            h * (.035 + .015 * ((i * 7) % 3) / 2), scale(col, .9 + .1 * (i % 2)))
        if col[0] == 220:
            # tomato slices bulge out as round ends on both sides
            for sx_ in (x0 - w * .02, x1 + w * .02):
                lit_ellipse(cv, L, sx_, yy - th * .5, w * .05, th * .55, col)
        yy -= th
    # top slice front edge
    strip(yy + h * .01, yy - t, crumb)
    yt = yy - t
    # top surface: triangle receding toward the apex at the back
    apex = (x + f * w * .2, y - h)
    cv.poly([(x0, yt + h * .01), (x1, yt + h * .01), apex], L.shade(crust, 0, -.6, .8))
    ins = [(x0 + w * .16, yt - h * .02), (x1 - w * .16, yt - h * .02), (apex[0] + (x - apex[0]) * .12, apex[1] + h * .07)]
    cv.poly(ins, lambda px, py: L.shade(mix(lighter(bread, .2), bread, fbm(px * .2, py * .2, 2) * .5), 0, -.6, .8))
    # front crust edges on the cut face sides
    cv.poly([(x0, yt), (x0 + w * .04, yt), (x0 + w * .04, yb), (x0, yb)], L.shade(crust, -.5, 0, .85))
    cv.poly([(x1 - w * .04, yt), (x1, yt), (x1, yb), (x1 - w * .04, yb)], L.shade(crust, .5, 0, .85))


# ---------------------------------------------------------------- potted plant
def draw_potted_plant(cv, ctx, inst):
    L, h, x, y, rng = ctx.L, inst.h, inst.x, inst.y, inst.rng
    w = inst.w / 2
    green = (55, 140, 55)
    if inst.color:
        pot = color_of(inst)
        # rule: the prompt colour goes on the pot; green prompt -> green leaves in a white pot
        if inst.color in ("green", "lime"):
            pot, green = (236, 232, 225), color_of(inst)
    else:
        pot = (195, 100, 58)
    ph = h * .38                       # pot height
    top = y - ph
    # rule: lush bush of broad oval leaves on arching stems, fanned symmetrically above the pot
    leaves = []
    for i in range(13):
        a = -math.pi / 2 + (i - 6) * .22 + rng.uniform(-.06, .06)
        ln = (h - ph) * (.95 - abs(i - 6) * .06) * rng.uniform(.88, 1.0)
        leaves.append((a, ln))
    sx, sy = x, top + h * .02
    for a, ln in sorted(leaves, key=lambda t: -abs(t[0] + math.pi / 2)):
        ex, ey = sx + math.cos(a) * ln * 1.5, sy + math.sin(a) * ln
        ex = max(x - w * .8, min(x + w * .8, ex))
        k = rng.uniform(.8, 1.12)
        col = (green[0] * k, green[1] * k, green[2] * k)
        cv.capsule(sx, sy, (sx + ex) / 2, (sy + ey) / 2, max(.5, h * .012), scale(col, .7))
        ang = math.atan2(ey - sy, ex - sx)
        lx, ly = sx + (ex - sx) * .7, sy + (ey - sy) * .7
        lit_ellipse(cv, L, lx, ly, ln * .4, ln * .2, col, rot=ang)
        cv.capsule(lx - math.cos(ang) * ln * .3, ly - math.sin(ang) * ln * .3, lx + math.cos(ang) * ln * .3,
                   ly + math.sin(ang) * ln * .3, max(.4, h * .006), lighter(col, .35), alpha=.7)
    # pot: tapered with a thick rim band
    pw = w * .5
    side = cyl_shade(L, pot, x, pw)
    cv.poly([(x - pw * .92, top), (x + pw * .92, top), (x + pw * .7, y), (x - pw * .7, y)], side)
    cv.ellipse(x, y - h * .01, pw * .7, h * .03, side)
    cv.ellipse(x, top - h * .01, pw, h * .035, (70, 50, 35))
    cv.poly([(x - pw, top - h * .01), (x + pw, top - h * .01), (x + pw, top + h * .07), (x - pw, top + h * .07)],
            cyl_shade(L, lighter(pot, .1), x, pw))


# ---------------------------------------------------------------- registry
concept("cup", height=.10, aspect=1.25, row="front", setting="table", on_top=1.0,
        synonyms=["mug", "coffee cup", "teacup", "tea cup", "coffee mug", "espresso cup"],
        default_color=(238, 236, 230))(draw_cup)
concept("bottle", height=.28, aspect=.3, row="front", setting="table", on_top=1.0,
        synonyms=["wine bottle", "beer bottle", "water bottle", "glass bottle"],
        default_color=(45, 120, 70))(draw_bottle)
concept("wine glass", height=.2, aspect=.45, row="front", setting="table", on_top=1.0,
        synonyms=["wineglass", "goblet", "champagne glass", "glass of wine"], default_color=GLASS)(draw_wine_glass)
concept("fork", height=.1, aspect=1.6, row="front", setting="table", on_top=.5,
        synonyms=["dinner fork", "table fork"], default_color=SILVER)(draw_fork)
concept("knife", height=.1, aspect=1.7, row="front", setting="table", on_top=.5,
        synonyms=["table knife", "kitchen knife", "butter knife", "steak knife", "dinner knife"], plurals={"knife": "knives"},
        default_color=SILVER)(draw_knife)
concept("spoon", height=.1, aspect=1.5, row="front", setting="table", on_top=.5,
        synonyms=["teaspoon", "tablespoon", "soup spoon"], default_color=SILVER)(draw_spoon)
concept("bowl", height=.08, aspect=1.9, row="front", setting="table", on_top=.68,
        synonyms=["soup bowl", "cereal bowl", "salad bowl"], default_color=(236, 234, 228))(draw_bowl)
concept("banana", height=.075, aspect=2.1, row="front", setting="table", on_top=.8,
        synonyms=["peeled banana", "half peeled banana", "half-peeled banana"], default_color=(245, 210, 50))(draw_banana)
concept("apple", height=.085, aspect=1.0, row="front", setting="table", on_top=1.0,
        synonyms=[], default_color=(200, 35, 40))(draw_apple)
concept("orange", height=.08, aspect=1.02, row="front", setting="table", on_top=1.0,
        synonyms=["tangerine", "mandarin", "clementine"], default_color=(250, 145, 25))(draw_orange)
concept("broccoli", height=.16, aspect=1.0, row="front", setting="table", on_top=1.0,
        default_color=(65, 145, 55))(draw_broccoli)
concept("carrot", height=.07, aspect=3.0, row="front", setting="table", on_top=.8,
        synonyms=[], default_color=(240, 125, 30))(draw_carrot)
concept("hot dog", height=.06, aspect=3.0, row="front", setting="table", on_top=1.0,
        synonyms=["hotdog", "frankfurter"], default_color=(225, 170, 95))(draw_hot_dog)
concept("pizza", height=.08, aspect=3.5, row="front", setting="table", on_top=.6,
        synonyms=["pizza pie"], default_color=(245, 200, 90))(draw_pizza)
concept("donut", height=.05, aspect=1.7, row="front", setting="table", on_top=1.0,
        synonyms=["doughnut"], default_color=(242, 140, 180))(draw_donut)
concept("cake", height=.15, aspect=1.3, row="front", setting="table", on_top=1.0,
        synonyms=["birthday cake", "layer cake"], implied_colors={"chocolate cake": "brown"}, default_color=(250, 245, 240))(draw_cake)
concept("sandwich", height=.09, aspect=1.5, row="front", setting="table", on_top=1.0,
        synonyms=["sub sandwich", "club sandwich"], default_color=(240, 220, 170))(draw_sandwich)
concept("vase", height=.28, aspect=.55, row="front", setting="table", on_top=1.0,
        synonyms=["flower vase", "urn"], default_color=(60, 110, 190))(draw_vase)
concept("potted plant", height=.75, aspect=.85, row="front", setting="room", on_top=1.0,
        synonyms=["houseplant", "house plant", "pot plant", "plant pot", "flowerpot", "flower pot", "plant in a pot", "indoor plant", "plant"],
        default_color=(190, 95, 55))(draw_potted_plant)


# rule: flat cutlery lying on the table casts no blob shadow (its own drop shadow is drawn in the concept)
from ..registry import CONCEPTS as _C
for _n in ("fork", "knife", "spoon"):
    if _n in _C:
        _C[_n]["shadow"] = False
