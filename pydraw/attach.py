"""Attachments (night round 1, scene lane): things that live ON other things, not beside them.

  flags     "a castle with a waving flag", "a lighthouse with a flag on top", "a sailboat with a red flag",
            "a sandcastle with a flag": the flag flies from the host's top (a tower, the keep, the roof peak) or is
            hoisted up a mast; "a flag on a pole" = the flag's own pole IS the pole (one tall flagpole).
  signs     "a bakery with a sign that says BREAD": the sign board is mounted on the building's front, no posts.
  hanging   "a lantern hanging from a branch / tree": a branch becomes a limb reaching in from the frame edge, the
            lantern hangs below it on a cord; on a tree it hangs under the canopy.

Two hooks: relations(scene, trace) runs before the layout builds instances (a "with" / "hanging from" phrase becomes
an "on" binding, so the layout does not reserve a side-by-side slot), and layout_rule(...) runs at the end of the
layout and places the attached thing on its anchor. 3D reads inst.attach in pydraw3d/attach.py (anchors are found on
the host's SDF). Knob: PYDRAW_EXP attach=0 restores the old side-by-side placement.
rule: everything keys on sentence shape + concept facts (size, animal, building family), never on prompt lists."""
import os
import re

from .registry import CONCEPTS

_EXP = dict(kv.split("=") for kv in os.environ.get("PYDRAW_EXP", "").split(",") if "=" in kv)


_FULL = "fullof" not in os.environ.get("PYDRAW_LANG_OFF", "").split(",")   # language shift 3: "a jar full of marbles"


def enabled():
    return _EXP.get("attach", "1") != "0"


FLAG_WORDS = {"flag", "banner", "pennant", "flags", "banners", "pennants", "standard", "ensign", "jolly roger"}
POLE_CONCEPTS = {"post", "pole", "flagpole", "mast"}
POLE_WORDS = {"pole", "flagpole", "flag pole", "mast", "staff", "post"}
HANG_VERBS = r"(hanging|hangs|hung|hang|dangling|dangles|suspended|swinging)"
PERCH_HOSTS = {"branch", "bough", "limb", "twig", "tree branch"}
TREE_HOSTS = {"tree", "oak", "pine", "willow", "birch", "maple", "palm tree", "cherry tree"}
SIDE_WORDS = r"\b(next to|beside|near|alongside|by|behind|in front of|left of|right of)\b"

# flag anchors per host: (x as a fraction of the width from the centre (x facing), height fraction, mode, flag size
# as a fraction of the host height). mode "top" = the pole stands on the anchor; "hoist" = the pole runs down the
# mast and its top is at the anchor
FLAG_ANCHOR = {
    "castle": (0.0, .71, "top", .42), "tower": (0.0, .93, "top", .3), "lighthouse": (0.0, .9, "top", .24),
    "house": (0.0, .97, "top", .4), "church": (-.15, .6, "top", .3), "windmill": (0.0, .86, "top", .3),
    "boat": (-.02, 1.0, "hoist", .36), "pirate ship": (0.0, 1.0, "hoist", .22), "tent": (0.0, .95, "top", .38),
    "igloo": (0.0, .95, "top", .45), "barn": (0.0, .98, "top", .4), "red barn": (0.0, .98, "top", .4),
    "skyscraper": (0.0, .98, "top", .12), "treehouse": (0.0, .98, "top", .3),
}
NOSAIL = ("rowboat", "row boat", "canoe", "kayak", "dinghy", "raft", "motorboat", "speedboat", "fishing boat", "rowing boat", "paddle boat")
SEAT_VEHICLES = {"car": (-.1, .42, .8), "truck": (.28, .55, .5), "pickup truck": (.25, .5, .55), "bus": (.3, .47, .45),
                 "tractor": (-.08, .55, .8), "go kart": (0.0, .5, .7), "train": (.35, .55, .35),
                 "boat": (-.05, .25, .4), "rowboat": (0.0, .5, .6), "canoe": (0.0, .5, .6)}   # (seat x toward the front, door line, rider h) as fractions
BACK_WEAR = {"backpack", "rucksack", "knapsack", "quiver", "cape", "guitar", "bag", "sack", "basket"}
TOPPERS = {"weather vane", "weathervane", "antenna", "satellite dish", "star", "angel", "rooster", "cross", "spire", "lightning rod",
           "chimney", "bell", "crown", "cherry", "candle", "topper"}
NESTS = {"bird nest", "nest", "birds nest", "bird's nest"}
PEGS = {"coat rack", "hook", "peg", "nail", "hat stand", "coat hook", "hanger", "clothesline", "washing line"}
OVER_HOSTS = {"dining table", "table", "desk", "bed", "counter", "kitchen table", "pool table", "bar", "crib", "piano", "stove"}
SHELTERS = {"mushroom", "toadstool", "leaf", "umbrella", "lily pad", "giant leaf"}
BALLS = {"ball", "beach ball", "soccer ball", "football", "basketball", "circus ball", "yarn ball"}
CONTAINERS_GLASS = {"bottle", "jar", "snow globe", "snowglobe", "terrarium", "light bulb", "lightbulb", "glass jar", "fishbowl",
                    "fish bowl", "glass", "vase", "globe", "lantern", "teacup", "cup", "mug"}
MOUNTABLE = {"clock", "window", "door", "sign", "poster", "painting", "plaque", "mirror", "shield", "wreath", "birdhouse",
             "lamp", "lantern", "horseshoe", "mailbox", "picture", "frame", "banner"}
WALLS = {"wall", "fence", "brick wall", "stone wall"}
CLIMBERS = {"owl", "bird", "squirrel", "cat", "kitten", "monkey", "koala", "sloth", "parrot", "raccoon", "chameleon",
            "lemur", "chimpanzee", "orangutan", "leopard", "snake", "eagle", "crow", "robin", "toucan", "woodpecker", "bat"}
# mounted things: (centre height as a fraction of the host, width as a fraction of the host width)
FRONT_ANCHOR = {"door": (.68, .5), "tower": (.68, .62), "lighthouse": (.45, .5), "house": (.42, .25), "tree": (.2, .14), "pine": (.15, .14),
                "wall": (.55, .3), "fence": (.55, .3), "church": (.62, .14), "castle": (.45, .18), "barn": (.6, .2), "red barn": (.6, .2)}
# where a sign board sits on a building front: board centre height fraction, board width fraction
SIGN_ANCHOR = {"house": (.38, .42), "red barn": (.5, .4), "barn": (.5, .4), "church": (.35, .4)}


def is_flag(concept):
    c = CONCEPTS.get(concept, {})
    return concept in ("flag", "banner", "pennant") or (c.get("sim") or {}).get("kind") == "flag" \
        or (c.get("open_vocab") or {}).get("family") == "flag"


def is_building(concept):
    c = CONCEPTS.get(concept, {})
    if c.get("animal") or concept == "person":
        return False
    fam = (c.get("open_vocab") or {}).get("family")
    if fam in ("building", "house", "tower", "castle", "temple", "barn", "shop"):
        return True
    return c.get("row") in ("back", "mid") and c.get("height", 0) >= 4 and c.get("aspect", 0) >= .6 \
        and c.get("setting") in ("field", "street", "beach", "snow", "farm") and not c.get("flying")


def _word(e):
    return (e.get("word") or e["concept"]).lower()


def _pos(text, e):
    """index of the entity's word in the text (first occurrence of its last word), or -1 (the variation pass may have
    swapped the word for a variant, "tree" -> "birch": then the concept name is looked up)"""
    for w in (_word(e).split()[-1], e["concept"].split()[-1]):
        m = re.search(r"\b%ss?\b" % re.escape(w.rstrip("s")), text)
        if m:
            return m.start()
    return -1


