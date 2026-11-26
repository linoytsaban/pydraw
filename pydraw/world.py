"""World lane (wave 13): settings with structure and light words that are not colours.

rows        a field-of-rows generator for ANY crop (lavender, wheat, sunflower, tulip, corn, vineyard, tea, rice,
            rapeseed ...): rows converge on one vanishing point at the horizon, each row is a ridge lit on its sun side
            with a dark furrow between, near rows break into countable plants (lavender bushes with spikes, wheat ears,
            sunflower heads, tulip stripes), far rows merge into one hazed colour. Triggered by "lavender field",
            "field of wheat", "cornfield", "vineyard", "rice paddy", "tea plantation", "tulip farm"...
lightwords  "blue hour" = deep cobalt dusk with lit windows (time night + scene bluehour), "golden hour" / "magic hour"
            = low warm sun (time sunset); the colour word is removed from the noun it attached to (critic4 L7: a BLUE
            cabin at noon)
Knobs (PYDRAW_EXP): rows=0, lightwords=0; world=0 turns all of them off.
"""
import math
import os
import re

_EXP = dict(kv.split("=") for kv in os.environ.get("PYDRAW_EXP", "").split(",") if "=" in kv)


def on(name):
    return _EXP.get("world", "1") != "0" and _EXP.get(name, "1") != "0"


# ------------------------------------------------------------------ crop table
# plant / dark / light: the row ridge ramp; gap: the furrow; fill: share of the row period that is plant;
# style: how near rows break into plants
CROPS = {
    "lavender": dict(plant=(146, 112, 200), dark=(98, 72, 150), light=(190, 164, 232), gap=(92, 120, 62), fill=.64,
                     style="bush", far=(140, 118, 186)),
    "wheat": dict(plant=(222, 182, 92), dark=(178, 134, 60), light=(246, 220, 140), gap=(160, 120, 58), fill=.86,
                  style="ears", far=(226, 196, 120)),
    "rapeseed": dict(plant=(240, 214, 50), dark=(170, 160, 40), light=(252, 238, 120), gap=(100, 130, 50), fill=.86,
                     style="ears", far=(232, 214, 90)),
    "sunflower": dict(plant=(70, 130, 52), dark=(44, 92, 40), light=(110, 168, 70), gap=(96, 84, 50), fill=.8,
                      style="heads", far=(196, 176, 60), head=(250, 196, 36)),
    "tulip": dict(plant=(70, 140, 56), dark=(46, 100, 42), light=(110, 170, 70), gap=(70, 120, 52), fill=.7,
                  style="stripes", far=None),
    "corn": dict(plant=(96, 150, 60), dark=(56, 104, 44), light=(150, 190, 84), gap=(120, 96, 60), fill=.78,
                 style="leaves", far=(110, 150, 70)),
    "vine": dict(plant=(84, 132, 56), dark=(52, 92, 42), light=(132, 172, 80), gap=(150, 116, 80), fill=.5,
                 style="vine", far=(106, 136, 76)),
    "tea": dict(plant=(72, 148, 70), dark=(44, 104, 52), light=(118, 186, 96), gap=(58, 92, 50), fill=.78,
                style="bush", far=(90, 150, 84)),
    "rice": dict(plant=(110, 178, 80), dark=(70, 132, 60), light=(160, 210, 110), gap=None, fill=.42,
                 style="shoots", far=(130, 180, 110)),
    "cabbage": dict(plant=(120, 170, 110), dark=(70, 120, 80), light=(176, 210, 150), gap=(110, 84, 56), fill=.55,
                    style="bush", far=(120, 150, 96)),
    "strawberry": dict(plant=(60, 130, 56), dark=(40, 92, 42), light=(100, 164, 70), gap=(130, 100, 70), fill=.6,
                       style="bush", far=(90, 130, 70), dots=(220, 40, 50)),
}
CROP_WORDS = {"lavender": "lavender", "wheat": "wheat", "barley": "wheat", "rye": "wheat", "oats": "wheat",
              "oat": "wheat", "grain": "wheat", "rapeseed": "rapeseed", "canola": "rapeseed", "mustard": "rapeseed",
              "sunflower": "sunflower", "sunflowers": "sunflower", "tulip": "tulip", "tulips": "tulip",
              "corn": "corn", "maize": "corn", "vine": "vine", "vines": "vine", "grape": "vine", "grapes": "vine",
              "tea": "tea", "rice": "rice", "cabbage": "cabbage", "cabbages": "cabbage", "lettuce": "cabbage",
              "strawberry": "strawberry", "strawberries": "strawberry"}
