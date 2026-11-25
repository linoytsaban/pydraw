"""Generation as search: generate-and-test over the scene program with a hand-written critic.

    from pydraw3d import plot3d
    plot3d("a cat behind a fence", search=True)        # ~6 s of previews, then the full render
    plot3d("five apples", search=4.0)                  # budget in seconds

One-shot rule placement makes one guess. Here the open choices of the scene program (variation seed -> variants,
unnamed colours, setting variant, framing jitter; layout seed -> instance positions, sizes, yaws; per-instance nudges;
sun direction; backdrop colour; colours of things the prompt leaves uncoloured) are searched: cheap previews
(96 px, one ray per pixel, few march / shadow steps) return colour + object-id + depth buffers, a critic written by hand
(no learning) scores them, and a small Metropolis loop (cf. Talton et al. 2011, "Metropolis procedural modeling")
with random restarts and critic-targeted proposals keeps the best candidate, which is then rendered in full.

The critic is a list of terms; add your own with @term(name, weight). Each term gets a Ctx (buffers + per-object
visibility measured by re-marching every object alone) and yields Finding(severity 0..1, message, hard). A hard
finding means the picture fails the prompt (an entity missing, wrong count, broken relation, wrong colour);
soft findings are taste (figure-ground contrast, tangents, size, balance)."""
import math, random, time, copy
import numpy as np

PREVIEW = 72          # preview grid (pixels per side)
MIN_FRAC = .0025      # an instance must cover at least this fraction of the frame to count as visible

# --------------------------------------------------------------------------------------------------------------
# critic registry
TERMS = []


class Finding:
    __slots__ = ("term", "sev", "msg", "hard", "ent", "insts", "rel")

    def __init__(self, term, sev, msg, hard=False, ent=None, insts=(), rel=None):
        self.term, self.sev, self.msg, self.hard, self.ent, self.insts = term, float(np.clip(sev, 0, 1)), msg, hard, ent, tuple(insts)
        self.rel = rel   # (subject entity, relation, object entity) for relation findings: lets proposals repair it

    def __repr__(self):
        return "%s%s %.2f %s" % ("!" if self.hard else "", self.term, self.sev, self.msg)


def term(name, weight=1.0):
    """Register a critic term: fn(ctx) -> iterable of Finding. Others (camera/composition) can add terms the same way."""
    def deco(fn):
        TERMS.append((name, weight, fn))
        return fn
    return deco


# --------------------------------------------------------------------------------------------------------------
# named colours from pixels (HSV rules, robust to shading)
def _hsv(c):
    mx, mn = c.max(-1), c.min(-1)
    d = mx - mn + 1e-9
    r, g, b = c[..., 0], c[..., 1], c[..., 2]
    h = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) / 6
    return h, np.where(mx > 0, (mx - mn) / (mx + 1e-9), 0), mx


CLASSES = ["black", "white", "gray", "red", "orange", "brown", "yellow", "green", "cyan", "blue", "purple", "pink"]
ALIAS = {"violet": "purple", "grey": "gray", "golden": "yellow", "gold": "yellow", "silver": "gray", "tan": "brown",
         "cream": "white", "teal": "cyan", "turquoise": "cyan", "beige": "white", "navy": "blue", "maroon": "red",
         "magenta": "pink", "lime": "green", "crimson": "red", "scarlet": "red"}
NEAR = {("orange", "brown"), ("brown", "orange"), ("red", "pink"), ("pink", "red"), ("purple", "pink"), ("pink", "purple"),
        ("cyan", "blue"), ("blue", "cyan"), ("cyan", "green"), ("yellow", "orange"), ("orange", "yellow"), ("gray", "white"),
        ("white", "gray"), ("gray", "black"), ("black", "gray"), ("red", "orange"), ("brown", "red"), ("blue", "purple")}


def classify(rgb):
    """rgb in 0..1, (...,3) -> index into CLASSES"""
    h, s, v = _hsv(np.asarray(rgb, float))
    out = np.full(h.shape, 2)
    out = np.where(v > .72, 1, out)                       # unsaturated + bright = white
    out = np.where(v < .2, 0, out)
    chrom = (s > .22) & (v >= .2)
    hb = np.select([(h < .035) | (h >= .94), h < .11, h < .18, h < .45, h < .53, h < .72, h < .84, h < .94],
                   [3, 4, 6, 7, 8, 9, 10, 11], 3)
    hb = np.where((hb == 4) & (v < .55), 5, hb)           # dark orange = brown
    hb = np.where((hb == 3) & (s < .5) & (v > .7), 11, hb)  # light red = pink
    return np.where(chrom, hb, out)


def colour_class(name):
    name = ALIAS.get(name, name)
    return CLASSES.index(name) if name in CLASSES else None


