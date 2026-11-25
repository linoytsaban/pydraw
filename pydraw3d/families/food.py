"""Prepared food and drink families (open vocabulary).

baked    : breads, pastries, cakes, cookies, pies (shape enum + crust / frosting / topping colours)
dish     : a plate / bowl / board / steamer holding food: a mound, a liquid, a slab or a set of pieces, plus toppings
sandwich : burger, sandwich, sub, taco, wrap / burrito, hot dog (layer colours)
sweet    : lollipop, wrapped candy, chocolate bar, ice-cream cone, popsicle, jelly, candy cane, bonbon, sundae...
drink    : a vessel (mug, cup, glass, pint, wine glass, martini, flute, bottle, can, shake glass) with a liquid + garnish
fooditem : loose items: cheese wedge, egg, sausage, drumstick, ham, steak, fish fillet, bacon, meat chunk

Raw fruit / vegetables belong to the plants module. Pure code: SDF geometry + hand-written parameters.
Shared geometry helpers live here (objects.py imports them).
"""
import math
import numpy as np
from . import family, taxon
from ..models import Part, V, darker
from .. import sdf as S

GA = 2.399963   # golden angle: even scatter of toppings without randomness


# ---------------------------------------------------------------- helpers
def lighter(c, k):
    return tuple(min(255, v + (255 - v) * k) for v in c)


def mix(a, b, t):
    return tuple(x * (1 - t) + y * t for x, y in zip(a, b))


def rot_x(p, a):
    c, s = math.cos(a), math.sin(a)
    out = p.copy()
    out[:, 1] = c * p[:, 1] - s * p[:, 2]
    out[:, 2] = s * p[:, 1] + c * p[:, 2]
    return out


def rot_z(p, a):
    c, s = math.cos(a), math.sin(a)
    out = p.copy()
    out[:, 0] = c * p[:, 0] - s * p[:, 1]
    out[:, 1] = s * p[:, 0] + c * p[:, 1]
    return out


def union(ds):
    return np.minimum.reduce(ds) if len(ds) > 1 else ds[0]


def spheres(p, cs, r):
    rs = np.broadcast_to(np.asarray(r, float), (len(cs),))
    return union([S.length(p - np.asarray(c, np.float32)) - rr for c, rr in zip(cs, rs)])


def caps(p, segs, r):
    return union([S.capsule(p, a, b, r) for a, b in segs])


def bounded(fn, c, R):
    """rule (speed): a cluster of many small shapes is only evaluated near its bounding sphere (centre c, radius R)"""
    c = np.asarray(c, np.float32)

    def f(p):
        b = S.length(p - c) - R
        near = b < .05
        if not near.any():
            return b
        d = b.copy()
        d[near] = fn(p[near])
        return d
    return f


def tube(p, pts, r):
    pts = [np.asarray(q, float) for q in pts]
    return union([S.capsule(p, pts[i], pts[i + 1], r) for i in range(len(pts) - 1)])


def spiral(n, R, r0=0.0, phase=0.0):
    """n points (x, z) spread evenly over a disc of radius R (sunflower pattern)"""
    out = []
    for i in range(n):
        rr = r0 + (R - r0) * math.sqrt((i + .5) / n)
        a = phase + i * GA
        out.append((rr * math.cos(a), rr * math.sin(a)))
    return out


def present(parts, tilt, depth, height):
    """rule: flat things read only when their top faces the viewer: rotate the model about its front-bottom edge
    (z = -depth) so the top leans toward the camera by `tilt`, then rescale to height 1."""
    if not tilt:
        return parts
    h2 = height * math.cos(tilt) + 2 * depth * math.sin(tilt)
    s = 1.0 / h2
    piv = np.array([0, 0, -depth], np.float32)
    for pt in parts:
        pt.fn = (lambda f: (lambda p: f(rot_x(p / s - piv, tilt) + piv) * s))(pt.fn)
    return parts


def scale_parts(parts, s, off=(0, 0, 0)):
    """uniformly scale a model built in other units (s = output units per model unit)"""
    off = np.asarray(off, np.float32)
    for pt in parts:
        pt.fn = (lambda f: (lambda p: f(p / s - off) * s))(pt.fn)
    return parts


def prof_y(prof, r):
    """height of a lathe profile (bottom->top, top part descending in radius) at radius r: its top surface"""
    top = [(a, b) for a, b in prof if b >= max(y for _, y in prof) * .5]
    top = sorted(top)
    return float(np.interp(r, [a for a, _ in top], [b for _, b in top]))


def lumpy(d, p, amp, freq, seed=0):
    return (d + amp * (S.noise3(p * freq, seed) - .5)) * .8


# ---------------------------------------------------------------- toppings
def topping_parts(tops, surf_y, R, seed=0):
    """tops: ((kind, colour, n), ...) scattered over a disc of radius R whose surface height is surf_y(x, z).
    kinds: dots (berries, peas, chips), chunks (meat, potato), slices (tomato, cucumber, pepperoni), leaves (herbs,
    lettuce), shreds (cheese), sauce (a glossy blob), sprinkles, seeds, cherry (one on top), egg (a halved egg)."""
    parts = []
    for gi, t in enumerate(tops or ()):
        kind, col, n = t
        pts = spiral(int(n), R, phase=gi * 1.3 + seed)
        if kind == "cherry":
            y = surf_y(0.0, 0.0)
            parts.append(Part(lambda p, y=y: S.sphere(p, V(0, y + .06, 0), .09), col, spec=.9, rough=.1))
            parts.append(Part(lambda p, y=y: S.capsule(p, (0, y + .12, 0), (.06, y + .25, .02), .012), (80, 120, 40)))
            continue
        if kind == "sauce":
            y = surf_y(0.0, 0.0)
            parts.append(Part(lambda p, y=y, R=R: lumpy(S.ellipsoid(p, V(0, y, 0), V(R * .55, .07, R * .55)), p, .05, 6),
                              col, spec=.8, rough=.15))
            continue
        cs = [(x, surf_y(x, z), z) for x, z in pts]
        bc = (0, float(np.mean([c[1] for c in cs])), 0)
        if kind == "dots":
            fn = lambda p, cs=cs: spheres(p, cs, .055)
            sp, ro = .7, .25
        elif kind == "seeds":
            fn = lambda p, cs=cs: union([S.ellipsoid(p, V(*c), V(.025, .012, .015)) for c in cs])
            sp, ro = .4, .5
        elif kind == "sprinkles":
            segs = [((x - .03 * math.cos(i), y + .01, z - .03 * math.sin(i)), (x + .03 * math.cos(i), y + .01, z + .03 * math.sin(i)))
                    for i, (x, y, z) in enumerate(cs)]
            fn = lambda p, segs=segs: caps(p, segs, .014)
            sp, ro = .6, .3
        elif kind == "chunks":
            fn = lambda p, cs=cs: union([S.rbox(S.rot_y(p - V(*c), i * 1.1), V(0, 0, 0), (.07, .05, .06), .02) for i, c in enumerate(cs)])
            sp, ro = .4, .55
        elif kind == "slices":
            fn = lambda p, cs=cs: union([S.cylinder(p, V(c[0], c[1] + .015, c[2]), .11, .016, .008) for c in cs])
            sp, ro = .6, .3
        elif kind == "leaves":
            fn = lambda p, cs=cs: union([S.ellipsoid(S.rot_y(p - V(*c), i * 2.1), V(0, .01, 0), V(.12, .025, .07)) for i, c in enumerate(cs)])
            sp, ro = .3, .6
        elif kind == "shreds":
            segs = [((x - .05 * math.cos(i * 2), y + .01, z - .05 * math.sin(i * 2)), (x + .05 * math.cos(i * 2), y + .01, z + .05 * math.sin(i * 2)))
                    for i, (x, y, z) in enumerate(cs)]
            fn = lambda p, segs=segs: caps(p, segs, .018)
            sp, ro = .4, .5
        elif kind == "egg":
            fn = lambda p, cs=cs: union([S.ellipsoid(p, V(*c), V(.1, .06, .08)) for c in cs])
            parts.append(Part(bounded(fn, bc, R + .2), (250, 250, 245), spec=.5, rough=.3))
            fn = lambda p, cs=cs: union([S.sphere(p, V(c[0], c[1] + .04, c[2]), .045) for c in cs])
            sp, ro = .6, .3
        else:
            continue
        parts.append(Part(bounded(fn, bc, R + .2), col, spec=sp, rough=ro))
    return parts


# ================================================================ baked goods
BAKED_ASPECT = dict(loaf=1.9, baguette=4.2, roll=1.7, croissant=1.9, muffin=.95, cupcake=.8, cookie=1.15, pie=2.2,
                    tart=2.2, cake=1.25, slice=1.25, pretzel=1.25, bagel=1.25, donut=1.25, pastry=1.4, pancakes=1.6,
                    waffle=1.5, macaron=1.1, cinnamon_roll=1.5, bun=1.7)


@family("baked", aspect=lambda P: BAKED_ASPECT.get(P.shape, 1.3),
        shape="loaf", c2=(250, 245, 235), c3=(220, 40, 60), top=None, tiers=1, cup=(235, 225, 210), filling=(170, 40, 50),
        n_top=14, glossy=0.0)
def f_baked(P, col, inst=None):
    """shape: loaf baguette roll bun croissant muffin cupcake cookie pie tart cake slice pretzel bagel donut pastry
    pancakes waffle macaron cinnamon_roll. col: crust / dough. c2: frosting / glaze / icing / cream. c3: decoration
    (sprinkles, cherry, fruit, chips). top: None frosting glaze sprinkles seeds chips sugar cherry fruit lattice icing.
    cup: muffin / cupcake liner. filling: pie / tart / slice filling."""
    crust = tuple(col or (205, 140, 70))
    sh = P.shape
    fn = _BAKED.get(sh, _b_loaf)
    return fn(P, crust)


def _crust_part(fn, col, **kw):
    kw.setdefault("spec", .35)
    kw.setdefault("rough", .55)
    kw.setdefault("tex", "pores")
    return Part(fn, col, **kw)


def _b_loaf(P, crust):
    # rule: a loaf is a long rounded box with a domed top and lighter slashes across it
    W = 1.9 / 2 - .02
    def body(p):
        d = S.rbox(p, V(0, .3, 0), (W, .3, .46), .18)
        d = S.smin(d, S.ellipsoid(p, V(0, .55, 0), V(W - .02, .42, .45)), .12)
        return lumpy(d, p, .03, 5)
    slashes = []
    for i in range(4):
        x = -.6 + i * .4
        slashes.append(((x - .12, .93, -.22), (x + .12, .93, .22)))
    def cut(p):
        return caps(p, slashes, .045)
    parts = [_crust_part(body, crust)]
    parts.append(Part(lambda p: np.maximum(cut(p), body(p) - .012), lighter(crust, .45), spec=.2, rough=.7, tex="pores"))
    if P.top == "seeds":
        parts += topping_parts((("seeds", (240, 225, 190), 30),), lambda x, z: .95 - .4 * (x / 1.0) ** 2 if abs(x) < .9 else .6, .45)
    return parts


def _b_baguette(P, crust):
    def body(p):
        d = S.ellipsoid(p, V(0, .45, 0), V(2.08, .45, .5))
        return lumpy(d, p, .03, 4)
    slashes = [((x - .22, .84, -.12), (x + .22, .86, .12)) for x in (-1.2, -.6, 0, .6, 1.2)]
    def cut(p):
        return np.maximum(caps(p, slashes, .06), body(p) - .015)
    return [_crust_part(body, crust), Part(cut, lighter(crust, .5), rough=.7, tex="pores")]


def _b_roll(P, crust):
    def body(p):
        d = S.ellipsoid(p, V(0, .05, 0), V(.82, .95, .7))
        d = np.maximum(d, -p[:, 1])
        return lumpy(d, p, .03, 4)
    parts = [_crust_part(body, crust, spec=.55, rough=.35)]
    top = P.top if P.top is not None else ("seeds" if P.shape == "bun" else None)
    if top in ("seeds", "sugar"):
        parts += topping_parts((("seeds", (245, 235, 205), 28),),
                               lambda x, z: .05 + .95 * math.sqrt(max(0, 1 - (x / .82) ** 2 - (z / .7) ** 2)) - .005, .55)
    if top == "frosting" or top == "glaze" or top == "icing":
        parts.append(Part(lambda p: np.maximum(S.ellipsoid(p, V(0, .05, 0), V(.7, .97, .64)), .55 - p[:, 1] + .05 * np.sin(p[:, 0] * 20)),
                          P.c2, spec=.8, rough=.15))
    return parts


def _b_croissant(P, crust):
    # rule: a croissant is a crescent of overlapping lobes, fattest in the middle, horns curling toward the viewer
    lobes = []
    n = 7
    for i in range(n):
        t = (i - (n - 1) / 2) / ((n - 1) / 2)           # -1..1
        a = t * 1.25
        R = .62
        cx, cz = R * math.sin(a), .25 - R * math.cos(a) + .35
        sz = 1 - .55 * abs(t) ** 1.4
        lobes.append((cx, cz, a, sz))
    def body(p):
        d = None
        for cx, cz, a, sz in lobes:
            q = S.rot_y(p - V(cx * 1.15, .0, cz), -a)
            e = S.ellipsoid(q, V(0, .42 * sz, 0), V(.13 + .05 * sz, .44 * sz + .04, .36 * sz + .05))
            d = e if d is None else S.smin(d, e, .035)
        return np.maximum(d, -p[:, 1])
    return [_crust_part(body, crust, spec=.65, rough=.3)]


def _cup_liner(P, top_y=.42, r0=.3, r1=.4):
    def liner(p):
        r = np.sqrt(p[:, 0] ** 2 + p[:, 2] ** 2)
        ang = np.arctan2(p[:, 2], p[:, 0])
        rr = r0 + (r1 - r0) * np.clip(p[:, 1] / top_y, 0, 1)
        d = r - rr - .012 * np.cos(ang * 18)
        return np.maximum(np.maximum(d, -p[:, 1]), p[:, 1] - top_y) * .85
    return Part(liner, P.cup, spec=.4, rough=.4)


def _b_muffin(P, crust):
    def dome(p):
        d = S.ellipsoid(p, V(0, .55, 0), V(.5, .42, .5))
        d = np.maximum(d, .36 - p[:, 1])
        return lumpy(d, p, .06, 6)
    parts = [_cup_liner(P, .45, .33, .42), _crust_part(dome, crust, spec=.4, rough=.45)]
    top = P.top or "chips"
    if top in ("chips", "fruit", "dots"):
        parts += topping_parts((("dots", P.c3, 9),), lambda x, z: .55 + .42 * math.sqrt(max(0, 1 - (x / .5) ** 2 - (z / .5) ** 2)) - .02, .35)
    elif top == "sugar":
        parts += topping_parts((("seeds", (250, 250, 250), 30),), lambda x, z: .55 + .42 * math.sqrt(max(0, 1 - (x / .5) ** 2 - (z / .5) ** 2)), .4)
    return parts


