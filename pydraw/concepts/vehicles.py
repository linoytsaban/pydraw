"""Vehicles and street furniture: bicycle, motorcycle, airplane, bus, train, truck, boat,
traffic light, fire hydrant, stop sign, parking meter, bench.
All side views built from lit shapes; bold silhouettes first because pixel art renders them 20-70 px tall."""
from ..kit import *

TIRE = (32, 32, 35)
HUB = (175, 178, 185)
STEEL = (120, 124, 132)
GLASS_DAY = ((205, 228, 245), (85, 115, 145))
GLASS_NIGHT = ((95, 105, 135), (40, 45, 65))
LAMP = (255, 245, 200)


def rrect(x0, y0, x1, y1, r, n=4):
    """Rounded rectangle polygon (x0<x1, y0<y1)."""
    if x0 > x1:
        x0, x1 = x1, x0
    r = max(0.0, min(r, (x1 - x0) / 2, (y1 - y0) / 2))
    pts = []
    for cx, cy, a0 in ((x1 - r, y0 + r, -math.pi / 2), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, math.pi / 2), (x0 + r, y0 + r, math.pi)):
        for i in range(n + 1):
            a = a0 + (math.pi / 2) * i / n
            pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
    return pts


def vgrad(L, base, top, bot, k=1.3):
    """Paint shaded like a vertical cylinder-ish panel: lighter on top, darker at the bottom."""
    span = max(1e-6, bot - top)
    return lambda px, py: L.shade(base, 0, -.8 + k * (py - top) / span, .6)


def glass(ctx, top, bot):
    a, b = GLASS_DAY if ctx.time == "day" else GLASS_NIGHT
    span = max(1e-6, bot - top)
    return lambda px, py: mix(a, b, min(1, max(0, (py - top) / span)))


def wheel(cv, L, cx, cy, r, hub=HUB, hub_k=.45):
    # rule: wheels = dark tyre disc + light hub; hub is big so it survives at 128 px
    cv.ellipse(cx, cy, r, r, TIRE)
    lit_ellipse(cv, L, cx, cy, r * .92, r * .92, (40, 40, 44))
    lit_ellipse(cv, L, cx, cy, r * hub_k, r * hub_k, hub)
    cv.ellipse(cx, cy, r * hub_k * .35, r * hub_k * .35, scale(hub, .6))


def ring(cv, cx, cy, r, w, color, n=18):
    """Hollow wheel ring of capsules (bicycles): the sky shows through, which is what reads as 'bike'."""
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        cv.capsule(cx + math.cos(a0) * r, cy + math.sin(a0) * r, cx + math.cos(a1) * r, cy + math.sin(a1) * r, w, color)


def beam(cv, x, y, f, ln, spread, alpha=.2):
    # rule: at night vehicle headlights throw a soft cone forward
    cv.poly([(x, y - spread * .1), (x + f * ln, y - spread), (x + f * ln, y + spread)], (255, 240, 190), alpha=alpha)
    cv.ellipse(x, y, spread * .25, spread * .25, (255, 250, 220), alpha=.5)


def night(ctx):
    return ctx.time == "night"


# ---------------------------------------------------------------- bicycle
@concept("bicycle", height=1.0, aspect=1.7, row="front", setting="street",
         synonyms=["bike", "cycle", "push bike", "road bike", "mountain bike", "racing bike", "bmx"],
         default_color=(40, 120, 200))
def draw_bicycle(cv, ctx, inst):
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    f = -1 if inst.facing == "left" else 1
    X = lambda d: x + f * d
    frame = color_of(inst)
    r = h * .34                                    # wheel radius
    tw = max(.9, h * .045)                         # tyre half-width
    fw = max(.9, h * .05)                          # frame tube half-width
    rx, fx = X(-w / 2 + r + tw), X(w / 2 - r - tw)  # rear / front axle
    wy = y - r - tw
    for cx in (rx, fx):
        ring(cv, cx, wy, r, tw, TIRE)
        cv.ellipse(cx, wy, max(.8, h * .045), max(.8, h * .045), HUB)
        # rule: faint spokes only (they vanish in pixel art, add texture in smooth)
        for k in range(4):
            a = k * math.pi / 4
            cv.capsule(cx - math.cos(a) * r, wy - math.sin(a) * r, cx + math.cos(a) * r, wy + math.sin(a) * r, max(.3, h * .006), (190, 190, 195), alpha=.5)
    # frame: classic diamond = rear triangle + main triangle, thick tubes in the prompt colour
    bb = (X(-w * .03), wy + h * .02)                     # bottom bracket
    seat_top = (X(-w * .13), y - h * .78)                # top of seat tube
    head_top = (X(w * .22), y - h * .80)                 # top of head tube
    head_bot = (X(w * .26), y - h * .55)
    tubes = [((rx, wy), bb), ((rx, wy), seat_top), (bb, seat_top), (seat_top, head_top), (bb, head_bot),
             (head_top, head_bot)]
    for (ax, ay), (bx, by) in tubes:
        lit_capsule(cv, L, ax, ay, bx, by, fw, frame)
    # fork down to the front axle
    lit_capsule(cv, L, head_bot[0], head_bot[1], fx, wy, fw * .9, frame)
    # crank + pedal
    cv.ellipse(bb[0], bb[1], fw * 2.2, fw * 2.2, (70, 70, 75))
    cv.capsule(bb[0], bb[1], bb[0] + f * h * .1, bb[1] + h * .08, fw * .6, (60, 60, 64))
    # saddle (rule: dark saddle + handlebar make the rider points readable)
    sp = (seat_top[0] - f * h * .02, seat_top[1] - h * .08)
    cv.capsule(seat_top[0], seat_top[1], sp[0], sp[1], fw * .7, STEEL)
    cv.capsule(sp[0] - f * h * .1, sp[1], sp[0] + f * h * .07, sp[1] + h * .01, max(1, h * .045), (35, 30, 30))
    hb = (head_top[0] - f * h * .03, head_top[1] - h * .1)
    cv.capsule(head_top[0], head_top[1], hb[0], hb[1], fw * .8, STEEL)
    cv.capsule(hb[0], hb[1], hb[0] + f * h * .11, hb[1] + h * .05, max(.9, h * .04), (35, 30, 30))
    if night(ctx):
        cv.ellipse(head_bot[0] + f * fw * 2, head_bot[1], max(1, h * .04), max(1, h * .04), LAMP)
        beam(cv, head_bot[0] + f * fw * 2, head_bot[1], f, h * 1.2, h * .3, .15)


