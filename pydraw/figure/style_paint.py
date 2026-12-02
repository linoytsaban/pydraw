"""Painted portrait (wave 18, paint lane): oil, gouache, watercolour and "realistic portrait" heads + shoulders.

Pure code: numpy + PIL + scipy, no learned models, weights or image files. The METHOD comes from the wave-17 Sargent
master copy (out/copy17/painted/code/copyB.py, the painter's order) and docs/research18/copy_rules.md P-R1..P-R10; no
coordinate or colour of that copy is reused (it describes one picture). Every number below is a range across references
or a research-doc value (cited), varied by the person's params and the seed.

Painter's order (copyB order, C9):
  1 value plan + palette (P-R1, research16 rule 5 gamut, rule 11 mud: one shadow temperature)
  2 toned ground (counterchange: light ground beside the dark hair pocket, research16 rule 1)
  3 big masses in z order: back hair, torso/clothes (own yaw, P-R8), neck, ears, face plate
  4 designed face planes: one lit-plane shape + one shadow shape split by a designed boundary (P-R2), lower face lit on
    the light side down to the chin and a diagonal chin cast following the jaw (P-R7)
  5 features as value masses (P-R3)
  6 hair: 2-3 value masses, clumps with uneven tips, lit-side strokes, broken / partly lost silhouette, overlapping the
    face (P-R4, P-R6)
  7 edge budget: 3-4 hard edges, the rest softened 3-8 px at H~230 px (P-R5)
  8 brush marks along the form (structure tensor isophotes) carrying edges (P-R10), then the medium pass
Knob: PYDRAW_EXP fig_paint=0 turns the painted portrait off (callers fall back to the old path). Sub-knobs for the
ablation (each =0 turns one decision off): pp_planes, pp_features, pp_chincast, pp_hairvalues, pp_edges, pp_marks,
pp_medium.

Layout: the kit lane (pydraw/figure/layout.py, hairlayout.py) owns the landmark layout. Until its API is merged this
module carries a stand-in with the same idea (a projected head: front-view head units -> image px for any yaw), so the
painter only consumes 2D shapes + a projection function. `draw(...)` is the entry point.
"""
import math
import os
import re

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage

KNOB = "fig_paint"


def _exp():
    return dict(kv.split("=", 1) for kv in os.environ.get("PYDRAW_EXP", "").split(",") if "=" in kv)


def on(name, default="1"):
    return _exp().get(name, default) != "0"


# ============================================================ colour (OKLab; Ottosson 2020 formulas)
def _lin(c):
    c = np.asarray(c, np.float32)
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def _gam(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= .0031308, c * 12.92, 1.055 * np.power(c, 1 / 2.4) - .055)


def to_lab(rgb):
    r, g, b = np.moveaxis(_lin(rgb), -1, 0)
    l = np.cbrt(.4122214708 * r + .5363325363 * g + .0514459929 * b)
    m = np.cbrt(.2119034982 * r + .6806995451 * g + .1073969566 * b)
    s = np.cbrt(.0883024619 * r + .2817188376 * g + .6299787005 * b)
    return np.stack([.2104542553 * l + .7936177850 * m - .0040720468 * s,
                     1.9779984951 * l - 2.4285922050 * m + .4505937099 * s,
                     .0259040371 * l + .7827717662 * m - .8086757660 * s], -1).astype(np.float32)


def from_lab(lab):
    L, a, b = np.moveaxis(np.asarray(lab, np.float32), -1, 0)
    l = (L + .3963377774 * a + .2158037573 * b) ** 3
    m = (L - .1055613458 * a - .0638541728 * b) ** 3
    s = (L - .0894841775 * a - 1.2914855480 * b) ** 3
    r = 4.0767416621 * l - 3.3077115913 * m + .2309699292 * s
    g = -1.2684380046 * l + 2.6097574011 * m - .3413193965 * s
    bb = -.0041960863 * l - .7034186147 * m + 1.7076147010 * s
    return _gam(np.stack([r, g, bb], -1)).astype(np.float32)


def lch(L, C, h):
    """OKLCh -> sRGB 0..1 (h in degrees)"""
    return from_lab([L, C * math.cos(math.radians(h)), C * math.sin(math.radians(h))])


def lch_of(rgb):
    L, a, b = to_lab(np.asarray(rgb, np.float32))
    return float(L), float(math.hypot(a, b)), float(math.degrees(math.atan2(b, a)) % 360)


