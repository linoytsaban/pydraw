"""Skies lane (wave 14): how skies and clouds are PAINTED, pixel renderer only (cv.ss == 1).

cloud painter (knob sk_cloud)
    A cloud is constructed the way a painter builds one: a cluster of spheres (one big mass, medium puffs, small
    edge puffs) whose front-most sphere gives every pixel a normal; the scene's key light (sun / moon position)
    shades it into four values: a warm lit top in the light colour, a lit body, a cool shadow side hue-shifted
    toward the sky (not grey) and a dark core along the flat base. Perspective as a value plan: clouds shrink,
    flatten and sink toward the horizon colour as they get lower (further away).
    The cloud TYPE follows the words:
      fair      2-4 cumulus, big + high near the viewer, small + low far away
      strata    dawn / sunset: long thin lenses lit FROM BELOW (glowing undersides, violet tops)
      overcast  "cloudy / overcast / grey sky", rain, fog, snowfall: a full deck of soft puffs, lit tops, darker
                undulating bellies, a pale gap above the horizon
      storm     a dark heavy deck with near-black bellies, ragged low scud and one light break on the horizon
      night     a few dim clouds rimmed by the moon
      overcast / storm / strata are a cloud LAYER seen in perspective (noise sampled on a plane above the viewer:
      big masses overhead, thin far strips at the horizon), coverage set by the weather (quantile threshold).
fog value plan (sk_fogsub)  near subject darker than the fog, found silhouette edge where it melts into it
fog planes (sk_fogplanes)   a foggy open view gets far / mid / near tree planes, each one flat value out of the fog,
                            and (sk_fogfence) a fence line receding into it
storm value plan (sk_storm) a storm is keyed low: ground darker + desaturated, objects a little, light break lightest
dawn light (sk_dawn)        dawn = cool-pink key + lilac fill + blush rim (formlight.sun_rim reads L.rim_col)
precedence (sk_prec)        "clear blue sky / sunny day / midday" pin day before variation; a named weather blocks the
                            seed's sunset; "a meadow under a blue sky" keeps the meadow (sky is the backdrop)
Knobs (PYDRAW_EXP): skies=0 turns the lane off; sk_cloud=0 the cloud painter (old stamped cumulus), and the above.
"""
import math
import os
import re

import numpy as np

_EXP = dict(kv.split("=") for kv in os.environ.get("PYDRAW_EXP", "").split(",") if "=" in kv)


def on(name):
    return _EXP.get("skies", "1") != "0" and _EXP.get(name, "1") != "0" and _EXP.get("atmos", "1") != "0" \
        and _EXP.get("craft", "1") != "0"


def _toks(scene):
    return set(re.findall(r"[a-z]+", (scene.get("text") or "").lower()))


FOGGY = {"fog", "foggy", "mist", "misty", "haze", "hazy", "smog", "murky"}
CLOUDY = {"cloudy", "overcast", "grey", "gray", "gloomy", "dreary", "cloud", "clouds", "clouded"}


def cloud_kind(scene, overcast):
    """which kind of cloud sky the words ask for"""
    from .scenes import _storm, _dawn
    t = scene["time"]
    tk = _toks(scene)
    from .atmos import storm_named
    if ((scene.get("weather") == "rain" and _storm(scene)) or storm_named(scene)) and scene.get("weather_src") != "mood":
        return "storm"
    if scene.get("weather_src") == "mood":
        overcast = False   # a mood's haze is not a cloud deck: the time of day keeps its sky
    elif overcast and not scene.get("weather") and t == "sunset" and not (tk & {"snowing", "snowfall", "blizzard", "snowstorm",
                                                                               "falling", "flurries", "cloudy", "overcast"}):
        overcast = False   # a snowy place at dusk / dawn is not a grey deck: the low sun lights strata over the snow
    elif scene.get("weather") == "fog" and tk & FOGGY and not tk & {"cloudy", "overcast"}:
        return "fog"   # rule: fog hides the sky - no cloud shapes, the fog pass paints the light
    if t == "night":
        if scene.get("weather") == "rain" or (tk & {"cloudy", "overcast"}):
            return "overcast"   # rule: a rainy / cloudy night has no stars: a dark deck hides them and the moon
        return "night"
    if overcast or (tk & {"cloudy", "overcast"}) or re.search(r"\b(dark|grey|gray|heavy|black|rain)\s+clouds?\b",
                                                                 (scene.get("text") or "").lower()):
        return "overcast"
    if t == "sunset":
        return "strata"
    return "fair"


def _mix(a, b, t):
    a, b = np.asarray(a, float), np.asarray(b, float)
    return a + (b - a) * np.clip(t, 0, 1)


