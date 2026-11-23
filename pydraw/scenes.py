"""Settings: each draws sky/ground/background for one kind of place. Horizon fractions per setting."""
import math, os
EXP_TABLE = os.environ.get("PYDRAW_EXP", "").find("table=0") < 0
from .shading import mix, scale, fbm, lit_ellipse, lit_capsule

HORIZON = {"court": .42, "studio": .58, "space": .62, "moon": .58, "underwater": .55, "savanna": .52, "kitchen": .45, "bathroom": .5,
           "bedroom": .52, "office": .5, "field": .5, "beach": .48, "snow": .5, "table": .4, "room": .52, "street": .5, "sky": .84,
           "water": .5, "mountains": .55, "forest": .5, "desert": .52}
INDOOR = {"studio", "table", "room", "kitchen", "bathroom", "bedroom", "office"}


def sky_colors(scene):
    t, p, w = scene["time"], scene["place"], scene.get("weather")
    if t == "night":
        return (12, 16, 46), (46, 58, 108)
    if t == "sunset":
        return (58, 56, 130), (255, 178, 104)
    if p == "snow" or w in ("rain", "fog"):
        return (140, 152, 172), (205, 212, 222)
    if p == "desert":
        return (88, 154, 228), (238, 228, 204)
    return (74, 136, 220), (196, 224, 242)


def sky_at(scene, y, y0):
    """Sky colour at row y (shared by draw_sky, windows and cloud edge tests)."""
    top, hor = sky_colors(scene)
    if scene["time"] == "sunset":
        # rule: sunset sky = indigo -> rose -> amber, three stops
        mid = (232, 120, 120)
        k = y / (y0 * .62)
        return mix(top, mid, k) if k < 1 else mix(mid, hor, (y - y0 * .62) / (y0 * .38))
    if scene["time"] == "night":
        return mix(top, hor, (max(0, y) / y0) ** 1.8)
    return mix(top, hor, (max(0, y) / y0) ** 1.3)


def water_colors(scene):
    """(far, near) water colours: water mirrors the sky, so sunset water is rose/violet and night water is ink blue."""
    t = scene["time"]
    if t == "sunset":
        return (226, 140, 120), (78, 62, 112)
    if t == "night":
        return (42, 52, 98), (16, 22, 50)
    top, hor = sky_colors(scene)
    return mix(hor, (40, 100, 150), .5), (25, 70, 120)


def glint(scene):
    return {"day": (240, 250, 255), "sunset": (255, 214, 150), "night": (210, 220, 255)}[scene["time"]]


def cloud_palette(scene):
    """rule: clouds are three flat tones (light rim, body, shadowed belly) tinted by the time of day."""
    t, w = scene["time"], scene.get("weather")
    if w == "rain" or (scene["place"] == "snow" and t == "day") or w == "fog":
        return (205, 208, 216), (178, 183, 196), (140, 146, 162)
    if t == "sunset":
        return (255, 222, 170), (246, 170, 150), (170, 110, 145)
    if t == "night":
        return (100, 110, 158), (62, 72, 116), (38, 44, 84)
    return (255, 255, 255), (238, 243, 251), (184, 204, 232)


def cumulus(cv, ctx, cx, cy, wid, rng, pal, alpha=1.0):
    """Flat-bottomed pixel-art cumulus: a few overlapping puffs, lit rim toward the sun, shaded belly."""
    hi, body, shade = pal
    # rule: a cumulus = a low row of small puffs (flat base) + one to three taller puffs stacked off-centre
    puffs = []
    n = rng.randint(4, 6)
    for i in range(n):
        t = (i + .5) / n
        r = wid * rng.uniform(.09, .13)
        puffs.append((cx + (t - .5) * wid * .85, cy - r * .5, r))
    k = rng.randint(1, 3)
    c0 = rng.uniform(-.15, .15)
    for j in range(k):
        r = wid * rng.uniform(.14, .2) * (1 - .2 * j)
        puffs.append((cx + (c0 + (j - (k - 1) / 2) * .22) * wid, cy - wid * .1 - r * .6, r))
    bottom = cy + wid * .02
    def inside(x, y, ox=0.0, oy=0.0):
        x, y = x + ox, y + oy
        if y > bottom:
            return False
        for (px_, py_, r) in puffs:
            if (x - px_) ** 2 + (y - py_) ** 2 <= r * r:
                return True
        return False
    bb = (cx - wid * .7, cy - wid * .6, cx + wid * .7, bottom + 1)
    u = cv.h / 128.0
    sd = 1 if ctx.sun[0] > cx else -1
    cv.fill(inside, bb, shade, alpha)
    belly = max(1.0, wid * .09)
    cv.fill(lambda x, y: inside(x, y) and y < bottom - belly and inside(x, y + belly * .6), bb, body, alpha)
    cv.fill(lambda x, y: inside(x, y) and y < bottom - belly and not inside(x, y, sd * 1.4 * u, -1.4 * u), bb, hi, alpha)


def draw_sky(cv, ctx, scene, rng, trace):
    W, H, y0 = cv.w, cv.h, ctx.y0
    top, hor = sky_colors(scene)
    ctx.haze_color = hor
    cv.rows(0, y0 + 2, lambda x, y: sky_at(scene, y, y0))
    sx, sy = ctx.sun
    u = H / 128.0
    night = scene["time"] == "night"
    overcast = scene["place"] == "snow" or scene.get("weather") in ("rain", "fog")
    if night:
        # rule: night stars = many faint 1px dots + a few bright 4-point twinklers, thinning toward the horizon
        for _ in range(int(W * y0 / (160 * u * u))):
            x, y = rng.uniform(0, W), y0 * rng.random() ** 1.6 * .85
            cv.ellipse(x, y, .5 * u, .5 * u, (235, 238, 255), alpha=rng.uniform(.35, .9))
        for _ in range(max(2, int(W / (40 * u)))):
            x, y = rng.uniform(0, W), rng.uniform(0, y0 * .55)
            cv.capsule(x - 1.2 * u, y, x + 1.2 * u, y, .5 * u, (255, 250, 225), alpha=.8)
            cv.capsule(x, y - 1.2 * u, x, y + 1.2 * u, .5 * u, (255, 250, 225), alpha=.8)
        # rule: a faint glow band on the horizon keeps the night from being one flat colour
        cv.rows(y0 - H * .06, y0 + 2, lambda x, y: mix(sky_at(scene, y, y0), (90, 96, 150), .25 * (1 - (y0 - y) / (H * .06))))
        for r, a in ((.11, .06), (.08, .1)):
            cv.ellipse(sx, sy, H * r, H * r, (225, 232, 255), alpha=a)
        lit_ellipse(cv, ctx.L, sx, sy, H * .045, H * .045, (248, 246, 228))
        cv.ellipse(sx + H * .022, sy - H * .012, H * .04, H * .04, sky_at(scene, sy, y0))
        trace.append("scene: night sky -> stars + crescent moon")
    elif not overcast:
        sun_c = (255, 246, 205) if scene["time"] == "day" else (255, 214, 140)
        # rule: the sun's glow is several faint rings, not one hard halo
        for r, a in ((.2, .05), (.15, .07), (.11, .1), (.085, .14)):
            cv.ellipse(sx, sy, H * r, H * r, sun_c, alpha=a)
        cv.ellipse(sx, sy, H * .065, H * .065, sun_c)
        if scene["time"] == "sunset":
            # rule: a low sunset sun is cut by thin horizontal haze bands
            for k in range(3):
                yy = sy + H * (.012 + .02 * k)
                cv.poly([(sx - H * .07, yy), (sx + H * .07, yy), (sx + H * .07, yy + max(1, H * .007 * (k + 1))), (sx - H * .07, yy + max(1, H * .007 * (k + 1)))],
                        sky_at(scene, yy, y0), alpha=.75)
    pal = cloud_palette(scene)
    # rule: thin stratus streaks low on the horizon give the sky depth without adding shapes
    if scene["place"] not in ("desert",):
        for _ in range(rng.randint(2, 4)):
            yy = y0 - rng.uniform(.04, .2) * y0
            xx = rng.uniform(-.1, .9) * W
            ln = rng.uniform(.15, .35) * W
            cv.capsule(xx, yy, xx + ln, yy, max(.6, .7 * u), pal[1], alpha=.45)
    n_cl = rng.randint(1, 3) if scene["place"] not in ("desert",) else 0
    if scene["place"] == "sky":
        n_cl = 4
    if scene.get("weather") in ("rain",):
        n_cl = 6
    placed = []
    for _ in range(n_cl):
        for _try in range(8):
            wid = rng.uniform(.22, .36) * W * (1.25 if scene["place"] == "sky" else 1)
            cx = rng.uniform(.08, .92) * W
            cy = rng.uniform(.14, .5) * y0 if scene["place"] != "sky" else rng.uniform(.12, .85) * y0
            # rule: clouds don't sit on the sun/moon or on each other
            if abs(cx - sx) < wid * .7 + H * .06 and abs(cy - sy) < H * .12:
                continue
            if any(abs(cx - a) < (wid + b) * .55 and abs(cy - c) < H * .1 for a, c, b in placed):
                continue
            placed.append((cx, cy, wid))
            cumulus(cv, ctx, cx, cy, wid, rng, pal)
            break


