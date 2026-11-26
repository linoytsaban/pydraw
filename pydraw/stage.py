"""Staging (night round 1, scene lane): a picture with two or three subjects tells a little story through where they
stand, how big they are and who looks at whom.

  watching   "a cat watching a bird on a fence", "a dog looking at a butterfly", "a fox staring at a rabbit": the
             watcher is in the foreground on one third, big, turned toward what it watches; the watched thing (and
             what it sits on) is further back on the other third - an over-the-shoulder shot, not a row of specimens.
  facing     "a knight facing a dragon", "a fox confronting a badger": both on the ground on opposite thirds, facing
             each other (a flying creature that is faced comes down to face its opponent).
  feeding    "an old man feeding pigeons", "a girl feeding ducks": the fed animals stand on the ground around the
             feeder's feet, a few in front, all turned to the feeder (not flying overhead).
pre(scene, trace) runs before the layout builds instances; post(...) after it. Knob: PYDRAW_EXP stage=0.
rule: keyed on verbs + concept facts (animate, flying, size), never on prompt lists."""
import os
import re

from .registry import CONCEPTS

_EXP = dict(kv.split("=") for kv in os.environ.get("PYDRAW_EXP", "").split(",") if "=" in kv)

WATCH = {"watching", "watches", "watch", "looking at", "looks at", "staring at", "stares at", "gazing at", "gazes at",
         "observing", "observes", "eyeing", "eyes", "admiring", "admires", "peeking at", "peeks at", "spying on",
         "stalking", "stalks", "glaring at", "peering at", "looking up at", "looking down at", "watching over"}
FACE = {"facing", "faces", "confronting", "confronts", "challenging", "challenges", "fighting", "fights", "battling",
        "battles", "attacking", "attacks", "dueling", "duelling", "squaring off with", "standing up to"}
FEED = {"feeding", "feeds", "feed"}


def enabled():
    return _EXP.get("stage", "1") != "0"


def _animate(concept):
    c = CONCEPTS.get(concept, {})
    return bool(c.get("animal")) or concept == "person" or (c.get("open_vocab") or {}).get("family") in ("creature", "animal")


def _word_pos(text, e):
    for w in ((e.get("word") or e["concept"]).split()[-1], e["concept"].split()[-1]):
        m = re.search(r"\b%s(?:e?s)?\b" % re.escape(w.rstrip("s")), text)
        if m:
            return m.start(), m.end()
    return None


def pre(scene, trace):
    """'X facing Y' between two animate things -> X turned toward Y (the parser keeps no relation for 'facing')"""
    from .world import pre as _world_pre   # wave 13 (world): crop fields, light words
    _world_pre(scene, trace)
    if not enabled():
        return
    ents = scene["entities"]
    text = (scene.get("text") or "").lower()
    if scene.get("place") == "beach" and ents and all(CONCEPTS.get(e["concept"], {}).get("setting") in ("water", "underwater") for e in ents) \
            and not re.search(r"\b(beach|shore|sand|sandy|coast|seaside|dunes?|surf|waves? crashing)\b", text):
        # rule: a ship "at sea" / "on the ocean" is out on open water, not parked on the sand of a beach
        scene["place"] = "water"
        trace.append("stage: only boats / sea things and no shore word -> open water")
    for e in ents:
        # rule: "a family of snowmen / ducks" = two grown-ups and smaller young, not identical clones
        w = (e.get("word") or e["concept"]).split()[-1]
        if e.get("count", 1) > 1 and re.search(r"\bfamily of\s+(?:\w+\s+)?%s\b" % re.escape(w), text):
            e["family"] = True
            trace.append("stage: a family of %s -> mixed sizes" % w)
    if scene.get("place") == "table":
        # rule: "a cozy kitchen ... with bread on the counter" is the KITCHEN (a room with a table), not a tabletop close-up
        m = re.search(r"\b(kitchen|bedroom|bathroom|classroom|office|library|garage|cafe|restaurant|living room|dining room)\b", text)
        if m:
            rm = {"living room": "room", "dining room": "room"}.get(m.group(1), m.group(1))
            from .layout import ROOMS
            if rm in ROOMS:
                scene["place"] = rm
                trace.append("stage: '%s' named -> the room, not a tabletop close-up" % m.group(1))
    for e in ents:
        # rule: "a field of sunflowers / tulips / lavender" = rows of them receding to the horizon, not two big ones
        c = CONCEPTS.get(e["concept"], {})
        w = (e.get("word") or e["concept"]).split()[-1]
        if not c.get("animal") and c.get("height", 9) <= 3.5 and c.get("setting") in ("field", "garden", "farm", "table") and \
                re.search(r"\b(?:field|fields|meadow|sea|carpet|rows|row)\s+of\s+(?:\w+\s+){0,2}%s\b" % re.escape(w), text) and not e.get("count_explicit"):
            e["count"] = 21
            e["field_of"] = True
            trace.append("stage: a field of %s -> rows receding to the horizon" % w)
    if len(ents) < 2:
        return
    related = {(s, o) for s, r, o in scene["relations"]} | {(o, s) for s, r, o in scene["relations"]}
    for i in range(len(ents) - 1):
        j = i + 1
        if (i, j) in related or not (_animate(ents[i]["concept"]) and _animate(ents[j]["concept"])):
            continue
        a, b = _word_pos(text, ents[i]), _word_pos(text, ents[j])
        if not a or not b or b[0] <= a[1]:
            continue
        between = text[a[1]:b[0]]
        verb = next((v for v in sorted(FACE, key=len, reverse=True) if re.search(r"\b%s\b" % v, between)), None)
        if verb:
            scene["relations"].append((i, "toward", j))
            scene.setdefault("actions", []).append({"subject": i, "verb": verb, "object": j})
            scene["arrange"] = scene.get("arrange") or "facing"
            trace.append("stage: '%s' -> %s faces %s" % (verb, ents[i]["concept"], ents[j]["concept"]))