def tones(scene, kind, top, hor):
    """four cloud values (hi, lit, shadow, core) + the light colour; shadows hue-shift toward the sky"""
    from .scenes import _dawn
    t = scene["time"]
    if kind == "storm":
        hi, sh = (138, 144, 160), (66, 72, 90)   # storm tops are only lit grey, never white
        core = (42, 46, 62)
    elif kind == "overcast":
        base = _mix(hor, (200, 204, 212), .5)
        hi = tuple(_mix(base, (246, 246, 248), .55))
        sh = tuple(_mix(_mix(top, (120, 126, 142), .6), base, .25))
        core = tuple(np.asarray(sh) * .84)
    elif kind == "night":
        hi, sh = (128, 138, 166), (30, 36, 66)   # moonlit: a thin cool-silver edge, the body close to the night sky
        core = (20, 24, 50)
    elif t == "sunset":
        if _dawn(scene):
            hi, sh = (255, 226, 200), (150, 146, 190)   # dawn: blush-gold undersides, cool lilac tops
        else:
            hi, sh = (255, 196, 128), (128, 84, 132)    # dusk: amber-orange undersides, violet tops
        core = tuple(np.asarray(sh) * .8)
    else:
        hi = (255, 253, 246)
        sh = tuple(_mix(_mix(top, hor, .35), (150, 160, 180), .35))   # shadow side = the sky's own blue, a step darker
        core = tuple(_mix(sh, top, .25) * .9)
    lit = tuple(_mix(hi, sh, .32))
    T = np.array([hi, lit, sh, core], float)
    if kind == "overcast" and re.search(r"\b(dark|heavy|black)\s+clouds?\b", (scene.get("text") or "").lower()):
        T = T * np.array([.72, .74, .8])   # "dark clouds": a low, heavy deck
    if t == "night" and kind in ("storm", "overcast"):
        T = T * (np.array([.42, .44, .55]) if kind == "storm" else np.array([.3, .32, .42]))   # a night deck: dim, cool, the tops barely catching town / moon light
    return T


def _cloud(A, mask_out, spheres, base_y, light, T, haze, hz_col, flat=0.0, bias=0.0):
    """paint one sphere-cluster cloud into A (H, W, 3). spheres = [(x, y, r)], light = 3-vector (x right, y down, z
    toward the viewer). Values banded into T (4 tones); haze (0..1) pulls them to the horizon colour."""
    H, W, _ = A.shape
    xs = [s[0] for s in spheres]; ys = [s[1] for s in spheres]; rs = [s[2] for s in spheres]
    x0, x1 = int(max(0, min(x - r for x, r in zip(xs, rs)) - 1)), int(min(W, max(x + r for x, r in zip(xs, rs)) + 2))
    y0, y1 = int(max(0, min(y - r for y, r in zip(ys, rs)) - 1)), int(min(H, min(base_y, max(y + r for y, r in zip(ys, rs))) + 1))
    if x1 <= x0 or y1 <= y0:
        return
    gy, gx = np.mgrid[y0:y1, x0:x1].astype(float) + .5
    best = np.full(gx.shape, -1.0)
    N = np.zeros(gx.shape + (3,))
    for (px, py, r) in spheres:
        dx, dy = (gx - px) / r, (gy - py) / r
        d2 = dx * dx + dy * dy
        h = np.sqrt(np.clip(1 - d2, 0, None)) * r + py * 0   # height of this puff's front
        z = np.where(d2 < 1, h + r * .15, -1)   # bigger puffs stand further forward
        w = z > best
        best = np.where(w, z, best)
        nz = np.sqrt(np.clip(1 - d2, 0, None))
        for k, v in enumerate((dx, dy, nz)):
            N[..., k] = np.where(w, v, N[..., k])
    m = (best > 0) & (gy <= base_y)
    if not m.any():
        return
    # rule: the base of a cumulus is flat and turned away from a high light: tip the normals down near the base
    near_base = np.clip(1 - (base_y - gy) / max(2.0, (base_y - min(ys)) * .35), 0, 1)
    N[..., 1] += near_base * (.9 + flat)
    N /= np.linalg.norm(N, axis=-1, keepdims=True) + 1e-9
    L = np.asarray(light, float); L = L / np.linalg.norm(L)
    s = (N * L).sum(-1) + bias
    band = np.select([s > .62, s > .2, s > -.25], [0, 1, 2], 3)
    C = T[band]
    if haze > 0:
        C = C + (np.asarray(hz_col, float) - C) * haze
    sub = A[y0:y1, x0:x1]
    mo = mask_out[y0:y1, x0:x1]
    w = m & mo
    sub[w] = C[w]


def _vnoise(u, v, seed):
    """smooth value noise on float grids u, v (numpy), seeded"""
    iu, iv = np.floor(u).astype(np.int64), np.floor(v).astype(np.int64)
    fu, fv = u - iu, v - iv
    fu, fv = fu * fu * (3 - 2 * fu), fv * fv * (3 - 2 * fv)

    def h(a, b):
        n = (a * 374761393 + b * 668265263 + seed * 2147483647) & 0xFFFFFFFF
        n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
        return (n & 0xFFFF) / 65535.0
    a, b = h(iu, iv), h(iu + 1, iv)
    c, d = h(iu, iv + 1), h(iu + 1, iv + 1)
    return (a + (b - a) * fu) * (1 - fv) + (c + (d - c) * fu) * fv


def _fbm(u, v, seed, oct=4):
    t, amp, tot = 0.0, 1.0, 0.0
    for o in range(oct):
        t = t + _vnoise(u * 2 ** o, v * 2 ** o, seed + o * 17) * amp
        tot += amp
        amp *= .5
    return t / tot


