"""Misc wave 8: nouns from the PartiPrompts train split (round 2 sample) that had no concept or a wrong stand-in:
armchair, lily pad, black hole, spiral galaxy, infinity symbol, pedestal, obelisk, podium, chalkboard, Greek temple,
go-kart. Each is the one silhouette that names it, in 2-4 big colour masses."""
from ..kit import *
from .objects4 import U, lw, rrect, quad, facing, night, outline, arc_pts, cyl_shade

INK = (26, 24, 28)
WOOD = (150, 98, 54)
DWOOD = (96, 60, 32)
STONE = (196, 190, 178)
GOLD = (232, 186, 60)


# ================================================================ furniture
@concept("armchair", height=.95, aspect=1.05, row="front", setting="room", on_top=.48,
         synonyms=["arm chair", "easy chair", "club chair", "wingback chair", "wing chair", "recliner"],
         default_color=(150, 60, 55))
def draw_armchair(cv, ctx, inst):
    """Upholstered armchair, front view: tall padded back, two fat rolled arms, a thick seat cushion, short legs."""
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    c = color_of(inst)
    leg = h * .1
    seat_y = y - h * .42
    # back: tall rounded slab (rule: the high padded back above the arms is what separates armchair from chair)
    cv.poly(rrect(x - w * .36, y - h, x + w * .36, seat_y, w * .14), lambda px, py: L.shade(c, (px - x) / w * .6, -.4, .75))
    for k in (-1, 1):   # button tufts
        cv.ellipse(x + k * w * .12, y - h * .74, max(.6, w * .02), max(.6, w * .02), scale(c, .62))
    cv.ellipse(x, y - h * .62, max(.6, w * .02), max(.6, w * .02), scale(c, .62))
    # seat cushion
    cv.poly(rrect(x - w * .34, seat_y - h * .1, x + w * .34, seat_y + h * .08, h * .05), L.shade(lighter(c, .12), 0, -.8, .6))
    # base / skirt
    cv.poly(quad(x - w * .44, seat_y + h * .06, x + w * .44, y - leg), L.shade(scale(c, .85), 0, .2, .8))
    # rule: rolled arms = fat vertical pads either side with a round scroll on top
    for k in (-1, 1):
        ax = x + k * w * .38
        cv.poly(rrect(ax - w * .11, seat_y - h * .2, ax + w * .11, y - leg, w * .05), lambda px, py, k=k: L.shade(c, k * .6, -.2, .7))
        lit_ellipse(cv, L, ax, seat_y - h * .2, w * .12, h * .07, lighter(c, .08))
    for k in (-1, 1):
        cv.poly(quad(x + k * w * .4 - w * .03, y - leg, x + k * w * .4 + w * .03, y), DWOOD)


@concept("podium", height=1.15, aspect=.62, row="front", setting="room", on_top=1.0,
         synonyms=["lectern", "speaker podium", "pulpit", "speaking podium"], default_color=(120, 74, 40))
def draw_podium(cv, ctx, inst):
    """Lectern: a tapering wooden stand with a slanted reading top and a microphone on a gooseneck."""
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    c = color_of(inst)
    f = facing(inst)
    top = y - h * .86
    # rule: lectern = trapezoid body wider at the top, a slanted desk lid overhanging it
    cv.poly([(x - w * .3, y), (x + w * .3, y), (x + w * .4, top), (x - w * .4, top)],
            lambda px, py: L.shade(c, (px - x) / w * .8, -.1, .8))
    cv.poly(quad(x - w * .34, y - h * .04, x + w * .34, y), scale(c, .6))
    cv.poly([(x - w * .5, top + h * .02), (x + w * .5, top + h * .02), (x + w * .46, top - h * .07), (x - w * .46, top - h * .07)],
            L.shade(lighter(c, .15), 0, -1, .5))
    # panel inset + emblem disc
    cv.poly(quad(x - w * .22, top + h * .12, x + w * .22, y - h * .14), L.shade(scale(c, .8), 0, 0, 1))
    cv.ellipse(x, top + h * .3, w * .1, w * .1, GOLD)
    # rule: gooseneck microphone rising from the lid toward the speaker side
    mx = x + f * w * .2
    cv.capsule(mx, top - h * .06, mx - f * w * .05, top - h * .18, max(.5, U(cv) * .5), (50, 50, 55))
    lit_ellipse(cv, L, mx - f * w * .06, top - h * .21, w * .055, w * .055, (40, 40, 45))


@concept("chalkboard", height=1.6, aspect=1.5, row="front", setting="room", on_top=1.0,
         synonyms=["blackboard", "chalk board", "black board", "greenboard", "classroom board", "whiteboard", "white board"],
         default_color=(38, 72, 56))
