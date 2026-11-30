"""Director (wave 13): composition and depth, the way a cinematographer / illustrator stages a picture.

Called at the very end of layout() (pixel + smooth renderers). The layout decides WHAT stands where relative to what;
the director decides how the picture is framed, with rules only:

1. shot: wide establishing / medium / close / low / high, from what the prompt is about (a landscape-scale subject or a
   place-led prompt -> wide: the subject steps back into its setting and leaves foreground; a creature -> medium with
   lead room). Camera / framing words and mood votes (scene["camera"], scene["framing"]) always win.
2. staging: 2-4 unrelated things standing on one line (cow | sheep | pig) are staggered in depth - the subject in front,
   the others a step back, slightly overlapping - instead of a lineup on one ground line.
3. placement: the subject's centre of interest (a creature's head) goes on a third, facing into the open side (lead
   room); the horizon is kept off the subject's head and eye line.
4. art-director search: a handful of candidate framings (side x depth push x stagger) are scored by hand-written rules
   on the laid-out boxes (thirds, lead room, headroom, nothing cropped, no tangents with the frame or between things,
   overlap that reveals depth without hiding, mass balance) and the best one is kept. Pure arithmetic, no renders.

Every move is a whole-group transform (translate / scale about the horizon), so relations, riders, held and worn things
stay attached. Knobs (PYDRAW_EXP): director=0 (all off), shot=0, stagger=0, thirds=0, horizon=0.
"""
import math
import os

from .registry import CONCEPTS


def _ev():
    return dict(kv.split("=") for kv in os.environ.get("PYDRAW_EXP", "").split(",") if "=" in kv)


def on(name=None):
    ev = _ev()
    if ev.get("director", "1") == "0":
        return False
    return name is None or ev.get(name, "1") != "0"


OUTDOOR_OPEN = {"field", "park", "farm", "mountains", "forest", "snow", "desert", "savanna", "beach", "water", "street",
                "jungle", "swamp", "arctic", "volcanic", "moon"}
NO_HORIZON_MOVE = {"water", "beach", "sky", "space", "underwater"}
VEHICLES = {"car", "bus", "truck", "train", "bicycle", "motorcycle", "boat", "sailboat", "tractor", "van", "taxi",
            "pickup truck", "airplane", "ship", "canoe", "rowboat", "scooter", "jeep"}


# ---------------------------------------------------------------------------------------------------------------
# geometry helpers
def _box(it):
    return (it.x - it.w / 2, it.y - it.h, it.x + it.w / 2, it.y)


def _root(it):
    seen = set()
    b = it
    while (getattr(b, "bound", None) or getattr(b, "_carrier", None)) is not None and id(b) not in seen:
        seen.add(id(b))
        b = getattr(b, "bound", None) or b._carrier   # wave 16: a shoulder rider frames with its carrier
    return b


def _groups(insts):
    """connected groups: every thing with what it is bound to (riders, held, worn, next-to, under)"""
    g = {}
    for it in insts:
        if hasattr(it, "x") and hasattr(it, "h"):
            g.setdefault(id(_root(it)), []).append(it)
    return list(g.values())


_PTS = ("cord", "limb", "hollow")


def _snap(insts):
    keep = []
    for it in insts:
        d = {k: getattr(it, k) for k in ("x", "y", "h", "w", "d", "haze", "ground_y", "clip_below", "wall_y") + _PTS
             if hasattr(it, k)}
        keep.append((it, d))
    return keep


def _restore(snap):
    for it, d in snap:
        for k, v in d.items():
            setattr(it, k, v)


def _xf(it, s, ax, ay, dx=0.0, dy=0.0):
    """scale by s about (ax, ay), then translate (dx, dy); keeps absolute side-geometry (cords, limbs, hollows) in step"""
    fx = lambda x: ax + (x - ax) * s + dx
    fy = lambda y: ay + (y - ay) * s + dy
    it.x, it.y = fx(it.x), fy(it.y)
    it.h *= s
    it.w *= s
    if getattr(it, "d", None):
        it.d = it.d / max(s, 1e-6)
    for k in ("ground_y", "clip_below", "wall_y"):
        v = getattr(it, k, None)
        if isinstance(v, (int, float)):
            setattr(it, k, fy(v))
    c = getattr(it, "cord", None)
    if c:
        it.cord = (fx(c[0]), fy(c[1]), fx(c[2]), fy(c[3]))
    lb = getattr(it, "limb", None)
    if lb:
        it.limb = (fx(lb[0]), fy(lb[1]), fx(lb[2]), fy(lb[3]), lb[4] * s)
    ho = getattr(it, "hollow", None)
    if ho:
        it.hollow = (fx(ho[0]), fy(ho[1]), ho[2] * s, ho[3] * s)


