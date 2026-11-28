"""Verbs -> poses and interactions (wave 11). A post-pass over the parsed scene: action words the main parser
left unknown or only half-used ("howling", "racing", "rearing", "grazing", "hanging upside down", "standing on one
leg", "waving", "balancing a ball on its nose", "carrying a key in its beak", "chasing", "sharing") become

  entity["pose"]            a body pose for the 3D families (pydraw3d.pose canonicalises it)
  entity["attrs"]["action"] what the hands / mouth do (wave, read, drink, eat, play, balance, carry ...)
  relations                 X holding Y (in a hand / mouth / beak), facing each other, fleeing (attrs["flee_from"])

Rules are about verbs and sentence shape, never about particular nouns: a verb belongs to the creature named just
before it ("a wolf howling"), or to the next one when it is used as an adjective ("a howling wolf").
"""
import re

# verb -> (pose or None, action or None); poses use the parser's -ing vocabulary (pydraw3d.pose canonicalises)
VERBS = {}


def _v(words, pose=None, action=None):
    for w in words.split():
        VERBS[w] = (pose, action)


_v("howling howls howl roaring roars baying crowing", "howling", "howl")
_v("racing galloping gallops sprinting sprints charging fleeing flees dashing dashes jogging jogs trotting trots", "running")
_v("running runs", "running")
_v("rearing rears", "rearing")
_v("grazing grazes foraging forages pecking pecks", "grazing", "eat")
_v("swimming swims paddling diving", "swimming")
_v("crawling crawls creeping creeps slithering slithers stalking sneaking sneaks prowling prowls", "crawling")
_v("hanging hangs dangling dangles swinging", "hanging")
_v("waving", None, "wave")
_v("balancing balances juggling juggles", None, "balance")
_v("reading reads", None, "read")
_v("drinking drinks sipping sips", None, "drink")
_v("eating eats munching munches nibbling nibbles chewing chews", None, "eat")
_v("playing plays strumming strums drumming", None, "play")
_v("carrying carries holding holds", None, "carry")
_v("kneeling kneels praying prays", "kneeling")
_v("dancing dances", "dancing", "dance")
_v("cheering cheers celebrating", None, "cheer")
_v("pointing", None, "point")
_v("singing sings", None, "sing")
_v("sleeping sleeps snoozing snoozes dozing dozes napping naps", "sleeping")
_v("sitting sits", "sitting")
_v("lying", "lying")
_v("walking walks strolling strolls marching marches wandering wanders hiking hikes", "walking")
_v("jumping jumps leaping leaps hopping pouncing pounces", "jumping")
_v("perching", "perched")
_v("flying soaring soars gliding glides hovering hovers", "flying")
_v("chasing chases", "running", "chase")
_v("coiled coiling", "coiled")

# rule: "drinking from / eating grass / sniffing the ground": a non-person creature eats with its head down
HEAD_DOWN = {"drink", "eat"}
MOUTH_WORDS = {"mouth", "beak", "bill", "teeth", "jaws", "snout", "trunk"}
HAND_WORDS = {"hand", "hands", "paw", "paws", "arms"}
FACE_VERBS = {"sharing", "share", "shares", "meeting", "meet", "meets", "greeting", "greets", "talking", "chatting",
              "kissing", "hugging", "dancing", "arguing", "fighting", "playing"}
DET = {"a", "an", "the", "two", "three", "four", "some", "one", "his", "her", "its", "their", "little", "big", "small", "young", "old", "cute", "baby"}


def _os_env():
    import os
    return os.environ.get("PYDRAW_EXP", "")


def _toks(text):
    text = re.sub(r'"[^"]*"', " ", text).lower().replace("-", " ").replace("'s", "")
    return re.findall(r"[a-z]+|\d+", text)


def _animate(e, CONCEPTS):
    c = CONCEPTS.get(e["concept"], {})
    return e["concept"] in ("person", "robot", "teddy bear", "alien", "astronaut", "snowman") or bool(c.get("animal"))


