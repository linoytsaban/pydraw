"""Produce families: fruits, vegetables, nuts, seeds, cones, single leaves.

fruit : one organic solid of revolution, standing (apple, pear, peach, lemon, onion, strawberry, pumpkin, pepper) or
        lying on its side (cucumber, eggplant, zucchini, carrot, corn cob, pea pod, banana-like bend). Shape from a few
        numbers: elong (length / width), widest (where along the axis it is widest), tip (blunt <-> pointed ends), neck
        (pear waist), ribs (pumpkin / pepper lobes), bend (curved along its length); skin (smooth, pores, fuzzy,
        drupelets, seeds, scales, kernels, wrinkled, net, stripes) and a top (stem, leaf, calyx, crown, fronds, leaves,
        husk, cap, tuft).
bunch : a hanging cone of small round fruits on a stalk (grapes, currants, berries on a sprig), or a pair (cherries).
leaf  : a single leaf object (oval, lance, heart, maple / oak lobes, fan, needle) with stalk and midrib.
"""
import math
import numpy as np
from . import family, taxon as _taxon, TAXA
from ..models import Part, V, darker
from .. import sdf as S
from .plants import rng_for, blobs, segs, frame, bfn, lighter, mix, lathe_mono


def _profile(elong, widest, tip, neck, n=40):
    """(r, y) lathe profile of height 1 and max radius .5/elong (r in units of height)."""
    k = math.log(.5) / math.log(min(max(widest, .08), .92))
    pts = []
    for i in range(n + 1):
        t = i / n
        tt = t ** k
        f = math.sin(math.pi * tt) ** tip
        f *= 1 - neck * math.exp(-((t - .68) / .16) ** 2)
        pts.append((max(f, 0) * .5 / elong, t))
    pts[0] = (0.0, 0.0)
    pts[-1] = (0.0, 1.0)
    return pts


@family("fruit", aspect=lambda P: (P.elong if P.axis == "side" else 1 / P.elong) * (1.15 if P.top in ("fronds", "leaves") and P.axis == "side" else 1),
        axis="up", elong=1.0, widest=.5, tip=.6, neck=0.0, ribs=0, rib_depth=.04, bend=0.0, dimple=.0, skin="smooth",
        color2=None, top="stem", top_col=(80, 130, 50), stem_col=(95, 70, 40), gloss=.5, flat_side=0.0)
