"""More animals (wave 2): birds, wild mammals, water creatures and fantasy beasts.
Same convention as animals.py: a local side-view Frame (u forward toward the head, v up from the ground, both in
units of inst.h) so each recipe works at any size and mirrors with inst.facing."""
from ..kit import *
from .animals import Frame, fur, EYE, HOOF, start_run, gallop, motion_marks

WATER = (34, 88, 138)
FOAM = (236, 246, 252)
CREAM = (246, 236, 214)
WHITE = (244, 242, 236)
BLACK = (34, 30, 32)
ORANGE_BILL = (240, 150, 40)
PINK = (232, 150, 160)


# ---------------------------------------------------------------- shared helpers
def on_water(ctx, inst):
    """True when this instance floats on open water (water scene, or the sea band of a beach)."""
    if inst.pose == "flying" or getattr(inst, "rel", None) == "on":
        return False
    if getattr(ctx, "waterline", False) or ctx.place in ("water", "lake", "ocean", "sea", "river", "pond"):
        return True
    shore = getattr(ctx, "shore", None)
    return ctx.place == "beach" and shore is not None and inst.y <= shore + 1


class clip_above:
    """Temporarily clip every fill on cv to y <= limit (the part of a swimmer above the waterline)."""

    def __init__(self, cv, limit):
        self.cv, self.limit = cv, limit

    def __enter__(self):
        cv, lim = self.cv, self.limit
        self.had = "fill" in vars(cv)
        self.prev = vars(cv).get("fill")
        orig = cv.fill

        def fill(inside, bbox, color, alpha=1.0):
            if bbox[1] > lim:
                return
            orig(lambda x, y: y <= lim and inside(x, y), (bbox[0], bbox[1], bbox[2], min(bbox[3], lim)), color, alpha)
        cv.fill = fill
        return self

    def __exit__(self, *a):
        if self.had:
            self.cv.fill = self.prev
        else:
            del self.cv.fill


def ripple(cv, ctx, inst, x, y, rx, k=1.0):
    """Water ring where a body meets the surface: dark band just below + broken foam lines on the surface."""
    _cid = cv.cur_id
    cv.cur_id = None   # rule: the water ring is not part of the animal (the colour check must not paint the water)
    try:
        _ripple_body(cv, ctx, inst, x, y, rx, k)
    finally:
        cv.cur_id = _cid


def _ripple_body(cv, ctx, inst, x, y, rx, k=1.0):
    s = inst.h
    u = getattr(cv, "unit", 1.0)
    ry = max(1.0 * u, rx * .14)
    cv.ellipse(x, y + ry * .5, rx * 1.05, ry, scale(WATER, .75), alpha=.55)
    t = max(.5 * u, s * .018 * k)
    # rule: the foam line is broken in the middle (the body occludes it) and longer on both sides
    cv.capsule(x - rx * 1.15, y, x - rx * .35, y, t, FOAM, alpha=.85)
    cv.capsule(x + rx * .35, y, x + rx * 1.15, y, t, FOAM, alpha=.85)
    cv.capsule(x - rx * .7, y + ry * 1.3, x - rx * .05, y + ry * 1.3, t * .8, FOAM, alpha=.45)
    cv.capsule(x + rx * .2, y + ry * 1.5, x + rx * .9, y + ry * 1.5, t * .8, FOAM, alpha=.45)


def splash(cv, inst, x, y, rx, rng):
    """Splash crown + droplets where something breaks the surface."""
    u = getattr(cv, "unit", 1.0)
    cv.ellipse(x, y, rx, max(1.0 * u, rx * .18), FOAM, alpha=.8)
    for i in range(7):
        a = math.pi * (.12 + .76 * i / 6)
        r = rx * (.7 + .3 * rng.random())
        dx, dy = math.cos(a) * r, -math.sin(a) * r * .9
        cv.capsule(x + dx * .6, y, x + dx, y + dy, max(.55 * u, rx * .06), FOAM, alpha=.85)
        cv.ellipse(x + dx * 1.15, y + dy * 1.25, max(.6 * u, rx * .05), max(.6 * u, rx * .05), FOAM, alpha=.9)


def coat(inst):
    return color_of(inst)


def body_belly(F, base, belly, v_lo, v_hi):
    """Pattern: the lower part of a body fades to a pale belly colour."""
    def pat(px, py, b):
        u, v = F.uv(px, py)
        t = (v - v_lo) / max(1e-6, v_hi - v_lo)
        t = 0 if t < 0 else 1 if t > 1 else t
        return mix(belly, b, t)
    return pat


def chain(*pats):
    def pat(px, py, b):
        for p in pats:
            b = p(px, py, b)
        return b
    return pat


# ---------------------------------------------------------------- duck
def draw_duck(cv, ctx, inst):
    F = Frame(cv, ctx, inst)
    word = inst.word or ""
    c = coat(inst)
    rubber = "rubber" in word
    chick = word.startswith("duckling") or rubber
    if inst.color or chick:
        body, head = c, c
        ring = None
    else:
        # rule: an un-coloured duck is a drake mallard: green head, white collar, grey-brown body
        body, head, ring = (150, 128, 104), (40, 112, 60), (240, 238, 230)
    bill = ORANGE_BILL if not (inst.color in ("orange", "red")) else (250, 210, 60)
    if rubber:
        bill = (240, 110, 30)
    water = on_water(ctx, inst)
    lift = -.12 if water else .16      # rule: on water the bottom of the body sits below the surface
    # legs on land
    wear = (getattr(inst, "attrs", None) or {}).get("wear") or []
    bootc = None
    if (getattr(inst, "attrs", None) or {}).get("profile_boots"):
        bootc = next((tuple(w["color"]) for w in wear if w["item"] == "boots" and w.get("color")), (235, 200, 40))
    if not water and bootc:
        # rule (night characters 2, duckboots): rain boots on a duck = two chunky wellies on its legs, toes forward
        for du, sh in ((-.07, .78), (.07, 1.0)):
            bc = scale(bootc, sh)
            F.cap(du, .19, du + .005, .07, .055, bc)
            F.cap(du - .01, .04, du + .07, .035, .035, bc)
            F.cap(du - .02, .012, du + .085, .012, .012, scale(bc, .55), lit=False)
            F.cap(du - .045, .2, du + .05, .2, .012, scale(bc, 1.12) if sum(bc) < 600 else scale(bc, .85), lit=False)
    elif not water:
        for du, sh in ((-.06, .8), (.06, 1.0)):
            F.cap(du, .17, du + .02, .03, .018, scale(ORANGE_BILL, sh))
            F.ell(du + .07, .02, .07, .022, scale(ORANGE_BILL, sh))
    cl = inst.y if water else None
    ctxm = clip_above(cv, inst.y) if water else None
    if ctxm:
        ctxm.__enter__()
    try:
        # body: boat-shaped with an upturned pointed tail (rule: the flat-bottom + cocked tail = duck)
        F.blob([("e", -.02, lift + .27, .36, .19), ("c", -.3, lift + .32, -.46, lift + .44, .06),
                ("e", .2, lift + .3, .16, .16)], body, fur(F, .1, 5))
        # folded wing
        wing = scale(body, .82) if (inst.color or chick) else (120, 100, 82)
        F.ell(-.1, lift + .32, .22, .1, wing, rot=.12)
        if not (inst.color or chick):
            F.ell(-.2, lift + .34, .07, .035, (70, 90, 190), rot=.12)      # mallard blue speculum
        # neck + head
        F.cap(.22, lift + .38, .26, lift + .62, .085, head)
        if ring:
            F.cap(.21, lift + .45, .25, lift + .45, .075, ring)
            F.cap(.22, lift + .5, .26, lift + .64, .08, head)
        F.ell(.28, lift + .7, .14, .12, head, pattern=fur(F, .08, 9))
        # flat wide bill (rule: the bill is long, flat and orange, the strongest duck cue)
        F.poly([(.36, lift + .72), (.54, lift + .68), (.56, lift + .64), (.36, lift + .62)], bill, (0, .3, .9))
        F.dot(.32, lift + .74, .02, EYE)
        if chick:
            F.dot(.325, lift + .75, .007, (255, 255, 255))
    finally:
        if ctxm:
            ctxm.__exit__()
    if water:
        X0, _ = F.P(.02, 0)
        ripple(cv, ctx, inst, X0, inst.y, inst.w * .45)


# ---------------------------------------------------------------- canines: fox + wolf
def draw_canine(cv, ctx, inst, wolf=False):
    F = Frame(cv, ctx, inst)
    base = coat(inst)
    pat0 = fur(F, .16, 3)
    if wolf:
        belly = mix(base, (238, 232, 220), .6)
        saddle = scale(base, .72)
        sock = scale(base, .95)
    else:
        belly = WHITE if inst.color != "white" else (230, 228, 225)
        saddle = base
        sock = BLACK if inst.color != "black" else (70, 66, 66)

    def pat(px, py, b):
        u, v = F.uv(px, py)
        b = pat0(px, py, b)
        if wolf and v > .58:
            b = mix(b, saddle, min(1, (v - .58) * 6))     # rule: wolves have a darker saddle along the back
        if v < .44 and -.35 < u < .4:
            b = mix(b, belly, min(1, (.44 - v) * 9))
        return b
    far = scale(base, .7)
    k = 1.15 if wolf else 1.0
    from .animals import _night_on
    if inst.pose == "howling" and _night_on("howl"):
        _canine_howl(F, inst, base, far, belly, pat, pat0, wolf)
        return
    if inst.pose == "sleeping" and not wolf and _night_on("curl"):
        _canine_curl(F, inst, base, belly, pat0)
        return
    run = start_run(F, inst)
    # tail (rule: fox tail is huge, bushy and white-tipped; wolf tail hangs low and bushy)
    if run:   # the brush streams straight out behind
        F.taper([(-.42, .55), (-.58, .56), (-.72, .58), (-.84, .6)], .06 if not wolf else .055, .1, base, pat0)
        F.ell(-.89, .6, .07, .07, WHITE if not wolf else scale(base, .55))
    elif wolf:
        F.taper([(-.46, .6), (-.56, .5), (-.6, .38), (-.6, .26)], .06, .1, base, pat0)
        F.ell(-.6, .24, .07, .075, scale(base, .55))   # rule: wolf tail hangs low, bushy, with a dark tip
    else:
        F.taper([(-.42, .55), (-.56, .47), (-.7, .4), (-.82, .37)], .07, .12, base, pat0)
        F.ell(-.88, .37, .075, .075, WHITE)
    # far legs
    if run:
        gallop(F, (.28, .4), .05 * k, .034 * k, far, True, False, paw=scale(sock, .8))
        gallop(F, (-.32, .42), .058 * k, .034 * k, far, False, False, paw=scale(sock, .8))
    else:
        F.leg((.28, .4), (.3, .2), .32, .05 * k, .034 * k, far)
        if not wolf and _night_on("qrig"):
            F.leg_mark(scale(sock, .8), .17)
        F.leg((-.32, .42), (-.38, .22), -.34, .058 * k, .034 * k, far)
        if not wolf and _night_on("qrig"):
            F.leg_mark(scale(sock, .8), .15)
    if not wolf and not run and not _night_on("qrig"):
        F.cap(.31, .2, .32, .03, .032, scale(sock, .8))
        F.cap(-.38, .2, -.34, .03, .032, scale(sock, .8))
    # body + neck + head
    # rule: a deep chest and a thick body on short legs keep the fox from reading as a stick figure
    F.blob([("e", -.3, .5, .16 * k, .15 * k), ("c", -.3, .5, .22, .52, .14 * k), ("e", .24, .52, .15 * k, .17 * k),
            ("c", .27, .6, .43, .73, .1 * k), ("e", .47, .74, .115, .105)], base, pat)
    if wolf:
        # rule: wolf = thick shaggy neck ruff and a big wedge head with a long, deep snout in the coat colour
        # (pale cheeks, black nose) -- a thin neck + small head read as donkey/horse
        F.blob([("e", .3, .62, .17, .19), ("e", .47, .74, .14, .125)], base, pat)
        F.taper([(.5, .73), (.62, .69), (.72, .66)], .075, .04, base)
        F.cap(.52, .67, .68, .645, .03, mix(base, (238, 232, 220), .55))
        F.dot(.73, .665, .026, BLACK)
        if inst.pose == "sleeping":
            F.dot(.55, .77, .018, EYE)   # night characters 2 (doze2): a sleeping wolf's amber eye is shut (Frame.dot)
        else:
            F.dot(.55, .77, .02, (235, 200, 80))
            F.dot(.553, .77, .01, BLACK)
    else:
        # snout: long and pointed (rule: a narrow pointed snout separates fox/wolf from dog)
        F.taper([(.5, .72), (.6, .68), (.69, .65)], .065, .028, base)
        F.cap(.52, .66, .66, .63, .03, belly)          # white lower jaw / cheek
        F.dot(.7, .655, .02, BLACK)
        F.dot(.55, .76, .018, EYE)
    # tall pointed ears with dark backs
    for du, sh in ((-.07, .8), (0, 1.0)):
        if wolf:
            F.poly([(.39 + du, .8), (.49 + du, .81), (.43 + du, .98)], scale(base, sh), (0, .5, .8))
            F.poly([(.415 + du, .83), (.465 + du, .83), (.435 + du, .93)], scale(base, sh * .55), (0, .5, .8))
            continue
        F.poly([(.4 + du, .79), (.48 + du, .8), (.43 + du, .96)], scale(base, sh), (0, .5, .8))
        if not wolf:
            F.poly([(.42 + du, .82), (.46 + du, .82), (.435 + du, .93)], scale(BLACK, sh * 1.2), (0, .5, .8))
    # near legs
    if run:
        gallop(F, (.3, .4), .052 * k, .036 * k, base, True, True, paw=sock)
        gallop(F, (-.28, .42), .06 * k, .036 * k, base, False, True, paw=sock)
        motion_marks(F, -.95, (.62, .48, .34), .07)
        return
    F.leg((.3, .4), (.32, .2), .35, .052 * k, .036 * k, base)
    if _night_on("qrig"):
        # rule (qrig): socks follow the jointed leg (a fox's black stockings, a wolf's pale paws)
        F.leg_mark(sock, .17)
        F.leg((-.28, .42), (-.33, .22), -.29, .06 * k, .036 * k, base)
        F.leg_mark(sock, .15)
        return
    F.leg((-.28, .42), (-.33, .22), -.29, .06 * k, .036 * k, base)
    F.cap(.33, .2, .35, .03, .034, sock)
    F.cap(-.33, .2, -.29, .03, .034, sock)


