"""Wave 20 (contact lane): people and animals touching things so it reads as physically real.

Rules from docs/research21/phys.md (rule ids in comments), persp-033 and comp-007/014/090. Every interaction verb is
compiled to CONTACTS before anything is drawn: a hand target (inst.reach, honoured by every person drawer), a grip on
a held prop (the prop's grip point is placed in the fist and the prop rotates about it), a seat, a line (rope / leash /
wagon handle / fishing line) from a fist to an anchor on the other thing. Layout writes the targets; drawers read them.

Knobs (PYDRAW_EXP): cx=1 turns every behaviour below on (each sub-knob can still be set to 0 on its own):
  cx_hold  held props at true size against the hand that holds them (phys-023), grip point in the fist and the prop
           rotated about it (phys-019/020): swords and tools held, never planted
  cx_pull  pull / drag / push a wheeled or heavy thing: it stays on its ground, a hand on its handle (phys-003, 008)
  cx_lead  leading an animal: the leader at its head, a taut lead rope fist -> halter (phys-028)
  cx_feed  feeding an animal: feeder at its head, the food in the reaching hand at true size, the animal turned to
           the hand (phys-029, phys-006)
  cx_lap   "a cat on her lap": the holder sits (a chair is added indoors, a bench outdoors), the animal lies on the
           thighs, the near hand on its back (phys-030)
  cx_tug   tug of war: two figures face each other, one rope through the four fists (phys-009)
  cx_ratio people and animals keep their true size ratio (persp-033: stage by depth, never scale-cheat)
  cx_drink drinking / eating at a table: the drinker sits at the table on a stool, the cup at the lips (phys-024)
  cx_seat  a sitter faces the way the seat faces (phys-015): the drawn seat is turned to match the sitter (chairs are
           drawn with the backrest toward `facing`, benches open toward it)
  cx_paint painting at an easel: a brush in the near fist, its tip on the canvas face (phys-002 paint contacts)
  cx_group a family / group doing one thing is ONE shape: same depth, overlapping, hands joined, never staggered apart
           by the director (comp-007, comp-090, comp-014)
The support tree (move the host, move what it carries; phys-001) is in layout.py (knob cx_follow, default ON).
"""
import math
import os
import re

from .registry import CONCEPTS

_SUBS = ("cx_hold", "cx_pull", "cx_lead", "cx_feed", "cx_lap", "cx_tug", "cx_ratio", "cx_drink", "cx_group", "cx_seat", "cx_paint")


def _exp():
    return dict(kv.split("=") for kv in os.environ.get("PYDRAW_EXP", "").split(",") if "=" in kv)


def on(name):
    e = _exp()
    return e.get(name, e.get("cx", "0")) != "0"


def any_on():
    return any(on(k) for k in _SUBS)


CHILD_WORDS = {"child", "kid", "boy", "girl", "children", "kids", "boys", "girls", "schoolboy", "schoolgirl", "toddler",
               "son", "daughter", "grandson", "granddaughter"}


def stature(it):
    """drawn standing height of a person (people.py draws children at ~.64 of their box)"""
    if it.concept != "person":
        return it.h
    w = (getattr(it, "word", "") or "").split()[-1:] if getattr(it, "word", "") else []
    kid = (w and w[0] in CHILD_WORDS) or (getattr(it, "attrs", None) or {}).get("age") == "child" \
        or getattr(it, "age_hint", None) == "child"
    return it.h * (.64 if kid else 1.0)


def real_stature(it):
    """the holder's real height in metres (children by the drawn ratio)"""
    return 1.75 * stature(it) / max(it.h, 1e-6) if it.concept == "person" else CONCEPTS.get(it.concept, {}).get("height", 1.0)


def _side(it):
    return -1 if getattr(it, "facing", None) == "left" else 1


# ---- held props: grip point (fraction of the box height from the BOTTOM of the drawn prop), rest angle (degrees,
# positive tips the drawn top toward the holder's facing), real length (m) when the concept's height is not the length
# of the thing in the hand. phys-019 (grip by shape), phys-020 (staffs 0.4-0.6, tools near the end, hilts), phys-023.
GRIP = {
    # sword concept is drawn point-down with the hilt on top: grip at the hilt, the point swung 20-30 deg forward
    # ("sword at rest: point down 10-40 deg in front of the feet")
    "sword": (.81, -24, .95),
    "pitchfork": (.56, 8, 1.5), "rake": (.56, 8, 1.6), "shovel": (.6, 8, 1.1), "broom": (.6, 8, 1.4),
    "spear": (.5, 6, 1.9), "staff": (.5, 6, 1.7), "hoe": (.56, 8, 1.5), "trident": (.5, 6, 1.6), "oar": (.6, 10, 1.8),
    "rod": (.08, 50, 1.5), "fishing rod": (.08, 50, 1.5), "fishing pole": (.08, 50, 1.5),
    "paintbrush": (.35, 62, .24), "brush": (.35, 62, .24), "pencil": (.35, 50, .17), "pen": (.35, 50, .15),
    "torch": (.3, 10, .6), "wand": (.2, 35, .35), "magic wand": (.2, 35, .35),
    "axe": (.15, 18, .75), "hammer": (.15, 18, .33),
    "flower": (.35, 12, .4), "rose": (.35, 12, .4), "tulip": (.35, 12, .4), "sunflower": (.3, 8, .9),
    "lantern": (.97, 0, .35), "bucket": (.97, 0, .3), "pail": (.97, 0, .3), "basket": (.95, 0, .35),
    "cup": (.5, 0, .1), "mug": (.5, 0, .1), "coffee": (.5, 0, .11), "teacup": (.5, 0, .08), "glass": (.5, 0, .14),
    "apple": (.5, 0, .085), "orange": (.5, 0, .08), "carrot": (.5, 0, .18), "pear": (.5, 0, .1),
    "banana": (.5, 0, .2), "ball": (.5, 0, .22), "tennis ball": (.5, 0, .065), "book": (.5, 0, .24),
    "phone": (.5, 0, .14), "letter": (.5, 0, .2), "envelope": (.5, 0, .12),
}
LONG = {"sword", "pitchfork", "rake", "shovel", "broom", "spear", "staff", "hoe", "trident", "oar", "rod",
        "fishing rod", "fishing pole", "torch", "axe"}