def f_fruit(P, col, inst=None):
    """One fruit / vegetable / nut as an organic lathe solid (see module doc)."""
    rng = rng_for(P, inst)
    col = col or (200, 60, 50)
    prof = _profile(P.elong, P.widest, P.tip, P.neck)
    R = max(r for r, y in prof)
    side = P.axis == "side"
    L = P.elong if side else 1.0           # model units: side -> length along x is elong, height ~ 1 (2R = 1)
    sc = (L if side else 1.0)
    prof_s = [(r * sc, y * sc) for r, y in prof]
    Rs = R * sc
    ribs, rd, bend = P.ribs, P.rib_depth, P.bend
    skin = P.skin

    def to_local(p):
        """model point -> lathe frame (axis vertical from 0..sc)"""
        if not side:
            return p
        # rule: lying produce: the axis runs along x (stem end at +x), resting on the ground; bend curves it upward
        x = p[:, 0] + sc / 2
        y = p[:, 1] - Rs - bend * ((p[:, 0] / (sc / 2)) ** 2) * Rs * 1.2 + bend * Rs * 1.2 * 0
        return np.stack([y, x, p[:, 2]], -1)

    def body(p):
        # rule (speed): an axis capsule bounds the produce; only points near it pay for the exact lathe + skin
        q0 = to_local(p)
        bd = S.capsule(q0, (0, 0, 0), (0, sc, 0), Rs * 1.25 + .02)
        m = bd < .03
        out = bd * (.75 if bend else 1.0)
        if m.any():
            out[m] = body_exact(q0[m])
        return out

    def body_exact(q):
        d = lathe_mono(q, prof_s)
        r = np.sqrt(q[:, 0] ** 2 + q[:, 2] ** 2)
        if ribs:
            ang = np.arctan2(q[:, 2], q[:, 0])
            d = d + rd * Rs * 2 * np.abs(np.sin(ang * ribs / 2)) ** .7 * np.clip(r / Rs, 0, 1)
        if P.dimple:
            d = d + P.dimple * Rs * np.exp(-(r / (Rs * .28)) ** 2) * (q[:, 1] > sc * .5)
        if P.flat_side:
            d = np.maximum(d, np.abs(q[:, 2]) - Rs * (1 - P.flat_side))
        if skin == "drupelets":
            f1, f2, _ = S.worley(q * (9 / Rs))
            d = d - Rs * .09 * np.clip(.55 - f1, 0, 1)
        elif skin == "bumpy":
            d = d - Rs * .05 * np.clip(S.noise3(q * (7 / Rs)) - .55, 0, 1)
        elif skin == "kernels":
            ang = np.arctan2(q[:, 2], q[:, 0])
            d = d - Rs * .05 * (np.abs(np.sin(ang * 7)) * np.abs(np.sin(q[:, 1] / Rs * 9))) ** .5
        elif skin == "wrinkled":
            d = d + Rs * .07 * (S.fbm(q * (6 / Rs), 3) - .5)
        elif skin == "scales":
            f1, f2, _ = S.worley(q * (5 / Rs))
            d = d + Rs * .08 * np.clip(f1 - .2, 0, 1)
        return d * (.75 if (ribs or skin in ("drupelets", "kernels", "wrinkled", "scales") or bend) else .95)
    tex = {"pores": "pores", "fuzzy": "pores", "speckle": "speckle", "wrinkled": "stone", "net": "stone"}.get(skin)
    pat = None
    c2 = P.color2 or darker(col, .6)
    if skin == "seeds":
        pat = ("spots", c2, 2.2)
    elif skin == "stripes":
        pat = ("stripes", c2, .6)
    elif skin == "scales":
        pat = ("scales", c2, 1.0)
    elif skin == "net":
        pat = ("patches", c2, 3.0)
    elif skin == "blush":
        col = mix(col, c2, .35)
    parts = [Part(body, col, spec=P.gloss, rough=.55 - .45 * P.gloss, tex=tex, pat=pat)]
    # ---- top (at the lathe's y = sc end, i.e. top of standing fruit / +x end of lying produce)
    def to_model(v):
        v = np.asarray(v, float)
        if not side:
            return v
        return np.array([v[1] - sc / 2, v[0] + Rs, v[2]])
    top_y = sc - (P.dimple * Rs * .8 if P.dimple else 0)
    top = P.top
    up = np.array([1.0, 0, 0]) if side else np.array([0, 1.0, 0])
    tp = to_model((0, top_y, 0))
    if top in ("stem", "leaf", "calyx", "crown", "leaves", "fronds", "tuft") and top != "crown":
        ln = .12 if top in ("stem", "leaf") else .05
        a, b = tp - up * .04, tp + up * ln + np.array([.0, 0, 0]) + (np.array([.03, 0, 0]) if not side else np.array([0, .02, 0]))
        sr = .022 if top != "tuft" else .05
        parts.append(Part(lambda p, a=a, b=b: S.capsule(p, a, b, sr) * .9, P.stem_col if top != "tuft" else P.top_col, rough=.7))
    O, U, Vs, N, Ls, W, bd = [], [], [], [], [], [], []
    shp, th, serr, fold = "lance", .008, 0.0, .1
    if top == "leaf":
        u, v, n = frame(up * .4 + np.array([.9, 0, -.4]) if not side else np.array([.3, .8, -.4]))
        O.append(tp + up * .06); U.append(u); Vs.append(v); N.append(n); Ls.append(.28); W.append(.09); bd.append(.2)
        shp = "oval"
    elif top == "calyx":
        # rule: strawberry / tomato / eggplant: a star of small sepals splayed over the top
        for i in range(8):
            a = 2 * math.pi * i / 8
            dvec = (np.array([math.cos(a), -.25, math.sin(a)]) if not side else np.array([-.3, math.cos(a), math.sin(a)]))
            u, v, n = frame(dvec, up=up)
            O.append(tp - up * .01); U.append(u); Vs.append(v); N.append(n); Ls.append(Rs * .75); W.append(Rs * .16); bd.append(-.15)
        shp = "needle"
    elif top == "crown":
        # rule: pineapple crown: stiff spiky leaves fanning upward
        for i in range(14):
            a = i * 2.39996
            el = 1.25 - .35 * (i % 3) / 2
            dvec = np.array([math.cos(a) * math.cos(el), math.sin(el), math.sin(a) * math.cos(el)])
            u, v, n = frame(dvec)
            O.append(tp - up * .03); U.append(u); Vs.append(v); N.append(n); Ls.append(.4 + .15 * (i % 2)); W.append(.05); bd.append(.15)
        shp, fold = "needle", .3
    elif top == "leaves":
        # rule: radish / beet / turnip: a few upright oval leaves on stalks
        for i in range(5):
            a = i * 2.39996
            dvec = (np.array([math.cos(a) * .35, 1, math.sin(a) * .35]) if not side else np.array([1, .5 + .3 * math.cos(a), math.sin(a) * .5]))
            u, v, n = frame(dvec)
            O.append(tp + up * .02); U.append(u); Vs.append(v); N.append(n); Ls.append(.45); W.append(.1); bd.append(.4)
        shp = "oval"
    elif top == "fronds":
        # rule: carrot / parsnip / fennel tops: feathery fronds
        for i in range(6):
            a = i * 1.05
            dvec = np.array([1, .45 * math.cos(a) + .5, .4 * math.sin(a)]) if side else np.array([math.cos(a) * .4, 1, math.sin(a) * .4])
            u, v, n = frame(dvec)
            O.append(tp); U.append(u); Vs.append(v); N.append(n); Ls.append(.5); W.append(.07); bd.append(.35)
        shp, serr = "lance", .85
    elif top == "husk":
        # rule: corn cob: husk leaves peeled back along the cob
        for i in range(4):
            a = i * math.pi / 2 + .4
            dvec = np.array([-1, .25 * math.cos(a) + .15, .3 * math.sin(a)])
            u, v, n = frame(dvec, up=(0, 1, 0))
            O.append(tp - up * .05 + np.array([0, math.cos(a) * Rs * .6, math.sin(a) * Rs * .6])); U.append(u); Vs.append(v); N.append(n)
            Ls.append(sc * .75); W.append(Rs * .7); bd.append(-.1)
        shp, th = "lance", .012
    elif top == "cap":
        # rule: acorn / hazelnut cup: a scaly hemispherical cap over the top
        cc = to_model((0, sc * .72, 0))

        def cap(p):
            d = S.sphere(p, V(*cc), Rs * 1.08)
            d = np.maximum(d, -(p[:, 1] - cc[1] + Rs * .05) if not side else -(p[:, 0] - cc[0]))
            return d
        parts.append(Part(cap, P.top_col, rough=.85, pat=("scales", darker(P.top_col, .7), 1.0)))
        parts.append(Part(lambda p: S.capsule(p, to_model((0, sc * .72 + Rs, 0)), to_model((0, sc * .72 + Rs + .06, 0)), .02),
                          P.top_col, rough=.85))
    if O:
        parts.append(Part(bfn(O, U, Vs, N, Ls, W, bd, th=th, shape=shp, serr=serr, nser=9, fold=fold), P.top_col, spec=.2, rough=.6,
                          tex="leaves" if top in ("fronds", "leaves", "husk") else None))
    # rule: the whole model (body + bend lift + leafy top) must fit the unit height: shrink uniformly if it overflows
    extra = {"crown": .45, "leaves": .45, "fronds": .3, "stem": .1, "leaf": .12, "tuft": .06, "cap": .08}.get(top, .02)
    if side:
        extra = (.9 * bend * Rs + (.35 if top in ("leaves", "fronds") else 0))
    k = 1 + extra
    if k > 1.02:
        for pt in parts:
            pt.fn = (lambda f, k: (lambda p: f(p * k) / k))(pt.fn, k)
    return parts


