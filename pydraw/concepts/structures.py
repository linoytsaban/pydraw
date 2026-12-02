"""Structures and landmarks: castle, lighthouse, bridge, windmill, tower, church, tent, skyscraper, pyramid,
fence, rock, cactus, palm tree, mushroom, volcano, campfire, snowman, fountain, igloo, red barn, well, statue.
Mostly big back-row scenery: each one is built around a single iconic silhouette (crenellations, stripes,
sails, arches, spire) because at 128 px a castle may be only ~30 px tall."""
from ..kit import *

GLOW = (255, 205, 110)
DARK = (40, 34, 38)
WOOD = (120, 78, 45)
STONE = (165, 160, 152)


def rect(cv, x0, y0, x1, y1, c, alpha=1.0):
    cv.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], c, alpha)


def night(ctx):
    return ctx.time == "night"


def lit_side(L):
    return 1 if L.d[0] >= 0 else -1


def cyl(L, cx, halfw, base_at, ny=0.0):
    """Shade function for a vertical (possibly tapered) cylinder; halfw/base_at may depend on py."""
    def f(px, py):
        hw = halfw(py) if callable(halfw) else halfw
        u = max(-.98, min(.98, (px - cx) / max(1e-6, hw)))
        b = base_at(px, py) if callable(base_at) else base_at
        return L.shade(b, u * .95, ny, math.sqrt(1 - u * u))
    return f


def merlons(cv, x0, x1, ytop, mh, color, n=None):
    """Crenellated top edge: n solid teeth with gaps between them along [x0, x1] above ytop."""
    # rule: crenellations are the castle signature: few big teeth survive pixel art, many small ones blur
    if n is None:
        n = max(2, min(5, int((x1 - x0) / max(1.0, mh * 1.4) / 2 + .5)))
    k = 2 * n - 1
    tw = (x1 - x0) / k
    for i in range(0, k, 2):
        rect(cv, x0 + i * tw, ytop - mh, x0 + (i + 1) * tw, ytop + .5, color)


def arch(x0, x1, ybot, ytop, n=8):
    """Doorway / window outline with a round top."""
    r = (x1 - x0) / 2
    cx = (x0 + x1) / 2
    yc = min(ybot, ytop + r)
    pts = [(x0, ybot)]
    for i in range(n + 1):
        a = math.pi + math.pi * i / n
        pts.append((cx + math.cos(a) * r, yc + math.sin(a) * r * (yc - ytop) / max(1e-6, r)))
    pts.append((x1, ybot))
    return pts


def pennant(cv, px, py_top, size, f, color):
    """Flag pole + triangular pennant (no text)."""
    cv.capsule(px, py_top + size * 1.1, px, py_top, max(.5, size * .07), (70, 60, 55))
    cv.poly([(px, py_top), (px + f * size * 1.1, py_top + size * .28), (px, py_top + size * .6)], color)


def stones(px, py, unit, base, seed=0):
    """Ashlar pattern: staggered blocks with darker mortar; fades to plain stone when blocks get tiny."""
    if unit < 2.2:
        return scale(base, .93 + .14 * noise(px * .3, py * .3, seed))
    row = math.floor(py / unit)
    off = (row % 2) * .5
    u = px / (unit * 2) + off
    fu, fv = u - math.floor(u), py / unit - row
    k = .9 + .2 * noise(math.floor(u) * 3.1, row * 1.7, seed)
    if fv < .14 or fu < .07:
        k *= .8
    return scale(base, k)


# ---------------------------------------------------------------- castle
@concept("castle", height=18, aspect=1.45, row="back", setting="field", on_top=.6,
         synonyms=["fortress", "fort", "citadel", "palace", "chateau"], default_color=STONE)
def draw_castle(cv, ctx, inst):
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    wall = hazed(ctx, inst, color_of(inst))
    red_wall = wall[0] > wall[2] + 60 and wall[0] > wall[1] + 40
    roof = hazed(ctx, inst, (60, 85, 165) if red_wall else (185, 55, 50))   # rule: roofs contrast the wall colour
    flag = hazed(ctx, inst, (230, 200, 60) if red_wall else (215, 40, 45))
    sx = lit_side(L)
    x0, x1 = x - w / 2, x + w / 2
    tw = w * .2
    mh = h * .06
    unit = h * .055
    pat = lambda b: (lambda px, py: L.shade(stones(px, py, unit, b), 0, 0, 1))
    # keep (behind the curtain wall)
    kx0, kx1 = x - w * .17, x + w * .17
    ky = y - h * .66
    rect(cv, kx0, ky, kx1, y - h * .3, pat(scale(wall, .92)))
    merlons(cv, kx0, kx1, ky, mh, L.flat(scale(wall, .92), .7), n=3)
    pennant(cv, x, y - h * .99, h * .1, sx, flag)
    cv.capsule(x, ky - mh, x, y - h * .89, max(.5, h * .008), (70, 60, 55))
    for wx in (x - w * .07, x + w * .07):   # keep windows
        cv.poly(arch(wx - w * .022, wx + w * .022, y - h * .46, y - h * .56), GLOW if night(ctx) else DARK)
    # curtain wall
    wy = y - h * .4
    rect(cv, x0 + tw * .5, wy, x1 - tw * .5, y, pat(wall))
    merlons(cv, x0 + tw, x1 - tw, wy, mh, L.flat(wall, .8), n=4)
    # gate: dark arch + portcullis bars
    gw = w * .14
    cv.poly(arch(x - gw / 2, x + gw / 2, y, y - h * .27), (30, 24, 26))
    for k in (-.25, 0, .25):
        cv.capsule(x + gw * k, y - h * .22, x + gw * k, y, max(.4, h * .007), (95, 85, 70), alpha=.8)
    cv.capsule(x - gw * .45, y - h * .12, x + gw * .45, y - h * .12, max(.4, h * .007), (95, 85, 70), alpha=.8)
    # side towers with conical roofs + pennants
    for side in (-1, 1):
        cx = x + side * (w / 2 - tw / 2)
        top = y - h * .62
        rect(cv, cx - tw / 2, top, cx + tw / 2, y, cyl(L, cx, tw / 2, lambda px, py: stones(px, py, unit, wall)))
        rect(cv, cx - tw * .58, top - h * .02, cx + tw * .58, top + h * .025, L.flat(scale(wall, .85), .6))
        cone = [(cx - tw * .62, top - h * .02), (cx + tw * .62, top - h * .02), (cx, y - h * .9)]
        cv.poly(cone, lambda px, py, cx=cx: L.shade(roof, max(-.9, min(.9, (px - cx) / (tw * .6))), -.3, .7))
        pennant(cv, cx, y - h, h * .09, sx, flag)
        for k in (.25, .45):   # rule: arrow-slit windows glow at night
            cv.poly(arch(cx - tw * .1, cx + tw * .1, y - h * k + h * .07, y - h * k), GLOW if night(ctx) else DARK)
    if ctx.place == "snow":
        for side in (-1, 1):
            cx = x + side * (w / 2 - tw / 2)
            cv.poly([(cx - tw * .3, y - h * .78), (cx + tw * .3, y - h * .78), (cx, y - h * .9)], (240, 244, 250))


# ---------------------------------------------------------------- lighthouse
@concept("lighthouse", height=22, aspect=.42, row="back", setting="beach", on_top=.95,
         synonyms=["light house", "beacon", "lighthouse tower"], default_color=(205, 45, 45))
def draw_lighthouse(cv, ctx, inst):
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    stripe = hazed(ctx, inst, color_of(inst))
    white = hazed(ctx, inst, (242, 240, 234) if not inst.color == "white" else (60, 60, 70))
    lit = night(ctx) or ctx.time == "sunset" or bool((getattr(inst, "attrs", None) or {}).get("lit"))   # wave 19: storm lamp
    # base platform / rocks
    rect(cv, x - w * .42, y - h * .06, x + w * .42, y, cyl(L, x, w * .42, hazed(ctx, inst, (120, 115, 110))))
    yb, yt = y - h * .06, y - h * .7
    bw, tw = w * .34, w * .21
    hw = lambda py: tw + (bw - tw) * (py - yt) / (yb - yt)
    # rule: bold horizontal bands (4 colour/white) are what make a tower read as a lighthouse
    nb = 6
    band = lambda px, py: stripe if int((py - yt) / ((yb - yt) / nb)) % 2 == 0 else white
    cv.poly([(x - bw, yb), (x + bw, yb), (x + tw, yt), (x - tw, yt)], cyl(L, x, hw, band))
    # door + small windows
    cv.poly(arch(x - w * .07, x + w * .07, yb, yb - h * .09), (60, 40, 30))
    for k in (.35, .55):
        rect(cv, x - w * .035, y - h * k, x + w * .035, y - h * k + h * .035, GLOW if lit else DARK)
    # gallery
    rect(cv, x - w * .33, yt, x + w * .33, yt + h * .025, L.flat(hazed(ctx, inst, (50, 50, 55)), .6))
    for k in range(-3, 4):
        cv.capsule(x + k * w * .1, yt, x + k * w * .1, yt - h * .035, max(.4, h * .004), (50, 50, 55))
    cv.capsule(x - w * .33, yt - h * .035, x + w * .33, yt - h * .035, max(.4, h * .005), (50, 50, 55))
    # lamp room
    ly0, ly1 = yt - h * .13, yt
    lamp = (255, 235, 140) if lit else hazed(ctx, inst, (215, 225, 200))
    if lit:   # rule: at night the lamp glows and throws two beams across the sky
        for s in (-1, 1):
            cv.poly([(x, (ly0 + ly1) / 2), (x + s * h * 1.4, ly0 - h * .22), (x + s * h * 1.4, ly1 + h * .05)], (255, 240, 170), alpha=.16)
        cv.ellipse(x, (ly0 + ly1) / 2, w * .55, w * .55, (255, 230, 150), alpha=.25)
    rect(cv, x - w * .17, ly0, x + w * .17, ly1, lamp)
    for k in (-1, 0, 1):
        cv.capsule(x + k * w * .1, ly0, x + k * w * .1, ly1, max(.4, h * .004), (45, 45, 50))
    # dome cap + finial
    cv.poly([(x - w * .22, ly0), (x + w * .22, ly0), (x + w * .1, ly0 - h * .06), (x - w * .1, ly0 - h * .06)],
            cyl(L, x, w * .22, stripe))
    lit_ellipse(cv, L, x, ly0 - h * .06, w * .1, h * .025, stripe)
    cv.capsule(x, ly0 - h * .07, x, y - h, max(.5, h * .006), (45, 45, 50))


