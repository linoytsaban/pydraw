"""Language rules (night wave, lane "language"): long / odd prompts lose less meaning.

Hooks in parse(): pre(toks) rewrites token runs before the imagine pre-pass; post(scene, trace) runs after the
action / character post-passes and before imagine.post. Rules, not prompts:

  quantity  number phrases the parser read as unknown words: "a dozen" = 12, "half a dozen" = 6, "a trio of" = 3,
            eleven..twenty, "two or three" = 3, "countless / dozens of / hundreds of / numerous" = many (12 / 8).
  clause    relative clauses are flattened so the old rules see the plain phrase: "a dog that is waiting" =
            "a dog waiting", "a car that has been abandoned" = "a car abandoned", "a boy whose kite is stuck in a tree"
            = "a boy with a kite stuck in a tree" (the kite is his; the tree holds the kite, not the boy).
  condition rare adjectives of state / wear / form ("gnarled", "tattered", "gleaming", "overgrown", "rusty",
            "chubby", "gaunt", "withered", "glowing") -> entity["attrs"]["cond"]: a list of condition classes that the
            renderers draw generically on any object (pydraw/condition_px.py). Hand lexicon + WordNet relatives
            (synonyms / similar-to of a hand word), so an unlisted adjective ("decrepit", "corroded") still lands.
            The adjective belongs to the noun after it ("a rusty tractor"), or before it when predicative
            ("the fence is weathered", "a tractor, rusty and half buried").
  verb      -ing words left unknown get a pose / action from WordNet's verb hierarchy (travel -> walking,
            rest -> lying, consume -> eat), after the hand verb table in actions.py.
  negation  "a tree without leaves" / "a cat with no tail": a negated PART of the thing named before becomes
            attrs["absent"] (the leafless tree drops its canopy) instead of a lost noun.

Knobs: PYDRAW_LANG=0 turns the whole module off; PYDRAW_LANG_OFF=quantity,clause,condition,verb,negation turns off
single rules. Every decision is logged with the prefix "language:".
"""
import os
import re

NUM_WORDS = {"eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15, "sixteen": 16, "seventeen": 17,
             "eighteen": 18, "nineteen": 19, "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "hundred": 100}
MANY = {"countless": 12, "innumerable": 12, "numberless": 12, "myriad": 12, "myriads": 12, "dozens": 12, "hundreds": 12,
        "thousands": 12, "millions": 12, "scores": 12, "multitude": 12, "numerous": 8, "plenty": 8, "tons": 10, "loads": 10,
        "masses": 10, "heaps": 8}
GROUP_N = {"trio": 3, "quartet": 4, "quintet": 5, "sextet": 6, "octet": 8, "score": 12, "brace": 2, "duo": 2, "twosome": 2,
           "threesome": 3, "foursome": 4, "half dozen": 6}
SMALL = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10}


# colour names the parser dropped (28 of 35 common ones). Unambiguous words become colours anywhere; words that are also
# things ("a rose", "a plum", "an olive") only right before another noun ("a rose dress"), as "<word>hue".
COLOR_PLAIN = {"mauve": (176, 120, 160), "ochre": (204, 140, 40), "indigo": (75, 40, 130), "burgundy": (128, 20, 45),
               "khaki": (195, 176, 120), "aqua": (60, 210, 210), "azure": (40, 130, 230), "cerulean": (40, 125, 200),
               "chartreuse": (175, 225, 40), "fuchsia": (225, 50, 180), "vermilion": (225, 60, 35), "sienna": (160, 82, 45),
               "umber": (110, 70, 40), "taupe": (140, 125, 110), "periwinkle": (140, 150, 235),
               "skyblue": (125, 190, 235), "babyblue": (160, 205, 240), "forestgreen": (34, 110, 50),
               "hotpink": (240, 80, 160)}
COLOR_NOUNY = {"rose": (225, 110, 140), "peach": (250, 185, 140), "plum": (110, 40, 90), "salmon": (245, 135, 115),
               "olive": (120, 125, 45), "amber": (235, 160, 30), "coral": (245, 120, 100), "mustard": (215, 170, 40),
               "lavender": (180, 160, 220), "lilac": (195, 160, 215), "mint": (150, 225, 180), "emerald": (30, 160, 90),
               "ivory": (245, 240, 225), "charcoal": (55, 55, 60), "ruby": (170, 20, 50), "sapphire": (25, 70, 170),
               "cherry": (190, 20, 45), "lemon": (245, 225, 70), "chocolate": (110, 65, 35), "honey": (225, 165, 50),
               "wine": (115, 20, 40), "sand": (215, 195, 150), "slate": (95, 110, 125), "steel": (130, 140, 150)}
# rule: "a plum tree", "peach pie", "lemon juice": the fruit / plant, not its colour
COLOR_NOT_BEFORE = {"tree", "trees", "bush", "bushes", "blossom", "blossoms", "pie", "pies", "jam", "juice", "sauce", "cake",
                    "cakes", "tea", "oil", "branch", "branches", "garden", "gardens", "field", "fields", "pit", "seed", "seeds",
                    "petal", "petals", "orchard", "grove", "slice", "slices", "tart", "bud", "buds", "plant", "plants",
                    "leaf", "leaves", "ice", "candy", "drop", "drops", "bar", "bars", "milk", "chip", "chips"}
COLOR_PAIRS = {("sky", "blue"): "skyblue", ("baby", "blue"): "babyblue", ("forest", "green"): "forestgreen",
               ("hot", "pink"): "hotpink", ("navy", "blue"): "navy", ("lime", "green"): "lime", ("blood", "red"): "crimson",
               ("royal", "blue"): "sapphirehue", ("mint", "green"): "minthue", ("olive", "green"): "olivehue",
               ("lemon", "yellow"): "lemonhue", ("cherry", "red"): "cherryhue", ("rose", "pink"): "rosehue"}


def _compound(a, b):
    """'wine glass', 'chocolate cake', 'honey bee': a two-word noun the registry knows"""
    from .understanding import index
    return (a, b) in index() or (a + b,) in index()


def colors_add(COLORS):
    if on("colors"):
        for k, v in COLOR_PLAIN.items():
            COLORS.setdefault(k, v)
        for k, v in COLOR_NOUNY.items():
            COLORS.setdefault(k + "hue", v)


def _colors(toks, trace):
    from .understanding import COLORS
    out, i, n = [], 0, len(toks)
    while i < n:
        t = toks[i]
        if i + 1 < n and (t, toks[i + 1]) in COLOR_PAIRS and COLOR_PAIRS[(t, toks[i + 1])] in COLORS:
            out.append(COLOR_PAIRS[(t, toks[i + 1])])
            trace.append("language: colour '%s %s' -> %s" % (t, toks[i + 1], out[-1]))
            i += 2
            continue
        if t in COLOR_NOUNY and t not in COLOR_PLAIN and i + 1 < n and (toks[i + 1] in ("colored", "coloured", "tinted")
                                                                       or (_nounish(toks[i + 1]) and toks[i + 1] not in AUX
                                                                           and toks[i + 1] not in COLOR_NOT_BEFORE)) \
                and not (out and out[-1] in ("of",)) and t + "hue" in COLORS and not _compound(t, toks[i + 1]):
            out.append(t + "hue")   # "a rose dress", "an olive jacket"; "a rose in a vase" stays a rose
            trace.append("language: colour '%s' before a noun -> %s" % (t, out[-1]))
            i += 1 + (1 if toks[i + 1] in ("colored", "coloured", "tinted") else 0)
            continue
        if t in COLOR_PLAIN and i + 1 < n and toks[i + 1] in ("colored", "coloured", "tinted"):
            out.append(t)
            i += 2
            continue
        out.append(t)
        i += 1
    return out


def settings_add(SETTINGS):
    if on("setting"):
        for k, v in SETTINGS_ADD.items():
            SETTINGS.setdefault(k, ("place", v))
        for k in ("puddle", "puddles"):   # rule: a puddle is wet ground after rain (pixel rain draws puddles), not a blob
            SETTINGS.setdefault(k, ("weather", "rain"))
    if on("summer"):
        # rule (shift 3): summer was an unknown word ("a snowman melting in the summer sun"); it is a season like
        # autumn / spring (renderers that know no summer look keep their default sunny day)
        for k in ("summer", "summertime", "midsummer", "summery"):
            SETTINGS.setdefault(k, ("season", "summer"))


def on(rule=None):
    if os.environ.get("PYDRAW_LANG", "1") == "0":
        return False
    return rule is None or rule not in os.environ.get("PYDRAW_LANG_OFF", "").split(",")


# wave 19 (content lane, R14 "the prompt is a contract"): knobs read from PYDRAW_EXP like every other lane.
# Plain parse bug fixes are ON by default (ct_3d, ct_color, ct_door, ct_boat, ct_words); behaviour changes that add or
# change drawn content are behind ct_contract, default OFF. PYDRAW_EXP name=0 / name=1 overrides each.
CT_DEFAULTS = {"ct_3d": "1", "ct_color": "1", "ct_door": "1", "ct_boat": "1", "ct_words": "1", "ct_contract": "0",
               "ct_3droute": "0", "ct_restpose": "1"}


def ct(name):
    ev = dict(kv.split("=", 1) for kv in os.environ.get("PYDRAW_EXP", "").split(",") if "=" in kv)
    v = ev.get(name)
    if v is None and name != "ct_contract" and name.startswith("ct_") and name not in CT_DEFAULTS:
        v = ev.get("ct_contract", "0")   # sub-rules of the contract (ct_bed, ct_barn...) follow ct_contract
    if v is None:
        v = CT_DEFAULTS.get(name, "0")
    return v != "0"


# ---------------------------------------------------------------- pre-pass (tokens)
def pre(toks, trace):
    if not on():
        return toks
    try:
        if on("colors"):
            toks = _colors(toks, trace)
        if on("quantity"):
            toks = _quantity(toks, trace)
        if on("clause"):
            toks = _clause(toks, trace)
    except Exception as ex:   # rule: these rewrites never break an ordinary parse
        trace.append("language: pre-pass skipped (%s)" % ex)
    return toks


PHRASES = [  # (tokens, replacement): fixed phrases whose words mislead the word loop
    (("moth", "eaten"), ("tattered",)), (("sun", "is", "setting"), ("sunset",)), (("setting", "sun"), ("sunset",)),
    (("sun", "sets"), ("sunset",)), (("sun", "is", "rising"), ("sunrise",)), (("rising", "sun"), ("sunrise",)),
    (("getting", "dark"), ("dusk",)), (("growing", "dark"), ("dusk",)), (("night", "falls"), ("dusk",)),
    (("parking", "lot"), ("street",)), (("car", "park"), ("street",)),
    (("never", "stops"), ()), (("never", "stop"), ()), (("keeps", "on"), ()), (("with", "holes"), ()),
    (("full", "of", "holes"), ()), (("with", "rips"), ()),
    (("carved", "out", "of", "a", "tree", "trunk"), ("made", "of", "wood")), (("carved", "from", "a", "tree", "trunk"),
                                                                             ("made", "of", "wood")),
    (("made", "of", "driftwood"), ("made", "of", "wood")), (("made", "from", "driftwood"), ("made", "of", "wood")),
    (("carved", "out", "of", "a", "log"), ("made", "of", "wood")), (("made", "of", "logs"), ("made", "of", "wood")),
    (("city", "square"), ("city",)), (("town", "square"), ("town",)), (("village", "square"), ("village",)),
    (("market", "square"), ("market",)), (("mountain", "pass"), ("mountains",)), (("shooting", "stars"), ("meteors",)),
    (("falling", "stars"), ("meteors",)), (("ice", "skating"), ("skating",)),
    (("lights", "in", "the", "windows"), ("dusk",)), (("lights", "in", "its", "windows"), ("dusk",)),
    (("lights", "in", "every", "window"), ("dusk",)), (("lit", "windows"), ("dusk",)), (("glowing", "windows"), ("dusk",)),
    (("windows", "glowing"), ("dusk",)), (("lit", "up", "windows"), ("dusk",)),
    (("icy", "hill"), ("snowy", "hill")), (("frozen", "hill"), ("snowy", "hill")), (("icy", "slope"), ("snowy", "hill")),
    (("snowy", "slope"), ("snowy", "hill")), (("icy", "field"), ("snowy", "field")),
    (("at", "christmas"), ("in", "winter")), (("at", "christmastime"), ("in", "winter")),
    (("christmas", "eve"), ("winter", "night")), (("christmas", "village"), ("snowy", "village")),
    (("christmas", "market"), ("snowy", "market")), (("christmas", "morning"), ("winter", "morning")),
]
# rule (shift 2): "a ball of yarn" / "a coil of rope" name ONE thing whose model already has that form (strands family)
PHRASES2 = []
for _w in ("yarn", "wool", "twine", "string"):
    PHRASES2 += [(("balls", "of", _w), ("yarns",)), (("ball", "of", _w), ("yarn",)), (("skeins", "of", _w), ("yarns",)),
                 (("skein", "of", _w), ("yarn",))]