def post(insts, scene, W, H, y0, trace):
    if not enabled():
        return
    _sky_bodies(insts, W, H, y0, trace)
    _air = re.search(r"\b(?:through|among|above|across|in|over)\s+the\s+(?:clouds|sky|air)\b", (scene.get("text") or "").lower())
    if scene.get("place") == "sky" or (_air and _EXP.get("airborne", "1") != "0"):
        for it in insts:
            # rule: in a sky scene ("a whale swimming through the clouds") an unsupported subject is airborne, not on a lawn
            _w = (scene["entities"][it.ent].get("word") or it.concept) if it.ent < len(scene["entities"]) else it.concept
            if _EXP.get("skyover", "1") != "0" and not it.info.get("flying") and re.search(
                    r"\bunder\s+(?:a|an|the)?\s*(?:\w+\s+){0,2}sky\b", (scene.get("text") or "").lower()):
                continue   # rule (wave 13 director): "wildflowers under a blue sky" grow on the ground, the sky is above them
            if _EXP.get("skyover", "1") != "0" and not it.info.get("flying") and re.search(
                    r"\b(?:over|above|on top of|beneath|below|under)\s+(?:a|an|the|my|our|his|her|their)?\s*(?:\w+\s+)?%s\b" % re.escape(_w),
                    (scene.get("text") or "").lower()):
                continue   # rule (wave 13 director, critic4 S8): "a sky full of stars over a tent" - the tent stays on the ground
            if it.pose != "flying" and getattr(it, "bound", None) is None and hasattr(it, "x") and it.ent == 0:
                it.pose = "flying"
                it.y = H * .5 + it.h * .5 if scene.get("place") == "sky" else min(H * .5 + it.h * .5, y0 - H * .03)
                it.x = W * .5
                trace.append("stage: %s floats in the sky scene" % it.concept)
    _fields(insts, scene, W, H, y0, trace)
    _depth(insts, scene, W, H, y0, trace)
    _peek_behind(insts, scene, W, H, y0, trace)
    acts = scene.get("actions") or []
    by_ent = {}
    for it in insts:
        by_ent.setdefault(it.ent, []).append(it)
    for act in acts:
        s, o, verb = act.get("subject"), act.get("object"), (act.get("verb") or "").lower()
        if not isinstance(s, int) or not isinstance(o, int) or s not in by_ent or o not in by_ent:
            continue
        S_, O_ = by_ent[s], by_ent[o]
        if verb in WATCH and len(S_) == 1 and s == 0:
            _watch(S_[0], O_, insts, W, H, y0, trace)
        elif verb in FACE and len(S_) == 1 and len(O_) == 1:
            _face(S_[0], O_[0], insts, W, H, y0, trace)
        elif verb in FEED and len(S_) == 1 and O_ and CONCEPTS.get(O_[0].concept, {}).get("animal") and O_[0].info.get("height", 9) < S_[0].info.get("height", 0):
            _feed(S_[0], O_, insts, W, H, y0, trace)