# --------------------------------------------------------------------------------------------------------------
# context: buffers + per-object solo visibility
class Ctx:
    def __init__(self, info, scene, text):
        b = info
        self.b, self.scene, self.text = b, scene, text
        self.n, self.R = b["n"], b["R"]
        self.ids, self.depth, self.rgb, self.raw = b["ids"], b["depth"], b["rgb"], b["raw"]
        self.objs = b["objs"]
        self.ents = scene["entities"]
        self.prompted = [i for i, e in enumerate(self.ents) if not e.get("implicit")]
        self.rels = [tuple(r) for r in scene.get("prompt_relations", [])]
        self.solo = [solo_mask(b, k) for k in range(len(self.objs))]
        self.vis = [(self.ids == k) for k in range(len(self.objs))]
        self.area = self.n * self.n
        self.by_ent = {}
        for k, o in enumerate(self.objs):
            self.by_ent.setdefault(o.ent, []).append(k)
        self._sub_masks = {}

    def ent_mask(self, ei):
        m = np.zeros((self.n, self.n), bool)
        for k in self.by_ent.get(ei, []):
            m |= self.vis[k]
        return m

    def inst_ok(self, k, occl_ok=.55):
        v = self.vis[k].sum()
        s_in, s_all = self.solo[k][1], self.solo[k][2]
        return v >= MIN_FRAC * self.area and v >= (1 - occl_ok) * max(s_in, 1) and s_in >= .5 * max(s_all, 1)

    def worn_or_held(self, ei):
        return any(getattr(self.objs[k].inst, "worn_by", None) is not None or getattr(self.objs[k].inst, "held_by", None) is not None
                   for k in self.by_ent.get(ei, []))


def solo_mask(b, k):
    """March object k alone (plus the ground plane, which legitimately hides what is below it) over its projected
    bounding circle, extended past the frame. Returns (mask on the preview grid, in-frame px, total px incl. outside)."""
    from . import Scene3D, march
    n, R, f, y0, O = b["n"], b["R"], b["f"], b["y0"], b["O"]
    o = b["objs"][k]
    C = o.center - O
    if C[2] <= 1e-3:
        return np.zeros((n, n), bool), 0, 0
    sc = n / R
    cx, cy = (R / 2 + f * C[0] / C[2]) * sc, (y0 - f * C[1] / C[2]) * sc
    rp = f * o.radius / max(C[2] - o.radius, .05 * C[2]) * sc
    x0, x1 = int(max(-n, math.floor(cx - rp))), int(min(2 * n, math.ceil(cx + rp)))
    y0p, y1p = int(max(-n, math.floor(cy - rp))), int(min(2 * n, math.ceil(cy + rp)))
    if x1 <= x0 or y1p <= y0p:
        return np.zeros((n, n), bool), 0, 0
    ys, xs = np.mgrid[y0p:y1p, x0:x1]
    inside = (xs >= 0) & (xs < n) & (ys >= 0) & (ys < n)
    known = np.zeros(ys.shape, bool)
    known[inside] = b["ids"][ys[inside], xs[inside]] == k          # visible pixels are hits already
    # outside the frame only the amount matters (for "cut by the edge"): sample every other pixel, weight 4
    sub = ~inside & ((xs % 2) == 0) & ((ys % 2) == 0)
    todo = (inside & ~known) | sub
    xsf, ysf = (xs[todo] + .5) / sc, (ys[todo] + .5) / sc
    hm = known.copy()
    if len(xsf):
        D = np.stack([(xsf - R / 2) / f, (y0 - ysf) / f, np.ones_like(xsf)], -1)
        D = (D / np.linalg.norm(D, axis=1, keepdims=True)).astype(np.float32)
        s3 = Scene3D([o], ground=b["place"] not in ("sky", "space", "underwater"))
        t, hit = march(s3, O, D, b["zfar"], steps=60)
        if hit.any():
            hi = np.nonzero(hit)[0]
            _, idd = s3.dist(O + D[hi] * t[hi, None], want_id=True)
            hit[hi] = idd == 0
        hm[todo] = hit
    m = np.zeros((n, n), bool)
    m[ys[inside & hm], xs[inside & hm]] = True
    return m, int(m.sum()), int(m.sum() + 4 * (hm & sub).sum())


def _bbox(m):
    ys, xs = np.nonzero(m)
    return (xs.min(), ys.min(), xs.max(), ys.max()) if len(xs) else None


def _components(m):
    from scipy import ndimage
    lab, k = ndimage.label(m)
    if k == 0:
        return 0
    sizes = ndimage.sum(m, lab, range(1, k + 1))
    return int((sizes >= MIN_FRAC * m.size * .6).sum())


