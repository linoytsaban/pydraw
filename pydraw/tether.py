"""Tethers (language shift 3): "a boat tied to a dock with a rope", "a goat tied to a fence post", "a dog on a leash
tied to a lamppost". The parse (pydraw/language.py _tethers) drops the rope / leash / chain entity and marks the tied
thing with attrs["tether"] = {"to": entity index, "kind": rope | leash | chain | string}; here the line is drawn as a
slack curve from the tied thing (an animal's collar, a boat's bow) to the post / dock it is tied to.
Knob: PYDRAW_LANG_OFF=tether (the parse rule; nothing is marked, nothing drawn).
rule: anchors come from concept facts (animal or not, the box of each placed thing), never from prompt lists."""
from .registry import CONCEPTS

COLORS = {"rope": (205, 172, 118), "leash": (170, 40, 40), "chain": (96, 98, 106), "string": (225, 222, 210)}
DECK = {"marina": .27}   # anchor height (fraction of the box height, from the top) on structures with a deck


def pairs(insts):
    """[(tied inst, host inst, kind)] for every tether mark with both ends placed"""
    out = []
    for it in insts:
        t = (getattr(it, "attrs", None) or {}).get("tether")
        if not t or getattr(it, "k", 0) != 0:
            continue
        host = next((o for o in insts if getattr(o, "ent", None) == t["to"] and getattr(o, "k", 0) == 0), None)
        if host is not None:
            out.append((it, host, t.get("kind", "rope")))
    return out


def anchors(a, b):
    """screen-space ends of the line: (xa, ya, xb, yb). a = the tied thing, b = what it is tied to."""
    side = 1 if b.x >= a.x else -1
    if CONCEPTS.get(a.concept, {}).get("flying") and not CONCEPTS.get(a.concept, {}).get("animal"):
        xa, ya = a.x, a.y - a.h * .03   # a hot air balloon / airship: the line hangs from its basket / gondola
    elif CONCEPTS.get(a.concept, {}).get("animal"):
        # the collar: just behind the head, on the side the animal faces
        f = 1 if getattr(a, "facing", None) == "right" else -1 if getattr(a, "facing", None) == "left" else side
        xa, ya = a.x + f * a.w * .3, a.y - a.h * .7
    else:
        # a boat's bow / a cart's front: the side facing the host, a little above half height
        # (a boat's box holds its mast: the bow cleat sits low, on the hull)
        low = CONCEPTS.get(a.concept, {}).get("setting") == "water"
        xa, ya = a.x + side * a.w * (.36 if low else .42), a.y - a.h * (.2 if low else .45)
    top, bot = b.y - b.h * .92, b.y - b.h * .12
    if b.concept in DECK:
        yb = b.y - b.h * DECK[b.concept]
    else:
        yb = min(bot, max(top, ya - a.h * .1))   # the knot sits about as high as the tied end, inside the post's box
    half = b.w * (.08 if b.w < b.h * .4 else .42)
    xb = min(b.x + half, max(b.x - half, xa))
    if abs(xb - xa) < 1e-3 and abs(yb - ya) < 1e-3:
        xb += side
    return xa, ya, xb, yb


def spread(insts, W, trace):
    """before drawing: a tied animal / boat standing right against its post / pier steps back a little, so the line
    between them shows (the side-by-side layout packs them touching)"""
    for a, b, kind in pairs(insts):
        if getattr(a, "rel", None) == "on" or getattr(b, "rel", None) == "on":
            continue
        side = 1 if a.x >= b.x else -1
        gap = abs(a.x - b.x) - (a.w + b.w) / 2
        want = max(a.w, a.h) * .35
        if gap < want:
            nx = a.x + side * (want - gap)
            nx = min(W - a.w * .45, max(a.w * .45, nx))
            if abs(nx - a.x) > .5:
                trace.append("tether: the %s steps back from the %s so the %s shows" % (a.concept, b.concept, kind))
                a.x = nx


