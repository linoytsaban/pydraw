"""Plant families: trees, shrubs, flowers, grasses, rosettes (palms' crowns, ferns, agaves), cacti, vines, mushrooms.

tree     : any tree. crown shape enum (round / oval / columnar / spreading / umbrella / weeping / conifer / spire /
           palm / bare / bottle) + trunk height, crown width, leaf / bark colours, fruit or bark marks.
shrub    : a ground-hugging mound of leaf clumps (bush, hedge, bramble), optional berries / flowers dotted on it.
flower   : stem(s) + leaves + a bloom. bloom enum (ray / cup / ball / trumpet / spike / puff / star / none), petal
           count, length, width, shape, centre colour, number of stems (1 = single bloom, 3-7 = a cluster).
grass    : a tuft of strap blades with an optional seed head (plume / ear / cattail / tassel), or segmented culms
           (bamboo, sugar cane, maize).
rosette  : leaves radiating from one point (fern, agave, aloe, echeveria, hosta, banana plant, cycad), optionally on
           a trunk (tree fern) or in a pot.
cactus   : columnar with arms (saguaro), barrel, paddles (prickly pear), ribbed with spines texture, optional flower.
vine     : a climbing stem spiralling up a stake with heart / lobed leaves and optional fruit clusters.
mushroom : stem + cap (dome / flat / cone / bell / funnel / shelf / ball / morel), gills, spots, single or a cluster.

All geometry is vectorised numpy over (points x primitives); a tree is ~5 parts, not hundreds of leaf spheres.
"""
import math
import zlib
import numpy as np
from . import family, taxon
from ..models import Part, V, darker
from .. import sdf as S


# ---------------------------------------------------------------- helpers (shared by plants_produce / nature)
def lighter(c, k):
    return tuple(min(255, v + (255 - v) * k) for v in c)


def mix(a, b, t):
    return tuple(int(x * (1 - t) + y * t) for x, y in zip(a, b))


def rng_for(P, inst=None, salt=0):
    w = P.get("_word") or "plant"
    k = getattr(inst, "k", 0) if inst is not None else 0
    return np.random.default_rng(zlib.crc32(w.encode()) * 31 + 7919 * int(k or 0) + salt)


def bounded(fn, c, r):
    """evaluate fn only near its bounding sphere; outside return the (under-estimating) bound distance"""
    c = np.asarray(c, float)

    def f(p):
        db = S.length(p - c) - r
        m = db < .04
        if not m.any():
            return db
        out = db.copy()
        out[m] = fn(p[m])
        return out
    return f


def softmin_rows(d, k):
    """smooth minimum over axis 1 of an (N, M) array (log-sum-exp)"""
    if d.shape[1] == 1:
        return d[:, 0]
    m = d.min(1)
    if k <= 0:
        return m
    return m - k * np.log(np.exp(-(d - m[:, None]) / k).sum(1))


def segs(p, A, B, ra, rb, k=0.0):
    """union of tapered capsules A[i]->B[i] (radii ra[i] at A, rb[i] at B); vectorised over segments"""
    A, B = np.asarray(A, float), np.asarray(B, float)
    ra, rb = np.broadcast_to(np.asarray(ra, float), (len(A),)), np.broadcast_to(np.asarray(rb, float), (len(A),))
    pa = p[:, None, :] - A[None]
    ba = B - A
    h = np.clip(np.einsum("nmk,mk->nm", pa, ba) / np.maximum((ba * ba).sum(-1), 1e-9), 0, 1)
    q = pa - h[..., None] * ba
    d = np.sqrt(np.einsum("nmk,nmk->nm", q, q)) - (ra + (rb - ra) * h)
    return softmin_rows(d, k) * .95


def blobs(p, C, R, k=0.0):
    C = np.asarray(C, float)
    R = np.broadcast_to(np.asarray(R, float), (len(C),))
    q = p[:, None, :] - C[None]
    d = np.sqrt(np.einsum("nmk,nmk->nm", q, q)) - R
    return softmin_rows(d, k)


def ellipsoids(p, C, R):
    """union of axis-aligned ellipsoids C[i] radii R[i]"""
    C, R = np.asarray(C, float), np.asarray(R, float)
    q = (p[:, None, :] - C[None]) / R[None]
    k0 = np.sqrt(np.einsum("nmk,nmk->nm", q, q))
    q2 = q / R[None]
    k1 = np.sqrt(np.einsum("nmk,nmk->nm", q2, q2))
    return (k0 * (k0 - 1) / np.maximum(k1, 1e-6)).min(1)


def frame(u, up=(0, 1, 0)):
    """orthonormal (U, Vside, N) for a blade pointing along u, its face normal N as close to `up` as possible"""
    u = np.asarray(u, float)
    u = u / np.linalg.norm(u)
    up = np.asarray(up, float)
    v = np.cross(up, u)
    if np.linalg.norm(v) < 1e-4:
        v = np.cross((1, 0, 0), u)
    v = v / np.linalg.norm(v)
    n = np.cross(u, v)
    return u, v, n


def _prof(t, shape):
    if shape == "oval":
        return np.sqrt(np.clip(4 * t * (1 - t), 0, 1))
    if shape == "round":      # obovate petal: wide near the tip
        return np.clip(1.25 * t ** .45 * np.sqrt(np.clip(1 - t ** 3, 0, 1)), 0, 1)
    if shape == "strap":      # grass / iris / long strap leaf
        return np.sqrt(np.clip(t * 12, 0, 1)) * np.clip((1 - t) * 3, 0, 1) ** .7
    if shape == "needle":     # pointed: widest at the base
        return np.clip(t * 10, 0, 1) * (1 - t) ** .9
    if shape == "heart":
        return np.clip(1.2 * np.sqrt(np.clip(t * 2.5, 0, 1)) * (1 - t) ** .75, 0, 1)
    # lance: widest a third of the way up
    return np.clip(1.5 * np.sqrt(np.clip(t * 3, 0, 1)) * (1 - t) ** .9, 0, 1) * .85


def blades(p, O, U, Vs, N, L, W, bend=0.0, th=.012, shape="lance", serr=0.0, nser=12, fold=0.0):
    """union of curved leaf blades (petals, grass, fronds, sepals). Blade i starts at O[i], runs along U[i] for L[i],
    is W[i] wide (half-width) across Vs[i] and bends by bend[i]*L at the tip along -N[i] (droop). serr>0 cuts it into
    pinnate leaflets (fern / palm fronds); fold lifts the edges (a V-section like grass or agave)."""
    O, U, Vs, N = (np.asarray(a, float) for a in (O, U, Vs, N))
    M = len(O)
    L = np.broadcast_to(np.asarray(L, float), (M,))
    W = np.broadcast_to(np.asarray(W, float), (M,))
    bend = np.broadcast_to(np.asarray(bend, float), (M,))
    q = p[:, None, :] - O[None]
    u = np.einsum("nmk,mk->nm", q, U)
    v = np.einsum("nmk,mk->nm", q, Vs)
    n = np.einsum("nmk,mk->nm", q, N)
    t = np.clip(u / L, 0, 1)
    n = n + bend * L * t * t - fold * np.abs(v)
    w = W * _prof(t, shape)
    if serr > 0:
        # rule: pinnate leaves are a row of leaflets: modulate the width along the midrib
        w = w * ((1 - serr) + serr * np.abs(np.sin(np.pi * t * nser)) ** .6)
    dv = np.abs(v) - w
    du = np.maximum(-u, u - L)
    d2 = np.maximum(dv, du)
    # the midrib stays (thin strip) so leaflets are connected
    d = np.maximum(d2, np.abs(n) - th)
    slope = 1 + 2 * float(np.abs(bend).max())
    return d.min(1) * (.55 / slope)


def bfn(O, U, Vs, N, L, W, bend=0.0, **kw):
    """a blades() closure with its arrays frozen now (safe against later reassignment of the caller's lists)"""
    O, U, Vs, N, L, W, bend = (np.array(a, float) for a in (O, U, Vs, N, L, W, bend))
    return lambda p: blades(p, O, U, Vs, N, L, W, bend, **kw)


def lathe_mono(p, prof):
    """exact SDF of a solid of revolution whose profile [(r, y), ...] has strictly increasing y and r=0 at both ends;
    vectorised over segments (fast for 40+ points, unlike a per-vertex loop)"""
    pr = np.asarray(prof, float)
    r = np.sqrt(p[:, 0] ** 2 + p[:, 2] ** 2)
    y = p[:, 1]
    A, B = pr[:-1], pr[1:]
    ba = B - A
    pa_r = r[:, None] - A[None, :, 0]
    pa_y = y[:, None] - A[None, :, 1]
    h = np.clip((pa_r * ba[:, 0] + pa_y * ba[:, 1]) / np.maximum((ba * ba).sum(1), 1e-12), 0, 1)
    dr, dy = pa_r - h * ba[:, 0], pa_y - h * ba[:, 1]
    d = np.sqrt((dr * dr + dy * dy).min(1))
    inside = (y > pr[0, 1]) & (y < pr[-1, 1]) & (r < np.interp(y, pr[:, 1], pr[:, 0]))
    return np.where(inside, -d, d)


def smooth_prof(prof, it=2):
    """Chaikin-smooth a lathe profile (keeps both end points) so lathed shapes are round, not faceted"""
    pts = [tuple(map(float, q)) for q in prof]
    for _ in range(it):
        out = [pts[0]]
        for a, b in zip(pts[:-1], pts[1:]):
            out += [(a[0] * .75 + b[0] * .25, a[1] * .75 + b[1] * .25), (a[0] * .25 + b[0] * .75, a[1] * .25 + b[1] * .75)]
        out.append(pts[-1])
        pts = out
    return pts


def pot(cx=0.0, h=.22, r=.2, y0=0.0):
    """terracotta flower pot (bottom at y0), returns (pot fn, soil fn, top y)"""
    prof = ((r * .72, y0), (r * .78, y0 + .01), (r, y0 + h * .82), (r * 1.1, y0 + h * .84), (r * 1.1, y0 + h), (r * .98, y0 + h))
    def f(p):
        q = p - V(cx, 0, 0)
        d = S.lathe(q, prof)
        return np.maximum(d, -S.cylinder(q, V(0, y0 + h, 0), r * .9, h * .1))
    soil = lambda p: S.cylinder(p - V(cx, 0, 0), V(0, y0 + h * .92, 0), r * .92, h * .03)
    return f, soil, y0 + h * .95


BARK = (105, 78, 55)
LEAF = (62, 120, 48)