# --------------------------------------------------------------------------------------------------------------
# critic terms
@term("presence", 3.0)
def t_presence(c):
    """every prompted entity is visible: enough pixels, not mostly occluded, not cut off by the frame edge"""
    for ei in c.prompted:
        ks = c.by_ent.get(ei, [])
        if not ks:
            continue
        name = c.ents[ei]["concept"]
        small = c.worn_or_held(ei)   # worn / held things are small by nature: only need to be visible at all
        behind = any(s == ei and r == "behind" for s, r, o in c.rels)
        for k in ks:
            v = int(c.vis[k].sum())
            m, s_in, s_all = c.solo[k]
            minpx = MIN_FRAC * c.area * (.3 if small else 1)
            if v < minpx:
                yield Finding("presence", 1, "%s#%d invisible (%d px)" % (name, c.objs[k].k, v), hard=True, ent=ei, insts=[k])
                continue
            occl = 1 - v / max(s_in, 1)
            lim = .75 if behind else .55
            if occl > lim and not small:
                yield Finding("presence", .5 + .5 * (occl - lim) / (1 - lim), "%s#%d %.0f%% occluded" % (name, c.objs[k].k, 100 * occl),
                              hard=occl > lim + .15, ent=ei, insts=[k])
            elif occl > .3 and not small:
                yield Finding("presence", .3 * (occl - .3) / (lim - .3), "%s#%d %.0f%% occluded" % (name, c.objs[k].k, 100 * occl), ent=ei, insts=[k])
            cut = 1 - s_in / max(s_all, 1)
            if cut > .12:
                yield Finding("presence", min(1, cut / .5), "%s#%d %.0f%% outside the frame" % (name, c.objs[k].k, 100 * cut),
                              hard=cut > .45, ent=ei, insts=[k])
            seen = v / max(s_all, 1)
            if cut > .05 and seen < .4 and not small:
                # hidden AND cropped: what is left (a head poking in at the edge) no longer reads as the thing
                yield Finding("presence", .5 + (.4 - seen), "%s#%d only %.0f%% shows (occluded + cropped)" % (name, c.objs[k].k, 100 * seen),
                              hard=seen < .25, ent=ei, insts=[k])


@term("count", 3.0)
def t_count(c):
    """counts hold as distinct visible instances (each instance readable, and the group not merged into fewer blobs)"""
    for ei in c.prompted:
        e = c.ents[ei]
        want = e.get("count", 1)
        ks = c.by_ent.get(ei, [])
        if want < 2 or not ks or e.get("stack"):
            continue
        ok = [k for k in ks if c.inst_ok(k, occl_ok=.6)]
        if len(ok) < want:
            yield Finding("count", 1, "%s: %d of %d instances readable" % (e["concept"], len(ok), want), hard=True, ent=ei,
                          insts=[k for k in ks if k not in ok])
        # merged silhouettes: the entity's visible union splits into fewer blobs than instances
        m = c.ent_mask(ei)
        blobs = _components(m)
        if blobs < want and len(ok) >= want:
            # a viewer still counts overlapping copies if a visible edge separates them (a shading / colour step
            # where one instance meets the other); copies of one flat colour melt into a single shape
            lum = _lum(c.rgb)
            cut = np.zeros_like(m)
            for ax in (0, 1):
                a_ = np.take(c.ids, range(c.n - 1), ax); b_ = np.take(c.ids, range(1, c.n), ax)
                la = np.take(lum, range(c.n - 1), ax); lb = np.take(lum, range(1, c.n), ax)
                e_ = (a_ != b_) & np.isin(a_, ks) & np.isin(b_, ks) & (np.abs(la - lb) > .06)
                if ax == 0:
                    cut[:-1] |= e_; cut[1:] |= e_
                else:
                    cut[:, :-1] |= e_; cut[:, 1:] |= e_
            seen = _components(m & ~cut)
            hard = seen < want and seen <= want - 1 and (want - seen) / want >= .5
            yield Finding("count", (.35 if not hard else .8) * (want - min(seen, want - 1)) / want,
                          "%s: %d instances merge into %d blobs (%d with visible edges)" % (e["concept"], want, blobs, seen),
                          hard=hard, ent=ei, insts=ks)


def _stats(c, ei):
    m = c.ent_mask(ei)
    if m.sum() < 3:
        return None
    ys, xs = np.nonzero(m)
    d = c.depth[m]
    return dict(cx=xs.mean(), cy=ys.mean(), top=np.percentile(ys, 5), bot=np.percentile(ys, 95), x0=np.percentile(xs, 5),
                x1=np.percentile(xs, 95), depth=float(np.median(d[np.isfinite(d)])) if np.isfinite(d).any() else np.inf, m=m)


