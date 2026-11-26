"""Frequently prompted objects, wave 4: instruments (trumpet, saxophone, harp, cello, flute, accordion, xylophone),
tools (hammer, screwdriver, wrench, power drill, saw, axe, shovel, toolbox, paintbrush, pencil, pen, ruler, palette),
home things (cooking pot, jar, tray, bookshelf, wardrobe, rug, pillow, radio, speaker, game controller, easel,
picture frame), produce (potato, onion, garlic, bell pepper, eggplant, cucumber, lettuce, avocado, mango, kiwi,
coconut, plum, salad), symbols (arrow, musical note, lightning bolt, crescent moon, cloud, peace sign, puzzle
piece, gear) and misc props (sled, tank, helmet, magnifying glass, hourglass, telescope, binoculars, compass,
wallet, coin, chess piece, chessboard).
Each is drawn as the one silhouette that names it (claw-headed hammer, flared brass bell, a halved avocado with
its pit) in 2-4 big colour masses so it survives a 15 px pixel-art render."""
from ..kit import *

GOLD = (226, 180, 55)
BRASS = (205, 165, 72)
SILVER = (196, 202, 212)
STEEL = (160, 166, 176)
DARKSTEEL = (92, 96, 106)
WOOD = (172, 112, 60)
DARKWOOD = (98, 60, 34)
INK = (26, 24, 28)
WHITE = (242, 240, 234)
LEAF = (70, 150, 60)
DLEAF = (40, 105, 45)
RUBBER = (40, 40, 44)


# ---------------------------------------------------------------- helpers
def U(cv):
    return getattr(cv, "unit", cv.h / 128.0)


def lw(cv, v, k=.7):
    # rule: thin parts never drop below ~0.7 output pixel or they vanish in pixel art
    return max(U(cv) * k, v)