def _quiet(ctx, ys, xs, W, H):
    """0..1 quiet weight around the subject's box (1 inside / near it, 0 beyond ~a quarter frame)"""
    if not on("sk_quiet"):
        return None
    its = [it for it in (getattr(ctx, "insts", None) or []) if getattr(it, "ent", None) == 0 and hasattr(it, "x")]
    if not its:
        return None
    q = np.zeros(xs.shape)
    for it in its:
        w, h = float(getattr(it, "w", 0) or 0), float(getattr(it, "h", 0) or 0)
        if w <= 0 or h <= 0:
            continue
        x0, x1, y1 = it.x - w * .5, it.x + w * .5, float(getattr(it, "y", 0))
        y0_ = y1 - h
        dx = np.maximum(0, np.maximum(x0 - xs, xs - x1))
        dy = np.maximum(0, np.maximum(y0_ - ys, ys - y1))
        d = np.hypot(dx, dy) / W
        q = np.maximum(q, np.clip(1 - (d - .03) / .2, 0, 1) * .85)
    return q


def deck(cv, ctx, scene, rng, A, ok, T, kind, light):
    """rule: a cloud layer is a plane above the viewer seen in perspective: each sky row maps to a depth
    z = 1 / (distance to the horizon), the noise is sampled on that plane, so masses are big overhead and squash into
    thin far strips at the horizon. Density over a threshold is cloud; shading = light . (screen gradient normal) minus
    thickness (thick = darker belly), banded into the four tones; far rows sink to the horizon colour."""
    from .scenes import sky_at
    H, W = ok.shape
    y0 = ctx.y0
    yb = int(min(H, y0 + 1))
    import zlib
    seed = (rng.randint(0, 9999) + zlib.crc32((scene.get("text") or "").encode())) % 99991   # each prompt its own sky
    ys, xs = np.mgrid[0:yb, 0:W].astype(float) + .5
    d = np.clip((y0 - ys) / y0, .02, 1)   # 1 at the top, 0 at the horizon
    z = 1.0 / (d + .12)
    cover = {"overcast": .36, "storm": .28, "strata": .5}[kind]
    sx_, sy_ = {"overcast": (1.3, .6), "storm": (.75, .8), "strata": (.7, 1.1)}[kind]   # storm masses lie as long shelves   # 2-4 big masses overhead
    u = (xs - W / 2) / W * z * sx_ + seed % 97
    v = z * sy_ + seed % 89
    dw = {"overcast": .25, "storm": .08, "strata": .25}[kind]   # a storm is a few heavy masses, not lace
    D = _fbm(u / 1.0, v * 1.0, seed, 3 if kind == "storm" else 4) * (1 - dw) + _fbm(u * 3.1, v * 2.3, seed + 5, 3) * dw
    if kind == "strata":
        D = D + .1 * (1 - np.abs(d - .5) / .5).clip(0, 1) - .1   # long lenses mostly in the middle of the sky
    # rule: the share of sky the clouds cover is set by the weather, not by the noise's luck (threshold = quantile)
    frac = {"overcast": .72, "storm": .88, "strata": .3}[kind]
    okb = ok[:yb]
    if okb.any():
        cover = float(np.quantile(D[okb], 1 - frac))
    th = np.clip((D - cover) / max(1e-3, D.max() - cover), 0, 1)
    m = (th > 0) & ok[:yb]
    # screen-space height field -> normals
    hgt = th * 6.0 * d   # far = flatter
    gy_, gx_ = np.gradient(hgt)
    N = np.stack([-gx_, -gy_, np.full_like(hgt, .35 + .5 * (1 - d))], -1)
    N /= np.linalg.norm(N, axis=-1, keepdims=True) + 1e-9
    Lv = np.asarray(light, float); Lv /= np.linalg.norm(Lv)
    off, thick = {"overcast": (.25, .9), "storm": (-.05, 1.5), "strata": (-.05, .5)}[kind]
    s = (N * Lv).sum(-1) - th * thick + off
    if kind == "strata":
        # rule: strata near the low sun catch the most light (bright undersides and edges), far from it they stay violet
        sx0, sy0 = ctx.sun
        ds = np.hypot(xs - sx0, (ys - sy0) * 1.6) / W
        s = s + .55 * np.exp(-(ds / .28) ** 2) - .1
    if kind == "strata":
        band = np.select([s > .55, s > .2, s > -.15], [0, 1, 2], 3)
    else:
        # rule (lost and found edges): a deck mass is the SAME value as the deck around it except where its top turns to
        # the light (found, lit edge) and where its thick belly turns away (one darker step) - masses read as forms,
        # not as cut-out blotches. Overcast: body = bg = T1, lit = T0, belly = T2; storm one step darker throughout.
        fl = -(gx_ * Lv[0] + gy_ * Lv[1])   # slope toward the light: + = the mass's lit top, - = its turned-away belly
        lo = 1 if kind == "overcast" else 2
        t1, t2 = (.1, -.06) if kind == "overcast" else (.05, -.03)   # a storm shows more of its forms
        band = np.where(fl > t1, lo - 1, np.where(((fl < t2) & (th > .2)) | (th > (.72 if kind == "overcast" else .9)), lo + 1, lo))
        # rule (sk_quiet): behind the subject the deck goes quiet - its lit tops and bellies fade into the body value
        # through an ordered dither, so the busiest sky is never right behind the head
        q = _quiet(ctx, ys, xs, W, H)
        if q is not None:
            bay = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + .5) / 16
            thr = bay[ys.astype(int) % 4, xs.astype(int) % 4]
            band = np.where(q > thr, lo, band)
        # rule (sk_softedge): where two deck values meet, a one-pixel checker interlocks them (soft pixel-art edge,
        # not a hard cut-out line)
        if on("sk_softedge"):
            dn = np.roll(band, -1, 0); rt = np.roll(band, -1, 1)
            chk = ((ys.astype(int) + xs.astype(int)) % 2 == 0)
            band = np.where(chk & (dn != band), dn, np.where(~chk & (rt != band), rt, band))
    C = T[band]
    hz = np.array([sky_at(scene, y, y0) for y in range(yb)], float)[:, None, :]
    k = (.65 * (1 - d) ** 2.4)[..., None]
    C = C + (hz - C) * k
    sub = A[:yb]
    sub[m] = C[m]
    return int(m.sum())