@term("relation", 3.0)
def t_relation(c):
    """left/right/above/below/on/under/behind/in front of/next to hold in image space"""
    n = c.n
    for s, rel, o in c.rels:
        if s >= len(c.ents) or o >= len(c.ents):
            continue
        A, B = _stats(c, s), _stats(c, o)
        if A is None or B is None:
            continue   # presence already flags it
        na, nb = c.ents[s]["concept"], c.ents[o]["concept"]
        bad, sev = False, 0.0
        if rel in ("left_of", "right_of"):
            dx = (B["cx"] - A["cx"]) if rel == "left_of" else (A["cx"] - B["cx"])
            bad = dx < .03 * n
            sev = 1.0 if dx < 0 else .5
            g = (.03 * n - dx) / n
        elif rel in ("above", "below"):
            dy = (B["cy"] - A["cy"]) if rel == "above" else (A["cy"] - B["cy"])
            hi_, lo_ = (A, B) if rel == "above" else (B, A)
            # the upper thing's bottom clears the lower thing's top (a little overlap allowed)
            bad = dy < .03 * n or hi_["bot"] > lo_["top"] + .2 * (lo_["bot"] - lo_["top"])
            sev = 1.0 if dy < 0 or hi_["cy"] > lo_["top"] else .6
            g = (hi_["bot"] - lo_["top"]) / n
        elif rel == "on":
            # the subject rests on the object: its bottom inside the object's upper part, horizontally overlapping
            ov = min(A["x1"], B["x1"]) - max(A["x0"], B["x0"])
            bad = A["bot"] > B["bot"] + .02 * n or A["cy"] > B["cy"] + .05 * n or ov < 0
            sev = .8
            g = max(0, A["bot"] - B["bot"]) / n + max(0, -ov) / n
        elif rel == "under":
            # beneath it: lower in the picture, inside its horizontal span, at about the same depth
            ov = (min(A["x1"], B["x1"]) - max(A["x0"], B["x0"])) / max(1.0, A["x1"] - A["x0"])
            dr = abs(math.log(max(A["depth"], 1e-6) / max(B["depth"], 1e-6))) if np.isfinite(A["depth"] + B["depth"]) else 0
            bad = A["cy"] < B["cy"] or ov < .5 or dr > .25
            sev = .8
            g = max(0, .5 - ov) + max(0, dr - .25) + max(0, B["cy"] - A["cy"]) / n
        elif rel in ("behind", "in_front_of"):
            dd = (A["depth"] - B["depth"]) if rel == "behind" else (B["depth"] - A["depth"])
            bad = not dd > 0
            sev = 1.0
            g = max(0, -dd) / max(1e-6, B["depth"])
            ov = (min(A["x1"], B["x1"]) - max(A["x0"], B["x0"])) / max(1.0, min(A["x1"] - A["x0"], B["x1"] - B["x0"]))
            if not bad and ov < .3:
                # "behind" / "in front of" reads only when the two overlap in the picture (else it is just "beside")
                bad, sev, g = True, .5, .3 - ov
            if not bad:
                # the occlusion should go the right way too: the nearer thing may hide the farther, never the reverse
                near_k, far_k = (c.by_ent[o], c.by_ent[s]) if rel == "behind" else (c.by_ent[s], c.by_ent[o])
                wrong = sum(int((c.solo[k][0] & np.isin(c.ids, far_k)).sum()) for k in near_k)
                if wrong > MIN_FRAC * c.area:
                    bad, sev, g = True, .6, wrong / c.area * 20
        elif rel == "next_to":
            gap = max(A["x0"], B["x0"]) - min(A["x1"], B["x1"])
            bad = gap > .3 * n
            sev = .5
            g = gap / n - .3
        else:
            continue
        if bad:
            # graded: how far from holding (gives the search a slope to climb even while the relation still fails)
            yield Finding("relation", .6 * sev + .4 * min(1.0, max(0.0, g) * 2), "%s %s %s fails in image space" % (na, rel, nb), hard=sev >= .8, ent=s, rel=(s, rel, o),
                          insts=c.by_ent.get(s, []) + c.by_ent.get(o, []))


@term("colour", 2.0)
def t_colour(c):
    """a named colour dominates its object's pixels (before the colour check repaints it); no other object carries
    the same named colour strongly (the binding would be ambiguous)"""
    cls_raw = classify(c.raw)
    cls_fin = classify(c.rgb)
    named = {}
    for ei in c.prompted:
        e = c.ents[ei]
        if not (e.get("color") and e.get("color_explicit", True)):
            continue
        tc = colour_class(e["color"])
        if tc is None:
            continue
        named[ei] = tc
        m = c.ent_mask(ei)
        if m.sum() < 4:
            continue
        def dom(cl):
            v = cl[m]
            near = np.array([(CLASSES[x], CLASSES[tc]) in NEAR for x in range(len(CLASSES))])
            return ((v == tc).mean() + .5 * near[v].mean())
        d_raw, d_fin = dom(cls_raw), dom(cls_fin)
        if d_raw < .45:
            yield Finding("colour", (.45 - d_raw) / .45, "%s reads %.0f%% %s before the colour check" % (e["concept"], 100 * d_raw, e["color"]),
                          hard=d_fin < .3, ent=ei, insts=c.by_ent.get(ei, []))
    for ei, tc in named.items():
        for ej in c.by_ent:
            if ej == ei or ej in named and named[ej] == tc or ej is None:
                continue
            m = c.ent_mask(ej)
            if m.sum() < MIN_FRAC * c.area:
                continue
            share = (cls_fin[m] == tc).mean()
            if share > .5:
                yield Finding("colour", .6 * share, "%s is also %s (binding ambiguous)" % (c.ents[ej]["concept"], CLASSES[tc]),
                              ent=ej, insts=c.by_ent.get(ej, []))