# ---------------------------------------------------------------- motorcycle
@concept("motorcycle", height=1.15, aspect=1.85, row="front", setting="street",
         synonyms=["motorbike", "motor bike", "scooter", "moped", "dirt bike", "chopper", "motor cycle", "sport bike", "sportbike", "sports bike", "superbike"],
         default_color=(200, 40, 40))
def draw_motorcycle(cv, ctx, inst):
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    f = -1 if inst.facing == "left" else 1
    X = lambda d: x + f * d
    paint = color_of(inst)
    r = h * .29
    rx, fx = X(-w / 2 + r * 1.02), X(w / 2 - r * 1.02)
    wy = y - r
    # rear swingarm + exhaust behind the body
    lit_capsule(cv, L, rx, wy, X(-w * .02), y - h * .42, h * .05, (70, 70, 76))
    lit_capsule(cv, L, X(-w * .02), y - h * .26, X(-w * .44), y - h * .36, h * .05, (205, 208, 214))
    cv.ellipse(X(-w * .44), y - h * .36, h * .035, h * .05, (60, 60, 64))
    # front fork (chrome, raked)
    lit_capsule(cv, L, fx, wy, X(w * .27), y - h * .88, h * .045, (195, 198, 205))
    for cx in (rx, fx):   # rule: motorbike wheel = fat tyre, thin chrome rim, dark wire spokes, hub, brake disc
        cv.ellipse(cx, wy, r, r, TIRE)
        cv.ellipse(cx, wy, r * .76, r * .76, (200, 202, 208))
        cv.ellipse(cx, wy, r * .68, r * .68, (50, 50, 56))
        for k in range(8):
            a = k * math.pi / 8
            cv.capsule(cx - math.cos(a) * r * .66, wy - math.sin(a) * r * .66, cx + math.cos(a) * r * .66, wy + math.sin(a) * r * .66,
                       max(.35, h * .006), (150, 152, 160))
        cv.ellipse(cx, wy, r * .3, r * .3, (130, 132, 140))
        lit_ellipse(cv, L, cx, wy, r * .16, r * .16, (200, 202, 208))
    # rule: engine = V-twin cylinders with chrome cooling fins sitting in the frame between the wheels (a flat box
    # there read as a third wheel / sidecar), on a dark crankcase
    cv.poly(rrect(X(-w * .1), y - h * .4, X(w * .1), y - h * .22, h * .05), L.shade((60, 62, 68), 0, .3, .8))
    for ang, ox in ((-.45, -.03), (.45, .04)):
        bx, by = X(w * ox), y - h * .38
        tx, ty = bx + f * math.sin(ang) * h * .26, by - math.cos(ang) * h * .26
        for k in range(5):
            t = .2 + k * .17
            px, py = bx + (tx - bx) * t, by + (ty - by) * t
            cv.capsule(px - f * math.cos(ang) * h * .08, py - math.sin(ang) * h * .08 * f * f,
                       px + f * math.cos(ang) * h * .08, py + math.sin(ang) * h * .08 * f * f, max(.6, h * .018), (190, 193, 200))
        lit_capsule(cv, L, bx, by, tx, ty, h * .045, (120, 123, 130))
    # fenders in body colour over the wheels
    for cx in (rx, fx):
        pts = [(cx + math.cos(a) * r * 1.18, wy + math.sin(a) * r * 1.18) for a in [math.pi * 1.1 + i * math.pi * .55 / 8 for i in range(9)]]
        pts += [(cx + math.cos(a) * r * 1.03, wy + math.sin(a) * r * 1.03) for a in [math.pi * 1.65 - i * math.pi * .55 / 8 for i in range(9)]]
        cv.poly(pts, L.shade(paint, 0, -.6, .7))
    # rule: the colour mass = big teardrop tank + tail; the seat is dark
    tank = [(X(-w * .1), y - h * .6), (X(-w * .06), y - h * .76), (X(w * .04), y - h * .83), (X(w * .2), y - h * .82), (X(w * .29), y - h * .68), (X(w * .2), y - h * .56)]
    cv.poly(tank, vgrad(L, paint, y - h * .8, y - h * .5))
    tail = [(X(-w * .1), y - h * .55), (X(-w * .2), y - h * .7), (X(-w * .46), y - h * .74), (X(-w * .44), y - h * .62), (X(-w * .25), y - h * .52)]
    cv.poly(tail, vgrad(L, paint, y - h * .74, y - h * .52))
    seat = [(X(-w * .06), y - h * .74), (X(-w * .1), y - h * .82), (X(-w * .34), y - h * .82), (X(-w * .38), y - h * .74)]
    cv.poly(seat, L.shade((35, 32, 32), 0, -.5, .8))
    cv.capsule(X(-w * .02), y - h * .72, X(w * .22), y - h * .74, max(.6, h * .02), (255, 255, 255), alpha=.35)
    if any(k in (inst.word or "") for k in ("sport", "superbike")):
        # rule: sport bike = a full wedge fairing in body colour hiding the engine, a tinted windscreen and a raised tail
        fair = [(X(-w * .14), y - h * .25), (X(w * .16), y - h * .22), (X(w * .42), y - h * .62), (X(w * .36), y - h * .86),
                (X(w * .22), y - h * .8), (X(-w * .05), y - h * .58)]
        cv.poly(fair, vgrad(L, paint, y - h * .86, y - h * .22))
        cv.poly([(X(w * .36), y - h * .86), (X(w * .24), y - h * 1.0), (X(w * .18), y - h * .82)], (70, 80, 100))
        cv.capsule(X(-w * .06), y - h * .48, X(w * .14), y - h * .46, max(.6, h * .02), (245, 245, 240))   # livery stripe
        cv.poly([(X(-w * .25), y - h * .74), (X(-w * .48), y - h * .9), (X(-w * .46), y - h * .78)], vgrad(L, paint, y - h * .9, y - h * .74))
        hl = (X(w * .39), y - h * .7)
        cv.ellipse(hl[0], hl[1], h * .05, h * .035, LAMP)
        return
    # handlebar + headlight
    cv.capsule(X(w * .3), y - h * .85, X(w * .2), y - h * .98, h * .035, (40, 40, 44))
    hl = (X(w * .36), y - h * .78)
    lit_ellipse(cv, L, hl[0], hl[1], h * .07, h * .08, (225, 225, 220))
    cv.ellipse(hl[0] + f * h * .02, hl[1], h * .045, h * .055, LAMP)
    cv.ellipse(X(-w * .46), y - h * .7, h * .03, h * .03, (220, 40, 40))
    if night(ctx):
        beam(cv, hl[0] + f * h * .05, hl[1], f, h * 2.2, h * .55)


