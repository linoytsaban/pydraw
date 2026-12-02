"""Anime / cel / cartoon / comic / manga portrait (wave 18, anime lane). Pure code, CPU, no images or models.

Draws head + neck + shoulders + collar in the ARTIST'S ORDER (copy_rules C9) from a style canon with RANGES (A1), the
person's params and a pose (front or three-quarter):
    back hair -> shoulders/clothes -> neck -> (ears behind) -> face plate -> (ear in 3/4) -> designed shadows (A2)
    -> blush, eyes (A4), nose, mouth (A7) -> front hair: cap, bangs, side locks as ribbons with a dark half (A6)
    -> generated hair highlight (A6) -> brows over the bangs, deferred interior ink (A5).
Every shape is inked as it is laid (A5), so later shapes hide earlier lines (occlusion for free).

Sources for every canon number (never one picture's coordinates):
  docs/research18/copy_rules.md A1-A7 (Wikipe-tan study: ONE example, so only as one end of a range),
  docs/research17/styles.md table E (anime shounen/shoujo rows: eye_y 0.55e, eye_h 0.12-0.16e, line 0.015-0.02e,
  2-3 tones), rules 25/26/28 (one shadow tone per material, cast shadows under hair and chin, highlight band),
  docs/research17/faces.md F32-F36 (eye one eye apart, L-mark nose, small pouty mouth, tsurime/tareme +-12 deg,
  lash length by sex, highlights on the light side), G37-G39, H table (anime eye 0.50-0.55, V chin),
  docs/research17/units/hair2.md H2-3 (lift 0.06-0.12 H, short/curly to 0.15), H2-5, H2-10..H2-16, recipes s.10.

Interfaces (the kit lane owns pydraw/figure/{kit,canon,layout,hairlayout}.py; until those land this module carries
small stand-ins with the same roles, marked STAND-IN):
    params_from_prompt(prompt, seed) -> dict          STAND-IN for layout.params
    layout(params, size)               -> Layout      STAND-IN for layout.layout (head units -> pixels)
    hair_layout(params)                -> dict        STAND-IN for hairlayout.hair_layout
    draw(lay, hl, params)              -> uint8 HxWx3 (the anime renderer: this lane's product)
    render(prompt, seed=0, size=512)   -> uint8 HxWx3
Knob: PYDRAW_EXP anime2d=0 makes render() return None (callers fall back to their old path).
"""
import os
import re
import numpy as np
from PIL import Image, ImageDraw

F32 = np.float32


def knob(name, default=1.0):
    ev = dict(kv.split("=") for kv in os.environ.get("PYDRAW_EXP", "").split(",") if "=" in kv)
    try:
        return float(ev.get(name, default))
    except ValueError:
        return default


# ====================================================================================== 2D primitives (STAND-IN kit)
SS = 4      # supersampling for coverage (analytic-quality AA at the final size; no image files)