def relations(scene, trace):
    """pre-layout: rewrite the bindings of attached things (see module doc)"""
    if not enabled():
        return
    if any(e["concept"] == "roof" for e in scene["entities"]) and not any(is_building(e["concept"]) and e["concept"] != "roof" for e in scene["entities"]):
        # rule: "a cat stuck on a roof" - a roof is the top of a house, not a slab lying on the grass
        for e in scene["entities"]:
            if e["concept"] == "roof" and "house" in CONCEPTS:
                e["concept"], e["word"] = "house", "house"
                trace.append("attach: a roof alone -> the house it tops")
    _peek_window(scene, trace)
    try:
        _shop_front(scene, trace)
    except Exception as ex:   # a staging rule must never take the render down
        trace.append("attach: shop front skipped (%s)" % str(ex)[:80])
    ents, rels = scene["entities"], scene["relations"]
    text = (scene.get("text") or "").lower()
    side = re.search(SIDE_WORDS, text)
    new = []
    drop = []
    changed = False
    if any(e["concept"] == "treehouse" for e in ents):
        # rule: "a treehouse ... in a big oak tree": the treehouse is drawn with its own tree, a second one is a twin
        for i, e in enumerate(ents):
            if e["concept"] in TREE_HOSTS and e.get("count", 1) == 1 and any(i in (s_, o_) for s_, r_, o_ in rels):
                drop.append(i)
                trace.append("attach: the treehouse brings its own %s" % _word(e))
                changed = True
    for s, rel, o in rels:
        if s >= len(ents) or o >= len(ents):
            new.append((s, rel, o))
            continue
        if s in drop or o in drop:
            continue
        # "a turtle carrying a tiny house on its back", "an elephant with a monkey on its back"
        _mb = re.search(r"\bon (?:its|his|her|their|the) backs?\b", text)
        if rel in ("holding", "next_to") and _mb and 0 <= _pos(text, ents[o]) < _mb.start() and \
                CONCEPTS.get(ents[s]["concept"], {}).get("animal") and ents[s]["concept"] != "person" and o > s:
            # (only when the thing is named BEFORE "on its back": "an otter floating on its back holding a starfish" is
            # the otter lying on its back)
            ents[o]["attach"] = "back" if not CONCEPTS.get(ents[o]["concept"], {}).get("animal") else None
            if ents[o]["attach"] is None:
                ents[o].pop("attach")
            else:   # its world size = its share of the carrier (so the pair fits the frame as drawn)
                ents[o]["size"] = .62 * CONCEPTS[ents[s]["concept"]]["height"] * ents[s].get("size", 1.0) / max(.05, CONCEPTS[ents[o]["concept"]]["height"])
            new.append((o, "on", s))
            scene["unknown"] = [u for u in scene.get("unknown", []) if u != "back"]
            trace.append("attach: the %s rides on the %s's back" % (_word(ents[o]), _word(ents[s])))
            changed = True
            continue
        es, eo = ents[s], ents[o]
        cs, co = es["concept"], eo["concept"]
        # flags: "<host> with a flag" (next_to from "with") or "a flag on <host>"
        if rel == "next_to" and is_flag(co) and not is_flag(cs) and not side and _host_ok(cs):
            eo["attach"] = "flag"
            _flag_size(eo, es)
            new.append((o, "on", s))
            trace.append("attach: '%s with a %s' -> the %s flies from the %s" % (_word(es), _word(eo), _word(eo), _word(es)))
            changed = True
            continue
        if rel == "on" and is_flag(cs) and _host_ok(co):
            es["attach"] = "flag"
            if co in POLE_CONCEPTS or _word(eo) in POLE_WORDS:
                # rule: "a flag on a pole" = the flag's own pole IS the pole (one tall flagpole, not a flag on a stump)
                drop.append(o)
                es["attach"] = "flagpole"
                es["size"] = max(es.get("size", 1.0), 1.0)
                trace.append("attach: a %s on a %s -> one flagpole" % (_word(es), _word(eo)))
                changed = True
                continue
            else:
                _flag_size(es, eo)
                trace.append("attach: the %s flies from the %s" % (_word(es), _word(eo)))
            new.append((s, rel, o))
            changed = True
            continue
        # signs on buildings: "<building> with a sign"
        if rel == "next_to" and co == "sign" and is_building(cs) and not side:
            eo["attach"] = "sign"
            new.append((o, "on", s))
            trace.append("attach: the sign is mounted on the %s's front" % _word(es))
            changed = True
            continue
        if rel == "on" and cs == "sign" and is_building(co):
            es["attach"] = "sign"
            new.append((s, rel, o))
            trace.append("attach: the sign is mounted on the %s's front" % _word(eo))
            changed = True
            continue
        # "a mailbox stuffed with letters", "a backpack overflowing with books": they poke out of its top / slot
        if rel == "on" and (re.search(r"\b(stuffed|crammed|overflowing|bursting|packed|jammed)\s+with\b", text) or (
                _FULL and re.search(r"\b(full|brimming)\s+of\b|\bfilled\s+with\b", text))) and \
                not CONCEPTS.get(cs, {}).get("animal") and CONCEPTS.get(cs, {}).get("height", 9) < CONCEPTS.get(co, {}).get("height", 0) * 1.2:
            es["attach"] = "stuffed"
            new.append((s, rel, o))
            trace.append("attach: %s poke out of the %s" % (_word(es), _word(eo)))
            changed = True
            continue
        # "a lighthouse in a bottle", "a ship in a bottle", "a tiny house in a snow globe": a miniature inside
        if rel == "in_a" and (co in CONTAINERS_GLASS or _word(eo) in CONTAINERS_GLASS) and \
                CONCEPTS.get(cs, {}).get("height", 0) > CONCEPTS.get(co, {}).get("height", 9) * .8:
            es["attach"] = "inside"
            es["size"] = .5 * CONCEPTS[co]["height"] * eo.get("size", 1.0) / max(.05, CONCEPTS[cs]["height"])
            new.append((s, "on", o))
            if CONCEPTS.get(co, {}).get("setting") == "table" and scene.get("place") in (None, "beach", "water", "field", "street", "snow"):
                scene["place"] = "table"   # rule: the miniature's world is the shelf / table the container stands on
            trace.append("attach: a miniature %s inside the %s" % (_word(es), _word(eo)))
            changed = True
            continue
        # in a vehicle: "a dog driving a red convertible", "a bear driving a bus", "a cat in a car": seated in it
        if (rel in ("in_a", "riding") or rel == "on" and re.search(r"\b(driv\w*|steer\w*|behind the wheel)\b", text)) and co in SEAT_VEHICLES and (CONCEPTS.get(cs, {}).get("animal") or cs == "person") \
                and es.get("count", 1) <= 2 and CONCEPTS.get(cs, {}).get("height", 9) < CONCEPTS[co]["height"]:
            es["attach"] = "seat"
            new.append((s, "on", o))
            trace.append("attach: the %s sits in the %s" % (_word(es), _word(eo)))
            changed = True
            continue
        # "a bunny under a mushroom", "a frog sheltering under a leaf": the little shelter becomes a roof over the creature
        if rel in ("under", "below") and (co in SHELTERS or _word(eo).split()[-1] in SHELTERS) and \
                not (CONCEPTS.get(cs, {}).get("animal") or cs == "person"):
            # "a bunny reading a book under a mushroom": the clause landed on the held book - shelter its holder instead
            hold = [h for h, r_, x in rels if r_ == "holding" and x == s and
                    (CONCEPTS.get(ents[h]["concept"], {}).get("animal") or ents[h]["concept"] == "person")]
            if hold:
                s, es = hold[0], ents[hold[0]]
                cs = es["concept"]
        if rel in ("under", "below") and (co in SHELTERS or _word(eo).split()[-1] in SHELTERS) and \
                (CONCEPTS.get(cs, {}).get("animal") or cs == "person"):
            eo["attach"] = "shelter"
            new.append((o, "on", s))   # (bound to the creature so the layout keeps them together)
            trace.append("attach: the %s is a roof over the %s" % (_word(eo), _word(es)))
            changed = True
            continue
        # "an elephant balancing on a ball": standing ON a big circus ball (not holding a small one)
        if rel in ("holding", "on", "toward", "next_to") and (co in BALLS or _word(eo).split()[-1] in BALLS) and \
                CONCEPTS.get(cs, {}).get("animal") and re.search(r"\b(?:balanc\w*|stand\w*|roll\w*|on top)\s+(?:on|upon|atop)\s+(?:a|an|the)?\s*(?:\w+\s+)?ball", text):
            eo["attach"] = "ballsupport"
            eo["size"] = .55 * CONCEPTS[cs]["height"] * es.get("size", 1.0) / max(.05, CONCEPTS[co]["height"])
            new.append((s, "on", o))
            if es.get("attrs", {}).get("action") in ("carry", "balance", "hold"):
                es["attrs"].pop("action", None)
            trace.append("attach: the %s balances on a big %s" % (_word(es), _word(eo)))
            changed = True
            continue
        # "a birdhouse on a pole with a bird": the "with" phrase belongs to the subject on top, so the bird perches on it
        if rel == "next_to" and CONCEPTS.get(co, {}).get("animal") and CONCEPTS.get(co, {}).get("flying") \
                and CONCEPTS.get(co, {}).get("height", 9) < 1 and any(r_ == "on" and o_ == s and s_ != o for s_, r_, o_ in rels) and not side:
            top_ = next(s_ for s_, r_, o_ in rels if r_ == "on" and o_ == s and s_ != o)
            if not CONCEPTS.get(ents[top_]["concept"], {}).get("animal"):
                new.append((o, "on", top_))
                trace.append("attach: the %s perches on the %s" % (_word(eo), _word(ents[top_])))
                changed = True
                continue
        # "a girl blowing out candles on a birthday cake": a person / animal is not ON a much smaller tabletop thing
        hc, oc_ = CONCEPTS.get(cs, {}), CONCEPTS.get(co, {})
        if rel == "on" and (hc.get("animal") or cs == "person") and oc_.get("setting") == "table" and \
                oc_.get("height", 9) < hc.get("height", 0) * .5 and not (es.get("attrs") or {}).get("fixed_scale") \
                and not re.search(r"\b(tiny|miniature|little|small|mini)\s+\w*\s*" + re.escape(_word(es).split()[-1]), text):
            new.append((s, "next_to", o))
            trace.append("attach: the %s is beside the %s, not standing on it" % (_word(es), _word(eo)))
            changed = True
            continue
        # "a bear cub climbing a pine tree", "a koala clinging to a tree": on the trunk, part way up
        if (co in TREE_HOSTS or _word(eo) in TREE_HOSTS) and (hc.get("animal") or cs == "person") and \
                re.search(r"\b(climb\w*|cling\w*|clamber\w*|scal(?:ing|es)|shimm(?:y|ying|ies))\b", text):
            es["attach"] = "climb"
            new.append((s, "on", o))
            trace.append("attach: the %s climbs the %s trunk" % (_word(es), _word(eo)))
            changed = True
            continue
        # "a koala hugging a eucalyptus branch": an animal holding on to a branch is on that limb
        if rel in ("toward", "next_to", "holding") and hc.get("animal") and (co in PERCH_HOSTS or _word(eo).split()[-1] in PERCH_HOSTS) \
                and re.search(r"\b(hug\w*|cling\w*|hold\w*|grip\w*|clutch\w*|sitting|perch\w*|rest\w*|sleep\w*|nap\w*)\b", text):
            new.append((s, "on", o))
            trace.append("attach: the %s is on the %s" % (_word(es), _word(eo)))
            changed = True
            continue
        # "a backpack on a boy's back": a wearable on a person's back is worn, not balanced on the head
        if rel == "on" and cs in BACK_WEAR and co == "person" and re.search(r"\bback\b", text):
            new.append((o, "wearing", s))
            scene["unknown"] = [u for u in scene.get("unknown", []) if u != "back"]
            trace.append("attach: the %s is worn on the %s's back" % (_word(es), _word(eo)))
            changed = True
            continue
        # toppers: "a weather vane on top of a barn", "a star on top of a christmas tree", "an antenna on a roof"
        if rel == "on" and (cs in TOPPERS or _word(es) in TOPPERS) and not CONCEPTS.get(co, {}).get("animal") and co != "person":
            es["attach"] = "topper"
            new.append((s, rel, o))
            trace.append("attach: the %s crowns the %s" % (_word(es), _word(eo)))
            changed = True
            continue
        # things stuck in a tree / a nest in a tree: up in the crown like animals in a tree
        if rel in ("in_a", "on") and (co in TREE_HOSTS or _word(eo) in TREE_HOSTS) and not CONCEPTS.get(cs, {}).get("animal") \
                and (cs in NESTS or re.search(r"\b(stuck|caught|tangled|trapped|lodged)\b", text)) and CONCEPTS.get(cs, {}).get("height", 9) <= 2:
            es["attach"] = "intree"
            new.append((s, "on", o))
            scene["unknown"] = [u for u in scene.get("unknown", []) if u not in ("stuck", "caught", "tangled", "trapped", "lodged")]
            trace.append("attach: the %s is up in the %s" % (_word(es), _word(eo)))
            changed = True
            continue
        # ladders: "a treehouse with a rope ladder", "a ladder against a house" -> up the host's front to its floor
        if rel == "next_to" and (co == "ladder" and _ladder_host(cs) or cs == "ladder" and _ladder_host(co)):
            li, hi_ = (o, s) if co == "ladder" else (s, o)
            ents[li]["attach"] = "ladder"
            new.append((li, "on", hi_))
            trace.append("attach: the ladder goes up the %s" % _word(ents[hi_]))
            changed = True
            continue
        # other mounted things: "a clock on a tower", "a window in the tree's trunk", "a door on the wall"
        if rel == "next_to" and co in MOUNTABLE and cs == "door" and co not in ("door", "window") and not side:
            # "a red door with a wreath": the wreath hangs on the door
            eo["attach"] = "front"
            new.append((o, "on", s))
            trace.append("attach: the %s hangs on the door" % _word(eo))
            changed = True
            continue
        if rel == "on" and cs in MOUNTABLE and es.get("count", 1) <= 2 and (is_building(co) or co in TREE_HOSTS or co in WALLS or co in FRONT_ANCHOR) \
                and not (cs == "window" and co in ("house",) and not es.get("peek")):
            es["attach"] = "front"
            new.append((s, rel, o))
            trace.append("attach: the %s is mounted on the %s" % (_word(es), _word(eo)))
            changed = True
            continue
        # animals in a tree: "owls in a tree", "a cat up in a tree", "a bird on the tree"
        if rel in ("in_a", "on") and (co in TREE_HOSTS or _word(eo) in TREE_HOSTS) and _climber(cs) and not side:
            es["attach"] = "intree"
            new.append((s, "on", o))
            trace.append("attach: the %s sits on a branch in the %s" % (_word(es), _word(eo)))
            changed = True
            continue
        new.append((s, rel, o))
    related = {(a_, b_) for a_, r_, b_ in new} | {(b_, a_) for a_, r_, b_ in new}
    for i, e in enumerate(ents):
        for j, h in enumerate(ents):
            if i == j or (i, j) in related:
                continue
            ch = CONCEPTS.get(h["concept"], {})
            # "a jaguar resting on a jungle branch" (the parser kept no relation): on the limb
            if (h["concept"] in PERCH_HOSTS or _word(h).split()[-1] in PERCH_HOSTS) and CONCEPTS.get(e["concept"], {}).get("animal") \
                    and re.search(r"\bon\s+(?:a|an|the|its|some)?\s*(?:\w+\s+)?(?:branch|bough|limb)\b", text):
                new.append((i, "on", j))
                related |= {(i, j), (j, i)}
                trace.append("attach: the %s is on the %s" % (_word(e), _word(h)))
                changed = True
            # "a firefighter rescuing a kitten from a tree": the kitten is up in the tree
            elif (h["concept"] in TREE_HOSTS or _word(h) in TREE_HOSTS) and _climber(e["concept"]) and \
                    re.search(r"\b(?:from|out of|down from)\s+(?:a|an|the)?\s*(?:\w+\s+)?tree\b", text) and _pos(text, e) < _pos(text, h):
                new.append((i, "on", j))
                e["attach"] = "intree"
                related |= {(i, j), (j, i)}
                trace.append("attach: the %s is up in the %s (rescued from it)" % (_word(e), _word(h)))
                changed = True
    # rule: "an otter floating on its back", "a duck floating": an animal floating is on the water
    if re.search(r"\bfloat\w*\b", text) and any(CONCEPTS.get(e["concept"], {}).get("animal") and
                                                   CONCEPTS[e["concept"]].get("setting") in ("water", "beach", "underwater") for e in ents) \
            and scene.get("place") in (None, "sky", "field", "beach"):
        scene["place"] = "water"
        for e in ents:
            c_ = CONCEPTS.get(e["concept"], {})
            if c_.get("animal") and not c_.get("flying") and (e.get("pose") in ("floating", "flying") or
                                                               (e.get("pose") is None and c_.get("setting") in ("water", "beach", "underwater"))):
                e["pose"] = "swimming"
        trace.append("attach: a sea animal floating -> on the water")
    from .layout import ROOMS as _ROOMS
    if scene.get("place") in _ROOMS and any(e["concept"] in TREE_HOSTS for e in ents) and not re.search(
            r"\b(room|kitchen|bedroom|bathroom|office|classroom|library|garage|cafe|restaurant|indoors?|inside|house|home|hall)\b", text):
        # rule: a tree in the picture with no room word is outdoors (the kitten made it a living room with a tree on the rug)
        scene["place"] = "field"
        scene["room"] = None
        trace.append("attach: a tree and no room named -> outdoors")
    # rule: "a nest ... with eggs": the eggs lie in the nest (whatever the "with" bound to)
    nests = [i for i, e in enumerate(ents) if e["concept"] in NESTS]
    if nests:
        for i, e in enumerate(ents):
            if e["concept"] in ("egg", "eggs") and i != nests[0]:
                new = [r for r in new if not (i in (r[0], r[2]) and r[1] in ("next_to", "on", "in_a"))]
                new.append((i, "on", nests[0]))
                e["attach"] = "stuffed"
                trace.append("attach: the eggs lie in the nest")
                changed = True
    # hanging: "X hanging from Y" (the parser leaves no relation for it)
    m = re.search(r"\b%s\s+(?:from|on|in|off|under|below|beneath|over|above)\s+(?:the|a|an|its|his|her|their|some)?\s*" % HANG_VERBS, text)
    if m:
        hi = [i for i, e in enumerate(ents) if _pos(text, e) >= 0 and _pos(text, e) < m.start()]
        ho = [i for i, e in enumerate(ents) if _pos(text, e) >= m.end() - 1]
        if hi and not ho and re.search(r"\b(branch|bough|limb)\b", text[m.end() - 1:]):
            # rule: "a monkey hanging from a tree branch" - the parser dropped the branch; the limb comes back
            from .open_vocab import resolve
            r_ = resolve("branch", CONCEPTS, [])
            cb = r_[0] if r_ and r_[0] in CONCEPTS else ("stick" if "stick" in CONCEPTS else None)
            if cb:
                ents.append({"concept": cb, "word": "branch", "count": 1, "color": None,
                             "shade": 1.0, "size": 1.0, "pose": None, "facing": None})
                ho = [len(ents) - 1]
        if hi and ho:
            s, o = hi[-1], min(ho, key=lambda i: _pos(text, ents[i]))
            cs, co = ents[s]["concept"], ents[o]["concept"]
            small = CONCEPTS.get(cs, {}).get("height", 9) <= 2.0 and cs != "person" and \
                (not CONCEPTS.get(cs, {}).get("animal") or co in PERCH_HOSTS or _word(ents[o]) in PERCH_HOSTS)
            if small and (co in PEGS or _word(ents[o]) in PEGS or (co in OVER_HOSTS and m.group(0).split()[1] in ("over", "above"))):
                # "a hat hanging on a coat rack", "a lamp hanging over a kitchen table"
                new = [r for r in new if not ({r[0], r[2]} == {s, o})]
                new.append((s, "on", o))
                ents[s]["attach"] = "peg" if (co in PEGS or _word(ents[o]) in PEGS) else "over"
                if ents[s]["attach"] == "over" and scene.get("place") in (None, "field", "park", "street") and not re.search(
                        r"\b(outside|outdoors?|garden|park|field|meadow|yard|patio|terrace|beach|forest|street|picnic)\b", text):
                    # rule: a lamp / chandelier hanging over a table is indoors (the ceiling it hangs from)
                    scene["place"] = "kitchen" if "kitchen" in text else "room"
                    trace.append("attach: hanging over a table -> indoors")
                trace.append("attach: the %s hangs %s the %s" % (_word(ents[s]), "on" if ents[s]["attach"] == "peg" else "over", _word(ents[o])))
                scene["unknown"] = [u for u in scene.get("unknown", []) if u != m.group(1)]
                changed = True
            elif small and (co in PERCH_HOSTS or _word(ents[o]) in PERCH_HOSTS or co in TREE_HOSTS or _word(ents[o]) in TREE_HOSTS):
                new = [r for r in new if not ({r[0], r[2]} == {s, o})]
                new.append((s, "on", o))
                ents[s]["attach"] = "hang"
                ents[o]["attach_role"] = "limb" if (co in PERCH_HOSTS or _word(ents[o]) in PERCH_HOSTS) else "tree"
                trace.append("attach: the %s hangs from the %s" % (_word(ents[s]), _word(ents[o])))
                if "hanging" in scene.get("unknown", []) or m.group(1) in scene.get("unknown", []):
                    scene["unknown"] = [u for u in scene["unknown"] if u != m.group(1)]
                changed = True
    # tied: "a bunch of balloons tied to a mailbox" -> they float right above it on their strings
    m = re.search(r"\b(?:tied|tethered|attached|fastened|anchored)\s+to\s+(?:the|a|an|its|his|her)?\s*", text)
    if m:
        hi = [i for i, e in enumerate(ents) if 0 <= _pos(text, e) < m.start()]
        ho = [i for i, e in enumerate(ents) if _pos(text, e) >= m.end() - 1]
        if hi and ho:
            s_, o_ = hi[-1], min(ho, key=lambda i: _pos(text, ents[i]))
            if ents[s_]["concept"] in ("balloon", "kite") and not CONCEPTS.get(ents[o_]["concept"], {}).get("flying"):
                new = [r for r in new if {r[0], r[2]} != {s_, o_}]
                new.append((s_, "on", o_))
                ents[s_]["attach"] = "tied"
                scene["unknown"] = [u for u in scene.get("unknown", []) if u not in ("tied", "tethered", "attached", "fastened", "anchored")]
                trace.append("attach: the %s float tied to the %s" % (_word(ents[s_]), _word(ents[o_])))
                changed = True
    if changed:
        scene["relations"] = new
        # rule: a host with only its attachments (a castle with a flag, a bakery with a sign) is framed like a lone
        # subject: the attachment is part of it
        rest = [e for e in ents[1:] if e.get("worn_on") is None]
        if ents and ents[0].get("count", 1) == 1 and rest and all(e.get("attach") in ("flag", "sign") and e.get("count", 1) == 1 for e in rest) \
                and all(o == 0 for s_, r_, o in new if r_ == "on"):
            scene["attach_solo"] = True
    if drop:
        from .physics import _drop
        for i in sorted(set(drop), reverse=True):
            for t in scene.get("texts") or []:
                if isinstance(t.get("entity"), int) and t["entity"] > i:
                    t["entity"] -= 1
            _drop(scene, i)