def hills(cv, ctx, rng, color, layers=((-.05, .045, .55), (-.012, .03, .3)), ridge=True):
    W, H, y0, L = cv.w, cv.h, ctx.y0, ctx.L
    u = H / 128.0
    for by, amp, hz in layers:
        col = L.ground(mix(color, ctx.haze_color, hz))
        ph = rng.uniform(0, 6)
        pts = [(x, y0 + by * H - amp * H * math.sin(x / W * 4.6 + ph) - amp * H * .5 * math.sin(x / W * 11.9 + 1 + ph))
               for x in range(0, W + 4, max(1, W // 64))]
        # rule: each hill layer is a flat tone that darkens slightly toward its base (no noisy texture)
        top_y = min(p[1] for p in pts)
        cv.poly(pts + [(W, H), (0, H)], lambda x, y, col=col, top_y=top_y: scale(col, 1.04 - .1 * min(1, (y - top_y) / (H * .12))))
        if ridge:
            # rule: a 1px lighter rim along every ridge separates layers like classic pixel-art parallax
            rim = mix(col, ctx.haze_color, .35)
            cv.poly(pts + [(p[0], p[1] + max(1, u)) for p in pts[::-1]], rim, alpha=.8)


def ground_plane(cv, ctx, near, far, seed=9, grain=.35, freq=1.0):
    W, H, y0, L = cv.w, cv.h, ctx.y0, ctx.L
    f = 128.0 / H * freq

    def gnd(x, y):
        t = (y - y0) / (H - y0)
        # rule: ground texture = broad soft patches stretched by perspective, not per-pixel speckle
        n = fbm(x * .03 * f * 3 / (t + .35), y * .09 * f * 3 / (t + .35), seed)
        return L.ground(mix(far, near, t * .85 + (n - .5) * grain * 1.4))
    cv.poly([(0, y0 + 1), (W, y0 - 1), (W, H), (0, H)], gnd)


def treeline(cv, ctx, rng, color, base_y, height, hz):
    """A continuous hazy band of rounded canopy bumps on the horizon (reads as distant woods, not countable trees)."""
    W, H, L = cv.w, cv.h, ctx.L
    col = L.ground(mix(color, ctx.haze_color, hz))
    pts = []
    ph = rng.uniform(0, 6)
    for x in range(-2, W + 3):
        # rule: overlapping bump frequencies so no single crown stands out as a tree
        b = abs(math.sin(x / W * 23 + ph)) * .55 + abs(math.sin(x / W * 41 + ph * 2)) * .45
        pts.append((x, base_y - height * (.45 + .55 * b)))
    cv.poly(pts + [(W + 3, base_y + 2), (-2, base_y + 2)], col)


def field(cv, ctx, scene, rng, trace):
    draw_sky(cv, ctx, scene, rng, trace)
    W, H, y0 = cv.w, cv.h, ctx.y0
    autumn = scene.get("season") == "autumn"
    g = (150, 140, 70) if autumn else (95, 150, 80)
    # rule: three hill layers, bluer and paler with distance (atmospheric perspective)
    hills(cv, ctx, rng, mix(g, (70, 110, 150), .3), layers=((-.08, .05, .42),))
    treeline(cv, ctx, rng, (160, 110, 50) if autumn else (45, 95, 60), y0 - H * .045, H * .03, .3)
    hills(cv, ctx, rng, g, layers=((-.022, .022, .2), (-.006, .016, .06)))
    ground_plane(cv, ctx, (60, 112, 46) if not autumn else (120, 110, 50), (125, 180, 84) if not autumn else (175, 160, 80), grain=.25)
    trace.append("scene: field -> sky, layered hills, distant woods, grass")


def mountains(cv, ctx, scene, rng, trace):
    draw_sky(cv, ctx, scene, rng, trace)
    W, H, y0, L = cv.w, cv.h, ctx.y0, ctx.L
    sd = 1 if ctx.sun[0] < W / 2 else -1      # shadow side (+1 = right faces are in shade)
    for layer, (amp, hz) in enumerate(((.38, .55), (.26, .32))):
        peaks = []
        x = -W * .1
        while x < W * 1.1:
            peaks.append((x, y0 - H * amp * rng.uniform(.55, 1.0)))
            x += W * rng.uniform(.18, .32)
        pts, valleys = [], []
        for i in range(len(peaks) - 1):
            (xa, ya), (xb, yb) = peaks[i], peaks[i + 1]
            pts.append((xa, ya))
            v = ((xa + xb) / 2, max(ya, yb) + H * .08)
            valleys.append(v)
            pts.append(v)
        pts.append(peaks[-1])
        rock = L.ground(mix((105, 100, 125), ctx.haze_color, hz))
        cv.poly(pts + [(W * 1.1, y0 + 2), (-W * .1, y0 + 2)], rock)
        # rule: every peak has a lit face and a shaded face (one light source), which is what makes ranges read as 3D
        shade = L.ground(mix((70, 68, 100), ctx.haze_color, hz))
        for i, (px_, py_) in enumerate(peaks):
            j = i if sd > 0 else i - 1
            if 0 <= j < len(valleys):
                vx_, vy_ = valleys[j]
                cv.poly([(px_, py_), (vx_, vy_), (vx_, y0 + 2), (px_ + (vx_ - px_) * .25, y0 + 2)], shade)
        snow_c = L.ground(mix((245, 248, 252), ctx.haze_color, hz * .6))
        snow_s = L.ground(mix((190, 200, 225), ctx.haze_color, hz * .6))
        for (px_, py_) in peaks:   # rule: snowcaps on the upper third of every peak, shaded on the same side as the rock
            sh = H * amp * .25
            cap = [(px_, py_), (px_ + sh * .7, py_ + sh), (px_ + sh * .3, py_ + sh * .75), (px_ + sh * .05, py_ + sh * 1.0),
                   (px_ - sh * .3, py_ + sh * .8), (px_ - sh * .7, py_ + sh)]
            cv.poly(cap, snow_c)
            half = [(px_, py_), (px_ + sd * sh * .7, py_ + sh), (px_ + sd * sh * .3, py_ + sh * .78), (px_ + sd * sh * .05, py_ + sh * 1.0)]
            cv.poly(half, snow_s)
    hills(cv, ctx, rng, (90, 140, 80), layers=((-.01, .02, .25),))
    ground_plane(cv, ctx, (60, 110, 48), (120, 170, 84), grain=.25)
    trace.append("scene: mountains -> two shaded ranges with snowcaps")


def forest(cv, ctx, scene, rng, trace):
    draw_sky(cv, ctx, scene, rng, trace)
    W, H, y0, L = cv.w, cv.h, ctx.y0, ctx.L
    sd = 1 if ctx.sun[0] > W / 2 else -1
    # rule: a dense wall of pines in two hazy layers; each pine has a lit half toward the sun, and they overlap so
    # the band reads as woods rather than a countable row of trees
    for layer, hz in enumerate((.5, .25)):
        x = -5
        col = L.ground(mix((35, 85, 50), ctx.haze_color, hz))
        lit = L.ground(mix((70, 125, 70), ctx.haze_color, hz))
        while x < W + 5:
            h = H * rng.uniform(.12, .22) * (1 + .2 * layer)
            cv.poly([(x - h * .22, y0 + 2), (x, y0 - h), (x + h * .22, y0 + 2)], col)
            cv.poly([(x, y0 - h), (x + sd * h * .22, y0 + 2), (x + sd * h * .06, y0 + 2)], lit)
            x += h * rng.uniform(.16, .26)
        cv.rows(y0 - H * .02 * (layer + 1), y0 + 2, lambda x, y, col=col: col)
    ground_plane(cv, ctx, (50, 90, 40), (95, 140, 65), grain=.25)
    trace.append("scene: forest -> layered treeline")


def snow(cv, ctx, scene, rng, trace):
    draw_sky(cv, ctx, scene, rng, trace)
    W, H, y0, L = cv.w, cv.h, ctx.y0, ctx.L
    # rule: snow scenes = pale blue far hills, a hazy frosted treeline band, then white drifts with blue-violet shade
    hills(cv, ctx, rng, (200, 212, 232), layers=((-.06, .04, .45),))
    treeline(cv, ctx, rng, (70, 90, 105), y0 - H * .045, H * .03, .35)
    hills(cv, ctx, rng, (236, 240, 248), layers=((-.02, .022, .15), (-.004, .015, .0)))
    shade = (186, 198, 228)

    def drift(x, y):
        t = (y - y0) / (H - y0)
        # rule: long soft drift bands (sin ridges stretched by perspective), lit on top, shaded below
        r = math.sin((y - y0) / (H * (.035 + .07 * t)) + 2.2 * math.sin(x / W * 5 + 1))
        return L.ground(mix((250, 251, 255), shade, .2 + .6 * max(0, r) * (.4 + .6 * t) - .1 * t))
    cv.poly([(0, y0 + 1), (W, y0 - 1), (W, H), (0, H)], drift)
    trace.append("scene: snow -> pale hills, frosted treeline, drifts")


def dunes(cv, ctx, rng, color, by, amp, hz):
    """One dune layer: a smooth crest line, sunlit on the sun side and shaded on the lee side of each crest."""
    W, H, y0, L = cv.w, cv.h, ctx.y0, ctx.L
    ph, f = rng.uniform(0, 6), rng.uniform(3.2, 4.4)
    crest = lambda x: y0 + by * H - amp * H * (.6 * math.sin(x / W * f + ph) + .4 * math.sin(x / W * f * 2.3 + ph * 1.7))
    pts = [(x, crest(x)) for x in range(-1, W + 3, max(1, W // 64))]
    lit = L.ground(mix(color, ctx.haze_color, hz))
    lee = L.ground(mix(scale(color, .78), (150, 100, 120), .2))
    lee = mix(lee, ctx.haze_color, hz)
    sd = 1 if ctx.sun[0] > W / 2 else -1

    def col(x, y):
        slope = (crest(x + 1) - crest(x - 1)) * sd   # >0: the surface faces away from the sun
        return lee if slope > .02 and y - crest(x) < amp * H * 1.2 else lit
    cv.poly(pts + [(W + 3, H), (-1, H)], col)
    cv.poly(pts + [(p[0], p[1] + max(1, H / 128)) for p in pts[::-1]], mix(lit, (255, 245, 220), .35), alpha=.8)


def desert(cv, ctx, scene, rng, trace):
    draw_sky(cv, ctx, scene, rng, trace)
    W, H, y0, L = cv.w, cv.h, ctx.y0, ctx.L
    # rule: desert = dune layers fading into the haze, crests catching the light, then rippled sand
    dunes(cv, ctx, rng, (226, 182, 122), -.06, .045, .45)
    dunes(cv, ctx, rng, (222, 172, 110), -.025, .035, .2)
    u = H / 128

    def sand(x, y):
        t = (y - y0) / (H - y0)
        rip = .5 + .5 * math.sin((y - y0) / (u * (1.4 + 3 * t)) + 2 * math.sin(x / W * 4 + 1))
        return L.ground(mix((236, 200, 146), (206, 160, 102), t * .6 + rip * .14))
    cv.poly([(0, y0 + 1), (W, y0 - 1), (W, H), (0, H)], sand)
    trace.append("scene: desert -> layered lit dunes, rippled sand")


def beach(cv, ctx, scene, rng, trace, insts=()):
    draw_sky(cv, ctx, scene, rng, trace)
    W, H, y0, L = cv.w, cv.h, ctx.y0, ctx.L
    feet = [it.y for it in insts if it.pose not in ("flying",) and it.rel != "on" and it.info.get("setting") not in ("water", "underwater")]
    shore = y0 + (H - y0) * .28
    if feet:
        # rule: things standing on the beach stand on sand, so the waterline goes above the highest foot
        shore = max(y0 + (H - y0) * .05, min(y0 + (H - y0) * .2, min(feet) - (H - y0) * .12))
    ctx.shore = shore
    u = H / 128
    top, hor = sky_colors(scene)
    deep = mix((30, 92, 160), top, .2)
    near = (64, 170, 196)
    if scene["time"] != "day":
        deep, near = water_colors(scene)[::-1]
        near = mix(near, water_colors(scene)[0], .6)
    cv.rows(y0, shore, lambda x, y: L.ground(mix(deep, near, (y - y0) / max(1, shore - y0))))
    # rule: a hazy headland on the horizon at the far side from the sun adds depth
    hx = W * (.8 if ctx.sun[0] < W / 2 else .2)
    cv.ellipse(hx, y0 + u, W * .22, H * .035, L.ground(mix((80, 120, 90), hor, .55)))
    cv.rows(y0 + u, y0 + 2 * u + 1, lambda x, y: L.ground(mix(deep, hor, .3)))
    sx = ctx.sun[0]
    for _ in range(int(30 * W / 384 * 2)):
        wy = rng.uniform(y0 + 2, shore - 1)
        # rule: sparkles cluster in a column under the sun (its reflection), sparse elsewhere
        wx = rng.gauss(sx, W * .08) if rng.random() < .5 else rng.uniform(0, W)
        cv.capsule(wx, wy, wx + rng.uniform(2, 6) * u, wy, .4 * u, glint(scene), alpha=.45)

    def sand(x, y):
        t = (y - shore) / (H - shore)
        # rule: sand = soft wind ripples (gentle bands) instead of speckle; darker wet band right below the foam
        rip = .5 + .5 * math.sin((y - shore) / (u * (1.6 + 3 * t)) + 1.5 * math.sin(x / W * 6))
        c = mix((244, 224, 176), (220, 192, 142), t * .5 + rip * .18)
        if y - shore < 3.5 * u:
            c = mix(c, (190, 160, 120), .5)
        return L.ground(c)
    cv.rows(shore, H, sand)
    cv.poly([(x, shore + u * (1.2 * math.sin(x / W * 19) + 1)) for x in range(0, W + 4, max(1, W // 64))] + [(W, shore - u), (0, shore - u)], (245, 250, 255), alpha=.85)
    cv.poly([(x, shore - 2.5 * u + u * (math.sin(x / W * 13 + 2))) for x in range(0, W + 4, max(1, W // 64))] + [(W, shore - 3 * u), (0, shore - 3 * u)], (230, 245, 250), alpha=.35)
    trace.append("scene: beach -> sea band, headland, foam line, wet sand, rippled sand")


def water(cv, ctx, scene, rng, trace, insts=()):
    draw_sky(cv, ctx, scene, rng, trace)
    W, H, y0, L = cv.w, cv.h, ctx.y0, ctx.L
    hills(cv, ctx, rng, mix((80, 125, 75), (70, 110, 150), .3), layers=((-.035, .03, .45),))
    treeline(cv, ctx, rng, (45, 95, 60), y0 + 1, H * .025, .3)
    top, hor = sky_colors(scene)
    wf, wn = water_colors(scene)
    cv.rows(y0 + 1, H, lambda x, y: L.ground(mix(wf, wn, ((y - y0) / (H - y0)) ** .8)))
    u = H / 128
    # rule: the far shore is mirrored as a soft dark band on the water right under it
    cv.rows(y0 + 1, y0 + 1 + H * .025, lambda x, y: L.ground(mix(mix((45, 95, 60), hor, .3), wf, .55)))
    sx = ctx.sun[0]
    for _ in range(int(60 * W / 384 * 2)):
        wy = rng.uniform(y0 + 2, H)
        t = (wy - y0) / (H - y0)
        wx = rng.gauss(sx, W * .1) if rng.random() < .4 else rng.uniform(0, W)
        cv.capsule(wx, wy, wx + (2 + 7 * t) * u, wy, .35 * u, glint(scene), alpha=.4)
    ctx.waterline = True
    # rule: things that can't float stand on a near bank, so a dog by a boat isn't wading
    landlubbers = [it for it in insts if it.info.get("setting") not in ("water", "underwater") and it.pose != "flying" and it.rel != "on"]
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
    u = H / 128.0
    night = scene["time"] in ("night", "sunset")
    # rule: two skyline layers - a pale hazy far row of plain towers, then a nearer row of warm facades with windows
    x = -2
    far = L.ground(mix((120, 135, 165), ctx.haze_color, .55))
    while x < W:
        bw = W * rng.uniform(.07, .13)
        bh = H * rng.uniform(.2, .36)
        c = scale(far, rng.uniform(.95, 1.04))
        cv.poly([(x, y0 + 1), (x + bw, y0 + 1), (x + bw, y0 - bh), (x, y0 - bh)], c)
        if night:
            for _ in range(int(bw * bh / (14 * u * u))):
                wx_, wy_ = rng.uniform(x + 1, x + bw - 2), rng.uniform(y0 - bh + 2, y0 - 2)
                cv.poly([(wx_, wy_), (wx_ + u, wy_), (wx_ + u, wy_ + u), (wx_, wy_ + u)], (230, 190, 120), alpha=.6)
        x += bw + W * rng.uniform(.0, .03)
    x = -2
    pal = [(176, 120, 100), (205, 175, 135), (130, 150, 175), (220, 200, 165), (160, 125, 140), (120, 155, 140)]
    while x < W:
        bw = W * rng.uniform(.1, .18)
        bh = H * rng.uniform(.1, .24)
        col = L.ground(mix(rng.choice(pal), ctx.haze_color, .28))
        cv.poly([(x, y0 + 1), (x + bw, y0 + 1), (x + bw, y0 - bh), (x, y0 - bh)], col)
        # rule: the sun side of each facade gets a 1px light edge, the other side a 1px shadow edge
        lit_x = x + bw - u if ctx.sun[0] > W / 2 else x
        cv.poly([(lit_x, y0 + 1), (lit_x + u, y0 + 1), (lit_x + u, y0 - bh), (lit_x, y0 - bh)], scale(col, 1.12))
        cv.poly([(x - 1, y0 - bh), (x + bw + 1, y0 - bh), (x + bw + 1, y0 - bh - max(1, H * .012)), (x - 1, y0 - bh - max(1, H * .012))], scale(col, .78))   # rule: roof ledge
        wx_step, wy_step = max(3 * u, bw / 4), max(3 * u, H * .035)
        yy = y0 - bh + wy_step * .55
        while yy < y0 - wy_step * .7:
            xx = x + wx_step * .5
            while xx < x + bw - wx_step * .45:
                lit = night and rng.random() < .55
                wc = (255, 212, 125) if lit else L.ground(mix((95, 115, 145), col, .45))
                ww, wh = max(u, wx_step * .42), max(u, wy_step * .5)
                cv.poly([(xx, yy), (xx + ww, yy), (xx + ww, yy + wh), (xx, yy + wh)], wc)
                if not lit:   # rule: one bright pixel row = sky reflection on the pane
                    cv.poly([(xx, yy), (xx + ww, yy), (xx + ww, yy + max(1, wh * .34)), (xx, yy + max(1, wh * .34))], L.ground(mix(ctx.haze_color, col, .3)))
                xx += wx_step
            yy += wy_step
        x += bw + W * rng.uniform(0, .015)
    side = y0 + (H - y0) * .1
    # sidewalk: pale slabs with joints converging to the vanishing point
    vx = W / 2

    def walk(x, y):
        t = (y - y0) / max(1, side - y0)
        uu = (x - vx) / (t + 1.5)
        joint = (uu % (W * .07)) < max(1, u * .8)
        return L.ground(scale((188, 184, 176), (.86 if joint else 1.0) * (.97 + .05 * t)))
    cv.rows(y0, side, walk)
    # rule: curb = a light top line and a dark face line where sidewalk meets road
    cv.rows(side - max(1, u), side, lambda x, y: L.ground((215, 212, 205)))
    cv.rows(side, side + max(1, u), lambda x, y: L.ground((105, 104, 106)))

    def road(x, y):
        t = (y - side) / (H - side)
        n = fbm(x * .06 * 128 / H, y * .12 * 128 / H, 5)
        return L.ground(mix((96, 97, 104), (74, 75, 84), t * .8 + (n - .5) * .25))
    cv.rows(side + max(1, u), H, road)
    lane = side + (H - side) * .45
    for i in range(14):
        x0 = (i + .25) * W / 7 - W * .07
        cv.poly([(x0, lane), (x0 + W * .07, lane), (x0 + W * .075, lane + H * .012), (x0 - W * .005, lane + H * .012)], L.ground((235, 222, 160)))
    trace.append("scene: street -> layered skyline, paved sidewalk, curb, road with lane markings")


def sky(cv, ctx, scene, rng, trace):
    draw_sky(cv, ctx, scene, rng, trace)
    hills(cv, ctx, rng, (95, 150, 80), layers=((-.005, .015, .45),))
    ground_plane(cv, ctx, (70, 125, 55), (120, 170, 90))
    trace.append("scene: sky -> low horizon, mostly sky")


WALLS = [(222, 205, 180), (200, 215, 205), (215, 200, 215), (230, 220, 195), (190, 205, 222)]


def window(cv, ctx, scene, k, wx, wy, ww, wh, blinds=False):
    """Back-wall window showing the time-of-day sky with a distant hill line; mullions, frame, sill."""
    u = cv.h / 128.0
    night = scene["time"] == "night"
    frame = scale((245, 240, 230), k)
    wcx = wx + ww / 2
    cv.poly([(wx - 2 * u, wy - 2 * u), (wx + ww + 2 * u, wy - 2 * u), (wx + ww + 2 * u, wy + wh + 2 * u), (wx - 2 * u, wy + wh + 2 * u)], frame)
    cv.poly([(wx, wy), (wx + ww, wy), (wx + ww, wy + wh), (wx, wy + wh)], lambda x, y: sky_at(scene, (y - wy) / wh * ctx.y0 * .9, ctx.y0))
    if not night:   # rule: a soft distant hill line in the window so it reads as outside, not a blue panel
        cv.poly([(wx, wy + wh * .8), (wx + ww * .4, wy + wh * .7), (wx + ww, wy + wh * .78), (wx + ww, wy + wh), (wx, wy + wh)], mix((120, 165, 120), sky_colors(scene)[1], .45))
    else:
        cv.ellipse(wx + ww * .7, wy + wh * .3, max(1, ww * .07), max(1, ww * .07), (240, 236, 210))
    if blinds:   # rule: offices get half-drawn horizontal blinds
        yy = wy
        while yy < wy + wh * .45:
            cv.poly([(wx, yy), (wx + ww, yy), (wx + ww, yy + max(1, u)), (wx, yy + max(1, u))], scale((230, 226, 215), k))
            yy += 2 * u
    cv.poly([(wcx - .6 * u, wy), (wcx + .6 * u, wy), (wcx + .6 * u, wy + wh), (wcx - .6 * u, wy + wh)], frame)
    cv.poly([(wx, wy + wh / 2 - .6 * u), (wx + ww, wy + wh / 2 - .6 * u), (wx + ww, wy + wh / 2 + .6 * u), (wx, wy + wh / 2 + .6 * u)], frame)
    cv.poly([(wx - 4 * u, wy + wh + 2 * u), (wx + ww + 4 * u, wy + wh + 2 * u), (wx + ww + 4 * u, wy + wh + 4 * u), (wx - 4 * u, wy + wh + 4 * u)], scale(frame, .9))


def warm_night(cv, y1, keep=None):
    """rule: a night interior is lamp-lit - shift the dimmed wall/floor toward amber instead of flat grey (the window keeps its night blue)."""
    for y in range(int(y1)):
        row = cv.px[y]
        for x in range(cv.w):
            if keep and keep[0] <= x <= keep[2] and keep[1] <= y <= keep[3]:
                continue
            p = row[x]
            p[0] *= 1.12; p[1] *= 1.0; p[2] *= .84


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
    u = H / 128.0
    ww, wh = W * .22, y0 * .45
    wx = W * (.18 if ctx.sun[0] < W / 2 else .6)
    wy = y0 * .18
    if kind == "kitchen":
        wy, wh = y0 * .38, y0 * .34   # rule: kitchen window sits between the upper cabinets and the counter
    wcx = wx + ww / 2
    lampx = W - wcx
    stripe = max(2, int(W * .08))

    # rule: walls are nearly flat with a faint paint texture (gradients band badly in pixel art), a touch brighter
    # near the window by day (or round a warm lamp pool at night) so the back plane has a light source
    def wallc(x, y):
        glow = (.06 - .1 * abs(x - wcx) / W) if not night else (.14 - .25 * abs(x - lampx) / W)
        v = .94 + .04 * (y / y0) + max(-.03, glow) + .03 * (fbm(x * .05 * 128 / W, y * .05 * 128 / W, 13) - .5)
        if kind == "bedroom" and (x % stripe) < W * .02:   # wallpaper stripes
            v *= .94
        return scale(wall, k * v)
    cv.rows(0, y0, wallc)
    if kind in ("living", "office"):
        # rule: a darker wainscot panel on the lower wall with a thin rail (structure without objects)
        wy0 = y0 * .68
        cv.rows(wy0, y0, lambda x, y: scale(wallc(x, y), .9))
        cv.rows(wy0, wy0 + max(1, u), lambda x, y: scale(wall, k * 1.04))
        cv.rows(wy0 + max(1, u), wy0 + 2 * max(1, u), lambda x, y: scale(wall, k * .78))
    if kind in ("kitchen", "bathroom"):
        # rule: kitchens and bathrooms get a tiled wall band with grout lines
        tb = y0 * .55
        tile = (240, 242, 240) if kind == "bathroom" else (235, 225, 205)
        ts = W * .055
        cv.rows(tb, y0, lambda x, y: scale(tile, k * (.82 if (x % ts) < max(1, u * .8) or ((y - tb) % ts) < max(1, u * .8) else .98 - .04 * ((int(x / ts) + int(y / ts)) % 2))))
    if kind == "kitchen":
        # upper cabinets with door seams + counter line and base cabinets on the back wall
        cab = scale(rng.choice([(150, 175, 160), (235, 232, 225), (170, 120, 85)]), k)
        cv.rows(0, y0 * .32, lambda x, y: scale(cab, .78 if (x % (W * .2)) < max(1, u) else .92 + .06 * (y / (y0 * .32))))
        cv.rows(y0 * .32 - max(1, u), y0 * .32, lambda x, y: scale(cab, .6))
    window(cv, ctx, scene, k, wx, wy, ww, wh, blinds=kind == "office")
    if kind in ("living", "bedroom"):
        # rule: soft curtains hang either side of the window (cosy, and part of the wall, not a free object)
        cur = scale(rng.choice([(190, 90, 80), (110, 140, 170), (200, 170, 110), (140, 160, 120)]), k)
        cw = ww * .22
        for xa in (wx - 2 * u - cw * .7, wx + ww + 2 * u - cw * .3):
            cv.poly([(xa, wy - 4 * u), (xa + cw, wy - 4 * u), (xa + cw, wy + wh + 6 * u), (xa, wy + wh + 6 * u)],
                    lambda x, y, xa=xa: scale(cur, .84 + .16 * (int((x - xa) / max(1, 1.5 * u)) % 2)))
        cv.poly([(wx - cw, wy - 5 * u), (wx + ww + cw, wy - 5 * u), (wx + ww + cw, wy - 4 * u), (wx - cw, wy - 4 * u)], scale((110, 80, 60), k))
    if kind == "kitchen":
        cv.rows(y0 * .78, y0 * .82, lambda x, y: scale((120, 110, 100), k))
        cv.rows(y0 * .82, y0, lambda x, y: scale(cab, .72 if (x % (W * .16)) < max(1, u) else .84))

    if kind in ("kitchen", "bathroom"):
        fc = (210, 210, 215) if kind == "bathroom" else (180, 150, 120)

        def fl(x, y):
            t = (y - y0) / (H - y0)
            a = int((x - W / 2) / (t + .05) / (W * .08))
            b = int((y - y0) / (H * .05))
            return scale(fc, k * (.84 + .14 * ((a + b) % 2)) * (.85 + .22 * t))
    else:
        floor = rng.choice([(165, 115, 75), (186, 142, 98), (146, 100, 68)])

        # floor: wooden planks converging to a vanishing point with thin seams (calm, not loud stripes)
        def fl(x, y):
            t = (y - y0) / (H - y0)
            uu = (x - W / 2) / (t + .08)
            pw = W * .12
            idx = math.floor(uu / pw)
            seam = (uu - idx * pw) < pw * .07 / (t + .3)
            n = fbm(uu * .01, y * .2, 3)
            tone = .94 + .04 * ((idx * 7) % 3) / 2 + .05 * (n - .5)
            if seam:
                tone *= .86
            lit = 0
            if not night:
                # rule: daylight from the window lands as a soft lighter patch on the floor
                dx = (x - (wcx + (wcx - W / 2) * 1.2 * t)) / (ww * (1 + 1.4 * t))
                if abs(dx) < .5 and t > .08:
                    lit = .1 * (1 - abs(dx) * 2) ** .5
            return scale(floor, k * tone * (.84 + .2 * t) * (1 + lit))
    cv.rows(y0, H, fl)
    if kind not in ("kitchen",):
        # rule: a skirting board (light top edge, darker face) joins wall and floor
        cv.rows(y0 - H * .03, y0, lambda x, y: scale((236, 230, 220), k * .88))
        cv.rows(y0 - H * .03, y0 - H * .03 + max(1, u), lambda x, y: scale((250, 246, 238), k))
    cv.rows(y0, y0 + max(1, u), lambda x, y: scale(fl(x, y), .7))
    if kind in ("living", "bedroom"):
        # rule: a muted rug in perspective (trapezoid with a border band) anchors the floor without being an object
        rc = scale(rng.choice([(150, 70, 60), (70, 95, 130), (120, 120, 80), (140, 90, 110)]), k)
        ry0, ry1 = y0 + (H - y0) * .3, y0 + (H - y0) * .92
        def rugpts(m):
            a, b = ry0 + m * .6, ry1 - m
            ta, tb = (a - y0) / (H - y0), (b - y0) / (H - y0)
            return [(W / 2 - W * .5 * (ta + .08) + m, a), (W / 2 + W * .5 * (ta + .08) - m, a), (W / 2 + W * .5 * (tb + .08) - m, b), (W / 2 - W * .5 * (tb + .08) + m, b)]
        cv.poly(rugpts(0), mix(rc, (230, 215, 185), .45))
        cv.poly(rugpts(2.5 * u), rc)
        cv.poly(rugpts(4 * u), lambda x, y: scale(rc, .92 + .08 * ((int(x / (3 * u)) + int(y / (3 * u))) % 2)))
    if night:
        warm_night(cv, H, (wx, wy, wx + ww, wy + wh))
    ctx.L.ambient += .05
    trace.append("scene: %s room -> wall with window, floor in perspective" % kind)


def table(cv, ctx, scene, rng, trace):
    W, H, y0, L = cv.w, cv.h, ctx.y0, ctx.L
    ctx.haze_color = (205, 200, 195)
    wall = rng.choice(WALLS)
    night = scene["time"] == "night"
    k = .6 if night else 1.0
    u = H / 128.0
    lsx = W * (.75 if ctx.sun[0] > W / 2 else .25)
    lit_c = None

    def litk(x, y):
        # rule: daylight through the window falls as a soft brighter patch on the table top
        if lit_c is None:
            return 1.0
        t = (y - y0) / (H - y0)
        dx = (x - (lit_c[0] + (lit_c[0] - W / 2) * .8 * t)) / (lit_c[1] * (1.1 + 1.5 * t))
        return 1 + (.09 * (1 - abs(dx) * 2) ** .5 if abs(dx) < .5 else 0)

    # rule: the wall is flat paint lit a little from the window side, and darkens just above the table (contact shade)
    def wallc(x, y):
        v = .93 + .05 * (y / y0) + .05 - .1 * abs(x - lsx) / W + .03 * (fbm(x * .05 * 128 / W, y * .05 * 128 / W, 13) - .5)
        v -= .08 * max(0, 1 - (y0 - y) / (H * .05))
        return scale(wall, k * v)
    cv.rows(0, y0, wallc)
    # rule: a chair-rail line on the wall gives the back plane structure without competing with the subject
    cr = y0 * .64
    cv.rows(cr, cr + max(1, u), lambda x, y: scale(wall, k * 1.05))
    cv.rows(cr + max(1, u), cr + 2 * max(1, u), lambda x, y: scale(wall, k * .8))
    cv.rows(cr + 2 * max(1, u), y0, lambda x, y: scale(wallc(x, y), .93))
    wood = rng.choice([(176, 124, 80), (196, 150, 104), (150, 100, 66), (130, 85, 58)])  # rule: no pale wood, silver must contrast
    # rule: the back wall carries one quiet feature (window with sky, or a framed picture) for depth and light
    if EXP_TABLE:
        if rng.random() < .55:
            wx = W * (.62 if ctx.sun[0] > W / 2 else .12)
            ww, wh, wy = W * .26, y0 * .48, y0 * .12
            window(cv, ctx, scene, k, wx, wy, ww, wh)
            if not night:
                lit_c = (wx + ww / 2, ww)
        else:
            fx = W * (.15 if ctx.sun[0] > W / 2 else .62)
            fw, fh, fy = W * .22, y0 * .42, y0 * .16
            cv.poly([(fx - 2 * u, fy - 2 * u), (fx + fw + 2 * u, fy - 2 * u), (fx + fw + 2 * u, fy + fh + 2 * u), (fx - 2 * u, fy + fh + 2 * u)], scale((90, 60, 40), k))
            pal = rng.choice([((235, 200, 120), (120, 160, 200)), ((200, 120, 110), (240, 220, 180)), ((120, 170, 130), (230, 230, 210))])
            cv.poly([(fx, fy), (fx + fw, fy), (fx + fw, fy + fh), (fx, fy + fh)], lambda x, y: scale(mix(pal[1], pal[0], (y - fy) / fh), k))
            cv.ellipse(fx + fw * .65, fy + fh * .35, fw * .14, fw * .14, scale((250, 240, 200), k))
            cv.poly([(fx, fy + fh), (fx + fw * .4, fy + fh * .55), (fx + fw * .7, fy + fh * .8), (fx + fw, fy + fh * .6), (fx + fw, fy + fh)], scale(mix(pal[0], (60, 90, 60), .6), k))
            # rule: a frame casts a 1px shadow on the wall away from the light
            sdx = -u if ctx.sun[0] > W / 2 else u
            cv.poly([(fx - 2 * u + sdx, fy + fh + 2 * u), (fx + fw + 2 * u + sdx, fy + fh + 2 * u), (fx + fw + 2 * u + sdx, fy + fh + 3 * u), (fx - 2 * u + sdx, fy + fh + 3 * u)], scale(wall, k * .8))
        if rng.random() < .3:
            # gingham tablecloth instead of bare wood (rule: soft-contrast checks, gentle perspective, so it stays calm)
            cloth = rng.choice([(200, 70, 70), (80, 115, 180), (95, 150, 95)])
            def tc(x, y):
                t = (y - y0) / (H - y0)
                uu = (x - W / 2) / (t + .7)
                a = int(math.floor(uu / (W * .045))) % 2
                b = int(math.floor((y - y0) / ((H - y0) * .05 * (t + .5)))) % 2
                c = mix((246, 242, 234), cloth, .3 * (a + b))
                return scale(c, k * (.86 + .14 * t) * litk(x, y))
            cv.rows(y0, H, tc)
            cv.rows(y0, y0 + max(1, u), lambda x, y: scale((250, 248, 244), k))
            if night:
                warm_night(cv, H)
            trace.append("scene: tabletop -> gingham tablecloth")
            return

    # rule: a wooden top is a few long boards parallel to the front edge, with fine horizontal grain
    def tb(x, y):
        t = (y - y0) / (H - y0)
        d = 1 / (t + .25)                       # perspective depth
        board = math.floor(d * 2.2)
        frac = d * 2.2 - board
        seam = frac < .06 + .06 * (1 - t)
        grain = fbm(x * .02 * 128 / W, d * 6, 7 + board)
        streak = .5 + .5 * math.sin(d * 40 + grain * 5)
        v = (.86 + .05 * ((board * 5) % 3) / 2 + .05 * streak + .16 * t)
        if seam:
            v *= .82
        return scale(wood, k * v * litk(x, y))
    cv.rows(y0, H, tb)
    cv.rows(y0, y0 + max(1, u), lambda x, y: scale(wood, k * .7))
    if night:
        warm_night(cv, H)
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
    cv.rows(0, H, lambda x, y: mix((84, 196, 214), (18, 62, 116), (y / H) ** .9))
    u = H / 128
    # rule: the surface is a bright wavy band at the top; soft light shafts fan down from it
    cv.poly([(x, H * .03 + u * 1.2 * math.sin(x / W * 17)) for x in range(0, W + 4, max(1, W // 64))] + [(W, 0), (0, 0)], (180, 236, 244), alpha=.7)
    for k in range(4):
        x0 = rng.uniform(-.1, .9) * W
        cv.poly([(x0, 0), (x0 + W * .1, 0), (x0 + W * .26, H * .75), (x0 + W * .1, H * .75)], (210, 245, 252), alpha=.1)
    # rule: distant rock reef silhouettes in the blue haze give the seafloor depth
    hills(cv, ctx, rng, (40, 90, 110), layers=((-.04, .03, .55),), ridge=False)
    ground_plane(cv, ctx, (175, 155, 110), (210, 195, 150), seed=61, grain=.25)
    for _ in range(6):   # seaweed + coral, mostly far back so they stay scenery
        x = rng.uniform(0, W)
        yb = y0 + (H - y0) * rng.random() ** 2 * .7 + 3 * u
        t = (yb - y0) / (H - y0)
        hgt = (8 + 22 * t) * u
        hz = .45 * (1 - t)
        if rng.random() < .6:
            pts = [(x + math.sin(i * .9) * 2 * u, yb - hgt * i / 6) for i in range(7)]
            for i in range(6):
                cv.capsule(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], (1.2 + t) * u, mix((40, 130, 70), ctx.haze_color, hz))
        else:
            col = mix(rng.choice([(240, 110, 120), (250, 160, 80), (190, 90, 190)]), ctx.haze_color, hz)
            for k in range(5):
                a = -math.pi / 2 + (k - 2) * .4
                cv.capsule(x, yb, x + math.cos(a) * hgt * .5, yb + math.sin(a) * hgt * .6, (1 + t) * u, col)
    for _ in range(18):   # bubbles
        r = rng.uniform(.5, 1.3) * u
        cv.ellipse(rng.uniform(0, W), rng.uniform(0, H * .9), r, r, (220, 245, 255), alpha=.5)
    trace.append("scene: underwater -> surface band, light shafts, reef haze, sand, seaweed, coral, bubbles")


def savanna(cv, ctx, scene, rng, trace):
    draw_sky(cv, ctx, scene, rng, trace)
    W, H, y0, L = cv.w, cv.h, ctx.y0, ctx.L
    # rule: savanna = a hazy flat-topped mesa, a low scrub band and golden grass; no standalone acacia, so a prompt's
    # own tree count is never confused with background
    mx = W * (.72 if ctx.sun[0] < W / 2 else .28)
    cv.poly([(mx - W * .3, y0 + 1), (mx - W * .2, y0 - H * .07), (mx + W * .16, y0 - H * .075), (mx + W * .26, y0 + 1)],
            L.ground(mix((170, 120, 90), ctx.haze_color, .6)))
    hills(cv, ctx, rng, (190, 160, 100), layers=((-.02, .015, .4),))
    treeline(cv, ctx, rng, (95, 100, 50), y0 - H * .01, H * .015, .45)

    def grass(x, y):
        t = (y - y0) / (H - y0)
        n = fbm(x * .04 * 128 / W / (t + .35), y * .15 * 128 / H / (t + .35), 71)
        # rule: dry grass shows as horizontal streaks of lighter/darker gold, stretched by perspective
        return L.ground(mix((228, 198, 118), (172, 136, 66), t * .75 + (n - .5) * .4))
    cv.poly([(0, y0 + 1), (W, y0 - 1), (W, H), (0, H)], grass)
    trace.append("scene: savanna -> mesa, scrub band, golden grass")


def studio(cv, ctx, scene, rng, trace):
    """Seamless studio backdrop (cyclorama): one soft colour curving from wall to floor."""
    W, H, y0, L = cv.w, cv.h, ctx.y0, ctx.L
    base = rng.choice([(222, 224, 230), (236, 228, 214), (210, 222, 232), (228, 216, 222)])
    ctx.haze_color = base
    night = scene["time"] == "night"
    k = .45 if night else 1.0

    lx = W * (.42 if ctx.sun[0] < W / 2 else .58)

    def f(x, y):
        t = (y - y0) / (H - y0) if y > y0 else -((y0 - y) / y0)
        # rule: the backdrop darkens slightly toward the top and brightens where the floor meets the light
        v = .9 + .08 * (1 + t) if t < 0 else .98 - .1 * t
        # rule: a soft key-light pool on the backdrop behind the subject, falling off to the edges
        d = ((x - lx) / (W * .55)) ** 2 + ((y - y0 * .8) / (H * .6)) ** 2
        v *= .94 + .07 * max(0, 1 - d)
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


def court(cv, ctx, scene, rng, trace):
    """Tennis / sports court: coloured hard court with white lines in perspective and a net."""
    draw_sky(cv, ctx, scene, rng, trace)
    W, H, y0, L = cv.w, cv.h, ctx.y0, ctx.L
    u = H / 128.0
    cv.rows(y0 - H * .06, y0 + 1, lambda x, y: L.ground((40, 90, 60)))   # rule: a dark fence/hedge band behind the court
    surf = rng.choice([(60, 110, 170), (70, 140, 80), (190, 100, 70)])
    cv.rows(y0, H, lambda x, y: L.ground(scale(surf, .9 + .15 * (y - y0) / (H - y0))))
    vx = W / 2
    def X(xn, y):   # court x in [-1, 1] -> screen x at row y (perspective toward vx)
        t = (y - y0) / (H - y0)
        return vx + xn * W * (.12 + .75 * t)
    for xn in (-1, -.75, .75, 1, 0):
        cv.capsule(X(xn, y0 + 2), y0 + 2, X(xn, H), H, .45 * u, (245, 245, 240))
    for yy in (y0 + 2, y0 + (H - y0) * .55, H - 2):
        cv.capsule(X(-1, yy), yy, X(1, yy), yy, .45 * u, (245, 245, 240))
    ny = y0 + (H - y0) * .3
    cv.poly([(X(-1.1, ny), ny), (X(1.1, ny), ny), (X(1.1, ny), ny - H * .05), (X(-1.1, ny), ny - H * .05)],
            lambda x, y: (240, 240, 240) if int(x) % 2 == 0 or y < ny - H * .045 else (40, 40, 45), alpha=.85)
    trace.append("scene: court -> hard court, lines, net")


SCENES["court"] = court


def features(cv, ctx, scene, rng, trace):
    """Scenery features named in the prompt, drawn after the setting and before objects."""
    W, H, y0, L = cv.w, cv.h, ctx.y0, ctx.L
    u = H / 128.0
    fs = scene.get("features", [])
    if "waterfall" in fs and scene["place"] not in ("room", "table", "kitchen", "bathroom", "bedroom", "office", "studio", "space"):
        # rule: a waterfall = a dark cliff with a white-blue cascade falling into a foaming pool
        wx = W * (.7 if ctx.sun[0] < W / 2 else .3)
        top, bot = y0 - H * .3, y0 + (H - y0) * .25
        cv.poly([(wx - W * .22, bot), (wx - W * .16, top + H * .04), (wx - W * .05, top), (wx + W * .07, top + H * .02),
                 (wx + W * .2, top + H * .06), (wx + W * .26, bot)], L.ground((95, 90, 85)))
        cv.poly([(wx - W * .05, top + 1), (wx + W * .06, top + 1), (wx + W * .08, bot), (wx - W * .07, bot)],
                lambda x, y: mix((230, 245, 250), (150, 200, 230), .5 + .5 * math.sin(x * 1.3 + y * .2)))
        cv.ellipse(wx, bot, W * .16, H * .03, (225, 240, 248))
        cv.ellipse(wx, bot + H * .02, W * .22, H * .03, (90, 150, 190), alpha=.8)
        trace.append("scene: waterfall")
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
        # rule: aurora = curtains of vertical light hanging from a wavy top edge, bright at the top and fading
        # downward, green with a violet fringe; shimmer comes from per-column brightness
        for k, (col, a0) in enumerate((((90, 240, 160), .55), ((150, 120, 240), .3))):
            base = y0 * (.18 + .14 * k)
            ph = rng.uniform(0, 6)
            for x in range(0, W):
                yy = base + math.sin(x / W * 5 + ph) * H * .05 + math.sin(x / W * 13 + ph) * H * .015
                shimmer = .55 + .45 * abs(math.sin(x * .7 + ph) * math.sin(x * .23))
                ln = H * (.14 + .06 * math.sin(x / W * 9 + ph))
                for j in range(4):
                    cv.poly([(x, yy + ln * j / 4), (x + 1, yy + ln * j / 4), (x + 1, yy + ln * (j + 1) / 4), (x, yy + ln * (j + 1) / 4)],
                            col, alpha=a0 * shimmer * (1 - j / 4) ** 1.3)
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
        pal = cloud_palette(scene)
        for i in range(3):
            cx, cy = (i + rng.uniform(.25, .75)) / 3 * W, rng.uniform(.18, .6) * y0
            cumulus(cv, ctx, cx, cy, rng.uniform(.24, .34) * W, rng, pal)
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
        # rule: a river has a pale sandy bank edge on both sides and mirrors the sky colours
        bank = [(x - u * (1 + 2 * (y - y0) / (H - y0)), y) for x, y in pts_l] + [(x + u * (1 + 2 * (y - y0) / (H - y0)), y) for x, y in pts_r[::-1]]
        cv.poly(bank, L.ground((196, 180, 136)))
        wf, wn = water_colors(scene)
        cv.poly(pts_l + pts_r[::-1], lambda x, y: L.ground(mix(mix(wf, (70, 130, 180), .3), wn, (y - y0) / (H - y0))))
        for _ in range(22):
            t = rng.random()
            yy = y0 + (H - y0) * t
            cx = W * (.5 + .22 * math.sin(t * 3.2 + 1))
            cv.capsule(cx - W * .05 * t, yy, cx + W * .03 * t, yy, .35 * u, glint(scene), alpha=.5)
    if "path" in fs and scene["place"] in ("field", "forest", "mountains", "savanna", "snow", "desert"):
        pts_l, pts_r = [], []
        for k in range(0, 31):
            t = k / 30
            yy = y0 + 1 + (H - y0) * t
            cx = W * (.55 - .1 * math.sin(t * 2.5))
            half = W * (.005 + .16 * t)
            pts_l.append((cx - half, yy))
            pts_r.append((cx + half, yy))
        # rule: a dirt path gets a darker worn edge, then a lighter packed centre
        cv.poly([(x - u, y) for x, y in pts_l] + [(x + u, y) for x, y in pts_r[::-1]], L.ground((140, 115, 80)))
        cv.poly(pts_l + pts_r[::-1], lambda x, y: L.ground(mix((206, 182, 138), (176, 146, 104), fbm(x * .06 * 128 / H, y * .1 * 128 / H, 4))))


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

