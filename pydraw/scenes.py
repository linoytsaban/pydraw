"""Settings: each draws sky/ground/background for one kind of place. Horizon fractions per setting."""
import math, os
EXP_TABLE = os.environ.get("PYDRAW_EXP", "").find("table=0") < 0
from .shading import mix, scale, fbm, lit_ellipse, lit_capsule

HORIZON = {"studio": .58, "space": .62, "moon": .58, "underwater": .55, "savanna": .52, "kitchen": .45, "bathroom": .5,
           "bedroom": .52, "office": .5, "field": .5, "beach": .48, "snow": .5, "table": .4, "room": .52, "street": .5, "sky": .84,
           "water": .5, "mountains": .55, "forest": .5, "desert": .52}
INDOOR = {"studio", "table", "room", "kitchen", "bathroom", "bedroom", "office"}


def sky_colors(scene):
    t, p, w = scene["time"], scene["place"], scene.get("weather")
    if t == "night":
        return (10, 14, 40), (40, 52, 95)
    if t == "sunset":
        return (62, 58, 128), (255, 172, 98)
    if p == "snow" or w in ("rain", "fog"):
        return (140, 152, 172), (205, 212, 222)
    if p == "desert":
        return (95, 160, 230), (235, 225, 200)
    return (78, 140, 222), (200, 225, 242)


def draw_sky(cv, ctx, scene, rng, trace):
    W, H, y0 = cv.w, cv.h, ctx.y0
    top, hor = sky_colors(scene)
    ctx.haze_color = hor
    if scene["time"] == "sunset":
        mid = (238, 122, 96)
        cv.rows(0, y0 + 2, lambda x, y: mix(top, mid, y / (y0 * .6)) if y < y0 * .6 else mix(mid, hor, (y - y0 * .6) / (y0 * .4)))
    else:
        cv.rows(0, y0 + 2, lambda x, y: mix(top, hor, (y / y0) ** 1.3))
    sx, sy = ctx.sun
    u = H / 128.0
    if scene["time"] == "night":
        for _ in range(int(W * y0 / (220 * u * u))):
            x, y = rng.uniform(0, W), rng.uniform(0, y0 * .85)
            r = rng.choice([.5, .6, .8]) * u
            cv.ellipse(x, y, r, r, (255, 255, 235), alpha=rng.uniform(.5, 1))
        cv.ellipse(sx, sy, H * .09, H * .09, (225, 232, 255), alpha=.12)
        lit_ellipse(cv, ctx.L, sx, sy, H * .045, H * .045, (248, 246, 228))
        cv.ellipse(sx + H * .022, sy - H * .012, H * .04, H * .04, mix(top, hor, (sy / y0) ** 1.3))
        trace.append("scene: night sky -> stars + crescent moon")
    elif not (scene["place"] == "snow" or scene.get("weather") in ("rain", "fog")):
        sun_c = (255, 246, 205) if scene["time"] == "day" else (255, 214, 140)
        # rule: the sun's glow is several faint rings, not one hard halo
        for r, a in ((.2, .05), (.15, .07), (.11, .1), (.085, .14)):
            cv.ellipse(sx, sy, H * r, H * r, sun_c, alpha=a)
        cv.ellipse(sx, sy, H * .065, H * .065, sun_c)
    n_cl = rng.randint(1, 3) if scene["place"] not in ("desert",) else 0
    if scene["place"] == "sky":
        n_cl = 5
    if scene.get("weather") in ("rain",):
        n_cl = 6
    for _ in range(n_cl):
        cx, cy = rng.uniform(.05, .95) * W, rng.uniform(.08, .5) * y0 if scene["place"] != "sky" else rng.uniform(.1, .9) * y0
        s = rng.uniform(.55, 1.0) * H / 384 * (1.3 if scene["place"] == "sky" else 1)
        ccol = {"day": (240, 244, 252), "sunset": (252, 192, 170), "night": (70, 80, 120)}[scene["time"]]
        if scene.get("weather") == "rain":
            ccol = (150, 155, 168)
        for k in range(5):
            lit_ellipse(cv, ctx.L, cx + k * 14 * s - 28 * s, cy - (8 * s if k in (1, 2) else 0), 20 * s, 13 * s, ccol, alpha=.97)


