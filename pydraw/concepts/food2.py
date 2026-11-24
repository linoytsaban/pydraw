"""More food and drink: fast food, baked goods, fruit, vegetables, sweets, hot and cold drinks, bouquet.
Same 3/4 tabletop view as food.py (round things show an elliptical top). Every drawing leans on one
signature silhouette + 2-4 colour masses so it still reads at 15-40 px in pixel art."""
from ..kit import *
from .food import cyl_shade, cylinder, profile

SESAME = (250, 238, 200)
BUN = (214, 140, 60)
GREEN_LEAF = (80, 165, 55)
STEM = (105, 75, 40)


def f_of(inst):
    return -1 if inst.facing == "left" else 1


def hl(cv, L, x, y, rx, ry, a=.55):
    """Specular glint on the lit side."""
    cv.ellipse(x, y, rx, ry, (255, 255, 245), alpha=a)


def wavy(cx0, cx1, yy, amp, n, down=True):
    """Points of a wavy edge from cx0 to cx1 (used for lettuce, frosting, husk)."""
    pts = []
    for i in range(n * 2 + 1):
        t = i / (n * 2)
        pts.append((cx0 + (cx1 - cx0) * t, yy + (amp if (i % 2) == down else 0)))
    return pts


def steam(cv, x, top, h, n=2):
    """Rule: two or three soft S-curved wisps above a hot drink say 'hot'."""
    for k in range(n):
        sx = x + (k - (n - 1) / 2) * h * .22
        prev = None
        for i in range(9):
            t = i / 8
            px = sx + math.sin(t * math.pi * 2 + k) * h * .06
            py = top - t * h * .32
            if prev:
                cv.capsule(prev[0], prev[1], px, py, max(.7, h * .035 * (1 - t * .5)), (255, 255, 255), alpha=.6 * (1 - t * .6))
            prev = (px, py)


# ================================================================ fast food
@concept("burger", height=.09, aspect=1.25, row="front", setting="table", on_top=1.0,
         synonyms=["hamburger", "cheeseburger", "beef burger", "veggie burger"],
         default_color=BUN)
def draw_burger(cv, ctx, inst):
    L, h, x, y = ctx.L, inst.h, inst.x, inst.y
    c = color_of(inst)                       # rule: the prompt colour goes on the bun (biggest mass)
    w = inst.w / 2
    # bottom bun: flat-topped slab with rounded bottom
    lit_capsule(cv, L, x - w * .78, y - h * .12, x + w * .78, y - h * .12, h * .12, scale(c, .95))
    # rule: stacked layers in the canonical order (bun, patty, cheese, tomato, lettuce, bun) are the whole read
    patty = (95, 55, 32)
    lit_capsule(cv, L, x - w * .82, y - h * .3, x + w * .82, y - h * .3, h * .1, patty,
                pattern=lambda px, py, b: scale(b, .85 + .3 * noise(px * .9, py * .9, 3)))
    cheese = (250, 200, 40)
    cheddar = inst.word != "hamburger"
    if cheddar:   # rule: cheese = square slice, corners droop down over the patty as triangles
        cv.poly([(x - w * .95, y - h * .4), (x + w * .95, y - h * .4), (x + w * .9, y - h * .34),
                 (x + w * .55, y - h * .34), (x + w * .45, y - h * .2), (x + w * .3, y - h * .34),
                 (x - w * .2, y - h * .34), (x - w * .35, y - h * .22), (x - w * .5, y - h * .34),
                 (x - w * .9, y - h * .34)], L.shade(cheese, 0, -.3, .9))
    # tomato
    lit_capsule(cv, L, x - w * .8, y - h * .44, x + w * .8, y - h * .44, h * .05, (220, 45, 40))
    # lettuce: wavy frilly band that pokes out past the bun
    lpts = [(x - w, y - h * .5)] + wavy(x - w, x + w, y - h * .43, h * .08, 7) + [(x + w, y - h * .5)]
    cv.poly(lpts, L.shade(GREEN_LEAF, 0, -.2, .95))
    # top bun dome
    top = y - h
    dome = [(x - w * .92, y - h * .48)]
    for i in range(1, 16):
        a = math.pi * i / 16
        dome.append((x - w * .92 * math.cos(a), y - h * .48 - (h * .52) * math.sin(a) ** .8))
    dome.append((x + w * .92, y - h * .48))

    def bun_col(px, py):
        u = max(-1, min(1, (px - x) / (w * .92)))
        v = max(-1, min(1, (py - (y - h * .48)) / (h * .52)))
        return L.shade(c, u * .8, v * .9 - .2, math.sqrt(max(.05, 1 - u * u * .6)))
    cv.poly(dome, bun_col)
    # sesame seeds: a few pale flecks (rule: fixed pattern, not random, so all burgers match)
    for sx, sy in ((-.45, .3), (-.1, .16), (.3, .24), (.55, .4), (-.25, .42), (.1, .36), (-.6, .52), (.42, .1)):
        cv.ellipse(x + w * sx, top + h * sy, max(.6, w * .06), max(.45, h * .025), SESAME)
    hl(cv, L, x + (w * .35 if L.d[0] > 0 else -w * .35), top + h * .14, w * .2, h * .05, .35)


@concept("fries", height=.13, aspect=.8, row="front", setting="table", on_top=1.0,
         synonyms=["french fries", "french fry", "fry", "box of fries", "carton of fries"],
         default_color=(215, 35, 35))
def draw_fries(cv, ctx, inst):
    L, h, x, y = ctx.L, inst.h, inst.x, inst.y
    c = color_of(inst)                       # rule: prompt colour = the carton
    w = inst.w / 2
    fry = (250, 205, 70)
    # rule: a fan of upright yellow sticks spilling out of the carton top is the fries silhouette
    sticks = [(-.55, .62, -.25), (-.3, .93, -.1), (-.05, 1.0, .02), (.2, .9, .1), (.45, .7, .25),
              (-.42, .8, -.15), (.08, .82, -.03), (.33, .98, .15), (-.18, .7, -.05), (.55, .6, .3)]
    r = max(.8, w * .085)
    for sx, top, lean in sticks:
        bx = x + w * sx * .8
        tx = bx + lean * h * .25
        lit_capsule(cv, L, bx, y - h * .4, tx, y - h * top + r, r, scale(fry, .92 + .08 * ((sx * 7) % 1)))
    # carton: trapezoid, wider at top, with a curved (scalloped) front lip
    tw, bw = w * .95, w * .7
    ty = y - h * .55
    lip = [(x - tw, ty - h * .06)]
    for i in range(1, 12):
        t = i / 12
        lip.append((x - tw + 2 * tw * t, ty + math.sin(t * math.pi) * h * .1))
    lip.append((x + tw, ty - h * .06))
    pts = lip + [(x + bw, y), (x - bw, y)]
    cv.poly(pts, cyl_shade(L, c, x, tw))
    # rule: a pale emblem/arch on the carton front makes it read as branded fast-food packaging (no letters)
    em = (250, 205, 60) if inst.color not in ("yellow", "gold", "golden") else (200, 40, 40)
    cv.ellipse(x, y - h * .25, w * .3, h * .1, em)
    cv.ellipse(x, y - h * .22, w * .18, h * .07, cyl_shade(L, c, x, tw)(x, y - h * .2))


@concept("ice cream", height=.16, aspect=.55, row="front", setting="table", on_top=1.0,
         synonyms=["ice cream cone", "icecream", "ice cream sundae", "sundae", "gelato", "soft serve",
                   "scoop of ice cream"],
         default_color=(245, 160, 190))
def draw_ice_cream(cv, ctx, inst):
    L, h, x, y = ctx.L, inst.h, inst.x, inst.y
    c = color_of(inst)                       # rule: the prompt colour is the scoop
    w = inst.w / 2
    if inst.word in ("sundae", "sundaes", "ice cream sundae", "ice cream sundaes"):
        # rule: sundae = glass tulip cup on a foot, two scoops, sauce drips, cherry on top
        glass = (210, 230, 240)
        cv.ellipse(x, y - h * .03, w * .6, h * .04, L.shade(glass, 0, -.6, .8))
        lit_capsule(cv, L, x, y - h * .05, x, y - h * .28, max(.8, w * .1), glass)
        cup = [(x - w, y - h * .62), (x + w, y - h * .62), (x + w * .5, y - h * .3), (x - w * .5, y - h * .3)]
        lit_ellipse(cv, L, x - w * .45, y - h * .66, w * .5, h * .14, c)
        lit_ellipse(cv, L, x + w * .45, y - h * .66, w * .5, h * .14, c)
        lit_ellipse(cv, L, x, y - h * .8, w * .55, h * .15, lighter(c, .2))
        cv.poly(cup, cyl_shade(L, glass, x, w), alpha=.75)
        sauce = (95, 50, 30)
        cv.poly([(x - w * .5, y - h * .88), (x + w * .5, y - h * .88), (x + w * .4, y - h * .78), (x + w * .25, y - h * .68),
                 (x + w * .1, y - h * .78), (x - w * .15, y - h * .7), (x - w * .3, y - h * .8)], L.shade(sauce, 0, -.5, .8))
        lit_ellipse(cv, L, x, y - h * .92, w * .2, w * .2, (210, 20, 40))
        cv.capsule(x, y - h * .95, x + w * .2, y - h, max(.5, w * .04), (60, 120, 40))
        return
    # cone: tall waffle triangle (rule: point at the bottom, cross-hatch in darker brown)
    waffle = (215, 160, 85)
    ct = y - h * .55
    cone = [(x - w * .78, ct), (x + w * .78, ct), (x, y)]
    base_f = cyl_shade(L, waffle, x, w * .78)
    gs = max(2.2, w * .42)

    def waffle_f(px, py):
        # rule: waffle grid = two diagonal line families computed per pixel, so it stays inside the cone
        u, v = (px - x + py) / gs, (px - x - py) / gs
        du, dv = u % 1, v % 1
        b = base_f(px, py)
        return scale(b, .68) if min(du, 1 - du) < .16 or min(dv, 1 - dv) < .16 else b
    cv.poly(cone, waffle_f)
    # scoop with a drippy collar where it meets the cone (rule: the collar says "melting ice cream", not "ball")
    sy = y - h * .72
    lit_ellipse(cv, L, x, sy, w * .9, h * .22, c)
    drip = [(x - w * .95, ct - h * .02)] + [(x - w * .95 + w * 1.9 * i / 10, ct + (h * .07 if i % 3 == 1 else h * .015)) for i in range(11)] + [(x + w * .95, ct - h * .02), (x + w * .95, ct - h * .08), (x - w * .95, ct - h * .08)]
    cv.poly(drip, L.shade(c, 0, .2, .95))
    hl(cv, L, x + (w * .35 if L.d[0] > 0 else -w * .35), sy - h * .08, w * .22, h * .05, .45)


