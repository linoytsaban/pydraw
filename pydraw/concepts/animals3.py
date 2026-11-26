"""Animals wave 3: species that used to be drawn as lexicon stand-ins (goat as a sheep, raccoon as a fox ...).
Same convention as animals.py: a local side-view Frame (u forward toward the head, v up from the ground, both in
units of inst.h) so every recipe works at any size and mirrors with inst.facing."""
from ..kit import *
from .animals import Frame, fur, EYE, HOOF, IVORY, start_run, gallop, motion_marks
from .animals2 import on_water, clip_above, ripple, body_belly, chain, WHITE, BLACK, CREAM, PINK

TAN = (214, 186, 140)
BILL_ORANGE = (240, 140, 40)
YELLOW = (246, 200, 50)


def word_of(inst):
    return (inst.word or "").lower()


def coat(inst):
    return color_of(inst)


def has(inst, *keys):
    w = word_of(inst)
    return any(k in w for k in keys)


def _ripple(cv, ctx, inst, *a):
    """Water ring drawn WITHOUT this object's id.
    rule: the ring is water, not animal: when it carried the object id, the colour-fidelity pass repainted it in the
    requested colour (a "pink crocodile" floated in a pink puddle, judge p=.62)."""
    cid = cv.cur_id
    cv.cur_id = None
    try:
        ripple(cv, ctx, inst, *a)
    finally:
        cv.cur_id = cid


def fit(F, umin, umax, vmax, vmin=0.0):
    """Scale and centre the frame so the drawing's local extent [umin, umax] x [vmin, vmax] fills the box.
    rule: every animal fills its registered box exactly, so height/aspect stay honest for layout and counting."""
    inst = F.inst
    F.s = inst.h / (vmax - vmin)
    F.x = inst.x - F.f * (umin + umax) / 2 * F.s
    F.y = inst.y + vmin * F.s
    return F


def ring_bands(F, dark, period=.075, axis="u", light=None, u_from=-9.0, u_to=9.0):
    """Ringed tail: alternating dark bands across the tail.
    rule: band period never drops below 3 pixels or the rings merge into a grey tail."""
    per = max(3.0 * F.px, F.s * period)

    def pat(px, py, b):
        u, v = F.uv(px, py)
        if not (u_from <= u <= u_to):
            return b
        d = (px - F.x) * F.f if axis == "u" else (F.y - py)
        return dark if (d / per) % 1.0 < .45 else (light or b)
    return pat


def spot_pattern(F, dark, cellk=.085, kind="rosette", seed=1, v_min=.0, centre=None):
    """Big-cat spots on a jittered grid. kind: 'rosette' (leopard/jaguar ring), 'solid' (cheetah dots).
    rule: rosettes open into rings only when a cell is >= 7 px; smaller cells fall back to solid spots so the
    coat reads as spotted instead of noisy at 128 px."""
    cell = max(4.0 * F.px, F.s * cellk)
    ring = kind in ("rosette", "broken") and cell >= 7 * F.px
    inner = centre

    def pat(px, py, b):
        u, v = F.uv(px, py)
        if v < v_min:
            return b
        gx, gy = ((px - F.x) * F.f) / cell, (F.y - py) / cell
        ix, iy = math.floor(gx), math.floor(gy)
        best = 9.0
        for j in (0, 1):
            for i in (0, 1):
                cx, cy = ix + i - .5, iy + j - .5
                ox = noise(cx * 1.7 + 3, cy * 1.3, seed) - .5
                oy = noise(cx * 1.1, cy * 1.9 + 5, seed + 1) - .5
                d = math.hypot(gx - cx - ox * .5, gy - cy - oy * .5)
                best = min(best, d)
        if ring:
            if .17 < best < .33:
                if kind == "broken":
                    # rule: leopard rosettes are BROKEN rings (3-4 dark arcs) - a gap where the angle hits a lobe
                    a = math.atan2(gy - cy - oy * .5, gx - cx - ox * .5)
                    if math.sin(a * 3 + (cx * 7 + cy * 3)) > .5:
                        return inner(b) if inner else scale(b, .84)
                return dark
            if best <= .17:
                return inner(b) if inner else scale(b, .88)
            return b
        return dark if best < (.24 if kind == "solid" else .27) else b
    return pat


# ================================================================ goat
def draw_goat(cv, ctx, inst):
    F = Frame(cv, ctx, inst)
    fit(F, -.44, .47, 1.0)
    base = coat(inst)
    kid = has(inst, "kid")
    mountain = has(inst, "mountain")
    pat = fur(F, .14, 31)
    far = scale(base, .72)
    horn = (120, 110, 96) if not mountain else (40, 36, 34)
    beard = scale(base, .62) if inst.color not in ("black",) else (90, 84, 80)
    if inst.color in (None, "white", "cream"):
        beard = (200, 194, 180) if inst.color else scale(base, .6)
    # short upturned tail (rule: goat tails flick UP, sheep tails hang)
    F.cap(-.34, .62, -.41, .73, .028, base)
    # far legs: slim with dark hooves
    F.leg((.2, .44), (.22, .2), .22, .048, .03, far, HOOF, .03)
    F.leg((-.26, .44), (-.3, .2), -.27, .055, .03, far, HOOF, .03)
    # body: lean barrel, straight back, neck held high
    # rule: a goat is lean and angular next to the round wool cloud of a sheep
    from .animals import graze_on
    if graze_on(inst):
        # rule (qgraze): the neck swings down, the bearded head hangs at the grass
        F.blob([("e", -.24, .54, .16, .16), ("c", -.24, .55, .17, .55, .155), ("e", .18, .56, .14, .17)], base, pat)
        F.bend(.2, .6, 2.1, 1.9)
        F.cap(.2, .6, .29, .79, .075, base, pat)
        F.bend(.31, .8, -1.2, 1 / 1.9, add=True)
        F.ell(.32, .81, .08, .07, base, pattern=pat)
    else:
        F.blob([("e", -.24, .54, .16, .16), ("c", -.24, .55, .17, .55, .155), ("e", .18, .56, .14, .17),
                ("c", .2, .6, .29, .79, .075), ("e", .32, .81, .08, .07)], base, pat)
    # head: wedge pointing down-forward
    F.taper([(.33, .8), (.39, .74), (.44, .69)], .06, .038, base, pat)
    F.dot(.455, .69, .011, (40, 30, 30))
    # beard (rule: the chin beard is the single strongest goat cue)
    if not kid:
        F.poly([(.36, .72), (.44, .68), (.41, .52), (.35, .58)], beard, (0, 0, 1))
    # ears stick out sideways, horizontal
    F.ell(.25, .83, .065, .021, scale(base, .85), rot=-.25)
    # horns: arc up and sweep back (rule: backward-curving horns separate goat from deer antlers)
    if not kid:
        F.taper([(.31, .86), (.29, .95), (.24, 1.0), (.18, .99)], .026, .012, horn)
        F.taper([(.34, .86), (.33, .94), (.28, .985)], .022, .011, scale(horn, .8))
    else:
        F.ell(.31, .88, .02, .016, horn)
    F.dot(.35, .83, .014, (196, 150, 50))
    F.dot(.352, .83, .007, EYE)
    F.unbend()
    # near legs
    F.leg((.23, .44), (.25, .2), .26, .05, .031, base, HOOF, .03, pat)
    F.leg((-.22, .44), (-.26, .2), -.22, .057, .031, base, HOOF, .03, pat)


# ================================================================ raccoon
def draw_raccoon(cv, ctx, inst):
    F = Frame(cv, ctx, inst)
    fit(F, -.9, .72, .7)
    base = coat(inst)
    dark = (34, 30, 32) if inst.color != "black" else (90, 86, 86)
    light = (236, 232, 224)
    pat = chain(fur(F, .2, 41), body_belly(F, base, mix(base, light, .35), .2, .32))
    far = scale(base, .62)
    # ringed bushy tail (rule: black-and-grey rings on a thick tail = raccoon)
    tail = ring_bands(F, dark, .085)
    F.taper([(-.38, .45), (-.55, .38), (-.7, .3), (-.82, .26)], .085, .09, base, tail)
    F.ell(-.85, .26, .05, .07, dark)
    # far legs: short, dark
    F.cap(.28, .25, .3, .04, .045, scale(dark, 1.2))
    F.cap(-.3, .3, -.33, .04, .05, scale(dark, 1.2))
    # hunched body: high rump, low head (rule: the arched back and short legs give the raccoon waddle)
    F.blob([("e", -.25, .46, .2, .23), ("c", -.25, .44, .2, .38, .17), ("e", .24, .38, .15, .16),
            ("e", .44, .43, .14, .13)], base, pat)
    # ears: small, rounded, white-rimmed
    for du, sh in ((-.07, .8), (0, 1.0)):
        F.ell(.38 + du, .58, .048, .05, scale(light, sh))
        F.ell(.38 + du, .575, .028, .03, scale(dark, sh * 1.3), lit=False)
    # pale face, then snout
    F.ell(.48, .44, .11, .09, light)
    F.taper([(.53, .41), (.62, .38), (.69, .36)], .055, .024, light)
    F.dot(.7, .365, .02, BLACK)
    # black bandit mask across the eyes (rule: the mask is the raccoon signature, drawn bold)
    F.ell(.47, .46, .1, .042, dark, rot=-.15)
    F.ell(.5, .52, .07, .02, light, rot=-.15)             # white brow above the mask
    F.dot(.51, .46, .016, (90, 80, 70))
    F.dot(.515, .465, .007, (240, 240, 240))
    # near legs with dark paws
    F.cap(.32, .25, .35, .04, .048, base)
    F.cap(-.25, .3, -.27, .04, .052, base)
    F.cap(.33, .12, .36, .03, .046, dark)
    F.cap(-.26, .12, -.27, .03, .05, dark)


