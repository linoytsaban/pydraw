"""Layout rules: scene graph -> placed instances (x, ground y, pixel height) via a pinhole camera."""
import re
import math, os, random
from .registry import CONCEPTS
from .contact import on as _cx_on, size_held as _cx_size, keep_ratio as _cx_keep
from .scenes import HORIZON

RANK = {"front": 0, "mid": 1, "back": 2}
BENEATH_OK = {"tree", "pine", "umbrella", "dining table", "bench", "table", "bridge", "palm tree"}
SETTING_PRIORITY = ["street", "water", "beach", "snow", "field", "room", "table", "sky"]


class Inst:
    def __init__(self, **kw):
        self.__dict__.update(kw)

    def __repr__(self):
        return "%s#%d(x=%.0f y=%.0f h=%.0f d=%.1f%s)" % (self.concept, self.k, getattr(self, "x", -1), getattr(self, "y", -1),
                                                      getattr(self, "h", 0), getattr(self, "d", 0),
                                                      (" %s %s" % (self.rel, self.bound.concept)) if self.bound else "")


_E0 = dict(kv.split("=") for kv in __import__("os").environ.get("PYDRAW_EXP", "").split(",") if "=" in kv)


# rule: head anchors per concept: (x toward the face as fraction of width, head-top height as fraction of box)
HEAD_ANCHOR = {"frog": (.15, .8), "bear": (.38, .62), "pig": (.4, .72), "sheep": (.4, .82), "cow": (.42, .85), "horse": (.42, .98), "elephant": (.38, .9), "lion": (.38, .85), "tiger": (.4, .75), "fox": (.36, .8), "wolf": (.38, .82), "rabbit": (.2, 1.0), "duck": (.3, .95), "chicken": (.3, .95), "turtle": (.42, .55), "penguin": (.05, 1.0), "owl": (0, 1.0), "monkey": (.15, 1.0), "teddy bear": (0, 1.0), "giraffe": (.4, 1.0), "zebra": (.42, .95), "deer": (.4, .9), "camel": (.42, .9), "kangaroo": (.2, 1.0), "panda": (0, 1.0), "koala": (0, 1.0), "squirrel": (.2, 1.0), "snowman": (0, 1.0), "robot": (0, 1.0), "alien": (0, 1.0), "dinosaur": (.38, 1.0), "unicorn": (.42, .98), "gorilla": (.35, .85), "cat": (.36, .98), "dog": (.38, .98)}

def _c2bird_grounded(scene, it):
    """wave 20 bird lane (animal-086): pydraw/creature2d/bird.grounded; False unless PYDRAW_EXP c2d=1"""
    if _E0.get("c2d", "0") == "0":
        return False
    try:
        from .creature2d.bird import grounded
        return grounded(scene, it)
    except Exception:
        return False


def choose_place(scene, trace):
    if scene["place"]:
        return scene["place"]
    ents = scene["entities"]
    if not ents:
        return "field"
    if _E0.get("wornplace", "1") != "0":   # rule (night): a worn scarf / hat does not pick the setting (it is part of its wearer)
        ents = [e for e in ents if e.get("worn_on") is None] or ents
    settings = [CONCEPTS[e["concept"]]["setting"] for e in ents]
    if scene.get("framing") == "close" and ents[0]["concept"] == "person":
        trace.append("layout: portrait of a person -> studio backdrop")
        return "studio"
    _rest = ("sleeping", "sitting", "lying", "resting", "perched", "standing", "walking", "grazing", "curled")
    if all(CONCEPTS[e["concept"]]["flying"] for e in ents) and not (
            _E0.get("restfly", "1") != "0" and any(e.get("pose") in _rest for e in ents)) \
            and not any(_c2bird_grounded(scene, e) for e in ents):   # wave 20 bird (animal-086): a bird on the ground   # (night: a sleeping dragon is on the ground)
        if any(CONCEPTS[e["concept"]]["setting"] == "space" for e in ents):
            return "space"
        trace.append("layout: everything flies -> sky setting")
        return "sky"
    subj = settings[0]
    if any(CONCEPTS[e["concept"]]["setting"] == "room" and not CONCEPTS[e["concept"]]["animal"] for e in ents) and \
            all(CONCEPTS[e["concept"]]["animal"] or e["concept"] == "person" or CONCEPTS[e["concept"]]["setting"] in ("room", "table") for e in ents):
        # rule: animals / people with room furniture (a dog on a bed, a cat by a lamp) are indoors
        trace.append("layout: furniture with animals/people -> room")
        return "room"
    if ents[0]["concept"] == "person" and any(CONCEPTS[e["concept"]]["animal"] and e["concept"] != "person" for e in ents[1:]):
        # rule: a person with an animal goes where the animal lives (riding a donkey -> field, not a street)
        a = next(e for e in ents[1:] if CONCEPTS[e["concept"]]["animal"] and e["concept"] != "person")
        st = CONCEPTS[a["concept"]]["setting"]
        trace.append("layout: person + %s -> %s" % (a["concept"], st))
        return st if st not in ("table",) else "room"
    if ents[0]["concept"] == "person" and all(e["concept"] == "person" or CONCEPTS[e["concept"]]["height"] < .8
                                              or CONCEPTS[e["concept"]]["setting"] == "field" for e in ents):
        trace.append("layout: people with small things -> park")
        return "field"
    if all(e["concept"] == "person" for e in ents):
        # rule: people with nothing else to place them stand in a park, not on asphalt
        trace.append("layout: only people -> park")
        return "field"
    place = subj
    # rule: a thing that only makes sense in one world (boat -> water, bus -> street) pulls the scene there
    for strong in ("space", "underwater", "water", "street", "snow", "beach"):
        if strong in settings and subj not in ("space", "underwater", "water", "street", "snow", "beach"):
            trace.append("layout: %s concept present -> setting %s" % (strong, strong))
            return strong
    # rule: tabletop things shown with outdoor/room things move to that bigger world
    if subj == "table":
        bigger = [s for s in settings if s not in ("table",)]
        if bigger:
            place = "room" if "room" in bigger else bigger[0]
    elif subj == "room" and any(s in ("field", "street", "water", "snow", "beach") for s in settings):
        place = next(s for s in settings if s in ("field", "street", "water", "snow", "beach"))
    elif subj == "sky":
        others = [s for s in settings if s != "sky"]
        place = others[0] if others else "sky"
        if place in ("table", "room"):
            place = "field"
    if place == "table" and scene["entities"] and False:
        pass
    trace.append("layout: no place named -> %s (from concept settings %s)" % (place, ",".join(settings)))
    return place


from .scenes import INDOOR as _INDOOR
ROOMS = tuple(sorted(set(_INDOOR) - {"table", "studio"}))