# ================================================================ baked goods
@concept("cookie", height=.03, aspect=2.2, row="front", setting="table", on_top=1.0,
         synonyms=["chocolate chip cookie", "biscuit"], default_color=(205, 145, 70))
def draw_cookie(cv, ctx, inst):
    L, h, x, y = ctx.L, inst.h, inst.x, inst.y
    c = color_of(inst)
    w = inst.w / 2
    # rule: cookie lies on the table, seen from above: a wide disc with a thin visible edge
    th = h * .22
    cv.ellipse(x, y - h * .5 + th * .5, w * .98, h * .5 - th * .3, L.shade(scale(c, .75), 0, .6, .7))
    cy = y - h * .5

    def crumb(px, py, b):
        return scale(b, .9 + .2 * noise(px * .7, py * 1.4, 11))
    lit_ellipse(cv, L, x, cy, w * .98, h * .44, lighter(c, .08), pattern=crumb)
    # rule: big dark chocolate chips are the identifying detail; fixed layout so they never clump
    chip = (70, 40, 25)
    for sx, sy in ((-.55, -.15), (-.2, .3), (.15, -.35), (.5, .1), (-.05, .02), (.3, .45), (-.45, .45), (.65, -.25)):
        cv.ellipse(x + w * sx, cy + h * .4 * sy, max(.7, w * .1), max(.6, h * .09), chip)


@concept("bread", height=.1, aspect=2.0, row="front", setting="table", on_top=1.0,
         synonyms=["loaf", "loaf of bread", "baguette", "french bread", "sourdough", "bread loaf"],
         plurals={"loaf": "loaves", "loaf of bread": "loaves of bread"}, default_color=(200, 130, 55))
def draw_bread(cv, ctx, inst):
    L, h, x, y = ctx.L, inst.h, inst.x, inst.y
    c = color_of(inst)
    w = inst.w / 2
    f = f_of(inst)
    score = lighter(c, .45)
    if "baguette" in inst.word or "french" in inst.word:
        # rule: baguette = very long thin stick lying slightly diagonal, with 4 pale diagonal slashes
        ax, ay = x - f * w * .9, y - h * .3
        bx, by = x + f * w * .9, y - h * .62
        r = h * .26
        lit_capsule(cv, L, ax, ay, bx, by, r, c)
        for k in range(4):
            t = .2 + k * .2
            px, py = ax + (bx - ax) * t, ay + (by - ay) * t
            cv.capsule(px - f * r * .55, py + r * .25, px + f * r * .55, py - r * .65, max(.6, r * .2), score)
        return
    # loaf: rounded rectangle with a domed top (rule: bigger dome over a flat base = bread, not a brick)
    base = y - h * .08
    pts = [(x - w * .95, base)]
    for i in range(0, 17):
        a = math.pi * i / 16
        pts.append((x - w * .95 * math.cos(a), y - h * .45 - h * .55 * math.sin(a) ** .55))
    pts.append((x + w * .95, base))

    def crust(px, py):
        u = max(-1, min(1, (px - x) / (w * .95)))
        v = max(-1, min(1, (py - (y - h * .5)) / (h * .5)))
        return L.shade(c, u * .7, v * .8 - .2, math.sqrt(max(.1, 1 - u * u * .5)))
    cv.poly(pts, crust)
    cv.ellipse(x, base, w * .95, h * .08, L.shade(scale(c, .8), 0, .6, .7))
    # rule: three pale diagonal score marks across the top crust
    for k in (-.45, 0, .45):
        sx = x + w * k
        cv.capsule(sx - w * .14, y - h * .72, sx + w * .14, y - h * .9, max(.7, h * .06), score)


@concept("croissant", height=.06, aspect=1.9, row="front", setting="table", on_top=1.0,
         synonyms=[], default_color=(225, 155, 60))
def draw_croissant(cv, ctx, inst):
    L, h, x, y = ctx.L, inst.h, inst.x, inst.y
    c = color_of(inst)
    w = inst.w / 2
    # rule: crescent = 7 overlapping rolls on an arch, fattest in the middle, horns curling down at the ends
    ax, ay, rx, ry = x, y - h * .2, w * .7, h * .42
    n = 7
    segs = []
    for i in range(n):
        t = i / (n - 1)
        ang = math.pi * (1.08 - 1.16 * t)          # from left-down horn over the top to right-down horn
        fat = math.sin(math.pi * (.12 + .76 * t))
        segs.append((ax + math.cos(ang) * rx, ay - math.sin(ang) * ry, fat, ang))
    order = sorted(range(n), key=lambda i: -abs(i - (n - 1) / 2))   # tips first, middle roll on top
    for i in order:
        cx, cy, fat, ang = segs[i]
        ex, ey = w * (.15 + .2 * fat), h * (.2 + .24 * fat)
        # rule: each roll gets a dark rim first, so overlapping rolls stay separate layers
        cv.ellipse(cx, cy, ex + max(.7, h * .04), ey + max(.7, h * .04), scale(c, .55), rot=math.pi / 2 - ang)
        lit_ellipse(cv, L, cx, cy, ex, ey, c, rot=math.pi / 2 - ang)
    hl(cv, L, x + (w * .2 if L.d[0] > 0 else -w * .2), y - h * .78, w * .12, h * .08, .35)


@concept("cupcake", height=.08, aspect=.85, row="front", setting="table", on_top=1.0,
         synonyms=["muffin", "fairy cake"], default_color=(245, 150, 190))
def draw_cupcake(cv, ctx, inst):
    L, h, x, y = ctx.L, inst.h, inst.x, inst.y
    c = color_of(inst)                        # rule: prompt colour = frosting
    w = inst.w / 2
    muffin = inst.word.startswith("muffin")
    # pleated paper wrapper: trapezoid narrower at the bottom with vertical stripes
    wrap = (120, 175, 225) if inst.color not in ("blue", "navy", "cyan", "turquoise", "teal") else (240, 240, 235)
    if muffin:
        wrap = (245, 240, 225)
    wt = y - h * .48
    pts = [(x - w * .82, wt), (x + w * .82, wt), (x + w * .6, y), (x - w * .6, y)]
    cv.poly(pts, cyl_shade(L, wrap, x, w * .82))
    for k in range(-3, 4):
        t = k / 3.5
        cv.capsule(x + w * .82 * t, wt + h * .03, x + w * .6 * t, y - h * .02, max(.5, w * .035), scale(wrap, .72))
    if muffin:
        # rule: muffin = domed brown top that spills over, no frosting
        lit_ellipse(cv, L, x, wt - h * .12, w * .98, h * .28, c if inst.color else (165, 100, 50),
                    pattern=lambda px, py, b: scale(b, .9 + .2 * noise(px, py, 4)))
        return
    # frosting: stacked swirl tiers getting smaller (rule: tiered swirl = cupcake, not a muffin)
    lit_ellipse(cv, L, x, wt - h * .06, w * .98, h * .16, c)
    lit_ellipse(cv, L, x, wt - h * .2, w * .78, h * .15, lighter(c, .08))
    lit_ellipse(cv, L, x, wt - h * .33, w * .52, h * .13, lighter(c, .14))
    # cherry on top
    cherry = (215, 25, 45) if inst.color not in ("red", "crimson", "scarlet", "maroon") else (250, 245, 240)
    lit_ellipse(cv, L, x, y - h * .9, w * .2, h * .1, cherry)
    cv.capsule(x, y - h * .96, x + w * .15, y - h, max(.5, w * .04), (70, 120, 40))
    # sprinkles
    for k, (sx, sy) in enumerate(((-.6, .58), (-.2, .55), (.3, .6), (.55, .5), (-.4, .68), (.1, .72), (.3, .76))):
        col = ((250, 230, 60), (90, 170, 240), (255, 255, 255), (120, 200, 90))[k % 4]
        cv.capsule(x + w * sx, y - h * sy, x + w * (sx + .1), y - h * (sy + .02), max(.45, w * .03), col)


