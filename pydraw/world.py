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
    if on("settings2"):
        _settings(scene, text, trace)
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


def _settings(scene, text, trace):
    """rule (settings2): named places with structure the generic backgrounds lack"""
    place = scene.get("place")
    if re.search(r"\b(canyon|canyons|gorge|ravine)\b", text) and place in (None, "desert", "mountains", "field", "sky"):
        scene["place"], scene["setting2"] = "desert", "canyon"
        trace.append("world: canyon -> walls with strata (place desert)")
    elif re.search(r"\b(market|marketplace|bazaar|souk|farmers market|flea market|market stalls?)\b", text) and \
            place in (None, "street", "field", "farm", "park", "water", "beach"):
        scene["setting2"] = "market"
        scene["market_fish"] = bool(re.search(r"\bfish\b", text))
        scene["market_flower"] = bool(re.search(r"\bflowers?\b", text))
        if place in ("water", "beach") or re.search(r"\b(harbou?r|port|quay|wharf|docks?)\b", text):
            scene["market_quay"] = True
        scene["place"] = "street"
        trace.append("world: market -> a square with awninged stalls on cobbles")
    elif re.search(r"\b(cobble|cobbled|cobblestone|cobblestones|piazza|plaza|town square|village square|old town)\b", text) \
            and place in (None, "street", "field"):
        scene["place"], scene["setting2"] = "street", "square"
        trace.append("world: cobbled square / old town -> facades + cobbles")
    shop_kind = find_shop(text) if not scene.get("setting2") else None
    if shop_kind and place in (None, "room", "studio", "street", "cafe", "library", "kitchen", "table", "field", "supermarket") and \
            not re.search(r"\b(outside|in front of|front of|window display|storefront|shopfront)\b", text):
        scene["place"], scene["setting2"], scene["shop"] = "room", "shop", shop_kind
        trace.append("world: %s interior -> shelves of goods" % shop_kind)
        ents = scene.get("entities", [])
        # the shop itself and its shelves are the setting, not objects standing in it
        keep = [e for e in ents if not re.search(r"\b(?:%s)\b" % SHOPS[shop_kind][0], (e.get("word") or e["concept"]))
                and not re.search(r"\b(?:shelf|shelves|shelving)\b", (e.get("word") or ""))]
        if len(keep) != len(ents):
            _reindex(scene, keep)
    if scene.get("setting2") in ("square", "market"):
        ents = scene.get("entities", [])
        keep = [e for e in ents if (e.get("word") or "").split()[-1:] not in (["cobblestones"], ["cobblestone"], ["cobbles"])
                or e.get("count_explicit")]
        if len(keep) != len(ents):
            _reindex(scene, keep)
            trace.append("world: the cobblestones are the ground, not an object")
    elif re.search(r"\b(rooftop|roof garden|roof terrace|roof-top)\b", text):
        scene["place"] = "rooftop"
        if re.search(r"\b(garden|gardens|plants|flowers|planters|greenhouse|herbs|vegetables)\b", text):
            scene["setting2"] = "roofgarden"
        trace.append("world: rooftop%s" % (" garden -> planters" if scene.get("setting2") else ""))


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


STRATA = [(196, 94, 58), (224, 140, 82), (184, 82, 56), (234, 170, 112), (168, 76, 58), (212, 118, 70), (226, 154, 98)]