# ---------------------------------------------------------------- bridge
@concept("bridge", height=7, aspect=3.2, row="back", setting="field", on_top=.82,
         synonyms=["stone bridge", "arch bridge", "footbridge", "viaduct", "aqueduct"], default_color=(178, 160, 132))
def draw_bridge(cv, ctx, inst):
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    kind = (getattr(inst, "attrs", None) or {}).get("bridge_kind")
    if kind in ("rope", "plank"):
        return _strung_bridge(cv, ctx, inst, kind)
    stone = hazed(ctx, inst, color_of(inst))
    x0, x1 = x - w / 2, x + w / 2
    deck = y - h * .76
    unit = h * .09
    pat = lambda px, py: L.shade(stones(px, py, unit, stone), 0, 0, 1)
    # rule: a bridge = deck + round arches with the background showing through them; 3 arches read best
    na = 3
    pw = w * .07                                # pier width
    ab = w * .08                                # abutment (end) width
    span = (w - 2 * ab - (na - 1) * pw) / na
    spring = y - h * .14
    # rule: a strip of water runs under the arches so the bridge visibly spans something
    if ctx.place not in ("water", "snow", "desert"):
        wc = (95, 150, 200) if not night(ctx) else (40, 55, 85)
        cv.poly([(x0 + ab * .6, y), (x1 - ab * .6, y), (x1 - ab * .9, y - h * .16), (x0 + ab * .9, y - h * .16)],
                lambda px, py: mix(lighter(wc, .3), wc, (py - (y - h * .16)) / (h * .16)))
    xs = x0 + ab
    for i in range(na):
        a, b = xs, xs + span
        mid, half = (a + b) / 2, span / 2
        rise = min(spring - deck - h * .12, half * 1.25)
        pts = [(a - .5, deck), (b + .5, deck), (b + .5, spring)]
        arc = []
        for j in range(17):
            t = math.pi * j / 16
            arc.append((mid + half * math.cos(t), spring - rise * math.sin(t)))
        cv.poly(pts + arc + [(a - .5, spring)], pat)
        # voussoir ring: darker band along the arch
        for j in range(16):
            cv.capsule(arc[j][0], arc[j][1], arc[j + 1][0], arc[j + 1][1], max(.6, h * .03), L.flat(scale(stone, .8), .5))
        xs = b + pw
    # piers (to the ground) and abutments sloping into the banks
    xs = x0 + ab
    for i in range(na - 1):
        xs += span
        rect(cv, xs - .5, deck, xs + pw + .5, y, pat)
        cv.poly([(xs - pw * .25, y), (xs + pw * 1.25, y), (xs + pw, y - h * .08), (xs, y - h * .08)], L.flat(scale(stone, .75), .5))
        xs += pw
    cv.poly([(x0 - w * .02, y), (x0 + ab + .5, y), (x0 + ab + .5, deck), (x0, deck)], pat)
    cv.poly([(x1 + w * .02, y), (x1 - ab - .5, y), (x1 - ab - .5, deck), (x1, deck)], pat)
    # deck edge + parapet
    rect(cv, x0 - w * .01, deck - h * .05, x1 + w * .01, deck + h * .04, L.flat(scale(stone, .8), .7))
    # rule: an open balustrade (posts + top rail) on top says "walkway", a solid band would read as a wall
    npost = max(6, min(18, int(w / max(3.0, h * .2))))
    for i in range(npost + 1):
        px = x0 + w * i / npost
        rect(cv, px - max(.6, w * .006), y - h * .95, px + max(.6, w * .006), deck - h * .04, L.flat(stone, .75))
    rect(cv, x0 - w * .01, y - h, x1 + w * .01, y - h * .92, L.flat(lighter(stone, .15), .9))
    if night(ctx):   # rule: lamps along the parapet at night
        for k in range(1, 4):
            lx = x0 + w * k / 4
            cv.capsule(lx, y - h, lx, y - h * 1.0 - h * .0, 1, (60, 60, 60))
            cv.ellipse(lx, y - h * 1.04, h * .05, h * .05, (255, 220, 140))
            cv.ellipse(lx, y - h * 1.04, h * .16, h * .16, (255, 210, 120), alpha=.2)


def _strung_bridge(cv, ctx, inst, kind):
    """rule (language shift 2): a rope bridge = planks hung on a sagging curve between two post pairs on rocky banks,
    two hand ropes above with thin hangers down to the deck, the gap (chasm / water) showing between the planks.
    A wooden (plank) bridge = a low timber deck on posts with a simple rail, over a strip of water."""
    L, h, w, x, y, rng = ctx.L, inst.h, inst.w, inst.x, inst.y, inst.rng
    x0, x1 = x - w / 2, x + w / 2
    wood = hazed(ctx, inst, color_of(inst) if inst.color else (150, 108, 66))
    rope = hazed(ctx, inst, (196, 168, 118))
    dark = (40, 32, 28)
    t_ = lambda k: max(.6, h * k)
    if kind == "plank":
        deck = y - h * .32
        if ctx.place not in ("water", "snow", "desert"):
            wc = (95, 150, 200) if not night(ctx) else (40, 55, 85)
            cv.poly([(x0 + w * .04, y), (x1 - w * .04, y), (x1 - w * .08, y - h * .2), (x0 + w * .08, y - h * .2)], wc)
        for k in range(5):   # posts into the water / ground
            px = x0 + w * (.06 + .88 * k / 4)
            rect(cv, px - t_(.035), deck, px + t_(.035), y, L.flat(darker(wood, .75), .6))
        rect(cv, x0, deck - h * .07, x1, deck + h * .03, L.flat(wood, .8))
        n = max(8, int(w / max(2.0, h * .09)))
        for i in range(n + 1):   # plank seams
            px = x0 + w * i / n
            cv.capsule(px, deck - h * .07, px, deck + h * .03, .5, darker(wood, .7), alpha=.6)
        for i in range(7):       # rail posts + top rail
            px = x0 + w * (.02 + .96 * i / 6)
            rect(cv, px - t_(.018), deck - h * .45, px + t_(.018), deck - h * .07, L.flat(wood, .75))
        rect(cv, x0, deck - h * .48, x1, deck - h * .42, L.flat(lighter(wood, .1), .85))
        return
    deck_y = lambda u: y - h * .6 + h * .24 * math.sin(math.pi * u)
    rail_y = lambda u: y - h * .86 + h * .2 * math.sin(math.pi * u)
    # rocky banks rising to the anchors, the chasm between them
    rock = hazed(ctx, inst, (150, 120, 95) if ctx.place == "desert" else (120, 115, 110))
    for side in (-1, 1):
        ex = x0 if side < 0 else x1
        bw = w * .16
        pts = [(ex - side * w * .02, y), (ex + side * bw, y), (ex + side * bw * .85, y - h * .35), (ex + side * bw * .6, y - h * .6),
               (ex - side * w * .02, y - h * .64)]
        cv.poly(pts, lambda px, py: L.shade(darker(rock, .85) if noise(px * .3, py * .3, 5) > .6 else rock, 0, 0, 1))
    cv.ellipse(x, y - h * .02, w * .3, h * .025, (0, 0, 0), alpha=.18)   # soft shadow of the deck far below
    for side in (-1, 1):     # anchor posts
        px = x0 + w * .03 if side < 0 else x1 - w * .03
        rect(cv, px - t_(.03), y - h * 1.02, px + t_(.03), y - h * .6, L.flat(darker(wood, .8), .6))
    n = max(10, int(w / max(2.2, h * .075)))
    for i in range(n):       # planks with gaps
        u0, u1 = (i + .12) / n, (i + .88) / n
        if rng.random() < .04:
            continue
        a, b = x0 + w * .03 + (w * .94) * u0, x0 + w * .03 + (w * .94) * u1
        # rule: seen a little from above, each plank is a short slab across the deck with a dark gap after it
        cv.poly([(a, deck_y(u0) - t_(.035)), (b, deck_y(u1) - t_(.035)), (b, deck_y(u1) + t_(.05)), (a, deck_y(u0) + t_(.05))],
                L.flat(wood if i % 3 else darker(wood, .88), .75))
        cv.poly([(a, deck_y(u0) + t_(.05)), (b, deck_y(u1) + t_(.05)), (b, deck_y(u1) + t_(.075)), (a, deck_y(u0) + t_(.075))],
                L.flat(darker(wood, .6), .5))
    m = 24
    for side_off in (0.0, h * .03):   # two hand ropes (near + far), two deck ropes
        for j in range(m):
            u0, u1 = j / m, (j + 1) / m
            xa, xb = x0 + w * .03 + w * .94 * u0, x0 + w * .03 + w * .94 * u1
            cv.capsule(xa, rail_y(u0) + side_off, xb, rail_y(u1) + side_off, t_(.012), rope)
            cv.capsule(xa, deck_y(u0) + side_off * .3, xb, deck_y(u1) + side_off * .3, t_(.01), darker(rope, .8))
    for j in range(1, 9):    # hangers
        u = j / 9
        xa = x0 + w * .03 + w * .94 * u
        cv.capsule(xa, rail_y(u), xa, deck_y(u), t_(.006), darker(rope, .9), alpha=.85)


