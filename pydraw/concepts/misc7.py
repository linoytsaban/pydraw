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
    # rule: a garment alone = the flat-lay front silhouette: body, sleeves out at the shoulders, a darker neck hole
    top, bot = y - h, y
    bw = w * .3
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
    cv.poly(body, lambda px, py: L.shade(c, (px - x) / (w * 1.2), -.1, .9))
    if long_sl:
        cv.poly(quad(x - bw * 1.02, bot - h * .07, x + bw * 1.02, bot), darker(c, .82))
    if hood:
        cv.poly([(x - bw * .6, top + h * .02), (x - bw * .45, top - h * .02), (x + bw * .45, top - h * .02), (x + bw * .6, top + h * .02),
                 (x + bw * .25, top + h * .2), (x - bw * .25, top + h * .2)], darker(c, .75))
        cv.poly(rrect(x - bw * .55, bot - h * .38, x + bw * .55, bot - h * .14, h * .05), darker(c, .88))   # kangaroo pocket
        for sd in (-1, 1):
            cv.capsule(x + sd * bw * .15, top + h * .2, x + sd * bw * .18, top + h * .42, lw(cv, h * .012, .5), WHITE)
    else:
        cv.ellipse(x, top + h * .03, bw * .4, h * .07, darker(c, .6))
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


@concept("telephone wire", height=1.2, aspect=3.2, row="front", setting="field", on_top=.82,
         synonyms=["power line", "power lines", "telephone wires", "telephone line", "electric wire", "electrical wire",
                   "wire", "power cable", "overhead wire", "telegraph wire", "electric line"], default_color=(35, 35, 40))
