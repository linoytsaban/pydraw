"""Understanding rules: text -> scene graph (entities with count/colour/size/facing, relations, setting)."""
import re

NUMBERS = {"a": 1, "an": 1, "one": 1, "single": 1, "two": 2, "pair": 2, "couple": 2, "three": 3,
           "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "few": 3, "several": 4, "some": 3, "many": 6}

COLORS = {"red": (200, 45, 45), "blue": (55, 95, 205), "green": (60, 150, 60), "yellow": (238, 200, 50),
          "orange": (238, 130, 40), "purple": (135, 65, 175), "violet": (135, 65, 175), "pink": (238, 140, 175),
          "black": (40, 38, 40), "white": (236, 234, 230), "brown": (150, 95, 50), "gray": (130, 130, 136),
          "grey": (130, 130, 136), "golden": (215, 165, 80), "gold": (215, 165, 80), "silver": (185, 190, 198),
          "tan": (200, 160, 110), "cream": (240, 225, 200), "teal": (40, 150, 150), "turquoise": (60, 190, 190)}

SIZES = {"tiny": .6, "small": .8, "little": .8, "baby": .7, "big": 1.25, "large": 1.25, "huge": 1.5, "giant": 1.6, "tall": 1.3}

# noun -> (concept, implied colour or None)
NOUNS = {
    "dog": ("dog", None), "puppy": ("dog", None), "pup": ("dog", None), "doggy": ("dog", None), "hound": ("dog", None),
    "labrador": ("dog", "golden"), "retriever": ("dog", "golden"), "dalmatian": ("dog", "white"),
    "cat": ("cat", None), "kitten": ("cat", None), "kitty": ("cat", None), "tabby": ("cat", "orange"),
    "bird": ("bird", None), "sparrow": ("bird", "brown"), "robin": ("bird", "brown"), "parrot": ("bird", "green"),
    "bluebird": ("bird", "blue"), "canary": ("bird", "yellow"), "crow": ("bird", "black"),
    "tree": ("tree", None), "oak": ("tree", None), "pine": ("pine", None), "fir": ("pine", None),
    "house": ("house", None), "home": ("house", None), "cottage": ("house", None), "cabin": ("house", "brown"),
    "car": ("car", None), "automobile": ("car", None), "taxi": ("car", "yellow"), "cab": ("car", "yellow"),
    "ball": ("ball", None), "beachball": ("ball", None),
    "flower": ("flower", None), "rose": ("flower", "red"), "tulip": ("flower", None),
    "daisy": ("flower", "white"), "sunflower": ("flower", "yellow"),
}
IRREGULAR = {"puppies": "puppy", "kitties": "kitty", "daisies": "daisy", "trees": "tree", "houses": "house",
             "taxis": "taxi", "cabs": "cab", "pines": "pine", "firs": "fir", "oaks": "oak", "homes": "home"}

# relation phrases, longest first (tokens)
RELATIONS = [
    (("to", "the", "left", "of"), "left_of"), (("on", "the", "left", "of"), "left_of"), (("left", "of"), "left_of"),
    (("to", "the", "right", "of"), "right_of"), (("on", "the", "right", "of"), "right_of"), (("right", "of"), "right_of"),
    (("in", "front", "of"), "in_front_of"), (("on", "top", "of"), "on"), (("next", "to"), "next_to"),
    (("beside",), "next_to"), (("near",), "next_to"), (("by",), "next_to"), (("with",), "next_to"),
    (("under",), "under"), (("underneath",), "under"), (("below",), "under"), (("beneath",), "under"),
    (("behind",), "behind"), (("on",), "on"), (("atop",), "on"), (("above",), "above"), (("over",), "above"),
    (("in",), "in"), (("at",), "at"),
]

SETTINGS = {
    "night": ("time", "night"), "nighttime": ("time", "night"), "midnight": ("time", "night"), "moon": ("time", "night"),
    "moonlight": ("time", "night"), "starry": ("time", "night"), "stars": ("time", "night"),
    "sunset": ("time", "sunset"), "dusk": ("time", "sunset"), "sunrise": ("time", "sunset"), "dawn": ("time", "sunset"),
    "evening": ("time", "sunset"), "day": ("time", "day"), "daytime": ("time", "day"), "sunny": ("time", "day"), "sun": ("time", "day"),
    "beach": ("place", "beach"), "sea": ("place", "beach"), "ocean": ("place", "beach"), "seaside": ("place", "beach"), "shore": ("place", "beach"),
    "snow": ("place", "snow"), "snowy": ("place", "snow"), "winter": ("place", "snow"),
    "field": ("place", "field"), "meadow": ("place", "field"), "park": ("place", "field"), "grass": ("place", "field"),
    "garden": ("place", "field"), "yard": ("place", "field"),
    "autumn": ("season", "autumn"), "fall": ("season", "autumn"),
}

POSES = {"flying": "flying", "sitting": "sitting", "running": "running", "sleeping": "sleeping", "perched": "perched", "standing": "standing"}
FACING = {"left": "left", "right": "right"}
STOP = {"the", "of", "and", "is", "are", "its", "it", "their", "there", "picture", "photo", "image", "drawing",
        "painting", "illustration", "showing", "scene", "view", "together", "next", "each", "other", "very", "cute",
        "happy", "lovely", "beautiful", "nice", "front", "top", "to", "facing", "looking", "toward", "towards"}
TYPOS = {"dgo": "dog", "dogg": "dog", "cta": "cat", "hous": "house", "tre": "tree", "flwoer": "flower", "brid": "bird", "grey": "grey"}


def singular(w):
    if w in NOUNS:
        return w
    if w in IRREGULAR:
        return IRREGULAR[w]
    for suf, rep in (("ies", "y"), ("es", ""), ("s", "")):
        if w.endswith(suf) and w[: -len(suf)] + rep in NOUNS:
            return w[: -len(suf)] + rep
    return None


def parse(text, trace):
    raw = text
    text = text.lower().replace("-", " ")
    toks = re.findall(r"[a-z]+|\d+", text)
    toks = [TYPOS.get(t, t) for t in toks]
    trace.append("understand: tokens=%s" % " ".join(toks))
    scene = {"text": raw, "entities": [], "relations": [], "time": "day", "place": "field", "season": None, "unknown": []}
    mods = {}
    pending_rel = None
    rel_subject = None
    i, n = 0, len(toks)
    while i < n:
        t = toks[i]
        # relation phrase?
        matched = None
        for phrase, rel in RELATIONS:
            if tuple(toks[i:i + len(phrase)]) == phrase:
                matched = (phrase, rel)
                break
        if matched:
            phrase, rel = matched
            j = i + len(phrase)
            while j < n and toks[j] in ("the", "a", "an", "some"):
                j += 1
            # rule: "on the beach" / "in the snow" / "at night" are settings, not object relations
            if j < n and toks[j] in SETTINGS:
                k, v = SETTINGS[toks[j]]
                scene[k] = v
                trace.append("understand: '%s %s' -> setting %s=%s" % (" ".join(phrase), toks[j], k, v))
                i = j + 1
                continue
            if rel in ("in", "at"):
                i += len(phrase)
                continue
            if scene["entities"]:
                pending_rel = rel
                rel_subject = len(scene["entities"]) - 1
                # rule: "a dog and a cat next to a tree" -> relation subject is the whole and-group
                trace.append("understand: relation '%s' -> %s" % (" ".join(phrase), rel))
            i += len(phrase)
            continue
        if t == "facing" or t == "looking":
            if i + 1 < n and toks[i + 1] in FACING and scene["entities"]:
                scene["entities"][-1]["facing"] = FACING[toks[i + 1]]
                trace.append("understand: facing %s -> entity %d" % (toks[i + 1], len(scene["entities"]) - 1))
                i += 2
                continue
        if t in SETTINGS and not singular(t):
            k, v = SETTINGS[t]
            if t == "sun" and scene["time"] != "day":
                pass
            else:
                scene[k] = v
                trace.append("understand: '%s' -> setting %s=%s" % (t, k, v))
            i += 1
            continue
        if t.isdigit():
            mods["count"] = max(1, min(8, int(t)))
            i += 1
            continue
        if t in NUMBERS:
            mods["count"] = NUMBERS[t]
            i += 1
            continue
        if t in COLORS:
            mods["color"] = t
            i += 1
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
        s = singular(t)
        # rule: compound nouns ("pine tree", "oak trees", "beach ball") name one thing, not two
        if s in ("tree", "ball") and i > 0 and scene["entities"] and scene["entities"][-1]["word"] in ("pine", "pines", "fir", "firs", "oak", "oaks") and toks[i - 1] == scene["entities"][-1]["word"]:
            if t.endswith("s") and scene["entities"][-1]["count"] == 1 and "count" not in scene["entities"][-1].get("_mods", {}):
                pass
            trace.append("understand: compound '%s %s' -> one %s" % (toks[i - 1], t, scene["entities"][-1]["concept"]))
            i += 1
            continue
        if t == "christmas" and i + 1 < n and singular(toks[i + 1]) == "tree":
            toks[i + 1] = "pine"
            i += 1
            continue
        if t == "beach" and i + 1 < n and singular(toks[i + 1]) == "ball":
            i += 1
            continue
        if s:
            concept, implied_color = NOUNS[s]
            plural = (s != t)
            count = mods.get("count")
            if count is None:
                count = 2 if plural else 1
                if plural:
                    trace.append("understand: plural '%s' with no number -> 2" % t)
            color = mods.get("color") or implied_color
            ent = {"concept": concept, "word": t, "count": count, "color": color,
                   "size": mods.get("size", 1.0), "pose": mods.get("pose"), "facing": None}
            scene["entities"].append(ent)
            idx = len(scene["entities"]) - 1
            trace.append("understand: entity %d = %s x%d color=%s size=%.2f pose=%s" %
                         (idx, concept, count, color, ent["size"], ent["pose"]))
            if pending_rel is not None:
                # subject = entities after the last relation target, i.e. the and-group before the relation
                scene["relations"].append((rel_subject, pending_rel, idx))
                pending_rel = None
            mods = {}
            i += 1
            continue
        if t not in STOP and t not in NUMBERS and len(t) > 2:
            scene["unknown"].append(t)
        i += 1
    # rule: "a dog and a cat under a tree" -> every entity in the and-group gets the relation
    expanded = []
    for subj, rel, obj in scene["relations"]:
        expanded.append((subj, rel, obj))
        k = subj - 1
        while k >= 0 and not any(s == k or o == k for s, _, o in scene["relations"]) and k != obj:
            expanded.append((k, rel, obj))
            trace.append("understand: relation %s also applies to entity %d (and-group)" % (rel, k))
            k -= 1
    scene["relations"] = expanded
    if scene["unknown"]:
        trace.append("understand: not drawn, unknown words: %s" % ", ".join(scene["unknown"]))
    return scene