# ---------------------------------------------------------------- tree
def _tree_aspect(P):
    return {"columnar": .45, "spire": .32, "conifer": .55, "palm": .9, "umbrella": 1.5, "bottle": 1.0}.get(P.shape, P.crown_w) \
        if P.shape not in ("round", "oval", "spreading", "weeping", "bare") else P.crown_w


@family("tree", aspect=_tree_aspect, shape="round", trunk=.36, trunk_r=.045, crown_w=.8, lumps=7, leaf=None,
        bark=None, marks=None, fruit=None, fruit_n=14, tiers=6, fronds=9, lean=.12, density=1.0, flowers=None)
def f_tree(P, col, inst=None):
    """A tree: trunk + limbs (tapered capsules) + a crown of a few noisy leaf masses whose envelope is set by `shape`."""
    rng = rng_for(P, inst)
    leaf = col or P.leaf or LEAF
    bark = P.bark or BARK
    shape = P.shape
    if shape in ("conifer", "spire"):
        return _conifer(P, leaf, bark, rng)
    if shape == "palm":
        return _palm(P, leaf, bark, rng)
    W = _tree_aspect(P)
    th = P.trunk
    parts = []
    # ---- skeleton: trunk + limbs
    A, B, RA, RB = [], [], [], []
    tr = P.trunk_r
    lean = (rng.random() - .5) * .06
    top = np.array([lean, th + .06, 0.0])
    if shape == "bottle":
        # rule: a baobab is a huge bottle trunk with a few stubby limbs and a thin crown on top
        prof = ((.24, 0), (.27, .05), (.26, .3), (.2, .55), (.12, .68), (.09, .72))
        tpf = lambda p: S.lathe(p, prof) - .012 * (S.noise3(p * np.array([30, 3, 30])) - .5)
        parts.append(Part(tpf, bark, spec=.1, rough=.85, tex="bark"))
        tips = []
        for i in range(6):
            a = i * 2 * math.pi / 6 + rng.random() * .5
            e = np.array([math.cos(a) * (.32 + .12 * rng.random()), .78 + .1 * rng.random(), math.sin(a) * .25])
            A.append((0, .66, 0)); B.append(e); RA.append(.06); RB.append(.025)
            tips.append(e)
        crownC = [t + np.array([0, .05, 0]) for t in tips]
        crownR = [.11] * len(tips)
    else:
        A.append((0, 0, 0)); B.append(top); RA.append(tr * 1.25); RB.append(tr * .8)
        nl = {"umbrella": 3, "spreading": 5, "bare": 5}.get(shape, 4)
        cy = th + (1 - th) * .5
        ch = (1 - th) * .5
        cw = W * .5
        if shape == "umbrella":
            cy, ch = .8, .2
        crownC, crownR = [], []
        tips = []
        for i in range(nl):
            a = i * 2 * math.pi / nl + rng.random() * .8
            sp = {"umbrella": .9, "spreading": .75, "columnar": .3, "oval": .45, "weeping": .55}.get(shape, .55)
            up = {"umbrella": .9, "columnar": 1.0}.get(shape, .8)
            e = top + np.array([math.cos(a) * cw * sp, (cy + ch * .3 - top[1]) * up * (.75 + .3 * rng.random()), math.sin(a) * cw * sp * .7])
            A.append(top); B.append(e); RA.append(tr * .75); RB.append(tr * .35)
            tips.append(e)
        if shape == "bare":
            # rule: a bare winter tree shows its branching: two more forks per limb, thinner each time
            lv = list(zip(B[1:], [b - top for b in B[1:]], RB[1:]))
            for _ in range(2):
                nxt = []
                for s, dvec, r in lv:
                    for sg in (-1, 1):
                        ax = rng.normal(size=3) * .35
                        dn = dvec / (np.linalg.norm(dvec) + 1e-9)
                        nd = dn + np.cross(dn, (0, 0, 1)) * .55 * sg + ax
                        nd[1] = abs(nd[1]) + .3
                        nd = nd / np.linalg.norm(nd) * np.linalg.norm(dvec) * .62
                        e = s + nd
                        A.append(s); B.append(e); RA.append(r); RB.append(r * .55)
                        nxt.append((e, nd, r * .55))
                lv = nxt
        else:
            # rule: the crown is a few big leaf masses around the limb tips plus a core, inside the shape's envelope
            crownC.append((top[0], cy, 0)); crownR.append(min(cw, ch) * .85)
            nb = P.lumps
            for i in range(nb):
                a = i * 2.39996 + rng.random() * .3
                yy = (rng.random() * 1.4 - .55)
                rr = math.sqrt(max(0.05, 1 - yy * yy))
                c = (top[0] + math.cos(a) * cw * .55 * rr, cy + yy * ch * .55, math.sin(a) * cw * .45 * rr)
                crownC.append(c)
                crownR.append(min(cw, ch) * (.5 + .12 * rng.random()))
    A, B, RA, RB = (np.array(x, float) for x in (A, B, RA, RB))
    parts.append(Part(lambda p: segs(p, A, B, RA, RB, k=.02), bark, k=.0, spec=.1, rough=.85, tex="bark"))
    if P.marks:
        # rule: birch bark: white with short dark horizontal dashes
        mk = []
        for i in range(10):
            y = .05 + rng.random() * (th - .02)
            a = rng.random() * math.pi + math.pi
            r = tr * (1.25 - .45 * y / (th + .06))
            mk.append((math.cos(a) * r * .95 + lean * y / th, y, math.sin(a) * r * .95))
        MK = np.array(mk)
        RR = np.tile([tr * .55, .012, tr * .5], (len(MK), 1))
        parts.append(Part(lambda p: ellipsoids(p, MK, RR), P.marks, rough=.8))
    if shape == "bare" or not crownC:
        return parts
    C, R = np.array(crownC, float), np.array(crownR, float)
    sc = {"spreading": np.array([1, .8, 1]), "umbrella": np.array([1.15, .55, 1]), "columnar": np.array([1, 1.4, 1])}.get(shape, np.array([1, 1, 1.0]))
    dens = P.density

    def crown(p):
        q = p.copy()
        q = (q - C.mean(0)) / sc + C.mean(0) if shape in ("spreading", "umbrella", "columnar") else q
        d = blobs(q, C, R, k=.06) * sc.min()
        # rule: leafy crowns are lumpy at two scales (leaf clusters, then leaves), never smooth spheres
        d = d + .055 * (S.fbm(p * 7, 2) - .5) + .02 * (S.noise3(p * 26) - .5) * dens
        return d * .75
    if shape == "weeping":
        # rule: a weeping willow's crown pours down to the ground in long hanging strands
        base_c = crown

        cc = C.mean(0)
        HA, HB, HM = [], [], []
        for i in range(18):
            a = i * 2 * math.pi / 18 + rng.random() * .2
            rr = W * .42 * (.85 + .2 * rng.random())
            st = cc + np.array([math.cos(a) * rr * .8, ch * .3, math.sin(a) * rr * .7])
            mid = cc + np.array([math.cos(a) * rr * 1.08, -ch * .5, math.sin(a) * rr * .9])
            en = np.array([cc[0] + math.cos(a) * rr * 1.12, .06 + .25 * rng.random(), cc[2] + math.sin(a) * rr * .92])
            HA += [st, mid]; HB += [mid, en]
        HA, HB = np.array(HA), np.array(HB)

        def crown(p):
            d = base_c(p)
            # rule: hanging leafy strands: tapered capsules from the crown rim down toward the ground
            st = segs(p, HA, HB, .05, .03, k=.03) + .02 * (S.noise3(p * np.array([30, 6, 30])) - .5)
            return np.minimum(d, st * .8)
    bc = C.mean(0)
    brad = float(np.max(np.linalg.norm(C - bc, axis=1) + R) * sc.max() + .12)
    if shape == "weeping":
        brad = max(brad, 1.1)
    parts.append(Part(bounded(crown, bc, brad), leaf, k=.03, spec=.08, rough=.9, tex="leaves"))
    if P.fruit or P.flowers:
        # rule: fruit / blossom dots sit on the crown surface, mostly on the side facing the viewer
        fc = []
        for i in range(P.fruit_n):
            j = rng.integers(len(C))
            dvec = rng.normal(size=3)
            dvec[2] = -abs(dvec[2]) - .3
            dvec /= np.linalg.norm(dvec)
            fc.append(C[j] + dvec * sc * (R[j] + .03))
        FC = np.array(fc)
        fr = .042 if P.fruit else .03
        parts.append(Part(lambda p: blobs(p, FC, fr), P.fruit or P.flowers, spec=.5 if P.fruit else .1, rough=.3 if P.fruit else .8))
    return parts


def _conifer(P, leaf, bark, rng):
    th = .1 if P.shape == "conifer" else .05
    if P.shape == "spire":
        # rule: cypress / juniper: a narrow flame-shaped column
        prof = [(.0, th), (.13, th + .05), (.16, .3), (.15, .55), (.1, .8), (.02, 1.0)]
    else:
        # rule: spruce / fir silhouette: stacked drooping tiers (a zigzag lathe profile), narrowing to a spike
        n = P.tiers
        prof = [(0.0, th), (.26, th)]
        for i in range(n):
            y0 = th + (1 - th - .06) * i / n
            y1 = th + (1 - th - .06) * (i + 1) / n
            r0 = .27 * (1 - i / n) + .03
            r1 = .27 * (1 - (i + 1) / n) + .03
            prof += [(r0, y0 + .015), (r1 * .55, y1 - .01), (r1, y1 - .005)] if i < n - 1 else [(r0, y0 + .015), (.0, 1.0)]
    prof = [(r * P.crown_w / .55, y) for r, y in prof]

    def needles(p):
        d = S.lathe(p, prof)
        ang = np.arctan2(p[:, 2], p[:, 0])
        tuft = .5 + .5 * np.sin(ang * 9 + p[:, 1] * 20)
        return (d + .03 * (S.fbm(p * 9, 2) - .5) + .012 * tuft + .012 * (S.noise3(p * 40) - .5)) * .7
    return [Part(lambda p: S.cylinder(p, V(0, .08, 0), .045, .08), bark, rough=.85, tex="bark"),
            Part(needles, leaf, spec=.05, rough=.9, tex="leaves")]