def paint_clouds(cv, ctx, scene, rng, trace, overcast):
    """replaces the stamped cumulus loop + the stratus streaks of scenes.draw_sky"""
    from .scenes import sky_colors, sky_at
    W, H, y0 = cv.w, cv.h, ctx.y0
    kind = cloud_kind(scene, overcast)
    p = scene["place"]
    if kind == "fog" or p in ("desert", "space", "underwater", "jungle") and kind in ("fair", "strata"):
        return kind
    if cv.ss == 1 and ("aurora" in (scene.get("features") or ()) or "starry" in (scene.get("text") or "")):
        return kind   # a sky that is the show stays clear
    top, hor = sky_colors(scene)
    T = tones(scene, kind, top, hor)
    A = np.asarray(cv.px, float)
    sx, sy = ctx.sun
    skyrow = int(min(H, y0 + 1))
    ok = np.zeros((H, W), bool)
    ok[:skyrow] = True
    if kind not in ("overcast", "storm"):
        # rule: clouds keep off the sun / moon disc
        yy, xx = np.mgrid[0:H, 0:W]
        ok &= (xx - sx) ** 2 + (yy - sy) ** 2 > (H * .09) ** 2
    u = H / 128.0
    clouds = []   # (spheres, base_y, haze)

    def cumulus_spheres(cx, by, wid, tall=1.0):
        sp = [(cx + rng.uniform(-.06, .06) * wid, by - wid * .2 * tall, wid * .24 * tall)]   # the big mass
        for i in range(rng.randint(2, 3)):   # medium puffs on the shoulders
            side = -1 if i % 2 == 0 else 1
            r = wid * rng.uniform(.14, .19)
            sp.append((cx + side * wid * rng.uniform(.2, .3), by - r * rng.uniform(.55, .9), r))
        for i in range(rng.randint(3, 5)):   # small edge puffs along the base
            r = wid * rng.uniform(.07, .11)
            sp.append((cx + rng.uniform(-.46, .46) * wid, by - r * .7, r))
        return sp

    def haze_of(by):
        return .55 * max(0.0, min(1.0, by / max(1, y0))) ** 2.2

    from . import nature as _nat
    if kind == "fair" and _nat.on("nt_cloud"):
        clouds += _nat.fair_clouds(rng, W, H, y0, sx, sy, p, cumulus_spheres, haze_of, trace)
        light = ((sx - W / 2) / W * 1.6, -.75, .55)
    elif kind == "fair" or kind == "night":
        n = rng.randint(2, 4) if kind == "fair" else rng.randint(1, 2)
        if p == "sky":
            n += 2
        placed = []
        for i in range(n):
            for _ in range(10):
                f = rng.uniform(.18, .78) if p != "sky" else rng.uniform(.15, .95)   # height in the sky band (0 top)
                by = y0 * f
                wid = W * (.42 - .26 * f) * rng.uniform(.85, 1.15)   # rule: lower = further = smaller
                cx = rng.uniform(.05, .95) * W
                if abs(cx - sx) < wid * .6 + H * .08 and abs(by - wid * .2 - sy) < H * .14:
                    continue
                if any(abs(cx - a) < (wid + b) * .5 and abs(by - c) < H * .12 for a, c, b in placed):
                    continue
                placed.append((cx, by, wid))
                tall = rng.uniform(.8, 1.15) * (1 - .35 * f)
                clouds.append((cumulus_spheres(cx, by, wid, tall), by, haze_of(by) * (1.3 if kind == "night" else 1)))
                break
        light = ((sx - W / 2) / W * 1.6, -.75, .55) if kind == "fair" else ((sx - W / 2) / W * 1.4, -.5, .4)
    else:
        storm = kind == "storm"
        light = ((sx - W / 2) / W * 1.2, .85, .35) if kind == "strata" else ((sx - W / 2) / W * .8, -1.0, .45)
        if kind != "strata":
            # the deck's own background (between the masses) is a step darker than the lit tops
            base = T[1] if not storm else T[2]   # the deck between masses = the masses' body value (lost edges)
            for y in range(0, skyrow):
                k = y / max(1, y0)
                A[y] = _mix(base, sky_at(scene, y, y0), k ** 2.2 * (.5 if storm else .75))
        n_px = deck(cv, ctx, scene, rng, A, ok, T, kind, light)
        if storm:
            # ragged low scud: small dark torn shreds in front of the light break
            for _ in range(rng.randint(3, 5)):
                by = y0 * rng.uniform(.76, .92)
                ln = W * rng.uniform(.12, .25)
                cx = rng.uniform(0, 1) * W
                sp = [(cx + rng.uniform(-.5, .5) * ln, by - rng.uniform(0, 1.5) * u, rng.uniform(1.2, 2.6) * u) for _ in range(6)]
                clouds.append((sp, by + u, 0.0))
    # far clouds first so nearer (higher, bigger) ones overlap them
    clouds.sort(key=lambda c: -c[1])
    for sp, by, hz in clouds:
        _cloud(A, ok, sp, by, light, T, hz, sky_at(scene, by, y0), bias=-.4 if kind == "night" else 0.0)   # moonlit: mostly body, a thin silver edge
    if kind == "storm":
        # the light break: one pale band right above the horizon, the lightest value of the sky
        brk = _mix(hor, (236, 232, 214), .45)
        yb0, yb1 = int(y0 * .8), skyrow
        for y in range(yb0, yb1):
            row = A[y]
            m = ok[y]
            k = (y - yb0) / max(1, yb1 - yb0)
            dark = row.mean(-1) < T[1].mean() - 6
            sel = m & ~dark
            row[sel] = _mix(row[sel], brk, .35 + .5 * k)
    cv.px = A.tolist()
    trace.append("skies: %s clouds painted (%d masses, key from the %s)" % (kind, len(clouds), "below" if kind == "strata" else "sun"))
    return kind