def _b_cupcake(P, crust):
    prof = [(.0, .38), (.4, .38), (.43, .44), (.4, .5), (.36, .54), (.37, .6), (.3, .66), (.29, .72), (.2, .78),
            (.18, .84), (.08, .9), (.02, .93)]
    def frost(p):
        ang = np.arctan2(p[:, 2], p[:, 0])
        # rule: piped frosting is a swirl: a spiral ridge winding up the cone
        d = S.lathe(p, prof) - .02 * np.sin(ang + p[:, 1] * 40)
        return d * .75
    parts = [_cup_liner(P, .42, .27, .36),
             Part(lambda p: S.cylinder(p, V(0, .41, 0), .37, .04, .03), crust, tex="pores"),
             Part(frost, P.c2, spec=.45, rough=.35)]
    top = P.top or "sprinkles"
    sy = lambda x, z: prof_y(prof, math.hypot(x, z)) + .01
    if top in ("sprinkles", "frosting"):
        parts += topping_parts((("sprinkles", P.c3, 16), ("sprinkles", (80, 170, 230), 12)), sy, .32)
    if top in ("cherry", "sprinkles", "frosting"):
        parts.append(Part(lambda p: S.sphere(p, V(0, .97, 0), .075), (210, 30, 45), spec=.9, rough=.1))
    return parts


def _b_cookie(P, crust):
    # rule: a cookie alone is a sliver from table height: stack three and lean the top one so its face shows
    parts = []
    cs = []
    def stack(p):
        d = union([S.cylinder(p, V(.03 * (i % 2), .07 + i * .14, .02 * i), .5, .065, .05) for i in range(2)])
        q = rot_x(p - V(0, .5, -.05), .55)
        return np.minimum(d, S.cylinder(q, V(0, 0, 0), .5, .065, .05))
    def body(p):
        return lumpy(stack(p), p, .03, 8)
    parts.append(_crust_part(body, crust, spec=.25, rough=.65))
    top = P.top or "chips"
    if top in ("chips", "dots", "fruit"):
        pts = spiral(10, .4)
        def chips(p):
            q = rot_x(p - V(0, .5, -.05), .55)
            return union([S.ellipsoid(q, V(x, .065, z), V(.05, .03, .045)) for x, z in pts])
        parts.append(Part(bounded(chips, (0, .5, -.05), .6), P.c3 if top != "chips" else (75, 45, 30), spec=.5, rough=.35))
    elif top in ("icing", "frosting", "glaze", "sprinkles"):
        parts.append(Part(lambda p: (lambda q: S.cylinder(q, V(0, .06, 0), .42, .02, .02))(rot_x(p - V(0, .5, -.05), .55)), P.c2, spec=.7, rough=.2))
    return parts


def _pie_dish(rim_y):
    prof = [(0, 0), (.85, 0), (1.05, rim_y), (1.12, rim_y), (1.12, rim_y + .03), (0, rim_y + .03)]
    return lambda p: np.maximum(S.lathe(p, prof), -(S.lathe(p, [(0, .05), (.83, .05), (1.02, rim_y + .05), (0, rim_y + .05)])))


def _b_pie(P, crust):
    rim = .5
    tart = P.shape == "tart"
    if tart:
        rim = .35
    def dish(p):
        if tart:   # rule: a tart shell is fluted
            r = np.sqrt(p[:, 0] ** 2 + p[:, 2] ** 2)
            ang = np.arctan2(p[:, 2], p[:, 0])
            d = np.maximum(np.maximum(r - 1.08 - .02 * np.cos(ang * 28), -p[:, 1]), p[:, 1] - rim)
            return np.maximum(d, -(np.maximum(r - .98, .1 - p[:, 1]))) * .85
        return _pie_dish(rim)(p)
    parts = []
    if not tart:
        parts.append(Part(dish, (205, 205, 210), spec=.8, rough=.25))
    else:
        parts.append(_crust_part(dish, crust))
    fill_y = rim + (.1 if not tart else -.02)
    def filling(p):
        return lumpy(S.cylinder(p, V(0, fill_y - .1, 0), 1.0, .1, .05), p, .04, 5)
    parts.append(Part(filling, P.filling, spec=.8, rough=.2))
    if not tart:
        def rimf(p):
            ang = np.arctan2(p[:, 2], p[:, 0])
            # rule: a crimped crust edge (a wavy torus)
            return S.torus(p, V(0, rim + .07, 0), 1.03, .1 + .025 * np.sin(ang * 22)) * .85
        parts.append(_crust_part(rimf, crust))
        top = P.top or "lattice"
        if top == "lattice":
            def lat(p):
                d = 1e9
                for i in range(-2, 3):
                    d = np.minimum(d, S.rbox(p, V(i * .36, fill_y + .02, 0), (.07, .04, 1.0), .03))
                    d = np.minimum(d, S.rbox(p, V(0, fill_y + .04, i * .36), (1.0, .04, .07), .03))
                return np.maximum(d, np.sqrt(p[:, 0] ** 2 + p[:, 2] ** 2) - 1.02)
            parts.append(_crust_part(lat, lighter(crust, .1)))
        elif top == "crust":
            parts.append(_crust_part(lambda p: lumpy(S.ellipsoid(p, V(0, rim, 0), V(1.02, .42, 1.02)), p, .04, 4), crust))
        elif top in ("cream", "frosting", "meringue"):
            parts.append(Part(lambda p: lumpy(S.ellipsoid(p, V(0, fill_y, 0), V(.95, .38, .95)), p, .1, 5), P.c2, spec=.4, rough=.4))
    else:
        top = P.top or "fruit"
        if top in ("fruit", "dots", "cherry"):
            parts += topping_parts((("dots", P.c3, 22),), lambda x, z: fill_y + .02, .85)
        elif top == "slices":
            parts += topping_parts((("slices", P.c3, 12),), lambda x, z: fill_y, .75)
    s = 1.0 / (rim + .45)
    parts = scale_parts(parts, s)
    return present(parts, .38, 1.12 * s, 1.0)


def _b_cake(P, crust):
    tiers = max(1, int(P.tiers))
    H = .82 / tiers
    radii = [.6 - .16 * i for i in range(tiers)]
    frost = crust   # rule: the colour named for a cake is its frosting
    def body(p):
        return union([S.cylinder(p, V(0, .06 + H * (i + .5), 0), r, H / 2 - .005, .04) for i, r in enumerate(radii)])
    def drip(p):
        r = np.sqrt(p[:, 0] ** 2 + p[:, 2] ** 2)
        ang = np.arctan2(p[:, 2], p[:, 0])
        ds = []
        for i, R in enumerate(radii):
            top = .06 + H * (i + 1)
            L = .04 + .14 * np.clip(np.sin(ang * 9 + i), 0, 1) ** 3
            c = S.cylinder(p, V(0, top - H / 2 + .01, 0), R + .015, H / 2, .05)
            ds.append(np.maximum(c, (top - L - p[:, 1]) * .5))
        return union(ds)
    parts = [Part(lambda p: S.cylinder(p, V(0, .03, 0), .75, .03, .015), (236, 236, 240), spec=.8, rough=.15),
             Part(body, frost, spec=.35, rough=.45),
             Part(drip, P.c2, spec=.7, rough=.2)]
    topy = .06 + H * tiers
    top = P.top or "cherry"
    rt = radii[-1]
    if top in ("cherry", "fruit", "frosting"):
        cs = [(rt * .62 * math.cos(a), topy + .05, rt * .62 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 7)[:-1] + .3]
        parts.append(Part(lambda p: spheres(p, cs, .065), P.c3, spec=.9, rough=.12))
    if top == "candles":
        cand = [(-.15, topy, -.05), (0, topy, .08), (.15, topy, -.05)]
        parts.append(Part(lambda p: union([S.cylinder(p, V(x, y + .1, z), .022, .1, .01) for x, y, z in cand]), (120, 180, 240)))
        parts.append(Part(lambda p: union([S.ellipsoid(p, V(x, y + .25, z), V(.028, .05, .028)) for x, y, z in cand]), (255, 200, 80), emit=.9))
    if top == "sprinkles":
        parts += topping_parts((("sprinkles", P.c3, 24), ("sprinkles", (90, 170, 230), 18)), lambda x, z: topy, rt - .06)
    return parts


def _b_slice(P, crust):
    # rule: a slice of cake shows its layers: a wedge with the point toward the viewer, cream between sponge layers
    tri = [(-.55, .5), (.55, .5), (0, -.55)]       # in (x, z)
    def wedge(p, y0, y1, grow=0.0):
        d2 = S.polygon2d(p[:, 0], p[:, 2], tri) - grow
        dy = np.abs(p[:, 1] - (y0 + y1) / 2) - (y1 - y0) / 2
        w = np.stack([d2, dy], -1)
        return np.minimum(np.maximum(w[:, 0], w[:, 1]), 0) + S.length(np.maximum(w, 0))
    layers = [(.0, .28), (.32, .6)]
    creams = [(.27, .33), (.59, .66)]
    parts = [Part(lambda p: union([wedge(p, a, b) for a, b in layers]), crust, spec=.2, rough=.7, tex="pores"),
             Part(lambda p: union([wedge(p, a, b, .004) for a, b in creams]) , P.c2, spec=.5, rough=.35),
             Part(lambda p: wedge(p, .64, .72, .006) - .01, P.c2, spec=.5, rough=.35)]
    top = P.top or "cherry"
    if top in ("cherry", "fruit"):
        parts.append(Part(lambda p: S.sphere(p, V(0, .84, .2), .11), P.c3, spec=.9, rough=.12))
        parts.append(Part(lambda p: lumpy(S.ellipsoid(p, V(0, .74, .2), V(.13, .08, .13)), p, .04, 12), (252, 250, 245), spec=.4, rough=.4))
    return parts


def _b_pretzel(P, crust):
    # rule: the pretzel knot: a big lower loop, two arms crossing in the middle, ends resting on the loop
    pts = [(-.2, .22, -.02), (.0, .42, .06), (.22, .62, 0), (.38, .82, 0), (.56, .72, 0), (.6, .45, 0), (.45, .18, 0),
           (.2, .08, 0), (-.2, .08, 0), (-.45, .18, 0), (-.6, .45, 0), (-.56, .72, 0), (-.38, .82, 0), (-.22, .62, 0),
           (.0, .42, -.06), (.2, .22, -.02)]
    def body(p):
        return tube(p, pts, .085)
    salt = [(x * .97, y + .06, z - .08) for x, y, z in pts[1:-1:2]] + [(x, y - .07, z - .07) for x, y, z in pts[2:-1:3]]
    parts = [_crust_part(body, crust, spec=.8, rough=.2)]
    parts.append(Part(bounded(lambda p: union([S.rbox(p, V(*c), (.018, .018, .018), .005) for c in salt]), (0, .45, 0), .75),
                      (250, 250, 250), spec=.3, rough=.6))
    return scale_parts(parts, 1 / .92, (0, -.0, 0))


def _b_ring(P, crust):
    # bagel / donut: a torus leaning back toward the viewer so the hole reads
    donut = P.shape == "donut"
    Rm, r0 = .5, (.28 if donut else .26)
    tilt = .55
    c = (0, (Rm + r0) * math.sin(tilt) + r0 * math.cos(tilt), 0)
    fr = lambda p: rot_x(p - V(*c), tilt)
    parts = [_crust_part(lambda p: S.torus(fr(p), V(0, 0, 0), Rm, r0), crust, spec=.5 if not donut else .3, rough=.4)]
    top = P.top or ("glaze" if donut else "seeds")
    if top in ("glaze", "frosting", "icing", "sprinkles"):
        def icing(p):
            q = fr(p)
            ang = np.arctan2(q[:, 2], q[:, 0])
            d = S.torus(q, V(0, 0, 0), Rm, r0 + .03)
            return np.maximum(d, (-.02 - .06 * np.sin(ang * 7) - q[:, 1]) * .5)
        parts.append(Part(icing, P.c2, spec=.8, rough=.15))
        if top == "sprinkles" or donut:
            pts = [((Rm + .1 * math.sin(i * 2.3)) * math.cos(i * GA), r0 + .02, (Rm + .1 * math.sin(i * 2.3)) * math.sin(i * GA)) for i in range(30)]
            segs = [((x - .03 * math.sin(i), y, z - .03 * math.cos(i)), (x + .03 * math.sin(i), y, z + .03 * math.cos(i))) for i, (x, y, z) in enumerate(pts)]
            parts.append(Part(bounded(lambda p: caps(fr(p), segs, .016), c, Rm + r0 + .2), P.c3, spec=.6, rough=.3))
    elif top == "seeds":
        pts = [((Rm + .14 * math.sin(i * 2.3)) * math.cos(i * GA), r0 - .02, (Rm + .14 * math.sin(i * 2.3)) * math.sin(i * GA)) for i in range(34)]
        parts.append(Part(bounded(lambda p: union([S.ellipsoid(fr(p), V(*q), V(.025, .012, .016)) for q in pts]), c, Rm + r0 + .2),
                          (245, 235, 205), spec=.3, rough=.6))
    h = c[1] + (Rm + r0) * math.sin(tilt) + r0
    return scale_parts(parts, 1 / h)


def _b_pastry(P, crust):
    def body(p):
        d = S.rbox(p, V(0, .3, 0), (.62, .3, .55), .22)
        return lumpy(d, p, .05, 5)
    parts = [_crust_part(body, crust, spec=.6, rough=.3)]
    parts.append(Part(lambda p: lumpy(S.ellipsoid(p, V(0, .58, 0), V(.3, .12, .28)), p, .04, 8), P.filling, spec=.9, rough=.1))
    segs = [((-.5, .62, -.4 + i * .2), (.5, .62, -.3 + i * .2)) for i in range(5)]
    parts.append(Part(lambda p: np.maximum(caps(p, segs, .022), body(p) - .02), P.c2, spec=.7, rough=.2))
    return parts


def _b_pancakes(P, crust):
    n = 5
    def stack(p):
        return union([S.cylinder(p, V(.02 * math.sin(i * 2), .08 + i * .15, 0), .72, .07, .06) for i in range(n)])
    topy = .08 + (n - 1) * .15 + .07
    parts = [_crust_part(lambda p: lumpy(stack(p), p, .02, 6), crust, spec=.3, rough=.6)]
    def syrup(p):
        r = np.sqrt(p[:, 0] ** 2 + p[:, 2] ** 2)
        ang = np.arctan2(p[:, 2], p[:, 0])
        d = S.cylinder(p, V(0, topy - .02, 0), .6 + .08 * np.sin(ang * 5), .04, .04)
        drips = union([S.capsule(p, (.73 * math.cos(a), topy - .03, .73 * math.sin(a)), (.74 * math.cos(a), topy - .2 - .1 * (k % 2), .74 * math.sin(a)), .035)
                       for k, a in enumerate((-1.9, -1.4, -1.0, -2.4))])
        return np.minimum(d * .9, drips)
    parts.append(Part(syrup, P.c2 if P.c2 != (250, 245, 235) else (150, 75, 20), spec=1.0, rough=.06))
    parts.append(Part(lambda p: S.rbox(p, V(0, topy + .06, 0), (.12, .06, .1), .03), (250, 225, 120), spec=.6, rough=.3))
    return parts


