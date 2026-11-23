"""Knowledge base: every concept is drawing code plus real-world facts (height, aspect, where it lives).
No bitmaps anywhere: each concept is a parametric recipe of lit shapes."""
from ..kit import *
from ..understanding import COLORS

# rule: animals map colour words onto natural coat colours ("red dog" = russet, "blue dog" = blue-grey)
COAT = {"red": (175, 80, 40), "orange": (222, 132, 55), "yellow": (222, 182, 100), "golden": (215, 165, 85),
        "gold": (215, 165, 85), "black": (42, 38, 38), "white": (236, 232, 225), "brown": (150, 95, 50),
        "gray": (128, 126, 130), "grey": (128, 126, 130), "blue": (108, 118, 140), "silver": (170, 172, 178),
        "tan": (200, 160, 110), "cream": (238, 222, 195)}


def rgb(word, default):
    return COLORS.get(word, default) if word else default


def coat(word, default):
    # rule: natural words map to natural coats; unnatural colours stay literal so the prompt is followed
    if word in COAT and word in ("black", "white", "brown", "gray", "grey", "golden", "gold", "tan", "cream", "orange"):
        return COAT[word]
    return COLORS.get(word, default) if word else default


# ---------------------------------------------------------------- quadrupeds
def quadruped(cv, ctx, inst, kind):
    L, rng = ctx.L, inst.rng
    f = -1 if inst.facing == "left" else 1          # +d = toward the head
    cat = kind == "cat"
    size = inst.h / (1.12 if cat else 1.22)
    x, yg = inst.x, inst.y
    base = coat(inst.color, (128, 122, 118) if cat else (165, 105, 55))
    dark = scale(base, .62)
    saddle = scale(base, .55 if not cat else .8)
    cream = (240, 228, 205)
    bw, bh = size * (.5 if cat else .52), size * (.19 if cat else .24)
    leg_len = size * (.33 if cat else .40)
    y = yg - (bh + leg_len)
    X = lambda d: x + f * d

    def pat(px, py, b):
        t = (py - (y - bh)) / (2 * bh)
        c = mix(saddle, b, t * 2.2)
        n = fbm(px * .08, py * .08, 3)
        if cat and inst.color not in ("black", "white"):
            # rule: non-solid cats get tabby stripes, bent by noise
            s = math.sin(px * 6.0 / size * 6 + fbm(px * .05, py * .05, 9) * 6)
            if s > .55 and py < y + bh * .6:
                c = scale(c, .62)
        elif not cat:
            # rule: dogs get a cream chest blaze with a noisy edge
            d = math.hypot((px - X(bw * .72)) / (bh * .9), (py - (y + bh * .25)) / (bh * 1.1))
            edge = .75 + .35 * fbm(px * .15, py * .15, 11)
            if d < edge:
                c = mix(c, cream, min(.9, (edge - d) * 3))
        return scale(c, .85 + .3 * n)

    def leg(hip, knee, foot, r, col, paw, back):
        lit_capsule(cv, L, hip[0], hip[1], knee[0], knee[1], r * (1.25 if back else 1.1), col)
        lit_capsule(cv, L, knee[0], knee[1], foot[0], foot[1], r * .8, col)
        lit_ellipse(cv, L, foot[0] + f * r * .4, foot[1] + r * .2, r * 1.15, r * .6, paw)

    lr = size * (.05 if cat else .07)
    far = scale(base, .7)
    leg((X(-bw * .55), y + bh * .2), (X(-bw * .78), y + bh * 1.15), (X(-bw * .6), yg - lr * .3), lr, far, dark, True)
    leg((X(bw * .5), y + bh * .3), (X(bw * .52), y + bh * 1.2), (X(bw * .58), yg - lr * .3), lr * .9, far, dark, False)
    # tail: dogs wag up-and-back, cats curl high (rule per species)
    if cat:
        pts = [(X(-bw * .9 - i * size * .06 + (i * i) * size * .008), y - bh * .1 - i * size * .09) for i in range(7)]
        widths = [size * .04] * 6
    else:
        pts = [(X(-(bw * .92 + i * size * .05)), y - bh * .4 - math.sin(i * .55) * size * .13) for i in range(6)]
        widths = [size * (.05 - .006 * i) for i in range(5)]
    for i in range(len(widths)):
        cv.capsule(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], widths[i], L.shade(scale(base, .95), 0, -.3, .9))
    # torso: haunch + barrel + chest
    lit_ellipse(cv, L, X(-bw * .45), y - bh * .05, bh * 1.05, bh, base, pattern=pat)
    lit_ellipse(cv, L, x, y, bw, bh, base, pattern=pat)
    lit_ellipse(cv, L, X(bw * .55), y - bh * .15, bh * 1.05, bh * 1.15, base, pattern=pat)
    # fur strokes along the body
    ang = .25 if f < 0 else math.pi - .25
    for _ in range(int(220 * (size / 190) ** 2) + 40):
        a, r = rng.uniform(0, 2 * math.pi), math.sqrt(rng.random()) * .9
        sx, sy = x + math.cos(a) * bw * r, y + math.sin(a) * bh * r
        ln = rng.uniform(.02, .04) * size
        k = rng.uniform(.75, 1.2)
        ang2 = ang + rng.uniform(-.35, .35)
        cv.capsule(sx, sy, sx + math.cos(ang2) * ln, sy + math.sin(ang2) * ln, max(.5, size * .004),
                   L.shade(clamp(scale(base, k)), 0, -.4, .9), alpha=.35)
    leg((X(-bw * .5), y + bh * .3), (X(-bw * .72), y + bh * 1.2), (X(-bw * .52), yg), lr, base, dark, True)
    leg((X(bw * .58), y + bh * .4), (X(bw * .6), y + bh * 1.25), (X(bw * .66), yg), lr * .9, base,
        dark if cat else cream, False)
    # neck + head
    hx = X(bw * (.85 if cat else .92))
    hy = y - bh * (1.5 if cat else 1.75)
    lit_capsule(cv, L, X(bw * .62), y - bh * .45, hx - f * size * .03, hy + size * .06, size * (.1 if cat else .13), base, pattern=pat)
    if not cat:
        nax, nay, nbx, nby = X(bw * .62), y - bh * .45, hx - f * size * .03, hy + size * .06
        t = .62
        cx_, cy_ = nax + (nbx - nax) * t, nay + (nby - nay) * t
        dx, dy = nbx - nax, nby - nay
        ln = math.hypot(dx, dy) or 1
        pxn, pyn = -dy / ln, dx / ln
        w = size * .13
        cv.capsule(cx_ - pxn * w, cy_ - pyn * w, cx_ + pxn * w, cy_ + pyn * w, size * .03, L.shade((200, 40, 50), 0, -.3, .9))
        lit_ellipse(cv, L, cx_ - pxn * w * .9 * f, cy_ + size * .05, size * .022, size * .027, (230, 190, 60))
    hr = size * (.15 if cat else .18)
    lit_ellipse(cv, L, hx, hy, hr, hr * (.95 if cat else .89), base,
                pattern=lambda px, py, b: scale(b, .88 + .25 * fbm(px * .1, py * .1, 5)))
    if cat:
        # pointed upright ears
        for e in (-1, 1):
            ex = hx + f * e * hr * .45 - f * hr * .1
            ear = [(ex - hr * .38, hy - hr * .55), (ex + hr * .38, hy - hr * .55), (ex + f * hr * .05, hy - hr * 1.45)]
            cv.poly(ear, L.shade(base, 0, -.6, .8))
            inner = [(ex - hr * .2, hy - hr * .65), (ex + hr * .2, hy - hr * .65), (ex + f * hr * .04, hy - hr * 1.2)]
            cv.poly(inner, L.shade((230, 160, 160), 0, -.6, .8))
        mx, my = hx + f * hr * .45, hy + hr * .35
        lit_ellipse(cv, L, mx, my, hr * .42, hr * .3, mix(base, cream, .55))
        cv.poly([(mx + f * hr * .2, my - hr * .18), (mx + f * hr * .42, my - hr * .18), (mx + f * hr * .31, my - hr * .02)],
                L.shade((225, 130, 140), 0, -.2, .95))
        for k in (-1, 0, 1):   # whiskers
            cv.capsule(mx + f * hr * .2, my + k * hr * .05, mx + f * hr * 1.0, my - hr * .1 + k * hr * .14, .6, (235, 235, 230), alpha=.8)
        for e in (0, 1):       # almond eyes, slit pupils
            ex, ey = hx + f * hr * (.15 + e * .45), hy - hr * .12
            cv.ellipse(ex, ey, hr * .16, hr * .12, (150, 190, 60))
            cv.ellipse(ex, ey, hr * .035, hr * .11, (15, 12, 12))
            cv.ellipse(ex + hr * .05, ey - hr * .04, hr * .03, hr * .03, (255, 255, 255))
        return
    mx, my = hx + f * size * .2, hy + size * .06
    lit_ellipse(cv, L, mx, my, size * .14, size * .085, cream if inst.color not in ("white", "cream") else scale(base, .97), rot=-f * .12)
    lit_ellipse(cv, L, mx - f * size * .02, my + size * .085, size * .035, size * .05, (225, 95, 110))
    cv.capsule(mx + f * size * .1, my + size * .05, mx - f * size * .07, my + size * .06, max(1, size * .006), (60, 35, 30))
    lit_ellipse(cv, L, mx + f * size * .12, my - size * .03, size * .042, size * .034, (30, 24, 24))
    cv.ellipse(mx + f * size * .125, my - size * .045, size * .012, size * .008, (200, 200, 210), alpha=.8)
    ex, ey = hx + f * size * .07, hy - size * .04
    cv.ellipse(ex, ey, size * .035, size * .038, (60, 35, 20))
    cv.ellipse(ex + f, ey, size * .022, size * .025, (15, 10, 10))
    cv.ellipse(ex - f * size * .012, ey - size * .015, size * .009, size * .009, (255, 255, 255))
    cv.capsule(ex + f * size * .04, ey - size * .06, ex - f * size * .03, ey - size * .065, max(1, size * .008), dark)
    ex0, ey0 = hx - f * size * .06, hy - size * .12
    cv.poly([(ex0 + f * size * .06, ey0), (ex0 - f * size * .08, ey0 + size * .02), (ex0 - f * size * .06, ey0 + size * .26),
             (ex0 + f * size * .02, ey0 + size * .28)], L.shade(saddle, -f * .3, -.2, .9))