# ------------------------------------------------------------------ fog as a value plan
def fog_plan(cv, scene, insts, trace):
    """rule (sk_fogsub): in fog a painter keeps the near subject the darkest, most saturated value and lets the
    distance compress into a few pale values. After the fog + mood haze, the subject (entity 0 and what it holds /
    wears) is pushed to at least ~55 levels darker than the fog right around it, its colour saturation is restored a
    little, and its pixels never get lighter than the fog's mid value - the knight's grey helm no longer melts into
    a grey canopy. Only when fog (weather or a strong mood haze) is on and the subject is not already well separated."""
    if cv.ss != 1 or not on("sk_fogsub") or scene.get("style"):
        return
    m = scene.get("mood") or {}
    fog = (scene.get("weather") == "fog" and bool(_toks(scene) & FOGGY)) or (m.get("fog", 0) >= .45)
    if not fog:
        return
    from scipy import ndimage
    I = np.asarray(cv.ids, np.int64)
    ids = []
    for k, it in (getattr(cv, "id_inst", None) or {}).items():
        r = it
        seen = 0
        while getattr(r, "bound", None) is not None and seen < 8:
            if getattr(r, "ent", None) == 0:
                break
            r = r.bound
            seen += 1
        if getattr(r, "ent", None) == 0 or getattr(it, "ent", None) == 0:
            ids.append(k)
    if not ids:
        return
    If = np.asarray(cv.ids, float)
    M = np.isin(I, ids) | ((If > 0) & (If < 1))   # skin drawn with a fractional id (0.5) truncates to 0 = background
    I = np.where((If > 0) & (If < 1), ids[0], I)
    H, W = I.shape
    if M.sum() < H * W * .01:
        return
    A = np.asarray(cv.px, float)
    pre = getattr(cv, "_sk_prefog", None)
    if pre is not None and pre.shape == A.shape and on("sk_fogkeep"):
        # rule: the subject stands IN FRONT of the fog: it keeps ~3/4 of its own (pre-fog, pre-haze-grade) colour,
        # so its value range and hue survive; the distance behind it keeps all of the fog
        A[M] = pre[M] * .75 + A[M] * .25
    lum = A @ np.array([.3, .59, .11])
    dist = ndimage.distance_transform_edt(~M)
    ring = (dist > 0) & (dist < H * .05) & ~M
    if ring.sum() < 20:
        return
    ls, lr = float(np.median(lum[M])), float(np.median(lum[ring]))
    if scene.get("time") == "night" or lr < 90:
        return   # night fog is dark: the subject already reads as a lit shape / silhouette
    # 1) the whole subject: median at least ~55 levels under the fog around it
    f = 1.0
    if lr - 55 < ls < lr - 5:   # a light subject (white horse) stays light: it only gets the found edge below
        f = max(.6, (lr - 55) / max(1.0, ls))
    # 2) locally: any part of the subject as light as the fog right behind it (a pale helm against a pale canopy)
    #    drops to ~35 levels under that local fog value, so its silhouette is found again
    bg = (~M).astype(float)
    sig = H * .04
    lb = ndimage.gaussian_filter(lum * bg, sig) / np.maximum(ndimage.gaussian_filter(bg, sig), 1e-3)
    S = A[M]
    con = float(m.get("con", 0) or 0)
    if con < 0:
        # the mood grade cut the contrast of everything; the subject stands in front of the haze: give it back
        kc = min(1.3, 1 / (1 + .45 * con))
        S = ls + (S - ls) * kc
    g = S @ np.array([.3, .59, .11])
    S = g[:, None] + (S - g[:, None]) * (1.2 if f < 1 else 1.1)   # fog took the colour: give some back
    S = S * f
    Ls = S @ np.array([.3, .59, .11])
    edge = (ndimage.distance_transform_edt(I != 0) <= max(1.5, H / 160))[M]   # the silhouette band against the fog, 1-2 px
    cap = np.where(edge, lb[M] - 42, lr - 28)   # local fog value only along the silhouette (no patchy interior): a found edge
    light_subj = ls >= lr - 5
    over = (Ls > cap) & (cap > 40) & (edge | (not light_subj))
    k = np.clip(cap[over] / np.maximum(Ls[over], 1), np.where(edge[over], .55, .7), 1)
    S[over] *= k[:, None]
    if f >= 1 and not over.any() and pre is None:
        return
    A[M] = np.clip(S, 0, 255)
    cv.px = A.tolist()
    trace.append("skies: fog value plan - subject %.0f -> %.0f against fog %.0f, %d px pulled under the local fog"
                 % (ls, ls * f, lr, int(over.sum())))


