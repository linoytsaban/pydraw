"""World lane (wave 13): a shared material vocabulary for the pixel renderer.

A material is drawn the way a pixel artist draws it: countable, clustered marks (plank seams + knots, stone courses
with mortar, brick bonds, leaf clumps with a lit top and a dark underside, bark furrows, straw strokes, a metal
streak, glass glints), never noise. Marks are painted AFTER the object's light and cel bands exist, and every mark
uses the object's OWN ramp relative to the pixel under it (a seam is the next band down, a bevel / lit edge the next
band up), so a mark in shadow is a shadow-coloured mark and the picture keeps its tight palette.

Where it applies (all only for the pixel renderer):
  - a concept's natural surface (CONCEPT_MAT: barn = vertical boards, castle = stone courses, tree crown = leaf clumps
    and trunk = bark, haystack = straw ...), on the part of the object whose hue family matches (the barn's red walls,
    not its white trim; the tree's green crown, not its trunk);
  - "made of X" / "wooden" / "stone" / "brick" adjectives (it.material, materials.py recolours first);
  - any lane: request(cv, oid, name, part="dom", **kw) during compose; or paint(A, I, oid, name, ...) directly.
Light: formlight.light(cv, oid) when the form lane's pass exists, else the rank of the pixel's band in its ramp.
Knobs (PYDRAW_EXP): mat=0 turns the whole pass off; per material: mat_wood=0, mat_stone=0, ...
"""
import colorsys
import math
import os
import numpy as np

_EXP = dict(kv.split("=") for kv in os.environ.get("PYDRAW_EXP", "").split(",") if "=" in kv)
LUM = np.array([.3, .59, .11])


def on(name=None):
    if _EXP.get("mat", "1") == "0" or _EXP.get("craft", "1") == "0":
        return False
    return name is None or _EXP.get("mat_" + name, "1") != "0"


# concept -> [(part, material, kwargs)]; part = "dom" (the object's main hue family) or a hue family name
CONCEPT_MAT = {
    "barn": [("domc", "wood", {"dir": "v"})], "red barn": [("domc", "wood", {"dir": "v"})],
    "crate": [("dom", "wood", {"dir": "h"})], "treasure chest": [("brown", "wood", {"dir": "h"})],
    "barrel": [("dom", "wood", {"dir": "v", "board": 1.4})], "birdhouse": [("dom", "wood", {"dir": "v"})],
    "treehouse": [("brown", "wood", {"dir": "h"})], "deck": [("dom", "wood", {"dir": "h"})],
    "dining table": [("brown", "wood", {"dir": "h"})], "wardrobe": [("brown", "wood", {"dir": "v"})],
    "boat": [("brown", "wood", {"dir": "h", "rows": (.55, 1)})],
    "pirate ship": [("brown", "wood", {"dir": "h", "rows": (.55, 1)})],
    "rocking chair": [("brown", "wood", {"dir": "v"})], "wheelbarrow": [("brown", "wood", {"dir": "h"})],
    "castle": [("grey", "stone", {})], "tower": [("grey", "stone", {})], "well": [("grey", "stone", {})],
    "bridge": [("grey", "stone", {})], "obelisk": [("dom", "stone", {"course": 1.3})],
    "pyramid": [], "wall": [("dom", "stone", {})], "lighthouse": [],
    "fireplace": [], "igloo": [],
    "tree": [("green", "foliage", {}), ("brown", "bark", {})], "tree stump": [("brown", "bark", {})],
    "potted plant": [("green", "foliage", {"clump": .7})], "haystack": [("dom", "straw", {})],
    "scarecrow": [], "rock": [("dom", "rockface", {})], "robot": [("grey", "metal", {})],
    "knight": [("grey", "metal", {})],   # (pseudo-concept: a person whose outfit is armour, see paint_all)
}
# "made of" materials (it.material from materials.py) -> our marks
MADE_OF = {"wood": ("wood", {}), "stone": ("stone", {}), "brick": ("brick", {}), "marble": ("stone", {"course": 1.4}),
           "leafy": ("foliage", {}), "metal": ("metal", {}), "gold": ("metal", {}), "bronze": ("metal", {}),
           "glass": ("glass", {}), "ice": ("glass", {})}


