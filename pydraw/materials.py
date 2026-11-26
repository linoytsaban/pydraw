"""Material rules: "made of brick", "a wooden horse", "a glass sphere", "a golden statue"...
Applied to an object's pixels right after it is drawn, keeping its shading."""
import math
from .shading import fbm, mix

MATERIAL_WORDS = {"wooden": "wood", "wood": "wood", "glass": "glass", "crystal": "glass", "transparent": "glass",
                  "metal": "metal", "metallic": "metal", "steel": "metal", "iron": "metal", "chrome": "metal",
                  "silver": "metal", "gold": "gold", "golden": "gold", "brass": "gold", "bronze": "bronze",
                  "stone": "stone", "marble": "marble", "granite": "stone", "brick": "brick", "bricks": "brick",
                  "ice": "ice", "icy": "ice", "frozen": "ice", "paper": "paper", "origami": "paper", "cardboard": "paper",
                  "plastic": "plastic", "lego": "plastic", "toy": "plastic", "fur": "fur", "furry": "fur", "fluffy": "fur",
                  "wool": "fur", "knitted": "fur", "rusty": "rust", "rust": "rust", "clay": "clay", "ceramic": "clay",
                  "porcelain": "clay", "chocolate": "chocolate", "candy": "plastic", "jelly": "glass", "neon": "neon",
                  "rainbow": "rainbow", "pixel": None, "leather": "leather", "studded": "metal", "velvet": "fur", "silk": "plastic", "diamond": "glass", "jade": "jade", "copper": "bronze"}


def lum(p):
    return (.3 * p[0] + .59 * p[1] + .11 * p[2]) / 255


def pattern(cv, oid, spec, color, trace, concept, rng_seed=0):
    """Two-colour patterns: 'pattern|stripes|red' etc. The prompt's first colour is enforced first, then the pattern."""
    from .colorcheck import enforce, CANON, BASIC
    _, kind, c2 = spec.split("|")
    if color:
        enforce(cv, oid, color, trace, concept)
    px, ids = cv.px, cv.ids
    pts = [(x, y) for y in range(cv.h) for x in range(cv.w) if ids[y][x] == oid]
    if not pts:
        return
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    x0, y0, bw, bh = min(xs), min(ys), max(1, max(xs) - min(xs)), max(1, max(ys) - min(ys))
    T = CANON.get(BASIC.get(c2, c2), (245, 244, 240))
    u = cv.h / 128.0
    for x, y in pts:
        p = px[y][x]
        l = (.3 * p[0] + .59 * p[1] + .11 * p[2]) / 255
        if kind == "stripes":
            on = int((x - x0 + (y - y0) * .35) / max(2, bw / 7)) % 2 == 1
        elif kind == "spots":
            cx_, cy_ = (x - x0) / max(2.5 * u, bw / 6), (y - y0) / max(2.5 * u, bw / 6)
            on = ((cx_ % 1 - .5) ** 2 + ((cy_ + (int(cx_) % 2) * .5) % 1 - .5) ** 2) < .09
        elif kind == "checks":
            on = (int((x - x0) / max(2, bw / 6)) + int((y - y0) / max(2, bw / 6))) % 2 == 1
        else:   # patches (piebald)
            on = fbm(x * .12 / u, y * .12 / u, 31 + rng_seed) > .55
        if on:
            k = .55 + .6 * l
            p[0], p[1], p[2] = min(255, T[0] * k), min(255, T[1] * k), min(255, T[2] * k)
    trace.append("material: %s gets %s pattern in %s" % (concept, kind, c2))