def draw_chalkboard(cv, ctx, inst):
    """Chalkboard on a wooden easel frame: big dark slate in a wood border, chalk squiggles and a chalk tray."""
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    white = "white" in (inst.word or "")
    c = color_of(inst, (238, 240, 242) if white else None)
    ink = (60, 90, 170) if white else (236, 236, 228)
    b0, b1 = y - h, y - h * .28
    # legs
    for k in (-1, 1):
        cv.capsule(x + k * w * .4, b1, x + k * w * .44, y, max(.8, w * .02), DWOOD)
    cv.poly(quad(x - w * .5, b0, x + w * .5, b1), L.shade(WOOD, 0, -.3, .8))
    m = w * .035
    cv.poly(quad(x - w * .5 + m, b0 + m, x + w * .5 - m, b1 - m), lambda px, py: mix(c, scale(c, .78), (py - b0) / (b1 - b0)))
    # rule: chalk scribbles = a few hand-drawn wavy strokes, a sum-like row and a circle (no letters)
    r = max(.5, U(cv) * .45)
    rng = inst.rng
    for row in range(3):
        yy = b0 + (b1 - b0) * (.22 + row * .2)
        x0 = x - w * .38
        n = 3 + row
        for seg in range(n):
            xs = x0 + seg * w * .2
            pts = [(xs + w * .14 * t / 6, yy + math.sin(t * 1.7 + row + seg) * h * .025) for t in range(7)]
            for a, bb in zip(pts, pts[1:]):
                cv.capsule(a[0], a[1], bb[0], bb[1], r, ink, alpha=.85)
            if xs + w * .2 > x + w * .38:
                break
    pts = arc_pts(x + w * .28, b0 + (b1 - b0) * .72, w * .07, w * .07, 0, 2 * math.pi, 16)
    outline(cv, pts, r, ink, alpha=.85)
    # chalk tray
    cv.poly(quad(x - w * .46, b1 - m * .3, x + w * .46, b1 + m * .5), L.shade(DWOOD, 0, -1, .5))
    cv.capsule(x - w * .2, b1 - m * .2, x - w * .14, b1 - m * .2, max(.5, m * .25), (245, 245, 240))


# ================================================================ water / space / symbols
@concept("lily pad", height=.12, aspect=3.0, row="front", setting="water", on_top=.5,
         synonyms=["lilypad", "lily pad leaf", "water lily", "waterlily", "lotus leaf"], default_color=(70, 150, 60))
def draw_lily_pad(cv, ctx, inst):
    """Floating lily pads: flat green ovals each with a V notch, one carrying a pink water-lily bloom."""
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    c = color_of(inst)
    rng = inst.rng
    pads = [(0, 0, 1.0), (-.32, -.25, .62), (.33, -.18, .7)]
    # rule: pads are drawn back to front: smaller pads higher = farther away on the water
    for dx, dy, s in sorted(pads, key=lambda p: p[1]):
        px, py = x + dx * w, y - h * .45 + dy * h
        rx, ry = w * .26 * s, h * .42 * s
        ang0 = rng.uniform(-.8, .8) - math.pi / 2
        pts = [(px, py)] + [(px + math.cos(a) * rx, py + math.sin(a) * ry)
                            for a in [ang0 + .32 + i * (2 * math.pi - .64) / 20 for i in range(21)]]
        cv.ellipse(px, py + ry * .25, rx * 1.02, ry * .9, (30, 60, 70), alpha=.35)   # shadow on the water
        cv.poly(pts, lambda qx, qy, px=px, rx=rx: L.shade(c, (qx - px) / rx * .4, -.8, .6))
        for k in range(5):   # radial veins
            a = ang0 + .6 + k * 1.1
            cv.capsule(px, py, px + math.cos(a) * rx * .8, py + math.sin(a) * ry * .8, max(.3, U(cv) * .3), scale(c, .78))
    if "lily" in (inst.word or "") and "pad" not in (inst.word or "") or inst.k == 0:
        # rule: one pink water-lily bloom of pointed petals sits on the biggest pad
        bx, by = x + w * .05, y - h * .62
        for i in range(8):
            a = math.pi + i * math.pi / 7
            tip = (bx + math.cos(a) * h * .5, by + math.sin(a) * h * .55)
            cv.poly([(bx - h * .08, by), tip, (bx + h * .08, by)], L.flat((245, 160, 190), .7 + .3 * math.sin(a)))
        cv.ellipse(bx, by - h * .05, h * .1, h * .06, (250, 210, 70))


@concept("black hole", height=3.0, aspect=1.6, row="sky", setting="space", flying=True, shadow=False,
         synonyms=["blackhole", "event horizon", "supermassive black hole", "singularity"], default_color=(250, 160, 60))