# ================================================================ leopard / cheetah / jaguar / snow leopard
def draw_leopard(cv, ctx, inst):
    F = Frame(cv, ctx, inst)
    base = coat(inst)
    cheetah = has(inst, "cheetah")
    jaguar = has(inst, "jaguar")
    snow = has(inst, "snow")
    panther = has(inst, "panther") or inst.color == "black"
    belly = mix(base, (250, 244, 228), .65)
    dark = (34, 26, 22)
    if panther:
        base, belly, dark = (40, 36, 38), (48, 44, 46), (24, 22, 24)    # rule: black panther = faint rosettes
    if snow:
        dark = (70, 70, 74)
    if inst.color in ("brown",):
        dark = (30, 22, 18)
    kind = "solid" if cheetah else ("rosette" if jaguar else "broken")
    # rule: leopard rosettes must be big enough (>= 7 px cells) to open into rings, or the coat reads as cheetah dots
    cell = .065 if cheetah else (.13 if jaguar else .12)
    spots = spot_pattern(F, dark, cell, kind, seed=inst.k * 3 + 2, v_min=.06,
                         centre=(lambda b: mix(scale(b, .8), (200, 110, 30), .25)) if not cheetah else None)
    pat = chain(fur(F, .1, 7), body_belly(F, base, belly, .4, .5), spots)
    far = scale(base, .68)
    farpat = chain(lambda px, py, b: far, spots)
    L = 1.12 if cheetah else (.84 if jaguar else .86)      # rule: cheetah = long legs, leopard/jaguar = short and stocky
    T = 1.35 if snow else 1.0                              # rule: snow leopards carry a thick long tail
    hr0 = .095 if cheetah else (.13 if jaguar else .125)
    fit(F, -.94, .68 if cheetah else .73, .42 * L + .32 + hr0 * .9 + .03)
    run = start_run(F, inst)
    # tail: long, low, curling up; dark tip
    if run:   # streaming out straight behind
        F.taper([(-.5, .6), (-.64, .61), (-.78, .63), (-.9, .66), (-.98, .7)], .028 * T, .026 * T, base, spots)
        F.ell(-.98, .71, .026 * T, .03 * T, dark)
    else:
        F.taper([(-.5, .6), (-.64, .5), (-.74, .38), (-.84, .32), (-.9, .38)], .028 * T, .026 * T, base, spots)
        F.ell(-.9, .4, .026 * T, .03 * T, dark)
    if cheetah and not run:
        F.ell(-.88, .34, .03, .02, (245, 240, 230))      # rule: cheetah tail ends in a white tip after dark rings
    lv = .42 * L
    # far legs
    if run:
        gallop(F, (.3, lv), .055, .038, far, True, False, pattern=farpat, paw=far)
        gallop(F, (-.36, lv + .02), .062, .038, far, False, False, pattern=farpat, paw=far)
    else:
        F.leg((.3, lv), (.31, .22 * L), .33, .055, .038, far, pattern=farpat)
        F.leg((-.36, lv + .02), (-.43, .24 * L), -.37, .062, .038, far, pattern=farpat)
    # body: lean in the cheetah, heavy in the jaguar
    k = 1.0 if cheetah else (1.3 if jaguar else 1.22)    # rule: a deep chest keeps the cat from looking stick-like
    by = lv + .1
    F.blob([("e", -.34, by + .07, .16 * k, .15 * k), ("c", -.34, by + .07, .25, by + .09, .14 * k),
            ("e", .27, by + .09, .15 * k, .17 * k), ("c", .3, by + .13, .44, by + .2, .1 * k)], base, pat)
    hy = by + (.22 if cheetah else .2)
    hx = 0 if cheetah else .05     # rule: leopard carries its broad head lower and further forward, clear of the chest
    hr = .095 if cheetah else (.13 if jaguar else .125)    # rule: cheetah head small and round, leopard head broad
    F.ell(.52 + hx, hy, hr, hr * .92, base, pattern=chain(fur(F, .1, 9), spots))
    F.ell(.6 + hx, hy - .05, .06, .05, belly)
    F.ell(.64 + hx, hy - .03, .02, .016, (70, 45, 40))
    for du, sh in ((-.06, .8), (0, 1.0)):
        F.ell(.46 + du + hx, hy + hr * .9, .03, .03, scale(base, sh))
        F.ell(.46 + du + hx, hy + hr * .9, .015, .015, dark, lit=False)
    F.dot(.57 + hx, hy + .03, .017, (200, 160, 60) if not panther else (220, 190, 70))
    F.dot(.575 + hx, hy + .03, .009, EYE)
    if cheetah:
        # rule: black "tear lines" from the eye to the mouth mark a cheetah
        F.cap(.575 + hx, hy + .015, .6 + hx, hy - .08, .011, dark, lit=False)
    # near legs
    if run:
        gallop(F, (.33, lv), .058, .04, base, True, True, pattern=spots, paw=belly)
        gallop(F, (-.3, lv + .02), .065, .04, base, False, True, pattern=spots, paw=belly)
        motion_marks(F, -1.0, (.7, .55, .4), .07)
        return
    F.leg((.33, lv), (.34, .22 * L), .37, .058, .04, base, pattern=spots)
    F.leg((-.3, lv + .02), (-.36, .24 * L), -.31, .065, .04, base, pattern=spots)
    F.ell(.4, .03, .06, .03, belly)
    F.ell(-.28, .03, .062, .03, belly)


# ================================================================ eagle / hawk / falcon / vulture
def draw_eagle(cv, ctx, inst):
    F = Frame(cv, ctx, inst)
    w = word_of(inst)
    hawk = "hawk" in w or "buzzard" in w
    falcon = "falcon" in w or "kestrel" in w
    vulture = "vulture" in w or "condor" in w
    golden = "golden" in w
    base = coat(inst)
    head = WHITE if not (hawk or falcon or vulture or golden) else base
    tailc = WHITE if head == WHITE else (186, 92, 48) if hawk else scale(base, .85)
    if vulture:
        head = (214, 140, 130)                         # rule: vultures have a bald pinkish head
    if golden:
        head = (200, 150, 70)
    belly = mix(base, (240, 228, 205), .6) if (hawk or falcon) else base
    beak = YELLOW if not vulture else (220, 210, 190)
    feet = YELLOW
    if inst.pose == "flying":
        fit(F, -1.0, 1.0, .86, .19)
        # rule: a soaring eagle is drawn spread-winged from below: two broad wings with fingered tips,
        # a fanned tail and the head turned in profile, the heraldic silhouette everyone recognises
        wingc = base
        tipk = .82 if not falcon else 1.0
        for side in (-1, 1):
            sh = .78 if side < 0 else 1.0
            c = scale(wingc, sh)
            lead = [(.08, .62), (.35, .72), (.62, .76), (.82 * tipk, .74)]
            trail = [(.86 * tipk, .56), (.6, .5), (.35, .46), (.1, .48)]
            pts = [(side * u, v) for u, v in lead + trail]
            F.poly(pts, c, (0, .4, .9))
            if not falcon:
                # fingered primaries splay at the wing tip
                for i, (du, dv) in enumerate(((.2, .08), (.22, .02), (.2, -.04), (.16, -.09))):
                    a = (.8 * tipk - .04, .72 - i * .045)
                    F.cap(side * a[0], a[1], side * (a[0] + du), a[1] + dv, .034, c)
            else:
                F.poly([(side * .8, .74), (side * 1.05, .7), (side * .82, .58)], c, (0, .4, .9))
            if hawk or falcon:
                F.poly([(side * .15, .5), (side * .55, .54), (side * .7, .6), (side * .3, .6)],
                       mix(c, (240, 228, 205), .45), (0, .4, .9))
        # tail fan
        F.poly([(-.07, .42), (.07, .42), (.15, .2), (-.15, .2)], tailc, (0, .3, .9))
        # body
        F.ell(0, .52, .11, .19, base, pattern=body_belly(F, base, belly, .35, .6) if belly != base else None)
        # feet tucked
        F.ell(-.04, .36, .025, .03, feet)
        F.ell(.04, .36, .025, .03, feet)
        # head in profile, turned toward the facing side
        F.ell(.03, .74, .09, .08, head)
        F.poly([(.09, .78), (.21, .75), (.19, .69), (.1, .71)], beak, (0, .3, .9))
        F.dot(.06, .77, .017, EYE)
        if falcon:
            F.cap(.06, .75, .06, .69, .012, (40, 36, 40), lit=False)     # falcon moustache stripe
        return
    # perched: upright, wings folded, talons on the ground line
    F.s = inst.h
    u0 = 0.0
    F.poly([(u0 - .12, .38), (u0 - .3, .08), (u0 - .2, .06), (u0 - .02, .34)], tailc, (0, .3, .9))
    F.blob([("e", u0, .5, .16, .25), ("e", u0 + .06, .74, .11, .11)], base,
           body_belly(F, base, belly, .35, .55) if belly != base else None)
    F.ell(u0 - .05, .5, .13, .22, scale(base, .8), rot=-.25)              # folded wing
    F.ell(u0 + .08, .8, .11, .1, head)
    if head == WHITE:
        F.ell(u0 + .04, .7, .1, .06, head)                                  # white nape
    F.poly([(u0 + .16, .85), (u0 + .29, .81), (u0 + .27, .73), (u0 + .17, .76)], beak, (0, .3, .9))
    F.dot(u0 + .12, .83, .02, EYE)
    for du in (-.04, .05):
        F.cap(u0 + du, .26, u0 + du, .05, .025, feet)
        F.cap(u0 + du, .03, u0 + du + .07, .02, .016, (40, 36, 34))


# ================================================================ swan
def draw_swan(cv, ctx, inst):
    F = Frame(cv, ctx, inst)
    fit(F, -.5, .53, 1.07)
    base = coat(inst)
    black = inst.color == "black" or has(inst, "black swan")
    bill = (236, 110, 40) if not black else (220, 40, 50)
    water = on_water(ctx, inst)
    lift = -.1 if water else .12
    if not water:
        for du, sh in ((-.06, .8), (.05, 1.0)):
            F.cap(du, .16, du + .01, .03, .02, scale((50, 46, 46), sh))
            F.ell(du + .06, .02, .07, .02, scale((50, 46, 46), sh))
    cm = clip_above(cv, inst.y) if water else None
    if cm:
        cm.__enter__()
    try:
        pat = fur(F, .06, 5)
        # rule: the swan back is raised into arched wing "sails", higher than a duck's, with a pointed tail
        F.blob([("e", -.05, lift + .26, .38, .18), ("e", -.12, lift + .36, .27, .15),
                ("c", -.32, lift + .32, -.48, lift + .42, .05), ("e", .18, lift + .3, .14, .15)], base, pat)
        F.ell(-.14, lift + .4, .22, .1, scale(base, .9), rot=.12)
        # long S-curved neck (rule: the S neck is the swan signature; keep it thick enough to survive 128 px)
        pts = [(.2, lift + .36), (.28, lift + .5), (.29, lift + .63), (.24, lift + .74), (.24, lift + .84), (.3, lift + .9)]
        F.taper(pts, .055, .04, base, pat)
        F.ell(.33, lift + .9, .07, .048, base, rot=-.15)
        F.poly([(.37, lift + .92), (.52, lift + .85), (.5, lift + .82), (.37, lift + .86)], bill, (0, .3, .9))
        F.ell(.37, lift + .9, .028, .028, BLACK if not black else (240, 240, 240))
        F.dot(.34, lift + .91, .013, EYE)
    finally:
        if cm:
            cm.__exit__()
    if water:
        _ripple(cv, ctx, inst, F.P(-.02, 0)[0], inst.y, inst.w * .44)


# ================================================================ goose
def draw_goose(cv, ctx, inst):
    F = Frame(cv, ctx, inst)
    fit(F, -.45, .46, .95)
    canada = inst.color is None and not has(inst, "white", "domestic")
    base = coat(inst) if not canada else (140, 120, 98)
    belly = (225, 215, 196) if canada else mix(base, (250, 248, 240), .3)
    neck = BLACK if canada else base
    bill = BLACK if canada else BILL_ORANGE
    legs = (40, 36, 36) if canada else BILL_ORANGE
    water = on_water(ctx, inst)
    lift = -.12 if water else .12
    if not water:
        for du, sh in ((-.05, .8), (.06, 1.0)):
            F.cap(du, lift + .1, du + .01, .03, .02, scale(legs, sh))
            F.ell(du + .06, .02, .065, .02, scale(legs, sh))
    cm = clip_above(cv, inst.y) if water else None
    if cm:
        cm.__enter__()
    try:
        F.blob([("e", -.05, lift + .28, .33, .17), ("c", -.3, lift + .3, -.43, lift + .35, .06),
                ("e", .15, lift + .3, .14, .15)], base, chain(fur(F, .08, 4), body_belly(F, base, belly, lift + .18, lift + .3)))
        F.ell(-.1, lift + .34, .22, .1, scale(base, .78), rot=.1)              # folded wing
        F.ell(-.38, lift + .32, .06, .05, BLACK if canada else scale(base, .85))   # dark tail
        # rule: a long straight upright neck (black on a Canada goose) separates goose from duck
        F.cap(.18, lift + .36, .27, lift + .74, .05, neck)
        F.ell(.3, lift + .78, .075, .055, neck)
        if canada:
            F.ell(.29, lift + .75, .045, .03, WHITE, rot=.4)                    # white chinstrap
        F.poly([(.35, lift + .8), (.46, lift + .77), (.45, lift + .74), (.35, lift + .75)], bill, (0, .3, .9))
        if not canada:
            F.ell(.36, lift + .8, .025, .022, BILL_ORANGE)                       # knob
        F.dot(.32, lift + .8, .014, EYE if not canada else (60, 50, 50))
    finally:
        if cm:
            cm.__exit__()
    if water:
        _ripple(cv, ctx, inst, F.P(0, 0)[0], inst.y, inst.w * .42)