@concept("pie", height=.07, aspect=1.9, row="front", setting="table", on_top=1.0,
         synonyms=["apple pie", "cherry pie", "pumpkin pie", "blueberry pie", "tart", "fruit pie"],
         implied_colors={"cherry pie": "red", "blueberry pie": "purple"}, default_color=(185, 40, 55))
def draw_pie(cv, ctx, inst):
    L, h, x, y = ctx.L, inst.h, inst.x, inst.y
    c = color_of(inst)                       # rule: prompt colour = filling showing through the lattice
    w = inst.w / 2
    crust = (225, 165, 80)
    if inst.word.startswith(("apple pie", "pumpkin pie")) and not inst.color:
        c = (215, 120, 40) if "pumpkin" in inst.word else (225, 180, 90)
    # tin: sloped side band
    top = y - h * .62
    ry = h * .38
    cv.ellipse(x, y - h * .2, w * .85, ry * .7, L.shade((170, 170, 175), 0, .5, .8))
    cv.poly([(x - w, top), (x + w, top), (x + w * .85, y - h * .2), (x - w * .85, y - h * .2)], cyl_shade(L, (185, 185, 190), x, w))
    # filling
    cv.ellipse(x, top, w * .96, ry, L.shade(c, 0, -.6, .8))
    # rule: lattice strips (3 x 3) in golden crust colour over the filling
    lw = max(.8, h * .07)
    for k in (-.5, 0, .5):
        hw = w * .92 * math.sqrt(max(0, 1 - k * k))
        cv.capsule(x - hw, top + ry * k, x + hw, top + ry * k, lw, L.shade(crust, 0, -.5, .85))
        hv = ry * .92 * math.sqrt(max(0, 1 - k * k))
        cv.capsule(x + w * k, top - hv, x + w * k, top + hv, lw * 1.1, L.shade(crust, 0, -.5, .85))
    # fluted rim: ring of crust bumps (rule: crimped edge = pie)
    for i in range(20):
        a = 2 * math.pi * i / 20
        lit_ellipse(cv, L, x + math.cos(a) * w * .95, top + math.sin(a) * ry * .95, max(.8, w * .1), max(.7, ry * .2), crust)


# ================================================================ dairy / eggs
@concept("cheese", height=.07, aspect=1.5, row="front", setting="table", on_top=1.0,
         synonyms=["wedge of cheese", "cheese wedge", "swiss cheese", "block of cheese", "cheddar"],
         default_color=(250, 200, 50))
def draw_cheese(cv, ctx, inst):
    L, h, x, y = ctx.L, inst.h, inst.x, inst.y
    c = color_of(inst)
    w = inst.w / 2
    f = f_of(inst)
    # rule: classic wedge: tall rectangular back face, triangular top sloping to a point, holes on every face
    X = lambda u: x + f * u * w
    back = [(X(-1), y - h * .55), (X(-.35), y - h * .55), (X(-.35), y), (X(-1), y)]
    front = [(X(-.35), y - h * .55), (X(1), y - h * .42), (X(1), y), (X(-.35), y)]
    topf = [(X(-1), y - h * .55), (X(-.55), y - h), (X(1), y - h * .42), (X(-.35), y - h * .55)]
    cv.poly(front, L.shade(c, 0, 0, 1))
    cv.poly(back, L.shade(c, -f, 0, .5))
    cv.poly(topf, L.shade(lighter(c, .15), 0, -1, .4))
    hole = scale(c, .62)
    # rule: holes are dark ovals; some cut the edges as notches so the silhouette is swiss cheese
    for u, v, r in ((-.1, .3, .12), (.45, .2, .09), (.75, .32, .07), (.15, .1, .06), (-.75, .3, .1), (-.55, .1, .07)):
        cv.ellipse(X(u), y - h * v, w * r, h * r * 1.3, hole)
    for u, v, r in ((-.55, .7, .08), (.1, .6, .06)):
        cv.ellipse(X(u), y - h * v, w * r * 1.1, h * r * .8, scale(c, .7))


@concept("egg", height=.06, aspect=1.3, row="front", setting="table", on_top=1.0,
         synonyms=["fried egg", "boiled egg", "hard boiled egg", "chicken egg", "sunny side up"],
         default_color=(245, 238, 225))
def draw_egg(cv, ctx, inst):
    L, h, x, y = ctx.L, inst.h, inst.x, inst.y
    c = color_of(inst)
    w = inst.w / 2
    if "fried" in inst.word or "sunny" in inst.word:
        # rule: fried egg = flat wobbly white blob seen from above + raised round yolk off-centre
        white = c if inst.color in (None, "white") else (250, 250, 248)
        if inst.color is None:
            white = (252, 252, 250)
        cy = y - h * .3
        pts = []
        for i in range(24):
            a = 2 * math.pi * i / 24
            rr = 1 + .1 * math.sin(a * 3 + 1) + .06 * math.sin(a * 5)
            pts.append((x + math.cos(a) * w * .95 * rr / 1.12, cy + math.sin(a) * h * .3 * rr / 1.12))
        cv.poly(pts, L.shade(white, 0, -.6, .8))
        yolk = (255, 180, 10) if inst.color in (None, "white") else c
        # rule: yolk drawn with a flat bright fill + lit top, never shaded dark (dark yellow reads olive)
        cv.ellipse(x + w * .1, cy - h * .08, w * .34, h * .26, scale(yolk, .9))
        cv.ellipse(x + w * .08, cy - h * .12, w * .28, h * .2, yolk)
        hl(cv, L, x + w * .02, cy - h * .2, w * .1, h * .06, .7)
        return
    # whole egg: upright oval, narrower on top (rule: egg = asymmetric oval, wide bottom)
    rx = h * .38
    cy = y - h * .5
    shell = c if inst.color else (240, 225, 205)
    pts = []
    for i in range(32):
        a = 2 * math.pi * i / 32
        s = math.sin(a)
        k = 1 - .18 * max(0, -s)          # narrower toward the top (sin<0 = up)
        pts.append((x + math.cos(a) * rx * k, cy + s * h * .5))

    def sh(px, py):
        u = max(-1, min(1, (px - x) / rx))
        v = max(-1, min(1, (py - cy) / (h * .5)))
        return L.shade(shell, u, v, math.sqrt(max(0, 1 - min(1, u * u + v * v * .5))))
    cv.poly(pts, sh)
    hl(cv, L, x + (rx * .35 if L.d[0] > 0 else -rx * .35), cy - h * .2, rx * .2, h * .1, .45)


@concept("milk", height=.2, aspect=.55, row="front", setting="table", on_top=1.0,
         synonyms=["milk carton", "carton of milk", "glass of milk"], default_color=(60, 120, 210))
def draw_milk(cv, ctx, inst):
    L, h, x, y = ctx.L, inst.h, inst.x, inst.y
    c = color_of(inst)                       # rule: prompt colour = the carton's printed band and cap
    w = inst.w / 2
    if "glass" in inst.word:
        glass_of(cv, ctx, inst, (250, 250, 245) if inst.color is None else c, straw=False)
        return
    # rule: gable-top carton: white box, triangular roof, fin on top, coloured band = milk
    white = (248, 248, 245)
    bw = w * .72
    shoulder = y - h * .66
    d = w * .5
    cv.poly([(x - bw, shoulder), (x + bw * .1, shoulder), (x + bw * .1, y), (x - bw, y)], L.shade(white, -.2, 0, 1))
    cv.poly([(x + bw * .1, shoulder), (x + bw * .1 + d, shoulder - h * .04), (x + bw * .1 + d, y - h * .04), (x + bw * .1, y)],
            L.shade(white, .9, 0, .4))
    # roof: front slope + gable triangle on the side
    cv.poly([(x - bw, shoulder), (x + bw * .1, shoulder), (x + bw * .1, y - h * .86), (x - bw, y - h * .86)], L.shade(white, -.2, -.7, .7))
    cv.poly([(x + bw * .1, shoulder), (x + bw * .1 + d, shoulder - h * .04), (x + bw * .1 + d * .5, y - h * .9), (x + bw * .1, y - h * .86)],
            L.shade(white, .9, -.2, .4))
    cv.poly([(x - bw, y - h * .86), (x + bw * .1 + d * .5, y - h * .9), (x + bw * .1 + d * .5, y - h), (x - bw, y - h * .96)], L.shade(white, 0, -.4, .9))
    # coloured band + side band
    cv.poly([(x - bw, y - h * .5), (x + bw * .1, y - h * .5), (x + bw * .1, y - h * .16), (x - bw, y - h * .16)], L.shade(c, -.2, 0, 1))
    cv.poly([(x + bw * .1, y - h * .5), (x + bw * .1 + d, y - h * .54), (x + bw * .1 + d, y - h * .2), (x + bw * .1, y - h * .16)], L.shade(c, .9, 0, .4))
    # rule: a white drop / cow-spot emblem in the band
    cv.ellipse(x - bw * .45, y - h * .33, bw * .28, h * .09, white)
    lit_ellipse(cv, L, x - bw * .3, y - h * .78, bw * .16, bw * .14, c)    # cap on the roof slope