def _canine_curl(F, inst, base, belly, pat0):
    """(night characters 3, curl; critic4 "a fox curled up asleep"): a sleeping fox curls into a ball - a low round
    body, the head tucked down at the front, the huge brush wrapped round the front with its white tip over the nose.
    (The compose pass sinks a sleeper .3 of its box: v = .3 is the ground here.) Before: a standing fox sunk in snow."""
    g = .3
    F.ell(-.12, g + .14, .3, .17, scale(base, .9), pattern=pat0)                        # haunch
    F.blob([("e", .02, g + .1, .38, .14), ("e", -.14, g + .17, .2, .14)], base, pat0)    # curled body
    for du, sh in ((-.06, .7), (0, 1.0)):                                               # ears up, dark tips
        F.poly([(.22 + du, g + .25), (.32 + du, g + .27), (.25 + du, g + .4)], scale(base, sh), (0, .5, .8))
        F.poly([(.235 + du, g + .33), (.27 + du, g + .335), (.25 + du, g + .4)], (40, 28, 26), (0, .5, .8))
    F.ell(.3, g + .18, .13, .1, base, pattern=pat0)                                      # head resting on the body
    F.ell(.36, g + .13, .085, .05, mix(base, belly, .7))                                 # pale cheek
    F.dot(.33, g + .2, .02, EYE)                                                         # (shut: sleeping)
    # the brush wraps round the front, over the snout, white tip at the nose
    F.taper([(-.38, g + .12), (-.3, g + .03), (-.05, g + .0), (.25, g + .02), (.42, g + .07)], .07, .1, base, pat0)
    F.ell(.47, g + .1, .085, .075, WHITE)


def _canine_howl(F, inst, base, far, belly, pat, pat0, wolf):
    """(night characters 3, howl; critic C26) the classic howl silhouette: sitting on the haunches, chest up on straight
    front legs, neck stretched and the head thrown back with the long snout pointing up at the sky, mouth open, ears
    laid back, the bushy tail along the ground. Before: a standing wolf looking straight ahead."""
    F.x -= F.f * .08 * F.s          # the sitting silhouette is narrower than the standing box: centre it
    tip = scale(base, .55) if wolf else WHITE
    # tail along the ground behind the haunch
    F.taper([(-.3, .14), (-.46, .08), (-.6, .06), (-.7, .07)], .055, .075, base, pat0)
    F.ell(-.74, .08, .065, .05, tip)
    # far front leg
    F.cap(.14, .42, .17, .05, .04, far)
    F.ell(.2, .03, .05, .025, scale(far, .9))
    def hpat(px, py, b):
        # pale chest / throat only on the front of the upright body (the standing belly band would paint the haunch)
        u, v = F.uv(px, py)
        b = pat0(px, py, b)
        if u > .1 and .3 < v < .8:
            b = mix(b, belly, min(1, (u - .1) * 7) * (.55 if wolf else .9))
        return b
    # haunch + body rising to the chest, thick neck ruff up to the thrown-back head
    F.blob([("e", -.16, .24, .22, .22), ("c", -.12, .3, .12, .5, .16), ("e", .14, .5, .15, .18),
            ("c", .14, .56, .26, .8, .13), ("e", .26, .82, .12, .11)], base, hpat)
    # hind foot flat on the ground in front of the haunch
    F.ell(-.02, .035, .13, .035, scale(base, .9))
    # near front leg, straight
    F.cap(.2, .42, .24, .05, .045, base)
    F.ell(.27, .03, .055, .028, base)
    # head thrown back: the long snout points up at the sky, the mouth open under it
    F.taper([(.3, .86), (.36, .95), (.41, 1.03)], .06, .028, base)
    F.taper([(.32, .82), (.38, .88), (.44, .95)], .03, .018, scale(base, .9))     # lower jaw, apart
    F.poly([(.33, .87), (.42, 1.0), (.43, .955)], (60, 30, 34))                   # open mouth gap
    F.dot(.415, 1.035, .022, BLACK)                                               # nose at the tip
    F.cap(.3, .8, .38, .87, .025, mix(base, (238, 232, 220), .55))                # pale throat / cheek
    F.dot(.27, .88, .018, EYE if not wolf else (235, 200, 80))
    if wolf:
        F.dot(.272, .88, .009, BLACK)
    # ears laid back along the skull
    for du, sh in ((-.04, .8), (0, 1.0)):
        F.poly([(.17 + du, .86), (.24 + du, .9), (.1 + du, .97)], scale(base, sh), (0, .5, .8))


def draw_fox(cv, ctx, inst):
    draw_canine(cv, ctx, inst, wolf=False)


def draw_wolf(cv, ctx, inst):
    draw_canine(cv, ctx, inst, wolf=True)


# ---------------------------------------------------------------- rabbit (sitting, side view)
def draw_rabbit(cv, ctx, inst):
    F = Frame(cv, ctx, inst)
    base = coat(inst)
    hare = (inst.word or "").startswith("hare")
    pat = fur(F, .14, 5)
    inner = PINK if inst.color not in ("pink", "red") else (250, 215, 220)
    tail = WHITE if inst.color != "white" else (225, 222, 215)
    el = .1 if hare else 0      # rule: hares have longer ears and legs
    if start_run(F, inst):
        # rule (night, run2): a running rabbit is mid-hop - body stretched long, hind feet kicked back, front paws
        # reaching, ears laid back, high over its shadow
        F.y -= .08 * F.s
        F.cap(.15, .56, -.08, .8 + el * .6, .045, scale(base, .75))
        F.cap(-.3, .24, -.62, .1, .07, scale(base, .9))
        F.ell(-.66, .08, .14, .04, scale(base, .9), rot=-.3)
        F.blob([("e", -.2, .32, .25, .2), ("e", .05, .36, .2, .18), ("c", .1, .42, .26, .52, .09),
                ("e", .32, .55, .13, .11)], base, pat)
        F.cap(.18, .3, .4, .16, .04, base)
        F.ell(.43, .15, .05, .03, scale(base, 1.05))
        F.ell(-.45, .36, .07, .07, tail)
        F.cap(.22, .6, -.02, .86 + el * .6, .05, base)
        F.cap(.2, .64, .02, .83 + el * .6, .022, inner, lit=False)
        F.dot(.35, .58, .022, EYE)
        F.ell(.45, .52, .022, .018, inner)
        motion_marks(F, -.75, (.5, .36, .24), .15)
        return
    # far ear (laid slightly back)
    F.cap(.17, .58, .05, .92 + el, .045, scale(base, .75))
    # body: big round haunch + chest + head as one mass
    F.blob([("e", -.12, .28, .27, .25), ("e", .08, .33, .2, .22), ("c", .12, .4, .24, .54, .1),
            ("e", .27, .58, .14, .12)], base, pat)
    # long hind foot
    F.ell(-.02, .04, .2, .045, scale(base, .9))
    # front paw
    F.cap(.2, .2, .23, .04, .04, base)
    F.ell(.26, .035, .05, .03, scale(base, 1.05))
    # cotton tail (rule: white puff at the back is the bunny signature)
    F.ell(-.38, .26, .07, .07, tail)
    # near ear: long, upright, pink inside
    F.cap(.22, .6, .16, .95 + el, .05, base)
    F.cap(.215, .65, .17, .91 + el, .022, inner, lit=False)
    F.dot(.3, .62, .022, EYE)
    F.dot(.305, .63, .007, (255, 255, 255))
    F.ell(.4, .56, .022, .018, inner)


# ---------------------------------------------------------------- big cats: lion + tiger
def draw_bigcat(cv, ctx, inst, kind):
    F = Frame(cv, ctx, inst)
    base = coat(inst)
    lion = kind == "lion"
    maned = lion and not (inst.word or "").startswith(("lioness", "cub"))
    belly = mix(base, (250, 240, 220), .7)
    if inst.color == "white":
        belly = (250, 248, 242)
    dark = (30, 24, 24) if inst.color != "black" else (90, 80, 70)
    per = max(3.2 * F.px, F.s * .085)

    def stripes(px, py, b):
        u, v = F.uv(px, py)
        ph = (u * F.s) / per + .5 * fbm(u * 6, v * 6, 4) + .25 * math.sin(v * 9)
        duty = .34 * min(1, max(0, (v - .4) / .2))
        return dark if (ph % 1.0) < duty else b

    def legstripes(px, py, b):
        u, v = F.uv(px, py)
        ph = (v * F.s) / per + .4 * fbm(u * 8, v * 8, 6)
        return dark if (ph % 1.0) < .28 and v > .08 else b

    under = body_belly(F, base, belly, .4, .5)
    pat = chain(fur(F, .12, 7), under, stripes) if not lion else chain(fur(F, .14, 7), under)
    lpat = legstripes if not lion else None
    far = scale(base, .7)
    run = start_run(F, inst)
    # tail: long, low, curling up at the end
    tpts = [(-.52, .6), (-.64, .5), (-.74, .4), (-.83, .38), (-.87, .45)]
    if run:
        tpts = [(-.52, .6), (-.66, .6), (-.8, .62), (-.92, .66), (-.98, .72)]
    F.taper(tpts, .028, .022, base, stripes if not lion else None)
    tip = tpts[-1]
    if lion:
        F.ell(tip[0] - .005, tip[1] + .02, .03, .045, (90, 52, 28))     # rule: lion tail ends in a dark tuft
    else:
        F.ell(tip[0], tip[1] + .01, .026, .03, dark)
    # far legs
    if run:
        gallop(F, (.3, .48), .06, .042, far, True, False, pattern=lpat, paw=far)
        gallop(F, (-.36, .5), .068, .042, far, False, False, pattern=lpat, paw=far)
    else:
        F.leg((.3, .48), (.31, .22), .33, .06, .042, far, pattern=lpat)
        F.leg((-.36, .5), (-.43, .24), -.37, .068, .042, far, pattern=lpat)
        F.ell(.36, .03, .065, .03, far)
        F.ell(-.34, .03, .065, .03, far)
    # body
    # rule: heavy shoulders and a slightly sagging belly line give the big-cat mass
    F.blob([("e", -.34, .57, .17, .17), ("c", -.34, .58, .25, .6, .16), ("e", .27, .6, .16, .19),
            ("e", -.04, .5, .26, .1), ("c", .3, .64, .44, .72, .11)], base, pat)
    mane = (120, 62, 28) if inst.color in (None, "yellow", "golden", "gold", "tan", "brown", "orange") \
        else scale(base, .62)
    if maned:
        # rule: the mane is a big shaggy disc around the head and down the chest, darker than the coat
        mpat = fur(F, .3, 11)
        F.ell(.36, .6, .13, .2, mane, rot=-.3, pattern=mpat)
        n = 12
        for i in range(n):
            a = i * 2 * math.pi / n
            F.ell(.45 + math.cos(a) * .17, .74 + math.sin(a) * .18, .07, .07, mane, pattern=mpat)
        F.ell(.45, .74, .2, .21, mane, pattern=mpat)
    # head
    F.ell(.52, .74, .12, .11, base, pattern=chain(fur(F, .1, 9), stripes) if not lion else fur(F, .1, 9))
    F.ell(.62, .68, .07, .06, belly)                # muzzle
    F.ell(.66, .7, .022, .018, (60, 35, 35) if lion else (200, 110, 110))
    if not maned:
        for du, sh in ((-.06, .8), (0, 1.0)):
            F.ell(.46 + du, .85, .035, .035, scale(base, sh))
            F.ell(.46 + du, .85, .018, .018, dark if not lion else scale(base, .6), lit=False)
    else:
        F.ell(.46, .86, .03, .03, base)
    F.dot(.58, .77, .018, EYE)
    if not lion:
        F.ell(.6, .79, .03, .012, WHITE, rot=.2, lit=False)
    # near legs
    if run:
        gallop(F, (.33, .48), .062, .044, base, True, True, pattern=lpat, paw=belly if not lion else base)
        gallop(F, (-.3, .5), .07, .044, base, False, True, pattern=lpat, paw=belly if not lion else base)
        motion_marks(F, -1.0, (.7, .55, .4), .07)
        return
    F.leg((.33, .48), (.34, .22), .37, .062, .044, base, pattern=lpat)
    F.leg((-.3, .5), (-.36, .24), -.31, .07, .044, base, pattern=lpat)
    F.ell(.4, .03, .068, .032, belly if not lion else base)
    F.ell(-.28, .03, .068, .032, belly if not lion else base)