# ---------------------------------------------------------------- windmill
@concept("windmill", height=15, aspect=.9, row="back", setting="field", on_top=.6,
         synonyms=["wind mill", "dutch windmill", "mill"], default_color=(150, 100, 65))
def draw_windmill(cv, ctx, inst):
    L, h, w, x, y, rng = ctx.L, inst.h, inst.w, inst.x, inst.y, inst.rng
    body = hazed(ctx, inst, color_of(inst))
    cap = hazed(ctx, inst, (70, 55, 50) if inst.color not in ("black", "brown") else (190, 60, 50))
    sail = hazed(ctx, inst, (238, 232, 215))
    frame = hazed(ctx, inst, (85, 60, 40))
    yb, yt = y, y - h * .6
    bw, tw = h * .19, h * .1
    hw = lambda py: tw + (bw - tw) * (py - yt) / (yb - yt)
    cv.poly([(x - bw, yb), (x + bw, yb), (x + tw, yt), (x - tw, yt)], cyl(L, x, hw, body))
    # stage / balcony ring + door + window
    rect(cv, x - h * .2, y - h * .25, x + h * .2, y - h * .23, L.flat(frame, .6))
    cv.poly(arch(x - h * .05, x + h * .05, y, y - h * .13), (60, 40, 28))
    cv.poly(arch(x - h * .03, x + h * .03, y - h * .38, y - h * .45), GLOW if night(ctx) else DARK)
    # cap
    cv.poly([(x - tw * 1.25, yt + h * .01), (x + tw * 1.25, yt + h * .01), (x + tw * .5, yt - h * .09),
             (x - tw * .5, yt - h * .09)], cyl(L, x, tw * 1.25, cap))
    lit_ellipse(cv, L, x, yt - h * .09, tw * .5, h * .02, cap)
    hx, hy = x, yt - h * .02
    R = h * .5
    a0 = math.pi / 4 + rng.uniform(-.12, .12)
    # rule: four lattice sails in an X are the windmill silhouette; cloth panel sits on one side of each spar
    for k in range(4):
        a = a0 + k * math.pi / 2
        ux, uy = math.cos(a), math.sin(a)
        px_, py_ = -uy, ux
        r0, r1, sw = R * .18, R, R * .2
        q = [(hx + ux * r0, hy + uy * r0), (hx + ux * r1, hy + uy * r1),
             (hx + ux * r1 + px_ * sw, hy + uy * r1 + py_ * sw), (hx + ux * r0 + px_ * sw, hy + uy * r0 + py_ * sw)]
        cv.poly(q, L.flat(sail, .8))
        if h > 40:   # lattice slats only when big enough to see
            for j in range(1, 6):
                t = r0 + (r1 - r0) * j / 6
                cv.capsule(hx + ux * t, hy + uy * t, hx + ux * t + px_ * sw, hy + uy * t + py_ * sw, max(.4, h * .004), frame)
            cv.capsule(hx + ux * r0 + px_ * sw * .5, hy + uy * r0 + py_ * sw * .5,
                       hx + ux * r1 + px_ * sw * .5, hy + uy * r1 + py_ * sw * .5, max(.4, h * .004), frame)
        cv.capsule(hx + ux * r0 + px_ * sw, hy + uy * r0 + py_ * sw, hx + ux * r1 + px_ * sw, hy + uy * r1 + py_ * sw,
                   max(.4, h * .006), frame)
        cv.capsule(hx, hy, hx + ux * R * 1.02, hy + uy * R * 1.02, max(.6, h * .013), frame)
    lit_ellipse(cv, L, hx, hy, h * .03, h * .03, frame)


# ---------------------------------------------------------------- tower
@concept("tower", height=16, aspect=.4, row="back", setting="field", on_top=.95,
         synonyms=["stone tower", "watchtower", "watch tower", "turret", "keep tower", "bell tower", "clock tower"],
         default_color=(160, 152, 140))
def draw_tower(cv, ctx, inst):
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    stone = hazed(ctx, inst, color_of(inst))
    unit = h * .045
    yt = y - h * .82
    bw, tw = w * .38, w * .34
    hw = lambda py: tw + (bw - tw) * (py - yt) / (y - yt)
    cv.poly([(x - bw, y), (x + bw, y), (x + tw, yt), (x - tw, yt)], cyl(L, x, hw, lambda px, py: stones(px, py, unit, stone)))
    # rule: corbelled parapet wider than the shaft + crenellations = medieval tower (vs lighthouse stripes)
    cy0 = yt - h * .07
    rect(cv, x - w * .47, cy0, x + w * .47, yt + h * .02, cyl(L, x, w * .47, scale(stone, .95)))
    for k in range(5):
        cv.ellipse(x - w * .36 + k * w * .18, yt + h * .025, w * .05, h * .02, scale(stone, .6))
    merlons(cv, x - w * .47, x + w * .47, cy0, h * .1, cyl(L, x, w * .47, stone), n=3)
    g = GLOW if night(ctx) else DARK
    if (inst.word or "").startswith("clock tower"):
        # rule: clock tower = a big white clock face with dark hands high on the shaft (the clock is the whole read)
        cy, R = y - h * .68, w * .27
        cv.ellipse(x, cy, R * 1.12, R * 1.12, scale(stone, .55))
        cv.ellipse(x, cy, R, R, (250, 248, 238) if not night(ctx) else (255, 240, 190))
        for k in range(12):
            a = k * math.pi / 6
            cv.ellipse(x + math.cos(a) * R * .8, cy + math.sin(a) * R * .8, max(.4, R * .07), max(.4, R * .07), (40, 40, 45))
        cv.capsule(x, cy, x + R * .45, cy - R * .3, max(.5, R * .09), (30, 30, 34))
        cv.capsule(x, cy, x - R * .15, cy - R * .7, max(.5, R * .07), (30, 30, 34))
        cv.poly(arch(x - w * .05, x + w * .05, y - h * .42 + h * .08, y - h * .42), g)
    else:
        for k in (.42, .62):
            cv.poly(arch(x - w * .05, x + w * .05, y - h * k + h * .08, y - h * k), g)
    cv.poly(arch(x - w * .12, x + w * .12, y, y - h * .17), (70, 45, 30))
    cv.capsule(x, y - h * .16, x, y, max(.4, h * .005), (40, 28, 20))


# ---------------------------------------------------------------- church
@concept("church", height=16, aspect=1.0, row="back", setting="field", on_top=.5,
         synonyms=["chapel", "steeple", "cathedral", "parish church", "abbey"], default_color=(238, 234, 222))
def draw_church(cv, ctx, inst):
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    f = -1 if inst.facing == "left" else 1
    wall = hazed(ctx, inst, color_of(inst))
    roof = hazed(ctx, inst, (80, 84, 105) if ctx.place != "snow" else (238, 242, 250))
    X = lambda d: x + f * d
    win = (255, 200, 110) if night(ctx) or ctx.time == "sunset" else (90, 110, 150)
    # nave (behind tower side)
    n0, n1 = X(-w * .5), X(w * .2)
    wt = y - h * .4
    rect(cv, min(n0, n1), wt, max(n0, n1), y, L.flat(wall, .75))
    cv.poly([(X(-w * .53), wt + h * .01), (X(w * .2), wt + h * .01), (X(w * .2), y - h * .6), (X(-w * .42), y - h * .6)],
            lambda px, py: L.shade(roof, 0, -.6 + .5 * (py - (y - h * .6)) / (h * .2), .7))
    # rule: tall round-arched windows along the nave
    for k in (-.4, -.24, -.08):
        cx = X(w * k)
        cv.poly(arch(cx - w * .035, cx + w * .035, y - h * .1, y - h * .3), win)
    # steeple tower + spire + cross
    t0, t1 = X(w * .2), X(w * .48)
    tx = (t0 + t1) / 2
    tt = y - h * .6
    rect(cv, min(t0, t1), tt, max(t0, t1), y, L.flat(wall, .95))
    rect(cv, min(t0, t1) - w * .015, tt - h * .02, max(t0, t1) + w * .015, tt + h * .01, L.flat(scale(wall, .85), .6))
    sp = [(tx - w * .155, tt - h * .02), (tx + w * .155, tt - h * .02), (tx, y - h * .92)]
    cv.poly(sp, lambda px, py: L.shade(roof, max(-.9, min(.9, (px - tx) / (w * .16))), -.3, .7))
    cw = max(.6, h * .012)
    cv.capsule(tx, y - h * .92, tx, y - h, cw, (205, 175, 80))
    cv.capsule(tx - h * .028, y - h * .965, tx + h * .028, y - h * .965, cw, (205, 175, 80))
    cv.poly(arch(tx - w * .05, tx + w * .05, tt + h * .14, tt + h * .04), (35, 30, 35))   # belfry
    cv.ellipse(tx, tt + h * .1, w * .02, w * .02, (205, 175, 80))
    cv.poly(arch(tx - w * .065, tx + w * .065, y, y - h * .17), (95, 58, 35))           # door
    cv.ellipse(tx, y - h * .3, w * .04, w * .04, win)