def _b_waffle(P, crust):
    parts = [_crust_part(lambda p: np.maximum(S.rbox(p, V(0, .1, 0), (.7, .1, .6), .05), -_waffle_pockets(p)), crust, spec=.4, rough=.45)]
    parts.append(Part(lambda p: S.rbox(p, V(0, .22, 0), (.1, .05, .09), .03), (250, 225, 120), spec=.6, rough=.3))
    parts += topping_parts((("dots", P.c3, 6),), lambda x, z: .22, .45)
    return present(parts, .75, .6, .27)


def _waffle_pockets(p):
    gx = np.abs(((p[:, 0] + 10.1) % .2) - .1)
    gz = np.abs(((p[:, 2] + 10.1) % .2) - .1)
    sq = np.maximum(gx, gz) - .07
    return np.maximum(sq, .13 - p[:, 1])


def _b_macaron(P, crust):
    shell = crust
    parts = [Part(lambda p: np.minimum(np.maximum(S.ellipsoid(p, V(0, .3, 0), V(.52, .3, .52)), p[:, 1] - .38),
                                                         np.maximum(S.ellipsoid(p, V(0, .58, 0), V(.52, .4, .52)), .58 - p[:, 1])),
                  shell, spec=.4, rough=.4),
             Part(lambda p: S.cylinder(p, V(0, .48, 0), .47, .09, .06), P.c2, spec=.4, rough=.5)]
    return present(parts, .5, .52, 1.0)


def _b_cinnamon(P, crust):
    def sp(p):
        r = np.sqrt(p[:, 0] ** 2 + p[:, 2] ** 2)
        ang = np.arctan2(p[:, 2], p[:, 0])
        # rule: a spiral (r - k * angle, periodic) shows the rolled dough on the top face
        return np.abs(((r - .1 * ang / math.pi) % .2) - .1)
    def body(p):
        return S.cylinder(p, V(0, .35, 0), .72, .35, .14)
    parts = [_crust_part(body, crust, spec=.5, rough=.4)]
    parts.append(Part(lambda p: np.maximum(np.maximum(body(p) - .012, (sp(p) - .028) * .7), .62 - p[:, 1]), darker(crust, .6), spec=.5, rough=.4))
    segs = [((-.55, .72, -.35 + i * .23), (.55, .72, -.25 + i * .2)) for i in range(4)]
    parts.append(Part(lambda p: caps(p, segs, .03), P.c2, spec=.7, rough=.2))
    return present(parts, .45, .72, .75)


_BAKED = dict(loaf=_b_loaf, baguette=_b_baguette, roll=_b_roll, bun=_b_roll, croissant=_b_croissant, muffin=_b_muffin,
              cupcake=_b_cupcake, cookie=_b_cookie, pie=_b_pie, tart=_b_pie, cake=_b_cake, slice=_b_slice,
              pretzel=_b_pretzel, bagel=_b_ring, donut=_b_ring, pastry=_b_pastry, pancakes=_b_pancakes,
              waffle=_b_waffle, macaron=_b_macaron, cinnamon_roll=_b_cinnamon)


# ================================================================ dish
@family("dish", aspect=lambda P: {"plate": 2.4, "bowl": 1.8, "board": 2.6, "steamer": 1.8, "none": 1.6, "pan": 2.6,
                                  "basket": 1.8, "glass": 1.0}.get(P.vessel, 2.0),
        vessel="plate", vcol=(242, 241, 236), food="mound", fh=.85, fr=.62, ftex="lumpy", fcol2=None,
        tops=(), piece="ball", n_pieces=5, pcol2=(245, 245, 240), garnish=None)
def f_dish(P, col, inst=None):
    """A vessel holding food. vessel: plate bowl board steamer pan basket none. food: mound (pasta, rice, salad),
    liquid (soup, stew, curry), slab (steak, fillet, omelette), pieces (sushi, dumplings, meatballs, eggs, wings),
    none. col: the food's main colour; fcol2: second colour (noodle strands, grill marks, pattern).
    ftex: lumpy smooth noodles grain leaves grill. tops: ((kind, colour, n), ...) see topping_parts.
    piece: roll nigiri dumpling ball egg chunk wing shrimp. garnish: herb lemon None."""
    food = tuple(col or (210, 170, 100))
    v = P.vessel
    parts = []
    # ---- vessel: returns surface height where food sits, the food radius and the vessel's top
    if v == "plate":
        Rv = 1.2
        prof = [(0, 0), (.7, 0), (.74, .03), (1.2, .1), (1.2, .125), (1.16, .125), (.74, .065), (0, .065)]
        parts.append(Part(lambda p: S.lathe(p, prof), P.vcol, spec=.85, rough=.12))
        base, Rf = .065, .78
    elif v in ("bowl", "steamer", "basket"):
        Rv = .9
        if v == "steamer":   # rule: a bamboo steamer is a short straight drum of woven slats
            parts.append(Part(lambda p: np.maximum(S.cylinder(p, V(0, .27, 0), .9, .27, .02), -S.cylinder(p, V(0, .35, 0), .84, .3)),
                              P.vcol if P.vcol != (242, 241, 236) else (215, 180, 120), spec=.2, rough=.7, tex="wood"))
            parts.append(Part(lambda p: S.torus(p, V(0, .5, 0), .9, .04), (180, 140, 85), rough=.7, tex="wood"))
            base, Rf = .1, .65
        else:
            outer = [(0, 0), (.42, 0), (.45, .05), (.72, .22), (.88, .45), (.92, .62), (0, .62)]
            inner = [(0, .1), (.4, .1), (.66, .24), (.82, .45), (.86, .63), (0, .7)]
            col_b = P.vcol if v == "bowl" else (190, 150, 95)
            parts.append(Part(lambda p: np.maximum(S.lathe(p, outer), -S.lathe(p, inner)), col_b, spec=.85 if v == "bowl" else .2,
                              rough=.12 if v == "bowl" else .7, tex=None if v == "bowl" else "wood"))
            base, Rf = .3, .72
    elif v == "board":
        Rv = 1.3
        parts.append(Part(lambda p: S.rbox(p, V(0, .06, 0), (1.3, .06, .6), .03), P.vcol if P.vcol != (242, 241, 236) else (190, 140, 90),
                          spec=.25, rough=.6, tex="wood"))
        base, Rf = .12, 1.1
    elif v == "pan":
        Rv = 1.0
        parts.append(Part(lambda p: np.maximum(S.cylinder(p, V(0, .14, 0), 1.0, .14, .03), -S.cylinder(p, V(0, .22, 0), .94, .14)),
                          (55, 55, 60), spec=.7, rough=.3))
        parts.append(Part(lambda p: S.capsule(p, (-.95, .2, .0), (-1.6, .32, 0), .06), (40, 35, 32), spec=.5, rough=.4))
        base, Rf = .08, .9
    else:
        Rv, base, Rf = .8, 0.0, .78
    Rf = Rf * P.fr / .62 if P.food != "pieces" else Rf
    fh = P.fh
    f2 = tuple(P.fcol2) if P.fcol2 else darker(food, .75)
    kind = P.food
    surf = lambda x, z: base + .05
    if kind == "mound":
        H = fh - base
        def mound(p):
            r = np.sqrt(p[:, 0] ** 2 + p[:, 2] ** 2)
            d = S.ellipsoid(p, V(0, base, 0), V(Rf, H, Rf))
            d = np.maximum(d, base - .02 - p[:, 1])
            if P.ftex == "noodles":   # rule: pasta reads as swirled strands: a ridged spiral on the mound
                ang = np.arctan2(p[:, 2], p[:, 0])
                d = d - .025 * np.abs(np.sin(r * 30 + ang * 2 + 2 * S.noise3(p * 4)))
                return d * .7
            if P.ftex == "leaves":
                return (d + .09 * (S.fbm(p * 6, 2) - .5)) * .7
            if P.ftex == "grain":
                return (d + .02 * (S.noise3(p * 40) - .5)) * .8
            if P.ftex == "smooth":
                return d
            return lumpy(d, p, .07, 6)
        tex = {"leaves": "leaves", "grain": "speckle", "noodles": None}.get(P.ftex, "pores")
        pat = ("stripes", f2, 2.5) if P.ftex == "noodles" else None
        parts.append(Part(mound, food, spec=.45 if P.ftex != "leaves" else .25, rough=.4, tex=tex, pat=pat))
        surf = lambda x, z: base + H * math.sqrt(max(0.0, 1 - (x * x + z * z) / Rf ** 2)) - .01
        topR = Rf * .8
    elif kind == "liquid":
        level = .55 if v in ("bowl", "basket") else base + .08
        if v == "steamer":
            level = .4
        Rl = .84 if v in ("bowl", "basket") else Rf
        if v in ("bowl", "basket"):
            # rule: the liquid fills the bowl's inner profile up to the level (never pokes through the wall)
            lp = [(0, .1), (.4, .1), (.66, .24), (.82, .45), (.832, level), (0, level)]
            liquid = lambda p: S.lathe(p, lp)
        else:
            def liquid(p):
                return S.cylinder(p, V(0, (level + base) / 2, 0), Rl, (level - base) / 2 + .01, .02)
        parts.append(Part(liquid, food, spec=.8, rough=.12))
        surf = lambda x, z: level
        topR = Rl * .8
    elif kind == "slab":
        sy = base + .2
        def slab(p):
            q = S.rot_y(p, .3)
            d = S.ellipsoid(q, V(0, sy, 0), V(Rf * .95, .16, Rf * .68))
            d = np.maximum(d, base - p[:, 1])
            return lumpy(d, p, .04, 4)
        pat = None
        if P.ftex == "grill":   # rule: grill marks are diagonal dark bars on the top
            parts.append(Part(lambda p: np.maximum(slab(p) - .01, (np.abs(((p[:, 0] + p[:, 2] + 10) % .26) - .13) - .03) * .7),
                              darker(food, .45), spec=.3, rough=.6))
        parts.insert(len(parts) - (1 if P.ftex == "grill" else 0), Part(slab, food, spec=.55, rough=.35, tex="pores", pat=pat))
        surf = lambda x, z: sy + .14
        topR = Rf * .5
    elif kind == "block":
        # rule: layered bakes (lasagna, casserole slice, cake bars) show stripes of layers on a squared block
        bh = .42
        blk = lambda p: lumpy(S.rbox(S.rot_y(p, .35), V(0, base + bh / 2, 0), (Rf * .75, bh / 2, Rf * .5), .05), p, .02, 8)
        parts.append(Part(blk, food, spec=.5, rough=.35, pat=("bands", f2, 2.2)))
        parts.append(Part(lambda p: lumpy(S.rbox(S.rot_y(p, .35), V(0, base + bh + .01, 0), (Rf * .76, .03, Rf * .51), .03), p, .05, 9), lighter(f2, .2), spec=.6, rough=.3))
        surf = lambda x, z: base + bh + .03
        topR = Rf * .4
    elif kind == "pieces":
        parts += _pieces(P, food, base, Rf, Rv)
        surf = lambda x, z: base + .3
        topR = 0
    else:
        topR = Rf
    if P.tops and topR > 0:
        parts += topping_parts(P.tops, surf, topR)
    if P.garnish == "herb":
        y = surf(0.0, 0.0)
        segs = [V(.0, y + .02, 0), V(.06, y + .07, -.02)]
        parts.append(Part(lambda p: union([S.ellipsoid(S.rot_y(p - V(.06 * math.cos(a), y + .06, .06 * math.sin(a)), -a), V(.04, 0, 0), V(.08, .02, .04))
                                           for a in (0, 2.1, 4.2)]), (60, 140, 50), spec=.3, rough=.5))
    elif P.garnish == "lemon":
        x0 = Rf * .7
        y = surf(x0 * .7, -x0 * .7)
        parts.append(Part(lambda p: S.cylinder(rot_x(p - V(x0 * .7, y + .08, -x0 * .7), 1.2), V(0, 0, 0), .14, .02, .01), (245, 220, 60), spec=.6, rough=.3))
    # normalise to height 1
    top = max(fh, base + .4) if kind in ("mound",) else (.66 if v in ("bowl", "basket") else (.56 if v == "steamer" else base + .45))
    if kind == "pieces":
        top = base + _PIECE_H.get(P.piece, .35)
    if kind == "block":
        top = base + .5
    if v == "plate":
        top = max(top, .5)
    return scale_parts(parts, 1.0 / top)


_PIECE_H = dict(slice=.32, roll=.32, nigiri=.3, dumpling=.36, ball=.3, egg=.12, chunk=.25, wing=.3, shrimp=.25, cookie=.15)