def draw_dog(cv, ctx, inst):
    quadruped(cv, ctx, inst, "dog")


def draw_cat(cv, ctx, inst):
    quadruped(cv, ctx, inst, "cat")


# ---------------------------------------------------------------- bird
def draw_bird(cv, ctx, inst):
    L = ctx.L
    f = -1 if inst.facing == "left" else 1
    s = inst.h
    base = coat(inst.color, (70, 120, 210))
    belly = mix(base, (245, 235, 215), .55)
    flying = inst.pose == "flying"
    x = inst.x
    y = inst.y - s * (.55 if not flying else .5)
    # tail
    cv.poly([(x - f * s * .35, y - s * .02), (x - f * s * .85, y - s * .12 - (0 if flying else -s * .1)),
             (x - f * s * .8, y + s * .1)], L.shade(scale(base, .75), 0, -.3, .9))
    if flying:   # rule: flying birds raise the far wing
        cv.poly([(x - f * s * .1, y - s * .1), (x + f * s * .15, y - s * .1), (x - f * s * .25, y - s * .85)], L.shade(scale(base, .7), 0, -.5, .8))
    lit_ellipse(cv, L, x, y, s * .45, s * .28, base, rot=-f * .15,
                pattern=lambda px, py, b: mix(b, belly, (py - y) / (s * .25)))
    lit_ellipse(cv, L, x + f * s * .38, y - s * .22, s * .2, s * .19, base)
    cv.poly([(x + f * s * .54, y - s * .27), (x + f * s * .76, y - s * .2), (x + f * s * .54, y - s * .15)], L.shade((240, 170, 50), 0, -.3, .9))
    cv.ellipse(x + f * s * .44, y - s * .26, s * .045, s * .045, (15, 12, 12))
    cv.ellipse(x + f * s * .455, y - s * .275, s * .015, s * .015, (255, 255, 255))
    if flying:
        cv.poly([(x - f * s * .15, y - s * .05), (x + f * s * .2, y - s * .05), (x + f * s * .02, y - s * 1.0)], L.shade(scale(base, .9), 0, -.6, .8))
    else:
        lit_ellipse(cv, L, x - f * s * .08, y - s * .02, s * .3, s * .15, scale(base, .8), rot=-f * .3)
        for k in (-.05, .08):
            cv.capsule(x + f * s * k, y + s * .22, x + f * s * k, inst.y, max(.7, s * .025), (200, 140, 60))


