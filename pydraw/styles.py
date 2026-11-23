"""Style rules from prompt words ("watercolor", "sketch", "black and white", "neon"...). Operate on finished pixels."""
import math, random
from .shading import fbm

SMOOTH_STYLES = {"watercolor", "oil", "sketch", "smooth", "comic", "pop"}


def lum(p):
    return .3 * p[0] + .59 * p[1] + .11 * p[2]


def each(px, fn):
    for y, row in enumerate(px):
        for x, p in enumerate(row):
            r, g, b = fn(x, y, p)
            p[0], p[1], p[2] = max(0, min(255, r)), max(0, min(255, g)), max(0, min(255, b))


def bw(px):
    def f(x, y, p):
        l = lum(p)
        l = 128 + (l - 128) * 1.15   # rule: monochrome gets a little extra contrast
        return l, l, l
    each(px, f)


def sepia(px):
    def f(x, y, p):
        l = lum(p) / 255
        return 40 + 205 * l ** .9, 28 + 175 * l, 15 + 120 * l ** 1.1
    each(px, f)


def pastel(px):
    def f(x, y, p):
        l = lum(p)
        return [l + (v - l) * .55 + (255 - (l + (v - l) * .55)) * .38 for v in p]
    each(px, f)


def neon(px):
    H, W = len(px), len(px[0])
    def f(x, y, p):
        l = lum(p)
        k = 1.8   # saturation boost
        c = [l + (v - l) * k for v in p]
        if l < 90:   # rule: shadows go deep violet-blue
            c = [c[0] * .6 + 18, c[1] * .45 + 6, c[2] * .8 + 40]
        return c
    each(px, f)
    # glow: bright saturated pixels bleed light into neighbours
    src = [[tuple(p) for p in row] for row in px]
    for y in range(H):
        for x in range(W):
            p = src[y][x]
            if max(p) > 200 and max(p) - min(p) > 90:
                for dx, dy in ((2, 0), (-2, 0), (0, 2), (0, -2), (1, 1), (-1, -1), (1, -1), (-1, 1)):
                    xx, yy = x + dx, y + dy
                    if 0 <= xx < W and 0 <= yy < H:
                        q = px[yy][xx]
                        for i in range(3):
                            q[i] = min(255, q[i] + p[i] * .12)


def blur(px, r=1):
    H, W = len(px), len(px[0])
    src = [[tuple(p) for p in row] for row in px]
    for y in range(H):
        for x in range(W):
            acc = [0, 0, 0]
            n = 0
            for yy in range(max(0, y - r), min(H, y + r + 1)):
                row = src[yy]
                for xx in range(max(0, x - r), min(W, x + r + 1)):
                    q = row[xx]
                    acc[0] += q[0]; acc[1] += q[1]; acc[2] += q[2]
                    n += 1
            p = px[y][x]
            p[0], p[1], p[2] = acc[0] / n, acc[1] / n, acc[2] / n


def edges(px):
    H, W = len(px), len(px[0])
    L = [[lum(p) for p in row] for row in px]
    E = [[0.0] * W for _ in range(H)]
    for y in range(1, H - 1):
        for x in range(1, W - 1):
            gx = L[y][x + 1] - L[y][x - 1]
            gy = L[y + 1][x] - L[y - 1][x]
            E[y][x] = math.sqrt(gx * gx + gy * gy)
    return L, E


def watercolor(px, rng):
    H, W = len(px), len(px[0])
    blur(px, 1)
    L, E = edges(px)
    def f(x, y, p):
        # rule: watercolour = lighter washes, pigment pooling at edges, paper grain, a soft white border
        l = lum(p)
        c = [l + (v - l) * .85 for v in p]
        c = [v + (255 - v) * .22 for v in c]
        e = min(1, E[y][x] / 60)
        c = [v * (1 - .22 * e) for v in c]
        g = fbm(x * .15, y * .15, 77) - .5
        c = [v + g * 22 for v in c]
        bx = min(x, W - 1 - x, y, H - 1 - y) / (W * .06)
        if bx < 1:
            c = [v + (250 - v) * (1 - bx) * (1 - bx) for v in c]
        return c
    each(px, f)


def sketch(px, rng):
    H, W = len(px), len(px[0])
    L, E = edges(px)
    def f(x, y, p):
        # rule: sketch = dark lines where luminance changes, diagonal hatching in shadows, on off-white paper
        e = min(1, E[y][x] / 45)
        v = 245 - 200 * e
        l = L[y][x]
        if l < 120 and (x + y) % 4 == 0:
            v -= 70
        if l < 70 and (x - y) % 4 == 0:
            v -= 70
        v += (fbm(x * .2, y * .2, 5) - .5) * 14
        return v * .99, v * .97, v * .93
    each(px, f)


