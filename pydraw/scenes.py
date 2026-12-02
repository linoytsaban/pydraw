"""Settings: each draws sky/ground/background for one kind of place. Horizon fractions per setting."""
import math, os
EXP = dict(kv.split("=") for kv in os.environ.get("PYDRAW_EXP", "").split(",") if "=" in kv)
EXP_TABLE = os.environ.get("PYDRAW_EXP", "").find("table=0") < 0
from .shading import mix, scale, fbm, lit_ellipse, lit_capsule

HORIZON = {"court": .42, "studio": .58, "space": .62, "moon": .58, "underwater": .55, "savanna": .52, "kitchen": .45, "bathroom": .5,
           "bedroom": .52, "office": .5, "field": .5, "beach": .48, "snow": .5, "table": .4, "room": .52, "street": .5, "sky": .84,
           "water": .5, "mountains": .55, "forest": .5, "desert": .52}
INDOOR = {"studio", "table", "room", "kitchen", "bathroom", "bedroom", "office"}


def milky_way(cv, ctx, scene, rng):
    """rule (night pixel round 3, milky): a starry sky gets the milky way - a diagonal band two flat tones lighter
    than the sky, split by a dark dust lane, dense with tiny stars and a few coloured bright ones"""
    W, H, y0 = cv.w, cv.h, ctx.y0
    u = H / 128.0
    keep = getattr(cv, "tex_keep", None)
    if keep is None:
        keep = cv.tex_keep = set()
    s_ = 1 if rng.random() < .5 else -1
    x0, y0b, x1, y1b = (W * -.1, y0 * .95, W * 1.1, -y0 * .1) if s_ > 0 else (W * -.1, -y0 * .1, W * 1.1, y0 * .95)
    dx, dy = x1 - x0, y1b - y0b
    ln = math.hypot(dx, dy)
    nx, ny = -dy / ln, dx / ln
    wid = H * .1
    for y in range(int(y0)):
        row = cv.px[y]
        for x in range(W):
            d = (x - x0) * nx + (y - y0b) * ny
            wob = math.sin(((x - x0) * dx + (y - y0b) * dy) / ln / W * 9) * wid * .25
            dd = abs(d - wob)
            if dd < wid:
                k = .16 if dd < wid * .45 else .08
                if abs(d - wob - wid * .12) < wid * .09:
                    k = .02   # the dust lane
                p = row[x]
                p[0] += (150 - p[0]) * k; p[1] += (160 - p[1]) * k; p[2] += (210 - p[2]) * k
    for _ in range(int(W * H / (30 * u * u))):
        t = rng.random()
        off = rng.gauss(0, wid * .45)
        x = x0 + dx * t + nx * off
        y = y0b + dy * t + ny * off
        xi, yi = int(x), int(y)
        if 0 <= xi < W and 0 <= yi < y0 - 2:
            c = rng.choice(((235, 238, 255), (210, 220, 255), (255, 236, 210), (240, 240, 255)))
            a = rng.uniform(.4, .95)
            p = cv.px[yi][xi]
            p[0] += (c[0] - p[0]) * a; p[1] += (c[1] - p[1]) * a; p[2] += (c[2] - p[2]) * a
            keep.add((yi, xi))
    for _ in range(6):   # a few coloured bright stars
        x, y = int(rng.uniform(0, W)), int(rng.uniform(0, y0 * .7))
        c = rng.choice(((255, 200, 160), (170, 200, 255), (255, 245, 200)))
        for ddx, ddy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
            xx, yy = x + ddx, y + ddy
            if 0 <= xx < W and 0 <= yy < H:
                a = 1.0 if (ddx, ddy) == (0, 0) else .45
                p = cv.px[yy][xx]
                p[0] += (c[0] - p[0]) * a; p[1] += (c[1] - p[1]) * a; p[2] += (c[2] - p[2]) * a
                keep.add((yy, xx))


def _sunny(scene):
    """rule (night pixel round 3, sunnysnow): "sunny / clear / bluebird" snow days get a blue sky, sun and no
    snowfall (the snow setting was always overcast and snowing)"""
    v = scene.get("_sunny")
    if v is None:
        from .atmos import on, toks
        v = scene["_sunny"] = bool(on("sunnysnow") and scene.get("time") != "night"
                                   and (not scene.get("weather") or (scene.get("weather_src") == "mood" and on("namedsun")))
                                   and bool(toks(scene) & ({"sunny", "clear", "sunshine", "sunlit", "bluebird", "cloudless"}
                                                           | ({"sun"} if on("namedsun") else set()))
                                            or (on("thaw") and _thaw(scene))))
    return v


def _thaw(scene):
    """rule (night pixel2, thaw): a melting / thawing snow scene, or snow under a spring / summer sun, is a thaw:
    sunny, no snowfall, grass showing through the snow (critic P12 "a snowman melting in the spring sun")"""
    from .atmos import toks
    t = toks(scene)
    return bool(t & {"melting", "melts", "melt", "thaw", "thawing", "melted"}) or (
        scene.get("season") in ("spring", "summer") and bool(t & {"sun", "sunny", "sunshine", "warm"})) or (
        bool(t & {"warm", "hot"}) and bool(t & {"sun", "sunshine", "sunny"}))


def _dawn(scene):
    """rule (night pixel round 3, dawn): low sun in the morning (dawn / sunrise / daybreak / morning) is not a sunset -
    paler, cooler sky (periwinkle -> blush -> pale gold) and a low mist on the ground. Cached on the scene."""
    v = scene.get("_dawn")
    if v is None:
        from .atmos import on, toks
        v = scene["_dawn"] = bool(on("dawn") and scene.get("time") == "sunset"
                                  and toks(scene) & {"dawn", "sunrise", "daybreak", "morning", "sunup"}
                                  and not toks(scene) & {"sunset", "dusk", "evening", "twilight"})
    return v


def _storm(scene):
    from .atmos import stormy
    return stormy(scene)


def _tk_(scene):
    from .atmos import toks
    return toks(scene)


def _rain_dusk_on():
    from .atmos import on
    return on("rainsunset")


def sky_colors(scene):
    t, p, w = scene["time"], scene["place"], scene.get("weather")
    from .atmos import on as _aon0, toks as _tk0
    if _aon0("blizzard") and t != "night" and _tk0(scene) & {"blizzard", "blizzards", "snowstorm", "whiteout"}:
        return (150, 160, 178), (214, 220, 230)   # rule (night pixel2, blizzard): a snowstorm sky is a grey whiteout
    from .atmos import on as _aon
    from .atmos import storm_named as _sn
    if t == "day" and ((w == "rain" and _storm(scene)) or (_aon("galesky") and _sn(scene))):
        # rule (night pixel round 3): a storm sky is dark slate, not drizzle grey; (night pixel2, galesky) also when
        # the storm is named without rain ("a tugboat in rough seas during a gale" had a clear sky and a sun)
        return (56, 62, 80), (126, 132, 146)
    if w == "rain" and t == "sunset" and not _dawn(scene) and _aon("rainsunset"):
        # rule (night pixel2, rainsunset): rain at dusk is a dim grey-violet overcast, not a clear sunset
        return (78, 76, 106), (176, 150, 150)
    if p == "volcanic":   # rule: volcanic skies are ash-laden: smoky orange by day, blood red at sunset, ember-lit at night
        return {"day": ((120, 108, 108), (222, 164, 112)), "sunset": ((60, 30, 52), (232, 96, 52)), "night": ((14, 8, 18), (92, 34, 26))}[t]
    if t == "night" and scene.get("bluehour"):
        return (30, 54, 140), (128, 152, 216)   # wave 13 (world): blue hour = deep cobalt above, a pale blue glow low
    if t == "night":
        return (12, 16, 46), (46, 58, 108)
    if t == "sunset":
        if _dawn(scene):
            return (92, 116, 182), (255, 222, 168)   # rule (dawn): a cool periwinkle top over a pale gold horizon
        return (58, 56, 130), (255, 178, 104)
    if p == "swamp":   # rule: swamp air is humid: a hazy grey-green sky
        return (118, 140, 140), (198, 208, 188)
    if p == "arctic":   # rule: polar sky is crisp and pale, bluer than overcast "snow"
        return (84, 146, 214), (216, 234, 246)
    if p == "snow" and not w and _sunny(scene):
        return (84, 146, 214), (216, 234, 246)   # rule: a sunny snow day has a crisp blue sky
    if p == "snow" or w in ("rain", "fog"):
        return (140, 152, 172), (205, 212, 222)
    if p == "desert":
        return (88, 154, 228), (238, 228, 204)
    return (74, 136, 220), (196, 224, 242)


def sky_at(scene, y, y0):
    """Sky colour at row y (shared by draw_sky, windows and cloud edge tests)."""
    top, hor = sky_colors(scene)
    if scene["time"] == "sunset" and not (scene.get("weather") == "rain" and not _dawn(scene) and _rain_dusk_on()):
        # rule: sunset sky = indigo -> rose -> amber, three stops
        mid = (232, 120, 120) if not _dawn(scene) else (238, 178, 186)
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
    from .atmos import on as _aon, storm_named as _sn
    if t == "day" and ((w == "rain" and _storm(scene)) or (_aon("galesky") and _sn(scene))):
        return (156, 160, 172), (112, 118, 134), (74, 80, 98)
    if w == "rain" or (scene["place"] == "snow" and t == "day" and not _sunny(scene)) or w == "fog":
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
    """the sky (pixels tagged layer 1 for pydraw/gbuf.py while a G-buffer is captured)"""
    prev = getattr(cv, "cur_layer", 0)
    cv.cur_layer = 1
    try:
        return _draw_sky(cv, ctx, scene, rng, trace)
    finally:
        cv.cur_layer = prev


def _draw_sky(cv, ctx, scene, rng, trace):
    W, H, y0 = cv.w, cv.h, ctx.y0
    top, hor = sky_colors(scene)
    ctx.haze_color = hor
    _row = {}   # wave 15 (gbuf, speed): the sky gradient depends on the row only - one sky_at per row, same colours

    def _sky(x, y):
        c = _row.get(y)
        if c is None:
            c = _row[y] = sky_at(scene, y, y0)
        return c
    cv.rows(0, y0 + 2, _sky)
    sx, sy = ctx.sun
    u = H / 128.0
    night = scene["time"] == "night"
    overcast = (scene["place"] == "snow" and not _sunny(scene)) or scene.get("weather") in ("rain", "fog")
    if scene["time"] == "day":
        from .atmos import on as _aon, storm_named as _sn
        overcast = overcast or (_aon("galesky") and _sn(scene))
        if overcast and scene.get("weather_src") == "mood" and _aon("namedsun") and "sun" in _tk_(scene):
            overcast = False   # rule (night pixel2, namedsun): a named sun shows through a mood's light haze (critic2 P18)
        if _aon("blizzard") and _tk_(scene) & {"blizzard", "blizzards", "snowstorm", "whiteout"}:
            overcast = True
        if scene["place"] == "jungle" and _aon("junglesun") and getattr(cv, "ss", 2) == 1:
            overcast = True   # rule (night pixel2, junglesun): the canopy hides the sun; a pale disc in a gap read as a moon (critic2 P17)
    if night:
        from .atmos import on as _aon, toks as _toks
        if cv.ss == 1 and _aon("milky") and _toks(scene) & {"starry", "stars", "milky", "galaxy", "constellations", "starlit"}:
            milky_way(cv, ctx, scene, rng)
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
        if not any(e["concept"] in ("full moon", "crescent moon", "planet") for e in scene.get("entities", [])):
            # rule: the sky's own moon is skipped when the prompt names a moon (no double moons)
            from .atmos import on as _aon
            if _aon("moon2"):
                # rule (night pixel round 3): the moon is the brightest thing in the sky - a flat pale crescent
                # with two faint maria, inside one tight glow ring (the old moon was night-shaded to a grey ring)
                R = H * .045
                cv.fill(lambda x, y: R * 1.05 < math.hypot(x - sx, y - sy) < R * 1.6, (sx - 2 * R, sy - 2 * R, sx + 2 * R, sy + 2 * R),
                        (150, 165, 215), alpha=.16)
                cv.ellipse(sx, sy, R, R, (246, 240, 212))
                cv.ellipse(sx - R * .35, sy + R * .2, R * .26, R * .22, (226, 218, 194))
                cv.ellipse(sx - R * .05, sy - R * .4, R * .17, R * .14, (226, 218, 194))
                cv.ellipse(sx + R * .5, sy - R * .27, R * .9, R * .9, lambda x, y: sky_at(scene, y, y0))
            else:
                for r, a in ((.11, .06), (.08, .1)):
                    cv.ellipse(sx, sy, H * r, H * r, (225, 232, 255), alpha=a)
                lit_ellipse(cv, ctx.L, sx, sy, H * .045, H * .045, (248, 246, 228))
                cv.ellipse(sx + H * .022, sy - H * .012, H * .04, H * .04, sky_at(scene, sy, y0))
        trace.append("scene: night sky -> stars + crescent moon")
    elif not overcast and not scene.get("sun_out_of_frame"):   # wave 19 (content, ct_contract): rainbow -> sun behind the viewer
        sun_c = (255, 246, 205) if scene["time"] == "day" else (255, 214, 140)
        # rule: the sun's glow is several faint rings, not one hard halo
        from .atmos import on as _aon
        # rule (night pixel round 3, sun2): in pixel art the glow is one tight ring - four faint rings snapped into
        # four big stepped discs
        for r, a in (((.092, .2),) if cv.ss == 1 and _aon("sun2") else ((.2, .05), (.15, .07), (.11, .1), (.085, .14))):
            cv.ellipse(sx, sy, H * r, H * r, sun_c, alpha=a)
        cv.ellipse(sx, sy, H * .065, H * .065, sun_c)
        if scene["time"] == "sunset":
            # rule: a low sunset sun is cut by thin horizontal haze bands
            for k in range(3):
                yy = sy + H * (.012 + .02 * k)
                cv.poly([(sx - H * .07, yy), (sx + H * .07, yy), (sx + H * .07, yy + max(1, H * .007 * (k + 1))), (sx - H * .07, yy + max(1, H * .007 * (k + 1)))],
                        sky_at(scene, yy, y0), alpha=.75)
    pal = cloud_palette(scene)
    from . import skies as _sk
    if cv.ss == 1 and _sk.on("sk_cloud"):
        _sk.paint_clouds(cv, ctx, scene, rng, trace, overcast)   # wave 14 (skies): constructed, lit, per-weather clouds
        return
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
    if cv.ss == 1 and ("aurora" in (scene.get("features") or ()) or "starry" in (scene.get("text") or "")):
        from .atmos import on as _aon
        if _aon("aurora2"):
            n_cl = 0   # rule (night pixel round 3): a sky that is the show stays clear of clouds
    if cv.ss == 1 and scene["place"] == "jungle":
        from .atmos import on as _aon
        if _aon("junglesun"):
            n_cl = 0   # rule (night pixel2, junglesun): no clouds above a canopy - a cloud cut by the leaves read as a moon (critic3)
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
    from . import pixeltex
    if near[1] > near[0] and pixeltex.active(cv, "tuft"):
        grain = 0.0   # rule (pixel art): grass ground is clean depth bands; texture comes from drawn tufts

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
    if scene.get("setting2") == "garden" and cv.ss == 1:
        from .world import garden   # wave 13 (world): hedge, beds, striped lawn, gravel path
        return garden(cv, ctx, scene, rng, trace)
    draw_sky(cv, ctx, scene, rng, trace)
    W, H, y0 = cv.w, cv.h, ctx.y0
    autumn = scene.get("season") == "autumn"
    from .atmos import on as _aon, snowy as _snowy
    sn = _snowy(scene) and _aon("snowground")
    g = (150, 140, 70) if autumn else (95, 150, 80)
    if sn:
        g = (226, 232, 244)   # rule: snowy hills, a frosted blue-grey treeline
    # rule: three hill layers, bluer and paler with distance (atmospheric perspective)
    hills(cv, ctx, rng, mix(g, (70, 110, 150), .3 if not sn else .12), layers=((-.08, .05, .42),))
    treeline(cv, ctx, rng, (160, 110, 50) if autumn else (45, 95, 60) if not sn else (84, 104, 118), y0 - H * .045, H * .03, .3)
    hills(cv, ctx, rng, g, layers=((-.022, .022, .2), (-.006, .016, .06)))
    if sn:
        snow_ground(cv, ctx)   # rule (night pixel round 3): a snowy field is snow, not grass
    else:
        ground_plane(cv, ctx, (60, 112, 46) if not autumn else (120, 110, 50), (125, 180, 84) if not autumn else (175, 160, 80), grain=.25)
        if scene.get("lake") and cv.ss == 1 and not scene.get("crop"):
            from .world import lake   # wave 13 (world): a meadow lake
            lake(cv, ctx, scene, rng, trace)
        if scene.get("crop") and cv.ss == 1:
            from .world import crop_rows   # wave 13 (world): lavender / wheat / sunflower ... rows to a vanishing point
            crop_rows(cv, ctx, scene, rng, trace)
    trace.append("scene: field -> sky, layered hills, distant woods, grass")


def mountains(cv, ctx, scene, rng, trace):
    from .atmos import on as _aon_m
    draw_sky(cv, ctx, scene, rng, trace)
    W, H, y0, L = cv.w, cv.h, ctx.y0, ctx.L
    sd = 1 if ctx.sun[0] < W / 2 else -1      # shadow side (+1 = right faces are in shade)
    from . import nature as _nat   # wave 19 (nature, nt_ridge): designed ranges instead of the comb below
    _nt = _nat.on("nt_ridge") and _nat.ranges(cv, ctx, scene, rng, trace, snowy=_aon_m("snowground") and __import__("pydraw.atmos", fromlist=["snowy"]).snowy(scene), lake=bool(scene.get("lake")))
    for layer, (amp, hz) in enumerate(() if _nt else ((.38, .55), (.26, .32))):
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
        nk = 1.0
        if scene["time"] == "night" and _aon_m("nightpeaks"):
            # rule (night pixel round 3): night ranges are dark violet silhouettes, clearly darker than the horizon
            # glow (same-tone rock merged into the sky and left the snowcaps floating as triangles)
            rock, nk = ((26, 24, 44) if layer == 0 else (17, 15, 30)), .7
        cv.poly(pts + [(W * 1.1, y0 + 2), (-W * .1, y0 + 2)], rock)
        # rule: every peak has a lit face and a shaded face (one light source), which is what makes ranges read as 3D
        shade = scale(rock, nk) if nk != 1.0 else L.ground(mix((70, 68, 100), ctx.haze_color, hz))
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
    from .atmos import on as _aon, snowy as _snowy
    if _snowy(scene) and _aon("snowground"):
        hills(cv, ctx, rng, (225, 232, 245), layers=((-.01, .02, .25),))
        snow_ground(cv, ctx)
    elif scene.get("lake") and cv.ss == 1:
        from .world import lake   # wave 13 (world): a lake mirroring the range
        lake(cv, ctx, scene, rng, trace)
    else:
        hills(cv, ctx, rng, (90, 140, 80), layers=((-.01, .02, .25),))
        ground_plane(cv, ctx, (60, 110, 48), (120, 170, 84), grain=.25)
        if scene.get("crop") and cv.ss == 1:
            from .world import crop_rows   # wave 13 (world): tea / vines / lavender rows below the range
            crop_rows(cv, ctx, scene, rng, trace)
    trace.append("scene: mountains -> two shaded ranges with snowcaps")


