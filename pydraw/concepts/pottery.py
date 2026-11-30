"""wave 16 (gesture lane): a potter's wheel, so "a potter at the wheel" has a thing to sit at and put both hands on
(it parsed as a car wheel and a cooking pot). Rule: a potter's wheel = a low round splash pan on a squat base, a flat
turning wheel head inside it and a wet clay lump (a dome, or a pot being raised) centred on the head; seen from a little
above so the pan's rim reads as an ellipse."""
from ..kit import *
from .objects2 import cyl_shade, arc_pts, chain, lw


def draw_potters_wheel(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    base = (70, 74, 80) if inst.color is None else color_of(inst)
    clay = (166, 104, 72)
    rx, ry = w * .5, w * .13
    pan_top = y - h * .55
    # squat base / legs under the pan
    side = cyl_shade(L, scale(base, .8), x, rx * .55)
    cv.poly([(x - rx * .55, pan_top + ry), (x + rx * .55, pan_top + ry), (x + rx * .45, y - ry * .3), (x - rx * .45, y - ry * .3)], side)
    cv.ellipse(x, y - ry * .3, rx * .45, ry * .45, side)
    # the splash pan: a wide shallow bowl, its inside darker
    pside = cyl_shade(L, base, x, rx)
    cv.poly([(x - rx, pan_top), (x + rx, pan_top), (x + rx * .86, pan_top + ry * 1.6), (x - rx * .86, pan_top + ry * 1.6)], pside)
    cv.ellipse(x, pan_top + ry * 1.6, rx * .86, ry * .7, pside)
    cv.ellipse(x, pan_top, rx, ry, scale(base, 1.15))
    cv.ellipse(x, pan_top + ry * .08, rx * .9, ry * .82, scale(base, .55))
    # wheel head (a flat disc a little above the pan floor) and the wet clay on it
    cv.ellipse(x, pan_top - ry * .1, rx * .55, ry * .5, (120, 118, 116))
    cv.ellipse(x, pan_top - ry * .25, rx * .5, ry * .42, (150, 148, 144))
    ch = h * .3
    pts = [(x - rx * .3, pan_top - ry * .2), (x - rx * .26, pan_top - ch * .55), (x - rx * .18, pan_top - ch),
           (x + rx * .18, pan_top - ch), (x + rx * .26, pan_top - ch * .55), (x + rx * .3, pan_top - ry * .2)]
    cv.poly(pts, lambda px, py: L.shade(clay, (px - x) / (rx * .35), -.2, .8))
    cv.ellipse(x, pan_top - ch, rx * .18, ry * .3, scale(clay, .7))
    # throwing rings: the wet spiral lines on the clay
    for t in (.3, .55, .8):
        yy = pan_top - ch * t
        hw = rx * (.29 - .1 * t)
        chain(cv, arc_pts(x, yy, hw, ry * .2, 0, math.pi, 8), lw(cv, h * .01, .4), scale(clay, .78))


concept("potter's wheel", height=.55, aspect=1.3, row="front", setting="room", default_color=None,
        synonyms=["potters wheel", "pottery wheel", "potter wheel", "throwing wheel"])(draw_potters_wheel)


def draw_grill(cv, ctx, inst):
    """rule: a barbecue grill = a black kettle bowl on three thin legs, a silver grate across its top (an ellipse seen
    from a little above), glowing coals between the bars, a wisp of smoke; so the cook has a top to put food and tongs on"""
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    body = (38, 38, 42) if inst.color is None else color_of(inst)
    rx, ry = w * .5, w * .14
    top = y - h * .88       # the grate near the box top: food set "on" the grill sits on the grate
    for dx_ in (-.38, .38, 0):
        cv.capsule(x + dx_ * rx * .6, top + ry * 1.5, x + dx_ * rx * 1.05, y - (0 if dx_ else h * .04), lw(cv, w * .03), scale(body, .9))
    cv.capsule(x - rx * .62, y - h * .1, x + rx * .62, y - h * .1, lw(cv, w * .02), scale(body, .8))
    # the kettle bowl (half ellipse below the rim)
    cv.poly(arc_pts(x, top, rx, h * .26, 0, math.pi, 16), cyl_shade(L, body, x, rx))
    cv.ellipse(x, top, rx, ry, scale(body, 1.3))
    cv.ellipse(x, top + ry * .1, rx * .92, ry * .8, (60, 22, 12))
    # coals glowing through the grate
    for k in range(9):
        cx = x + (k / 8 - .5) * rx * 1.4
        cv.ellipse(cx, top + ry * .15 * ((k % 3) - 1), rx * .09, ry * .22, (255, 120 + 15 * (k % 4), 40) if k % 2 else (200, 60, 25))
    # grate bars
    for k in range(7):
        t = (k + .5) / 7 * 2 - 1
        half = (1 - t * t) ** .5
        cv.capsule(x + t * rx * .92, top - ry * .78 * half, x + t * rx * .92, top + ry * .78 * half, lw(cv, w * .012, .4), (190, 190, 195))
    # smoke
    for k in range(3):
        cv.ellipse(x + rx * (.2 * k - .1), top - h * (.15 + .14 * k), rx * (.16 + .05 * k), h * .06, (235, 235, 235), alpha=.35 - .08 * k)


concept("grill", height=.95, aspect=.85, row="front", setting="field", default_color=None,
        synonyms=["barbecue", "barbecue grill", "bbq", "kettle grill", "charcoal grill", "barbeque"])(draw_grill)
