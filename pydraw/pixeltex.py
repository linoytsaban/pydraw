"""Readable drawn background textures for the pixel renderer (pixel art draws texture as countable marks, not noise).

Rules (all only for the pixel renderer, cv.ss == 1; knob PYDRAW_EXP tex=0 restores the noise textures,
or per texture: tuft=0, ripple=0, plank=0, bloom=0):
  tuft    grass = a clean banded ground with drawn tufts ('v' / 'w' blade clumps, lighter tips) gathered in patches,
          bigger and sparser toward the viewer, single dark dots near the horizon
  bloom   flowers in the grass = small clusters (a 5-px plus with a yellow eye near, 2 px far), never 1 px specks
  ripple  water = flat depth bands with horizontal ripple dashes: a light dash over a dark one, lengths growing toward
          the viewer, densest in the sun's reflection column
  plank   wood (table tops, floors) = boards with straight seams and a few short grain strokes per board, not fbm streaks
Every mark is drawn only on background pixels (object ids 0), so nothing paints over a subject.
"""
import math
from .pixelcraft import on as _on


def active(cv, name=None):
    if getattr(cv, "ss", 2) != 1 or not _on("tex"):
        return False
    return name is None or _on(name)


def _put(cv, x, y, c):
    x, y = int(x), int(y)
    if 0 <= x < cv.w and 0 <= y < cv.h and not cv.ids[y][x]:
        p = cv.px[y][x]
        p[0], p[1], p[2] = c[0], c[1], c[2]
        # drawn marks are deliberate: the speck/cluster cleanup in pixelart.finish leaves them alone
        keep = getattr(cv, "tex_keep", None)
        if keep is None:
            keep = cv.tex_keep = set()
        keep.add((y, x))


def _get(cv, x, y):
    x, y = min(cv.w - 1, max(0, int(x))), min(cv.h - 1, max(0, int(y)))
    return cv.px[y][x]


def _dark(c, k=.74):
    # darker and a little cooler/greener-blue (hue-shifted shade, not grey)
    return (c[0] * k * .92, c[1] * k, c[2] * k * 1.08 + 4)


def _light(c, k=1.16):
    return (min(255, c[0] * k + 10), min(255, c[1] * k + 8), min(255, c[2] * k * .9))


# tuft shapes: (dx, dy, tone) with tone 0 = dark blade, 1 = light tip; base at (0, 0), y up is negative
TUFT_S = [(-1, 0, 0), (0, -1, 1), (1, 0, 0)]                                  # small 'v'
TUFT_M = [(-1, 0, 0), (-1, -1, 1), (0, 0, 0), (1, 0, 0), (1, -1, 0), (2, -2, 1)]  # 'w' leaning
TUFT_L = [(-2, 0, 0), (-2, -1, 0), (-3, -2, 1), (-1, 0, 0), (0, 0, 0), (0, -1, 0), (0, -2, 0), (0, -3, 1),
          (1, 0, 0), (2, 0, 0), (2, -1, 0), (3, -2, 1)]                      # three-blade clump
TUFT_XL = [(-3, 0, 0), (-3, -1, 0), (-4, -2, 0), (-4, -3, 1), (-2, 0, 0), (-1, 0, 0), (-1, -1, 0), (-1, -2, 0),
           (-2, -3, 0), (-2, -4, 1), (0, 0, 0), (0, -1, 0), (0, -2, 0), (0, -3, 0), (1, -4, 0), (1, -5, 1),
           (1, 0, 0), (2, 0, 0), (2, -1, 0), (3, -2, 0), (3, -3, 1), (3, 0, 0)]  # near clump, five blades


def grass(cv, ctx, scene, rng, trace, density=1.0):
    """rule (tuft): drawn grass tufts in patches over a clean banded ground."""
    from .atmos import snowy, on as _aon
    if _aon("snowground") and snowy(scene):
        return   # rule (night pixel round 3): snow covers the grass
    if scene.get("crop") or scene.get("setting2") == "garden":
        return   # wave 13 (world): crop rows / a mown garden lawn cover the ground
    from .shading import fbm
    W, H, y0 = cv.w, cv.h, ctx.y0
    u = H / 128.0
    n = 0
    y = y0 + 2
    if scene.get("lake") and getattr(ctx, "water_rows", None):
        y = ctx.water_rows[1] + 2   # wave 13 (world): no grass on the lake
    seed = rng.randint(0, 999)
    while y < H:
        t = (y - y0) / max(1, H - y0)
        step_y = max(2.0, (1.5 + 4 * t) * u)
        step_x = max(4.0, (3 + 6 * t) * u) / density
        x = rng.uniform(0, step_x)
        while x < W:
            # rule: tufts gather in clumps (low-frequency mask) with bare ground between; none near the horizon,
            # where the depth bands alone read as distant grass
            m = fbm(x * .03 * 128 / W / (t + .4), y * .08 * 128 / H / (t + .4), seed)
            if t > .12 and m > .5 and rng.random() < .85:
                jx, jy = x + rng.uniform(-.4, .4) * step_x, y + rng.uniform(-.3, .3) * step_y
                base = _get(cv, jx, jy)
                dk, lt = _dark(base, .7), _light(base, 1.28)
                if t < .3:
                    shape = TUFT_S
                elif t < .55 or rng.random() < .4:
                    shape = TUFT_M
                elif t < .8:
                    shape = TUFT_L
                else:
                    shape = TUFT_XL if rng.random() < .6 else TUFT_L
                flip = -1 if rng.random() < .5 else 1
                for dx, dy, tone in shape:
                    _put(cv, jx + dx * flip, jy + dy, lt if tone else dk)
                n += 1
            x += step_x
        y += step_y
    trace.append("pixeltex: %d grass tufts in patches" % n)


