"""Light and atmosphere for the pixel renderer (night pixel round 3).

Runs from scenes.weather on the pixel canvas (cv.ss == 1) after every object is drawn and before the colour grade,
so the palette is built from the lit colours. Knobs (PYDRAW_EXP): atmos=0 turns every rule here off (craft=0 too);
per rule: cast, reflect, glitter, moonlit, nightwin, fog2, rain2, snowcap, wind.

  cast      long cast shadows at sunset (and faint moon shadows at night): each grounded object's silhouette is
            projected onto the ground away from the sun, flattened by the low light (inverse mapping, no holes)
  reflect   things floating on / standing at the water are mirrored into it, broken by ripple rows and fading
  glitter   a sun / moon path on the water: a column of short bright dashes under the light, wider toward the viewer
  moonlit   at night every object is cooled and dimmed toward moonlight (lamps, fire, the moon itself excepted)
  nightwin  at night buildings' windows light up warm, with a pool of light on the ground below them
  fog2      fog as depth: far things sink into it, near things stay clear; the haze lies in 3 flat layers with wavy
            edges plus drifting wisps (replaces the per-row band that posterised into stripes)
  rain2     rain in two depth layers (far short / near long), splash crowns on the ground and on tops of things,
            and a few puddles mirroring the sky
  snowcap   snowy scenes: every object gets a 1-2 px snow cap on its upward-facing top edges
  wind      windy prompts: long thin gust streaks and a few leaves blowing across (no rain)
"""
import math, re
import numpy as np
from .pixelcraft import on as _pc_on

EMISSIVE = {"full moon", "crescent moon", "moon", "sun", "star", "lamp", "lantern", "candle", "campfire", "fire",
            "torch", "street lamp", "streetlight", "lamppost", "fireworks", "neon sign", "jack-o-lantern", "lightbulb",
            "light bulb", "firefly", "bonfire", "fireplace", "planet", "tv", "television", "screen", "computer", "monitor"}
SNOWY = {"snowy", "snowing", "snowfall", "snowcovered", "wintry", "winter", "blizzard", "snowbound", "snowstorm", "snow"}
WINDY = {"windy", "breezy", "blustery", "gusty", "windswept"}


def on(name):
    return _pc_on("atmos") and _pc_on(name)


_TOKS = {}


def toks(scene):
    """the prompt's words (memoised per text: it is asked per pixel by the sky / weather rules)"""
    t = scene.get("text") or ""
    r = _TOKS.get(t)
    if r is None:
        if len(_TOKS) > 512:
            _TOKS.clear()
        r = _TOKS[t] = frozenset(re.findall(r"[a-z]+", t.lower()))
    return r


def stormy(scene):
    """thunderstorms and storms (knob storm=0)"""
    if not on("storm"):
        return False
    m = scene.get("mood") or {}
    return storm_named(scene) or any(w[1] == "stormy" for w in m.get("words", ()))


def storm_named(scene):
    """the prompt names a storm itself (not a mood word voting for one)"""
    if scene.get("_after_rain"):
        return False
    return on("storm") and bool(toks(scene) & {"thunderstorm", "thunderstorms", "thunder", "storm", "stormy", "tempest", "lightning"}
                | (toks(scene) & {"gale", "gales", "hurricane", "typhoon", "squall"} if on("galesky") else set()))


def snowy(scene):
    t = toks(scene)
    if re.search(r"snow[ -]?(leopard|globe|cone|white|pea|goose|owl|board|mobile)", (scene.get("text") or "").lower()):
        t = t - {"snow"}
    if t & {"snowman", "snowmen", "sled", "sledding", "skiing", "skier", "igloo"} and scene.get("place") in (
            "field", "park", "forest", "farm", "mountains", "street", None):
        return True   # rule: a snowman (sled, igloo...) stands in snow unless the prompt puts it somewhere odd (a beach)
    return scene.get("place") in ("snow", "arctic") or scene.get("weather") == "snow" or bool(t & SNOWY) \
        or scene.get("season") == "winter"


def _ground_y(it):
    return float(getattr(it, "ground_y", it.y))


def _root(it):
    seen = 0
    while getattr(it, "rel", None) == "on" and getattr(it, "bound", None) is not None and seen < 8:
        it = it.bound
        seen += 1
    return it


def _groups(cv, I):
    """{root id: (ground y, [ids])} for grounded objects; riders join their root (a rider on a horse is one shadow)."""
    insts = getattr(cv, "id_inst", None) or {}
    inv = {id(it): k for k, it in insts.items()}
    out = {}
    for k, it in insts.items():
        r = _root(it)
        if r.pose == "flying" or (r.info or {}).get("setting") in ("water", "underwater", "sky"):
            continue
        if r is not it and not (r.info or {}).get("animal") and r.concept not in ("bicycle", "car", "motorcycle", "horse", "cart", "wagon", "sled", "skateboard"):
            continue   # a cup on a table casts its shadow on the table, not the ground: leave it to the drawn shadow
        rk = inv.get(id(r))
        if rk is None:
            continue
        g = out.setdefault(rk, [_ground_y(r), []])
        g[1].append(k)
    return out


def _bbox(m):
    ys, xs = np.nonzero(m)
    if not len(ys):
        return None
    return ys.min(), ys.max(), xs.min(), xs.max()


# ------------------------------------------------------------------------------------------------------------------
def _sunny_s(scene):
    from .scenes import _sunny
    return _sunny(scene)


def cast_shadows(A, I, cv, ctx, scene, trace, water):
    t = scene["time"]
    if t == "sunset" and not (scene.get("weather") in ("rain", "fog") and on("rainsunset")):
        a_len, b, k = 1.45, .3, .5
        tint = np.array([.52, .46, .72])
    elif t == "night" and not scene.get("weather"):
        a_len, b, k = .6, .26, .32
        tint = np.array([.55, .6, .8])
    elif t == "day" and not scene.get("weather") and on("castday") and not (scene.get("place") == "snow" and not _sunny_s(scene)):
        # rule (castday): a clear day gets a short soft silhouette shadow beside the drawn contact shadow
        a_len, b, k = .55, .2, .26
        tint = np.array([.62, .66, .82])
    else:
        return 0
    H, W = I.shape
    y0 = ctx.y0
    sd = -1 if ctx.sun[0] > W / 2 else 1
    ground = (I == 0)
    ground[:int(y0) + 2] = False
    if water is not None:
        ground &= ~water
    near = getattr(ctx, "near_bg", None)
    if near is not None:
        ground &= ~near
    S = np.zeros((H, W), bool)
    n = 0
    for rk, (gy, ks) in _groups(cv, I).items():
        m = np.isin(I, ks)
        bb = _bbox(m)
        if bb is None:
            continue
        gyi = int(round(min(gy, bb[1] + 1)))
        if gyi <= y0 + 1 or gyi >= H:
            continue
        hmax = gyi - bb[0]
        if hmax < 3:
            continue
        for yd in range(gyi, min(H, gyi + int(hmax * b) + 1)):
            h = (yd - gyi) / b
            ys = int(round(gyi - h))
            if ys < 0:
                break
            xs = np.nonzero(m[ys])[0]
            if not len(xs):
                continue
            xd = xs + int(round(sd * a_len * h))
            xd = xd[(xd >= 0) & (xd < W)]
            S[yd, xd] = True
        n += 1
    S &= ground
    if n:
        f = 1 - k + k * tint
        A[S] *= f
        trace.append("atmos: %d %s cast shadows" % (n, {"sunset": "long sunset", "night": "moon", "day": "short day"}[t]))
    return n


def light_beams(A, I, cv, ctx, scene, trace, rng):
    """rule (night pixel2, beams): at night / dusk / in fog a lighthouse sweeps two long pale beams out of its lamp
    room across the sky and sea, and a car throws two short headlight cones along the road ahead - flat lightened
    wedges in two steps (bright near the source), on background only"""
    insts = getattr(cv, "id_inst", None) or {}
    H, W = I.shape
    u = H / 128.0
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    n = 0
    for k, it in insts.items():
        c = str(getattr(it, "concept", ""))
        if c not in ("lighthouse", "car", "truck", "taxi", "bus", "jeep", "van", "police car", "sports car", "convertible"):
            continue
        m = I == k
        bb = _bbox(m)
        if bb is None:
            continue
        y_a, y_b, x_a, x_b = bb
        if c == "lighthouse":
            sx, sy = (x_a + x_b) / 2, y_a + (y_b - y_a) * .1
            ang0 = rng.uniform(-.35, .1)
            dirs = [(ang0, W * .9), (math.pi - ang0 + rng.uniform(-.15, .15), W * .9)]
            half = .1
            col = np.array([255, 246, 200.])
        else:
            f = -1 if getattr(it, "facing", None) == "left" else 1
            sx, sy = (x_b if f > 0 else x_a), y_a + (y_b - y_a) * .62
            dirs = [(0.08 if f > 0 else math.pi - .08, W * .45)]
            half = .16
            col = np.array([255, 244, 210.])
        for ang, ln in dirs:
            dx, dy = xx - sx, yy - sy
            r = np.hypot(dx, dy)
            a = np.arctan2(dy, dx) - ang
            a = (a + math.pi) % (2 * math.pi) - math.pi
            wedge = (np.abs(a) < half * (1 - .25 * r / ln)) & (r < ln) & (r > 1) & (I == 0)
            g = np.where(r < ln * .4, .42, .24) * wedge
            A[:] = A * (1 - g[..., None]) + col * g[..., None]
        n += 1
    if n:
        trace.append("atmos: %d light beams (lighthouse / headlights)" % n)


def silhouettes(A, I, cv, ctx, scene, trace):
    """rule (night pixel2, silhouette): "silhouetted / backlit / against the sunset" = every thing on the ground is a
    flat dark shape in the sky's deepest colour (two close tones so its form still reads), with a 1 px warm rim on the
    side of the light; the ground darkens toward the viewer"""
    from .scenes import sky_colors
    H, W = I.shape
    top, hor = sky_colors(scene)
    dark = np.array(top, float) * .32 + np.array([6, 4, 14.])
    dark2 = dark * 1.25 + 4
    sx = ctx.sun[0] if getattr(ctx, "sun", None) else W / 2
    rim = np.array(hor, float) * .7 + np.array([255, 200, 120.]) * .3
    ob = I > 0
    idc = getattr(cv, "id_concept", None) or {}
    for k, c in idc.items():
        if c in MOONS or c in ("sun", "cloud", "star", "stars", "planet", "rainbow", "aurora", "comet", "shooting star"):
            ob &= I != k   # lights and the sky's own things are not silhouettes
    if not ob.any():
        return
    lum = A @ np.array([.3, .59, .11])
    A[ob] = np.where((lum[ob] > np.median(lum[ob]))[:, None], dark2, dark)
    # rim: object pixels whose neighbour toward the light is background
    side = 1 if sx > W / 2 else -1
    edge = np.zeros_like(ob)
    if side > 0:
        edge[:, :-1] = ob[:, :-1] & ~ob[:, 1:]
    else:
        edge[:, 1:] = ob[:, 1:] & ~ob[:, :-1]
    edge[1:] |= ob[1:] & ~ob[:-1]
    A[edge] = rim
    # the ground near the viewer sinks into shadow too
    y0 = int(ctx.y0)
    g = (I == 0) & (np.arange(H)[:, None] > y0 + 1)
    A[g] = A[g] * .55 + dark * .45   # one flat step (a gradient snapped into two hard full-width bands - critic3)
    trace.append("atmos: silhouettes against the light")