# ================================================================ crocodile / alligator
def draw_crocodile(cv, ctx, inst):
    F = Frame(cv, ctx, inst)
    fit(F, -1.76, 1.5, .78)
    base = coat(inst)
    gator = has(inst, "alligator", "gator")
    if gator and not inst.color:
        base = (60, 72, 50)
    belly = mix(base, (226, 214, 160), .55)
    dark = scale(base, .62)
    water = on_water(ctx, inst)
    if water:
        F.y += .1 * F.s          # rule: in water the croc floats low: legs and belly submerged
    cm = clip_above(cv, inst.y) if water else None
    if cm:
        cm.__enter__()
    try:
        far = scale(base, .7)
        # far legs: splayed, elbows out
        F.taper([(.3, .24), (.38, .14), (.44, .03)], .05, .038, far)
        F.taper([(-.42, .26), (-.52, .14), (-.58, .03)], .058, .04, far)
        pat = chain(fur(F, .16, 12), body_belly(F, base, belly, .16, .26))
        # tail: long, thick at the hips, tapering
        F.taper([(-.45, .3), (-.8, .26), (-1.15, .19), (-1.45, .12), (-1.74, .08)], .15, .03, base, pat)
        # body: long, low
        F.blob([("e", -.1, .3, .5, .18), ("e", .35, .3, .2, .14)], base, pat)
        # jaws gaping open (rule: the open toothy jaw is the croc signature and adds height to a very flat animal)
        mouth = (200, 90, 90)
        F.poly([(.5, .3), (1.42, .2), (1.36, .68), (.52, .4)], mouth, (0, 0, 1))
        jw = 1.0 if not gator else 1.2           # rule: alligators have a broader, blunter snout
        F.taper([(.42, .28), (.9, .21), (1.45, .16)], .1, .05 * jw, belly)       # lower jaw
        F.taper([(.42, .36), (.9, .5), (1.4, .7)], .12, .06 * jw, base, pat)     # upper jaw
        F.ell(1.42, .72, .04, .03, dark)                                         # nostril bump
        n = 7
        for i in range(n):
            t = (i + .5) / n
            ux, vx = .62 + t * .74, .44 + t * .2          # upper teeth point down
            F.poly([(ux - .03, vx), (ux + .03, vx + .015), (ux + .005, vx - .07)], IVORY, (0, 0, 1))
            ul, vl = .62 + t * .76, .27 - t * .07          # lower teeth point up
            F.poly([(ul - .03, vl), (ul + .03, vl - .01), (ul, vl + .07)], IVORY, (0, 0, 1))
        # eye bumps on top of the head
        F.ell(.55, .47, .07, .06, base)
        F.dot(.57, .5, .022, (210, 190, 60))
        F.dot(.575, .5, .011, EYE)
        # back scutes: a row of ridged bumps along the spine and tail
        # rule: scutes are drawn as a saw-tooth ridge of dark triangles (round bumps on a pink body read as a
        # "pink dolphin"); cross bands of darker scales along body and tail
        for i in range(16):
            u = .32 - i * .13
            v = .45 if u > -.5 else .45 - (-.5 - u) * .26
            F.poly([(u - .05, v - .02), (u, v + .07), (u + .05, v - .02)], dark, (0, -.3, .9))
        for i in range(9):
            u = .2 - i * .2
            v = .3 if u > -.5 else .3 - (-.5 - u) * .2
            F.cap(u, v - .12, u + .03, v + .12, .022, scale(base, .78), lit=False)
        # near legs
        F.taper([(.36, .22), (.44, .12), (.5, .02)], .055, .04, base)
        F.taper([(-.36, .24), (-.46, .12), (-.52, .02)], .062, .042, base)
        for u in (.53, -.48):
            F.ell(u, .02, .06, .02, scale(base, .8))
    finally:
        if cm:
            cm.__exit__()
    if water:
        _ripple(cv, ctx, inst, inst.x, inst.y, inst.w * .48, .8)


# ================================================================ hippo
def draw_hippo(cv, ctx, inst):
    F = Frame(cv, ctx, inst)
    fit(F, -.56, .8, .82)
    base = coat(inst)
    pinkc = mix(base, (232, 150, 150), .55)
    pat = chain(fur(F, .1, 21), body_belly(F, base, pinkc, .22, .42))
    far = scale(base, .7)
    water = on_water(ctx, inst)
    if water:
        F.y += .28 * F.s        # rule: a hippo in water shows its back, head, ears and nostrils
    cm = clip_above(cv, inst.y) if water else None
    if cm:
        cm.__enter__()
    try:
        F.cap(.25, .4, .26, .06, .1, far)
        F.cap(-.32, .4, -.34, .06, .1, far)
        # rule: a huge barrel body on very short stumpy legs, with a massive boxy head
        F.blob([("e", -.08, .52, .46, .3), ("e", .32, .52, .16, .2), ("e", .5, .52, .15, .17),
                ("e", .66, .44, .14, .15), ("c", .29, .35, .3, .06, .1), ("c", -.29, .35, -.3, .06, .1)],
               base, pat)
        F.ell(.68, .42, .1, .1, pinkc)                       # pink muzzle
        F.cap(.78, .34, .58, .33, .012, scale(base, .45), lit=False)     # mouth line
        F.ell(.72, .56, .022, .016, scale(base, .45))       # nostrils on top
        F.ell(.5, .69, .05, .045, base)                      # eye bump
        F.dot(.52, .7, .018, EYE)
        F.ell(.42, .72, .028, .035, scale(base, .85))       # small ear
        F.ell(-.54, .55, .02, .035, scale(base, .8))         # tail
    finally:
        if cm:
            cm.__exit__()
    if water:
        _ripple(cv, ctx, inst, inst.x, inst.y, inst.w * .48)


# ================================================================ rhino
def draw_rhino(cv, ctx, inst):
    F = Frame(cv, ctx, inst)
    fit(F, -.57, .72, .87)
    base = coat(inst)
    horn = (196, 182, 160) if inst.color not in ("white", "cream") else (150, 140, 125)
    pat = fur(F, .14, 25)
    far = scale(base, .7)
    fold = scale(base, .62)
    # tail
    F.taper([(-.52, .7), (-.56, .58), (-.56, .5)], .012, .01, base)
    F.ell(-.56, .48, .016, .03, scale(base, .5))
    F.cap(.24, .45, .25, .07, .085, far)
    F.cap(-.32, .45, -.34, .07, .09, far)
    # body + low-hung head as one mass (rule: the head hangs low in front of the shoulder hump)
    F.blob([("e", -.27, .56, .25, .27), ("e", .02, .56, .36, .27), ("e", .25, .62, .17, .23),
            ("c", .4, .58, .6, .42, .13), ("c", .28, .4, .3, .07, .09), ("c", -.28, .45, -.29, .07, .09)],
           base, pat)
    # skin folds: shoulder and hip creases
    F.taper([(.16, .82), (.12, .6), (.15, .4)], .009, .009, fold, lit=False)
    F.taper([(-.24, .8), (-.2, .6), (-.24, .42)], .009, .009, fold, lit=False)
    # horns (rule: two horns on the snout, the front one long and curved back, is the rhino signature)
    F.poly([(.6, .5), (.69, .46), (.71, .62), (.68, .78), (.64, .6)], horn, (0, .3, .9))
    F.poly([(.52, .56), (.58, .54), (.56, .66)], horn, (0, .3, .9))
    # ears: upright tubes
    F.cap(.38, .7, .37, .82, .025, base)
    F.cap(.34, .7, .32, .8, .022, scale(base, .8))
    F.dot(.48, .6, .015, EYE)
    F.cap(.66, .43, .58, .4, .01, fold, lit=False)


# ================================================================ donkey
def draw_donkey(cv, ctx, inst):
    F = Frame(cv, ctx, inst)
    fit(F, -.5, .53, 1.0)
    base = coat(inst)
    pale = mix(base, (240, 236, 228), .6) if inst.color not in ("white", "cream") else (210, 205, 198)
    mane = scale(base, .55)
    pat = chain(fur(F, .14, 13), body_belly(F, base, pale, .4, .48))
    far = scale(base, .72)
    # thin tail with a dark tuft (rule: donkey tail is a cow-like tuft, not a flowing horse tail)
    F.taper([(-.42, .66), (-.47, .55), (-.48, .44)], .014, .012, base)
    F.ell(-.48, .41, .022, .05, mane)
    F.leg((.22, .44), (.25, .2), .24, .06, .036, far, HOOF, .03)
    F.leg((-.27, .44), (-.33, .2), -.29, .068, .036, far, HOOF, .03)
    F.blob([("e", -.25, .55, .2, .2), ("c", -.25, .56, .2, .56, .195), ("e", .2, .58, .17, .2),
            ("c", .2, .64, .31, .78, .1)], base, pat)
    # short upright mane + dark dorsal stripe and shoulder cross
    F.taper([(.2, .76), (.27, .85), (.31, .9)], .03, .025, mane)
    F.taper([(-.38, .74), (.0, .755), (.2, .77)], .013, .013, mane, lit=False)
    F.cap(.17, .76, .19, .6, .011, mane, lit=False)
    # head: big, heavy, nose down
    F.ell(.35, .85, .075, .07, base, pattern=pat)
    F.taper([(.36, .84), (.43, .75), (.47, .69)], .07, .055, base, pat)
    F.ell(.48, .68, .055, .05, pale)                      # rule: pale muzzle and eye ring = donkey
    F.dot(.51, .68, .009, (40, 32, 32))
    # very long ears (rule: ears almost as long as the head are THE donkey cue)
    F.cap(.3, .9, .23, 1.0, .028, scale(base, .8))
    F.cap(.33, .9, .3, 1.0, .03, base)
    F.cap(.33, .92, .305, .98, .012, mane, lit=False)
    F.ell(.38, .87, .02, .018, pale)
    F.dot(.38, .87, .011, EYE)
    F.leg((.25, .44), (.28, .2), .29, .062, .037, base, HOOF, .03, pat)
    F.leg((-.23, .44), (-.28, .2), -.24, .07, .037, base, HOOF, .03, pat)


