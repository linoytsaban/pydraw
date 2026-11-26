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


def toks(scene):
    return set(re.findall(r"[a-z]+", (scene.get("text") or "").lower()))


def stormy(scene):
    """thunderstorms and storms (knob storm=0)"""
    if not on("storm"):
        return False
    m = scene.get("mood") or {}
    return bool(toks(scene) & {"thunderstorm", "thunderstorms", "thunder", "storm", "stormy", "tempest", "lightning"}) \
        or any(w[1] == "stormy" for w in m.get("words", ()))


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
    if t == "sunset":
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
        for yd in range(gyi, min(int(yb), gyi + (gyi - bb[0]))):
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
    while y < yb - 1:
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
    # rule: far rain = short faint streaks, near rain = fewer, longer, brighter ones (two depth layers)
    for layer, (n, ln, a) in enumerate(((int(W * H / (110 * u * u)), 2.2, .3), (int(W * H / (420 * u * u)), 5.5, .55))):
        L = max(2, int(round(ln * u)))
        for _ in range(n):
            x, y = rng.uniform(0, W), rng.uniform(-L, H)
            for s in range(L):
                yy, xx = int(y + s), int(x - slant * s)
                if 0 <= yy < H and 0 <= xx < W:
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
    if night and on("firelight"):
        cv.fire_glow = firelight(A, I, cv, scene, trace)
        if cv.fire_glow is not None and getattr(cv, "moonlit_skip", None) is None:
            g = cv.fire_glow
            ob = (I > 0) & (g > 0)
            A[ob] = A[ob] * (1 - g[ob][:, None]) + np.array([255, 168, 84.]) * g[ob][:, None]
    if night and on("moonkeep"):
        moon_keep(A, I, cv, ctx, scene, trace)
    wr = getattr(ctx, "water_rows", None)
    water = None
    if wr and on("reflect"):
        water = reflections(A, I, cv, ctx, scene, trace, wr)
    if wr and on("glitter"):
        glitter(A, I, cv, ctx, scene, trace, wr, rng)
    if scene.get("weather") == "rain" and scene["place"] in PAVED and on("wetrefl"):
        wet_reflect(A, I, cv, ctx, scene, trace)
    if on("rays") and not getattr(cv, "retro", None) and scene["time"] in ("day", "sunset") and scene["place"] in ("forest",) and scene.get("weather") in (None, "fog"):
        god_rays(A, I, cv, ctx, scene, trace, rng)
    from .scenes import _dawn
    if not indoor and on("autumnbg") and scene.get("season") == "autumn" and scene["place"] not in ("forest",) \
            and not snowy(scene):
        autumn_tint(A, I, cv, ctx, scene, trace, rng)
    if not indoor and on("petals") and scene.get("weather") is None and scene["time"] != "night" and (
            scene.get("season") == "spring" or toks(scene) & {"blossom", "blossoms", "blossoming", "sakura"}):
        spring_petals(A, I, cv, ctx, scene, trace, rng)
    if not indoor and _dawn(scene) and scene.get("weather") is None and scene["place"] not in ("space", "underwater", "sky", "water", "beach"):
        dawn_mist(A, I, cv, ctx, scene, trace, rng)
    if not indoor and on("cast") and scene["place"] not in ("space", "underwater", "sky"):
        cast_shadows(A, I, cv, ctx, scene, trace, water)
    if not indoor and on("snowcap") and snowy(scene):
        snowcaps(A, I, cv, trace)
    st["water"] = water
    cv.px = A.tolist()
    if st["hits"]:
        from .mood import glow_paint
        glow_paint(cv, st["hits"])
        A = np.asarray(cv.px, float)
        window_pool(A, I, cv, st["hits"])
        cv.px = A.tolist()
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
    if "fog" in kinds:
        fog2(A, I, cv, ctx, scene, trace, rng)
    cv.px = A.tolist()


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
        ev, od = xs[xs % 2 == 0], xs[xs % 2 == 1]
        out[y, ev] = A[y + 1, ev]
        out[y + 1, od] = A[y, od]
        n += 1
    if n:
        trace.append("atmos: %d sky band edges hand-dithered" % n)
    return out