def draw_black_hole(cv, ctx, inst):
    """Black hole: a pure black disc ringed by a bright photon ring, crossed by a glowing orange accretion disc."""
    h, w, x, y = inst.h, inst.w, inst.x, inst.y
    c = color_of(inst)
    cx, cy = x, y - h * .5
    R = h * .26
    # rule: soft outer glow first, then the far half of the accretion disc arching OVER the hole (gravitational lensing)
    for k, a in ((2.3, .12), (1.8, .2), (1.45, .35)):
        cv.ellipse(cx, cy, R * k, R * k, mix(c, (255, 255, 230), .3), alpha=a)
    cv.ellipse(cx, cy, w * .5, h * .15, mix(c, (120, 30, 10), .35), alpha=.85)
    cv.ellipse(cx, cy, w * .44, h * .1, c)
    cv.ellipse(cx, cy, R * 1.12, R * 1.12, (255, 236, 190))      # photon ring
    cv.ellipse(cx, cy, R, R, (2, 2, 4))
    # near half of the disc passes in front of the hole
    cv.poly([(cx - w * .5, cy)] + [(cx + w * .5 * math.cos(t), cy + h * .15 * math.sin(t)) for t in [math.pi - i * math.pi / 20 for i in range(21)]]
            + [(cx + w * .4 * math.cos(t), cy + h * .06 * math.sin(t)) for t in [i * math.pi / 20 for i in range(21)]],
            lambda px, py: mix((255, 240, 200), c, min(1, abs(px - cx) / (w * .45))))


@concept("spiral galaxy", height=6.0, aspect=1.4, row="sky", setting="space", flying=True, shadow=False,
         synonyms=["milky way", "spiral galaxies", "andromeda galaxy", "nebula"], default_color=(170, 140, 230))
def draw_spiral_galaxy(cv, ctx, inst):
    """Spiral galaxy: bright yellow-white core with two glowing star-dusted arms wound around it, seen tilted."""
    h, w, x, y = inst.h, inst.w, inst.x, inst.y
    c = color_of(inst)
    cx, cy = x, y - h * .5
    rng = inst.rng
    tilt = .62
    # rule: arms = two logarithmic spirals (r grows exponentially with angle, ~1.3 turns) drawn as tight chains of
    # glowing dots with DARK sky between the arms - a soft even disc reads as a ring or a planet; the arms must curl
    turns = 1.35
    for arm in (0, math.pi):
        for i in range(110):
            t = i / 110
            a = arm + t * turns * 2 * math.pi
            r = w * .5 * (.08 + .92 * (math.exp(2.2 * t) - 1) / (math.exp(2.2) - 1))
            px, py = cx + math.cos(a) * r, cy + math.sin(a) * r * tilt
            s = w * (.07 - .045 * t)
            cv.ellipse(px, py, s * 1.6, s * 1.6 * tilt, mix(c, (40, 30, 90), .3), alpha=.25 * (1 - t * .5))
            cv.ellipse(px, py, s * .8, s * .8 * tilt, mix((255, 250, 235), c, .3 + .6 * t), alpha=.6 * (1 - t * .5))
    for _ in range(70):
        a, r = rng.uniform(0, 2 * math.pi), w * .5 * rng.random() ** .7
        cv.ellipse(cx + math.cos(a) * r, cy + math.sin(a) * r * tilt, max(.5, U(cv) * .5), max(.5, U(cv) * .5), (255, 255, 250))
    for k, a in ((.16, .35), (.1, .7), (.05, 1.0)):
        cv.ellipse(cx, cy, w * k, w * k * tilt * 1.1, (255, 240, 200), alpha=a)


@concept("infinity symbol", height=.5, aspect=2.1, row="front", setting="studio", shadow=True,
         synonyms=["infinity", "infinity sign", "lemniscate", "infinity loop"], default_color=(60, 110, 210))