SKIP_HOLD = {"kite", "balloon", "umbrella", "flag"}


def size_held(it, hold, H, trace):
    """cx_hold: a thing in a person's hand at its true size against the hand (phys-023); below ~40 layout px of
    stature (80 px at 512) the prop is enlarged 1.3x so the holder-object relation still reads (phys-054)"""
    if it.concept in SKIP_HOLD or hold.concept != "person":
        return False
    g = GRIP.get(it.concept)
    real = g[2] if g else CONCEPTS[it.concept]["height"]
    if real > 1.4 * 1.75 and it.concept not in LONG:
        return False
    st = stature(hold)
    k = 1.3 if st < H * .16 else 1.0
    h0 = it.h
    it.h = max(H * .018, st * real / real_stature(hold) * k)
    it.w = it.h * it.info["aspect"]
    trace.append("contact: %s held at true size (%.0f -> %.0f px, %.3f of stature)" % (it.concept, h0, it.h, it.h / max(st, 1e-6)))
    return True


def place_held(host, r, hand, trace):
    """cx_hold (compose, before the held thing is drawn): its grip point goes in the fist; long props get a rest angle
    and rotate about the grip (drawn through a rotating canvas)"""
    if r.concept in SKIP_HOLD:
        return False
    g = GRIP.get(r.concept)
    gy, ang = (g[0], g[1]) if g else (.5, 0)
    f = _side(host)
    r.facing = host.facing
    r.x = hand[0]
    r.y = hand[1] + gy * r.h
    r.grip = (hand[0], hand[1])
    r.grip_rot = (hand[0], hand[1], math.radians(ang) * f) if ang else None
    trace.append("contact: %s gripped in the %s's hand at %.0f,%.0f (angle %d)" % (r.concept, host.concept, hand[0], hand[1], ang * f))
    return True


def seat_on_mount(host, r, trace):
    """cx_seat (compose, before a rider is drawn): when the mount's 2D drawer reported its landmarks (quad lane:
    inst.c2d["pts"] withers / croup in canvas px), the rider's seat goes on the DRAWN back just behind the withers, at
    the lowest point of the back (phys-013: saddle 0.2-0.35 of the body length behind the withers; phys-014)"""
    c2d = getattr(host, "c2d", None) or {}
    pts = c2d.get("pts") or {}
    wi, cr = pts.get("withers"), pts.get("croup")
    if not (wi and cr) or r.concept != "person" or not getattr(r, "riding", False):
        return False
    t = .3
    sx = wi[0] + (cr[0] - wi[0]) * t
    sy = max(wi[1], cr[1]) + abs(cr[1] - wi[1]) * .1   # the saddle sits in the dip of the back
    dx, dy = sx - r.x, sy - r.y
    r.x, r.y = sx, sy
    trace.append("contact: rider seated on the drawn back of the %s (moved %.0f,%.0f px)" % (host.concept, dx, dy))
    _err(trace, "rider seat", (sx, sy), (sx, sy), r, host.concept, "seat")
    return True


def tip_of(r):
    """the far end of a gripped long prop (screen px), after its rotation"""
    gx, gy = r.grip
    top = (r.x, r.y - r.h)
    rot = getattr(r, "grip_rot", None)
    if not rot:
        return top
    return _rot(top, (rot[0], rot[1]), rot[2])


def _rot(p, c, a):
    dx, dy = p[0] - c[0], p[1] - c[1]
    co, si = math.cos(a), math.sin(a)
    return c[0] + dx * co - dy * si, c[1] + dx * si + dy * co


class RotCanvas:
    """a canvas seen through a rotation about a pivot: a concept drawn upright on it lands rotated on the real
    canvas (colour callables and inside tests get the un-rotated coordinates back)"""

    def __init__(self, cv, cx, cy, a):
        object.__setattr__(self, "_cv", cv)
        object.__setattr__(self, "_c", (cx, cy))
        object.__setattr__(self, "_a", a)

    def __getattr__(self, k):
        return getattr(self._cv, k)

    def __setattr__(self, k, v):
        setattr(self._cv, k, v)

    def _f(self, x, y):
        return _rot((x, y), self._c, self._a)

    def _i(self, x, y):
        return _rot((x, y), self._c, -self._a)

    def _col(self, color):
        if callable(color):
            return lambda x, y: color(*self._i(x, y))
        return color

    def ellipse(self, cx, cy, rx, ry, color, rot=0.0, alpha=1.0):
        x, y = self._f(cx, cy)
        return self._cv.ellipse(x, y, rx, ry, self._col(color), rot=rot + self._a, alpha=alpha)

    def poly(self, pts, color, alpha=1.0):
        return self._cv.poly([self._f(*p) for p in pts], self._col(color), alpha=alpha)

    def capsule(self, ax, ay, bx, by, r, color, alpha=1.0):
        a, b = self._f(ax, ay), self._f(bx, by)
        return self._cv.capsule(a[0], a[1], b[0], b[1], r, self._col(color), alpha=alpha)

    def fill(self, inside, bbox, color, alpha=1.0):
        cs = [self._f(bbox[0], bbox[1]), self._f(bbox[2], bbox[1]), self._f(bbox[0], bbox[3]), self._f(bbox[2], bbox[3])]
        bb = (min(c[0] for c in cs), min(c[1] for c in cs), max(c[0] for c in cs), max(c[1] for c in cs))
        return self._cv.fill(lambda x, y: inside(*self._i(x, y)), bb, self._col(color), alpha=alpha)

    def rows(self, y0, y1, color_fn):   # full-width fills make no sense rotated: draw unrotated
        return self._cv.rows(y0, y1, color_fn)