FIELD_HEADS = r"(?:field|fields|farm|farms|meadow|meadows|rows|row|patch|plantation|plantations|terraces|paddy|paddies|hills?)"
WHOLE = {"cornfield": "corn", "cornfields": "corn", "wheatfield": "wheat", "wheatfields": "wheat", "vineyard": "vine",
         "vineyards": "vine", "paddy": "rice", "paddies": "rice", "winery": "vine"}


def find_crop(text):
    t = text.lower()
    for w, c in WHOLE.items():
        if re.search(r"\b%s\b" % w, t):
            if c == "rice" and not re.search(r"\brice\b|\bterrace", t) and w.startswith("padd"):
                return c   # "a paddy field" is rice too
            return c
    m = re.search(r"\b(%s)\s+%s\b" % ("|".join(sorted(CROP_WORDS, key=len, reverse=True)), FIELD_HEADS), t)
    if m:
        return CROP_WORDS[m.group(1)]
    m = re.search(r"\b(?:field|fields|rows|sea|carpet|acres)\s+of\s+(?:\w+\s+)?(%s)\b" % "|".join(
        sorted(CROP_WORDS, key=len, reverse=True)), t)
    if m:
        return CROP_WORDS[m.group(1)]
    return None


# ------------------------------------------------------------------ pre-layout scene rules
def pre(scene, trace):
    """called at the start of layout (stage.pre): crops and light words adjust the scene before anything is placed"""
    text = (scene.get("text") or "").lower()
    if not text:
        return
    if on("lightwords"):
        _light_words(scene, text, trace)
    if on("scalewords"):
        _scale_words(scene, text, trace)
    if on("rows"):
        c = find_crop(text)
        if c:
            scene["crop"] = c
            if scene.get("place") in (None, "sky", "field", "farm", "park", "savanna"):
                if scene.get("place") not in ("farm", "field"):
                    trace.append("world: crop field -> place field (was %s)" % scene.get("place"))
                    scene["place"] = "field"
            # the rows are drawn by the setting: the flower-field scatter and "a field of sunflowers" flowers are not
            fc = scene.pop("flower_field", None)
            if fc and c == "tulip":
                scene["crop_color"] = fc
            words = {w for w, cc in CROP_WORDS.items() if cc == c} | {c}
            keep = []
            for e in scene.get("entities", []):
                w = (e.get("word") or e["concept"]).split()[-1]
                if (w in words or (c in ("sunflower", "tulip") and e["concept"] == "flower")) and not e.get("count_explicit") \
                        and not any(e is scene["entities"][s] or e is scene["entities"][o] for s, r, o in scene.get("relations", [])
                                    if r not in ("in", "near")):
                    trace.append("world: '%s' is the crop of the field (rows), not a standing object" % w)
                    continue
                keep.append(e)
            if len(keep) != len(scene.get("entities", [])):
                _reindex(scene, keep)
            trace.append("world: %s field -> receding crop rows" % c)


def _reindex(scene, keep):
    old = scene["entities"]
    idx = {id(e): i for i, e in enumerate(keep)}
    rel = []
    for s, r, o in scene.get("relations", []):
        a, b = old[s] if s < len(old) else None, old[o] if o < len(old) else None
        if a is not None and b is not None and id(a) in idx and id(b) in idx:
            rel.append((idx[id(a)], r, idx[id(b)]))
    scene["entities"] = keep
    scene["relations"] = rel


TOWER = r"\b(?:towering|towers|tower|looming|looms|loom|rising|rises|soaring|soars)\s+(?:high\s+|far\s+)?(?:over|above)\b"
DWARF = r"\bdwarf(?:s|ing)\b"
DWARFED = r"\b(?:dwarfed|overshadowed)\s+by\b"


def _word_at(text, e):
    for w in (e.get("word"), e["concept"]):
        if not w:
            continue
        m = re.search(r"\b%s(?:s|es)?\b" % re.escape(w.split()[-1]), text)
        if m:
            return m.start()
    return None