@family("bunch", aspect=lambda P: .72 if P.form == "bunch" else .8, form="bunch", n=24, berry_r=.11, stalk=(110, 95, 55), leaf=0,
        gloss=.5)
def f_bunch(P, col, inst=None):
    """Clustered fruit: grapes / currants / elderberries (a hanging cone of berries on a stalk), or a pair of
    cherries on long joined stems."""
    rng = rng_for(P, inst)
    col = col or (100, 45, 110)
    parts = []
    if P.form == "pair":
        C = np.array([(-.17, .2, 0.0), (.2, .22, -.05)])
        stA = C + np.array([0, .17, 0])
        top = np.array([.05, .95, .02])
        parts.append(Part(lambda p: blobs(p, C, .2), col, spec=.75, rough=.12))
        parts.append(Part(lambda p: segs(p, stA, np.array([top, top]), .016, .012), P.stalk, rough=.6))
        if P.leaf:
            u, v, n = frame((.9, .3, -.3))
            parts.append(Part(bfn([top], [u], [v], [n], [.35], [.1], [.2], shape="oval"), (80, 140, 50), rough=.6))
        return parts
    # bunch: rows from wide (top) to narrow (bottom)
    C = []
    r = P.berry_r
    rows = 6
    k = 0
    for i in range(rows):
        f = i / (rows - 1)
        y = .86 - f * .7
        ring_r = (.27 * (1 - f) + .02)
        m = max(1, int(round(2 * math.pi * ring_r / (r * 1.7)))) if ring_r > .05 else 1
        for j in range(m):
            a = 2 * math.pi * j / m + i * .5
            C.append((math.cos(a) * ring_r + rng.normal() * .01, y + rng.normal() * .015, math.sin(a) * ring_r * .8))
            k += 1
    C = np.array(C)
    R = r * (.9 + .2 * rng.random(len(C)))
    parts.append(Part(lambda p: blobs(p, C, R), col, spec=P.gloss, rough=.6 - .5 * P.gloss, tex=None))
    parts.append(Part(lambda p: segs(p, np.array([[0, .82, 0], [0, .99, 0]]), np.array([[0, 1.0, 0], [.08, 1.05, 0]]), .02, .016),
                      P.stalk, rough=.7))
    if P.leaf:
        u, v, n = frame((-.9, .15, -.4))
        parts.append(Part(bfn([(0, .98, 0)], [u], [v], [n], [.38], [.17], [.15], shape="heart"), (90, 140, 50), rough=.6))
    return parts