def _group(it, insts):
    """the thing plus what it stands on and what stands on it (moved together)"""
    root = it
    while getattr(root, "bound", None) is not None and root.rel == "on" and hasattr(root.bound, "x"):
        root = root.bound
    out = [root]
    for _ in range(3):
        for o in insts:
            if o not in out and getattr(o, "bound", None) in out and o.rel == "on" and hasattr(o, "x"):
                out.append(o)
    return root, out


def _watch(w, targets, insts, W, H, y0, trace):
    if not hasattr(w, "x") or getattr(w, "bound", None) is not None and w.rel == "on":
        return
    if any(getattr(t, "held_by", None) is not None for t in targets):
        return
    t0 = targets[0]
    root, grp = _group(t0, insts)
    if w in grp:
        return
    side = -1 if w.x <= root.x else 1       # the watcher keeps its side of the picture
    # rule: the watcher is close to the camera: big, its feet near the bottom edge, on its third
    k = max(1.0, min(6.0, H * .42 / max(1e-6, w.h)))
    w.h *= k
    w.w *= k
    w.y = max(min(H * .975, y0 + (w.y - y0) * k) if w.y > y0 + 1 else H * .97, H * .93)
    w.d = getattr(w, "d", 1.0) / k if getattr(w, "d", 0) else getattr(w, "d", 0)
    w.x = W * (.5 + side * .27)
    w.haze = 0.0
    # the watched group goes to the other third, behind
    gx = W * (.5 - side * .2)
    dx = gx - root.x
    if root.pose == "flying" or t0.pose == "flying":
        dx = W * (.5 - side * .22) - t0.x
        for t in targets:
            t.x += dx
            t.y = min(t.y, w.y - w.h * .7)
            if t.h < H * .09:
                t.w *= H * .09 / t.h
                t.h = H * .09
    else:
        for m in grp:
            m.x += dx
        for t in targets:
            if t not in grp:
                t.x += dx
        if root.y > w.y - H * .04:   # rule: the watched thing stands further back than the watcher
            s = max(.55, (w.y - H * .06 - y0) / max(1e-6, root.y - y0))
            for m in grp:
                m.y = y0 + (m.y - y0) * s
                m.h *= s
                m.w *= s
                m.x = gx + (m.x - gx) * s
                if getattr(m, "d", 0):
                    m.d /= s
    # the watcher must not cover the watched: slide it toward its edge if they overlap
    tl, tr = min(m.x - m.w / 2 for m in [t0]), max(m.x + m.w / 2 for m in [t0])
    if side < 0 and w.x + w.w * .35 > tl:
        w.x = max(w.w * .3, tl - w.w * .35)
    if side > 0 and w.x - w.w * .35 < tr:
        w.x = min(W - w.w * .3, tr + w.w * .35)
    w.facing = "right" if side < 0 else "left"
    w.stage_fg = True
    trace.append("stage: %s watches from the foreground (%s third), %s further back" % (w.concept, "left" if side < 0 else "right", t0.concept))


def _face(a, b, insts, W, H, y0, trace):
    if not hasattr(a, "x") or not hasattr(b, "x"):
        return
    if b.pose == "flying" and not getattr(b, "bound", None):
        # rule: a creature being faced comes down to the ground line of its opponent, at its own size
        b.pose = None
        b.y = a.y
        hb = max(b.h, a.h * min(2.2, max(.4, b.world_h / max(1e-6, a.world_h))))
        b.w *= hb / b.h
        b.h = hb
        b.d = getattr(a, "d", 0)
    left, right = (a, b) if a.x <= b.x else (b, a)
    gap = W * .04
    span = left.w + right.w + gap
    if span > W * .94:   # rule: two opponents both fit the frame, side by side (scaled about the ground line)
        k = W * .94 / span
        for m in (left, right):
            m.h *= k
            m.w *= k
            m.y = y0 + (m.y - y0) * (k ** .5) if m.y > y0 else m.y
        span = left.w + right.w + gap
    if span < W * 1.02:
        c = W / 2
        left.x = c - span / 2 + left.w / 2
        right.x = c + span / 2 - right.w / 2
    left.facing, right.facing = "right", "left"
    trace.append("stage: %s and %s face each other" % (a.concept, b.concept))