def light_hook(scene, L, trace):
    """rule (sk_dawn): dawn is its own light, not a sunset - a pale cool-pink key and lilac fill. Only the HUE changes:
    the key strength / ambient stay, so terrain keeps its lit / shadow split (critic6: a softer dawn flattened Q7)"""
    if not on("sk_dawn") or scene.get("time") != "sunset":
        return
    from .scenes import _dawn
    if not _dawn(scene):
        return
    L.key = (1.0, 214 / 255, 172 / 255)   # Light keeps key in 0..1: a low peach-gold key (warm lit planes)
    L.sky = (150, 150, 210)                # cool lilac fill: lit vs shadow differ in temperature AND value
    L.ambient = min(L.ambient, .32)        # crisp early light: shadows a step deeper than the sunset's
    L.ground_tint = (.9, .84, .86)
    L.rim_col = (255, 222, 190)   # read by formlight.sun_rim: a pale gold rim, not the sunset's amber
    trace.append("skies: dawn light (peach key, lilac fill, deeper shadows)")


def storm_plan(cv, scene, insts, trace):
    """rule (sk_storm): a storm is keyed LOW - the dark sky is not the only dark thing: the ground under it loses
    a quarter of its value and much of its saturation (no sunny orange fields under a thunderhead), things standing
    in it a little less; the light break on the horizon and the lightning stay the lightest values"""
    if cv.ss != 1 or not on("sk_storm") or scene.get("style") or scene.get("time") == "night":
        return
    from .scenes import INDOOR
    if scene["place"] in INDOOR:
        return
    kind = cloud_kind(scene, False)
    rain = kind != "storm" and scene.get("weather") == "rain" and scene.get("weather_src") != "mood" and on("sk_rain")
    if kind != "storm" and not rain:
        return
    A = np.asarray(cv.px, float)
    I = np.asarray(cv.ids, np.int64)
    H, W = I.shape
    y0 = int(getattr(cv, "y0", H * .5) or H * .5)
    idc = getattr(cv, "id_concept", {}) or {}
    from .atmos import EMISSIVE
    emis = [k for k, c in idc.items() if c in EMISSIVE or "lightning" in str(c)]
    g = A @ np.array([.3, .59, .11])
    rows = np.arange(H)[:, None] >= y0
    ground = rows & (I == 0)
    obj = (I != 0) & ~np.isin(I, emis)
    bright = g > 235   # lightning, foam, splash crowns keep their light
    gk = ((ground & ~bright, .74, .62), (obj & ~bright, .88, .8)) if not rain else \
        ((ground & ~bright, .86, .72), (obj & ~bright, .95, .9))   # rain: wet, grey light - milder than a storm
    for m, k, sat in gk:
        S = A[m]
        gg = g[m][:, None]
        A[m] = (gg + (S - gg) * sat) * k
    cv.px = A.tolist()
    trace.append("skies: %s value plan (ground darker + desaturated)" % ("rain" if rain else "storm"))


def plan(cv, scene, insts, trace):
    """the weather value plans, after the mood grade (compose.finish hook)"""
    fog_plan(cv, scene, insts, trace)
    storm_plan(cv, scene, insts, trace)
    from . import nature as _nat   # wave 19 (nature, nt_surf): a storm coast = dark rock under the subject + white surf
    if _nat.on("nt_surf"):
        _nat.storm_coast(cv, getattr(cv, "_ctx", None) or _ctx_of(cv), scene, insts, trace)


class _ctx_of:
    """the bits of the compose context storm_coast reads, rebuilt from the canvas (skies.plan gets no ctx)"""
    def __init__(self, cv):
        self.L = cv.light
        self.sun = cv.sun
        self.y0 = cv.y0


# ------------------------------------------------------------------ explicit light words beat defaults
_DAYSKY = re.compile(r"\b(clear|blue|bright|sunny|cloudless|summer) (blue )?sk(y|ies)\b|\b(sunny|clear|bright) (day|morning|afternoon)\b"
                     r"|\bbroad daylight\b|\bmidday\b|\bhigh noon\b")
