"""Knowledge base: every concept is drawing code plus real-world facts (height, aspect, where it lives).
No bitmaps anywhere: each concept is a parametric recipe of lit shapes.
The nine oldest and most-prompted concepts (dog, cat, bird, tree, pine, house, car, ball, flower) vary their
drawing by the exact noun used (inst.word): breeds, tree species, house and car types, ball sports, flower kinds."""
from ..kit import *
from ..understanding import COLORS
from .animals import Frame

# rule: animals map colour words onto natural coat colours ("red dog" = russet, "blue dog" = blue-grey)
COAT = {"red": (175, 80, 40), "orange": (222, 132, 55), "yellow": (222, 182, 100), "golden": (215, 165, 85),
        "gold": (215, 165, 85), "black": (42, 38, 38), "white": (236, 232, 225), "brown": (150, 95, 50),
        "gray": (128, 126, 130), "grey": (128, 126, 130), "blue": (108, 118, 140), "silver": (170, 172, 178),
        "tan": (200, 160, 110), "cream": (238, 222, 195)}
WHITE = (244, 240, 232)
BLACK = (36, 32, 34)
EYE = (22, 16, 16)
NOSE = (28, 22, 24)
PINK = (232, 150, 160)


def rgb(word, default):
    return COLORS.get(word, default) if word else default


def coat(word, default):
    # rule: natural words map to natural coats; unnatural colours stay literal so the prompt is followed
    if word in COAT and word in ("black", "white", "brown", "gray", "grey", "golden", "gold", "tan", "cream", "orange"):
        return COAT[word]
    return COLORS.get(word, default) if word else default


def word_of(inst):
    return (getattr(inst, "word", "") or "").lower()


def pick(word, table, default):
    """First table key that occurs in the noun (substring, so plurals like 'puppies' / 'huskies' match)."""
    for keys, val in table:
        if any(k in word for k in keys):
            return val
    return default


def spots(F, dark, cell=.075, frac=.32, seed=1):
    """Jittered round spots (dalmatian). rule: a spot never shrinks below ~1.3 pixels so it survives pixel art."""
    cell = max(cell, 3.6 * F.px / F.s)
    rad = max(frac * cell, 1.3 * F.px / F.s)

    def pat(px, py, b):
        u, v = F.uv(px, py)
        gx, gy = u / cell, v / cell
        ix, iy = math.floor(gx), math.floor(gy)
        for j in (0, 1):
            for i in (0, 1):
                cx, cy = ix + i, iy + j
                if noise(cx * 3.1, cy * 1.7, seed) < .45:
                    continue
                ox, oy = noise(cx * 1.3, cy * 2.9, seed + 3) - .5, noise(cx * 2.3, cy * 1.1, seed + 5) - .5
                if math.hypot(gx - cx - ox * .5, gy - cy - oy * .5) * cell < rad:
                    return dark
        return b
    return pat


# ---------------------------------------------------------------- dogs + cats (one side-view skeleton)
# Geometry in units of the drawn height (Frame): lg leg length, bt half body depth, bl half body length,
# hr head radius, sn snout length, snr snout radius, sc overall scale inside the box.
DOG_DEFAULT = dict(base=(160, 102, 56), belly=(240, 226, 200), ear_k=.62, ears="flop", tail="wag", marks="blaze",
                   lg=.33, bt=.15, bl=.26, hr=.14, sn=.13, snr=.062, sc=1.0, lr=.045, collar=True)
DOG_BREEDS = [
    (("pupp", "pup"), dict(base=(205, 150, 92), lg=.25, bt=.16, bl=.19, hr=.19, sn=.07, snr=.07, sc=.74, ears="flop",
                           tail="wag", puppy=True)),
    # rule: doodles = poodle clip + floppy ears in apricot/cream
    (("doodle",), dict(base=(226, 196, 150), ears="flop", ear_k=.85, tail="plume", marks="plain", lg=.35, bt=.15,
                       bl=.25, hr=.145, sn=.12, snr=.06)),
    (("corgi",), dict(base=(214, 122, 52), belly=WHITE, ears="up", ear_h=.16, tail="stub", marks="corgi",
                      lg=.17, bt=.15, bl=.29, hr=.15, sn=.12, snr=.058, sc=.92, ear_k=1.0, collar=False)),
    (("dalmatian",), dict(base=(240, 237, 230), ears="flop", ear_k=None, tail="wag", marks="spots", lg=.39,
                          bt=.13, bl=.27, hr=.13, sn=.14, snr=.055, lr=.04)),
    (("poodle",), dict(base=(242, 238, 232), ears="pom", tail="pom", marks="poodle", lg=.37, bt=.12, bl=.22,
                       hr=.12, sn=.14, snr=.045, lr=.03, collar=False)),
    (("husk",), dict(base=(112, 118, 130), belly=WHITE, ears="up", ear_h=.15, tail="curl", marks="husky",
                     lg=.34, bt=.15, bl=.27, hr=.14, sn=.13, snr=.06, ear_k=1.0, collar=False, eye=(110, 175, 235))),
    (("dachshund", "wiener", "sausage"), dict(base=(150, 72, 34), ears="long", tail="thin", marks="plain",
                                              lg=.13, bt=.12, bl=.36, hr=.12, sn=.15, snr=.05, sc=.82, lr=.04)),
    (("bulldog",), dict(base=(205, 160, 112), belly=WHITE, ears="fold", tail="stub", marks="bull", lg=.2, bt=.19,
                        bl=.21, hr=.17, sn=.035, snr=.085, sc=.9, lr=.06, ear_k=.75)),
    (("retriever", "golden", "labrador"), dict(base=(215, 165, 85), ears="flop", tail="plume", marks="blaze",
                                               belly=(240, 214, 160), lg=.35, bt=.16, bl=.28, hr=.14, sn=.14,
                                               snr=.064, ear_k=.85)),
    (("beagle",), dict(base=(200, 130, 62), belly=WHITE, ears="long", tail="wag", marks="beagle", lg=.31,
                       bt=.15, bl=.25, hr=.14, sn=.12, snr=.065, ear_k=.85)),
    # rule: shiba inu = fox-red coat, white cheeks/chest (corgi-style marks), pricked ears and a tail curled over the back
    (("shiba", "akita"), dict(base=(208, 120, 58), belly=WHITE, ears="up", ear_h=.14, tail="curl", marks="corgi",
                              lg=.31, bt=.15, bl=.25, hr=.145, sn=.11, snr=.058, ear_k=1.0, collar=False)),
    (("terrier",), dict(base=(205, 172, 118), ears="fold", tail="stub_up", marks="saddle", lg=.3, bt=.14,
                        bl=.23, hr=.13, sn=.12, snr=.06, sc=.85)),
]
CAT_DEFAULT = dict(base=(132, 126, 122), belly=(225, 218, 205), ears="cat", tail="cat", marks="tabby",
                   lg=.29, bt=.135, bl=.27, hr=.14, sn=0, snr=.05, sc=1.0, lr=.038, eye=(160, 200, 70), cat=True)
CAT_BREEDS = [
    (("kitten",), dict(base=(150, 140, 132), lg=.25, bt=.13, bl=.18, hr=.17, sc=.74, puppy=True)),
    (("siamese",), dict(base=(236, 222, 196), marks="points", eye=(90, 160, 235))),
    # (wave 14 figures2, qcoat) coat patterns named by the breed word
    (("tuxedo",), dict(base=(36, 34, 40), belly=(244, 242, 236), marks="blaze")),
    (("calico",), dict(base=(244, 240, 232), marks="calico")),
    (("tortoiseshell", "tortie"), dict(base=(48, 38, 34), marks="tortie")),
]


def _night_on(name):
    """night-wave knob (PYDRAW_EXP name=0 turns the rule off)"""
    import os
    ev = dict(kv.split("=") for kv in os.environ.get("PYDRAW_EXP", "").split(",") if "=" in kv)
    return ev.get(name, "1") != "0"


def zzz(F, u, v, night=False, k=1.0):
    """rule (night, sleep2): sleep reads from a trail of z's rising from the head, small to big (a comic convention)"""
    c = (70, 60, 120) if not night else (225, 225, 245)
    for i, (du, dv, r) in enumerate(((0, 0, .035), (-.06, .08, .05), (-.14, .19, .068))):
        r *= k
        a, b = F.P(u + du * k - r, v + dv * k + r)
        c2, d2 = F.P(u + du * k + r, v + dv * k + r)
        e, g = F.P(u + du * k - r, v + dv * k - r)
        h2, i2 = F.P(u + du * k + r, v + dv * k - r)
        w = max(.5, r * F.s * .28)
        F.cv.capsule(a, b, c2, d2, w, c)
        F.cv.capsule(c2, d2, e, g, w, c)
        F.cv.capsule(e, g, h2, i2, w, c)