def layout(scene, W, H, rng, trace):
    focal = float(H)
    scene.setdefault("_place_named", bool(scene.get("place")))   # wave 19 (thumbs): did the prompt name the setting?
    scene["place"] = choose_place(scene, trace)
    if scene["place"] in ("mountains", "field", "forest", "farm", "park", "savanna") and any(
            CONCEPTS[e["concept"]]["setting"] in ("water", "underwater") and CONCEPTS[e["concept"]]["animal"]
            and not (e.get("pose") in ("walking", "standing", "running", "sitting", "sleeping", "lying") and _E0.get("landwalk", "1") != "0")
            for e in scene["entities"]):   # (night: "five ducks waddling in a row" walk on land)
        trace.append("layout: sea animal on land -> water (with %s behind)" % scene["place"])
        scene["place"] = "water"   # rule: a whale near a mountain is in the water, not on grass
    fv = scene.get("vary", {}).get("field_variant")
    if scene["place"] == "field" and fv:
        scene["place"] = fv   # rule (variation): an unnamed field may be a park, a farm or a mountain meadow
        trace.append("vary: field -> %s" % fv)
    if scene["place"] == "beach" and scene["entities"] and all(CONCEPTS[e["concept"]]["setting"] == "underwater" for e in scene["entities"]):
        scene["place"] = "underwater"   # rule: only sea creatures + "ocean/sea" = under the sea
        trace.append("layout: only sea creatures -> underwater")
    place = scene["place"]
    from .attach import relations as _attach_rel   # night (scene): flags on towers, signs on fronts, hanging things
    from .surface import mark as _surface_mark   # night (scene): "a cracked rock" -> entity surface state
    from .stage import pre as _stage_pre   # night (scene): "a knight facing a dragon" -> turned toward
    from .toyscale import pre as _toy_pre   # wave 16 form: toy blocks beside a toddler stay toy-sized
    from .contact import pre as _contact_pre   # wave 20 (contact): verbs -> contacts (knobs cx_*, default OFF)
    for _f in (_attach_rel, _surface_mark, _stage_pre, _toy_pre, _contact_pre):
        try:
            _f(scene, trace)
        except Exception as _ex:   # a staging rule must never take the picture down
            trace.append("layout: %s skipped (%s)" % (_f.__module__, str(_ex)[:80]))
    place = scene["place"]   # (the night pre-passes may move the scene: shop front -> street, at sea -> water, room)
    if place in ROOMS and "dining table" in CONCEPTS:
        # rule: in a room, tabletop things stand on a table (added if the prompt names no support)
        supported = {s for s, rel, o in scene["relations"] if rel in ("on", "under", "above", "below")}
        supported |= {o for s, rel, o in scene["relations"] if rel in ("wearing", "holding", "uses")}
        loose = [i for i, e in enumerate(scene["entities"]) if CONCEPTS[e["concept"]]["setting"] == "table" and i not in supported
                 and e["concept"] not in ("clock", "window", "mirror") and not e.get("wall")
                 and not (e.get("attrs") or {}).get("fixed_scale")]   # (a giant apple in a room stands on the floor)
        # rule (combos): a small thing "next to" an animal on the floor stays on the floor beside it - an added table
        # would make the table the scene and leave the animal (the subject) tiny underneath
        floor_pets = {i for i, e in enumerate(scene["entities"]) if CONCEPTS[e["concept"]].get("animal") and CONCEPTS[e["concept"]]["setting"] != "table"}
        beside = {o for s, rel, o in scene["relations"] if rel == "next_to" and s in floor_pets} | \
                 {s for s, rel, o in scene["relations"] if rel == "next_to" and o in floor_pets}
        if beside & set(loose):
            trace.append("layout: %s stays on the floor beside the animal" % ", ".join(scene["entities"][i]["concept"] for i in beside & set(loose)))
            loose = [i for i in loose if i not in beside]
        existing = [i for i, e in enumerate(scene["entities"]) if e["concept"] == "dining table"]
        if loose and existing:
            # rule: if the prompt already has a table, loose tabletop things go on it instead of a new one
            for i in loose:
                if i != existing[0]:
                    scene["relations"].append((i, "on", existing[0]))
            trace.append("layout: tabletop things put on the prompt's own table")
            loose = []
        if loose and len(loose) < len(scene["entities"]) + 1:
            scene["entities"].append({"concept": "dining table", "word": "table", "count": 1, "color": None, "shade": 1.0,
                                      "size": 1.0, "pose": None, "facing": None, "implicit": True})
            t = len(scene["entities"]) - 1
            for i in loose:
                scene["relations"].append((i, "on", t))
            trace.append("layout: added a table to hold %s" % ", ".join(scene["entities"][i]["concept"] for i in loose))
    insts = []
    for ei, e in enumerate(scene["entities"]):
        info = CONCEPTS[e["concept"]]
        if e.get("attrs"):
            from .characters import char_info   # wave 12: character boxes (anthro animals stand, chibi people are short)
            info = char_info(e, info)
        if e.get("info_override"):   # rule (wave 12): a carrier of writing has its own proportions (pydraw/typography)
            info = dict(info, **e["info_override"])
        for k in range(e["count"] if e.get("worn_on") is None else 0):   # wave 12: a worn thing is drawn by its wearer
            # rule: repeated instances vary a little in size so a group doesn't look cloned
            jitter = rng.uniform(.92, 1.06) if e["count"] > 1 else 1.0
            if e.get("family") and e["count"] > 1:   # rule (night, pydraw/stage.py): a family = parents + smaller young
                jitter = (1.0, .9, .6, .55, .5, .48)[min(k, 5)]
            insts.append(Inst(concept=e["concept"], ent=ei, k=k, info=info, color=e["color"], shade=e.get("shade", 1.0),
                              pose=e["pose"], facing=e["facing"], world_h=info["height"] * e["size"] * jitter, word=e.get("word", ""),
                              wall=e.get("wall", False), implicit=e.get("implicit", False),
                              material=e.get("material") or (("pattern|%s|%s" % (e.get("pattern") or "patches", e.get("color2") or "white"))
                                                             if (e.get("color2") or e.get("pattern")) else None),
                              side=e.get("side"), depth=e.get("depth"), color_explicit=e.get("color_explicit", True),
                              hair=e.get("hair"), beard=e.get("beard"), expression=e.get("expression"),
                              rng=random.Random(rng.random()), bound=None, rel=None, haze=0.0, place=place, attrs=e.get("attrs") or {}))
            if e.get("surface"):
                insts[-1].surface = e["surface"]
            if e.get("attach"):
                insts[-1].attach_kind = e["attach"]   # night (scene): pydraw/attach.py
            if e.get("peek"):
                insts[-1].peek = True
    y0 = H * (HORIZON.get(place, .5) + scene.get("vary", {}).get("horizon_dy", 0))
    if scene.get("camera") == "high":   # rule: seen from above = high horizon, more ground
        y0 = H * .22
    elif scene.get("camera") == "low":  # rule: from below = low horizon, subject towers
        y0 = H * .78
    if not insts:
        trace.append("layout: no drawable entities -> empty setting")
        try:   # wave 19 (compose, cmp_horizon): the horizon of an empty landscape leaves the middle
            from .thumbs import empty_horizon as _eh
            y0 = _eh(scene, H, y0, trace)
        except Exception as _ex:
            trace.append("layout: thumbs skipped (%s)" % str(_ex)[:80])
        return [], y0
    first = {}
    for it in insts:
        first.setdefault(it.ent, it)
    # rule: "a stack of books" piles each copy on the one below
    prev = {}
    if scene.get("arrange") == "stack" and len(insts) > 1:
        for a, b in zip(insts[1:], insts[:-1]):
            a.bound, a.rel = b, "on"
        trace.append("layout: arranged on top of each other")
    for it in insts:
        if scene["entities"][it.ent].get("stack") and it.ent in prev:
            it.bound, it.rel, it.stacked = prev[it.ent], "on", True
        prev[it.ent] = it
    # relation normalisation rules
    rels = []
    for s, rel, o in scene["relations"]:
        if s not in first or o not in first or s == o:
            continue
        oc = scene["entities"][o]["concept"]
        HOLDERS = {"cake", "plate", "bowl", "basket", "dining table", "bed", "couch", "bench", "boat", "tray", "frying pan", "truck", "chair"}
        sc_ = scene["entities"][s]["concept"]
        _side = re.search(r"\b(next to|beside|near|alongside|by)\b", scene.get("text", "")) and not re.search(r"\bwith\b", scene.get("text", ""))
        if rel == "next_to" and sc_ in HOLDERS and oc not in HOLDERS and CONCEPTS[oc]["height"] < CONCEPTS[sc_]["height"] * 3 \
                and not _side and not oc.startswith("sim "):   # (combos: "a cake next to a stack of books" stays side by side)
            # rule: "a plate with apples" / "a bed with a cat" = the second thing sits on/in the holder
            rels.append((o, "on", s))
            trace.append("layout: '%s with %s' -> %s on %s" % (sc_, oc, oc, sc_))
            continue
        if rel == "under" and oc not in BENEATH_OK:
            rel = "below"
        if rel == "below":
            # "A below B" is "B above A"
            rels.append((o, "above", s))
            trace.append("layout: '%d below %d' -> '%d above %d'" % (s, o, o, s))
            continue
        if rel == "around":
            for it in insts:
                if it.ent == s:
                    it.wrap = True   # rule: "around" = overlapping the target, drawn in front of it
            rel = "next_to"
        if rel == "riding":
            rel = "on"
            for it in insts:
                if it.ent == s:
                    it.riding = True
                    if it.pose is None:
                        # rule: you stand on boards and sit on animals and bikes
                        it.pose = "standing" if oc in ("skateboard", "surfboard", "snowboard", "skis") else "sitting"
        if rel == "uses":
            if CONCEPTS[oc]["height"] < .8 and not CONCEPTS[oc]["animal"]:
                rel = "holding"   # rule: reading / using / playing a small thing = holding it (people: in hand; animals: at the chest)
            else:
                rel = "toward"
        if rel == "toward" and scene["entities"][s]["concept"] == "person" and CONCEPTS[oc]["height"] < .8 and not CONCEPTS[oc]["animal"]:
            rel = "holding"   # rule: a person playing / reading / drinking / using a small thing holds it
            trace.append("layout: person + small %s -> holding" % oc)
        if rel == "toward":
            # rule: chasing / looking at / playing with = stand near the target and face it
            for it in insts:
                if it.ent == s:
                    it.face_target = o
            rel = "next_to"
        if rel == "wearing":
            # rule: worn things go on the wearer (hat/crown on the head, glasses on the eyes, tie on the chest)
            for it in insts:
                if it.ent == o:
                    it.worn_by = s
            continue
        if rel == "in_a":
            # rule: "in a <x>": wearables are worn ("a man in a suit"), containers / vehicles hold ("a cat in a box"),
            # anything else is just nearby
            WEARABLE = {"tie", "hat", "crown", "sunglasses", "backpack", "scarf", "helmet", "shoe", "boot"}
            CONTAIN = {"box", "basket", "bowl", "cup", "car", "boat", "bed", "bucket", "jar", "truck", "bus", "train",
                       "shopping cart", "wheelbarrow", "aquarium", "bathtub", "sleeping bag", "wheelchair", "chair", "couch",
                       "hammock", "boxing ring", "tent", "bed", "rowboat", "canoe", "pickup truck"}
            if oc in WEARABLE:
                for it in insts:
                    if it.ent == o:
                        it.worn_by = s
                continue
            rel = "on" if oc in CONTAIN else "next_to"
        if rel == "holding":
            if scene["entities"][s]["concept"] in ("person",) or (CONCEPTS[scene["entities"][s]["concept"]]["animal"] and CONCEPTS[oc]["height"] * (scene["entities"][o].get("size", 1) if scene["entities"][o].get("mouth_size") else 1) < .8) \
                    or (scene["entities"][s].get("attrs") or {}).get("anthro"):   # wave 12: anthro animals hold like people
                for it in insts:
                    if it.ent == o:
                        it.held_by = s
                rel = None
            else:
                rel = "next_to"
        if rel is None:
            continue
        rels.append((s, rel, o))
    # rule: "a boy flying a kite" - the verb belongs to the held thing: someone who can't fly but holds a thing that
    # flies stands on the ground (the kite flies)
    for s_, rel_, o_ in scene["relations"]:
        if rel_ == "holding" and o_ < len(scene["entities"]) and scene["entities"][o_]["concept"] in CONCEPTS and CONCEPTS[scene["entities"][o_]["concept"]]["flying"]:
            for it in insts:
                if it.ent == s_ and it.pose == "flying" and not it.info["flying"]:
                    it.pose = None
                    trace.append("layout: %s flies the %s from the ground" % (it.concept, scene["entities"][o_]["concept"]))
    # rule: flying things fly unless a ground relation pins them; 'above' a grounded thing = flying over it if they can fly
    pinned = {s for s, rel, o in rels if rel in ("on", "next_to", "under", "in_front_of", "behind")}
    pinned |= {o for s, rel, o in rels if rel == "above" and not CONCEPTS[scene["entities"][o]["concept"]]["flying"]}   # rule: the thing below stays grounded (unless it lives in the sky, like the moon)
    for it in insts:
        if it.info["flying"] and it.ent not in pinned and it.pose not in ("perched", "sitting", "standing", "sleeping", "one_leg", "swimming", "grazing", "walking", "lying"):
            if it.pose is None and _c2bird_grounded(scene, it):
                it.pose = "standing"   # wave 20 (bird, animal-086, knob c2d_bird_ground): a bird flies only when told
                trace.append("layout: %s stands (the prompt does not say it flies)" % it.concept)
                continue
            it.pose = "flying"
    for it in insts:
        if it.pose in ("running", "sleeping", "lying", "jumping", "walking"):
            trace.append("layout: pose '%s' for %s -> passed to the concept" % (it.pose, it.concept))
    order = []
    for s, rel, o in rels:
        tgt = first[o]
        if rel in ("left_of", "right_of"):
            order.append((s, rel, o))
        if rel == "above":
            src = [it for it in insts if it.ent == s]
            if src[0].info["flying"] or src[0].pose == "flying":
                for it in src:
                    it.pose, it.bound, it.rel = "flying", tgt, "above"
                trace.append("layout: entity %d flies above entity %d" % (s, o))
                continue
            if src[0].world_h > tgt.world_h * .7 and not tgt.info["flying"]:
                # rule: a big thing "above" a small thing stands further back so it appears higher, rather than balancing on it
                for it in src:
                    it.bound, it.rel = tgt, "above_far"
                trace.append("layout: entity %d above entity %d -> stands behind it, higher in frame" % (s, o))
                continue
            rel = "on"   # rule: something that can't fly and is above something sits on top of it
            for it in src:
                it.stack_top = True
            trace.append("layout: entity %d above entity %d -> stacked on top" % (s, o))
        for it in insts:
            if it.ent == s and it.bound is None:
                it.bound, it.rel = tgt, rel
        trace.append("layout: bind entity %d -%s-> entity %d" % (s, rel, o))
    # break cycles (a on b, b on a)
    for it in insts:
        seen, b = set(), it
        while b is not None and id(b) not in seen:
            seen.add(id(b))
            b = b.bound
        if b is not None:
            it.bound = it.rel = None

    for it in insts:
        if it.concept in ("window", "clock", "mirror") and place in ROOMS + ("table",) and it.bound is None:
            it.wall = True   # rule: windows (and clocks) hang on the back wall unless something says otherwise
    for it in insts:
        if it.wall:   # rule: wall-hung things are placed on the back wall band, drawn like flyers
            it.pose = "flying"
            it.wall_hung = True
    subj = insts[0]
    flying = [it for it in insts if it.pose == "flying"]
    ground = [it for it in insts if it.pose != "flying"]
    ref = subj if subj.pose != "flying" else (ground[0] if ground else subj)
    # rule: when the scene mixes very different sizes, compress toward the subject's size (illustration scale),
    # so a fork next to a giraffe is still visible; things bound by on/under keep more of the real ratio
    concepts = {it.concept for it in insts}
    if len(concepts) > 1:
        href = ref.world_h
        imp = [it for it in insts if it.implicit]
        if imp:   # rule: with an added table, sizes compress toward furniture scale, not the small subject
            href = imp[0].world_h
        for it in insts:
            if it.concept == ref.concept and not imp:
                continue
            # rule (combos): a wide flat thing is compared by its size, not its height - a 7 cm stack of plates is
            # 27 cm across; compressing its height alone turns it into a table-wide slab
            _wf = max(1.0, float(it.info.get("aspect", 1.0) or 1.0) / 1.5) ** .5
            ratio = it.world_h * _wf / href
            if getattr(it, "riding", False) or any(getattr(o, "riding", False) and o.bound is it for o in insts):
                continue   # rule: riders and their mounts keep real proportions
            if _cx_keep(it, ref):
                continue   # wave 20 (contact, cx_ratio; persp-033): people and animals keep their true size ratio
            if it.implicit:
                continue   # rule: an added table keeps furniture scale
            if (getattr(it, "attrs", None) or {}).get("fixed_scale"):
                continue   # rule: surreal scale (a tiny dragon on a teacup, a giant snail) is the point; keep it
            if getattr(it, "attach_kind", None) in ("flag", "sign", "hang", "front", "ladder", "back", "stuffed", "inside", "ballsupport", "shelter"):
                continue   # rule (night): an attached thing is sized from its host (pydraw/attach.py)
            keep = .6 if it.rel in ("on", "under") or (it.bound is None and any(o.bound is it and o.rel in ("on", "under") for o in insts)) else .42
            new = href * ratio ** keep / _wf
            if abs(math.log(ratio)) > .4:
                it.world_h = new
        trace.append("layout: size compression across %d concepts (illustration scale)" % len(concepts))
    cam = max(.08, min(1.6, .8 * ref.world_h))
    if scene.get("camera") == "high":   # rule: looking down from above means the camera is above the subject
        cam = max(cam, 1.6 * ref.world_h)
    elif scene.get("camera") == "low":   # rule: from below = the camera sits near the ground, so the subject towers
        cam = min(cam, .25 * ref.world_h)
    for it in insts:
        if it.implicit:   # rule: with an added table the camera sits just above table-top height
            cam = max(cam, min(1.6, it.world_h * 1.25))
    for it in insts:
        if it.rel == "above_far" and it.bound is not None:
            # rule: to show A standing behind-and-above B, the camera must look over B
            cam = max(cam, min(4.0, 1.5 * it.bound.world_h))
    trace.append("layout: camera height %.2fm, horizon at y=%.0f (%s)" % (cam, y0, place))
    n_subj = sum(1 for it in insts if it.ent == subj.ent)
    import os
    _E = dict(kv.split("=") for kv in os.environ.get("PYDRAW_EXP", "").split(",") if "=" in kv)
    target_px = H * float(_E.get("subj", .52)) / (1 + .3 * (n_subj - 1))
    target_px *= scene.get("vary", {}).get("size_k", 1.0)
    if ((len(scene["entities"]) == 1 and len(insts) == 1) or scene.get("attach_solo")) and n_subj == 1 and not scene.get("framing") \
            and _E.get("solo", "1") != "0":
        # rule (framing): a lone subject is the picture - it fills well over half the frame height (a pixel artist
        # frames the hero big, with a clear silhouette), still leaving room for the setting above
        target_px = max(target_px, H * float(_E.get("solo_k", .62)))
    if scene.get("distance") == "far":   # rule: "in the distance" = small and far
        target_px *= .4

    def d_near(it):
        return focal * cam / (H * .965 - y0)

    under_targets = {id(it.bound) for it in insts if it.rel == "under"}

    def d_top(it, relaxed=False):
        top_margin = -.4 * H if relaxed else H * .03
        return focal * max(0, it.world_h - cam) / (y0 - top_margin)

    def stack_h(it):
        # rule: whatever sits on top of a thing counts toward its height when fitting the frame
        riders = [o for o in insts if o.bound is it and o.rel == "on" and getattr(o, "attach_kind", None) not in ("sign", "hang", "front", "intree", "ladder", "stuffed", "inside")]
        return it.world_h + (max(stack_h(o) for o in riders) if riders else 0)

    def need(it):
        wh = it.world_h
        it.world_h = stack_h(it)
        d = max(d_near(it), d_top(it, id(it) in under_targets))
        it.world_h = wh
        if it.ent == subj.ent:
            d = max(d, focal * it.world_h / target_px)
        return d

    d_s = need(ref)
    rank_s = RANK.get(ref.info["row"], 0)
    for it in ground:
        row = it.info["row"] if it.info["row"] in RANK else "front"
        if it.implicit:
            row = ref.info["row"] if ref.info["row"] in RANK else "front"
        it.d = max(need(it), d_s * 1.6 ** (RANK[row] - rank_s))
    for it in ground:
        b = it.bound
        if b is None or b.pose == "flying":
            continue
        if it.rel == "under" or (it.rel in ("next_to", "left_of", "right_of") and b.world_h / it.world_h < 3):
            d = max(it.d, b.d) if it.rel != "under" else max(need(it), need(b), min(it.d, b.d))
            for m in [b] + [o for o in ground if o.bound is b and o.rel == it.rel]:
                m.d = d
        elif it.rel == "on":
            it.d = b.d
        elif it.rel == "behind":
            it.d = max(it.d, b.d * 1.5)
        elif it.rel == "in_front_of":
            it.d = max(d_near(it), min(it.d, b.d / 1.5))
    for it in ground:
        if getattr(it, "depth", None) == "far" and it.bound is None:   # rule: background things stand much further back
            it.d *= 2.6
        elif getattr(it, "depth", None) == "near" and it.bound is None:
            it.d = max(d_near(it), it.d * .6)
        project(it, focal, cam, y0)
    if place == "beach":
        # rule: at the beach, boats and sea creatures are out in the sea band, not stranded on the sand
        for b in ground:
            if b.info["setting"] in ("water", "underwater") and b.bound is None and b.concept not in ("crab", "starfish", "seashell"):
                want = y0 + (H - y0) * .1
                b.d = max(b.d, focal * cam / max(1, want - y0))
                project(b, focal, cam, y0)
                b.at_sea = True
    if place == "water":
        land = [it for it in ground if it.info["setting"] not in ("water", "underwater") and it.rel != "on"]
        boats = [it for it in ground if it.info["setting"] in ("water", "underwater")]
        if land and boats:
            # rule: floating things sit out in the water, behind the bank where land things stand
            ymax = min(it.y for it in land) - (H - y0) * .2
            for b in boats:
                if b.y > ymax and ymax > y0 + 2:
                    b.d = max(b.d, focal * cam / (ymax - y0))
                    project(b, focal, cam, y0)
    # rule: every named thing gets at least ~11% of the frame height (prompt following beats strict scale)
    min_px = H * .11
    for it in ground:
        # rule (combos): a wide flat thing (a stack of plates, a skateboard) is visible by its width - the floor is on
        # its size (sqrt of height x width), or a 7 cm plate stack is blown up to a table-wide slab
        mp = min_px / max(1.0, float(it.info.get("aspect", 1.0) or 1.0) / 1.5) ** .5
        if it.h < mp and getattr(it, "at_sea", False):   # rule: things out at sea grow in place
            it.w *= mp / it.h
            it.h = mp
            continue
        if it.h < mp and (it.attrs or {}).get("small_count") and "smallcount" not in os.environ.get("PYDRAW_LANG_OFF", ""):
            continue   # rule (language shift 2): counted small things beside an animal keep their size against it
        if it.h < mp and it.rel != "on":
            it.d *= it.h / mp
            it.d = max(it.d, d_near(it) * .55)
            project(it, focal, cam, y0)
    for it in ground:   # keep ground contact inside the frame
        if it.y > H * .985:
            it.y = H * .985

    units = []
    # rule (language shift 2): counted small things beside an animal / person (a dozen balls of yarn round two kittens)
    # take no room in the row; they are scattered round the others' feet afterwards at their own small size
    scatter = [it for it in ground if (it.attrs or {}).get("small_count") and it.rel != "on"
               and "smallcount" not in os.environ.get("PYDRAW_LANG_OFF", "")]
    if not [it for it in ground if it not in scatter and it.rel != "on"]:
        scatter = []
    for it in ground:
        if it.rel == "on" or it in scatter:
            continue
        if it.bound is None or it.rel in ("behind", "in_front_of") or it.bound.pose == "flying" or it.bound.rel == "on":
            units.append([it])
    for it in ground:
        if it in scatter:
            continue
        if it.bound is not None and it.bound in scatter and it.rel in ("under", "next_to", "left_of", "right_of"):
            units.append([it])
            continue
        if it.bound is not None and it.rel in ("under", "next_to", "left_of", "right_of") and it.bound.pose != "flying":
            for u in units:
                if u[0] is it.bound:
                    u.append(it)
                    break
            else:
                units.append([it])
    units.sort(key=lambda u: u[0].d)
    # rule: unrelated things share one row side by side (no hiding behind each other);
    # only back-row scenery (houses, trees) behind a smaller subject stands in its own row
    back = [u for u in units if u[0].info["row"] == "back" and ref.info["row"] != "back" and u[0].ent != ref.ent]
    if place == "water" and any(u[0].info["setting"] not in ("water", "underwater") for u in units):
        back += [u for u in units if u[0].info["setting"] in ("water", "underwater") and u not in back]
    front = [u for u in units if u not in back]
    rows = [r for r in (front, back) if r]

    def unit_w(u):
        head = u[0]
        under = [m for m in u[1:] if m.rel == "under"]
        nxt = [m for m in u[1:] if m.rel in ("next_to", "left_of", "right_of")]
        w = head.w + sum(m.w * 1.05 for m in nxt)
        if under:
            w = max(w, sum(m.w for m in under) * 1.05)
        return w

    ri = 0
    while ri < len(rows):
        row = rows[ri]
        ri += 1
        row.sort(key=lambda u: (u[0].ent, u[0].k))
        for s, rel, o in order:
            idx_s = [i for i, u in enumerate(row) if any(m.ent == s for m in u)]
            idx_o = [i for i, u in enumerate(row) if any(m.ent == o for m in u)]
            if idx_s and idx_o:
                a, b = idx_s[0], idx_o[0]
                if (rel == "left_of" and a > b) or (rel == "right_of" and a < b):
                    row[a], row[b] = row[b], row[a]
                    trace.append("layout: reorder row so entity %d is %s entity %d" % (s, rel.replace("_", " "), o))
        avail = W * .94
        # rule: copies need a visible gap between them, or two buses read as one long bus
        min_gap = W * .05 * (len(row) - 1)
        total = sum(unit_w(u) for u in row) + min_gap
        long_things = all(u[0].info["aspect"] > 1.8 for u in row)
        same = len({u[0].ent for u in row}) == 1
        if same and total > avail * (1.0 if long_things else 1.35) and len(row) >= 3 and row is rows[0] and not order:
            # rule: a crowded row of many things splits into two staggered depth rows instead of shrinking to specks
            half = (len(row) + 1) // 2
            back_units = row[half:]
            del row[half:]
            for u in back_units:
                for m in u:
                    m.d *= 2.0 if long_things else 1.7
                    project(m, focal, cam, y0)
                    m.stagger = True
            rows.insert(1, back_units)
            trace.append("layout: crowded row split into two depth rows (%d + %d)" % (len(row), len(back_units)))
            total = sum(unit_w(u) for u in row) + W * .05 * (len(row) - 1)
        if total > avail and not getattr(row[0][0], "stagger", False):
            k = total / avail
            for u in row:
                for m in u:
                    m.d *= k
                    project(m, focal, cam, y0)
            trace.append("layout: row too wide (%.0fpx) -> pushed back x%.2f" % (total, k))
            total = sum(unit_w(u) for u in row)
        sum_w = sum(unit_w(u) for u in row)
        gap = max(W * .05 if len(row) > 1 else 0, (W - sum_w) / (len(row) + 1))
        if len(row) > 1 and sum_w + gap * (len(row) - 1) > W:
            gap = (W - sum_w) / (len(row) - 1) if W > sum_w else 0
            x = 0
        else:
            x = (W - sum_w - gap * (len(row) - 1)) / 2
        # rule: a single unit sits a little off-centre (rule of thirds) when it is small
        if len(row) == 1 and total < W * .45 and len(rows) > 1:
            x = gap * (.7 if rng.random() < .5 else 1.3)
        if ri == 2 and len(row) == 1 and len(rows[0]) == 1 and row[0][0].ent != rows[0][0][0].ent and not getattr(row[0][0], "stagger", False):
            # rule: one thing in front and one behind (fish behind a dog on the bank) stand apart, not stacked at one x
            fu, bu = rows[0][0], row[0]
            for m in fu:
                m.x -= W * .18
            place_unit(bu, W * .68 - unit_w(bu) / 2, unit_w(bu), trace)
            continue
        if getattr(row[0][0], "stagger", False) and ri >= 2:
            # rule: a back row stands in the gaps between front-row items so nothing hides behind them,
            # at a fixed depth ratio behind the (already fitted) front row
            fd = rows[ri - 2][0][0].d
            for u in row:
                for m in u:
                    m.d = fd * (2.0 if long_things else 1.7)
                    project(m, focal, cam, y0)
            fx = sorted(u[0].x for u in rows[ri - 2])
            slots = [(fx[i] + fx[i + 1]) / 2 for i in range(len(fx) - 1)]
            if not slots:   # one front item: it moves left, the back one goes right
                fu = rows[ri - 2][0]
                for m in fu:
                    m.x -= W * .14
                slots = [fu[0].x + W * .3]
            if len(slots) < len(row):
                slots += [fx[-1] + (fx[-1] - fx[0]) / max(1, len(fx) - 1) * .5]
            for u, sx in zip(row, slots):
                uw = unit_w(u)
                place_unit(u, sx - uw / 2, uw, trace)
            continue
        for u in row:
            uw = unit_w(u)
            place_unit(u, x, uw, trace)
            x += uw + gap
    for it in ground:
        if it.rel == "above_far" and hasattr(it.bound, "x"):
            b = it.bound
            want_y = b.y - b.h * 1.05
            if want_y - y0 > H * .03:
                it.d = focal * cam / (want_y - y0)
                project(it, focal, cam, y0)
                it.x = b.x
                if it.h < b.h * .8:   # rule: the thing standing behind-and-above stays big enough to recognise
                    k = b.h * .8 / it.h
                    it.h *= k
                    it.w *= k
            else:
                # rule: no room behind (the thing below reaches the horizon) -> fall back to stacking on top
                it.rel = "on"
                it.y = b.y - b.h * b.info["on_top"]
                it.x = b.x
                trace.append("layout: no room to stand behind -> %s stacked on %s" % (it.concept, b.concept))
    # rule: if everything stands up near the horizon, raise the camera (look down a little) so the group
    # sits in the lower part of the frame; the horizon stays put, ground offsets stretch
    grounded = [it for it in ground if it.rel != "on" and hasattr(it, "x")]
    back_row = [it for it in grounded if getattr(it, "stagger", False)]
    front_row = [it for it in grounded if not getattr(it, "stagger", False) and it.ent in {b.ent for b in back_row}]
    if back_row and front_row:
        # rule: when a group splits into two rows, tilt the camera down: the horizon rises and the back row
        # shows above the front row instead of hiding behind it
        yf = max(it.y for it in front_row)
        yb = max(it.y for it in back_row)
        hf = max(it.h for it in front_row)
        if yf - yb > .5:
            k = (.62 * hf) / (yf - yb)
            new_y0 = H * .92 - k * (yf - y0)
            new_y0 = max(H * .12, min(y0, new_y0))
            k = (H * .92 - new_y0) / (yf - y0)
            for it in grounded:
                it.y = new_y0 + k * (it.y - y0)
            trace.append("layout: camera tilted down for a two-row group (horizon %.0f -> %.0f)" % (y0, new_y0))
            y0 = new_y0
    elif grounded:
        max_y = max(it.y for it in grounded)
        want = H * .86
        if max_y < want and max_y > y0 + 1 and scene.get("camera") != "low":
            k = min(4.0, (want - y0) / (max_y - y0))
            for it in grounded:
                it.y = y0 + (it.y - y0) * k
            trace.append("layout: camera raised x%.2f so the group sits low in the frame" % k)
    if scene["place"] == "table" and grounded and _E.get("tedge", "1") != "0" and not (back_row and front_row):
        # rule: a tabletop close-up keeps the table's front edge in frame (otherwise the top reads as a floor):
        # contact points sit above ~84% of the height, and nothing is wider than ~80% of the frame
        max_y = max(it.y for it in grounded)
        lim = H * .84
        if max_y > lim and max_y > y0 + 1:
            k = (lim - y0) / (max_y - y0)
            for it in grounded:
                it.y = y0 + (it.y - y0) * k
            trace.append("layout: tabletop contact points lifted above the table edge (x%.2f)" % k)
        span = max(it.x + it.w / 2 for it in grounded) - min(it.x - it.w / 2 for it in grounded)
        if span > W * .8:
            s = W * .8 / span
            cx = W / 2
            for it in grounded:
                it.h *= s
                it.w *= s
                it.x = cx + (it.x - cx) * s
            trace.append("layout: tabletop group scaled x%.2f to keep a margin at the sides" % s)
        ctx_edge = H * .885
        scene["table_edge"] = ctx_edge
    # things on top of other things, in dependency order
    for _ in range(3):
        for it in ground:
            if it.rel == "on" and it.bound is not None and hasattr(it.bound, "x"):
                b = it.bound
                sibs = [o for o in ground if o.bound is b and o.rel == "on"]
                j = sibs.index(it)
                spread = min(b.w * .7, sum(o.w for o in sibs))
                it.x = b.x - spread / 2 + (j + .5) * spread / len(sibs) if len(sibs) > 1 else b.x
                if getattr(it, "stacked", False):
                    it.x = b.x + it.rng.uniform(-.06, .06) * b.w
                    it.h, it.w = b.h, b.w
                    it.y = b.y - b.h * .4   # rule: stacked copies step up by their thickness, not their full box
                    continue
                if b.concept in ("tree", "pine"):
                    it.x = b.x + b.w * .22 * (1 if j % 2 == 0 else -1)
                it.y = b.y - b.h * (1.0 if getattr(it, "stack_top", False) else b.info["on_top"])   # rule: "above" rests on the very top
                _mt = H * .17 / max(1.0, float(it.info.get("aspect", 1.0) or 1.0) / 1.5) ** .5   # (combos: wide flat things by size)
                if it.h < _mt and getattr(b, "implicit", False):
                    # rule: things on an added table are what the prompt asked for: keep them big enough to read
                    k = _mt / it.h
                    it.h *= k
                    it.w *= k
                    if len(sibs) > 1 or it.w > b.w * .9:
                        it.x = b.x - b.w * .35 + (j + .5) * b.w * .7 / len(sibs)
                if it.h < _mt * .94 and getattr(it, "stack_top", False):   # rule: a stacked thing stays big enough to see
                    k = _mt * .94 / it.h
                    it.h *= k
                    it.w *= k
                if it.h > b.h * 1.2 and not getattr(it, "riding", False) and it.ent == subj.ent and float(b.info.get("aspect", 1) or 1) >= 2.2 \
                        and b.bound is None and _E.get("flatsup", "1") != "0":
                    # rule (night, scene): a subject lying on a wide flat support (a dragon on its hoard, a cat on a
                    # rug) keeps its size; the support spreads out under it instead of shrinking the subject to a speck
                    k = min(it.w * 1.25 / max(1e-6, b.w), W * .95 / max(1e-6, b.w))
                    if k > 1:
                        b.w *= k
                        b.h *= k
                        it.y = b.y - b.h * b.info["on_top"]
                        trace.append("layout: %s spreads under the %s (x%.1f)" % (b.concept, it.concept, k))
                    continue
                flat_ = _E.get("flatpad", "1") != "0" and float(b.info.get("aspect", 1) or 1) >= 2.5 and b.info.get("on_top", 1) <= .5
                # (night characters 2, flatpad): standing on a rug / in a puddle is not sitting on a box - no shrink
                if flat_ and b.concept in ("lily pad", "puddle") and it.w > b.w * .7 and len(sibs) == 1:
                    k = it.w * 1.4 / b.w   # (flatpad) the pad / puddle grows round its stander, not the stander shrinks
                    b.w *= k
                    b.h *= k
                    it.y = b.y - b.h * b.info["on_top"]
                if it.h > b.h * 1.2 and not getattr(it, "riding", False) and not flat_ and getattr(b, "attach_kind", None) != "ballsupport":   # rule: a rider can't dwarf what it sits on (except real riders)
                    s = b.h * 1.2 / it.h
                    it.h *= s
                    it.w *= s
    SEATS = {"chair", "couch", "bench", "bed", "wheelchair", "toilet", "horse", "bicycle", "motorcycle", "camel", "elephant", "snowmobile"}
    for it in ground:
        if it.rel == "on" and it.bound is not None:
            if it.concept == "person" and it.bound.concept in SEATS and it.pose in (None, "standing"):
                it.pose = "sitting"   # rule: a person on a seat sits
            trace.append("layout: %s sits on %s at y=%.0f" % (it.concept, it.bound.concept, it.y))
        elif it.rel in ("behind", "in_front_of") and it.bound is not None and hasattr(it.bound, "x"):
            b = it.bound
            _x0 = it.x   # wave 20 (contact, cx_follow; phys-001): the rider / held thing moves with its host below
            sib = [o for o in ground if o.bound is b and o.rel == it.rel]
            if (it.attrs or {}).get("toy"):   # (wave 16 form, toyscale) toy blocks: a row on the floor beside the child's knees
                j = sib.index(it)
                it.x = b.x + (1 if b.facing != "left" else -1) * (b.w * .28 + (j + .5) * it.w * 1.08)
            elif len(sib) > 1:   # rule: several things in front of / behind one thing spread out in a row
                j = sib.index(it)
                span = sum(o.w for o in sib) * 1.1
                it.x = b.x - span / 2 + (j + .5) * span / len(sib)
            else:
                it.x = b.x + (b.w * .3 + it.w * .25) * (1 if it.k % 2 == 0 else -1)
            if _E.get("cx_follow", "1") != "0" and abs(it.x - _x0) > 1e-6:
                n_ = move_subtree(it, insts, it.x - _x0, 0.0)
                if n_:
                    trace.append("layout: %s moved %s its host; %d carried thing(s) moved with it" % (it.concept, it.rel.replace("_", " "), n_))
    if _E.get("cx_follow", "1") != "0":
        record_seats(insts)
    for s, rel, o in order:
        A = [it for it in insts if it.ent == s and hasattr(it, "x")]
        B = [it for it in insts if it.ent == o and hasattr(it, "x")]
        if not A or not B:
            continue
        b = B[0]
        if b.rel == "on" and b.bound is not None and hasattr(b.bound, "x") and A[0].rel != "on":
            b = b.bound   # rule: "right of the sandwich (on a table)" = beside the table, clear of its legs
        for a in A:
            if rel == "left_of" and a.x > b.x - (a.w + b.w) * .3:
                a.x = b.x - (a.w + b.w) * .5
            if rel == "right_of" and a.x < b.x + (a.w + b.w) * .3:
                a.x = b.x + (a.w + b.w) * .5
            # rule: if that pushes the thing out of frame, slide the reference (and what sits on it) the other way
            over = (a.x + a.w / 2 - W) if rel == "right_of" else (a.w / 2 - a.x) if rel == "left_of" else 0
            if over > 0:
                shift = -over if rel == "right_of" else over
                a.x += shift
                movers = [b] + [o for o in insts if getattr(o, "bound", None) is b]
                for m in movers:
                    if hasattr(m, "x"):
                        m.x += shift
    # flying things: in the sky band; subject flyers get big
    for it in flying:
        it.d = 0
        big = it is subj or it.ent == subj.ent or any(getattr(o, "bound", None) is it and o.rel in ("on", "riding") for o in insts)   # (night: a flyer carrying a rider is a main subject)
        nfly = sum(1 for o in flying if o.ent == it.ent)
        base = H * (.3 if place == "sky" else .26) / (1 + .35 * (nfly - 1)) if big else H * .12
        it.h = base * min(1.6, (it.world_h / it.info["height"]) ** .5)
        if it.info["aspect"] < 1:   # rule: tall narrow flyers (balloons) are sized by their long side, like wide ones
            it.h /= it.info["aspect"] ** .5
        # rule: big flyers (dragons, planes, balloons) are drawn bigger than birds and butterflies
        it.h *= max(1.0, min(1.7, (it.info["height"] / .5) ** .25))
        if big:
            it.h = min(it.h, H * .6)
        it.w = it.h * it.info["aspect"]
    # (night, scene: a flyer bound to another flyer - "a girl flying on the back of a giant bird" - is placed after its
    # host; before, the host had no position yet and the free-flyer branch crashed looking the rider up)
    for i, it in enumerate(sorted(flying, key=lambda o: o.bound is not None and o.bound in flying)):
        big = it is subj or it.ent == subj.ent
        if it.bound is not None and hasattr(it.bound, "x") and it.bound in flying and it.rel in ("on", "riding") \
                and it.bound.info.get("animal"):
            # rule: a rider on a flying creature sits on its back (not in clear air above it)
            b = it.bound
            if it.h > b.h * .7:
                k_ = b.h * .7 / it.h
                it.h *= k_
                it.w *= k_
            it.x = b.x - b.w * .05
            it.y = b.y - b.h * .55
            it.pose = "flying"
            it.riding = True
        elif it.bound is not None and hasattr(it.bound, "x"):
            sib = [o for o in flying if o.bound is it.bound]
            j = sib.index(it)
            it.x = it.bound.x + (j - (len(sib) - 1) / 2) * it.w * 1.15
            it.y = max(it.h * 1.05, it.bound.y - it.bound.h - it.h * .5)   # rule: clear air between a flyer and what it's above
        elif getattr(it, "wall_hung", False):
            riders_ = [o for o in insts if o.bound is it and o.rel == "on"]
            it.h = min(it.h, y0 * .45) if not riders_ else min(H * .55, y0 * .95)   # rule: a sill someone sits on is big
            if it is subj and len(scene["entities"]) == 1 + sum(1 for e in scene["entities"] if e.get("implicit") or e.get("worn_on") is not None):
                it.h = max(it.h, min(H * .45, y0 * .9))   # rule: a wall-hung thing that is the whole prompt is drawn large
            if riders_:
                it.wall_y = y0 * .05 + it.h
            it.w = it.h * it.info["aspect"]
            it.x = W * (.5 + .22 * (1 if it.rng.random() < .5 else -1)) if len(insts) > 1 else W / 2
            it.y = getattr(it, "wall_y", y0 * .2 + it.h)
        else:
            sib = [o for o in flying if o.bound is None or o is it]
            j = sib.index(it)
            tot = sum(o.w for o in sib)
            if tot > W * .9:   # rule: flyers never overlap; shrink the flock to fit the width
                k = W * .9 / tot
                it.h *= k
                it.w *= k
            it.x = W * (j + 1) / (len(sib) + 1) + it.rng.uniform(-.03, .03) * W
            top = it.h * 1.1
            bot = (y0 - H * .02) if ground else H * .8
            it.y = top + (bot - top) * (.35 + .3 * it.rng.random()) if not (big and not ground) else H * .5 + it.h * .5
            if big and not ground and place not in ("sky", "space", "underwater") + ROOMS + ("table", "studio"):
                it.y = max(it.h + H * .03, y0 - H * .04)   # rule: a lone flyer outdoors hangs above the horizon, clearly airborne
            if len(sib) > 1:   # rule: a flock staggers in height
                it.y += (it.h * .35) * (1 if j % 2 else -1)
    for s, rel, o in order:   # left/right for flyers
        A = [it for it in flying if it.ent == s]
        B = [it for it in insts if it.ent == o and hasattr(it, "x")]
        for a in A:
            if B and rel == "left_of" and a.x > B[0].x:
                a.x = B[0].x - (a.w + B[0].w) * .5
            if B and rel == "right_of" and a.x < B[0].x:
                a.x = B[0].x + (a.w + B[0].w) * .5
    # rule: held things go in the holder's hand (umbrellas over the head), sized to the holder, drawn after it
    for it in insts:
        hb = getattr(it, "held_by", None)
        if hb is None or hb not in first:
            continue
        hold = first[hb]
        if not hasattr(hold, "x"):
            continue
        side = 1 if hold.facing != "left" else -1
        it.pose = it.pose if it.pose != "flying" else None
        if it.concept in ("kite", "balloon"):   # rule: held kites and balloons fly up on their string
            it.h = hold.h * (.5 if it.concept == "kite" else .35)
            it.w = it.h * it.info["aspect"]
            it.x = hold.x + side * hold.w * (1.2 if it.concept == "kite" else .5)
            it.y = hold.y - hold.h * (1.25 if it.concept == "kite" else 1.0) + it.h
            it.y = max(it.y, it.h + H * .02)
            it.pose = "flying"
        elif it.concept == "umbrella":
            it.h = hold.h * .8
            it.w = it.h * it.info["aspect"]
            it.x = hold.x + side * hold.w * .2
            it.y = hold.y - hold.h * .58   # rule: the canopy clears the head
        elif hold.concept != "person":
            # rule: an animal holding / reading something holds it in front of its chest, about a third of its size
            it.h = max(H * .08, hold.h * .32) if not scene["entities"][it.ent].get("mouth_size") else max(H * .04, hold.h * .2)
            it.w = it.h * it.info["aspect"]
            it.x = hold.x + side * hold.w * .3
            it.y = hold.y - hold.h * .25
        else:
            it.h = max(H * .07, min(hold.h * .45, hold.h * it.info["height"] / max(.3, hold.info["height"]) * 1.5))
            it.w = it.h * it.info["aspect"]
            if _cx_on("cx_hold"):
                _cx_size(it, hold, H, trace)   # wave 20 (contact, phys-023): true size against the hand
            it.x = hold.x + side * (hold.w * .5 + it.w * .3)
            it.y = hold.y - hold.h * .38 + it.h * .5
        it.bound, it.rel, it.d = hold, "on", hold.d
        hold.holding = it.concept   # the person concept poses its arms for this and reports inst.hand
        trace.append("layout: %s held by %s" % (it.concept, hold.concept))
    # wearables: (kind, size as fraction of wearer height for person, for animal, anchor height fraction)
    WEAR = {"hat": ("head", .17, .32, 1.0), "crown": ("head", .12, .26, 1.0), "headphones": ("head", .12, .26, .93),
            "sunglasses": ("eyes", .05, .12, .9), "tie": ("chest", .2, .22, .7), "scarf": ("neck", .1, .2, .8),
            "backpack": ("back", .3, .32, .65), "watch": ("wrist", .05, .1, .45), "t shirt": ("chest", .3, .35, .72)}
    for it in insts:
        wb = getattr(it, "worn_by", None)
        if wb is None or wb not in first or not hasattr(first[wb], "x"):
            continue
        w8 = first[wb]
        kind, sp, sa, anchor = WEAR.get(it.concept, ("head", .15, .28, 1.0))
        side = 1 if w8.facing != "left" else -1
        person = w8.concept == "person"
        it.h = max(H * .04, w8.h * (sp if person else sa))
        it.w = it.h * it.info["aspect"]
        HEAD = HEAD_ANCHOR   # rule: head anchors per concept (module level, shared with pydraw/contact.py)
        CHILD = {"child", "kid", "boy", "girl", "children", "kids", "boys", "girls", "schoolboy", "schoolgirl", "toddler"}
        hxf, htf = HEAD.get(w8.concept, (.36, .98))
        if person:
            htf = .64 if getattr(w8, "word", "") in CHILD else .42 if getattr(w8, "word", "") in ("baby", "infant", "babies") else 1.0
            hxf = 0
        top = w8.y - w8.h * htf
        if person:
            hx = w8.x + (side * w8.w * -.3 if kind == "back" else 0)
        else:   # rule: an animal's head is at the front-top of its box
            hx = w8.x + side * w8.w * (hxf if kind in ("head", "eyes") else hxf * .7 if kind in ("neck", "chest") else -.1)
            anchor = anchor * htf
        it.x = hx
        if kind == "head":
            it.y = top + it.h * .45 + (0 if person else w8.h * .02)
        else:
            it.y = w8.y - w8.h * anchor + it.h * .5
        it.bound, it.rel, it.d = w8, "on", w8.d
        it.facing = w8.facing
        it._worn_at = (w8, it.x - w8.x, it.y - w8.y, w8.h, it.h)   # (night characters 3, wornfix) re-anchored below
        trace.append("layout: %s worn by %s on the %s" % (it.concept, w8.concept, kind))
    for it in ground:
        if getattr(it, "wrap", False) and it.bound is not None and hasattr(it.bound, "x"):
            it.x = it.bound.x
            it.y = it.bound.y + 1
            it.d = it.bound.d - 1e-3
    for it in ground:
        if it.pose == "jumping" and it.rel != "on":
            # rule: a jumping thing is lifted off the ground by a third of its height; its shadow stays below
            it.ground_y = it.y
            it.y -= it.h * .32
    anchors = [it for it in ground if it not in scatter and hasattr(it, "x") and it.rel != "on"]
    if scatter and anchors:
        xs0 = min(a.x - a.w / 2 for a in anchors)
        xs1 = max(a.x + a.w / 2 for a in anchors)
        yc = max(a.y for a in anchors)
        xc, rx = (xs0 + xs1) / 2, min(W * .46, (xs1 - xs0) / 2 + W * .1)
        ry_f, ry_b = min(H * .97 - yc, H * .035), min(yc - y0 - H * .02, H * .08)
        n_ = len(scatter)
        for k, it in enumerate(scatter):
            # rule: most lie just behind / among the others, a third just in front (never a wall hiding the subject)
            a = math.pi * (k + .5) / n_ * 2 + it.rng.uniform(-.2, .2)
            front_ = k % 3 == 2
            yy = yc + (ry_f if front_ else -ry_b) * abs(math.sin(a)) * it.rng.uniform(.5, 1.0)
            yy = max(y0 + H * .02, min(H * .97, yy))
            it.d = focal * cam / max(.5, yy - y0)
            project(it, focal, cam, y0)
            it.x = max(it.w / 2, min(W - it.w / 2, xc + rx * math.cos(a) * it.rng.uniform(.75, 1.05)))
        trace.append("layout: %d small things scattered round the others" % n_)
    # rule: final size floor: every named ground thing is at least 12% of the frame tall (grown in place)
    for it in ground:
        if hasattr(it, "h") and it.h < H * .12 and not getattr(it, "stacked", False) and getattr(it, "worn_by", None) is None \
                and getattr(it, "held_by", None) is None and not it.implicit \
                and not ((it.attrs or {}).get("small_count") and it.h >= H * .045 and "smallcount" not in os.environ.get("PYDRAW_LANG_OFF", "")):
            # (language shift 3, knob smallfloor: counted small things grow to 4.5% only - marbles drew knee-high)
            fl = .045 if (it.attrs or {}).get("small_count") and "smallfloor" not in os.environ.get("PYDRAW_LANG_OFF", "") else .12
            k = H * fl / it.h
            it.h *= k
            it.w *= k
    # rule: something resting on a flying thing travels with it (drawn just above it)
    for it in insts:
        if not hasattr(it, "x") and it.bound is not None and hasattr(it.bound, "x") and it.bound.pose == "flying":
            # wave 19 (content, ct_restpose): a sleeping / sitting / lying animal on a wall-hung thing (a windowsill) keeps its
            # rest pose; "flying" only means it is placed with its host, not on the ground (w16_4, w16_26 stood up)
            _rest = getattr(it, "pose", None) in ("sleeping", "sitting", "lying", "perched") and getattr(it.bound, "wall_hung", False) \
                and os.environ.get("PYDRAW_EXP", "").find("ct_restpose=0") < 0
            it.pose, it.rel = (it.pose if _rest else "flying"), "above"
            if it.h > it.bound.h * .75:   # rule: a thing sitting on a hung/flying thing is scaled to fit it
                k = it.bound.h * .75 / it.h
                it.h *= k
                it.w *= k
            it.x = it.bound.x
            it.y = it.bound.y - it.bound.h * min(.9, it.bound.info["on_top"]) + (it.h * .05 if it.bound.info["on_top"] < .2 else 0)
            trace.append("layout: %s rides the flying %s" % (it.concept, it.bound.concept))
    for it in insts:   # safety net: nothing is ever left unplaced
        if not hasattr(it, "x"):
            it.x, it.y = W / 2, H * .85
            if not hasattr(it, "h"):
                it.h = H * .3
                it.w = it.h * it.info["aspect"]
            trace.append("layout: %s had no placement -> centre" % it.concept)
    for it in insts:
        if hasattr(it, "x"):
            half = min(it.w / 2, W * .47)
            it.x = max(half, min(W - half, it.x))
    if scene.get("framing") == "close" and len([e for e in scene["entities"] if e.get("worn_on") is None]) == 1 and len(insts) == 1 and ground:
        # rule: close-up / portrait framing fills the frame with the subject; people are cropped to head and shoulders
        it = ground[0]
        k = (H * (2.1 if it.concept == "person" else .9)) / it.h
        it.h *= k
        it.w *= k
        it.x = W / 2
        it.y = (H + it.h * .55) if it.concept == "person" else H * .97
        if it.w > W * 1.1 and it.concept != "person":
            s2 = W * 1.0 / it.w
            it.h *= s2
            it.w *= s2
        if (getattr(it, "attrs", None) or {}).get("text"):
            # rule (wave 12): a carrier of writing stays whole in the frame (its writing must not be cropped)
            s2 = min(1.0, W * .9 / it.w, H * .86 / it.h)
            it.h, it.w, it.y = it.h * s2, it.w * s2, H * .95
        trace.append("layout: close-up framing (subject h=%.0f)" % it.h)
    from .characters import frame as _char_frame   # wave 12: a lone character is the subject (big enough for its face)
    _char_frame(scene, insts, W, H, trace)
    try:   # wave 20 (contact): interaction contacts - hand targets, seats, lines (knobs cx_*, default OFF)
        from .contact import post as _contact_post
        _contact_post(insts, scene, W, H, y0, trace)
    except Exception as _ex:
        trace.append("layout: contact skipped (%s)" % str(_ex)[:80])
    for it in ground:
        it.haze = max(0, min(.5, (it.d / (d_s * 6)) ** 1.2 * .5)) if place not in tuple(_INDOOR) + ("space", "underwater") else 0
    for it in insts:   # rule: absolute sides ("a dog on the left")
        if getattr(it, "side", None) and hasattr(it, "x") and it.bound is None:
            it.x = {"left": W * .25, "right": W * .75, "center": W * .5}[it.side]
    if scene.get("arrange") == "facing":   # rule: facing each other = left one faces right, right one faces left
        placed = sorted([it for it in insts if hasattr(it, "x")], key=lambda i: i.x)
        if len(placed) >= 2:
            placed[0].facing, placed[-1].facing = "right", "left"
    for it in insts:
        if getattr(it, "face_target", None) is not None and it.ent in first and it.face_target in first:
            tx = first[it.face_target].x
            it.facing = "right" if tx > it.x else "left"
    for it in insts:
        if it.facing is None:
            if abs(it.x - W / 2) < W * .08:
                it.facing = "left" if it.rng.random() < .5 else "right"
            else:
                it.facing = "left" if it.x > W / 2 else "right"
    from .stage import post as _stage   # night (scene): watcher in the foreground, opponents face, fed birds on the ground
    from .attach import layout_rule as _attach
    for _f in (_stage, _attach):
        try:
            _f(insts, scene, W, H, y0, trace)
        except Exception as _ex:   # a staging rule must never take the picture down
            trace.append("layout: %s skipped (%s)" % (_f.__module__, str(_ex)[:80]))
    from .perch import layout_rule as _perch
    _perch(insts, W, H, trace)
    if _E.get("shoulders2", "1") != "0":
        # wave 16 gesture: a shoulder rider was placed on its carrier in characters.stage, then the framing rescaled the
        # carrier alone (the child ended inside the parent's body or above the frame). Re-seat it; if the child's head
        # leaves the frame, scale the pair about the carrier's feet.
        for it in insts:
            hold = getattr(it, "_carrier", None)
            if hold is None or not getattr(it, "shoulder_ride", False):
                continue
            top = hold.y - hold.h * (.83 + .9 * .75)
            if top < H * .03:
                kk = max(.4, (hold.y - H * .03) / max(1e-6, hold.h * (.83 + .9 * .75)))
                hold.w *= kk
                hold.h *= kk
            k_ = hold.h * .9 / max(it.h, 1e-6)
            it.h *= k_
            it.w *= k_
            fh = -1 if hold.facing == "left" else 1
            it.x, it.y = hold.x - fh * hold.h * .05, hold.y - hold.h * .83
            if getattr(hold, "reach", None):
                hold.reach = {"front": (it.x + fh * hold.h * .08, hold.y - hold.h * .7),
                              "back": (it.x - fh * hold.h * .03, hold.y - hold.h * .7)}
            trace.append("layout: shoulder rider re-seated on its carrier")
    if _E.get("wornfix", "1") != "0":
        # (night characters 3, wornfix; critic C32): a wearer moved / rescaled after its worn things were anchored (a dog
        # put into the driver's seat of a car) takes them along - the sunglasses were left floating in the sky
        for it in insts:
            wa = getattr(it, "_worn_at", None)
            if wa is None or it.bound is not wa[0]:
                continue
            w8, dx, dy, h0, ih0 = wa
            k_ = w8.h / max(h0, 1e-6)
            if abs(w8.y - (it.y - dy * k_)) > .5 or abs(k_ - 1) > .01:
                it.x, it.y = w8.x + (dx if w8.facing == it.facing else -dx) * k_, w8.y + dy * k_
                oh_ = max(it.h, 1e-6)
                it.h = ih0 * k_
                it.w *= it.h / oh_
                it.facing = w8.facing
                trace.append("layout: %s follows its wearer %s" % (it.concept, w8.concept))
        for it in insts:
            # (wornfix) a thing an animal holds in its mouth sits on the side it finally faces (the holding pass ran
            # before "bringing a stick to its owner" turned the dog to its owner: the stick was behind its tail)
            hb = it.bound if getattr(it, "held_by", None) is not None else None
            if hb is None or hb.concept == "person" or (getattr(hb, "attrs", None) or {}).get("anthro") or not hasattr(it, "x"):
                continue
            side = 1 if hb.facing != "left" else -1
            if (it.x - hb.x) * side < 0:
                it.x = hb.x + side * abs(it.x - hb.x)
                trace.append("layout: %s turned to the %s's front" % (it.concept, hb.concept))
    try:   # wave 13 (director): shot, depth staging, thirds + lead room, horizon off the head (pydraw/director.py)
        from .director import post as _direct
        y0 = _direct(insts, scene, W, H, y0, trace)
    except Exception as _ex:
        trace.append("layout: director skipped (%s)" % str(_ex)[:80])
    try:   # wave 19 (compose): thumbnail search over camera moves, horizon / placement / tangent rules (pydraw/thumbs.py)
        from . import thumbs as _thumbs
        y0 = _thumbs.search(insts, scene, W, H, y0, trace)
        trace.append(_thumbs.geom_line(insts, scene, W, H, y0))
    except Exception as _ex:
        trace.append("layout: thumbs skipped (%s)" % str(_ex)[:80])
    if _E.get("cx_follow", "1") != "0":
        reseat(insts, trace)
    from .contact import finalize as _cx_final   # wave 20 (contact): hand targets follow the framing moves (knobs cx_*)
    _cx_final(insts, trace)
    for it in insts:
        trace.append("layout: %r" % it)
    return insts, y0