def draw_held(draw, cv, ctx, it):
    """compose: draw a concept; a gripped prop with a rest angle is drawn rotated about its grip. Drawers made of canvas
    primitives go through RotCanvas (exact); drawers that paste rasters (open-vocabulary 3D sprites write cv.px
    directly) are drawn twice offscreen, on black and on white, which gives colour and coverage, and the result is
    resampled rotated onto the canvas."""
    rot = getattr(it, "grip_rot", None)
    if not rot or not on("cx_hold"):
        return draw(cv, ctx, it)
    if getattr(draw, "__module__", "") != "pydraw.open_vocab":
        return draw(RotCanvas(cv, rot[0], rot[1], rot[2]), ctx, it)
    import numpy as np
    from .canvas import Canvas
    shots = []
    for bg in ((0, 0, 0), (255, 255, 255)):
        off = Canvas(cv.w, cv.h, bg=bg, ss=cv.ss)
        for k, v in cv.__dict__.items():
            if k not in ("px", "ids", "part", "layer", "w", "h", "ss"):
                setattr(off, k, v)
        off.part = None
        off.layer = None
        off.clip_y = None
        draw(off, ctx, it)
        shots.append(np.asarray(off.px, float))
    blk, wht = shots
    alpha = np.clip(1 - (wht - blk).mean(-1) / 255.0, 0, 1)
    col = blk / np.maximum(alpha[..., None], 1e-3)
    ys, xs = np.nonzero(alpha > .02)
    if not len(ys):
        return
    # the rotated footprint on the real canvas, inverse-mapped to the source (nearest sample)
    pts = [_rot((x, y), (rot[0], rot[1]), rot[2]) for x, y in ((xs.min(), ys.min()), (xs.max() + 1, ys.min()),
                                                               (xs.min(), ys.max() + 1), (xs.max() + 1, ys.max() + 1))]
    x0, x1 = max(0, int(min(q[0] for q in pts)) - 1), min(cv.w, int(max(q[0] for q in pts)) + 2)
    y0, y1 = max(0, int(min(q[1] for q in pts)) - 1), min(cv.h, int(max(q[1] for q in pts)) + 2)
    co, si = math.cos(-rot[2]), math.sin(-rot[2])
    cid = cv.cur_id
    for Y in range(y0, y1):
        row, idr = cv.px[Y], cv.ids[Y]
        for X in range(x0, x1):
            dx, dy = X + .5 - rot[0], Y + .5 - rot[1]
            sx, sy = int(rot[0] + dx * co - dy * si), int(rot[1] + dx * si + dy * co)
            if not (0 <= sx < cv.w and 0 <= sy < cv.h):
                continue
            a = alpha[sy, sx]
            if a <= .02:
                continue
            c, p = col[sy, sx], row[X]
            p[0] += (min(255.0, c[0]) - p[0]) * a
            p[1] += (min(255.0, c[1]) - p[1]) * a
            p[2] += (min(255.0, c[2]) - p[2]) * a
            if cid is not None and a >= .5:
                idr[X] = cid


def canvas_for(cv, it):
    rot = getattr(it, "grip_rot", None)
    if not rot or not on("cx_hold"):
        return cv
    return RotCanvas(cv, rot[0], rot[1], rot[2])


# ---- verbs -> contacts (pre-pass on the parsed scene, before layout normalises relations)
PULL_RX = r"\b(pull|pulls|pulling|pulled|drag|drags|dragging|tow|tows|towing|haul|hauls|hauling)\b"
PUSH_RX = r"\b(push|pushes|pushing|pushed|wheel|wheels|wheeling)\b"
LEAD_RX = r"\b(lead|leads|leading|led)\b"
FEED_RX = r"\b(feed|feeds|feeding|fed|offering|offers)\b"
LAP_RX = r"\b(?:on|in|across)\s+(?:her|his|their|my|your|its|the)\s+lap\b"
TUG_RX = r"\btug[\s-]*of[\s-]*war\b"
DRINK_RX = r"\b(drink|drinks|drinking|sip|sips|sipping|eat|eats|eating|having (?:tea|coffee|breakfast|lunch|dinner))\b"
TABLES = {"dining table", "table", "desk", "kitchen table", "coffee table", "cafe table", "picnic table"}
GROUP_RX = r"\b(family|together|walking|strolling|holding hands|hand in hand)\b"
WHEELED = {"wagon", "cart", "wheelbarrow", "shopping cart", "golf cart", "sled", "sledge", "stroller", "pram", "trolley",
           "carriage", "cannon", "plow", "plough", "rickshaw", "barrow", "handcart", "baby carriage", "lawn mower",
           "lawnmower", "suitcase", "log", "boat", "rowboat", "canoe", "kayak"}
LEADABLE_MIN_H = .8   # a led animal is at least knee-high to the leader (horse, cow, donkey, goat, sheep, camel, llama)
FOODS = {"apple", "carrot", "bread", "hay", "seed", "seeds", "grain", "corn", "banana", "fish", "bone", "treat", "sugar",
         "cookie", "lettuce", "cabbage", "pear", "orange", "berries", "nut", "nuts", "peanut", "biscuit", "bottle"}


def _ent_word_pos(text, e):
    w = (e.get("word") or e["concept"]).lower()
    for cand in (w, w.split()[-1], e["concept"]):
        m = re.search(r"\b%ss?\b" % re.escape(cand), text)
        if m:
            return m.start()
    return None


