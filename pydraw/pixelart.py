"""Pixel-art finishing rules: selective outlines, a hue-shifted palette, ordered dithering, nearest upscale."""
import colorsys

BAYER4 = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]


def build_palette():
    """rule: palette = hue ramps where darker steps shift toward blue/purple and lighter steps toward yellow,
    plus a neutral ramp and skin/earth tones. Generated, not copied."""
    pal = []
    hues = [0, 15, 28, 40, 52, 75, 110, 150, 180, 200, 220, 245, 270, 300, 330]
    values = [.18, .3, .44, .58, .72, .86, .97]
    for h in hues:
        for k, v in enumerate(values):
            shift = (k - 3) * 6            # darker -> toward 240 (blue), lighter -> toward 60 (yellow)
            hh = h
            target = 60 if shift > 0 else 245
            d = ((target - h + 180) % 360) - 180
            hh = (h + max(-abs(shift), min(abs(shift), d))) % 360
            for sat in (.75, .42, .2):
                s = sat * (1 - .35 * (v > .9)) * (.85 if v < .25 else 1)
                r, g, b = colorsys.hsv_to_rgb(hh / 360, s, v)
                pal.append((r * 255, g * 255, b * 255))
    for v in (0.06, .14, .2, .24, .3, .36, .43, .5, .57, .64, .71, .78, .85, .9, .98):   # rule: a fine neutral ramp so greys stay grey
        pal.append((v * 252, v * 252, v * 255 if v < .9 else v * 252))
    for c in ((255, 220, 185), (235, 185, 150), (200, 140, 105), (150, 95, 70), (100, 62, 48), (245, 235, 210)):
        pal.append(c)
    return pal


PALETTE = build_palette()
_CACHE = {}


def nearest(c):
    key = (int(c[0]) >> 2, int(c[1]) >> 2, int(c[2]) >> 2)
    hit = _CACHE.get(key)
    if hit is not None:
        return hit
    r, g, b = c
    best, bd = None, 1e18
    for p in PALETTE:
        rm = (r + p[0]) * .5
        dr, dg, db = r - p[0], g - p[1], b - p[2]
        d = (2 + rm / 256) * dr * dr + 4 * dg * dg + (2 + (255 - rm) / 256) * db * db
        if d < bd:
            bd, best = d, p
    _CACHE[key] = best
    return best


def finish(cv, outline_ids, trace, dither=6.0):
    W, H = cv.w, cv.h
    px, ids = cv.px, cv.ids
    # rule: selective outline - an object's silhouette pixels darken where it borders something behind it
    area = {}
    for row in ids:
        for v in row:
            if v:
                area[v] = area.get(v, 0) + 1
    out = []
    for y in range(H):
        for x in range(W):
            k = ids[y][x]
            if not k or area.get(k, 0) < 40 or k not in outline_ids:
                continue
            edge = False
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                xx, yy = x + dx, y + dy
                if 0 <= xx < W and 0 <= yy < H:
                    j = ids[yy][xx]
                    if j < k:
                        edge = True
                        break
            if edge:
                out.append((x, y))
    for x, y in out:
        p = px[y][x]
        p[0], p[1], p[2] = p[0] * .42 + 8, p[1] * .40 + 6, p[2] * .48 + 18
    trace.append("pixelart: outlined %d silhouette pixels" % len(out))
    # rule: ordered dithering before palette snap, so gradients become pixel patterns instead of bands
    for y in range(H):
        row = px[y]
        brow = BAYER4[y & 3]
        for x in range(W):
            t = (brow[x & 3] / 16.0 - .47) * dither
            p = row[x]
            q = nearest((p[0] + t, p[1] + t, p[2] + t))
            p[0], p[1], p[2] = q
    trace.append("pixelart: snapped to %d-colour palette with 4x4 ordered dither" % len(PALETTE))


def upscale(px, k):
    out = []
    for row in px:
        big = []
        for p in row:
            t = tuple(p)
            big.extend([t] * k)
        for _ in range(k):
            out.append(big)
    return out