def _palm(P, leaf, bark, rng):
    n = 7
    lean = P.lean
    pts = [np.array([lean * (i / n) ** 2 * 1.6, .78 * i / n, 0.0]) for i in range(n + 1)]
    A, B = np.array(pts[:-1]), np.array(pts[1:])
    RA = np.linspace(.05, .035, n)
    RB = RA - .002
    top = pts[-1]

    def trunk(p):
        d = segs(p, A, B, RA, RB)
        # rule: a palm trunk is ringed with old leaf scars
        return d + .006 * np.abs(np.sin(p[:, 1] * 70))
    O, U, Vs, N, L, Wd, bd = [], [], [], [], [], [], []
    for i in range(P.fronds):
        a = i * 2 * math.pi / P.fronds + rng.random() * .4
        el = .55 + .35 * rng.random() if i % 2 else .1 + .3 * rng.random()
        u, v, nn = frame((math.cos(a) * math.cos(el), math.sin(el), math.sin(a) * math.cos(el)))
        O.append(top); U.append(u); Vs.append(v); N.append(nn); L.append(.42 + .08 * rng.random()); Wd.append(.075); bd.append(.55 + .3 * rng.random())
    O, U, Vs, N = (np.array(x) for x in (O, U, Vs, N))
    L, Wd, bd = np.array(L), np.array(Wd), np.array(bd)
    fr = bfn(O, U, Vs, N, L, Wd, bd, th=.01, shape="lance", serr=.65, nser=16)
    parts = [Part(trunk, bark, rough=.85, tex="bark"),
             Part(bounded(fr, top, .55), leaf, spec=.1, rough=.8, tex="leaves")]
    if P.fruit:
        cc = np.array([top + np.array([math.cos(a) * .045, -.05 - .02 * (i % 2), math.sin(a) * .045 - .01]) for i, a in enumerate(np.linspace(0, 6, 5))])
        parts.append(Part(lambda p: blobs(p, cc, .032), P.fruit, spec=.3, rough=.6))
    return parts


# ---------------------------------------------------------------- shrub
@family("shrub", aspect=lambda P: P.w, w=1.4, shape="mound", lumps=6, leaf=None, berries=None, berry_n=14, berry_r=.035,
        stems=0, thorny=0)
def f_shrub(P, col, inst=None):
    """A bush: overlapping leaf clumps on the ground (mound), a clipped box (hedge), or an open spray of stems."""
    rng = rng_for(P, inst)
    leaf = col or P.leaf or LEAF
    w = P.w
    parts = []
    if P.shape == "hedge":
        def body(p):
            d = S.rbox(p, V(0, .5, 0), (w / 2, .5, .3), .12)
            return (d + .03 * (S.fbm(p * 8, 2) - .5) + .012 * (S.noise3(p * 30) - .5)) * .75
        parts.append(Part(body, leaf, spec=.05, rough=.9, tex="leaves"))
        surf = lambda: np.array([rng.uniform(-w / 2 + .05, w / 2 - .05), rng.uniform(.15, .95), -.31])
    else:
        C, R = [], []
        for i in range(P.lumps):
            x = (i / max(1, P.lumps - 1) - .5) * (w - .5) + rng.normal() * .04
            y = .32 + .12 * rng.random() + (.22 if abs(x) < w * .2 else 0)
            C.append((x, y, rng.normal() * .1)); R.append(.3 + .06 * rng.random())
        C.append((0, .55, 0)); R.append(.38)
        C, R = np.array(C), np.array(R)
        sq = 1.0 if P.shape == "mound" else .8

        def body(p):
            d = blobs(p, C, R, k=.08)
            d = np.maximum(d, -p[:, 1])
            return (d + .05 * (S.fbm(p * 6, 2) - .5) + .02 * (S.noise3(p * 24) - .5)) * .72
        parts.append(Part(body, leaf, spec=.05, rough=.9, tex="leaves"))
        if P.stems or P.shape == "spray":
            sA = np.array([(rng.normal() * .1, 0, 0) for _ in range(5)])
            sB = np.array([(rng.normal() * w * .25, .35 + rng.random() * .3, rng.normal() * .1) for _ in range(5)])
            parts.insert(0, Part(lambda p: segs(p, sA, sB, .025, .012), BARK, rough=.8, tex="bark"))

        def surf():
            j = rng.integers(len(C))
            dv = rng.normal(size=3)
            dv[2] = -abs(dv[2]) - .4
            dv[1] = abs(dv[1]) * .6
            dv /= np.linalg.norm(dv)
            return C[j] + dv * (R[j] + .04)
    if P.berries:
        BC = np.array([surf() for _ in range(P.berry_n)])
        BC[:, 1] = np.maximum(BC[:, 1], .1)
        parts.append(Part(lambda p: blobs(p, BC, P.berry_r), P.berries, spec=.6, rough=.25))
    return parts


# ---------------------------------------------------------------- taxonomy: trees & shrubs
taxon("plant.n.02", family="shrub", height=.8, animal=False, setting="garden", color=LEAF)
taxon("vascular_plant.n.01", family="shrub", height=.8)
taxon("woody_plant.n.01", family="shrub", height=1.5)
taxon("tree.n.01", family="tree", height=8.0, setting="field", shape="round", color=LEAF)
taxon("angiospermous_tree.n.01", family="tree", shape="round")
taxon("gymnospermous_tree.n.01", "conifer.n.01", family="tree", shape="conifer", color=(40, 95, 55), height=12.0, setting="forest")
taxon("pine.n.01", shape="conifer", tiers=4, crown_w=.6, color=(55, 105, 55))
taxon("cypress.n.02", "juniper.n.01", "cedar.n.01", "arborvitae.n.01", "juniper.n.02", shape="spire", color=(45, 90, 50))
taxon("cedar.n.01", shape="conifer", tiers=5, crown_w=.8)
taxon("yew.n.02", shape="oval", crown_w=.7, color=(40, 80, 45))
taxon("larch.n.02", "fir.n.02", "spruce.n.02", "hemlock.n.04", shape="conifer", tiers=7)
taxon("palm.n.03", family="tree", shape="palm", color=(70, 140, 60), bark=(140, 115, 85), height=10.0, setting="beach")
taxon("coconut.n.03", fruit=(110, 80, 40))
taxon("date_palm.n.01", fruit=(150, 80, 30))
taxon("willow.n.01", shape="weeping", crown_w=1.1, trunk=.3, color=(120, 160, 70))
taxon("birch.n.02", shape="oval", crown_w=.6, bark=(235, 232, 222), marks=(40, 38, 35), trunk=.4, trunk_r=.035, color=(110, 160, 60))
taxon("aspen.n.01", shape="oval", crown_w=.6, bark=(225, 225, 210), marks=(50, 50, 45), trunk=.4, trunk_r=.035, color=(140, 170, 60))
taxon("baobab.n.01", shape="bottle", bark=(120, 100, 82), color=(90, 140, 60), height=20.0, setting="desert")
taxon("acacia.n.01", "mimosa.n.02", shape="umbrella", trunk=.55, color=(95, 130, 55), bark=(95, 75, 55), setting="desert")
taxon("oak.n.02", shape="spreading", crown_w=1.2, trunk=.3, trunk_r=.06, lumps=9, color=(65, 115, 45))
taxon("maple.n.02", shape="round", crown_w=.95, color=(80, 140, 55), natural_colors={"red": (195, 55, 35), "orange": (225, 115, 35)})
taxon("poplar.n.02", "lombardy_poplar.n.01", shape="columnar", trunk=.12, color=(90, 150, 60))
taxon("elm.n.01", shape="round", crown_w=1.0, trunk=.4)
taxon("beech.n.01", "chestnut.n.02", "sycamore.n.01", "plane_tree.n.01", "sycamore.n.02", "sycamore.n.03", "linden.n.02", shape="round", crown_w=1.05, trunk=.32)
# rule: a fruit tree's one-word name ("a peach", "a plum") means its fruit: fruit_tree -> the fruit family (plants_produce);
# only the explicit "X tree" lemmas draw the tree
taxon("apple_tree.n.01", family="tree", shape="round", crown_w=.9, trunk=.4, fruit=(205, 40, 35), height=4.0, setting="field",
      color=LEAF)
taxon("cherry.n.02", fruit=None, flowers=(250, 190, 210), color=(245, 185, 205), fruit_n=26)
taxon("magnolia.n.02", "dogwood.n.01", "redbud.n.01", color=(80, 140, 55), flowers=(250, 220, 230), fruit_n=20)
taxon("jacaranda.n.01", color=(150, 115, 200))
taxon("eucalyptus.n.02", "eucalyptus.n.01", shape="oval", crown_w=.7, trunk=.5, bark=(200, 190, 170), color=(110, 150, 110))
taxon("mangrove.n.01", shape="round", trunk=.3)
taxon("sequoia.n.01", "redwood.n.02", shape="conifer", tiers=8, crown_w=.45, bark=(150, 70, 45), height=40.0)
taxon("tree", family="tree")
taxon("shrub.n.01", family="shrub", height=1.2, setting="garden", shape="mound")
taxon("hedge.n.01", family="shrub", shape="hedge", w=2.2, height=1.5)
taxon("bramble.n.01", family="shrub", shape="spray", berries=(60, 25, 50), color=(70, 120, 45), height=1.2)
taxon("holly.n.01", family="shrub", berries=(200, 25, 25), color=(30, 90, 40))
taxon("boxwood.n.02", "privet.n.01", family="shrub", shape="hedge", w=1.6)
taxon("rhododendron.n.01", "azalea.n.01", "hydrangea.n.01", "lilac.n.01", "oleander.n.01", "hibiscus.n.01", "camellia.n.01",
      "bougainvillea.n.01", "gardenia.n.01", "forsythia.n.01", family="shrub", berries=(230, 120, 190), berry_n=22, berry_r=.06)
taxon("lilac.n.01", berries=(185, 150, 215))
taxon("hydrangea.n.01", berries=(140, 160, 230), berry_r=.09, berry_n=10)
taxon("forsythia.n.01", berries=(245, 210, 50), berry_r=.04, berry_n=30)
taxon("gardenia.n.01", "camellia.n.01", berries=(250, 248, 240))
taxon("bougainvillea.n.01", berries=(215, 50, 150))
taxon("hibiscus.n.01", berries=(225, 50, 70), berry_r=.07)


# ---------------------------------------------------------------- flower
def _flower_aspect(P):
    return .62 if P.stems <= 1 else .95


def _basis(nrm):
    nrm = np.asarray(nrm, float)
    nrm = nrm / np.linalg.norm(nrm)
    e1 = np.cross((0, 0, 1.0), nrm) if abs(nrm[2]) < .9 else np.cross((0, 1.0, 0), nrm)
    e1 = e1 / np.linalg.norm(e1)
    e2 = np.cross(nrm, e1)
    return nrm, e1, e2


@family("flower", aspect=_flower_aspect, bloom="ray", petals=8, petal_len=.17, petal_w=.05, petal_shape="lance", layers=1,
        cup=.15, recurve=.05, centre=(240, 190, 40), centre_r=.055, stems=1, leaves="pair", stem_col=(80, 135, 55), face=.62,
        size=1.0, spike_r=.06, color2=None, leaf_len=.2, leaf_shape="lance", leaf_w=.3)
