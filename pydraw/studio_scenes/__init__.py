"""Opt-in procedural scenes reached from the same plot(text) call as Studio.

Keep the directive out of the general parser. "Studio" otherwise becomes
an indoor setting and can steal a word from the object list.
"""

import re

from ..figure import knob

CUE = re.compile(
    r"^\s*(?:pydraw\s+)?studio(?P<hq>[ -]hq)?\s+"
    r"(?:scene|still[ -]life|landscape|wildlife|macro)\b[ :,-]*(?:(?:of|with)\s+)?",
    re.I,
)
PORTRAIT = re.compile(
    r"\b(?:portrait|headshot|selfie|people|woman|man|girl|boy|person|child|lady|human)\b", re.I
)


def request(text, style):
    """Split the directive from the words. Zero samples leaves Studio scenes off."""
    match = CUE.match(text)
    flag = style in ("studio", "studio-hq")
    active = flag or (bool(match) and knob("studio") != "0")
    if not active or PORTRAIT.search(text):
        return text, 0
    body = text[match.end() :] if match else text
    return body, 4 if style == "studio-hq" or (match and match["hq"]) else 1


def typed_prompt(text, samples):
    """Encode a renderer selected in a menu in an ordinary, pasteable prompt."""
    match = CUE.match(text)
    if match and (4 if match["hq"] else 1) == samples:
        return text
    prefix = "studio-hq" if samples == 4 else "studio"
    return prefix + " scene of " + (text[match.end() :] if match else text)


def recipe_code(recipe):
    return (
        "from pydraw import plot\n\n"
        f"image = plot({recipe['text']!r}, seed={recipe['seed']}, size={recipe['size']})\n"
        'image.save("scene.png")'
    )


def object_words(words):
    """Protect nouns before lighting phrases, e.g. 'two pears, window light'."""
    from ..figure.studio.photography import BACKDROP

    words = BACKDROP.sub(" ", words)
    words = re.sub(r"\b(?:bright |pale |deep )?\w+[ -]eye(?:d|s)\b", " ", words, flags=re.I)
    return re.sub(
        r"\b(?:window (?:light(?:ing)?|blinds)|(?:key |rim |soft )?light from (?:the )?(?:left|right))\b",
        " ",
        words,
        flags=re.I,
    )


def route(words, entities, *, astra=False):
    """Choose a supported composition. Never swallow an unrelated subject."""
    nouns = {obj["concept"] for obj in entities}
    if nouns <= {
        "car",
        "sign",
        "building",
        "skyscraper",
        "streetlight",
        "crescent moon",
        "full moon",
        "moon",
        "star",
    } and re.search(r"\b(?:city|street|downtown|neon|skyline)\b", words):
        if sum(o["count"] for o in entities if o["concept"] == "car") <= 1:
            from . import city

            return city
    sky = {"planet", "rocket", "full moon", "crescent moon", "star", "spiral galaxy", "mountain", "sun"}
    if nouns <= sky and (nouns & {"planet", "rocket"} or re.search(r"\bgas giant\b", words)):
        if (
            sum(o["count"] for o in entities if o["concept"] == "rocket") <= 1
            and sum(o["count"] for o in entities if o["concept"] == "planet") <= 2
        ):
            from . import cosmos

            return cosmos
    sea = {"octopus", "jellyfish"}
    if nouns & sea and all(
        k in sea | {"coral", "bubble", "rock", "seaweed"} or k.startswith("sim kind=reef:") for k in nouns
    ):
        n_oct = sum(o["count"] for o in entities if o["concept"] == "octopus")
        n_jelly = sum(o["count"] for o in entities if o["concept"] == "jellyfish")
        if n_oct <= 1 and n_jelly <= (2 if n_oct else 5):
            from . import ocean

            return ocean
    if "owl" in nouns and nouns <= {
        "owl",
        "full moon",
        "moon",
        "crescent moon",
        "tree",
        "pine",
        "branch",
        "star",
    }:
        if sum(e["count"] for e in entities if e["concept"] == "owl") == 1:
            from . import owl

            return owl
    animals = {"cat", "fox", "rabbit"}
    plants = {"full moon", "moon", "flower", "pine", "tree", "star", "leaf", "window", "potted plant"}
    if (
        nouns & animals
        and nouns <= animals | plants
        and sum(obj["count"] for obj in entities if obj["concept"] in animals) in ((1, 2) if astra else (1,))
    ):
        from . import wildlife

        return wildlife
    if "mushroom" in nouns and nouns <= plants | {"mushroom", "rock", "grass", "moss", "log"}:
        if sum(o["count"] for o in entities if o["concept"] == "mushroom") <= 6:
            from . import woodland

            return woodland
    table = {"apple", "orange", "pear", "lemon", "teapot", "cup", "coffee", "tea", "vase"}
    if "flower" in nouns and nouns <= {"flower", "bouquet", "leaf", "vase", "dining table", "window", "wall"}:
        if (
            sum(o["count"] for o in entities if o["concept"] == "flower") <= 7
            and sum(o["count"] for o in entities if o["concept"] == "vase") <= 1
        ):
            from . import flowers

            return flowers
    if nouns & table and nouns <= table | {"dining table", "window", "wall", "leaf"}:
        if sum(o["count"] for o in entities if o["concept"] in table) <= 6:
            from . import tabletop

            return tabletop
    surroundings = {
        "mountain",
        "pine",
        "tree",
        "full moon",
        "moon",
        "sun",
        "cloud",
        "star",
        "bird",
        "rock",
        "water",
    }
    castles = {"castle", "dragon"}
    rail = {"bridge", "train"}
    terrain = {"lighthouse", "boat", "house", "duck"} | castles | rail
    if nouns & castles and (nouns & terrain) - castles:
        return
    if nouns & rail and (nouns & terrain) - rail:
        return
    if nouns <= terrain | surroundings and (
        nouns & terrain or re.search(r"\b(?:mountains?|aurora|alps|lake|coast|seascape|ocean)\b", words)
    ):
        limits = {"boat": 4, "duck": 6}
        if any(
            sum(e["count"] for e in entities if e["concept"] == k) > limits.get(k, 1) for k in nouns & terrain
        ):
            return
        if {"house", "lighthouse"} <= nouns:
            return
        from . import landscape

        return landscape