def _climber(concept):
    c = CONCEPTS.get(concept, {})
    return bool(c.get("animal")) and c.get("height", 9) <= 1.6 and (c.get("flying") or concept in CLIMBERS)


def _ladder_host(concept):
    return concept in ("treehouse", "house", "barn", "red barn", "tree", "wall", "bunk bed") or is_building(concept)


def _flag_size(ef, eh):
    """the flag's world size = its share of the host (so the host + flag fit the frame as they will be drawn)"""
    hc, fc = CONCEPTS.get(eh["concept"], {}), CONCEPTS.get(ef["concept"], {})
    frac = FLAG_ANCHOR.get(eh["concept"], (0, 1, "top", .3))[3]
    ef["size"] = max(.05, frac * hc.get("height", 2.0) * eh.get("size", 1.0) / max(.1, fc.get("height", 2.4)))


def _host_ok(concept):
    c = CONCEPTS.get(concept, {})
    return not c.get("animal") and concept != "person" and not c.get("flying") and not is_flag(concept)


def _pole_dx(it):
    """x offset from the instance centre to its pole (drawn flags: pole on the side away from the cloth)"""
    if getattr(it, "pole_free", False):
        return 0.0
    if (CONCEPTS.get(it.concept, {}).get("sim") or {}).get("kind") == "flag":
        return -it.w * .46   # simulated cloth: the pole is the model's left edge
    f = -1 if it.facing == "left" else 1
    return -f * it.w * .42