def quad(cv, ctx, inst, P):
    """Side-view dog/cat: one soft body blob (haunch, barrel, chest, neck, head, snout) on two-segment legs."""
    cat = P.get("cat", False)
    lg, bt, bl, hr, sn, snr = P["lg"], P["bt"], P["bl"], P["hr"], P["sn"], P["snr"]
    # rule (wave 13 figures, qhead): a grown dog's muzzle is about as long as its skull - the old snout hid inside the
    # round head ball and every dog read as a puppy / teddy. Lengthen it and pull the skull back (a "stop" between).
    qhead = not cat and not P.get("puppy") and sn > .1 and _night_on("qhead")
    if qhead:
        sn += hr * .3
    if not inst.color and getattr(inst, "hair", None) and _night_on("qcoat"):
        # rule (wave 14 figures2, qcoat): the parser reads "ginger" / "blonde" as a hair colour; on a dog or cat it is
        # the coat ("a ginger cat" was a grey tabby)
        inst.color = {"red": "orange", "blonde": "golden", "brown": "brown", "black": "black", "white": "white",
                      "gray": "gray", "orange": "orange"}.get(inst.hair)
    F = Frame(cv, ctx, inst)
    marks = P["marks"]
    base = coat(inst.color, P["base"]) if inst.color else P["base"]
    if cat and inst.color in ("black", "white"):
        marks = "solid"                       # rule: black and white cats are solid, no tabby stripes
    if inst.color and marks in ("spots",) and inst.color == "black":
        marks = "plain"
    belly = P["belly"]
    if inst.color in ("white", "cream"):
        belly = scale(base, .96)
    vb = lg + bt                              # body centre height
    hu = bl + (.12 if not cat else .1) + (.02 if P.get("puppy") else 0)
    hv = vb + bt + (.17 if not cat else .13) + (-.02 if P.get("puppy") else 0)
    tu, tv = -bl - bt * .75, vb + bt * .45     # tail root
    asleep = inst.pose == "sleeping" and _night_on("sleep2")
    if asleep:
        # rule (night, sleep2): a sleeping dog / cat rests its head low and forward on its paws (it used to lie with
        # its head up, eyes open - "awake")
        hu, hv = bl + hr * .9 + .05, vb + bt * .15
    sit = inst.pose == "sitting" and _night_on("sit2") and not asleep
    if sit:
        # rule (night characters 2, sit2): a sitting dog / cat in side view - haunch down on the ground, chest up on
        # straight front legs, head high, tail laid along the ground (it used to stand, or became a front-facing
        # sit character that lost the sleek profile: "a black cat sitting on a fence")
        Hu, Hv = -bl * .42, bt * 1.2
        Cu, Cv = bl * .38, lg + bt * .55
        hu, hv = Cu + hr * .55 + (.02 if not cat else 0), lg + bt * 2.0 + (.08 if cat else .1)
        tu, tv = Hu - bt * .9, bt * .6
        vb = bt * .7          # belly / stripe bands of the coat pattern follow the low haunch
    eh = P.get("ear_h", .2 if cat else .1)
    # rule: auto-fit: the skeleton is measured and scaled so ears, tail and nose stay inside the box
    top = max(hv + hr + (eh if P["ears"] in ("up", "cat") else .02), tv + (.42 if cat else .3))
    front = hu + max(sn + snr, hr)
    back = -tu + (.22 if P["tail"] in ("wag", "plume", "thin") else .12 if cat else .08)
    if sit:
        top = hv + hr + (eh if P["ears"] in ("up", "cat") else .02)
        back = -Hu + bt * 1.3 + (.12 if cat else .1)
    run = inst.pose in ("running", "jumping") and _night_on("run2")
    if run:
        # rule (night, run2): a running dog / cat is drawn in the flying gallop - front legs reaching forward, hind
        # legs stretched back, all four off the ground - so its box must hold the longer silhouette
        front, back = front + .16, back + .2
    half = inst.w / inst.h / 2 * .97
    fit = min(1.0, 1.0 / top, half * 2 / (front + back))
    F.s = inst.h * P["sc"] * fit
    F.x = inst.x - F.f * (front - back) / 2 * F.s     # rule: centre the measured silhouette in the box
    if run:
        F.y -= lg * (.22 if inst.pose == "running" else .7) * F.s   # airborne: the shadow stays on the ground below
    fz = .14 if marks != "poodle" else .3

    def furp(px, py, b):
        u, v = F.uv(px, py)
        return scale(b, 1 - fz / 2 + fz * fbm(u * 10, v * 10, 3))
    dark = (30, 26, 28) if inst.color != "black" else (210, 205, 200)
    spot = spots(F, dark, seed=inst.k + 2) if marks == "spots" else None
    per = max(2.8 * F.px / F.s, .065)
    cream = mix(base, WHITE, .75) if marks not in ("corgi", "husky", "beagle", "bull") else WHITE

    def pattern(px, py, b):
        u, v = F.uv(px, py)
        dh = math.hypot((u - hu) / (hr * 1.1), (v - hv) / (hr * 1.1))
        on_head = dh < 1.0 or u > hu + hr * .4
        if marks == "spots":
            b = spot(px, py, b)
        elif marks == "tabby":
            # rule: tabby stripes run across the back and fade out toward the belly
            ph = u / per + .6 * fbm(u * 8, v * 8, 9)
            if (ph % 1.0) < .38 and v > vb - bt * .1 and not on_head:
                b = scale(b, .62)
            if on_head and v > hv + hr * .35 and (u / (per * .6)) % 1.0 < .4:
                b = scale(b, .66)
        elif marks == "points":
            # rule: siamese: cream body, dark brown mask, ears, legs and tail ("points")
            pt = (78, 56, 44) if not inst.color else scale(base, .45)
            dm = math.hypot((u - hu - hr * .7) / (hr * 1.1), (v - hv + hr * .3) / (hr * 1.05))
            if dm < 1:
                b = mix(pt, b, dm ** 3)
        elif marks in ("calico", "tortie"):
            # rule (qcoat): calico = white with big orange and black patches; tortoiseshell = black mottled with ginger
            n_ = fbm(u * 4.5 + 3.1, v * 4.5, 7)
            if marks == "calico":
                b = (226, 128, 48) if n_ > .58 else (40, 36, 38) if n_ < .36 else b
                if not on_head and v < vb - bt * .2:
                    b = belly
            else:
                b = (200, 110, 50) if n_ > .55 else b
        elif marks in ("saddle", "beagle"):
            if v > vb + bt * .2 and -bl - .08 < u < bl - .02:
                b = mix(b, BLACK if marks == "beagle" else scale(base, .55), .85)
        if marks == "husky":
            # rule: husky mask: white face below the eye line and white cheeks, grey cap above
            if on_head and (v < hv + hr * .02 or u > hu + hr * .55):
                b = WHITE
            if on_head and abs(u - hu - hr * .32) < hr * .14 and abs(v - hv - hr * .35) < hr * .1:
                b = WHITE                     # eyebrow spot
        if marks in ("blaze", "corgi", "husky", "beagle", "bull", "tabby", "plain", "points"):
            # pale belly / chest
            if not on_head and v < vb - bt * .3 and -bl - .05 < u < bl + .12:
                b = mix(b, belly if marks != "plain" else scale(base, 1.12), min(1, (vb - bt * .3 - v) / (bt * .25)))
            d = math.hypot((u - bl - bt * .55) / (bt * .55), (v - vb - bt * .1) / (bt * 1.0))
            if d < 1 and marks in ("blaze", "corgi", "husky", "beagle", "bull"):
                b = mix(b, belly, min(1, (1 - d) * 3))
        if marks in ("blaze", "corgi", "beagle", "bull", "tabby"):
            # rule: a pale muzzle makes the snout pop as a separate shape
            if u > hu + hr * .35 and v < hv - hr * .05:
                b = mix(b, cream, .85)
        if marks in ("corgi", "beagle") and on_head and abs(u - hu - hr * .2) < hr * .13 and v > hv - hr * .2:
            b = WHITE                         # white blaze up the forehead
        return furp(px, py, b)
    sock_h = {"corgi": lg * .55, "husky": lg + bt * .3, "beagle": lg * .45, "bull": lg * .4}.get(marks, -1)
    pt_h = lg * .8 if marks == "points" else -1

    def legpat(px, py, b):
        u, v = F.uv(px, py)
        if spot:
            b = spot(px, py, b)
        if v < sock_h:
            b = WHITE
        if v < pt_h:
            b = mix((78, 56, 44) if not inst.color else scale(base, .45), b, v / pt_h * .5)
        return furp(px, py, b)
    far = scale(base, .72)
    lr = P["lr"]
    ear_c = scale(base, P["ear_k"]) if P.get("ear_k") else (40, 34, 34)
    if marks == "points":
        ear_c = (70, 50, 40) if not inst.color else scale(base, .45)

    if asleep and (cat or _night_on("qcurl2")) and _night_on("qcurl") and getattr(cv, "clip_y", None) is not None \
            and inst.pose == "sleeping":
        # rule (wave 13 figures, qcurl): a sleeping cat curls into a round loaf - back rounded up, head tucked down at
        # the front resting on its paws, the tail wrapped round the front; ears still up. (It lay stretched out flat
        # like a log.) The compose pass sank it into the ground: find the ground line in local units.
        g = (F.y - cv.clip_y) / F.s
        F.x = inst.x - F.f * .02 * F.s
        F.blob([("e", -.04, g + .14, .3, .16), ("e", -.16, g + .17, .17, .15)], base, pattern)
        ec = ear_c if marks == "points" else base
        if not cat:
            # (wave 14 figures2, qcurl2) dogs sleep curled too: the same loaf, the muzzle laid along the front paws,
            # ears by type (pricked ears stay up, floppy ears hang over the cheek), tail wrapped round the front
            F.ell(.3, g + .14, .11, .1, base, pattern=pattern)
            F.ell(.42, g + .1, .1, .055, base if marks not in ("blaze", "corgi", "beagle", "bull", "tabby") else mix(base, cream, .7))
            F.ell(.39, g + .045, .07, .035, scale(base, .95))
            if P["ears"] == "up":
                F.poly([(.22, g + .2), (.3, g + .23), (.24, g + .33)], scale(base, .9), (0, .3, .9))
            else:
                F.ell(.24, g + .15, .05, .08, scale(base, .72), rot=.35)
            tc = scale(base, .9)
            F.taper([(-.33, g + .1), (-.24, g + .025), (-.02, g + .02), (.2, g + .025), (.33, g + .05)], .03, .034, tc)
            F.cap(.3, g + .16, .34, g + .15, .008, EYE, lit=False)
            F.dot(.515, g + .11, .02, (30, 24, 24))
            zzz(F, .2, g + .38, night=ctx.time == "night")
            return
        for du, sh in ((-.07, .78), (0, 1.0)):
            F.poly([(.23 + du, g + .19), (.33 + du, g + .22), (.26 + du, g + .32)], scale(ec, sh), (0, .3, .9))
            if du == 0:
                F.poly([(.25, g + .21), (.305, g + .225), (.265, g + .29)], PINK if inst.color != "pink" else scale(base, .6),
                       (0, .2, 1))
        hp = pattern if marks != "points" else (lambda px, py, b: mix(b, (78, 56, 44) if not inst.color else scale(base, .45), .7))
        F.cap(.21, g + .2, .2, g + .06, .012, scale(base, .62), lit=False)          # the cheek contour against the body
        F.ell(.3, g + .13, .12, .1, base, pattern=hp)
        F.ell(.38, g + .045, .07, .035, scale(base, .95) if marks != "points" else (78, 56, 44))    # front paws under the chin
        tc = scale(base, .9) if marks != "points" else (78, 56, 44)
        F.taper([(-.33, g + .1), (-.24, g + .025), (-.02, g + .02), (.2, g + .025), (.33, g + .05)], .03, .034, tc)
        F.cap(.28, g + .15, .32, g + .135, .008, EYE, lit=False)        # shut eye
        F.cap(.32, g + .135, .35, g + .145, .008, EYE, lit=False)
        F.dot(.41, g + .11, .012, PINK if inst.color != "pink" else (150, 60, 80))
        zzz(F, .2, g + .38, night=ctx.time == "night")
        return
    # --- tail (behind everything)
    tail = P["tail"]
    if "tail" in ((getattr(inst, "attrs", None) or {}).get("absent") or ()):
        tail = None   # night wave (language): "a cat with no tail" (attrs from pydraw/language.py)
    tcol = base
    if tail == "wag":
        F.taper([(tu, tv), (tu - .08, tv + .1), (tu - .13, tv + .2), (tu - .14, tv + .27)], .035, .022, tcol, pattern)
        if marks == "beagle":
            F.ell(tu - .14, tv + .27, .028, .035, WHITE)
    elif tail == "plume":
        # rule: a retriever's tail is a thick feathered plume carried level
        F.taper([(tu, tv), (tu - .1, tv + .04), (tu - .19, tv + .02), (tu - .25, tv - .04)], .05, .04, tcol, pattern)
        F.taper([(tu - .05, tv - .01), (tu - .14, tv - .04), (tu - .22, tv - .08)], .03, .02, scale(base, .9))
    elif tail == "thin":
        F.taper([(tu, tv), (tu - .1, tv + .02), (tu - .2, tv + .02)], .03, .016, tcol, pattern)
    elif tail == "curl":
        # rule: husky tail curls up over the back in a fluffy ring with a pale underside
        c = [(tu + .02, tv - .02), (tu - .07, tv + .07), (tu - .07, tv + .17), (tu + .01, tv + .23), (tu + .09, tv + .2)]
        F.taper(c, .055, .045, tcol, pattern)
        F.taper(c[1:4], .02, .02, WHITE)
    elif tail == "pom":
        F.cap(tu + .02, tv - .02, tu - .05, tv + .14, .016, base)
        F.ell(tu - .06, tv + .17, .065, .065, base, pattern=furp)
    elif tail == "stub":
        F.ell(tu + .02, tv + .02, .04, .035, base, pattern=pattern)
    elif tail == "stub_up":
        F.taper([(tu + .02, tv), (tu - .01, tv + .1), (tu - .02, tv + .15)], .035, .025, base, pattern)
    elif sit and tail != "curl":
        # sitting: the tail lies along the ground; a cat's curls forward round the paws
        if cat:
            F.taper([(tu + .04, tv + .02), (tu - .06, tv - .04), (tu - .04, .025), (tu + .08, .018), (Cu + .02, .02)],
                    .03, .026, base, pattern)
        elif tail in ("stub", "stub_up", "pom"):
            F.ell(tu + .02, tv, .04, .035, base, pattern=pattern)
        else:
            F.taper([(tu + .04, tv + .02), (tu - .08, tv - .02), (tu - .17, .03)], .034, .024, base, pattern)
    elif tail == "cat" and asleep:
        F.taper([(tu + .02, tv - .02), (tu - .12, tv - .07), (tu - .24, tv - .08), (tu - .31, tv - .03)], .032, .026, base, pattern)
    elif tail == "cat" and run:
        F.taper([(tu + .02, tv - .02), (tu - .1, tv + .04), (tu - .2, tv + .1), (tu - .29, tv + .17)], .032, .026, base, pattern)
    elif tail == "cat":
        # rule: a cat holds its tail high with a question-mark hook at the tip
        k = 1.0 if not P.get("puppy") else .75
        F.taper([(tu + .02, tv - .02), (tu - .08 * k, tv + .08 * k), (tu - .11 * k, tv + .2 * k), (tu - .1 * k, tv + .32 * k),
                 (tu - .04 * k, tv + .38 * k)], .032, .028, base, pattern if marks != "points" else
                (lambda px, py, b: scale(mix(b, (78, 56, 44) if not inst.color else scale(base, .45), .85), 1)))

    # --- legs: (hip, knee, foot_u) far pair first (darker), near pair after the body
    def legs(du, col, near):
        r = lr * (1 if near else .95)
        if sit:
            fu = Cu + .03 + du * .6
            F.cap(Cu + du * .6, Cv - bt * .4, fu, .04, r * 1.1, col, legpat if near else None)
            pc = WHITE if (near and sock_h > 0) else col
            F.ell(fu + .022, .022, r * 1.3, .024, pc if near else scale(pc, .9))
            if near:   # the hind paw peeks out in front of the haunch
                F.ell(Hu + bt * .9, .024, r * 1.4, .026, scale(base, .92))
            return
        if run:
            ph = 0 if near else .05   # the far pair a beat behind
            hind = [(-bl + .02 + du, vb - .02), (-bl - .1 + du - ph, lg * .62), (-bl - .3 + du + ph, lg * .3)]
            fore = [(bl - .01 + du, vb - .03), (bl + .14 + du - ph, lg * .58), (bl + .3 + du - ph * 2, lg * .45)]
            for (h_, k_, f_), r0 in ((hind, r * 1.35), (fore, r * 1.15)):
                F.cap(h_[0], h_[1], k_[0], k_[1], r0, col, legpat if near else None)
                F.cap(k_[0], k_[1], f_[0], f_[1], r * .9, col, legpat if near else None)
                pc = WHITE if (near and sock_h > 0) else col
                F.ell(f_[0] + (.012 if f_ is fore[2] else -.012), f_[1], r * 1.25, r * 1.0, pc if near else scale(pc, .9))
            return
        # hind leg: thigh back-down to the hock, then down to the paw
        F.leg((-bl + .02 + du, vb - .02), (-bl - .05 + du, lg * .45), -bl - .01 + du, r * 1.35, r * .9, col,
              pattern=legpat if near else None)
        F.leg((bl - .01 + du, vb - .03), (bl + .01 + du, lg * .5), bl + .02 + du, r * 1.15, r * .9, col,
              pattern=legpat if near else None)
        for fu in (-bl - .01 + du, bl + .02 + du):
            if marks == "poodle":
                F.ell(fu, .055, .06, .055, col if not near else base, pattern=furp)   # rule: poodle pom-pom feet
            else:
                pc = col
                if near and sock_h > 0:
                    pc = WHITE
                if near and pt_h > 0:
                    pc = (78, 56, 44) if not inst.color else scale(base, .45)
                F.ell(fu + .022, .022, r * 1.3, .024, pc if near else scale(pc, .9))
    legs(.05, far, False)

    # --- body blob
    nr = bt * (.58 if not cat else .6)
    ck = 1.25 if marks == "bull" else 1.0
    # rule: a deep chest, a tucked-up waist and a rounded haunch, not a sausage of even thickness
    parts = [("e", -bl, vb + .02, bt * .98, bt * .95), ("c", -bl + .02, vb + bt * .2, bl * .2, vb + bt * .05, bt * .75),
             ("e", bl * .3, vb - bt * .05, bl * .75, bt * .95), ("e", bl, vb, bt * 1.08 * ck, bt * 1.12 * ck),
             ("c", bl + .02, vb + .05, hu - .02, hv - .04, nr), ("e", hu, hv, hr * 1.04, hr * .96)]
    if sit:
        parts = [("e", Hu, Hv, bt * 1.25, bt * 1.2), ("c", Hu + .02, Hv + .03, Cu, Cv, bt * .88),
                 ("e", Cu, Cv, bt * .95 * ck, bt * 1.12 * ck), ("c", Cu + .01, Cv + .04, hu - .02, hv - .04, nr),
                 ("e", hu, hv, hr * 1.04, hr * .96)]
    if marks == "poodle" and not sit:
        parts[0] = ("e", -bl, vb + .01, bt * 1.0, bt * .9)
    if qhead:
        parts[-1] = ("e", hu - hr * .08, hv + hr * .06, hr * .95, hr * .86)                # skull, set back
        parts.append(("c", hu + hr * .25, hv - hr * .28, hu + sn, hv - hr * .4, snr))      # muzzle below the stop
        parts.append(("c", hu, hv - hr * .5, hu + sn - hr * .15, hv - hr * .62, snr * .66))   # lower jaw / cheek
    elif sn > 0:
        parts.append(("c", hu + .02, hv - hr * .35, hu + sn, hv - hr * .4, snr))
    else:
        parts.append(("e", hu + hr * .55, hv - hr * .35, hr * .5, hr * .42))     # cat muzzle
    if marks == "bull":
        parts.append(("e", hu + hr * .5, hv - hr * .65, hr * .55, hr * .45))     # rule: bulldog jowls hang low
    if inst.pose == "grazing" and not sit and not asleep and not run and _night_on("qgraze"):
        # rule (wave 13 figures, qgraze): a dog / cat drinking or eating lowers its head to the ground - the neck swings
        # down from the shoulders, the head turns muzzle-down (bent frame; ears, face and collar come along)
        F.blob(parts[:4], base, pattern)
        F.bend(bl + .02, vb + .05, 2.2, 1.1)
        F.blob(parts[4:5], base, pattern)          # the neck
        F.bend(hu, hv, -.85, 1 / 1.1, add=True)
        F.blob(parts[5:], base, pattern)           # the head
    else:
        F.blob(parts, base, pattern)
    if marks == "poodle":
        # rule: poodle clip = fluffy chest ruff, hip pom, top-knot and ear puffs on a lean body
        F.ell(bl + .02, vb + .04, bt * 1.25, bt * 1.3, base, pattern=furp)
        F.ell(-bl - .02, vb + .03, bt * 1.0, bt * 1.0, base, pattern=furp)
        F.ell(hu - .02, hv + hr * .7, hr * .85, hr * .7, base, pattern=furp)

    # --- ears
    ears = P["ears"]
    if "ears" in ((getattr(inst, "attrs", None) or {}).get("absent") or ()):
        ears = None   # night wave (language): "a dog with no ears"
    if ears in ("up", "cat"):
        for k, sh in ((-1, .78), (1, 1.0)):
            o = hr * (.38 if k < 0 else 0) * -1
            b0, b1 = (hu - hr * .72 + o, hv + hr * .45), (hu + hr * .08 + o, hv + hr * .78)
            tip = (hu - hr * .32 + o + (hr * .05 if cat else 0), hv + hr + eh)
            F.poly([b0, b1, tip], scale(ear_c if (not cat or marks == "points") else base, sh), (0, .3, .9))
            if k > 0:
                inner = PINK if (cat or marks == "corgi") and inst.color != "pink" else scale(base, .5)
                m0 = (b0[0] * .6 + tip[0] * .4 + hr * .1, b0[1] * .6 + tip[1] * .4)
                m1 = (b1[0] * .6 + tip[0] * .4 - hr * .05, b1[1] * .6 + tip[1] * .4)
                F.poly([m0, m1, (tip[0] * .85 + (m0[0] + m1[0]) * .075, tip[1] - eh * .2)], inner, (0, .2, 1))
    elif ears == "flop":
        # (qgraze) a floppy ear hangs with gravity, not with the lowered head
        F.ell(hu - hr * .45, hv - hr * .05, hr * .34, hr * .72, ear_c, rot=-.3 + (F._rang() if F.rot else 0), pattern=furp)
    elif ears == "long":
        # rule: hound ears hang long below the jaw line
        F.ell(hu - hr * .45, hv - hr * .35, hr * .34, hr * .95, ear_c if marks != "beagle" else (150, 90, 45), rot=-.2,
              pattern=furp)
    elif ears == "fold":
        F.poly([(hu - hr * .7, hv + hr * .55), (hu - hr * .05, hv + hr * .95), (hu + hr * .15, hv + hr * .45)],
               ear_c, (0, .4, .9))
    elif ears == "pom":
        F.ell(hu - hr * .45, hv - hr * .3, hr * .5, hr * 1.0, scale(base, .95), pattern=furp)

    # --- face
    eye = P.get("eye", (60, 36, 20))
    ex, ey = hu + hr * .4, hv + hr * .22
    if asleep:
        # closed eye = a little downward arc, and a "z z Z" drifting up from the head
        er = .03 if P.get("puppy") else .024
        F.cap(ex - er * 1.2, ey + er * .2, ex, ey - er * .35, max(.006, er * .3), EYE, lit=False)
        F.cap(ex, ey - er * .35, ex + er * 1.1, ey + er * .1, max(.006, er * .3), EYE, lit=False)
        if cat:
            F.dot(hu + hr * .98, hv - hr * .22, .014, PINK if inst.color != "pink" else (150, 60, 80))
        else:
            nx, ny = (hu + sn + snr * .55, hv - hr * .32) if sn > .05 else (hu + hr * 1.02 + snr * .2, hv - hr * .3)
            F.dot(nx, ny, max(snr * .55, .02), NOSE)
        zzz(F, hu - hr * .2, hv + hr * 1.3, night=ctx.time == "night")
    elif cat:
        er = .028 if P.get("puppy") else .022
        glow = ctx.time == "night"
        ec = (215, 255, 120) if glow else (eye if inst.color != "black" else (232, 200, 50))
        if glow:      # rule: cat eyes shine at night
            F.ell(ex, ey, er * 2.2, er * 2.2, ec, lit=False, alpha=.3)
        F.dot(ex, ey, er, ec)
        F.cap(ex, ey - er * .7, ex, ey + er * .7, er * .35, EYE, lit=False)
        F.dot(hu + hr * .98, hv - hr * .22, .014, PINK if inst.color != "pink" else (150, 60, 80))
        if inst.h / getattr(cv, "unit", 1) > 34:
            for k in (-1, 1):
                F.cap(hu + hr * .9, hv - hr * .38, hu + hr * 1.7, hv - hr * (.38 - .22 * k), .004,
                      (240, 238, 230), lit=False, alpha=.75)
    else:
        er = .03 if P.get("puppy") else .021
        if eye != (60, 36, 20):
            F.dot(ex, ey, er * 1.1, eye)
            F.dot(ex + .004, ey, er * .55, EYE)
        else:
            F.dot(ex, ey, er, EYE)
        if P.get("puppy") and F.s * er > 1.6 * F.px:
            F.dot(ex - er * .3, ey + er * .35, er * .35, (255, 255, 255))
        nx, ny = (hu + sn + snr * .55, hv - hr * .32) if sn > .05 else (hu + hr * 1.02 + snr * .2, hv - hr * .3)
        F.dot(nx, ny, max(snr * .55, .02), NOSE)
        if marks == "bull":
            F.cap(hu + hr * .9, hv - hr * .75, hu + hr * .4, hv - hr * .8, .008, (90, 60, 50), lit=False)
    # --- collar (rule: pet dogs wear a red collar; red dogs get a blue one so it still reads)
    if P.get("collar") and not cat:
        cc = (205, 40, 50) if inst.color not in ("red", "pink", "orange") else (40, 90, 200)
        a = (bl + .02, vb + .05) if not sit else (Cu + .01, Cv + .04)
        bpt = (hu - .02, hv - .04)
        t = .42
        mx, my = a[0] + (bpt[0] - a[0]) * t, a[1] + (bpt[1] - a[1]) * t
        dx, dy = bpt[0] - a[0], bpt[1] - a[1]
        ln = math.hypot(dx, dy) or 1
        qx, qy = dy / ln * nr * 1.05, -dx / ln * nr * 1.05
        F.cap(mx - qx, my - qy, mx + qx, my + qy, .02, cc)
        F.dot(mx + qx * .9 + .01, my + qy * .9 - .025, .016, (235, 195, 60))
    F.unbend()
    # --- near legs
    legs(0, base, True)
    if getattr(inst, "holding", None) and _night_on("mouth2"):
        # rule (night): a dog / cat holds things in its MOUTH - report the mouth as the "hand" so the held thing
        # (a leash, a bone, a stick) is drawn there instead of floating in front of the chest
        inst.hand = F.P(hu + hr * .7 + (sn * .7 if sn > .05 else hr * .2), hv - hr * .62)
    if run:
        # rule (night, run2): speed lines streak behind a runner and dust puffs where its feet left the ground
        sl = mix(ctx.sky_col if hasattr(ctx, "sky_col") else (240, 240, 235), WHITE, .5)
        for k, dv in enumerate((bt * .6, 0, -bt * .55)):
            u0 = -bl - bt - .06 - .03 * k
            F.cap(u0, vb + dv, u0 - .22 + .05 * (k % 2), vb + dv, max(.008, .55 * F.px / F.s), sl, lit=False, alpha=.75)
        dust = (214, 200, 172)
        for k, (du_, r_) in enumerate(((-.42, .05), (-.55, .04), (-.66, .028))):
            X, Y = F.P(-bl + du_, 0)
            cv.ellipse(X, Y + lg * .22 * F.s - r_ * F.s * .5, r_ * F.s * 1.3, r_ * F.s, dust, 0, .8)


