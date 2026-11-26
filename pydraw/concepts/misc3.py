"""Frequently prompted things, wave 3: sea creatures (octopus, jellyfish, crab, starfish, seahorse, shark, seashell,
coral), bugs (bee, ladybug, spider, ant, snail, dragonfly, caterpillar, beetle), playground and street furniture
(swing, slide, seesaw, ferris wheel, carousel, street lamp, mailbox, phone booth), farm and garden (scarecrow,
haystack, wheelbarrow, beehive, bird nest, watering can), beach and camp (sandcastle, beach chair, hammock, sleeping
bag) and props (anchor, cannon, skull, feather, leaf, acorn, pinecone, envelope, flag, shopping cart, vending
machine, traffic cone, wind turbine, treehouse, pirate ship).
Each is reduced to the one silhouette that names it (eight curling arms, a five-point star, a striped fuzzy oval,
a spoked wheel on an A-frame) in 2-4 big colour masses, so it still reads at 15 px in pixel art."""
from ..kit import *
from .animals import Frame, EYE
from .animals2 import on_water, clip_above, ripple, FOAM
from .objects2 import U, lw, quad, rrect, cyl_shade, arc_pts, chain, ring, glow, night

WHITE = (246, 244, 238)
BLACK = (30, 28, 32)
WOOD = (172, 116, 64)
DARKWOOD = (100, 64, 36)
STEEL = (165, 172, 182)
IRON = (52, 52, 58)
SAND = (232, 205, 150)
STRAW = (232, 196, 92)
GREEN = (70, 150, 60)
WING = (225, 240, 252)


def F_of(cv, ctx, inst):
    return Frame(cv, ctx, inst)


def submerged(ctx, inst):
    """True when a sea creature sits in open water (water scene or the sea band of a beach), not underwater."""
    return ctx.place != "underwater" and on_water(ctx, inst)


def surfacing(cv, ctx, inst, draw, sink):
    """Draw a creature sunk by `sink` * h so only its top shows above the waterline, plus a ripple ring.
    rule: in a water scene a sea creature pokes its top out of the surface instead of standing on the water."""
    y = inst.y
    inst.y = y + inst.h * sink
    with clip_above(cv, y):
        draw(cv, ctx, inst)
    inst.y = y
    ripple(cv, ctx, inst, inst.x, y, inst.w * .42)


# ================================================================ sea creatures
def _octopus(cv, ctx, inst):
    F = F_of(cv, ctx, inst)
    c = color_of(inst)
    dark = scale(c, .72)
    sucker = mix(c, (255, 235, 220), .55)
    # rule: eight arms fan out from under the head and curl at the tips: the curl is what says "octopus"
    for i in range(8):
        t = (i - 3.5) / 3.5                       # -1 .. 1 left to right
        back = i % 2 == 1
        col = dark if back else c
        s = 1 if t >= 0 else -1
        pts = []
        for k in range(9):
            a = k / 8
            u = t * (.12 + .42 * a) + s * .06 * math.sin(a * 5.5 + i)
            v = .36 - .32 * a ** .8 + .05 * math.sin(a * 6 + i * 1.3)
            pts.append((u, max(.03, v)))
        cu, cv_ = pts[-1]
        for k in range(5):     # curled tip
            a = k / 4 * 4.2
            pts.append((cu + s * .045 * math.sin(a), cv_ + .045 * (1 - math.cos(a))))
        F.taper(pts, .07, .022, col)
        if not back:
            for k in (2, 4, 6):
                F.dot(pts[k][0], pts[k][1] - .03, .013, sucker)
    # head (mantle): a tall dome leaning back
    F.blob([("e", -.02, .6, .25, .28), ("e", 0, .4, .22, .12)], c)
    # rule: big white eyes with dark pupils at the base of the mantle give the octopus its face
    for du in (-.1, .1):
        F.dot(du, .42, .055, WHITE)
        F.dot(du + .01, .42, .03, EYE)
    F.ell(-.08, .72, .06, .04, lighter(c, .35), lit=False, alpha=.55)


def draw_octopus(cv, ctx, inst):
    if submerged(ctx, inst):
        surfacing(cv, ctx, inst, _octopus, .3)
    else:
        _octopus(cv, ctx, inst)


