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
CROPS["orchard"] = dict(plant=(84, 134, 60), dark=(60, 104, 46), light=(120, 168, 80), gap=(118, 164, 80), fill=.3,
                       style="trees", far=(96, 140, 70))
ORCHARD_KINDS = {"blossom": ((246, 190, 210), (226, 140, 170), None), "apple": ((86, 140, 60), (60, 104, 46), (210, 40, 40)),
                 "olive": ((140, 156, 110), (100, 116, 84), None), "citrus": ((54, 112, 54), (36, 80, 40), (246, 150, 30)),
                 "autumn": ((214, 130, 50), (170, 84, 36), None)}
CROP_WORDS = {"lavender": "lavender", "wheat": "wheat", "barley": "wheat", "rye": "wheat", "oats": "wheat",
              "oat": "wheat", "grain": "wheat", "rapeseed": "rapeseed", "canola": "rapeseed", "mustard": "rapeseed",
              "sunflower": "sunflower", "sunflowers": "sunflower", "tulip": "tulip", "tulips": "tulip",
              "corn": "corn", "maize": "corn", "vine": "vine", "vines": "vine", "grape": "vine", "grapes": "vine",
              "tea": "tea", "rice": "rice", "cabbage": "cabbage", "cabbages": "cabbage", "lettuce": "cabbage",
              "strawberry": "strawberry", "strawberries": "strawberry"}