def _scale_words(scene, text, trace):
    """rule (scalewords): "A towering / looming over B", "A dwarfing B", "B dwarfed by A" = A stands BESIDE B (not on
    top of it, which is what 'over' parsed to) and is at least ~2.4x B's height; both keep that scale through the
    layout's size compression"""
    ents = scene.get("entities", [])
    if len(ents) < 2:
        return
    for pat, big_first in ((TOWER, True), (DWARF, True), (DWARFED, False)):
        m = re.search(pat, text)
        if not m:
            continue
        pos = [(_word_at(text, e), i) for i, e in enumerate(ents)]
        before = [(p, i) for p, i in pos if p is not None and p < m.start()]
        after = [(p, i) for p, i in pos if p is not None and p > m.end() - 1]
        if before and after:
            a, b = max(before)[1], min(after)[1]
        elif len(ents) == 2:
            a, b = 0, 1   # the noun was renamed (boat -> rowboat, tree -> oak): entities keep their text order
        else:
            continue
        big, small = (a, b) if big_first else (b, a)
        rel = []
        for s, r, o in scene.get("relations", []):
            if {s, o} == {a, b} and r in ("above", "on", "over"):
                continue
            rel.append((s, r, o))
        scene["relations"] = rel
        eb, es = ents[big], ents[small]
        for e in (eb, es):
            e["attrs"] = dict(e.get("attrs") or {}, fixed_scale=True)
        from .registry import CONCEPTS
        from .layout import RANK
        rb = RANK.get(CONCEPTS.get(eb["concept"], {}).get("row"), 0)
        rs = RANK.get(CONCEPTS.get(es["concept"], {}).get("row"), 0)
        if rs > rb and not es.get("depth"):
            # (no relation: next_to would pull the pair back to the small thing's back-row depth; instead the small
            # thing steps forward to stand roughly level with the big one)
            es["depth"] = "near"
        hb = CONCEPTS.get(eb["concept"], {}).get("height", 1.0) * (eb.get("size") or 1.0)
        hs = CONCEPTS.get(es["concept"], {}).get("height", 1.0) * (es.get("size") or 1.0)
        if hb < 2.4 * hs:
            eb["size"] = (eb.get("size") or 1.0) * 2.4 * hs / max(1e-6, hb)
        trace.append("world: %s towers over %s (beside it, %.1fx its height)" % (eb["concept"], es["concept"],
                     max(hb, 2.4 * hs) / max(1e-6, hs)))
        return


def _light_words(scene, text, trace):
    """rule (lightwords): a named hour is a light state, not a colour for the next noun"""
    hit = None
    if re.search(r"\bblue hour\b", text):
        scene["time"], scene["bluehour"], hit = "night", True, "blue"
        trace.append("world: blue hour -> deep blue dusk, windows lit (time night)")
    elif re.search(r"\b(golden|magic) hour\b", text):
        scene["time"], hit = "sunset", re.search(r"\b(golden|magic) hour\b", text).group(1)
        trace.append("world: %s hour -> low warm sun (time sunset)" % hit)
    if hit:
        n_all = len(re.findall(r"\b%s\b" % hit, text))
        n_hour = len(re.findall(r"\b%s hour\b" % hit, text))
        if n_all == n_hour:
            for e in scene.get("entities", []):
                if e.get("color") in (hit, "gold" if hit == "golden" else hit):
                    e["color"] = None
                    e["color_explicit"] = False
                    trace.append("world: '%s hour' is not the colour of the %s" % (hit, e["concept"]))


# ------------------------------------------------------------------ the rows
def _mix(a, b, t):
    t = max(0.0, min(1.0, t))
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)


def _sc(c, k):
    return (min(255, c[0] * k), min(255, c[1] * k), min(255, c[2] * k))


def _h(*a):
    v = math.sin(sum(x * k for x, k in zip(a, (12.9898, 78.233, 37.719)))) * 43758.5453
    return v - math.floor(v)


TULIP_COLS = [(226, 52, 60), (250, 204, 52), (240, 120, 168), (248, 244, 236), (244, 128, 40), (150, 76, 190)]