# ================================================================ llama / alpaca
def draw_llama(cv, ctx, inst):
    F = Frame(cv, ctx, inst)
    base = coat(inst)
    alpaca = has(inst, "alpaca")
    wool = fur(F, .22, 51)
    far = scale(base, .72)
    face = mix(base, (60, 50, 44), .15)
    nk = .76 if alpaca else 1.0       # rule: alpacas are shorter-necked and fluffier than llamas
    top = .62 + .22 * nk
    fit(F, -.37, .38, top + .16)
    # tail
    F.ell(-.32, .62, .04, .05, base, pattern=wool)
    # rule: sturdy legs with woolly "trousers" on the upper half (thin bare legs read as a deer, orange llama p=.01)
    F.cap(.12, .45, .14, .03, .045, far)
    F.cap(-.22, .45, -.24, .03, .045, far)
    F.ell(.13, .34, .06, .1, far, pattern=wool)
    F.ell(-.23, .34, .06, .1, far, pattern=wool)
    for u in (.14, -.24):
        F.ell(u + .01, .02, .03, .016, HOOF)
    # body: woolly, barrel
    F.blob([("e", -.08, .56, .27, .17 * (1.15 if alpaca else 1)), ("e", .12, .57, .13, .17)], base, wool)
    for i in range(7):        # rule: a scalloped lower edge reads as shaggy fleece
        F.ell(-.3 + i * .08, .42, .045, .04, base, pattern=wool)
    # long upright neck (rule: the tall straight neck and banana ears = llama)
    F.cap(.15, .58, .2, top, .085 if not alpaca else .095, base, wool)
    F.ell(.22, top + .02, .07, .055, base, pattern=wool)
    if alpaca:
        F.ell(.2, top + .06, .07, .05, base, pattern=wool)           # fluffy topknot
    F.taper([(.26, top), (.32, top - .02), (.355, top - .035)], .045, .03, face)
    F.dot(.36, top - .03, .01, (40, 30, 30))
    # banana ears curving forward
    for du, sh in ((-.03, .8), (0, 1.0)):
        F.taper([(.2 + du, top + .06), (.19 + du, top + .13), (.235 + du, top + .17)], .024, .014, scale(base, sh))
    F.dot(.25, top + .03, .013, EYE)
    F.cap(.16, .45, .18, .03, .047, base)
    F.cap(-.18, .45, -.2, .03, .047, base)
    F.ell(.17, .34, .062, .1, base, pattern=wool)
    F.ell(-.19, .34, .062, .1, base, pattern=wool)
    for u in (.18, -.2):
        F.ell(u + .01, .02, .032, .016, HOOF)


# ================================================================ mouse / rat / gerbil
def draw_mouse(cv, ctx, inst):
    F = Frame(cv, ctx, inst)
    base = coat(inst)
    rat = has(inst, "rat")
    gerbil = has(inst, "gerbil")
    fit(F, -1.0, .62, .62 if not rat else .55)
    belly = mix(base, (245, 238, 225), .55)
    pat = chain(fur(F, .14, 61), body_belly(F, base, belly, .1, .22))
    pinkc = (236, 160, 166)
    ear = pinkc if not gerbil else mix(base, pinkc, .5)
    # long thin tail curving along the ground (rule: the bare pink tail as long as the body = mouse/rat)
    tail = base if gerbil else pinkc
    F.taper([(-.3, .14), (-.5, .08), (-.7, .07), (-.85, .12), (-.97, .2)], .03 if rat else .02, .012, tail)
    if gerbil:
        F.ell(-.97, .21, .03, .035, scale(base, .7))          # rule: gerbil tail ends in a dark tuft
    # body: pear-shaped, high rump, tapering to a pointed snout
    er = .1 if rat else .15                                   # rule: mice have huge round ears, rats smaller ones
    F.blob([("e", -.12, .22, .22, .21), ("e", .14, .18, .16, .15), ("c", .14, .2, .5, .12, .065)], base, pat)
    F.dot(.53, .12, .025, (210, 120, 130))
    F.ell(.18, .36 if not rat else .33, er * .9, er, scale(ear, .9))
    F.ell(.19, .36 if not rat else .33, er * .55, er * .62, scale(pinkc, .9), lit=False)
    F.dot(.34, .22, .028, EYE)
    if F.s * .028 > 1.6 * F.px:
        F.dot(.345, .23, .009, (255, 255, 255))
    # whiskers
    for dv in (-.03, .02):
        F.cap(.47, .13, .62, .13 + dv * 2.2, .005, (60, 56, 56), lit=False)
    # feet
    F.ell(.25, .02, .06, .02, pinkc)
    F.ell(-.12, .02, .08, .022, pinkc)


# ================================================================ hamster / guinea pig
def draw_hamster(cv, ctx, inst):
    F = Frame(cv, ctx, inst)
    base = coat(inst)
    gpig = has(inst, "guinea", "cavy")
    white = WHITE if inst.color != "white" else (232, 222, 205)
    if gpig:
        fit(F, -.55, .55, .62)
    else:
        fit(F, -.46, .5, .78)
    pat = fur(F, .14, 71)

    def patches(px, py, b):
        u, v = F.uv(px, py)
        if gpig:
            # rule: guinea pigs wear big tricolour patches: a white band across the middle
            if -.08 < u < .14:
                return white
            if u < -.3 and inst.color is None:
                return (50, 40, 36)
            return b
        # rule: hamster = golden back, white belly and cheeks
        return white if v < .26 + .06 * u else b
    bp = chain(pat, patches)
    pinkc = (236, 160, 166)
    if gpig:
        F.blob([("e", -.08, .3, .44, .28), ("e", .3, .3, .2, .22)], base, bp)
        F.ell(.22, .47, .07, .05, scale(base, .8), rot=.4)
        F.dot(.36, .4, .03, EYE)
        F.dot(.5, .27, .025, (120, 70, 70))
        for u in (.25, -.25):
            F.ell(u, .02, .05, .02, pinkc)
        return
    # rule: a hamster is a round ball with no visible tail and puffy cheek pouches
    F.blob([("e", -.04, .36, .4, .35), ("e", .26, .38, .22, .24)], base, bp)
    # rule: the puffy cheek pouch is a lighter tone of the coat with a small white muzzle at the front; a big white
    # cheek ball at the front read as a beak (green hamster -> "bird", judge p=.73)
    F.ell(.3, .32, .15, .13, lighter(base, .25), pattern=pat)        # cheek pouch
    F.ell(.44, .33, .06, .06, white)                                 # muzzle
    for du, sh in ((-.12, .8), (0, 1.0)):
        F.ell(.12 + du, .7, .085, .085, scale(base, sh))
        F.ell(.12 + du, .69, .05, .05, pinkc, lit=False)
    for dv in (-.03, .03):                                           # whiskers
        F.cap(.47, .36 + dv, .6, .37 + dv * 2.2, .006, (60, 50, 50), lit=False)
    F.dot(.33, .48, .04, EYE)
    if F.s * .04 > 1.6 * F.px:
        F.dot(.34, .5, .013, (255, 255, 255))
    F.dot(.48, .37, .028, (200, 110, 120))
    # front paws holding a seed
    F.ell(.36, .18, .06, .05, (230, 200, 120))
    F.ell(.3, .16, .04, .035, pinkc)
    F.ell(.42, .16, .04, .035, pinkc)
    for u in (.18, -.22):
        F.ell(u, .02, .06, .025, pinkc)


# ================================================================ hedgehog
def draw_hedgehog(cv, ctx, inst):
    F = Frame(cv, ctx, inst)
    base = coat(inst)
    fit(F, -.62, .68, .82)
    spine = base
    tip = mix(base, (240, 230, 210), .55)
    face = (222, 196, 160) if inst.color is None else mix(base, (240, 225, 200), .55)
    # feet
    F.ell(.25, .03, .06, .03, (90, 70, 60))
    F.ell(-.3, .03, .06, .03, (90, 70, 60))
    # rule: the spiky outline (spines radiating from a dome) is the hedgehog signature
    cx, cy, rx, ry = -.06, .26, .5, .4
    n = 22
    pts = []
    for i in range(n + 1):
        a = math.pi * (i / n)
        r = 1.0 if i % 2 == 0 else 1.2
        pts.append((cx - math.cos(a) * rx * r, cy + math.sin(a) * ry * r))
    pts = [(cx + rx * 1.02, cy - .16)] + pts + [(cx - rx * 1.02, cy - .16)]
    F.poly(pts, scale(spine, .7), (0, .3, .9))
    # inner spines body: textured with light tips
    per = max(2.0 * F.px, F.s * .05)

    def quills(px, py, b):
        u, v = F.uv(px, py)
        a = math.atan2((v - cy) / ry, (u - cx) / rx)
        d = math.hypot((v - cy) / ry, (u - cx) / rx)
        t = (a * F.s * .45 / per) % 1.0
        b = tip if (t < .4 and d > .55) else b
        return scale(b, .85 + .3 * noise(u * 30, v * 30, 3))
    F.ell(cx, cy + .02, rx * .98, ry * .95, spine, pattern=quills)
    F.ell(cx + .1, .1, rx * .7, .08, scale(face, .8))
    # pointed face
    F.blob([("e", .3, .2, .16, .14), ("c", .3, .19, .6, .14, .05)], face)
    F.dot(.63, .14, .035, BLACK)
    F.dot(.38, .25, .028, EYE)
    F.ell(.25, .32, .04, .04, scale(face, .8))


# ================================================================ seal / sea lion / walrus
def draw_seal(cv, ctx, inst):
    F = Frame(cv, ctx, inst)
    base = coat(inst)
    lion = has(inst, "sea lion", "fur seal")
    walrus = has(inst, "walrus")
    belly = mix(base, (230, 225, 215), .45)
    flip = scale(base, .7)
    if walrus:
        fit(F, -.7, .62, .82)
        pat = chain(fur(F, .2, 81), body_belly(F, base, belly, .1, .3))
        F.ell(-.55, .06, .14, .05, flip, rot=.3)
        # rule: walrus = huge wrinkled blob, whiskered moustache and two long white tusks
        F.blob([("e", -.2, .3, .45, .3), ("e", .22, .44, .24, .3), ("e", .38, .6, .2, .18)], base, pat)
        F.ell(.5, .5, .13, .1, mix(base, (220, 190, 160), .4))
        F.taper([(.46, .45), (.47, .3), (.49, .16)], .028, .02, IVORY)
        F.taper([(.54, .45), (.56, .3), (.58, .17)], .03, .021, IVORY)
        F.dot(.42, .68, .02, EYE)
        F.ell(.25, .1, .14, .05, flip, rot=-.4)
        return
    if lion:
        fit(F, -.5, .48, 1.0)
        pat = chain(fur(F, .12, 83), body_belly(F, base, belly, .25, .5))
        # rule: sea lion props itself upright on its front flippers, head held high
        F.ell(-.42, .04, .1, .035, flip, rot=.2)
        F.blob([("e", -.2, .2, .26, .18), ("c", -.05, .25, .13, .58, .18), ("c", .13, .58, .22, .82, .11),
                ("e", .28, .85, .1, .08)], base, pat)
        F.taper([(.33, .85), (.4, .83), (.46, .81)], .055, .03, base)
        F.dot(.47, .81, .015, BLACK)
        F.dot(.3, .88, .022, EYE)
        F.ell(.22, .9, .02, .02, scale(base, .7))          # small ear flap
        F.cap(.12, .4, .26, .04, .05, flip)
        F.ell(.3, .03, .1, .03, flip)
        return
    fit(F, -.75, .66, .64)
    # rule: a harbour seal lies on its belly in a banana curve: tail flippers up, head raised, spotted coat
    seed = inst.k * 5 + 7

    def spots(px, py, b):
        u, v = F.uv(px, py)
        return scale(b, .7) if noise(u * 24, v * 24, seed) > .72 else b
    pat = chain(fur(F, .1, 85), body_belly(F, base, belly, .1, .24), spots)
    # rule: exaggerated banana: tail flippers fanned high behind, head lifted well above the back with a round
    # earless skull, big dark eyes and whiskers -- a flat lying body with a low head reads as a resting dog
    F.poly([(-.52, .22), (-.8, .5), (-.7, .3), (-.82, .16)], flip, (0, 0, 1))
    F.blob([("c", -.55, .24, .1, .2, .16), ("e", .18, .26, .2, .2), ("e", .36, .44, .15, .17),
            ("e", .46, .6, .14, .13), ("e", .59, .56, .085, .07)], base, pat)
    F.dot(.665, .575, .022, BLACK)
    F.dot(.5, .65, .036, EYE)
    if F.s * .03 > 1.6 * F.px:
        F.dot(.507, .66, .012, (255, 255, 255))
    for dv in (-.03, .0, .03):
        F.taper([(.6, .55), (.7, .55 + dv * 1.6)], .006, .004, (235, 232, 225), lit=False)
    F.ell(.2, .07, .12, .04, flip, rot=-.5)       # front flipper