def draw_infinity(cv, ctx, inst):
    """Infinity sign: a thick figure-eight lying on its side (lemniscate) as a shaded tube."""
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    c = color_of(inst)
    cx, cy = x, y - h * .5
    pts = []
    n = 80
    for i in range(n + 1):
        t = i * 2 * math.pi / n
        d = 1 + math.sin(t) ** 2
        pts.append((cx + w * .46 * math.cos(t) / d, cy + h * .9 * math.sin(t) * math.cos(t) / d))
    r = h * .12
    # rule: draw the tube in two passes so one strand visibly crosses over the other at the centre
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        cv.capsule(ax, ay, bx, by, r * 1.15, scale(c, .45))
    for i, ((ax, ay), (bx, by)) in enumerate(zip(pts, pts[1:])):
        cv.capsule(ax, ay, bx, by, r, L.shade(c, 0, -.4 if ay < cy else .3, .8))
    # the over-strand
    k0 = n // 4 - 5
    seg = list(zip(pts[k0:k0 + 10], pts[k0 + 1:k0 + 11]))
    for (ax, ay), (bx, by) in seg:
        cv.capsule(ax, ay, bx, by, r * 1.15, scale(c, .45))
    for (ax, ay), (bx, by) in seg:
        cv.capsule(ax, ay, bx, by, r, L.shade(c, 0, -.2, .85))
    for (ax, ay), (bx, by) in zip(pts[3:n // 4], pts[4:n // 4 + 1]):   # highlight
        cv.capsule(ax, ay - r * .4, bx, by - r * .4, r * .25, lighter(c, .45), alpha=.6)


# ================================================================ monuments
@concept("pedestal", height=1.2, aspect=.9, row="front", setting="studio", on_top=1.0,
         synonyms=["plinth", "stone pedestal", "marble pedestal", "statue base", "empty pedestal"], default_color=STONE)
def draw_pedestal(cv, ctx, inst):
    """Pedestal: a square marble block with a projecting moulded cap slab and a stepped moulded base, front-lit."""
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    c = color_of(inst)
    # rule: plinth = three stacked slabs, wide-narrow-wide; side faces darker than the front; thin moulding bands at
    # cap and base and faint marble veins tell carved stone from a wooden lectern/podium
    d = w * .1
    vein = darker(c, .8)

    def marble(base, nx):
        def f(px, py):
            v = noise(px * .08 + py * .03, py * .05, 11)
            k = abs(math.sin(px * .05 + py * .09 + v * 6))
            return L.shade(mix(base, vein, .45) if k < .06 else base, nx, 0, 1)
        return f
    lit_box(cv, L, x - w * .48, y - h * .1, x + w * .48 - d, y, d, scale(c, .9))
    lit_box(cv, L, x - w * .42, y - h * .16, x + w * .42 - d, y - h * .1, d, scale(c, .96))
    lit_box(cv, L, x - w * .34, y - h * .8, x + w * .34 - d, y - h * .16, d, c)
    cv.poly(quad(x - w * .34, y - h * .8, x + w * .34 - d, y - h * .16), marble(c, 0))
    lit_box(cv, L, x - w * .41, y - h * .86, x + w * .41 - d, y - h * .8, d, scale(c, .95))
    lit_box(cv, L, x - w * .48, y - h, x + w * .48 - d, y - h * .86, d, lighter(c, .08))
    for yy in (y - h * .8, y - h * .16):
        cv.poly(quad(x - w * .36, yy - h * .012, x + w * .36 - d, yy + h * .012), scale(c, .78))
    # recessed front panel with a lit lower lip
    cv.poly(quad(x - w * .22, y - h * .7, x + w * .22 - d, y - h * .26), L.shade(scale(c, .86), 0, 0, 1))
    cv.poly(quad(x - w * .22, y - h * .27, x + w * .22 - d, y - h * .26), lighter(c, .3))


@concept("obelisk", height=20.0, aspect=.22, row="back", setting="desert", on_top=1.0,
         synonyms=["egyptian obelisk", "stone obelisk", "monolith"], default_color=(214, 184, 130))
def draw_obelisk(cv, ctx, inst):
    """Obelisk: a tall four-sided stone shaft tapering up to a small stone pyramid tip, on a stepped plinth."""
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    c = hazed(ctx, inst, color_of(inst))
    # rule: a stepped stone plinth, a shaft that tapers only a little, and a SHORT blunt pyramidion in the same stone -
    # a slim shaft with a long shiny pointed tip reads as a rocket or missile
    base = h * .09
    cv.poly(quad(x - w * .62, y - base * .45, x + w * .62, y), L.shade(scale(c, .85), 0, -.3, .8))
    cv.poly(quad(x - w * .5, y - base, x + w * .5, y - base * .45), L.shade(scale(c, .92), 0, -.3, .8))
    cv.poly(quad(x - w * .62, y - base * .5, x + w * .62, y - base * .45), L.shade(lighter(c, .1), 0, -1, .5))
    sb, st = w * .38, w * .27
    shaft_top = y - h * .94
    cv.poly([(x - sb, y - base), (x, y - base), (x, shaft_top), (x - st, shaft_top)], L.shade(c, -.7, 0, .7))
    cv.poly([(x, y - base), (x + sb, y - base), (x + st, shaft_top), (x, shaft_top)], L.shade(c, .7, 0, .7))
    tip = lighter(c, .08)
    cv.poly([(x - st, shaft_top), (x, y - h), (x, shaft_top)], L.shade(tip, -.6, -.4, .7))
    cv.poly([(x, shaft_top), (x, y - h), (x + st, shaft_top)], L.shade(tip, .6, -.4, .7))
    # rule: hieroglyph columns = a vertical strip of small carved marks down the lit face
    dk = scale(c, .62)
    rows = 14
    for k in range(rows):
        t = .06 + k * .062
        yy = y - base - (y - base - shaft_top) * t
        half = sb + (st - sb) * t
        gx = x + half * .5
        u = max(.4, U(cv) * .45)
        if k % 3 == 0:
            cv.ellipse(gx, yy, half * .16, half * .1, dk)
        elif k % 3 == 1:
            cv.capsule(gx - half * .18, yy, gx + half * .18, yy, u, dk)
        else:
            cv.capsule(gx, yy - half * .1, gx, yy + half * .1, u, dk)


@concept("greek temple", height=14.0, aspect=1.6, row="back", setting="field", on_top=1.0,
         synonyms=["parthenon", "the parthenon", "acropolis", "ancient temple", "roman temple", "greek ruins"],
         default_color=(232, 226, 210))
def draw_greek_temple(cv, ctx, inst):
    """Greek temple front: stepped base, a row of fluted columns, a plain beam and a low triangular pediment."""
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    c = hazed(ctx, inst, color_of(inst))
    sh = hazed(ctx, inst, scale(c, .62))
    # rule: three steps (stylobate), each narrower
    for k in range(3):
        cv.poly(quad(x - w * (.5 - k * .02), y - h * (k + 1) * .045, x + w * (.5 - k * .02), y - h * k * .045),
                L.shade(c, 0, -.5 if k % 2 else .1, .8))
    col_b, col_t = y - h * .135, y - h * .7
    n = 8
    span = w * .88
    cw = span / n * .55
    cv.poly(quad(x - span / 2, col_t, x + span / 2, col_b), sh)   # dark cella behind the colonnade
    for i in range(n):
        cx = x - span / 2 + span * (i + .5) / n
        cv.poly(quad(cx - cw / 2, col_t, cx + cw / 2, col_b), cyl_shade(L, c, cx, cw / 2))
        if cw > 3:
            cv.capsule(cx, col_t + h * .02, cx, col_b - h * .02, max(.3, cw * .06), scale(c, .8))   # flute
        cv.poly(quad(cx - cw * .62, col_t - h * .03, cx + cw * .62, col_t), c)   # capital
    cv.poly(quad(x - w * .47, col_t - h * .14, x + w * .47, col_t - h * .02), L.shade(c, 0, .2, .9))   # entablature
    cv.poly(quad(x - w * .47, col_t - h * .1, x + w * .47, col_t - h * .08), sh, alpha=.5)
    # rule: low wide pediment triangle with a shadowed tympanum
    cv.poly([(x - w * .49, col_t - h * .14), (x + w * .49, col_t - h * .14), (x, y - h)], c)
    cv.poly([(x - w * .4, col_t - h * .155), (x + w * .4, col_t - h * .155), (x, y - h * .96)], scale(c, .82))


# ================================================================ vehicles
@concept("go kart", height=.65, aspect=2.0, row="front", setting="street", on_top=.6,
         synonyms=["go-kart", "gokart", "go cart", "kart", "karting car"], default_color=(230, 60, 40))
def draw_go_kart(cv, ctx, inst):
    """Go-kart: a low open tube-frame kart: fat small wheels, a bucket seat, a big steering wheel, side pods, a nose
    fairing and an exposed engine with exhaust behind the seat."""
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    f = facing(inst)
    X = lambda d: x + f * d
    c = color_of(inst)
    tire = (30, 30, 33)
    steel = (150, 155, 165)
    rr, rf = h * .28, h * .24          # rule: rear tyres a bit bigger and wider than the front ones, as on a real kart
    # rule: a kart is an OPEN frame hugging the ground (no cabin, no bodywork over the wheels): the gap between
    # the thin floor and the road, the exposed seat, steering wheel and engine are what separate it from a car
    # far wheels
    cv.ellipse(X(-w * .3) + f * w * .035, y - rr - h * .05, rr * .95, rr * .95, scale(tire, .75))
    cv.ellipse(X(w * .33) + f * w * .035, y - rf - h * .05, rf * .95, rf * .95, scale(tire, .75))
    # tube frame + floor pan
    fy = y - h * .3
    cv.capsule(X(-w * .46), fy, X(w * .44), fy, lw(cv, h * .03, .6), steel)
    cv.poly(quad(X(-w * .2), fy - h * .03, X(w * .22), fy + h * .02), (60, 62, 68))
    # engine + exhaust behind the seat
    ex = X(-w * .37)
    cv.poly(rrect(ex - w * .07, y - h * .62, ex + w * .07, fy, w * .015), lambda px, py: L.shade((120, 124, 132), (px - ex) / (w * .07) * f, -.2, .8))
    for k in range(3):
        cv.poly(quad(ex - w * .07, y - h * (.56 - k * .07), ex + w * .07, y - h * (.54 - k * .07)), (80, 82, 88))
    cv.capsule(ex - f * w * .03, y - h * .5, ex - f * w * .13, y - h * .62, lw(cv, h * .035, .6), (170, 170, 175))
    # bucket seat
    sx = X(-w * .18)
    cv.poly([(sx - f * w * .07, y - h * .92), (sx + f * w * .0, y - h * .92), (sx + f * w * .05, fy - h * .14),
             (sx + f * w * .16, fy - h * .14), (sx + f * w * .16, fy), (sx - f * w * .08, fy)], lambda px, py: L.shade((40, 40, 46), 0, -.3, .9))
    # side pod (coloured) and nose fairing
    cv.poly(rrect(min(X(-w * .22), X(w * .2)), y - h * .42, max(X(-w * .22), X(w * .2)), fy + h * .02, h * .06),
            lambda px, py: L.shade(c, 0, -.6 + (py - y + h * .42) / (h * .2), .7))
    cv.poly([(X(w * .2), fy + h * .02), (X(w * .2), y - h * .45), (X(w * .36), y - h * .4), (X(w * .5), y - h * .3), (X(w * .5), fy + h * .03)],
            lambda px, py: L.shade(c, f * .3, -.5, .8))
    cv.poly(quad(X(w * .2), y - h * .37, X(w * .5), y - h * .33), lighter(c, .35))
    # steering column and a big wheel leaning toward the driver
    cv.capsule(X(w * .18), y - h * .42, X(w * .06), y - h * .72, lw(cv, h * .025, .6), (50, 50, 55))
    cv.ellipse(X(w * .05), y - h * .74, w * .025, h * .14, (35, 35, 40), rot=f * .35)
    cv.ellipse(X(w * .05), y - h * .74, w * .012, h * .1, mix(c, (90, 90, 95), .5), rot=f * .35)
    # rear bumper tubes
    cv.capsule(X(-w * .48), y - h * .22, X(-w * .48), y - h * .5, lw(cv, h * .025, .6), steel)
    # near wheels: fat tyres, small rims
    for d, r in ((-w * .3, rr), (w * .33, rf)):
        cv.ellipse(X(d), y - r, r, r, tire)
        cv.ellipse(X(d), y - r, r * .8, r * .8, (48, 48, 52))
        lit_ellipse(cv, L, X(d), y - r, r * .45, r * .45, (205, 205, 210))
        cv.ellipse(X(d), y - r, r * .14, r * .14, (90, 90, 95))


# ================================================================ props / shapes
@concept("boxing ring", height=1.6, aspect=1.9, row="mid", setting="room", on_top=.4,
         synonyms=["wrestling ring", "boxing arena"], default_color=(40, 80, 170))
def draw_boxing_ring(cv, ctx, inst):
    """Boxing ring: raised square canvas platform with a skirt, four corner posts and three rows of ropes."""
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    c = color_of(inst)
    deck = y - h * .3
    back = deck - h * .18
    # rule: platform seen from slightly above: lighter canvas floor (trapezoid) over a coloured skirt
    cv.poly([(x - w * .5, deck), (x + w * .5, deck), (x + w * .4, back), (x - w * .4, back)], L.shade((228, 224, 214), 0, -1, .5))
    cv.poly(quad(x - w * .5, deck, x + w * .5, y), L.shade(c, 0, .2, .85))
    posts = [(x - w * .4, back), (x + w * .4, back), (x - w * .5, deck), (x + w * .5, deck)]
    ph = h * .62
    rope_cols = [(220, 40, 40), (245, 245, 240), (40, 80, 200)]
    for i, (px, py) in enumerate(posts[:2]):   # far posts + far ropes
        cv.capsule(px, py, px, py - ph * .8, max(.8, w * .012), (200, 200, 205))
    for k, rc in enumerate(rope_cols):
        t = (k + 1) / 3.6
        cv.capsule(posts[0][0], back - ph * .8 * t, posts[1][0], back - ph * .8 * t, max(.4, U(cv) * .45), rc)
        for s_ in (0, 1):   # side ropes run from the far post to the near post
            cv.capsule(posts[s_][0], back - ph * .8 * t, posts[s_ + 2][0], deck - ph * t, max(.4, U(cv) * .45), rc)
    for px, py in posts[2:]:
        cv.capsule(px, py, px, py - ph, max(1, w * .016), (210, 210, 215))
        cv.ellipse(px, py - ph * .6, w * .02, h * .05, (220, 40, 40))   # corner pad
    for k, rc in enumerate(rope_cols):
        t = (k + 1) / 3.6
        cv.capsule(posts[2][0], deck - ph * t, posts[3][0], deck - ph * t, max(.5, U(cv) * .55), rc)


@concept("crystal ball", height=.3, aspect=.85, row="front", setting="table", on_top=1.0,
         synonyms=["crystal orb", "fortune teller ball", "glass orb", "magic orb", "scrying orb"], default_color=(170, 200, 245))
def draw_crystal_ball(cv, ctx, inst):
    """Crystal ball: a big glowing translucent sphere with a bright highlight, sitting on a dark carved stand."""
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    c = color_of(inst)
    R = min(w * .48, h * .38)
    cy = y - h * .24 - R
    # stand: flared base
    cv.poly([(x - w * .42, y), (x + w * .42, y), (x + w * .26, y - h * .26), (x - w * .26, y - h * .26)], L.shade((70, 45, 30), 0, -.3, .8))
    cv.poly(quad(x - w * .44, y - h * .05, x + w * .44, y), (50, 32, 22))
    # rule: glass orb = soft radial gradient (bright centre glow -> deeper rim), a white window highlight and a glow halo
    cv.ellipse(x, cy, R * 1.25, R * 1.25, lighter(c, .3), alpha=.25)
    cv.ellipse(x, cy, R, R, lambda px, py: mix(lighter(c, .55), scale(c, .7), min(1, math.hypot(px - x, py - cy) / R)))
    cv.ellipse(x - R * .1, cy + R * .2, R * .45, R * .3, (255, 255, 255), alpha=.18)
    cv.ellipse(x - R * .38, cy - R * .38, R * .22, R * .16, (255, 255, 255), rot=-.6)
    outline(cv, arc_pts(x, cy, R, R, 0, 2 * math.pi, 28), max(.4, U(cv) * .4), scale(c, .5))


@concept("swirl", height=.7, aspect=1.0, row="front", setting="studio", shadow=False,
         synonyms=["spiral", "swirly line", "whorl"], default_color=(240, 190, 40))
def draw_swirl(cv, ctx, inst):
    """Swirl: a thick tapering line winding outward from the centre (Archimedean spiral), drawn flat."""
    h, w, x, y = inst.h, inst.w, inst.x, inst.y
    c = color_of(inst)
    cx, cy = x, y - h * .5
    pts = []
    n = 90
    # rule: three full turns, the stroke thickening as it unwinds so the centre stays readable
    for i in range(n + 1):
        t = i / n
        a = t * 3 * 2 * math.pi
        r = h * .46 * t
        pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r, t))
    for (ax, ay, t), (bx, by, _) in zip(pts, pts[1:]):
        cv.capsule(ax, ay, bx, by, max(.8, h * (.015 + .035 * t)) * 1.3, scale(c, .55))
    for (ax, ay, t), (bx, by, _) in zip(pts, pts[1:]):
        cv.capsule(ax, ay, bx, by, max(.7, h * (.015 + .035 * t)), c)