def forest(cv, ctx, scene, rng, trace):
    if scene.get("setting2") == "forest2" and cv.ss == 1:
        from .world import forest_interior   # wave 13 (world): trunks in depth, canopy, floor, light shafts
        return forest_interior(cv, ctx, scene, rng, trace)
    draw_sky(cv, ctx, scene, rng, trace)
    W, H, y0, L = cv.w, cv.h, ctx.y0, ctx.L
    sd = 1 if ctx.sun[0] > W / 2 else -1
    # rule: a dense wall of pines in two hazy layers; each pine has a lit half toward the sun, and they overlap so
    # the band reads as woods rather than a countable row of trees
    from .atmos import on as _aon0
    autumn = scene.get("season") == "autumn" and cv.ss == 1 and _aon0("autumn2")
    if autumn:
        autumn_woods(cv, ctx, rng)
    for layer, hz in enumerate(() if autumn else (.5, .25)):
        x = -5
        col = L.ground(mix((35, 85, 50), ctx.haze_color, hz))
        lit = L.ground(mix((70, 125, 70), ctx.haze_color, hz))
        while x < W + 5:
            h = H * rng.uniform(.12, .22) * (1 + .2 * layer)
            cv.poly([(x - h * .22, y0 + 2), (x, y0 - h), (x + h * .22, y0 + 2)], col)
            cv.poly([(x, y0 - h), (x + sd * h * .22, y0 + 2), (x + sd * h * .06, y0 + 2)], lit)
            x += h * rng.uniform(.16, .26)
        cv.rows(y0 - H * .02 * (layer + 1), y0 + 2, lambda x, y, col=col: col)
    from .atmos import on as _aon, snowy as _snowy
    sn = _snowy(scene) and _aon("snowground")
    if sn:
        snow_ground(cv, ctx)
    elif autumn:
        ground_plane(cv, ctx, (96, 78, 40), (150, 120, 62), grain=.25)
        leaf_litter(cv, ctx, rng)
    else:
        ground_plane(cv, ctx, (50, 90, 40), (95, 140, 65), grain=.25)
        if scene.get("lake") and cv.ss == 1:
            from .world import lake   # wave 13 (world): a forest lake mirroring the pines
            lake(cv, ctx, scene, rng, trace)
    # rule: "in a forest" frames the scene with big dark pines at both edges (you're among the trees)
    W_, H_, y0_, L_ = cv.w, cv.h, ctx.y0, ctx.L
    if cv.ss == 1 and _aon("pines2"):
        framing_pines(cv, ctx, scene, sn)
    else:
        for side in (0, 1):
            tx = W_ * (.03 if side == 0 else .97)
            th = H_ * .9
            base = y0_ + (H_ - y0_) * .55
            cv.capsule(tx, H_, tx, base - th * .2, W_ * .02, L_.ground((60, 45, 32)))
            for k in range(4):
                yb = base - th * (.15 + .2 * k)
                half = W_ * (.15 - .025 * k)
                cv.poly([(tx - half, yb), (tx, yb - th * .32), (tx + half, yb)], L_.ground(scale((30, 75, 42), 1 - .06 * k)))
    trace.append("scene: forest -> layered treeline, framing pines")


def _snow_hi(cv):
    """rule (night pixel round 3, snowcool): pixel snow is a cool blue-white - the warm daylight grade turned the old
    pure white into cream sand"""
    if cv.ss == 1:
        from .atmos import on
        if on("snowcool"):
            return (230, 239, 255)
    return (250, 251, 255)


def _snow_bend(cv):
    """pixel snow drifts are long gentle swells (a strong bend made one big V-shaped lavender wedge)"""
    return 2.2 if _snow_hi(cv)[0] > 240 else .9


def snow_ground(cv, ctx):
    """snow drifts as the ground (shared by the snow setting and snowy forests / fields)"""
    W, H, y0, L = cv.w, cv.h, ctx.y0, ctx.L
    shade = (186, 198, 228) if _snow_hi(cv)[0] > 240 else (204, 214, 236)
    night_snow = _snow_hi(cv)[0] < 240 and ctx.time == "night"

    def drift(x, y):
        t = (y - y0) / (H - y0)
        r = math.sin((y - y0) / (H * (.035 + .07 * t)) + _snow_bend(cv) * math.sin(x / W * 5 + 1))
        k_ = .2 + .6 * max(0, r) * (.4 + .6 * t) - .1 * t
        if night_snow:   # rule (snowcool): moonlit snow is pale blue-grey, quiet drifts (the night tint made violet)
            return mix((132, 146, 188), (104, 118, 166), .3 + .5 * k_)
        return L.ground(mix(_snow_hi(cv), shade, k_))
    cv.poly([(0, y0 + 1), (W, y0 - 1), (W, H), (0, H)], drift)


AUTUMN = ((214, 104, 38), (232, 160, 44), (178, 52, 34), (196, 132, 52), (120, 110, 44))


def autumn_woods(cv, ctx, rng):
    """rule (night pixel round 3, autumn2): an autumn forest is a wall of round deciduous crowns in fall colours -
    a hazy far band, then a near row of overlapping crowns, each crown one flat colour with a lit cap toward the sun
    and a few dark trunks showing under them (pines stay green: only the framing pines)"""
    W, H, y0, L = cv.w, cv.h, ctx.y0, ctx.L
    u = H / 128.0
    sd = 1 if ctx.sun[0] > W / 2 else -1
    treeline(cv, ctx, rng, (190, 120, 60), y0 - H * .07, H * .06, .45)
    x = -4 * u
    while x < W + 4 * u:
        r = rng.uniform(5, 9) * u
        cy = y0 - r * rng.uniform(.6, 1.2)
        c = rng.choice(AUTUMN)
        cv.capsule(x, cy + r, x, y0 + 2, max(.6, .7 * u), L.ground((70, 50, 38)))
        cv.ellipse(x, cy, r, r * .85, L.ground(mix(c, ctx.haze_color, .18)))
        cv.ellipse(x + sd * r * .3, cy - r * .3, r * .55, r * .45, L.ground(mix(scale(c, 1.15), (255, 230, 160), .2)))
        x += r * rng.uniform(1.0, 1.5)
    cv.rows(y0 - H * .01, y0 + 2, lambda x, y: L.ground((92, 70, 40)))


def leaf_litter(cv, ctx, rng):
    """fallen leaves: 2-3 px flecks in fall colours on the ground, bigger toward the viewer (registered as drawn
    marks so the cleanup keeps them)"""
    W, H, y0 = cv.w, cv.h, ctx.y0
    keep = getattr(cv, "tex_keep", None)
    if keep is None:
        keep = cv.tex_keep = set()
    for _ in range(int(W * (H - y0) / (40 * (H / 128.0) ** 2))):
        y = int(y0 + 2 + (H - y0 - 3) * rng.random() ** .8)
        x = int(rng.uniform(0, W))
        t = (y - y0) / (H - y0)
        c = ctx.L.ground(rng.choice(AUTUMN))
        pts = [(0, 0)] + ([(1, 0)] if t > .25 else []) + ([(1, -1)] if t > .6 and rng.random() < .6 else [])
        for dx, dy in pts:
            xx, yy = x + dx, y + dy
            if 0 <= xx < W and 0 <= yy < H and not cv.ids[yy][xx]:
                p = cv.px[yy][xx]
                p[0], p[1], p[2] = c
                keep.add((yy, xx))


def framing_pines(cv, ctx, scene, snowy=False):
    """rule (night pixel round 3, pines2): the framing pines at the edges are drawn like pixel-art trees - stacked
    tiers with drooping saw-tooth branch tips, a lit edge toward the light, a dark trunk, snow on the tiers when the
    scene is snowy. Their pixels are recorded in ctx.near_bg (near scenery: fog stays off them, no cast shadows)."""
    W, H, y0, L = cv.w, cv.h, ctx.y0, ctx.L
    u = H / 128.0
    sd = 1 if ctx.sun[0] > W / 2 else -1
    cv.cur_id = -7
    for side in (0, 1):
        tx = W * (.02 if side == 0 else .98)
        base = y0 + (H - y0) * .62
        th = H * .95
        lit_side = (sd > 0) == (side == 0)   # the inner edge faces the light when the light is across the frame
        cv.poly([(tx - W * .018, H), (tx - W * .014, base - th * .3), (tx + W * .014, base - th * .3), (tx + W * .018, H)],
                L.ground((58, 42, 34)))
        n = 5
        for k in range(n):
            yb = base - th * (.1 + .16 * k)
            ytop = yb - th * .24
            half = W * (.17 - .026 * k)
            body = L.ground(scale((30, 72, 44), 1 - .05 * k)) if scene["time"] != "night" else (9, 12, 18)
            teeth = 4 + (n - k) // 2
            pts = [(tx, ytop)]
            for j in range(teeth, -teeth - 1, -1):   # saw-tooth bottom edge, right to left; tips droop outward
                f = j / teeth
                pts.append((tx + half * f, yb - (u * 2.2 if j % 2 else 0) + abs(f) * u * 1.5))
            cv.poly(pts, body)
            # lit edge: a thin band along the upper slope on the side facing the light
            s_ = 1 if (side == 0) == (sd > 0) else -1
            edge = scale((62, 112, 70), 1 - .05 * k)
            if scene["time"] == "night":
                edge = (44, 60, 78)   # moonlight catches the edge of the tiers, so the trees read against the dark
            cv.poly([(tx, ytop), (tx + s_ * half, yb + u), (tx + s_ * half * .82, yb + u), (tx + s_ * u * .5, ytop + u * 3)],
                    L.ground(edge) if scene["time"] != "night" else edge)
            if snowy:
                cv.poly([(tx, ytop), (tx + half * .55, ytop + (yb - ytop) * .55), (tx + half * .2, ytop + (yb - ytop) * .45),
                         (tx - half * .2, ytop + (yb - ytop) * .5), (tx - half * .55, ytop + (yb - ytop) * .55)], (236, 242, 252))
    cv.cur_id = None
    import numpy as _np
    I = _np.asarray(cv.ids)
    ctx.near_bg = cv.near_bg = I == -7
    for row in cv.ids:
        for x, v in enumerate(row):
            if v == -7:
                row[x] = 0