# ---------------------------------------------------------------- airplane
@concept("airplane", height=12.0, aspect=2.6, row="sky", setting="sky", flying=True,
         synonyms=["plane", "aeroplane", "jet", "jetliner", "airliner", "aircraft", "jumbo jet", "passenger jet", "airship plane"],
         default_color=(238, 240, 244))
def draw_airplane(cv, ctx, inst):
    L, h, w, x = ctx.L, inst.h, inst.w, inst.x
    f = -1 if inst.facing == "left" else 1
    X = lambda d: x + f * d
    flying = inst.pose == "flying"
    paint = color_of(inst)
    # rule: white planes get a blue accent stripe/tail so they don't vanish into clouds; coloured planes stay solid
    accent = (40, 80, 170) if inst.color in (None, "white", "silver", "gray", "grey") else scale(paint, .7)
    cy = inst.y - h * (.42 if flying else .35)     # fuselage centre line
    fr = h * .14                                   # fuselage radius
    nose, tail = X(w * .48), X(-w * .44)
    # far wing (behind fuselage, darker): swept up-back
    cv.poly([(X(w * .08), cy - fr * .3), (X(-w * .05), cy - fr * .3), (X(-w * .2), cy - h * .45), (X(-w * .12), cy - h * .45)],
            L.shade(scale(paint, .7), 0, -.5, .8))
    # tail fin
    cv.poly([(X(-w * .28), cy - fr * .5), (X(-w * .44), cy - fr * .6), (X(-w * .5), cy - h * .55), (X(-w * .42), cy - h * .55)],
            L.shade(accent, -f * .3, -.3, .9))
    # fuselage: long capsule + pointed tail cone + rounded nose
    def body(px, py):
        t = (py - (cy - fr)) / (2 * fr)
        return L.shade(paint, 0, -.9 + 1.7 * t, .5)
    cv.poly([(X(-w * .3), cy - fr), (tail, cy - fr * .55), (X(-w * .5), cy - fr * .5), (X(-w * .48), cy - fr * .1),
             (X(-w * .3), cy + fr)], body)
    cv.capsule(X(-w * .3), cy, X(w * .44), cy, fr, body)
    lit_ellipse(cv, L, nose - f * fr * .6, cy + fr * .05, fr * 1.05, fr * .95, paint)
    # accent cheat line under the windows
    cv.capsule(X(-w * .4), cy + fr * .2, X(w * .42), cy + fr * .2, max(.6, fr * .16), accent)
    # windows: row of dots + cockpit
    win = (50, 70, 100) if ctx.time != "night" else (255, 220, 140)
    n = 9
    for i in range(n):
        wx = X(-w * .25 + i * w * .58 / n)
        cv.ellipse(wx, cy - fr * .25, max(.6, fr * .13), max(.6, fr * .16), win)
    cv.poly([(nose - f * fr * .1, cy - fr * .3), (nose - f * fr * .7, cy - fr * .65), (nose - f * fr * .9, cy - fr * .25)], (40, 55, 80))
    # tailplane (horizontal stabiliser)
    cv.poly([(X(-w * .34), cy - fr * .2), (X(-w * .42), cy - fr * .2), (X(-w * .5), cy + fr * .9), (X(-w * .45), cy + fr * .9)],
            L.shade(scale(paint, .85), 0, .3, .9))
    # near wing: swept down-back, with an engine pod hanging below
    cv.poly([(X(w * .12), cy + fr * .4), (X(-w * .06), cy + fr * .5), (X(-w * .26), cy + h * .48), (X(-w * .16), cy + h * .48)],
            L.shade(paint, 0, .4, .9))
    ex, ey = X(w * .02), cy + h * .25
    lit_capsule(cv, L, ex - f * w * .02, ey, ex + f * w * .07, ey, fr * .45, (160, 165, 175))
    cv.ellipse(ex + f * w * .085, ey, fr * .2, fr * .4, (45, 45, 50))
    if not flying:   # rule: grounded planes put down landing gear
        for gx in (X(w * .35), X(-w * .05)):
            cv.capsule(gx, cy + fr, gx, inst.y - h * .06, max(.6, h * .02), (60, 60, 64))
            cv.ellipse(gx, inst.y - h * .06, h * .06, h * .06, TIRE)
    if night(ctx):   # rule: night planes show red/green nav lights + white strobe
        cv.ellipse(X(-w * .22), cy + h * .48, h * .04, h * .04, (255, 60, 60))
        cv.ellipse(X(-w * .5), cy - h * .55, h * .035, h * .035, (255, 255, 255))


# ---------------------------------------------------------------- bus
@concept("bus", height=3.1, aspect=2.9, row="mid", setting="street", on_top=1.0,
         synonyms=["autobus", "coach", "city bus", "double decker bus", "transit bus", "minibus", "trolleybus", "omnibus"],
         implied_colors={"school bus": "yellow", "double decker": "red", "london bus": "red"},
         plurals={"bus": "buses", "school bus": "school buses", "city bus": "city buses", "minibus": "minibuses",
                  "trolleybus": "trolleybuses", "omnibus": "omnibuses", "autobus": "autobuses",
                  "double decker bus": "double decker buses", "transit bus": "transit buses", "london bus": "london buses"},
         default_color=(225, 175, 40))