def draw(words, full_text, scene, seed, size, samples, trace, *, astra=False):
    from ..canvas import Image

    words = " ".join(words.casefold().split())
    painter = route(words, scene["entities"], astra=astra)
    # WordNet may promote an adjective/noun combination to its own
    # concept or turn a descriptor into a separate noun. Only retry when
    # the normal route declined and the painter implements that detail.
    if painter is None and knob("studio_alias") != "0":
        aliases = {"snowy owl": "owl", "cabin": "house"}
        kinds = {e["concept"] for e in scene["entities"]}
        projected = []
        for item in scene["entities"]:
            kind = item["concept"]
            if kind == "ring" and "planet" in kinds and re.search(r"\bwith rings\b", words):
                continue
            if kind == "fern" and "mushroom" in kinds and re.search(r"\bferns\b", words):
                continue
            if kind.startswith("sim fx=steam:host=coffee:") and item["word"] == "mug of coffee":
                kind = "cup"
            projected.append(dict(item, concept=aliases.get(kind, kind)))
        painter = route(words, projected, astra=astra)
        if painter is not None:
            trace.append("studio scene: mapped dictionary variants to painter subjects")
            drawing_scene = dict(scene, entities=projected)
    else:
        drawing_scene = scene
    if painter is None:
        return
    from .drawing import Study, finish

    kind = painter.__name__.rsplit(".", 1)[-1]
    # A pixel study only needs a modest supersample of its final grid.
    work = min(size, 256) if astra else size
    study = Study(words, seed, work, samples, drawing_scene)
    if astra:
        study.size = size
        study.medium = "pixel"
        study.astra = True
    color = painter.render(study)
    pixels = finish(study, color)
    recipe = dict(text=typed_prompt(full_text, samples), seed=seed, size=size)
    if astra:
        recipe["text"] = full_text
    # The generic parser lacks some lighting, coat, and material terms.
    for i, line in enumerate(trace):
        if line.startswith("understand: not drawn, unknown words:"):
            trace[i] = line.replace("not drawn, unknown words:", "outside the general scene grammar:")
    scene["text"] = full_text
    scene["studio_scene"] = dict(
        kind=kind, medium=study.medium, seed=seed, samples=samples, recipe=recipe, **study.notes
    )
    trace.append(f"studio scene: {kind}, {study.medium}, seed {seed}, {samples} sample(s)")
    for key, value in study.notes.items():
        trace.append(f"studio scene: {key} = {value}")
    return Image(pixels, scene, trace, packed=True)