def draw_lion(cv, ctx, inst):
    draw_bigcat(cv, ctx, inst, "lion")


def draw_tiger(cv, ctx, inst):
    draw_bigcat(cv, ctx, inst, "tiger")


# ---------------------------------------------------------------- penguin (standing, 3/4 side)
def draw_penguin(cv, ctx, inst):
    F = Frame(cv, ctx, inst)
    back = color_of(inst)          # prompt colour goes on the dark back (black by default)
    belly = WHITE if inst.color != "white" else (225, 225, 228)
    feet = (240, 140, 40)
    # feet
    F.ell(.02, .025, .1, .03, scale(feet, .85))
    F.ell(.1, .025, .1, .03, feet)
    # body: upright egg; back colour, then white belly toward the facing side
    F.blob([("e", -.02, .42, .26, .38), ("e", .02, .82, .17, .15)], back, fur(F, .08, 3))
    F.ell(.07, .4, .19, .33, belly)
    # rule: emperor-style yellow-orange ear patch makes it read "penguin" not "bowling pin"
    F.ell(.07, .74, .05, .07, (250, 190, 60), rot=-.3)
    # flipper
    F.ell(-.1, .48, .07, .24, scale(back, .8), rot=-.25)
    # beak
    F.poly([(.14, .86), (.3, .81), (.14, .79)], (240, 130, 40), (0, .2, .9))
    F.dot(.12, .87, .02, (250, 250, 250))
    F.dot(.125, .87, .011, EYE)


# ---------------------------------------------------------------- owl (front view, perched upright)
def _owl_on():
    import os
    return "qowl=0" not in os.environ.get("PYDRAW_EXP", "")


def draw_owl2(cv, ctx, inst):
    """(wave 14 figures2, qowl) an owl built the way a bird illustrator builds one: an egg-shaped body with the head
    sunk into it, folded wings OVERLAPPING the body sides with rows of covert scallops and long primary feathers whose
    tips cross under the tail, a pale breast with feather value steps (rows of U-scallops / bars / flecks), a facial
    disc with a dark ruff rim (barn owl = white heart face with a centre ridge), big eyes under frowning brow
    feathers, a small hooked beak low between them, feathered toes gripping the perch. Species by word: barn, snowy,
    tufted (eagle / horned / tawny default)."""
    F = Frame(cv, ctx, inst)
    w = (getattr(inst, "word", "") or "").lower()
    barn, snowy = "barn" in w, "snow" in w or inst.color == "white"
    base = coat(inst) if inst.color else ((205, 160, 95) if barn else (238, 236, 230) if snowy else (140, 100, 64))
    dk = scale(base, .55) if not snowy else (60, 56, 60)
    breast = (246, 238, 222) if barn else mix(base, (250, 242, 225), .5 if not snowy else .3)
    disc = (250, 246, 238) if barn or snowy else mix(base, (245, 232, 205), .6)
    iris = (20, 16, 18) if barn else (250, 206, 40)
    tufts = not barn and not snowy and "owlet" not in w
    asleep = inst.pose == "sleeping"

    def scallops(row_h, col_w, ink, thick=.14, start=0.0, mode="u"):
        def pat(px, py, b):
            u, v = F.uv(px, py)
            fv = v / row_h + start
            row = math.floor(fv)
            uu = (u / col_w + (.5 if row % 2 else 0)) % 1.0
            fv -= row
            if mode == "bar":                 # snowy: short dark bars
                return ink if abs(fv - .5) < thick and .2 < uu < .7 else b
            if mode == "dot":                 # barn: a few fine dots
                return ink if (fv - .5) ** 2 + (uu - .5) ** 2 < thick * thick * .4 else b
            arc = .2 + .55 * (2 * uu - 1) ** 2   # a U: low in the middle of the cell, up at the sides
            return ink if abs(fv - arc) < thick else b
        return pat
    # tail behind, primaries crossing over it later
    F.poly([(-.07, .14), (.07, .14), (.05, -.02), (-.05, -.02)], dk, (0, .2, .9))
    # body: one egg with the head sunk in (no neck)
    F.blob([("e", 0, .38, .29, .35), ("e", 0, .72, .27, .23)], base, fur(F, .1, 5))
    # breast with feather value steps
    mode = "bar" if snowy else "dot" if barn else "u"
    F.ell(.01 * F.f * 0, .33, .19, .27, breast,
          pattern=scallops(.06, .075, scale(base, .62) if not snowy else (70, 66, 70), .13 if mode == "u" else .1, mode=mode))
    # folded wings over the body sides: coverts (scallop rows) above, long primaries below, tips crossing at the tail
    for e in (-1, 1):
        F.ell(e * .21, .42, .12, .3, scale(base, .86), rot=e * .12,
              pattern=scallops(.07, .09, scale(base, .58) if not snowy else (70, 66, 70), .12,
                               mode="bar" if snowy else "u"))
        for k in range(3):
            uu = e * (.17 + k * .035)
            F.cap(uu, .3 - k * .02, e * (.06 + k * .02), .03 + k * .02, .022, scale(base, .74 - k * .06),
                  lit=True)
            F.cap(uu + e * .012, .29 - k * .02, e * (.072 + k * .02), .035 + k * .02, .006, dk, lit=False)
    # facial disc: dark ruff rim, then the pale disc(s)
    if barn:
        F.ell(0, .72, .235, .205, scale(base, .62))
        F.poly([(-.215, .79), (0, .86), (.215, .79), (.17, .6), (0, .53), (-.17, .6)], disc, (0, .1, 1))
        F.ell(-.1, .74, .11, .12, disc)
        F.ell(.1, .74, .11, .12, disc)
        F.cap(0, .86, 0, .7, .012, mix(disc, base, .45), lit=False)      # the heart's centre ridge
    else:
        for e in (-1, 1):
            F.ell(e * .115, .735, .145, .145, scale(base, .58) if not snowy else (200, 198, 196))
        for e in (-1, 1):
            F.ell(e * .115, .735, .125, .125, disc)
    # eyes under frowning brow feathers
    for e in (-1, 1):
        ex, ey = e * .1, .75
        if asleep:
            F.cap(ex - .05, ey, ex + .05, ey - .01, .012, (40, 30, 30), lit=False)
            continue
        F.ell(ex, ey, .08, .08, (30, 24, 24), lit=False)
        _pp_ = getattr(cv, "set_part", None)
        if _pp_:
            cv.set_part(100)          # the eye is a mark: its own colours, not banded with the disc
        F.ell(ex, ey, .068, .068, iris, lit=False)
        F.dot(ex, ey, .034 if not barn else .06, EYE)
        F.dot(ex + .02, ey + .022, .013, (255, 255, 255))
        if _pp_:
            cv.set_part(None)
        F.cap(ex - e * .075, ey + .075, ex + e * .055, ey + .055, .014, scale(base, .5) if not snowy else (150, 148, 150), lit=False)
    # beak: small hook low between the eyes
    F.poly([(-.028, .69), (.028, .69), (0, .6)], (120, 100, 80) if not snowy else (60, 56, 60), (0, .2, .9))
    if tufts:
        for e in (-1, 1):
            F.poly([(e * .1, .9), (e * .22, .9), (e * .25, 1.0)], base, (0, .4, .8))
            F.cap(e * .17, .91, e * .24, .99, .008, dk, lit=False)
    # feathered toes gripping the perch, dark talons
    for e in (-1, 1):
        for k in (-1, 0, 1):
            F.cap(e * .08 + k * .025, .06, e * .08 + k * .03, .015, .018, breast if not barn else (230, 215, 190))
            F.dot(e * .08 + k * .03, .005, .01, (40, 34, 30))


def draw_owl(cv, ctx, inst):
    if _owl_on():
        return draw_owl2(cv, ctx, inst)
    F = Frame(cv, ctx, inst)
    base = coat(inst)
    light = mix(base, (250, 240, 220), .55)
    disc = mix(base, (250, 240, 220), .7)
    t = .03      # rule: the face shifts slightly toward the facing side so left/right reads

    def chevrons(px, py, b):
        u, v = F.uv(px, py)
        ph = (v * 14 + abs(u) * 6) % 1.0
        return scale(b, .78) if ph < .22 and (noise(u * 30, v * 30, 2) > .35) else b
    # feet
    for du in (-.08, .08):
        F.ell(du, .03, .06, .03, (225, 180, 70))
    # body + head merged (rule: an owl is one tall barrel with no neck)
    F.blob([("e", 0, .4, .3, .36), ("e", 0, .75, .28, .22)], base, fur(F, .14, 5))
    # wings at the sides
    for e in (-1, 1):
        F.ell(e * .26, .42, .09, .28, scale(base, .78), rot=e * .1, pattern=fur(F, .2, 8))
    F.ell(t * .5, .33, .19, .25, light, pattern=chevrons)
    # ear tufts
    for e in (-1, 1):
        F.poly([(e * .12 + t, .9), (e * .28 + t, .87), (e * .27 + t, 1.0)], base, (0, .4, .8))
    # facial disc + huge eyes (rule: two big round forward eyes are the owl signature)
    for e in (-1, 1):
        F.ell(e * .12 + t, .76, .13, .13, disc)
    for e in (-1, 1):
        F.ell(e * .12 + t, .77, .08, .08, (245, 190, 40), lit=False)
        F.dot(e * .12 + t, .77, .045, EYE)
        F.dot(e * .12 + t + .02, .79, .014, (255, 255, 255))
    F.poly([(t - .035, .7), (t + .035, .7), (t, .62)], (90, 70, 50), (0, .2, .9))


