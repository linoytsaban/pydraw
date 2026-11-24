"""Misc wave 7: nouns from the PartiPrompts train split that had no concept (or a poor stand-in):
pickup truck, full moon, sauropod, open book, t-shirt / sweatshirt / hoodie, wooden post, telephone pole + wire,
stone path, basketball hoop, trampoline, napkin, marina, calculator, rocking chair, graduation cap, diploma,
ashtray, cigarette, jungle gym, island, wave, bust, space elevator, race car (F1), garbage bag, old-fashioned and
bloody mary cocktails. Each is the one silhouette that names it, in 2-4 big colour masses."""
from ..kit import *
from .animals import Frame, coat_of, fur, EYE
from .objects4 import U, lw, rrect, quad, facing, night, given, outline, arc_pts, cyl_shade, puff

WOOD = (160, 104, 56)
DWOOD = (98, 62, 34)
STEEL = (160, 166, 176)
DSTEEL = (85, 90, 100)
TIRE = (32, 32, 35)
INK = (26, 24, 28)
WHITE = (243, 241, 236)
GLASS = (205, 228, 245)


def wheel(cv, L, cx, cy, r, hub=(190, 192, 198)):
    cv.ellipse(cx, cy, r, r, TIRE)
    lit_ellipse(cv, L, cx, cy, r * .88, r * .88, (44, 44, 48))
    lit_ellipse(cv, L, cx, cy, r * .5, r * .5, hub)
    cv.ellipse(cx, cy, r * .16, r * .16, scale(hub, .6))


# ================================================================ vehicles
@concept("pickup truck", height=1.9, aspect=2.65, row="mid", setting="street", on_top=.6,
         synonyms=["pickup", "pick up truck", "pick-up truck", "pickup trucks", "ute", "f 150", "f150", "ford f 150"],
         default_color=(175, 40, 35))
def draw_pickup(cv, ctx, inst):
    """Pickup: low open cargo bed behind a tall two-door cab with a long hood; two big wheels."""
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    f = facing(inst)
    X = lambda d: x + f * d
    paint = color_of(inst)
    r = h * .2
    sill = y - r * 1.1
    body_top = y - h * .55
    # rule: the open bed is the pickup signature: low side wall with the dark bed floor showing above it
    bed0, bed1 = X(-w * .5), X(-w * .04)
    cv.poly(quad(bed0, body_top - h * .06, bed1, body_top + h * .02), (40, 38, 40))
    cv.poly(quad(bed0, body_top, bed1, sill), lambda px, py: L.shade(paint, 0, -.6 + 1.2 * (py - body_top) / max(1, sill - body_top), .7))
    cv.poly(quad(bed0, body_top - h * .015, bed1, body_top + h * .03), L.shade(lighter(paint, .2), 0, -1, .4))   # bed rail
    # cab: tall box with a raked windshield
    c0 = X(-w * .03)
    roof = y - h * .97
    cab = [(c0, sill), (c0, roof), (X(w * .2), roof), (X(w * .27), body_top), (c0, body_top)]
    cv.poly(cab, lambda px, py: L.shade(paint, 0, -.8 + 1.4 * (py - roof) / max(1, sill - roof), .6))
    cv.poly(quad(c0, body_top, X(w * .27), sill), lambda px, py: L.shade(paint, 0, -.2 + .8 * (py - body_top) / max(1, sill - body_top), .7))
    g0, g1 = roof + h * .06, body_top - h * .03
    a, b = GLASS if ctx.time == "day" else (95, 105, 135), (85, 115, 145) if ctx.time == "day" else (40, 45, 65)
    cv.poly([(X(w * .01), g1), (X(w * .01), g0), (X(w * .1), g0), (X(w * .1), g1)], lambda px, py: mix(a, b, (py - g0) / max(1, g1 - g0)))
    cv.poly([(X(w * .125), g1), (X(w * .125), g0), (X(w * .185), g0), (X(w * .245), g1)], lambda px, py: mix(a, b, (py - g0) / max(1, g1 - g0)))
    # long hood down to the grille
    hood = y - h * .6
    cv.poly([(X(w * .26), body_top - h * .02), (X(w * .48), hood + h * .04), (X(w * .5), sill), (X(w * .26), sill)],
            lambda px, py: L.shade(paint, 0, -.5 + 1.0 * (py - hood) / max(1, sill - hood), .7))
    cv.poly(rrect(X(w * .47), hood + h * .1, X(w * .51), sill + h * .03, h * .01), (60, 60, 64))   # grille / bumper
    cv.ellipse(X(w * .485), hood + h * .1, h * .035, h * .035, (255, 245, 200))
    cv.poly(quad(X(-w * .5), body_top + h * .05, X(-w * .48), body_top + h * .14), (220, 40, 40))   # tail light
    cv.capsule(X(w * .08), body_top + h * .06, X(w * .12), body_top + h * .06, lw(cv, h * .02), (40, 40, 44))
    # rule: dark wheel arches cut into the body so the wheels sit inside the silhouette
    for d in (-w * .32, w * .33):
        cv.ellipse(X(d), y - r, r * 1.22, r * 1.22, (30, 30, 34))
        wheel(cv, L, X(d), y - r, r)
    if night(ctx):
        cv.poly([(X(w * .5), hood + h * .1), (X(w * .5) + f * h * 1.6, hood - h * .2), (X(w * .5) + f * h * 1.6, hood + h * .5)], (255, 240, 190), alpha=.2)


@concept("f1 car", height=1.0, aspect=3.4, row="mid", setting="street",
         synonyms=["f1", "f 1", "f 1 car", "f 1 race car", "f 1 racecar", "an f 1", "formula one", "formula one car", "formula 1", "formula 1 car", "racing car",
                   "f1 race car", "f1 racecar", "indy car", "indycar", "formula car"], default_color=(205, 25, 30))
def draw_race_car(cv, ctx, inst):
    """Open-wheel race car: needle nose, front + rear wings, exposed fat wheels, driver helmet in an open cockpit."""
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    f = facing(inst)
    X = lambda d: x + f * d
    paint = color_of(inst)
    r = h * .3
    # rule: exposed fat wheels front and back are what make it 'formula', not a sports car
    body = [(X(-w * .42), y - h * .25), (X(-w * .42), y - h * .62), (X(-w * .12), y - h * .66), (X(w * .02), y - h * .55),
            (X(w * .47), y - h * .32), (X(w * .5), y - h * .2), (X(-w * .2), y - h * .18)]
    cv.poly(body, lambda px, py: L.shade(paint, 0, -.8 + 1.4 * (py - (y - h * .66)) / (h * .48), .6))
    cv.poly([(X(-w * .1), y - h * .45), (X(w * .3), y - h * .33), (X(w * .3), y - h * .29), (X(-w * .1), y - h * .36)], WHITE)   # livery stripe
    # rear wing on two struts
    cv.poly(quad(X(-w * .5), y - h * .98, X(-w * .36), y - h * .84), L.shade(darker(paint, .7), 0, -1, .4))
    cv.capsule(X(-w * .44), y - h * .84, X(-w * .4), y - h * .55, lw(cv, h * .03), INK)
    # front wing
    cv.poly(quad(X(w * .36), y - h * .18, X(w * .52), y - h * .1), L.shade(darker(paint, .7), 0, -1, .4))
    # driver helmet + halo
    lit_ellipse(cv, L, X(-w * .1), y - h * .72, h * .14, h * .13, (250, 220, 40))
    cv.poly(quad(X(-w * .1), y - h * .74, X(-w * .05), y - h * .68), INK)
    cv.capsule(X(-w * .16), y - h * .86, X(w * .02), y - h * .66, lw(cv, h * .03), (40, 40, 44))
    for d in (-w * .33, w * .3):
        cv.ellipse(X(d), y - r, r * 1.1, r, TIRE)
        lit_ellipse(cv, L, X(d), y - r, r * .95, r * .88, (44, 44, 48))
        lit_ellipse(cv, L, X(d), y - r, r * .4, r * .4, (200, 200, 205))


# ================================================================ sky / space
@concept("full moon", height=.5, aspect=1.0, row="sky", setting="sky", flying=True,
         synonyms=["harvest moon", "blood moon", "supermoon", "the full moon", "full moons"], default_color=(240, 236, 214))
def draw_full_moon(cv, ctx, inst):
    L, x, y, h = ctx.L, inst.x, inst.y, inst.h
    c = color_of(inst) if given(inst) else ((205, 80, 50) if inst.word == "blood moon" else (240, 236, 214))
    R = h * .5
    cx, cy = x, y - R
    # rule: full moon = pale glowing disc with a soft halo and grey maria; flat-lit (it is its own light source)
    for i in range(5):
        cv.ellipse(cx, cy, R * (1.7 - i * .14), R * (1.7 - i * .14), lighter(c, .2), alpha=.07)
    cv.ellipse(cx, cy, R, R, c)
    cv.ellipse(cx + R * .12, cy + R * .1, R * .92, R * .92, darker(c, .93))
    cv.ellipse(cx - R * .06, cy - R * .06, R * .86, R * .86, c)
    for dx, dy, rr in ((-.3, -.22, .26), (.25, .12, .22), (-.08, .38, .16), (.32, -.32, .13), (-.45, .2, .1)):
        cv.ellipse(cx + dx * R, cy + dy * R, rr * R, rr * R * .85, mix(c, (150, 150, 160), .45), alpha=.75)


@concept("space elevator", height=60, aspect=.35, row="back", setting="space",
         synonyms=["space tether", "orbital elevator", "space elevators"], default_color=(200, 205, 215))
