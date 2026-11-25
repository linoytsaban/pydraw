"""Visual rhetoric layer (pydraw/mood.py): detection, composition, overrides."""
from pydraw import mood
from pydraw.understanding import parse
from pydraw.variation import vary
import random


def scene_for(text):
    tr = []
    sc = parse(text, tr)
    vary(sc, tr, random.Random(13), 1.0)
    m = mood.apply(sc, text, tr)
    return sc, m, tr


def test_detects_moods():
    words = {w for w, *_ in mood.detect("a lonely lighthouse and an eerie abandoned house")}
    assert {"lonely", "eerie", "abandoned"} <= words


def test_negation_and_context():
    assert mood.detect("a not scary clown") == []
    assert mood.detect("a cold drink") == []                    # 'cold' describes the object
    assert mood.detect("a cold morning")[0][1] == "cold"        # 'cold' describes the setting
    assert mood.detect("a hot air balloon") == []


def test_wordnet_expansion():
    assert mood.lookup("loneliness")[0] == "lonely"
    assert mood.lookup("doleful")[0] == "sad"


def test_scene_choices():
    sc, m, _ = scene_for("a cozy cabin in the snow")
    assert sc["time"] == "night" and m["glow"] > .5
    sc, m, _ = scene_for("a lonely lighthouse")
    assert sc["entities"][0].get("side") in ("left", "right") and sc["vary"]["size_k"] < .8
    sc, m, _ = scene_for("a triumphant knight")
    assert sc.get("camera") == "low"


def test_prompt_overrides_mood():
    sc, m, _ = scene_for("a very spooky castle at noon")
    assert sc["time"] == "day"                                  # explicit time wins over the eerie night vote
    sc, m, _ = scene_for("a majestic eagle seen from above")
    assert sc.get("camera") == "high"


def test_neutral_prompts_untouched():
    sc, m, _ = scene_for("a photo of a dog")
    assert m is None and "mood" not in sc
