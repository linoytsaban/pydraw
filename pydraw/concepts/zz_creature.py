"""wave 15 (animals lane): quadrupeds drawn from the creature rig (pydraw/rig/creature.py) instead of the per-concept
side-view sprites. Knob crig (PYDRAW_EXP crig=0 = the old drawers everywhere); per species crig_<name>=0. Loaded last
(registry imports concept modules alphabetically), it wraps the registered drawers of the species the rig covers and
falls back to the old drawer for anything it does not handle (characters, clothes, held props, unknown poses)."""
import os
from ..registry import CONCEPTS


def _on(name, default="1"):
    ev = dict(kv.split("=") for kv in os.environ.get("PYDRAW_EXP", "").split(",") if "=" in kv)
    return ev.get(name, default) != "0"


# concepts the rig covers (the species table maps breed words inside them)
COVER = ("horse", "dog", "cat", "fox", "wolf", "deer", "cow", "bear", "rabbit", "donkey", "polar bear")
BIRDS = ("bird", "owl", "eagle", "duck", "goose", "swan", "chicken")
FISH = ("fish",)


# words that make the creature something else (a toy, a statue, a baby bird the rig has no proportions for)
NOT_RIG = ("rubber", "toy", "plush", "stuffed", "teddy", "statue", "origami", "cartoon", "robot", "wooden", "paper",
           "cygnet", "owlet", "lego", "inflatable", "balloon", "cookie", "cake")


def _skip(inst):
    w = (getattr(inst, "word", "") or "").lower()
    return any(k in w for k in NOT_RIG) or getattr(inst, "material", None) is not None


# critic7 20:29: horse, cat and dog stay on the old drawers until the rig beats them (crig_horse=1 etc. turns it on)
DEFAULT_OFF = {"horse", "cat", "dog"}
FAMILY = {"pony": "horse", "donkey": "horse", "puppy": "dog", "retriever": "dog", "labrador": "dog", "husky": "dog",
          "beagle": "dog", "dalmatian": "dog", "dachshund": "dog", "corgi": "dog", "greyhound": "dog", "terrier": "dog",
          "kitten": "cat", "siamese": "cat", "tuxedo": "cat"}


def _species_on(name):
    fam = FAMILY.get(name, name)
    return _on("crig_" + fam.replace(" ", "_"), "0" if fam in DEFAULT_OFF else "1")


def _wrap(old, concept):
    def draw(cv, ctx, inst):
        if _on("crig") and _species_on(concept) and not getattr(inst, "holding", None) \
                and not _skip(inst) \
                and not (getattr(inst, "attrs", None) or {}).get("char"):
            from ..rig import creature, bird, fish
            try:
                fn = bird.draw if concept in BIRDS else fish.draw if concept in FISH else creature.draw
                if fn(cv, ctx, inst):
                    return
            except Exception:
                if os.environ.get("PYDRAW_RIG_DEBUG"):
                    raise
        return old(cv, ctx, inst)
    draw.__wrapped__ = old
    return draw


def rig_draw(cv, ctx, inst):
    """an open-vocabulary creature (pydraw/open_vocab.py): the rig draws it when its species table knows the word"""
    if not _on("crig") or getattr(inst, "holding", None) or (getattr(inst, "attrs", None) or {}).get("char") \
            or _skip(inst):
        return False
    from ..rig import creature, bird, species
    w = getattr(inst, "word", "") or inst.concept
    try:
        from ..rig import fish as _fish
        if any(k in w.split() for k in _fish.SYN) and _on("crig_fish"):
            return _fish.draw(cv, ctx, inst)
        if bird.lookup(None, w) and _on("crig_bird"):
            return bird.draw(cv, ctx, inst)
        if species.lookup(None, w) in species.H and _species_on(species.lookup(None, w)):
            return creature.draw(cv, ctx, inst)
    except Exception:
        if os.environ.get("PYDRAW_RIG_DEBUG"):
            raise
    return False


for _c in COVER + BIRDS + FISH:
    if _c in CONCEPTS and not hasattr(CONCEPTS[_c]["draw"], "__wrapped__"):
        CONCEPTS[_c]["draw"] = _wrap(CONCEPTS[_c]["draw"], _c)