# ---------------------------------------------------------------- butterfly (top view)
def draw_butterfly(cv, ctx, inst):
    F = Frame(cv, ctx, inst)
    wing = coat(inst)
    edge = BLACK if inst.color != "black" else (240, 160, 40)
    body = (45, 38, 36)
    cy = .45
    # rule: butterflies are seen from above with wings spread: big triangular forewings over round hindwings,
    # thick dark borders with pale spots, dark veins radiating from the body
    fore = [(.02, cy + .05), (.2, cy + .32), (.42, cy + .5), (.6, cy + .52), (.66, cy + .4), (.6, cy + .2),
            (.42, cy + .04), (.08, cy - .02)]
    hind = [(.02, cy - .02), (.3, cy - .02), (.46, cy - .14), (.44, cy - .32), (.3, cy - .43), (.12, cy - .38),
            (.03, cy - .16)]

    def inset(pts, k, cx, cyy):
        return [(cx + (u - cx) * k, cyy + (v - cyy) * k) for u, v in pts]

    def veins(px, py, b):
        u, v = F.uv(px, py)
        a = math.atan2(v - cy, abs(u) + 1e-6)
        return scale(b, .62) if (a * 4.2) % 1.0 < .08 else b
    for e in (-1, 1):
        for pts, c0 in ((hind, (.18, cy - .2)), (fore, (.34, cy + .25))):
            P = [(e * u, v) for u, v in pts]
            F.cv.poly([F.P(u, v) for u, v in P], ctx.L.shade(edge, 0, 0, 1))
            Q = inset(pts, .74, *c0)
            Q = [(e * u, v) for u, v in Q]
            F.cv.poly([F.P(u, v) for u, v in Q], lambda x, y, e=e: veins(x, y, ctx.L.shade(wing, 0, 0, 1)))
        for k in range(4):
            F.dot(e * (.4 + .07 * k), cy + .46 - .07 * k, .017, (250, 250, 245))
        F.dot(e * .36, cy - .34, .016, (250, 250, 245))
        F.dot(e * .43, cy - .22, .014, (250, 250, 245))
    F.cap(0, cy - .32, 0, cy + .25, .03, body)
    F.ell(0, cy + .29, .045, .045, body)
    for e in (-1, 1):
        F.cap(e * .02, cy + .31, e * .14, cy + .52, .009, body, lit=False)
        F.dot(e * .14, cy + .52, .022, body)


# ---------------------------------------------------------------- fish
def fish_shape(cv, L, cx, cy, ln, ang, f, col, fin, px=1.0):
    """Side-view fish centred at (cx, cy), length ln, nose-up angle ang, facing f."""
    dx, dy = f * math.cos(ang), -math.sin(ang)
    nx, ny = (dy, -dx) if f > 0 else (-dy, dx)      # perpendicular pointing "up" relative to the fish

    def P(a, b):            # a along the body (+ toward the nose), b up
        return (cx + dx * a * ln + nx * b * ln, cy + dy * a * ln + ny * b * ln)
    rot = math.atan2(dy, dx)
    # tail fin: forked
    cv.poly([P(-.36, 0), P(-.56, .2), P(-.5, 0), P(-.56, -.2)], L.shade(fin, 0, 0, 1))
    # dorsal + belly fins
    cv.poly([P(-.05, .14), P(.08, .14), P(-.16, .27)], L.shade(fin, 0, -.5, .8))
    cv.poly([P(-.1, -.13), P(.02, -.13), P(-.14, -.21)], L.shade(fin, 0, .5, .8))
    X, Y = P(0, 0)
    lit_ellipse(cv, L, X, Y, ln * .4, ln * .17, col, rot=rot)
    # rule: a pale belly and dark back give the fish a readable top/bottom
    X2, Y2 = P(.02, -.07)
    cv.ellipse(X2, Y2, ln * .3, ln * .07, mix(col, (255, 248, 230), .45), rot, alpha=.6)
    G1, G2 = P(.18, .1), P(.17, -.09)
    cv.capsule(G1[0], G1[1], G2[0], G2[1], max(.5 * px, ln * .012), scale(col, .6), alpha=.8)
    ex, ey = P(.27, .03)
    r = max(.7 * px, ln * .035)
    cv.ellipse(ex, ey, r, r, (250, 250, 250))
    cv.ellipse(ex, ey, r * .6, r * .6, EYE)


def draw_fish(cv, ctx, inst):
    c = coat(inst)
    fin = mix(c, (255, 230, 200), .25) if inst.color not in ("white",) else (230, 150, 70)
    f = -1 if inst.facing == "left" else 1
    px = getattr(cv, "unit", 1.0)
    if on_water(ctx, inst):
        # rule: a fish in water is shown LEAPING out of it over a splash, otherwise it's invisible
        ln = inst.w * .7
        cx, cy = inst.x + f * inst.w * .05, inst.y - inst.h * .58
        F = Frame(cv, ctx, inst)
        X0, _ = F.P(-.32, 0)
        ripple(cv, ctx, inst, X0, inst.y, inst.w * .2)
        splash(cv, inst, X0, inst.y, inst.w * .16, inst.rng)
        # arc of droplets trailing behind the leap
        for i in range(5):
            a = i / 4
            dx_, dy_ = F.P(-.3 + a * .1, .15 + a * .25)
            cv.ellipse(dx_, dy_, max(.6 * px, inst.h * .02), max(.6 * px, inst.h * .02), FOAM, alpha=.85)
        fish_shape(cv, ctx.L, cx, cy, ln, .5, f, c, fin, px)
    else:
        fish_shape(cv, ctx.L, inst.x, inst.y - inst.h * .5, inst.w * .9, .08, f, c, fin, px)


# ---------------------------------------------------------------- dragon
def draw_dragon(cv, ctx, inst):
    F = Frame(cv, ctx, inst)
    base = coat(inst)
    flying = inst.pose == "flying"
    belly = mix(base, (240, 215, 120), .6)
    # rule: wing membranes are a lighter, warmer tone of the body with dark bones, so the wings read against the sky
    memb = mix(base, (250, 225, 160), .3)
    bone = scale(base, .5)
    horn = (235, 225, 195)
    pat = chain(fur(F, .12, 13), body_belly(F, base, belly, .4, .5))
    v0 = -.04 if flying else -.08     # rule: the body sits low so the raised wings fill the top of the box

    def wing(dx, dv, sh):
        # rule: a bat wing = arm up to a high wrist, three finger bones fanning back, scalloped membrane between
        S = (.04 + dx, .6 + v0 + dv)
        W = (.0 + dx, 1.0 + dv)
        tips = [(-.62 + dx, .8 + dv), (-.44 + dx, .62 + dv + v0 * .5), (-.24 + dx, .55 + dv + v0)]
        scal = [(-.47 + dx, .75 + dv), (-.32 + dx, .63 + dv + v0 * .5)]
        pts = [S, W, tips[0], scal[0], tips[1], scal[1], tips[2], (-.1 + dx, .52 + v0 + dv)]
        F.poly(pts, scale(memb, sh), (0, -.2, .9))
        F.cap(S[0], S[1], W[0], W[1], .022, scale(bone, sh))
        for t in tips:
            F.cap(W[0], W[1], t[0], t[1], .012, scale(bone, sh), lit=False)
        F.poly([(W[0] - .01, W[1] - .01), (W[0] + .04, W[1] + .0), (W[0] + .01, W[1] - .05)], horn)
    wing(.12, -.03, .62)
    # far legs (rule: reptile legs are short, thick and bent, claws forward)
    if flying:
        F.taper([(.14, .42 + v0), (.2, .32 + v0), (.26, .3 + v0)], .045, .03, scale(base, .7))
        F.taper([(-.2, .42 + v0), (-.24, .3 + v0), (-.17, .24 + v0)], .06, .035, scale(base, .7))
    else:
        F.taper([(.16, .42), (.12, .22), (.18, .05)], .05, .04, scale(base, .7))
        F.taper([(-.2, .44), (-.3, .26), (-.22, .05)], .07, .045, scale(base, .7))
    # tail: long, sweeping, spade tip
    tail = [(-.24, .5 + v0), (-.42, .4 + v0), (-.58, .36 + v0), (-.68, .42 + v0), (-.72, .54 + v0)]
    F.taper(tail, .085, .022, base, pat)
    F.poly([(-.69, .52 + v0), (-.8, .62 + v0), (-.66, .66 + v0)], scale(base, .75), (0, 0, 1))
    # body + neck + head
    F.blob([("e", -.06, .54 + v0, .26, .16), ("e", .14, .58 + v0, .14, .15),
            ("c", .16, .62 + v0, .32, .8 + v0, .085), ("e", .38, .82 + v0, .1, .075)], base, pat)
    # snout + jaw
    F.taper([(.4, .83 + v0), (.5, .8 + v0), (.56, .78 + v0)], .06, .042, base)
    F.cap(.42, .77 + v0, .54, .755 + v0, .025, belly)
    # spikes along the back
    for i in range(8):
        t = i / 7
        u = -.5 + .78 * t
        if u < -.2:
            v = .5 + (u + .5) * .5
        elif u < .1:
            v = .69
        else:
            v = .69 + (u - .1) * 1.1
        F.poly([(u - .025, v + v0 - .01), (u + .025, v + v0 - .01), (u - .012, v + v0 + .05)], scale(base, .55), (0, .5, .8))
    # horns (rule: two back-swept horns + spade tail + bat wings = dragon, not dinosaur)
    for du, sh in ((-.03, .8), (.0, 1.0)):
        F.taper([(.36 + du, .87 + v0), (.3 + du, .93 + v0), (.24 + du, .96 + v0)], .022, .007, scale(horn, sh))
    F.dot(.42, .85 + v0, .018, (250, 210, 40))
    F.dot(.425, .85 + v0, .008, EYE)
    F.dot(.555, .8 + v0, .008, EYE)
    # near legs
    if flying:
        F.taper([(.17, .45 + v0), (.22, .35 + v0), (.28, .33 + v0)], .05, .032, base)
        F.taper([(-.16, .45 + v0), (-.2, .33 + v0), (-.12, .27 + v0)], .065, .036, base)
    else:
        F.taper([(.2, .42), (.17, .22), (.23, .05)], .055, .042, base)
        F.taper([(-.14, .44), (-.24, .26), (-.16, .05)], .075, .048, base)
        for u in (.27, -.11):
            F.ell(u, .025, .045, .022, horn)
    # near wing on top
    wing(0, 0, 1.0)


# ---------------------------------------------------------------- monkey + ape (sitting, 3/4 side)
def draw_primate(cv, ctx, inst, ape=False):
    F = Frame(cv, ctx, inst)
    word = inst.word or ""
    gorilla = ape and not word.startswith(("chimp", "orangutan", "bonobo"))
    base = coat(inst)
    if gorilla:
        face = (70, 64, 66) if inst.color != "black" else (95, 88, 90)
    else:
        face = (226, 182, 142)
    pat = fur(F, .2, 21)
    far = scale(base, .7)
    k = 1.25 if gorilla else 1.0
    import os as _os
    hang = (getattr(inst, "attach_kind", None) == "hang" or inst.pose == "hanging") and \
        dict(kv.split("=") for kv in _os.environ.get("PYDRAW_EXP", "").split(",") if "=" in kv).get("hang2", "1") != "0"
    if hang:
        # rule (night, hang2): hanging from a limb = both long arms straight up gripping the top of the box (where the
        # limb is), the body dangling below, legs hanging, a monkey's tail curling down (it sat in mid-air)
        if not ape:
            F.taper([(-.06, .28), (-.14, .16), (-.12, .05), (-.04, .03), (.0, .08)], .03, .026, base, pat)
        F.taper([(-.08, .6), (-.11, .8), (-.1, .98)], .055 * k, .045 * k, far)
        F.ell(-.1, .985, .045 * k, .03, face if not gorilla else scale(base, .7))
        F.blob([("e", .0, .4, .15 * k, .22), ("e", .02, .58, .15 * k, .12)], base, pat)
        for du, c_ in ((-.05, far), (.06, base)):
            F.taper([(du, .24), (du + .01, .12), (du + .02, .04)], .055 * k, .045 * k, c_, pat)
            F.ell(du + .04, .03, .05, .03, face if not gorilla else scale(base, .8))
        if gorilla:
            F.ell(.02, .45, .11, .13, scale(base, 1.25), pattern=pat)
        hu, hv = .06, .74
    # tail (rule: only monkeys have a long tail curling up behind; apes have none)
    if not ape and not hang:
        F.taper([(-.18, .18), (-.34, .12), (-.46, .2), (-.48, .38), (-.4, .5), (-.32, .44)], .035, .028, base, pat)
    if not hang:
        # far arm, long, hand on the ground
        F.taper([(.0, .58), (.14, .36), (.2, .06)], .06 * k, .045 * k, far)
        # body: pear, leaning forward; folded legs with knees forward
        F.blob([("e", -.04, .36, .2 * k, .26), ("e", .02, .56, .17 * k, .14), ("e", .1, .2, .17, .1)], base, pat)
        F.ell(.17, .06, .1, .045, face if not gorilla else scale(base, .8))     # foot
        if gorilla:
            F.ell(.03, .42, .13, .14, scale(base, 1.25), pattern=pat)           # chest
        # head
        hu, hv = .12, .74
    F.ell(hu - .02, hv, .15, .14, base, pattern=pat)
    if gorilla:
        F.ell(hu - .06, hv + .1, .1, .07, base, pattern=pat)                # rule: gorilla crest + heavy brow
        F.ell(hu + .07, hv - .01, .1, .095, face)
        F.cap(hu + .02, hv + .05, hu + .15, hv + .045, .03, scale(base, .8))
        F.ell(hu + .14, hv - .05, .06, .045, scale(face, .85))
    else:
        # rule: monkeys have a pale heart-shaped face mask and big round ears
        F.ell(hu - .1, hv + .01, .055, .06, base)
        F.ell(hu - .1, hv + .01, .032, .036, face)
        F.ell(hu + .07, hv + .02, .09, .085, face)
        F.ell(hu + .12, hv - .05, .07, .055, face)
    F.dot(hu + .07, hv + .03, .016, EYE)
    F.dot(hu + .14, hv + .03, .014, EYE)
    F.cap(hu + .1, hv - .08, hu + .17, hv - .075, .006, scale(face, .5), lit=False)
    # near arm
    if hang:
        F.taper([(.12, .6), (.16, .8), (.16, .98)], .06 * k, .05 * k, base, pat)
        F.ell(.16, .985, .05 * k, .032, face if not gorilla else scale(base, .7))
        return
    F.taper([(.04, .56), (.2, .36), (.26, .06)], .065 * k, .05 * k, base, pat)
    F.ell(.28, .04, .05 * k, .035, face if not gorilla else scale(base, .7))