def canyon(cv, ctx, scene, rng, trace):
    """rule (settings2, canyon): you stand on the canyon floor - two layered rock walls rise on both sides and
    recede to one vanishing point; their faces are striped with strata (each band a flat colour, a dark ledge line
    under it, a lit lip on top on the sunny wall), the sun-side wall is warm and lit, the other in cool violet shade;
    the rim is a stepped mesa line; far walls and buttes close the view in the haze; the floor is a sandy wash"""
    from .scenes import draw_sky, sky_at
    draw_sky(cv, ctx, scene, rng, trace)
    W, H, y0, L = cv.w, cv.h, ctx.y0, ctx.L
    u = H / 128.0
    hz = ctx.haze_color
    keep = getattr(cv, "tex_keep", None)
    if keep is None:
        keep = cv.tex_keep = set()
    vx = W * (.5 + rng.uniform(-.12, .12))
    sun_right = ctx.sun[0] >= W / 2
    G = L.ground
    # far buttes on the horizon (one hazed flat-topped layer)
    x = -W * .05
    while x < W * 1.05:
        bw = W * rng.uniform(.08, .2)
        bh = H * rng.uniform(.04, .11)
        c = G(_mix((190, 110, 80), hz, .55))
        cv.poly([(x, y0 + 1), (x + bw * .12, y0 - bh), (x + bw * .88, y0 - bh), (x + bw, y0 + 1)], c)
        x += bw * rng.uniform(.9, 1.6)
    # canyon floor
    for y in range(int(y0) + 1, H):
        t = (y - y0) / (H - y0)
        row = cv.px[y]
        for xx in range(W):
            c = _mix((224, 178, 128), (196, 140, 92), t * .7)
            c = _mix(c, hz, max(0.0, .35 * (1 - t / .35)))
            p = row[xx]
            p[0], p[1], p[2] = G(c)
    gap = W * rng.uniform(.035, .06)           # half-width of the canyon at the horizon
    for side in (-1, 1):
        lit = (side > 0) != sun_right          # the wall on the left faces right (lit when the sun is right)
        x_far = vx + side * gap
        x_near = W * (.5 + side * rng.uniform(.62, .8))   # where the floor line leaves the frame (beyond the edge)
        top_far = y0 - H * rng.uniform(.14, .22)
        top_near = H * rng.uniform(.1, .24)
        # rule: the wall is a run of buttresses - each column has its own rim height (a stepped mesa line), and where a
        # column stands proud of the next one, its end facet faces the viewer (a strip of another tone)
        steps = []
        xx = 0.0
        while xx < 1.0:
            seg = rng.uniform(.07, .17)
            steps.append((xx, xx + seg, rng.uniform(-.22, .1)))   # rim offset as a share of the wall height
            xx += seg
        seed = rng.randint(0, 9999)
        bands = []
        s = 0.0
        k = 0
        j = rng.randrange(len(STRATA))
        while s < 1.5:
            th = rng.uniform(.1, .26)
            j = (j + rng.choice((1, 2, 3))) % len(STRATA)
            bands.append((s, s + th, STRATA[j], k % 2 == 0))
            s += th
            k += 1
        for y in range(0, H):
            row = cv.px[y]
            for xi in range(W):
                if cv.ids[y][xi]:
                    continue
                # position across the wall: f = 0 at the far end, 1 at the near edge
                f = (xi - x_far) / (x_near - x_far)
                if f < 0:
                    continue
                yf = y0 + (H * 1.15 - y0) * f            # floor contact line
                yt0 = top_far + (top_near - top_far) * f  # rim line before the steps
                col = next((st for st in steps if st[0] <= f < st[1]), steps[-1])
                yt = yt0 - col[2] * (yf - yt0)
                if y < yt or y > yf:
                    continue
                sv = (yf - y) / max(1.0, yf - yt0)      # height on the wall in world units (strata stay level)
                # the end facet of a column that stands proud of its nearer neighbour
                nxt = next((st for st in steps if st[0] > col[0]), None)
                fw = (1.2 + 3.5 * f) * u / abs(x_near - x_far)
                facet = nxt is not None and col[1] - f < fw and col[2] > nxt[2]
                band = next((bd for bd in bands if bd[0] <= sv < bd[1]), bands[-1])
                c = band[2]
                pos = (sv - band[0]) / max(1e-6, band[1] - band[0])
                hpx = (band[1] - band[0]) * (yf - yt0)  # band height in pixels here
                if band[3] and hpx > 4 and pos < 1.0 / hpx:
                    c = _sc(c, .7)                       # ledge shadow line at the band's foot
                elif band[3] and lit and hpx > 4 and pos > 1 - 1.0 / hpx:
                    c = _mix(c, (255, 226, 170), .35)    # lit lip on the band's top
                # desert varnish: dark vertical streaks hanging from ledges
                col_h = _h(int(xi / max(1, u)), seed)
                if col_h < .12 and pos > .35:
                    c = _sc(c, .82)
                if facet:
                    c = _sc(c, .8) if lit else _mix(c, (255, 200, 150), .18)
                elif y < yt + max(1, u * .8) and lit:
                    c = _mix(c, (255, 236, 190), .45)    # the rim edge catches the light
                if lit:
                    c = (c[0] * 1.04, c[1] * .98, c[2] * .9)
                else:
                    c = (c[0] * .6, c[1] * .52, c[2] * .72 + 18)
                c = _mix(c, hz, max(0.0, .45 * (1 - f / .45)))
                p = row[xi]
                p[0], p[1], p[2] = G(c)
        # a talus of boulders along the wall's foot (near half only)
        for b in range(7):
            f = rng.uniform(.35, 1.0)
            bx = x_far + (x_near - x_far) * f - side * rng.uniform(0, 6) * u * f
            by = y0 + (H * 1.15 - y0) * f
            if by > H + 3:
                continue
            r = (1.2 + 2.4 * rng.random()) * u * f
            rc = STRATA[b % len(STRATA)]
            for dy in range(-int(r) - 1, 1):
                for dx in range(-int(r * 1.3) - 1, int(r * 1.3) + 2):
                    if (dx / 1.3) ** 2 + dy * dy > r * r:
                        continue
                    lt = (dx * (1 if sun_right else -1) - dy) > r * .5
                    c = _mix(rc, (255, 230, 180), .25) if lt else _sc(rc, .72)
                    _put(cv, by + dy, bx + dx, G(c), keep)
    ctx.planes = {"far": (y0 - H * .1, y0 + 2), "mid": (y0, y0 + (H - y0) * .5), "near": (y0 + (H - y0) * .5, H)}
    trace.append("world: canyon -> stratified walls to a vanishing point, sunny wall lit, far buttes, sandy wash")


FACADES = [(232, 196, 150), (214, 140, 110), (236, 216, 170), (180, 196, 204), (226, 170, 120), (200, 172, 196),
           (240, 226, 200), (170, 190, 150)]
ROOFS = [(150, 70, 52), (120, 64, 54), (96, 86, 96), (170, 96, 64)]
AWNINGS = [((214, 56, 56), (246, 240, 226)), ((52, 120, 190), (246, 240, 226)), ((60, 150, 90), (246, 240, 226)),
           ((236, 178, 48), (190, 70, 40)), ((200, 80, 140), (250, 230, 236)), ((236, 120, 40), (250, 236, 200))]


def cobbles(cv, ctx, y_top, rng, vx=None, base=(150, 140, 128), cw=5.0):
    """rule (cobble): a paved ground of rounded stones laid in rows that recede in perspective - each stone a flat
    tone (three tones mixed), a lit top edge, a dark joint; rows thinner than ~2 px merge into flat bands"""
    W, H, y0, L = cv.w, cv.h, ctx.y0, ctx.L
    u = H / 128.0
    D = H - y0
    vx = W / 2 if vx is None else vx
    dz = .1
    cwb = cw * u                       # stone width at the bottom edge (px)
    gap = _sc(base, .62)
    tones = [base, _sc(base, 1.08), _mix(base, (170, 150, 130), .35), _sc(base, .93)]
    hz = ctx.haze_color
    for y in range(max(int(y_top), int(y0) + 1), H):
        t = (y + .5 - y0) / D
        k = (1 / t - 1) / dz
        kr = math.floor(k)
        rowh = D * (1 / (1 + kr * dz) - 1 / (1 + (kr + 1) * dz))
        fy = k - kr                     # 0 = near (lower) edge of the row .. 1 = far (upper) edge
        haze = max(0.0, .4 * (1 - t / .4))
        row = cv.px[y]
        for x in range(W):
            if cv.ids[y][x]:
                continue
            if rowh < 1.6:
                c = _mix(base, (255, 250, 240), .08 * (1 - t))   # far paving: one flat tone, a faint sheen
            elif rowh < 3.2:
                c = _sc(base, .86) if (fy < 1.0 / rowh and kr % 2 == 0) else base   # every other joint shows
            else:
                Xw = (x + .5 - vx) / t / cwb + .5 * (kr % 2)
                ci = math.floor(Xw)
                fx = Xw - ci
                gx = 1.0 / max(1.0, cwb * t)
                gy = 1.0 / rowh
                if fx < gx or fy < gy or ((fx < 2 * gx or fx > 1 - gx) and (fy < 2 * gy or fy > 1 - gy)):
                    c = gap
                elif fy > 1 - gy:
                    c = _mix(tones[int(_h(ci, kr) * 4)], (255, 246, 226), .3)
                else:
                    c = tones[int(_h(ci, kr) * 4)]
            c = _mix(c, hz, haze)
            p = row[x]
            p[0], p[1], p[2] = L.ground(c)


