"""Understanding rules: text -> scene graph (entities with count/colour/size/facing, relations, setting).
Nouns come from the concept registry, so a new concept module is understood without touching this file."""
import re
from .registry import SYNONYMS, CONCEPTS

NUMBERS = {"a": 1, "an": 1, "one": 1, "single": 1, "two": 2, "pair": 2, "couple": 2, "three": 3, "four": 4,
           "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10, "few": 3, "several": 4, "some": 3,
           "many": 6, "both": 2}

COLORS = {"red": (200, 45, 45), "blue": (55, 95, 205), "green": (60, 150, 60), "yellow": (238, 200, 50),
          "orange": (238, 130, 40), "purple": (135, 65, 175), "violet": (135, 65, 175), "pink": (238, 140, 175),
          "black": (40, 38, 40), "white": (236, 234, 230), "brown": (140, 88, 48), "gray": (130, 130, 136),
          "grey": (130, 130, 136), "golden": (215, 165, 80), "gold": (215, 165, 80), "silver": (185, 190, 198),
          "tan": (200, 160, 110), "cream": (240, 225, 200), "teal": (40, 150, 150), "turquoise": (60, 190, 190),
          "beige": (220, 200, 165), "navy": (35, 50, 110), "maroon": (120, 30, 40), "cyan": (60, 200, 220),
          "magenta": (200, 50, 160), "lime": (150, 210, 60), "crimson": (180, 25, 50), "scarlet": (220, 40, 30)}
COLOR_SHADES = {"light": 1.25, "pale": 1.3, "dark": .65, "bright": 1.1, "deep": .75}

SIZES = {"tiny": .6, "small": .8, "little": .8, "baby": .7, "big": 1.25, "large": 1.25, "huge": 1.5,
         "giant": 1.6, "tall": 1.3, "enormous": 1.6, "massive": 1.5, "short": .85, "mini": .65}

RELATIONS = [
    (("to", "the", "left", "of"), "left_of"), (("on", "the", "left", "of"), "left_of"), (("left", "of"), "left_of"),
    (("to", "the", "right", "of"), "right_of"), (("on", "the", "right", "of"), "right_of"), (("right", "of"), "right_of"),
    (("in", "front", "of"), "in_front_of"), (("on", "top", "of"), "on"), (("next", "to"), "next_to"),
    (("beside",), "next_to"), (("near",), "next_to"), (("by",), "next_to"), (("with",), "next_to"), (("alongside",), "next_to"),
    (("under",), "under"), (("underneath",), "under"), (("below",), "below"), (("beneath",), "under"),
    (("behind",), "behind"), (("on",), "on"), (("atop",), "on"), (("upon",), "on"), (("onto",), "on"),
    (("above",), "above"), (("over",), "above"), (("inside",), "in"), (("in",), "in"), (("at",), "at"),
    (("holding",), "holding"), (("riding",), "riding"), (("carrying",), "holding"), (("wearing",), "wearing"), (("in", "a"), "in_a"),
    (("with", "a"), "next_to"), (("curled", "around"), "around"), (("wrapped", "around"), "around"), (("around",), "around"),
    (("coiled", "around"), "around"), (("leaning", "against"), "next_to"), (("leaning", "on"), "next_to"), (("against",), "next_to"),
    (("catching",), "toward"), (("grabbing",), "toward"), (("hunting",), "toward"), (("chasing",), "toward"), (("playing",), "uses"), (("reading",), "uses"),
    (("drinking",), "uses"), (("using",), "uses"), (("throwing",), "toward"), (("kicking",), "toward"),
    (("flying", "a"), "holding"), (("flying", "an"), "holding"), (("flying", "kites"), "holding"), (("looking", "at"), "toward"), (("watching",), "toward"),
    (("following",), "toward"), (("running", "toward"), "toward"), (("running", "towards"), "toward"),
    (("walking", "toward"), "toward"), (("walking", "towards"), "toward"), (("playing", "with"), "toward"),
    (("staring", "at"), "toward"), (("barking", "at"), "toward"), (("eating",), "toward"), (("hugging",), "toward"),
    (("feeding",), "toward"), (("petting",), "toward"), (("talking", "to"), "toward"), (("sniffing",), "toward"),
    (("sitting", "on"), "on"), (("standing", "on"), "on"), (("lying", "on"), "on"), (("sleeping", "on"), "on"),
    (("perched", "on"), "on"), (("sitting", "in"), "on"), (("sitting", "under"), "under"), (("standing", "under"), "under"),
    (("lying", "under"), "under"), (("hiding", "behind"), "behind"), (("standing", "next", "to"), "next_to"),
    (("sitting", "next", "to"), "next_to"), (("flying", "over"), "above"), (("flying", "above"), "above"),
    (("hanging", "above"), "above"), (("jumping", "over"), "above"),
]

# rule: third-person verbs after a subject are relations, even when they look like plural nouns ("watches")
VERB_RELATIONS = [(("watches",), "toward"), (("chases",), "toward"), (("eats",), "toward"), (("holds",), "holding"),
                  (("rides",), "riding"), (("carries",), "holding"), (("looks", "at"), "toward"), (("sits", "on"), "on"),
                  (("stands", "on"), "on"), (("sleeps", "on"), "on"), (("plays", "with"), "toward"), (("hugs",), "toward"),
                  (("feeds",), "toward"), (("follows",), "toward"), (("plays",), "uses"), (("reads",), "uses"),
                  (("uses",), "uses"), (("throws",), "toward"), (("flies", "a"), "holding"), (("jumps", "over"), "above"), (("flies", "over"), "above"),
                  (("sits", "under"), "under"), (("stands", "under"), "under"), (("sits", "next", "to"), "next_to"),
                  (("stands", "next", "to"), "next_to"), (("hides", "behind"), "behind"), (("faces",), "toward"), (("catches",), "toward"), (("leans", "against"), "next_to"),
                  (("drinks",), "toward"), (("kicks",), "toward"), (("catches",), "toward"), (("pulls",), "toward"),
                  (("pushes",), "toward"), (("wears",), "wearing"), (("sits", "in"), "on"), (("lies", "on"), "on")]
VERB_RELATIONS.sort(key=lambda r: -len(r[0]))
RELATIONS.sort(key=lambda r: -len(r[0]))

