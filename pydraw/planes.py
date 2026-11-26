"""Depth planes (wave 13, director lane), drawn by the composer around the objects:

- midplane(): a middle plane - a few small bushes / rocks between the subject and the horizon, sized by perspective and
  paler / bluer with distance (atmospheric perspective). Drawn after the setting and before the objects, so the objects
  overlap them (depth by overlap). Never a thing the prompt names. Knob midplane=0.
- foreground(): the nearest plane - grass blades / reeds / dune grass rising from a bottom corner and a branch from a top
  corner, on the open side of the frame (away from the subject's mass and the sun), never over any object. Darker and
  cooler than the ground (in shadow, no haze) with one lit edge. Its pixels join ctx.near_bg (fog / haze passes skip
  them). Knob fgframe=0.
Only for pictures the director framed (scene["_director"], the 2D renderers) and only outdoors in open country.
"""
import math
import random as _random

from .director import on

FG_PLACES = {"field": "meadow", "park": "meadow", "farm": "meadow", "mountains": "meadow", "savanna": "dry",
             "forest": "wood", "jungle": "wood", "swamp": "reeds", "water": "reeds"}
# (critic5: no dark grass tuft on snow or sand - the foreground must belong to the ground it grows from)
MID_PLACES = {"field", "park", "mountains", "savanna", "snow", "desert", "farm"}
TREEY = {"forest", "jungle", "park"}


def _rng(scene, salt):
    import zlib
    return _random.Random(zlib.crc32(("%s|%s" % (scene.get("text", ""), salt)).encode()))


def _mix(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)