# ---------------------------------------------------------------------------------------------------------------
# 1. shot choice
def choose_shot(scene, insts, trace):
    """-> (shot, why). wide / medium / close / still / none(keep)"""
    place = scene.get("place")
    if scene.get("framing") == "close":
        return "close", "close-up framing asked"
    if scene.get("camera") in ("high", "low"):
        return scene["camera"], "camera %s asked (prompt or mood)" % scene["camera"]
    if scene.get("distance") == "far":
        return "far", "in the distance"
    if place in ("table", "studio", "sky", "space"):
        return "still", "%s: centred still life / sky" % place
    main = [it for it in insts if not it.implicit and hasattr(it, "x")]
    if not main:
        return "none", "nothing placed"
    subj = main[0]
    hm = float(subj.info.get("height", 1) or 1)
    n_ent = len({it.ent for it in main if getattr(it, "worn_by", None) is None and getattr(it, "held_by", None) is None})
    if place in OUTDOOR_OPEN and not subj.info.get("animal") and subj.concept != "person" and hm >= 4.0 \
            and subj.pose != "flying":
        return "wide", "landscape-scale subject (%s, %.0f m) -> establishing shot" % (subj.concept, hm)
    if place in OUTDOOR_OPEN and subj.concept in VEHICLES and place in ("water", "beach") and n_ent == 1:
        return "wide", "a boat at sea -> establishing shot"
    return "medium", "creature / thing in its setting -> medium shot"


# ---------------------------------------------------------------------------------------------------------------
# 4. scoring (lower is better)
def _interest(it):
    """centre of interest: a creature's head (front-top of a side view, top of a frontal one), else the box centre"""
    alive = it.info.get("animal") or it.concept == "person"
    if not alive:
        return it.x, it.y - it.h * .55
    side = 1 if it.facing == "right" else -1
    asp = float(it.info.get("aspect", 1) or 1)
    if asp > 1.05 and it.concept != "person":
        return it.x + side * min(it.w * .3, it.w * .12 + 8), it.y - it.h * .78   # (a big side view: the body leads, not the snout)
    return it.x, it.y - it.h * .85