def _new_entity(concept):
    return {"concept": concept, "word": concept, "count": 1, "color": None, "shade": 1.0, "size": 1.0, "pose": None,
            "facing": None, "color_explicit": False, "attrs": {}}


def _mark(e, **kw):
    a = e.get("attrs")
    if a is None:
        a = e["attrs"] = {}
    a.setdefault("cx", {}).update(kw)


def pre(scene, trace):
    if not any_on():
        return
    # tug of war (phys-009): one rope through four fists (first: it removes the rope entity, which shifts indices)
    text0 = " " + " ".join((scene.get("text") or "").lower().replace("-", " - ").split()) + " "
    if re.search(TUG_RX, text0) and on("cx_tug"):
        ents = scene["entities"]
        rope = next((i for i, e in enumerate(ents) if e["concept"] in ("rope", "string", "cord")), None)
        if rope is not None:
            from .actions import _remove
            _remove(scene, rope)
        ps = [i for i, e in enumerate(ents) if e["concept"] == "person"]
        n = sum(ents[i].get("count", 1) for i in ps)
        if n >= 2:
            for i in ps:
                _mark(ents[i], kind="tug")
                ents[i]["pose"] = None
            scene["cx_tug"] = {"people": ps}
            trace.append("contact: tug of war: %d figures on one rope" % n)
    ents = scene["entities"]
    text = " " + " ".join((scene.get("text") or "").lower().replace("-", " - ").split()) + " "
    pos = [_ent_word_pos(text, e) for e in ents]
    people = [i for i, e in enumerate(ents) if e["concept"] == "person"]
    animals = [i for i, e in enumerate(ents) if CONCEPTS.get(e["concept"], {}).get("animal") and e["concept"] != "person"]
    rels = scene["relations"]

    def drop(a, b):
        scene["relations"] = [(s, r, o) for s, r, o in scene["relations"] if {s, o} != {a, b}]

    def after(i, m):
        return pos[i] is not None and pos[i] > m.start()

    def before(i, m):
        return pos[i] is not None and pos[i] < m.start()

    # a fishing rod named in the prompt is in the angler's hands (phys-020), not stuck in the ground beside the rock
    if on("cx_hold") and re.search(r"\bfish(?:ing|es)?\b", text) and people:
        rod = next((i for i, e in enumerate(ents) if e["concept"] in ("rod", "fishing rod", "fishing pole")), None)
        if rod is not None:
            p = people[0]
            scene["relations"] = [(s_, r_, o_) for s_, r_, o_ in scene["relations"] if rod not in (s_, o_)]
            scene["relations"].append((p, "holding", rod))
            if (ents[p].get("attrs") or {}).get("prop") in ("rod", "fishing rod"):
                ents[p]["attrs"].pop("prop", None)
            trace.append("contact: the fishing rod is in the %s's hands" % ents[p]["concept"])
    # drinking / eating at a table (phys-024): seated at it, the cup at the lips
    m = re.search(DRINK_RX, text)
    if m and on("cx_drink"):
        p = next((i for i in people if before(i, m)), None)
        t_ = next((i for i, e in enumerate(ents) if e["concept"] in TABLES), None)
        if p is not None and t_ is not None:
            if not any({s_, o_} == {p, t_} for s_, r_, o_ in scene["relations"]):
                scene["relations"].append((p, "next_to", t_))
            _mark(ents[p], kind="drink", with_=t_)
            trace.append("contact: the %s sits at the %s to drink" % (ents[p]["concept"], ents[t_]["concept"]))
    # pull / push a wheeled or heavy thing (phys-003): never lifted to the chest
    for rx, kind in ((PULL_RX, "pull"), (PUSH_RX, "push")):
        m = re.search(rx, text)
        if not m or not (on("cx_pull")):
            continue
        p = next((i for i in people if before(i, m)), None)
        o = next((i for i in range(len(ents)) if after(i, m) and i not in people and (
            ents[i]["concept"] in WHEELED or (not CONCEPTS.get(ents[i]["concept"], {}).get("animal")
                                               and CONCEPTS.get(ents[i]["concept"], {}).get("height", 0) >= .5))), None)
        if p is None or o is None:
            continue
        drop(p, o)
        scene["relations"].append((p, "next_to", o))
        _mark(ents[p], kind=kind, with_=o)
        _mark(ents[o], role=kind + "ed", by=p)
        trace.append("contact: %s %ss the %s (stays on its ground, hand on the handle)" % (ents[p]["concept"], kind, ents[o]["concept"]))
    # leading an animal (phys-028)
    m = re.search(LEAD_RX, text)
    if m and on("cx_lead"):
        p = next((i for i in people if before(i, m)), None)
        a = next((i for i in animals if after(i, m) and CONCEPTS[ents[i]["concept"]]["height"] >= LEADABLE_MIN_H), None)
        if p is not None and a is not None:
            drop(p, a)
            scene["relations"].append((p, "next_to", a))
            _mark(ents[p], kind="lead", with_=a)
            trace.append("contact: %s leads the %s on a rope (taut, fist to halter)" % (ents[p]["concept"], ents[a]["concept"]))
    # feeding an animal (phys-029)
    m = re.search(FEED_RX, text)
    if m and on("cx_feed"):
        p = next((i for i in people if before(i, m)), None)
        a = next((i for i in animals if after(i, m)), None)
        food = next((i for i in range(len(ents)) if after(i, m) and i not in people and i not in animals and
                     (ents[i]["concept"] in FOODS or CONCEPTS.get(ents[i]["concept"], {}).get("setting") == "table")), None)
        if p is not None and a is not None:
            drop(p, a)
            scene["relations"].append((p, "next_to", a))
            if food is not None:
                drop(food, a)
                drop(food, p)
                scene["relations"].append((p, "holding", food))
            _mark(ents[p], kind="feed", with_=a, food=food)
            trace.append("contact: %s feeds the %s%s from the hand" % (ents[p]["concept"], ents[a]["concept"],
                                                                     (" " + ents[food]["concept"]) if food is not None else ""))
    # an animal on a lap (phys-030): the holder sits
    m = re.search(LAP_RX, text)
    if m and on("cx_lap"):
        a = max((i for i in animals if before(i, m)), key=lambda i: pos[i], default=None)
        p = next((i for i in people if i != a), None)
        if a is not None and p is not None and CONCEPTS[ents[a]["concept"]]["height"] < .7:
            drop(a, p)
            seat = None
            for s_, r_, o_ in scene["relations"]:
                if s_ == p and r_ == "on" and ents[o_]["concept"] in SEAT_CONCEPTS:
                    seat = o_
            if seat is None:
                from .layout import ROOMS
                indoor = scene.get("place") in ROOMS or re.search(r"\b(room|home|house|indoors|inside|kitchen|bedroom|sofa|couch|fireplace)\b", text)
                sc = "armchair" if indoor and "armchair" in CONCEPTS else "bench"
                ents.append(_new_entity(sc))
                seat = len(ents) - 1
                scene["relations"].append((p, "on", seat))
                pos.append(None)
            ents[p]["pose"] = "sitting"
            scene["relations"].append((a, "on", p))
            ents[a]["pose"] = "lying"
            _mark(ents[a], role="lap", by=p)
            _mark(ents[p], kind="lap", with_=a, seat=seat)
            trace.append("contact: the %s lies on the %s's lap; the %s sits on a %s" % (ents[a]["concept"], ents[p]["concept"],
                                                                                     ents[p]["concept"], ents[seat]["concept"]))