def _feed(f, birds, insts, W, H, y0, trace):
    if not hasattr(f, "x"):
        return
    side = 1 if f.x <= W / 2 else -1
    n = len(birds)
    for j, b in enumerate(birds):
        if getattr(b, "bound", None) is not None and b.rel == "on":
            continue
        b.pose = None
        hb = min(max(f.h * .26, H * .07), f.h * .34)
        b.w *= hb / max(1e-6, b.h)
        b.h = hb
        # rule: they gather on the ground in a loose fan in front of / beside the feeder, all turned to the feeder
        u = (j + .5) / n
        b.x = f.x + side * (f.w * .55 + u * f.w * 1.6) + (-1) ** j * f.w * .08
        b.y = f.y + (H - f.y) * (.12 + .5 * ((j * 37) % 7) / 7)
        b.y = min(b.y, H * .985)
        b.d = getattr(f, "d", 0)
        b.facing = "left" if b.x > f.x else "right"
        b.haze = 0.0
    f.facing = "right" if side > 0 else "left"
    trace.append("stage: %d %s gather on the ground at the %s's feet" % (n, birds[0].concept, f.concept))


SKY_BODIES = {"full moon", "crescent moon", "moon", "planet", "sun"}


def _sky_bodies(insts, W, H, y0, trace):
    """rule: a moon / planet in the sky goes high in the corner the subject looks toward (a wolf howls up at it),
    never behind the subject's head where it hides"""
    bodies = [it for it in insts if it.concept in SKY_BODIES and hasattr(it, "x") and not any(getattr(o, "bound", None) is it for o in insts)]
    subs = [it for it in insts if it not in bodies and hasattr(it, "x") and it.pose != "flying"]
    if len(bodies) != 1 or not subs:
        return
    m = bodies[0]
    s0 = subs[0]
    side = 1 if s0.facing == "right" else -1
    if abs(s0.x - W / 2) > W * .15:   # an off-centre subject: the moon takes the open side
        side = 1 if s0.x < W / 2 else -1
    m.h = max(m.h, H * .13)
    m.w = m.h * m.info["aspect"]
    m.x = W * (.5 + side * .3)
    top = min(o.y - o.h for o in subs)
    m.y = max(m.h + H * .04, min(H * .3, top - H * .02) if top - H * .02 > m.h + H * .04 else m.h + H * .04)
    m.bound = None
    m.rel = None
    m.pose = "flying"
    m.stack_top = False
    trace.append("stage: %s high in the %s corner of the sky" % (m.concept, "right" if side > 0 else "left"))


def _fields(insts, scene, W, H, y0, trace):
    """rows of a 'field of X' in perspective: a full front row big at the bottom edge, rows shrinking toward the horizon"""
    ents = scene["entities"]
    for ei, e in enumerate(ents):
        if not e.get("field_of"):
            continue
        its = [it for it in insts if it.ent == ei and hasattr(it, "x")]
        if len(its) < 6:
            continue
        rows = [(.985, 4), (.86, 5), (.76, 5), (.68, 7)]
        top_h = H * .3
        yb = H * .985
        others = [it for it in insts if it.ent != ei and hasattr(it, "x") and it.pose != "flying"
                  and (getattr(it, "bound", None) is None or getattr(it.bound, "ent", None) == ei)]
        if others:
            # rule: someone standing in the field is in front of it: the field starts a row back, the figure is big
            rows = [(.88, 5), (.78, 5), (.7, 6), (.64, 5)]
            for o in others[:1]:
                kk = max(1.0, H * .45 / max(1e-6, o.h))
                o.h *= kk
                o.w *= kk
                o.y = H * .975
                o.x = W * .5
                o.d = .5
                o.bound = o.rel = None
                o.haze = 0.0
        k = 0
        for r, (fy, n) in enumerate(rows):
            y = y0 + (H - y0) * (fy - (1 - (H * .985 - y0) / max(1.0, H - y0)) * 0) if False else y0 + (yb - y0) * ((fy - .6) / .385) ** 1.6
            for j in range(n):
                if k >= len(its):
                    break
                it = its[k]
                k += 1
                sc = max(.08, (y - y0) / max(1.0, yb - y0))
                asp = it.w / max(1e-6, it.h)
                it.h = max(3.0, top_h * sc)
                it.w = it.h * asp
                it.x = W * (j + .5 + (.5 if r % 2 else 0) * .9) / n + it.rng.uniform(-.04, .04) * W
                it.y = y + it.rng.uniform(-.01, .01) * H * sc
                it.d = 1.0 / max(1e-3, sc)
                it.bound, it.rel, it.pose = None, None, None
                it.haze = .35 * (1 - sc)
        for it in its[k:]:   # extras: hidden in the far haze line
            it.h = it.w = 0.5
            it.y = y0 + 1
        trace.append("stage: field of %s in %d receding rows" % (e.get("word"), len(rows)))