def neon_signs(A, I, cv, ctx, scene, trace, rng):
    """rule (night pixel2, neonsigns): a neon / cyberpunk street at night hangs glowing tube signs on its facades -
    a bright outline box or vertical blade with abstract glyph strokes inside, a two-step halo of its colour on the
    wall, and (on a wet or paved street) a coloured streak of it in the road under it (critic2: "a neon sign glowing
    on a rainy street" had no sign)"""
    H, W = I.shape
    y0 = int(ctx.y0)
    u = H / 128.0
    sky = getattr(cv, "sky_mask", None)
    st = getattr(cv, "text_stamps", None)
    if st is None:
        st = cv.text_stamps = []
    cols = [(255, 70, 170), (60, 230, 255), (255, 220, 60), (120, 255, 120), (190, 110, 255), (255, 120, 60)]
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    n = 0
    tries = 0
    placed = []
    while n < rng.randint(5, 7) and tries < 80:
        tries += 1
        vertical = rng.random() < .35
        sw, sh = (rng.uniform(3, 4.5) * u, rng.uniform(9, 14) * u) if vertical else (rng.uniform(9, 15) * u, rng.uniform(3.5, 5) * u)
        sx = rng.uniform(2 * u, W - sw - 2 * u)
        sy = rng.uniform(y0 - H * .32, y0 - sh - 3 * u)
        x_a, y_a, x_b, y_b = int(sx), int(sy), int(sx + sw), int(sy + sh)
        if y_a < 0 or y_b >= y0:
            continue
        reg = (slice(y_a, y_b + 1), slice(x_a, x_b + 1))
        if (I[reg] != 0).any() or (sky is not None and sky[reg].mean() > .2):
            continue   # on a facade, not on the sky or in front of a subject
        if any(abs(x_a - p[0]) < sw + 4 * u and abs(y_a - p[1]) < sh + 4 * u for p in placed):
            continue
        placed.append((x_a, y_a))
        c = np.array(rng.choice(cols), float)
        # halo
        d = np.maximum(np.maximum(x_a - xx, xx - x_b), np.maximum(y_a - yy, yy - y_b))
        g = np.where(d <= 2 * u, .38, np.where(d <= 4.5 * u, .16, 0.0))
        g[I != 0] = 0
        if sky is not None:
            g[sky] *= .4
        A[:] = A * (1 - g[..., None]) + c * g[..., None]
        # dark backing board, then the tube outline and glyph strokes (stamped: pure colour after the palette snap)
        A[reg] = A[reg] * .35 + np.array([16, 12, 26.]) * .65
        tube = set()
        for x in range(x_a, x_b + 1):
            tube |= {(x, y_a), (x, y_b)}
        for y in range(y_a, y_b + 1):
            tube |= {(x_a, y), (x_b, y)}
        if vertical:
            y = y_a + 2
            while y < y_b - 2:
                gl = rng.randint(0, 2)
                for x in range(x_a + 1, x_b):
                    if gl == 0 or (gl == 1 and x == (x_a + x_b) // 2):
                        tube.add((x, y))
                y += max(2, int(2 * u))
        else:
            x = x_a + 2
            while x < x_b - 1:
                for y in range(y_a + 2, y_b - 1):
                    if rng.random() < .7:
                        tube.add((x, y))
                x += max(2, int(1.8 * u)) + (1 if rng.random() < .4 else 0)
        core = np.clip(c * .55 + 255 * .45, 0, 255)
        for (x, y) in tube:
            if 0 <= x < W and 0 <= y < H:
                st.append((x, y, tuple(int(v) for v in core), 0))
        # reflection streak on the road
        if scene.get("weather") == "rain" or scene["place"] in PAVED:
            cx = (x_a + x_b) / 2
            for y in range(y0 + 2, min(H, y0 + int((y0 - y_a) * 1.2)), 2):   # broken horizontal ripple dashes
                f = (y - y0) / max(1.0, (y0 - y_a) * 1.2)
                half = sw * (.35 - .2 * f) * rng.uniform(.4, 1.0)
                off = rng.uniform(-1, 1) * u
                for x in range(int(cx + off - half), int(cx + off + half) + 1):
                    if 0 <= x < W and I[y, x] == 0:
                        A[y, x] = A[y, x] * (.45 + .3 * f) + c * (.55 - .3 * f)
        n += 1
    if n:
        trace.append("atmos: %d neon signs on the facades" % n)


def tall_grass(A, I, cv, ctx, scene, trace, rng):
    """rule (night pixel2, tallgrass): "in tall grass" = long blades rising from the ground in front of everything,
    taller toward the viewer, leaning with the breeze in three greens (dark root, mid, light tip), so an animal
    standing in it has its legs hidden (it stood on a lawn)"""
    H, W = I.shape
    y0 = ctx.y0
    u = H / 128.0
    autumn = scene.get("season") == "autumn"
    pal = [np.array(c, float) for c in ((70, 96, 40), (120, 140, 56), (186, 176, 92))] if autumn else \
          [np.array(c, float) for c in ((38, 84, 40), (66, 126, 52), (128, 170, 76))]
    night = scene["time"] == "night"
    if night:
        pal = [c * .45 + np.array([10, 14, 30.]) for c in pal]
    lean = rng.choice([-1, 1]) * rng.uniform(.15, .35)
    insts = getattr(cv, "id_inst", None) or {}
    gy = {k: _ground_y(_root(it)) for k, it in insts.items()}
    n = 0
    roots = sorted((rng.uniform(y0 + (H - y0) * .2, H + 2 * u), rng.uniform(-2, W + 2)) for _ in range(int(W * 2.2)))
    for ry, rx in roots:
        t = (ry - y0) / max(1.0, H - y0)
        h = (3 + 20 * t * t) * u * rng.uniform(.6, 1.15)
        lx = lean + rng.uniform(-.12, .12)
        steps = int(h) + 1
        for j in range(steps):
            f = j / max(1, steps - 1)
            x, y = int(rx + lx * j + .015 * j * j * np.sign(lx)), int(ry - j)
            if 0 <= x < W and 0 <= y < H:
                k = I[y, x]
                if k and ry < gy.get(k, H) - 5 * u:
                    continue   # a blade rooted behind a thing is hidden by it; only grass in front covers it
                A[y, x] = pal[0] if f < .35 else pal[1] if f < .8 else pal[2]
        n += 1
    trace.append("atmos: %d tall grass blades in front" % n)


def shore_mirror(A, I, cv, ctx, scene, trace, wr):
    """rule (night pixel2, shoremirror): calm water mirrors the far shore - the hills, treeline and mountains standing
    on the horizon appear upside down in the water under it, darker and tinted by the water, broken by ripple rows
    and fading with depth (the water was a plain blue sheet under a green shore)"""
    H, W = I.shape
    ya, yb = int(wr[0]), int(wr[1])
    y0 = int(ctx.y0)
    sky = getattr(cv, "sky_mask", None)
    src = A.copy()
    n = 0
    depth = min(yb - ya, int((H - y0) * .45))
    for dd in range(depth):
        yd = ya + dd
        ys = y0 - 1 - dd
        if ys < 0 or yd >= H:
            break
        if dd % 4 == 3:
            continue
        sh = int(round(math.sin(yd * 1.7) * .9))
        xs = np.arange(W)
        xd = np.clip(xs + sh, 0, W - 1)
        ok = (I[ys, xs] == 0) & (I[yd, xd] == 0)
        if sky is not None:
            ok &= ~sky[ys, xs]
        if not ok.any():
            continue
        a = .55 * (1 - dd / max(1.0, depth))
        tgt = src[yd, xd[ok]]
        A[yd, xd[ok]] = tgt * (1 - a) + (src[ys, xs[ok]] * .62 + tgt * .38) * a
        n += 1
    if n:
        trace.append("atmos: calm water mirrors the far shore (%d rows)" % n)


def reflections(A, I, cv, ctx, scene, trace, wr):
    ya, yb = wr
    H, W = I.shape
    water = np.zeros((H, W), bool)
    water[int(ya):int(yb)] = True
    water &= I == 0
    insts = getattr(cv, "id_inst", None) or {}
    n = 0
    src = A.copy()
    for k, it in insts.items():
        r = _root(it)
        if r.pose == "flying":
            continue
        gy = _ground_y(r)
        if not (ya - 3 <= gy <= yb + 2):
            continue
        m = I == k
        bb = _bbox(m)
        if bb is None:
            continue
        gyi = int(round(min(gy, bb[1] + 1)))
        for yd in range(gyi, min(int(yb), gyi + (gyi - bb[0]), water.shape[0])):   # lead: clip to the canvas (crash sweep 1718)
            dd = yd - gyi
            if dd % 4 == 3:
                continue   # rule: a reflection is broken by ripple rows
            ys = gyi - 1 - dd
            if ys < 0:
                break
            xs = np.nonzero(m[ys])[0]
            if not len(xs):
                continue
            sh = int(round(math.sin(yd * 1.9) * .9))
            xd = xs + sh
            ok = (xd >= 0) & (xd < W)
            xs, xd = xs[ok], xd[ok]
            ok = water[yd, xd]
            xs, xd = xs[ok], xd[ok]
            a = .62 * (1 - dd / max(8.0, (gyi - bb[0]) * 1.1))
            if a <= .05:
                break
            A[yd, xd] = A[yd, xd] * (1 - a) + src[ys, xs] * .78 * a
        n += 1
    if n:
        trace.append("atmos: %d things mirrored in the water" % n)
    return water


def glitter(A, I, cv, ctx, scene, trace, wr, rng):
    t = scene["time"]
    if t not in ("night", "sunset") or scene.get("weather") in ("rain", "fog", "snow"):
        return
    ya, yb = wr
    H, W = I.shape
    u = H / 128.0
    sx = ctx.sun[0]
    col = np.array((250, 236, 200) if t == "night" else (255, 214, 140), float)
    keep = getattr(cv, "tex_keep", None)
    if keep is None:
        keep = cv.tex_keep = set()
    y = int(ya) + 2
    while y < min(yb, A.shape[0]) - 1:   # (integ6) a lowered horizon can push the water band past the canvas
        tt = (y - ya) / max(1.0, H - ya)
        if rng.random() < .8:
            half = (1.0 + 6.0 * tt) * u * rng.uniform(.35, 1.0)
            cx = sx + rng.gauss(0, (1 + 4 * tt) * u)
            for x in range(int(cx - half), int(cx + half) + 1):
                if 0 <= x < W and I[y, x] == 0:
                    A[y, x] = A[y, x] * .15 + col * .85
                    keep.add((y, x))
        y += 2 if tt < .3 else 3
    trace.append("atmos: %s path on the water" % ("moon" if t == "night" else "sun"))


def moonlit_late(cv, trace):
    """called by pixelart.finish right after the cel bands (cv.px holds the banded colours)"""
    hits = getattr(cv, "moonlit_skip", None)
    if hits is None:
        return
    A = np.asarray(cv.px, float)
    I = np.asarray(cv.ids, np.int64)
    moonlit(A, I, cv, hits, trace)
    _merge_close(A, I)
    glow = getattr(cv, "fire_glow", None)
    if glow is not None:
        ob = (I > 0) & (glow > 0)
        A[ob] = A[ob] * (1 - glow[ob][:, None]) + np.array([255, 168, 84.]) * glow[ob][:, None]
    cv.px = [[list(p) for p in row] for row in A.tolist()]


def _merge_close(A, I, thr=10.0):
    """inside each object, cel bands that ended up nearly the same colour merge into the more common one (cooled
    low-contrast noise bands otherwise snap to different palette entries: camouflage blotches on a roof)"""
    for k in np.unique(I):
        if k == 0:
            continue
        m = I == k
        X = A[m]
        cols, inv, cnt = np.unique(X.round(1), axis=0, return_inverse=True, return_counts=True)
        if len(cols) < 2 or len(cols) > 40:
            continue
        inv = inv.ravel()
        order = np.argsort(-cnt)
        target = np.arange(len(cols))
        kept = []
        for j in order:
            for i in kept:
                d = cols[j] - cols[i]
                if cols[j] @ np.array([.3, .59, .11]) < 55:
                    continue   # dark bands are real shading (a ship's sails), not noise
                if (2 * d[0] ** 2 + 4 * d[1] ** 2 + 3 * d[2] ** 2) ** .5 / 3 < thr:
                    target[j] = i
                    break
            else:
                kept.append(j)
        A[m] = cols[target[inv]]


def moonlit(A, I, cv, hits, trace):
    idc = getattr(cv, "id_concept", None) or {}
    lit = np.zeros(I.shape, bool)
    for x, y in hits:
        lit[y, x] = True
    # lit windows after the glow paint are warm and bright: keep every warm-bright pixel too
    lit |= (A[..., 0] > 200) & (A[..., 1] > 140) & (A[..., 2] < 170)
    em = [k for k, c in idc.items() if c in EMISSIVE]
    m = (I > 0) & ~lit & ~np.isin(I, em)
    if not m.any():
        return
    plants = [k for k, c in idc.items() if c in PLANTS]
    org = np.isin(I, list(getattr(cv, "organic_ids", None) or ()) + plants)
    X = A[m]
    l = X @ np.array([.3, .59, .11])
    X = l[:, None] + (X - l[:, None]) * .7
    # rule: creatures (the subjects) are cooled more gently than buildings and things, so a brown owl stays a brown
    # owl at night instead of a black hole on navy (critic r1 review)
    gain = np.where(org[m][:, None], np.array([.9, .93, 1.03]), np.array([.78, .84, 1.02]))
    # rule: dark things only shift hue, they don't get darker (a dark ship went pure black on the night sea)
    kd = np.clip((l - 30) / 60, 0, 1)[:, None]
    gain = 1 + (gain - 1) * kd
    X *= gain
    X[:, 2] += 8 * (1 - kd[:, 0])
    A[m] = X
    trace.append("atmos: objects cooled to moonlight")


PLANTS = {"tree", "pine", "palm tree", "palm", "bush", "flower", "cactus", "oak", "willow", "birch", "sunflower", "rose",
          "tulip", "apple tree", "cherry tree", "christmas tree", "plant", "hedge"}
FIRES = {"campfire", "fire", "bonfire", "lantern", "candle", "torch", "lamp", "street lamp", "streetlight", "lamppost",
         "fireplace", "jack-o-lantern", "oil lamp", "fire pit"}


def firelight(A, I, cv, scene, trace):
    """rule (firelight): at night a fire or lamp lights its surroundings - two flat warm rings (pixel-art light
    pools, no smooth falloff to band) over the ground and over nearby things. The ring on objects is applied after
    the moonlight cooling (pixelart.finish), so a camper by the fire stays warm."""
    idc = getattr(cv, "id_concept", None) or {}
    insts = getattr(cv, "id_inst", None) or {}
    H, W = I.shape
    u = H / 128.0
    glow = np.zeros((H, W))
    n = 0
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    for k, c in idc.items():
        if c not in FIRES:
            continue
        m = I == k
        bb = _bbox(m)
        if bb is None:
            continue
        cy, cx = (bb[0] + bb[1]) / 2, (bb[2] + bb[3]) / 2
        h = bb[1] - bb[0] + 1
        R = max(22 * u, 2.2 * h) if c in ("campfire", "fire", "bonfire", "fireplace", "fire pit") else max(14 * u, 1.6 * h)
        R = min(R, H * .34)
        gy = bb[1]   # the pool lies on the ground under the light, flattened by perspective
        d = np.hypot((xx - cx) / R, (yy - gy) / (R * .42))
        g = np.where(d < .5, .26, np.where(d < 1.0, .12, 0.0))
        from . import formlight as _fl
        if _fl.on("fl_glow"):   # wave 13 (form): a softer pool - three faint steps, the outer ones barely there
            g = np.where(d < .4, .2, np.where(d < .7, .1, np.where(d < 1.0, .04, 0.0)))
        g[yy < gy - R * .12] = 0   # the pool does not climb the far ground like a dome
        # objects near the light catch it whatever their height (warmer: they face it)
        d2 = np.hypot((xx - cx) / (R * 1.3), (yy - cy) / (R * 1.3))
        g = np.where(I > 0, np.where(d2 < .5, .4, np.where(d2 < 1.0, .24, 0.0)), g)
        g[m] = 0
        g[(I == 0) & (yy < getattr(cv, "sky_y0", 0) + 1)] = 0   # never on the sky
        glow = np.maximum(glow, g)
        n += 1
    if not n:
        return None
    warm = np.array([255, 168, 84.])
    bg = I == 0
    A[bg] = A[bg] * (1 - glow[bg][:, None]) + warm * glow[bg][:, None]
    trace.append("atmos: %d fire / lamp light pools" % n)
    return glow


def candle_room(A, I, cv, ctx, scene, trace):
    """rule (night pixel2, candlelit): "by candlelight" with no named light: a small candle stands on the floor beside
    the subject (toward the picture's centre) and is the room's only light - the picture falls off from the flame
    in three flat warm rings into a dark room (critic P13)"""
    insts = getattr(cv, "id_inst", None) or {}
    H, W = I.shape
    u = H / 128.0
    best = None
    for k in insts:
        bb = _bbox(I == k)
        if bb is None:
            continue
        area = (bb[1] - bb[0] + 1) * (bb[3] - bb[2] + 1)
        if best is None or area > best[0]:
            best = (area, bb, (getattr(cv, "id_concept", None) or {}).get(k, ""))
    if best is None:
        cx, gy, top = W / 2, H * .85, H * .6
    else:
        y_a, y_b, x_a, x_b = best[1]
        side = 1 if (x_a + x_b) / 2 < W / 2 else -1
        cx = (x_b + 3 * u) if side > 0 else (x_a - 3 * u)
        cx = min(W - 4 * u, max(4 * u, cx))
        gy, top = min(H - 2 * u, y_b), y_a
        if any(w in str(best[2]) for w in ("table", "desk")):   # a candlelit dinner: the candle stands on the table
            cx, gy, top = x_a + (x_b - x_a) * .88, y_a + .5 * u, y_a - (y_b - y_a) * .8
    # the candle: brass dish, cream stick, two-tone flame
    def box(x0, y0_, x1, y1, c):
        x0, x1, y0_, y1 = int(round(x0)), int(round(x1)), int(round(y0_)), int(round(y1))
        for y in range(max(0, y0_), min(H, y1)):
            for x in range(max(0, x0), min(W, x1)):
                if I[y, x] == 0:
                    A[y, x] = c
                    st.append((x, y, c, 0))   # re-stamped after the palette snap (it ate the thin stick and flame)
    st = getattr(cv, "text_stamps", None)
    if st is None:
        st = cv.text_stamps = []
    sh = max(6 * u, (gy - top) * .2)
    box(cx - 3 * u, gy - 1.2 * u, cx + 3 * u, gy + .3 * u, (170, 126, 56))
    box(cx - 2.2 * u, gy - 1.6 * u, cx + 2.2 * u, gy - 1.2 * u, (214, 170, 84))
    box(cx - 1.1 * u, gy - 1.6 * u - sh, cx + 1.1 * u, gy - 1.6 * u, (244, 236, 214))
    box(cx + .4 * u, gy - 1.6 * u - sh, cx + 1.1 * u, gy - 1.6 * u, (214, 200, 176))
    fy = gy - 1.6 * u - sh
    box(cx - .9 * u, fy - 3.4 * u, cx + .9 * u, fy - .2 * u, (255, 160, 50))
    box(cx - .45 * u, fy - 2.4 * u, cx + .45 * u, fy - .5 * u, (255, 246, 200))
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    cv.pp_candle = (cx, fy)   # wave 19 (plan, pp_practical): the candle is the room's light source
    R = H * .62
    d = np.hypot((xx - cx) / R, (yy - fy) / (R * .9))
    L = np.select([d < .3, d < .6, d < .9], [1.05, .95, .86], .78)   # gentle steps: the rings read as big circles
    warm = np.select([d < .3, d < .6, d < .9], [.28, .21, .15], .11)
    warm = np.where(I > 0, warm * .45, warm)   # things keep their own colour (a blue robe went grey)
    flame = (np.abs(xx - cx) < 1.2 * u) & (yy > fy - 3 * u) & (yy < fy)
    L[flame] = 1.0
    warm[flame] = 0
    A[:] = A * L[..., None] * (1 - warm[..., None]) + np.array([255, 170, 80.]) * warm[..., None]
    trace.append("atmos: candlelit room - a candle by the subject, light falls off in rings")


MOONS = {"full moon", "crescent moon", "moon", "half moon", "harvest moon", "blood moon"}


def moon_keep(A, I, cv, ctx, scene, trace):
    """rule (moonkeep): a moon the prompt asked for must be seen - if its entity is mostly hidden behind the subject,
    the sky's own full moon is drawn in its usual place (background pixels only)"""
    idc = getattr(cv, "id_concept", None) or {}
    insts = getattr(cv, "id_inst", None) or {}
    ks = [k for k, c in idc.items() if c in MOONS]
    if not ks:
        return
    vis = sum(int((I == k).sum()) for k in ks)
    exp = sum(math.pi * (getattr(insts.get(k), "h", 8) / 2) ** 2 for k in ks)
    if vis > .4 * exp:
        return
    H, W = I.shape
    sx, sy = ctx.sun
    R = H * .06
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    d = np.hypot(xx - sx, yy - sy)
    bg = I == 0
    ring = bg & (d > R * 1.05) & (d < R * 1.6)
    A[ring] = A[ring] * .84 + np.array([150, 165, 215.]) * .16
    disc = bg & (d <= R)
    A[disc] = np.array([246, 240, 212.])
    for cx, cy, r in ((-.35, .2, .26), (-.05, -.4, .17), (.3, .25, .2)):
        mm = disc & (np.hypot(xx - sx - cx * R, yy - sy - cy * R) < r * R)
        A[mm] = np.array([226, 218, 194.])
    trace.append("atmos: the named moon was hidden behind the subject -> full moon drawn in the sky")


def window_pool(A, I, cv, hits):
    """a soft warm pool of light on the ground under lit windows"""
    if not hits:
        return
    from . import formlight as _fl
    if _fl.on("fl_winpool"):
        return _fl.window_patches(A, I, cv, hits)   # wave 13 (form): each window throws its own patch, no ellipse plate
    H, W = I.shape
    by = {}
    for x, y in hits:
        by.setdefault(I[y, x], []).append((x, y))
    insts = getattr(cv, "id_inst", None) or {}
    for k, pts in by.items():
        it = insts.get(k)
        if it is None:
            continue
        gy = _ground_y(_root(it))
        xs = [p[0] for p in pts]
        cx, half = (min(xs) + max(xs)) / 2, (max(xs) - min(xs)) / 2 + 4
        for y in range(int(gy), min(H, int(gy + half * .25) + 1)):
            for x in range(max(0, int(cx - half * 1.1)), min(W, int(cx + half * 1.1) + 1)):
                if I[y, x]:
                    continue
                d = ((x - cx) / (half * 1.1)) ** 2 + ((y - gy) / max(1, half * .25)) ** 2
                if d < 1:
                    a = .26 if d < .45 else .13
                    A[y, x] = A[y, x] * (1 - a) + np.array([255, 190, 110]) * a


# ------------------------------------------------------------------------------------------------------------------
def fog2(A, I, cv, ctx, scene, trace, rng):
    from .shading import fbm
    H, W = I.shape
    y0 = ctx.y0
    u = H / 128.0
    night = scene["time"] == "night"
    fc = np.array((205, 210, 216) if scene["time"] == "day" else (225, 200, 190) if scene["time"] == "sunset" else (70, 78, 104), float)
    rows = np.arange(H)[:, None].astype(float)
    cols = np.arange(W)[None, :].astype(float)
    # background density: thick at the horizon, thinning up the sky and toward the viewer, in 3 flat layers with
    # wavy (sin + fbm) boundaries so the palette snap gives fog banks, not stripes
    wav = np.array([[fbm(x * .04 * 128 / H, 3.1, 77) for x in range(W)]])
    edge = (np.sin(cols / W * 9.0 + 1.3) * 1.4 + (wav - .5) * 6) * u
    yy = rows + edge
    below = (yy - y0) / max(1.0, H - y0)
    above = (y0 - yy) / max(1.0, y0)
    dens = np.where(yy >= y0, np.select([below < .18, below < .42, below < .7], [.72, .5, .3], .12),
                    np.select([above < .25, above < .55], [.7, .55], .42))
    # rule (moodfog): a lonely / gloomy mood's fog is a light haze, not a fog bank
    lite = {"mood": .3, "mist": .55}.get(scene.get("weather_src"), 1.0) if on("moodfog") else 1.0
    dens = dens * lite
    if lite < 1:
        dens = np.where(yy < y0, dens * .6, dens)   # rule: a light mist keeps some sky colour (critic: beige monochrome)
    near = getattr(ctx, "near_bg", None)
    bg = I == 0
    dmap = np.where(bg, dens, 0.0)
    if near is not None:
        dmap[near] = dens[near] * .25   # rule: the framing trees are close: almost clear
    # objects: depth from where they stand (far = near the horizon)
    insts = getattr(cv, "id_inst", None) or {}
    for k, it in insts.items():
        r = _root(it)
        if r.pose == "flying":
            t = .45
        else:
            t = min(1.0, max(0.0, (_ground_y(r) - y0) / max(1.0, H - y0)))
        a = .78 * (1 - t) ** 1.6 * lite
        a = round(a * 4) / 4   # rule: object fog in quarter steps: a far thing is one flat ghost tone
        if a > 0:
            dmap[I == k] = a
    A[:] = A * (1 - dmap[..., None]) + fc * dmap[..., None]
    # drifting wisps in the middle distance: long flat lens shapes over the background and far things
    for _ in range(rng.randint(2, 4)):
        cy = y0 + rng.uniform(-.06, .22) * (H - y0)
        cx = rng.uniform(.1, .9) * W
        ln = rng.uniform(.35, .7) * W
        th = rng.uniform(1.2, 2.6) * u
        tt = min(1.0, max(0.0, (cy - y0) / (H - y0)))
        a = .3 * (1 - tt * .6)
        for y in range(max(0, int(cy - th)), min(H, int(cy + th) + 1)):
            w = ln / 2 * math.sqrt(max(0.0, 1 - ((y - cy) / th) ** 2))
            x0, x1 = max(0, int(cx - w)), min(W, int(cx + w))
            if x1 <= x0:
                continue
            seg = slice(x0, x1)
            ok = I[y, seg] == 0
            for k in np.unique(I[y, seg]):
                if k and k in insts:
                    gy = _ground_y(_root(insts[k]))
                    if gy < cy + 2:
                        ok |= I[y, seg] == k   # rule: a wisp passes in front of things standing behind it
            A[y, seg][ok] = A[y, seg][ok] * (1 - a) + fc * a
    trace.append("atmos: fog in depth layers + %s wisps" % ("night" if night else "pale"))


def rain2(A, I, cv, ctx, scene, trace, rng, water):
    H, W = I.shape
    y0 = ctx.y0
    u = H / 128.0
    night = scene["time"] == "night"
    col = np.array((150, 165, 205) if night else (205, 214, 232), float)
    keep = getattr(cv, "tex_keep", None)
    if keep is None:
        keep = cv.tex_keep = set()
    slant = .28
    from .skies import on as _sk_on
    rv = _sk_on("sk_rainval")
    dcol = np.array((96, 104, 124), float)
    # rule: far rain = short faint streaks, near rain = fewer, longer, brighter ones (two depth layers)
    for layer, (n, ln, a) in enumerate(((int(W * H / (110 * u * u)), 2.2, .3), (int(W * H / (420 * u * u)), 5.5, .55))):
        L = max(2, int(round(ln * u)))
        for _ in range(n):
            x, y = rng.uniform(0, W), rng.uniform(-L, H)
            for s in range(L):
                yy, xx = int(y + s), int(x - slant * s)
                if 0 <= yy < H and 0 <= xx < W:
                    if rv and A[yy, xx].mean() > 168:
                        # wave 14 (skies, sk_rainval): against a light sky / wall a streak reads DARKER than what is
                        # behind it (it vanished as a pale line on pale grey); against dark things it stays light
                        A[yy, xx] = A[yy, xx] * (1 - a * .8) + dcol * a * .8
                    else:
                        A[yy, xx] = A[yy, xx] * (1 - a) + col * a
    # puddles: flat lenses on the ground holding the sky colour, with a darker lip
    if scene.get("place") not in ("water", "beach", "underwater", "space"):
        sky = A[max(0, int(y0 * .3)), :].mean(0)
        for _ in range(rng.randint(2, 4)):
            py = rng.uniform(y0 + (H - y0) * .35, H - 3 * u)
            tt = (py - y0) / (H - y0)
            rx, ry = (4 + 10 * tt) * u * rng.uniform(.7, 1.2), (.7 + 1.2 * tt) * u
            px = rng.uniform(.1, .9) * W
            for y in range(int(py - ry - 1), int(py + ry) + 2):
                for x in range(int(px - rx - 1), int(px + rx) + 2):
                    if not (0 <= y < H and 0 <= x < W) or I[y, x] or (water is not None and water[y, x]):
                        continue
                    d = ((x - px) / rx) ** 2 + ((y - py) / ry) ** 2
                    if d < 1:
                        A[y, x] = A[y, x] * .3 + sky * .7 * (1.05 if d < .3 and y < py else .92)
                        keep.add((y, x))
                    elif d < 1.5 and y >= py:
                        A[y, x] *= .82
    # splash crowns: a bright pixel with two side droplets one row up, on the ground and on the tops of things
    nspl = int(W * (H - y0) / ((150 if night else 110) * u * u))
    for _ in range(nspl):
        x = int(rng.uniform(1, W - 1))
        y = int(y0 + 2 + (H - y0 - 3) * rng.random() ** .7)
        if y >= H or y < 1:
            continue
        if I[y, x] != 0 and I[y - 1, x] == I[y, x]:
            continue   # splashes only on the ground or on an object's top edge
        for dx, dy, a in ((0, 0, .8), (-1, -1, .6), (1, -1, .6)):
            xx, yy = x + dx, y + dy
            if 0 <= xx < W and 0 <= yy < H:
                A[yy, xx] = A[yy, xx] * (1 - a) + col * 1.08 * a
                keep.add((yy, xx))
    # rule: the wet ground is darker and a little more saturated
    g = (I == 0)
    g[:int(y0) + 1] = False
    A[g] *= .9
    trace.append("atmos: rain in two layers, splashes, puddles")


def snowcaps(A, I, cv, trace):
    idc = getattr(cv, "id_concept", None) or {}
    organic = getattr(cv, "organic_ids", set()) or set()
    H, W = I.shape
    keep = getattr(cv, "tex_keep", None)
    if keep is None:
        keep = cv.tex_keep = set()
    hi, lo = np.array([246, 249, 255.]), np.array([196, 208, 236.])
    n = 0
    top = np.full(W, -1)
    for k in np.unique(I):
        if k == 0 or k in organic or idc.get(k) in EMISSIVE:
            continue
        m = I == k
        if m.sum() < 30:
            continue
        # top edge pixels: object pixel whose upper neighbour is not this object
        up = np.zeros_like(m)
        up[1:] = m[1:] & ~m[:-1]
        up[0] = m[0]
        ys, xs = np.nonzero(up)
        for y, x in zip(ys, xs):
            # rule: snow only settles on flat-ish tops: a neighbour top edge within 1 px on both sides
            flat = 0
            for dx in (-1, 1):
                xx = x + dx
                if 0 <= xx < W and any(0 <= y + dy < H and up[y + dy, xx] for dy in (-1, 0, 1)):
                    flat += 1
            if flat < 2:
                continue
            A[y, x] = hi
            keep.add((y, x))
            if y + 1 < H and m[y + 1, x] and (x + y) % 3:
                A[y + 1, x] = lo
                keep.add((y + 1, x))
        n += 1
    if n:
        trace.append("atmos: snow caps on %d objects" % n)


def wind(A, I, cv, ctx, scene, trace, rng):
    H, W = I.shape
    u = H / 128.0
    y0 = ctx.y0
    keep = getattr(cv, "tex_keep", None)
    if keep is None:
        keep = cv.tex_keep = set()
    col = np.array((240, 246, 255.))
    # rule: wind = a few long thin gust lines with a curl at the end, in the sky and over the far ground
    for _ in range(rng.randint(4, 6)):
        cy = rng.uniform(.12, 1.05) * y0
        cx = rng.uniform(0, W)
        ln = rng.uniform(.18, .32) * W
        ph = rng.uniform(0, 6)
        pts = []
        for s in range(int(ln)):
            x = cx + s
            y = cy + math.sin(s / ln * 3.2 + ph) * 1.5 * u
            pts.append((x, y))
        r = 2.2 * u
        ex, ey = pts[-1]
        for a in range(0, 300, 18):
            ang = math.radians(a) - math.pi / 2
            pts.append((ex + r * math.cos(ang), ey + r + r * math.sin(ang)))
        for i, (x, y) in enumerate(pts):
            x, y = int(x) % W, int(y)
            if 0 <= y < H and I[y, x] == 0:
                a = .55 if i % 9 else .3
                A[y, x] = A[y, x] * (1 - a) + col * a
                keep.add((y, x))
    # a few leaves tumbling along with the gusts
    lc = [np.array(c, float) for c in ((210, 120, 50), (150, 170, 60), (190, 80, 40))]
    for _ in range(rng.randint(5, 9)):
        x, y = rng.uniform(0, W), rng.uniform(.3, 1.3) * y0
        c = lc[rng.randrange(3)]
        for dx, dy in ((0, 0), (1, 0), (1, -1) if rng.random() < .5 else (0, 1)):
            xx, yy = int(x + dx), int(y + dy)
            if 0 <= xx < W and 0 <= yy < H and I[yy, xx] == 0:
                A[yy, xx] = c
                keep.add((yy, xx))
    trace.append("atmos: wind gusts + blowing leaves")


def god_rays(A, I, cv, ctx, scene, trace, rng):
    """rule (rays): sun shafts in a forest or in thin fog - 3-5 flat pale wedges fanning down from the sun, over the
    background only, in two flat alpha steps (near the sun / farther) so the palette keeps them as clean shapes"""
    H, W = I.shape
    sx, sy = ctx.sun
    col = np.array((255, 236, 180) if scene["time"] == "day" else (255, 196, 130), float)
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    ang = np.degrees(np.arctan2(yy - sy, xx - sx))   # 90 = straight down
    dist = np.hypot(yy - sy, xx - sx)
    base = 90 + (-35 if sx < W / 2 else 35)   # rule: shafts lean away from the sun's side, into the frame
    n = rng.randint(3, 5)
    bg = (I == 0) & (yy > max(sy, ctx.y0 - H * .14))   # shafts show among the trees, not across the open sky
    near = getattr(ctx, "near_bg", None)
    tot = np.zeros((H, W))
    for k in range(n):
        a0 = base + (k - (n - 1) / 2) * rng.uniform(9, 13)
        wdt = rng.uniform(2.5, 5.0)
        m = (np.abs(ang - a0) < wdt) & bg
        a = np.where(dist < H * .55, .16, .09)
        tot = np.maximum(tot, np.where(m, a, 0))
    if near is not None:
        tot = tot * np.where(near, .6, 1.0)
    A[:] = A * (1 - tot[..., None]) + col * tot[..., None]
    trace.append("atmos: %d sun shafts" % n)


SCREENS = {"tv", "television", "monitor", "computer", "laptop", "screen", "tablet", "phone", "smartphone", "aquarium",
           "fish tank"}


def night_room(A, I, cv, ctx, scene, trace):
    """rule (night pixel2, nightroom): a room at night is lit by what is in it. With no lamp / fire / candle the room
    is moonlit - walls and floor cool to blue-violet and the window lays a pale blue patch with its cross shadow on
    the floor (it was a flat olive-grey room); a TV / screen / laptop casts a cool blue glow round itself"""
    idc = getattr(cv, "id_concept", None) or {}
    H, W = I.shape
    u = H / 128.0
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    lit = any(c in FIRES for c in idc.values()) or scene.get("_candle")
    bg = I == 0
    win = getattr(ctx, "room_window", None)
    from .picplan import on as _pp_on
    if not lit and _pp_on("pp_practical"):
        # wave 19 (plan, pp_practical): night is low value AND low chroma, not a blue multiply (value_light_colour rule 7,
        # copy_room S8-S9): half the chroma, value to about .62, a faint cool cast (b* about -4) only
        l = A[bg] @ np.array([.3, .59, .11])
        X = l[:, None] + (A[bg] - l[:, None]) * .5
        A[bg] = X * .62 + np.array([0, 2, 9.])
    elif not lit:
        A[bg] = A[bg] * np.array([.74, .8, 1.0]) + np.array([4, 8, 26.])
        if win is not None:
            wx, wy, ww, wh = win
            y0 = ctx.y0
            yt, yb = y0 + (H - y0) * .2, y0 + (H - y0) * .85
            wcx = wx + ww / 2
            side = 1 if wcx < W / 2 else -1
            for y in range(int(yt), min(H, int(yb))):
                v = (y - yt) / (yb - yt)
                grow = 1 + .7 * v
                sh = side * W * (.03 + .2 * v)
                xl, xr = wcx + (wx - wcx) * grow + sh, wcx + (wx + ww - wcx) * grow + sh
                for x in range(max(0, int(xl)), min(W, int(xr) + 1)):
                    uu = (x - xl) / max(1.0, xr - xl)
                    if abs(uu - .5) < .04 or abs(v - .5) < .035 or I[y, x]:
                        continue
                    A[y, x] = A[y, x] * .7 + np.array([150, 170, 230.]) * .3
        trace.append("atmos: moonlit room (cool walls, window patch)")
    else:
        from . import formlight as _fl
        if _fl.on("fl_room"):
            _fl.room_falloff(A, I, cv, trace)   # wave 13 (form): the lamp / fire lights the room, its far corners fall dark
    n = 0
    for k, c in idc.items():
        if c not in SCREENS:
            continue
        m = I == k
        bb = _bbox(m)
        if bb is None:
            continue
        cy, cx = (bb[0] + bb[1]) / 2, (bb[2] + bb[3]) / 2
        R = max(18 * u, 1.3 * (bb[1] - bb[0] + 1))
        d = np.hypot((xx - cx) / R, (yy - cy) / (R * .8))
        g = np.where(d < .55, .26, np.where(d < 1.0, .12, 0.0))
        g[m] = 0
        A[:] = A * (1 - g[..., None]) + np.array([120, 170, 255.]) * g[..., None]
        n += 1
    if n:
        trace.append("atmos: %d screens glow blue" % n)


def after_rain(A, I, cv, ctx, scene, trace, rng):
    """the ground after rain: darker and wet, with 3-5 flat puddles holding the sky's colour (a lighter rim on the far
    edge, a dark lip on the near one) and a few last drips"""
    H, W = I.shape
    y0 = ctx.y0
    u = H / 128.0
    keep = getattr(cv, "tex_keep", None)
    if keep is None:
        keep = cv.tex_keep = set()
    g = (I == 0)
    g[:int(y0) + 1] = False
    wr = getattr(ctx, "water_rows", None)
    if wr:
        g[int(wr[0]):int(wr[1])] = False
    A[g] *= .88
    sky = A[max(0, int(y0 * .45)), :].mean(0)
    for _ in range(rng.randint(3, 5)):
        py = rng.uniform(y0 + (H - y0) * .3, H - 3 * u)
        tt = (py - y0) / (H - y0)
        rx, ry = (5 + 12 * tt) * u * rng.uniform(.7, 1.2), (.8 + 1.4 * tt) * u
        px = rng.uniform(.1, .9) * W
        for y in range(int(py - ry - 1), int(py + ry) + 2):
            for x in range(int(px - rx - 1), int(px + rx) + 2):
                if not (0 <= y < H and 0 <= x < W) or not g[y, x]:
                    continue
                d = ((x - px) / rx) ** 2 + ((y - py) / ry) ** 2
                if d < 1:
                    A[y, x] = sky * (1.08 if (d > .6 and y < py) else .95)
                    keep.add((y, x))
                elif d < 1.6 and y >= py:
                    A[y, x] *= .8
    trace.append("atmos: after the rain - wet ground, puddles holding the sky")


def spotlight(A, I, cv, ctx, scene, trace):
    """rule (night pixel2, spotlight): "under a spotlight" = a dark room and one hard cone of light from above onto the
    main subject - the cone a pale wedge in two steps, a bright oval on the floor, everything outside it sunk into
    shadow (critic3 S64: the ballerina stood in a lit bedroom)"""
    insts = getattr(cv, "id_inst", None) or {}
    H, W = I.shape
    best = None
    for k in insts:
        bb = _bbox(I == k)
        if bb is not None and (best is None or (bb[1] - bb[0]) * (bb[3] - bb[2]) > (best[1] - best[0]) * (best[3] - best[2])):
            best = bb
    if best is None:
        return
    y_a, y_b, x_a, x_b = best
    cx = (x_a + x_b) / 2
    wtop, wbot = (x_b - x_a) * .25 + 2, (x_b - x_a) * .75 + 4
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    tt = np.clip(yy / max(1.0, y_b), 0, 1)
    half = wtop + (wbot - wtop) * tt
    cone = (np.abs(xx - cx) < half) & (yy <= y_b)
    floor = (((xx - cx) / (wbot * 1.1)) ** 2 + ((yy - y_b) / max(2.0, (H - y_b) * .35 + 2)) ** 2) < 1
    lit = cone | floor
    A[~lit & (I == 0)] *= .28
    A[~lit & (I != 0)] *= .5
    A[cone & (I == 0)] = A[cone & (I == 0)] * .72 + np.array([255, 246, 220.]) * .28
    A[floor & (I == 0)] = A[floor & (I == 0)] * .6 + np.array([255, 246, 220.]) * .4
    trace.append("atmos: spotlight cone on the subject, the rest in shadow")


def chimney_smoke(A, I, cv, ctx, scene, trace, rng):
    """rule (night pixel2, chimney): smoke from a house's chimney - the chimney is the narrow bump on the top of the
    house's silhouette; from it a column of overlapping puffs rises, growing, curling and drifting downwind, two
    flat tones (lit top, shade) and thinning out (critic: the smoke was a separate grey blob beside the house)"""
    insts = getattr(cv, "id_inst", None) or {}
    H, W = I.shape
    u = H / 128.0
    hosts = cv.chimney_hosts
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    night = scene["time"] == "night"
    lit = np.array((214, 216, 222.) if not night else (120, 124, 150.))
    shade = np.array((168, 170, 182.) if not night else (84, 88, 116.))
    drift = rng.choice([-1, 1])
    n = 0
    ks = [k for k, it in insts.items() if str(getattr(it, "concept", "")) in hosts]
    if not ks:   # the sim drew its own host (a factory): smoke from that drawing
        ks = [k for k, it in insts.items() if str(getattr(it, "concept", "")).startswith("sim fx=smoke")]
    for k in ks:
        m = I == k
        bb = _bbox(m)
        if bb is None:
            continue
        y_a, y_b, x_a, x_b = bb
        topp = np.full(W, H)
        cols = np.nonzero(m.any(0))[0]
        for x in cols:
            topp[x] = np.nonzero(m[:, x])[0].min()
        best, bump = None, 1.5
        wd = max(4, int((x_b - x_a) * .25))
        if str(getattr(insts[k], "concept", "")) in FIRES or str(getattr(insts[k], "concept", "")) in ("fire", "bonfire"):
            best = int(round((x_a + x_b) / 2))   # a fire smokes from the tip of its flames
            topp[best] = y_a + 1
            cols = []
        for x in cols:
            lo, hi = max(x_a, x - wd), min(x_b, x + wd)
            ring = [topp[j] for j in range(lo, hi + 1) if abs(j - x) > 2 and topp[j] < H]
            if not ring:
                continue
            b_ = np.median(ring) - topp[x]
            if b_ > bump:
                best, bump = x, b_
        if best is None:
            continue
        cx, cy = float(best), float(topp[best]) - 1
        hgt = y_b - y_a
        smoke = np.zeros((H, W))
        shd = np.zeros((H, W), bool)
        for i in range(18):
            t = i / 18
            px = cx + drift * (t ** 1.6) * hgt * .7 + math.sin(t * 7) * 1.5 * u
            py = cy - t * hgt * 1.0
            r = (2.2 + 6.5 * t) * u
            mm = np.hypot(xx - px, (yy - py) * 1.1) < r
            smoke[mm] = np.maximum(smoke[mm], 1.0 - .55 * t if t < .6 else .6 - .5 * (t - .6))
            shd |= mm & (yy > py + r * .3)
        smoke[I != 0] = 0
        col = np.where(shd[..., None], shade, lit)
        A[:] = A * (1 - smoke[..., None]) + col * smoke[..., None]
        n += 1
    if n:
        trace.append("atmos: chimney smoke from %d houses" % n)


def caustics(A, I, cv, ctx, scene, trace):
    """rule (night pixel2, caustics): under water the sea floor is laced with bright caustic light - a net of thin
    wavy lines (two crossing wave fields, where they meet), squashed by perspective, fading with depth"""
    H, W = I.shape
    y0 = ctx.y0
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    t = np.clip((yy - y0) / max(1.0, H - y0), 0, 1)
    z = 1 / (t + .15)
    X = (xx - W / 2) / W * z * 9
    Z = z * 6
    f1 = np.abs(np.sin(X + np.sin(Z * .9) * 1.3))
    f2 = np.abs(np.sin(X * .7 - Z + np.sin(X * .6) * 1.1))
    net = (np.minimum(f1, f2) < .12) & (I == 0) & (yy > y0 + 2)
    a = .38 * (.4 + .6 * t)
    A[net] = A[net] * (1 - a[net][:, None]) + np.array([235, 250, 255.]) * a[net][:, None]
    trace.append("atmos: caustic light on the sea floor")


def _sparkle(A, st, x, y, c, big, H, W):
    """a 4-point pixel sparkle: bright core, arms (stamped so the cleanup keeps it)"""
    pts = [(0, 0, 1.0)] + [(dx, dy, .75) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))]
    if big:
        pts += [(dx, dy, .5) for dx, dy in ((2, 0), (-2, 0), (0, 2), (0, -2))]
    for dx, dy, a in pts:
        xi, yi = x + dx, y + dy
        if 0 <= xi < W and 0 <= yi < H:
            col = tuple(int(c[i] * a + 255 * (1 - a) * (a > .9)) if a < 1 else 255 for i in range(3)) if a < 1 else (255, 255, 250)
            A[yi, xi] = col
            st.append((xi, yi, col, None))