def crop_rows(cv, ctx, scene, rng, trace, y_top=None):
    """rule (rows): the ground from the horizon to the viewer is crop rows converging on one vanishing point"""
    crop = scene.get("crop")
    spec = CROPS.get(crop)
    if spec is None:
        return False
    from .scenes import sky_at
    W, H, y0, L = cv.w, cv.h, ctx.y0, ctx.L
    u = H / 128.0
    yt = int(y0 + 1 if y_top is None else y_top)
    hz = ctx.haze_color
    sxl = 1 if ctx.sun[0] >= W / 2 else -1
    # vanishing point: on the horizon, off-centre (rows sweep diagonally, which reads as depth)
    vx = W * (.5 + (.18 + .2 * rng.random()) * (1 if rng.random() < .5 else -1))
    Pn = (8.5 if spec["style"] not in ("ears",) else 7.0) * u * (1.25 if crop == "vine" else 1.0)   # row period at the bottom edge
    D = H - y0
    bl = .16 if spec["style"] in ("bush", "vine") else .1        # plant length along the row (depth units)
    G = L.ground
    if spec["gap"] is None:   # rice: the furrows are flooded and mirror the sky
        gapc = lambda y: _mix(sky_at(scene, max(0, y0 - (y - y0) * .8), y0), (90, 110, 120), .3)
    else:
        gapc = lambda y: spec["gap"]
    keep = getattr(cv, "tex_keep", None)
    if keep is None:
        keep = cv.tex_keep = set()
    tcol = None
    if crop == "tulip":
        from .understanding import COLORS
        cc = scene.get("crop_color")
        tcol = [COLORS[cc]] if cc in COLORS else TULIP_COLS
    sprites = []
    for y in range(max(yt, int(y0) + 1), H):
        dy = y + .5 - y0
        t = dy / D                         # 0 at the horizon .. 1 at the bottom edge
        P = Pn * t                         # the row period on this scanline (px)
        haze = max(0.0, .3 * (1 - t / .4)) if t < .4 else 0.0
        depth = 1.0 / t                    # 1 at the bottom .. large at the horizon
        row = cv.px[y]
        far = spec["far"] or _mix(spec["plant"], tcol[0] if tcol else spec["plant"], .5)
        for x in range(W):
            if cv.ids[y][x]:
                continue
            Xw = (x + .5 - vx) / t          # lateral position at the bottom-edge scale
            r = Xw / Pn
            idx = math.floor(r)
            p = r - idx
            if P < 2.2:
                # far: rows merge into one colour (plant + a little furrow), banded by distance, hazed
                # (the furrows hide behind the plants at a grazing angle: the far field is the crop's own colour)
                c = _mix(far, gapc(y), (1 - spec["fill"]) * .25)
                if P > 1.4 and p >= spec["fill"]:
                    c = _sc(c, .9)   # the first furrows appear as thin darker lines
            elif p >= spec["fill"]:
                c = gapc(y)
                if P > 6 and spec["gap"] is not None:
                    c = _sc(c, .84)   # the furrow floor is in the plants' shade
            else:
                q = p / spec["fill"]          # across the row, 0..1 (left -> right edge)
                base = spec["plant"]
                if tcol is not None:
                    base = tcol[idx % len(tcol)]
                # plant segmentation along the row (near rows only)
                seg = (depth / bl + idx * .37)
                f = seg - math.floor(seg)
                if spec["style"] in ("bush", "vine") and P > 4.5:
                    end = .1 + .32 * (2 * q - 1) ** 2      # rounded bush ends
                    if f < end:
                        row[x][0], row[x][1], row[x][2] = G(_mix(_sc(gapc(y), .8), hz, haze))
                        continue
                lit_side = q > .62 if sxl > 0 else q < .38
                dark_side = q < .22 if sxl > 0 else q > .78
                if spec["style"] in ("bush", "vine") and P > 4.5 and f < end + .14:
                    dark_side = True               # the near (lower) end of a bush is in its own shadow
                if dark_side:
                    c = spec["dark"] if tcol is None else _sc(base, .7)
                elif lit_side:
                    c = spec["light"] if tcol is None else _mix(base, (255, 250, 230), .3)
                else:
                    c = base
            c = _mix(c, hz, haze)
            row[x][0], row[x][1], row[x][2] = G(c)
        # near-row detail sprites, collected per scanline (drawn after the rows so they overlap the row edges)
        if P >= 4.5:
            density = {"bush": .07, "ears": .06, "leaves": .05, "shoots": .1, "stripes": .0, "heads": .0, "vine": .03}[spec["style"]]
            for x in range(W):
                if density and _h(x, y, 3) < density and not cv.ids[y][x]:
                    Xw = (x + .5 - vx) / t
                    p = Xw / Pn - math.floor(Xw / Pn)
                    if p < spec["fill"] * .92:
                        sprites.append((y, x, t))
    _details(cv, spec, sprites, u, sxl, keep, G)
    if spec["style"] in ("heads", "vine", "stripes"):
        _row_things(cv, ctx, spec, crop, vx, Pn, bl, D, u, keep, G, tcol)
    ctx.planes = {"far": (y0, y0 + D * .25), "mid": (y0 + D * .25, y0 + D * .6), "near": (y0 + D * .6, H)}
    trace.append("world: %s rows to a vanishing point at x=%d" % (crop, vx))
    return True