# ---------------------------------------------------------------- tent
@concept("tent", height=1.5, aspect=1.6, row="mid", setting="field", on_top=.9,
         synonyms=["camping tent", "pup tent", "dome tent", "marquee", "teepee", "tepee", "wigwam"], default_color=(230, 120, 40))
def draw_tent(cv, ctx, inst):
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    f = -1 if inst.facing == "left" else 1
    c = color_of(inst)
    X = lambda d: x + f * d
    glow = night(ctx)
    if inst.word in ("teepee", "tepee", "wigwam"):
        # rule: a teepee is a tall cone with poles sticking out of the top
        tc = (215, 190, 145) if not inst.color else c
        for s in (-1, 1):
            cv.capsule(x + s * w * .06, y - h * .78, x - s * w * .1, y - h, max(.6, h * .02), WOOD)
        cv.poly([(x - w * .32, y), (x + w * .32, y), (x, y - h * .85)], lambda px, py: L.shade(tc, (px - x) / (w * .35), -.2, .8))
        cv.poly([(x - w * .08, y), (x + w * .08, y), (x, y - h * .38)], GLOW if glow else DARK)
        for k in (.3, .55):
            yy = y - h * k
            hw = w * .32 * (1 - k / .85)
            cv.capsule(x - hw, yy, x + hw, yy, max(.5, h * .025), scale(c, .7) if inst.color else (170, 60, 45))
        return
    # 3/4 view ridge tent: front triangle + receding side roof
    fx0, fx1 = X(-w * .5), X(w * .05)
    apex = (X(-w * .22), y - h * .92)
    back_apex = (apex[0] + f * w * .42, apex[1] + h * .05)
    back_ground = (fx1 + f * w * .42, y - h * .05)
    sx = lit_side(L) * f
    cv.poly([apex, back_apex, back_ground, (fx1, y)], L.flat(c, .95 if sx > 0 else .55))
    cv.poly([(fx0, y), (fx1, y), apex], L.flat(c, .6 if sx > 0 else .9))
    # rule: a darker seam along the front edge separates the door face from the roof side
    cv.capsule(apex[0], apex[1], fx1, y, max(.5, h * .018), L.flat(scale(c, .65), .5))
    # door: darker triangle with tied-back flaps
    dmid = (fx0 + fx1) / 2
    inner = (255, 200, 120) if glow else (45, 30, 25)
    cv.poly([(dmid - f * w * .14, y), (dmid + f * w * .14, y), (apex[0], apex[1] + h * .25)], inner)
    cv.poly([(dmid - f * w * .14, y), (dmid - f * w * .05, y), (apex[0], apex[1] + h * .25)], L.flat(scale(c, .8), .7))
    # ridge, poles, guy ropes
    cv.capsule(apex[0], apex[1], back_apex[0], back_apex[1], max(.5, h * .02), L.flat(scale(c, .7), .6))
    cv.capsule(apex[0], apex[1], apex[0], apex[1] - h * .07, max(.5, h * .015), (90, 90, 95))
    for gx in (fx0 - f * w * .1, back_ground[0] + f * w * .06):
        cv.capsule(apex[0] if gx * f < x * f else back_apex[0], apex[1] if gx * f < x * f else back_apex[1], gx, y,
                   max(.3, h * .006), (200, 195, 180), alpha=.7)
    if glow:   # rule: a lit tent at night glows warm through the fabric
        cv.ellipse(x, y - h * .4, w * .55, h * .6, (255, 200, 120), alpha=.08)


# ---------------------------------------------------------------- skyscraper
@concept("skyscraper", height=120, aspect=.3, row="back", setting="street", on_top=.98,
         synonyms=["office tower", "high rise", "highrise", "tower block", "office building", "sky scraper"],
         default_color=(100, 140, 180))
def draw_skyscraper(cv, ctx, inst):
    L, h, w, x, y, rng = ctx.L, inst.h, inst.w, inst.x, inst.y, inst.rng
    c = hazed(ctx, inst, color_of(inst))
    frame = hazed(ctx, inst, scale(c, .6))
    sx = lit_side(L)
    seed = inst.k * 7 + 3
    # rule: a tall glass shaft with a dense window grid, a setback crown and an antenna reads as a skyscraper
    cols = 5

    def face(x0, x1, y0, y1, lightk, ncol):
        cw = (x1 - x0) / ncol
        rh = max(cw * 1.1, 1.6)

        def fn(px, py):
            u = (px - x0) / cw
            v = (y1 - py) / rh
            fu, fv = u - math.floor(u), v - math.floor(v)
            if fu < .22 or fv < .3:
                return L.flat(frame, lightk)
            if night(ctx):
                on = noise(math.floor(u) * 1.7 + seed, math.floor(v) * 1.3, seed) > .55
                return (255, 214, 120) if on else (35, 40, 55)
            t = (py - y0) / max(1, y1 - y0)
            return L.flat(mix(lighter(c, .35), c, t), lightk)
        rect(cv, x0, y0, x1, y1, fn)

    fw = w * .72
    side = w - fw
    if sx > 0:
        fx0, fx1, sx0, sx1 = x - w / 2, x - w / 2 + fw, x - w / 2 + fw, x + w / 2
    else:
        sx0, sx1, fx0, fx1 = x - w / 2, x - w / 2 + side, x - w / 2 + side, x + w / 2
    top = y - h * .8
    face(fx0, fx1, top, y, .6, cols)
    face(sx0, sx1, top + h * .01, y, .95, 2)
    # setback crown
    cx0, cx1 = fx0 + fw * .15, fx1 - fw * .15
    top2 = y - h * .92
    face(cx0, cx1, top2, top, .65, 3)
    rect(cv, cx0 - 1, top - h * .008, fx1 + (side if sx > 0 else 0), top + h * .004, L.flat(frame, .8))
    rect(cv, cx0, top2 - h * .01, cx1, top2 + h * .004, L.flat(frame, .8))
    ax = (cx0 + cx1) / 2
    cv.capsule(ax, top2, ax, y - h, max(.5, w * .02), (90, 92, 100))
    if night(ctx):
        cv.ellipse(ax, y - h, max(1, w * .04), max(1, w * .04), (255, 60, 50))
    # entrance
    rect(cv, (fx0 + fx1) / 2 - fw * .15, y - h * .04, (fx0 + fx1) / 2 + fw * .15, y, (50, 50, 60))


# ---------------------------------------------------------------- pyramid
@concept("pyramid", height=40, aspect=1.6, row="back", setting="desert", on_top=.95,
         synonyms=["egyptian pyramid", "great pyramid"], default_color=(218, 182, 120))
def draw_pyramid(cv, ctx, inst):
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    c = hazed(ctx, inst, color_of(inst))
    sx = lit_side(L)
    apex = (x + sx * w * .05, y - h)
    ridge = (x + sx * w * .14, y)
    left, right = (x - w / 2, y - h * .04), (x + w / 2, y - h * .04)
    # rule: two faces at different brightness (sunlit vs shade) + horizontal courses = pyramid, not a triangle sign
    course = h / max(4, min(12, int(h / 4)))

    def courses(k):
        def fn(px, py):
            b = L.flat(c, k)
            if h > 25 and (py - apex[1]) % course < max(1.0, course * .18):
                return scale(b, .82)
            return b
        return fn
    # rule: richer stone = staggered block joints in every course, weathering noise, a warm-to-pale gradient up the
    # faces, a long cast shadow on the sand on the unlit side, a smaller pyramid behind for scale, a sand drift at
    # the base and a sunlit ridge line
    def stone(k):
        def fn(px, py):
            t = (y - py) / h
            b = L.flat(mix(c, lighter(c, .25), t * .6), k)
            b = scale(b, .9 + .18 * fbm(px * .15, py * .15, 3))
            if h > 25:
                row = int((py - apex[1]) / course)
                if (py - apex[1]) % course < max(1.0, course * .16):
                    return scale(b, .78)
                bwid = course * 2.2
                if (px + (row % 2) * bwid * .5) % bwid < max(.8, course * .14):
                    return scale(b, .86)
            return b
        return fn
    far_c = hazed(ctx, inst, mix(c, ctx.haze_color, .35), 1)
    fx = x - sx * w * .42
    fh = h * .5
    cv.poly([(fx - w * .28, y - h * .02), (fx + w * .28, y - h * .02), (fx + sx * w * .03, y - h * .02 - fh)], L.flat(far_c, .7))
    cv.poly([(fx + sx * w * .07, y - h * .02), (fx + sx * w * .28, y - h * .02), (fx + sx * w * .03, y - h * .02 - fh)], L.flat(far_c, .95 if sx > 0 else .5))
    cv.poly([left if sx > 0 else right, ridge, (ridge[0] - sx * w * .75, y + h * .03), ((left if sx > 0 else right)[0] - sx * w * .2, y + h * .02)], (60, 40, 30), alpha=.18)
    lf, rf = (.95, .5) if sx < 0 else (.55, .95)
    cv.poly([left, ridge, apex], stone(lf))
    cv.poly([ridge, right, apex], stone(rf))
    cv.capsule(apex[0], apex[1], ridge[0], ridge[1], max(.4, h * .006), lighter(c, .4), alpha=.7)
    sand = hazed(ctx, inst, (226, 196, 140))
    cv.poly([(x - w * .56, y + h * .01), (x - w * .3, y - h * .05), (x, y - h * .02), (x + w * .35, y - h * .06), (x + w * .58, y + h * .01)], sand, alpha=.85)
    if ctx.place == "snow":
        cv.poly([apex, (apex[0] - w * .08, y - h * .85), (apex[0] + w * .08, y - h * .85)], (240, 244, 250))