def _leaf_outline(shape, n=48):
    """2D leaf outline (x across, y along, base at 0, tip at 1)."""
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        if shape == "maple":
            # rule: palmate lobes: radius oscillates 5 times around the base point
            r = .55 * (.55 + .45 * abs(math.cos(2.5 * (a - math.pi / 2)))) ** 1.6 * (1 if math.sin(a) > -.6 else .2)
            pts.append((r * math.cos(a), .35 + r * math.sin(a)))
        elif shape == "oak":
            t = (math.cos(a) + 1) / 2
            w = .33 * math.sin(math.pi * t) ** .8 * (1 + .35 * math.sin(t * 7 * math.pi))
            pts.append((w * (1 if a < math.pi else -1), t))
        elif shape == "fan":
            r = .5 * (1 if math.sin(a) > .15 else .12)
            pts.append((r * math.cos(a) * 1.1, .05 + r * math.sin(a) * 1.6))
        else:
            t = (math.cos(a) + 1) / 2
            prof = {"heart": math.sqrt(max(0, t * 2.5)) * (1 - t) ** .7, "lance": math.sin(math.pi * t ** .8) * .5,
                    "needle": .12 * (1 - t), "oval": math.sin(math.pi * t) * .7}.get(shape, math.sin(math.pi * t) * .7)
            pts.append((.42 * min(prof, 1.2) * (1 if a < math.pi else -1), t))
    return pts


@family("leaf", aspect=.8, shape="oval", stalk=.15)
def f_leaf(P, col, inst=None):
    """A single leaf standing up on its stalk, face to the viewer (autumn leaves, maple / oak / ginkgo / laurel)."""
    col = col or (90, 150, 55)
    s = 1 - P.stalk
    out = [(x * .9 * s, P.stalk + y * s) for x, y in _leaf_outline(P.shape)]
    lean = .25

    def leaf(p):
        q = p.copy()
        # gentle curl + lean back so the face catches light
        q[:, 2] = q[:, 2] - .06 * (q[:, 0] / .45) ** 2 + lean * (q[:, 1] - .5) * .3
        return S.extrude2d(q, out, .008) * .85
    vein = lambda p: S.capsule(p, (0, 0, 0), (0, P.stalk + s * (.85 if P.shape not in ("fan",) else .3), -.012 + lean * .3 * (.35)), .012)
    return [Part(leaf, col, spec=.3, rough=.5, tex="leaves"), Part(vein, darker(col, .7), rough=.6)]


# ---------------------------------------------------------------- taxonomy
_MINE = []


def taxon(*keys, **kw):     # noqa: F811 - records this module's produce keys for _alias_plant_senses
    # rule: an entry here means "draw the produce", also when the synset is the plant (carrot.n.02 under herb)
    kw.setdefault("family", "fruit")
    kw.setdefault("animal", False)
    _taxon(*keys, **kw)
    _MINE.extend(keys)


FR = dict(family="fruit", animal=False)
# rule: crop plants are named for their produce: a fruit tree / vegetable plant word draws the fruit / vegetable
taxon("fruit_tree.n.01", **FR, setting="table", height=.08, color=(205, 60, 50), top="leaf")
taxon("vegetable.n.02", **FR, setting="table", height=.1, color=(110, 160, 60))
taxon("reproductive_structure.n.01", "fruit.n.01", "edible_fruit.n.01", **FR, setting="table", height=.08, color=(205, 60, 50),
      top="stem")