def draw_bus(cv, ctx, inst):
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    f = -1 if inst.facing == "left" else 1
    paint = color_of(inst)
    rear, front = x - f * w / 2, x + f * w / 2
    r = h * .17
    top, bot = y - h, y - h * .12
    # rule: one tall rounded box = bus silhouette (taller and longer than a car, no separate cabin)
    cv.poly(rrect(rear, top, front, bot, h * .1), vgrad(L, paint, top, bot, 1.1))
    # roof highlight + dark skirt
    cv.capsule(rear + f * h * .1, top + h * .04, front - f * h * .1, top + h * .04, max(.6, h * .025), (255, 255, 255), alpha=.3)
    cv.poly([(rear, bot - h * .14), (front, bot - h * .14), (front, bot), (rear, bot)], L.shade(scale(paint, .6), 0, .4, .8))
    # window band: big windshield at the front + row of side windows (rule: long window row = bus)
    wt, wb = top + h * .13, top + h * .45
    g = glass(ctx, wt, wb)
    ws_w = w * .1
    cv.poly(rrect(front - f * ws_w, wt, front - f * h * .03, wb + h * .12, h * .04), g)
    n = 5
    span0, span1 = rear + f * w * .04, front - f * (ws_w + w * .2)
    step = (span1 - span0) / n
    for i in range(n):
        a = span0 + step * (i + .1)
        b = span0 + step * (i + .9)
        cv.poly(rrect(a, wt, b, wb, h * .03), g)
    # door: tall glass panel just behind the windshield
    da, db = front - f * (ws_w + w * .17), front - f * (ws_w + w * .04)
    cv.poly(rrect(da, wt, db, bot - h * .03, h * .02), g)
    cv.capsule((da + db) / 2, wt, (da + db) / 2, bot - h * .03, max(.5, h * .012), scale(paint, .7))
    # lights + bumper
    cv.ellipse(front - f * h * .05, bot - h * .2, h * .045, h * .045, LAMP)
    cv.poly(rrect(rear, bot - h * .3, rear + f * h * .05, bot - h * .17, h * .01), (220, 40, 40))
    cv.poly([(rear - f * h * .01, bot - h * .05), (front + f * h * .01, bot - h * .05), (front + f * h * .01, bot + h * .02), (rear - f * h * .01, bot + h * .02)], (45, 45, 48))
    for wx in (rear + f * w * .18, front - f * w * .2):
        cv.ellipse(wx, y - r, r * 1.25, r * 1.1, scale(paint, .35))   # wheel arch
        wheel(cv, L, wx, y - r, r)
    if night(ctx):
        beam(cv, front, bot - h * .2, f, h * 1.6, h * .5)
        for i in range(n):   # rule: lit interior at night
            a = span0 + step * (i + .1)
            b = span0 + step * (i + .9)
            cv.poly(rrect(a, wt, b, wb, h * .03), (255, 215, 130), alpha=.6)


# ---------------------------------------------------------------- train
@concept("train", height=4.0, aspect=3.2, row="mid", setting="street", on_top=1.0,
         synonyms=["locomotive", "steam train", "steam engine", "railway train", "freight train", "passenger train",
                   "engine", "choo choo", "tram", "streetcar", "subway train"],
         default_color=(40, 95, 60))
def draw_train(cv, ctx, inst):
    """Steam locomotive + coal tender: the most unmistakable 'train' silhouette (smokestack, boiler, cab, rails)."""
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    f = -1 if inst.facing == "left" else 1
    X = lambda d: x + f * d
    paint = color_of(inst)
    black = (38, 36, 40)
    # rails under the whole length (rule: track + sleepers say 'train' even when tiny)
    cv.poly([(x - w * .56, y - h * .03), (x + w * .56, y - h * .03), (x + w * .56, y + h * .03), (x - w * .56, y + h * .03)], (100, 80, 60))
    k = -w * .55
    while k < w * .55:
        cv.poly([(x + k, y - h * .01), (x + k + h * .08, y - h * .01), (x + k + h * .08, y + h * .05), (x + k, y + h * .05)], (90, 65, 45))
        k += h * .2
    cv.capsule(x - w * .56, y - h * .04, x + w * .56, y - h * .04, max(.6, h * .018), (175, 175, 180))
    r = h * .16
    chassis_y = y - r * 2 - h * .02
    # tender (rear): box in body colour with coal heap
    t0, t1 = X(-w * .5), X(-w * .2)
    cv.poly(rrect(t0, y - h * .62, t1, chassis_y, h * .04), vgrad(L, paint, y - h * .62, chassis_y))
    cv.ellipse((t0 + t1) / 2, y - h * .62, w * .13, h * .07, (30, 30, 34))
    # cab: tall box with window and roof
    c0, c1 = X(-w * .18), X(-w * .0)
    cv.poly(rrect(c0, y - h * .86, c1, chassis_y, h * .02), vgrad(L, paint, y - h * .86, chassis_y))
    cv.poly(rrect(c0 - f * h * .04, y - h * .93, c1 + f * h * .04, y - h * .85, h * .02), L.shade(black, 0, -.6, .7))
    cv.poly(rrect(X(-w * .14), y - h * .78, X(-w * .04), y - h * .6, h * .02), glass(ctx, y - h * .78, y - h * .6) if not night(ctx) else (255, 210, 120))
    # boiler: big horizontal cylinder (body colour), black smokebox front
    bt, bb = y - h * .7, chassis_y
    def boiler(px, py):
        t = (py - bt) / (bb - bt)
        return L.shade(paint, 0, -1 + 2 * t, .45)
    cv.poly(rrect(X(0), bt, X(w * .4), bb, (bb - bt) * .45), boiler)
    cv.poly(rrect(X(w * .33), bt, X(w * .44), bb, (bb - bt) * .45), lambda px, py: L.shade(black, 0, -1 + 2 * (py - bt) / (bb - bt), .5))
    for bx in (w * .1, w * .22):   # boiler bands
        cv.capsule(X(bx), bt + h * .02, X(bx), bb - h * .02, max(.5, h * .015), (215, 185, 80))
    # smokestack + dome
    sx = X(w * .36)
    cv.poly([(sx - h * .07, bt + h * .02), (sx + h * .07, bt + h * .02), (sx + h * .1, y - h * .98), (sx - h * .1, y - h * .98)], L.shade(black, -.2, -.3, .9))
    lit_ellipse(cv, L, X(w * .18), bt, h * .08, h * .07, (215, 185, 80))
    # chassis + cowcatcher
    cv.poly([(t0, chassis_y), (X(w * .44), chassis_y), (X(w * .44), chassis_y + h * .07), (t0, chassis_y + h * .07)], black)
    cv.poly([(X(w * .44), chassis_y), (X(w * .52), y - h * .04), (X(w * .42), y - h * .04)], (150, 40, 35))
    # wheels: 2 small tender + 3 big drivers + pilot; red hubs (rule: many wheels in a row = train)
    for d in (-w * .44, -w * .27):
        wheel(cv, L, X(d), y - r * .8, r * .8, hub=(180, 50, 45))
    for d in (-w * .08, w * .08):
        wheel(cv, L, X(d), y - r * 1.05, r * 1.05, hub=(180, 50, 45), hub_k=.55)
    wheel(cv, L, X(w * .3), y - r * .7, r * .7, hub=(180, 50, 45))
    cv.capsule(X(-w * .08), y - r * 1.05, X(w * .08), y - r * 1.05, max(.6, h * .025), (190, 192, 198))   # coupling rod
    # headlamp
    hl = (X(w * .42), bt - h * .04)
    cv.ellipse(hl[0], hl[1], h * .045, h * .045, LAMP)
    # smoke puffs drifting back (rule: steam plume shows motion + 'steam train')
    for i in range(4):
        cv.ellipse(sx - f * i * h * .22, y - h * 1.05 - i * h * .06, h * (.08 + .03 * i), h * (.06 + .02 * i), (235, 235, 238), alpha=.75 - i * .12)
    if night(ctx):
        beam(cv, hl[0], hl[1], f, h * 1.5, h * .4)