SETTINGS = {
    "night": ("time", "night"), "nighttime": ("time", "night"), "midnight": ("time", "night"), "moon": ("time", "night"),
    "moonlight": ("time", "night"), "moonlit": ("time", "night"), "starry": ("time", "night"), "stars": ("time", "night"),
    "sunset": ("time", "sunset"), "dusk": ("time", "sunset"), "sunrise": ("time", "sunset"), "dawn": ("time", "sunset"),
    "evening": ("time", "sunset"), "twilight": ("time", "sunset"),
    "day": ("time", "day"), "daytime": ("time", "day"), "sunny": ("time", "day"), "sun": ("time", "day"), "noon": ("time", "day"),
    "beach": ("place", "beach"), "sea": ("place", "beach"), "ocean": ("place", "beach"), "seaside": ("place", "beach"),
    "shore": ("place", "beach"), "sand": ("place", "beach"),
    "snow": ("place", "snow"), "snowy": ("place", "snow"), "winter": ("place", "snow"),
    "field": ("place", "field"), "meadow": ("place", "field"), "park": ("place", "park"), "grass": ("place", "field"),
    "garden": ("place", "field"), "yard": ("place", "field"), "farm": ("place", "farm"), "countryside": ("place", "field"),
    "outdoors": ("place", "field"), "outside": ("place", "field"),
    "kitchen": ("place", "kitchen"), "desk": ("place", "table"), "counter": ("place", "table"), "tabletop": ("place", "table"),
    "room": ("place", "room"), "bedroom": ("place", "bedroom"), "indoors": ("place", "room"), "inside": ("place", "room"),
    "office": ("place", "office"), "bathroom": ("place", "bathroom"), "house": None,
    "street": ("place", "street"), "road": ("place", "street"), "city": ("place", "street"), "town": ("place", "street"),
    "highway": ("place", "street"), "downtown": ("place", "street"), "sidewalk": ("place", "street"),
    "sky": ("place", "sky"), "clouds": ("place", "sky"),
    "lake": ("place", "water"), "river": ("place", "water"), "pond": ("place", "water"), "harbor": ("place", "water"),
    "water": ("place", "water"), "mountains": ("place", "mountains"), "mountain": ("place", "mountains"), "hills": ("place", "mountains"),
    "forest": ("place", "forest"), "woods": ("place", "forest"), "jungle": ("place", "jungle"),
    "desert": ("place", "desert"), "dunes": ("place", "desert"),
    "space": ("place", "space"), "galaxy": ("place", "space"), "planet": ("place", "space"), "cosmos": ("place", "space"),
    "orbit": ("place", "space"), "underwater": ("place", "underwater"), "reef": ("place", "underwater"),
    "seabed": ("place", "underwater"), "aquarium": ("place", "underwater"),
    "savanna": ("place", "savanna"), "savannah": ("place", "savanna"), "safari": ("place", "savanna"), "africa": ("place", "savanna"),
    "landscape": ("place", "mountains"), "valley": ("place", "mountains"), "cityscape": ("place", "street"),
    "skyline": ("place", "street"), "island": ("place", "beach"), "marina": ("place", "water"), "lakeside": ("place", "water"),
    "lakeshore": ("place", "water"), "seascape": ("place", "beach"), "coast": ("place", "beach"), "canyon": ("place", "desert"),
    "prairie": ("place", "field"), "hillside": ("place", "field"), "orchard": ("place", "field"), "vineyard": ("place", "field"),
    "ceiling": ("place", "room"), "floor": ("place", "room"), "stage": ("place", "room"), "theater": ("place", "room"), "theatre": ("place", "room"), "studio": ("place", "studio"), "backdrop": ("place", "studio"), "living": ("room", "living"), "livingroom": ("room", "living"), "autumn": ("season", "autumn"), "fall": ("season", "autumn"), "spring": ("season", "spring"),
    "stormy": ("weather", "rain"), "storm": ("weather", "rain"), "thunderstorm": ("weather", "rain"),
    "cloudy": ("weather", "fog"), "overcast": ("weather", "fog"), "misty": ("weather", "fog"), "mist": ("weather", "fog"),
    "snowing": ("place", "snow"), "snowfall": ("place", "snow"), "blizzard": ("place", "snow"),
    "morning": ("time", "day"), "afternoon": ("time", "day"), "daylight": ("time", "day"), "golden": None,
    "restaurant": ("place", "restaurant"), "restaurants": ("place", "restaurant"), "diner": ("place", "restaurant"),
    "bistro": ("place", "restaurant"), "cafe": ("place", "cafe"), "caf\u00e9": ("place", "cafe"), "cafeteria": ("place", "cafe"),
    "coffeehouse": ("place", "cafe"), "coffeeshop": ("place", "cafe"), "library": ("place", "library"), "bookstore": ("place", "library"),
    "classroom": ("place", "classroom"), "schoolroom": ("place", "classroom"), "supermarket": ("place", "supermarket"),
    "grocery": ("place", "supermarket"), "store": ("place", "supermarket"), "shop": ("place", "supermarket"),
    "garage": ("place", "garage"), "workshop": ("place", "garage"), "cave": ("place", "cave"), "cavern": ("place", "cave"),
    "rainforest": ("place", "jungle"), "tropics": ("place", "jungle"), "swamp": ("place", "swamp"), "marsh": ("place", "swamp"),
    "bog": ("place", "swamp"), "wetland": ("place", "swamp"), "wetlands": ("place", "swamp"), "bayou": ("place", "swamp"),
    "arctic": ("place", "arctic"), "antarctic": ("place", "arctic"), "antarctica": ("place", "arctic"), "tundra": ("place", "arctic"),
    "glacier": ("place", "arctic"), "iceberg": ("place", "arctic"), "polar": ("place", "arctic"),
    "rooftop": ("place", "rooftop"), "rooftops": ("place", "rooftop"), "alley": ("place", "alley"), "alleyway": ("place", "alley"),
    "farmyard": ("place", "farm"), "barnyard": ("place", "farm"), "ranch": ("place", "farm"),
    "throne": ("place", "throne room"), "stadium": ("place", "stadium"), "arena": ("place", "stadium"),
    "station": ("place", "station"), "platform": ("place", "station"), "railway": ("place", "station"),
    "airport": ("place", "airport"), "runway": ("place", "airport"), "airfield": ("place", "airport"),
    "volcanic": ("place", "volcanic"), "lava": ("place", "volcanic"),
    "rain": ("weather", "rain"), "rainy": ("weather", "rain"), "raining": ("weather", "rain"), "foggy": ("weather", "fog"), "fog": ("weather", "fog"),
}
SETTINGS = {k: v for k, v in SETTINGS.items() if v}
SETTINGS.pop("golden", None)

STYLES = {"watercolor": "watercolor", "watercolour": "watercolor", "sketch": "sketch", "pencil": "sketch",
          "charcoal": "sketch", "lineart": "sketch", "ink": "sketch", "monochrome": "bw", "grayscale": "bw",
          "greyscale": "bw", "noir": "bw", "sepia": "sepia", "vintage": "sepia", "retro": "sepia", "antique": "sepia",
          "pastel": "pastel", "neon": "neon", "cyberpunk": "neon", "synthwave": "neon", "vaporwave": "neon",
          "oil": "oil", "impressionist": "oil", "impressionism": "oil", "painted": "oil", "realistic": "smooth",
          "photorealistic": "smooth", "hyperrealistic": "smooth", "smooth": "smooth", "vector": "smooth",
          "pixel": "pixel", "8bit": "pixel", "16bit": "pixel", "retro game": "pixel",
          "comic": "comic", "comics": "comic", "manga": "comic", "cartoon": "comic", "cel": "comic", "ukiyo": "comic",
          "woodblock": "comic", "anime": "comic", "stained": "comic", "popart": "pop", "warhol": "pop", "lichtenstein": "pop",
          "gogh": "oil", "monet": "oil", "renoir": "oil", "rembrandt": "oil", "vermeer": "oil", "cezanne": "oil",
          "turner": "watercolor", "hokusai": "comic", "picasso": "pop", "dali": "oil", "klimt": "pop",
          "silhouette": "silhouette", "silhouetted": "silhouette", "shadow puppet": "silhouette", "futuristic": "neon", "scifi": "neon", "dystopian": "neon", "abstract": "abstract", "geometric": "abstract", "cubism": "pop", "cubist": "pop", "minimalist": "abstract",
          "painting": "oil", "drawing": "sketch", "doodle": "sketch", "crayon": "pastel", "chalk": "pastel"}