def glass_of(cv, ctx, inst, drink, straw=True, garnish=None):
    """Tall tumbler holding a drink (shared by milk and juice)."""
    L, h, x, y = ctx.L, inst.h, inst.x, inst.y
    w = inst.w / 2
    gw = w * .7
    top, lvl = y - h * .82, y - h * .66
    glass = (210, 228, 238)
    if straw:   # rule: a striped straw leaning out of the glass = cold drink
        sx = x + gw * .3
        cv.capsule(sx, y - h * .2, sx + gw * .55, y - h * .98, max(.7, w * .07), (240, 60, 70))
        cv.capsule(sx + gw * .45, y - h * .82, sx + gw * .55, y - h * .98, max(.7, w * .07), (250, 250, 250))
    side = cyl_shade(L, glass, x, gw)
    cv.poly([(x - gw, top), (x + gw, top), (x + gw * .86, y), (x - gw * .86, y)], side, alpha=.55)
    dside = cyl_shade(L, drink, x, gw)
    cv.poly([(x - gw * .97, lvl), (x + gw * .97, lvl), (x + gw * .84, y - h * .03), (x - gw * .84, y - h * .03)], dside)
    cv.ellipse(x, lvl, gw * .97, h * .05, L.shade(lighter(drink, .15), 0, -.7, .7))
    cv.ellipse(x, y - h * .03, gw * .84, h * .04, dside)
    cv.ellipse(x, top, gw, h * .05, lighter(glass, .4), alpha=.7)
    cv.ellipse(x, top, gw * .88, h * .035, mix(glass, (120, 140, 150), .3), alpha=.5)
    if garnish:   # rule: citrus wheel on the rim says juice
        gx = x - gw * .75
        lit_ellipse(cv, L, gx, top + h * .02, w * .3, w * .3, garnish)
        cv.ellipse(gx, top + h * .02, w * .2, w * .2, lighter(garnish, .45))
        for k in range(3):
            a = k * math.pi / 3
            cv.capsule(gx - math.cos(a) * w * .18, top + h * .02 - math.sin(a) * w * .18,
                       gx + math.cos(a) * w * .18, top + h * .02 + math.sin(a) * w * .18, max(.4, w * .025), garnish)
    gx = x + (gw * .6 if L.d[0] > 0 else -gw * .6)
    cv.capsule(gx, top + h * .1, gx * .95 + x * .05, y - h * .1, max(.6, w * .07), (255, 255, 255), alpha=.55)


@concept("juice", height=.14, aspect=.6, row="front", setting="table", on_top=1.0,
         synonyms=["glass of juice", "orange juice", "apple juice", "lemonade", "smoothie", "glass of orange juice"],
         implied_colors={"apple juice": "golden"}, default_color=(250, 150, 30))
def draw_juice(cv, ctx, inst):
    c = color_of(inst)                       # rule: prompt colour = the drink
    if inst.word.startswith("lemonade") and not inst.color:
        c = (250, 235, 120)
    gar = (250, 200, 40) if inst.word.startswith("lemonade") else (250, 150, 30)
    if inst.color == "orange" or (inst.color is None and gar == (250, 150, 30)):
        gar = (250, 150, 30)
    glass_of(cv, ctx, inst, c, straw=True, garnish=gar)


# ================================================================ fruit
def leaf(cv, L, x, y, length, ang, col=GREEN_LEAF, width=.38):
    """Pointed leaf from (x, y) along angle ang."""
    cx, cy = x + math.cos(ang) * length * .5, y + math.sin(ang) * length * .5
    lit_ellipse(cv, L, cx, cy, length * .5, length * width * .5, col, rot=ang)


@concept("strawberry", height=.045, aspect=.85, row="front", setting="table", on_top=1.0,
         synonyms=[], default_color=(225, 30, 45))
def draw_strawberry(cv, ctx, inst):
    L, h, x, y = ctx.L, inst.h, inst.x, inst.y
    c = color_of(inst)
    w = inst.w / 2
    # rule: rounded-triangle (heart) body, point at the bottom, wide shoulders under a green star of sepals
    top = y - h * .82
    pts = []
    for i in range(33):
        t = i / 32
        a = math.pi * t                       # left shoulder -> bottom point -> right shoulder
        px = x - math.cos(a) * w * (1 - .1 * math.sin(a)) * (1 - .55 * math.sin(a) ** 3)
        py = top + (y - top) * math.sin(a) ** 1.6
        pts.append((px, py))
    pts += [(x + w * .7, top - h * .1), (x - w * .7, top - h * .1)]

    def body(px, py):
        u = max(-1, min(1, (px - x) / w))
        v = max(-1, min(1, (py - (top + h * .25)) / (h * .6)))
        return L.shade(c, u, v * .7, math.sqrt(max(.05, 1 - u * u * .8)))
    cv.poly(pts, body)
    # rule: pale seeds in a staggered grid
    seed = (250, 230, 120)
    for r, row in enumerate((.12, .32, .52, .7)):
        n = 4 - r // 2
        for k in range(n):
            u = (k - (n - 1) / 2) / max(1, n - 1) * (1.2 - row)
            cv.ellipse(x + w * u + (w * .08 if r % 2 else 0), top + (y - top) * row, max(.45, w * .055), max(.6, h * .04), seed)
    # sepals: green star on top + stem
    for a in (-2.6, -2.0, -1.57, -1.1, -.5):
        leaf(cv, L, x, top - h * .04, w * .65, a + math.pi if a > -1.57 else a, GREEN_LEAF, .5)
    for a in (-2.8, -.35, -2.2, -.95):
        leaf(cv, L, x, top, w * .7, a + (0 if a < -1.6 else 0) + (math.pi * 0), GREEN_LEAF, .45)
    lit_capsule(cv, L, x, top, x + w * .1, y - h, max(.6, w * .07), (90, 140, 50))


@concept("grapes", height=.13, aspect=.75, row="front", setting="table", on_top=1.0,
         synonyms=["grape", "bunch of grapes", "grape bunch"], default_color=(120, 50, 140))
def draw_grapes(cv, ctx, inst):
    L, h, x, y = ctx.L, inst.h, inst.x, inst.y
    c = color_of(inst)
    w = inst.w / 2
    # rule: inverted triangle of round berries (rows 4-3-3-2-1) hanging from a stem with one leaf = bunch of grapes
    rows = [4, 4, 3, 2, 1]
    r = w * .27
    top = y - h * .78
    dy = (y - r - top) / (len(rows) - 1)
    lit_capsule(cv, L, x, top - r * .6, x + w * .1, y - h, max(.7, w * .07), STEM)
    leaf(cv, L, x + w * .08, y - h * .93, w * .75, -.35, GREEN_LEAF, .6)
    for ri, n in enumerate(rows):
        for k in range(n):
            bx = x + (k - (n - 1) / 2) * r * 1.65
            by = top + ri * dy
            cv.ellipse(bx, by, r * 1.06, r * 1.06, scale(c, .55))
            lit_ellipse(cv, L, bx, by, r, r, c)
            hl(cv, L, bx + r * .35 * (1 if L.d[0] > 0 else -1), by - r * .35, r * .22, r * .18, .5)


@concept("watermelon", height=.08, aspect=1.7, row="front", setting="table", on_top=1.0,
         synonyms=["watermelon slice", "slice of watermelon", "whole watermelon", "melon"],
         default_color=(235, 55, 70))
def draw_watermelon(cv, ctx, inst):
    L, h, x, y = ctx.L, inst.h, inst.x, inst.y
    c = color_of(inst)
    w = inst.w / 2
    rind = (45, 135, 50)
    if "whole" in inst.word or inst.word.startswith("melon"):
        # rule: whole melon = big green oval with dark wavy stripes along its length
        cy = y - h * .5

        def stripes(px, py, b):
            u = (py - cy) / (h * .5) + .12 * math.sin((px - x) / w * 5)
            return scale(b, .55) if math.sin(u * 7) > .35 else b
        lit_ellipse(cv, L, x, cy, w * .98, h * .5, (75, 165, 65) if inst.color is None else c, pattern=stripes)
        return
    # slice: a half-disc (flat cut edge on top) seen from the front: red flesh, white band, green rind, black seeds
    cx, cy = x, y - h * .98
    R, RY = w * .98, h * .96

    def arc(k):
        return [(cx - R * k * math.cos(math.pi * i / 24), cy + RY * k * math.sin(math.pi * i / 24)) for i in range(25)]
    cv.poly(arc(1.0), L.shade(rind, 0, .5, .8))
    cv.poly(arc(.9), (235, 245, 215))
    cv.poly(arc(.84), lambda px, py: L.shade(c, (px - cx) / R * .5, -.4, .85))
    # rule: teardrop seeds in a ring
    for k in range(7):
        a = math.pi * (k + .5) / 7
        sx, sy = cx - R * .55 * math.cos(a), cy + RY * .5 * math.sin(a)
        cv.ellipse(sx, sy, max(.6, w * .045), max(.8, h * .08), (30, 20, 20))
    for k in range(3):
        a = math.pi * (k + 1) / 4
        cv.ellipse(cx - R * .28 * math.cos(a), cy + RY * .22 * math.sin(a), max(.6, w * .04), max(.8, h * .07), (30, 20, 20))


@concept("lemon", height=.06, aspect=1.4, row="front", setting="table", on_top=1.0,
         synonyms=["lime"], implied_colors={"lime": "lime"}, default_color=(250, 220, 40))