# ---------------------------------------------------------------- fence
@concept("fence", height=1.1, aspect=3.0, row="mid", setting="field", on_top=.95,
         synonyms=["picket fence", "white picket fence", "wooden fence", "garden fence", "fencing", "railing"],
         default_color=(242, 240, 232))
def draw_fence(cv, ctx, inst):
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    c = color_of(inst)
    if inst.word == "wooden fence" and not inst.color:
        c = (160, 112, 70)
    x0, x1 = x - w / 2, x + w / 2
    # rails behind the pickets
    for k in (.3, .68):
        rect(cv, x0, y - h * k - h * .05, x1, y - h * k + h * .05, L.flat(scale(c, .82), .5))
    # rule: evenly spaced pickets with pointed tops; spacing scales so they never merge into a wall
    n = max(5, min(16, int(w / max(2.5, h * .26))))
    pw = w / n
    for i in range(n):
        cx = x0 + pw * (i + .5)
        hw = pw * .32
        top = y - h * (.88 if i % 4 else .95)
        cv.poly([(cx - hw, y), (cx + hw, y), (cx + hw, top + hw), (cx, top - hw * .4), (cx - hw, top + hw)],
                lambda px, py, cx=cx, hw=hw: L.shade(c, (px - cx) / hw * .5, -.1, .9))
    cv.poly([(x0, y), (x1, y), (x1, y - h * .04), (x0, y - h * .04)], (0, 0, 0), alpha=.12)


# ---------------------------------------------------------------- rock
@concept("rock", height=.9, aspect=1.45, row="front", setting="field", on_top=.97,
         synonyms=["boulder", "stone", "big rock", "pebble"], default_color=(140, 136, 130))
def draw_rock(cv, ctx, inst):
    L, h, w, x, y, rng = ctx.L, inst.h, inst.w, inst.x, inst.y, inst.rng
    c = color_of(inst)
    # rule: a boulder = a SMOOTH rounded lump (superellipse dome with gentle bumps, broad flattish top), shaded as a
    # solid round mass with a soft highlight, speckled grain, a couple of cracks and small pebbles at its foot. A few
    # sharp facets meeting in a peak read as a mountain or a tent
    n = 40
    ph = rng.uniform(0, 6.3)
    pts = []
    for i in range(n + 1):
        a = math.pi + math.pi * i / n
        bump = 1 + .05 * math.sin(a * 5 + ph) + .03 * math.sin(a * 9 + ph * 2)
        ca, sa = math.cos(a), math.sin(a)
        r = (abs(ca) ** 2.2 + abs(sa) ** 2.2) ** (-1 / 2.2)       # rule: superellipse = boulder, not a cone
        pts.append((x + ca * r * w / 2 * bump, y + sa * r * h * .98 * bump))
    pts = [(x - w / 2, y)] + pts[1:-1] + [(x + w / 2, y)]
    cv.ellipse(x, y, w * .58, h * .1, (0, 0, 0), alpha=.22)
    sh = __import__("pydraw.concepts.objects4", fromlist=["puff"]).puff(L, c, x - w * .05, y - h * .45, w * .55, h * .62)
    cv.poly(pts, lambda px, py: (lambda b: scale(b, .82) if noise(px * .5, py * .5, 7) > .78 else
                                 lighter(b, .08) if noise(px * .5, py * .5, 8) > .82 else b)(
        scale(sh(px, py), .9 + .18 * fbm(px * .12, py * .12, 4))))
    # a crack and a sunlit rim along the top
    cv.capsule(x - w * .08, y - h * .7, x + w * .02, y - h * .45, max(.4, h * .012), scale(c, .6), alpha=.7)
    cv.capsule(x + w * .02, y - h * .45, x - w * .02, y - h * .3, max(.4, h * .01), scale(c, .62), alpha=.6)
    # pebbles at the foot
    for dx, r_ in ((-.56, .07), (.55, .06), (.62, .04)):
        lit_ellipse(cv, L, x + w * dx, y - h * r_ * .6, w * r_, h * r_ * .7, scale(c, .95))
    if ctx.place == "snow":
        cap = [(px, py) for px, py in pts if py < y - h * .72]
        if len(cap) > 2:
            x0_, x1_ = cap[0][0], cap[-1][0]
            cap += [(x1_ + (x0_ - x1_) * t, y - h * .72 + h * .06 * math.sin(t * 9)) for t in [k / 10 for k in range(11)]]
            cv.poly(cap, (240, 244, 250), alpha=.95)


# ---------------------------------------------------------------- cactus
@concept("cactus", height=2.6, aspect=.72, row="mid", setting="desert", on_top=.95,
         synonyms=["saguaro", "saguaro cactus"], plurals={"cactus": "cacti"}, default_color=(70, 145, 75))
def draw_cactus(cv, ctx, inst):
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    c = color_of(inst)
    f = -1 if inst.facing == "left" else 1
    r = w * .15
    # rule: saguaro = upright trunk + two elbowed arms at different heights, ribbed lines
    rib = lambda px, py, b, cx: scale(b, .8) if abs(math.sin((px - cx) / r * 3.2)) > .93 and r > 3 else b
    arms = [(-1, .42, .74, .35), (1, .55, .86, .33)]
    for s, yb, yt, reach in arms:
        s *= f
        ax = x + s * w * reach
        ar = r * .72
        lit_capsule(cv, L, x, y - h * yb, ax, y - h * yb, ar, c)
        lit_capsule(cv, L, ax, y - h * yb, ax, y - h * yt + ar, ar, c, pattern=lambda px, py, b, ax=ax: rib(px, py, b, ax))
    lit_capsule(cv, L, x, y - r * .3, x, y - h + r, r, c, pattern=lambda px, py, b: rib(px, py, b, x))
    rect(cv, x - r, y - r * .5, x + r, y, cyl(L, x, r, c))
    if h > 45:   # spines
        for k in range(12):
            yy = y - h * (.1 + k * .07)
            for s in (-1, 1):
                cv.capsule(x + s * r, yy, x + s * r * 1.2, yy - h * .01, .5, (240, 235, 200), alpha=.7)
    if inst.word in ("saguaro",) or inst.rng.random() < .4:
        cv.ellipse(x, y - h + r * .3, r * .45, r * .35, (240, 110, 150))


# ---------------------------------------------------------------- palm tree
@concept("palm tree", height=8, aspect=.95, row="back", setting="beach", on_top=.95,
         synonyms=["palm", "coconut tree", "coconut palm", "palmtree"], default_color=(55, 150, 60))
def draw_palm(cv, ctx, inst):
    L, h, w, x, y, rng = ctx.L, inst.h, inst.w, inst.x, inst.y, inst.rng
    leaf = hazed(ctx, inst, color_of(inst))
    bark = hazed(ctx, inst, (150, 115, 75))
    f = 1 if rng.random() < .5 else -1
    if inst.facing == "left":
        f = -1
    bx, cx, cy = x - f * w * .12, x + f * w * .12, y - h * .74
    # rule: curved, ringed trunk (quadratic curve) leaning to one side
    n = 12
    prev = None
    for i in range(n + 1):
        t = i / n
        px = (1 - t) ** 2 * bx + 2 * (1 - t) * t * (bx - f * w * .05) + t * t * cx
        py = (1 - t) ** 2 * y + 2 * (1 - t) * t * (y - h * .45) + t * t * cy
        if prev:
            rr = h * (.05 - .018 * t)
            lit_capsule(cv, L, prev[0], prev[1], px, py, rr, scale(bark, .85 if i % 2 else 1.0))
        prev = (px, py)
    # coconuts
    for dx in (-1, 0, 1):
        lit_ellipse(cv, L, cx + dx * h * .035, cy + h * .035 + abs(dx) * h * -.01, h * .03, h * .03, hazed(ctx, inst, (110, 75, 40)))
    # rule: 8 long arching fronds radiating from the crown; each is a blade with saw-toothed (leaflet) edges
    angs = [-3.05, -2.55, -2.05, -1.6, -1.15, -.65, -.15, rng.uniform(-1.9, -1.3)]
    dark = scale(leaf, .7)
    for n_, a in enumerate(angs):
        ln = h * rng.uniform(.42, .5) * (.8 if n_ == 7 else 1)
        droop = .35 + .5 * abs(math.cos(a))                # side fronds droop more than upright ones
        N = 14
        mid = []
        for k in range(N + 1):
            t = k / N
            mid.append((cx + math.cos(a) * ln * t, cy + math.sin(a) * ln * t * .85 + droop * ln * t * t))
        left, right = [], []
        for k in range(N + 1):
            t = k / N
            p0, p1 = mid[max(0, k - 1)], mid[min(N, k + 1)]
            tx, ty = p1[0] - p0[0], p1[1] - p0[1]
            tl = math.hypot(tx, ty) or 1
            nx, ny = -ty / tl, tx / tl
            wd = h * .07 * math.sin(math.pi * min(1, t * 1.05 + .04)) + .3
            tooth = 1.0 if (k % 2 or h < 30) else .55
            # leaflets hang: the lower edge is wider than the upper one
            left.append((mid[k][0] + nx * wd * tooth, mid[k][1] + ny * wd * tooth + wd * .35))
            right.append((mid[k][0] - nx * wd * tooth * .8, mid[k][1] - ny * wd * tooth * .8 + wd * .35))
        up = math.sin(a) < -.9
        col = L.flat(leaf, .95 if up else .7)
        cv.poly(left + right[::-1], col)
        for k in range(N):
            cv.capsule(mid[k][0], mid[k][1], mid[k + 1][0], mid[k + 1][1], max(.4, h * .006), dark)
    lit_ellipse(cv, L, cx, cy, h * .04, h * .03, leaf)


