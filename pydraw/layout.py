"""Layout rules: scene graph -> placed instances (x, ground y, pixel height) via a pinhole camera."""
import math, random
from .knowledge import CONCEPTS

BINDING = ("under", "next_to", "on", "behind", "in_front_of", "above")
RANK = {"front": 0, "mid": 1, "back": 2}


class Inst:
    def __init__(self, **kw):
        self.__dict__.update(kw)

    def __repr__(self):
        return "%s#%d(x=%.0f y=%.0f h=%.0f d=%.1f)" % (self.concept, self.k, self.x, self.y, self.h, getattr(self, "d", 0))


def layout(scene, W, H, rng, trace):
    focal = float(H)
    insts = []
    for ei, e in enumerate(scene["entities"]):
        info = CONCEPTS[e["concept"]]
        for k in range(e["count"]):
            # rule: repeated instances vary a little in size so a group doesn't look cloned
            jitter = rng.uniform(.9, 1.08) if e["count"] > 1 else 1.0
            insts.append(Inst(concept=e["concept"], ent=ei, k=k, info=info, color=e["color"], pose=e["pose"],
                              facing=e["facing"], world_h=info["height"] * e["size"] * jitter,
                              rng=random.Random(rng.random()), bound=None, rel=None, haze=0.0))
    if not insts:
        trace.append("layout: no drawable entities -> empty setting")
        return [], H * .55
    # rule: birds fly unless something says they sit
    for r in scene["relations"]:
        pass
    sky_ok = {i for i, e in enumerate(scene["entities"]) if e["concept"] == "bird"}
    for s, rel, o in scene["relations"]:
        if s in sky_ok and rel in ("on", "next_to", "under", "in_front_of", "behind", "left_of", "right_of"):
            if scene["entities"][s]["pose"] != "flying":
                sky_ok.discard(s)
    for it in insts:
        if it.concept == "bird" and it.ent in sky_ok and it.pose != "perched":
            it.pose = "flying"
    for it in insts:
        if it.pose in ("sitting", "running", "sleeping"):
            trace.append("layout: pose '%s' not implemented for %s -> standing" % (it.pose, it.concept))
    # bindings: every instance of the relation's subject binds to the first instance of its object
    first = {}
    for it in insts:
        first.setdefault(it.ent, it)
    order = []
    for s, rel, o in scene["relations"]:
        if o not in first or s not in first:
            continue
        if rel in ("left_of", "right_of"):
            order.append((s, rel, o))
            # rule: an explicit side relation keeps the pair side by side in one unit
            for it in insts:
                if it.ent == s and it.bound is None:
                    it.bound, it.rel = first[o], rel
            trace.append("layout: bind entity %d -%s-> entity %d" % (s, rel, o))
            continue
        for it in insts:
            if it.ent == s and it.bound is None:
                it.bound, it.rel = first[o], rel
        trace.append("layout: bind entity %d -%s-> entity %d" % (s, rel, o))
    # rule: "two trees next to each other" style self-binding is ignored
    for it in insts:
        if it.bound is it:
            it.bound = it.rel = None

    subj = insts[0]
    flying = [it for it in insts if it.pose == "flying"]
    ground = [it for it in insts if it.pose != "flying"]
    # camera: height at ~80% of the subject's height (eye level), clamped to a person's eye height
    ref = subj if subj.pose != "flying" else (ground[0] if ground else subj)
    cam = max(.25, min(1.6, .8 * ref.world_h))
    y0 = H * (.5 if scene["place"] != "beach" else .48)
    trace.append("layout: camera height %.2fm, horizon at y=%.0f" % (cam, y0))
    n_subj = sum(1 for it in insts if it.ent == subj.ent)
    target_px = H * .5 / (1 + .35 * (n_subj - 1))

    def d_near(it):   # ground contact must stay inside the frame
        return focal * cam / (H * .965 - y0)

    def d_top(it, relaxed=False):   # top must stay inside the frame (or crop for canopies we stand under)
        top_margin = -.4 * H if relaxed else 8
        return focal * max(0, it.world_h - cam) / (y0 - top_margin)

    under_targets = {id(it.bound) for it in insts if it.rel == "under"}

    def need(it):
        d = max(d_near(it), d_top(it, id(it) in under_targets))
        if it.ent == subj.ent:
            d = max(d, focal * it.world_h / target_px)
        return d

    d_s = need(subj) if subj.pose != "flying" else need(ref)
    rank_s = RANK[ref.info["row"]] if ref.info["row"] in RANK else 0
    for it in ground:
        row = it.info["row"] if it.info["row"] in RANK else "front"
        it.d = max(need(it), d_s * 1.8 ** (RANK[row] - rank_s))
    # rule: under / same-scale next_to share one distance (a group stands on the same patch of ground)
    for it in ground:
        b = it.bound
        if b is None or b.pose == "flying":
            continue
        if it.rel == "under" or (it.rel == "next_to" and b.world_h / it.world_h < 4):
            d = max(it.d, b.d) if it.rel != "under" else max(need(it), need(b), min(it.d, b.d))
            for m in [b] + [o for o in ground if o.bound is b and o.rel == it.rel]:
                m.d = d
        elif it.rel == "on":
            it.d = b.d
        elif it.rel == "behind":
            it.d = max(it.d, b.d * 1.6)
        elif it.rel == "in_front_of":
            it.d = max(d_near(it), min(it.d, b.d / 1.6))
    for it in ground:
        project(it, focal, cam, y0)

    # row placement: units = an unbound instance plus everything bound to it by under/next_to
    units = []
    for it in ground:
        if (it.bound is None or it.rel in ("behind", "in_front_of") or it.bound.pose == "flying") and it.rel != "on":
            units.append([it])
    for it in ground:
        if it.bound is not None and it.rel in ("under", "next_to", "left_of", "right_of") and it.bound.pose != "flying":
            for u in units:
                if u[0] is it.bound:
                    u.append(it)
    # rows by distance
    units.sort(key=lambda u: u[0].d)
    rows = []
    for u in units:
        if rows and abs(rows[-1][0][0].d - u[0].d) / u[0].d < .25:
            rows[-1].append(u)
        else:
            rows.append([u])

    def unit_w(u):
        head = u[0]
        under = [m for m in u[1:] if m.rel == "under"]
        nxt = [m for m in u[1:] if m.rel in ("next_to", "left_of", "right_of")]
        w = head.w + sum(m.w * 1.05 for m in nxt)
        if under:
            w = max(w, sum(m.w for m in under) * 1.05 + (head.w * .1 if head.concept in ("tree", "pine") else 0))
        return w

    for row in rows:
        # order by entity index, then enforce left_of / right_of inside the row
        row.sort(key=lambda u: (u[0].ent, u[0].k))
        for s, rel, o in order:
            idx_s = [i for i, u in enumerate(row) if any(m.ent == s for m in u)]
            idx_o = [i for i, u in enumerate(row) if any(m.ent == o for m in u)]
            if idx_s and idx_o:
                a, b = idx_s[0], idx_o[0]
                if (rel == "left_of" and a > b) or (rel == "right_of" and a < b):
                    row[a], row[b] = row[b], row[a]
                    trace.append("layout: reorder row so entity %d is %s entity %d" % (s, rel.replace("_", " "), o))
        total = sum(unit_w(u) for u in row)
        avail = W * .94
        if total > avail:   # rule: crowded row -> step the camera back for that row
            k = total / avail
            for u in row:
                for m in u:
                    m.d *= k
                    project(m, focal, cam, y0)
            trace.append("layout: row too wide (%.0fpx) -> pushed back x%.2f" % (total, k))
            total = sum(unit_w(u) for u in row)
        gap = (W - total) / (len(row) + 1)
        x = gap
        for u in row:
            uw = unit_w(u)
            place_unit(u, x, uw, trace)
            x += uw + gap
    # perched / on: sit on the host's top surface
    for it in ground:
        if it.rel == "on" and it.bound is not None:
            b = it.bound
            it.x = b.x + (b.w * .25 if b.concept in ("tree", "pine") else 0) * (1 if it.k % 2 == 0 else -1) + it.k * it.w * .9
            it.y = b.y - b.h * b.info["on_top"]
            if b.concept in ("tree",):
                it.y += b.h * .15
            trace.append("layout: %s sits on %s at y=%.0f" % (it.concept, b.concept, it.y))
        elif it.rel in ("behind", "in_front_of") and it.bound is not None:
            b = it.bound
            off = (b.w * .35 + it.w * .3) * (1 if it.k % 2 == 0 else -1)
            it.x = b.x + off
    # cross-row left/right constraints
    for s, rel, o in order:
        A = [it for it in insts if it.ent == s and hasattr(it, "x")]
        B = [it for it in insts if it.ent == o and hasattr(it, "x")]
        if not A or not B:
            continue
        b = B[0]
        for a in A:
            if rel == "left_of" and a.x > b.x - (a.w + b.w) * .3:
                a.x = b.x - (a.w + b.w) * .45
            if rel == "right_of" and a.x < b.x + (a.w + b.w) * .3:
                a.x = b.x + (a.w + b.w) * .45
    # flying things: in the sky band, spread, above their 'above' target if any
    for i, it in enumerate(flying):
        it.d = 0
        it.h = (H * .24 if it is subj else H * .075) * (it.world_h / CONCEPTS["bird"]["height"])
        it.w = it.h * it.info["aspect"]
        if it.bound is not None and hasattr(it.bound, "x"):
            it.x = it.bound.x + (i - len(flying) / 2) * it.w * 1.2
            it.y = max(it.h * 1.2, it.bound.y - it.bound.h - it.h * .6)
        else:
            it.x = W * (i + 1) / (len(flying) + 1) + it.rng.uniform(-.05, .05) * W
            it.y = y0 * (.3 + .45 * it.rng.random()) + it.h
            if it is subj and len(ground) == 0:
                it.y = H * .55
    # keep everything inside the frame horizontally
    for it in insts:
        if hasattr(it, "x"):
            half = min(it.w / 2, W * .45)
            it.x = max(half, min(W - half, it.x))
    # rule: aerial perspective, distant things fade toward the sky colour
    for it in ground:
        it.haze = max(0, min(.55, (it.d / (d_s * 6)) ** 1.2 * .5))
    # rule: animals face the centre of the frame unless told otherwise
    for it in insts:
        if it.facing is None:
            if abs(it.x - W / 2) < W * .08:
                it.facing = "left" if it.rng.random() < .5 else "right"
            else:
                it.facing = "left" if it.x > W / 2 else "right"
    for it in insts:
        trace.append("layout: %r" % it)
    return insts, y0


def project(it, focal, cam, y0):
    it.h = focal * it.world_h / it.d
    it.w = it.h * it.info["aspect"]
    it.y = y0 + focal * cam / it.d


def place_unit(u, x, uw, trace):
    head = u[0]
    under = [m for m in u[1:] if m.rel == "under"]
    nxt = [m for m in u[1:] if m.rel in ("next_to", "left_of", "right_of")]
    if nxt:
        # explicit sides first, then next_to alternates right, left, right...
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
            m.y = head.y + 2   # a hair in front of the trunk
            cur += m.w * 1.05
        trace.append("layout: %d under %s, spread over %.0fpx" % (len(under), head.concept, tot))