def draw_lemon(cv, ctx, inst):
    L, h, x, y = ctx.L, inst.h, inst.x, inst.y
    c = color_of(inst)
    w = inst.w / 2
    cy = y - h * .5
    # rule: oval with little pointed nubs at both ends (the nubs are what separate a lemon from an egg/ball)
    for s in (-1, 1):
        cv.poly([(x + s * w * .7, cy - h * .2), (x + s * w, cy), (x + s * w * .7, cy + h * .2)], L.shade(c, s, 0, .5))
    bright = lighter(c, .1)

    def peel(px, py, b):
        return scale(b, .95 + .1 * noise(px * 1.5, py * 1.5, 7))
    cv.ellipse(x, cy, w * .8, h * .5, lambda px, py: mix(bright, scale(c, .78), ((px - x) * -L.d[0] / w + (py - cy) / h) * .6 + .3))
    lit_ellipse(cv, L, x, cy, w * .8, h * .5, bright, pattern=peel, alpha=.45)
    hl(cv, L, x + (w * .3 if L.d[0] > 0 else -w * .3), cy - h * .22, w * .18, h * .08, .5)


@concept("cherry", height=.07, aspect=.95, row="front", setting="table", on_top=1.0,
         synonyms=["pair of cherries"], default_color=(200, 15, 40))
def draw_cherry(cv, ctx, inst):
    L, h, x, y = ctx.L, inst.h, inst.x, inst.y
    c = color_of(inst)
    w = inst.w / 2
    r = h * .24
    # rule: two glossy balls whose long thin stems meet at one point at the top, with a leaf = cherries
    jx, jy = x + w * .1, y - h * .97
    balls = [(x - w * .48, y - r), (x + w * .52, y - r * 1.05)]
    if "pair" not in inst.word:
        # rule: "a cherry" / "three cherries" = one ball per instance so counts stay honest; curved stem + leaf
        r = h * .33
        balls = [(x - w * .1, y - r)]
        jx, jy = x + w * .25, y - h * .97
    for bx, by in balls:
        cv.capsule(bx, by - r * .7, (bx + jx) / 2 - w * .05, (by + jy) / 2, max(.6, h * .03), (90, 120, 40))
        cv.capsule((bx + jx) / 2 - w * .05, (by + jy) / 2, jx, jy, max(.6, h * .03), (90, 120, 40))
    leaf(cv, L, jx, jy, w * .55, -.3, GREEN_LEAF, .5)
    for bx, by in balls:
        cv.ellipse(bx, by, r * 1.05, r, scale(c, .5))
        lit_ellipse(cv, L, bx, by, r, r * .95, c)
        cv.ellipse(bx, by - r * .7, r * .2, r * .1, scale(c, .45))
        hl(cv, L, bx + r * .38 * (1 if L.d[0] > 0 else -1), by - r * .35, r * .25, r * .18, .7)


@concept("pineapple", height=.28, aspect=.5, row="front", setting="table", on_top=1.0,
         synonyms=[], default_color=(220, 165, 45))
def draw_pineapple(cv, ctx, inst):
    L, h, x, y = ctx.L, inst.h, inst.x, inst.y
    c = color_of(inst)
    w = inst.w / 2
    cy, ry = y - h * .3, h * .3
    # crown: fan of long spiky green leaves (rule: spiky crown on an oval body = pineapple)
    crown = (60, 140, 55)
    base = y - h * .58
    for a, ln in ((-.7, .3), (-2.44, .3), (-1.1, .4), (-2.04, .4), (-1.35, .46), (-1.79, .46), (-1.57, .48)):
        ex, ey = x + math.cos(a) * h * ln * .7, base + math.sin(a) * h * ln
        cv.poly([(x - w * .3, base + h * .03), (ex, ey), (x + w * .3, base + h * .03)], L.shade(crown, math.cos(a), -.3, .8))
        cv.poly([(x - w * .3, base + h * .03), (ex, ey), (x, base + h * .03)], L.shade(scale(crown, .8), math.cos(a), -.3, .8))
        cv.capsule(x, base, ex, ey, max(.4, w * .03), lighter(crown, .25), alpha=.6)

    def diamonds(px, py, b):
        u, v = (px - x) / (w * .3), (py - cy) / (h * .1)
        d1, d2 = (u + v) % 1, (u - v) % 1
        if min(d1, 1 - d1) < .12 or min(d2, 1 - d2) < .12:
            return scale(b, .6)
        return b
    lit_ellipse(cv, L, x, cy, w * .9, ry, c, pattern=diamonds)


@concept("pear", height=.1, aspect=.75, row="front", setting="table", on_top=1.0,
         synonyms=[], default_color=(185, 200, 60))
def draw_pear(cv, ctx, inst):
    L, h, x, y = ctx.L, inst.h, inst.x, inst.y
    c = color_of(inst)
    w = inst.w / 2
    # rule: small round top + big round bottom joined smoothly (the waist) = pear, not apple
    rb = w * .95
    cb = y - rb * .95
    rt = w * .5
    ct = y - h * .7
    side = lambda px, py: L.shade(c, max(-1, min(1, (px - x) / rb)), max(-1, min(1, (py - (y - h * .5)) / (h * .5))) * .7,
                                  math.sqrt(max(.05, 1 - min(1, ((px - x) / rb) ** 2))))
    cv.poly([(x - rt, ct), (x + rt, ct), (x + rb * .9, cb), (x - rb * .9, cb)], side)
    cv.ellipse(x, ct, rt, rt * 1.05, side)
    cv.ellipse(x, cb, rb, rb * .95, side)
    lit_capsule(cv, L, x, ct - rt * .9, x + w * .1, y - h, max(.7, w * .07), STEM)
    leaf(cv, L, x + w * .08, y - h * .95, w * .5, -.4, GREEN_LEAF, .5)
    hl(cv, L, x + (rb * .4 if L.d[0] > 0 else -rb * .4), cb - rb * .35, rb * .2, rb * .14, .4)


@concept("peach", height=.075, aspect=1.0, row="front", setting="table", on_top=1.0,
         synonyms=["nectarine", "apricot"], default_color=(250, 165, 100))
def draw_peach(cv, ctx, inst):
    L, h, x, y = ctx.L, inst.h, inst.x, inst.y
    c = color_of(inst)
    r = h * .48
    cy = y - r
    blush = (225, 70, 70) if inst.color is None else scale(c, .8)

    def fuzz(px, py, b):   # rule: red blush on one side fading to golden orange = peach
        t = max(0, min(1, .5 + ((px - x) * .7 - (py - cy) * .7) / r * .6))
        return mix(b, blush, t * .55)
    lit_ellipse(cv, L, x, cy, r * 1.04, r, c, pattern=fuzz)
    # rule: vertical crease from the stem down one side
    pts = [(x + math.sin(t * math.pi * .9) * r * .25, cy - r * .9 + t * r * 1.5) for t in (i / 8 for i in range(9))]
    for a, b in zip(pts, pts[1:]):
        cv.capsule(a[0], a[1], b[0], b[1], max(.5, r * .045), scale(mix(c, blush, .4), .6), alpha=.8)
    leaf(cv, L, x, cy - r * .92, r * .75, -.5, GREEN_LEAF, .45)
    cv.capsule(x, cy - r * .85, x - r * .05, cy - r * 1.05, max(.6, r * .06), STEM)


# ================================================================ vegetables
@concept("tomato", height=.065, aspect=1.25, row="front", setting="table", on_top=1.0,
         synonyms=["cherry tomato"], default_color=(225, 40, 30))
def draw_tomato(cv, ctx, inst):
    L, h, x, y = ctx.L, inst.h, inst.x, inst.y
    c = color_of(inst)
    w = inst.w / 2
    cy = y - h * .48
    # rule: slightly squashed glossy sphere with faint lobes + green star calyx on top = tomato, not apple
    lit_ellipse(cv, L, x - w * .35, cy, w * .6, h * .46, c)
    lit_ellipse(cv, L, x + w * .35, cy, w * .6, h * .46, c)
    lit_ellipse(cv, L, x, cy + h * .02, w * .75, h * .47, c)
    top = cy - h * .4
    cal = (60, 135, 45)
    for dx in (-.3, .3):   # lobe creases
        cv.capsule(x + dx * w, top + h * .1, x + dx * w * 1.15, cy + h * .25, max(.4, w * .03), darker(c, .8), alpha=.35)
    # rule: the calyx is a big flat green STAR of six sepals radiating all round the stem dimple (seen from slightly
    # above) -- a single leaf on a stalk would say apple
    tc = top + h * .05
    cal = (70, 165, 50)
    for k in range(6):
        ang = k * math.pi / 3 + .3
        ex, ey = x + math.cos(ang) * w * .68, tc + math.sin(ang) * h * .2
        px_, py_ = -math.sin(ang) * w * .14, math.cos(ang) * h * .06
        cv.poly([(x + px_, tc + py_), (ex, ey), (x - px_, tc - py_)], L.shade(cal, 0, -.6, .8))
    lit_capsule(cv, L, x, top, x + w * .06, top - h * .14, max(.7, w * .06), cal)
    hl(cv, L, x + (w * .38 if L.d[0] > 0 else -w * .38), cy - h * .2, w * .14, h * .1, .65)


@concept("corn", height=.05, aspect=3.2, row="front", setting="table", on_top=1.0,
         synonyms=["corn on the cob", "ear of corn", "corncob", "maize", "sweetcorn", "sweet corn"],
         default_color=(250, 205, 45))