# ---------------------------------------------------------------- mushroom
@concept("mushroom", height=.22, aspect=1.05, row="front", setting="field", on_top=.98,
         synonyms=["toadstool", "fly agaric", "amanita"], default_color=(215, 40, 40))
def draw_mushroom(cv, ctx, inst):
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    cap = color_of(inst)
    stem = (240, 232, 212)
    # stem slightly flared at the base
    cv.poly([(x - w * .2, y), (x + w * .2, y), (x + w * .14, y - h * .6), (x - w * .14, y - h * .6)], cyl(L, x, w * .2, stem))
    lit_ellipse(cv, L, x, y - h * .03, w * .21, h * .05, stem)
    # gills (underside)
    cv.ellipse(x, y - h * .52, w * .46, h * .09, (200, 180, 160))
    # rule: domed cap = upper half-ellipse; white dots (fly agaric) unless the cap is white
    cx, cy, rx, ry = x, y - h * .52, w * .5, h * .48
    pts = [(cx + math.cos(math.pi + math.pi * i / 20) * rx, cy + math.sin(math.pi + math.pi * i / 20) * ry) for i in range(21)]
    pts += [(cx + rx * .9, cy + h * .05), (cx - rx * .9, cy + h * .05)]
    cv.poly(pts, lambda px, py: L.shade(cap, (px - cx) / rx * .9, (py - cy) / ry * .9, math.sqrt(max(.05, 1 - ((px - cx) / rx) ** 2 * .8))))
    dot = (250, 248, 240) if inst.color not in ("white",) else (200, 60, 50)
    for u, v, r in ((-.45, -.35, .1), (.05, -.75, .11), (.45, -.4, .09), (-.15, -.15, .07), (.25, -.12, .06), (-.62, -.1, .05)):
        cv.ellipse(cx + u * rx, cy + v * ry, w * r, w * r * .8, dot)


# ---------------------------------------------------------------- volcano
@concept("volcano", height=90, aspect=2.0, row="back", setting="field", on_top=.6,
         synonyms=["erupting volcano", "active volcano"], default_color=(105, 88, 80))
def draw_volcano(cv, ctx, inst):
    L, h, w, x, y, rng = ctx.L, inst.h, inst.w, inst.x, inst.y, inst.rng
    c = hazed(ctx, inst, color_of(inst), .6)
    sx = lit_side(L)
    ct = y - h * .58
    cw = w * .12
    x0, x1 = x - w / 2, x + w / 2
    # rule: an erupting volcano = concave dark cone + glowing crater + lava streams + billowing ash cloud
    hot = night(ctx) or ctx.time == "sunset"
    smoke = (92, 86, 88) if not night(ctx) else (75, 58, 58)
    for i in range(11):
        t = i / 10
        px = x + rng.uniform(-1, 1) * w * .05 * (1 + t) + sx * w * .1 * t * t
        py = ct - h * .08 - t * h * .34
        r = w * (.045 + .075 * t) * rng.uniform(.85, 1.1)
        lit_ellipse(cv, L, px, py, r, r * .85, mix(smoke, (165, 158, 158), .35 * t))
    # lava fountain
    for i in range(16):
        a = -math.pi / 2 + rng.uniform(-.8, .8)
        d = rng.uniform(.04, .17) * h
        cv.ellipse(x + math.cos(a) * d, ct + math.sin(a) * d * 1.2, max(.7, h * .012), max(.7, h * .012),
                   rng.choice([(255, 120, 30), (255, 200, 60), (240, 70, 30)]))
    cv.poly([(x - cw * .7, ct + h * .01), (x + cw * .7, ct + h * .01), (x + cw * .15, ct - h * .1), (x - cw * .15, ct - h * .1)], (255, 130, 35))
    cv.poly([(x - cw * .35, ct + h * .01), (x + cw * .35, ct + h * .01), (x, ct - h * .07)], (255, 225, 100))

    def prof(sg, t):
        # concave profile: gentle foot, steep upper slope
        return x + sg * (w / 2 - (w / 2 - cw) * t), y - (y - ct) * t ** 1.7
    for sg in (-1, 1):
        pts = [(x, y)] + [prof(sg, k / 12) for k in range(13)] + [(x, ct)]
        cv.poly(pts, lambda px, py, sg=sg: L.flat(scale(c, .88 + .24 * fbm(px * .12, py * .12, 3)), .9 if sg == sx else .5))
    cv.ellipse(x, ct, cw, max(1, h * .025), (60, 30, 25))
    cv.ellipse(x, ct, cw * .8, max(.8, h * .015), (255, 150, 40))
    # lava streams following the slope
    for sg, off, ln in ((-1, .55, .75), (1, .3, .5), (1, .8, .9), (-1, .1, .4)):
        prev = None
        for k in range(10):
            t = 1 - ln * k / 9
            bx, by = prof(sg, t)
            px = x + (bx - x) * (.35 + .6 * off) + rng.uniform(-1, 1) * w * .006
            if prev:
                cv.capsule(prev[0], prev[1], px, by, max(.6, h * .016 * (1 - k / 14)), (255, 95 + k * 10, 30))
            prev = (px, by)
    if hot:
        for k in range(3):
            cv.ellipse(x, ct, w * (.15 + .1 * k), h * (.12 + .08 * k), (255, 120, 40), alpha=.08)


# ---------------------------------------------------------------- campfire
@concept("campfire", height=.7, aspect=1.25, row="front", setting="field", on_top=.3,
         synonyms=["bonfire", "fire", "camp fire", "fire pit", "firepit", "flames"], default_color=(245, 125, 35))
def draw_campfire(cv, ctx, inst):
    L, h, w, x, y, rng = ctx.L, inst.h, inst.w, inst.x, inst.y, inst.rng
    flame = color_of(inst)
    if night(ctx) or ctx.time == "sunset":   # rule: firelight glows around the fire at night
        for k in range(3):
            cv.ellipse(x, y - h * .4, w * (.5 + .25 * k), h * (.55 + .25 * k), (255, 165, 75), alpha=.09)
        cv.ellipse(x, y, w * .9, h * .18, (255, 150, 60), alpha=.2)
    # back stones
    for k in range(5):
        a = math.pi + math.pi * (k + .5) / 5
        lit_ellipse(cv, L, x + math.cos(a) * w * .38, y - h * .07 + math.sin(a) * h * .06, w * .09, h * .06, (130, 126, 122))
    # crossed logs
    for s in (-1, 1):
        lit_capsule(cv, L, x - s * w * .36, y - h * .05, x + s * w * .3, y - h * .2, h * .055, WOOD)
        cv.ellipse(x - s * w * .36, y - h * .05, h * .05, h * .05, (190, 150, 100))
    # rule: flames = nested teardrop tongues (outer colour -> orange -> yellow core), side tongues lean outward
    def drop(bx, H, r, lean, col):
        yb = y - h * .12
        pts = []
        for k in range(13):
            u = k / 12
            hw = r * (1 - u) ** .85 * min(1.0, (u + .3) * 2.2)
            pts.append((bx - hw + lean * u * u, yb - H * u))
        for k in range(12, -1, -1):
            u = k / 12
            hw = r * (1 - u) ** .85 * min(1.0, (u + .3) * 2.2)
            pts.append((bx + hw + lean * u * u, yb - H * u))
        for k in range(1, 8):
            a = math.pi * k / 8
            pts.append((bx + math.cos(a) * r * .66, yb + math.sin(a) * r * .25))
        cv.poly(pts, col)
    hs = h * .88
    outer, midc = flame, mix(flame, (255, 175, 50), .6)
    for s_, k, col in ((-1, .65, outer), (1, .7, outer), (0, 1.0, outer)):
        drop(x + s_ * w * .14, hs * k * rng.uniform(.9, 1.0), w * (.17 if s_ else .22), s_ * w * .1 + rng.uniform(-.03, .03) * w, col)
    for s_, k in ((-1, .5), (1, .55), (0, .78)):
        drop(x + s_ * w * .09, hs * k, w * (.11 if s_ else .15), s_ * w * .05, midc)
    drop(x, hs * .48, w * .1, rng.uniform(-.02, .02) * w, (255, 236, 120))
    # front stones
    for k in range(4):
        a = math.pi * (k + .5) / 4
        lit_ellipse(cv, L, x + math.cos(a) * w * .42, y - h * .05 + math.sin(a) * h * .03, w * .1, h * .065, (140, 135, 128))
    for i in range(4):   # sparks
        cv.ellipse(x + rng.uniform(-.25, .25) * w, y - h * rng.uniform(1.0, 1.3), max(.6, h * .015), max(.6, h * .015), (255, 210, 90))


# ---------------------------------------------------------------- snowman
@concept("snowman", height=1.7, aspect=.62, row="mid", setting="snow", on_top=.9,
         synonyms=["snow man", "frosty"], plurals={"snowman": "snowmen"}, default_color=(250, 252, 255))