# ---------------------------------------------------------------- trees
def leaf_color(ctx, inst, rng):
    if inst.color:
        c = rgb(inst.color, (60, 125, 50))
    elif ctx.season == "autumn":
        c = rng.choice([(215, 120, 40), (200, 70, 35), (230, 175, 50)])   # rule: autumn leaves turn warm
    else:
        c = (55, 125, 50)
    return (c[0] + rng.uniform(-12, 12), c[1] + rng.uniform(-15, 15), c[2] + rng.uniform(-8, 8))


def draw_tree(cv, ctx, inst):
    L, rng, h, x, y = ctx.L, inst.rng, inst.h, inst.x, inst.y
    haze = inst.haze
    trunk = mix((95, 65, 40), ctx.haze_color, haze)
    lit_capsule(cv, L, x, y, x + h * .02, y - h * .55, h * .05, trunk)
    lit_capsule(cv, L, x + h * .01, y - h * .4, x + h * .15, y - h * .6, h * .025, trunk)
    lit_capsule(cv, L, x, y - h * .45, x - h * .14, y - h * .62, h * .022, trunk)
    blobs = []
    for _ in range(16):
        a, r = rng.uniform(0, 2 * math.pi), rng.uniform(0, h * .26)
        blobs.append((x + math.cos(a) * r * 1.1, y - h * .7 + math.sin(a) * r * .8))
    blobs.sort(key=lambda b: -b[1] * 0)  # keep random order for overlap variety
    for bx, by in blobs:
        c = mix(leaf_color(ctx, inst, rng), ctx.haze_color, haze)
        lit_ellipse(cv, L, bx, by, h * .16, h * .14, c)
    if ctx.place == "snow":   # rule: snow settles on top of canopy blobs
        for bx, by in blobs:
            if by < y - h * .78:
                cv.ellipse(bx, by - h * .1, h * .11, h * .04, (240, 245, 250), alpha=.85)