def draw_corn(cv, ctx, inst):
    L, h, x, y = ctx.L, inst.h, inst.x, inst.y
    c = color_of(inst)
    w = inst.w / 2
    f = f_of(inst)
    # rule: cob lies on the table: a long rounded capsule packed with rows of plump, individually lit kernels (each
    # a little rounded tile with its own highlight, rows bending round the cob), green husk leaves peeled back at
    # one end with veins, a few pale silk threads, and a soft shadow
    ax, bx = x - f * w * .45, x + f * w * .92
    cy = y - h * .5
    r = h * .45
    cv.ellipse(x + f * w * .2, y - h * .02, w * .75, h * .1, (0, 0, 0), alpha=.2)
    lit_capsule(cv, L, ax, cy, bx - f * r * .3, cy, r, scale(c, .7))
    kx0, kx1 = min(ax, bx - f * r * .3), max(ax, bx - f * r * .3)
    kw = r * .5
    rows = 7
    for j in range(rows):
        t = -1 + 2 * (j + .5) / rows
        ky = cy + t * r * .92
        kh = r * .92 * 2 / rows * math.sqrt(max(.05, 1 - t * t)) * .95
        off = (j % 2) * kw * .5
        n = int((kx1 - kx0) / kw) + 1
        for i in range(n):
            kx = kx0 + off + i * kw
            # shrink kernels near the rounded tip
            d_end = min(kx - kx0, kx1 - kx) / r
            if d_end < 0:
                continue
            sc = min(1.0, .4 + d_end * .9)
            if kh * sc < .3:
                continue
            col = L.shade(c, 0, t * .9, math.sqrt(max(0.0, 1 - t * t)))
            cv.ellipse(kx, ky, kw * .52 * sc, kh * .56 * sc, col)
            cv.ellipse(kx - kw * .1, ky - kh * .15, kw * .14 * sc, kh * .14 * sc, lighter(col, .45), alpha=.8)
    husk = (110, 175, 70)
    hx = x - f * w * .4
    for dy, tip in ((-.55, (-.98, -.15)), (.5, (-.95, .35)), (0, (-1.0, .1))):
        pts = [(hx, cy + r * dy - r * .5), (hx + f * w * .25, cy + r * dy * .7), (hx, cy + r * dy + r * .5), (x + f * w * tip[0], cy + r * tip[1])]
        cv.poly(pts, L.shade(husk if dy else lighter(husk, .15), 0, dy - .3, .8))
        cv.capsule(hx + f * w * .15, cy + r * dy * .8, x + f * w * (tip[0] + .05), cy + r * tip[1], max(.4, h * .02), darker(husk, .75), alpha=.7)
    for k in range(3):
        cv.capsule(hx + f * w * .2, cy - r * .2 + k * r * .2, hx - f * w * .1, cy - r * .6 + k * r * .5, max(.35, h * .012), (240, 225, 160), alpha=.8)


@concept("pumpkin", height=.3, aspect=1.3, row="front", setting="field", on_top=1.0,
         synonyms=["jack o lantern", "jackolantern", "gourd", "squash"],
         plurals={"jack o lantern": "jack o lanterns"}, default_color=(240, 120, 20))
def draw_pumpkin(cv, ctx, inst):
    L, h, x, y = ctx.L, inst.h, inst.x, inst.y
    c = color_of(inst)
    w = inst.w / 2
    cy, ry = y - h * .42, h * .42
    # rule: 5 overlapping vertical ribs (outer ones darker) + a thick crooked stem = pumpkin
    for u, k, sh in ((-.62, .42, .78), (.62, .42, .78), (-.3, .45, .9), (.3, .45, .9), (0, .42, 1.0)):
        cv.ellipse(x + w * u, cy, w * k + 1, ry + .6, scale(c, .55))
        lit_ellipse(cv, L, x + w * u, cy, w * k, ry, scale(c, sh))
    stem = (95, 115, 45)
    lit_capsule(cv, L, x, cy - ry * .85, x + w * .1, y - h * .98, max(1, w * .1), stem)
    if "jack" in inst.word:
        night = ctx.time in ("night", "sunset")
        # rule: carved face: triangle eyes, triangle nose, jagged grin; glows yellow inside at night
        hole = (255, 210, 70) if night else (55, 25, 10)
        if night:
            cv.ellipse(x, cy, w * 1.4, ry * 1.4, (255, 180, 60), alpha=.18)
        for s in (-1, 1):
            ex = x + s * w * .32
            cv.poly([(ex - w * .16, cy - ry * .05), (ex + w * .16, cy - ry * .05), (ex + s * w * .02, cy - ry * .45)], hole)
        cv.poly([(x - w * .08, cy + ry * .15), (x + w * .08, cy + ry * .15), (x, cy - ry * .02)], hole)
        mouth = [(x - w * .55, cy + ry * .28)]
        n = 6
        for i in range(n + 1):
            t = i / n
            mouth.append((x - w * .55 + w * 1.1 * t, cy + ry * (.25 + .12 * math.sin(t * math.pi)) + (ry * .14 if i % 2 else 0)))
        for i in range(n, -1, -1):
            t = i / n
            mouth.append((x - w * .55 + w * 1.1 * t, cy + ry * (.32 + .42 * math.sin(t * math.pi)) - (ry * .12 if i % 2 == 0 and 0 < i < n else 0)))
        cv.poly(mouth, hole)
    else:
        leaf(cv, L, x + w * .1, y - h * .9, w * .4, -.2, (70, 140, 50), .55)


# ================================================================ dishes
@concept("noodles", height=.12, aspect=1.6, row="front", setting="table", on_top=1.0,
         synonyms=["noodle", "ramen", "bowl of noodles", "bowl of ramen", "spaghetti", "pasta", "udon", "pho", "bowl of pho", "chicken pho", "beef pho", "noodle soup"],
         default_color=(205, 45, 40))
def draw_noodles(cv, ctx, inst):
    L, h, x, y = ctx.L, inst.h, inst.x, inst.y
    c = color_of(inst)                       # rule: prompt colour = the bowl
    w = inst.w / 2
    f = f_of(inst)
    ry = w * .28
    top = y - h * .6
    noodle = (250, 220, 120)
    ramen = "ramen" in inst.word or "pho" in inst.word or inst.word.startswith("udon")
    pasta = "spaghetti" in inst.word or "pasta" in inst.word
    # rule: chopsticks lean out of the bowl at the back first, so the bowl rim overlaps them
    if not pasta:
        for k in (0, 1):
            sx = x + f * w * (.05 + k * .14)
            cv.capsule(sx, top, sx + f * w * (.75 + k * .1), y - h * (1.0 - k * .04), max(.7, h * .03), (175, 120, 60))
    # bowl body
    body_h = (y - h * .04) - top
    side = cyl_shade(L, c, x, w)
    cv.poly([(x - w, top)] + [(x - w * math.cos(a * math.pi / 16), top + body_h * math.sin(a * math.pi / 16)) for a in range(1, 16)]
            + [(x + w, top)], side)
    cv.ellipse(x, y - h * .04, w * .35, h * .05, L.shade(scale(c, .75), 0, .5, .8))
    # rim + broth + noodles heaped above the rim (rule: wavy pale strands spilling over = noodles)
    cv.ellipse(x, top, w, ry, L.shade(lighter(c, .35), 0, -.8, .6))
    broth = (215, 150, 70) if not pasta else (200, 60, 40)
    cv.ellipse(x, top + ry * .05, w * .9, ry * .78, broth)
    cv.ellipse(x, top - ry * .1, w * .62, ry * .75, L.shade(noodle, 0, -.6, .8))
    lw = max(.6, h * .028)
    for k in range(6):
        yy = top - ry * .5 + k * ry * .2
        pts = [(x - w * .62 + w * 1.24 * i / 12, yy + math.sin(i * 1.3 + k) * ry * .12) for i in range(13)]
        for a, b in zip(pts, pts[1:]):
            cv.capsule(a[0], a[1], b[0], b[1], lw, scale(noodle, .8 if k % 2 else .95))
    if pasta:   # rule: spaghetti = tomato sauce + meatball on top
        lit_ellipse(cv, L, x, top - ry * .35, w * .3, ry * .4, (190, 45, 30))
        lit_ellipse(cv, L, x - w * .1, top - ry * .4, w * .12, w * .12, (110, 55, 35))
    if ramen:   # rule: ramen toppings: halved egg (white + orange yolk) and green onion
        ex = x - w * .38
        cv.ellipse(ex, top - ry * .05, w * .2, ry * .42, (250, 250, 245))
        cv.ellipse(ex, top - ry * .05, w * .1, ry * .22, (250, 150, 30))
        for k in range(4):
            cv.ellipse(x + w * (.1 + k * .1), top + ry * (.25 - .1 * (k % 2)), max(.7, w * .04), max(.6, ry * .1), (80, 170, 60))
        cv.poly([(x + w * .45, top - ry * .5), (x + w * .75, top - ry * .1), (x + w * .5, top + ry * .4), (x + w * .3, top)], (240, 240, 230))
    # front rim lip over noodles
    cv.poly([(x - w, top)] + [(x - w * math.cos(a * math.pi / 16), top + ry * math.sin(a * math.pi / 16)) for a in range(1, 16)]
            + [(x + w, top), (x + w * .95, top + ry * .15)] + [(x + w * .95 * math.cos(a * math.pi / 16), top + ry * .15 + ry * .85 * math.sin(a * math.pi / 16)) for a in range(1, 16)]
            + [(x - w * .95, top + ry * .15)], L.shade(lighter(c, .3), 0, -.4, .9))
    # rule: white band with a contrasting dash pattern near the rim reads as an Asian ceramic bowl
    if not pasta:
        for k in range(-3, 4):
            px = x + w * .26 * k
            py = top + body_h * .35 * math.sqrt(max(0, 1 - (k / 3.6) ** 2)) + ry * .6
            cv.ellipse(px, py, max(.6, w * .05), max(.6, h * .03), lighter(c, .65))