# ================================================================ otter
def draw_otter(cv, ctx, inst):
    F = Frame(cv, ctx, inst)
    base = coat(inst)
    face = mix(base, (236, 222, 196), .55)
    pat = fur(F, .12, 91)
    if on_water(ctx, inst) or has(inst, "sea otter"):
        # rule: an otter in water floats on its back, paws folded on its chest, feet poking up
        fit(F, -.62, .62, .5, -.12)
        with clip_above(cv, inst.y):
            F.blob([("c", -.48, .02, .3, .06, .16), ("e", .42, .13, .15, .14)], base, pat)
        F.ell(.12, .14, .14, .08, face)                     # pale chest
        F.ell(.1, .24, .06, .045, (150, 130, 120))          # shell held on the chest
        F.cap(.0, .18, .08, .22, .035, scale(base, .85))
        F.cap(.22, .18, .14, .22, .035, scale(base, .85))
        F.ell(.45, .16, .1, .09, face)
        F.dot(.5, .2, .022, EYE)
        F.dot(.57, .15, .02, BLACK)
        F.ell(.37, .26, .03, .03, base)
        F.ell(-.45, .2, .06, .04, scale(base, .8), rot=.8)  # feet up
        F.ell(-.55, .14, .05, .035, scale(base, .8), rot=.6)
        pt_ = getattr(inst, "paw_to", None)
        if pt_ is not None and hasattr(pt_, "x"):
            # (night characters 3, otterhands): the near paw reaches out to the partner's, meeting between the heads
            px_, py_ = F.P(.22, .22)
            mx_ = (inst.x + pt_.x) / 2
            cv.capsule(px_, py_, mx_, py_ - inst.h * .06, max(.7, inst.h * .045), scale(base, .9))
            cv.ellipse(mx_, py_ - inst.h * .06, max(.8, inst.h * .05), max(.8, inst.h * .045), scale(base, .75))
        _ripple(cv, ctx, inst, F.P(0, 0)[0], inst.y, inst.w * .44)
        return
    fit(F, -.92, .58, .56)
    # tail: long, thick at the base, tapering
    F.taper([(-.4, .3), (-.6, .2), (-.78, .1), (-.9, .05)], .08, .025, base, pat)
    F.cap(.22, .2, .24, .03, .05, scale(base, .7))
    F.cap(-.25, .22, -.27, .03, .055, scale(base, .7))
    # rule: a long sinuous low body with a raised head and pale throat reads as otter, not dog
    F.blob([("c", -.38, .26, .2, .27, .14), ("c", .2, .27, .36, .4, .1), ("e", .42, .43, .12, .1)], base, pat)
    F.ell(.36, .33, .08, .08, face)
    F.ell(.48, .4, .08, .065, face)
    F.dot(.55, .42, .022, BLACK)
    F.dot(.43, .47, .02, EYE)
    F.ell(.34, .5, .03, .03, scale(base, .8))
    F.cap(.26, .2, .28, .03, .052, base)
    F.cap(-.21, .22, -.23, .03, .057, base)


# ================================================================ beaver
def draw_beaver(cv, ctx, inst):
    F = Frame(cv, ctx, inst)
    base = coat(inst)
    fit(F, -.9, .5, .6)
    pat = fur(F, .2, 95)
    tailc = (70, 62, 60) if inst.color != "black" else (110, 100, 96)
    per = max(2.0 * F.px, F.s * .04)

    def scales(px, py, b):
        d = ((px - F.x) * F.f + (F.y - py)) / per
        e = ((px - F.x) * F.f - (F.y - py)) / per
        return scale(b, .75) if (d % 1.0 < .25 or e % 1.0 < .25) else b
    # rule: the flat, scaly paddle tail lying behind is the beaver signature
    F.ell(-.66, .08, .25, .075, tailc, pattern=scales)
    F.cap(.2, .14, .22, .03, .05, scale(base, .7))
    F.blob([("e", -.15, .26, .32, .26), ("e", .2, .28, .17, .19), ("e", .34, .3, .14, .12)], base, pat)
    F.ell(.42, .26, .07, .07, scale(base, .85))
    F.dot(.47, .3, .022, BLACK)
    # big orange incisors (rule: orange buck teeth)
    F.poly([(.42, .19), (.46, .19), (.45, .1), (.42, .1)], (232, 140, 40), (0, 0, 1))
    F.dot(.35, .36, .02, EYE)
    F.ell(.24, .43, .035, .035, scale(base, .8))
    F.cap(.26, .14, .3, .03, .05, base)
    F.ell(.32, .02, .06, .02, scale(base, .6))
    F.ell(-.25, .05, .12, .05, scale(base, .9))


# ================================================================ bat
def draw_bat(cv, ctx, inst):
    F = Frame(cv, ctx, inst)
    base = coat(inst)
    fruit = has(inst, "fruit", "flying fox")
    memb = scale(base, .8) if not fruit else (70, 50, 40)
    if inst.color:
        memb = scale(base, .8)
    fit(F, -1.0, 1.0, 1.0, .1)
    # rule: bats are drawn spread from the front: two membrane wings with finger bones and a scalloped
    # trailing edge, pointed ears; the scallops are what separate a bat from a bird
    alt = inst.k % 2
    lift = .1 if alt else 0
    for side in (-1, 1):
        sh = .8 if side < 0 else 1.0
        c = scale(memb, sh)
        wrist = (.48, .82 + lift)
        tips = [(.98, .62 + lift * .5), (.82, .38), (.56, .26), (.24, .3)]
        pts = [(.1, .62), wrist]
        prev = wrist
        for t in tips:
            pts.append(t)
        # scalloped trailing edge: arcs bulging up between the finger tips
        poly = [(.1, .66), (.3, .78 + lift * .6), wrist, tips[0]]
        for a, b in zip(tips, tips[1:] + [(.1, .4)]):
            mu, mv = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + .1
            poly += [(mu, mv), b]
        F.poly([(side * u, v) for u, v in poly], c, (0, .3, .9))
        bone = scale(c, .6)
        for t in tips[:3]:
            F.cap(side * wrist[0], wrist[1], side * t[0], t[1], .012, bone, lit=False)
        F.cap(side * .1, .64, side * wrist[0], wrist[1], .016, bone, lit=False)
        F.cap(side * wrist[0], wrist[1], side * (wrist[0] - .03), wrist[1] + .07, .012, bone, lit=False)  # thumb claw
    # furry body + head
    F.ell(0, .52, .12, .2, base, pattern=fur(F, .2, 99))
    F.ell(0, .76, .1, .09, base)
    for side in (-1, 1):
        F.poly([(side * .03, .82), (side * .1, .8), (side * .1, .98)], base, (0, .4, .9))
    if fruit:
        F.ell(0, .66, .1, .05, (180, 110, 50))
    F.dot(-.04, .78, .018, (230, 200, 80) if not fruit else EYE)
    F.dot(.04, .78, .018, (230, 200, 80) if not fruit else EYE)


# ================================================================ peacock
EYESPOT = ((40, 60, 160), (200, 170, 60), (30, 120, 90))


def draw_peacock(cv, ctx, inst):
    F = Frame(cv, ctx, inst)
    c = coat(inst)
    white = inst.color == "white"
    body = c
    fan = (40, 132, 70) if inst.color in (None, "blue") else mix(c, (40, 132, 70), .25)
    if white:
        fan = (244, 242, 236)
    fit(F, -.55, .55, 1.0)
    # rule: the raised tail fan with rows of eye-spots, wider than the bird, is the peacock signature
    fcx, fcy, R = -.08, .52, .5
    F.ell(fcx, fcy, R * 1.06, R * .98, scale(fan, .55), lit=False)
    cell = max(4.5 * F.px, F.s * .085)

    def eyes(px, py, b):
        u, v = F.uv(px, py)
        du, dv = u - fcx, v - fcy
        r = math.hypot(du, dv)
        a = math.atan2(dv, du)
        rr = r * F.s / cell
        ri = round(rr)
        if ri < 2:
            return b
        na = max(6, int(ri * 3.1))
        ai = round(a / math.pi * na) / na * math.pi
        ex, ey = math.cos(ai) * ri * cell, math.sin(ai) * ri * cell
        d = math.hypot(du * F.s - ex, dv * F.s - ey) / cell
        if white:
            return scale(b, .88) if d < .3 else b
        if d < .17:
            return EYESPOT[0]
        if d < .29:
            return EYESPOT[1]
        if d < .38:
            return EYESPOT[2]
        return scale(b, .9 + .15 * noise(a * 30, r * 30, 2))
    F.ell(fcx, fcy, R, R * .92, fan, pattern=eyes)
    # legs
    for du in (-.04, .05):
        F.cap(du, .26, du + .01, .03, .016, (150, 140, 130), lit=False)
        F.cap(du + .01, .02, du + .07, .02, .012, (150, 140, 130), lit=False)
    # body + long neck (iridescent blue)
    wing = (170, 150, 120) if not inst.color else scale(c, .8)
    F.blob([("e", .02, .38, .12, .14), ("c", .05, .42, .14, .66, .05), ("e", .16, .7, .055, .05)], body,
           fur(F, .08, 3))
    F.ell(-.07, .4, .07, .1, wing)
    F.poly([(.2, .71), (.27, .69), (.2, .67)], (190, 180, 160), (0, 0, 1))
    F.dot(.17, .72, .014, EYE)
    if not white:
        F.cap(.16, .7, .21, .7, .008, (245, 245, 240), lit=False)
    # crest: little fan of stalks with tufts
    for du in (-.03, 0, .03):
        F.cap(.15, .74, .15 + du, .84, .005, body, lit=False)
        F.dot(.15 + du, .85, .014, body)