# ---------------------------------------------------------------- truck
@concept("truck", height=3.3, aspect=2.45, row="mid", setting="street", on_top=1.0,
         synonyms=["lorry", "box truck", "delivery truck", "semi", "semi truck", "dump truck", "van", "cargo truck", "tow truck", "garbage truck", "big rig", "18 wheeler"],
         implied_colors={"fire truck": "red", "firetruck": "red", "fire engine": "red", "ice cream truck": "white"},
         plurals={"lorry": "lorries"}, default_color=(35, 105, 185))
def draw_truck(cv, ctx, inst):
    """Box truck: tall cargo box behind a lower cab. Prompt colour on cab + box so the whole silhouette carries it."""
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    f = -1 if inst.facing == "left" else 1
    X = lambda d: x + f * d
    paint = color_of(inst)
    r = h * .15
    chassis = y - r * 1.4
    # cargo box
    b0, b1 = X(-w * .5), X(w * .16)
    cv.poly(rrect(b0, y - h, b1, chassis, h * .03), vgrad(L, paint, y - h, chassis, 1.0))
    # rule: a slightly lighter panel inset on the box keeps it from reading as a flat blob
    cv.poly(rrect(X(-w * .46), y - h * .92, X(w * .12), chassis - h * .08, h * .02), vgrad(L, lighter(paint, .12), y - h * .92, chassis))
    if (inst.word or "").startswith(("ice cream", "icecream")) and __import__("os").environ.get("PYDRAW_LANG_OFF", "").find("icecreamtruck") < 0:
        # rule (language shift 2, critic L39): an ice cream truck = pastel box with a scalloped awning over a serving
        # window, a candy stripe along the bottom and a giant cone on the roof (a plain white box truck said nothing)
        pastel = (165, 225, 205) if not inst.color or inst.color == "white" else paint
        cv.poly(rrect(X(-w * .46), y - h * .92, X(w * .12), chassis - h * .08, h * .02), vgrad(L, pastel, y - h * .92, chassis))
        wx0, wx1, wy0, wy1 = X(-w * .36), X(w * .02), y - h * .78, y - h * .48
        cv.poly(rrect(min(wx0, wx1), wy0, max(wx0, wx1), wy1, h * .015), (70, 60, 70))
        cv.poly(rrect(min(wx0, wx1), wy1 - h * .03, max(wx0, wx1), wy1 + h * .02, h * .01), (235, 235, 240))   # counter
        for k in range(6):   # tubs of colours on the counter
            tx = min(wx0, wx1) + (k + .5) * abs(wx1 - wx0) / 6
            cv.ellipse(tx, wy1 - h * .045, abs(wx1 - wx0) / 16, h * .025, [(250, 240, 220), (120, 70, 40), (240, 150, 170), (150, 210, 160), (250, 220, 120), (180, 140, 220)][k])
        n = 7
        for k in range(n):   # scalloped awning
            a0 = min(wx0, wx1) - w * .03 + k * (abs(wx1 - wx0) + w * .06) / n
            a1 = a0 + (abs(wx1 - wx0) + w * .06) / n
            col = (230, 70, 90) if k % 2 == 0 else (250, 250, 250)
            cv.poly([(a0, wy0 - h * .14), (a1, wy0 - h * .14), (a1, wy0), (a0, wy0)], col)
            cv.ellipse((a0 + a1) / 2, wy0, (a1 - a0) / 2, h * .045, col)
        for k in range(10):  # candy stripe along the bottom of the box
            sx0 = min(b0, b1) + k * abs(b1 - b0) / 10
            cv.poly([(sx0, chassis - h * .07), (sx0 + abs(b1 - b0) / 20, chassis - h * .07), (sx0 + abs(b1 - b0) / 10, chassis - h * .02),
                     (sx0 + abs(b1 - b0) / 20, chassis - h * .02)], (230, 70, 90))
        cx_, top_ = X(-w * .17), y - h
        cv.poly([(cx_ - h * .16, top_ - h * .2), (cx_ + h * .16, top_ - h * .2), (cx_, top_ + h * .02)],
                lambda px, py: (215, 160, 90) if int((px + py) / max(1.5, h * .04)) % 2 else (190, 130, 70))
        for k, (dx, dy, c_) in enumerate(((-.08, -.27, (240, 130, 160)), (.08, -.27, (250, 240, 220)), (0, -.39, (120, 70, 45)))):
            cv.ellipse(cx_ + h * dx, top_ + h * dy, h * .12, h * .1, L.shade(c_, 0, -.4, .9))
        cv.ellipse(cx_, top_ - h * .5, h * .04, h * .04, (200, 30, 40))
    # chassis rail
    cv.poly([(X(-w * .5), chassis), (X(w * .5), chassis), (X(w * .5), chassis + h * .07), (X(-w * .5), chassis + h * .07)], (45, 45, 48))
    # cab with sloped windshield
    c0, c1 = X(w * .18), X(w * .5)
    ct = y - h * .74
    cab = [(c0, chassis + h * .02), (c0, ct), (X(w * .36), ct), (X(w * .47), y - h * .46), (c1, y - h * .42), (c1, chassis + h * .02)]
    cv.poly(cab, vgrad(L, paint, ct, chassis))
    gt, gb = ct + h * .06, y - h * .46
    cv.poly([(X(w * .25), gt), (X(w * .355), gt), (X(w * .44), gb), (X(w * .25), gb)], glass(ctx, gt, gb))
    cv.capsule(X(w * .2), gb + h * .1, X(w * .24), gb + h * .1, max(.5, h * .02), (40, 40, 44))   # door handle
    # bumper, grille, lights
    cv.poly(rrect(X(w * .47), y - h * .34, X(w * .52), chassis + h * .08, h * .015), (60, 60, 64))
    hl = (X(w * .49), y - h * .38)
    cv.ellipse(hl[0], hl[1], h * .035, h * .04, LAMP)
    cv.poly(rrect(X(-w * .5), chassis - h * .14, X(-w * .48), chassis - h * .04, h * .005), (220, 40, 40))
    for d in (-w * .38, -w * .22, w * .36):
        wheel(cv, L, X(d), y - r, r)
    if night(ctx):
        beam(cv, hl[0], hl[1], f, h * 1.6, h * .45)