for _w in ("rope", "cord", "cable", "line"):
    PHRASES2 += [(("coil", "of", _w), (_w,)), (("coils", "of", _w), (_w + "s",)), (("length", "of", _w), (_w,))]
PHRASES2 += [(("fishing", "net"), ("net",)), (("fishing", "nets"), ("nets",)), (("tree", "hole"), ("tree", "hollow"))]
# rule (shift 2, critic L53-L57): figures of speech and compound places that misled the word loop
PHRASES3 = [(("in", "the", "world"), ()), (("in", "the", "whole", "world"), ()), (("in", "all", "the", "world"), ()),
            (("on", "earth"), ()), (("on", "the", "planet"), ()), (("in", "the", "universe"), ()),
            (("kitchen", "island"), ("kitchen", "table")), (("mushroom", "forest"), ("forest", "with", "giant", "mushrooms")),
            (("mushroom", "forests"), ("forest", "with", "giant", "mushrooms")),
            (("blanket", "fort"), ("tent", "in", "a", "bedroom")), (("pillow", "fort"), ("tent", "in", "a", "bedroom")),
            (("afraid", "of", "the", "dark"), ("scared", "at", "night")), (("scared", "of", "the", "dark"), ("scared", "at", "night")),
            (("in", "the", "dark"), ("at", "night")), (("wooden", "floors"), ()), (("wood", "floors"), ()),
            (("hardwood", "floors"), ()), (("hardwood", "floor"), ()), (("wooden", "floor"), ("floor",)), (("tiled", "floor"), ("floor",)),
            (("tiled", "floors"), ()), (("marble", "floors"), ()), (("checkered", "floor"), ("floor",))]
ROYAL = {"prince": "crown", "princess": "tiara", "king": "crown", "queen": "crown", "emperor": "crown", "empress": "crown"}
SHAPE_GIVERS = {"pumpkin", "watermelon", "melon", "mushroom", "strawberry", "pear", "acorn", "egg", "pineapple", "teapot",
                "shoe", "boot", "seashell", "shell", "barrel", "bottle"}
SHAPE_HEADS = {"carriage", "coach", "house", "cottage", "hut", "car", "boat", "bus", "castle", "lamp", "tower", "home"}
# rule: plural "stars" after these words is the night sky ("under the stars", "a sky full of stars"), not objects
STAR_SKY = {"the", "of", "with", "beneath", "twinkling", "bright", "shining", "glittering", "starlit"}
# rule: what is waited / searched for is not in the picture ("a dog waiting for its owner")
ABSENT_AFTER = {"waiting", "waits", "longing", "searching", "looking", "wishing", "hoping", "missing"}
# small hand list: legendary little people WordNet files under "imaginary being" (drawn as small people)
LITTLE_PEOPLE = {"gnome": .5, "gnomes": .5, "elf": .6, "elves": .6, "dwarf": .65, "dwarves": .65, "dwarfs": .65,
                 "leprechaun": .5, "leprechauns": .5, "hobbit": .6, "hobbits": .6, "pixie": .4, "pixies": .4,
                 "troll": 1.3, "trolls": 1.3, "ogre": 1.4, "ogres": 1.4}
# settings the parser dropped (singular "hill", "market"...): added to understanding.SETTINGS when the module is on
SETTINGS_ADD = {"hill": "field", "hilltop": "field", "hillock": "field", "knoll": "field", "plains": "field",
                "battlefield": "field", "market": "street", "marketplace": "street", "bazaar": "street", "plaza": "street",
                "boulevard": "street", "avenue": "street", "lane": "street", "harbor": "water", "port": "water",
                "seashore": "beach", "glade": "forest", "clearing": "forest", "thicket": "forest", "heath": "field",
                "moor": "field", "moors": "field", "steppe": "field", "lakefront": "water", "riverside": "water",
                "junkyard": "field", "scrapyard": "field", "dump": "field", "campsite": "forest", "campground": "forest"}


def _animal_tok(w):
    from .registry import CONCEPTS, SYNONYMS
    c = (SYNONYMS.get(w) or SYNONYMS.get(w[:-1] if w.endswith("s") else w) or (None,))[0]
    return bool(c and CONCEPTS.get(c, {}).get("animal"))


def _phrases(toks, trace):
    out, i, n = [], 0, len(toks)
    tail_ = []
    while i < n:
        if tail_ and toks[i] == "zzeos":
            for w_ in tail_:
                out += ["by", "a", w_]
            tail_ = []
        hit = next(((a, b) for a, b in (PHRASES + (PHRASES2 if on("strands2") else []) + (PHRASES3 if on("figure") else []))
                    if tuple(toks[i:i + len(a)]) == a), None)
        if hit and hit[1] == ("dusk",) and any(t in ("night", "midnight", "nighttime", "evening", "dusk", "sunset", "twilight",
                                                    "dawn", "sunrise", "moon", "moonlit", "starry") for t in toks):
            hit = (hit[0], ())   # lit windows: the time the prompt names wins
        if hit and hit[1] == () and hit[0][-1] in ("holes", "rips") and tuple(toks[i + len(hit[0]):i + len(hit[0]) + 2]) in (
                ("in", "the"), ("in", "its"), ("at", "the")) and i + len(hit[0]) + 2 < n:
            hit = (tuple(toks[i:i + len(hit[0]) + 3]), ())   # "... in the elbows" goes with the holes (condition pass: torn)
        if hit:
            out += list(hit[1])
            trace.append("language: '%s' -> %s" % (" ".join(hit[0]), " ".join(hit[1])))
            i += len(hit[0])
            continue
        if toks[i] in ROYAL and out and on("royal") and _animal_tok(out[-1]):
            # rule (critic L49): "a frog prince" is a frog (with a crown), not a human prince
            trace.append("language: '%s %s' -> a %s with a %s" % (out[-1], toks[i], out[-1], ROYAL[toks[i]]))
            if not any(t in ("crown", "tiara", "crowned") for t in toks):
                out += ["with", "a", ROYAL[toks[i]]]
            i += 1
            continue
        if toks[i] in ("building", "making", "sculpting", "carving") and out and out[-1] not in NOUN_GAP and i + 1 < n \
                and toks[i + 1] in ("a", "an", "the", "his", "her", "their", "some") and on("building"):
            out += ["next", "to"]   # rule: "a child building a sandcastle" = beside it, busy; never a building
            trace.append("language: '%s' is a verb here -> next to" % toks[i])
            i += 1
            continue
        if toks[i] in PART_OF and i + 2 < n and toks[i + 1] == "of" and toks[i + 2] in ("a", "an", "the", "this", "that", "its",
                                                                                      "his", "her", "their", "some") \
                and out and out[-1] in ("the", "a", "an") and on("partof"):
            # rule: "in the fork of a tree", "at the top of a hill", "on the edge of a cliff": the place is the tree / hill;
            # the word before "of" is a spot on it, not a second thing (the fork became a dinner fork)
            out.pop()
            trace.append("language: 'the %s of' -> a spot on the next thing" % toks[i])
            i += 2
            continue
        if toks[i] in ("flock", "herd") and not (i + 1 < n and toks[i + 1] == "of") and on("quantity"):
            # rule: a bare "flock" / "herd" ("a shepherd with his flock") names its usual animals
            if out and out[-1] in ("a", "an", "the", "his", "her", "their", "its"):
                out.pop()
            out += {"flock": ["5", "sheep"], "herd": ["4", "cows"]}[toks[i]]
            trace.append("language: bare '%s' -> %s" % (toks[i], " ".join(out[-2:])))
            i += 1
            continue
        if toks[i] == "before" and out and i + 1 < n and toks[i + 1] in ("a", "an", "the", "her", "his", "their") \
                and out[-1] not in ("just", "long", "right", "shortly", "day", "night", "moments") and on("clause"):
            out += ["in", "front", "of"]   # rule: "kneels before a queen" = in front of her
            i += 1
            continue
        if on("verb") and out and i + 1 < n and toks[i + 1] in PREP_DET and _nounish(out[-1]) \
                and toks[i] not in NOUN_GAP and not toks[i].isdigit() and not toks[i].endswith("ing") and not _mainly_verb(out[-1]) \
                and (not _stable_noun(toks[i]) or _gerund(toks[i], out[-1]) in _hand_verbs()
                     or (_animate_word(out[-1]) and verb_of(_gerund(toks[i], out[-1]) or "") is not None)):
            g = _gerund(toks[i], out[-1])
            if g:
                out.append(g)
                trace.append("language: '%s' after a noun is a verb -> %s" % (toks[i], g))
                i += 1
                continue
        if out and _stable_noun(out[-1]) and not _animate_word(out[-1]) and not _stable_noun(toks[i]) \
                and (toks[i],) and person_noun(toks[i]) and on("person"):
            # rule: "a lighthouse keeper", "a bus driver": the person, by the thing that names the job
            w_ = out.pop()
            out.append(toks[i])
            tail_.append(w_)   # "by a <thing>" goes at the end of the sentence, so the person's verbs stay the person's
            trace.append("language: '%s %s' -> %s by a %s" % (w_, toks[i], toks[i], w_))
            i += 1
            continue
        if toks[i] in ("passing", "carrying", "holding", "riding", "following", "chasing", "watching") and out \
                and out[-1] in ("a", "an", "the") and on("clause"):
            trace.append("language: 'a %s X' is an adjective here" % toks[i])   # "a passing ship" is not passed
            i += 1
            continue
        if toks[i] in ("family", "families") and out and out[-1] not in NOUN_GAP and _animate_word(out[-1]) \
                and out[-1] not in ("royal", "human", "person", "people") and on("family"):
            w_ = out.pop()
            if out and out[-1] in ("a", "an", "the"):
                out.pop()
            out += ["family", "of", w_]   # rule: "a mouse family" = a family of mice (sizes vary in layout)
            trace.append("language: '%s family' -> family of %s" % (w_, w_))
            i += 1
            continue
        if toks[i] in ("festival", "parade", "fair") and out and _nounish(out[-1]) and out[-1] not in NOUN_GAP and on("quantity"):
            w_ = out.pop()
            if out and out[-1] in ("a", "an", "the"):
                out.pop()
            out += ["8", w_]   # rule: "a lantern festival" = many lanterns
            trace.append("language: '%s %s' -> many %s" % (w_, toks[i], w_))
            i += 1
            continue
        if toks[i] in SHAPE_HEADS and out and out[-1] in SHAPE_GIVERS and on("shapecompound"):
            # rule: "a pumpkin carriage", "a mushroom house", "a watermelon boat": the second thing in the first one's shape
            w_ = out.pop()
            out += [toks[i], "shaped", "like", "a", w_]
            trace.append("language: '%s %s' -> %s shaped like a %s" % (w_, toks[i], toks[i], w_))
            i += 1
            continue
        if toks[i] == "stars" and out and out[-1] in STAR_SKY and on("stars"):
            out.append("starry")
            trace.append("language: '%s stars' -> night sky (starry)" % out[-2])
            i += 1
            continue
        if toks[i] == "for" and out and out[-1] in ABSENT_AFTER and on("absent"):
            j = i + 1
            while j < n and toks[j] in ("a", "an", "the", "its", "his", "her", "their", "my", "our", "your", "some"):
                j += 1
            if j < n and toks[j] != "zzeos":
                trace.append("language: '%s for ... %s' -> %s is not in the picture" % (out[-1], toks[j], toks[j]))
                i = j + 1
                continue
        # "a house on chicken legs" / "a tower standing on four spider legs" = legs grafted on (imagine reads "with Y legs")
        if toks[i] == "on" and i > 0 and out and out[-1] not in ("a", "an", "the"):
            j = i + 1
            while j < n and (toks[j] in SMALL or toks[j].isdigit() or toks[j] in ("giant", "huge", "long", "thin", "tall",
                                                                                 "big", "spindly", "skinny", "little", "tiny")):
                j += 1
            if j + 1 < n and toks[j + 1] in ("legs", "feet", "stilts") and toks[j] not in ("its", "his", "her", "their", "hind",
                                                                                         "two", "four", "all", "my"):
                while out and out[-1] in ("standing", "stands", "perched", "raised", "built", "set", "mounted", "resting", "balanced",
                                          "walking", "walks", "sitting", "sits", "is", "that"):
                    out.pop()   # rule: "standing on legs" -> the legs say it; the graft rule wants the noun right before "with"
                out += ["with"] + toks[i + 1:j + 2]
                trace.append("language: 'on %s' -> grafted legs" % " ".join(toks[i + 1:j + 2]))
                i = j + 2
                continue
        out.append(toks[i])
        i += 1
    for w_ in tail_:
        out += ["by", "a", w_]
    return out