def f_flower(P, col, inst=None):
    """Flowers: stems + leaves + blooms. bloom: ray (daisy), cup (tulip), ball (rose/peony), trumpet (daffodil),
    star (lily), spike (lavender, lupine), puff (dandelion clock, allium), bell (hanging bells), none (leafy herb)."""
    rng = rng_for(P, inst)
    pc = col or (230, 80, 120)
    ns = int(P.stems)
    sz = P.size * (1.0 if ns <= 1 else .75)
    R = (P.petal_len + P.centre_r) * sz
    tops, norms = [], []
    for i in range(ns):
        if ns == 1:
            x, h, z = 0.0, 1 - R * (1 - P.face * .5) - (.02 if P.bloom != "spike" else 0), 0.0
        else:
            x = (i / (ns - 1) - .5) * (.95 - 2 * R) + rng.normal() * .02
            h = 1 - R - .22 * abs(i / (ns - 1) - .5) * 2 - .08 * rng.random()
            z = rng.normal() * .06
        tops.append(np.array([x, h, z]))
        lean = x * 1.2
        norms.append(np.array([lean, math.cos(P.face * math.pi / 2), -math.sin(P.face * math.pi / 2)]))
    parts = []
    # ---- stems (slightly curved: two tapered segments)
    A, B, ra, rb = [], [], [], []
    for t in tops:
        mid = np.array([t[0] * .45 + rng.normal() * .02, t[1] * .5, t[2] * .5])
        A += [(t[0] * .1, 0, 0), mid]
        B += [mid, t]
        ra += [.017, .014]
        rb += [.014, .011]
    A, B = np.array(A), np.array(B)
    stem_top = .02 if P.bloom in ("spike",) else 0
    parts.append(Part(lambda p: segs(p, A, B, np.array(ra) * (1 + stem_top), rb), P.stem_col, spec=.2, rough=.6))
    # ---- leaves
    O, U, Vs, N, L, W, bd = [], [], [], [], [], [], []
    if P.leaves == "basal":
        for i in range(4):
            a = i * 2 * math.pi / 4 + .4
            u, v, n = frame((math.cos(a) * .35, 1.0, math.sin(a) * .35 - .1))
            O.append((0, 0, 0)); U.append(u); Vs.append(v); N.append(n); L.append(.5); W.append(.045); bd.append(.35)
    elif P.leaves in ("pair", "many"):
        nper = 2 if P.leaves == "pair" else (4 if ns <= 3 else 3)
        leafy = P.bloom == "none"
        for t in tops:
            for j in range(nper):
                f = j / max(1, nper - 1)
                y = t[1] * ((.25 + .5 * f) if not leafy else (.3 + .68 * f))
                sg = 1 if j % 2 == 0 else -1
                a = (0 if sg > 0 else math.pi) + rng.normal() * .3 + .3 + (j * 1.3 if leafy else 0)
                u, v, n = frame((math.cos(a), .55 if not leafy else .3 + .5 * f, math.sin(a) * .6))
                base = np.array([t[0] * y / max(t[1], .1) * .9, y, t[2] * y / max(t[1], .1)])
                ll = P.leaf_len * sz * (1 if nper == 2 else .75) * (1.15 - .4 * f if leafy else 1)
                O.append(base); U.append(u); Vs.append(v); N.append(n); L.append(ll); W.append(ll * P.leaf_w); bd.append(.3)
    if O:
        O, U, Vs, N = (np.array(x) for x in (O, U, Vs, N))
        L, W, bd = np.array(L), np.array(W), np.array(bd)
        shp = "strap" if P.leaves == "basal" else P.leaf_shape
        parts.append(Part(bfn(O, U, Vs, N, L, W, bd, th=.007, shape=shp, fold=.15), darker(P.stem_col, .95),
                          spec=.25, rough=.55))
    if P.leaves == "pad":
        # rule: water lilies float on round pads with a notch
        PC = np.array([(-.28, .012, -.05), (.3, .012, .08), (.05, .012, .25)])

        def pads(p):
            d = 1e9
            for c in PC:
                q = p - c
                disc = S.cylinder(q, V(0, 0, 0), .2, .008, .004)
                r = np.sqrt(q[:, 0] ** 2 + q[:, 2] ** 2)
                wedge = (np.abs(np.arctan2(q[:, 2], q[:, 0]) - 1.2) - .18) * r
                d = np.minimum(d, np.maximum(disc, -wedge))
            return d
        parts.append(Part(pads, (60, 125, 50), spec=.45, rough=.3))
    bloom = P.bloom
    if bloom == "none":
        return parts
    # ---- blooms
    if bloom == "spike":
        C, Rr = [], []
        for t in tops:
            n = 22 if ns == 1 else 13
            for j in range(n):
                f = j / (n - 1)
                y = t[1] - .38 * sz * (1 - f) + .02
                a = j * 2.39996
                rr = P.spike_r * sz * (1 - .55 * f)
                C.append((t[0] + math.cos(a) * rr * .8, y, t[2] + math.sin(a) * rr * .8)); Rr.append(rr * .9)
        C, Rr = np.array(C), np.array(Rr)
        bc, br = C.mean(0), float(np.max(np.linalg.norm(C - C.mean(0), axis=1) + Rr) + .02)
        parts.append(Part(bounded(lambda p: blobs(p, C, Rr, k=.01) * .9, bc, br), pc, spec=.3, rough=.5))
        return parts
    if bloom == "puff":
        C = np.array(tops) + np.array([0, R * .2, 0])
        r0 = R * .8

        def puff(p):
            d = blobs(p, C, r0)
            f1, f2, _ = S.worley(p * 34)
            return (d - .02 * np.clip(.6 - f1, 0, 1)) * .8
        parts.append(Part(puff, pc, spec=.15, rough=.8, tex="speckle"))
        return parts
    if bloom == "bell":
        # rule: bells (lily of the valley, bluebell, fuchsia) hang from an arching stem tip
        C = []
        for t in tops:
            for j in range(5):
                C.append(t + np.array([.04 * j - .08, -.06 - .07 * j * (1 - j / 8), -.04]))
        prof = ((.0, -.06), (.045, -.06), (.05, -.05), (.04, -.02), (.028, .0), (.0, .008))
        Cb = np.array(C) * 1.0

        def bells(p):
            d = 1e9
            for c in Cb:
                d = np.minimum(d, S.lathe(p - c, [(r * sz * 1.3, y * sz * 1.3) for r, y in prof]))
            return d
        parts.append(Part(bells, pc, spec=.35, rough=.4))
        return parts
    O, U, Vs, N, L, W, bd = [], [], [], [], [], [], []
    tubes = []
    cents = []
    nl = int(P.layers)
    for t, nrm in zip(tops, norms):
        nrm, e1, e2 = _basis(nrm)
        npet = int(P.petals)
        for l in range(nl):
            fl = l / max(1, nl - 1) if nl > 1 else 0
            cup = P.cup + (fl * 1.1 if bloom == "ball" else fl * .3)
            ln = P.petal_len * sz * (1 - .35 * fl if bloom == "ball" else 1 - .15 * fl)
            wd = P.petal_w * sz * (1 - .2 * fl)
            off = l * math.pi / npet + rng.random() * .3
            for i in range(npet):
                a = off + 2 * math.pi * i / npet
                d = math.cos(a) * e1 + math.sin(a) * e2
                tg = -math.sin(a) * e1 + math.cos(a) * e2
                u = d * math.cos(cup) + nrm * math.sin(cup)
                n = np.cross(u, tg)
                start = P.centre_r * sz * (.4 if bloom != "cup" else .1) * (1 - fl * .6)
                O.append(t + d * start - nrm * .01 * l); U.append(u); Vs.append(tg); N.append(n); L.append(ln); W.append(wd)
                bd.append(P.recurve)
        if bloom == "trumpet":
            tubes.append((t, nrm, e1, e2))
        if P.centre is not None and bloom not in ("cup",):
            cents.append((t, nrm))
    O, U, Vs, N = (np.array(x) for x in (O, U, Vs, N))
    L, W, bd = np.array(L), np.array(W), np.array(bd)
    bc = np.array(tops).mean(0)
    br = float(np.max(np.linalg.norm(np.array(tops) - bc, axis=1)) + R * 1.5 + .05)
    shp = P.petal_shape
    parts.append(Part(bounded(bfn(O, U, Vs, N, L, W, bd, th=.008, shape=shp, fold=.06 if bloom == "star" else 0), bc, br),
                      pc, spec=.3, rough=.45))
    if tubes:
        tl, tr = P.petal_len * sz * .75, P.centre_r * sz * 1.1
        prof = ((tr * .5, 0), (tr * .8, tl * .6), (tr * 1.25, tl), (tr * 1.0, tl * 1.02), (tr * .7, tl * .65), (tr * .35, .005))

        def tube(p):
            d = 1e9
            for t, nrm, e1, e2 in tubes:
                q = p - t
                lq = np.stack([q @ e1, q @ nrm, q @ e2], -1)
                d = np.minimum(d, S.lathe(lq, prof))
            return d
        parts.append(Part(tube, P.color2 or P.centre or pc, spec=.3, rough=.45))
    elif cents:
        CC = np.array([t + nrm * .006 for t, nrm in cents])
        NN = np.array([nrm / np.linalg.norm(nrm) for t, nrm in cents])
        cr = P.centre_r * sz
        thick = .45 if bloom != "ball" else .9

        def centre(p):
            q = p[:, None, :] - CC[None]
            h = np.einsum("nmk,mk->nm", q, NN)
            rad = np.sqrt(np.maximum(np.einsum("nmk,nmk->nm", q, q) - h * h, 0))
            # rule: a daisy / sunflower centre is a domed disc of tiny florets
            d = np.sqrt((rad / cr) ** 2 + (h / (cr * thick)) ** 2) - 1
            return d.min(1) * cr * thick * .9
        parts.append(Part(centre, P.centre, spec=.15, rough=.8, tex="speckle"))
    return parts


# ---------------------------------------------------------------- grass / reeds / bamboo / cereals
@family("grass", aspect=lambda P: P.w, w=.7, blades=14, blade_w=.025, droop=.35, head=None, head_col=(200, 175, 120),
        culms=0, nodes=(110, 140, 70), leaf_w=.04)