SEAT_CONCEPTS = {"chair", "armchair", "bench", "couch", "sofa", "rocking chair", "stool", "throne"}


def _cx(it):
    return (getattr(it, "attrs", None) or {}).get("cx") or {}


# ---- placement (layout, after the characters stage, before the facing defaults / director)
def _head_pt(a, f):
    """an animal's muzzle (halter ring) and head-top estimate from its box when its drawer has not reported anchors"""
    from .layout import HEAD_ANCHOR
    hxf, htf = HEAD_ANCHOR.get(a.concept, (.38, .9))
    anc = getattr(a, "anchors", None) or {}
    if "muzzle" in anc:
        return anc["muzzle"]
    return a.x + f * a.w * (hxf + .08), a.y - a.h * (htf - .16)


def post(insts, scene, W, H, y0, trace):
    if not any_on():
        return
    from .layout import record_seats
    by_ent = {}
    for it in insts:
        if hasattr(it, "x"):
            by_ent.setdefault(it.ent, []).append(it)
    moved = []
    for it in list(insts):
        c = _cx(it)
        k = c.get("kind")
        if not k or not hasattr(it, "x") or getattr(it, "k", 0) != 0:
            continue
        o = by_ent.get(c.get("with_"), [None])[0]
        if k in ("pull", "push") and o is not None:
            _pull(it, o, k, W, H, trace)
        elif k == "lead" and o is not None:
            _lead(it, o, W, H, trace)
        elif k == "feed" and o is not None:
            _feed(it, o, by_ent.get(c.get("food"), [None])[0], W, H, trace)
        elif k == "lap" and o is not None:
            _lap(it, o, W, H, trace)
            moved.append(o)
        elif k == "drink" and o is not None:
            _drink(it, o, insts, W, H, trace)
    tug = scene.get("cx_tug")
    if tug:
        _tug([o for i in tug["people"] for o in by_ent.get(i, [])], W, H, trace)
    if on("cx_group"):
        _group(scene, by_ent, W, H, trace)
    if moved:
        record_seats(moved)
    for it in insts:   # remember the targets relative to their owners: later framing moves (director, thumbs) carry them
        if not hasattr(it, "x") or not hasattr(it, "h"):
            continue
        if getattr(it, "reach", None) and (_cx(it).get("kind") or getattr(it, "cx_reach", False)):
            it._cx_reach0 = {k: _rel(v, it) for k, v in it.reach.items()}
            it._cx_f0 = it.facing
        L = getattr(it, "cx_line", None)
        if L:
            L["_rel"] = {"hand": _rel(L["hand"], it)}
            if "end" in L:
                L["_rel"]["end"] = _rel(L["end"], L["to"])
            if "pts" in L:
                L["_rel"]["pts"] = [_rel(q, it) for q in L["pts"]]


def _rel(pt, o):
    return ((pt[0] - o.x) / max(o.h, 1e-6), (pt[1] - o.y) / max(o.h, 1e-6), o.facing)


def _abs(r, o):
    mir = -1 if (r[2] in ("left", "right") and o.facing in ("left", "right") and r[2] != o.facing) else 1
    return (o.x + mir * r[0] * o.h, o.y + r[1] * o.h)


def finalize(insts, trace):
    """end of layout: hand targets and line ends follow their owners through the framing moves"""
    if not any_on():
        return
    n = 0
    for it in insts:
        r0 = getattr(it, "_cx_reach0", None)
        if r0:
            new = {k: _abs(v, it) for k, v in r0.items()}
            if any(abs(new[k][0] - it.reach.get(k, new[k])[0]) + abs(new[k][1] - it.reach.get(k, new[k])[1]) > 1 for k in new):
                n += 1
            it.reach = new
        L = getattr(it, "cx_line", None)
        if L and "_rel" in L:
            L["hand"] = _abs(L["_rel"]["hand"], it)
            if "end" in L["_rel"]:
                L["end"] = _abs(L["_rel"]["end"], L["to"])
            if "pts" in L["_rel"]:
                L["pts"] = [_abs(q, it) for q in L["_rel"]["pts"]]
    if n:
        trace.append("contact: %d hand target(s) carried with their figure through the framing" % n)
    if on("cx_seat"):
        for p in insts:
            b = getattr(p, "bound", None)
            if p.concept != "person" or p.rel != "on" or b is None or p.facing not in ("left", "right"):
                continue
            want = None
            if b.concept in ("chair", "rocking chair", "stool"):
                want = "left" if p.facing == "right" else "right"   # draw_chair skews its backrest toward `facing`
            elif b.concept in ("bench", "park bench", "armchair", "couch", "sofa", "throne"):
                want = p.facing
            if want and b.facing != want:
                b.facing = want
                trace.append("contact: the %s is turned to face the way its sitter faces (phys-015)" % b.concept)