def draw_monkey(cv, ctx, inst):
    draw_primate(cv, ctx, inst, ape=(inst.word or "").startswith(("ape", "chimp", "gorilla", "orangutan")))


def draw_ape(cv, ctx, inst):
    word = inst.word or ""
    if word.startswith(("chimp", "orangutan", "bonobo")):
        return draw_primate(cv, ctx, inst, ape=True)
    # rule: a gorilla walks on its knuckles: huge shoulder hump, long thick arms, short legs, low head
    F = Frame(cv, ctx, inst)
    base = coat(inst)
    face = mix(base, (120, 112, 115), .55) if inst.color in (None, "black") else scale(base, .7)
    far = scale(base, .68)
    silver = (175, 172, 170)

    def pat(px, py, b):
        u, v = F.uv(px, py)
        b = scale(b, .9 + .2 * fbm(u * 10, v * 10, 21))
        if inst.color is None and v > .6 and -.3 < u < .08:
            b = mix(b, silver, min(.7, (v - .6) * 5))         # rule: silverback saddle
        return b
    F.taper([(.2, .62), (.28, .34), (.31, .05)], .075, .06, far)
    F.ell(.33, .035, .065, .04, scale(far, .9))
    F.taper([(-.28, .45), (-.33, .24), (-.27, .05)], .08, .06, far)
    F.blob([("e", .06, .6, .27, .24), ("e", -.26, .46, .18, .17), ("c", -.26, .47, .06, .6, .16)], base, pat)
    F.ell(.3, .78, .07, .06, base, pattern=pat)                     # crest
    F.ell(.35, .68, .12, .115, base, pattern=pat)
    F.ell(.4, .66, .08, .08, face)
    F.cap(.35, .73, .47, .72, .028, scale(base, .8))                 # brow ridge
    F.ell(.45, .62, .055, .045, scale(face, .9))
    F.dot(.43, .69, .015, EYE)
    F.dot(.48, .64, .01, (25, 22, 22))
    F.taper([(.18, .62), (.24, .34), (.26, .05)], .09, .07, base, pat)
    F.ell(.28, .035, .075, .045, scale(base, .85))
    F.taper([(-.22, .45), (-.25, .24), (-.18, .05)], .085, .065, base, pat)
    F.ell(-.15, .03, .08, .035, scale(base, .85))


# ---------------------------------------------------------------- pig
def draw_pig(cv, ctx, inst):
    F = Frame(cv, ctx, inst)
    base = coat(inst)
    snout = mix(base, (230, 120, 130), .35) if inst.color in (None, "pink") else scale(base, .82)
    far = scale(base, .75)
    hoof = (90, 60, 55)
    # curly tail (rule: a corkscrew tail)
    for i in range(10):
        a = i * .9
        u, v = -.53 - .04 * math.cos(a) - i * .004, .6 + .04 * math.sin(a)
        F.dot(u, v, .016, scale(base, .9))
    # far legs: short
    F.cap(.26, .3, .27, .05, .055, far)
    F.cap(-.32, .3, -.33, .05, .06, far)
    F.ell(.27, .03, .05, .03, hoof)
    F.ell(-.33, .03, .05, .03, hoof)
    # body: one fat barrel + big round head (rule: barrel body, no neck)
    F.blob([("e", -.04, .5, .48, .27), ("e", .38, .53, .17, .19)], base, fur(F, .08, 4))
    # snout disc
    F.ell(.57, .48, .05, .075, snout)
    F.dot(.585, .5, .013, scale(snout, .5))
    F.dot(.585, .46, .013, scale(snout, .5))
    # floppy ear pointing forward
    F.poly([(.36, .68), (.46, .73), (.5, .62)], scale(base, .92), (0, .4, .8))
    F.dot(.47, .6, .018, EYE)
    # near legs
    F.cap(.3, .3, .31, .05, .058, base)
    F.cap(-.28, .3, -.29, .05, .063, base)
    F.ell(.31, .03, .055, .03, hoof)
    F.ell(-.29, .03, .055, .03, hoof)


# ---------------------------------------------------------------- chicken (hen / rooster / chick)
def draw_chicken(cv, ctx, inst):
    F = Frame(cv, ctx, inst)
    word = inst.word or ""
    base = coat(inst)
    leg = (232, 180, 60)
    red = (215, 40, 40) if inst.color not in ("red",) else (250, 200, 60)
    if word.startswith("chick") and not word.startswith("chicken"):
        # rule: a chick is a round yellow fluff ball with a tiny beak and no comb
        for du in (-.05, .05):
            F.cap(du, .14, du + .02, .03, .018, leg)
            F.ell(du + .05, .02, .06, .018, leg)
        F.blob([("e", -.02, .36, .3, .25), ("e", .14, .66, .18, .17)], base, fur(F, .1, 5))
        F.ell(-.08, .38, .14, .1, scale(base, .88), rot=.2)
        F.poly([(.3, .7), (.4, .66), (.3, .62)], (240, 140, 40), (0, .2, .9))
        F.dot(.22, .7, .025, EYE)
        F.dot(.225, .71, .008, (255, 255, 255))
        return
    rooster = word.startswith(("rooster", "cock"))
    if rooster and not inst.color:
        base = color_of(inst, (178, 78, 36))     # rule: an un-coloured rooster is red-brown, not a white hen
    # legs
    for du, sh in ((-.05, .8), (.05, 1.0)):
        F.cap(du, .3, du + .02, .04, .022, scale(leg, sh))
        F.ell(du + .06, .025, .07, .02, scale(leg, sh))
    if rooster:
        # rule: a rooster carries a tall arching dark tail plume
        tail = (30, 60, 50)
        for k, (r, a0) in enumerate(((.26, .2), (.3, .5), (.24, .8))):
            pts = [(-.2 - math.sin(t * 1.6 + a0) * r * .8 - .05 * t, .5 + math.cos(t * 1.4) * r * .2 + t * .45 - t * t * .25)
                   for t in (0, .3, .6, .9, 1.2)]
            F.taper(pts, .04, .02, scale(tail, .8 + .1 * k))
    # body
    F.blob([("e", -.03, .48, .28, .2), ("e", -.24, .6, .1, .16), ("e", .15, .52, .15, .17),
            ("c", .15, .58, .22, .76, .08), ("e", .24, .8, .09, .085)], base, fur(F, .1, 7))
    if rooster and inst.color is None:
        F.taper([(.14, .62), (.18, .72), (.22, .78)], .07, .05, (225, 165, 60))      # golden hackles
        F.ell(.24, .8, .085, .08, base)
    F.ell(-.04, .5, .17, .1, scale(base, .85), rot=.1)          # wing
    # comb + wattle + beak (rule: the red comb on top is the chicken signature)
    cs = 1.4 if rooster else 1.0
    for i, du in enumerate((-.04, .0, .04)):
        F.ell(.22 + du, .89 + .01 * (i == 1) * cs, .03 * cs, .035 * cs, red)
    F.ell(.29, .7, .028, .045 * cs, red)
    F.poly([(.31, .83), (.4, .8), (.31, .77)], (240, 180, 50), (0, .2, .9))
    F.dot(.27, .83, .016, EYE)


# ---------------------------------------------------------------- deer (stag / doe / fawn / reindeer)
def draw_deer(cv, ctx, inst):
    F = Frame(cv, ctx, inst)
    word = inst.word or ""
    rein = word.startswith(("reindeer", "caribou"))
    antlers = not word.startswith(("doe", "fawn"))
    fawn = word.startswith("fawn")
    base = coat(inst)
    belly = mix(base, (245, 236, 220), .6)
    far = scale(base, .72)
    qd_ = _owl_on() and "qdeer=0" not in __import__("os").environ.get("PYDRAW_EXP", "")
    # (qdeer) the pale belly follows the tucked-up underline: only a thin band under the ribcage (a broad pale fade
    # under the new deep chest read as a hanging sack - critic6)
    pat = chain(fur(F, .12, 6), body_belly(F, base, belly, .36, .41) if qd_ else body_belly(F, base, belly, .44, .5))
    if fawn:
        p0 = pat

        def pat(px, py, b):     # rule: fawns are spotted along the back
            u, v = F.uv(px, py)
            b = p0(px, py, b)
            if v > .5 and -.38 < u < .22 and noise(u * 20, v * 20, 9) > .62:
                return (245, 240, 230)
            return b
    run = start_run(F, inst)
    # white tail flag
    F.ell(-.38, .54 + (.04 if run else 0), .03, .045, (245, 240, 232))
    # far legs: long and thin
    if run:
        gallop(F, (.22, .42), .04, .022, far, True, False, HOOF)
        gallop(F, (-.3, .45), .048, .022, far, False, False, HOOF)
    else:
        F.leg((.22, .42), (.24, .2), .25, .04, .022, far, HOOF, .025)
        F.leg((-.3, .45), (-.36, .22), -.31, .048, .022, far, HOOF, .025)
    # body + neck + head (rule: the head sits low enough that big antlers fit above it)
    from .animals import graze_on
    if graze_on(inst) and not run:
        # rule (qgraze): a grazing / drinking deer lowers its long neck, the head hangs muzzle-down at the ground
        F.blob([("e", -.27, .5, .13, .12), ("c", -.27, .5, .2, .5, .11), ("e", .2, .52, .12, .13)], base, pat)
        F.bend(.2, .55, 1.9, 2.0)
        F.taper([(.2, .55), (.27, .625), (.34, .7)], .085, .055, base, pat)   # thick at the shoulders, thin at the head
        F.bend(.35, .71, -.75, 1 / 2.0, add=True)
        F.ell(.36, .72, .065, .055, base, pattern=pat)
    elif _owl_on() and "qdeer=0" not in __import__("os").environ.get("PYDRAW_EXP", ""):
        # rule (wave 14 figures2, qdeer): a deer is built from its anatomy, not a capsule plank - a deep ribcage
        # (oval, lowest behind the forelegs), a slim waist whose belly line tucks UP toward the flank, a round haunch,
        # the withers a little higher than the croup, and a neck that rises from the chest thick at the base and
        # tapers to a wedge head
        F.blob([("e", .1, .5, .17, .145), ("e", -.27, .53, .12, .12), ("c", -.24, .56, .08, .56, .088),
                ("e", .17, .6, .08, .07), ("c", .2, .58, .33, .71, .065), ("e", .36, .72, .062, .052)], base, pat)
    else:
        F.blob([("e", -.27, .5, .13, .12), ("c", -.27, .5, .2, .5, .11), ("e", .2, .52, .12, .13),
                ("c", .22, .55, .34, .7, .06), ("e", .36, .72, .065, .055)], base, pat)
    if rein:
        F.ell(.26, .58, .08, .1, (240, 236, 226), rot=-.4)    # rule: reindeer have a white neck ruff
    F.taper([(.37, .72), (.44, .68), (.48, .66)], .046, .03, base)
    F.dot(.49, .665, .014, (25, 20, 20))
    F.dot(.385, .735, .013, EYE)
    # ears: big, sideways
    F.ell(.31, .77, .05, .022, scale(base, .9), rot=.5)
    if antlers:
        # rule: branching antlers = deer; reindeer antlers are bigger and sweep forward
        ac = (196, 172, 130)
        A = 1.2 if rein else 1.0
        for du, sh in ((-.06, .78), (0, 1.0)):
            c = scale(ac, sh)
            F.taper([(.34 + du, .76), (.28 + du, .85), (.27 + du, .94), (.32 + du * A, 1.0)], .016, .011, c)
            for (bu, bv), (tu, tv) in (((.33, .78), (.4, .82)), ((.29, .85), (.37 * A, .9)),
                                       ((.275, .92), (.35 * A, .97)), ((.28, .9), (.2, .97))):
                F.cap(bu + du, bv, tu + du, tv, .01, c)
    F.unbend()
    # near legs
    if run:
        gallop(F, (.24, .42), .042, .023, base, True, True, HOOF)
        gallop(F, (-.26, .45), .05, .023, base, False, True, HOOF)
        motion_marks(F, -.5, (.6, .48, .36), .07)
        return
    F.leg((.24, .42), (.26, .2), .28, .042, .023, base, HOOF, .025)
    F.leg((-.26, .45), (-.31, .22), -.26, .05, .023, base, HOOF, .025)


