"""Settings: each draws sky/ground/background for one kind of place. Horizon fractions per setting."""
import math
from .shading import mix, scale, fbm, lit_ellipse, lit_capsule

HORIZON = {"field": .5, "beach": .48, "snow": .5, "table": .4, "room": .52, "street": .5, "sky": .84,
           "water": .5, "mountains": .55, "forest": .5, "desert": .52}
INDOOR = {"table", "room"}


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
        cv.ellipse(sx, sy, H * .15, H * .15, sun_c, alpha=.16)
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
        col = L.ground(mix(rng.choice([(150, 140, 135), (170, 150, 130), (120, 125, 140), (185, 170, 150)]), ctx.haze_color, .35))
        cv.poly([(x, y0 + 1), (x + bw, y0 + 1), (x + bw, y0 - bh), (x, y0 - bh)], col)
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


def room(cv, ctx, scene, rng, trace):
    W, H, y0, L = cv.w, cv.h, ctx.y0, ctx.L
    ctx.haze_color = (200, 195, 190)
    wall = rng.choice(WALLS)
    night = scene["time"] == "night"
    k = .55 if night else 1.0
    cv.rows(0, y0, lambda x, y: scale(mix(wall, scale(wall, .85), y / y0 * .6), k * (1 - .1 * ((x / W - .5) ** 2) * 4)))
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
        return scale(floor, k * ((.9 + .12 * plank) * (.85 + .25 * n) * (.8 + .3 * t)))
    cv.rows(y0, H, fl)
    cv.rows(y0 - H * .015, y0 + 1, lambda x, y: scale((245, 240, 232), k * .9))
    ctx.L.ambient += .05
    trace.append("scene: room -> wall with window, plank floor in perspective")


def table(cv, ctx, scene, rng, trace):
    W, H, y0, L = cv.w, cv.h, ctx.y0, ctx.L
    ctx.haze_color = (205, 200, 195)
    wall = rng.choice(WALLS)
    night = scene["time"] == "night"
    k = .6 if night else 1.0
    cv.rows(0, y0, lambda x, y: scale(mix(scale(wall, .92), wall, y / y0), k * (1 - .15 * ((x / W - .5) ** 2) * 4)))
    # rule: a chair-rail line on the wall gives the back plane structure without competing with the subject
    cv.rows(y0 * .62, y0 * .62 + max(1, H * .012), lambda x, y: scale(wall, k * .82))
    wood = rng.choice([(176, 124, 80), (196, 150, 104), (150, 100, 66), (130, 85, 58)])  # rule: no pale wood, silver must contrast

    def tb(x, y):
        t = (y - y0) / (H - y0)
        vx = W / 2
        u = (x - vx) / (t + .2)
        grain = fbm(u * .03, y * .02 * 128 / H, 7)
        stripe = .5 + .5 * math.sin(u * .05 + grain * 6)
        return scale(wood, k * (.82 + .1 * stripe + .18 * t))
    cv.rows(y0, H, tb)
    cv.rows(y0, y0 + max(1, H * .01), lambda x, y: scale(wood, k * 1.15))
    trace.append("scene: tabletop -> wall, wooden table surface")


SCENES = {"field": field, "mountains": mountains, "forest": forest, "snow": snow, "desert": desert, "beach": beach,
          "water": water, "street": street, "sky": sky, "room": room, "table": table}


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