def _locate(toks, ents):
    """token position of each entity's word (first match at or after the previous entity)"""
    pos, at = [], 0
    for e in ents:
        w = (e.get("word") or e["concept"]).split()
        found = None
        for i in range(at, len(toks)):
            if toks[i:i + len(w)] == w or (len(w) == 1 and toks[i].rstrip("s") == w[0].rstrip("s")):
                found = i + len(w) - 1
                break
        pos.append(found)
        if found is not None:
            at = found + 1
    return pos


def family_of(concept):
    """the generator family a concept's 3D model belongs to (None for hand-made non-family models)"""
    from .registry import CONCEPTS
    ov = CONCEPTS.get(concept, {}).get("open_vocab")
    if ov:
        return ov.get("family")
    try:
        from .open_vocab import family_model
        fm = family_model(concept)
        return fm[0].family if fm else None
    except Exception:
        return None


def _remove(scene, k):
    ents = scene["entities"]
    del ents[k]
    re_ = lambda i: i - 1 if i > k else i
    scene["relations"] = [(re_(a), r, re_(b)) for a, r, b in scene["relations"] if a != k and b != k]
    acts = []
    for a in scene.get("actions", []):
        if a["subject"] == k or a.get("object") == k:
            if a["subject"] == k:
                continue
            a = dict(a, object=None)
        a = dict(a, subject=re_(a["subject"]), object=re_(a["object"]) if a.get("object") is not None else None)
        acts.append(a)
    if "actions" in scene:
        scene["actions"] = acts
    for e in ents:
        at = e.get("attrs") or {}
        if isinstance(at.get("flee_from"), int):
            at["flee_from"] = re_(at["flee_from"])