def _sample_bg(cv, y, x0=0, x1=None):
    """median background colour of row y (ids == 0)"""
    x1 = cv.w if x1 is None else x1
    y = max(0, min(cv.h - 1, int(y)))
    cs = [cv.px[y][x] for x in range(max(0, int(x0)), min(cv.w, int(x1))) if cv.ids[y][x] == 0]
    if not cs:
        cs = [cv.px[y][x] for x in range(cv.w)]
    cs = sorted(cs, key=lambda p: p[0] * .3 + p[1] * .59 + p[2] * .11)
    p = cs[len(cs) // 2]
    return (p[0], p[1], p[2])


def _boxes(insts, pad=0.0):
    out = []
    for it in insts:
        if hasattr(it, "x") and hasattr(it, "h"):
            out.append((it.x - it.w / 2 - pad, it.y - it.h - pad, it.x + it.w / 2 + pad, it.y + pad))
    return out


def _hits(b, boxes):
    return any(not (b[2] < o[0] or b[0] > o[2] or b[3] < o[1] or b[1] > o[3]) for o in boxes)


def _fg_palette(cv, ctx, scene, kind):
    """foreground = the nearest plane: darker and a little cooler than the ground it stands on (in shadow / backlit,
    no haze), with a lit edge in the key light's colour"""
    H = cv.h
    g = _sample_bg(cv, H - 2)
    if kind == "snow":
        g = (150, 160, 175)
    if kind in ("dry", "dune"):
        g = _mix(g, (150, 130, 70), .4)
    if kind in ("meadow", "wood", "reeds"):
        g = _mix(g, (60, 120, 50), .35)
    if ctx.time == "night":
        dark = _mix((g[0] * .18, g[1] * .2, g[2] * .26), (8, 10, 22), .5)
        mid = _mix(dark, (40, 50, 80), .25)
        lit = _mix(mid, (120, 140, 190), .25)
    else:
        dark = _mix((g[0] * .36, g[1] * .4, g[2] * .45), (20, 24, 48), .28)
        if ctx.time == "sunset":
            dark = _mix(dark, (45, 20, 40), .35)
        mid = _mix(dark, g, .3)
        key = tuple(min(255, k * 255) for k in ctx.L.key)
        lit = _mix(_mix(dark, g, .65), key, .25)
    return dark, mid, lit


def _blade(cv, bx, yb, h, bw, bend, col):
    pts_l, pts_r = [], []
    for k in range(7):
        t = k / 6.0
        x = bx + bend * t * t
        y = yb - h * t
        hw = bw / 2 * (1 - t) ** .8
        pts_l.append((x - hw, y))
        pts_r.append((x + hw, y))
    cv.poly(pts_l + pts_r[::-1], col)


def _grass_clump(cv, xc, yb, height, width, pal, rng, lean, u, kind):
    dark, mid, lit = pal
    n = max(8, int(width / (1.1 * u)))
    blades = []
    for i in range(n):
        f = rng.uniform(-1, 1)
        bx = xc + f * width / 2
        h = height * rng.uniform(.5, 1.0) * (1 - .45 * abs(f))
        bend = (lean * rng.uniform(.15, .5) + rng.uniform(-.15, .15)) * h
        if kind == "reeds":
            bend *= .35
        blades.append((rng.random(), bx, h, rng.uniform(2.4, 3.6) * u, bend))
    blades.sort()
    for r, bx, h, bw, bend in blades:
        _blade(cv, bx, yb + 2 * u, h, bw, bend, mid if r < .4 else dark)
        if r > .75:   # rule: a few blades catch the light on one edge (one lit band, pixel-art style)
            _blade(cv, bx + bw * .25, yb + 2 * u, h * .96, bw * .35, bend, lit)
    if kind == "reeds":   # cattail heads on the tallest reeds
        for r, bx, h, bw, bend in sorted(blades, key=lambda b: -b[2])[:3]:
            cv.capsule(bx + bend * .92, yb - h * .9, bx + bend * .97, yb - h * .78, 1.6 * u, _mix(dark, (90, 55, 30), .5))
    if kind == "dry":   # seed heads on the dry stalks
        for r, bx, h, bw, bend in blades[::3]:
            cv.ellipse(bx + bend, yb - h + u, 1.1 * u, 2.2 * u, lit)


def _branch(cv, side, pal, rng, u, W, H, kind, reach, droop, night, snowy):
    """a branch entering from a top corner, the classic frame within the frame: a pine bough (saw-tooth needle fringe,
    snow along the top when snowy) or a leafy bough (overlapping leaf clumps, densest at the corner)"""
    dark, mid, lit = pal
    d = 1 if side == 0 else -1
    sx = -W * .06 if side == 0 else W * 1.06
    sy = H * rng.uniform(.0, .05)
    ex = (W * reach) if side == 0 else (W * (1 - reach))
    ey = sy + H * droop
    N = 12
    pts = []
    for k in range(N + 1):
        t = k / float(N)
        pts.append((sx + (ex - sx) * t, sy + (ey - sy) * t * t + H * .05 * math.sin(t * math.pi)))
    wood = _mix(dark, (40, 28, 26), .4)
    for k in range(N):
        cv.capsule(pts[k][0], pts[k][1], pts[k + 1][0], pts[k + 1][1], (2.6 - 1.8 * k / N) * u, wood)
    if kind == "pine":
        # needles: short strokes angled down and outward from both sides of the bough, shorter toward the tip
        for k in range(1, N + 1):
            x, y = pts[k]
            ln = (8.5 - 5 * k / N) * u
            for j in range(-3, 4):
                a = .5 + .16 * j
                cv.capsule(x + j * .6 * u * d, y, x + j * .6 * u * d + d * ln * math.sin(a) * .5, y + ln * math.cos(a),
                           .8 * u, dark if (j + k) % 3 else mid)
            cv.capsule(x, y, x - d * ln * .35, y - ln * .5, .7 * u, mid)
            cv.capsule(x, y - .5 * u, x + d * ln * .3, y - ln * .45, .6 * u, lit)
        if snowy:
            for k in range(1, N + 1, 1):
                x, y = pts[k]
                cv.ellipse(x, y - 1.6 * u, (3.4 - 2 * k / N) * u, 1.3 * u, (236, 240, 250) if not night else (150, 165, 200))
        return
    clusters = []
    for k in range(0, N + 1):
        x, y = pts[k]
        rr = (11 - 6 * k / N) * u
        for j in range(2):
            clusters.append((x + rng.uniform(-.4, .4) * rr, y + rng.uniform(-.2, .7) * rr, rr * rng.uniform(.7, 1.0)))
    for x, y, r in clusters:
        cv.ellipse(x, y, r, r * .75, dark)
    for x, y, r in clusters[::2]:
        cv.ellipse(x - d * .2 * r, y - r * .35, r * .62, r * .42, mid)
    for x, y, r in clusters[::3]:
        cv.ellipse(x - d * .3 * r, y - r * .5, r * .3, r * .2, lit)


def _ev_on(name):
    import os
    ev = dict(kv.split("=") for kv in os.environ.get("PYDRAW_EXP", "").split(",") if "=" in kv)
    return ev.get(name, "0") != "0"   # off unless asked (PYDRAW_EXP fgbranch=1): the branch read as a dark cloud


def _framed(scene):
    return scene.get("_director") and not scene.get("style") and scene.get("shot") not in ("close", "still", "none", None)


def foreground(cv, ctx, scene, insts, trace):
    if not on("fgframe") or not _framed(scene):
        return
    kind = FG_PLACES.get(scene.get("place"))
    if kind is None:
        return
    # rule: a foreground frame on every picture would be the new template: wide shots usually get one, other
    # shots one seed in three, and never when the subject already fills the frame
    import zlib
    seed = (scene.get("_director") or {}).get("seed", 0) if isinstance(scene.get("_director"), dict) else 0
    roll = (zlib.crc32(scene.get("text", "").encode()) + seed * 7) % 6
    if scene.get("shot") != "wide" and (roll >= 1 or scene.get("_hero")):
        return   # (critic5: a close / hero shot is already full; medium shots 1 seed in 6)
    from .atmos import snowy as _snowy
    if _snowy(scene):
        return
    if scene.get("shot") == "wide" and roll >= 5:
        return
    W, H = cv.w, cv.h
    u = H / 128.0
    rng = _rng(scene, "fg")
    placed = [it for it in insts if hasattr(it, "x") and hasattr(it, "h")]
    if not placed:
        return
    boxes = _boxes(placed, pad=2 * u)
    sun = getattr(ctx, "sun", None)
    if sun:
        boxes.append((sun[0] - H * .12, sun[1] - H * .12, sun[0] + H * .12, sun[1] + H * .12))
    m = sum(it.w * it.h for it in placed) or 1
    cx = sum(it.x * it.w * it.h for it in placed) / m
    open_side = 1 if cx < W / 2 else 0   # 0 = the left edge is the open one
    if abs(cx - W / 2) < W * .12 or roll % 2:
        open_side = (roll // 2) % 2 if abs(cx - W / 2) < W * .12 else 1 - open_side   # (critic5: not always the same corner)
    pal = _fg_palette(cv, ctx, scene, kind)
    cv.cur_id = -9
    did = []
    # bottom corner: a clump of blades on the open side, sized to stay clear of everything
    for k in (1.0, .82, .66, .52):
        hgt = H * rng.uniform(.24, .34) * k
        wid = W * rng.uniform(.3, .38) * k
        xc = (wid * .12) if open_side == 0 else (W - wid * .12)
        if not _hits((xc - wid * .55, H - hgt, xc + wid * .55, H), boxes):
            _grass_clump(cv, xc, H, hgt, wid, pal, rng, (1 if open_side == 0 else -1) * .8, u, kind)
            did.append("%s %s" % ({"dune": "dune grass", "reeds": "reeds", "dry": "dry grass", "snow": "frosted grass"}.get(kind, "grass"),
                                   "left" if open_side == 0 else "right"))
            break
    # top corner: a branch (wooded places always, open country sometimes), on the side away from the sun
    want_branch = on("fgbranch") and _ev_on("fgbranch") and (kind == "wood" or scene.get("place") in TREEY) \
        and getattr(ctx, "near_bg", None) is None
    if want_branch:
        bside = 0 if (sun and sun[0] > W / 2) else 1
        for k in (1.0, .8, .65):
            reach, droop = rng.uniform(.34, .46) * k, rng.uniform(.08, .14) * k
            b = (0, 0, W * reach + 8 * u, H * (droop + .16)) if bside == 0 else (W * (1 - reach) - 8 * u, 0, W, H * (droop + .16))
            if not _hits(b, boxes):
                pine = scene.get("place") == "forest" or kind == "snow"
                from .atmos import snowy as _snowy
                _branch(cv, bside, pal, rng, u, W, H, "pine" if pine else "leaf", reach, droop, ctx.time == "night", _snowy(scene))
                did.append("branch %s" % ("left" if bside == 0 else "right"))
                break
    cv.cur_id = None
    if did:
        import numpy as _np
        I = _np.asarray(cv.ids)
        mask = I == -9
        old = getattr(ctx, "near_bg", None)
        ctx.near_bg = cv.near_bg = mask if old is None else (_np.asarray(old) | mask)
        ctx.fg_mask = cv.fg_mask = mask
        for row in cv.ids:
            for x, v in enumerate(row):
                if v == -9:
                    row[x] = 0
        trace.append("director: foreground plane - %s" % ", ".join(did))


def _bush(cv, x, yb, r, col, lit, rng, ldx):
    for j in range(5):
        ox, oy = rng.uniform(-.9, .9) * r, rng.uniform(-.5, .1) * r
        rr = r * rng.uniform(.45, .7)
        cv.ellipse(x + ox, yb - rr * .8 + oy, rr, rr * .8, col)
    for j in range(3):
        ox = rng.uniform(-.5, .5) * r + ldx * r * .25
        rr = r * rng.uniform(.25, .4)
        cv.ellipse(x + ox, yb - r * .95 + rng.uniform(-.1, .1) * r, rr, rr * .7, lit)


def _rock(cv, x, yb, r, col, lit, rng, ldx):
    pts = []
    for k in range(9):
        a = math.pi * k / 8
        rr = r * rng.uniform(.75, 1.0)
        pts.append((x - math.cos(a) * rr * 1.3, yb - math.sin(a) * rr * .8))
    cv.poly(pts + [(x + r * 1.3, yb + 1), (x - r * 1.3, yb + 1)], col)
    c = x + ldx * r * .2
    cv.poly([(c - r * .6, yb - r * .55), (c, yb - r * .8), (c + r * .6, yb - r * .5), (c, yb - r * .62)], lit)


def midplane(cv, ctx, scene, insts, trace):
    if not on("midplane") or not _framed(scene):
        return
    place = scene.get("place")
    if place not in MID_PLACES or ctx.time == "night" or scene.get("weather") == "fog":
        return   # (at night / in fog a mid plane is invisible or reads as a blob)
    names = {e.get("concept") for e in scene.get("entities", [])}
    if names & {"bush", "rock", "boulder", "stone", "shrub", "hedge"}:
        return
    W, H, y0 = cv.w, cv.h, ctx.y0
    u = H / 128.0
    rng = _rng(scene, "mid")
    snowy = place == "snow" or scene.get("season") == "winter"
    placed = [it for it in insts if hasattr(it, "x") and hasattr(it, "h") and it.pose != "flying"]
    hz = ctx.haze_color
    ldx = ctx.L.d[0]
    n = rng.choice((2, 3, 3))
    did, tries, spots = 0, 0, []
    while did < n and tries < 30:
        tries += 1
        t = rng.uniform(.08, .38)   # depth: 0 = horizon, 1 = bottom of the frame
        yb = y0 + (H - y0) * t
        r = max(1.5 * u, (yb - y0) * rng.uniform(.28, .42))
        x = rng.uniform(.06, .94) * W
        # rule: keep clear of the things' feet (no tangents behind legs) and of each other
        if any(abs(x - it.x) < it.w / 2 + r * 2 and it.y > yb - r for it in placed):
            continue
        if any(abs(x - sx) < (r + sr) * 2.5 for sx, sr in spots):
            continue
        spots.append((x, r))
        g = _sample_bg(cv, yb, x - r, x + r)
        rock = (place in ("desert", "mountains") and rng.random() < .6) or (place == "snow" and rng.random() < .4)
        haze = .28 * max(0.0, 1 - t / .45)
        if rock:
            base = (118, 110, 104) if place != "desert" else (170, 120, 80)
        else:
            base = (60, 108, 52) if not snowy else (70, 96, 80)
            if place in ("savanna", "desert"):
                base = (120, 118, 60)
            if scene.get("season") == "autumn":
                base = (160, 100, 40)
        base = ctx.L.ground(base)
        if ctx.time == "night":
            base = _mix(base, (20, 24, 44), .6)
        col = _mix(_mix(base, g, .2), hz, haze)
        if not rock:
            col = (col[0] * .82, col[1] * .86, col[2] * .9)   # a bush is darker than the lawn it stands on
        lit = _mix(_mix(col, (255, 245, 220), .22), hz, haze * .5)
        if ctx.time == "night":
            lit = _mix(col, (110, 130, 180), .2)
        (_rock if rock else _bush)(cv, x, yb, r, col, lit, rng, ldx)
        if snowy and not rock:
            cv.ellipse(x, yb - r * 1.05, r * .7, r * .25, _mix((235, 240, 250), hz, haze))
        did += 1
    if did:
        trace.append("director: mid plane - %d small rocks / bushes between subject and horizon (hazed with distance)" % did)


def separate(cv, scene, insts, trace):
    """(knob separate) figure-ground: a painter makes the subject read by its VALUE against what is right behind it.
    When the subject's median value is within ~30 levels of the background around it (a brown bear on a brown bank,
    a grey knight on a grey sky), the background next to the subject (not other objects, never the subject) is pushed
    away from the subject's value - darker behind a light subject, lighter behind a dark one - fading out over ~12%
    of the frame, at most ~16%. A wide soft falloff, not a sticker halo."""
    if not _ev_on("separate") or not on() or not scene.get("_director") or scene.get("style"):
        # (off by default: in pixel art the palette snap turns the soft falloff into stepped rings / a pink blob
        # behind a chimney - the "sticker halo" critic4 flagged; PYDRAW_EXP separate=1 to try it)
        return
    import numpy as np
    from scipy import ndimage
    oids = [getattr(it, "_oid", None) for it in insts if hasattr(it, "x") and it.ent == 0 and getattr(it, "_oid", None)]
    if not oids:
        return
    I = np.asarray(cv.ids)
    M = np.isin(I, oids)
    H, W = I.shape
    if M.sum() < H * W * .01:
        return
    A = np.asarray(cv.px, float)
    lum = A @ np.array([.3, .59, .11])
    dist = ndimage.distance_transform_edt(~M)
    ring = (dist > 0) & (dist < H * .04) & (I == 0)
    if ring.sum() < 20:
        return
    ls, lr = float(np.median(lum[M])), float(np.median(lum[ring]))
    gap = abs(ls - lr)
    if gap >= 30:
        return
    amt = min(.16, (30 - gap) / 30 * .16)
    fall = np.clip(1 - dist / (H * .12), 0, 1) ** 1.5 * ((I == 0) & (dist > 0))
    if ls >= lr:
        A2 = A * (1 - amt * fall)[..., None]
    else:
        A2 = A + (255 - A) * (amt * fall)[..., None]
    ys, xs = np.nonzero(fall)
    for y, x in zip(ys.tolist(), xs.tolist()):
        p = cv.px[y][x]
        p[0], p[1], p[2] = A2[y, x, 0], A2[y, x, 1], A2[y, x, 2]
    trace.append("director: figure-ground - subject value %.0f vs background %.0f -> background %s behind it (%.0f%%)"
                 % (ls, lr, "darkened" if ls >= lr else "lightened", amt * 100))