# ================================================================ lizard / gecko / iguana
def draw_lizard(cv, ctx, inst):
    F = Frame(cv, ctx, inst)
    base = coat(inst)
    gecko = has(inst, "gecko")
    iguana = has(inst, "iguana")
    komodo = has(inst, "komodo", "monitor")
    if komodo and not inst.color:
        base = (120, 108, 88)
    fit(F, -1.0, .7, .5 if not iguana else .6)
    belly = mix(base, (240, 230, 180), .5)
    seed = inst.k * 3 + 1

    def spots(px, py, b):
        u, v = F.uv(px, py)
        if gecko:
            return (240, 200, 90) if noise(u * 18, v * 18, seed) > .7 else b
        return scale(b, .78) if noise(u * 22, v * 22, seed) > .68 else b
    pat = chain(body_belly(F, base, belly, .1, .2), spots)
    far = scale(base, .7)
    # far legs: splayed, elbows up (rule: the sprawling bent legs say reptile)
    # rule: elbows/knees stay at body height and the feet plant OUT to the side - knees raised above the back read
    # as a grasshopper
    F.taper([(.24, .12), (.33, .12), (.37, .01)], .035, .026, far)
    F.taper([(-.28, .12), (-.38, .12), (-.43, .01)], .04, .028, far)
    # long tapering tail
    F.taper([(-.3, .15), (-.55, .11), (-.78, .07), (-1.0, .04)], .075, .012, base, pat)
    # rule: a spindle body (fat middle, thin neck) + a distinct wedge head lifted on the neck; an even tube body
    # with the head at the end read as a dachshund / alligator once recoloured (brown lizard p=.05)
    F.blob([("e", -.04, .16, .34, .11), ("c", .26, .17, .4, .22, .05), ("e", .48, .25, .11, .075),
            ("c", .5, .24, .66, .2, .035)], base, pat)
    for i in range(7):                                                  # row of dark dorsal blotches
        F.ell(-.27 + i * .09, .235 + .012 * math.sin(i), .028, .014, scale(base, .62))
    if iguana:
        # rule: iguana = row of dorsal spikes and a dewlap under the chin
        for i in range(10):
            u = .38 - i * .09
            F.poly([(u - .03, .22), (u + .03, .22), (u, .33 + .02 * (i % 2))], scale(base, .8), (0, 0, 1))
        F.ell(.4, .1, .06, .07, mix(base, (220, 140, 80), .4))
    ey = .025 if not gecko else .04                     # rule: geckos have big bulging eyes
    F.dot(.5, .27, ey + .01, (220, 200, 90))
    F.dot(.505, .27, ey * .65, EYE)
    F.cap(.52, .21, .64, .2, .006, scale(base, .45), lit=False)        # mouth line
    if komodo:
        red = (220, 50, 60)
        F.cap(.68, .15, .78, .15, .006, red, lit=False)
    # near legs
    F.taper([(.22, .12), (.34, .12), (.39, .01)], .04, .028, base)
    F.taper([(-.26, .12), (-.37, .12), (-.41, .01)], .045, .03, base)
    for u in (.39, -.41):
        r = .03 if gecko else .016
        for d in (-.05, -.015, .02, .05):     # rule: long splayed toes fanned out on the ground
            F.cap(u, .015, u + d * 1.3, .0, r, scale(base, .85))


# ================================================================ chameleon
def draw_chameleon(cv, ctx, inst):
    F = Frame(cv, ctx, inst)
    base = coat(inst)
    fit(F, -.75, .75, 1.0)
    wood = (110, 76, 48)
    # branch running through the box
    F.cap(-.75, .38, .75, .44, .045, wood)
    F.cap(.3, .43, .55, .55, .02, wood)
    light = mix(base, (250, 240, 150), .45)
    per = max(3.0 * F.px, F.s * .09)

    def bands(px, py, b):
        u, v = F.uv(px, py)
        return light if ((u * F.s) / per + .3 * math.sin(v * 9)) % 1.0 < .25 and v > .55 else b
    # rule: the tail curled into a tight spiral under the branch is the chameleon signature
    pts = []
    for i in range(26):
        t = i / 25
        a = -1.2 - t * 4.2
        r = .2 * (1 - t * .7)
        pts.append((-.42 + math.cos(a) * r + .1 * (1 - t), .2 + math.sin(a) * r * .95 + .18 * (1 - t)))
    pts = [(-.3, .6), (-.4, .5)] + pts
    F.taper(pts, .06, .02, base, None)
    # legs gripping the branch
    for u, sh in ((.18, .75), (-.18, .75), (.24, 1.0), (-.12, 1.0)):
        F.taper([(u, .62), (u + .06, .5), (u + .02, .43)], .035, .03, scale(base, sh))
    # body: tall, laterally flattened, with a ridged back
    F.blob([("e", 0, .68, .32, .2), ("e", .3, .74, .14, .13)], base, bands)
    # casque head (rule: a helmet-like casque peak on the head)
    F.poly([(.22, .82), (.48, .74), (.36, .98)], scale(base, .92), (0, .3, .9))
    F.ell(.44, .72, .1, .08, base)
    # turret eye with rings
    F.ell(.4, .77, .06, .06, light)
    F.ell(.42, .77, .035, .035, base)
    F.dot(.43, .77, .016, EYE)
    F.cap(.5, .69, .54, .7, .01, scale(base, .5), lit=False)


# ================================================================ moose
def draw_moose(cv, ctx, inst):
    F = Frame(cv, ctx, inst)
    base = coat(inst)
    fit(F, -.48, .7, 1.0)
    legc = mix(base, (170, 160, 150), .45)
    pat = fur(F, .14, 33)
    far = scale(base, .7)
    F.leg((.22, .48), (.24, .24), .25, .045, .028, scale(legc, .75), HOOF, .025)
    F.leg((-.3, .48), (-.34, .24), -.31, .05, .028, scale(legc, .75), HOOF, .025)
    # rule: a moose has a high shoulder hump, long pale legs and a long drooping muzzle
    F.blob([("e", -.25, .58, .17, .17), ("c", -.25, .58, .18, .62, .17), ("e", .15, .66, .17, .2),
            ("c", .2, .7, .34, .74, .1)], base, pat)
    F.taper([(.34, .76), (.44, .7), (.53, .63)], .075, .065, base, pat)
    F.ell(.56, .62, .07, .06, scale(base, .85))           # overhanging nose
    F.dot(.6, .6, .012, (20, 16, 16))
    F.cap(.36, .62, .34, .5, .03, base)                    # dewlap bell
    F.ell(.33, .8, .05, .02, base, rot=.4)
    F.dot(.41, .77, .015, EYE)
    if not has(inst, "cow moose"):
        # rule: huge palmate antlers: two broad flat paddles fanning out sideways above the head, rimmed with
        # short tines; drawn wider than the head so they never read as deer antlers
        ac = (206, 186, 146)
        for side, sh in ((-1, .75), (1, 1.0)):
            col = scale(ac, sh)
            bu = .33
            tipu = bu + side * .3
            pad = [(bu, .8), (bu + side * .08, .84), (tipu, .86), (tipu + side * .02, .95), (bu + side * .12, .93),
                   (bu + side * .03, .86)]
            F.poly(pad, col, (0, .3, .9))
            for k in range(4):
                t = (k + .5) / 4
                pu = bu + side * (.1 + .22 * t)
                pv = .93 + .02 * t
                F.cap(pu, pv - .02, pu + side * .02, pv + .05, .016, col)
    F.leg((.25, .48), (.27, .24), .29, .047, .03, legc, HOOF, .025)
    F.leg((-.26, .48), (-.3, .24), -.26, .052, .03, legc, HOOF, .025)


# ================================================================ bison / buffalo
def draw_bison(cv, ctx, inst):
    F = Frame(cv, ctx, inst)
    base = coat(inst)
    water = has(inst, "water buffalo")
    cape = scale(base, .62)
    fit(F, -.62, .66, 1.0 if not water else .92)
    far = scale(base, .68)
    if water:
        pat = fur(F, .1, 37)
        F.leg((.24, .45), (.26, .2), .27, .06, .04, far, HOOF, .03)
        F.leg((-.34, .45), (-.38, .2), -.35, .065, .04, far, HOOF, .03)
        F.blob([("c", -.36, .55, .22, .56, .2), ("c", .22, .58, .42, .58, .13), ("e", .5, .52, .1, .1)], base, pat)
        # rule: water buffalo = no hump, huge sweeping crescent horns
        F.taper([(.38, .72), (.26, .8), (.12, .82), (.0, .76)], .04, .015, (70, 64, 60))
        F.ell(.33, .66, .06, .025, base, rot=.3)
        F.dot(.44, .64, .016, EYE)
        F.leg((.27, .45), (.29, .2), .31, .062, .042, base, HOOF, .03)
        F.leg((-.3, .45), (-.33, .2), -.29, .067, .042, base, HOOF, .03)
        return
    hind = base

    def shag(px, py, b):
        u, v = F.uv(px, py)
        # rule: the front half wears a darker shaggy cape over the hump; the hindquarters are short-haired
        t = max(0, min(1, (u + .05) / .15))
        c = mix(b, cape, t)
        return scale(c, .85 + .3 * fbm(u * 14, v * 14, 4)) if t > .2 else c
    pat = shag
    F.ell(-.6, .55, .02, .05, scale(base, .5))
    F.taper([(-.55, .7), (-.6, .58), (-.6, .52)], .012, .01, base)
    # rule: short thick legs, the front ones wrapped in shaggy 'pantaloons' (long thin legs read as a horse)
    F.leg((.2, .4), (.22, .16), .22, .075, .055, scale(cape, .8), HOOF, .035)
    F.leg((-.36, .44), (-.4, .16), -.37, .07, .05, far, HOOF, .035)
    # massive hump over the shoulders, head hung low in front
    F.blob([("e", -.35, .56, .19, .18), ("c", -.35, .58, .1, .62, .17), ("e", .1, .66, .24, .3),
            ("e", .38, .5, .17, .2), ("e", .5, .42, .12, .14)], hind, pat)
    # rule: one big dark shaggy mass joins hump, chest and head (the bison's woolly front half)
    F.blob([("e", .3, .45, .2, .24), ("e", .18, .62, .2, .22)], cape, fur(F, .3, 7))
    F.ell(.47, .48, .12, .14, scale(cape, .85), pattern=fur(F, .3, 6))      # rule: a dark woolly face
    F.ell(.47, .3, .1, .13, cape, pattern=fur(F, .3, 5))       # beard
    # short curved horns
    F.taper([(.44, .6), (.4, .66), (.42, .72), (.47, .74)], .028, .014, (34, 30, 30))
    F.dot(.52, .52, .02, (230, 220, 200))
    F.dot(.525, .52, .011, EYE)
    F.dot(.62, .38, .014, (20, 16, 16))
    F.leg((.24, .4), (.26, .16), .27, .08, .058, cape, HOOF, .035, fur(F, .3, 8))
    F.leg((-.31, .44), (-.34, .16), -.31, .075, .052, base, HOOF, .035)


# ================================================================ sloth (hanging from a branch)
def draw_sloth(cv, ctx, inst):
    F = Frame(cv, ctx, inst)
    base = coat(inst)
    fit(F, -.6, .6, 1.0)
    wood = (104, 74, 50)
    leaf = (70, 140, 60)
    face = mix(base, (236, 222, 196), .6)
    mask = (60, 44, 34)
    pat = fur(F, .3, 47)
    # rule: a tree trunk grounds the scene, the sloth hangs under a branch by its long hooked arms
    F.cap(-.5, .0, -.5, .98, .07, wood)
    F.cap(-.5, .9, .6, .92, .04, wood)
    for u in (-.38, .15, .5):
        F.ell(u, .98, .07, .04, leaf)
    claw = (60, 50, 40)
    # arms and legs reaching up to the branch
    for (u0, v0), (u1, v1), sh in (((-.2, .55), (-.28, .9), .8), ((.25, .55), (.33, .9), .8),
                                    ((-.12, .62), (-.1, .9), 1.0), ((.18, .62), (.18, .9), 1.0)):
        F.cap(u0, v0, u1, v1, .055, scale(base, sh), pat)
        F.cap(u1 - .03, v1 + .03, u1 + .03, v1 + .03, .015, claw, lit=False)
    # hanging body
    F.ell(.03, .45, .25, .3, base, pattern=pat)
    # face toward the viewer: pale disc with dark eye stripes and a gentle smile
    hx, hy = .18, .33
    F.ell(hx, hy, .14, .12, face)
    for e in (-1, 1):
        F.ell(hx + e * .055, hy + .02, .045, .02, mask, rot=e * -.4, lit=False)
        F.dot(hx + e * .055, hy + .02, .014, EYE)
    F.ell(hx, hy - .03, .03, .02, (50, 36, 30))
    F.cap(hx - .03, hy - .07, hx + .03, hy - .07, .006, (80, 60, 50), lit=False)


