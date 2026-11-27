"""Variation rules: vary what the prompt leaves open, never what it pins down.
Different seeds then give different breeds, times of day, settings, framings and colour moods for the same prompt."""

VARIANTS = {
    "dog": ["dog", "dog", "corgi", "husky", "dalmatian", "poodle", "beagle", "golden retriever", "dachshund", "bulldog", "terrier"],
    "cat": ["cat", "cat", "kitten", "siamese"],
    "tree": ["tree", "tree", "birch", "oak", "maple", "cherry blossom", "willow", "apple tree"],
    "house": ["house", "house", "cottage", "cabin"],
    "car": ["car", "car", "car", "sports car", "jeep", "convertible", "vintage car"],
    "flower": ["flower", "rose", "tulip", "daisy", "sunflower", "lily"],
    "bird": ["bird", "bird", "robin", "sparrow", "bluebird", "cardinal", "seagull"],
    "ball": ["ball", "soccer ball", "basketball", "beach ball", "tennis ball"],
    "horse": ["horse", "horse", "pony"],
    "boat": ["boat", "boat", "sailboat", "rowboat", "canoe"],
}
# objects whose colour is arbitrary in real life: an unnamed colour may vary per seed (not colour-checked)
VARY_COLOR = {
    "car": ["red", "blue", "white", "black", "silver", "green", "yellow", "orange"],
    "couch": ["blue", "red", "green", "gray", "brown", "yellow", "beige", "teal"],
    "chair": ["brown", "red", "blue", "green", "white", "black"],
    "bed": ["blue", "white", "red", "green", "pink", "yellow"],
    "umbrella": ["red", "blue", "yellow", "green", "purple", "black", "pink"],
    "ball": ["red", "blue", "yellow", "green", "orange", "white"],
    "cup": ["white", "red", "blue", "yellow", "green", "black"],
    "bicycle": ["red", "blue", "green", "yellow", "black", "orange", "white"],
    "motorcycle": ["red", "black", "blue", "silver", "orange"],
    "truck": ["red", "blue", "white", "green", "yellow", "orange"],
    "boat": ["red", "blue", "white", "green", "yellow"],
    "kite": ["red", "blue", "yellow", "green", "purple", "orange"],
    "balloon": ["red", "blue", "yellow", "green", "pink", "purple", "orange"],
    "backpack": ["red", "blue", "green", "yellow", "black", "purple"],
    "suitcase": ["red", "blue", "black", "green", "silver", "orange"],
    "vase": ["blue", "white", "red", "green", "yellow", "purple"],
    "bowl": ["white", "blue", "red", "green", "yellow"],
    "hat": ["red", "blue", "black", "brown", "green"],
    "tent": ["orange", "red", "blue", "green", "yellow"],
    "skateboard": ["red", "blue", "green", "yellow", "black", "orange"],
}
OUTDOOR = {"field", "park", "farm", "mountains", "forest", "beach", "snow", "desert", "savanna", "water", "street", "sky", "jungle"}


def _sk_on(name):
    from .skies import on
    return on(name)


def vary(scene, trace, rng, strength=1.0, off=None, light=False):
    """Decide the open choices up front (before layout) and record them in the scene.
    off: set of switches to disable (v variants, c colours, t time, s season, p place, f framing, m mood)."""
    from .skies import words as _sk_words
    _sk_words(scene, trace)   # wave 14 (skies): explicit light words pin the time before anything is varied
    if strength <= 0:
        return
    import os
    off = set(off or ()) | set(os.environ.get("PYDRAW_VARYOFF", "").split(","))   # dev-only ablation: v,c,t,s,p,f,m
    said = " ".join(trace)
    explicit_time = "time=" in said
    explicit_place = "place=" in said or scene.get("place") is not None
    explicit_season = "season=" in said
    v = {}
    # rule: variants for generic nouns with no colour / variant word ("a dog" may be a corgi on another seed)
    for e in scene["entities"]:
        opts = VARIANTS.get(e["concept"])
        color_ok = e["concept"] in ("car", "house", "boat", "ball", "flower")   # variants whose look doesn't fight a named colour
        if "v" not in off and opts and e["word"] in (e["concept"], e["concept"] + "s") and (not e.get("color") or color_ok) and not e.get("material") and rng.random() < .7 * strength:
            w = rng.choice(opts)
            if w != e["concept"]:
                e["word"] = w
                trace.append("vary: %s drawn as %s" % (e["concept"], w))
    for e in scene["entities"]:
        opts = VARY_COLOR.get(e["concept"])
        if "c" not in off and opts and not e.get("color") and not e.get("material") and rng.random() < .75 * strength:
            e["color"] = rng.choice(opts)
            e["color_explicit"] = False
            trace.append("vary: %s coloured %s" % (e["concept"], e["color"]))
    # rule: if the prompt names a colour, lighting stays neutral daylight (golden hour and colour moods tint named colours)
    named_colour = any(e.get("color") and e.get("color_explicit", True) for e in scene["entities"])
    # rule: time of day, only if the prompt names none (mostly day, sometimes golden hour)
    if "t" not in off and not named_colour and not explicit_time and scene.get("style") not in ("neon", "silhouette") and rng.random() < .25 * strength \
            and not (scene.get("weather") and _sk_on("sk_prec")):   # wave 14 (skies): a named storm / rain / fog keeps its own light
        v["time"] = "sunset"
    # rule (night pixel2, barelight; pixel only): a prompt that names no time, weather, place or colour gets its light
    # from a pleasant set - noon, golden hour, misty dawn, moonlit night - instead of noon three times in four
    if light and "t" not in off and not named_colour and not explicit_time and not explicit_place and not scene.get("weather") \
            and not scene.get("style") and strength > 0:
        from .pixelcraft import on as _pc_on
        if _pc_on("atmos") and _pc_on("barelight"):
            r = rng.random()
            if r < .14:
                v["time"] = "night"
            elif r < .26:
                v["time"] = "sunset"
                scene["_dawn"] = True
            elif r < .4:
                v["time"] = "sunset"
            elif r < .52:
                v.pop("time", None)
    # rule: season, only outdoors and only if unnamed
    if "s" not in off and not explicit_season and rng.random() < .15 * strength and not scene.get("_sk_summer"):
        v["season"] = "autumn"
    # rule: setting variant for an unnamed outdoor place (decided after the layout picks "field")
    if "p" not in off and not explicit_place:
        r = rng.random()
        v["field_variant"] = "park" if r < .2 * strength else "farm" if r < .3 * strength else "mountains" if r < .42 * strength else None
    # rule: composition jitter: subject size, horizon height, colour mood
    v["size_k"] = 1 + rng.uniform(-.12, .14) * strength * ("f" not in off)
    v["horizon_dy"] = rng.uniform(-.04, .04) * strength * ("f" not in off)
    r = rng.random()
    v["mood"] = "neutral" if (named_colour or "m" in off) else "warm" if r < .2 * strength else "cool" if r < .33 * strength else "vivid" if r < .46 * strength else "neutral"
    scene["vary"] = v
    if v.get("time"):
        scene["time"] = v["time"]
    if v.get("season"):
        scene["season"] = v["season"]
    trace.append("vary: %s" % ", ".join("%s=%s" % (k, (round(x, 2) if isinstance(x, float) else x)) for k, x in v.items() if x is not None))