def draw_telephone_wire(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    c = color_of(inst)
    # rule: a wire alone is invisible, so it is shown strung between two wooden poles with a crossbar; the top wire
    # sits at the on_top height so birds placed 'on' it perch right on the line
    wy = y - h * .82
    for sd in (-1, 1):
        px = x + sd * w * .47
        cv.capsule(px, y, px, y - h, lw(cv, w * .012), (110, 76, 46))
        cv.poly(quad(px - w * .04, wy - lw(cv, h * .015), px + w * .04, wy + lw(cv, h * .015)), (90, 62, 38))
    for k, dy in enumerate((0, h * .12)):
        pts = [(x - w * .47 + w * .94 * t, wy + dy + h * .05 * math.sin(math.pi * t)) for t in [i / 12 for i in range(13)]]
        outline(cv, pts, lw(cv, h * .012, .55), c, closed=False)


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
    cv.poly([(x - bot_w, y), (x + bot_w, y), (x + top_w, top_y), (x - top_w, top_y)], gap)
    if word.startswith(("dirt", "trail", "gravel")):
        cv.poly([(x - bot_w * .92, y), (x + bot_w * .92, y), (x + top_w * .9, top_y), (x - top_w * .9, top_y)], L.shade(c, 0, -1, .6))
        return
    rows = 7
    rng = inst.rng
    for r_ in range(rows):
        t0, t1 = (r_ / rows) ** 1.6, ((r_ + 1) / rows) ** 1.6
        ya, yb = y - (y - top_y) * t0, y - (y - top_y) * t1
        wa = bot_w + (top_w - bot_w) * t0
        n = 3 if r_ % 2 == 0 else 2
        for k in range(n):
            cx = x - wa + (2 * wa) * (k + .5) / n + rng.uniform(-.06, .06) * wa
            rx = wa / n * .85
            ry = (ya - yb) * .42
            lit_ellipse(cv, L, cx, (ya + yb) / 2, rx, ry, scale(c, rng.uniform(.9, 1.08)))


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
    # rule: napkin = a folded cloth rectangle lying flat, seen from slightly above (a low parallelogram), with a
    # coloured hem stripe, one soft fold line and a cast shadow; thin and square-cornered, unlike a round plate
    hh = h * .7
    sk = w * .12
    pts = [(x - w * .5 + sk, y - hh), (x + w * .5, y - hh), (x + w * .5 - sk, y), (x - w * .5, y)]
    cv.poly([(px + w * .02, py + h * .08) for px, py in pts], (0, 0, 0), alpha=.18)
    cv.poly(pts, L.shade(c, 0, -.7, .7))
    cv.poly([(x - w * .5, y), (x + w * .5 - sk, y), (x + w * .5 - sk, y + h * .08), (x - w * .5, y + h * .08)], darker(c, .85))
    hem = (150, 185, 225) if sum(c) > 600 else lighter(c, .5)
    inset = [(x - w * .5 + sk + w * .05, y - hh * .85), (x + w * .5 - w * .05, y - hh * .85), (x + w * .5 - sk - w * .03, y - hh * .15), (x - w * .5 + w * .07, y - hh * .15)]
    outline(cv, inset, lw(cv, h * .025, .45), hem)
    cv.poly([(x + w * .5, y - hh), (x + w * .22, y - hh), (x + w * .42, y - hh * .45)], L.shade(darker(c, .92), .3, -.2, .9))   # folded corner
    cv.capsule(x - w * .5 + sk * .5 + w * .03, y - hh * .5, x + w * .5 - sk * .5 - w * .03, y - hh * .5, lw(cv, h * .04, .4), darker(c, .85))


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
    # rule: mortarboard = flat square board seen at an angle (a wide rhombus) on a skull cap, with a gold tassel
    # hanging off one corner
    cv.poly([(x - w * .3, y - h * .45), (x + w * .3, y - h * .45), (x + w * .26, y), (x - w * .26, y)], L.shade(c, 0, 0, 1))
    top = y - h * .55
    cv.poly([(x - w * .5, top), (x, top - h * .45), (x + w * .5, top), (x, top + h * .45)], L.shade(lighter(c, .1), 0, -1, .5))
    cv.ellipse(x, top, w * .04, h * .06, (230, 180, 40))
    cv.capsule(x, top, x + w * .38, top + h * .1, lw(cv, h * .04, .5), (230, 180, 40))
    cv.capsule(x + w * .38, top + h * .1, x + w * .4, top + h * .7, lw(cv, h * .07, .5), (230, 180, 40))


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
    # rule: ashtray = shallow round glass dish seen from above-side with notches in the rim and grey ash inside
    cv.ellipse(x, y - hh * .5, w * .5, hh * 1.1, L.shade(c, 0, 1, .6))
    cv.ellipse(x, y - hh * .9, w * .5, hh * 1.0, L.shade(lighter(c, .2), 0, -1, .6))
    cv.ellipse(x, y - hh * .85, w * .36, hh * .7, darker(c, .75))
    cv.ellipse(x - w * .05, y - hh * .8, w * .2, hh * .35, (120, 118, 115))
    for sd in (-1, 1):
        cv.ellipse(x + sd * w * .44, y - hh * .95, w * .05, hh * .25, darker(c, .6))


@concept("cigarette", height=.03, aspect=4.5, row="front", setting="table",
         synonyms=["cigarettes", "cigar", "cigars", "cigarrette", "smoke", "joint"], default_color=(245, 243, 238))
def draw_cigarette(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    cigar = (inst.word or "").startswith("cigar") and not (inst.word or "").startswith("cigarr")
    c = color_of(inst, (120, 75, 40) if cigar else None)
    r = max(h * .5, U(cv) * 1.2)
    cy = y - r
    # rule: cigarette = thin white stick with an orange filter on one end and a glowing ember + rising smoke curl on
    # the other (the smoke is what makes something that small readable)
    cv.capsule(x - w * .5, cy, x + w * .3, cy, r, L.shade(c, 0, -.3, .9))
    if not cigar:
        cv.capsule(x - w * .5, cy, x - w * .25, cy, r, (220, 150, 70))
    else:
        cv.poly(quad(x - w * .2, cy - r, x - w * .1, cy + r), (200, 40, 40))
    cv.ellipse(x + w * .32, cy, r * .9, r, (240, 90, 30))
    cv.ellipse(x + w * .34, cy, r * .5, r * .6, (255, 200, 80))
    pts = [(x + w * .34 + math.sin(t * 6) * w * .06, cy - r - t * w * .9) for t in [i / 10 for i in range(11)]]
    outline(cv, pts, lw(cv, r * .6, .5), (215, 215, 222), closed=False, alpha=.7)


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
    # rule: a bust = head, neck and the top of the shoulders carved in one stone colour on a square plinth; classical
    # busts get curly hair and a full beard (blank eyes, no colour) - that is what names it sculpture, not person
    cv.poly(quad(x - w * .25, y - h * .14, x + w * .25, y), L.shade(darker(c, .9), 0, 0, 1))
    cv.poly(quad(x - w * .32, y - h * .18, x + w * .32, y - h * .13), L.shade(c, 0, -1, .5))
    cv.poly([(x - w * .5, y - h * .18), (x - w * .42, y - h * .38), (x - w * .14, y - h * .46), (x + w * .14, y - h * .46),
             (x + w * .42, y - h * .38), (x + w * .5, y - h * .18)], lambda px, py: L.shade(c, (px - x) / w, -.3, .9))
    cv.poly(quad(x - w * .1, y - h * .58, x + w * .1, y - h * .42), L.shade(c, 0, 0, 1))
    hy = y - h * .72
    lit_ellipse(cv, L, x, hy, w * .2, h * .16, c)
    for k in range(7):   # curls
        a = math.pi + k * math.pi / 6
        lit_ellipse(cv, L, x + math.cos(a) * w * .19, hy - h * .04 + math.sin(a) * h * .14, w * .06, h * .05, darker(c, .92))
    beard = [(x - w * .17, hy + h * .01), (x + w * .17, hy + h * .01), (x + w * .13, hy + h * .17), (x, hy + h * .24), (x - w * .13, hy + h * .17)]
    cv.poly(beard, L.shade(darker(c, .88), 0, .3, .9))
    for k in range(5):   # beard curls
        lit_ellipse(cv, L, x - w * .12 + k * w * .06, hy + h * (.09 + .05 * (k % 2)), w * .04, h * .035, darker(c, .82))
    cv.poly(quad(x - w * .13, hy - h * .07, x + w * .13, hy + h * .015), L.shade(c, 0, -.2, 1))   # face band (lighter)
    for sd in (-1, 1):
        cv.ellipse(x + sd * w * .065, hy - h * .035, w * .035, h * .016, darker(c, .45))   # eye sockets
        cv.capsule(x + sd * w * .02, hy - h * .06, x + sd * w * .11, hy - h * .065, lw(cv, h * .008, .5), darker(c, .6))   # brows
    cv.poly([(x, hy - h * .04), (x + w * .03, hy + h * .01), (x - w * .01, hy + h * .012)], darker(c, .7))   # nose
    cv.capsule(x - w * .05, hy + h * .04, x + w * .05, hy + h * .04, lw(cv, h * .008, .5), darker(c, .55))   # mouth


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
    # rule: old fashioned = short heavy tumbler of amber spirit with a big clear ice cube, an orange peel twist and a
    # red cherry; thick glass base
    gw = w * .42
    cv.poly(quad(x - gw, y - h * .9, x + gw, y), (215, 228, 236), alpha=.5)
    cv.poly(quad(x - gw * .9, y - h * .62, x + gw * .9, y - h * .14), lambda px, py: L.shade(c, (px - x) / w, 0, .8))
    cv.poly(quad(x - gw, y - h * .14, x + gw, y), (225, 235, 240), alpha=.85)
    cv.poly(rrect(x - gw * .55, y - h * .7, x + gw * .25, y - h * .3, w * .05), (235, 240, 245), alpha=.6)
    cv.capsule(x + gw * .2, y - h * .66, x + gw * 1.1, y - h * 1.0, lw(cv, w * .05), (240, 140, 30))
    lit_ellipse(cv, L, x + gw * .45, y - h * .58, w * .09, w * .09, (190, 20, 35))
    cv.capsule(x - gw, y - h * .9, x + gw, y - h * .9, lw(cv, h * .015, .5), (245, 248, 252))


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
    cv.capsule(x - gw * .3, y - h * .4, x - gw * .7, y - h * 1.0, lw(cv, w * .07), (120, 190, 80))
    for k in range(3):
        a = -2.2 + k * .5
        cv.poly([(x - gw * .7, y - h * .98), (x - gw * .7 + math.cos(a) * w * .18, y - h * .98 + math.sin(a) * h * .12),
                 (x - gw * .6 + math.cos(a) * w * .14, y - h * .96 + math.sin(a) * h * .08)], (90, 170, 60))
    cv.poly([(x + gw * .6, y - h * .78), (x + gw * 1.15, y - h * .9), (x + gw * 1.05, y - h * .7)], (250, 225, 70))
    # rule: black pepper flecks in the thick tomato drink + a skewer of green olives tell it from juice or cola
    for k in range(8):
        cv.ellipse(x - gw * .6 + (k * 37 % 10) / 10 * gw * 1.2, y - h * (.12 + .07 * k), lw(cv, w * .015, .4), lw(cv, w * .015, .4), (60, 25, 20))
    cv.capsule(x + gw * .2, y - h * .5, x + gw * .55, y - h * 1.02, lw(cv, w * .015, .5), (200, 180, 140))
    for k in range(2):
        lit_ellipse(cv, L, x + gw * (.45 + .07 * k), y - h * (.86 + .1 * k), w * .07, w * .06, (120, 150, 50))


@concept("sock", height=.32, aspect=.95, row="front", setting="room",
         synonyms=["socks", "pair of socks", "stocking", "stockings", "knee socks", "christmas stocking"],
         plurals={"sock": "socks"}, default_color=(230, 80, 70))
def draw_socks(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    c = color_of(inst)
    f = facing(inst)
    # rule: a sock = an L-shaped tube (leg + foot), white ribbed cuff, contrasting heel and toe caps and two stripes;
    # one sock per instance so "a pair of socks" (count 2) is exactly two socks
    acc = (245, 245, 240) if sum(c) < 600 else (60, 110, 190)
    lw_ = w * .2
    bx = x - f * w * .22
    top, ank = y - h, y - h * .34
    cv.poly(quad(bx - lw_, top + h * .08, bx + lw_, ank), lambda px, py: L.shade(c, (px - bx) / (lw_ * 2), 0, .9))
    foot = rrect(min(bx - f * lw_, bx + f * (lw_ + w * .42)), ank - h * .06, max(bx - f * lw_, bx + f * (lw_ + w * .42)), y, h * .16)
    cv.poly(foot, L.shade(c, 0, -.2, .9))
    tx0, tx1 = bx + f * (lw_ + w * .22), bx + f * (lw_ + w * .42)
    cv.poly(rrect(min(tx0, tx1), ank + h * .0, max(tx0, tx1), y, h * .14), acc)          # toe cap
    hx0, hx1 = bx - f * lw_, bx - f * lw_ * .2
    cv.poly(rrect(min(hx0, hx1), y - h * .2, max(hx0, hx1), y, h * .08), acc)             # heel cap
    cv.poly(quad(bx - lw_ * 1.06, top, bx + lw_ * 1.06, top + h * .15), L.shade(WHITE, 0, -.3, .9))
    for j in range(3):
        rx = bx - lw_ * .6 + j * lw_ * .6
        cv.capsule(rx, top + h * .02, rx, top + h * .13, lw(cv, w * .008, .4), (195, 195, 195))
    for j in range(2):
        sy = top + h * (.26 + .12 * j)
        cv.poly(quad(bx - lw_, sy, bx + lw_, sy + h * .05), acc)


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


@concept("deck", height=1.1, aspect=3.2, row="front", setting="mountains", on_top=.2, shadow=False,
         synonyms=["wooden deck", "porch", "balcony", "patio", "terrace", "veranda", "decking", "wooden porch", "decks"],
         default_color=(165, 110, 62))
def draw_deck(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    c = color_of(inst)
    # rule: a deck = wooden plank floor in the foreground spanning the frame, receding planks (perspective lines), and
    # a railing of posts + top rail along its far edge so the view beyond reads as 'overlooking'
    W = cv.w
    fy = y - h * .2
    cv.poly(quad(0, fy, W, cv.h), L.shade(c, 0, -1, .55))
    n = 9
    for k in range(n + 1):
        bx = W * k / n
        cv.capsule(W / 2 + (bx - W / 2) * .55, fy, bx + (bx - W / 2) * .6, cv.h, lw(cv, W * .003, .5), darker(c, .65))
    ry = fy - h * .8
    for k in range(13):
        px = W * (k + .5) / 13
        cv.poly(quad(px - W * .008, ry, px + W * .008, fy), L.shade(lighter(c, .08), 0, 0, 1))
    cv.poly(quad(0, ry - h * .08, W, ry + h * .02), L.shade(lighter(c, .15), 0, -1, .5))
    cv.poly(quad(0, ry + h * .02, W, ry + h * .06), darker(c, .7))