# ================================================================ toucan
def draw_toucan(cv, ctx, inst):
    F = Frame(cv, ctx, inst)
    c = coat(inst)
    body = c if inst.color else BLACK
    fit(F, -.36, .56, 1.0)
    wood = (110, 78, 50)
    # perch: a short log on the ground
    F.cap(-.34, .07, .36, .07, .06, wood)
    F.ell(.36, .07, .03, .06, mix(wood, (220, 190, 140), .4))
    F.poly([(-.08, .45), (-.2, .05), (-.08, .05), (.0, .4)], scale(body, .9), (0, .3, .9))       # tail
    F.blob([("e", 0, .5, .15, .3), ("e", .04, .78, .12, .12)], body)
    F.ell(.08, .66, .1, .12, (250, 236, 150))                    # yellow-white bib
    F.ell(-.06, .52, .1, .22, scale(body, .8), rot=-.15)          # folded wing
    F.ell(.0, .24, .06, .04, (210, 50, 50))                      # red undertail
    # rule: the huge banana bill (orange-yellow with a dark tip) is the toucan signature
    bill = (246, 150, 40)
    F.poly([(.1, .87), (.4, .82), (.55, .72), (.5, .68), (.1, .72)], bill, (0, .3, .9))
    F.poly([(.1, .87), (.4, .82), (.42, .8), (.12, .8)], (246, 210, 60), (0, 0, 1))
    F.poly([(.47, .76), (.55, .72), (.5, .68), (.45, .7)], (30, 26, 28), (0, 0, 1))
    F.ell(.07, .8, .04, .04, (90, 160, 220))                     # blue eye ring
    F.dot(.07, .8, .016, EYE)
    for du in (-.02, .06):
        F.cap(du, .26, du, .13, .015, (90, 120, 200), lit=False)


# ================================================================ hyena
def draw_hyena(cv, ctx, inst):
    F = Frame(cv, ctx, inst)
    base = coat(inst)
    fit(F, -.58, .66, 1.0)
    dark = (50, 40, 34)
    seed = inst.k * 7 + 3

    cell = max(3.5 * F.px, F.s * .07)

    def spots(px, py, b):
        u, v = F.uv(px, py)
        if v < .2:
            return b
        gx, gy = (px - F.x) * F.f / cell, (F.y - py) / cell
        ix, iy = math.floor(gx), math.floor(gy)
        ox, oy = noise(ix * 1.3, iy * 1.7, seed) * .5 + .25, noise(ix * 1.9, iy * 1.1, seed + 1) * .5 + .25
        return scale(b, .5) if math.hypot(gx - ix - ox, gy - iy - oy) < .24 else b
    pat = chain(fur(F, .16, 57), spots)
    far = scale(base, .7)
    # rule: the hyena back slopes steeply down from high, heavy shoulders to a low rump
    F.taper([(-.42, .52), (-.5, .42), (-.52, .32)], .03, .05, dark)
    F.leg((.2, .5), (.22, .24), .23, .065, .04, far)
    F.leg((-.32, .38), (-.36, .18), -.33, .065, .04, far)
    # rule: hyena != horse/zebra: a deep chest, a BIG broad head carried low and forward on a thick neck, a short
    # blunt black muzzle and large round ears (a small head on a long neck read as a zebra, judge p=.002)
    F.blob([("e", -.28, .45, .16, .15), ("c", -.28, .45, .2, .58, .15), ("e", .18, .56, .2, .24),
            ("c", .2, .62, .4, .62, .16), ("e", .46, .62, .19, .17)], base, pat)
    F.taper([(-.02, .72), (.16, .82), (.3, .8)], .03, .035, scale(base, .5))   # short bristly mane ridge
    F.ell(.6, .57, .1, .08, dark)                                               # short, dark, blunt muzzle
    F.dot(.69, .6, .025, (20, 16, 16))
    F.cap(.56, .52, .66, .52, .012, (30, 22, 20), lit=False)                    # mouth line
    F.dot(.5, .69, .022, EYE)
    for du, sh in ((-.09, .8), (0, 1.0)):
        F.ell(.4 + du, .84, .075, .085, scale(base, sh))                         # big round ears
        F.ell(.4 + du, .84, .042, .05, dark, lit=False)
    F.leg((.24, .5), (.26, .24), .27, .067, .042, base, pattern=spots)
    F.leg((-.28, .38), (-.31, .18), -.28, .067, .042, base, pattern=spots)


# ================================================================ capybara
def draw_capybara(cv, ctx, inst):
    F = Frame(cv, ctx, inst)
    base = coat(inst)
    fit(F, -.52, .66, .8)
    seed = 63

    def coarse(px, py, b):
        # rule: coarse, wiry reddish fur = short dark vertical streaks (a smooth grey-brown hide reads as a hippo)
        u, v = F.uv(px, py)
        n = noise(u * 40, v * 9, seed)
        return scale(b, .88) if n > .72 else lighter(b, .06) if n < .2 else b
    pat = chain(fur(F, .2, 63), coarse)
    far = scale(base, .7)
    F.cap(.25, .2, .26, .03, .05, far)
    F.cap(-.3, .2, -.31, .03, .055, far)
    # rule: a capybara is a hairy barrel (high rounded rump, no tail, no neck) with a LONG blunt box-shaped head held
    # level - deep muzzle with a square end, eye and tiny round ears set high and far back on the head; a short round
    # head on a fat body read as a hippopotamus
    F.blob([("e", -.1, .4, .42, .3), ("e", -.3, .44, .22, .26), ("c", .2, .5, .44, .5, .17)], base, pat)
    F.blob([("c", .3, .56, .55, .47, .13), ("e", .58, .44, .08, .11)], base, pat)
    F.ell(.6, .38, .055, .05, scale(base, .8))                      # chin / lip
    F.ell(.63, .5, .025, .02, (40, 30, 26))                          # nostril
    F.dot(.4, .62, .02, EYE)
    F.dot(.404, .626, .007, (220, 220, 220))
    F.ell(.3, .7, .032, .03, scale(base, .65))                       # tiny round ear
    F.cap(.29, .2, .3, .03, .055, base, pattern=pat)
    F.cap(-.25, .2, -.26, .03, .06, base, pattern=pat)
    for u in (.3, -.26):
        F.ell(u + .015, .025, .045, .02, (60, 44, 34))


# ================================================================ platypus
def draw_platypus(cv, ctx, inst):
    F = Frame(cv, ctx, inst)
    base = coat(inst)
    fit(F, -.95, .82, .4)
    pat = fur(F, .12, 67)
    bill = (64, 60, 62)
    webs = (60, 56, 56)
    F.ell(.2, .04, .07, .03, scale(webs, .8))
    # flat beaver-like tail
    F.ell(-.72, .12, .24, .065, scale(base, .8))
    F.blob([("e", -.15, .18, .42, .16), ("e", .3, .19, .16, .13)], base, pat)
    # rule: the flat duck bill on a furry otter body = platypus
    F.poly([(.4, .25), (.8, .21), (.82, .15), (.78, .12), (.4, .14)], bill, (0, .3, .9))
    F.dot(.4, .26, .022, EYE)
    F.ell(.25, .04, .08, .03, webs)
    F.ell(-.3, .04, .09, .03, webs)


# ================================================================ armadillo
def draw_armadillo(cv, ctx, inst):
    F = Frame(cv, ctx, inst)
    base = coat(inst)
    fit(F, -.8, .62, .5)
    skin = mix(base, (220, 190, 170), .4)
    dark = scale(base, .62)
    per = max(2.5 * F.px, F.s * .07)

    def bands(px, py, b):
        u, v = F.uv(px, py)
        # rule: the armoured shell is ringed with transverse bands across the middle
        if -.22 < u < .22:
            return dark if ((u * F.s) / per) % 1.0 < .3 else b
        return scale(b, .9 + .2 * noise(u * 40, v * 40, 2))
    F.taper([(-.38, .14), (-.58, .08), (-.78, .04)], .07, .02, base, ring_bands(F, dark, .06))
    for u in (.25, -.25):
        F.cap(u, .1, u + .02, .02, .04, skin)
    with clip_above(cv, F.P(0, .07)[1]):
        F.ell(-.02, .07, .44, .42, base, pattern=bands)       # rule: a half-dome shell, cut flat at the skirt
    F.cap(-.44, .08, .42, .08, .022, dark)
    F.blob([("e", .4, .2, .1, .09), ("c", .4, .18, .6, .1, .035)], skin)
    F.cap(.36, .26, .33, .4, .03, skin)                            # tall ear
    F.dot(.45, .23, .018, EYE)


# ================================================================ meerkat (sentry pose)
def draw_meerkat(cv, ctx, inst):
    F = Frame(cv, ctx, inst)
    base = coat(inst)
    fit(F, -.3, .22, 1.0)
    belly = mix(base, (245, 232, 205), .55)
    dark = (50, 40, 34)
    pat = chain(fur(F, .12, 71))
    # tail as a tripod behind
    F.taper([(-.05, .3), (-.18, .12), (-.28, .03)], .035, .02, base)
    F.ell(-.28, .03, .03, .02, dark)
    # rule: the upright sentry stance with paws held in front of the chest = meerkat
    F.blob([("e", 0, .25, .12, .22), ("c", 0, .3, .02, .7, .085), ("e", .04, .8, .08, .08)], base, pat)
    F.ell(.03, .45, .05, .2, belly)
    F.cap(.04, .58, .1, .5, .025, base)
    F.ell(.11, .49, .025, .02, dark)
    F.taper([(.08, .8), (.14, .78), (.19, .76)], .045, .02, base)
    F.dot(.2, .76, .012, dark)
    F.ell(.08, .82, .035, .025, dark, rot=-.3)                   # dark eye patch
    F.dot(.085, .82, .012, EYE)
    F.ell(-.02, .85, .022, .022, dark)
    for u in (-.03, .07):
        F.ell(u, .02, .05, .02, scale(base, .8))