def draw_pine(cv, ctx, inst):
    L, h, x, y, rng = ctx.L, inst.h, inst.x, inst.y, inst.rng
    trunk = mix((90, 60, 40), ctx.haze_color, inst.haze)
    lit_capsule(cv, L, x, y, x, y - h * .25, h * .04, trunk)
    green = mix(rgb(inst.color, (35, 95, 55)), ctx.haze_color, inst.haze)
    tiers = 4
    for k in range(tiers):
        top = y - h * (.3 + .7 * (k + 1) / tiers) + h * .05
        bot = y - h * (.15 + .65 * k / tiers)
        half = h * .3 * (1 - k / (tiers + 1))
        sun_side = 1 if L.d[0] > 0 else -1
        cv.poly([(x - half, bot), (x, top), (x, bot + h * .03)], L.flat(green, .4 if sun_side > 0 else .9))
        cv.poly([(x, bot + h * .03), (x, top), (x + half, bot)], L.flat(green, .9 if sun_side > 0 else .4))
        if ctx.place == "snow":
            cv.poly([(x - half * .5, top + (bot - top) * .5), (x, top), (x + half * .5, top + (bot - top) * .5),
                     (x, top + (bot - top) * .38)], (238, 243, 250), alpha=.9)


# ---------------------------------------------------------------- house
def draw_house(cv, ctx, inst):
    L, h, x, y = ctx.L, inst.h, inst.x, inst.y
    wall = mix(rgb(inst.color, (226, 204, 168)), ctx.haze_color, inst.haze * .7)
    roof = mix((150, 60, 45) if ctx.place != "snow" else (240, 244, 250), ctx.haze_color, inst.haze * .7)
    fw, sw, wh, rh = h * .55, h * .45, h * .55, h * .4
    dy = sw * .22
    side_right = L.d[0] >= 0    # rule: show the side of the house that faces the sun
    sgn = 1 if side_right else -1
    total = fw + sw
    if side_right:
        x0 = x - total / 2
        x1 = x0 + fw
        xs = x1 + sw
    else:
        x1 = x + total / 2
        x0 = x1 - fw
        xs = x0 - sw
        x0, x1 = x1, x0   # x0 = outer edge, x1 = edge shared with side wall
    front_lit = .55
    side_lit = .95
    xm = (x0 + x1) / 2
    # side wall (parallelogram receding)
    cv.poly([(x1, y), (xs, y - dy), (xs, y - dy - wh), (x1, y - wh)], L.flat(wall, side_lit))
    # front wall + gable
    cv.poly([(x0, y), (x1, y), (x1, y - wh), (xm, y - wh - rh), (x0, y - wh)], L.flat(wall, front_lit))
    # roof plane over side wall
    e = h * .04
    cv.poly([(xm, y - wh - rh), (xm + sgn * sw, y - wh - rh - dy), (xs + sgn * e, y - dy - wh + e),
             (x1 + sgn * e, y - wh + e)], L.flat(roof, .8))
    cv.capsule(x0 - sgn * e, y - wh + e, xm, y - wh - rh, h * .012, L.flat(scale(roof, .8), .6))
    cv.capsule(xm, y - wh - rh, x1 + sgn * e, y - wh + e, h * .012, L.flat(scale(roof, .8), .6))
    # chimney (+ smoke when cold or at night, rule)
    cx = xm + sgn * sw * .6
    cy = y - wh - rh - dy * .6 + rh * .35
    cv.poly([(cx - h * .03, cy), (cx + h * .03, cy), (cx + h * .03, cy - h * .16), (cx - h * .03, cy - h * .16)], L.flat((140, 75, 60), .7))
    if ctx.place == "snow" or ctx.time == "night":
        for k in range(5):
            cv.ellipse(cx + k * h * .03 * sgn, cy - h * .2 - k * h * .06, h * (.03 + k * .008), h * (.025 + k * .006), (210, 210, 215), alpha=.35)
    # door + windows; rule: windows glow warm at night/sunset
    glow = ctx.time in ("night", "sunset")
    win = (255, 205, 110) if glow else mix((150, 190, 225), (60, 90, 120), .3)
    lo, hi = min(x0, x1), max(x0, x1)
    dw = fw * .2
    cv.poly([(xm - dw / 2, y), (xm + dw / 2, y), (xm + dw / 2, y - wh * .55), (xm - dw / 2, y - wh * .55)], L.flat((110, 65, 40), .6))
    cv.ellipse(xm + dw * .3, y - wh * .28, h * .01, h * .01, (230, 200, 90))
    for k in (.22, .78):
        wx = lo + fw * k
        if abs(wx - xm) > dw:
            cv.poly([(wx - fw * .09, y - wh * .5), (wx + fw * .09, y - wh * .5), (wx + fw * .09, y - wh * .8), (wx - fw * .09, y - wh * .8)], win)
    for k in (.3, .72):
        a = x1 + sgn * sw * (k - .12)
        b = x1 + sgn * sw * (k + .12)
        da, db = dy * (k - .12), dy * (k + .12)
        cv.poly([(a, y - da - wh * .45), (b, y - db - wh * .45), (b, y - db - wh * .78), (a, y - da - wh * .78)], win)
        if glow:
            cv.ellipse((a + b) / 2, y - (da + db) / 2 - wh * .6, sw * .25, wh * .3, (255, 200, 110), alpha=.12)