# ---- wave 20 (contact): the support tree (phys-001, persp-020). A thing seated on / riding / resting on a host is a
# child in a tree; any later move of the host carries the whole subtree, and the end of layout re-seats a child whose
# host was moved without it (the knight left floating beside the horse that "in front of a castle" moved 280 px).
CARRIED = ("on", "above")


def children(host, insts):
    return [o for o in insts if getattr(o, "bound", None) is host and o.rel in CARRIED and o is not host]


def move_subtree(host, insts, dx, dy, seen=None):
    """move every thing carried by host (recursively) by dx, dy; returns how many moved"""
    seen = seen if seen is not None else {id(host)}
    n = 0
    for o in children(host, insts):
        if id(o) in seen or not hasattr(o, "x"):
            continue
        seen.add(id(o))
        o.x += dx
        o.y += dy
        n += 1 + move_subtree(o, insts, dx, dy, seen)
    return n


def record_seats(insts):
    """remember where each carried thing sits on its host, in host-height units (after the seating pass), and where the
    thing itself was then (so a later deliberate placement of the child - a perch limb, an attach rule - is respected)"""
    for o in insts:
        b = getattr(o, "bound", None)
        if b is None or o.rel != "on" or not hasattr(o, "x") or not hasattr(b, "x") or getattr(o, "attach_kind", None) \
                or getattr(o, "held_by", None) is not None or getattr(o, "worn_by", None) is not None or b.pose == "flying":
            continue
        hh = max(1e-6, b.h)
        o._seat_at = (b, (o.x - b.x) / hh, (o.y - b.y) / hh, o.h / hh, b.facing, (o.x, o.y, o.h))