# ---------------------------------------------------------------- boat
@concept("boat", height=5.0, aspect=1.05, row="mid", setting="water", on_top=.2,
         synonyms=["sailboat", "sail boat", "sailing boat", "yacht", "ship", "sailing ship", "dinghy", "vessel", "rowboat",
                   "row boat", "fishing boat", "canoe", "kayak", "motorboat", "speedboat", "ferry"],
         default_color=(200, 50, 45))
def draw_boat(cv, ctx, inst):
    """Sailboat: coloured hull + white triangular sails on a mast. Hull bottom sits at inst.y (the waterline set by layout)."""
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    f = -1 if inst.facing == "left" else 1
    X = lambda d: x + f * d
    paint = color_of(inst)
    sail = (245, 243, 236) if inst.color != "white" else (230, 120, 60)   # rule: white boat gets an orange sail for contrast
    hull_h = h * .24
    ht = y - hull_h
    # rule: hull = trapezoid with a raised pointed bow and a vertical transom
    hull = [(X(-w * .44), ht), (X(w * .5), ht - h * .04), (X(w * .3), y), (X(-w * .36), y)]
    cv.poly(hull, vgrad(L, paint, ht, y, 1.2))
    cv.poly([(X(-w * .44), ht - h * .015), (X(w * .5), ht - h * .055), (X(w * .49), ht - h * .01), (X(-w * .44), ht + h * .03)], (245, 245, 240))   # gunwale stripe
    # cabin
    cv.poly(rrect(X(-w * .22), ht - h * .1, X(w * .08), ht + 1, h * .03), L.shade((240, 238, 232), 0, -.2, .9))
    for d in (-w * .15, -w * .03):
        cv.ellipse(X(d), ht - h * .05, max(.7, h * .025), max(.7, h * .025), (60, 80, 110) if not night(ctx) else (255, 215, 130))
    # mast + sails
    mx = X(-w * .02)
    mt = y - h
    NOSAIL = ("rowboat", "row boat", "canoe", "kayak", "dinghy", "raft", "motorboat", "speedboat", "fishing boat", "rowing boat", "paddle boat")
    if inst.word in NOSAIL or inst.word.rstrip("s") in NOSAIL:
        # rule: rowboats / canoes / motorboats have no mast; oars for rowing boats, an outboard motor for motorboats
        if "motor" in inst.word or "speed" in inst.word:
            cv.poly([(X(-w * .48), ht - h * .02), (X(-w * .42), ht - h * .02), (X(-w * .43), ht + h * .18), (X(-w * .49), ht + h * .18)], (40, 40, 45))
        else:
            for d_ in (-.12, .14):
                cv.capsule(X(w * d_), ht - h * .04, X(w * (d_ - .2)), ht + h * .2, max(.6, h * .02), (150, 110, 70))
                cv.ellipse(X(w * (d_ - .2)), ht + h * .2, max(1, w * .03), max(.8, h * .03), (150, 110, 70))
        if getattr(ctx, "waterline", False) or ctx.place in ("water", "beach"):
            cv.poly([(x - w * .55, y - h * .02), (x + w * .55, y - h * .02), (x + w * .55, y + h * .04), (x - w * .55, y + h * .04)], (60, 120, 170), alpha=.45)
        return
    cv.capsule(mx, ht, mx, mt, max(.6, h * .018), (120, 95, 70))
    main = [(mx - f * w * .02, mt + h * .04), (mx - f * w * .02, ht - h * .12), (X(-w * .42), ht - h * .12)]
    cv.poly(main, L.shade(sail, f * .3, -.2, .9))
    jib = [(mx + f * w * .02, mt + h * .1), (mx + f * w * .02, ht - h * .1), (X(w * .44), ht - h * .1)]
    cv.poly(jib, L.shade(scale(sail, .93), -f * .2, -.2, .9))
    # small pennant in the hull colour at the top (rule: echoes the prompt colour up high)
    cv.poly([(mx, mt), (mx - f * w * .1, mt + h * .03), (mx, mt + h * .06)], paint)
    if getattr(ctx, "waterline", False) or ctx.place in ("water", "beach", "lake", "ocean", "sea", "river"):
        # rule: the lower hull sinks into the water: translucent water band + white wake lines
        wc = (30, 85, 135)
        t = .7                                     # waterline at 30% of hull height
        sx_, bx_ = -w * (.44 - .08 * t), w * (.5 - .2 * t)
        wl = y - hull_h * (1 - t)
        cv.poly([(X(sx_), wl), (X(bx_), wl), (X(w * .3), y), (X(-w * .36), y)], wc, alpha=.6)
        cv.capsule(X(sx_ - w * .06), wl, X(bx_ + w * .06), wl, max(.5, h * .012), (235, 245, 250), alpha=.7)
        cv.capsule(X(-w * .6), y, X(-w * .4), y - hull_h * .1, max(.5, h * .012), (235, 245, 250), alpha=.5)
    if night(ctx):
        cv.ellipse(mx, mt, h * .02, h * .02, (255, 255, 255))