def draw_space_elevator(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    c = color_of(inst)
    top = max(2.0, y - h)
    # rule: space elevator = a single ribbon cable rising from a ground anchor straight up out of frame, with a
    # climber pod halfway and an orbital station at the top: the 'endless vertical line' is the read
    cv.poly(quad(x - w * .5, y - h * .05, x + w * .5, y), L.shade(DSTEEL, 0, -1, .5))
    cv.poly([(x - w * .3, y - h * .05), (x + w * .3, y - h * .05), (x + w * .08, y - h * .14), (x - w * .08, y - h * .14)], L.shade(STEEL, 0, -.5, .8))
    cv.poly(quad(x - lw(cv, w * .025), 0, x + lw(cv, w * .025), y - h * .1), lambda px, py: mix(c, (120, 140, 180), max(0, min(1, 1 - py / max(1, y)))))
    for k, ty in enumerate((.45, .75)):
        cy = y - h * ty
        lit_ellipse(cv, L, x, cy, w * .22, h * .03, (230, 120, 40) if k == 0 else WHITE)
    sy = max(h * .06, y - h * .96)
    lit_ellipse(cv, L, x, sy, w * .5, h * .04, (210, 215, 225))
    cv.poly(quad(x - w * .9, sy - h * .01, x - w * .52, sy + h * .01), (60, 90, 170))
    cv.poly(quad(x + w * .52, sy - h * .01, x + w * .9, sy + h * .01), (60, 90, 170))


# ================================================================ animals
@concept("sauropod", height=4.5, aspect=2.0, row="mid", setting="field", animal=True, on_top=.55,
         synonyms=["diplodocus", "brontosaurus", "brachiosaurus", "apatosaurus", "long neck dinosaur", "longneck",
                   "argentinosaurus", "diplodocuses"], default_color=(120, 145, 95))
def draw_sauropod(cv, ctx, inst):
    F = Frame(cv, ctx, inst)
    base = coat_of(inst, (120, 145, 95))
    far = scale(base, .72)
    # rule: sauropod = barrel body on four pillar legs, a very long neck rising forward to a tiny head and a long
    # whip tail trailing back: the neck/tail lengths (each ~ body length) are the whole identification
    brach = inst.word in ("brachiosaurus",)
    for u in (-.42, .12):
        F.cap(u, .4, u + .01, .05, .075, far)
    F.taper([(-.45, .5), (-.75, .4), (-.95, .25), (-1.0, .12)], .1, .025, base)
    neck_top = (.62, .98) if brach else (.72, .9)
    F.taper([(.25, .55), (.45, .72), neck_top], .1, .05, base)
    F.blob([("e", -.12, .5, .42, .22), ("e", .2, .52, .16, .17)], base, fur(F, .1, 5))
    F.ell(-.12, .42, .34, .1, lighter(base, .15), lit=False, alpha=.35)        # pale belly
    for u in (-.38, .18):
        F.cap(u, .42, u + .01, .05, .08, base)
        F.ell(u + .02, .03, .09, .03, scale(base, .6))
    hx, hy = neck_top
    F.ell(hx + .06, hy + .005, .09, .05, base)
    F.dot(hx + .08, hy + .02, .015, EYE)
    F.cap(hx + .1, hy - .02, hx + .15, hy - .015, .012, scale(base, .55), lit=False)   # mouth line


# ================================================================ objects
@concept("open book", height=.12, aspect=1.9, row="front", setting="table",
         synonyms=["open books", "opened book", "book open", "open notebook"], default_color=(150, 40, 40))
def draw_open_book(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    c = color_of(inst)
    # rule: an open book = two pale pages curving up from a centre gutter, cover edge showing under them, rows of
    # grey text lines on both pages (no letters)
    cv.poly([(x - w * .5, y - h * .3), (x, y - h * .05), (x + w * .5, y - h * .3), (x + w * .5, y - h * .12), (x, y + h * .02), (x - w * .5, y - h * .12)],
            L.shade(c, 0, -.3, .9))
    page = (248, 244, 230)
    for sd in (-1, 1):
        # top edge: rises from the gutter into a soft hump then falls to the outer corner; bottom edge sags to the gutter
        top = [(x + sd * w * .48 * t, y - h * (.5 + .38 * math.sin(math.pi * min(1, t * 1.25)) * (1 - .3 * t)) - h * .12 * t) for t in [i / 10 for i in range(11)]]
        bot = [(x + sd * w * .48 * t, y - h * .08 - h * .22 * t) for t in [i / 10 for i in range(10, -1, -1)]]
        cv.poly(top + bot, lambda px, py, sd=sd: L.shade(page, sd * .15, -.5, .85))
        for k in range(5):
            yy = y - h * .55 + k * h * .085
            cv.capsule(x + sd * w * .09, yy + h * .05, x + sd * w * .42, yy - h * .02, lw(cv, h * .018, .5), (150, 150, 158))
    cv.capsule(x, y - h * .5, x, y - h * .08, lw(cv, w * .006, .5), darker(page, .7))


@concept("t shirt", height=.72, aspect=1.05, row="front", setting="studio",
         synonyms=["t-shirt", "tshirt", "tee shirt", "tee", "shirt", "sweatshirt", "hoodie", "hooded sweatshirt", "sweater",
                   "jumper", "jersey", "polo shirt", "long sleeve shirt", "pullover", "crewneck", "t shirts", "turtleneck", "turtleneck sweater"],
         plurals={"tee": "tees"}, default_color=(235, 235, 232))
def draw_tshirt(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    word = inst.word or ""
    # rule: an uncoloured garment gets a saturated default so it stands out from pale studio backdrops
    c = color_of(inst, (150, 152, 160) if word.startswith(("sweatshirt", "pullover", "crewneck")) else (70, 85, 100) if word.startswith("hood")
                 else (200, 60, 50) if word.startswith(("sweater", "jumper")) else (45, 105, 190))
    long_sl = word.startswith(("sweatshirt", "hoodie", "hooded", "sweater", "jumper", "long sleeve", "pullover", "crewneck"))
    hood = word.startswith(("hoodie", "hooded"))
    wb = getattr(inst, "worn_by", None)
    if wb is not None and inst.bound is not None and inst.bound.concept == "person":
        # rule: a worn shirt is painted over the wearer's torso (shoulders ~ 20% below the head top, hem at the hips)
        P = inst.bound
        sh, hip = P.y - P.h * .78, P.y - P.h * .5
        sw = P.h * .12
        cv.poly([(P.x - sw, sh), (P.x + sw, sh), (P.x + sw * .85, hip), (P.x - sw * .85, hip)], lambda px, py: L.shade(c, (px - P.x) / (sw * 2), 0, .9))
        for sd in (-1, 1):
            cv.poly([(P.x + sd * sw, sh), (P.x + sd * sw * 1.45, sh + P.h * (.16 if long_sl else .07)),
                     (P.x + sd * sw * 1.05, sh + P.h * (.18 if long_sl else .09)), (P.x + sd * sw * .8, sh + P.h * .04)], L.shade(c, sd * .5, 0, .8))
        cv.ellipse(P.x, sh, sw * .35, P.h * .015, darker(c, .7))
        return
    # rule: a garment alone = the flat-lay front silhouette: body, sleeves out at the shoulders, a darker neck hole;
    # hung on a wooden hanger with a soft drop shadow, ribbed collar, stitched hems and two soft fabric folds
    top, bot = y - h * .9, y
    h = h * .9
    bw = w * .3
    hook = (170, 172, 180)
    cv.capsule(x, top - h * .02, x, top - h * .1, lw(cv, w * .012, .6), hook)
    chain_pts = [(x, top - h * .1), (x + w * .02, top - h * .13), (x + w * .045, top - h * .1), (x + w * .04, top - h * .07)]
    for a_, b_ in zip(chain_pts, chain_pts[1:]):
        cv.capsule(a_[0], a_[1], b_[0], b_[1], lw(cv, w * .012, .6), hook)
    cv.poly([(x + w * .03, top + h * .06), (x + w * .5, top + h * .2), (x + w * .45, top + h * .1), (x - w * .45, top + h * .1),
             (x - w * .5, top + h * .2), (x + w * .03, top + h * .06)], (0, 0, 0), alpha=.12)
    sl_len = .62 if long_sl else .28
    for sd in (-1, 1):
        if long_sl:
            sl = [(x + sd * bw, top + h * .04), (x + sd * bw * 1.05, top + h * .3), (x + sd * w * .48, bot - h * .12),
                  (x + sd * w * .36, bot - h * .06), (x + sd * w * .5, top + h * .12)]
            sl = [(x + sd * bw * .95, top + h * .03), (x + sd * w * .44, top + h * .16), (x + sd * w * .5, top + h * sl_len + h * .25),
                  (x + sd * w * .38, top + h * sl_len + h * .27), (x + sd * bw * 1.0, top + h * .36)]
        else:
            sl = [(x + sd * bw * .95, top + h * .03), (x + sd * w * .5, top + h * .2), (x + sd * w * .42, top + h * .4), (x + sd * bw, top + h * .33)]
        cv.poly(sl, L.shade(c, sd * .4, -.2, .85))
        if long_sl:   # rule: ribbed cuffs mark a sweatshirt / sweater
            cx = x + sd * w * .44
            cv.capsule(x + sd * w * .5, top + h * sl_len + h * .25, x + sd * w * .38, top + h * sl_len + h * .27, lw(cv, h * .03), darker(c, .82))
    body = [(x - bw, top + h * .02), (x + bw, top + h * .02), (x + bw * 1.02, bot), (x - bw * 1.02, bot)]
    cv.poly([(px + w * .03, py + h * .02) for px, py in body], (0, 0, 0), alpha=.15)
    cv.poly(body, lambda px, py: L.shade(c, (px - x) / (w * 1.2), -.1 + .2 * (py - top) / h, .9))
    # soft fabric folds: two long shaded creases + a lit ridge beside each
    for sd, (fx0, fx1) in ((-1, (.55, .7)), (1, (.4, .6))):
        a0, a1 = (x + sd * bw * fx0, top + h * .3), (x + sd * bw * fx1 * .8, bot - h * .05)
        cv.capsule(a0[0], a0[1], a1[0], a1[1], lw(cv, w * .02, .5), darker(c, .86), alpha=.6)
        cv.capsule(a0[0] + w * .02, a0[1], a1[0] + w * .02, a1[1], lw(cv, w * .012, .45), lighter(c, .2), alpha=.5)
    cv.capsule(x - bw * .98, bot - h * .03, x + bw * .98, bot - h * .03, lw(cv, h * .006, .4), darker(c, .7), alpha=.7)
    if long_sl:
        cv.poly(quad(x - bw * 1.02, bot - h * .07, x + bw * 1.02, bot), darker(c, .82))
    if hood:
        cv.poly([(x - bw * .6, top + h * .02), (x - bw * .45, top - h * .02), (x + bw * .45, top - h * .02), (x + bw * .6, top + h * .02),
                 (x + bw * .25, top + h * .2), (x - bw * .25, top + h * .2)], darker(c, .75))
        cv.poly(rrect(x - bw * .55, bot - h * .38, x + bw * .55, bot - h * .14, h * .05), darker(c, .88))   # kangaroo pocket
        for sd in (-1, 1):
            cv.capsule(x + sd * bw * .15, top + h * .2, x + sd * bw * .18, top + h * .42, lw(cv, h * .012, .5), WHITE)
    else:
        cv.ellipse(x, top + h * .03, bw * .44, h * .085, darker(c, .82))      # ribbed collar band
        cv.ellipse(x, top + h * .03, bw * .36, h * .06, darker(c, .55))
        cv.ellipse(x, top + h * .01, bw * .4, h * .05, (255, 255, 255) if sum(c) < 300 else darker(c, .45), alpha=.0)
    if word.startswith(("jersey",)):
        cv.poly(quad(x - bw * .3, top + h * .35, x + bw * .3, top + h * .62), contrast(c))


def contrast(c):
    return (250, 250, 245) if sum(c) < 400 else (40, 40, 45)


@concept("post", height=1.3, aspect=.16, row="front", setting="field", on_top=1.0,
         synonyms=["wooden post", "fence post", "wood post", "pole", "wooden pole", "hitching post", "post box post",
                   "wooden stake", "stake", "pillar post"], default_color=WOOD)
def draw_post(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    c = color_of(inst)
    # rule: wooden post = a single square timber standing upright with a sunlit face, a shaded face, grain lines and
    # a cut top, half sunk into a little dirt mound
    hw = w * .5
    cv.poly(quad(x - hw, y - h, x + hw * .35, y), cyl_shade(L, c, x - hw * .3, hw))
    cv.poly(quad(x + hw * .35, y - h + h * .02, x + hw, y), L.shade(c, 1, 0, .4))
    cv.poly([(x - hw, y - h), (x + hw * .35, y - h), (x + hw, y - h + h * .02), (x - hw * .3, y - h + h * .03)], L.shade(lighter(c, .2), 0, -1, .4))
    for k in range(3):
        gx = x - hw * .6 + k * hw * .4
        cv.capsule(gx, y - h * .9, gx + hw * .05, y - h * .1, lw(cv, w * .03, .4), darker(c, .7))
    lit_ellipse(cv, L, x, y, w * 1.1, h * .03, (110, 85, 55))


@concept("telephone pole", height=9.0, aspect=.42, row="back", setting="street", on_top=.9,
         synonyms=["utility pole", "telegraph pole", "power pole", "electricity pole", "telephone poles"], default_color=(120, 82, 50))
def draw_telephone_pole(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    c = hazed(ctx, inst, color_of(inst))
    # rule: telephone pole = tall dark wooden pole with a crossbar near the top, glass insulators and wires drooping off
    # both sides of the frame
    cv.capsule(x, y, x, y - h, lw(cv, w * .07), c)
    for k, yy in enumerate((y - h * .9, y - h * .8)):
        cv.poly(quad(x - w * .5, yy - lw(cv, h * .008), x + w * .5, yy + lw(cv, h * .008)), darker(c, .85))
        for sd in (-.42, -.2, .2, .42):
            cv.ellipse(x + sd * w, yy - h * .01, lw(cv, w * .03), lw(cv, h * .008), (120, 170, 150))
            # wires sag across the frame
            ex = x + sd * w * 8
            pts = [(x + sd * w + (ex - x - sd * w) * t, yy - h * .01 + h * .06 * math.sin(math.pi * t)) for t in [i / 8 for i in range(9)]]
            outline(cv, pts, lw(cv, h * .003, .45), (40, 40, 45), closed=False)


@concept("telephone wire", height=6.5, aspect=1.35, row="mid", setting="field", on_top=.86,
         synonyms=["power line", "power lines", "telephone wires", "telephone line", "electric wire", "electrical wire",
                   "wire", "power cable", "overhead wire", "telegraph wire", "electric line"], default_color=(35, 35, 40))
def draw_telephone_wire(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    c = color_of(inst)
    # rule: a wire alone is invisible, so it is shown strung between TALL utility poles (towering over a person,
    # not fence height) whose T crossbars carry insulators; the wires sag in catenaries high against the sky.
    # The top wire sits at the on_top height so birds placed 'on' it perch right on the line
    wood = hazed(ctx, inst, (112, 78, 48))
    wy = y - h * .9
    pr = lw(cv, w * .022)
    poles = (x - w * .4, x + w * .4)
    bh = lw(cv, h * .022, 1.4)
    # rule: two crossbars (a wide upper one, a shorter lower one) so the wires hang at different heights instead of
    # overlapping into one rope; each wire has its own sag depth
    bars = ((wy, w * .14, (-.85, .85)), (wy + h * .1, w * .1, (-.8, .8)))
    for px in poles:
        cv.poly(quad(px - pr, y - h, px + pr, y), cyl_shade(L, wood, px, pr))
        for yy, bw, ins in bars:
            cv.poly(quad(px - bw, yy, px + bw, yy + bh), L.shade(darker(wood, .8), 0, -.4, .9))
            for sd in ins:
                cv.poly(quad(px + sd * bw - pr * .45, yy - lw(cv, h * .028, 1.4), px + sd * bw + pr * .45, yy),
                        (150, 200, 180))
    n = 0
    for yy, bw, ins in bars:
        for sd in ins:
            n += 1
            y0 = yy - lw(cv, h * .028, 1.4) + pr * .3
            sag = h * (.05 + .025 * n)
            a, b = poles[0] + sd * bw, poles[1] + sd * bw
            pts = [(a + (b - a) * t, y0 + sag * math.sin(math.pi * t)) for t in [i / 20 for i in range(21)]]
            outline(cv, pts, lw(cv, h * .002, .4), c, closed=False)
            for side, px in ((-1, a), (1, b)):
                ex = px + side * w * .3
                pts = [(px + (ex - px) * t, y0 + sag * math.sin(math.pi * t * .5)) for t in [i / 8 for i in range(9)]]
                outline(cv, pts, lw(cv, h * .002, .4), c, closed=False)


@concept("walkway", height=.25, aspect=3.0, row="front", setting="field", shadow=False,
         synonyms=["footpath", "stepping stones", "cobblestone", "cobblestones", "flagstones", "paving stones", "walkways"],
         default_color=(170, 165, 155))
def draw_path(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    word = inst.word or ""
    c = color_of(inst, (180, 140, 95) if word.startswith("dirt") else (175, 85, 60) if word.startswith("brick") else None)
    # rule: a path = a trapezoid on the ground narrowing toward the horizon (perspective), paved with rounded flat
    # stones in rows that shrink with distance; grass-coloured gaps between stones
    top_y = min(y - h, ctx.y0 + 2) if hasattr(ctx, "y0") else y - h
    top_y = max(top_y, y - h * 4)
    bot_w, top_w = w * .5, w * .06
    gap = mix(c, (70, 100, 50), .5) if ctx.place not in ("street", "room", "studio") else darker(c, .6)
    bend0 = lambda t: w * .12 * math.sin(t * math.pi * 1.2) * (1 - t * .5)
    ts = [k / 12 for k in range(13)]
    edge = lambda t, sd: (x + bend0(t) + sd * (bot_w + (top_w - bot_w) * t) * 1.04, y - (y - top_y) * t)
    cv.poly([edge(t, -1) for t in ts] + [edge(t, 1) for t in ts[::-1]], gap)
    if word.startswith(("dirt", "trail", "gravel")):
        cv.poly([(x - bot_w * .92, y), (x + bot_w * .92, y), (x + top_w * .9, top_y), (x - top_w * .9, top_y)], L.shade(c, 0, -1, .6))
        return
    # rule: rows of FLAT irregular flagstones (top faces, not domes), spaced by true perspective - the nearest row
    # is the tallest and rows shrink toward the horizon (inverted spacing piled the stones up into a pyramid); a
    # gentle S-curve sends the path off into the distance
    rows = 9
    rng = inst.rng
    bend = lambda t: w * .12 * math.sin(t * math.pi * 1.2) * (1 - t * .5)
    for r_ in range(rows):
        t0, t1 = 1 - (1 - r_ / rows) ** 1.7, 1 - (1 - (r_ + 1) / rows) ** 1.7
        ya, yb = y - (y - top_y) * t0, y - (y - top_y) * t1
        wa = bot_w + (top_w - bot_w) * t0
        wb = bot_w + (top_w - bot_w) * t1
        ca, cb = x + bend(t0), x + bend(t1)
        n = 3 if r_ % 2 == 0 else 2
        for k in range(n):
            u0, u1 = k / n + .03, (k + 1) / n - .03
            j0, j1 = rng.uniform(-.02, .02), rng.uniform(-.02, .02)
            gy = (ya - yb) * .1
            pts = [(ca - wa + 2 * wa * (u0 + j0), ya - gy), (ca - wa + 2 * wa * (u1 + j1), ya - gy),
                   (cb - wb + 2 * wb * (u1 + j1), yb + gy), (cb - wb + 2 * wb * (u0 + j0), yb + gy)]
            tone = scale(c, rng.uniform(.88, 1.08))
            cv.poly([(px, py + max(.6, (ya - yb) * .12)) for px, py in pts], darker(tone, .62))
            cv.poly(pts, lambda px, py, tone=tone: L.shade(mix(tone, lighter(tone, .2), noise(px * .2, py * .2, 4) * .6), 0, -1, .6))


@concept("basketball hoop", height=3.4, aspect=.55, row="mid", setting="field", on_top=.68,
         synonyms=["hoop", "basketball net", "basketball basket", "basketball goal", "basketball hoops", "netball hoop", "hoops"],
         default_color=(235, 95, 30))
def draw_hoop(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    c = color_of(inst)
    f = facing(inst)
    # rule: basketball hoop = grey pole arching over to a white backboard with a red target square, orange rim and a
    # white string net hanging below the rim
    px = x - f * w * .35
    cv.capsule(px, y, px, y - h * .82, lw(cv, w * .05), DSTEEL)
    cv.capsule(px, y - h * .8, x - f * w * .05, y - h * .8, lw(cv, w * .04), DSTEEL)
    bx = x - f * w * .02
    cv.poly(quad(bx - w * .32, y - h, bx + w * .32, y - h * .68), L.shade(WHITE, 0, 0, 1))
    outline(cv, quad(bx - w * .32, y - h, bx + w * .32, y - h * .68), lw(cv, w * .02), (200, 40, 40))
    outline(cv, quad(bx - w * .12, y - h * .9, bx + w * .12, y - h * .76), lw(cv, w * .02), (200, 40, 40))
    ry = y - h * .7
    rx = x + f * w * .15
    cv.poly([(rx - w * .22, ry), (rx + w * .22, ry), (rx + w * .13, ry + h * .17), (rx - w * .13, ry + h * .17)], WHITE, alpha=.8)
    for k in range(4):
        t = k / 3
        cv.capsule(rx - w * .22 + w * .44 * t, ry, rx - w * .13 + w * .26 * (1 - t), ry + h * .17, lw(cv, w * .012, .45), (180, 180, 185))
    cv.ellipse(rx, ry, w * .23, h * .025, c)
    cv.ellipse(rx, ry, w * .18, h * .014, (60, 40, 30))


@concept("trampoline", height=.9, aspect=2.6, row="front", setting="field", on_top=.75,
         synonyms=["trampolines", "trampoline park"], default_color=(40, 110, 210))
def draw_trampoline(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    c = color_of(inst)
    # rule: trampoline = a wide black mat ellipse seen from slightly above, ringed by a thick coloured safety pad,
    # on bent steel legs
    my = y - h * .72
    for d in (-.38, -.12, .12, .38):
        cv.capsule(x + d * w, my, x + d * w * 1.05, y, lw(cv, w * .012), STEEL)
    cv.capsule(x - w * .4, y - h * .05, x + w * .4, y - h * .05, lw(cv, w * .008), DSTEEL)
    cv.ellipse(x, my, w * .5, h * .3, L.shade(c, 0, -1, .5))
    cv.ellipse(x, my + h * .04, w * .5, h * .28, darker(c, .7))
    cv.ellipse(x, my, w * .43, h * .22, (30, 30, 34))
    cv.ellipse(x - w * .1, my - h * .06, w * .15, h * .05, (60, 60, 66), alpha=.6)


@concept("napkin", height=.05, aspect=2.4, row="front", setting="table",
         synonyms=["serviette", "paper napkin", "cloth napkin", "napkins", "folded napkin", "table napkin"], default_color=(240, 238, 232))
def draw_napkin(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    c = color_of(inst)
    # rule: napkin = a soft folded cloth seen from slightly above (a low parallelogram) whose front edge shows the
    # stacked fold layers, with a fork and knife laid on it: the cutlery is what says 'napkin' rather than 'paper'
    hh = h * .7
    sk = w * .12
    pts = [(x - w * .5 + sk, y - hh), (x + w * .46, y - hh), (x + w * .46 - sk, y), (x - w * .5, y)]
    cv.poly([(px + w * .02, py + h * .08) for px, py in pts], (0, 0, 0), alpha=.18)
    cv.poly(pts, lambda px, py: L.shade(c, (px - x) / w * .5, -.7 + (py - y + hh) / hh * .3, .75))
    # rule: three stacked fold layers along the front edge, each a slightly darker band = folded fabric
    for k in range(3):
        y0 = y + k * h * .045
        cv.poly([(x - w * .5 + k * w * .01, y0), (x + w * .46 - sk - k * w * .01, y0),
                 (x + w * .46 - sk - k * w * .01, y0 + h * .045), (x - w * .5 + k * w * .01, y0 + h * .045)], darker(c, .9 - k * .06))
    # soft diagonal fold crease
    cv.capsule(x - w * .5 + sk * .5 + w * .1, y - hh * .5, x + w * .46 - sk * .5 - w * .06, y - hh * .5, lw(cv, h * .02, .4), darker(c, .88))
    # cutlery on top: a fork and a knife side by side, along the napkin
    # rule: cutlery darker than a pale napkin (and lighter than a dark one) so it never melts into the cloth
    steel = (120, 126, 138) if sum(c) > 560 else (205, 208, 215)
    for k, kind in enumerate(("fork", "knife")):
        cy = y - hh * (.66 - k * .32)
        x0, x1 = x - w * .34 + (k * sk * .3), x + w * .3 - (k * sk * .3)
        cv.capsule(x0, cy + h * .04, x1, cy + h * .04, lw(cv, h * .05, .6), (0, 0, 0), alpha=.3)
        cv.capsule(x0, cy, x0 + (x1 - x0) * .45, cy, lw(cv, h * .06, .8), L.shade(steel, 0, -.6, .8))
        if kind == "fork":
            cv.capsule(x0 + (x1 - x0) * .45, cy, x0 + (x1 - x0) * .7, cy, lw(cv, h * .035, .6), L.shade(steel, 0, -.6, .8))
            cv.poly(quad(x0 + (x1 - x0) * .7, cy - h * .07, x0 + (x1 - x0) * .76, cy + h * .07), L.shade(steel, 0, -.6, .8))
            for t in (-.06, -.02, .02, .06):
                cv.capsule(x0 + (x1 - x0) * .76, cy + h * t, x1, cy + h * t, lw(cv, h * .012, .4), L.shade(steel, 0, -.6, .8))
        else:
            cv.poly([(x0 + (x1 - x0) * .45, cy - h * .04), (x1 - w * .02, cy - h * .06), (x1, cy - h * .02),
                     (x0 + (x1 - x0) * .45, cy + h * .03)], L.shade(lighter(steel, .2), 0, -.6, .8))


@concept("marina", height=4.0, aspect=2.6, row="mid", setting="water", on_top=.3,
         synonyms=["harbour", "boat dock", "dock", "pier", "jetty", "wharf", "boardwalk", "docks", "piers", "harbor dock", "quay"],
         default_color=(150, 105, 62))
def draw_marina(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    word = inst.word or ""
    c = hazed(ctx, inst, color_of(inst))
    # rule: marina = a wooden pier on posts running across the water with several white sailboats moored along it,
    # masts sticking up: many masts in a row is what says 'marina'. A plain pier/dock drops the boats.
    deck = y - h * .25
    cv.poly(quad(x - w * .5, deck, x + w * .5, deck + h * .07), L.shade(c, 0, -1, .5))
    cv.poly(quad(x - w * .5, deck + h * .07, x + w * .5, deck + h * .1), darker(c, .65))
    for k in range(9):
        px = x - w * .48 + k * w * .12
        cv.poly(quad(px - w * .008, deck + h * .1, px + w * .008, y), darker(c, .55))
    for k in range(10):
        bx = x - w * .45 + k * w * .1
        cv.capsule(bx, deck, bx, deck + h * .07, lw(cv, w * .002, .35), darker(c, .75))
    if word.startswith(("pier", "jetty", "wharf", "boardwalk", "quay")):
        return
    boats = 4
    for k in range(boats):
        bx = x - w * .36 + k * w * .24
        by = deck - h * .04
        hull = (245, 245, 242) if k % 3 else (40, 70, 140)
        bl = w * .095
        cv.poly([(bx - bl, by - h * .12), (bx + bl * 1.1, by - h * .12), (bx + bl * .8, by), (bx - bl * .85, by)], L.shade(hull, 0, -.2, .9))
        cv.poly(quad(bx - bl * .4, by - h * .19, bx + bl * .3, by - h * .12), L.shade((235, 235, 235), 0, -.5, .8))
        mh = h * (.8 + .12 * (k % 2))
        cv.capsule(bx, by - h * .12, bx, by - mh, lw(cv, w * .004, .5), (210, 210, 215))
        cv.poly([(bx + w * .006, by - mh + h * .05), (bx + w * .07, by - h * .2), (bx + w * .006, by - h * .2)], (250, 250, 250), alpha=.9)


@concept("calculator", height=.16, aspect=.68, row="front", setting="table",
         synonyms=["pocket calculator", "calculators", "adding machine"], default_color=(60, 62, 70))
def draw_calculator(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    c = color_of(inst)
    # rule: calculator = upright dark slab, a pale green display strip on top, a grid of keys (4x5) with one orange
    # key column on the right
    cv.poly(rrect(x - w * .5, y - h, x + w * .5, y, w * .08), L.shade(c, 0, 0, 1))
    cv.poly(rrect(x - w * .4, y - h * .92, x + w * .4, y - h * .74, w * .03), (170, 200, 160))
    cv.poly(quad(x + w * .05, y - h * .86, x + w * .32, y - h * .8), (60, 80, 60))
    for r_ in range(5):
        for k in range(4):
            kx = x - w * .36 + k * w * .24
            ky = y - h * .64 + r_ * h * .125
            col = (240, 140, 40) if k == 3 else (225, 225, 228) if r_ > 0 else (150, 152, 160)
            cv.poly(rrect(kx - w * .085, ky - h * .045, kx + w * .085, ky + h * .045, w * .02), L.shade(col, 0, -.3, .9))


@concept("rocking chair", height=1.05, aspect=.9, row="front", setting="room", on_top=.48,
         synonyms=["rocking chairs", "rocker"], default_color=(150, 95, 50))
def draw_rocking_chair(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    c = color_of(inst)
    f = facing(inst)
    X = lambda d: x + f * d
    t = lw(cv, w * .035)
    # rule: rocking chair = side-view chair whose legs stand on two long curved rockers (the curve is the signature),
    # with a tall spindle back tilted back
    rock = [(X(-w * .5 + w * i / 10), y - h * .08 * (1 - math.sin(math.pi * i / 10)) - h * .01) for i in range(11)]
    outline(cv, rock, lw(cv, w * .04), darker(c, .8), closed=False)
    seat = y - h * .46
    for d in (-.3, .25):
        cv.capsule(X(w * d), seat, X(w * d * 1.1), y - h * .06, t, c)
    cv.poly(quad(X(-w * .36), seat - h * .04, X(w * .32), seat + h * .02), L.shade(c, 0, -1, .5))
    bx0 = X(-w * .34)
    cv.capsule(bx0, seat, X(-w * .46), y - h, t, c)
    cv.capsule(X(-w * .2), seat, X(-w * .3), y - h * .97, t * .9, c)
    for k in range(3):
        tt = .3 + k * .25
        cv.capsule(X(-w * (.34 + .12 * tt)), seat - (seat - (y - h)) * tt, X(-w * (.2 + .1 * tt)), seat - (seat - (y - h * .97)) * tt, t * .7, darker(c, .85))
    cv.capsule(X(-w * .4), y - h * .72, X(w * .25), y - h * .66, t * .9, c)   # arm rest
    cv.capsule(X(w * .25), y - h * .66, X(w * .25), seat, t * .8, c)


@concept("graduation cap", height=.12, aspect=1.6, row="front", setting="table",
         synonyms=["mortarboard", "grad cap", "graduation hat", "square academic cap", "graduation caps"], default_color=(25, 25, 30))
def draw_grad_cap(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    c = color_of(inst)
    gold = (236, 186, 52)
    # rule: mortarboard = flat square board seen at an angle (a wide rhombus with a visible edge thickness) on a
    # rounded skull cap, a button in the centre and a gold tassel cord falling over one corner into a fringed end
    cv.ellipse(x, y - h * .02, w * .3, h * .08, (0, 0, 0), alpha=.2)
    skull = [(x - w * .29, y - h * .5)] + [(x - w * .29 * math.cos(i * math.pi / 12), y - h * .08 + h * .1 * math.sin(i * math.pi / 12)) for i in range(13)] + [(x + w * .29, y - h * .5)]
    cv.poly(skull, cyl_shade(L, lighter(c, .08), x - w * .06, w * .3))
    top = y - h * .58
    th = max(h * .07, U(cv) * 1.5)
    # board edge thickness (front two faces), then the top face with a soft sheen toward the light
    cv.poly([(x - w * .5, top), (x, top + h * .4), (x, top + h * .4 + th), (x - w * .5, top + th)], L.shade(c, -.5, .3, .6))
    cv.poly([(x + w * .5, top), (x, top + h * .4), (x, top + h * .4 + th), (x + w * .5, top + th)], L.shade(c, .5, .3, .6))
    board = [(x - w * .5, top), (x, top - h * .4), (x + w * .5, top), (x, top + h * .4)]
    cv.poly(board, lambda px, py: L.shade(lighter(c, .12), -.25 * (px - x) / w - .15, -.9, .5 + .25 * (1 - abs(px - x) / (w * .5))))
    cv.poly([(x - w * .32, top - h * .08), (x - w * .06, top - h * .3), (x + w * .02, top - h * .27), (x - w * .26, top - h * .04)],
            lighter(c, .3), alpha=.35)
    # tassel: cord from the button to the right corner, then hanging, ending in a fringed tuft
    cv.capsule(x, top, x + w * .47, top + h * .02, lw(cv, h * .035, .6), darker(gold, .85))
    cv.ellipse(x, top, w * .035, h * .055, L.shade(gold, 0, -.6, .8))
    cv.capsule(x + w * .47, top + h * .02, x + w * .46, top + h * .28, lw(cv, h * .035, .6), gold)
    cv.ellipse(x + w * .46, top + h * .28, w * .02, h * .04, darker(gold, .8))
    cv.poly([(x + w * .44, top + h * .3), (x + w * .48, top + h * .3), (x + w * .5, top + h * .52), (x + w * .42, top + h * .52)],
            lambda px, py: L.shade(gold, (px - x - w * .46) / (w * .05), 0, .8))
    for k in range(4):
        fx = x + w * (.425 + k * .023)
        cv.capsule(fx, top + h * .38, fx, top + h * .52, lw(cv, w * .003, .4), darker(gold, .75))


@concept("diploma", height=.08, aspect=3.2, row="front", setting="table",
         synonyms=["diplomas", "rolled diploma", "scroll", "scrolls", "certificate scroll", "parchment scroll"], default_color=(245, 238, 215))
def draw_diploma(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    c = color_of(inst)
    # rule: diploma = a rolled cream paper tube lying sideways, tied in the middle with a red ribbon bow
    cv.poly(rrect(x - w * .5, y - h, x + w * .5, y, h * .5), lambda px, py: L.shade(c, 0, -1 + 2 * (py - (y - h)) / max(1, h), .7))
    cv.ellipse(x + w * .48, y - h * .5, h * .25, h * .5, darker(c, .85))
    cv.ellipse(x + w * .48, y - h * .5, h * .12, h * .25, darker(c, .6))
    cv.poly(quad(x - w * .06, y - h * 1.02, x + w * .06, y + h * .02), (200, 30, 40))
    cv.poly([(x, y - h * .5), (x - w * .14, y + h * .4), (x - w * .06, y + h * .55)], (200, 30, 40))
    cv.poly([(x, y - h * .5), (x + w * .14, y + h * .4), (x + w * .06, y + h * .55)], (200, 30, 40))


@concept("ashtray", height=.05, aspect=2.6, row="front", setting="table",
         synonyms=["ash tray", "ashtrays"], default_color=(150, 175, 190))
def draw_ashtray(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    c = color_of(inst)
    hh = max(h, U(cv) * 3)
    ry = w * .2                     # rule: the dish is seen from above-side, so its top is a fairly open ellipse
    cy = y - hh * .8
    # rule: ashtray = a shallow round dish (low thick wall, not a deep bowl) with U-shaped cigarette notches in the
    # rim, grey ash and stubbed-out butts inside, and one lit cigarette resting in a notch trailing smoke
    cv.ellipse(x, y - hh * .35, w * .5, ry, cyl_shade(L, lighter(c, .1), x - w * .2, w * .6))
    cv.poly(quad(x - w * .5, cy, x + w * .5, y - hh * .35), cyl_shade(L, lighter(c, .1), x - w * .2, w * .6))
    cv.ellipse(x, cy, w * .5, ry, L.shade(lighter(c, .25), 0, -1, .5))
    cv.ellipse(x, cy + ry * .06, w * .38, ry * .72, darker(c, .62))
    cv.ellipse(x, cy + ry * .12, w * .34, ry * .6, lambda px, py: mix((120, 118, 115), (165, 162, 158), noise(px * .3, py * .3, 5)))
    # notches: dark U cut-outs at left, right and back of the rim
    for ax, ay in ((-.44, 0), (.44, 0), (0, -.86)):
        nx_, ny_ = x + ax * w, cy + ay * ry
        cv.ellipse(nx_, ny_, w * .045, ry * .16, darker(c, .45))
    # stubbed butts in the ash
    for bx, by, a in ((-.1, .25, .4), (.12, .35, -.3)):
        px, py = x + bx * w, cy + by * ry
        cv.capsule(px - w * .06, py - w * .06 * a, px + w * .06, py + w * .06 * a, lw(cv, ry * .07, .6), (220, 150, 70))
    # lit cigarette resting in the right notch
    r = lw(cv, ry * .075, .8)
    ax_, ay_ = x + w * .44, cy
    bx_, by_ = x + w * .12, cy + ry * .3
    cv.capsule(ax_ + w * .1, ay_ - ry * .12, bx_, by_, r, (246, 244, 238))
    cv.capsule(ax_ + w * .1, ay_ - ry * .12, ax_ + w * .03, ay_ - ry * .04, r, (220, 150, 70))
    cv.ellipse(bx_, by_, r * 1.1, r * 1.1, (240, 100, 40))
    pts = [(bx_ + math.sin(t * 7) * w * .03, by_ - t * w * .55) for t in [i / 12 for i in range(13)]]
    outline(cv, pts, lw(cv, r * .7, .5), (225, 225, 232), closed=False, alpha=.6)


@concept("cigarette", height=.03, aspect=7.0, row="front", setting="table",
         synonyms=["cigarettes", "cigar", "cigars", "cigarrette", "smoke", "joint"], default_color=(245, 243, 238))
def draw_cigarette(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    # rule: only the words cigar/cigars draw a cigar ("cigarette" also starts with "cigar")
    cigar = (inst.word or "") in ("cigar", "cigars")
    c = color_of(inst, (120, 75, 40) if cigar else None)
    r = max(h * (.5 if cigar else .32), U(cv) * 1.2)
    cy = y - r
    # rule: cigarette = THIN white paper stick (long and slender, unlike a fat brown cigar) with an orange cork filter
    # on one end, a grey ash cap and glowing ember on the other, and a thin rising smoke curl
    x0, x1 = x - w * .5, x + w * .3
    cv.capsule(x0, cy, x1, cy, r, lambda px, py: L.shade(c, 0, (py - cy) / r, .9))
    if not cigar:
        cv.capsule(x0, cy, x0 + w * .22, cy, r, lambda px, py: L.shade(mix((220, 150, 70), (190, 120, 50), noise(px * .8, py * .8, 3)), 0, (py - cy) / r, .9))
        cv.poly(quad(x0 + w * .22, cy - r, x0 + w * .225, cy + r), (200, 170, 120))
        cv.capsule(x1 - w * .02, cy, x1 + w * .03, cy, r, (130, 128, 125))
    else:
        cv.poly(quad(x - w * .2, cy - r, x - w * .1, cy + r), (200, 40, 40))
    cv.ellipse(x1 + w * .04, cy, r * .8, r, (240, 90, 30))
    cv.ellipse(x1 + w * .045, cy, r * .45, r * .55, (255, 200, 80))
    pts = [(x1 + w * .05 + math.sin(t * 6) * w * .05, cy - r - t * w * .7) for t in [i / 12 for i in range(13)]]
    outline(cv, pts, lw(cv, r * .45, .5), (215, 215, 222), closed=False, alpha=.6)


@concept("jungle gym", height=2.2, aspect=1.6, row="mid", setting="park", on_top=.95,
         synonyms=["climbing frame", "monkey bars", "playground", "play structure", "jungle gyms", "playground equipment"],
         default_color=(220, 60, 50))
def draw_jungle_gym(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    c = color_of(inst)
    # rule: jungle gym = a cube lattice of coloured metal bars (3 bays wide, 2 storeys) with a yellow slide off one
    # side; the grid of bars is the read
    t = lw(cv, w * .018)
    x0, x1, top = x - w * .34, x + w * .34, y - h
    dx, dy = w * .1, -h * .08
    cols = [x0 + (x1 - x0) * k / 3 for k in range(4)]
    rows = [y, y - h * .5, top - dy]
    for px in cols:   # back frame
        cv.capsule(px + dx, y + dy, px + dx, rows[2] + dy, t * .8, darker(c, .7))
    for ry in rows[1:]:
        cv.capsule(x0 + dx, ry + dy, x1 + dx, ry + dy, t * .8, darker(c, .7))
    for px in (x0, x1):
        for ry in rows[1:]:
            cv.capsule(px, ry, px + dx, ry + dy, t * .8, darker(c, .85))
    for px in cols:
        cv.capsule(px, y, px, rows[2], t, c)
    for ry in rows[1:]:
        cv.capsule(x0, ry, x1, ry, t, (40, 110, 200))
    for k in range(1, 6):   # monkey-bar rungs on top
        rx = x0 + (x1 - x0) * k / 6
        cv.capsule(rx, rows[2], rx + dx, rows[2] + dy, t * .7, (240, 200, 40))
    cv.poly([(x1, rows[1]), (x1 + w * .05, rows[1] - h * .03), (x + w * .5, y - h * .02), (x + w * .44, y)], L.shade((245, 200, 40), .3, -.6, .7))


@concept("island", height=3.0, aspect=2.8, row="mid", setting="water", on_top=.5,
         synonyms=["sandy island", "desert island", "tropical island", "deserted island", "islet", "islands", "atoll"],
         default_color=(235, 210, 150))
def draw_island(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    c = hazed(ctx, inst, color_of(inst))
    # rule: island = a low sand mound surrounded by water, a pale foam ring at the waterline, one leaning palm tree
    cv.ellipse(x, y - h * .02, w * .54, h * .14, (120, 200, 210), alpha=.8)
    cv.poly(arc_pts(x, y, w * .48, h * .45, math.pi, 2 * math.pi, 18), lambda px, py: L.shade(c, (px - x) / w, -.8, .6))
    cv.ellipse(x, y - h * .01, w * .48, h * .05, lighter(c, .3))
    tx, ty = x + w * .05, y - h * .4
    top = (tx + w * .12, y - h * 1.0)
    pts = [(tx + (top[0] - tx) * t * t, ty + (top[1] - ty) * t) for t in [i / 6 for i in range(7)]]
    outline(cv, pts, lw(cv, w * .018), (130, 90, 55), closed=False)
    for a in (-2.6, -2.0, -1.3, -.6, 0.1):
        ex, ey = top[0] + math.cos(a) * w * .16, top[1] + math.sin(a) * h * .25 + h * .12
        mx, my = top[0] + math.cos(a) * w * .09, top[1] + math.sin(a) * h * .2 - h * .02
        cv.poly([top, (mx, my - h * .04), (ex, ey), (mx, my + h * .03)], L.shade((60, 150, 60), math.cos(a), math.sin(a), .7))


@concept("wave", height=3.0, aspect=1.5, row="mid", setting="water", on_top=.9,
         synonyms=["tidal wave", "big wave", "giant wave", "ocean wave", "tsunami", "waves", "breaking wave", "great wave",
                   "huge wave", "wave crest"], default_color=(30, 90, 160))
def draw_wave(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    c = color_of(inst)
    f = facing(inst)
    X = lambda d: x + f * d
    # rule: a wave = a tall wall of water rising from the back and curling forward over a hollow, white foam fingers
    # along the lip and spray: the curl (Hokusai) is what makes it 'a wave' and not a blue hill
    body = [(X(-w * .5), y)]
    for i in range(13):
        t = i / 12
        body.append((X(-w * .5 + w * .7 * t), y - h * (.15 + .85 * math.sin(t * math.pi * .5) ** 1.5)))
    curl_c = (X(w * .22), y - h * .7)
    R = h * .3
    for i in range(10):
        a = -math.pi / 2 + math.pi * 1.2 * i / 9
        body.append((curl_c[0] + f * math.cos(a) * R, curl_c[1] + math.sin(a) * R))
    body += [(X(w * .1), y - h * .45), (X(w * .2), y - h * .2), (X(w * .5), y)]
    cv.poly(body, lambda px, py: L.shade(mix(c, (90, 170, 210), max(0, min(1, (y - py) / h * .7))), f * .3, -.4, .8))
    cv.ellipse(X(w * .22), y - h * .56, R * .55, R * .5, darker(c, .6))
    for i in range(9):   # foam fingers
        a = -math.pi * .6 + math.pi * 1.25 * i / 8
        fx, fy = curl_c[0] + f * math.cos(a) * R * 1.05, curl_c[1] + math.sin(a) * R * 1.05
        cv.ellipse(fx, fy, R * .2, R * .15, WHITE)
    for i in range(7):
        sx = X(-w * .45 + w * .14 * i)
        cv.ellipse(sx, y - h * .04, w * .09, h * .05, WHITE, alpha=.85)
    for i in range(5):
        cv.ellipse(X(w * .3 + i * w * .04), y - h * (.95 - i * .05), R * .08, R * .08, WHITE, alpha=.8)


@concept("bust", height=.7, aspect=.75, row="front", setting="studio", on_top=1.0,
         synonyms=["marble bust", "bronze bust", "busts", "statue bust", "greek bust", "roman bust", "bust sculpture"],
         default_color=(232, 228, 218))
def draw_bust(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    c = color_of(inst, (170, 120, 60) if (inst.word or "").startswith("bronze") else None)
    # rule: a bust = head, neck and the top of the shoulders carved in one stone colour on a turned round socle over a
    # square block; classical busts get curly hair and a full beard (blank eyes, no colour) - that is what names it
    # sculpture, not person. Every part is shaded as a rounded solid (puffed chest, lit cranium, soft occlusion
    # under the jaw) with faint marble veins, so it reads as polished stone
    vein = darker(c, .82)

    def marble(sh):
        def f(px, py):
            b = sh(px, py)
            k = abs(math.sin(px * .045 + py * .08 + noise(px * .06, py * .04, 5) * 5))
            return mix(b, vein, .35) if k < .05 else b
        return f
    cv.ellipse(x + w * .04, y - h * .01, w * .36, h * .03, (0, 0, 0), alpha=.25)
    # square block + turned socle
    lit_box(cv, L, x - w * .26, y - h * .1, x + w * .2, y, w * .06, darker(c, .92))
    soc = [(y - h * .1, w * .2), (y - h * .12, w * .2), (y - h * .14, w * .14), (y - h * .17, w * .12), (y - h * .19, w * .16), (y - h * .21, w * .16)]
    left = [(x - r, yy) for yy, r in soc]
    right = [(x + r, yy) for yy, r in reversed(soc)]
    cv.poly(left + right, lambda px, py: L.shade(c, max(-1, min(1, (px - x) / (w * .2))), 0, .8))
    # shoulders / chest: a puffed rounded mass
    chest = [(x - w * .5, y - h * .2), (x - w * .46, y - h * .34), (x - w * .34, y - h * .43), (x - w * .14, y - h * .48),
             (x + w * .14, y - h * .48), (x + w * .34, y - h * .43), (x + w * .46, y - h * .34), (x + w * .5, y - h * .2)]
    cv.poly(chest, marble(__import__("pydraw.concepts.objects4", fromlist=["puff"]).puff(L, c, x - w * .05, y - h * .3, w * .55, h * .25)))
    # neck with a soft shadow under the jaw
    cv.poly(quad(x - w * .1, y - h * .6, x + w * .1, y - h * .44), lambda px, py: L.shade(c, (px - x) / (w * .12), 0, .8))
    hy = y - h * .72
    cv.ellipse(x, y - h * .56, w * .11, h * .03, darker(c, .7), alpha=.6)
    lit_ellipse(cv, L, x, hy, w * .2, h * .16, c)
    for k in range(9):   # curls, each a lit little ball
        a = math.pi * .95 + k * math.pi * 1.1 / 8
        lit_ellipse(cv, L, x + math.cos(a) * w * .19, hy - h * .03 + math.sin(a) * h * .14, w * .055, h * .045, darker(c, .94))
    beard = [(x - w * .17, hy + h * .01), (x + w * .17, hy + h * .01), (x + w * .13, hy + h * .17), (x, hy + h * .24), (x - w * .13, hy + h * .17)]
    cv.poly(beard, L.shade(darker(c, .9), 0, .3, .9))
    for k in range(5):   # beard curls
        lit_ellipse(cv, L, x - w * .12 + k * w * .06, hy + h * (.09 + .05 * (k % 2)), w * .04, h * .035, darker(c, .86))
    face = [(x - w * .13, hy - h * .08), (x + w * .13, hy - h * .08), (x + w * .14, hy + h * .015), (x - w * .14, hy + h * .015)]
    cv.poly(face, lambda px, py: L.shade(c, (px - x) / (w * .3), -.2, .95))
    for sd in (-1, 1):
        # rule: soft blank eye sockets only - drawn brows + sockets read as spectacles at this size
        cv.ellipse(x + sd * w * .065, hy - h * .035, w * .03, h * .014, darker(c, .65))
    cv.poly([(x, hy - h * .04), (x + w * .03, hy + h * .01), (x - w * .01, hy + h * .012)], darker(c, .72))   # nose
    cv.capsule(x - w * .05, hy + h * .04, x + w * .05, hy + h * .04, lw(cv, h * .008, .5), darker(c, .55))   # mouth
    sx = 1 if L.d[0] >= 0 else -1
    cv.ellipse(x + sx * w * .08, hy - h * .1, w * .05, h * .03, (255, 255, 255), alpha=.4)       # polished glint


@concept("garbage bag", height=.7, aspect=.85, row="front", setting="street",
         synonyms=["trash bag", "bin bag", "garbage bags", "trash bags", "rubbish bag", "bag of garbage", "bag of trash",
                   "black garbage bag", "refuse sack"], default_color=(30, 30, 34))
def draw_garbage_bag(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    c = color_of(inst)
    # rule: garbage bag = a slumped plastic sack: wide flat-bottomed lumpy body narrowing to a gathered neck, two
    # big floppy tie ears on top, crease lines and white glossy streaks (plastic). Taller than wide so it is not a ball
    sack = [(x - w * .5, y - h * .06), (x - w * .48, y - h * .3), (x - w * .4, y - h * .52), (x - w * .22, y - h * .68), (x - w * .08, y - h * .74),
            (x + w * .08, y - h * .74), (x + w * .24, y - h * .66), (x + w * .42, y - h * .5), (x + w * .5, y - h * .28), (x + w * .48, y - h * .05),
            (x + w * .3, y), (x - w * .3, y)]
    cv.poly(sack, puff(L, c, x - w * .05, y - h * .4, w * .55, h * .45))
    cv.poly([(x - w * .08, y - h * .73), (x + w * .08, y - h * .73), (x + w * .05, y - h * .82), (x - w * .05, y - h * .82)], L.shade(c, 0, 0, 1))
    cv.poly([(x - w * .03, y - h * .8), (x - w * .34, y - h * .98), (x - w * .3, y - h * .86), (x - w * .1, y - h * .78)], L.shade(c, -.5, -.6, .6))
    cv.poly([(x + w * .03, y - h * .8), (x + w * .3, y - h * 1.0), (x + w * .32, y - h * .88), (x + w * .1, y - h * .78)], L.shade(c, .5, -.6, .6))
    for u0, v0, u1, v1 in ((-.15, .7, -.32, .2), (.12, .68, .28, .25), (0, .7, -.02, .3)):
        cv.capsule(x + u0 * w, y - v0 * h, x + u1 * w, y - v1 * h, lw(cv, w * .015, .4), darker(c, .55))
    for u0, v0, u1, v1 in ((-.36, .45, -.3, .22), (.2, .6, .3, .42), (-.1, .55, -.06, .45)):
        cv.capsule(x + u0 * w, y - v0 * h, x + u1 * w, y - v1 * h, lw(cv, w * .022, .5), (215, 220, 230), alpha=.75)


@concept("old fashioned", height=.12, aspect=1.0, row="front", setting="table",
         synonyms=["old fashioned cocktail", "old-fashioned", "whiskey glass", "glass of whiskey", "whiskey", "whisky",
                   "bourbon", "scotch", "rocks glass", "negroni"], default_color=(200, 110, 40))
def draw_old_fashioned(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    c = color_of(inst)
    # rule: old fashioned = short heavy rocks tumbler (an open ellipse rim = round glass, not a mug: no handle), amber
    # spirit seen THROUGH the glass, one big clear ice cube poking above the liquid, a curled orange peel hooked over
    # the rim and a red cherry; a thick clear glass base with bright vertical glints
    gw = w * .42
    ry = h * .1
    rim, base = y - h * .92 + ry, y - ry * .6
    glass = (210, 226, 236)
    cv.ellipse(x, y - ry * .5, gw * 1.05, ry * .9, (0, 0, 0), alpha=.18)
    # back wall of the glass
    cv.ellipse(x, rim, gw, ry, mix(glass, (255, 255, 255), .2), alpha=.45)
    ly = y - h * .55
    # liquid body, with a lighter surface ellipse
    cv.poly(quad(x - gw * .94, ly, x + gw * .94, base - h * .14), lambda px, py: mix(c, darker(c, .62), (py - ly) / (h * .45) * .7 + .3 * max(0, (px - x) / gw)))
    cv.ellipse(x, base - h * .14, gw * .94, ry * .85, lambda px, py: L.shade(darker(c, .7), (px - x) / gw, 0, .7))
    # ice cube: pale cube with two faces, half submerged
    ix, iy, s_ = x - gw * .15, ly - h * .02, gw * .55
    cv.poly([(ix - s_ * .5, iy - s_ * .35), (ix + s_ * .25, iy - s_ * .5), (ix + s_ * .55, iy - s_ * .2), (ix - s_ * .2, iy - s_ * .05)], (238, 246, 252), alpha=.85)
    cv.poly([(ix - s_ * .5, iy - s_ * .35), (ix - s_ * .2, iy - s_ * .05), (ix - s_ * .2, iy + s_ * .45), (ix - s_ * .5, iy + s_ * .25)], (205, 225, 240), alpha=.75)
    cv.poly([(ix - s_ * .2, iy - s_ * .05), (ix + s_ * .55, iy - s_ * .2), (ix + s_ * .55, iy + s_ * .3), (ix - s_ * .2, iy + s_ * .45)], mix(c, (240, 245, 250), .55), alpha=.8)
    cv.ellipse(x, ly, gw * .94, ry * .85, lighter(c, .35), alpha=.55)
    # glass walls: front sides, thick base and rim
    cv.poly(quad(x - gw, rim, x + gw, base), glass, alpha=.07)
    cv.poly(quad(x - gw, base - h * .14, x + gw, base), mix(glass, (255, 255, 255), .3), alpha=.6)
    cv.ellipse(x, base, gw, ry, mix(glass, (255, 255, 255), .2), alpha=.7)
    for sd in (-1, 1):
        cv.capsule(x + sd * gw, rim, x + sd * gw, base, lw(cv, w * .012, .6), mix(glass, (255, 255, 255), .5), alpha=.9)
    cv.capsule(x - gw * .7, rim + ry * 1.5, x - gw * .7, base - h * .18, lw(cv, w * .02, .6), (255, 255, 255), alpha=.7)
    cv.capsule(x - gw * .52, rim + ry * 1.5, x - gw * .52, ly - h * .05, lw(cv, w * .01, .5), (255, 255, 255), alpha=.5)
    outline(cv, arc_pts(x, rim, gw, ry, 0, 2 * math.pi, 24), lw(cv, h * .012, .6), (250, 252, 255), alpha=.95)
    # orange peel twist hooked over the right rim, cherry floating at the surface
    pc = (245, 140, 30)
    # rule: the orange garnish is a half wheel slotted onto the rim (segments visible) - never a stick or a curl
    # hanging outside, which would read as a mug handle or a spoon
    ox, oy, orr = x + gw * .62, rim - h * .02, w * .17
    cv.poly(arc_pts(ox, oy, orr, orr, math.pi, 2 * math.pi, 14), pc)
    cv.poly(arc_pts(ox, oy, orr * .82, orr * .82, math.pi, 2 * math.pi, 14), (255, 196, 90))
    for k in range(1, 5):
        a = math.pi + k * math.pi / 5
        cv.capsule(ox, oy, ox + math.cos(a) * orr * .8, oy + math.sin(a) * orr * .8, lw(cv, w * .006, .4), (255, 236, 190))
    lit_ellipse(cv, L, x + gw * .4, ly - h * .02, w * .08, w * .08, (190, 20, 35))


@concept("bloody mary", height=.2, aspect=.6, row="front", setting="table",
         synonyms=["bloody mary cocktail", "bloody marys", "bloody maries", "caesar cocktail"], default_color=(210, 60, 40))
def draw_bloody_mary(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    c = color_of(inst)
    # rule: bloody mary = tall highball of thick tomato-red drink with a green celery stalk sticking out, a lemon
    # wedge on the rim and a salted rim
    gw, bw = w * .38, w * .32
    cv.poly([(x - gw, y - h * .78), (x + gw, y - h * .78), (x + bw, y), (x - bw, y)], (215, 228, 236), alpha=.5)
    cv.poly([(x - gw * .92, y - h * .7), (x + gw * .92, y - h * .7), (x + bw * .9, y - h * .03), (x - bw * .9, y - h * .03)],
            lambda px, py: L.shade(c, (px - x) / w * 1.2, 0, .8))
    cv.capsule(x - gw, y - h * .78, x + gw, y - h * .78, lw(cv, h * .02, .5), (250, 250, 250))
    # rule: the celery is a FAT pale-green ribbed stalk with a leafy crown (a thin green tube reads as a straw)
    cv.capsule(x - gw * .3, y - h * .4, x - gw * .72, y - h * .98, lw(cv, w * .1), lambda px, py: L.shade((150, 200, 95), -.3, 0, .9))
    cv.capsule(x - gw * .34, y - h * .42, x - gw * .76, y - h * .97, lw(cv, w * .02, .5), (205, 235, 160))
    for k in range(3):     # rule: a few small pointed leaflets - a round leafy ball reads as broccoli
        a = -2.3 + k * .55
        lx, ly_ = x - gw * .72, y - h * .98
        cv.poly([(lx, ly_), (lx + math.cos(a - .25) * w * .1, ly_ + math.sin(a - .25) * h * .07),
                 (lx + math.cos(a) * w * .19, ly_ + math.sin(a) * h * .12), (lx + math.cos(a + .25) * w * .1, ly_ + math.sin(a + .25) * h * .07)],
                L.shade((110, 180, 70), math.cos(a) * .5, -.5, .8))
    cv.poly([(x + gw * .6, y - h * .78), (x + gw * 1.15, y - h * .9), (x + gw * 1.05, y - h * .7)], (250, 225, 70))
    # rule: black pepper flecks in the thick tomato drink + a skewer of green olives tell it from juice or cola
    for k in range(8):
        cv.ellipse(x - gw * .6 + (k * 37 % 10) / 10 * gw * 1.2, y - h * (.12 + .07 * k), lw(cv, w * .015, .4), lw(cv, w * .015, .4), (60, 25, 20))
    cv.capsule(x + gw * .2, y - h * .5, x + gw * .55, y - h * 1.02, lw(cv, w * .015, .5), (200, 180, 140))
    for k in range(2):
        lit_ellipse(cv, L, x + gw * (.45 + .07 * k), y - h * (.86 + .1 * k), w * .07, w * .06, (120, 150, 50))


@concept("sock", height=.32, aspect=.95, row="front", setting="room",
         synonyms=["socks", "pair of socks", "stocking", "stockings", "knee socks", "christmas stocking"],
         plurals={"sock": "socks"}, default_color=(70, 115, 185))
def draw_socks(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    c = color_of(inst)
    f = facing(inst)
    word = inst.word or ""
    stocking = "stocking" in word and "christmas" in word
    # rule: a sock = a SLIM knitted tube bent into an L: a long narrow leg, a rounded heel, a foot as long as the leg
    # is tall and a rounded toe. The cuff is ribbed in the sock's own colour (a white fluffy cuff on a chunky boot
    # shape is a Christmas stocking). Contrasting heel/toe caps and two stripes; one sock per instance
    acc = (245, 245, 240) if sum(c) < 600 else (60, 110, 190)
    lw_ = w * .16
    bx = x - f * w * .26
    top, ank = y - h, y - h * .3
    foot_end = bx + f * (lw_ + w * .55)
    # outline of the L as one polygon: leg down, heel curve, sole, toe curve, instep back up to the front of the leg
    pts = [(bx - f * lw_, top), (bx + f * lw_, top), (bx + f * lw_ * .92, ank - h * .02)]
    pts += [(bx + f * lw_ * .92 + (foot_end - bx - f * lw_ * .92) * t, ank - h * .02 + h * .02 * math.sin(t * math.pi)) for t in (.3, .6, .85)]
    toe = [(foot_end - f * h * .15 + f * h * .15 * math.cos(a), y - h * .15 + h * .14 * math.sin(a)) for a in [-math.pi / 2 + k * math.pi / 8 for k in range(9)]]
    pts += toe
    heel = [(bx - f * lw_ + f * h * .17 + f * h * .17 * math.cos(a), y - h * .17 + h * .17 * math.sin(a)) for a in [math.pi / 2 + k * math.pi / 8 for k in range(5)]]
    pts += heel
    cv.poly(pts, lambda px, py: L.shade(c, (px - bx) / (w * .6) * f * .4, -.15 + .3 * max(0, (py - ank) / (h * .3)), .9))
    # knit texture: faint vertical ribs on the leg
    for j in range(4):
        rx = bx - lw_ * .75 + j * lw_ * .5
        cv.capsule(rx, top + h * .16, rx, ank - h * .04, lw(cv, w * .006, .35), darker(c, .9), alpha=.6)
    # toe and heel caps in the accent colour
    cv.poly([(foot_end - f * h * .2, y - h * .29)] + toe + [(foot_end - f * h * .2, y)], acc)
    cv.poly([(bx - f * lw_, y - h * .2)] + heel[:4] + [(bx - f * lw_ + f * h * .2, y), (bx - f * lw_ + f * h * .2, y - h * .1)], acc)
    # ribbed cuff (same colour, darker, with rib lines)
    cuff = darker(c, .85) if not stocking else WHITE
    cv.poly(quad(bx - lw_ * 1.03, top, bx + lw_ * 1.03, top + h * .14), L.shade(cuff, 0, -.2, .9))
    cv.poly(quad(bx - lw_ * 1.03, top - h * .01, bx + lw_ * 1.03, top + h * .02), darker(cuff, .8))
    for j in range(5):
        rx = bx - lw_ * .8 + j * lw_ * .4
        cv.capsule(rx, top + h * .02, rx, top + h * .13, lw(cv, w * .006, .35), darker(cuff, .7))
    for j in range(2):
        sy = top + h * (.22 + .1 * j)
        cv.poly(quad(bx - lw_, sy, bx + lw_, sy + h * .045), acc)


@concept("solar system", height=2.0, aspect=1.6, row="sky", setting="space", flying=True,
         synonyms=["the solar system", "planetary system", "orrery", "solar systems", "planets orbiting the sun"],
         default_color=(255, 200, 60))
def draw_solar_system(cv, ctx, inst):
    L = ctx.L
    # rule: the solar system fills the frame regardless of its box: a big yellow sun on the left, thin elliptical
    # orbit rings, and planets of distinct colours/sizes on them (ringed Saturn, red Mars, big banded Jupiter)
    W, H = cv.w, cv.h
    sx, sy = W * .12, H * .5
    R = H * .16
    for i in range(5):
        cv.ellipse(sx, sy, R * (1.6 - i * .12), R * (1.6 - i * .12), (255, 210, 90), alpha=.07)
    cv.ellipse(sx, sy, R, R, (255, 170, 40))
    cv.ellipse(sx, sy, R * .85, R * .85, color_of(inst))
    cv.ellipse(sx - R * .15, sy - R * .15, R * .5, R * .5, (255, 240, 160))
    planets = [(.3, .022, (170, 160, 150)), (.38, .03, (230, 190, 120)), (.47, .032, (70, 130, 210)), (.55, .026, (210, 80, 50)),
               (.68, .06, (210, 170, 120)), (.8, .05, (225, 205, 150)), (.9, .038, (130, 200, 220)), (.97, .036, (70, 100, 210))]
    for k, (d, r, col) in enumerate(planets):
        rx = (d * W - sx)
        ry = rx * .32
        pts = [(sx + math.cos(a) * rx, sy + math.sin(a) * ry) for a in [i * math.pi / 24 for i in range(49)]]
        outline(cv, pts, lw(cv, H * .002, .4), (150, 160, 190), closed=False, alpha=.6)
        a = .9 + k * 1.37
        px, py = sx + math.cos(a) * rx, sy + math.sin(a) * ry
        if px > W * .97:
            px = W * .93
        rr = r * H
        lit_ellipse(cv, L, px, py, rr, rr, col)
        if k == 4:
            for j in range(3):
                cv.poly(quad(px - rr * .9, py - rr * .5 + j * rr * .4, px + rr * .9, py - rr * .35 + j * rr * .4), darker(col, .8), alpha=.6)
        if k == 5:
            cv.ellipse(px, py, rr * 2.0, rr * .45, (235, 215, 160), alpha=.85)
            lit_ellipse(cv, L, px, py - rr * .1, rr * .9, rr * .75, col)


@concept("deck", height=1.6, aspect=1.9, row="front", setting="field", on_top=.48,
         synonyms=["wooden deck", "porch", "balcony", "patio", "terrace", "veranda", "decking", "wooden porch", "decks"],
         default_color=(165, 110, 62))
def draw_deck(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    c = hazed(ctx, inst, color_of(inst))
    # rule: a deck = a raised wooden platform seen from the front and a little above: a plank floor (boards running
    # back into the picture), a dark fascia board, support posts underneath, a railing with balusters around the
    # back and sides, and wide steps down the front - the deck is the object, the landscape stays behind it
    fl, fr = x - w * .5, x + w * .5
    front = y - h * .4                 # front edge of the floor
    back = y - h * .62                 # back edge (higher in the picture)
    inset = w * .1
    bl, br = fl + inset, fr - inset
    # shadow under the platform and support posts
    cv.poly(quad(fl + w * .02, front, fr - w * .02, y), darker(c, .35), alpha=.55)
    for k in range(5):
        px = fl + w * .04 + k * (w * .92) / 4
        cv.poly(quad(px - w * .02, front, px + w * .02, y), cyl_shade(L, darker(c, .8), px, w * .02))
    # back railing (behind the floor)
    rail_h = h * .3
    cv.poly(quad(bl, back - rail_h, br, back - rail_h + h * .035), L.shade(lighter(c, .12), 0, -1, .6))
    for k in range(17):
        px = bl + (br - bl) * k / 16
        cv.poly(quad(px - w * .006, back - rail_h, px + w * .006, back), L.shade(darker(c, .9), 0, 0, 1))
    # floor: trapezoid, planks running front-to-back with alternating tone
    cv.poly([(fl, front), (fr, front), (br, back), (bl, back)], L.shade(c, 0, -1, .55))
    n = 14
    for k in range(n):
        a0, a1 = fl + w * k / n, fl + w * (k + 1) / n
        b0, b1 = bl + (br - bl) * k / n, bl + (br - bl) * (k + 1) / n
        tone = L.shade(c if k % 2 else lighter(c, .08), 0, -1, .55)
        cv.poly([(a0, front), (a1, front), (b1, back), (b0, back)], tone)
        cv.capsule(a0, front, b0, back, lw(cv, w * .002, .4), darker(c, .62))
    # fascia board along the front edge
    cv.poly(quad(fl, front, fr, front + h * .07), L.shade(darker(c, .85), 0, 0, 1))
    # side railings (receding)
    for sd in (-1, 1):
        ex, bx_ = (fl, bl) if sd < 0 else (fr, br)
        cv.poly([(ex, front - rail_h * 1.2), (bx_, back - rail_h), (bx_, back - rail_h + h * .035), (ex, front - rail_h * 1.2 + h * .045)],
                L.shade(lighter(c, .15), 0, -1, .6))
        for k in range(7):
            t = k / 6
            px, py = ex + (bx_ - ex) * t, front + (back - front) * t
            rh = rail_h * (1.2 - .2 * t)
            cv.poly(quad(px - w * .007 * (1.3 - .5 * t), py - rh, px + w * .007 * (1.3 - .5 * t), py), L.shade(c, sd * .5, 0, .8))
        cv.poly(quad(ex - w * .015, front - rail_h * 1.25, ex + w * .015, front + h * .07), L.shade(lighter(c, .1), 0, 0, 1))
    # steps down the front centre
    sw = w * .16
    for k in range(3):
        sy = front + h * .07 + k * (y - front - h * .07) / 3
        sh_ = (y - front - h * .07) / 3
        cv.poly(quad(x - sw - k * w * .01, sy, x + sw + k * w * .01, sy + sh_ * .3), L.shade(lighter(c, .1), 0, -1, .5))
        cv.poly(quad(x - sw - k * w * .01, sy + sh_ * .3, x + sw + k * w * .01, sy + sh_), L.shade(darker(c, .85), 0, 0, 1))