def flowers(cv, ctx, scene, rng, trace, pal, count, y_from=.3):
    """rule (bloom): a flower is a little cluster - a plus of petals with a yellow eye near, two pixels far."""
    from .atmos import snowy, on as _aon
    if _aon("snowground") and snowy(scene) and scene.get("place") not in ("snow",):
        return
    if scene.get("crop") or scene.get("setting2") == "garden":
        return
    W, H, y0 = cv.w, cv.h, ctx.y0
    L = ctx.L
    n = 0
    if scene.get("lake") and getattr(ctx, "water_rows", None):
        y_from = max(y_from, (ctx.water_rows[1] + 2 - y0) / max(1, H - y0))   # wave 13 (world): no flowers on the lake
    for _ in range(count):
        fx, fy = rng.uniform(0, W), rng.uniform(y0 + (H - y0) * y_from, H - 2)
        t = (fy - y0) / max(1, H - y0)
        col = L.ground(rng.choice(pal))
        eye = L.ground((250, 210, 70)) if col[2] > 120 or col[0] < 200 else L.ground((250, 245, 235))
        stem = _dark(_get(cv, fx, fy + 2), .7)
        if t > .55:
            for dx, dy in ((0, -1), (-1, 0), (1, 0), (0, 1)):
                _put(cv, fx + dx, fy + dy, col)
            _put(cv, fx, fy, eye)
            _put(cv, fx, fy + 2, stem)
        else:
            _put(cv, fx, fy, col)
            _put(cv, fx + 1, fy, col)
            _put(cv, fx, fy + 1, stem)
        n += 1
    trace.append("pixeltex: %d flowers as small clusters" % n)


def ripples(cv, ctx, scene, rng, trace, y_top, y_bot, glint_col, count):
    """rule (ripple): horizontal ripple dashes - light dash with a darker dash under it, longer toward the
    viewer; half of them in the sun's reflection column."""
    W, H, y0 = cv.w, cv.h, ctx.y0
    u = H / 128.0
    sx = ctx.sun[0]
    n = 0
    for _ in range(count):
        wy = rng.uniform(y_top + 1, y_bot - 1)
        t = (wy - y0) / max(1, H - y0)
        ln = max(1, int(rng.uniform(1.5, 3) * (1 + 4 * t) * u))
        wx = rng.gauss(sx, W * .08) if rng.random() < .45 else rng.uniform(0, W)
        base = _get(cv, wx, wy)
        lt = tuple(base[i] + (glint_col[i] - base[i]) * .55 for i in range(3))
        dk = _dark(base, .82)
        for k in range(ln):
            _put(cv, wx + k, wy, lt)
        if t > .25:
            for k in range(max(1, ln - 2)):
                _put(cv, wx + 1 + k, wy + 1, dk)
        n += 1
    trace.append("pixeltex: %d ripple dashes" % n)


def sand_marks(cv, ctx, scene, rng, trace, y_top, count):
    """rule (sand): wind ripples on sand = short curved darker dashes (a lit pixel above each), sparse, longer toward
    the viewer, plus a few two-pixel shells/pebbles"""
    W, H, y0 = cv.w, cv.h, ctx.y0
    u = H / 128.0
    n = 0
    for _ in range(count):
        wy = rng.uniform(y_top + 3 * u, H - 1)
        t = (wy - y0) / max(1, H - y0)
        ln = max(2, int(rng.uniform(2, 4) * (1 + 2.5 * t) * u))
        wx = rng.uniform(-4, W)
        base = _get(cv, wx, wy)
        dk, lt = _dark(base, .86), _light(base, 1.06)
        for k in range(ln):
            # a gentle arc: ends a pixel lower than the middle
            yy = wy + (1 if (k < ln * .2 or k > ln * .8) else 0)
            _put(cv, wx + k, yy, dk)
            if ln * .3 < k < ln * .7:
                _put(cv, wx + k, yy - 1, lt)
        n += 1
    for _ in range(count // 4):
        wx, wy = rng.uniform(0, W), rng.uniform(y_top + 4 * u, H - 1)
        c = (236, 226, 214) if rng.random() < .5 else _dark(_get(cv, wx, wy), .7)
        _put(cv, wx, wy, c)
        _put(cv, wx + 1, wy, c)
    trace.append("pixeltex: %d sand ripples + shells" % n)


def wood_tone(board, frac_x, along, seam):
    """rule (plank): a board's tone = its own flat value + a few short darker grain strokes; seams are a line."""
    if seam:
        return .8
    v = .9 + .06 * ((board * 5) % 3) / 2
    # a few short grain strokes per board: hashed positions along the board
    h = math.sin(board * 12.9898 + math.floor(along) * 78.233) * 43758.5453
    h -= math.floor(h)
    if h > .82 and abs(frac_x - (.25 + .5 * ((h * 7) % 1))) < .045:
        v *= .9
    return v
