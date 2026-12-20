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
COVER = ("horse", "dog", "cat", "fox", "wolf", "deer", "cow", "bear", "rabbit", "donkey", "polar bear", "lion", "tiger")
BIRDS = ("bird", "owl", "eagle", "duck", "goose", "swan", "chicken")
FISH = ("fish",)


# words that make the creature something else (a toy, a statue, a baby bird the rig has no proportions for)
NOT_RIG = ("rubber", "toy", "plush", "stuffed", "teddy", "statue", "origami", "cartoon", "robot", "wooden", "paper",
           "cygnet", "owlet", "lego", "inflatable", "balloon", "cookie", "cake")


def _skip(inst):
    w = (getattr(inst, "word", "") or "").lower()
    return any(k in w for k in NOT_RIG) or getattr(inst, "material", None) is not None


# critic7 20:29: horse, cat and dog stay on the old drawers until the rig beats them (crig_horse=1 etc. turns it on)
# lead (critic8 17:09): the dog rig is on (rotary gallop, heavier dogs); horse and cat stay on the old drawers
# critic8 18:19 (wave 16): the horse rig is ON too (gallop reads as galloping, heavier and better built; grazing better)
DEFAULT_OFF = {"cat", "lion", "tiger"}     # (lion / tiger: wave 16 tetrapod - head close-ups only)
FAMILY = {"pony": "horse", "donkey": "horse", "puppy": "dog", "retriever": "dog", "labrador": "dog", "husky": "dog",
          "beagle": "dog", "dalmatian": "dog", "dachshund": "dog", "corgi": "dog", "greyhound": "dog", "terrier": "dog",
          "kitten": "cat", "siamese": "cat", "tuxedo": "cat", "lioness": "lion"}


# for those three the rig still draws the VERBS the old drawers cannot (the pose did not match the verb): rearing,
# standing up, grazing / drinking, sitting (dogs), lying, lying on the side, sleeping, howling (knob crig_verbs)
VERB_POSES = {"horse": {"rear", "lie", "lie_sleep", "side"},      # (critic7 20:59: the old grazing horse is nicer)
              "dog": {"sit", "lie", "side", "curl", "howl", "graze", "upright"},
              "cat": {"curl", "lie", "side", "graze"},
              "lion": {"portrait"}, "tiger": {"portrait"}}     # never a real pose: only the head close-up reaches the rig


def _species_on(name):
    fam = FAMILY.get(name, name)
    return _on("crig_" + fam.replace(" ", "_"), "0" if fam in DEFAULT_OFF else "1")


def _only(name):
    """None = every pose; else the set of poses the rig draws for a default-off family"""
    fam = FAMILY.get(name, name)
    if fam in DEFAULT_OFF and not _species_on(fam) and _on("crig_verbs"):
        return VERB_POSES.get(fam, set())
    return None


def _c2d(cv, ctx, inst):
    """wave 20 (quad / bird lanes, knob c2d, default OFF): the 2D-first drawers in pydraw/creature2d/ go first"""
    # Keep the old attachment points for scenes involving multiple actors.
    scene = getattr(ctx, "scene", None) or {}
    solo = _on("astra", "0") and len(scene.get("entities", ())) == 1
    if not _on("c2d", "1" if solo else "0") or getattr(inst, "holding", None) or _skip(inst) \
            or (getattr(inst, "attrs", None) or {}).get("char") and not _c2d_sit(ctx, inst):
        return False
    from .. import creature2d
    return creature2d.draw(cv, ctx, inst)


def _c2d_sit(ctx, inst):
    """'a fox sitting' parses as the chibi sit character (attrs char=sit, no clothes): the 2D drawer sits it instead"""
    at = getattr(inst, "attrs", None) or {}
    if at.get("char") != "sit" or at.get("chibi") or at.get("wear") or at.get("clothes"):
        return False
    sc = getattr(ctx, "scene", None) or {}
    t = " %s " % (sc.get("text", "") if isinstance(sc, dict) else "").lower()
    return " sit" in t or " seated" in t


def _wrap(old, concept):
    def draw(cv, ctx, inst):
        if _c2d(cv, ctx, inst):
            return
        if _on("crig") and (_species_on(concept) or _only(concept)) and not getattr(inst, "holding", None) \
                and not _skip(inst) \
                and not (getattr(inst, "attrs", None) or {}).get("char"):
            from ..rig import creature, bird, fish
            try:
                if concept in BIRDS:
                    ok = bird.draw(cv, ctx, inst)
                elif concept in FISH:
                    ok = fish.draw(cv, ctx, inst)
                else:
                    ok = creature.draw(cv, ctx, inst, only_poses=_only(concept))
                if ok:
                    return
            except Exception:
                if os.environ.get("PYDRAW_RIG_DEBUG"):
                    raise
        return old(cv, ctx, inst)
    draw.__wrapped__ = old
    return draw


def rig_draw(cv, ctx, inst):
    """an open-vocabulary creature (pydraw/open_vocab.py): the rig draws it when its species table knows the word"""
    if _c2d(cv, ctx, inst):
        return True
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
        nm = species.lookup(None, w)
        if nm in species.H and (_species_on(nm) or _only(nm)):
            return creature.draw(cv, ctx, inst, only_poses=_only(nm))
    except Exception:
        if os.environ.get("PYDRAW_RIG_DEBUG"):
            raise
    return False


for _c in COVER + BIRDS + FISH:
    if _c in CONCEPTS and not hasattr(CONCEPTS[_c]["draw"], "__wrapped__"):
        CONCEPTS[_c]["draw"] = _wrap(CONCEPTS[_c]["draw"], _c)


def _wrap2d(old, concept):
    """wave 20: concepts the rig never covered (sheep, goat, pig, zebra, ...) - only the 2D drawer, then the old one"""
    def draw(cv, ctx, inst):
        if _c2d(cv, ctx, inst):
            return
        return old(cv, ctx, inst)
    draw.__wrapped__ = old
    return draw


try:
    from ..creature2d.canon import CONCEPTS as _C2D
except Exception:
    _C2D = ()
try:   # the bird lane's extra concepts (stork, flamingo, penguin): the list lives in its own file
    from ..creature2d.bird import WRAP as _C2B
    _C2D = tuple(_C2D) + tuple(_C2B)
except Exception:
    pass
for _c in _C2D:
    if _c in CONCEPTS and not hasattr(CONCEPTS[_c]["draw"], "__wrapped__"):
        CONCEPTS[_c]["draw"] = _wrap2d(CONCEPTS[_c]["draw"], _c)