# ================================================================ red panda
def draw_red_panda(cv, ctx, inst):
    F = Frame(cv, ctx, inst)
    base = coat(inst)
    fit(F, -.95, .62, .62)
    dark = (40, 26, 22)
    white = (246, 240, 230)
    pat = chain(fur(F, .16, 77), body_belly(F, base, scale(base, .45), .2, .32))
    # ringed bushy tail (rule: rust-and-cream ringed tail + white face mask = red panda, not fox)
    F.taper([(-.35, .36), (-.55, .34), (-.75, .28), (-.9, .22)], .1, .09, base,
            ring_bands(F, mix(base, white, .5), .1))
    F.cap(.25, .25, .26, .04, .05, dark)
    F.cap(-.27, .28, -.28, .04, .055, dark)
    F.blob([("e", -.2, .32, .2, .2), ("c", -.2, .32, .22, .33, .17), ("e", .42, .42, .14, .13)], base, pat)
    F.ell(.47, .42, .1, .07, white)                               # white muzzle
    F.ell(.42, .5, .06, .03, white, rot=-.2)                      # white brows
    F.cap(.43, .44, .45, .36, .018, scale(base, .8), lit=False)   # red tear mark
    F.dot(.56, .42, .02, BLACK)
    F.dot(.45, .46, .02, EYE)
    for du, sh in ((-.07, .8), (0, 1.0)):
        F.ell(.35 + du, .58, .045, .05, white if sh == 1.0 else scale(white, .85))
        F.ell(.35 + du, .575, .025, .03, base, lit=False)
    F.cap(.29, .25, .3, .04, .052, dark)
    F.cap(-.23, .28, -.24, .04, .057, dark)


# ================================================================ registry
concept("goat", height=.95, aspect=.91, row="front", setting="field", animal=True, on_top=.62,
        default_color=(178, 132, 88),
        synonyms=["billy goat", "nanny goat", "kid goat", "baby goat", "goatling", "ibex", "mountain goat", "pygmy goat"],
        implied_colors={"mountain goat": "white"},
        natural_colors={"white": (238, 234, 224), "brown": (150, 98, 58), "black": (48, 42, 42),
                        "gray": (150, 146, 142)})(draw_goat)
concept("raccoon", height=.36, aspect=2.3, row="front", setting="field", animal=True, on_top=.7,
        default_color=(132, 128, 126), synonyms=["racoon", "trash panda"],
        natural_colors={"gray": (132, 128, 126), "grey": (132, 128, 126)})(draw_raccoon)
concept("leopard", height=.85, aspect=1.7, row="mid", setting="field", animal=True, on_top=.72,
        default_color=(222, 172, 88), synonyms=["cheetah", "jaguar", "panther", "black panther", "snow leopard",
                                                "leopard cub", "cheetah cub", "ocelot"],
        implied_colors={"black panther": "black", "snow leopard": "white", "panther": "black"},
        natural_colors={"yellow": (228, 180, 80), "golden": (222, 168, 80), "orange": (224, 150, 70),
                        "white": (226, 224, 218), "black": (40, 36, 38)})(draw_leopard)
concept("eagle", height=.7, aspect=2.5, row="sky", setting="field", animal=True, flying=True, on_top=.6,
        default_color=(92, 62, 40), synonyms=["bald eagle", "golden eagle", "hawk", "falcon", "kestrel", "buzzard",
                                              "vulture", "condor", "bird of prey", "red tailed hawk"],
        natural_colors={"brown": (92, 62, 40), "black": (40, 36, 38), "gray": (120, 118, 120)})(draw_eagle)
concept("swan", height=.75, aspect=.96, row="front", setting="water", animal=True, on_top=.5, shadow=False,
        default_color=(246, 245, 240), synonyms=["mute swan", "cygnet"],
        implied_colors={"black swan": "black"},
        natural_colors={"white": (246, 245, 240), "black": (40, 38, 42)})(draw_swan)
concept("goose", height=.8, aspect=.96, row="front", setting="field", animal=True, on_top=.5,
        default_color=(140, 120, 98), synonyms=["canada goose", "gander", "gosling", "domestic goose"],
        plurals={"goose": "geese", "canada goose": "canada geese"},
        natural_colors={"white": (246, 244, 238), "gray": (150, 148, 146)})(draw_goose)
concept("crocodile", height=.5, aspect=4.2, row="front", setting="water", animal=True, on_top=.8, shadow=False,
        default_color=(84, 106, 58), synonyms=["alligator", "croc", "gator", "caiman"],
        natural_colors={"green": (84, 116, 58)})(draw_crocodile)
concept("hippo", height=1.5, aspect=1.66, row="mid", setting="field", animal=True, on_top=.82,
        default_color=(128, 112, 124), synonyms=["hippopotamus", "baby hippo", "pygmy hippo"],
        plurals={"hippopotamus": "hippopotamuses"},
        natural_colors={"gray": (128, 112, 124), "purple": (130, 90, 160), "pink": (220, 150, 160)})(draw_hippo)
concept("rhino", height=1.7, aspect=1.48, row="mid", setting="field", animal=True, on_top=.82,
        default_color=(142, 138, 134), synonyms=["rhinoceros", "white rhino", "black rhino", "baby rhino"],
        plurals={"rhinoceros": "rhinoceroses"}, implied_colors={"black rhino": "black", "white rhino": "white"},
        # rule: "black/white rhino" are species names, but drawn as dark / pale grey so the named colour still reads
        natural_colors={"gray": (142, 138, 134), "black": (62, 60, 60), "white": (214, 211, 205)})(draw_rhino)
concept("donkey", height=1.3, aspect=1.03, row="mid", setting="field", animal=True, on_top=.6,
        default_color=(138, 130, 124), synonyms=["mule", "burro", "ass", "jackass", "baby donkey"],
        natural_colors={"gray": (138, 130, 124), "brown": (125, 92, 66), "white": (232, 228, 222)})(draw_donkey)
concept("llama", height=1.8, aspect=.73, row="mid", setting="field", animal=True, on_top=.55,
        default_color=(238, 228, 206), synonyms=["alpaca", "guanaco", "vicuna"],
        natural_colors={"white": (242, 238, 228), "brown": (150, 105, 70), "cream": (238, 228, 206)})(draw_llama)
concept("field mouse", height=.06, aspect=2.6, row="front", setting="field", animal=True, on_top=.8,
        default_color=(150, 140, 136), synonyms=["rat", "gerbil", "house mouse", "dormouse", "vole", "shrew", "lab mouse"],
        plurals={"field mouse": "field mice", "house mouse": "house mice", "dormouse": "dormice", "lab mouse": "lab mice"},
        natural_colors={"brown": (140, 100, 70), "white": (244, 242, 238), "gray": (150, 146, 144)})(draw_mouse)
concept("hamster", height=.07, aspect=1.25, row="front", setting="field", animal=True, on_top=.9,
        default_color=(222, 150, 72), synonyms=["guinea pig", "cavy", "dwarf hamster"],
        natural_colors={"golden": (222, 156, 72), "brown": (170, 110, 60), "orange": (226, 140, 60)})(draw_hamster)
concept("hedgehog", height=.13, aspect=1.6, row="front", setting="field", animal=True, on_top=.9,
        default_color=(118, 92, 70), synonyms=["hedgehog pet", "urchin hedgehog"],
        natural_colors={"brown": (118, 92, 70)})(draw_hedgehog)
concept("seal", height=.45, aspect=2.2, row="front", setting="beach", animal=True, on_top=.7,
        default_color=(130, 130, 136), synonyms=["sea lion", "walrus", "harbor seal", "harbour seal", "seal pup", "fur seal",
                                                 "elephant seal"],
        natural_colors={"gray": (130, 130, 136), "brown": (120, 88, 60), "white": (240, 238, 232)},
        implied_colors={"sea lion": "brown", "walrus": "brown"},
        plurals={"walrus": "walruses"})(draw_seal)
concept("otter", height=.3, aspect=2.68, row="front", setting="field", animal=True, on_top=.8,
        default_color=(112, 78, 52), synonyms=["sea otter", "river otter"],
        natural_colors={"brown": (112, 78, 52)})(draw_otter)
concept("beaver", height=.35, aspect=2.33, row="front", setting="field", animal=True, on_top=.8,
        default_color=(128, 84, 50), synonyms=[],
        natural_colors={"brown": (128, 84, 50)})(draw_beaver)
concept("bat", height=.18, aspect=2.2, row="sky", setting="field", animal=True, flying=True, on_top=.6,
        default_color=(52, 44, 50), synonyms=["fruit bat", "vampire bat", "flying fox"],
        natural_colors={"black": (40, 34, 40), "brown": (100, 70, 50)})(draw_bat)
concept("peacock", height=1.2, aspect=1.1, row="front", setting="field", animal=True, on_top=.5,
        default_color=(30, 96, 200), synonyms=["peafowl", "peahen"],
        natural_colors={"blue": (30, 96, 200), "white": (244, 242, 236)})(draw_peacock)
concept("lizard", height=.08, aspect=3.0, row="front", setting="desert", animal=True, on_top=.8,
        default_color=(110, 175, 60), synonyms=["gecko", "iguana", "komodo dragon", "monitor lizard", "salamander", "newt",
                                               "skink"],
        natural_colors={"green": (92, 160, 70)})(draw_lizard)
concept("chameleon", height=.25, aspect=1.5, row="front", setting="field", animal=True, on_top=.9,
        default_color=(80, 170, 70), synonyms=[],
        natural_colors={"green": (80, 170, 70)})(draw_chameleon)
concept("moose", height=2.3, aspect=1.18, row="mid", setting="field", animal=True, on_top=.58,
        default_color=(78, 56, 40), synonyms=["bull moose", "cow moose"],
        natural_colors={"brown": (78, 56, 40)}, plurals={"moose": "moose"})(draw_moose)
concept("bison", height=1.8, aspect=1.28, row="mid", setting="field", animal=True, on_top=.75,
        default_color=(120, 82, 52), synonyms=["buffalo", "american bison", "water buffalo", "yak"],
        natural_colors={"brown": (120, 82, 52)}, plurals={"buffalo": "buffaloes", "bison": "bison"})(draw_bison)
concept("sloth", height=.9, aspect=1.2, row="front", setting="field", animal=True, on_top=.95,
        default_color=(150, 120, 90), synonyms=["three toed sloth", "two toed sloth", "baby sloth"],
        natural_colors={"brown": (150, 120, 90)})(draw_sloth)
concept("toucan", height=.5, aspect=.92, row="front", setting="field", animal=True, on_top=.9,
        default_color=(34, 30, 32), synonyms=[])(draw_toucan)
concept("hyena", height=.85, aspect=1.24, row="mid", setting="field", animal=True, on_top=.7,
        default_color=(176, 150, 112), synonyms=["spotted hyena", "hyaena"],
        natural_colors={"brown": (150, 120, 85), "tan": (190, 160, 118)})(draw_hyena)
concept("capybara", height=.6, aspect=1.43, row="front", setting="field", animal=True, on_top=.85,
        default_color=(166, 110, 62), synonyms=[],
        natural_colors={"brown": (166, 110, 62)})(draw_capybara)
concept("platypus", height=.15, aspect=4.4, row="front", setting="field", animal=True, on_top=.8,
        default_color=(120, 82, 54), synonyms=["duck billed platypus", "duckbill platypus"],
        plurals={"platypus": "platypuses"})(draw_platypus)
concept("armadillo", height=.2, aspect=2.84, row="front", setting="field", animal=True, on_top=.85,
        default_color=(150, 132, 112), synonyms=[],
        natural_colors={"gray": (150, 146, 140), "brown": (140, 112, 86)})(draw_armadillo)
concept("meerkat", height=.32, aspect=.52, row="front", setting="desert", animal=True, on_top=.95,
        default_color=(196, 160, 112), synonyms=["mongoose", "suricate"],
        natural_colors={"tan": (196, 160, 112), "brown": (170, 128, 84)})(draw_meerkat)
concept("red panda", height=.3, aspect=2.53, row="front", setting="field", animal=True, on_top=.8,
        default_color=(196, 82, 36), synonyms=["lesser panda"],
        natural_colors={"red": (196, 82, 36), "orange": (210, 100, 40)})(draw_red_panda)