def draw_dog(cv, ctx, inst):
    P = dict(DOG_DEFAULT)
    P.update(pick(word_of(inst), DOG_BREEDS, {}))
    quad(cv, ctx, inst, P)


def draw_cat(cv, ctx, inst):
    P = dict(CAT_DEFAULT)
    P.update(pick(word_of(inst), CAT_BREEDS, {}))
    quad(cv, ctx, inst, P)


# ---------------------------------------------------------------- bird
# (keys, base, belly, wing, beak, extras)
BIRDS = [
    (("robin",), dict(base=(118, 98, 82), belly=(226, 112, 52))),
    (("cardinal",), dict(base=(205, 35, 40), crest=True, mask=True, beak=(235, 120, 50))),
    (("gull", "seagull"), dict(base=(242, 242, 240), wing=(165, 170, 180), tips=True, beak=(240, 200, 60),
                               legs=(230, 150, 90))),
    (("pigeon",), dict(base=(140, 142, 156), belly=(170, 165, 180), neck=(110, 150, 140))),
    (("dove",), dict(base=(238, 236, 232), wing=(220, 218, 214))),
    (("sparrow",), dict(base=(150, 108, 70), belly=(225, 210, 185), streaks=True)),
    (("parrot",), dict(base=(60, 170, 70), wing=(40, 100, 200), beak=(60, 50, 50), hook=True, long_tail=True,
                       face=(240, 210, 60))),
    (("crow", "raven"), dict(base=(36, 34, 42), beak=(30, 28, 32), belly=(46, 44, 54))),
    (("bluebird",), dict(base=(70, 120, 215), belly=(225, 130, 70))),
    (("canary",), dict(base=(245, 210, 60), belly=(250, 230, 120))),
]


def wing_pts(inst):
    """Flying wing: broad at the shoulder, swept up and back to a pointed tip.
    rule: alternate birds hold the wings up or level, so a flock looks like it is flapping."""
    if inst.k % 2 == 0:
        return [(-.17, .54), (.15, .56), (.04, .78), (-.1, 1.0), (-.4, .96), (-.28, .74)]
    return [(-.17, .54), (.15, .56), (.02, .66), (-.2, .84), (-.52, .8), (-.32, .6)]


