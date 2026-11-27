"""Colour-fidelity rule: after an object is drawn, check that its requested colour dominates its pixels;
if not, recolour its largest off-colour region (keeping that region's shading)."""
import colorsys
from .understanding import COLORS

BASIC = {"red": "red", "orange": "orange", "yellow": "yellow", "green": "green", "blue": "blue", "purple": "purple",
         "violet": "purple", "pink": "pink", "brown": "brown", "black": "black", "white": "white", "gray": "gray",
         "grey": "gray", "golden": "yellow", "gold": "yellow", "silver": "gray", "tan": "brown", "beige": "brown",
         "cream": "white", "teal": "green", "turquoise": "blue", "navy": "blue", "maroon": "red", "cyan": "blue",
         "magenta": "pink", "lime": "green", "crimson": "red", "scarlet": "red"}
# canonical, clearly-readable render of each basic colour
CANON = {"red": (205, 40, 40), "orange": (250, 145, 25), "yellow": (245, 210, 45), "green": (60, 160, 60),
         "blue": (50, 95, 215), "purple": (140, 60, 185), "pink": (250, 140, 195), "brown": (130, 78, 40),
         "black": (35, 33, 38), "white": (245, 244, 240), "gray": (135, 135, 140)}


def name_of(p):
    r, g, b = p[0] / 255, p[1] / 255, p[2] / 255
    h, s, v = colorsys.rgb_to_hsv(max(0, min(1, r)), max(0, min(1, g)), max(0, min(1, b)))
    h *= 360
    if v < .2:
        return "black"
    if s < .16:
        return "white" if v > .78 else ("gray" if v > .3 else "black")
    if (h < 15 or h >= 345):
        if s < .5 and v > .7:
            return "pink"
        return "red" if v > .45 or s > .6 else "brown"
    if h < 45:
        if v < .62 or (s > .5 and v < .7):
            return "brown"
        return "orange"
    if h < 70:
        return "yellow" if v > .55 else ("brown" if h < 55 else "green")
    if h < 170:
        return "green"
    if h < 255:
        return "blue"
    if h < 290:
        return "purple"
    if h < 345:
        return "pink" if v > .6 and s < .75 or h > 315 else "purple"
    return "red"


CONFUSABLE = {"red": ("pink", "orange", "brown"), "orange": ("brown", "yellow", "red"), "pink": ("purple", "red", "white"),
              "brown": ("orange", "red", "black"), "purple": ("pink", "blue"), "yellow": ("orange", "white"),
              "blue": ("purple", "gray"), "green": ("blue",), "white": ("gray",), "gray": ("white", "blue"),
              "black": ("gray", "brown")}


def enforce(cv, oid, word, trace, concept=""):
    target = BASIC.get(word)
    if not target:
        return
    px, ids = cv.px, cv.ids
    P = getattr(cv, "part", None)
    if P is not None and __import__("os").environ.get("PYDRAW_EXP", "").find("pkeepskin=0") < 0:
        # rule (wave 14 figures2, pkeepskin): a person's skin, hair and drawn marks (eyes, lips) never carry the prompt
        # colour - "a woman in a yellow jacket" must not get a yellow face (skin is a part of the person since pskin2)
        pts = [(x, y) for y in range(cv.h) for x in range(cv.w) if ids[y][x] == oid and P[y][x] not in (1, 14) and P[y][x] < 100]
    else:
        pts = [(x, y) for y in range(cv.h) for x in range(cv.w) if ids[y][x] == oid]
    if len(pts) < 12:
        return
    # rule: judge colours as they will look after grading/palette/outline (about 12% darker, shadows cooler),
    # so a borderline orange is corrected before it turns brown
    def later(p):
        return (p[0] * .9, p[1] * .86, p[2] * .9)

    def strict_name(p):
        n = name_of(p)
        if n == "red":   # rule: a dark or desaturated red reads as brown to a viewer; check it strictly
            r, g, b = p[0] / 255, p[1] / 255, p[2] / 255
            v = max(r, g, b)
            if v < .62:
                return "brown"
        return n
    for attempt in range(2):
        names = {}
        for x, y in pts:
            n = strict_name(later(px[y][x]))
            names.setdefault(n, []).append((x, y))
        cov = len(names.get(target, [])) / len(pts)
        # rule: colours a viewer would confuse with the target (pink for red, brown for orange) are pulled to it first
        conf = [k for k in CONFUSABLE.get(target, ()) if len(names.get(k, [])) > len(pts) * .08]
        if conf and cov < .75:
            region = [p for k in conf for p in names[k]]
            T = CANON[target]
            lum2 = lambda p: .3 * p[0] + .59 * p[1] + .11 * p[2]
            mean = sum(lum2(px[y][x]) for x, y in region) / len(region) or 1
            # rule: much darker pixels are drawn details (spots, wrinkles, seams): leave them alone
            region = [(x, y) for x, y in region if lum2(px[y][x]) > mean * .55]
            for x, y in region:
                k = lum2(px[y][x]) / mean
                # rule: repainted pixels stay close to the canonical colour's brightness (dark reds read as brown)
                k = .7 + .3 * k if target in ("white", "yellow", "orange", "pink", "red") else .62 + .38 * k   # keep some shading contrast
                p = px[y][x]
                p[0], p[1], p[2] = min(255, T[0] * k), min(255, T[1] * k), min(255, T[2] * k)
            trace.append("colorcheck: %s pulled confusable %s pixels to %s" % (concept, "/".join(conf), target))
            continue
        if cov >= .5:
            return
        # largest region that is not the target and not near-black detail
        # rule: neutral parts (white/gray/black) are left alone unless the requested colour is nearly absent
        neutral_ok = cov < .2
        def glassy(k):
            # rule: windows / screens / glass (light, low-saturation blues) are never repainted unless the target is blue
            if k != "blue" or target == "blue":
                return False
            reg = names[k]
            sat = sum(colorsys.rgb_to_hsv(*[max(0, min(1, c / 255)) for c in px[y][x]])[1] for x, y in reg) / len(reg)
            val = sum(max(px[y][x]) for x, y in reg) / len(reg) / 255
            return sat < .55 and val > .45
        cands = sorted(((len(v), k) for k, v in names.items() if k != target and not glassy(k) and
                        (neutral_ok or k not in ("white", "gray", "black") or target in ("white", "gray", "black"))), reverse=True)
        if not cands:
            return
        _, off = cands[0]
        region = names[off]
        T = CANON[target]
        lum = lambda p: .3 * p[0] + .59 * p[1] + .11 * p[2]
        mean = sum(lum(px[y][x]) for x, y in region) / len(region) or 1
        tl = lum(T) or 1
        for x, y in region:
            k = lum(px[y][x]) / mean
            k = .78 + .22 * k if target in ("white", "yellow", "orange", "pink", "red") else .65 + .35 * k   # keep colours readable
            p = px[y][x]
            p[0], p[1], p[2] = min(255, T[0] * k), min(255, T[1] * k), min(255, T[2] * k)
        trace.append("colorcheck: %s was %.0f%% %s -> recoloured its %s region (%d px)" % (concept, cov * 100, target, off, len(region)))