PART_OF = {"fork", "top", "edge", "side", "foot", "base", "corner", "middle", "center", "centre", "end", "tip", "bottom",
           "crown", "rim", "brink", "shore", "bank", "banks", "surface", "peak", "summit",
           "heart", "depths", "outskirts", "entrance", "doorway",
           "branches", "branch", "boughs", "bough", "limbs", "canopy"}   # (shift 3: "stuck in the branches of a willow")
PREP_DET = {"on", "in", "at", "over", "under", "above", "a", "an", "the", "into", "onto", "across", "around", "beside",
            "behind", "near", "along", "through", "from", "toward", "towards"}


def _not_verbs(scene, toks, pos, trace):
    """rule: "a fox that never sleeps" / "a dog not sitting": a negated verb's pose is taken back"""
    from .actions import VERBS
    for i, t in enumerate(toks):
        if i == 0 or toks[i - 1] not in ("never", "not", "doesnt", "dont", "isnt", "nt", "cannot", "no", "longer") or t not in VERBS:
            continue
        pose = VERBS[t][0]
        prv = [k for k, p in enumerate(pos) if p is not None and p < i and i - p <= 5]
        if pose and prv and scene["entities"][prv[-1]].get("pose") == pose:
            scene["entities"][prv[-1]]["pose"] = None
            trace.append("language: '%s %s' -> %s is not %s" % (toks[i - 1], t, scene["entities"][prv[-1]]["concept"], pose))


def _animate_word(w):
    from .understanding import index
    from .registry import CONCEPTS
    h = index().get((w,))
    if h and (h[0] in ("person", "robot", "snowman", "alien", "astronaut", "teddy bear") or CONCEPTS.get(h[0], {}).get("animal")):
        return True
    if person_noun(w):
        return True
    try:   # "mouse" indexes the computer mouse; WordNet's main sense is the animal
        from nltk.corpus import wordnet as wn
        lem = wn.morphy(w, "n")
        syn = wn.synsets(lem, "n")[:1] if lem else []
        return bool(syn) and "animal.n.01" in {x.name() for x in syn[0].closure(lambda y: y.hypernyms())}
    except Exception:
        return False


def _hand_verbs():
    from .actions import VERBS
    return VERBS


def _stable_noun(w):
    """a hand-made concept word (not one open vocabulary registered on the fly): 'candles', 'ducks', 'mother'"""
    from .understanding import index
    from .registry import CONCEPTS
    h = index().get((w,))
    return bool(h) and not CONCEPTS.get(h[0], {}).get("open_vocab")


def _nounish(w):
    from .understanding import index, COLORS, SIZES, NUMBERS
    if w.isdigit() or w in NUMBERS or w in MANY or w in GAP_BREAK or w in PREP_DET or w in ("and", "or", "zzeos"):
        return False
    if (w,) in index():
        return True
    if w in NOUN_GAP or w in COLORS or w in SIZES or w in AUX or w in REL_PRON or w.endswith("ing") or w.endswith("ly"):
        return False
    try:
        from nltk.corpus import wordnet as wn
        lem = wn.morphy(w, "n")
        return bool(lem) and len(wn.synsets(lem, "n")) >= len(wn.synsets(w, "a")) + len(wn.synsets(w, "v"))
    except Exception:
        return False


def _gerund(w, prev):
    """'perch' (after a plural) / 'guards' (after a singular) -> 'perching' / 'guarding' when WordNet knows the verb"""
    try:
        from nltk.corpus import wordnet as wn
    except Exception:
        return None
    if w.endswith("s") and not prev.endswith("s"):
        base = wn.morphy(w, "v")
        if not base or base == w:
            return None
    elif prev.endswith("s") and not w.endswith("s") and not prev.endswith("ss"):
        base = w if wn.synsets(w, "v") else None
    else:
        return None
    if not base or not wn.synsets(base, "v") or len(wn.synsets(base, "v")) * 4 < len(wn.synsets(base, "n")):
        return None
    if base.endswith("ie"):
        return base[:-2] + "ying"
    if base.endswith("e") and not base.endswith("ee"):
        return base[:-1] + "ing"
    if len(base) <= 4 and base[-1] in "bdgmnpt" and base[-2] in "aeiou" and base[-3] not in "aeiou":
        return base + base[-1] + "ing"
    return base + "ing"


def _quantity(toks, trace):
    toks = _phrases(toks, trace)
    out, i, n = [], 0, len(toks)
    while i < n:
        t = toks[i]
        nx = toks[i + 1] if i + 1 < n else ""
        # "half a dozen" / "half dozen"
        if t == "half" and nx in ("a", "dozen") and "dozen" in toks[i + 1:i + 3]:
            j = i + 1 + toks[i + 1:i + 3].index("dozen") + 1
            out.append("6")
            trace.append("language: 'half a dozen' -> 6")
            i = j + (1 if j < n and toks[j] == "of" else 0)
            continue
        # "a dozen" / "one dozen" / "a dozen of" ("dozens of" is many, below)
        if t == "dozen":
            if out and out[-1] in ("a", "one"):
                out.pop()
            k = 12
            if out and out[-1] in SMALL:   # "two dozen" -> as many as we draw
                out.pop()
                k = 12
            out.append(str(k))
            trace.append("language: 'dozen' -> 12")
            i += 1 + (1 if nx == "of" else 0)
            continue
        # "a trio of" / "a quartet of" / "a score of"
        if t in GROUP_N and nx == "of":
            if out and out[-1] in ("a", "an", "the"):
                out.pop()
            out.append(str(GROUP_N[t]))
            trace.append("language: '%s of' -> %d" % (t, GROUP_N[t]))
            i += 2
            continue
        # "countless stars", "dozens of lanterns", "a multitude of birds", "plenty of apples"
        if t in MANY and (t not in ("scores", "tons", "loads", "masses", "heaps", "plenty", "multitude", "dozens", "hundreds",
                                    "thousands", "millions", "myriads") or nx == "of"):
            if out and out[-1] in ("a", "an", "the"):
                out.pop()
            out.append(str(MANY[t]))
            trace.append("language: '%s' -> %d" % (t, MANY[t]))
            i += 1 + (1 if nx == "of" else 0)
            continue
        # eleven .. twenty / fifty before a noun
        if t in NUM_WORDS and t != "hundred":
            out.append(str(min(NUM_WORDS[t], 20)))
            trace.append("language: '%s' -> %s" % (t, out[-1]))
            i += 1
            continue
        # "two or three", "one or two", "three to four": the larger
        if t in SMALL and nx in ("or", "to") and i + 2 < n and toks[i + 2] in SMALL:
            k = max(SMALL[t], SMALL[toks[i + 2]])
            out.append(str(k))
            trace.append("language: '%s %s %s' -> %d" % (t, nx, toks[i + 2], k))
            i += 3
            continue
        out.append(t)
        i += 1
    return out


AUX = {"is", "are", "was", "were", "be", "being", "been", "has", "have", "had", "seems", "seem", "looks", "look"}
REL_PRON = {"that", "who", "which"}


def _clause(toks, trace):
    out, i, n = [], 0, len(toks)
    while i < n:
        t = toks[i]
        # "X whose Y is Z" -> "X with a Y Z"
        if t == "whose" and i + 1 < n:
            j = i + 1
            noun = []
            while j < n and toks[j] not in AUX and toks[j] != "zzeos" and len(noun) < 3:
                noun.append(toks[j])
                j += 1
            if j < n and toks[j] in AUX and noun:
                out += ["with", "a"] + noun
                j += 1
                while j < n and toks[j] in AUX:
                    j += 1
                trace.append("language: 'whose %s' -> with a %s" % (" ".join(noun), " ".join(noun)))
                i = j
                continue
        # "that is waiting" / "who are reading" / "which has been abandoned" / "that has lost": drop the pronoun + aux
        if t in REL_PRON and i > 0 and i + 1 < n and toks[i + 1] in AUX:
            j = i + 1
            while j < n and toks[j] in AUX:
                j += 1
            if j < n and toks[j] not in ("a", "an", "the", "like", "as") and toks[j] != "zzeos":   # ("that looks like" = hybrid)
                trace.append("language: clause '%s %s' flattened" % (t, " ".join(toks[i + 1:j])))
                i = j
                continue
        out.append(t)
        i += 1
    return out


# ---------------------------------------------------------------- nouns WordNet knows as places / people
ROOMISH = {"nook", "alcove", "cranny", "parlor", "parlour", "study", "den", "pantry", "chamber", "chambers"}
_PLACE_CACHE = {}


def place_of(w):
    """'room' / 'street' for nouns that name a space you are IN (hallway, attic, ballroom, courtyard, plaza), else None"""
    if w in _PLACE_CACHE:
        return _PLACE_CACHE[w]
    res = None
    if w in ROOMISH:
        res = "room"
    else:
        try:
            from nltk.corpus import wordnet as wn
            lem = wn.morphy(w, "n")
            syn = wn.synsets(lem, "n")[:1] if lem else []
            for sy in syn:
                clos = {h.name() for h in sy.closure(lambda x: x.hypernyms())}
                if clos & {"room.n.01", "floor.n.02", "passageway.n.01"}:
                    res = "room"
                elif clos & {"public_square.n.01"} or (sy.name() != "room.n.01" and "area.n.05" in clos):
                    res = "street"
        except Exception:
            pass
    _PLACE_CACHE[w] = res
    return res


def places(toks, trace, SETTINGS, stable):
    """token pass inside parse (after the phrase pass): place nouns become setting words"""
    if not on("place"):
        return toks
    out = []
    for i, t in enumerate(toks):
        if len(t) > 3 and t not in SETTINGS and not stable(t) and not stable(t.rstrip("s")):
            p = place_of(t)
            if p:
                rep = {"room": "indoors", "street": "town"}[p]
                trace.append("language: '%s' is a place -> setting %s" % (t, p))
                out.append(rep)
                continue
        out.append(t)
    return out


_PERSON_CACHE = {}


def person_noun(w, acting=False):
    """('person', None, plural) for a noun whose main WordNet sense is a person (gardener, violinist, blacksmith),
    or a legendary little person (gnome, elf). acting: a human activity verb follows ("campers telling stories"), so a
    first-sense person wins even when another sense is a thing (camper van, hanger)."""
    if not on("person") or " " in w:
        return None
    if acting and _PERSON_CACHE.get(("act", w)) is not None:
        return _PERSON_CACHE[("act", w)]
    if acting:
        try:
            from nltk.corpus import wordnet as wn
            lem = wn.morphy(w, "n")
            syn = wn.synsets(lem, "n")[:1] if lem else []
            if syn and "person.n.01" in {h.name() for h in syn[0].closure(lambda x: x.hypernyms())}:
                _PERSON_CACHE[("act", w)] = ("person", None, lem != w)
                return _PERSON_CACHE[("act", w)]
        except Exception:
            pass
    if w in _PERSON_CACHE:
        return _PERSON_CACHE[w]
    res = None
    if w in LITTLE_PEOPLE:
        res = ("person", None, w.endswith("s") or w in ("elves", "dwarves"))
    else:
        try:
            from nltk.corpus import wordnet as wn
            from .understanding import SIZES, COLORS, NUMBERS, STOP
            lem = wn.morphy(w, "n")
            if lem and w not in SIZES and w not in COLORS and w not in NUMBERS and w not in STOP and len(w) > 3:
                syn = wn.synsets(lem, "n")
                vl = wn.morphy(w, "v")
                other = len(wn.synsets(vl, "v") if vl else []) + len(wn.synsets(w, "a"))
                if syn and other <= len(syn) and "person.n.01" in {h.name() for h in syn[0].closure(lambda x: x.hypernyms())} \
                        and not any("artifact.n.01" in {h.name() for h in s2.closure(lambda x: x.hypernyms())} for s2 in syn[1:3]):
                    res = ("person", None, lem != w)   # ("hanger": a worker who hangs, but mostly a coat hanger)
        except Exception:
            pass
    _PERSON_CACHE[w] = res
    return res