def draw_bird(cv, ctx, inst):
    F = Frame(cv, ctx, inst)
    P = pick(word_of(inst), BIRDS, {})
    base = coat(inst.color, P.get("base", (70, 120, 210))) if inst.color else P.get("base", (70, 120, 210))
    belly = P.get("belly", mix(base, (248, 240, 222), .6))
    if inst.color and "belly" in P and inst.color not in ("black",):
        belly = mix(base, (248, 240, 222), .55)
    wing = P.get("wing", scale(base, .72))
    beak = P.get("beak", (240, 170, 50))
    flying = inst.pose == "flying"
    # rule: birds are drawn a little oversized in their box so the tiny body still reads at 128 px
    by = .5 if flying else .5
    bodyy = by + (.02 if flying else 0)

    def bpat(px, py, b):
        u, v = F.uv(px, py)
        t = (bodyy + .02 - v) / .14
        c = mix(b, belly, max(0, min(1, t))) if u > -.3 else b
        if P.get("streaks") and v > bodyy + .02 and (u * 25 + v * 8) % 1 < .3:
            c = scale(c, .7)
        return c
    hx, hy = (.3, .62) if flying else (.26, .7)
    if flying:
        hy = .6
    # tail (rule: a parrot carries a long tapering tail)
    tl = .5 if P.get("long_tail") else .32
    tcol = scale(base, .8) if not P.get("long_tail") else (200, 40, 40) if not inst.color else scale(base, .8)
    if flying:
        F.poly([(-.25, bodyy + .06), (-.25 - tl, bodyy + .1), (-.25 - tl * .9, bodyy - .04), (-.25, bodyy - .05)], tcol, (0, .3, .9))
    else:
        F.poly([(-.22, bodyy + .03), (-.22 - tl, bodyy - .14), (-.22 - tl * .8, bodyy - .24), (-.17, bodyy - .08)], tcol, (0, .3, .9))
    if flying:
        # rule: the far wing is raised behind the body, darker, so a flying bird reads as two wings
        F.poly([(p[0] + .08, p[1] - .02) for p in wing_pts(inst)], scale(wing, .68), (0, .5, .8))
    # body + head as one mass
    if flying:
        parts = [("c", -.2, bodyy, .12, bodyy - .01, .155), ("e", hx, hy, .14, .13)]
    else:
        parts = [("c", -.18, bodyy - .02, .12, bodyy + .04, .19), ("e", hx, hy, .15, .14)]
    F.blob(parts, base, bpat)
    if P.get("neck"):
        F.ell(hx - .08, hy - .1, .1, .07, P["neck"], alpha=.6)
    if P.get("face"):
        F.ell(hx + .03, hy + .01, .08, .08, P["face"])
    if P.get("crest"):
        # rule: cardinal = red bird with a pointed crest and a black face mask
        F.poly([(hx - .1, hy + .08), (hx + .04, hy + .12), (hx - .16, hy + .3)], base, (0, .4, .9))
    if P.get("mask"):
        F.ell(hx + .1, hy - .02, .07, .06, (25, 20, 22), lit=False)
    # beak
    if P.get("hook"):
        F.poly([(hx + .1, hy + .06), (hx + .24, hy + .02), (hx + .2, hy - .1), (hx + .1, hy - .06)], beak, (0, .3, .9))
    else:
        F.poly([(hx + .11, hy + .045), (hx + .27, hy - .01), (hx + .11, hy - .06)], beak, (0, .3, .9))
    F.dot(hx + .05, hy + .04, .028, EYE)
    if F.s * .028 > 1.5 * F.px:
        F.dot(hx + .058, hy + .05, .01, (255, 255, 255))
    if flying:
        pts = wing_pts(inst)
        F.poly(pts, wing, (0, .4, .9))
        if P.get("tips"):
            F.poly([pts[2], pts[3], pts[4], (pts[3][0] - .02, pts[3][1] - .12)], (30, 28, 30), (0, .4, .9))
    else:
        # folded wing over the side
        F.ell(-.06, bodyy + .03, .22, .12, wing, rot=-.25)
        if P.get("tips"):
            F.ell(-.25, bodyy - .02, .1, .05, (30, 28, 30), rot=-.4)
        lc = P.get("legs", (190, 130, 70))
        for du in (-.03, .07):
            F.cap(du, bodyy - .17, du + .01, .03, .016, lc, lit=False)
            F.cap(du + .01, .02, du + .08, .02, .012, lc, lit=False)


# ---------------------------------------------------------------- trees
AUTUMN = [(220, 120, 35), (200, 62, 32), (232, 178, 48)]


def canopy_color(ctx, inst, default):
    if inst.color:
        return rgb(inst.color, default)
    return default


def draw_tree(cv, ctx, inst):
    """Broadleaf trees by word: oak/maple (default), birch, willow, cherry blossom / sakura, apple."""
    L, rng = ctx.L, inst.rng
    F = Frame(cv, ctx, inst)
    F.f = 1                                   # trees never mirror; the light alone decides the lit side
    w = word_of(inst)
    kind = pick(w, [(("birch",), "birch"), (("willow",), "willow"), (("cherry", "sakura", "blossom"), "cherry"),
                    (("apple",), "apple")], "oak")
    autumn = ctx.season == "autumn" and not inst.color
    leaf = {"oak": (62, 132, 52), "apple": (66, 138, 52), "birch": (120, 168, 62), "willow": (112, 160, 70),
            "cherry": (246, 178, 200)}[kind]
    if kind == "cherry" and autumn:
        autumn = False                        # rule: blossom stays pink; "autumn" only browns the grass
    leaf = canopy_color(ctx, inst, leaf)
    leaf = hazed(ctx, inst, leaf, .9)
    trunk = hazed(ctx, inst, {"birch": (236, 232, 222), "cherry": (88, 60, 56)}.get(kind, (104, 70, 44)), .9)
    seed = inst.k * 7 + 3
    snow = ctx.place == "snow"
    _at = getattr(inst, "attrs", None) or {}
    # night wave (language): "a gnarled oak" = crooked thick trunk + lumpy broken canopy; "a tree without leaves" /
    # "a dead / withered tree" = bare branches (attrs from pydraw/language.py; PYDRAW_LANG_OFF=tree turns this off)
    from ..language import on as _lang_on
    gnarled = "twisted" in _at.get("cond", ()) and _lang_on("tree")
    bare = ("leaves" in _at.get("absent", ()) or "branches" not in _at.get("absent", ()) and ("withered" in _at.get("cond", ()) or "bare" in _at.get("cond", ()))) \
        and _lang_on("tree")
    if gnarled or bare:
        _crooked_tree(F, rng, inst, trunk, gnarled, bare, leaf, seed)
        if bare:
            return
        gnarled_canopy = True
    else:
        gnarled_canopy = False

    def leafpat(px, py, b):
        u, v = F.uv(px, py)
        if autumn:
            t = fbm(u * 14, v * 14, seed + 4)
            b = AUTUMN[0] if t < .42 else AUTUMN[1] if t < .55 else AUTUMN[2]
            b = hazed(ctx, inst, b, .9)
        # rule: foliage is clumpy: low-frequency light/dark leaf clusters, never flat
        n = fbm(u * 13, v * 13, seed)
        b = scale(b, .8 + .38 * n)
        if kind == "cherry":
            m = noise(u * 70, v * 70, seed + 1)
            if m > .8:
                b = mix(b, (255, 238, 244), .7)
            elif m < .14:
                b = scale(b, .82)
        return b

    def barkpat(px, py, b):
        u, v = F.uv(px, py)
        if kind == "birch":
            # rule: birch bark = white with short black horizontal dashes
            per = max(2.2 * F.px / F.s, .04)
            k = math.floor(v / per)
            if noise(k * 1.7, 0, seed) > .55 and (v / per) % 1 < .38 and noise(k * 2.3, u * 30, seed + 2) > .35:
                return (40, 36, 36)
            return b
        return scale(b, .88 + .2 * fbm(u * 40, v * 6, seed + 6))
    # wave 19 (nature, nt_clump): an oak / apple crown as 3-7 clumps with sky holes and three values (nature.py)
    from .. import nature as _nat
    if kind in ("oak", "apple") and not gnarled_canopy and _nat.on("nt_clump"):
        pal = [hazed(ctx, inst, c, .9) for c in (AUTUMN[0], AUTUMN[1], AUTUMN[0], AUTUMN[2])] if autumn else None
        fruit = _at.get("fruit")
        fc = (tuple(fruit) if fruit else (215, 35, 35)) if (kind == "apple" or fruit) else None
        if _nat.clump_crown(cv, ctx, inst, F, rng, leaf, trunk, barkpat, autumn=autumn, snow=snow, palette=pal, fruit=fc):
            return
    # --- trunk + branches
    if gnarled_canopy:
        pass   # trunk and limbs already drawn by _crooked_tree
    elif kind == "birch":
        F.taper([(0, 0), (.005, .3), (-.01, .6), (0, .8)], .042, .026, trunk, barkpat)
        F.taper([(.0, .02), (.06, .3), (.1, .55)], .026, .016, trunk, barkpat)       # rule: birches grow in clumps
    elif kind == "willow":
        F.taper([(0, 0), (.0, .25), (.02, .5)], .065, .05, trunk, barkpat)
        F.cap(.01, .4, .12, .58, .025, trunk, barkpat)
        F.cap(.01, .4, -.12, .6, .025, trunk, barkpat)
    elif kind == "cherry":
        # rule: cherry trees spread low and wide from a short dark trunk
        F.taper([(0, 0), (.0, .22), (.02, .4)], .055, .04, trunk, barkpat)
        F.taper([(.01, .35), (.14, .5), (.24, .58)], .03, .016, trunk, barkpat)
        F.taper([(.0, .35), (-.14, .5), (-.24, .56)], .03, .016, trunk, barkpat)
    else:
        F.taper([(0, 0), (.0, .25), (.01, .5)], .058, .042, trunk, barkpat)
        F.cap(.01, .42, .12, .6, .025, trunk, barkpat)
        F.cap(.0, .45, -.12, .62, .022, trunk, barkpat)
    # --- canopy lobes ("e", u, v, ru, rv) in units of the tree height
    j = lambda a: a * (1 + rng.uniform(-.12, .12))
    def crown(cu, cv_, R, Rv, n, rk):
        # rule: a canopy = one big mass ringed by smaller lobes, so the outline is lumpy like real foliage
        out = [("e", cu, cv_, R, Rv)]
        for i in range(n):
            a = i * 2 * math.pi / n + rng.uniform(-.2, .2) + inst.k
            rr = R * rk * rng.uniform(.85, 1.15)
            out.append(("e", cu + math.cos(a) * R * .82, cv_ + math.sin(a) * Rv * .8, rr, rr * Rv / R * 1.05))
        return out
    if kind == "birch":
        lobes = crown(.0, .68, .19, .24, 8, .38)
    elif kind == "willow":
        lobes = [("e", 0, .68, .33, .22), ("e", -.14, .8, .16, .13), ("e", .14, .8, .16, .13), ("e", 0, .86, .18, .12)]
        # rule: willow fronds hang as a curtain almost to the ground, scalloped at the bottom
        n = 9
        for i in range(n):
            u = -.33 + .66 * i / (n - 1)
            bot = .14 + .1 * abs(math.sin(i * 1.7 + inst.k)) + .12 * (abs(u) / .33) ** 2
            lobes.append(("c", u * .95, .64, u * 1.04, bot, .045))
    elif kind == "cherry":
        lobes = crown(0, .68, .27, .2, 10, .36)
    else:
        lobes = crown(0, .64, .25, .25, 10, .38)
    if gnarled_canopy:
        # rule: an old gnarled tree's crown is broken into separate clumps on the ends of its limbs
        lobes = [("e", u_, v_, r_, r_ * .8) for u_, v_, r_ in ((-.2, .66, .13), (.17, .72, .14), (-.02, .84, .12),
                                                              (.26, .58, .09), (-.3, .56, .08))]
    lobes = [(p[0], j(p[1]) if p[0] == "e" else p[1], p[2], j(p[3]), j(p[4]), *p[5:]) if p[0] == "e" else p
             for p in lobes]
    # rule: clamp the canopy inside the box width
    half = inst.w / inst.h / 2 * .98
    lobes = [(p[0], max(-half + p[3], min(half - p[3], p[1])), *p[2:]) if p[0] == "e" else p for p in lobes]
    F.blob(lobes, leaf, leafpat)
    if kind == "willow":
        strand = scale(leaf, .78)
        for i in range(14):
            u = -.3 + .6 * i / 13
            F.cap(u, .6, u * 1.03, .25 + .08 * abs(math.sin(i * 2.1)), .006, strand, lit=False, alpha=.7)
    fruit = _at.get("fruit")   # night wave (language): "a plum / lemon / pear tree" carries that fruit
    if kind == "apple" or fruit:
        # rule: apple tree = round canopy dotted with red apples (a couple fallen on the grass)
        fc = tuple(fruit) if fruit else (215, 35, 35)
        for i in range(9):
            a, r = rng.uniform(0, 2 * math.pi), math.sqrt(rng.random())
            F.dot(math.cos(a) * r * .25, .7 + math.sin(a) * r * .17, .022, fc)
        F.dot(.14, .015, .02, scale(fc, .92))
        F.dot(-.1, .012, .02, scale(fc, .92))
    if kind == "cherry" and not snow:
        for i in range(10):     # falling petals
            F.ell(rng.uniform(-.35, .35), rng.uniform(.02, .5), .012, .008, mix(leaf, WHITE, .3), lit=False)
    if snow:   # rule: snow settles on the upper faces of the canopy lobes
        for p in lobes:
            if p[0] == "e" and p[2] > .76:
                F.ell(p[1], p[2] + p[4] * .62, p[3] * .7, p[4] * .32, (242, 246, 252), lit=False, alpha=.92)