def layout_rule(insts, scene, W, H, y0, trace):
    """post-layout: put attached things on their anchors"""
    if not enabled():
        return
    ents = scene["entities"]
    for it in insts:
        it.view = (W, H, y0)   # (3D rebuilds perch limbs from the 2D box: pydraw3d/attach.limb3d)
    place = scene.get("place")
    from .layout import ROOMS
    for it in insts:
        if it.concept == "door" and place in ROOMS and getattr(it, "bound", None) is None and hasattr(it, "x") \
                and _EXP.get("walldoor", "1") != "0" and y0 > H * .2:
            # rule: a door in a room is IN the back wall (its sill on the floor line), not a slab standing on the rug
            asp = it.w / max(1e-6, it.h)
            it.h = y0 * .82
            it.w = it.h * asp
            it.y = y0 + max(2.0, (H - y0) * .07)   # (just in front of the wall line: 3D back-projects depth from it)
            it.d = max(getattr(o, "d", 0) for o in insts if hasattr(o, "d")) * 1.5 + 1
            it.shadow_skip = True
            it.haze = 0.0
            others = [o for o in insts if o is not it and hasattr(o, "x") and getattr(o, "bound", None) is None]
            if others:   # the door is on the side away from the subject, or behind it for "at / by the door"
                sx = others[0].x
                it.x = sx + (W * .17 if sx < W / 2 else -W * .17)
            trace.append("attach: the door is set in the back wall")
    for it in insts:
        e = ents[it.ent] if isinstance(it.ent, int) and it.ent < len(ents) else {}
        kind = e.get("attach")
        b = getattr(it, "bound", None)
        if not kind or b is None or not hasattr(b, "x") or not hasattr(it, "x"):
            continue
        it.view = (W, H, y0)
        if kind == "flag":
            _flag(it, b, ents, W, H, trace)
        elif kind == "sign":
            _sign(it, b, W, H, trace)
            e["mounted"] = True   # (read by the 3D sign model: no posts)
        elif kind == "hang":
            _hang(it, b, ents, W, H, y0, trace)
        elif kind == "tied":
            _tied(it, b, insts, W, H, trace)
        elif kind == "back":
            _back(it, b, W, H, trace)
        elif kind == "stuffed":
            _stuffed(it, b, insts, W, H, trace)
        elif kind == "inside":
            _inside(it, b, W, H, trace)
        elif kind == "seat":
            _seat(it, b, insts, W, H, trace)
        elif kind == "topper":
            _topper(it, b, W, H, trace)
        elif kind == "peg":
            _peg(it, b, W, H, trace)
        elif kind == "over":
            _over(it, b, W, H, y0, trace)
        elif kind == "climb":
            _climb(it, b, W, H, y0, trace)
        elif kind == "shelter":
            _shelter(it, b, W, H, trace)
        elif kind == "ladder":
            _ladder(it, b, W, H, trace)
        elif kind == "front":
            _front(it, b, W, H, trace)
            e["mounted"] = True
        elif kind == "intree":
            _intree(it, b, insts, W, H, y0, trace)
        if getattr(b, "d", None) is not None and getattr(it, "d", None) is not None and it.d <= b.d:
            # (3D places instances in depth order: an attached thing must come after its host, or it is placed with no
            # host to hang on and lands far away - the teddy in a jar did)
            it.d = b.d * 1.0001 + 1e-6