def f_grass(P, col, inst=None):
    """A tuft of grass blades, optional seed heads (plume, ear, cattail, tassel); culms>0 = woody segmented canes
    (bamboo, sugar cane) with node rings and leaf sprays."""
    rng = rng_for(P, inst)
    g = col or (95, 150, 60)
    parts = []
    w = P.w
    tips = []
    if P.culms:
        A, B, rings = [], [], []
        n = int(P.culms)
        for i in range(n):
            x = (i / max(1, n - 1) - .5) * w * .55 if n > 1 else 0
            top = np.array([x * 1.3 + rng.normal() * .02, .95 - .12 * rng.random(), rng.normal() * .05])
            A.append((x, 0, 0)); B.append(top)
            for j in range(1, 7):
                rings.append(np.array([x, 0, 0]) + (top - np.array([x, 0, 0])) * j / 7)
            tips.append(top)
        A, B, RG = np.array(A), np.array(B), np.array(rings)
        cr = .028
        parts.append(Part(lambda p: segs(p, A, B, cr, cr * .8), g, spec=.45, rough=.3))
        parts.append(Part(lambda p: blobs(p * np.array([1, 4.0, 1]), RG * np.array([1, 4.0, 1]), cr * 1.25) * .25, P.nodes, spec=.3, rough=.4))
        O, U, Vs, N, L, W = [], [], [], [], [], []
        for t in tips:
            for j in range(6):
                a = j * 2.2 + rng.random()
                base = t - np.array([0, .05 + .1 * (j % 3), 0])
                u, v, nn = frame((math.cos(a), .45, math.sin(a)))
                O.append(base); U.append(u); Vs.append(v); N.append(nn); L.append(.2); W.append(P.leaf_w)
        O, U, Vs, N = (np.array(x) for x in (O, U, Vs, N))
        lv = darker(g, .85) if col is None else darker(col, .8)
        parts.append(Part(bfn(O, U, Vs, N, np.array(L), np.array(W), .3, th=.006, shape="needle"),
                          (85, 140, 55) if col is None else lv, spec=.2, rough=.6))
        return parts
    O, U, Vs, N, L, W = [], [], [], [], [], []
    for i in range(P.blades):
        a = rng.random() * 2 * math.pi
        sp = rng.random()
        u, v, nn = frame((math.cos(a) * (.15 + .45 * sp) * w, 1.0, math.sin(a) * (.1 + .3 * sp)))
        x0 = rng.normal() * .03
        O.append((x0, 0, rng.normal() * .03)); U.append(u); Vs.append(v); N.append(nn)
        L.append((.55 + .45 * rng.random()) * (1 - .3 * sp)); W.append(P.blade_w)
    O, U, Vs, N = (np.array(x) for x in (O, U, Vs, N))
    L, W = np.array(L), np.array(W)
    dr = P.droop
    parts.append(Part(bfn(O, U, Vs, N, L, W, dr, th=.006, shape="strap", fold=.25), g, spec=.15, rough=.6))
    if P.head:
        # seed heads on a few straight stalks
        hs = [np.array([(i - 1) * w * .18 + rng.normal() * .02, .82 + .12 * rng.random(), rng.normal() * .03]) for i in range(3)]
        SA = np.zeros((3, 3))
        SB = np.array(hs)
        parts.append(Part(lambda p: segs(p, SA, SB, .009, .006), darker(g, .9), rough=.6))
        HC = np.array(hs)
        kind = P.head
        if kind == "cattail":
            hr, hl, sharp = .03, .1, 0
        elif kind == "plume":
            hr, hl, sharp = .055, .14, 1
        elif kind == "ear":
            hr, hl, sharp = .022, .09, 1
        else:
            hr, hl, sharp = .03, .1, 1

        def heads(p):
            d = 1e9
            for c in HC:
                d = np.minimum(d, S.ellipsoid(p, V(*(c - np.array([0, hl * .6, 0]))), V(hr, hl, hr)))
            if sharp:
                d = d - .012 * (S.noise3(p * 60) - .3)
            return d * .8
        parts.append(Part(heads, P.head_col, spec=.1, rough=.85, tex="fur" if kind == "plume" else "speckle"))
    return parts


# ---------------------------------------------------------------- rosette (ferns, agaves, hostas, banana plants, cycads)
@family("rosette", aspect=lambda P: P.w, w=1.1, leaves=10, leaf_len=.6, leaf_w=.1, shape="lance", rise=.7, droop=.5,
        serr=0.0, layers=1, thick=.012, trunk=0.0, trunk_col=(110, 85, 60), pot=0, pot_col=(190, 100, 60), fold=.1, centre=None,
        centre_r=.06)
def f_rosette(P, col, inst=None):
    """Leaves radiating from one point: fern (pinnate fronds, serr>0), agave / aloe (thick pointed), echeveria (short
    fat, many layers), hosta (oval), banana / bird of paradise (big strap leaves), cycad / tree fern (on a trunk)."""
    rng = rng_for(P, inst)
    g = col or (70, 135, 60)
    parts = []
    y0 = 0.0
    if P.pot:
        pf, soil, y0 = pot(h=.26, r=.2)
        parts += [Part(pf, P.pot_col, spec=.2, rough=.75, tex="speckle"), Part(soil, (70, 50, 35), rough=.95, tex="stone")]
    base = np.array([0, y0, 0.0])
    if P.trunk:
        top = np.array([0, P.trunk, 0.0])
        parts.append(Part(lambda p: segs(p, np.array([[0, 0, 0]]), top[None], .07, .055) + .008 * np.abs(np.sin(p[:, 1] * 60)),
                          P.trunk_col, rough=.85, tex="bark"))
        base = top
    O, U, Vs, N, L, W, bd = [], [], [], [], [], [], []
    nl = int(P.layers)
    for l in range(nl):
        fl = l / max(1, nl - 1) if nl > 1 else 0
        n = int(P.leaves) if nl == 1 else max(5, int(P.leaves * (1 - .4 * fl)))
        for i in range(n):
            a = 2 * math.pi * i / n + l * .7 + rng.random() * .25
            rise = P.rise + fl * .5 + rng.normal() * .08
            u, v, nn = frame((math.cos(a) * math.cos(rise), math.sin(rise), math.sin(a) * math.cos(rise)))
            O.append(base + np.array([0, .01 * l, 0])); U.append(u); Vs.append(v); N.append(nn)
            L.append(P.leaf_len * (1 - .35 * fl) * (.85 + .25 * rng.random())); W.append(P.leaf_w * (1 - .2 * fl))
            bd.append(P.droop * (1 - .6 * fl))
    O, U, Vs, N = (np.array(x) for x in (O, U, Vs, N))
    L, W, bd = np.array(L), np.array(W), np.array(bd)
    br = float(L.max() + .05)
    sh, se, th, fo = P.shape, P.serr, P.thick, P.fold
    parts.append(Part(bounded(bfn(O, U, Vs, N, L, W, bd, th=th, shape=sh, serr=se, nser=14, fold=fo), base, br),
                      g, spec=.25 if th > .015 else .12, rough=.5 if th > .015 else .75, tex=None if th > .015 else "leaves"))
    if P.centre:
        cr = P.centre_r
        parts.append(Part(lambda p: S.sphere(p, V(*(base + np.array([0, cr * .9, 0]))), cr), P.centre, spec=.3, rough=.5, tex="leaves"))
    return parts


# ---------------------------------------------------------------- cactus
@family("cactus", aspect=lambda P: {"saguaro": .75, "barrel": 1.0, "paddle": .95, "column": .45, "ball": 1.0}[P.form],
        form="saguaro", ribs=10, arms=2, flower=None, spines=(245, 240, 215), pot=0, pot_col=(190, 100, 60))
def f_cactus(P, col, inst=None):
    """Cacti: saguaro (column + upturned arms), column, barrel / ball (ribbed sphere), paddle (prickly pear)."""
    rng = rng_for(P, inst)
    g = col or (70, 130, 70)
    ribs = P.ribs
    parts = []
    y0 = 0.0
    if P.pot:
        pf, soil, y0 = pot(h=.3, r=.28)
        parts += [Part(pf, P.pot_col, spec=.2, rough=.75, tex="speckle"), Part(soil, (90, 70, 50), rough=.95, tex="stone")]

    def ribbed(d, p, c, amp=.018):
        ang = np.arctan2(p[:, 2] - c[2], p[:, 0] - c[0])
        return d + amp * np.abs(np.sin(ang * ribs / 2))
    tops = []
    if P.form in ("saguaro", "column"):
        r = .1 if P.form == "saguaro" else .12
        A, B, RA = [(0, y0, 0)], [(0, 1 - r, 0)], [r]
        tops.append((0, 1 - r * .2, 0))
        if P.form == "saguaro":
            for i in range(int(P.arms)):
                sg = -1 if i % 2 == 0 else 1
                yb = .35 + .12 * i + .05 * rng.random()
                x1 = sg * .28
                A += [(0, yb, 0), (x1, yb + .04, 0)]
                B += [(x1, yb + .04, 0), (x1, yb + .32 + .05 * rng.random(), 0)]
                RA += [.065, .065]
                tops.append((x1, B[-1][1] + .06, 0))
        A, B, RA = np.array(A, float), np.array(B, float), np.array(RA)

        def body(p):
            d = segs(p, A, B, RA, RA, k=.05)
            ang = np.arctan2(p[:, 2], p[:, 0] * 3)
            return (d + .014 * np.abs(np.sin(np.arctan2(p[:, 2], (p[:, 0] - np.round(p[:, 0] / .28) * .28)) * ribs / 2))) * .85
        parts.append(Part(body, g, spec=.25, rough=.55, tex="speckle"))
    elif P.form in ("barrel", "ball"):
        c = np.array([0, y0 + .42 * (1 - y0) + (.0 if P.form == "ball" else 0), 0])
        rad = V(.45, .45 * (1 - y0) if P.form == "barrel" else .42, .45)
        body = lambda p: ribbed(S.ellipsoid(p, V(*c), rad), p, c, .035) * .8
        parts.append(Part(body, g, spec=.25, rough=.55, tex="speckle"))
        tops.append((0, c[1] + rad[1] * .98, 0))
    else:
        # rule: prickly pear: flat oval pads growing out of each other
        pads = [((0, .27 + y0, 0), (.2, .26, .05), 0), ((-.2, .62 + y0 * .5, 0), (.15, .2, .045), .5), ((.2, .65 + y0 * .5, 0), (.15, .2, .045), -.45),
                ((.02, .82, 0), (.11, .15, .04), .1)]
        def body(p):
            d = 1e9
            for c, r, a in pads:
                q = p - V(*c)
                ca, sa = math.cos(a), math.sin(a)
                q2 = np.stack([ca * q[:, 0] - sa * q[:, 1], sa * q[:, 0] + ca * q[:, 1], q[:, 2]], -1)
                d = S.smin(d, S.ellipsoid(q2, V(0, 0, 0), V(*r)), .03)
            return d
        parts.append(Part(body, g, spec=.25, rough=.55, tex="speckle", pat=("spots", P.spines, 3.0)))
        tops = [(-.29, .79, 0), (.3, .82, 0), (.05, .97, 0)]
    if P.flower:
        TC = np.array(tops, float)

        def fl(p):
            d = blobs(p, TC, .055)
            return d + .015 * np.abs(np.sin(np.arctan2(p[:, 2], p[:, 0]) * 6))
        parts.append(Part(fl, P.flower, spec=.3, rough=.5))
    return parts