def _crooked_tree(F, rng, inst, trunk, gnarled, bare, leaf, seed):
    """crooked trunk with knots and bent limbs (gnarled), or a full bare branch skeleton (no leaves)"""
    import math as _m
    w0 = .085 if gnarled else .06
    sway = (1 if inst.k % 2 else -1)
    pts = [(0, 0), (.04 * sway, .12), (-.035 * sway, .26), (.03 * sway, .4), (-.01 * sway, .52)] if gnarled else \
          [(0, 0), (.005, .2), (-.01, .4), (0, .5)]
    F.taper(pts, w0, w0 * .6, trunk)
    F.ell(0, .02, w0 * 1.5, .025, trunk)                           # flared roots
    if gnarled:
        for v_ in (.18, .34):                                      # knots
            F.ell(.02 * sway, v_, .022, .028, scale(trunk, .65), lit=False)

    def limb(u, v, ang, ln, r, depth):
        # rule: each limb bends a little and forks in two, thinner each time
        pts_ = [(u, v)]
        for _ in range(3):
            ang += rng.uniform(-.35, .35) if gnarled else rng.uniform(-.15, .15)
            u, v = u + _m.cos(ang) * ln / 3, v + _m.sin(ang) * ln / 3
            pts_.append((u, v))
        F.taper(pts_, r, r * .7, trunk)
        if depth > 0:
            for d_ in (-1, 1):
                limb(u, v, ang + d_ * rng.uniform(.35, .7), ln * .68, r * .62, depth - 1)
    top = pts[-1]
    depth = 3 if bare else 1
    for ang, ln in ((1.15, .24), (1.95, .24), (1.55, .3)) if bare else ((.75, .22), (2.4, .2)):
        limb(top[0], top[1], ang, ln, w0 * .55, depth)


def draw_pine(cv, ctx, inst):
    """Conifer: stacked drooping tiers, light/shade split down the middle; christmas trees get a star and lights."""
    L, h, x, y, rng = ctx.L, inst.h, inst.x, inst.y, inst.rng
    xmas = "christmas" in word_of(inst)
    trunk = hazed(ctx, inst, (92, 60, 40), .9)
    lit_capsule(cv, L, x, y, x, y - h * .2, h * .045, trunk)
    green = hazed(ctx, inst, rgb(inst.color, (38, 104, 58)), .9)
    sun_r = L.d[0] > 0
    lite, shade = L.flat(green, .95), L.flat(green, .38)
    tiers = 4
    snow = ctx.place == "snow" or (ctx.season == "winter")
    from .. import nature as _nat   # wave 19 (nature, nt_pine): uneven drooping tiers with a spire (nature.py)
    if not xmas and _nat.on("nt_pine"):
        from ..atmos import snowy as _snowy
        _nat.pine(cv, ctx, inst, green, trunk, snow=snow or bool(getattr(ctx, "scene", None) and _snowy(ctx.scene)))
        return
    tier_geo = []
    for k in range(tiers):
        bot = y - h * (.14 + .62 * k / tiers)
        top = y - h * (.42 + .58 * (k + 1) / tiers) + h * .02 if k < tiers - 1 else y - h
        half = h * .3 * (1 - k / (tiers + .6))
        tier_geo.append((bot, top, half))
        # rule: the bottom edge of each tier droops in 2-3 points (branch tips), not a straight line
        n = 3 if half > h * .15 else 2
        edge = []
        for i in range(n * 2 + 1):
            t = i / (n * 2)
            ex = x - half + 2 * half * t
            ey = bot + (h * .035 if i % 2 == 0 else -h * .0) - abs(t - .5) * h * .04
            edge.append((ex, ey))
        cv.poly([(x, top)] + [p for p in edge if p[0] <= x + .01] + [(x, bot + h * .03)], shade if sun_r else lite)
        cv.poly([(x, top), (x, bot + h * .03)] + [p for p in edge if p[0] >= x - .01], lite if sun_r else shade)
        if snow:
            # rule: snow lies on each tier as a white shelf peeking out just below the tier above (drawn before
            # that tier covers its top), and as a cap on the top tier
            if k < tiers - 1:
                yn = y - h * (.14 + .62 * (k + 1) / tiers) + h * .03
                wd = half * (yn - top) / (bot - top) * .92
                pts = [(x - wd, yn)]
                m = 4
                for i in range(m + 1):
                    t = i / m
                    pts.append((x - wd + 2 * wd * t, yn + h * (.035 if i % 2 else .018)))
                pts += [(x + wd, yn), (x + wd * .6, yn - h * .05), (x - wd * .6, yn - h * .05)]
                cv.poly(pts, (240, 244, 252), alpha=.95)
            else:
                sy = top + (bot - top) * .38
                sx = half * .38
                cv.poly([(x, top), (x + sx, sy), (x + sx * .4, sy - h * .012), (x, sy + h * .012), (x - sx * .4, sy - h * .012),
                         (x - sx, sy)], (240, 244, 252), alpha=.95)
    if xmas:
        night = ctx.time in ("night", "sunset")
        cols = [(230, 40, 40), (250, 200, 50), (60, 120, 230), (240, 240, 245), (230, 80, 200)]
        for i in range(14):
            k = i % tiers
            bot, top, half = tier_geo[k]
            t = rng.uniform(.35, .95)
            yy = top + (bot - top) * t
            xx = x + rng.uniform(-1, 1) * half * t * .8
            c = cols[i % len(cols)]
            if night:   # rule: christmas lights glow at night
                cv.ellipse(xx, yy, h * .03, h * .03, c, alpha=.3)
            r = max(h * .016, .6 * getattr(cv, "unit", 1))
            cv.ellipse(xx, yy, r, r, c)
        sx_, sy_ = x, y - h * .99
        r = h * .06
        star = []
        for i in range(10):
            a = -math.pi / 2 + i * math.pi / 5
            rr = r if i % 2 == 0 else r * .45
            star.append((sx_ + math.cos(a) * rr, sy_ + math.sin(a) * rr))
        if night:
            cv.ellipse(sx_, sy_, r * 2, r * 2, (255, 230, 120), alpha=.3)
        cv.poly(star, (255, 215, 60))


# ---------------------------------------------------------------- house
SNOW = (242, 246, 252)


def para(o, a, b):
    """Map a screen point to (s, t) coordinates in the parallelogram o + s*a + t*b (for perspective patterns)."""
    det = a[0] * b[1] - a[1] * b[0] or 1e-9

    def f(px, py):
        dx, dy = px - o[0], py - o[1]
        return (dx * b[1] - dy * b[0]) / det, (a[0] * dy - a[1] * dx) / det
    return f


def window(cv, L, quad, glow, frame=(245, 242, 235), cross=True, unit=1.0):
    """quad = 4 corners (bl, br, tr, tl). White frame, glass, mullion cross; glows warm at night."""
    bl, br, tr, tl = quad
    cv.poly(quad, frame)
    k = .2
    lerp = lambda p, q, t: (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)
    cxy = [(bl[0] + br[0] + tr[0] + tl[0]) / 4, (bl[1] + br[1] + tr[1] + tl[1]) / 4]
    inner = [lerp(p, cxy, k) for p in quad]
    if glow:
        glass = (255, 208, 112)
    else:
        top, bot = inner[3][1], inner[0][1]
        glass = lambda px, py: mix((178, 214, 240), (70, 105, 140), (py - top) / max(1e-6, bot - top) * .9)
    cv.poly(inner, glass)
    if cross:
        w = max(.5 * unit, abs(br[0] - bl[0]) * .05)
        m1, m2 = lerp(inner[0], inner[1], .5), lerp(inner[3], inner[2], .5)
        cv.capsule(m1[0], m1[1], m2[0], m2[1], w, frame)
        m3, m4 = lerp(inner[0], inner[3], .5), lerp(inner[1], inner[2], .5)
        cv.capsule(m3[0], m3[1], m4[0], m4[1], w, frame)


HOUSE_KIND = [(("cottage",), "cottage"), (("cabin",), "cabin"), (("mansion",), "mansion"), (("hut",), "hut")]


def draw_house(cv, ctx, inst):
    kind = pick(word_of(inst), HOUSE_KIND, "house")
    if kind == "mansion":
        return draw_mansion(cv, ctx, inst)
    if kind == "hut":
        return draw_hut(cv, ctx, inst)
    L, h, x, y = ctx.L, inst.h, inst.x, inst.y
    u = getattr(cv, "unit", 1.0)
    hz = lambda c: hazed(ctx, inst, c, .7)
    snow = ctx.place == "snow"
    glow = ctx.time in ("night", "sunset")
    seed = inst.k * 5 + 1
    if kind == "cabin":
        wall = hz(rgb(inst.color, (150, 96, 56)))
        roof = hz((78, 92, 70))
    elif kind == "cottage":
        wall = hz(rgb(inst.color, (222, 214, 196)))
        roof = hz((204, 168, 96))             # rule: a cottage has a thick thatched straw roof
    else:
        wall = hz(rgb(inst.color, (232, 210, 172)))
        roof = hz((168, 62, 46))
    sc = .9 if kind == "cottage" else 1.0
    hh = h * sc
    fw, sw, wh, rh = hh * .58, hh * .46, hh * .5, hh * .42
    if kind == "cabin":
        rh = hh * .36
    dy = sw * .22
    side_right = L.d[0] >= 0    # rule: show the side of the house that faces the sun
    sgn = 1 if side_right else -1
    total = fw + sw
    x1 = x - sgn * total / 2 + sgn * fw     # edge shared by front and side walls
    x0 = x1 - sgn * fw                      # outer edge of the front (gable) wall
    xs = x1 + sgn * sw
    xm = (x0 + x1) / 2
    apex = y - wh - rh

    # --- wall patterns
    def front_pat(px, py, b):
        return wall_texture(px, py, b, (py - y) / hh, (px - x0) * sgn / hh)

    side_map = para((x1, y), (xs - x1, -dy), (0, -wh))

    def side_pat(px, py, b):
        s_, t_ = side_map(px, py)
        return wall_texture(px, py, b, -t_ * wh / hh, s_ * sw / hh)

    def wall_texture(px, py, b, vy, sx):
        if kind == "cabin":
            # rule: log walls = stacked round logs, each lit on top and shadowed below
            per = max(2.4 * u / hh, .07)
            t = (-vy / per) % 1.0
            return scale(b, .72 + .45 * math.sin(t * math.pi) * (.9 + .2 * noise(sx * 40, -vy / per, seed)))
        if kind == "cottage":
            # rule: cottage walls are rough fieldstone: jittered cells with dark mortar
            cell = max(2.6 * u / hh, .06)
            gx, gy = sx / cell + (.5 if int(-vy / cell) % 2 else 0), -vy / cell * 1.4
            fx, fy = gx % 1, gy % 1
            if fx < .14 or fy < .18:
                return scale(b, .62)
            return scale(b, .86 + .24 * noise(math.floor(gx), math.floor(gy), seed))
        # clapboard siding lines
        per = max(2.0 * u / hh, .045)
        return scale(b, .9) if (-vy / per) % 1.0 < .25 else b
    front_lit, side_lit = .58, .95
    # side wall
    cv.poly([(x1, y), (xs, y - dy), (xs, y - dy - wh), (x1, y - wh)], lambda px, py: L.flat(side_pat(px, py, wall), side_lit))
    # front wall + gable
    cv.poly([(x0, y), (x1, y), (x1, y - wh), (xm, apex), (x0, y - wh)], lambda px, py: L.flat(front_pat(px, py, wall), front_lit))
    if kind == "cabin":
        # log ends stacked at the front corners
        per = max(2.4 * u, .07 * hh)
        for cx_ in (x0, x1):
            yy = y - per / 2
            while yy > y - wh:
                cv.ellipse(cx_, yy, per * .55, per * .5, L.flat(scale(wall, 1.15), .8))
                cv.ellipse(cx_, yy, per * .25, per * .22, L.flat(scale(wall, .7), .8))
                yy -= per
    # foundation strip
    cv.poly([(x0, y), (x1, y), (x1, y - hh * .04), (x0, y - hh * .04)], L.flat(hz((120, 112, 108)), front_lit))
    cv.poly([(x1, y), (xs, y - dy), (xs, y - dy - hh * .04), (x1, y - hh * .04)], L.flat(hz((120, 112, 108)), side_lit))
    # --- roof plane over the side wall (with shingle rows)
    e = hh * (.07 if kind == "cottage" else .04)
    r0 = (x1 + sgn * e * .3, y - wh + e)
    r_eave = (xs + sgn * e, y - dy - wh + e)
    ridge0 = (xm - sgn * e * .4, apex - e * .3)
    ridge1 = (xm + sgn * sw + sgn * e * .6, apex - dy - e * .3)
    roof_map = para(r0, (r_eave[0] - r0[0], r_eave[1] - r0[1]), (ridge0[0] - r0[0], ridge0[1] - r0[1]))

    def roof_pat(px, py):
        s_, t_ = roof_map(px, py)
        b = roof
        if snow and t_ > .25:
            b = SNOW
        elif kind == "cottage":
            # rule: thatch = fine vertical straw streaks with layered bands
            b = scale(b, .82 + .3 * noise(s_ * 60, t_ * 3, seed) - (.12 if (t_ * 4) % 1 < .12 else 0))
        else:
            n = 5 if kind != "cabin" else 7
            row = math.floor(t_ * n)
            fs = (s_ * 7 + (.5 if row % 2 else 0)) % 1
            if (t_ * n) % 1 < .2 or (fs < .1 and kind != "cabin"):
                b = scale(b, .7)
        return L.flat(b, .8)
    cv.poly([ridge0, ridge1, r_eave, r0], roof_pat)
    # eave edge (darker band showing roof thickness)
    th = hh * (.05 if kind == "cottage" else .025)
    cv.poly([r0, r_eave, (r_eave[0], r_eave[1] + th), (r0[0], r0[1] + th)], L.flat(scale(roof if not snow else SNOW, .62), .7))
    if snow:   # rule: icicles hang from a snowy eave
        for i in range(1, 8):
            t = i / 8
            ix, iy = r0[0] + (r_eave[0] - r0[0]) * t, r0[1] + (r_eave[1] - r0[1]) * t + th
            ln = hh * (.03 + .03 * noise(i * 1.7, 0, seed))
            cv.poly([(ix - hh * .008, iy), (ix + hh * .008, iy), (ix, iy + ln)], (225, 238, 250))
    # gable trim (bargeboards)
    trim = roof if kind in ("cottage", "cabin") else (240, 236, 228)
    if snow:
        trim = SNOW
    tw = hh * (.035 if kind == "cottage" else .018)
    cv.capsule(x0 - sgn * e * .6, y - wh + e * .6, ridge0[0], ridge0[1], tw, L.flat(scale(trim, .85), .6))
    cv.capsule(ridge0[0], ridge0[1], r0[0], r0[1], tw, L.flat(scale(trim, .85), .6))
    # --- chimney (+ smoke when cold or at night, rule)
    cx = xm + sgn * sw * .62
    cy = apex - dy * .62 + rh * .36
    ch = hz((150, 150, 150)) if kind in ("cabin", "cottage") else hz((150, 78, 60))
    cw = hh * .035
    cv.poly([(cx - cw, cy), (cx + cw, cy), (cx + cw, cy - hh * .17), (cx - cw, cy - hh * .17)], L.flat(ch, .75))
    cv.poly([(cx - cw * 1.3, cy - hh * .17), (cx + cw * 1.3, cy - hh * .17), (cx + cw * 1.3, cy - hh * .2),
             (cx - cw * 1.3, cy - hh * .2)], L.flat(scale(ch, .8), .75))
    if snow:
        cv.ellipse(cx, cy - hh * .205, cw * 1.3, hh * .012, SNOW)
    if snow or ctx.time == "night" or kind == "cabin":
        for k in range(5):
            cv.ellipse(cx + k * hh * .03 * sgn, cy - hh * .26 - k * hh * .06, hh * (.03 + k * .008), hh * (.025 + k * .006),
                       (215, 215, 220), alpha=.4)
    # --- door, windows; rule: windows glow warm at night/sunset
    dw = fw * .22
    dtop = y - wh * (.62 if kind != "cabin" else .66)
    door_c = hz((112, 66, 40) if kind != "cottage" else (60, 100, 80))
    cv.poly([(xm - dw / 2 - hh * .012, y), (xm + dw / 2 + hh * .012, y), (xm + dw / 2 + hh * .012, dtop - hh * .012),
             (xm - dw / 2 - hh * .012, dtop - hh * .012)], L.flat(scale(trim if kind == "house" else door_c, .9), .6))
    cv.poly([(xm - dw / 2, y), (xm + dw / 2, y), (xm + dw / 2, dtop), (xm - dw / 2, dtop)], L.flat(door_c, .6))
    if kind == "cottage":
        cv.ellipse(xm, dtop, dw / 2, dw * .4, L.flat(door_c, .6))    # rule: cottage doors are round-topped
    cv.ellipse(xm + sgn * dw * .28, y - wh * .3, max(.6 * u, hh * .012), max(.6 * u, hh * .012), (230, 200, 90))
    lo = min(x0, x1)
    for k in (.17, .83):
        wx = lo + fw * k
        if abs(wx - xm) > dw * .9:
            q = [(wx - fw * .1, y - wh * .42), (wx + fw * .1, y - wh * .42), (wx + fw * .1, y - wh * .78), (wx - fw * .1, y - wh * .78)]
            window(cv, L, q, glow, unit=u, frame=(245, 242, 235) if kind == "house" else hz((90, 60, 40)))
    # attic window in the gable
    if kind == "house":
        ay = y - wh - rh * .38
        cv.ellipse(xm, ay, fw * .075, fw * .075, (245, 242, 235))
        cv.ellipse(xm, ay, fw * .05, fw * .05, (255, 208, 112) if glow else (110, 150, 185))
    for k in (.28, .72):
        a = x1 + sgn * sw * (k - .13)
        b = x1 + sgn * sw * (k + .13)
        da, db = dy * (k - .13), dy * (k + .13)
        q = [(a, y - da - wh * .4), (b, y - db - wh * .4), (b, y - db - wh * .78), (a, y - da - wh * .78)]
        window(cv, L, q, glow, unit=u, frame=(245, 242, 235) if kind == "house" else hz((90, 60, 40)))
        if glow:
            cv.ellipse((a + b) / 2, y - (da + db) / 2 - wh * .6, sw * .25, wh * .3, (255, 200, 110), alpha=.12)
    if kind == "cottage" and not snow:
        # rule: a cottage gets a strip of flowers along the front wall
        for i in range(9):
            fx = x0 + sgn * fw * (.06 + .1 * i)
            if abs(fx - xm) < dw * .7:
                continue
            c = [(230, 70, 90), (250, 200, 60), (200, 120, 220)][i % 3]
            cv.ellipse(fx, y - hh * .035, hh * .028, hh * .025, L.flat((70, 130, 60), .7))
            cv.ellipse(fx, y - hh * .05, max(.6 * u, hh * .012), max(.6 * u, hh * .012), c)
    if snow:
        cv.ellipse(x0 + (xs - x0) * .5, y + hh * .005, total * .55, hh * .03, SNOW, alpha=.9)