def snow(cv, ctx, scene, rng, trace):
    draw_sky(cv, ctx, scene, rng, trace)
    W, H, y0, L = cv.w, cv.h, ctx.y0, ctx.L
    # rule: snow scenes = pale blue far hills, a hazy frosted treeline band, then white drifts with blue-violet shade
    hills(cv, ctx, rng, (200, 212, 232), layers=((-.06, .04, .45),))
    treeline(cv, ctx, rng, (70, 90, 105), y0 - H * .045, H * .03, .35)
    hills(cv, ctx, rng, (236, 240, 248), layers=((-.02, .022, .15), (-.004, .015, .0)))
    shade = (186, 198, 228) if _snow_hi(cv)[0] > 240 else (204, 214, 236)
    night_snow = _snow_hi(cv)[0] < 240 and ctx.time == "night"

    def drift(x, y):
        t = (y - y0) / (H - y0)
        # rule: long soft drift bands (sin ridges stretched by perspective), lit on top, shaded below
        r = math.sin((y - y0) / (H * (.035 + .07 * t)) + _snow_bend(cv) * math.sin(x / W * 5 + 1))
        k_ = .2 + .6 * max(0, r) * (.4 + .6 * t) - .1 * t
        if night_snow:   # rule (snowcool): moonlit snow is pale blue-grey, quiet drifts (the night tint made violet)
            return mix((132, 146, 188), (104, 118, 166), .3 + .5 * k_)
        return L.ground(mix(_snow_hi(cv), shade, k_))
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
    if scene.get("setting2") == "canyon" and cv.ss == 1:
        from .world import canyon   # wave 13 (world): canyon walls with strata
        return canyon(cv, ctx, scene, rng, trace)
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
    ctx.water_rows = (y0 + 2 * H / 128 + 1, shore - 3 * H / 128)   # read by atmos (reflections, sun path)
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
    from . import pixeltex
    _ptex_ripple = pixeltex.active(cv, "ripple")
    for _ in range(int(30 * W / 384 * 2)):
        wy = rng.uniform(y0 + 2, shore - 1)
        # rule: sparkles cluster in a column under the sun (its reflection), sparse elsewhere
        wx = rng.gauss(sx, W * .08) if rng.random() < .5 else rng.uniform(0, W)
        if not _ptex_ripple:
            cv.capsule(wx, wy, wx + rng.uniform(2, 6) * u, wy, .4 * u, glint(scene), alpha=.45)
    if _ptex_ripple:
        pixeltex.ripples(cv, ctx, scene, rng, trace, y0 + 2 * u + 1, shore - 2, glint(scene), int(24 * W / 256))

    def sand(x, y):
        t = (y - shore) / (H - shore)
        # rule: sand = soft wind ripples (gentle bands) instead of speckle; darker wet band right below the foam
        rip = .5 + .5 * math.sin((y - shore) / (u * (1.6 + 3 * t)) + 1.5 * math.sin(x / W * 6))
        c = mix((244, 224, 176), (220, 192, 142), t * .5 + rip * .18)
        if y - shore < 3.5 * u:
            c = mix(c, (190, 160, 120), .5)
        return L.ground(c)
    cv.rows(shore, H, sand)
    if pixeltex.active(cv, "sand"):
        pixeltex.sand_marks(cv, ctx, scene, rng, trace, shore, int(40 * W / 256))
    cv.poly([(x, shore + u * (1.2 * math.sin(x / W * 19) + 1)) for x in range(0, W + 4, max(1, W // 64))] + [(W, shore - u), (0, shore - u)], (245, 250, 255), alpha=.85)
    cv.poly([(x, shore - 2.5 * u + u * (math.sin(x / W * 13 + 2))) for x in range(0, W + 4, max(1, W // 64))] + [(W, shore - 3 * u), (0, shore - 3 * u)], (230, 245, 250), alpha=.35)
    trace.append("scene: beach -> sea band, headland, foam line, wet sand, rippled sand")


def water(cv, ctx, scene, rng, trace, insts=()):
    draw_sky(cv, ctx, scene, rng, trace)
    W, H, y0, L = cv.w, cv.h, ctx.y0, ctx.L
    hills(cv, ctx, rng, mix((80, 125, 75), (70, 110, 150), .3), layers=((-.035, .03, .45),))
    treeline(cv, ctx, rng, (45, 95, 60), y0 + 1, H * .025, .3)
    from . import world as _world
    _wr = cv.ss == 1 and _world.on("settings2") and not scene.get("_frozen")
    if _wr and scene.get("harbour"):
        _world.harbour_town(cv, ctx, scene, rng, trace)   # wave 13 (world): a town on the far shore
    elif _wr and _world.on("shore") and _world.re.search(r"\b(pond|ponds|lake|lakes|lagoon|tarn|loch|mere|reservoir)\b",
                                                         (scene.get("text") or "").lower()) and not _world.re.search(
            r"\b(sea|ocean|beach|coast|island|waves)\b", (scene.get("text") or "").lower()):
        _world.shore_trees(cv, ctx, scene, rng, trace)   # wave 13 (world): something on the far shore to mirror
    top, hor = sky_colors(scene)
    wf, wn = water_colors(scene)
    cv.rows(y0 + 1, H, lambda x, y: L.ground(mix(wf, wn, ((y - y0) / (H - y0)) ** .8)))
    u = H / 128
    # rule: the far shore is mirrored as a soft dark band on the water right under it
    cv.rows(y0 + 1, y0 + 1 + H * .025, lambda x, y: L.ground(mix(mix((45, 95, 60), hor, .3), wf, .55)))
    if _wr and _world.on("reflect"):
        _world.reflect(cv, ctx, scene, rng, y0 + 1, H)   # wave 13 (world): still water mirrors the shore and sky
    sx = ctx.sun[0]
    from . import pixeltex
    _ptex_ripple = pixeltex.active(cv, "ripple")
    for _ in range(int(60 * W / 384 * 2)):
        wy = rng.uniform(y0 + 2, H)
        t = (wy - y0) / (H - y0)
        wx = rng.gauss(sx, W * .1) if rng.random() < .4 else rng.uniform(0, W)
        if not _ptex_ripple:
            cv.capsule(wx, wy, wx + (2 + 7 * t) * u, wy, .35 * u, glint(scene), alpha=.4)
    if _ptex_ripple:
        pixeltex.ripples(cv, ctx, scene, rng, trace, y0 + 1 + H * .025, H, glint(scene), int(50 * W / 256))
    ctx.waterline = True
    ctx.water_rows = (y0 + 1, H)   # read by atmos (reflections, moon path)
    # rule: things that can't float stand on a near bank, so a dog by a boat isn't wading
    landlubbers = [it for it in insts if it.info.get("setting") not in ("water", "underwater") and it.pose != "flying" and it.rel != "on"]
    if scene.get("_frozen") and getattr(cv, "ss", 2) == 1:
        landlubbers = []   # rule (night pixel2, frozen): skaters stand on the ice, not on a bank
    if landlubbers:
        bank = min(it.y for it in landlubbers) - (H - y0) * .1
        bank = max(y0 + (H - y0) * .25, bank)
        pts = [(x, bank + u * (1.5 * math.sin(x / W * 13 + 1) + .8 * math.sin(x / W * 31))) for x in range(0, W + 4, max(1, W // 64))]
        cv.poly(pts + [(W, H), (0, H)], lambda x, y: L.ground(mix((130, 170, 80), (70, 115, 50), (y - bank) / (H - bank) + fbm(x * .1 * 128 / H, y * .1 * 128 / H, 3) * .3)))
        cv.poly(pts + [(W, bank + 2 * u), (0, bank + 2 * u)], L.ground((200, 185, 140)), alpha=.8)
        ctx.water_rows = (y0 + 1, bank)
        trace.append("scene: water -> near bank for things that can't float")
    trace.append("scene: water -> far shore, ripples")


def street(cv, ctx, scene, rng, trace):
    if scene.get("setting2") in ("market", "square") and cv.ss == 1:
        from .world import square   # wave 13 (world): old-town square / market stalls / quay
        return square(cv, ctx, scene, rng, trace)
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
    cv.windows = getattr(cv, "windows", []) + [(wx, wy, ww, wh)]   # wave 15 (gbuf): windows are lights in the G-buffer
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
    if scene.get("setting2") == "shop" and cv.ss == 1:
        from .world import shop   # wave 13 (world): bakery / florist / art studio ... shelves full of goods
        return shop(cv, ctx, scene, rng, trace)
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
    _wflat = _wall_steps(cv)

    def wallc(x, y):
        glow = (.06 - .1 * abs(x - wcx) / W) if not night else (.14 - .25 * abs(x - lampx) / W)
        v = .94 + .04 * (y / y0) + max(-.03, glow) + .03 * _wt(cv) * (fbm(x * .05 * 128 / W, y * .05 * 128 / W, 13) - .5)
        if _wflat:
            v = _wflat(y, y0)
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
    ctx.room_window = (wx, wy, ww, wh)   # night pixel2: atmos.night_room lays the moonlight patch from it
    if scene.get("weather") in ("rain", "snow") and getattr(cv, "ss", 2) == 1:
        from .atmos import on as _aon
        if _aon("rainpane"):
            # rule (night pixel2, rainpane): the rain stays outside but shows on the glass - slanted streaks and
            # beads in the window (snow: flakes); "watching the rain" had a plain grey window
            for _ in range(int(ww * wh / (11 * u * u))):
                x, y = rng.uniform(wx + 1, wx + ww - 1), rng.uniform(wy + 1, wy + wh - 2 * u)
                b = cv.px[min(cv.h - 1, int(y))][min(cv.w - 1, int(x))]
                c = (min(255, b[0] + 30), min(255, b[1] + 32), min(255, b[2] + 38))   # a little lighter than the glass
                if scene["weather"] == "snow":
                    cv.ellipse(x, y, .5 * u, .5 * u, scale((250, 252, 255), k))
                elif rng.random() < .7:
                    cv.capsule(x, y, x - .4 * u, y + 3.2 * u, .35 * u, c, alpha=.85)
                else:
                    cv.ellipse(x, y, .45 * u, .55 * u, c)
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

        _far = _floor_far(cv)

        def fl(x, y):
            t = (y - y0) / (H - y0)
            a = int((x - W / 2) / (t + .05) / (W * .08))
            b = int((y - y0) / (H * .05))
            if _far and W * .08 * (t + .05) < _far * .45:
                # far tiles too narrow to draw: their rows only, in a soft two-tone (critic2: a flat band looked unfinished)
                return scale(fc, k * (.86 + .1 * (b % 2)) * (.85 + .22 * t))
            return scale(fc, k * (.84 + .14 * ((a + b) % 2)) * (.85 + .22 * t))
    else:
        floor = rng.choice([(165, 115, 75), (186, 142, 98), (146, 100, 68)])

        # floor: wooden planks converging to a vanishing point with thin seams (calm, not loud stripes)
        from .pixeltex import active as _pt_active, wood_tone
        _plank = _pt_active(cv, "plank")

        _far = _floor_far(cv)

        def fl(x, y):
            t = (y - y0) / (H - y0)
            uu = (x - W / 2) / (t + .08)
            pw = W * .12
            idx = math.floor(uu / pw)
            seam = (uu - idx * pw) < pw * .07 / (t + .3)
            if _far and pw * (t + .08) < _far:
                # far floor: planks narrower than a few pixels lose their grain and keep every third seam (a plain band
                # looked unfinished; every seam was streak noise)
                tone = .95
                seam = seam and idx % 3 == 0
            elif _plank:
                tone = .94 + .04 * ((idx * 7) % 3) / 2
                tone *= wood_tone(idx, (uu - idx * pw) / pw, (y - y0) / (H * .04 * (t + .3)), False) / .93
            else:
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
    if not night and getattr(cv, "ss", 2) == 1 and not scene.get("weather"):
        from .atmos import on as _aon, toks as _tk
        if _aon("sunpatch") and _tk(scene) & {"sun", "sunny", "sunlight", "sunbeam", "sunbeams", "sunshine", "sunlit", "sunlight"}:
            # rule (night pixel2, sunpatch): "in the sun" indoors = the window's light lies on the floor as a crisp
            # bright parallelogram with the mullion cross in shadow (the cat sleeps in it); was a faint smudge
            side = -1 if ctx.sun[0] < W / 2 else 1
            yt, yb = y0 + (H - y0) * .22, y0 + (H - y0) * .9
            sh_t, sh_b = -side * W * .05, -side * W * .28
            wl, wr = wx - ww * .1, wx + ww * 1.1
            k_ = 1.0
            for y in range(int(yt), min(H, int(yb))):
                v = (y - yt) / (yb - yt)
                grow = 1 + .9 * v
                xl = wcx + (wl - wcx) * grow + sh_t + (sh_b - sh_t) * v
                xr = wcx + (wr - wcx) * grow + sh_t + (sh_b - sh_t) * v
                row = cv.px[y]
                for x in range(max(0, int(xl)), min(W, int(xr) + 1)):
                    uu = (x - xl) / max(1.0, xr - xl)
                    if abs(uu - .5) < .035 or abs(v - .5) < .03:
                        continue   # the window cross throws its shadow
                    p_ = row[x]
                    p_[0] = min(255, p_[0] * 1.22 + 14); p_[1] = min(255, p_[1] * 1.18 + 10); p_[2] = min(255, p_[2] * 1.08 + 2)
            trace.append("scene: a sun patch from the window on the floor")
    if cv.ss == 1:
        from . import world as _world
        if _world.on("dress"):
            _world.dress_room(cv, ctx, scene, rng, trace, kind, (wx, wy, ww, wh))   # wave 13 (world): pictures, shelf, plant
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
    _wflat = _wall_steps(cv)

    def wallc(x, y):
        v = .93 + .05 * (y / y0) + .05 - .1 * abs(x - lsx) / W + .03 * _wt(cv) * (fbm(x * .05 * 128 / W, y * .05 * 128 / W, 13) - .5)
        if _wflat:
            v = _wflat(y, y0) + .01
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
            _table_edge(cv, ctx, scene, mix((246, 242, 234), cloth, .3), k, trace)
            if night:
                warm_night(cv, H)
            trace.append("scene: tabletop -> gingham tablecloth")
            return

    # rule: a wooden top is a few long boards parallel to the front edge, with fine horizontal grain
    from .pixeltex import active as _pt_active, wood_tone
    _plank = _pt_active(cv, "plank")

    def tb(x, y):
        t = (y - y0) / (H - y0)
        d = 1 / (t + .25)                       # perspective depth
        board = math.floor(d * 2.2)
        frac = d * 2.2 - board
        seam = frac < .06 + .06 * (1 - t)
        if _plank:
            # rule (pixel art): clean boards, straight seams, a few short grain strokes
            v = wood_tone(board, frac, x / (W * .09), seam) * (.92 + .16 * t)
            return scale(wood, k * v * litk(x, y))
        grain = fbm(x * .02 * 128 / W, d * 6, 7 + board)
        streak = .5 + .5 * math.sin(d * 40 + grain * 5)
        v = (.86 + .05 * ((board * 5) % 3) / 2 + .05 * streak + .16 * t)
        if seam:
            v *= .82
        return scale(wood, k * v * litk(x, y))
    cv.rows(y0, H, tb)
    cv.rows(y0, y0 + max(1, u), lambda x, y: scale(wood, k * .7))
    _table_edge(cv, ctx, scene, wood, k, trace)
    if night:
        warm_night(cv, H)
    trace.append("scene: tabletop -> wall, wooden table surface")


def _table_edge(cv, ctx, scene, top, k, trace):
    """rule: a tabletop close-up shows the table's front edge: a lit lip, the darker front face, then the shadowy
    room below, so the surface reads as a table and not a floor."""
    yE = scene.get("table_edge")
    if not yE:
        return
    W, H = cv.w, cv.h
    u = H / 128.0
    face = max(2, round(3 * u))
    lip = max(1, round(u * .7))
    cv.rows(yE, yE + lip, lambda x, y: scale(top, k * 1.12))
    cv.rows(yE + lip, yE + lip + face, lambda x, y: scale(top, k * (.62 - .06 * (y - yE) / face) * (.96 + .08 * fbm(x * .03, y * .3, 5))))

    def under(x, y):
        t = (y - yE - lip - face) / max(1, H - yE - lip - face)
        return scale(mix((70, 58, 52), (40, 34, 32), t), k)
    cv.rows(yE + lip + face, H, under)
    trace.append("scene: tabletop -> front edge of the table at y=%.0f" % yE)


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


STUDIO_BACKDROPS = [(92, 158, 168), (226, 146, 124), (222, 186, 96), (150, 182, 150), (168, 160, 212), (128, 172, 218),
                    (232, 196, 186), (196, 210, 222)]


def _subject_rgb(scene):
    from .understanding import COLORS
    from .registry import CONCEPTS
    for e in scene["entities"]:
        if e.get("color") in COLORS:
            return COLORS[e["color"]]
        dc = CONCEPTS.get(e["concept"], {}).get("default_color")
        if dc:
            return dc
    return None


def studio(cv, ctx, scene, rng, trace):
    """Seamless studio backdrop (cyclorama): one soft colour curving from wall to floor."""
    import colorsys
    W, H, y0, L = cv.w, cv.h, ctx.y0, ctx.L
    if EXP.get("studio", "color") == "color" and scene.get("style") is None:
        # rule: a product-shot backdrop is a soft coloured paper chosen to contrast with the subject's hue
        # (warm subject -> cool backdrop and vice versa); greys/whites get a gentle colour of their own
        sub = _subject_rgb(scene)
        opts = STUDIO_BACKDROPS
        if sub:
            hs, ss, vs = colorsys.rgb_to_hsv(*[c / 255 for c in sub])

            def contrast(b):
                hb, sb, vb = colorsys.rgb_to_hsv(*[c / 255 for c in b])
                dh = min(abs(hb - hs), 1 - abs(hb - hs)) if ss > .2 else .25
                return dh + .4 * abs(vb - vs)
            opts = sorted(opts, key=contrast, reverse=True)[:3]
        base = rng.choice(opts)
        trace.append("scene: studio backdrop colour %s chosen to contrast the subject" % (base,))
    else:
        base = rng.choice([(222, 224, 230), (236, 228, 214), (210, 222, 232), (228, 216, 222)])
    ctx.haze_color = base
    night = scene["time"] == "night"
    k = .45 if night else 1.0

    lx = W * (.42 if ctx.sun[0] < W / 2 else .58)

    def f(x, y):
        t = (y - y0) / (H - y0) if y > y0 else -((y0 - y) / y0)
        # rule: the backdrop darkens slightly toward the top and brightens where the floor meets the light
        v = .9 + .08 * (1 + t) if t < 0 else .98 - .1 * t
        # rule: a soft key-light pool on the backdrop behind the subject, falling off to the edges (a vignette)
        d = ((x - lx) / (W * .55)) ** 2 + ((y - y0 * .8) / (H * .6)) ** 2
        v *= .84 + .2 * max(0, 1 - d) if EXP.get("studio", "color") == "color" else .94 + .07 * max(0, 1 - d)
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


# ---------------------------------------------------------------- wave-6 settings (interiors, biomes, venues)
# rule: every background prop below stays scenery: hazed toward the wall/air colour, small, merged into rows or bands,
# and dropped entirely when the prompt itself names that kind of thing, so a counting prompt counts only its own objects
from .shading import _hash


def _wt(cv):
    """rule (night pixel round 3, flatwall): pixel-art walls are flat paint - the faint fbm paint texture posterised
    into big grey cloud smudges on the back wall (critic P3)"""
    if getattr(cv, "ss", 2) == 1:
        from .atmos import on
        if on("flatwall"):
            return 0.0
    return 1.0


def _wall_steps(cv):
    """rule (night pixel2 round 1, wallsteps): in pixel art the wall's light falls in flat horizontal steps (a darker
    ceiling band, then plain paint). The smooth window glow (x) plus height gradient (y) had diagonal iso-lines that
    the palette snapped into big pastel pyramids and grey diagonal wedges on bedroom / living-room walls."""
    if getattr(cv, "ss", 2) == 1:
        from .atmos import on
        if on("flatwall") and on("wallsteps"):
            return lambda y, y0: .9 if y < y0 * .07 else .96
    return None


def _floor_far(cv):
    """rule (night pixel2, floorfar): in pixel art, plank seams converging toward the back wall turned the far floor
    into a band of streak noise; planks narrower than ~5 px on screen are drawn as plain floor"""
    if getattr(cv, "ss", 2) == 1:
        from .atmos import on
        if on("floorfar"):
            return 8.0 * cv.h / 192.0
    return 0.0


def _has(scene, *names):
    """True when the prompt names one of these things itself (then the background must not add more of them)."""
    for e in scene.get("entities", []):
        if e.get("concept") in names or e.get("word") in names:
            return True
    return False


def _rect(cv, x0, y0, x1, y1, col, alpha=1.0):
    cv.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], col, alpha)


def _ridge(cv, crest, y_top, y_bot, color):
    """Fill below the curve y = crest(x) down to y_bot; one AA edge pixel in smooth mode, crisp in pixel mode.
    Much cheaper than a many-vertex poly for big background masses."""
    aa = cv.ss > 1
    call = callable(color)
    cs = [crest(x + .5) for x in range(cv.w)]
    for y in range(max(0, int(y_top)), min(cv.h, int(math.ceil(y_bot)))):
        row = cv.px[y]
        for x in range(cv.w):
            cy = cs[x]
            if aa:
                a = y + 1 - cy
                if a <= 0:
                    continue
                if a > 1:
                    a = 1
            else:
                if y + .5 < cy:
                    continue
                a = 1
            c = color(x + .5, y + .5) if call else color
            p = row[x]
            p[0] += (c[0] - p[0]) * a
            p[1] += (c[1] - p[1]) * a
            p[2] += (c[2] - p[2]) * a


def _bumps(W, ph, f1, f2, k=.5):
    """Scalloped crown profile in [0, 1]: |sin| bumps give rounded canopy tops (no single crown stands out)."""
    return lambda x: (abs(math.sin(x / W * f1 + ph)) ** k * .6 + abs(math.sin(x / W * f2 + ph * 1.7)) ** k * .4)


def _floor(cv, ctx, kind, c1, k=1.0, c2=None, pools=(), reflect=0.0, seed=21):
    """Interior floor in one-point perspective. kind: planks | checker | tiles | carpet | stone | concrete."""
    W, H, y0 = cv.w, cv.h, ctx.y0
    u = H / 128.0
    c2 = c2 or scale(c1, .8)
    src = [list(map(tuple, r)) for r in cv.px[:int(y0) + 1]] if reflect else None

    def fl(x, y):
        t = (y - y0) / (H - y0)
        d = 1 / (t + .12)
        v, c = 1.0, c1
        if kind == "planks":
            uu = (x - W / 2) / (t + .08)
            pw = W * .12
            idx = math.floor(uu / pw)
            v = (.94 + .04 * ((idx * 7) % 3) / 2) * (.86 if (uu - idx * pw) < pw * .07 / (t + .3) else 1)
        elif kind == "checker":
            # rule: perspective checks are big and fade to their average toward the horizon, where they would alias
            # into moire at pixel-art resolution
            a = math.floor((x - W / 2) / (t + .05) / (W * .16))
            b = math.floor(d * .75)
            c = mix(mix(c1, c2, .5), c1 if (a + b) % 2 else mix(c1, c2, .7), min(1, (t - .04) / .3))
        elif kind in ("tiles", "stone"):
            sz = .1 if kind == "tiles" else .17
            uu = (x - W / 2) / (t + .05) / (W * sz)
            dd = d * (1.4 if kind == "tiles" else .9)
            fu, fd = uu - math.floor(uu), dd - math.floor(dd)
            if kind == "stone":   # rule: stone flags vary tone flag by flag; tiles stay uniform
                v = .9 + .12 * _hash(int(math.floor(uu + .5 * (math.floor(dd) % 2))), int(math.floor(dd)), seed)
                fu = (uu + .5 * (math.floor(dd) % 2)) % 1
            if t > .06 and (fu < .05 / (t + .3) or fd < .1 * (1.2 - t)):
                v *= .82
        elif kind == "carpet":
            v = .95 + .08 * (fbm(x * .08 * 128 / W, y * .2 * 128 / H, seed) - .5)
        elif kind == "concrete":
            v = .92 + .14 * (fbm(x * .03 * 128 / W / (t + .3), y * .08 * 128 / H / (t + .3), seed) - .5)
            uu = (x - W / 2) / (t + .05) / (W * .3)
            if t > .1 and ((uu - math.floor(uu)) < .025 / (t + .2) or (d * .6) % 1 < .04):
                v *= .88
        v *= .84 + .2 * t
        for (px_, py_, rx, ry, s) in pools:
            q = 1 - ((x - px_) / rx) ** 2 - ((y - py_) / ry) ** 2
            if q > 0:
                v += s * q
        col = scale(c, k * v)
        if src is not None and t < .4:
            # rule: a glossy floor mirrors a blurred, faded copy of the wall right above the base line
            ry_ = int(2 * y0 - y)
            if 0 <= ry_ < len(src):
                col = mix(col, src[ry_][min(cv.w - 1, int(x))], reflect * (1 - t / .4))
        return col
    cv.rows(y0, H, fl)
    cv.rows(y0, y0 + max(1, u), lambda x, y: scale(fl(x, y), .7))


def _pendant(cv, x, yb, u, shade, night, cord_top=0):
    """Hanging lamp: cord, glow rings, cone shade, bright rim (warm light source for lamp-lit interiors)."""
    cv.capsule(x, cord_top, x, yb - 3 * u, .35 * u, (40, 32, 28))
    for r, a in ((16, .05), (10, .08), (6, .13)):
        cv.ellipse(x, yb + u, r * u, r * u * .75, (255, 214, 140), alpha=a * (1.7 if night else 1))
    cv.poly([(x - 2 * u, yb - 3.5 * u), (x + 2 * u, yb - 3.5 * u), (x + 4.5 * u, yb), (x - 4.5 * u, yb)], shade)
    _rect(cv, x - 4 * u, yb - .2 * u, x + 4 * u, yb + .8 * u, (255, 236, 186))


def _aurora2(cv, ctx, rng, strength=1.0, scene=None):
    """rule (night pixel round 3, aurora2): an aurora is 2 curtains hanging from the sky: a bright green lower hem on
    a slow wave, vertical rays rising from it in 2-3 px groups of different height, fading in 3 flat steps from
    green to teal to violet at the top. Painted only on sky pixels (hills, trees and clouds stay in front)."""
    W, H, y0 = cv.w, cv.h, ctx.y0
    u = H / 128.0
    steps = ((.28, (160, 255, 190), .92), (.62, (70, 225, 165), .62), (1.0, (160, 100, 240), .38))
    for kk in range(2):
        hem = y0 * (.5 + .16 * kk) if kk == 0 else y0 * .36
        ph, f1 = rng.uniform(0, 6), rng.uniform(3.5, 6)
        x0, x1 = (0, W) if kk == 0 else (int(W * rng.uniform(.0, .3)), int(W * rng.uniform(.6, 1.0)))
        k = strength * (1.0 if kk == 0 else .7)
        x = x0
        while x < x1:
            g = rng.choice((2, 2, 3))
            ln = y0 * rng.uniform(.18, .34) * (.6 + .4 * abs(math.sin(x / W * 7 + ph)))
            for xx in range(x, min(x1, x + g)):
                yb = hem + math.sin(xx / W * f1 + ph) * H * .06 + math.sin(xx / W * 15 + ph * 2) * H * .012
                # fade at the curtain's ends
                e = min(1.0, (xx - x0) / (W * .12) + .2, (x1 - xx) / (W * .12) + .2)
                prev = yb
                for frac, col, a in steps:
                    yt = yb - ln * frac
                    for yy in range(max(0, int(yt)), min(int(y0), int(prev) + 1)):
                        p = cv.px[yy][xx]
                        ref = sky_at(scene, yy, y0)
                        if abs(p[0] - ref[0]) + abs(p[1] - ref[1]) + abs(p[2] - ref[2]) > 60 and sum(p) < 600:
                            continue   # not sky (hill, tree, cloud): stays in front
                        aa = min(1.0, a * k * e)
                        p[0] += (col[0] - p[0]) * aa; p[1] += (col[1] - p[1]) * aa; p[2] += (col[2] - p[2]) * aa
                    prev = yt
            x += g


def _aurora(cv, ctx, rng, strength=1.0, scene=None):
    """rule: aurora = curtains of vertical light from a wavy top edge, bright at the top and fading downward,
    green with a violet fringe; shimmer comes from per-column brightness."""
    W, H, y0 = cv.w, cv.h, ctx.y0
    from .atmos import on as _aon
    if cv.ss == 1 and scene is not None and _aon("aurora2"):
        return _aurora2(cv, ctx, rng, strength, scene)
    for kk, (col, a0) in enumerate((((90, 240, 160), .55 * strength), ((150, 120, 240), .3 * strength))):
        base = y0 * (.18 + .14 * kk)
        ph = rng.uniform(0, 6)
        for x in range(0, W):
            yy = base + math.sin(x / W * 5 + ph) * H * .05 + math.sin(x / W * 13 + ph) * H * .015
            shimmer = .55 + .45 * abs(math.sin(x * .7 + ph) * math.sin(x * .23))
            ln = H * (.14 + .06 * math.sin(x / W * 9 + ph))
            for j in range(4):
                _rect(cv, x, yy + ln * j / 4, x + 1, yy + ln * (j + 1) / 4, col, alpha=a0 * shimmer * (1 - j / 4) ** 1.3)


def _skyline(cv, ctx, scene, rng, base, hmin, hmax, hz, night, pal=None, wmin=.06, wmax=.12, lit=.5):
    """One row of flat towers standing on y=base; windows lit at night."""
    W, H, L = cv.w, cv.h, ctx.L
    u = H / 128.0
    x = -2
    while x < W:
        bw = W * rng.uniform(wmin, wmax)
        bh = H * rng.uniform(hmin, hmax)
        c = L.ground(mix(rng.choice(pal) if pal else (120, 135, 165), ctx.haze_color, hz))
        c = scale(c, rng.uniform(.94, 1.05))
        _rect(cv, x, base - bh, x + bw, base + 1, c)
        if night:
            for _ in range(int(bw * bh / (12 * u * u) * lit)):
                wx_, wy_ = rng.uniform(x + 1, x + bw - 2), rng.uniform(base - bh + 2, base - 2)
                _rect(cv, wx_, wy_, wx_ + u, wy_ + u, (240, 200, 120), alpha=.75)
        x += bw + W * rng.uniform(0, .02)


# ---------------------------------------------------------------- interiors
def restaurant(cv, ctx, scene, rng, trace):
    W, H, y0 = cv.w, cv.h, ctx.y0
    u = H / 128.0
    night = scene["time"] == "night"
    k = .62 if night else 1.0
    ctx.haze_color = (190, 150, 120)
    # rule: restaurant = deep warm wall colour, dark wood wainscot, white-clothed tables along the back wall, warm pendant lamps
    wall = rng.choice([(150, 62, 58), (70, 100, 82), (176, 128, 80)])
    lamps = [W * .32, W * .68]
    ly = y0 * .36

    def glow(x, y):
        g = 0
        for lx in lamps:
            q = 1 - ((x - lx) / (W * .22)) ** 2 - ((y - ly) / (H * .3)) ** 2
            g += q if q > 0 else 0
        return g
    cv.rows(0, y0, lambda x, y: scale(wall, k * (.84 + (.2 if night else .1) * glow(x, y) + .05 * y / y0
                                                + .03 * _wt(cv) * (fbm(x * .05 * 128 / W, y * .05 * 128 / W, 17) - .5))))
    wy0 = y0 * .62
    panel = (96, 62, 42)
    pw = W * .125
    cv.rows(wy0, y0, lambda x, y: scale(panel, k * ((.78 if (x % pw) < max(1, u) else .95) + .12 * glow(x, y))))
    _rect(cv, 0, wy0, W, wy0 + max(1, u), scale(panel, k * 1.3))
    if not _has(scene, "dining table", "table"):
        # rule: background tables are pale cloth shapes pulled toward the wall colour (soft, never crisp objects),
        # each with a tiny candle glow on top
        cloth = mix((246, 242, 232), wall, .3)
        x = W * rng.uniform(.02, .08)
        while x < W - W * .06:
            tw, th = W * .14, H * .055
            top = y0 - th
            _rect(cv, x - tw * .05, top - .8 * u, x + tw * 1.05, top + .6 * u, scale(cloth, k * 1.06))
            cv.poly([(x - tw * .05, top + .6 * u), (x + tw * 1.05, top + .6 * u), (x + tw * 1.1, y0), (x - tw * .1, y0)],
                    lambda xx, yy, x=x: scale(cloth, k * (.86 if int((xx - x) / (2 * u)) % 2 else .94)))
            cv.ellipse(x + tw / 2, top - 1.6 * u, 1.6 * u, 1.6 * u, (255, 210, 120), alpha=.35 if not night else .6)
            cv.ellipse(x + tw / 2, top - 1.4 * u, .6 * u, .8 * u, (255, 236, 170))
            x += W * rng.uniform(.22, .27)
    fc = rng.random() < .5
    _floor(cv, ctx, "checker" if fc else "planks", (64, 48, 40) if fc else (120, 76, 50), k, c2=(170, 150, 122),
           pools=[(lx, y0 + (H - y0) * .25, W * .2, (H - y0) * .3, .14 if night else .06) for lx in lamps])
    if night:
        warm_night(cv, H)
    for wx in (W * .05, W * .81):
        window(cv, ctx, scene, k, wx, y0 * .14, W * .14, y0 * .38)
    for lx in lamps:
        _pendant(cv, lx, ly, u, scale((170, 120, 50), max(.8, k)), night)
    trace.append("scene: restaurant -> warm wall, wainscot, clothed tables along the back, pendant lamps")


def cafe(cv, ctx, scene, rng, trace):
    W, H, y0 = cv.w, cv.h, ctx.y0
    u = H / 128.0
    night = scene["time"] == "night"
    k = .62 if night else 1.0
    ctx.haze_color = (210, 190, 165)
    sun_r = ctx.sun[0] > W / 2
    # rule: cafe = exposed-brick wall behind a counter (espresso machine, shelf of jars) and a big shop window on the
    # sun side; light and airy where the restaurant is dark and warm
    brick = rng.choice([(176, 92, 66), (160, 100, 80)])
    bx0, bx1 = (0, W * .58) if sun_r else (W * .42, W)
    plain = rng.choice([(236, 224, 200), (196, 212, 192)])

    def wallc(x, y):
        if bx0 <= x <= bx1:
            r = int(y / (2.5 * u))
            off = 3 * u if r % 2 else 0
            mortar = (y % (2.5 * u)) < max(1, .6 * u) or ((x + off) % (6 * u)) < max(1, .6 * u)
            tone = .9 + .14 * _hash(int((x + off) / (6 * u)), r, 5)
            return scale((200, 190, 175) if mortar else brick, k * (.85 if mortar else tone))
        return scale(plain, k * (.95 + .03 * y / y0))
    cv.rows(0, y0, wallc)
    cx0, cx1 = bx0 + W * .04, bx1 - W * .04
    if not _has(scene, "jar", "bottle", "cup", "mug"):
        for sy in (y0 * .2, y0 * .38):   # rule: two shelves of small jars/tins = cafe stock, too small to count
            _rect(cv, cx0, sy, cx1, sy + max(1, u), scale((120, 80, 50), k))
            xx = cx0 + u
            while xx < cx1 - 2 * u:
                c = rng.choice([(110, 70, 40), (230, 220, 200), (90, 110, 90), (170, 60, 50)])
                hh = rng.uniform(2.5, 4) * u
                _rect(cv, xx, sy - hh, xx + 2 * u, sy, scale(mix(c, plain, .2), k))
                xx += rng.uniform(2.6, 3.6) * u
    ct = y0 - H * .11
    if not _has(scene, "coffee machine", "espresso machine"):
        mx = (cx0 + cx1) / 2 + W * rng.uniform(-.1, .1)
        _rect(cv, mx - 5 * u, ct - 7 * u, mx + 5 * u, ct, scale((185, 190, 196), k))   # chrome espresso machine
        _rect(cv, mx - 5 * u, ct - 7 * u, mx + 5 * u, ct - 5.5 * u, scale((60, 60, 66), k))
        _rect(cv, mx - 3 * u, ct - 3 * u, mx + 3 * u, ct - 2 * u, scale((60, 60, 66), k))
    _rect(cv, cx0 - u, ct - u, cx1 + u, ct + u, scale((222, 216, 206), k))   # stone counter top
    cv.poly([(cx0, ct + u), (cx1, ct + u), (cx1, y0), (cx0, y0)],
            lambda x, y: scale((130, 88, 58), k * (.8 if (x - cx0) % (4 * u) < max(1, .6 * u) else .95)))
    wx = W * .63 if sun_r else W * .05
    floor_c = rng.choice([((236, 232, 222), (70, 70, 74)), ((178, 128, 88), None)])
    _floor(cv, ctx, "checker" if floor_c[1] else "planks", floor_c[0], k, c2=floor_c[1],
           pools=[(wx + W * .16, y0 + (H - y0) * .4, W * .25, (H - y0) * .4, .0 if night else .07)])
    if night:
        warm_night(cv, H)
    window(cv, ctx, scene, k, wx, y0 * .1, W * .32, y0 * .6)
    for lx in (cx0 + (cx1 - cx0) * .25, cx0 + (cx1 - cx0) * .75):
        _pendant(cv, lx, y0 * .12, u, scale((40, 70, 60), max(.8, k)), night)
    trace.append("scene: cafe -> brick wall, counter + espresso machine, shelf of jars, shop window, pendant lamps")


def library(cv, ctx, scene, rng, trace):
    W, H, y0 = cv.w, cv.h, ctx.y0
    u = H / 128.0
    night = scene["time"] == "night"
    k = .6 if night else 1.0
    ctx.haze_color = (170, 140, 110)
    wood = rng.choice([(110, 70, 44), (130, 86, 54)])
    cv.rows(0, y0, lambda x, y: scale(wood, k * (.55 + .1 * y / y0)))   # deep shelf backs
    # rule: library = the whole back wall is bookcases; each shelf row is packed with upright muted spines of varied
    # height and width, with an occasional gap or lying stack; one tall window between units shows the time of day
    units = 4
    uw = W / units
    win_unit = 1 if ctx.sun[0] < W / 2 else 2
    sh = y0 * .155
    spines = [(120, 42, 40), (42, 62, 104), (52, 92, 62), (156, 116, 52), (92, 62, 42), (204, 186, 146), (104, 52, 84), (60, 60, 64)]
    nrows = int((y0 - H * .04) / sh)
    for ui in range(units):
        ux = ui * uw
        if ui == win_unit:
            continue
        for r in range(nrows):
            yb = y0 * .04 + sh * (r + 1)
            xx = ux + 2 * u
            while xx < ux + uw - 2 * u:
                if rng.random() < .05:
                    xx += 3 * u
                    continue
                bw = rng.choice([1, 1, 1.5, 2]) * u
                bh = sh * rng.uniform(.55, .88)
                c = scale(mix(rng.choice(spines), wood, .18), k * rng.uniform(.88, 1.06))
                if rng.random() < .04 and xx + 5 * u < ux + uw - 2 * u:   # a lying stack
                    for s in range(3):
                        _rect(cv, xx, yb - (s + 1) * 1.2 * u, xx + 5 * u, yb - s * 1.2 * u, scale(mix(rng.choice(spines), wood, .18), k))
                    xx += 5.5 * u
                    continue
                _rect(cv, xx, yb - bh, xx + bw, yb, c)
                _rect(cv, xx, yb - bh, xx + bw, yb - bh + max(1, .6 * u), scale(c, 1.2))
                xx += bw + (u if rng.random() < .08 else 0)
            _rect(cv, ux, yb, ux + uw, yb + 1.3 * u, scale(wood, k * 1.12))   # shelf board
        for sx in (ux, ux + uw - 2 * u):   # stiles
            _rect(cv, sx, 0, sx + 2 * u, y0, scale(wood, k * .95))
    _rect(cv, 0, y0 - H * .035, W, y0, scale(wood, k * .9))   # plinth
    _rect(cv, 0, 0, W, y0 * .04 + u, scale(wood, k * .85))   # cornice
    carpet = rng.random() < .6
    _floor(cv, ctx, "carpet" if carpet else "planks", rng.choice([(120, 40, 40), (44, 80, 60)]) if carpet else (140, 92, 60), k)
    if night:
        warm_night(cv, H)
    wx = win_unit * uw + uw * .2
    _rect(cv, win_unit * uw, 0, (win_unit + 1) * uw, y0 - H * .035, scale(wood, k * .9))
    window(cv, ctx, scene, k, wx, y0 * .12, uw * .6, y0 * .66)
    trace.append("scene: library -> bookcase walls packed with spines, tall window, carpet")


def classroom(cv, ctx, scene, rng, trace):
    W, H, y0 = cv.w, cv.h, ctx.y0
    u = H / 128.0
    night = scene["time"] == "night"
    k = .6 if night else 1.0
    ctx.haze_color = (210, 210, 195)
    wall = rng.choice([(236, 230, 206), (206, 222, 200), (214, 222, 232)])
    sun_r = ctx.sun[0] > W / 2
    cv.rows(0, y0, lambda x, y: scale(wall, k * (.95 + .04 * y / y0 + .02 * _wt(cv) * (fbm(x * .05 * 128 / W, y * .05 * 128 / W, 31) - .5))))
    cv.rows(y0 * .7, y0, lambda x, y: scale(mix(wall, (120, 150, 150), .35), k))
    # rule: classroom = a big green chalkboard (wood frame, chalk tray, faint erased smudges, never any writing),
    # tall windows on the sun side, and a row of small desks along the back wall
    bx0, bx1 = (W * .1, W * .66) if sun_r else (W * .34, W * .9)
    by0, by1 = y0 * .14, y0 * .6
    _rect(cv, bx0 - 2 * u, by0 - 2 * u, bx1 + 2 * u, by1 + 2 * u, scale((150, 106, 66), k))
    cv.poly([(bx0, by0), (bx1, by0), (bx1, by1), (bx0, by1)],
            lambda x, y: scale(mix((44, 88, 66), (104, 136, 116), .35 * fbm(x * .06 * 128 / W, y * .1 * 128 / H, 33) ** 2), k))
    _rect(cv, bx0 - 2 * u, by1 + 2 * u, bx1 + 2 * u, by1 + 3.5 * u, scale((176, 130, 86), k))
    cv.ellipse(bx0 + (bx1 - bx0) * .2, by1 + 1.5 * u, 1.4 * u, .5 * u, scale((250, 250, 245), k))
    if not _has(scene, "desk", "dining table", "table", "school desk"):
        x = W * rng.uniform(0, .05)
        dc = mix((196, 160, 110), wall, .35)
        while x < W:
            dt = y0 - H * .055
            _rect(cv, x, dt, x + W * .13, dt + 1.2 * u, scale(dc, k))
            for lx in (x + u, x + W * .13 - 2 * u):
                _rect(cv, lx, dt + 1.2 * u, lx + u, y0, scale(mix((90, 96, 104), wall, .35), k))
            _rect(cv, x + 2 * u, dt + 1.2 * u, x + W * .13 - 3 * u, dt + 3.5 * u, scale(dc, k * .82))
            x += W * .2
    _floor(cv, ctx, "tiles", rng.choice([(196, 192, 180), (176, 186, 190)]), k)
    if night:
        warm_night(cv, H)
    wx = W * .75 if sun_r else W * .04
    window(cv, ctx, scene, k, wx, y0 * .12, W * .2, y0 * .5)
    trace.append("scene: classroom -> green chalkboard (blank), windows, row of desks at the back, tiled floor")


def supermarket(cv, ctx, scene, rng, trace):
    W, H, y0 = cv.w, cv.h, ctx.y0
    u = H / 128.0
    night = scene["time"] == "night"
    k = .92 if night else 1.0   # rule: a supermarket is lit by its own tubes, so night barely dims it
    ctx.haze_color = (220, 220, 215)
    band = rng.choice([(200, 60, 50), (50, 130, 80), (40, 96, 170), (236, 150, 40)])
    cv.rows(0, y0, lambda x, y: scale((236, 236, 232), k))
    _rect(cv, 0, y0 * .1, W, y0 * .22, scale(band, k))   # brand-colour wall band (no lettering)
    _rect(cv, 0, y0 * .22, W, y0 * .22 + max(1, u), scale(band, k * .7))
    for lx in (W * .2, W * .5, W * .8):   # fluorescent strip lights
        cv.ellipse(lx, y0 * .04, W * .14, H * .04, (255, 255, 240), alpha=.18)
        _rect(cv, lx - W * .1, y0 * .03, lx + W * .1, y0 * .03 + 1.2 * u, (252, 252, 246))
    # rule: supermarket = the back wall is white metal shelving packed with saturated product facings in runs of the
    # same colour (that run pattern is what reads as "shop shelf" rather than books)
    pal = [(220, 50, 40), (250, 200, 40), (40, 110, 200), (60, 170, 80), (240, 130, 30), (200, 60, 140), (240, 240, 235), (140, 80, 40)]
    top = y0 * .27
    nsh = 4
    sp = (y0 - H * .04 - top) / nsh
    for s in range(nsh):
        yb = top + sp * (s + 1)
        xx = 0
        while xx < W:
            c = rng.choice(pal)
            pw = rng.choice([2, 3, 3, 4]) * u
            ph = sp * rng.uniform(.5, .82)
            label = rng.random() < .5
            for _ in range(rng.randint(3, 7)):
                _rect(cv, xx, yb - ph, xx + pw - max(.5, .4 * u), yb, scale(c, k))
                _rect(cv, xx, yb - ph, xx + pw - max(.5, .4 * u), yb - ph + max(1, .6 * u), scale(mix(c, (255, 255, 255), .35), k))
                if label:
                    _rect(cv, xx, yb - ph * .55, xx + pw - max(.5, .4 * u), yb - ph * .35, scale(mix(c, (255, 255, 255), .7), k))
                xx += pw
                if xx >= W:
                    break
        _rect(cv, 0, yb, W, yb + 1.6 * u, scale((214, 216, 220), k))   # shelf edge
        _rect(cv, 0, yb + 1.6 * u, W, yb + 2.1 * u, scale((150, 150, 156), k))
    for sx in (W * .33, W * .66):
        _rect(cv, sx - u, top - sp * .3, sx + u, y0, scale((190, 192, 198), k))
    _rect(cv, 0, y0 - H * .04, W, y0, scale((96, 98, 104), k))   # kick plate
    _floor(cv, ctx, "tiles", (226, 226, 222), k, reflect=.28)
    trace.append("scene: supermarket -> product-packed shelving, brand band, strip lights, glossy tiles")


TOOLS = ("hammer", "wrench", "saw", "screwdriver", "pliers", "drill", "scissors", "axe", "shovel", "tool")


def garage(cv, ctx, scene, rng, trace):
    W, H, y0 = cv.w, cv.h, ctx.y0
    u = H / 128.0
    night = scene["time"] == "night"
    k = .7 if night else 1.0
    ctx.haze_color = (180, 180, 175)
    blk = rng.choice([(186, 184, 174), (160, 172, 184)])
    sun_r = ctx.sun[0] > W / 2

    # rule: garage = cinder-block wall, a ribbed roll-up door with a row of small windows, a pegboard of tool
    # silhouettes over a workbench, one fluorescent tube, stained concrete floor
    def wallc(x, y):
        r = int(y / (3 * u))
        off = 4 * u if r % 2 else 0
        mortar = (y % (3 * u)) < max(1, .6 * u) or ((x + off) % (8 * u)) < max(1, .6 * u)
        return scale(blk, k * (.86 if mortar else .96 + .05 * _hash(int((x + off) / (8 * u)), r, 7)))
    cv.rows(0, y0, wallc)
    dx0, dx1 = (W * .5, W * .96) if sun_r else (W * .04, W * .5)
    dy0 = y0 * .18
    door = (222, 222, 214)
    _rect(cv, dx0 - 2 * u, dy0 - 2 * u, dx1 + 2 * u, y0, scale((110, 110, 112), k))
    cv.poly([(dx0, dy0), (dx1, dy0), (dx1, y0), (dx0, y0)],
            lambda x, y: scale(door, k * (.8 if ((y - dy0) % (3 * u)) < max(1, .7 * u) else .97)))
    wy = dy0 + (y0 - dy0) * .25
    n = 4
    pw = (dx1 - dx0) / n
    for i in range(n):
        x0 = dx0 + pw * i + pw * .15
        cv.poly([(x0, wy), (x0 + pw * .7, wy), (x0 + pw * .7, wy + 3 * u), (x0, wy + 3 * u)],
                lambda x, y: sky_at(scene, ctx.y0 * .6, ctx.y0) if scene["time"] != "night" else (30, 36, 70))
    px0, px1 = (W * .06, W * .44) if sun_r else (W * .56, W * .94)
    py0, py1 = y0 * .22, y0 * .62
    _rect(cv, px0, py0, px1, py1, scale((176, 140, 96), k))
    yy = py0 + 1.5 * u
    while yy < py1 - u:
        xx = px0 + 1.5 * u
        while xx < px1 - u:
            _rect(cv, xx, yy, xx + max(.6, .5 * u), yy + max(.6, .5 * u), scale((120, 92, 60), k))
            xx += 3 * u
        yy += 3 * u
    if not _has(scene, *TOOLS):
        tc = scale((70, 72, 78), k)
        w = px1 - px0
        hx = px0 + w * .18
        cv.capsule(hx, py0 + 4 * u, hx, py1 - 4 * u, .8 * u, tc)                     # hammer
        _rect(cv, hx - 3 * u, py0 + 3 * u, hx + 3 * u, py0 + 5.5 * u, tc)
        wx_ = px0 + w * .42
        cv.capsule(wx_, py0 + 6 * u, wx_, py1 - 4 * u, .8 * u, tc)                   # wrench
        cv.ellipse(wx_, py0 + 5 * u, 2.2 * u, 2.2 * u, tc)
        cv.ellipse(wx_, py0 + 4 * u, 1 * u, 1.3 * u, scale((176, 140, 96), k))
        sx_ = px0 + w * .62                                                           # saw
        cv.poly([(sx_, py0 + 4 * u), (sx_ + w * .3, py0 + 4 * u), (sx_ + w * .3, py0 + 8 * u)], tc)
        _rect(cv, sx_ - 2 * u, py0 + 3 * u, sx_ + u, py0 + 7 * u, scale((150, 60, 40), k))
    bt = y0 * .7
    _rect(cv, px0 - 2 * u, bt, px1 + 2 * u, bt + 2 * u, scale((150, 106, 66), k))   # workbench
    cv.poly([(px0, bt + 2 * u), (px1, bt + 2 * u), (px1, y0), (px0, y0)],
            lambda x, y: scale((96, 70, 50), k * (.8 if (x - px0) % ((px1 - px0) / 3) < max(1, u) else .95)))
    cv.ellipse(W / 2, y0 * .05, W * .2, H * .04, (240, 250, 255), alpha=.18 if not night else .3)
    _rect(cv, W * .35, y0 * .04, W * .65, y0 * .04 + 1.3 * u, (246, 252, 255))
    _floor(cv, ctx, "concrete", (160, 158, 152), k, seed=23)
    if not _has(scene, "puddle"):
        cv.ellipse(W * .5 + W * rng.uniform(-.15, .15), y0 + (H - y0) * .3, W * .12, (H - y0) * .05, (70, 70, 74), alpha=.35)   # oil stain
    trace.append("scene: garage -> block wall, roll-up door, pegboard with tools, workbench, concrete floor")


def cave(cv, ctx, scene, rng, trace):
    W, H, y0, L = cv.w, cv.h, ctx.y0, ctx.L
    u = H / 128.0
    t_ = scene["time"]
    ctx.haze_color = (120, 108, 98)
    ox = W * .5 + W * rng.uniform(-.12, .12)
    hw, hh = W * .21, H * .25
    light = {"day": (255, 240, 210), "sunset": (255, 170, 110), "night": (120, 140, 200)}[t_]
    amt = {"day": .6, "sunset": .5, "night": .25}[t_]
    rock = rng.choice([(126, 106, 90), (112, 104, 104)])
    ph = rng.uniform(0, 6)

    def mouth_r(x, y):
        a = math.atan2(y - y0, x - ox)
        return 1 + .12 * math.sin(a * 5 + ph) + .08 * math.sin(a * 11 + ph * 2)

    def in_mouth(x, y):
        return y < y0 + .5 and ((x - ox) / hw) ** 2 + ((y - y0) / hh) ** 2 < mouth_r(x, y) ** 2

    # rule: cave = rock everywhere, lit only from the cave mouth at the back (which shows the time of day); rock
    # brightens toward the mouth, has wavy strata, and darkens to the frame edges; never fully black so dark things read
    def rockc(x, y):
        if y < y0 + 1 and in_mouth(x, y):
            c = sky_at(scene, y0 * (.35 + .6 * (y - (y0 - hh)) / hh), y0)
            if t_ != "night" and y > y0 - hh * .28 + H * .02 * math.sin(x / W * 9):
                c = mix((110, 150, 110), c, .45)   # distant hills seen through the mouth
            return c
        d = math.hypot((x - ox) / W, (y - y0 + hh * .3) / H)
        lit = math.exp(-d * 3.0)
        n = fbm(x * .07 * 128 / W, y * .07 * 128 / H, 43)
        # rule: rock = terraced noise (quantised into ledges, each ledge's top edge catching light) + wavy strata
        q = n * 7 + .6 * math.sin(y * .3 * 128 / H + x * .05 * 128 / W)
        fq = q - math.floor(q)
        ledge = .12 if fq < .12 else (-.08 if fq > .85 else 0)
        v = .42 + .75 * lit + .5 * (math.floor(q) / 7 - .4) * .5 + ledge
        edge = max(abs(x - W / 2) / (W / 2), 1 - y / y0) if y < y0 else abs(x - W / 2) / (W / 2)
        v *= 1 - .35 * edge ** 2
        if y > y0:
            tt = (y - y0) / (H - y0)
            pool = math.exp(-((x - ox) / (W * (.14 + .5 * tt))) ** 2) * (1 - .6 * tt)
            v = (.5 + .45 * pool + .3 * (fbm(x * .05 * 128 / W / (tt + .3), y * .14 * 128 / H / (tt + .3), 44) - .5)) * (1 - .3 * edge ** 2)
            return L.ground(mix(scale(rock, v * 1.05), light, amt * .45 * pool))
        return L.ground(mix(scale(rock, v), light, amt * .35 * lit))
    cv.rows(0, H, rockc)
    # rim of the mouth: a 1px darker lip so the opening reads as a hole in the rock
    for x in range(int(ox - hw * 1.3), int(ox + hw * 1.3)):
        for y in range(int(y0 - hh * 1.3), int(y0 + 1)):
            if 0 <= x < W and 0 <= y < H and not in_mouth(x + .5, y + .5) and (in_mouth(x + 1.5, y + .5) or in_mouth(x - .5, y + .5) or in_mouth(x + .5, y + 1.5)):
                p = cv.px[y][x]
                p[0] *= .6; p[1] *= .6; p[2] *= .6
    # rule: boulders slumped against the back wall at the sides: flat faceted shapes, lit facet toward the mouth
    for side in (-1, 1):
        for _ in range(3):
            bx = ox + side * (hw + W * rng.uniform(.06, .3))
            br, bh_ = W * rng.uniform(.05, .09), H * rng.uniform(.05, .09)
            pts = [(bx + br * math.cos(a) * rng.uniform(.8, 1.1), y0 + 2 * u - bh_ * max(0, math.sin(a)) * rng.uniform(.8, 1.1))
                   for a in [math.pi * i / 6 for i in range(7)]]
            c = L.ground(scale(rock, .62 + .12 * rng.random()))
            cv.poly(pts, c)
            lit_pts = [(bx, y0 + 2 * u)] + [pp for pp in pts if (pp[0] - bx) * side < 0]
            cv.poly(lit_pts, mix(c, light, amt * .5))
    # rule: the near cave wall frames the picture as a dark ragged arch with a lit inner rim, so the frame itself
    # says "inside a cave"
    ph2 = rng.uniform(0, 6)
    side_w = lambda y: W * (.07 + .04 * math.sin(y / H * 9 + ph2) + .025 * math.sin(y / H * 23 + ph2 * 2)) * (1.4 - .6 * y / H)
    ceil = lambda x: H * (.07 + .035 * math.sin(x / W * 8 + ph2) + .02 * math.sin(x / W * 21 + ph2))
    dark = L.ground(scale(rock, .32))
    rim = L.ground(mix(scale(rock, .75), light, amt * .3))
    for y in range(H):
        row = cv.px[y]
        sw = side_w(y + .5)
        for x in range(W):
            e = min(x + .5 - 0, W - x - .5)
            ce = ceil(x + .5)
            if e < sw or y + .5 < ce:
                c = dark
            elif e < sw + max(1, u) or y + .5 < ce + max(1, u):
                c = rim
            else:
                continue
            p = row[x]
            p[0], p[1], p[2] = c
    # rule: stalactites hang in a ragged row from the ceiling (many, thin, unequal) and stalagmites rise only at the
    # sides of the floor line, so neither reads as a countable object
    x = -u
    while x < W:
        ln = ceil(x) + H * rng.uniform(.04, .15) * (1.3 if abs(x - W / 2) > W * .3 else .7)
        bw = rng.uniform(1.5, 3.5) * u
        c = L.ground(scale(rock, .55 + .2 * rng.random()))
        sd_ = 1 if x < ox else -1   # lit flank faces the mouth
        cv.poly([(x - bw, -1), (x + bw, -1), (x + bw * .15, ln), (x - bw * .15, ln)], c)
        cv.poly([(x + sd_ * bw, -1), (x + sd_ * bw * .3, -1), (x + sd_ * bw * .08, ln * .9)], scale(c, 1.4))
        x += rng.uniform(3, 9) * u
    for side in (-1, 1):
        for _ in range(3):
            sx = W / 2 + side * W * rng.uniform(.3, .48)
            ln = H * rng.uniform(.03, .07)
            bw = rng.uniform(2, 3.5) * u
            c = L.ground(scale(rock, .72 + .2 * rng.random()))
            cv.poly([(sx - bw, y0 + 2 * u), (sx - bw * .2, y0 + 2 * u - ln), (sx + bw * .2, y0 + 2 * u - ln), (sx + bw, y0 + 2 * u)], c)
    ctx.L.ambient -= .06   # rule: caves are dim, so objects get less fill light
    trace.append("scene: cave -> rock lit from the cave mouth, strata, stalactites, side stalagmites")


def throne_room(cv, ctx, scene, rng, trace):
    W, H, y0 = cv.w, cv.h, ctx.y0
    u = H / 128.0
    night = scene["time"] == "night"
    k = .58 if night else 1.0
    ctx.haze_color = (160, 150, 140)
    stone = rng.choice([(150, 142, 130), (134, 132, 138)])
    torches = [(W * .17, y0 * .5), (W * .83, y0 * .5)]

    def tglow(x, y):
        g = 0
        for tx, ty in torches:
            q = 1 - ((x - tx) / (W * .2)) ** 2 - ((y - ty) / (H * .25)) ** 2
            g += q if q > 0 else 0
        return g

    # rule: throne room = big stone blocks, two plain banners (border only, never a symbol), pointed windows,
    # torches with warm glow, a stepped dais under an arched alcove, and a red carpet running to it
    def wallc(x, y):
        r = int(y / (4 * u))
        off = 5 * u if r % 2 else 0
        mortar = (y % (4 * u)) < max(1, .6 * u) or ((x + off) % (10 * u)) < max(1, .6 * u)
        v = .82 if mortar else .9 + .12 * _hash(int((x + off) / (10 * u)), r, 9)
        return scale(stone, k * (v + (.25 if night else .1) * tglow(x, y)))
    cv.rows(0, y0, wallc)
    ax0, ax1 = W * .42, W * .58
    ay0 = y0 * .32
    cv.poly([(ax0, y0 - H * .05), (ax0, ay0 + W * .05), (W / 2, ay0), (ax1, ay0 + W * .05), (ax1, y0 - H * .05)],
            scale(mix(stone, (40, 30, 30), .6), k))   # dark alcove
    cv.poly([(ax0 - u, ay0 + W * .05), (W / 2, ay0 - u), (ax1 + u, ay0 + W * .05), (ax1, ay0 + W * .05), (W / 2, ay0 + u), (ax0, ay0 + W * .05)],
            scale((200, 160, 70), k))   # gilded arch rim
    for i, (sw, sh) in enumerate(((.3, .05), (.24, .035), (.18, .02))):   # dais steps
        _rect(cv, W / 2 - W * sw / 2, y0 - H * sh, W / 2 + W * sw / 2, y0 - H * (sh - .015), scale(stone, k * (1.05 - .04 * i)))
        _rect(cv, W / 2 - W * sw / 2, y0 - H * sh, W / 2 + W * sw / 2, y0 - H * sh + max(1, .6 * u), scale(stone, k * 1.2))
    bc = rng.choice([(170, 30, 40), (40, 60, 140), (40, 110, 60)])
    for bx in (W * .3, W * .7):
        bw, by0_, by1_ = W * .085, y0 * .06, y0 * .62
        _rect(cv, bx - bw * .7, by0_ - u, bx + bw * .7, by0_ + .5 * u, scale((90, 60, 40), k))   # pole
        pts = [(bx - bw / 2, by0_), (bx + bw / 2, by0_), (bx + bw / 2, by1_), (bx, by1_ - bw * .5), (bx - bw / 2, by1_)]
        cv.poly(pts, scale((210, 170, 70), k))
        inner = [(bx - bw / 2 + 1.2 * u, by0_ + u), (bx + bw / 2 - 1.2 * u, by0_ + u), (bx + bw / 2 - 1.2 * u, by1_ - 2 * u),
                 (bx, by1_ - bw * .5 - 1.5 * u), (bx - bw / 2 + 1.2 * u, by1_ - 2 * u)]
        cv.poly(inner, lambda x, y, bx=bx: scale(bc, k * (.88 + .12 * math.cos((x - bx) / (W * .03)))))
    cr = rng.choice([(150, 30, 36), (130, 24, 40)])
    _floor(cv, ctx, "stone", scale(stone, .95), k, seed=27,
           pools=[(tx, y0 + (H - y0) * .15, W * .18, (H - y0) * .25, .2 if night else .05) for tx, _ in torches])

    def half(y):
        t = (y - y0) / (H - y0)
        return W * (.055 + .16 * t)
    cv.poly([(W / 2 - half(y0) - u, y0), (W / 2 + half(y0) + u, y0), (W / 2 + half(H) + 2 * u, H), (W / 2 - half(H) - 2 * u, H)], scale((200, 160, 70), k))
    cv.poly([(W / 2 - half(y0), y0), (W / 2 + half(y0), y0), (W / 2 + half(H), H), (W / 2 - half(H), H)],
            lambda x, y: scale(cr, k * (.85 + .2 * (y - y0) / (H - y0))))
    if night:
        warm_night(cv, H)
    for wx in (W * .03, W * .89):   # pointed windows near the corners
        ww, wy0_, wy1_ = W * .08, y0 * .14, y0 * .5
        cv.poly([(wx - u, wy1_ + u), (wx - u, wy0_ + ww * .4), (wx + ww / 2, wy0_ - 1.5 * u), (wx + ww + u, wy0_ + ww * .4), (wx + ww + u, wy1_ + u)], scale(stone, k * .7))
        cv.poly([(wx, wy1_), (wx, wy0_ + ww * .4), (wx + ww / 2, wy0_), (wx + ww, wy0_ + ww * .4), (wx + ww, wy1_)],
                lambda x, y: sky_at(scene, (y - wy0_) / (wy1_ - wy0_) * ctx.y0 * .9, ctx.y0))
        _rect(cv, wx + ww / 2 - .5 * u, wy0_, wx + ww / 2 + .5 * u, wy1_, scale(stone, k * .7))
    for tx, ty in torches:
        _rect(cv, tx - .8 * u, ty, tx + .8 * u, ty + 5 * u, (70, 50, 40))
        for r, a in ((12, .07), (7, .12), (4, .2)):
            cv.ellipse(tx, ty - 2 * u, r * u, r * u, (255, 170, 80), alpha=a * (1.6 if night else 1))
        cv.poly([(tx - 1.6 * u, ty), (tx + 1.6 * u, ty), (tx, ty - 4.5 * u)], (255, 150, 50))
        cv.poly([(tx - .7 * u, ty), (tx + .7 * u, ty), (tx, ty - 2.5 * u)], (255, 236, 150))
    trace.append("scene: throne room -> stone blocks, banners, torches, dais under an arch, red carpet")


# ---------------------------------------------------------------- outdoor biomes
def jungle(cv, ctx, scene, rng, trace):
    draw_sky(cv, ctx, scene, rng, trace)
    W, H, y0, L = cv.w, cv.h, ctx.y0, ctx.L
    u = H / 128.0
    hz = ctx.haze_color
    # rule: jungle = layered broadleaf canopy (rounded crowns, saturated greens, misty between layers), hanging vines,
    # a dark leaf fringe across the top and big broad leaves framing the lower corners; unlike "forest" no pine shapes
    layers = ((y0 - H * .3, H * .1, (60, 140, 96), .55), (y0 - H * .16, H * .08, (40, 120, 70), .32), (y0 - H * .04, H * .05, (30, 96, 50), .12))
    for li, (base, amp, col, h) in enumerate(layers):
        b = _bumps(W, rng.uniform(0, 6), rng.uniform(14, 18) + li * 4, rng.uniform(29, 35) + li * 6)
        c = L.ground(mix(col, hz, h))
        _ridge(cv, lambda x, b=b, base=base, amp=amp: base - amp * b(x), base - amp * 1.1, y0 + 2,
               lambda x, y, c=c, li=li: scale(c, .9 + .2 * fbm(x * .09 * 128 / W, y * .09 * 128 / H, 51 + li)))
        if li == 0:
            for _ in range(7):   # pale trunks rising into the far canopy
                tx = rng.uniform(0, W)
                cv.capsule(tx, y0, tx + rng.uniform(-1, 1) * u, base - amp * .5, rng.uniform(.6, 1.1) * u, L.ground(mix((120, 110, 90), hz, .5)))
        if li < 2:
            for y in range(int(base), int(y0)):
                a = .18 * (1 - abs(y - base) / max(1, y0 - base))
                row = cv.px[y]
                for x in range(W):
                    p = row[x]
                    p[0] += (hz[0] - p[0]) * a; p[1] += (hz[1] - p[1]) * a; p[2] += (hz[2] - p[2]) * a
    ground = lambda x, y: L.ground(mix((44, 90, 40), (24, 58, 26), (y - y0) / (H - y0) * .8 + (fbm(x * .07 * 128 / W, y * .15 * 128 / H, 55) - .5) * .5))
    cv.rows(y0, H, ground)
    if scene["time"] != "night":   # light shafts slanting down from the canopy gaps
        sd = 1 if ctx.sun[0] > W / 2 else -1
        for _ in range(3):
            x0 = rng.uniform(.15, .85) * W
            cv.poly([(x0, 0), (x0 + W * .05, 0), (x0 + W * .05 - sd * W * .2, y0 + H * .1), (x0 - sd * W * .2, y0 + H * .1)], (255, 250, 210), alpha=.07)
    # top leaf fringe: rounded hanging clumps
    fr = _bumps(W, rng.uniform(0, 6), 21, 47, .7)
    top_c = L.ground((26, 74, 40))
    edge = lambda x: H * (.05 + .1 * fr(x))
    for y in range(0, int(H * .17)):
        row = cv.px[y]
        for x in range(W):
            if y + .5 < edge(x + .5):
                c = scale(top_c, .85 + .3 * fbm(x * .12 * 128 / W, y * .12 * 128 / H, 57))
                p = row[x]
                p[0], p[1], p[2] = c
    for _ in range(6):   # hanging vines, kept to the outer thirds
        vx = rng.choice([rng.uniform(0, .3), rng.uniform(.7, 1)]) * W
        ln = rng.uniform(.25, .5) * y0
        pts = [(vx + math.sin(i * .8) * 1.2 * u, edge(vx) - u + ln * i / 8) for i in range(9)]
        vc = L.ground((40, 100, 50))
        for i in range(8):
            cv.capsule(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], .45 * u, vc)
            if i % 2:
                cv.ellipse(pts[i][0] + 1.2 * u, pts[i][1], 1.2 * u, .7 * u, L.ground((60, 140, 64)))
    # rule: big framing leaves fan out of each bottom corner from one root (a banana-plant clump), flat two-tone with
    # a pale midrib; fanned, not stacked, so they never read as a pine
    for side in (-1, 1):
        ox_, oy_ = W / 2 + side * W * .52, H + H * .02
        for j, ang in enumerate((.35, .75, 1.15)):
            dx_, dy_ = -side * math.cos(ang), -math.sin(ang)
            rx, ry = W * rng.uniform(.13, .17), W * .05
            bx, by = ox_ + dx_ * rx * 1.05, oy_ + dy_ * rx * 1.05
            rot = math.atan2(dy_, dx_)
            col = L.ground(rng.choice([(46, 132, 62), (60, 148, 70), (36, 112, 56)]))
            cv.ellipse(bx, by, rx, ry, col, rot=rot)
            nx_, ny_ = -dy_, dx_
            cv.ellipse(bx + nx_ * ry * .35 * side, by + ny_ * ry * .35 * side, rx * .92, ry * .5, scale(col, 1.2), rot=rot)
            cv.capsule(ox_, oy_, bx + dx_ * rx * .85, by + dy_ * rx * .85, .4 * u, scale(col, 1.4))
    trace.append("scene: jungle -> misty layered broadleaf canopy, vines, leaf fringe, framing leaves")


def swamp(cv, ctx, scene, rng, trace):
    draw_sky(cv, ctx, scene, rng, trace)
    W, H, y0, L = cv.w, cv.h, ctx.y0, ctx.L
    u = H / 128.0
    hz = ctx.haze_color
    treeline(cv, ctx, rng, (70, 86, 66), y0 + 1, H * .04, .5)
    # rule: swamp = misty cypress silhouettes (bare, flared bases, hanging moss) far back, murky green water with
    # duckweed and lily pads, then a muddy reed bank in front where things stand
    if not _has(scene, "tree", "pine", "palm tree", "dead tree"):
        for _ in range(rng.randint(7, 10)):
            tx = rng.uniform(0, W)
            th = H * rng.uniform(.1, .22)
            c = L.ground(mix((56, 64, 52), hz, rng.uniform(.4, .6)))
            cv.poly([(tx - 2.5 * u, y0 + 1), (tx - .8 * u, y0 - th * .3), (tx - .5 * u, y0 - th), (tx + .5 * u, y0 - th), (tx + .8 * u, y0 - th * .3), (tx + 2.5 * u, y0 + 1)], c)
            for s in (-1, 1):
                by = y0 - th * rng.uniform(.55, .85)
                cv.capsule(tx, by, tx + s * th * .25, by - th * .15, .5 * u, c)
                for m in range(3):   # moss strands
                    mx = tx + s * th * (.08 + .07 * m)
                    cv.capsule(mx, by - th * .05 * m, mx, by - th * .05 * m + th * .12, .4 * u, c)
    shore = y0 + (H - y0) * .42
    wf, wn = water_colors(scene)
    murk = (62, 76, 52)
    sh = lambda x: shore + u * (2 * math.sin(x / W * 7 + 1) + 1.2 * math.sin(x / W * 19))
    cv.rows(y0 + 1, shore + 4 * u, lambda x, y: L.ground(mix(mix(wf, murk, .55), mix(wn, murk, .6), (y - y0) / (shore - y0))
                                                           if fbm(x * .1 * 128 / W, y * .3 * 128 / H, 61) < .62 else (70, 100, 46)))
    for _ in range(int(14 * W / 128)):   # glints
        wy = rng.uniform(y0 + 2, shore)
        wx = rng.uniform(0, W)
        cv.capsule(wx, wy, wx + rng.uniform(1.5, 4) * u, wy, .3 * u, glint(scene), alpha=.35)
    for _ in range(6):   # lily pads
        lx, ly = rng.uniform(0, W), rng.uniform(y0 + (shore - y0) * .3, shore - 2 * u)
        t = (ly - y0) / (H - y0)
        cv.ellipse(lx, ly, (1.5 + 5 * t) * u, (.6 + 1.8 * t) * u, L.ground((70, 130, 60)))
    mud = lambda x, y: L.ground(mix((96, 84, 58), (64, 56, 38), (y - shore) / (H - shore) * .8 + (fbm(x * .08 * 128 / W, y * .14 * 128 / H, 63) - .5) * .5))
    _ridge(cv, sh, shore - 3 * u, H, mud)
    for _ in range(5):   # puddles on the bank
        px_, py_ = rng.uniform(0, W), rng.uniform(shore + 5 * u, H - 3 * u)
        t = (py_ - y0) / (H - y0)
        cv.ellipse(px_, py_, W * .05 * (t + .3), H * .01 * (t + .3), L.ground(mix(wf, murk, .5)), alpha=.85)
    # reeds and cattails: clusters at the sides of the shoreline and tall ones in the bottom corners
    clusters = [(rng.uniform(.02, .25) * W, None, 1.0), (rng.uniform(.75, .98) * W, None, 1.0), (W * .02, H, 2.3), (W * .98, H, 2.3)]
    for cx, cy, s in clusters:
        for _ in range(12):
            x = cx + rng.uniform(-6, 6) * u * s
            yb = (cy if cy else sh(x)) + rng.uniform(-1, 2) * u
            ht = rng.uniform(6, 13) * u * s
            lean = rng.uniform(-1.5, 1.5) * u * s
            c = L.ground(rng.choice([(90, 120, 50), (110, 130, 60), (70, 100, 44)]))
            cv.capsule(x, yb, x + lean, yb - ht, .35 * u * min(s, 1.6), c)
            if rng.random() < .3:
                cv.capsule(x + lean * .9, yb - ht * .78, x + lean * .97, yb - ht * .93, .9 * u * min(s, 1.6), L.ground((110, 70, 40)))
    for y in range(int(y0 - H * .05), int(y0 + H * .05)):   # mist band over the water
        a = .3 * (1 - abs(y - y0) / (H * .05))
        row = cv.px[y]
        for x in range(W):
            p = row[x]
            p[0] += (hz[0] - p[0]) * a; p[1] += (hz[1] - p[1]) * a; p[2] += (hz[2] - p[2]) * a
    if scene["time"] == "night":   # fireflies
        for _ in range(14):
            fx, fy = rng.uniform(0, W), rng.uniform(y0 - H * .1, shore + H * .05)
            cv.ellipse(fx, fy, 2 * u, 2 * u, (220, 240, 120), alpha=.15)
            cv.ellipse(fx, fy, .6 * u, .6 * u, (240, 255, 160))
    trace.append("scene: swamp -> misty cypresses, murky water, lily pads, mud bank, reeds")


def arctic(cv, ctx, scene, rng, trace):
    draw_sky(cv, ctx, scene, rng, trace)
    W, H, y0, L = cv.w, cv.h, ctx.y0, ctx.L
    u = H / 128.0
    hz = ctx.haze_color
    if scene["time"] == "night" and "aurora" not in scene.get("features", []):
        _aurora(cv, ctx, rng, .7, scene)   # rule: a polar night sky carries a faint aurora
    sd = 1 if ctx.sun[0] < W / 2 else -1   # +1: right faces in shade
    # rule: arctic = flat-topped tabular icebergs and a glacier wall with sheer blue-shaded faces, a dark open-water
    # lead with floes, then flat blue-white sea ice with pressure ridges and cracks (no trees, no falling snow:
    # that is "snow")
    lit = L.ground(mix((246, 250, 255), hz, .2))
    shade = L.ground(mix((140, 186, 222), hz, .25))
    gx = W * (.8 if ctx.sun[0] < W / 2 else .2)
    cv.poly([(gx - W * .32, y0 + 1), (gx - W * .25, y0 - H * .16), (gx - W * .05, y0 - H * .2), (gx + W * .3, y0 - H * .17), (gx + W * .38, y0 + 1)], lit)
    for i in range(6):   # sheer face crevasses
        cx = gx - W * .25 + i * W * .1
        cv.poly([(cx, y0 - H * .15), (cx + W * .03, y0 - H * .16), (cx + W * .02, y0 + 1), (cx - W * .01, y0 + 1)], shade, alpha=.7)
    for _ in range(2):
        bx = W * rng.uniform(.05, .45) if gx > W / 2 else W * rng.uniform(.55, .95)
        bw, bh = W * rng.uniform(.12, .2), H * rng.uniform(.04, .08)
        cv.poly([(bx - bw / 2, y0 + 1), (bx - bw * .45, y0 - bh), (bx + bw * .45, y0 - bh), (bx + bw / 2, y0 + 1)], lit)
        cv.poly([(bx + sd * bw * .15, y0 - bh), (bx + sd * bw * .45, y0 - bh), (bx + sd * bw / 2, y0 + 1), (bx + sd * bw * .15, y0 + 1)], shade)
    lead = y0 + H * .035
    wf, wn = water_colors(scene)
    cv.rows(y0 + 1, lead, lambda x, y: L.ground(mix(mix(wn, (30, 70, 120), .4), wf, .25)))
    for _ in range(8):
        fx = rng.uniform(0, W)
        cv.ellipse(fx, rng.uniform(y0 + 2, lead - 1), rng.uniform(1.5, 5) * u, .7 * u, lit)

    def ice(x, y):
        t = (y - lead) / (H - lead)
        n = fbm(x * .04 * 128 / W / (t + .3), y * .12 * 128 / H / (t + .3), 71)
        c = mix((232, 242, 250), (186, 210, 234), .25 + .45 * t + (n - .5) * .5)
        # rule: pressure ridges = broken noise contour lines, wide and flat (bright crest, blue shadow just below)
        s_ = t + .3
        m = fbm(x * .02 * 128 / W / s_, (y - lead) * .09 * 128 / H / s_, 73) - .5
        m2 = fbm(x * .02 * 128 / W / s_, (y - lead - 1.2 * H / 128 * (1 + 2 * t)) * .09 * 128 / H / s_, 73) - .5
        if abs(m) < .014:
            c = mix(c, (252, 254, 255), .7)
        elif abs(m2) < .014:
            c = mix(c, (140, 176, 214), .45)
        return L.ground(c)
    cv.rows(lead, H, ice)
    _rect(cv, 0, lead, W, lead + max(1, u), L.ground((250, 253, 255)))
    for _ in range(3):   # cracks
        x, y = rng.uniform(0, W), rng.uniform(lead + 3 * u, H * .9)
        for _s in range(8):
            t = (y - y0) / (H - y0)
            nx, ny = x + rng.uniform(2, 6) * u * (t + .4), y + rng.uniform(-1, 1.5) * u
            cv.capsule(x, y, nx, ny, .35 * u, L.ground((120, 160, 205)))
            x, y = nx, ny
    trace.append("scene: arctic -> glacier wall, tabular icebergs, open-water lead, sea ice with ridges and cracks")


def volcanic(cv, ctx, scene, rng, trace):
    draw_sky(cv, ctx, scene, rng, trace)
    W, H, y0, L = cv.w, cv.h, ctx.y0, ctx.L
    u = H / 128.0
    hz = ctx.haze_color
    night = scene["time"] == "night"
    # rule: volcanic land = a big hazy cone with a glowing crater, lava rivers down its flank and a smoke plume;
    # black basalt ground split by glowing lava cracks; lava is emissive so night never dims it
    cx = W * (.62 if ctx.sun[0] < W / 2 else .38)
    top, tw, bw = y0 - H * .3, W * .06, W * .5
    crest = lambda x: max(top, top + ((abs(x - cx) - tw) / (bw - tw)) ** .8 * (y0 - top) if abs(x - cx) > tw else top)
    cone = L.ground(mix((70, 56, 56), hz, .3))
    sdx = 1 if ctx.sun[0] < W / 2 else -1
    _ridge(cv, crest, top - 1, y0 + 2, lambda x, y: scale(cone, .8 if (x - cx) * sdx > (y - top) * .1 else 1.0))
    lava = (255, 120, 30)
    for r, a in ((.12, .15), (.07, .25)):
        cv.ellipse(cx, top, W * r, H * r * .6, (255, 120, 40), alpha=a * (1.5 if night else 1))
    cv.ellipse(cx, top + .5 * u, tw * .9, 1.2 * u, (255, 190, 80))
    for s in (-1, 1):
        x, y = cx + s * tw * .4, top + u
        while y < y0 - u:
            nx = x + s * rng.uniform(.3, 1.6) * u
            ny = y + rng.uniform(2, 4) * u
            if ny > crest(nx) + 1:
                cv.capsule(x, y, nx, ny, .55 * u, lava)
            x, y = nx, ny
    px_, py_ = cx, top - 2 * u
    drift = rng.choice([-1, 1])
    for i in range(8):   # smoke plume: puffs growing and drifting
        r = (3 + i * 1.6) * u
        px_ += drift * r * .5
        py_ -= r * .8
        c = mix((80, 74, 74), (255, 140, 70), .35 * max(0, 1 - i / 3)) if not night else mix((50, 40, 44), (220, 90, 40), .4 * max(0, 1 - i / 3))
        cv.ellipse(px_, py_, r, r * .8, c, alpha=.8)
        cv.ellipse(px_ - r * .25, py_ - r * .25, r * .6, r * .5, scale(c, 1.15), alpha=.6)
    hills(cv, ctx, rng, (52, 46, 48), layers=((-.015, .02, .2),))

    def ground(x, y):
        t = (y - y0) / (H - y0)
        s = t + .3
        n = fbm(x * .05 * 128 / W / s, y * .14 * 128 / H / s, 81)
        m = abs(fbm(x * .035 * 128 / W / s, y * .1 * 128 / H / s, 83) - .5)
        rock = L.ground(mix((60, 52, 52), (34, 30, 32), t * .6 + (n - .5) * .6))
        if m < .011:
            return (255, 200, 90) if m < .004 else lava
        if m < .035:
            return mix(rock, (230, 80, 30), .45 * (1 - (m - .011) / .024))
        return rock
    cv.rows(y0, H, ground)
    for y in range(int(y0 - H * .05), int(y0 + 2)):   # orange heat haze on the horizon
        a = .3 * (1 - (y0 - y) / (H * .05))
        row = cv.px[y]
        for x in range(W):
            p = row[x]
            p[0] += (230 - p[0]) * a; p[1] += (110 - p[1]) * a; p[2] += (60 - p[2]) * a
    for _ in range(int((30 if night else 12) * W / 128)):   # embers
        ex, ey = rng.uniform(0, W), rng.uniform(0, H)
        cv.ellipse(ex, ey, .5 * u, .5 * u, (255, 170, 60), alpha=rng.uniform(.5, .9))
    trace.append("scene: volcanic -> glowing cone with lava and smoke, basalt with lava cracks, embers")


def farm(cv, ctx, scene, rng, trace):
    draw_sky(cv, ctx, scene, rng, trace)
    W, H, y0, L = cv.w, cv.h, ctx.y0, ctx.L
    u = H / 128.0
    hz = ctx.haze_color
    g = (95, 150, 80)
    hills(cv, ctx, rng, mix(g, (70, 110, 150), .3), layers=((-.07, .04, .42),))
    treeline(cv, ctx, rng, (45, 95, 60), y0 - H * .03, H * .025, .35)
    # rule: farm = a small hazy red barn + silo far away on the horizon (one, never centre-stage), crop rows, then a
    # wooden fence line across the middle ground and pasture in front
    if not _has(scene, "red barn", "barn", "silo"):
        bx = W * (.24 if ctx.sun[0] > W / 2 else .76)
        bw, bh, by = W * .11, H * .05, y0 - H * .02
        red = L.ground(mix((176, 52, 42), hz, .25))
        roof = L.ground(mix((96, 70, 66), hz, .25))
        white = L.ground(mix((240, 236, 226), hz, .25))
        sx = bx - bw * .7
        _rect(cv, sx - W * .018, by - H * .1, sx + W * .018, by, L.ground(mix((186, 188, 186), hz, .3)))
        cv.ellipse(sx, by - H * .1, W * .018, W * .014, L.ground(mix((150, 156, 160), hz, .3)))
        _rect(cv, bx - bw / 2, by - bh, bx + bw / 2, by, red)
        cv.poly([(bx - bw * .56, by - bh), (bx - bw * .4, by - bh - H * .03), (bx, by - bh - H * .045), (bx + bw * .4, by - bh - H * .03), (bx + bw * .56, by - bh)], roof)
        dw = bw * .32
        _rect(cv, bx - dw / 2, by - bh * .7, bx + dw / 2, by, white)
        _rect(cv, bx - dw / 2 + .7 * u, by - bh * .7 + .7 * u, bx + dw / 2 - .7 * u, by, red)
        cv.capsule(bx - dw / 2 + .7 * u, by - bh * .7 + .7 * u, bx + dw / 2 - .7 * u, by, .35 * u, white)
        cv.capsule(bx + dw / 2 - .7 * u, by - bh * .7 + .7 * u, bx - dw / 2 + .7 * u, by, .35 * u, white)
    hills(cv, ctx, rng, g, layers=((-.008, .01, .1),))
    if scene.get("crop") and cv.ss == 1:
        from .world import crop_rows   # wave 13 (world): a named crop fills the farm's ground with its rows
        if crop_rows(cv, ctx, scene, rng, trace):
            trace.append("scene: farm -> far red barn + silo, %s rows" % scene["crop"])
            return
    fy = y0 + (H - y0) * .2
    gold = rng.random() < .5

    def crops(x, y):
        t = (y - y0) / (H - y0)
        uu = (x - W * .5) / (t + .04)
        stripe = math.floor(uu / (W * .07)) % 2
        c = ((214, 180, 90) if gold else (120, 170, 70)) if x < W * .55 + (y - y0) * .8 else ((110, 160, 64) if gold else (200, 176, 96))
        return L.ground(scale(c, .86 if stripe else 1.0))
    cv.rows(y0 + 1, fy, crops)

    def pasture(x, y):
        t = (y - fy) / (H - fy)
        n = fbm(x * .03 * 128 / W / (t + .35), y * .09 * 128 / H / (t + .35), 9)
        return L.ground(mix((125, 180, 84), (60, 112, 46), t * .85 + (n - .5) * .35))
    cv.rows(fy, H, pasture)
    if not _has(scene, "fence"):
        wood = L.ground((156, 120, 86))
        ph_ = H * .05
        x = -W * .02
        while x < W + W * .05:
            _rect(cv, x, fy - ph_, x + 1.3 * u, fy + u, wood)
            _rect(cv, x, fy - ph_, x + .5 * u, fy + u, scale(wood, 1.2))
            x += W * .085
        for r in (.3, .68):
            _rect(cv, 0, fy - ph_ * (1 - r), W, fy - ph_ * (1 - r) + 1.1 * u, wood)
            _rect(cv, 0, fy - ph_ * (1 - r) + 1.1 * u, W, fy - ph_ * (1 - r) + 1.6 * u, scale(wood, .7))
    trace.append("scene: farm -> far red barn + silo, crop rows, fence line, pasture")


def park(cv, ctx, scene, rng, trace):
    draw_sky(cv, ctx, scene, rng, trace)
    W, H, y0, L = cv.w, cv.h, ctx.y0, ctx.L
    u = H / 128.0
    hz = ctx.haze_color
    night = scene["time"] == "night"
    # rule: park = faint city towers peeking over a rounded deciduous treeline, a mown lawn with converging stripes,
    # a curving gravel path, a flower border; the only furniture is two tiny far benches (dropped if the prompt has any)
    _skyline(cv, ctx, scene, rng, y0 - H * .04, .08, .2, .68, night, wmin=.05, wmax=.1, lit=.4)
    b = _bumps(W, rng.uniform(0, 6), 17, 37, .6)
    tc = L.ground(mix((50, 110, 60), hz, .3))
    _ridge(cv, lambda x: y0 - H * .03 - H * .08 * b(x), y0 - H * .12, y0 + 2,
           lambda x, y: scale(tc, .88 + .22 * fbm(x * .1 * 128 / W, y * .1 * 128 / H, 91)))
    b2 = _bumps(W, rng.uniform(0, 6), 31, 53, .7)
    _ridge(cv, lambda x: y0 + 1 - H * .03 * b2(x), y0 - H * .04, y0 + 2, L.ground(mix((40, 96, 50), hz, .12)))
    sd = 1 if ctx.sun[0] < W / 2 else -1

    def lawn(x, y):
        t = (y - y0) / (H - y0)
        uu = (x - W / 2) / (t + .1)
        stripe = math.floor(uu / (W * .12)) % 2
        n = fbm(x * .04 * 128 / W, y * .1 * 128 / H, 93)
        return L.ground(scale(mix((112, 182, 86), (70, 140, 58), t * .7 + (n - .5) * .3), .93 if stripe else 1.0))
    cv.rows(y0 + 1, H, lawn)
    for _ in range(int(40 * W / 128)):   # flower border under the trees
        fx = rng.uniform(0, W)
        fy = y0 + rng.uniform(1.5, 3.5) * u
        cv.ellipse(fx, fy, .6 * u, .5 * u, L.ground(rng.choice([(240, 90, 110), (250, 210, 70), (250, 250, 245), (190, 110, 220)])))
    pts_l, pts_r = [], []
    for kk in range(0, 31):
        t = kk / 30
        yy = y0 + 2 + (H - y0) * t
        cx = W * (.45 + sd * .5 * t ** 1.6)
        half = W * (.008 + .08 * t)
        pts_l.append((cx - half, yy))
        pts_r.append((cx + half, yy))
    cv.poly([(x - u, y) for x, y in pts_l] + [(x + u, y) for x, y in pts_r[::-1]], L.ground((150, 140, 110)))
    cv.poly(pts_l + pts_r[::-1], lambda x, y: L.ground(mix((222, 210, 180), (196, 182, 150), fbm(x * .1 * 128 / W, y * .15 * 128 / H, 95))))
    if not _has(scene, "bench", "park bench"):
        for t in (.06, .16):
            yy = y0 + 2 + (H - y0) * t
            cx = W * (.45 + sd * .5 * t ** 1.6) - sd * W * (.03 + .1 * t)
            bw_, bh_ = W * (.035 + .05 * t), H * (.012 + .02 * t)
            c = L.ground(mix((90, 70, 50), hz, .35))
            _rect(cv, cx - bw_ / 2, yy - bh_, cx + bw_ / 2, yy - bh_ * .6, c)
            _rect(cv, cx - bw_ / 2, yy - bh_ * .45, cx + bw_ / 2, yy - bh_ * .25, c)
            _rect(cv, cx - bw_ / 2, yy - bh_ * .25, cx - bw_ / 2 + max(1, .6 * u), yy, c)
            _rect(cv, cx + bw_ / 2 - max(1, .6 * u), yy - bh_ * .25, cx + bw_ / 2, yy, c)
    trace.append("scene: park -> city peeking over trees, mown lawn, gravel path, flower border, far benches")


# ---------------------------------------------------------------- urban / venues
def rooftop(cv, ctx, scene, rng, trace):
    draw_sky(cv, ctx, scene, rng, trace)
    W, H, y0, L = cv.w, cv.h, ctx.y0, ctx.L
    u = H / 128.0
    night = scene["time"] in ("night",)
    # rule: rooftop = we stand at roof level, so the skyline rises from below the parapet: far pale towers, nearer
    # roofs with water towers and vents, then a parapet wall with coping and a gravel roof underfoot
    _skyline(cv, ctx, scene, rng, y0, .18, .48, .55, night or scene["time"] == "sunset", wmin=.05, wmax=.1)
    pal = [(150, 110, 96), (186, 160, 126), (120, 130, 150), (170, 150, 140)]
    _skyline(cv, ctx, scene, rng, y0, .06, .14, .25, night, pal=pal, wmin=.12, wmax=.2, lit=.6)
    for _ in range(2):   # water towers on neighbouring roofs
        tx = rng.uniform(.1, .9) * W
        base = y0 - H * rng.uniform(.06, .1)
        c = L.ground(mix((96, 70, 56), ctx.haze_color, .3))
        for lx in (-2.2, 2.2):
            cv.capsule(tx + lx * u, base, tx + lx * .7 * u, base - 4 * u, .35 * u, c)
        _rect(cv, tx - 3 * u, base - 10 * u, tx + 3 * u, base - 4 * u, c)
        cv.poly([(tx - 3.5 * u, base - 10 * u), (tx, base - 13 * u), (tx + 3.5 * u, base - 10 * u)], scale(c, .85))
    pt = y0 - H * .05
    par = L.ground(rng.choice([(176, 120, 96), (180, 176, 168)]))
    cv.rows(pt, y0 + 1, lambda x, y: scale(par, .82 if (x % (6 * u)) < max(1, .5 * u) else .95))
    _rect(cv, -1, pt - 1.5 * u, W + 1, pt + .5 * u, L.ground((214, 210, 202)))
    _rect(cv, -1, pt + .5 * u, W + 1, pt + 1.2 * u, scale(par, .6))

    def roof(x, y):
        t = (y - y0) / (H - y0)
        n = fbm(x * .2 * 128 / W / (t + .3), y * .4 * 128 / H / (t + .3), 101)
        return L.ground(mix((128, 126, 128), (96, 94, 100), t * .6 + (n - .5) * .5))
    cv.rows(y0 + 1, H, roof)
    if scene.get("setting2") == "roofgarden" and cv.ss == 1:
        from .world import roof_garden   # wave 13 (world): planters, a pergola, string lights at dusk
        roof_garden(cv, ctx, scene, rng, trace)
    trace.append("scene: rooftop -> skyline from roof level, water towers, parapet, gravel roof")


def alley(cv, ctx, scene, rng, trace):
    W, H, y0, L = cv.w, cv.h, ctx.y0, ctx.L
    u = H / 128.0
    draw_sky(cv, ctx, scene, rng, trace)
    night = scene["time"] == "night"
    vx = W * (.5 + rng.uniform(-.04, .04))
    ow, oh, gb = W * .07, H * .22, H * .03
    brick = rng.choice([(150, 76, 58), (130, 70, 60), (170, 100, 70)])
    lamp = (vx + W * .24, y0 - .45 * W * .24)
    # rule: alley = two brick walls converging on a vanishing point; brick courses are rays from it and joints
    # bunch up with distance; sky only as a wedge overhead and a lit street at the far end
    far = L.ground(mix((200, 180, 150), ctx.haze_color, .5))

    def wall(x, y):
        s = abs(x - vx)
        sdw = -1 if x < vx else 1
        r = (y - y0) / s
        row = math.floor(r * 22)
        j = 600 * u / s + .5 * (row % 2)
        fr, fj = r * 22 - row, j - math.floor(j)
        tone = .88 + .16 * _hash(int(math.floor(j)), row, 3 if sdw < 0 else 4)
        c = scale(brick, tone)
        rowpx = s / 22
        if rowpx > 1.4 and (fr < .2 or fj < .12 * (s / W * 2.5)):
            c = mix((150, 140, 128), brick, .3)
        depth = 1 - min(1, s / (W * .5))
        v = (1 - .35 * depth) * (1 - .25 * max(0, r) / (gb / ow))
        if (sdw > 0) == (ctx.sun[0] < W / 2) and scene["time"] != "night":
            v *= 1.08   # rule: the wall facing the sun is a touch brighter
        if night:
            q = 1 - ((x - lamp[0]) / (W * .22)) ** 2 - ((y - lamp[1]) / (H * .3)) ** 2
            if q > 0:
                return mix(L.ground(scale(c, v)), scale(c, 1.1), q * .8)
        return L.ground(scale(c, v))

    def ground(x, y):
        t = (y - y0) / (H - y0)
        uu = (x - vx) / (y - y0 + .01) * 4
        dd = 40 * u / (y - y0 + .01)
        fu, fd = uu - math.floor(uu + .5 * (math.floor(dd) % 2)), dd - math.floor(dd)
        tone = .9 + .12 * _hash(int(math.floor(uu)), int(math.floor(dd)), 6)
        c = scale((120, 116, 112), tone)
        if t > .12 and ((fu % 1) < .12 or fd < .15):
            c = scale(c, .78)
        c = L.ground(scale(c, .8 + .25 * t))
        if night:
            q = 1 - ((x - lamp[0] + W * .1) / (W * .25)) ** 2 - ((y - y0 - (H - y0) * .3) / (H * .14)) ** 2
            if q > 0:
                c = mix(c, (210, 170, 110), q * .45)
        return c

    def px(x, y):
        s = x - vx
        if abs(s) < ow:
            if y < y0 - oh:
                return None if abs(s) < ow * (y0 - y) / oh else wall(x, y)
            if y < y0 + gb * abs(s) / ow and y <= y0 + gb:
                return far if y < y0 else mix(far, (100, 100, 100), .4)
            return ground(x, y)
        if y < y0 - oh * abs(s) / ow:
            return None if abs(s) < ow * (y0 - y) / oh else wall(x, y)
        if y < y0 + gb * abs(s) / ow:
            return wall(x, y)
        return ground(x, y)
    for y in range(H):
        row = cv.px[y]
        for x in range(W):
            c = px(x + .5, y + .5)
            if c is not None:
                p = row[x]
                p[0], p[1], p[2] = c
    # the lit far street: a pale facade with windows inside the far opening
    fw = L.ground(mix((180, 150, 120), ctx.haze_color, .4))
    _rect(cv, vx - ow, y0 - oh * .8, vx + ow, y0, fw)
    for i in range(3):
        for j in range(3):
            wx_ = vx - ow + ow * (.25 + .62 * i)
            wy_ = y0 - oh * .7 + oh * .22 * j
            _rect(cv, wx_, wy_, wx_ + ow * .3, wy_ + oh * .1, (255, 214, 130) if night else L.ground(mix((90, 110, 140), fw, .4)))
    # fire escape on one wall (platform and rail are rays from the vanishing point)
    fs = -1 if rng.random() < .5 else 1
    ic = L.ground((44, 40, 42))
    for (s1, s2, rr) in ((W * .18, W * .36, -.55), (W * .12, W * .2, -.95)):
        for dr in (0, -.12):
            cv.capsule(vx + fs * s1, y0 + (rr + dr) * s1, vx + fs * s2, y0 + (rr + dr) * s2, .4 * u, ic)
        for s in (s1, (s1 + s2) / 2, s2):
            cv.capsule(vx + fs * s, y0 + rr * s, vx + fs * s, y0 + (rr - .12) * s, .3 * u, ic)
    cv.capsule(vx + fs * W * .2, y0 - .95 * W * .2, vx + fs * W * .3, y0 - .55 * W * .3, .3 * u, ic)
    # drainpipe on the other wall and a wall lamp
    dx_ = vx - fs * W * .3
    cv.capsule(dx_, y0 - oh * W * .3 / ow, dx_, y0 + gb * W * .3 / ow, .7 * u, L.ground((80, 84, 90)))
    lx, ly = vx + W * .24, y0 - .45 * W * .24
    cv.capsule(lx, ly, lx - 2.5 * u, ly, .4 * u, ic)
    cv.ellipse(lx - 2.5 * u, ly + 1.2 * u, 1.5 * u, 1.2 * u, (255, 220, 140) if night else (180, 180, 170))
    if night:
        for r, a in ((10, .08), (5, .15)):
            cv.ellipse(lx - 2.5 * u, ly + 1.2 * u, r * u, r * u, (255, 200, 120), alpha=a)
    if not _has(scene, "puddle"):
        cv.ellipse(vx - W * .08, y0 + (H - y0) * .55, W * .13, (H - y0) * .05, mix(sky_colors(scene)[1], (90, 100, 120), .5), alpha=.55)
    trace.append("scene: alley -> converging brick walls, sky wedge, far lit street, fire escape, drainpipe, cobbles")


def stadium(cv, ctx, scene, rng, trace):
    draw_sky(cv, ctx, scene, rng, trace)
    W, H, y0, L = cv.w, cv.h, ctx.y0, ctx.L
    u = H / 128.0
    night = scene["time"] == "night"
    yr = y0 - H * .3
    team = rng.choice([((40, 80, 170), (230, 230, 235)), ((190, 40, 40), (240, 200, 50)), ((40, 130, 70), (240, 240, 240))])
    crowd = [(230, 190, 160), (190, 140, 110), (120, 80, 60), (240, 240, 240), (40, 40, 50), (200, 50, 50), (60, 90, 180), (240, 200, 60)]
    # rule: stadium = stands as tiers of team-coloured seat blocks speckled with a crowd (bands, never people), roof
    # overhang, plain ad boards, then a striped green pitch with white lines; floodlights blaze at night
    def stands(x, y):
        tier = int((y - yr) / ((y0 - yr) / 3))
        ty = (y - yr) % ((y0 - yr) / 3)
        if ty < max(1, .9 * u):
            return L.ground((150, 150, 150))
        sec = int(x / (W * .125))
        c = team[(sec + tier) % 2]
        h = _hash(int(x / max(1, u)), int(y / max(1, u)), 11)
        if h < .5 + .1 * tier:
            c = crowd[int(h * 97) % len(crowd)]
        v = .72 + .25 * (y - yr) / (y0 - yr)
        c = scale(c, v)
        return mix(L.ground(c), c, .5) if night else L.ground(c)
    cv.rows(yr, y0 - H * .025, stands)
    cv.rows(yr - H * .035, yr, lambda x, y: L.ground(scale((70, 74, 82), .8 if (x % (W * .1)) < max(1, u) else 1)))
    ads = [(40, 90, 200), (230, 230, 235), (220, 60, 50), (60, 160, 80)]
    cv.rows(y0 - H * .025, y0 + 1, lambda x, y: ads[int(x / (W * .2)) % 4])
    stripes = rng.choice([(72, 150, 60), (60, 140, 64)])

    def pitch(x, y):
        t = (y - y0) / (H - y0)
        d = 1 / (t + .15)
        c = scale(stripes, .9 if math.floor(d * 1.1) % 2 else 1.04)
        return mix(L.ground(c), c, .65) if night else L.ground(c)
    cv.rows(y0 + 1, H, pitch)
    lc = (240, 245, 240)
    _rect(cv, 0, y0 + 1.5 * u, W, y0 + 2.2 * u, lc)
    cv.poly([(W / 2 - .3 * u, y0 + 2 * u), (W / 2 + .3 * u, y0 + 2 * u), (W / 2 + .7 * u, H), (W / 2 - .7 * u, H)], lc)
    ccy, crx, cry = y0 + (H - y0) * .42, W * .22, (H - y0) * .16
    cv.fill(lambda x, y: .82 < ((x - W / 2) / crx) ** 2 + ((y - ccy) / cry) ** 2 < 1.0, (W / 2 - crx, ccy - cry, W / 2 + crx, ccy + cry), lc)
    for fx in (W * .06, W * .94):   # floodlight masts
        cv.capsule(fx, yr - H * .03, fx, H * .06, .5 * u, L.ground((90, 90, 96)))
        _rect(cv, fx - 4 * u, H * .02, fx + 4 * u, H * .07, (250, 250, 235) if night else L.ground((200, 200, 205)))
        if night:
            for r, a in ((.14, .08), (.08, .14)):
                cv.ellipse(fx, H * .045, W * r, W * r, (255, 255, 230), alpha=a)
    trace.append("scene: stadium -> crowd-speckled tiers in team colours, roof, ad boards, striped pitch, floodlights")


def station(cv, ctx, scene, rng, trace):
    draw_sky(cv, ctx, scene, rng, trace)
    W, H, y0, L = cv.w, cv.h, ctx.y0, ctx.L
    u = H / 128.0
    night = scene["time"] == "night"
    vx = W / 2
    _skyline(cv, ctx, scene, rng, y0 + 1, .04, .1, .6, night, wmin=.04, wmax=.08)
    # rule: station = looking along the track: a gravel bed with sleepers and two rails converging in the middle,
    # platforms on both sides with a yellow safety line, canopies on receding columns overhead
    def X(off, y):   # screen x of a line at lateral offset `off` (fraction of W at the bottom edge) at row y
        return vx + off * W * (y - y0) / (H - y0)

    def gnd(x, y):
        t = (y - y0) / (H - y0)
        if t <= 0:
            return None
        o = (x - vx) / (W * t)
        if abs(o) < .2:
            n = fbm(x * .2 * 128 / W / (t + .2), y * .4 * 128 / H / (t + .2), 111)
            return L.ground(mix((120, 108, 96), (84, 76, 70), n))
        if abs(o) < .225:
            return L.ground((70, 70, 74))   # platform edge face
        if abs(o) < .25:
            return L.ground((240, 196, 40))   # safety line
        d = 1 / t
        joint = (d * 1.2) % 1 < .06 and t > .1
        return L.ground(scale((186, 184, 178), (.86 if joint else 1) * (.9 + .12 * t)))
    for y in range(int(y0) + 1, H):
        row = cv.px[y]
        for x in range(W):
            c = gnd(x + .5, y + .5)
            if c is not None:
                p = row[x]
                p[0], p[1], p[2] = c
    z = 1.0
    while z < 30:   # sleepers
        y = y0 + (H - y0) / z
        th = max(.8, 2.4 * u / z)
        _rect(cv, X(-.16, y), y - th, X(.16, y), y, L.ground((96, 72, 54)))
        z += .45 * z ** .5
    for off in (-.1, .1):
        cv.poly([(vx + off * W * .02, y0 + .02 * (H - y0)), (X(off, H) - u, H), (X(off, H) + u, H)], L.ground((200, 200, 206)))
    ca = L.ground(mix((70, 78, 90), ctx.haze_color, .2))
    for s in (-1, 1):   # canopies + receding columns
        for z in (1.0, 1.6, 2.6, 4.2, 6.8, 11.0):
            cx = vx + s * W * .4 / z
            yf = y0 + (H - y0) / z
            yt = y0 - H * .6 / z
            cv.poly([(cx - 1.3 * u / z ** .5, yt), (cx + 1.3 * u / z ** .5, yt), (cx + 1.3 * u / z ** .5, yf), (cx - 1.3 * u / z ** .5, yf)], scale(ca, .9))
        a, b = 1.3, .03
        pts = [(vx + s * W * .16 * a, y0 - H * .6 * a), (vx + s * W * .75 * a, y0 - H * .6 * a), (vx + s * W * .75 * b, y0 - H * .6 * b), (vx + s * W * .16 * b, y0 - H * .6 * b)]
        cv.poly(pts, ca)
        fas = [(vx + s * W * .16 * a, y0 - H * .6 * a), (vx + s * W * .16 * b, y0 - H * .6 * b), (vx + s * W * .16 * b, y0 - H * .52 * b), (vx + s * W * .16 * a, y0 - H * .52 * a)]
        for z in (1.15, 1.5, 2.0, 2.7, 3.7, 5.2, 7.5, 11.0):   # rule: transverse roof beams bunch up with distance
            yb = y0 - H * .6 / z
            _rect(cv, min(vx + s * W * .16 / z, vx + s * W * .75 / z), yb - max(.6, 1.2 * u / z ** .5),
                  max(vx + s * W * .16 / z, vx + s * W * .75 / z), yb, scale(ca, .72))
        cv.poly(fas, mix(ca, (220, 220, 214), .45))
        if night:
            for z in (1.3, 2.1, 3.4, 5.5):
                lx, ly = vx + s * W * .2 / z, y0 - H * .5 / z
                cv.ellipse(lx, ly, 3 * u / z ** .5, 3 * u / z ** .5, (255, 240, 200), alpha=.25)
                cv.ellipse(lx, ly, 1 * u / z ** .5, .6 * u / z ** .5, (255, 250, 230))
    trace.append("scene: station -> converging track with sleepers, platforms with safety lines, canopies on columns")


def airport(cv, ctx, scene, rng, trace):
    draw_sky(cv, ctx, scene, rng, trace)
    W, H, y0, L = cv.w, cv.h, ctx.y0, ctx.L
    u = H / 128.0
    night = scene["time"] == "night"
    hz = ctx.haze_color
    # rule: airport = a long low terminal with a glass band and one control tower far away, grass either side of a
    # wide runway converging to the horizon with dashed centreline, threshold bars and edge lights
    side = 1 if ctx.sun[0] < W / 2 else -1
    tx0 = W * (.05 if side > 0 else .45)
    body = L.ground(mix((206, 206, 210), hz, .45))
    glass = (250, 220, 150) if night else L.ground(mix((100, 130, 160), hz, .4))
    _rect(cv, tx0, y0 - H * .045, tx0 + W * .5, y0 + 1, body)
    _rect(cv, tx0 + u, y0 - H * .035, tx0 + W * .5 - u, y0 - H * .02, glass)
    twx = tx0 + (W * .58 if side > 0 else -W * .08)
    _rect(cv, twx - W * .012, y0 - H * .17, twx + W * .012, y0 + 1, body)
    cv.poly([(twx - W * .03, y0 - H * .2), (twx + W * .03, y0 - H * .2), (twx + W * .022, y0 - H * .165), (twx - W * .022, y0 - H * .165)], glass)
    _rect(cv, twx - W * .032, y0 - H * .21, twx + W * .032, y0 - H * .2, body)

    def gnd(x, y):
        t = (y - y0) / (H - y0)
        o = (x - W / 2) / (W * (t + .02))
        if abs(o) < .7:
            n = fbm(x * .1 * 128 / W / (t + .2), y * .3 * 128 / H / (t + .2), 121)
            c = mix((92, 94, 100), (70, 72, 78), n)
            d = 1 / (t + .02)
            if abs(o) > .66:
                c = (230, 230, 226)   # edge line
            elif abs(o) < .025 and (d * .5) % 1 < .5:
                c = (240, 240, 236)   # centreline dashes
            elif t > .82 and abs(o) > .12 and (abs(o) * 20) % 1 < .5:
                c = (236, 236, 232)   # threshold bars
            return L.ground(c)
        n = fbm(x * .04 * 128 / W / (t + .3), y * .1 * 128 / H / (t + .3), 123)
        return L.ground(mix((130, 170, 90), (80, 130, 60), t * .7 + (n - .5) * .3))
    cv.rows(y0 + 1, H, gnd)
    z = 1.0
    while z < 40:   # edge lights
        y = y0 + (H - y0) / z
        t = (y - y0) / (H - y0)
        for s in (-1, 1):
            lx = W / 2 + s * .74 * W * (t + .02)
            r = max(.6, 1.2 * u * t)
            if night:
                cv.ellipse(lx, y, r * 3, r * 3, (255, 230, 160), alpha=.25)
            cv.ellipse(lx, y, r, r, (255, 240, 200) if night else (230, 230, 210))
        z += .5 * z ** .6
    trace.append("scene: airport -> terminal + control tower, runway with markings and edge lights, grass")


SCENES.update({"restaurant": restaurant, "cafe": cafe, "library": library, "classroom": classroom, "supermarket": supermarket,
               "garage": garage, "cave": cave, "throne room": throne_room, "jungle": jungle, "swamp": swamp, "arctic": arctic,
               "volcanic": volcanic, "farm": farm, "park": park, "rooftop": rooftop, "alley": alley, "stadium": stadium,
               "station": station, "airport": airport})
HORIZON.update({"restaurant": .55, "cafe": .55, "library": .56, "classroom": .55, "supermarket": .56, "garage": .55, "cave": .56,
                "throne room": .56, "jungle": .56, "swamp": .5, "arctic": .5, "volcanic": .55, "farm": .5, "park": .5,
                "rooftop": .6, "alley": .55, "stadium": .5, "station": .5, "airport": .55})
INDOOR |= {"restaurant", "cafe", "library", "classroom", "supermarket", "garage", "cave", "throne room"}


def _wf_on():
    from .world import on
    return on("falls")


def features(cv, ctx, scene, rng, trace):
    """Scenery features named in the prompt, drawn after the setting and before objects."""
    W, H, y0, L = cv.w, cv.h, ctx.y0, ctx.L
    u = H / 128.0
    fs = scene.get("features", [])
    if scene.get("village") and cv.ss == 1:
        from .world import village   # wave 13 (world): a cluster of houses, not three cottages in a row
        village(cv, ctx, scene, rng, trace, has_church=any(e["concept"] == "church" for e in scene.get("entities", [])))
    if "cracks" in fs or "dunes" in fs:
        from .physics2 import ground_fx   # wave 12: simulated ground (drying cracks, Werner dunes)
        ground_fx(cv, ctx, scene, trace)
    if "waterfall" in fs and scene["place"] not in INDOOR | {"space"} and cv.ss == 1 and _wf_on():
        from .world import waterfall   # wave 13 (world): mossy cliff, streaked cascade, foam, pool, mist
        waterfall(cv, ctx, scene, rng, trace)
    elif "waterfall" in fs and scene["place"] not in INDOOR | {"space"}:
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
        _aurora(cv, ctx, rng, scene=scene)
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
    from . import atmos as _atm
    if _atm.on("thunder") and _atm.toks(scene) & {"thunderstorm", "thunder", "thunderstorms"} and "lightning" not in fs \
            and scene["place"] not in INDOOR | {"space", "underwater"}:
        fs = list(fs) + ["lightning"]   # rule (night pixel round 3): a thunderstorm shows its (simulated) lightning
        from .physics2 import draw_bolt
        draw_bolt(cv, ctx, scene, rng, W, y0, u)
        trace.append("scene: thunderstorm -> lightning bolt")
    elif "lightning" in fs and "lightning" in (scene.get("sim_fx") or []):
        from .physics2 import draw_bolt   # wave 12: dielectric-breakdown lightning
        draw_bolt(cv, ctx, scene, rng, W, y0, u)
    elif "lightning" in fs:
        x, y = rng.uniform(.3, .7) * W, 0

        while y < y0 * .9:
            nx, ny = x + rng.uniform(-4, 4) * u, y + rng.uniform(4, 8) * u
            cv.capsule(x, y, nx, ny, .6 * u, (255, 255, 230))
            x, y = nx, ny
    if "clouds" in fs and scene["place"] not in INDOOR | {"space", "underwater"}:
        pal = cloud_palette(scene)
        for i in range(3):
            cx, cy = (i + rng.uniform(.25, .75)) / 3 * W, rng.uniform(.18, .6) * y0
            cumulus(cv, ctx, cx, cy, rng.uniform(.24, .34) * W, rng, pal)
    if "river" in fs and scene["place"] in ("field", "forest", "mountains", "savanna", "snow", "desert", "farm", "park", "jungle") \
            and not scene.get("_canyon_river"):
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
        if scene.get("_frozen") and getattr(cv, "ss", 2) == 1:
            # rule (night pixel2, frozen): a frozen river is ice - pale blue-white, a few pale skate streaks, no glints
            cv.poly(bank, L.ground((236, 240, 248)))
            cv.poly(pts_l + pts_r[::-1], lambda x, y: L.ground(mix((214, 230, 242), (168, 198, 222), (y - y0) / (H - y0))))
            for _ in range(10):
                t = rng.uniform(.2, 1)
                yy = y0 + (H - y0) * t
                cx = W * (.5 + .22 * math.sin(t * 3.2 + 1))
                cv.capsule(cx - W * .06 * t, yy, cx + W * .06 * t, yy + u * .5, .3 * u, (240, 248, 255), alpha=.8)
            fs = [f for f in fs if f != "river"]
    if "river" in fs and scene["place"] in ("field", "forest", "mountains", "savanna", "snow", "desert", "farm", "park", "jungle") \
            and not scene.get("_canyon_river"):
        wf, wn = water_colors(scene)
        cv.poly(pts_l + pts_r[::-1], lambda x, y: L.ground(mix(mix(wf, (70, 130, 180), .3), wn, (y - y0) / (H - y0))))
        for _ in range(22):
            t = rng.random()
            yy = y0 + (H - y0) * t
            cx = W * (.5 + .22 * math.sin(t * 3.2 + 1))
            cv.capsule(cx - W * .05 * t, yy, cx + W * .03 * t, yy, .35 * u, glint(scene), alpha=.5)
    if "path" in fs and scene["place"] in ("field", "forest", "mountains", "savanna", "snow", "desert", "farm", "park", "jungle"):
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
    from . import atmos   # night pixel round 3: light + atmosphere passes (pixel renderer only; knob atmos=0)
    st = atmos.pre(cv, ctx, scene, rng, trace)
    kinds = set()
    if st is not None:
        if scene.get("weather") == "rain" and atmos.on("rain2"):
            kinds.add("rain")
        if scene.get("weather") == "fog" and atmos.on("fog2"):
            kinds.add("fog")
        if atmos.toks(scene) & atmos.WINDY and scene.get("weather") is None and scene["place"] not in INDOOR and atmos.on("wind"):
            kinds.add("wind")
    if (scene["place"] == "snow" and not _sunny(scene)) or scene.get("weather") == "snow":
        for _ in range(int(W * H / (500 * u * u))):
            r = rng.choice([.5, .6, .8, 1.0]) * u
            cv.ellipse(rng.uniform(0, W), rng.uniform(0, H), r, r, (255, 255, 255), alpha=rng.uniform(.5, .9))
        trace.append("scene: falling snow")
    if scene["place"] in INDOOR and cv.ss == 1 and atmos.on("indoorrain"):
        kinds.discard("rain")
        if scene.get("weather") == "rain":
            trace.append("scene: rain stays outside (indoors)")   # rule (night pixel round 3): no rain in the living room
    if scene.get("weather") == "rain" and "rain" not in kinds and not (scene["place"] in INDOOR and cv.ss == 1 and atmos.on("indoorrain")):
        for _ in range(int(W * H / (250 * u * u))):
            x, y = rng.uniform(0, W), rng.uniform(0, H)
            cv.capsule(x, y, x - 1.2 * u, y + 4 * u, .3 * u, (200, 210, 230), alpha=.45)
        trace.append("scene: rain streaks")
    if scene.get("weather") == "fog" and "fog" not in kinds:
        y0 = ctx.y0
        for y in range(H):
            a = max(0, .55 - abs(y - y0) / H * 1.2)
            row = cv.px[y]
            for x in range(W):
                p = row[x]
                for i in range(3):
                    p[i] += (215 - p[i]) * a
        trace.append("scene: fog band at the horizon")
    if st is not None and atmos.on("blizzard") and atmos.toks(scene) & {"blizzard", "blizzards", "snowstorm", "whiteout"} \
            and scene["place"] not in INDOOR:
        kinds.add("blizzard")
    if kinds:
        atmos.post(cv, ctx, scene, rng, trace, st, kinds)