def _lum(rgb):
    return rgb @ np.array([.299, .587, .114])


@term("figure_ground", 1.0)
def t_contrast(c):
    """the subject separates from what surrounds it: luminance or colour difference to a ring of background"""
    from scipy import ndimage
    objm = c.ids >= 0
    for ei in c.prompted[:3]:
        m = c.ent_mask(ei)
        if m.sum() < MIN_FRAC * c.area:
            continue
        ring = ndimage.binary_dilation(m, iterations=3) & ~ndimage.binary_dilation(m, iterations=1) & ~objm
        if ring.sum() < 6:
            continue
        a, g = c.rgb[m], c.rgb[ring]
        dl = abs(float(np.median(_lum(a)) - np.median(_lum(g))))
        dc = float(np.linalg.norm(np.median(a, 0) - np.median(g, 0)))
        sep = max(dl * 1.6, dc)
        if sep < .16:
            w = 1.0 if ei == c.prompted[0] else .6
            yield Finding("figure_ground", w * (.16 - sep) / .16, "%s blends into its surroundings (sep %.2f)" % (c.ents[ei]["concept"], sep),
                          ent=ei, insts=c.by_ent.get(ei, []))


@term("overlap", 1.0)
def t_overlap(c):
    """no awkward overlaps or tangents: unrelated objects slightly clipping each other, silhouettes that just kiss,
    objects grazing the frame edge"""
    from scipy import ndimage
    related = {(s, o) for s, r, o in c.rels} | {(o, s) for s, r, o in c.rels}
    for k, o in enumerate(c.objs):
        if o.ent is None:
            continue
        bnd = getattr(o.inst, "bound", None)
        m, s_in, s_all = c.solo[k]
        v = c.vis[k].sum()
        if s_in < MIN_FRAC * c.area:
            continue
        hidden = m & (c.ids >= 0) & (c.ids != k)
        for j in np.unique(c.ids[hidden]):
            oj = c.objs[j]
            if (o.ent, oj.ent) in related or bnd is oj.inst or getattr(oj.inst, "bound", None) is o.inst:
                continue
            fr = (hidden & (c.ids == j)).sum() / max(s_in, 1)
            if .03 < fr < .25:
                yield Finding("overlap", .5 * min(1, fr / .1), "%s#%d clipped %.0f%% by %s" % (o.name, o.k, 100 * fr, oj.name),
                              ent=o.ent, insts=[k, int(j)])
        # tangent: silhouettes touch along a short edge with (almost) no overlap
        rim = ndimage.binary_dilation(c.vis[k]) & ~c.vis[k]
        for j in np.unique(c.ids[rim]):
            if j < 0 or j == k:
                continue
            oj = c.objs[j]
            if (o.ent, oj.ent) in related or bnd is oj.inst or getattr(oj.inst, "bound", None) is o.inst or oj.ent == o.ent and False:
                continue
            touch = (rim & (c.ids == j)).sum()
            ov = (m & (c.ids == j)).sum() + (c.solo[j][0] & (c.ids == k)).sum()
            if touch >= 2 and ov <= 2 and k < j:
                yield Finding("overlap", .25, "%s#%d and %s#%d are tangent" % (o.name, o.k, oj.name, oj.k), ent=o.ent, insts=[k, int(j)])
        # frame-edge tangent: an object that only grazes the frame edge
        bb = _bbox(c.vis[k])
        if bb is not None and 0 < s_all - s_in <= .04 * s_all:
            yield Finding("overlap", .2, "%s#%d grazes the frame edge" % (o.name, o.k), ent=o.ent, insts=[k])


@term("prominence", 1.5)
def t_prominence(c):
    """the first-named thing is the subject: it should not be a speck"""
    if not c.prompted:
        return
    ei = c.prompted[0]
    if c.worn_or_held(ei):
        return
    fr = c.ent_mask(ei).mean()
    want = .025 / (1 + .3 * (c.ents[ei].get("count", 1) - 1)) * c.ents[ei].get("count", 1) ** .5
    if 0 < fr < want:
        yield Finding("prominence", (want - fr) / want, "%s is a speck (%.1f%% of frame)" % (c.ents[ei]["concept"], 100 * fr),
                      hard=fr < .3 * want, ent=ei, insts=c.by_ent.get(ei, []))