@concept("sushi", height=.055, aspect=1.6, row="front", setting="table", on_top=1.0,
         synonyms=["nigiri", "maki", "sushi roll", "salmon nigiri"], default_color=(250, 130, 70))
def draw_sushi(cv, ctx, inst):
    L, h, x, y = ctx.L, inst.h, inst.x, inst.y
    c = color_of(inst)                       # rule: prompt colour = the fish slab
    w = inst.w / 2
    rice = (248, 246, 238)
    if inst.word.startswith(("maki", "sushi roll")):
        # rule: maki = short black seaweed cylinder seen from above: white rice ring, coloured filling in the centre
        cy = y - h * .55
        cylinder(cv, L, x, cy - h * .12, y - h * .25, w * .62, h * .3, (30, 40, 30))
        cv.ellipse(x, cy - h * .12, w * .55, h * .26, L.shade(rice, 0, -.6, .8))
        cv.ellipse(x, cy - h * .12, w * .22, h * .11, c)
        return
    # nigiri: oblong rice mound with an orange slab draped over it, white fat stripes diagonal
    lit_capsule(cv, L, x - w * .6, y - h * .3, x + w * .6, y - h * .3, h * .3, rice,
                pattern=lambda px, py, b: scale(b, .92 + .1 * noise(px * 2, py * 2, 9)))

    def fish(px, py):
        u = (px - x) / w
        v = (py - (y - h * .65)) / (h * .35)
        stripe = math.sin((px - x + (py - y) * 1.6) / max(1.2, w * .12)) > .55
        b = lighter(c, .5) if stripe else c
        return L.shade(b, u * .6, v * .7 - .3, .8)
    pts = [(x - w * .98, y - h * .4)] + [(x - w * .98 + w * 1.96 * i / 12, y - h * (.62 + .36 * math.sin(math.pi * i / 12))) for i in range(13)] + [(x + w * .98, y - h * .4), (x + w * .9, y - h * .3), (x - w * .9, y - h * .3)]
    cv.poly(pts, fish)
    # rule: a black nori band wrapped round the middle of the nigiri is the sushi signature at small sizes
    bw_ = max(w * .16, 1.2 * getattr(cv, "unit", 1))
    band = [(x - bw_, y - h * .97), (x + bw_, y - h * .97), (x + bw_ * 1.05, y - h * .02), (x - bw_ * 1.05, y - h * .02)]
    cv.poly(band, lambda px, py: L.shade((32, 42, 34), (px - x) / (bw_ * 3), -.3, .9))


@concept("taco", height=.08, aspect=1.5, row="front", setting="table", on_top=1.0,
         synonyms=[], default_color=(240, 190, 80))
def draw_taco(cv, ctx, inst):
    L, h, x, y = ctx.L, inst.h, inst.x, inst.y
    c = color_of(inst)                       # rule: prompt colour = the shell
    w = inst.w / 2
    # back half of the shell (darker), filling, front half (rule: U-shaped half-moon shell standing on its fold)
    cx, cy = x, y - h * .02
    back = [(cx - w * .98 * math.cos(math.pi * i / 20), cy - h * .82 * math.sin(math.pi * i / 20)) for i in range(21)]
    cv.poly(back, L.shade(scale(c, .8), 0, -.2, .9))
    # filling: brown meat, green lettuce fringe, red tomato and yellow cheese bits poking above
    cv.ellipse(cx, cy - h * .72, w * .78, h * .16, (120, 65, 35))
    lpts = wavy(cx - w * .9, cx + w * .9, cy - h * .9, h * .14, 8)
    cv.poly([(cx - w * .9, cy - h * .6)] + lpts + [(cx + w * .9, cy - h * .6)], L.shade(GREEN_LEAF, 0, -.3, .9))
    for k, (u, v) in enumerate(((-.5, .86), (-.1, .92), (.3, .88), (.6, .8), (.1, .8))):
        cv.ellipse(cx + w * u, cy - h * v, max(.8, w * .08), max(.8, h * .07), (220, 40, 35) if k % 2 == 0 else (255, 215, 60))
    front = [(cx - w * .98 * math.cos(math.pi * i / 20), cy - h * .7 * math.sin(math.pi * i / 20)) for i in range(21)]

    def shell(px, py):
        # rule: gentle shading only (strong per-column shading bands into stripes in pixel art)
        u = max(-1, min(1, (px - cx) / w))
        v = max(0, min(1, (cy - py) / (h * .7)))
        return mix(L.shade(c, u * .35, -.3, .9), scale(c, .8), (1 - v) * .35)
    cv.poly(front, shell)
    # rule: a few darker toasted spots on the shell
    for u, v in ((-.5, .3), (.2, .45), (.55, .25), (-.15, .2)):
        cv.ellipse(cx + w * u, cy - h * v, max(.6, w * .05), max(.6, h * .04), scale(c, .78))


# ================================================================ sweets
@concept("chocolate", height=.045, aspect=2.0, row="front", setting="table", on_top=1.0,
         synonyms=["chocolate bar", "bar of chocolate", "candy bar"], default_color=(200, 35, 45))
def draw_chocolate(cv, ctx, inst):
    L, h, x, y = ctx.L, inst.h, inst.x, inst.y
    wrap = color_of(inst)                    # rule: prompt colour = the paper wrapper; the bar itself stays chocolate
    # rule: when a colour is asked for, the wrapper covers most of the bar so that colour dominates
    w0 = .34 if inst.color is None else -.25
    w = inst.w / 2
    f = f_of(inst)
    choc = (105, 60, 35) if inst.color not in ("white", "cream") else (245, 235, 210)
    if inst.color in ("red", "orange", "crimson", "scarlet", "maroon"):
        choc = (34, 21, 15)   # rule: dark chocolate next to a red/orange wrapper, so the colour pass can't pull it into the wrapper hue
    # bar lies flat, seen from above: a slab (top face + thin front face), left part unwrapped showing the grid
    top, mid, bot = y - h, y - h * .24, y   # rule: steeper top view = bigger visible grid face, still a bar
    X = lambda u: x + f * u * w
    cv.poly([(X(-1), mid), (X(1), mid), (X(1), bot), (X(-1), bot)], L.shade(scale(choc, .75), 0, .3, .9))
    cv.poly([(X(-1), top), (X(1), top), (X(1), mid), (X(-1), mid)], L.shade(choc, 0, -.6, .8))
    # rule: squares grid (raised blocks with dark grooves) = chocolate bar
    for i in range(5):
        for j in range(3):
            u0, u1 = -1 + i * .26 + .03, -1 + (i + 1) * .26 - .03
            v0 = top + (mid - top) * (j / 3) + h * .03
            v1 = top + (mid - top) * ((j + 1) / 3) - h * .03
            cv.poly([(X(u0), v0), (X(u1), v0), (X(u1), v1), (X(u0), v1)], L.shade(lighter(choc, .12) if choc[0] > 40 else scale(choc, 1.3), 0, -.5, .85))
    # silver foil edge, then the wrapper sleeve covering the right side
    cv.poly([(X(w0 - .06), top - h * .04), (X(w0 + .02), top - h * .04), (X(w0), bot + h * .02), (X(w0 - .08), bot + h * .02)], L.shade((215, 218, 225), 0, -.5, .8))
    cv.poly([(X(w0), top - h * .08), (X(1.02), top - h * .08), (X(1.02), mid), (X(w0), mid)], L.shade(wrap, 0, -.6, .8))
    cv.poly([(X(w0), mid), (X(1.02), mid), (X(1.02), bot + h * .03), (X(w0), bot + h * .03)], L.shade(scale(wrap, .8), 0, .3, .9))
    band = (250, 215, 80) if inst.color not in ("yellow", "gold", "golden") else (250, 250, 245)
    bu = (w0 + 1) / 2
    cv.poly([(X(bu - .06), top - h * .08), (X(bu + .06), top - h * .08), (X(bu + .06), mid), (X(bu - .06), mid)], band)


@concept("candy", height=.035, aspect=2.4, row="front", setting="table", on_top=1.0,
         synonyms=["wrapped candy", "bonbon", "toffee", "piece of candy"], plurals={"candy": "candies"},
         default_color=(225, 40, 120))
def draw_candy(cv, ctx, inst):
    L, h, x, y = ctx.L, inst.h, inst.x, inst.y
    c = color_of(inst)
    w = inst.w / 2
    cy = y - h * .5
    # rule: wrapped sweet = round middle with two pleated fan-shaped twists on either side (bow-tie silhouette)
    for s in (-1, 1):
        cv.poly([(x + s * w * .32, cy), (x + s * w, cy - h * .5), (x + s * w * .88, cy), (x + s * w, cy + h * .5)],
                L.shade(lighter(c, .2), s * .3, 0, .9))
        for k in (-.3, 0, .3):
            cv.capsule(x + s * w * .4, cy, x + s * w * .95, cy + h * .48 * k * 1.4, max(.4, h * .04), scale(c, .7), alpha=.7)
    lit_ellipse(cv, L, x, cy, w * .42, h * .48, c)
    # rule: a white diagonal stripe on the body
    cv.capsule(x - w * .22, cy + h * .3, x + w * .22, cy - h * .3, max(.6, h * .08), (255, 255, 255), alpha=.75)


@concept("lollipop", height=.16, aspect=.55, row="front", setting="table", on_top=1.0,
         synonyms=["lolly", "lollypop"], default_color=(235, 50, 110))