# ---------------------------------------------------------------- car
def draw_car(cv, ctx, inst):
    L, h, x, y = ctx.L, inst.h, inst.x, inst.y
    f = -1 if inst.facing == "left" else 1
    paint = rgb(inst.color, (200, 45, 45))
    ln = h * 2.3
    wr = h * .2
    body_top, body_bot = y - h * .62, y - h * .18

    def paint_fn(px, py):
        t = (py - body_top) / (body_bot - body_top)
        return L.shade(paint, 0, -.8 + 1.3 * t, .6)
    rear, front = x - f * ln / 2, x + f * ln / 2
    pts = [(rear, body_bot), (rear, body_top + h * .08), (rear + f * h * .1, body_top),
           (front - f * h * .25, body_top + h * .03), (front, body_top + h * .14), (front, body_bot)]
    cv.poly(pts, paint_fn)
    # cabin
    c0, c1 = x - f * ln * .3, x + f * ln * .2
    cab = [(c0, body_top + 1), (c0 + f * h * .12, y - h), (c1 - f * h * .15, y - h), (c1 + f * h * .05, body_top + 1)]
    cv.poly(cab, paint_fn)
    glass = lambda px, py: mix((200, 225, 245), (90, 120, 150), (py - (y - h)) / (h * .38)) if ctx.time == "day" else mix((90, 100, 130), (40, 45, 65), (py - (y - h)) / (h * .38))
    m = h * .05
    win = [(c0 + f * m * 1.3, body_top - m * .2), (c0 + f * (h * .12 + m * .8), y - h + m), (c1 - f * (h * .15 + m * .4), y - h + m), (c1 - f * m * .3, body_top - m * .2)]
    cv.poly(win, glass)
    mid = (c0 + c1) / 2
    cv.capsule(mid, body_top, mid - f * h * .03, y - h + m, h * .02, paint_fn)
    cv.capsule(rear + f * h * .1, body_top + h * .2, front - f * h * .1, body_top + h * .2, h * .008, (255, 255, 255), alpha=.25)
    # lights; rule: headlights on at night
    cv.ellipse(front - f * h * .05, body_top + h * .2, h * .05, h * .04, (255, 245, 200))
    cv.poly([(rear, body_top + h * .14), (rear + f * h * .05, body_top + h * .14), (rear + f * h * .05, body_top + h * .26), (rear, body_top + h * .26)], (220, 40, 40))
    if ctx.time == "night":
        cv.poly([(front, body_top + h * .2), (front + f * h * 1.6, body_top + h * .05), (front + f * h * 1.6, y + h * .1)], (255, 240, 190), alpha=.18)
    for wx in (rear + f * ln * .2, front - f * ln * .22):
        cv.ellipse(wx, y - wr, wr * 1.15, wr * 1.15, (30, 30, 32))
        lit_ellipse(cv, L, wx, y - wr, wr, wr, (35, 35, 38))
        lit_ellipse(cv, L, wx, y - wr, wr * .5, wr * .5, (180, 182, 188))