def apply(scene, trace):
    from .registry import CONCEPTS
    ents = scene["entities"]
    if not ents:
        return scene
    toks = _toks(scene.get("text", ""))
    text = " " + " ".join(toks) + " "
    # rule: "on its hind legs" / "on two legs" is a pose, not a thing ("hind" is also a female deer)
    for k in range(len(ents) - 1, -1, -1):
        e = ents[k]
        if e["concept"] in ("hind",) and (" hind legs" in text or " hind leg" in text) and k > 0:
            _remove(scene, k)
            ents[k - 1]["pose"] = "upright"
            trace.append("actions: 'on its hind legs' -> %s stands upright" % ents[k - 1]["concept"])
    # rule: an implied prop (a cup for "drinking") belongs to people; an animal drinks from the pond, not a cup
    for k in range(len(ents) - 1, -1, -1):
        w = (ents[k].get("word") or ents[k]["concept"])
        held_by = [a for a, r, b in scene["relations"] if b == k and r == "holding"]
        if held_by and w.split()[-1] not in toks and CONCEPTS.get(ents[held_by[0]]["concept"], {}).get("animal") and w.split()[-1] in ("cup", "mug", "glass"):
            trace.append("actions: no implied %s for an animal" % ents[k]["concept"])
            _remove(scene, k)
    pos = _locate(toks, ents)
    anim = [k for k, e in enumerate(ents) if _animate(e, CONCEPTS)]
    if anim and (" on its side " in text or " on her side " in text or " on his side " in text or " stretched out " in text):
        # wave 15 (animals): "a dog lying on its side" - the creature rig lies it flat on its side
        ents[anim[0]].setdefault("attrs", {})["lie"] = "side"
    if not anim:
        return scene

    def owner(i):
        """the creature a verb at token i belongs to"""
        # adjective use: "a howling wolf" (an article / adjective before, a creature right after)
        nxt = [k for k in anim if pos[k] is not None and i < pos[k] <= i + 3]
        prv = [k for k in anim if pos[k] is not None and pos[k] < i]
        if nxt and (i == 0 or toks[i - 1] in DET or toks[i - 1] == "and"):
            return min(nxt, key=lambda k: pos[k])
        if prv:
            return max(prv, key=lambda k: pos[k])
        return nxt[0] if nxt else None

    def _verb(k, i, t):
        e = ents[k]
        pose, act = VERBS[t]
        at = e.setdefault("attrs", {}) if e.get("attrs") is not None else e.setdefault("attrs", {})
        if act and not at.get("action"):
            at["action"] = act
        if pose in ("running", "walking", "jumping") and not at.get("gait"):
            at["gait"] = t   # wave 15 (animals): the creature rig draws the gait the verb names (trot / canter / gallop)
        if pose and e.get("pose") in (None, "standing") and not (pose == "flying" and e["concept"] == "person"):
            # rule: "hanging" a kite / "flying a kite" are not poses of the person
            if pose == "flying" and i + 1 < len(toks) and toks[i + 1] in DET:
                return
            e["pose"] = pose
            trace.append("actions: '%s' -> %s pose=%s action=%s" % (t, e["concept"], pose, act))
        elif act:
            trace.append("actions: '%s' -> %s action=%s" % (t, e["concept"], act))
        if act in HEAD_DOWN and e["concept"] != "person" and e.get("pose") in (None, "standing"):
            # rule: an animal eating / drinking (not holding food in its paws or beak) lowers its head to it
            if not any(w in MOUTH_WORDS | HAND_WORDS for w in toks[i:]):
                if family_of(e["concept"]) in ("primate",):
                    # rule: apes / monkeys eat from the hand: the food is held up to the mouth
                    for j, (a_, r_, b_) in enumerate(scene["relations"]):
                        if a_ == k and r_ in ("toward", "uses", "next_to") and CONCEPTS.get(ents[b_]["concept"], {}).get("height", 9) < .6:
                            scene["relations"][j] = (a_, "holding", b_)
                elif not (CONCEPTS.get(e["concept"], {}).get("flying") and "flower" in text):
                    e["pose"] = "grazing"
        if act == "chase":
            # rule: the chased one runs too, heading away from the chaser
            tgt = [b for a, r, b in scene["relations"] if a == k and r in ("toward", "next_to")]
            for b in tgt:
                ents[b]["pose"] = ents[b].get("pose") or "running"
                ents[b].setdefault("attrs", {})["flee_from"] = k
        if t in ("hanging", "hangs", "dangling") and "upside" in toks[i:i + 4]:
            at["upside_down"] = True

    for i, t in enumerate(toks):
        if t not in VERBS:
            continue
        k0 = owner(i)
        if k0 is None:
            continue
        ks = [k0]
        # rule: "a man and a woman dancing": a verb after "A and B" belongs to both
        for j in anim:
            if pos[j] is not None and pos[k0] is not None and pos[j] < pos[k0] and "and" in toks[pos[j]:pos[k0]] and \
                    not any(w in VERBS for w in toks[pos[j] + 1:pos[k0]]) and pos[k0] < i:
                ks.append(j)
        for k in ks:
            _verb(k, i, t)

    # rule: "hanging from a branch / tree": a hanging creature brings its own branch and trunk (the support is
    # part of the hanging pose), so the named support is not drawn a second time lying on the ground
    for k in [k for k in anim if ents[k].get("pose") == "hanging"]:
        if pos[k] is None:
            continue
        for j in range(len(ents) - 1, -1, -1):
            if j in anim or pos[j] is None or pos[j] <= pos[k]:
                continue
            if "from" in toks[pos[k]:pos[j]] and family_of(ents[j]["concept"]) in ("wood", "tree", None) and \
                    ents[j]["concept"] in ("branch", "tree", "stick", "limb", "bough", "vine", "palm tree", "pine") + tuple(
                    c for c in [ents[j]["concept"]] if family_of(c) in ("wood", "tree")):
                trace.append("actions: %s hangs from its own branch (drop separate %s)" % (ents[k]["concept"], ents[j]["concept"]))
                _remove(scene, j)
                pos = _locate(toks, scene["entities"])
                anim = [a for a, e in enumerate(scene["entities"]) if _animate(e, CONCEPTS)]
                break
    ents = scene["entities"]
    # rule: "standing on one leg" (or "on one foot")
    if re.search(r" on one (leg|foot) ", text):
        for k in anim:
            if ents[k].get("pose") in (None, "standing"):
                ents[k]["pose"] = "one_leg"
                trace.append("actions: 'on one leg' -> %s" % ents[k]["concept"])
                break
    # rule: "X ... in its mouth / beak / paws" = X holds the thing (it was parsed as 'thing on X')
    if any((" its %s " % w) in text or (" his %s " % w) in text or (" her %s " % w) in text or (" their %s " % w) in text
           for w in MOUTH_WORDS | HAND_WORDS):
        rels = []
        for a, r, b in scene["relations"]:
            if r in ("on", "in", "in_a") and b in anim and a > b:
                rels.append((b, "holding", a))
                ents[b].setdefault("attrs", {}).setdefault("action", "carry")
                trace.append("actions: %s held in %s's mouth / hands" % (ents[a]["concept"], ents[b]["concept"]))
            else:
                rels.append((a, r, b))
        scene["relations"] = rels
        # rule (night, knob mouth2=0): "a dog by the door with a leash in its mouth" - the thing right before
        # "in its mouth" is held by the nearest creature before it, even when the parser tied it to something else
        # (the leash hung 'on' the door)
        if dict(kv.split("=") for kv in _os_env().split(",") if "=" in kv).get("mouth2", "1") != "0":
            for i in range(len(toks) - 2):
                if toks[i] != "in" or toks[i + 1] not in ("its", "his", "her", "their") or toks[i + 2] not in MOUTH_WORDS | HAND_WORDS:
                    continue
                th = [k for k in range(len(ents)) if pos[k] is not None and pos[k] < i]
                if not th:
                    continue
                t_ = max(th, key=lambda k: pos[k])
                if pos[t_] != i - 1:
                    continue
                ow = [k for k in anim if pos[k] is not None and pos[k] < pos[t_] and k != t_]
                if not ow:
                    continue
                o_ = max(ow, key=lambda k: pos[k])
                had = any(a == o_ and r == "holding" and b == t_ for a, r, b in scene["relations"])
                scene["relations"] = [(a, r, b) for a, r, b in scene["relations"] if a != t_ and not (b == t_ and r != "holding")]
                if had:
                    continue
                scene["relations"].append((o_, "holding", t_))
                ents[o_].setdefault("attrs", {}).setdefault("action", "carry")
                trace.append("actions: %s held in %s's %s" % (ents[t_]["concept"], ents[o_]["concept"], toks[i + 2]))
    # rule: "balancing X on its nose / head" = holding it there
    for k in anim:
        at = ents[k].get("attrs") or {}
        if at.get("action") == "balance":
            held = [b for a, r, b in scene["relations"] if a == k and r == "holding"]
            if not held:
                cands = [b for b in range(len(ents)) if b not in anim and pos[b] is not None and pos[k] is not None and pos[b] > pos[k]]
                if cands:
                    b = cands[0]
                    scene["relations"] = [(x, r, y) for x, r, y in scene["relations"] if not ({x, y} == {k, b})]
                    scene["relations"].append((k, "holding", b))
                    trace.append("actions: %s balances %s" % (ents[k]["concept"], ents[b]["concept"]))
            if ents[k]["concept"] != "person" and ents[k].get("pose") in (None, "standing"):
                ents[k]["pose"] = "balancing"
    # rule: "sharing / meeting / greeting / talking": two creatures (or a pair) face each other
    if any(t in FACE_VERBS for t in toks) and not scene.get("arrange"):
        if len(anim) >= 2 or (len(anim) == 1 and ents[anim[0]]["count"] >= 2):
            if any(t in ("sharing", "share", "shares", "meeting", "meet", "meets", "greeting", "greets", "talking",
                         "chatting", "kissing", "hugging", "arguing", "fighting") for t in toks):
                scene["arrange"] = "facing"
                trace.append("actions: a shared action -> the two face each other")
    # rule: something swimming needs water: a swimming land animal with no place named goes in a lake; "swimming in
    # the sea" is out at sea, not on the beach
    swim = [k for k in anim if ents[k].get("pose") == "swimming"]
    if swim and (scene.get("place") in (None, "field", "beach")):
        if scene.get("place") is None or " sea " in text or " ocean " in text or " lake " in text:
            scene["place"] = "water"
            trace.append("actions: swimming -> water")
    # rule: "sharing an umbrella / a pizza": the first of them holds the shared thing between them
    for i, t in enumerate(toks):
        if t in ("sharing", "share", "shares") and anim:
            objs = [b for b in range(len(ents)) if b not in anim and pos[b] is not None and pos[b] > i]
            if objs and not any(r == "holding" and b == objs[0] for a, r, b in scene["relations"]):
                b = objs[0]
                scene["relations"] = [(x, r, y) for x, r, y in scene["relations"] if y != b and x != b]
                scene["relations"].append((anim[0], "holding", b))
                trace.append("actions: shared %s held between them" % ents[b]["concept"])
    # rule (night, knob flee=0): "a mouse running / fleeing / escaping from a cat" = a chase seen from the prey's side:
    # the prey runs away from the other creature, which runs after it
    import os as _os
    if dict(kv.split("=") for kv in _os.environ.get("PYDRAW_EXP", "").split(",") if "=" in kv).get("flee", "1") != "0":
        for i, t in enumerate(toks):
            if t in ("running", "runs", "racing", "dashing", "sprinting", "chasing") and i + 1 < len(toks) and toks[i + 1] == "after":
                # "a cheetah running after a gazelle" = the cheetah chases: the gazelle flees from it
                prv = [k for k in anim if pos[k] is not None and pos[k] < i]
                nxt = [k for k in anim if pos[k] is not None and pos[k] > i]
                if prv and nxt:
                    a, b = max(prv, key=lambda k: pos[k]), min(nxt, key=lambda k: pos[k])
                    if a != b and (ents[b].get("attrs") or {}).get("flee_from") is None:
                        ents[a]["pose"] = "running"
                        ents[a].setdefault("attrs", {}).setdefault("action", "chase")
                        ents[b]["pose"] = "running"
                        ents[b].setdefault("attrs", {})["flee_from"] = a
                        trace.append("actions: %s runs after %s (chase)" % (ents[a]["concept"], ents[b]["concept"]))
                continue
            if t not in ("running", "runs", "fleeing", "flees", "escaping", "escapes", "racing", "dashing") or i + 1 >= len(toks) \
                    or toks[i + 1] not in ("from", "away"):
                continue
            prv = [k for k in anim if pos[k] is not None and pos[k] < i]
            nxt = [k for k in anim if pos[k] is not None and pos[k] > i]
            if not prv or not nxt:
                continue
            a, b = max(prv, key=lambda k: pos[k]), min(nxt, key=lambda k: pos[k])
            if a == b or (ents[a].get("attrs") or {}).get("flee_from") is not None:
                continue
            ents[a]["pose"] = "running"
            ents[a].setdefault("attrs", {})["flee_from"] = b
            if ents[b].get("pose") in (None, "standing"):
                ents[b]["pose"] = "running"
                ents[b].setdefault("attrs", {}).setdefault("action", "chase")
            trace.append("actions: %s runs from %s (chase)" % (ents[a]["concept"], ents[b]["concept"]))
    # rule: "walking a dog" = the dog walks too
    for i, t in enumerate(toks):
        if t in ("walking", "walks") and i + 2 < len(toks) and toks[i + 1] in DET:
            for k in anim:
                if pos[k] is not None and i < pos[k] <= i + 3 and ents[k].get("pose") is None:
                    ents[k]["pose"] = "walking"
    return scene
