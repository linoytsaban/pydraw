"""Opt-in direction for plain pixel prompts, building on Figure and Studio.

Respect explicit media and keep verbs that need the whole body on the scene
path. Never change the input scene when declining a shot.
"""
import re

from .figure import knob, portrait_framing
from . import studio_scenes


def enabled():
    return knob("astra", "0") == "1"


# A face study can show age, clothing and expression, but cannot establish
# contact, posture, or a relationship with another character.
ACTION = re.compile(
    r"\b(?:full[- ](?:body|length)|head to toe|standing|walking|running|jumping|sitting|"
    r"holding|carrying|riding|lying|dancing|kneeling|playing|reading|painting|"
    r"waving|pointing|flying|reaching|swimming|feeding|fishing|working|building)\b"
)
FEATURE = re.compile(r"\b(?:hair|eyes|glasses|beard|bearded|smiling|freckles|freckled|"
                     r"shirt|dress|jacket|coat|raincoat|sweater|blouse|hoodie|scarf)\b")
ANIMALS = {"cat", "fox", "rabbit"}


def portrait(words, scene, seed, size, trace):
    people = [e for e in scene["entities"] if e["concept"] == "person"]
    if len(people) != 1 or people[0]["count"] != 1 or people[0].get("pose"):
        return
    if ACTION.search(words) or any(e["concept"] not in {"person", "sunglasses"}
                                   for e in scene["entities"]):
        return
    framing = portrait_framing(words, scene)
    if not framing:
        if scene.get("place") or not FEATURE.search(words):
            return
        framing = "portrait"
    from .figure.astra_pixel import portrait as draw_portrait
    rgb, fig = draw_portrait(words, scene, seed, size)
    from .canvas import Image
    scene["astra"] = dict(kind="portrait", framing=framing, hair=fig.person.hair_color,
                          garment=fig.person.cloth_color, glasses=fig.person.glasses,
                          expression=fig.person.expression)
    trace.append(f"astra: one-person pixel {framing}")
    return Image(rgb, scene, trace, packed=True)


def direct(text, scene, seed, size, trace):
    words = " ".join(text.casefold().split())
    if scene.get("art") or scene.get("style") not in (None, "pixel"):
        return
    if scene.get("frame") or re.search(r"\b(?:studio|postcard|poster|logo|caption|text|sign saying)\b", words):
        return
    entities = scene["entities"]
    nouns = {e["concept"] for e in entities}
    if "person" in nouns:
        return portrait(words, scene, seed, size, trace)
    if knob("studio", "1") == "0":
        return
    # Leave motion, interactions and unsupported props to the articulated rig.
    if nouns & (ANIMALS | {"owl", "snowy owl"}) and ACTION.search(words):
        return
    if re.search(r"\b(?:waterfall|river|village|road|rainbow|farm|valley floor)\b", words):
        return
    if "vase" in nouns and "flower" not in nouns and re.search(
            r"\b(?:roses?|tulips?|flowers?|sunflowers?|daisies|lilies)\b", words):
        return
    # WordNet can give a breed its own concept. Keep the original parsed
    # entity for downstream callers and only alias it for the painter.
    alias = {"snowy owl": "owl", "tablecloth": "dining table"}
    study = dict(scene, entities=[dict(e, concept=alias.get(e["concept"], e["concept"])) for e in entities])
    words = re.sub(r"\bwindow[ -]?sill\b", "window", words)
    result = studio_scenes.draw(words, text, study, seed, size, 1, trace, astra=True)
    if result is not None:
        scene["studio_scene"] = study["studio_scene"]
        scene["astra"] = dict(kind=study["studio_scene"]["kind"])
        result.scene = scene
        trace.append("astra: composited pixel study")
        return result