taxon("produce.n.01", "vegetable.n.01", **FR, setting="table", height=.1, color=(110, 160, 60))
# round fruits
taxon("apple.n.01", "crab_apple.n.03", top="leaf", dimple=.18, tip=.55, widest=.45, color=(200, 40, 40), gloss=.6, skin="speckle")
taxon("pear.n.01", neck=.25, widest=.3, elong=1.35, tip=.7, top="stem", color=(185, 200, 70), skin="speckle", height=.1)
taxon("quince.n.02", neck=.15, widest=.35, elong=1.15, color=(225, 205, 70))
taxon("drupe.n.01", "peach.n.03", "nectarine.n.02", "apricot.n.02", tip=.55, color=(245, 160, 90), skin="fuzzy", color2=(220, 70, 60),
      top="leaf")
taxon("peach.n.03", "nectarine.n.02", skin="blush")
taxon("plum.n.02", "damson.n.01", "sloe.n.03", "prune.n.01", elong=1.1, color=(105, 40, 90), gloss=.6, top="stem")
taxon("sloe.n.03", "sloe", "sloe.n.01", height=.015, color=(55, 50, 95))
taxon("olive.n.04", "olive.n.01", elong=1.3, color=(90, 110, 40), height=.025, gloss=.7)
taxon("date.n.08", elong=1.8, color=(120, 60, 30), height=.04, skin="wrinkled")
taxon("cherry.n.03", "cherry.n.02", family="bunch", form="pair", color=(190, 20, 40), height=.07, leaf=1)
taxon("mango.n.02", elong=1.25, widest=.45, tip=.65, color=(245, 170, 50), color2=(200, 60, 40), skin="blush", flat_side=.15)
taxon("avocado.n.01", neck=.18, widest=.3, elong=1.35, color=(60, 90, 35), skin="wrinkled", gloss=.3)
taxon("citrus.n.01", tip=.5, skin="pores", color=(245, 150, 30), top="stem", gloss=.4, height=.08)
taxon("lemon.n.01", "citron.n.01", elong=1.3, tip=.75, color=(250, 225, 60), height=.07)
taxon("lime.n.06", elong=1.1, color=(110, 175, 50), height=.05)
taxon("grapefruit.n.02", "pomelo.n.02", "shaddock.n.02", color=(245, 170, 80), height=.12)
taxon("orange.n.01", "mandarin.n.05", "tangerine.n.02", "clementine.n.02", "kumquat.n.01", color=(245, 145, 30))
taxon("tangerine.n.02", "mandarin.n.05", "clementine.n.02", elong=.85, height=.06)
taxon("kiwi.n.03", elong=1.3, color=(140, 105, 60), skin="fuzzy", top="none", height=.06)
taxon("fig.n.04", neck=.3, widest=.3, elong=1.15, color=(100, 60, 90), top="stem", height=.05)
taxon("pomegranate.n.02", tip=.55, color=(185, 35, 45), top="calyx", top_col=(160, 40, 45), height=.1, gloss=.6)
taxon("persimmon.n.02", elong=.85, color=(240, 120, 30), top="calyx", top_col=(110, 110, 50), gloss=.7)
taxon("lychee.n.02", "litchi.n.02", "rambutan.n.02", color=(200, 60, 70), skin="drupelets", height=.04)
taxon("guava.n.02", "passion_fruit.n.01", "granadilla.n.04", color=(150, 190, 80), height=.08)
taxon("passion_fruit.n.01", "granadilla.n.04", color=(100, 50, 80), skin="wrinkled")
taxon("papaya.n.02", elong=1.7, widest=.4, color=(240, 170, 60), axis="side", height=.12)
taxon("melon.n.01", "melon.n.02", "cantaloup.n.02", "muskmelon.n.02", elong=1.1, neck=0, ribs=0, dimple=0, widest=.5, tip=.6, color=(215, 190, 120), skin="net",
      color2=(170, 150, 100), height=.18, top="stem")
taxon("honeydew.n.01", skin="smooth", color=(215, 220, 160))
taxon("watermelon.n.02", neck=0, ribs=0, dimple=0, widest=.5, tip=.55, elong=1.35, axis="side", color=(60, 125, 50), skin="stripes", color2=(35, 75, 35), height=.25)
# berries
taxon("berry.n.01", "berry.n.02", tip=.6, color=(70, 60, 140), height=.015, gloss=.5, top="none")
taxon("blueberry.n.02", "huckleberry.n.03", "bilberry.n.02", color=(70, 85, 160), top="calyx", top_col=(60, 60, 100), elong=.9)
taxon("cranberry.n.02", "currant.n.03", "gooseberry.n.02", "lingonberry.n.02", color=(180, 30, 45), gloss=.7)
taxon("gooseberry.n.02", color=(150, 190, 90), elong=1.15)
taxon("blackberry.n.01", "dewberry.n.02", "boysenberry.n.02", "loganberry.n.02", "mulberry.n.02", "raspberry.n.02", elong=1.15,
      skin="drupelets", color=(45, 25, 50), top="calyx", top_col=(90, 120, 50), height=.025)
