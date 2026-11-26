"""Perches: "an owl on a branch" = a horizontal limb under the animal's feet, reaching in from the frame edge
(a pixel artist never draws the branch as a stick lying on the lawn with the bird floating above it).
Knob PYDRAW_EXP perch=0 restores the old behaviour."""
from .pixelcraft import on as _on

PERCHES = {"branch", "bough", "limb", "twig", "stick", "perch", "tree branch"}


def layout_rule(insts, W, H, trace):
    """rule: an animal 'on' a thin wooden perch keeps its place; the perch becomes a limb at its feet from the
    nearer frame edge to just past it"""
    if not _on("perch"):
        return
    for it in insts:
        b = getattr(it, "bound", None)
        if it.rel != "on" or b is None or (b.concept not in PERCHES and (getattr(b, "word", "") or "").split()[-1:] != ["branch"]) \
                or not (it.info.get("animal") or it.info.get("height", 9) <= 1.5) or not hasattr(it, "x") \
                or getattr(it, "attach_kind", None):   # (night: hanging animals are placed by pydraw/attach.py)
            continue
        side = -1 if it.x <= W / 2 else 1          # limb comes in from this edge
        b.perch = True
        b.perch_r = max(2.0, H * .03)
        b.perch_y = it.y + b.perch_r * .5
        reach = it.w * .75
        b.perch_x0 = -4 if side < 0 else W + 4
        b.perch_x1 = it.x - side * reach
        b.shadow_skip = True
        # the limb's box, so depth sorting and outlines keep working
        b.x, b.y = (b.perch_x0 + b.perch_x1) / 2, b.perch_y + b.perch_r
        b.w, b.h = abs(b.perch_x1 - b.perch_x0), b.perch_r * 3
        trace.append("layout: %s perches on a %s limb reaching in from the %s edge" % (it.concept, b.concept, "left" if side < 0 else "right"))


def draw(cv, ctx, it):
    from .shading import lit_capsule
    from .kit import color_of
    L = ctx.L
    c = color_of(it) or (110, 85, 60)
    r = it.perch_r
    x0, x1, y = it.perch_x0, it.perch_x1, it.perch_y
    # slight droop toward the free end, thinner at the tip
    n = 6
    for k in range(n):
        a, bb = k / n, (k + 1) / n
        xa, xb = x0 + (x1 - x0) * a, x0 + (x1 - x0) * bb
        ya, yb = y + r * .8 * a * a, y + r * .8 * bb * bb
        lit_capsule(cv, L, xa, ya, xb, yb, r * (1 - .45 * a), c)
    # one short forked twig near the free end (leaves were tried: inside one object id the cel banding
    # merges them with the bark into a muddy olive)
    d = 1 if x1 > x0 else -1
    fx = x0 + (x1 - x0) * .7
    fy = y + r * .8 * .49
    lit_capsule(cv, L, fx, fy, fx + d * r * 3.2, fy - r * 3.0, r * .5, c)