_RAINWEAR = re.compile(r"\b(raincoats?|rain ?coats?|rain jackets?|rain boots|rainboots|galoshes|wellies|wellingtons|sou'?westers?)\b")
_SKYPLACE = re.compile(r"\b(under|beneath|against|below) (a |an |the )?([a-z]+ ){0,2}sk(y|ies)\b")


def words(scene, trace):
    """rule (sk_prec): explicit light words pin the scene before the seed's variation picks anything.
    "under a clear blue sky" / "a sunny day" / "midday" = day (variation used to make one in four a sunset); a sky
    named as the backdrop of another place ("a meadow under a blue sky") keeps that place (the parser set place=sky)."""
    if not on("sk_prec"):
        return
    text = (scene.get("text") or "").lower()
    if not text:
        return
    said = " ".join(trace)
    m_c = re.search(r"\b(storm|stormy|thunder|thunderstorm|rain|dark|grey|gray|heavy|black)\s+clouds?\b", text)
    if m_c:
        # rule: "storm clouds" / "dark clouds" drawn as things are the storm's colour, not white cartoon puffs
        for e in scene.get("entities", []):
            if e.get("concept") == "cloud" and not e.get("color_explicit") and not e.get("color"):
                e["color"], e["shade"] = "gray", (.5 if m_c.group(1) in ("storm", "stormy", "thunder", "thunderstorm", "black") else .7)
                trace.append("skies: '%s' -> the clouds are dark grey" % m_c.group(0))
    from .scenes import INDOOR
    if _EXP.get("sk_rainwear", "0") == "1" and not scene.get("weather") and _RAINWEAR.search(text) and scene.get("place") not in INDOOR \
            and not re.search(r"\b(sunny|sunshine|clear|dry|indoors|inside)\b", text):
        # (off by default, lead 21:2x: a raincoat with no weather word stays a clear day - the yellow coat needs the sky)
        scene["weather"], scene["weather_src"] = "rain", "implied"
        trace.append("skies: '%s' -> setting weather=rain (rain gear implies rain)" % _RAINWEAR.search(text).group(0))
    m_ = re.search(r"\b(daybreak|sunup|first light|crack of dawn|break of day)\b", text)
    if m_ and "time=" not in said:
        scene["time"], scene["_dawn"] = "sunset", True
        trace.append("skies: '%s' -> setting time=sunset (dawn light)" % m_.group(0))
        said += " time="
    if _DAYSKY.search(text) and "time=" not in said:
        scene["time"] = "day"
        scene["_sk_summer"] = True   # read by variation: a named blue / sunny sky is not the seed's autumn either
        trace.append("skies: '%s' -> setting time=day (explicit light word)" % _DAYSKY.search(text).group(0))
    if scene.get("place") == "sky" and _SKYPLACE.search(text):
        from .understanding import SETTINGS
        prev = [SETTINGS[t][1] for t in re.findall(r"[a-z]+", text[:_SKYPLACE.search(text).start()])
                if t in SETTINGS and SETTINGS[t][0] == "place" and SETTINGS[t][1] != "sky"]
        if prev:
            scene["place"] = prev[-1]
            trace.append("skies: the sky is the backdrop of the %s, not the place" % prev[-1])


# ------------------------------------------------------------------ fog planes
FOG_PLACES = {"field", "farm", "park", "meadow", "mountains", "swamp", None}


def _tree_mask(H, W, items):
    """union of round crowns on short trunks: items = [(x, base_y, height, width, kind)]"""
    yy, xx = np.mgrid[0:H, 0:W].astype(float) + .5
    m = np.zeros((H, W), bool)
    for x, by, h, w, kind in items:
        if kind == "poplar":
            m |= ((xx - x) / (w * .5)) ** 2 + ((yy - (by - h * .55)) / (h * .5)) ** 2 < 1
        else:
            # an irregular crown: a big mass + 4-7 jittered puffs (no two trees the same lollipop)
            rs_ = np.random.RandomState(int(abs(x) * 7 + by * 13) % 100000)
            pts = [(0, .62, .4)] + [(rs_.uniform(-.38, .38), rs_.uniform(.45, .88), rs_.uniform(.2, .32))
                                    for _ in range(rs_.randint(4, 8))]
            for dx, dy, r in pts:
                m |= ((xx - (x + dx * w)) ** 2 + ((yy - (by - dy * h)) * 1.15) ** 2) < (r * w) ** 2
        tw = max(1.0, w * (.05 if w > W * .2 else .07))
        m |= (np.abs(xx - x) < tw) & (yy > by - h * .3) & (yy < by)
    return m