def _pieces(P, food, base, Rf, Rv):
    n = max(1, int(P.n_pieces))
    k = P.piece
    # arrange in a ring (plate / steamer / bowl) or a row (board)
    if P.vessel == "board":
        cs = [(-Rf + (2 * Rf) * (i + .5) / n, base, 0.0) for i in range(n)]
    elif n == 1:
        cs = [(0, base, 0)]
    else:
        rr = Rf * (.55 if n <= 4 else .62)
        cs = [(rr * math.cos(a), base, rr * math.sin(a)) for a in np.linspace(0, 2 * math.pi, n + (0 if n < 6 else -1), endpoint=False) + .4]
        if n >= 6:
            cs.append((0, base, 0))
    c2 = tuple(P.pcol2)
    parts = []
    bc, BR = (0, base + .2, 0), Rv + .3
    if k == "roll":   # sushi maki: dark nori wall, white rice ring, coloured centre
        h = .3
        parts.append(Part(bounded(lambda p: union([S.cylinder(p, V(x, y + h / 2, z), .17, h / 2, .02) for x, y, z in cs]), bc, BR), (30, 45, 35), spec=.4, rough=.4))
        parts.append(Part(bounded(lambda p: union([S.cylinder(p, V(x, y + h / 2 + .006, z), .145, h / 2, .02) for x, y, z in cs]), bc, BR), (250, 248, 240), tex="speckle", rough=.6))
        parts.append(Part(bounded(lambda p: union([S.cylinder(p, V(x, y + h / 2 + .01, z), .06, h / 2, .01) for x, y, z in cs]), bc, BR), food, spec=.7, rough=.2))
    elif k == "nigiri":
        parts.append(Part(bounded(lambda p: union([S.rbox(p, V(x, y + .1, z), (.18, .1, .1), .08) for x, y, z in cs]), bc, BR), (250, 248, 240), tex="speckle", rough=.6))
        parts.append(Part(bounded(lambda p: union([S.rbox(p, V(x, y + .22, z), (.22, .035, .12), .03) for x, y, z in cs]), bc, BR), food, spec=.8, rough=.2, pat=("bands", lighter(food, .4), 1.6)))
    elif k == "dumpling":
        def dump(p):
            ds = []
            for i, (x, y, z) in enumerate(cs):
                q = S.rot_y(p - V(x, y, z), i * .9)
                d = np.maximum(S.ellipsoid(q, V(0, 0, 0), V(.22, .26, .17)), -q[:, 1])
                # rule: a pleated crest along the top
                crest = S.capsule(q, (-.16, .2, 0), (.16, .2, 0), .035 + .012 * np.sin(q[:, 0] * 60))
                ds.append(S.smin(d, crest, .04))
            return union(ds) * .9
        parts.append(Part(bounded(dump, bc, BR), food, spec=.6, rough=.3))
    elif k == "slice":   # sashimi / carpaccio: thin slices fanned in a row, overlapping
        def sl(p):
            return union([S.rbox(rot_z(S.rot_y(p - V(x * .8, y + .12, z * .6), .2), .5), V(0, 0, 0), (.06, .14, .2), .04) for x, y, z in cs])
        parts.append(Part(bounded(sl, bc, BR), food, spec=.8, rough=.15, pat=("stripes", lighter(food, .45), 2.5)))
    elif k == "egg":   # fried eggs: flat irregular white + a yolk dome
        def white(p):
            return union([lumpy(S.ellipsoid(p, V(x, y, z), V(.36, .05, .3)), p, .12, 5) for x, y, z in cs])
        parts.append(Part(bounded(white, bc, BR), c2, spec=.6, rough=.25))
        parts.append(Part(bounded(lambda p: union([S.ellipsoid(p, V(x + .03, y + .04, z), V(.13, .08, .13)) for x, y, z in cs]), bc, BR), food, spec=.9, rough=.1))
    elif k == "wing":
        parts.append(Part(bounded(lambda p: union([S.capsule(S.rot_y(p - V(x, y + .12, z), i * 1.3), (-.18, 0, 0), (.18, .03, 0), .11 - .03 * 0) for i, (x, y, z) in enumerate(cs)]), bc, BR),
                          food, spec=.8, rough=.2, tex="pores"))
    elif k == "shrimp":
        parts.append(Part(bounded(lambda p: union([S.torus(rot_x(p - V(x, y + .1, z), 1.4), V(0, 0, 0), .13, .07) for x, y, z in cs]), bc, BR),
                          food, spec=.7, rough=.25, pat=("bands", c2, 2.0)))
    elif k == "chunk":
        parts.append(Part(bounded(lambda p: union([lumpy(S.rbox(S.rot_y(p - V(x, y + .12, z), i), V(0, 0, 0), (.16, .12, .13), .05), p, .05, 7) for i, (x, y, z) in enumerate(cs)]), bc, BR),
                          food, spec=.5, rough=.4, tex="pores"))
    else:   # balls: meatballs, rice balls, falafel, truffles
        parts.append(Part(bounded(lambda p: union([lumpy(S.sphere(p, V(x, y + .15, z), .16), p, .04, 10) for x, y, z in cs]), bc, BR),
                          food, spec=.5, rough=.4, tex="pores"))
    return parts


# ================================================================ sandwich family
@family("sandwich", aspect=lambda P: {"burger": 1.25, "sandwich": 1.5, "sub": 2.8, "hotdog": 2.8, "taco": 1.7,
                                      "wrap": 2.4, "toast": 1.2}.get(P.kind, 1.5),
        kind="burger", fill=((110, 65, 40), (250, 200, 60), (90, 170, 60), (215, 50, 45)), seeds=1)
def f_sandwich(P, col, inst=None):
    """kind: burger sandwich sub hotdog taco wrap toast. col: the bread / shell / tortilla. fill: filling colours
    (patty/meat, cheese, lettuce, tomato...)."""
    bread = tuple(col or (215, 160, 85))
    f = list(P.fill) + [(200, 60, 50)] * 4
    k = P.kind
    parts = []
    if k == "burger":
        bot = lambda p: np.maximum(S.cylinder(p, V(0, .1, 0), .6, .1, .07), 0)
        parts.append(_crust_part(bot, bread, spec=.5, rough=.35))
        y = .2
        parts.append(Part(lambda p: lumpy(S.cylinder(p, V(0, y + .09, 0), .63, .08, .05), p, .04, 8), f[0], spec=.3, rough=.6, tex="pores"))
        # rule: the cheese is a square slice whose corners droop over the round patty
        def cheese(p):
            q = S.rot_y(p - V(0, y + .19, 0), .5)
            d = S.rbox(q, V(0, 0, 0), (.56, .018, .56), .01)
            r = np.sqrt(q[:, 0] ** 2 + q[:, 2] ** 2)
            q2 = q.copy()
            q2[:, 1] += .25 * np.clip(r - .5, 0, 1) ** 1.2
            return S.rbox(q2, V(0, 0, 0), (.56, .018, .56), .01) * .7
        parts.append(Part(cheese, f[1], spec=.6, rough=.3))
        parts.append(Part(lambda p: (S.cylinder(p, V(0, y + .24, 0), .66, .03, .02) + .05 * (S.noise3(p * 6) - .5)) * .7, f[2], spec=.3, rough=.5, tex="leaves"))
        parts.append(Part(lambda p: S.cylinder(p, V(0, y + .3, 0), .55, .035, .02), f[3], spec=.7, rough=.25))
        top = lambda p: np.maximum(S.ellipsoid(p, V(0, y + .33, 0), V(.62, .5, .62)), y + .33 - p[:, 1])
        parts.append(_crust_part(top, bread, spec=.65, rough=.3))
        if P.seeds:
            parts += topping_parts((("seeds", (248, 238, 210), 22),), lambda x, z: y + .33 + .5 * math.sqrt(max(0, 1 - (x * x + z * z) / .62 ** 2)) - .005, .42)
        return scale_parts(parts, 1 / (y + .83))
    if k in ("sandwich", "toast"):
        # rule: two square slices, pale crumb faces, brown crust rims; fillings poke out between them
        def slice_(y):
            return lambda p: S.rbox(p, V(0, y, 0), (.62, .08, .58), .06)
        def crust_(y):
            return lambda p: np.maximum(S.rbox(p, V(0, y, 0), (.64, .082, .6), .06), -S.rbox(p, V(0, y, 0), (.6, .2, .56), .03))
        parts.append(Part(slice_(.08), lighter(bread, .55), spec=.2, rough=.7, tex="pores"))
        parts.append(_crust_part(crust_(.08), darker(bread, .9)))
        if k == "toast":
            parts.append(Part(lambda p: S.rbox(p, V(0, .19, 0), (.12, .04, .1), .02), (250, 225, 120), spec=.6, rough=.3))
            return present(parts, .7, .6, .25)
        ys = [.2, .26, .32]
        for i, y in enumerate(ys):
            amp = .06 if i == 2 else .03
            parts.append(Part((lambda y, amp: lambda p: (S.rbox(p, V(0, y, 0), (.68, .025, .64), .02) + amp * (S.noise3(p * 7, i) - .5)) * .7)(y, amp),
                              f[(i + 1) % 4] if i else f[0], spec=.4, rough=.5, tex="leaves" if i == 2 else None))
        parts.append(Part(slice_(.44), lighter(bread, .3), spec=.2, rough=.7, tex="pores"))
        parts.append(_crust_part(crust_(.44), darker(bread, .9)))
        return present(scale_parts(parts, 1 / .53), .35, .6 / .53, 1.0)
    if k in ("sub", "hotdog"):
        L = 1.3
        def bun(p):
            d = S.ellipsoid(p, V(0, .35, 0), V(L, .33, .38))
            # rule: the bun is split along the top
            return np.maximum(d, -S.rbox(p, V(0, .62, 0), (L + .1, .3, .08 if k == "hotdog" else .1), .05))
        parts.append(_crust_part(bun, bread, spec=.5, rough=.35))
        if k == "hotdog":
            parts.append(Part(lambda p: S.capsule(p, (-L - .1, .55, 0), (L + .1, .55, 0), .14), (180, 80, 55), spec=.7, rough=.25))
            pts = [(-1.1 + .2 * i, .7, .04 * math.sin(i * 2)) for i in range(12)]
            parts.append(Part(lambda p: tube(p, [(x, y + .015 * (i % 2), z) for i, (x, y, z) in enumerate(pts)], .03), f[1], spec=.7, rough=.25))
        else:
            for i, c in enumerate((f[2], f[3], f[0], f[1])):
                parts.append(Part((lambda i: lambda p: (S.ellipsoid(p, V(0, .5 + i * .04, 0), V(L - .05, .1, .14 + .02 * (i == 0))) + .04 * (S.noise3(p * 8, i) - .5)) * .7)(i),
                                  c, spec=.4, rough=.5))
        return scale_parts(parts, 1 / .8)
    if k == "taco":
        R, ru, yc = .82, .38, .85
        def shell(p):
            p = S.rot_y(p, .6)   # rule: three-quarter view so the open top with its filling shows
            # rule: a U-shaped shell: a bent disc, a half-disc from the side, a U from the end
            a = np.sqrt(((p[:, 1] - yc) / yc) ** 2 + (p[:, 2] / ru) ** 2)
            d = np.abs(a - 1) * ru * .8 - .035
            d = np.maximum(d, p[:, 1] - yc)
            side = np.sqrt((p[:, 0] / R) ** 2 + ((yc - p[:, 1]) / yc) ** 2) - 1
            return np.maximum(d, side * .6)
        parts.append(_crust_part(shell, bread, spec=.4, rough=.5))
        cols = [f[0], f[2], f[3], f[1]]
        for i, c in enumerate(cols):
            parts.append(Part((lambda i: lambda p: (lambda p: np.maximum(S.ellipsoid(p, V(0, yc - .1 + .05 * i, 0), V(.72 - .05 * i, .2, ru * .8 - .03 * i)), -p[:, 1] + .45)
                                                    + .07 * (S.noise3(p * 9, i) - .5))(S.rot_y(p, .6)) * .7)(i), c, spec=.4, rough=.5,
                              tex="leaves" if c == f[2] else None))
        return scale_parts(parts, 1 / 1.0)
    # wrap / burrito: a fat tortilla cylinder, cut end showing the filling
    L = 1.1
    # rule: the cut plane is turned toward the viewer (normal +x, -z) so the filling shows
    nx, nz = .75, -.66
    plane = lambda p: (p[:, 0] - (L - .35)) * nx + p[:, 2] * nz
    def wrap(p):
        return np.maximum(S.capsule(p, (-L, .42, 0), (L, .42, 0), .4), plane(p))
    def cut(p):
        d = S.capsule(p, (-L, .42, 0), (L, .42, 0), .36)
        return np.maximum(d, np.abs(plane(p)) - .012)
    parts.append(_crust_part(wrap, bread, spec=.3, rough=.6, pat=("spots", darker(bread, .72), 1.6)))
    parts.append(Part(cut, f[0], spec=.4, rough=.5, pat=("spots", f[2], 2.5)))
    parts.append(Part(lambda p: np.maximum(S.capsule(p, (-L, .42, 0), (L, .42, 0), .3), np.abs(plane(p) + .005) - .012), f[1], spec=.5, rough=.4,
                      pat=("spots", f[3], 3.0)))
    return scale_parts(parts, 1 / .84)


# ================================================================ sweets
SWEET_ASPECT = dict(lollipop=.62, wrapped=2.0, bar=1.0, cone=.55, popsicle=.5, jelly=1.4, cane=.6, bonbon=1.0,
                    sundae=.75, cotton=.8, puffs=1.4, gumdrop=1.0, truffles=1.6, swirl=.62)