def oil(px, rng):
    H, W = len(px), len(px[0])
    src = [[tuple(p) for p in row] for row in px]
    L, E = edges(px)
    # rule: oil = many short thick strokes following the image's edges, sampled from the underlying colour
    n = int(W * H / 6)
    for _ in range(n):
        x, y = rng.randrange(1, W - 1), rng.randrange(1, H - 1)
        gx = L[y][x + 1] - L[y][x - 1]
        gy = L[y + 1][x] - L[y - 1][x]
        ang = math.atan2(gy, gx) + math.pi / 2 if (gx or gy) else rng.uniform(0, math.pi)
        c = src[y][x]
        c = tuple(min(255, v * rng.uniform(.93, 1.07)) for v in c)
        ln = rng.uniform(2, 5) * W / 256
        for t in range(-int(ln), int(ln) + 1):
            xx, yy = int(x + math.cos(ang) * t), int(y + math.sin(ang) * t)
            for ox in (0, 1):
                if 0 <= xx + ox < W and 0 <= yy < H:
                    q = px[yy][xx + ox]
                    q[0], q[1], q[2] = c
    def f(x, y, p):
        l = lum(p)
        return [l + (v - l) * 1.15 for v in p]
    each(px, f)


def posterize(px, levels):
    step = 255 / (levels - 1)
    def f(x, y, p):
        return [round(v / step) * step for v in p]
    each(px, f)


def comic(px, rng):
    # rule: comic = flat posterised colour + bold black ink lines where colour changes
    L, E = edges(px)
    each(px, lambda x, y, p: [255 * (v / 255) ** .75 for v in p])   # rule: lift shadows before flattening
    posterize(px, 5)
    def f(x, y, p):
        l = lum(p)
        c = [l + (v - l) * 1.3 for v in p]
        return (20, 18, 22) if E[y][x] > 38 else c
    each(px, f)


def pop(px, rng, ids=None):
    # rule: pop art = flat bright background, objects posterised to 3 saturated tones, bold ink edges, halftone dots
    H, W = len(px), len(px[0])
    L, E = edges(px)
    bgc = rng.choice([(250, 90, 160), (255, 215, 40), (60, 200, 230), (255, 120, 40), (150, 220, 80)])
    def f(x, y, p):
        obj = ids is None or ids[y][x] or (x + 1 < W and ids[y][x + 1]) or (y + 1 < H and ids[y + 1][x])
        if E[y][x] > 40 and obj:
            return (20, 18, 24)
        if ids is not None and not ids[y][x]:
            return bgc
        l = lum(p)
        c = [l + (v - l) * 1.9 for v in p]
        c = [min(255, max(0, v)) for v in c]
        c = [round(v / 127.5) * 127.5 for v in c]
        if 80 < l < 170 and (x % 4) < 2 and (y % 4) < 2:
            c = [v * .78 for v in c]
        return c
    each(px, f)


def apply(style, px, seed, trace, ids=None):
    rng = random.Random(seed)
    fn = {"bw": lambda: bw(px), "sepia": lambda: sepia(px), "pastel": lambda: pastel(px), "neon": lambda: neon(px),
          "watercolor": lambda: watercolor(px, rng), "sketch": lambda: sketch(px, rng), "oil": lambda: oil(px, rng),
          "comic": lambda: comic(px, rng), "pop": lambda: pop(px, rng, ids)}.get(style)
    if fn:
        fn()
        trace.append("style: %s pass" % style)


def upscale_bilinear(px, out):
    H, W = len(px), len(px[0])
    res = []
    for Y in range(out):
        fy = (Y + .5) * H / out - .5
        y0 = max(0, min(H - 1, int(math.floor(fy))))
        y1 = min(H - 1, y0 + 1)
        ty = max(0, min(1, fy - y0))
        row = []
        r0, r1 = px[y0], px[y1]
        for X in range(out):
            fx = (X + .5) * W / out - .5
            x0 = max(0, min(W - 1, int(math.floor(fx))))
            x1 = min(W - 1, x0 + 1)
            tx = max(0, min(1, fx - x0))
            a, b, c, d = r0[x0], r0[x1], r1[x0], r1[x1]
            row.append(tuple(int((a[i] * (1 - tx) + b[i] * tx) * (1 - ty) + (c[i] * (1 - tx) + d[i] * tx) * ty) for i in range(3)))
        res.append(row)
    return res