def _put(cv, y, x, c, keep):
    y, x = int(y), int(x)
    if 0 <= y < cv.h and 0 <= x < cv.w and not cv.ids[y][x]:
        p = cv.px[y][x]
        p[0], p[1], p[2] = c
        keep.add((y, x))


def _details(cv, spec, sprites, u, sxl, keep, G):
    st = spec["style"]
    for y, x, t in sprites:
        ln = max(2, int(round((1.2 + 2.2 * t) * u)))
        if st == "bush":
            # lavender / tea: short upright flower spikes, lit tip
            for k in range(ln):
                _put(cv, y - k, x, G(spec["light"] if k >= ln - 1 else spec["plant"]), keep)
            _put(cv, y + 1, x, G(spec["dark"]), keep)
            if spec.get("dots") and _h(x, y) < .4:
                _put(cv, y, x + 1, G(spec["dots"]), keep)
        elif st == "ears":
            # wheat: an ear = a light stroke on a dark stalk, leaning with the wind
            for k in range(ln):
                _put(cv, y - k, x + (k * sxl) // 3, G(spec["light"] if k >= ln // 2 else spec["dark"]), keep)
        elif st == "leaves":
            for k in range(ln):
                _put(cv, y - k, x + (k if _h(x, y) < .5 else -k) // 2, G(spec["light"]), keep)
        elif st == "shoots":
            for k in range(max(2, ln - 1)):
                _put(cv, y - k, x, G(spec["light"] if k else spec["dark"]), keep)
        elif st == "vine":
            _put(cv, y, x, G(spec["light"]), keep)
            _put(cv, y - 1, x + 1, G(spec["light"]), keep)


def _row_things(cv, ctx, spec, crop, vx, Pn, bl, D, u, keep, G, tcol):
    """things standing in the rows at regular steps, projected and drawn far to near: sunflower heads, vine posts,
    tulip heads"""
    W, H, y0 = cv.w, cv.h, ctx.y0
    sxl = 1 if ctx.sun[0] >= W / 2 else -1
    items = []
    n_rows = int(W / (Pn * .02)) + 4
    j = 0
    while True:
        depth = 1 + j * (bl * (1.0 if crop != "sunflower" else .7))
        t = 1.0 / depth
        if Pn * t < 3.0:
            break
        y = y0 + t * D
        lo = math.floor((0 - vx) / t / Pn) - 1
        hi = math.ceil((W - vx) / t / Pn) + 1
        for idx in range(lo, hi + 1):
            q = .5 + (_h(idx, j) - .5) * .4
            x = vx + (idx + q * spec["fill"]) * Pn * t
            items.append((y, x, t, idx, j))
        j += 1
        if j > 400:
            break
    items.sort()
    for y, x, t, idx, j in items:
        if crop == "sunflower":
            r = max(1.0, 1.9 * u * t * 1.6)
            cy = y - r * 1.4
            hc = spec["head"]
            for dy in range(-int(r) - 1, int(r) + 2):
                for dx in range(-int(r) - 1, int(r) + 2):
                    d = math.hypot(dx, dy)
                    if d > r + .3:
                        continue
                    if d < r * .45:
                        c = (96, 58, 28) if (dx * sxl + dy) < 0 or r < 2 else (66, 40, 22)
                    else:
                        c = hc if (dx * sxl - dy) >= -r * .3 else _sc(hc, .78)
                    _put(cv, cy + dy, x + dx, G(c), keep)
        elif crop == "vine" and j % 3 == 0:
            ph = max(2, int(4 * u * t * 1.6))
            for k in range(ph):
                _put(cv, y - k, x, G((110, 84, 60)), keep)
        elif crop == "tulip":
            r = max(1, int(round(1.1 * u * t * 1.5)))
            base = tcol[idx % len(tcol)]
            for k in range(r + 1):
                for dx in range(-r // 2 - (k > 0), r // 2 + 1 + (k > 0)):
                    _put(cv, y - k - 1, x + dx, G(base if dx * sxl >= 0 else _sc(base, .8)), keep)