def _clampx(objs, W):
    lo = min(o.x - o.w / 2 for o in objs)
    hi = max(o.x + o.w / 2 for o in objs)
    sh = 0
    if hi - lo < W * .96:
        if lo < W * .02:
            sh = W * .02 - lo
        elif hi > W * .98:
            sh = W * .98 - hi
    for o in objs:
        o.x += sh


def _pull(p, o, kind, W, H, trace):
    """phys-003 / 008: the wagon stays on the ground behind the puller (in front of a pusher), the near hand on the
    handle; the handle is drawn fist -> the wagon's front"""
    st = stature(p)
    o.bound = None if o.bound is p else o.bound
    o.y, o.d = p.y - .5, p.d * 1.002   # same ground line, a hair behind
    o.pose = None
    f = _side(p) if p.facing else (1 if p.x <= W / 2 else -1)
    p.facing = "right" if f > 0 else "left"
    o.facing = p.facing
    if kind == "pull":
        # the puller walks ahead; the wagon trails behind at a handle's length (0.35-0.5 stature)
        o.x = p.x - f * (st * .42 + o.w * .5)
        hand = (p.x - f * st * .2, p.y - st * .46)
        p.reach = {"front": hand}
        p.pose = p.pose if p.pose not in (None, "standing") else "walking"
    else:
        # the pusher leans in behind it, both palms on its near end at hip height (phys-008)
        o.x = p.x + f * (st * .24 + o.w * .5)
        hand = (o.x - f * o.w * .46, p.y - st * .5)
        p.reach = {"front": hand, "back": (hand[0] - f * st * .02, hand[1] + st * .02)}
    p.cx_line = {"kind": "handle" if kind == "pull" else None, "to": o, "hand": hand,
                 "end": (o.x + f * o.w * .5, o.y - o.h * .35)}
    _clampx([p, o], W)
    trace.append("contact: %s %ss the %s on the ground (handle %s)" % (p.concept, kind, o.concept, "behind" if kind == "pull" else "ahead"))


def _lead(p, a, W, H, trace):
    """phys-028: the leader walks at the animal's head, a little ahead, facing the same way; the rope runs taut from
    the near fist back to the halter ring under the jaw"""
    st = stature(p)
    f = _side(a) if a.facing else (1 if a.x <= W / 2 else -1)
    a.facing = p.facing = "right" if f > 0 else "left"
    p.d = min(p.d, a.d) * .995
    a.d = max(a.d, p.d * 1.005)
    p.y = max(p.y, a.y) + .5
    mz = _head_pt(a, f)
    p.x = mz[0] + f * st * .16
    hand = (p.x - f * st * .13, min(p.y - st * .45, mz[1] + st * .04))
    p.reach = {"front": hand}
    p.pose = p.pose if p.pose not in (None, "standing") else "walking"
    a.pose = a.pose if a.pose not in (None, "standing") else "walking"
    p.cx_line = {"kind": "lead", "to": a, "hand": hand, "end": mz}
    _clampx([p, a], W)
    trace.append("contact: %s walks at the %s's head, lead rope taut" % (p.concept, a.concept))


def _feed(p, a, food, W, H, trace):
    """phys-029 / 006: the feeder stands at the animal's head facing it; the reaching hand holds the food just under
    the muzzle; the animal turns to the hand with its head lowered (inst.head_drop for the animal drawer)"""
    st = stature(p)
    side = 1 if p.x <= a.x else -1            # the person stands on this side of the animal
    a.facing = "left" if side > 0 else "right"
    p.facing = "right" if side > 0 else "left"
    fa = -side
    a.d = max(a.d, p.d)
    p.d = a.d * .995
    p.y = a.y + .5
    mz = _head_pt(a, fa)
    hand = (mz[0] + side * max(st * .03, a.w * .04), min(max(mz[1] + a.h * .1, p.y - st * .62), p.y - st * .36))
    p.x = hand[0] - side * st * .34
    p.reach = {"front": hand}
    a.head_drop = 35          # phys-029: the animal lowers its head 20-60 deg to the food
    a.look_at = hand
    p.look_at = mz
    if food is not None:
        food.cx_feed_hand = True
    _clampx([p, a], W)
    trace.append("contact: %s holds the food under the %s's muzzle" % (p.concept, a.concept))


def _lap(p, a, W, H, trace):
    """phys-030: the animal lies along the thighs, its belly on them, facing the knees; the near hand on its back"""
    st = stature(p)
    f = _side(p)
    a.facing = p.facing
    real = CONCEPTS[a.concept]["height"]
    k = max(H * .07, st * min(.34, real / real_stature(p))) / max(a.h, 1e-6)
    a.h *= k
    a.w *= k
    # seated: the person drawer puts the hip at the seat line (inst.y) and the thighs forward along it
    a.x = p.x + f * st * .1
    a.y = p.y + a.h * .3        # lying animals are drawn sunk by .3 of their box (compose): the belly lands on the thighs
    a.d = p.d * .999
    p.reach = {"front": (a.x + f * a.w * .05, a.y - a.h * .62)}
    trace.append("contact: the %s lies on the %s's lap, a hand on its back" % (a.concept, p.concept))