@family("sweet", aspect=lambda P: SWEET_ASPECT.get(P.kind, 1.0), kind="wrapped", c2=(250, 250, 250), c3=(200, 30, 50))
def f_sweet(P, col, inst=None):
    """kind: lollipop swirl wrapped bar cone popsicle jelly cane bonbon truffles sundae cotton gumdrop.
    col: the candy / ice cream / wrapper colour. c2: second colour (stripes, cone, chocolate). c3: accent (cherry)."""
    c = tuple(col or (230, 60, 90))
    k = P.kind
    parts = []
    if k in ("lollipop", "swirl"):
        cy, R = .7, .28
        def disc(p):
            q = p[:, [0, 2, 1]]
            return S.cylinder(q, V(0, 0, cy), R, .06, .05)
        def stripe(p):
            q = p - V(0, cy, 0)
            r = np.sqrt(q[:, 0] ** 2 + q[:, 1] ** 2)
            ang = np.arctan2(q[:, 1], q[:, 0])
            # rule: a lollipop swirl is a spiral band: r - k * angle wraps periodically
            band = np.abs(((r * 14 - ang / math.pi) % 2) - 1) - .45
            return np.maximum(disc(p) - .006, band * .03)
        parts.append(Part(disc, c, spec=1.0, rough=.08))
        parts.append(Part(stripe, P.c2, spec=1.0, rough=.08))
        parts.append(Part(lambda p: S.capsule(p, (0, 0, 0), (0, cy - .1, 0), .025), (250, 250, 248), spec=.3, rough=.5))
        return parts
    if k == "wrapped":
        def candy(p):
            return S.ellipsoid(p, V(0, .5, 0), V(.42, .3, .3))
        def ends(p):
            ds = []
            for sx in (-1, 1):
                q = p - V(sx * .42, .5, 0)
                q[:, 0] *= sx
                # rule: twisted wrapper ends fan out like bow ties
                r = np.sqrt(q[:, 1] ** 2 + q[:, 2] ** 2)
                ang = np.arctan2(q[:, 2], q[:, 1])
                rad = .05 + .45 * np.clip(q[:, 0], 0, .55) + .03 * np.sin(ang * 8)
                d = np.maximum(r - rad, np.abs(q[:, 0] - .28) - .28)
                ds.append(d * .6)
            return union(ds)
        parts.append(Part(candy, c, spec=.9, rough=.1, pat=("stripes", P.c2, 1.2)))
        parts.append(Part(ends, lighter(c, .25), spec=.9, rough=.15))
        return scale_parts(parts, 1 / .8, (0, -.1, 0))
    if k == "bar":
        # rule: a chocolate bar stands propped; segmented squares, the lower half in a paper wrapper
        def choc2(p):
            d = S.rbox(p, V(0, .5, 0), (.36, .5, .05), .02)
            gx = np.abs(((p[:, 0] + .36) % .24) - .12)
            gy = np.abs((p[:, 1] % .2) - .1)
            cutter = np.maximum(.012 - np.minimum(gx, gy), -p[:, 2] - .045)   # grooves on the front face
            return np.maximum(d, -cutter)
        parts.append(Part(choc2, P.c2 if P.c2 != (250, 250, 250) else (95, 55, 35), spec=.6, rough=.3))
        parts.append(Part(lambda p: S.rbox(p, V(0, .25, 0), (.38, .25, .065), .02), c, spec=.5, rough=.35))
        parts.append(Part(lambda p: S.rbox(p, V(0, .5, 0), (.385, .025, .068), .01), (200, 200, 210), spec=1.0, rough=.15))
        return present(parts, .3, .07, 1.0)
    if k == "cone":
        cone_c = (215, 165, 95)
        def cone(p):
            q = p.copy()
            q[:, 1] = .62 - p[:, 1]
            return S.cone(q, V(0, 0, 0), .24, .62) * .8
        parts.append(Part(cone, cone_c, spec=.2, rough=.6, pat=("checker", darker(cone_c, .8), 1.8)))
        parts.append(Part(lambda p: lumpy(np.minimum(S.sphere(p, V(0, .76, 0), .26), S.torus(p, V(0, .63, 0), .24, .05)), p, .04, 9),
                          c, spec=.4, rough=.5))
        parts.append(Part(lambda p: S.sphere(p, V(0, 1.03, 0), .06), P.c3, spec=.9, rough=.1))
        return scale_parts(parts, 1 / 1.09)
    if k == "popsicle":
        def pop(p):
            d = S.rbox(p, V(0, .6, 0), (.22, .38, .09), .09)
            # rule: a bite taken out of the top corner
            return np.maximum(d, -S.sphere(p, V(.2, .98, 0), .12))
        parts.append(Part(pop, c, spec=.8, rough=.15))
        parts.append(Part(lambda p: S.rbox(p, V(0, .2, 0), (.05, .2, .015), .015), (225, 195, 145), rough=.7, tex="wood"))
        return parts
    if k == "jelly":
        prof = [(0, .05)] + [(.6 - .25 * t ** 2, .05 + .85 * t) for t in np.linspace(0, 1, 9)] + [(0, .92)]
        def jel(p):
            ang = np.arctan2(p[:, 2], p[:, 0])
            # rule: a jelly mould: a smooth fluted dome (vertical ribs), glossy and a little translucent
            return (S.lathe(p, prof) + .03 * np.cos(ang * 10) * np.clip(1 - p[:, 1], 0, 1)) * .8
        parts.append(Part(lambda p: S.cylinder(p, V(0, .025, 0), .7, .025, .015), (240, 240, 245), spec=.8, rough=.15))
        parts.append(Part(jel, c, spec=1.0, rough=.03, emit=.15))
        parts.append(Part(lambda p: S.sphere(p, V(0, 1.0, 0), .07), P.c3, spec=.9, rough=.1))
        return scale_parts(parts, 1 / 1.07)
    if k == "cane":
        pts = [(-.05 * 0, 0, 0), (0, .7, 0)] + [(.16 - .16 * math.cos(a), .7 + .16 * math.sin(a), 0) for a in np.linspace(.3, math.pi, 6)]
        def cane(p):
            return tube(p, pts, .055)
        parts.append(Part(cane, P.c2, spec=.9, rough=.1))
        parts.append(Part(lambda p: np.maximum(cane(p) - .004, (np.abs(((p[:, 1] + p[:, 0] * .8) % .12) - .06) - .028) * .7), c, spec=.9, rough=.1))
        return scale_parts(parts, 1 / .93, (0, .0, 0))
    if k in ("bonbon", "truffles"):
        n = 1 if k == "bonbon" else 4
        cs = [(0, 0, 0)] if n == 1 else [(-.5, 0, .1), (0, 0, -.15), (.5, 0, .1), (0, .35, .1)]
        sc = .45 if n == 1 else .27
        parts.append(Part(lambda p: union([S.sphere(p, V(x, y + sc, z), sc) for x, y, z in cs]), c, spec=.6, rough=.3, tex="pores"))
        parts.append(Part(lambda p: union([np.maximum(S.sphere(p, V(x, y + sc, z), sc + .01),
                                                      np.abs(p[:, 1] - y - sc * 1.4 - .06 * np.sin(p[:, 0] * 30)) - .025) for x, y, z in cs]), P.c2, spec=.6, rough=.3))
        return scale_parts(parts, 1 / (2 * sc + (0 if n == 1 else .35)))
    if k == "sundae":
        prof = [(0, 0), (.25, 0), (.25, .03), (.05, .07), (.05, .3), (.4, .42), (.44, .62), (.42, .62), (0, .62)]
        parts.append(Part(lambda p: S.lathe(p, prof), (215, 230, 240), spec=1.0, rough=.04))
        parts.append(Part(lambda p: lumpy(np.minimum(S.sphere(p, V(-.13, .7, 0), .2), S.sphere(p, V(.15, .7, .05), .2)), p, .04, 9), c, spec=.4, rough=.5))
        parts.append(Part(lambda p: lumpy(S.ellipsoid(p, V(0, .85, 0), V(.2, .14, .2)), p, .05, 12), (252, 250, 245), spec=.4, rough=.4))
        parts.append(Part(lambda p: S.sphere(p, V(0, 1.0, 0), .065), P.c3, spec=.9, rough=.1))
        return scale_parts(parts, 1 / 1.06)
    if k == "cotton":
        parts.append(Part(lambda p: S.capsule(p, (0, 0, 0), (0, .5, 0), .025), (245, 240, 230)))
        parts.append(Part(lambda p: (S.ellipsoid(p, V(0, .7, 0), V(.38, .3, .36)) + .08 * (S.fbm(p * 7, 3) - .5)) * .7, c, spec=.1, rough=.9, tex="fur"))
        return parts
    if k == "puffs":   # marshmallows: soft rounded cylinders in a little pile
        cs = [(-.42, .22, 0, 0), (.42, .22, .05, 0), (0, .64, 0, .4)]
        parts.append(Part(lambda p: union([S.cylinder(S.rot_y(p - V(x, y, z), a), V(0, 0, 0), .26, .2, .12) for x, y, z, a in cs]), c, spec=.2, rough=.8, tex="pores"))
        return scale_parts(parts, 1 / .86)
    # gumdrop / generic candy piece
    parts.append(Part(lambda p: np.maximum(S.ellipsoid(p, V(0, 0, 0), V(.5, 1.0, .5)), -p[:, 1]), c, spec=.4, rough=.6, tex="speckle"))
    return parts


# ================================================================ drinks
DRINK_ASPECT = dict(mug=1.0, cup=1.25, glass=.62, tall=.5, pint=.55, wine=.48, martini=.7, flute=.3, bottle=.32,
                    can=.5, shake=.6, tumbler=.8, jar=.62, shot=.55, coconut=1.0)


@family("drink", aspect=lambda P: DRINK_ASPECT.get(P.vessel, .7), vessel="glass", vcol=(205, 225, 235), fill=.75,
        foam=0.0, foam_col=(250, 246, 235), garnish=(), ice=0, label=None)
def f_drink(P, col, inst=None):
    """vessel: mug cup glass tall pint wine martini flute bottle can shake tumbler jar shot. col: the drink.
    vcol: vessel colour (glass tint, ceramic). fill: liquid level 0..1 of the vessel. foam: head thickness (beer,
    cappuccino). garnish: any of lemon lime straw cherry olive mint umbrella whip orange. ice: show ice cubes.
    label: bottle/can label colour."""
    liq = tuple(col or (120, 70, 35))
    v = P.vessel
    vc = tuple(P.vcol)
    glass = v in ("glass", "tall", "pint", "wine", "martini", "flute", "shake", "tumbler", "jar", "shot")
    parts = []
    G = dict(spec=1.0, rough=.04)
    # profiles: outer (r, y) bottom->top; the liquid is drawn as the lower part of the glass (glass is opaque here)
    profs = dict(
        glass=[(.27, 0), (.3, 1.0)], tall=[(.22, 0), (.24, 1.0)], pint=[(.21, 0), (.24, .75), (.27, .92), (.26, 1.0)],
        tumbler=[(.33, 0), (.36, .75)], jar=[(.28, 0), (.3, .05), (.3, .82), (.26, .88), (.27, 1.0)],
        shot=[(.2, 0), (.26, .7)], shake=[(.18, 0), (.28, .02), (.08, .08), (.1, .25), (.3, .55), (.3, .78)],
        wine=None, martini=None, flute=None)
    if v in ("glass", "tall", "pint", "tumbler", "jar", "shot", "shake"):
        prof = profs[v]
        top = prof[-1][1]
        base_y = .05 if v != "shake" else .3
        lvl = base_y + (top - base_y) * P.fill
        rr = lambda y: float(np.interp(y, [q[1] for q in prof], [q[0] for q in prof]))
        outer = [(0, 0)] + prof + [(0, top)]
        def glass_fn(p):
            d = np.maximum(S.lathe(p, outer), -S.lathe(p, [(0, base_y)] + [(max(r - .025, .01), y) for r, y in prof if y >= base_y] + [(rr(top) - .025, top + .1), (0, top + .1)]))
            if v == "shake":
                d = np.maximum(S.lathe(p, outer), -S.lathe(p, [(0, .3), (.255, .55), (.28, .8), (0, .8)]))
            # rule: glass only above the liquid line and the thick base below it; the liquid shows through as its own part
            return np.maximum(d, -np.maximum(base_y - p[:, 1], p[:, 1] - lvl))
        liquid_prof = [(0, base_y)] + [(rr(y) - .004, y) for y in np.linspace(max(base_y, prof[0][1]), lvl, 6)] + [(0, lvl)]
        if v == "shake":
            liquid_prof = [(0, .3)] + [(rr(y) - .004, y) for y in np.linspace(.32, lvl, 6)] + [(0, lvl)]
        if glass:
            parts.append(Part(glass_fn, vc, **G))
        parts.append(Part(lambda p: S.lathe(p, liquid_prof), liq, spec=.9, rough=.1))
        rim_r, rim_y = rr(top), top
        surf_y, surf_r = lvl, rr(lvl)
        if P.foam > 0:
            fy = min(lvl + P.foam, top + .06)
            parts.append(Part(lambda p: lumpy(S.lathe(p, [(0, lvl - .01), (rr(lvl) - .004, lvl - .01), (rr(min(fy, top)) - .004, min(fy, top)),
                                                          (rr(top) * .9, fy + .03), (0, fy + .06)]), p, .03, 14), P.foam_col, spec=.3, rough=.6))
            surf_y = fy + .05
        H = top + .02
        W = rim_r
    elif v in ("wine", "martini", "flute"):
        if v == "wine":
            bowl = [(.03, .45)] + [(.22 * math.sin(t), .66 - .21 * math.cos(t)) for t in np.linspace(.15, math.pi / 2, 10)] + [(.2, .98)]
            lvl = .45 + (.7 - .45) * P.fill / .75 * .75 + .05
        elif v == "martini":
            bowl = [(.02, .55), (.34, .95)]
            lvl = .55 + .4 * P.fill
        else:
            bowl = [(.03, .3), (.1, .4), (.12, .7), (.1, .98)]
            lvl = .3 + .68 * P.fill
        rr = lambda y: float(np.interp(y, [q[1] for q in bowl], [q[0] for q in bowl]))
        stem_top = bowl[0][1]
        def glass_fn(p):
            r = np.sqrt(p[:, 0] ** 2 + p[:, 2] ** 2)
            y = p[:, 1]
            inner_r = np.interp(y, [q[1] for q in bowl], [q[0] for q in bowl])
            d = np.maximum(np.abs(r - inner_r) - .012, np.maximum(stem_top - y, y - bowl[-1][1]))
            d = d * .8
            d = np.minimum(d, S.cylinder(p, V(0, stem_top / 2, 0), .018, stem_top / 2))
            d = S.smin(d, S.cylinder(p, V(0, .012, 0), .16 if v != "flute" else .1, .012, .008), .03)
            return np.maximum(d, -np.maximum(stem_top + .005 - y, y - lvl))
        liquid = [(0, stem_top)] + [(rr(y) - .006, y) for y in np.linspace(stem_top, lvl, 8)] + [(0, lvl)]
        parts.append(Part(glass_fn, vc, **G))
        parts.append(Part(lambda p: S.lathe(p, liquid), liq, spec=.9, rough=.08))
        rim_r, rim_y = bowl[-1][0], bowl[-1][1]
        surf_y, surf_r = lvl, rr(lvl)
        H, W = 1.0, rim_r
    elif v in ("mug", "cup"):
        if v == "mug":
            body = [(0, 0), (.3, 0), (.32, .02), (.32, .78), (0, .78)]
            inner = [(0, .06), (.28, .06), (.28, .9), (0, .9)]
            lvl = .06 + .72 * min(P.fill, .9)
            parts.append(Part(lambda p: S.smin(np.maximum(S.lathe(p, body), -S.lathe(p, inner)),
                                               S.torus(p[:, [0, 2, 1]], V(-.36, 0, .4), .17, .045), .02), vc, spec=.8, rough=.15))
            rim_r, rim_y, surf_r, H = .32, .78, .28, .8
        else:   # teacup on a saucer
            body = [(0, .06), (.16, .06), (.2, .1), (.32, .3), (.38, .5), (0, .5)]
            inner = [(0, .1), (.17, .1), (.3, .3), (.355, .51), (0, .6)]
            lvl = .1 + .38 * min(P.fill, .92)
            parts.append(Part(lambda p: S.smin(np.maximum(S.lathe(p, body), -S.lathe(p, inner)),
                                               S.torus(p[:, [0, 2, 1]], V(-.41, 0, .32), .1, .03), .02), vc, spec=.8, rough=.12))
            parts.append(Part(lambda p: np.maximum(S.lathe(p, [(0, 0), (.4, 0), (.6, .05), (.6, .07), (0, .07)]), 0), vc, spec=.8, rough=.12))
            rim_r, rim_y, surf_r, H = .38, .5, .35, .52
        parts.append(Part(lambda p: S.cylinder(p, V(0, lvl - .02, 0), surf_r, .02), liq, spec=.9, rough=.1))
        surf_y = lvl
        if P.foam > 0:
            parts.append(Part(lambda p: S.cylinder(p, V(0, lvl, 0), surf_r * .55, .012, .01), P.foam_col, spec=.4, rough=.4))
        W = rim_r
    elif v == "bottle":
        prof = [(0, 0), (.14, 0), (.15, .02), (.15, .55), (.13, .63), (.06, .78), (.05, .95), (.058, .955), (.058, .99), (0, .99)]
        parts.append(Part(lambda p: S.lathe(p, prof), vc if vc != (205, 225, 235) else liq, spec=1.0, rough=.06))
        parts.append(Part(lambda p: S.cylinder(p, V(0, .32, 0), .1515, .14), tuple(P.label or (240, 230, 200)), spec=.3, rough=.6))
        parts.append(Part(lambda p: S.cylinder(p, V(0, .975, 0), .062, .03, .01), (200, 170, 60), spec=.8, rough=.2))
        rim_r = rim_y = surf_y = surf_r = 0
        H, W = 1.0, .15
    else:   # can
        prof = [(0, 0), (.2, 0), (.24, .05), (.24, .9), (.2, .97), (0, .97)]
        parts.append(Part(lambda p: S.lathe(p, prof), tuple(P.label or liq), spec=.9, rough=.2))
        parts.append(Part(lambda p: np.maximum(S.lathe(p, prof) - .002, np.abs(p[:, 1] - .45) - .12), (245, 245, 245), spec=.9, rough=.2))
        parts.append(Part(lambda p: np.minimum(S.torus(p, V(0, .97, 0), .19, .015), S.torus(p, V(0, .03, 0), .2, .02)), (190, 195, 200), spec=1, rough=.15))
        rim_r = rim_y = surf_y = surf_r = 0
        H, W = 1.0, .24
    # ---- garnish
    gs = P.garnish or ()
    if rim_r:
        if P.ice and glass:
            cubes = [(-.08, surf_y, -.04), (.08, surf_y + .01, .05), (0, surf_y - .01, .1)]
            parts.append(Part(lambda p: union([S.rbox(S.rot_y(p - V(*c), i), V(0, 0, 0), (.07, .06, .07), .02) for i, c in enumerate(cubes)]),
                              (225, 240, 248), spec=1.0, rough=.05))
        if "whip" in gs:
            parts.append(Part(lambda p, surf_y=surf_y: lumpy(S.lathe(p, [(0, surf_y - .02), (rim_r, surf_y - .02), (rim_r * .9, surf_y + .08), (rim_r * .6, surf_y + .18), (rim_r * .3, surf_y + .26), (0, surf_y + .3)]), p, .04, 12),
                              (252, 250, 245), spec=.4, rough=.4))
            surf_y += .28
        if "cherry" in gs:
            parts.append(Part(lambda p, surf_y=surf_y: S.sphere(p, V(0, surf_y + .05, 0), .06), (205, 20, 35), spec=1.0, rough=.08))
            parts.append(Part(lambda p, surf_y=surf_y: S.capsule(p, (0, surf_y + .1, 0), (.05, surf_y + .22, .02), .01), (80, 120, 40)))
        if "straw" in gs:
            parts.append(Part(lambda p, surf_y=surf_y: S.capsule(p, (.03, max(surf_y - .3, .1), .02), (.2, rim_y + .3, .05), .025), (230, 60, 70), spec=.5, rough=.3))
        for g, c in (("lemon", (245, 220, 60)), ("lime", (130, 200, 60)), ("orange", (245, 150, 40))):
            if g in gs:
                # rule: a citrus wheel slotted on the rim, facing the viewer
                q0 = V(-rim_r * .9, rim_y, -rim_r * .3)
                parts.append(Part(lambda p, q0=q0: S.cylinder(rot_x(p - q0, math.pi / 2), V(0, 0, 0), .13, .02, .01), c, spec=.6, rough=.3))
                parts.append(Part(lambda p, q0=q0: S.cylinder(rot_x(p - q0, math.pi / 2), V(0, 0, 0), .11, .024, .01), lighter(c, .6), spec=.5, rough=.4))
        if "olive" in gs:
            parts.append(Part(lambda p, surf_y=surf_y: S.sphere(p, V(0, surf_y + .04, 0), .06), (110, 140, 50), spec=.8, rough=.2))
            parts.append(Part(lambda p, surf_y=surf_y: S.capsule(p, (-.1, surf_y - .05, 0), (.15, rim_y + .12, 0), .008), (220, 200, 150)))
        if "mint" in gs:
            parts.append(Part(lambda p, surf_y=surf_y: union([S.ellipsoid(S.rot_y(p - V(.05 * math.cos(a), surf_y + .04, .05 * math.sin(a)), -a), V(.04, 0, 0), V(.07, .02, .04)) for a in (0, 2.1, 4.2)]),
                              (60, 150, 60), spec=.3, rough=.5))
        if "umbrella" in gs:
            parts.append(Part(lambda p, surf_y=surf_y: S.capsule(p, (.05, surf_y, 0), (.15, rim_y + .3, 0), .01), (230, 220, 200)))
            parts.append(Part(lambda p: np.maximum(S.cone(p, V(.15, rim_y + .25, 0), .2, .1) * .8, -1), (240, 80, 120), spec=.4, rough=.4))
    h = max(H, (rim_y + .32) if ("straw" in gs or "umbrella" in gs) else H, (surf_y + .1) if gs else H)
    return scale_parts(parts, 1 / h) if h > 1.02 else parts