@term("aesthetic", .6)
def t_aesthetic(c):
    """cheap taste: the prompted things fill a sensible share of the frame; visual mass is balanced"""
    m = np.zeros((c.n, c.n), bool)
    for ei in c.prompted:
        m |= c.ent_mask(ei)
    fr = m.mean()
    if fr < .06:
        yield Finding("aesthetic", (.06 - fr) / .06, "subjects small (%.0f%% of frame)" % (100 * fr))
    elif fr > .55:
        yield Finding("aesthetic", min(1, (fr - .55) / .3), "subjects crowd the frame (%.0f%%)" % (100 * fr))
    if m.sum() > 10:
        ys, xs = np.nonzero(m)
        cx = xs.mean() / c.n
        if abs(cx - .5) > .17:
            yield Finding("aesthetic", min(1, (abs(cx - .5) - .17) / .2), "visual mass off-centre (x=%.2f)" % cx)


def critic(ctx, terms=None):
    """-> (score: lower is better, findings). Hard findings add a large constant so any faithful candidate beats
    any unfaithful one."""
    fs = []
    wts = {}
    for name, w, fn in TERMS:
        if terms and name not in terms:
            continue
        wts[name] = w
        fs.extend(fn(ctx))
    score = sum(wts.get(f.term, 1.0) * f.sev + (4.0 if f.hard else 0.0) for f in fs)
    return score, fs


# --------------------------------------------------------------------------------------------------------------
# scene program edits applied inside plot3d (hook after layout)
def _subtree(insts, root):
    out, frontier = [root], [root]
    while frontier:
        nxt = [it for it in insts if getattr(it, "bound", None) is not None and any(it.bound is f for f in frontier) and it not in out]
        out += nxt
        frontier = nxt
    ents = {it.ent for it in out}
    # held / worn things follow their holder (single-instance holders only)
    for it in insts:
        for a in ("held_by", "worn_by"):
            hb = getattr(it, a, None)
            if hb is not None and hb in ents and sum(1 for x in insts if x.ent == hb) == 1 and it not in out:
                out.append(it)
    return out


def apply_nudges(insts, y0, R, nudges, trace):
    """nudges: {(ent, k): {"dx": fraction of width, "dd": depth factor -1..1 (+ = farther), "ds": size factor}}.
    A nudge moves the instance with everything resting on it (and what it holds / wears)."""
    for it in insts:
        nd = nudges.get((it.ent, it.k))
        if not nd or not hasattr(it, "x"):
            continue
        group = _subtree(insts, it)
        flying = getattr(it, "pose", None) == "flying"
        dx = nd.get("dx", 0) * getattr(it, "w", it.h)
        s = 1 + nd.get("dd", 0) if getattr(it, "rel", None) != "on" and not flying else 1.0
        dy = nd.get("dy", 0) * R if flying else 0.0      # flyers move up / down in the frame
        ds = nd.get("ds", 1.0)                           # size: the group scales about the instance's base point
        x0, yb = it.x, it.y
        for g in group:
            g.x = x0 + (g.x - x0) * ds / s + dx
            g.y = yb + (g.y - yb) * ds - dy
            g.h *= ds
            if hasattr(g, "w"):
                g.w *= ds
            if s != 1:
                g.y = y0 + (g.y - y0) / s
                g.h /= s
                if hasattr(g, "w"):
                    g.w /= s
        trace.append("search: nudge %s#%d dx=%.2f dy=%.2f dd=%.2f ds=%.2f (+%d attached)" % (it.concept, it.k, nd.get("dx", 0), nd.get("dy", 0), nd.get("dd", 0), ds, len(group) - 1))


# --------------------------------------------------------------------------------------------------------------
# search
from pydraw.variation import VARY_COLOR   # noqa: E402