def _tug(ps, W, H, trace):
    """phys-009: two figures face each other across the rope, both lean back; the rope is one straight line through
    the four fists at 0.45-0.55 stature"""
    if len(ps) < 2:
        return
    ps = sorted(ps, key=lambda o: o.x)[:2]
    a, b = ps
    hm = max(a.h, b.h)   # one rope, one ground line: the two pullers stand at one depth (same size class)
    for o in (a, b):
        o.w *= hm / o.h
        o.h = hm
    st = (stature(a) + stature(b)) / 2
    g = max(a.y, b.y)
    d = min(a.d, b.d)
    cx = min(max((a.x + b.x) / 2, W * .35), W * .65)
    sep = st * .95
    a.x, b.x = cx - sep / 2, cx + sep / 2
    a.y = b.y = g
    a.d, b.d = d, d * .998
    a.facing, b.facing = "right", "left"
    for o, sd in ((a, 1), (b, -1)):
        so = stature(o)
        ry = g - so * .5
        o.reach = {"front": (o.x + sd * so * .26, ry), "back": (o.x + sd * so * .12, ry + so * .01)}
        o.pose = None
        o.tug_lean = -sd * 18   # phys-009: lean back 15-35 deg from the rope's centre (for drawers that tilt the trunk)
        o.stagger = True        # staged here: one ground line, the director does not zig-zag the pair in depth
    ry = g - st * .5
    a.cx_line = {"kind": "tug", "pts": ((a.x - st * .2, ry + st * .02), (b.x + st * .2, ry + st * .02)),
                 "hand": (a.x + stature(a) * .26, ry)}
    trace.append("contact: tug of war, rope at %.0f px through the fists" % ry)


def _drink(p, T, insts, W, H, trace):
    """phys-024: the drinker sits on a stool at the table's end, turned to it; the cup in the near hand at the lips"""
    st = stature(p)
    side = -1 if p.x <= T.x else 1             # which end of the table the drinker sits at
    p.pose = "sitting"
    p.stool = True
    p.facing = "right" if side < 0 else "left"
    f = -side
    p.x = T.x + side * (T.w * .5 + st * .1)
    p.y = T.y + .5
    p.d = T.d * .995
    # seated on a stool the hip is at .27 stature, the mouth about .69 stature above the floor (people.py proportions)
    mouth = (p.x + f * st * .05, p.y - st * .68)
    cup = next((o for o in insts if getattr(o, "held_by", None) == p.ent and hasattr(o, "x")), None)
    if cup is not None:
        p.reach = {"front": (mouth[0] + f * st * .03, mouth[1] + st * .03)}
        trace.append("contact: %s raises the %s to the lips at the %s" % (p.concept, cup.concept, T.concept))
    else:
        p.reach = {"front": (T.x + side * T.w * .32, T.y - T.h * .98)}
        trace.append("contact: %s sits at the %s, hands on the top" % (p.concept, T.concept))
    _clampx([p, T], W)


def _group(scene, by_ent, W, H, trace):
    """comp-007 / 090 / 014: copies of a person doing one thing together (a family walking, friends together) are one
    shape: one ground line and depth, side by side overlapping, adjacent hands joined when they walk together, and
    framed as one unit (the director treats the group as one connected thing: no front / back zig-zag of a child)"""
    text = " " + (scene.get("text") or "").lower() + " "
    if not re.search(GROUP_RX, text):
        return
    for k, grp in by_ent.items():
        grp = [o for o in grp if hasattr(o, "x") and o.concept == "person" and getattr(o, "bound", None) is None]
        if len(grp) < 2 or len(grp) > 6 or any((getattr(o, "attrs", None) or {}).get("inter") or _cx(o).get("kind") for o in grp):
            continue
        grp.sort(key=lambda o: o.x)
        ga = max(o.y for o in grp)
        d = min(o.d for o in grp)
        for o in grp:
            o.y, o.d = ga, d
        walk = bool(re.search(r"\b(walk|walking|walks|stroll|strolling|hand in hand|holding hands)\b", text))
        fam = "family" in text
        if walk or fam:
            fc = grp[0].facing or ("right" if grp[0].x < W / 2 else "left")
            for o in grp:
                o.facing = fc
            f = 1 if fc == "right" else -1
            # neighbours close enough to join hands: centre gap 0.3-0.4 of the taller one's stature
            for a, b in zip(grp, grp[1:]):
                gap = max(stature(a), stature(b)) * .34
                if b.x - a.x > gap:
                    b.x = a.x + gap
            cx = (grp[0].x + grp[-1].x) / 2
            sh = min(max(cx, W * .3), W * .7) - cx
            for o in grp:
                o.x += sh
            for a, b in zip(grp, grp[1:]):
                hy = ga - min(stature(a), stature(b)) * .44
                mx = (a.x + b.x) / 2
                ka = "front" if f > 0 else "back"     # a's hand toward b (b is to the right of a)
                kb = "back" if f > 0 else "front"
                a.reach = dict(getattr(a, "reach", None) or {}, **{ka: (mx, hy)})
                b.reach = dict(getattr(b, "reach", None) or {}, **{kb: (mx, hy)})
            trace.append("contact: %d %s walk together hand in hand, one depth" % (len(grp), grp[0].concept))
        for o in grp[1:]:
            o.stagger = True   # staged here: the director leaves the group as one shape (no front / back zig-zag)
        grp[0].stagger = True
        trace.append("contact: %d %s framed as one group (comp-007)" % (len(grp), grp[0].concept))