def _rectp(cv, x0, y0_, x1, y1, c):
    for y in range(max(0, int(y0_)), min(cv.h, int(y1))):
        row = cv.px[y]
        for x in range(max(0, int(x0)), min(cv.w, int(x1))):
            p = row[x]
            p[0], p[1], p[2] = c


def facades(cv, ctx, scene, rng, base_y, hmin=.16, hmax=.3, haze=.15):
    """rule (old town): a row of narrow gabled townhouses along the far side of the square - pastel walls, tiled
    roofs with a dark eave line, windows in a grid (lit at night), shop doors on the ground floor, a lit edge on
    the sun side of every house"""
    W, H, L = cv.w, cv.h, ctx.L
    u = H / 128.0
    night = scene.get("time") == "night"
    sun_right = ctx.sun[0] >= W / 2
    hz = ctx.haze_color
    x = -rng.uniform(0, W * .05)
    while x < W:
        bw = W * rng.uniform(.09, .15)
        bh = H * rng.uniform(hmin, hmax)
        wall = L.ground(_mix(rng.choice(FACADES), hz, haze))
        roof = L.ground(_mix(rng.choice(ROOFS), hz, haze))
        top = base_y - bh
        _rectp(cv, x, top, x + bw, base_y + 1, wall)
        kind = rng.random()
        if kind < .55:   # gable
            cv.poly([(x - u * .5, top + 1), (x + bw / 2, top - bw * .45), (x + bw + u * .5, top + 1)], roof)
        elif kind < .8:  # stepped gable in the wall colour
            sh = bw / 5
            for k in range(3):
                _rectp(cv, x + sh * k, top - sh * (k + 1) * .7, x + bw - sh * k, top + 1, wall)
            _rectp(cv, x, top, x + bw, top + max(1, u * .6), _sc(wall, .8))
        else:            # flat cornice
            _rectp(cv, x - u * .5, top - 1.4 * u, x + bw + u * .5, top, _sc(wall, .78))
        lit_x = x + bw - u if sun_right else x
        _rectp(cv, lit_x, top, lit_x + u, base_y + 1, _mix(wall, (255, 248, 230), .25))
        sh_x = x if sun_right else x + bw - u
        _rectp(cv, sh_x, top, sh_x + u, base_y + 1, _sc(wall, .82))
        # windows: floors of 2-3 windows, shop door + window below
        fl = max(4.5 * u, bh / rng.randint(3, 4))
        nw = 2 if bw < W * .12 else 3
        ww = max(1.2 * u, bw / (nw * 2.4))
        yy = top + fl * .35
        while yy < base_y - fl * 1.1:
            for k in range(nw):
                wx = x + bw * (k + .5) / nw - ww / 2
                litw = night and rng.random() < .6
                wc = (255, 210, 120) if litw else L.ground(_mix((70, 86, 110), hz, haze))
                _rectp(cv, wx, yy, wx + ww, yy + fl * .45, wc)
                _rectp(cv, wx - .5 * u, yy + fl * .45, wx + ww + .5 * u, yy + fl * .45 + max(1, .5 * u), _sc(wall, 1.1))
            yy += fl
        dw = max(2 * u, bw * .26)
        dx = x + bw * rng.uniform(.25, .55)
        _rectp(cv, dx, base_y - fl * .8, dx + dw, base_y + 1, L.ground(_mix((92, 64, 50), hz, haze)) if not night else (230, 170, 90))
        x += bw