class Searcher:
    def __init__(self, text, seed=0, variation=1.0, res=512, preview=PREVIEW):
        from pydraw.understanding import parse
        tr = []
        self.text, self.seed, self.variation, self.res, self.preview = text, seed, variation, res, preview
        from pydraw import physics as _phys
        _phys.RENDERER[0] = "3d"
        try:
            self.parsed = (parse(text, tr), tr)
        finally:
            _phys.RENDERER[0] = "pixel"
        self.evals = []
        self.timing = []

    def evaluate(self, prog):
        from . import plot3d
        t0 = time.time()
        p = dict(prog)
        p["_parsed"] = self.parsed
        im = plot3d(self.text, seed=self.seed, variation=self.variation, res=self.res, program=p,
                    exp={"preview": str(self.preview), "soft": "0"})
        b = im.info.get("buffers")
        if b is None:   # the pixel renderer took over (a concept without a 3D model): nothing to search
            return None
        ctx = Ctx(b, im.info["scene"], self.text)
        score, fs = critic(ctx)
        self.timing.append(time.time() - t0)
        r = dict(prog=prog, score=score, findings=fs, hard=sum(f.hard for f in fs), img=im, ctx=ctx)
        self.evals.append(r)
        return r

    # ---- proposals ----
    def random_program(self, rng):
        return {"vseed": rng.randrange(1 << 30), "lseed": rng.randrange(1 << 30), "sun_x": rng.choice([-.55, .55])}

    def propose(self, cur, rng):
        p = copy.deepcopy(cur["prog"])
        ctx = cur["ctx"]
        fs = [f for f in cur["findings"] if f.insts]
        r = rng.random()
        rf = [f for f in fs if f.rel]
        if rf and r < .3:
            # data-driven proposal: repair a failing relation directly (move one side to where the relation holds)
            if self._repair(p, ctx, rng.choice(rf), rng):
                return p
        if fs and r < .6:
            # critic-targeted: move one of the instances a finding blames (sideways, in depth, or smaller)
            f = rng.choice(fs)
            k = rng.choice(f.insts)
            o = ctx.objs[k]
            key = (o.ent, o.k)
            nd = dict(p.setdefault("inst", {}).get(key, {}))
            # which move depends on what the finding says: a speck grows or comes closer, an occluded / merged /
            # misplaced thing moves sideways (flyers also up / down) or in depth
            moves = {"prominence": [("ds", 3), ("dd", 2), ("dx", 1)], "aesthetic": [("ds", 2), ("dd", 1), ("dx", 2)],
                     "relation": [("dx", 3), ("dy", 2), ("dd", 2), ("ds", 1)]}.get(f.term, [("dx", 4), ("dd", 2), ("dy", 1), ("ds", 1)])
            flying = getattr(o.inst, "pose", None) == "flying"
            moves = [(m, w) for m, w in moves if (m != "dy" or flying) and (m != "dd" or not flying)]
            mv = rng.choices([m for m, _ in moves], [w for _, w in moves])[0]
            if mv == "dy":
                nd["dy"] = float(np.clip(nd.get("dy", 0) + rng.uniform(-.12, .12), -.3, .3))
            elif mv == "dx":
                nd["dx"] = float(np.clip(nd.get("dx", 0) + rng.choice([-1, 1]) * rng.uniform(.2, .7), -1.5, 1.5))
            elif mv == "dd":
                closer = f.term in ("prominence",)
                nd["dd"] = float(np.clip(nd.get("dd", 0) + rng.uniform(-.3, .05 if closer else .25), -.6, .8))
            else:
                up = f.term in ("prominence", "presence")
                nd["ds"] = float(np.clip(nd.get("ds", 1) * rng.uniform(.95 if up else .75, 1.35 if up else 1.1), .55, 1.6))
            p["inst"][key] = nd
            if f.term == "colour" and rng.random() < .5:
                self._recolour(p, ctx, rng)
            if f.term == "figure_ground" and ctx.b["studio"] and rng.random() < .5:
                self._backdrop(p, rng)
        elif r < .7:
            p["lseed"] = rng.randrange(1 << 30)    # new layout draw (positions, size jitter, yaws)
        elif r < .78:
            p["vseed"] = rng.randrange(1 << 30)    # new variation draw (variants, setting, framing, mood)
        elif r < .86:
            p["sun_x"] = -p.get("sun_x", .55)
            p["sun_y"] = rng.uniform(.4, .75)
        elif r < .93 and ctx.b["studio"]:
            self._backdrop(p, rng)
        elif not self._recolour(p, ctx, rng):
            ks = list(range(len(ctx.objs)))
            if ks:
                o = ctx.objs[rng.choice(ks)]
                p.setdefault("yaw", {})[(o.ent, o.k)] = rng.uniform(-.5, .5)
        return p

    def _repair(self, p, ctx, f, rng):
        s_, rel, o_ = f.rel
        ks, ko = ctx.by_ent.get(s_, []), ctx.by_ent.get(o_, [])
        if not ks or not ko:
            return False
        A, B = ctx.objs[rng.choice(ks)], ctx.objs[ko[0]]
        grpA = _subtree(ctx.b["insts"], A.inst)
        mover, other, sign = (A, B, 1) if B.inst not in grpA else (B, A, -1)   # move the side that doesn't carry the other
        target = {"under": 1.0, "next_to": 1.0, "behind": 1.15, "in_front_of": .87, "on": 1.0}.get(rel)
        nd = dict(p.setdefault("inst", {}).get((mover.ent, mover.k), {}))
        if rel in ("left_of", "right_of"):
            sgn = (-1 if rel == "left_of" else 1) * sign
            want_x = other.inst.x + sgn * (other.inst.w + mover.inst.w) * .55
            nd["dx"] = float(np.clip(nd.get("dx", 0) + (want_x - mover.inst.x) / max(mover.inst.w, 1), -3, 3))
        elif rel in ("above", "below") and getattr(mover.inst, "pose", None) == "flying":
            nd["dy"] = float(np.clip(nd.get("dy", 0) + sign * (1 if rel == "above" else -1) * rng.uniform(.04, .12), -.4, .4))
        elif target is None or getattr(mover.inst, "rel", None) == "on" or getattr(mover.inst, "pose", None) == "flying":
            return False
        else:
            if sign < 0:
                target = 1 / target
            # depth: scale the mover's layout depth so its Z becomes target x the other's Z; x: line up (with an
            # offset for behind / in front so the far one still shows)
            ratio = other.base[2] * target / max(mover.base[2], 1e-6)
            nd["dd"] = float(np.clip((1 + nd.get("dd", 0)) * ratio * rng.uniform(.95, 1.05) - 1, -.8, 2.0))
            off = rng.uniform(-.45, .45) * other.inst.w if rel in ("behind", "in_front_of") else 0.0
            if rel in ("under", "behind", "in_front_of", "on"):
                nd["dx"] = float(np.clip(nd.get("dx", 0) + (other.inst.x + off - mover.inst.x) / max(mover.inst.w, 1), -3, 3))
        p["inst"][(mover.ent, mover.k)] = nd
        return True

    def _backdrop(self, p, rng):
        from . import BACKDROPS, TABLE_WALLS
        p["backdrop"] = rng.choice(TABLE_WALLS if self.parsed[0].get("place") == "table" else BACKDROPS)

    def _recolour(self, p, ctx, rng):
        free = [ei for ei, e in enumerate(ctx.ents) if e["concept"] in VARY_COLOR and not (e.get("color") and e.get("color_explicit", True)) and ei in ctx.prompted]
        if not free:
            return False
        ei = rng.choice(free)
        p.setdefault("colors", {})[ei] = rng.choice(VARY_COLOR[ctx.ents[ei]["concept"]])
        return True

    def run(self, budget=6.0, restarts=.25, temp=1.0, rng=None, log=None, evals=None):
        """budget: wall-clock seconds; evals: or a fixed number of previews (reproducible on a busy machine)"""
        rng = rng or random.Random(self.seed * 1009 + 7)
        t0 = time.time()
        base = self.evaluate({})
        if base is None:
            return None, None
        best = cur = base
        n = 0
        while (n < evals) if evals else (time.time() - t0 < budget):
            if best["score"] < .05:
                break
            frac = n / evals if evals else (time.time() - t0) / budget
            if frac < restarts:
                cand = self.evaluate(self.random_program(rng))
            else:
                cand = self.evaluate(dict(self.propose(cur, rng)))
            n += 1
            T = temp * max(.05, 1 - frac)
            if cand["score"] <= cur["score"] or rng.random() < math.exp(-(cand["score"] - cur["score"]) / T):
                cur = cand
            if cand["score"] < best["score"]:
                best = cand
                if frac >= restarts:
                    cur = cand
            if frac >= restarts and cur is not best and rng.random() < .15:
                cur = best   # occasional return to the best (keeps the chain from wandering off)
            if log:
                log("%5.2fs eval %d score %.2f (best %.2f)" % (time.time() - t0, n, cand["score"], best["score"]))
        # release image refs except base/best
        self.evals = [base, best]
        return base, best


