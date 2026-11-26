"""Basic geometric shapes, for abstract prompts ("a red cube on top of a blue sphere")."""
from ..kit import *


def quad(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


@concept("cube", height=.5, aspect=1.15, row="front", setting="studio", on_top=.82,
         synonyms=["block", "box shape", "dice", "die"], default_color=(200, 60, 60))
def draw_cube(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    c = color_of(inst)
    s = h * .74   # front face size
    d = h - s     # rule: a cube shows front, top and one side face, receding toward the light
    side = 1 if L.d[0] >= 0 else -1
    x0 = x - s / 2 - side * d * .35
    dx, dy = d * 1.1 * side, -d
    # rule: each face gets a soft gradient (lit corner -> shaded corner) and the three visible edges a thin bright
    # bevel line, plus a soft contact shadow: a plastic/ceramic block instead of three flat polygons
    cv.ellipse(x + dx * .4, y + h * .01, s * .7, h * .06, (0, 0, 0), alpha=.22)
    top = [(x0, y - s), (x0 + s, y - s), (x0 + s + dx, y - s + dy), (x0 + dx, y - s + dy)]
    cv.poly(top, lambda px, py: mix(L.shade(c, 0, -1, .3), lighter(L.shade(c, 0, -1, .3), .12), (y - s - py) / max(1, -dy)))
    xs = x0 + s if side > 0 else x0
    sidef = [(xs, y - s), (xs + dx, y - s + dy), (xs + dx, y + dy), (xs, y)]
    cv.poly(sidef, lambda px, py: mix(L.shade(c, side, 0, .4), darker(L.shade(c, side, 0, .4), .85), (py - y + s) / s))
    front = L.shade(c, 0, 0, 1)
    cv.poly(quad(x0, y - s, x0 + s, y), lambda px, py: mix(lighter(front, .12), darker(front, .88), ((py - y + s) / s) * .7 + .3 * ((px - x0) / s if side < 0 else 1 - (px - x0) / s)))
    hl = lighter(c, .55)
    e = max(.6, h * .012)
    cv.capsule(x0, y - s, x0 + s, y - s, e, hl, alpha=.85)
    cv.capsule(xs, y - s, xs, y, e, hl, alpha=.55)
    cv.capsule(xs, y - s, xs + dx, y - s + dy, e, hl, alpha=.7)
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
    # rule: glossy cylinder = round-shaded body, a soft vertical specular streak toward the light, a lit rim
    # ellipse on top and a contact shadow
    cv.ellipse(x + rx * .2, y - ry * .2, rx * 1.2, ry * 1.1, (0, 0, 0), alpha=.22)
    cv.ellipse(x, y - ry, rx, ry, body)
    cv.poly([(x - rx, y - ry), (x + rx, y - ry), (x + rx, y - h + ry), (x - rx, y - h + ry)], body)
    sx = x + L.d[0] * rx * .45
    cv.poly(quad(sx - rx * .08, y - h + ry * 1.6, sx + rx * .08, y - ry * 1.5), lighter(c, .55), alpha=.45)
    cv.poly(quad(sx - rx * .03, y - h + ry * 1.8, sx + rx * .03, y - ry * 1.8), (255, 255, 255), alpha=.45)
    cv.ellipse(x, y - h + ry, rx, ry, lambda px, py: mix(L.shade(c, 0, -1, .3), lighter(L.shade(c, 0, -1, .3), .2), (px - x + rx) / (2 * rx)))
    pts = [(x + rx * math.cos(a), y - h + ry + ry * math.sin(a)) for a in [k * math.pi / 12 for k in range(13)]]
    for a_, b_ in zip(pts, pts[1:]):
        cv.capsule(a_[0], a_[1], b_[0], b_[1], max(.5, h * .008), lighter(c, .5), alpha=.8)


@concept("cone", height=.6, aspect=.75, row="front", setting="studio", on_top=1.0,
         synonyms=["traffic cone shape", "pointed cone"], default_color=(240, 140, 40))
def draw_cone(cv, ctx, inst):
    L, x, y, h, w = ctx.L, inst.x, inst.y, inst.h, inst.w
    c = color_of(inst)
    rx, ry = w / 2, w * .14

    def body(px, py):
        u = max(-1, min(1, (px - x) / max(1.0, rx * (py - (y - h)) / h)))
        return L.shade(c, u * .9, -.3, (1 - u * u) ** .5)
    # rule: cone = surface normal turns with the angle around the axis (shading follows the narrowing silhouette,
    # not the base width), a specular streak running from the tip toward the lit side, contact shadow
    cv.ellipse(x + rx * .2, y - ry * .3, rx * 1.15, ry * 1.1, (0, 0, 0), alpha=.22)
    cv.ellipse(x, y - ry, rx, ry, body)
    cv.poly([(x - rx, y - ry), (x + rx, y - ry), (x, y - h)], body)
    sx = L.d[0] * .45
    cv.poly([(x, y - h + h * .05), (x + rx * (sx + .1), y - ry * 1.4), (x + rx * (sx - .05), y - ry * 1.4)], (255, 255, 255), alpha=.4)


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
    if inst.word in ("prism", "triangular prism", "pyramid shape"):
        # rule: the 3D words get a pyramid with a lit and a shaded face
        cv.poly([(x - w / 2, y), (x + w * .1 * side, y - h), (x + w * .15 * side, y + 1)], L.shade(c, -side * .7, -.3, .6))
        cv.poly([(x + w * .15 * side, y + 1), (x + w * .1 * side, y - h), (x + w / 2, y)], L.shade(c, side * .7, -.3, .6))
        return
    # rule: a triangle is a FLAT equilateral tile standing upright: soft diagonal gradient, an even bevel on all three
    # edges (lit on the edges facing the light, shaded on the others) and a soft shadow - a 2D shape, not a pyramid
    plate(cv, L, [(x - w / 2, y), (x, y - h), (x + w / 2, y)], c, w * .07)


def plate(cv, L, pts, c, bev):
    """Flat bevelled tile with outline pts (clockwise on screen): gradient face + per-edge bevel + soft shadow."""
    n = len(pts)
    cx = sum(p[0] for p in pts) / n
    cy = sum(p[1] for p in pts) / n
    ys = [p[1] for p in pts]
    ytop, ybot = min(ys), max(ys)
    cv.ellipse(cx + bev, ybot + bev * .2, (max(p[0] for p in pts) - min(p[0] for p in pts)) * .55, bev * 1.4, (0, 0, 0), alpha=.22)
    inner = []
    for px, py in pts:
        dx, dy = cx - px, cy - py
        d = math.hypot(dx, dy) or 1
        k = bev * (2.0 if n == 3 else 1.414)
        inner.append((px + dx / d * k, py + dy / d * k))
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        ia, ib = inner[i], inner[(i + 1) % n]
        ex, ey = b[0] - a[0], b[1] - a[1]
        nx, ny = ey, -ex                 # outward normal for clockwise-on-screen outlines
        m = math.hypot(nx, ny) or 1
        cv.poly([a, b, ib, ia], L.shade(c, nx / m * .9, ny / m * .9, .45))
    face = L.shade(c, 0, 0, 1)
    cv.poly(inner, lambda px, py: mix(lighter(face, .14), darker(face, .9), (py - ytop) / max(1, ybot - ytop)))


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


@concept("wall", height=1.6, aspect=2.6, row="mid", setting="street", on_top=.98,
         synonyms=["brick wall", "stone wall", "garden wall", "graffiti wall", "graffiti"], default_color=(170, 80, 60))
def draw_wall(cv, ctx, inst):
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    c = color_of(inst)
    u = cv.h / 128.0
    stone = "stone" in inst.word
    x0, x1, y0 = x - w / 2, x + w / 2, y - h
    # rule: a wall is a wide slab with a capstone, coursed bricks (or stones), and a lit top edge
    def face(px, py):
        row = int((py - y0) / (3.2 * u))
        off = (row % 2) * (2.6 * u if not stone else 3.5 * u)
        bw = 5.2 * u if not stone else 7 * u
        mortar = ((py - y0) % (3.2 * u) < .8 * u) or (((px - x0 + off) % bw) < .8 * u)
        base = (180, 175, 165) if stone else c
        k = .9 + .2 * fbm(px * .3 / u, py * .3 / u, 5)
        return L.shade((200, 195, 185) if mortar else scale(base, k), 0, 0, 1)
    cv.poly([(x0, y), (x1, y), (x1, y0), (x0, y0)], face)
    cv.poly([(x0 - 1, y0), (x1 + 1, y0), (x1 + 1, y0 - h * .07), (x0 - 1, y0 - h * .07)], L.shade((190, 185, 175), 0, -1, .3))
    from ..atmos import on as _aon
    if "graffiti" in inst.word and _aon("graffiti2"):
        # rule (night pixel2, graffiti2): graffiti = a row of fat bubble-letter shapes (rounded slabs of varied
        # width, dark outline, two-tone fill, white shine, paint drips) plus thin spray tags and a star / arrow
        # (critic P15: the old overlapping ovals read as hats); still abstract, so no misspelt words
        rng = inst.rng
        rows = 1 if h < 30 * u else 2
        for r_ in range(rows):
            col = rng.choice([(240, 70, 120), (60, 200, 230), (250, 210, 40), (120, 220, 90), (160, 90, 230), (250, 130, 40)])
            col2 = rng.choice([(250, 250, 250), (30, 30, 40), (250, 210, 40), (60, 200, 230)])
            lh = h * (.42 if rows == 1 else .3)
            cy = y0 + h * (.5 if rows == 1 else (.3 + .42 * r_))
            gx = x0 + w * rng.uniform(.05, .35)
            gend = gx + w * rng.uniform(.4, .6)   # (critic2: edge-to-edge rows read as a pattern; leave bare brick)
            alt = rng.choice([(240, 70, 120), (60, 200, 230), (250, 210, 40), (120, 220, 90), (160, 90, 230), (250, 130, 40)])
            base_col = col
            while gx < min(gend, x1 - w * .08):
                col = alt if rng.random() < .3 else base_col
                lw = lh * rng.uniform(.7, 1.15)
                tilt = rng.uniform(-.2, .2) * lh
                lh_ = lh * rng.uniform(.85, 1.15)
                pts = [(gx, cy - lh_ / 2 + tilt), (gx + lw, cy - lh_ / 2 - tilt), (gx + lw, cy + lh_ / 2 - tilt), (gx, cy + lh_ / 2 + tilt)]
                o = max(1.0, 1.3 * u)
                cv.poly([(px_ - o if i in (0, 3) else px_ + o, py_ - o if i < 2 else py_ + o) for i, (px_, py_) in enumerate(pts)], (22, 20, 28))
                cv.poly(pts, col)
                cv.poly([pts[0], pts[1], (pts[1][0], (pts[1][1] + pts[2][1]) / 2), (pts[0][0], (pts[0][1] + pts[3][1]) / 2)],
                        tuple(min(255, int(c_ * 1.15 + 20)) for c_ in col))
                if rng.random() < .5:   # a counter hole, like a bubble O / A / P
                    hx, hy = gx + lw / 2, cy - lh * .05
                    cv.ellipse(hx, hy, lw * .16, lh * .14, (22, 20, 28))
                cv.ellipse(gx + lw * .25, cy - lh * .3, max(.6, .6 * u), max(.6, .6 * u), (255, 255, 255))   # shine
                if rng.random() < .45:   # drip
                    dx_ = gx + rng.uniform(.2, .8) * lw
                    cv.capsule(dx_, cy + lh / 2, dx_, cy + lh / 2 + rng.uniform(1.5, 4) * u, max(.4, .35 * u), col)
                gx += lw * rng.uniform(.6, .8)
            # a thin spray tag line through / under the letters in the second colour
            tx = x0 + w * rng.uniform(.1, .5)
            for k in range(14):
                ax = tx + k * w * .03
                cv.capsule(ax, cy + lh * .62 + math.sin(k * 1.3) * 2 * u, ax + w * .03, cy + lh * .62 + math.sin((k + 1) * 1.3) * 2 * u,
                           max(.4, .4 * u), col2)
    elif "graffiti" in inst.word:
        # rule: graffiti = bold overlapping colour blobs and outlines, never letters
        for k in range(6):
            col = inst.rng.choice([(240, 70, 120), (60, 200, 230), (250, 210, 40), (120, 220, 90), (160, 90, 230)])
            gx, gy = x0 + inst.rng.uniform(.1, .9) * w, y0 + inst.rng.uniform(.2, .8) * h
            r = h * inst.rng.uniform(.15, .3)
            cv.ellipse(gx, gy, r * 1.4, r, (20, 20, 25))
            cv.ellipse(gx, gy, r * 1.25, r * .85, col)


@concept("window", height=1.2, aspect=.9, row="mid", setting="room", on_top=.05,
         synonyms=["windowsill", "window sill", "windowpane"], default_color=(245, 240, 230))
def draw_window(cv, ctx, inst):
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    c = color_of(inst)
    night = ctx.time == "night"
    sky_top, sky_bot = ((15, 20, 50), (50, 60, 100)) if night else ((90, 150, 225), (200, 225, 240))
    x0, x1, y0 = x - w / 2, x + w / 2, y - h
    f = max(1.5, w * .07)
    # rule: a window = frame + cross bars + sky gradient + a sill that things can sit on
    cv.poly([(x0, y), (x1, y), (x1, y0), (x0, y0)], L.flat(c, .8))
    cv.poly([(x0 + f, y - f), (x1 - f, y - f), (x1 - f, y0 + f), (x0 + f, y0 + f)], lambda px, py: mix(sky_top, sky_bot, (py - y0) / h))
    cv.poly([(x - f / 3, y0), (x + f / 3, y0), (x + f / 3, y), (x - f / 3, y)], L.flat(c, .8))
    cv.poly([(x0, y0 + h * .5 - f / 3), (x1, y0 + h * .5 - f / 3), (x1, y0 + h * .5 + f / 3), (x0, y0 + h * .5 + f / 3)], L.flat(c, .8))
    cv.poly([(x0 - f, y), (x1 + f, y), (x1 + f, y + f), (x0 - f, y + f)], L.flat(c, .65))


@concept("square", height=.4, aspect=1.0, row="front", setting="studio", on_top=1.0,
         synonyms=["2d square", "flat square", "tile"], default_color=(70, 160, 90))
def draw_square(cv, ctx, inst):
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    c = color_of(inst)
    # rule: flat 2D shapes are thin bevelled tiles facing the viewer (an even bevel on ALL four edges, no top or side
    # faces) so they read as a square, not as a box or a cube
    plate(cv, L, [(x - w / 2, y), (x - w / 2, y - h), (x + w / 2, y - h), (x + w / 2, y)], c, min(w, h) * .06)


@concept("rectangle", height=.3, aspect=1.8, row="front", setting="studio", on_top=1.0,
         synonyms=["2d rectangle", "flat rectangle", "oblong"], default_color=(210, 60, 60))
def draw_rectangle(cv, ctx, inst):
    draw_square(cv, ctx, inst)