@concept("dashed line", height=.12, aspect=5.0, row="front", setting="studio", shadow=False,
         synonyms=["dotted line", "broken line", "dash line"], default_color=(50, 100, 220))
def draw_dashed_line(cv, ctx, inst):
    """Dashed line: a straight row of evenly spaced long square-ended dashes."""
    h, w, x, y = inst.h, inst.w, inst.x, inst.y
    c = color_of(inst)
    dotted = "dot" in (inst.word or "")
    n = 7 if dotted else 9
    r = h * (.28 if dotted else .06)
    for i in range(n):
        x0 = x - w * .5 + w * i / n
        if dotted:
            cv.ellipse(x0 + w / n * .5, y - h * .5, r, r, c)
        else:
            # rule: dashes are LONG thin bars with square ends (length ~4x thickness, gaps ~half a dash) - short
            # rounded capsules read as a row of dots
            cv.poly(quad(x0 + w / n * .12, y - h * .5 - r, x0 + w / n * .88, y - h * .5 + r), c)


@concept("water tower", height=25.0, aspect=.6, row="back", setting="field", on_top=1.0,
         synonyms=["watertower", "water tank tower", "elevated water tank"], default_color=(200, 205, 210))
def draw_water_tower(cv, ctx, inst):
    """Water tower: a big round tank with a conical cap held high on four splayed steel legs with cross-bracing."""
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    c = hazed(ctx, inst, color_of(inst))
    steel = hazed(ctx, inst, (120, 125, 132))
    tank_b, tank_t = y - h * .52, y - h * .85
    r = max(.7, w * .03)
    # rule: four legs splay outward from under the tank to the ground; X braces between them
    legs = [(-.42, -.22), (-.14, -.08), (.14, .08), (.42, .22)]
    for gx, tx in legs:
        cv.capsule(x + w * gx, y, x + w * tx * 1.6, tank_b, r, steel)
    for k in range(3):
        y0 = y - (y - tank_b) * k / 3
        y1 = y - (y - tank_b) * (k + 1) / 3
        f0, f1 = .42 - .2 * k / 3, .42 - .2 * (k + 1) / 3
        cv.capsule(x - w * f0, y0, x + w * f1, y1, r * .6, steel)
        cv.capsule(x + w * f0, y0, x - w * f1, y1, r * .6, steel)
    # tank: cylinder with a rounded bottom, then the cone roof
    rx = w * .45
    cv.poly(quad(x - rx, tank_t, x + rx, tank_b), cyl_shade(L, c, x, rx))
    cv.ellipse(x, tank_b, rx, h * .05, cyl_shade(L, scale(c, .85), x, rx))
    cv.poly([(x - rx * 1.04, tank_t), (x + rx * 1.04, tank_t), (x, y - h)], cyl_shade(L, lighter(c, .08), x, rx))
    cv.poly(quad(x - rx, tank_b - h * .06, x + rx, tank_b - h * .03), cyl_shade(L, scale(c, .7), x, rx))   # catwalk band