# ---------------------------------------------------------------- conditions (adjectives of state / wear / form)
COND = {}


def _c(words, cls):
    for w in words.split():
        COND[w] = cls


_c("tattered frayed ragged torn ripped shredded threadbare tatty", "torn")
_c("rusty rusted corroded oxidized oxidised", "rusty")
_c("weathered faded worn aged dilapidated decrepit ramshackle crumbling derelict rundown shabby peeling neglected "
   "abandoned forgotten timeworn", "weathered")
_c("broken shattered smashed damaged battered dented chipped busted wrecked bruised", "broken")
_c("mossy overgrown lichen ivied vined", "mossy")
_c("moldy mouldy rotten rotting decaying spoiled", "moldy")
_c("shiny gleaming glossy polished glistening lustrous sparkling glittering shimmering burnished spotless pristine "
   "gleamy shining", "shiny")
_c("glowing luminous radiant incandescent illuminated phosphorescent bioluminescent fluorescent glowy aglow", "glowing")
_c("withered wilted wilting shriveled shrivelled drooping parched dried", "withered")
_c("dusty dirty grimy muddy filthy sooty stained", "dirty")
_c("burnt burned charred scorched singed", "burnt")
_c("frosty frosted icy", "frosty")
_c("wet soaked drenched soggy dripping", "wet")
_c("gnarled gnarly twisted crooked lopsided warped knotted contorted wonky misshapen", "twisted")
_c("chubby plump fat burly stout portly rotund stocky beefy pudgy podgy hefty bulky", "stout")
_c("gaunt skinny lanky scrawny emaciated bony wiry spindly lean", "thin")
_c("scruffy shaggy unkempt bedraggled disheveled dishevelled mangy matted", "scruffy")
_c("leafless bare dead", "bare")   # trees: the bare branch skeleton (pydraw/concepts/core.py draw_tree)
COND["moth"] = "torn"   # "moth eaten" ("-" is split by the tokenizer)
# words that are conditions only right before a noun (never predicative "it is ..."): too common otherwise
ATTRIB_ONLY = {"bare", "dead", "worn", "lean", "dried", "stained", "aged", "forgotten", "abandoned", "neglected", "wet"}
# condition classes a renderer can show; anything else is recorded but drawn as nothing
CLASSES = {"torn", "rusty", "weathered", "broken", "mossy", "moldy", "shiny", "glowing", "withered", "dirty", "burnt",
           "frosty", "wet", "twisted", "stout", "thin", "scruffy", "bare"}
_WN_CACHE = {}


def cond_of(w):
    """condition class of an adjective: hand lexicon first, then its WordNet relatives (synonyms and similar-to of its two
    main adjective senses) that are in the hand lexicon."""
    if w in COND:
        return COND[w], "hand"
    if w in _WN_CACHE:
        return _WN_CACHE[w]
    res = None, None
    try:
        from nltk.corpus import wordnet as wn
        syn = wn.synsets(w, "a")[:2] + wn.synsets(w, "s")[:2]
        # rule: only words that are mainly adjectives ("ancient", not "ram") and not mainly nouns
        if syn and len(wn.synsets(w, "n")) <= len(syn):
            votes = {}
            for s in syn:
                rel = [s] + s.similar_tos()
                for r in rel:
                    for l in r.lemmas():
                        c = COND.get(l.name().lower())
                        if c and l.name().lower() != w:
                            votes[c] = votes.get(c, 0) + (2 if r is s else 1)
            if votes:
                res = max(votes.items(), key=lambda kv: kv[1])[0], "wordnet"
    except Exception:
        pass
    _WN_CACHE[w] = res
    return res


# ---------------------------------------------------------------- post-pass (scene)
def _toks(text):
    text = re.sub(r'"[^"]*"', " ", text).lower().replace("-", " ").replace("'s", "")
    text = re.sub(r"[.!?;]+(\s|$)", " zzeos ", text)
    return re.findall(r"[a-z]+|\d+", text)


def post(scene, trace):
    if on() and on("frame") and re.search(r"\bpostcards?\b", scene.get("text", "").lower()):
        scene["frame"] = "postcard"   # rule (shift 2, critic L38): "a postcard of X" = X printed on a postcard
        trace.append("language: postcard -> the picture is printed on a postcard")
    if not on() or not scene.get("entities"):
        return scene
    try:
        toks = _toks(scene.get("text", ""))
        from .actions import _locate
        pos = _locate(toks, scene["entities"])
        if on("condition"):
            _conditions(scene, toks, pos, trace)
        if on("verb"):
            _verbs(scene, toks, pos, trace)
            _not_verbs(scene, toks, pos, trace)
        if on("negation"):
            _neg_parts(scene, toks, pos, trace)
        if on("young"):
            _young(scene, toks, pos, trace)
        if on("old"):
            _old(scene, toks, pos, trace)
        if on("bridgekind"):
            _bridges(scene, toks, pos, trace)
        if on("sharing"):
            _sharing(scene, toks, pos, trace)
        if on("tether"):
            _tethers(scene, toks, pos, trace)
        if on("picnic"):
            _picnic(scene, toks, trace)
        if on("iceground"):
            _ice_ground(scene, toks, pos, trace)
        if on("hollow"):
            _hollow(scene, toks, trace)
        if on("ruralroad"):
            _rural_road(scene, toks, trace)
        if on("balance"):
            _balance(scene, toks, pos, trace)

        if on("pier") and not scene.get("place") and any(
                e["concept"] == "marina" and (e.get("word") or "").split()[-1:] in (["pier"], ["piers"], ["dock"], ["docks"],
                                                                                  ["jetty"], ["wharf"], ["boardwalk"])
                for e in scene["entities"]):
            scene["place"] = "water"   # rule: a pier stands in water (it drew a pier on a city road)
            trace.append("language: pier / dock -> place water")
    except Exception as ex:
        trace.append("language: post-pass skipped (%s)" % ex)
    return scene


OLD = {"old", "ancient", "aged", "elderly", "aging", "ageing", "venerable", "age"}


ROPE_BRIDGE = {"rope", "suspension", "hanging", "swinging", "swaying", "wobbly", "rickety", "vine", "jungle"}


def _bridges(scene, toks, pos, trace):
    """rule (shift 2): "a rope / suspension / rickety bridge" is strung planks between posts (was a stone arch bridge
    that looked like a ruin when frayed); "a wooden / plank / timber bridge" is a low timber deck with a rail"""
    for k, e in enumerate(scene["entities"]):
        if e["concept"] != "bridge" or pos[k] is None:
            continue
        before = toks[max(0, pos[k] - 3):pos[k]]
        kind = "rope" if ROPE_BRIDGE & set(before) else "plank" if ({"wooden", "wood", "plank", "timber", "log"} & set(before)
                                                                     or e.get("material") == "wood") else None
        if kind:
            e.setdefault("attrs", {})
            if e["attrs"] is None:
                e["attrs"] = {}
            e["attrs"]["bridge_kind"] = kind
            e["info_override"] = dict(e.get("info_override") or {}, on_top=.4 if kind == "rope" else .36)   # walk on the deck
            trace.append("language: %s bridge -> strung %s bridge" % (" ".join(before), kind))


SHARE_SEATS = {"bench", "couch", "bed", "sofa", "blanket", "picnic blanket", "rug", "log", "hammock", "swing", "chair", "armchair",
               "boat", "sled", "seat", "cushion", "pillow"}


TIE_VERBS = {"tied": "rope", "tethered": "rope", "moored": "rope", "roped": "rope", "lashed": "rope", "hitched": "rope",
             "leashed": "leash", "chained": "chain", "anchored": "rope", "fastened": "rope", "ties": "rope", "tie": "rope"}
CONNECTORS = {"rope": "rope", "ropes": "rope", "cord": "rope", "line": "rope", "string": "string", "twine": "string",
              "hawser": "rope", "leash": "leash", "lead": "leash", "chain": "chain", "chains": "chain", "cable": "rope",
              "tether": "rope", "lasso": "rope"}


def _tethers(scene, toks, pos, trace):
    """rule (shift 3: "a boat tied to a dock with a rope" drew a rope coil floating in front of a hidden boat): A tied /
    moored / chained to B (with a rope / on a leash) = A stands next to B and a slack line runs from A (a boat's bow, an
    animal's collar) to B; the rope / leash / chain is that line, not a coil of its own. Balloons / kites tied to things
    stay with pydraw/attach.py (they float above it)."""
    vi = [k for k, t in enumerate(toks) if t in TIE_VERBS and k + 1 < len(toks) and toks[k + 1] in ("to", "onto", "up")]
    if not vi:
        return
    from .registry import CONCEPTS
    ents = scene["entities"]
    i = vi[0]

    def conn(k):
        return CONNECTORS.get((ents[k].get("word") or "").split()[-1] if ents[k].get("word") else "") or \
            CONNECTORS.get(ents[k]["concept"])
    subs = [k for k, p in enumerate(pos) if p is not None and p < i and not conn(k) and ents[k].get("worn_on") is None]
    objs = [k for k, p in enumerate(pos) if p is not None and p > i and not conn(k) and ents[k].get("worn_on") is None]
    if not subs or not objs:
        return
    a, b = subs[-1], min(objs, key=lambda k: pos[k])
    if ents[a]["concept"] in ("balloon", "kite"):
        return
    kind = TIE_VERBS[toks[i]]
    cs = [k for k in range(len(ents)) if conn(k)]
    for k in cs:
        kind = conn(k)
    from .physics import _drop
    for k in sorted(cs, reverse=True):
        _drop(scene, k)
        a -= a > k
        b -= b > k
        trace.append("language: the %s is the line that ties them, not a thing of its own" % kind)
    # a tethered thing faces what it is tied to (the line leaves from an animal's collar / a boat's bow); "toward"
    # also keeps a boat beside the pier (a plain next_to put the pier IN the boat: boats hold things)
    fly = CONCEPTS.get(ents[a]["concept"], {}).get("flying") and not CONCEPTS.get(ents[a]["concept"], {}).get("animal")
    rel = "next_to" if ents[a]["concept"] == "person" or fly else "toward"
    scene["relations"] = [r for r in scene["relations"] if {r[0], r[2]} != {a, b}] + [(a, rel, b)]
    at = ents[a].setdefault("attrs", None) or {}
    ents[a]["attrs"] = at
    at["tether"] = {"to": b, "kind": kind}
    scene["unknown"] = [u for u in scene.get("unknown", []) if u not in TIE_VERBS]
    trace.append("language: %s %s to the %s (a %s runs between them)" % (ents[a]["concept"], toks[i], ents[b]["concept"], kind))


CLOTHS = {"blanket", "blankets", "cloth", "tablecloth", "rug", "mat", "quilt", "towel", "sheet", "throw"}
INDOORS = {"room", "kitchen", "bedroom", "house", "indoors", "inside", "living", "hall", "office", "classroom", "attic"}


RURAL = {"dirt", "gravel", "country", "farm", "muddy", "dusty", "sandy", "rural", "unpaved", "winding"}
ROADS = {"road", "roads", "lane", "lanes", "track", "tracks", "path", "trail"}


def _rural_road(scene, toks, trace):
    """rule (shift 3: "a lonely mailbox at the end of a dirt road" stood in a city): a dirt / gravel / country road or
    lane is the countryside with a path running through it, not a city street"""
    hit = [k for k in range(len(toks) - 1) if toks[k] in RURAL and toks[k + 1] in ROADS]
    if not hit or scene.get("place") not in (None, "street"):
        return
    if any(t in ("city", "town", "downtown", "urban", "street", "streets", "sidewalk") for t in toks):
        return
    scene["place"] = "field"
    if "path" not in scene.setdefault("features", []):
        scene["features"].append("path")
    scene["unknown"] = [u for u in scene.get("unknown", []) if u not in RURAL]
    trace.append("language: '%s %s' -> countryside with a path" % (toks[hit[0]], toks[hit[0] + 1]))