def draw_mansion(cv, ctx, inst):
    """Wide symmetric facade: two-storey wings, a pedimented portico on white columns, hip roof, twin chimneys."""
    L, h, x, y = ctx.L, inst.h, inst.x, inst.y
    u = getattr(cv, "unit", 1.0)
    hz = lambda c: hazed(ctx, inst, c, .7)
    wall = hz(rgb(inst.color, (236, 226, 206)))
    roof = hz((84, 96, 118)) if ctx.place != "snow" else SNOW
    white = hz((246, 244, 238))
    glow = ctx.time in ("night", "sunset")
    W = inst.w * .98
    hh = min(h, W / 1.45)                     # rule: a mansion is wider than tall
    x0, x1 = x - W / 2, x + W / 2
    top = y - hh * .56
    pw = W * .3
    # chimneys
    for s in (-1, 1):
        cx = x + s * W * .36
        cv.poly([(cx - hh * .035, top), (cx + hh * .035, top), (cx + hh * .035, y - hh * .9), (cx - hh * .035, y - hh * .9)],
                L.flat(hz((150, 78, 60)), .7))
    # hip roof
    cv.poly([(x0 - hh * .03, top), (x1 + hh * .03, top), (x1 - W * .12, y - hh * .8), (x0 + W * .12, y - hh * .8)],
            lambda px, py: L.flat(scale(roof, .78 if (py - top) / hh * 22 % 1 < .2 else 1), .8))
    for s in (-1, 1):   # dormers
        dx_ = x + s * W * .26
        cv.poly([(dx_ - hh * .05, top - hh * .02), (dx_ + hh * .05, top - hh * .02), (dx_ + hh * .05, top - hh * .12),
                 (dx_, top - hh * .17), (dx_ - hh * .05, top - hh * .12)], L.flat(white, .8))
        cv.poly([(dx_ - hh * .028, top - hh * .03), (dx_ + hh * .028, top - hh * .03), (dx_ + hh * .028, top - hh * .11),
                 (dx_ - hh * .028, top - hh * .11)], (255, 208, 112) if glow else (95, 130, 165))
    # body
    cv.poly([(x0, y), (x1, y), (x1, top), (x0, top)], L.flat(wall, .62))
    cv.poly([(x0 - hh * .03, top), (x1 + hh * .03, top), (x1 + hh * .03, top + hh * .03), (x0 - hh * .03, top + hh * .03)],
            L.flat(white, .7))                # cornice
    cv.poly([(x0, y), (x1, y), (x1, y - hh * .05), (x0, y - hh * .05)], L.flat(hz((170, 165, 160)), .6))
    # windows: two storeys on each wing (rule: perfectly mirrored, the signature of a mansion)
    for s in (-1, 1):
        for i in range(2):
            wx = x + s * (pw / 2 + (W / 2 - pw / 2) * (.3 + .42 * i))
            for wy in (y - hh * .14, y - hh * .38):
                ww, wh_ = W * .045, hh * .14
                q = [(wx - ww, wy), (wx + ww, wy), (wx + ww, wy - wh_), (wx - ww, wy - wh_)]
                cv.poly([(wx - ww * 1.9, wy), (wx - ww * 1.15, wy), (wx - ww * 1.15, wy - wh_), (wx - ww * 1.9, wy - wh_)],
                        L.flat(hz((50, 70, 60)), .7))
                cv.poly([(wx + ww * 1.15, wy), (wx + ww * 1.9, wy), (wx + ww * 1.9, wy - wh_), (wx + ww * 1.15, wy - wh_)],
                        L.flat(hz((50, 70, 60)), .7))
                window(cv, L, q, glow, frame=white, unit=u)
    # portico: projecting centre block, pediment, columns, double door
    ptop = y - hh * .62
    cv.poly([(x - pw / 2, y), (x + pw / 2, y), (x + pw / 2, ptop), (x - pw / 2, ptop)], L.flat(scale(wall, .82), .55))
    dw = pw * .3
    cv.poly([(x - dw / 2, y), (x + dw / 2, y), (x + dw / 2, y - hh * .3), (x - dw / 2, y - hh * .3)], L.flat(hz((90, 52, 36)), .6))
    cv.ellipse(x, y - hh * .3, dw / 2, hh * .06, (255, 208, 112) if glow else (120, 150, 180))
    cv.capsule(x, y, x, y - hh * .3, max(.5 * u, hh * .006), L.flat(hz((60, 34, 24)), .6))
    cv.poly([(x - pw / 2 - hh * .03, ptop), (x + pw / 2 + hh * .03, ptop), (x, ptop - hh * .16)], L.flat(white, .85))
    cv.poly([(x - pw * .32, ptop - hh * .015), (x + pw * .32, ptop - hh * .015), (x, ptop - hh * .12)], L.flat(scale(wall, .9), .7))
    for i in range(4):
        cx = x - pw / 2 + pw * (.08 + .84 * i / 3)
        cw = max(.8 * u, pw * .045)
        cv.poly([(cx - cw, y - hh * .03), (cx + cw, y - hh * .03), (cx + cw, ptop), (cx - cw, ptop)],
                lambda px, py, cx=cx, cw=cw: L.shade(white, (px - cx) / cw * .8, 0, .6))
    cv.poly([(x - pw * .6, y), (x + pw * .6, y), (x + pw * .55, y - hh * .03), (x - pw * .55, y - hh * .03)], L.flat(white, .7))
    if glow:
        cv.ellipse(x, y - hh * .25, W * .45, hh * .3, (255, 200, 110), alpha=.08)
    if ctx.place == "snow":
        cv.ellipse(x, y + hh * .005, W * .55, hh * .025, SNOW, alpha=.9)


def draw_hut(cv, ctx, inst):
    """Small round hut: mud cylinder wall under a conical thatched roof, dark doorway."""
    L, x, y = ctx.L, inst.x, inst.y
    h = inst.h * .72                          # rule: a hut is a small dwelling, drawn well below house height
    hz = lambda c: hazed(ctx, inst, c, .7)
    wall = hz(rgb(inst.color, (182, 136, 92)))
    thatch = hz((200, 164, 92)) if ctx.place != "snow" else SNOW
    rw = h * .42
    wt = y - h * .38

    def cyl(px, py, b):
        t = max(-1, min(1, (px - x) / rw))
        return L.shade(scale(b, .9 + .15 * noise(px * .3, py * .8, 3)), t, 0, math.sqrt(1 - t * t))
    cv.poly([(x - rw, y), (x + rw, y), (x + rw, wt), (x - rw, wt)], lambda px, py: cyl(px, py, wall))
    cv.ellipse(x, y, rw, rw * .18, lambda px, py: cyl(px, py, wall))
    dw = rw * .4
    cv.poly([(x - dw / 2, y + rw * .1), (x + dw / 2, y + rw * .1), (x + dw / 2, y - h * .22), (x - dw / 2, y - h * .22)],
            (45, 30, 22) if ctx.time not in ("night", "sunset") else (240, 170, 80))
    cv.ellipse(x, y - h * .22, dw / 2, dw * .4, (45, 30, 22) if ctx.time not in ("night", "sunset") else (240, 170, 80))
    # roof: overhanging cone with straw streaks radiating from the tip
    ro = rw * 1.28
    apex = (x, y - h)
    base_y = wt + h * .06

    def straw(px, py):
        t = max(-1, min(1, (px - x) / ro))
        k = .85 + .3 * noise((px - x) / max(1, (py - apex[1])) * 18, 0, 5)
        c = scale(thatch, k) if ctx.place != "snow" else thatch
        return L.shade(c, t * .8, -.4, .6)
    cv.poly([apex, (x + ro, base_y), (x + ro * .5, base_y + h * .04), (x, base_y + h * .05), (x - ro * .5, base_y + h * .04),
             (x - ro, base_y)], straw)
    cv.capsule(x, apex[1] + h * .02, x, apex[1] - h * .03, h * .02, L.flat(scale(thatch, .7), .7))


# ---------------------------------------------------------------- car
CAR_KIND = [(("sport", "race", "racecar"), "sports"), (("taxi", "cab"), "taxi"), (("jeep", "suv"), "suv"),
            (("convertible",), "convertible"), (("vintage", "classic"), "vintage")]
TYRE = (34, 34, 38)


def wheel(cv, L, cx, cy, r, rim=(185, 188, 196), white_wall=False, spokes=False, unit=1.0):
    cv.ellipse(cx, cy, r, r, TYRE)
    lit_ellipse(cv, L, cx, cy, r * .93, r * .93, (40, 40, 44))
    if white_wall:
        cv.ellipse(cx, cy, r * .72, r * .72, (236, 234, 228))
        cv.ellipse(cx, cy, r * .58, r * .58, (40, 40, 44))
    lit_ellipse(cv, L, cx, cy, r * .5, r * .5, rim)
    if spokes and r > 3 * unit:
        for i in range(6):
            a = i * math.pi / 3
            cv.capsule(cx, cy, cx + math.cos(a) * r * .5, cy + math.sin(a) * r * .5, max(.4 * unit, r * .04), scale(rim, .6))
    cv.ellipse(cx, cy, r * .16, r * .16, scale(rim, .7))