def apply(cv, oid, material, trace, concept="", color=None):
    if material.startswith("tint|"):
        rgb = tuple(int(v) for v in material.split("|")[1].split(","))
        px, ids = cv.px, cv.ids
        for y in range(cv.h):
            for x in range(cv.w):
                if ids[y][x] == oid:
                    p = px[y][x]
                    l = (.3 * p[0] + .59 * p[1] + .11 * p[2]) / 255
                    k = .45 + .8 * l
                    p[0], p[1], p[2] = min(255, rgb[0] * k), min(255, rgb[1] * k), min(255, rgb[2] * k)
        trace.append("material: %s tinted %s" % (concept, rgb))
        return
    if material.startswith("pattern|"):
        return pattern(cv, oid, material, color, trace, concept)
    px, ids = cv.px, cv.ids
    pts = [(x, y) for y in range(cv.h) for x in range(cv.w) if ids[y][x] == oid]
    if not pts:
        return
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    x0, y0, x1, y1 = min(xs), min(ys), max(xs), max(ys)
    bw, bh = max(1, x1 - x0), max(1, y1 - y0)
    u = cv.h / 128.0
    from . import matpx as _mp
    # wave 13 (world): in pixel art the drawn marks (pydraw/matpx.py) are the texture, so the recolour stays flat
    flat = getattr(cv, "ss", 2) == 1 and _mp.on() and material in ("wood", "stone", "marble")
    for x, y in pts:
        p = px[y][x]
        l = lum(p)
        if material == "wood":
            g = 0.0 if flat else math.sin((y - y0) / (bh * .06) + fbm(x * .08 / u, y * .3 / u, 3) * 5)
            c = mix((95, 58, 30), (190, 130, 75), l * .9 + .1 * g)
        elif material == "brick":
            row = int((y - y0) / (3.2 * u))
            off = (row % 2) * 2.5 * u
            mortar = ((y - y0) % (3.2 * u) < .9 * u) or (((x - x0 + off) % (5 * u)) < .9 * u)
            c = (225, 220, 205) if mortar else mix((110, 40, 30), (205, 90, 60), l)
            c = tuple(v * (.6 + .5 * l) for v in c) if mortar else c
        elif material == "glass":
            c = mix(p, (205, 235, 245), .55)
            c = mix(c, (255, 255, 255), max(0, l - .7) * 2)
        elif material == "ice":
            c = mix((150, 200, 230), (245, 252, 255), l)
            if fbm(x * .3 / u, y * .3 / u, 11) > .62:
                c = (255, 255, 255)
        elif material == "metal":
            band = math.sin((x - x0) / bw * 6 + (y - y0) / bh * 2)
            c = mix((70, 75, 85), (235, 238, 245), max(0, min(1, l * 1.2 + .15 * band)))
        elif material == "gold":
            c = mix((120, 80, 15), (255, 220, 110), max(0, min(1, l * 1.25)))
        elif material == "bronze":
            c = mix((90, 50, 25), (215, 145, 80), max(0, min(1, l * 1.2)))
        elif material == "stone":
            n = .5 if flat else fbm(x * .2 / u, y * .2 / u, 17)
            c = mix((85, 85, 90), (190, 188, 182), l * .7 + n * .3)
        elif material == "marble":
            v = math.sin((x + y) * .25 / u + fbm(x * .1 / u, y * .1 / u, 5) * 8)
            c = mix((210, 208, 205), (250, 250, 248), l)
            if v > .92:
                c = (150, 150, 160)
        elif material == "paper":
            c = mix((215, 210, 200), (252, 250, 245), l ** .7)
        elif material == "plastic":
            c = tuple(min(255, (v - 128) * 1.25 + 135) for v in p)
            if l > .78:
                c = (255, 255, 255)
        elif material == "fur":
            n = fbm(x * .6 / u, y * .6 / u, 23)
            c = tuple(v * (.82 + .35 * n) for v in p)
        elif material == "rust":
            n = fbm(x * .25 / u, y * .25 / u, 29)
            c = mix(p, (150, 70, 30), .45 + .3 * n)
        elif material == "clay":
            c = mix(p, (200, 120, 85), .5)
        elif material == "chocolate":
            c = mix((60, 32, 18), (150, 90, 50), l)
        elif material == "jade":
            c = mix((40, 110, 70), (160, 220, 170), l)
        elif material == "neon":
            c = tuple(min(255, v * 1.4) for v in p)
        elif material == "water":
            c = mix((40, 110, 200), (200, 240, 255), l)
            if (x + y) % 7 == 0 and l > .5:
                c = (255, 255, 255)
        elif material == "fire":
            t = (y - y0) / bh
            c = mix((255, 240, 120), (220, 50, 20), t) if l > .3 else (120, 30, 10)
        elif material == "cloudstuff":
            c = mix((200, 205, 220), (255, 255, 255), l)
        elif material == "sand":
            c = mix((190, 150, 90), (245, 220, 160), l)
        elif material == "leafy":
            c = mix((40, 100, 40), (140, 200, 80), l * .7 + .3 * fbm(x * .3 / u, y * .3 / u, 7))
        elif material == "leather":
            c = mix((55, 30, 20), (165, 100, 60), l)
            if l > .75:
                c = mix(c, (255, 240, 220), .4)
        elif material == "rainbow":
            t = (y - y0) / bh
            hue = [(230, 50, 50), (240, 140, 40), (240, 220, 60), (70, 180, 80), (60, 110, 220), (140, 70, 190)]
            c = mix(hue[min(5, int(t * 6))], (255, 255, 255), max(0, l - .7))
        else:
            return
        p[0], p[1], p[2] = c
    trace.append("material: %s rendered as %s" % (concept, material))