BODY_TOPS = {"shell", "back", "head", "hump", "shoulders", "shoulder", "nose", "horn", "horns", "antlers", "belly", "tail",
             "arms", "arm"}


def _on_its_part(scene, toks, pos, trace):
    """rule (shift 3: "a tortoise carrying a tiny village on its shell" drew a seashell under the tortoise and the
    houses beside it): "... X on its shell / back / head" = X rides on the animal named before; the body part is not a
    thing of its own. Things bigger than the carrier shrink to a toy-like size on it (a village on a tortoise)."""
    from .registry import CONCEPTS
    from .physics import _drop
    ents = scene["entities"]
    for k, t in enumerate(toks[:-2]):
        if t not in ("on", "upon", "atop") or toks[k + 1] not in ("its", "his", "her", "their") or toks[k + 2] not in BODY_TOPS:
            continue
        part = [j for j, p in enumerate(pos) if p == k + 2]
        car = [j for j, p in enumerate(pos) if p is not None and p < k and (CONCEPTS.get(ents[j]["concept"], {}).get("animal")
                                                                             or ents[j]["concept"] in ("person", "robot", "scarecrow", "snowman", "statue", "teddy bear"))]
        if not car:
            return
        a = car[0]
        load = [j for j, p in enumerate(pos) if (p is None or pos[a] < p < k) and j != a and j not in part]
        if not load:
            return
        if part:
            _drop(scene, part[0])
            pos = pos[:part[0]] + pos[part[0] + 1:]
            a -= a > part[0]
            load = [j - (j > part[0]) for j in load]
        ha = CONCEPTS[ents[a]["concept"]]["height"] * ents[a].get("size", 1.0)
        for j in load:
            scene["relations"] = [r for r in scene["relations"] if {r[0], r[2]} != {a, j}] + [(j, "on", a)]
            hj = CONCEPTS[ents[j]["concept"]]["height"] * ents[j].get("size", 1.0)
            if hj > ha * .5:
                ents[j]["size"] = ents[j].get("size", 1.0) * ha * .4 / hj
                at = ents[j].get("attrs") or {}
                at["fixed_scale"] = True
                ents[j]["attrs"] = at
            trace.append("language: the %s rides on the %s's %s" % (ents[j]["concept"], ents[a]["concept"], toks[k + 2]))
        return


def _balance(scene, toks, pos, trace):
    """rule (shift 3: "an elephant balancing on a beach ball" held the ball): balancing / standing / perched ON a thing
    = on top of it (balancing a thing on its nose stays held)"""
    for k, t in enumerate(toks[:-1]):
        if t not in ("balancing", "balances", "balanced", "teetering", "wobbling") or toks[k + 1] not in ("on", "upon", "atop"):
            continue
        subs = [j for j, p in enumerate(pos) if p is not None and p < k]
        objs = [j for j, p in enumerate(pos) if p is not None and p > k + 1]
        if not subs or not objs:
            return
        a, b = subs[-1], min(objs, key=lambda j: pos[j])
        scene["relations"] = [r for r in scene["relations"] if {r[0], r[2]} != {a, b}] + [(a, "on", b)]
        scene["unknown"] = [u for u in scene.get("unknown", []) if u != t]
        trace.append("language: %s %s on the %s -> on top of it" % (scene["entities"][a]["concept"], t, scene["entities"][b]["concept"]))
        return


def _hollow(scene, toks, trace):
    """rule (shift 3: "an owl in a tree hole" sat on a branch beside the tree): a hollow / tree hole / knothole = the
    animal looks out of a hole in the trunk (pydraw/attach.py _intree draws it)"""
    text = " ".join(toks)
    if not re.search(r"\b(hollow|hollows|knothole|knot hole|tree hole|hole in (the|a|an|its) (tree|trunk|oak))\b", text):
        return
    from .registry import CONCEPTS
    ents = scene["entities"]
    trees = [k for k, e in enumerate(ents) if e["concept"] == "tree"]
    ani = [k for k, e in enumerate(ents) if CONCEPTS.get(e["concept"], {}).get("animal") and e.get("count", 1) == 1]
    if not trees or not ani:
        return
    a, t = ani[0], trees[0]
    ents[a].setdefault("attrs", {})
    if ents[a]["attrs"] is None:
        ents[a]["attrs"] = {}
    ents[a]["attrs"]["hollow"] = True
    if not any({r[0], r[2]} == {a, t} for r in scene["relations"]):
        scene["relations"].append((a, "in_a", t))
    scene["unknown"] = [u for u in scene.get("unknown", []) if u not in ("hollow", "hollows", "knothole", "peeking", "peeks", "peering")]
    trace.append("language: the %s looks out of a hollow in the tree" % ents[a]["concept"])


def _ice_ground(scene, toks, pos, trace):
    """rule (shift 3: "a penguin sliding on the ice" stood on a floating icicle): "on / across / over the ice" is the
    ground, not an object - an ice field (arctic) when no place is named, else the named place stays"""
    from .physics import _drop
    for k in range(len(scene["entities"]) - 1, -1, -1):
        e = scene["entities"][k]
        if e.get("word") != "ice" or pos[k] is None or pos[k] < 2:
            continue
        p0 = pos[k]
        prev = toks[p0 - 1] if toks[p0 - 1] not in ("the", "thin", "frozen", "slippery", "cracked", "sea", "pack") else toks[p0 - 2]
        if prev not in ("on", "across", "over", "onto", "upon", "along"):
            continue
        _drop(scene, k)
        pos = pos[:k] + pos[k + 1:]
        if not scene.get("place"):
            scene["place"] = "arctic"
        elif not scene.get("season"):
            scene["season"] = "winter"   # (skating on the ice in the park: a winter park)
        trace.append("language: 'on the ice' is the ground -> %s" % scene["place"])


def _picnic(scene, toks, trace):
    """rule (shift 3: "a family having a picnic on a picnic blanket" drew folded towels and a table in a living room):
    a picnic is outdoors (a meadow unless a place is named) and its blanket / cloth is a gingham spread on the grass"""
    if not any(t in ("picnic", "picnics", "picnicking", "picnicked") for t in toks):
        return
    from .registry import CONCEPTS
    for e in scene["entities"]:
        w = (e.get("word") or "").split()
        if w and w[-1] in CLOTHS and "picnic blanket" in CONCEPTS and e.get("worn_on") is None:
            e["concept"], e["word"] = "picnic blanket", "picnic " + w[-1]
            if not e.get("color"):
                e["color"], e["color_explicit"] = (196, 44, 48), False
            trace.append("language: picnic %s -> a gingham spread on the ground" % w[-1])
    if not scene.get("place") and not scene.get("room") and not any(t in INDOORS for t in toks):
        scene["place"] = "field"   # (a meadow: the pixel park backdrop is a city skyline)
        trace.append("language: a picnic is outdoors -> meadow")


def _sharing(scene, toks, pos, trace):
    """rule (shift 2: "a cat and a dog sharing a bowl of milk" had the cat HOLD the bowl): sharing a thing = all the
    sharers gather round it (the thing between them); sharing a seat / bed / blanket = they are all on it"""
    if not any(t in ("sharing", "share", "shares", "shared") for t in toks):
        return
    from .registry import CONCEPTS
    i = next(k for k, t in enumerate(toks) if t in ("sharing", "share", "shares", "shared"))
    ents = scene["entities"]
    subs = [k for k, p in enumerate(pos) if p is not None and p < i and (CONCEPTS.get(ents[k]["concept"], {}).get("animal")
                                                                         or ents[k]["concept"] in ("person", "robot", "teddy bear"))]
    objs = [k for k, p in enumerate(pos) if p is not None and p > i]
    if not subs or not objs:
        return
    o = min(objs, key=lambda k: pos[k])
    seat = ents[o]["concept"] in SHARE_SEATS or (ents[o].get("word") or "") in SHARE_SEATS
    rel = "on" if seat else "next_to"
    rels = [r for r in scene["relations"] if not (r[0] in subs and r[2] == o)]
    for k in subs:
        rels.append((k, rel, o))
    scene["relations"][:] = rels
    trace.append("language: sharing -> %s %s the %s" % ("+".join(ents[k]["concept"] for k in subs), rel, ents[o]["concept"]))


def _old(scene, toks, pos, trace):
    """rule: "old" was a stop word. An old person is drawn old (grey hair, stoop, cane: people.py reads attrs age); an old
    tree is gnarled; an old made thing is weathered. Animals keep their look."""
    from .registry import CONCEPTS
    ents = scene["entities"]
    for i, t in enumerate(toks):
        if t not in OLD:
            continue
        nxt = [k for k, p in enumerate(pos) if p is not None and i < p <= i + 3
               and all(x not in GAP_BREAK for x in toks[i + 1:p])]
        if not nxt:
            continue
        e = ents[nxt[0]]
        at = e.get("attrs")
        if at is None:
            at = e["attrs"] = {}
        c = e["concept"]
        if c == "person":
            if not str(e.get("word", "")).startswith(("old", "elderly")):
                at["age"] = "old"
                trace.append("language: '%s' -> %s is old" % (t, e.get("word")))
        elif CONCEPTS.get(c, {}).get("animal"):
            continue
        elif c in ("tree", "pine", "palm tree", "tree stump"):
            if "twisted" not in at.setdefault("cond", []):
                at["cond"].append("twisted")
                trace.append("language: '%s %s' -> gnarled" % (t, c))
        elif t != "age" and not e.get("material") and not e.get("color"):
            if "weathered" not in at.setdefault("cond", []):
                at["cond"].append("weathered")
                trace.append("language: '%s %s' -> weathered" % (t, c))


# rule: adjectives stack ("a gnarled olive tree"): any word may sit between the adjective and its noun except these
GAP_BREAK = {"in", "on", "at", "by", "with", "of", "under", "over", "near", "next", "to", "from", "that", "which", "who",
             "is", "are", "was", "were", "while", "zzeos", "beside", "behind", "above", "below", "into", "for", "as", "like",
             "or", "but", "than", "its", "his", "her", "their"}
NOUN_GAP = {"a", "an", "the", "and", "very", "slightly", "quite", "rather", "somewhat", "old", "little", "small", "big", "large",
            "tiny", "huge", "giant", "tall", "half", "badly", "partly", "covered", "deeply", "really", "so", "too"}


SKIN_MARKS = {"cookie", "gingerbread", "cheese", "cake", "frosting", "ice cream", "candy", "watermelon", "bread"}


def _strandy(word):
    """rope, cord, string, clothesline, thread, nets: WordNet says a line or a mesh"""
    try:
        from nltk.corpus import wordnet as wn
        lem = wn.morphy(word.replace(" ", "_"), "n")
        for s in (wn.synsets(lem, "n")[:3] if lem else []):
            if {"line.n.18", "net.n.02", "net.n.06"} & ({h.name() for h in s.closure(lambda x: x.hypernyms())} | {s.name()}):
                return True
    except Exception:
        pass
    return False


def drop_blob_strands(scene, trace):
    """rule (critic L26): a rope / net / clothesline that open vocabulary can only build as a generic 'blob' rendered as a
    fridge-sized box; a missing rope reads better than a box. Other blob nouns stay."""
    if not on("strands"):
        return
    from .registry import CONCEPTS
    from .actions import _remove
    for k in range(len(scene.get("entities", [])) - 1, -1, -1):
        e = scene["entities"][k]
        ov = CONCEPTS.get(e["concept"], {}).get("open_vocab") or {}
        if ov.get("family") == "blob" and _strandy(e.get("word") or e["concept"]):
            trace.append("language: '%s' is a line / mesh with no drawable model -> not drawn (was a box)" % e.get("word"))
            _remove(scene, k)