def _flag(it, b, ents, W, H, trace):
    be = ents[b.ent] if isinstance(b.ent, int) and b.ent < len(ents) else {}
    asp = it.w / max(1e-6, it.h)
    ax, ay, mode, frac = FLAG_ANCHOR.get(b.concept, (0.0, 1.0, "top", .3))
    word = (getattr(b, "word", "") or "")
    if b.concept == "boat" and (word in NOSAIL or word.rstrip("s") in NOSAIL):
        ax, ay, mode, frac = (-.38, .26, "top", .45)   # rule: a boat without a mast flies its flag from the stern
    if (b.info.get("open_vocab") or {}).get("family") == "building" and b.concept not in FLAG_ANCHOR:
        ay = .98
    bf = -1 if b.facing == "left" else 1
    axp = b.x + bf * ax * b.w
    ayp = b.y - ay * b.h
    it.h = max(b.h * frac, H * .1)
    if it.h > b.h * .9:
        it.h = b.h * .9
    it.w = it.h * asp
    # rule: the cloth streams toward the open side of the frame (a boat's flag streams aft)
    if b.concept in ("boat", "pirate ship"):
        it.facing = "left" if bf > 0 else "right"
    else:
        it.facing = "right" if axp < W * .55 else "left"
    if (CONCEPTS.get(it.concept, {}).get("sim") or {}).get("kind") == "flag":
        it.facing = "right"   # (the simulated cloth's pole is always its left edge)
    it.x = axp - _pole_dx(it)
    it.y = ayp if mode == "top" else ayp + it.h * .97
    top = it.y - it.h
    if top < H * .02:   # rule: keep the flag inside the frame (shrink it toward its anchor)
        k = (it.y - H * .02) / it.h
        if k > .3:
            it.h *= k
            it.w *= k
            it.x = axp - _pole_dx(it)
    it.d = b.d
    it.attach = (mode, (ax * bf, ay))
    trace.append("attach: %s on the %s's %s at (%.0f, %.0f), h=%.0f" % (it.concept.split(":")[0], b.concept,
                                                                     "mast" if mode == "hoist" else "top", axp, ayp, it.h))


def _sign(it, b, W, H, trace):
    cy, wf = SIGN_ANCHOR.get(b.concept, (.62, .44))
    asp = it.w / max(1e-6, it.h)
    board_asp = asp / .58            # the board is the top 58% of the sign's box (pydraw/typography/draw2d.py _sign)
    bw = b.w * wf
    bh = bw / board_asp
    if bh > b.h * .3:
        bh = b.h * .3
        bw = bh * board_asp
    it.h = bh / .58
    it.w = it.h * asp
    it.x = b.x
    it.y = (b.y - cy * b.h) + bh / 2 + .42 * it.h
    it.d = b.d
    it.mounted = True
    it.shadow_skip = True
    it.attach = ("front", (0.0, cy))
    trace.append("attach: sign board on the %s front at y=%.0f, w=%.0f" % (b.concept, b.y - cy * b.h, bw))