def draw_px(cv, ctx, insts, trace):
    for a, b, kind in pairs(insts):
        xa, ya, xb, yb = anchors(a, b)
        span = ((xb - xa) ** 2 + (yb - ya) ** 2) ** .5
        sag = span * (.12 if kind != "chain" else .08)
        col = COLORS.get(kind, COLORS["rope"])
        w = max(.7, min(a.h, b.h) * .02)
        pts = []
        for i in range(13):
            t = i / 12
            pts.append((xa + (xb - xa) * t, ya + (yb - ya) * t + sag * 4 * t * (1 - t)))
        cv.cur_id = getattr(a, "_oid", None)   # the line belongs to the tied thing (background passes leave it alone)
        dark = tuple(int(c * .55) for c in col)
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):   # a dark edge round a lighter core: reads on wood and grass
            cv.capsule(x0, y0, x1, y1, w + .45, dark)
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            cv.capsule(x0, y0, x1, y1, w * .6, col)
        # the knot / ring at the host end
        cv.capsule(xb - w * .8, yb, xb + w * .8, yb, w * 1.4, tuple(int(c * .7) for c in col))
        cv.cur_id = None
        trace.append("tether: a %s from the %s to the %s" % (kind, a.concept, b.concept))


def _surface_pt(o, toward_x, frac):
    """3D: the first point on o's surface at height frac (of its scale), probing in from the side facing toward_x"""
    import numpy as np
    side = 1.0 if toward_x >= o.base[0] else -1.0
    ts = np.linspace(o.radius, 0.0, 120)
    P = np.stack([o.base[0] + side * ts, np.full_like(ts, o.base[1] + frac * o.scale), np.full_like(ts, o.base[2])], -1)
    try:
        d = o.dist(P)
    except Exception:
        return None
    hit = np.nonzero(d < .01 * o.scale)[0]
    return P[hit[0]] if len(hit) else None


def build3d(objs, Obj, trace):
    """3D: the same tethers as slack lines between the placed objects (pydraw3d/interact.extras calls this)"""
    import numpy as np
    from pydraw3d.models import Part
    from pydraw3d.interact import _line, _anchor, world_pt
    by_ent = {}
    for o in objs:
        if getattr(o, "inst", None) is not None and getattr(o.inst, "k", 0) == 0:
            by_ent.setdefault(getattr(o.inst, "ent", None), o)
    out = []
    for o in objs:
        it = getattr(o, "inst", None)
        t = (getattr(it, "attrs", None) or {}).get("tether") if it is not None else None
        if not t or getattr(it, "k", 0) != 0 or t["to"] not in by_ent:
            continue
        h = by_ent[t["to"]]
        p0 = None
        if CONCEPTS.get(o.name, {}).get("flying") and not CONCEPTS.get(o.name, {}).get("animal"):
            p0 = o.base + np.array([0, o.scale * .03, 0])
        elif CONCEPTS.get(o.name, {}).get("animal"):
            _, an = _anchor(o, "collar", "head")
            if an is not None:
                p0 = world_pt(o, an) - np.array([0, o.scale * .2, 0])
            else:
                asp = float(CONCEPTS.get(o.name, {}).get("aspect", 1.5))
                p0 = world_pt(o, (asp * .3, .62, 0.0))
        else:
            low = CONCEPTS.get(o.name, {}).get("setting") == "water"
            p0 = _surface_pt(o, h.base[0], .2 if low else .45)
        if p0 is None:
            continue
        frac = .73 if h.name == "marina" else min(.85, max(.15, (p0[1] - h.base[1]) / max(1e-6, h.scale)))
        p1 = _surface_pt(h, p0[0], frac)
        if p1 is None:
            continue
        kind = t.get("kind", "rope")
        out += _line(np.asarray(p0, float), np.asarray(p1, float), .12 if kind != "chain" else .08,
                     max(.012, min(o.scale, h.scale) * .012), COLORS.get(kind, COLORS["rope"]), Part, Obj)
        trace.append("3d: a %s ties the %s to the %s" % (kind, o.name, h.name))
    return out