def reseat(insts, trace, tol=1.5):
    """end of layout: a carried thing left behind by its host (moved or clamped differently) goes back on its seat.
    Only the position follows the host; the thing keeps its own size (a perched owl is never scaled with its branch).
    A host re-laid to fit the thing (perch limb, attach rule) is left as that rule made it."""
    for o in insts:
        sa = getattr(o, "_seat_at", None)
        if sa is None or getattr(o, "bound", None) is not sa[0] or o.rel != "on":
            continue
        b, fx, fy, fh, bf, (ox0, oy0, oh0) = sa
        if getattr(b, "perch", False) or getattr(o, "perch", False) or getattr(o, "attach_kind", None) \
                or getattr(b, "attach_kind", None):
            continue   # the host was re-laid to fit the thing (a perch limb drawn under the owl, an attach rule): keep it
        mirror = -1 if (bf in ("left", "right") and b.facing in ("left", "right") and bf != b.facing) else 1
        wx, wy = b.x + mirror * fx * b.h, b.y + fy * b.h
        if abs(o.x - wx) <= tol and abs(o.y - wy) <= tol:
            continue
        dx, dy = wx - o.x, wy - o.y
        o.x, o.y = wx, wy
        move_subtree(o, insts, dx, dy)
        trace.append("layout: %s re-seated on its host %s (moved %.0f,%.0f px, own size kept)" % (o.concept, b.concept, dx, dy))