def request(cv, oid, name, part="dom", **kw):
    """any concept / lane: ask for material `name` on object `oid` (drawn later, after light + cel bands)"""
    if not hasattr(cv, "mat_req"):
        cv.mat_req = []
    cv.mat_req.append((oid, name, part, kw))


# ------------------------------------------------------------------ helpers
def _hsv(c):
    return colorsys.rgb_to_hsv(*(np.clip(np.asarray(c, float), 0, 255) / 255.0))


def _family(c):
    h, s, v = _hsv(c)
    if v < .12:
        return "black"
    if s < .16:
        return "grey" if v < .82 else "white"
    hd = h * 360
    if hd < 14 or hd >= 335:
        return "red"
    if hd < 48:
        return "brown" if v < .72 or s > .55 else "tan"
    if hd < 68:
        return "yellow"
    if hd < 170:
        return "green"
    if hd < 255:
        return "blue"
    return "purple"


FAMILY_GROUPS = {"brown": {"brown", "red"}, "red": {"red", "brown"}, "grey": {"grey", "white"},
                 "green": {"green"}, "tan": {"tan", "brown", "yellow"}, "yellow": {"yellow", "tan"}}


def _shift(c, k, hue_to):
    """a synthetic next band when the ramp runs out: darker -> cooler (toward blue-violet), lighter -> warmer"""
    h, s, v = _hsv(c)
    hd = h * 360
    d = ((hue_to - hd + 180) % 360) - 180
    hd = (hd + max(-12, min(12, d))) % 360
    v = max(0, min(1, v * k))
    s = min(1, s * (1.12 if k < 1 else .85))
    r, g, b = colorsys.hsv_to_rgb(hd / 360, s, v)
    return np.array([r, g, b]) * 255


class Part:
    """one material region of one object: its pixels, its ramp (band colours dark -> light) and each pixel's light"""

    def __init__(self, A, M, light=None):
        self.M = M
        ys, xs = np.nonzero(M)
        self.ys, self.xs = ys, xs
        self.x0, self.x1, self.y0, self.y1 = xs.min(), xs.max(), ys.min(), ys.max()
        cols = A[M]
        key = np.round(cols).astype(np.int64)
        k = (key[:, 0] << 16) | (key[:, 1] << 8) | key[:, 2]
        uk, inv, cnt = np.unique(k, return_inverse=True, return_counts=True)
        uc = np.stack([(uk >> 16) & 255, (uk >> 8) & 255, uk & 255], -1).astype(float)
        # the ramp = this region's band colours ordered by value; tiny clusters (eyes, specks) are not bands
        big = cnt >= max(3, .02 * len(k))
        ramp = uc[big] if big.any() else uc
        ramp = ramp[np.argsort(ramp @ LUM)]
        self.ramp = ramp
        lr = ramp @ LUM
        # each pixel's band index (nearest ramp colour by value)
        pl = cols @ LUM
        bi = np.abs(pl[:, None] - lr[None]).argmin(1)
        self.band = np.full(M.shape, -1, int)
        self.band[ys, xs] = bi
        n = len(ramp)
        self.lv = np.zeros(M.shape)
        self.lv[ys, xs] = bi / max(1, n - 1) if n > 1 else .6
        if light is not None:   # the form lane's key light where it has a value, the band rank elsewhere
            light = np.asarray(light, float)
            ok = M & np.isfinite(light)
            self.lv[ok] = light[ok]

    def _step(self, b, j, k, hue_to):
        """the ramp colour j steps from band b - only when it is a near neighbour of the same hue family (a plank's
        seam must not jump into the gold trim's ramp); otherwise a synthetic hue-shifted step"""
        c = self.ramp[max(0, b)]
        if 0 <= j < len(self.ramp):
            n = self.ramp[j]
            if _family(n) == _family(c) and abs((n - c) @ LUM) < 34 * abs(j - b):
                return n
        return _shift(c, k ** abs(j - b), hue_to)

    def dark(self, y, x, steps=1):
        b = self.band[y, x]
        return self._step(b, b - steps, .76, 245)

    def light(self, y, x, steps=1):
        b = self.band[y, x]
        return self._step(b, b + steps, 1.17, 55)