POSES = {"flying": "flying", "sitting": "sitting", "running": "running", "sleeping": "sleeping", "perched": "perched",
         "standing": "standing", "lying": "lying", "jumping": "jumping", "walking": "walking", "floating": "flying", "hovering": "flying", "levitating": "flying", "soaring": "flying",
         "parked": "standing", "sailing": "floating", "airborne": "flying", "resting": "lying", "laying": "lying", "napping": "sleeping",
         "lounging": "lying", "asleep": "sleeping", "curled": "sleeping", "seated": "sitting", "crouching": "sitting",
         "leaping": "jumping", "jumps": "jumping", "hopping": "jumping", "bouncing": "jumping"}
FACING = {"left": "left", "right": "right"}
STOP = {"the", "of", "and", "is", "are", "its", "it", "their", "there", "picture", "photo", "image", "drawing",
        "painting", "illustration", "showing", "scene", "view", "together", "next", "each", "other", "very", "cute",
        "lovely", "beautiful", "nice", "front", "top", "to", "facing", "looking", "toward", "towards",
        "photograph", "realistic", "detailed", "high", "quality", "art", "style", "pixel", "cartoon", "render", "that",
        "this", "has", "have", "who", "which", "while", "standing", "his", "her", "them", "they", "out", "from", "into",
        "for", "made", "old", "new", "small", "pretty", "colorful", "colourful"}
TYPOS = {"dgo": "dog", "dogg": "dog", "cta": "cat", "hous": "house", "tre": "tree", "flwoer": "flower", "brid": "bird",
         "colour": "color", "grey": "gray", "teh": "the", "adn": "and", "ont": "on", "sandwichs": "sandwiches", "knifes": "knives",
         "couchs": "couches", "busses": "buses", "toothbrushs": "toothbrushes", "benchs": "benches", "glasss": "glasses"}

GENERIC_IRREGULAR = {"knife": "knives", "sheep": "sheep", "mouse": "mice", "person": "people", "man": "men",
                     "woman": "women", "child": "children", "deer": "deer", "fish": "fish", "goose": "geese",
                     "foot": "feet", "skis": "skis", "leaf": "leaves", "wolf": "wolves", "shelf": "shelves",
                     "cactus": "cacti", "moose": "moose", "bison": "bison"}

_INDEX = None
FLAVOR_COLORS = {"chocolate": "brown", "strawberry": "pink", "lemon": "yellow", "orange": "orange", "cherry": "red",
                 "banana": "yellow", "apple": "red", "blueberry": "blue", "grape": "purple", "grapes": "purple",
                 "watermelon": "pink", "coffee": "brown", "pumpkin": "orange", "carrot": "orange", "cheese": "yellow",
                 "tomato": "red", "milk": "white", "pineapple": "yellow", "peach": "orange", "corn": "yellow"}


def plural_forms(word):
    last = word.split(" ")[-1]
    head = word[: len(word) - len(last)]
    forms = set()
    if last in GENERIC_IRREGULAR:
        forms.add(head + GENERIC_IRREGULAR[last])
    if last.endswith("y") and last[-2:-1] not in "aeiou":
        forms.add(head + last[:-1] + "ies")
    elif last.endswith(("s", "x", "z", "ch", "sh")):
        forms.add(head + last + "es")
    else:
        forms.add(head + last + "s")
    return forms


def index():
    global _INDEX
    if _INDEX is not None:
        return _INDEX
    idx = {}
    for word, (name, col) in SYNONYMS.items():
        idx[tuple(word.split())] = (name, col, False)
        for p in plural_forms(word):
            idx.setdefault(tuple(p.split()), (name, col, True))
    for name, c in CONCEPTS.items():
        for sing, pl in c["plurals"].items():
            if pl != sing:   # rule: an invariant plural ("sunglasses", "sheep") keeps its singular reading
                idx[tuple(pl.split())] = (name, None, True)
    _INDEX = idx
    return idx


def match_noun(toks, i, fallback=True):
    idx = index()
    for ln in (3, 2, 1):
        key = tuple(toks[i:i + ln])
        if len(key) == ln and key in idx:
            return idx[key], ln
    if fallback:
        # rule: unknown nouns borrow the nearest drawable concept from the fallback lexicon
        from .lexicon import lookup
        for ln in (2, 1):
            key = " ".join(toks[i:i + ln])
            if len(toks[i:i + ln]) == ln and key not in SETTINGS and key not in COLORS:
                hit = lookup(key, CONCEPTS)
                if hit:
                    return hit, ln
    return None, 0