taxon("raspberry.n.02", color=(215, 40, 70), elong=1.0)
taxon("strawberry.n.01", "strawberry.n.02", widest=.68, tip=.7, elong=.95, skin="seeds", color2=(250, 225, 120), top="calyx",
      color=(225, 30, 40), gloss=.6, height=.04)
taxon("grape.n.01", "currant.n.01", "elderberry.n.02", family="bunch", form="bunch", color=(100, 45, 110), height=.18, leaf=1)
taxon("raisin.n.01", "currant.n.01", family="fruit", skin="wrinkled", color=(70, 35, 40), height=.012, top="none")
taxon("banana.n.02", "plantain.n.03", axis="side", elong=4.5, widest=.45, tip=.45, bend=.9, color=(245, 210, 50), height=.06, top="stem",
      skin="speckle")
taxon("pineapple.n.02", "ananas.n.02", elong=1.5, tip=.35, skin="scales", color=(205, 150, 50), color2=(130, 95, 30), top="crown",
      top_col=(70, 130, 60), height=.3)
taxon("coconut.n.02", "coconut.n.01", tip=.55, elong=1.05, skin="wrinkled", color=(120, 85, 55), top="none", height=.13)
taxon("prickly_pear.n.02", elong=1.4, color=(190, 60, 90), skin="speckle", top="none")
# vegetables
taxon("solanaceous_vegetable.n.01", "tomato.n.01", "tomato.n.02", elong=.85, tip=.55, dimple=.08, ribs=6, rib_depth=.012,
      color=(225, 45, 35), top="calyx", top_col=(70, 120, 45), gloss=.7, height=.07)
taxon("pepper.n.04", "sweet_pepper.n.02", "bell_pepper.n.01", "capsicum.n.01", "pepper.n.02", elong=.95, widest=.7, tip=.3,
      ribs=4, rib_depth=.11, dimple=.12, color=(215, 35, 35), top="stem", stem_col=(70, 120, 45), gloss=.8, height=.1)
taxon("hot_pepper.n.02", "chili.n.02", "jalapeno.n.02", "pimento.n.02", axis="side", elong=4.5,
      widest=.8, tip=.5, ribs=0, dimple=0, bend=.5, color=(210, 30, 25), top="stem", stem_col=(70, 120, 45), height=.025)
taxon("eggplant.n.01", "aubergine.n.01", axis="side", elong=2.2, widest=.35, tip=.55, bend=.25, color=(70, 35, 85), top="calyx",
      top_col=(80, 120, 60), gloss=.8, height=.08)
taxon("potato.n.01", "white_potato.n.02", axis="side", elong=1.45, tip=.45, color=(190, 150, 100), skin="speckle", top="none",
      gloss=.15)
taxon("sweet_potato.n.02", "yam.n.04", "yam.n.03", axis="side", elong=2.6, tip=.6, widest=.5, top="none", bend=.2, color=(175, 90, 60),
      skin="speckle", gloss=.2)
taxon("squash.n.02", "summer_squash.n.02", "zucchini.n.02", "courgette.n.01", "cucumber.n.02", "gherkin.n.02", "pickle.n.01",
      axis="side", elong=3.5, tip=.35, widest=.55, color=(60, 120, 50), top="stem", gloss=.6, skin="speckle", height=.06)
taxon("cucumber.n.02", "gherkin.n.02", "pickle.n.01", skin="bumpy", color=(60, 115, 45))
taxon("winter_squash.n.02", "acorn_squash.n.02", "butternut_squash.n.02", axis="up", elong=1.4, neck=.35, widest=.25, tip=.5,
      color=(230, 170, 90), height=.2)
taxon("pumpkin.n.02", "pumpkin.n.01", "gourd.n.02", "squash.n.01", axis="up", elong=.75, tip=.4, ribs=10, rib_depth=.05,
      dimple=.25, color=(235, 125, 30), top="stem", stem_col=(110, 120, 60), height=.3, gloss=.4)
taxon("gourd.n.02", elong=1.5, neck=.4, widest=.3, ribs=0, dimple=0, color=(205, 175, 80))
taxon("root_vegetable.n.01", "root.n.01", axis="side", elong=4.0, widest=.9, tip=.5, color=(240, 125, 30), top="fronds",
      skin="speckle", gloss=.3, height=.06)
taxon("carrot.n.03", "carrot.n.01", "carrot.n.02", color=(240, 125, 30))
taxon("parsnip.n.03", "parsnip.n.02", "salsify.n.03", "radish.n.02", color=(235, 225, 190))
taxon("radish.n.01", "radish.n.03", "turnip.n.02", "beet.n.02", "beetroot.n.02", "rutabaga.n.02", axis="up", elong=1.0,
      widest=.62, tip=.55, top="leaves", color=(210, 40, 60), height=.12)