@concept("poster", height=.9, aspect=.72, row="front", setting="studio", on_top=1.0,
         synonyms=["propaganda poster", "movie poster", "wall poster", "vintage poster", "travel poster", "placard poster"],
         default_color=(205, 40, 40))
def draw_poster(cv, ctx, inst):
    """Poster: a tall paper sheet pinned to the wall, with a bold sunburst graphic and blank title bands."""
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    c = color_of(inst)
    paper = (240, 230, 204)
    x0, x1, y0, y1 = x - w * .5, x + w * .5, y - h, y
    cv.poly(quad(x0 + w * .03, y0 + h * .02, x1 + w * .03, y1 + h * .015), (40, 36, 34), alpha=.35)   # drop shadow
    # rule: a poster = paper with a white border, a graphic picture, a big title band and small text bars (no
    # letters), push-pins in the top corners and a curled lower corner: the paper-on-a-wall cues name it, and the
    # picture is a flat sunburst graphic, never a figure or a landscape that the eye reads as the subject
    cv.poly([(x0, y0), (x1, y0), (x1, y1 - h * .07), (x1 - w * .1, y1), (x0, y1)], paper)
    m = w * .07
    ix0, ix1, iy0, iy1 = x0 + m, x1 - m, y0 + m, y1 - h * .3
    cv.poly(quad(ix0, iy0, ix1, iy1), c)
    ink = darker(c, .4)
    # sunburst rays fanning from a big sun low in the picture (a graphic, not a scene)
    cx, cy = x, iy1 - (iy1 - iy0) * .25
    for k in range(12):
        a0 = math.pi + k * math.pi / 12 - .02
        a1 = a0 + math.pi / 24
        pts = [(cx, cy), (cx + math.cos(a0) * h, cy + math.sin(a0) * h), (cx + math.cos(a1) * h, cy + math.sin(a1) * h)]
        cv.poly([(min(ix1, max(ix0, px)), min(iy1, max(iy0, py))) for px, py in pts], lighter(c, .3))
    cv.poly(arc_pts(cx, cy, w * .22, w * .22, math.pi, 2 * math.pi, 16), (255, 226, 120))
    cv.poly(quad(ix0, cy, ix1, iy1), ink)
    cv.poly(quad(x0 + m, y1 - h * .25, x1 - m, y1 - h * .15), ink)
    for k, (a, b) in enumerate(((.18, .82), (.28, .72))):
        yy = y1 - h * (.115 - k * .045)
        cv.poly(quad(x0 + w * a, yy, x0 + w * b, yy + h * .022), darker(paper, .62))
    # curled corner
    cv.poly([(x1, y1 - h * .07), (x1 - w * .1, y1), (x1 - w * .085, y1 - h * .06)], darker(paper, .8))
    for px in (x0 + w * .06, x1 - w * .06):
        cv.ellipse(px + w * .01, y0 + h * .035, w * .03, w * .03, (0, 0, 0), alpha=.3)
        lit_ellipse(cv, L, px, y0 + h * .03, w * .03, w * .03, (215, 40, 40))