def score(insts, subj, W, H, y0, shot, trace=None, want_thirds=True):
    pen = {}
    placed = [it for it in insts if hasattr(it, "x") and hasattr(it, "h")]
    # crop: nothing leaves the frame (sides / top); ground things may run off the bottom a little only in close-ups
    for it in placed:
        x0, y_0, x1, y1 = _box(it)
        out = max(0, -x0) + max(0, x1 - W) + max(0, -y_0) * 2
        if out > 1:
            k = 3.0 if it is subj or it.ent == subj.ent else 1.0
            pen["crop"] = pen.get("crop", 0) + k * out / W
    # headroom: the subject's top neither touches the frame nor sinks below the middle
    top = subj.y - subj.h
    if top < H * .04:
        pen["headroom"] = (H * .04 - top) / H * 4
    # thirds: the subject's centre of interest near a vertical third (x); lead room in the facing direction
    ix, iy = _interest(subj)
    if want_thirds:
        dx = min(abs(ix - W / 3), abs(ix - 2 * W / 3)) / W
        pen["thirds"] = dx * 2.0
        if subj.facing in ("left", "right") and (subj.info.get("animal") or subj.concept in ("person",) or subj.concept in VEHICLES):
            front = (W - (subj.x + subj.w / 2)) if subj.facing == "right" else (subj.x - subj.w / 2)
            back = (subj.x - subj.w / 2) if subj.facing == "right" else (W - (subj.x + subj.w / 2))
            if front < back:
                pen["leadroom"] = (back - front) / W * 3.0
    else:
        pen["centre"] = abs(subj.x - W / 2) / W * 2.0
    # tangents: an edge kissing the frame edge, two things' edges kissing, the horizon through the subject's head
    tang = 0.0
    for it in placed:
        x0, _, x1, _ = _box(it)
        for e in (x0, W - x1):
            if 0 < e < W * .025:
                tang += .15
    grounded = [it for it in placed if it.pose != "flying" and it.rel != "on" and getattr(it, "held_by", None) is None
                and getattr(it, "worn_by", None) is None]
    for i, a in enumerate(grounded):
        for b in grounded[i + 1:]:
            if _root(a) is _root(b):
                continue
            for ea in (a.x - a.w / 2, a.x + a.w / 2):
                for eb in (b.x - b.w / 2, b.x + b.w / 2):
                    if abs(ea - eb) < W * .012:
                        tang += .2
    hy0, hy1 = subj.y - subj.h, subj.y - subj.h * .72
    if hy0 - H * .01 < y0 < hy1 and subj.pose != "flying":
        tang += .35
    if tang:
        pen["tangent"] = tang
    # overlap: a thing hidden more than ~30% by another (unrelated) is lost; a little overlap shows depth
    ov = 0.0
    for i, a in enumerate(grounded):
        for b in grounded[i + 1:]:
            if _root(a) is _root(b):
                continue
            ax0, ay0, ax1, ay1 = _box(a)
            bx0, by0, bx1, by1 = _box(b)
            iw, ih = min(ax1, bx1) - max(ax0, bx0), min(ay1, by1) - max(ay0, by0)
            if iw <= 0 or ih <= 0:
                continue
            back_ = a if a.d > b.d else b
            frac = iw * ih / max(1.0, back_.w * back_.h)
            lim = .12 if a.ent == b.ent else .3
            if frac > lim:
                ov += (frac - lim) * 3
    if ov:
        pen["overlap"] = ov
    # balance: area-weighted centre of mass not pinned to one edge (an off-centre subject is fine, a lopsided frame not)
    m = sum(it.w * it.h for it in grounded) or 1.0
    cx = sum(it.x * it.w * it.h for it in grounded) / m
    if abs(cx - W / 2) > W * .22:
        pen["balance"] = (abs(cx - W / 2) - W * .22) / W * 2
    # readability: the subject must read at thumbnail size
    if subj.h < H * .2 and subj.w < W * .25:
        pen["small"] = (H * .2 - subj.h) / H * 3
    total = sum(pen.values())
    return total, pen


# ---------------------------------------------------------------------------------------------------------------
# 2. staging in depth
def _lineup(groups, subj, W, H, y0):
    """ground groups that stand on (about) one line: candidates for a depth stagger"""
    gs = []
    for g in groups:
        r = _root(g[0])
        if r.pose == "flying" or getattr(r, "wall_hung", False) or getattr(r, "riding", False) or r.implicit:
            continue
        if getattr(r, "attach_kind", None) or getattr(r, "perch", False) or getattr(r, "stagger", False):
            return None   # staged by another rule (attach / perch / two-row split): leave it
        gs.append((r, g))
    same = len({r.ent for r, g in gs}) == 1
    if any(r.info.get("row") == "back" or float(r.info.get("height", 1) or 1) > 2.6 for r, g in gs) and not same:
        return None   # scenery (a tree, a house) beside other things is placed by the layout; copies of it may stagger
    if not (2 <= len(gs) <= (6 if same else 4)):
        return None
    ys = [r.y for r, _ in gs]
    if max(ys) - min(ys) > H * .12:
        return None
    if any(r.rel in ("left_of", "right_of", "behind", "in_front_of") for r, _ in gs):
        return None
    return gs