# ---------------------------------------------------------------- ball, flower
def draw_ball(cv, ctx, inst):
    L, r = ctx.L, inst.h / 2
    base = rgb(inst.color, (210, 45, 45))
    cx, cy = inst.x, inst.y - r

    def pat(px, py, b):   # rule: balls get a white seam band
        u, v = (px - cx) / r, (py - cy) / r
        return (245, 245, 245) if abs(u * .8 + v * .6 - .15) < .14 else b
    lit_ellipse(cv, L, cx, cy, r, r, base, pattern=pat)
    cv.ellipse(cx + L.d[0] * r * .45, cy + L.d[1] * r * .45, r * .18, r * .12, (255, 255, 255), alpha=.6)


FLOWER_PALETTE = ["red", "yellow", "pink", "purple", "white", "orange"]


def draw_flower(cv, ctx, inst):
    L, h, x, y, rng = ctx.L, inst.h, inst.x, inst.y, inst.rng
    col = rgb(inst.color or rng.choice(FLOWER_PALETTE), (230, 60, 80))
    hx, hy = x + h * .05, y - h * .85
    lit_capsule(cv, L, x, y, hx, hy, max(1, h * .03), (60, 130, 50))
    lit_ellipse(cv, L, x + h * .12, y - h * .35, h * .12, h * .05, (70, 145, 55), rot=-.5)
    lit_ellipse(cv, L, x - h * .1, y - h * .5, h * .1, h * .045, (70, 145, 55), rot=.5)
    for k in range(7):
        a = k * 2 * math.pi / 7
        lit_ellipse(cv, L, hx + math.cos(a) * h * .14, hy + math.sin(a) * h * .14, h * .11, h * .07, col, rot=a)
    lit_ellipse(cv, L, hx, hy, h * .08, h * .08, (240, 180, 40) if inst.color != "yellow" else (110, 70, 30))