def hexc(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255


def shift(rgb, L=None, dL=0.0, C=None, kC=1.0, dh=0.0):
    """set/shift a colour's OKLab lightness, scale its chroma, rotate its hue"""
    L0, C0, h0 = lch_of(rgb)
    return lch(L if L is not None else L0 + dL, (C if C is not None else C0) * kC, h0 + dh)


def mixc(a, b, t):
    return (np.asarray(a, np.float32) * (1 - t) + np.asarray(b, np.float32) * t).astype(np.float32)


def lum(img):
    """OKLab L of an image (the value the plan is written in)"""
    return to_lab(img)[..., 0]


# ============================================================ 2D painting kit (stand-in for pydraw/figure/kit.py)
SS = 2


class Canvas:
    def __init__(self, W, H, colour=(0.5, 0.5, 0.5)):
        self.W, self.H = W, H
        self.img = np.empty((H, W, 3), np.float32)
        self.img[:] = np.asarray(colour, np.float32)


def spline(pts, closed=True, n=8):
    """Catmull-Rom through the points (the painter's decided contour)"""
    P = np.asarray(pts, np.float64)
    if len(P) < 3:
        return P
    P = np.vstack([P[-1], P, P[0], P[1]]) if closed else np.vstack([P[0], P, P[-1]])
    t = np.linspace(0, 1, n, endpoint=False)[:, None]
    t2, t3 = t * t, t * t * t
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        out.append(.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    out = np.vstack(out)
    if not closed:
        out = np.vstack([out, P[-2]])
    return out


def _raster(cv, bbox, soft, draw):
    W, H = cv.W, cv.H
    pad = int(3 * soft + 3)
    x0, y0 = max(0, int(math.floor(bbox[0])) - pad), max(0, int(math.floor(bbox[1])) - pad)
    x1, y1 = min(W, int(math.ceil(bbox[2])) + pad), min(H, int(math.ceil(bbox[3])) + pad)
    m = np.zeros((H, W), np.float32)
    if x1 - x0 < 1 or y1 - y0 < 1:
        return m
    im = Image.new("L", ((x1 - x0) * SS, (y1 - y0) * SS), 0)
    draw(ImageDraw.Draw(im), x0, y0)
    im = im.resize((x1 - x0, y1 - y0), Image.BOX)
    if soft > 0.05:
        im = im.filter(ImageFilter.GaussianBlur(soft))
    m[y0:y1, x0:x1] = np.asarray(im, np.float32) / 255
    return m


def poly_mask(cv, pts, soft=0.0, smooth=True):
    P = spline(pts) if smooth and len(pts) >= 3 else np.asarray(pts, np.float64)
    if len(P) < 3:
        return np.zeros((cv.H, cv.W), np.float32)
    bb = (P[:, 0].min(), P[:, 1].min(), P[:, 0].max(), P[:, 1].max())
    return _raster(cv, bb, soft, lambda d, x0, y0: d.polygon([((x - x0) * SS, (y - y0) * SS) for x, y in P], fill=255))


def ell_mask(cv, cx, cy, rx, ry, soft=0.0, rot=0.0):
    t = np.linspace(0, 2 * np.pi, 40, endpoint=False)
    c, s = math.cos(rot), math.sin(rot)
    x, y = rx * np.cos(t), ry * np.sin(t)
    return poly_mask(cv, np.stack([cx + c * x - s * y, cy + s * x + c * y], 1), soft, smooth=False)


def put(cv, m, col, a=1.0):
    c = np.asarray(col, np.float32)
    al = np.clip(m * a, 0, 1)[..., None]
    if c.ndim == 1:
        c = c[None, None]
    cv.img[:] = cv.img * (1 - al) + c * al


def soften(cv, m, r):
    """lose edges: blend toward a blurred copy inside m (edge control after the fact)"""
    if r <= 0.05:
        return
    b = ndimage.gaussian_filter(cv.img, (r, r, 0))
    al = np.clip(m, 0, 1)[..., None]
    cv.img[:] = cv.img * (1 - al) + b * al


def stroke(cv, pts, col, width, a=1.0, soft=0.6, taper=(0.15, 0.85), smooth=True, closed=False):
    """a tapered brush/pen mark along a curve: width ramps up over the first taper[0] and down after taper[1]"""
    P = spline(pts, closed=closed, n=8) if smooth and len(pts) >= 3 else np.asarray(pts, np.float64)
    n = len(P)
    if n < 2:
        return
    t = np.linspace(0, 1, n)
    w = width * np.clip(np.minimum(t / max(taper[0], 1e-3), (1 - t) / max(1 - taper[1], 1e-3)), .15, 1.0) ** .6
    d = np.gradient(P, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9
    nrm = np.stack([-d[:, 1], d[:, 0]], 1) * (w[:, None] / 2)
    poly = np.vstack([P + nrm, (P - nrm)[::-1]])
    put(cv, poly_mask(cv, poly, soft, smooth=False), col, a)


def _box(m):
    ys, xs = np.nonzero(m > .02)
    if not len(xs):
        return None
    return xs.min(), ys.min(), xs.max() + 1, ys.max() + 1


# ============================================================ prompt -> params (stand-in for kit's params)
# Monk Skin Tone scale (E. Monk 2019; skintone.google): ten published swatches, light -> dark.
MST = ["#f6ede4", "#f3e7db", "#f7ead0", "#eadaba", "#d7bd96", "#a07e56", "#825c43", "#604134", "#3a312a", "#292420"]
SKIN_WORDS = [(r"\b(pale|fair|porcelain|light[- ]skinned|light skin)\b", (0, 2)),
              (r"\b(olive|tan|tanned|medium skin|east asian|asian|latina|latino|hispanic|mediterranean)\b", (3, 5)),
              (r"\b(brown[- ]skinned|brown skin|south asian|indian|middle eastern|arab)\b", (5, 7)),
              (r"\b(dark[- ]skinned|dark skin|black (?:woman|man|girl|boy|person|child|lady|gentleman)|african)\b", (7, 9))]
HAIR_COL = {  # OKLCh (L, C, h) of the hair's mid value; ranges from research17 hair2 H2-26/H2-28 (melanin order)
    "black": (.24, .015, 60), "dark": (.29, .03, 55), "brown": (.40, .05, 60), "auburn": (.44, .10, 45),
    "red": (.52, .12, 50), "blonde": (.72, .08, 85), "grey": (.66, .012, 80), "white": (.84, .01, 90)}
HAIR_WORDS = [(r"\b(black hair|black-haired|raven)\b", "black"), (r"\b(dark hair|dark-haired|brunette)\b", "dark"),
              (r"\b(brown hair|brown-haired|chestnut)\b", "brown"), (r"\b(auburn)\b", "auburn"),
              (r"\b(red hair|red-haired|redhead|ginger|copper hair)\b", "red"),
              (r"\b(blonde|blond|golden hair|fair hair|fair-haired)\b", "blonde"),
              (r"\b(grey hair|gray hair|grey-haired|gray-haired|silver hair|salt and pepper)\b", "grey"),
              (r"\b(white hair|white-haired)\b", "white")]
STYLE_WORDS = [(r"\b(ponytail|pony tail)\b", "ponytail"), (r"\b(bun|updo|chignon|top knot|topknot)\b", "bun"),
               (r"\b(curly|curls|afro|coily|ringlets|wavy hair)\b", "curly"), (r"\b(bob|bobbed|shoulder[- ]length)\b", "bob"),
               (r"\b(long hair|long-haired|long straight|flowing hair|long)\b", "long"),
               (r"\b(short hair|short-haired|crew cut|buzz cut|cropped hair|pixie)\b", "short"), (r"\b(bald|shaved head)\b", "bald")]
CLOTH_COL = {"red": (.50, .13, 28), "blue": (.45, .09, 255), "navy": (.32, .07, 265), "green": (.48, .08, 150),
             "olive": (.50, .06, 115), "black": (.22, .005, 260), "white": (.90, .012, 90), "grey": (.58, .008, 250),
             "gray": (.58, .008, 250), "yellow": (.80, .11, 95), "brown": (.40, .05, 60), "pink": (.75, .07, 10),
             "purple": (.42, .09, 310), "orange": (.66, .12, 55), "cream": (.88, .03, 90), "teal": (.52, .07, 200)}
MEDIA = [("watercolor", r"\b(watercolou?rs?|aquarelle|wet on wet)\b"), ("gouache", r"\b(gouache|tempera|poster paint)\b"),
         ("realistic", r"\b(realistic|photorealistic|lifelike|hyperrealistic|realism)\b"),
         ("oil", r"\b(oil|oils|impasto|oil painting|acrylic|painted|painting)\b")]


def media_of(text):
    t = (text or "").lower()
    for name, pat in MEDIA:
        if re.search(pat, t):
            return name
    return "oil"


def params_from_prompt(text, seed=0):
    """stand-in for the kit's params: age, sex, hair style + colour, skin, light side, yaw, clothes, smile, medium"""
    t = (text or "").lower()
    rng = np.random.default_rng(seed * 7919 + 17)
    p = {"seed": seed, "text": t}
    if re.search(r"\b(teen|teenage|teenager|adolescent)\b", t):
        age = 15
    elif re.search(r"\b(middle[- ]aged)\b", t):
        age = 48
    elif re.search(r"\b(baby|toddler|child|kid|little (?:girl|boy)|girl|boy|schoolgirl|schoolboy)\b", t):
        age = 8 if not re.search(r"\b(baby|toddler)\b", t) else 4
    elif re.search(r"\b(old|elderly|grandmother|grandfather|grandma|grandpa|aged|senior|wrinkled)\b", t):
        age = 72
    elif re.search(r"\b(young)\b", t):
        age = 23
    else:
        age = int(rng.integers(24, 40))
    p["age"] = age
    if re.search(r"\b(woman|women|girl|lady|female|mother|grandmother|grandma|she|her|queen|princess|schoolgirl|actress)\b", t):
        p["sex"] = "f"
    elif re.search(r"\b(man|men|boy|male|gentleman|father|grandfather|grandpa|he|his|king|prince|schoolboy|actor)\b", t):
        p["sex"] = "m"
    else:
        p["sex"] = "f" if rng.random() < .5 else "m"
    skin = None
    for pat, (a, b) in SKIN_WORDS:
        if re.search(pat, t):
            skin = int(rng.integers(a, b + 1))
    p["skin"] = skin if skin is not None else int(rng.choice([1, 2, 3, 4, 5, 6, 7, 8]))
    style = None
    for pat, s in STYLE_WORDS:
        if re.search(pat, t):
            style = s
            break
    if style is None:
        style = "short" if p["sex"] == "m" else str(rng.choice(["long", "bob", "ponytail", "bun", "curly"]))
    p["hair"] = style
    col = None
    m = re.search(r"\b(black|dark|brown|auburn|red|ginger|blonde|blond|grey|gray|silver|white)(?:[- ]haired)?\s+(?:\w+\s+)?(hair|bob|ponytail|bun|curls|locks|braid|afro|updo)\b", t)
    if m:
        col = {"ginger": "red", "blond": "blonde", "gray": "grey", "silver": "grey"}.get(m.group(1), m.group(1))
    for pat, c in HAIR_WORDS if col is None else []:
        if re.search(pat, t):
            col = c
            break
    if col is None:
        if age >= 65:
            col = "grey" if rng.random() < .7 else "white"
        elif p["skin"] >= 6:
            col = "black" if rng.random() < .6 else "dark"
        else:
            col = str(rng.choice(["dark", "brown", "brown", "black", "auburn", "blonde"]))
    p["hair_col"] = col
    if re.search(r"\b(light|lit|lighting|sun|window) (?:from|on) the left\b|\bleft[- ]lit\b|\bfrom the left\b", t):
        p["light"] = -1
    elif re.search(r"\b(light|lit|lighting|sun|window) (?:from|on) the right\b|\bright[- ]lit\b|\bfrom the right\b", t):
        p["light"] = 1
    else:
        p["light"] = -1 if rng.random() < .6 else 1
    if re.search(r"\b(three[- ]quarters?|3/4|turned|half[- ]turned|looking (?:left|right|away|aside|to the side))\b", t):
        sgn = 1 if re.search(r"\b(right)\b", t) else (-1 if re.search(r"\b(left)\b", t) else (1 if rng.random() < .5 else -1))
        p["yaw"] = sgn * float(rng.uniform(26, 34))
    elif re.search(r"\b(front|frontal|facing (?:the )?(?:viewer|camera|us|forward)|straight on|head[- ]on)\b", t):
        p["yaw"] = float(rng.uniform(-4, 4))
    else:
        p["yaw"] = float(rng.choice([0.0, 0.0, 1.0, -1.0])) * float(rng.uniform(20, 32))
    # contrapposto: the torso turns less than the head, often the other way (P-R8)
    p["torso_yaw"] = -0.4 * p["yaw"] + float(rng.uniform(-14, 14)) if abs(p["yaw"]) < 8 else 0.25 * p["yaw"] + float(rng.uniform(-10, 4)) * np.sign(p["yaw"])
    cl = None
    m = re.search(r"\b(%s)\s+(?:\w+\s+)?(dress|shirt|sweater|jumper|coat|blouse|jacket|scarf|suit|top|t-shirt|robe|cardigan|hoodie|vest|uniform)\b" % "|".join(CLOTH_COL), t)
    if m:
        cl = m.group(1)
    p["cloth"] = cl
    p["garment"] = m.group(2) if m else None
    p["smile"] = .6 if re.search(r"\b(smil\w*|grin\w*|happy|cheerful)\b", t) else 0.0
    p["beard"] = bool(re.search(r"\b(beard|bearded|moustache|mustache|stubble)\b", t)) and p["sex"] == "m"
    p["glasses"] = bool(re.search(r"\b(glasses|spectacles)\b", t))
    p["medium"] = media_of(t)
    return p


# ============================================================ stand-in layout (front head units -> px, any yaw)
def _interp(y, pts):
    ys, vs = zip(*pts)
    return np.interp(y, ys, vs)


class Head:
    """a projected head: front-view coordinates (X right, Y down from the crown, in head heights H) -> image px.
    Cross-sections are two half-ellipses (front depth, back depth) around the vertical axis through the ears, so a
    yaw of up to ~40 deg places features, contours and hair geometrically (the wave-17 head is the kit lane's job)."""

    def __init__(self, p, W, Hf, rng):
        self.p, self.rng = p, rng
        age, f = p["age"], p["sex"] == "f"
        child = age < 13
        self.child, self.old = child, age >= 60
        k = lambda a, b: a + (b - a) * rng.random()
        # half-width profile (H units). Adult head width/height ~0.66-0.70 (research17 head_neck: bizygomatic ~0.62-0.68 H)
        jaw = (.245 if f else .27) + (.025 if child else 0) + k(-.01, .01)
        cheek = (.335 if f else .345) + (.015 if child else 0) + k(-.008, .008)
        chin = (.085 if f else .10) + k(-.01, .01)
        self.hw_pts = [(0, 0), (.03, .17), (.10, .27), (.20, .325), (.32, cheek), (.47, cheek), (.56, cheek - .006),
                       (.66, cheek - .02 - (0 if not child else -.01)), (.76, (cheek + jaw) / 2 + (.02 if child else 0)),
                       (.86, jaw), (.93, jaw * .72 + chin * .28), (.975, chin + .03), (1.0, 0.0)]
        # feature canon (H from the crown). Adult eye line ~0.50 (Loomis; research17 face units); children lower 0.55-0.60
        self.eye_y = (.57 if child else .50) + k(-.012, .012)
        self.brow_y = self.eye_y - (.075 if child else .085) - (.006 if f else 0)
        self.nose_y = (.75 if child else .70) + k(-.012, .012) + (.015 if self.old else 0)
        self.mouth_y = self.nose_y + (.095 if child else .10) + k(-.008, .008)
        self.hair_y = (.24 if child else .19) + k(-.015, .015)
        self.eye_dx = .125 + k(-.006, .006) + (.008 if child else 0)
        self.eye_w = (.062 if child else .056) + k(-.004, .004)
        self.eye_h = (.024 if child else .018) * (1.0 if f else .9) * (.85 if self.old else 1)
        self.nose_w = (.05 if child else .062) * (1.0 if f else 1.12) + k(-.004, .004)
        self.mouth_w = (.075 if child else .092) * (1.0 if f else 1.05) + k(-.006, .006)
        self.lip = (.016 if f else .012) * (.7 if self.old else 1)
        # neck half-width ~0.75-0.8 of the face half-width (neck ~10-12 cm vs bizygomatic ~13-14 cm)
        self.neck_w = (.235 if f else .27) + (-.035 if child else 0) + k(-.01, .01)
        # frame: head height ~0.33-0.36 of the frame height for a head-and-shoulders bust (critic10 head-in-frame)
        self.W, self.Hf = W, Hf
        self.u = Hf * (.40 if not child else .40) * k(.97, 1.03)
        self.yaw = math.radians(p["yaw"])
        self.cx = W * .5 - math.sin(self.yaw) * W * .06
        lift = {"curly": .13, "bun": .16}.get(p["hair"], .07)
        self.top = Hf * .045 + lift * self.u

    def hw(self, Y):
        return _interp(Y, self.hw_pts)

    def dz(self, Y):
        """front depth of the section (ear axis -> face surface), H units"""
        Y = np.asarray(Y, np.float64)
        crown = .40 * np.sqrt(np.clip(1 - ((.42 - Y) / .44) ** 2, 0, 1))
        return np.where(Y < .42, crown, _interp(Y, [(.42, .40), (.85, .40), (1.0, .33)]))

    def db(self, Y):
        """back depth (ear axis -> back of the skull)"""
        Y = np.asarray(Y, np.float64)
        return .50 * np.sqrt(np.clip(1 - ((Y - .40) / .42) ** 2, 0, 1)) * np.where(Y > .40, _interp(Y, [(.40, 1), (.80, .55), (.82, .4)]), 1)

    def P(self, X, Y, prot=0.0, Z=None):
        """surface point (front half) at lateral X, height Y; prot = extra protrusion (nose, lips) -> px"""
        X, Y = np.asarray(X, np.float64), np.asarray(Y, np.float64)
        w = np.maximum(self.hw(Y), 1e-3)
        if Z is None:
            Z = self.dz(Y) * np.sqrt(np.clip(1 - (X / w) ** 2, 0, 1)) + prot
        x = self.cx + self.u * (X * math.cos(self.yaw) + Z * math.sin(self.yaw))
        y = self.top + self.u * Y
        return np.stack([x, y], -1) if np.ndim(x) else np.array([x, y])

    def PH(self, X, Y, prot=0.0):
        """a point on the hair shell: below the cheekbones hair hangs at the depth of the widest section, not on the
        jaw surface (so locks below the chin stay beside the face, not across it)"""
        Ye = min(float(Y), .55)
        w = max(float(self.hw(Ye)), abs(float(X)) + 1e-3)
        Z = float(self.dz(Ye)) * math.sqrt(max(0.0, 1 - (float(X) / w) ** 2)) + prot
        return self.P(X, Y, Z=Z)

    def facing(self, X, Y):
        """cos of the angle between the surface normal (approx) and the view: <0 = turned away"""
        w = max(float(self.hw(Y)), 1e-3)
        phi = math.asin(max(-1, min(1, X / w)))
        return math.cos(phi + self.yaw)

    def silhouette(self, Ys, grow=0.0, front=None, back=None, cx_off=0.0):
        """left/right image x of the head section outline (optionally grown by `grow` H for hair) per row Y"""
        phi = np.linspace(0, 2 * np.pi, 72, endpoint=False)
        L, R = [], []
        for Y in Ys:
            w = float(self.hw(Y)) + grow
            f = (float(self.dz(Y)) if front is None else front) + grow
            b = (float(self.db(Y)) if back is None else back) + grow
            z = np.where(np.cos(phi) >= 0, f, b) * np.cos(phi)
            x = w * np.sin(phi) * math.cos(self.yaw) + z * math.sin(self.yaw)
            L.append(self.cx + self.u * (x.min() + cx_off))
            R.append(self.cx + self.u * (x.max() + cx_off))
        return np.array(L), np.array(R)

    def outline(self, Y0=0.0, Y1=1.0, grow=0.0, n=40):
        Ys = np.linspace(Y0, Y1, n)
        L, R = self.silhouette(Ys, grow)
        y = self.top + self.u * Ys
        return np.vstack([np.stack([R, y], 1), np.stack([L, y], 1)[::-1]])


def layout_standin(p, W, Hf, rng):
    """stand-in landmark layout (px). The kit lane's layout.py replaces this; names mirror its proposal."""
    h = Head(p, W, Hf, rng)
    u = h.u
    L = {"head": h, "u": u, "W": W, "H": Hf}
    # face / head outline: full section silhouette (crown to chin)
    Ys = np.linspace(0, 1, 48)
    l, r = h.silhouette(Ys)
    y = h.top + u * Ys
    L["face"] = np.vstack([np.stack([r, y], 1), np.stack([l, y], 1)[::-1]])
    # jaw line (front surface) from ear to ear via the chin, for chin cast and the jaw edge
    jy = np.linspace(.62, 1.0, 12)
    L["jaw_r"] = np.array([h.P(float(h.hw(Y)) * .98, Y) for Y in jy])
    L["jaw_l"] = np.array([h.P(-float(h.hw(Y)) * .98, Y) for Y in jy])
    # neck: a cylinder behind the jaw (axis 0.08 H behind the ears' plane), leaning slightly forward
    nY = np.linspace(.62, 1.42, 16)
    nl, nr = [], []
    for Y in nY:
        wn = h.neck_w + max(0, Y - 1.24) * 1.1          # flares into the trapezius
        phi = np.linspace(0, 2 * np.pi, 48)
        z = -.06 + .19 * np.cos(phi)
        x = wn * np.sin(phi) * math.cos(h.yaw) + z * math.sin(h.yaw)
        nl.append(h.cx + u * x.min())
        nr.append(h.cx + u * x.max())
    ny = h.top + u * nY
    L["neck"] = np.vstack([np.stack([nr, ny], 1), np.stack([nl, ny], 1)[::-1]])
    # torso with its own yaw (P-R8)
    ty = math.radians(p["torso_yaw"])
    f = p["sex"] == "f"
    # shoulders ~2.6-3 face widths (biacromial+deltoids ~40-46 cm vs face ~14 cm); a bust crops them at the frame
    sh = (1.0 if f else 1.15) * (.8 if h.child else 1.0) * (.97 + .06 * rng.random())
    # trapezius slope ~20 deg from the neck to a rounded deltoid, then the arms hang (research17 head+neck+shoulders)
    rows = [(1.12, h.neck_w + .03), (1.19, .38 * sh), (1.27, .64 * sh), (1.35, .84 * sh), (1.44, .95 * sh), (1.58, 1.0 * sh),
            (1.80, .99 * sh), (3.2, .97 * sh)]
    tY = np.linspace(1.13, 3.2, 40)
    tl, tr = [], []
    cx_t = h.cx + u * (-.06 * math.sin(h.yaw))
    for Y in tY:
        wt = float(_interp(Y, rows))
        phi = np.linspace(0, 2 * np.pi, 48)
        z = .42 * wt * np.cos(phi)
        x = wt * np.sin(phi) * math.cos(ty) + z * math.sin(ty)
        tl.append(cx_t + u * x.min())
        tr.append(cx_t + u * x.max())
    tyy = h.top + u * tY
    L["torso"] = np.vstack([np.stack([tr, tyy], 1), np.stack([tl, tyy], 1)[::-1]])
    L["torso_cx"], L["torso_yaw"] = cx_t, ty

    def PT(X, Y, prot=0.0):   # torso surface point
        wt = max(float(_interp(Y, rows)), 1e-3)
        z = .42 * wt * math.sqrt(max(0, 1 - (X / wt) ** 2)) + prot
        return np.array([cx_t + u * (X * math.cos(ty) + z * math.sin(ty)), h.top + u * Y])
    L["PT"] = PT
    # features (surface-projected so 3/4 foreshortens the far side)
    eyes = []
    for side in (-1, 1):
        X = side * h.eye_dx
        c = h.P(X, h.eye_y, -.03)
        a = h.P(X - h.eye_w, h.eye_y, -.03)
        b = h.P(X + h.eye_w, h.eye_y, -.03)
        eyes.append(dict(side=side, c=c, inner=(a if side > 0 else b), outer=(b if side > 0 else a),
                         w=abs(b[0] - a[0]) / 2, h=h.eye_h * u, vis=h.facing(X, h.eye_y)))
    L["eyes"] = eyes
    L["nose"] = dict(root=h.P(0, h.eye_y - .01, .02), tip=h.P(0, h.nose_y - .035, .11), base=h.P(0, h.nose_y, .07),
                     wing_l=h.P(-h.nose_w, h.nose_y - .01, .03), wing_r=h.P(h.nose_w, h.nose_y - .01, .03))
    L["mouth"] = dict(c=h.P(0, h.mouth_y, .035), l=h.P(-h.mouth_w, h.mouth_y, .01), r=h.P(h.mouth_w, h.mouth_y, .01))
    L["chin"] = h.P(0, .985, .02)
    ears = []
    for side in (-1, 1):
        if math.cos(math.radians(90) * side * -1 + h.yaw) < -0.05 and False:
            continue
        w = float(h.hw(.52))
        c = h.P(side * w, .53, Z=-.04)
        vis = -side * math.sin(h.yaw) + .25   # ear on the side turning toward us is visible
        if vis > 0:
            ears.append(dict(side=side, c=c, w=u * .05 * min(1, vis * 2.0 + .1), h=u * (.15 if not h.old else .17)))
    L["ears"] = ears
    return L


# ============================================================ stand-in hair layout (six styles; research17 hair2 s10)
def _shell_discs(h, st, sex, lift_top, lift_side):
    """the cap as a region of the hair SHELL: every visible shell point above the hairline (which runs over the forehead,
    down the sideburn in front of the ear, round the ear and down to the nape), as discs (x, y, r) in px. Back-facing
    points are culled, so a turned head shows hair over the side and back of the skull (the 3/4 near side), not skin."""
    u = h.u
    th = np.radians(np.linspace(-180, 180, 121))

    def yh(t):
        a = abs(math.degrees(t))
        sn = abs(math.sin(t))
        front = h.hair_y + .07 * sn * sn + .16 * max(0, sn - .75) / .25
        if a <= 55:
            return front
        f55 = h.hair_y + .07 * .67 + .16 * .07 / .25
        if a <= 92:
            return f55 + (.56 - f55) * (a - 55) / 37
        if a <= 118:
            return .50 if st != "short" or sex == "f" else .47
        return .50 + .30 * (a - 118) / 62
    discs = []
    ct, st_ = math.cos(h.yaw), math.sin(h.yaw)
    for t in th:
        for Y in np.linspace(0, yh(t), 26):
            w = float(h.hw(Y))
            d = float(h.dz(Y)) if math.cos(t) >= 0 else float(h.db(Y))
            g = float(np.interp(Y, [0, .25, .55], [lift_top, (lift_top + lift_side) / 2, lift_side]))
            X, Z = (w + g) * math.sin(t), (d + g) * math.cos(t)
            nz = -math.sin(t) / max(w, .05) * st_ + math.cos(t) / max(d, .05) * ct
            if nz < -0.02:
                continue
            q = h.P(X, Y, Z=Z)
            discs.append((float(q[0]), float(q[1]), u * .028))
    return discs


def hair_standin(p, L, rng):
    """hair as data: masses (polygons px), clumps (root, tip, width, kind), part point. Recipes follow
    research17/units/hair2.md s10 (lift, length, clumps) with seed jitter; drawn per style by the painter."""
    h, u = L["head"], L["u"]
    st = p["hair"]
    k = lambda a, b: a + (b - a) * rng.random()
    H = {"style": st, "masses": {}, "clumps": [], "part": None, "wisps": True}
    if st == "bald":
        H["masses"]["cap"] = None
        H["wisps"] = False
        return H
    part_x = {"short": .07, "long": .06, "bob": .07, "curly": .03}.get(st, 0.0) * (1 if rng.random() < .5 else -1)
    H["part"] = h.P(part_x, .02, .06)
    H["part_x"] = part_x
    lift_top, lift_side = {"short": (.08, .02), "long": (.05, .03), "bob": (.06, .035), "ponytail": (.035, .015),
                           "curly": (.13, .10), "bun": (.035, .015)}[st]
    if p["sex"] == "m" and st == "short":
        lift_top = k(.05, .09)
    # cap: the head outline (crown -> ear row) pushed out along its normal by the lift (top lift_top -> side lift_side)
    Ys = np.linspace(0, .55, 40)
    l, r = h.silhouette(Ys)
    yy = h.top + u * Ys
    ring = np.vstack([np.stack([r, yy], 1)[::-1], np.stack([l, yy], 1)[1:]])     # right ear row -> crown -> left ear row
    tng = np.gradient(ring, axis=0)
    tng /= np.linalg.norm(tng, axis=1, keepdims=True) + 1e-9
    nrm = np.stack([tng[:, 1], -tng[:, 0]], 1)                                    # outward for this winding
    if nrm[len(nrm) // 2, 1] > 0:
        nrm = -nrm
    Yr = np.concatenate([Ys[::-1], Ys[1:]])
    lift = np.interp(Yr, [0, .25, .55], [lift_top, (lift_top + lift_side) / 2, lift_side]) * u
    capo = ring + nrm * lift[:, None]
    H["cap_rows"] = (Ys, l, r, yy)
    # hairline on the face (front surface): forehead centre hair_y, down to the temples and the sideburn
    hl = []
    for X in np.linspace(-1, 1, 13):
        w = float(h.hw(h.hair_y + .12 * X * X))
        Y = h.hair_y + .07 * X * X + .16 * max(0, abs(X) - .75) / .25
        hl.append(h.P(X * w * .96, Y, .01))
    H["hairline"] = np.array(hl)
    # the cap polygon (outer silhouette, crown -> ears) + the hairline as its lower edge in front
    keep = Yr < .45
    H["masses"]["cap"] = np.vstack([H["hairline"][::-1][:1], capo[keep], H["hairline"][:1], H["hairline"][1:-1]])
    # the cap as a region of the hair SHELL: every visible shell point above the hairline (which runs over the forehead,
    # down the sideburn in front of the ear, round the ear and down to the nape), splatted as discs. Back-facing points
    # are culled, so a turned head shows hair over the side and back of the skull (the 3/4 near side), not skin.
    discs = _shell_discs(h, st, p["sex"], lift_top, lift_side)
    H["cap_discs"] = discs
    # back hair (behind face, neck and shoulders) for long styles
    end = {"long": k(1.55, 1.95), "bob": k(.98, 1.12), "curly": k(.95, 1.25), "short": .62, "ponytail": .6, "bun": .6}[st]
    H["end"] = end
    if st in ("long", "bob", "curly"):
        bY = np.linspace(.3, end, 22)
        out = {"long": .06, "bob": .10, "curly": .16}[st]
        wid = []
        for Y in bY:
            l, r = h.silhouette([min(Y, .55)], lift_side + out * min(1, Y / .9))
            if Y > .9 and st == "long":       # rests on the shoulders: widens
                spread = (Y - .9) * .25 * u
                l, r = l - spread, r + spread
            if st == "bob" and Y > end - .2:  # bell: tips curve in under the jaw
                q = (Y - (end - .2)) / .2
                l, r = l + q * q * .06 * u, r - q * q * .06 * u
            wid.append((l[0], r[0]))
        wid = np.array(wid)
        by = h.top + u * bY
        # bottom = lock tips, uneven (hair2 H2-5): V notches across the bottom
        ntip = {"long": 7, "bob": 6, "curly": 8}[st]
        xs = np.linspace(wid[-1, 1], wid[-1, 0], ntip * 2 + 1)
        tips = []
        for i, x in enumerate(xs):
            dy = (k(.0, .10) if i % 2 == 0 else -k(.05, .14)) * u * (.5 if st == "bob" else 1)
            tips.append((x, by[-1] + dy))
        H["masses"]["back"] = np.vstack([np.stack([wid[:, 1], by], 1), np.array(tips), np.stack([wid[:, 0], by], 1)[::-1]])
    if st == "ponytail":
        sgn = -1 if math.sin(h.yaw) > 0.05 else (1 if math.sin(h.yaw) < -0.05 else (1 if rng.random() < .5 else -1))
        tie = h.P(sgn * .05, .32, Z=-.46)
        tl = [tie + np.array([sgn * u * .02, 0])]
        L_t = k(.75, 1.05)
        for i, t in enumerate(np.linspace(0, 1, 7)[1:]):
            tl.append(tie + np.array([sgn * u * (.12 * math.sin(t * 2.2) + .06 * t), u * L_t * t]))
        H["tail"] = (np.array(tl), u * k(.17, .22))
    if st == "bun":
        H["bun"] = (h.P(k(-.04, .04), -.08, Z=-.18), u * k(.12, .15))
    if st == "curly":
        H["curl_balls"] = []
        Ys2 = np.linspace(-.05, end, 14)
        for Y in Ys2:
            l, r = h.silhouette([min(max(Y, 0), .6)], lift_top * (.8 if Y < .3 else .9))
            for x in (l[0], r[0]):
                H["curl_balls"].append((x + k(-.03, .03) * u, h.top + u * Y + k(-.03, .03) * u, u * k(.07, .12)))
        for X in np.linspace(-.3, .3, 6):
            H["curl_balls"].append((h.P(X, 0)[0] + k(-.03, .03) * u, h.top - u * (lift_top * .9) + k(-.02, .04) * u, u * k(.07, .11)))
    # clumps: bangs and side locks (root -> tip in front coords, projected), 4-6 bang clumps with uneven tips
    bangs = st in ("bob", "long") and rng.random() < .5 or (st == "short" and p["sex"] == "f" and rng.random() < .5)
    if re.search(r"\b(bangs|fringe)\b", p.get("text", "")):
        bangs = st != "bald"
    if p["sex"] == "m" and st == "short":
        bangs = False
    H["bangs"] = bangs
    clumps = []
    if bangs:
        n = int(rng.integers(4, 7))
        y_tip = h.brow_y + k(-.02, .03)
        xs = np.linspace(-.27, .27, n) + rng.normal(0, .015, n)
        for i, X in enumerate(xs):
            tip_y = y_tip + k(-.05, .03) - .04 * (abs(X) / .27) ** 2
            root = (part_x + (X - part_x) * .3, .05)
            clumps.append(dict(kind="bang", root=root, mid=(X * .9, (h.hair_y + tip_y) / 2), tip=(X + k(-.03, .03), tip_y),
                               w=k(.07, .11), val=["mid", "lit", "mid", "dk"][i % 4] if rng.random() < .8 else "mid"))
    else:
        # swept front locks from the parting: 2-3 clumps that cross the hairline and frame the forehead
        for i in range(int(rng.integers(2, 4))):
            sgn = 1 if (i % 2 == 0) == (part_x >= 0) else -1
            X0 = part_x + sgn * k(.02, .08)
            clumps.append(dict(kind="sweep", root=(X0, .04), mid=(X0 + sgn * k(.10, .16), h.hair_y - .04),
                               tip=(sgn * k(.24, .30), h.hair_y + k(-.01, .03)), w=k(.08, .12), val="lit" if i == 0 else "mid"))
    if st in ("long", "bob", "curly"):
        # side locks overlap the face edge on both sides (P-R6), longer on the far side in 3/4
        for side in (-1, 1):
            for j in range(int(rng.integers(1, 3))):
                X = side * (float(h.hw(.5)) - k(.0, .05))
                clumps.append(dict(kind="side", root=(side * .27, h.hair_y + .02), mid=(X - side * k(.0, .03), .55),
                                   tip=(X + side * k(.0, .06), min(end, k(.95, 1.25)) if st != "bob" else end - k(.0, .06)),
                                   w=k(.06, .10), val="dk" if side == p["light"] * -1 else "mid"))
    H["clumps"] = clumps
    # front masses over the face (P-R6): a fringe mass behind the bang clumps; side masses that overlap the face edge
    if bangs:
        tipy = min(c["tip"][1] for c in clumps)
        fr = [h.P(X, h.hair_y + .03 * X * X / .09 - .02, .04) for X in np.linspace(-.30, .30, 9)]
        fr += [h.P(X, tipy - .015 + .02 * (abs(X) / .3) ** 2, .04) for X in np.linspace(.29, -.29, 9)]
        H["masses"]["fringe"] = np.array(fr)
    if st in ("long", "bob", "curly"):
        sides = []
        for side in (-1, 1):
            near = -side * math.sin(h.yaw)                 # >0: this side turns toward us (shows more cheek)
            ov = k(.03, .07) - .03 * max(0, near)
            Yb = min(end, 1.25) if st != "bob" else end - .02
            inner = []
            for Y in np.linspace(h.hair_y + .08, Yb, 10):
                w = float(h.hw(min(Y, .86)))
                if st == "bob" and Y > .85:
                    w = float(h.hw(.86)) + (Y - .85) * .1
                inner.append(h.P(side * (w - ov * min(1, (Y - h.hair_y) / .25)), Y, .02))
            l, r = h.silhouette(np.linspace(h.hair_y, min(Yb, .6), 6), lift_side + .02)
            outer_x = r if side > 0 else l
            outer = [np.array([x, h.top + u * Y]) for x, Y in zip(outer_x, np.linspace(h.hair_y, min(Yb, .6), 6))]
            last = outer[-1]
            outer += [np.array([last[0] + side * u * .02, h.top + u * Yb])]
            sides.append(np.vstack([inner, outer[::-1]]))
        H["masses"]["sides"] = sides
    return H


# ============================================================ value plan + palette (P-R1, P-R9, research16 rules 1, 5, 11)
BANDS = {"B4": (.88, .94), "B3": (.70, .82), "B2": (.52, .64), "B1": (.34, .46), "B0": (.14, .26)}


def palette(p, rng, base=None):
    """the value plan in OKLab L: bands B0..B4; base = the kit's material colours (skin, hair, cloth) when given"""
    k = lambda a, b: a + (b - a) * rng.random()
    Ls, Cs, hs = lch_of(hexc(MST[p["skin"]]) if base is None else base["skin"])
    Cs = max(Cs, .035)
    hs = min(max(hs, 50), 66) + k(-3, 3)
    # P-R1: the face's lit plane sits one band below the lightest light (B3 top <= .80); dark skin keeps its value
    lit = min(Ls * k(.97, 1.02), .79) if Ls > .45 else Ls + .05
    sh_d = max(.10, .26 * lit + .04)
    C = {}
    C["skin_lit"] = lch(lit, Cs * 1.05, hs)
    C["skin_hi"] = lch(min(lit + .035, .82), Cs * .95, hs + 4)
    C["skin_half"] = lch(lit - sh_d * .45, Cs * .95, hs - 3)          # the turning halftone, slightly cooler (less red)
    # P-R9: skin shadows olive/brown, never pink: hue rotated toward yellow-green, chroma held down
    C["skin_sh"] = lch(lit - sh_d, Cs * .88, hs + 9)
    C["skin_deep"] = lch(lit - sh_d * 1.2, Cs * .85, hs + 5)          # the face's darkest is NOT the picture's darkest (P-R1)
    C["skin_refl"] = lch(lit - sh_d * .75, Cs * 1.05, hs + 2)
    C["skin_warm"] = lch(lit - .06, Cs * 1.45, hs - 22)                # ears, nose tip, cheeks: the red zone, small
    C["lip_up"] = lch(lit - sh_d * 1.15, Cs * 1.25, hs - 30)
    C["lip_lo"] = lch(lit - sh_d * .45, Cs * 1.45, hs - 28)
    C["socket"] = lch(lit - sh_d * .85, Cs * .8, hs + 6)
    C["eye"] = lch(max(.14, min(.24, lit - .45)), .02, 60)
    C["sclera"] = mixc(C["skin_half"], lch(min(lit, .80), .01, 90), .45)   # never white (P-R3)
    if base is not None:
        hc = lch_of(base["hair"])
        redw = re.search(r"\b(red|auburn|ginger|copper|redhead)\b", p.get("text", ""))
        hc = (min(.86, hc[0] * .92), min(hc[1], .12 if redw else .065), hc[2])
        if hc[1] < .02:                      # grey / white hair: a warm neutral, never a cold blue next to skin
            hc = (hc[0], .012, 85)
        if not p.get("hair_col") or p["hair_col"] not in HAIR_COL:
            p["hair_col"] = "blonde" if hc[0] > .62 and hc[1] > .04 else ("grey" if hc[0] > .55 else "brown")
    else:
        hc = HAIR_COL[p["hair_col"]]
    hL = hc[0] + k(-.03, .03)
    C["hair_mid"] = lch(hL, hc[1], hc[2])
    C["hair_dk"] = lch(max(.09, min(hL * .5, lit - sh_d * 1.6 - .06)), hc[1] * .8, hc[2] - 5)   # the picture's darkest dark
    C["hair_lit"] = lch(min(.90, hL + .065), hc[1] * 1.0, hc[2] + 4)
    C["hair_hi"] = lch(min(.93, hL + .13 + (.06 if hL > .6 else 0)), hc[1] * .7, hc[2] + 10)
    # ground: counterchange with the hair (dark hair -> light ground; light hair -> darker ground)
    fam = rng.choice(["warm", "olive", "cool", "green", "slate", "umber"], p=[.18, .2, .18, .16, .18, .1])
    gh = {"warm": 80, "olive": 105, "cool": 230, "umber": 65, "green": 140, "slate": 245}[fam]
    gC = {"warm": .03, "olive": .04, "cool": .03, "umber": .035, "green": .035, "slate": .04}[fam]
    if hL < .5:
        gL = k(.66, .76)
    else:
        gL = k(.34, .46)
    gL = float(np.clip(gL, lit - .30, lit - .02))   # the face reads lighter than (or level with) its ground (critic10 face_ground_dL)
    if p.get("medium") == "watercolor":          # watercolour keys high: the ground is a pale wash, paper shows (rule 10)
        gL = k(.80, .88) if hL < .6 else k(.62, .72)
    C["ground"] = lch(gL, gC, gh)
    C["ground_lo"] = lch(gL - .12, gC * 1.1, gh - 8)
    C["ground_hi"] = lch(min(.93, max(gL + .12, lit + .10)), gC * .8, gh + 8)    # the reserved lightest light (B4, P-R1)
    # clothes: prompt colour (muted for the big mass) or a seeded dark/light from the gamut (research16 rule 5)
    if base is not None and p.get("cloth") and "cloth" in base:
        cL, cC, cH = lch_of(base["cloth"])
        C["cloth"] = lch(min(cL, .86), min(cC, .09), cH)
        C["accent"] = lch(min(.62, cL + .05), min(.15, cC * 1.3), cH)
    elif p.get("cloth"):
        cL, cC, cH = CLOTH_COL[p["cloth"]]
        C["cloth"] = lch(cL, min(cC, .09), cH)
        C["accent"] = lch(min(.62, cL + .05), min(.15, cC * 1.3), cH)
    else:
        if (gL < .5 and rng.random() < .3) or rng.random() < .1:
            C["cloth"] = lch(k(.82, .88), .015, gh + 10)        # light shirt / blouse (gives the B4 edge on a dark ground)
        else:
            hue, ch = [(255, .06), (150, .045), (20, .06), (230, .03), (60, .03), (300, .04), (0, .004)][int(rng.integers(0, 7))]
            C["cloth"] = lch(k(.24, .38), ch * k(.8, 1.2), hue)
        C["accent"] = lch(.52, .14, float(rng.choice([28, 40, 250, 150])))
    cL = lch_of(C["cloth"])[0]
    C["cloth_sh"] = shift(C["cloth"], dL=-.14 - .08 * (cL > .7), kC=.9, dh=-6)
    C["cloth_lt"] = shift(C["cloth"], dL=.07, kC=.9, dh=6)
    if cL > .78:
        C["cloth_lt"] = lch(min(.95, max(cL + .06, lch_of(C["ground_hi"])[0])), .01, 90)
    C["light_L"] = lit
    # skin specular: deep skin shows bright, cool-ish highlights on the forehead, nose ridge, cheekbone (painted refs)
    C["skin_spec"] = lch(min(.86, lit + (.30 if lit < .55 else .08)), Cs * .5, hs + 15)
    return C


# ============================================================ the painter
def _dirfield(img, sigma, angle_bias=None):
    """isophote direction of the canvas value (structure tensor smallest eigenvector): marks run along the forms and
    the edges they carry (P-R10, research16 idea 4)"""
    Lm = ndimage.gaussian_filter(lum(img), 1.5)
    gy, gx = np.gradient(Lm)
    Jxx = ndimage.gaussian_filter(gx * gx, sigma)
    Jxy = ndimage.gaussian_filter(gx * gy, sigma)
    Jyy = ndimage.gaussian_filter(gy * gy, sigma)
    ang = .5 * np.arctan2(2 * Jxy, Jxx - Jyy) + np.pi / 2   # along the isophote
    coh = np.sqrt((Jxx - Jyy) ** 2 + 4 * Jxy ** 2) / (Jxx + Jyy + 1e-6)
    return ang.astype(np.float32), coh.astype(np.float32)


def marks(cv, region, ang, n, length, width, rng, alpha=.6, jitL=.025, soft=.6, ang_fallback=None, coh=None, pickup=None,
          height=None):
    """n brush marks inside region: blunt start, full body, tapering tail; colour picked from the canvas under the mark
    start (so marks carry the value plan and drag a little colour across the edges they cross), +- a small value jitter"""
    ys, xs = np.nonzero(region > .5)
    if not len(xs) or n <= 0:
        return
    W, H = cv.W, cv.H
    i = rng.integers(0, len(xs), n)
    x, y = xs[i].astype(np.float32) + rng.random(n), ys[i].astype(np.float32) + rng.random(n)
    a = ang[ys[i], xs[i]].copy()
    if ang_fallback is not None and coh is not None:
        weak = coh[ys[i], xs[i]] < .25
        a[weak] = ang_fallback[ys[i], xs[i]][weak] if np.ndim(ang_fallback) else ang_fallback
    a += rng.normal(0, .18, n)
    Lr = length * (.55 + .9 * rng.random(n))
    wr = width * (.6 + .8 * rng.random(n)) / 2
    src = pickup if pickup is not None else ndimage.gaussian_filter(cv.img, (1.2, 1.2, 0))
    col = src[ys[i], xs[i]]
    lab = to_lab(col)
    lab[:, 0] += rng.normal(0, jitL, n)
    lab[:, 1:] *= (1 + rng.normal(0, .08, (n, 1)))
    lab[:, 1:] += rng.normal(0, .006, (n, 2))          # broken colour: a little hue wander per mark (no flat digital fill)
    col = np.clip(from_lab(lab), 0, 1)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    hl = Image.new("L", (W, H), 0) if height is not None else None
    dh = ImageDraw.Draw(hl) if hl is not None else None
    ca, sa = np.cos(a), np.sin(a)
    for j in range(n):
        dx, dy = ca[j] * Lr[j] / 2, sa[j] * Lr[j] / 2
        nx, ny = -sa[j] * wr[j], ca[j] * wr[j]
        X, Y = x[j], y[j]
        poly = [(X - dx + nx * .7, Y - dy + ny * .7), (X - dx * .3 + nx, Y - dy * .3 + ny), (X + dx * .5 + nx * .8, Y + dy * .5 + ny * .8),
                (X + dx, Y + dy), (X + dx * .5 - nx * .8, Y + dy * .5 - ny * .8), (X - dx * .3 - nx, Y - dy * .3 - ny), (X - dx - nx * .7, Y - dy - ny * .7)]
        c = col[j]
        d.polygon(poly, fill=(int(c[0] * 255), int(c[1] * 255), int(c[2] * 255), int(255 * alpha)))
        if dh is not None:
            dh.polygon(poly, fill=int(60 + 120 * rng.random()))
    A = np.asarray(lay, np.float32) / 255
    if soft:   # blur premultiplied colour and coverage separately (no dark fringe from the transparent black)
        pm = ndimage.gaussian_filter(A[..., :3] * A[..., 3:4], (soft, soft, 0))
        cov = ndimage.gaussian_filter(A[..., 3], soft)[..., None]
        A = np.concatenate([pm / np.maximum(cov, 1e-4), cov], -1)
    al = A[..., 3:4] * np.clip(region, 0, 1)[..., None]
    cv.img[:] = cv.img * (1 - al) + np.clip(A[..., :3], 0, 1) * al
    if hl is not None:
        hh = np.asarray(hl.filter(ImageFilter.GaussianBlur(.8)), np.float32) / 255 * np.clip(region, 0, 1)
        height[:] = np.maximum(height * .7, hh)


def draw(p, W=512, H=640, seed=None, layout=None, hair=None, medium=None, trace=None, base=None):
    """paint one head-and-shoulders portrait -> HxWx3 uint8. p = params (params_from_prompt or the kit's params)."""
    seed = p.get("seed", 0) if seed is None else seed
    rng = np.random.default_rng(seed * 104729 + 3)
    medium = medium or p.get("medium") or "oil"
    W, H = int(min(W, 1024)), int(min(H, 1024))
    Lo = layout or layout_standin(p, W, H, rng)
    Hl = hair or hair_standin(p, Lo, rng)
    C = palette(p, rng, base)
    hd, u = Lo["head"], Lo["u"]
    s = p["light"]                      # -1 light from the viewer's left, +1 from the right; shadow side = -s
    sc = u / 230.0                      # edge widths in the docs are at a ~230 px head
    k = lambda a, b: a + (b - a) * rng.random()
    cv = Canvas(W, H, C["ground"])
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)

    # ---- 2 toned ground: lighter behind the head's shadow side (counterchange), darker low and at the lit edge
    t = np.clip(.5 + s * -(xx - W / 2) / W * 1.2, 0, 1)    # 1 toward the shadow side
    g = mixc(C["ground_lo"], C["ground"], np.clip(.35 + .65 * t, 0, 1)[..., None])
    cv.img[:] = g
    put(cv, ell_mask(cv, W / 2 - s * W * .30, H * .22, W * .30, H * .26, soft=50 * sc), C["ground_hi"], k(.75, .95))
    put(cv, ell_mask(cv, W / 2 + s * W * .45, H * .9, W * .5, H * .35, soft=80 * sc), C["ground_lo"], .6)
    gmask = np.ones((H, W), np.float32)
    if on("pp_marks"):
        ang = np.full((H, W), math.radians(90 + s * k(8, 25)), np.float32)
        marks(cv, gmask, ang, int(500 * (W * H) / (512 * 640)), 70 * sc, 16 * sc, rng, alpha=.2, jitL=.03, soft=2.5 * sc)

    # ---- 3 big masses in z order
    m_back = poly_mask(cv, Hl["masses"]["back"], 1.5 * sc) if "back" in Hl["masses"] else None
    for bp in Hl.get("behind", []):
        mb = poly_mask(cv, bp, 1.5 * sc)
        m_back = mb if m_back is None else np.maximum(m_back, mb)
    if Hl.get("bun_poly") is not None and not Hl.get("bun_front"):
        mb = poly_mask(cv, Hl["bun_poly"], 1.2 * sc)
        m_back = mb if m_back is None else np.maximum(m_back, mb)
        Hl["m_bun_back"] = mb
    if m_back is not None:
        put(cv, m_back, C["hair_dk"])
        put(cv, m_back * np.clip(.5 + s * (xx - hd.cx) / (u * .6), 0, 1), C["hair_mid"], .7)
    if "tail" in Hl:
        pts, wt = Hl["tail"]
        _hair_ribbon(cv, pts, wt, C["hair_mid"], rng, sc)
    m_neck = poly_mask(cv, Lo["neck"], 1.0 * sc)
    put(cv, m_neck, C["skin_half"])
    m_torso = poly_mask(cv, Lo["torso"], 1.0 * sc)
    _neckline(cv, Lo, p, C, rng, sc, m_torso)
    m_neck = np.maximum(m_neck * (1 - Lo["m_garment"]), Lo["m_open"])
    Lo["m_neck"], Lo["m_torso"] = m_neck, m_torso
    _cloth_light(cv, Lo, C, s, sc, rng)
    _lightest_light(cv, Lo, C, s, sc, rng)
    ears_over = p["hair"] in ("short", "ponytail", "bun", "bald")       # the ear sits in front of short / tied-back hair
    for e in Lo["ears"] if not ears_over else []:
        _ear(cv, e, C, s, sc)
    m_face = poly_mask(cv, Lo["face"], .8 * sc)
    put(cv, m_face, C["skin_lit"])
    # the neck: shadow everywhere except a lit wedge on the light side (A2d / P-R7)
    neck_sh = m_neck * (1 - m_face) * np.clip(.55 + .45 * np.clip(-s * (xx - hd.cx) / (u * .25), -1, 1), 0, 1)
    put(cv, neck_sh, C["skin_sh"], .85)

    if on("pp_planes"):
        _planes(cv, Lo, p, C, s, sc, m_face, rng)
    if on("pp_chincast"):
        _chin_cast(cv, Lo, C, s, sc, m_face, m_neck)
    if on("pp_features"):
        if getattr(Lo.get("kit"), "fx", None) is not None:      # wave 20 faces lane hook (fx_face, default OFF)
            from .face_draw import paint_features
            paint_features(cv, Lo, p, C, s, sc, m_face, rng, _features)
        else:
            _features(cv, Lo, p, C, s, sc, m_face, rng)
    _hair(cv, Lo, Hl, p, C, s, sc, m_face, rng)
    for e in Lo["ears"] if ears_over else []:
        me = _ear(cv, e, C, s, sc)
        if me is not None and "m_hair" in Lo:
            Lo["m_hair"] = Lo["m_hair"] * (1 - me)       # later hair marks / wisps leave the ear alone
    if p.get("beard"):
        _beard(cv, Lo, C, s, sc, m_face, rng)
    height = np.zeros((H, W), np.float32)
    if on("pp_edges"):
        _edges(cv, Lo, Hl, p, C, s, sc, m_face, m_torso, rng)
    if on("pp_marks"):
        _form_marks(cv, Lo, Hl, p, C, s, sc, m_face, m_neck, m_torso, rng, medium, height)
    _accents(cv, Lo, p, C, s, sc, rng)
    if on("pp_medium"):
        _medium(cv, medium, rng, sc, height, m_face)
    if on("pp_valueplan"):
        _reserve_lightest(cv, m_face)
    out = (np.clip(cv.img, 0, 1) * 255 + .5).astype(np.uint8)
    if trace is not None:
        trace.append("style_paint: %s %s age %d %s skin %d hair %s/%s yaw %.0f light %+d" % (
            medium, p["sex"], p["age"], "smile" if p.get("smile") else "neutral", p["skin"], p["hair"], p["hair_col"], p["yaw"], s))
    return out


def _reserve_lightest(cv, m_face):
    """P-R1 enforced: the face sits one band below the lightest light. If the face's lights reach the picture's top
    values, compress them (soft knee) under the lightest light outside the face, so the face holds < 5% of the top 3%"""
    lab = to_lab(cv.img)
    L = lab[..., 0]
    inside = m_face > .5
    if inside.sum() < 50 or (~inside).sum() < 50:
        return
    top_out = float(np.quantile(L[~inside], .985))
    cap = top_out - .035
    knee = cap - .06
    hi = inside & (L > knee)
    if not hi.any():
        return
    x = L[hi] - knee
    L[hi] = knee + (cap - knee) * (1 - np.exp(-x / max(cap - knee, 1e-3)))
    lab[..., 0] = L
    cv.img[:] = np.where(inside[..., None], from_lab(lab), cv.img)


def _neckline(cv, Lo, p, C, rng, sc, m_torso):
    """a garment opening (crew / V / scoop / collar) on the torso, with the lit collar edge = one of the hard edges"""
    if "chest" in Lo:     # the kit layout decided the neckline: chest skin inside it, garment outside
        m_open = poly_mask(cv, Lo["chest"], .8 * sc) * m_torso
        m_gar = m_torso * (1 - m_open)
        put(cv, m_gar, C["cloth"])
        put(cv, m_open, C["skin_half"])
        put(cv, m_open, C["skin_sh"], .4)
        Lo["m_garment"], Lo["m_open"] = m_gar, m_open
        return
    PT = Lo["PT"]
    kind = rng.choice(["crew", "v", "scoop", "collar"]) if p["sex"] == "f" else rng.choice(["crew", "collar", "v"])
    depth = {"crew": 1.30, "v": 1.56, "scoop": 1.44, "collar": 1.34}[kind]
    hw = {"crew": .30, "v": .28, "scoop": .40, "collar": .27}[kind]
    top = 1.05
    pts = [PT(-hw * math.cos(a), 1.17 + (depth - 1.17) * math.sin(a)) for a in np.linspace(0, np.pi, 13)] + [PT(hw, top), PT(-hw, top)]
    if kind == "v":
        pts = [PT(-hw, 1.17), PT(-hw * .35, (1.17 + depth) / 2), PT(0, depth), PT(hw * .35, (1.17 + depth) / 2), PT(hw, 1.17),
               PT(hw, top), PT(-hw, top)]
    m_open = poly_mask(cv, pts, .8 * sc, smooth=False) * m_torso
    m_gar = m_torso * (1 - m_open)
    put(cv, m_gar, C["cloth"])
    put(cv, m_open, C["skin_half"])
    put(cv, m_open, C["skin_sh"], .4)                      # the chest under the head is a step darker than the face
    Lo["m_garment"], Lo["m_open"] = m_gar, m_open
    if kind == "collar":
        for side in (-1, 1):
            col = [PT(side * hw * 1.05, 1.18), PT(side * hw * .2, depth + .02), PT(side * hw * .9, depth + .16), PT(side * hw * 1.6, 1.28)]
            put(cv, poly_mask(cv, col, .6 * sc), C["cloth_lt"])
    Lo["neckline"] = (kind, pts)


def _cloth_light(cv, Lo, C, s, sc, rng):
    """the garment as two value families: the shadow side + the cast of the head and hair across the chest; the lit
    shoulder plane on the light side keeps the strongest cloth edge (P-R5); a light garment loses its far edge"""
    hd, u = Lo["head"], Lo["u"]
    mg = Lo["m_garment"]
    H, W = cv.H, cv.W
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    cx = Lo["torso_cx"]
    sideL = np.clip(.5 - s * (xx - cx) / (u * .9), 0, 1)        # 1 on the shadow side
    put(cv, mg * sideL ** 1.5, C["cloth_sh"], .75)
    put(cv, ell_mask(cv, cx - s * u * .15, hd.top + u * 1.3, u * .55, u * .22, 14 * sc) * mg, C["cloth_sh"], .6)   # head/hair cast
    put(cv, ell_mask(cv, cx + s * u * .75, hd.top + u * 1.45, u * .35, u * .14, 12 * sc) * mg, C["cloth_lt"], .55)  # lit shoulder top
    put(cv, mg * np.clip((yy - (hd.top + u * 2.0)) / (u * .8), 0, 1), C["cloth_sh"], .35)                          # falls off below


def _lightest_light(cv, Lo, C, s, sc, rng):
    """P-R1: the lightest light lives in the figure but not in the face: a light collar / undershirt edge along the
    neckline (strongest on the lit side) - the Sargent shawl's job, made general; it is also one of the hard edges (P-R5)"""
    hd, u = Lo["head"], Lo["u"]
    mo, mg = Lo["m_open"], Lo["m_garment"]
    if mo.max() <= 0:
        return
    ring = np.clip(ndimage.gaussian_filter((mo > .5).astype(np.float32), .035 * u) - mo * 1.0, 0, 1) * mg
    ring = np.clip(ring * 3, 0, 1)
    H, W = cv.H, cv.W
    xx = np.arange(W, dtype=np.float32)[None, :]
    lit = np.clip(.35 + .65 * np.clip(.5 + s * (xx - Lo["torso_cx"]) / (u * .5), 0, 1), 0, 1)
    white = lch(min(.95, max(.88, lch_of(C["ground_hi"])[0])), .012, 90)
    cL = lch_of(C["cloth"])[0]
    put(cv, ring * lit, white, .95 if cL < .7 else .7)


def _ear(cv, e, C, s, sc):
    cx, cy = e["c"]
    w, h = e["w"], e["h"]
    if "outline" in e:
        m = poly_mask(cv, e["outline"], 1.0 * sc)
        put(cv, m, C["skin_warm"] if e["side"] == s else C["skin_sh"])
        put(cv, ell_mask(cv, cx, cy, w * .4, h * .25, 1.5 * sc) * m, C["skin_deep"], .7)
        return m
    pts = [(cx, cy - h * .5), (cx + e["side"] * w, cy - h * .35), (cx + e["side"] * w * 1.05, cy), (cx + e["side"] * w * .6, cy + h * .45),
           (cx, cy + h * .5), (cx - e["side"] * w * .2, cy)]
    m = poly_mask(cv, pts, 1.0 * sc)
    put(cv, m, C["skin_warm"] if e["side"] == s else C["skin_sh"])
    put(cv, ell_mask(cv, cx + e["side"] * w * .4, cy, w * .35, h * .25, 1.5 * sc), C["skin_deep"], .7)


def _planes(cv, Lo, p, C, s, sc, m_face, rng):
    """P-R2: one shadow shape + one lit-plane shape, split by a designed boundary along the side of the nose, under the
    cheekbone, round the mouth and under the chin; lower face lit on the light side down to the chin (P-R7)"""
    hd, u = Lo["head"], Lo["u"]
    sd = -s                                       # shadow side in front coordinates (x sign)
    k = lambda a, b: a + (b - a) * rng.random()
    P = hd.P
    ey, ny, my = hd.eye_y, hd.nose_y, hd.mouth_y
    # how far the light wraps: 3/4 light (light from the side the face turns to = broad shadow) vs short light
    turn = math.sin(hd.yaw) * s                   # >0: face turns toward the light (short light, narrower shadow)
    off = k(-.01, .02) - .03 * turn
    pattern = rng.choice(["loop", "loop", "rembrandt", "split"])
    o2 = .03 if pattern == "loop" else (-.01 if pattern == "split" else 0)
    bd = [(.22 + o2, .16), (.20 + o2, .27), (.09 + off, ey - .085), (.055 + off, ey - .02), (.045 + off * .5, ey + .06),
          (.05, ny - .05), (.075 + o2, ny - .005), (.08 + o2 * 2, ny + .03), (hd.mouth_w + .03 + o2, my - .02),
          (hd.mouth_w + .02 + o2, my + .04), (.08 + o2, .92), (-.01, .99)]
    Lo["light_pattern"] = pattern
    far = [(.5, 1.06), (.5, .6), (.5, .10)]
    pts = [P(sd * x, y, .02) for x, y in bd] + [hd.P(sd * x, y, Z=.0 + .3) for x, y in far]
    pts[-3] = np.array([hd.cx + sd * u * .9, hd.top + u * 1.06])
    pts[-2] = np.array([hd.cx + sd * u * .9, hd.top + u * .6])
    pts[-1] = np.array([hd.cx + sd * u * .9, hd.top + u * .10])
    # edge of the shadow shape: firm along the nose (a plane break), soft on the round cheek and jaw (P-R5, research16 rule 4)
    firm, soft_ = poly_mask(cv, pts, 2.5 * sc), poly_mask(cv, pts, 8 * sc)
    nx = hd.P(0, hd.nose_y - .1, .08)[0]
    near_nose = np.clip(1 - np.abs(np.arange(cv.W, dtype=np.float32)[None, :] - nx) / (.10 * u), 0, 1)
    m_sh = (firm * near_nose + soft_ * (1 - near_nose)) * m_face
    if pattern == "rembrandt":     # the lit triangle on the shadow-side cheek, bounded by the nose and cheek shadows
        tri = poly_mask(cv, [P(sd * x, y, .02) for x, y in [(.075, ey + .07), (.21, ey + .06), (.09, ny - .005)]], 3 * sc)
        m_sh = m_sh * (1 - tri * .9)
    put(cv, m_sh, C["skin_sh"], .88)
    # the face turns away at its contour: a halftone ring inside the edge (lighter on the lit side, deepening on the
    # shadow side), so the plate reads as a form, not a flat mask
    d = ndimage.distance_transform_edt(m_face > .5)
    ring = np.clip(1 - d / (.085 * u), 0, 1) ** 1.6
    put(cv, ring * (1 - m_sh), C["skin_half"], .55)
    put(cv, ring * m_sh, C["skin_deep"], .35)
    # under-planes: below the nose and the lower lip and under the jaw are a step darker than the planes facing up
    Ylow = hd.top + u * (hd.nose_y + .02)
    yy = np.arange(cv.H, dtype=np.float32)[:, None]
    put(cv, m_face * np.clip((yy - Ylow) / (u * .25), 0, 1) * (1 - m_sh), C["skin_half"], .25)
    put(cv, m_sh * (1 - poly_mask(cv, pts, 9 * sc)), C["skin_half"], .5)     # a narrow halftone where the boundary turns
    # the core: darker band just inside the boundary on the cheek (the turning edge), soft
    core = [P(sd * x, y, .02) for x, y in [(.17, .30), (.10, ey - .06), (.11, ey + .05), (.14, ny - .02), (hd.mouth_w + .05, my),
                                          (.12, .90), (.24, .86), (.29, .62), (.28, .40)]]
    put(cv, poly_mask(cv, core, 7 * sc) * m_face * m_sh, C["skin_deep"], .35)
    # reflected light low on the shadow-side jaw (warm, small)
    put(cv, poly_mask(cv, [P(sd * x, y) for x, y in [(.2, .78), (.27, .74), (.26, .86), (.17, .93)]], 6 * sc) * m_sh, C["skin_refl"], .45)
    # lit-plane shape: forehead, nose ridge, lit cheek top, lit jaw + chin
    lp = [P(-sd * x, y, .02) for x, y in [(.25, hd.hair_y + .02), (-.04, hd.hair_y), (-.03, ey - .1), (-.01, ny - .06),
                                          (-.02, ny + .01), (.06, ny + .02), (hd.mouth_w * .6, my - .03), (.06, my + .05),
                                          (.0, .95), (.14, .90), (.24, .80), (.30, .58), (.27, ey - .06)]]
    put(cv, poly_mask(cv, lp, 4 * sc) * m_face * (1 - m_sh * .8), C["skin_hi"], .55)
    put(cv, ell_mask(cv, *P(-sd * .17, ey + .11), u * .07, u * .05, 6 * sc) * m_face * (1 - m_sh), C["skin_hi"], .45)  # cheek top
    put(cv, ell_mask(cv, *P(-sd * .16, ey + .17), u * .06, u * .04, 8 * sc) * m_face * (1 - m_sh), C["skin_warm"], .18)
    # specular accents on the lit planes (small, soft; stronger on deep skin where they carry the form)
    for (X, Y, rx, ry, a) in [(-sd * .06, hd.hair_y + .08, .07, .025, .5), (-sd * .012, ey + .12, .012, .05, .6),
                              (-sd * .19, ey + .09, .035, .018, .45), (-sd * .01, .93, .03, .012, .35)]:
        q = P(X, Y, .06)
        put(cv, ell_mask(cv, q[0], q[1], u * rx, u * ry, 5 * sc) * m_face * (1 - m_sh), C["skin_spec"], a * .55)
    # the far contour in 3/4 turns away: a soft halftone band along it (the plane change at the cheek/temple)
    if abs(hd.yaw) > .2:
        fs = 1 if hd.yaw < 0 else -1          # side of the face turning away (front coords)
        band = [P(fs * x, y) for x, y in [(.24, .22), (.33, .40), (.33, .62), (.27, .82), (.12, .96), (.18, .82), (.24, .62), (.24, .40)]]
        put(cv, poly_mask(cv, band, 6 * sc) * m_face, C["skin_half"], .5)
    # eye sockets as a broad soft halftone band (the brow-shadow band; copyB step 4)
    put(cv, poly_mask(cv, [P(x, y) for x, y in [(-.30, ey - .07), (.30, ey - .07), (.28, ey + .03), (-.28, ey + .03)]], 7 * sc) * m_face,
        C["socket"], .22)
    if hd.old:   # age as value strokes: nasolabial fold, under-eye bags, forehead lines (soft)
        for side in (-1, 1):
            stroke(cv, [P(side * (hd.nose_w + .01), hd.nose_y - .01), P(side * (hd.mouth_w + .03), hd.mouth_y - .02),
                        P(side * (hd.mouth_w + .045), hd.mouth_y + .05)], C["skin_sh"], 3.2 * sc, .45, soft=1.6 * sc)
            stroke(cv, [P(side * (hd.eye_dx - .05), ey + .035), P(side * hd.eye_dx, ey + .05), P(side * (hd.eye_dx + .05), ey + .035)],
                   C["skin_sh"], 2.4 * sc, .35, soft=1.5 * sc)
        for i in range(2):
            Yl = hd.hair_y + .06 + .045 * i
            stroke(cv, [P(-.16, Yl + .01), P(0, Yl), P(.16, Yl + .01)], C["skin_half"], 2 * sc, .4, soft=1.4 * sc)


def _chin_cast(cv, Lo, C, s, sc, m_face, m_neck):
    """P-R7: the chin cast follows the jaw diagonally, offset down and away from the light, only on the neck"""
    hd, u = Lo["head"], Lo["u"]
    sd = -s
    P = hd.P
    jaw = [P(x, y) for x, y in [(-.24, .84), (-.12, .96), (0, 1.0), (.12, .96), (.24, .84)]]
    drop = np.array([sd * .05 * u, .08 * u])
    slant = lambda q: q + drop + np.array([0, (q[0] - hd.cx) * sd * .25])
    pts = jaw + [slant(q) for q in jaw[::-1]]
    m = poly_mask(cv, pts, 4 * sc) * m_neck * (1 - m_face)
    put(cv, m, C["skin_deep"], .85)


def _features(cv, Lo, p, C, s, sc, m_face, rng):
    """P-R3: features as value masses at portrait scale"""
    hd, u = Lo["head"], Lo["u"]
    P = hd.P
    sd = -s
    k = lambda a, b: a + (b - a) * rng.random()
    gaze = .25 * math.sin(hd.yaw) + k(-.1, .1)
    for e in Lo["eyes"]:
        if e["vis"] < .08:
            continue
        cx, cy = e["c"]
        w, h = e["w"], e["h"] * (1 - .15 * p.get("smile", 0))
        inner, outer = e["inner"], e["outer"]
        shadowed = e["side"] == sd
        dim = .95 if shadowed else 1.0
        # socket: one soft mass above and around the eye (merges into the shadow on the shadow side)
        put(cv, ell_mask(cv, cx, cy - h * .6, w * 1.35, h * 2.2, 5 * sc), C["socket"], .5 if shadowed else .38)
        # upper lid fold shadow
        put(cv, ell_mask(cv, cx, cy - h * 1.1, w * 1.05, h * .9, 2.5 * sc), C["socket"], .45)
        # the eye: dimmed lower white (never white), iris disc mostly under the lid, heavy upper lid
        alm = [inner, (cx, cy - h * 1.05), outer, (cx, cy + h * .85)]
        alm = [np.asarray(q) + np.array([0, 0]) for q in alm]
        m_eye = poly_mask(cv, [alm[0], (alm[0] + alm[1]) / 2 + [0, -h * .25], alm[1], (alm[1] + alm[2]) / 2 + [0, -h * .15], alm[2],
                               (alm[2] + alm[3]) / 2 + [0, h * .2], alm[3], (alm[3] + alm[0]) / 2 + [0, h * .2]], .7 * sc)
        put(cv, m_eye, C["sclera"] * dim, .85)
        ix = cx + gaze * w * .5
        ir = min(w * .48, h * 1.25)
        put(cv, ell_mask(cv, ix, cy + h * .05, ir, ir, .8 * sc) * m_eye, C["eye"])
        put(cv, ell_mask(cv, ix, cy + h * .35, ir * .7, ir * .35, 1.2 * sc) * m_eye, shift(C["hair_mid"], L=.36, kC=.8) if False else
            lch(.34, .04, 60), .45)
        # heavy upper lid, thickest toward the outer corner (copy_rules F1 applies to paint as the darkest accent)
        lid = [inner, (inner[0] * .7 + outer[0] * .3, cy - h * 1.1), (cx, cy - h * 1.2), (inner[0] * .2 + outer[0] * .8, cy - h * .9),
               outer + np.array([(outer[0] - cx) * .12, h * .1]),
               (inner[0] * .2 + outer[0] * .8, cy - h * .55), (cx, cy - h * .75), (inner[0] * .7 + outer[0] * .3, cy - h * .65)]
        put(cv, poly_mask(cv, lid, .8 * sc), C["eye"], .92)
        # lower lid: soft, outer half only
        stroke(cv, [(cx, cy + h * .95), (outer[0] * .6 + cx * .4, cy + h * .85), outer], C["socket"], 1.6 * sc, .45, soft=1 * sc)
        # brow: a soft value mass (hidden later under bangs)
        bw = w * (1.25 if p["sex"] == "f" else 1.35)
        thick = (2.8 if p["sex"] == "f" else 4.6) * sc * (.8 if hd.child else 1)
        by = hd.top + u * hd.brow_y
        b0 = (cx - e["side"] * w * .1 * (1 if e["side"] > 0 else -1) - (outer[0] - cx) * .55, by + h * .6)
        b1 = (cx + (outer[0] - cx) * .1, by - h * (.9 if p["sex"] == "f" else .5))
        b2 = (cx + (outer[0] - cx) * 1.3, by + h * .4)
        brow_c = mixc(C["hair_dk"], C["skin_sh"], .35 if p["hair_col"] not in ("grey", "white", "blonde") else .6)
        if "brow" in e:     # kit brow (inner -> mid -> outer), lifted a hair toward the arch
            b0, b1, b2 = e["brow"][0], e["brow"][1] + np.array([0, -h * .2]), e["brow"][2]
        stroke(cv, [b0, b1, b2], brow_c, thick, .75, soft=1.1 * sc, taper=(.1, .7))
        # catchlight: tiny, on the light side of the iris (not pure white)
        if not shadowed or abs(hd.yaw) < .2:
            put(cv, ell_mask(cv, ix + s * ir * .35, cy - h * .2, max(1.0, ir * .18), max(1.0, ir * .18), .4 * sc), lch(.86, .01, 90), .8)
    # nose: shadow-side plane + under-plane + nostrils + one light stroke, nose cast on the shadow side
    ny, ey = hd.nose_y, hd.eye_y
    side_plane = [P(sd * x, y, pr) for x, y, pr in [(.02, ey + .02, .03), (.035, ey + .10, .06), (.045, ny - .06, .09),
                                                   (hd.nose_w * .95, ny - .015, .04), (hd.nose_w * .55, ny + .005, .05),
                                                   (.015, ny - .05, .11), (.0, ey + .10, .05)]]
    put(cv, poly_mask(cv, side_plane, 2.5 * sc), C["skin_sh"], .7)
    put(cv, ell_mask(cv, *P(0, ny - .005, .08), u * hd.nose_w * .95, u * .018, 2.5 * sc), C["skin_deep"], .6)   # under-plane
    for side in (-1, 1):
        if hd.facing(side * hd.nose_w * .5, ny) < .2:
            continue
        put(cv, ell_mask(cv, *P(side * hd.nose_w * .45, ny - .006, .06), u * .016, u * .007, .9 * sc), C["skin_deep"], .9)
    put(cv, ell_mask(cv, *P(sd * .0, ny - .035, .115), u * .018, u * .016, 2.2 * sc), C["skin_warm"], .35)          # tip warmth
    stroke(cv, [P(-sd * .012, ey + .02, .04), P(-sd * .016, ey + .09, .08), P(-sd * .014, ny - .05, .11)], C["skin_hi"], 3.6 * sc, .55,
           soft=1.4 * sc)
    put(cv, ell_mask(cv, *P(-sd * .012, ny - .045, .12), u * .014, u * .011, 1.4 * sc), C["skin_hi"], .6)
    put(cv, poly_mask(cv, [P(sd * x, y) for x, y in [(hd.nose_w * .9, ny - .05), (hd.nose_w * 1.9, ny - .02), (hd.nose_w * 1.6, ny + .03),
                                                    (hd.nose_w * .7, ny + .02)]], 4 * sc) * m_face, C["skin_sh"], .55)
    # mouth: dark upper lip, lit lower lip, shadow below, corners fade
    my = hd.mouth_y
    mw = hd.mouth_w
    sm = p.get("smile", 0) * .012
    lp = hd.lip
    up = [P(-mw, my - sm, .01), P(-mw * .45, my - lp * 1.1, .03), P(-mw * .12, my - lp * 1.2, .035), P(0, my - lp * .9, .035),
          P(mw * .12, my - lp * 1.2, .035), P(mw * .45, my - lp * 1.1, .03), P(mw, my - sm, .01), P(mw * .4, my + .002, .035),
          P(-mw * .4, my + .002, .035)]
    put(cv, poly_mask(cv, up, 1.2 * sc), C["lip_up"], .95)
    lo = [P(-mw * .8, my + .002 - sm * .5, .02), P(-mw * .3, my + lp * 1.5, .035), P(mw * .3, my + lp * 1.5, .035), P(mw * .8, my + .002 - sm * .5, .02)]
    put(cv, poly_mask(cv, lo, 2.0 * sc), C["lip_lo"], .65)
    put(cv, ell_mask(cv, *P(-sd * mw * .25, my + lp * .9, .04), u * mw * .25, u * lp * .45, 1.8 * sc), C["skin_hi"], .25)
    stroke(cv, [P(-mw * 1.02, my - sm * 1.2, .01), P(-mw * .4, my + .003, .035), P(0, my + .004, .035), P(mw * .4, my + .003, .035),
                P(mw * 1.02, my - sm * 1.2, .01)], mixc(C["skin_deep"], C["eye"], .5), 2.6 * sc, .9, soft=.7 * sc, taper=(.2, .8))
    put(cv, ell_mask(cv, *P(0, my + lp * 2.6 + .01, .03), u * mw * .5, u * .014, 4 * sc) * m_face, C["skin_sh"], .5)   # under the lip
    if p.get("smile"):
        for side in (-1, 1):
            put(cv, ell_mask(cv, *P(side * (mw + .015), my - sm), u * .008, u * .008, 1.2 * sc), C["skin_sh"], .5)


def _hair_ribbon(cv, pts, w0, col, rng, sc):
    pts = np.asarray(pts, np.float64)
    n = len(pts)
    d = np.gradient(pts, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9
    nrm = np.stack([-d[:, 1], d[:, 0]], 1)
    t = np.linspace(0, 1, n)
    w = w0 * np.clip(.55 + 1.2 * t, 0, 1) * (1 - t) ** .6 * (1 + .2 * np.sin(3 * t + rng.random() * 6)) + 1
    poly = np.vstack([pts + nrm * w[:, None] / 2, (pts - nrm * w[:, None] / 2)[::-1]])
    put(cv, poly_mask(cv, poly, 1.2 * sc), col)


def _clump_poly(hd, c, wpx, rng, u):
    """a tapered clump (root -> mid -> tip) in front coords projected onto the hair shell"""
    if "poly" in c:
        return c["poly"], c["spine"]
    (x0, y0), (x1, y1), (x2, y2) = c["root"], c["mid"], c["tip"]
    pts = np.array([hd.PH(x, y, .03) for x, y in [(x0, y0), ((x0 + x1) / 2, (y0 + y1) / 2), (x1, y1), ((x1 + x2) / 2, (y1 + y2) / 2), (x2, y2)]])
    P = spline(pts, closed=False, n=6)
    d = np.gradient(P, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9
    nrm = np.stack([-d[:, 1], d[:, 0]], 1)
    t = np.linspace(0, 1, len(P))
    w = wpx * np.clip(np.minimum(t / .15, 1), .5, 1) * (1 - t) ** .75 + .8
    return np.vstack([P + nrm * w[:, None] / 2, (P - nrm * w[:, None] / 2)[::-1]]), P


def _hair(cv, Lo, Hl, p, C, s, sc, m_face, rng):
    """P-R4: hair = 2-3 value masses (dark pocket beside the shadow-side cheek, lit-side mass in mid value), clumps with
    uneven tips, curl strokes on the lit side only, silhouette broken and partly lost; P-R6 the hair overlaps the face"""
    hd, u = Lo["head"], Lo["u"]
    W, H = cv.W, cv.H
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    st = Hl["style"]
    k = lambda a, b: a + (b - a) * rng.random()
    if Hl["masses"].get("cap") is None:
        return
    m_cap = poly_mask(cv, Hl["masses"]["cap"], 1.2 * sc)
    if Hl.get("cap_discs"):
        im = Image.new("L", (W, H), 0)
        dd = ImageDraw.Draw(im)
        for (x, y, r) in Hl["cap_discs"]:
            dd.ellipse([x - r, y - r, x + r, y + r], fill=255)
        md = ndimage.gaussian_filter(np.asarray(im, np.float32) / 255, 1.2 * sc)
        m_cap = np.maximum(m_cap, md)
    if "curl_balls" in Hl:
        for (x, y, r) in Hl["curl_balls"]:
            m_cap = np.maximum(m_cap, ell_mask(cv, x, y, r, r * k(.8, 1.1), 1.5 * sc))
        below = np.clip((yy - (hd.top + u * (hd.hair_y + .03))) / (u * .03), 0, 1)
        m_cap *= 1 - m_face * below          # keep the face open below the hairline
    if "bun" in Hl:
        (bx, by), br = Hl["bun"]
        m_bun = ell_mask(cv, bx, by, br, br * .85, 1.2 * sc)
        put(cv, m_bun, C["hair_mid"])
        put(cv, ell_mask(cv, bx + s * br * .25, by - br * .25, br * .6, br * .45, 6 * sc) * m_bun, C["hair_lit"], .8)
        put(cv, ell_mask(cv, bx - s * br * .2, by + br * .45, br * .9, br * .35, 4 * sc) * m_bun, C["hair_dk"], .8)
        for i in range(4):
            a0 = k(0, 6.28)
            arc = [(bx + br * .7 * math.cos(a0 + t) * (.6 + .1 * i), by + br * .6 * math.sin(a0 + t) * (.6 + .1 * i)) for t in np.linspace(0, 2.2, 6)]
            stroke(cv, arc, C["hair_lit"] if i % 2 else C["hair_dk"], 2.2 * sc, .5, soft=.8 * sc)
    if Hl.get("bun_poly") is not None:
        m_bun = poly_mask(cv, Hl["bun_poly"], 1.2 * sc) * (1 if Hl.get("bun_front") else (1 - m_face))
        bb = Hl["bun_poly"]
        bx, by = bb[:, 0].mean(), bb[:, 1].mean()
        br = max(np.ptp(bb[:, 0]), np.ptp(bb[:, 1])) / 2
        put(cv, m_bun, C["hair_mid"])
        put(cv, ell_mask(cv, bx + s * br * .25, by - br * .25, br * .6, br * .45, 6 * sc) * m_bun, C["hair_lit"], .8)
        put(cv, ell_mask(cv, bx - s * br * .2, by + br * .45, br * .9, br * .35, 4 * sc) * m_bun, C["hair_dk"], .8)
        Hl["bun"] = ((bx, by), br)
    put(cv, m_cap, C["hair_mid"])
    # hairline join: no outline, a soft gradation skin -> hair (hair2 H2-8)
    hl = Hl["hairline"]
    put(cv, poly_mask(cv, np.vstack([hl, hl[::-1] + [0, 5 * sc]]), 3 * sc, smooth=False) * m_face, mixc(C["hair_mid"], C["skin_half"], .5), .45)
    m_front = np.zeros((H, W), np.float32)
    if "fringe" in Hl["masses"]:
        m_front = np.maximum(m_front, poly_mask(cv, Hl["masses"]["fringe"], 1.5 * sc))
    side_ms = []
    for sp in Hl["masses"].get("sides", []):
        msd = poly_mask(cv, sp, 1.5 * sc)
        side_ms.append(msd)
        m_front = np.maximum(m_front, msd)
    # front clumps join the front MASS (painted as one value mass first, P-R4); a side lock may overlap the face only
    # near its edge (P-R6: hair overlaps the face, it does not cover the cheek), bangs only down to the brows
    d_in = ndimage.distance_transform_edt(m_face > .5)
    wav = (np.sin(yy / (.09 * u) + rng.random() * 6) * .5 + .5) * .03 * u          # an uneven inner edge, not a cut
    edge_ok = ndimage.gaussian_filter(np.clip(1 - (d_in - .015 * u - wav) / (.03 * u), 0, 1), 1.5 * sc)
    brow_px = max(e["c"][1] for e in Lo["eyes"]) - .06 * u
    above = np.clip((brow_px + .03 * u - yy) / (.03 * u), 0, 1)
    for c in Hl["clumps"]:
        poly, spine = _clump_poly(hd, c, c["w"] * u, rng, u)
        mc = poly_mask(cv, poly, 1.2 * sc)
        guard = edge_ok if c["kind"] == "side" else (np.maximum(above, edge_ok * (c["kind"] != "bang")))
        mc = mc * np.maximum(1 - m_face, guard)
        c["_m"], c["_spine"] = mc, spine
        m_front = np.maximum(m_front, mc)
    if Hl.get("from_kit"):
        # a painter reads the lock outlines as ONE mass: close the gaps between the layout's lock tips and between the
        # cap and the side locks (radius ~0.05 H); the broken silhouette comes back later as soft wisps and lost edges
        # (P-R4, P-R5). Inside the face the layout's own hairline is kept.
        r = max(2, int(.05 * u))
        yy0, xx0 = np.mgrid[-r:r + 1, -r:r + 1]
        disk = (xx0 ** 2 + yy0 ** 2) <= r * r
        uni = np.maximum(m_cap, m_front)
        pad = r + 2
        closed = ndimage.binary_closing(np.pad(uni > .5, pad), structure=disk)[pad:-pad, pad:-pad]
        fill = ndimage.gaussian_filter(closed.astype(np.float32), 1.2 * sc) * (1 - (m_face > .5) * (1 - (uni > .5)))
        add = np.clip(fill - uni, 0, 1)
        put(cv, add, C["hair_mid"])
        m_cap = np.maximum(m_cap, fill)
    if m_front.max() > 0:
        # the front hair casts a soft shadow onto the skin, offset away from the light (A2b/c painted soft)
        sh = ndimage.shift(m_front, (5 * sc, -s * 3 * sc), order=1)
        put(cv, ndimage.gaussian_filter(sh, 3 * sc) * m_face * (1 - m_front), C["skin_sh"], .6)
        put(cv, m_front, C["hair_mid"])
    m_all = np.maximum(m_cap, m_front)
    if "back" in Hl["masses"]:
        occl = np.clip(Lo["m_neck"] + Lo["m_torso"] + m_face, 0, 1)        # the back mass shows only where the body does not hide it
        m_all = np.maximum(m_all, poly_mask(cv, Hl["masses"]["back"], 1.5 * sc) * (1 - occl))
    if "bun" in Hl:
        m_all = np.maximum(m_all, m_bun)
    Lo["m_hair"] = m_all
    if not on("pp_hairvalues"):
        for c in Hl["clumps"]:
            poly, _ = _clump_poly(hd, c, c["w"] * u, rng, u)
            put(cv, poly_mask(cv, poly, 1.2 * sc), C["hair_mid"])
        return
    # value masses: lit-side mass in a lighter mid value, the dark pocket beside the shadow-side cheek
    lit_c = (hd.cx + s * u * .30, hd.top + u * .22)
    m_lit = ell_mask(cv, lit_c[0], lit_c[1], u * .42, u * .50, 20 * sc) * m_all
    put(cv, m_lit, C["hair_lit"], .55)
    if st in ("long", "bob", "curly"):
        pocket = [hd.P(-s * x, y) for x, y in [(.28, .38), (.40, .45), (.46, .75), (.42, 1.05), (.30, 1.25), (.24, .95), (.27, .65)]]
        put(cv, poly_mask(cv, pocket, 7 * sc) * m_all, C["hair_dk"], .9)
        for msd, sp in zip(side_ms, Hl["masses"].get("sides", [])):
            if (sp[:, 0].mean() - hd.cx) * s < 0:
                put(cv, msd, C["hair_dk"], .55)
    # under-layer at the nape / behind the neck: darkest (hair2 H2-6)
    put(cv, ell_mask(cv, hd.cx - s * u * .1, hd.top + u * 1.0, u * .5, u * .35, 18 * sc) * m_all * (1 - m_face) * (1 - m_front), C["hair_dk"], .75)
    # the highlight band curves with the dome on the lit side, broken into lock pieces (hair2 H2-7)
    band_y = .15 + k(-.03, .03)
    px = Hl.get("part_x") or 0
    for i in range(int(rng.integers(5, 9))):
        X = px + s * k(.03, .30)
        a = hd.P(X - .03 * s, band_y - .05 + k(-.02, .02), .1)
        b = hd.P(X + .01 * s, band_y + .01, .1)
        c = hd.P(X + .04 * s, band_y + .08 + k(0, .04), .1)
        stroke(cv, [a, b, c], C["hair_hi"], k(3, 6) * sc, k(.3, .5), soft=1.4 * sc)
    # clumps inside the mass: a soft value step per clump (alternating, never a hard shard) + a soft seam on the clump's
    # shadow side + one lit stroke along it on the lit side (hair2 H2-1/H2-6: volumes first, strands last)
    for c in Hl["clumps"]:
        mc, spine = c["_m"], c["_spine"]
        col = {"mid": C["hair_mid"], "lit": C["hair_lit"], "dk": mixc(C["hair_dk"], C["hair_mid"], .4)}[c["val"]]
        if c["kind"] == "side" and (np.mean(spine[:, 0]) - hd.cx) * s < 0:
            col = C["hair_dk"]
        put(cv, ndimage.gaussian_filter(mc, 1.5 * sc), col, .5)
        wpx = max(2.0, c["w"] * u)
        if len(spine) >= 2:
            seam = spine + np.array([-s * wpx * .35, 0])
            stroke(cv, seam, C["hair_dk"], max(1.5, wpx * .22), .35, soft=1.5 * sc)
            if (np.mean(spine[:, 0]) - hd.cx) * s > -u * .05:      # lit side only
                off = np.array([s * wpx * .15, 0])
                stroke(cv, spine[:max(2, len(spine) - 1)] + off, C["hair_hi"] if c["val"] != "dk" else C["hair_lit"],
                       max(1.5, wpx * .18), .35, soft=1.2 * sc)
    m_all = Lo["m_hair"]
    # lit-side strokes following the flow (part -> outward -> down), curls only on the lit side
    part = Hl["part"] if Hl["part"] is not None else np.array([hd.cx, hd.top])
    side_mask = m_all * np.clip(.5 + s * (xx - hd.cx) / (u * .3), 0, 1) * (1 - m_face * (1 - m_front))
    ys, xs = np.nonzero(side_mask > .5)
    nstr = int(16 + 14 * (st in ("long", "curly")))
    for i in range(nstr if len(xs) else 0):
        j = rng.integers(0, len(xs))
        x0, y0 = xs[j], ys[j]
        if st == "curly":
            r = u * k(.025, .045)
            a0 = k(0, 6.28)
            pts = [(x0 + r * math.cos(a0 + t), y0 + r * math.sin(a0 + t) * .9) for t in np.linspace(0, k(2.5, 4), 6)]
        else:
            v = np.array([x0 - part[0], y0 - part[1]], np.float64)
            v /= np.linalg.norm(v) + 1e-6
            g = min(1, (y0 - hd.top) / (u * .6))
            dvec = (1 - g) * v + g * np.array([0.08 * np.sign(v[0]), 1])
            dvec /= np.linalg.norm(dvec) + 1e-6
            L = u * k(.08, .18)
            pts = [(x0, y0), (x0 + dvec[0] * L * .5 + k(-2, 2) * sc, y0 + dvec[1] * L * .5), (x0 + dvec[0] * L, y0 + dvec[1] * L)]
        stroke(cv, pts, C["hair_lit"] if i % 3 else C["hair_hi"], k(1.5, 3.0) * sc, k(.25, .45), soft=.9 * sc)


def _beard(cv, Lo, C, s, sc, m_face, rng):
    hd, u = Lo["head"], Lo["u"]
    P = hd.P
    pts = [P(x, y) for x, y in [(-.32, .55), (-.30, .78), (-.18, .97), (0, 1.04), (.18, .97), (.30, .78), (.32, .55), (.22, .72),
                                (hd.mouth_w + .03, hd.mouth_y + .02), (0, hd.mouth_y + .05), (-hd.mouth_w - .03, hd.mouth_y + .02), (-.22, .72)]]
    m = poly_mask(cv, pts, 4 * sc)
    put(cv, m, C["hair_mid"], .8)
    put(cv, m * ell_mask(cv, hd.cx - s * u * .2, hd.top + u * .85, u * .3, u * .3, 20 * sc), C["hair_dk"], .6)
    must = [P(-hd.mouth_w * 1.1, hd.mouth_y), P(0, hd.nose_y + .015), P(hd.mouth_w * 1.1, hd.mouth_y), P(0, hd.mouth_y - .01)]
    put(cv, poly_mask(cv, must, 2 * sc), C["hair_dk"], .8)


def _edges(cv, Lo, Hl, p, C, s, sc, m_face, m_torso, rng):
    """P-R5 edge budget: keep 3-4 hard edges (lit face contour, eyes, the strongest cloth edge); soften the shadow-side
    contour and the hair-to-ground edge by 3-8 px; lose part of the hair silhouette on the shadow side"""
    hd, u = Lo["head"], Lo["u"]
    H, W = cv.H, cv.W
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    shadow_side = np.clip(.5 - s * (xx - hd.cx) / (u * .25), 0, 1)
    # face contour ring
    mf = poly_mask(cv, Lo["face"], 4 * sc)
    ring = np.clip(4 * mf * (1 - mf), 0, 1)
    soften(cv, ring * shadow_side * (1 - Lo.get("m_hair", 0) * 0), 3.5 * sc)
    mh = Lo.get("m_hair")
    if mh is not None:
        mh2 = ndimage.gaussian_filter(mh, 1.5 * sc)
        hring = np.clip(6 * mh2 * (1 - mh2), 0, 1)
        # wisps crossing the silhouette outward, mostly on the lit side (P-R4 broken silhouette; hair2 H2-5)
        ys, xs = np.nonzero((hring > .6) & (yy < hd.top + u * 1.6))
        if len(xs):
            gy, gx = np.gradient(ndimage.gaussian_filter(mh, 4 * sc))
            nw = {"short": 10, "bun": 12, "ponytail": 12}.get(Hl["style"], 34)
            for i in range(int(nw * (1 + rng.random()))):
                j = rng.integers(0, len(xs))
                x0, y0 = xs[j], ys[j]
                n = -np.array([gx[y0, x0], gy[y0, x0]])
                n /= np.linalg.norm(n) + 1e-6
                if n[1] < -.35:                                  # no antennae off the crown: wisps leave the sides
                    continue
                if (x0 - hd.cx) * s < 0 and rng.random() < .6:
                    continue
                Lw = u * (.04 + .07 * rng.random())
                tdir = np.array([n[1], -n[0]])
                if tdir[1] < 0:
                    tdir = -tdir                                # wisps fall with gravity, leaving the mass at a low angle
                pts = [(x0 - n[0] * Lw * .3 - tdir[0] * Lw * .3, y0 - n[1] * Lw * .3 - tdir[1] * Lw * .3), (x0, y0),
                       (x0 + n[0] * Lw * .3 + tdir[0] * Lw * .6, y0 + n[1] * Lw * .3 + tdir[1] * Lw * .6)]
                stroke(cv, pts, C["hair_lit"] if (x0 - hd.cx) * s > 0 else C["hair_mid"], (1.0 + 1.2 * rng.random()) * sc, .4, soft=.6 * sc)
        soften(cv, hring * (1 - m_face), 2.5 * sc)
        soften(cv, hring * m_face, 1.5 * sc)              # hair over skin: a soft join, not a cut-out (hair2 H2-8)
        # partly lost on the shadow side: a broad blend into the ground where hair meets ground (3-8 px, P-R5)
        lost = ndimage.gaussian_filter((hring > .3).astype(np.float32), 3 * sc)
        soften(cv, np.clip(lost * 1.5, 0, 1) * shadow_side * (1 - m_face) * (yy < hd.top + u * .9), 6 * sc)
    # torso: keep the lit shoulder/collar edge, soften the shadow-side and lower edges
    mt = ndimage.gaussian_filter(m_torso, 3 * sc)
    tring = np.clip(4 * mt * (1 - mt), 0, 1)
    soften(cv, tring * np.clip(shadow_side + (yy > hd.top + u * 1.7), 0, 1), 5 * sc)
    # neck bottom and jaw in shadow: lost
    soften(cv, ell_mask(cv, *hd.P(-s * .2, .95), u * .12, u * .2, 10 * sc) * (1 - m_face * .5), 3 * sc)


def _form_marks(cv, Lo, Hl, p, C, s, sc, m_face, m_neck, m_torso, rng, medium, height):
    """P-R10: brush marks along the form (isophotes of the painted value plan) carrying the edges, sized per area"""
    hd, u = Lo["head"], Lo["u"]
    H, W = cv.H, cv.W
    f = {"oil": 1.0, "gouache": .7, "watercolor": .0, "realistic": .55}[medium]
    if f <= 0:
        return
    ang, coh = _dirfield(cv.img, 4 * sc)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    area = (W * H) / (512 * 640)
    fine = .6 if medium == "realistic" else 1.0
    jit = .018 if medium == "realistic" else .025
    pick = ndimage.gaussian_filter(cv.img, (1.5, 1.5, 0))
    mh = Lo.get("m_hair", np.zeros((H, W), np.float32))
    # cloth: broad diagonal-ish marks
    mt = m_torso * (1 - m_neck)
    marks(cv, mt, ang, int(260 * f * area), 55 * sc * fine, 10 * sc * fine, rng, .45, jit * .8, .9 * sc,
          ang_fallback=math.radians(60 * s + 90), coh=coh, pickup=pick, height=height)
    # hair: along the flow (vertical-ish), many
    if mh.max() > 0:
        hang = np.where(coh > .2, ang, np.arctan2(1, (xx - hd.cx) / (u * 1.5))).astype(np.float32)
        marks(cv, mh * (1 - m_face * .7), hang, int(420 * f * area), 34 * sc * fine, 5 * sc * fine, rng, .55, jit * 1.6, .6 * sc,
              pickup=pick, height=height)
    # face + neck: small marks along the planes; few on the features (eyes stay crisp)
    feat = np.zeros((H, W), np.float32)
    for e in Lo["eyes"]:
        feat = np.maximum(feat, ell_mask(cv, e["c"][0], e["c"][1], e["w"] * 1.3, e["h"] * 2.2, 2))
    mfn = np.clip(m_face + m_neck, 0, 1) * (1 - feat) * (1 - mh * .8)
    mface = m_face * (1 - feat) * (1 - mh * .8)
    marks(cv, mface, ang, int(420 * f * area), 16 * sc * fine, 5.5 * sc * fine, rng, .4, jit * .5, .8 * sc,
          ang_fallback=np.arctan2(-(yy - hd.top - u * .5), (xx - hd.cx)).astype(np.float32) + np.pi / 2, coh=coh, pickup=pick, height=height)
    # the neck: long marks down the cylinder, slightly diagonal toward the pit (not rings: rings read as wood grain)
    mneck = np.clip(m_neck - m_face, 0, 1) * (1 - mh * .8)
    marks(cv, mneck, np.full((H, W), math.radians(90 - 12 * s), np.float32), int(120 * f * area), 22 * sc * fine, 6 * sc * fine,
          rng, .35, jit * .5, 1.0 * sc, pickup=pick, height=height)


def _accents(cv, Lo, p, C, s, sc, rng):
    """P-R9: saturated colour only as small accents away from the face (earring / ribbon / pin), last and crisp"""
    hd, u = Lo["head"], Lo["u"]
    if p["sex"] == "f" and rng.random() < .55 and Lo["ears"] and p["hair"] in ("ponytail", "bun", "short", "bob"):
        e = max(Lo["ears"], key=lambda e: e["w"])
        x, y = e["c"][0], e["c"][1] + e["h"] * .55
        put(cv, ell_mask(cv, x, y, 3 * sc, 4 * sc, .5 * sc), lch(.80, .06, 85))
        put(cv, ell_mask(cv, x - s * sc, y - sc, 1.2 * sc, 1.2 * sc, .3), lch(.93, .02, 90))
    elif p["hair"] in ("bun", "ponytail") and rng.random() < .6:
        if "bun" in p and False:
            pass
        x, y = hd.P(-s * .15, -.02, .08)
        put(cv, ell_mask(cv, x, y, u * .04, u * .02, .8 * sc, rot=.5), C["accent"], .9)


def _medium(cv, medium, rng, sc, height, m_face):
    """the medium pass. oil: canvas weave + impasto relief from the marks (research16 rule 11: thin darks, thick
    lights); gouache: matte, flatter, paper grain; watercolour: transparent glazes on white paper with pigment rims
    (research16 rule 10); realistic: oil, finer marks, smoother transitions, little texture"""
    from ..paint import paper
    H, W = cv.H, cv.W
    if medium in ("oil", "realistic"):
        weave = paper.canvas_weave(H, W, rng, period=4.0 * max(1, sc))
        Lm = lum(cv.img)
        hgt = height * np.clip((Lm - .3) * 1.6, 0, 1)     # impasto in the lights only
        rel = paper.relief(ndimage.gaussian_filter(hgt, 1.2) * 1.0 + weave * .25, strength=.45 if medium == "oil" else .2)
        cv.img[:] = np.clip(cv.img * rel[..., None], 0, 1)
        if medium == "realistic":
            soften(cv, m_face * .5, 1.2 * sc)
    elif medium == "gouache":
        flat = ndimage.median_filter(cv.img, size=(3, 3, 1))
        cv.img[:] = flat
        g = paper.fbm(H, W, 6, rng, 3)
        cv.img[:] = np.clip(cv.img * (.97 + .06 * g[..., None]), 0, 1)
        lab = to_lab(cv.img)
        lab[..., 0] = lab[..., 0] * .96 + .03                 # matte: slightly lifted darks
        cv.img[:] = from_lab(lab)
    elif medium == "watercolor":
        _watercolor(cv, rng, sc)
    cv.img += rng.normal(0, .008, (H, W, 1)).astype(np.float32)


def _watercolor(cv, rng, sc):
    """re-lay the painted value plan as 3 transparent glazes light -> dark (each multiplicative), wet edges stopped short,
    pigment rims where a wash met dry paper, granulation in the paper's valleys; the lightest lights are bare paper"""
    from ..paint import paper
    H, W = cv.H, cv.W
    pap = np.array([.97, .955, .92], np.float32)
    T = np.clip(cv.img / pap, 1e-3, 1)
    D = -np.log(T)                                       # optical density per channel
    Dl = D.mean(-1)
    tooth = paper.cold_press(H, W, rng, max(1.0, sc))
    # the wash stops short of the frame: densities fade toward the edges and the bottom (loose vignette to paper)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    rr = np.hypot((xx - W / 2) / (W * .55), (yy - H * .42) / (H * .62))
    fade = np.clip(1.25 - rr + (paper.fbm(H, W, H / 6, rng, 3) - .5) * .5, 0, 1)
    D = D * fade[..., None]
    Dl = D.mean(-1)
    out = np.ones((H, W, 3), np.float32)
    levels = [.05, .35, .85]
    prev = np.zeros((H, W), np.float32)
    for i, th in enumerate(levels):
        m = np.clip((ndimage.gaussian_filter(Dl, 2 * sc) - th) / .12, 0, 1)
        m = ndimage.gaussian_filter(m, (2.5 - i * .7) * sc)
        share = np.clip(D - prev[..., None] * 0, 0, None)
        dens = D * (1.0 / len(levels))
        rim = np.clip(m - ndimage.gaussian_filter(m, 3 * sc), 0, 1) * 1.6     # pigment rim at the wash edge
        gran = 1 + .35 * (tooth[..., None] - .5)
        out *= np.exp(-dens * (m + rim)[..., None] * gran)
        prev = m
    # whatever density was not laid by the glazes (D above the levels' sum) goes in as the last darks, crisp
    cv.img[:] = np.clip(pap * out, 0, 1)
    resid = np.clip(D - (-np.log(np.clip(out, 1e-3, 1))), 0, None)
    cv.img[:] = np.clip(cv.img * np.exp(-resid), 0, 1)
    rel = paper.relief(tooth, strength=.25)
    cv.img[:] = np.clip(cv.img * rel[..., None], 0, 1)
    vig = paper.deckle(H, W, rng, margin=.03, rough=.04)
    cv.img[:] = cv.img * vig[..., None] + pap * (1 - vig[..., None])


def render_text(text, seed=0, W=512, H=640, trace=None):
    """prompt -> painted portrait on the local stand-in layout (uint8 HxWx3); the plot path uses render(fig, ...)"""
    p = params_from_prompt(text, seed)
    return draw(p, W, H, seed=seed, trace=trace)


# ============================================================ kit adapter (pydraw/figure layout + hair layout)
VARIANT = {"watercolor": "watercolor", "watercolour": "watercolor", "gouache": "gouache", "tempera": "gouache",
           "realistic": "realistic", "realistic portrait": "realistic"}


def params_from_fig(fig, seed):
    P_, po, L = fig.person, fig.pose, fig.layout
    t = (fig.text or "").lower()
    rng = np.random.default_rng(seed * 7919 + 17)
    p = {"seed": seed, "text": t, "age": int(round(P_.age)), "sex": "f" if P_.sex < .5 else "m"}
    p["skin"] = int(np.clip(round(P_.skin * 9), 0, 9))
    hs = P_.hair_style if P_.hair_style in ("short", "long", "bob", "ponytail", "curly", "bun", "bald") else (
        "short" if P_.hair_style == "buzz" else "short")
    p["hair"] = hs
    hc = (P_.hair_color or "").lower()
    p["hair_col"] = {"gray": "grey", "silver": "grey", "blond": "blonde", "ginger": "red", "brunette": "dark",
                     "platinum": "white", "golden": "blonde", "chestnut": "brown", "copper": "red"}.get(hc, hc)
    p["light"] = int(L.light_side)
    p["yaw"], p["torso_yaw"] = float(L.yaw), float(L.torso_yaw)
    m = re.search(r"\b(%s)\s+(?:\w+\s+)?(dress|shirt|sweater|jumper|coat|blouse|jacket|scarf|suit|top|t-shirt|robe|cardigan|hoodie|vest|uniform)\b" % "|".join(CLOTH_COL), t)
    p["cloth"] = m.group(1) if m else None
    p["smile"] = .6 if getattr(P_, "expression", "neutral") == "smile" else 0.0
    p["beard"] = bool(P_.beard)
    p["glasses"] = bool(P_.glasses)
    var = (fig.variant or "").lower()
    p["medium"] = VARIANT.get(var) or media_of(t)
    return p


class KitHead(Head):
    """my head model with the kit canon's numbers, its projection pinned to the kit layout's 2D landmarks by a
    least-squares affine fit (so the designed shapes built in front-view head units land on the kit's features)"""

    def __init__(self, p, L, size, rng):
        super().__init__(p, size, size, rng)
        cn = L.canon
        self.eye_y, self.brow_y, self.nose_y, self.mouth_y = cn["eye_y"], cn["brow_y"], cn["nose_y"], cn["mouth_y"]
        self.hair_y = cn["hairline_y"]
        self.eye_dx, self.eye_w, self.eye_h = cn["eye_spacing"] / 2, cn["eye_w"] / 2, cn["eye_h"] / 2 * .75
        self.nose_w, self.mouth_w = cn["nose_w"] / 2, cn["mouth_w"] / 2
        cheek, jaw, chin = cn["face_w"] / 2, cn["jaw_w"] / 2, cn["chin_w"] / 2
        self.hw_pts = [(0, 0), (.03, .17), (.10, .27), (.20, cheek * .97), (.32, cheek * 1.02), (.47, cheek * 1.02),
                       (.56, cheek), (.66, cheek * .96), (.76, (cheek + jaw) / 2), (.86, jaw), (.93, jaw * .72 + chin * .28),
                       (.975, chin + .03), (1.0, 0.0)]
        self.neck_w = cn["neck_w"] / 2
        self.u = float(L.H)
        self.yaw = math.radians(L.yaw)
        self.cx, self.top = float(L.pt["crown"][0]), float(L.pt["crown"][1])
        self.A = np.eye(2)
        self.b = np.zeros(2)
        mine = [Head.P(self, -self.eye_dx, self.eye_y, -.03), Head.P(self, self.eye_dx, self.eye_y, -.03),
                Head.P(self, 0, self.nose_y, .07), Head.P(self, -self.mouth_w, self.mouth_y, .01),
                Head.P(self, self.mouth_w, self.mouth_y, .01), Head.P(self, 0, .985, .02), Head.P(self, 0, self.hair_y, .01)]
        kit = [L.pt["eye_R"], L.pt["eye_L"], L.pt["nose_base"], L.pt["mouth_R"], L.pt["mouth_L"], L.pt["chin"], L.pt["hairline"]]
        X = np.hstack([np.asarray(mine, np.float64), np.ones((len(mine), 1))])
        Y = np.asarray(kit, np.float64)
        sol, *_ = np.linalg.lstsq(X, Y, rcond=None)
        self.A, self.b = sol[:2].T, sol[2]
        self.fit_err = float(np.abs(X @ sol - Y).max())

    def P(self, X, Y, prot=0.0, Z=None):
        q = Head.P(self, X, Y, prot, Z)
        return q @ self.A.T + self.b


def layout_from_kit(fig, p, size, rng):
    L = fig.layout
    h = KitHead(p, L, size, rng)
    Lo = {"head": h, "u": float(L.H), "W": size, "H": size, "kit": L,
          "face": np.asarray(L.face, np.float64), "neck": np.asarray(L.neck, np.float64),
          "torso": np.asarray(L.torso, np.float64), "chest": np.asarray(L.chest_skin, np.float64),
          "torso_cx": float(L.pt["pit"][0]), "brows": L.brows}
    eyes = []
    for sname, side in (("L", 1), ("R", -1)):
        e = L.eyes[sname]
        eyes.append(dict(side=side, c=np.asarray(e["c"], np.float64), inner=np.asarray(e["inner"], np.float64),
                         outer=np.asarray(e["outer"], np.float64), w=float(e["w"]) / 2, h=float(e["h"]) / 2 * .8,
                         vis=float(e["fs"]), brow=np.asarray(L.brows[sname], np.float64)))
    Lo["eyes"] = eyes
    ears = []
    for sname, side in (("L", 1), ("R", -1)):
        e = L.ears[sname]
        if e["visible"]:
            ol = np.asarray(e["outline"], np.float64)
            ears.append(dict(side=side, c=np.asarray(e["c"], np.float64), outline=ol,
                             w=float(np.ptp(ol[:, 0])) / 2, h=float(np.ptp(ol[:, 1])), over=bool(e["over_face"])))
    Lo["ears"] = ears
    return Lo


def hair_from_kit(fig, p, Lo, rng):
    HL = fig.hair
    H = {"style": HL.style, "masses": {}, "clumps": [], "wisps": True, "from_kit": True}
    if HL.cap is None:
        H["masses"]["cap"] = None
        return H
    H["masses"]["cap"] = np.asarray(HL.cap, np.float64)
    if HL.style not in ("bald", "buzz"):     # cover the side/back of the skull in 3/4 (the layout cap is the front only)
        lt = float(getattr(HL, "lift", .06) or .06)
        H["cap_discs"] = _shell_discs(Lo["head"], HL.style, p["sex"], min(lt, .08), min(.03, lt * .4))
    if HL.back is not None:
        H["masses"]["back"] = np.asarray(HL.back, np.float64)
    H["hairline"] = np.asarray(HL.hairline, np.float64)
    H["part"] = np.asarray(HL.parting["root"], np.float64) if HL.parting else None
    H["part_x"] = 0.0
    H["bangs"] = HL.fringe != "none"
    behind, vals = [], ["mid", "lit", "mid", "dk", "mid", "lit"]
    for i, lk in enumerate(HL.locks):
        poly = np.asarray(lk.poly(), np.float64)
        if lk.z < -1 or lk.group in ("back", "tail"):
            behind.append(poly)
            continue
        kind = {"bang": "bang", "side": "side", "top": "sweep"}.get(lk.group, "sweep")
        H["clumps"].append(dict(kind=kind, poly=poly, spine=np.asarray(lk.spine, np.float64), w=max(lk.w0, 2) / Lo["u"],
                                val=vals[i % len(vals)]))
    H["behind"] = behind
    if HL.bun is not None:
        H["bun_poly"] = np.asarray(HL.bun["outline"], np.float64)
        H["bun_front"] = HL.bun.get("z", -1) > -1
    return H


def render(fig, size, seed, trace):
    """kit contract: the painted portrait of fig (layout + hair layout from the kit lane) -> size x size uint8"""
    from . import paint2
    if paint2.active():            # wave 20 styles lane: design stage + oil / watercolor / gouache finishers (st_paint)
        return paint2.render(fig, size, seed, trace)
    p = params_from_fig(fig, seed)
    rng = np.random.default_rng(seed * 104729 + 3)
    Lo = layout_from_kit(fig, p, size, rng)
    Hl = hair_from_kit(fig, p, Lo, rng)
    base = {k: np.asarray(v, np.float32) for k, v in fig.plan.materials.items()}
    return draw(p, size, size, seed=seed, layout=Lo, hair=Hl, trace=trace, base=base)


def stats(img, face_mask):
    """P-R1 self-check: share of the picture's top-3% values that fall in the face (< 5% wanted)"""
    Lm = lum(img.astype(np.float32) / 255 if img.dtype == np.uint8 else img)
    thr = np.quantile(Lm, .97)
    top = Lm >= thr
    return float((top & (face_mask > .5)).sum() / max(1, top.sum()))