# ---------------------------------------------------------------- flamingo (one leg)
def draw_flamingo(cv, ctx, inst):
    F = Frame(cv, ctx, inst)
    base = coat(inst)
    leg = mix(base, (230, 110, 120), .3)
    wing = scale(base, .85)
    # rule: flamingos stand on ONE thin leg with the other folded up into a backward knee
    F.cap(0, .5, .0, .26, .012, leg)
    F.cap(0, .26, .0, .02, .012, leg)
    F.ell(.04, .015, .05, .015, scale(leg, .85))
    F.cap(0, .48, .07, .36, .012, scale(leg, .85))
    F.cap(.07, .36, -.02, .42, .012, scale(leg, .85))
    # body: tilted teardrop with a pointed tail
    F.blob([("e", -.02, .58, .17, .1), ("c", -.1, .6, -.24, .64, .04)], base, fur(F, .1, 3))
    F.ell(-.06, .6, .12, .07, wing, rot=.15)
    F.cap(-.17, .6, -.24, .63, .02, (40, 30, 35))      # black flight feathers
    # S-shaped neck
    F.taper([(.1, .62), (.16, .72), (.12, .82), (.07, .89), (.09, .95), (.14, .97)], .028, .02, base)
    F.ell(.14, .965, .04, .032, base)
    # bent beak: pale with a black tip
    F.taper([(.17, .97), (.22, .96), (.25, .93)], .022, .016, (245, 235, 220))
    F.taper([(.245, .935), (.26, .9)], .016, .01, (30, 26, 28))
    F.dot(.14, .975, .01, EYE)
    if on_water(ctx, inst):
        X0, _ = F.P(0, 0)
        ripple(cv, ctx, inst, X0, inst.y, inst.w * .3, .6)


# ---------------------------------------------------------------- frog (squatting)
def draw_frog(cv, ctx, inst):
    F = Frame(cv, ctx, inst)
    base = coat(inst)
    belly = mix(base, (240, 240, 190), .55)
    dark = scale(base, .62)
    pat = chain(body_belly(F, base, belly, .22, .34),
                lambda px, py, b: dark if noise(F.uv(px, py)[0] * 14, F.uv(px, py)[1] * 14, 3) > .78 else b)
    # far hind leg + foot
    F.ell(-.22, .3, .2, .14, scale(base, .75))
    F.ell(-.02, .04, .22, .045, scale(base, .7))
    # body: wide, front raised (rule: a squat frog has a sloped back and a wide flat mouth)
    F.ell(.0, .38, .4, .25, base, rot=.25, pattern=pat)
    F.ell(.22, .5, .23, .2, base, pattern=pat)
    # near hind leg: folded thigh with a long webbed foot on the ground
    F.ell(-.22, .27, .2, .15, base, rot=.4, pattern=pat)
    F.ell(-.05, .045, .25, .05, scale(base, .9))
    # front leg
    F.cap(.25, .32, .3, .06, .045, base)
    F.ell(.34, .04, .07, .03, scale(base, .9))
    # mouth line
    F.cap(.43, .44, .16, .44, .008, scale(base, .4), lit=False)
    # bulging eyes on top
    for du, sh in ((-.1, .8), (0, 1.0)):
        F.ell(.22 + du, .7, .1, .1, scale(base, sh))
        F.ell(.24 + du, .71, .065, .065, (230, 200, 60), lit=False)
        F.cap(.21 + du, .71, .27 + du, .71, .022, EYE, lit=False)


# ---------------------------------------------------------------- turtle / tortoise
def draw_turtle(cv, ctx, inst):
    F = Frame(cv, ctx, inst)
    tort = (inst.word or "").startswith("tortoise")
    shell = coat(inst)
    skin = (150, 160, 100) if not tort else (150, 135, 110)
    if inst.color in ("green",):
        skin = (175, 175, 120)
    line = scale(shell, .55)
    dome = 1.0 if tort else .8
    cell = max(4.0 * F.px, F.s * .16)

    def scutes(px, py, b):
        # rule: the shell is tiled with big polygon scutes (jittered cells with dark seams)
        gx, gy = ((px - F.x) * F.f) / cell, (F.y - py) / (cell * .8)
        ix, iy = math.floor(gx), math.floor(gy)
        d1 = d2 = 9.0
        for jj in (-1, 0, 1):
            for ii in (-1, 0, 1):
                cx, cy = ix + ii + .5 + (noise(ix + ii, iy + jj, 5) - .5) * .5, iy + jj + .5
                d = math.hypot(gx - cx, gy - cy)
                if d < d1:
                    d1, d2 = d, d1
                elif d < d2:
                    d2 = d
        return line if (d2 - d1) < .16 else scale(b, .95 + .1 * (1 - d1))
    # far legs
    # rule: stumpy elephant-like legs splayed outward, never thin table legs
    F.cap(.22, .2, .3, .04, .065, scale(skin, .75))
    F.cap(-.22, .2, -.3, .04, .065, scale(skin, .75))
    # head + neck poking out
    F.taper([(.3, .3), (.42, .36), (.5, .4)], .07, .065, skin)
    F.ell(.53, .42, .1, .08, skin)
    F.dot(.57, .45, .018, EYE)
    F.cap(.58, .38, .62, .39, .006, scale(skin, .5), lit=False)
    F.ell(-.46, .22, .05, .03, skin)          # tail
    # shell: dome cut flat at the rim
    with clip_above(cv, F.P(0, .2)[1]):
        F.ell(0, .2, .44, .62 * dome, shell, pattern=scutes)
    F.cap(-.44, .2, .44, .2, .04, mix(shell, (200, 180, 120), .3))      # rim
    # near legs: stubby
    F.cap(.27, .18, .34, .04, .07, skin)
    F.cap(-.18, .18, -.25, .04, .07, skin)
    for u in (.37, -.22):
        F.ell(u, .02, .05, .02, scale(skin, .8))


# ---------------------------------------------------------------- snake
def draw_snake(cv, ctx, inst):
    F = Frame(cv, ctx, inst)
    base = coat(inst)
    dark = scale(base, .55)
    belly = mix(base, (240, 230, 180), .5)
    # rule: the body lies in S-waves on the ground and the front third rears up into an S with the head forward
    pts = []
    for i in range(22):
        t = i / 21
        u = -.95 + t * 1.25
        v = .07 + .045 * math.sin(t * 13)
        pts.append((u, v))
    pts += [(.33, .12), (.38, .22), (.36, .36), (.3, .48), (.31, .6), (.38, .68)]
    per = max(3 * F.px, F.s * .09)

    def bands(px, py, b):
        u, v = F.uv(px, py)
        return dark if ((u + v) * F.s / per) % 1.0 < .3 else b
    n = len(pts) - 1
    for i in range(n):
        r = .025 + .06 * min(1, i / 14)
        F.cap(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], r, base, bands)
    # head: wider than the neck, flat, pointing forward
    F.ell(.44, .7, .1, .065, base, rot=-.1)
    F.cap(.36, .64, .5, .66, .025, belly)
    F.dot(.46, .73, .018, (240, 210, 60))
    F.dot(.465, .73, .009, EYE)
    # forked tongue
    red = (220, 40, 50)
    F.cap(.53, .68, .61, .68, .007, red, lit=False)
    F.cap(.61, .68, .65, .70, .006, red, lit=False)
    F.cap(.61, .68, .65, .66, .006, red, lit=False)


# ---------------------------------------------------------------- whale (breaching back + fluke + spout)
def draw_whale(cv, ctx, inst):
    F = Frame(cv, ctx, inst)
    base = coat(inst)
    belly = mix(base, (235, 238, 240), .55)
    px = getattr(cv, "unit", 1.0)
    if on_water(ctx, inst):
        # rule: a whale at sea = a long dark back breaking the surface, a raised tail fluke and a blow spout
        X0, _ = F.P(0, 0)
        ripple(cv, ctx, inst, X0 + F.f * inst.w * .08, inst.y, inst.w * .42)
        with clip_above(cv, inst.y):
            # rule: the back is a long low arc running from the head right into the raised tail stock
            F.blob([("e", .1, -.06, .46, .36), ("c", -.3, -.02, -.5, .08, .1)], base)
            F.cap(.3, .2, .45, .05, .03, scale(base, .5), lit=False)          # mouth line
            F.dot(.38, .14, .02, EYE)
        # tail stock + fluke rising out of the water behind
        F.taper([(-.42, .0), (-.5, .2), (-.56, .42), (-.58, .58)], .09, .05, base)
        F.poly([(-.58, .56), (-.86, .74), (-.75, .8), (-.6, .68), (-.5, .8), (-.36, .78)], scale(base, .9), (0, .3, .9))
        splash(cv, inst, F.P(-.42, 0)[0], inst.y, inst.w * .08, inst.rng)
        # spout: a V of white spray above the blowhole
        sx, sy = F.P(.22, .28)
        # rule: the blow is two jets arcing outward from the blowhole and falling as spray (classic whale spout)
        hh = inst.h
        r = max(.6 * px, hh * .028)
        for e in (-1, 1):
            pts = [(0, 0), (e * .03, -.22), (e * .1, -.36), (e * .19, -.38), (e * .25, -.3)]
            for (ax, ay), (bx, by) in zip(pts, pts[1:]):
                cv.capsule(sx + ax * hh, sy + ay * hh, sx + bx * hh, sy + by * hh, r, FOAM, alpha=.85)
            for k in range(3):
                cv.ellipse(sx + e * (.27 + .03 * k) * hh, sy - (.24 - .07 * k) * hh, r * .9, r * .9, FOAM, alpha=.8)
        cv.ellipse(sx, sy - .3 * hh, hh * .06, hh * .08, FOAM, alpha=.85)
        return
    # out of water: full side view
    F.blob([("e", .05, .45, .45, .25), ("c", -.3, .45, -.6, .52, .1)], base, body_belly(F, base, belly, .25, .4))
    F.poly([(-.6, .5), (-.85, .7), (-.78, .52), (-.85, .32)], base, (0, 0, 1))
    F.ell(.15, .3, .12, .04, scale(base, .8), rot=-.4)
    F.cap(.3, .4, .48, .36, .01, scale(base, .5), lit=False)
    F.dot(.35, .48, .02, EYE)


# ---------------------------------------------------------------- dolphin (leaping)
def draw_dolphin(cv, ctx, inst):
    F = Frame(cv, ctx, inst)
    base = coat(inst)
    belly = mix(base, (240, 242, 245), .65)
    water = on_water(ctx, inst)
    # rule: a dolphin is drawn mid-leap: an arched body, curved dorsal fin, beak pointing down-forward
    path = [(-.46, .14), (-.34, .4), (-.15, .6), (.08, .66), (.27, .58), (.4, .44), (.47, .34)]
    radii = [.025, .07, .11, .12, .1, .07, .045]
    if water:
        X0 = F.P(-.47, 0)[0]
        splash(cv, inst, X0, inst.y, inst.w * .12, inst.rng)
    # fluke
    F.poly([(-.44, .16), (-.6, .2), (-.5, .08), (-.4, -.02), (-.4, .1)], scale(base, .85), (0, 0, 1))
    # flipper (far)
    F.ell(.2, .48, .07, .025, scale(base, .7), rot=-.9)
    for i in range(len(path) - 1):
        a, b = path[i], path[i + 1]
        F.cap(a[0], a[1], b[0], b[1], radii[i] * .5 + radii[i + 1] * .5, base,
              body_belly(F, base, belly, .3, .5) if i > 2 else None)
    # belly stripe along the underside of the arc
    F.taper([(-.2, .5), (0, .55), (.2, .51), (.33, .42)], .03, .035, belly)
    # beak + melon
    F.taper([(.44, .38), (.5, .3), (.53, .26)], .035, .018, base)
    F.cap(.43, .34, .52, .26, .008, scale(base, .5), lit=False)
    F.dot(.37, .48, .016, EYE)
    # dorsal fin: curved back
    F.poly([(-.02, .7), (.12, .74), (-.08, .87), (-.1, .84)], scale(base, .9), (0, -.3, .9))
    # near flipper
    F.ell(.24, .46, .08, .028, scale(base, .9), rot=-.9)
    if water:
        ripple(cv, ctx, inst, X0, inst.y, inst.w * .14, .7)