# ---------------------------------------------------------------- traffic light
@concept("traffic light", height=3.6, aspect=.26, row="front", setting="street",
         synonyms=["stoplight", "stop light", "traffic signal", "traffic lights", "signal light", "traffic lamp"],
         default_color=(45, 45, 50))
def draw_traffic_light(cv, ctx, inst):
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    housing = color_of(inst)
    pole = (85, 88, 95)
    hw = w * .5                                   # housing half width (housing fills the box width)
    ht, hb = y - h, y - h * .55
    # pole + base
    lit_capsule(cv, L, x, y, x, hb, max(.8, w * .1), pole)
    cv.poly(rrect(x - w * .22, y - h * .03, x + w * .22, y + 1, h * .01), scale(pole, .8))
    # rule: housing = tall rounded box in the prompt colour, with dark visor hoods over each lamp
    cv.poly(rrect(x - hw, ht, x + hw, hb, w * .18), vgrad(L, housing, ht, hb, .8))
    cv.poly(rrect(x - hw * .82, ht + h * .015, x + hw * .82, hb - h * .015, w * .14), L.shade(scale(housing, .8), 0, 0, 1), alpha=.5)
    lr = min(hw * .62, (hb - ht) / 6 * .78)
    # rule: all three lamps readable (red top, amber, green bottom); one is 'on' with a glow
    lamps = [(255, 45, 40), (255, 190, 30), (40, 220, 90)]
    on = inst.k % 3 if inst.k else 0
    # rule: a coloured traffic light lights the matching lamp ("a green traffic light" shows green)
    on = {"red": 0, "yellow": 1, "orange": 1, "amber": 1, "green": 2}.get(inst.color, on)
    for i, c in enumerate(lamps):
        ly = ht + (hb - ht) * (i * 2 + 1) / 6
        cv.ellipse(x, ly, lr * 1.12, lr * 1.12, (20, 20, 22))
        if i == on or night(ctx):
            if night(ctx):
                cv.ellipse(x, ly, lr * 1.8, lr * 1.8, c, alpha=.3)
            lit_ellipse(cv, L, x, ly, lr, lr, c)
            cv.ellipse(x - lr * .3, ly - lr * .3, lr * .3, lr * .3, (255, 255, 240), alpha=.7)
        else:
            cv.ellipse(x, ly, lr, lr, mix(c, (30, 30, 30), .45))
        # visor hood over the lamp
        cv.poly([(x - lr * 1.3, ly - lr * 1.05), (x + lr * 1.3, ly - lr * 1.05), (x + lr * 1.1, ly - lr * .8), (x - lr * 1.1, ly - lr * .8)], scale(housing, .55))


# ---------------------------------------------------------------- fire hydrant
@concept("fire hydrant", height=.8, aspect=.78, row="front", setting="street",
         synonyms=["hydrant", "fireplug", "fire plug", "water hydrant", "fire hydrants"],
         default_color=(205, 40, 35))
def draw_fire_hydrant(cv, ctx, inst):
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    paint = color_of(inst)
    bw = w * .27                                     # barrel half width
    cap = (230, 230, 225) if inst.color in (None, "red") else scale(paint, .8)   # rule: classic red hydrant has a silver top
    def cyl(c):
        def fn(px, py):
            u = (px - x) / (w * .5)
            return L.shade(c, u, -.15, math.sqrt(max(0.05, 1 - min(1, u * u))))
        return fn
    # base flange
    cv.poly(rrect(x - w * .38, y - h * .12, x + w * .38, y + .5, h * .03), cyl(scale(paint, .85)))
    # barrel
    cv.poly(rrect(x - bw, y - h * .72, x + bw, y - h * .1, h * .02), cyl(paint))
    # side nozzles: chunky stubs left/right (rule: the 'arms' are the hydrant's signature)
    for s in (-1, 1):
        cv.poly(rrect(x + s * bw - (w * .24 if s < 0 else 0), y - h * .5, x + s * bw + (w * .24 if s > 0 else 0), y - h * .34, h * .03), cyl(paint))
        lit_ellipse(cv, L, x + s * w * .48, y - h * .42, w * .05, h * .1, cap)
    # front pumper cap
    lit_ellipse(cv, L, x, y - h * .42, w * .14, w * .14, cap)
    # collar ring + dome bonnet + top nut
    cv.poly(rrect(x - w * .33, y - h * .78, x + w * .33, y - h * .68, h * .03), cyl(scale(paint, .9)))
    lit_ellipse(cv, L, x, y - h * .78, w * .28, h * .16, cap)
    cv.poly([(x - w * .07, y - h * .9), (x + w * .07, y - h * .9), (x + w * .06, y - h), (x - w * .06, y - h)], cyl(scale(cap, .85)))
    if ctx.place == "snow":
        cv.ellipse(x, y - h * .9, w * .2, h * .05, (240, 245, 250))


# ---------------------------------------------------------------- stop sign
@concept("stop sign", height=2.2, aspect=.5, row="front", setting="street",
         synonyms=["stopsign", "stop signs", "stop board"],
         default_color=(205, 30, 35))