def _hang(it, b, ents, W, H, y0, trace):
    be = ents[b.ent] if isinstance(b.ent, int) and b.ent < len(ents) else {}
    asp = it.w / max(1e-6, it.h)
    if be.get("attach_role") == "limb":
        # rule: a branch something hangs from is a limb reaching in from the frame edge, high in the picture
        side = -1 if it.rng.random() < .5 else 1
        it.h = max(it.h, H * .24)
        it.w = it.h * asp
        it.x = W * (.5 - side * .06)
        b.perch = True
        b.perch_r = max(2.0, H * .03)
        b.perch_y = H * .2
        b.perch_x0 = -4 if side < 0 else W + 4
        b.perch_x1 = it.x - side * W * .22
        b.shadow_skip = True
        b.x, b.y = (b.perch_x0 + b.perch_x1) / 2, b.perch_y + b.perch_r
        b.w, b.h = abs(b.perch_x1 - b.perch_x0), b.perch_r * 3
        # the limb droops toward its tip: the cord starts on the limb's lower edge above the lantern
        t = (it.x - b.perch_x0) / (b.perch_x1 - b.perch_x0)
        cy = b.perch_y + b.perch_r * .8 * t * t + b.perch_r * .6
        it.y = cy + H * .1 + it.h
        it.cord = (it.x, cy, it.x, it.y - it.h * .97)
        if it.info.get("animal"):
            # rule: an animal hangs by its own arms / tail right under the limb (no cord)
            it.y = cy + it.h * .95
            it.cord = None
        it.attach = ("hang", (0.0, 0.0))
        it.shadow_skip = True
        trace.append("attach: %s hangs on a cord from a limb reaching in from the %s edge" % (it.concept, "left" if side < 0 else "right"))
        return
    # a tree: under the canopy, off the trunk
    if b.h < H * .62:
        # rule: the tree something hangs from is the frame of the picture (a lantern in a tiny far tree is a speck):
        # it grows in place and comes forward to the front of the ground
        k = H * .66 / b.h
        b.h *= k
        b.w *= k
        b.y = max(b.y, min(H * .93, y0 + (H - y0) * .8))
        b.x = W * .5 + (W * .08 if b.x >= W / 2 else -W * .08)
        b.haze = 0.0
    side = 1 if b.x < W / 2 else -1
    it.h = max(b.h * .14, H * .1)
    it.w = it.h * asp
    it.x = b.x + side * b.w * .3
    cy = b.y - b.h * .5
    it.y = cy + b.h * .1 + it.h
    it.cord = (it.x, cy, it.x, it.y - it.h * .97)
    it.d = b.d
    it.attach = ("hang", (side * .3, .5))
    it.shadow_skip = True
    trace.append("attach: %s hangs on a cord under the %s's canopy" % (it.concept, b.concept))


def draw_cord(cv, ctx, it):
    """pixel: the cord / chain a hanging thing hangs from (drawn just before the thing itself)"""
    x0, y0_, x1, y1 = it.cord
    cv.capsule(x0, y0_, x1, y1, max(.5, it.h * .015), (60, 50, 45))


def _front(it, b, W, H, trace):
    """a mounted thing sits on the host's front face (a clock on a tower's face, a window in a trunk)"""
    cy, wf = FRONT_ANCHOR.get(b.concept, (.55, .3))

    if it.concept == "window" and getattr(it, "peek", False):
        cy, wf = .6, .26   # an upper-floor window someone tall looks into
    if b.concept not in FRONT_ANCHOR and (CONCEPTS.get(b.concept, {}).get("open_vocab") or {}).get("family") in ("tree",):
        cy, wf = FRONT_ANCHOR["tree"]
    asp = it.w / max(1e-6, it.h)
    w = b.w * wf
    h = w / max(.2, asp)
    cap = .75 if b.concept in WALLS else .3
    if h > b.h * cap:
        h = b.h * cap
        w = h * asp
    it.h, it.w = h, w
    it.x = b.x
    it.y = b.y - cy * b.h + h / 2
    if it.concept == "door" and b.concept not in TREE_HOSTS:
        # rule: a door stands on the host's ground line, beside the middle (a sign above it stays readable)
        it.h = b.h * .36
        it.w = it.h * min(.6, asp)
        it.y = b.y
        it.x = b.x + b.w * .22
        cy = .18
    it.d = b.d
    it.pose = None
    it.wall = it.wall_hung = False
    it.mounted = True
    it.shadow_skip = True
    it.attach = ("front", (0.0, cy, "obj"))
    trace.append("attach: %s mounted on the %s at y=%.0f, w=%.0f" % (it.concept, b.concept, it.y - h / 2, w))


def _intree(it, b, insts, W, H, y0, trace):
    """an animal in a tree sits on a branch inside the crown, in front of the leaves; several spread over branches"""
    sib = [o for o in insts if getattr(o, "bound", None) is b and getattr(o, "attach_kind", None) == "intree"]
    j = sib.index(it) if it in sib else 0
    n = len(sib)
    if b.h < H * .6 and not getattr(b, "_grown", False):
        # rule: the tree is the stage: it comes forward and grows so its residents read
        b._grown = True
        b.y = max(b.y, min(H * .93, y0 + (H - y0) * .8))
        k = min(H * .74 / b.h, (b.y - H * .03) / b.h)
        if k > 1:
            b.h *= k
            b.w *= k
        b.haze = 0.0
    asp = it.w / max(1e-6, it.h)
    if n == 1 and (getattr(it, "attrs", None) or {}).get("hollow") and b.concept == "tree":
        # rule (language shift 3, knob hollow): "an owl in a tree hole" = it looks out of a dark hollow in the trunk,
        # under the crown (the hole swells the trunk a little), not on a branch beside it
        ry = b.h * .085
        cx, cy = b.x, b.y - b.h * .27
        it.h = ry * 1.55
        it.w = it.h * asp
        if it.w > ry * 1.5:
            it.w = ry * 1.5
            it.h = it.w / asp
        it.x, it.y, it.d = cx, cy + ry * .72, b.d
        it.pose = "sitting" if not it.info.get("flying") else "perched"
        it.facing = "right" if it.x < W / 2 else "left"
        it.hollow = (cx, cy, max(it.w * .62, ry * .8), ry)
        it.shadow_skip = True
        it.attach = ("intree", (0.0, .27))
        trace.append("attach: %s looks out of a hollow in the %s's trunk" % (it.concept, b.concept))
        return
    it.h = b.h * (.25 if n == 1 else .2 if n == 2 else .15) * (getattr(it, "world_h", 1) / max(1e-6, max(o.world_h for o in sib)) if n > 1 else 1) ** .5
    it.w = it.h * asp
    slots = [(-.26, .5), (.26, .58), (-.05, .7), (.32, .44), (-.32, .66)]
    sx, sy = slots[j % len(slots)]
    it.x = b.x + sx * b.w
    it.y = b.y - sy * b.h
    it.d = b.d
    it.pose = "perched" if it.info.get("flying") else (it.pose or "sitting")
    it.facing = "right" if sx < 0 else "left"
    if n > 1 and j == 0:
        it.facing = "right" if sib[1].x > it.x else "left"   # rule: the first one (the teacher, the parent) faces the others
    # the branch under its feet: from the trunk out past the feet
    r = max(1.5, b.h * .018)
    it.limb = (b.x, it.y + r * 2.2, it.x + (it.w * .45 if sx > 0 else -it.w * .45), it.y + r * .2, r)
    it.shadow_skip = True
    it.attach = ("intree", (sx, sy))
    trace.append("attach: %s on a branch in the %s at (%.0f, %.0f)" % (it.concept, b.concept, it.x, it.y))


def draw_limb(cv, ctx, it):
    """pixel: the branch an animal in a tree sits on (drawn just before the animal)"""
    from .shading import lit_capsule
    x0, y0_, x1, y1, r = it.limb
    lit_capsule(cv, ctx.L, x0, y0_, x1, y1, r, (96, 70, 48))


def draw_hollow(cv, ctx, it):
    """pixel: the hollow an animal sits in (drawn just before it): a bark swelling, a dark oval, a pale lower lip"""
    cx, cy, rx, ry = it.hollow
    # (the bark colour is the tree's own choice - birch white, oak brown - so the rim is a neutral dark knot ring)
    cv.ellipse(cx, cy, rx * 1.22, ry * 1.18, (72, 52, 36))
    cv.ellipse(cx, cy, rx, ry, (28, 20, 16))
    cv.ellipse(cx, cy + ry * .78, rx * .82, ry * .2, (150, 112, 74))


LADDER_TOP = {"treehouse": .46, "tree": .5, "house": .5, "barn": .55, "red barn": .55, "wall": .95}