def draw_car(cv, ctx, inst):
    """Side-view car in a local frame (u forward, v up, units of inst.h). Variants by word: sports car, taxi,
    jeep/SUV, convertible, vintage car; default sedan."""
    L = ctx.L
    F = Frame(cv, ctx, inst)
    kind = pick(word_of(inst), CAR_KIND, "sedan")
    unit = getattr(cv, "unit", 1.0)
    default = {"taxi": (245, 196, 30), "vintage": (120, 32, 38), "sports": (215, 30, 30), "suv": (62, 92, 70)}.get(kind, (200, 45, 45))
    paint = rgb(inst.color, default)
    night = ctx.time == "night"
    half = inst.w / inst.h / 2 * .98
    # per-kind profile (u, v); body is a closed outline from rear-bottom, over the top, to front-bottom
    if kind == "sports":
        # rule: a sports car is low and wedge-shaped with a long hood and a rear spoiler
        wr, wu, sill = .2, .68, .12
        body = [(-half, .14), (-half, .44), (-half + .1, .48), (half - .3, .4), (half - .05, .3), (half, .22), (half - .02, .14)]
        cabin = [(-.62, .46), (-.3, .7), (.05, .7), (.42, .42)]
    elif kind == "suv":
        # rule: jeep/SUV = boxy, tall cabin, near-vertical glass, high clearance, big tyres, spare on the back
        wr, wu, sill = .24, .7, .2
        body = [(-half + .06, .2), (-half + .06, .62), (half - .3, .64), (half - .04, .6), (half, .5), (half, .2)]
        cabin = [(-half + .06, .62), (-half + .08, 1.0), (.18, 1.0), (.36, .64)]
    elif kind == "vintage":
        wr, wu, sill = .2, .72, .18
        body = [(-half + .06, .22), (-half + .04, .55), (half - .5, .58), (half - .08, .55), (half, .45), (half, .24)]
        cabin = [(-.6, .56), (-.56, 1.0), (.06, 1.0), (.12, .56)]
    else:
        wr, wu, sill = .2, .72, .16
        body = [(-half, .18), (-half, .5), (-half + .06, .58), (half - .5, .56), (half - .06, .5), (half, .4), (half, .18)]
        cabin = [(-.6, .56), (-.38, .95), (.16, .95), (.42, .56)]
    top_v = max(p[1] for p in body)

    def paint_pat(px, py, b):
        uu, vv = F.uv(px, py)
        # rule: car paint = bright top, a crisp highlight line along the shoulder, darker lower flanks
        if abs(vv - (top_v - .06)) < .012 and kind != "vintage":
            return mix(b, (255, 255, 255), .45)
        if kind == "taxi" and abs(vv - .36) < .045:
            # rule: taxi = checker band along the doors (no text)
            ck = math.floor(uu / .09) + math.floor((vv - .315) / .045)
            return (30, 28, 30) if ck % 2 else (245, 244, 238)
        return b
    def pcol(px, py):
        t = min(1, max(0, (top_v + .05 - F.uv(px, py)[1]) / (top_v + .05)))
        return L.shade(paint_pat(px, py, paint), 0, -.55 + .95 * t, .85)
    # spare tyre on the back of a jeep / vintage car
    if kind in ("suv", "vintage"):
        sx, sv = (-half + .03, .45) if kind == "suv" else (-half + .02, .42)
        X, Y = F.P(sx, sv)
        wheel(cv, L, X, Y, wr * .8 * F.s, unit=unit)
    # cabin (roof pillars in paint) - convertibles have none
    glass_day = lambda px, py: mix((205, 228, 246), (90, 122, 155), max(0, min(1, (1.0 - F.uv(px, py)[1]) / .45)))
    glass_n = lambda px, py: mix((92, 102, 132), (40, 46, 66), max(0, min(1, (1.0 - F.uv(px, py)[1]) / .45)))
    glass = glass_day if not night else glass_n
    if kind != "convertible":
        cv.poly([F.P(*p) for p in cabin], pcol)
        m = .05
        c0, c1, c2, c3 = cabin
        win = [(c0[0] + m * 1.2, c0[1]), (c1[0] + m * .7, c1[1] - m), (c2[0] - m * .5, c2[1] - m), (c3[0] - m * 1.4, c3[1])]
        cv.poly([F.P(*p) for p in win], glass)
        # pillar between front and rear windows
        mu = (c1[0] + c2[0]) / 2 - .02
        F.cap(mu, c0[1], mu + .02, c1[1] - m, .028, paint, lit=False)
        if kind == "taxi":
            # roof light box (no text); glows at night
            tl = (255, 236, 150) if night else (250, 246, 230)
            F.cap(mu - .1, c1[1] + .035, mu + .1, c1[1] + .035, .035, tl, lit=not night)
            if night:
                F.ell(mu, c1[1] + .04, .2, .1, (255, 230, 140), lit=False, alpha=.25)
        if kind == "suv":
            F.cap(c1[0] + .04, c1[1] + .03, c2[0] - .02, c2[1] + .03, .014, (40, 40, 44), lit=False)    # roof rack
    else:
        # rule: convertible = open top: raked windscreen frame, seats and headrests showing, folded hood at the back
        F.poly([(.2, .56), (.26, .56), (.08, .8), (.04, .8)], (60, 62, 66))
        cv.poly([F.P(.22, .56), F.P(.05, .78), F.P(-.02, .78), F.P(.14, .56)], glass)
        for su in (-.42, -.05):
            F.cap(su, .56, su - .04, .7, .06, (80, 56, 44))
            F.ell(su - .05, .78, .05, .04, (80, 56, 44))
        F.ell(-.72, .58, .17, .05, (50, 46, 46))
    # body
    cv.poly([F.P(*p) for p in body], pcol)
    if kind == "vintage":
        # rule: vintage cars have separate rounded fenders over the wheels and a running board
        for wx in (-wu, wu):
            F.ell(wx, .27, wr * 1.45, wr * 1.2, scale(paint, .9))
        F.cap(-wu + .2, .2, wu - .2, .2, .03, (40, 38, 40), lit=False)
        F.cap(half - .03, .28, half - .03, .5, .04, (205, 205, 210))     # upright chrome grille
        F.ell(half - .02, .6, .055, .055, (235, 235, 225))               # round headlamp on a stalk
    if kind == "sports":
        F.poly([(-half + .02, .48), (-half + .2, .48), (-half + .16, .56), (-half - .0, .58)], scale(paint, .6))   # spoiler
    # wheel arches cut out of the body
    for wx in (-wu, wu):
        F.ell(wx, wr, wr * 1.22, wr * 1.22, (24, 24, 28), lit=False)
    # door seam + handle
    if kind not in ("vintage",):
        F.cap(-.05, sill + .04, -.06, top_v - .04, .006, scale(paint, .55), lit=False)
        F.cap(-.18, top_v - .1, -.12, top_v - .1, .012, scale(paint, .55), lit=False)
    # bumpers
    if kind != "sports":
        F.cap(-half + .01, sill + .02, -half + .1, sill + .02, .03, (175, 178, 184) if kind != "suv" else (45, 45, 48))
        F.cap(half - .1, sill + .02, half - .01, sill + .02, .03, (175, 178, 184) if kind != "suv" else (45, 45, 48))
    # lights; rule: headlights on at night (beam), tail lights glow red
    fv = (top_v - .1) if kind not in ("vintage",) else .4
    if kind != "vintage":
        F.ell(half - .04, fv, .045, .035, (255, 246, 205), lit=False)
    F.cap(-half + .01, fv, -half + .01, fv + .06, .028, (225, 35, 35), lit=False)
    if night:
        hx, hy = F.P(half, fv)
        f = F.f
        cv.poly([(hx, hy), (hx + f * inst.h * 1.6, hy - inst.h * .15), (hx + f * inst.h * 1.6, inst.y + inst.h * .1)],
                (255, 240, 190), alpha=.18)
        tx, ty = F.P(-half, fv + .03)
        cv.ellipse(tx, ty, inst.h * .12, inst.h * .08, (255, 60, 50), alpha=.25)
    if ctx.place == "snow":
        # rule: parked cars in snow carry a white cap on the roof and hood
        if kind != "convertible":
            c1, c2 = cabin[1], cabin[2]
            F.cap(c1[0] + .02, c1[1] + .015, c2[0] - .02, c2[1] + .015, .03, SNOW, lit=False)
        F.cap(cabin[3][0] + .04, top_v + .01, half - .12, top_v - .02, .022, SNOW, lit=False)
    # wheels
    for wx in (-wu, wu):
        X, Y = F.P(wx, wr)
        wheel(cv, L, X, Y, wr * F.s, white_wall=kind == "vintage", spokes=kind == "vintage",
              rim=(200, 200, 206) if kind != "sports" else (60, 60, 66), unit=unit)
    if kind == "sports":
        for wx in (-wu, wu):
            X, Y = F.P(wx, wr)
            for i in range(5):
                a = i * 2 * math.pi / 5
                cv.capsule(X, Y, X + math.cos(a) * wr * F.s * .45, Y + math.sin(a) * wr * F.s * .45,
                           max(.4 * unit, wr * F.s * .07), (190, 192, 198))


# ---------------------------------------------------------------- ball
BALL_KIND = [(("soccer", "football"), "soccer"), (("basket",), "basket"), (("tennis",), "tennis"),
             (("beach",), "beach"), (("baseball",), "baseball"), (("volley",), "volley")]
_PHI = (1 + 5 ** .5) / 2
_ICO = [v for a, b in ((1, _PHI), (-1, _PHI), (1, -_PHI), (-1, -_PHI))
        for v in ((0, a, b), (a, b, 0), (b, 0, a))]
_ICO = [tuple(c / math.sqrt(1 + _PHI * _PHI) for c in v) for v in _ICO]


def draw_ball(cv, ctx, inst):
    """Sphere with a sport-specific surface pattern evaluated on the 3-D sphere (so it wraps convincingly)."""
    L, r = ctx.L, inst.h / 2
    kind = pick(word_of(inst), BALL_KIND, "ball")
    default = {"soccer": (246, 246, 244), "basket": (222, 110, 40), "tennis": (210, 232, 70), "beach": (246, 246, 244),
               "baseball": (244, 240, 230), "volley": (246, 244, 236)}.get(kind, (210, 45, 45))
    base = rgb(inst.color, default)
    cx, cy = inst.x, inst.y - r
    tilt = .35 + inst.k * .9
    ct, st = math.cos(tilt), math.sin(tilt)
    unit = getattr(cv, "unit", 1.0)
    lw = max(.08, .9 * unit / r)              # rule: seam lines stay at least ~1 px wide at any size
    dark = (28, 26, 28) if inst.color != "black" else (240, 240, 240)

    def sphere(px, py):
        u, v = (px - cx) / r, (py - cy) / r
        z = math.sqrt(max(0, 1 - u * u - v * v))
        # rotate around the view axis then tip forward, so each instance shows a different face
        a, b = u * ct - v * st, u * st + v * ct
        return a, b * .94 - z * .34, b * .34 + z * .94

    def pat(px, py, b):
        x, y, z = sphere(px, py)
        if kind == "soccer":
            # rule: soccer ball = white with black pentagons at the 12 icosahedron vertices
            best = max(x * p[0] + y * p[1] + z * p[2] for p in _ICO)
            if best > .952:
                return dark
            return b
        if kind == "basket":
            # rule: basketball = orange with black seams: two great circles plus two side curves
            if abs(x) < lw * .5 or abs(y) < lw * .5 or abs(math.hypot(y, z) - .72) < lw * .45:
                return dark
            return scale(b, .92 + .12 * noise(px * 2, py * 2, 3))
        if kind in ("tennis", "baseball"):
            # rule: the seam is two facing C-curves; tennis = white fuzz seam, baseball = red stitches
            d = abs(abs(x) - .45 - .35 * y * y)
            if d < lw * .5 and z > -.2:
                if kind == "tennis":
                    return (250, 250, 245)
                return (205, 35, 35) if inst.color not in ("red",) else (250, 250, 245)
            if kind == "baseball" and d < lw * 1.4 and ((y * 18) % 1 < .45):
                return (205, 35, 35) if inst.color not in ("red",) else (250, 250, 245)
            if kind == "tennis":
                return scale(b, .9 + .15 * noise(px * 3, py * 3, 5))
            return b
        if kind == "beach":
            # rule: beach ball = six coloured gores meeting at a white cap
            if abs(y) > .86:
                return (250, 250, 248)
            seg = int(((math.atan2(z, x) / (2 * math.pi)) % 1) * 6)
            if inst.color:
                return base if seg % 2 == 0 else (250, 250, 248)
            return [(225, 45, 45), (250, 250, 248), (40, 110, 220), (250, 210, 40), (250, 250, 248), (40, 170, 80)][seg]
        if kind == "volley":
            ax = max(range(3), key=lambda i: abs((x, y, z)[i]))
            q = ((x, y, z)[(ax + 1) % 3])
            if abs(q) % .38 < lw * .25:
                return scale(b, .7)
            tint = [(250, 205, 50), (40, 90, 200), b][ax] if not inst.color else [base, (250, 250, 248), base][ax]
            return tint if int(abs(q) / .38) % 2 == 0 else b
        # plain rubber ball: white seam band
        return (245, 245, 245) if abs(x * .8 + y * .6 - .15) < .14 else b
    lit_ellipse(cv, L, cx, cy, r, r, base, pattern=pat)
    # rule: a small specular glint on the lit side (not on fuzzy tennis balls)
    if kind != "tennis":
        cv.ellipse(cx + L.d[0] * r * .45, cy + L.d[1] * r * .45, r * .16, r * .11, (255, 255, 255), alpha=.55)