def stagger(gs, subj, W, H, y0, pattern, trace=None):
    """pattern: depth factor per group in x order (1.0 = stays, <1 = steps back). Back groups shrink toward the horizon
    and slide in toward their neighbour so they overlap the front one a little (depth by overlap)."""
    gs = sorted(gs, key=lambda t: t[0].x)
    for (r, g), s in zip(gs, pattern):
        if s != 1.0:
            for it in g:
                _xf(it, s, r.x, y0)
    # repack x: keep the subject's group where it is, pull the others in toward it
    si = next((i for i, (r, g) in enumerate(gs) if any(it is subj or it.ent == subj.ent for it in g)), 0)

    def span(g):
        return min(it.x - it.w / 2 for it in g), max(it.x + it.w / 2 for it in g)
    for direction in (1, -1):
        i = si
        while 0 <= i + direction < len(gs):
            a, b = gs[i][1], gs[i + direction][1]
            ra, rb = gs[i][0], gs[i + direction][0]
            same = ra.ent == rb.ent
            ov = (-.02 * W) if same else .16 * min(ra.w, rb.w)   # copies keep a gap (counting), others overlap a little
            if direction > 0:
                want = span(a)[1] - ov - span(b)[0]
            else:
                want = span(a)[0] + ov - span(b)[1]
            for it in b:
                it.x += want
            i += direction


# ---------------------------------------------------------------------------------------------------------------
TABLES = ("dining table", "table", "desk", "coffee table", "kitchen table")


def pre(scene, trace):
    """(knob tabletop) still life ON a table = a tabletop close-up: "a bowl of fruit on a wooden table", "a teapot and two
    cups on a table" - the camera goes to table height and the table top fills the bottom of the frame (the place
    "table"), instead of a whole small table standing in a room with the things as specks on it (the same rule as
    3D's "things on a table" close-up). Only when the table has no colour of its own, nothing alive is in the picture,
    every other thing is a tabletop thing that stands ON the table, and no room is named."""
    ev = _ev()
    if not on() or ev.get("tabletop", "0") == "0":
        return   # (off by default - critic5 16:14: the close-up showed an EMPTY bowl on a floor-coloured band; needs the
                 # table's front lip + objects overlapping first. PYDRAW_EXP tabletop=1 to try)
    try:
        ents = scene["entities"]
        tab = [i for i, e in enumerate(ents) if e["concept"] in TABLES]
        if len(tab) != 1 or len(ents) < 2 or scene.get("place") not in (None, "table") or scene.get("style"):
            return
        t = tab[0]
        e_t = ents[t]
        if e_t.get("count", 1) != 1 or e_t.get("color") or e_t.get("worn_on") is not None:
            return
        others = [i for i in range(len(ents)) if i != t]
        if not all(CONCEPTS[ents[i]["concept"]]["setting"] == "table" and not CONCEPTS[ents[i]["concept"]].get("animal")
                   for i in others):
            return
        on_t = {s_ for s_, rel, o in scene["relations"] if o == t and rel == "on"}
        if not on_t or any(i not in on_t and not any(s_ == i for s_, rel, o in scene["relations"]) for i in others):
            return
        # drop the table: its top is the ground of the close-up; renumber relations
        keep = [i for i in range(len(ents)) if i != t]
        remap = {old: new for new, old in enumerate(keep)}
        scene["entities"] = [ents[i] for i in keep]
        scene["relations"] = [(remap[s_], rel, remap[o]) for s_, rel, o in scene["relations"] if s_ in remap and o in remap]
        scene["place"] = "table"
        scene["_table_material"] = e_t.get("material")
        trace.append("director: things on a table -> tabletop close-up (the table top is the ground)")
    except Exception as ex:   # a framing rule must never take the picture down
        trace.append("director: tabletop skipped (%s)" % str(ex)[:60])


def _treey(it):
    return it.info.get("row") == "back" and any(w in it.concept for w in ("tree", "pine", "palm", "oak", "willow", "birch", "maple", "bush", "cactus"))


CHILD_WORDS = {"child", "kid", "boy", "girl", "children", "kids", "boys", "girls", "toddler", "schoolgirl", "schoolboy"}


def _frame_under(subj, tree, g, H, trace):
    """a creature under / by a tree (a girl reading under an oak): the camera frames the creature at ~half the frame
    height; the crown may leave the top of the frame but ~2/3 of it stays (a bare trunk is not a tree)"""
    vis = subj.h * (.64 if subj.concept == "person" and getattr(subj, "word", "") in CHILD_WORDS else 1.0)
    if vis >= H * .42 or not on("herounder"):
        return
    gy1 = max(it.y for it in g)
    k = min(H * .5 / vis, 2.0)
    crown_top = tree.y - tree.h
    if gy1 - crown_top > 1:
        k = min(k, gy1 / max(1.0, (gy1 - crown_top) - .3 * tree.h))
    if k > 1.05:
        for it in g:
            _xf(it, k, subj.x, gy1)
        trace.append("director: framed on the %s under / by the %s (x%.2f)" % (subj.concept, tree.concept, k))