def draw_snowman(cv, ctx, inst):
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    f = -1 if inst.facing == "left" else 1
    col = inst.color
    snow = (248, 250, 255)
    accent = color_of(inst) if col and col != "white" else (205, 40, 45)
    if col and col != "white":   # rule: a coloured snowman keeps the shape but tints the snow + wears the colour
        snow = mix(snow, accent, .35)
    hat = accent if col and col not in ("white",) else (35, 32, 36)
    balls = [(.215, .2), (.53, .15), (.76, .11)]
    # twig arms behind the middle ball
    my = y - h * .55
    for s in (-1, 1):
        ex, ey = x + s * w * .48, my - h * .12
        cv.capsule(x + s * w * .15, my, ex, ey, max(.5, h * .014), (100, 65, 35))
        cv.capsule(ex - s * w * .07, ey + h * .02, ex - s * w * .05, ey - h * .05, max(.4, h * .01), (100, 65, 35))
    for cyf, rf in balls:
        cyy = y - h * cyf
        lit_ellipse(cv, L, x, cyy, h * rf * 1.02, h * rf, snow)
    hy = y - h * .76
    hr = h * .11
    # scarf around the neck + hanging tail
    cv.capsule(x - hr * .95, hy + hr * .85, x + hr * .95, hy + hr * .85, h * .035, L.flat(accent, .8))
    cv.poly([(x - f * hr * .5, hy + hr * .8), (x - f * hr * .05, hy + hr * .8), (x - f * hr * .15, hy + hr * 2.2),
             (x - f * hr * .65, hy + hr * 2.1)], L.flat(scale(accent, .85), .7))
    # coal eyes + buttons, carrot nose pointing the facing way
    ew = max(.7, h * .016)
    for e in (-1, 1):
        cv.ellipse(x + f * hr * .2 + e * hr * .33, hy - hr * .22, ew, ew, (25, 22, 25))
    cv.poly([(x + f * hr * .15, hy - hr * .02), (x + f * hr * .15, hy + hr * .22), (x + f * hr * 1.05, hy + hr * .12)], (240, 130, 30))
    for k in (.44, .53, .62):
        cv.ellipse(x + f * w * .02, y - h * k, ew * 1.1, ew * 1.1, (25, 22, 25))
    # top hat
    by = hy - hr * .75
    rect(cv, x - hr * 1.0, by - h * .025, x + hr * 1.0, by + h * .01, L.flat(hat, .7))
    rect(cv, x - hr * .65, y - h, x + hr * .65, by, cyl(L, x, hr * .65, hat))
    if col is None or col == "white":
        rect(cv, x - hr * .65, by - h * .05, x + hr * .65, by - h * .02, (200, 40, 45))


# ---------------------------------------------------------------- fountain
@concept("fountain", height=2.4, aspect=1.35, row="mid", setting="field", on_top=.4,
         synonyms=["water fountain", "stone fountain"], default_color=(205, 200, 190))
def draw_fountain(cv, ctx, inst):
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    stone = color_of(inst)
    water = (120, 185, 230) if not night(ctx) else (70, 100, 150)
    spray = (235, 246, 255)
    # rule: tiered fountain = wide basin + pedestal + upper bowl + white arcs of falling water
    bx, by = w * .48, y - h * .28
    # pedestal
    rect(cv, x - w * .05, y - h * .62, x + w * .05, by, cyl(L, x, w * .05, stone))
    # water arcs (behind bowl front rim)
    jt = y - h
    for s in (-1, 1):
        for k, reach in ((0, .2), (1, .34)):
            pts = []
            for j in range(9):
                t = j / 8
                px = x + s * w * (.03 + reach * t)
                py = (jt + h * .08 if k else y - h * .67) + (t * t) * ((by if k else y - h * .5) - (jt + h * .08 if k else y - h * .67))
                if k == 0:
                    py = y - h * .66 + (t * t) * h * .38 - math.sin(t * math.pi) * h * .05
                pts.append((px, py))
            for j in range(8):
                cv.capsule(pts[j][0], pts[j][1], pts[j + 1][0], pts[j + 1][1], max(.7, h * .022), spray, alpha=.9)
    cv.capsule(x, y - h * .66, x, jt + h * .04, max(.6, h * .02), spray, alpha=.9)
    for s in (-1, 1):
        for j in range(9):
            t = j / 8
            px = x + s * w * .25 * t
            py = jt + h * .04 + (t * t) * h * .55 - math.sin(t * math.pi) * h * .06
            if j:
                cv.capsule(ppx, ppy, px, py, max(.7, h * .02), spray, alpha=.9)
            ppx, ppy = px, py
    # upper bowl
    ux, uy = w * .22, y - h * .62
    cv.poly([(x - ux, uy), (x + ux, uy), (x + ux * .4, uy + h * .09), (x - ux * .4, uy + h * .09)], cyl(L, x, ux, stone))
    cv.ellipse(x, uy, ux, h * .03, water)
    # lower basin: front wall + water surface + rim
    cv.ellipse(x, by, bx, h * .07, water)
    rect(cv, x - bx, by, x + bx, y - h * .03, cyl(L, x, bx, stone))
    cv.ellipse(x, y - h * .03, bx, h * .03, cyl(L, x, bx, stone))
    cv.capsule(x - bx, by, x + bx, by, max(.6, h * .025), L.flat(lighter(stone, .2), .9))
    for s in (-1, 1):   # splash ripples
        cv.ellipse(x + s * w * .27, by - h * .005, w * .05, h * .015, spray, alpha=.8)


# ---------------------------------------------------------------- igloo
@concept("igloo", height=2.2, aspect=1.65, row="mid", setting="snow", on_top=.95,
         synonyms=["snow house", "iglu"], default_color=(236, 243, 252))
def draw_igloo(cv, ctx, inst):
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    f = -1 if inst.facing == "left" else 1
    c = color_of(inst)
    rx = w * .36
    dx = x - f * w * .1
    joint = scale(c, .78) if c[2] > 200 and c[0] > 200 else scale(c, .7)

    def blocks(cx, ry, rxx, rows):
        # rule: ice-block courses = horizontal rings + staggered vertical joints, following the dome curvature
        def pat(px, py, b):
            v = (y - py) / ry
            if v <= 0 or v >= 1:
                return b
            ang = math.asin(min(1, v))
            row = ang / (math.pi / 2) * rows
            fr = row - math.floor(row)
            if rxx * 2 / rows < 2.5:
                return b
            hw = rxx * math.cos(ang)
            u = (px - cx) / max(1e-6, hw) * 3 + (math.floor(row) % 2) * .5
            if fr < .12 or (u - math.floor(u)) < .06 * (1 + math.floor(row) * .3):
                return joint
            return b
        return pat
    def dome(cx, rxx, ry, pat):
        # rule: a dome is the UPPER half of a lit ellipse; it must not dip below the ground line
        pts = [(cx + math.cos(math.pi + math.pi * k / 24) * rxx, y + math.sin(math.pi + math.pi * k / 24) * ry) for k in range(25)]

        def col(px, py):
            u, v = (px - cx) / rxx, (py - y) / ry
            nz = math.sqrt(max(.02, 1 - u * u - v * v))
            return L.shade(pat(px, py, c), u, v, nz)
        cv.poly(pts, col)
    cv.ellipse(x, y, w * .5, h * .07, (0, 0, 0), alpha=.08)
    dome(dx, rx, h, blocks(dx, h, rx, 5))
    # entrance tunnel (toward the facing side)
    tx = x + f * w * .2
    trx, tr = w * .17, h * .52
    dome(tx, trx, tr, blocks(tx, tr, trx, 3))
    door = (255, 190, 100) if night(ctx) else (55, 70, 95)
    cv.poly(arch(tx - trx * .55, tx + trx * .55, y, y - tr * .75), door)
    if night(ctx):
        cv.ellipse(tx, y - tr * .3, trx * 1.1, tr * .8, (255, 190, 100), alpha=.07)


# ---------------------------------------------------------------- barn
@concept("red barn", height=9, aspect=1.25, row="back", setting="field", on_top=.98,
         synonyms=["barn", "farmhouse barn", "farm barn", "big red barn"], default_color=(178, 42, 38))