def fog_planes(A, I, cv, ctx, scene, rng, trace):
    """rule (sk_fogplanes): fog is shown by what it swallows. An open foggy view gets three planes of trees, each a
    single flat value stepping out of the fog: a pale far tree line on the horizon, a few mid-distance trees a step
    darker, and one near tree at the frame edge, darker still (never as dark as the subject). Only on background
    pixels, so they stand behind every object. Before: a foggy field was an empty grey frame."""
    if cv.ss != 1 or not on("sk_fogplanes") or scene.get("style"):
        return
    if scene.get("weather") != "fog" or not (_toks(scene) & FOGGY) or scene.get("place") not in FOG_PLACES:
        return
    if scene.get("weather_src") == "mood":
        return
    H, W = I.shape
    y0 = float(ctx.y0)
    if y0 < H * .25 or y0 > H * .85:
        return
    t = scene["time"]
    fc = np.array((205, 210, 216) if t == "day" else (225, 200, 190) if t == "sunset" else (70, 78, 104), float)
    dark = np.array((52, 64, 60) if t != "night" else (22, 26, 40), float)
    bg = I == 0
    # where the subject stands: keep the near tree on the other side
    xs = np.nonzero((I != 0).any(0))[0]
    sub_x = float(xs.mean()) if len(xs) else W / 2
    planes = []
    # far tree line: a continuous bumpy band
    far = []
    x = -rng.uniform(0, W * .05)
    while x < W * 1.05:
        w = W * rng.uniform(.05, .09)
        far.append((x, y0 + H * .004, H * rng.uniform(.035, .06), w, rng.choice(["round", "round", "poplar"])))
        x += w * rng.uniform(.55, .8)
    planes.append((far, .8))
    # mid trees: a few groups with gaps
    mid = []
    for _ in range(rng.randint(2, 4)):
        gx = rng.uniform(.05, .95) * W
        by = y0 + (H - y0) * rng.uniform(.04, .1)
        for k in range(rng.randint(1, 3)):
            mid.append((gx + k * W * .05, by, H * rng.uniform(.1, .15), W * rng.uniform(.07, .1), rng.choice(["round", "poplar"])))
    planes.append((mid, .6))
    # near tree at the edge away from the subject
    side = 1 if sub_x < W / 2 else -1
    nx = W / 2 + side * W * rng.uniform(.35, .4)
    # rule: no tangent with the subject - the near tree only where its crown clears the subject's box by a margin
    sub = np.nonzero((I != 0).any(0))[0]
    if not len(sub) or nx + W * .16 < sub.min() - W * .04 or nx - W * .16 > sub.max() + W * .04:
        planes.append(([(nx, y0 + (H - y0) * .3, H * .46, W * .24, "round")], .48))
    n = 0

    def grounded(it):
        # rule: a tree whose foot is hidden behind an object (a bridge, a horse) would float as a grey puff: skip it
        x, by, h = int(min(W - 1, max(0, it[0]))), int(min(H - 1, it[1] - 1)), it[2]
        foot = I[max(0, by - max(2, int(h * .25))):by + 1, max(0, x - 1):x + 2]
        return foot.size and (foot == 0).mean() > .8
    for items, f in planes:
        items = [it for it in items if grounded(it)]
        if not items:
            continue
        m = _tree_mask(H, W, items) & bg
        col = dark + (fc - dark) * f
        A[m] = col
        n += int(m.sum())
    if scene.get("place") in ("farm", "field", "meadow", None) and on("sk_fogfence"):
        n += _fog_fence(A, I, bg, y0, fc, dark, sub_x, rng)
    trace.append("skies: fog planes - far tree line, %d mid trees, near tree, fence (flat values stepping out of the fog)" % len(mid))


def _fog_fence(A, I, bg, y0, fc, dark, sub_x, rng):
    """rule (sk_fogfence): a fence line running from the near corner into the fog - each post a step lighter than the
    one before it, until the last ones are barely there: the classic painter's cue for distance in fog"""
    H, W = I.shape
    side = 1 if sub_x < W / 2 else -1
    x_near, y_near = W / 2 + side * W * .47, H * .97
    x_far, y_far = W / 2 + side * W * rng.uniform(.0, .15), y0 + H * .01
    npost = 10
    n = 0
    prev = None
    for k in range(npost):
        zmax = 1 + 1.4 * (npost - 1)
        t = (1 - 1 / (1 + 1.4 * k)) / (1 - 1 / zmax)   # posts evenly spaced in depth: wide gaps near, bunched far
        x = x_near + (x_far - x_near) * t
        y = y_near + (y_far - y_near) * t
        sc = 1 / (1 + 1.4 * k) * .85 + .15 * (1 - t)
        ph, pw = H * .3 * sc, max(1.0, W * .022 * sc)
        f = .3 + .62 * t
        col = dark + (fc - dark) * f
        y0p, y1p = int(max(0, y - ph)), int(min(H, y + 1))
        x0p, x1p = int(max(0, x - pw / 2)), int(min(W, x + pw / 2 + 1))
        blk = bg[y0p:y1p, x0p:x1p]
        A[y0p:y1p, x0p:x1p][blk] = col
        n += int(blk.sum())
        if prev is not None:
            # two rails to the previous post
            px, py, pph, pcol = prev
            for rh in (.35, .7):
                steps = int(abs(x - px)) + 2
                for j in range(steps):
                    u_ = j / max(1, steps - 1)
                    xx = int(px + (x - px) * u_)
                    yy = int((py - pph * rh) + ((y - ph * rh) - (py - pph * rh)) * u_)
                    if 0 <= xx < W and 0 <= yy < H and bg[yy, xx]:
                        A[yy, xx] = pcol + (col - pcol) * u_
                        n += 1
        prev = (x, y, ph, col)
    return n