def _hero(scene, placed, subj, W, H, y0, m, trace):
    """(knob hero) a lone subject IS the picture: the camera moves in. A lone standing person gets an American shot
    (head near the top, the frame cut at the shins: a full figure at 60% of the height is a narrow 40 px stick);
    a lone animal / thing (with whatever it holds, wears or sits on) fills ~70% of the height, at most 80% of the width.
    Never for a lonely / tiny / far mood, a wide shot, or when the setting is the point."""
    if m.get("scale", 0) < -.15 or m.get("space", 0) > .45 or scene.get("distance") == "far":
        return
    roots = {}
    for it in placed:
        r = _root(it)
        if r.pose == "flying" and r is not subj and getattr(r, "bound", None) is None and r.ent != subj.ent:
            continue   # sky things (sun, birds, a kite's string ends in the hand anyway) do not count
        roots.setdefault(id(r), (r, []))[1].append(it)
    alive0 = subj.info.get("animal") or subj.concept == "person"
    if len(roots) == 2 and alive0:
        (ra, ga), (rb, gb) = list(roots.values())
        if any(it is subj for it in gb):
            (ra, ga), (rb, gb) = (rb, gb), (ra, ga)
        if any(it is subj for it in ga) and _treey(rb) and len(gb) == 1 and abs(rb.x - subj.x) < rb.w / 2 + subj.w + H * .15:
            _frame_under(subj, rb, ga + gb, H, trace)   # (the parse lost "under": the tree is its own root)
            return
    if 2 <= len(roots) <= 3 and on("hero2"):
        # rule: a small cast (two children with a ball, a sheep and a goat) - the camera moves in on the group too:
        # the tallest member ~58% of the frame, the whole group within 86% of the width
        cast = list(roots.values())
        if not all(r.info.get("animal") or r.concept == "person" or any(o.info.get("animal") or o.concept == "person" for o in g)
                   or r.info.get("height", 1) < 1.2 for r, g in cast):
            return
        if any(r.pose == "flying" or getattr(r, "wall_hung", False) or r.implicit for r, g in cast):
            return
        if any(it.concept.startswith("sim ") for r, g in cast for it in g):
            return   # (critic5: a composite stand-in - "smoking a pipe" -> a grey box + smoke - must not become the hero)
        allg = [it for r, g in cast for it in g]
        if any(getattr(it, "attach_kind", None) or getattr(it, "perch", False) for it in allg):
            return
        gx0, gx1 = min(it.x - it.w / 2 for it in allg), max(it.x + it.w / 2 for it in allg)
        hmax = max(it.h for it in allg if it.info.get("animal") or it.concept == "person") if any(
            it.info.get("animal") or it.concept == "person" for it in allg) else max(it.h for it in allg)
        packed = sum(max(it.x + it.w / 2 for it in g) - min(it.x - it.w / 2 for it in g) for r, g in cast) * (.88 if len(cast) > 2 else 1.0) \
            + W * .05 * (len(cast) - 1)
        k = min(H * .58 / hmax, W * .9 / max(1.0, packed), 2.0)
        if k <= 1.05:
            return
        cx = (gx0 + gx1) / 2
        gy1 = max(it.y for it in allg)
        for it in allg:
            _xf(it, k, cx, gy1, dx=W / 2 - cx)
        # the groups keep their order but close up so the cast fits the frame (gaps shrink, sizes don't)
        cast.sort(key=lambda t: t[0].x)
        spans = [(min(it.x - it.w / 2 for it in g), max(it.x + it.w / 2 for it in g)) for r, g in cast]
        tot = sum(b - a for a, b in spans)
        gap = max(W * .02, min(W * .08, (W * .94 - tot) / max(1, len(cast) - 1)))
        x = W / 2 - (tot + gap * (len(cast) - 1)) / 2
        for (r, g), (a, b) in zip(cast, spans):
            for it in g:
                _xf(it, 1.0, 0, 0, dx=x - a)
            x += (b - a) + gap
        top = min(it.y - it.h for it in allg)
        if top < H * .06:
            for it in allg:
                it.y += H * .06 - top
        trace.append("director: small cast of %d -> camera moves in (x%.2f)" % (len(cast), k))
        scene["_hero"] = True
        return
    if len(roots) != 1:
        return
    r, g = list(roots.values())[0]
    if r.pose == "flying" or getattr(r, "wall_hung", False):
        return
    if any(getattr(it, "attach_kind", None) or getattr(it, "perch", False) for it in g):
        return
    if any(it.concept.startswith("sim ") and it is not r for it in g):
        return   # (a composite stand-in held / worn by the subject - a pipe drawn as a box of smoke - is not blown up)
    gx0, gy0 = min(it.x - it.w / 2 for it in g), min(it.y - it.h for it in g)
    gx1, gy1 = max(it.x + it.w / 2 for it in g), max(it.y for it in g)
    gw, gh = gx1 - gx0, gy1 - gy0
    # (wave 14 stage3d) the 3D renderer's models overhang their 2D boxes (a held kite flies above its box, turned
    # models are deeper): it asks for a little extra headroom
    pad = float((scene.get("_director") or {}).get("pad", 0.0)) if isinstance(scene.get("_director"), dict) else 0.0
    standing_person = r is subj and subj.concept == "person" and subj.pose in (None, "standing", "walking") \
        and not (subj.attrs or {}).get("chibi") and all(it is subj or getattr(it, "held_by", None) is not None
                                                        or getattr(it, "worn_by", None) is not None
                                                        or getattr(it, "_carrier", None) is subj for it in g)
    full = False
    alive = subj.info.get("animal") or subj.concept == "person"
    if alive and r is not subj and r.info.get("row") == "back" and r.concept not in VEHICLES:
        if _treey(r):
            _frame_under(subj, r, g, H, trace)
        return   # (a princess by a castle: the castle must not be blown up as if it were the subject)
    if standing_person:
        # rule: not one template - most seeds cut at the shins, some show the full figure big (feet on the ground)
        import zlib
        seed = scene["_director"].get("seed", 0) if isinstance(scene.get("_director"), dict) else 0
        full = (zlib.crc32(scene.get("text", "").encode()) + seed) % 3 == 2
        k = H * ((.84 if full else 1.0) - pad) / gh
        top_at = H * ((.07 if full else .08) + pad)
    else:
        side_view = (subj.info.get("animal") or subj.concept in VEHICLES) and float(subj.info.get("aspect", 1) or 1) > 1.05
        k = min(H * (.68 - pad) / gh, W * (.66 if side_view else .8) / gw)   # (a side view needs lead room in front of it)
        top_at = None
    if k <= 1.05:
        return
    k = min(k, 2.4)
    cx = (gx0 + gx1) / 2
    for it in g:
        _xf(it, k, cx, gy1)
    if top_at is not None:
        dy = top_at - (gy1 - gh * k)
        for it in g:
            it.y += dy
            if isinstance(getattr(it, "ground_y", None), (int, float)):
                it.ground_y += dy
        trace.append("director: lone person -> %s (x%.2f)" % ("full figure, big" if full else "American shot, cut at the shins", k))
        scene["_hero"] = True
    else:
        gy = max(it.y for it in g)
        if gy > H * .92:
            for it in g:
                it.y -= gy - H * .92
        trace.append("director: lone subject -> camera moves in (x%.2f)" % k)
        scene["_hero"] = True