@concept("meal", height=.1, aspect=2.4, row="front", setting="table", on_top=.6,
         synonyms=["plate of food", "food plate", "dinner", "lunch", "feast", "dish of food", "cooked meal"],
         default_color=(245, 244, 240))
def draw_meal(cv, ctx, inst):
    """A plate of food: white rimmed plate (seen from slightly above) with a seared steak, green broccoli and a scoop
    of mashed potato, plus carrot slices: three food colours that read as 'a meal'."""
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    c = color_of(inst)
    cy = y - h * .4
    rx, ry = w * .5, h * .4
    cv.ellipse(x, cy + h * .06, rx, ry, scale(c, .7))
    cv.ellipse(x, cy, rx, ry, L.shade(c, 0, -1, .5))
    cv.ellipse(x, cy, rx * .74, ry * .72, L.shade(scale(c, .94), 0, -1, .6))
    # rule: food heaped ABOVE the plate centre so it stays visible at pixel scale: steak left, potato right, greens front
    sx = x - rx * .28
    lit_ellipse(cv, L, sx, cy - h * .12, rx * .36, h * .22, (120, 62, 36), rot=-.15)
    for k in range(3):   # grill marks
        gx = sx - rx * .18 + k * rx * .14
        cv.capsule(gx, cy - h * .26, gx + rx * .1, cy - h * .0, max(.4, U(cv) * .45), (60, 30, 18))
    # mashed potato: a low lumpy mound (three overlapping blobs), not an egg
    for dx, dy, s in ((-.08, 0, .8), (.08, 0, .8), (0, -.12, .7)):
        lit_ellipse(cv, L, x + rx * (.3 + dx), cy - h * (.14 - dy), rx * .14 * s / .8, h * .2 * s / .8, (240, 228, 180))
    cv.ellipse(x + rx * .3, cy - h * .3, rx * .06, h * .07, (250, 210, 80))           # butter pat
    for k in range(3):   # broccoli florets
        bx = x + rx * (-.05 + k * .12)
        cv.capsule(bx, cy + h * .14, bx, cy - h * .02, max(.6, rx * .025), (140, 190, 90))
        lit_ellipse(cv, L, bx, cy - h * .08, rx * .09, h * .16, (60, 140, 50))
    for k in range(3):   # carrot coins
        lit_ellipse(cv, L, x + rx * (.45 - k * .08), cy + h * .12 + k * h * .02, rx * .06, h * .07, (240, 130, 40))