def hills(cv, ctx, rng, color, layers=((-.05, .045, .55), (-.012, .03, .3))):
    W, H, y0, L = cv.w, cv.h, ctx.y0, ctx.L
    for by, amp, hz in layers:
        col = L.ground(mix(color, ctx.haze_color, hz))
        ph = rng.uniform(0, 6)
        pts = [(x, y0 + by * H - amp * H * math.sin(x / W * 4.6 + ph) - amp * H * .5 * math.sin(x / W * 11.9 + 1 + ph))
               for x in range(0, W + 4, max(1, W // 64))]
        cv.poly(pts + [(W, H), (0, H)], col)


def ground_plane(cv, ctx, near, far, seed=9, grain=.35, freq=1.0):
    W, H, y0, L = cv.w, cv.h, ctx.y0, ctx.L
    f = 128.0 / H * freq

    def gnd(x, y):
        t = (y - y0) / (H - y0)
        n = fbm(x * .05 * f * 3, y * .12 * f * 3, seed)
        return L.ground(mix(far, near, t * .8 + n * grain - .1))
    cv.poly([(0, y0 + 1), (W, y0 - 1), (W, H), (0, H)], gnd)


def field(cv, ctx, scene, rng, trace):
    draw_sky(cv, ctx, scene, rng, trace)
    autumn = scene.get("season") == "autumn"
    hills(cv, ctx, rng, (150, 140, 70) if autumn else (95, 150, 80))
    ground_plane(cv, ctx, (60, 112, 46) if not autumn else (120, 110, 50), (125, 180, 84) if not autumn else (175, 160, 80))
    trace.append("scene: field -> sky, rolling hills, grass")


def mountains(cv, ctx, scene, rng, trace):
    draw_sky(cv, ctx, scene, rng, trace)
    W, H, y0, L = cv.w, cv.h, ctx.y0, ctx.L
    for layer, (amp, hz) in enumerate(((.38, .55), (.26, .35))):
        peaks = []
        x = -W * .1
        while x < W * 1.1:
            peaks.append((x, y0 - H * amp * rng.uniform(.55, 1.0)))
            x += W * rng.uniform(.18, .32)
        pts = []
        for i in range(len(peaks) - 1):
            (xa, ya), (xb, yb) = peaks[i], peaks[i + 1]
            pts.append((xa, ya))
            pts.append(((xa + xb) / 2, max(ya, yb) + H * .08))
        pts.append(peaks[-1])
        rock = L.ground(mix((105, 100, 120), ctx.haze_color, hz))
        cv.poly(pts + [(W * 1.1, y0 + 2), (-W * .1, y0 + 2)], rock)
        for (px_, py_) in peaks:   # rule: snowcaps on the upper third of every peak
            sh = H * amp * .25
            cv.poly([(px_, py_), (px_ + sh * .7, py_ + sh), (px_ + sh * .2, py_ + sh * .8), (px_ - sh * .2, py_ + sh * 1.05),
                     (px_ - sh * .7, py_ + sh)], L.ground(mix((245, 248, 252), ctx.haze_color, hz * .6)))
    hills(cv, ctx, rng, (90, 140, 80), layers=((-.01, .02, .3),))
    ground_plane(cv, ctx, (60, 110, 48), (120, 170, 84))
    trace.append("scene: mountains -> two ranges with snowcaps")


def forest(cv, ctx, scene, rng, trace):
    draw_sky(cv, ctx, scene, rng, trace)
    W, H, y0, L = cv.w, cv.h, ctx.y0, ctx.L
    for layer, hz in enumerate((.55, .3)):
        x = -5
        while x < W + 5:
            h = H * rng.uniform(.12, .22) * (1 - layer * .2 + .4 * layer)
            col = L.ground(mix((35, 85, 50), ctx.haze_color, hz))
            cv.poly([(x - h * .22, y0 + 2 - layer * 0), (x, y0 - h), (x + h * .22, y0 + 2)], col)
            x += h * rng.uniform(.18, .3)
    ground_plane(cv, ctx, (50, 90, 40), (95, 140, 65))
    trace.append("scene: forest -> layered treeline")


def snow(cv, ctx, scene, rng, trace):
    draw_sky(cv, ctx, scene, rng, trace)
    hills(cv, ctx, rng, (232, 238, 246))
    ground_plane(cv, ctx, (205, 215, 232), (246, 249, 253), grain=.3)
    trace.append("scene: snow -> white hills and ground")


def desert(cv, ctx, scene, rng, trace):
    draw_sky(cv, ctx, scene, rng, trace)
    hills(cv, ctx, rng, (225, 180, 120), layers=((-.04, .05, .45), (-.01, .035, .25)))
    ground_plane(cv, ctx, (205, 160, 100), (238, 205, 150), seed=31)
    trace.append("scene: desert -> dunes")


def beach(cv, ctx, scene, rng, trace, insts=()):
    draw_sky(cv, ctx, scene, rng, trace)
    W, H, y0, L = cv.w, cv.h, ctx.y0, ctx.L
    feet = [it.y for it in insts if it.pose not in ("flying",) and it.rel != "on" and it.concept != "boat"]
    shore = y0 + (H - y0) * .28
    if feet:
        # rule: things standing on the beach stand on sand, so the waterline goes above the highest foot
        shore = max(y0 + (H - y0) * .05, min(y0 + (H - y0) * .2, min(feet) - (H - y0) * .12))
    ctx.shore = shore
    cv.rows(y0, shore, lambda x, y: L.ground(mix((38, 105, 168), (70, 162, 192), (y - y0) / max(1, shore - y0))))
    u = H / 128
    for _ in range(int(30 * W / 384 * 2)):
        wy = rng.uniform(y0 + 1, shore - 1)
        wx = rng.uniform(0, W)
        cv.capsule(wx, wy, wx + rng.uniform(3, 8) * u, wy, .4 * u, (240, 250, 255), alpha=.4)
    cv.rows(shore, H, lambda x, y: L.ground(mix((242, 222, 172), (214, 188, 138), fbm(x * .04 * 128 / H * 3, y * .1 * 128 / H * 3, 21) * .7 + (y - shore) / (H - shore) * .3)))
    cv.poly([(x, shore + u * (1.2 * math.sin(x / W * 19) + 1)) for x in range(0, W + 4, max(1, W // 64))] + [(W, shore - u), (0, shore - u)], (245, 250, 255), alpha=.8)
    trace.append("scene: beach -> sea band, foam line, sand")


def water(cv, ctx, scene, rng, trace, insts=()):
    draw_sky(cv, ctx, scene, rng, trace)
    W, H, y0, L = cv.w, cv.h, ctx.y0, ctx.L
    hills(cv, ctx, rng, (80, 125, 75), layers=((-.03, .03, .5),))
    top, hor = sky_colors(scene)
    cv.rows(y0, H, lambda x, y: L.ground(mix(mix(hor, (40, 100, 150), .55), (25, 70, 120), (y - y0) / (H - y0))))
    u = H / 128
    for _ in range(int(80 * W / 384 * 2)):
        wy = rng.uniform(y0 + 1, H)
        t = (wy - y0) / (H - y0)
        wx = rng.uniform(0, W)
        cv.capsule(wx, wy, wx + (2 + 8 * t) * u, wy, .35 * u, (225, 240, 250), alpha=.35)
    ctx.waterline = True
    # rule: things that can't float stand on a near bank, so a dog by a boat isn't wading
    landlubbers = [it for it in insts if it.info.get("setting") != "water" and it.pose != "flying" and it.rel != "on"]
    if landlubbers:
        bank = min(it.y for it in landlubbers) - (H - y0) * .1
        bank = max(y0 + (H - y0) * .25, bank)
        pts = [(x, bank + u * (1.5 * math.sin(x / W * 13 + 1) + .8 * math.sin(x / W * 31))) for x in range(0, W + 4, max(1, W // 64))]
        cv.poly(pts + [(W, H), (0, H)], lambda x, y: L.ground(mix((130, 170, 80), (70, 115, 50), (y - bank) / (H - bank) + fbm(x * .1 * 128 / H, y * .1 * 128 / H, 3) * .3)))
        cv.poly(pts + [(W, bank + 2 * u), (0, bank + 2 * u)], L.ground((200, 185, 140)), alpha=.8)
        trace.append("scene: water -> near bank for things that can't float")
    trace.append("scene: water -> far shore, ripples")


def street(cv, ctx, scene, rng, trace):
    draw_sky(cv, ctx, scene, rng, trace)
    W, H, y0, L = cv.w, cv.h, ctx.y0, ctx.L
    # skyline: buildings with lit/unlit windows (rule: windows glow at night)
    x = -2
    night = scene["time"] in ("night", "sunset")
    while x < W:
        bw = W * rng.uniform(.08, .16)
        bh = H * rng.uniform(.12, .32)
        col = L.ground(mix(rng.choice([(176, 120, 100), (200, 170, 130), (120, 140, 170), (215, 195, 160), (150, 120, 140), (110, 150, 140)]), ctx.haze_color, .4))
        cv.poly([(x, y0 + 1), (x + bw, y0 + 1), (x + bw, y0 - bh), (x, y0 - bh)], col)
        cv.poly([(x - 1, y0 - bh), (x + bw + 1, y0 - bh), (x + bw + 1, y0 - bh - max(1, H * .01)), (x - 1, y0 - bh - max(1, H * .01))], scale(col, .8))   # rule: roof ledge
        if rng.random() < .3:   # rooftop water tank / antenna
            cv.poly([(x + bw * .3, y0 - bh), (x + bw * .5, y0 - bh), (x + bw * .5, y0 - bh - H * .025), (x + bw * .3, y0 - bh - H * .025)], scale(col, .7))
        wx_step, wy_step = max(2, bw / 4), max(2, H * .03)
        yy = y0 - bh + wy_step * .6
        while yy < y0 - wy_step * .5:
            xx = x + wx_step * .5
            while xx < x + bw - wx_step * .4:
                lit = night and rng.random() < .5
                wc = (255, 210, 120) if lit else L.ground(mix((150, 175, 200), col, .5))
                cv.poly([(xx, yy), (xx + wx_step * .45, yy), (xx + wx_step * .45, yy + wy_step * .5), (xx, yy + wy_step * .5)], wc)
                xx += wx_step
            yy += wy_step
        x += bw + W * rng.uniform(0, .02)
    side = y0 + (H - y0) * .1
    cv.rows(y0, side, lambda x, y: L.ground((175, 172, 168)))
    cv.rows(side, H, lambda x, y: L.ground(mix((95, 95, 100), (70, 70, 76), fbm(x * .2 * 128 / H, y * .2 * 128 / H, 5) * .6 + (y - side) / (H - side) * .4)))
    # lane dashes converge toward a vanishing point (rule: perspective)
    vx = W / 2
    lane = side + (H - side) * .45
    k = 0
    yy = side + 2
    while yy < H:
        t = (yy - side) / (H - side)
        ln = (2 + 10 * t) * H / 128
        cv.poly([(0, yy), (W, yy), (W, yy + ln * .25), (0, yy + ln * .25)], (0, 0, 0), alpha=0)  # spacer
        yy += ln * 1.6
        k += 1
    for i in range(14):
        x0 = (i + .25) * W / 7 - W * .07
        cv.poly([(x0, lane), (x0 + W * .07, lane), (x0 + W * .075, lane + H * .012), (x0 - W * .005, lane + H * .012)], L.ground((235, 225, 170)))
    cv.rows(side - 1, side + 1, lambda x, y: L.ground((140, 138, 135)))
    trace.append("scene: street -> skyline, sidewalk, road with lane markings")


def sky(cv, ctx, scene, rng, trace):
    draw_sky(cv, ctx, scene, rng, trace)
    hills(cv, ctx, rng, (95, 150, 80), layers=((-.005, .015, .45),))
    ground_plane(cv, ctx, (70, 125, 55), (120, 170, 90))
    trace.append("scene: sky -> low horizon, mostly sky")


WALLS = [(222, 205, 180), (200, 215, 205), (215, 200, 215), (230, 220, 195), (190, 205, 222)]


def room(cv, ctx, scene, rng, trace, kind="living"):
    W, H, y0, L = cv.w, cv.h, ctx.y0, ctx.L
    ctx.haze_color = (200, 195, 190)
    wall = rng.choice(WALLS)
    if kind == "bathroom":
        wall = (215, 230, 235)
    if kind == "bedroom":
        wall = rng.choice([(205, 190, 220), (190, 210, 230), (230, 205, 200)])
    night = scene["time"] == "night"
    k = .55 if night else 1.0
    # rule: walls are nearly flat with a faint paint texture (gradients band badly in pixel art)
    cv.rows(0, y0, lambda x, y: scale(wall, k * (.95 + .05 * (y / y0) + .03 * (fbm(x * .05 * 128 / W, y * .05 * 128 / W, 13) - .5))))
    # window on the back wall showing the sky (rule: indoor scenes get a window for light direction)
    wx = W * (.18 if ctx.sun[0] < W / 2 else .62)
    ww, wh = W * .22, y0 * .45
    wy = y0 * .18
    top, hor = sky_colors(scene)
    cv.poly([(wx - 2, wy - 2), (wx + ww + 2, wy - 2), (wx + ww + 2, wy + wh + 2), (wx - 2, wy + wh + 2)], scale((245, 240, 230), k))
    cv.rows(0, 0, lambda x, y: (0, 0, 0))
    cv.poly([(wx, wy), (wx + ww, wy), (wx + ww, wy + wh), (wx, wy + wh)], lambda x, y: mix(top, hor, (y - wy) / wh))
    cv.poly([(wx + ww / 2 - .6, wy), (wx + ww / 2 + .6, wy), (wx + ww / 2 + .6, wy + wh), (wx + ww / 2 - .6, wy + wh)], scale((245, 240, 230), k))
    cv.poly([(wx, wy + wh / 2 - .6), (wx + ww, wy + wh / 2 - .6), (wx + ww, wy + wh / 2 + .6), (wx, wy + wh / 2 + .6)], scale((245, 240, 230), k))
    # floor: wooden planks converging to a vanishing point
    floor = rng.choice([(165, 115, 75), (190, 150, 105), (140, 95, 65)])

    def fl(x, y):
        t = (y - y0) / (H - y0)
        vx = W / 2
        u = (x - vx) / (t + .05)
        plank = int(u / (W * .06)) % 2
        n = fbm(u * .02, y * .3, 3)
        return scale(floor, k * ((.94 + .06 * plank) * (.92 + .12 * n) * (.82 + .25 * t)))
    cv.rows(y0, H, fl)
    cv.rows(y0 - H * .015, y0 + 1, lambda x, y: scale((245, 240, 232), k * .9))
    if kind in ("kitchen", "bathroom"):
        # rule: kitchens and bathrooms get a tiled wall band and a tiled floor
        tb = y0 * .55
        cv.rows(tb, y0 - H * .015, lambda x, y: scale((240, 242, 240) if kind == "bathroom" else (235, 225, 205), k * (.86 if (int(x / (W * .06)) + int(y / (W * .06))) % 2 else .97)))
        cv.rows(y0, H, lambda x, y: scale((210, 210, 215) if kind == "bathroom" else (180, 150, 120), k * (.8 + .2 * (((int((x - W / 2) / ((y - y0) / (H - y0) + .05) / (W * .08))) + int((y - y0) / (H * .05))) % 2)) * (.85 + .25 * (y - y0) / (H - y0))))
    if kind == "kitchen":
        # upper cabinets + counter line on the back wall
        cab = scale(rng.choice([(150, 175, 160), (235, 232, 225), (170, 120, 85)]), k)
        cv.rows(0, y0 * .32, lambda x, y: scale(cab, .9 + .1 * ((int(x / (W * .2))) % 2)))
        for i in range(6):
            cv.rows(y0 * .32 - 1, y0 * .32, lambda x, y: scale(cab, .6))
        cv.rows(y0 * .78, y0 * .82, lambda x, y: scale((120, 110, 100), k))
        cv.rows(y0 * .82, y0 - H * .015, lambda x, y: scale(cab, .8 + .1 * ((int(x / (W * .16))) % 2)))
    if kind == "bedroom":
        # wallpaper stripes
        for i in range(0, W, max(2, int(W * .08))):
            cv.poly([(i, 0), (i + W * .02, 0), (i + W * .02, y0 - H * .015), (i, y0 - H * .015)], scale(wall, k * .93))
    if kind == "office":
        # a shelf with book spines on the wall
        sy = y0 * .3
        cv.rows(sy, sy + H * .015, lambda x, y: scale((120, 85, 60), k))
        x = W * .05
        while x < W * .4:
            bw = W * rng.uniform(.015, .03)
            col = rng.choice([(170, 50, 50), (50, 90, 160), (60, 130, 70), (200, 160, 60), (110, 70, 140)])
            cv.poly([(x, sy), (x + bw, sy), (x + bw, sy - H * rng.uniform(.06, .09)), (x, sy - H * rng.uniform(.06, .09))], scale(col, k))
            x += bw + 1
    ctx.L.ambient += .05
    trace.append("scene: %s room -> wall with window, floor in perspective" % kind)


def table(cv, ctx, scene, rng, trace):
    W, H, y0, L = cv.w, cv.h, ctx.y0, ctx.L
    ctx.haze_color = (205, 200, 195)
    wall = rng.choice(WALLS)
    night = scene["time"] == "night"
    k = .6 if night else 1.0
    cv.rows(0, y0, lambda x, y: scale(wall, k * (.93 + .07 * (y / y0) + .03 * (fbm(x * .05 * 128 / W, y * .05 * 128 / W, 13) - .5))))
    # rule: a chair-rail line on the wall gives the back plane structure without competing with the subject
    cv.rows(y0 * .62, y0 * .62 + max(1, H * .012), lambda x, y: scale(wall, k * .82))
    wood = rng.choice([(176, 124, 80), (196, 150, 104), (150, 100, 66), (130, 85, 58)])  # rule: no pale wood, silver must contrast
    # rule: the back wall carries one quiet feature (window with sky, or a framed picture) for depth and light
    if EXP_TABLE:
        top, hor = sky_colors(scene)
        if rng.random() < .55:
            wx = W * (.62 if ctx.sun[0] > W / 2 else .12)
            ww, wh, wy = W * .26, y0 * .5, y0 * .14
            cv.poly([(wx - 2, wy - 2), (wx + ww + 2, wy - 2), (wx + ww + 2, wy + wh + 2), (wx - 2, wy + wh + 2)], scale((245, 240, 230), k))
            cv.poly([(wx, wy), (wx + ww, wy), (wx + ww, wy + wh), (wx, wy + wh)], lambda x, y: scale(mix(top, hor, (y - wy) / wh), k))
            cv.poly([(wx + ww / 2 - .6, wy), (wx + ww / 2 + .6, wy), (wx + ww / 2 + .6, wy + wh), (wx + ww / 2 - .6, wy + wh)], scale((245, 240, 230), k))
            # sill + soft light falling onto the table under the window
            cv.poly([(wx - 3, wy + wh + 2), (wx + ww + 3, wy + wh + 2), (wx + ww + 3, wy + wh + 4), (wx - 3, wy + wh + 4)], scale((235, 228, 215), k))
        else:
            fx = W * (.15 if ctx.sun[0] > W / 2 else .62)
            fw, fh, fy = W * .22, y0 * .42, y0 * .18
            cv.poly([(fx - 2, fy - 2), (fx + fw + 2, fy - 2), (fx + fw + 2, fy + fh + 2), (fx - 2, fy + fh + 2)], scale((90, 60, 40), k))
            pal = rng.choice([((235, 200, 120), (120, 160, 200)), ((200, 120, 110), (240, 220, 180)), ((120, 170, 130), (230, 230, 210))])
            cv.poly([(fx, fy), (fx + fw, fy), (fx + fw, fy + fh), (fx, fy + fh)], lambda x, y: scale(mix(pal[1], pal[0], (y - fy) / fh), k))
            cv.ellipse(fx + fw * .65, fy + fh * .35, fw * .14, fw * .14, scale((250, 240, 200), k))
            cv.poly([(fx, fy + fh), (fx + fw * .4, fy + fh * .55), (fx + fw * .7, fy + fh * .8), (fx + fw, fy + fh * .6), (fx + fw, fy + fh)], scale(mix(pal[0], (60, 90, 60), .6), k))
        if rng.random() < .3:
            # gingham tablecloth instead of bare wood
            cloth = rng.choice([(200, 60, 60), (70, 110, 180), (90, 150, 90)])
            def tc(x, y):
                t = (y - y0) / (H - y0)
                u = (x - W / 2) / (t + .2)
                a = int(u / (W * .07)) % 2
                b = int((y - y0) / ((H - y0) * .07 * (t + .3))) % 2
                c = mix((246, 244, 238), cloth, .5 * (a + b))
                return scale(c, k * (.88 + .14 * t))
            cv.rows(y0, H, tc)
            cv.rows(y0, y0 + max(1, H * .01), lambda x, y: scale((250, 248, 244), k))
            trace.append("scene: tabletop -> gingham tablecloth")
            return

    def tb(x, y):
        t = (y - y0) / (H - y0)
        vx = W / 2
        u = (x - vx) / (t + .2)
        grain = fbm(u * .03, y * .02 * 128 / H, 7)
        stripe = .5 + .5 * math.sin(u * .05 + grain * 6)
        return scale(wood, k * (.86 + .06 * stripe + .16 * t))
    cv.rows(y0, H, tb)
    cv.rows(y0, y0 + max(1, H * .01), lambda x, y: scale(wood, k * 1.15))
    trace.append("scene: tabletop -> wall, wooden table surface")


def starfield(cv, ctx, rng, y1, density=1.0):
    W, H = cv.w, cv.h
    u = H / 128.0
    for _ in range(int(W * y1 / (90 * u * u) * density)):
        x, y = rng.uniform(0, W), rng.uniform(0, y1)
        r = rng.choice([.5, .5, .6, .9]) * u
        c = rng.choice([(255, 255, 240), (200, 220, 255), (255, 230, 200)])
        cv.ellipse(x, y, r, r, c, alpha=rng.uniform(.4, 1))


def space(cv, ctx, scene, rng, trace):
    W, H, y0, L = cv.w, cv.h, ctx.y0, ctx.L
    ctx.haze_color = (40, 40, 80)
    cv.rows(0, H, lambda x, y: mix((8, 6, 28), (30, 18, 60), fbm(x * .02 * 128 / H, y * .02 * 128 / H, 41) * 1.2))
    # rule: space gets a nebula wash, stars, and a big ringed planet in a corner
    for _ in range(3):
        cx, cy, r = rng.uniform(0, W), rng.uniform(0, H * .6), rng.uniform(.2, .4) * W
        col = rng.choice([(120, 50, 140), (40, 80, 150), (150, 60, 90)])
        cv.ellipse(cx, cy, r, r * .6, col, alpha=.12)
    starfield(cv, ctx, rng, H, 1.4)
    px_, py_ = (W * .8 if ctx.sun[0] > W / 2 else W * .2), H * .22
    pr = W * .13
    lit_ellipse(cv, L, px_, py_, pr, pr, rng.choice([(210, 140, 90), (120, 160, 210), (190, 170, 120)]))
    cv.ellipse(px_, py_, pr * 1.9, pr * .35, (230, 210, 170), rot=-.3, alpha=.45)
    # a distant planet surface curve at the bottom
    cv.ellipse(W / 2, H + W * .55 - (H - y0) * .55, W * 1.1, W * .6, lambda x, y: mix((70, 110, 170), (30, 50, 90), (y - y0) / (H - y0)))
    trace.append("scene: space -> nebula, stars, ringed planet, planet horizon")


def moon(cv, ctx, scene, rng, trace):
    W, H, y0, L = cv.w, cv.h, ctx.y0, ctx.L
    ctx.haze_color = (60, 60, 70)
    cv.rows(0, y0 + 2, lambda x, y: (6, 6, 14))
    starfield(cv, ctx, rng, y0, 1.0)
    # rule: on the moon, the earth hangs in the black sky
    ex, ey, er = W * (.22 if ctx.sun[0] > W / 2 else .78), y0 * .3, W * .08
    lit_ellipse(cv, L, ex, ey, er, er, (60, 110, 200))
    for _ in range(4):
        cv.ellipse(ex + rng.uniform(-.5, .5) * er, ey + rng.uniform(-.5, .5) * er, er * .35, er * .2, (70, 150, 70), alpha=.8)
    hills(cv, ctx, rng, (150, 150, 155), layers=((-.02, .03, 0),))
    ground_plane(cv, ctx, (105, 105, 110), (175, 175, 178), seed=51, grain=.45)
    u = H / 128
    for _ in range(14):   # craters
        cx, cy = rng.uniform(0, W), rng.uniform(y0 + 4 * u, H)
        t = (cy - y0) / (H - y0)
        r = (2 + 7 * t) * u * rng.uniform(.6, 1.2)
        cv.ellipse(cx, cy, r, r * .35, (85, 85, 92))
        cv.ellipse(cx, cy - r * .06, r * .8, r * .25, (120, 120, 126))
    trace.append("scene: moon -> black sky, earth, grey cratered ground")


def underwater(cv, ctx, scene, rng, trace):
    W, H, y0, L = cv.w, cv.h, ctx.y0, ctx.L
    ctx.haze_color = (40, 120, 150)
    cv.rows(0, H, lambda x, y: mix((70, 180, 200), (15, 55, 110), (y / H) ** .8))
    u = H / 128
    # rule: light rays fan down from the surface
    for k in range(6):
        x0 = rng.uniform(0, W)
        cv.poly([(x0, 0), (x0 + W * .06, 0), (x0 + W * .2, H * .8), (x0 + W * .08, H * .8)], (200, 240, 250), alpha=.07)
    ground_plane(cv, ctx, (175, 155, 110), (210, 195, 150), seed=61)
    for _ in range(9):   # seaweed + coral
        x = rng.uniform(0, W)
        yb = rng.uniform(y0 + 6 * u, H)
        t = (yb - y0) / (H - y0)
        hgt = (8 + 22 * t) * u
        if rng.random() < .6:
            pts = [(x + math.sin(i * .9) * 2 * u, yb - hgt * i / 6) for i in range(7)]
            for i in range(6):
                cv.capsule(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], (1.2 + t) * u, (40, 130, 70))
        else:
            col = rng.choice([(240, 110, 120), (250, 160, 80), (190, 90, 190)])
            for k in range(5):
                a = -math.pi / 2 + (k - 2) * .4
                cv.capsule(x, yb, x + math.cos(a) * hgt * .5, yb + math.sin(a) * hgt * .6, (1 + t) * u, col)
    for _ in range(25):   # bubbles
        r = rng.uniform(.5, 1.5) * u
        cv.ellipse(rng.uniform(0, W), rng.uniform(0, H * .9), r, r, (220, 245, 255), alpha=.5)
    trace.append("scene: underwater -> light rays, sand, seaweed, coral, bubbles")


def savanna(cv, ctx, scene, rng, trace):
    draw_sky(cv, ctx, scene, rng, trace)
    W, H, y0, L = cv.w, cv.h, ctx.y0, ctx.L
    hills(cv, ctx, rng, (190, 160, 100), layers=((-.02, .02, .45),))
    ground_plane(cv, ctx, (175, 140, 70), (220, 190, 110), seed=71)
    # rule: savanna = golden grass + a flat-topped acacia on the horizon
    ax = W * (.75 if ctx.sun[0] < W / 2 else .25)
    h = H * .14
    col = L.ground(mix((70, 90, 40), ctx.haze_color, .35))
    cv.capsule(ax, y0 + 1, ax + 1, y0 - h * .6, h * .04, L.ground(mix((80, 60, 40), ctx.haze_color, .35)))
    cv.ellipse(ax, y0 - h * .7, h * .7, h * .16, col)
    cv.ellipse(ax - h * .3, y0 - h * .62, h * .35, h * .1, col)
    trace.append("scene: savanna -> golden grass, acacia")


def studio(cv, ctx, scene, rng, trace):
    """Seamless studio backdrop (cyclorama): one soft colour curving from wall to floor."""
    W, H, y0, L = cv.w, cv.h, ctx.y0, ctx.L
    base = rng.choice([(222, 224, 230), (236, 228, 214), (210, 222, 232), (228, 216, 222)])
    ctx.haze_color = base
    night = scene["time"] == "night"
    k = .45 if night else 1.0

    def f(x, y):
        t = (y - y0) / (H - y0) if y > y0 else -((y0 - y) / y0)
        # rule: the backdrop darkens slightly toward the top and brightens where the floor meets the light
        v = .9 + .08 * (1 + t) if t < 0 else .98 - .1 * t
        return scale(base, k * v)
    cv.rows(0, H, f)
    trace.append("scene: studio -> seamless backdrop")


def kitchen(cv, ctx, scene, rng, trace):
    room(cv, ctx, scene, rng, trace, kind="kitchen")


def bathroom(cv, ctx, scene, rng, trace):
    room(cv, ctx, scene, rng, trace, kind="bathroom")


def bedroom(cv, ctx, scene, rng, trace):
    room(cv, ctx, scene, rng, trace, kind="bedroom")


def office(cv, ctx, scene, rng, trace):
    room(cv, ctx, scene, rng, trace, kind="office")


SCENES = {"studio": studio, "space": space, "moon": moon, "underwater": underwater, "savanna": savanna, "kitchen": kitchen,
          "bathroom": bathroom, "bedroom": bedroom, "office": office, "field": field, "mountains": mountains, "forest": forest, "snow": snow, "desert": desert, "beach": beach,
          "water": water, "street": street, "sky": sky, "room": room, "table": table}


def features(cv, ctx, scene, rng, trace):
    """Scenery features named in the prompt, drawn after the setting and before objects."""
    W, H, y0, L = cv.w, cv.h, ctx.y0, ctx.L
    u = H / 128.0
    fs = scene.get("features", [])
    if "rainbow" in fs:
        # rule: a rainbow is six concentric translucent arcs rising from the horizon
        cx, r0 = W * (.5 + (.15 if ctx.sun[0] < W / 2 else -.15)), W * .5
        cols = [(230, 60, 60), (240, 150, 50), (245, 225, 70), (80, 190, 90), (70, 120, 220), (140, 80, 200)]
        for k, c in enumerate(cols):
            r = r0 - k * 2.2 * u
            ro, ri = r, r - 2.2 * u

            def inside(x, y, ro=ro, ri=ri):
                d = math.hypot(x - cx, (y - y0) * 1.0)
                return ri <= d <= ro and y < y0
            cv.fill(inside, (cx - ro, y0 - ro, cx + ro, y0), c, .55)
    if "aurora" in fs:
        for k in range(3):
            base = y0 * (.25 + .12 * k)
            for x in range(0, W):
                yy = base + math.sin(x / W * 6 + k) * H * .04
                cv.poly([(x, yy), (x + 1, yy), (x + 1, yy + H * .12), (x, yy + H * .12)], (90, 240, 160) if k != 1 else (150, 120, 240), alpha=.12)
    if "meteor" in fs:
        x, y = W * .7, y0 * .15
        cv.capsule(x, y, x - W * .3, y + y0 * .2, .8 * u, (255, 250, 220), alpha=.7)
        cv.ellipse(x, y, 1.5 * u, 1.5 * u, (255, 255, 240))
    if "fireworks" in fs:
        for _ in range(3):
            cx, cy = rng.uniform(.15, .85) * W, rng.uniform(.15, .45) * y0
            col = rng.choice([(255, 90, 90), (90, 200, 255), (255, 220, 90), (200, 120, 255)])
            for a in range(14):
                ang = a * math.pi * 2 / 14
                cv.capsule(cx, cy, cx + math.cos(ang) * 8 * u, cy + math.sin(ang) * 8 * u, .45 * u, col, alpha=.85)
    if "lightning" in fs:
        x, y = rng.uniform(.3, .7) * W, 0
        while y < y0 * .9:
            nx, ny = x + rng.uniform(-4, 4) * u, y + rng.uniform(4, 8) * u
            cv.capsule(x, y, nx, ny, .6 * u, (255, 255, 230))
            x, y = nx, ny
    if "clouds" in fs and scene["place"] not in ("room", "table", "kitchen", "bathroom", "bedroom", "office", "studio", "space", "underwater"):
        for _ in range(4):
            cx, cy = rng.uniform(.05, .95) * W, rng.uniform(.1, .6) * y0
            s = rng.uniform(.6, 1.1) * H / 384
            for k in range(5):
                lit_ellipse(cv, L, cx + k * 14 * s - 28 * s, cy - (8 * s if k in (1, 2) else 0), 20 * s, 13 * s, (238, 242, 250), alpha=.97)
    if "river" in fs and scene["place"] in ("field", "forest", "mountains", "savanna", "snow", "desert"):
        # rule: a river winds from the horizon to the bottom edge, widening with nearness
        top, hor = sky_colors(scene)
        pts_l, pts_r = [], []
        for k in range(0, 41):
            t = k / 40
            yy = y0 + 1 + (H - y0) * t
            cx = W * (.5 + .22 * math.sin(t * 3.2 + 1))
            half = W * (.01 + .2 * t * t)
            pts_l.append((cx - half, yy))
            pts_r.append((cx + half, yy))
        cv.poly(pts_l + pts_r[::-1], lambda x, y: L.ground(mix(mix(hor, (60, 120, 170), .5), (40, 95, 150), (y - y0) / (H - y0))))
        for _ in range(25):
            t = rng.random()
            yy = y0 + (H - y0) * t
            cx = W * (.5 + .22 * math.sin(t * 3.2 + 1))
            cv.capsule(cx - W * .05 * t, yy, cx + W * .03 * t, yy, .35 * u, (220, 240, 250), alpha=.5)
    if "path" in fs and scene["place"] in ("field", "forest", "mountains", "savanna", "snow", "desert"):
        pts_l, pts_r = [], []
        for k in range(0, 31):
            t = k / 30
            yy = y0 + 1 + (H - y0) * t
            cx = W * (.55 - .1 * math.sin(t * 2.5))
            half = W * (.005 + .16 * t)
            pts_l.append((cx - half, yy))
            pts_r.append((cx + half, yy))
        cv.poly(pts_l + pts_r[::-1], lambda x, y: L.ground(mix((200, 175, 130), (165, 135, 95), fbm(x * .1 * 128 / H, y * .1 * 128 / H, 4))))


def weather(cv, ctx, scene, rng, trace):
    W, H = cv.w, cv.h
    u = H / 128
    if scene["place"] == "snow" or scene.get("weather") == "snow":
        for _ in range(int(W * H / (500 * u * u))):
            r = rng.choice([.5, .6, .8, 1.0]) * u
            cv.ellipse(rng.uniform(0, W), rng.uniform(0, H), r, r, (255, 255, 255), alpha=rng.uniform(.5, .9))
        trace.append("scene: falling snow")
    if scene.get("weather") == "rain":
        for _ in range(int(W * H / (250 * u * u))):
            x, y = rng.uniform(0, W), rng.uniform(0, H)
            cv.capsule(x, y, x - 1.2 * u, y + 4 * u, .3 * u, (200, 210, 230), alpha=.45)
        trace.append("scene: rain streaks")
    if scene.get("weather") == "fog":
        y0 = ctx.y0
        for y in range(H):
            a = max(0, .55 - abs(y - y0) / H * 1.2)
            row = cv.px[y]
            for x in range(W):
                p = row[x]
                for i in range(3):
                    p[i] += (215 - p[i]) * a
        trace.append("scene: fog band at the horizon")