FRUIT_RGB = {"plum": (110, 40, 110), "lemon": (245, 220, 60), "pear": (190, 200, 70), "peach": (250, 160, 110),
             "orange": (245, 140, 30), "apple": (215, 35, 35), "cherry": (200, 20, 40), "fig": (110, 60, 90),
             "apricot": (245, 160, 70), "lime": (130, 200, 60), "mango": (245, 180, 50), "pomegranate": (190, 30, 50),
             "olive": (90, 100, 50), "date": (130, 70, 30), "avocado": (80, 110, 40), "walnut": (150, 110, 70),
             "chestnut": (120, 70, 40), "coconut": (120, 80, 50), "persimmon": (240, 120, 40), "quince": (230, 210, 80)}


def fruit_trees(scene, trace):
    """rule (critic: "a plum tree" drew one plum on the grass): '<fruit> tree' is a tree carrying that fruit"""
    if not on("fruittree"):
        return
    from .registry import CONCEPTS
    for e in scene.get("entities", []):
        w = (e.get("word") or "").split()
        if len(w) >= 2 and w[-1] in ("tree", "trees") and w[-2] in FRUIT_RGB and e["concept"] != "tree" and "tree" in CONCEPTS \
                and (CONCEPTS.get(e["concept"], {}).get("open_vocab") or e["concept"] == w[-2]):
            e["concept"] = "tree"
            at = e.get("attrs")
            if at is None:
                at = e["attrs"] = {}
            at["fruit"] = FRUIT_RGB[w[-2]]
            trace.append("language: '%s' -> a tree with %s fruit" % (" ".join(w), w[-2]))


def water_birds(scene, trace):
    """rule (critic: "three swans gliding under a stone bridge" stood in the sky): a water bird that glides / floats /
    drifts is swimming, on water"""
    if not on("waterbird"):
        return
    toks = _toks(scene.get("text", ""))
    if not any(t in ("gliding", "glides", "floating", "floats", "drifting", "drifts", "paddling", "bobbing") for t in toks):
        return
    if any(t in ("sky", "clouds", "air", "flying", "flies", "soaring") for t in toks):
        return
    for e in scene.get("entities", []):
        if e["concept"] in ("duck", "swan", "goose", "duckling", "stork") or (e.get("word") or "").split()[-1:] in (
                ["swans"], ["swan"], ["geese"], ["goose"], ["ducks"], ["duck"], ["pelican"], ["pelicans"]):
            if e.get("pose") == "flying":
                e["pose"] = "swimming"
                if not scene.get("place") or scene.get("place") in ("field", "sky"):
                    scene["place"] = "water"
                trace.append("language: gliding %s -> swimming on water" % e["concept"])


def village(scene, trace):
    """rule (critic: "a snowy village at night" = an empty plane): a village / hamlet with no building named is a few
    cottages (the city / town backgrounds already draw their buildings)"""
    if not on("village"):
        return
    toks = _toks(scene.get("text", ""))
    if not any(t in ("village", "hamlet", "villages") for t in toks) or "house" not in __import__(
            "pydraw.registry", fromlist=["CONCEPTS"]).CONCEPTS:
        return
    if any(e["concept"] in ("house", "castle", "church", "barn", "tower", "lighthouse", "windmill", "cabin") for e in scene["entities"]):
        return
    if scene.get("place") in ("room", "kitchen", "bedroom", "office", "bathroom", "library", "classroom", "cafe", "restaurant"):
        return
    scene["entities"].append({"concept": "house", "word": "cottages", "count": 3, "color": None, "shade": 1.0, "size": .85,
                              "pose": None, "facing": None, "stack": False, "material": None, "color_explicit": False})
    trace.append("language: a village with no building named -> 3 cottages")


def derived_tint(scene, trace):
    """rule: "made of X" with an X the pixel renderer has no material for (seaweed, sapphire, emerald...) takes X's
    colour from its WordNet gloss ("a precious stone of rich BLUE corundum"), or green for plants (was: untouched)"""
    if not on("derivedtint"):
        return
    for e in scene.get("entities", []):
        im = e.get("imagine") or {}
        w = im.get("skin_word")
        if im.get("skin") != "derived" or not w or e.get("material"):
            continue
        col = None
        try:
            from nltk.corpus import wordnet as wn
            from . import gloss
            lem = wn.morphy(w, "n") or w
            for s in wn.synsets(lem, "n")[:2]:
                F = gloss.read(s.definition())
                if F.get("col"):
                    col = F["col"][0][1]
                    break
                if {"plant.n.02", "alga.n.01"} & {h.name() for h in s.closure(lambda x: x.hypernyms())}:
                    col = (70, 130, 60)
                    break
        except Exception:
            col = None
        if col:
            e["material"] = "tint|%d,%d,%d" % tuple(int(v) for v in col)
            trace.append("language: %s made of %s -> tint %s (WordNet gloss)" % (e["concept"], w, col))


def sea_things(scene, trace):
    """rule: a surfer's wave / a sandcastle / a lifeguard tower with no place named is at the beach (was a city street)"""
    if not on("seathings") or scene.get("place"):
        return
    if any(e["concept"] in ("wave", "lifeguard tower", "sandcastle") for e in scene["entities"]):
        scene["place"] = "beach"
        trace.append("language: wave / surfboard with no place -> beach")


NUMS2 = {"two", "2", "pair", "couple", "both", "twin", "twins", "double"}


def small_counts(scene, trace):
    """rule (shift 2: "a dozen balls of yarn" drew 12 balls as big as the kittens): several small things next to an
    animal / person keep a believable size against it (at least ~1/3 of its height) instead of being compressed up to
    its size, and stay on the floor beside it (no added table)"""
    if not on("smallcount"):
        return
    from .registry import CONCEPTS
    ents = scene.get("entities", [])
    if on("handful"):
        # rule (shift 3, knob handful): tiny things named in the plural with no number (marbles, beads, pebbles under
        # 5 cm) come by the handful, not as a pair
        toks = _toks(scene.get("text", ""))
        for e in ents:
            c = CONCEPTS.get(e["concept"]) or {}
            w = (e.get("word") or "").split()[-1:]
            if e.get("count") == 2 and w and w[0].endswith("s") and c.get("height", 1) * e.get("size", 1.0) < .05 \
                    and not c.get("animal") and not any(t in NUMS2 for t in toks):
                e["count"] = 5
                trace.append("language: tiny %s with no number -> a handful (5)" % e["concept"])
    live = [CONCEPTS[e["concept"]]["height"] * e.get("size", 1.0) for e in ents
            if e["concept"] in CONCEPTS and (CONCEPTS[e["concept"]].get("animal") or e["concept"] == "person")]
    if not live:
        return
    href = max(live)
    for e in ents:
        c = CONCEPTS.get(e["concept"])
        if not c or c.get("animal") or e["concept"] == "person" or c.get("sim"):
            continue
        if (e.get("count") or 1) < 2 and not _small_one(scene, e):
            continue
        h = c["height"] * e.get("size", 1.0)
        if h > .3 or h * 1.6 > href or c["setting"] == "table" or e.get("worn_on") is not None:
            continue
        at = e.get("attrs")
        if at is None:
            at = e["attrs"] = {}
        if at.get("fixed_scale"):
            continue
        at["fixed_scale"] = at["small_count"] = True
        if h < .25 * href:
            e["size"] = e.get("size", 1.0) * min(.25 * href, 3 * h) / h
        trace.append("language: %d small %s keep their size beside the %.2f m subject" % (e["count"], e["concept"], href))


def _small_one(scene, e):
    """rule (shift 3, knob smallone: "a kitten with a ball of yarn" drew the ball as big as the kitten): ONE small
    plaything / tool beside an animal or person ("with", "playing with", "next to") keeps its real size too, unless it is
    held, worn or carried (then the hand sizes it) or it is the picture's own subject (named first)"""
    if not on("smallone"):
        return False
    ents = scene["entities"]
    i = ents.index(e)
    if i == 0 or e.get("worn_on") is not None or e.get("_held_by") is not None:
        return False
    from .registry import CONCEPTS
    for a, r, b in scene.get("relations", []):
        if i in (a, b) and r not in ("next_to", "near", "toward", "with"):
            return False
    return any(j != i and (CONCEPTS.get(x["concept"], {}).get("animal") or x["concept"] == "person")
               for j, x in enumerate(ents))


def strands_beside(scene, trace):
    """rule (shift 2): mending nets / coiling a rope = working beside the heap or coil, not holding it overhead"""
    if not on("strands2"):
        return
    from .registry import CONCEPTS
    rels = scene.get("relations", [])
    for k, (s_, r, o) in enumerate(rels):
        if r in ("toward", "holding") and o < len(scene["entities"]) and \
                (CONCEPTS.get(scene["entities"][o]["concept"], {}).get("open_vocab") or {}).get("family") in ("coil", "net"):
            rels[k] = (s_, "next_to", o)
            trace.append("language: %s works beside the %s (not held)" % (scene["entities"][s_]["concept"], scene["entities"][o]["concept"]))
        elif on("marbles") and r in ("toward", "holding", "uses") and o < len(scene["entities"]) and \
                (CONCEPTS.get(scene["entities"][o]["concept"], {}).get("open_vocab") or {}).get("family") == "marble" and \
                scene["entities"][o].get("count", 1) > 1:
            # rule (shift 3): playing marbles = kneeling by them, the marbles on the ground (not a fistful held up)
            rels[k] = (s_, "next_to", o)
            sub = scene["entities"][s_]
            if sub["concept"] == "person" and sub.get("pose") in (None, "standing"):
                sub["pose"] = "kneeling"
            trace.append("language: %s plays with the %s on the ground" % (sub["concept"], scene["entities"][o]["concept"]))


def after_imagine(scene, trace):
    drop_blob_strands(scene, trace)
    strands_beside(scene, trace)
    small_counts(scene, trace)
    sea_things(scene, trace)
    derived_tint(scene, trace)
    village(scene, trace)
    if on() and on("onitspart"):   # (after village: "a tiny village on its shell" is cottages by now)
        try:
            from .actions import _locate
            toks_ = _toks(scene.get("text", ""))
            _on_its_part(scene, toks_, _locate(toks_, scene["entities"]), trace)
        except Exception as ex:
            trace.append("language: on-its-part skipped (%s)" % ex)
    fruit_trees(scene, trace)
    water_birds(scene, trace)
    """rule: a word that re-skinned the thing as a material ("rusty", "mossy" -> imagine / material rules) gets no
    second condition pass"""
    for e in scene.get("entities", []):
        im = e.get("imagine") or {}
        sk = "watermelon" if im.get("skin_word") in ("watermelon", "watermelons") else im.get("skin")
        if sk in SKIN_MARKS and on("skinpx"):
            # rule: "made of cookies": the pixel renderer only tints the thing; condition_px adds the stuff's own marks
            at_ = e.get("attrs")
            if at_ is None:
                at_ = e["attrs"] = {}
            if "skin_" + sk not in at_.setdefault("cond", []):
                at_["cond"].append("skin_" + sk)
            trace.append("language: %s made of %s -> pixel marks" % (e["concept"], sk))
    for e in scene.get("entities", []):
        at = e.get("attrs") or {}
        if not at.get("cond") or not (e.get("material") or e.get("imagine")):
            continue
        sk = (e.get("imagine") or {}).get("skin_word")
        from .materials import MATERIAL_WORDS
        for w in list(at.get("cond_words", [])):
            if w == sk or MATERIAL_WORDS.get(w) == e.get("material"):
                c = COND.get(w) or cond_of(w)[0]
                at["cond_words"].remove(w)
                if c in at["cond"] and not any((COND.get(x) or cond_of(x)[0]) == c for x in at["cond_words"]):
                    at["cond"].remove(c)
                trace.append("language: '%s' is already %s's material; no condition pass" % (w, e["concept"]))