class Painter:
    def __init__(self, A, part, keep):
        self.A, self.p, self.keep = A, part, keep
        self.n = 0

    def put(self, y, x, how, steps=1):
        p = self.p
        y, x = int(y), int(x)
        if not (0 <= y < p.M.shape[0] and 0 <= x < p.M.shape[1]) or not p.M[y, x]:
            return False
        c = p.dark(y, x, steps) if how == "d" else p.light(y, x, steps)
        self.A[y, x] = c
        self.keep.add((y, x))
        self.n += 1
        return True


def _h(*a):
    """deterministic hash -> [0, 1)"""
    v = math.sin(sum(x * k for x, k in zip(a, (12.9898, 78.233, 37.719, 4.581)))) * 43758.5453
    return v - math.floor(v)


# ------------------------------------------------------------------ materials
def wood(P, u, light_dx, dir="v", board=1.0, seed=0, **_):
    """rule (wood): boards = flat bands split by 1px dark seams; the board edge on the lit side of each seam gets a
    one-pixel bevel highlight on lit bands; staggered butt joints on long boards; a knot (dark 2px + lit pixel) on
    some boards; one or two short grain dashes per board"""
    p = P.p
    bw = max(3, int(round(3.3 * u * board)))
    lit = 1 if light_dx >= 0 else -1
    if dir == "v":
        a0, a1, b0, b1 = p.x0, p.x1, p.y0, p.y1
    else:
        a0, a1, b0, b1 = p.y0, p.y1, p.x0, p.x1

    def put(a, b, how, s=1):
        return P.put(b, a, how, s) if dir == "v" else P.put(a, b, how, s)
    off = int(_h(seed, 1) * bw)
    # the bevel sits on the side of the seam facing the light (vertical boards) or just below it (horizontal boards)
    bev = lit if dir == "v" else 1

    def lv(a, b):
        y, x = (b, a) if dir == "v" else (a, b)
        if 0 <= y < p.M.shape[0] and 0 <= x < p.M.shape[1] and p.M[y, x]:
            return p.lv[y, x]
        return 0.0
    k = 0
    for a in range(a0 - off, a1 + 1, bw):
        k += 1
        for b in range(b0, b1 + 1):
            if put(a, b, "d") and lv(a + bev, b) >= .5:
                put(a + bev, b, "l")
        length = b1 - b0
        lo, hi = a, a + bw
        if length > bw * 5:
            j = b0 + int((.2 + .6 * _h(seed, k, 2)) * length)
            for aa in range(lo + 1, hi):
                put(aa, j, "d")
        if _h(seed, k, 3) < .4 and bw >= 3:
            j = b0 + int((.15 + .7 * _h(seed, k, 4)) * length)
            m = lo + bw // 2
            put(m, j, "d", 2)
            put(m, j + 1, "d", 2)
            if lv(m, j - 1) >= .5:
                put(m, j - 1, "l")
        for g in range(1 + int(_h(seed, k, 5) * 2)):
            j = b0 + int(_h(seed, k, 6 + g) * length)
            m = lo + 1 + int(_h(seed, k, 9 + g) * max(1, bw - 2))
            for t in range(max(2, int(2 * u))):
                put(m, j + t, "d")