# ---------------------------------------------------------------- vine
@family("vine", aspect=.75, leaf_shape="heart", leaf_n=12, fruit=None, support=1, leaf_size=.1)
def f_vine(P, col, inst=None):
    """A climbing vine: a stem spiralling up a stake with leaves along it (ivy, morning glory, hops, grape vine)."""
    rng = rng_for(P, inst)
    g = col or (65, 130, 55)
    parts = []
    if P.support:
        parts.append(Part(lambda p: S.cylinder(p, V(0, .5, 0), .02, .5, .005), (150, 115, 75), rough=.8, tex="wood"))
    n = 28
    t = np.linspace(0, 1, n + 1)
    pts = np.stack([.06 * np.cos(t * 14), .02 + t * .93, .06 * np.sin(t * 14)], -1)
    A, B = pts[:-1], pts[1:]
    parts.append(Part(lambda p: segs(p, A, B, .011, .009), (95, 110, 55), rough=.6))
    O, U, Vs, N, L, W = [], [], [], [], [], []
    for i in range(P.leaf_n):
        f = (i + .5) / P.leaf_n
        a = f * 14 + rng.normal() * .3
        base = np.array([.06 * math.cos(a), .03 + f * .9, .06 * math.sin(a)])
        out = np.array([math.cos(a), -.15, math.sin(a)])
        out[2] = out[2] - .5
        u, v, nn = frame(out, up=(0, .3, -1))
        ls = P.leaf_size * (1.1 - .35 * f)
        O.append(base); U.append(u); Vs.append(v); N.append(nn); L.append(ls * 1.6); W.append(ls * .7)
    O, U, Vs, N = (np.array(x) for x in (O, U, Vs, N))
    L, W = np.array(L), np.array(W)
    shp = P.leaf_shape
    parts.append(Part(bfn(O, U, Vs, N, L, W, .15, th=.006, shape=shp), g, spec=.3, rough=.5))
    if P.fruit:
        FC = np.array([(.12 + .03 * math.sin(i), .45 + .05 * (i % 3) - .03 * i, -.1 + .02 * math.cos(i * 2)) for i in range(7)])
        parts.append(Part(lambda p: blobs(p, FC, .035), P.fruit, spec=.5, rough=.3))
    return parts


# ---------------------------------------------------------------- mushroom
@family("mushroom", aspect=lambda P: P.cap_w * (1.0 if P.count <= 1 else 1.45), cap="dome", cap_w=.9, cap_h=.35, stem_h=.55,
        stem_r=.09, stem_col=(240, 232, 215), spots=None, gills=(225, 210, 190), count=1, ring=0)
def f_mushroom(P, col, inst=None):
    """A mushroom: stem + cap. cap: dome (button), flat, cone (liberty cap), bell, funnel (chanterelle), shelf (bracket
    on a log), ball (puffball), morel (honeycomb). spots = colour of warts (fly agaric). count>1: a small cluster."""
    rng = rng_for(P, inst)
    cc = col or (180, 130, 85)
    caps, stems, gil = [], [], []
    n = int(P.count)
    specs = [(0.0, 1.0, 0.0)] if n <= 1 else [(-.32, .75, .05), (.0, 1.0, 0.0), (.3, .6, -.05)][:n]
    W, H = P.cap_w, P.cap_h

    def cap_profile(kind, w, h):
        r = w / 2
        if kind == "flat":
            return [(0, -h * .15), (r * .9, -h * .1), (r, 0), (r * .95, h * .3), (r * .6, h * .5), (0, h * .55)]
        if kind == "cone":
            return [(0, -h * .1), (r * .8, -h * .1), (r * .85, h * .05), (r * .5, h * .55), (r * .15, h * .95), (0, h)]
        if kind == "bell":
            return [(0, h * .1), (r * .85, -h * .2), (r, -h * .2), (r * .95, h * .3), (r * .65, h * .8), (0, h)]
        if kind == "funnel":
            return [(0, -h * .6), (r * .4, -h * .4), (r, h * .15), (r * .95, h * .3), (r * .6, h * .1), (0, h * .05)]
        # dome
        return [(0, -h * .05), (r * .85, -h * .08), (r, h * .05), (r * .95, h * .4), (r * .7, h * .78), (r * .35, h * .97), (0, h)]
    parts = []
    allcaps = []
    for (x, s, z) in specs:
        sh = P.stem_h * s
        ch = H * s
        cw = W * s * (1 if n <= 1 else .6)
        stems.append(((x, 0, z), (x * 1.05, sh - (ch * .45 if P.cap == "funnel" else 0), z), P.stem_r * s * (1 if n <= 1 else .7)))
        allcaps.append((np.array([x * 1.05, sh, z]), cw, ch))
    if P.cap == "ball":
        BC = np.array([c + np.array([0, -c[1] + w * .45, 0]) for c, w, h in allcaps])
        BR = np.array([w * .48 for c, w, h in allcaps])
        parts.append(Part(lambda p: (blobs(p, BC, BR) + .006 * (S.noise3(p * 40) - .5)), col or (238, 232, 215), spec=.2, rough=.7, tex="pores"))
        return parts
    if P.cap == "shelf":
        # rule: bracket fungi: half-discs stacked on a stump
        parts.append(Part(lambda p: S.cylinder(p, V(0, .5, .12), .25, .5, .03), (115, 85, 60), rough=.9, tex="bark"))
        sh = [((0, .7, -.12), .32), ((-.05, .45, -.12), .26), ((.05, .22, -.12), .2)]

        def shelf(p):
            d = 1e9
            for c, r in sh:
                e = S.ellipsoid(p, V(*c), V(r, .06, r * .7))
                d = np.minimum(d, np.maximum(e, p[:, 2] - c[2] - .1))
            return d
        parts.append(Part(shelf, cc, spec=.2, rough=.7, pat=("bands", darker(cc, .7), .9)))
        return parts
    SA = np.array([s[0] for s in stems], float)
    SB = np.array([s[1] for s in stems], float)
    SR = np.array([s[2] for s in stems])
    parts.append(Part(lambda p: segs(p, SA, SB, SR * 1.12, SR * .9), P.stem_col, spec=.15, rough=.7))
    profs = [(c, smooth_prof(cap_profile(P.cap, w, h))) for c, w, h in allcaps]
    morel = P.cap == "morel"

    def cap(p):
        d = 1e9
        for c, pr in profs:
            d = np.minimum(d, S.lathe(p - c, pr))
        if morel:
            f1, f2, _ = S.worley(p * 22)
            d = d + .025 * np.clip(.35 - (f2 - f1), 0, 1) * 3
            return d * .7
        return d
    parts.append(Part(cap, cc, spec=.35, rough=.4))
    if P.gills is not None and P.cap in ("dome", "flat", "bell", "cone"):
        GY = [c[1] + (h * .12 if P.cap == "bell" else -h * .02) for c, w, h in allcaps]

        def gills(p):
            # rule: the gills are the cap's underside: the bottom slice of the cap, in its own colour
            d = 1e9
            for (c, pr), gy in zip(profs, GY):
                d = np.minimum(d, np.maximum(S.lathe(p - c, pr) + .002, p[:, 1] - gy))
            return d
        parts.append(Part(gills, P.gills, rough=.8, tex="wood"))
    if P.spots:
        SP = []
        for c, w, h in allcaps:
            for i in range(9):
                a = rng.random() * 2 * math.pi
                el = .25 + .9 * rng.random()
                v = np.array([math.cos(a) * math.cos(el) * w / 2, math.sin(el) * h * .9, math.sin(a) * math.cos(el) * w / 2])
                v[2] = -abs(v[2])
                SP.append(c + v)
        SP = np.array(SP)
        sr = .055 * W

        def spots(p):
            return np.maximum(blobs(p, SP, sr), cap(p) - .012)
        parts.append(Part(spots, P.spots, spec=.2, rough=.7))
    return parts


# ---------------------------------------------------------------- taxonomy: flowers & herbs
FL = dict(family="flower", animal=False)
taxon("angiosperm.n.01", "spermatophyte.n.01", "flower.n.01", "wildflower.n.01", **FL, setting="garden", height=.5, color=(225, 80, 125), bloom="ray",
      petals=6, petal_shape="round", petal_len=.15, petal_w=.06)
taxon("flower.n.02", **FL, height=.3, color=(225, 80, 125))   # the bloom itself
taxon("herb.n.01", **FL, height=.45, color=(245, 215, 60), bloom="ray", petals=6, petal_len=.08, petal_w=.035, centre_r=.03,
      stems=3, leaves="many")
taxon("weed.n.01", **FL, height=.4, color=(245, 210, 40), bloom="ray", petals=14, petal_len=.08, petal_w=.02, centre_r=.03,
      stems=3, leaves="many", petal_shape="strap")
taxon("bulbous_plant.n.01", "liliaceous_plant.n.01", **FL, height=.5, bloom="star", petals=6, petal_shape="lance", petal_len=.17,
      petal_w=.05, recurve=.35, centre=(200, 120, 40), centre_r=.02, leaves="basal", color=(245, 240, 235))
taxon("iridaceous_plant.n.01", **FL, height=.6, bloom="star", petals=6, petal_shape="round", recurve=.5, cup=.3, color=(110, 80, 190),
      centre=(245, 210, 60), centre_r=.02, leaves="basal")
taxon("daisy.n.01", "aster.n.01", "chamomile.n.01", "oxeye_daisy.n.02", "marguerite.n.01", petals=16, petal_shape="strap",
      petal_len=.13, petal_w=.025, centre=(245, 195, 30), centre_r=.05, color=(250, 250, 245), stems=1, leaves="pair", bloom="ray")
taxon("aster.n.01", color=(170, 140, 220))
taxon("sunflower.n.01", petals=20, petal_shape="lance", petal_len=.15, petal_w=.035, centre=(85, 55, 25), centre_r=.11,
      color=(250, 200, 30), height=1.8, layers=1, setting="field")
taxon("gerbera.n.02", "gerbera", "transvaal_daisy.n.01", **FL, petals=18, petal_shape="strap", petal_len=.14, petal_w=.03,
      centre=(70, 50, 30), centre_r=.05, color=(245, 100, 60))