def _jellyfish(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    u = U(cv)
    lift = h * .06                                   # rule: a jellyfish floats, so it never touches the floor
    top, rim = y - h, y - h * .58
    # trailing tentacles: long thin wavy lines, then four frilly oral arms
    for i in range(7):
        tx = x + (i - 3) / 3 * w * .36
        pts = [(tx + math.sin(k * .9 + i) * w * .05, rim + (y - lift - rim) * k / 8) for k in range(9)]
        chain(cv, pts, lw(cv, w * .012), mix(c, (255, 255, 255), .35))
    for i in (-1.5, -.5, .5, 1.5):
        tx = x + i * w * .1
        pts = [(tx + math.sin(k * 1.4 + i * 2) * w * .04, rim + (y - lift - rim) * .75 * k / 6) for k in range(7)]
        for a, b in zip(pts, pts[1:]):
            lit_capsule(cv, L, a[0], a[1], b[0], b[1], lw(cv, w * .045), lighter(c, .2))
    # rule: the bell is a translucent dome with a glowing rim and a lighter crown: see-through = jellyfish
    bell = [(x - w * .45, rim)] + arc_pts(x, rim, w * .45, h * .42, math.pi, 2 * math.pi, 16)[1:] + \
           [(x + w * (.45 - k * .09), rim + h * .035 * (k % 2)) for k in range(11)]
    glow(cv, x, (top + rim) / 2, w * .6, mix(c, (255, 255, 255), .4), 1.4 if night(ctx) else .8)
    cv.poly(bell, lambda px, py: L.shade(mix(c, (255, 255, 255), .25 * (1 - (py - top) / (rim - top))),
                                         (px - x) / (w * .5), -.4, .8), alpha=.82)
    cv.ellipse(x - w * .12, top + h * .12, w * .12, h * .06, (255, 255, 255), alpha=.5)
    cv.ellipse(x, rim - h * .02, w * .44, max(u * .7, h * .03), lighter(c, .5), alpha=.75)


def draw_jellyfish(cv, ctx, inst):
    if submerged(ctx, inst):
        surfacing(cv, ctx, inst, _jellyfish, .45)
    else:
        _jellyfish(cv, ctx, inst)


def draw_crab(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    dark = scale(c, .7)
    u = U(cv)
    by = y - h * .36                     # body centre
    # rule: crab = wide oval shell, 3 bent legs per side, two big raised pincers and eyes on stalks
    for s in (-1, 1):
        for k in range(3):
            # rule: legs splay out sideways and bend sharply down at a high knee (spidery, never table legs)
            hx, hy = x + s * w * (.16 + k * .04), by + h * .04
            kx, ky = x + s * w * (.33 + k * .06), by - h * (.12 - k * .05)
            fx, fy = x + s * w * (.4 + k * .07), y - h * .01
            lit_capsule(cv, L, hx, hy, kx, ky, lw(cv, h * .032), dark)
            lit_capsule(cv, L, kx, ky, fx, fy, lw(cv, h * .022), dark)
        # arm up to the claw
        ax, ay = x + s * w * .2, by - h * .08
        ex, ey = x + s * w * .34, by - h * .34
        lit_capsule(cv, L, ax, ay, ex, ey, lw(cv, h * .06), c)
        cx, cy = x + s * w * .36, y - h * .78
        lit_ellipse(cv, L, cx, cy, w * .1, h * .16, c, rot=s * .35)
        # rule: the pincer gap is a dark notch cut into the top of the claw
        cv.poly([(cx + s * w * .02, cy - h * .2), (cx - s * w * .015, cy - h * .02), (cx + s * w * .07, cy - h * .12)],
                scale(c, .35))
    lit_ellipse(cv, L, x, by, w * .27, h * .22, c)
    cv.ellipse(x, by + h * .1, w * .2, h * .07, scale(c, .8), alpha=.6)
    for s in (-1, 1):
        sx = x + s * w * .07
        cv.capsule(sx, by - h * .14, sx, by - h * .3, lw(cv, h * .025), dark)
        cv.ellipse(sx, by - h * .32, max(u * .9, h * .05), max(u * .9, h * .05), WHITE)
        cv.ellipse(sx, by - h * .32, max(u * .55, h * .03), max(u * .55, h * .03), EYE)


def draw_starfish(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    u = U(cv)
    rng = inst.rng
    # rule: a starfish LIES FLAT, seen from above at an angle (squashed star), with fat tapering arms that curl a
    # little, rounded tips and a skin covered in pale bumps -- an upright, straight, pointy star reads as a star icon
    cy = y - h * .5
    Rx, Ry = w * .5, h * .5
    spin = rng.uniform(-.3, .3)
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5 + spin
        if i % 2 == 0:
            a += .12 * math.sin(i * 1.7)        # curled arms
            k = .96
        else:
            k = .42
        pts.append((x + math.cos(a) * Rx * k, cy + math.sin(a) * Ry * k))
    cv.ellipse(x + w * .02, cy + h * .1, Rx * .55, Ry * .5, (0, 0, 0), alpha=.12)
    tips = [pts[i] for i in range(0, 10, 2)]
    arms = []
    for i, (tx, ty) in enumerate(tips):   # each arm = a fat tapering, slightly bent tube with a rounded tip
        bend = .1 * math.sin(i * 2.3 + spin * 5)
        segs = []
        for j in range(5):
            t = j / 4
            ox, oy = -(ty - cy) / Ry * Rx * bend * math.sin(t * math.pi), (tx - x) / Rx * Ry * bend * math.sin(t * math.pi)
            segs.append((x + (tx - x) * t + ox, cy + (ty - cy) * t + oy, (w * .15) * (1 - t) + w * .05 * t))
        arms.append(segs)
    for segs in arms:
        for p0, p1 in zip(segs, segs[1:]):
            cv.capsule(p0[0], p0[1], p1[0], p1[1], p0[2] * 1.08, scale(c, .6))
    for segs in arms:
        for p0, p1 in zip(segs, segs[1:]):
            lit_capsule(cv, L, p0[0], p0[1], p1[0], p1[1], p0[2], c)
    lit_ellipse(cv, L, x, cy, w * .17, h * .17, c)
    for segs in arms:   # pale bumps down each arm
        for j in (1, 2, 3):
            px_, py_, r_ = segs[j]
            rr = max(u * .6, r_ * .3)
            cv.ellipse(px_, py_, rr, rr * .85, lighter(c, .5))
    cv.ellipse(x, cy, max(u * .8, w * .05), max(u * .7, h * .05), lighter(c, .5))


def _seahorse(cv, ctx, inst):
    F = F_of(cv, ctx, inst)
    c = color_of(inst)
    belly = lighter(c, .3)
    # rule: S-shaped upright body, curled tail at the bottom, horse-like head with a long tube snout facing forward
    spine = [(-.02, .78), (-.1, .66), (-.12, .52), (-.06, .38), (.0, .27), (-.04, .16), (-.12, .1), (-.16, .16),
             (-.11, .22), (-.06, .19)]
    radii = [.09, .11, .12, .11, .08, .055, .04, .03, .025, .02]
    for i in range(len(spine) - 1):
        a, b = spine[i], spine[i + 1]
        F.cap(a[0], a[1], b[0], b[1], (radii[i] + radii[i + 1]) / 2, c)
    # belly plates: pale ridged front
    F.taper([(.0, .62), (.02, .5), (.04, .4)], .05, .04, belly)
    for v in (.6, .52, .44, .36):
        F.cap(-.02, v, .07, v - .01, .008, scale(c, .7), lit=False)
    # dorsal fin
    F.poly([(-.18, .58), (-.25, .52), (-.2, .44), (-.14, .46)], lighter(c, .2))
    # head + snout
    F.ell(.02, .82, .1, .09, c)
    F.taper([(.08, .83), (.18, .81), (.26, .8)], .035, .028, c)
    F.poly([(-.06, .88), (-.02, .97), (.03, .9)], scale(c, .85))   # crown
    F.dot(.04, .85, .025, WHITE)
    F.dot(.05, .85, .014, EYE)


def draw_seahorse(cv, ctx, inst):
    if submerged(ctx, inst):
        surfacing(cv, ctx, inst, _seahorse, .12)
    else:
        _seahorse(cv, ctx, inst)


def _shark_body(F, c, belly):
    """Side-view shark: torpedo body, tall triangular dorsal fin, crescent tail, pectoral fin, white belly.
    Designed in a unit sketch (body length ~1) then stretched to fill the long, low box."""
    ku, kv, vc = 2.1, 1.45, .47

    def T(u, v):
        return (u * ku, vc + (v - .5) * kv)

    def poly(pts, col, n=(0, 0, 1)):
        F.poly([T(u, v) for u, v in pts], col, n)
    poly([(-.36, .52), (-.52, .8), (-.46, .52), (-.5, .3), (-.38, .48)], scale(c, .85))
    poly([(-.04, .65), (.06, .65), (-.08, .92)], scale(c, .95), (0, -.3, .9))
    poly([(-.3, .55), (-.27, .55), (-.31, .62)], scale(c, .85))
    a, b = T(0, .5), T(-.4, .5)
    n = T(.26, .51)
    F.blob([("e", a[0], a[1], .34 * ku, .13 * kv), ("c", b[0], b[1], T(-.1, .5)[0], b[1], .05 * kv),
            ("e", n[0], n[1], .14 * ku, .09 * kv)], c,
           lambda px, py, base: mix(belly, base, max(0, min(1, (F.uv(px, py)[1] - vc + .04 * kv) / (.06 * kv)))))
    poly([(.06, .44), (.18, .42), (-.02, .22)], scale(c, .8))
    for k in range(2):   # gill slits, well apart so they never merge into a glyph
        g1, g2 = T(.15 - k * .05, .56), T(.14 - k * .05, .47)
        F.cap(g1[0], g1[1], g2[0], g2[1], .008, scale(c, .6), lit=False)
    e = T(.27, .54)
    F.dot(e[0], e[1], .03, EYE)
    # rule: a dark mouth line under a pointed snout, gill slits and a tall fin = shark, not dolphin
    m1, m2 = T(.22, .45), T(.35, .46)
    F.cap(m1[0], m1[1], m2[0], m2[1], .012, (70, 36, 40), lit=False)


def draw_shark(cv, ctx, inst):
    F = F_of(cv, ctx, inst)
    c = color_of(inst)
    belly = (240, 240, 236)
    shore = getattr(ctx, "shore", None)
    if ctx.place == "beach" and shore is not None and inst.y > shore and inst.rel is None:
        # rule: a shark "at the beach" swims in the sea band beyond the foam line, shown smaller by distance
        y0 = inst.y, inst.h, inst.w
        inst.y, inst.h, inst.w = ctx.y0 + (shore - ctx.y0) * .7, inst.h * .8, inst.w * .8
        try:
            draw_shark(cv, ctx, inst)
        finally:
            inst.y, inst.h, inst.w = y0
        return
    if submerged(ctx, inst):
        # rule: a shark in open water is only its dorsal fin cutting the surface, with a dark shape below and a wake
        y = inst.y
        sx, sy = F.P(0, 0)
        dark = scale((34, 88, 138), .5)
        cv.ellipse(sx, y + inst.h * .12, inst.w * .3, inst.h * .09, dark, alpha=.55)
        tx, ty = F.P(-.75, 0)
        cv.poly([F.P(-.6, 0), (tx, ty + inst.h * .02), (tx, ty + inst.h * .22)], dark, alpha=.55)
        cv.poly([(p[0], p[1] + inst.h * .12) for p in (F.P(-.62, 0), F.P(-.85, .12), F.P(-.85, -.12))], dark, alpha=.55)
        fin = [F.P(-.12, 0), F.P(.1, 0), F.P(-.16, .5)]
        cv.poly(fin, lambda px, py: ctx.L.shade(c, -F.f * .3, -.2, .9))
        cv.poly([F.P(-.12, 0), F.P(-.05, 0), F.P(-.15, .45), F.P(-.16, .5)], scale(c, .7))
        for k in (1, 2):
            a, b = F.P(.12, 0), F.P(-.12 - k * .22, .0)
            cv.capsule(a[0], a[1] + k * inst.h * .04, b[0], b[1] + k * inst.h * .08, lw(cv, inst.h * .02), FOAM, alpha=.7)
        ripple(cv, ctx, inst, sx, y, inst.w * .16)
        return
    _shark_body(F, c, belly)


def draw_seashell(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    u = U(cv)
    word = getattr(inst, "word", "") or ""
    if word in ("conch", "conch shell"):
        # rule: a conch = a cone lying on its side: a stepped spiral spire to one end, knobs on the shoulder
        # and a big flared pink lip on the other end
        f = -1 if inst.facing == "left" else 1
        cy = y - h * .45
        body = [(x - f * w * .5, cy - h * .02), (x - f * w * .15, cy - h * .4), (x + f * w * .25, cy - h * .45),
                (x + f * w * .35, cy - h * .1), (x + f * w * .2, y - h * .02), (x - f * w * .15, y - h * .1)]
        cv.poly(body, lambda px, py: L.shade(c, 0, (py - cy) / h * 1.5, .9))
        for k in range(4):   # spiral bands on the spire
            t = .2 + k * .17
            bx = x - f * w * (.5 - t * .75)
            cv.capsule(bx, cy - h * (.04 + t * .5), bx + f * w * .05, cy + h * (t * .25), lw(cv, h * .02), scale(c, .72))
        for k in range(3):   # shoulder knobs
            kx = x - f * w * (.08 - k * .14)
            lit_ellipse(cv, L, kx, cy - h * .42, w * .05, h * .08, lighter(c, .15))
        lip = [(x + f * w * .05, cy - h * .35), (x + f * w * .45, cy - h * .5), (x + f * w * .5, cy), (x + f * w * .3, y - h * .02),
               (x + f * w * .05, y - h * .12)]
        cv.poly(lip, L.shade((246, 168, 150), f * .5, -.2, .8))
        cv.ellipse(x + f * w * .2, cy, w * .1, h * .25, (214, 110, 110), -f * .3)
        return
    # rule: a scallop shell = a fan with radiating ribs, a scalloped top edge and two small "ears" at the hinge
    hx, hy = x, y - h * .06
    n = 9
    R = h * .9
    edge = []
    for i in range(n * 2 + 1):
        a = math.pi + math.pi * i / (n * 2)
        rr = R * (1 if i % 2 == 0 else .93)
        edge.append((hx + math.cos(a) * rr * w / (2 * R) * 1.0, hy + math.sin(a) * rr))
    cv.poly([(hx, hy)] + edge, lambda px, py: L.shade(mix(c, lighter(c, .5), (hy - py) / R * .6), (px - hx) / w, -.3, .9))
    for i in range(1, n):
        a = math.pi + math.pi * i / n
        ex, ey = hx + math.cos(a) * R * .9 * w / (2 * R), hy + math.sin(a) * R * .9
        cv.capsule(hx, hy, ex, ey, lw(cv, w * .012, .5), scale(c, .72))
    cv.poly([(hx - w * .16, hy), (hx + w * .16, hy), (hx + w * .1, hy - h * .14), (hx - w * .1, hy - h * .14)], L.shade(scale(c, .9), 0, -.2, .9))


def draw_coral(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    rng = __import__("random").Random(inst.k * 31 + 7)
    if "brain" in (getattr(inst, "word", "") or ""):
        # rule: brain coral = a low round dome covered in meandering maze-like grooves
        bc = color_of(inst) if inst.color else (205, 170, 110)
        cx, cy, rx, ry = x, y - h * .38, w * .46, h * .4
        lit_ellipse(cv, L, cx, cy, rx, ry, bc)
        cv.poly(quad(x - rx, cy, x + rx, y), L.shade(scale(bc, .8), 0, .3, .8))
        cv.ellipse(cx, y - h * .02, rx, h * .06, scale(bc, .7))
        groove = scale(bc, .55)
        for k in range(7):
            yy = cy - ry * .75 + k * ry * .26
            half = rx * math.sqrt(max(0, 1 - ((yy - cy) / ry) ** 2)) * .9 if yy < cy else rx * .9
            pts = [(cx - half + 2 * half * i / 14, yy + math.sin(i * 1.4 + k * 2.1) * ry * .09) for i in range(15)]
            for a, b in zip(pts, pts[1:]):
                cv.capsule(a[0], a[1], b[0], b[1], max(.4, U(cv) * .45), groove)
        return
    # rule: branching coral = a recursive fork of thick round-tipped branches spreading up and out, with polyp dots
    segs = []

    def grow(px, py, ang, ln, r, d):
        ex, ey = px + math.cos(ang) * ln, py + math.sin(ang) * ln
        segs.append((px, py, ex, ey, r))
        if d < 3:
            spread = .45 + .1 * rng.random()
            grow(ex, ey, ang - spread, ln * .72, r * .78, d + 1)
            grow(ex, ey, ang + spread, ln * .72, r * .78, d + 1)
    for k, a in enumerate((-.55, 0, .55)):
        grow(x + a * w * .15, y, -math.pi / 2 + a * .7, h * (.34 if k == 1 else .28), max(U(cv) * .9, w * .065), 0)
    for a in segs:
        lit_capsule(cv, L, a[0], a[1], a[2], a[3], a[4], c)
    for a in segs:
        if a[4] < w * .045:
            cv.ellipse(a[2], a[3], a[4] * .7, a[4] * .7, lighter(c, .45))


# ================================================================ bugs
def _wings(cv, F, pts_list, alpha=.7):
    for pts in pts_list:
        cv.poly([F.P(u, v) for u, v in pts], WING, alpha=alpha)
        cv.poly([F.P(u, v) for u, v in pts[:3]], (255, 255, 255), alpha=.35)


def draw_bee(cv, ctx, inst):
    F = F_of(cv, ctx, inst)
    c = color_of(inst)
    word = getattr(inst, "word", "") or ""
    fat = word in ("bumblebee", "bumble bee")
    ry = .26 if fat else .22
    # rule: bee = round yellow body with thick black stripes, a black head, two clear wings up and a stinger
    F.poly([(-.42, .42), (-.52, .4), (-.42, .36)], BLACK)
    for su in (-.06, .1):   # legs
        F.cap(su, .3, su - .04, .1, .02, BLACK)
    F.ell(-.08, .42, .33, ry, c, pattern=lambda px, py, b: BLACK if (((F.uv(px, py)[0] + .5) / .14) % 1.0) < .42
          and -.38 < F.uv(px, py)[0] < .15 else b)
    F.ell(.28, .46, .13, .13, BLACK)
    F.dot(.33, .5, .03, WHITE)
    F.cap(.32, .57, .38, .72, .012, BLACK)
    F.cap(.27, .58, .3, .74, .012, BLACK)
    _wings(F.cv, F, [[(-.04, .56), (-.42, .98), (-.16, 1.02), (.06, .6)], [(.04, .58), (.02, .92), (.2, .9), (.12, .58)]])


def draw_ladybug(cv, ctx, inst):
    F = F_of(cv, ctx, inst)
    c = color_of(inst)
    # rule: ladybug = glossy red half-dome with a centre seam and big black spots, a black head at the front
    for su in (-.22, 0, .2):
        F.cap(su, .2, su + .05, .02, .025, BLACK)
    F.ell(.36, .28, .14, .14, BLACK)
    for du in (-.04, .04):
        F.dot(.42 + du, .34, .03, WHITE)
    spots = [(-.24, .36), (-.02, .42), (.16, .34), (-.3, .18), (-.06, .2), (.14, .16)]

    def pat(px, py, b):
        u, v = F.uv(px, py)
        for su, sv in spots:
            if (u - su) ** 2 + ((v - sv) * 1.2) ** 2 < .085 ** 2:
                return BLACK
        return b
    F.ell(-.02, .26, .42, .25, c, pattern=pat)
    # rule: the wing-case seam runs from the head back over the top
    F.cap(.22, .46, -.42, .3, .012, BLACK, lit=False)
    F.ell(-.12, .42, .1, .04, (255, 255, 255), lit=False, alpha=.55, rot=.3)


def draw_spider(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    u = U(cv)
    cx, cy = x, y - h * .55
    R = h * .45
    silk = (240, 244, 250)
    # rule: the web (spokes + a spiral of straight chords) is what makes a tiny dark blob read as a spider
    n = 10
    for i in range(n):
        a = i * 2 * math.pi / n
        cv.capsule(cx, cy, cx + math.cos(a) * R * w / h, cy + math.sin(a) * R, lw(cv, h * .006, .45), silk, alpha=.75)
    for k in range(1, 5):
        rr = R * k / 4.6
        pts = [(cx + math.cos(i * 2 * math.pi / n) * rr * w / h, cy + math.sin(i * 2 * math.pi / n) * rr) for i in range(n + 1)]
        chain(cv, pts, lw(cv, h * .005, .4), silk)
    # thread up from the anchor and down to the ground
    cv.capsule(cx, cy - R, cx, y - h, lw(cv, h * .005, .45), silk, alpha=.75)
    # spider: 8 legs, 4 per side, each bent at a high knee
    bx, by = cx, cy + h * .02
    for s in (-1, 1):
        for k in range(4):
            a = -.9 + k * .55
            kx, ky = bx + s * math.cos(a) * h * .14, by + math.sin(a) * h * .14 - h * .06
            fx, fy = bx + s * math.cos(a) * h * .25, by + math.sin(a) * h * .25 + h * .05
            cv.capsule(bx, by, kx, ky, lw(cv, h * .018), scale(c, .8))
            cv.capsule(kx, ky, fx, fy, lw(cv, h * .014), scale(c, .8))
    lit_ellipse(cv, L, bx, by + h * .07, h * .085, h * .1, c)
    lit_ellipse(cv, L, bx, by - h * .04, h * .055, h * .05, c)
    for s in (-1, 1):
        cv.ellipse(bx + s * h * .02, by - h * .05, max(u * .55, h * .012), max(u * .55, h * .012), (230, 60, 50))


def draw_ant(cv, ctx, inst):
    F = F_of(cv, ctx, inst)
    c = color_of(inst)
    # rule: ant = three beads (head, small thorax, big teardrop gaster) on a pinched waist, 6 thin legs, bent antennae
    for (hu, ku, fu) in ((.06, .0, -.14), (.1, .14, .16), (.13, .28, .36)):
        F.cap(hu, .32, ku, .38, .022, scale(c, .85))
        F.cap(ku, .38, fu, .02, .018, scale(c, .85))
    F.ell(-.3, .34, .2, .15, c, rot=.25)
    F.cap(-.12, .33, .02, .33, .025, c)
    F.ell(.1, .34, .11, .07, c)
    F.ell(.32, .38, .1, .1, c)
    F.cap(.36, .45, .42, .6, .012, c)
    F.cap(.42, .6, .52, .58, .012, c)
    F.dot(.37, .4, .022, (250, 250, 250) if sum(c) < 200 else EYE)
    F.ell(-.34, .42, .08, .04, lighter(c, .4), lit=False, alpha=.5, rot=.25)


def draw_snail(cv, ctx, inst):
    F = F_of(cv, ctx, inst)
    shell = color_of(inst)
    body = (196, 178, 150) if not inst.color or inst.color not in ("brown", "tan", "beige") else (180, 190, 170)
    # rule: snail = a big spiral shell on top of a low soft foot with two eye stalks at the front
    F.blob([("c", -.46, .07, .34, .1, .07), ("c", .34, .1, .44, .22, .07)], body)
    for du in (0, .06):
        F.cap(.4 + du * .5, .26, .42 + du, .5, .014, body)
        F.dot(.42 + du, .5, .03, scale(body, .5))
    cx, cy = -.06, .43
    F.ell(cx, cy, .33, .32, shell)
    # rule: the spiral groove is drawn as an inward arc so the shell can't be mistaken for a ball
    pts = []
    for k in range(40):
        t = k / 39
        a = t * 4.2 * math.pi
        r = .3 * (1 - t) ** .9
        pts.append((cx + math.cos(a) * r * 1.0, cy + math.sin(a) * r))
    for a, b in zip(pts, pts[1:]):
        F.cap(a[0], a[1], b[0], b[1], .018, scale(shell, .6), lit=False)
    F.ell(cx - .1, cy + .14, .07, .04, lighter(shell, .5), lit=False, alpha=.5, rot=.4)


def draw_dragonfly(cv, ctx, inst):
    F = F_of(cv, ctx, inst)
    c = color_of(inst)
    # rule: dragonfly = a long needle tail, a big-eyed head and two pairs of long clear wings held straight out
    # (seen from above: the wings cross the body like an X with a slight backward sweep)
    vein = (120, 140, 165)
    for du, ln, sw in ((.06, .44, .18), (-.06, .4, .3)):
        for s in (1, -1):
            A, B = F.P(du, .55), F.P(du - math.sin(sw) * ln, .55 + s * math.cos(sw) * ln)
            rot = math.atan2(B[1] - A[1], B[0] - A[0])
            cv.ellipse((A[0] + B[0]) / 2, (A[1] + B[1]) / 2, ln * .5 * inst.h, ln * .12 * inst.h, WING, rot, alpha=.6)
            cv.capsule(A[0], A[1], B[0], B[1], lw(cv, inst.h * .007, .45), vein)
    # rule: body drawn thick (tail ~1/12 of the length, fat thorax) so its colour survives at flyer sizes
    F.taper([(.0, .55), (-.2, .54), (-.42, .53), (-.62, .52)], .045, .03, c,
            pattern=lambda px, py, b: scale(b, .6) if ((F.uv(px, py)[0] / .08) % 1) < .22 else b)
    F.ell(.08, .55, .11, .07, c)
    F.ell(.21, .56, .075, .075, scale(c, .9))
    F.dot(.23, .58, .035, (40, 60, 50))
    F.dot(.21, .61, .012, (255, 255, 255))


def draw_caterpillar(cv, ctx, inst):
    F = F_of(cv, ctx, inst)
    c = color_of(inst)
    # rule: caterpillar = a row of fat round segments humped in the middle, a bigger head with antennae, stubby feet
    n = 7
    segs = []
    for i in range(n):
        t = i / (n - 1)
        u = -.42 + t * .74
        v = .13 + .16 * math.sin(math.pi * t) ** 2
        segs.append((u, v))
    for u, v in segs:
        if v < .2:   # rule: only the segments touching the ground get stubby feet; the hump is lifted clear
            F.cap(u, .05, u, .02, .022, scale(c, .6))
    for i, (u, v) in enumerate(segs):
        F.ell(u, v, .085, .13, c if i % 2 == 0 else scale(c, .88))
        F.dot(u, v + .02, .018, (250, 220, 60) if inst.color not in ("yellow",) else (40, 120, 40))
    hu, hv = .43, .3
    F.cap(hu, hv + .1, hu + .03, hv + .24, .012, BLACK)
    F.cap(hu - .06, hv + .1, hu - .07, hv + .24, .012, BLACK)
    F.ell(hu, hv, .1, .12, mix(c, (255, 230, 120), .15))
    F.dot(hu + .04, hv + .03, .025, EYE)
    F.cap(hu + .03, hv - .05, hu + .08, hv - .05, .01, scale(c, .4), lit=False)


def draw_beetle(cv, ctx, inst):
    F = F_of(cv, ctx, inst)
    c = color_of(inst)
    # rule: beetle = one hard glossy oval split by a seam, a small head with a curved horn, six jointed legs
    for (hu, ku, fu) in ((-.18, -.3, -.38), (0, .02, -.04), (.16, .3, .36)):
        F.cap(hu, .22, ku, .26, .028, scale(c, .6))
        F.cap(ku, .26, fu, .02, .022, scale(c, .6))
    F.ell(-.06, .34, .36, .24, c, pattern=lambda px, py, b: mix(b, (120, 200, 160), .15 * max(0, F.uv(px, py)[1] - .3) / .3))
    F.cap(.24, .5, -.4, .4, .01, scale(c, .45), lit=False)
    F.ell(.3, .32, .1, .11, scale(c, .75))
    F.taper([(.34, .38), (.44, .5), (.46, .62), (.42, .7)], .035, .018, scale(c, .75))
    F.dot(.34, .34, .02, (240, 240, 240))
    F.ell(-.14, .48, .14, .05, (255, 255, 255), lit=False, alpha=.45, rot=.1)


# ================================================================ playground, park and street
def draw_swing(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    t = lw(cv, h * .03)
    top = y - h * .96
    # rule: swing set = A-frame legs at both ends, one top bar, seats hanging on two straight chains each
    for ex in (x - w * .42, x + w * .42):
        for d in (-1, 1):
            lit_capsule(cv, L, ex, top, ex + d * w * .1, y, t, scale(c, .9) if d < 0 else c)
        cv.capsule(ex - w * .05, y - h * .35, ex + w * .05, y - h * .35, t * .7, scale(c, .8))
    lit_capsule(cv, L, x - w * .46, top, x + w * .46, top, t * 1.1, c)
    seat_y = y - h * .22
    chain_c = (150, 152, 160)
    for k, sx in enumerate((x - w * .18, x + w * .18)):
        sw = w * .09
        cv.capsule(sx - sw, top, sx - sw, seat_y, lw(cv, h * .01, .5), chain_c)
        cv.capsule(sx + sw, top, sx + sw, seat_y, lw(cv, h * .01, .5), chain_c)
        cv.poly(rrect(sx - sw * 1.25, seat_y - h * .015, sx + sw * 1.25, seat_y + h * .035, h * .015),
                L.shade((40, 40, 46) if c[0] > 120 or c[2] < 100 else (220, 60, 50), 0, -.3, .9))


def draw_slide(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    f = -1 if inst.facing == "left" else 1
    frame = (80, 120, 190) if not (inst.color in ("blue",)) else (230, 190, 50)
    t = lw(cv, h * .025)
    lx = x - f * w * .42                 # ladder side
    px = x - f * w * .2                  # platform edge (chute start)
    pt = y - h * .62                     # platform height
    # ladder: two rails + rungs
    for d in (0, 1):
        lit_capsule(cv, L, lx + f * d * w * .14, y, lx + f * d * w * .14 + f * w * .04, pt, t, frame)
    for k in range(1, 5):
        ry = y - (y - pt) * k / 5
        a = lx + f * w * .01 * k
        cv.capsule(a, ry, a + f * w * .14, ry, t * .8, scale(frame, .85))
    # platform + safety rails
    cv.poly(quad(min(lx, px), pt - h * .03, max(lx, px) + 0, pt + h * .02), L.shade(frame, 0, -.5, .8))
    for d in (lx, px):
        lit_capsule(cv, L, d, pt, d, pt - h * .3, t, frame)
    cv.capsule(lx, pt - h * .3, px, pt - h * .3, t, frame)
    # rule: the chute is a wide coloured band sloping down and flattening out at the bottom with raised side lips
    ex = x + f * w * .48
    chute = [(px, pt - h * .03), (px + f * w * .45, y - h * .14), (ex, y - h * .07), (ex, y - h * .01),
             (px + f * w * .45, y - h * .06), (px, pt + h * .1)]
    # rule: chute shaded gently (no lightening) so a requested colour stays that hue instead of washing to yellow
    cv.poly(chute, L.shade(c, f * .2, -.3, .9))
    lip = [(px, pt - h * .03), (px + f * w * .45, y - h * .14), (ex, y - h * .07), (ex, y - h * .1),
           (px + f * w * .45, y - h * .19), (px, pt - h * .1)]
    cv.poly(lip, L.shade(scale(c, .85), 0, -.3, .9))
    lit_capsule(cv, L, px + f * w * .3, y - h * .25, px + f * w * .3, y, t, frame)


def draw_seesaw(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    f = -1 if inst.facing == "left" else 1
    piv = (x, y - h * .55)
    # rule: seesaw = a long plank tilted across a central triangular pivot, a handle and seat at each end
    cv.poly([(x - w * .08, y), (x + w * .08, y), (x, piv[1])], L.shade((90, 90, 100), 0, 0, 1))
    ang = .22 * f
    dx, dy = math.cos(ang) * w * .48, math.sin(ang) * w * .48
    a, b = (piv[0] - dx, piv[1] - dy), (piv[0] + dx, piv[1] + dy)
    lit_capsule(cv, L, a[0], a[1], b[0], b[1], lw(cv, h * .07), c)
    for e, k in ((a, -1), (b, 1)):
        hx, hy = piv[0] + (e[0] - piv[0]) * .78, piv[1] + (e[1] - piv[1]) * .78
        cv.capsule(hx, hy, hx, hy - h * .28, lw(cv, h * .035), (70, 70, 80))
        cv.capsule(hx - w * .03, hy - h * .28, hx + w * .03, hy - h * .28, lw(cv, h * .035), (70, 70, 80))
    lit_ellipse(cv, L, piv[0], piv[1], h * .07, h * .07, (70, 70, 80))


def draw_ferris_wheel(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    hz = lambda col: hazed(ctx, inst, col)
    R = min(w * .48, h * .45)
    cx, cy = x, y - h + R + h * .02
    t = lw(cv, R * .03)
    # support: an A-frame from the ground to the hub
    for d in (-1, 1):
        cv.capsule(cx, cy, cx + d * R * .62, y, t * 1.4, hz((90, 92, 104)))
    # rule: ferris wheel = a big rim, many spokes from a hub and little cabins hanging off the rim
    n = 16
    for i in range(n):
        a = i * 2 * math.pi / n
        cv.capsule(cx, cy, cx + math.cos(a) * R, cy + math.sin(a) * R, lw(cv, R * .012, .45), hz(lighter(c, .3)))
    ring(cv, cx, cy, R, R, t, hz(c), n=40)
    ring(cv, cx, cy, R * .85, R * .85, t * .6, hz(scale(c, .85)), n=40)
    cabs = [(230, 70, 60), (250, 190, 50), (70, 150, 220), (90, 180, 90)]
    nc = 10
    lights = night(ctx)
    for i in range(nc):
        a = i * 2 * math.pi / nc + .15
        px_, py_ = cx + math.cos(a) * R, cy + math.sin(a) * R
        cw = R * .1
        cv.capsule(px_, py_, px_, py_ + cw * .6, lw(cv, R * .01, .4), hz((80, 80, 90)))
        cv.poly(rrect(px_ - cw, py_ + cw * .5, px_ + cw, py_ + cw * 2.1, cw * .35), L.shade(hz(cabs[i % 4]), 0, 0, 1))
        if lights:
            glow(cv, px_, py_, R * .12, (255, 230, 150), 1.2)
    lit_ellipse(cv, L, cx, cy, R * .08, R * .08, hz((200, 200, 210)))
    if lights:
        for i in range(24):
            a = i * 2 * math.pi / 24
            cv.ellipse(cx + math.cos(a) * R, cy + math.sin(a) * R, max(U(cv) * .6, R * .02), max(U(cv) * .6, R * .02), (255, 240, 180))


def draw_carousel(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    u = U(cv)
    rw = w * .5
    roof_top, roof_bot = y - h, y - h * .62
    base_top = y - h * .1
    # platform drum
    cv.poly(quad(x - rw * .92, base_top, x + rw * .92, y), cyl_shade(L, (200, 170, 110), x, rw))
    cv.ellipse(x, base_top, rw * .92, h * .05, L.shade((220, 200, 150), 0, -1, .6))
    # centre column
    cv.poly(quad(x - rw * .14, roof_bot, x + rw * .14, base_top), cyl_shade(L, (240, 220, 170), x, rw * .14))
    # rule: carousel = striped circus-tent roof over poles, each pole carrying a horse at a different height
    nh = 4
    for i in range(nh):
        px_ = x + (i - (nh - 1) / 2) / ((nh - 1) / 2) * rw * .7
        cv.capsule(px_, roof_bot, px_, base_top, lw(cv, w * .012), (230, 200, 90))
        hy = base_top - h * (.18 + .08 * (i % 2))
        f = 1 if i < nh / 2 else -1
        hc = (250, 248, 240) if i % 2 == 0 else (200, 150, 100)
        lit_ellipse(cv, L, px_, hy, w * .07, h * .05, hc)
        lit_capsule(cv, L, px_ + f * w * .05, hy - h * .02, px_ + f * w * .08, hy - h * .09, lw(cv, h * .025), hc)
        lit_ellipse(cv, L, px_ + f * w * .1, hy - h * .09, w * .03, h * .025, hc, rot=f * .5)
        for d in (-1, 1):
            cv.capsule(px_ + d * w * .04, hy + h * .03, px_ + d * w * .06, hy + h * .09, lw(cv, h * .015), hc)
    # roof: cone with alternating stripes and a scalloped valance
    def roof(px, py):
        a = (px - x) / (rw * (py - roof_top) / (roof_bot - roof_top) + 1e-6)
        k = int((a + 1) * 4) % 2
        base = c if k == 0 else (250, 246, 236)
        return L.shade(base, a * .8, -.4, .8)
    cv.poly([(x, roof_top), (x + rw, roof_bot), (x - rw, roof_bot)], roof)
    for k in range(8):
        sx = x - rw + (k + .5) * rw * 2 / 8
        cv.ellipse(sx, roof_bot, rw / 8, h * .045, L.shade(c if k % 2 == 0 else (250, 246, 236), 0, .3, .9))
    cv.capsule(x, roof_top, x, roof_top - h * .06, lw(cv, w * .012), (230, 200, 90))
    cv.ellipse(x, roof_top - h * .07, max(u, w * .025), max(u, w * .025), (240, 200, 60))
    if night(ctx):
        for k in range(9):
            sx = x - rw + k * rw * 2 / 8
            cv.ellipse(sx, roof_bot + h * .04, max(u * .6, w * .01), max(u * .6, w * .01), (255, 240, 170))
            glow(cv, sx, roof_bot + h * .04, h * .06, (255, 220, 140), 1.0)


def draw_street_lamp(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    t = lw(cv, w * .07)
    on = ctx.time in ("night", "sunset")
    # rule: street lamp = a tall thin dark pole on a flared base with a lantern head on top that glows at night
    cv.poly([(x - w * .2, y), (x + w * .2, y), (x + w * .1, y - h * .08), (x - w * .1, y - h * .08)], cyl_shade(L, c, x, w * .2))
    lit_capsule(cv, L, x, y - h * .06, x, y - h * .8, t, c)
    cv.poly(quad(x - w * .13, y - h * .82, x + w * .13, y - h * .79), L.shade(c, 0, -.5, .8))
    glass = (255, 236, 160) if on else (215, 225, 230)
    gt, gb = y - h * .95, y - h * .82
    if on:
        glow(cv, x, (gt + gb) / 2, h * .28, (255, 220, 140), 2.2)
        cv.poly([(x - w * .5, y), (x + w * .5, y), (x + w * .12, gb), (x - w * .12, gb)], (255, 230, 160), alpha=.08)
    cv.poly([(x - w * .2, gt), (x + w * .2, gt), (x + w * .13, gb), (x - w * .13, gb)], glass)
    cv.capsule(x, gt, x, gb, lw(cv, w * .03, .5), scale(c, .9))
    cv.poly([(x - w * .28, gt), (x + w * .28, gt), (x, y - h)], L.shade(c, 0, -.6, .8))


def draw_mailbox(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    word = getattr(inst, "word", "") or ""
    f = -1 if inst.facing == "left" else 1
    if word in ("postbox", "post box", "letterbox", "letter box", "pillar box"):
        # rule: a pillar box = a red cylinder with a domed cap, a dark letter slot and a wider plinth
        rx = w * .36
        cv.poly(quad(x - rx * 1.1, y - h * .08, x + rx * 1.1, y), cyl_shade(L, scale(c, .85), x, rx * 1.1))
        cv.poly(quad(x - rx, y - h * .82, x + rx, y - h * .08), cyl_shade(L, c, x, rx))
        cv.poly(quad(x - rx * 1.08, y - h * .84, x + rx * 1.08, y - h * .78), cyl_shade(L, c, x, rx * 1.08))
        cv.ellipse(x, y - h * .84, rx, h * .16, cyl_shade(L, c, x, rx))
        cv.poly(rrect(x - rx * .55, y - h * .66, x + rx * .55, y - h * .62, h * .01), (30, 20, 22))
        cv.poly(quad(x - rx * .3, y - h * .5, x + rx * .3, y - h * .38), L.shade(scale(c, .8), 0, 0, 1))
        return
    # rule: a rural mailbox = a loaf-shaped box (flat bottom, round top) on a wooden post, with a red flag up
    post = (130, 90, 55)
    cv.poly(quad(x - w * .07, y - h * .55, x + w * .07, y), cyl_shade(L, post, x, w * .07))
    bx0, bx1 = x - w * .46, x + w * .42
    by0, by1 = y - h, y - h * .55
    r = (by1 - by0) * .55
    cv.poly([(bx0, by1)] + arc_pts(bx0 + r, by0 + r, r, r, math.pi, 1.5 * math.pi, 6) +
            arc_pts(bx1 - r, by0 + r, r, r, 1.5 * math.pi, 2 * math.pi, 6) + [(bx1, by1)],
            lambda px, py: L.shade(c, 0, (py - (by0 + r)) / (by1 - by0) * 1.2, .8))
    door = bx1 if f > 0 else bx0
    cv.capsule(door, by0 + r * .4, door, by1, lw(cv, w * .03), scale(c, .7))
    fx = x - f * w * .3
    cv.capsule(fx, by1 - h * .05, fx, by0 - h * .02, lw(cv, w * .025), (200, 40, 40))
    cv.poly([(fx, by0 - h * .02), (fx + f * w * .2, by0 - h * .02), (fx + f * w * .2, by0 + h * .1), (fx, by0 + h * .1)], L.shade((215, 45, 40), 0, 0, 1))


def draw_phone_booth(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    u = U(cv)
    x0, x1 = x - w * .45, x + w * .42
    top = y - h * .9
    # rule: phone booth = a tall red box with a domed crown, a dark sign band and a front door of small window panes
    lit_box(cv, L, x0, top, x1, y, w * .14, c, side=1)
    cv.poly(arc_pts((x0 + x1) / 2, top, (x1 - x0) * .52, h * .08, math.pi, 2 * math.pi, 10), L.shade(c, 0, -.8, .6))
    cv.poly(quad(x0 + w * .06, top + h * .03, x1 - w * .06, top + h * .08), (40, 36, 40))
    if night(ctx):
        cv.poly(quad(x0 + w * .1, top + h * .04, x1 - w * .1, top + h * .07), (255, 245, 220))
    gx0, gx1, gy0, gy1 = x0 + w * .1, x1 - w * .1, top + h * .12, y - h * .2
    glass = (255, 236, 170) if night(ctx) else (160, 200, 220)
    cv.poly(quad(gx0, gy0, gx1, gy1), glass)
    for k in range(1, 3):
        gx = gx0 + (gx1 - gx0) * k / 3
        cv.capsule(gx, gy0, gx, gy1, lw(cv, w * .025, .6), c)
    for k in range(1, 6):
        gy = gy0 + (gy1 - gy0) * k / 6
        cv.capsule(gx0, gy, gx1, gy, lw(cv, w * .025, .6), c)
    cv.poly(quad(x1 - w * .14, y - h * .5, x1 - w * .1, y - h * .42), (60, 60, 64))


# ================================================================ farm and garden
def draw_scarecrow(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    u = U(cv)
    sack = (214, 188, 140)
    pole = (120, 82, 48)
    arm_y = y - h * .62
    # rule: scarecrow = a pole cross with a plaid shirt stretched along the arms, a sack head with a stitched face,
    # a floppy straw hat and straw tufts sticking out of the cuffs and collar
    cv.poly(quad(x - w * .03, y - h * .7, x + w * .03, y), L.shade(pole, 0, 0, 1))
    cv.poly(quad(x - w * .48, arm_y - h * .02, x + w * .48, arm_y + h * .02), L.shade(pole, 0, -.3, .9))
    for s_ in (-1, 1):     # straw tufts at the cuffs
        ex = x + s_ * w * .42
        for k in range(4):
            cv.capsule(ex, arm_y, ex + s_ * w * (.06 + .02 * (k % 2)), arm_y + h * (-.05 + k * .035), lw(cv, h * .01, .5), STRAW)
    # trousers (patched blue) hanging below the shirt
    cv.poly([(x - w * .14, y - h * .42), (x + w * .14, y - h * .42), (x + w * .13, y - h * .18), (x + w * .02, y - h * .18),
             (x, y - h * .3), (x - w * .02, y - h * .18), (x - w * .13, y - h * .18)], L.shade((70, 100, 150), 0, 0, 1))
    for d in (-1, 1):
        for k in range(3):
            cv.capsule(x + d * w * .08, y - h * .18, x + d * w * (.06 + k * .025), y - h * .12, lw(cv, h * .008, .5), STRAW)

    def plaid(px, py):
        g = (int((px - x) / max(u * 2, w * .06)) + int((py - arm_y) / max(u * 2, w * .06))) % 2
        return L.shade(c if g else scale(c, .72), 0, 0, 1)
    cv.poly([(x - w * .42, arm_y - h * .05), (x + w * .42, arm_y - h * .05), (x + w * .42, arm_y + h * .06),
             (x + w * .17, arm_y + h * .07), (x + w * .16, y - h * .4), (x - w * .16, y - h * .4),
             (x - w * .17, arm_y + h * .07), (x - w * .42, arm_y + h * .06)], plaid)
    # head
    hy = y - h * .76
    lit_ellipse(cv, L, x, hy, w * .11, h * .09, sack)
    cv.capsule(x - w * .05, hy + h * .08, x + w * .05, hy + h * .08, lw(cv, h * .012), (150, 110, 70))
    for d in (-1, 1):
        cv.ellipse(x + d * w * .04, hy - h * .01, max(u * .7, w * .018), max(u * .7, w * .018), BLACK)
    cv.capsule(x - w * .045, hy + h * .04, x + w * .045, hy + h * .04, lw(cv, h * .007, .5), BLACK)
    # hat: wide brim + crown, straw coloured
    hat = (190, 150, 80)
    cv.ellipse(x, hy - h * .07, w * .2, h * .03, L.shade(hat, 0, -1, .5))
    cv.poly([(x - w * .1, hy - h * .07), (x + w * .1, hy - h * .07), (x + w * .07, hy - h * .2), (x - w * .07, hy - h * .2)],
            L.shade(hat, 0, 0, 1))
    cv.poly(quad(x - w * .095, hy - h * .11, x + w * .095, hy - h * .085), (150, 60, 50))


def draw_haystack(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    word = getattr(inst, "word", "") or ""
    rng = __import__("random").Random(inst.k * 13 + 3)
    if "bale" in word:
        # rule: a round hay bale = a big cylinder on its side: spiral rolled face + straw-streaked body
        R = h * .5
        fx = x - w * .5 + R * .7
        cv.poly(quad(fx, y - 2 * R, x + w * .5, y), lambda px, py: L.shade(scale(c, .9 + .2 * fbm(px * .3, py * .05, 4)), 0, (py - (y - R)) / R, .9))
        lit_ellipse(cv, L, fx, y - R, R * .7, R, lighter(c, .1))
        pts = [(fx + math.cos(t * 6 * math.pi) * R * .7 * (1 - t), y - R + math.sin(t * 6 * math.pi) * R * (1 - t)) for t in [k / 40 for k in range(41)]]
        chain(cv, pts, lw(cv, h * .012, .5), scale(c, .7))
        return
    # rule: a haystack = a tall BEEHIVE-shaped mound of golden straw (wide base, sides curving in to a rounded peak,
    # a stack pole poking out of the top), streaked with vertical straw texture and ragged strands at the outline -
    # a low half-dome with a flat front read as a loaf or a taco
    def prof(t):          # t = 0 base .. 1 top -> half width
        return w * .5 * (1 - t ** 2.2) ** .55 * (1 - .12 * t)
    n = 24
    left = [(x - prof(k / n), y - h * .92 * k / n) for k in range(n + 1)]
    right = [(x + prof(k / n), y - h * .92 * k / n) for k in range(n, -1, -1)]
    cv.poly([(x - w * .5, y)] + left + right, lambda px, py: L.shade(
        scale(c, .8 + .35 * fbm(px * 1.6 * 128 / cv.h, py * .18 * 128 / cv.h, 7)),
        max(-1.0, min(1.0, (px - x) / max(1.0, prof(min(.99, (y - py) / (h * .92)))))) * .9, -.25, .6))
    # stack pole
    pc = (120, 84, 50)
    cv.capsule(x + w * .01, y - h * .86, x + w * .03, y - h * 1.0, lw(cv, w * .015, .6), pc)
    # darker band at the base where the straw is trampled/shaded
    cv.poly([(x - w * .5, y)] + left[:4] + right[-4:], scale(c, .72), alpha=.5)
    # loose strands sticking out of the outline
    for k in range(30):
        t = rng.uniform(.05, .97)
        sd = rng.choice((-1, 1))
        sx, sy = x + sd * prof(t), y - h * .92 * t
        a = math.atan2(-(t + .1), sd * 1.0) + rng.uniform(-.5, .5)
        L_ = h * rng.uniform(.04, .09)
        cv.capsule(sx, sy, sx + math.cos(a) * L_, sy + math.sin(a) * L_, lw(cv, h * .006, .45), lighter(c, .25) if k % 2 else scale(c, .8))
    for k in range(18):
        sx = x + rng.uniform(-.38, .38) * w
        sy = y - rng.uniform(.06, .75) * h
        cv.capsule(sx, sy, sx + rng.uniform(-.03, .03) * w, sy + h * .07, lw(cv, h * .006, .4), scale(c, .66) if k % 2 else lighter(c, .3))


def draw_wheelbarrow(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    f = -1 if inst.facing == "left" else 1
    P = lambda a, b: (x + f * a * w, y - b * h)
    # rule: wheelbarrow = a deep tray tipped forward over one front wheel, two long handles out the back, two legs
    for d in (0, .03):
        a, b = P(-.12 + d, .45), P(-.5, .75)
        lit_capsule(cv, L, *P(.3, .32), *b, lw(cv, h * .035), (120, 80, 45))
    lit_capsule(cv, L, *P(-.15, .42), *P(-.2, 0), lw(cv, h * .035), IRON)
    cv.poly([P(-.32, .9), P(.4, .82), P(.22, .42), P(-.18, .42)], L.shade(c, f * .2, 0, 1))
    cv.poly([P(-.32, .9), P(.4, .82), P(.36, .76), P(-.28, .82)], L.shade(scale(c, .55), 0, -1, .5))
    cv.capsule(*P(-.32, .9), *P(.4, .82), lw(cv, h * .03), lighter(c, .2))
    wx, wy = P(.3, .2)
    lit_ellipse(cv, L, wx, wy, h * .2, h * .2, (40, 40, 44))
    lit_ellipse(cv, L, wx, wy, h * .09, h * .09, (180, 180, 186))
    cv.capsule(*P(.22, .42), wx, wy, lw(cv, h * .03), IRON)


def draw_beehive(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    u = U(cv)
    # rule: a beehive = a domed straw skep of stacked coils, a dark arched entrance at the base, bees buzzing around
    n = 6
    for k in range(n):
        t0 = k / n
        yb = y - h * .85 * t0
        rw = w * .45 * math.cos(t0 * math.pi / 2 * .92) ** .6
        lit_capsule(cv, L, x - rw, yb - h * .07, x + rw, yb - h * .07, h * .075, c if k % 2 == 0 else scale(c, .9))
    lit_ellipse(cv, L, x, y - h * .9, w * .12, h * .08, c)
    cv.poly([(x - w * .1, y)] + arc_pts(x, y - h * .06, w * .1, h * .1, math.pi, 2 * math.pi, 8)[1:] + [(x + w * .1, y)], (45, 30, 20))
    if not night(ctx):
        rng = __import__("random").Random(inst.k + 5)
        for k in range(3):
            bx, by = x + rng.uniform(-.7, .7) * w, y - rng.uniform(.5, 1.0) * h
            r = max(u * .9, h * .035)
            cv.ellipse(bx, by, r * 1.4, r, (246, 196, 40))
            cv.capsule(bx - r * .3, by - r, bx - r * .3, by + r, max(u * .4, r * .3), BLACK)
            cv.ellipse(bx, by - r * 1.3, r * .9, r * .6, WING, alpha=.8)


def draw_bird_nest(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    egg = (150, 205, 220)
    rng = __import__("random").Random(inst.k * 7 + 1)
    rim_y = y - h * .62
    # rule: bird nest = a shallow bowl of crisscrossing twigs, three pale blue eggs peeking over the rim
    cv.poly([(x - w * .48, rim_y)] + arc_pts(x, rim_y, w * .48, h * .6, 0, math.pi, 12)[::-1] + [(x + w * .48, rim_y)],
            lambda px, py: L.shade(c, (px - x) / w, .4, .8))
    cv.ellipse(x, rim_y, w * .42, h * .2, scale(c, .45))
    nch = getattr(inst, "chicks_in", 0)
    if nch:
        # (night characters 3, nestfeed): fluffy chicks, heads up, orange beaks wide open, a worm held over them
        fl = (236, 214, 120)
        sd = getattr(inst, "feed_side", 1)
        for k in range(nch):
            ex = x + (k - (nch - 1) / 2) * w * .2
            ey = rim_y - h * (.25 + .12 * ((k + 1) % 2))
            lit_ellipse(cv, L, ex, ey + h * .12, w * .11, h * .22, scale(fl, .92))
            lit_ellipse(cv, L, ex, ey - h * .1, w * .1, h * .17, fl)
            cv.poly([(ex - w * .045, ey - h * .2), (ex + w * .045, ey - h * .2), (ex + w * .025, ey - h * .46)], (240, 130, 40))
            cv.poly([(ex - w * .04, ey - h * .2), (ex + w * .03, ey - h * .2), (ex - w * .035, ey - h * .4)], (205, 55, 40))
            cv.ellipse(ex + w * .04, ey - h * .1, max(.6, w * .012), max(.6, h * .035), (20, 16, 16))
        wx = x + sd * w * .3
        cv.capsule(wx, rim_y - h * 1.0, wx - sd * w * .06, rim_y - h * .7, lw(cv, h * .03, .5), (210, 110, 120))
    for k in range(3 if not nch else 0):
        ex = x + (k - 1) * w * .17
        lit_ellipse(cv, L, ex, rim_y - h * .1, w * .1, h * .2, egg)
        cv.ellipse(ex + w * .02, rim_y - h * .18, w * .02, h * .03, (220, 240, 245), alpha=.7)
    cv.ellipse(x, rim_y + h * .02, w * .48, h * .12, scale(c, .9))
    for k in range(26):
        a0 = rng.uniform(.05, math.pi - .05)
        sx, sy = x + math.cos(a0) * w * .48 * rng.uniform(.5, 1), rim_y + math.sin(a0) * h * .55 * rng.uniform(.1, 1)
        ang = rng.uniform(-.5, .5)
        ln = w * rng.uniform(.12, .25)
        cv.capsule(sx - math.cos(ang) * ln / 2, sy - math.sin(ang) * ln / 2, sx + math.cos(ang) * ln / 2, sy + math.sin(ang) * ln / 2,
                   lw(cv, h * .025, .45), lighter(c, .25) if k % 2 else scale(c, .65))


def draw_watering_can(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    f = -1 if inst.facing == "left" else 1
    P = lambda a, b: (x + f * a * w, y - b * h)
    bx0, bx1 = x - w * .32, x + w * .12
    if f < 0:
        bx0, bx1 = x - w * .12, x + w * .32
    # rule: watering can = squat drum body, a long thin spout rising forward to a flared sprinkler rose, an arched top handle
    lit_capsule(cv, L, *P(.08, .3), *P(.42, .78), lw(cv, h * .05), c)
    rx, ry = P(.45, .82)
    cv.poly([P(.4, .78), P(.5, .96), P(.56, .86), P(.46, .72)], L.shade(scale(c, .9), f * .5, -.4, .8))
    cv.poly(quad(bx0, y - h * .62, bx1, y), cyl_shade(L, c, (bx0 + bx1) / 2, (bx1 - bx0) / 2))
    cv.ellipse((bx0 + bx1) / 2, y - h * .62, (bx1 - bx0) / 2, h * .06, L.shade(scale(c, .8), 0, -1, .5))
    for d in (.0, .025):
        pts = arc_pts(*P(-.1, .62), w * .2, h * .3, math.pi, 2 * math.pi, 10)
        chain(cv, pts, lw(cv, h * .04), scale(c, .85), L)
    cv.poly(quad(bx0, y - h * .1, bx1, y - h * .06), L.shade(scale(c, .75), 0, 0, 1))
    if (getattr(inst, "attrs", None) or {}).get("pour"):
        # rule (night characters 2, watering): a can in use sprinkles - fans of drops arc out of the rose and fall
        # to the plant below it
        drop = (150, 205, 240)
        fall = h * (2.6 if getattr(inst, "held_by", None) is not None else .8)
        # continuous thin streams (single drops were merged away as specks by the pixel clean-up)
        to = getattr(inst, "pour_to", None)
        for i in range(4):
            vx = (.22 + .12 * i) * w
            prev = None
            for j in range(0, 9):
                t = j / 8
                X = rx + f * vx * t
                Y = ry + fall * t * t + h * .04
                if to is not None:   # aimed: a ballistic arc from the rose onto the plant (spread across its top)
                    ex, ey = to[0] + (i - 1.5) * to[2] * .18, to[1]
                    X = rx + (ex - rx) * t
                    Y = ry + (ey - ry) * t * t - h * .25 * t * (1 - t)
                if prev is not None:
                    cv.capsule(prev[0], prev[1], X, Y, lw(cv, h * .03, .6), drop)
                prev = (X, Y)


# ================================================================ beach and camp
def draw_sandcastle(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    u = U(cv)
    grain = lambda base: (lambda px, py: L.shade(scale(base, .9 + .18 * noise(px * .6 * 128 / cv.h, py * .6 * 128 / cv.h, 5)),
                                                   0, 0, 1))

    def tower(cx, top, bot, rw):
        cv.poly(quad(cx - rw, top, cx + rw, bot), lambda px, py: L.shade(scale(c, .9 + .15 * noise(px * .7 * 128 / cv.h, py * .7 * 128 / cv.h, 5)),
                                                                           (px - cx) / rw * .8, 0, .7))
        m = rw * 2 / 5
        for k in range(3):   # rule: blocky crenellations on every tower top make a mound a castle
            mx = cx - rw + k * 2 * m
            cv.poly(quad(mx, top - h * .07, mx + m, top + 1), L.shade(c, (mx - cx) / rw * .6, -.2, .8))
        cv.ellipse(cx, top + (bot - top) * .35, rw * .25, (bot - top) * .1, scale(c, .45))
    wall_t = y - h * .4
    cv.poly(quad(x - w * .46, wall_t, x + w * .46, y), grain(scale(c, .95)))
    for k in range(6):
        mx = x - w * .46 + k * w * .92 / 5.5
        cv.poly(quad(mx, wall_t - h * .05, mx + w * .07, wall_t + 1), L.shade(scale(c, .95), 0, -.2, .9))
    tower(x - w * .34, y - h * .62, y, w * .12)
    tower(x + w * .34, y - h * .62, y, w * .12)
    tower(x, y - h * .85, y - h * .1, w * .15)
    cv.poly([(x - w * .07, y), (x - w * .07, y - h * .14)] + arc_pts(x, y - h * .14, w * .07, h * .07, math.pi, 2 * math.pi, 6)[1:] + [(x + w * .07, y)],
            scale(c, .45))
    cv.capsule(x, y - h * .92, x, y - h * 1.1 + h * .1, lw(cv, h * .012, .5), (90, 70, 50))
    cv.poly([(x, y - h), (x + w * .14, y - h * .96), (x, y - h * .91)], (220, 50, 50))


def draw_beach_chair(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    f = -1 if inst.facing == "left" else 1
    P = lambda a, b: (x + f * a * w, y - b * h)
    wood = (190, 140, 85)
    t = lw(cv, h * .03)
    # rule: deckchair = a scissor wooden frame with a striped cloth sling sagging between the top rail and the seat
    lit_capsule(cv, L, *P(-.4, 1.0), *P(.35, 0), t, wood)          # back rail down to front foot
    lit_capsule(cv, L, *P(-.42, 0), *P(.38, .5), t, scale(wood, .85))  # rear leg up to arm
    lit_capsule(cv, L, *P(.2, .5), *P(.46, .5), t, wood)

    def stripes(px, py):
        a, b = (px - x) * f / w, (y - py) / h
        k = int((a * .8 + b * .55) / .09) % 2
        return L.shade(c if k == 0 else (250, 248, 240), 0, -.2, .9)
    cv.poly([P(-.4, .97), P(-.27, .99), P(.28, .34), P(.2, .24), P(.04, .25)], stripes)
    lit_capsule(cv, L, *P(.04, .25), *P(.28, .34), t * .8, wood)


def draw_hammock(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    post = (130, 90, 55)
    t = lw(cv, w * .022)
    x0, x1 = x - w * .46, x + w * .46
    top = y - h * .9
    for px_ in (x0, x1):
        lit_capsule(cv, L, px_, y, px_, y - h, t, post)
    a0, a1 = x - w * .3, x + w * .3
    sag = y - h * .32
    hang = y - h * .62
    rope = (225, 215, 190)
    # rule: hammock = a cloth sling sagging in a deep curve between two posts, held by fanned ropes at each end
    for k in range(3):
        cv.capsule(x0, top, a0, hang - h * .05 + k * h * .05, lw(cv, h * .008, .45), rope)
        cv.capsule(x1, top, a1, hang - h * .05 + k * h * .05, lw(cv, h * .008, .45), rope)

    def stripes(px, py):
        k = int((px - x) / max(U(cv) * 2.5, w * .05)) % 2
        return L.shade(c if k else lighter(c, .5), 0, .2, .9)
    top_edge = [(a0 + (a1 - a0) * i / 12, hang + (sag - hang) * .55 * math.sin(math.pi * i / 12)) for i in range(13)]
    bot_edge = [(a0 + (a1 - a0) * i / 12, hang + h * .03 + (sag - hang + h * .04) * math.sin(math.pi * i / 12)) for i in range(13)]
    cv.poly(top_edge + bot_edge[::-1], stripes)
    chain(cv, top_edge, lw(cv, h * .012, .5), scale(c, .6))


def draw_sleeping_bag(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    f = -1 if inst.facing == "left" else 1
    # rule: a sleeping bag = a MUMMY-shaped padded bag lying FLAT on the ground, seen from above at an angle: a low
    # puffy top face (wide rounded hood end with a dark face opening and a pillow, tapering to a narrow rounded
    # foot), quilted baffles running ACROSS it, a thin side wall below, and the zip corner folded open to show the
    # lining. A straight-sided box read as a couch, a tall round tube as a pipe
    lining = (236, 226, 196) if inst.color not in ("white", "beige", "yellow") else (70, 90, 150)
    th = h * .16                                  # side wall thickness
    cy = y - th - h * .36
    head, foot = x + f * w * .45, x - f * w * .48
    half = lambda t: h * (.4 - .2 * t ** 1.3)    # half-depth of the top face, t = 0 head .. 1 foot
    n = 24
    ts = [k / n for k in range(n + 1)]
    X = lambda t: head + (foot - head) * t
    # rounded ends: cap the outline with half ellipses
    top = [(X(t), cy - half(t)) for t in ts]
    bot = [(X(t), cy + half(t)) for t in ts]
    hc = [(head + f * h * .12 * math.sin(a), cy - half(0) * math.cos(a)) for a in [k * math.pi / 10 for k in range(11)]]
    fc = [(foot - f * h * .12 * math.sin(a), cy + half(1) * math.cos(a)) for a in [k * math.pi / 10 for k in range(11)]]
    outline_pts = hc[::-1][:-1] + top + fc[1:-1] + bot[::-1]
    cv.ellipse(x, y - th * .3, w * .52, h * .16, (0, 0, 0), alpha=.2)
    cv.poly([(px, py + th) for px, py in outline_pts], L.shade(darker(c, .7), 0, .7, .5))      # side wall
    cv.poly(outline_pts, lambda px, py: L.shade(c, 0, (py - cy) / (h * .6), .8))
    # baffles: puffy bands across the bag
    nb = 8
    for k in range(nb):
        t0, t1 = .2 + .8 * k / nb, .2 + .8 * (k + 1) / nb
        tm = (t0 + t1) / 2
        lit_ellipse(cv, L, X(tm), cy, abs(X(t1) - X(t0)) * .52, half(tm) * .95, c)
        sx = X(t0)
        pts = [(sx + f * h * .05 * math.sin(math.pi * u), cy - half(t0) + 2 * half(t0) * u) for u in [k2 / 6 for k2 in range(7)]]
        chain(cv, pts, lw(cv, h * .014, .45), darker(c, .6))
    # hood: raised rounded end, dark face opening facing up, a white pillow tucked in it
    hx = X(.08)
    lit_ellipse(cv, L, hx, cy, h * .3, half(0) * 1.02, lighter(c, .08))
    cv.ellipse(hx + f * h * .04, cy - h * .02, h * .16, half(0) * .6, (34, 32, 40))
    lit_ellipse(cv, L, hx + f * h * .07, cy - h * .02, h * .1, half(0) * .42, (238, 238, 242))
    # zip along the near edge with the folded-open corner showing the lining
    za, zb = .2, .85
    chain(cv, [(X(t), cy + half(t) * .82) for t in [za + (zb - za) * k / 8 for k in range(9)]], lw(cv, h * .016, .45), (225, 225, 230))
    cv.poly([(X(.2), cy + half(.2) * .85), (X(.36), cy + half(.36) * .85), (X(.24), cy - half(.24) * .1)], L.shade(lining, 0, -.6, .8))
    cv.ellipse(X(zb), cy + half(zb) * .82, lw(cv, h * .03), lw(cv, h * .03), (200, 200, 206))


# ================================================================ props
def draw_anchor(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    t = lw(cv, w * .07)
    # rule: anchor = a ring on top, a cross bar (stock), a straight shank and a wide curved arm ending in two flukes
    ring(cv, x, y - h * .9, w * .1, h * .07, t * .7, c, L=L)
    lit_capsule(cv, L, x, y - h * .82, x, y - h * .1, t, c)
    lit_capsule(cv, L, x - w * .26, y - h * .72, x + w * .26, y - h * .72, t * .9, c)
    for d in (-1, 1):
        lit_ellipse(cv, L, x + d * w * .27, y - h * .72, t * 1.1, t * 1.1, c)
    pts = arc_pts(x, y - h * .42, w * .4, h * .36, math.pi * .05, math.pi * .95, 12)
    chain(cv, pts, t * .9, c, L)
    for d, (px_, py_) in ((1, pts[0]), (-1, pts[-1])):
        cv.poly([(px_ - d * w * .02, py_ + h * .06), (px_ + d * w * .1, py_ - h * .14), (px_ + d * w * .1, py_ + h * .04)], L.shade(c, d * .4, -.4, .8))


def draw_cannon(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    f = -1 if inst.facing == "left" else 1
    P = lambda a, b: (x + f * a * w, y - b * h)
    wood = (130, 86, 48)
    # rule: cannon = a long dark barrel tilted up, thick at the back with a ball knob, a flared muzzle,
    # resting on a wooden carriage with one big spoked wheel
    cv.poly([P(-.42, .05), P(.12, .05), P(.18, .45), P(-.3, .45)], L.shade(wood, 0, 0, 1))
    a, b = P(-.38, .45), P(.42, .78)
    lit_capsule(cv, L, *a, *b, h * .17, c)
    lit_capsule(cv, L, *P(.12, .66), *b, h * .13, c)
    mx, my = P(.43, .79)
    lit_ellipse(cv, L, mx, my, h * .06, h * .17, lighter(c, .15), rot=-f * .4)
    cv.ellipse(mx + f * w * .01, my, h * .035, h * .1, (20, 18, 20), rot=-f * .4)
    lit_ellipse(cv, L, *P(-.47, .42), h * .09, h * .09, c)
    for k in (-.1, .15):
        bx, by = P(k, .55 + k * .4)
        cv.capsule(bx - f * h * .01, by - h * .17, bx + f * h * .03, by + h * .17, lw(cv, h * .03), lighter(c, .2))
    wx, wy = P(-.05, .3)
    R = h * .3
    ring(cv, wx, wy, R, R, lw(cv, h * .05), scale(wood, .8), L=L)
    for k in range(6):
        an = k * math.pi / 3
        cv.capsule(wx, wy, wx + math.cos(an) * R, wy + math.sin(an) * R, lw(cv, h * .025), wood)
    lit_ellipse(cv, L, wx, wy, R * .2, R * .2, IRON)


def draw_skull(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    hole = (34, 28, 30)
    # rule: skull = a round cranium over a narrower jaw, two big dark eye sockets, a triangular nose hole, a row of teeth
    lit_ellipse(cv, L, x, y - h * .58, w * .48, h * .42, c)
    cv.poly(rrect(x - w * .3, y - h * .4, x + w * .3, y, h * .1), L.shade(c, 0, .3, .9))
    for d in (-1, 1):
        cv.ellipse(x + d * w * .2, y - h * .5, w * .15, h * .13, hole)
    cv.poly([(x, y - h * .38), (x - w * .06, y - h * .26), (x + w * .06, y - h * .26)], hole)
    cv.poly(quad(x - w * .24, y - h * .19, x + w * .24, y - h * .06), scale(c, .55))
    for k in range(5):
        tx = x - w * .2 + k * w * .1
        cv.poly(rrect(tx - w * .04, y - h * .19, tx + w * .04, y - h * .07, w * .01), lighter(c, .2))
    for d in (-1, 1):   # cheekbones shade
        cv.ellipse(x + d * w * .38, y - h * .38, w * .08, h * .06, scale(c, .8), alpha=.5)


def draw_feather(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    f = -1 if inst.facing == "left" else 1
    # rule: feather = a long curved quill with a soft vane on both sides, tapering to a point, with one notch split
    base, tip = (x - f * w * .32, y - h * .02), (x + f * w * .3, y - h * .98)
    n = 14
    spine = []
    for k in range(n + 1):
        t = k / n
        bx = base[0] + (tip[0] - base[0]) * t + f * math.sin(t * math.pi) * w * .14
        by = base[1] + (tip[1] - base[1]) * t
        spine.append((bx, by))
    left, right = [], []
    for k, (sx, sy) in enumerate(spine):
        t = k / n
        wd = w * .3 * math.sin(min(1, (t - .12) / .88) * math.pi) ** .7 if t > .12 else 0
        if k == 7:
            wd *= .5   # the split
        dx, dy = (tip[1] - base[1]), -(tip[0] - base[0])
        ln = math.hypot(dx, dy) or 1
        dx, dy = dx / ln, dy / ln
        left.append((sx + dx * wd, sy + dy * wd))
        right.append((sx - dx * wd * .8, sy - dy * wd * .8))
    cv.poly(left + right[::-1], lambda px, py: L.shade(c, (px - x) / w, 0, .9))
    cv.poly(left + spine[::-1], L.shade(lighter(c, .18), 0, 0, 1))
    for k in range(2, n - 1, 2):
        sx, sy = spine[k]
        cv.capsule(sx, sy, left[k + 1][0], left[k + 1][1], lw(cv, w * .01, .4), scale(c, .8), alpha=.6)
    chain(cv, spine, lw(cv, w * .02, .55), lighter(c, .5))


def draw_leaf(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    word = getattr(inst, "word", "") or ""
    cx, cy = x, y - h * .55
    vein = scale(c, .62)
    stem = (y - h * .02)
    if word in ("maple leaf", "autumn leaf", "fall leaf", "maple"):
        # rule: a maple leaf = 5 pointed lobes (big top, two sides, two small bottom) with veins radiating from the stem
        half = [(0, 1), (.14, .68), (.3, .78), (.25, .38), (.46, .58), (.54, .44), (.84, .52), (.72, .26), (.94, .16),
                (.52, -.1), (.58, -.3), (.06, -.2)]
        outline = half + [(-a, b) for a, b in reversed(half)]
        oy = cy + h * .08
        S = lambda a, b: (cx + a * w * .5, oy - b * h * .5)
        cv.poly([S(a, b) for a, b in outline],
                lambda px, py: L.shade(mix(c, (245, 200, 60), .25 * max(0, (oy - py) / h)), (px - cx) / w, -.2, .9))
        for tip in ((0, .95), (.8, .5), (-.8, .5), (.54, -.27), (-.54, -.27)):
            cv.capsule(*S(0, -.12), *S(tip[0] * .85, tip[1] * .85), lw(cv, w * .012, .5), vein)
        stem = y - h * .02
        cv.capsule(*S(0, -.12), cx + w * .03, stem, lw(cv, w * .02), vein)
        return
    # rule: a plain leaf = a pointed oval tilted on a stem, with a midrib and paired side veins
    ang = -1.1
    tip = (cx + math.cos(ang) * w * .45, cy + math.sin(ang) * h * .5)
    tail = (cx - math.cos(ang) * w * .3, cy - math.sin(ang) * h * .3)
    ln = math.hypot(tip[0] - tail[0], tip[1] - tail[1])
    rot = math.atan2(tip[1] - tail[1], tip[0] - tail[0])
    pts = []
    for k in range(25):
        t = k / 24 * 2 * math.pi
        u_ = math.cos(t)
        v_ = math.sin(t) * .38 * (1 - .35 * u_) * (1 - max(0, u_) ** 6 * .0)
        pts.append(((u_ * .5 + .5), v_))
    world = [(tail[0] + (a * math.cos(rot) - b * math.sin(rot)) * ln, tail[1] + (a * math.sin(rot) + b * math.cos(rot)) * ln) for a, b in pts]
    cv.poly(world, lambda px, py: L.shade(c, (px - cx) / w * 1.2, (py - cy) / h * .6, .85))
    cv.capsule(tail[0], tail[1], tip[0], tip[1], lw(cv, w * .015, .5), vein)
    for k in range(1, 5):
        t = k / 5.5
        mx, my = tail[0] + (tip[0] - tail[0]) * t, tail[1] + (tip[1] - tail[1]) * t
        for s_ in (-1, 1):
            a2 = rot + s_ * .8
            cv.capsule(mx, my, mx + math.cos(a2) * ln * .18 * (1 - t * .5), my + math.sin(a2) * ln * .18 * (1 - t * .5),
                       lw(cv, w * .01, .4), vein)
    cv.capsule(tail[0], tail[1], tail[0] - w * .06, stem, lw(cv, w * .02), vein)


def draw_acorn(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    cap = (130, 92, 56)
    # rule: acorn = a glossy egg-shaped nut with a pointed tip below a rough textured cap and a little stem
    lit_ellipse(cv, L, x, y - h * .36, w * .4, h * .35, c)
    cv.poly([(x - w * .14, y - h * .1), (x + w * .14, y - h * .1), (x, y + h * .0)], L.shade(c, 0, .5, .8))
    cv.ellipse(x - w * .14, y - h * .42, w * .08, h * .12, (255, 255, 255), alpha=.35)

    def rough(px, py):
        return L.shade(scale(cap, .8 + .4 * ((int(px / max(1, U(cv))) + int(py / max(1, U(cv)))) % 2) * .5), (px - x) / w, -.4, .8)
    cv.poly([(x - w * .48, y - h * .62)] + arc_pts(x, y - h * .62, w * .48, h * .26, math.pi, 2 * math.pi, 12)[1:] + [(x + w * .48, y - h * .62),
             (x + w * .42, y - h * .55), (x - w * .42, y - h * .55)], rough)
    lit_capsule(cv, L, x, y - h * .86, x + w * .06, y - h, lw(cv, w * .06), (110, 76, 44))


def draw_pinecone(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    # rule: pinecone = an upright egg shape covered in overlapping pointed scales in staggered rows, darker gaps between
    cv.ellipse(x, y - h * .5, w * .44, h * .48, scale(c, .45))
    rows = 7
    for r in range(rows):
        t = r / (rows - 1)
        ry = y - h * (.1 + .8 * t)
        half = w * .44 * math.sqrt(max(0.0, 1 - ((ry - (y - h * .5)) / (h * .48)) ** 2))
        n = max(2, int(half / (w * .12)) + 1)
        for k in range(n):
            sx = x - half + (k + .5 + (r % 2) * .5) * 2 * half / (n + .5)
            sw_ = half / n
            cv.poly([(sx - sw_, ry - h * .03), (sx + sw_, ry - h * .03), (sx, ry + h * .08)],
                    L.shade(c if (k + r) % 2 else lighter(c, .12), (sx - x) / w * 1.4, -.2, .9))
            if sum(c) > 560:   # rule: a pale cone gets thin dark scale edges so the scale pattern survives
                ed = lw(cv, h * .008, .45)
                cv.capsule(sx - sw_, ry - h * .03, sx, ry + h * .08, ed, (70, 55, 45))
                cv.capsule(sx + sw_, ry - h * .03, sx, ry + h * .08, ed, (70, 55, 45))
    lit_capsule(cv, L, x, y - h * .95, x, y - h, lw(cv, w * .05), scale(c, .7))


def draw_envelope(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    x0, x1, y0, y1 = x - w * .48, x + w * .48, y - h * .96, y
    # rule: envelope = a flat rectangle with the V of the closed flap and the two lower fold lines, a red wax seal
    cv.poly(quad(x0, y0, x1, y1), L.shade(c, 0, 0, 1))
    cv.poly([(x0, y1), (x, y0 + h * .55), (x1, y1)], L.shade(scale(c, .9), 0, .3, .9))
    cv.poly([(x0, y0), (x1, y0), (x, y0 + h * .58)], L.shade(lighter(c, .1), 0, -.3, .95))
    chain(cv, [(x0, y0), (x, y0 + h * .58), (x1, y0)], lw(cv, h * .015, .5), scale(c, .7))
    chain(cv, [(x0, y1), (x, y0 + h * .55), (x1, y1)], lw(cv, h * .012, .45), scale(c, .78))
    cv.ellipse(x, y0 + h * .55, w * .07, w * .07, L.shade((190, 30, 40), 0, 0, 1))


def draw_flag(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    f = -1 if inst.facing == "left" else 1
    px_ = x - f * w * .42
    # rule: a flag = a tall thin pole with a gold knob and a rectangle of cloth waving out from its top
    lit_capsule(cv, L, px_, y, px_, y - h * .97, lw(cv, w * .03), (200, 200, 205))
    cv.ellipse(px_, y - h * .98, lw(cv, w * .045), lw(cv, w * .045), L.shade((230, 190, 60), 0, -.5, .8))
    ft, fb = y - h * .94, y - h * .58
    n = 12
    top, bot = [], []
    for k in range(n + 1):
        t = k / n
        fx = px_ + f * t * w * .8
        wv = math.sin(t * math.pi * 2.0) * h * .035 * t
        top.append((fx, ft + wv))
        bot.append((fx, fb + wv - t * h * .03))

    def shade_fn(px, py):
        t = abs(px - px_) / (w * .8)
        return L.shade(c, 0, -math.cos(t * math.pi * 2.0) * .2 * f, .9)
    cv.poly(top + bot[::-1], shade_fn)


def draw_shopping_cart(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    f = -1 if inst.facing == "left" else 1
    P = lambda a, b: (x + f * a * w, y - b * h)
    t = lw(cv, h * .022, .55)
    # rule: shopping cart = a wire basket (grid of thin bars) tapering toward the front, a push handle up at the back,
    # a lower tray and four small wheels
    bk = [P(-.36, .88), P(.46, .88), P(.36, .4), P(-.3, .4)]
    cv.poly(bk, c, alpha=.25)
    for k in range(7):
        t1 = k / 6
        a, b = P(-.36 + .82 * t1, .88), P(-.3 + .66 * t1, .4)
        cv.capsule(*a, *b, t * .8, c)
    for k in range(4):
        t1 = k / 3
        a = P(-.36 + .06 * t1, .88 - .48 * t1)
        b = P(.46 - .1 * t1, .88 - .48 * t1)
        cv.capsule(*a, *b, t * .8, c)
    chain(cv, bk + [bk[0]], t * 1.1, c)
    cv.capsule(*P(-.36, .88), *P(-.48, 1.0), t, c)
    lit_capsule(cv, L, *P(-.5, 1.0), *P(-.44, 1.0), t * 1.8, (220, 60, 50) if inst.color not in ("red",) else (40, 40, 46))
    for a in (-.3, .3):
        cv.capsule(*P(a, .4), *P(a * .95, .08), t, c)
    cv.capsule(*P(-.32, .15), *P(.34, .15), t, c)
    for a in (-.28, .3):
        lit_ellipse(cv, L, *P(a, .06), h * .06, h * .06, (40, 40, 44))


def draw_vending_machine(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    u = U(cv)
    x0, x1, top = x - w * .45, x + w * .4, y - h
    # rule: vending machine = a tall box with a big glass window full of rows of colourful items on the left,
    # a narrow button panel on the right and a dark pickup slot at the bottom
    lit_box(cv, L, x0, top + h * .03, x1, y, w * .12, c, side=1)
    gx0, gx1, gy0, gy1 = x0 + w * .06, x1 - w * .26, top + h * .1, y - h * .3
    cv.poly(quad(gx0, gy0, gx1, gy1), (215, 232, 240) if not night(ctx) else (240, 245, 220))
    cols = [(230, 60, 50), (60, 120, 220), (250, 200, 50), (80, 180, 90), (240, 140, 40)]
    nr = 5
    for r in range(nr):
        ry0 = gy0 + (gy1 - gy0) * (r + .25) / nr
        ry1 = gy0 + (gy1 - gy0) * (r + .85) / nr
        for k in range(3):
            ix0 = gx0 + (gx1 - gx0) * (k + .18) / 3
            ix1 = gx0 + (gx1 - gx0) * (k + .82) / 3
            cv.poly(rrect(ix0, ry0, ix1, ry1, (ix1 - ix0) * .2), L.shade(cols[(r * 3 + k + r) % 5], 0, 0, 1))
        cv.capsule(gx0, ry1 + (gy1 - gy0) * .06, gx1, ry1 + (gy1 - gy0) * .06, lw(cv, h * .006, .45), (150, 155, 165))
    cv.poly(quad(gx0, gy0, gx1, gy1), (255, 255, 255), alpha=.12)
    px0, px1 = x1 - w * .2, x1 - w * .05
    cv.poly(quad(px0, gy0, px1, gy0 + h * .3), L.shade(scale(c, .7), 0, 0, 1))
    for k in range(4):
        cv.ellipse((px0 + px1) / 2, gy0 + h * (.05 + k * .06), max(u * .6, w * .03), max(u * .6, w * .03), (230, 230, 235))
    cv.poly(quad(gx0 + w * .05, y - h * .2, gx1 - w * .05, y - h * .1), (30, 30, 34))
    if night(ctx):
        glow(cv, (gx0 + gx1) / 2, (gy0 + gy1) / 2, h * .5, (230, 245, 255), 1.2)


def draw_traffic_cone(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    # rule: traffic cone = an orange cone with two white reflective bands on a wide dark square base
    cv.poly([(x - w * .5, y), (x + w * .5, y), (x + w * .42, y - h * .1), (x - w * .42, y - h * .1)], L.shade((40, 40, 44), 0, -.6, .8))
    rb, rt = w * .36, w * .07
    top, bot = y - h, y - h * .1
    cone = [(x - rt, top), (x + rt, top), (x + rb, bot), (x - rb, bot)]
    cv.poly(cone, cyl_shade(L, c, x, rb))
    for t0, t1 in ((.3, .45), (.62, .74)):
        ya, yb_ = top + (bot - top) * t0, top + (bot - top) * t1
        ra, rb_ = rt + (rb - rt) * t0, rt + (rb - rt) * t1
        cv.poly([(x - ra, ya), (x + ra, ya), (x + rb_, yb_), (x - rb_, yb_)], cyl_shade(L, (246, 246, 246), x, rb))
    cv.ellipse(x, top, rt, h * .015, L.shade(c, 0, -1, .5))


def draw_wind_turbine(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = hazed(ctx, inst, color_of(inst))
    hub = (x, y - h * .7)
    R = h * .3
    # rule: wind turbine = a tall thin tapering white tower, a nacelle pod, three long slender blades 120 degrees apart
    cv.poly([(x - w * .045, y), (x + w * .045, y), (x + w * .02, hub[1]), (x - w * .02, hub[1])], cyl_shade(L, c, x, w * .045))
    ang0 = -math.pi / 2 + .3 + inst.k * .7
    for k in range(3):
        a = ang0 + k * 2 * math.pi / 3
        ex, ey = hub[0] + math.cos(a) * R, hub[1] + math.sin(a) * R
        nx, ny = -math.sin(a), math.cos(a)
        bw = R * .1
        cv.poly([(hub[0] + nx * bw * .5, hub[1] + ny * bw * .5), (hub[0] + math.cos(a) * R * .25 + nx * bw, hub[1] + math.sin(a) * R * .25 + ny * bw),
                 (ex, ey), (hub[0] - nx * bw * .4, hub[1] - ny * bw * .4)], L.shade(c, nx * .3, ny * .3, .9))
    cv.poly(rrect(hub[0] - w * .1, hub[1] - h * .025, hub[0] + w * .06, hub[1] + h * .025, h * .02), L.shade(c, 0, -.3, .9))
    lit_ellipse(cv, L, hub[0], hub[1], h * .022, h * .022, lighter(c, .2))
    if night(ctx):
        cv.ellipse(hub[0], hub[1] - h * .03, max(U(cv) * .7, h * .01), max(U(cv) * .7, h * .01), (255, 60, 50))


def draw_treehouse(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    hz = lambda col: hazed(ctx, inst, col)
    bark = hz((110, 76, 48))
    leaf = hz((70, 140, 60))
    # trunk + branches
    cv.poly([(x - w * .1, y), (x + w * .1, y), (x + w * .06, y - h * .7), (x - w * .06, y - h * .7)], cyl_shade(L, bark, x, w * .1))
    for d in (-1, 1):
        lit_capsule(cv, L, x, y - h * .5, x + d * w * .3, y - h * .62, lw(cv, w * .03), bark)
    # rule: canopy behind and above, the hut in front of it: a treehouse must show a house sitting IN a tree
    for cx_, cy_, r in ((-.25, .82, .25), (.25, .82, .25), (0, .88, .3), (-.38, .68, .18), (.38, .68, .18)):
        lit_ellipse(cv, L, x + cx_ * w, y - cy_ * h, r * w, r * h * .85, leaf)
    # platform + hut
    py_ = y - h * .45
    cv.poly(quad(x - w * .34, py_, x + w * .34, py_ + h * .04), L.shade(hz((150, 100, 60)), 0, -.3, .9))
    hx0, hx1, ht = x - w * .24, x + w * .24, py_ - h * .24

    def planks(px, py):
        k = int((py - ht) / max(U(cv) * 1.5, h * .035)) % 2
        return L.shade(hz(c if k else scale(c, .88)), 0, 0, 1)
    cv.poly(quad(hx0, ht, hx1, py_), planks)
    roof = scale(c, .72) if inst.color else (170, 60, 50)   # rule: a named colour goes on walls AND roof
    cv.poly([(hx0 - w * .06, ht), (hx1 + w * .06, ht), (x, ht - h * .16)], L.shade(hz(roof), 0, -.5, .8))
    cv.poly(quad(x - w * .06, ht + h * .06, x + w * .06, ht + h * .15), (255, 220, 140) if night(ctx) else hz((60, 45, 35)))
    cv.capsule(x, ht + h * .06, x, ht + h * .15, lw(cv, w * .01, .45), hz(c))
    # ladder down the trunk side
    lx = x + w * .14
    for d in (0, w * .07):
        cv.capsule(lx + d, py_, lx + d + w * .03, y, lw(cv, w * .012, .5), hz((150, 105, 60)))
    for k in range(1, 6):
        ry = py_ + (y - py_) * k / 6
        cv.capsule(lx + w * .005 * k, ry, lx + w * .07 + w * .005 * k, ry, lw(cv, w * .01, .45), hz((150, 105, 60)))


def draw_pirate_ship(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    f = -1 if inst.facing == "left" else 1
    P = lambda a, b: (x + f * a * w, y - b * h)
    sail = (36, 34, 40) if inst.color not in ("black",) else (236, 228, 205)
    wl = .02
    # rule: pirate ship = a tall curved wooden hull with a raised stern castle, a row of gun ports, three masts
    # with square black sails and a black flag with a white skull mark on top
    hull = [P(-.48, .36), P(-.36, .36), P(-.3, .3), P(.38, .3), P(.5, .36), P(.42, .14), P(.3, wl), P(-.38, wl), P(-.46, .14)]
    cv.poly(hull, lambda px, py: L.shade(c, 0, (py - (y - h * .2)) / h * 2, .85))
    cv.poly([P(-.48, .36), P(-.3, .36), P(-.3, .44), P(-.47, .44)], L.shade(scale(c, .9), 0, 0, 1))   # stern castle
    cv.capsule(*P(-.46, .3), *P(.44, .3), lw(cv, h * .012, .5), (230, 190, 70))
    cv.capsule(*P(-.42, .12), *P(.38, .12), lw(cv, h * .01, .5), scale(c, .6))
    for k in range(6):
        gx, gy = P(-.28 + k * .11, .2)
        cv.poly(quad(gx - h * .02, gy - h * .02, gx + h * .02, gy + h * .02), (25, 20, 20))
    lit_capsule(cv, L, *P(.38, .32), *P(.6, .44), lw(cv, h * .012), DARKWOOD)                  # bowsprit
    for mu, mh, sw in ((-.2, .82, .13), (.05, .98, .16), (.28, .78, .12)):
        cv.capsule(*P(mu, .3), *P(mu, mh), lw(cv, h * .014), DARKWOOD)
        for k, (t0, t1, s) in enumerate(((.38, .58, 1.0), (.62, .8, .8))):
            v0, v1 = .3 + (mh - .3) * t0, .3 + (mh - .3) * t1
            ww = sw * s
            # rule: billowing square sails: wider at the bottom, bowed forward
            cv.poly([P(mu - ww * .85, v1), P(mu + ww * .85, v1), P(mu + ww + .02, v0), P(mu, v0 - .02), P(mu - ww + .02, v0)],
                    L.shade(sail, f * .3, 0, .9))
            cv.capsule(*P(mu - ww * .9, v1), *P(mu + ww * .9, v1), lw(cv, h * .008, .45), DARKWOOD)
    fx, fy = P(.05, .98)
    cv.poly([P(.05, .98), P(.05 + .1, .97), P(.05 + .1, .9), P(.05, .91)], (24, 22, 26))
    sx, sy = P(.1, .94)
    cv.ellipse(sx, sy, max(U(cv) * .8, h * .018), max(U(cv) * .8, h * .018), (240, 240, 235))
    if submerged(ctx, inst) or ctx.place in ("water", "beach"):
        ripple(cv, ctx, inst, x, y, w * .5)


# ================================================================ registration
concept("octopus", height=.5, aspect=1.15, row="front", setting="underwater", animal=True, on_top=.9, shadow=False,
        default_color=(226, 92, 76), synonyms=["octopi", "giant octopus"], plurals={"octopus": "octopuses"},
        natural_colors={"red": (220, 70, 62), "purple": (150, 80, 180)})(draw_octopus)
concept("jellyfish", height=.6, aspect=.75, row="front", setting="underwater", animal=True, shadow=False,
        default_color=(236, 140, 200), synonyms=["jelly fish", "medusa jellyfish"],
        plurals={"jellyfish": "jellyfish", "jelly fish": "jelly fish"})(draw_jellyfish)
concept("crab", height=.18, aspect=1.6, row="front", setting="beach", animal=True, on_top=.6,
        default_color=(222, 72, 50), synonyms=["hermit crab", "crabby"], natural_colors={"red": (222, 66, 48)})(draw_crab)
concept("starfish", height=.12, aspect=1.6, row="front", setting="beach", animal=True, on_top=.5,
        default_color=(240, 128, 52), synonyms=["sea star", "star fish"],
        plurals={"starfish": "starfish", "sea star": "sea stars", "star fish": "star fish"})(draw_starfish)
concept("seahorse", height=.3, aspect=.6, row="front", setting="underwater", animal=True, shadow=False,
        default_color=(240, 190, 60), synonyms=["sea horse"])(draw_seahorse)
concept("shark", height=1.6, aspect=2.3, row="mid", setting="underwater", animal=True, shadow=False, on_top=.7,
        default_color=(120, 136, 152), synonyms=["great white shark", "great white", "hammerhead", "tiger shark"],
        natural_colors={"gray": (120, 136, 152), "grey": (120, 136, 152), "blue": (90, 120, 170)})(draw_shark)
concept("seashell", height=.12, aspect=1.15, row="front", setting="beach", on_top=.6,
        default_color=(246, 214, 190), synonyms=["shell", "sea shell", "scallop shell", "conch", "conch shell", "clam shell"],
        natural_colors={"pink": (245, 175, 175), "white": (246, 240, 228)})(draw_seashell)
concept("coral", height=.6, aspect=1.1, row="front", setting="underwater", on_top=.8,
        default_color=(242, 110, 120), synonyms=["coral reef", "reef coral", "branch coral", "brain coral"],
        plurals={"coral": "corals"})(draw_coral)
concept("bee", height=.2, aspect=1.25, row="sky", setting="field", animal=True, flying=True, shadow=False,
        default_color=(246, 196, 40), synonyms=["bumblebee", "bumble bee", "honeybee", "honey bee", "wasp"],
        natural_colors={"yellow": (246, 196, 40)})(draw_bee)
concept("ladybug", height=.1, aspect=1.4, row="front", setting="field", animal=True, on_top=.6,
        default_color=(222, 40, 36), synonyms=["ladybird", "lady bug", "ladybeetle", "lady beetle"],
        natural_colors={"red": (222, 40, 36)})(draw_ladybug)
concept("spider", height=.35, aspect=1.0, row="front", setting="field", animal=True, shadow=False,
        default_color=(36, 32, 36), synonyms=["spider web", "spiderweb", "cobweb", "tarantula", "web"],
        natural_colors={"black": (36, 32, 36)})(draw_spider)
concept("ant", height=.08, aspect=1.7, row="front", setting="field", animal=True,
        default_color=(52, 34, 32), synonyms=["fire ant", "red ant"], implied_colors={"fire ant": "red", "red ant": "red"},
        natural_colors={"red": (190, 60, 40), "black": (40, 32, 34)})(draw_ant)
concept("snail", height=.12, aspect=1.35, row="front", setting="field", animal=True, on_top=.9,
        default_color=(190, 130, 72), synonyms=["slug snail", "garden snail", "escargot"])(draw_snail)
concept("dragonfly", height=.22, aspect=1.4, row="sky", setting="field", animal=True, flying=True, shadow=False,
        default_color=(40, 160, 175), synonyms=["dragon fly", "damselfly"],
        plurals={"dragonfly": "dragonflies", "damselfly": "damselflies"})(draw_dragonfly)
concept("caterpillar", height=.1, aspect=1.8, row="front", setting="field", animal=True, on_top=.8,
        default_color=(120, 190, 60), synonyms=["inchworm", "larva", "silkworm"])(draw_caterpillar)
concept("beetle", height=.1, aspect=1.4, row="front", setting="field", animal=True, on_top=.8,
        default_color=(52, 70, 96), synonyms=["stag beetle", "rhino beetle", "rhinoceros beetle", "scarab", "scarab beetle", "bug", "insect"],
        natural_colors={"black": (40, 40, 48), "green": (40, 130, 80), "blue": (40, 80, 160)})(draw_beetle)
concept("swing", height=2.2, aspect=1.5, row="mid", setting="field", on_top=.22,
        default_color=(210, 64, 52), synonyms=["swing set", "swingset", "playground swing", "tire swing"])(draw_swing)
concept("slide", height=2.0, aspect=1.6, row="mid", setting="field", on_top=.62,
        default_color=(246, 196, 44), synonyms=["playground slide", "kids slide", "water slide"])(draw_slide)
concept("seesaw", height=.9, aspect=2.8, row="front", setting="field", on_top=.6,
        default_color=(220, 70, 60), synonyms=["see saw", "see-saw", "teeter totter", "teeter-totter"])(draw_seesaw)
concept("ferris wheel", height=30.0, aspect=.88, row="back", setting="field",
        default_color=(232, 72, 72), synonyms=["big wheel", "observation wheel", "ferriswheel"])(draw_ferris_wheel)
concept("carousel", height=5.0, aspect=1.1, row="mid", setting="field", on_top=.9,
        default_color=(214, 52, 60), synonyms=["merry-go-round", "merry go round", "roundabout ride", "carrousel"])(draw_carousel)
concept("street lamp", height=4.5, aspect=.28, row="mid", setting="street",
        default_color=(40, 44, 50), synonyms=["lamppost", "lamp post", "streetlight", "street light", "streetlamp",
                                              "lamp pole", "light pole", "gas lamp"])(draw_street_lamp)
concept("mailbox", height=1.2, aspect=.8, row="front", setting="street", on_top=1.0,
        default_color=(70, 86, 120), synonyms=["mail box", "postbox", "post box", "letterbox", "letter box", "pillar box"],
        implied_colors={"pillar box": "red", "postbox": "red", "post box": "red", "letterbox": "red", "letter box": "red"},
        plurals={"mailbox": "mailboxes", "postbox": "postboxes", "letterbox": "letterboxes"})(draw_mailbox)
concept("phone booth", height=2.6, aspect=.48, row="mid", setting="street", on_top=1.0,
        default_color=(206, 32, 36), synonyms=["telephone booth", "phone box", "telephone box", "phonebooth", "call box"],
        natural_colors={"red": (206, 32, 36)})(draw_phone_booth)
concept("scarecrow", height=1.9, aspect=.95, row="mid", setting="field", on_top=1.0,
        default_color=(206, 70, 52), synonyms=["scare crow"])(draw_scarecrow)
concept("haystack", height=2.4, aspect=.95, row="mid", setting="field", on_top=1.0,
        default_color=(226, 184, 84), synonyms=["hay stack", "hay bale", "haybale", "hay", "round bale", "straw bale", "hay pile"],
        natural_colors={"yellow": (232, 196, 80), "golden": (226, 184, 84)})(draw_haystack)
concept("wheelbarrow", height=.75, aspect=1.7, row="front", setting="field", on_top=.85,
        default_color=(50, 130, 70), synonyms=["wheel barrow", "barrow"])(draw_wheelbarrow)
concept("beehive", height=.6, aspect=.95, row="front", setting="field", on_top=1.0,
        default_color=(222, 170, 72), synonyms=["bee hive", "hive", "skep", "honey hive"])(draw_beehive)
concept("bird nest", height=.14, aspect=1.6, row="front", setting="field", on_top=.6,
        default_color=(140, 100, 60), synonyms=["nest", "birds nest", "bird's nest", "nest with eggs"],
        plurals={"bird nest": "bird nests", "nest": "nests"})(draw_bird_nest)
concept("watering can", height=.4, aspect=1.4, row="front", setting="field", on_top=.65,
        default_color=(66, 150, 96), synonyms=["watering pot", "sprinkling can"])(draw_watering_can)
concept("sandcastle", height=.5, aspect=1.3, row="front", setting="beach", on_top=1.0,
        default_color=(218, 182, 116), synonyms=["sand castle"])(draw_sandcastle)
concept("beach chair", height=.9, aspect=.95, row="front", setting="beach", on_top=.35,
        default_color=(40, 120, 200), synonyms=["deckchair", "deck chair", "lounge chair", "sun lounger", "beach lounger", "lawn chair"])(draw_beach_chair)
concept("hammock", height=1.6, aspect=1.9, row="mid", setting="beach", on_top=.5,
        default_color=(226, 90, 60), synonyms=["hamock"])(draw_hammock)
concept("sleeping bag", height=.4, aspect=2.3, row="front", setting="field", on_top=.8,
        default_color=(46, 116, 196), synonyms=["sleepingbag", "bedroll"])(draw_sleeping_bag)
concept("anchor", height=.9, aspect=.85, row="front", setting="beach", on_top=1.0,
        default_color=(70, 74, 84), synonyms=["ship anchor", "boat anchor"])(draw_anchor)
concept("cannon", height=1.1, aspect=1.5, row="front", setting="field", on_top=.8,
        default_color=(52, 52, 58), synonyms=["pirate cannon", "artillery cannon"])(draw_cannon)
concept("skull", height=.22, aspect=.85, row="front", setting="table", on_top=1.0,
        default_color=(236, 228, 206), synonyms=["human skull", "cranium", "skull and bones"])(draw_skull)
concept("feather", height=.3, aspect=.6, row="front", setting="table", on_top=.3,
        default_color=(240, 238, 232), synonyms=["quill", "bird feather", "plume", "peacock feather"])(draw_feather)
concept("leaf", height=.25, aspect=.95, row="front", setting="field", on_top=.5,
        default_color=(84, 160, 60), synonyms=["autumn leaf", "maple leaf", "fall leaf", "green leaf", "oak leaf"],
        implied_colors={"autumn leaf": "orange", "maple leaf": "red", "fall leaf": "orange"},
        plurals={"leaf": "leaves", "autumn leaf": "autumn leaves", "maple leaf": "maple leaves", "fall leaf": "fall leaves",
                 "green leaf": "green leaves", "oak leaf": "oak leaves"},
        natural_colors={"orange": (232, 120, 30), "red": (210, 50, 36), "yellow": (240, 196, 50), "brown": (150, 90, 45)})(draw_leaf)
concept("acorn", height=.12, aspect=.8, row="front", setting="field", on_top=1.0,
        default_color=(176, 120, 60), synonyms=["oak nut"])(draw_acorn)
concept("pinecone", height=.16, aspect=.7, row="front", setting="field", on_top=1.0,
        default_color=(140, 92, 54), synonyms=["pine cone", "fir cone", "conifer cone"])(draw_pinecone)
concept("envelope", height=.14, aspect=1.6, row="front", setting="table", on_top=1.0,
        default_color=(242, 236, 220), synonyms=["letter", "mail envelope", "love letter", "postal letter"])(draw_envelope)
concept("flag", height=2.4, aspect=.85, row="mid", setting="field",
        default_color=(214, 44, 44), synonyms=["flagpole", "flag pole", "banner flag", "pirate flag"],
        implied_colors={"pirate flag": "black"})(draw_flag)
concept("shopping cart", height=1.0, aspect=1.05, row="front", setting="street", on_top=.88,
        default_color=(176, 182, 192), synonyms=["shopping trolley", "trolley cart", "grocery cart", "supermarket trolley", "trolley"])(draw_shopping_cart)
concept("vending machine", height=1.85, aspect=.6, row="mid", setting="street", on_top=1.0,
        default_color=(200, 40, 46), synonyms=["soda machine", "snack machine", "drinks machine"])(draw_vending_machine)
concept("traffic cone", height=.7, aspect=.62, row="front", setting="street", on_top=1.0,
        default_color=(246, 120, 30), synonyms=["road cone", "safety cone", "pylon cone"],
        natural_colors={"orange": (246, 120, 30)})(draw_traffic_cone)
concept("wind turbine", height=30.0, aspect=.62, row="back", setting="field",
        default_color=(240, 242, 244), synonyms=["windturbine", "wind generator", "wind farm turbine", "modern windmill", "modern windmills"])(draw_wind_turbine)
concept("treehouse", height=7.0, aspect=.95, row="back", setting="field", on_top=.8,
        default_color=(176, 120, 66), synonyms=["tree house", "tree fort"])(draw_treehouse)
concept("pirate ship", height=14.0, aspect=1.15, row="mid", setting="water", on_top=.32, shadow=False,
        default_color=(120, 74, 40), synonyms=["galleon", "pirate boat", "tall ship", "spanish galleon"])(draw_pirate_ship)