# ---------------------------------------------------------------- flower
FLOWER_PALETTE = ["red", "yellow", "pink", "purple", "white", "orange"]
FLOWER_KIND = [(("rose",), "rose"), (("tulip",), "tulip"), (("daisy", "daisies"), "daisy"), (("sunflower",), "sunflower"),
               (("lily", "lilies"), "lily"), (("daffodil", "narcissus", "jonquil"), "daffodil")]
STEM = (62, 132, 52)
LEAF = (72, 148, 56)


def draw_flower(cv, ctx, inst):
    L, h, x, y, rng = ctx.L, inst.h, inst.x, inst.y, inst.rng
    kind = pick(word_of(inst), FLOWER_KIND, "flower")
    unit = getattr(cv, "unit", 1.0)
    default = {"rose": "red", "daisy": "white", "sunflower": "yellow", "lily": "white", "daffodil": "yellow"}.get(kind)
    col = rgb(inst.color or default or rng.choice(FLOWER_PALETTE), (230, 60, 80))
    hx, hy = x + h * .04, y - h * .8
    # rule: thin stems so the bloom owns most of the pixels (keeps the prompt colour dominant)
    sw = max(.55 * unit, h * (.024 if kind != "sunflower" else .04))
    if kind == "tulip":
        hy = y - h * .78
    # stem (slight curve) + leaves
    lit_capsule(cv, L, x, y, x + h * .02, y - h * .45, sw, STEM)
    lit_capsule(cv, L, x + h * .02, y - h * .45, hx, hy, sw, STEM)
    if kind == "tulip":
        # rule: tulip leaves are long upright blades hugging the stem
        cv.poly([(x - h * .015, y), (x - h * .1, y - h * .22), (x - h * .06, y - h * .4), (x + h * .01, y - h * .08)], L.flat(LEAF, .55))
        cv.poly([(x + h * .015, y), (x + h * .09, y - h * .18), (x + h * .08, y - h * .33), (x - h * .0, y - h * .08)], L.flat(LEAF, .9))
    elif kind == "sunflower":
        for s, vy in ((1, .32), (-1, .5)):
            lit_ellipse(cv, L, x + s * h * .11, y - h * vy, h * .11, h * .065, LEAF, rot=-s * .45)
    else:
        lit_ellipse(cv, L, x + h * .1, y - h * .3, h * .1, h * .042, LEAF, rot=-.5)
        lit_ellipse(cv, L, x - h * .09, y - h * .48, h * .09, h * .04, LEAF, rot=.5)
    if kind == "rose":
        for t in (.25, .55):     # thorns
            tx, ty = x + h * .015 * t, y - h * .6 * t
            cv.poly([(tx + sw, ty), (tx + sw + h * .03, ty - h * .02), (tx + sw, ty - h * .035)], STEM)
        # rule: rose = a tight cup of overlapping petals with a spiral of darker edges, green sepals below
        R = h * .15
        cv.poly([(hx - R * .9, hy + R * .3), (hx - R * .3, hy + R * 1.05), (hx, hy + R * .5)], L.flat(LEAF, .6))
        cv.poly([(hx + R * .9, hy + R * .3), (hx + R * .3, hy + R * 1.05), (hx, hy + R * .5)], L.flat(LEAF, .9))
        lit_ellipse(cv, L, hx, hy + R * .1, R, R * .9, col)
        lit_ellipse(cv, L, hx - R * .45, hy + R * .15, R * .55, R * .7, scale(col, .92), rot=.3)
        lit_ellipse(cv, L, hx + R * .45, hy + R * .15, R * .55, R * .7, scale(col, .92), rot=-.3)
        lit_ellipse(cv, L, hx, hy - R * .3, R * .62, R * .45, col)
        lw = max(.45 * unit, R * .07)
        dk = scale(col, .55)
        for k in range(3):
            rr = R * (.55 - k * .16)
            a0 = k * 1.9
            pts = [(hx + math.cos(a0 + t * .5) * rr, hy - R * .25 + math.sin(a0 + t * .5) * rr * .6) for t in range(9)]
            for p, q in zip(pts, pts[1:]):
                cv.capsule(p[0], p[1], q[0], q[1], lw, dk)
        return
    if kind == "tulip":
        # rule: tulip = a closed upright cup of three pointed petals
        R = h * .17
        back = scale(col, .75)
        cv.poly([(hx - R, hy), (hx - R * 1.0, hy - R * 1.5), (hx - R * .2, hy - R * .9), (hx, hy - R * 1.65), (hx + R * .2, hy - R * .9),
                 (hx + R, hy - R * 1.5), (hx + R, hy)], L.flat(back, .7))
        lit_ellipse(cv, L, hx, hy - R * .1, R * 1.0, R * .9, col)
        cv.poly([(hx - R * .62, hy - R * .3), (hx, hy - R * 1.75), (hx + R * .62, hy - R * .3)],
                lambda px, py: L.shade(col, (px - hx) / R * .6, -.3, .8))
        lit_ellipse(cv, L, hx, hy - R * .25, R * .62, R * .7, col)
        return
    if kind == "lily":
        # rule: lily = six long pointed petals flaring out in a star with orange stamens
        R = h * .22
        for i in range(6):
            a = -math.pi / 2 + i * math.pi / 3 + .26
            tip = (hx + math.cos(a) * R, hy + math.sin(a) * R * .85)
            pa = (hx + math.cos(a + .55) * R * .42, hy + math.sin(a + .55) * R * .42)
            pb = (hx + math.cos(a - .55) * R * .42, hy + math.sin(a - .55) * R * .42)
            shade_k = .85 if math.sin(a) > 0 else 1.0
            cv.poly([pa, tip, pb, (hx, hy)], lambda px, py, sk=shade_k: L.shade(scale(col, sk), 0, -.2, .9))
            cv.capsule(hx, hy, hx + math.cos(a) * R * .6, hy + math.sin(a) * R * .5, max(.4 * unit, R * .05),
                       mix(col, (230, 120, 150), .5), alpha=.6)
        for i in range(5):
            a = -math.pi / 2 + (i - 2) * .35
            ex, ey = hx + math.cos(a) * R * .5, hy + math.sin(a) * R * .5
            cv.capsule(hx, hy, ex, ey, max(.4 * unit, R * .025), (200, 210, 120))
            cv.ellipse(ex, ey, max(.6 * unit, R * .07), max(.6 * unit, R * .05), (220, 110, 30))
        return
    if kind == "sunflower":
        # rule: sunflower = a big brown seed disc in a ring of many pointed yellow petals
        R = h * .24
        hx, hy = x + h * .04, y - h * .76
        for ring, k in ((1.0, .78), (.92, 1.0)):
            n = 16
            for i in range(n):
                a = i * 2 * math.pi / n + (0 if ring == 1.0 else math.pi / n)
                tip = (hx + math.cos(a) * R * ring, hy + math.sin(a) * R * ring)
                pa = (hx + math.cos(a + .26) * R * .4, hy + math.sin(a + .26) * R * .4)
                pb = (hx + math.cos(a - .26) * R * .4, hy + math.sin(a - .26) * R * .4)
                cv.poly([pa, tip, pb], L.flat(col, k))
        lit_ellipse(cv, L, hx, hy, R * .42, R * .42, (92, 56, 26),
                    pattern=lambda px, py, b: scale(b, .7 + .5 * noise(px * 1.2, py * 1.2, 7)))
        return
    if kind == "daisy":
        # rule: daisy = many thin white petals around a big yellow centre
        R = h * .2
        n = 14
        for i in range(n):
            a = i * 2 * math.pi / n
            lit_ellipse(cv, L, hx + math.cos(a) * R * .58, hy + math.sin(a) * R * .58, R * .45, max(.6 * unit, R * .13), col, rot=a)
        lit_ellipse(cv, L, hx, hy, R * .32, R * .32, (245, 190, 40) if inst.color != "yellow" else (150, 90, 30))
        return
    if kind == "daffodil":
        # rule: daffodil = six pointed pale petals around a long orange-yellow trumpet pointing sideways
        R = h * .21
        for i in range(6):
            a = i * math.pi / 3 + .3
            tip = (hx + math.cos(a) * R, hy + math.sin(a) * R)
            cv.poly([(hx + math.cos(a + .5) * R * .3, hy + math.sin(a + .5) * R * .3), tip,
                     (hx + math.cos(a - .5) * R * .3, hy + math.sin(a - .5) * R * .3)], L.flat(lighter(col, .25), .9))
        f = -1 if inst.facing == "left" else 1
        cv.poly([(hx - f * R * .1, hy - R * .22), (hx + f * R * .55, hy - R * .34), (hx + f * R * .55, hy + R * .34),
                 (hx - f * R * .1, hy + R * .22)], L.shade((245, 160, 30), 0, -.3, .8))
        cv.ellipse(hx + f * R * .55, hy, R * .14, R * .36, L.shade((235, 125, 20), f, 0, .6))
        return
    # generic flower: five round petals + centre
    R = h * .19
    for k in range(5):
        a = -math.pi / 2 + k * 2 * math.pi / 5
        lit_ellipse(cv, L, hx + math.cos(a) * R * .6, hy + math.sin(a) * R * .6, R * .48, R * .4, col, rot=a)
    lit_ellipse(cv, L, hx, hy, R * .32, R * .32, (240, 180, 40) if inst.color != "yellow" else (110, 70, 30))


# ---------------------------------------------------------------- registry
concept("dog", height=.62, aspect=1.3, row="front", setting="field", animal=True, on_top=.72,
        synonyms=["puppy", "pup", "doggy", "hound", "doggo", "terrier", "poodle", "corgi", "beagle", "husky",
                  "dachshund", "wiener dog", "sausage dog", "bulldog", "shiba inu", "shiba", "akita",
                  "labradoodle", "goldendoodle"],
        implied_colors={"labrador": "golden", "retriever": "golden", "golden retriever": "golden", "dalmatian": "white",
                        "labrador retriever": "golden"},
        plurals={"puppy": "puppies"})(draw_dog)
concept("cat", height=.36, aspect=1.35, row="front", setting="room", animal=True, on_top=.7,
        synonyms=["kitten", "kitty", "kittycat", "siamese", "siamese cat"] + (
            ["tuxedo cat", "tuxedo kitten", "calico", "calico cat", "calico kitten", "tortoiseshell cat",
             "tortoiseshell kitten", "tortie", "tortie cat"] if _night_on("qcoat") else []),
        implied_colors=dict({"tabby": "orange"}, **({
            # (wave 14 figures2, qcoat): coat words name a colour ("a ginger cat" drew a grey tabby)
            "ginger cat": "orange", "ginger kitten": "orange", "ginger tom": "orange", "ginger tabby": "orange",
            "marmalade cat": "orange", "orange tabby": "orange", "red tabby": "orange", "ginger tomcat": "orange"}
            if _night_on("qcoat") else {})), plurals={"kitty": "kitties"})(draw_cat)
concept("bird", height=.16, aspect=1.6, row="sky", setting="field", animal=True, on_top=.6, flying=True,
        synonyms=["sparrow", "robin", "seagull", "gull", "pigeon", "dove"],
        implied_colors={"parrot": "green", "bluebird": "blue", "canary": "yellow", "crow": "black", "raven": "black", "cardinal": "red"})(draw_bird)
concept("tree", height=4.5, aspect=.72, row="back", setting="field", on_top=.95, synonyms=["oak", "oak tree", "maple", "maple tree",
        "birch", "birch tree", "willow", "willow tree", "weeping willow", "cherry tree", "cherry blossom", "cherry blossom tree",
        "sakura", "sakura tree", "apple tree"])(draw_tree)
concept("pine", height=6.0, aspect=.6, row="back", setting="snow", on_top=.95,
        synonyms=["pine tree", "fir", "fir tree", "christmas tree", "spruce", "evergreen"])(draw_pine)
concept("house", height=6.5, aspect=1.05, row="back", setting="field", on_top=.98, synonyms=["home", "cottage", "cabin", "hut", "building",
        "log cabin", "mansion"])(draw_house)
concept("car", height=1.45, aspect=2.35, row="mid", setting="street", on_top=1.0, synonyms=["automobile", "sedan", "auto",
        "sports car", "race car", "racecar", "jeep", "suv", "convertible", "vintage car", "classic car"],
        implied_colors={"taxi": "yellow", "cab": "yellow"}, plurals={"taxi": "taxis"})(draw_car)
concept("ball", height=.3, aspect=1.0, row="front", setting="field", on_top=1.0,
        synonyms=["sports ball", "soccer ball", "football", "basketball", "beach ball", "beachball", "volleyball", "tennis ball", "baseball"])(draw_ball)
concept("flower", height=.45, aspect=.55, row="front", setting="field", on_top=1.0,
        synonyms=["tulip", "bloom", "blossom", "daffodil", "narcissus", "jonquil"], implied_colors={"rose": "red", "daisy": "white", "sunflower": "yellow", "lily": "white", "daffodil": "yellow"},
        plurals={"daisy": "daisies", "lily": "lilies"})(draw_flower)