def stone(P, u, light_dx, course=1.0, seed=0, **_):
    """rule (stone): ashlar courses - rows of blocks of varied width; a 1px dark mortar line under each course and at
    each block's end, a 1px lit top edge on blocks in the lit bands; a few blocks a band darker (weathering)"""
    p = P.p
    ch = max(3, int(round(3.6 * u * course)))
    r = 0
    for y in range(p.y0 + int(_h(seed, 7) * ch) - ch, p.y1 + 1, ch):
        r += 1
        x = p.x0 - int(_h(seed, r, 1) * ch * 2)
        bk = 0
        while x <= p.x1:
            bk += 1
            w = int(ch * (1.3 + 1.4 * _h(seed, r, bk)))
            for xx in range(x, x + w):
                P.put(y + ch - 1, xx, "d")       # mortar under the course
                if p.lv[min(p.M.shape[0] - 1, max(0, y)), min(p.M.shape[1] - 1, max(0, xx))] >= .5:
                    P.put(y, xx, "l")             # lit top edge
            for yy in range(y, y + ch - 1):
                P.put(yy, x + w - 1, "d")        # head joint
            if _h(seed, r, bk, 3) < .18:
                for yy in range(y + 1, y + ch - 1):
                    for xx in range(x + 1, x + w - 2):
                        if 0 <= yy < p.M.shape[0] and 0 <= xx < p.M.shape[1] and p.M[yy, xx] and p.lv[yy, xx] >= .5:
                            P.put(yy, xx, "d")
            x += w