def _ladder(it, b, W, H, trace):
    """a ladder stands on the ground in front of its host and reaches the host's floor / eave"""
    top = LADDER_TOP.get(b.concept, .55)
    asp = it.w / max(1e-6, it.h)
    it.h = b.h * top
    it.w = min(it.h * asp, b.w * .25)
    side = 1 if b.x <= W / 2 else -1
    it.x = b.x + side * b.w * (.12 if b.concept == "treehouse" else .22)
    it.y = b.y + 1
    it.d = b.d
    it.shadow_skip = True
    it.attach = ("ladder", (0.0, top))
    trace.append("attach: ladder up the %s to %.0f%% of its height" % (b.concept, top * 100))


def _tied(it, b, insts, W, H, trace):
    """balloons tied to a thing float above it in a bunch; their own strings end at the knot on the thing's top"""
    sib = [o for o in insts if getattr(o, "bound", None) is b and getattr(o, "attach_kind", None) == "tied"]
    j, n = (sib.index(it) if it in sib else 0), max(1, len(sib))
    asp = it.w / max(1e-6, it.h)
    it.h = max(H * .16, min(b.h * .9, H * .3))
    it.w = it.h * asp
    ky = b.y - b.h * .95                      # the knot
    spread = it.w * .75
    it.x = b.x + (j - (n - 1) / 2) * spread
    it.y = ky - abs(j - (n - 1) / 2) * it.h * .12 + it.h * .04
    it.pose = "flying"
    it.d = b.d
    it.attach = ("tied", (0.0, .95))
    if j == 0:
        trace.append("attach: %d %s float over the %s on strings" % (n, it.concept, b.concept))


SHOP_RX = r"\b(shop|store|shopfront|storefront|boutique)s?\b"
FRONT_THINGS = {"sign", "door", "window", "awning", "bench", "lamp", "lantern", "clock", "flower", "potted plant", "cat", "dog", "bicycle"}


def _insert0(scene, e):
    """insert entity e at index 0, shifting every index that points into the entity list"""
    scene["entities"].insert(0, e)
    scene["relations"] = [(a + 1, r, b + 1) for a, r, b in scene["relations"]]
    for act in scene.get("actions") or []:
        for k in ("subject", "object"):
            if isinstance(act.get(k), int):
                act[k] += 1
    for t in scene.get("texts") or []:
        if isinstance(t.get("entity"), int):
            t["entity"] += 1
        for k_ in ("entity",):
            pass
    for e2 in scene["entities"][1:]:
        if isinstance(e2.get("worn_on"), int):
            e2["worn_on"] += 1
        tx = (e2.get("attrs") or {}).get("text")
        if isinstance(tx, dict) and isinstance(tx.get("entity"), int) and tx is not None and tx not in (scene.get("texts") or []):
            tx["entity"] += 1


def _shop_front(scene, trace):
    """rule: "a shop with a sign", "a flower shop", "a shop sign over a dusty door" are shop FRONTS (outside, on a street):
    the word shop set an indoor supermarket with shelves; only an inside word (inside, aisle, shelves) keeps it"""
    text = (scene.get("text") or "").lower()
    if scene.get("place") != "supermarket" or not re.search(SHOP_RX, text) or \
            re.search(r"\b(inside|interior|aisle|aisles|shelf|shelves|counter|supermarket|grocery|checkout|cashier|in a shop|in the shop|in a store|in the store)\b", text):
        return
    ents = scene["entities"]
    if any(e["concept"] not in FRONT_THINGS and not CONCEPTS.get(e["concept"], {}).get("animal") and e["concept"] != "person"
           and e.get("worn_on") is None for e in ents):
        return
    from .open_vocab import resolve
    m = re.search(SHOP_RX, text)
    host = None
    for w in (m.group(1), "shop", "store"):
        r = resolve(w, CONCEPTS, [])
        if r and r[0] in CONCEPTS and (CONCEPTS[r[0]].get("open_vocab") or {}).get("family") == "building":
            host = r[0]
            break
    if host is None:
        return
    goods = [g[0] for g in re.findall(r"\b([a-z]+)\s+" + SHOP_RX[2:], text)]
    _insert0(scene, {"concept": host, "word": m.group(1), "count": 1, "color": None, "shade": 1.0, "size": 1.0, "pose": None,
                     "facing": None, "implicit": False})
    for i, e in enumerate(scene["entities"][1:], 1):
        if e["concept"] in ("sign", "door", "window", "awning", "clock", "lamp", "lantern") and \
                not any(a == i and r == "on" for a, r, b in scene["relations"]):
            scene["relations"] = [(a, r, b) for a, r, b in scene["relations"] if i not in (a, b)] + [(i, "on", 0)]
    for g in goods:
        g1 = g.rstrip("s")
        if g1 in CONCEPTS and not CONCEPTS[g1].get("open_vocab") and CONCEPTS[g1].get("height", 9) < 2.5 and g1 not in ("coffee",):
            scene["entities"].append({"concept": g1, "word": g, "count": 3, "color": None, "shade": 1.0, "size": 1.0, "pose": None,
                                      "facing": None})
            scene["relations"].append((len(scene["entities"]) - 1, "in_front_of", 0))
            trace.append("attach: a %s shop shows its %ss out front" % (g, g1))
            break
    scene["place"] = "street"
    scene["room"] = None
    trace.append("attach: '%s' -> a shop front on a street (not an indoor supermarket)" % m.group(0))


def _back(it, b, W, H, trace):
    """a thing carried on an animal's back sits on the top of its body, about as big as the carrier allows"""
    asp = it.w / max(1e-6, it.h)
    it.h = b.h * .56
    it.w = it.h * asp
    if it.w > b.w * .7:
        it.w = b.w * .7
        it.h = it.w / asp
    f = -1 if b.facing == "left" else 1
    it.x = b.x - f * b.w * .06
    it.y = b.y - b.h * min(.78, max(.5, b.info.get("on_top", .8))) + it.h * .08   # (sinks into the shell / fur a little)
    it.d = b.d
    it.shadow_skip = True
    it.attach = ("top", (-f * .06, .9))
    trace.append("attach: %s on the %s's back" % (it.concept, b.concept))


def _stuffed(it, b, insts, W, H, trace):
    """things stuffed into a container poke out of its top (or a mailbox's slot), fanned, overlapping its rim"""
    sib = [o for o in insts if getattr(o, "bound", None) is b and getattr(o, "attach_kind", None) == "stuffed"]
    j, n = (sib.index(it) if it in sib else 0), max(1, len(sib))
    asp = it.w / max(1e-6, it.h)
    it.h = max(H * .05, b.h * .22)
    it.w = it.h * asp
    if it.w > b.w * .45:
        it.w = b.w * .45
        it.h = it.w / asp
    top = b.y - b.h * (.72 if b.concept == "mailbox" else b.info.get("on_top", .9))
    it.x = b.x + (j - (n - 1) / 2) * min(it.w * .45, b.w * .6 / n)
    it.y = top + it.h * (.55 + .12 * ((j * 3) % 3) / 2)
    it.d = b.d
    it.shadow_skip = True
    it.attach = ("stuffed", (0.0, .8))
    if j == 0:
        trace.append("attach: %d %s poke out of the %s" % (n, it.concept, b.concept))