def _conditions(scene, toks, pos, trace):
    ents = scene["entities"]
    unknown = set(scene.get("unknown", []))
    starts = []
    for k, e in enumerate(ents):
        p = pos[k]
        ln = len((e.get("word") or e["concept"]).split())
        starts.append(None if p is None else p - ln + 1)
    used = set()
    inside = set()   # rule: a word inside a noun ("hair drier") is never an adjective
    for k, s in enumerate(starts):
        if s is not None:
            inside.update(range(s, pos[k] + 1))
    for i, t in enumerate(toks):
        if len(t) < 3 or t.isdigit() or i in inside:
            continue
        if t in ("holes", "rips", "tears", "patches") and i > 0 and toks[i - 1] in ("with", "of"):
            # rule: "a sweater with holes", "a coat full of holes": the thing before is torn (people's tears are crying)
            prv = [kk for kk, p in enumerate(pos) if p is not None and p < i and i - p <= 4]
            if prv and not (t == "tears" and _animate_word((ents[prv[-1]].get("word") or "x").split()[-1])):
                at = ents[prv[-1]].get("attrs")
                if at is None:
                    at = ents[prv[-1]]["attrs"] = {}
                if "torn" not in at.setdefault("cond", []):
                    at["cond"].append("torn")
                trace.append("language: 'with %s' -> %s is torn" % (t, ents[prv[-1]]["concept"]))
            continue
        cls, how = cond_of(t)
        if not cls or (how == "wordnet" and t not in unknown):
            continue   # rule: WordNet relatives only for words the parser dropped (hand words anywhere)
        if t == "moth" and not (i + 1 < len(toks) and toks[i + 1] == "eaten"):
            continue
        k = None
        # attributive: the next entity whose word starts within a few tokens, only adjectives / colours between
        from .understanding import COLORS, SIZES, MATERIAL_WORDS
        for kk, s in enumerate(starts):
            if s is not None and i < s <= i + 4 and all(x in NOUN_GAP or x in COLORS or x in SIZES or MATERIAL_WORDS.get(x)
                                                       or x in ("wooden", "metal", "stone", "iron", "brick", "leather")
                                                       or cond_of(x)[0] or x == "eaten"
                                                       or (x not in GAP_BREAK and (not x.endswith("ing") or s - i <= 2) and s - i <= 3)
                                                       for x in toks[i + 1:s]):
                k = kk
                break
        # predicative: "the fence is weathered", "a tractor, rusty and half buried", "its hull is battered"
        if k is None:
            prv = [kk for kk, p in enumerate(pos) if p is not None and p < i and i - p <= 4]
            gap = set(AUX) | REL_PRON | ({"so", "all", "now", "still"} if t in ATTRIB_ONLY else NOUN_GAP | {"so", "all", "now", "still"})
            if prv and all(x in gap for x in toks[pos[prv[-1]] + 1:i]):
                k = prv[-1]
        if k is None and on("partcond"):
            # rule: "a ship with tattered sails", "a tower with a crooked roof": a condition on a part dresses its owner
            from .understanding import BODY_PARTS
            nxt = [x for x in toks[i + 1:i + 4] if x not in NOUN_GAP and not (x in COLORS)]
            if nxt and nxt[0] in BODY_PARTS and cls not in ("glowing", "shiny", "bare"):   # (glowing windows != a glowing house)
                prv = [kk for kk, p in enumerate(pos) if p is not None and p < i and i - p <= 6]
                if prv:
                    k = prv[-1]
        if k is None:
            continue
        at = ents[k].get("attrs")
        if at is None:
            at = ents[k]["attrs"] = {}
        lst = at.setdefault("cond", [])
        if cls not in lst:
            lst.append(cls)
        at.setdefault("cond_words", []).append(t)
        used.add(t)
        trace.append("language: '%s' -> %s is %s%s" % (t, ents[k]["concept"], cls, "" if how == "hand" else " (wordnet)"))
    if used and scene.get("unknown"):
        scene["unknown"] = [u for u in scene["unknown"] if u not in used and not (u == "eaten" and "moth" in used)]


# verbs: WordNet roots -> (pose, action); checked in order on the hypernym closure of the verb's first two senses
VERB_ROOTS = [("kneel.v.01", "kneeling", None), ("sleep.v.01", "sleeping", None), ("rest.v.02", "lying", None), ("lie.v.02", "lying", None),
              ("sit.v.01", "sitting", None), ("wait.v.01", "sitting", None), ("swim.v.01", "swimming", None),
              ("fly.v.01", "flying", None), ("float.v.01", "flying", None), ("drift.v.01", "flying", None),
              ("jump.v.01", "jumping", None), ("run.v.01", "running", None), ("walk.v.01", "walking", None),
              ("travel.v.01", "walking", None), ("eat.v.01", None, "eat"), ("consume.v.02", None, "eat"),
              ("drink.v.01", None, "drink"), ("make.v.03", None, "work"), ("repair.v.01", None, "work"),
              ("hit.v.03", None, "work"), ("sew.v.01", None, "work"), ("clean.v.01", None, "work")]


def verb_of(w):
    if ("v", w) in _WN_CACHE:
        return _WN_CACHE[("v", w)]
    res = None
    try:
        from nltk.corpus import wordnet as wn
        lem = wn.morphy(w, "v")
        if lem:
            syn = wn.synsets(lem, "v")[:2]
            for s in syn:
                clos = {s.name()} | {h.name() for h in s.closure(lambda x: x.hypernyms())}
                for root, pose, act in VERB_ROOTS:
                    if root in clos:
                        res = (pose, act, lem)
                        break
                if res:
                    break
    except Exception:
        pass
    _WN_CACHE[("v", w)] = res
    return res


def _is_verb(w):
    try:
        from nltk.corpus import wordnet as wn
        return bool(wn.morphy(w, "v"))
    except Exception:
        return False


def _mainly_verb(w):
    try:
        from nltk.corpus import wordnet as wn
        lem = wn.morphy(w, "v")
        return bool(lem) and len(wn.synsets(lem, "v")) > 2 * len(wn.synsets(w, "n")) and not wn.synsets(w, "a")
    except Exception:
        return False


def _transitive(scene, toks, pos, i, k, trace):
    """rule: "a raccoon raiding a trash can": a verb with a thing right after it links subject -> object (facing it)"""
    j = i + 1
    while j < len(toks) and (toks[j] in NOUN_GAP or toks[j] in ("some", "his", "her", "its", "their", "single")) and j - i < 5:
        j += 1
    obj = [kk for kk, p in enumerate(pos) if p is not None and kk != k and j <= p <= j + 2]
    if not obj:
        return
    o = obj[0]
    if any({a, b} == {k, o} for a, _, b in scene["relations"]):
        return
    lem = (verb_of(toks[i]) or (None, None, toks[i]))[2]
    if lem in ("cross", "climb", "traverse", "scale"):
        rel = "on"   # rule: "geese crossing a bridge" are on it
    elif scene["entities"][k].get("count", 1) > 1:
        return       # rule: several subjects facing one thing made layout clone the thing (critic: a second bridge)
    else:
        rel = "toward"
    scene["relations"].append((k, rel, o))
    trace.append("language: '%s' links %s -> %s (toward)" % (toks[i], scene["entities"][k]["concept"], scene["entities"][o]["concept"]))


def _verbs(scene, toks, pos, trace):
    from .registry import CONCEPTS
    from .actions import VERBS, _animate
    ents = scene["entities"]
    anim = [k for k, e in enumerate(ents) if _animate(e, CONCEPTS)]
    if not anim:
        return
    used = set()
    for i, t in enumerate(toks):
        if t in VERBS and t.endswith("ing") and i + 1 < len(toks) and toks[i + 1] in ("a", "an", "the", "his", "her", "its", "their") \
                and on("transitive"):
            # rule: "a snail racing a tortoise": a table verb with a thing after it links subject -> object too
            prv = [kk for kk in anim if pos[kk] is not None and pos[kk] < i and i - pos[kk] <= 3]
            if prv:
                _transitive(scene, toks, pos, i, prv[-1], trace)
        if t in ("pack", "herd", "flock", "family", "friends", "siblings", "litter") and i > 0 \
                and toks[i - 1] in ("its", "his", "her", "their") and on("quantity"):
            # rule: "a wolf howling with its pack": more of the same kind
            prv = [kk for kk in anim if pos[kk] is not None and pos[kk] < i]
            if prv and ents[prv[-1]].get("count", 1) < 3:
                ents[prv[-1]]["count"] = 4
                trace.append("language: 'with %s %s' -> %d %s" % (toks[i - 1], t, 4, ents[prv[-1]]["concept"]))
                used.add(t)
        if t not in VERBS and i > 0 and i + 1 < len(toks) and toks[i + 1] in PREP_DET and _nounish(toks[i - 1]) \
                and (not _stable_noun(t) or _gerund(t, toks[i - 1]) in VERBS
                     or (_animate_word(toks[i - 1]) and verb_of(_gerund(t, toks[i - 1]) or "") is not None)):
            g = _gerund(t, toks[i - 1])   # "birds fly over", "horses race across": the hand verb table by its -ing form
            prv = [kk for kk in anim if pos[kk] == i - 1]
            if g in VERBS and prv:
                e = ents[prv[0]]
                pose_, act_ = VERBS[g]
                if pose_ and e.get("pose") in (None, "standing") and not (pose_ == "flying" and e["concept"] == "person"):
                    e["pose"] = pose_
                if act_:
                    (e.setdefault("attrs", None) or e.__setitem__("attrs", {}) or e["attrs"]).setdefault("action", act_)
                trace.append("language: '%s' (%s) -> %s pose=%s" % (t, g, e["concept"], e.get("pose")))
                used.add(t)
                continue
            if g and prv:   # a verb the table lacks ("a dragon guards a pile"): still links subject -> object
                vo = verb_of(g)
                e = ents[prv[0]]
                if vo and vo[0] and e.get("pose") in (None, "standing"):
                    pz = "flying" if vo[0] == "walking" and CONCEPTS.get(e["concept"], {}).get("flying") else vo[0]
                    if not (pz == "flying" and e["concept"] == "person"):
                        e["pose"] = pz   # "seagulls circle over" -> flying
                _transitive(scene, toks, pos, i, prv[0], trace)
                used.add(g)
                continue
        if t in VERBS or t not in scene.get("unknown", []) or len(t) < 3:
            continue
        v = verb_of(t)
        if not v:
            if t.endswith("ing") and _is_verb(t):   # no pose for it, but it still links subject -> object
                prv = [kk for kk in anim if pos[kk] is not None and pos[kk] < i and i - pos[kk] <= 3]
                if prv:
                    _transitive(scene, toks, pos, i, prv[-1], trace)
            continue
        # rule: "-ing" words are verbs; other unknown words when WordNet knows them mainly as verbs, or an -s form right
        # after a noun ("a knight in dented armor rests")
        if not t.endswith("ing") and not _mainly_verb(t) and not (t.endswith("s") and i > 0 and toks[i - 1] not in NOUN_GAP
                                                                  and not t.endswith("ss")):
            continue
        pose, act, lem = v
        prv = [k for k in anim if pos[k] is not None and pos[k] < i]
        nxt = [k for k in anim if pos[k] is not None and i < pos[k] <= i + 3]
        k = max(prv, key=lambda kk: pos[kk]) if prv else (nxt[0] if nxt else None)
        if k is None:
            continue
        e = ents[k]
        at = e.get("attrs")
        if at is None:
            at = e["attrs"] = {}
        if pose == "walking" and CONCEPTS.get(e["concept"], {}).get("flying"):
            pose = "flying"   # rule: a bird that travels / circles / drifts flies
        if pose and e.get("pose") in (None, "standing") and not (pose == "flying" and not CONCEPTS.get(e["concept"], {}).get("flying")
                                                                and e["concept"] == "person"):
            e["pose"] = pose
        if act and not at.get("action"):
            at["action"] = act
        at.setdefault("verbs", []).append(lem)
        used.add(t)
        _transitive(scene, toks, pos, i, k, trace)
        trace.append("language: verb '%s' (%s) -> %s pose=%s action=%s" % (t, lem, e["concept"], e.get("pose"), act))
    if used:
        scene["unknown"] = [u for u in scene["unknown"] if u not in used]


YOUNG = {"duckling", "ducklings", "kitten", "kittens", "puppy", "puppies", "pup", "pups", "cub", "cubs", "chick", "chicks",
         "foal", "foals", "calf", "calves", "lamb", "lambs", "piglet", "piglets", "gosling", "goslings", "fawn", "fawns",
         "cygnet", "cygnets", "owlet", "owlets", "joey", "joeys", "bunny", "bunnies", "kit", "kits", "hatchling", "hatchlings"}
PARENT = {"mother", "mom", "mum", "mama", "mommy", "father", "dad", "papa", "daddy", "parent", "parents"}