def _stall(cv, ctx, scene, x, yb, s, kind, rng, keep, side):
    """one market stall at ground point (x, yb) and scale s (px per unit): a plank counter with goods piled on
    top, two posts and a striped awning with a scalloped edge, shade under the awning"""
    L = ctx.L
    G = L.ground
    u = cv.h / 128.0
    w, h = 26 * s, 24 * s
    x0, x1 = x - w / 2, x + w / 2
    ch = h * .36                       # counter height
    wood = (150, 104, 70)
    # counter front: boards
    _rectp(cv, x0, yb - ch, x1, yb, G(wood))
    for bx in range(int(x0), int(x1), max(3, int(4 * s))):
        _rectp(cv, bx, yb - ch, bx + 1, yb, G(_sc(wood, .72)))
    _rectp(cv, x0 - s, yb - ch - max(1, 1.2 * s), x1 + s, yb - ch, G(_sc(wood, 1.15)))
    # goods: clustered piles on the counter
    gy = yb - ch - max(1, 1.2 * s)
    n = max(3, int(w / max(2.0, 3.2 * s)))
    for k in range(n):
        gx = x0 + (k + .5) * w / n
        if kind == "fish":
            c = rng.choice([(150, 170, 186), (176, 184, 196), (200, 120, 100)])
            for dx in range(-int(1.4 * s) - 1, int(1.4 * s) + 2):
                _put(cv, gy - 1, gx + dx, G(c), keep)
                _put(cv, gy - 2, gx + dx, G(_mix(c, (255, 255, 255), .3)), keep)
        else:
            pal = [(220, 40, 40), (250, 160, 30), (240, 210, 50), (90, 160, 50), (130, 60, 140)] if kind == "produce" else \
                  [(230, 70, 110), (250, 210, 60), (250, 250, 245), (190, 80, 200), (240, 120, 60)]
            c = pal[k % len(pal)]
            r = max(1.0, 1.6 * s)
            for dy in range(-int(r * 1.4) - 1, 1):
                for dx in range(-int(r) - 1, int(r) + 2):
                    if dx * dx + (dy * .9) ** 2 > r * r * 1.3:
                        continue
                    lt = dy < -r * .7 and dx * side <= 0
                    _put(cv, gy + dy, gx + dx, G(_mix(c, (255, 250, 230), .35) if lt else c), keep)
                    if kind == "flowers" and dy == 0 and abs(dx) < r * .5:
                        _put(cv, gy + dy, gx + dx, G((60, 120, 50)), keep)
    # posts
    top = yb - h
    for px in (x0 + s, x1 - 2 * s):
        _rectp(cv, px, top, px + max(1, s), yb - ch, G(_sc(wood, .8)))
    # awning: stripes + scallops, its underside a shadow band
    c1, c2 = AWNINGS[int(_h(x, yb) * len(AWNINGS))]
    aw0, aw1 = x0 - 2 * s, x1 + 2 * s
    ah = h * .22
    sw = max(2, int(3.2 * s))
    for xx in range(int(aw0), int(aw1) + 1):
        st = ((xx - int(aw0)) // sw) % 2
        c = c1 if st == 0 else c2
        slope = (xx - aw0) / max(1, aw1 - aw0)
        y_top = top - ah * .2 - ah * .3 * (1 - slope if side > 0 else slope)
        for yy in range(int(y_top), int(top + ah * .6)):
            _put(cv, yy, xx, G(_mix(c, (255, 248, 230), .2) if yy < y_top + max(1, s) else c), keep)
        ph = (xx - int(aw0)) % sw
        if ph not in (0, sw - 1):
            _put(cv, int(top + ah * .6), xx, G(c), keep)
    for xx in range(int(x0), int(x1)):
        for yy in range(int(top + ah * .6) + 1, int(top + ah * .6 + max(1, 2 * s))):
            p = cv.px[yy][xx] if 0 <= yy < cv.h and 0 <= xx < cv.w else None
            if p is not None and not cv.ids[yy][xx]:
                p[0], p[1], p[2] = p[0] * .7, p[1] * .7, p[2] * .78


def square(cv, ctx, scene, rng, trace):
    """rule (settings2, square / market): an old-town square - a row of townhouses closes the far side, cobbles run
    from it to the viewer; a market adds awninged stalls receding along both sides (leaving the middle free for the
    subjects), bunting strung across; at a harbour the far side is the quay edge, water and boats instead"""
    from .scenes import draw_sky
    draw_sky(cv, ctx, scene, rng, trace)
    W, H, y0, L = cv.w, cv.h, ctx.y0, ctx.L
    u = H / 128.0
    keep = getattr(cv, "tex_keep", None)
    if keep is None:
        keep = cv.tex_keep = set()
    D = H - y0
    vx = W * (.5 + rng.uniform(-.1, .1))
    quay = scene.get("market_quay")
    if quay:
        from .scenes import water_colors, glint
        wf, wn = water_colors(scene)
        yq = y0 + D * .16
        # far shore: low hazed hills with tiny houses
        cv.poly([(0, y0 + 1)] + [(x, y0 - H * (.03 + .02 * math.sin(x / W * 7 + 1))) for x in range(0, W + 4, 4)] + [(W, y0 + 1)],
                L.ground(_mix((96, 120, 110), ctx.haze_color, .5)))
        for y in range(int(y0) + 1, int(yq)):
            row = cv.px[y]
            for x in range(W):
                p = row[x]
                p[0], p[1], p[2] = L.ground(_mix(wf, wn, (y - y0) / max(1, yq - y0)))
        for k in range(int(W / (6 * u))):
            wy = rng.uniform(y0 + 1, yq - 1)
            wx = rng.uniform(0, W)
            for j in range(int(rng.uniform(1.5, 4) * u)):
                _put(cv, wy, wx + j, L.ground(glint(scene)), keep)
        for k in range(rng.randint(2, 4)):   # moored boats beyond the quay
            bx = W * (k + rng.uniform(.2, .8)) / 4
            by = yq - D * rng.uniform(.0, .05)
            s = D * .0045 * (1 + (by - y0) / D)
            hull = L.ground(rng.choice([(190, 60, 50), (60, 90, 150), (236, 232, 220)]))
            cv.poly([(bx - 9 * s * u, by - 3 * s * u), (bx + 9 * s * u, by - 3 * s * u), (bx + 6 * s * u, by), (bx - 6 * s * u, by)], hull)
            _rectp(cv, bx - .4 * u, by - 22 * s * u, bx + .4 * u + 1, by - 3 * s * u, L.ground((90, 70, 54)))
            cv.poly([(bx + u, by - 21 * s * u), (bx + 8 * s * u, by - 5 * s * u), (bx + u, by - 5 * s * u)], L.ground((240, 236, 226)))
        _rectp(cv, 0, yq, W, yq + max(2, 1.6 * u), L.ground((200, 192, 178)))
        _rectp(cv, 0, yq + max(2, 1.6 * u), W, yq + max(3, 2.6 * u), L.ground((120, 112, 104)))
        cobbles(cv, ctx, yq + max(3, 2.6 * u), rng, vx, base=(162, 150, 134))
    else:
        facades(cv, ctx, scene, rng, y0 + 1)
        cobbles(cv, ctx, y0 + 1, rng, vx)
    if scene.get("setting2") == "market":
        kind = "fish" if scene.get("market_fish") else "flowers" if scene.get("market_flower") else "produce"
        stalls = []
        for k in range(6):
            side = -1 if k % 2 == 0 else 1
            t = [.3, .3, .52, .52, .86, .86][k] * rng.uniform(.92, 1.08)
            Xw = side * W * rng.uniform(.36, .5)
            x = vx + Xw * t
            stalls.append((t, x, side))
        for t, x, side in sorted(stalls):
            yb = y0 + D * t
            s = t * u * 1.7
            if x + 13 * s < -2 or x - 13 * s > W + 2:
                continue
            _stall(cv, ctx, scene, x, yb, s, kind, rng, keep, side)
        if not quay:   # bunting across the square
            for k in range(2):
                ya = y0 - H * rng.uniform(.12, .2)
                sag = H * .05
                cols = [(220, 60, 60), (240, 200, 60), (60, 130, 200), (80, 170, 90), (240, 240, 236)]
                n = int(W / (4.5 * u))
                for j in range(n + 1):
                    fx = j / n
                    xx = fx * W
                    yy = ya + sag * 4 * fx * (1 - fx) + k * H * .05
                    for xs_ in range(int(xx), int(xx + W / n) + 1):
                        fx2 = xs_ / W
                        _put(cv, ya + sag * 4 * fx2 * (1 - fx2) + k * H * .05, xs_, (60, 50, 48), keep)
                    if j % 2 == 0:
                        c = L.ground(cols[(j // 2 + k) % len(cols)])
                        fh = int(3.6 * u)
                        for d in range(fh):
                            half = (fh - d) * .45
                            for e in range(-int(half), int(half) + 1):
                                _put(cv, yy + 1 + d, xx + e, c if e <= 0 else _sc(c, .82), keep)
        trace.append("world: %s market -> stalls on both sides%s" % (kind, ", quay and boats" if quay else ", bunting"))
    ctx.planes = {"far": (y0 - H * .3, y0 + 2), "mid": (y0, y0 + D * .5), "near": (y0 + D * .5, H)}
    trace.append("world: square -> townhouses + cobbles" if not quay else "world: quay -> water, boats, cobbled quay")


def _bush(cv, cx, cy, r, base, sun_right, G, keep, flowers=None, seed=0):
    """a foliage mass made of clumps: each clump lit on its top / sun side, dark crescent beneath (pixel-art leaves)"""
    sx = 1 if sun_right else -1
    clumps = []
    n = max(3, int(r / 1.6))
    for k in range(n):
        a = _h(seed, k) * math.pi * 2
        d = r * .55 * math.sqrt(_h(seed, k, 1))
        clumps.append((cx + math.cos(a) * d * 1.2, cy + math.sin(a) * d * .7 - r * .2, r * (.42 + .25 * _h(seed, k, 2))))
    for x0, y0_, rr in sorted(clumps, key=lambda c: c[1]):
        for dy in range(-int(rr) - 1, int(rr) + 2):
            for dx in range(-int(rr) - 1, int(rr) + 2):
                d = math.hypot(dx, dy * 1.1)
                if d > rr:
                    continue
                ang = (dx * sx * .7 - dy) / max(.5, d)
                if d > rr - 1.2 and ang < -.3:
                    c = _sc(base, .68)
                elif ang > .5 and d > rr * .3:
                    c = _mix(base, (250, 246, 190), .3)
                else:
                    c = base
                _put(cv, y0_ + dy, x0 + dx, G(c), keep)
    if flowers:
        for k in range(int(r * .9)):
            a = _h(seed, k, 5) * math.pi * 2
            d = r * .8 * math.sqrt(_h(seed, k, 6))
            fx, fy = cx + math.cos(a) * d * 1.2, cy + math.sin(a) * d * .6 - r * .35
            c = flowers[k % len(flowers)]
            _put(cv, fy, fx, G(c), keep)
            _put(cv, fy, fx + 1, G(_sc(c, .8)), keep)


def deck(cv, ctx, y_top, rng, base=(176, 128, 86), Pn=None):
    """rule (deck): a wooden deck = boards running away from the viewer to the vanishing point, each board its own
    flat tone, 1px dark seams, staggered butt joints in depth, far boards merging into one tone"""
    W, H, y0, L = cv.w, cv.h, ctx.y0, ctx.L
    u = H / 128.0
    D = H - y0
    vx = W * (.5 + rng.uniform(-.15, .15))
    Pn = Pn or 9 * u
    tones = [base, _sc(base, 1.08), _sc(base, .93), _mix(base, (200, 170, 130), .3)]
    for y in range(max(int(y_top), int(y0) + 1), H):
        t = (y + .5 - y0) / D
        P = Pn * t
        depth = 1 / t
        row = cv.px[y]
        for x in range(W):
            if cv.ids[y][x]:
                continue
            r = (x + .5 - vx) / t / Pn
            i = math.floor(r)
            f = r - i
            if P < 2.5:
                c = base
            elif f < 1.0 / P:
                c = _sc(base, .62)
            else:
                seg = depth / .5 + _h(i) * 3
                if seg - math.floor(seg) < .03 * P / 3:
                    c = _sc(base, .7)
                else:
                    c = tones[int(_h(i, math.floor(seg)) * 4)]
                    if f < 2.0 / P and P > 5:
                        c = _mix(c, (255, 240, 210), .2)   # board edge catches the light
            c = _mix(c, ctx.haze_color, max(0.0, .3 * (1 - t / .4)))
            p = row[x]
            p[0], p[1], p[2] = L.ground(c)


def roof_garden(cv, ctx, scene, rng, trace):
    """rule (settings2, roof garden): raised wooden planters full of leafy clumps and flowers line the parapet, two
    big ones frame the near corners, string lights sag across at dusk / night - the middle stays clear"""
    W, H, y0, L = cv.w, cv.h, ctx.y0, ctx.L
    u = H / 128.0
    G = L.ground
    keep = getattr(cv, "tex_keep", None)
    if keep is None:
        keep = cv.tex_keep = set()
    sun_right = ctx.sun[0] >= W / 2
    wood = (156, 108, 70)
    greens = [(70, 140, 60), (90, 156, 70), (60, 120, 70)]
    deck(cv, ctx, y0 + 1, rng)
    fl = [(236, 80, 90), (250, 210, 70), (246, 246, 240), (190, 100, 210), (250, 140, 60)]
    # far row along the parapet
    x = rng.uniform(0, W * .08)
    k = 0
    while x < W:
        pw = W * rng.uniform(.14, .22)
        if not (W * .38 < x + pw / 2 < W * .62):
            ph = 4 * u
            yb = y0 + 2 * u
            _rectp(cv, x, yb - ph, x + pw, yb, G(wood))
            _rectp(cv, x, yb - ph, x + pw, yb - ph + max(1, .7 * u), G(_sc(wood, 1.2)))
            for bx in range(int(x), int(x + pw), max(3, int(4 * u))):
                _rectp(cv, bx, yb - ph + 1, bx + 1, yb, G(_sc(wood, .75)))
            for j in range(max(1, int(pw / (6 * u)))):
                _bush(cv, x + (j + .5) * pw / max(1, int(pw / (6 * u))), yb - ph - 1.5 * u, 3.4 * u, greens[(j + k) % 3],
                      sun_right, G, keep, fl if (j + k) % 2 == 0 else None, seed=k * 31 + j)
        x += pw + W * rng.uniform(.04, .1)
        k += 1
    # near corner planters (cropped by the frame)
    for side in (-1, 1):
        cx = W * (.5 + side * .42)
        yb = H + 2 * u
        pw, ph = W * .3, H * .14
        x0 = cx - pw / 2
        _rectp(cv, x0, yb - ph, x0 + pw, yb, G(wood))
        _rectp(cv, x0, yb - ph, x0 + pw, yb - ph + max(1, 1.2 * u), G(_sc(wood, 1.2)))
        for bx in range(int(x0), int(x0 + pw), max(4, int(6 * u))):
            _rectp(cv, bx, yb - ph + 2, bx + 1, yb, G(_sc(wood, .72)))
        for j in range(3):
            _bush(cv, x0 + pw * (j + .5) / 3, yb - ph - 4 * u, 8.5 * u, greens[j % 3], sun_right, G, keep,
                  fl if j != 1 else None, seed=side * 7 + j)
    if scene.get("time") in ("sunset", "night"):
        for k in range(2):
            ya, yb_ = y0 - H * rng.uniform(.16, .26), y0 - H * rng.uniform(.16, .26)
            sag = H * .06
            for xx in range(W):
                f = xx / W
                yy = ya + (yb_ - ya) * f + sag * 4 * f * (1 - f) + k * H * .06
                _put(cv, yy, xx, (60, 52, 50), keep)
                if xx % max(4, int(6 * u)) == 0:
                    _put(cv, yy + 1, xx, (255, 226, 140), keep)
                    _put(cv, yy + 2, xx, (255, 240, 190), keep)
    trace.append("world: roof garden -> planters along the parapet, framing planters, %s" %
                 ("string lights" if scene.get("time") in ("sunset", "night") else "no lights by day"))


# ------------------------------------------------------------------ shop interiors
# shop kind -> words that name it, goods on the shelves, wall colour, floor
SHOPS = {
    "bakery": (r"bakery|bakeries|bakehouse|patisserie|boulangerie|bakeshop", "bread", (236, 214, 176), "checker"),
    "florist": (r"florist|flower shop|flower store|flower stall indoors", "flowerpots", (214, 226, 206), "tiles"),
    "toyshop": (r"toy shop|toyshop|toy store|toystore", "toys", (236, 206, 190), "planks"),
    "candy": (r"candy shop|candy store|sweet shop|sweetshop|confectionery|confectioner", "jars", (240, 208, 222), "checker"),
    "pottery": (r"pottery studio|pottery shop|pottery workshop|potter's (?:studio|workshop|shop)|ceramics studio|ceramic studio", "pots", (222, 206, 184), "concrete"),
    "artstudio": (r"art studio|artist's studio|artists studio|artist studio|painter's studio|painting studio|atelier",
                  "canvases", (232, 228, 218), "planks"),
    "apothecary": (r"apothecary|pharmacy|alchemist's|alchemy lab|potion shop|tea shop|teashop|spice shop", "bottles",
                   (200, 186, 150), "planks"),
    "wineshop": (r"wine shop|wine cellar|winery shop|liquor store|pub|tavern", "bottles", (150, 104, 74), "stone"),
    "musicshop": (r"music shop|music store|guitar shop|instrument shop", "guitars", (196, 176, 150), "planks"),
    "bookshop": (r"bookshop|book shop|bookstore|book store|antique shop|antiques shop|curio shop", "books", (176, 140, 100), "planks"),
}
GOODS_PAL = {
    "toys": [(220, 60, 60), (60, 120, 210), (250, 200, 50), (70, 170, 90), (180, 110, 70)],
    "jars": [(240, 90, 120), (250, 200, 60), (120, 200, 90), (150, 110, 220), (250, 150, 60), (90, 200, 220)],
    "pots": [(186, 104, 70), (120, 150, 170), (216, 200, 170), (150, 90, 60), (90, 120, 100)],
    "bottles": [(70, 120, 70), (120, 60, 50), (60, 90, 140), (180, 150, 70), (130, 90, 140)],
    "books": [(120, 42, 40), (42, 62, 104), (52, 92, 62), (156, 116, 52), (92, 62, 42), (204, 186, 146)],
    "flowerpots": [(236, 70, 90), (250, 210, 60), (246, 246, 240), (190, 100, 210), (250, 140, 60)],
}


def find_shop(text):
    for kind, (pat, *_r) in SHOPS.items():
        if re.search(r"\b(?:%s)\b" % pat, text):
            return kind
    return None


def _good(cv, kind, x, yb, sz, k, G, keep, sun_right):
    """one item standing on a shelf at (x, yb), about sz px tall"""
    sx = 1 if sun_right else -1
    pal = GOODS_PAL.get(kind)
    if kind == "bread":
        # a loaf: a domed tan oval, a lit top, two darker score marks; every third one a long baguette
        r = sz * .55
        long_ = k % 3 == 2
        rx = r * (1.8 if long_ else 1.0)
        for dy in range(-int(r) - 1, 1):
            for dx in range(-int(rx) - 1, int(rx) + 2):
                if (dx / max(1, rx)) ** 2 + (dy / max(1, r)) ** 2 > 1:
                    continue
                c = (204, 146, 80)
                if dy < -r * .55:
                    c = (232, 186, 120)
                elif dy > -r * .2:
                    c = (160, 104, 56)
                _put(cv, yb + dy, x + dx, G(c), keep)
        for j in (-1, 1):
            _put(cv, yb - r * .6, x + j * rx * .35, G((150, 96, 50)), keep)
            _put(cv, yb - r * .6 - 1, x + j * rx * .35 + 1, G((150, 96, 50)), keep)
        return rx * 2 + 2
    if kind == "canvases":
        w, h = sz * 1.3, sz * 1.0
        frame = (90, 66, 50)
        top = yb - h
        _rectp(cv, x - w / 2, top, x + w / 2, yb, G(frame))
        sky = [(120, 170, 220), (240, 170, 110), (60, 70, 120), (200, 210, 230)][k % 4]
        land = [(90, 150, 80), (200, 120, 70), (60, 100, 90), (220, 200, 120)][(k + 1) % 4]
        _rectp(cv, x - w / 2 + 1, top + 1, x + w / 2 - 1, top + h * .6, G(sky))
        _rectp(cv, x - w / 2 + 1, top + h * .6, x + w / 2 - 1, yb - 1, G(land))
        _put(cv, top + h * .3, x + w * .15, G((250, 230, 150)), keep)
        return w + 3
    if kind == "guitars":
        c = [(180, 110, 50), (200, 60, 50), (60, 60, 70), (220, 190, 140)][k % 4]
        r = sz * .28
        for cy, rr in ((yb - r, r), (yb - r * 2.3, r * .8)):
            for dy in range(-int(rr) - 1, int(rr) + 2):
                for dx in range(-int(rr) - 1, int(rr) + 2):
                    if dx * dx + dy * dy <= rr * rr:
                        _put(cv, cy + dy, x + dx, G(c if dx * sx <= 0 else _sc(c, .8)), keep)
        _put(cv, yb - r, x, G((40, 30, 30)), keep)
        for t in range(int(sz * .55)):
            _put(cv, yb - r * 3 - t, x, G((90, 60, 40)), keep)
        return r * 2 + 3
    # generic shelf goods: jars, pots, bottles, toys, books, potted flowers
    c = pal[k % len(pal)]
    if kind == "books":
        w = max(1, int(sz * .22))
        h = sz * (.7 + .3 * _h(k, 1))
        _rectp(cv, x, yb - h, x + w, yb, G(c))
        _rectp(cv, x, yb - h, x + w, yb - h + 1, G(_mix(c, (255, 250, 230), .3)))
        return w
    if kind == "bottles":
        w, h = sz * .3, sz * (.75 + .2 * _h(k))
        _rectp(cv, x - w / 2, yb - h * .65, x + w / 2, yb, G(c))
        _rectp(cv, x - w / 5, yb - h, x + w / 5 + 1, yb - h * .65, G(c))
        _put(cv, yb - h * .5, x + (w / 2 - 1) * sx, G(_mix(c, (255, 255, 255), .6)), keep)
        return w + 2
    if kind in ("jars", "flowerpots"):
        w, h = sz * .5, sz * .6
        glass = (210, 226, 230) if kind == "jars" else (176, 100, 70)
        _rectp(cv, x - w / 2, yb - h, x + w / 2, yb, G(glass))
        if kind == "jars":
            for dy in range(int(h * .7)):
                for dx in range(int(w) - 2):
                    if _h(x + dx, yb - dy) < .55:
                        _put(cv, yb - 1 - dy, x - w / 2 + 1 + dx, G(pal[int(_h(dx, dy, k) * len(pal))]), keep)
            _rectp(cv, x - w / 2 - 1, yb - h - 1.5, x + w / 2 + 1, yb - h, G((150, 110, 80)))
        else:
            for j in range(4):
                fx = x + (j - 1.5) * w * .3
                fy = yb - h - 1 - (j % 2)
                _put(cv, fy, fx, G((60, 130, 50)), keep)
                _put(cv, fy - 1, fx, G(c), keep)
                _put(cv, fy - 1, fx + 1, G(pal[(k + j) % len(pal)]), keep)
                _put(cv, fy - 2, fx, G(pal[(k + j + 1) % len(pal)]), keep)
        return w + 2
    if kind == "pots":
        r = sz * .35
        for dy in range(-int(r * 1.6), 1):
            fy = (dy + r * .8) / (r * .8)
            half = r * (1 - .35 * fy * fy) if fy > -1.2 else r * .5
            for dx in range(-int(half), int(half) + 1):
                _put(cv, yb + dy, x + dx, G(c if dx * sx <= half * .2 else _sc(c, .78)), keep)
        return r * 2 + 2
    if kind == "toys":
        if k % 3 == 0:   # a ball
            r = sz * .3
            for dy in range(-int(2 * r), 1):
                for dx in range(-int(r) - 1, int(r) + 2):
                    if dx * dx + (dy + r) ** 2 <= r * r:
                        _put(cv, yb + dy, x + dx, G(c if (dx * sx - (dy + r)) < r * .3 else _mix(c, (255, 255, 255), .3)), keep)
            return r * 2 + 2
        if k % 3 == 1:   # stacked blocks
            b = sz * .3
            for j in range(2):
                cc = pal[(k + j) % len(pal)]
                _rectp(cv, x - b / 2 + j, yb - b * (j + 1), x + b / 2 + j, yb - b * j, G(cc))
            return b + 3
        r = sz * .26     # a teddy: body + head + ears
        bc = (170, 110, 70)
        for cy, rr in ((yb - r, r), (yb - r * 2.4, r * .75)):
            for dy in range(-int(rr) - 1, int(rr) + 2):
                for dx in range(-int(rr) - 1, int(rr) + 2):
                    if dx * dx + dy * dy <= rr * rr:
                        _put(cv, cy + dy, x + dx, G(bc), keep)
        for j in (-1, 1):
            _put(cv, yb - r * 3.1, x + j * r * .6, G(bc), keep)
        return r * 2 + 3
    return sz * .5


def shop(cv, ctx, scene, rng, trace):
    """rule (settings2, shop): a shop / studio interior = its back wall lined with shelf units FULL of its goods
    (loaves at a bakery, jars at a sweet shop, canvases at an art studio ...), a shop window on the sun side, a
    counter running across the mid ground with more goods on it, pendant lamps; the floor in perspective"""
    from .scenes import window, _floor, warm_night
    kind = scene.get("shop")
    pat, goods, wallc, floor = SHOPS[kind]
    W, H, y0, L = cv.w, cv.h, ctx.y0, ctx.L
    u = H / 128.0
    G = lambda c: c
    night = scene.get("time") == "night"
    k_ = .62 if night else 1.0
    keep = getattr(cv, "tex_keep", None)
    if keep is None:
        keep = cv.tex_keep = set()
    sun_right = ctx.sun[0] >= W / 2
    ctx.haze_color = _sc(wallc, .9)
    _rectp(cv, 0, 0, W, y0 + 1, _sc(wallc, k_))
    _rectp(cv, 0, y0 - 3 * u, W, y0 + 1, _sc(wallc, k_ * .82))          # skirting
    # window on the sun side, shelves elsewhere
    ww = W * .26
    wx = W * (.66 if sun_right else .08)
    window(cv, ctx, scene, k_, wx, y0 * .16, ww, y0 * .56)
    wood = (132, 88, 56) if kind != "artstudio" else (170, 150, 120)
    shelf_x = [(W * .04, wx - W * .05)] if sun_right else [(wx + ww + W * .05, W * .96)]
    if kind == "artstudio":
        shelf_x = []
        # canvases hung all over the wall and leaning against it
        k = 0
        x = W * .04
        for row_y in (y0 * .42, y0 * .78):
            x = W * (.04 + .04 * (row_y > y0 * .5))
            while x < W * .96:
                if not (wx - 8 * u < x < wx + ww + 4 * u):
                    sz = (y0 * .22) * (1.0 if row_y < y0 * .5 else .75) * rng.uniform(.8, 1.2)
                    x += _good(cv, "canvases", x + sz * .65, row_y, sz, k, G, keep, sun_right)
                    k += 1
                else:
                    x += 4 * u
                x += rng.uniform(1, 4) * u
    for x0, x1 in shelf_x:
        if x1 - x0 < 10 * u:
            continue
        _rectp(cv, x0 - u, y0 * .08, x1 + u, y0 - 3 * u, _sc(wood, k_ * .7))             # unit back
        nsh = 4
        for r in range(nsh):
            yb = y0 * .08 + (y0 * .8) * (r + 1) / nsh
            sz = (y0 * .8) / nsh * .78
            x = x0 + 1.5 * u
            k = r * 7
            while x < x1 - sz * .4:
                w = _good(cv, goods, x + sz * .35, yb - 1, sz, k, lambda c: _sc(c, k_), keep, sun_right)
                x += max(1.0, w) + (1 if goods != "books" else 0)
                k += 1
            _rectp(cv, x0 - u, yb, x1 + u, yb + max(2, 1.4 * u), _sc(wood, k_ * 1.1))      # shelf board
        for sx_ in (x0 - u, x1):
            _rectp(cv, sx_, y0 * .08, sx_ + max(2, 1.6 * u), y0 - 3 * u, _sc(wood, k_ * .9))   # stiles
    _floor(cv, ctx, floor, {"checker": (226, 220, 206), "tiles": (200, 206, 200), "planks": (150, 102, 66),
                            "concrete": (170, 168, 160), "stone": (140, 130, 120)}[floor], k_,
           c2=(120, 110, 104) if floor == "checker" else None)
    if night:
        warm_night(cv, H)
    # counter across the mid ground (a little off-centre, never under the subject's feet line)
    if kind not in ("artstudio",):
        cy = y0 + (H - y0) * .2
        ch = H * .14
        cx0, cx1 = (W * .02, W * .55) if sun_right else (W * .45, W * .98)
        top_c = (190, 150, 110) if kind != "candy" else (240, 236, 230)
        _rectp(cv, cx0, cy - ch, cx1, cy, _sc(wood, k_))
        for bx in range(int(cx0), int(cx1), max(4, int(5 * u))):
            _rectp(cv, bx, cy - ch + 2, bx + 1, cy, _sc(wood, k_ * .75))
        _rectp(cv, cx0 - u, cy - ch - 2 * u, cx1 + u, cy - ch, _sc(top_c, k_))
        x = cx0 + 3 * u
        k = 3
        while x < cx1 - 4 * u:
            sz = ch * .55
            w = _good(cv, goods if goods not in ("books", "canvases", "guitars") else "pots", x + sz * .35,
                      cy - ch - 2 * u, sz, k, lambda c: _sc(c, k_), keep, sun_right)
            x += max(2.0, w) + 2 * u
            k += 1
    else:
        # an easel with a canvas, a paint-spattered stool
        ex = W * (.22 if sun_right else .78)
        eb = y0 + (H - y0) * .25
        for dx in (-5, 0, 5):
            for t in range(int(H * .3)):
                _put(cv, eb - t, ex + dx * u * (1 - t / (H * .3)) * .6, (120, 86, 60), keep)
        _good(cv, "canvases", ex, eb - H * .13, H * .14, 1, G, keep, sun_right)
        for j in range(14):
            _put(cv, y0 + (H - y0) * rng.uniform(.1, .9), rng.uniform(0, W),
                 [(220, 60, 60), (60, 120, 210), (250, 200, 50), (250, 250, 250)][j % 4], keep)
    # pendant lamps
    for lx in (W * .3, W * .7):
        for t in range(int(y0 * .1)):
            _put(cv, t, lx, (60, 50, 46), keep)
        lc = (250, 220, 150) if night else (210, 190, 150)
        for dy in range(int(3 * u)):
            for dx in range(-int(2 * u + dy * .6), int(2 * u + dy * .6) + 1):
                _put(cv, y0 * .1 + dy, lx + dx, lc if dy < 2 * u else _sc(lc, .8), keep)
    ctx.planes = {"far": (0, y0), "mid": (y0, y0 + (H - y0) * .3), "near": (y0 + (H - y0) * .3, H)}
    trace.append("world: %s -> shelves full of %s, window, %s" % (kind, goods, "easel" if kind == "artstudio" else "counter"))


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