taxon("turnip.n.02", "rutabaga.n.02", color=(235, 225, 230), color2=(170, 80, 150), skin="blush")
taxon("beet.n.02", "beetroot.n.02", color=(120, 20, 50))
taxon("onion.n.03", "onion.n.01", "shallot.n.03", "garlic.n.02", "bulb.n.01", axis="up", elong=.95, widest=.4, tip=.6, top="tuft",
      top_col=(200, 160, 100), color=(200, 140, 80), skin="speckle", gloss=.4, height=.09)
taxon("garlic.n.02", "garlic.n.01", color=(240, 235, 220), ribs=8, rib_depth=.03, top_col=(235, 225, 200), height=.06)
taxon("red_onion", color=(140, 50, 80))
taxon("ginger.n.03", "gingerroot.n.01", "ginger.n.01", axis="side", elong=2.2, tip=.5, skin="wrinkled", color=(205, 170, 110), top="none")
taxon("corn.n.03", "ear.n.05", "corn.n.02", "sweet_corn.n.02", "maize", axis="side", elong=3.2, tip=.35, widest=.45,
      skin="kernels", color=(245, 210, 70), top="husk", top_col=(150, 190, 90), height=.07)
taxon("legume.n.02", "pod.n.02", "pea.n.02", "bean.n.02", "pea_pod.n.01", "snap_bean.n.01", "green_bean.n.02", axis="side",
      elong=5.0, tip=.45, bend=.35, color=(95, 160, 60), top="stem", stem_col=(95, 150, 60), flat_side=.3, height=.02, skin="smooth")
taxon("bean.n.01", "bean.n.02", "kidney_bean.n.02", "lima_bean.n.03", "coffee_bean.n.01", "soybean.n.02", axis="side", elong=1.6,
      tip=.6, bend=.35, top="none", color=(150, 45, 45), height=.012, gloss=.6, flat_side=.15)
taxon("pea.n.01", "chickpea.n.03", "lentil.n.03", "edamame", axis="up", elong=1.0, tip=.6, top="none", color=(120, 180, 70),
      height=.009)
taxon("okra.n.03", "okra.n.02", axis="side", elong=4.0, tip=.5, widest=.75, ribs=5, rib_depth=.05, color=(90, 150, 60))
taxon("asparagus.n.02", "asparagus.n.01", "celery.n.02", "leek.n.02", "scallion.n.01", "rhubarb.n.02", "pieplant.n.01",
      "rhubarb.n.01", axis="side", elong=7.0, tip=.2, widest=.85, color=(110, 160, 70), top="leaves", top_col=(80, 140, 60),
      height=.025)
taxon("rhubarb.n.02", "pieplant.n.01", "rhubarb.n.01", color=(200, 60, 80), top_col=(70, 140, 50), elong=6.0)
taxon("leek.n.02", "scallion.n.01", color=(225, 235, 200), top_col=(70, 140, 60))
taxon("artichoke.n.02", "globe_artichoke.n.02", elong=1.1, tip=.5, widest=.45, skin="scales", color=(110, 140, 80),
      color2=(80, 100, 60), top="stem", stem_col=(110, 140, 80), height=.12)
taxon("cauliflower.n.02", "broccoli.n.02", "brussels_sprout.n.01", "cauliflower.n.01", "broccoli.n.01", elong=.85, tip=.4,
      skin="drupelets", color=(240, 235, 215), top="none", height=.18)
taxon("broccoli.n.02", "broccoli.n.01", color=(60, 120, 50))
taxon("brussels_sprout.n.01", skin="scales", color=(120, 170, 70), color2=(90, 140, 50), height=.035)
# nuts, seeds, cones
taxon("seed.n.01", "seed.n.02", "grain.n.02", "kernel.n.01", **FR, elong=1.5, widest=.4, tip=.7, top="none", color=(150, 110, 60),
      height=.01, setting="table", flat_side=.2)
taxon("nut.n.01", "edible_nut.n.01", elong=1.15, tip=.6, top="none", color=(150, 105, 60), height=.03, gloss=.4)
taxon("walnut.n.01", "pecan.n.03", skin="wrinkled", color=(175, 135, 85), elong=1.05, gloss=.15)
taxon("pecan.n.03", elong=1.6, color=(120, 70, 40))
taxon("almond.n.02", "apricot_kernel", elong=1.6, widest=.35, tip=.75, flat_side=.35, color=(185, 130, 85), skin="speckle")
taxon("acorn.n.01", elong=1.3, widest=.4, tip=.55, color=(170, 120, 60), top="cap", top_col=(130, 100, 65), gloss=.6)
taxon("hazelnut.n.02", "filbert.n.02", "chestnut.n.03", "buckeye.n.01", "conker.n.01", elong=1.0, tip=.55,
      color=(150, 90, 50), gloss=.7, top="none")