def snap_top(cv, host, r):
    """pixel: move a carried / stuffed thing onto the host's drawn top surface under it (a drawing rarely fills its box)"""
    hid = getattr(host, "_oid", None)
    if hid is None:
        return
    xs = [int(r.x + dx * r.w * .25) for dx in (0, -1, 1)]   # (the centre column first)
    tops = []
    for x in xs:
        if not 0 <= x < cv.w:
            continue
        for y in range(max(0, int(host.y - host.h)), min(cv.h, int(host.y) + 1)):
            if cv.ids[y][x] == hid:
                tops.append(y)
                break
    if not tops:
        return
    t = sorted(tops)[len(tops) // 2] if len(tops) == 3 else tops[0]
    if len(tops) == 3 and tops[0] < t:   # a thin host (a post, a mast): the centre column is the top it rests on
        t = tops[0]
    sink = {"back": .08, "stuffed": .45, "topper": .06}.get(getattr(r, "attach_kind", None), .04)
    if getattr(host, "attach_kind", None) == "ballsupport":
        sink = .14   # (a quadruped's drawn feet sit a little above its box bottom)
    r.y = t + r.h * sink


def _inside(it, b, W, H, trace):
    """a miniature stands on the container's floor, inside its outline (drawn after it, so it reads through the glass)"""
    if b.h < H * .42:
        # rule: the container holding the miniature is the picture: it grows in place (base kept)
        k = min(H * .5 / b.h, (b.y - H * .04) / b.h)
        if k > 1:
            b.h *= k
            b.w *= k
    asp = it.w / max(1e-6, it.h)
    it.h = b.h * .5
    it.w = it.h * asp
    if it.w > b.w * .7:
        it.w = b.w * .7
        it.h = it.w / asp
    it.x = b.x
    it.y = b.y - b.h * .07
    it.d = b.d
    it.shadow_skip = True
    it.attach = ("inside", (0.0, .07))
    trace.append("attach: %s inside the %s (h=%.0f)" % (it.concept, b.concept, it.h))


def _seat(it, b, insts, W, H, trace):
    """a rider in a vehicle: seated behind the door / under the window line, drawn clipped at that line"""
    sx, door, rh = SEAT_VEHICLES.get(b.concept, (.1, .5, .5))
    if b.h < H * .3 and b.concept in ("boat", "rowboat", "canoe") and not getattr(b, "_grown", False):
        # rule: a boat with named passengers is framed large enough to show them (not a speck on the horizon)
        b._grown = True
        k = H * .36 / b.h
        b.h *= k
        b.w *= k
        b.y = max(b.y, H * .8)
        b.x = W * .5
        b.haze = 0.0
    sib = [o for o in insts if getattr(o, "bound", None) is b and getattr(o, "attach_kind", None) == "seat"]
    j = sib.index(it) if it in sib else 0
    f = -1 if b.facing == "left" else 1
    asp = it.w / max(1e-6, it.h)
    it.h = b.h * rh
    it.w = it.h * asp
    dl = b.y - b.h * door
    it.x = b.x + f * b.w * (sx - .22 * j)
    it.y = dl + it.h * .3
    it.facing = b.facing
    it.d = b.d
    it.clip_below = dl
    it.shadow_skip = True
    it.attach = ("seat", (f * sx, door))
    trace.append("attach: %s seated in the %s (clipped at the door line y=%.0f)" % (it.concept, b.concept, dl))


def _topper(it, b, W, H, trace):
    """a topper crowns its host: its base on the host's top (a vane on the roof ridge, a star on the tree's tip)"""
    asp = it.w / max(1e-6, it.h)
    frac = .18 if b.concept not in TREE_HOSTS else .12
    if b.info.get("height", 9) < 1.0:
        frac = .45   # rule: on a small host (a crown on a cake) the topper is a good share of it, not a crumb
    it.h = min(max(H * .05, b.h * frac, it.h if b.info.get("height", 9) < 2 else 0), b.h * .6)   # (a bell on a post keeps its own size)
    it.w = it.h * asp
    it.x = b.x
    it.y = b.y - b.h * (.97 if b.concept not in ("barn", "red barn", "house") else .99) + it.h * .1
    it.d = b.d
    it.shadow_skip = True
    it.attach = ("top", (0.0, .98))
    it.pole_free = True
    trace.append("attach: %s on top of the %s" % (it.concept, b.concept))


def _peg(it, b, W, H, trace):
    """hung on a peg / rack / hook: at the host's top, hanging down over its side"""
    asp = it.w / max(1e-6, it.h)
    it.h = min(it.h, b.h * .3)
    it.w = it.h * asp
    it.x = b.x + b.w * .2
    it.y = b.y - b.h * .82 + it.h
    it.d = b.d
    it.shadow_skip = True
    it.attach = ("peg", (.2, .82))
    trace.append("attach: %s hangs on the %s" % (it.concept, b.concept))


def _over(it, b, W, H, y0, trace):
    """a lamp hanging over a table: high over its middle on a cord from the top of the picture"""
    asp = it.w / max(1e-6, it.h)
    it.h = max(H * .1, min(it.h, b.h * .5))
    it.w = it.h * asp
    it.x = b.x
    top = b.y - b.h
    it.y = max(it.h + H * .1, top - H * .14)
    it.d = b.d
    it.pose = "flying"
    it.cord = (it.x, 0, it.x, it.y - it.h * .95)
    it.view = (W, H, y0)
    it.shadow_skip = True
    it.attach = ("over", (0.0, 1.0))
    trace.append("attach: %s hangs on a cord over the %s" % (it.concept, b.concept))


def _climb(it, b, W, H, y0, trace):
    """a climber clings to the trunk part way up, turned to the tree, the tree big enough to climb"""
    if b.h < H * .6 and not getattr(b, "_grown", False):
        b._grown = True
        b.y = max(b.y, min(H * .93, y0 + (H - y0) * .8))
        k = min(H * .74 / b.h, (b.y - H * .03) / b.h)
        if k > 1:
            b.h *= k
            b.w *= k
        b.haze = 0.0
    asp = it.w / max(1e-6, it.h)
    it.h = b.h * .2
    it.w = it.h * asp
    side = -1 if b.x >= W / 2 else 1
    it.x = b.x + side * (b.w * .06 + it.w * .3)
    it.y = b.y - b.h * .28
    it.facing = "left" if side > 0 else "right"
    it.d = b.d
    it.shadow_skip = True
    it.attach = ("climb", (side * .1, .28))
    trace.append("attach: %s climbs the %s trunk at y=%.0f" % (it.concept, b.concept, it.y))


def _peek_window(scene, trace):
    """rule: "a giraffe peeking into a second floor window": a tall creature looking IN at a window is outside a house
    (the parser made it a room); the window goes high on the house front, the creature stands beside it"""
    text = (scene.get("text") or "").lower()
    ents = scene["entities"]
    if not re.search(r"\b(peek\w*|peer\w*|look\w*|peep\w*|star\w*|gaz\w*)\s+(?:in|into|through|in at)\s+(?:a|an|the)?\s*(?:\w+\s+){0,3}windows?\b", text):
        return
    win = [i for i, e in enumerate(ents) if e["concept"] == "window"]
    tall = [i for i, e in enumerate(ents) if CONCEPTS.get(e["concept"], {}).get("animal") and CONCEPTS[e["concept"]].get("height", 0) >= 2.5]
    if not win or not tall or "house" not in CONCEPTS or any(is_building(e["concept"]) for e in ents):
        return
    ents.append({"concept": "house", "word": "house", "count": 1, "color": None, "shade": 1.0, "size": 1.0, "pose": None, "facing": None})
    h = len(ents) - 1
    scene["relations"] = [r for r in scene["relations"] if win[0] not in (r[0], r[2])] + [(win[0], "on", h), (tall[0], "next_to", h)]
    ents[win[0]].pop("wall", None)
    ents[win[0]]["peek"] = True
    scene["place"] = "field"
    scene["room"] = None
    trace.append("attach: the %s looks in at a window of a house, from outside" % ents[tall[0]]["concept"])


def _shelter(it, b, W, H, trace):
    """a little shelter (mushroom, leaf) grows into a roof over the creature: its cap just above the creature's head,
    standing right behind it"""
    asp = it.w / max(1e-6, it.h)
    it.h = b.h * 1.55
    it.w = max(it.h * asp, b.w * 1.3)
    it.x = b.x
    it.y = b.y - max(1.0, H * .006)
    it.d = b.d * 1.0001 + 1e-6
    it.rel = "behind_host"
    it.shelter_of = b
    it.attach = ("shelter", (0.0, 0.0))
    trace.append("attach: %s roof over the %s (h=%.0f)" % (it.concept, b.concept, it.h))