# ---------------------------------------------------------------- registry
concept("dog", height=.62, aspect=1.3, row="front", setting="field", animal=True, on_top=.72,
        synonyms=["puppy", "pup", "doggy", "hound", "doggo", "terrier", "poodle", "corgi", "beagle", "husky"],
        implied_colors={"labrador": "golden", "retriever": "golden", "golden retriever": "golden", "dalmatian": "white"},
        plurals={"puppy": "puppies"})(draw_dog)
concept("cat", height=.36, aspect=1.35, row="front", setting="room", animal=True, on_top=.7,
        synonyms=["kitten", "kitty", "kittycat"], implied_colors={"tabby": "orange"}, plurals={"kitty": "kitties"})(draw_cat)
concept("bird", height=.16, aspect=1.6, row="sky", setting="field", animal=True, on_top=.6, flying=True,
        synonyms=["sparrow", "robin", "seagull", "gull", "pigeon", "dove"],
        implied_colors={"parrot": "green", "bluebird": "blue", "canary": "yellow", "crow": "black", "raven": "black", "cardinal": "red"})(draw_bird)
concept("tree", height=4.5, aspect=.72, row="back", setting="field", on_top=.95, synonyms=["oak", "oak tree", "maple", "maple tree"])(draw_tree)
concept("pine", height=6.0, aspect=.6, row="back", setting="snow", on_top=.95,
        synonyms=["pine tree", "fir", "fir tree", "christmas tree", "spruce", "evergreen"])(draw_pine)
concept("house", height=6.5, aspect=1.05, row="back", setting="field", on_top=.98, synonyms=["home", "cottage", "cabin", "hut", "barn", "building"])(draw_house)
concept("car", height=1.45, aspect=2.35, row="mid", setting="street", on_top=1.0, synonyms=["automobile", "sedan", "auto"],
        implied_colors={"taxi": "yellow", "cab": "yellow", "police car": "white"}, plurals={"taxi": "taxis"})(draw_car)
concept("ball", height=.3, aspect=1.0, row="front", setting="field", on_top=1.0,
        synonyms=["sports ball", "soccer ball", "football", "basketball", "beach ball", "beachball", "volleyball", "tennis ball", "baseball"])(draw_ball)
concept("flower", height=.45, aspect=.55, row="front", setting="field", on_top=1.0,
        synonyms=["tulip", "bloom", "blossom"], implied_colors={"rose": "red", "daisy": "white", "sunflower": "yellow", "lily": "white"},
        plurals={"daisy": "daisies", "lily": "lilies"})(draw_flower)
