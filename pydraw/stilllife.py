"""Still-life painter (wave 14, stilllife lane). Knob: PYDRAW_EXP still=0 = master (the general layout path).

A still life ("a bowl of oranges on a table", "a vase of tulips and a book", "three lemons and a blue jug") is drawn the
way a still-life painter builds it, not as tokens standing in a room:

  camera     eye a little above the table (elevation ~22 deg), the table's back edge ~half way down, its front edge with
             the lit lip and the dark front face as the foreground band; a backdrop wall with a light falloff (light
             side brighter, top darker), or a dark backdrop (chiaroscuro) - always a dark one under candle light
  group      a triangle: the tallest thing back and off-centre (away from the window), the main container in the middle,
             small loose things in front overlapping it, one fruit rolled out toward the edge
  construction  every object is built from volumes with analytic normals, in table coordinates (cm): fruit and vessels
             are surfaces of revolution from a profile (apple, pear, lemon, egg / bowl, vase, jug, bottle, cup, jar,
             teapot, basket, candle), stems / handles / spouts are swept tubes, petals / leaves / cloth / book faces are
             parametric surfaces; all of them are point-splatted into one z-buffer, so contents sit IN their
             container (bowl back wall, the heap, the front wall over the heap) and things overlap correctly
  light      ONE window light from the side (cool daylight, warm shadows) or a candle (warm point light): a shadow map
             gives real cast shadows (fruit on the bowl, the vase on the wall, objects on the cloth)
  value plan per object the painter's 5 values: light, halftone, core shadow (the darkest band, just past the
             terminator), shadow, reflected light (lifted by the table / cloth colour on the down-facing shadow side),
             then one sharp highlight on glossy skins, glaze, metal and glass; contact occlusion where things touch
  materials  glass = what is behind seen through it, tinted, darker toward the edges, a vertical window streak + a small
             second highlight; dark wine-bottle glass is painted opaque with strong highlights; glaze / metal specular;
             cloth folds hang over the table edge with a hem, checks follow the folds
  edges      pixel look: an outline only where a nearer thing meets a farther one (found), in the object's own darkest
             hue; lost on the lit side against a darker backdrop; no outline on glass and flames

Entry point: paint(scene, text, R, seed, renderer, trace) -> HxWx3 float array or None (not a still life).
"""
import math
import os
import re
import numpy as np

_EXP = dict(kv.split("=") for kv in os.environ.get("PYDRAW_EXP", "").split(",") if "=" in kv)


def on(name="still"):
    if _EXP.get("still", "1") == "0":
        return False
    return _EXP.get(name, "1") != "0"


# wave 19 (things lane, rule R16): new behaviour is default OFF until the lead turns it on; PYDRAW_EXP th_<name>=1 = on
TH_OFF_BY_DEFAULT = {"th_ground", "th_table", "th_group", "th_board"}


def on_th(name):
    if _EXP.get("still", "1") == "0":
        return False
    return _EXP.get(name, "0" if name in TH_OFF_BY_DEFAULT else "1") != "0"


# ------------------------------------------------------------------------------------------------ vocabulary
FRUIT = {"olive", "roll", "apple", "pear", "orange", "lemon", "lime", "peach", "plum", "cherry", "grapes", "strawberry", "egg", "onion",
         "tomato", "banana", "mango", "kiwi", "walnut", "garlic", "potato", "radish", "apricot", "fig", "pomegranate",
         "cookie", "sweet"}
VESSELS = {"frying pan", "bowl", "vase", "basket", "jar", "plate", "cup", "mug", "wine glass", "glass", "bottle", "pitcher", "teapot",
           "cooking pot", "candle", "book", "bread", "tea", "coffee", "milk", "juice", "bouquet"}
FLOWERS = {"rose", "tulip", "sunflower", "daisy", "flower", "lily", "peony", "poppy", "lavender", "carnation", "wildflower",
           "anemone", "iris", "marigold", "dahlia", "orchid"}
SUPPORTS = {"dining table", "table", "desk", "kitchen table", "coffee table", "counter", "shelf", "windowsill", "tablecloth",
            "napkin", "window", "still life", "still", "tray"}
CONTAINERS = {"bowl": "bowl", "dish": "bowl", "vase": "vase", "basket": "basket", "jar": "jar", "plate": "plate",
              "cup": "cup", "mug": "mug", "glass": "wine glass", "pitcher": "pitcher", "jug": "pitcher", "bottle": "bottle",
              "pot": "cooking pot", "bucket": "basket", "crate": "basket", "platter": "plate", "tray": "plate",
              "teacup": "cup", "bunch": "bunch", "bouquet": "vase", "pile": "pile", "heap": "pile"}
# content nouns (as typed, singular or plural) -> painter kind
CONTENT = {"fruit": "fruit", "fruits": "fruit", "apple": "apple", "apples": "apple", "pear": "pear", "pears": "pear",
           "orange": "orange", "oranges": "orange", "lemon": "lemon", "lemons": "lemon", "lime": "lime", "limes": "lime",
           "peach": "peach", "peaches": "peach", "plum": "plum", "plums": "plum", "cherry": "cherry", "cherries": "cherry",
           "grape": "grapes", "grapes": "grapes", "strawberry": "strawberry", "strawberries": "strawberry",
           "egg": "egg", "eggs": "egg", "onion": "onion", "onions": "onion", "tomato": "tomato", "tomatoes": "tomato",
           "banana": "banana", "bananas": "banana", "apricot": "apricot", "apricots": "apricot", "fig": "fig", "figs": "fig",
           "sweets": "sweet", "sweet": "sweet", "candy": "sweet", "candies": "sweet", "marbles": "sweet",
           "cookies": "cookie", "cookie": "cookie", "biscuits": "cookie", "biscuit": "cookie",
           "flowers": "flower", "flower": "flower", "roses": "rose", "rose": "rose", "tulips": "tulip", "tulip": "tulip",
           "sunflowers": "sunflower", "sunflower": "sunflower", "daisies": "daisy", "daisy": "daisy", "lilies": "lily",
           "peonies": "peony", "poppies": "poppy", "lavender": "lavender", "carnations": "carnation",
           "wildflowers": "wildflower", "anemones": "anemone", "dahlias": "dahlia", "marigolds": "marigold",
           "water": "water", "wine": "wine", "milk": "milk", "tea": "tea", "coffee": "coffee", "juice": "juice",
           "honey": "honey", "jam": "jam", "olive oil": "oil", "oil": "oil", "soup": "soup", "walnuts": "walnut",
           "nuts": "walnut", "potatoes": "potato", "garlic": "garlic", "bread": "roll", "rolls": "roll", "loaves": "roll",
           "buns": "roll", "olives": "olive", "olive": "olive", "pickles": "olive", "beans": "olive", "coffee beans": "walnut"}
PLACE_OK = {None, "table", "room", "studio", "kitchen"}
ROOM_WORDS = r"\b(?:in|inside|at)\s+(?:a|an|the)\s+(?:\w+\s+){0,2}(?:kitchen|room|bedroom|bathroom|cafe|restaurant|office|" \
             r"library|studio|bakery|shop|market|garden|park|field|meadow|forest|beach|grass|street|picnic)\b"
LIVING = r"\b(?:cat|dog|kitten|puppy|bird|man|woman|girl|boy|child|person|people|mouse|parrot|hand|hands)s?\b"


_TXT = [""]


PEOPLE = {"man", "woman", "men", "women", "girl", "boy", "child", "kid", "baby", "person", "people", "lady", "gentleman", "sailor",
          "fisherman", "farmer", "chef", "cook", "baker", "king", "queen", "prince", "princess", "knight", "wizard", "witch", "pirate",
          "soldier", "doctor", "nurse", "teacher", "student", "artist", "painter", "musician", "dancer", "grandmother", "grandfather",
          "grandma", "grandpa", "mother", "father", "mom", "dad", "son", "daughter", "family", "couple", "friends", "monk", "nun",
          "priest", "old", "elderly", "toddler", "teenager", "student", "cowboy", "astronaut", "robot", "clown", "detective",
          "scientist", "worker", "waiter", "waitress", "shopkeeper", "merchant", "beggar", "hunter", "shepherd", "miner", "captain",
          "viking", "samurai", "ninja", "monster", "ghost", "elf", "dwarf", "fairy", "mermaid", "zombie", "vampire"}
_ANIMALS = []


def _alive(t):
    """rule: a person (any role word) or an animal anywhere in the prompt sends it to the general path - the parser can drop
    them ("an old sailor with a pipe" parses to just the pipe)"""
    from .characters import ROLE_KIT
    words = set(re.findall(r"[a-z]+", t))
    words |= {w[:-1] for w in words if w.endswith("s")} | {w[:-2] for w in words if w.endswith("es")}
    if words & (PEOPLE - {"old"}) or words & set(ROLE_KIT):
        return True
    if not _ANIMALS:
        from .registry import CONCEPTS
        _ANIMALS.append({k for k, v in CONCEPTS.items() if v.get("animal") and " " not in k})
    return bool(words & _ANIMALS[0])


def _ent_kind(e):
    c = e["concept"]
    if c.startswith("sim item=book"):
        return "books"
    if c == "saucer":
        return "skip"   # a cup already stands on its saucer
    if c == "sunglasses" and re.search(r"\bglass(?:es)? of\b", _TXT[0]):
        return "wine glass"   # "two glasses of wine" (the parser read "glasses" as eyewear)
    if c in ("milk", "juice", "water") and re.search(r"\bglass of (?:milk|juice|water)\b", _TXT[0]):
        return "tumbler"
    if c in ("coffee", "tea", "milk", "juice"):
        return "cup"
    if c in ("cup", "mug"):
        return "cup"
    if c == "bouquet":
        return "vase"
    if c in ("dining table", "table", "desk", "kitchen table", "coffee table", "counter", "shelf"):
        return "table"
    if on_th("th_board") and re.search(r"\b(?:cutting|chopping|bread|cheese|wooden) ?board\b", c + " " + (e.get("word") or "")):
        return "table"   # (w19 things, th_board) "on a cutting board": the board is the support the things lie on
    if c in ("tablecloth", "napkin"):
        return "cloth"
    if c in ("window", "windowsill"):
        return "window"
    if c in ("still life", "still"):
        return "skip"
    if c in FRUIT or c in VESSELS or c in FLOWERS:
        return c
    return None


def plan(scene, text):
    """the still life to paint, or None. Rule: every entity is a tabletop thing this painter knows, nothing alive,
    no outdoor place, no room the prompt puts us IN."""
    if not on():
        return None
    t = " ".join((text or "").lower().split())
    _TXT[0] = t
    ents = scene.get("entities") or []
    if not ents or scene.get("style") in ("abstract", "silhouette", "neon"):
        return None
    if scene.get("place") not in PLACE_OK or re.search(LIVING, t) or _alive(t):
        return None
    m_ = re.search(ROOM_WORDS, t)
    if m_ and not re.search(r"\b(?:kitchen|pantry)\b", m_.group(0)):
        return None
    rm = re.match(r"(?:an?|the)\s+(?:\w+\s+){0,2}(kitchen|room|bedroom|bathroom|cafe|restaurant|office|library|studio|bakery|"
                  r"shop|market|pantry|cellar|dining room|living room)\b", t)
    kitchen = bool(re.search(r"\b(?:kitchen|pantry)\b", t))
    if rm and rm.group(1) not in ("kitchen", "pantry"):
        return None   # "a bedroom with a vase": the ROOM is the subject, not a tabletop close-up
    from .registry import CONCEPTS
    kinds = []
    for e in ents:
        k = _ent_kind(e)
        if k is None:
            c = CONCEPTS.get(e["concept"], {})
            # rule (stillbill): another tabletop thing (cheese, skull, knife, clock...) is drawn by its own concept
            # and stood into the still life as a lit card; anything alive / big still sends the prompt to the general path
            if on("stillbill") and c.get("setting") == "table" and not c.get("animal") and c.get("height", 1) <= .45:
                k = "bill"
            else:
                return None
        kinds.append(k)
    objs = [(k, e) for k, e in zip(kinds, ents) if k not in ("table", "cloth", "window", "skip")]
    if not objs and not re.search(r"\b(?:%s) of\b" % "|".join(CONTAINERS), t):
        return None
    P = {"objects": [], "cloth": None, "window": "window" in kinds or bool(re.search(r"\bwindow ?sill|\bby (?:a|the) window", t)),
         "sill": bool(re.search(r"\bwindow ?sill|\bsill\b", t)), "text": t,
         "table_mat": None, "time": scene.get("time", "day")}
    if kitchen:
        # rule (r5): "a kitchen with copper pots" keeps the still-life drawing; the kitchen is its backdrop (counter,
        # tiled splashback, a rail of hanging pans, a bright window as the light)
        P["kitchen"] = True
        P["window"] = True
    for k, e in zip(kinds, ents):
        if k == "table":
            P["table_mat"] = e.get("material") or e.get("color")
            if "board" in (e.get("concept") or "") + (e.get("word") or ""):
                P["board"] = True
        if k == "cloth":
            P["cloth"] = {"kind": e["concept"], "color": e.get("color")}
    if P["cloth"] is None and re.search(r"\b(?:cloth|drapery|drape|linen|tablecloth|napkin)\b", t):
        P["cloth"] = {"kind": "cloth", "color": None}
    if P["cloth"] is not None:
        P["cloth"]["check"] = bool(re.search(r"\b(?:check|checked|checkered|chequered|gingham|plaid|tartan)\b", t))
        P["cloth"]["full"] = P["cloth"]["kind"] == "tablecloth" or "tablecloth" in t
        cm = re.search(r"\b(%s)\s+(?:\w+\s+)?(?:cloth|tablecloth|napkin|linen|drapery)" % "|".join(_colors()), t)
        if cm and not P["cloth"].get("color"):
            P["cloth"]["color"] = cm.group(1)
    used = set()
    for k, e in objs:
        o = {"kind": k, "count": max(1, int(e.get("count") or 1)), "color": e.get("color"), "contents": None,
             "material": e.get("material"), "word": e.get("word") or e["concept"]}
        if k == "books":
            m = re.search(r"n=(\d+)", e["concept"])
            o["count"] = int(m.group(1)) if m else 4
            o["stack"] = "mode=stack" in e["concept"] or "pile" in e["concept"]
            o["kind"] = "book"
        if e["concept"] in ("coffee", "tea", "milk", "juice"):
            o["contents"] = {"kind": e["concept"], "color": None}
        if k in ("wine glass", "tumbler") and e["concept"] in ("sunglasses", "milk", "juice", "water"):
            o["color"] = None
            mm = re.search(r"\bglass(?:es)? of (\w+)", t)
            o["contents"] = {"kind": CONTENT.get(mm.group(1), "wine") if mm else "wine", "color": None}
        if k == "bill":
            o["concept"] = e["concept"]
            o["ent"] = e
        P["objects"].append(o)
    # rule: "apples in a bowl": a loose content entity related IN a container becomes its contents
    for si, rel, oi in scene.get("relations") or []:
        if rel in ("in", "in_a", "inside") and si < len(kinds) and oi < len(kinds):
            ks, ko = kinds[si], kinds[oi]
            if (ks in FRUIT or ks in FLOWER_KINDS or ks == "grapes") and ko in ("bowl", "basket", "vase", "jar", "plate", "cooking pot"):
                host = next((o for o in P["objects"] if o["kind"] == ko and not o["contents"]), None)
                src = next((o for o in P["objects"] if o["kind"] == ks), None)
                if host is not None and src is not None:
                    host["contents"] = {"kind": ks, "color": src.get("color")}
                    P["objects"].remove(src)
    # rule: "X of Y": the container X holds Y (the parser keeps only X)
    for m in re.finditer(r"\b(%s)\s+of\s+((?:\w+\s+){0,3}?)(%s)\b" % ("|".join(sorted(CONTAINERS, key=len, reverse=True)),
                                                                    "|".join(sorted(CONTENT, key=len, reverse=True))), t):
        cont, adjs, noun = CONTAINERS[m.group(1)], m.group(2).split(), CONTENT[m.group(3)]
        col = next((a for a in adjs if a in _colors()), None)
        host = None
        for o in P["objects"]:
            if id(o) in used:
                continue
            if o["kind"] == cont or (cont == "vase" and o["kind"] in ("vase", "bouquet")) or \
                    (cont == "cup" and o["kind"] == "cup") or (cont == "wine glass" and o["kind"] in ("wine glass", "tumbler")):
                host = o
                break
        if host is None and cont in ("bunch", "pile"):
            # "a bunch of grapes / flowers", "a pile of apples": the content itself, loose (flowers: in a vase)
            if noun in FLOWER_KINDS:
                host = {"kind": "vase", "count": 1, "color": None, "contents": None, "material": None, "word": "vase"}
            else:
                P["objects"] = [o for o in P["objects"] if o["kind"] != noun]
                host = {"kind": noun, "count": 1 if noun == "grapes" else 5, "color": col, "contents": None,
                        "material": None, "word": noun}
                P["objects"].append(host)
                used.add(id(host))
                continue
            P["objects"].append(host)
        if host is None:
            host = {"kind": cont, "count": 1, "color": None, "contents": None, "material": None, "word": cont}
            P["objects"].append(host)
        used.add(id(host))
        if host.get("color") and not re.search(r"\b%s\s+(?:\w+\s+)?%s\s+of\b" % (re.escape(host["color"]), re.escape(m.group(1))), t):
            host["color"] = None   # "a vase of red roses": red belongs to the roses (the parser put it on the vase)
        host["contents"] = {"kind": noun, "color": col}
        # the parser may also have kept the content as its own loose entity ("a basket of apples" -> apple): fold it in
        P["objects"] = [o for o in P["objects"] if not (o is not host and o["kind"] == noun and id(o) not in used
                                                       and not o.get("contents"))]
    if re.search(r"\bfruit bowl\b", t):
        for o in P["objects"]:
            if o["kind"] == "bowl" and not o["contents"]:
                o["contents"] = {"kind": "fruit", "color": None}
    if re.search(r"\b(?:bowl|vase|jar)\s+of\s+(\w+)", t) and not any(o["contents"] for o in P["objects"]):
        w = re.search(r"\b(?:bowl|vase|jar)\s+of\s+(\w+)", t).group(1)
        if w not in CONTENT and w not in _colors():
            return None   # "a bowl of soup / ramen / ..." - a content this painter cannot draw: leave it to the general path
    if not P["objects"]:
        return None
    if len(P["objects"]) > 7:
        return None
    if re.search(r"\b(?:candle ?lit|candlelight|by candle|at night|night)\b", t) or any(o["kind"] == "candle" for o in P["objects"]):
        P["candle"] = any(o["kind"] == "candle" for o in P["objects"])
    return P


FLOWER_KINDS = {"flower", "rose", "tulip", "sunflower", "daisy", "lily", "peony", "poppy", "lavender", "carnation",
                "wildflower", "anemone", "dahlia", "marigold"}