def _young(scene, toks, pos, trace):
    """rule: young animals are small; "their / its mother" after animals is a grown animal of the same kind"""
    from .registry import CONCEPTS
    ents = scene["entities"]
    for k, e in enumerate(ents):
        w = (e.get("word") or "").split()[-1:]
        if w and w[0] in YOUNG and CONCEPTS.get(e["concept"], {}).get("animal") and abs(e.get("size", 1) - 1) < .01:
            e["size"] = .6
            trace.append("language: '%s' is young -> %s size .6" % (w[0], e["concept"]))
    for k, e in enumerate(ents):
        w = (e.get("word") or "").split()[-1:]
        if not w or w[0] not in PARENT or e["concept"] != "person" or pos[k] is None:
            continue
        if not (pos[k] > 0 and toks[pos[k] - 1] in ("their", "its", "her", "his")):
            continue
        prv = [j for j in range(k) if CONCEPTS.get(ents[j]["concept"], {}).get("animal") and ents[j]["concept"] != "person"]
        if not prv:
            continue
        j = prv[-1]
        e["concept"], e["count"], e["size"] = ents[j]["concept"], 1, 1.0
        e["color"] = e.get("color") or ents[j].get("color")
        trace.append("language: '%s %s' after %s -> a grown %s" % (toks[pos[k] - 1], w[0], ents[j]["word"], e["concept"]))


# negated parts: "without leaves" / "with no tail" / "no leaves on it" -> the thing before has that part absent
PART_NEG = {"leaves": "leaves", "leaf": "leaves", "foliage": "leaves", "tail": "tail", "branches": "branches",
            "branch": "branches", "windows": "windows", "window": "windows", "wheels": "wheels", "roof": "roof", "legs": "legs",
            "petals": "petals", "sails": "sails", "sail": "sails", "doors": "door", "door": "door", "head": "head",
            "wings": "wings", "fur": "fur", "feathers": "feathers", "ears": "ears", "eyes": "eyes", "hands": "hands",
            "arms": "arms", "lid": "lid", "handle": "handle", "chimney": "chimney", "needles": "leaves"}
NEG_WORDS = ("no", "without", "lacking")


def _neg_parts(scene, toks, pos, trace):
    neg = scene.get("negated") or []
    ents = scene["entities"]
    for i, t in enumerate(toks):
        if t not in NEG_WORDS:
            continue
        j = i + 1
        while j < len(toks) and toks[j] in ("a", "an", "any", "its", "their", "single"):
            j += 1
        if j >= len(toks) or toks[j] not in PART_NEG:
            continue
        part = PART_NEG[toks[j]]
        prv = [k for k, p in enumerate(pos) if p is not None and p < i and i - p <= 3]
        if not prv:
            continue
        k = prv[-1]
        at = ents[k].get("attrs")
        if at is None:
            at = ents[k]["attrs"] = {}
        ab = at.setdefault("absent", [])
        if part not in ab:
            ab.append(part)
        trace.append("language: '%s %s' -> %s without %s" % (t, toks[j], ents[k]["concept"], part))


# ---------------------------------------------------------------- wave 19: the prompt is a contract (content lane, R14)
SAIL_WORDS = {"sail", "sails", "sailing", "sailboat", "sailboats", "yacht", "yachts", "regatta", "mast"}
ROW_CONTEXT = {"fisherman", "fishermen", "fishing", "rowing", "row", "rows", "rowed", "oar", "oars", "paddling", "paddle",
               "angler", "punt", "ferryman"}
# place -> the key object a painter would never leave out (things 2: bedroom without a bed w16_33, farm without a barn
# w16_54). Only added when the prompt names the place word itself and nothing of that kind is already in the scene.
PLACE_KEY = {"bedroom": ("bed", {"bed", "bunk bed", "crib", "cot", "hammock", "sofa bed", "futon"}),
             "farm": ("red barn", {"barn", "red barn", "farmhouse", "house", "cottage", "cabin", "shed", "windmill", "silo", "stable"})}
PLACE_KEY_WORDS = {"bedroom": {"bedroom", "bedrooms"}, "farm": {"farm", "farms", "farmyard", "barnyard"}}
# "lit by a lamp" / "lit windows": the thing glows; "a lighthouse in a storm": the lamp is lit (things 2: w16_52 unlit)
LIGHT_EMITTERS = {"lighthouse", "lamp", "lantern", "street lamp", "candle", "fireplace", "campfire", "bonfire"}


def _colors_known():
    from .understanding import COLORS
    return COLORS


def contract(scene, trace):
    """wave 19 content lane: plain parse fixes (default on) and contract rules (ct_contract, default off) that keep every
    named object, pose and setting in the picture. Runs at the end of parse(), before imagine.post."""
    toks = _toks(scene.get("text", ""))
    tset = set(toks)
    ents = scene.get("entities", [])
    from .actions import _locate
    pos = _locate(toks, ents) if ents else []
    # ---- plain fixes (default on)
    if ct("ct_boat"):
        # copy_scene G13: "a fisherman in a small boat" is a rowing boat (low, long, no sail); a generic boat drew a sailboat
        # in 12/12 renders. Size words and the boat's crew decide; any sail word keeps the sailboat.
        for k, e in enumerate(ents):
            if e["concept"] != "boat" or (e.get("word") or "boat").split()[-1] not in ("boat", "boats") or tset & SAIL_WORDS:
                continue
            near = toks[max(0, (pos[k] or 0) - 3):(pos[k] or 0)]
            if e.get("size", 1.0) < 1.0 or set(near) & {"small", "little", "tiny", "wooden", "old"} or tset & ROW_CONTEXT:
                e["word"] = "rowboat" if e.get("count", 1) == 1 else "rowboats"
                trace.append("content: small / crewed boat -> rowing boat (no sail)")
    if ct("ct_color"):
        # a green valley / meadow / hill is green: the variation layer may not turn it into autumn or winter (vary pins the
        # season when the trace says "season=")
        sc = scene.get("setting_colors") or {}
        if any(sc.get(w) in ("green", "lime", "forestgreen") for w in ("valley", "meadow", "meadows", "hills", "hill", "field",
                                                                       "fields", "grass", "mountains", "forest", "park")) \
                and not scene.get("season"):
            trace.append("content: green ground named -> season= kept (no varied autumn / winter)")
    if ct("ct_door"):
        # copy_room A12: "a living room with grey walls and a white door": the room's own walls are its walls (a colour of the
        # setting), not a free-standing garden wall carrying the door as a feature (the door became a beige brick slab)
        rels = scene.get("relations", [])
        INDOOR = {"room", "bedroom", "kitchen", "office", "bathroom", "library", "cafe", "classroom", "studio", "restaurant"}
        for k in range(len(ents) - 1, -1, -1):
            e = ents[k]
            if e["concept"] != "wall" or scene.get("place") not in INDOOR or any(k in (a, b) for a, _, b in rels):
                continue
            if e.get("color"):
                scene.setdefault("setting_colors", {})["walls"] = e["color"]
            door = ((e.get("attrs") or {}).get("parts") or {}).get("door")
            del ents[k]
            scene["relations"] = rels = [(a - (a > k), r, b - (b > k)) for a, r, b in rels]
            if door:
                col = door if isinstance(door, str) and door in _colors_known() else None
                ents.append({"concept": "door", "word": "door", "count": 1, "color": col, "shade": 1.0, "size": 1.0,
                             "pose": None, "facing": None, "color_explicit": bool(col)})
            trace.append("content: the room's walls are the setting (%s)%s" % (e.get("color") or "-", ", the door is an object" if door else ""))
        pos = _locate(toks, ents) if ents else []
    if ct("ct_words"):
        # things 11:08: "a lamp on the bedside table" drew a dining table laid with plates ("bedside" unknown): a bedside / side /
        # end table is a small cabinet beside the bed (the wardrobe concept, cabinet-sized)
        for k, e in enumerate(ents):
            if e["concept"] == "dining table" and pos and pos[k] is not None and pos[k] > 0 \
                    and toks[pos[k] - 1] in ("bedside", "side", "end", "night"):
                e.update(concept="wardrobe", word="nightstand", size=min(e.get("size", 1.0), .42))
                if "bedside" in (scene.get("unknown") or []):
                    scene["unknown"].remove("bedside")
                trace.append("content: '%s table' -> a nightstand (small cabinet), not a dining table" % toks[pos[k] - 1])
        # copy_room G4 / A03: words the parser left unknown that carry meaning: recorded on the scene for the renderers
        unk = scene.get("unknown") or []
        known = []
        if "empty" in unk:
            scene["empty"] = True   # = no dressing beyond what is named
            known.append("empty")
        if "through" in unk:
            k_ = toks.index("through")
            nxt = [t for t in toks[k_ + 1:k_ + 4] if t not in ("a", "an", "the")]
            if nxt:
                scene["light_through"] = nxt[0]   # "moonlight through a window": the light enters by the window (the pool)
            known.append("through")
        if "calm" in unk or "still" in unk:
            scene["calm"] = True     # calm / still water: a mirror, no waves
            known += [w for w in ("calm", "still") if w in unk]
        if "after" in unk and re.search(r"\bafter (the |a )?(rain|storm|shower|rainstorm)\b", " ".join(toks)):
            scene["after_rain"] = True   # the rain has stopped: wet ground, clearing sky, no falling rain
            known.append("after")
        if "lit" in unk:
            known.append("lit")
        if "dim" in unk:
            scene["dim"] = True   # a dim room: low key (plan lane's light key)
            known.append("dim")
        if known:
            scene["unknown"] = [u for u in unk if u not in known]
            trace.append("content: known words %s" % ", ".join(known))
    if not ct("ct_contract"):
        return scene
    # ---- contract rules (ct_contract, default off)
    if ct("ct_lit"):
        jt = " ".join(toks)
        for k, e in enumerate(ents):
            c, w = e["concept"], (e.get("word") or e["concept"])
            lit = False
            if c == "lighthouse" and (scene.get("weather") in ("rain", "fog") or tset & {"storm", "stormy", "night", "dusk"}):
                lit = True   # a lighthouse in a storm has its lamp on (w16_52 unlit)
            if c in LIGHT_EMITTERS and re.search(r"\blit by (a |an |the )?([a-z]+ )?%s\b" % re.escape(w.split()[-1]), jt):
                lit = True   # "lit by a bedside lamp": the lamp is the light
            if lit:
                e.setdefault("attrs", {})["lit"] = True
                trace.append("content: %s is lit (the prompt's light)" % c)
    if ct("ct_key"):
        for place, (key, kinds) in PLACE_KEY.items():
            if not (tset & PLACE_KEY_WORDS[place]) or any(e["concept"] in kinds for e in ents):
                continue
            from .registry import CONCEPTS as _C
            if key not in _C:
                continue
            ents.append({"concept": key, "word": key.split()[-1], "count": 1, "color": None, "shade": 1.0, "size": 1.0, "pose": None,
                         "facing": None, "color_explicit": False, "implied": "contract"})
            trace.append("content: '%s' implies a %s (key object of the place)" % (place, key))
    if ct("ct_places"):
        # copy_land L15: "mountains ... pine forest": the last place word won and the mountains vanished (13/15 renders)
        if tset & {"mountains", "mountain", "peaks", "alps"} and scene.get("place") in ("forest", "field", "water") \
                and not (len(tset & {"mountain"}) and not tset & {"mountains", "peaks", "alps"} and "lake" not in tset
                         and scene.get("place") != "forest"):
            was = scene["place"]
            scene["place"] = "mountains"
            if was == "forest" and not any(e["concept"] in ("tree", "pine", "oak tree", "palm tree", "birch") for e in ents):
                ents.append({"concept": "pine", "word": "pine trees", "count": 4, "color": None, "shade": 1.0, "size": 1.0,
                             "pose": None, "facing": None, "color_explicit": False, "implied": "contract"})
            trace.append("content: mountains named with a %s -> place mountains, the %s kept as trees / water" % (was, was))
    if ct("ct_rainbow") and "rainbow" in (scene.get("features") or []):
        # nature S4: the sun is behind the viewer for a rainbow; "after the rain" = the rain has stopped
        scene["sun_out_of_frame"] = True
        if scene.get("after_rain") and scene.get("weather") == "rain":
            scene["weather"] = None
        trace.append("content: rainbow -> sun behind the viewer (out of frame)%s" % (", rain stopped" if scene.get("after_rain") else ""))
        if scene.get("time") == "day":
            trace.append("content: rainbow -> setting time=day (pinned: a rainbow needs the sun, no invented sunset)")
    return scene
