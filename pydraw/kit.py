"""Everything a concept module needs. Concept authors import from here only.

    from ..kit import *

    @concept("cup", height=.1, aspect=1.1, setting="table", synonyms=["mug"], default_color=(235, 235, 230))
    def draw_cup(cv, ctx, inst):
        c = color_of(inst)                     # prompt colour or default, already shaded
        lit_ellipse(cv, ctx.L, inst.x, inst.y - inst.h / 2, inst.w / 2, inst.h / 2, c)

inst: x (horizontal centre, px), y (ground contact line, px), h (height px), w (width px = h * aspect),
      facing ("left"/"right"), pose (None/"flying"/"sitting"/...), rng (random.Random), haze (0..~.5),
      color (colour word or None), concept, k (instance index), bound/rel (relation target, if any)
ctx:  L (Light: L.shade(rgb, nx, ny, nz), L.flat(rgb, facing_light 0..1), L.d light direction),
      time ("day"/"sunset"/"night"), place, season, haze_color, y0 (horizon y), sun (x, y), cv size via cv.w/cv.h
cv:   ellipse(cx,cy,rx,ry,color,rot=0,alpha=1), poly(pts,color,alpha=1), capsule(ax,ay,bx,by,r,color,alpha=1)
      color may be an (r,g,b) tuple or a function (x, y) -> (r,g,b)
"""
import math
from .registry import concept
from .shading import lit_ellipse, lit_capsule, mix, scale, clamp, fbm, noise
from .understanding import COLORS

__all__ = ["concept", "lit_ellipse", "lit_capsule", "mix", "scale", "clamp", "fbm", "noise", "math",
           "color_of", "darker", "lighter", "rot_pts", "lit_poly", "lit_box", "COLORS", "hazed"]


def color_of(inst, default=None):
    """Prompt colour (with this concept's natural-colour overrides) or the concept default, with shade + haze."""
    info = inst.info
    word = inst.color
    if word and word in info.get("natural_colors", {}):
        c = info["natural_colors"][word]
    elif word in COLORS:
        c = COLORS[word]
    else:
        c = default or info.get("default_color") or (150, 150, 150)
    s = getattr(inst, "shade", 1.0)
    if s != 1.0:
        c = clamp(tuple(v * s for v in c)) if s < 1 else mix(c, (255, 255, 255), s - 1)
    return c


def hazed(ctx, inst, c, k=1.0):
    return mix(c, ctx.haze_color, inst.haze * k)


def darker(c, k=.7):
    return (c[0] * k, c[1] * k, c[2] * k * 1.05 + 4)


def lighter(c, k=.35):
    return mix(c, (255, 250, 235), k)


def rot_pts(pts, cx, cy, ang):
    co, si = math.cos(ang), math.sin(ang)
    return [(cx + (x - cx) * co - (y - cy) * si, cy + (x - cx) * si + (y - cy) * co) for x, y in pts]


def lit_poly(cv, L, pts, base, normal=(0, 0, 1)):
    """Flat-shaded planar polygon with a surface normal (nx, ny, nz) in screen space (y down)."""
    cv.poly(pts, L.shade(base, *normal))


def lit_box(cv, L, x0, y0, x1, y1, depth, base, side=1):
    """A box seen slightly from above and from one side: front face (x0..x1, y0..y1), top face, side face.
    depth = px the box recedes; side = +1 shows the right face, -1 the left face."""
    dx, dy = depth * .7 * side, -depth * .45
    cv.poly([(x0, y0), (x1, y0), (x1 + dx, y0 + dy), (x0 + dx, y0 + dy)] if True else [], L.shade(base, 0, -1, .3))
    if side > 0:
        cv.poly([(x1, y0), (x1 + dx, y0 + dy), (x1 + dx, y1 + dy), (x1, y1)], L.shade(base, 1, 0, .4))
    else:
        cv.poly([(x0, y0), (x0 + dx, y0 + dy), (x0 + dx, y1 + dy), (x0, y1)], L.shade(base, -1, 0, .4))
    cv.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], L.shade(base, 0, 0, 1))
