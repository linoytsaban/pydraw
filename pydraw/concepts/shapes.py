"""Basic geometric shapes, for abstract prompts ("a red cube on top of a blue sphere")."""
from ..kit import *


@concept("cube", height=.5, aspect=1.15, row="front", setting="studio", on_top=.82,
         synonyms=["block", "box shape", "dice", "die"], default_color=(200, 60, 60))
def draw_cube(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    c = color_of(inst)
    s = h * .78   # front face size
    d = h - s     # rule: a cube shows front, top and one side face, receding toward the light
    side = 1 if L.d[0] >= 0 else -1
    x0 = x - w / 2 + (0 if side > 0 else w - s) if False else x - s / 2 - side * d * .35
    lit_box(cv, L, x0, y - s, x0 + s, y, d / .45 * .45 / .45, c, side)
    if inst.word in ("dice", "die"):   # rule: dice get pips on the front face
        for px_, py_ in ((.5, .5), (.25, .25), (.75, .75)):
            cv.ellipse(x0 + s * px_, y - s + s * py_, s * .07, s * .07, (30, 30, 30) if sum(c) > 300 else (245, 245, 245))


@concept("sphere", height=.5, aspect=1.0, row="front", setting="studio", on_top=.98,
         synonyms=["orb", "globe shape", "marble ball", "circle"], default_color=(60, 110, 210))
def draw_sphere(cv, ctx, inst):
    L, r = ctx.L, inst.h / 2
    c = color_of(inst)
    lit_ellipse(cv, L, inst.x, inst.y - r, r, r, c)
    # rule: a sphere gets a crisp specular dot toward the light
    cv.ellipse(inst.x + L.d[0] * r * .45, inst.y - r + L.d[1] * r * .45, r * .16, r * .12, (255, 255, 255), alpha=.75)


@concept("cylinder", height=.6, aspect=.7, row="front", setting="studio", on_top=.92,
         synonyms=["tube", "pillar", "column", "can shape"], default_color=(70, 170, 110))
def draw_cylinder(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    c = color_of(inst)
    ry = w * .16
    rx = w / 2

    def body(px, py):
        u = (px - x) / rx
        u = max(-1, min(1, u))
        return L.shade(c, u, 0, (1 - u * u) ** .5)
    cv.ellipse(x, y - ry, rx, ry, body)
    cv.poly([(x - rx, y - ry), (x + rx, y - ry), (x + rx, y - h + ry), (x - rx, y - h + ry)], body)
    cv.ellipse(x, y - h + ry, rx, ry, L.shade(c, 0, -1, .3))


@concept("cone", height=.6, aspect=.75, row="front", setting="studio", on_top=1.0,
         synonyms=["traffic cone shape", "pointed cone"], default_color=(240, 140, 40))
def draw_cone(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    c = color_of(inst)
    rx, ry = w / 2, w * .14

    def body(px, py):
        u = max(-1, min(1, (px - x) / rx))
        return L.shade(c, u * .9, -.3, (1 - u * u) ** .5)
    cv.ellipse(x, y - ry, rx, ry, body)
    cv.poly([(x - rx, y - ry), (x + rx, y - ry), (x, y - h)], body)


def star_pts(cx, cy, ro, ri, n=5, rot=-math.pi / 2):
    pts = []
    for k in range(n * 2):
        r = ro if k % 2 == 0 else ri
        a = rot + k * math.pi / n
        pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
    return pts


@concept("star", height=.5, aspect=1.0, row="front", setting="studio", on_top=.9,
         synonyms=["star shape", "five pointed star"], default_color=(250, 205, 50))
def draw_star(cv, ctx, inst):
    L, r = ctx.L, inst.h / 2
    c = color_of(inst)
    cx, cy = inst.x, inst.y - r
    # rule: a star is a 5-point polygon with a lighter upper bevel
    cv.poly(star_pts(cx, cy, r, r * .45), L.shade(c, 0, 0, 1))
    cv.poly(star_pts(cx, cy - r * .06, r * .7, r * .3), L.shade(lighter(c, .3), 0, -.6, .8))


@concept("heart", height=.5, aspect=1.1, row="front", setting="studio", on_top=.9,
         synonyms=["heart shape", "love heart"], default_color=(225, 50, 80))
def draw_heart(cv, ctx, inst):
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    c = color_of(inst)
    r = w * .27
    lit_ellipse(cv, L, x - r * .85, y - h + r * 1.1, r, r, c)
    lit_ellipse(cv, L, x + r * .85, y - h + r * 1.1, r, r, c)
    cv.poly([(x - r * 1.82, y - h + r * 1.35), (x + r * 1.82, y - h + r * 1.35), (x, y)], lambda px, py: L.shade(c, (px - x) / (w / 2) * .6, .2, .8))
    cv.ellipse(x - r * 1.1, y - h + r * .8, r * .3, r * .2, (255, 255, 255), alpha=.6)


@concept("triangle", height=.5, aspect=1.1, row="front", setting="studio", on_top=1.0,
         synonyms=["prism", "triangular prism", "pyramid shape"], default_color=(140, 70, 190))
def draw_triangle(cv, ctx, inst):
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    c = color_of(inst)
    side = 1 if L.d[0] >= 0 else -1
    # rule: a triangle reads as a 3D pyramid with a lit and a shaded face
    cv.poly([(x - w / 2, y), (x + w * .1 * side, y - h), (x + w * .15 * side, y + 1)], L.shade(c, -side * .7, -.3, .6))
    cv.poly([(x + w * .15 * side, y + 1), (x + w * .1 * side, y - h), (x + w / 2, y)], L.shade(c, side * .7, -.3, .6))


@concept("planet", height=1.0, aspect=1.0, row="sky", setting="space", flying=True, on_top=.98,
         synonyms=["earth", "jupiter", "mars", "saturn", "venus", "neptune", "uranus", "mercury", "exoplanet", "world"],
         default_color=(90, 140, 210))
def draw_planet(cv, ctx, inst):
    L, r = ctx.L, inst.h / 2
    x, y = inst.x, inst.y - r
    w = inst.word
    # rule: planets by name: earth = blue with green land, mars = red, jupiter = banded tan, saturn = rings
    base = {"mars": (200, 90, 50), "jupiter": (210, 170, 130), "saturn": (225, 200, 140), "venus": (230, 200, 140),
            "neptune": (70, 110, 220), "uranus": (150, 210, 220), "mercury": (160, 150, 145)}.get(w, color_of(inst))

    def pat(px, py, b):
        if w == "jupiter" or w == "saturn":
            band = math.sin((py - y) / r * 9 + fbm(px * .05, py * .05, 3) * 2)
            return mix(b, (150, 100, 70), .35 * (band > .3))
        if w in ("earth", "world", "planet") or (w not in ("mars", "venus", "neptune", "uranus", "mercury") and not inst.color):
            return (70, 150, 80) if fbm(px * .06 * 128 / cv.h, py * .06 * 128 / cv.h, 7) > .55 else b
        return mix(b, (0, 0, 0), .2 * fbm(px * .1, py * .1, 9))
    if w == "saturn":
        cv.ellipse(x, y, r * 2.0, r * .45, (220, 200, 160), rot=-.25, alpha=.5)
    lit_ellipse(cv, L, x, y, r, r, base, pattern=pat)
    if w == "saturn":   # front half of the ring over the planet
        cv.fill(lambda px, py: ((px - x) * math.cos(.25) - (py - y) * math.sin(.25)) ** 2 / (r * 2) ** 2 + ((px - x) * math.sin(.25) + (py - y) * math.cos(.25)) ** 2 / (r * .45) ** 2 <= 1 and py > y,
                (x - 2 * r, y - r, x + 2 * r, y + r), (230, 210, 170), .7)


@concept("smiley", height=.4, aspect=1.0, row="front", setting="studio", on_top=.95,
         synonyms=["emoji", "smiley face", "smile emoji", "happy face", "emoticon"], default_color=(250, 210, 50))
def draw_smiley(cv, ctx, inst):
    L, r = ctx.L, inst.h / 2
    x, y = inst.x, inst.y - r
    c = color_of(inst)
    lit_ellipse(cv, L, x, y, r, r, c)
    for e in (-1, 1):
        cv.ellipse(x + e * r * .33, y - r * .22, r * .1, r * .17, (40, 30, 30))
    # rule: the smile is a thick arc
    for k in range(9):
        a = math.pi * (.15 + .7 * k / 8)
        cv.ellipse(x + math.cos(a) * r * .55, y + math.sin(a) * r * .5, r * .07, r * .07, (40, 30, 30))


@concept("yin yang", height=.4, aspect=1.0, row="front", setting="studio", on_top=.95,
         synonyms=["yinyang", "yin and yang", "yin yang symbol", "taijitu"], default_color=(30, 30, 35))
def draw_yinyang(cv, ctx, inst):
    r = inst.h / 2
    x, y = inst.x, inst.y - r
    dark = color_of(inst)
    light = (245, 244, 240)
    cv.ellipse(x, y, r * 1.04, r * 1.04, (25, 25, 30))
    # rule: yin-yang = half dark disc + two half-size discs + two dots
    cv.fill(lambda px, py: (px - x) ** 2 + (py - y) ** 2 <= r * r and px < x, (x - r, y - r, x + r, y + r), dark)
    cv.fill(lambda px, py: (px - x) ** 2 + (py - y) ** 2 <= r * r and px >= x, (x - r, y - r, x + r, y + r), light)
    cv.ellipse(x, y - r / 2, r / 2, r / 2, dark)
    cv.ellipse(x, y + r / 2, r / 2, r / 2, light)
    cv.ellipse(x, y - r / 2, r * .14, r * .14, light)
    cv.ellipse(x, y + r / 2, r * .14, r * .14, dark)


@concept("microphone", height=1.5, aspect=.35, row="front", setting="room", on_top=1.0,
         synonyms=["mic", "microphone stand", "mike"], default_color=(60, 60, 66))
def draw_microphone(cv, ctx, inst):
    L, h, x, y = ctx.L, inst.h, inst.x, inst.y
    c = color_of(inst)
    # rule: a microphone on a stand: tripod base, thin pole, grille ball on top
    for dx in (-.4, 0, .4):
        cv.capsule(x, y - h * .12, x + dx * inst.w, y, max(.6, h * .012), (40, 40, 45))
    lit_capsule(cv, L, x, y - h * .1, x, y - h * .78, max(.7, h * .015), (90, 90, 95))
    lit_capsule(cv, L, x, y - h * .78, x + h * .06, y - h * .86, max(.9, h * .03), c)
    lit_ellipse(cv, L, x + h * .08, y - h * .92, h * .07, h * .08, (170, 170, 175),
                pattern=lambda px, py, b: mix(b, (90, 90, 95), .5 * ((int(px) + int(py)) % 2)))


@concept("trash can", height=.8, aspect=.65, row="front", setting="street", on_top=1.0,
         synonyms=["garbage can", "trashcan", "dustbin", "bin", "trash bin", "garbage bin", "wastebasket", "rubbish bin"],
         default_color=(110, 120, 115))
def draw_trashcan(cv, ctx, inst):
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    c = color_of(inst)

    def body(px, py):
        u = max(-1, min(1, (px - x) / (w * .45)))
        rib = .9 if int((px - x + w) / (w * .12)) % 2 else 1.0
        return L.shade(scale(c, rib), u, 0, (1 - u * u) ** .5)
    # rule: ribbed tapered can + domed lid with handle
    cv.poly([(x - w * .42, y - h * .82), (x + w * .42, y - h * .82), (x + w * .36, y), (x - w * .36, y)], body)
    lit_ellipse(cv, L, x, y - h * .84, w * .5, h * .08, scale(c, 1.1))
    cv.capsule(x - w * .1, y - h * .93, x + w * .1, y - h * .93, max(.7, h * .03), scale(c, .7))


@concept("tornado", height=6, aspect=.6, row="back", setting="field", on_top=1.0,
         synonyms=["twister", "whirlwind", "cyclone"], default_color=(120, 115, 110))
def draw_tornado(cv, ctx, inst):
    h, w, x, y = inst.h, inst.w, inst.x, inst.y
    c = color_of(inst)
    # rule: a tornado is a stack of wobbling ellipses, wide at the top, narrow at the ground, with debris
    for k in range(22):
        t = k / 21
        yy = y - h * t
        rx = w * (.06 + .44 * t ** 1.6)
        xx = x + math.sin(t * 5) * w * .12 * (1 - t)
        cv.ellipse(xx, yy, rx, max(1, h * .03), mix(scale(c, .75), c, t), alpha=.85)
    for k in range(10):
        cv.ellipse(x + inst.rng.uniform(-.4, .4) * w, y - inst.rng.uniform(0, .3) * h, max(.6, w * .02), max(.6, w * .02), (80, 70, 60))