def _depth(insts, scene, W, H, y0, trace):
    """rule (knob depth=0): two or three companions with nothing tying them ("a fox and a rabbit in a meadow", "a cow, a
    pig and a sheep") stand in a shallow diagonal / arc instead of a flat specimen row: the subject (first named) keeps
    the front, the next ones step back a little (smaller, higher on the ground, a touch of haze). No overlap is created:
    x stays, so prompts that ask for counts or sides read the same."""
    if _EXP.get("depth", "1") == "0" or scene.get("arrange") or scene.get("place") in ("sky", "space", "underwater", "studio"):
        return
    if any(r in ("left_of", "right_of", "behind", "in_front_of", "above", "below", "under") for _, r, _o in scene["relations"]):
        return
    ground = [it for it in insts if hasattr(it, "x") and it.pose != "flying" and getattr(it, "bound", None) is None
              and not getattr(it, "attach_kind", None) and not getattr(it, "stage_fg", False) and not getattr(it, "implicit", False)]
    ents = {it.ent for it in ground}
    if not 2 <= len(ground) <= 3 or len(ents) != len(ground) or len(insts) != len(ground) + sum(
            1 for it in insts if getattr(it, "bound", None) in ground):
        return
    if any(not (CONCEPTS.get(it.concept, {}).get("animal") or it.concept == "person") for it in ground):
        return
    if any(e.get("field_of") or e.get("family") for e in scene["entities"]):
        return
    if any(it.y <= y0 + 2 for it in ground):
        return
    order = sorted(ground, key=lambda it: it.ent)
    steps = [1.0, .84, .88] if len(order) == 3 else [1.0, .84]
    if len(order) == 3:   # an arc: the middle one (by x) steps back, the outer two stay near
        mid = sorted(order, key=lambda it: it.x)[1]
        steps = [1.0 if it is not mid else .84 for it in order]
    for it, k in zip(order, steps):
        if k >= 1.0:
            continue
        movers = [it] + [o for o in insts if getattr(o, "bound", None) is it]
        for m in movers:
            m.y = y0 + (m.y - y0) * k
            m.h *= k
            m.w *= k
            if getattr(m, "d", 0):
                m.d /= k
            m.haze = min(.5, getattr(m, "haze", 0) + .06)
    trace.append("stage: %d companions staggered in depth (%s)" % (len(order), "arc" if len(order) == 3 else "diagonal"))


def _peek_behind(insts, scene, W, H, y0, trace):
    """rule: "a fox peeking out from behind a tree", "a clown peeking from behind a tree", "a child hiding behind a
    curtain": the peeker stands just behind the cover, at its edge, half of it hidden, turned out toward the open side"""
    text = (scene.get("text") or "").lower()
    m = re.search(r"\b(peek\w*|peer\w*|peep\w*|hid\w*|lurk\w*|spy\w*|watch\w*|look\w*)\s+(?:out\s+)?(?:from\s+)?behind\s+(?:a|an|the|some)?\s*", text)
    if not m:
        return
    ents = scene["entities"]
    before = [i for i, e in enumerate(ents) if _word_pos(text, e) and _word_pos(text, e)[0] < m.start()]
    after = [i for i, e in enumerate(ents) if _word_pos(text, e) and _word_pos(text, e)[0] >= m.end() - 1]
    if not before or not after:
        return
    S_ = [it for it in insts if it.ent == before[-1] and hasattr(it, "x")]
    C_ = [it for it in insts if it.ent == min(after, key=lambda i: _word_pos(text, ents[i])[0]) and hasattr(it, "x")]
    if len(S_) != 1 or not C_ or S_[0].pose == "flying" or C_[0].pose == "flying":
        return
    p, c = S_[0], C_[0]
    if not (CONCEPTS.get(p.concept, {}).get("animal") or p.concept == "person"):
        return
    side = 1 if c.x <= W / 2 else -1          # peek out toward the wider open side of the picture
    p.bound, p.rel = None, None
    p.x = c.x + side * (c.w * .5 - p.w * .1)   # about half the peeker shows past the cover's edge
    p.y = c.y - max(1.0, H * .006)            # a hair behind the cover's base line: drawn first
    if p.h > c.h * .95:
        k = c.h * .95 / p.h
        p.h *= k
        p.w *= k
    if getattr(c, "d", 0):
        p.d = c.d * 1.02
    p.facing = "right" if side > 0 else "left"
    p.haze = getattr(c, "haze", 0)
    trace.append("stage: %s peeks out from behind the %s (%s edge)" % (p.concept, c.concept, "right" if side > 0 else "left"))