def _flank(placed, subj, W, H, y0, trace):
    """(knob flank) two creatures flanking one thing (kids either side of a sandcastle / snowman / table) stand like a
    mirror image; the one on the far side steps back (x.84, toward the thing) so the group has a front and a back"""
    for head in placed:
        fl = [it for it in placed if it.bound is head and it.rel == "next_to" and (it.info.get("animal") or it.concept == "person")
              and it.pose != "flying"]
        if len(fl) != 2 or abs(fl[0].y - fl[1].y) > H * .03:
            continue
        a, b = sorted(fl, key=lambda it: it.x)
        if not (a.x < head.x < b.x):
            continue
        back = b if (a is subj or (a.ent == subj.ent and a.k == 0)) else a
        kids = [back] + [o for o in placed if o.bound is back]
        for it in kids:
            _xf(it, .84, back.x, y0)
        dx = (head.x - back.x) * .18
        for it in kids:
            it.x += dx
        trace.append("director: of the two %s flanking the %s, one steps back" % (back.concept, head.concept))
        return


def post(insts, scene, W, H, y0, trace):
    """layout hook: shot, depth staging, thirds placement and horizon, chosen by a small rule-scored search -> y0"""
    if not on() or not insts or not scene.get("_director"):
        return y0
    place = scene.get("place")
    shot, why = choose_shot(scene, insts, trace) if on("shot") else ("medium", "shot knob off")
    scene["shot"] = shot
    trace.append("director: shot=%s (%s)" % (shot, why))
    if shot in ("close", "still", "none") or scene.get("style") or scene.get("abstract_comp"):
        return y0
    placed = [it for it in insts if hasattr(it, "x") and hasattr(it, "h")]
    main = [it for it in placed if not it.implicit]
    if not main:
        return y0
    subj = main[0]
    if any(getattr(it, "side", None) for it in placed) or scene.get("arrange") in ("stack",):
        return y0   # the prompt placed things itself ("a dog on the left")
    m = scene.get("mood") or {}
    sym = m.get("sym", 0) > .5
    if on("hero") and shot == "medium":
        _hero(scene, placed, subj, W, H, y0, m, trace)
    if on("flank"):
        _flank(placed, subj, W, H, y0, trace)
    groups = _groups(placed)
    allx0 = min(it.x - it.w / 2 for it in placed)
    allx1 = max(it.x + it.w / 2 for it in placed)

    # candidate framings
    pushes = [1.0]
    if shot == "wide" and on("shot") and place not in NO_HORIZON_MOVE:
        # rule: an establishing shot steps the subject back into its setting: ~40% of the frame tall, with ground
        # in front of it for the foreground plane
        k = min(1.0, H * (.42 if float(subj.info.get("height", 1) or 1) > 10 else .52) / max(1.0, subj.h))
        pushes = sorted({round(k, 3), round(min(1.0, k * 1.15), 3)})
    elif shot == "medium" and on("thirds") and not sym and (allx1 - allx0) > W * .7 and place not in NO_HORIZON_MOVE \
            and len(groups) == 1 and _root(subj) is subj and (subj.info.get("animal") or subj.concept in VEHICLES) and subj.concept != "person":
        # rule: a subject as wide as the frame has no room to sit on a third or look into the picture: the camera
        # steps back a little (never below ~80%) so there is lead room
        k = max(.8, W * .66 / (allx1 - allx0))
        pushes = [1.0, round(k, 3)]
    gs = _lineup(groups, subj, W, H, y0) if on("stagger") else None
    patterns = [None]
    if gs:
        n = len(gs)
        xs = sorted(gs, key=lambda t: t[0].x)
        si = next((i for i, (r, g) in enumerate(xs) if any(it.ent == subj.ent for it in g)), 0)
        p1 = [1.0 if i == si else .8 - .08 * (abs(i - si) - 1) for i in range(n)]
        patterns = [p1]
        if n == 2:
            patterns.append([1.0 if i == si else .72 for i in range(n)])
        if n >= 3:   # rule: alternate front / back so a row of three becomes a zig-zag (a triangle of masses)
            patterns.insert(0, [1.0 if (i - si) % 2 == 0 else .74 for i in range(n)])
    sides = [None]
    if on("thirds") and not sym:
        sides = [None, "L", "R"]
    snap = _snap(placed)
    best = None
    for push in pushes:
        for pat in patterns:
            for side in sides:
                _restore(snap)
                if push != 1.0:
                    cx = (allx0 + allx1) / 2
                    for it in placed:
                        _xf(it, push, cx, y0)
                if pat:
                    gs2 = _lineup(_groups(placed), subj, W, H, y0)
                    if gs2:
                        stagger(gs2, subj, W, H, y0, pat)
                if side:
                    ix, _ = _interest(subj)
                    tx = W / 3 if side == "L" else 2 * W / 3
                    dx = tx - ix
                    x0 = min(it.x - it.w / 2 for it in placed)
                    x1 = max(it.x + it.w / 2 for it in placed)
                    lo, hi = W * .02 - x0, W * .98 - x1   # keep the whole group in the frame
                    if lo > hi:
                        continue
                    dx = max(lo, min(hi, dx))
                    for it in placed:
                        it.x += dx
                s, pen = score(placed, subj, W, H, y0, shot, want_thirds=bool(sides[1:]) or side is not None)
                # rule: a little preference for the gentler change (stay close to the layout's own decision)
                s += (.04 if push != 1.0 else 0) + (.02 if pat else 0)
                if pat:
                    s -= .12 + (.05 if pat is patterns[0] else 0)   # rule: depth staging is wanted (a lineup reads flat), the score must find it no worse
                if push != 1.0 and shot == "wide":
                    s -= .1
                if best is None or s < best[0] - 1e-9:
                    best = (s, push, pat, side, pen)
    _restore(snap)
    if best is None:
        return y0
    s, push, pat, side, pen = best
    if push != 1.0:
        cx = (allx0 + allx1) / 2
        for it in placed:
            _xf(it, push, cx, y0)
        trace.append("director: %s shot - camera steps back x%.2f" % (shot, push))
    if pat:
        gs2 = _lineup(_groups(placed), subj, W, H, y0)
        if gs2:
            stagger(gs2, subj, W, H, y0, pat)
            trace.append("director: %d things staggered in depth (%s) instead of a lineup" % (len(gs2), "/".join("%.2f" % p for p in pat)))
    if side:
        ix, _ = _interest(subj)
        tx = W / 3 if side == "L" else 2 * W / 3
        x0 = min(it.x - it.w / 2 for it in placed)
        x1 = max(it.x + it.w / 2 for it in placed)
        dx = max(W * .02 - x0, min(W * .98 - x1, tx - ix))
        for it in placed:
            it.x += dx
        trace.append("director: subject on the %s third (moved %+.0f px), facing %s" % ("left" if side == "L" else "right", dx, subj.facing))
    trace.append("director: score %.2f %s" % (s, " ".join("%s=%.2f" % kv for kv in sorted(pen.items()))))
    # rule: the horizon sits on a third, not across the middle of the frame: low (.62 H, the figure's head and shoulders
    # against the sky) for people and tall subjects, high (.38 H, more ground, depth staging visible) for low animals and
    # groups; never so low that something's feet reach it
    if on("horizon3") and place not in NO_HORIZON_MOVE and place in OUTDOOR_OPEN and subj.pose != "flying" \
            and scene.get("camera") not in ("high", "low") and abs(y0 - H * .5) < H * .07:
        grounded_ = [it for it in placed if it.pose != "flying" and it.rel != "on"]
        feet = min((it.y for it in grounded_), default=H)
        top = subj.y - subj.h
        tall = subj.concept == "person" or top < H * .22 or shot == "wide"
        cands = [H * .62, H * .38] if tall else [H * .38, H * .62]
        for ny in cands:
            if ny > feet - H * .08:
                continue
            if top - H * .02 < ny < subj.y - subj.h * .7:
                continue   # through the head
            trace.append("director: horizon on a third (%.0f -> %.0f)" % (y0, ny))
            y0 = ny
            break
    # rule: the horizon never runs through the subject's head (tangent); nudge it below the chin line or above the head
    if on("horizon") and place not in NO_HORIZON_MOVE and subj.pose != "flying" and place in OUTDOOR_OPEN:
        top, chin = subj.y - subj.h, subj.y - subj.h * .7
        if top - H * .015 < y0 < chin:
            lowest = min(it.y for it in placed if it.pose != "flying" and it.rel != "on") - H * .06
            up = top - H * .04
            down = min(chin + H * .03, lowest)
            ny = up if (y0 - up) < (down - y0) or down <= y0 else down
            if abs(ny - y0) < H * .1 and ny > H * .2:
                trace.append("director: horizon %.0f -> %.0f (off the subject's head)" % (y0, ny))
                y0 = ny
    for it in placed:
        if hasattr(it, "view"):
            it.view = (W, H, y0)
    return y0