def magic_motes(A, I, cv, ctx, scene, trace, rng, tk):
    """rule (night pixel2, magic): an enchanted / magical / fairy picture is full of floating light - pastel motes with
    a soft glow (gold, mint, pink, lilac), a few 4-point sparkles, and around a spell-caster or a fairy a dense burst
    of sparkles at the hand / wings (the forest was an ordinary forest; "a wizard casting a spell" cast nothing)"""
    H, W = I.shape
    u = H / 128.0
    st = getattr(cv, "text_stamps", None)
    if st is None:
        st = cv.text_stamps = []
    pal = [(255, 226, 120), (150, 255, 210), (255, 160, 220), (200, 170, 255)]
    night = scene["time"] == "night"
    n = int(W * H / (260 * u * u)) if tk & {"enchanted", "magical", "mystical", "fairytale", "dreamy", "whimsical", "enchanting"} else int(W * H / (600 * u * u))
    big = u > 1.2
    for _ in range(n):
        x, y = int(rng.uniform(2, W - 3)), int(rng.uniform(H * .1, H - 3))
        c = np.array(rng.choice(pal), float)
        core = [(0, 0), (1, 0), (0, 1), (1, 1)] if big else [(0, 0)]
        halo = [(-1, 0), (-1, 1), (2, 0), (2, 1), (0, -1), (1, -1), (0, 2), (1, 2)] if big else [(1, 0), (-1, 0), (0, 1), (0, -1)]
        for dx, dy in halo:
            A[y + dy, x + dx] = A[y + dy, x + dx] * (.45 if night else .55) + c * (.55 if night else .45)
        cc = tuple(int(v) for v in c * .45 + 255 * .55)
        for dx, dy in core:
            A[y + dy, x + dx] = cc
            st.append((x + dx, y + dy, cc, None))
    for _ in range(max(3, n // 12)):
        _sparkle(A, st, int(rng.uniform(2, W - 2)), int(rng.uniform(H * .08, H * .9)), rng.choice(pal), rng.random() < .3, H, W)
    # a burst at a caster's hand or around a fairy
    if tk & {"casting", "casts", "spell", "spells", "wand", "fairy", "fairies", "pixie", "pixies"}:
        insts = getattr(cv, "id_inst", None) or {}
        best = None
        for k, it in insts.items():
            if str(getattr(it, "concept", "")) in ("person", "fairy", "wizard", "witch", "elf", "pixie", "sorcerer", "mage"):
                bb = _bbox(I == k)
                if bb is not None and (best is None or (bb[1] - bb[0]) > (best[1] - best[0])):
                    best = bb
        if best is not None:
            y_a, y_b, x_a, x_b = best
            hgt = y_b - y_a
            side = 1 if (x_a + x_b) / 2 < W / 2 else -1   # the free side, toward the middle of the picture
            cx = (x_b + hgt * .12) if side > 0 else (x_a - hgt * .12)
            cy = y_a + hgt * .3
            fairy = bool(tk & {"fairy", "fairies", "pixie", "pixies"})
            if fairy:
                cx, cy = (x_a + x_b) / 2, y_a + hgt * .35
            yy, xx = np.mgrid[0:H, 0:W].astype(float)
            c = np.array(rng.choice(pal), float)
            R = hgt * (.5 if fairy else .28)
            d = np.hypot(xx - cx, yy - cy) / max(1.0, R)
            g = np.where(d < .4, .3, np.where(d < .8, .1, 0.0))
            g[I > 0] *= .4   # the light falls on things more weakly than it hangs in the air
            A[:] = A * (1 - g[..., None]) + c * g[..., None]
            for _ in range(18 if not fairy else 26):
                ang, rr = rng.uniform(0, 6.283), R * rng.uniform(.1, 1.2)
                _sparkle(A, st, int(cx + math.cos(ang) * rr), int(cy + math.sin(ang) * rr * .9), tuple(int(v) for v in c),
                         rng.random() < .6, H, W)
    trace.append("atmos: magic motes and sparkles")


def nebula(A, I, cv, ctx, scene, trace, rng):
    """rule (night pixel2, nebula): a nebula / galaxy in space = big soft clouds of magenta, violet and teal gas in
    three stepped density levels with ragged noise edges, behind the stars and ships, a few bright young stars in it"""
    from .shading import fbm
    H, W = I.shape
    bg = (I == 0) & ((A @ np.array([.3, .59, .11])) < 70)   # (critic3) dark space only: planets stay in front
    cols = [np.array(c, float) for c in rng.choice([((190, 60, 150), (110, 60, 190), (60, 170, 190)),
                                                     ((220, 90, 80), (170, 60, 140), (70, 90, 190))])]
    N = np.array([[fbm(x * .022 * 128 / W, y * .022 * 128 / H, 61) for x in range(W)] for y in range(H)])
    N2 = np.array([[fbm(x * .05 * 128 / W + 7, y * .05 * 128 / H, 67) for x in range(W)] for y in range(H)])
    band = np.abs(np.arange(H)[:, None] - (H * .45 + (np.arange(W)[None, :] - W / 2) * rng.uniform(-.5, .5))) / H
    dens = N - band * .9
    for lv, a in ((.36, .18), (.46, .3), (.54, .42)):
        m = bg & (dens > lv)
        c = np.where((N2 > .5)[..., None], cols[0], cols[1]) if lv < .5 else cols[2] * .4 + cols[0] * .6
        A[m] = A[m] * (1 - a) + (c[m] if c.ndim == 3 else c) * a
    st = getattr(cv, "text_stamps", None)
    if st is None:
        st = cv.text_stamps = []
    ys, xs = np.nonzero(bg & (dens > .42))
    for i in rng.sample(range(len(ys)), min(len(ys), 12)) if len(ys) else []:
        _sparkle(A, st, int(xs[i]), int(ys[i]), (255, 250, 240), rng.random() < .25, H, W)
    trace.append("atmos: nebula clouds")


def bats(A, I, cv, ctx, scene, trace, rng):
    """rule (night pixel2, bats): a haunted / spooky night has a few bat silhouettes against the sky (an M shape with
    a body pixel), mostly near the moon / roof line"""
    H, W = I.shape
    u = H / 128.0
    sky = getattr(cv, "sky_mask", None)
    st = getattr(cv, "text_stamps", None)
    if st is None:
        st = cv.text_stamps = []
    dark = (18, 14, 26)
    n = 0
    lum = A @ np.array([.3, .59, .11])
    shape = [(-4, -1), (-3, -1), (3, -1), (4, -1), (-3, 0), (-2, 0), (-1, 0), (0, 0), (1, 0), (2, 0), (3, 0),
             (-1, -1), (1, -1), (0, 1)]
    ok_sky = sky if sky is not None else (I == 0)
    cand = []
    for _ in range(120):
        cx, cy = int(rng.uniform(.08, .92) * W), int(rng.uniform(.1, .75) * ctx.y0)
        inside = [0 <= cx + dx < W and 0 <= cy + dy < H for dx, dy in shape]
        if all(inside) and sum(bool(ok_sky[cy + dy, cx + dx]) for dx, dy in shape) >= 11 \
                and all(I[cy + dy, cx + dx] == 0 for dx, dy in shape):
            cand.append((lum[cy, cx], cx, cy))   # (critic3) on plain sky only - on clouds they read as smudges
    cand.sort(reverse=True)   # against the lightest sky first
    picks = []
    # the moon: the brightest background blob high in the sky - one bat crosses it, a couple flit near it
    top = (I == 0) & (np.arange(H)[:, None] < ctx.y0 * .7) & (lum > 170) & (A[..., 0] >= A[..., 2] - 6)   # warm white moon, not a blue cloud
    if top.sum() > 6:
        my, mx = np.nonzero(top)
        mcx, mcy = int(np.median(mx)), int(np.median(my))
        rr = max(4, int(np.sqrt(top.sum() / 3.14)))
        for ox, oy in ((0, 0), (-3 * rr, rr), (2 * rr, -2 * rr)):
            cx, cy = mcx + ox, mcy + oy
            if all(0 <= cx + dx < W and 0 <= cy + dy < H and I[cy + dy, cx + dx] == 0 for dx, dy in shape):
                picks.append((cx, cy))
    for l_, cx, cy in cand:
        if all(abs(cx - p[0]) > 10 or abs(cy - p[1]) > 6 for p in picks):
            picks.append((cx, cy))
        if len(picks) >= rng.randint(5, 7):
            break
    n = 0
    for cx, cy in picks:
        for dx, dy in shape:
            x, y = cx + dx, cy + dy
            A[y, x] = dark
            st.append((x, y, dark, 0))
        n += 1
    trace.append("atmos: %d bats" % n)


def sky_rays(A, I, cv, ctx, scene, trace, rng):
    """rule (night pixel2, sunrays): a low sun throws a fan of pale rays up and out across the sky (crepuscular rays) -
    5-7 thin flat wedges from the sun, alternating with plain sky, fading in two steps, sky pixels only"""
    H, W = I.shape
    sx, sy = ctx.sun
    xi, yi = int(min(W - 1, max(0, sx))), int(min(H - 1, max(0, sy)))
    c0 = A[yi, xi]
    if I[yi, xi] != 0 or not (c0[0] > 225 and c0[1] > 170 and c0[0] - c0[2] > 30):   # the warm sun disc itself
        return   # (critic3) only from a visible sun disc - rays from a sun hidden behind a hill came from nowhere
    col = np.array((255, 226, 170.) if not scene.get("_dawn") else (255, 238, 210.))
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    ang = np.degrees(np.arctan2(yy - sy, xx - sx))   # -90 = straight up
    dist = np.hypot(yy - sy, xx - sx)
    sky = getattr(cv, "sky_mask", None)
    bg = (I == 0) & (yy < sy - H * .02)
    if sky is not None:
        bg &= sky
    n = rng.choice([5, 7])
    tot = np.zeros((H, W))
    step = rng.uniform(17, 21)
    for k in range(n):
        a0 = -90 + (k - (n - 1) / 2) * step   # a symmetric fan about the vertical
        wdt = 2.2 if k == (n - 1) // 2 else rng.uniform(1.4, 2.4)
        m = (np.abs(ang - a0) < wdt) & bg & (dist > H * .08) & (dist < H * rng.uniform(.5, .75))
        tot = np.maximum(tot, np.where(m, np.where(dist < H * .3, .08, .045), 0))
    A[:] = A * (1 - tot[..., None]) + col * tot[..., None]
    trace.append("atmos: %d sunset rays across the sky" % n)


def snow_cover(A, I, cv, ctx, scene, trace):
    """rule (snowstreet): a snowy street / park / farm: the ground is snow-covered (two darker wheel tracks on a
    street), and the backdrop's roofs (first non-sky pixel of each column above the horizon) carry a snow line"""
    from .scenes import sky_at
    H, W = I.shape
    y0 = int(ctx.y0)
    u = H / 128.0
    night = scene["time"] == "night"
    hi = np.array((132, 146, 188) if night else (232, 240, 255), float)
    lo = np.array((108, 120, 164) if night else (200, 212, 236), float)
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    g = (I == 0) & (yy > y0 + 1)
    t = (yy - y0) / max(1.0, H - y0)
    col = hi[None, None] * (1 - t[..., None] * .4) + lo[None, None] * (t[..., None] * .4)
    if scene["place"] in PAVED:
        # wheel tracks converging to the vanishing point
        for off in (-.2, -.1, .1, .2):
            cx = W / 2 + off * W * (t + .05) * 2
            tr = g & (np.abs(xx - cx) < (.4 + 1.2 * t) * u) & (t > .15)
            col[tr] = lo * .96
    keep = A.copy()
    A[g] = keep[g] * .12 + col[g] * .88
    # roofs: snow on the first non-sky pixel of each column of the backdrop
    n = 0
    for x in range(W):
        for y in range(int(y0 * .2), y0):
            if I[y, x]:
                break
            ref = sky_at(scene, y, ctx.y0)
            p = A[y, x]
            if abs(p[0] - ref[0]) + abs(p[1] - ref[1]) + abs(p[2] - ref[2]) > 70 and p.sum() < 600:
                for dy in range(int(max(1, u))):
                    if y + dy < H and I[y + dy, x] == 0:
                        A[y + dy, x] = hi
                n += 1
                break
    trace.append("atmos: snow-covered ground%s, %d roof columns capped" % (" with wheel tracks" if scene["place"] in PAVED else "", n))


GLOW_WORDS = {"glowing", "glow", "glows", "luminous", "bioluminescent", "radiant", "shining", "glittering", "incandescent",
              "phosphorescent", "neon", "lit", "lighted", "illuminated", "fluorescent", "gleaming"}


SHINY_SURFACES = {"armor", "armour", "sword", "swords", "shield", "helmet", "boots", "shoes", "coin", "coins", "car", "cars",
                  "metal", "steel", "silver", "gold", "brass", "copper", "chrome", "pots", "pot", "kettle", "trophy",
                  "medal", "crown", "knife", "blade", "blades", "spoon", "mirror", "floor", "floors"}


def _glow_targets(scene):
    """words named right after a glow adjective ("glowing crystals", "a luminous jellyfish")"""
    w = re.findall(r"[a-z]+", (scene.get("text") or "").lower())
    out = set()
    for i, t in enumerate(w):
        if t in GLOW_WORDS:
            from . import formlight as _fl
            if _fl.on("fl_shiny") and t in ("shining", "gleaming", "glittering", "polished") and i + 1 < len(w) \
                    and w[i + 1] in SHINY_SURFACES:
                continue   # wave 13 (form): "a knight in shining armor" is shiny metal, not a light source
            if _fl.on("fl_shiny") and i > 0 and w[i - 1] in ("in", "with", "wearing"):
                pre = []   # "in glowing X": the glow belongs to X, not to whoever wears it
            else:
                pre = w[max(0, i - 2):i]
            # the noun before ("a crystal ball glowing on a table") as well as after ("glowing crystals")
            for n in pre:
                if n not in ("a", "an", "the", "is", "are", "and"):
                    out |= {n, n[:-1] if n.endswith("s") else n}
            for n in w[i + 1:i + 4]:
                if n in ("a", "an", "the", "and", "with", "of", "in", "on"):
                    break
                out.add(n)
                out.add(n[:-1] if n.endswith("s") else n)
                out.add(n[:-2] if n.endswith("es") else n)
    return out


def glowing(A, I, cv, ctx, scene, trace, indoor):
    """rule (night pixel2, glowing): a thing named "glowing / luminous / bioluminescent ..." is a light source: its own
    colours lift toward a bright saturated version of its average colour, and it throws two flat rings of that colour
    on the ground, walls and nearby things - strongest where it is dark (night, caves, under water, rooms at night)"""
    tg = _glow_targets(scene)
    if not tg:
        return
    insts = getattr(cv, "id_inst", None) or {}
    H, W = I.shape
    u = H / 128.0
    dark = scene["time"] == "night" or scene["place"] in ("cave", "underwater", "space")
    gain = 1.0 if dark else (.6 if indoor else .4)
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    n = 0
    hit = [k for k, it in insts.items() if ({str(getattr(it, "concept", "")), str(getattr(it, "word", "") or "")}
                                            | {str(getattr(it, "concept", "")).split()[-1] if getattr(it, "concept", "") else ""}) & tg]
    if hit and scene["place"] == "cave":
        A[I == 0] *= .55   # a cave lit by glowing things is dim everywhere else
    for k, it in insts.items():
        names = {str(getattr(it, "concept", "")), str(getattr(it, "word", "") or "")}
        names |= {x.split()[-1] for x in names if x}
        if not names & tg:
            continue
        m = I == k
        bb = _bbox(m)
        if bb is None:
            continue
        from . import formlight as _fl
        cv.glow_ids = getattr(cv, "glow_ids", set()) | {int(k)}   # wave 13 (form): emissive, the light pass skips it
        lamp = _fl.on("fl_glow") and str(getattr(it, "concept", "")) in (FIRES | _fl.LIGHTS)
        if lamp:
            # wave 13 (form, glow shape): a lamp post / lantern glows at its bulb, not along its whole pole - the
            # light centre is the bright head, the halo is sized by the head, and the post keeps its own colours
            # (a glowing street lamp was a huge pale disc over the post and the street, 4/4 seeds)
            lum = A[..., 0] * .3 + A[..., 1] * .59 + A[..., 2] * .11
            bright = m & (lum >= np.percentile(lum[m], 85))
            ys_, xs_ = np.nonzero(bright)
            c = A[bright].mean(0)
            c = c - c.min() * .5
            c = np.clip(c * (250.0 / max(1.0, c.max())), 0, 255)
            A[bright] = A[bright] * .5 + np.array([255, 250, 225.]) * .5
            cy, cx = ys_.mean(), xs_.mean()
            ext = max(ys_.max() - ys_.min(), xs_.max() - xs_.min(), 2)
            R = min(H * .2, max(7 * u, 3.0 * ext))
            d = np.hypot((xx - cx) / R, (yy - cy) / R)
            g = np.where(d < .35, .3, np.where(d < .65, .15, np.where(d < 1.0, .06, 0.0))) * gain
        else:
            c = A[m].mean(0)
            c = c - c.min() * .5
            c = np.clip(c * (250.0 / max(1.0, c.max())), 0, 255)   # bright, saturated version of its colour
            A[m] = A[m] * .5 + c * .5
            core = m & (A.sum(-1) > np.percentile(A[m].sum(-1), 70))
            A[core] = A[core] * .5 + np.array([255, 255, 245.]) * .5
            cy, cx = (bb[0] + bb[1]) / 2, (bb[2] + bb[3]) / 2
            h = bb[1] - bb[0] + 1
            R = min(H * .3, max(10 * u, 1.3 * h))   # a tight halo (2x height read as a spotlight disc)
            d = np.hypot((xx - cx) / R, (yy - cy) / R)
            if _fl.on("fl_glow"):   # three soft steps instead of two strong ones (the jellyfish "sticker" halo)
                g = np.where(d < .45, .3, np.where(d < .75, .15, np.where(d < 1.0, .06, 0.0))) * gain
            else:
                g = np.where(d < .6, .42, np.where(d < 1.0, .2, 0.0)) * gain
        g[m] = 0
        A[:] = A * (1 - g[..., None]) + c * g[..., None]
        n += 1
    if n:
        trace.append("atmos: %d glowing things light their surroundings" % n)


ROUGH = {"storm", "stormy", "tempest", "rough", "choppy", "gale", "hurricane", "typhoon", "squall", "thunderstorm",
         "waves", "wave", "surf", "crashing"}


def rough_sea(scene):
    """a storm or rough water named over open water"""
    if scene.get("_after_rain"):
        return False   # after the storm the sea calms
    return scene["place"] in ("water", "sea", "ocean", "beach") and (bool(toks(scene) & ROUGH) or stormy(scene))


def ice_over(A, I, cv, ctx, scene, trace, wr, rng):
    """rule (night pixel2, frozen): frozen water is ice - pale blue-white, lighter far away, with long pale skate
    scratches, a few dark zigzag cracks, snow drifted along the shore; the far shore's greens turn snowy"""
    H, W = I.shape
    ya, yb = int(wr[0]), int(min(H, wr[1]))
    y0 = ctx.y0
    u = H / 128.0
    night = scene["time"] == "night"
    far, near = (np.array((214, 230, 242.)), np.array((168, 198, 222.))) if not night else (np.array((96, 112, 150.)), np.array((62, 78, 118.)))
    mid = far * .5 + near * .5
    for y in range(ya, yb):
        t = (y - ya) / max(1.0, yb - ya)
        row = I[y] == 0
        xs = np.arange(W)
        wav = (np.sin(xs / W * 7 + 1.3) * 2 + np.sin(xs / W * 17) * 1) * u
        tt = t + wav / max(1.0, yb - ya)
        band = np.where(tt < .22, 0, np.where(tt < .55, 1, 2))   # three flat ice tones with wavy edges
        cols = np.stack([far, mid, near])[band]
        A[y, row] = cols[row]
    # a snow drift along the far shore line
    for x in range(W):
        for dy in range(int((1.2 + .8 * math.sin(x / W * 11)) * u)):
            y = ya + dy
            if y < yb and I[y, x] == 0:
                A[y, x] = (240, 244, 252) if not night else (130, 140, 178)
    # skate scratches: long shallow arcs, lighter
    lt = far * .3 + 255 * .7 if not night else far * 1.35
    for _ in range(rng.randint(10, 16)):
        cy = rng.uniform(ya + (yb - ya) * .15, yb - 2)
        cx, ln = rng.uniform(0, W), rng.uniform(.15, .45) * W * (.5 + (cy - ya) / max(1.0, yb - ya))
        cur = rng.uniform(-.02, .02)
        for j in range(int(ln)):
            x = int(cx - ln / 2 + j)
            y = int(cy + cur * (j - ln / 2) ** 2 / max(1.0, ln) * 6)
            if 0 <= x < W and ya <= y < yb and I[y, x] == 0:
                A[y, x] = lt
    # cracks
    dk = near * .62
    for _ in range(rng.randint(2, 4)):
        x, y = rng.uniform(0, W), rng.uniform(ya + (yb - ya) * .4, yb)
        for j in range(int(rng.uniform(8, 20) * u)):
            x += rng.choice([-1, 1]) * rng.uniform(.5, 1.5)
            y += rng.uniform(-.4, .4)
            xi, yi = int(x), int(y)
            if 0 <= xi < W and ya <= yi < yb and I[yi, xi] == 0:
                A[yi, xi] = dk
    # the far shore turns snowy: greens above the waterline become snow
    sh = (I == 0) & (np.arange(H)[:, None] < ya) & (np.arange(H)[:, None] > y0 - H * .12)
    g = sh & (A[..., 1] > A[..., 0] + 6) & (A[..., 1] > A[..., 2] - 30) & (A @ np.array([.3, .59, .11]) > 105)   # hills, not the dark treeline
    A[g] = A[g] * .3 + (np.array((232, 238, 248.)) if not night else np.array((120, 132, 170.))) * .7
    trace.append("atmos: frozen water - ice, skate marks, cracks, snowy shore")


def storm_sea(A, I, cv, ctx, scene, trace, wr, rng):
    """rule (night pixel2, stormsea): a storm at sea is heavy swell, not a mirror: rows of waves in perspective (small
    and dense at the horizon, big near the viewer) in four flat tones - trough, face, lit crest, broken white foam
    caps - and a ring of foam where a hull or body meets the water"""
    from .shading import fbm
    H, W = I.shape
    ya, yb = int(wr[0]), int(min(H, wr[1]))
    night = scene["time"] == "night"
    if night:
        tones = [(18, 28, 44), (30, 44, 64), (52, 70, 92), (150, 166, 186)]
    elif scene["time"] == "sunset":
        tones = [(44, 40, 64), (70, 62, 88), (110, 96, 120), (232, 214, 210)]
    else:
        tones = [(34, 56, 70), (52, 82, 96), (86, 118, 128), (226, 234, 236)]
    tones = [np.array(c, float) for c in tones]
    for y in range(ya, yb):
        t = (y - ctx.y0) / max(1.0, H - ctx.y0)
        z = 1.0 / (t + .04)
        for x in range(W):
            if I[y, x] != 0:
                continue
            X = (x - W / 2) / W * z
            # long swells crossing at a slight angle + a broken chop on top
            ph = math.sin(z * 9.0 + X * 2.0 + 1.4 * math.sin(X * 1.7 + z * .8)) + .35 * (fbm(X * 3.5, z * 3.0, 21) - .5) * 2
            if ph > .98:
                c = tones[3] if fbm(X * 6, z * 3, 23) > .4 else tones[2]
            elif ph > .7:
                c = tones[2]
            elif ph > -.2:
                c = tones[1]
            else:
                c = tones[0]
            A[y, x] = c
    # foam where things sit in the water
    insts = getattr(cv, "id_inst", None) or {}
    n = 0
    u = H / 128.0
    for k in insts:
        m = I == k
        cols = np.where(m.any(0))[0]
        if not len(cols):
            continue
        for x in cols:
            yb_ = np.where(m[:, x])[0].max()
            if not (ya <= yb_ < yb):
                continue
            for dy in range(1, int(1.5 * u) + 2):
                yy = yb_ + dy
                if yy < H and I[yy, x] == 0 and (x + dy) % 4:
                    A[yy, x] = tones[3]
                    n += 1
    trace.append("atmos: storm sea - perspective swell in 4 tones, %d foam px at the hulls" % n)


def night_snow(A, I, cv, ctx, scene, trace, rng):
    """rule (night pixel2, nightsnow): a snowfield under the moon is not one flat blue plane - long drift swells
    cross it in perspective (a pale moonlit crest line, a two-step blue shadow on the lee side) and a few frost glints
    catch the moonlight, denser near the viewer"""
    H, W = I.shape
    y0 = ctx.y0
    u = H / 128.0
    g = (I == 0)
    g[:int(y0) + 2] = False
    if g.sum() < W * 4:
        return
    base = np.median(A[g], axis=0)
    hi = np.clip(base * 1.12 + np.array([10, 12, 18.]), 0, 255)
    sh1 = base * .86 + np.array([0, 0, 8.])
    sh2 = base * .74 + np.array([0, 0, 12.])
    n = 0
    for k in range(rng.randint(3, 5)):
        t = (k + rng.uniform(.3, .8)) / 5.0
        yc = y0 + (H - y0) * t ** 1.4
        amp = (.6 + 2.5 * t) * u
        ph, fr = rng.uniform(0, 6.3), rng.uniform(.6, 1.4)
        depth = (1.2 + 4 * t) * u
        L = rng.uniform(.35, .75) * W
        cx = rng.uniform(.15, .85) * W
        for x in range(max(0, int(cx - L / 2)), min(W, int(cx + L / 2))):
            e = max(0.0, 1 - (2 * (x - cx) / L) ** 2) ** .5   # a drift tapers to nothing at both ends
            yy = yc + amp * math.sin(x / W * fr * 6.28 + ph) - e * depth * .3
            y_ = int(yy)
            if 0 <= y_ < H and g[y_, x] and e > .25:
                A[y_, x] = hi
            for dy in range(1, int(depth * e) + 1):
                y2 = y_ + dy
                if y2 >= H or not g[y2, x]:
                    break
                A[y2, x] = sh2 if dy < depth * e * .45 else sh1
        n += 1
    ys, xs = np.nonzero(g)
    if len(ys):
        idx = np.array([i for i in range(len(ys)) if rng.random() < .004 * (.3 + (ys[i] - y0) / max(1.0, H - y0))], int)
        if len(idx):
            A[ys[idx], xs[idx]] = (236, 242, 255)
            st = getattr(cv, "text_stamps", None)
            if st is None:
                st = cv.text_stamps = []
            for y_, x_ in zip(ys[idx].tolist(), xs[idx].tolist()):
                st.append((x_, y_, (236, 242, 255), 0))   # glints survive the orphan cleanup
    trace.append("atmos: night snowfield - %d moonlit drift swells + frost glints" % n)


def thaw_patches(A, I, cv, ctx, scene, trace):
    """rule (night pixel2, thaw): in a thaw the snow ground opens into flat patches of new grass (and a few bare
    earth spots), shaped by a coarse noise field squashed by perspective; a 1 px wet grey-blue rim on the snow side"""
    from .shading import fbm
    H, W = I.shape
    y0 = ctx.y0
    grass = np.array((118, 158, 84.))
    grass2 = np.array((96, 136, 70.))
    earth = np.array((128, 104, 80.))
    rim = np.array((150, 140, 124.))   # wet, muddy edge of the melting snow
    yy0 = int(y0) + 2
    if yy0 >= H:
        return
    M = np.zeros((H, W))
    for y in range(yy0, H):
        t = (y - y0) / max(1.0, H - y0)
        z = 1.0 / (t + .06)   # ground-plane depth: patches are round on the ground, squashed by perspective
        for x in range(W):
            M[y, x] = fbm((x - W / 2) / W * z * 3.2 + 11, z * 1.1, 5)
    open_ = (M > .58) & (I == 0)
    open_[:yy0] = False
    edge = np.zeros_like(open_)
    edge[1:] |= open_[:-1] & ~open_[1:]
    edge[:-1] |= open_[1:] & ~open_[:-1]
    edge[:, 1:] |= open_[:, :-1] & ~open_[:, 1:]
    edge[:, :-1] |= open_[:, 1:] & ~open_[:, :-1]
    edge &= (I == 0) & ~open_
    edge[:yy0] = False
    A[edge] = A[edge] * .3 + rim * .7
    hi = M > .66
    A[open_ & ~hi] = grass
    A[open_ & hi] = np.where(((np.arange(W)[None, :] // 3 + np.arange(H)[:, None]) % 7 == 0)[..., None], earth, grass2)[open_ & hi]
    trace.append("atmos: thaw - grass patches open in the snow")


PAVED = {"street", "alley", "rooftop", "station", "airport", "stadium", "court"}


def wet_reflect(A, I, cv, ctx, scene, trace):
    """rule (wetrefl): rain on pavement - the street mirrors what stands above the horizon line (facades, lit
    windows), broken by ripple rows and fading toward the viewer; bright lights (lit windows, lamps) stretch into long
    vertical streaks, the classic rainy-night look"""
    H, W = I.shape
    y0 = int(ctx.y0)
    src = A.copy()
    lum = src @ np.array([.3, .59, .11])
    span = max(1, H - y0)
    night = scene["time"] in ("night", "sunset")
    # columns under a strong light: several bright warm pixels in the band just above the horizon
    band = src[max(0, y0 - int(H * .25)):y0]
    lb = lum[max(0, y0 - int(H * .25)):y0]
    nb = ((lb > 170) & (band[..., 0] > band[..., 2])).sum(0)
    strong = nb >= max(3, np.percentile(nb, 80)) if night else np.zeros(W, bool)
    strong &= (np.arange(W) % 3) != 1   # rule: streaks are thin and separate, not a solid sheet
    warm = np.array([255, 196, 110.])
    for yd in range(y0 + 1, H):
        d = yd - y0
        if d % 3 == 2:
            continue
        t = d / span
        row = I[yd] == 0
        a = .32 * (1 - t / .55) if t < .55 else 0.0
        ys = y0 - d
        if ys >= 0 and a > .03:
            A[yd, row] = A[yd, row] * (1 - a) + src[ys, row] * .85 * a
        hit = strong & row
        if hit.any() and t < .7:
            b = .4 * (1 - t / .7)
            A[yd, hit] = A[yd, hit] * (1 - b) + warm * b
    trace.append("atmos: wet pavement mirrors the street%s" % (" + light streaks" if night else ""))


def dawn_mist(A, I, cv, ctx, scene, trace, rng):
    """rule (dawn): a dawn landscape has a low pale mist - one flat layer lying on the far ground with a wavy top and
    two long wisps; things standing in the near half stay clear"""
    H, W = I.shape
    y0 = ctx.y0
    u = H / 128.0
    fc = np.array((246, 226, 214.))
    top = np.array([y0 - 1.5 * u + math.sin(x / W * 8 + 1) * u for x in range(W)])
    bot = y0 + (H - y0) * .14 + np.array([math.sin(x / W * 5 + 2) * 2 * u for x in range(W)])
    yy = np.arange(H)[:, None].astype(float)
    band = (yy > top[None]) & (yy < bot[None])
    insts = getattr(cv, "id_inst", None) or {}
    m = band & (I == 0)
    near = getattr(ctx, "near_bg", None)
    if near is not None:
        m &= ~near
    A[m] = A[m] * .8 + fc * .2   # (objects stay clear: a 25% veil greyed a red barn - critic)
    for _ in range(2):
        cy = y0 + rng.uniform(.05, .3) * (H - y0)
        cx, ln, th = rng.uniform(.2, .8) * W, rng.uniform(.4, .7) * W, rng.uniform(1.0, 1.8) * u
        for y in range(max(0, int(cy - th)), min(H, int(cy + th) + 1)):
            w = ln / 2 * math.sqrt(max(0.0, 1 - ((y - cy) / th) ** 2))
            x0, x1 = max(0, int(cx - w)), min(W, int(cx + w))
            ok = I[y, x0:x1] == 0
            A[y, x0:x1][ok] = A[y, x0:x1][ok] * .8 + fc * .2
    trace.append("atmos: dawn mist on the far ground")


def spring_petals(A, I, cv, ctx, scene, trace, rng):
    """rule (petals): spring (or cherry / apple blossom) = a few blossom petals drifting through the air - 2 px pink
    or white flecks, more near blossoming trees, over the background only"""
    H, W = I.shape
    keep = getattr(cv, "tex_keep", None)
    if keep is None:
        keep = cv.tex_keep = set()
    idc = getattr(cv, "id_concept", None) or {}
    trees = [k for k, c in idc.items() if c in ("tree", "cherry tree", "apple tree")]
    cent = []
    for k in trees:
        bb = _bbox(I == k)
        if bb is not None:
            cent.append(((bb[2] + bb[3]) / 2, (bb[0] + bb[1]) / 2, (bb[3] - bb[2]) / 2 + 6))
    cols = [np.array(c, float) for c in ((250, 186, 206), (255, 232, 240), (240, 150, 182))]
    n = int(W * H / (500 if cent else 900))
    for i in range(n):
        if cent and i % 3:
            cx, cy, r = cent[rng.randrange(len(cent))]
            x, y = int(rng.gauss(cx + r * .4, r)), int(rng.gauss(cy + r * .3, r * .8))
        else:
            x, y = int(rng.uniform(0, W)), int(rng.uniform(0, H * .9))
        c = cols[rng.randrange(3)]
        for dx, dy in ((0, 0), (1, 0) if rng.random() < .5 else (0, 1)):
            xx, yy = x + dx, y + dy
            if 0 <= xx < W and 0 <= yy < H and I[yy, xx] == 0:
                A[yy, xx] = c
                keep.add((yy, xx))
    trace.append("atmos: spring petals drifting")


def autumn_tint(A, I, cv, ctx, scene, trace, rng):
    """rule (autumnbg): in autumn every green of the backdrop turns: foliage above the horizon into patches of
    orange / gold / red (picked by a coarse noise field, so a treeline reads as many turned trees), grass below it
    into dry gold-olive; brightness is kept so the drawn shading survives. Plus fallen leaf flecks on the ground."""
    from .shading import fbm
    H, W = I.shape
    y0 = ctx.y0
    r, g, b = A[..., 0], A[..., 1], A[..., 2]
    mx, mn = A.max(-1), A.min(-1)
    green = (I == 0) & (g >= r) & (g > b + 8) & ((mx - mn) > 18)
    if not green.any():
        if on("autumnleaves"):
            # rule (night pixel2, autumnleaves): a street / plaza in autumn has no foliage to turn - it still gets
            # fallen leaves on the pavement and a few in the air ("a bicycle leaning on a fence in autumn")
            from .scenes import leaf_litter
            cv.px = A.tolist()
            leaf_litter(cv, ctx, rng)
            A[:] = np.asarray(cv.px, float)
            air_leaves(A, I, cv, ctx, rng)
            trace.append("atmos: autumn leaves on a place without foliage")
        return
    lum = A @ np.array([.3, .59, .11])
    ys, xs = np.nonzero(green)
    pal = np.array([(226, 120, 40), (238, 176, 52), (196, 64, 38), (206, 146, 60)], float)
    N = np.array([[fbm(x * .09 * 128 / W, y * .09 * 128 / H, 131) for x in range(0, W, 4)] for y in range(0, H, 4)])
    pick = np.clip((N[ys // 4, xs // 4] - .3) / .4 * 3.99, 0, 3.99).astype(int)
    above = ys < y0 + 1
    tgt = np.where(above[:, None], pal[pick], np.array([176, 152, 78.]))
    # keep the pixel's own brightness: scale the target colour to the pixel's luminance (+ a little lift)
    tl = tgt @ np.array([.3, .59, .11])
    k = (lum[ys, xs] * 1.08 + 6) / np.maximum(tl, 1)
    A[ys, xs] = np.clip(tgt * k[:, None], 0, 255)
    from .scenes import leaf_litter
    cv.px = A.tolist()
    leaf_litter(cv, ctx, rng)
    A[:] = np.asarray(cv.px, float)
    trace.append("atmos: autumn turns the backdrop's greens")


def erupt(A, I, cv, ctx, scene, trace, rng):
    """rule (night pixel2, erupt): an erupting volcano throws a fountain of lava bombs from its crater (yellow core,
    orange, red), under a wide ash plume lit orange from below, with a red glow over the sky and ground around it"""
    insts = getattr(cv, "id_inst", None) or {}
    H, W = I.shape
    u = H / 128.0
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    hit = None
    for k, it in insts.items():
        if "volcano" in str(getattr(it, "concept", "")) + " " + str(getattr(it, "word", "") or ""):
            bb = _bbox(I == k)
            if bb is not None:
                hit = bb
                break
    if hit is None:
        if scene["place"] != "volcanic":
            return
        hit = (int(ctx.y0 * .55), int(ctx.y0), int(W * .35), int(W * .65))
    y_a, y_b, x_a, x_b = hit
    cx, cy = (x_a + x_b) / 2, y_a
    oh = y_b - y_a + 1
    # the crater = the highest lava-coloured pixels of the volcano (its sprite has its own smoke puff on top)
    sub = A[y_a:y_b + 1, x_a:x_b + 1]
    lava = (sub[..., 0] > 200) & (sub[..., 1] > 110) & (sub[..., 2] < 110)
    ly, lx = np.nonzero(lava)
    if len(ly):
        top = ly.min()
        sel = ly <= top + 2
        cy, cx = y_a + top, x_a + lx[sel].mean()
        oh = y_b - cy + 1
    night = scene["time"] == "night"
    # red glow
    R = max(24 * u, oh * .9)
    d = np.hypot((xx - cx) / R, (yy - cy) / (R * .8))
    g = np.where(d < .5, .22, np.where(d < 1.0, .1, 0.0)) * (1.0 if night else .45)
    if not night:
        g[(I == 0) & (yy < ctx.y0)] = 0   # by day the sky doesn't take the glow (it read as a pale disc)
    A[:] = A * (1 - g[..., None]) + np.array([235, 80, 40.]) * g[..., None]
    # lava fountain: bombs on ballistic arcs
    st = getattr(cv, "text_stamps", None)
    if st is None:
        st = cv.text_stamps = []
    for _ in range(int(60 * max(1.0, oh / (40 * u)))):
        vx, vy = rng.uniform(-1, 1), rng.uniform(.8, 1.8)
        tt = rng.uniform(.05, 1.1)
        x = int(cx + vx * tt * oh * .55)
        y = int(cy - (vy * tt - .8 * tt * tt) * oh * .7)
        if 0 <= x < W - 1 and 0 <= y < H - 1:
            c = (255, 236, 130) if tt < .3 else (255, 150, 50) if tt < .7 else (220, 70, 40)
            for dx, dy in ((0, 0), (1, 0), (0, 1), (1, 1)):
                A[y + dy, x + dx] = c
                st.append((x + dx, y + dy, c, None))   # bombs fly in front of the plume too
    # crater glow
    cr = (np.hypot((xx - cx) / (oh * .07 + 2), (yy - cy) / (1.2 * u + 1)) < 1)
    A[cr] = (255, 220, 110)
    trace.append("atmos: volcano erupting - lava fountain, lit ash plume, red glow")


def golden_snow(A, I, cv, ctx, scene, trace):
    """rule (night pixel2, dawnsnow): snow at sunrise / sunset is still snow - pink-white where the low sun lights it,
    cool lavender in its shadows - not the orange sand the warm light made of it (it read as a desert)"""
    H, W = I.shape
    y1 = int(ctx.y0) + 1
    g = I == 0
    g[:y1] = False
    near = getattr(ctx, "near_bg", None)
    if near is not None:
        g &= ~near   # framing pines stay pines
    # only snow-coloured ground (light, low saturation before the warm light) - not trunks, rocks or water
    mx, mn = A.max(-1), A.min(-1)
    g &= (A.sum(-1) > 420)
    if g.sum() < W * 4:
        return
    lum = A[g] @ np.array([.3, .59, .11])
    med = np.median(lum)
    t = np.clip((lum - med) / 60.0 + .8, 0, 1)[:, None]   # mostly lit; only real shadows go lavender (no big swooshes)
    lit = np.array([252, 232, 230.]) if not _dawn_s(scene) else np.array([250, 236, 236.])
    shade = np.array([186, 178, 214.])
    A[g] = shade * (1 - t) + lit * t
    trace.append("atmos: sunset / sunrise snow - pink light, lavender shade")


def _dawn_s(scene):
    from .scenes import _dawn
    return _dawn(scene)


def burning(A, I, cv, ctx, scene, trace, rng):
    """rule (night pixel2, burning): a burning thing has flame tongues rising from its top edge (red-orange outside,
    orange, a yellow core), a charred darker top, a column of dark smoke drifting off, embers, and an orange light
    on its surroundings"""
    from .shading import fbm
    tg = scene.get("_burning") or set()
    insts = getattr(cv, "id_inst", None) or {}
    H, W = I.shape
    u = H / 128.0
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    n = 0
    for k, it in insts.items():
        names = {str(getattr(it, "concept", "")), str(getattr(it, "word", "") or "")}
        names |= {x.split()[-1] for x in names if x}
        if not names & tg:
            continue
        m = I == k
        bb = _bbox(m)
        if bb is None:
            continue
        y_a, y_b, x_a, x_b = bb
        oh = y_b - y_a + 1
        # warm light on everything around first
        cx, cy = (x_a + x_b) / 2, y_a + oh * .3
        R = max(16 * u, oh * 1.0)
        d = np.hypot((xx - cx) / R, (yy - cy) / R)
        g = np.where(d < .55, .2, np.where(d < 1.0, .09, 0.0))
        g[(I == 0) & (yy < getattr(cv, "sky_y0", 0))] *= (.5 if scene["time"] != "day" else 0.0)   # the sky catches less (none by day)
        A[:] = A * (1 - g[..., None]) + np.array([255, 130, 50.]) * g[..., None]
        # charred top quarter
        top = np.full(W, -1)
        for x in range(x_a, x_b + 1):
            ys = np.nonzero(m[:, x])[0]
            if len(ys):
                top[x] = ys.min()
        ch = m & (yy < y_a + oh * .35)
        A[ch] = A[ch] * .62 + np.array([40, 24, 20.]) * .38
        # flames: per column height from a noise field, tongues taper upward
        fh = oh * .45
        cols = [(226, 76, 36), (250, 150, 44), (255, 226, 110)]
        for x in range(x_a, x_b + 1):
            if top[x] < 0:
                continue
            nz = fbm(x * .22 * 128 / W, 3.3, 41)
            tongue = (.5 + .5 * math.cos(x * .42 / u + nz * 3)) ** 2   # broad separate tongues, not one hard band
            h = max(fh * max(0.0, .5 * nz + .6 * tongue - .3) * 1.9, fh * .2 * (nz + .3))   # tongues over a low fire
            for j in range(int(h)):
                y = top[x] + int(oh * .06) - j
                if not (0 <= y < H):
                    continue
                f = j / max(1.0, h)
                c = cols[2] if f < .3 and h > 3 * u else cols[1] if f < .65 else cols[0]
                A[y, x] = c
        # smoke: dark puffs drifting up and sideways from the flames
        drift = 1 if rng.random() < .5 else -1
        smoke = np.zeros((H, W))
        for i in range(24):
            t = i / 24
            px = cx + drift * (t ** 1.5) * W * .3 + math.sin(t * 9) * 2 * u
            py = y_a - fh * .5 - t * H * .5
            r = (3 + 7 * t) * u * max(1.0, oh / (40 * u)) ** .5
            sm = np.hypot(xx - px, (yy - py) * 1.15) < r
            smoke[sm] = np.maximum(smoke[sm], .62 - .35 * t)
        smoke[I != 0] = 0
        smc = np.array([64, 60, 62.]) if scene["time"] == "day" else np.array([96, 66, 58.])   # lit by the fire at night
        A[:] = A * (1 - smoke[..., None]) + smc * smoke[..., None]
        # embers
        for _ in range(int(12 * oh / (30 * u))):
            ex, ey = int(rng.uniform(x_a, x_b)), int(y_a - rng.uniform(0, fh * 1.6))
            if 0 <= ex < W and 0 <= ey < H and I[ey, ex] == 0:
                A[ey, ex] = (255, 190, 80)
        n += 1
    if n:
        trace.append("atmos: %d burning things (flames, smoke, embers)" % n)


def fireflies(A, I, cv, ctx, scene, trace, rng):
    """rule (night pixel2, fireflies): fireflies are many tiny lights - a 1 px pale yellow core with a dim green-gold
    glow round it, drifting in loose swarms low over the ground and among things (stamped so the palette snap and the
    orphan cleanup keep the cores)"""
    H, W = I.shape
    y0 = ctx.y0
    u = H / 128.0
    st = getattr(cv, "text_stamps", None)
    if st is None:
        st = cv.text_stamps = []
    n = 0
    alone = not (getattr(cv, "id_inst", None) or {})   # the fireflies are the whole subject: many more of them
    for _ in range(rng.randint(7, 9) if alone else rng.randint(3, 5)):
        cx, cy = rng.uniform(.1, .9) * W, rng.uniform(y0 - (H - y0) * .5, y0 + (H - y0) * .6)
        for _ in range(rng.randint(8, 16)):
            x, y = int(rng.gauss(cx, W * .1)), int(rng.gauss(cy, H * .07))
            if not (1 <= x < W - 1 and 1 <= y < H - 1):
                continue
            near = (y - y0) / max(1.0, H - y0) > .45
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                A[y + dy, x + dx] = A[y + dy, x + dx] * .3 + np.array([190, 220, 80.]) * .7
            if near and u > 1.2:
                for dx, dy in ((1, 1), (-1, -1), (1, -1), (-1, 1)):
                    A[y + dy, x + dx] = A[y + dy, x + dx] * .7 + np.array([150, 180, 60.]) * .3
            A[y, x] = (255, 250, 180)
            st.append((x, y, (255, 250, 180), I[y, x] if I[y, x] else 0))
            n += 1
    trace.append("atmos: %d fireflies" % n)


def air_leaves(A, I, cv, ctx, rng):
    """a few leaves drifting down: 2 px flecks in fall colours over the background, tumbling at random angles"""
    from .scenes import AUTUMN
    H, W = I.shape
    u = H / 128.0
    keep = getattr(cv, "tex_keep", None)
    if keep is None:
        keep = cv.tex_keep = set()
    for _ in range(int(14 * W / 128)):
        x, y = int(rng.uniform(0, W)), int(rng.uniform(H * .08, H * .9))
        c = rng.choice(AUTUMN)
        pts = [(0, 0), (1, 0)] if rng.random() < .5 else [(0, 0), (1, 1)]
        if u > 1.4:
            pts += [(0, 1)]
        for dx, dy in pts:
            xx, yy = x + dx, y + dy
            if 0 <= xx < W and 0 <= yy < H and I[yy, xx] == 0:
                A[yy, xx] = c
                keep.add((yy, xx))


# ------------------------------------------------------------------------------------------------------------------
def pre(cv, ctx, scene, rng, trace):
    """light passes (before falling weather): window glow, moonlight, cast shadows, reflections, snow caps.
    Returns a state dict for post()."""
    st = {"hits": []}
    if getattr(cv, "ss", 2) != 1 or not on("atmos"):
        return None
    from .retro import key as _retro_key
    cv.retro = _retro_key(scene)
    from .scenes import INDOOR
    indoor = scene["place"] in INDOOR
    if not indoor and scene["place"] not in ("space", "underwater"):
        cv.sky_y0 = ctx.y0   # read by sky_dither at the end of pixelart.finish
    A = np.asarray(cv.px, float)
    I = np.asarray(cv.ids, np.int64)
    if not indoor and scene["place"] not in ("space", "underwater", "cave") and on("skyramp") and on("skydither"):
        sky_mask(A, I, cv, ctx, scene)
    night = scene["time"] == "night"
    m = scene.get("mood") or {}
    if not indoor and on("snowstreet") and snowy(scene) and scene["place"] in PAVED | {"park", "farm"}:
        snow_cover(A, I, cv, ctx, scene, trace)   # first: lamp pools and shadows then fall on the snow
    grim = {w[1] for w in m.get("words", ())} & {"eerie", "scary", "abandoned", "apocalyptic", "gloomy", "lonely", "sad", "dystopian_mood"}
    dusk = scene["time"] == "sunset" and bool(toks(scene) & {"dusk", "evening", "twilight", "nightfall", "gloaming"})
    if (night or dusk) and not indoor and on("nightwin") and -.3 < m.get("glow", 0) < .3 and not grim:
        from .mood import glow_find   # rule: at night and at dusk / evening the houses light their windows
        cv.px = A.tolist()
        st["hits"] = glow_find(cv, {"mood": {"glow": .6}, "time": "night"})
    if night and not indoor and on("moonlit") and scene["place"] not in ("space", "moon", "underwater"):
        cv.moonlit_skip = list(st["hits"])   # applied after the cel bands (pixelart.finish -> moonlit_late): before them
        # the cooled low-contrast noise of a roof split into camouflage blotches
    if (night or (dusk and on("duskfire"))) and on("firelight"):   # (duskfire: lanterns are lit at dusk too)
        cv.fire_glow = firelight(A, I, cv, scene, trace)
        if cv.fire_glow is not None and getattr(cv, "moonlit_skip", None) is None:
            g = cv.fire_glow
            ob = (I > 0) & (g > 0)
            A[ob] = A[ob] * (1 - g[ob][:, None]) + np.array([255, 168, 84.]) * g[ob][:, None]
    if night and indoor and scene.get("_candle") and on("candlelit"):
        candle_room(A, I, cv, ctx, scene, trace)
    if on("burning") and scene.get("_burning"):
        burning(A, I, cv, ctx, scene, trace, rng)
    if on("erupt") and scene.get("_erupt"):
        erupt(A, I, cv, ctx, scene, trace, rng)
    if not indoor and on("neonsigns") and (night or dusk) and toks(scene) & {"neon", "cyberpunk", "synthwave", "vaporwave"} \
            and scene["place"] in PAVED | {"city", "town", "village"}:
        neon_signs(A, I, cv, ctx, scene, trace, rng)
    if not indoor and on("silhouette") and scene["time"] in ("sunset", "night") and (
            toks(scene) & {"silhouette", "silhouettes", "silhouetted", "backlit"}
            or re.search(r"\bagainst (a|the) (sunset|sunrise|setting sun|rising sun|moon|full moon|glowing sky|evening sky)",
                         (scene.get("text") or "").lower())):
        silhouettes(A, I, cv, ctx, scene, trace)
    if not indoor and on("beams") and (night or dusk or scene.get("weather") == "fog"):
        light_beams(A, I, cv, ctx, scene, trace, rng)
    tk = toks(scene)
    if not indoor and scene.get("_after_rain") and on("afterrain"):
        after_rain(A, I, cv, ctx, scene, trace, rng)
    if on("spotlight") and tk & {"spotlight", "spotlit", "spotlights", "limelight"}:
        spotlight(A, I, cv, ctx, scene, trace)
    if getattr(cv, "chimney_hosts", None) and on("chimney"):
        chimney_smoke(A, I, cv, ctx, scene, trace, rng)
    if on("caustics") and scene["place"] == "underwater" and scene["time"] != "night":
        caustics(A, I, cv, ctx, scene, trace)
    if on("magic") and tk & {"enchanted", "magical", "magic", "fairy", "fairies", "mystical", "fairytale", "spell",
                             "spells", "sparkling", "sparkles", "wand", "pixie", "pixies", "enchanting", "dreamy", "whimsical"}:
        magic_motes(A, I, cv, ctx, scene, trace, rng, tk)
    if on("nebula") and scene["place"] == "space" and tk & {"nebula", "nebulae", "galaxy", "galaxies", "cosmic", "stardust", "cosmos"}:
        nebula(A, I, cv, ctx, scene, trace, rng)
    if not indoor and on("bats") and (night or dusk) and tk & {"haunted", "spooky", "creepy", "halloween", "vampire",
                                                               "ghostly", "eerie", "bats", "bat"}:
        bats(A, I, cv, ctx, scene, trace, rng)
    if on("glowing"):
        glowing(A, I, cv, ctx, scene, trace, indoor)
    if not indoor and on("fireflies") and toks(scene) & {"firefly", "fireflies"} and scene["time"] in ("night", "sunset"):
        fireflies(A, I, cv, ctx, scene, trace, rng)
    if night and indoor and on("nightroom"):
        night_room(A, I, cv, ctx, scene, trace)
    if night and on("moonkeep"):
        moon_keep(A, I, cv, ctx, scene, trace)
    wr = getattr(ctx, "water_rows", None)
    water = None
    if wr and not indoor and on("frozen") and scene.get("_frozen"):
        ice_over(A, I, cv, ctx, scene, trace, wr, rng)
        wr = None   # ice mirrors nothing, no glitter path
    if wr and not indoor and on("stormsea") and rough_sea(scene):
        storm_sea(A, I, cv, ctx, scene, trace, wr, rng)
        wr = None   # a rough sea mirrors nothing and has no glitter path
    if wr and on("shoremirror") and scene["place"] in ("water", "lake", "pond") and scene.get("weather") in (None, "fog"):
        shore_mirror(A, I, cv, ctx, scene, trace, wr)
    if wr and on("reflect"):
        water = reflections(A, I, cv, ctx, scene, trace, wr)
    if wr and on("glitter"):
        glitter(A, I, cv, ctx, scene, trace, wr, rng)
    if scene.get("weather") == "rain" and scene["place"] in PAVED and on("wetrefl"):
        wet_reflect(A, I, cv, ctx, scene, trace)
    if on("rays") and not getattr(cv, "retro", None) and scene["time"] in ("day", "sunset") and scene["place"] in ("forest",) and scene.get("weather") in (None, "fog"):
        god_rays(A, I, cv, ctx, scene, trace, rng)
    elif on("sunrays") and not getattr(cv, "retro", None) and not indoor and scene["time"] == "sunset" and not scene.get("weather") \
            and scene["place"] not in ("space", "underwater", "cave", "forest", "jungle") and 0 < ctx.sun[1] < ctx.y0 + 2:
        sky_rays(A, I, cv, ctx, scene, trace, rng)
    from .scenes import _dawn
    if not indoor and on("autumnbg") and scene.get("season") == "autumn" and scene["place"] not in ("forest",) \
            and not snowy(scene):
        autumn_tint(A, I, cv, ctx, scene, trace, rng)
    if not indoor and on("petals") and scene.get("weather") is None and scene["time"] != "night" and (
            scene.get("season") == "spring" or toks(scene) & {"blossom", "blossoms", "blossoming", "sakura"}):
        spring_petals(A, I, cv, ctx, scene, trace, rng)
    if not indoor and _dawn(scene) and scene.get("weather") is None and scene["place"] not in ("space", "underwater", "sky", "water", "beach"):
        dawn_mist(A, I, cv, ctx, scene, trace, rng)
    if not indoor and night and on("nightsnow") and (scene["place"] == "snow" or (
            snowy(scene) and scene["place"] in ("field", "forest", "mountains", "farm", "park", "meadow", "hill"))):
        night_snow(A, I, cv, ctx, scene, trace, rng)
    if not indoor and scene["time"] == "sunset" and on("dawnsnow") and snowy(scene) and scene["place"] not in PAVED | {"water", "beach"}:
        golden_snow(A, I, cv, ctx, scene, trace)
    from .scenes import _thaw
    if not indoor and on("thaw") and scene["place"] == "snow" and _thaw(scene):
        thaw_patches(A, I, cv, ctx, scene, trace)
    if not indoor and on("tallgrass") and scene.get("season") != "winter" and not snowy(scene) and (
            re.search(r"\b(tall|long|high|wild|overgrown)\s+(grass|grasses)\b", (scene.get("text") or "").lower())
            or toks(scene) & {"prairie", "savanna", "savannah", "grassland", "grasslands", "pampas"}):
        tall_grass(A, I, cv, ctx, scene, trace, rng)
    if not indoor and on("cast") and scene["place"] not in ("space", "underwater", "sky"):
        cast_shadows(A, I, cv, ctx, scene, trace, water)
    if not indoor and on("snowcap") and snowy(scene):
        snowcaps(A, I, cv, trace)
    st["water"] = water
    sky_mask_settle(A, cv)
    cv.px = A.tolist()
    if st["hits"]:
        from .mood import glow_paint
        from . import craft as _craft   # w19 things (th_windows, default OFF): 40-70% of windows lit, 3 warmths
        st["hits"] = _craft.night_windows(cv, st["hits"], trace)
        glow_paint(cv, st["hits"])
        A = np.asarray(cv.px, float)
        window_pool(A, I, cv, st["hits"])
        cv.px = A.tolist()
        _craft.night_windows_tone(cv)
        trace.append("atmos: %d lit window pixels at night" % len(st["hits"]))
    return st


def post(cv, ctx, scene, rng, trace, st, kinds):
    """falling weather + fog (after the light passes); kinds = which of rain/fog/wind this module draws."""
    A = np.asarray(cv.px, float)
    I = np.asarray(cv.ids, np.int64)
    if "rain" in kinds:
        rain2(A, I, cv, ctx, scene, trace, rng, st.get("water"))
    if "wind" in kinds:
        wind(A, I, cv, ctx, scene, trace, rng)
    if "blizzard" in kinds:
        blizzard(A, I, cv, ctx, scene, trace, rng)
    if "fog" in kinds:
        cv._sk_prefog = A.copy()   # wave 14 (skies): the subject's colours before the fog, read by skies.fog_plan
        fog2(A, I, cv, ctx, scene, trace, rng)
        from .skies import fog_planes as _fogplanes
        _fogplanes(A, I, cv, ctx, scene, rng, trace)   # wave 14 (skies): planes of trees stepping out of the fog
        from .scenes import INDOOR
        if on("mistfg") and scene.get("weather_src") != "mood" and scene["place"] not in INDOOR | PAVED | {"space", "underwater", "sky", "water", "city", "street"}:
            fog_fringe(A, I, cv, ctx, scene, trace, rng)
    cv.px = A.tolist()


def blizzard(A, I, cv, ctx, scene, trace, rng):
    """rule (night pixel2, blizzard): a blizzard is a whiteout - the distance vanishes into a pale veil (stronger far
    away, things fogged by their depth) and dense snow drives sideways in short slanted streaks of two sizes (critic2
    P16: a few calm flakes under a clear sky)"""
    H, W = I.shape
    y0 = ctx.y0
    u = H / 128.0
    night = scene["time"] == "night"
    wc = np.array((150, 160, 186.) if night else (232, 238, 246.))
    yy = np.arange(H)[:, None].astype(float)
    t = np.clip((yy - y0) / max(1.0, H - y0), 0, 1)
    dens = np.where(yy < y0, .55, .55 - .4 * t)
    insts = getattr(cv, "id_inst", None) or {}
    dm = np.broadcast_to(dens, (H, W)).copy()
    for k, it in insts.items():
        r = _root(it)
        tt = min(1.0, max(0.0, (_ground_y(r) - y0) / max(1.0, H - y0)))
        dm[I == k] = round(.5 * (1 - tt) ** 1.5 * 4) / 4
    A[:] = A * (1 - dm[..., None]) + wc * dm[..., None]
    wind = rng.choice([-1, 1])
    sc = np.array((220, 228, 244.) if night else (255, 255, 255.))
    for _ in range(int(W * H / (28 * u * u))):
        x, y = rng.uniform(0, W), rng.uniform(0, H)
        ln = rng.choice([1.2, 1.8, 2.6]) * u
        for j in range(int(ln) + 1):
            xi, yi = int(x + wind * j * .9), int(y + j * .35)
            if 0 <= xi < W and 0 <= yi < H:
                A[yi, xi] = A[yi, xi] * .25 + sc * .75
    trace.append("atmos: blizzard - whiteout veil + driving snow")


def fog_fringe(A, I, cv, ctx, scene, trace, rng):
    """rule (night pixel2, mistfg): a misty / foggy view gets a dark foreground fringe of grass blades along the
    bottom edge - the darkest values in the picture sit nearest the eye, so the fog reads as distance instead of a
    pale wash over everything (misty dawns were one pastel tone top to bottom)"""
    H, W = I.shape
    y0 = ctx.y0
    if H - y0 < H * .2:
        return
    wr = getattr(ctx, "water_rows", None) or ()
    if any(r >= H - 3 for r in wr) and scene["place"] in ("water", "sea", "ocean", "lake"):
        return
    u = H / 128.0
    base = A[H - 2][I[H - 2] == 0]
    if not len(base):
        return
    g = base.mean(0)
    night = scene["time"] == "night"
    dark = g * (.38 if not night else .55) + np.array([10, 14, 24.]) * (.4 if not night else .2)
    mid = g * .6 + np.array([8, 12, 18.]) * .3
    hmax = max((H - y0) * .3, H * .09)
    x = 0
    tips = np.zeros(W)
    while x < W:
        # clumps of blades: a low base mound with a few tall leaning blades
        cw = rng.randint(int(4 * u), int(12 * u) + 1)
        hh = rng.uniform(.4, 1.0) * hmax
        for i in range(cw):
            xx = x + i
            if xx >= W:
                break
            t = abs(i - cw / 2) / (cw / 2 + 1e-6)
            tips[xx] = max(tips[xx], (1 - t * t) * hh * (rng.uniform(.5, 1.0) if i % 2 else rng.uniform(.2, .6)))
        x += cw + rng.randint(0, int(3 * u) + 1)
    base_h = 1.6 * u
    for xx in range(W):
        top = H - max(base_h, tips[xx])
        y1 = H - base_h - .35 * (tips[xx] - base_h) if tips[xx] > base_h else H
        for y in range(max(0, int(top)), H):
            if I[y, xx] != 0:
                continue
            A[y, xx] = mid if (y < y1 and (xx + y) % 3 == 0) else dark
    trace.append("atmos: dark foreground grass fringe in the mist")


def sky_mask(A, I, cv, ctx, scene):
    """the plain sky pixels (background above the horizon still holding the drawn sky gradient colour)"""
    from .scenes import sky_at
    H, W = I.shape
    y1 = min(H, int(ctx.y0))
    if y1 < 8:
        return
    ref = np.array([sky_at(scene, y, ctx.y0) for y in range(y1)], float)
    m = np.zeros((H, W), bool)
    m[:y1] = (I[:y1] == 0) & (np.abs(A[:y1] - ref[:, None]).sum(-1) < 10)
    if m.sum() > W * y1 * .25:
        cv.sky_mask = m
        cv.sky_mask_src = A[m].copy()


def sky_mask_settle(A, cv):
    """after the light passes: sky pixels a glow / fire / plume repainted are no longer plain sky"""
    m = getattr(cv, "sky_mask", None)
    if m is None:
        return
    same = (np.abs(A[m] - cv.sky_mask_src).sum(-1) < 1)
    ys, xs = np.nonzero(m)
    m[ys[~same], xs[~same]] = False


def sky_ramp_pre(cv):
    """at the start of pixelart.finish (after the mood grade, fog and rain): remember the graded sky colours"""
    m = getattr(cv, "sky_mask", None)
    if m is None:
        return
    cv.sky_pre = np.asarray(cv.px, float)


def sky_ramp(A, cv, trace):
    """rule (night pixel2, skyramp): the sky is a hand-picked ramp of flat bands. The palette snap turned the smooth
    gradient into muddy in-between bands (a clear blue day sky came out blue / grey-violet / grey-teal / blue). The
    sky's own graded colours are split into 3-6 bands of equal colour step (more for a long gradient), each band one
    flat colour taken from the gradient itself; sky_dither then interlocks the band edges."""
    m = getattr(cv, "sky_mask", None)
    P = getattr(cv, "sky_pre", None)
    if m is None or P is None:
        return A
    H, W = m.shape
    rows = np.nonzero(m.sum(1) > W * .2)[0]
    if len(rows) < 6:
        return A
    F = np.ones((H, W))
    vp = getattr(cv, "vig_params", None)
    if vp and vp[0]:
        # the mood's stepped vignette darkened rings of the sky: undo it here and put the same rings back on the bands
        # (otherwise a ring arc showed where ramped and un-ramped sky pixels met)
        k, e0, e1, e2 = vp
        yy, xx = np.mgrid[0:H, 0:W].astype(float)
        d = ((xx - W / 2) ** 2 + (yy - H / 2) ** 2) / ((W / 2) ** 2 * 2)
        step = np.select([d < e0, d < e1, d < e2], [0, 1, 2], 3)
        F = 1 - k * step / 3
    P = P / F[..., None]
    med = np.array([np.median(P[y][m[y]], axis=0) for y in rows])
    # pixels still on the plain sky after weather / glow passes (rain streaks, stars, halos keep their own colour)
    mm = m.copy()
    for i, y in enumerate(rows):
        mm[y] &= np.abs(P[y] - med[i]).sum(-1) < 12
    mm[[y for y in range(H) if y not in set(rows.tolist())]] = False
    step = np.r_[0, np.cumsum(np.abs(np.diff(med, axis=0)).sum(-1))]
    total = step[-1]
    K = int(min(6, max(3, round(total / 22))))
    if total < 10:
        K = 1
    band = np.minimum(K - 1, (step / max(total, 1e-6) * K).astype(int))
    cols = np.array([med[band == b].mean(0) if (band == b).any() else med[0] for b in range(K)])
    g = cols.mean(-1, keepdims=True)
    cols = np.clip(g + (cols - g) * 1.15, 0, 255)   # pixel-art skies are a touch more saturated than the gradient
    for i, y in enumerate(rows):
        A[y][mm[y]] = np.round(cols[band[i]][None] * F[y][mm[y]][:, None])
    trace.append("atmos: sky = %d flat bands from its own gradient" % K)
    return A


def sky_dither(A, I, y0, trace):
    """rule (skydither): where the sky's flat bands meet in a long straight row, the two colours interlock in a
    one-row checker - the classic hand-dithered pixel-art gradient step instead of a hard stripe edge. Only on
    background pixels above the horizon, only where both bands are flat for 2 rows and 3 columns (clouds, the sun and
    hills keep their edges)."""
    H, W, _ = A.shape
    K = (A[..., 0].astype(np.int64) << 16) | (A[..., 1].astype(np.int64) << 8) | A[..., 2].astype(np.int64)
    bg = I == 0
    out = A.copy()
    n = 0
    for y in range(1, min(int(y0) - 2, H - 2)):
        a, b = K[y], K[y + 1]
        m = (a != b) & (K[y - 1] == a) & (K[y + 2] == b) & bg[y] & bg[y + 1] & bg[y - 1] & bg[y + 2]
        m[1:-1] &= (a[:-2] == a[1:-1]) & (a[2:] == a[1:-1]) & (b[:-2] == b[1:-1]) & (b[2:] == b[1:-1])
        m[0] = m[-1] = False
        if m.sum() < W * .25:
            continue   # not a band edge across the sky
        xs = np.nonzero(m)[0]
        from .skies import on as _sk_on
        if _sk_on("sk_bandwave"):
            # wave 14 (skies): the band edge undulates in long soft waves (1-2 px up / down, like thin strata) instead
            # of a one-row checker, which read as dashed scanlines at 192 px
            ph = (y * 2.39) % 6.28
            sh = np.round(1.4 * np.sin(xs * .11 + ph) + .8 * np.sin(xs * .037 + 2 * ph)).astype(int)
            for x, s_ in zip(xs.tolist(), sh.tolist()):
                if s_ > 0:   # band above reaches down
                    for k in range(1, s_ + 1):
                        if y + k < H and bg[y + k, x] and K[y + k, x] == b[x]:
                            out[y + k, x] = A[y, x]
                elif s_ < 0:
                    for k in range(0, -s_):
                        if y - k >= 0 and bg[y - k, x] and K[y - k, x] == a[x]:
                            out[y - k, x] = A[y + 1, x]
            n += 1
            continue
        ev, od = xs[xs % 2 == 0], xs[xs % 2 == 1]
        out[y, ev] = A[y + 1, ev]
        out[y + 1, od] = A[y, od]
        n += 1
    if n:
        trace.append("atmos: %d sky band edges hand-dithered" % n)
    return out