def crv(pts, closed=True, n=8):
    """Catmull-Rom through pts, n samples per span (from out/copy17/anime/code/kit2d.py, reusable code)"""
    P = np.asarray(pts, float)
    if len(P) < 3:
        return np.vstack([np.linspace(P[0], P[-1], n + 1)]) if len(P) == 2 else P
    Q = np.vstack([P[-1], P, P[0], P[1]]) if closed else np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    t = np.linspace(0, 1, n, endpoint=False)[:, None]
    out = []
    for i in range(1, len(Q) - 2):
        p0, p1, p2, p3 = Q[i - 1], Q[i], Q[i + 1], Q[i + 2]
        out.append(0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                          + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    if not closed:
        out.append(P[-1][None])
    return np.vstack(out)


def poly_pts(pts, sharp=(), n=8):
    """closed curve through pts; indices in `sharp` are corners (lock tips, spike gaps) - kit2d.poly_pts"""
    if not sharp:
        return crv(pts, True, n)
    P = list(pts)
    m = len(P)
    sharp = sorted(set(i % m for i in sharp))
    segs = []
    for j, s in enumerate(sharp):
        e = sharp[(j + 1) % len(sharp)]
        idx = list(range(s, e + 1)) if e > s else list(range(s, m)) + list(range(0, e + 1))
        seg = [P[i] for i in idx]
        if len(seg) == 2:
            segs.append(np.linspace(seg[0], seg[1], n + 1)[:-1])
        else:
            segs.append(crv(seg, False, n)[:-1])
    return np.vstack(segs)


class Canvas:
    """float RGB canvas; shapes return full-frame coverage so later shapes can be clipped to them"""

    def __init__(self, S, bg):
        self.S = S
        self.img = np.ones((S, S, 3), F32) * np.asarray(bg, F32) / 255.0

    def _box(self, P, pad):
        x0 = int(max(0, np.floor(P[:, 0].min() - pad)))
        y0 = int(max(0, np.floor(P[:, 1].min() - pad)))
        x1 = int(min(self.S, np.ceil(P[:, 0].max() + pad)))
        y1 = int(min(self.S, np.ceil(P[:, 1].max() + pad)))
        return x0, y0, x1, y1

    def _down(self, m, box):
        x0, y0, x1, y1 = box
        a = np.asarray(m, F32).reshape(y1 - y0, SS, x1 - x0, SS).mean((1, 3)) / 255.0
        cov = np.zeros((self.S, self.S), F32)
        cov[y0:y1, x0:x1] = a
        return cov

    def cover(self, P):
        P = np.asarray(P, float)
        box = self._box(P, 2)
        x0, y0, x1, y1 = box
        if x1 <= x0 or y1 <= y0 or len(P) < 3:
            return np.zeros((self.S, self.S), F32)
        m = Image.new("L", ((x1 - x0) * SS, (y1 - y0) * SS), 0)
        ImageDraw.Draw(m).polygon([((x - x0) * SS, (y - y0) * SS) for x, y in P], fill=255)
        return self._down(m, box)

    def stroke_cov(self, P, w, closed=False):
        P = np.asarray(P, float)
        w = np.broadcast_to(np.asarray(w, float), (len(P),)).copy()
        if closed:
            P = np.vstack([P, P[:1]])
            w = np.append(w, w[0])
        box = self._box(P, w.max() / 2 + 2)
        x0, y0, x1, y1 = box
        if x1 <= x0 or y1 <= y0:
            return np.zeros((self.S, self.S), F32)
        m = Image.new("L", ((x1 - x0) * SS, (y1 - y0) * SS), 0)
        d = ImageDraw.Draw(m)
        Q = (P - [x0, y0]) * SS
        r = w * SS / 2
        for i in range(len(Q) - 1):
            a, b = Q[i], Q[i + 1]
            t = b - a
            L = np.hypot(*t)
            if L < 1e-6:
                continue
            nrm = np.array([-t[1], t[0]]) / L
            d.polygon([tuple(a + nrm * r[i]), tuple(b + nrm * r[i + 1]), tuple(b - nrm * r[i + 1]),
                       tuple(a - nrm * r[i])], fill=255)
        for i in range(len(Q)):
            if r[i] > .35:
                d.ellipse([Q[i][0] - r[i], Q[i][1] - r[i], Q[i][0] + r[i], Q[i][1] + r[i]], fill=255)
        return self._down(m, box)

    def paint(self, cov, col, alpha=1.0):
        a = (np.clip(cov, 0, 1) * alpha)[..., None]
        self.img = self.img * (1 - a) + np.asarray(col, F32)[None, None] / 255.0 * a

    def fill(self, P, col, clip=None, alpha=1.0):
        c = self.cover(P)
        if clip is not None:
            c = c * clip
        self.paint(c, col, alpha)
        return c

    def line(self, P, w, col, clip=None, closed=False, alpha=1.0):
        c = self.stroke_cov(P, w, closed)
        if clip is not None:
            c = c * clip
        self.paint(c, col, alpha)
        return c

    def u8(self):
        return (np.clip(self.img, 0, 1) * 255 + .5).astype(np.uint8)


def taper(n, w0, w1=None, wmid=None, ends=0.15):
    """pen taper: thin -> wmid -> thin (kit2d.taper)"""
    t = np.linspace(0, 1, n)
    wm = w0 if wmid is None else wmid
    w1 = w0 if w1 is None else w1
    base = np.where(t < .5, w0 + (wm - w0) * t * 2, wm + (w1 - wm) * (t - .5) * 2)
    env = np.clip(np.minimum(t, 1 - t) / max(ends, 1e-3), 0, 1) ** .6
    return base * (.25 + .75 * env)


def ribbon(P, w):
    """closed polygon of a ribbon of per-point width w along polyline P; returns (poly, left, right)"""
    P = np.asarray(P, float)
    T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9
    N = np.stack([-T[:, 1], T[:, 0]], 1)
    L, R = P + N * w[:, None] / 2, P - N * w[:, None] / 2
    return np.vstack([L, R[::-1]]), L, R


# ====================================================================================== colour helpers (A3)
def _hsv(c):
    import colorsys
    return colorsys.rgb_to_hsv(*(np.asarray(c, float) / 255))


def _rgb(h, s, v):
    import colorsys
    return tuple(int(round(x * 255)) for x in colorsys.hsv_to_rgb(h % 1, min(max(s, 0), 1), min(max(v, 0), 1)))


def mul(c, m):
    return tuple(int(np.clip(round(a * b), 0, 255)) for a, b in zip(c, m))


def mix(a, b, t):
    return tuple(int(round(x + (y - x) * t)) for x, y in zip(a, b))


INK = (50, 45, 35)                       # A3: warm near-black ink
SKIN_SH_MUL = (0.92, 0.77, 0.64)         # A3: skin shadow, warmer, never purple
HAIR_SH_MUL = (0.66, 0.72, 0.74)         # A3 (one reference): used only as the value step; hue kept below


def skin_shadow(c):
    """A3 skin shadow x(0.92,0.77,0.64) taken to the power 0.72 (one reference's multiplier made the shadow band too
    deep for the DEV range: critic10 skin_band_rel DEV 0.21-0.51, ours was 0.65-0.80) for light skin; deep skin gets the same warm direction with a smaller value
    drop (a 0.64 blue multiplier on brown skin goes muddy-red; research17 rule 25: shadow a little darker, hue-shifted)"""
    v = max(c) / 255.0
    # relative band depth roughly constant across skin values (critic10 skin_band_rel is relative to the face L*):
    # light skin a shallower step, deep skin a deeper one
    e = float(np.interp(v, [.45, .95], [1.0, .55]))
    return mul(c, [m ** e for m in SKIN_SH_MUL])


def hair_tones(c):
    """hair base / shadow / deep / highlight in the SAME hue (A3: hair shadow keeps the hue; A6 light:dark ~50/50).
    Cel convention (styles.md r25 "one shadow a little darker than the base"): a near-black base would leave no room
    for the shadow step, so very dark hair is lifted to a dark blue-grey/brown base (value >= 0.30) - black hair is
    drawn as its shadow structure, not as a black hole."""
    h, s, v = _hsv(c)
    if v < .30:
        s = max(s, .18) if s > .05 else .16
        h = h if s > .05 and _hsv(c)[1] > .05 else .68
        v = .30
    sh = _rgb(h + .01, min(1, s * 1.12 + .04), v * .70)
    deep = _rgb(h + .02, min(1, s * 1.2 + .06), v * .50)
    hi = _rgb(h, s * .35, min(1, v * 1.25 + .25))
    return c, sh, deep, hi


def cloth_shadow(c):
    """A3: white cloth -> neutral grey x0.83; coloured cloth keeps its hue, one step darker"""
    h, s, v = _hsv(c)
    if s < .12:
        return mul(c, (.83, .83, .83))
    return _rgb(h + .01, min(1, s * 1.08), v * .74)


# palettes = ranges of anime base colours (cel base tones are lighter and cleaner than photo colours: styles.md r25)
SKINS = {"light": (252, 228, 206), "fair": (250, 222, 196), "medium": (238, 196, 158), "tan": (218, 170, 128),
         "brown": (176, 122, 86), "dark": (124, 82, 58)}
HAIRS = {"black": (62, 60, 78), "brown": (128, 86, 60), "dark brown": (88, 60, 46), "blonde": (240, 208, 128),
         "red": (196, 82, 52), "auburn": (150, 66, 44), "grey": (176, 176, 182), "white": (232, 232, 236),
         "silver": (200, 204, 214), "blue": (96, 140, 196), "pink": (240, 150, 178), "green": (100, 170, 120),
         "purple": (140, 104, 176), "orange": (236, 140, 64), "teal": (80, 160, 164)}
EYES = {"blue": (70, 120, 200), "brown": (120, 76, 48), "green": (70, 140, 80), "grey": (110, 120, 136),
        "hazel": (140, 110, 60), "black": (60, 52, 50), "amber": (196, 130, 40), "red": (190, 50, 50),
        "purple": (130, 80, 170), "violet": (130, 80, 170)}
CLOTHES = {"white": (240, 238, 232), "black": (52, 52, 60), "red": (200, 60, 60), "blue": (70, 110, 190),
           "navy": (40, 52, 90), "green": (70, 140, 90), "yellow": (240, 200, 80), "pink": (236, 150, 170),
           "purple": (130, 90, 170), "grey": (150, 150, 156), "gray": (150, 150, 156), "brown": (130, 90, 60),
           "orange": (230, 130, 60), "teal": (60, 150, 150), "beige": (220, 200, 170), "cream": (240, 230, 205)}
BGS = [(236, 240, 246), (246, 238, 232), (238, 244, 236), (246, 236, 240), (240, 238, 248)]


# ====================================================================================== params (STAND-IN for layout)
def _has(words, *ks):
    return any(k in words for k in ks)


def params_from_prompt(prompt, seed=0):
    """prompt words + seed -> person params. STAND-IN until pydraw/figure/layout.py posts its params; same keys."""
    rng = np.random.default_rng(seed * 7919 + 17)
    t = prompt.lower().replace("-", " ")
    w = set(re.findall(r"[a-z]+", t))
    if _has(w, "baby", "toddler", "child", "kid", "boy", "girl", "little", "children", "schoolboy", "schoolgirl") \
            and not _has(w, "teen", "teenage", "teenager", "old", "elderly"):
        age = "child"
    elif _has(w, "teen", "teenage", "teenager", "student", "highschool", "adolescent", "youth"):
        age = "teen"
    elif _has(w, "old", "elderly", "grandmother", "grandfather", "grandma", "grandpa", "aged", "senior", "granny"):
        age = "elderly"
    else:
        age = "adult"
    if _has(w, "woman", "girl", "female", "lady", "grandmother", "grandma", "granny", "she", "her", "mother",
            "schoolgirl", "queen", "princess", "actress", "women"):
        sex = "f"
    elif _has(w, "man", "boy", "male", "guy", "grandfather", "grandpa", "he", "his", "father", "schoolboy", "king",
              "prince", "gentleman", "men"):
        sex = "m"
    else:
        sex = "f" if rng.random() < .5 else "m"
    # hair style (hair2.md s.10: short, long straight, shoulder bob, ponytail, curly, bun)
    if _has(w, "ponytail", "pony"):
        hs = "ponytail"
    elif _has(w, "bun", "buns", "updo", "chignon"):
        hs = "bun"
    elif _has(w, "curly", "afro", "curls", "coily", "frizzy", "wavy"):
        hs = "curly"
    elif _has(w, "bob", "shoulder") or "shoulder length" in t:
        hs = "bob"
    elif _has(w, "long"):
        hs = "long"
    elif _has(w, "short", "cropped", "buzzed", "spiky", "pixie", "crew"):
        hs = "short"
    else:
        r = rng.random()
        if sex == "m":
            hs = "short" if r < .85 else "curly"
        elif age == "elderly":
            hs = "bun" if r < .4 else "bob" if r < .8 else "short"
        else:
            hs = "long" if r < .4 else "bob" if r < .65 else "ponytail" if r < .85 else "short"
    # colours: the word before "hair" / "eyes" / "skin" / garment, else seeded defaults
    def before(noun, table):
        m = re.findall(r"((?:[a-z]+ ){1,2})" + noun, t + " ")
        for g in [x for grp in m for x in grp.split()][::-1]:
            for k in table:
                if g == k or (g == "blond" and k == "blonde") or (g == "golden" and k == "blonde") or \
                        (g == "gray" and k == "grey") or (g == "ginger" and k == "red"):
                    return k
        return None
    hc = None
    for noun in ("hair", "ponytail", "bob", "bun", "curls", "braid", "afro", "locks"):
        hc = hc or before(noun, HAIRS)
    if hc is None:
        for k in ("blonde", "blond", "redhead", "ginger", "brunette"):
            if k in w:
                hc = {"blond": "blonde", "redhead": "red", "ginger": "red", "brunette": "brown"}.get(k, k)
    if hc is None:
        hc = "grey" if age == "elderly" and rng.random() < .55 else \
            "white" if age == "elderly" else ["black", "brown", "dark brown", "blonde", "black", "brown"][rng.integers(6)]
    ec = before("eye", EYES) or ("blue" if hc in ("blonde", "blue", "silver") else
                                 ["brown", "brown", "blue", "green", "grey"][rng.integers(5)])
    sk = None
    for k, v in (("dark", "dark"), ("black", "dark"), ("deep", "dark"), ("brown", "brown"), ("tan", "tan"),
                 ("tanned", "tan"), ("olive", "medium"), ("fair", "fair"), ("pale", "light"), ("light", "light")):
        if re.search(r"\b" + k + r"(?: |\-)?(?:skin|skinned|complexion)", t):
            sk = v
            break
    if sk is None:
        sk = ["light", "fair", "medium", "tan", "brown", "dark"][rng.integers(6)]
    # pose
    yaw = 0.0
    if re.search(r"three ?quarter|3/4|turned|turning|looking (?:left|right|aside|away|to the side)|side view|angle", t):
        yaw = 0.52 * (1 if "right" in w else -1 if "left" in w else (1 if rng.random() < .5 else -1))
    smile = 1.0 if _has(w, "smiling", "smile", "smiles", "happy", "cheerful", "grinning", "joyful") else 0.0
    garment, gcol = "shirt", None
    for g in ("hoodie", "sweater", "jumper", "turtleneck", "suit", "jacket", "blazer", "dress", "shirt", "tshirt",
              "t", "uniform", "blouse", "kimono", "coat", "cardigan", "top"):
        if g in w:
            garment = {"jumper": "sweater", "blazer": "suit", "jacket": "suit", "t": "tshirt",
                       "blouse": "shirt", "top": "tshirt", "coat": "suit", "cardigan": "sweater"}.get(g, g)
            gcol = before({"tshirt": "t shirt", "t": "t shirt"}.get(g, g), CLOTHES)
            break
    else:
        # unnamed garment: seeded by prompt AND seed, weighted by age (kids: tees/hoodies; elders: shirts/knits)
        import zlib
        gr = np.random.default_rng(zlib.crc32(t.encode()) + seed * 101)
        opts = {"child": ["tshirt", "hoodie", "sweater", "tshirt", "vneck"],
                "teen": ["tshirt", "hoodie", "shirt", "vneck", "sweater", "turtleneck"],
                "adult": ["tshirt", "shirt", "sweater", "vneck", "turtleneck", "hoodie", "suit"],
                "elderly": ["shirt", "sweater", "turtleneck", "vneck", "suit"]}[age]
        garment = opts[int(gr.integers(len(opts)))]
    if gcol is None:
        import zlib
        gr2 = np.random.default_rng(zlib.crc32(t.encode()) * 3 + seed * 7 + 1)
        gcol = list(CLOTHES)[int(gr2.integers(len(CLOTHES)))]
    return dict(age=age, sex=sex, hair_style=hs, hair_color=hc, eye_color=ec, skin=sk, yaw=float(yaw), pitch=0.0,
                roll=0.0, smile=smile, garment=garment, garment_color=gcol, seed=int(seed), glasses=_has(w, "glasses"))


# ====================================================================================== canon (A1 as ranges)
def _lerp(r, t):
    return r[0] + (r[1] - r[0]) * t


# Each value is a RANGE in head heights H (crown = 0, chin = 1). The person picks a point in the range from age/sex
# (t) plus a small seeded jitter. Ends of the ranges: Wikipe-tan study A1 (child-like end) and research17 styles.md
# table E / faces.md H (adult: eye line 0.50-0.55 of the head incl. hair => ~0.58-0.62 from the skull crown).
CANON = dict(
    eye_y=(0.585, 0.665),        # A1 0.66 (child end); faces.md H anime 0.50-0.55 of head+hair (adult end)
    eye_w=(0.20, 0.265),         # A1 0.24; critic10 DEV anime eye dark width 0.29-0.39 of the face width (7 refs)
    eye_h_ratio=(0.55, 1.0),     # opening height / width: male adult narrow (styles.md shounen eye_h .12) .. child 1.0
    eye_sep=(0.32, 0.37),        # A1 0.33; critic10 DEV iod / face width 0.52-0.62
    nose_y=(0.78, 0.82),         # A1 0.80
    mouth_y=(0.88, 0.915),       # A1 0.91
    mouth_w=(0.08, 0.12),        # A1 closed width 0.10
    neck_hw=(0.075, 0.115),      # A1 neck width 0.17 (half .085); male wider
    skull_hw=(0.37, 0.44),       # head width / H: anime heads wide (Wikipe-tan face ~0.8 H wide); child widest
    jaw_hw=(0.21, 0.31),         # V chin small jaw (faces.md H), male/child wider
    chin_hw=(0.035, 0.10),
    sh_hw=(0.55, 0.88),          # A1 head:shoulders ~1.2:1 (child); styles.md sh_w 1.1-2.0 head widths (e)
    line=(0.0072, 0.0095),       # A5 0.0076 H; styles.md anime line 0.015-0.02 of height e (a looser end)
    bang_end=(0.40, 0.60),       # A6 bangs end 0.56-0.60 (eye level, long styles); shorter for short male cuts
    gap_peak=(0.28, 0.36),       # A6 spike gaps peaking at 0.30-0.36 H
)


def canon_for(p):
    rng = np.random.default_rng(p.get("seed", 0) * 131 + 5)
    j = lambda: (rng.random() - .5) * .25                     # seed jitter, a quarter of the range at most
    age, fem = p["age"], p["sex"] == "f"
    youth = {"child": 1.0, "teen": .62, "adult": .3, "elderly": .15}[age]
    c = {}
    c["eye_y"] = _lerp(CANON["eye_y"], np.clip(youth * .9 + (.1 if fem else 0) + j() * .3, 0, 1))
    c["eye_w"] = _lerp(CANON["eye_w"], np.clip(youth * .75 + (.18 if fem else 0) + j() * .3, 0, 1))
    c["eye_hr"] = _lerp(CANON["eye_h_ratio"], np.clip(youth * .6 + (.32 if fem else 0) - (.15 if age == "elderly" else 0)
                                                     + j() * .4, 0, 1))
    c["eye_sep"] = _lerp(CANON["eye_sep"], np.clip(.5 + youth * .3 + j(), 0, 1))
    c["nose_y"] = _lerp(CANON["nose_y"], np.clip(.5 + j(), 0, 1))
    c["mouth_y"] = _lerp(CANON["mouth_y"], np.clip(.5 + youth * .3 + j(), 0, 1))
    c["mouth_w"] = _lerp(CANON["mouth_w"], np.clip(.35 + (.0 if fem else .35) + j(), 0, 1))
    c["neck_hw"] = _lerp(CANON["neck_hw"], np.clip((.15 if fem else .75) - (.15 if age == "child" else 0) + j(), 0, 1))
    c["skull_hw"] = _lerp(CANON["skull_hw"], np.clip(youth * .8 + (0 if fem else .12) + j(), 0, 1))
    c["jaw_hw"] = _lerp(CANON["jaw_hw"], np.clip((.15 if fem else .7) + (.45 if age == "child" else 0) + j(), 0, 1))
    c["chin_hw"] = _lerp(CANON["chin_hw"], np.clip((.1 if fem else .75) + (.35 if age == "child" else 0) + j(), 0, 1))
    c["sh_hw"] = _lerp(CANON["sh_hw"], np.clip({"child": 0, "teen": .3, "adult": .55, "elderly": .5}[age]
                                               + (0 if fem else .4) + j(), 0, 1))
    c["line"] = _lerp(CANON["line"], np.clip(.5 + j(), 0, 1))
    c["youth"] = youth
    ay = p.get("age_years")
    if ay is not None and ay < 5:
        # babies / toddlers: the anatomical age delta beyond the child end of the range (pydraw.anatomy.head._age_row,
        # Loomis/Bridgman tables via wave 17; same source as the kit canon): bigger cranium, lower feature lines,
        # round cheeks and chin, tiny nose and mouth, almost no neck, narrow shoulders
        from pydraw.anatomy.head import _age_row
        kid, ref = _age_row(float(ay)), _age_row(7.0)
        c["eye_y"] += kid[2] - ref[2]
        c["nose_y"] += kid[3] - ref[3] + .01
        c["mouth_y"] = min(.95, c["mouth_y"] + (kid[4] - ref[4]) + .01)
        c["skull_hw"] = CANON["skull_hw"][1] + .02 * (kid[5] / ref[5])
        c["jaw_hw"] = CANON["jaw_hw"][1] + .03
        c["chin_hw"] = CANON["chin_hw"][1] + .03
        c["eye_w"] = CANON["eye_w"][1]
        c["eye_hr"] = 1.0
        c["mouth_w"] = CANON["mouth_w"][0] * .75
        c["neck_hw"] = CANON["neck_hw"][0] * .95
        c["sh_hw"] = CANON["sh_hw"][0] * (.80 + .05 * ay)
        c["baby"] = 1.0 - ay / 5.0
    return c


# ====================================================================================== layout (STAND-IN)
class Layout:
    """head-unit model -> pixels. Head units: u right, v down from the skull crown (0) to the chin (1), z toward the
    viewer. Sections: half-width a(v), front zf(v), back zb(v). A yaw rotation about the vertical axis projects
    x = u cos(yaw) + z sin(yaw); the silhouette of a section is x_c +- sqrt((a cos)^2 + (b sin)^2) (an ellipse
    section; this is how 3/4 views get the straight far contour and the pointed chin, X9 / A4)."""

    def __init__(self, p, size=512):
        self.p, self.S = p, size
        self.c = c = canon_for(p)
        self.yaw = p.get("yaw", 0.0)
        self.Hpx = size * (0.43 if p["age"] != "child" else 0.47)       # head ~ 45% of a portrait frame
        self.cy0 = size * (0.17 if p["hair_style"] not in ("bun", "curly") else 0.21)
        self.cx = size * 0.5 - np.sin(self.yaw) * size * 0.04
        if p.get("place"):                                               # the kit layout's framing (shared by styles)
            self.Hpx, self.cy0, self.cx = p["place"]
        R, aj, ac = c["skull_hw"], c["jaw_hw"], c["chin_hw"]
        self.R = R
        fem = p["sex"] == "f"
        old = p["age"] == "elderly"
        vk = np.array([0.0, .05, .12, .22, .33, .45, .52, .60, .68, .76, .84, .91, .96, 1.0])
        crane = lambda v: R * np.sqrt(np.clip(1 - ((.45 - v) / .45) ** 2, 0, 1))
        a_cheek = R * (.98 if p["age"] == "child" else .95)
        # below the eyes the anime face tapers at once toward the V chin (critic10 DEV iod / face width at the nose
        # 0.52-0.62: the cheek line at the nose is ~0.55-0.6 of the face, not the cranium width)
        a76 = aj + (a_cheek - aj) * (.42 if fem else .55) + (.02 if p["age"] == "child" else 0)
        ak = np.array([crane(0) + .02, crane(.05), crane(.12), crane(.22), crane(.33), R, R * .995, a_cheek * .995,
                       a_cheek * .96, a76, aj, (aj + ac) * (.55 if fem else .62), ac * 1.25 + .01, ac])
        if old:
            ak[9:12] *= 1.02
        zfk = np.array([.0, .2, .3, .37, .41, .43, .43, .43, .43, .43, .42, .41, .39, .37])
        # back of the skull: deeper than the face is wide (head length ~1.3x width; the ear sits mid-depth, so the
        # cranium shows behind it in 3/4), the nape and jaw angle below it
        zbk = np.array([.0, -.22, -.34, -.44, -.48, -.49, -.48, -.45, -.36, -.24, -.08, .10, .24, .33])
        self._vk, self._ak, self._zfk, self._zbk = vk, ak, zfk, zbk

    # ---- section functions (smooth monotone interpolation)
    def _i(self, k, v):
        from scipy.interpolate import PchipInterpolator
        return PchipInterpolator(self._vk, k, extrapolate=True)(np.clip(v, 0, 1))

    def a(self, v):
        return self._i(self._ak, v)

    def zc_b(self, v):
        zf, zb = self._i(self._zfk, v), self._i(self._zbk, v)
        return (zf + zb) / 2, (zf - zb) / 2

    def px(self, x, v):
        """head-plane (already rotated) x and v -> pixel"""
        return np.stack([self.cx + np.asarray(x) * self.Hpx, self.cy0 + np.asarray(v) * self.Hpx], -1)

    def silhouette_x(self, v, lift=0.0, side=1):
        a = self.a(v) + lift
        zc, b = self.zc_b(v)
        b = b + lift
        cs, sn = np.cos(self.yaw), np.sin(self.yaw)
        return zc * sn + side * np.sqrt((a * cs) ** 2 + (b * sn) ** 2)

    def surf(self, u, v, lift=0.0, flat=0.55):
        """a point on the FRONT surface at (u, v), projected (x, v). `flat` flattens the face plane for features so
        the far eye stays ~0.6x the near one (A4) instead of the anatomical ~0.4x"""
        u, v = np.asarray(u, float), np.asarray(v, float)
        a = self.a(v) + lift
        zc, b = self.zc_b(v)
        q = np.clip(1 - (u / np.maximum(a, 1e-3)) ** 2, 0, 1)
        z = zc + (b + lift) * (flat + (1 - flat) * np.sqrt(q)) * np.sqrt(q) ** flat
        return u * np.cos(self.yaw) + z * np.sin(self.yaw)

    def P(self, u, v, lift=0.0, z=None, flat=0.55):
        """project a head-unit point to pixels; z=None = on the front surface"""
        u, v = np.asarray(u, float), np.asarray(v, float)
        x = self.surf(u, v, lift, flat) if z is None else u * np.cos(self.yaw) + z * np.sin(self.yaw)
        return self.px(x, v)

    def contour_x(self, v, side):
        """the face contour; in 3/4 the FAR side runs from the cheekbone (a small bump under the eye) in a straight,
        slightly convex line to a pointed chin (X9: "far contour straight, chin pointed"; anime 3/4 convention)"""
        v = np.asarray(v, float)
        x = self.silhouette_x(v, 0, side)
        if abs(self.yaw) < .05 or side != np.sign(self.yaw) or self.c.get("baby", 0) > .3:
            return x                         # (babies keep the round contour: no straight far line, no pointed chin)
        v1 = self.c["eye_y"] + .03
        x1 = float(self.silhouette_x(np.array([v1]), 0, side)[0])
        x2 = float(self.silhouette_x(np.array([1.0]), 0, side)[0])
        t = np.clip((v - v1) / (1 - v1), 0, 1)
        line = x1 + (x2 - x1) * t ** 1.6
        bump = side * .012 * np.exp(-((v - v1 + .01) / .04) ** 2) * min(1, abs(self.yaw) / .4)
        return np.where(v > v1, line, x) + bump

    def face_poly(self, v0=0.0, v1=1.0, n=70):
        v = np.linspace(v0, v1, n)
        L = self.px(self.contour_x(v, -1), v)
        Rr = self.px(self.contour_x(v, 1), v)
        return np.vstack([Rr, L[::-1]])


def layout(p, size=512):
    return Layout(p, size)


# ====================================================================================== hair layout (STAND-IN)
def hair_layout(p):
    """the hair as DATA in head units (shared by all styles; the kit lane owns the real one). Keys:
    style, part (u of the parting, None = no part), lift (top, side), bangs (list of (u_tip, v_tip) with the gap peaks
    between them), side_end (v of the side-lock tips, None = no side locks), back_end (v of the back mass bottom,
    None = none), back_hw (half width at the bottom), tail / bun dicts, curly flag, spikes (top silhouette tips)."""
    rng = np.random.default_rng(p.get("seed", 0) * 977 + 3)
    hs0, fem, age = p["hair_style"], p["sex"] == "f", p["age"]
    hs = {"buzz": "short", "bald": "short"}.get(hs0, hs0)
    part = (rng.random() - .5) * .3 if rng.random() < .7 else 0.0
    if p.get("part_side") is not None:                         # the kit hair layout's parting side
        part = .1 * p["part_side"] + (rng.random() - .5) * .04
    lift_top = {"short": .085, "long": .05, "bob": .06, "ponytail": .035, "curly": .15, "bun": .035}[hs]   # H2-3
    lift_side = {"short": .03, "long": .035, "bob": .045, "ponytail": .02, "curly": .12, "bun": .02}[hs]
    if hs in ("long", "bob"):
        bang_end = _lerp(CANON["bang_end"], .7 + rng.random() * .3)           # A6 eye level 0.56-0.60
    elif hs == "short":
        bang_end = _lerp(CANON["bang_end"], (.0 if not fem else .45) + rng.random() * .3)
    else:
        bang_end = _lerp(CANON["bang_end"], .35 + rng.random() * .4)
    if age == "elderly" and not fem:
        bang_end = .28 + rng.random() * .04                    # receding: forehead shows, no fringe (H2-26)
    nb = int(rng.integers(4, 7)) if hs != "short" or fem else int(rng.integers(5, 8))    # A6: 4-6 bang ribbons
    span = .36 if hs != "curly" else .40
    xs = np.linspace(-span, span, nb + 1)
    xs = xs + np.r_[0, (rng.random(nb - 1) - .5) * (2 * span / nb) * .35, 0]
    bangs = []
    for i in range(nb):
        ut = (xs[i] + xs[i + 1]) / 2 + (part * .3 if abs(part) > 0 else 0)
        centre = 1 - abs(ut) / span                                      # longest in the middle, shorter to the sides
        vt = bang_end - (1 - centre) * .05 + (rng.random() - .5) * .05
        bangs.append((ut, vt))
    gaps = [(xs[i], _lerp(CANON["gap_peak"], rng.random()) - (.06 if hs == "short" and not fem else 0))
            for i in range(1, nb)]
    if age == "elderly" and not fem:
        gaps = [(g[0], .23 + rng.random() * .03) for g in gaps]
    side_end = {"short": .60 if not fem else .74, "long": 1.55 + rng.random() * .2, "bob": .98 + rng.random() * .08,
                "ponytail": .78, "curly": None, "bun": .74}[hs]
    back_end = {"short": None, "long": (side_end or 0) + .05, "bob": (side_end or 0) - .02, "ponytail": None,
                "curly": .95 + rng.random() * .25 if fem else .70, "bun": None}[hs]
    back_hw = {"long": .60, "bob": .50, "curly": .70 if fem else .55}.get(hs, 0)
    spiky = hs == "short" and not fem and rng.random() < .7
    fringe = p.get("fringe")
    if fringe is None:
        fringe = "spiky" if spiky else "full"
    if hs0 == "buzz":
        fringe = "none"
        lift_top, lift_side = .018, .01                         # hair2 H2-25 fades tight to the scalp
        side_end = .58
    spiky = fringe == "spiky"
    if fringe == "none":                                        # forehead shows: a hairline with small V notches
        hv = .22 + rng.random() * .05
        bangs = [(u, hv + .03 * (u / .36) ** 2 + (rng.random() - .5) * .015) for u, _ in bangs]
        gaps = [(u, hv - .025 + .03 * (u / .36) ** 2) for u, _ in gaps]
    elif fringe == "side":                                      # swept away from the parting, longer on the sweep side
        sw = -np.sign(part) or 1.0
        bangs = [(u + sw * .07, v + sw * u * .14) for u, v in bangs]
    hl = dict(style=hs, style0=hs0, part=part, lift=(lift_top, lift_side), bangs=bangs, gaps=gaps, side_end=side_end,
              back_end=back_end, back_hw=back_hw, spiky=spiky, fringe=fringe, seed=p.get("seed", 0))
    if hs == "ponytail":
        s = 1 if rng.random() < .5 else -1                                # H2-15: tie slightly to one side
        if abs(p.get("yaw", 0)) > .05:
            s = -int(np.sign(p["yaw"]))                                    # 3/4: the tail shows behind, ear side
        hl["tail"] = dict(side=s, tie=(.18 * s, .16), out=.58 + rng.random() * .1, end=1.25 + rng.random() * .2,
                          w=.20)
    if hs == "bun":
        hl["bun"] = dict(u=(rng.random() - .5) * .1, v=-.07, r=.15 + rng.random() * .03)
    if hs == "curly":
        hl["curly"] = True
    return hl


# ====================================================================================== the renderer
class _Ink:
    """deferred strokes (A5: interior lines and brows drawn after the hair)"""

    def __init__(self):
        self.items = []


def draw(lay, hl, p):
    S = lay.S
    H = lay.Hpx
    c = lay.c
    rng = np.random.default_rng(p.get("seed", 0) * 31337 + 11)
    fem, age = p["sex"] == "f", p["age"]
    yaw = lay.yaw
    sgn = 1 if yaw > 0.05 else -1 if yaw < -0.05 else (1 if rng.random() < .5 else -1)
    lightdir = sgn                     # light comes from the side the face looks toward; shadow on the ear side (A2a)
    if p.get("light"):
        lightdir = int(p["light"])     # the kit value plan's light side (shared by all styles)
    W = max(1.35, c["line"] * H)       # A5 outline weight
    Wi = W * .7                        # A5 interior lines
    col = p.get("rgb") or {}
    bg = col.get("bg") or BGS[p.get("seed", 0) % len(BGS)]
    cv = Canvas(S, bg)

    skin = col.get("skin") or SKINS[p["skin"]]
    skin_sh = skin_shadow(skin)
    skin_deep = skin_shadow(skin_sh)
    hair, hair_sh, hair_deep, hair_hi = hair_tones(col.get("hair") or HAIRS[p["hair_color"]])
    light_hair = _hsv(hair)[2] > .72 and _hsv(hair)[1] < .45
    if light_hair:
        hair_hi = (255, 255, 255)
    cloth = col.get("cloth") or CLOTHES.get(p["garment_color"], (150, 150, 156))
    cloth_sh = cloth_shadow(cloth)
    inkc = INK

    def shape(P, col, clip=None, line=True, w=W):
        cov = cv.fill(P, col, clip)
        if line:
            cv.line(P, w, inkc, None, closed=True)
        return cov

    def ink(P, w, clip=None, col=None):
        P = np.asarray(P, float)
        ww = taper(len(P), w) if np.isscalar(w) else np.interp(np.linspace(0, 1, len(P)), np.linspace(0, 1, len(w)), w)
        return cv.line(P, ww, col or inkc, clip)

    lt, ls = hl["lift"]
    hs = hl["style"]
    deferred = []

    # ---------------------------------------------------------------- geometry shared by several passes
    face = lay.face_poly()
    # hair cap outer contour: lifted sections; v from vs (side start) over the top
    def cap_outer(v_lo, n=40, lift_t=lt, lift_s=ls):
        v = np.linspace(v_lo, 0, n)
        lift = lift_s + (lift_t - lift_s) * np.clip(1 - v / .45, 0, 1) ** 2
        vv = v - lift_t * np.clip(1 - v / .45, 0, 1) ** 3 * .0
        top_v = -lift_t
        vv = np.where(v < .02, v, v)
        Lx = lay.silhouette_x(v, lift, -1)
        Rx = lay.silhouette_x(v, lift, +1)
        # dome: points near v=0 rise to -lift_t
        vy = v - lift * np.clip(1 - v / .3, 0, 1) ** 1.5
        left = lay.px(Lx, vy)
        right = lay.px(Rx, vy)
        return left, right, top_v

    # ---------------------------------------------------------------- 1 BACK HAIR (behind everything) - A6, H2-10
    shift_back = -np.sin(yaw) * .20                                   # back hair sits behind: shifts away in 3/4
    tail = hl.get("tail")
    if tail is not None:
        s = tail["side"]
        x_tie = tail["tie"][0] * np.cos(yaw) - .35 * np.sin(yaw)
        # question-mark tail (H2-15): out from the tie, then down and a little in; hangs, never flies sideways
        o = tail["out"] * (1 - .42 * min(1.0, abs(yaw) / .5))              # in 3/4 it hangs behind the nape
        spine = np.array([(x_tie, tail["tie"][1]), (x_tie + s * o * .45, .26), (x_tie + s * o * .75, .58),
                          (x_tie + s * o * .78, .95), (x_tie + s * (o * .62), tail["end"])])
        Pt = lay.px(*crv(spine, False, 10).T)
        n = len(Pt)
        tt = np.linspace(0, 1, n)
        wpx = tail["w"] * H * (np.sin(np.clip(tt, .02, 1) * np.pi * .85 + .25) ** .8) * (1 - tt * .55) + 2
        poly, Lr, Rr = ribbon(Pt, wpx)
        covT = shape(poly, hair_sh)
        for k in (-.22, .18):                                          # lit locks inside the tail (copy_b tails method)
            Q = Pt + (Lr - Pt) * k * 2
            cv.line(Q[1:-2], taper(n - 3, wpx.max() * .28, ends=.3), hair, covT)
        # the tie: a small band across the tail near its root (a scrunchie in the cloth colour)
        k0 = max(2, int(.07 * n))
        tdir = Pt[k0 + 1] - Pt[k0 - 1]
        tdir /= np.linalg.norm(tdir) + 1e-9
        nrm = np.array([-tdir[1], tdir[0]])
        tw = wpx[k0] * .62
        tie = np.array([Pt[k0] + nrm * tw - tdir * .018 * H, Pt[k0] + nrm * tw + tdir * .018 * H,
                        Pt[k0] - nrm * tw + tdir * .018 * H, Pt[k0] - nrm * tw - tdir * .018 * H])
        shape(crv(tie, True, 4), cloth if abs(_hsv(cloth)[0] - _hsv(hair)[0]) > .08 else (200, 60, 60), w=Wi)
        # split tip (H2-15)
        tip = Pt[-1]
        for d in (-.06, .05):
            Q = np.array([Pt[-4], tip + np.array([d * H, .02 * H])])
            ink(crv([Pt[-5], (Pt[-4] + Q[1]) / 2, Q[1]], False, 6), Wi)
    if hs == "bun":
        b = hl["bun"]
        bc = lay.px(b["u"] * np.cos(yaw) - .2 * np.sin(yaw), b["v"] - lt * .5)
        r = b["r"] * H
        ang = np.linspace(0, 2 * np.pi, 40, endpoint=False)
        bun_p = np.stack([bc[0] + r * np.cos(ang) * 1.05, bc[1] + r * .9 * np.sin(ang)], 1)
        covB = shape(bun_p, hair)
        # A3/H2-16: a pair of larger shadows on its bottom + wrap arcs like a ball of yarn
        cv.fill(np.stack([bc[0] + r * np.cos(ang) * 1.05, bc[1] + r * .9 * np.sin(ang) + r * .45], 1), hair_sh,
                covB * (1 - cv.cover(np.stack([bc[0] - lightdir * r * .2 + r * np.cos(ang) * .9,
                                               bc[1] - r * .15 + r * .8 * np.sin(ang)], 1))))
        for k, a0 in enumerate((.5, 1.6, 2.6)):
            aa = np.linspace(a0, a0 + 1.6, 12)
            rr = r * (.55 + .12 * k)
            ink(np.stack([bc[0] + rr * np.cos(aa), bc[1] + rr * .8 * np.sin(aa) + r * .05], 1), Wi)
    covBack = None
    rng_c = np.random.default_rng(p.get("seed", 0) * 17 + 1)
    if hl.get("curly"):
        covBack = _curly(cv, lay, hl, p, H, W, Wi, hair, hair_sh, hair_deep, hair_hi, inkc, lightdir, None, skin_sh,
                         np.random.default_rng(p.get("seed", 0) * 17 + 1), "back")
    if hl["back_end"] is not None and not hl.get("curly"):
        be, bw = hl["back_end"], hl["back_hw"]
        nt = int(5 + rng.integers(0, 3))
        # outline: from the temple outward and down; bottom = lock tips with V notches (H2-5, H2-11)
        pts, sharp = [], []
        top = [(-lay.R - ls, .42), (-lay.R - ls - .02, .62)]
        pts += [(x + shift_back, y) for x, y in top]
        pts.append((-bw * (.85 if hs == "bob" else 1) + shift_back, be * .75 + .2))
        bx = np.linspace(-bw, bw, nt + 1)
        for i in range(nt):
            xa, xb = bx[i], bx[i + 1]
            xm = (xa + xb) / 2
            depth = .05 + rng.random() * .05
            if hs == "bob":                                           # bell: tips curve inward (hair2 s.10)
                pts.append((xa * .92 + shift_back, be - .03))
                sharp.append(len(pts) - 1)
                pts.append((xm * .9 + shift_back, be + .02 + (rng.random() - .5) * .03))
                sharp.append(len(pts) - 1)
            else:
                pts.append((xa + shift_back, be - depth))
                sharp.append(len(pts) - 1)
                pts.append((xm + shift_back, be + (rng.random() - .5) * .08))
                sharp.append(len(pts) - 1)
        pts.append((bw + shift_back, be - .06))
        sharp.append(len(pts) - 1)
        pts.append((bw * (.85 if hs == "bob" else 1) + shift_back, be * .75 + .2))
        pts += [(lay.R + ls + .02 + shift_back, .62), (lay.R + ls + shift_back, .42), (shift_back, .2)]
        Pb = lay.px(*np.asarray(pts).T)
        Pb = poly_pts(Pb, sharp=tuple(sharp), n=8)
        covBack = shape(Pb, hair_sh)                                  # back hair is the darker "tent" (H2-6)
        for k in range(3):                                            # a few lit locks inside it (A6 light/dark)
            x0 = (-.35 + .35 * k) + shift_back + (rng.random() - .5) * .1
            sp = lay.px(np.array([x0, x0 * 1.25, x0 * 1.3 + (rng.random() - .5) * .05]),
                        np.array([.55, (.55 + be) / 2, be - .04]))
            Q = crv(sp, False, 10)
            cv.line(Q, taper(len(Q), .055 * H, ends=.25), hair, covBack)

    # ---------------------------------------------------------------- 2 BODY: shoulders + clothes (torso turns half)
    tyaw = yaw * .5
    nk = c["neck_hw"]
    v_sh = (1.26 if age != "child" else 1.20) - .07 * c.get("baby", 0.0)
    if age == "elderly":
        v_sh += .03
    sw = c["sh_hw"]
    cs = np.cos(tyaw)
    xs0 = -np.sin(yaw) * .10
    vb = (S - lay.cy0) / H + .1
    neck_base = (1.11 if age != "child" else 1.07) - .07 * c.get("baby", 0.0)
    body = [(xs0 - nk * 1.4, neck_base), (xs0 - (nk + .5 * (sw - nk)) * cs, v_sh - .06), (xs0 - sw * cs, v_sh + .07),
            (xs0 - (sw + .06) * cs, v_sh + .25), (xs0 - (sw + .1) * cs, vb), (xs0 + (sw + .1) * cs, vb),
            (xs0 + (sw + .06) * cs, v_sh + .25), (xs0 + sw * cs, v_sh + .07), (xs0 + (nk + .5 * (sw - nk)) * cs, v_sh - .06),
            (xs0 + nk * 1.4, neck_base)]
    half = vb > 2.4                                                   # half-body framing: waist + hanging arms
    if half:
        vw = v_sh + 2.1
        body = [body[0], body[1], body[2], (xs0 - (sw - .05) * cs, v_sh + .5), (xs0 - sw * .78 * cs, vw),
                (xs0 - sw * .84 * cs, vb), (xs0 + sw * .84 * cs, vb), (xs0 + sw * .78 * cs, vw),
                (xs0 + (sw - .05) * cs, v_sh + .5), body[-3], body[-2], body[-1]]
    Pbody = poly_pts(lay.px(*np.asarray(body).T), sharp=(0, 5, 6, 11) if half else (0, 4, 5, 9), n=8)
    if half:
        for sd_ in (-1, 1):
            sh_ = np.array([xs0 + sd_ * (sw - .02) * cs, v_sh + .12])
            el = np.array([xs0 + sd_ * (sw + .10) * cs, v_sh + 1.35])
            wr = np.array([xs0 + sd_ * (sw + .02) * cs, v_sh + 2.45])
            spine_ = crv(lay.px(*np.array([sh_, el, wr]).T), False, 10)
            wa = np.linspace(.30, .22, len(spine_)) * H
            arm, _, _ = ribbon(spine_, wa)
            ca_ = shape(arm, cloth)
            if sd_ == -lightdir:
                cv.fill(arm + np.array([lightdir * .08 * H, 0]), cloth_sh, ca_ * (1 - cv.cover(arm + np.array([lightdir * .08 * H, 0])) * 0))
                cv.line(arm, W, inkc, closed=True)
            hc_ = lay.px(*(wr + np.array([0, .16]))) 
            a_ = np.linspace(0, 2 * np.pi, 18, endpoint=False)
            shape(np.stack([hc_[0] + .085 * H * np.cos(a_), hc_[1] + .13 * H * np.sin(a_)], 1), skin)
    # neck first (it is under the collar)
    xn = -np.sin(yaw) * .12
    vneck0 = .80
    # the neck runs on into the chest skin that shows inside the neckline (no background holes)
    neck = [(xn - nk, vneck0), (xn - nk * 1.02, 1.0), (xn - nk * 1.5, neck_base + .04), (xn - nk * 3.2, neck_base + .32),
            (xn + nk * 3.2, neck_base + .32), (xn + nk * 1.5, neck_base + .04), (xn + nk * 1.02, 1.0), (xn + nk, vneck0)]
    Pn = lay.px(*np.asarray(neck).T)
    Pneck = poly_pts(Pn, sharp=(0, 3, 4, 7), n=8)
    covN = cv.fill(Pneck, skin_sh)                                    # A2d neck fully shaded ...
    for side_pts in (neck[:3], neck[5:]):
        ink(crv(lay.px(*np.asarray(side_pts).T), False, 6), W)
    # ... except a small lit wedge low on the lit side, plus the lit chest below the collar-bone shadow
    lw = [(xn + lightdir * nk * .70, 1.0), (xn + lightdir * nk * 1.02, .99), (xn + lightdir * nk * 1.45, neck_base + .04),
          (xn + lightdir * nk * 1.1, neck_base + .05)]
    cv.fill(crv(lay.px(*np.asarray(lw).T), True, 6), skin, covN)
    chest = [(xn - nk * 3.2, neck_base + .12), (xn, neck_base + .09), (xn + nk * 3.2, neck_base + .12),
             (xn + nk * 3.2, neck_base + .35), (xn - nk * 3.2, neck_base + .35)]
    cv.fill(crv(lay.px(*np.asarray(chest).T), True, 6), skin, covN)
    if not fem and age in ("adult", "elderly"):
        deferred.append(("ink", crv(lay.px(np.array([xn - .01, xn + .005, xn + .015]), np.array([.99, 1.01, 1.0])),
                                    False, 5), Wi * .9))
    if age == "elderly":
        for k in range(2):
            vv = .96 + .06 * k
            deferred.append(("ink", crv(lay.px(np.array([xn - nk * .8, xn, xn + nk * .7]),
                                               np.array([vv, vv + .015, vv])), False, 6), Wi * .7))
    # clothes
    covC = cv.cover(Pbody)
    g = p["garment"]
    # neckline polygon (skin shows inside it)
    if g in ("tshirt", "dress", "kimono"):
        nl = [(xs0 - nk * 1.6, neck_base - .01), (xs0 - nk * 1.0, neck_base + .09), (xs0, neck_base + .13),
              (xs0 + nk * 1.0, neck_base + .09), (xs0 + nk * 1.6, neck_base - .01)]
    elif g == "vneck":
        nl = [(xs0 - nk * 1.5, neck_base - .02), (xs0 - nk * .6, neck_base + .12), (xs0, neck_base + .24),
              (xs0 + nk * .6, neck_base + .12), (xs0 + nk * 1.5, neck_base - .02)]
    elif g == "turtleneck":                     # the collar climbs the neck (a rolled band)
        nl = [(xs0 - nk * 1.12, neck_base - .16), (xs0 - nk * 1.05, neck_base - .14), (xs0, neck_base - .12),
              (xs0 + nk * 1.05, neck_base - .14), (xs0 + nk * 1.12, neck_base - .16)]
    elif g == "sweater" or g == "hoodie":
        nl = [(xs0 - nk * 1.45, neck_base - .06), (xs0 - nk * 1.1, neck_base + .02), (xs0, neck_base + .04),
              (xs0 + nk * 1.1, neck_base + .02), (xs0 + nk * 1.45, neck_base - .06)]
    else:   # shirt / suit / uniform: a V opening under the collar
        nl = [(xs0 - nk * 1.5, neck_base - .02), (xs0 - nk * .5, neck_base + .14), (xs0, neck_base + .22),
              (xs0 + nk * .5, neck_base + .14), (xs0 + nk * 1.5, neck_base - .02)]
    Pnl = lay.px(*np.asarray(nl).T)
    hole = cv.cover(np.vstack([crv(Pnl, False, 6), lay.px(np.array([xs0 + nk * 1.6, xs0 - nk * 1.6]),
                                                          np.array([neck_base - .3, neck_base - .3]))]))
    covCloth = np.clip(covC - hole, 0, 1)
    cv.paint(covCloth, cloth)
    # A2/A3 cloth shadows: chin/neck cast shadow below the neckline, a shadow-side band, 2-4 fold wedges (styles r33)
    shside = -lightdir
    band = [(xs0 + shside * sw * cs * .55, v_sh - .04), (xs0 + shside * (sw + .12) * cs, v_sh + .1),
            (xs0 + shside * (sw + .14) * cs, vb), (xs0 + shside * sw * cs * .62, vb), (xs0 + shside * sw * .7 * cs, v_sh + .3)]
    cv.fill(crv(lay.px(*np.asarray(band).T), True, 6), cloth_sh, covCloth)
    cast = crv(np.vstack([Pnl + np.array([0, .045 * H]), Pnl[::-1] + np.array([0, -.01 * H])]), True, 4)
    cv.fill(cast, cloth_sh, covCloth)
    # the arm/torso separation: one curved line from under each shoulder cap with a fold shadow beside it (styles r33:
    # anime folds 2-4 as cel shadow shapes)
    for side in (-1, 1):
        xa = xs0 + side * (sw - .13) * cs
        arm = [(xa + side * .05, v_sh + .14), (xa, v_sh + .30), (xa - side * .005, vb)]
        Pa = lay.px(*np.asarray(arm).T)
        if side == shside:
            continue
        fold = np.vstack([crv(Pa, False, 6), lay.px(np.array([xa - side * .05, xa - side * .02]), np.array([vb, v_sh + .3]))])
        cv.fill(fold, cloth_sh, covCloth)
        deferred.append(("ink", crv(Pa, False, 6), Wi))
    cv.line(Pbody, W, inkc, closed=True, clip=1 - hole)
    ink(crv(Pnl, False, 6), W)
    if g == "turtleneck":
        tn = [(xn - nk * 1.12, neck_base - .17), (xn + nk * 1.12, neck_base - .17), (xn + nk * 1.6, neck_base + .05),
              (xn - nk * 1.6, neck_base + .05)]
        Ptn = poly_pts(lay.px(*np.asarray(tn).T), sharp=(0, 1, 2, 3), n=6)
        ctn = shape(Ptn, cloth)
        cv.fill(Ptn + np.array([-lightdir * .03 * H, 0]), cloth_sh, ctn * (1 - cv.cover(Ptn + np.array([lightdir * .05 * H, 0]))))
        for k in (.33, .66):
            yk = neck_base - .17 + .22 * k
            ink(crv(lay.px(np.array([xn - nk * (1.12 + .45 * k), xn, xn + nk * (1.12 + .45 * k)]),
                           np.array([yk, yk + .015, yk])), False, 5), Wi * .8)
    if g in ("shirt", "suit", "uniform"):                             # collar flaps: two pointed shapes on the V
        for s in (-1, 1):
            fl = [(xs0 + s * nk * 1.55, neck_base - .03), (xs0 + s * nk * 0.35, neck_base + .17),
                  (xs0 + s * nk * 1.3, neck_base + .23), (xs0 + s * nk * 2.3, neck_base + .08)]
            Pf = lay.px(*np.asarray(fl).T)
            ccol = (240, 238, 232) if g == "suit" else cloth
            cf = shape(Pf, ccol, w=W * .9)
            if s == shside:
                cv.fill(Pf + np.array([lightdir * .02 * H, .02 * H]), cloth_shadow(ccol), cf)
                cv.line(Pf, W * .9, inkc, closed=True)
        if g == "suit":
            for s in (-1, 1):
                lap = [(xs0 + s * nk * 2.3, neck_base + .06), (xs0 + s * nk * 0.5, neck_base + .45),
                       (xs0 + s * nk * 0.2, vb), (xs0 + s * nk * 4.2, vb), (xs0 + s * nk * 3.4, neck_base + .2)]
                deferred.append(("ink", crv(lay.px(*np.asarray(lap[:3]).T), False, 6), W))
    if g == "hoodie":
        for s in (-1, 1):
            deferred.append(("ink", crv(lay.px(np.array([xs0 + s * nk * .6, xs0 + s * nk * .7]),
                                               np.array([neck_base + .04, neck_base + .3])), False, 4), Wi))

    # ---------------------------------------------------------------- 3 EARS (front view: behind the face plate)
    eye_y = c["eye_y"]
    ear_top, ear_bot = eye_y - .03, c["nose_y"] + .025
    ears = []
    ears_hidden = hs in ("long", "bob", "curly") and not (hs == "curly" and not fem)    # long hair covers the ears
    if abs(yaw) < .2 and not ears_hidden:
        for s in (-1, 1):
            xb = lay.silhouette_x(np.array([(ear_top + ear_bot) / 2]), 0, s)[0]
            e = [(xb - s * .02, ear_top + .01), (xb + s * .045, ear_top - .005), (xb + s * .07, ear_top + .05),
                 (xb + s * .06, ear_bot - .06), (xb + s * .03, ear_bot), (xb - s * .02, ear_bot - .02)]
            ears.append((s, lay.px(*np.asarray(e).T)))
        for s, Pe in ears:
            covE = shape(crv(Pe, True, 6), skin_sh)                  # A2f ear in shadow tone
            inner = Pe.mean(0) + (Pe - Pe.mean(0)) * .5 + np.array([-s * .005 * H, 0])
            deferred.append(("ink", crv(inner[[1, 2, 3, 4]], False, 5), Wi * .8))
    # ---------------------------------------------------------------- 4 FACE PLATE
    covF = shape(face, skin)
    if abs(yaw) >= .2 and not ears_hidden:
        s = -sgn                                                          # the near (ear) side
        xb = lay.surf(np.array([s * lay.a(np.array([.7]))[0] * .97]), np.array([.7]), flat=1.0)[0]
        xb = s * lay.a(np.array([.7]))[0] * np.cos(yaw) - .10 * np.sin(yaw)
        e = [(xb + s * .005, ear_top + .02), (xb - s * .035, ear_top - .005), (xb - s * .085, ear_top + .04),
             (xb - s * .09, ear_bot - .07), (xb - s * .055, ear_bot), (xb, ear_bot - .025)]
        Pe = lay.px(*np.asarray(e).T)
        covE = shape(crv(Pe, True, 6), skin_sh)
        cv.fill(crv(Pe.mean(0) + (Pe - Pe.mean(0)) * .55 + np.array([s * .01 * H, 0]), True, 6), skin_deep, covE)
        inner = Pe.mean(0) + (Pe - Pe.mean(0)) * .6
        deferred.append(("ink", crv(inner[[1, 2, 3, 4]], False, 5), Wi * .8))

    # ---------------------------------------------------------------- 5 DESIGNED SHADOWS on the face (A2)
    # (a) far-contour band: a designed shape hugging the shadow-side contour, ~0.05 H at the temple widening to
    # ~0.08 H at the jaw and running into the chin (A2a; built as an explicit inset of the contour, not N.L)
    sd = -lightdir
    vband = np.linspace(.36, 1.0, 48)
    xo = lay.contour_x(vband, sd)
    xchin = (lay.contour_x(np.array([1.0]), 1) + lay.contour_x(np.array([1.0]), -1))[0] / 2
    O = lay.px(np.r_[xo, xchin], np.r_[vband, 1.0])                      # the shadow-side contour down to the chin
    T_ = np.gradient(O, axis=0)
    T_ /= np.linalg.norm(T_, axis=1, keepdims=True) + 1e-9
    Nn = np.stack([-T_[:, 1], T_[:, 0]], 1)
    cen = np.array([lay.cx, lay.cy0 + .6 * H])
    Nn *= np.sign(((cen - O) * Nn).sum(1, keepdims=True) + 1e-9)       # inward normals
    arc = np.r_[0, np.cumsum(np.hypot(*np.diff(O, axis=0).T))]
    t = arc / arc[-1]
    vv_ = np.r_[vband, 1.0]
    # width: A2a 0.05 -> 0.08 H is one reference; the DEV refs hold less skin in shadow (critic10 skin_shadow_frac
    # DEV <= 0.14 of the inner skin), so the band runs 0.035 -> 0.055 H
    wv = (.035 + .02 * np.clip((vv_ - .5) / .35, 0, 1)) * np.clip((vv_ - .36) / .08, 0, 1) ** .7
    wv *= np.clip((1 - t) / .12, 0, 1) ** .8                            # runs into the chin
    Iw = O + Nn * (wv * H)[:, None]
    k_ = np.exp(-np.linspace(-2, 2, 9) ** 2)
    Iw = np.stack([np.convolve(np.pad(Iw[:, j], 4, mode="edge"), k_ / k_.sum(), mode="valid") for j in (0, 1)], 1)
    band = np.vstack([O - Nn * .02 * H, Iw[::-1]])
    cv.fill(band, skin_sh, covF)
    # temple: the band continues up under the hair as the 0.02 H rim (A2b) - drawn with the bang shadow below

    # ---------------------------------------------------------------- 6 FEATURES
    # light-side sign helpers
    gaze = .55 * sgn if abs(yaw) > .05 else (rng.random() - .5) * .4
    ew, ehr = c["eye_w"], c["eye_hr"]
    sep = c["eye_sep"]
    smile = p.get("smile", 0.0)
    eyes_px = []
    for s in (-1, 1):
        u = s * sep / 2
        ctr = lay.P(u, eye_y)
        # foreshortening of the glyph width from the surface (A4: far eye ~0.6x in 3/4)
        du = .03
        dx = (lay.surf(u + du, eye_y) - lay.surf(u - du, eye_y)) / (2 * du)
        wscale = float(np.clip(dx / np.cos(yaw) if abs(yaw) > .05 else 1.0, .55, 1.05))
        if abs(yaw) > .05:
            wscale = 1.0 if s == sgn * -1 else max(.6, wscale)
            wscale = 1.0 if (s * sgn) < 0 else .62
        if abs(yaw) > .05 and s == sgn:                                   # far eye stays inside the far contour
            xc = float(lay.px(lay.contour_x(np.array([eye_y]), s), np.array([eye_y]))[0][0])
            lim = xc - s * (ew * H * wscale * .5 + .03 * H)
            if (ctr[0] - lim) * s > 0:
                ctr = np.array([lim, ctr[1]])
        eyes_px.append((s, ctr, wscale))
    for s, ctr, wscale in eyes_px:
        _eye(cv, ctr, ew * H * wscale, ew * H * ehr, s, gaze, p, c, W, inkc, col.get("eyes") or EYES.get(p["eye_color"], (120, 76, 48)),
             skin_sh, smile, lightdir, deferred)
    # blush (A7 subset): soft ovals + 3 hatch ticks, for children, young women, and any smile
    if (age == "child" or (fem and age in ("teen", "adult") and rng.random() < .6) or smile > 0) and (0.299 * skin[0] + 0.587 * skin[1] + 0.114 * skin[2]) > 120:
        Y, X = np.mgrid[0:S, 0:S].astype(F32) + .5
        for s, ctr, wscale in eyes_px:
            bx, by = ctr[0] + s * .01 * H * wscale, ctr[1] + ew * H * ehr * .75 + .05 * H
            rx, ry = .075 * H * wscale, .03 * H
            gss = np.exp(-(((X - bx) / rx) ** 2 + ((Y - by) / ry) ** 2) * 1.6)
            cv.paint(gss * covF, (240, 150, 150), .35)
            for k in (-1, 0, 1):
                x0 = bx + k * .022 * H * wscale
                cv.line(np.array([(x0, by + .012 * H), (x0 + .012 * H, by - .012 * H)]), taper(2, Wi * .8),
                        mix((200, 100, 100), skin, .2), covF)
    # nose (A1: 0.80, a 0.03 H mark; A2e wedge on the dark side; faces.md F32 L-mark, no bridge)
    ny = c["nose_y"]
    nx = lay.P(0, ny, flat=.35)
    nose_tip = nx + np.array([sgn * .012 * H * abs(np.sin(yaw)) * 3, 0])
    wedge = np.array([nose_tip + np.array([-lightdir * .004 * H, -.045 * H]), nose_tip + np.array([-lightdir * .03 * H, .005 * H]),
                      nose_tip + np.array([lightdir * .002 * H, .008 * H])])
    cv.fill(crv(wedge, True, 4), skin_sh, covF)
    ink(crv(np.array([nose_tip + np.array([-lightdir * .018 * H, .004 * H]), nose_tip + np.array([0, .012 * H]),
                      nose_tip + np.array([lightdir * .008 * H, .006 * H])]), False, 4), Wi * (1.1 if not fem else .9))
    if abs(yaw) > .2:                                                     # 3/4: the near-side nose line, short
        ink(crv(np.array([nose_tip + np.array([sgn * .005 * H, -.05 * H]), nose_tip + np.array([sgn * .016 * H, -.012 * H]),
                          nose_tip + np.array([sgn * .006 * H, .006 * H])]), False, 4), Wi * .8)
    # mouth (A7: neutral line / gentle smile); width A1 0.10
    my = c["mouth_y"]
    # the mouth line is a warm lip-brown, not the ink black (A7 copy mouth colour; critic10 DEV mouth_rel <= 0.73)
    sl = (0.299 * skin[0] + 0.587 * skin[1] + 0.114 * skin[2]) / 255
    mouthc = mix(inkc, (150, 70, 60), .5 * float(np.clip((sl - .35) / .45, 0, 1)))   # stays readable on deep skin
    mc = lay.P(0, my, flat=.4)
    mw = c["mouth_w"] * H * (1 if abs(yaw) < .2 else .8)
    mc = mc + np.array([sgn * .02 * H * abs(np.sin(yaw)) * 1.5, 0])
    _fx = p.get("fx") if (p.get("fx") is not None and not p["fx"].neutral) else None
    if _fx is not None:                                                     # wave 20 faces lane hook
        from .face_draw import anime_mouth
        anime_mouth(cv, mc, mw, H, W, Wi, inkc, mouthc, skin, skin_sh, covF, p)
    elif smile > 0:
        if age == "child" or (fem and age == "teen"):
            # small open smile: a D shape, dark mouth + tongue disc (A7)
            top = np.array([mc + np.array([-mw * .55, -.005 * H]), mc + np.array([0, -.002 * H]), mc + np.array([mw * .55, -.005 * H])])
            mpoly = np.vstack([crv(top, False, 6), crv(np.array([mc + np.array([mw * .5, -.004 * H]), mc + np.array([0, .045 * H]),
                                                                  mc + np.array([-mw * .5, -.004 * H])]), False, 8)])
            cm = shape(mpoly, (170, 80, 70), w=Wi)
            cv.fill(crv(np.array([mc + np.array([-mw * .25, .03 * H]), mc + np.array([0, .018 * H]), mc + np.array([mw * .25, .03 * H]),
                                  mc + np.array([0, .05 * H])]), True, 5), (225, 130, 120), cm)
            ink(crv(top, False, 6), np.array([.5, 1.2, 1.2, .5]) * W)
        else:
            Pm = crv(np.array([mc + np.array([-mw * .55, -.016 * H]), mc + np.array([-mw * .2, .006 * H]), mc + np.array([mw * .2, .006 * H]),
                               mc + np.array([mw * .55, -.016 * H])]), False, 6)
            ink(Pm, np.array([.45, 1.0, 1.1, 1.0, .45]) * W * 1.3, col=mouthc)
    else:
        Pm = crv(np.array([mc + np.array([-mw * .45, -.002 * H]), mc + np.array([0, .003 * H]), mc + np.array([mw * .45, -.003 * H])]), False, 6)
        ink(Pm, np.array([.45, 1.0, .45]) * W * 1.4, col=mouthc)
    if _fx is None and not (smile > 0 and (age == "child" or (fem and age == "teen"))):
        cv.fill(crv(np.array([mc + np.array([-mw * .2, .03 * H]), mc + np.array([mw * .25, .03 * H]), mc + np.array([0, .042 * H])]),
                    True, 4), skin_sh, covF)                                  # lower-lip shadow tick (designed)
    if age == "elderly":                                                      # age lines (interior weight)
        for s in (-1, 1):
            x0 = mc[0] + s * mw * .75
            deferred.append(("ink", crv(np.array([(x0 + s * .02 * H, ny * H + lay.cy0 + .0 * H), (x0 + s * .025 * H, mc[1] - .02 * H),
                                                  (x0 + s * .01 * H, mc[1] + .015 * H)]), False, 5), Wi * .8))

    if p.get("beard") and p.get("fx") is not None:                        # wave 20 faces lane: beard over the jaw
        from .face_draw import anime_beard, anime_mouth
        anime_beard(cv, lay, p, c, H, W, Wi, hair, hair_sh, inkc, lightdir, covF, mc, mw, sgn)
        if _fx is not None:
            anime_mouth(cv, mc, mw, H, W, Wi, inkc, mouthc, skin, skin_sh, covF, p)
        else:
            Pm = crv(np.array([mc + np.array([-mw * .45, -.002 * H]), mc + np.array([0, .003 * H]),
                               mc + np.array([mw * .45, -.003 * H])]), False, 6)
            ink(Pm, np.array([.45, 1.0, .45]) * W * 1.4, col=mouthc)
    elif p.get("beard"):
        _beard(cv, lay, p, c, H, W, Wi, hair, hair_sh, inkc, lightdir, covF, mc, mw, smile, sgn)
    if p.get("glasses"):                                                      # simple frames (thin ink, A5 interior)
        lens = []
        for s_, ctr, wscale in eyes_px:
            gw, gh = ew * H * wscale * .68, ew * H * max(ehr, .6) * .62
            a = np.linspace(0, 2 * np.pi, 28, endpoint=False)
            Pg = np.stack([ctr[0] + gw * np.sign(np.cos(a)) * np.abs(np.cos(a)) ** .5,
                           ctr[1] + .01 * H + gh * np.sign(np.sin(a)) * np.abs(np.sin(a)) ** .5], 1)
            cv.paint(cv.cover(Pg), (255, 255, 255), .18)
            cv.line(Pg, W * .95, inkc, closed=True)
            lens.append((s_, ctr, gw))
        (s1, c1, g1), (s2, c2, g2) = sorted(lens, key=lambda l: l[1][0])
        ink(crv(np.array([c1 + np.array([g1, -.0 * H]), (c1 + c2) / 2 + np.array([0, -.012 * H]),
                          c2 + np.array([-g2, 0])]), False, 4), W * .8)
        for s_, ctr, gw in lens:
            if abs(yaw) < .2 or s_ == -sgn:
                e0 = ctr + np.array([s_ * gw, -.005 * H])
                ink(np.array([e0, e0 + np.array([s_ * .09 * H, .005 * H])]), W * .8)

    # ---------------------------------------------------------------- 7 FRONT HAIR: cap + bangs + side locks (A6)
    if hl.get("style0") == "bald":
        covH = np.zeros((S, S), F32)
        if age in ("adult", "elderly"):                                       # the horseshoe left at the sides (H2-26)
            for s in (-1, 1):
                if abs(yaw) > .2 and s == sgn:
                    continue
                vv_ = np.linspace(.40, .76, 12)
                xo_ = lay.silhouette_x(vv_, .02, s)
                xi_ = xo_ - s * (.07 + .09 * (abs(yaw) > .2)) * np.sin(np.linspace(.2, 2.95, 12)) ** .6
                Pp = lay.px(np.r_[xo_, xi_[::-1]], np.r_[vv_, vv_[::-1]])
                cp = cv.fill(crv(Pp[::2], True, 4), hair, covF)          # lies ON the skull: clipped to it
                cv.fill(crv(Pp[::2] + np.array([lightdir * .03 * H, 0]), True, 4), hair_sh, cp)
                Pi_ = crv(lay.px(xi_, vv_), False, 4)
                cv.line(Pi_, taper(len(Pi_), Wi), inkc, covF)
                cv.line(face, W, inkc, closed=True)
        # the bald dome's highlight (a lit arc on the skin, designed) and the cranium is skin
        hp = lay.P(np.linspace(-.12, .1, 6) + lightdir * .1, np.linspace(.12, .07, 6), .0, flat=.7)
        cv.line(hp, taper(6, .02 * H, ends=.4), mix(skin, (255, 255, 255), .45), covF)
    elif hl.get("curly"):
        covH = _curly(cv, lay, hl, p, H, W, Wi, hair, hair_sh, hair_deep, hair_hi, inkc, lightdir, covF, skin_sh,
                      np.random.default_rng(p.get("seed", 0) * 17 + 2), "front")
    else:
        covH = _front_hair(cv, lay, hl, p, H, W, Wi, hair, hair_sh, hair_deep, hair_hi, inkc, lightdir, covF, skin_sh,
                           rng, deferred)
    if hs == "ponytail" and tail is not None:                                 # the tie on top of the cap edge
        s = tail["side"]
        tc = lay.px(tail["tie"][0] * np.cos(yaw) - .35 * np.sin(yaw) + s * .27, .2)
        pass

    # ---------------------------------------------------------------- 8 BROWS over the bangs + deferred ink (A5)
    for s, ctr, wscale in eyes_px:
        bw_ = ew * H * wscale * (1.05 if fem else 1.15)
        by = ctr[1] - ew * H * ehr * .5 - (.055 if fem else .04) * H - (.01 if age == "child" else 0) * H
        inner = ctr[0] - s * bw_ * .5
        outer = ctr[0] + s * bw_ * .55
        arch = (.022 if fem else .010) * H
        pts = np.array([(inner, by + .006 * H), (ctr[0] + s * bw_ * .05, by - arch), (outer, by + arch * .3)])
        wb = (np.array([.9, 1.2, .5]) * W) if fem else (np.array([2.2, 2.0, 1.0]) * W * (1.15 if age == "elderly" else 1))
        bcol = mix(hair_deep, inkc, .55) if not light_hair else mix(hair_sh, inkc, .3)
        if _fx is not None:                                                 # wave 20 faces lane: the brow moves
            from .face import apply_brow
            pts = apply_brow(pts, ew * H * max(.6, wscale), _fx.p, (-s, 0.0), up=(0.0, -1.0), age_p=_fx.age_p)
        Pb = crv(pts, False, 6)
        cv.line(Pb, np.interp(np.linspace(0, 1, len(Pb)), [0, .5, 1], wb), bcol)
    for kind, P, w in deferred:
        if kind == "ink":
            ink(P, w)
    if _fx is not None:                                                     # wave 20 faces lane: creases, tears
        from .face_draw import anime_marks
        anime_marks(cv, p, eyes_px, nose_tip, mc, mw, H, W, ew * H, inkc, skin, skin_sh, covF, sgn)
    # what was drawn where (the critic verifies claimed features against the picture; the kit layout's own points
    # come from a different face model, so the anime renderer reports its own)
    p["_claim"] = dict(eyes={s_: tuple(map(float, c_)) for s_, c_, _ in eyes_px}, nose=tuple(map(float, nose_tip)),
                       mouth=tuple(map(float, mc)), face=_face_front(lay, face, sgn),
                       chin=tuple(map(float, lay.px(np.array([(lay.contour_x(np.array([1.0]), 1) +
                                                               lay.contour_x(np.array([1.0]), -1))[0] / 2]),
                                                    np.array([1.0]))[0])),
                       crown=tuple(map(float, lay.px(np.array([0.0]), np.array([0.0]))[0])))
    return cv.u8()


def _beard(cv, lay, p, c, H, W, Wi, hair, hair_sh, inkc, lightdir, covF, mc, mw, smile, sgn):
    """beard / stubble / moustache as one designed cel shape on the lower face (hair colour + one shadow tone, inked
    as laid, A5); the mouth line is redrawn over it"""
    kind = p["beard"]
    ny, my = c["nose_y"], c["mouth_y"]
    yaw = lay.yaw
    if kind == "mustache":
        us = np.array([-.12, -.07, 0, .07, .12])
        top = lay.P(us * np.array([1, 1, 1, 1, 1]), np.array([my - .005, ny + .045, ny + .035, ny + .045, my - .005]), flat=.4)
        bot = lay.P(us[::-1] * .8, np.array([my + .004, my - .01, my - .018, my - .01, my + .004]), flat=.4)
        P = crv(np.vstack([top, bot]), True, 5)
    else:
        vs = np.linspace(.66, 1.0, 12)
        L_ = lay.px(lay.contour_x(vs, -1) - .015, vs)
        R_ = lay.px(lay.contour_x(vs, 1) + .015, vs)
        chin = lay.px(np.array([(lay.contour_x(np.array([1.0]), -1) + lay.contour_x(np.array([1.0]), 1))[0] / 2]),
                      np.array([1.05]))
        inner_u = np.array([-.35, -.30, -.16, -.06, 0, .06, .16, .30, .35])
        inner_v = np.array([.68, .83, ny + .08, ny + .045, ny + .04, ny + .045, ny + .08, .83, .68])
        inner = lay.P(inner_u, inner_v, flat=.45)
        P = crv(np.vstack([R_, chin, L_[::-1], inner]), True, 4)
    cov = cv.cover(P) * (covF if kind != "full" else 1)
    if kind == "short":
        cv.paint(cov, hair_sh, .42)
    else:
        cv.paint(cov, hair)
        sh = cv.cover(P + np.array([lightdir * .05 * H, -.02 * H]))
        cv.paint(cov * (1 - sh), hair_sh)
        cv.line(P, W, inkc, closed=True)
        # a few lock ticks along the lower edge (C5 silhouette of tips)
        for t in np.linspace(.2, .8, 5):
            i = int(t * (len(P) - 1))
            cv.line(np.array([P[i], P[i] + (np.mean(P, 0) - P[i]) * .12]), taper(2, Wi * .8), inkc, cov)
    # the mouth over the beard: a small lip-skin slit + the mouth line
    if kind != "short":
        a = np.linspace(0, 2 * np.pi, 16, endpoint=False)
        lip = np.stack([mc[0] + mw * .42 * np.cos(a), mc[1] + .006 * H + .016 * H * np.sin(a)], 1)
        cv.fill(lip, skin_shadow(skin_of(p)) if False else mix(hair_sh, (200, 120, 110), .5))
    Pm = crv(np.array([mc + np.array([-mw * .45, -.002 * H]), mc + np.array([0, (.006 if smile else .003) * H]),
                       mc + np.array([mw * .45, -.003 * H])]), False, 6)
    cv.line(Pm, np.interp(np.linspace(0, 1, len(Pm)), [0, .5, 1], [.35 * W, W, .35 * W]), inkc)


def skin_of(p):
    return (p.get("rgb") or {}).get("skin") or SKINS.get(p.get("skin"), (238, 196, 158))


def _face_front(lay, face, sgn):
    """the face plate without the back of the skull: in 3/4 the near-side contour behind the ear (hair / nape) is not
    face, so the claimed face outline stops at the front of the ear"""
    if abs(lay.yaw) < .2:
        return face
    s = -sgn
    xe = s * lay.a(np.array([.7]))[0] * np.cos(lay.yaw) - .10 * np.sin(lay.yaw) - s * .09
    xe_px = lay.cx + xe * lay.Hpx
    F = np.asarray(face, float).copy()
    F[:, 0] = np.maximum(F[:, 0], xe_px) if s < 0 else np.minimum(F[:, 0], xe_px)
    return F


def vv_mask(S, y0):
    """1 below y0 (soft): the far-contour band starts at the temple, not on the cranium"""
    yy = np.arange(S, dtype=F32)[:, None] + .5
    return np.broadcast_to(np.clip((yy - y0) / 6 + .5, 0, 1), (S, S))


# ====================================================================================== the eye glyph (A4)
def _eye(cv, ctr, ew, eh, side, gaze, p, c, W, inkc, iris_col, skin_sh, smile, lightdir, deferred):
    """parameterised anime eye in its own unit box: x toward the OUTER corner, y down.
    opening: upper lid arch peaking past the centre, flatter lower lid; iris fills ~3/4 of the opening and runs
    under the upper lid, nearly ink-dark with colour only in a 2-tone bottom crescent; highlight in the upper quarter
    on the light side + an outer sliver; grey lid-shadow band; upper lash wedge 3-4x the outline weight (lighter
    for men); short lower stroke under the iris; params: gaze, roll (with the head), openness (smile), age."""
    if p.get("fx") is not None and not p["fx"].neutral:      # wave 20 faces lane hook (fx_face, default OFF)
        from .face_draw import anime_eye
        return anime_eye(cv, ctr, ew, eh, side, gaze, p, c, W, inkc, iris_col, skin_sh, smile, lightdir, deferred)
    fem, age = p["sex"] == "f", p["age"]
    tilt = np.radians(-6 if fem else -3) * (1 if age != "elderly" else -.5)       # tsurime/tareme +-12 max (F33)
    hh = eh / 2
    lower_raise = .82 if smile > 0 else 1.0
    ca, sa = np.cos(tilt), np.sin(tilt)

    def T(pts):
        pts = np.asarray(pts, float)
        x = pts[:, 0] * ew
        y = pts[:, 1] * hh
        X = x * ca - y * sa
        Y = x * sa + y * ca
        return np.stack([ctr[0] + side * X, ctr[1] + Y], 1)

    upper = [(-.5, .15), (-.38, -.55), (-.08, -.98), (.22, -.95), (.44, -.55), (.53, -.05)]
    lower = [(.53, -.05), (.45, .45 * lower_raise), (.2, .86 * lower_raise), (-.12, .88 * lower_raise), (-.38, .62 * lower_raise)]
    opening = T(upper + lower)
    Pop = crv(opening, True, 6)
    sclera = (252, 252, 250)
    covS = cv.fill(Pop, sclera)
    # lid shadow band (grey) under the upper lid (A4)
    Pu = crv(T(upper), False, 8)
    cv.line(Pu + np.array([0, hh * .16]), hh * .42, mix(sclera, (150, 150, 165), .6), covS)
    # iris: fills ~3/4 of the opening width, taller than the opening (runs under the lid)
    gx = gaze * side * .12
    irx = .36 if age != "elderly" else .30          # A4: the iris fills ~3/4 of the opening width
    iry = 1.08 if age != "elderly" else .95
    ang = np.linspace(0, 2 * np.pi, 36, endpoint=False)
    icx, icy = .02 + gx, .08
    iris_pts = T(np.stack([icx + irx * np.cos(ang), icy + iry * np.sin(ang)], 1))
    dark = mix(inkc, iris_col, .22)
    covI = cv.fill(iris_pts, dark, covS)
    # colour crescent at the bottom: two tones
    cres1 = T(np.stack([icx + irx * .92 * np.cos(ang), icy + .38 + iry * .62 * np.sin(ang)], 1))
    cv.fill(cres1, iris_col, covI * (1 - cv.cover(T(np.stack([icx + irx * 1.2 * np.cos(ang), icy - .15 + iry * .62 * np.sin(ang)], 1)))))
    light2 = mix(iris_col, (255, 255, 255), .45)
    cres2 = T(np.stack([icx + irx * .6 * np.cos(ang), icy + .72 + iry * .32 * np.sin(ang)], 1))
    cv.fill(cres2, light2, covI * (1 - cv.cover(T(np.stack([icx + irx * .9 * np.cos(ang), icy + .45 + iry * .35 * np.sin(ang)], 1)))))
    # pupil: a darker oval in the upper middle
    cv.fill(T(np.stack([icx + irx * .45 * np.cos(ang), icy - .1 + iry * .5 * np.sin(ang)], 1)), mix(inkc, (0, 0, 0), .3), covI)
    # highlights: big one in the upper quarter on the light side, sliver on the other edge (A4, faces.md F34)
    hl_side = lightdir * side            # +1 = toward this eye's outer corner
    hx = icx + hl_side * irx * .35
    hsz = .12 if age != "elderly" else .08
    cv.fill(T(np.stack([hx + hsz * np.cos(ang), icy - .42 + hsz * 1.9 * np.sin(ang)], 1)), (255, 255, 255), covS)
    cv.fill(T(np.stack([icx - hl_side * irx * .6 + .04 * np.cos(ang), icy + .3 + .14 * np.sin(ang)], 1)), (255, 255, 255), covI)
    # upper lash wedge: thick, thickest toward the outer corner, runs into a flick (A4)
    baby = c.get("baby", 0.0)
    # upper lash wedge: a solid mass 4x (f) / 3x (m) the outline at its thickest, thickest past the iris toward the outer
    # corner, ending in a flick (A4 "3-4x the outline weight"); babies get a thin lid line
    lw = W * (4.0 if fem else 3.0) * (.85 if age == "elderly" else 1) * (1 - .55 * baby)
    wprof = np.array([.3, .6, .85, 1.0, 1.0, .85]) * lw
    Pl = crv(T([(-.53, .22), (-.38, -.58), (-.08, -1.02), (.22, -.99), (.46, -.58), (.58, -.08)]), False, 8)
    cv.line(Pl, np.interp(np.linspace(0, 1, len(Pl)), np.linspace(0, 1, 6), wprof), inkc)
    if fem and baby < .5:
        r_ = np.random.default_rng(int(p.get("seed", 0)) * 3 + (side > 0))
        nfl = 2 if age == "child" else 3
        for k in range(nfl):                       # outer lash spikes, each a tapered wedge (length/angle seeded)
            t0 = .30 + .12 * k + r_.random() * .04
            base = (.20 + t0 * .55, -.95 + t0 * 1.4)
            tip = (base[0] + .16 + .05 * r_.random(), base[1] - .12 - .1 * r_.random() + .08 * k)
            Q = crv(T([base, ((base[0] + tip[0]) / 2, (base[1] + tip[1]) / 2 - .03), tip]), False, 4)
            cv.line(Q, np.linspace(lw * .45, lw * .05, len(Q)), inkc)
    # outer edge stroke + lower lid: an outer lower-lid line from the corner + a firm stroke under the iris (A4)
    Po = crv(T([(.56, -.06), (.55, .25), (.46, .52)]), False, 4)
    cv.line(Po, np.linspace(lw * .45, lw * .15, len(Po)), inkc)
    lo = crv(T([(-.22 + gx * .8, .86 * lower_raise + .05), (.05 + gx * .8, .95 * lower_raise + .05),
                (.32 + gx * .8, .80 * lower_raise + .05)]), False, 5)
    cv.line(lo, taper(len(lo), W * (1.35 if fem else 1.15) * (1 - .4 * baby), ends=.35), inkc)
    # crease line above (adults, women) and eye bags (elderly) - interior weight (A5)
    if age in ("adult", "elderly") or (fem and age == "teen"):
        cr = crv(T([(-.12, -1.12), (.15, -1.24), (.40, -1.0)]), False, 5)
        deferred.append(("ink", cr, W * .55))
    if age == "elderly":
        bag = crv(T([(-.3, 1.25), (.05, 1.4), (.35, 1.2)]), False, 5)
        deferred.append(("ink", bag, W * .55))


# ====================================================================================== front hair (A6)
def _front_hair(cv, lay, hl, p, H, W, Wi, hair, hair_sh, hair_deep, hair_hi, inkc, lightdir, covF, skin_sh, rng,
                deferred):
    """cap + bangs + side locks as ONE silhouette (tips and V gaps, C5), then the bang ribbons with a dark half from
    ~35% of their length (A6), big dark masses on the shadow side, the bang shadow on the face (A2b/c), a generated
    highlight band at ~0.2 H below the crown following the dome + thin streaks (A6, hair2 H2-7/H2-14)."""
    yaw = lay.yaw
    lt, ls = hl["lift"]
    hs = hl["style"]
    fem = p["sex"] == "f"
    bangs, gaps = hl["bangs"], hl["gaps"]
    se = hl["side_end"]
    flat = .7
    # ---- the silhouette, built in head units then projected
    # side-lock geometry (in head units): the lock hangs from the temple, covering the cheek edge
    v_side_top = .42
    pts, sharp = [], []

    def sideline(s, v):
        """outer x of the hair at height v on side s (rotated head-plane x)"""
        lift = ls + (lt - ls) * np.clip(1 - v / .45, 0, 1) ** 2
        return lay.silhouette_x(np.asarray(v), lift, s)

    # outer contour: from the left side-lock tip up and over the crown to the right tip
    vmax = se if se is not None else .55
    left_out, right_out = [], []
    vs = np.linspace(min(vmax, .62), 0.0, 22)
    for v in vs:
        lift = ls + (lt - ls) * np.clip(1 - v / .45, 0, 1) ** 2
        vy = v - lift * np.clip(1 - v / .30, 0, 1) ** 1.5
        left_out.append((float(sideline(-1, v)), float(vy)))
        right_out.append((float(sideline(1, v)), float(vy)))
    # spiky top silhouette (C5 "silhouette = tips and breaks", hair2 H2-11 short messy)
    outer = left_out + right_out[::-1]
    outer = np.asarray(outer)
    nsp = (7 + int(rng.integers(0, 3))) if hl.get("spiky") else 0
    if nsp:
        # spike tips on the upper silhouette, swept outward-and-back along the flow (C5, hair2 H2-11), each between two
        # V notches set slightly inside the outline
        n = len(outer)
        idx = np.linspace(int(n * .12), int(n * .88), nsp).astype(int)
        idx = np.unique(np.clip(idx + rng.integers(-1, 2, len(idx)), 1, n - 2))
        o2, sh2 = [], []
        ctr = np.array([outer[:, 0].mean(), .40])
        big = .06 if hl.get("spiky") else .03
        for i in range(n):
            if i in idx:
                a, b = outer[i - 1], outer[i + 1]
                m = outer[i]
                d = m - ctr
                d /= np.linalg.norm(d) + 1e-9
                side = np.sign(m[0] - ctr[0]) or 1
                ang = np.radians(28) * side                 # sweep toward the outside / back
                d = np.array([d[0] * np.cos(ang) - d[1] * np.sin(ang), d[0] * np.sin(ang) + d[1] * np.cos(ang)])
                inset = (ctr - m) / (np.linalg.norm(ctr - m) + 1e-9) * .012
                o2.append(m + inset)
                sh2.append(len(o2) - 1)
                o2.append(m + d * big * (.7 + rng.random() * .6) + (b - a) * .2)
                sh2.append(len(o2) - 1)
            else:
                o2.append(outer[i])
        outer = np.asarray(o2)
        spikes_sharp = sh2
    else:
        # neat cuts read as a helmet: break the outline with 2-3 small V notches (faces.md G38, C5)
        n = len(outer)
        idx = np.unique(rng.integers(int(n * .2), int(n * .8), 3))
        ctr = np.array([outer[:, 0].mean(), .40])
        outer = outer.copy()
        spikes_sharp = []
        for i in idx:
            d = ctr - outer[i]
            outer[i] = outer[i] + d / (np.linalg.norm(d) + 1e-9) * .022
            spikes_sharp += [i - 1, i, i + 1]
    # long styles: below the temple the side lock widens and falls past the jaw
    def lock_pts(s):
        """outer then inner edge of the side lock on side s; returns (outer list top->tip, inner list tip->top)"""
        if se is None:
            return [], []
        xo = float(sideline(s, .62))
        yawk = np.sin(yaw)
        out_, in_ = [], []
        if se > .7:
            for v in np.linspace(.68, se - .05, 6):
                widen = .02 + .1 * np.clip((v - .7) / .8, 0, 1) if hs == "long" else .02 - .02 * np.clip((v - .7) / .3, 0, 1)
                out_.append((xo + s * widen, v))
        tipx = xo - s * (.07 if hs != "bob" else .13)
        tip = (tipx, se)
        x_in_top = float(lay.surf(np.array([s * lay.R * .9]), np.array([v_side_top]))[0])
        if abs(yaw) > .05 and s == np.sign(yaw):                    # far side in 3/4: frame the cheek, never the eye
            lim = float(lay.contour_x(np.array([lay.c["eye_y"]]), s)[0]) - s * .03
            x_in_top = s * max(s * x_in_top, s * lim)
            xo = s * max(s * xo, s * (lim + s * .12))
            tipx = s * max(s * tipx, s * (lim + s * .04))
            tip = (tipx, se)
        if abs(yaw) > .2 and s == -np.sign(yaw):                    # near side in 3/4: hangs at the ear, not the cheek
            xe = s * lay.a(np.array([.7]))[0] * np.cos(yaw) - .10 * np.sin(yaw) - s * .07
            x_in_top = s * max(s * x_in_top, s * xe)
            tipx = s * max(s * tipx, s * (xe + s * .04))
            tip = (tipx, se)
        if hs == "bob":
            inner = [(tipx - s * .02, se - .08), (xo - s * .16, .82), (x_in_top - s * .01, .6)]
        elif hs == "long":
            inner = [(tipx - s * .03, se - .12), (xo - s * .14, 1.05), (xo - s * .14, .82), (x_in_top - s * .01, .62)]
        else:
            inner = [(tipx - s * .02, se - .1), (x_in_top + s * .0, (se + v_side_top) / 2 + .02)]
        if abs(yaw) > .2 and s == -np.sign(yaw):
            inner = [(s * max(s * x, s * xe), v) for x, v in inner]
        return out_ + [tip], inner

    lo, li = lock_pts(-1)
    ro, ri = lock_pts(1)
    # assemble: left tip -> left outer (bottom->top) ... crown ... right outer (top->bottom) -> right tip ->
    #           right inner -> bangs right->left -> left inner
    seq = []
    seq += [(x, y, 0) for x, y in lo[::-1][:1]]                    # left tip first
    seq += [(x, y, 0) for x, y in lo[::-1][1:]]
    base = len(seq)
    seq += [(x, y, 0) for x, y in outer]
    sharp += [base + i for i in spikes_sharp]
    seq += [(x, y, 0) for x, y in ro]
    if ro:
        sharp.append(len(seq) - 1)                                  # right tip
    if lo:
        sharp.append(0)
    seq += [(x, y, 0) for x, y in ri]
    # bangs: right temple -> left temple, alternating tips and gap peaks (projected on the surface)
    bl = sorted(bangs, key=lambda b: -b[0])
    gl = sorted(gaps, key=lambda g: -g[0])
    bang_pts = []
    xr = float(lay.surf(np.array([lay.R * .92]), np.array([.4]), lt * .3, flat)[0])
    for i, (ut, vt) in enumerate(bl):
        xt = float(lay.surf(np.array([ut]), np.array([vt]), .02, flat)[0])
        bang_pts.append((xt, vt, 1))
        if i < len(gl):
            ug, vg = gl[i]
            xg = float(lay.surf(np.array([ug]), np.array([vg]), .03, flat)[0])
            bang_pts.append((xg, vg, 1))
    if se is None or se < .5:
        bang_pts = [(xr, .45 if se is None else se, 0)] + bang_pts
    elif False:                                  # (temple V tried in r1; it read as a spike into the cheek)
        # 3/4: the near temple is wide; the hair edge rises to the temple hairline between the outer bang and the side
        # lock instead of cutting across the forehead in one diagonal (a V gap, A6)
        nr = -int(np.sign(yaw))
        ut, vt_ = nr * .37, .41
        xt_ = float(lay.surf(np.array([ut]), np.array([vt_]), .03, flat)[0])
        if nr > 0:
            bang_pts = [(xt_, vt_, 1)] + bang_pts
        else:
            bang_pts = bang_pts + [(xt_, vt_, 1)]
    seq += bang_pts
    seq += [(x, y, 0) for x, y in li]
    arr = np.asarray([(x, y) for x, y, _ in seq])
    for i, (_, _, f) in enumerate(seq):
        if f:
            sharp.append(i)
    Ppx = lay.px(arr[:, 0], arr[:, 1])
    Pf = poly_pts(Ppx, sharp=tuple(sorted(set(sharp))), n=7)
    covH_only = cv.cover(Pf)

    # ---- A2b/c: the bang silhouette shifted ~0.02 H down and away from the light, clipped to the face (cast shadow),
    # plus a 0.02 H rim under the hair
    sh_shift = np.array([-lightdir * .02 * H, .035 * H])
    cast = cv.cover(Pf + sh_shift)
    cv.paint(covF * cast * (1 - covH_only), skin_sh)

    cv.paint(covH_only, hair)
    covH = covH_only
    # ---- shadow-side dark mass on the cap (A6: big dark masses on the turning side): cap minus cap shifted to light
    shifted = cv.cover(Pf + np.array([lightdir * .10 * H, .03 * H]))
    cv.paint(covH * (1 - shifted), hair_sh)
    # under-layer darkness near the bang tips + side-lock inner edges (clumps cast shadows on each other, H2-6)
    # ---- bang ribbons: root near the parting, tip at the bang tip; dark half from ~35% length (A6)
    part_u = hl["part"] or 0.0
    root_v = .02
    nb = len(bangs)
    widths = []
    xs_sorted = sorted([b[0] for b in bangs])
    spacing = (xs_sorted[-1] - xs_sorted[0]) / max(1, nb - 1) if nb > 1 else .2
    for i, (ut, vt) in enumerate(sorted(bangs, key=lambda b: b[0])):
        ur = part_u + (ut - part_u) * .35
        mid_u = part_u + (ut - part_u) * .8
        sp = np.array([(ur, root_v - lt * .5), (mid_u, (root_v + vt) * .45), (ut, vt)])
        xs_ = lay.surf(sp[:, 0], np.clip(sp[:, 1], 0, 1), .03, flat)
        Q = crv(lay.px(xs_, sp[:, 1]), False, 10)
        n = len(Q)
        t = np.linspace(0, 1, n)
        w = spacing * H * 1.05 * np.clip((1 - t) ** .5 + .08, 0, 1.1)
        w[-3:] = w[-4] * np.array([.6, .3, .05])
        poly, Lr, Rr = ribbon(Q, w)
        cr = cv.cover(poly) * covH
        # dark half: the side away from the light, from ~35% of the length (A6)
        k = int(.35 * n)
        dside = Lr if (ut - part_u) * lightdir >= 0 else Rr
        darkside_is_left = (np.mean(Lr[:, 0] - Rr[:, 0]) * lightdir) < 0
        half = np.vstack([(Lr if darkside_is_left else Rr)[k:], Q[k:][::-1]])
        cv.fill(half, hair_sh, cr)
        # lock separation lines: interior weight, from mid-length to the tip, along both ribbon edges (A5)
        for E in (Lr, Rr):
            seg = E[int(.45 * n):-1]
            if len(seg) > 2:
                cv.line(seg, np.linspace(Wi * .3, Wi, len(seg)), inkc, covH)
    # side locks: one ribbon each with a dark inner half
    if se is not None:
        for s in (-1, 1):
            xo = float(lay.silhouette_x(np.array([.62]), ls, s)[0])
            x_in = float(lay.surf(np.array([s * lay.R * .9]), np.array([.45]))[0])
            sp = np.array([(x_in + s * .03, .30), ((x_in + xo) / 2, (se + .3) / 2), (xo - s * (.08 if hs != "bob" else .12), se - .02)])
            Q = crv(lay.px(sp[:, 0], sp[:, 1]), False, 10)
            n = len(Q)
            t = np.linspace(0, 1, n)
            w = .09 * H * np.clip((1 - t) ** .5 + .1, 0, 1)
            poly, Lr, Rr = ribbon(Q, w)
            cr = cv.cover(poly) * covH
            inner_is_left = np.mean(Lr[:, 0] - Rr[:, 0]) * s < 0
            half = np.vstack([(Lr if inner_is_left else Rr)[int(.2 * n):], Q[int(.2 * n):][::-1]])
            cv.fill(half, hair_sh, cr)
            seg = (Rr if inner_is_left else Lr)[int(.55 * n):-2]
            cv.line(seg, np.linspace(Wi * .2, Wi * .8, len(seg)), inkc, cr)
    # parting line (hair2 H2-12) and crown flow lines toward the back (interior weight)
    if hl["part"] is not None and hs not in ("bun", "ponytail"):
        pu = hl["part"]
        p0 = lay.P(np.array([pu]), np.array([.02]), lt * .7, flat=flat)[0]
        p1 = lay.P(np.array([pu + .01]), np.array([.16]), .02, flat=flat)[0]
        cv.line(crv(np.array([p0 + np.array([0, -.04 * H]), p0, p1]), False, 5), taper(11, Wi), inkc, covH)
    if hs in ("bun", "ponytail"):                                   # gathering lines toward the tie / bun (H2-15)
        for k in (-1, 1):
            a0 = lay.P(np.array([k * .25]), np.array([.15]), lt, flat=flat)[0]
            a1 = lay.px(np.array([k * .05 + (hl.get("tail", {}) or {}).get("tie", (0, 0))[0] * .5]), np.array([-.02]))[0]
            cv.line(crv(np.array([a0, (a0 + a1) / 2 + np.array([0, -.01 * H]), a1]), False, 6), taper(13, Wi * .9), inkc, covH)
    # thin strand lines from the parting along the flow (A6 "thin streaks"; DEV refs show a few fine strands per
    # clump, hair2 H2-5 "no more than five to eight per area")
    for k in range(int(rng.integers(5, 9))):
        u1 = (rng.random() * 2 - 1) * .34
        u0 = part_u + (u1 - part_u) * .3
        v1 = .22 + rng.random() * .14
        sp = np.array([(u0, .03), ((u0 + u1) / 2, .12), (u1, v1)])
        Q = crv(lay.px(lay.surf(sp[:, 0], sp[:, 1], lt * .6, flat), sp[:, 1]), False, 8)
        cv.line(Q, taper(len(Q), Wi * .75, ends=.35), mix(hair_deep, inkc, .5), covH, alpha=.85)
    # ---- outline the whole front hair now (A5, as laid)
    cv.line(Pf, W, inkc, closed=True)
    # ---- hair highlight: a GENERATED shape (angel-ring arc / broken band / strand glints / none) from style, length,
    # value, light side and seed (A6, H2-7, H2-14); no single reference's zigzag is stamped on every head
    _hair_highlight(cv, lay, hl, p, H, covH, hair, hair_hi, lightdir, rng, lt, flat, part_u)
    return covH


def _lozenge(P, w):
    """a closed tapered sliver along polyline P with peak width w (both ends pointed)"""
    t = np.linspace(0, 1, len(P))
    poly, _, _ = ribbon(P, w * np.sin(np.pi * t) ** .7 + .2)
    return poly


# highlight families and their ranges (H units). Ranges span the DEV anime references (critic10 refbench dev: a soft
# glossy ring on the coloured manga head, separated lozenges on Wikipe-tan, short strand glints and no ring on the
# game portraits with dark hair) and hair2 H2-7 / H2-14 (band follows the dome on the lit side, broken between clumps;
# curls/short hair get short single lines; very dark hair often only glints).
HIGHLIGHT = dict(v=(.13, .28), width=(.014, .034), span=(.40, .75), bias=(.03, .14), pieces=(2, 7), glints=(3, 6),
                 glint_len=(.04, .10))
HL_WEIGHTS = {"long": dict(ring=.45, band=.35, glints=.20, none=.0), "bob": dict(ring=.4, band=.35, glints=.2, none=.05),
              "ponytail": dict(ring=.45, band=.3, glints=.2, none=.05), "bun": dict(ring=.4, band=.3, glints=.2, none=.1),
              "short": dict(ring=.1, band=.3, glints=.4, none=.2)}


def _hair_highlight(cv, lay, hl, p, H, covH, hair, hair_hi, lightdir, rng, lt, flat, part_u):
    hs = hl.get("style0", hl["style"])
    if hs in ("buzz", "bald"):
        return "none"
    r = np.random.default_rng(int(p.get("seed", 0)) * 7177 + sum(map(ord, hs)) + 13)
    W_ = dict(HL_WEIGHTS.get(hl["style"], HL_WEIGHTS["short"]))
    v_hair = _hsv(hair)[2]
    if v_hair < .34:                                   # very dark hair: mostly glints or nothing
        W_ = dict(ring=W_["ring"] * .4, band=W_["band"] * .6, glints=W_["glints"] + .2, none=W_["none"] + .25)
    if hl.get("spiky"):
        W_["ring"] = 0.0
    keys = list(W_)
    pr = np.array([W_[k] for k in keys], float)
    mode = keys[int(r.choice(len(keys), p=pr / pr.sum()))]
    if mode == "none":
        return mode
    L_ = lambda k: HIGHLIGHT[k][0] + (HIGHLIGHT[k][1] - HIGHLIGHT[k][0]) * r.random()
    vb = L_("v")
    span = L_("span")
    bias = lightdir * L_("bias")
    curv = .18 + r.random() * .2
    col = hair_hi
    if mode in ("ring", "band"):
        u0, u1 = -span / 2 + bias, span / 2 + bias
        us = np.linspace(u0, u1, 40)
        vs = vb + curv * (us - bias * .5) ** 2

        def arc(ua, ub, dv=0.0):
            m = (us >= ua) & (us <= ub)
            if m.sum() < 3:
                return None
            return lay.px(lay.surf(us[m], np.maximum(vs[m] + dv, .01), lt * .9, flat), vs[m] + dv)
        if mode == "ring":
            npieces = int(r.integers(2, 4))
            cuts = np.sort(r.uniform(u0 + .08, u1 - .08, npieces - 1))
            edges = np.r_[u0, cuts, u1]
            w = L_("width") * H
            for i in range(npieces):
                P = arc(edges[i] + .015, edges[i + 1] - .015)
                if P is not None:
                    cv.fill(_lozenge(P, w * (.6 + .4 * r.random())), col, covH)
        else:
            n = int(r.integers(HIGHLIGHT["pieces"][0] + 2, HIGHLIGHT["pieces"][1] + 1))
            cs_ = np.sort(r.uniform(u0, u1, n))
            for c_ in cs_:
                half = (.025 + .03 * r.random())
                vv = vb + curv * (c_ - bias * .5) ** 2 + (r.random() - .5) * .025
                # each piece leans along its lock (toward the parting), not along the ring
                d_ = (c_ - part_u) * .35
                P = lay.px(lay.surf(np.array([c_ - half * .5 - d_ * .2, c_ + half * .5 + d_ * .2]), np.array([vv - half * .3,
                                     vv + half * .3]), lt * .9, flat), np.array([vv - half * .3, vv + half * .3]))
                P = np.linspace(P[0], P[1], 8)
                cv.fill(_lozenge(P, L_("width") * H * .8), col, covH)
    else:                                              # glints: short strokes along the lock direction, lit side
        n = int(r.integers(*HIGHLIGHT["glints"]) + 1)
        for k in range(n):
            u = bias + (r.random() - .5) * span
            v = vb + curv * u * u + (r.random() - .5) * .06
            ln = L_("glint_len")
            dirn = np.array([(u - part_u) * .5, 1.0])
            dirn /= np.linalg.norm(dirn)
            uu = np.array([u, u + dirn[0] * ln])
            vv = np.array([v, v + dirn[1] * ln])
            P = lay.px(lay.surf(uu, np.maximum(vv, .01), lt * .8, flat), vv)
            cv.fill(_lozenge(np.linspace(P[0], P[1], 8), (.008 + .008 * r.random()) * H), col, covH)
    return mode


def _scallop(P, k, bulge, rng, outward, cap=1e9):
    """split polyline P (pixels) into k arcs that bulge toward `outward` (+1 = left normal); returns points and the
    indices of the notches between arcs (sharp corners, C5 "silhouette = breaks")"""
    L = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    cuts = np.sort(np.r_[0, rng.uniform(.08, .92, k - 1), 1]) * L[-1]
    cuts = np.r_[0, np.cumsum(np.diff(cuts) * .6 + L[-1] / k * .4)]
    cuts = cuts / cuts[-1] * L[-1]
    out, sharp = [], []
    for i in range(k):
        t = np.linspace(cuts[i], cuts[i + 1], 9)
        Q = np.stack([np.interp(t, L, P[:, 0]), np.interp(t, L, P[:, 1])], 1)
        d = Q[-1] - Q[0]
        n = np.array([-d[1], d[0]]) / (np.hypot(*d) + 1e-9) * outward
        h = np.sin(np.linspace(0, np.pi, 9)) * min(np.hypot(*d) * bulge, cap) * (.7 + .6 * rng.random())
        sharp.append(len(out))
        out.extend(Q[:-1] + n * h[:-1, None])
    out.append(P[-1])
    sharp.append(len(out) - 1)
    return np.asarray(out), sharp


def _curly(cv, lay, hl, p, H, W, Wi, hair, hair_sh, hair_deep, hair_hi, inkc, lightdir, covF, skin_sh, rng,
           which="front"):
    """curly / coily hair (hair2 H2-23): an irregular scalloped cloud (never a sphere) from the jaw over the crown,
    one hair tone with a dark lower/shadow-side mass (H2-6 receding layer darker), C-shaped curl marks inside and
    highlight specks on the outer turns of the lit side (H2-14); the front piece is a scalloped hairline."""
    yaw = lay.yaw
    lt, ls = hl["lift"]
    be = hl["back_end"]
    fem = p["sex"] == "f"
    if which == "back":
        shift_back = -np.sin(yaw) * .22
        bw = hl["back_hw"]
        vs = np.linspace(be, 0, 26)
        lift = ls + (lt - ls) * np.clip(1 - vs / .45, 0, 1) ** 2
        if not fem:
            lift = lift * (1 - .6 * np.clip((vs - .4) / .3, 0, 1))
        wid = np.where(vs > .5, (lay.R + ls) + (bw - lay.R - ls) * np.clip((vs - .5) / max(be - .5, .1), 0, 1) ** .7,
                       0)
        left = []
        right = []
        for v, l, wd in zip(vs, lift, wid):
            xl = lay.silhouette_x(np.array([v]), l, -1)[0] + shift_back * (v > .3)
            xr = lay.silhouette_x(np.array([v]), l, 1)[0] + shift_back * (v > .3)
            if wd:
                xl, xr = min(xl, -wd + shift_back), max(xr, wd + shift_back)
            vy = v - l * np.clip(1 - v / .3, 0, 1) ** 1.5
            left.append((xl, vy))
            right.append((xr, vy))
        bot = [(right[0][0] * .55, be + .02), (0.0 + shift_back, be + .05), (left[0][0] * .55, be + .02)]
        P = lay.px(*np.asarray(left + right[::-1] + bot + [left[0]]).T)
        k = 15 + int(rng.integers(0, 5))
        Ps, sharp = _scallop(P, k, .34, rng, -1, cap=.05 * H)
        Pc = poly_pts(Ps, sharp=tuple(sharp), n=4)
        cov = cv.fill(Pc, hair)
        # dark mass: lower part and the shadow side (cloud minus cloud shifted up toward the light)
        up = cv.cover(Pc * np.array([1, 1]) + np.array([lightdir * .09 * H, -.16 * H]))
        cv.paint(cov * (1 - up), hair_sh)
        cv.line(Pc, W, inkc, closed=True)
        _curl_marks(cv, Pc, cov, H, Wi, inkc, hair_hi, lightdir, rng, 26)
        return cov
    # front: cranium cap above a scalloped hairline (covers the face plate's cranium)
    near = -int(np.sign(yaw)) if abs(yaw) > .2 else 0

    def side_pts(sd):
        vs = np.linspace(.74 if sd == near else .50, 0, 22)
        lift = (ls * .5) + (lt * .6 - ls * .5) * np.clip(1 - vs / .45, 0, 1) ** 2
        return [(lay.silhouette_x(np.array([v]), l, sd)[0], v - l * np.clip(1 - v / .3, 0, 1) ** 1.5)
                for v, l in zip(vs, lift)]
    left, right = side_pts(-1), side_pts(1)
    # 3/4: the hair covers the back of the skull behind the ear on the near side (the face plate is the whole head)
    xbk = near * lay.a(np.array([.7]))[0] * np.cos(yaw) - .10 * np.sin(yaw) + near * .01 if near else 0
    bridge = [(xbk, .74), (xbk, .52)] if near else []
    us = np.linspace(.40, -.40, 15)
    hv = .27 + .10 * (np.abs(us) / .4) ** 2.2 + .04 * (not fem)
    hairline = [(float(lay.surf(np.array([u]), np.array([v]), .03, .7)[0]), v) for u, v in zip(us, hv)]
    Hl = lay.px(*np.asarray(hairline).T)
    Hs, sharp = _scallop(Hl, 7 + int(rng.integers(0, 2)), .42, rng, -1, cap=.035 * H)
    rb = bridge if near == 1 else []
    lb = bridge[::-1] if near == -1 else []
    top = lay.px(*np.asarray(left + right[::-1] + rb).T)
    tail_ = lay.px(*np.asarray(lb).T) if lb else np.zeros((0, 2))
    Pc = np.vstack([top, Hs, tail_])
    sharpall = tuple(i + len(top) for i in sharp)
    Pc = poly_pts(Pc, sharp=sharpall + (0, len(top) - 1), n=4)
    cast = cv.cover(Pc + np.array([-lightdir * .02 * H, .03 * H]))
    cv.paint(covF * cast, skin_sh)                                  # A2c bang shadow on the forehead
    cov = cv.fill(Pc, hair)
    up = cv.cover(Pc + np.array([lightdir * .06 * H, -.05 * H]))
    cv.paint(cov * (1 - up), hair_sh)
    cv.line(Hs, W, inkc)
    _curl_marks(cv, Pc, cov, H, Wi, inkc, hair_hi, lightdir, rng, 10)
    return cov


def _curl_marks(cv, P, cov, H, Wi, inkc, hi, lightdir, rng, n):
    """C-shaped curl marks (interior ink, the shadow inside each curve) + highlight ticks on the lit outer turns"""
    x0, y0 = P.min(0)
    x1, y1 = P.max(0)
    m = 0
    tries = 0
    while m < n and tries < n * 8:
        tries += 1
        x, y = x0 + rng.random() * (x1 - x0), y0 + rng.random() * (y1 - y0)
        xi, yi = int(np.clip(x, 0, cv.S - 1)), int(np.clip(y, 0, cv.S - 1))
        if cov[yi, xi] < .99:
            continue
        r = (.03 + rng.random() * .025) * H
        a0 = rng.random() * 2 * np.pi
        aa = a0 + np.linspace(0, 3.6, 10)
        C = np.stack([x + r * np.cos(aa), y + r * .8 * np.sin(aa)], 1)
        cv.line(C, taper(10, Wi * .9, ends=.3), inkc, cov)
        if (x - (x0 + x1) / 2) * lightdir > -.05 * (x1 - x0) and y < (y0 + y1) / 2 + .1 * (y1 - y0):
            ah = np.linspace(-2.4, -1.4, 5)
            Hh = np.stack([x + r * 1.1 * np.cos(ah), y + r * .9 * np.sin(ah)], 1)
            cv.line(Hh, taper(5, .011 * H, ends=.4), hi, cov)
        m += 1


# ====================================================================================== entry points
KNOB = "anime2d"      # PYDRAW_EXP anime2d=0 -> the kit falls back (figure.render_figure honours KNOB)


def _rgb255(c):
    return tuple(int(round(float(x) * 255)) for x in np.asarray(c, float)[:3])


def cel_skin(c):
    """anime cel base skin is lighter and cleaner than a realistic skin tone (A3 example base 250,228,188 ~ L* 92;
    critic10 DEV anime L p98 91-98): lift the value toward white, more for light skin, so deep skin keeps its depth"""
    h, s, v = _hsv(c)
    k = .45 * np.clip((v - .35) / .55, 0, 1) + .08
    return _rgb(h, s * (1 - .25 * k), v + (1 - v) * k)


def params_from_figure(fig):
    """the kit's Person / Pose / value plan / hair layout -> this renderer's params (one person, shared by styles)"""
    P, pose, L, HL, V = fig.person, fig.pose, fig.layout, fig.hair, fig.plan
    a = P.age
    age = "child" if a < 12.5 else "teen" if a < 18 else "elderly" if a >= 60 else "adult"
    own = params_from_prompt(fig.text, fig.seed)            # garment words only (the kit has no garment type yet)
    m = V.materials
    hs = P.hair_style if P.hair_style in ("short", "long", "bob", "ponytail", "curly", "bun", "buzz", "bald") else "short"
    p = dict(own)
    p.update(age=age, age_years=float(a), sex="f" if P.sex < .5 else "m", hair_style=hs, yaw=float(np.radians(pose.yaw)),
             smile=1.0 if getattr(P, "expression", "neutral") == "smile" else 0.0, seed=int(fig.seed),
             glasses=bool(P.glasses), beard=P.beard,
             rgb=dict(skin=cel_skin(_rgb255(m["skin"])), hair=_rgb255(m["hair"]), eyes=_rgb255(m["eyes"]),
                      cloth=_rgb255(m["cloth"]) if getattr(P, "cloth_color", None) else
                      CLOTHES.get(own["garment_color"], _rgb255(m["cloth"])),
                      # anime grounds are near-white (critic10 DEV anime refs: L p98 91-98; the lightest light is the
                      # ground, C1); keep the plan's hue as a pale tint
                      bg=mix(_rgb255(m["bg"]), (255, 255, 255), .84)),
             light=int(np.sign(L.light_side) or 1),
             fringe="spiky" if re.search(r"\bspiky\b", fig.text.lower()) else getattr(HL, "fringe", None),
             part_side=(HL.parting or {}).get("side") if getattr(HL, "parting", None) else None)
    p["fx"] = getattr(L, "fx", None)                         # wave 20 faces lane spec (None unless fx_face=1)
    crown = np.asarray(L.pt["crown"], float)
    p["place"] = (float(L.H), float(crown[1]), float(crown[0]))
    return p


def render(fig, size=None, seed=0, trace=None):
    """the style-module contract (pydraw/figure/__init__.py): the kit's Figure -> HxWx3 uint8"""
    p = params_from_figure(fig)
    S = int(fig.layout.size)
    lay = layout(p, S)
    hl = hair_layout(p)
    if trace is not None:
        trace.append("anime: %s %s %s hair, %s fringe, yaw %.0f deg" % (p["age"], p["sex"], hl["style0"], hl["fringe"],
                                                                         np.degrees(p["yaw"])))
    img = draw(lay, hl, p)
    cl = p.get("_claim")
    if cl:                                    # report the drawn landmarks on the figure (subject's L = viewer's right)
        L = fig.layout
        L.pt["eye_R"], L.pt["eye_L"] = np.array(cl["eyes"][-1]), np.array(cl["eyes"][1])
        L.pt["nose_base"], L.pt["nose_tip"] = np.array(cl["nose"]), np.array(cl["nose"])
        L.pt["mouth_c"], L.pt["chin"], L.pt["crown"] = np.array(cl["mouth"]), np.array(cl["chin"]), np.array(cl["crown"])
        L.face = np.asarray(cl["face"], float)
    return img


def render_prompt(prompt, seed=0, size=512, params=None, kit=True):
    """prompt -> image. kit=True goes through the kit (pydraw.figure.build_figure); kit=False uses the stand-in parser"""
    if knob(KNOB, 1.0) == 0:
        return None
    if kit and params is None:
        from pydraw.figure import build_figure
        return render(build_figure(prompt, "anime", size, seed), size, seed, [])
    p = params or params_from_prompt(prompt, seed)
    return draw(layout(p, size), hair_layout(p), p)


if __name__ == "__main__":
    import sys
    img = render_prompt(sys.argv[1] if len(sys.argv) > 1 else "anime portrait of a girl", int(sys.argv[2]) if len(sys.argv) > 2 else 0)
    Image.fromarray(img).save(sys.argv[3] if len(sys.argv) > 3 else "/tmp/anime.png")