def parse(text, trace):
    raw = text
    # rule: quoted text is writing to render (out of scope: no letters are ever drawn), not objects to draw
    quoted = re.findall(r'"[^"]*"|\u201c[^\u201d]*\u201d', text)
    if quoted:
        trace.append("understand: ignoring quoted text %s (pydraw draws no letters)" % ", ".join(quoted))
        text = re.sub(r'"[^"]*"|\u201c[^\u201d]*\u201d', " ", text)
    text = text.replace("\u2019", "'").replace("\u2018", "'")   # rule: curly apostrophes are apostrophes
    text = text.lower().replace("-", " ").replace("'s", "")
    toks = re.findall(r"[a-z]+|\d+", text)
    toks = [TYPOS.get(t, t) for t in toks]
    trace.append("understand: tokens=%s" % " ".join(toks))
    scene = {"text": raw, "entities": [], "relations": [], "time": "day", "place": None, "season": None,
             "weather": None, "unknown": [], "style": None, "room": None}
    FEATURES = {"rainbow": "rainbow", "rainbows": "rainbow", "river": "river", "stream": "river", "creek": "river",
                "path": "path", "trail": "path", "pathway": "path", "dirt road": "path", "clouds": "clouds", "cloud": "clouds",
                "cloudy": "clouds", "aurora": "aurora", "northern lights": "aurora", "shooting star": "meteor",
                "comet": "meteor", "waterfall": "waterfall", "waterfalls": "waterfall", "cascade": "waterfall", "meteor": "meteor", "meteors": "meteor", "meteor shower": "meteor", "lightning": "lightning", "fireworks": "fireworks", "firework": "fireworks"}
    scene["features"] = []
    for k_ in range(len(toks) - 1):   # rule: "stone path" / "brick path" = a paved walkway object, not the dirt-path feature
        if toks[k_ + 1] in ("path", "pathway", "walkway") and toks[k_] in ("stone", "brick", "cobblestone", "paved", "garden", "flagstone", "concrete"):
            toks[k_], toks[k_ + 1] = "_", "walkway"
    toks = [t for t in toks if t != "_"]
    for w, f in FEATURES.items():
        if tuple(w.split()) in index() and f not in ("rainbow", "river", "path"):
            continue   # rule: a registered concept with this name wins over the scenery feature
        jt_ = " ".join(toks)
        if any(len(k) > 1 and k[0] == w and (" ".join(k) in jt_) for k in index()):
            continue   # rule: "lightning bolt" is an object, not the lightning feature
        if (" " + w + " ") in (" " + " ".join(toks) + " ") and f not in scene["features"] and not (w in ("rainbow",) and "unicorn" in toks):
            scene["features"].append(f)
            trace.append("understand: scenery feature '%s'" % f)
            if f in ("aurora", "fireworks", "meteor"):
                scene["time"] = "night"
            toks = [t for t in toks if t not in w.split()]
    joined = " ".join(toks)
    # rule: multi-word style / setting phrases are read before the word loop
    for phrase, key, val in (("black and white", "style", "bw"), ("oil painting", "style", "oil"),
                             ("line drawing", "style", "sketch"), ("pencil drawing", "style", "sketch"),
                             ("pixel art", "style", "pixel"), ("pop art", "style", "pop"), ("comic book", "style", "comic"),
                             ("van gogh", "style", "oil"), ("vincent van gogh", "style", "oil"), ("starry night", "style", "oil"),
                             ("graphic novel", "style", "comic"), ("cartoon style", "style", "comic"), ("stained glass", "style", "comic"),
                             ("low poly", "style", "comic"), ("a painting of", "style", "oil"), ("a drawing of", "style", "sketch"), ("outer space", "place", "space"),
                             ("on the moon", "place", "moon"), ("on moon", "place", "moon"), ("lunar", "place", "moon"),
                             ("under the sea", "place", "underwater"), ("under water", "place", "underwater"),
                             ("under the ocean", "place", "underwater"), ("bottom of the ocean", "place", "underwater"),
                             ("ocean floor", "place", "underwater"), ("living room", "place", "room"),
                             ("throne room", "place", "throne room"), ("space station", "place", "space"),
                             ("gas station", "place", "street"), ("fire station", "place", "street"), ("police station", "place", "street"),
                             ("train station", "place", "station"), ("railway station", "place", "station"), ("bus station", "place", "street"),
                             ("coffee shop", "place", "cafe"), ("coffeeshop", "place", "cafe"), ("ice cream shop", "place", "cafe"),
                             ("volcanic landscape", "place", "volcanic"), ("in space", "place", "space"), ("tennis court", "place", "court"), ("basketball court", "place", "court"), ("at night", "time", "night")):
        if phrase in joined:
            if phrase == "black and white":
                after = joined.split("black and white", 1)[1].split()
                if after and match_noun(after, 0)[0]:
                    continue   # rule: "a black and white cat" = colours of the cat, not a monochrome picture
            scene[key] = val
            trace.append("understand: phrase '%s' -> %s=%s" % (phrase, key, val))
            # remove only this occurrence of the phrase, not every copy of its words ("tennis ball on a tennis court")
            pw = phrase.split()
            for k_ in range(len(toks) - len(pw), -1, -1):
                if toks[k_:k_ + len(pw)] == pw:
                    toks = toks[:k_] + [w if w in ("the", "on", "in", "at", "of", "and", "a") else "_" for w in pw] + toks[k_ + len(pw):]
                    break
    jt = " " + " ".join(toks) + " "
    # rule: arrangement / camera / distance phrases
    for phrase, key, val in ((" facing each other ", "arrange", "facing"), (" looking at each other ", "arrange", "facing"),
                             (" on top of each other ", "arrange", "stack"), (" stacked ", "arrange", "stack"),
                             (" from above ", "camera", "high"), (" top view ", "camera", "high"), (" aerial view ", "camera", "high"),
                             (" bird s eye view ", "camera", "high"), (" aerial ", "camera", "high"), (" drone shot ", "camera", "high"), (" satellite ", "camera", "high"), (" birds eye view ", "camera", "high"), (" overhead ", "camera", "high"),
                             (" from below ", "camera", "low"), (" low angle ", "camera", "low"), (" worm s eye view ", "camera", "low"),
                             (" far away in the distance ", "distance", "far")):
        if phrase in jt:
            scene[key] = val
            trace.append("understand: '%s' -> %s=%s" % (phrase.strip(), key, val))
            jt = jt.replace(phrase, " ")
    toks = jt.split()
    for w in ("portrait", "closeup", "close", "headshot", "macro", "face"):
        if w in toks and (w != "close" or "up" in toks):
            scene["framing"] = "close"
            trace.append("understand: '%s' -> close-up framing" % w)
            toks = [t for t in toks if t not in (w, "up")] if w == "close" else [t for t in toks if t != w]
            break
    n = len(toks)
    for k_, t in enumerate(toks):
        # rule: "vintage car" / "retro radio": a tone-style word right before a noun is an adjective, not a style
        if t in ("vintage", "retro", "antique") and k_ + 1 < len(toks) and match_noun(toks, k_ + 1)[0]:
            continue
        # rule: style words that are also objects ("a pencil", "a crayon") are objects unless used as a medium
        if t in STYLES and (t,) in index() and not (k_ + 1 < len(toks) and toks[k_ + 1] in ("drawing", "drawings", "sketch", "art", "style", "painting", "illustration", "portrait")):
            continue
        if t in STYLES and not scene["style"]:
            scene["style"] = STYLES[t]
            trace.append("understand: style word '%s' -> %s" % (t, STYLES[t]))
    toks = [t for k_, t in enumerate(toks) if t != "_" and (t not in STYLES or (t in ("vintage", "retro", "antique") and k_ + 1 < len(toks) and match_noun(toks, k_ + 1)[0])
            or ((t,) in index() and not (k_ + 1 < len(toks) and toks[k_ + 1] in ("drawing", "drawings", "sketch", "art", "style", "painting", "illustration", "portrait"))))]
    n = len(toks)
    mods = {}
    pending_rel = None
    rel_subject = None
    group_start = 0
    last_noun_end = -1
    last_rel = None
    i, n = 0, len(toks)
    while i < n:
        t = toks[i]
        if scene["entities"] and last_noun_end == i:
            vm = next(((ph, r) for ph, r in VERB_RELATIONS if tuple(toks[i:i + len(ph)]) == ph), None)
            if vm:
                pending_rel, rel_subject = vm[1], len(scene["entities"]) - 1
                trace.append("understand: verb '%s' -> %s" % (" ".join(vm[0]), vm[1]))
                i += len(vm[0])
                continue
        # rule: hair colour words ("blonde hair", "a redhead", "grey-haired") go to the last person-like entity
        HAIR = {"blonde": "blonde", "blond": "blonde", "brunette": "brown", "redhead": "red", "ginger": "red",
                "auburn": "red", "silver": "gray", "gray": "gray", "grey": "gray", "white": "white", "black": "black",
                "brown": "brown", "red": "red", "pink": "pink", "blue": "blue", "purple": "purple", "green": "green"}
        if t in HAIR and ((i + 1 < n and toks[i + 1] in ("hair", "haired", "hairs") and not match_noun(toks, i + 1, fallback=False)[0])
                          or t in ("blonde", "blond", "brunette", "redhead", "ginger")):
            if scene["entities"] and last_noun_end <= i:
                scene["entities"][-1]["hair"] = HAIR[t]
                trace.append("understand: hair %s -> entity %d" % (HAIR[t], len(scene["entities"]) - 1))
            else:
                mods["hair"] = HAIR[t]
            i += 2 if (i + 1 < n and toks[i + 1] in ("hair", "haired", "hairs")) else 1
            if t in ("redhead",) and not (scene["entities"] and last_noun_end <= i - 1):
                pass
            continue
        # rule: "with a beard" / "bearded" / "with a long white beard" -> beard on the last person
        if t in ("beard", "bearded", "beards", "moustache", "mustache", "goatee") and scene["entities"]:
            long_ = "long" in toks[max(0, i - 3):i]
            scene["entities"][-1]["beard"] = "long" if long_ else "short"
            if pending_rel == "next_to" and rel_subject == len(scene["entities"]) - 1:
                pending_rel = None
            trace.append("understand: beard on entity %d" % (len(scene["entities"]) - 1))
            i += 1
            continue
        if t == "bearded":
            mods["beard"] = "short"
            i += 1
            continue
        # rule: emotion words become a facial expression on the next / last creature
        EMO = {"smiling": "happy", "happy": "happy", "laughing": "laughing", "grinning": "happy", "joyful": "happy",
               "cheerful": "happy", "angry": "angry", "furious": "angry", "mad": "angry", "grumpy": "angry",
               "sad": "sad", "unhappy": "sad", "crying": "crying", "sobbing": "crying", "weeping": "crying",
               "surprised": "surprised", "shocked": "surprised", "shouting": "shouting", "screaming": "shouting",
               "yelling": "shouting", "scared": "scared", "frightened": "scared", "afraid": "scared"}
        if t in EMO:
            if scene["entities"] and last_noun_end <= i and last_noun_end >= i - 1:
                scene["entities"][-1]["expression"] = EMO[t]
            else:
                mods["expression"] = EMO[t]
            trace.append("understand: expression %s" % EMO[t])
            i += 1
            continue
        # rule: "well" before an adjective is an adverb ("a well-dressed raccoon"), not a water well
        if t == "well" and i + 1 < n and toks[i + 1] in ("dressed", "lit", "known", "made", "kept", "fed", "groomed", "worn", "used", "built", "behaved"):
            i += 2
            continue
        # rule: "and one blue one" / "two green ones" = more of the last-named thing, in a new colour
        if t in ("one", "ones") and scene["entities"] and mods.get("color") and (i + 1 >= n or not match_noun(toks, i + 1)[0]):
            last = scene["entities"][-1]
            scene["entities"].append(dict(last, color=mods["color"], count=mods.get("count") or 1, color_explicit=True))
            trace.append("understand: '%s %s' -> another %s" % (mods["color"], t, last["concept"]))
            mods = {}
            i += 1
            continue
        # rule: negation ("no cars", "without a hat", "not a dog", "zero people") leaves that noun out
        if t in ("no", "without", "not", "zero", "never", "nor", "neither") and i + 1 < n:
            j = i + 1
            while j < n and (toks[j] in ("a", "an", "any", "the", "single") or toks[j] in COLORS or toks[j] in SIZES):
                j += 1
            nh, nl = match_noun(toks, j)
            if nh:
                scene.setdefault("negated", []).append(nh[0])
                trace.append("understand: negation -> no %s" % nh[0])
                i = j + nl
                continue
            i += 1
            continue
        # rule: material words ("wooden", "made of brick") give an entity a material
        from .materials import MATERIAL_WORDS
        if t == "made" and i + 2 < n and toks[i + 1] in ("of", "from", "out") and scene["entities"]:
            j = i + 2 if toks[i + 1] != "out" else i + 3
            while j < n and toks[j] in ("a", "an", "the", "some", "many", "lots"):
                j += 1
            mh_, ml_ = match_noun(toks, j)
            if j < n and toks[j] in ("water", "fire", "flames", "clouds", "smoke", "light", "sand", "leaves", "flowers") or (mh_ and not MATERIAL_WORDS.get(toks[j])):
                # rule: "made of water / pancakes / flowers": tint the subject with that stuff's colour, don't draw it separately
                stuff = {"water": "water", "fire": "fire", "flames": "fire", "clouds": "cloudstuff", "smoke": "cloudstuff",
                         "light": "neon", "sand": "sand", "leaves": "leafy", "flowers": "rainbow"}.get(toks[j])
                if stuff is None and mh_:
                    dc = CONCEPTS[mh_[0]].get("default_color") or (200, 150, 100)
                    stuff = "tint|%d,%d,%d" % tuple(int(v) for v in dc)
                scene["entities"][-1]["material"] = stuff
                trace.append("understand: 'made of %s' -> material %s" % (toks[j], stuff))
                i = j + max(1, ml_)
                continue
            if j < n and MATERIAL_WORDS.get(toks[j]):
                scene["entities"][-1]["material"] = MATERIAL_WORDS[toks[j]]
                trace.append("understand: 'made of %s' -> material %s" % (toks[j], MATERIAL_WORDS[toks[j]]))
                i = j + 1
                continue
        _mh, _ml = match_noun(toks, i, fallback=False)
        if MATERIAL_WORDS.get(t) and not (_mh and _ml >= 2) and t not in FLAVOR_COLORS and t not in ("gold", "golden", "silver") and i + 1 < n and (match_noun(toks, i + 1)[0] or toks[i + 1] in COLORS):
            mods["material"] = MATERIAL_WORDS[t]
            trace.append("understand: '%s' -> material %s" % (t, MATERIAL_WORDS[t]))
            i += 1
            continue
        # rule: quantity phrases ("a herd of", "a stack of") set the count of the next noun
        QUANT = {"herd": 4, "group": 3, "flock": 5, "pack": 4, "bunch": 4, "lot": 6, "lots": 6, "pile": 4, "stack": 3,
                 "row": 4, "crowd": 5, "family": 3, "pair": 2, "couple": 2, "dozen": 8, "handful": 3, "school": 5,
                 "swarm": 6, "line": 4, "set": 3, "number": 4, "collection": 4, "fleet": 4, "team": 4, "litter": 4}
        if t in ("family", "crowd", "team", "couple", "group") and i + 2 < n and toks[i + 1] == "of" and (toks[i + 2] in NUMBERS or toks[i + 2].isdigit()) \
                and "person" in CONCEPTS:
            # rule: "a family of four" = four people (the number belongs to the group, not to the next noun)
            cnt = NUMBERS.get(toks[i + 2]) or min(12, int(toks[i + 2]) if toks[i + 2].isdigit() else 3)
            scene["entities"].append({"concept": "person", "word": "person", "count": cnt, "color": None, "shade": 1.0,
                                      "size": 1.0, "pose": None, "facing": None, "color_explicit": False})
            trace.append("understand: '%s of %s' -> %d people" % (t, toks[i + 2], cnt))
            mods = {}
            i += 3
            last_noun_end = i
            continue
        if t in QUANT and i + 1 < n and toks[i + 1] == "of":
            nxt_hit, _ = match_noun(toks, i + 2)
            if not (t == "pair" and nxt_hit and nxt_hit[0] in ("skis", "sunglasses", "scissors", "shoe", "boot")):
                mods["count"] = QUANT[t]
                if t in ("stack", "pile"):
                    mods["stack"] = True
                trace.append("understand: '%s of' -> count %d" % (t, QUANT[t]))
            i += 2
            continue
        # rule: a pronoun after a relation points back at the previous other entity ("a dragon flying above it")
        if t in ("it", "them", "him", "her") and pending_rel is not None and rel_subject is not None and rel_subject > 0:
            scene["relations"].append((rel_subject, pending_rel, rel_subject - 1))
            trace.append("understand: pronoun '%s' -> entity %d" % (t, rel_subject - 1))
            pending_rel = None
            i += 1
            continue
        # rule: "with a ball stuck in it" / "a rhino in its flatbed": "in it" / "in its <part>" = inside the thing named before
        if t == "in" and i + 1 < n and toks[i + 1] in ("it", "its", "them", "their") and len(scene["entities"]) >= 2:
            a_, b_ = len(scene["entities"]) - 1, len(scene["entities"]) - 2
            scene["relations"].append((a_, "on", b_))
            trace.append("understand: 'in it' -> entity %d inside entity %d" % (a_, b_))
            i += 2
            if i < n and toks[i - 1] == "its" and not match_noun(toks, i)[0]:
                i += 1
            continue
        # rule: "on the left" / "on the right" / "in the middle" (no "of") pin the last entity to that side of the frame
        if t in ("on", "in", "at") and i + 2 < n + 1 and toks[i + 1:i + 2] == ["the"] and i + 2 < n and toks[i + 2] in ("left", "right", "middle", "center", "centre") \
                and not (i + 3 < n and toks[i + 3] == "of") and scene["entities"]:
            side = {"middle": "center", "centre": "center"}.get(toks[i + 2], toks[i + 2])
            scene["entities"][-1]["side"] = side
            trace.append("understand: '%s the %s' -> entity %d on the %s" % (t, toks[i + 2], len(scene["entities"]) - 1, side))
            i += 3
            continue
        # rule: "in the background" / "in the distance" / "far away" push back the entity named just before;
        # "in the foreground" brings it forward
        if t in ("in", "far") and scene["entities"] and (toks[i:i + 3] in (["in", "the", "background"], ["in", "the", "distance"]) or toks[i:i + 2] == ["far", "away"] or toks[i:i + 3] == ["in", "the", "foreground"]):
            fg = toks[i:i + 3] == ["in", "the", "foreground"]
            ln_ = 2 if toks[i] == "far" else 3
            if scene["entities"]:
                scene["entities"][-1]["depth"] = "near" if fg else "far"
                trace.append("understand: entity %d -> %s" % (len(scene["entities"]) - 1, "foreground" if fg else "background"))
            elif not fg:
                scene["distance"] = "far"
            i += ln_
            continue
        # rule: "on the wall" hangs the subject on the back wall
        if t == "on" and toks[i + 1:i + 3] in (["the", "wall"], ["a", "wall"]) and scene["entities"] and scene["entities"][-1]["concept"] != "wall":
            scene["entities"][-1]["wall"] = True
            if scene["place"] is None:
                scene["place"] = "room"
            trace.append("understand: 'on the wall' -> entity %d hangs on the wall" % (len(scene["entities"]) - 1))
            i += 3
            continue
        # rule: "the keys of a piano" / "the eye of Jupiter": a part of something = a close-up of that thing
        PART_WORDS = {"key", "keys", "eye", "eyes", "face", "wheel", "wheels", "petals", "petal", "leaf", "leaves", "door",
                      "roof", "wing", "wings", "tail", "head", "paw", "paws", "screen", "window", "windows", "handle",
                      "surface", "top", "inside", "interior", "detail", "details", "texture", "fur", "feathers", "scales"}
        if t == "of" and scene["entities"] and last_noun_end == i and scene["entities"][-1]["word"] in PART_WORDS and i + 1 < n:
            j = i + 1
            while j < n and toks[j] in ("a", "an", "the", "planet"):
                j += 1
            if j < n and match_noun(toks, j)[0]:
                gone = scene["entities"].pop()
                scene["framing"] = "close"
                trace.append("understand: '%s of ...' is a part -> close-up of the whole" % gone["word"])
                i = j
                continue
        # rule: "<container> of <contents>" is one object; contents give its colour ("a glass of red wine")
        if t == "of" and scene["entities"] and last_noun_end == i:
            j = i + 1
            col = None
            while j < n and (toks[j] in COLORS or toks[j] in COLOR_SHADES or toks[j] in ("hot", "cold", "fresh", "iced")):
                col = toks[j] if toks[j] in COLORS else col
                j += 1
            (h2, l2) = match_noun(toks, j)
            word2 = " ".join(toks[j:j + l2]) if h2 else (toks[j] if j < n else "")
            prev = scene["entities"][-1]
            if prev["concept"] not in ("person",) and (h2 or word2 in FLAVOR_COLORS or word2 in ("wine", "water", "coffee", "tea", "milk", "juice", "soup", "flowers", "fruit")):
                if prev.get("color") is None:
                    prev["color"] = col or FLAVOR_COLORS.get(word2) or ({"wine": "red"}.get(word2) if not col else col)
                trace.append("understand: '%s of %s' -> one %s" % (prev["word"], word2, prev["concept"]))
                i = j + max(1, l2)
                last_noun_end = i
                continue
        # nouns first, so "hot dog" beats "hot" and "dining table" beats "table" as a setting
        (hit, ln) = match_noun(toks, i)
        # rule: "diamond-shaped sign" / "heart shaped balloon": the noun before "shaped" only describes the next noun
        if hit and i + ln < n and toks[i + ln] in ("shaped", "shape", "like") and toks[i + ln] != "like":
            trace.append("understand: '%s-shaped' describes the next noun" % " ".join(toks[i:i + ln]))
            i += ln + 1
            continue
        # rule: parts named after "with" ("a fan with four blades", "a car with yellow wheels") describe the last thing
        PARTS = {"blade", "blades", "wheel", "wheels", "wing", "wings", "leg", "legs", "window", "windows", "door", "doors",
                 "eye", "eyes", "ear", "ears", "horn", "horns", "tail", "tails", "handle", "handles", "roof", "sail", "sails",
                 "petal", "petals", "button", "buttons", "tire", "tires", "rims", "keys", "strings", "spokes", "fins", "paws",
                 "teeth", "antlers", "feathers", "branches", "spikes", "scales"}
        if hit and toks[i] in PARTS and scene["entities"] and pending_rel == "next_to" and rel_subject == len(scene["entities"]) - 1:
            pending_rel = None
            trace.append("understand: '%s' are parts of entity %d, not new objects" % (toks[i], len(scene["entities"]) - 1))
            mods = {}
            i += ln
            continue
        # rule: "crane" near bird words is the bird
        if hit and toks[i] in ("crane", "cranes") and any(w in toks for w in ("flying", "bird", "birds", "lake", "pond", "wings", "marsh", "river")) and "stork" in CONCEPTS:
            hit = ("stork", None, toks[i] == "cranes")
        # rule: "tulip field" / "flower garden" / "pine forest": a noun right before a place word describes the place
        if hit and i + ln < n and toks[i + ln] in SETTINGS and SETTINGS[toks[i + ln]][0] == "place" and not match_noun(toks, i + ln, fallback=False)[0] \
                and not (hit[0] in ("windmill", "wind turbine", "cow", "sheep", "horse", "chicken", "pig", "tent", "house", "boat") and toks[i + ln] in ("farm", "field", "camp", "village", "harbor", "marina")):
            if hit[0] in ("flower",):
                scene["flower_field"] = mods.get("color") or hit[1] or "mixed"
            elif hit[0] in ("pine", "tree") and toks[i + ln] in ("forest", "woods"):
                pass
            trace.append("understand: '%s %s' -> describes the place" % (" ".join(toks[i:i + ln]), toks[i + ln]))
            mods = {k: v for k, v in mods.items() if k != "color"}
            i += ln
            continue
        # rule: a colour word that is also a noun ("orange") is a colour when another noun follows it
        if hit and ln == 1 and t in COLORS:
            nxt = i + 1
            while nxt < n and (toks[nxt] in SIZES or toks[nxt] in COLORS or toks[nxt] in COLOR_SHADES):
                nxt += 1
            if nxt < n and match_noun(toks, nxt)[0]:
                hit = None
        # rule: a noun directly followed by another noun modifies it ("chocolate ice cream", "apple tree"):
        # for foods it gives a flavour colour, otherwise it is dropped
        if hit and i + ln < n:
            nxt_hit, nln = match_noun(toks, i + ln)
            if nxt_hit and nxt_hit[0] == hit[0]:
                # rule: two nouns for the same thing in a row ("smiley face emoji", "planet jupiter") are one thing
                # keep the more specific word: "planet jupiter" -> "jupiter", "corgi puppy" -> "corgi"
                second = " ".join(toks[i + ln:i + ln + nln])
                if second == nxt_hit[0] or second in ("puppy", "pup", "kitten", "kitty", "baby", "cub", "puppies", "kittens"):
                    toks = toks[:i + ln] + toks[i + ln + nln:]
                else:
                    toks = toks[:i] + toks[i + ln:]
                n = len(toks)
                hit, ln = match_noun(toks, i)
                trace.append("understand: merged repeated noun for %s" % hit[0])
                nxt_hit = None
            if nxt_hit and nxt_hit[0] != hit[0] and not (nxt_hit[2] and not hit[2]):
                head = CONCEPTS[nxt_hit[0]]
                word = " ".join(toks[i:i + ln])
                if head["setting"] == "table" and word in FLAVOR_COLORS and "color" not in mods:
                    mods["color"] = FLAVOR_COLORS[word]
                trace.append("understand: '%s' modifies '%s'" % (word, " ".join(toks[i + ln:i + ln + nln])))
                i += ln
                continue
        if hit and not (t in SETTINGS and ln == 1 and scene["entities"] and pending_rel is None and toks[i - 1] in ("in", "at", "on", "the")):
            concept, implied_color, plural = hit
            # rule: "mouse" is the animal unless the prompt is about computers
            if concept == "computer mouse" and toks[i] in ("mouse", "mice") and "field mouse" in CONCEPTS and not any(
                    w in toks for w in ("computer", "keyboard", "laptop", "desk", "office", "pc", "monitor", "screen", "cursor", "click")):
                concept = "field mouse"
                trace.append("understand: 'mouse' without computer context -> field mouse")
            count = mods.get("count")
            GROUPS = {"family": 3, "crowd": 5, "couple": 2, "friends": 3, "group": 3, "herd": 4, "flock": 5,
                      "pack": 4, "team": 4, "families": 6, "crowds": 7}
            gw = " ".join(toks[i:i + ln])
            if gw in GROUPS and (count is None or count == 1):   # rule: group nouns imply a count ("a family" = 3)
                count = GROUPS[gw]
            if count is None:
                count = 2 if plural else 1
                if plural:
                    trace.append("understand: plural '%s' with no number -> 2" % " ".join(toks[i:i + ln]))
            color = mods.get("color") or implied_color
            color_explicit = bool(mods.get("color"))
            ent = {"concept": concept, "word": " ".join(toks[i:i + ln]), "count": count, "color": color,
                   "shade": mods.get("shade", 1.0), "size": mods.get("size", 1.0), "pose": mods.get("pose"),
                   "facing": None, "stack": mods.get("stack", False), "material": mods.get("material"),
                   "color2": mods.get("color2"), "pattern": mods.get("pattern"), "hair": mods.get("hair"), "beard": mods.get("beard"), "expression": mods.get("expression"),
                   "color_explicit": color_explicit}
            scene["entities"].append(ent)
            idx = len(scene["entities"]) - 1
            if not match_noun(toks, i, fallback=False)[0]:
                trace.append("understand: '%s' is not a concept -> drawn as nearest lookalike %s" % (ent["word"], concept))
            trace.append("understand: entity %d = %s x%d color=%s size=%.2f pose=%s" %
                         (idx, concept, count, color, ent["size"], ent["pose"]))
            if pending_rel is None and last_rel and last_rel[1] in ("wearing", "holding") and i >= 2 and "and" in toks[max(0, i - 4):i] \
                    and scene["relations"] and scene["relations"][-1][2] == idx - 1:
                # rule: "wearing a bowtie and a party hat" - the and-list continues the same relation
                scene["relations"].append((last_rel[0], last_rel[1], idx))
                trace.append("understand: '%s' also applies to entity %d" % (last_rel[1], idx))
            if pending_rel is not None:
                last_rel = (rel_subject, pending_rel)
                # rule: "a dog and a cat under a tree" -> the whole and-group before the relation gets it
                for k in range(group_start, rel_subject + 1):
                    scene["relations"].append((k, pending_rel, idx))
                    if k != rel_subject:
                        trace.append("understand: relation %s also applies to entity %d (and-group)" % (pending_rel, k))
                pending_rel = None
                group_start = idx + 1
            mods = {}
            i += ln
            last_noun_end = i
            continue
        matched = None
        for phrase, rel in RELATIONS:
            if tuple(toks[i:i + len(phrase)]) == phrase:
                matched = (phrase, rel)
                break
        if matched:
            phrase, rel = matched
            j = i + len(phrase)
            while j < n and toks[j] in ("the", "a", "an", "some", "middle"):
                j += 1
            # rule: "on the beach" / "in the snow" / "at night" are settings, not object relations
            if j < n and toks[j] in SETTINGS and not match_noun(toks, j)[0] and not (toks[j] == "moon" and phrase[0] != "on" and "full moon" in CONCEPTS):
                k, v = SETTINGS[toks[j]]
                scene[k] = v
                trace.append("understand: '%s %s' -> setting %s=%s" % (" ".join(phrase), toks[j], k, v))
                i = j + 1
                continue
            if rel in ("in", "at"):
                # "a cat in a box" style containment is treated as 'on' when the next word is an object
                if j < n and match_noun(toks, j)[0] and scene["entities"]:
                    pending_rel, rel_subject = "on", len(scene["entities"]) - 1
                    trace.append("understand: '%s <object>' -> on" % phrase[0])
                i += len(phrase)
                continue
            if scene["entities"]:
                pending_rel = rel
                rel_subject = len(scene["entities"]) - 1
                if phrase[0] in POSES and scene["entities"][-1].get("pose") is None:
                    scene["entities"][-1]["pose"] = POSES[phrase[0]]   # rule: "sleeping on" also sets the pose
                trace.append("understand: relation '%s' -> %s" % (" ".join(phrase), rel))
            i += len(phrase)
            continue
        if t == "and":
            i += 1
            continue
        if t in ("facing", "looking", "heading", "driving", "walking", "pointing", "turned", "flying", "swimming", "running") and i + 1 < n and toks[i + 1] in FACING and scene["entities"]:
            scene["entities"][-1]["facing"] = FACING[toks[i + 1]]
            trace.append("understand: facing %s -> entity %d" % (toks[i + 1], len(scene["entities"]) - 1))
            i += 2
            continue
        if t == "moon" and "full moon" in CONCEPTS and not any(e["concept"] in ("full moon", "crescent moon") for e in scene["entities"]) \
                and scene.get("place") != "moon" and i > 0 and toks[i - 1] in ("the", "a", "big", "giant", "huge", "bright", "red", "orange"):
            # rule: "a cow jumping over the moon" / "the moon with a smiling face": the moon is a thing in the sky
            if not any(w in toks for w in ("day", "daytime", "sunny", "noon", "afternoon", "morning")):
                scene["time"] = "night"
            scene["entities"].append({"concept": "full moon", "word": "moon", "count": 1, "color": mods.get("color"), "shade": 1.0,
                                      "size": 1.0, "pose": None, "facing": None, "color_explicit": bool(mods.get("color"))})
            if pending_rel is not None:
                scene["relations"].append((rel_subject, pending_rel, len(scene["entities"]) - 1))
                pending_rel = None
            mods = {}
            last_noun_end = i + 1
            i += 1
            continue
        if t in SETTINGS:
            k, v = SETTINGS[t]
            # rule: a generic place word ("landscape", "scenery", "room") never overrides a specific one
            if k == "place" and scene.get("place") and t in ("landscape", "scenery", "room", "outdoors", "outside", "inside", "indoors", "hills"):
                i += 1
                continue
            scene[k] = v
            trace.append("understand: '%s' -> setting %s=%s" % (t, k, v))
            i += 1
            continue
        if t.isdigit():
            v_ = int(t)
            if v_ > 20:   # rule: "a 2017 Ford", "a 1997 Corvette", "F 150": years and model numbers are not counts
                i += 1
                continue
            mods["count"] = max(1, min(12, v_))
            i += 1
            continue
        if t in NUMBERS:
            if t == "one" and mods.get("color") and scene["entities"]:
                pass   # handled by the "one blue one" rule above
            if t in ("a", "an") and mods.get("count"):
                i += 1
                continue
            mods["count"] = NUMBERS[t]
            i += 1
            continue
        if t in COLORS:
            # rule: "black and white cat" / "blue and red stripes" = two colours: the second becomes a pattern
            if i + 2 < n and toks[i + 1] == "and" and toks[i + 2] in COLORS and not mods.get("color"):
                mods["color"], mods["color2"] = t, toks[i + 2]
                trace.append("understand: two colours %s + %s" % (t, toks[i + 2]))
                i += 3
                continue
            mods["color"] = t
            i += 1
            continue
        PATTERNS = {"striped": "stripes", "stripes": "stripes", "stripy": "stripes", "spotted": "spots", "spots": "spots",
                    "dotted": "spots", "dots": "spots", "polka": "spots", "checkered": "checks", "checkerboard": "checks",
                    "checked": "checks", "plaid": "checks", "tartan": "checks", "chequered": "checks"}
        if t in PATTERNS:
            if scene["entities"] and last_noun_end <= i and not (i + 1 < n and match_noun(toks, i + 1)[0]):
                # rule: a pattern word after its noun ("a zebra with blue and red stripes") applies to that noun
                e = scene["entities"][-1]
                e["pattern"] = PATTERNS[t]
                if mods.get("color2"):
                    e["color"], e["color2"], e["color_explicit"] = mods["color"], mods["color2"], True
                elif mods.get("color") and e.get("color") != mods["color"]:
                    e["color2"] = mods["color"]
                if pending_rel == "next_to" and rel_subject == len(scene["entities"]) - 1:
                    pending_rel = None
                trace.append("understand: pattern %s on entity %d" % (PATTERNS[t], len(scene["entities"]) - 1))
                mods = {k: v for k, v in mods.items() if k not in ("color", "color2")}
            else:
                mods["pattern"] = PATTERNS[t]
            i += 1
            continue
        if t in COLOR_SHADES and i + 1 < n and toks[i + 1] in COLORS:
            mods["shade"] = COLOR_SHADES[t]
            i += 1
            continue
        if t in ("baby", "babies") and not (i + 1 < n and match_noun(toks, i + 1)[0]) and "person" in CONCEPTS:
            # rule: "baby" is a size word before a noun ("baby elephant") and a person on its own
            cnt = mods.get("count") or (2 if t == "babies" else 1)
            scene["entities"].append({"concept": "person", "word": "baby", "count": cnt, "color": mods.get("color"),
                                      "shade": 1.0, "size": 1.0, "pose": "sitting", "facing": None, "stack": False})
            trace.append("understand: '%s' alone -> a baby (person)" % t)
            if pending_rel is not None:
                scene["relations"].append((rel_subject, pending_rel, len(scene["entities"]) - 1))
                pending_rel = None
            mods = {}
            i += 1
            last_noun_end = i
            continue
        if t in SIZES:
            mods["size"] = SIZES[t]
            i += 1
            continue
        if t in POSES:
            if mods or not scene["entities"]:
                mods["pose"] = POSES[t]
            else:
                scene["entities"][-1]["pose"] = POSES[t]
            i += 1
            continue
        if t not in STOP and t not in NUMBERS and len(t) > 2:
            scene["unknown"].append(t)
        i += 1
    # rule: if two relations link the same pair both ways, the later one wins
    rels = scene["relations"]
    keep = []
    for k, (a, r, b) in enumerate(rels):
        if any((b2, a2) == (a, b) for a2, r2, b2 in rels[k + 1:]):
            trace.append("understand: dropped %s(%d,%d), a later relation links them the other way" % (r, a, b))
            continue
        keep.append((a, r, b))
    scene["relations"] = keep
    if scene["unknown"]:
        trace.append("understand: not drawn, unknown words: %s" % ", ".join(scene["unknown"]))
    return scene