# ---------------------------------------------------------------- unicorn
RAINBOW = [(230, 50, 50), (245, 145, 40), (245, 220, 60), (70, 180, 80), (60, 120, 220), (140, 80, 200)]


def draw_unicorn(cv, ctx, inst):
    F = Frame(cv, ctx, inst)
    from .animals import rear_frame
    rear_frame(F, inst)
    base = coat(inst)
    pat = fur(F, .08)
    far = scale(base, .78)
    hoof = (210, 180, 90)
    # rule: a rainbow tail and mane, a golden spiral horn and a pale coat = unicorn
    for k, c in enumerate(RAINBOW):
        d = (k - 2.5) * .022
        F.taper([(-.46, .72 + d * .5), (-.55, .6 + d), (-.6, .45 + d), (-.59, .3 + d), (-.54, .2 + d)], .03, .02, c)
    F.leg((.24, .48), (.28, .22), .27, .056, .03, far, hoof)
    F.leg((-.3, .5), (-.38, .23), -.33, .066, .03, far, hoof)
    F.blob([("e", -.28, .57, .18, .18), ("e", 0, .545, .34, .17), ("e", .25, .57, .16, .18),
            ("c", .25, .6, .32, .74, .14), ("c", .32, .74, .38, .85, .11), ("c", .38, .85, .43, .92, .08)], base, pat)
    for k, c in enumerate(RAINBOW):
        d = k * .022 - .05
        F.taper([(.2 - d * .6, .74 + d), (.27 - d * .6, .85 + d), (.34 - d * .6, .93 + d), (.39 - d * .4, .97 + d * .5)],
                .022, .02, c)
    F.ell(.455, .9, .075, .065, base, pattern=pat)
    F.taper([(.45, .91), (.53, .84), (.6, .77)], .062, .046, base, pat)
    F.ell(.605, .77, .048, .043, mix(base, (240, 190, 200), .4))
    for du, sh in ((.0, .85), (-.035, 1.0)):
        F.poly([(.41 + du, .955), (.445 + du, .955), (.425 + du, 1.0)], scale(base, sh), (0, .6, .8))
    # spiral horn
    hb, ht = (.47, .96), (.56, 1.12)
    F.poly([(hb[0] - .02, hb[1]), (hb[0] + .025, hb[1] - .01), ht], (240, 200, 70), (0, -.3, .9))
    for t in (.2, .45, .7):
        a = (hb[0] + (ht[0] - hb[0]) * t, hb[1] + (ht[1] - hb[1]) * t)
        F.cap(a[0] - .015 * (1 - t), a[1] + .005, a[0] + .015 * (1 - t), a[1] - .01, .004, (190, 140, 40), lit=False)
    F.dot(.485, .905, .013, EYE)
    F.leg((.27, .48), (.31, .22), .33, .06, .032, base, hoof)
    F.leg((-.26, .51), (-.35, .23), -.29, .07, .032, base, hoof)


# ---------------------------------------------------------------- dinosaur (T-rex)
def draw_dinosaur(cv, ctx, inst):
    F = Frame(cv, ctx, inst)
    base = coat(inst)
    belly = mix(base, (235, 220, 160), .5)
    far = scale(base, .7)
    pat = chain(fur(F, .1, 15), body_belly(F, base, belly, .42, .55))
    # rule: T-rex = huge head, tiny arms, two thick legs and a long horizontal tail balancing the body
    F.taper([(-.08, .5), (-.06, .3), (-.0, .05)], .09, .05, far)
    F.ell(.04, .03, .07, .03, far)
    F.taper([(-.22, .6), (-.42, .55), (-.58, .48), (-.72, .4)], .13, .02, base, pat)
    F.blob([("e", -.08, .58, .22, .17), ("c", .08, .62, .24, .8, .1),
            ("e", .34, .86, .18, .1), ("e", -.1, .5, .14, .16)], base, pat)
    # open jaw + teeth (rule: the head is huge and boxy with a toothy jaw)
    F.poly([(.22, .8), (.52, .77), (.5, .72), (.24, .72)], scale(base, .85), (0, .3, .9))
    F.cap(.3, .79, .52, .785, .007, (40, 20, 20), lit=False)
    for i in range(5):
        u = .32 + i * .04
        F.poly([(u, .785), (u + .02, .785), (u + .01, .76)], (245, 240, 225))
    F.dot(.35, .9, .02, (240, 200, 50))
    F.dot(.355, .9, .01, EYE)
    F.cap(.3, .93, .4, .935, .015, scale(base, .75))
    # tiny arms
    F.taper([(.17, .58), (.23, .52), (.26, .54)], .02, .014, scale(base, .9))
    # near leg: thick thigh
    F.ell(-.04, .42, .12, .17, base, rot=.3, pattern=pat)
    F.taper([(.0, .32), (-.04, .18), (.04, .05)], .07, .045, base)
    F.ell(.09, .03, .08, .03, base)


# ---------------------------------------------------------------- squirrel (sitting upright)
def draw_squirrel(cv, ctx, inst):
    F = Frame(cv, ctx, inst)
    base = coat(inst)
    belly = mix(base, (245, 235, 215), .65)
    # rule: the huge bushy tail -- a broad fluffy plume (soft blob, wider than the body) rising in an S behind the
    # back and curling its tip forward over the head -- is the squirrel signature; a thin tube tail reads as a worm
    tail = scale(base, .9)
    F.blob([("e", -.22, .22, .14, .15), ("e", -.36, .45, .19, .2), ("e", -.33, .7, .19, .16),
            ("e", -.17, .84, .15, .11), ("e", -.03, .82, .08, .07)], tail, fur(F, .3, 4))
    F.ell(-.42, .52, .06, .14, lighter(tail, .25), alpha=.45)
    # sitting body (upright pear) + big head with a short snout
    F.blob([("e", .04, .3, .17, .25), ("e", .17, .6, .135, .12), ("e", .27, .57, .07, .06)], base, fur(F, .12, 8))
    F.ell(.1, .33, .085, .17, belly)
    F.ell(-.06, .15, .14, .12, base, pattern=fur(F, .12, 8))      # haunch
    F.ell(.04, .03, .13, .03, scale(base, .85))                    # foot
    # acorn in front paws
    F.ell(.24, .44, .045, .05, (150, 100, 50))
    F.ell(.24, .48, .05, .025, (100, 70, 40))
    F.cap(.14, .48, .22, .45, .028, base)
    F.poly([(.07, .68), (.15, .69), (.09, .83)], base, (0, .5, .8))   # pointed tufted ear
    F.poly([(.09, .7), (.13, .7), (.1, .78)], scale(base, .6), (0, .5, .8))
    F.dot(.2, .63, .028, EYE)
    F.dot(.207, .64, .009, (255, 255, 255))
    F.dot(.33, .58, .015, (40, 30, 30))


# ---------------------------------------------------------------- panda (sitting, front)
def draw_panda(cv, ctx, inst):
    F = Frame(cv, ctx, inst)
    white = coat(inst)
    blk = BLACK if inst.color != "black" else (235, 232, 226)
    t = .03
    # bamboo stalk held in the arm
    F.cap(.24, .15, .12, .78, .025, (110, 170, 70))
    F.cap(.2, .35, .21, .34, .03, (80, 130, 50))
    # rule: a white body with black legs, black arms joined by a black shoulder band, black ears and eye patches
    F.ell(0, .38, .3, .32, white)
    # rule: black hind legs splay forward as soft ovals (no pale pads, which read as wheels)
    F.ell(-.2, .1, .12, .1, blk, rot=.35)
    F.ell(.2, .1, .12, .1, blk, rot=-.35)
    F.cap(-.28, .58, .28, .58, .085, blk)
    F.cap(-.26, .55, -.22, .3, .075, blk)
    F.cap(.26, .55, .2, .38, .075, blk)
    # head
    for e in (-1, 1):
        F.ell(e * .16 + t, .93, .07, .065, blk)
    F.ell(t, .79, .23, .19, white)
    for e in (-1, 1):
        F.ell(e * .085 + t, .8, .06, .045, blk, rot=e * -.6)
        F.dot(e * .085 + t + .008, .805, .014, (250, 250, 250))
    F.ell(t * 1.5, .72, .075, .05, mix(white, (200, 200, 200), .3))
    F.ell(t * 1.5, .74, .035, .022, blk)


# ---------------------------------------------------------------- camel
def draw_camel(cv, ctx, inst):
    F = Frame(cv, ctx, inst)
    F.ungulate = True   # wave 13 figures (qrig): long-cannoned, high-hocked legs like the hoofed animals
    base = coat(inst)
    two = (inst.word or "").startswith("bactrian")
    far = scale(base, .75)
    pat = fur(F, .1, 19)
    hoof = scale(base, .55)
    F.taper([(-.38, .6), (-.42, .5), (-.42, .42)], .014, .012, base)
    # long thin legs with knobbly knees
    F.leg((.18, .52), (.2, .28), .2, .04, .025, far)
    F.leg((-.26, .54), (-.3, .28), -.27, .045, .025, far)
    for u in (.2, -.3):
        F.dot(u, .28, .03, far)
    # body + hump(s) (rule: the hump is the camel signature; a long neck dips forward then rises to the head)
    humps = [("e", -.06, .75, .17, .16)] if not two else [("e", -.18, .74, .1, .13), ("e", .06, .74, .1, .13)]
    F.blob([("e", -.06, .6, .32, .13)] + humps +
           [("c", .2, .62, .32, .5, .07), ("c", .32, .5, .4, .66, .055), ("c", .4, .66, .43, .8, .05)], base, pat)
    F.taper([(.42, .81), (.5, .8), (.56, .76)], .055, .04, base)
    F.ell(.4, .86, .025, .02, base)
    F.dot(.45, .83, .014, EYE)
    F.dot(.56, .77, .008, (40, 30, 25))
    F.leg((.22, .52), (.24, .28), .25, .042, .027, base)
    F.leg((-.22, .54), (-.26, .28), -.22, .047, .027, base)
    for u in (.24, -.26):
        F.dot(u, .28, .032, base)
    for u in (.25, .2, -.22, -.27):
        F.ell(u + .015, .02, .04, .02, hoof)


# ---------------------------------------------------------------- kangaroo (upright)
def draw_kangaroo(cv, ctx, inst):
    F = Frame(cv, ctx, inst)
    base = coat(inst)
    belly = mix(base, (245, 230, 200), .55)
    pat = fur(F, .12, 27)
    far = scale(base, .72)
    # rule: kangaroo = upright body, huge hind legs with long feet, thick tail on the ground, small arms, tall ears
    F.taper([(-.1, .3), (-.3, .14), (-.48, .05)], .1, .04, base, pat)          # tail
    F.ell(.02, .04, .2, .04, far)                                               # far foot
    F.blob([("e", -.04, .28, .17, .2), ("e", .04, .52, .14, .2), ("c", .08, .66, .16, .8, .07),
            ("e", .2, .84, .08, .07)], base, pat)
    F.ell(.09, .5, .08, .15, belly, rot=-.2)
    F.taper([(.22, .84), (.3, .8), (.34, .78)], .055, .035, base)
    F.dot(.35, .78, .014, (30, 22, 20))
    F.dot(.22, .87, .014, EYE)
    for du, sh in ((-.04, .8), (0, 1.0)):
        F.ell(.15 + du, .96, .025, .06, scale(base, sh), rot=.2)
    joey = getattr(inst, "joey", False)
    if not joey:
        F.taper([(.13, .62), (.22, .55), (.26, .5)], .03, .02, scale(base, .9))     # small arm
    F.ell(-.04, .24, .13, .17, base, rot=.4, pattern=pat)                     # near thigh
    F.taper([(-.04, .14), (.02, .05)], .05, .04, base)
    F.ell(.08, .03, .2, .035, base)
    if joey:
        # (night characters 3, pouch): the joey's head, ears and paws poke out over the pouch rim on the belly; the
        # mother's small arm rests round it
        jb = mix(base, (250, 236, 210), .42)
        F.ell(.17, .46, .1, .045, scale(base, .5))                                  # pouch opening (dark)
        F.ell(.19, .66, .022, .06, scale(jb, .75), rot=.35)                         # far ear
        F.blob([("e", .25, .555, .085, .075), ("e", .32, .54, .05, .04)], jb)      # joey head + snout, out past the chest
        F.ell(.225, .67, .023, .062, jb, rot=.2)                                    # near ear
        F.dot(.365, .545, .014, (30, 22, 20))
        F.dot(.275, .575, .015, EYE)
        F.ell(.29, .475, .024, .018, jb)                                             # paws on the rim
        F.ell(.15, .425, .14, .06, scale(belly, .92), pattern=pat)                  # pouch front, below the rim
        F.taper([(.13, .62), (.2, .56), (.22, .5)], .03, .02, scale(base, .9))     # mother's arm round it