def brick(P, u, light_dx, seed=0, **_):
    """rule (brick): running bond - courses of 2-3 px bricks, joints offset half a brick per course; mortar is a pale
    line (lighter than the brick on lit bands, a band down in the shadow)"""
    p = P.p
    ch = max(3, int(round(2.4 * u)))
    bw = ch * 2 + 1
    for r, y in enumerate(range(p.y0, p.y1 + 1, ch)):
        off = (bw // 2) * (r % 2)
        for xx in range(p.x0, p.x1 + 1):
            yy = y + ch - 1
            if 0 <= yy < p.M.shape[0] and p.M[yy, xx]:
                P.put(yy, xx, "l" if p.lv[yy, xx] >= .4 else "d", 2 if p.lv[yy, xx] >= .4 else 1)
        for xx in range(p.x0 - off, p.x1 + 1, bw):
            for yy in range(y, y + ch - 1):
                if 0 <= yy < p.M.shape[0] and 0 <= xx < p.M.shape[1] and p.M[yy, xx]:
                    P.put(yy, xx, "l" if p.lv[yy, xx] >= .4 else "d", 2 if p.lv[yy, xx] >= .4 else 1)


def snowblock(P, u, light_dx, seed=0, **_):
    """rule (igloo): snow blocks = curved courses with pale-blue joints (a band down), no lit edges"""
    p = P.p
    ch = max(3, int(round(3.4 * u)))
    cx = (p.x0 + p.x1) / 2
    for r, y in enumerate(range(p.y1 - ch + 1, p.y0, -ch)):
        for xx in range(p.x0, p.x1 + 1):
            P.put(y, xx, "d")
        bw = ch * 2
        off = (bw // 2) * (r % 2)
        for xx in range(p.x0 - off, p.x1 + 1, bw):
            for yy in range(y + 1, y + ch):
                P.put(yy, xx + int((xx - cx) * (yy - y) / max(1, (p.x1 - p.x0)) * .6), "d")


def foliage(P, u, light_dx, clump=1.0, seed=0, **_):
    """rule (foliage): leaves read as clumps - round masses each with a lit cap toward the light (a band up) and a dark
    crescent underneath (a band down); clumps on the shadow side get only the crescent, so the crown keeps its big
    light/dark mass and gains countable clusters inside it; a few single leaf pixels break the lit edges"""
    p = P.p
    r = max(2.2, 3.4 * u * clump)
    sx = 1 if light_dx >= 0 else -1
    # rule (critic5: no fish-scale grid): the crown is 3-4 big leaf MASSES; each mass has a lit cap on its sun-top side
    # and a dark underside; a few small clumps of varied size sit only in the masses' lit upper halves
    cw, chh = p.x1 - p.x0 + 1, p.y1 - p.y0 + 1
    nm = 3 if cw * chh < 1600 else 4
    masses = []
    tries = 0
    while len(masses) < nm and tries < 60:
        tries += 1
        j = int(_h(seed, tries, 11) * len(p.ys))
        cy, cx = float(p.ys[j]), float(p.xs[j])
        R = max(r * 1.3, min(cw, chh) * (.26 + .14 * _h(seed, tries, 12)))
        if any(math.hypot(cx - a, cy - b) < R * .9 for a, b, _r in masses):
            continue
        masses.append((cx, cy, R))
    pts = []
    for mi, (mx, my, R) in enumerate(sorted(masses, key=lambda m: m[1])):
        for dy in range(-int(R) - 1, int(R) + 2):
            for dx in range(-int(R) - 1, int(R) + 2):
                d = math.hypot(dx, dy * 1.1)
                if d > R:
                    continue
                y, x = int(my + dy), int(mx + dx)
                if not (0 <= y < p.M.shape[0] and 0 <= x < p.M.shape[1]) or not p.M[y, x]:
                    continue
                ang = (dx * sx * .7 - dy) / max(.5, d)
                if d > R - 1.4 and ang < -.2:
                    P.put(y, x, "d")
                elif ang > .45 and d > R * .25 and p.lv[y, x] >= .34:
                    P.put(y, x, "l")
        for k in range(3 + int(_h(seed, mi, 13) * 4)):
            a = -math.pi / 2 + sx * .6 + (_h(seed, mi, k, 14) - .5) * 2.2
            dd = R * (.2 + .6 * _h(seed, mi, k, 15))
            pts.append((mx + math.cos(a) * dd, my + math.sin(a) * dd, r * (.5 + .7 * _h(seed, mi, k, 16))))
    # far (upper) clumps first so nearer lower clumps overlap them
    for cx, cy, rr in sorted(pts, key=lambda t: t[1]):
        for dy in range(-int(rr) - 1, int(rr) + 2):
            for dx in range(-int(rr) - 1, int(rr) + 2):
                d = math.hypot(dx, dy * 1.15)
                if d > rr:
                    continue
                y, x = int(cy + dy), int(cx + dx)
                if not (0 <= y < p.M.shape[0] and 0 <= x < p.M.shape[1]) or not p.M[y, x]:
                    continue
                # position on the clump: lit cap = upper, light side; crescent = lower rim, shadow side
                ang = (dx * sx * .7 - dy) / max(.5, d)
                if d > rr - 1.3 and ang < -.35:
                    P.put(y, x, "d")
                elif d > rr * .35 and d < rr - .6 and ang > .55 and p.lv[y, x] >= .34:
                    P.put(y, x, "l")


def bark(P, u, light_dx, seed=0, **_):
    """rule (bark): vertical furrows - broken dark lines down the trunk, a lit ridge pixel beside them on the lit side"""
    p = P.p
    sx = 1 if light_dx >= 0 else -1
    step = max(3, int(round(2.6 * u)))
    for k, x in enumerate(range(p.x0 + 1, p.x1, step)):
        y = p.y0
        while y < p.y1:
            seg = int((2.5 + 4 * _h(seed, k, y)) * u)
            jit = 1 if _h(seed, k, y, 2) < .3 else 0
            for t in range(seg):
                if P.put(y + t, x + jit, "d") and p.lv[min(p.M.shape[0] - 1, y + t), x + jit] >= .5:
                    P.put(y + t, x + jit + sx, "l")
            y += seg + max(1, int(1.5 * u * _h(seed, k, y, 3) + 1))


def straw(P, u, light_dx, seed=0, **_):
    """rule (straw): short sloping strokes in two tones scattered over the stack, light ones on the lit bands"""
    p = P.p
    n = int(len(p.ys) / (6 * u * u))
    for k in range(n):
        j = int(_h(seed, k) * len(p.ys))
        y, x = p.ys[j], p.xs[j]
        how = "l" if p.lv[y, x] >= .5 and _h(seed, k, 1) < .6 else "d"
        sl = 1 if _h(seed, k, 2) < .5 else -1
        for t in range(max(2, int(2.2 * u))):
            P.put(y - t, x + sl * (t // 2), how)


def rockface(P, u, light_dx, seed=0, **_):
    """rule (rock): a few angular cracks (dark broken lines) with a lit pixel on their upper lip"""
    p = P.p
    n = max(2, int((p.x1 - p.x0) / (6 * u)))
    for k in range(n):
        j = int(_h(seed, k) * len(p.ys))
        y, x = float(p.ys[j]), float(p.xs[j])
        ang = (_h(seed, k, 1) - .5) * 2.2 + math.pi / 2 * (1 if _h(seed, k, 2) < .3 else 0)
        for t in range(int((3 + 4 * _h(seed, k, 3)) * u)):
            if t and t % int(2 * u + 1) == 0:
                ang += (_h(seed, k, t) - .5) * 1.2
            y += math.sin(ang)
            x += math.cos(ang)
            if P.put(y, x, "d"):
                P.put(y - 1, x, "l")


def metal(P, u, light_dx, seed=0, **_):
    """rule (metal): polished metal = hard value jumps - on every plate / limb (each horizontal run of the surface, so
    an arm and a torso each get their own) a 1-2 px near-white streak a third in from the lit edge with a dark
    reflection beside it; runs too narrow for a streak get one lit edge pixel"""
    p = P.p
    sx = 1 if light_dx >= 0 else -1
    sw = max(1, int(round(.8 * u)))
    for y in range(p.y0, p.y1 + 1):
        row = p.M[y].astype(int)
        if not row.any():
            continue
        d = np.diff(np.concatenate(([0], row, [0])))
        for l, r in zip(np.nonzero(d == 1)[0], np.nonzero(d == -1)[0] - 1):
            if r - l < 2:
                continue
            if r - l < 5:
                P.put(y, r - 1 if sx > 0 else l + 1, "l", 2)
                continue
            xc = int(l + (r - l) * (.68 if sx > 0 else .32))
            for t in range(sw):
                P.put(y, xc + t * sx, "l", 3)
            P.put(y, xc - sx, "d", 1)
            P.put(y, xc - 2 * sx, "d", 2)


def glass(P, u, light_dx, seed=0, **_):
    """rule (glass): two short parallel diagonal glints near the lit top corner (near-white), nothing else"""
    p = P.p
    sx = 1 if light_dx >= 0 else -1
    w, h = p.x1 - p.x0, p.y1 - p.y0
    cx = p.x0 + w * (.72 if sx > 0 else .28)
    cy = p.y0 + h * .25
    L = max(3, int(min(w, h) * .25))
    for off, ln in ((0, L), (int(1.8 * u) + 1, int(L * .6))):
        for t in range(ln):
            P.put(cy + t - L / 2, cx - sx * off - sx * (t - L / 2) * .6 + 0, "l", 3)


MATS = {"wood": wood, "stone": stone, "brick": brick, "snowblock": snowblock, "foliage": foliage, "bark": bark,
        "straw": straw, "rockface": rockface, "metal": metal, "glass": glass}


# ------------------------------------------------------------------ pass
def _part_mask(A, I, oid, part):
    M = I == oid
    if part == "all" or not M.any():
        return M
    cols = A[M]
    key = np.round(cols).astype(np.int64)
    k = (key[:, 0] << 16) | (key[:, 1] << 8) | key[:, 2]
    uk, inv, cnt = np.unique(k, return_inverse=True, return_counts=True)
    fam = [_family(((c >> 16) & 255, (c >> 8) & 255, c & 255)) for c in uk]
    if part in ("dom", "domc"):
        tot = {}
        for f, n in zip(fam, cnt):
            if part == "domc" and f in ("grey", "white", "black"):
                continue   # domc: the main COLOURED family (a barn's red walls, not its grey roof)
            tot[f] = tot.get(f, 0) + n
        if not tot:
            return np.zeros(M.shape, bool)
        main = max(tot, key=tot.get)
        want = FAMILY_GROUPS.get(main, {main})
        # the dominant family's ramp: shadows of a red wall may read as brown, highlights of a tan wall as yellow
    else:
        want = FAMILY_GROUPS.get(part, {part})
    sel = np.array([f in want for f in fam])
    m = np.zeros(M.shape, bool)
    m[M] = sel[inv.ravel()]
    # rule: a material covers the region's big connected pieces, not thin lines of the same colour drawn elsewhere
    # on the object (a stump's ring lines, the dark edge of a gold trim)
    from scipy import ndimage
    lab, n = ndimage.label(m)
    if n > 1:
        sz = np.bincount(lab.ravel())
        sz[0] = 0
        big = sz >= max(30, .2 * sz.max())
        m = big[lab]
    return m


def _runs(M, axis):
    """length of the run of True each pixel belongs to, along rows (axis 1) or columns (axis 0)"""
    X = M if axis == 1 else M.T
    out = np.zeros(X.shape, int)
    for i in range(X.shape[0]):
        row = X[i]
        if not row.any():
            continue
        d = np.diff(np.concatenate(([0], row.astype(int), [0])))
        st, en = np.nonzero(d == 1)[0], np.nonzero(d == -1)[0]
        for a, b in zip(st, en):
            out[i, a:b] = b - a
    return out if axis == 1 else out.T


def _busy(A, M):
    """share of the region's pixels whose right / lower neighbour (inside the region) has another colour: cel-banded flat
    surfaces are ~.03-.08, drawn bricks / blocks / rings .2+"""
    Ai = np.round(A).astype(np.int64)
    k = (Ai[..., 0] << 16) | (Ai[..., 1] << 8) | Ai[..., 2]
    # thin drawn lines: a pixel unlike both opposite neighbours, which agree with each other (mortar, seams, rings);
    # cel band borders are steps, not lines
    c = k[1:-1, 1:-1]
    m = M[1:-1, 1:-1] & M[1:-1, :-2] & M[1:-1, 2:] & M[:-2, 1:-1] & M[2:, 1:-1]
    hl = (k[1:-1, :-2] == k[1:-1, 2:]) & (k[1:-1, :-2] != c)
    vl = (k[:-2, 1:-1] == k[2:, 1:-1]) & (k[:-2, 1:-1] != c)
    return ((hl | vl) & m).sum() / max(1, m.sum())


def paint_all(cv, A, I, trace):
    """the pass: called by pixelart.finish after the cel bands are smoothed (A: HxWx3 float, I: HxW ids)"""
    if not on() or getattr(cv, "ss", 2) != 1:
        return A
    reqs = list(getattr(cv, "mat_req", []))
    id_concept = getattr(cv, "id_concept", {}) or {}
    id_inst = getattr(cv, "id_inst", {}) or {}
    asked = {r[0] for r in reqs}
    for oid, c in id_concept.items():
        if oid in asked:
            continue
        it = id_inst.get(oid)
        if it is not None and getattr(it, "form_skip", False):
            continue
        m = getattr(it, "material", None) if it is not None else None
        if m in MADE_OF:
            name, kw = MADE_OF[m]
            own = [r for r in CONCEPT_MAT.get(c, ()) if r[1] == name]
            if own:   # the concept's own spec (a wooden boat: planks on the hull only, laid horizontally)
                reqs.append((oid, name, "dom" if own[0][0] == "brown" else own[0][0], own[0][2]))
                continue
            reqs.append((oid, name, "all" if name not in ("wood", "stone", "brick") else "dom", kw))
            continue
        if m:
            continue   # tints, patterns and other made-of materials keep their own look
        if c == "person" and it is not None and on("armour") and (
                any((o or {}).get("kind") in ("armor", "armour") for o in ((getattr(it, "attrs", None) or {}).get("outfit") or []))
                or (getattr(it, "word", "") or "") in ("knight", "knights", "paladin", "crusader")):
            c = "knight"   # rule: armour is polished metal - a highlight streak on every plate (critic5: knight = boxy robot)
        for part, name, kw in CONCEPT_MAT.get(c, ()):
            reqs.append((oid, name, part, kw))
    if not reqs:
        return A
    keep = getattr(cv, "tex_keep", None)
    if keep is None:
        keep = cv.tex_keep = set()
    u = cv.h / 128.0
    ldx = getattr(cv, "light_dx", 0)
    try:
        from . import formlight as _fl   # the form lane's shared per-object light (if present)
    except Exception:
        _fl = None
    done = []
    A = A.copy()
    for oid, name, part, kw in reqs:
        fn = MATS.get(name)
        if fn is None or not on(name):
            continue
        M = _part_mask(A, I, oid, part)
        if id_concept.get(oid) == "tree" and name in ("bark", "foliage") and _EXP.get("treeparts", "1") != "0":
            # wave 14 (craft): a tree's bark is its narrow trunk, its foliage the wide crown whatever its colour - an
            # autumn crown is orange / red, matched the "brown" bark family and got vertical furrows (a barcode canopy)
            O_ = I == oid
            ys_, xs_ = np.nonzero(O_)
            narrow = O_ & (_runs(O_, 1) <= max(3, .3 * (xs_.max() - xs_.min() + 1)))
            M = (M & narrow) if name == "bark" else ((M | (O_ & ~narrow)) if M.sum() < 40 else M & ~narrow)
        if M.sum() < 40:
            continue
        light = None
        if _fl is not None and hasattr(_fl, "light"):
            try:
                light = _fl.light(cv, oid)
            except Exception:
                light = None
        bz = _busy(A, M)
        if bz > float(_EXP.get("mat_busy", .05)):
            done.append("%s skip(already textured %.2f)" % (id_concept.get(oid, oid), bz))
            continue   # rule: never texture a surface the concept already drew texture on (pyramid blocks, brick fireplace)
        if "rows" in kw:   # only a band of the object's height (a boat's hull, not its sail)
            oy = np.nonzero(I == oid)[0]
            a, b = kw["rows"]
            yy = np.arange(M.shape[0])[:, None]
            M = M & (yy >= oy.min() + a * (oy.max() - oy.min())) & (yy <= oy.min() + b * (oy.max() - oy.min()))
            kw = {k: v for k, v in kw.items() if k != "rows"}
        if name == "wood" and "dir" not in kw:
            ys, xs = np.nonzero(M)
            kw = dict(kw, dir="h" if (xs.max() - xs.min()) > 1.3 * (ys.max() - ys.min()) else "v")
        if name == "wood":
            # rule (critic5: bamboo legs): planks only where the surface is wide across the boards - thin parts (table
            # legs, posts, rails) keep their plain bands
            M = M & (_runs(M, 1 if kw.get("dir") == "h" else 0) >= max(5, 4 * u))
            if M.sum() < 40:
                continue
        part_ = Part(A, M, light)
        P = Painter(A, part_, keep)
        it = id_inst.get(oid)
        fn(P, u, ldx, seed=(getattr(it, "k", 0) or 0) + oid * 7, **kw)
        done.append("%s=%s(%d, busy %.2f)" % (id_concept.get(oid, oid), name, P.n, bz))
    if done:
        trace.append("matpx: material marks " + ", ".join(done))
    return A