def project(it, focal, cam, y0):
    it.h = focal * it.world_h / it.d
    it.w = it.h * it.info["aspect"]
    it.y = y0 + focal * cam / it.d


def place_unit(u, x, uw, trace):
    head = u[0]
    under = [m for m in u[1:] if m.rel == "under"]
    nxt = [m for m in u[1:] if m.rel in ("next_to", "left_of", "right_of")]
    if nxt:
        free = [m for m in nxt if m.rel == "next_to"]
        left = [m for m in nxt if m.rel == "left_of"] + [m for i, m in enumerate(free) if i % 2 == 1]
        right = [m for m in nxt if m.rel == "right_of"] + [m for i, m in enumerate(free) if i % 2 == 0]
        cur = x
        for m in left:
            m.x = cur + m.w / 2
            cur += m.w * 1.05
        head.x = cur + head.w / 2
        cur += head.w
        for m in right:
            m.x = cur + m.w * .05 + m.w / 2
            cur += m.w * 1.05
    else:
        head.x = x + uw / 2
    if under:
        tot = sum(m.w for m in under) * 1.05
        cur = head.x - tot / 2
        for m in under:
            m.x = cur + m.w / 2
            m.y = head.y + 1
            cur += m.w * 1.05
        trace.append("layout: %d under %s, spread over %.0fpx" % (len(under), head.concept, tot))