# ================================================================ loose food items
ITEM_ASPECT = dict(wedge=1.5, wheel=1.6, egg=.78, eggs=1.5, sausage=2.6, drumstick=1.8, ham=1.4, steak=1.9, fillet=2.4,
                   bacon=2.6, chunk=1.3, roast=1.6, block=1.6, links=2.6, whole_bird=1.4, fish=2.6, slices=1.8)


@family("fooditem", aspect=lambda P: ITEM_ASPECT.get(P.kind, 1.4), kind="chunk", c2=(245, 235, 220), holes=0)
def f_fooditem(P, col, inst=None):
    """Loose foods. kind: wedge (cheese) wheel egg eggs sausage links drumstick ham steak fillet fish bacon chunk roast
    block whole_bird slices. col: main colour. c2: second colour (fat, rind, bone, skin)."""
    c = tuple(col or (180, 90, 70))
    k = P.kind
    parts = []
    if k == "wedge":
        # rule: a cheese wedge from the side: a tall rind back, a sloping top down to the point, cut faces toward us
        tri = [(-.62, 0), (.78, 0), (-.62, 1.0)]
        def w(p):
            q = S.rot_y(p, .45)
            d = S.extrude2d(q, tri, .36)
            if P.holes:   # rule: Swiss-cheese holes are spheres carved through the surface
                hs = [(-.3, .55, -.36), (.1, .25, -.36), (-.45, .2, -.3), (.3, .15, -.36), (-.2, .3, .36), (-.5, .75, -.36), (-.1, .5, .2)]
                d = np.maximum(d, -spheres(q, hs, .1))
            return d
        parts.append(Part(w, c, spec=.4, rough=.45))
        parts.append(Part(lambda p: np.maximum(w(p) - .01, S.rot_y(p, .45)[:, 0] + .56), tuple(P.c2), spec=.4, rough=.45))
        return parts
    if k == "wheel":
        tri = [(0, 0), (.95, -.4), (.95, .4)]
        parts.append(Part(lambda p: np.maximum(S.cylinder(p, V(0, .5, 0), .8, .5, .2), -S.polygon2d(S.rot_y(p, -1.1)[:, 0], S.rot_y(p, -1.1)[:, 2], tri)),
                        tuple(P.c2), spec=.3, rough=.6, tex="pores"))
        parts.append(Part(lambda p: np.maximum(S.cylinder(p, V(0, .5, 0), .78, .47, .19), -S.polygon2d(S.rot_y(p, -1.1)[:, 0], S.rot_y(p, -1.1)[:, 2], tri) - .02), c, spec=.4, rough=.45))
        return parts
    if k in ("egg", "eggs"):
        def egg(p, cx=0.0, cz=0.0):
            q = p - V(cx, 0, cz)
            # rule: an egg is an ellipsoid fatter at the bottom
            sy = 1.0 + .18 * np.clip((q[:, 1] - .45) / .45, -1, 1)
            return S.ellipsoid(q * np.stack([1 / sy, np.ones_like(sy), 1 / sy], -1), V(0, .5, 0), V(.38, .5, .38)) * .85
        if k == "egg":
            parts.append(Part(egg, c, spec=.5, rough=.3, tex="speckle"))
            return parts
        cs = [(-.45, -.1), (.45, .05), (0, .35)]
        parts.append(Part(lambda p: union([egg(p, x, z) for x, z in cs]), c, spec=.5, rough=.3, tex="speckle"))
        return scale_parts(parts, .8)
    if k in ("sausage", "links"):
        if k == "sausage":
            pts = [(-1.15, .4, 0), (-.6, .52, -.05), (0, .55, -.08), (.6, .52, -.05), (1.15, .4, 0)]
            parts.append(Part(lambda p: tube(p, pts, .38) * .95, c, spec=.8, rough=.2))
            return scale_parts(parts, 1 / .93)
        cs = [(-.9, 0), (0, 0), (.9, 0)]
        parts.append(Part(lambda p: union([S.capsule(p, (x - .32, .3, z), (x + .32, .3, z), .28) for x, z in cs]), c, spec=.8, rough=.2))
        parts.append(Part(lambda p: union([S.capsule(p, (x + .55, .3, 0), (x + .37, .3, 0), .06) for x in (-.9, 0)]), darker(c, .7)))
        return scale_parts(parts, 1 / .6)
    if k == "drumstick":
        parts.append(Part(lambda p: lumpy(S.smin(S.ellipsoid(p, V(-.25, .42, 0), V(.55, .4, .38)), S.capsule(p, (0, .4, 0), (.55, .3, 0), .14), .2), p, .05, 6),
                          c, spec=.8, rough=.2, tex="pores"))
        parts.append(Part(lambda p: np.minimum(S.capsule(p, (.5, .3, 0), (.82, .26, 0), .06), np.minimum(S.sphere(p, V(.86, .28, -.05), .08), S.sphere(p, V(.86, .24, .06), .08))),
                          tuple(P.c2), spec=.3, rough=.5))
        return scale_parts(parts, 1 / .84)
    if k in ("ham", "roast"):
        parts.append(Part(lambda p: lumpy(np.maximum(S.ellipsoid(p, V(-.1, .4, 0), V(.62, .55, .48)), -p[:, 1]), p, .05, 4), c, spec=.7, rough=.25, tex="pores",
                          pat=("checker", darker(c, .87), 1.2) if k == "ham" else None))
        if k == "ham":
            parts.append(Part(lambda p: np.minimum(S.capsule(p, (.4, .45, 0), (.72, .58, 0), .07), S.sphere(p, V(.75, .6, 0), .1)), tuple(P.c2), spec=.3, rough=.5))
        return scale_parts(parts, 1 / .95)
    if k in ("steak", "fillet", "chunk", "block", "bacon", "fish", "slices"):
        if k == "bacon":
            def strip(p):
                q = p.copy()
                q[:, 1] -= .1 * np.sin(p[:, 0] * 5)
                return S.rbox(q, V(0, .5, 0), (1.2, .06, .25), .03) * .7
            parts.append(Part(strip, c, spec=.6, rough=.3, pat=("bands", tuple(P.c2), 3.0)))
            return parts
        if k == "fish":
            def fish(p):
                d = S.ellipsoid(p, V(-.1, .45, 0), V(1.0, .4, .2))
                tail = S.extrude2d(p, [(.8, .45), (1.25, .85), (1.15, .45), (1.25, .05)], .03)
                return S.smin(d, tail, .08)
            parts.append(Part(fish, c, spec=.8, rough=.2, tex="speckle", pat=("scales", (0, 0, 0), 1)))
            parts.append(Part(lambda p: S.sphere(p, V(-.8, .55, -.12), .06), (20, 20, 25), spec=1, rough=.05))
            return scale_parts(parts, 1 / .87)
        if k == "slices":
            cs = [(-.6, 0), (0, 0), (.6, 0)]
            parts.append(Part(lambda p: union([S.cylinder(rot_x(p - V(x, .48, .1 * i), 1.25), V(0, 0, 0), .45, .04, .02) for i, (x, z) in enumerate(cs)]),
                              c, spec=.6, rough=.3, pat=("spots", tuple(P.c2), 3.0)))
            return parts
        dims = dict(steak=(.95, .2, .55), fillet=(1.2, .25, .45), chunk=(.6, .45, .45), block=(.8, .4, .5)).get(k)
        def slab(p):
            q = S.rot_y(p, .15)
            if k in ("steak", "fillet"):
                d = S.ellipsoid(q, V(0, dims[1], 0), V(*dims))
                d = np.maximum(d, -p[:, 1])
            else:
                d = S.rbox(q, V(0, dims[1], 0), dims, .1)
            return lumpy(d, p, .05, 4)
        parts.append(Part(slab, c, spec=.6, rough=.3, tex="pores", pat=None))
        if k == "steak":   # rule: a pale fat rim along one edge
            parts.append(Part(lambda p: np.maximum(slab(p) - .01, (p[:, 2] + .15 * np.cos(p[:, 0] * 2) - .3) * -1), tuple(P.c2), spec=.5, rough=.4))
        return present(scale_parts(parts, 1 / (2 * dims[1])), .45, dims[2] / (2 * dims[1]), 1.0)
    parts.append(Part(lambda p: lumpy(S.ellipsoid(p, V(0, .5, 0), V(.65, .5, .5)), p, .06, 4), c, spec=.5, rough=.4, tex="pores"))
    return parts


# ---------------------------------------------------------------- taxonomy helpers
class Recorder:
    """taxon() wrapper that remembers this module's keys so they can be made self-contained (see finalize)"""
    def __init__(self):
        self.keys = []

    def __call__(self, *keys, **kw):
        self.keys += [k for k in keys if k not in self.keys]
        taxon(*keys, **kw)


MAIN_IS_FIRST_PART = ("sheet", "framed", "toy", "ball", "gear", "cushion", "bag", "box", "flag", "book")


def finalize(rec):
    """rule: other modules may put a different family on another hypernym path of the same synset (racket is also an
    implement, a backpack also a bag); every synset taxon of this module therefore carries the family, colour and
    facts merged from THIS module's ancestors, so the word keeps the look written for it."""
    from . import TAXA, FAMILIES, build
    try:
        from nltk.corpus import wordnet as wn
        wn.synsets("dog")
    except Exception:
        return
    mine = set(rec.keys)
    snap = {k: dict(TAXA.get(k, {})) for k in rec.keys}   # rule: merge from the written entries, not injected colours
    todo = []
    for k in rec.keys:
        if ".n." not in k:
            continue
        try:
            ss = wn.synset(k)
        except Exception:
            continue
        best = None
        for path in ss.hypernym_paths():
            chain = [x.name() for x in path if x.name() in mine]
            if best is None or len(chain) > len(best):
                best = chain
        merged = {}
        for n in best or [k]:
            merged.update(snap.get(n, {}))
        fam = merged.get("family")
        if fam not in FAMILIES:
            continue
        if "color" not in merged and fam in MAIN_IS_FIRST_PART:
            try:
                merged["color"] = tuple(int(v) for v in build(fam, merged, None)[0].color)
            except Exception:
                pass
        todo.append((k, merged))
    for k, merged in todo:
        for kk, vv in merged.items():
            TAXA[k].setdefault(kk, vv)