taxon("tulip.n.01", "crocus.n.01", "crocus.n.02", bloom="cup", petals=6, cup=1.25, layers=2, petal_shape="oval", petal_len=.2,
      petal_w=.07, face=0.0, centre=None, recurve=-.05, leaves="basal", color=(220, 40, 50))
taxon("crocus.n.01", height=.12, color=(150, 100, 210), petal_len=.15)
taxon("rose.n.01", family="flower", bloom="ball", petals=5, layers=4, cup=.5, petal_shape="round", petal_len=.12, petal_w=.07,
      centre=(170, 25, 40), centre_r=.03, color=(200, 25, 45), recurve=.12, leaves="pair", height=.5, setting="garden", face=.45)
taxon("peony.n.01", "carnation.n.01", "dahlia.n.01", "camellia.n.01", "ranunculus.n.01", "gardenia.n.01", family="flower",
      bloom="ball", petals=8, layers=4, cup=.35, petal_shape="round", petal_len=.15, petal_w=.07, centre=None, color=(240, 150, 180),
      recurve=.1, leaves="pair", face=.5, height=.6)
taxon("carnation.n.01", color=(235, 75, 110), petals=10)
taxon("dahlia.n.01", petal_shape="lance", petals=12, layers=4, cup=.2, color=(225, 80, 50))
taxon("marigold.n.01", "zinnia.n.01", "chrysanthemum.n.01", "chrysanthemum.n.02", family="flower", bloom="ball", petals=12,
      layers=4, cup=.25, petal_shape="strap", petal_len=.11, petal_w=.03, centre=None, color=(245, 155, 30), face=.6)
taxon("chrysanthemum.n.01", "chrysanthemum.n.02", color=(245, 215, 70), petal_len=.13)
taxon("zinnia.n.01", color=(230, 60, 90))
taxon("narcissus.n.01", "daffodil.n.01", "jonquil.n.01", bloom="trumpet", petals=6, petal_shape="oval", petal_len=.11,
      petal_w=.05, cup=.1, centre=(250, 160, 30), centre_r=.04, color=(250, 225, 60), leaves="basal", face=.7, recurve=.0)
taxon("lily.n.01", "tiger_lily.n.02", "easter_lily.n.01", "day_lily.n.01", bloom="star", petals=6, petal_shape="lance",
      petal_len=.2, petal_w=.05, recurve=.4, cup=.45, color=(250, 245, 240), centre=(200, 120, 40), centre_r=.018, leaves="pair")
taxon("tiger_lily.n.02", "day_lily.n.01", color=(245, 120, 35))
taxon("orchid.n.01", "orchis.n.01", family="flower", bloom="star", petals=5, petal_shape="oval", petal_len=.13, petal_w=.07,
      recurve=.15, cup=.05, color=(225, 120, 210), centre=(250, 245, 230), centre_r=.03, leaves="basal", face=.85, stems=1)
taxon("iris.n.01", color=(110, 80, 200), petal_len=.16)
taxon("gladiolus.n.01", "lupine.n.01", "foxglove.n.01", "hyacinth.n.02", "snapdragon.n.01", "delphinium.n.01", "larkspur.n.01",
      "lavender.n.01", "stock.n.12", "salvia.n.01", "lobelia.n.01", "heather.n.01", "loosestrife.n.01", "red-hot_poker.n.01",
      family="flower", bloom="spike", spike_r=.06, color=(150, 100, 200), leaves="pair", height=.8, stems=1)
taxon("lavender.n.01", "heather.n.01", spike_r=.04, stems=6, color=(150, 120, 210), height=.5, leaves="basal",
      stem_col=(110, 140, 100))
taxon("hyacinth.n.02", spike_r=.07, leaves="basal", color=(120, 110, 220), height=.3)
taxon("foxglove.n.01", color=(200, 110, 190), spike_r=.07)
taxon("lupine.n.01", color=(140, 110, 220))
taxon("gladiolus.n.01", color=(240, 90, 110), height=1.0)
taxon("snapdragon.n.01", color=(245, 150, 170))
taxon("dandelion.n.01", **FL, bloom="ray", petals=24, petal_shape="strap", petal_len=.07, petal_w=.012, layers=3, centre=(240, 190, 20),
      centre_r=.03, color=(250, 215, 30), leaves="basal", stems=1, height=.25, setting="field")
taxon("dandelion clock", "blowball", **FL, bloom="puff", color=(245, 245, 240), petal_len=.12, leaves="basal", height=.3)
taxon("allium.n.01", "onion.n.02", "chive.n.01", "agapanthus.n.01", **FL, bloom="puff", color=(170, 110, 210), petal_len=.12,
      leaves="basal", height=.9)
taxon("thistle.n.01", "cornflower.n.02", "knapweed.n.01", "teasel.n.01", "clover.n.01", **FL, bloom="puff", petal_len=.07,
      color=(170, 80, 170), leaves="many", stems=3, height=.6)
taxon("clover.n.01", color=(225, 175, 210), height=.15, petal_len=.05)
taxon("poppy.n.01", **FL, bloom="ray", petals=4, cup=.35, petal_shape="round", petal_len=.15, petal_w=.085, centre=(30, 25, 30),
      centre_r=.03, color=(225, 40, 30), face=.7, leaves="pair", height=.6, setting="field")
taxon("anemone.n.01", "buttercup.n.01", "cinquefoil.n.01", "primrose.n.01", "periwinkle.n.02", "phlox.n.02", "violet.n.01",
      "viola.n.01", "pansy.n.01", "geranium.n.01", "cosmos.n.02", "begonia.n.01", "impatiens.n.01", "petunia.n.01",
      "morning_glory.n.01", "hibiscus.n.01", "jasmine.n.01", "plumeria.n.01", "frangipani.n.01", "magnolia.n.02",
      **FL, bloom="ray", petals=5, petal_shape="round", petal_len=.13, petal_w=.075, cup=.15, centre=(250, 220, 80), centre_r=.03)
taxon("buttercup.n.01", color=(250, 215, 30), centre=(240, 180, 40), height=.3)
taxon("anemone.n.01", color=(200, 40, 60), centre=(40, 30, 50), centre_r=.04, petals=6)
taxon("violet.n.01", "viola.n.01", "pansy.n.01", color=(110, 60, 170), centre=(250, 220, 60), height=.15, face=.9)
taxon("cosmos.n.02", color=(235, 120, 180), petals=8)
taxon("geranium.n.01", "impatiens.n.01", "begonia.n.01", stems=5, petal_len=.07, petal_w=.045, color=(225, 45, 70), leaves="many")
taxon("petunia.n.01", "morning_glory.n.01", bloom="trumpet", petals=5, petal_len=.12, petal_w=.08, color=(150, 60, 170), centre=(245, 235, 200))
taxon("morning_glory.n.01", color=(90, 110, 220))
taxon("hibiscus.n.01", bloom="trumpet", petal_len=.17, petal_w=.1, color=(225, 45, 70), centre=(240, 200, 60), centre_r=.015)
taxon("jasmine.n.01", "plumeria.n.01", "frangipani.n.01", color=(250, 248, 240), stems=3, petal_len=.08, petal_w=.04)
taxon("plumeria.n.01", "frangipani.n.01", centre=(250, 205, 60))
taxon("magnolia.n.02", bloom="cup", petals=6, cup=.9, layers=2, petal_shape="oval", color=(245, 215, 225), centre=None, family="tree",
      flowers=(250, 220, 230), shape="round")
taxon("lotus.n.01", "lotus.n.03", "water_lily.n.01", "nymphaea.n.01", **FL, bloom="cup", petals=8, layers=3, cup=.5,
      petal_shape="lance", petal_len=.16, petal_w=.06, centre=(245, 215, 60), centre_r=.03, color=(245, 170, 195), face=.2,
      leaves="pad", setting="water", height=.3)
taxon("water_lily.n.01", "nymphaea.n.01", color=(250, 245, 245))
taxon("calla_lily.n.01", "calla.n.02", **FL, bloom="trumpet", petals=1, petal_len=.02, petal_w=.02, centre=(250, 250, 245),
      centre_r=.06, color=(250, 250, 245), leaves="basal", face=.4)
taxon("lily_of_the_valley.n.01", "bluebell.n.01", "wild_hyacinth.n.01", "harebell.n.02", "fuchsia.n.01", "campanula.n.01",
      "snowdrop.n.01", "columbine.n.01", **FL, bloom="bell", color=(250, 250, 245), leaves="basal", height=.25)
taxon("wild_hyacinth.n.01", "bluebell.n.01", "harebell.n.02", "campanula.n.01", color=(100, 110, 210))
taxon("fuchsia.n.01", color=(210, 40, 120))
taxon("columbine.n.01", color=(170, 120, 220))
# leafy herbs (kitchen / aromatic): no showy bloom
taxon("herb.n.02", family="rosette", animal=False, height=.3, setting="table", color=(80, 140, 60), shape="oval", leaves=7, leaf_len=.5, leaf_w=.11,
      rise=1.15, droop=.3, layers=3, thick=.01, pot=1, w=.8)
taxon("basil.n.01", "basil.n.03", "mint.n.02", "parsley.n.01", "parsley.n.02", "thyme.n.01", "thyme.n.02", "rosemary.n.01",
      "rosemary.n.02", "sage.n.03", "sage.n.02", "oregano.n.01", "dill.n.01", "coriander.n.01", "cilantro.n.02", "tarragon.n.01",
      "lemon_balm.n.01", "catnip.n.01", "nettle.n.01", "coleus.n.01", "tobacco.n.02", "hemp.n.01", "cannabis.n.01", "dock.n.02",
      "plantain.n.01", family="rosette", animal=False, color=(80, 140, 60), height=.4, shape="oval", leaves=7, leaf_len=.6, leaf_w=.12, rise=1.15,
      droop=.3, layers=3, thick=.01, pot=0, w=.8)
taxon("rosemary.n.01", "rosemary.n.02", "thyme.n.01", "thyme.n.02", shape="needle", leaf_w=.03, leaves=12, color=(90, 125, 80))

# ---------------------------------------------------------------- taxonomy: grasses, ferns, succulents, cacti, vines, fungi
GR = dict(family="grass", animal=False)
taxon("gramineous_plant.n.01", "grass.n.01", "sedge.n.01", "rush.n.03", "marsh_plant.n.01", **GR, setting="field", height=.5, color=(95, 150, 60))
taxon("reed.n.01", "common_reed.n.01", "pampas_grass.n.01", "papyrus.n.02", "bulrush.n.02", **GR, height=2.0, head="plume",
      head_col=(205, 190, 160), color=(120, 150, 80), setting="water", blades=10)