def quad(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def rrect(x0, y0, x1, y1, r, n=3):
    if x0 > x1:
        x0, x1 = x1, x0
    if y0 > y1:
        y0, y1 = y1, y0
    r = max(0.0, min(r, (x1 - x0) / 2, (y1 - y0) / 2))
    pts = []
    for cx, cy, a0 in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def arc_pts(cx, cy, rx, ry, a0, a1, n=12):
    return [(cx + rx * math.cos(a0 + (a1 - a0) * i / n), cy + ry * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]


def cyl_shade(L, base, cx, rx, k=1.0):
    """Upright cylinder side: the normal turns with x."""
    def f(px, py):
        t = max(-1.0, min(1.0, (px - cx) / (rx or 1)))
        return L.shade(scale(base, k), t, 0, math.sqrt(max(0.0, 1 - t * t)))
    return f


def hcyl_shade(L, base, cy, ry):
    """Horizontal cylinder side: the normal turns with y (lit top, dark belly)."""
    def f(px, py):
        t = max(-1.0, min(1.0, (py - cy) / (ry or 1)))
        return L.shade(base, 0, t, math.sqrt(max(0.0, 1 - t * t)))
    return f


def puff(L, base, cx, cy, rx, ry):
    """Dome shading for soft rounded masses (pillows, fruit) of any outline."""
    def f(px, py):
        nx, ny = (px - cx) / (rx or 1), (py - cy) / (ry or 1)
        d = nx * nx + ny * ny
        if d > 1:
            s = math.sqrt(d)
            nx, ny, d = nx / s * .99, ny / s * .99, .98
        return L.shade(base, nx, ny, math.sqrt(max(0.0, 1 - d)))
    return f


def lathe(cv, L, cx, pts, base, k=1.0):
    """Body of revolution: pts = [(y, half_width), ...] top to bottom, drawn as one cylinder-lit polygon."""
    left = [(cx - w, y) for y, w in pts]
    right = [(cx + w, y) for y, w in reversed(pts)]
    rmax = max(w for _, w in pts) or 1
    cv.poly(left + right, cyl_shade(L, base, cx, rmax, k))


def chain(cv, pts, r, col, L=None, alpha=1.0):
    for a, b in zip(pts, pts[1:]):
        if L is not None:
            lit_capsule(cv, L, a[0], a[1], b[0], b[1], r, col)
        else:
            cv.capsule(a[0], a[1], b[0], b[1], r, col, alpha=alpha)


def spline(pts, n=6):
    """Catmull-Rom through pts (each (x, y) or (x, y, r)); returns a denser list of the same arity."""
    out = []
    P = [pts[0]] + list(pts) + [pts[-1]]
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for s in range(n):
            t = s / n
            t2, t3 = t * t, t * t * t
            out.append(tuple(.5 * (2 * p1[j] + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2
                                   + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t3) for j in range(len(p1))))
    out.append(tuple(pts[-1]))
    return out


def tube(cv, L, pts, col, n=6):
    """A lit tube of varying radius along a smooth path of (x, y, r) points."""
    sp = spline(pts, n)
    for a, b in zip(sp, sp[1:]):
        lit_capsule(cv, L, a[0], a[1], b[0], b[1], max(a[2], b[2]), col)


def radial(cx, cy, rfun, n=36):
    return [(cx + math.cos(2 * math.pi * i / n) * rfun(2 * math.pi * i / n)[0],
             cy + math.sin(2 * math.pi * i / n) * rfun(2 * math.pi * i / n)[1]) for i in range(n)]


def facing(inst):
    return -1 if inst.facing == "left" else 1


def night(ctx):
    return ctx.time == "night"


def contrast(c, a=(245, 245, 240), b=(40, 40, 46)):
    return a if sum(c) < 430 else b


def given(inst):
    """True when the prompt named a colour (then it goes on the main body instead of the natural material)."""
    return bool(inst.color)


def outline(cv, pts, r, col, closed=True, alpha=1.0):
    P = list(pts) + ([pts[0]] if closed else [])
    chain(cv, P, r, col, alpha=alpha)


# ================================================================ instruments
@concept("trumpet", height=.14, aspect=3.3, row="front", setting="room",
         synonyms=["cornet", "bugle", "brass trumpet"], default_color=GOLD)
def draw_trumpet(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    f = facing(inst)
    X = lambda d: x + f * d * w
    c = color_of(inst)
    ty = y - h * .52
    r = lw(cv, h * .07)
    # rule: trumpet = long straight lead pipe ending in a big flared bell + three valve pistons on top + a loop below
    # lower return loop (behind the valves)
    loop = [(X(.08), ty), (X(.14), y - h * .3), (X(.08), y - h * .12), (X(-.26), y - h * .12), (X(-.33), y - h * .3), (X(-.26), ty)]
    for a, b in zip(spline(loop, 4), spline(loop, 4)[1:]):
        lit_capsule(cv, L, a[0], a[1], b[0], b[1], r * .9, darker(c, .85))
    # lead pipe
    lit_capsule(cv, L, X(-.44), ty, X(.18), ty, r, c)
    # bell flare: exponential horn opening toward the facing side
    top, bot = [], []
    for i in range(13):
        t = i / 12
        xx = X(.12 + .38 * t)
        rr = r + (h * .44 - r) * t ** 2.6
        top.append((xx, ty - rr))
        bot.append((xx, ty + rr))
    cv.poly(top + bot[::-1], hcyl_shade(L, c, ty, h * .44))
    cv.ellipse(X(.5) - f * h * .03, ty, h * .07, h * .42, darker(c, .55))
    cv.ellipse(X(.5) - f * h * .05, ty, h * .04, h * .3, darker(c, .4))
    # mouthpiece: small silver cup at the back end
    cv.poly([(X(-.44), ty - r * .7), (X(-.5), ty - r * 1.3), (X(-.5), ty + r * 1.3), (X(-.44), ty + r * .7)], L.shade(SILVER, 0, -.3, .9))
    # three valve casings with finger buttons
    for k, d in enumerate((-.16, -.07, .02)):
        vx = X(d)
        lit_capsule(cv, L, vx, ty - h * .22, vx, y - h * .1, lw(cv, h * .075), c)
        cv.capsule(vx, ty - h * .26, vx, ty - h * .4, lw(cv, h * .035), STEEL)
        cv.ellipse(vx, ty - h * .44, lw(cv, h * .08), lw(cv, h * .05), L.shade(lighter(c, .2), 0, -1, .4))


@concept("saxophone", height=.7, aspect=.52, row="front", setting="room",
         synonyms=["sax", "alto sax", "tenor sax", "alto saxophone", "tenor saxophone"], default_color=GOLD)
def draw_saxophone(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    f = facing(inst)
    X = lambda d: x + f * d * w
    c = color_of(inst)
    # rule: saxophone = J-shaped conical brass body: thin crooked neck at top, U-bend at the bottom,
    # bell flaring upward and outward on the far side
    body = [(X(-.06), y - h * .82, h * .035), (X(-.12), y - h * .6, h * .05), (X(-.16), y - h * .35, h * .065),
            (X(-.1), y - h * .13, h * .08), (X(.08), y - h * .07, h * .085), (X(.24), y - h * .16, h * .09),
            (X(.3), y - h * .32, h * .11)]
    tube(cv, L, body, c, 5)
    # bell mouth
    bx, by = X(.32), y - h * .38
    cv.poly([(X(.18), y - h * .3), (X(.18) , y - h * .22), (X(.48), y - h * .36), (X(.47), y - h * .49), (X(.23), y - h * .42)],
            L.shade(c, f * .4, -.2, .85))
    cv.ellipse(X(.36), y - h * .44, w * .14, h * .045, darker(c, .5), rot=-f * .55)
    # neck crook + black mouthpiece
    neck = [(X(-.06), y - h * .82), (X(-.1), y - h * .91), (X(-.25), y - h * .94), (X(-.36), y - h * .9)]
    chain(cv, spline(neck, 4), lw(cv, h * .022), c, L)
    lit_capsule(cv, L, X(-.36), y - h * .9, X(-.46), y - h * .86, lw(cv, h * .028), INK)
    # pearl key buttons down the front of the body
    for t in (.28, .38, .48, .58, .68):
        kx = X(-.14 + .02 * (t - .3) * 10 * .1) + f * h * .045
        # rule: pearl keys only show on a dark/brass body; a pale (white) sax gets dark keys (white sax p=.009)
        cv.ellipse(kx, y - h * t, lw(cv, h * .028), lw(cv, h * .022), (245, 238, 220) if sum(c) < 600 else (70, 62, 52))
    # key guard rods (thin darker lines)
    cv.capsule(X(-.02), y - h * .25, X(-.04), y - h * .7, lw(cv, h * .01), darker(c, .7) if sum(c) < 600 else (110, 100, 80), alpha=.8)


@concept("harp", height=1.7, aspect=.66, row="front", setting="room",
         synonyms=["concert harp", "lyre", "celtic harp"], default_color=GOLD)
def draw_harp(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    f = facing(inst)
    X = lambda d: x + f * d * w
    c = color_of(inst)
    # rule: harp = triangle frame: straight column, arched neck on top, slanted soundbox, and many vertical strings
    neck = [(X(-.36), y - h * .95), (X(-.14), y - h * .84), (X(.1), y - h * .8), (X(.3), y - h * .88), (X(.44), y - h * .8)]
    nsp = spline(neck, 6)
    sb0, sb1 = (X(-.24), y - h * .06), (X(.42), y - h * .76)
    # strings first (behind the frame)
    n = 11
    for i in range(1, n + 1):
        t = i / (n + 1)
        sx = sb0[0] + (sb1[0] - sb0[0]) * t
        sy = sb0[1] + (sb1[1] - sb0[1]) * t
        # neck y at this x
        best = min(nsp, key=lambda p: abs(p[0] - sx))
        col = (200, 60, 50) if i % 4 == 1 else (238, 232, 215)   # rule: every 4th string is red like real harp C strings
        cv.capsule(sx, best[1], sx, sy, lw(cv, h * .004, .45), col)
    # soundbox: wedge widening toward the floor
    lit_capsule(cv, L, sb0[0], sb0[1], sb1[0], sb1[1], h * .035, darker(c, .9))
    cv.poly([(sb0[0] - f * h * .07, sb0[1] + h * .02), (sb0[0] + f * h * .05, sb0[1]), (sb1[0] + f * h * .02, sb1[1]),
             (sb1[0] - f * h * .02, sb1[1] - h * .02)], L.shade(c, f * .5, -.2, .85))
    # neck
    chain(cv, nsp, h * .03, c, L)
    # column with a little crown on top
    lit_capsule(cv, L, X(-.37), y - h * .02, X(-.37), y - h * .95, h * .035, c)
    lit_ellipse(cv, L, X(-.37), y - h * .97, h * .05, h * .035, lighter(c, .2))
    # base
    cv.poly(rrect(X(-.46), y - h * .05, X(-.1), y, h * .02), L.shade(darker(c, .8), 0, -.4, .9))


@concept("cello", height=1.25, aspect=.42, row="front", setting="room",
         synonyms=["violoncello", "double bass", "contrabass", "upright bass"], default_color=(150, 70, 30))
def draw_cello(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    c = color_of(inst)
    # rule: cello = big figure-eight wooden body standing on a spike, long black fingerboard and a scroll on top;
    # the endpin + floor contact is what separates it from a violin
    bass = (inst.word or "") in ("double bass", "contrabass", "upright bass")
    # rule: a cello has a BIG body (2/3 of its height), round full upper bouts and a short neck, and is shown with
    # its bow leaning across it; a long neck over a small body with sloped shoulders is the double bass
    pin = h * .07
    by0, by1 = y - pin, y - h * (.6 if bass else .68)
    hw = w * .5

    def prof(t):   # t 0 bottom .. 1 top of body; waist at .55
        lower = math.exp(-((t - .27) / .26) ** 2)
        upper = (.82 if bass else .9) * math.exp(-((t - .8) / (.2 if bass else .22)) ** 2)
        return hw * max(.55, min(1.0, max(lower, upper) + .02))
    pts = []
    N = 22
    for i in range(N + 1):
        t = i / N
        pts.append((by0 - (by0 - by1) * t, prof(t) * (math.sin(math.pi * min(1, t * 1.0)) ** .25 if 0 < t < 1 else .45)))
    lathe(cv, L, x, pts[::-1], c)
    # f-holes and bridge
    for s in (-1, 1):
        cv.capsule(x + s * hw * .32, by0 - (by0 - by1) * .38, x + s * hw * .28, by0 - (by0 - by1) * .58, lw(cv, h * .008), INK)
    cv.poly(quad(x - hw * .3, by0 - (by0 - by1) * .36, x + hw * .3, by0 - (by0 - by1) * .32), (225, 195, 140))
    # tailpiece + fingerboard
    cv.poly([(x - hw * .12, by0 - h * .03), (x + hw * .12, by0 - h * .03), (x + hw * .16, by0 - (by0 - by1) * .3), (x - hw * .16, by0 - (by0 - by1) * .3)], INK)
    cv.poly([(x - hw * .1, by0 - (by0 - by1) * .55), (x + hw * .1, by0 - (by0 - by1) * .55), (x + hw * .08, y - h * .9), (x - hw * .08, y - h * .9)], INK)
    # strings
    for s in (-.05, .05):
        cv.capsule(x + s * hw, by0 - h * .05, x + s * hw * .7, y - h * .9, lw(cv, h * .003, .4), (220, 220, 210), alpha=.8)
    # pegbox + scroll
    lit_capsule(cv, L, x, y - h * .9, x, y - h * .96, hw * .1, c)
    lit_ellipse(cv, L, x, y - h * .975, hw * .14, h * .024, c)
    # endpin spike
    cv.capsule(x, by0, x, y, lw(cv, h * .008), STEEL)
    # varnish glint on the upper bout
    cv.ellipse(x - hw * .45, by0 - (by0 - by1) * .78, hw * .1, h * .05, lighter(c, .5), alpha=.5)
    if not bass:
        # bow: long thin dark stick with a pale hair ribbon, leaning across the body
        bx0, by0_, bx1, by1_ = x - hw * 1.0, y - h * .02, x + hw * .95, y - h * .78
        cv.capsule(bx0, by0_, bx1, by1_, lw(cv, h * .008, .6), (70, 40, 25))
        cv.capsule(bx0 + hw * .06, by0_ - h * .012, bx1 - hw * .02, by1_ + h * .03, lw(cv, h * .005, .45), (240, 235, 220))
        cv.poly(quad(bx0 - hw * .02, by0_ - h * .03, bx0 + hw * .1, by0_ + h * .0), (30, 28, 30))


@concept("flute", height=.09, aspect=6.5, row="front", setting="room",
         synonyms=["piccolo", "transverse flute", "recorder", "fife"], default_color=SILVER)
def draw_flute(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    c = color_of(inst)
    f = facing(inst)
    X = lambda d: x + f * d * w
    cy = y - h * .5
    r = lw(cv, h * .17)
    if inst.word in ("recorder",):
        # rule: a recorder is a wooden/plastic flute with a beak mouthpiece and plain finger holes
        c = color_of(inst, WOOD) if not given(inst) else c
    # rule: flute = long thin silver tube with a row of key pads; the embouchure plate bulges near one end
    lit_capsule(cv, L, X(-.5) + f * r, cy, X(.5) - f * r, cy, r, c)
    cv.capsule(X(-.5) + f * r, cy - r * .45, X(.5) - f * r, cy - r * .45, lw(cv, r * .22), lighter(c, .45), alpha=.7)
    cv.ellipse(X(-.36), cy - r * .4, r * 1.4, r * .9, L.shade(c, 0, -.6, .8))
    cv.ellipse(X(-.36), cy - r * .5, r * .55, r * .35, INK)
    for k in range(7):
        kx = X(-.12 + k * .075)
        cv.ellipse(kx, cy - r * .55, r * .75, r * .62, L.shade(lighter(c, .15), 0, -.8, .6))
        cv.ellipse(kx, cy - r * .55, r * .35, r * .3, darker(c, .65))
    # joints
    for d in (-.25, .3):
        cv.capsule(X(d), cy - r, X(d), cy + r, lw(cv, h * .03), darker(c, .75))


@concept("accordion", height=.42, aspect=1.25, row="front", setting="room",
         synonyms=["squeezebox", "concertina", "button accordion", "piano accordion"], default_color=(200, 40, 45))
def draw_accordion(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    c = color_of(inst)
    top, bot = y - h, y
    # rule: accordion = two end boxes + a pleated bellows of alternating light/dark folds between them;
    # piano keys on the right box make it instantly readable
    lb0, lb1 = x - w * .5, x - w * .26
    rb0, rb1 = x + w * .22, x + w * .5
    n = 7
    for i in range(n):
        x0 = lb1 + (rb0 - lb1) * i / n
        x1 = lb1 + (rb0 - lb1) * (i + 1) / n
        xm = (x0 + x1) / 2
        cv.poly([(x0, top + h * .05), (xm, top), (xm, bot), (x0, bot - h * .05)], L.shade(darker(c, .8), -1, 0, .6))
        cv.poly([(xm, top), (x1, top + h * .05), (x1, bot - h * .05), (xm, bot)], L.shade(darker(c, .8), 1, 0, .6))
        cv.capsule(xm, top + h * .02, xm, bot - h * .02, lw(cv, h * .008), lighter(c, .5), alpha=.7)
    # left box with bass buttons
    cv.poly(rrect(lb0, top + h * .02, lb1, bot - h * .02, h * .04), L.shade(c, -.2, -.2, .95))
    for i in range(3):
        for j in range(4):
            cv.ellipse(lb0 + (lb1 - lb0) * (.28 + .22 * i), top + h * (.2 + .18 * j), lw(cv, h * .03), lw(cv, h * .03), WHITE)
    # right box with keyboard
    cv.poly(rrect(rb0, top + h * .02, rb1, bot - h * .02, h * .04), L.shade(c, .2, -.2, .95))
    kx0, kx1 = rb0 + (rb1 - rb0) * .45, rb1 - (rb1 - rb0) * .08
    cv.poly(quad(kx0, top + h * .08, kx1, bot - h * .08), WHITE)
    nk = 8
    for k in range(1, nk):
        ky = top + h * .08 + (h * .84) * k / nk
        cv.capsule(kx0, ky, kx1, ky, lw(cv, h * .005, .4), (150, 150, 150))
        if k % 7 not in (3, 0):
            cv.poly(quad(kx0, ky - h * .025, kx0 + (kx1 - kx0) * .55, ky + h * .025), INK)
    # straps hint
    cv.capsule(lb0 + w * .02, top + h * .1, lb0 + w * .02, bot - h * .1, lw(cv, h * .015), (90, 60, 40))


@concept("xylophone", height=.28, aspect=1.9, row="front", setting="room",
         synonyms=["glockenspiel", "marimba", "vibraphone"], default_color=(180, 120, 70))
def draw_xylophone(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    rainbow = [(225, 55, 50), (240, 140, 40), (245, 210, 50), (90, 180, 70), (60, 150, 220), (70, 90, 200), (150, 80, 190)]
    # rule: xylophone = a row of bars graduated in length (long on the left, short on the right) on two rails,
    # rainbow toy colours unless the prompt names one colour; two mallets resting on top
    n = 7
    x0, x1 = x - w * .46, x + w * .46
    bw = (x1 - x0) / n
    rail_top = lambda xx: y - h * (.42 - .14 * (xx - x0) / (x1 - x0))
    rail_bot = lambda xx: y - h * (.12 + .1 * (xx - x0) / (x1 - x0))
    frame = DARKWOOD if not given(inst) else darker(color_of(inst), .55)
    for rail in (rail_top, rail_bot):
        cv.capsule(x0 - bw * .2, rail(x0), x1 + bw * .2, rail(x1), lw(cv, h * .035), frame)
    for i in range(n):
        bx = x0 + bw * (i + .5)
        top = y - h * (.88 - .42 * i / (n - 1))
        bot = y - h * (.02 + .12 * i / (n - 1))
        col = color_of(inst) if given(inst) else rainbow[i]
        if given(inst):
            col = mix(col, (255, 255, 255), .08 * (i % 2))
        cv.poly(rrect(bx - bw * .4, top, bx + bw * .4, bot, bw * .12), L.shade(col, -.1, -.2, .95))
        cv.capsule(bx - bw * .22, top + h * .05, bx - bw * .22, bot - h * .05, lw(cv, bw * .07), lighter(col, .35), alpha=.6)
        for rail in (rail_top, rail_bot):
            cv.ellipse(bx, rail(bx), lw(cv, bw * .07), lw(cv, bw * .07), SILVER)
    # mallets crossing in front
    for (ax, ay), (bx, by), hc in (((x - w * .1, y - h * .05), (x + w * .28, y - h * .62), (230, 60, 60)),
                                   ((x + w * .05, y - h * .02), (x + w * .38, y - h * .4), (60, 120, 220))):
        cv.capsule(ax, ay, bx, by, lw(cv, h * .02), (225, 190, 130))
        lit_ellipse(cv, L, bx, by, h * .07, h * .07, hc)


# ================================================================ tools
@concept("hammer", height=.33, aspect=.66, row="front", setting="table",
         synonyms=["claw hammer", "mallet", "sledgehammer", "sledge hammer", "gavel"], default_color=(176, 114, 58))
def draw_hammer(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    f = facing(inst)
    X = lambda d: x + f * d * w
    c = color_of(inst)
    hr = lw(cv, h * .085)   # rule: chunky handle so a prompt colour on it dominates the steel head
    # rule: hammer = upright handle with a T-shaped steel head: flat striking face on one side, split curved claw on
    # the other (the claw is what says "hammer" rather than "mallet" or "axe")
    lit_capsule(cv, L, x, y - hr, x, y - h * .8, hr, c)
    cv.capsule(x, y - h * .06, x, y - h * .32, hr * 1.1, darker(c, .75))   # rule: darker grip wrap on the lower handle
    if inst.word in ("mallet", "gavel"):
        lit_capsule(cv, L, X(-.42), y - h * .87, X(.42), y - h * .87, h * .13, DARKWOOD if inst.word == "gavel" else WOOD)
        for s in (-.42, .42):
            cv.ellipse(X(s), y - h * .87, h * .05, h * .13, L.shade(DARKWOOD, f * s, 0, .8))
        return
    st = STEEL
    # striking side: neck + face
    cv.poly([(X(0), y - h * .97), (X(.3), y - h * .95), (X(.3), y - h * .8), (X(0), y - h * .77)], hcyl_shade(L, st, y - h * .87, h * .1))
    cv.poly(rrect(X(.28), y - h * 1.0, X(.5), y - h * .74, h * .03), hcyl_shade(L, lighter(st, .1), y - h * .87, h * .13))
    # claw: tapering, curving down, with a dark V split
    claw_top = [(X(0), y - h * .98), (X(-.18), y - h * .97), (X(-.34), y - h * .92), (X(-.5), y - h * .8)]
    claw_bot = [(X(-.44), y - h * .76), (X(-.3), y - h * .82), (X(-.15), y - h * .8), (X(0), y - h * .77)]
    cv.poly(claw_top + claw_bot, hcyl_shade(L, st, y - h * .88, h * .1))
    cv.capsule(X(-.18), y - h * .875, X(-.44), y - h * .79, lw(cv, h * .015), DARKSTEEL)
    # collar where the handle goes in
    cv.poly(rrect(X(-.08), y - h * 1.0, X(.08), y - h * .74, h * .02), L.shade(st, 0, -.3, .9))
    # rule: polished steel catches a bright line along the top of the head; varnished wood a long streak down the
    # handle; a soft contact shadow grounds it
    cv.capsule(X(-.4), y - h * .955, X(.46), y - h * .96, lw(cv, h * .012, .45), (250, 252, 255), alpha=.7)
    sxd = 1 if L.d[0] >= 0 else -1
    cv.capsule(x + sxd * hr * .4, y - h * .35, x + sxd * hr * .4, y - h * .76, lw(cv, hr * .22, .45), lighter(c, .5), alpha=.6)
    cv.ellipse(x + w * .05, y - h * .005, w * .3, h * .025, (0, 0, 0), alpha=.2)


@concept("axe", height=.75, aspect=.55, row="front", setting="field",
         synonyms=["ax", "hatchet", "tomahawk", "battle axe", "battleaxe", "fire axe", "lumberjack axe"], default_color=STEEL)
def draw_axe(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    f = facing(inst)
    X = lambda d: x + f * d * w
    c = color_of(inst)
    hx0, hx1 = X(-.04), X(-.1)
    # rule: axe = long wooden haft with a wedge head whose curved cutting edge flares wide; bright edge bevel
    lit_capsule(cv, L, hx0, y - h * .02, hx1, y - h * .9, lw(cv, h * .04), WOOD)
    cv.ellipse(hx0 + f * h * .01, y - h * .03, lw(cv, h * .05), lw(cv, h * .03), DARKWOOD)   # knob at the butt
    hy = y - h * .82
    head = [(X(-.17), y - h * .95), (X(.08), y - h * .93), (X(.3), y - h * 1.0), (X(.42), y - h * .98),
            (X(.48), y - h * .86), (X(.46), y - h * .72), (X(.38), y - h * .64), (X(.28), y - h * .66),
            (X(.08), y - h * .76), (X(-.17), y - h * .76)]
    if inst.word == "battle axe" or inst.word == "battleaxe":
        mir = [(2 * hx1 - px, py) for px, py in head]
        cv.poly(mir, hcyl_shade(L, c, hy, h * .15))
    cv.poly(head, hcyl_shade(L, c, hy, h * .15))
    edge = [(X(.4), y - h * .99), (X(.48), y - h * .86), (X(.46), y - h * .72), (X(.37), y - h * .645)]
    chain(cv, edge, lw(cv, h * .018), lighter(STEEL, .55))
    # haft top pokes through the eye
    cv.ellipse(hx1, y - h * .955, lw(cv, h * .03), lw(cv, h * .015), DARKWOOD)


@concept("shovel", height=1.1, aspect=.3, row="front", setting="field",
         synonyms=["spade", "garden spade", "snow shovel"], default_color=(150, 156, 166))
def draw_shovel(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    c = color_of(inst)
    # rule: shovel = upright: D-grip handle on top, long wooden shaft, broad pointed metal blade at the bottom
    bt = y - h * .4
    sr = lw(cv, h * .022)
    lit_capsule(cv, L, x, bt, x, y - h * .86, sr, WOOD)
    # D-grip
    d = arc_pts(x, y - h * .91, w * .32, h * .07, 0, 2 * math.pi, 16)
    chain(cv, d + [d[0]], sr * .9, RUBBER, L)
    # socket
    cv.poly([(x - sr * 1.4, bt - h * .07), (x + sr * 1.4, bt - h * .07), (x + w * .2, bt + h * .01), (x - w * .2, bt + h * .01)], L.shade(darker(c, .8), 0, -.3, .9))
    if inst.word == "snow shovel":
        blade = [(x - w * .5, bt), (x + w * .5, bt), (x + w * .5, y), (x - w * .5, y)]
    else:
        blade = [(x - w * .46, bt), (x + w * .46, bt), (x + w * .44, y - h * .12), (x + w * .2, y - h * .03), (x, y),
                 (x - w * .2, y - h * .03), (x - w * .44, y - h * .12)]
    cv.poly(blade, cyl_shade(L, c, x, w * .5))
    cv.capsule(x, bt + h * .03, x, y - h * .06, lw(cv, w * .04), lighter(c, .3), alpha=.6)   # center rib
    cv.capsule(x - w * .46, bt, x + w * .46, bt, lw(cv, h * .012), darker(c, .7))   # rolled top step


# ================================================================ home
@concept("bookshelf", height=1.8, aspect=.68, row="mid", setting="room", on_top=1.0,
         synonyms=["bookcase", "book shelf", "bookshelves", "shelf of books", "library shelf"],
         plurals={"bookshelf": "bookshelves"}, default_color=(140, 88, 48))
def draw_bookshelf(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    c = hazed(ctx, inst, color_of(inst))
    rng = inst.rng
    x0, x1, top = x - w / 2, x + w / 2, y - h
    t = max(U(cv) * 1.2, w * .06)
    # rule: bookshelf = wooden frame + dark back + 4 shelves packed with upright books of varied height and bright spines
    lit_box(cv, L, x0, top, x1, y, h * .04, c, 1 if L.d[0] >= 0 else -1)
    cv.poly(quad(x0 + t, top + t, x1 - t, y - t), darker(c, .45))
    n = 4
    sh = (h - 2 * t) / n
    spines = [(190, 50, 45), (50, 90, 160), (60, 130, 70), (225, 180, 60), (120, 60, 130), (230, 225, 210), (40, 40, 50), (200, 110, 50)]
    for s in range(n):
        sb = top + t + sh * (s + 1)
        bx = x0 + t + U(cv) * .3
        while bx < x1 - t - U(cv):
            bw = max(U(cv) * .9, w * rng.uniform(.045, .085))
            if bx + bw > x1 - t:
                break
            bh = sh * rng.uniform(.62, .9)
            col = hazed(ctx, inst, spines[rng.randrange(len(spines))])
            if rng.random() < .1 and bx + bh < x1 - t:   # rule: occasional book lying flat breaks the picket-fence look
                cv.poly(quad(bx, sb - bw * 1.3, bx + bh, sb - t * .2), L.shade(col, 0, -.5, .85))
                bx += bh + U(cv) * .4
                continue
            cv.poly(quad(bx, sb - bh, bx + bw, sb - t * .2), L.shade(col, -.2, 0, .95))
            cv.capsule(bx + bw * .15, sb - bh * .8, bx + bw * .85, sb - bh * .8, lw(cv, bh * .03, .4), lighter(col, .5), alpha=.7)
            bx += bw + U(cv) * rng.choice((0, .25, .5))
        cv.poly(quad(x0 + t * .5, sb - t * .2, x1 - t * .5, sb + t * .8), L.shade(c, 0, -.6, .8))


@concept("wardrobe", height=1.95, aspect=.6, row="mid", setting="room", on_top=1.0,
         synonyms=["armoire", "closet", "cupboard", "cabinet", "dresser", "chest of drawers"], default_color=(150, 95, 55))
def draw_wardrobe(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    c = hazed(ctx, inst, color_of(inst))
    x0, x1, top = x - w / 2, x + w / 2, y - h
    side = 1 if L.d[0] >= 0 else -1
    legs = h * .05
    for lx in (x0 + w * .08, x1 - w * .08):
        cv.poly(quad(lx - w * .03, y - legs, lx + w * .03, y), darker(c, .5))
    lit_box(cv, L, x0, top + h * .03, x1, y - legs, h * .05, c, side)
    # crown moulding
    cv.poly(quad(x0 - w * .03, top, x1 + w * .03, top + h * .04), L.shade(c, 0, -.6, .8))
    drawers = inst.word in ("dresser", "chest of drawers")
    if drawers:
        # rule: a dresser is a stack of wide drawers with two knobs each
        for k in range(4):
            d0 = top + h * .07 + (h * .86) * k / 4
            cv.poly(rrect(x0 + w * .06, d0 + h * .015, x1 - w * .06, d0 + h * .2, w * .02), L.shade(lighter(c, .08), 0, -.2, .95))
            for kx in (x - w * .22, x + w * .22):
                cv.ellipse(kx, d0 + h * .11, lw(cv, w * .03), lw(cv, w * .03), GOLD)
        return
    # rule: wardrobe = tall box with two tall doors (raised panels) meeting in the middle, two knobs at the seam
    for s in (-1, 1):
        dx0, dx1 = (x0 + w * .06, x - w * .015) if s < 0 else (x + w * .015, x1 - w * .06)
        cv.poly(quad(dx0, top + h * .08, dx1, y - legs - h * .1), L.shade(lighter(c, .06), 0, 0, 1))
        cv.poly(quad(dx0 + w * .05, top + h * .13, dx1 - w * .05, top + h * .45), L.shade(darker(c, .85), 0, .2, .9))
        cv.poly(quad(dx0 + w * .05, top + h * .5, dx1 - w * .05, y - legs - h * .16), L.shade(darker(c, .85), 0, .2, .9))
        cv.ellipse(x + s * w * .06, y - h * .5, lw(cv, w * .03), lw(cv, w * .03), GOLD)
    cv.poly(quad(x0 + w * .06, y - legs - h * .09, x1 - w * .06, y - legs - h * .02), L.shade(darker(c, .9), 0, -.2, .9))


@concept("rug", height=.32, aspect=3.0, row="front", setting="room", on_top=.45,
         synonyms=["carpet", "persian rug", "doormat", "mat", "area rug", "door mat"], default_color=(160, 38, 44))
def draw_rug(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    c = color_of(inst)
    # rule: a rug lies flat, so it is a trapezoid in perspective (far edge narrower) with a contrasting border,
    # a central medallion and white fringe on the short ends
    def P(u, v):      # u -1..1 across, v 0 (near) .. 1 (far)
        half = w * .5 * (1 - .14 * v)
        return (x + u * half * .94, y - h * .08 - v * h * .84)
    if (inst.word or "").startswith("picnic"):
        # rule (language shift 3): a picnic blanket = gingham spread flat on the grass: crossing bands of the colour
        # over white, darker where two bands cross (it drew a stack of folded towels in a living room)
        light = (248, 246, 240)
        mid = tuple(int((a + b) / 2) for a, b in zip(c, light))
        nu, nv = 8, 6
        for i in range(nu):
            for j in range(nv):
                u0, u1 = -1 + 2 * i / nu, -1 + 2 * (i + 1) / nu
                v0, v1 = j / nv, (j + 1) / nv
                col = c if (i % 2 and j % 2) else mid if (i % 2 or j % 2) else light
                cv.poly([P(u0, v0), P(u1, v0), P(u1, v1), P(u0, v1)], L.shade(col, 0, -1, .3))
        return
    border = (235, 215, 160) if sum(c) < 500 else (70, 50, 110)
    inner = darker(c, .8)
    cv.poly([P(-1, 0), P(1, 0), P(1, 1), P(-1, 1)], L.shade(border, 0, -1, .3))
    cv.poly([P(-.9, .1), P(.9, .1), P(.9, .9), P(-.9, .9)], L.shade(c, 0, -1, .3))
    cv.poly([P(-.82, .2), P(.82, .2), P(.82, .8), P(-.82, .8)], L.shade(inner, 0, -1, .3), alpha=.35)
    # medallion
    cv.poly([P(0, .12), P(.35, .5), P(0, .88), P(-.35, .5)], L.shade(border, 0, -1, .3))
    cv.poly([P(0, .28), P(.2, .5), P(0, .72), P(-.2, .5)], L.shade(c, 0, -1, .3))
    for u in (-.62, .62):
        cv.poly([P(u, .3), P(u + .1, .5), P(u, .7), P(u - .1, .5)], L.shade(border, 0, -1, .3))
    # fringe on the short (left/right) ends
    for s in (-1, 1):
        for k in range(7):
            v = .05 + .9 * k / 6
            a = P(s, v)
            cv.capsule(a[0], a[1], a[0] + s * w * .03, a[1], lw(cv, h * .015, .45), (245, 240, 225))


# language shift 3: a picnic blanket is its own thing (outdoors, flat gingham; 3D: cushion family kind "spread")
concept("picnic blanket", height=.3, aspect=3.0, row="front", setting="field", on_top=.3,
        synonyms=["picnic blankets", "picnic cloth", "picnic rug"], default_color=(196, 44, 48))(draw_rug)


@concept("puddle", height=.2, aspect=4.2, row="front", setting="field", on_top=.05, shadow=False,
         synonyms=["mud puddle", "rain puddle", "muddy puddle", "mud hole"])
def draw_puddle(cv, ctx, inst):
    """rule (night characters 2, puddle): a puddle is a flat lens of water on the ground in perspective - a darker
    wet lip, the sky colour inside (brown when muddy), a pale glint band and two thin ripple rings round whoever stands
    in it; a splashing one throws a crown of drops. It used to be the open-vocab white box."""
    x, y, w, h = inst.x, inst.y, inst.w, inst.h
    muddy = "mud" in (inst.word or "") or bool((getattr(inst, "attrs", None) or {}).get("muddy"))
    night = ctx.time == "night"
    if inst.color:
        water = color_of(inst)
    elif muddy:
        water = (118, 88, 58)
    else:
        water = (60, 72, 110) if night else (150, 184, 214)
    lip = darker(water, .55) if not muddy else (78, 58, 40)
    cy, rx, ry = y - h * .42, w * .5, h * .4
    # lip, then water a little inside it, lobed so it is not a perfect ellipse
    cv.ellipse(x, cy + ry * .12, rx, ry * 1.05, lip)
    cv.ellipse(x - rx * .35, cy - ry * .1, rx * .55, ry * .7, lip)
    cv.ellipse(x, cy + ry * .08, rx * .93, ry * .86, water)
    cv.ellipse(x - rx * .33, cy - ry * .1, rx * .5, ry * .6, water)
    hi = lighter(water, .35) if not night else lighter(water, .2)
    cv.capsule(x - rx * .55, cy - ry * .35, x - rx * .1, cy - ry * .45, lw(cv, h * .04, .5), hi)
    cv.capsule(x + rx * .2, cy + ry * .1, x + rx * .55, cy + ry * .05, lw(cv, h * .03, .5), hi, .7)
    at = getattr(inst, "attrs", None) or {}
    if at.get("stood_in"):
        for k, a in ((.28, .8), (.42, .5)):   # ripple rings round the one standing in it (placed at the middle)
            cv.ellipse(x, cy + ry * .1, rx * k, ry * k * 1.3, hi, 0, a * .55)
            cv.ellipse(x, cy + ry * .1, rx * k - lw(cv, h * .04, .5), ry * k * 1.3 - lw(cv, h * .03, .5), water, 0, a * .55)
    if at.get("splash"):
        def _splash():
            # a crown of drops thrown up and out round the feet, drawn after the splasher so it shows in front
            import random
            rng = random.Random(7)
            drop = mix(water, (255, 255, 255), .6) if not muddy else (150, 112, 78)
            for i in range(14):
                t = (i / 13) * 2 - 1
                side = 1 if t >= 0 else -1
                dx = side * rx * (.45 + .45 * abs(t)) * rng.uniform(.85, 1.05)
                dy = -(1.15 - abs(t)) * h * 1.6 * rng.uniform(.6, 1.0)
                r = lw(cv, h * rng.uniform(.07, .11), .7)
                cv.ellipse(x + dx, cy + dy, r, r * 1.3, drop)
        if _night_on_pud():
            inst.after_riders = _splash
        else:
            _splash()


def _night_on_pud():
    import os
    ev = dict(kv.split("=") for kv in os.environ.get("PYDRAW_EXP", "").split(",") if "=" in kv)
    return ev.get("puddle", "1") != "0"


@concept("pillow", height=.3, aspect=1.4, row="front", setting="room", on_top=.8,
         synonyms=["cushion", "throw pillow", "bed pillow", "sofa cushion"], default_color=(235, 230, 220))
def draw_pillow(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    c = color_of(inst)
    cy = y - h * .5
    # rule: pillow = puffy rounded square whose edges pinch in and whose corners poke out (stuffed-fabric silhouette)
    corners = [(x - w * .5, cy - h * .5), (x + w * .5, cy - h * .5), (x + w * .5, cy + h * .5), (x - w * .5, cy + h * .5)]
    pts = []
    for i in range(4):
        (ax, ay), (bx, by) = corners[i], corners[(i + 1) % 4]
        mx, my = (ax + bx) / 2, (ay + by) / 2
        # control point pulled toward the centre makes each edge a concave curve
        qx, qy = mx + (x - mx) * .22, my + (cy - my) * .22
        for k in range(10):
            t = k / 10
            px = (1 - t) ** 2 * ax + 2 * (1 - t) * t * qx + t * t * bx
            py = (1 - t) ** 2 * ay + 2 * (1 - t) * t * qy + t * t * by
            pts.append((px, py))
    # rule: soft fabric = a matte puffed gradient (no glossy white blob), a slightly darker dimple in the middle, a
    # piped cord seam running round the edge and a soft contact shadow
    cv.ellipse(x + w * .03, y - h * .02, w * .5, h * .1, (0, 0, 0), alpha=.2)
    sh = puff(L, c, x - w * .05, cy - h * .05, w * .5, h * .52)
    cv.poly(pts, lambda px, py: mix(scale(c, .92), sh(px, py), .65))
    cv.ellipse(x + w * .02, cy + h * .03, w * .2, h * .16, darker(c, .9), alpha=.4)
    piping = darker(c, .78) if sum(c) > 300 else lighter(c, .3)
    for a_, b_ in zip(pts, pts[1:] + pts[:1]):
        cv.capsule(a_[0], a_[1], b_[0], b_[1], lw(cv, h * .022, .6), piping)
    for cx_, cy_ in corners:   # rule: short creases run in from each corner
        cv.capsule(cx_ + (x - cx_) * .1, cy_ + (cy - cy_) * .1, cx_ + (x - cx_) * .3, cy_ + (cy - cy_) * .3, lw(cv, h * .02, .45), darker(c, .75), alpha=.6)
    if inst.word in ("cushion", "sofa cushion"):
        cv.ellipse(x, cy, lw(cv, h * .05), lw(cv, h * .05), darker(c, .7))   # rule: cushions get a centre button tuft


# ================================================================ produce
def lumpy(cx, cy, rx, ry, rng, k=.08, n=28):
    ph = [rng.uniform(0, 6.3) for _ in range(3)]
    return [(cx + math.cos(a) * rx * (1 + k * math.sin(3 * a + ph[0]) + k * .6 * math.sin(5 * a + ph[1])),
             cy + math.sin(a) * ry * (1 + k * math.sin(2 * a + ph[2])))
            for a in (2 * math.pi * i / n for i in range(n))]


@concept("potato", height=.065, aspect=1.45, row="front", setting="table",
         synonyms=["potatoes", "spud", "sweet potato", "yam", "jacket potato"], plurals={"potato": "potatoes"},
         default_color=(186, 140, 88))
def draw_potato(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    c = color_of(inst, (190, 95, 80) if inst.word in ("sweet potato", "yam") else None)
    if inst.word in ("sweet potato", "yam") and not given(inst):
        c = (178, 92, 70)
    cy = y - h * .5
    rng = inst.rng
    # rule: potato = lumpy, slightly flattened oval in dusty brown with a few dark "eyes" and speckles
    cv.poly(lumpy(x, cy, w * .49, h * .48, rng, .07), puff(L, c, x, cy, w * .5, h * .55))
    for _ in range(4):
        ex, ey = x + rng.uniform(-.3, .3) * w, cy + rng.uniform(-.3, .25) * h
        cv.ellipse(ex, ey, lw(cv, w * .03), lw(cv, h * .04), darker(c, .55))
    for _ in range(10):
        cv.ellipse(x + rng.uniform(-.4, .4) * w, cy + rng.uniform(-.35, .35) * h, lw(cv, w * .012, .4), lw(cv, w * .012, .4), darker(c, .75), alpha=.6)


def bulb_profile(top, bot, hw, neck=.06):
    """Onion/garlic: round belly, pointed neck on top, flat-ish root at the bottom. Returns [(y, half_width)] top->bottom."""
    out = []
    for i in range(21):
        t = i / 20            # 0 top .. 1 bottom
        if t < .3:
            ww = neck + (1 - neck) * (t / .3) ** 1.6 * .78
        else:
            s = (t - .3) / .7
            ww = .78 + .22 * math.sin(math.pi * s * .75) - (.55 * s ** 4)
        out.append((top + (bot - top) * t, hw * max(0.02, ww)))
    return out


@concept("onion", height=.09, aspect=1.5, row="front", setting="table",
         synonyms=["red onion", "white onion", "shallot", "yellow onion"], default_color=(205, 145, 75),
         implied_colors={"white onion": "white", "yellow onion": "yellow"},
         natural_colors={"yellow": (222, 172, 62), "white": (238, 232, 218)})
def draw_onion(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    c = color_of(inst)
    if inst.word == "red onion" and not given(inst):
        c = (140, 50, 95)
    # rule: onion = belly-round bulb tapering into a dry pointed neck, with meridian stripes and a root tuft;
    # beside it a halved onion shows its concentric white rings (the ring face is what says "onion" rather
    # than chestnut or garlic once the skin is brown)
    f = facing(inst)
    bx, bw = x - f * w * .2, w * .58
    prof = bulb_profile(y - h * .92, y - h * .06, bw * .5)
    lathe(cv, L, bx, prof, c)
    for s_ in (-.6, -.25, .25, .6):
        pts = [(bx + s_ * ww * .95, yy) for yy, ww in prof[3:-2]]
        chain(cv, pts, lw(cv, w * .01, .4), darker(c, .72), alpha=.7)
    cv.capsule(bx, y - h * .9, bx + w * .04, y - h, lw(cv, w * .025), darker(c, .65))
    for k in range(-2, 3):
        cv.capsule(bx + k * w * .025, y - h * .07, bx + k * w * .04, y, lw(cv, w * .01, .4), (215, 195, 150))
    # halved onion lying in front, cut face toward the viewer
    hx, hw_ = x + f * w * .28, w * .42
    flesh = (248, 242, 232) if inst.word != "red onion" and inst.color not in ("red", "purple") else (236, 200, 225)
    ring = (214, 212, 198) if flesh[1] > 220 else (170, 80, 130)   # rule: low-saturation ring lines stay out of the colour pull
    top_, bot_ = y - h * .62, y - h * .02
    prof2 = bulb_profile(top_, bot_, hw_ * .5)
    out = [(hx - ww, yy) for yy, ww in prof2] + [(hx + ww, yy) for yy, ww in reversed(prof2)]
    cv.poly(out, L.shade(c, 0, 0, 1))
    for kk, sc in enumerate((.9, .72, .54, .36, .18)):
        pr = bulb_profile(bot_ - (bot_ - top_) * sc * .98, bot_ - h * .01, hw_ * .5 * sc)
        pts = [(hx - ww, yy) for yy, ww in pr] + [(hx + ww, yy) for yy, ww in reversed(pr)]
        cv.poly(pts, ring if kk % 2 else L.shade(flesh, 0, 0, 1))


@concept("garlic", height=.065, aspect=.95, row="front", setting="table",
         synonyms=["garlic bulb", "garlic clove", "head of garlic"], default_color=(240, 234, 220))
def draw_garlic(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    c = color_of(inst)
    prof = bulb_profile(y - h * .95, y - h * .06, w * .5, .05)
    # rule: garlic = white bulb with bulging clove segments (curved purple-grey creases) and a stiff neck
    lathe(cv, L, x, prof, c)
    for s in (-.7, -.35, 0, .35, .7):
        pts = [(x + s * ww * .92, yy) for yy, ww in prof[4:-1]]
        chain(cv, pts, lw(cv, w * .014, .4), (170, 140, 165), alpha=.75)
    cv.capsule(x, y - h * .9, x, y - h, lw(cv, w * .035), darker(c, .8))
    for k in range(-2, 3):
        cv.capsule(x + k * w * .05, y - h * .07, x + k * w * .08, y - h * .005, lw(cv, w * .012, .4), (200, 185, 150))


@concept("bell pepper", height=.1, aspect=.95, row="front", setting="table",
         synonyms=["pepper", "capsicum", "sweet pepper", "chili pepper", "chili", "chilli", "chile", "jalapeno",
                   "hot pepper", "red pepper", "green pepper"],
         implied_colors={"jalapeno": "green", "green pepper": "green", "red pepper": "red"}, default_color=(215, 40, 35))
def draw_bell_pepper(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    c = color_of(inst)
    stem = (60, 125, 50)
    if inst.word in ("chili pepper", "chili", "chilli", "chile", "jalapeno", "hot pepper"):
        # rule: chili = long tapering curved pod hanging from a green cap, drawn diagonally
        f = facing(inst)
        X = lambda d: x + f * d * w
        pod = [(X(-.3), y - h * .78, h * .17), (X(-.05), y - h * .62, h * .16), (X(.18), y - h * .38, h * .12),
               (X(.34), y - h * .15, h * .06), (X(.38), y - h * .02, h * .015)]
        tube(cv, L, pod, c, 5)
        cv.ellipse(X(-.34), y - h * .8, h * .1, h * .14, L.shade(stem, 0, -.3, .9), rot=.6 * f)
        cv.capsule(X(-.38), y - h * .82, X(-.46), y - h * .98, lw(cv, h * .035), stem)
        return
    # rule: bell pepper = boxy, taller-than-round body built from three upright lobes (capsules) with deep dark
    # grooves between them, a bumpy lobed bottom, wide flat shoulders and a thick green stem on a star calyx;
    # vertical gloss streaks (not a round spot) keep it from reading as a tomato or apple
    top, bot = y - h * .78, y - h * .2
    rr = w * .2
    for dx, k in ((-.27, .8), (.27, .8), (0, 1.0)):
        r_ = rr * (1.12 if dx == 0 else 1.0)
        lit_capsule(cv, L, x + dx * w, top + (h * .04 if dx else 0), x + dx * w, bot - (h * .02 if dx else 0), r_,
                    scale(c, k) if k < 1 else c)
    for dx in (-.15, .15):   # grooves between lobes
        cv.capsule(x + dx * w, top - h * .02, x + dx * w * .95, bot + h * .1, lw(cv, w * .028, .6), darker(c, .55), alpha=.85)
    cv.capsule(x - w * .06, top + h * .02, x - w * .07, y - h * .45, lw(cv, w * .035, .5), lighter(c, .6), alpha=.7)
    cv.capsule(x + w * .3, top + h * .08, x + w * .3, y - h * .5, lw(cv, w * .02, .4), lighter(c, .45), alpha=.5)
    # shoulder dip + star calyx + thick stem
    cv.ellipse(x, top - h * .1, w * .26, h * .07, darker(c, .65))
    for a in range(5):
        ang = -math.pi / 2 + a * 2 * math.pi / 5
        cv.capsule(x, top - h * .1, x + math.cos(ang) * w * .2, top - h * .1 + math.sin(ang) * h * .06 + h * .02,
                   lw(cv, w * .04), L.shade(stem, 0, -.6, .7))
    chain(cv, spline([(x, top - h * .1), (x + w * .02, y - h * .97), (x + w * .15, y - h * 1.0)], 3), lw(cv, w * .07), stem, L)


@concept("eggplant", height=.085, aspect=2.4, row="front", setting="table",
         synonyms=["aubergine", "brinjal"], default_color=(78, 34, 92))
def draw_eggplant(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    f = facing(inst)
    X = lambda d: x + f * d * w
    c = color_of(inst)
    # rule: eggplant = glossy dark-purple teardrop lying on its side, fat end down/back, with a spiky green calyx
    # cap and stem on the narrow end
    body = [(X(.3), y - h * .62, h * .2), (X(.12), y - h * .55, h * .3), (X(-.12), y - h * .5, h * .42),
            (X(-.3), y - h * .48, h * .47)]
    sp = spline(body, 6)
    for a, b in zip(sp, sp[1:]):
        lit_capsule(cv, L, a[0], a[1], b[0], b[1], max(a[2], b[2]), c)
    cv.ellipse(X(-.2), y - h * .1, w * .25, h * .07, (0, 0, 0), alpha=.2)
    # rule: glossy skin = a long soft highlight along the top plus a small sharp specular, and a cool rim reflection
    cv.capsule(X(-.25), y - h * .78, X(.1), y - h * .72, lw(cv, h * .07), lighter(c, .45), alpha=.5)
    cv.ellipse(X(-.16), y - h * .76, h * .06, h * .035, (255, 255, 255), alpha=.8)
    cv.capsule(X(-.4), y - h * .2, X(-.05), y - h * .14, lw(cv, h * .03), lighter(c, .25), alpha=.35)
    cap = (60, 120, 55)
    for k in range(5):
        a = -1.0 + k * .5
        cv.poly([(X(.36), y - h * .62), (X(.36) - f * math.cos(a) * h * .35 - f * h * .1, y - h * .62 + math.sin(a) * h * .3),
                 (X(.38), y - h * .62 + math.sin(a) * h * .12)], L.shade(cap, 0, -.2, .9))
    lit_ellipse(cv, L, X(.36), y - h * .62, h * .14, h * .2, cap)
    lit_capsule(cv, L, X(.38), y - h * .62, X(.5), y - h * .78, lw(cv, h * .06), (110, 140, 70))


@concept("cucumber", height=.055, aspect=4.0, row="front", setting="table",
         synonyms=["zucchini", "courgette", "pickle", "gherkin"], default_color=(55, 120, 50))
def draw_cucumber(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    c = color_of(inst)
    if inst.word in ("pickle", "gherkin") and not given(inst):
        c = (120, 140, 55)
    rng = inst.rng
    # rule: cucumber = long dark-green capsule with pale stripes and bumps, plus one pale cut slice with seeds
    # leaning against its end (the slice tells it from a zucchini or a green stick)
    sl = inst.word not in ("pickle", "gherkin", "zucchini", "courgette")
    x1 = x + w * (.28 if sl else .5)
    x0 = x - w * .5
    r = h * .45
    lit_capsule(cv, L, x0 + r, y - r, x1 - r * .6, y - r * 1.02, r, c)
    for k in (-.4, 0, .4):
        cv.capsule(x0 + r * 1.3, y - r + k * r * .8, x1 - r * 1.3, y - r + k * r * .8, lw(cv, r * .1, .4), lighter(c, .35), alpha=.5)
    for _ in range(10):
        cv.ellipse(rng.uniform(x0 + r, x1 - r), y - r + rng.uniform(-.6, .4) * r, lw(cv, r * .08, .4), lw(cv, r * .08, .4), lighter(c, .5), alpha=.8)
    if sl:
        sx = x + w * .4
        cv.ellipse(sx, y - h * .5, w * .075, h * .5, darker(c, .9))
        cv.ellipse(sx, y - h * .5, w * .065, h * .43, (205, 225, 150))
        cv.ellipse(sx, y - h * .5, w * .035, h * .24, (225, 235, 185))
        for k in range(6):
            a = k * math.pi / 3
            cv.ellipse(sx + math.cos(a) * w * .025, y - h * .5 + math.sin(a) * h * .17, lw(cv, w * .006, .4), lw(cv, h * .04, .4), (240, 240, 210))


@concept("avocado", height=.11, aspect=.8, row="front", setting="table",
         synonyms=["avocado half", "halved avocado", "guacamole"], default_color=(50, 85, 35))
def draw_avocado(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    skin = color_of(inst)
    # rule: avocado = cut half seen face-on: pear outline of dark skin, pale yellow-green flesh, big brown pit low down

    def outline_pts(s):
        pts = []
        for i in range(41):
            t = i / 40
            a = math.pi * 2 * t
            # pear: radius larger at the bottom
            cy = y - h * .5
            px = math.sin(a)
            py = -math.cos(a)
            k = .62 + .38 * (1 + py) / 2 if py > 0 else .62 - .14 * (-py)   # bottom wide, top narrow
            pts.append((x + px * w * .5 * s * (k + .28), cy + py * h * .5 * s))
        return pts
    cv.poly(outline_pts(1.0), L.shade(skin, 0, 0, 1))
    cy = y - h * .5
    flesh_out, flesh_in = (165, 195, 80), (232, 230, 150)
    pts = outline_pts(.88)
    cv.poly(pts, lambda px, py: mix(flesh_in, flesh_out, min(1, math.hypot((px - x) / (w * .45), (py - cy - h * .1) / (h * .45)) ** 2)))
    lit_ellipse(cv, L, x, y - h * .36, w * .22, h * .2, (130, 80, 40))


@concept("mango", height=.1, aspect=1.35, row="front", setting="table",
         synonyms=["mangoes", "mangos"], plurals={"mango": "mangoes"}, default_color=(240, 170, 50))
def draw_mango(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    f = facing(inst)
    cy = y - h * .5
    # rule: mango = kidney-shaped oval with a green -> yellow -> red blush gradient and a tiny stem at the shoulder
    pts = []
    for i in range(40):
        a = 2 * math.pi * i / 40
        bump = 1 - .12 * max(0, -math.sin(a)) * max(0, math.cos(a) * f)   # flattened belly on one side (kidney)
        pts.append((x + math.cos(a) * w * .48 * bump, cy + math.sin(a) * h * .47 * (1 + .08 * math.cos(a) * f)))
    if given(inst):
        col = lambda px, py: color_of(inst)
    else:
        g, ye, rd = (120, 170, 60), (245, 190, 50), (225, 80, 50)

        def col(px, py):
            t = max(0, min(1, ((px - x) * f / w + .5) * .8 + (cy - py) / h * .4))
            return mix(g, ye, t * 2) if t < .5 else mix(ye, rd, (t - .5) * 2)
    base_pts = pts
    sh = puff(L, (255, 255, 255), x, cy, w * .52, h * .55)
    cv.poly(base_pts, lambda px, py: tuple(min(255, a * b / 255) for a, b in zip(col(px, py), sh(px, py))))
    cv.ellipse(x - f * w * .12, cy - h * .2, w * .12, h * .08, (255, 245, 210), alpha=.35)
    cv.capsule(x - f * w * .32, cy - h * .38, x - f * w * .38, cy - h * .52, lw(cv, h * .04), (100, 75, 40))
    cv.ellipse(x - f * w * .22, cy - h * .5, w * .12, h * .06, LEAF, rot=f * -.3)


@concept("coconut", height=.12, aspect=1.65, row="front", setting="beach",
         synonyms=["coconuts"], default_color=(120, 78, 45))
def draw_coconut(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    c = color_of(inst)
    rng = inst.rng
    # rule: coconut = hairy brown ball with three dark "eyes", plus a cracked-open half showing the white meat
    r = h * .48
    bx, by = x - w * .2, y - r
    lit_ellipse(cv, L, bx, by, r, r, c)
    for _ in range(14):
        a = rng.uniform(0, 6.28)
        rr = rng.uniform(.2, .85) * r
        sx, sy = bx + math.cos(a) * rr, by + math.sin(a) * rr
        cv.capsule(sx, sy, sx + rng.uniform(-1, 1) * r * .25, sy + rng.uniform(.05, .3) * r, lw(cv, r * .03, .4), darker(c, .6), alpha=.7)
    for k in range(3):
        a = -math.pi / 2 + (k - 1) * .45
        cv.ellipse(bx + r * .3 + math.cos(a) * r * .22, by - r * .2 + math.sin(a) * r * .2 + r * .25, lw(cv, r * .08), lw(cv, r * .1), darker(c, .35))
    # half in front, cut face tilted toward the viewer
    hr = h * .36
    hx, hy = x + w * .28, y - hr * .75
    cv.poly(arc_pts(hx, hy, hr, hr * .85, 0, math.pi, 14), L.shade(darker(c, .9), 0, .4, .8))
    cv.ellipse(hx, hy, hr, hr * .5, (250, 248, 240))
    cv.ellipse(hx, hy, hr * .78, hr * .36, (232, 226, 210))
    cv.ellipse(hx, hy, hr * .78, hr * .36, (210, 205, 195), alpha=.3)


# ================================================================ symbols
@concept("arrow", height=.4, aspect=1.6, row="front", setting="studio",
         synonyms=["arrow sign", "arrow symbol", "direction arrow", "pointing arrow"], default_color=(220, 50, 50))
def draw_arrow(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    f = facing(inst)
    X = lambda d: x + f * d * w
    c = color_of(inst)
    cy = y - h * .5
    # rule: arrow = bold block arrow pointing the facing direction: thick shaft + wide triangular head, drawn as a
    # glossy bevelled tile (an even bevel on every edge, a vertical gradient face) standing on a soft shadow
    pts = [(X(-.5), cy - h * .18), (X(.08), cy - h * .18), (X(.08), cy - h * .48), (X(.5), cy), (X(.08), cy + h * .48),
           (X(.08), cy + h * .18), (X(-.5), cy + h * .18)]
    if f < 0:
        pts = pts[::-1]
    from .shapes import plate
    plate(cv, L, pts, c, h * .05)


@concept("musical note", height=.4, aspect=.85, row="front", setting="studio",
         synonyms=["music note", "musical notes", "music notes", "eighth note", "quaver", "melody"], default_color=INK)
def draw_musical_note(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    c = color_of(inst)
    sr = max(U(cv) * .9, h * .045)
    if inst.word in ("musical notes", "music notes", "melody"):
        # rule: plural "notes" = two beamed eighth notes (the ♫ glyph)
        for hx in (x - w * .3, x + w * .22):
            hy = y - h * .14 + (0 if hx < x else -h * .1)
            cv.ellipse(hx, hy, w * .2, h * .12, c, rot=-.4)
            cv.capsule(hx + w * .17, hy - h * .03, hx + w * .17, hy - h * .72, sr, c)
        cv.poly([(x - w * .13 - sr, y - h * .88), (x + w * .39 + sr, y - h * .98), (x + w * .39 + sr, y - h * .8), (x - w * .13 - sr, y - h * .7)], c)
        return
    # rule: single note = tilted oval head, tall stem rising from its right side, and a curling flag
    hx, hy = x - w * .15, y - h * .15
    cv.ellipse(hx, hy, w * .3, h * .14, c, rot=-.4)
    sx = hx + w * .26
    cv.capsule(sx, hy - h * .04, sx, y - h * .97, sr, c)
    flag = [(sx, y - h * .97), (sx + w * .18, y - h * .82), (sx + w * .3, y - h * .62), (sx + w * .2, y - h * .45)]
    chain(cv, spline(flag, 4), sr * 1.3, c)
    cv.poly([(sx, y - h * .97), (sx + w * .2, y - h * .8), (sx + w * .26, y - h * .62), (sx, y - h * .72)], c)


@concept("lightning bolt", height=.5, aspect=.6, row="front", setting="studio",
         synonyms=["thunderbolt", "lightning symbol", "zigzag bolt", "electric bolt", "bolt of lightning"],
         default_color=(250, 205, 40))
def draw_lightning_bolt(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    c = color_of(inst)
    # rule: lightning bolt = the classic two-step zigzag: wide slanted top block, a step back, a sharp point at bottom
    pts = [(x + w * .05, y - h), (x + w * .45, y - h), (x + w * .15, y - h * .58), (x + w * .42, y - h * .58),
           (x - w * .3, y), (x - w * .05, y - h * .45), (x - w * .35, y - h * .45)]
    d = max(U(cv), h * .04)
    cv.poly([(px + d * .6, py + d * .6) for px, py in pts], darker(c, .6))
    cv.poly(pts, L.shade(c, 0, 0, 1))
    cv.poly([(x + w * .1, y - h * .96), (x + w * .36, y - h * .96), (x + w * .12, y - h * .62), (x - w * .22, y - h * .49)], lighter(c, .4), alpha=.5)
    if night(ctx):
        cv.ellipse(x, y - h * .5, w * .8, h * .6, c, alpha=.12)


def crescent_pts(cx, cy, R, f=1, k=.82, off=.42, tilt=-.35, n=24):
    """Outer circle minus an offset inner circle: returns the crescent outline (horns opening toward f)."""
    a = tilt if f > 0 else math.pi - tilt
    c2 = (cx + math.cos(a) * R * off, cy + math.sin(a) * R * off)
    R2 = R * k
    d = R * off
    aa = (R * R - R2 * R2 + d * d) / (2 * d)
    hh = math.sqrt(max(0.0, R * R - aa * aa))
    b1 = math.atan2(hh, aa)
    b2 = math.atan2(hh, d - aa)
    pts = [(cx + R * math.cos(a + b1 + (2 * math.pi - 2 * b1) * i / n), cy + R * math.sin(a + b1 + (2 * math.pi - 2 * b1) * i / n)) for i in range(n + 1)]
    pts += [(c2[0] + R2 * math.cos(a + math.pi + b2 - 2 * b2 * i / n), c2[1] + R2 * math.sin(a + math.pi + b2 - 2 * b2 * i / n)) for i in range(1, n)]
    return pts


@concept("crescent moon", height=.5, aspect=.9, row="front", setting="studio",
         synonyms=["crescent", "moon shape", "half moon", "crescent shape", "moon symbol"],
         default_color=(250, 222, 110))
def draw_crescent_moon(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    c = color_of(inst)
    f = facing(inst)
    R = h * .5
    cx, cy = x, y - R
    if night(ctx) or ctx.place in ("sky", "space"):
        for i in range(5):
            cv.ellipse(cx, cy, R * (1.5 - i * .1), R * (1.5 - i * .1), c, alpha=.05)
    if inst.word == "full moon":
        # rule: full moon = pale disc with soft grey maria blotches
        lit_ellipse(cv, L, cx, cy, R, R, c)
        for dx, dy, rr in ((-.3, -.2, .25), (.25, .15, .2), (-.05, .35, .15), (.3, -.3, .12)):
            cv.ellipse(cx + dx * R, cy + dy * R, rr * R, rr * R, darker(c, .8), alpha=.6)
        return
    if inst.word == "half moon":
        # rule: half moon = a D-shaped half disc
        cv.poly(arc_pts(cx, cy, R, R, -math.pi / 2, math.pi / 2, 16) if f < 0 else arc_pts(cx, cy, R, R, math.pi / 2, math.pi * 1.5, 16), L.shade(c, 0, 0, 1))
        return
    # rule: crescent = outer disc minus an offset disc, horns pointing toward the facing side, slightly tilted
    pts = crescent_pts(cx - f * R * .1, cy, R, f)
    cv.poly(pts, L.shade(c, 0, 0, 1))
    cv.poly(crescent_pts(cx - f * R * .16, cy - R * .04, R * .8, f, .8, .5), lighter(c, .3), alpha=.35)


@concept("cloud", height=1.0, aspect=1.8, row="sky", setting="sky", flying=True,
         synonyms=["fluffy cloud", "storm cloud", "rain cloud", "raincloud", "thundercloud", "cumulus", "cloud shape"],
         default_color=(250, 251, 255))
def draw_cloud(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    stormy = inst.word in ("storm cloud", "rain cloud", "raincloud", "thundercloud")
    c = color_of(inst, (120, 125, 140) if stormy else None)
    if stormy and not given(inst):
        c = (125, 130, 145)
    # rule: cloud = flat bottom + 3-4 overlapping puffs, biggest in the middle; lit white top, cool grey belly
    bot = y - h * .12
    puffs = [(-.3, .3, .2), (-.08, .5, .32), (.2, .42, .27), (.36, .26, .15)]
    belly = mix(c, (150, 165, 200), .35)
    for dx, cyk, rk in puffs:
        cv.ellipse(x + dx * w, bot - h * cyk, w * rk, h * cyk * 1.0, belly)
    cv.poly(rrect(x - w * .48, bot - h * .28, x + w * .48, bot, h * .14), belly)
    for dx, cyk, rk in puffs:
        cv.ellipse(x + dx * w - w * .015, bot - h * cyk - h * .05, w * rk * .9, h * cyk * .9, c)
    cv.poly(rrect(x - w * .44, bot - h * .3, x + w * .44, bot - h * .08, h * .1), c)
    if stormy:
        for k in range(5):   # rule: rain cloud = slanted rain streaks below
            rx = x - w * .3 + k * w * .15
            cv.capsule(rx, bot + h * .05, rx - w * .04, bot + h * .1 + h * .15, lw(cv, h * .015, .5), (120, 160, 220), alpha=.8)
        if inst.word == "thundercloud":
            cv.poly([(x, bot), (x + w * .06, bot), (x + w * .01, bot + h * .1), (x + w * .06, bot + h * .1), (x - w * .04, bot + h * .25), (x - w * .01, bot + h * .13), (x - w * .05, bot + h * .13)], (250, 210, 50))


# ================================================================ more tools
@concept("screwdriver", height=.15, aspect=1.0, row="front", setting="table",
         synonyms=["screw driver", "phillips screwdriver", "flathead screwdriver"], default_color=(220, 50, 45))
def draw_screwdriver(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    c = color_of(inst)
    f = facing(inst)
    # rule: screwdriver lies on a diagonal (like the pencil): an upright one read as a bottle/lighter to the judge.
    # Fat grooved coloured handle on the low end (~40% of the length), a long thin steel shaft, flat blade tip.
    ax, ay = x - f * w * .46, y - h * .06
    bx, by = x + f * w * .46, y - h * .94
    ux, uy = bx - ax, by - ay
    ln = math.hypot(ux, uy)
    ux, uy = ux / ln, uy / ln
    nx, ny = -uy, ux
    if ny > 0:
        nx, ny = -nx, -ny
    r = max(U(cv) * 2.2, h * .12)
    P = lambda t, k=0: (ax + ux * ln * t + nx * r * k, ay + uy * ln * t + ny * r * k)
    # handle: rounded butt, fat body, slight taper to the ferrule
    cv.ellipse(*P(.03), r * 1.0, r * 1.0, L.shade(darker(c, .9), nx * .4, ny * .4, .9))
    cv.poly([P(.03, 1.0), P(.36, .9), P(.36, -.9), P(.03, -1.0)], L.shade(c, nx * .4, ny * .4, .9))
    cv.poly([P(.05, .95), P(.34, .85), P(.34, .45), P(.05, .5)], lighter(c, .3), alpha=.7)
    for t in (.1, .18, .26):
        cv.poly([P(t, -.3), P(t + .05, -.3), P(t + .05, -.7), P(t, -.7)], darker(c, .65))
    cv.poly([P(.36, .65), P(.42, .5), P(.42, -.5), P(.36, -.65)], L.shade(darker(c, .8), nx * .4, ny * .4, .9))
    cv.poly([P(.42, .32), P(.45, .32), P(.45, -.32), P(.42, -.32)], L.shade(STEEL, nx, ny, .8))
    cv.poly([P(.45, .2), P(.93, .2), P(.93, -.2), P(.45, -.2)], L.shade(SILVER, nx * .6, ny * .6, .9))
    cv.poly([P(.93, .32), P(1.0, .3), P(1.0, -.3), P(.93, -.32)], L.shade(STEEL, nx * .6, ny * .6, .9))


@concept("wrench", height=.26, aspect=.5, row="front", setting="table",
         synonyms=["spanner", "monkey wrench", "adjustable wrench", "pipe wrench"], default_color=(170, 176, 186))
def draw_wrench(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    c = color_of(inst)
    f = facing(inst)
    # rule: wrench = straight bar with an open C-shaped jaw on one end and a closed ring on the other, tilted ~25 deg
    cx, cy = x, y - h * .5
    Lh = h * .62
    R = h * .17
    s = R * .42
    ang = -.42 * f
    jaw = []
    a0 = -math.pi / 2 + math.asin(s / R)
    a1 = -math.pi / 2 - math.asin(s / R) + 2 * math.pi
    jc = (cx, cy - Lh / 2)
    for i in range(17):
        a = a0 + (a1 - a0) * i / 16
        jaw.append((jc[0] + R * math.cos(a), jc[1] + R * math.sin(a)))
    jaw += [(jc[0] - s, jc[1] + R * .05)] + [(jc[0] - s * math.cos(t), jc[1] + R * .05 + s * .8 * math.sin(t)) for t in (.6, 1.2, 1.9, 2.5)] + [(jc[0] + s, jc[1] + R * .05)]
    jaw = rot_pts(jaw, cx, cy, ang)
    a, b = rot_pts([(cx, cy - Lh / 2 + R * .6), (cx, cy + Lh / 2 - R * .5)], cx, cy, ang)
    lit_capsule(cv, L, a[0], a[1], b[0], b[1], R * .42, c)
    cv.poly(jaw, L.shade(c, -.2, -.3, .9))
    rc = rot_pts([(cx, cy + Lh / 2)], cx, cy, ang)[0]
    ring_pts = arc_pts(rc[0], rc[1], R * .6, R * .6, 0, 2 * math.pi, 16)
    chain(cv, ring_pts, R * .32, c, L)
    cv.ellipse(rc[0], rc[1], R * .3, R * .3, darker(c, .45))
    # groove along the shaft
    a2, b2 = rot_pts([(cx, cy - Lh / 2 + R * 1.2), (cx, cy + Lh / 2 - R * 1.1)], cx, cy, ang)
    cv.capsule(a2[0], a2[1], b2[0], b2[1], lw(cv, R * .12, .45), darker(c, .7), alpha=.8)


@concept("power drill", height=.25, aspect=1.05, row="front", setting="table",
         synonyms=["drill", "electric drill", "cordless drill", "drill driver"], default_color=(242, 190, 30))
def draw_drill(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    f = facing(inst)
    X = lambda d: x + f * d * w
    c = color_of(inst)
    # rule: power drill = pistol shape: horizontal motor body in brand colour, black chuck and steel bit pointing
    # forward, slanted black grip down to a battery pack base
    by = y - h * .74
    br = h * .19
    lit_capsule(cv, L, X(-.48) + f * br, by, X(.08), by, br, c)
    # grip
    cv.poly([(X(-.2), by + br * .6), (X(.02), by + br * .6), (X(-.07), y - h * .2), (X(-.3), y - h * .2)], L.shade(RUBBER, 0, 0, 1))
    cv.poly([(X(-.04), by + br * .4), (X(.04), by + br * .5), (X(-.03), y - h * .45), (X(-.08), y - h * .45)], c)
    cv.poly(rrect(X(.0), by + br * .9, X(.06), by + br * 1.6, h * .02), INK)   # trigger
    # battery
    cv.poly(rrect(X(-.44), y - h * .22, X(.06), y, h * .04), L.shade(RUBBER, 0, -.2, .95))
    cv.poly(quad(X(-.42), y - h * .2, X(.04), y - h * .14), c)
    # vents + chuck + bit
    for k in range(3):
        vx = X(-.36 + k * .06)
        cv.capsule(vx, by - br * .5, vx, by + br * .2, lw(cv, h * .012, .45), darker(c, .55))
    cv.poly([(X(.08), by - br * .85), (X(.24), by - br * .6), (X(.24), by + br * .6), (X(.08), by + br * .85)], hcyl_shade(L, (55, 55, 60), by, br))
    cv.poly(quad(X(.24), by - br * .15, X(.5), by + br * .15), hcyl_shade(L, SILVER, by, br * .15))
    for k in range(4):
        sx = X(.27 + k * .055)
        cv.capsule(sx, by - br * .15, sx + f * w * .03, by + br * .15, lw(cv, h * .01, .4), DARKSTEEL)


@concept("saw", height=.15, aspect=2.6, row="front", setting="table",
         synonyms=["handsaw", "hand saw", "wood saw", "hacksaw"], default_color=(196, 202, 212))
def draw_saw(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    f = facing(inst)
    X = lambda d: x + f * d * w
    c = color_of(inst)
    # rule: handsaw = long tapering steel blade with a row of triangular teeth along the bottom edge and a wooden
    # loop handle at the wide end
    top0, bot = y - h * .92, y - h * .14
    blade = [(X(-.24), top0), (X(.5), y - h * .5), (X(.5), bot), (X(-.24), bot)]
    cv.poly(blade, L.shade(c, 0, -.3, .9))
    cv.capsule(X(-.2), top0 + h * .1, X(.45), y - h * .52, lw(cv, h * .03), lighter(c, .45), alpha=.6)
    n = 16
    for k in range(n):
        x0 = X(-.24 + .74 * k / n)
        x1 = X(-.24 + .74 * (k + 1) / n)
        cv.poly([(x0, bot), (x1, bot), ((x0 + x1) / 2, y - h * .02)], darker(c, .75))
    # handle: wooden loop
    hc = WOOD
    loop = [(X(-.24), y - h * .98), (X(-.42), y - h * 1.0), (X(-.5), y - h * .7), (X(-.47), y - h * .1), (X(-.3), y - h * .05), (X(-.22), y - h * .3)]
    cv.poly(loop, L.shade(hc, -.2, -.2, .9))
    cv.ellipse(X(-.37), y - h * .52, w * .05, h * .24, darker(hc, .45))
    for yy in (.75, .3):
        cv.ellipse(X(-.24), y - h * yy, lw(cv, h * .05), lw(cv, h * .05), GOLD)


@concept("toolbox", height=.26, aspect=1.7, row="front", setting="table", on_top=.9,
         synonyms=["tool box", "toolkit", "tool kit", "tool chest"], default_color=(205, 40, 40))
def draw_toolbox(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    c = color_of(inst)
    side = 1 if L.d[0] >= 0 else -1
    d = h * .16
    x0, x1 = x - w * .46 - side * d * .35, x + w * .46 - side * d * .35
    top = y - h * .72
    # rule: toolbox = coloured metal box with a lid seam, chrome latches and an arched carry handle on top
    lit_box(cv, L, x0, top, x1, y, d, c, side)
    cv.capsule(x0, top + h * .2, x1, top + h * .2, lw(cv, h * .02), darker(c, .55))
    for lx in (x0 + (x1 - x0) * .2, x1 - (x1 - x0) * .2):
        cv.poly(rrect(lx - w * .04, top + h * .13, lx + w * .04, top + h * .3, h * .02), L.shade(SILVER, 0, -.2, .9))
    hx = (x0 + x1) / 2 + side * d * .35
    hy = top - d * .45
    handle = arc_pts(hx, hy, w * .2, h * .22, math.pi, 2 * math.pi, 10)
    chain(cv, handle, lw(cv, h * .035), (60, 60, 66), L)


@concept("paintbrush", height=.18, aspect=1.0, row="front", setting="table",
         synonyms=["paint brush", "artist brush", "artists brush"], default_color=(176, 114, 58))
def draw_paintbrush(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    f = facing(inst)
    c = color_of(inst)
    paint = c if given(inst) else (210, 50, 45)
    # rule: paintbrush = slim handle on a diagonal coming DOWN to a wide fanned tuft of bristles (blunt, rounded --
    # a pointed tip reads as a pencil) dipped in paint, painting a fat swoosh of that paint on the surface
    ax, ay = x - f * w * .45, y - h * .98
    bx, by = x + f * w * .2, y - h * .2
    # paint swoosh on the ground under the tip
    sw = [(x + f * w * (.48 - .9 * i / 10), y - h * (.06 + .025 * math.sin(i * .9))) for i in range(11)]
    for p0_, p1_ in zip(sw, sw[1:]):
        cv.capsule(p0_[0], p0_[1], p1_[0], p1_[1], lw(cv, h * .065), paint)
    P = lambda t: (ax + (bx - ax) * t, ay + (by - ay) * t)
    hr = lw(cv, h * .045)
    a, b = P(0), P(.6)
    lit_capsule(cv, L, a[0], a[1], b[0], b[1], hr, c)
    a, b = P(.58), P(.72)
    lit_capsule(cv, L, a[0], a[1], b[0], b[1], hr * 1.3, SILVER)
    ux, uy = (bx - ax), (by - ay)
    ln = math.hypot(ux, uy)
    ux, uy = ux / ln, uy / ln
    nx, ny = -uy, ux
    p0 = P(.72)
    tip = P(1.0)
    br = hr * 1.7
    m1, m2 = P(.84), P(.97)
    tuft = [(p0[0] + nx * br, p0[1] + ny * br), (m1[0] + nx * br * 1.35, m1[1] + ny * br * 1.35),
            (m2[0] + nx * br * 1.1, m2[1] + ny * br * 1.1), (tip[0] + ux * br * .3, tip[1] + uy * br * .3),
            (m2[0] - nx * br * 1.1, m2[1] - ny * br * 1.1), (m1[0] - nx * br * 1.35, m1[1] - ny * br * 1.35),
            (p0[0] - nx * br, p0[1] - ny * br)]
    cv.poly(tuft, L.shade((200, 160, 110), 0, -.3, .9))
    cv.poly([(m1[0] + nx * br * 1.35, m1[1] + ny * br * 1.35), (m2[0] + nx * br * 1.1, m2[1] + ny * br * 1.1),
             (tip[0] + ux * br * .3, tip[1] + uy * br * .3), (m2[0] - nx * br * 1.1, m2[1] - ny * br * 1.1),
             (m1[0] - nx * br * 1.35, m1[1] - ny * br * 1.35)], L.shade(paint, 0, -.3, .9))


@concept("pencil", height=.15, aspect=1.0, row="front", setting="table",
         synonyms=["colored pencil", "coloured pencil", "crayon", "pencils"], default_color=(250, 200, 40))
def draw_pencil(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    f = facing(inst)
    c = color_of(inst)
    # rule: pencil = diagonal hexagonal body (three lengthwise stripes of light/mid/dark), pink eraser in a silver
    # band at one end, a bare-wood cone and a dark graphite point at the other
    ax, ay = x - f * w * .46, y - h * .04
    bx, by = x + f * w * .46, y - h * .96
    ux, uy = bx - ax, by - ay
    ln = math.hypot(ux, uy)
    ux, uy = ux / ln, uy / ln
    nx, ny = -uy, ux
    if ny > 0:
        nx, ny = -nx, -ny     # n points up-ish so the lit stripe is on top
    r = max(U(cv) * 1.2, h * .07)
    P = lambda t, k=0: (ax + ux * ln * t + nx * r * k, ay + uy * ln * t + ny * r * k)
    if inst.word == "crayon":
        r *= 1.2
        body = [P(.0, 1), P(.82, 1), P(.82, -1), P(0, -1)]
        cv.poly(body, L.shade(c, nx * .5, ny * .5, .8))
        cv.poly([P(.1, 1), P(.7, 1), P(.7, -1), P(.1, -1)], darker(c, .75), alpha=.5)
        cv.poly([P(.82, .8), P(1.0, .15), P(1.0, -.15), P(.82, -.8)], L.shade(c, 0, -.3, .9))
        return
    for k0, k1, sh in ((1, .33, 1.15), (.33, -.33, 1.0), (-.33, -1, .78)):
        cv.poly([P(.12, k0), P(.78, k0), P(.78, k1), P(.12, k1)], L.shade(scale(c, sh) if sh < 1 else lighter(c, (sh - 1) * 2), nx * .4, ny * .4, .9))
    cv.poly([P(.0, 1), P(.08, 1), P(.08, -1), P(0, -1)], (240, 140, 150))
    cv.poly([P(.07, 1.05), P(.13, 1.05), P(.13, -1.05), P(.07, -1.05)], L.shade(SILVER, nx, ny, .7))
    cv.poly([P(.78, 1), P(.94, .3), P(.94, -.3), P(.78, -1)], (230, 195, 150))
    cv.poly([P(.93, .32), P(1.0, 0), P(.93, -.32)], (50, 50, 55))
    if given(inst) and inst.word in ("colored pencil", "coloured pencil", "pencils"):
        cv.poly([P(.93, .32), P(1.0, 0), P(.93, -.32)], darker(c, .8))


@concept("pen", height=.15, aspect=1.0, row="front", setting="table",
         synonyms=["ballpoint pen", "ballpoint", "biro", "fountain pen", "marker", "felt tip", "marker pen", "highlighter"],
         default_color=(40, 80, 190))
def draw_pen(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    f = facing(inst)
    fountain = inst.word == "fountain pen"
    c = color_of(inst, INK if fountain else None)
    if fountain and not given(inst):
        c = (30, 30, 36)
    # rule: pen = diagonal smooth tube with a pocket clip on the cap end and a cone + point (gold nib if fountain pen)
    ax, ay = x - f * w * .45, y - h * .05
    bx, by = x + f * w * .45, y - h * .95
    P = lambda t: (ax + (bx - ax) * t, ay + (by - ay) * t)
    marker = inst.word in ("marker", "felt tip", "marker pen", "highlighter")
    r = max(U(cv), h * (.085 if marker else .06))
    a, b = P(.04), P(.8)
    lit_capsule(cv, L, a[0], a[1], b[0], b[1], r, c)
    ux, uy = (bx - ax) / math.hypot(bx - ax, by - ay), (by - ay) / math.hypot(bx - ax, by - ay)
    nx, ny = -uy, ux
    if ny > 0:
        nx, ny = -nx, -ny
    # clip
    c0, c1 = P(.08), P(.34)
    cv.capsule(c0[0] + nx * r * 1.3, c0[1] + ny * r * 1.3, c1[0] + nx * r * 1.3, c1[1] + ny * r * 1.3, lw(cv, r * .35), SILVER if not fountain else GOLD)
    # band between cap and barrel
    b0 = P(.4)
    cv.capsule(b0[0] - nx * r * 1.05, b0[1] - ny * r * 1.05, b0[0] + nx * r * 1.05, b0[1] + ny * r * 1.05, lw(cv, r * .3), SILVER if not fountain else GOLD)
    # cone + tip
    q = P(.8)
    t = P(.97)
    if fountain:
        cv.poly([(q[0] + nx * r, q[1] + ny * r), t, (q[0] - nx * r, q[1] - ny * r)], GOLD)
        m = P(.86)
        cv.capsule(m[0], m[1], t[0], t[1], lw(cv, r * .12, .4), INK)
    elif marker:
        cv.poly([(q[0] + nx * r, q[1] + ny * r), (P(.92)[0] + nx * r * .5, P(.92)[1] + ny * r * .5), (P(.92)[0] - nx * r * .5, P(.92)[1] - ny * r * .5), (q[0] - nx * r, q[1] - ny * r)], (230, 230, 230))
        cv.poly([(P(.92)[0] + nx * r * .5, P(.92)[1] + ny * r * .5), t, (P(.92)[0] - nx * r * .5, P(.92)[1] - ny * r * .5)], c)
    else:
        cv.poly([(q[0] + nx * r, q[1] + ny * r), t, (q[0] - nx * r, q[1] - ny * r)], L.shade(SILVER, 0, -.3, .9))
        cv.ellipse(t[0], t[1], lw(cv, r * .25, .5), lw(cv, r * .25, .5), INK)


@concept("ruler", height=.06, aspect=6.0, row="front", setting="table",
         synonyms=["yardstick", "measuring stick", "straightedge", "wooden ruler"], default_color=(235, 200, 90))
def draw_ruler(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    c = color_of(inst)
    # rule: ruler = long flat strip seen from above at an angle: wood-grain top face with a lit front edge, a thin
    # steel edge strip along the far side, a row of tick marks (every fifth long, every tenth longest; no digits)
    # and a hanging hole at one end, plus a soft shadow
    x0, x1 = x - w * .5, x + w * .5
    cv.poly([(x0 + w * .01, y + h * .05), (x1 + w * .01, y + h * .05), (x1, y - h * .1), (x0, y - h * .1)], (0, 0, 0), alpha=.2)
    top = [(x0, y - h * .25), (x1, y - h * .25), (x1 - w * .02, y - h * .95), (x0 + w * .02, y - h * .95)]
    cv.poly(top, lambda px, py: L.shade(scale(c, .92 + .14 * fbm(px * .02, py * .4, 3)), 0, -1, .5))
    cv.poly(quad(x0, y - h * .25, x1, y), L.shade(darker(c, .78), 0, 0, 1))
    cv.capsule(x0, y - h * .25, x1, y - h * .25, lw(cv, h * .02, .45), lighter(c, .4))
    cv.poly([(x0 + w * .02, y - h * .95), (x1 - w * .02, y - h * .95), (x1 - w * .021, y - h * .86), (x0 + w * .021, y - h * .86)], L.shade((190, 196, 206), 0, -1, .5))
    n = 40
    for k in range(1, n):
        tx = x0 + w * .03 + (w * .94) * k / n
        ln = .5 if k % 10 == 0 else .34 if k % 5 == 0 else .18
        cv.capsule(tx, y - h * .86, tx, y - h * (.86 - ln), lw(cv, h * .025, .4), darker(c, .3))
    cv.ellipse(x1 - w * .035, y - h * .55, lw(cv, w * .008), lw(cv, h * .1), darker(c, .4))


@concept("paint palette", height=.2, aspect=1.3, row="front", setting="table",
         synonyms=["palette", "artist palette", "artist's palette", "paint tray"], default_color=(200, 150, 95))
def draw_palette(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    c = color_of(inst)
    cy = y - h * .5
    f = facing(inst)
    # rule: palette = kidney-shaped wooden board with a thumb hole near one edge and a ring of bright paint blobs
    pts = []
    for i in range(40):
        a = 2 * math.pi * i / 40
        r = 1 - .22 * math.exp(-((math.cos(a - (math.pi if f > 0 else 0)) - 1) ** 2) / .08)   # notch on one side
        pts.append((x + math.cos(a) * w * .49 * r, cy + math.sin(a) * h * .48 * (r * .2 + .8)))
    cv.poly(pts, puff(L, c, x, cy, w * .6, h * .7))
    tx = x - f * w * .22
    cv.ellipse(tx, cy + h * .14, w * .07, h * .09, darker(c, .45))
    blobs = [(225, 45, 45), (250, 200, 40), (60, 140, 220), (70, 170, 70), (245, 245, 245), (150, 70, 180)]
    for k, col in enumerate(blobs):
        a = -2.5 + k * .85
        bx = x + f * (math.cos(a) * w * .3 + w * .06)
        by = cy + math.sin(a) * h * .3
        lit_ellipse(cv, L, bx, by, w * .07, h * .085, col)


@concept("easel", height=1.6, aspect=.68, row="front", setting="room",
         synonyms=["art easel", "painting easel", "easel with canvas", "canvas"], default_color=(176, 120, 66))
def draw_easel(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    c = hazed(ctx, inst, color_of(inst))
    # rule: easel = A-frame of two splayed front legs + a back leg, a ledge holding a canvas showing a little landscape
    lr = lw(cv, h * .014)
    cv.capsule(x, y - h * .96, x + w * .05, y, lr * .9, darker(c, .65))   # back leg
    for s in (-1, 1):
        lit_capsule(cv, L, x + s * w * .06, y - h, x + s * w * .44, y, lr, c)
    if inst.word == "canvas":
        pass
    lx0, lx1, ly = x - w * .4, x + w * .4, y - h * .36
    cx0, cx1, ct = x - w * .36, x + w * .36, y - h * .9
    cv.poly(quad(cx0 - h * .012, ct - h * .012, cx1 + h * .012, ly + h * .002), (225, 215, 195))
    sky, hill, sun = (120, 185, 235), (90, 165, 80), (250, 205, 60)
    cv.poly(quad(cx0, ct, cx1, ly), sky)
    cv.ellipse(cx1 - w * .18, ct + h * .12, w * .08, w * .08, sun)
    hill_pts = [(cx0, ly), (cx0, ly - h * .2)] + [(cx0 + (cx1 - cx0) * t, ly - h * (.2 + .08 * math.sin(t * 5))) for t in (.25, .5, .75, 1.0)] + [(cx1, ly)]
    cv.poly(hill_pts, hill)
    cv.poly(quad(lx0, ly, lx1, ly + h * .03), L.shade(c, 0, -.6, .8))   # ledge
    cv.capsule(x - w * .14, y - h * .93, x + w * .14, y - h * .93, lr, c)   # top clamp


@concept("picture frame", height=.45, aspect=.82, row="front", setting="room",
         synonyms=["photo frame", "framed picture", "framed painting", "framed photo", "frame"], default_color=(205, 160, 60))
def draw_picture_frame(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    c = color_of(inst)
    t = w * .13
    # rule: picture frame = thick bevelled moulding (lit top-left, dark bottom-right) around a small landscape picture
    x0, x1, top = x - w / 2, x + w / 2, y - h
    cv.poly([(x0, top), (x1, top), (x1 - t, top + t), (x0 + t, top + t)], L.shade(c, 0, -1, .5))
    cv.poly([(x0, top), (x0 + t, top + t), (x0 + t, y - t), (x0, y)], L.shade(c, -1, 0, .5))
    cv.poly([(x1, top), (x1, y), (x1 - t, y - t), (x1 - t, top + t)], L.shade(c, 1, 0, .5))
    cv.poly([(x0, y), (x0 + t, y - t), (x1 - t, y - t), (x1, y)], L.shade(c, 0, 1, .5))
    ix0, ix1, it, ib = x0 + t, x1 - t, top + t, y - t
    cv.poly(quad(ix0, it, ix1, ib), (130, 190, 235))
    cv.ellipse(ix0 + (ix1 - ix0) * .7, it + (ib - it) * .28, (ix1 - ix0) * .12, (ix1 - ix0) * .12, (250, 215, 80))
    cv.poly([(ix0, ib), (ix0, it + (ib - it) * .62), (ix0 + (ix1 - ix0) * .4, it + (ib - it) * .45), (ix1, it + (ib - it) * .7), (ix1, ib)], (80, 150, 75))
    cv.poly([(ix0 + (ix1 - ix0) * .15, it + (ib - it) * .66), (ix0 + (ix1 - ix0) * .4, it + (ib - it) * .3), (ix0 + (ix1 - ix0) * .62, it + (ib - it) * .6)], (140, 135, 150))


# ================================================================ more home
@concept("cooking pot", height=.24, aspect=1.35, row="front", setting="table", on_top=.95,
         synonyms=["pot", "saucepan", "sauce pan", "stockpot", "stock pot", "soup pot", "stew pot", "cauldron", "casserole"],
         default_color=(185, 190, 200))
def draw_cooking_pot(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    c = color_of(inst)
    if inst.word == "cauldron":
        # rule: cauldron = round black pot-bellied kettle on three stubby legs, wide rim, green brew
        c = c if given(inst) else (45, 45, 50)
        r = w * .4
        lit_ellipse(cv, L, x, y - h * .45, r, h * .42, c)
        for s in (-.6, 0, .6):
            cv.capsule(x + s * r, y - h * .1, x + s * r * 1.1, y, lw(cv, h * .04), c)
        cv.ellipse(x, y - h * .85, w * .44, h * .09, L.shade(c, 0, -1, .4))
        cv.ellipse(x, y - h * .85, w * .38, h * .06, (110, 200, 80))
        for k in range(3):
            cv.ellipse(x + (k - 1) * w * .15, y - h * .93 - k % 2 * h * .04, h * .04, h * .04, (150, 230, 120))
        return
    pan = inst.word in ("saucepan", "sauce pan")
    rx = w * (.32 if pan else .38)
    cx = x - (w * .16 if pan else 0)
    ry = rx * .22
    top, bot = y - h * .78, y - ry * .5
    # rule: cooking pot = squat metal cylinder with a rolled rim, two loop handles and a domed lid with a knob;
    # a saucepan swaps the loops for one long side handle
    cv.ellipse(cx, bot, rx, ry, cyl_shade(L, c, cx, rx, .8))
    cv.poly(quad(cx - rx, top, cx + rx, bot), cyl_shade(L, c, cx, rx))
    cv.capsule(cx - rx, top, cx + rx, top, lw(cv, h * .025), lighter(c, .3))
    if pan:
        lit_capsule(cv, L, cx + rx * .9, top + h * .1, x + w * .5, top - h * .02, lw(cv, h * .05), RUBBER)
    else:
        for s in (-1, 1):
            hp = arc_pts(cx + s * rx, top + h * .14, w * .08, h * .07, -math.pi / 2, math.pi / 2, 6)
            if s < 0:
                hp = [(2 * (cx + s * rx) - px, py) for px, py in hp]
            chain(cv, hp, lw(cv, h * .028), darker(c, .7), L)
    # lid
    cv.ellipse(cx, top, rx * 1.02, ry, L.shade(c, 0, -1, .4))
    cv.poly(arc_pts(cx, top, rx * .98, h * .16, math.pi, 2 * math.pi, 14), puff(L, c, cx, top, rx, h * .2))
    lit_ellipse(cv, L, cx, top - h * .18, w * .06, h * .05, RUBBER)
    if ctx.time != "night" and not given(inst):
        cv.capsule(cx - rx * .6, top + h * .1, cx - rx * .6, bot - h * .1, lw(cv, w * .03), (255, 255, 255), alpha=.35)


@concept("jar", height=.15, aspect=.75, row="front", setting="table", on_top=1.0,
         synonyms=["mason jar", "glass jar", "cookie jar", "jam jar", "honey jar", "pickle jar", "jar of jam", "jar of honey", "jar of cookies"],
         default_color=(200, 50, 60))
def draw_jar(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    word = inst.word or "jar"
    honey = "honey" in word
    cookie = "cookie" in word
    pickle = "pickle" in word
    fill = color_of(inst, None)
    if not given(inst):
        fill = (235, 165, 30) if honey else (205, 160, 95) if cookie else (120, 140, 55) if pickle else (195, 40, 55)
    # rule: jar = glass body (pale, translucent, with a bright vertical glint) filled 3/4 with coloured contents,
    # a screw lid on top; the visible contents level is what reads as "glass jar"
    rx = w * .46
    top, bot = y - h * .8, y - h * .02
    glass = (215, 232, 240)
    cv.poly(rrect(x - rx, top, x + rx, bot, w * .12), glass, alpha=.55)
    lvl = top + (bot - top) * .25
    if cookie:
        cv.poly(rrect(x - rx * .9, lvl, x + rx * .9, bot - h * .02, w * .1), (230, 215, 190), alpha=.5)
        for k, (dx, dy) in enumerate(((-.4, .75), (.35, .78), (0, .55), (-.45, .4), (.4, .38), (0, .2))):
            cxk, cyk = x + dx * rx, lvl + (bot - lvl) * dy
            lit_ellipse(cv, L, cxk, cyk, rx * .38, rx * .3, fill)
            cv.ellipse(cxk - rx * .1, cyk - rx * .05, lw(cv, rx * .06), lw(cv, rx * .06), (80, 45, 25))
            cv.ellipse(cxk + rx * .12, cyk + rx * .07, lw(cv, rx * .06), lw(cv, rx * .06), (80, 45, 25))
    else:
        cv.poly(rrect(x - rx * .9, lvl, x + rx * .9, bot - h * .02, w * .1), cyl_shade(L, fill, x, rx))
        cv.ellipse(x, lvl, rx * .9, h * .03, lighter(fill, .25))
    cv.capsule(x - rx * .55, top + h * .08, x - rx * .55, bot - h * .1, lw(cv, w * .05), (255, 255, 255), alpha=.6)
    cv.capsule(x - rx, top + h * .05, x - rx, bot - h * .05, lw(cv, w * .02, .5), (170, 190, 205), alpha=.7)
    cv.capsule(x + rx, top + h * .05, x + rx, bot - h * .05, lw(cv, w * .02, .5), (170, 190, 205), alpha=.7)
    # neck + lid
    lid = GOLD if word == "mason jar" or honey else (205, 205, 210) if not cookie else (235, 230, 220)
    cv.poly(quad(x - rx * .82, top - h * .04, x + rx * .82, top + h * .02), glass, alpha=.7)
    cv.poly(rrect(x - rx * .9, y - h, x + rx * .9, top - h * .03, h * .02), cyl_shade(L, lid, x, rx * .9))
    for k in range(4):
        cv.capsule(x - rx * .9, y - h + h * (.035 + k * .04), x + rx * .9, y - h + h * (.035 + k * .04), lw(cv, h * .008, .4), darker(lid, .75), alpha=.6)
    if cookie:
        lit_ellipse(cv, L, x, y - h * 1.0, rx * .25, h * .05, lid)


@concept("tray", height=.1, aspect=2.4, row="front", setting="table", on_top=.5,
         synonyms=["serving tray", "platter", "tea tray", "baking tray", "baking sheet", "wooden tray"], default_color=(176, 120, 70))
def draw_tray(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    c = color_of(inst)
    # rule: tray = seen steeply from above: a rounded-rectangle board whose wide raised rim frames a darker sunken
    # floor, a thin front lip, and a cut-out slot handle in each short end; nothing tall, so it never reads as a
    # box, bench or bed
    lip = h * .12
    near, far = y - lip, y - h
    P = lambda u, v: (x + u * w * .5 * (1 - .1 * v), near - (near - far) * v)
    def rr(u0, v0, u1, v1, k):
        ku, kv = k, k * 2.2
        pts = []
        for cu, cv_, a0 in ((u1 - ku, v0 + kv, -math.pi / 2), (u1 - ku, v1 - kv, 0), (u0 + ku, v1 - kv, math.pi / 2),
                            (u0 + ku, v0 + kv, math.pi)):
            for i in range(5):
                a_ = a0 + i * math.pi / 8
                pts.append(P(cu + math.cos(a_) * ku, cv_ + math.sin(a_) * kv))
        return pts
    body = rr(-1, 0, 1, 1, .1)
    cv.poly([(px, py + lip) for px, py in body], L.shade(darker(c, .6), 0, .2, .9))
    cv.poly(body, L.shade(lighter(c, .08), 0, -1, .5))
    # rule: a THIN hard rim (narrow frame around a big flat floor) with a crisp lit top edge; a fat rounded rim
    # framing a small floor read as a padded dog bed
    cv.poly(rr(-.93, .1, .93, .9, .07), L.shade(darker(c, .8), 0, -1, .4))
    cv.poly(rr(-.91, .14, .91, .86, .06), L.shade(lighter(c, .05), 0, -1, .5))
    cv.poly(rr(-.91, .74, .91, .86, .05), darker(c, .6), alpha=.5)   # far inner wall in shadow
    cv.capsule(*P(-.85, .08), *P(.85, .08), lw(cv, h * .015, .45), lighter(c, .45), alpha=.8)
    for v in (.28, .42, .56, .7):   # grain
        cv.capsule(*P(-.85, v), *P(.85, v), lw(cv, h * .01, .4), darker(c, .75), alpha=.45)
    for s_ in (-1, 1):   # slot handles in the short ends of the rim
        hx, hy = P(s_ * .93, .5)
        cv.capsule(hx, hy - h * .1, hx, hy + h * .1, lw(cv, w * .018), darker(c, .35))


@concept("blender", height=.4, aspect=.5, row="front", setting="table",
         synonyms=["food processor", "smoothie maker", "smoothie blender", "kitchen blender"], default_color=(205, 45, 45))
def draw_blender(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    c = color_of(inst)
    # rule: blender = chunky motor base with a dial, a tall glass jug flaring wider toward the top, part-filled with
    # a colourful smoothie, a black lid; the jug's handle sticks out on one side
    bt = y - h * .3
    cv.poly([(x - w * .42, y), (x + w * .42, y), (x + w * .36, bt), (x - w * .36, bt)], cyl_shade(L, c, x, w * .42))
    lit_ellipse(cv, L, x, y - h * .15, w * .1, w * .1, SILVER)
    cv.poly(quad(x - w * .28, bt - h * .04, x + w * .28, bt), (40, 40, 44))
    jt, jb = y - h * .9, bt - h * .04
    jug = [(x - w * .26, jb), (x + w * .26, jb), (x + w * .38, jt), (x - w * .38, jt)]
    lvl = jb - (jb - jt) * .55
    cv.poly(jug, (215, 232, 242), alpha=.5)
    cv.poly([(x - w * .26, jb), (x + w * .26, jb), (x + w * .26 + w * .12 * .55, lvl), (x - w * .26 - w * .12 * .55, lvl)], (235, 120, 150))
    cv.poly([(x - w * .1, jb), (x + w * .1, jb), (x, jb - h * .05)], SILVER)
    cv.capsule(x - w * .2, jb - h * .04, x - w * .28, jt + h * .06, lw(cv, w * .04), (255, 255, 255), alpha=.6)
    hp = [(x + w * .32, jt + h * .08), (x + w * .5, jt + h * .12), (x + w * .46, jb - h * .12), (x + w * .28, jb - h * .08)]
    chain(cv, hp, lw(cv, w * .045), (60, 60, 66))
    cv.poly(rrect(x - w * .4, y - h * .97, x + w * .4, jt + h * .01, h * .02), L.shade((40, 40, 44), 0, -.4, .9))
    cv.poly(rrect(x - w * .1, y - h, x + w * .1, y - h * .95, h * .01), (60, 60, 66))


@concept("radio", height=.22, aspect=1.5, row="front", setting="table", on_top=.95,
         synonyms=["retro radio", "transistor radio", "boombox", "boom box", "stereo", "old radio", "vintage radio"],
         default_color=(195, 70, 55))
def draw_radio(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    c = color_of(inst)
    boom = inst.word in ("boombox", "boom box", "stereo")
    if boom and not given(inst):
        c = (60, 60, 68)
    top = y - h * .74
    # rule: radio = rounded box with a round speaker grille, a tuning-dial window with a red needle, two knobs,
    # a carry handle and a telescopic antenna; a boombox gets two grilles
    cv.capsule(x + w * .3, top, x + w * .5, y - h * 1.0, lw(cv, h * .015, .5), SILVER)
    cv.ellipse(x + w * .5, y - h, lw(cv, h * .025), lw(cv, h * .025), SILVER)
    handle = arc_pts(x - w * .05, top, w * .28, h * .2, math.pi, 2 * math.pi, 10)
    chain(cv, handle, lw(cv, h * .03), RUBBER, L)
    cv.poly(rrect(x - w * .5, top, x + w * .5, y, h * .1), puff(L, c, x, (top + y) / 2, w * .65, h * .7))
    grille = (60, 55, 50) if sum(c) > 250 else (150, 150, 155)
    gs = [(x - w * .27, (top + y) / 2 + h * .02, h * .26)] if not boom else [(x - w * .3, (top + y) / 2 + h * .03, h * .24), (x + w * .3, (top + y) / 2 + h * .03, h * .24)]
    for gx, gy, gr in gs:
        cv.ellipse(gx, gy, gr, gr, darker(grille, .9))
        for k in range(-3, 4):
            yy = gy + k * gr * .25
            hw_ = math.sqrt(max(0, gr * gr - (k * gr * .25) ** 2)) * .85
            cv.capsule(gx - hw_, yy, gx + hw_, yy, lw(cv, gr * .06, .45), lighter(grille, .35), alpha=.8)
        cv.ellipse(gx, gy, gr * .25, gr * .25, darker(grille, .6))
    if boom:
        cv.poly(rrect(x - w * .12, top + h * .1, x + w * .12, top + h * .3, h * .03), (40, 40, 45))
        cv.poly(rrect(x - w * .1, top + h * .38, x + w * .1, y - h * .1, h * .03), (90, 140, 180))
        return
    dx0, dx1 = x + w * .02, x + w * .44
    cv.poly(rrect(dx0, top + h * .12, dx1, top + h * .34, h * .03), (240, 228, 195))
    for k in range(6):
        tx = dx0 + (dx1 - dx0) * (.12 + .15 * k)
        cv.capsule(tx, top + h * .16, tx, top + h * .22, lw(cv, h * .008, .4), (120, 110, 90))
    cv.capsule(dx0 + (dx1 - dx0) * .55, top + h * .13, dx0 + (dx1 - dx0) * .55, top + h * .33, lw(cv, h * .012, .45), (220, 40, 40))
    for kx in (x + w * .13, x + w * .33):
        lit_ellipse(cv, L, kx, y - h * .2, h * .08, h * .08, (230, 225, 210))


@concept("speaker", height=.45, aspect=.62, row="front", setting="room", on_top=1.0,
         synonyms=["loudspeaker", "loud speaker", "subwoofer", "stereo speaker", "bluetooth speaker", "speaker box", "amplifier", "amp"],
         default_color=(42, 42, 48))
def draw_speaker(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    c = color_of(inst)
    side = 1 if L.d[0] >= 0 else -1
    d = w * .14
    x0, x1 = x - w * .46 - side * d * .35, x + w * .46 - side * d * .35
    top = y - h * .94
    # rule: speaker = tall box with a small tweeter on top and a big woofer cone below (rings: surround, cone, dust cap)
    lit_box(cv, L, x0, top, x1, y, d, c, side)
    cx = (x0 + x1) / 2
    ring_c = (25, 25, 28) if sum(c) > 150 else (85, 85, 92)
    wy, wr = y - h * .3, (x1 - x0) * .4
    cv.ellipse(cx, wy, wr, wr, ring_c)
    cv.ellipse(cx, wy, wr * .86, wr * .86, (70, 70, 76))
    cv.ellipse(cx, wy, wr * .78, wr * .78, lambda px, py: mix((45, 45, 50), (95, 95, 102), min(1, math.hypot(px - cx, py - wy) / (wr * .78))))
    lit_ellipse(cv, L, cx, wy, wr * .28, wr * .28, (60, 60, 66))
    ty, tr = top + h * .2, (x1 - x0) * .16
    cv.ellipse(cx, ty, tr, tr, ring_c)
    lit_ellipse(cv, L, cx, ty, tr * .65, tr * .65, (150, 150, 158))


@concept("game controller", height=.1, aspect=1.6, row="front", setting="table",
         synonyms=["gamepad", "game pad", "video game controller", "controller", "joystick", "joypad", "console controller"],
         default_color=(55, 55, 62))
def draw_game_controller(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    c = color_of(inst)
    if inst.word == "joystick":
        # rule: joystick = squat base box, a stick leaning slightly, big red ball top, one fire button
        c = c if given(inst) else (40, 40, 46)
        cv.poly([(x - w * .4, y), (x + w * .4, y), (x + w * .34, y - h * .35), (x - w * .34, y - h * .35)], L.shade(c, 0, -.3, .95))
        cv.capsule(x, y - h * .38, x + w * .06, y - h * .82, lw(cv, h * .05), (60, 60, 66))
        lit_ellipse(cv, L, x + w * .07, y - h * .86, h * .15, h * .14, (220, 40, 40))
        lit_ellipse(cv, L, x + w * .25, y - h * .4, w * .07, h * .06, (240, 200, 40))
        return
    cy = y - h * .55
    # rule: gamepad = wide rounded body with two drooping grips, a d-pad cross on the left and a diamond of four
    # coloured buttons on the right, two thumbsticks between them
    parts = [("c", x - w * .25, cy - h * .05, x + w * .25, cy - h * .05, h * .32), ]
    for s in (-1, 1):
        lit_capsule(cv, L, x + s * w * .25, cy, x + s * w * .36, y - h * .15, h * .3, c)
    lit_capsule(cv, L, x - w * .24, cy - h * .06, x + w * .24, cy - h * .06, h * .38, c)
    dx, dy = x - w * .26, cy - h * .1
    a = h * .14
    cv.poly(quad(dx - a * .35, dy - a, dx + a * .35, dy + a), (25, 25, 28))
    cv.poly(quad(dx - a, dy - a * .35, dx + a, dy + a * .35), (25, 25, 28))
    bx, by = x + w * .26, cy - h * .1
    for (ox, oy), col in (((0, -1), (70, 180, 80)), ((1, 0), (220, 60, 60)), ((0, 1), (60, 120, 220)), ((-1, 0), (240, 200, 50))):
        lit_ellipse(cv, L, bx + ox * a * .9, by + oy * a * .9, a * .42, a * .42, col)
    for s in (-1, 1):
        cv.ellipse(x + s * w * .1, cy + h * .14, h * .12, h * .12, (25, 25, 28))
        lit_ellipse(cv, L, x + s * w * .1, cy + h * .13, h * .085, h * .085, (75, 75, 82))


# ================================================================ more produce
@concept("lettuce", height=.14, aspect=1.15, row="front", setting="table",
         synonyms=["cabbage", "head of lettuce", "iceberg lettuce", "romaine", "kale", "red cabbage"], default_color=(130, 200, 70))
def draw_lettuce(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    cab = inst.word in ("cabbage", "red cabbage")
    c = color_of(inst)
    if not given(inst):
        c = (150, 70, 130) if inst.word == "red cabbage" else (165, 200, 140) if cab else c
    rng = inst.rng
    cy = y - h * .48
    # rule: lettuce = a LOOSE open rosette of big frilly leaves curling outward around a pale yellow-green heart, each
    # leaf with a white midrib; cabbage = a smooth tight ball with radiating veins (a tight ball with veins drawn on
    # a lettuce made the judge call it cabbage)
    def ruffle(cx, cy_, rx, ry, kk, fq=9, rot=0.0):
        ph = rng.uniform(0, 6.3)
        co, si = math.cos(rot), math.sin(rot)
        pts = []
        for i in range(60):
            a = 2 * math.pi * i / 60
            rr = 1 + kk * math.sin(fq * a + ph) + kk * .5 * math.sin(fq * 2.3 * a)
            dx, dy = math.cos(a) * rx * rr, math.sin(a) * ry * rr
            pts.append((cx_ + dx * co - dy * si if False else cx + dx * co - dy * si, cy_ + dx * si + dy * co))
        return pts
    cx_ = x
    if cab:
        cv.poly(ruffle(x, cy, w * .48, h * .47, .02), puff(L, darker(c, .78), x, cy, w * .5, h * .5))
        for s_ in (-1, 1):
            cv.poly(ruffle(x + s_ * w * .16, cy + h * .04, w * .3, h * .38, .025), puff(L, darker(c, .9), x + s_ * w * .16, cy, w * .34, h * .45))
        cv.poly(ruffle(x, cy - h * .06, w * .26, h * .3, .02), puff(L, lighter(c, .25), x, cy - h * .06, w * .3, h * .35))
        for a in (-2.4, -1.9, -1.2, -.7):
            cv.capsule(x + math.cos(a) * w * .05, cy + h * .38, x + math.cos(a) * w * .42, cy + h * .38 - abs(math.sin(a)) * h * .55,
                       lw(cv, w * .012, .4), lighter(c, .5), alpha=.65)
        return
    # outer leaves fanning out (back ones darker), low leaves lying out on the table, inner leaves, pale heart
    leaves = [(-1.0, .3, .26, darker(c, .78)), (1.0, .3, .26, darker(c, .78)), (-.55, .3, .3, darker(c, .88)), (.55, .3, .3, darker(c, .88)),
              (-.2, .26, .3, c), (.2, .26, .3, c)]
    cy = y - h * .44
    for ang, rx, ry, col in leaves:
        lx = x + math.sin(ang) * w * .24
        ly = cy - math.cos(ang) * h * .1
        cv.poly(ruffle(lx, ly, w * rx * .7, h * ry * 1.2, .07, 11, ang * .6), puff(L, col, lx, ly, w * rx * .8, h * ry * 1.3))
        cv.capsule(lx - math.sin(ang) * w * .04, ly + h * .14, lx + math.sin(ang) * w * .08, ly - h * .14,
                   lw(cv, w * .012, .45), lighter(col, .5), alpha=.7)
    cv.poly(ruffle(x, y - h * .2, w * .44, h * .18, .06, 12), puff(L, darker(c, .75), x, y - h * .2, w * .46, h * .2))
    cv.poly(ruffle(x, cy + h * .02, w * .2, h * .22, .07, 10), puff(L, mix(c, (235, 240, 150), .5), x, cy, w * .22, h * .25))


@concept("kiwi", height=.065, aspect=1.6, row="front", setting="table",
         synonyms=["kiwi fruit", "kiwifruit", "kiwis"], default_color=(140, 105, 60))
def draw_kiwi(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    c = color_of(inst)
    rng = inst.rng
    # rule: kiwi = fuzzy brown egg behind + a cut half facing the viewer: bright green flesh, white core with rays,
    # and a ring of tiny black seeds
    lit_ellipse(cv, L, x - w * .2, y - h * .45, w * .3, h * .44, c)
    for _ in range(12):
        sx, sy = x - w * .2 + rng.uniform(-.25, .25) * w, y - h * .45 + rng.uniform(-.35, .35) * h
        cv.ellipse(sx, sy, lw(cv, w * .01, .4), lw(cv, w * .01, .4), darker(c, .7), alpha=.6)
    fx, fy, r = x + w * .2, y - h * .5, h * .5
    cv.ellipse(fx, fy, r * .92, r, darker(c, .8))
    green = (130, 190, 50) if not given(inst) else lighter(c, .2)
    cv.ellipse(fx, fy, r * .84, r * .92, lambda px, py: mix((185, 220, 90), green, min(1, math.hypot((px - fx) / (r * .84), (py - fy) / (r * .92)) * 1.1)))
    for k in range(14):
        a = 2 * math.pi * k / 14
        cv.capsule(fx + math.cos(a) * r * .2, fy + math.sin(a) * r * .22, fx + math.cos(a) * r * .5, fy + math.sin(a) * r * .55, lw(cv, r * .025, .4), (220, 235, 170), alpha=.6)
        cv.ellipse(fx + math.cos(a) * r * .38, fy + math.sin(a) * r * .42, lw(cv, r * .05, .5), lw(cv, r * .05, .5), (20, 20, 15))
    cv.ellipse(fx, fy, r * .2, r * .24, (240, 240, 210))


@concept("plum", height=.055, aspect=1.0, row="front", setting="table",
         synonyms=["plums", "damson", "prune"], default_color=(105, 40, 100))
def draw_plum(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    c = color_of(inst)
    cy = y - h * .48
    # rule: plum = slightly heart-topped purple ball with a vertical crease, dusty bloom highlight and a short stem
    lit_ellipse(cv, L, x, cy, w * .48, h * .47, c)
    chain(cv, [(x + w * .03, cy - h * .44), (x + w * .1, cy - h * .1), (x + w * .06, cy + h * .3)], lw(cv, w * .02, .45), darker(c, .65))
    cv.ellipse(x - w * .18, cy - h * .15, w * .15, h * .2, (200, 180, 220), alpha=.35)
    cv.capsule(x + w * .02, cy - h * .45, x + w * .1, y - h * 1.02, lw(cv, w * .035), (95, 70, 40))
    cv.ellipse(x + w * .24, y - h * .98, w * .16, h * .07, LEAF, rot=-.4)


@concept("salad", height=.13, aspect=1.6, row="front", setting="table",
         synonyms=["bowl of salad", "green salad", "caesar salad", "garden salad"], default_color=(245, 245, 240))
def draw_salad(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    c = color_of(inst)
    rng = inst.rng
    rim = y - h * .5
    # rule: salad = bowl heaped above the rim with many small jagged leaves in several greens, red cherry-tomato
    # halves, thin tilted cucumber slices, orange carrot shreds and croutons scattered asymmetrically (two big pale
    # cucumber rounds side by side read as a frog's eyes)
    leaves = [(95, 170, 60), (130, 195, 75), (70, 140, 50), (160, 210, 100), (120, 60, 90)]

    def jag(cx, cy_, rx, ry, rot):
        ph = rng.uniform(0, 6)
        return [(cx + math.cos(a + rot) * rx * (1 + .22 * math.sin(7 * a + ph)), cy_ + math.sin(a + rot) * ry * (1 + .22 * math.sin(7 * a + ph)))
                for a in [2 * math.pi * i / 22 for i in range(22)]]
    for i in range(24):
        lx = x + rng.uniform(-.4, .4) * w
        ly = rim - rng.uniform(.0, .42) * h * (1 - abs(lx - x) / w)
        col = leaves[i % 4] if i % 8 else leaves[4]
        cv.poly(jag(lx, ly, w * rng.uniform(.06, .1), h * rng.uniform(.08, .13), rng.uniform(-1, 1)), L.shade(col, rng.uniform(-.4, .4), -.5, .8))
    for k in range(6):
        tx, ty = x + rng.uniform(-.36, .36) * w, rim - h * rng.uniform(.06, .34)
        kind = k % 3
        if kind == 0:     # tomato half
            lit_ellipse(cv, L, tx, ty, w * .055, h * .07, (220, 45, 40))
            cv.ellipse(tx + w * .01, ty, w * .03, h * .035, (250, 120, 100))
        elif kind == 1:   # carrot shreds
            for d in range(3):
                cv.capsule(tx + d * w * .015, ty, tx + d * w * .015 + w * .06, ty - h * .05, lw(cv, h * .012, .45), (240, 140, 40))
        else:             # crouton
            lit_box(cv, L, tx - w * .03, ty - h * .03, tx + w * .03, ty + h * .03, w * .02, (215, 165, 90))
    for k in range(3):    # thin tilted cucumber slices
        cxk, cyk = x + rng.uniform(-.3, .3) * w, rim - h * rng.uniform(.1, .3)
        rot = rng.uniform(-.8, .8)
        cv.ellipse(cxk, cyk, w * .045, h * .028, (60, 120, 50), rot=rot)
        cv.ellipse(cxk, cyk, w * .036, h * .02, (200, 225, 150), rot=rot)
    # bowl
    cv.poly(arc_pts(x, rim, w * .5, h * .5, 0, math.pi, 16), cyl_shade(L, c, x, w * .5))
    cv.capsule(x - w * .5, rim, x + w * .5, rim, lw(cv, h * .03), lighter(c, .3))


# ================================================================ more symbols
@concept("peace sign", height=.4, aspect=1.0, row="front", setting="studio",
         synonyms=["peace symbol", "peace sign symbol"], default_color=(60, 130, 215))
def draw_peace_sign(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    c = color_of(inst)
    R = h * .44
    cx, cy = x, y - h * .5
    t = max(U(cv) * 1.2, h * .065)
    # rule: peace sign = thick ring + vertical bar through the middle + two legs from the centre to the lower ring
    ring = arc_pts(cx, cy, R, R, 0, 2 * math.pi, 28)
    chain(cv, ring, t, c, L)
    lit_capsule(cv, L, cx, cy - R, cx, cy + R, t, c)
    for s in (-1, 1):
        lit_capsule(cv, L, cx, cy, cx + s * R * math.sin(math.pi / 4), cy + R * math.cos(math.pi / 4), t, c)


def jig_edge(a, b, nrm, s, r):
    """Edge of a puzzle piece from a to b: straight with a round tab (s=+1, outward along nrm) or blank (s=-1)."""
    ax, ay = a
    bx, by = b
    pts = [a]
    if s == 0:
        return pts
    ux, uy = (bx - ax), (by - ay)
    n0 = (ax + ux * .38, ay + uy * .38)
    n1 = (ax + ux * .62, ay + uy * .62)
    m = (ax + ux * .5, ay + uy * .5)
    C = (m[0] + nrm[0] * s * r * .85, m[1] + nrm[1] * s * r * .85)
    a0 = math.atan2(n0[1] - C[1], n0[0] - C[0])
    a1 = math.atan2(n1[1] - C[1], n1[0] - C[0])
    best = None
    for dirn in (1, -1):
        span = (a1 - a0) % (2 * math.pi) if dirn > 0 else -((a0 - a1) % (2 * math.pi))
        arc = [(C[0] + r * math.cos(a0 + span * i / 14), C[1] + r * math.sin(a0 + span * i / 14)) for i in range(15)]
        mid = arc[7]
        score = (mid[0] - m[0]) * nrm[0] * s + (mid[1] - m[1]) * nrm[1] * s
        if best is None or score > best[0]:
            best = (score, arc)
    pts.append(n0)
    pts += best[1]
    pts.append(n1)
    return pts


@concept("puzzle piece", height=.35, aspect=1.0, row="front", setting="studio",
         synonyms=["jigsaw piece", "jigsaw puzzle piece", "jigsaw", "jigsaw puzzle", "puzzle"], default_color=(70, 150, 220))
def draw_puzzle_piece(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    c = color_of(inst)
    # rule: puzzle piece = square body with round knobs sticking out on two sides and round sockets cut into the other two
    s = h * .66
    cx, cy = x, y - h * .5
    x0, y0, x1, y1 = cx - s / 2 - h * .06, cy - s / 2 + h * .06, cx + s / 2 - h * .06, cy + s / 2 + h * .06
    r = s * .17
    pts = []
    pts += jig_edge((x0, y0), (x1, y0), (0, -1), 1, r)     # top: tab
    pts += jig_edge((x1, y0), (x1, y1), (1, 0), 1, r)      # right: tab
    pts += jig_edge((x1, y1), (x0, y1), (0, 1), -1, r)     # bottom: blank
    pts += jig_edge((x0, y1), (x0, y0), (-1, 0), -1, r)    # left: blank
    d = max(U(cv), h * .045)
    # rule: a real cardboard piece: a visible pale cardboard edge (thickness) under the printed top, a picture
    # fragment printed on top (a horizon line with a cloud), a soft sheen and a contact shadow
    cv.ellipse(cx + d, y - h * .02, s * .6, h * .06, (0, 0, 0), alpha=.2)
    cv.poly([(px + d * .5, py + d) for px, py in pts], (205, 190, 160))
    top_c, bot_c = lighter(c, .3), darker(c, .8)
    hz = cy + s * .12
    cv.poly(pts, lambda px, py: (L.shade(mix(top_c, c, (py - y0) / max(1, hz - y0)), 0, 0, 1) if py < hz else
                                  L.shade(mix(darker(c, .75), bot_c, (py - hz) / max(1, s)), 0, 0, 1)))
    cv.ellipse(cx - s * .15, cy - s * .18, s * .16, s * .07, (250, 250, 250), alpha=.75)
    cv.ellipse(cx - s * .05, cy - s * .22, s * .12, s * .07, (250, 250, 250), alpha=.75)
    for a_, b_ in zip(pts, pts[1:] + pts[:1]):
        cv.capsule(a_[0], a_[1], b_[0], b_[1], lw(cv, h * .008, .45), lighter(c, .5), alpha=.6)


@concept("gear", height=.4, aspect=1.0, row="front", setting="studio",
         synonyms=["cog", "cogwheel", "cog wheel", "gearwheel", "gear wheel", "sprocket", "gears", "cogs"], default_color=(150, 156, 166))
def draw_gear(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    c = color_of(inst)
    R = h * .5
    cx, cy = x, y - R
    n = 9
    # rule: gear = disc with square-ish teeth around the rim (trapezoids) and a dark centre hole with a hub ring
    pts = []
    for k in range(n):
        a = 2 * math.pi * k / n
        step = 2 * math.pi / n
        for da, rr in ((-.5, .76), (-.3, .76), (-.2, 1.0), (.2, 1.0), (.3, .76)):
            aa = a + da * step
            pts.append((cx + math.cos(aa) * R * rr, cy + math.sin(aa) * R * rr))
    cv.poly(pts, L.shade(c, 0, 0, 1))
    cv.ellipse(cx, cy, R * .6, R * .6, L.shade(darker(c, .85), 0, .3, .9))
    cv.ellipse(cx, cy, R * .5, R * .5, L.shade(c, 0, -.2, .95))
    cv.ellipse(cx, cy, R * .22, R * .22, darker(c, .35))
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        cv.ellipse(cx + math.cos(a) * R * .36, cy + math.sin(a) * R * .36, R * .07, R * .07, darker(c, .55))


# ================================================================ misc props
@concept("sled", height=.3, aspect=2.4, row="front", setting="snow",
         synonyms=["sledge", "toboggan", "sleigh", "snow sled", "bobsled"], default_color=(200, 45, 40))
def draw_sled(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    f = facing(inst)
    X = lambda d: x + f * d * w
    c = color_of(inst)
    if inst.word == "toboggan":
        # rule: toboggan = one long flat wooden board curling up into a big J at the front
        c = c if given(inst) else WOOD
        path = [(X(-.5), y - h * .12), (X(.25), y - h * .12), (X(.42), y - h * .25), (X(.46), y - h * .62), (X(.36), y - h * .8)]
        chain(cv, spline(path, 5), lw(cv, h * .09), c, L)
        cv.capsule(X(-.45), y - h * .28, X(.3), y - h * .28, lw(cv, h * .03), (90, 60, 40))
        return
    # rule: sled = wooden slatted deck on two coloured runners that curl up and back at the front
    run = c
    deck = WOOD if not given(inst) else lighter(c, .2)
    for k, dy in enumerate((0.0, -h * .05)):
        path = [(X(-.5), y - h * .1 + dy), (X(.3), y - h * .1 + dy), (X(.44), y - h * .2 + dy), (X(.46), y - h * .5 + dy), (X(.36), y - h * .6 + dy), (X(.3), y - h * .45 + dy)]
        chain(cv, spline(path, 5), lw(cv, h * .05), darker(run, .8) if k else run, L)
    for xx in (-.38, -.1, .18):
        cv.capsule(X(xx), y - h * .12, X(xx), y - h * .42, lw(cv, h * .04), darker(run, .85))
    cv.poly(quad(X(-.48), y - h * .55, X(.32), y - h * .42), L.shade(deck, 0, -1, .4))
    for k in range(4):
        xx = X(-.46 + k * .2)
        cv.capsule(xx, y - h * .55, xx, y - h * .42, lw(cv, h * .015, .45), darker(deck, .6))
    if inst.word == "sleigh":
        cv.poly([(X(-.5), y - h * .5), (X(-.5), y - h * 1.0), (X(-.36), y - h * .95), (X(-.3), y - h * .55)], L.shade(c, 0, 0, 1))


@concept("tank", height=2.4, aspect=2.6, row="mid", setting="field",
         synonyms=["military tank", "army tank", "battle tank", "panzer", "armored tank", "armoured tank"], default_color=(98, 112, 62))
def draw_tank(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    f = facing(inst)
    X = lambda d: x + f * d * w
    c = hazed(ctx, inst, color_of(inst))
    trk = hazed(ctx, inst, (48, 48, 50))
    # rule: tank = long caterpillar track loop with road wheels, low angled hull, rounded turret set back, and a
    # long gun barrel pointing forward past the hull
    ty0, ty1 = y - h * .36, y
    cv.poly(rrect(X(-.42), ty0, X(.36), ty1, h * .18), trk)
    for k in range(6):
        wx = X(-.32 + k * .12)
        cv.ellipse(wx, y - h * .17, h * .12, h * .12, hazed(ctx, inst, (80, 80, 82)))
        cv.ellipse(wx, y - h * .17, h * .05, h * .05, hazed(ctx, inst, (120, 120, 120)))
    # hull with sloped glacis
    hull = [(X(-.46), y - h * .58), (X(.28), y - h * .58), (X(.42), y - h * .38), (X(.38), y - h * .3), (X(-.44), y - h * .3)]
    cv.poly(hull, L.shade(c, 0, -.1, .95))
    cv.poly(quad(X(-.46), y - h * .38, X(.4), y - h * .3), darker(c, .75))   # track skirt
    # turret
    tur = [(X(-.28), y - h * .58), (X(-.26), y - h * .82), (X(-.05), y - h * .9), (X(.14), y - h * .84), (X(.2), y - h * .58)]
    cv.poly(tur, L.shade(c, 0, -.4, .9))
    lit_capsule(cv, L, X(.15), y - h * .74, X(.5), y - h * .74, h * .045, c)
    cv.capsule(X(.46), y - h * .74, X(.5), y - h * .74, h * .065, darker(c, .8))
    cv.poly(rrect(X(-.15), y - h * .97, X(-.02), y - h * .88, h * .03), L.shade(c, 0, -.6, .8))   # hatch cupola
    cv.capsule(X(-.22), y - h * .86, X(-.3), y - h * 1.0, lw(cv, h * .008, .4), (40, 40, 40))   # antenna


@concept("aquarium", height=.4, aspect=1.5, row="front", setting="room", on_top=1.0,
         synonyms=["fish tank", "fishbowl", "fish bowl", "goldfish bowl"], default_color=(80, 160, 210))
def draw_aquarium(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    water = color_of(inst)
    bowl = inst.word in ("fishbowl", "fish bowl", "goldfish bowl")
    # rule: aquarium = glass box of tinted water with a sand floor, a green weed and bright orange fish; a fishbowl
    # is a round glass globe with a wide open mouth
    if bowl:
        r = h * .48
        cx, cy = x, y - r
        cv.ellipse(cx, cy, r * 1.0, r, (220, 235, 245), alpha=.5)
        cv.poly([(px, py) for px, py in arc_pts(cx, cy, r * .95, r * .95, -.3, math.pi + .3, 18)], water, alpha=.75)
        cv.ellipse(cx, y - h * .05, r * .55, h * .06, (220, 200, 150))
        cv.ellipse(cx, cy - r * .9, r * .55, r * .1, (200, 220, 235))
        fx, fy, fs = cx, cy + r * .1, r * .3
    else:
        x0, x1, top = x - w * .48, x + w * .48, y - h * .92
        cv.poly(quad(x0, top, x1, y - h * .05), water, alpha=.8)
        cv.poly(quad(x0, y - h * .18, x1, y - h * .05), (220, 200, 150))
        for k in range(3):
            px = x0 + w * (.15 + k * .07)
            chain(cv, [(px, y - h * .15), (px + w * .03, y - h * .4), (px - w * .02, y - h * .6)], lw(cv, h * .025), (60, 150, 70))
        cv.poly(quad(x0 - h * .02, top - h * .08, x1 + h * .02, top), (40, 40, 45))
        cv.poly(quad(x0 - h * .02, y - h * .05, x1 + h * .02, y), (40, 40, 45))
        cv.capsule(x0 + w * .06, top + h * .08, x0 + w * .06, y - h * .25, lw(cv, w * .015), (255, 255, 255), alpha=.5)
        fx, fy, fs = x + w * .12, y - h * .55, h * .14
    for k, (dx, dy, sc) in enumerate(((0, 0, 1.0), (-1.4, .9, .7)) if not bowl else ((0, 0, 1.0),)):
        ex, ey, s = fx + dx * fs, fy + dy * fs, fs * sc
        cv.poly([(ex - s * .8, ey), (ex - s * 1.3, ey - s * .45), (ex - s * 1.3, ey + s * .45)], (245, 120, 30))
        lit_ellipse(cv, L, ex, ey, s * .85, s * .5, (250, 140, 30))
        cv.ellipse(ex + s * .45, ey - s * .1, lw(cv, s * .1, .5), lw(cv, s * .1, .5), INK)
    for k in range(3):
        cv.ellipse(fx + fs * 1.1, fy - fs * (.8 + k * .5), lw(cv, fs * (.1 + k * .03)), lw(cv, fs * (.1 + k * .03)), (230, 245, 255), alpha=.8)


@concept("helmet", height=.3, aspect=1.1, row="front", setting="table",
         synonyms=["bicycle helmet", "bike helmet", "motorcycle helmet", "crash helmet", "hard hat", "football helmet", "racing helmet"],
         implied_colors={"hard hat": "yellow"}, default_color=(205, 40, 40))
def draw_helmet(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    f = facing(inst)
    X = lambda d: x + f * d * w
    c = color_of(inst)
    word = inst.word or "helmet"
    if word == "hard hat":
        # rule: hard hat = dome with a centre ridge and a flat brim all round, peak at the front
        cv.poly([(X(-.5), y - h * .12), (X(.5), y - h * .08), (X(.42), y), (X(-.48), y - h * .04)], L.shade(darker(c, .85), 0, .3, .9))
        cv.poly(arc_pts(x, y - h * .1, w * .4, h * .62, math.pi, 2 * math.pi, 16), puff(L, c, x, y - h * .35, w * .45, h * .6))
        cv.capsule(x, y - h * .7, x, y - h * .14, lw(cv, w * .04), lighter(c, .25))
        return
    if word in ("bicycle helmet", "bike helmet"):
        # rule: bike helmet = streamlined shell with dark vent slots and a chin strap
        shell = [(X(-.5), y - h * .38), (X(-.42), y - h * .72), (X(-.15), y - h * .95), (X(.18), y - h * .92), (X(.42), y - h * .7),
                 (X(.5), y - h * .45), (X(.38), y - h * .35), (X(-.38), y - h * .32)]
        cv.poly(shell, puff(L, c, x, y - h * .55, w * .55, h * .5))
        for k in range(4):
            vx = X(-.3 + k * .18)
            cv.poly([(vx, y - h * (.74 + .1 * math.sin(k + .5))), (vx + f * w * .1, y - h * (.76 + .1 * math.sin(k + 1))), (vx + f * w * .08, y - h * .6), (vx - f * w * .02, y - h * .58)], (35, 35, 40))
        cv.poly(quad(X(-.42), y - h * .38, X(.4), y - h * .32), (40, 40, 45))
        chain(cv, [(X(-.05), y - h * .34), (X(.05), y - h * .05), (X(.22), y - h * .34)], lw(cv, h * .02), (40, 40, 45))
        return
    # rule: motorcycle helmet = round shell, wide dark tinted visor on the face side with a glint, chin bar below it
    cy = y - h * .52
    cv.ellipse(x, cy, w * .46, h * .48, puff(L, c, x, cy, w * .5, h * .55))
    cv.poly(quad(X(-.4), y - h * .12, X(.42), y - h * .02), (35, 35, 40))
    vis = [(X(.02), cy - h * .18), (X(.38), cy - h * .22), (X(.5), cy + h * .02), (X(.4), cy + h * .2), (X(.04), cy + h * .14)]
    if word == "football helmet":
        chain(cv, [(X(.18), cy - h * .05), (X(.52), cy + h * .02), (X(.5), cy + h * .3), (X(.2), cy + h * .3)], lw(cv, h * .025), (225, 225, 225))
        cv.capsule(X(.2), cy + h * .15, X(.5), cy + h * .15, lw(cv, h * .025), (225, 225, 225))
        cv.capsule(X(-.42), cy - h * .45, X(.25), cy - h * .5, lw(cv, h * .05), WHITE, alpha=.9)
        cv.ellipse(X(-.02), cy + h * .05, w * .08, h * .07, darker(c, .5))
        return
    cv.poly(vis, (40, 50, 70))
    cv.capsule(X(.12), cy - h * .12, X(.36), cy - h * .14, lw(cv, h * .03), (170, 190, 220), alpha=.7)
    cv.capsule(X(-.38), cy - h * .05, X(-.05), cy + h * .25, lw(cv, h * .03), lighter(c, .4), alpha=.5)


@concept("magnifying glass", height=.25, aspect=.72, row="front", setting="table",
         synonyms=["magnifier", "magnifying lens", "hand lens", "loupe", "magnifying-glass"], default_color=(40, 40, 46))
def draw_magnifying_glass(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    f = facing(inst)
    c = color_of(inst)
    # rule: magnifying glass = round lens in a thick rim at the top, a handle angled down and away; the pale lens
    # with a bright curved glint is what reads as glass
    R = w * .4
    cx, cy = x - f * w * .08, y - h + R * 1.08
    hx, hy = x + f * w * .42, y - h * .04
    a = math.atan2(hy - cy, hx - cx)
    sx, sy = cx + math.cos(a) * R * 1.05, cy + math.sin(a) * R * 1.05
    lit_capsule(cv, L, sx, sy, sx + (hx - sx) * .25, sy + (hy - sy) * .25, lw(cv, R * .14), SILVER)
    lit_capsule(cv, L, sx + (hx - sx) * .22, sy + (hy - sy) * .22, hx, hy, lw(cv, R * .2), c)
    cv.ellipse(cx, cy, R * .92, R * .92, (205, 228, 240), alpha=.85)
    chain(cv, arc_pts(cx, cy, R * .92, R * .92, 0, 2 * math.pi, 24), lw(cv, R * .13), c, L)
    chain(cv, arc_pts(cx, cy, R * .62, R * .62, math.pi * 1.1, math.pi * 1.45, 5), lw(cv, R * .08), (255, 255, 255))


@concept("hourglass", height=.25, aspect=.62, row="front", setting="table",
         synonyms=["hour glass", "sand timer", "egg timer", "sandglass"], default_color=(150, 95, 50))
def draw_hourglass(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    c = color_of(inst)
    sand = (230, 190, 110)
    # rule: hourglass = two glass bulbs meeting at a pinched waist between wooden end plates and side posts;
    # sand fills the bottom of the upper bulb, streams through the waist and heaps in the lower bulb
    pt = h * .08
    top, bot = y - h + pt, y - pt
    mid = (top + bot) / 2
    gw = w * .38

    def half(t):  # 0 at waist, 1 at plate
        return gw * (.12 + .88 * math.sin(min(1, t) * math.pi / 2) ** .7)
    N = 12
    up = [(mid - (mid - top) * i / N, half(i / N)) for i in range(N + 1)][::-1]
    dn = [(mid + (bot - mid) * i / N, half(i / N)) for i in range(1, N + 1)]
    prof = up + dn
    cv.poly([(x - ww, yy) for yy, ww in prof] + [(x + ww, yy) for yy, ww in prof[::-1]], (215, 232, 242), alpha=.55)
    # sand in top bulb (lower part), stream, heap
    tl = mid - (mid - top) * .5
    cv.poly([(x - half(.5), tl), (x + half(.5), tl)] + [(x + half(i / 6 * .5), mid - (mid - top) * (.5 - .5 * i / 6)) for i in range(1, 7)][::-1][::-1][::-1] + [(x, mid)] +
            [(x - half((6 - i) / 6 * .5), mid - (mid - top) * ((6 - i) / 6 * .5)) for i in range(0, 6)], sand)
    cv.capsule(x, mid, x, bot - h * .02, lw(cv, w * .015, .45), sand)
    cv.poly([(x - half(.9), bot)] + [(x - half(.9) + (2 * half(.9)) * i / 8, bot - (bot - mid) * .38 * math.sin(math.pi * i / 8)) for i in range(9)], L.shade(sand, 0, -.4, .9))
    cv.capsule(x - gw * .55, top + h * .06, x - gw * .45, mid - h * .08, lw(cv, w * .03), (255, 255, 255), alpha=.55)
    # frame: plates + posts
    for s in (-1, 1):
        lit_capsule(cv, L, x + s * w * .44, top, x + s * w * .44, bot, lw(cv, w * .045), c)
    cv.poly(rrect(x - w * .5, y - h, x + w * .5, top, pt * .4), L.shade(c, 0, -.6, .8))
    cv.poly(rrect(x - w * .5, bot, x + w * .5, y, pt * .4), L.shade(c, 0, -.2, .95))


@concept("telescope", height=1.4, aspect=.9, row="front", setting="room",
         synonyms=["spyglass", "refractor", "observatory telescope", "astronomical telescope"], default_color=(235, 235, 238))
def draw_telescope(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    f = facing(inst)
    X = lambda d: x + f * d * w
    c = hazed(ctx, inst, color_of(inst))
    leg = (60, 60, 66)
    # rule: telescope = long tube aimed up at the sky on a three-legged tripod; wide dark-rimmed front end high up,
    # narrow eyepiece low at the back
    mx, my = X(-.02), y - h * .5
    for dx in (-.32, .3):
        cv.capsule(mx, my, X(dx), y, lw(cv, h * .01), leg)
    cv.capsule(mx, my, X(.02), y, lw(cv, h * .008), darker(leg, .7))
    lit_ellipse(cv, L, mx, my, h * .03, h * .03, leg)
    ex, ey = X(-.42), y - h * .38   # eyepiece end
    fx, fy = X(.4), y - h * .92     # objective end
    lit_capsule(cv, L, ex, ey, fx, fy, h * .065, c)
    t = .78
    dsx, dsy = ex + (fx - ex) * t, ey + (fy - ey) * t
    lit_capsule(cv, L, dsx, dsy, fx, fy, h * .085, darker(c, .9))
    ang = math.atan2(fy - ey, fx - ex)
    cv.ellipse(fx, fy, h * .03, h * .085, (30, 30, 36), rot=ang)
    for tt in (.35, .55):
        bx, by = ex + (fx - ex) * tt, ey + (fy - ey) * tt
        nx, ny = -math.sin(ang), math.cos(ang)
        cv.capsule(bx - nx * h * .07, by - ny * h * .07, bx + nx * h * .07, by + ny * h * .07, lw(cv, h * .012), (60, 60, 66))
    lit_capsule(cv, L, ex, ey, ex - (fx - ex) * .1, ey - (fy - ey) * .1 + h * .04, h * .03, (40, 40, 44))
    # finder scope
    nx, ny = -math.sin(ang), math.cos(ang)
    a = (ex + (fx - ex) * .45 - nx * h * .1 * f, ey + (fy - ey) * .45 - ny * h * .1 * f)
    b = (ex + (fx - ex) * .65 - nx * h * .1 * f, ey + (fy - ey) * .65 - ny * h * .1 * f)
    lit_capsule(cv, L, a[0], a[1], b[0], b[1], h * .02, (60, 60, 66))


@concept("binoculars", height=.13, aspect=1.15, row="front", setting="table",
         synonyms=["binocular", "field glasses", "opera glasses", "pair of binoculars"], default_color=(40, 40, 46))
def draw_binoculars(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    c = color_of(inst)
    # rule: binoculars = two fat parallel barrels joined by a hinge bridge, narrow eyepieces on top and big round
    # objective lenses facing the viewer at the bottom (blue-glinting glass)
    for s in (-1, 1):
        bx = x + s * w * .26
        cv.poly(rrect(bx - w * .21, y - h * .72, bx + w * .21, y - h * .08, w * .08), cyl_shade(L, c, bx, w * .21))
        cv.poly(rrect(bx - w * .13, y - h, bx + w * .13, y - h * .68, w * .04), cyl_shade(L, darker(c, .8), bx, w * .13))
        cv.ellipse(bx, y - h * .2, w * .2, h * .2, darker(c, .5))
        cv.ellipse(bx, y - h * .2, w * .16, h * .16, lambda px, py, bx=bx: mix((120, 170, 220), (30, 50, 90), min(1, math.hypot(px - bx, py - (y - h * .2)) / (w * .16))))
        cv.ellipse(bx - w * .05, y - h * .26, w * .04, h * .04, (230, 245, 255), alpha=.8)
        cv.capsule(bx - w * .2, y - h * .5, bx + w * .2, y - h * .5, lw(cv, h * .03), lighter(c, .25), alpha=.6)
    cv.poly(rrect(x - w * .1, y - h * .82, x + w * .1, y - h * .5, w * .04), L.shade(darker(c, .9), 0, -.2, .95))
    lit_ellipse(cv, L, x, y - h * .84, w * .06, h * .06, (90, 90, 96))


@concept("compass", height=.1, aspect=.9, row="front", setting="table",
         synonyms=["magnetic compass", "pocket compass", "navigation compass"], default_color=(205, 165, 72))
def draw_compass(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    c = color_of(inst)
    R = w * .48
    cx, cy = x, y - R
    # rule: compass = round brass case, cream dial with a four-point compass-rose star (no letters) and a big
    # diamond needle: red half pointing up (north), white half down; no crown/ring so it can't read as a watch
    lit_ellipse(cv, L, cx, cy, R, R, c)
    chain(cv, arc_pts(cx, cy, R * .86, R * .86, 0, 2 * math.pi, 22), lw(cv, R * .05, .45), darker(c, .65))
    cv.ellipse(cx, cy, R * .8, R * .8, (245, 238, 215))
    rose = []
    for k in range(8):
        a = -math.pi / 2 + k * math.pi / 4
        r = R * (.74 if k % 2 == 0 else .2)
        rose.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
    cv.poly(rose, (200, 190, 170))
    nw = R * .2
    cv.poly([(cx, cy - R * .7), (cx + nw, cy), (cx - nw, cy)], (215, 35, 35))
    cv.poly([(cx, cy + R * .7), (cx + nw, cy), (cx - nw, cy)], (250, 250, 250))
    cv.poly([(cx, cy + R * .7), (cx + nw, cy), (cx, cy)], (175, 175, 182))
    cv.poly([(cx, cy - R * .7), (cx + nw, cy), (cx, cy)], (165, 25, 25))
    cv.ellipse(cx, cy, lw(cv, R * .08), lw(cv, R * .08), (60, 60, 60))
    cv.ellipse(cx - R * .35, cy - R * .4, R * .2, R * .1, (255, 255, 255), alpha=.35, rot=-.6)


@concept("wallet", height=.09, aspect=1.4, row="front", setting="table",
         synonyms=["billfold", "leather wallet", "coin purse", "money clip"], default_color=(115, 72, 42))
def draw_wallet(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    c = color_of(inst)
    # rule: wallet = a folded leather rectangle lying FLAT on the surface, seen from above (thin front edge +
    # big top face in perspective) with green banknotes and a card fanning out of its far edge, stitched border and
    # a snap button; drawn upright it read as a couch / briefcase
    lip = h * .14
    near, far = y - lip, y - h * .72
    P = lambda u, v: (x + u * w * .46 * (1 - .12 * v), near - (near - far) * v)
    # notes + card behind the far edge
    for k, (u0, u1, col, dx) in enumerate(((-.85, .1, (120, 175, 110), -.04), (-.45, .5, (150, 200, 135), .03))):
        a0, a1 = P(u0, .9), P(u1, .9)
        q = [a0, a1, (a1[0] + w * dx, a1[1] - h * .26), (a0[0] + w * dx, a0[1] - h * .26)]
        cv.poly(q, col)
        # rule: banknote = pale green slip with a darker inner frame and a centre oval portrait
        cx_, cy_ = (a0[0] + a1[0]) / 2 + w * dx / 2, a0[1] - h * .13
        cv.ellipse(cx_, cy_, w * .06, h * .07, darker(col, .7))
        cv.capsule(a0[0] + w * .03 + w * dx * .5, a0[1] - h * .2, a1[0] - w * .03 + w * dx * .5, a1[1] - h * .2,
                   lw(cv, h * .012, .4), darker(col, .75))
    c0, c1 = P(.3, .9), P(.75, .9)
    cv.poly([c0, c1, (c1[0], c1[1] - h * .2), (c0[0] + w * .02, c0[1] - h * .24)], (70, 120, 200))
    cv.poly([P(-1, 0), P(1, 0), (x + w * .46, y), (x - w * .46, y)], L.shade(darker(c, .7), 0, .2, .9))
    face = [P(-1, 0), P(1, 0), P(1, 1), P(-1, 1)]
    cv.poly(face, L.shade(c, 0, -1, .55))
    st = [P(-.9, .12), P(.9, .12), P(.9, .88), P(-.9, .88), P(-.9, .12)]
    for p0_, p1_ in zip(st, st[1:]):
        for t in range(0, 8, 2):
            q0 = (p0_[0] + (p1_[0] - p0_[0]) * t / 8, p0_[1] + (p1_[1] - p0_[1]) * t / 8)
            q1 = (p0_[0] + (p1_[0] - p0_[0]) * (t + 1) / 8, p0_[1] + (p1_[1] - p0_[1]) * (t + 1) / 8)
            cv.capsule(q0[0], q0[1], q1[0], q1[1], lw(cv, h * .012, .4), lighter(c, .45), alpha=.85)
    tab = [P(.55, .3), P(1.04, .3), P(1.04, .7), P(.55, .7)]
    cv.poly(tab, L.shade(darker(c, .85), 0, -1, .5))
    bx_, by_ = P(.8, .5)
    cv.ellipse(bx_, by_, lw(cv, w * .03), lw(cv, h * .05), (205, 205, 210))


@concept("coin", height=.05, aspect=1.15, row="front", setting="table",
         synonyms=["gold coin", "silver coin", "penny", "dollar coin", "token", "doubloon"],
         implied_colors={"gold coin": "gold", "silver coin": "silver", "penny": "copper"}, default_color=(232, 182, 48))
def draw_coin(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    c = color_of(inst)
    # rule: coin = metal disc standing slightly tilted back so its THICK reeded edge shows as a band under the face:
    # a face-on disc in a non-metal colour (purple) read as a ball/button (judge p=.04)
    Rx = w * .48
    Ry = h * .4
    ed = h * .16
    cx, cy = x, y - ed - Ry
    cv.poly([(cx - Rx, cy)] + arc_pts(cx, cy + ed, Rx, Ry, math.pi, 0, 16) + [(cx + Rx, cy)], darker(c, .62))
    for k in range(13):   # reeding on the edge
        a = math.pi * (k + .5) / 13
        ex = cx + math.cos(a) * Rx
        cv.capsule(ex, cy + math.sin(a) * Ry + ed * .15, ex, cy + math.sin(a) * Ry + ed * .9, lw(cv, w * .012, .4),
                   darker(c, .45))
    lit_ellipse(cv, L, cx, cy, Rx, Ry, c)
    chain(cv, arc_pts(cx, cy, Rx * .8, Ry * .8, 0, 2 * math.pi, 24), lw(cv, h * .03, .45), darker(c, .7))
    pts = []
    for k in range(10):
        r = .42 if k % 2 == 0 else .18
        a = -math.pi / 2 + k * math.pi / 5
        pts.append((cx + math.cos(a) * Rx * r, cy + math.sin(a) * Ry * r))
    cv.poly(pts, L.shade(lighter(c, .2), -.3, -.4, .85))
    cv.capsule(cx - Rx * .5, cy - Ry * .15, cx - Rx * .2, cy - Ry * .55, lw(cv, h * .04, .45), (255, 250, 220), alpha=.6)


CHESS_PIECES = ("pawn", "rook", "castle piece", "bishop", "queen piece", "king piece", "knight piece", "chess king", "chess queen",
                "chess knight", "chess pawn", "chess rook", "chess bishop")


@concept("chess piece", height=.11, aspect=.55, row="front", setting="table",
         synonyms=["chesspiece", "chessman", "pawn", "rook", "bishop", "chess king", "chess queen", "chess knight",
                   "chess pawn", "chess rook", "chess bishop", "chess pieces"], default_color=(238, 230, 212))
def draw_chess_piece(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    c = color_of(inst)
    f = facing(inst)
    word = (inst.word or "").replace("chess ", "")
    kind = "knight"
    for k in ("pawn", "rook", "bishop", "king", "queen", "knight"):
        if k in word:
            kind = k
    hw = w * .5
    # rule: every piece = wide round foot + collar + tapering waist; the top names the piece (pawn ball, rook
    # battlements, bishop slit mitre, queen spiky crown, king cross, knight horse head)
    lathe(cv, L, x, [(y - h * .3, hw * .45), (y - h * .22, hw * .62), (y - h * .12, hw * .8), (y - h * .06, hw * .98), (y, hw)], c)
    cv.ellipse(x, y - h * .3, hw * .62, h * .03, L.shade(c, 0, -1, .4))
    if kind == "knight":
        head = [(x - f * hw * .55, y - h * .3), (x - f * hw * .62, y - h * .62), (x - f * hw * .38, y - h * .9), (x - f * hw * .1, y - h * 1.0),
                (x + f * hw * .1, y - h * .92), (x + f * hw * .55, y - h * .7), (x + f * hw * .72, y - h * .58), (x + f * hw * .55, y - h * .5),
                (x + f * hw * .15, y - h * .58), (x + f * hw * .3, y - h * .3)]
        cv.poly(head, puff(L, c, x, y - h * .6, hw * .9, h * .45))
        cv.poly([(x - f * hw * .05, y - h * .97), (x - f * hw * .25, y - h * 1.0), (x - f * hw * .15, y - h * .85)], darker(c, .8))
        cv.ellipse(x + f * hw * .12, y - h * .76, lw(cv, hw * .07), lw(cv, hw * .07), contrast(c))
        cv.capsule(x - f * hw * .5, y - h * .4, x - f * hw * .4, y - h * .85, lw(cv, hw * .08), darker(c, .75), alpha=.7)
        return
    if kind == "rook":
        lathe(cv, L, x, [(y - h * .78, hw * .55), (y - h * .55, hw * .48), (y - h * .3, hw * .58)], c)
        cv.poly(quad(x - hw * .7, y - h * .86, x + hw * .7, y - h * .74), L.shade(c, 0, -.2, .95))
        for k in range(3):
            bx = x - hw * .7 + k * hw * .55
            cv.poly(quad(bx, y - h * .98, bx + hw * .3, y - h * .86), L.shade(c, 0, -.4, .9))
        return
    stem = [(y - h * .62, hw * .26), (y - h * .45, hw * .34), (y - h * .3, hw * .5)]
    lathe(cv, L, x, stem, c)
    cv.ellipse(x, y - h * .63, hw * .45, h * .03, L.shade(c, 0, -1, .4))
    if kind == "pawn":
        lit_ellipse(cv, L, x, y - h * .8, hw * .42, h * .18, c)
    elif kind == "bishop":
        cv.poly([(x, y - h * 1.0)] + [(x + math.cos(a) * hw * .4, y - h * .78 + math.sin(a) * h * .14) for a in [math.pi * i / 8 for i in range(9)]], puff(L, c, x, y - h * .8, hw * .5, h * .22))
        cv.capsule(x + hw * .05, y - h * .9, x + hw * .25, y - h * .78, lw(cv, hw * .06, .45), darker(c, .55))
        cv.ellipse(x, y - h * 1.0, lw(cv, hw * .1), lw(cv, hw * .1), c)
    elif kind == "queen":
        lathe(cv, L, x, [(y - h * .85, hw * .55), (y - h * .64, hw * .3)], c)
        for k in range(5):
            px = x - hw * .5 + k * hw * .25
            cv.poly([(px - hw * .1, y - h * .84), (px, y - h * .96), (px + hw * .1, y - h * .84)], L.shade(c, 0, -.4, .9))
        lit_ellipse(cv, L, x, y - h * .97, hw * .1, hw * .1, c)
    else:   # king
        lathe(cv, L, x, [(y - h * .82, hw * .45), (y - h * .64, hw * .3)], c)
        cv.poly(quad(x - hw * .07, y - h, x + hw * .07, y - h * .82), L.shade(c, 0, 0, 1))
        cv.poly(quad(x - hw * .22, y - h * .95, x + hw * .22, y - h * .9), L.shade(c, 0, 0, 1))


@concept("chessboard", height=.12, aspect=2.4, row="front", setting="table", on_top=.5,
         synonyms=["chess board", "chess set", "checkerboard", "checker board", "checkers board", "chess game", "game of chess", "checkers", "game of checkers", "draughts"],
         default_color=(90, 58, 36))
def draw_chessboard(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    dark = color_of(inst)
    light = (238, 225, 195)
    # rule: chessboard = 8x8 alternating squares lying flat in perspective (far rows narrower and shorter) inside
    # a wooden border with a visible front edge
    edge = h * .14
    near, far = y - edge, y - h

    def P(u, v):   # u -1..1, v 0 near .. 1 far; rows foreshorten toward the back
        vv = v * (1.2 - .2 * v)
        half = w * .5 * (1 - .22 * vv)
        return (x + u * half, near - (near - far) * vv)
    frame = darker(dark, .8) if sum(dark) > 200 else (120, 80, 45)
    cv.poly([P(-1, 0), P(1, 0), (x + w * .5, y), (x - w * .5, y)], L.shade(frame, 0, .3, .9))
    cv.poly([P(-1, 0), P(1, 0), P(1, 1), P(-1, 1)], L.shade(frame, 0, -1, .4))
    m = .08
    for i in range(8):
        for j in range(8):
            u0 = -1 + m + (2 - 2 * m) * i / 8
            u1 = -1 + m + (2 - 2 * m) * (i + 1) / 8
            v0 = m + (1 - 2 * m) * j / 8
            v1 = m + (1 - 2 * m) * (j + 1) / 8
            col = dark if (i + j) % 2 == 0 else light
            cv.poly([P(u0, v0), P(u1, v0), P(u1, v1), P(u0, v1)], L.shade(col, 0, -1, .4))