def _colors():
    from .understanding import COLORS
    return COLORS


# ------------------------------------------------------------------------------------------------ small maths
def _nrm(v):
    v = np.asarray(v, float)
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9)


def _mix(a, b, t):
    a, b = np.asarray(a, float), np.asarray(b, float)
    t = np.asarray(t, float)
    if t.ndim:
        t = t[..., None]
    return a + (b - a) * t


class Noise:
    def __init__(self, seed):
        self.g = np.random.RandomState(seed & 0x7fffffff).rand(64, 64)

    def __call__(self, u, v):
        """smooth value noise, tiles every 64"""
        u, v = np.asarray(u, float), np.asarray(v, float)
        i, j = np.floor(u).astype(int), np.floor(v).astype(int)
        fu, fv = u - i, v - j
        fu, fv = fu * fu * (3 - 2 * fu), fv * fv * (3 - 2 * fv)
        g = self.g
        a, b = g[i % 64, j % 64], g[(i + 1) % 64, j % 64]
        c, d = g[i % 64, (j + 1) % 64], g[(i + 1) % 64, (j + 1) % 64]
        return (a * (1 - fu) + b * fu) * (1 - fv) + (c * (1 - fu) + d * fu) * fv


def _rot_y(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def _rot_z(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def _rot_x(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


# material codes
MATTE, SKIN, GLAZE, GLASS, METAL, CLOTH, PAPER, FLAME, LIQUID, DARKGLASS, WAX, STRAW, WOOD = range(13)
#              spec threshold, spec mix, shadow lift (bounce), gloss2
MAT = {MATTE: (2, 0, 1.0), SKIN: (.986, .6, 1.0), GLAZE: (.983, .95, 1.1), GLASS: (.97, 1, 1), METAL: (.95, 1, 1.25),
       CLOTH: (2, 0, 1.15), PAPER: (2, 0, 1.0), FLAME: (2, 0, 0), LIQUID: (.975, .9, 1), DARKGLASS: (.96, 1, 1.2),
       WAX: (2, 0, 1.3), STRAW: (2, 0, 1.0), WOOD: (.995, .3, 1.0)}


# ------------------------------------------------------------------------------------------------ geometry builders
class Geo:
    """a growing list of surface samples: world position, normal, base colour, material, object id"""

    def __init__(self):
        self.P, self.N, self.C, self.M, self.I = [], [], [], [], []

    def add(self, P, N, C, mat, oid):
        P = P.reshape(-1, 3)
        N = N.reshape(-1, 3)
        C = np.broadcast_to(np.asarray(C, float), P.shape[:-1] + (3,)) if np.asarray(C).ndim == 1 else C.reshape(-1, 3)
        self.P.append(P)
        self.N.append(N)
        self.C.append(np.asarray(C, float).reshape(-1, 3))
        self.M.append(np.full(len(P), mat, np.int16) if np.isscalar(mat) else np.asarray(mat, np.int16).reshape(-1))
        self.I.append(np.full(len(P), oid, np.int32))

    def arrays(self):
        if not self.P:
            z = np.zeros((0, 3))
            return z, z, z, np.zeros(0, np.int16), np.zeros(0, np.int32)
        return (np.concatenate(self.P), np.concatenate(self.N), np.concatenate(self.C), np.concatenate(self.M),
                np.concatenate(self.I))


def _profile(pts, smooth=3):
    """(y, r) control points bottom -> top, Chaikin-smoothed, arc length"""
    P = np.array(pts, float)
    for _ in range(smooth):
        if len(P) < 3:
            break
        Q = P[:-1] * .75 + P[1:] * .25
        R = P[:-1] * .25 + P[1:] * .75
        P = np.vstack([P[:1], np.column_stack([Q, R]).reshape(-1, 2), P[-1:]])
    seg = np.hypot(*np.diff(P, axis=0).T)
    s = np.concatenate([[0], np.cumsum(seg)])
    return P, s


def revolve(G, pts, xf, s_px, colour, mat, oid, inward=False, rmod=None, smooth=3, theta=(0, 2 * math.pi), dens=2.3):
    """a surface of revolution about the local y axis. pts = (y, r) bottom -> top in world units. xf = (Rm, T).
    colour(theta, v (0..1 along the profile), y, r) -> (..., 3) or an rgb triple"""
    P, s = _profile(pts, smooth)
    L = s[-1]
    rmax = max(P[:, 1].max(), .05)
    n_p = max(6, int(L * s_px * dens))
    n_t = max(10, int((theta[1] - theta[0]) * rmax * s_px * dens))
    ss = np.linspace(0, L, n_p)
    y = np.interp(ss, s, P[:, 0])
    r = np.interp(ss, s, P[:, 1])
    dy, dr = np.gradient(y), np.gradient(r)
    ln = np.hypot(dy, dr) + 1e-9
    nr, ny = dy / ln, -dr / ln
    if inward:
        nr, ny = -nr, -ny
    th = np.linspace(theta[0], theta[1], n_t, endpoint=False)
    TH, Y = np.meshgrid(th, y, indexing="ij")
    Rr = np.broadcast_to(r, TH.shape).copy()
    if rmod is not None:
        Rr = Rr * rmod(TH, Y)
    NR, NY = np.broadcast_to(nr, TH.shape), np.broadcast_to(ny, TH.shape)
    loc = np.stack([Rr * np.sin(TH), Y, Rr * np.cos(TH)], -1)
    nrm = np.stack([NR * np.sin(TH), NY, NR * np.cos(TH)], -1)
    V = np.broadcast_to(ss / max(L, 1e-6), TH.shape)
    C = colour(TH, V, Y, Rr) if callable(colour) else np.asarray(colour, float)
    if np.asarray(C).ndim == 1:
        C = np.broadcast_to(C, TH.shape + (3,))
    Rm, T = xf
    G.add(loc @ Rm.T + T, nrm @ Rm.T, np.asarray(C, float), mat, oid)
    return y, r


def open_vessel(G, pts, thick, xf, s_px, colour, inner_colour, mat, oid, rmod=None, theta=(0, 2 * math.pi), inner_mat=None):
    """outer wall + inner wall (the profile offset inward along its normal) + a rim ring"""
    P, s = _profile(pts)
    revolve(G, P.tolist(), xf, s_px, colour, mat, oid, rmod=rmod, smooth=0, theta=theta)
    d = np.gradient(P, axis=0)
    ln = np.hypot(d[:, 0], d[:, 1]) + 1e-9
    nr, ny = d[:, 0] / ln, -d[:, 1] / ln
    Pin = np.column_stack([P[:, 0] - ny * thick, P[:, 1] - nr * thick])
    Pin = Pin[(Pin[:, 0] >= thick * .9) & (Pin[:, 1] >= 0)]
    if len(Pin) > 2:
        Pin = np.vstack([[Pin[0, 0], 0.0], Pin])
        revolve(G, Pin.tolist(), xf, s_px, inner_colour, inner_mat if inner_mat is not None else mat, oid, inward=True,
                rmod=rmod, smooth=0, theta=theta)
    # rim: a rounded lip from the inner to the outer top edge
    yt, ro = P[-1, 0], P[-1, 1]
    ri = Pin[-1, 1] if len(Pin) > 2 else ro - thick
    rim = [(yt - thick * .2, ri), (yt + thick * .15, (ri + ro) / 2), (yt - thick * .2, ro)]
    rim = [(yt - .01, ri), (yt + thick * .3, ri + (ro - ri) * .3), (yt + thick * .3, ri + (ro - ri) * .7), (yt - .01, ro)]
    # the lip is a revolve whose "profile" runs outward over the top
    Pr = np.array(rim)
    # rule: the rim lip catches the light - one step lighter than the body, so a dark cup keeps its ellipse
    lip = (lambda *a: _mix(colour(*a), (250, 246, 238), .22)) if callable(colour) else _mix(colour, (250, 246, 238), .22)
    revolve(G, Pr[::-1].tolist(), xf, s_px, lip, mat, oid, rmod=rmod, smooth=1, theta=theta)
    return P


def tube(G, path, radius, xf, s_px, colour, mat, oid, caps=False):
    """a swept circle along a 3D path (local coords); radius = scalar or per-point"""
    path = np.asarray(path, float)
    seg = np.linalg.norm(np.diff(path, axis=0), axis=1)
    s = np.concatenate([[0], np.cumsum(seg)])
    L = s[-1]
    if L <= 0:
        return
    n = max(4, int(L * s_px * 2.3))
    ss = np.linspace(0, L, n)
    Pp = np.stack([np.interp(ss, s, path[:, k]) for k in range(3)], -1)
    rad = np.interp(ss, s, np.broadcast_to(np.asarray(radius, float), (len(path),)))
    Tn = _nrm(np.gradient(Pp, axis=0))
    ref = np.where(np.abs(Tn[:, 1:2]) > .9, np.array([[1.0, 0, 0]]), np.array([[0, 1.0, 0]]))
    B1 = _nrm(np.cross(Tn, ref))
    B2 = _nrm(np.cross(Tn, B1))
    m = max(6, int(2 * math.pi * max(rad.max(), .05) * s_px * 2.3))
    a = np.linspace(0, 2 * math.pi, m, endpoint=False)
    Nn = np.cos(a)[None, :, None] * B1[:, None, :] + np.sin(a)[None, :, None] * B2[:, None, :]
    Pt = Pp[:, None, :] + Nn * rad[:, None, None]
    V = np.broadcast_to((ss / L)[:, None], Pt.shape[:2])
    C = colour(V) if callable(colour) else np.asarray(colour, float)
    if np.asarray(C).ndim == 1:
        C = np.broadcast_to(C, Pt.shape[:2] + (3,))
    elif C.ndim == 2:
        C = np.broadcast_to(C[:, None, :], Pt.shape[:2] + (3,))
    Rm, T = xf
    G.add(Pt @ Rm.T + T, Nn @ Rm.T, np.asarray(C, float), mat, oid)


def surface(G, fn, nu, nv, xf, colour, mat, oid, two_sided=True, flip=False):
    """a parametric surface fn(U, V) -> (..., 3) local points; normals by finite differences"""
    u = np.linspace(0, 1, max(3, nu))
    v = np.linspace(0, 1, max(3, nv))
    U, V = np.meshgrid(u, v, indexing="ij")
    P = fn(U, V)
    du = np.gradient(P, axis=0)
    dv = np.gradient(P, axis=1)
    N = _nrm(np.cross(du, dv)) * (-1 if flip else 1)
    C = colour(U, V, P) if callable(colour) else np.asarray(colour, float)
    if np.asarray(C).ndim == 1:
        C = np.broadcast_to(C, P.shape)
    Rm, T = xf
    Pw, Nw = P @ Rm.T + T, N @ Rm.T
    G.add(Pw, Nw, np.asarray(C, float), mat, oid)
    if two_sided:
        G.add(Pw, -Nw, np.asarray(C, float), mat, oid)


def box(G, sx, sy, sz, xf, s_px, face_colour, mat, oid):
    """an axis box from (0,0,0) with its centre on x/z: faces get colour face_colour(face, U, V) (face in +x -x +y +z -z)"""
    faces = {"+y": ((-sx / 2, sy, -sz / 2), (sx, 0, 0), (0, 0, sz), (0, 1, 0)),
             "+z": ((-sx / 2, 0, sz / 2), (sx, 0, 0), (0, sy, 0), (0, 0, 1)),
             "-z": ((-sx / 2, 0, -sz / 2), (sx, 0, 0), (0, sy, 0), (0, 0, -1)),
             "+x": ((sx / 2, 0, -sz / 2), (0, 0, sz), (0, sy, 0), (1, 0, 0)),
             "-x": ((-sx / 2, 0, -sz / 2), (0, 0, sz), (0, sy, 0), (-1, 0, 0))}
    Rm, T = xf
    for f, (o, a, b, n) in faces.items():
        o, a, b = np.array(o, float), np.array(a, float), np.array(b, float)
        nu = max(3, int(np.linalg.norm(a) * s_px * 2.3))
        nv = max(3, int(np.linalg.norm(b) * s_px * 2.3))
        U, V = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv), indexing="ij")
        P = o + U[..., None] * a + V[..., None] * b
        N = np.broadcast_to(np.array(n, float), P.shape)
        C = face_colour(f, U, V)
        if np.asarray(C).ndim == 1:
            C = np.broadcast_to(C, P.shape)
        G.add(P @ Rm.T + T, N @ Rm.T, np.asarray(C, float), mat, oid)


# ------------------------------------------------------------------------------------------------ the things
def _sphere_pts(r, squash=1.0, n=9):
    a = np.linspace(0, math.pi, n)
    return [(r * squash * (1 - math.cos(t)), r * math.sin(t)) for t in a]


FRUIT_COL = {"apple": [(196, 38, 36), (210, 60, 40), (150, 190, 60), (225, 190, 60)],
             "pear": [(190, 196, 70), (170, 180, 60), (205, 175, 70)], "orange": [(240, 135, 30)],
             "lemon": [(245, 214, 60)], "lime": [(120, 180, 50)], "peach": [(240, 170, 90)], "apricot": [(240, 160, 70)],
             "plum": [(110, 50, 110), (90, 40, 90)], "cherry": [(170, 20, 35)], "grapes": [(95, 50, 110), (165, 190, 80)],
             "strawberry": [(215, 35, 40)], "egg": [(240, 232, 215), (205, 150, 105)], "onion": [(190, 120, 60), (150, 60, 90)],
             "tomato": [(220, 50, 35)], "fig": [(95, 60, 95)], "walnut": [(170, 130, 85)], "potato": [(190, 150, 100)],
             "garlic": [(235, 225, 210)], "banana": [(240, 205, 70)], "sweet": [(220, 60, 70), (60, 140, 220), (250, 200, 60),
                                                                             (90, 190, 90), (240, 140, 200)],
             "cookie": [(200, 140, 70)], "mango": [(240, 180, 60)], "kiwi": [(140, 110, 70)], "radish": [(200, 40, 70)],
             "pomegranate": [(170, 40, 40)], "roll": [(205, 145, 75), (190, 125, 60)], "olive": [(110, 125, 45), (60, 55, 50)]}
FRUIT_R = {"apple": 4.0, "pear": 3.6, "orange": 4.2, "lemon": 3.4, "lime": 2.6, "peach": 3.9, "apricot": 2.9, "plum": 2.8,
           "cherry": 1.15, "grapes": 1.1, "strawberry": 1.9, "egg": 2.4, "onion": 3.0, "tomato": 3.4, "fig": 2.4,
           "walnut": 1.5, "potato": 3.0, "garlic": 2.4, "banana": 1.7, "sweet": .9, "cookie": 3.2, "mango": 4.0,
           "kiwi": 2.6, "radish": 1.6, "pomegranate": 4.2, "roll": 3.2, "olive": .9}


def _fruit_colour(kind, base, rng, nz):
    """colour(theta, v, y, r) for a fruit skin: streaks, pits, blush, speckles - in the fruit's own surface coords"""
    base = np.array(base, float)
    sd = rng.randrange(1 << 30)
    side = rng.uniform(0, 2 * math.pi)

    def col(TH, V, Y, R):
        u = TH / (2 * math.pi) * 24
        n1 = nz(u + sd % 50, V * 10)
        c = np.broadcast_to(base, TH.shape + (3,)).copy()
        blush = np.clip(np.cos(TH - side), 0, 1) ** 1.5 * np.sin(np.clip(V, 0, 1) * math.pi)
        if kind == "apple":
            streak = nz(u * 1.5 + sd % 30, V * 3)
            if base[0] > base[1]:   # red apple: yellow-green streaks toward the stem side
                c = _mix(c, (228, 180, 60), np.clip((streak - .55) * 1.6, 0, .55) * (1 - blush))
            else:
                c = _mix(c, (215, 70, 40), blush * .6)
        elif kind in ("pear",):
            c = _mix(c, (190, 110, 50), blush * .45)
            c = c * (1 - .12 * (n1 > .72))[..., None]
        elif kind in ("peach", "apricot", "mango"):
            c = _mix(c, (215, 60, 45), blush * .7)
        elif kind in ("orange", "lemon", "lime"):
            pit = nz(u * 4, V * 40 + sd % 20)
            c = c * (1 - .04 * (pit > .62))[..., None]
        elif kind == "strawberry":
            seed = (np.sin(TH * 9) * np.sin(V * 40) > .82)
            c = _mix(c, (250, 220, 120), seed * .7)
        elif kind == "egg" and base[0] < 220:
            c = c * (1 - .1 * (nz(u * 5, V * 30) > .75))[..., None]
        elif kind == "onion":
            c = c * (1 + .1 * np.sin(TH * 14))[..., None]
        elif kind == "roll":   # a bread roll: crust darker on top, pale slashes across
            c = _mix(c, (240, 210, 160), ((np.sin(V * 19) > .8) & (np.cos(TH) > .35)) * .85)
            c = _mix(c, (150, 90, 40), np.clip(np.cos(TH), 0, 1) * .35)
        elif kind in ("plum", "grapes", "fig"):
            c = _mix(c, (170, 160, 200), .18 * nz(u * 2, V * 6))   # bloom: a dusty pale film
        return np.clip(c, 0, 255)
    return col


def fruit(G, kind, pos, yaw, tilt, size, colour, xs, oid, rng, nz, stem=True):
    """one fruit, resting on y=pos[1]. Returns its radius (footprint) and height"""
    r = FRUIT_R.get(kind, 3.0) * size
    base = colour if colour is not None else FRUIT_COL.get(kind, [(200, 80, 60)])[rng.randrange(len(FRUIT_COL.get(kind, [0])))]
    col = _fruit_colour(kind, base, rng, nz)
    mat = SKIN if kind not in ("onion", "walnut", "potato", "peach", "apricot", "cookie", "garlic", "kiwi", "roll") else MATTE
    Rm = _rot_y(yaw) @ _rot_x(tilt)
    T = np.array(pos, float)
    green, brown = (90, 120, 40), (90, 60, 30)
    if kind == "apple":
        pts = [(.12, 0), (.02, .3), (.12, .62), (.45, .95), (.9, 1.0), (1.35, .9), (1.62, .62), (1.72, .3), (1.58, 0)]
        revolve(G, [(y * r, q * r) for y, q in pts], (Rm, T), xs, col, mat, oid)
        tube(G, [(0, 1.5 * r, 0), (.08 * r, 1.85 * r, 0), (.2 * r, 2.05 * r, 0)], .09 * r + .12, (Rm, T), xs, brown, MATTE, oid)
        if rng.random() < .5:
            _leaf(G, (Rm, T), (.15 * r, 1.9 * r, 0), (1, .5, .3), r * .9, r * .4, xs, (70, 130, 50), oid)
        return r, 1.75 * r
    if kind == "pear":
        pts = [(0, 0), (.05, .55), (.3, .95), (.65, 1.0), (1.0, .82), (1.3, .58), (1.65, .44), (1.95, .34), (2.12, .2), (2.16, 0)]
        revolve(G, [(y * r, q * r) for y, q in pts], (Rm, T), xs, col, mat, oid)
        tube(G, [(0, 2.05 * r, 0), (.1 * r, 2.4 * r, 0), (.28 * r, 2.6 * r, 0)], .07 * r + .12, (Rm, T), xs, brown, MATTE, oid)
        return r, 2.2 * r
    if kind in ("lemon", "lime", "egg", "strawberry", "fig", "potato", "mango", "roll"):
        if kind in ("lemon", "lime"):
            pts = [(0, 0), (.02, .1), (.16, .22), (.34, .64), (.68, .94), (1.08, 1.0), (1.48, .94), (1.84, .64), (2.02, .22),
                   (2.16, .1), (2.2, 0)]
        elif kind == "egg":
            pts = [(0, 0), (.05, .45), (.3, .85), (.7, 1.0), (1.2, .9), (1.55, .55), (1.72, 0)]
        elif kind == "roll":
            pts = [(0, 0), (.15, .6), (.6, .95), (1.4, 1.0), (2.1, .95), (2.55, .6), (2.7, 0)]
        elif kind == "strawberry":
            pts = [(0, 0), (.3, .32), (.8, .72), (1.3, .98), (1.55, .95), (1.66, .5), (1.68, 0)]
        elif kind == "fig":
            pts = [(.05, 0), (0, .5), (.35, .95), (.9, .9), (1.4, .45), (1.75, .2), (1.85, 0)]
        else:
            pts = [(0, 0), (.1, .6), (.5, 1.0), (1.2, 1.0), (1.6, .7), (1.75, 0)]
        lying = kind not in ("fig",)
        if lying:   # rule: a lemon / egg / strawberry lies on its side
            ln = max(p[0] for p in pts) * r
            Rl = _rot_y(yaw) @ _rot_z(math.pi / 2 + tilt * .5)
            Tl = T + np.array([0, r * .97, 0]) + _rot_y(yaw) @ np.array([ln / 2, 0, 0])
            revolve(G, [(y * r, q * r) for y, q in pts], (Rl, Tl), xs, col, mat, oid)
            if kind == "strawberry":
                _calyx(G, (Rl, Tl), r * 1.62, r * .8, xs, (60, 130, 40), oid)
            return max(ln / 2, r), 2 * r
        revolve(G, [(y * r, q * r) for y, q in pts], (Rm, T), xs, col, mat, oid)
        return r, 1.85 * r
    if kind == "banana":
        a = np.linspace(-1, 1, 24)
        L = r * 5.5
        path = np.stack([a * L / 2, r + (a ** 2) * r * 1.6, np.zeros_like(a)], -1)
        rad = r * np.clip(1 - a ** 4, .25, 1)
        tube(G, path, rad, (_rot_y(yaw), T), xs, lambda V: _mix(base, (120, 90, 40), np.clip((np.abs(V - .5) - .44) * 12, 0, 1)),
             SKIN, oid)
        return L / 2, 2.6 * r
    if kind == "grapes":
        return grape_bunch(G, T, yaw, size, base, xs, oid, rng, nz)
    if kind == "cherry":
        revolve(G, [(y * r, q * r) for y, q in _sphere_pts(1.0, .95)], (Rm, T), xs, col, SKIN, oid)
        if stem:
            tube(G, [(0, 1.8 * r, 0), (.5 * r, 3.0 * r, .3 * r), (1.5 * r, 4.2 * r, .2 * r), (2.8 * r, 4.6 * r, 0)], .07 * r + .06,
                 (Rm, T), xs, (80, 95, 40), MATTE, oid)
        return r, 2 * r
    if kind == "cookie":
        pts = [(0, 0), (0, .95), (.12, 1.0), (.3, .97), (.36, .5), (.37, 0)]
        dot = lambda TH, V, Y, R: _mix(base, (80, 45, 25), (nz(TH * 3, R * 4 / r) > .74) * .8)
        revolve(G, [(y * r, q * r) for y, q in pts], (Rm, T), xs, dot, MATTE, oid)
        return r, .37 * r
    if kind == "sweet":
        revolve(G, [(y * r, q * r) for y, q in _sphere_pts(1.0, 1.0, 7)], (Rm, T), xs, base, GLAZE, oid)
        return r, 2 * r
    # round fruit: orange, peach, plum, tomato, onion, walnut, garlic ...
    sq = {"orange": .95, "tomato": .8, "peach": .95, "plum": 1.0, "onion": .95, "walnut": .9, "garlic": .8}.get(kind, .95)
    pts = [(y * r, q * r) for y, q in _sphere_pts(1.0, sq)]
    if kind in ("peach", "tomato", "apricot"):
        pts = pts[:-1] + [(pts[-1][0] - .12 * r, 0)]
    if kind in ("onion", "garlic"):
        pts = pts[:-2] + [(2 * sq * r + .3 * r, .25 * r), (2 * sq * r + .8 * r, 0)]
    revolve(G, pts, (Rm, T), xs, col, mat, oid)
    if kind == "tomato":
        _calyx(G, (Rm, T), 2 * sq * r - .1 * r, r * .7, xs, (60, 120, 40), oid)
    if kind == "orange" and rng.random() < .5:
        _leaf(G, (Rm, T), (.05 * r, 1.88 * r, 0), (1, .25, .3), r * 1.2, r * .5, xs, (60, 110, 45), oid)
    return r, 2 * sq * r


def _calyx(G, xf, y, r, xs, col, oid):
    """a star of small green sepals on top of a strawberry / tomato"""
    def fn(U, V):
        a = V * 2 * math.pi
        rr = r * U * (.45 + .55 * np.abs(np.cos(a * 2.5)))
        return np.stack([rr * np.sin(a), y + .15 * r - U * U * .25 * r, rr * np.cos(a)], -1)
    surface(G, fn, 8, 40, xf, col, MATTE, oid)


def _leaf(G, xf, base, d, L, w, xs, col, oid):
    """a leaf: a pointed blade along direction d, curled, with a lighter midrib"""
    d = _nrm(d)
    side = _nrm(np.cross(d, [0, 1, 0]) if abs(d[1]) < .95 else np.cross(d, [1, 0, 0]))
    up = _nrm(np.cross(side, d))
    base = np.array(base, float)

    def fn(U, V):
        v = (V - .5) * 2
        wid = w * np.sin(np.clip(U, 0, 1) * math.pi) ** .75
        return base + U[..., None] * L * d + (v * wid)[..., None] * side + ((v * v) * w * .35 - U * U * L * .25)[..., None] * up

    def colf(U, V, P):
        c = np.broadcast_to(np.array(col, float), U.shape + (3,)).copy()
        return _mix(c, np.array(col) * 1.35 + 10, (np.abs(V - .5) < .06) * .6)
    nu, nv = max(4, int(L * xs * 2.3)), max(3, int(w * 2 * xs * 2.3))
    surface(G, fn, nu, nv, xf, colf, MATTE, oid)


def grape_bunch(G, T, yaw, size, base, xs, oid, rng, nz, droop=None):
    """a bunch lying on its side: small spheres packed in a cone, widest at the stem, a few lighter (bloom)"""
    r = FRUIT_R["grapes"] * size * 1.05
    Rm = _rot_y(yaw)
    pts = _sphere_pts(r, 1.0, 7)
    rows = 6
    rad0 = r * (rows - 1) * .55
    for i in range(rows):
        nring = max(1, rows - i)
        rad = r * (nring - 1) * .55
        for j in range(nring + (2 if i < 2 else 0)):
            a = j / (nring + (2 if i < 2 else 0)) * 2 * math.pi + i * .7 + rng.uniform(-.2, .2)
            p = np.array([(i - rows / 2) * r * 1.35, max(r, rad0 + r + rad * math.sin(a)), rad * math.cos(a)])
            c = np.clip(np.array(base, float) * rng.uniform(.85, 1.12), 0, 255)
            revolve(G, pts, (Rm, T + Rm @ (p - np.array([0, r, 0]))), xs, c, SKIN, oid)
    x0 = -rows / 2 * r * 1.35
    tube(G, [(x0, rad0 + r, 0), (x0 - 1.2 * r, rad0 + 1.6 * r, 0), (x0 - 2.2 * r, rad0 + 1.4 * r, .5 * r)], .22 * r,
         (Rm, T), xs, (110, 90, 50), MATTE, oid)
    return r * 4.5, 2 * rad0 + 2 * r


# flower heads ---------------------------------------------------------------------------------------------------
FLOWER_COL = {"rose": [(200, 30, 50), (235, 120, 150), (245, 230, 215), (240, 200, 80)], "tulip": [(225, 50, 50), (250, 200, 60),
              (240, 120, 160), (245, 240, 230), (150, 60, 140)], "sunflower": [(250, 195, 30)], "daisy": [(248, 246, 240)],
              "lily": [(250, 245, 240), (245, 160, 170)], "peony": [(240, 150, 175), (250, 225, 225)], "poppy": [(230, 45, 30)],
              "lavender": [(140, 110, 200)], "carnation": [(235, 90, 120)], "anemone": [(200, 40, 70), (250, 250, 250)],
              "dahlia": [(225, 80, 50), (180, 40, 100)], "marigold": [(245, 150, 20)]}


def flower_head(G, kind, c, n_out, R, xs, colour, oid, rng):
    """a flower head of radius R at c, facing n_out"""
    n_out = _nrm(n_out)
    side = _nrm(np.cross(n_out, [0, 0, 1]) if abs(n_out[2]) < .95 else np.cross(n_out, [1, 0, 0]))
    up = _nrm(np.cross(side, n_out))
    Rm = np.column_stack([side, n_out, up])   # local y = the facing direction
    T = np.array(c, float)
    col = np.array(colour, float)
    if kind in ("rose", "peony", "carnation"):
        pts = [(0, 0), (.3 * R, .62 * R), (.8 * R, .95 * R), (1.3 * R, 1.0 * R), (1.62 * R, .78 * R), (1.78 * R, .4 * R), (1.8 * R, 0)]
        sw = rng.uniform(0, 6)

        def cf(TH, V, Y, Rr):
            # petal edges: a spiral of lighter lines and darker gaps (cupped petals seen from above)
            sp = np.sin(TH * (2 if kind == "rose" else 5) + (1 - V) * 16 + sw)
            k = np.where(sp > .75, 1.18, np.where(sp < -.55, .72, 1.0))
            k = np.where(V > .55, k, 1.0 - .08 * (np.sin(TH * 5) > .6))
            return np.clip(col * k[..., None], 0, 255)
        revolve(G, pts, (Rm @ _rot_x(-math.pi / 2) @ _rot_x(math.pi / 2), T - n_out * R * .7), xs, cf, MATTE, oid)
        return
    if kind == "tulip":
        pts = [(0, 0), (.35 * R, .72 * R), (1.0 * R, 1.0 * R), (1.75 * R, .9 * R), (2.2 * R, .62 * R)]
        rm = lambda TH, Y: 1 + .1 * np.cos(TH * 3) * np.clip(Y / (2.2 * R), 0, 1) ** 3
        cf = lambda TH, V, Y, Rr: np.clip(col * (1 - .2 * (np.cos(TH * 3) < -.85))[..., None], 0, 255)
        Ru = np.column_stack([side, up, -n_out]) if False else Rm
        revolve(G, pts, (_tilt_up(n_out), T - np.array([0, R * .9, 0])), xs, cf, MATTE, oid, rmod=rm)
        revolve(G, [(.3 * R, 0), (1.6 * R, .55 * R), (2.1 * R, .5 * R)], (_tilt_up(n_out), T - np.array([0, R * .9, 0])), xs,
                col * .45, MATTE, oid, inward=True)
        return
    if kind == "lavender":
        for i in range(7):
            p = T + n_out * (i - 3) * R * .45
            revolve(G, _sphere_pts(R * .32, 1.0, 5), (np.eye(3), p), xs, col * rng.uniform(.85, 1.1), MATTE, oid)
        return
    # disc flowers (daisy, sunflower, poppy, anemone, dahlia, marigold, generic)
    npet = {"sunflower": 20, "daisy": 16, "poppy": 5, "anemone": 6, "dahlia": 18, "marigold": 22}.get(kind, rng.choice([5, 6, 8]))
    eye = {"sunflower": .42, "daisy": .28, "poppy": .25, "anemone": .3}.get(kind, .25)
    eyec = {"sunflower": (95, 55, 25), "daisy": (240, 190, 40), "poppy": (35, 30, 35), "anemone": (35, 30, 50)}.get(kind, (240, 200, 70))

    def fn(U, V):
        a = V * 2 * math.pi
        edge = .62 + .38 * np.abs(np.cos(a * npet / 2)) ** .6
        rr = R * U * np.where(U < eye, 1.0, edge)
        lift = np.where(U < eye, (1 - (U / eye) ** 2) * R * .22, (U - eye) ** 2 * R * .3)
        return np.stack([rr * np.cos(a), lift, rr * np.sin(a)], -1)

    def cf(U, V, P):
        a = V * 2 * math.pi
        gap = np.abs(np.cos(a * npet / 2)) < .2
        pet = col * np.where(gap, .78, 1.0)[..., None] * (1 + .06 * (U > .8))[..., None]
        seedd = np.array(eyec, float) * (1 + .18 * (np.sin(U * 60) * np.sin(a * 40) > .6))[..., None]
        return np.clip(np.where((U < eye)[..., None], seedd, pet), 0, 255)
    surface(G, fn, max(6, int(R * xs * 2.4)), max(16, int(2 * math.pi * R * xs * 2.4)), (Rm, T), cf, MATTE, oid)


def _tilt_up(n_out):
    """a rotation taking local +y to a mostly-up direction leaning toward n_out (tulips stay upright-ish cups)"""
    d = _nrm(np.array(n_out) * .5 + np.array([0, 1.0, 0]))
    side = _nrm(np.cross(d, [0, 0, 1]))
    fwd = _nrm(np.cross(side, d))
    return np.column_stack([side, d, fwd])


# ------------------------------------------------------------------------------------------------ objects
def _glazes(rng):
    return rng.choice([(236, 232, 222), (60, 95, 160), (230, 220, 190), (150, 175, 160), (190, 95, 60), (70, 110, 120),
                       (240, 238, 232), (120, 80, 60)])


def _ccol(name):
    if not name:
        return None
    c = _colors().get(name)
    return np.array(c, float) if c else None


class Obj:
    def __init__(self, kind, r, h, draw, prio=1):
        self.kind, self.r, self.h, self.draw, self.prio = kind, r, h, draw, prio
        self.X = self.Z = 0.0
        self.yaw = 0.0


def build_objects(P, rng, nz):
    """turn the plan's objects into Obj records (footprint radius, height, a draw(G, xs, oid) closure)"""
    out = []
    for o in P["objects"]:
        k = o["kind"]
        col = _ccol(o.get("color"))
        cont = o.get("contents")
        for i in range(o["count"] if k not in ("book",) else 1):
            out.append(_make(k, o, col, cont, rng, nz, i))
    return [x for x in out if x is not None]


def _make(k, o, col, cont, rng, nz, i):
    sz = rng.uniform(.92, 1.08)
    if k in FRUIT or k == "grapes":
        def d(G, xs, oid, ob, _k=k, _c=col, _s=sz, _r=rng.random()):
            fruit(G, _k, (ob.X, 0, ob.Z), ob.yaw, rng.uniform(-.25, .25), _s, _c, xs, oid, rng, nz)
        r = FRUIT_R.get(k, 3) * sz
        h = {"pear": 2.6, "apple": 2.0, "grapes": 9, "banana": 2.6, "cherry": 5.4}.get(k, 2.0) * r
        return Obj(k, r * (3.4 if k == "grapes" else 2.75 if k == "banana" else 1.0), h, d, prio=0)
    if k in FLOWER_KINDS:
        o2 = dict(o)
        o2["contents"] = {"kind": k, "color": o.get("color")}
        return _make("vase", o2, None, o2["contents"], rng, nz, i)
    if k == "bowl":
        glaze = col if col is not None else np.array(_glazes(rng), float)
        W = 11.0 * sz
        prof = [(0, 0), (0, .45 * W), (.06 * W, .5 * W), (.12 * W, .52 * W), (.33 * W, .78 * W), (.56 * W, .95 * W), (.72 * W, 1.0 * W)]
        H = .72 * W
        band = rng.random() < .5

        def bc(TH, V, Y, R, _g=glaze):
            c = np.broadcast_to(_g, TH.shape + (3,)).copy()
            if band:   # a painted band below the rim
                c = _mix(c, _g * .55 + np.array([20, 30, 60]) * (_g.mean() > 150), ((Y > H * .74) & (Y < H * .82)) * .8)
            return c

        def d(G, xs, oid, ob):
            xf = (_rot_y(ob.yaw), np.array([ob.X, 0, ob.Z]))
            open_vessel(G, prof, .55, xf, xs, bc, glaze * .92, GLAZE, oid)
            if cont:
                heap(G, cont, ob, H, W * .94, xs, oid + 1, rng, nz)
        return Obj("bowl", W, H + (W * .7 if cont else 0), d, prio=3)
    if k == "plate":
        glaze = col if col is not None else np.array(rng.choice([(240, 238, 232), (236, 230, 215), (210, 225, 235)]), float)
        W = 11.5 * sz
        prof = [(0, 0), (0, .5 * W), (.04 * W, .55 * W), (.06 * W, .78 * W), (.12 * W, .98 * W), (.13 * W, 1.0 * W)]

        def d(G, xs, oid, ob):
            xf = (_rot_y(ob.yaw), np.array([ob.X, 0, ob.Z]))
            rim = lambda TH, V, Y, R: _mix(glaze, (60, 90, 160), ((R > W * .9) & (R < W * .94)) * .8)
            open_vessel(G, prof, .3, xf, xs, glaze, rim, GLAZE, oid)
            if cont:
                heap(G, cont, ob, .1 * W, W * .7, xs, oid + 1, rng, nz, flat=True)
        return Obj("plate", W, 1.5 + (6 if cont else 0), d, prio=2)
    if k == "basket":
        straw = col if col is not None else np.array((190, 140, 70), float)
        W = 12.0 * sz
        prof = [(0, 0), (0, .62 * W), (.05 * W, .7 * W), (.3 * W, .86 * W), (.7 * W, .98 * W), (.78 * W, 1.0 * W)]
        H = .78 * W

        def weave(TH, V, Y, R, _s=straw):
            a = np.floor(TH / (2 * math.pi) * 36)
            b = np.floor(Y / 1.1)
            over = ((a + b) % 2 == 0)
            fu = (TH / (2 * math.pi) * 36) % 1
            k_ = np.where(over, 1.08 - .25 * np.abs(fu - .5), .78)
            k_ = k_ * (1 - .25 * ((Y % 1.1) < .18))
            k_ = np.where(Y > H * .9, 1.0 + .05 * np.sin(TH * 30), k_)
            return np.clip(_s * k_[..., None], 0, 255)

        def d(G, xs, oid, ob):
            Rm = _rot_y(ob.yaw)
            xf = (Rm, np.array([ob.X, 0, ob.Z]))
            open_vessel(G, prof, .7, xf, xs, weave, lambda *a: weave(*a) * .7, STRAW, oid)
            a = np.linspace(0, math.pi, 30)
            hp = np.stack([np.cos(a) * W * .93, H + np.sin(a) * W * .95, np.zeros_like(a)], -1)
            tube(G, hp, .55, xf, xs, lambda V: straw * (1 + .12 * np.sin(V * 120))[..., None], STRAW, oid)
            if cont:
                heap(G, cont, ob, H, W * .92, xs, oid + 1, rng, nz)
        return Obj("basket", W, H + W * .95, d, prio=3)
    if k in ("vase",):
        glaze = col if col is not None else np.array(rng.choice([(60, 95, 160), (235, 230, 220), (150, 175, 160), (190, 100, 60),
                                                                  (80, 110, 125), (210, 190, 150)]), float)
        glassy = (o.get("material") in ("glass",)) or (col is None and rng.random() < .25)
        W = 5.5 * sz
        shape = rng.randrange(3)
        if shape == 0:   # baluster
            prof = [(0, 0), (0, .6 * W), (.1 * W, .7 * W), (1.0 * W, 1.0 * W), (2.4 * W, .95 * W), (3.2 * W, .55 * W),
                    (3.7 * W, .42 * W), (4.1 * W, .5 * W), (4.3 * W, .58 * W)]
        elif shape == 1:   # round belly, short neck
            prof = [(0, 0), (0, .55 * W), (.3 * W, .85 * W), (1.1 * W, 1.0 * W), (1.9 * W, .85 * W), (2.4 * W, .45 * W),
                    (2.9 * W, .4 * W), (3.15 * W, .5 * W)]
        else:   # tall cylinder flaring
            prof = [(0, 0), (0, .62 * W), (.08 * W, .66 * W), (2.4 * W, .6 * W), (3.6 * W, .72 * W), (4.0 * W, .82 * W)]
        H = prof[-1][0]
        rt = prof[-1][1]
        fk = (cont or {}).get("kind")
        dk = rng.randrange(3)   # decoration: plain glaze / pin-lines at shoulder and foot / a row of painted petals
        ink = glaze * .45 + (np.array([235, 225, 200]) * .55 if glaze.mean() < 130 else np.array([30, 50, 110]) * .55)

        def deco(TH, V, Y, R, _g=glaze, _dk=dk, _ink=ink, _H=H):
            c = np.broadcast_to(_g, TH.shape + (3,)).copy()
            if _dk == 0:
                return c
            m = (np.abs(Y - _H * .18) < _H * .012) | (np.abs(Y - _H * .62) < _H * .012) | (np.abs(Y - _H * .66) < _H * .008)
            if _dk == 2:
                ph = (TH * 8) % (2 * math.pi)
                m = m | ((np.abs(Y - _H * .42) < _H * .08 * np.abs(np.sin(ph / 2))) & (np.cos(ph) < .2))
            return _mix(c, _ink, m * .9)

        def d(G, xs, oid, ob, GL=None):
            xf = (_rot_y(ob.yaw), np.array([ob.X, 0, ob.Z]))
            if glassy and GL is not None:
                open_vessel(GL, prof, .3, xf, xs, (200, 225, 215), (200, 225, 215), GLASS, oid)
                # water inside: a liquid column to 60%
                lv = H * .6
                rl = float(np.interp(lv, [q[0] for q in prof], [q[1] for q in prof])) * .9
                revolve(G, [(y, r_ * .9) for y, r_ in prof if y < lv] + [(lv, rl), (lv, 0)], xf, xs, (185, 212, 205), LIQUID, oid,
                        smooth=1)
            else:
                open_vessel(G, prof, .45, xf, xs, deco, glaze * .35, GLAZE, oid)
            if fk:
                bouquet(G, fk, (cont or {}).get("color"), ob, H, rt, W, xs, oid + 1, rng, nz)
        ob = Obj("vase", W, H + (W * 4.0 if fk else 0), d, prio=4)
        ob.glassy = glassy
        return ob
    if k == "pitcher":
        glaze = col if col is not None else np.array(rng.choice([(236, 232, 222), (55, 90, 160), (200, 120, 70), (230, 220, 190)]), float)
        W = 6.6 * sz
        prof = [(0, 0), (0, .75 * W), (.1 * W, .85 * W), (.8 * W, 1.0 * W), (1.7 * W, .9 * W), (2.4 * W, .7 * W),
                (2.85 * W, .75 * W), (3.05 * W, .85 * W)]
        H = 3.05 * W
        rm = lambda TH, Y: 1 + .32 * np.clip(np.cos(TH - math.pi / 2), 0, 1) ** 6 * np.clip((Y - 2.5 * W) / (.55 * W), 0, 1) ** 2

        def d(G, xs, oid, ob):
            Rm = _rot_y(ob.yaw)
            xf = (Rm, np.array([ob.X, 0, ob.Z]))
            open_vessel(G, prof, .45, xf, xs, glaze, glaze * .4, GLAZE, oid, rmod=rm)
            a = np.linspace(-.3, math.pi + .3, 24)
            hp = np.stack([-.88 * W - np.sin(a) * W * .62, 1.7 * W + np.cos(a) * W * .72, np.zeros_like(a)], -1)
            tube(G, hp, .55, xf, xs, glaze, GLAZE, oid)
        return Obj("pitcher", W * 1.15, H, d, prio=4)
    if k == "cup":
        glaze = col if col is not None else np.array(rng.choice([(240, 238, 232), (230, 225, 210), (60, 100, 160), (200, 80, 70)]), float)
        W = 3.9 * sz
        mug = o["word"] in ("mug",) or "mug" in (o.get("word") or "")
        prof = [(0, 0), (0, .7 * W), (.12 * W, .8 * W), (.8 * W, .95 * W), (1.7 * W, 1.05 * W), (1.8 * W, 1.08 * W)] if not mug else \
            [(0, 0), (0, .95 * W), (.05 * W, 1.0 * W), (2.4 * W, 1.0 * W)]
        H = prof[-1][0]
        liq = (cont or {}).get("kind") or ("tea" if not mug and rng.random() < .5 else None)
        lcol = {"coffee": (70, 40, 25), "tea": (150, 75, 30), "milk": (245, 242, 235), "juice": (245, 150, 30),
                "wine": (110, 20, 40), "water": (170, 200, 210)}.get(liq, (110, 60, 30))

        def d(G, xs, oid, ob):
            Rm = _rot_y(ob.yaw)
            xf = (Rm, np.array([ob.X, 0, ob.Z]))
            if not mug:   # rule: a teacup stands on its saucer
                open_vessel(G, [(0, 0), (0, 1.1 * W), (.12 * W, 1.6 * W), (.2 * W, 1.7 * W)], .18, xf, xs, glaze, glaze, GLAZE, oid)
                xf2 = (Rm, np.array([ob.X, .17 * W, ob.Z]))
            else:
                xf2 = xf
            open_vessel(G, prof, .3, xf2, xs, glaze, glaze * .85, GLAZE, oid)
            if liq:
                lv = H * .82
                rr = np.interp(lv, [p[0] for p in prof], [p[1] for p in prof]) - .35
                revolve(G, [(lv - .01, rr), (lv, rr * .5), (lv, 0)], xf2, xs, lcol, LIQUID, oid)
            a = np.linspace(-.4, math.pi + .4, 20)
            hp = np.stack([1.0 * W + np.sin(a) * W * .42, H * .5 + np.cos(a) * H * .3, np.zeros_like(a)], -1)
            tube(G, hp, .32, xf2, xs, glaze, GLAZE, oid)
        return Obj("cup", W * (1.7 if not mug else 1.3), H + (.2 * W if not mug else 0), d, prio=1)
    if k == "tumbler":
        W = 3.2 * sz
        liq = (cont or {}).get("kind") or "water"
        lcol = {"milk": (246, 244, 238), "juice": (245, 150, 30), "water": (190, 215, 220), "wine": (120, 15, 40)}.get(liq, (190, 215, 220))
        prof = [(0, 0), (0, .85 * W), (.3, .88 * W), (3.4 * W, 1.0 * W)]

        def d(G, xs, oid, ob, GL=None):
            xf = (_rot_y(ob.yaw), np.array([ob.X, 0, ob.Z]))
            open_vessel(GL if GL is not None else G, prof, .15, xf, xs, (225, 232, 235), (225, 232, 235), GLASS, oid)
            lv = 2.5 * W
            revolve(G, [(.35, 0), (.35, .82 * W), (lv, .93 * W), (lv, 0)], xf, xs, lcol, LIQUID, oid, smooth=0)
        ob = Obj("tumbler", W, 3.4 * W, d, prio=2)
        ob.glassy = True
        return ob
    if k == "wine glass":
        W = 3.6 * sz
        liq = (cont or {}).get("kind") or "wine"
        lcol = {"wine": (120, 15, 40), "water": (190, 215, 220), "juice": (245, 150, 30), "milk": (245, 242, 235)}.get(liq, (120, 15, 40))
        bowl = [(7.0, 0), (7.15, .45 * W), (8.2, .92 * W), (10.0, 1.0 * W), (12.2, .9 * W), (13.2, .82 * W)]

        def d(G, xs, oid, ob, GL=None):
            xf = (_rot_y(ob.yaw), np.array([ob.X, 0, ob.Z]))
            tgt = GL if GL is not None else G
            open_vessel(tgt, bowl, .12, xf, xs, (225, 232, 235), (225, 232, 235), GLASS, oid)
            revolve(tgt, [(0, 0), (0, .95 * W), (.25, .9 * W), (.5, .3), (7.1, .25)], xf, xs, (225, 232, 235), GLASS, oid)
            lv = 10.2
            inner = [(7.25, 0), (7.4, .4 * W), (8.3, .82 * W), (lv, .9 * W), (lv, .4 * W), (lv, 0)]
            revolve(G, inner, xf, xs, lcol, LIQUID, oid)
        ob = Obj("wine glass", W, 13.2, d, prio=2)
        ob.glassy = True
        return ob
    if k == "bottle":
        dark = o.get("material") != "glass" and (col is None or col.mean() < 120) and rng.random() < .75 and \
            not re.search(r"\b(?:glass|clear|empty) bottle", P_TEXT[0])
        dark = dark or ((cont or {}).get("kind") == "wine" and col is None)   # a bottle of wine: dark green glass
        gcol = col if col is not None else np.array((40, 75, 45) if dark else (170, 205, 180), float)
        W = 3.8 * sz
        prof = [(0, 0), (0, .9 * W), (.1 * W, 1.0 * W), (4.4 * W, 1.0 * W), (5.1 * W, .8 * W), (5.6 * W, .37 * W),
                (7.4 * W, .34 * W), (7.5 * W, .4 * W), (7.7 * W, .36 * W), (7.72 * W, 0)]
        H = 7.7 * W
        label = rng.random() < .7
        lc = np.array(rng.choice([(235, 225, 195), (240, 236, 228), (200, 60, 50)]), float)

        def cf(TH, V, Y, R):
            c = np.broadcast_to(gcol, TH.shape + (3,)).copy()
            if label:
                m = (Y > 1.4 * W) & (Y < 3.4 * W) & (np.cos(TH) > -.2)
                c = np.where(m[..., None], lc * (1 - .25 * ((Y > 2.2 * W) & (Y < 2.5 * W)))[..., None], c)
            m2 = Y > 6.9 * W
            return np.where(m2[..., None], np.array((150, 40, 40) if dark else (190, 150, 100), float), c)

        def d(G, xs, oid, ob, GL=None):
            xf = (_rot_y(ob.yaw), np.array([ob.X, 0, ob.Z]))
            if dark or GL is None:
                revolve(G, prof, xf, xs, cf, DARKGLASS, oid)
            else:
                revolve(GL, prof, xf, xs, gcol, GLASS, oid)
                if label:
                    revolve(G, [(1.4 * W, 1.02 * W), (3.4 * W, 1.02 * W)], xf, xs, lc, PAPER, oid, smooth=0,
                            theta=(-1.2, 1.2))
                revolve(G, [(6.9 * W, .38 * W), (7.72 * W, .38 * W), (7.73 * W, 0)], xf, xs, (190, 150, 100), MATTE, oid, smooth=0)
        ob = Obj("bottle", W, H, d, prio=5)
        ob.glassy = not dark
        return ob
    if k == "jar":
        W = 4.6 * sz
        prof = [(0, 0), (0, .9 * W), (.08 * W, 1.0 * W), (2.2 * W, 1.0 * W), (2.45 * W, .86 * W), (2.6 * W, .84 * W)]
        H = 2.6 * W
        ck = (cont or {}).get("kind")
        lidc = np.array(rng.choice([(200, 60, 50), (190, 160, 90), (60, 100, 160)]), float)

        def d(G, xs, oid, ob, GL=None):
            xf = (_rot_y(ob.yaw), np.array([ob.X, 0, ob.Z]))
            tgt = GL if GL is not None else G
            revolve(tgt, prof, xf, xs, (215, 228, 225), GLASS if GL is not None else GLAZE, oid)
            revolve(G, [(H, .9 * W), (H + .9, .92 * W), (H + 1.2, .8 * W), (H + 1.25, 0)], xf, xs, lidc, METAL, oid, smooth=1)
            if ck in ("sweet", "cookie", "cherry", "walnut", "egg") or ck in FRUIT:
                rr = .85 * (1.6 if ck not in ("sweet", "olive") else 1)
                for yy in np.arange(rr, H * .85, rr * 1.7):
                    for a in np.arange(0, 2 * math.pi, rr * 1.8 / (W * .7)):
                        p = np.array([W * .68 * math.sin(a + yy), yy, W * .68 * math.cos(a + yy)])
                        c = np.array(FRUIT_COL["sweet"][rng.randrange(5)] if ck == "sweet" else
                                     FRUIT_COL.get(ck, [(200, 80, 60)])[0], float)
                        revolve(G, _sphere_pts(rr, 1.0, 6), (np.eye(3), xf[1] + xf[0] @ p - np.array([0, rr, 0])), xs, c, GLAZE, oid + 1)
            elif ck:
                lcol = {"honey": (225, 150, 30), "jam": (150, 25, 45), "oil": (200, 180, 50), "water": (180, 205, 210)}.get(ck, (200, 120, 50))
                revolve(G, [(y, r_ * .93) for y, r_ in prof if y < H * .8] + [(H * .8, .9 * W), (H * .8, 0)], xf, xs, lcol, LIQUID, oid + 1)
        ob = Obj("jar", W, H + 1.3, d, prio=3)
        ob.glassy = True
        return ob
    if k == "teapot":
        glaze = col if col is not None else np.array(rng.choice([(236, 232, 222), (60, 100, 160), (120, 70, 50), (150, 175, 160)]), float)
        W = 6.8 * sz
        body = [(0, 0), (0, .55 * W), (.08 * W, .65 * W), (.4 * W, .95 * W), (.8 * W, 1.0 * W), (1.2 * W, .88 * W),
                (1.45 * W, .62 * W), (1.5 * W, .5 * W), (1.62 * W, .45 * W), (1.78 * W, .22 * W), (1.82 * W, 0)]
        H = 1.82 * W

        def d(G, xs, oid, ob):
            Rm = _rot_y(ob.yaw)
            xf = (Rm, np.array([ob.X, 0, ob.Z]))
            revolve(G, body, xf, xs, glaze, GLAZE, oid)
            revolve(G, _sphere_pts(.12 * W, 1.0, 6), (Rm, xf[1] + Rm @ np.array([0, 1.78 * W, 0])), xs, glaze, GLAZE, oid)
            sp = np.array([[.85 * W, .55 * W, 0], [1.2 * W, .75 * W, 0], [1.42 * W, 1.05 * W, 0], [1.6 * W, 1.42 * W, 0]])
            tube(G, sp, np.array([.22, .17, .13, .11]) * W, xf, xs, glaze, GLAZE, oid)
            a = np.linspace(-.5, math.pi + .5, 24)
            hp = np.stack([-.9 * W - np.sin(a) * W * .45, .85 * W + np.cos(a) * W * .45, np.zeros_like(a)], -1)
            tube(G, hp, .09 * W, xf, xs, glaze, GLAZE, oid)
        return Obj("teapot", W * 1.25, H, d, prio=4)
    if k == "frying pan":
        metal = col if col is not None else np.array((200, 110, 60) if o.get("material") in ("bronze", "copper", None) else (70, 70, 75), float)
        W = 10.0 * sz
        prof = [(0, 0), (0, .8 * W), (.08 * W, .86 * W), (.36 * W, 1.0 * W)]

        def d(G, xs, oid, ob):
            Rm = _rot_y(ob.yaw)
            xf = (Rm, np.array([ob.X, 0, ob.Z]))
            open_vessel(G, prof, .3, xf, xs, metal, metal * .55, METAL, oid)
            tube(G, [(1.0 * W, .3 * W, 0), (1.5 * W, .45 * W, 0), (2.0 * W, .55 * W, 0)], .45, xf, xs, (60, 45, 35), WOOD, oid)
        return Obj("frying pan", W * 1.5, .5 * W, d, prio=3)
    if k == "cooking pot":
        metal = col if col is not None else np.array((200, 110, 60) if o.get("material") in ("bronze", "copper", None) else (180, 185, 190), float)
        W = 9.0 * sz
        prof = [(0, 0), (0, .9 * W), (.1 * W, 1.0 * W), (.85 * W, 1.0 * W), (.9 * W, 1.04 * W)]

        def d(G, xs, oid, ob):
            Rm = _rot_y(ob.yaw)
            xf = (Rm, np.array([ob.X, 0, ob.Z]))
            open_vessel(G, prof, .3, xf, xs, metal, metal * .5, METAL, oid)
            for sgn in (-1, 1):
                a = np.linspace(-1.2, 1.2, 12)
                hp = np.stack([sgn * (1.0 * W + np.cos(a) * W * .14), .7 * W + np.sin(a) * W * .1, np.zeros_like(a)], -1)
                tube(G, hp, .45, xf, xs, metal * .8, METAL, oid)
        return Obj("cooking pot", W * 1.15, .9 * W, d, prio=4)
    if k == "candle":
        wax = col if col is not None else np.array(rng.choice([(240, 232, 210), (235, 225, 195), (200, 50, 45)]), float)
        W = 1.7 * sz
        H = 14 * sz * rng.uniform(.8, 1.1)

        def d(G, xs, oid, ob):
            T = np.array([ob.X, ob.Y if hasattr(ob, "Y") else 0, ob.Z])
            xf = (np.eye(3), T)
            # a stick in a brass holder: dish + cup
            open_vessel(G, [(0, 0), (0, 3.2 * W), (.25 * W, 3.4 * W), (.5 * W, 3.5 * W)], .2, xf, xs, (200, 160, 80), (180, 140, 70), METAL, oid)
            drip = lambda TH, Y: 1 + .06 * np.clip(np.sin(TH * 3 + 1), 0, 1) * np.clip((Y - H * .7) / (H * .3), 0, 1)
            revolve(G, [(.4, 0), (.4, W), (H, W), (H + .25, .7 * W), (H + .1, 0)], xf, xs, wax, WAX, oid, rmod=drip)
            tube(G, [(0, H, 0), (.05, H + .7, 0)], .12, xf, xs, (30, 25, 20), MATTE, oid)
            fl = [(0, 0), (.4, .42 * W), (1.3, .55 * W), (2.4, .32 * W), (3.4, 0)]
            fc = lambda TH, V, Y, R: _mix((255, 250, 225), (255, 170, 50), np.clip((V - .15) * 1.6, 0, 1) * np.clip(R / (.45 * W), .3, 1))
            revolve(G, fl, (np.eye(3), T + np.array([0, H + .55, 0])), xs, fc, FLAME, oid)
        ob = Obj("candle", 3.5 * W, H + 4, d, prio=2)
        ob.flame_h = H + 1.8
        return ob
    if k == "book":
        n = max(1, min(int(o.get("count") or 1), 6))
        if not o.get("stack") and o["kind"] == "book" and n == 1 and "books" not in o.get("word", ""):
            n = 1
        old = "old" in P_TEXT[0] or "antique" in P_TEXT[0]
        cols = [(130, 35, 35), (40, 60, 95), (70, 85, 50), (165, 120, 55), (90, 50, 40), (120, 30, 60), (45, 90, 90), (190, 170, 130)]
        rng.shuffle(cols)
        books = []
        y = 0.0
        for j in range(n):
            L_ = rng.uniform(17, 23) * sz
            D_ = L_ * rng.uniform(.66, .76)
            T_ = rng.uniform(2.0, 3.6)
            c = np.array(cols[j % len(cols)], float) * (rng.uniform(.75, .9) if old else 1)
            if col is not None and j == 0:
                c = col
            books.append((L_, D_, T_, c, y, rng.uniform(-.18, .18)))
            y += T_
        H = y

        def d(G, xs, oid, ob):
            for (L_, D_, T_, c, y0, yaw) in books:
                Rm = _rot_y(ob.yaw + yaw)
                xf = (Rm, np.array([ob.X, y0, ob.Z]))
                pages = np.array((238, 228, 200) if not old else (222, 205, 165), float)

                def fc(f, U, V, _c=c, _T=T_, _p=pages):
                    if f in ("+y",):
                        k_ = 1 - .1 * ((U < .04) | (U > .96) | (V < .04) | (V > .96))
                        return np.clip(_c * k_[..., None] * (1 + (.04 * nz(U * 20, V * 20))[..., None]), 0, 255)
                    if f == "-x":   # spine: cover colour with two gilt bands and a title block
                        cc = np.broadcast_to(_c, U.shape + (3,)).copy() * .9
                        gilt = ((U > .12) & (U < .16)) | ((U > .84) & (U < .88))
                        cc = np.where(gilt[..., None], np.array((215, 175, 80), float), cc)
                        tb = (U > .35) & (U < .65) & (V > .3) & (V < .7)
                        return np.where(tb[..., None], _c * .6 + 30, cc)
                    # page edges: cream with fine lines, the covers as thin dark bands top and bottom
                    lines = (1 - .1 * (np.sin(V * _T * 9) > .3))
                    cov = (V < .1) | (V > .88)
                    return np.where(cov[..., None], _c * .85, _p * lines[..., None])
                box(G, L_, T_, D_, xf, xs, fc, PAPER, oid)
        return Obj("book", 11 * sz, H, d, prio=3 if n > 1 else 1)
    if k == "bill":
        return _billboard(o, rng)
    if k == "bread":
        W = 12 * sz

        def d(G, xs, oid, ob):
            Rm = _rot_y(ob.yaw) @ _rot_z(math.pi / 2)
            prof = [(0, 0), (.4, 2.0), (1.6, 3.8), (4, 4.6), (12, 4.8), (20, 4.6), (22.4, 3.8), (23.6, 2.0), (24, 0)]
            crust = lambda TH, V, Y, R: _mix((205, 140, 70), (240, 205, 150), ((np.sin(Y * .8) > .7) & (np.cos(TH) > .4)) * .8)
            sq = lambda TH, Y: 1 - .35 * np.clip(-np.cos(TH), 0, 1)
            revolve(G, prof, (Rm @ np.diag([1, 1, 1]), np.array([ob.X + 12, 3.2, ob.Z])), xs, crust, MATTE, oid, rmod=sq)
        return Obj("bread", W, 8, d, prio=3)
    return None


FLAT_THINGS = {"knife", "fork", "spoon", "key", "pen", "pencil", "chopsticks", "paintbrush", "coin", "cash", "envelope",
               "newspaper", "playing card", "ruler", "scissors", "diploma", "feather", "cigarette", "tie", "sunglasses", "watch",
               "screwdriver", "wrench", "hammer", "saw", "toothbrush", "tv remote", "cell phone"}


def _billboard(o, rng):
    """a tabletop thing the painter cannot construct: its concept draws it on a small canvas (own shading off-axis),
    the drawing stands in the still life as a card facing the camera; its normals are a dome from the silhouette
    (distance to the edge), so the window light, cast shadows and contact occlusion treat it like the rest"""
    from .registry import CONCEPTS
    c = CONCEPTS[o["concept"]]
    hgt = max(3.0, min(40.0, c.get("height", .1) * 100))
    asp = c.get("aspect", 1.0)
    e = o["ent"]
    lying = o["concept"] in FLAT_THINGS
    if lying:
        hgt = max(hgt, 12.0)

    def d(G, xs, oid, ob):
        from .canvas import Canvas
        from .compose import Ctx, make_light
        from .layout import Inst
        hp = max(8, int(hgt * xs))
        wp = max(8, int(hgt * asp * xs))
        Wc, Hc = wp + 8, hp + 8
        cv = Canvas(Wc, Hc, bg=(0, 0, 0), ss=1)
        cv.id_concept, cv.id_inst = {}, {}
        cv.unit = max(1.0, xs * 2.2 / 4)
        ctx = Ctx()
        ctx.time, ctx.place, ctx.season, ctx.y0, ctx.W, ctx.H = "day", "table", "summer", 0, Wc, Hc
        ctx.sun = (Wc * (.1 if ob.light_side < 0 else .9), 0)
        ctx.L = make_light({"time": "day", "place": "table"}, ctx.sun[0], 0, Wc, Hc, [])
        ctx.haze_color, ctx.deco_flowers, ctx.colored_ids, ctx.organic_ids = (200, 220, 240), False, set(), set()
        it = Inst(concept=o["concept"], ent=0, k=0, info=c, color=e.get("color"), shade=1.0, pose=None, facing="left",
                  world_h=hgt / 100, word=e.get("word", ""), wall=False, implicit=False, material=None, side=None, depth=None,
                  color_explicit=True, hair=None, beard=None, expression=None, x=Wc / 2, y=Hc - 4, w=wp, h=hp, d=1.0,
                  rel=None, bound=None, attrs={}, ground_y=Hc - 4)
        cv.cur_id = 1
        c["draw"](cv, ctx, it)
        if it.color:
            from .colorcheck import enforce
            enforce(cv, 1, it.color, [], o["concept"])
        A = np.asarray(cv.px, float)
        M = np.asarray(cv.ids) == 1
        if M.sum() < 6:
            return
        from scipy import ndimage
        D = ndimage.distance_transform_edt(M)
        r = max(2.0, D.max())
        h = np.sqrt(np.clip(1 - (1 - np.clip(D / r, 0, 1)) ** 2, 0, 1))
        gy, gx = np.gradient(h)
        ys, xs_ = np.nonzero(M)
        nx, ny = -gx[M] * r * .5, gy[M] * r * .5
        nzv = np.ones_like(nx)
        N = _nrm(np.stack([nx, ny, nzv], -1))
        # card coords: x across, y up from the base line; the card stands at the object's spot, facing the camera
        px_ = (xs_ - Wc / 2 + .5) / xs
        py_ = (Hc - 4 - ys - .5) / xs
        # flatten the concept's own baked shading a little so the scene light reads
        col = A[M]
        lum = col.mean(-1, keepdims=True)
        med = np.median(lum)
        col = col * np.clip((med / np.maximum(lum, 1)) ** .35, .75, 1.35)
        sub = 1.0 / 1.0
        for oy in (0.0, .5):
            for ox in (0.0, .5):
                if lying:   # a knife / spoon / pen lies flat on the table: the card's up axis runs back into depth
                    P = np.stack([ob.X + px_ + ox / xs, .25 + h[M] * .4, ob.Z + hgt / 2 - (py_ - oy / xs) * 1.6], -1)
                    Nw = _nrm(np.stack([N[:, 0], N[:, 2], -N[:, 1]], -1))
                else:
                    P = np.stack([ob.X + px_ + ox / xs, py_ - oy / xs, np.full_like(px_, ob.Z)], -1)
                    P[:, 2] += h[M] * min(hgt, hgt * asp) * .25   # a little bulge toward the viewer
                    Nw = N
                G.add(P, Nw, np.clip(col, 0, 255), MATTE if not lying else METAL, oid)
    w = hgt * asp
    if lying:
        return Obj("bill", max(2.0, w / 2), 1.0, d, prio=0)
    return Obj("bill", max(2.0, w / 2), hgt, d, prio=2 if hgt > 10 else 1)


def heap(G, cont, ob, rim_y, rim_r, xs, oid, rng, nz, flat=False):
    """the contents of an open container: a heap of fruit (centre highest), grapes hanging over the front rim"""
    kind = cont["kind"]
    col = _ccol(cont.get("color"))
    T = np.array([ob.X, 0, ob.Z])
    Rm = _rot_y(ob.yaw)
    kinds = [kind]
    if kind == "fruit":
        kinds = rng.sample(["apple", "orange", "pear", "lemon", "apple", "peach"], 4)
        grapes = rng.random() < .6
    else:
        grapes = kind == "grapes"
    if kind in ("water", "wine", "milk", "tea", "coffee", "juice", "honey", "jam", "oil", "soup"):
        lcol = {"water": (150, 185, 195), "wine": (110, 20, 40), "milk": (245, 242, 235), "soup": (200, 110, 50)}.get(kind, (150, 80, 40))
        revolve(G, [(rim_y * .8, rim_r * .85), (rim_y * .8, 0)], (Rm, T), xs, lcol, LIQUID, oid, smooth=0)
        return
    if kind in FLOWER_KINDS:
        bouquet(G, kind, cont.get("color"), ob, rim_y, rim_r * .5, rim_r, xs, oid, rng, nz)
        return
    base_r = FRUIT_R.get(kinds[0], 3.0)
    if kind == "fruit":
        base_r = 3.8
    r_in = max(rim_r - base_r * .9, base_r * .4)
    pos = []
    if flat:
        n = max(3, min(9, int((rim_r / base_r) ** 2 * .8)))
        if kind == "cookie":
            for i in range(n):
                a = i * 2.4
                rr = r_in * .7 * math.sqrt((i + .5) / n)
                pos.append((rr * math.cos(a), rim_y + .4 + (i % 3) * .5, rr * math.sin(a), rng.uniform(-.3, .3)))
        else:
            for i in range(n):
                a = i * 2.4 + rng.uniform(-.2, .2)
                rr = r_in * .78 * math.sqrt((i + .5) / n)
                pos.append((rr * math.cos(a), rim_y, rr * math.sin(a), 0))
            pos.append((0, rim_y + base_r * 1.2, 0, 0))
    else:
        # rule: a heap is packed, not interpenetrating - a ring of fruit resting against the wall (as many as fit side by
        # side, ~1.9 r apart), then one or two on top in the hollow they leave (else the shapes read as cut wedges)
        rr = max(base_r * 1.05, rim_r - base_r * 1.05)
        y1 = rim_y - base_r * .95
        a0 = rng.uniform(0, 6.3)
        if rr > 3.2 * base_r:   # small things (cherries, plums, eggs in a big bowl): concentric rings, a low dome
            k = 0
            q = rr
            while q > .5 * base_r:
                n = max(1, int(math.pi / math.asin(min(1.0, .95 * base_r / q))))
                for i in range(n):
                    a = a0 + k * .5 + i / n * 2 * math.pi
                    pos.append((q * math.cos(a), y1 + (1 - q / rr) * base_r * 2.2, q * math.sin(a), 0))
                q -= 1.9 * base_r
                k += 1
            pos.append((0.0, y1 + base_r * 2.4, 0.0, 0))
        else:
            ring = max(3, min(8, int(math.pi / math.asin(min(1.0, .95 * base_r / rr)))))
            for i in range(ring):
                a = a0 + i / ring * 2 * math.pi
                pos.append((rr * math.cos(a), y1, rr * math.sin(a), 0))
            dy = math.sqrt(max(0.0, (1.9 * base_r) ** 2 - rr ** 2))
            if rr > 2.2 * base_r:   # a wide bowl: three on the second layer
                for i in range(3):
                    a = a0 + (i + .5) / 3 * 2 * math.pi
                    q = rr * .5
                    d2 = math.sqrt(max(0.0, (1.9 * base_r) ** 2 - (rr - q) ** 2))
                    pos.append((q * math.cos(a), y1 + d2 * .9, q * math.sin(a), 0))
            else:
                pos.append((0.0, y1 + max(dy, base_r * .6), 0.0, 0))
    for j, (x, y, z, tl) in enumerate(pos):
        k = kinds[j % len(kinds)]
        if kind == "fruit" and k in ("lemon",) and j < len(pos) - 1:
            pass
        p = T + Rm @ np.array([x, y, z])
        fruit(G, k, p, rng.uniform(0, 6.3), tl if flat else rng.uniform(-.3, .3), rng.uniform(.9, 1.08) * (base_r / FRUIT_R.get(k, 3.0)
              if kind == "fruit" else 1.0), col, xs, oid + j % 58, rng, nz, stem=len(pos) < 12 or rng.random() < .25)   # each fruit its own id: own outline + shadows
    if grapes:
        # rule: a bunch of grapes hangs over the FRONT rim of the bowl (toward the light side), spilling out
        a = rng.choice([.55, -.55])
        p = T + np.array([math.sin(a) * rim_r * .75, rim_y - 1.8, math.cos(a) * rim_r * .75])
        gr = col if (col is not None and kind == "grapes") else np.array(FRUIT_COL["grapes"][rng.randrange(2)], float)
        _hanging_grapes(G, p, a, rim_y, xs, oid + 60, rng, gr)


def _hanging_grapes(G, top, a, rim_y, xs, oid, rng, col):
    r = FRUIT_R["grapes"] * 1.1
    out = np.array([math.sin(a), 0, math.cos(a)])
    k = 0
    for i in range(6):
        nring = max(1, 4 - i // 2)
        for j in range(nring):
            ang = j / nring * 2 * math.pi + i
            p = top + out * (r * 1.3 + i * r * .35) + np.array([math.cos(ang) * r * (nring - 1) * .55,
                                                               -i * r * 1.3, math.sin(ang) * r * (nring - 1) * .55])
            if p[1] < r:
                p[1] = r
            c = np.clip(col * rng.uniform(.82, 1.12), 0, 255)
            revolve(G, _sphere_pts(r, 1.0, 7), (np.eye(3), p - np.array([0, r, 0])), xs, c, SKIN, oid)
            k += 1


def bouquet(G, kind, color, ob, top_y, neck_r, W, xs, oid, rng, nz):
    """flowers in a vase: heads arranged on a dome above the neck (big in the middle, smaller and lower toward the
    edges, some turned away), stems fanning out of the neck, a few leaves at the rim"""
    T = np.array([ob.X, 0, ob.Z])
    base_c = _ccol(color)
    kinds = [kind] if kind not in ("flower", "wildflower") else rng.sample(["daisy", "rose", "tulip", "poppy", "anemone", "daisy"], 3)
    n = {"sunflower": 7, "rose": 10, "tulip": 11, "lavender": 12, "peony": 7}.get(kind, 11)
    Rh = {"sunflower": 3.6, "rose": 2.1, "tulip": 1.7, "peony": 2.8, "daisy": 2.0, "lavender": .8, "lily": 2.6, "poppy": 2.3}.get(kind, 2.0)
    Rh *= W / 5.5 * 1.3
    neck = T + np.array([0, top_y, 0])
    spread = max(W * 1.9, Rh * 3.0)
    hdome = W * 2.2 + Rh * 1.4
    heads = []
    for i in range(n):
        if i == 0:
            a, e = 0, 0
        else:
            a = (i - 1) / (n - 1) * 2 * math.pi + rng.uniform(-.3, .3)
            e = rng.uniform(.55, 1.0)
        x = math.sin(a) * e * spread
        z = math.cos(a) * e * spread * .7
        y = hdome * (1 - .45 * e * e) + rng.uniform(-.1, .1) * Rh
        heads.append(np.array([x, y, z]))
    leafc = np.array((65, 115, 50), float)
    for i, hp in enumerate(heads):
        k = kinds[i % len(kinds)]
        c = base_c if base_c is not None else np.array(FLOWER_COL.get(k, [(230, 80, 90), (240, 200, 70), (245, 240, 230),
                                                                          (200, 90, 160)])[rng.randrange(len(FLOWER_COL.get(k, [0, 0, 0, 0])))], float)
        if base_c is not None:
            c = np.clip(base_c * rng.uniform(.9, 1.1), 0, 255)
        p = neck + hp
        start = neck + np.array([hp[0] * .12, -2.0, hp[2] * .12])
        mid = neck + np.array([hp[0] * .45, hp[1] * .5, hp[2] * .45])
        tube(G, [start, mid, p - np.array([0, Rh * .4, 0])], .2 * W / 5.5 + .05, (np.eye(3), np.zeros(3)), xs, leafc * .9, MATTE, oid)
        facing = _nrm(np.array([hp[0], hp[1] * .3 + 2.5, hp[2] + 3.0]))
        flower_head(G, k, p, facing, Rh * rng.uniform(.85, 1.1), xs, c, oid + 1 + i, rng)
    for i in range(6):
        a = i * 1.05 + rng.uniform(-.3, .3)
        d = np.array([math.sin(a), .55, math.cos(a) * .8])
        _leaf(G, (np.eye(3), np.zeros(3)), neck + np.array([0, -.5, 0]), d, W * 1.1, W * .32, xs, leafc * rng.uniform(.85, 1.1), oid)


P_TEXT = [""]


# ------------------------------------------------------------------------------------------------ the scene
_NUMW = r"\b(?:one|two|three|four|five|six|seven|eight|nine|ten|a pair of|a couple of|\d+)\s+(?:\w+\s+)?"


def _odd_group(P, trace):
    """(w19 things th_group, R16 / things.md SL1-SL3) odd count and a star: loose fruit in an even number (2, 4) that the
    prompt did not number becomes odd (+1); a lone container of fruit gets two of its fruit rolled out in front (bowl +
    2 = 3 units, the w16_36 fix: "add 1-2 fruits on the table in front overlapping the bowl")"""
    t = P["text"]
    obs = P["objects"]
    for o in obs:
        if o["kind"] in FRUIT and not o.get("contents") and o["count"] in (2, 4):
            w = o.get("word") or o["kind"]
            if not re.search(_NUMW + re.escape(w[:4]), t):
                o["count"] += 1
                trace.append("still: %d loose %s -> %d (odd count)" % (o["count"] - 1, o["kind"], o["count"]))
    if len(obs) == 1 and obs[0].get("contents") and obs[0]["contents"]["kind"] in FRUIT and \
            obs[0]["kind"] in ("bowl", "basket", "plate"):
        ck = obs[0]["contents"]
        obs.append({"kind": ck["kind"], "count": 2, "color": ck.get("color"), "contents": None, "material": None,
                    "word": ck["kind"]})
        trace.append("still: two %s rolled out in front of the %s (3 units, odd)" % (ck["kind"], obs[0]["kind"]))


def arrange(objs, rng, light_side):
    """triangle: main container centre-back, the tallest back and off-centre away from the light, small things in front
    overlapping, one loose fruit rolled forward"""
    if not objs:
        return
    main = max(objs, key=lambda o: (o.prio, o.r))
    tall = max(objs, key=lambda o: o.h)
    rest = [o for o in objs if o is not main and o is not tall]
    main.X, main.Z = -light_side * main.r * .15, -main.r * .2
    placed = [main]
    if tall is not main:
        tall.X = main.X - light_side * (main.r + tall.r) * .85
        tall.Z = main.Z - max(main.r, tall.r) * .7
        placed.append(tall)
    # small things: front, alternating sides, overlapping the main thing's front
    side = light_side
    fr = sorted(rest, key=lambda o: -o.r)
    uneq = on_th("th_group") and len(fr) >= 2
    if uneq:
        # rule (w19 things th_group, SL3 + R10): no mirror pairs - the flanking things sit at unequal distances (ratio
        # 1.3-2.0) and depths, and half the time two of them gather on the same side (w16_38: a symmetric row)
        same = rng.random() < .5
        reach = [rng.uniform(.1, .3), rng.uniform(.95, 1.25)]
        rng.shuffle(reach)
    for i, o in enumerate(fr):
        for tries in range(40):
            if o.kind in ("book",) and o.prio >= 3:
                x = main.X - side * (main.r + o.r) * .9
                z = main.Z - o.r * .3
            elif uneq and i < 2:
                x = main.X + side * (main.r * reach[i] + o.r * (.6 + .9 * (same and i == 1)) + tries * .4)
                z = main.Z + main.r * (.35 + .75 * (reach[i] < .5)) + o.r * .3 + tries * .15   # the near-centre one comes forward, overlapping
            else:
                x = main.X + side * (main.r * rng.uniform(.3, 1.0) + o.r * .6 + tries * .4)
                z = main.Z + main.r * rng.uniform(.55, 1.0) + o.r * .3 + tries * .15
            if all(math.hypot(x - p.X, z - p.Z) >= (o.r + p.r) * .92 for p in placed):
                break
            if tries % 2:
                side = -side
        o.X, o.Z = x, z
        placed.append(o)
        if not (uneq and same and i == 0):
            side = -side
    for o in objs:
        o.yaw = rng.uniform(-.5, .5)
        if o.kind in ("pitcher", "teapot") and o.X > 0:
            o.yaw += math.pi   # rule: a spout points into the group, the handle out
    if objs and all(o.kind in FRUIT for o in objs):
        pass


def _bg_colours(P, rng, candle, subjL=None):
    """wall + table colours: a light warm wall under window light, or a dark backdrop (chiaroscuro); candle = dark"""
    dark = candle or P.get("time") == "night" or rng.random() < .45
    if P.get("window") and not candle and P.get("time") != "night":
        dark = dark and rng.random() < .4   # a window in the wall: mostly a light room
    if subjL is not None and not candle and P.get("time") != "night" and not P.get("window"):
        # rule (w19 things th_ground, R16 + copy_room S2/G1): the ground opposes the subject. The backdrop is no longer a
        # coin flip: a pale or mid subject (lemons, white roses, oranges, porcelain; albedo luma >= 95) gets the dark
        # ground (Chardin, Fantin-Latour: 2-3 value steps below the lit objects; S2 >= 40 L apart), a dark subject (red
        # roses, a wine bottle, plums) the light one. Flipping only the wall cost .841 -> .310 in copy_room's ablation.
        dark = subjL >= 95
    if re.search(r"\b(?:counter|worktop|countertop|kitchen)\b", P["text"]) and not candle:
        dark = False
    if dark:
        wall = np.array(rng.choice([(70, 58, 45), (52, 56, 50), (60, 50, 52), (45, 50, 62)]), float)
    else:
        wall = np.array(rng.choice([(200, 190, 170), (175, 180, 170), (190, 175, 160), (165, 170, 180)]), float)
    tm = (P.get("table_mat") or "").lower()
    if tm in ("marble", "stone"):
        top = np.array((225, 220, 210), float)
    elif tm and _ccol(tm) is not None:
        top = _ccol(tm)
    else:
        top = np.array(rng.choice([(140, 92, 55), (120, 78, 48), (160, 115, 70), (100, 70, 50)]), float)
    if P.get("board"):
        top = np.array(rng.choice([(196, 146, 92), (182, 130, 80), (210, 165, 112)]), float)   # a pale end-grain board
    if P.get("sill"):
        top = np.array((228, 224, 214), float)
    if re.search(r"\b(?:counter|worktop|countertop)\b", P["text"]):
        top = np.array(rng.choice([(205, 200, 192), (120, 118, 115), (215, 205, 185)]), float)
    return wall, top, dark


CAPTURE = {}   # wave 15 (gbuf): set CAPTURE["on"] = True and _paint leaves its G-buffer arrays here


def paint(scene, text, R, seed, renderer, trace):
    P = plan(scene, text)
    if P is None:
        return None
    try:
        return _paint(P, R, seed, renderer, trace)
    except Exception as ex:   # a picture path must never take the picture down
        import traceback
        if _EXP.get("still_debug"):
            traceback.print_exc()
        trace.append("still: painter failed (%s), general path" % str(ex)[:80])
        return None


def _paint(P, R, seed, renderer, trace):
    import random
    import zlib
    h = zlib.crc32(P["text"].encode()) % 100003   # the open choices vary by prompt too, not only by seed
    rng = random.Random(seed * 1013 + 7 + h)
    nz = Noise(seed * 31 + 5 + h)
    P_TEXT[0] = P["text"]
    smooth = renderer != "pixel"
    SS = 2 if smooth else 1
    W = H = R * SS
    candle = bool(P.get("candle"))
    t_ = P["text"]
    if P.get("window") and P["time"] == "night" and not re.search(r"\b(?:night|evening|dark|moon\w*|candle\w*)\b", t_):
        P["time"] = "day"   # rule: a window named in the prompt is the light: the variation's random night loses to it
    setting = "sill" if P.get("sill") else ("counter" if re.search(r"\b(?:counter|worktop|countertop)\b", t_) else
                                            ("shelf" if re.search(r"\b(?:shelf|mantel\w*)\b", t_) else None))
    if setting is None and P.get("kitchen"):
        setting = "counter"
    light_side = -1 if rng.random() < .6 else 1    # the window: left more often (the classic)
    if P.get("window"):
        light_side = light_side
    if on_th("th_group"):
        _odd_group(P, trace)
    objs = build_objects(P, rng, nz)
    if not objs:
        return None
    arrange(objs, rng, light_side)
    for o in objs:
        o.light_side = light_side
    phi = math.radians(rng.uniform(19, 25))
    drape = bool(P.get("cloth"))
    thg, tht = on_th("th_group"), on_th("th_table")
    if thg or tht:   # (w19 things) the knob path draws its own choices once, so the eye can be lowered and re-framed
        fill_, off_, cyf_ = rng.uniform(.72, .80), rng.uniform(.07, .11), rng.uniform(.84, .88)
        zfr_, ybf_ = rng.random(), rng.uniform(.62, .72)
    for _try in range(5):
        sphi, cphi = math.sin(phi), math.cos(phi)
        # --- frame the group: bounds in camera space
        xs_ = [o.X - o.r for o in objs] + [o.X + o.r for o in objs]
        ytop = max(o.h * cphi - (o.Z - o.r) * sphi for o in objs)
        ybot = min(-(o.Z + o.r) * sphi for o in objs)
        gw = max(xs_) - min(xs_)
        gh = ytop - ybot
        s = min(W * .74 / max(gw, 1), H * .66 / max(gh, 1))
        cx = W / 2 - s * (max(xs_) + min(xs_)) / 2
        # rule: with a cloth the table edge comes up so the drape shows (its folds are half the picture's interest)
        cy = H * (.72 if drape else .80) + s * ybot          # the front of the group
        if thg:
            # rule (w19 things, R9/S3): the group fills the frame - 0.75-0.95 of the width (copy_room S3: Fantin-Latour .89,
            # Copy A .31), a tall bouquet may reach 0.05-0.1 H from the top rather than shrink the group; the star sits off
            # the centre line (Interlochen: never the focal point in the centre; things.md SL4 0.28-0.45 / 0.55-0.72 W)
            s = min(W * fill_ / max(gw, 1), H * (.70 if drape else .72) / max(gh, 1))   # heaps, grapes and spouts overhang the footprint
            main = max(objs, key=lambda o: (o.prio, o.r))
            x0g, x1g = min(xs_), max(xs_)
            cx = W / 2 - s * (x1g + x0g) / 2
            sx = (cx + s * main.X) / W
            if abs(sx - .5) < .07:   # the star on the centre line: slide the group (room left at either frame edge >= .06 W)
                want = .5 - light_side * off_   # away from the window: the light side keeps the open space
                dx = (want - sx) * W
                lo, hi = W * .06 - (cx + s * x0g), W * .94 - (cx + s * x1g)   # spouts and handles reach past the footprint
                cx += min(max(dx, lo), hi)
        if thg or tht:   # S3: the group's contact line sits at 0.85-0.93 H
            cy = H * (.74 if drape else cyf_) + s * ybot
        if not (thg or tht):
            zf = max(o.Z + o.r for o in objs) + 2.5 + 4.0 * rng.random() * (not drape)   # front edge of the table
        else:
            zf = max(o.Z + o.r for o in objs) + 2.5 + 4.0 * zfr_ * (not drape)
        lim = .8 if drape else .93
        if cy + s * zf * sphi > H * lim:
            zf = (H * lim - cy) / (s * sphi)
        zf = max(zf, max(o.Z + o.r * .6 for o in objs))
        if not (thg or tht):
            yb_target = H * rng.uniform(.4, .5)
        else:
            yb_target = H * (ybf_ if tht else ybf_ - .22)   # th_group alone keeps master's .40-.50
        zb = (yb_target - cy) / (s * sphi)   # wall
        zb = min(zb, min(o.Z - o.r for o in objs) - 1.5)
        if not tht:
            break
        # rule (w19 things th_table, R8/S4): the table's back edge sits low, 0.62-0.72 H from the top (Fantin-Latour .70,
        # Kalf and Renoir .62-.75; copy_room S4), never at mid height (R8 bans 0.42-0.58). A deep group pushes the wall
        # back and the edge up: then the eye comes down (a lower camera, flatter table and ellipses; eye ~0.4 H in S4)
        # and the group is framed again, down to 12 deg (lower opens no bowl: SL13)
        # rule (R10, tangents): the back edge never runs through an object's top (the vase neck on the edge, copy_room
        # A01): an edge within 3% H of a top is a reason to lower the eye again too
        ye = cy + s * zb * sphi
        tang = any(abs(ye - (cy - s * (o.h * cphi - o.Z * sphi))) < H * .03 for o in objs)
        if (ye >= H * .60 and not tang) or drape or setting in ("sill", "shelf") or phi < math.radians(15):
            break
        phi *= .8
    if tht:
        for _ in range(2):   # a tangent left over: the edge moves up by 6% H (the wall can only go back), not into .42-.58
            ye = cy + s * zb * sphi
            tops = [cy - s * (o.h * cphi - o.Z * sphi) for o in objs]
            if not any(abs(ye - t) < H * .03 for t in tops) or ye - H * .06 < H * .58:
                break
            zb -= H * .06 / (s * sphi)
    if setting in ("sill", "shelf"):   # a ledge: the wall (and the window) stand right behind the things
        zb = min(o.Z - o.r for o in objs) - 1.2
        zf = min(zf, max(o.Z + o.r for o in objs) + 1.5)
    trace.append("still: still-life painter: %d things, window %s, elevation %.0f deg" % (len(objs), "left" if light_side < 0 else "right", math.degrees(phi)))
    xs = s   # pixels per cm
    # --- build geometry
    G, GL = Geo(), Geo()
    oid = 10
    for o in objs:
        o.oid = oid
        if getattr(o, "glassy", False):
            o.draw(G, xs, oid, o, GL=GL)
        else:
            o.draw(G, xs, oid, o)
        oid += 100
    cloth = P.get("cloth")
    subjL = None
    if on_th("th_ground"):
        Cs = G.arrays()[2]
        if len(Cs):
            subjL = float(np.percentile(Cs @ np.array([.2126, .7152, .0722]), 75))   # the lit star part, not the stems
    wall, top, dark = _bg_colours(P, rng, candle, subjL)
    if cloth:
        _cloth(G, cloth, objs, zf, zb, s, cx, W, xs, rng, nz, light_side)
    Pw, Nw, Cw, Mw, Iw = G.arrays()
    if thg and len(Pw):
        # rule (w19 things th_group, R9: never touch the frame): the footprint radii miss what overhangs them (a bunch of
        # grapes lying on its side, spouts, handles, a high heap); fit the real projected samples inside 0.04-0.96 W and
        # below 0.04 H - slide first, shrink about the contact line only if sliding is not enough (s only gets smaller,
        # so the splat density stays)
        _o = np.isin(Iw // 100, [o.oid // 100 for o in objs]) & (Iw >= 10)   # the things, not the cloth
        _P = Pw[_o] if _o.any() else Pw
        _x = cx + s * _P[:, 0]
        _y = cy - s * (_P[:, 1] * cphi - _P[:, 2] * sphi)
        x0_, x1_, y0_ = float(_x.min()), float(_x.max()), float(_y.min())
        k_ = min(1.0, (W * .92) / max(x1_ - x0_, 1), (cy - H * .04) / max(cy - y0_, 1))
        if k_ < 1.0:
            xm_ = (x0_ + x1_) / 2
            cx = xm_ + (cx - xm_) * k_
            s *= k_
            x0_, x1_ = xm_ + (x0_ - xm_) * k_, xm_ + (x1_ - xm_) * k_
        if x0_ < W * .04:
            cx += W * .04 - x0_
        elif x1_ > W * .96:
            cx -= x1_ - W * .96
        if k_ < 1.0 or x0_ < W * .04 or x1_ > W * .96:
            trace.append("still: group fitted inside the frame (scale x%.2f)" % k_)
    # --- light
    Ld = _nrm([light_side * .78, .62, .5])
    if setting == "sill":
        Ld = _nrm([light_side * .75, .55, .12])   # light through the window behind / beside: a near contre-jour
    elif P.get("window"):
        Ld = _nrm([light_side * .85, .55, .22])   # a window in the side wall: a raking side light
    key = np.array([1.0, .99, .97]) if not candle else np.array([1.0, .78, .5])
    shadow_tint = np.array([.84, .79, .8]) if not candle else np.array([.66, .58, .64])
    if P["time"] == "sunset" and not candle:
        key, shadow_tint = np.array([1.0, .86, .68]), np.array([.7, .66, .85])
    elif P["time"] == "night" and not candle:
        key, shadow_tint = np.array([.78, .84, 1.0]), np.array([.5, .52, .7])
    flame = None
    if candle:
        flame = np.array([[cd.X, cd.flame_h, cd.Z] for cd in objs if cd.kind == "candle"])   # every candle is a light
    V = np.array([0, sphi, cphi])

    def project(Pt):
        xc = Pt[..., 0]
        yc = Pt[..., 1] * cphi - Pt[..., 2] * sphi
        d = Pt[..., 1] * sphi + Pt[..., 2] * cphi
        return cx + s * xc, cy - s * yc, d
    # --- background G-buffer (analytic): wall, table top, table front face, below
    yy, xx = np.mgrid[0:H, 0:W].astype(float) + .5
    xc = (xx - cx) / s
    yc = (cy - yy) / s
    Zt = -yc / sphi                       # table plane intersection
    on_table = (Zt >= zb) & (Zt <= zf)
    on_wall = Zt < zb
    Yw = yc / cphi + zb * sphi / cphi      # wall intersection height
    Yf = yc / cphi + zf * sphi / cphi      # front face plane
    front = (Zt > zf) & (Yf > -6.0)
    below = (Zt > zf) & ~front
    GP = np.zeros((H, W, 3))
    GN = np.zeros((H, W, 3))
    GC = np.zeros((H, W, 3))
    GM = np.full((H, W), -1, np.int16)
    GI = np.zeros((H, W), np.int32)
    GD = np.full((H, W), -1e9)
    GP[on_table] = np.stack([xc, np.zeros_like(xc), Zt], -1)[on_table]
    GN[on_table] = (0, 1, 0)
    GP[on_wall] = np.stack([xc, Yw, np.full_like(xc, zb)], -1)[on_wall]
    GN[on_wall] = (0, 0, 1)
    GP[front | below] = np.stack([xc, Yf, np.full_like(xc, zf)], -1)[front | below]
    GN[front | below] = (0, 0, 1)
    # table texture: planks parallel to the front edge, grain along x
    gr = nz(xc * .12 + 3, Zt * 1.4) * .6 + nz(xc * .5, Zt * 4) * .4
    board = np.floor((zf - Zt) / 9.0)
    seam = ((zf - Zt) % 9.0) < .35
    tk = .9 + .14 * gr + .05 * ((board * 7) % 3) / 2
    if P.get("board"):
        seam = np.zeros_like(seam)   # one board, no planks
    if P.get("sill") or (P.get("table_mat") or "") in ("marble", "stone") or setting == "counter":
        tk = .97 + .03 * gr
        seam = np.zeros_like(seam)
    GC[on_table] = (top * (tk * np.where(seam, .78, 1.0))[..., None])[on_table]
    plaster = .94 + .1 * nz(xc * .15, Yw * .15) + .04 * nz(xc * .9, Yw * .9)
    if not smooth and _EXP.get("md_pxramp", "0") != "0":   # wave 19 media (md_pxramp): pixel walls are bands, not blotches
        plaster = plaster.mean() + float(_EXP.get("md_pxplaster", .25)) * (plaster - plaster.mean())
    GC[on_wall] = (wall * plaster[..., None])[on_wall]
    Ytop = (cy / s) / cphi + zb * sphi / cphi   # the wall height seen at the top of the frame
    ysb = min(38.0, Ytop * .5)
    if setting == "counter":   # a kitchen counter: a pale stone top and a tiled splashback
        tile = ((np.abs((xc + 100) % 7.5) < .35) | (np.abs(Yw % 7.5) < .35)) & (Yw < ysb)
        GC[on_wall & (Yw < ysb)] = np.array((222, 226, 222), float) * plaster[..., None][on_wall & (Yw < ysb)]
        GC[on_wall & tile] = np.array((175, 180, 178), float)
    hang = None
    if P.get("kitchen"):
        # a rail of hanging copper pans / a ladle on the wall, away from the window side; they are lit like objects (id 5)
        hang = []
        ry = Ytop * .86
        xl_, xr_ = (0 - cx) / s, (W - cx) / s
        rail = on_wall & (np.abs(Yw - ry) < .5) & (xc > xl_ + (xr_ - xl_) * (.45 if light_side < 0 else .05)) & \
            (xc < xl_ + (xr_ - xl_) * (.95 if light_side < 0 else .55))
        GC[rail] = np.array((60, 50, 45), float)
        x0_ = xl_ + (xr_ - xl_) * (.55 if light_side < 0 else .12)
        for j in range(3):
            r_ = (rng.uniform(.09, .13) if j != 1 else .05) * Ytop
            px_ = x0_ + j * (xr_ - xl_) * .13
            cy_ = ry - 3.5 - r_ - (6 if j == 1 else 0)
            hang.append((px_, cy_, r_, j == 1, ry))

    lip = front & (Yf > -.8)
    GC[front] = (top * .78 * tk[..., None])[front]
    GC[lip] = top * 1.05
    GC[below] = top * .25
    GM[on_table] = WOOD if not P.get("sill") else MATTE
    GM[on_wall | front | below] = MATTE
    GD[:] = (GP[..., 1] * sphi + GP[..., 2] * cphi)
    # window in the wall on the light side
    if P.get("window"):
        wx0 = (W * (.0 if light_side < 0 else .62) - cx) / s
        wx1 = wx0 + W * .38 / s
        wy0, wy1 = (8 if not P.get("sill") else 2), 60
        if setting == "sill":
            wx0, wx1 = (W * .06 - cx) / s, (W * .94 - cx) / s
            wy0, wy1 = 1.5, 90
        win = on_wall & (xc > wx0) & (xc < wx1) & (Yw > wy0) & (Yw < wy1)
        frame = win & ((np.abs(xc - (wx0 + wx1) / 2) < .9) | (np.abs(Yw - (wy0 + wy1) / 2) < .9) |
                       (xc < wx0 + 1.4) | (xc > wx1 - 1.4) | (Yw < wy0 + 1.4) | (Yw > wy1 - 1.4))
        skyc = _mix((150, 190, 235), (230, 236, 240), np.clip((wy1 - Yw) / (wy1 - wy0), 0, 1))
        if P["time"] == "sunset":
            skyc = _mix((120, 110, 170), (250, 180, 110), np.clip((wy1 - Yw) / (wy1 - wy0), 0, 1))
        if P["time"] == "night" or candle:
            skyc = _mix((20, 25, 55), (45, 50, 90), np.clip((wy1 - Yw) / (wy1 - wy0), 0, 1))
        GC[win] = skyc[win]
        GM[win & ~frame] = FLAME
        GC[frame] = np.array((235, 232, 225), float) if not dark else np.array((90, 70, 55), float)
    # --- splat the objects (z-buffer: the nearest sample wins)
    ix, iy, dd = project(Pw)
    vis = (Nw @ V) > -.08
    i_, j_ = np.floor(iy).astype(int), np.floor(ix).astype(int)
    ok = vis & (i_ >= 0) & (i_ < H) & (j_ >= 0) & (j_ < W)
    order = np.argsort(dd[ok], kind="stable")
    sel = np.nonzero(ok)[0][order]
    ii, jj = i_[sel], j_[sel]
    GP[ii, jj] = Pw[sel]
    GN[ii, jj] = Nw[sel]
    GC[ii, jj] = Cw[sel]
    GM[ii, jj] = Mw[sel]
    GI[ii, jj] = Iw[sel]
    GD[ii, jj] = dd[sel]
    _fill_holes(GP, GN, GC, GM, GI, GD)
    for (px_, cy_, r_, ladle, ry_) in (hang or ()):
        # a copper pan / ladle hanging flat against the wall: a dome-shaded disc + its handle up to the rail, its shadow
        dx_, dy_ = xc - px_, Yw - cy_
        dd_ = np.hypot(dx_, dy_ / 1.0) / r_
        disc = on_wall & (GI == 0) & (dd_ < 1)
        hnd = on_wall & (GI == 0) & (np.abs(dx_) < (.5 if not ladle else .3)) & (dy_ > 0) & (Yw < ry_ - .5)
        shd = on_wall & (GI == 0) & ((np.hypot(dx_ + light_side * 1.6, dy_ + 1.6) / r_) < 1) & ~disc & ~hnd
        GC[shd] *= .62
        copper = np.array((205, 115, 65), float)
        nzv = np.sqrt(np.clip(1 - dd_ ** 2, 0, 1))
        for m_, c_ in ((disc, copper), (hnd, copper * .8)):
            GI[m_] = 5
            GM[m_] = METAL
            GC[m_] = c_
            GN[m_] = np.stack([dx_ / r_ * .8, dy_ / r_ * .8, nzv + .2], -1)[m_] if m_ is disc else (0, 0, 1)
            GN[m_] = _nrm(GN[m_])
            GP[m_] = GP[m_] + np.array([0, 0, 1.0])
            GD[m_] = GD[m_] + cphi
        rim = disc & (dd_ > .82)
        GC[rim] = copper * .75
    # --- shadow map from the light (directional; the candle: from the flame toward the group)
    Lsm = Ld if flame is None else _nrm(flame[0] - np.array([np.mean([o.X for o in objs]), 0, np.mean([o.Z for o in objs])]))
    if flame is not None:   # the candle does not shadow its own light (the directional stand-in for a point light)
        keep = ~np.isin(Iw, [o.oid for o in objs if o.kind == "candle"])
        sh = _shadows(Pw[keep], Lsm, GP, GI, GM, s, Iw[keep])
    else:
        sh = _shadows(Pw, Lsm, GP, GI, GM, s, Iw)
    # glass casts a lighter, tinted shadow
    Pg, Ng, Cg, Mg, Ig = GL.arrays()
    shg = _shadows(Pg, Lsm, GP, GI, GM, s, Ig) if len(Pg) else np.zeros((H, W))
    # --- shade (the value plan)
    A = _shade(GP, GN, GC, GM, GI, sh, shg, Ld, key, shadow_tint, top, flame, V, smooth, cloth)
    # wall / table light falloff: brighter on the window side, the wall darker toward the top
    lf = 1 + .22 * light_side * np.clip(xc / (W / s / 2), -1.2, 1.2)
    if dark:
        cxg = np.mean([o.X for o in objs])
        pool = np.exp(-(((xc - cxg - light_side * 8) / (W / s * .45)) ** 2 + ((Yw - 12) / 40) ** 2))
        lf = .55 + .75 * pool
        lf = np.where(on_wall, lf, .75 + .35 * pool)
    tf = np.where(on_wall, 1 - .3 * np.clip(Yw / 70, 0, 1), 1.0)
    bgm = (GI == 0) & (GM != FLAME)
    A[bgm] = A[bgm] * (lf * tf)[bgm][:, None]
    # rule (window beam, knob stillbeam): a window is the light you can SEE - its light falls through a window in the side
    # wall onto the table and the back wall as a bright skewed patch (Vermeer); outside the beam the room is in shade
    if P.get("window") and not candle and on("stillbeam") and setting != "sill":
        Xw = light_side * (W / s / 2 + 14)
        t_ = (Xw - GP[..., 0]) / Ld[0]
        Yh = GP[..., 1] + t_ * Ld[1]
        Zh = GP[..., 2] + t_ * Ld[2]
        zc = (zb + zf) / 2 + rng.uniform(-4, 4)
        zr = (zf - zb) * .55 + 6
        def _sm(v, lo, hi, e=3.0):
            return np.clip((v - lo) / e, 0, 1) * np.clip((hi - v) / e, 0, 1)
        beam = _sm(Yh, 10, 75) * _sm(Zh, zc - zr, zc + zr)
        mull = (np.abs(Yh - 42) < 1.0) | (np.abs(Zh - zc) < .8)   # the window's cross bars in the patch
        beam = np.where(mull, beam * .55, beam)
        amb = .62
        bm = beam if smooth else np.where(beam > .66, 1.0, np.where(beam > .2, .55, 0.0))
        k_ = np.where(GM == FLAME, 1.0, amb + (1 - amb) * bm)
        warmb = np.array([1.04, 1.0, .94]) if P["time"] != "sunset" else np.array([1.1, .96, .82])
        A = A * k_[..., None] * np.where((bm > .5)[..., None], warmb, 1.0)
        trace.append("still: the window's light falls as a patch on the table and wall")
    # contact occlusion on the table round the things that stand on it
    A = _contact(A, GP, GI, GD, Pw, Iw, s, (on_table & (GI == 0)) | (GI == 1))
    # --- glass over the opaque picture
    if len(Pg):
        A = _glass(A, Pg, Ng, Cg, Ig, GD, project, V, Ld, key, s, W, H, smooth)
        # glass edges need ids for the outline pass (no outline drawn on glass itself)
    if flame is not None:
        fx, fy, _ = project(flame)
        glow = np.zeros((H, W))
        for k in range(len(fx)):
            rr = np.hypot(xx - fx[k], yy - fy[k]) / (W * .45)
            glow = np.maximum(glow, np.clip(1 - rr, 0, 1) ** 2)
        A = A * (.72 + .6 * glow[..., None]) + np.array([60, 35, 10]) * glow[..., None] ** 3
    A = np.clip(A, 0, 255)
    if CAPTURE.get("on"):   # wave 15 (gbuf): hand the painter's own G-buffer to pydraw/gbuf.py (before outlines / downsample)
        CAPTURE.update(GI=GI, GN=GN, GM=GM, GD=GD, GC=GC, A=A.copy(), Ld=Ld, sphi=sphi, cphi=cphi, key=key,
                       objs=[(o.oid, o.kind) for o in objs], plan=P, on_table=on_table, on_wall=on_wall,
                       light_side=light_side, cy=cy, time=P.get("time", "day"), SS=SS, flame=flame,
                       proj=(cx, cy, s, sphi, cphi))
    if not smooth:
        A = _outlines(A, GI, GD, GM, light_side)
        from . import ramps as _ramps   # wave 14 (craft2, knob mr_still): the pixel still life gets material ramps
        if _ramps.on("mr_still"):
            A = _ramps.snap_plain(A, np.asarray(GI, np.int64), trace, light_side)
    else:
        A = A.reshape(R, 2, R, 2, 3).mean((1, 3))
    trace.append("still: %s" % ", ".join(sorted({o.kind for o in objs})) + (" + cloth" if cloth else "") + (" + candle light" if candle else ""))
    return A


def _fill_holes(GP, GN, GC, GM, GI, GD):
    """splat gaps: a background pixel between two pixels of the same object takes its neighbour's sample"""
    for _ in range(2):
        for ax in (0, 1):
            a = np.roll(GI, 1, ax)
            b = np.roll(GI, -1, ax)
            hole = (a == b) & (a != 0) & (GI != a)
            hole &= np.roll(GD, 1, ax) > GD
            if not hole.any():
                continue
            src = tuple(np.roll(arr, 1, ax) for arr in (GP, GN, GC, GM, GI, GD))
            for dst, sr in zip((GP, GN, GC, GM, GI, GD), src):
                dst[hole] = sr[hole]


def _shadows(Pocc, Ld, GP, GI, GM, s, Iocc):
    """shadow map: the occluders' samples projected along the light; a pixel whose world point lies behind them is
    in cast shadow (3x3 PCF -> 0..1). A thing never casts on itself here (its own form shadow is the terminator), so
    each visible id gets a map without its own samples"""
    H, W = GI.shape
    out = np.zeros((H, W))
    if not len(Pocc):
        return out
    from scipy import ndimage
    a = _nrm(np.cross(Ld, [0, 0, 1]))
    b = _nrm(np.cross(Ld, a))
    cell = .7 / s
    la, lb, ld = Pocc @ a, Pocc @ b, Pocc @ Ld
    a0, b0 = la.min() - 2, lb.min() - 2
    na, nb = int((la.max() - a0) / cell) + 4, int((lb.max() - b0) / cell) + 4
    if na * nb > 4e6:
        cell *= math.sqrt(na * nb / 4e6)
        na, nb = int((la.max() - a0) / cell) + 4, int((lb.max() - b0) / cell) + 4
    ca, cb = ((la - a0) / cell).astype(int), ((lb - b0) / cell).astype(int)
    qa, qb, qd = GP @ a, GP @ b, GP @ Ld
    ia = ((qa - a0) / cell).astype(int)
    ib = ((qb - b0) / cell).astype(int)
    bias = 2.0 * cell + .25
    groups = [(0, GI == 0, None)] + [(int(k), GI == k, Iocc != k) for k in np.unique(GI) if k > 0]
    for k, pm, keep in groups:
        if not pm.any():
            continue
        SM = np.full((na, nb), -1e9)
        if keep is None:
            np.maximum.at(SM, (ca, cb), ld)
        elif keep.any():
            np.maximum.at(SM, (ca[keep], cb[keep]), ld[keep])
        else:
            continue
        SM = ndimage.maximum_filter(SM, size=2)   # close tiny gaps between samples
        pa, pb, pd = ia[pm], ib[pm], qd[pm]
        acc = np.zeros(len(pa))
        for da in (-1, 0, 1):
            for db in (-1, 0, 1):
                ja, jb = pa + da * 2, pb + db * 2
                inside = (ja >= 0) & (ja < na) & (jb >= 0) & (jb < nb)
                v = np.full(len(pa), -1e9)
                v[inside] = SM[ja[inside], jb[inside]]
                acc += (v > pd + bias)
        out[pm] = acc / 9
    return out


def _shade(GP, GN, GC, GM, GI, sh, shg, Ld, key, shadow_tint, top, flame, V, smooth, cloth):
    """the painter's value plan per pixel: light / halftone / core shadow / shadow / reflected light, cast shadows join
    the shadow family, highlights on glossy things. Light colour cool-neutral, shadows warm (window) or the reverse
    under a candle"""
    H, W = GI.shape
    N = GN
    if flame is not None:
        best = None
        for f in flame:   # each pixel is lit by the candle that lights it most
            Lk = _nrm(f[None, None, :] - GP)
            fk = np.clip(1.45 - np.linalg.norm(f[None, None, :] - GP, axis=-1) / 80, .35, 1.3)
            sc = np.clip((GN * Lk).sum(-1), -.2, 1) * fk
            if best is None:
                best, Lp, fall = sc, Lk, fk
            else:
                b = sc > best
                best = np.where(b, sc, best)
                Lp = np.where(b[..., None], Lk, Lp)
                fall = np.where(b, fk, fall)
    else:
        Lp = np.broadcast_to(Ld, GP.shape)
        fall = np.ones((H, W))
    lam = (N * Lp).sum(-1)
    obj = GI > 0
    shadowed = sh if smooth else (sh > .45).astype(float)
    gsh = shg if smooth else (shg > .45).astype(float)
    eff = lam * (1 - shadowed) + np.minimum(lam, -.3) * shadowed
    if smooth:
        xp = [-1, -.3, -.12, .02, .25, .6, 1]
        fp = [.55, .52, .44, .62, .8, .95, 1.04]
        v = np.interp(eff, xp, fp)
    else:
        v = np.select([eff > .6, eff > .28, eff > .02, eff > -.22], [1.02, .88, .74, .46], .54)
    flatbg = ~obj
    # background planes: no core band, just lit vs cast shadow
    v = np.where(flatbg, np.where(shadowed > .5, .6, 1.0) * (.92 + .1 * np.clip(lam, 0, 1)), v)
    v = np.where(flatbg & ~(shadowed > .5) & (gsh > .5), .8, v)
    # cloth is soft: a gentler core
    cl = GM == CLOTH
    # cloth is soft: inside each fold tube light / halftone / core / a lifted shadow (light bounced between the folds)
    vcl = np.interp(eff, [-1, -.12, .05, .3, .65, 1], [.86, .8, .86, .93, 1.0, 1.02]) if smooth else \
        np.select([eff > .55, eff > .2, eff > -.08], [1.0, .93, .85], .88)
    v = np.where(cl, vcl, v)
    lit_fam = eff > .02
    tint = np.where(lit_fam[..., None], key, shadow_tint)
    tint = np.where((cl & ~lit_fam)[..., None], (shadow_tint + key) / 2, tint)   # a cloth's folds: gentle shadow colour
    A = GC * v[..., None] * tint
    # rule (painters): shadows keep their chroma - a shadowed orange is a deep red-orange, not brown
    shf = obj & ~lit_fam & ~cl
    if shf.any():
        l_ = A[shf].mean(-1, keepdims=True)
        A[shf] = l_ + (A[shf] - l_) * 1.3
    # reflected light: the shadow side that faces down / away picks up the table colour (warm bounce)
    bounce = (top / 255.0) * 60 + 20
    refl = np.clip(-N[..., 1], 0, 1) * .8 + np.clip(-(N[..., 0] * Ld[0]), 0, 1) * .25
    if not smooth:
        refl = np.where(refl > .45, .6, np.where(refl > .2, .3, 0))
    rmask = obj & ~lit_fam
    A[rmask] += (bounce[None, :] * refl[rmask][:, None]) * (GC[rmask] / 255 * .7 + .3)
    # terminator: the core band is slightly more saturated
    core = obj & (eff <= .02) & (eff > -.22) & (not smooth)
    if core.any():
        l_ = A[core].mean(-1, keepdims=True)
        A[core] = l_ + (A[core] - l_) * 1.25
    A = A * fall[..., None]
    # highlights
    Hv = _nrm(Lp + V)
    sp = (N * Hv).sum(-1)
    thr = np.full((H, W), 2.0)
    mix = np.zeros((H, W))
    for m, (t_, k_, _) in MAT.items():
        sel = GM == m
        thr[sel] = t_
        mix[sel] = k_
    hl = obj & (sp > thr) & (shadowed < .5)
    hc = 255 * np.array([1.0, 1.0, .98]) * (key / key.max())
    if smooth:
        w = np.clip((sp - thr) / (1 - thr + 1e-6) * 3, 0, 1) * mix * (shadowed < .5)
        A = A + (hc - A) * w[..., None]
    else:
        tgt = np.where((GM[hl] == SKIN)[:, None], hc * .72 + np.clip(GC[hl] * 1.15, 0, 255) * .28, hc)   # skins: tinted, softer
        A[hl] = A[hl] + (tgt - A[hl]) * mix[hl][:, None]
    # a broad soft sheen on glaze / metal (the window's reflection), one band below the highlight
    sheen = obj & np.isin(GM, (GLAZE, METAL, DARKGLASS, LIQUID, SKIN)) & (sp > .93) & ~hl & (shadowed < .5)
    A[sheen] = A[sheen] + (hc - A[sheen]) * np.where(GM[sheen] == SKIN, .14, .22)[:, None]
    # metal: dark reflections next to the light (polished surfaces mirror the dark room)
    met = obj & (GM == METAL) & (sp < .55) & (sp > .3)
    A[met] *= .7
    em = GM == FLAME
    A[em] = GC[em]
    return A


def _contact(A, GP, GI, GD, Pw, Iw, s, table_mask):
    """ambient occlusion on the table / cloth right round each thing's footprint, and a cavity term between packed
    things (fruit in a heap)"""
    from scipy import ndimage
    H, W = GI.shape
    low = (Pw[:, 1] < 1.2) & (Iw > 1)
    if low.any():
        x0, z0 = Pw[:, 0].min() - 10, Pw[:, 2].min() - 10
        cell = .5
        nx_ = int((Pw[:, 0].max() + 10 - x0) / cell) + 1
        nz_ = int((Pw[:, 2].max() + 10 - z0) / cell) + 1
        occ = np.zeros((nx_, nz_))
        occ[((Pw[low, 0] - x0) / cell).astype(int), ((Pw[low, 2] - z0) / cell).astype(int)] = 1
        occ = ndimage.gaussian_filter(occ, 2.2 / cell * .5)
        occ = np.clip(occ * 5, 0, 1)
        gx = ((GP[..., 0] - x0) / cell).astype(int)
        gz = ((GP[..., 2] - z0) / cell).astype(int)
        inside = table_mask & (gx >= 0) & (gx < nx_) & (gz >= 0) & (gz < nz_)
        o = np.zeros((H, W))
        o[inside] = occ[gx[inside], gz[inside]]
        o = np.where(o > .55, .62, np.where(o > .2, .82, 1.0))
        A = A * o[..., None]
    # cavity: a pixel much farther than its neighbours (a gap between fruits) darkens
    obj = GI > 1
    if obj.any():
        r = max(1, int(round(s * .35)))
        nb = np.maximum.reduce([np.roll(GD, (dy, dx), (0, 1)) for dy, dx in ((r, 0), (-r, 0), (0, r), (0, -r))])
        cav = obj & (nb - GD > 1.6) & (GI == np.roll(GI, r, 0))
        A[cav] *= .8
    return A


def _glass(A, Pg, Ng, Cg, Ig, GD, project, V, Ld, key, s, W, H, smooth):
    """transparent glass composited over the painted picture: the backdrop seen through it (shifted a little,
    tinted by the glass colour, darker toward the edges where the light crosses more glass), a vertical window
    streak and a small second highlight, a bright rim"""
    ix, iy, dd = project(Pg)
    facing = Ng @ V
    i_, j_ = np.floor(iy).astype(int), np.floor(ix).astype(int)
    ok = (i_ >= 0) & (i_ < H) & (j_ >= 0) & (j_ < W)
    ok &= dd > GD[np.clip(i_, 0, H - 1), np.clip(j_, 0, W - 1)] - .05
    front = ok & (facing > 0)
    order = np.argsort(dd[front])
    sel = np.nonzero(front)[0][order]
    gi = np.zeros((H, W), np.int32)
    gn = np.zeros((H, W, 3))
    gc = np.zeros((H, W, 3))
    gi[i_[sel], j_[sel]] = Ig[sel]
    gn[i_[sel], j_[sel]] = Ng[sel]
    gc[i_[sel], j_[sel]] = Cg[sel]
    m = gi > 0
    if not m.any():
        return A
    from scipy import ndimage
    m = ndimage.binary_closing(m, iterations=1) & (ndimage.binary_dilation(gi > 0) )
    fz = np.clip((gn * V).sum(-1), .05, 1)
    thick = np.clip(1 / fz, 1, 4)
    tint = np.clip(gc / 255.0, .2, 1)
    behind = A.copy()
    # refraction: sample a little toward the centre of the glass silhouette (a cylinder lens flips and squeezes)
    shift = np.round(-gn[..., 0] * 2.0).astype(int)
    jj = np.clip(np.arange(W)[None, :] + shift, 0, W - 1)
    behind = behind[np.arange(H)[:, None], jj]
    T_ = tint ** (thick[..., None] * .8)
    out = behind * T_ * .9 + 18
    edge = fz < .35
    out[edge] = out[edge] * .55 + gc[edge] * .15
    sp = (gn * _nrm(Ld + V)).sum(-1)
    hc = 255 * key / key.max()
    hl = m & (sp > .93)
    out[hl] = out[hl] * .2 + hc * .8
    # the second, smaller reflection on the far side (the room behind the viewer)
    s2 = (gn * _nrm(np.array([-Ld[0], .3, 1.0]))).sum(-1)
    h2 = m & (s2 > .985) & ~hl
    out[h2] = out[h2] * .5 + hc * .5
    A2 = A.copy()
    A2[m] = out[m]
    return A2


def _cloth(G, cloth, objs, zf, zb, s, cx, W, xs, rng, nz, light_side):
    """a cloth on the table that hangs over the front edge: flat on the top with a few soft ridges, a rounded edge,
    then vertical folds that deepen toward the hem; checks follow the folds (they are in cloth coordinates)"""
    full = cloth.get("full")
    colname = cloth.get("color")
    col = _ccol(colname)
    if col is None:
        col = np.array((238, 236, 230), float) if not cloth.get("check") else np.array((200, 60, 60), float)
    xl, xr = (0 - cx) / s - 4, (W - cx) / s + 4
    if not full:   # a cloth thrown over part of the table, from the light side
        span = (xr - xl) * rng.uniform(.5, .65)
        if light_side < 0:
            xr = xl + span
        else:
            xl = xr - span
    zback = zb + (1.5 if full else (zf - zb) * rng.uniform(.25, .45))
    drop = 40.0 if full else rng.uniform(9, 15)
    Ltop = zf - zback
    Lall = Ltop + 1.2 + drop
    nu = int((xr - xl) * xs * 2.2)
    nv = int(Lall * xs * 3.6)
    ph = [rng.uniform(0, 6.3) for _ in range(4)]
    fw = rng.uniform(8, 12)
    folds = []
    xk = xl + rng.uniform(0, 3)
    while xk < xr + 4:
        wk = rng.choice([2.2, 3.0, 3.4, 5.0, 7.0, 9.0])   # big - medium - small, not a regular rhythm
        folds.append((xk + wk, wk, wk * rng.uniform(.25, .65)))
        xk += wk * rng.uniform(1.1, 2.8)

    def fn(U, Vv):
        x = xl + U * (xr - xl)
        sarc = Vv * Lall
        y = np.zeros_like(x)
        z = np.zeros_like(x)
        ontop = sarc < Ltop
        # top: flat with a few low ridges near the edge (the cloth was pushed)
        rid = .35 * np.sin(x / fw * 2.1 + ph[0]) * np.clip((sarc - Ltop * .4) / (Ltop * .6), 0, 1)
        y = np.where(ontop, .15 + np.maximum(rid, 0) * (1 if not full else .4), y)
        z = np.where(ontop, zback + sarc, z)
        # over the edge: a quarter round
        e = (sarc - Ltop) / 1.2
        oe = (e >= 0) & (e < 1)
        ang = np.clip(e, 0, 1) * math.pi / 2
        y = np.where(oe, .15 + .6 * (np.cos(ang) - 1) , y)
        z = np.where(oe, zf + .6 * np.sin(ang), z)
        # hanging: folds are tubes hanging from points on the edge, narrow there and opening downward (V shapes), widths
        # big-medium-small in an irregular rhythm; ridges hang a little lower, so the hem zig-zags
        dn = sarc - Ltop - 1.2
        hang = dn >= 0
        taper = .22 + .78 * np.clip(dn / 9, 0, 1)
        f = np.zeros_like(x)
        for (xk, wk, ak) in folds:
            t = (x - xk) / (wk * taper)
            f = f + ak * np.where(np.abs(t) < 1, np.cos(t * math.pi / 2) ** 2, 0) * np.clip(dn / 5, 0, 1) ** .6
        fmax = max(ak for _, _, ak in folds) if folds else 1
        y = np.where(hang, -.45 - dn * (1 + .09 * f / fmax), y)
        z = np.where(hang, zf + .6 + f, z)
        return np.stack([x, y, z], -1)

    def cf(U, Vv, Pp):
        c = np.broadcast_to(col, U.shape + (3,)).copy()
        x = xl + U * (xr - xl)
        sarc = Vv * Lall
        if cloth.get("check"):
            a = np.floor(x / 2.6) % 2
            b = np.floor(sarc / 2.6) % 2
            c = _mix((246, 243, 236), col, (.42 * (a + b)))
        hem = sarc > Lall - 1.0
        c = np.where(hem[..., None], c * .92, c)
        c = c * (1 + .03 * (nz(x * .8, sarc * .8) - .5))[..., None]
        return c
    # the hem is wavy: cut the surface where the drop passes the hem line
    surface(G, fn, nu, nv, (np.eye(3), np.zeros(3)), cf, CLOTH, 1, two_sided=True, flip=True)


def _outlines(A, GI, GD, GM, light_side):
    """found edges: a pixel of a NEARER thing next to a farther thing / the background gets the object's own darkest
    tone; lost where the thing is lit and already lighter than what is behind it; none on glass / flames / cloth folds"""
    H, W = GI.shape
    out = A.copy()
    lum = A @ np.array([.3, .59, .11])
    O = np.zeros((H, W), bool)
    obj = (GI > 1) & ~np.isin(GM, (FLAME, GLASS))
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        nI = np.roll(GI, (dy, dx), (0, 1))
        nD = np.roll(GD, (dy, dx), (0, 1))
        nL = np.roll(lum, (dy, dx), (0, 1))
        e = obj & ((nI != GI) & (nD < GD - .8))
        lost = lum > nL + 55
        O |= e & ~lost
    # one pixel wide on the outside only (thin lines): keep O pixels that have a non-O same-id neighbour
    c = A[O]
    l_ = c.mean(-1, keepdims=True)
    dark = (l_ + (c - l_) * 1.3) * .5
    out[O] = dark
    return out


# ------------------------------------------------------------------------------------------------ general-path hook
SPRITE = {"bowl": "bowl", "basket": "basket", "vase": "vase", "jar": "jar", "plate": "plate", "pitcher": "pitcher",
          "bottle": "bottle", "teapot": "teapot", "wine glass": "wine glass", "cup": "cup", "bouquet": "vase"}
_WORDS = {"bowl": ("bowl", "dish"), "basket": ("basket", "bucket", "crate"), "vase": ("vase", "bouquet"), "jar": ("jar",),
          "plate": ("plate", "platter", "tray"), "pitcher": ("pitcher", "jug"), "bottle": ("bottle",), "cup": ("cup", "mug", "teacup"),
          "wine glass": ("glass",), "teapot": ("teapot",)}


def sprite(cv, ctx, it, scene, trace):
    """(knob still_sprite) the general layout path: a container whose prompt names its contents ("a basket of apples in
    the grass", "a cat by a bowl of milk", "a girl with a vase of tulips") is painted by the still-life painter at the
    instance's box - constructed volumes, the contents heaped in it with occlusion - and lit by the scene's own key
    (ctx.L side + key colour, formlight's shadow tints), then pasted with its own ids (formlight / matpx skip them).
    knob still_sprite_all=1 also paints containers without named contents. Returns True when it drew."""
    if not on("still_sprite") or it.concept not in SPRITE or (getattr(it, "attrs", None) or {}).get("text"):
        return False
    try:
        return _sprite(cv, ctx, it, scene, trace)
    except Exception as ex:
        if _EXP.get("still_debug"):
            import traceback
            traceback.print_exc()
        trace.append("still: sprite skipped (%s)" % str(ex)[:60])
        return False


def _sprite(cv, ctx, it, scene, trace):
    import random
    kind = SPRITE[it.concept]
    t = " ".join((scene.get("text") or "").lower().split())
    cont = None
    words = _WORDS.get(kind, (kind,))
    m = re.search(r"\b(%s)\s+of\s+((?:\w+\s+){0,3}?)(%s)\b" % ("|".join(words), "|".join(sorted(CONTENT, key=len, reverse=True))), t)
    if m:
        adjs = m.group(2).split()
        cont = {"kind": CONTENT[m.group(3)], "color": next((a for a in adjs if a in _colors()), None)}
    if kind == "bowl" and re.search(r"\bfruit bowl\b", t):
        cont = {"kind": "fruit", "color": None}
    if it.concept == "bouquet" and cont is None:
        cont = {"kind": "flower", "color": it.color}
    if cont is None and _EXP.get("still_sprite_all", "0") == "0":
        return False
    if cont is not None and cont["kind"] in ("soup",):
        return False
    col = it.color if isinstance(it.color, str) else None
    if col and cont and not re.search(r"\b%s\s+(?:\w+\s+)?(?:%s)\b" % (re.escape(col), "|".join(words)), t):
        col = None   # "a bowl of red apples": red is the apples'
    seed = (getattr(it, "k", 0) * 7919 + len(t) * 131 + int(it.x)) & 0xffff
    rng = random.Random(seed)
    nz = Noise(seed)
    P_TEXT[0] = t
    o = {"kind": kind, "count": 1, "color": col, "contents": cont, "material": getattr(it, "material", None), "word": kind}
    ob = _make(kind, o, _ccol(col), cont, rng, nz, 0)
    if ob is None:
        return False
    ob.X = ob.Z = 0.0
    ob.yaw = rng.uniform(-.4, .4)
    W, H = cv.w, cv.h
    phi = math.radians(20)
    sphi, cphi = math.sin(phi), math.cos(phi)
    s = it.w / (2.0 * ob.r * 1.04)
    s = min(s, max(it.h, it.w * .5) * 2.2 / max(ob.h * cphi + 2 * ob.r * sphi, 1))
    if s * ob.r < 2.5:
        return False   # too small to construct: the concept's own drawing reads better
    cx = it.x
    cy = it.y - s * ob.r * sphi
    L = ctx.L
    side = 1.0 if L.d[0] >= 0 else -1.0
    Ld = _nrm([side * .78, .62, .5])
    key = np.array(L.key, float)
    key = key / max(key.max(), 1e-6)
    key = 1 - (1 - key) * .45   # rule: a coloured key warms the local colour, it never replaces it (milk stays white)
    tm = ctx.time
    indoor = ctx.place in ("studio", "table", "room", "kitchen", "bathroom", "bedroom", "office")
    shadow_tint = np.array({"sunset": (.68, .64, .82), "night": (.64, .66, .82)}.get(tm, (.72, .7, .8) if indoor else (.7, .72, .86)))
    G, GL = Geo(), Geo()
    oid = 100
    ob.oid = oid
    if getattr(ob, "glassy", False):
        ob.draw(G, s, oid, ob, GL=GL)
    else:
        ob.draw(G, s, oid, ob)
    Pw, Nw, Cw, Mw, Iw = G.arrays()
    V = np.array([0, sphi, cphi])

    def project(Pt):
        return cx + s * Pt[..., 0], cy - s * (Pt[..., 1] * cphi - Pt[..., 2] * sphi), Pt[..., 1] * sphi + Pt[..., 2] * cphi
    GP = np.zeros((H, W, 3))
    GN = np.zeros((H, W, 3))
    GC = np.zeros((H, W, 3))
    GM = np.full((H, W), -1, np.int16)
    GI = np.zeros((H, W), np.int32)
    GD = np.full((H, W), -1e9)
    ix, iy, dd = project(Pw)
    i_, j_ = np.floor(iy).astype(int), np.floor(ix).astype(int)
    ok = ((Nw @ V) > -.08) & (i_ >= 0) & (i_ < H) & (j_ >= 0) & (j_ < W)
    if cv.clip_y is not None:
        ok &= i_ < cv.clip_y
    sel = np.nonzero(ok)[0][np.argsort(dd[ok], kind="stable")]
    ii, jj = i_[sel], j_[sel]
    GP[ii, jj], GN[ii, jj], GC[ii, jj], GM[ii, jj], GI[ii, jj], GD[ii, jj] = Pw[sel], Nw[sel], Cw[sel], Mw[sel], Iw[sel], dd[sel]
    _fill_holes(GP, GN, GC, GM, GI, GD)
    if not (GI > 0).any():
        return False
    GI0 = GI.copy()
    sh = _shadows(Pw, Ld, GP, np.where(GI > 0, GI, -1), GM, s, Iw)
    A0 = np.asarray(cv.px, float)
    gy, gx = min(H - 1, int(it.y) + 2), min(W - 1, max(0, int(it.x)))
    top = A0[gy, gx].copy()
    A = _shade(GP, GN, GC, GM, GI, sh, np.zeros((H, W)), Ld, key, shadow_tint, top, None, V, cv.ss != 1, None)
    A = _contact(A, GP, GI, GD, Pw, Iw, s, np.zeros((H, W), bool))
    obj = GI > 0
    A = np.where(obj[..., None], np.clip(A, 0, 255), A0)
    if GL.P:
        Pg, Ng, Cg, Mg, Ig = GL.arrays()
        A = _glass(A, Pg, Ng, Cg, Ig, GD, project, V, Ld, key, s, W, H, cv.ss != 1)
    if cv.ss == 1:
        A = _outlines(A, GI, GD, GM, side)
    changed = obj | (np.abs(A - A0).sum(-1) > 1)
    ys, xs_ = np.nonzero(changed)
    base = cv.cur_id
    idmap = {}
    for y, x in zip(ys.tolist(), xs_.tolist()):
        p = A[y, x]
        q = cv.px[y][x]
        q[0], q[1], q[2] = float(p[0]), float(p[1]), float(p[2])
        g = int(GI0[y, x])
        if g == 0:
            continue
        if g == oid or base is None:
            cv.ids[y][x] = base if base is not None else cv.ids[y][x]
        else:
            nid = idmap.get(g)
            if nid is None:
                nid = idmap[g] = 1000000 + (base or 0) * 1000 + len(idmap) + 1
                cv.id_concept[nid] = it.concept
                cv.id_inst[nid] = it
            cv.ids[y][x] = nid
    it.form_skip = True
    it.form_kind = "keep"   # formlight keeps the painted values but still lays its footprint shadow on the ground
    trace.append("still: %s%s painted by the still-life painter (constructed, contents with occlusion)" %
                 (it.concept, " of %s" % cont["kind"] if cont else ""))
    return True
