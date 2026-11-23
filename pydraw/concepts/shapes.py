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