def draw_barn(cv, ctx, inst):
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    red = hazed(ctx, inst, color_of(inst), .7)
    trim = hazed(ctx, inst, (245, 242, 232) if inst.color != "white" else (150, 40, 40), .7)
    roof = hazed(ctx, inst, (70, 70, 78) if ctx.place != "snow" else (238, 242, 250), .7)
    sx = lit_side(L)
    # side wall receding (sun side) for volume
    fw = w * .72
    x0 = x - w / 2 if sx > 0 else x + w / 2 - fw
    x1 = x0 + fw
    wy = y - h * .5
    e = x1 if sx > 0 else x0
    sw = (w - fw) * sx
    dy = h * .06
    xm0 = (x0 + x1) / 2
    cv.poly([(e, y), (e + sw, y - dy), (e + sw, wy - dy), (e, wy)], L.flat(red, .95))
    # rule: the side roof follows the gambrel profile back, so the barn reads as one solid volume
    P1, P2, P3 = (e, wy), (e - sx * fw * .12, y - h * .8), (xm0, y - h)
    cv.poly([P2, P3, (P3[0] + sw, P3[1] - dy), (P2[0] + sw, P2[1] - dy)], L.flat(roof, .85))
    cv.poly([P1, P2, (P2[0] + sw, P2[1] - dy), (P1[0] + sw, P1[1] - dy)], L.flat(roof, .65))
    # rule: gambrel (two-pitch) roof outline + white X-braced doors = barn (not a house)
    xm = (x0 + x1) / 2
    gam = [(x0, y), (x1, y), (x1, wy), (x1 - fw * .12, y - h * .8), (xm, y - h), (x0 + fw * .12, y - h * .8), (x0, wy)]
    cv.poly(gam, L.flat(red, .6))
    if h > 30:   # vertical board lines
        for k in range(1, 12):
            bxk = x0 + fw * k / 12
            cv.capsule(bxk, y, bxk, wy - h * .1, .4, scale(red, .85), alpha=.5)
    rw = max(.6, h * .025)
    edge = gam[2:] + [gam[-1]]
    for i in range(len(gam) - 3):
        a, b = gam[2 + i], gam[3 + i]
        cv.capsule(a[0], a[1], b[0], b[1], rw * 1.4, L.flat(roof, .7))
    for p in ((x0, y, x0, wy), (x1, y, x1, wy)):
        cv.capsule(*p, rw, trim)
    # big doors
    dw, dh = fw * .22, h * .42
    for s in (-1, 1):
        d0, d1 = xm, xm + s * dw
        lo, hi = min(d0, d1), max(d0, d1)
        rect(cv, lo, y - dh, hi, y, L.flat(scale(red, .85), .6))
        for a, b in (((lo, y - dh), (hi, y)), ((hi, y - dh), (lo, y)), ((lo, y - dh), (hi, y - dh)), ((lo, y), (lo, y - dh)), ((hi, y), (hi, y - dh))):
            cv.capsule(a[0], a[1], b[0], b[1], rw, trim)
    # hayloft
    hl = fw * .09
    rect(cv, xm - hl, y - h * .76, xm + hl, y - h * .6, GLOW if night(ctx) else (45, 30, 25))
    for a, b in (((xm - hl, y - h * .76), (xm + hl, y - h * .76)), ((xm - hl, y - h * .6), (xm + hl, y - h * .6)),
                 ((xm - hl, y - h * .76), (xm - hl, y - h * .6)), ((xm + hl, y - h * .76), (xm + hl, y - h * .6))):
        cv.capsule(a[0], a[1], b[0], b[1], rw * .8, trim)


# ---------------------------------------------------------------- well
@concept("well", height=2.0, aspect=.85, row="mid", setting="field", on_top=.4,
         synonyms=["water well", "wishing well", "stone well"], default_color=(160, 152, 140))
def draw_well(cv, ctx, inst):
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    stone = color_of(inst)
    roof = (150, 70, 50) if ctx.place != "snow" else (240, 244, 250)
    bw = w * .4
    rim = y - h * .36
    unit = h * .06
    # rule: stone ring wall + two posts + little gable roof + bucket on a rope = wishing well
    for s in (-1, 1):
        lit_capsule(cv, L, x + s * w * .36, rim + h * .05, x + s * w * .36, y - h * .8, max(.7, h * .03), WOOD)
    cv.capsule(x - w * .4, y - h * .7, x + w * .4, y - h * .7, max(.6, h * .02), scale(WOOD, .8))
    cv.capsule(x + w * .4, y - h * .7, x + w * .47, y - h * .62, max(.5, h * .014), scale(WOOD, .7))   # crank
    cv.capsule(x + w * .05, y - h * .7, x + w * .05, y - h * .52, max(.4, h * .007), (200, 180, 140))
    cv.poly([(x - w * .03, y - h * .52), (x + w * .13, y - h * .52), (x + w * .11, y - h * .43), (x - w * .01, y - h * .43)],
            L.flat((130, 85, 50), .7))
    cv.ellipse(x, rim, bw, h * .055, (30, 30, 40))
    rect(cv, x - bw, rim, x + bw, y - h * .02, cyl(L, x, bw, lambda px, py: stones(px, py, unit, stone)))
    cv.ellipse(x, y - h * .02, bw, h * .04, cyl(L, x, bw, stone))
    cv.capsule(x - bw, rim, x + bw, rim, max(.6, h * .025), L.flat(lighter(stone, .2), .85))
    # gable roof (front view)
    cv.poly([(x - w * .5, y - h * .76), (x + w * .5, y - h * .76), (x, y - h)],
            lambda px, py: L.shade(roof, (px - x) / (w * .5) * .8, -.4, .7))
    cv.capsule(x - w * .5, y - h * .76, x + w * .5, y - h * .76, max(.5, h * .02), scale(roof, .7))


# ---------------------------------------------------------------- statue
@concept("statue", height=3.2, aspect=.45, row="mid", setting="field", on_top=.98,
         synonyms=["sculpture", "monument", "bronze statue", "marble statue"],
         implied_colors={"marble statue": "white"}, default_color=(110, 155, 135))
def draw_statue(cv, ctx, inst):
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    f = -1 if inst.facing == "left" else 1
    c = color_of(inst)
    stone = (190, 186, 178) if not (c[0] > 180 and c[1] > 180 and c[2] > 170) else (130, 126, 122)
    # plinth: base step + block + cap
    pt = y - h * .32
    rect(cv, x - w * .48, y - h * .06, x + w * .48, y, cyl(L, x, w * .48, scale(stone, .9)))
    rect(cv, x - w * .38, pt + h * .03, x + w * .38, y - h * .06, cyl(L, x, w * .38, stone))
    rect(cv, x - w * .44, pt, x + w * .44, pt + h * .04, cyl(L, x, w * .44, lighter(stone, .1)))
    # rule: one-colour figure in a long robe with a raised arm on a plinth = statue (not a person)
    s = h * .68
    fy = pt
    cv.poly([(x - s * .15, fy), (x + s * .15, fy), (x + s * .09, fy - s * .62), (x - s * .09, fy - s * .62)],
            cyl(L, x, s * .15, c))
    lit_capsule(cv, L, x - s * .08, fy - s * .62, x + s * .08, fy - s * .62, s * .07, c)
    lit_ellipse(cv, L, x, fy - s * .79, s * .085, s * .1, c)
    lit_capsule(cv, L, x + f * s * .09, fy - s * .64, x + f * s * .16, fy - s * .95, s * .04, c)       # raised arm
    lit_capsule(cv, L, x + f * s * .16, fy - s * .95, x + f * s * .17, fy - s * 1.03, s * .045, c)    # torch / held object
    cv.poly([(x + f * s * .12, fy - s * 1.03), (x + f * s * .22, fy - s * 1.03), (x + f * s * .17, fy - s * 1.12)],
            L.flat(lighter(c, .25), .9))
    lit_capsule(cv, L, x - f * s * .1, fy - s * .62, x - f * s * .14, fy - s * .3, s * .04, c)         # lowered arm
    for k in (.15, .3, .45):   # robe folds
        cv.capsule(x + s * (k - .3) * .3, fy - s * .55, x + s * (k - .3) * .45, fy, max(.4, s * .008), scale(c, .75), alpha=.6)


# ---------------------------------------------------------------- lattice tower (language shift 2)
@concept("eiffel tower", height=30, aspect=.5, row="mid", setting="park", on_top=.98,
         synonyms=["the eiffel tower", "eiffel", "lattice tower", "radio tower", "pylon", "transmission tower"],
         default_color=(95, 75, 60))
def draw_eiffel(cv, ctx, inst):
    """rule: a lattice tower = two legs curving in to a needle (the profile is concave), a big arch between the legs,
    two platform bands, and cross-bracing drawn as an X lattice so it reads as open iron, not a solid spire"""
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    iron = hazed(ctx, inst, color_of(inst))
    hw = lambda t: w * .48 * (1 - t) ** 2.2 + w * .02   # half width at height fraction t (concave)
    lat = max(1.5, h * .022)
    t1, t2 = .2, .5
    for side in (-1, 1):   # legs: outer edge + inner edge, filled with lattice
        pts_o = [(x + side * hw(t), y - h * t) for t in [k / 24 for k in range(25)]]
        pts_i = [(x + side * max(0.0, hw(t) - w * (.17 if t < t1 else .1) * (1 - t) - w * .012), y - h * t) for t in [k / 24 for k in range(25)]]
        poly = pts_o + pts_i[::-1]
        cv.poly(poly, lambda px, py: darker(iron, .7) if (int((px + py) / lat) + int((px - py) / lat)) % 3 == 0
                else L.shade(iron, 0, 0, 1))
    # the arch between the legs under the first platform
    n = 14
    arch = [(x + hw(0) * .62 * math.cos(math.pi * k / n), y - h * t1 * .55 * math.sin(math.pi * k / n) - h * .02) for k in range(n + 1)]
    for a, b in zip(arch, arch[1:]):
        cv.capsule(a[0], a[1], b[0], b[1], max(.6, h * .008), darker(iron, .85))
    for t, k in ((t1, .045), (t2, .03)):   # platforms
        rect(cv, x - hw(t) - w * .03, y - h * t - h * k * .5, x + hw(t) + w * .03, y - h * t + h * k * .5, L.flat(darker(iron, .8), .8))
    cv.capsule(x, y - h * .97, x, y - h, max(.5, w * .012), darker(iron, .7))   # needle
    if night(ctx):   # rule: lit at night, warm lamps up the legs
        for k in range(14):
            t = .05 + .85 * k / 13
            cv.ellipse(x + (hw(t) - w * .03) * (1 if k % 2 else -1), y - h * t, max(.6, h * .006), max(.6, h * .006), (255, 210, 120))