def draw_stop_sign(cv, ctx, inst):
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    paint = color_of(inst)
    rad = w * .5                                    # octagon circumradius fills the box width
    cy = y - h + rad
    lit_capsule(cv, L, x, y, x, cy, max(.8, w * .06), (150, 152, 158))
    cv.poly(rrect(x - w * .12, y - h * .02, x + w * .12, y + 1, 1), (110, 112, 118))
    # rule: octagon with flat top (rotated 22.5 deg), white border then colour field - the shape alone says STOP
    oct_ = lambda rr: [(x + rr * math.cos(math.pi / 8 + k * math.pi / 4), cy + rr * math.sin(math.pi / 8 + k * math.pi / 4)) for k in range(8)]
    u = cv.h / 128
    cv.poly(oct_(rad), (60, 60, 64))                 # thin dark rim so the white border shows on pale skies
    border = (250, 250, 250) if inst.color != "white" else (205, 30, 35)
    # rule: rim and white border never thinner than ~1 px, so a small far sign is still a bordered octagon
    r1 = rad - max(rad * .05, u * .6)
    r2 = r1 - max(rad * .15, u * 1.0)
    cv.poly(oct_(r1), border)
    cv.poly(oct_(max(r2, rad * .45)), lambda px, py: L.shade(paint, 0, -.35 + .7 * (py - (cy - rad)) / (2 * rad), .9))
    cv.ellipse(x - rad * .3, cy - rad * .35, rad * .3, rad * .15, (255, 255, 255), alpha=.18)


# ---------------------------------------------------------------- parking meter
@concept("parking meter", height=1.45, aspect=.3, row="front", setting="street",
         synonyms=["meter", "parking meters", "parkometer"],
         default_color=(95, 100, 110))
def draw_parking_meter(cv, ctx, inst):
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    paint = color_of(inst)
    pole = (70, 72, 78)
    hw = w * .5
    ht, hb = y - h, y - h * .52
    lit_capsule(cv, L, x, y, x, hb, max(.8, w * .12), pole)
    cv.poly(rrect(x - w * .2, y - h * .02, x + w * .2, y + 1, 1), scale(pole, .8))
    # rule: head = domed glass window on top of a boxy coloured body (the dome is the meter's signature)
    def body(px, py):
        u = (px - x) / hw
        return L.shade(paint, u * .9, -.1, math.sqrt(max(.05, 1 - min(1, u * u))))
    cv.poly(rrect(x - hw * .9, ht + h * .12, x + hw * .9, hb + h * .04, w * .14), body)
    cv.poly(rrect(x - hw * .55, hb + h * .02, x + hw * .55, hb + h * .07, w * .05), body)   # neck collar
    dy_ = ht + h * .13
    lit_ellipse(cv, L, x, dy_, hw, h * .13, paint)                                       # dome frame in body colour
    lit_ellipse(cv, L, x, dy_, hw * .74, h * .1, (215, 230, 235))                        # dome glass
    # dial with red 'expired' flag
    cv.ellipse(x, dy_ + h * .01, hw * .48, h * .055, (245, 245, 240))
    cv.poly([(x, dy_ + h * .01), (x + hw * .42, dy_ - h * .035), (x + hw * .48, dy_ + h * .0)], (215, 40, 40))
    # coin slot + key plate
    cv.poly(rrect(x - hw * .3, ht + h * .3, x + hw * .3, ht + h * .33, 0), (30, 30, 34))
    cv.ellipse(x, ht + h * .4, hw * .15, hw * .15, (200, 175, 80))


# ---------------------------------------------------------------- bench
@concept("bench", height=.9, aspect=2.1, row="front", setting="field", on_top=.5,
         synonyms=["park bench", "wooden bench", "garden bench", "bus bench", "seat bench", "pew"],
         plurals={"bench": "benches", "park bench": "park benches", "wooden bench": "wooden benches",
                  "garden bench": "garden benches", "bus bench": "bus benches", "seat bench": "seat benches"},
         default_color=(165, 105, 55))
def draw_bench(cv, ctx, inst):
    """Park bench in a shallow 3/4 view: slatted backrest set back, a visible seat top, black iron legs + armrests."""
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    f = -1 if inst.facing == "left" else 1
    wood = color_of(inst)
    iron = (38, 38, 42)
    x0, x1 = x - w * .46, x + w * .46
    # rule: the back edge is shifted sideways + up (depth) so the seat top reads as a surface, not a fence
    dx, dy = -f * w * .04, h * .16
    seat_y = y - h * .42                          # front edge of the seat
    lw = max(.8, h * .045)
    legs = (x0 + w * .05, x1 - w * .05)
    for ex in legs:   # rear legs + back uprights
        cv.capsule(ex + dx, seat_y - dy, ex + dx, y - dy * .7, lw, scale(iron, .8))
        cv.capsule(ex + dx, seat_y - dy, ex + dx, y - h, lw, iron)
    # backrest: 3 slats with gaps
    sh = h * .09
    for i in range(3):
        sy = y - h * (.97 - i * .14)
        cv.poly(rrect(x0 + dx - w * .01, sy, x1 + dx + w * .01, sy + sh, sh * .3), vgrad(L, scale(wood, .9), sy, sy + sh, .8))
    # seat top: parallelogram from back edge to front edge, lighter (faces the sky)
    cv.poly([(x0 + dx, seat_y - dy), (x1 + dx, seat_y - dy), (x1 + w * .01, seat_y), (x0 - w * .01, seat_y)], L.shade(lighter(wood, .1), 0, -.9, .5))
    for k in (1, 2):   # seat slat gaps
        t = k / 3
        cv.capsule(x0 + dx * (1 - t), seat_y - dy * (1 - t), x1 + dx * (1 - t), seat_y - dy * (1 - t), max(.4, h * .01), scale(wood, .55))
    cv.poly(rrect(x0 - w * .01, seat_y, x1 + w * .01, seat_y + h * .08, h * .02), vgrad(L, scale(wood, .8), seat_y, seat_y + h * .08, .8))
    for ex in legs:   # front legs with feet + armrests
        cv.capsule(ex, seat_y, ex, y, lw * 1.15, iron)
        cv.capsule(ex - lw * 1.2, y, ex + lw * 1.2, y, lw * .9, iron)
        cv.capsule(ex, seat_y, ex, seat_y - h * .22, lw * .8, iron)
        cv.capsule(ex - lw * .5, seat_y - h * .22, ex + dx + lw * .5, seat_y - h * .22 - dy, lw * .9, iron)
    if ctx.place == "snow":
        cv.poly([(x0 + dx, seat_y - dy - h * .04), (x1 + dx, seat_y - dy - h * .04), (x1, seat_y - h * .03), (x0, seat_y - h * .03)], (240, 245, 250))