def draw_lollipop(cv, ctx, inst):
    L, h, x, y = ctx.L, inst.h, inst.x, inst.y
    c = color_of(inst)
    w = inst.w / 2
    r = w * .95
    cy = y - h + r
    # rule: white stick + flat round disc with a white spiral swirl = lollipop
    lit_capsule(cv, L, x, cy, x, y - h * .02, max(.8, w * .09), (248, 248, 242))
    cv.ellipse(x, cy, r, r, L.shade(c, 0, -.2, .95))
    prev = None
    for i in range(40):
        t = i / 39
        a = t * math.pi * 5
        rr = r * .9 * t
        p = (x + math.cos(a) * rr, cy + math.sin(a) * rr)
        if prev:
            cv.capsule(prev[0], prev[1], p[0], p[1], max(.6, r * .1), (255, 255, 255), alpha=.85)
        prev = p
    hl(cv, L, x + (r * .45 if L.d[0] > 0 else -r * .45), cy - r * .45, r * .2, r * .14, .5)


# ================================================================ drinks
@concept("coffee", height=.11, aspect=1.15, row="front", setting="table", on_top=.75,
         synonyms=["cup of coffee", "mug of coffee", "hot coffee", "latte", "cappuccino", "hot chocolate", "cocoa"],
         default_color=(245, 243, 238))
def draw_coffee(cv, ctx, inst):
    L, h, x, y = ctx.L, inst.h, inst.x, inst.y
    c = color_of(inst)                       # rule: prompt colour = the mug
    f = f_of(inst)
    mh = h * .7                               # mug occupies the lower 70 %; steam rises in the rest
    bw = mh * .48
    ry = bw * .3
    bx = x - f * mh * .14
    top, bot = y - mh + ry, y - ry * .6
    # chunky D handle
    hx = bx + f * bw
    hr = max(.8, mh * .07)
    pts = [(hx - f * hr, top + mh * .14), (hx + f * mh * .2, top + mh * .14), (hx + f * mh * .26, top + mh * .34),
           (hx + f * mh * .18, top + mh * .56), (hx - f * hr, top + mh * .58)]
    for a, b in zip(pts, pts[1:]):
        lit_capsule(cv, L, a[0], a[1], b[0], b[1], hr, c)
    side = cyl_shade(L, c, bx, bw)
    cv.ellipse(bx, bot, bw, ry, side)
    cv.poly([(bx - bw, top), (bx + bw, top), (bx + bw, bot), (bx - bw, bot)], side)
    cv.ellipse(bx, top, bw, ry, L.shade(lighter(c, .3), 0, -.5, .85))
    # rule: a full mug: dark coffee almost to the rim, latte art heart on lattes/cappuccinos
    drink = (85, 50, 28) if "chocolate" not in inst.word and "cocoa" not in inst.word else (110, 60, 35)
    cv.ellipse(bx, top + ry * .1, bw * .86, ry * .74, drink)
    if inst.word.startswith(("latte", "cappuccino")):
        cv.ellipse(bx, top + ry * .1, bw * .5, ry * .45, (215, 175, 130))
    else:
        cv.ellipse(bx - bw * .25, top, bw * .3, ry * .22, (135, 90, 55), alpha=.7)
    steam(cv, bx, top - ry, h, n=2)


@concept("tea", height=.08, aspect=1.6, row="front", setting="table", on_top=.7,
         synonyms=["cup of tea", "hot tea", "green tea", "black tea", "mug of tea"],
         default_color=(240, 240, 235))
def draw_tea(cv, ctx, inst):
    L, h, x, y = ctx.L, inst.h, inst.x, inst.y
    c = color_of(inst)                       # rule: prompt colour = the teacup (and saucer)
    f = f_of(inst)
    w = inst.w / 2
    ch = h * .62                              # cup height; steam above
    bw = w * .5
    ry = bw * .3
    bx = x - f * w * .1
    top = y - ch + ry
    # saucer
    cv.ellipse(bx, y - ry * .5, w * .95, ry * 1.05, L.shade(lighter(c, .2), 0, -.7, .7))
    cv.ellipse(bx, y - ry * .6, w * .55, ry * .55, L.shade(scale(c, .9), 0, .3, .9))
    # rule: teacup = wide bowl-shaped cup (rounded bottom), small ring handle, on a saucer
    hx = bx + f * bw * .8
    lit_ellipse(cv, L, hx + f * bw * .16, top + ch * .28, bw * .26, ch * .2, c)
    cv.ellipse(hx + f * bw * .2, top + ch * .28, bw * .13, ch * .1, mix(L.shade(c, 0, 0, 1), (60, 40, 30), .5))
    body = [(bx - bw, top)] + [(bx - bw * math.cos(a * math.pi / 16) * (1 - .25 * math.sin(a * math.pi / 16)),
                                top + (ch - ry * 1.2) * math.sin(a * math.pi / 16)) for a in range(1, 16)] + [(bx + bw, top)]
    cv.poly(body, cyl_shade(L, c, bx, bw))
    # gold rim band
    cv.ellipse(bx, top, bw, ry, L.shade((235, 200, 90) if inst.color not in ("yellow", "gold", "golden") else (250, 250, 245), 0, -.5, .85))
    tea = (180, 95, 30) if "green" not in inst.word else (170, 170, 60)
    cv.ellipse(bx, top + ry * .1, bw * .88, ry * .72, tea)
    # rule: tea-bag string over the rim with a small square tag hanging outside = tea, not coffee
    tx = bx - f * bw * .55
    cv.capsule(tx, top, tx - f * bw * .15, top + ch * .4, max(.4, h * .015), (240, 240, 235))
    cv.poly([(tx - f * bw * .32, top + ch * .38), (tx + f * bw * .02, top + ch * .38),
             (tx + f * bw * .02, top + ch * .62), (tx - f * bw * .32, top + ch * .62)], (230, 60, 50) if inst.color not in ("red", "crimson") else (250, 210, 60))
    steam(cv, bx, top - ry, h * 1.1, n=2)


@concept("bouquet", height=.45, aspect=.9, row="front", setting="table", on_top=1.0,
         synonyms=["bouquet of flowers", "bunch of flowers", "flower bouquet", "posy", "bouquet of roses"],
         default_color=(230, 40, 70))
def draw_bouquet(cv, ctx, inst):
    L, h, x, y = ctx.L, inst.h, inst.x, inst.y
    w = inst.w / 2
    rng = inst.rng
    # rule: prompt colour = every flower head; no colour = mixed red/pink/yellow/white bouquet
    if inst.color:
        cols = [color_of(inst)] * 3
    else:
        cols = [(230, 40, 70), (250, 140, 180), (250, 210, 50), (250, 250, 245)]
    paper = (230, 205, 160) if inst.color not in ("tan", "beige", "brown") else (240, 240, 235)
    # rule: a bouquet = a wide fan of MANY small flowers (petal rings with contrasting centres, not round scoops)
    # bristling with pointed leaves above a narrow paper wrap, plus a bundle of stems below -- a few big round heads
    # on a cone read as an ice-cream cone
    for k in (-1, -.4, .4, 1):
        cv.capsule(x + k * w * .05, y - h * .12, x + k * w * .14, y, max(.6, w * .035), (70, 130, 50))
    for a in (-2.85, -.3, -2.45, -.7, -1.57):
        leaf(cv, L, x, y - h * .5, h * .5, a, (60, 140, 55), .38)
    heads = [(-.72, .56), (.72, .56), (-.5, .74), (.5, .74), (-.22, .88), (.22, .88), (0, .66), (-.3, .6), (.3, .6)]
    for i, (u, v) in enumerate(heads):
        hc = cols[i % len(cols)]
        hx, hy = x + u * w, y - h * v
        r = w * .2
        daisy = i % 3 == 2 and not inst.color
        for pk in range(6):   # petals
            pa = pk * math.pi / 3 + i
            cv.ellipse(hx + math.cos(pa) * r * .55, hy + math.sin(pa) * r * .55, r * .5, r * .5, scale(hc, .62))
            lit_ellipse(cv, L, hx + math.cos(pa) * r * .5, hy + math.sin(pa) * r * .5, r * .44, r * .44, hc)
        cv.ellipse(hx, hy, r * .38, r * .38, (245, 200, 50) if daisy or hc[0] > 240 and hc[1] > 240 else scale(hc, .6))
    # wrapping paper cone: wide top with folded flaps, point at the bottom, ribbon bow
    top = y - h * .5
    cone = [(x - w * .6, top - h * .06), (x - w * .35, top + h * .02), (x, top - h * .02), (x + w * .35, top + h * .02),
            (x + w * .6, top - h * .06), (x + w * .1, y - h * .12), (x - w * .1, y - h * .12)]
    cv.poly(cone, cyl_shade(L, paper, x, w * .6))
    cv.poly([(x, top - h * .02), (x + w * .35, top + h * .02), (x + w * .6, top - h * .06), (x + w * .1, y - h * .12)],
            cyl_shade(L, scale(paper, .88), x, w * .6))
    ribbon = (200, 30, 60) if inst.color not in ("red", "crimson", "scarlet", "maroon", "pink") else (250, 250, 245)
    by = y - h * .2
    for s in (-1, 1):
        cv.poly([(x, by), (x + s * w * .25, by - h * .06), (x + s * w * .25, by + h * .06)], ribbon)
    lit_ellipse(cv, L, x, by, w * .07, w * .07, ribbon)