# ---- size ratios (persp-033)
def keep_ratio(it, ref):
    """cx_ratio: a person and an animal (or two different animals) keep their true height ratio"""
    if not on("cx_ratio"):
        return False
    pa = it.concept == "person" or it.info.get("animal")
    pr = ref.concept == "person" or ref.info.get("animal")
    if not (pa and pr) or (getattr(it, "attrs", None) or {}).get("char") or (getattr(ref, "attrs", None) or {}).get("char"):
        return False
    return True


# ---- drawing (compose, after every object is drawn)
ROPE = (196, 160, 104)
ROPE_DARK = (108, 82, 50)


def _line(cv, pts, w, col, dark):
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        cv.capsule(x0, y0, x1, y1, w + .45, dark)
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        cv.capsule(x0, y0, x1, y1, w * .6, col)


def _sagged(a, b, sag, n=12):
    return [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t + sag * 4 * t * (1 - t)) for t in [i / n for i in range(n + 1)]]


def draw_lines(cv, ctx, insts, trace):
    if not any_on():
        return
    for it in insts:
        it._cx_res = (cv.w, cv.h)
    for p in insts:
        L = getattr(p, "cx_line", None)
        if not L or not hasattr(p, "x"):
            continue
        st = stature(p)
        hand = getattr(p, "hand", None) or L.get("hand")
        cv.cur_id = getattr(p, "_oid", None)
        if L["kind"] == "lead":
            end = L["end"]
            span = math.hypot(end[0] - hand[0], end[1] - hand[1])
            _line(cv, _sagged(hand, end, span * .02), max(.6, st * .007), ROPE, ROPE_DARK)
            _err(trace, "lead rope fist", hand, L["hand"], p, L["to"].concept, "rope")
        elif L["kind"] == "handle":
            end = L["end"]
            _line(cv, [hand, end], max(.6, st * .008), (70, 60, 56), (30, 26, 24))
            cv.capsule(hand[0] - st * .015, hand[1], hand[0] + st * .015, hand[1], max(.6, st * .01), (40, 34, 30))
            _err(trace, "handle fist", hand, L["hand"], p, L["to"].concept, "hand")
        elif L["kind"] == "tug":
            a, b = L["pts"]
            _line(cv, [a, b], max(.7, st * .009), ROPE, ROPE_DARK)
            _err(trace, "tug rope fist", hand, L["hand"], p, "rope", "hand")
        cv.cur_id = None
    if on("cx_paint"):
        for p in insts:
            if p.concept != "person" or not hasattr(p, "x") or (getattr(p, "attrs", None) or {}).get("action") != "work_at":
                continue
            ez = min((o for o in insts if o.concept == "easel" and hasattr(o, "x")), key=lambda o: abs(o.x - p.x), default=None)
            hand = getattr(p, "hand", None)
            if ez is None or not hand:
                continue
            st = stature(p)
            # the canvas face: the upper middle of the easel; the brush points from the fist to it, 0.1-0.14 stature long
            cxy = (ez.x, ez.y - ez.h * .68)
            dx, dy = cxy[0] - hand[0], cxy[1] - hand[1]
            dl = math.hypot(dx, dy) or 1.0
            ln = min(st * .13, dl)
            ux, uy = dx / dl, dy / dl
            tail = (hand[0] - ux * st * .03, hand[1] - uy * st * .03)
            tip = (hand[0] + ux * ln, hand[1] + uy * ln)
            cv.cur_id = getattr(p, "_oid", None)
            w = max(.45, st * .006)
            cv.capsule(tail[0], tail[1], tip[0], tip[1], w + .3, (60, 36, 22))
            cv.capsule(tail[0], tail[1], tip[0] - ux * ln * .2, tip[1] - uy * ln * .2, w, (178, 120, 62))
            cv.capsule(tip[0] - ux * ln * .22, tip[1] - uy * ln * .22, tip[0] - ux * ln * .12, tip[1] - uy * ln * .12, w * 1.1, (190, 190, 196))
            cv.capsule(tip[0] - ux * ln * .1, tip[1] - uy * ln * .1, tip[0], tip[1], w * 1.2, (200, 60, 50))
            cv.cur_id = None
            _err(trace, "brush tip on the canvas", tip, (tip[0] + ux * max(0.0, dl - ln), tip[1] + uy * max(0.0, dl - ln)), p, "easel", "brush")
            trace.append("contact: a brush from the %s's fist to the easel's canvas" % p.concept)
    for r in insts:
        if getattr(r, "grip", None) is not None and r.concept in ("rod", "fishing rod", "fishing pole") and hasattr(r, "x"):
            # the fishing line falls from the rod tip to the water / ground ahead, a slight curve
            tip = tip_of(r)
            hb = r.bound
            ground = (getattr(hb, "y", r.y) if hb is not None else r.y) + r.h * .05
            end = (tip[0] + (tip[0] - r.grip[0]) * .25, max(tip[1] + r.h * .5, ground))
            cv.cur_id = getattr(r, "_oid", None)
            _line(cv, _sagged(tip, end, -r.h * .04), max(.45, r.h * .004), (240, 240, 232), (120, 120, 126))
            cv.cur_id = None
        if getattr(r, "grip", None) is not None:
            hb = r.bound
            h_ = getattr(hb, "hand", None)
            if h_:
                _err(trace, "%s grip" % r.concept, h_, r.grip, hb, r.concept, "hand")


def _err(trace, what, a, b, inst=None, target=None, part="hand"):
    e = math.hypot(a[0] - b[0], a[1] - b[1])
    trace.append("contact: %s err=%.1fpx" % (what, e))
    if inst is not None:   # for critic13's claim adapter: what touches what, where, and how far off the target it landed
        inst.__dict__.setdefault("contact_claim", []).append({"part": part, "target": target, "xy": (round(a[0], 1), round(a[1], 1)),
                                                             "err_px": round(e, 1), "res": list(getattr(inst, "_cx_res", (0, 0)))})