def search_plot3d(text, seed=0, size=512, res=None, variation=1.0, ss=None, return_trace=False, budget=6.0, evals=None):
    from . import plot3d
    t0 = time.time()
    S = Searcher(text, seed=seed, variation=variation, res=res or 512)
    base, best = S.run(budget=budget, evals=evals)
    if best is None:
        return plot3d(text, seed=seed, size=size, res=res, variation=variation, ss=ss, return_trace=return_trace)
    prog = dict(best["prog"])
    prog["_parsed"] = S.parsed
    im = plot3d(text, seed=seed, size=size, res=res, variation=variation, ss=ss, program=prog)
    tr = im.info["trace"]
    tr.append("search: %d previews in %.1fs (%.2fs each); critic %.2f -> %.2f, hard %d -> %d; program %s" % (
        len(S.timing), sum(S.timing), np.mean(S.timing), base["score"], best["score"], base["hard"], best["hard"],
        {k: v for k, v in best["prog"].items()}))
    for f in best["findings"]:
        tr.append("search: remaining %r" % f)
    im.info["search"] = dict(base_score=base["score"], best_score=best["score"], base_findings=base["findings"],
                             best_findings=best["findings"], program=best["prog"], previews=len(S.timing), secs=time.time() - t0)
    return (im, tr) if return_trace else im