# ================================================================ taxonomy
T = Recorder()
# --- general food (food.n.02 / food.n.01 roots stay with generic.py)
T("baked_goods.n.01", "bread.n.01", family="baked", shape="loaf", height=.14, setting="table", color=(200, 135, 65), animal=False)
T("loaf.n.02", family="baked", shape="loaf", height=.14, color=(200, 135, 65))
T("french_bread.n.01", "baguet.n.01", shape="baguette", height=.07, color=(215, 155, 75))
T("bun.n.01", "brioche.n.01", "scone.n.01", "biscuit.n.01", shape="roll", height=.07, color=(205, 140, 65))
T("hamburger_bun.n.01", shape="bun", top="seeds")
T("crescent_roll.n.01", shape="croissant", height=.07, color=(215, 150, 65))
T("bagel.n.01", shape="bagel", height=.09, color=(205, 150, 85))
T("cracker.n.01", shape="cookie", top="none", height=.06, color=(225, 185, 110))
T("pretzel.n.01", shape="pretzel", height=.1, color=(150, 85, 40))
T("quick_bread.n.01", "muffin.n.01", "popover.n.01", shape="muffin", height=.08, color=(200, 140, 70), cup=(230, 220, 200), c3=(70, 45, 35))
T("cake.n.03", shape="cake", height=.15, color=(250, 245, 240), c2=(235, 120, 160), c3=(215, 35, 50))
T("cupcake.n.01", shape="cupcake", height=.09, color=(205, 150, 85), c2=(250, 205, 215), c3=(230, 60, 90))
T("cookie.n.01", "biscuit.n.01", "gingerbread.n.01", shape="cookie", height=.07, color=(205, 150, 80))
T("brownie.n.03", shape="pastry", color=(90, 55, 35), filling=(70, 40, 25), c2=(60, 35, 25))
T("shortcake.n.01", "sponge_cake.n.01", "layer_cake.n.01", "torte.n.01", "gateau.n.01", shape="slice", color=(240, 205, 140), c2=(252, 248, 240), c3=(215, 35, 50))
T("cheesecake.n.01", shape="slice", color=(245, 225, 175), c2=(250, 240, 210), c3=(200, 30, 50))
T("chocolate_cake.n.01", "devil's_food.n.01", shape="slice", color=(95, 55, 35), c2=(70, 40, 28), c3=(215, 35, 50))
T("wedding_cake.n.01", shape="cake", tiers=3, color=(252, 250, 245), c2=(250, 245, 240), c3=(250, 200, 210), height=.4)
T("birthday_cake.n.01", shape="cake", top="candles", c2=(130, 190, 240))
T("fruitcake.n.02", "pound_cake.n.01", "gingerbread.n.01", shape="loaf", color=(150, 90, 45))
T("doughnut.n.02", "cruller.n.01", shape="donut", height=.08, color=(215, 155, 85), c2=(242, 140, 180), c3=(90, 170, 230))
T("pancake.n.01", shape="pancakes", height=.1, color=(220, 160, 80), c2=(150, 75, 20))
T("waffle.n.01", shape="waffle", height=.08, color=(220, 165, 80), c3=(200, 30, 50))
T("pastry.n.02", "danish.n.02", "puff.n.02", "turnover.n.02", shape="pastry", height=.07, color=(220, 160, 80), filling=(200, 50, 60), c2=(252, 250, 245))
T("pie.n.01", shape="pie", height=.09, color=(215, 160, 85), filling=(170, 40, 50))
T("tart.n.02", "flan.n.01", "quiche.n.02", shape="tart", height=.05, color=(215, 165, 90), filling=(245, 215, 120), c3=(215, 40, 60))
T("quiche.n.02", top="none", filling=(240, 200, 90))
T("apple_pie.n.01", top="crust", filling=(220, 180, 100))
T("pumpkin_pie.n.01", top="none", filling=(205, 110, 40))
T("lemon_meringue_pie.n.01", top="meringue", c2=(250, 240, 220), filling=(245, 220, 80))
T("cinnamon_roll.n.01", "sweet_roll.n.01", shape="cinnamon_roll", color=(200, 130, 65), c2=(250, 248, 240), height=.07)
T("macaroon.n.01", shape="macaron", color=(240, 170, 190), c2=(250, 245, 235), height=.04)
T("cake.n.03", "cookie.n.01", "pastry.n.02", "baked_goods.n.01", setting="table")
T("toast.n.01", family="sandwich", kind="toast", height=.04, color=(215, 160, 85))

# --- dishes (food.n.01 > nutriment > dish ...)
T("nutriment.n.01", "dish.n.02", "meal.n.01", "course.n.07", family="dish", vessel="plate", food="mound", ftex="lumpy", height=.1,
  setting="table", color=(200, 150, 90), tops=(("leaves", (70, 140, 50), 4),), animal=False)
T("entree.n.01", "main_course.n.01", food="slab", ftex="grill", color=(140, 80, 45), tops=(), garnish="herb")
T("soup.n.01", "chowder.n.01", "bisque.n.01", "broth.n.01", vessel="bowl", food="liquid", color=(215, 120, 50),
  tops=(("leaves", (70, 150, 60), 4), ("chunks", (240, 220, 180), 4)), height=.1)
T("stew.n.02", "goulash.n.01", "ragout.n.01", "chili.n.01", vessel="bowl", food="liquid", color=(140, 65, 35),
  tops=(("chunks", (220, 170, 90), 6), ("chunks", (210, 110, 50), 4), ("leaves", (70, 140, 50), 3)))
T("curry.n.01", vessel="bowl", food="liquid", color=(225, 150, 40), tops=(("chunks", (245, 225, 180), 6), ("leaves", (70, 150, 60), 4)))
T("gumbo.n.04", "borsch.n.01", vessel="bowl", food="liquid")
T("borsch.n.01", color=(160, 30, 50))
T("salad.n.01", "coleslaw.n.01", vessel="bowl", food="mound", ftex="leaves", fh=.95, color=(110, 175, 70),
  tops=(("dots", (215, 45, 40), 6), ("slices", (190, 225, 150), 4), ("shreds", (250, 230, 150), 6)))
T("fruit_salad.n.01", ftex="lumpy", color=(240, 180, 60), tops=(("dots", (210, 40, 60), 8), ("chunks", (130, 200, 70), 6), ("dots", (70, 60, 140), 5)))
T("pasta.n.01", "pasta.n.02", "spaghetti.n.01", "spaghetti.n.02", "noodle.n.01", "chow_mein.n.01",
  family="dish", vessel="plate", food="mound", ftex="noodles", fh=.7, color=(240, 205, 110), fcol2=(220, 180, 85),
  tops=(("sauce", (195, 50, 35), 1), ("shreds", (250, 245, 225), 8)), garnish="herb", height=.1)
T("spaghetti_and_meatballs.n.01", tops=(("sauce", (195, 50, 35), 1), ("dots", (130, 70, 45), 0)))
T("macaroni_and_cheese.n.01", "macaroni.n.02", ftex="grain", color=(245, 195, 70), tops=())
T("lasagna.n.01", "lasagna.n.02", "moussaka.n.01", "shepherd's_pie.n.01", "cottage_pie.n.01", food="block", color=(200, 70, 45), fcol2=(245, 215, 150),
  tops=(("leaves", (70, 150, 60), 2),))
T("dumpling.n.01", "wonton.n.01", "ravioli.n.01", family="dish", vessel="steamer", food="pieces", piece="dumpling",
  n_pieces=5, color=(245, 238, 220), height=.09)
T("ravioli.n.01", vessel="plate", tops=(("sauce", (195, 50, 35), 1),))
T("sushi.n.01", "sashimi.n.01", family="dish", vessel="board", food="pieces", piece="roll", n_pieces=4, color=(240, 110, 70), height=.06)
T("sashimi.n.01", piece="slice", n_pieces=6, color=(240, 110, 90), vessel="plate")
T("rice.n.01", "pilaf.n.01", "risotto.n.01", "fried_rice.n.01", "paella.n.01", "spanish_rice.n.01", "congee.n.01", "porridge.n.01",
  family="dish", vessel="bowl", food="mound", ftex="grain", fh=.9, color=(248, 246, 238), tops=(), height=.1)
T("paella.n.01", "spanish_rice.n.01", vessel="pan", color=(240, 190, 70), tops=(("shrimp", (240, 130, 90), 0), ("dots", (110, 170, 60), 8), ("chunks", (200, 60, 50), 5)))
T("fried_rice.n.01", color=(225, 185, 110), tops=(("dots", (110, 170, 60), 8), ("chunks", (240, 160, 60), 5)))
T("porridge.n.01", "oatmeal.n.01", "congee.n.01", food="liquid", color=(235, 220, 190), tops=(("dots", (70, 60, 140), 6),))
T("omelet.n.01", "frittata.n.01", "pancake.n.01", family="dish", vessel="plate", food="slab", ftex="lumpy", color=(245, 210, 90), tops=(("leaves", (70, 150, 60), 3),))
T("poached_egg.n.01", "fried_egg.n.01", "eggs_benedict.n.01", "scrambled_eggs.n.01", family="dish", vessel="plate", food="pieces", piece="egg",
  n_pieces=2, color=(250, 175, 20), height=.05)
T("scrambled_eggs.n.01", food="mound", ftex="lumpy", fh=.5, color=(250, 215, 90), tops=(("leaves", (70, 150, 60), 3),))
T("meatball.n.01", "falafel.n.01", "croquette.n.01", "rissole.n.01", "dish.n.02", food="pieces", piece="ball", n_pieces=6, color=(140, 75, 45))
T("dish.n.02", food="mound", tops=(("leaves", (70, 140, 50), 4), ("chunks", (210, 80, 50), 4)))
T("barbecued_wing.n.01", "buffalo_wing.n.01", "chicken_wing.n.01", "tempura.n.01", "fish_stick.n.01", "egg_roll.n.01", "spring_roll.n.01",
  family="dish", food="pieces", piece="wing", n_pieces=6, color=(195, 95, 40))
T("tempura.n.01", "fish_stick.n.01", "egg_roll.n.01", "spring_roll.n.01", color=(225, 175, 90))
T("fish_and_chips.n.01", family="dish", food="pieces", piece="chunk", n_pieces=5, color=(225, 170, 80))
T("steak.n.01", "beefsteak.n.01", "schnitzel.n.01", "cutlet.n.01", "chop.n.02", "swiss_steak.n.01", family="dish", vessel="plate", food="slab",
  ftex="grill", color=(130, 70, 40), tops=(("chunks", (240, 200, 110), 3), ("dots", (80, 160, 60), 4)), garnish="herb", height=.08)
T("schnitzel.n.01", "cutlet.n.01", ftex="lumpy", color=(210, 150, 70), garnish="lemon")
T("casserole.n.01", family="dish", vessel="pan", food="slab",
  color=(215, 150, 70), tops=(("shreds", (245, 220, 130), 6),))
T("custard.n.01", "pudding.n.01", "pudding.n.03", "mousse.n.01", "yogurt.n.01", family="dish", vessel="bowl", food="mound", ftex="smooth", fh=.85,
  color=(245, 215, 140), tops=(("cherry", (210, 30, 45), 1),))
T("snack_food.n.01", "chip.n.04", "french_fries.n.01", "potato_chip.n.01", "corn_chip.n.01", "popcorn.n.02", "nacho.n.01",
  family="dish", vessel="bowl", food="mound", ftex="lumpy", fh=1.0, color=(240, 200, 100), tops=())
T("french_fries.n.01", vessel="basket", color=(245, 195, 80))
T("popcorn.n.02", color=(250, 240, 200), vessel="bowl")
T("taco.n.02", "tostada.n.01", family="sandwich", kind="taco", color=(225, 175, 80), height=.08)
T("burrito.n.01", "enchilada.n.01", "wrap.n.02", family="sandwich", kind="wrap", color=(235, 210, 160),
  fill=((200, 170, 120), (250, 210, 80), (120, 80, 50), (215, 50, 45)), height=.08)
T("sandwich.n.01", "club_sandwich.n.01", "blt.n.01", family="sandwich", kind="sandwich", color=(220, 170, 95), height=.08,
  fill=((230, 150, 140), (250, 200, 60), (100, 175, 60), (215, 50, 45)))
T("hamburger.n.01", "cheeseburger.n.01", kind="burger", color=(215, 150, 70), height=.11,
  fill=((110, 65, 40), (250, 200, 60), (90, 170, 60), (215, 50, 45)))
T("hotdog.n.02", "frank.n.02", kind="hotdog", color=(220, 160, 90), fill=((180, 80, 55), (245, 205, 40)), height=.07)
T("bomber.n.03", "submarine.n.02", "hoagie.n.01", kind="sub", height=.09)
T("pizza.n.01", family="baked", shape="tart", top="dots", color=(220, 165, 90), filling=(245, 200, 90), c3=(180, 45, 35), height=.04)

# --- sweets, desserts
T("dainty.n.01", "sweet.n.03", "candy.n.01", "confectionery.n.01", "comfit.n.01", family="sweet", kind="wrapped", height=.05, color=(230, 60, 90),
  c2=(250, 250, 250), setting="table", animal=False)
T("lollipop.n.02", kind="lollipop", color=(235, 60, 90), height=.15)
T("candy_cane.n.01", kind="cane", color=(215, 30, 40), c2=(252, 250, 248), height=.15)
T("chocolate.n.02", "chocolate_candy.n.01", "chocolate_bar.n.01", "candy_bar.n.01", family="sweet", kind="bar", color=(200, 40, 50), c2=(95, 55, 35), height=.15)
T("truffle.n.03", "bonbon.n.01", "chocolate_kiss.n.01", "praline.n.01", "fudge.n.01", family="sweet", kind="truffles", color=(85, 50, 35), c2=(120, 75, 50), height=.05)
T("gumdrop.n.01", "jelly_bean.n.01", "gum_ball.n.01", "marshmallow.n.01", "mint.n.05", "taffy.n.01", "toffee.n.01", "caramel.n.02", kind="gumdrop", color=(230, 70, 80))
T("marshmallow.n.01", kind="puffs", color=(250, 248, 245))
T("cotton_candy.n.01", kind="cotton", color=(250, 170, 210), height=.3)
T("dessert.n.01", family="sweet", kind="sundae", color=(250, 230, 220), c3=(210, 30, 45), height=.18, setting="table")
T("frozen_dessert.n.01", "ice_cream.n.01", "sorbet.n.01", "sherbet.n.01", family="sweet", kind="cone",
  color=(250, 200, 210), height=.18)