FIELD_HEADS = r"(?:field|fields|farm|farms|meadow|meadows|rows|row|patch|plantation|plantations|terraces|paddy|paddies|hills?)"
WHOLE = {"orchard": "orchard", "orchards": "orchard", "olive grove": "orchard", "orange grove": "orchard",
         "lemon grove": "orchard", "citrus grove": "orchard", "olive groves": "orchard", "cornfield": "corn", "cornfields": "corn", "wheatfield": "wheat", "wheatfields": "wheat", "vineyard": "vine",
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
            if scene.get("place") in (None, "sky", "field", "farm", "park", "savanna") or (c == "orchard" and scene.get("place") == "forest"):
                if scene.get("place") not in ("farm", "field"):
                    trace.append("world: crop field -> place field (was %s)" % scene.get("place"))
                    scene["place"] = "field"
                    if scene.get("setting2") == "forest2":
                        scene.pop("setting2")
            # the rows are drawn by the setting: the flower-field scatter and "a field of sunflowers" flowers are not
            fc = scene.pop("flower_field", None)
            if fc and c == "tulip":
                scene["crop_color"] = fc
            if c == "orchard":
                kind = "apple"
                if re.search(r"\b(cherry|cherries|blossom|blossoms|blossoming|sakura|almond|peach|plum)\b", text) and \
                        (scene.get("season") in (None, "spring") or re.search(r"\bblossom", text)):
                    kind = "blossom"
                elif re.search(r"\bolives?\b", text):
                    kind = "olive"
                elif re.search(r"\b(orange|oranges|lemon|lemons|citrus)\b", text):
                    kind = "citrus"
                elif scene.get("season") == "autumn" and not re.search(r"\bapples?\b", text):
                    kind = "autumn"
                scene["orchard_kind"] = kind
                if re.search(r"\bpetals?\b", text) or kind == "blossom":
                    scene["petals"] = True
                words = {"petal", "petals"}   # the petals drift in the air, they are not objects
            else:
                words = set()
            words |= {w for w, cc in CROP_WORDS.items() if cc == c} | {c}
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
    if place in ("water", "street", None) and re.search(r"\b(harbou?r|harbou?rs|port|marina|quay|wharf|fishing village)\b", text) \
            and not re.search(r"\bmarket\b", text):
        if place != "water":
            scene["place"] = place = "water"
            trace.append("world: harbour town -> the water with the town on its far shore")
        scene["harbour"] = True
    if place == "water" and re.search(r"\b(mountain|mountains|alpine|alps|peaks)\b", text):
        from .registry import CONCEPTS as _C
        if not any(_C.get(e["concept"], {}).get("setting") in ("water", "underwater") for e in scene.get("entities", [])):
            scene["place"], scene["lake"], place = "mountains", True, "mountains"
            trace.append("world: a mountain lake -> the range mirrored in the water")
    if re.search(r"\b(canyon|canyons|gorge|ravine)\b", text) and place in (None, "desert", "mountains", "field", "sky"):
        scene["place"], scene["setting2"] = "desert", "canyon"
        trace.append("world: canyon -> walls with strata (place desert)")
    elif (re.search(r"\b(market|marketplace|bazaar|souk|farmers market|flea market|market stalls?|[a-z]+ stalls?)\b", text)
          or (re.search(r"\b(fishmonger|greengrocer|grocer|florist|fruit seller|flower seller|vendor|street vendor)\b", text)
              and re.search(r"\b(street|harbou?r|quay|square|market|outside|port|docks?)\b", text))) and \
            (place in (None, "street", "field", "farm", "park", "water", "beach") or (place == "room" and "stall" in text)):
        scene["setting2"] = "market"
        scene["market_fish"] = bool(re.search(r"\b(fish|fishmonger|seafood)\b", text))
        scene["market_flower"] = bool(re.search(r"\b(flowers?|florist|flower seller)\b", text))
        if place in ("water", "beach") or re.search(r"\b(harbou?r|port|quay|wharf|docks?)\b", text):
            scene["market_quay"] = True
        scene["place"] = "street"
        trace.append("world: market -> a square with awninged stalls on cobbles")
    elif re.search(r"\b(cobble|cobbled|cobblestone|cobblestones|piazza|plaza|town square|village square|old town)\b", text) \
            and place in (None, "street", "field"):
        scene["place"], scene["setting2"] = "street", "square"
        trace.append("world: cobbled square / old town -> facades + cobbles")
    found = find_shop(text) if not scene.get("setting2") and on("shops") else None
    shop_kind, shop_goods = found if found else (None, None)
    if shop_kind == "generic" and (place in ("cafe", "library", "restaurant") or shop_goods in (
            "concept:coffee", "concept:tea", "concept:ice cream", "concept:pizza", "concept:burger")):
        shop_kind = None   # coffee shop / ice cream shop / pizzeria keep their own venue backgrounds
    if shop_kind and place in (None, "room", "studio", "street", "cafe", "library", "kitchen", "table", "field", "supermarket",
                                "garage") and \
            not re.search(r"\b(outside|in front of|front of|window display|storefront|shopfront)\b", text) and \
            not (any(e.get("concept") == "sign" for e in scene.get("entities", [])) and not re.search(r"\b(inside|interior|in the)\b", text)):
        # (integ6) a shop sign hangs on the outside: "a bakery with a sign" stays the street front unless "inside"
        scene["place"], scene["setting2"], scene["shop"], scene["shop_goods"] = "room", "shop", shop_kind, shop_goods
        trace.append("world: %s interior -> shelves of %s" % (shop_kind, shop_goods))
        ents = scene.get("entities", [])
        # the shop itself, its goods noun and its shelves are the setting, not objects standing in it
        pat = SHOPS[shop_kind][0] if shop_kind in SHOPS else r"[a-z ]*(?:shop|store|boutique|workshop|emporium)"
        gw = shop_goods.split(":")[-1]
        keep = [e for e in ents if not re.search(r"\b(?:%s)\b" % pat, (e.get("word") or e["concept"]))
                and not re.search(r"\b(?:shelf|shelves|shelving)\b", (e.get("word") or ""))
                and not (e["concept"] == gw and not e.get("count_explicit") and e.get("count", 1) > 1)]
        if len(keep) != len(ents):
            _reindex(scene, keep)
    if re.search(r"\b(village|villages|hamlet)\b", text) and not scene.get("setting2") and on("village") and \
            scene.get("place") in (None, "field", "mountains", "snow", "beach", "farm", "forest"):
        if re.search(r"\b(mountain|mountains|alpine|alps)\b", text) and scene.get("place") in (None, "field", "snow"):
            scene["place"] = "mountains"
        scene["village"] = True
        ents = scene.get("entities", [])
        keep = [e for e in ents if not (e.get("word") == "cottages" and not re.search(r"\bcottages?\b", text))]
        if not [e for e in keep if e["concept"] not in ("full moon", "crescent moon", "moon", "sun", "star")] and \
                scene.get("place") not in ("beach", "water"):
            keep = ents   # the village is the whole picture: its cottages stay in front, the settlement fills in behind
        if len(keep) != len(ents):
            _reindex(scene, keep)
        trace.append("world: village -> a cluster of houses in the middle distance (not three cottages in a row)")
    if scene.get("setting2") in ("square", "market"):
        ents = scene.get("entities", [])
        keep = [e for e in ents if (e.get("word") or "").split()[-1:] not in (["cobblestones"], ["cobblestone"], ["cobbles"])
                or e.get("count_explicit")]
        if len(keep) != len(ents):
            _reindex(scene, keep)
            trace.append("world: the cobblestones are the ground, not an object")
    elif re.search(r"\b(garden|gardens)\b", text) and on("garden") and place in (None, "field", "park") and \
            not re.search(r"\b(vegetable|vegetables|zen|kitchen garden|herb garden)\b", text):
        scene["place"], scene["setting2"] = "field", "garden"
        scene.pop("flower_field", None)   # the beds hold the flowers (no scatter over lawn and path)
        m = re.search(r"\b(roses?|tulips?|lavender|sunflowers?|daisy|daisies|poppy|poppies)\b", text)
        fw = m.group(1) if m else None
        scene["garden_flower"] = {"roses": "rose", "tulips": "tulip", "sunflowers": "sunflower", "daisies": "daisy",
                                  "poppies": "poppy"}.get(fw, fw)
        ents = scene.get("entities", [])
        rel_ok = lambda i: not any(i in (s_, o_) for s_, r_, o_ in scene.get("relations", []) if r_ not in ("in", "near"))
        keep = [e for i, e in enumerate(ents) if not (
            e["concept"] in ("flower", "botanical garden") and not e.get("count_explicit") and rel_ok(i)
            and len(ents) > 0)]
        if len(keep) != len(ents):
            _reindex(scene, keep)
            trace.append("world: the garden's flowers grow in its beds, not as two giant stems")
        trace.append("world: garden -> hedge, beds, lawn, path")
    elif re.search(r"\bvegetable (garden|patch|plot)\b", text) and on("rows") and place in (None, "field", "park", "farm"):
        scene["place"], scene["crop"] = "field", "cabbage"
        trace.append("world: vegetable garden -> rows of greens")
    elif place == "forest" and on("forest2") and not scene.get("features") and not re.search(
            r"\b(clearing|glade|edge|meadow|field|lake|pond|river|stream|outside|beyond|distance|distant|far away|treeline|"
            r"above|over the|aerial|hill|hills|mountain|mountains|valley)\b", text):
        scene["setting2"] = "forest2"
        trace.append("world: in the forest -> forest interior")
    elif re.search(r"\b(lake|lakes|pond|loch|tarn|mere|reservoir)\b", text) and place in ("mountains", "forest", "field"):
        scene["lake"] = True
        trace.append("world: a lake in the %s -> water with the scene mirrored in it" % place)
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


def light_hook(scene, L, trace):
    """rule (lightwords): blue hour is twilight, not night - a brighter cool key and much less ground darkening"""
    if scene.get("bluehour") and scene.get("time") == "night" and on("lightwords") and scene.get("place") not in (
            "studio", "table", "room", "kitchen", "bathroom", "bedroom", "office"):
        L.key, L.strength, L.ambient = (150 / 255, 172 / 255, 1.0), .55, .42   # Light.key is 0..1
        L.ground_tint = (.62, .7, .95)
        L.sky, L.sky_amount = (90, 116, 200), .22
        trace.append("world: blue hour light (cool twilight key, ground less dark)")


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
    Pn = (8.5 if spec["style"] not in ("ears",) else 7.0) * u * {"vine": 1.25, "orchard": 2.6}.get(crop, 1.0)   # row period at the bottom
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
        if cc in COLORS:
            tcol = [COLORS[cc]]
        else:   # three colours, not the whole rainbow (critic5: a real bulb field is a few colour blocks)
            k0 = rng.randrange(len(TULIP_COLS))
            tcol = [TULIP_COLS[(k0 + j * 2) % len(TULIP_COLS)] for j in range(3)]
    sprites = []
    for y in range(max(yt, int(y0) + 1), H):
        dy = y + .5 - y0
        t = dy / D                         # 0 at the horizon .. 1 at the bottom edge
        P = Pn * t                         # the row period on this scanline (px)
        haze = max(0.0, .3 * (1 - t / .4)) if t < .4 else 0.0
        depth = 1.0 / t                    # 1 at the bottom .. large at the horizon
        row = cv.px[y]
        if tcol is not None:   # far tulips: the rows' colours seen edge-on, not a brown band
            far = _mix(tcol[int(_h(int(t * 60)) * len(tcol))], spec["plant"], .15)   # distant colour blocks
        else:
            far = spec["far"] or spec["plant"]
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
                if tcol is not None and P < 5:
                    base = tcol[idx % len(tcol)]   # (near rows stay green: their blooms are drawn one by one)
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
                    c = spec["dark"] if (tcol is None or P >= 5) else _sc(base, .7)
                elif lit_side:
                    c = spec["light"] if (tcol is None or P >= 5) else _mix(base, (255, 250, 230), .3)
                else:
                    c = base
            c = _mix(c, hz, haze)
            row[x][0], row[x][1], row[x][2] = G(c)
        # near-row detail sprites, collected per scanline (drawn after the rows so they overlap the row edges)
        if P >= 4.5:
            density = {"bush": .07, "ears": .06, "leaves": .05, "shoots": .1, "stripes": .0, "heads": .0, "vine": .03,
                       "trees": .0}[spec["style"]]
            for x in range(W):
                if density and _h(x, y, 3) < density and not cv.ids[y][x]:
                    Xw = (x + .5 - vx) / t
                    p = Xw / Pn - math.floor(Xw / Pn)
                    if p < spec["fill"] * .92:
                        sprites.append((y, x, t))
    _details(cv, spec, sprites, u, sxl, keep, G)
    if spec["style"] in ("heads", "vine", "stripes", "leaves", "trees"):
        _row_things(cv, ctx, spec, crop, vx, Pn, bl, D, u, keep, G, tcol, scene)
    if scene.get("petals"):
        # rule (petals): falling petals are particles - small pink two-pixel flecks drifting in the air, thicker low
        # down, a scatter lying on the grass
        pc = (250, 200, 220)
        for k in range(int(W * H / (55 * u * u))):
            x, y = rng.uniform(0, W), rng.uniform(H * .15, H)
            if cv.ids[int(y)][int(x)]:
                continue
            c = pc if rng.random() < .6 else (236, 160, 190)
            _put(cv, y, x, c, keep)
            if rng.random() < .6:
                _put(cv, y, x + 1, _sc(c, .9), keep)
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
                # each buttress is rounded: brighter where its surface turns toward the canyon's open side
                qc = (f - col[0]) / max(1e-6, col[1] - col[0])
                c = _sc(c, .9 + .16 * math.sin(qc * math.pi))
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
    if "river" in (scene.get("features") or []) or re.search(r"\b(river|stream|creek)\b", (scene.get("text") or "").lower()):
        # rule: a canyon river runs along the floor to the vanishing point between the walls (not across the sand)
        from .scenes import water_colors, glint
        wf, wn = water_colors(scene)
        for y in range(int(y0) + 1, H):
            t = (y - y0) / (H - y0)
            cxr = vx + W * .1 * math.sin(t * 2.6 + .4) * t
            half = gap * .7 + W * .2 * t * t
            for xx in range(int(cxr - half), int(cxr + half) + 1):
                if 0 <= xx < W and not cv.ids[y][xx]:
                    edge = abs(xx - cxr) > half - max(1, u)
                    c = (214, 190, 150) if edge else _mix(wf, wn, t)
                    if not edge and _h(int(xx / max(1, 3 * u)), y) < .06 * (1 + t) and y % 2 == 0:
                        c = _mix(c, glint(scene), .7)   # ripple dashes, not speckle
                    p = cv.px[y][xx]
                    p[0], p[1], p[2] = G(c)
        scene["_canyon_river"] = True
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


# trades: the person names the shop (and its goods)
TRADES = {"baker": "bakery", "bakers": "bakery", "florist": "florist", "potter": "pottery", "apothecary": "apothecary",
          "alchemist": "apothecary", "bookseller": "bookshop", "toymaker": "toyshop", "luthier": "musicshop",
          "butcher": "meat", "butchers": "meat", "fishmonger": "concept:fish", "cheesemonger": "concept:cheese",
          "clockmaker": "concept:clock", "watchmaker": "concept:clock", "hatter": "concept:hat", "milliner": "concept:hat",
          "cobbler": "concept:shoe", "shoemaker": "concept:shoe", "sculptor": "concept:statue", "candlemaker": "concept:candle",
          "chandler": "concept:candle", "jeweller": "concept:diamond", "jeweler": "concept:diamond", "grocer": "produce",
          "greengrocer": "produce", "chocolatier": "jars", "confectioner": "jars", "tailor": "concept:t shirt",
          "blacksmith": "concept:hammer", "carpenter": "concept:hammer", "glassblower": "concept:vase",
          "beekeeper": "jars", "vintner": "bottles", "brewer": "bottles", "herbalist": "jars", "painter": "artstudio",
          "artist": "artstudio"}
SHOP_HEAD = r"(?:shop|shops|store|stores|boutique|workshop|emporium)"
GOODS_ALIAS = {"clocks": "clock", "watch": "clock", "watches": "clock", "hats": "hat", "shoes": "shoe", "boots": "boot",
               "cheeses": "cheese", "candles": "candle", "lamps": "lamp", "bikes": "bicycle", "bike": "bicycle",
               "bicycles": "bicycle", "umbrellas": "umbrella", "vases": "vase", "teapots": "teapot", "kites": "kite",
               "cameras": "camera", "radios": "radio", "jewelry": "diamond", "jewellery": "diamond", "jewel": "diamond",
               "flower": "florist", "flowers": "florist", "book": "bookshop", "books": "bookshop", "toy": "toyshop",
               "toys": "toyshop", "sweet": "candy", "sweets": "candy", "candy": "candy", "music": "musicshop",
               "guitar": "musicshop", "guitars": "musicshop", "wine": "wineshop", "tea": "apothecary", "spice": "apothecary",
               "antique": "bookshop", "antiques": "bookshop", "fruit": "produce", "vegetable": "produce", "grocery": "produce",
               "meat": "meat", "butcher": "meat", "fish": "concept:fish", "statues": "statue", "sculpture": "statue",
               "pottery": "pottery", "ceramics": "pottery", "pet": "boxes", "gift": "concept:gift", "hat": "hat"}


def find_shop(text):
    """-> (kind, goods): a named shop type, an 'X shop / store / workshop' whose X is a drawable concept, or a trade"""
    for kind, (pat, *_r) in SHOPS.items():
        if re.search(r"\b(?:%s)\b" % pat, text):
            return kind, SHOPS[kind][1]
    from .registry import CONCEPTS
    m = re.search(r"\b([a-z]+(?: [a-z]+)?)(?:'s|s')?\s+%s\b" % SHOP_HEAD, text)
    if m:
        words = m.group(1).split()
        for cand in (" ".join(words), words[-1]):
            g = GOODS_ALIAS.get(cand, cand)
            if g in SHOPS:
                return g, SHOPS[g][1]
            if g in TRADES:
                g = TRADES[g]
                return (g, SHOPS[g][1]) if g in SHOPS else ("generic", g)
            if g in ("meat", "produce", "boxes", "jars", "bottles"):
                return "generic", g
            if g.startswith("concept:"):
                return "generic", g
            sing = g[:-2] if g.endswith("es") and g[:-2] in CONCEPTS else g[:-1] if g.endswith("s") and g[:-1] in CONCEPTS else g
            if sing in CONCEPTS and not CONCEPTS[sing].get("animal"):
                return "generic", "concept:" + sing
    tm = re.search(r"\b(%s)\b" % "|".join(TRADES), text)
    if tm and (m or not re.search(r"\b(street|market|harbou?r|outside|field|garden|beach|forest|road|square|quay|park)\b", text)) \
            and not (tm.group(1) in ("painter", "artist") and not re.search(r"\b(studio|atelier|workshop)\b", text)):
        g = TRADES[tm.group(1)]
        return (g, SHOPS[g][1]) if g in SHOPS else ("generic", g)
    if m and re.search(r"\b(?:shop|store|boutique|emporium)\b", m.group(0)):
        return "generic", "boxes"
    return None


def _mini(cv, name, x, yb, sz, k, keep):
    """rule (shops): any drawable concept as shelf goods - the concept's own drawing at shelf size (a clock shop shows
    clocks, a hat shop hats), as background scenery; returns its width"""
    import random as _random
    from .registry import CONCEPTS
    from .layout import Inst
    ctx = getattr(cv, "_world_ctx", None)
    info = CONCEPTS.get(name)
    if ctx is None or info is None:
        return 0
    asp = float(info.get("aspect", 1.0) or 1.0)
    h = sz if asp <= 1.4 else sz * 1.4 / asp
    w = h * asp
    inst = Inst(concept=name, ent=-1, k=k, info=info, color=None, shade=1.0, pose=None, facing="right" if k % 2 else "left",
                world_h=1.0, word=name, wall=False, implicit=False, material=None, side=None, depth=None, color_explicit=False,
                hair=None, beard=None, expression=None, rng=_random.Random(k * 7 + 1), bound=None, rel=None, haze=0.0,
                place="room", attrs={}, x=x + w / 2, y=yb, h=h, w=w, d=10.0)
    x0, x1, y0_, y1 = max(0, int(x - 2)), min(cv.w, int(x + w + 3)), max(0, int(yb - h - 3)), min(cv.h, int(yb + 2))
    before = [[tuple(cv.px[y][xx]) for xx in range(x0, x1)] for y in range(y0_, y1)]
    try:
        info["draw"](cv, ctx, inst)
    except Exception:
        return w
    for j, y in enumerate(range(y0_, y1)):
        for i, xx in enumerate(range(x0, x1)):
            if tuple(cv.px[y][xx]) != before[j][i]:
                keep.add((y, xx))
    return w


def _good(cv, kind, x, yb, sz, k, G, keep, sun_right):
    """one item standing on a shelf at (x, yb), about sz px tall"""
    sx = 1 if sun_right else -1
    if kind.startswith("concept:"):
        return _mini(cv, kind.split(":", 1)[1], x, yb, sz * .9, k, keep) + 1
    if kind == "meat":   # a ham hung from a hook: a teardrop (narrow bone end on top, round bottom), cured brown-red
        r = sz * .26
        top = yb - sz * .95
        for q in range(int(sz * .12) + 1):
            _put(cv, top + q, x, G((120, 120, 126)), keep)          # the hook
        for q in range(int(sz * .14)):
            _put(cv, top + sz * .12 + q, x, G((240, 230, 214)), keep)   # the bone end
        h0, h1 = top + sz * .25, yb
        for y in range(int(h0), int(h1)):
            t = (y - h0) / max(1, h1 - h0)
            half = r * (math.sin(min(1.0, t * 1.25) * math.pi / 2) if t < .8 else math.sqrt(max(0.0, 1 - ((t - .8) / .2) ** 2)))
            for dx in range(-int(half), int(half) + 1):
                c = (150, 66, 46) if dx * sx < half * .2 else (184, 96, 66)
                if abs(dx) >= int(half) and half > 1.5:
                    c = (226, 196, 170)                             # the fat rind
                _put(cv, y, x + dx, G(c), keep)
        return r * 2 + 2
    if kind == "boxes":
        c = [(176, 136, 96), (150, 120, 90), (196, 170, 130), (130, 110, 100)][k % 4]
        w, h = sz * (.5 + .3 * _h(k)), sz * (.4 + .4 * _h(k, 1))
        _rectp(cv, x, yb - h, x + w, yb, G(c))
        _rectp(cv, x, yb - h, x + w, yb - h + max(1, h * .15), G(_mix(c, (255, 246, 226), .25)))
        _rectp(cv, x + w * .45, yb - h, x + w * .55 + 1, yb, G(_sc(c, .8)))
        return w + 1
    if kind == "produce":
        c = [(214, 40, 40), (246, 150, 30), (240, 210, 50), (100, 170, 60), (130, 60, 140)][k % 5]
        r = sz * .2
        for j in range(3):
            cx_, cy_ = x + r * (j * 1.6), yb - r - (r * 1.2 if j == 1 else 0)
            for dy in range(-int(r) - 1, int(r) + 2):
                for dx in range(-int(r) - 1, int(r) + 2):
                    if dx * dx + dy * dy <= r * r:
                        lt = (dx * sx - dy) > r * .5
                        _put(cv, cy_ + dy, cx_ + dx, G(_mix(c, (255, 250, 230), .35) if lt else c), keep)
        return r * 4.4 + 2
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


def _keeper(cv, x, ytop, H, u, rng, keep, sun_right, k_):
    """a shopkeeper's upper body standing behind the counter: apron over a shirt, arms at the sides, a round head
    with hair, two eye pixels; lit on the sun side"""
    skin = rng.choice([(236, 196, 160), (200, 150, 110), (150, 100, 70), (226, 180, 140)])
    shirt = rng.choice([(200, 70, 60), (70, 110, 170), (90, 140, 90), (230, 226, 216)])
    apron = (240, 236, 226)
    hair = rng.choice([(60, 40, 30), (120, 80, 40), (200, 190, 170), (30, 26, 24)])
    sx = 1 if sun_right else -1
    th, tw = H * .16, H * .1
    S = lambda c: _sc(c, k_)
    for y in range(int(ytop - th), int(ytop) + 1):
        f = (y - (ytop - th)) / th
        half = tw / 2 * (.75 + .25 * f)
        for dx in range(-int(half), int(half) + 1):
            c = apron if abs(dx) < half * .55 and f > .25 else shirt
            if dx * sx > half * .45:
                c = _mix(c, (255, 248, 232), .2)
            elif dx * sx < -half * .5:
                c = _sc(c, .8)
            _put(cv, y, x + dx, S(c), keep)
    hr = H * .042
    hy = ytop - th - hr * .9
    for dy in range(-int(hr) - 1, int(hr) + 2):
        for dx in range(-int(hr) - 1, int(hr) + 2):
            if dx * dx + dy * dy > hr * hr:
                continue
            c = hair if dy < -hr * .3 else skin if dx * sx > -hr * .4 else _sc(skin, .82)
            _put(cv, hy + dy, x + dx, S(c), keep)
    for e in (-1, 1):
        _put(cv, hy, x + e * hr * .4, S((40, 30, 30)), keep)


def shop(cv, ctx, scene, rng, trace):
    """rule (settings2, shop): a shop / studio interior = its back wall lined with shelf units FULL of its goods
    (loaves at a bakery, jars at a sweet shop, canvases at an art studio ...), a shop window on the sun side, a
    counter running across the mid ground with more goods on it, pendant lamps; the floor in perspective"""
    from .scenes import window, _floor, warm_night
    kind = scene.get("shop")
    if kind in SHOPS:
        pat, goods, wallc, floor = SHOPS[kind]
    else:
        goods = scene.get("shop_goods") or "boxes"
        wallc, floor = [(226, 214, 190), (210, 200, 186), (200, 210, 214), (190, 160, 130)][int(_h(len(goods)) * 4)], "planks"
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
    cv._world_ctx = ctx
    _rectp(cv, 0, 0, W, y0 + 1, _sc(wallc, k_))
    _rectp(cv, 0, y0 - 3 * u, W, y0 + 1, _sc(wallc, k_ * .82))          # skirting
    # window on the sun side, shelves elsewhere
    # rule (critic5: shops shared one layout): the window is on the sun side or in the middle (shelves both sides)
    centre = rng.random() < .4 and kind != "artstudio"
    ww = W * (.26 if not centre else .22)
    wx = W * (.39 if centre else .66 if sun_right else .08)
    window(cv, ctx, scene, k_, wx, y0 * .16, ww, y0 * .56)
    wood = (132, 88, 56) if kind != "artstudio" else (170, 150, 120)
    if centre:
        shelf_x = [(W * .04, wx - W * .05), (wx + ww + W * .05, W * .96)]
    else:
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
        cy = y0 + (H - y0) * .58   # in front of the shelves, reading as a counter (not a wainscot)
        ch = (H - y0) * .26
        cx0, cx1 = (W * .02, W * .55) if (sun_right != (rng.random() < .35)) else (W * .45, W * .98)
        if not any(e["concept"] == "person" for e in scene.get("entities", [])) and on("keeper"):
            # rule (critic5): a shopkeeper stands behind the counter (upper body above it) - a set becomes a picture
            _keeper(cv, (cx0 + cx1) / 2 + rng.uniform(-.1, .1) * W, cy - ch, H, u, rng, keep, sun_right, k_)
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


# ------------------------------------------------------------------ forest interior
def _trunk(cv, x, yb, w, col, lit_c, dark_c, sun_right, G, keep, kind, birch=False, top=0, seed=0, flare=True):
    """one trunk from its root flare at yb up out of the frame top: flat body, lit strip on the sun side, shadow
    strip on the other, bark marks (birch: white with black dashes)"""
    u = cv.h / 128.0
    for y in range(int(top), int(yb) + 1):
        f = 1.0 + (max(0.0, (y - (yb - 2.5 * w)) / (2.5 * w)) ** 2 * .7 if flare else 0)   # root flare
        half = w / 2 * f
        for xx in range(int(x - half), int(x + half) + 1):
            if not (0 <= xx < cv.w and 0 <= y < cv.h) or cv.ids[y][xx]:
                continue
            q = (xx - (x - half)) / max(1.0, 2 * half)     # 0..1 across the trunk
            lit = q > .68 if sun_right else q < .32
            dark = q < .22 if sun_right else q > .78
            c = lit_c if lit else dark_c if dark else col
            if birch:
                if _h(int(y / max(1, 1.5 * u)), seed) < .16 and .2 < q < .85:
                    c = (40, 36, 40)
            elif w > 4 * u and abs(q - .5 - .25 * math.sin(seed)) < .5 / max(2.0, w) and _h(y // max(1, int(3 * u)), seed) < .7:
                c = dark_c                                    # a bark furrow
            p = cv.px[y][xx]
            p[0], p[1], p[2] = G(c)
            if keep is not None:
                keep.add((y, xx))


def forest_interior(cv, ctx, scene, rng, trace):
    """rule (forest2): inside a forest you see trunks, not a treeline - a hazy wall of thin far trunks, a mid plane
    of medium trunks, one or two thick near trunks framing the sides (never in the middle third, where the subject
    stands), a canopy overhead with sky showing through gaps, a mossy floor with fern clumps / leaf litter, and at
    day shafts of light slanting down from the sun side. Pines are dark straight trunks under needle tiers; oak /
    beech / birch woods get leafy canopy clumps (birch: white trunks with black marks); autumn turns the canopy and
    floor orange; snow lies on the floor"""
    from .scenes import draw_sky
    from .atmos import snowy as _snowy
    draw_sky(cv, ctx, scene, rng, trace)
    W, H, y0, L = cv.w, cv.h, ctx.y0, ctx.L
    u = H / 128.0
    G = L.ground
    text = (scene.get("text") or "").lower()
    keep = getattr(cv, "tex_keep", None)
    if keep is None:
        keep = cv.tex_keep = set()
    sun_right = ctx.sun[0] >= W / 2
    night = scene.get("time") == "night" and not scene.get("bluehour")   # blue hour: twilight, trunks still read
    autumn = scene.get("season") == "autumn"
    snow = _snowy(scene)
    birch = bool(re.search(r"\bbirch", text))
    pine = bool(re.search(r"\b(pine|pines|conifer|coniferous|spruce|fir|firs|evergreen|taiga|redwood|redwoods|sequoia)\b", text)) \
        or (snow and not birch)
    if not pine and not birch and not re.search(r"\b(oak|oaks|beech|maple|woods|woodland|enchanted|fairy|deciduous|autumn|fall|elm|ash)\b", text):
        pine = rng.random() < .5
    hz = ctx.haze_color
    canopy = (34, 70, 46) if pine else (56, 104, 52)
    if autumn and not pine:
        canopy = (190, 96, 40)
    if night:
        canopy = _sc(canopy, .45)
    trunk = (70, 52, 42) if not birch else (226, 222, 210)
    if pine and re.search(r"\b(redwood|redwoods|sequoia)\b", text):
        trunk = (130, 64, 44)
    floor_a = (92, 120, 58) if not autumn else (150, 96, 46)
    floor_b = (58, 82, 42) if not autumn else (110, 68, 36)
    if snow:
        floor_a, floor_b = (232, 238, 250), (196, 208, 230)
    D = H - y0
    # far wall: the forest's depth, a hazy band of foliage and many thin pale trunks
    far_top = y0 - H * .32
    wall = _mix(canopy, hz, .55)
    for y in range(max(0, int(far_top)), int(y0) + 2):
        f = (y - far_top) / max(1, y0 - far_top)
        row = cv.px[y]
        for x in range(W):
            edge = far_top + H * .05 * (.5 + .5 * math.sin(x / W * 17 + 1) * math.sin(x / W * 5.3))
            if y < edge:
                continue
            p = row[x]
            p[0], p[1], p[2] = G(_mix(wall, hz, .25 * (1 - f)))
    # forest floor
    for y in range(int(y0) + 1, H):
        t = (y - y0) / D
        row = cv.px[y]
        for x in range(W):
            c = _mix(_mix(floor_a, hz, .35 * (1 - t)), floor_b, t * .7)
            p = row[x]
            p[0], p[1], p[2] = G(c)
    import numpy as _np
    planes = [(.0, 22, (.6, 1.4), .55), (.18, 9, (2.4, 4.0), .3), (.62, 3, (9, 15), .0)]
    for pi, (t, n, (wa, wb), hzk) in enumerate(planes):
        xs = []
        tries = 0
        while len(xs) < n and tries < 200:
            tries += 1
            x = rng.uniform(-.04, 1.04) * W
            if pi >= 1 and .34 * W < x < .66 * W:
                continue   # the middle third stays open for the subject
            if pi == 2 and .22 * W < x < .78 * W:
                continue
            if any(abs(x - o) < (wb * u * 2.2 if pi else u * 2) for o in xs):
                continue
            xs.append(x)
        for k, x in enumerate(sorted(xs, key=lambda v: rng.random())):
            w = rng.uniform(wa, wb) * u
            tt = t + rng.uniform(0, .12 if pi < 2 else .3)
            yb = y0 + D * tt + (rng.uniform(-1, 1) * u if pi == 0 else 0)
            col = _mix(trunk, hz, hzk)
            if night:
                col = _sc(col, .5)
            lit_c = _mix(col, (255, 236, 196), .28) if not night else _mix(col, (120, 140, 210), .45)   # moonlit edge
            dark_c = _sc(col, .7) if not birch else _sc(col, .78)
            near = set() if pi == 2 else None
            _trunk(cv, x, yb, w, col, lit_c, dark_c, sun_right, G, near if pi == 2 else (keep if pi else None),
                   "pine" if pine else "leaf", birch=birch, seed=k + 10 * pi, flare=pi > 0)
            if near:
                # near trunks are near scenery (atmos keeps fog / cast shadows off them), like the framing pines
                keep |= near
                M = getattr(ctx, "near_bg", None)
                if M is None:
                    M = _np.zeros((H, W), bool)
                ys_, xs_ = zip(*near)
                M[list(ys_), list(xs_)] = True
                ctx.near_bg = cv.near_bg = M
            if pi >= 1 and pine:
                # branch stubs angling down from the trunk
                for j in range(int((yb - 0) / (7 * u))):
                    by = yb - (6 + 7 * j + 3 * _h(k, j)) * u
                    if by < 0:
                        break
                    s = 1 if _h(k, j, 1) < .5 else -1
                    for q in range(int(w * .9 + 2 * u)):
                        _put(cv, by + q * .5, x + s * (w / 2 + q), G(_sc(col, .8)), keep)
            # ground contact: a dark root shadow, ferns / litter at the foot
            for q in range(-int(w), int(w) + 1):
                _put(cv, yb + 1, x + q, G(_sc(floor_b, .7)), keep)
    # canopy overhead: leafy clumps or needle tiers hanging into the frame, sky in the gaps
    ctop = H * (.16 if not pine else .12)
    for k in range(int(W / (5 * u)) + 3):
        cx = rng.uniform(-.05, 1.05) * W
        r = rng.uniform(6, 13) * u
        cy = rng.uniform(-r * .6, ctop)
        if pine:
            continue   # needle canopy below: one continuous band
        else:
            _bush(cv, cx, cy, r, canopy, sun_right, G, keep, seed=k * 13 + 5)
    if pine:
        # rule: a pine canopy is one dark needle mass across the top with drooping saw-tooth tips (lit on the sun
        # side) and a few gaps where the sky shows
        sxs = 1 if sun_right else -1
        base_y = [ctop * (.55 + .45 * (.5 + .5 * math.sin(x / W * 9 + 2) * math.sin(x / W * 3.1))) for x in range(W)]
        gaps = [(rng.uniform(.1, .9) * W, rng.uniform(3, 7) * u) for _ in range(2)]
        for x in range(W):
            by = base_y[x]
            if any(abs(x - gx) < gw for gx, gw in gaps):
                by *= .35
            tooth = (x % max(3, int(3 * u))) / max(3, int(3 * u))
            tip = by + (1 - abs(tooth - .5) * 2) * 3 * u
            for y in range(0, int(tip) + 1):
                c = canopy
                if y > tip - 2 * u and ((tooth > .5) == (sxs > 0)):
                    c = _mix(canopy, (140, 180, 110) if not night else (70, 90, 120), .3)
                _put(cv, y, x, G(c), keep)
    # leaf litter / ferns on the floor
    for k in range(int(W * D / (40 * u * u))):
        fx, fy = rng.uniform(0, W), rng.uniform(y0 + D * .15, H)
        t = (fy - y0) / D
        if snow:
            continue
        if autumn:
            c = rng.choice([(214, 104, 38), (232, 160, 44), (178, 52, 34)])
            _put(cv, fy, fx, G(c), keep)
            _put(cv, fy, fx + 1, G(_sc(c, .8)), keep)
        elif rng.random() < .5:
            ln = int((1.5 + 3 * t) * u)
            for q in range(ln):
                _put(cv, fy - q, fx - q * .6, G((70, 130, 56)), keep)
                _put(cv, fy - q, fx + q * .6, G((96, 150, 64)), keep)
    # shafts of light from the sun side
    gloom = bool(re.search(r"\b(dark|gloomy|spooky|haunted|creepy|eerie|sinister|scary|dense)\b", text))
    if scene.get("time") != "night" and scene.get("weather") not in ("rain", "fog") and not snow and not gloom:
        sx = 1 if sun_right else -1
        for k in range(3):
            x0 = W * (.5 + sx * rng.uniform(.05, .45))
            wb = rng.uniform(3, 7) * u
            for y in range(0, H):
                xc = x0 - sx * (y * .45)
                for x in range(int(xc - wb / 2), int(xc + wb / 2) + 1):
                    if 0 <= x < W and not cv.ids[y][x]:
                        p = cv.px[y][x]
                        p[0], p[1], p[2] = _mix(tuple(p), (255, 240, 196), .13)
    ctx.planes = {"far": (far_top, y0 + 2), "mid": (y0, y0 + D * .35), "near": (y0 + D * .35, H)}
    trace.append("world: forest interior -> %s trunks in three planes, canopy overhead, %s floor%s" % (
        "birch" if birch else "pine" if pine else "leafy", "snowy" if snow else "autumn" if autumn else "mossy",
        ", light shafts" if not night and not snow else ""))


# ------------------------------------------------------------------ waterfall
def waterfall(cv, ctx, scene, rng, trace):
    """rule (falls): a waterfall = a rocky cliff (stepped ledges, lit faces on the sun side, dark cracks, moss on the
    ledges) cut by a cascade of falling water drawn as broken vertical streaks in three water tones (white, pale blue,
    blue) that slide past each other, a white foam lip where the river tips over, a foaming pool with rings, and a
    pale mist rising from the pool"""
    W, H, y0, L = cv.w, cv.h, ctx.y0, ctx.L
    u = H / 128.0
    G = L.ground
    keep = getattr(cv, "tex_keep", None)
    if keep is None:
        keep = cv.tex_keep = set()
    sun_right = ctx.sun[0] >= W / 2
    sx = 1 if sun_right else -1
    wx = W * (.7 if ctx.sun[0] < W / 2 else .3)
    top, bot = y0 - H * .32, y0 + (H - y0) * .25
    cw0, cw1 = W * .26, W * .3
    rock = (104, 98, 92) if scene.get("place") != "jungle" else (86, 92, 76)
    # the cliff: the old trapezoid silhouette with a jagged rim; two big facets (the half on the sun side lit, the
    # other in shade), a few long horizontal ledges each with a moss line on top and a dark undercut, long fissures
    base_l, base_r = wx - W * .22, wx + W * .26
    rim = []
    for k in range(13):
        f = k / 12
        rim.append((wx - W * .16 + f * W * .36, top + H * (.04 * (1 - math.sin(f * math.pi)) + rng.uniform(-.012, .012))))
    pts = [(base_l, bot)] + rim + [(base_r, bot)]
    ledges = sorted(rng.uniform(top + H * .06, bot - H * .04) for _ in range(3))
    fiss = [wx + rng.uniform(-.18, .2) * W for _ in range(3)]

    def cliff(x, y):
        lit = (x > wx) == sun_right
        c = _mix(rock, (236, 218, 190), .2) if lit else _sc(rock, .74)
        for ly in ledges:
            if 0 <= y - ly < max(1, u):
                return _mix((92, 140, 66), ctx.haze_color, .1)
            if 0 <= ly - y < max(1, u) * 1.5:
                c = _sc(c, .7)
        if any(abs(x - fx) < .6 * u for fx in fiss) and _h(int(y / max(1, 4 * u)), int(x)) < .7:
            c = _sc(c, .75)
        return G(_mix(c, ctx.haze_color, .1))
    cv.poly(pts, cliff)
    moss = G((84, 132, 62))
    for x_, y_ in rim:
        for q in range(int(4 * u)):
            _put(cv, y_ + 1, x_ + q - 2 * u, moss, keep)
    # the cascade
    lip = top + H * .015
    tones = [(246, 250, 252), (196, 226, 240), (130, 186, 222)]
    for xx in range(int(wx - W * .05), int(wx + W * .06) + 1):
        if not (0 <= xx < W):
            continue
        col = int(xx / max(1, u))
        seg_y = lip + _h(col, 1) * 6 * u
        y = int(lip)
        while y < bot:
            ln = int((3 + 7 * _h(col, y)) * u)
            tone = tones[int(_h(col, y, 2) * 3)]
            if y < lip + 4 * u:
                tone = tones[0]
            for k in range(ln):
                yy = y + k
                if yy >= bot or yy >= H:
                    break
                if not cv.ids[yy][xx]:
                    p = cv.px[yy][xx]
                    p[0], p[1], p[2] = tone if scene.get("time") != "night" else _sc(tone, .55)
                    keep.add((yy, xx))
            y += ln
        # spray at the edges of the fall
    for k in range(int(30 * u)):
        ex = wx + (rng.choice((-1, 1))) * W * rng.uniform(.05, .075)
        ey = rng.uniform(lip, bot)
        _put(cv, ey, ex, G((236, 244, 250)), keep)
    # pool, foam rings, mist
    for dy in range(-int(H * .03), int(H * .035)):
        for dx in range(-int(W * .2), int(W * .2) + 1):
            if (dx / (W * .2)) ** 2 + (dy / (H * .035)) ** 2 > 1:
                continue
            d = math.hypot(dx / (W * .2), dy / (H * .035))
            c = (230, 242, 248) if d < .35 or (.62 < d < .7) else (88, 148, 190)
            _put(cv, bot + dy, wx + dx, G(c), keep)
    for y in range(int(bot - H * .1), int(bot + H * .02)):
        a = .35 * (1 - abs(y - (bot - H * .03)) / (H * .07))
        if a <= 0 or not (0 <= y < H):
            continue
        for xx in range(int(wx - W * .16), int(wx + W * .16)):
            if 0 <= xx < W and not cv.ids[y][xx]:
                p = cv.px[y][xx]
                p[0], p[1], p[2] = _mix(tuple(p), (240, 246, 250), a * (1 - abs(xx - wx) / (W * .16)))
    trace.append("world: waterfall -> stepped mossy cliff, streaked cascade with a foam lip, foaming pool, mist")


# ------------------------------------------------------------------ gardens
GARDEN_FLOWERS = {"rose": [(214, 40, 60), (240, 120, 150), (250, 246, 240)], "tulip": [(226, 52, 60), (250, 204, 52), (240, 120, 168)],
                  "lavender": [(150, 110, 210), (180, 150, 230)], "sunflower": [(250, 200, 40)],
                  "daisy": [(250, 250, 244), (250, 220, 70)], "poppy": [(230, 50, 40)],
                  "mixed": [(236, 80, 90), (250, 210, 70), (246, 246, 240), (190, 100, 210), (250, 140, 60), (120, 150, 230)]}


def garden(cv, ctx, scene, rng, trace):
    """rule (garden): a garden is a made place - a clipped hedge (or a picket fence) closes the back with round tree
    crowns above it, flower borders run along the hedge, oval beds of flowering bushes sit left and right, a mown lawn
    shows light and dark stripes converging to the vanishing point, and a gravel path curves away through the middle;
    the named flower (roses, tulips, lavender...) fills the beds instead of standing as two giant stems"""
    from .scenes import draw_sky
    draw_sky(cv, ctx, scene, rng, trace)
    W, H, y0, L = cv.w, cv.h, ctx.y0, ctx.L
    u = H / 128.0
    G = L.ground
    keep = getattr(cv, "tex_keep", None)
    if keep is None:
        keep = cv.tex_keep = set()
    sun_right = ctx.sun[0] >= W / 2
    hz = ctx.haze_color
    D = H - y0
    autumn = scene.get("season") == "autumn"
    fl = GARDEN_FLOWERS.get(scene.get("garden_flower") or "mixed", GARDEN_FLOWERS["mixed"])
    # trees behind the hedge
    for k in range(rng.randint(3, 5)):
        tx = rng.uniform(0, W)
        r = rng.uniform(8, 14) * u
        crown = _mix((70, 120, 60) if not autumn else (200, 120, 50), hz, .35)
        _bush(cv, tx, y0 - H * .08 - r * .4, r, crown, sun_right, G, keep, seed=k * 7 + 3)
    # lawn: mown stripes converging to the vanishing point
    vx = W * (.5 + rng.uniform(-.1, .1))
    la, lb = (116, 168, 76), (104, 158, 68)
    if autumn:
        la, lb = (150, 150, 70), (138, 138, 64)
    for y in range(int(y0) + 1, H):
        t = (y + .5 - y0) / D
        row = cv.px[y]
        for x in range(W):
            stripe = int(math.floor((x + .5 - vx) / t / (24 * u))) % 2
            c = la if stripe else lb
            c = _mix(c, hz, max(0.0, .3 * (1 - t / .4)))
            p = row[x]
            p[0], p[1], p[2] = G(c)
    # the hedge: a clipped green wall along the horizon, lit top, slightly scalloped, darker base
    hh = H * .09
    hedge = (54, 104, 52)
    for x in range(W):
        top = y0 - hh + u * .8 * math.sin(x / (3 * u))
        for y in range(int(top), int(y0) + 2):
            c = hedge
            if y < top + max(1, u):
                c = _mix(hedge, (170, 210, 120), .35)
            elif y > y0 - hh * .3:
                c = _sc(hedge, .8)
            if (x + y) % 5 == 0 and y > top + 2:
                c = _sc(c, .9)
            _put(cv, y, x, G(c), keep)
    # a flower border along the hedge foot
    for k in range(int(W / (3.4 * u))):
        bx = (k + rng.uniform(0, 1)) * 3.4 * u
        _bush(cv, bx, y0 + 2.2 * u, 3.2 * u, (70, 130, 60), sun_right, G, keep, None, seed=k * 3 + 1)
    for k in range(int(W / (1.6 * u))):
        fx, fy = rng.uniform(0, W), y0 + rng.uniform(-.5, 3.5) * u
        c = fl[k % len(fl)]
        _put(cv, fy, fx, G(c), keep)
        _put(cv, fy, fx + 1, G(_sc(c, .85)), keep)
    # a gravel path curving away through the middle
    for y in range(int(y0) + 1, H):
        t = (y - y0) / D
        cxp = vx + W * .12 * math.sin(t * 3.0 + .5) * t
        half = W * (.01 + .13 * t)
        for x in range(int(cxp - half), int(cxp + half) + 1):
            if not (0 <= x < W):
                continue
            edge = abs(x - cxp) > half - max(1, u)
            c = (196, 182, 156) if not edge else (150, 136, 112)
            if not edge and _h(x, y) < .12:
                c = (170, 156, 130)
            _put(cv, y, x, G(c), keep)
    # oval beds left and right, near and mid
    for side in (-1, 1):
        for t, sz in ((.35, .8), (.75, 1.3)):
            bx = vx + side * W * (.2 + .2 * t)
            by = y0 + D * t
            rw, rh = W * .12 * sz * (.6 + t), D * .075 * sz
            for dy in range(-int(rh), int(rh) + 1):
                for dx in range(-int(rw), int(rw) + 1):
                    if (dx / max(1, rw)) ** 2 + (dy / max(1, rh)) ** 2 <= 1:
                        _put(cv, by + dy, bx + dx, G((112, 84, 60)), keep)
            n = max(3, int(rw / (2.2 * u)))
            br = max(2.0, 3.8 * u * sz * (.5 + t))
            for j in range(n):
                fx = bx + (j - (n - 1) / 2) * rw * 1.7 / max(1, n)
                fy = by - rh * .1 + (rh * .4 if j % 2 else -rh * .2)
                _bush(cv, fx, fy, br, (64, 124, 56), sun_right, G, keep, None, seed=int(bx) + j)
            # blooms: dense little clusters over the bushes (each 2x2 with a lit pixel)
            for j in range(int(rw * rh / (1.6 * u * u))):
                a_ = _h(bx, j) * 6.283
                d_ = math.sqrt(_h(bx, j, 1))
                fx, fy = bx + math.cos(a_) * d_ * rw * .95, by - br * .9 + math.sin(a_) * d_ * rh * .9
                c = fl[int(_h(bx, j, 2) * len(fl))]
                big = t > .5 and _h(bx, j, 3) < .5
                _put(cv, fy, fx, G(c), keep)
                _put(cv, fy, fx + 1, G(_sc(c, .85)), keep)
                _put(cv, fy + 1, fx, G(_sc(c, .75)), keep)
                _put(cv, fy - 1, fx + (1 if sun_right else 0), G(_mix(c, (255, 250, 236), .35)), keep)
                if big:   # near blooms: a plus of petals with a pale eye
                    _put(cv, fy, fx - 1, G(c), keep)
                    _put(cv, fy - 1, fx, G(c), keep)
                    _put(cv, fy, fx, G(_mix(c, (255, 240, 160), .5)), keep)
    ctx.planes = {"far": (y0 - H * .2, y0 + 2), "mid": (y0, y0 + D * .5), "near": (y0 + D * .5, H)}
    trace.append("world: garden -> hedge, flower border, beds of %s, striped lawn, gravel path" % (scene.get("garden_flower") or "mixed flowers"))


# ------------------------------------------------------------------ room dressing
def _plant(cv, x, yb, h, keep, sun_right, G=lambda c: c, pot=(176, 100, 70)):
    """a potted plant: a tapered pot with a lit rim and a leafy clump mass on top"""
    u = cv.h / 128.0
    pw = h * .32
    ph = h * .3
    for dy in range(int(ph)):
        half = pw / 2 * (1 - .25 * dy / max(1, ph))
        for dx in range(-int(half), int(half) + 1):
            c = pot if (dx > 0) == sun_right else _sc(pot, .78)
            _put(cv, yb - dy, x + dx, G(c), keep)
    for dx in range(-int(pw / 2) - 1, int(pw / 2) + 2):
        _put(cv, yb - ph, x + dx, G(_mix(pot, (255, 240, 220), .25)), keep)
    _bush(cv, x, yb - ph - h * .32, h * .36, (70, 132, 62), sun_right, G, keep, seed=int(x))


def dress_room(cv, ctx, scene, rng, trace, kind, win):
    """rule (dress): a lived-in room has things on its walls - one or two framed pictures and a short wall shelf
    (books, a small plant, a jar) on the wall away from the window, a big potted plant in the corner; kitchens get a
    shelf of jars and a plant on the sill, bathrooms a mirror and a towel, offices a clock and a framed certificate.
    Anything the prompt names itself (a painting, a bookshelf, a plant, a mirror, a clock) is not added again."""
    W, H, y0, L = cv.w, cv.h, ctx.y0, ctx.L
    u = H / 128.0
    keep = getattr(cv, "tex_keep", None)
    if keep is None:
        keep = cv.tex_keep = set()
    night = scene.get("time") == "night"
    k_ = .6 if night else 1.0
    G = lambda c: _sc(c, k_)
    sun_right = ctx.sun[0] >= W / 2
    wx, wy, ww, wh = win
    named = {e["concept"] for e in scene.get("entities", [])} | {(e.get("word") or "") for e in scene.get("entities", [])}
    has = lambda *n: any(x in named for x in n)
    # the free wall: the side away from the window
    if wx + ww / 2 > W / 2:
        fx0, fx1 = W * .05, wx - W * .06
    else:
        fx0, fx1 = wx + ww + W * .06, W * .95
    if fx1 - fx0 < W * .18:
        return
    added = []
    # rule (critic5: not one kit in every room): a seeded menu per room kind - one to three items, counts and sides vary
    menu = {"living": ["pics", "shelf", "plant", "clock", "bigpic", "mirror"], "bedroom": ["pics", "shelf", "plant", "mirror", "bigpic"],
            "kitchen": ["shelf", "pans", "clock", "plant"], "office": ["clock", "shelf", "plant", "pics"],
            "bathroom": ["mirror", "shelf", "plant"]}.get(kind, ["pics", "shelf", "plant"])
    menu = [m for m in menu if not (
        (m in ("pics", "bigpic") and has("picture frame", "painting", "poster", "picture", "paintings")) or
        (m == "shelf" and has("bookshelf", "shelf", "shelves", "bookcase")) or (m == "plant" and has("potted plant", "plant", "plants"))
        or (m == "clock" and has("clock")) or (m == "mirror" and has("mirror")))]
    if "pics" in menu and "bigpic" in menu:
        menu.remove("bigpic" if rng.random() < .6 else "pics")
    items = set(rng.sample(menu, min(len(menu), rng.choice((1, 2, 2, 3))))) if menu else set()
    if kind == "bathroom" and "mirror" in menu:
        items.add("mirror")
    if "bigpic" in items:
        pw_, ph_ = min(W * .26, (fx1 - fx0) * .7), y0 * .3
        cx, top = (fx0 + fx1) / 2 + rng.uniform(-1, 1) * W * .04, y0 * .14
        _rectp(cv, cx - pw_ / 2, top, cx + pw_ / 2, top + ph_, G((176, 140, 70)))
        b = max(2, int(1.5 * u))
        sky = [(120, 170, 220), (240, 170, 110), (60, 80, 130)][rng.randrange(3)]
        _rectp(cv, cx - pw_ / 2 + b, top + b, cx + pw_ / 2 - b, top + ph_ * .55, G(sky))
        _rectp(cv, cx - pw_ / 2 + b, top + ph_ * .55, cx + pw_ / 2 - b, top + ph_ - b, G((80, 130, 80)))
        for q in range(int(pw_ * .5)):   # a distant hill line in the painting
            _put(cv, top + ph_ * .55 - math.sin(q / max(1, pw_ * .5) * math.pi) * ph_ * .15, cx - pw_ * .3 + q, G((90, 120, 90)), keep)
        added.append("a big painting")
    if kind in ("living", "bedroom", "office") and "pics" in items:
        n = rng.choice((1, 2, 3)) if fx1 - fx0 > W * .34 else 1
        for j in range(n):
            pw_, ph_ = W * rng.uniform(.1, .14), y0 * rng.uniform(.18, .26)
            cx = fx0 + (fx1 - fx0) * ((j + .5) / n) + rng.uniform(-1, 1) * u
            top = y0 * rng.uniform(.16, .24) + (j % 2) * y0 * .04
            frame = (120, 84, 56) if rng.random() < .6 else (200, 170, 100)
            _rectp(cv, cx - pw_ / 2, top, cx + pw_ / 2, top + ph_, G(frame))
            sky = [(120, 170, 220), (240, 170, 110), (70, 90, 140)][rng.randrange(3)]
            land = [(90, 150, 80), (200, 130, 80), (70, 110, 90)][rng.randrange(3)]
            b = max(1, int(u))
            _rectp(cv, cx - pw_ / 2 + b, top + b, cx + pw_ / 2 - b, top + ph_ * .58, G(sky))
            _rectp(cv, cx - pw_ / 2 + b, top + ph_ * .58, cx + pw_ / 2 - b, top + ph_ - b, G(land))
            _rectp(cv, cx - pw_ * .1, top + ph_ * .3, cx + pw_ * .1, top + ph_ * .58, G(_sc(land, .7)))   # a hill / house
            for xx in range(int(cx - pw_ / 2), int(cx + pw_ / 2) + 1):   # its shadow on the wall
                _put(cv, top + ph_, xx + (1 if sun_right else -1) * -1, G(_sc(tuple(cv.px[min(H - 1, int(top + ph_) + 2)][min(W - 1, max(0, xx))]), .82)), keep)
        added.append("%d framed picture%s" % (n, "s" if n > 1 else ""))
    if "shelf" in items:
        sw = min(W * .22, (fx1 - fx0) * .6)
        sx0 = fx0 + (fx1 - fx0 - sw) * rng.choice((.1, .5, .9))
        sy = y0 * (.56 if kind in ("living", "bedroom") else .3)
        wood = (140, 96, 62)
        _rectp(cv, sx0, sy, sx0 + sw, sy + max(2, 1.3 * u), G(wood))
        _rectp(cv, sx0, sy + max(2, 1.3 * u), sx0 + sw, sy + max(3, 2 * u), G(_sc(wood, .6)))
        x = sx0 + 1.5 * u
        goods = "jars" if kind == "kitchen" else "bottles" if kind == "bathroom" else rng.choice(("books", "books", "pots"))
        k = 0
        while x < sx0 + sw * (.68 if goods == "books" else .95):
            w = _good(cv, goods, x + 1, sy - 1, y0 * .12, k, G, keep, sun_right)
            x += max(1.0, w) + (1 if goods == "books" else 2)
            k += 1
        if goods == "books" and rng.random() < .7:
            _plant(cv, sx0 + sw * .84, sy - 1, y0 * .16, keep, sun_right, G)
        added.append("a wall shelf of " + goods)
    if "plant" in items:
        px_ = W * (.05 if (wx + ww / 2 > W / 2) != (rng.random() < .3) else .95)
        _plant(cv, px_, y0 + (H - y0) * .1, H * rng.uniform(.2, .3), keep, sun_right, G)
        added.append("a corner plant")
    if "mirror" in items and kind != "bathroom":
        mx, my, r = fx0 + (fx1 - fx0) * rng.uniform(.3, .7), y0 * .3, W * .055
        for dy in range(-int(r * 1.2), int(r * 1.2) + 1):
            for dx in range(-int(r), int(r) + 1):
                d = (dx / r) ** 2 + (dy / (r * 1.2)) ** 2
                if d <= 1:
                    c = (176, 140, 70) if d > .78 else (196, 222, 232) if (dx - dy) < r * .5 else (226, 240, 246)
                    _put(cv, my + dy, mx + dx, G(c), keep)
        added.append("a round mirror")
    if "pans" in items:
        rx0 = fx0 + (fx1 - fx0) * rng.uniform(.1, .4)
        ry = y0 * .22
        for q in range(int(W * .18)):
            _put(cv, ry, rx0 + q, G((90, 80, 74)), keep)
        for j in range(3):
            cx, r = rx0 + W * .03 + j * W * .06, W * (.018 + .006 * j)
            for q in range(int(2 * u)):
                _put(cv, ry + 1 + q, cx, G((90, 80, 74)), keep)
            for dy in range(-int(r), int(r) + 1):
                for dx in range(-int(r), int(r) + 1):
                    if dx * dx + dy * dy <= r * r:
                        _put(cv, ry + 2 * u + r + dy, cx + dx, G((186, 110, 70) if (dx * (1 if sun_right else -1) - dy) < r * .4 else (226, 160, 110)), keep)
        added.append("hanging pans")
    if kind == "bathroom" and "mirror" in items:
        mx = (fx0 + fx1) / 2
        _rectp(cv, mx - W * .07, y0 * .2, mx + W * .07, y0 * .52, G((200, 200, 196)))
        _rectp(cv, mx - W * .065 + 1, y0 * .2 + 2, mx + W * .065 - 1, y0 * .52 - 2, G((196, 222, 232)))
        _put(cv, y0 * .27, mx + W * .03, G((250, 252, 255)), keep)
        added.append("a mirror")
    if "clock" in items:
        cx, cy, r = fx0 + (fx1 - fx0) * rng.uniform(.25, .75), y0 * .25, W * .04
        for dy in range(-int(r), int(r) + 1):
            for dx in range(-int(r), int(r) + 1):
                d = math.hypot(dx, dy)
                if d <= r:
                    _put(cv, cy + dy, cx + dx, G((60, 60, 66) if d > r - 1.2 else (246, 244, 236)), keep)
        for q in range(int(r * .7)):
            _put(cv, cy - q, cx, G((40, 40, 44)), keep)
        for q in range(int(r * .5)):
            _put(cv, cy, cx + q, G((40, 40, 44)), keep)
        added.append("a wall clock")
    if added:
        trace.append("world: room dressing -> " + ", ".join(added))


# ------------------------------------------------------------------ villages
def village(cv, ctx, scene, rng, trace, has_church=False):
    """rule (village): a village is a cluster of many small houses in the middle distance, not three cottages in a
    row - two or three overlapping rows stepping up a gentle slope (far rows smaller and hazier), walls and roofs
    from a local palette, snow on the roofs in winter, windows lit at dusk / night, chimney smoke on cold evenings,
    a church steeple near the middle unless the prompt names its own church"""
    from .atmos import snowy as _snowy
    W, H, y0, L = cv.w, cv.h, ctx.y0, ctx.L
    u = H / 128.0
    G = L.ground
    hz = ctx.haze_color
    keep = getattr(cv, "tex_keep", None)
    if keep is None:
        keep = cv.tex_keep = set()
    snow = _snowy(scene)
    lit = scene.get("time") in ("night", "sunset")
    coast = scene.get("place") == "beach"
    cx = W * (.5 + rng.uniform(-.22, .22))
    span = W * rng.uniform(.75, .95)
    slope_up = scene.get("place") == "mountains" or bool(re.search(r"\b(hill|hillside|hilltop|mountain|slope)\b", (scene.get("text") or "")))
    walls = [(236, 224, 200), (226, 196, 160), (214, 170, 130), (240, 236, 226), (200, 186, 170)]
    roofs = [(160, 70, 50), (130, 66, 52), (100, 90, 96), (176, 106, 70)]
    if coast:
        walls = [(246, 244, 238), (236, 226, 200), (200, 220, 236), (240, 214, 190)]
        roofs = [(70, 110, 170), (190, 90, 60), (236, 232, 226)]
    # the slope under the village (a soft mound in the ground colour)
    if slope_up:
        mound = _sc(tuple(cv.px[min(H - 1, int(y0 + 3))][int(cx)]), .97)
        pts = [(cx + span * .65 * math.cos(a), y0 + 2 - H * .1 * max(0.0, math.sin(a)) ** 1.5) for a in
               [i * math.pi / 30 for i in range(31)]]
        cv.poly(pts, mound)
    rows = [(.0, .5, .05), (.08, .25, .08), (.22, .05, .12)]   # (base offset below the horizon, haze, house height)
    hero = not [e for e in scene.get("entities", []) if e["concept"] not in ("full moon", "crescent moon", "moon", "sun", "star")]
    if hero:   # (only when nothing at all stands in front: an empty "village" prompt)
        # the village IS the picture: closer and bigger, the near row reaching into the foreground
        rows = [(.02, .45, .07), (.14, .2, .11), (.36, .0, .18)]
    houses = []
    for ri, (dy, hzk, hh) in enumerate(rows):
        n = int(span / (W * hh * 1.1)) + 1
        for k in range(n):
            f = (k + rng.uniform(-.3, .3)) / max(1, n - 1) - .5
            x = cx + f * span * (1 - .15 * ri)
            if ri == 2 and abs(x - W / 2) < W * .12 and not hero:
                continue   # the near row leaves a gap in the middle (a street into the village, room for the subject)
            lift = H * .1 * max(0.0, 1 - abs(f) * 2) ** 1.2 * (1 - .4 * ri) if slope_up else 0.0
            yb = y0 + (H - y0) * dy - lift + rng.uniform(-1, 1) * u
            houses.append((ri, x, yb, H * hh * rng.uniform(.8, 1.2), hzk))
    steeple = None if has_church else min(houses, key=lambda h: abs(h[1] - cx) + h[0] * W)
    sx = 1 if ctx.sun[0] >= W / 2 else -1
    for ri, x, yb, hh, hzk in sorted(houses, key=lambda h: (h[0], h[2])):
        bw = hh * rng.uniform(1.0, 1.5)
        wall = G(_mix(rng.choice(walls), hz, hzk))
        roof = G(_mix(rng.choice(roofs), hz, hzk))
        if lit and scene.get("time") == "night":
            wall, roof = _sc(wall, .62), _sc(roof, .55)
        x0, x1 = x - bw / 2, x + bw / 2
        top = yb - hh * .6
        _rectp(cv, x0, top, x1, yb + 1, wall)
        side = x1 - bw * .25 if sx > 0 else x0
        _rectp(cv, side, top, side + bw * .25, yb + 1, _sc(wall, .82))           # the shaded end wall
        rh = hh * .45
        cv.poly([(x0 - .6 * u, top + 1), (x + (bw * .1 * -sx), top - rh), (x1 + .6 * u, top + 1)], roof)
        if snow:
            cv.poly([(x0 + bw * .1, top - rh * .2), (x + (bw * .1 * -sx), top - rh), (x1 - bw * .1, top - rh * .2)],
                    G(_mix((240, 244, 252), hz, hzk * .5)))
        if lit:
            for j in range(2):
                wx = x0 + bw * (.22 + .38 * j)
                if rng.random() < .75:
                    ww_ = max(1, u * .9, bw * .14)
                    _rectp(cv, wx, top + hh * .16, wx + ww_, top + hh * .16 + max(1.5, ww_ * 1.3), (255, 206, 110))
        else:
            _rectp(cv, x0 + bw * .3, top + hh * .2, x0 + bw * .3 + max(1, u * .9), top + hh * .38, G(_mix((70, 80, 100), hz, hzk)))
        # chimney + smoke on cold or evening scenes
        if ri >= 1 and rng.random() < .4:
            chx = x + bw * .22 * -sx
            _rectp(cv, chx, top - rh * .8, chx + max(1, u), top - rh * .3, _sc(roof, .7))
            if snow or lit or scene.get("season") in ("winter", "autumn"):
                for q in range(int(6 * u)):
                    _put(cv, top - rh * .8 - 1 - q * 1.2, chx + math.sin(q * .7) * u + q * .4 * sx, _mix((220, 220, 226), hz, .4), keep)
        if steeple is not None and (ri, x, yb) == steeple[:3]:
            tw = max(2, bw * .35)
            th = hh * 1.6
            _rectp(cv, x - tw / 2, yb - th, x + tw / 2, top, _sc(wall, 1.05))
            cv.poly([(x - tw * .7, yb - th), (x, yb - th - hh * 1.1), (x + tw * .7, yb - th)], G(_mix((80, 76, 90), hz, hzk)))
            _rectp(cv, x - .5, yb - th - hh * 1.1 - 2 * u, x + .5, yb - th - hh * 1.1, G((60, 56, 60)))
    trace.append("world: village -> %d houses in %d rows%s%s" % (len(houses), len(rows), ", snow on the roofs" if snow else "",
                 ", lit windows" if lit else ""))


# ------------------------------------------------------------------ water
def reflect(cv, ctx, scene, rng, y_top, y_bot, water=None, calm=None):
    """rule (reflect): still water mirrors what stands above its edge - each water row shows the background row as
    far above the shoreline as it is below it, darker and tinted by the water; far water (grazing view) mirrors
    more, near water (looking down into it) shows more of its own colour; the mirror image is broken into
    horizontal slivers that shift a pixel or two (ripples), more and wider toward the viewer"""
    from .scenes import water_colors, sky_colors
    W, H, L = cv.w, cv.h, ctx.L
    u = H / 128.0
    yt, yb = int(y_top), int(min(H, y_bot))
    if yb - yt < 3:
        return
    wf, wn = water or water_colors(scene)
    t_words = toks_(scene)
    if calm is None:
        calm = bool(t_words & {"calm", "still", "mirror", "glassy", "reflecting", "reflection", "reflections",
                               "reflected", "serene", "tranquil", "peaceful", "quiet"})
    rough = scene.get("weather") in ("rain",) or bool(t_words & {"stormy", "storm", "rough", "waves", "windy"})
    if rough:
        return
    src = [[tuple(p) for p in cv.px[y]] for y in range(0, yt)]
    from .nature import on as _nt_on
    nt_water = _nt_on("nt_water")
    top_sky = sky_colors(scene)[0]
    offs = 0
    band_left = 0
    for y in range(yt, yb):
        d = y - yt
        ym = yt - 1 - d
        t = (y - yt) / max(1, H - yt)
        if band_left <= 0:
            band_left = rng.randint(1, 3 if t < .5 else 4)
            amp = (.6 if calm else 1.4) * (1 + 3 * t) * u
            offs = int(round(rng.uniform(-amp, amp)))
        band_left -= 1
        own = L.ground(_mix(wf, wn, t ** .8))
        a = (.2 if calm else .35) + .5 * t      # share of the water's own colour
        row = cv.px[y]
        for x in range(W):
            if cv.ids[y][x]:
                continue
            if ym >= 0:
                xs = min(W - 1, max(0, x + offs))
                m = src[ym][xs]
            else:
                m = top_sky
            if nt_water:
                # rule (nature nt_water, nature.md W1-W2; Gurney): a reflection is darker than a light thing (-5..-15
                # L*) and lighter than a dark thing (+5..+10 L*); far water mirrors more (grazing), near less
                yl = .3 * m[0] + .59 * m[1] + .11 * m[2]
                m = (m[0] * .88, m[1] * .9, m[2] * .95) if yl > 90 else _mix(m, own, .18)
            else:
                m = (m[0] * .86, m[1] * .88, m[2] * .94)
            c = _mix(m, own, a)
            p = row[x]
            p[0], p[1], p[2] = c
    # a 1px light line where the water meets the far shore (the bright edge of still water)
    edge = _mix(sky_colors(scene)[1], (255, 255, 255), .3)
    for x in range(W):
        if not cv.ids[yt][x] and rng.random() < .7:
            p = cv.px[yt][x]
            p[0], p[1], p[2] = _mix(tuple(p), edge, .45)


def toks_(scene):
    return set(re.findall(r"[a-z]+", (scene.get("text") or "").lower()))


def shore_trees(cv, ctx, scene, rng, trace):
    """rule (shore): a pond / lake (not the sea) has round trees and bushes along its far shore - so still water has
    something to mirror ("a pond reflecting the trees")"""
    from .atmos import snowy as _snowy
    W, H, y0, L = cv.w, cv.h, ctx.y0, ctx.L
    u = H / 128.0
    keep = getattr(cv, "tex_keep", None)
    if keep is None:
        keep = cv.tex_keep = set()
    sun_right = ctx.sun[0] >= W / 2
    autumn = scene.get("season") == "autumn"
    from . import nature as _nat
    if _nat.on("nt_treeline"):   # wave 19 (nature): far trees as 1-3 scalloped group masses, not a row of round bushes
        cols = [(64, 116, 58)] if not autumn else [(206, 120, 50)]
        ng, nb = _nat.treeline_groups(cv, ctx, scene, rng, keep, cols, night=scene.get("time") == "night")
        trace.append("nature: far-shore trees as %d group masses (%d bumps)" % (ng, nb))
        return
    x = -rng.uniform(0, 6) * u
    k = 0
    while x < W + 6 * u:
        r = rng.uniform(4, 8) * u
        col = rng.choice([(64, 116, 58), (78, 130, 64), (56, 100, 60)]) if not autumn else \
            rng.choice([(206, 120, 50), (190, 90, 40), (220, 170, 60)])
        if scene.get("time") == "night":
            col = _sc(col, .45)
        col = _mix(col, ctx.haze_color, .25)
        for q in range(int(r * .8)):
            _put(cv, y0 - q, x, L.ground((90, 70, 56)), keep)
        _bush(cv, x, y0 - r * .9, r, col, sun_right, L.ground, keep, seed=k * 11 + 3)
        x += r * rng.uniform(1.1, 2.0)
        k += 1
    trace.append("world: trees along the far shore of the pond / lake")


def lake(cv, ctx, scene, rng, trace, bank_frac=.62):
    """rule (lake): a lake in a mountain / forest / meadow scene - water from the horizon down to a near grassy bank,
    mirroring the range / trees / sky above it"""
    from .scenes import water_colors
    W, H, y0, L = cv.w, cv.h, ctx.y0, ctx.L
    u = H / 128.0
    wf, wn = water_colors(scene)
    bank = y0 + (H - y0) * bank_frac
    reflect(cv, ctx, scene, rng, y0 + 1, H, (wf, wn))
    # near bank: a gently curving grassy shore with a pale sandy lip
    pts = [(x, bank + u * (2.2 * math.sin(x / W * 9 + 1.3) + 1.1 * math.sin(x / W * 23))) for x in range(0, W + 4, 2)]
    gl = L.ground((118, 164, 84))
    gd = L.ground((70, 116, 54))
    lip = L.ground((206, 190, 146))
    for x in range(W):
        by = pts[min(len(pts) - 1, x // 2)][1]
        for y in range(int(by), H):
            if cv.ids[y][x]:
                continue
            p = cv.px[y][x]
            c = lip if y < by + max(1, 1.2 * u) else _mix(gl, gd, (y - by) / max(1, H - by))
            p[0], p[1], p[2] = c
    ctx.water_rows = (y0 + 1, bank)
    ctx.waterline = True
    trace.append("world: lake -> mirror of the range / trees above, near grassy bank")


def harbour_town(cv, ctx, scene, rng, trace):
    """rule (harbour): a harbour is a little town on the far shore (colourful houses at the waterline, a church
    tower) and a wooden jetty on posts reaching into the water from one side"""
    W, H, y0, L = cv.w, cv.h, ctx.y0, ctx.L
    u = H / 128.0
    hz = ctx.haze_color
    # town on the far shore
    x = -rng.uniform(0, W * .04)
    tower = rng.uniform(.2, .8) * W
    while x < W:
        bw = W * rng.uniform(.04, .07)
        bh = H * rng.uniform(.04, .08)
        wall = L.ground(_mix(rng.choice(FACADES), hz, .12))
        roof = L.ground(_mix(rng.choice(ROOFS), hz, .12))
        _rectp(cv, x, y0 - bh, x + bw, y0 + 1, wall)
        cv.poly([(x - .5, y0 - bh), (x + bw / 2, y0 - bh - bw * .45), (x + bw + .5, y0 - bh)], roof)
        if scene.get("time") == "night":
            for j in range(2):
                _rectp(cv, x + bw * (.25 + .4 * j), y0 - bh * .6, x + bw * (.25 + .4 * j) + max(1, u * .8), y0 - bh * .35,
                       (255, 212, 120))
        else:
            _rectp(cv, x + bw * .35, y0 - bh * .55, x + bw * .35 + max(1, u * .8), y0 - bh * .3, _mix((70, 80, 100), hz, .3))
        if abs(x - tower) < bw:
            th = H * .16
            _rectp(cv, x + bw * .3, y0 - th, x + bw * .7, y0 - bh, _mix((226, 220, 206), hz, .3))
            cv.poly([(x + bw * .25, y0 - th), (x + bw * .5, y0 - th - bw * .9), (x + bw * .75, y0 - th)], _mix((90, 70, 70), hz, .3))
        x += bw
    _rectp(cv, 0, y0 - max(1, .8 * u), W, y0 + 1, _mix((150, 140, 130), hz, .3))   # quay wall along the shore
    trace.append("world: harbour -> town on the far shore")


def jetty(cv, ctx, scene, rng, trace):
    """a wooden jetty on posts running from one side of the frame toward the far shore"""
    W, H, y0, L = cv.w, cv.h, ctx.y0, ctx.L
    u = H / 128.0
    keep = getattr(cv, "tex_keep", None)
    if keep is None:
        keep = cv.tex_keep = set()
    side = -1 if ctx.sun[0] > W / 2 else 1
    wood = (150, 110, 76)
    D = H - y0
    for y in range(int(y0 + D * .25), H):
        t = (y - y0) / D
        xa = W * (.5 + side * .5) - side * W * .02
        xw = W * (.06 + .26 * t)
        xb = xa - side * xw
        lo, hi = min(xa, xb), max(xa, xb)
        board = int((1 / t) / .05) % 2
        c = wood if board else _sc(wood, .9)
        if int(1 / t / .05 * 4) % 4 == 0 and t > .5:
            c = _sc(wood, .7)
        for x in range(int(lo), int(hi) + 1):
            if 0 <= x < W and not cv.ids[y][x]:
                p = cv.px[y][x]
                p[0], p[1], p[2] = L.ground(c)
                keep.add((y, x))
        # posts under the inner edge
        if int((1 / t) / .2 * 10) % 10 == 0:
            px_ = int(xb)
            for k in range(int(5 * u * t) + 2):
                if 0 <= px_ < W and y + k < H and not cv.ids[y + k][px_]:
                    p = cv.px[y + k][px_]
                    p[0], p[1], p[2] = L.ground((90, 64, 46))
                    keep.add((y + k, px_))
    trace.append("world: jetty on posts")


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


def _row_things(cv, ctx, spec, crop, vx, Pn, bl, D, u, keep, G, tcol, scene=None):
    """things standing in the rows at regular steps, projected and drawn far to near: sunflower heads, vine posts,
    tulip heads"""
    W, H, y0 = cv.w, cv.h, ctx.y0
    sxl = 1 if ctx.sun[0] >= W / 2 else -1
    items = []
    n_rows = int(W / (Pn * .02)) + 4
    j = 0
    step = {"sunflower": .7, "tulip": .32, "corn": .45, "vine": 1.0, "orchard": 3.2}.get(crop, 1.0)
    while True:
        depth = 1 + j * (bl * step)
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
        elif crop == "vine":
            # a vine = a leafy bush on the row's wire; a post every third plant; near vines show their clumps
            ph = max(2, int(5.5 * u * t * 1.6))
            if j % 3 == 0:
                for k in range(int(ph * 1.25)):
                    _put(cv, y - k, x - ph * .3, G((112, 86, 62)), keep)
            if t > .3:
                _bush(cv, x, y - ph * .55, ph * .55, spec["plant"], sxl > 0, G, keep, seed=idx * 31 + j)
            for k in range(-int(ph * .7), int(ph * .7) + 1):
                if t > .3 and _h(idx, j, k) < .5:
                    _put(cv, y - ph * 1.1, x + k, G((90, 80, 70)), keep)   # the wire
        elif crop == "corn" and t > .3:
            # corn: a tall stalk with arching leaves and a pale tassel on top (near rows are a wall of stalks)
            ph = int(13 * u * t * 1.4)
            for k in range(ph):
                _put(cv, y - k, x, G(spec["dark"] if k < ph * .3 else spec["plant"]), keep)
                if k > ph * .25 and k % max(2, int(3 * u * t + 1)) == 0:
                    s_ = 1 if (k // max(2, int(3 * u * t + 1))) % 2 else -1
                    for q in range(int(3 * u * t) + 2):
                        _put(cv, y - k + q * .5 - (q > 1), x + s_ * (q + 1), G(spec["light"] if s_ == sxl else spec["plant"]), keep)
            for q in range(max(1, int(2 * u * t))):
                _put(cv, y - ph - q, x + (q % 2), G((226, 206, 130)), keep)
        elif crop == "orchard":
            # a fruit tree in its row: a short trunk and a round crown of leaf masses (blossom pink in spring), fruit dots
            crown, shade, fruit = ORCHARD_KINDS[(scene or {}).get("orchard_kind", "apple")]
            r = max(2.0, 9 * u * t * 1.3)
            th = r * 1.1
            for k in range(int(th)):
                for q in range(-max(1, int(r * .12)), max(1, int(r * .12)) + 1):
                    _put(cv, y - k, x + q, G((96, 70, 52) if q * sxl <= 0 else (122, 92, 66)), keep)
            _bush(cv, x, y - th - r * .5, r, crown, sxl > 0, G, keep, seed=idx * 17 + j)
            if fruit and r > 4:
                for q in range(int(r * .8)):
                    a_ = _h(idx, j, q) * 6.28
                    d_ = r * .75 * math.sqrt(_h(idx, j, q, 1))
                    _put(cv, y - th - r * .5 + math.sin(a_) * d_ * .7, x + math.cos(a_) * d_, G(fruit), keep)
            for q in range(-int(r * .9), int(r * .9) + 1):   # the crown's shadow on the grass
                _put(cv, y + 1, x + q + sxl * -2, G(_sc(spec["gap"], .72)), keep)
        elif crop == "tulip":
            if Pn * t < 5:
                continue   # far rows: colour stripes (drawn with the rows)
            # one bloom per step: a cup of three petals on a stem, lit on the sun side
            r = max(1.0, 1.25 * u * t * 1.5)
            base = tcol[idx % len(tcol)]
            x += (_h(idx, j, 7) - .5) * Pn * t * spec["fill"] * .5
            cy = y - r * 2.2
            for k in range(int(r * 1.8)):
                _put(cv, y - k, x, G(spec["dark"]), keep)
            for dy in range(-int(r * 1.3), 1):
                half = r * (.55 + .45 * (1 - (dy / max(1.0, r * 1.3)) ** 2)) if dy > -r * 1.1 else r * .6
                for dx in range(-int(half), int(half) + 1):
                    notch = dy < -r * .9 and abs(dx) < half * .3
                    c = base if dx * sxl >= 0 else _sc(base, .78)
                    if dy < -r * .8 and dx * sxl > 0:
                        c = _mix(base, (255, 250, 236), .3)
                    if not notch:
                        _put(cv, cy + dy, x + dx, G(c), keep)