taxon("chestnut.n.03", "buckeye.n.01", "conker.n.01", color=(120, 60, 35), flat_side=.2)
taxon("peanut.n.04", "peanut.n.02", "groundnut.n.01", axis="side", bend=0, flat_side=0, elong=2.2, neck=.45, widest=.3, tip=.5, color=(210, 175, 125),
      skin="wrinkled")
taxon("cashew.n.02", axis="side", elong=2.0, bend=1.2, tip=.6, color=(235, 215, 175))
taxon("pistachio.n.02", "macadamia_nut.n.02", "brazil_nut.n.02", color=(220, 200, 150))
taxon("pine_cone", "pinecone.n.01", "cone.n.03", "strobile.n.01", **FR, elong=1.6, widest=.35, tip=.55, skin="scales",
      color=(140, 90, 50), color2=(90, 55, 30), top="stem", height=.12, setting="forest")
taxon("tuber.n.01", "rhizome.n.01", "corm.n.01", axis="side", elong=1.8, tip=.5, color=(170, 130, 85), skin="speckle", top="none",
      gloss=.2, height=.08, setting="table")
taxon("cereal.n.03", "rice.n.01", "wheat.n.02", "grain.n.02", color=(225, 200, 140))
# single leaves and other plant parts
taxon("leaf.n.01", "foliage.n.01", family="leaf", animal=False, shape="oval", height=.12, color=(90, 150, 55), setting="table")
taxon("maple_leaf", "maple leaf", family="leaf", shape="maple", color=(215, 80, 35), height=.12)
taxon("oak_leaf", "oak leaf", family="leaf", shape="oak", color=(140, 120, 50), height=.12)
taxon("frond.n.01", family="rosette", leaves=1, shape="lance", serr=.8, leaf_len=.9, leaf_w=.14, rise=1.2, droop=.6, thick=.008,
      color=(70, 140, 55), height=.6)
taxon("petal.n.01", "flower_petal.n.01", family="leaf", shape="oval", color=(240, 120, 160), height=.05, stalk=.02)
taxon("bud.n.01", **FR, elong=1.5, widest=.4, tip=.8, color=(110, 160, 70), top="calyx", top_col=(90, 140, 50), height=.03)
taxon("flower.n.02", family="flower", stems=1, leaves="none", height=.12, setting="table")
taxon("bur.n.01", "burr.n.01", **FR, skin="drupelets", color=(140, 110, 60), height=.02, top="none")


def _alias_plant_senses():
    """rule: WordNet usually lists the PLANT sense of a produce word first ("pumpkin" the vine, "peach" the tree,
    "blueberry" the shrub), but a prompt means the produce. Every plant sense of a produce word listed here gets the
    produce's merged parameters, unless it has its own entry."""
    try:
        from nltk.corpus import wordnet as wn
        wn.synsets("dog")
    except Exception:
        return
    plant = wn.synset("plant.n.02")
    keys = [k for k in dict.fromkeys(_MINE) if ".n." in k]
    # rule: not only the listed produce: every WordNet produce / edible fruit / nut lends its look to its plant sense
    for root in ("produce.n.01", "edible_fruit.n.01", "edible_nut.n.01"):
        keys += [x.name() for x in wn.synset(root).closure(lambda z: z.hyponyms())]
    for key in dict.fromkeys(keys):
        try:
            syn = wn.synset(key)
        except Exception:
            continue
        path = max(syn.hypernym_paths(), key=lambda pth: sum(x.name() in TAXA for x in pth))
        merged = {}
        for x in path:
            merged.update(TAXA.get(x.name(), {}))
        if merged.get("family") not in ("fruit", "bunch"):
            continue
        for lem in syn.lemma_names():
            for other in wn.synsets(lem, "n")[:4]:
                if other.name() in TAXA or other == syn:
                    continue
                if plant in other.closure(lambda z: z.hypernyms()):
                    TAXA[other.name()] = dict(merged, animal=False)


_alias_plant_senses()

for _w, _s in (("lime", "lime.n.06"), ("fig", "fig.n.04"), ("olive", "olive.n.04"), ("squash", "squash.n.02"),
               ("lettuce", "lettuce.n.03"), ("date", None), ("pepper", "pepper.n.04")):
    if _s:
        _taxon(_w, synset=_s)