T("ice_cream.n.01", color=(250, 240, 215))
T("chocolate_ice_cream.n.01", color=(120, 75, 50))
T("sundae.n.01", "parfait.n.01", "banana_split.n.01", "split.n.07", kind="sundae", color=(250, 235, 215))
T("ice_lolly.n.01", "popsicle.n.01", "frozen_pudding.n.01", kind="popsicle", color=(240, 70, 90), height=.15)
T("gelatin.n.02", "jello.n.01", "gelatin_dessert.n.01", "aspic.n.01", "mold.n.06", family="sweet", kind="jelly", color=(220, 40, 60), height=.12)
T("confiture.n.01", "conserve.n.01", "jam.n.01", "marmalade.n.01", "jelly.n.02", "honey.n.01", family="drink", vessel="jar", vcol=(220, 232, 238), fill=.8, color=(170, 30, 50), height=.12)
T("honey.n.01", color=(225, 150, 30))
T("marmalade.n.01", color=(235, 130, 30))
T("chewing_gum.n.01", kind="wrapped", color=(245, 140, 190))

# --- meat, fish, cheese, eggs as items
T("meat.n.01", "cut.n.06", "red_meat.n.01", "beef.n.02", "pork.n.01", "lamb.n.05", "veal.n.01", "game.n.07", "variety_meat.n.01",
  family="fooditem", kind="steak", color=(185, 60, 60), c2=(245, 225, 215), height=.06, setting="table", animal=False)
T("roast.n.01", "pot_roast.n.01", "rib.n.03", kind="roast", color=(140, 75, 45), height=.15)
T("ham.n.01", "gammon.n.01", "cut_of_pork.n.01", kind="ham", color=(215, 120, 110), c2=(245, 240, 230), height=.15)
T("bacon.n.01", "bacon_strip.n.01", kind="bacon", color=(185, 60, 50), c2=(245, 215, 200), height=.04)
T("sausage.n.01", "frank.n.02", "bratwurst.n.01", "salami.n.01", "chorizo.n.01", "pepperoni.n.01", "bologna.n.02", kind="sausage",
  color=(170, 80, 60), height=.05)
T("salami.n.01", "pepperoni.n.01", "bologna.n.02", "cold_cuts.n.01", kind="slices", color=(185, 60, 60), c2=(245, 220, 215))
T("bird.n.02", "poultry.n.02", "chicken.n.01", "turkey.n.04", "drumstick.n.01", kind="drumstick", color=(200, 130, 60), c2=(245, 240, 225), height=.07)
T("jerky.n.01", "pemmican.n.01", kind="fillet", color=(110, 50, 35))
T("mince.n.01", "hamburger.n.02", "stew_meat.n.01", "raw_meat.n.01", kind="chunk", color=(190, 70, 70))
T("fish.n.02", "seafood.n.01", "salmon.n.03", "tuna.n.02", "cod.n.02", family="fooditem", kind="fillet", color=(240, 130, 100), height=.05)
T("fish.n.02", kind="fish", color=(170, 180, 190))
T("salmon.n.03", "tuna.n.02", kind="fillet", color=(240, 130, 100))
T("shellfish.n.01", family="dish", food="pieces", piece="shrimp", n_pieces=5, color=(240, 130, 90), pcol2=(250, 225, 210))
T("cheese.n.01", "cheddar.n.02", "swiss_cheese.n.01", "gouda.n.01", "parmesan.n.01", "brie.n.01", "emmenthal.n.01",
  family="fooditem", kind="wedge", color=(250, 205, 80), c2=(240, 175, 50), height=.08, setting="table", animal=False)
T("swiss_cheese.n.01", "emmenthal.n.01", holes=1, color=(250, 225, 130))
T("brie.n.01", "camembert.n.01", color=(250, 238, 195), c2=(252, 252, 248))
T("gouda.n.01", "edam.n.01", c2=(215, 50, 40))
T("egg.n.02", "egg.n.01", "boiled_egg.n.01", "hard-boiled_egg.n.01", family="fooditem", kind="egg", color=(245, 225, 200), height=.06, setting="table", animal=False)
T("dairy_product.n.01", "butter.n.01", "margarine.n.01", "curd.n.01", "tofu.n.01", family="fooditem", kind="block", color=(250, 230, 140), height=.05)
T("tofu.n.01", "curd.n.01", color=(248, 245, 235))
T("foodstuff.n.02", "ingredient.n.03", "flour.n.01", "grain.n.02", "meal.n.03", "starches.n.01", "sugar.n.01", "cereal.n.03",
  family="dish", vessel="bowl", food="mound", ftex="grain", fh=.9, color=(245, 240, 225), tops=(), height=.1, setting="table", animal=False)
T("cereal.n.03", "breakfast_food.n.01", "granola.n.01", "muesli.n.01", "corn_flake.n.01", food="liquid", color=(250, 248, 240),
  tops=(("chunks", (225, 175, 90), 10), ("dots", (70, 60, 140), 4)))

# --- drinks (beverage.n.01 is reached through food.n.01)
T("beverage.n.01", "drinking_water.n.01", "water.n.06", "potion.n.01", "refresher.n.02", family="drink", vessel="glass", color=(205, 225, 240),
  fill=.75, height=.14, setting="table", animal=False)
T("coffee.n.01", "cafe_au_lait.n.01", "cappuccino.n.01", "espresso.n.01", "latte.n.01", "mocha.n.03", "cafe_noir.n.01",
  vessel="mug", vcol=(245, 245, 240), color=(95, 55, 30), foam=.0, height=.1)
T("cappuccino.n.01", "latte.n.01", "cafe_au_lait.n.01", vessel="cup", foam=.05, color=(185, 130, 80))
T("espresso.n.01", vessel="cup", color=(60, 35, 20), foam=.02, foam_col=(200, 150, 90), height=.07)
T("tea.n.01", "herb_tea.n.01", "green_tea.n.01", "black_tea.n.01", vessel="cup", vcol=(250, 250, 248), color=(175, 100, 35), height=.08)
T("green_tea.n.01", color=(170, 175, 70))
T("iced_tea.n.01", vessel="tall", ice=1, garnish=("lemon",), color=(160, 85, 30))
T("cocoa.n.01", "hot_chocolate.n.01", vessel="mug", vcol=(200, 60, 55), color=(110, 65, 40), garnish=("whip",))
T("milk.n.01", "skim_milk.n.01", "buttermilk.n.01", "chocolate_milk.n.01", vessel="glass", color=(250, 250, 248), fill=.85)
T("chocolate_milk.n.01", color=(150, 100, 65))
T("fruit_juice.n.01", "juice.n.01", "fruit_drink.n.01", "orange_juice.n.01", "lemonade.n.01", "limeade.n.01", vessel="glass", color=(250, 165, 30),
  garnish=("orange",), family="drink", fill=.85, height=.14)
T("lemonade.n.01", "limeade.n.01", vessel="tall", color=(250, 240, 160), garnish=("lemon", "straw"), ice=1)
T("apple_juice.n.01", "cider.n.01", color=(225, 160, 50), garnish=())
T("tomato_juice.n.01", color=(200, 40, 35), garnish=())
T("grapefruit_juice.n.01", color=(245, 170, 140))
T("soft_drink.n.01", "pop.n.02", "cola.n.02", "root_beer.n.01", "ginger_ale.n.01", "tonic.n.01", "club_soda.n.01", vessel="tall", color=(70, 35, 20),
  ice=1, garnish=("straw",), fill=.8)
T("ginger_ale.n.01", "tonic.n.01", "club_soda.n.01", color=(235, 215, 160), garnish=("lime",))
T("smoothie.n.02", "milkshake.n.01", "frappe.n.01", "eggnog.n.01", vessel="shake", color=(240, 150, 180), garnish=("whip", "cherry", "straw"), fill=.9)
T("eggnog.n.01", color=(250, 235, 190), garnish=())
T("alcohol.n.01", "liquor.n.01", "brandy.n.01", "whiskey.n.01", "rum.n.01", "gin.n.01", "vodka.n.01", "tequila.n.01", vessel="tumbler", color=(200, 125, 40),
  ice=1, fill=.5, height=.09, family="drink")
T("vodka.n.01", "gin.n.01", color=(235, 240, 245))
T("tequila.n.01", vessel="shot", garnish=("lime",), ice=0, fill=.8)
T("brew.n.01", "beer.n.01", "lager.n.02", "ale.n.01", "stout.n.01", "porter.n.07", "bock.n.01", "pilsner.n.01", vessel="pint", vcol=(215, 228, 232),
  color=(235, 160, 35), foam=.12, fill=.82, ice=0, height=.16)
T("stout.n.01", "porter.n.07", color=(40, 22, 15), foam_col=(235, 215, 180))
T("wine.n.01", "vino.n.01", "red_wine.n.01", "port.n.02", "sherry.n.01", vessel="wine",
  color=(120, 15, 40), fill=.7, ice=0, height=.2)
T("white_wine.n.01", "chardonnay.n.02", "riesling.n.02", "sauvignon_blanc.n.02", color=(235, 215, 120))
T(color=(240, 140, 150))
T("champagne.n.01", "sparkling_wine.n.01", vessel="flute", color=(240, 215, 130), height=.22)
T("mixed_drink.n.01", "cocktail.n.01", "punch.n.02", "highball.n.01", "sangaree.n.01", "sangria.n.01", "daiquiri.n.01", "margarita.n.01",
  "pina_colada.n.01", vessel="martini", color=(240, 120, 150), garnish=("lemon", "cherry"), fill=.8, ice=0, height=.16)
T("highball.n.01", "punch.n.02", "sangria.n.01", "planter's_punch.n.01", vessel="tall", ice=1, garnish=("lime", "straw", "mint"), color=(235, 130, 60))
T(color=(225, 240, 200))
T("martini.n.01", "manhattan.n.02", "gimlet.n.01", vessel="martini", color=(235, 240, 225), garnish=("olive",))
T("manhattan.n.02", color=(170, 70, 40), garnish=("cherry",))
T("pina_colada.n.01", "daiquiri.n.01", vessel="tall", garnish=("umbrella", "cherry", "straw"), color=(250, 240, 215))
T("margarita.n.01", vessel="martini", color=(220, 235, 150), garnish=("lime",))
T("sake.n.02", vessel="shot", vcol=(245, 245, 240), color=(240, 240, 230))


# --- words WordNet lacks: copy the nearest synset's entry (word taxa must carry a family)
finalize(T)


def _like(word, key, **kw):
    from . import TAXA
    d = {}
    for k in key if isinstance(key, tuple) else (key,):
        d.update(TAXA.get(k, {}))
    d.update(kw)
    taxon(word, **d)


_like("gelato", ("frozen_dessert.n.01", "ice_cream.n.01"))
_like("ice cream cone", "frozen_dessert.n.01")
_like("mojito", ("beverage.n.01", "mixed_drink.n.01", "highball.n.01"), color=(225, 240, 200))
_like("prosecco", ("beverage.n.01", "wine.n.01", "champagne.n.01"))
_like("cosmopolitan cocktail", ("beverage.n.01", "mixed_drink.n.01"))
_like("chai", ("beverage.n.01", "tea.n.01"), color=(200, 150, 100))
_like("boba", ("beverage.n.01", "smoothie.n.02"), color=(215, 180, 140), garnish=("straw",))
_like("bubble tea", ("beverage.n.01", "smoothie.n.02"), color=(215, 180, 140), garnish=("straw",))
_like("fajita", ("dish.n.02", "burrito.n.01"))
_like("quesadilla", ("dish.n.02", "burrito.n.01"), kind="taco", color=(235, 200, 130))
_like("kielbasa", ("meat.n.01", "sausage.n.01"))
_like("pierogi", ("dish.n.02", "dumpling.n.01"), vessel="plate")
_like("gyoza", ("dish.n.02", "dumpling.n.01"))
_like("dim sum", ("dish.n.02", "dumpling.n.01"))
_like("bao", ("dish.n.02", "dumpling.n.01"), color=(250, 248, 240))
_like("ramen", ("dish.n.02", "soup.n.01"), color=(225, 170, 90), tops=(("egg", (250, 180, 30), 2), ("leaves", (70, 150, 60), 5), ("slices", (215, 160, 140), 3)))
_like("pho", ("dish.n.02", "soup.n.01"), color=(200, 150, 90), tops=(("leaves", (70, 150, 60), 6), ("slices", (180, 90, 80), 3)))
_like("lo mein", ("dish.n.02", "pasta.n.01"), tops=(("dots", (110, 170, 60), 6),), color=(220, 170, 90))
_like("veggie burger", ("dish.n.02", "hamburger.n.01"), fill=((110, 140, 70), (250, 200, 60), (90, 170, 60), (215, 50, 45)))
_like("grilled cheese", ("dish.n.02", "sandwich.n.01"), fill=((250, 190, 50), (250, 190, 50), (250, 190, 50), (250, 190, 50)), color=(205, 140, 60))
_like("nachos", ("dish.n.02", "snack_food.n.01"), tops=(("shreds", (250, 200, 60), 8), ("dots", (215, 50, 45), 5), ("dots", (70, 140, 50), 4)))
_like("poke bowl", ("dish.n.02", "rice.n.01"), tops=(("chunks", (240, 120, 90), 6), ("slices", (130, 190, 90), 4), ("seeds", (250, 250, 250), 10)))
_like("smoothie bowl", ("dish.n.02", "custard.n.01"), color=(200, 90, 150), tops=(("slices", (250, 230, 150), 4), ("dots", (70, 60, 140), 6)))
_like("cake pop", ("dainty.n.01", "lollipop.n.02"), kind="lollipop", color=(240, 160, 190))
_like("gummy bear", ("dainty.n.01", "gumdrop.n.01"), color=(230, 60, 60))
_like("brioche bun", ("baked_goods.n.01", "bun.n.01"))
_like("blueberry muffin", ("baked_goods.n.01", "muffin.n.01"), c3=(60, 60, 120), top="fruit")
_like("cronut", ("baked_goods.n.01", "doughnut.n.02"))
_like("churro", ("baked_goods.n.01", "french_bread.n.01"), color=(205, 140, 70))
_like("mochi", ("dainty.n.01",), kind="gumdrop", color=(250, 230, 235))
_like("latte", ("beverage.n.01", "coffee.n.01", "latte.n.01"))
_like("frappuccino", ("beverage.n.01", "smoothie.n.02"), color=(200, 160, 120))

# --- words whose top WordNet sense is a person / place / plant: pin the food sense (word taxa)
taxon("brownie", synset="brownie.n.03")
taxon("fruitcake", synset="fruitcake.n.02")
taxon("truffle", synset="truffle.n.03")
taxon("danish", synset="danish.n.02")
taxon("drumstick", synset="drumstick.n.01")
# milkshake.n.01 hangs under helping.n.01 (a measure): borrow the smoothie sense's beverage path
taxon("milkshake", family="drink", height=.2, setting="table", animal=False, vessel="shake", color=(240, 150, 180), garnish=("whip", "cherry", "straw"), fill=.9)
taxon("shake", family="drink", height=.2, setting="table", animal=False, vessel="shake", color=(240, 150, 180), garnish=("whip", "cherry", "straw"), fill=.9)