taxon("pampas_grass.n.01", head_col=(240, 230, 205), setting="field", w=.9)
taxon("cattail.n.01", "cat's-tail.n.01", **GR, height=1.6, head="cattail", head_col=(110, 70, 40), color=(100, 140, 60), setting="water")
taxon("cereal.n.01", "wheat.n.01", "barley.n.02", "oat.n.01", "rye.n.02", "millet.n.01", "rice.n.02", **GR, height=1.0,
      head="ear", head_col=(215, 175, 85), color=(190, 175, 90), droop=.2, blades=10)
taxon("rice.n.02", head_col=(200, 190, 110), color=(120, 160, 70), setting="water")
taxon("bamboo.n.02", "bamboo.n.01", **GR, culms=4, color=(130, 160, 70), nodes=(100, 120, 60), height=5.0, w=.7, setting="forest")
taxon("sugarcane.n.01", "sugarcane.n.02", **GR, culms=3, color=(165, 150, 75), nodes=(120, 100, 60), height=3.0)
taxon("corn.n.01", **GR, culms=1, color=(110, 160, 60), nodes=(110, 150, 60), leaf_w=.05, height=2.0, w=.6)

RO = dict(family="rosette", animal=False)
taxon("pteridophyte.n.01", "fern.n.01", "fern_ally.n.01", **RO, height=.7, color=(70, 140, 55), shape="lance", serr=.8, leaves=11,
      leaf_len=.62, leaf_w=.11, rise=1.15, droop=.7, thick=.008, fold=.0, setting="forest")
taxon("tree_fern.n.01", trunk=.55, leaves=10, leaf_len=.5, rise=.4, height=4.0)
taxon("succulent.n.01", "desert_plant.n.01", **RO, height=.25, color=(120, 160, 130), shape="needle", leaves=9, leaf_len=.35,
      leaf_w=.09, rise=.75, droop=.15, thick=.025, layers=3, fold=.15, pot=1, setting="table", w=.9)
taxon("agave.n.01", "yucca.n.01", "aloe.n.01", "century_plant.n.01", "sisal.n.02", **RO, color=(110, 150, 125), shape="needle",
      leaves=10, leaf_len=.65, leaf_w=.07, rise=.85, droop=.3, thick=.022, layers=2, fold=.3, pot=0, setting="desert", height=1.2)
taxon("aloe.n.01", color=(100, 150, 90), pot=1, setting="table", height=.4, leaf_len=.5)
taxon("yucca.n.01", trunk=.4, leaf_len=.45, leaves=14, rise=.6, color=(80, 120, 80), height=2.0)
taxon("echeveria", "houseleek.n.01", "sempervivum.n.01", "jade_plant.n.01", "crassula.n.01", **RO, color=(140, 175, 150),
      shape="oval", leaves=8, leaf_len=.32, leaf_w=.12, rise=.35, droop=.0, thick=.03, layers=4, fold=.2, pot=1, setting="table",
      height=.18, w=.85)
taxon("hosta.n.01", "plantain_lily.n.01", "spider_plant.n.01", "houseplant.n.01", "aspidistra.n.01", "dieffenbachia.n.01",
      "philodendron.n.01", "monstera.n.01", "hosta", **RO, color=(70, 135, 60), shape="oval", leaves=9, leaf_len=.5, leaf_w=.15, rise=.7,
      droop=.45, thick=.01, pot=1, setting="room", height=.6)
taxon("spider_plant.n.01", shape="strap", leaf_w=.04, leaves=16, droop=.8, color=(130, 175, 85))
taxon("bird_of_paradise.n.02", "canna.n.01", "strelitzia.n.01", "plantain.n.02", "abaca.n.02", **RO,
      color=(80, 150, 60), shape="oval", leaves=7, leaf_len=.62, leaf_w=.13, rise=1.0, droop=.7, thick=.01, trunk=.45,
      trunk_col=(120, 140, 70), height=4.0, setting="field")
taxon("cycad.n.01", "sago_palm.n.02", **RO, trunk=.35, shape="lance", serr=.7, leaves=12, leaf_len=.55, leaf_w=.09, rise=.6,
      droop=.4, color=(60, 120, 50), height=2.0)
taxon("greens.n.01", "salad_green.n.01", "lettuce.n.02", "lettuce.n.03", "cabbage.n.01", "cabbage.n.03", "kale.n.03", "bok_choy.n.01", "chard.n.01", "spinach.n.01",
      "spinach.n.02", **RO, color=(130, 190, 80), shape="oval", leaves=7, leaf_len=.72, leaf_w=.3, rise=1.0, droop=.25, thick=.012,
      layers=4, fold=.1, setting="table", height=.2, w=1.0)
taxon("cabbage.n.01", "cabbage.n.03", color=(150, 195, 120), rise=.8, droop=.35, layers=1, leaves=6, centre=(170, 210, 140), centre_r=.3,
      leaf_len=.5, leaf_w=.25, w=1.0, fold=.0)

taxon("cactus.n.01", family="cactus", animal=False, form="saguaro", pot=0, height=3.0, color=(80, 140, 75), setting="desert")
taxon("saguaro.n.01", form="saguaro", height=8.0, arms=2)
taxon("barrel_cactus.n.01", "echinocactus.n.01", "hedgehog_cactus.n.01", "pincushion_cactus.n.01", "mammillaria.n.01",
      "golden_barrel", form="barrel", height=.6, flower=(240, 90, 120), ribs=16)
taxon("prickly_pear.n.01", "opuntia.n.01", "nopal.n.02", form="paddle", height=1.5, flower=(245, 200, 50), color=(95, 150, 75))
taxon("night-blooming_cereus.n.01", "cereus.n.01", "organ_pipe_cactus.n.01", form="column", ribs=8)
taxon("christmas_cactus.n.01", "peyote.n.01", form="ball", pot=1, height=.25, setting="table", flower=(235, 70, 130))

taxon("vine.n.01", "climber.n.01", "liana.n.01", family="vine", animal=False, height=1.8, color=(65, 130, 55), setting="garden")
taxon("ivy.n.01", "english_ivy.n.01", "poison_ivy.n.02", "virginia_creeper.n.01", leaf_shape="heart", color=(45, 105, 45), leaf_n=18,
      leaf_size=.12)
taxon("hop.n.02", "kudzu.n.01", "wisteria.n.01", "clematis.n.01", "passionflower.n.01", leaf_shape="lance", leaf_n=14)
taxon("grape.n.02", "grapevine", fruit=(95, 45, 110), leaf_shape="heart")

MU = dict(family="mushroom", animal=False)
taxon("fungus.n.01", "basidiomycete.n.01", "agaric.n.01", "agaric.n.02", "mushroom.n.01", "mushroom.n.02", "mushroom.n.03",
      "mushroom.n.05", **MU, setting="forest", height=.15, color=(185, 135, 90), cap="dome")
taxon("toadstool.n.01", "fly_agaric.n.01", "amanita.n.01", cap="dome", color=(215, 40, 35), spots=(250, 248, 240), cap_w=1.0,
      cap_h=.32)
taxon("death_cap.n.01", "destroying_angel.n.01", color=(205, 205, 170), spots=None)
taxon("button_mushroom.n.01", "champignon.n.01", "meadow_mushroom.n.01", "common_mushroom.n.01", color=(235, 225, 210),
      stem_h=.4, stem_r=.14, cap_h=.45, cap_w=.85)
taxon("shiitake.n.01", "oyster_mushroom.n.01", cap="flat", color=(140, 95, 60), stem_h=.4, cap_w=1.0, cap_h=.25)
taxon("bolete.n.01", "boletus.n.01", "cep.n.01", "porcino.n.01", color=(150, 95, 50), stem_r=.16, stem_h=.45, cap_h=.4,
      stem_col=(230, 215, 180), gills=(220, 200, 120))
taxon("chanterelle.n.01", cap="funnel", color=(240, 160, 40), stem_col=(240, 170, 60), gills=None, stem_r=.12)
taxon("inky_cap.n.01", "shaggymane.n.01", "parasol_mushroom.n.01", cap="cone",
      color=(150, 110, 70), stem_r=.05, stem_h=.7, cap_w=.55, cap_h=.4)
taxon("parasol_mushroom.n.01", cap="flat", cap_w=1.1, color=(200, 180, 150))
taxon("puffball.n.01", "earthball.n.01", "giant_puffball.n.01", cap="ball", color=(240, 235, 220))
taxon("morel.n.01", "false_morel.n.01", cap="morel", color=(160, 120, 75), stem_col=(235, 225, 200), cap_w=.55, cap_h=.6, stem_h=.4,
      gills=None)
taxon("polypore.n.01", "bracket_fungus.n.01", "turkey_tail", cap="shelf", color=(170, 120, 70), height=.4)
taxon("truffle.n.01", "earthnut.n.01", cap="ball", color=(70, 55, 45))
taxon("lichen.n.02", "moss.n.01", "bryophyte.n.01", family="shrub", animal=False, shape="mound", w=1.6, lumps=7, color=(95, 135, 55),
      height=.12, setting="forest")
taxon("alga.n.01", "seaweed.n.01", "kelp.n.01", "brown_algae.n.01", "red_algae.n.01", "green_algae.n.01", family="rosette",
      animal=False, shape="strap", leaves=7, leaf_len=.9, leaf_w=.05, rise=1.35, droop=-.1, thick=.006, color=(110, 120, 45),
      setting="underwater", height=1.2)

# pinned senses (main WordNet sense is wood / a body part / money / a coin...)
for _w, _s in (("maple", "maple.n.02"), ("palm", "palm.n.03"), ("mint", "mint.n.02"), ("sage", "sage.n.03"),
               ("yew", "yew.n.02"), ("cedar", "cedar.n.01"), ("larch", "larch.n.02"), ("redwood", "redwood.n.02"),
               ("sycamore", "sycamore.n.02"), ("eucalyptus", "eucalyptus.n.02"), ("bamboo", "bamboo.n.02"),
               ("cypress", "cypress.n.02"), ("spruce", "spruce.n.02"), ("birch", "birch.n.02"), ("oak", "oak.n.02"),
               ("pine", "pine.n.01"), ("cherry", "cherry.n.03"), ("mahogany", "mahogany.n.02"),
               ("teak", "teak.n.02"), ("walnut", "walnut.n.01"), ("hemlock", "hemlock.n.04"), ("cotton", "cotton.n.03"),
               ("tobacco", "tobacco.n.02"), ("heather", "heather.n.01"), ("iris", "iris.n.01"), ("violet", "violet.n.01"),
               ("lavender", "lavender.n.01"), ("rose", "rose.n.01"), ("lily", "lily.n.01")):
    taxon(_w, synset=_s)