# ---------------------------------------------------------------- koala (sitting, front)
def draw_koala(cv, ctx, inst):
    F = Frame(cv, ctx, inst)
    base = coat(inst)
    white = (245, 242, 236) if inst.color != "white" else (215, 212, 208)
    t = .03
    pat = fur(F, .16, 31)
    F.ell(0, .33, .28, .3, base, pattern=pat)
    F.ell(t * .5, .33, .15, .2, white)
    for e in (-1, 1):
        F.ell(e * .18, .1, .12, .09, base, pattern=pat)
        F.cap(e * .24, .5, e * .16, .3, .07, scale(base, .9))
    # rule: huge round fluffy ears and a big black oval nose make it a koala, not a bear
    for e in (-1, 1):
        F.ell(e * .25 + t, .88, .13, .12, base, pattern=pat)
        F.ell(e * .25 + t, .87, .08, .075, white, pattern=fur(F, .2, 3))
    F.ell(t, .76, .23, .2, base, pattern=pat)
    F.ell(t * 1.5, .73, .06, .085, (35, 32, 34))
    for e in (-1, 1):
        F.dot(e * .11 + t, .8, .02, EYE)


# ---------------------------------------------------------------- registry
NAT = {"red": (196, 84, 38), "orange": (222, 120, 40), "brown": (130, 84, 50), "black": (40, 36, 38),
       "white": (240, 238, 232), "gray": (130, 128, 130), "grey": (130, 128, 130), "golden": (214, 160, 80)}

concept("duck", height=.38, aspect=1.25, row="front", setting="water", animal=True, on_top=.6, shadow=False,
        default_color=(150, 128, 104),
        synonyms=["drake", "mallard", "duck bird", "ducky"],
        implied_colors={"rubber duck": "yellow", "rubber ducky": "yellow", "duckling": "yellow"},
        natural_colors={"yellow": (250, 210, 50), "white": (245, 243, 236)})(draw_duck)
concept("fox", height=.48, aspect=1.95, row="front", setting="field", animal=True, on_top=.7,
        default_color=(214, 104, 38), synonyms=["vixen", "red fox", "fox cub"],
        implied_colors={"arctic fox": "white"},
        natural_colors={"red": (210, 92, 34), "orange": (220, 110, 38), "white": (240, 238, 232),
                        "brown": (140, 82, 45), "black": (45, 40, 42)},
        plurals={"fox": "foxes"})(draw_fox)
concept("wolf", height=.85, aspect=1.6, row="mid", setting="field", animal=True, on_top=.7,
        default_color=(132, 128, 124), synonyms=["gray wolf", "grey wolf", "timber wolf", "wolf cub", "coyote"],
        natural_colors=NAT, plurals={"wolf": "wolves"})(draw_wolf)
concept("rabbit", height=.4, aspect=1.0, row="front", setting="field", animal=True, on_top=.6,
        default_color=(168, 140, 112), synonyms=["bunny", "hare", "bunny rabbit", "jackrabbit"],
        natural_colors={"brown": (150, 110, 75), "white": (244, 242, 236), "gray": (150, 148, 150),
                        "grey": (150, 148, 150), "black": (48, 44, 46)},
        plurals={"bunny": "bunnies"})(draw_rabbit)
concept("lion", height=1.15, aspect=1.75, row="mid", setting="field", animal=True, on_top=.75,
        default_color=(212, 162, 88), synonyms=["lioness", "male lion", "lion cub"],
        natural_colors={"yellow": (222, 180, 90), "golden": (214, 160, 80), "brown": (170, 115, 60),
                        "white": (240, 234, 220), "orange": (222, 140, 60)})(draw_lion)
concept("tiger", height=1.0, aspect=1.85, row="mid", setting="field", animal=True, on_top=.75,
        default_color=(228, 128, 42), synonyms=["tigress", "bengal tiger", "tiger cub"],
        implied_colors={"white tiger": "white"},
        natural_colors={"orange": (228, 128, 42), "white": (240, 238, 232), "red": (205, 95, 38)})(draw_tiger)
concept("penguin", height=.75, aspect=.62, row="front", setting="snow", animal=True, on_top=.95,
        default_color=(36, 34, 40), synonyms=["emperor penguin", "king penguin"])(draw_penguin)
concept("owl", height=.42, aspect=.75, row="front", setting="field", animal=True, on_top=.95,
        default_color=(140, 100, 64), synonyms=["owlet", "barn owl", "snowy owl", "hoot owl"], implied_colors={"snowy owl": "white"},
        natural_colors={"white": (238, 236, 230), "brown": (140, 100, 64), "gray": (135, 130, 128)})(draw_owl)
concept("butterfly", height=.12, aspect=1.35, row="sky", setting="field", animal=True, flying=True, shadow=False,
        default_color=(242, 140, 30), synonyms=["moth", "monarch", "monarch butterfly"],
        plurals={"butterfly": "butterflies", "moth": "moths"})(draw_butterfly)
concept("fish", height=.3, aspect=1.5, row="front", setting="water", animal=True, on_top=.6, shadow=False,
        default_color=(240, 136, 48), synonyms=["salmon", "trout", "carp", "koi", "tuna", "bass"],
        implied_colors={"goldfish": "orange", "gold fish": "orange"},
        natural_colors={"orange": (244, 136, 40), "gray": (150, 160, 172), "silver": (190, 198, 208)},
        plurals={"fish": "fish", "goldfish": "goldfish"})(draw_fish)
concept("dragon", height=3.0, aspect=1.5, row="sky", setting="field", animal=True, flying=True, on_top=.75,
        default_color=(70, 150, 62), synonyms=["wyvern", "drake dragon"],
        natural_colors={"green": (70, 150, 62)})(draw_dragon)
concept("monkey", height=.6, aspect=.9, row="front", setting="field", animal=True, on_top=.9,
        default_color=(120, 80, 50), synonyms=["baboon", "macaque", "capuchin", "lemur", "marmoset"],
        natural_colors=NAT)(draw_monkey)
concept("gorilla", height=1.4, aspect=1.15, row="mid", setting="field", animal=True, on_top=.9,
        default_color=(52, 48, 50), synonyms=["ape", "chimpanzee", "chimp", "silverback", "orangutan", "bonobo"],
        implied_colors={"orangutan": "orange"},
        natural_colors={"black": (44, 40, 42), "orange": (190, 95, 40), "brown": (90, 62, 44), "gray": (110, 108, 110)})(draw_ape)
concept("pig", height=.8, aspect=1.5, row="front", setting="field", animal=True, on_top=.85,
        default_color=(244, 176, 180), synonyms=["piglet", "hog", "swine", "boar", "sow", "piggy"],
        natural_colors={"pink": (244, 176, 180), "black": (50, 44, 46), "brown": (150, 100, 70)},
        plurals={"piggy": "piggies"})(draw_pig)
concept("chicken", height=.45, aspect=.95, row="front", setting="field", animal=True, on_top=.85,
        default_color=(245, 242, 232), synonyms=["hen", "rooster", "cockerel", "poultry"],
        natural_colors={"brown": (160, 90, 45), "white": (245, 242, 232), "yellow": (250, 215, 60),
                        "red": (180, 70, 35)},
        implied_colors={"chick": "yellow", "baby chick": "yellow"})(draw_chicken)
concept("deer", height=1.5, aspect=1.15, row="mid", setting="field", animal=True, on_top=.55,
        default_color=(165, 108, 62), synonyms=["stag", "doe", "fawn", "reindeer", "caribou", "buck", "elk"],
        natural_colors=NAT, plurals={"deer": "deer", "reindeer": "reindeer", "caribou": "caribou", "elk": "elk"})(draw_deer)
concept("flamingo", height=1.2, aspect=.55, row="front", setting="water", animal=True, on_top=.6, shadow=False,
        default_color=(245, 130, 160), synonyms=["pink flamingo"], natural_colors={"pink": (245, 130, 160)},
        plurals={"flamingo": "flamingos"})(draw_flamingo)
concept("frog", height=.12, aspect=1.3, row="front", setting="field", animal=True, on_top=.8,
        default_color=(90, 170, 60), synonyms=["toad", "bullfrog", "tree frog"],
        natural_colors={"green": (90, 170, 60), "brown": (130, 105, 60)})(draw_frog)
concept("turtle", height=.25, aspect=1.8, row="front", setting="field", animal=True, on_top=.9,
        default_color=(92, 122, 58), synonyms=["tortoise", "sea turtle", "terrapin"],
        natural_colors={"green": (92, 122, 58), "brown": (128, 96, 56)},
        implied_colors={"tortoise": "brown"}, plurals={"tortoise": "tortoises"})(draw_turtle)
concept("snake", height=.3, aspect=2.2, row="front", setting="field", animal=True, on_top=.6,
        default_color=(84, 150, 60), synonyms=["serpent", "cobra", "viper", "rattlesnake", "python snake", "boa"],
        natural_colors={"green": (84, 150, 60)})(draw_snake)
concept("whale", height=3.5, aspect=2.0, row="mid", setting="water", animal=True, on_top=.3, shadow=False,
        default_color=(70, 96, 130), synonyms=["humpback", "humpback whale", "blue whale", "orca", "killer whale",
                                               "sperm whale"],
        natural_colors={"blue": (60, 100, 160), "gray": (100, 108, 120)})(draw_whale)
concept("dolphin", height=1.6, aspect=1.5, row="mid", setting="water", animal=True, on_top=.6, shadow=False,
        default_color=(118, 136, 160), synonyms=["porpoise", "bottlenose dolphin"],
        natural_colors={"gray": (118, 136, 160), "blue": (80, 120, 180)})(draw_dolphin)
concept("unicorn", height=1.9, aspect=1.15, row="mid", setting="field", animal=True, on_top=.62,
        default_color=(246, 244, 248), synonyms=["unicorn horse"],
        natural_colors={"white": (246, 244, 248)})(draw_unicorn)
concept("dinosaur", height=4.0, aspect=1.4, row="mid", setting="field", animal=True, on_top=.8,
        default_color=(96, 142, 72), synonyms=["t-rex", "trex", "t rex", "tyrannosaurus", "tyrannosaurus rex", "dino",
                                               "raptor"],
        natural_colors={"green": (96, 142, 72), "brown": (130, 100, 70)})(draw_dinosaur)
concept("squirrel", height=.3, aspect=.85, row="front", setting="field", animal=True, on_top=.9,
        default_color=(186, 100, 48), synonyms=["chipmunk", "red squirrel", "gray squirrel"],
        natural_colors={"red": (186, 90, 40), "gray": (140, 136, 135), "grey": (140, 136, 135),
                        "brown": (150, 95, 55)})(draw_squirrel)
concept("panda", height=.9, aspect=.85, row="front", setting="field", animal=True, on_top=.95,
        default_color=(244, 242, 238), synonyms=["giant panda", "panda bear"],
        natural_colors={"white": (244, 242, 238)})(draw_panda)
concept("camel", height=2.1, aspect=1.15, row="mid", setting="desert", animal=True, on_top=.85,
        default_color=(200, 160, 104), synonyms=["dromedary", "bactrian camel", "bactrian"],
        natural_colors={"brown": (170, 125, 75), "tan": (200, 160, 104)})(draw_camel)
concept("kangaroo", height=1.5, aspect=.85, row="mid", setting="field", animal=True, on_top=.9,
        default_color=(176, 116, 74), synonyms=["wallaby", "roo", "joey"],
        natural_colors={"brown": (176, 116, 74), "red": (180, 90, 55), "gray": (140, 130, 125)})(draw_kangaroo)
concept("koala", height=.7, aspect=.95, row="front", setting="field", animal=True, on_top=.95,
        default_color=(150, 150, 156), synonyms=["koala bear"],
        natural_colors={"gray": (150, 150, 156), "grey": (150, 150, 156)})(draw_koala)
