"""`vessel` family: anything that is mostly a solid of revolution (cups, teacups, bowls, plates, bottles, jars, vases,
urns, amphorae, pots, pans, kettles, teapots, buckets, barrels, baskets, cans, glasses, goblets, jugs, pitchers,
bells, candles, candlesticks, lamps, lanterns, trophies, flowerpots, cauldrons ...).

A profile (radius, y) pairs bottom->top is revolved; then a few decisive add-ons give the kind away: handles (loop,
tall, lug, bail, long, ring), a spout (tea, kettle, lip), a lid (dome, flat, cork, cap), a fill (coffee, water,
soil), surface details (bands, label, barrel hoops + staves, basket weave), a saucer, legs, a flame, a lamp shade, a
lantern cage. Everything is built in design units and scaled to height 1 at the end, so add-ons never overflow the box.

This module owns the vessel side of the taxonomy (overrides generic.py's simple `lathe` taxa).
"""
import math
import numpy as np
from . import family, taxon, TAXA
from ..models import Part, V, darker
from .. import sdf as S

WOOD = (160, 108, 62)
IRON = (70, 72, 78)
BRASS = (205, 165, 72)
GOLD = (225, 180, 60)
SILVER = (190, 195, 205)
CERAMIC = (240, 238, 232)
TERRACOTTA = (190, 100, 60)
GLASS = (200, 222, 235)
CORK = (190, 150, 105)
COFFEE = (70, 40, 25)
WATER = (90, 160, 225)
SOIL = (80, 55, 38)
WAX = (246, 240, 225)


def lighter(c, k):
    return tuple(min(255, v + (255 - v) * k) for v in c)


# ---------------- profiles (radius, y), bottom -> top, design units ----------------
PROF = dict(
    jar=((.33, 0), (.38, .04), (.4, .15), (.4, .78), (.34, .86), (.3, .88), (.3, .97)),
    canister=((.34, 0), (.36, .02), (.36, .96)),
    cup=((.26, 0), (.29, .03), (.33, .5), (.36, 1.0)),
    mug=((.33, 0), (.35, .03), (.35, .97), (.34, 1.0)),
    teacup=((.17, 0), (.2, .03), (.22, .1), (.33, .4), (.42, .7), (.46, .72)),
    tumbler=((.27, 0), (.28, .02), (.34, 1.0)),
    beaker=((.3, 0), (.31, .02), (.31, .9), (.35, .97)),
    bowl=((.22, 0), (.26, .03), (.36, .12), (.5, .32), (.62, .62), (.66, .7)),
    plate=((.38, 0), (.42, .02), (.62, .07), (.8, .1), (.84, .12)),
    platter=((.5, 0), (.55, .02), (.82, .07), (1.05, .1), (1.1, .12)),
    bottle=((.2, 0), (.22, .03), (.22, .55), (.2, .63), (.11, .76), (.08, .82), (.08, .97), (.09, 1.0)),
    wine_bottle=((.17, 0), (.19, .02), (.19, .58), (.16, .68), (.08, .78), (.07, .97), (.08, 1.0)),
    flask=((.28, 0), (.32, .05), (.33, .3), (.28, .5), (.1, .7), (.09, .9), (.1, .95)),
    vase=((.2, 0), (.25, .04), (.4, .3), (.36, .55), (.16, .78), (.13, .88), (.2, 1.0)),
    tall_vase=((.16, 0), (.18, .03), (.27, .3), (.28, .45), (.18, .7), (.12, .82), (.15, .95), (.2, 1.0)),
    urn=((.17, 0), (.2, .03), (.14, .08), (.2, .14), (.38, .38), (.37, .6), (.2, .78), (.15, .85), (.24, .95), (.25, 1.0)),
    amphora=((.03, 0), (.08, .04), (.22, .2), (.33, .45), (.32, .62), (.2, .75), (.12, .82), (.11, .94), (.15, 1.0)),
    pot=((.4, 0), (.43, .03), (.45, .1), (.45, .9), (.48, .95), (.48, 1.0)),
    saucepan=((.4, 0), (.43, .03), (.44, .1), (.44, .95), (.46, 1.0)),
    pan=((.5, 0), (.53, .02), (.6, .12), (.64, .2)),
    wok=((.15, 0), (.3, .03), (.5, .14), (.64, .3), (.7, .38)),
    cauldron=((.2, 0), (.36, .06), (.48, .3), (.48, .55), (.4, .78), (.36, .84), (.4, .88), (.4, .92)),
    kettle=((.36, 0), (.4, .03), (.42, .2), (.4, .5), (.3, .68), (.16, .76), (.14, .8)),
    teapot=((.28, 0), (.36, .04), (.44, .25), (.44, .45), (.36, .62), (.2, .7), (.18, .74)),
    coffeepot=((.3, 0), (.34, .04), (.3, .3), (.24, .55), (.26, .8), (.24, .92)),
    bucket=((.28, 0), (.3, .02), (.36, .95), (.38, 1.0)),
    barrel=((.33, 0), (.35, .03), (.41, .25), (.43, .5), (.41, .75), (.35, .97), (.33, 1.0)),
    tub=((.5, 0), (.52, .03), (.6, .5), (.62, .55)),
    basket=((.3, 0), (.34, .03), (.42, .35), (.48, .55), (.5, .6)),
    can=((.27, 0), (.3, .02), (.3, .03), (.31, .06), (.31, .92), (.29, .97), (.28, 1.0)),
    glass=((.26, 0), (.27, .02), (.33, 1.0)),
    goblet=((.25, 0), (.25, .03), (.05, .08), (.04, .4), (.08, .46), (.28, .6), (.34, .8), (.35, 1.0)),
    chalice=((.28, 0), (.28, .03), (.06, .12), (.05, .4), (.1, .45), (.3, .55), (.38, .75), (.4, .95)),
    jug=((.3, 0), (.34, .04), (.4, .3), (.38, .55), (.26, .75), (.22, .85), (.25, 1.0)),
    pitcher=((.28, 0), (.31, .03), (.35, .35), (.33, .6), (.27, .8), (.3, 1.0)),
    bell=((.48, 0), (.46, .06), (.36, .3), (.3, .6), (.28, .78), (.22, .9), (.08, .96), (.02, 1.0)),
    candle=((.14, 0), (.14, .96), (.12, 1.0)),
    candlestick=((.3, 0), (.3, .04), (.18, .08), (.07, .14), (.06, .55), (.09, .58), (.06, .62), (.06, .9), (.14, .93), (.15, .97)),
    lamp=((.3, 0), (.32, .03), (.3, .06), (.06, .1), (.05, .55)),
    floor_lamp=((.3, 0), (.32, .02), (.06, .04), (.03, .1), (.03, .78)),
    oil_lamp=((.1, 0), (.18, .03), (.08, .1), (.3, .25), (.34, .35), (.2, .45), (.05, .5)),
    lantern=((.3, 0), (.32, .05), (.3, .08), (.3, .14)),
    trophy=((.28, 0), (.28, .1), (.2, .12), (.08, .2), (.05, .4), (.12, .44), (.36, .62), (.44, .85), (.45, 1.0)),
    flowerpot=((.28, 0), (.3, .02), (.38, .78), (.43, .8), (.43, .95), (.4, .96)),
    thimble=((.28, 0), (.3, .04), (.27, .8), (.18, .97), (.05, 1.0)),
    gourd=((.2, 0), (.35, .1), (.38, .3), (.28, .5), (.15, .62), (.18, .78), (.12, .92), (.06, 1.0)),
    egg=((.05, 0), (.3, .1), (.38, .35), (.35, .6), (.2, .85), (.05, .95)),
    sack=((.3, 0), (.4, .04), (.45, .3), (.42, .6), (.3, .78), (.12, .86), (.1, .9), (.16, 1.0)),
    handbag=((.36, 0), (.38, .03), (.34, .7), (.3, .75)),
    bulb=((.1, 0), (.12, .03), (.12, .25), (.14, .3), (.2, .4), (.33, .6), (.36, .75), (.3, .92), (.15, .99), (0, 1.0)),
    crown=((.42, 0), (.44, .03), (.46, 1.0)),
    helmet=((.34, 0), (.42, .06), (.48, .3), (.47, .55), (.38, .8), (.2, .95), (0, 1.0)),
    orb=((.18, 0), (.26, .05), (.22, .12), (.14, .16), (.25, .22), (.38, .4), (.42, .58), (.38, .76), (.25, .92), (0, 1.0)),
    hourglass=((.3, 0), (.3, .05), (.28, .12), (.06, .5), (.28, .88), (.3, .95), (.3, 1.0)),
)


def _prof(P):
    pr = P.profile
    if isinstance(pr, str):
        pr = PROF[pr]
    return [(float(r), float(y)) for r, y in pr]


def _r_at(prof, y):
    ys = np.array([q[1] for q in prof])
    rs = np.array([q[0] for q in prof])
    # profiles are mostly monotonic in y; take the outermost radius at that height
    return float(np.interp(y, ys, rs)) if np.all(np.diff(ys) >= 0) else float(max(rs[np.argsort(np.abs(ys - y))[:2]]))


def _tilt_box(P, ytop):
    """vertical extent of the tilted vessel: (lift so the lowest point rests on y=0, new top)"""
    if not P.tiltx:
        return 0.0, ytop
    t = math.radians(P.tiltx)
    R = max(r for r, y in _prof(P)) * P.sz
    lo = -R * math.sin(t)
    hi = ytop * math.cos(t) + R * math.sin(t)
    return -lo, hi - lo


def _extent(P):
    """(xmin, xmax, ytop) in design units"""
    xmin, xmax, ytop = _extent0(P)
    return xmin, xmax, _tilt_box(P, ytop)[1]


def _extent0(P):
    prof = _prof(P)
    top = prof[-1][1]
    rmax = max(r for r, y in prof) * P.sx
    xmin, xmax, ytop = -rmax, rmax, max(y for r, y in prof)
    hy = P.handle_y * top
    rh = _r_at(prof, hy) * P.sx
    hs = P.handle_r
    if P.handles and P.handle in ("loop", "tall", "ring"):
        ext = rh + hs * (1.7 if P.handle != "loop" else 1.6)
        xmax = max(xmax, ext)
        if P.handles >= 2:
            xmin = min(xmin, -ext)
    if P.handles and P.handle == "lug":
        xmax, xmin = max(xmax, rh + hs * 1.5), min(xmin, -rh - hs * 1.5)
    if P.handles and P.handle == "long":
        xmax = max(xmax, rh + hs)
    if P.handles and P.handle == "bail":
        ytop = max(ytop, top + prof[-1][0] * P.bail_h + .03)
    if P.spout:
        xmin = min(xmin, -_r_at(prof, .4 * top) * P.sx - (.36 if P.spout == "tea" else .24 if P.spout == "kettle" else .05))
    if P.lid:
        ytop = max(ytop, top + (.13 if P.lid == "dome" else .09 if P.lid == "cork" else .07) + (.06 if P.knob else 0))
    if P.candle:
        ytop = max(ytop, top + P.candle[1] + (.16 if P.flame else .02))
    elif P.flame:
        ytop = max(ytop, top + .2)
    if P.shade:
        rb, rt, y0, y1 = P.shade
        ytop = max(ytop, y1 + .01)
        xmin, xmax = min(xmin, -rb), max(xmax, rb)
    if P.cage:
        ytop = max(ytop, top + P.cage + .25)
    if P.saucer:
        xmin, xmax = min(xmin, -P.saucer), max(xmax, P.saucer)
    if P.top_loop:
        ytop = max(ytop, top + .12)
    return xmin, xmax, ytop


def _aspect(P):
    xmin, xmax, ytop = _extent(P)
    return (xmax - xmin) / ytop


def _shell_cut(prof, hollow, wall, sx=1.0):
    """inner cavity profile for an open top: follows the outer wall inward by `wall`, down to `hollow` below the rim"""
    top = prof[-1][1]
    y0 = top - hollow
    ys = np.linspace(max(y0, prof[0][1] + wall), top, 8)
    inner = [(0.0, ys[0])] + [(max(_r_at(prof, y) - wall, .01), y) for y in ys] + [(max(_r_at(prof, top) - wall, .01), top + .3), (0.0, top + .3)]
    return inner


@family("vessel", aspect=_aspect, profile="jar", sx=1.0, hollow=0.0, wall=.035, handles=0, handle="loop", handle_y=.55,
        handle_r=.16, handle_t=.035, bail_h=1.0, spout=None, lid=None, knob=0, color2=None, bands=(), band_w=.035,
        label=None, fill=None, fill_y=.85, sz=1.0, lumpy=0, boxy=0, crown=0, jewels=0, nasal=0, visor=0, fish=0, tiltx=0.0, base_col=None, weave=0, hoops=(), staves=0, ribs=0, saucer=0.0, legs=0, flame=0, candle=None,
        shade=None, glow=0.0, cage=0.0, top_loop=0, clapper=0, spec=.5, rough=.25, tex=None, glass=0, pat=None)
def f_vessel(P, col, inst=None):  # noqa: C901
    """profile = name in PROF or (r, y) pairs. sx stretches it along x (oval tubs, gravy boats). hollow = depth of the
    open top; wall thickness. handles = 0/1/2 of kind handle (loop / tall / ring / lug / bail / long) at handle_y
    (fraction of height), size handle_r. spout tea/kettle/lip. lid dome/flat/cork/cap (+knob). color2 = accents
    (bands, lid, label, handle on some kinds). fill = liquid / soil colour at fill_y. weave (baskets), hoops (barrel
    band heights) + staves, ribs (vertical fluting), saucer radius, legs (count), flame, candle (radius, height) on
    top, shade (r_bottom, r_top, y0, y1) lamp shade, glow (emissive shade), cage (lantern glass height), top_loop
    (bell hanger), clapper."""
    explicit = inst is not None and getattr(inst, "color", None) and getattr(inst, "color_explicit", True)
    if P.base_col and not explicit:
        col = P.base_col        # rule: a concept's flat default colour must not repaint a white plate; a named colour still does
    col = tuple(col) if col is not None else (200, 120, 70)
    c2 = tuple(P.color2) if P.color2 else darker(col, .55)
    prof = _prof(P)
    top = prof[-1][1]
    xmin, xmax, ytop = _extent(P)
    s = 1.0 / ytop                       # design units -> model units
    cx = (xmin + xmax) / 2
    sx = P.sx
    mat = dict(spec=P.spec, rough=P.rough, tex=P.tex)
    if P.glass:
        mat = dict(spec=1.0, rough=.04, tex=None)

    lift = _tilt_box(P, _extent0(P)[2])[0]
    tt = math.radians(P.tiltx)
    ct_, st_ = math.cos(tt), math.sin(tt)

    def D(fn):
        """wrap a design-space SDF into model space (scale to height 1, centre the extent on x=0); tiltx tips the
        vessel's mouth toward the camera (plates and trays read face-on, like a plate on a display stand)"""
        if not P.tiltx:
            return lambda p: fn(np.stack([p[:, 0] / s + cx, p[:, 1] / s, p[:, 2] / s], -1)) * s
        def g(p):
            y, z = p[:, 1] / s - lift, p[:, 2] / s
            return fn(np.stack([p[:, 0] / s + cx, y * ct_ - z * st_, y * st_ + z * ct_], -1)) * s
        return g

    sz = P.sz

    def to_body(q):
        # rule: sx / sz stretch or flatten the solid of revolution (oval tubs, handbags, canteens); dividing by a
        # factor >= 1 keeps the SDF an under-estimate, flattening (< 1) is corrected by the factor below
        return np.stack([q[:, 0] / sx, q[:, 1], q[:, 2] / sz], -1) if (sx != 1.0 or sz != 1.0) else q
    kfix = min(1.0, sx, sz)

    def lip_deform(q):
        if P.spout != "lip":
            return q
        # rule: a pouring lip pinches the rim outward on one side (-x)
        rr = np.sqrt(q[:, 0] ** 2 + q[:, 2] ** 2) + 1e-6
        side = np.clip(-q[:, 0] / rr, 0, 1) ** 6
        k = 1 + .28 * side * np.clip((q[:, 1] - top * .75) / (top * .25), 0, 1) ** 2
        return np.stack([q[:, 0] / k, q[:, 1], q[:, 2] / k], -1)

    def outer(q):
        b = lip_deform(to_body(q))
        if P.boxy:
            # rule: cases and boxes: the profile's widest radius becomes a rounded box (sx / sz set its footprint)
            rm = max(r for r, y in prof)
            return S.rbox(q, V(0, top / 2, 0), (rm * sx, top / 2, rm * sz), min(.05, rm * sz * .5))
        d = S.lathe(b, prof)
        if P.weave:
            a = np.arctan2(b[:, 2], b[:, 0])
            # rule: basket weave = strands that go over / under: a checker of bumps around and up the wall
            d = d - .012 * np.sin(a * 28) * np.sin(b[:, 1] * 55) - .006
        if P.staves:
            a = np.arctan2(b[:, 2], b[:, 0])
            d = d + .004 * (np.abs(np.sin(a * P.staves / 2)) < .12)
        if P.ribs:
            a = np.arctan2(b[:, 2], b[:, 0])
            d = d + .01 * np.abs(np.sin(a * P.ribs / 2))
        if P.lumpy:
            # rule: cloth sacks sag into soft lumps and folds
            d = d + P.lumpy * (S.fbm(b * 5, 2) - .5) + .012 * np.sin(np.arctan2(b[:, 2], b[:, 0]) * 9 + b[:, 1] * 6)
        return d * kfix

    def body(q):
        d = outer(q)
        if P.weave or P.staves or P.ribs or P.lumpy or P.spout == "lip":
            d = d * .75
        if P.hollow > 0:
            d = np.maximum(d, -cavity(q))
        return d - .004

    def cavity(q):
        if P.boxy:
            rm = max(r for r, y in prof)
            y0 = top - P.hollow
            return S.rbox(q, V(0, y0 + .5, 0), (rm * sx - P.wall, .5, rm * sz - P.wall), .02)
        return S.lathe(lip_deform(to_body(q)), _shell_cut(prof, P.hollow, P.wall)) * kfix

    parts = [Part(D(body), col, pat=P.pat, **mat)]
    # --- fill (liquid / soil / wax) ---
    if P.fill and P.hollow > 0:
        fy = top - P.hollow + P.hollow * P.fill_y
        parts.append(Part(D(lambda q: np.maximum(cavity(q) + .002, q[:, 1] - fy)), tuple(P.fill),
                          spec=.9 if P.fill != SOIL else .05, rough=.1 if P.fill != SOIL else .9, tex="pores" if P.fill == SOIL else None))
        if P.glass:
            # rule: no transparency in the renderer, so a glass wall takes the colour of what fills it below the
            # fill line (water in a glass, an aquarium)
            seen = tuple(int(.75 * a + .25 * b) for a, b in zip(P.fill, (255, 255, 255)))
            parts.append(Part(D(lambda q: np.maximum(outer(q) - .0055, q[:, 1] - fy)), seen, spec=1.0, rough=.04))
    # --- surface bands / label / hoops ---
    for by in P.bands:
        yy = by * top
        parts.append(Part(D(lambda q, yy=yy: np.maximum(outer(q) - .006, np.abs(q[:, 1] - yy) - P.band_w)), c2, spec=P.spec, rough=P.rough))
    if P.label:
        y0, y1 = P.label[0] * top, P.label[1] * top
        lc = tuple(P.label[2]) if len(P.label) > 2 else (238, 228, 200)
        parts.append(Part(D(lambda q: np.maximum(outer(q) - .005, np.abs(q[:, 1] - (y0 + y1) / 2) - (y1 - y0) / 2)), lc, spec=.3, rough=.6))
    for hy in P.hoops:
        yy = hy * top
        parts.append(Part(D(lambda q, yy=yy: np.maximum(S.lathe(to_body(q), prof) - .014, np.abs(q[:, 1] - yy) - .03)), IRON, spec=.7, rough=.35))
    # --- handles ---
    hy = P.handle_y * top
    rh = _r_at(prof, hy)
    hs, ht = P.handle_r, P.handle_t
    hcol = c2 if P.handle in ("bail",) else col
    hmat = dict(spec=P.spec, rough=P.rough) if not P.glass else dict(spec=1.0, rough=.04)
    if P.handles:
        sides = (1, -1) if P.handles >= 2 else (1,)
        for sd in sides:
            if P.handle in ("loop", "tall", "ring"):
                a = hs
                b = hs * (1.0 if P.handle == "loop" else 1.6 if P.handle == "tall" else 1.25)
                xc = sd * (rh * sx + a * (.55 if P.handle != "ring" else .7))
                def h(q, xc=xc, a=a, b=b, sd=sd, hy=hy):
                    u = np.stack([(q[:, 0] - xc), (q[:, 1] - hy) * a / b, q[:, 2]], -1)
                    d = S.torus(u[:, [0, 2, 1]], V(0, 0, 0), a, ht) * min(1.0, b / a) * .9
                    return np.maximum(d, -(sd * q[:, 0] - (rh * sx - .03)))
                parts.append(Part(D(h), hcol, k=.02 * 0, **hmat))
            elif P.handle == "lug":
                xc = sd * (rh * sx + hs * .6)
                parts.append(Part(D(lambda q, xc=xc: S.torus(q, V(xc, hy, 0), hs * .7, ht)), hcol, **hmat))
            elif P.handle == "long" and sd == 1:
                parts.append(Part(D(lambda q: np.minimum(S.capsule(q, (rh * sx - .05, hy, 0), (rh * sx + hs, hy + hs * .12, 0), ht),
                                                       S.capsule(q, (rh * sx + hs * .55, hy + hs * .07, 0), (rh * sx + hs, hy + hs * .12, 0), ht * 1.25))),
                                  c2 if P.color2 else col, **hmat))
            elif P.handle == "bail" and sd == 1:
                rt = prof[-1][0] * sx
                bh = P.bail_h
                def bail(q, rt=rt, bh=bh):
                    u = np.stack([q[:, 0], (q[:, 1] - top) / bh, q[:, 2]], -1)
                    d = S.torus(u[:, [0, 2, 1]], V(0, 0, 0), rt, ht * .6 / bh) * min(1.0, bh)
                    return np.maximum(d, -(q[:, 1] - top + .02))
                parts.append(Part(D(bail), IRON if not P.color2 else c2, spec=.7, rough=.3))
    # --- spout ---
    if P.spout in ("tea", "kettle"):
        y0 = .3 * top
        r0 = _r_at(prof, y0) * sx
        if P.spout == "tea":
            pts = [(-r0 + .06, y0, .07), (-r0 - .14, y0 + .12, .05), (-r0 - .3, y0 + .38, .035)]
        else:
            pts = [(-r0 + .06, y0 + .05, .07), (-r0 - .2, y0 + .35, .04)]
        def spout(q, pts=pts):
            d = 1e9
            for (x0, yy0, ra), (x1, yy1, rb) in zip(pts[:-1], pts[1:]):
                d = np.minimum(d, S.capsule(q, (x0, yy0, 0), (x1, yy1, 0), (ra + rb) / 2))
            return d
        parts.append(Part(D(spout), col, k=.04, **hmat))
    # --- lid ---
    if P.lid:
        rt = prof[-1][0] * sx
        if P.lid == "dome":
            lp = [(0, top - .01), (rt * 1.04, top - .01), (rt * 1.02, top + .02), (rt * .75, top + .08), (rt * .3, top + .12), (0, top + .13)]
            parts.append(Part(D(lambda q: S.lathe(q, lp) - .004), c2 if P.color2 else col, **hmat))
            ky = top + .14
        elif P.lid == "cork":
            parts.append(Part(D(lambda q: S.cylinder(q, V(0, top + .02, 0), rt * .85, .07, .01)), CORK, spec=.1, rough=.85, tex="pores"))
            ky = top + .09
        elif P.lid == "cap":
            parts.append(Part(D(lambda q: S.cylinder(q, V(0, top + .02, 0), rt * 1.1, .05, .01) + .002 * np.sin(np.arctan2(q[:, 2], q[:, 0]) * 40)),
                              c2, spec=.6, rough=.3))
            ky = top + .07
        else:
            parts.append(Part(D(lambda q: S.cylinder(q, V(0, top + .01, 0), rt * 1.03, .02, .01)), c2 if P.color2 else col, **hmat))
            ky = top + .03
        if P.knob:
            parts.append(Part(D(lambda q: S.sphere(q, V(0, ky + .02, 0), .045)), c2, spec=.6, rough=.3))
    # --- saucer ---
    if P.saucer:
        R = P.saucer
        sp = [(0, -.0), (R * .45, 0), (R * .8, .025), (R, .05), (R * .98, .065), (R * .7, .04), (0, .03)]
        parts.append(Part(D(lambda q: S.lathe(q, sp) - .003), col, **hmat))
    # --- legs (cauldron, brazier) ---
    if P.legs:
        n = int(P.legs)
        r0 = prof[1][0] * sx
        for i in range(n):
            a = 2 * math.pi * i / n + .4
            x, z = r0 * .9 * math.cos(a), r0 * .9 * math.sin(a)
            parts.append(Part(D(lambda q, x=x, z=z: S.capsule(q, (x * .8, .12, z * .8), (x * 1.15, -.06, z * 1.15), .035)), col, **mat))
    # --- candle / flame ---
    if P.candle:
        cr, ch = P.candle
        parts.append(Part(D(lambda q: S.cylinder(q, V(0, top + ch / 2, 0), cr, ch / 2, .015)), c2 if P.color2 else WAX, spec=.3, rough=.6))
        fy0 = top + ch
    else:
        fy0 = top
    if P.flame:
        def flame(q, fy0=fy0):
            u = q - V(0, fy0 + .02, 0)
            t = np.clip(u[:, 1] / .15, 0, 1)
            r = .045 * np.sin(np.pi * np.clip(t, 0, 1) ** .6) * (1 - .3 * t) + .002
            return np.maximum(np.sqrt(u[:, 0] ** 2 + u[:, 2] ** 2) - r, np.abs(u[:, 1] - .075) - .075) * .8
        parts.append(Part(D(lambda q, fy0=fy0: S.capsule(q, (0, fy0 - .01, 0), (0, fy0 + .03, 0), .008)), (40, 35, 30)))
        parts.append(Part(D(flame), (255, 190, 60), emit=1.0))
    # --- lamp shade ---
    if P.shade:
        rb, rt, y0, y1 = P.shade
        sp = [(rb, y0), (rt, y1), (rt - .02, y1), (rb - .02, y0)]
        def shade(q):
            d = S.lathe(q, [(0, y0 + .01), (rb - .025, y0 + .01)] + [(rb, y0), (rt, y1), (0, y1)])
            inner = S.lathe(q, [(0, y0 - .1), (rb - .02, y0 - .1), (rb - .02, y0), (rt - .02, y1 - .02), (0, y1 - .02)])
            return np.maximum(d, -inner)
        parts.append(Part(D(shade), c2, spec=.1, rough=.8, emit=P.glow))
        if P.glow:
            parts.append(Part(D(lambda q: S.sphere(q, V(0, y0 + (y1 - y0) * .35, 0), min(rb, rt) * .5)), (255, 240, 200), emit=1.0))
    # --- lantern cage ---
    if P.cage:
        rt = prof[-1][0] * sx
        H = P.cage
        y0, y1 = top, top + H
        def bars(q):
            a = np.arctan2(q[:, 2], q[:, 0])
            k = np.round(a / (math.pi / 2)) * (math.pi / 2) + math.pi / 4
            bx, bz = rt * .92 * np.cos(k), rt * .92 * np.sin(k)
            d = np.sqrt((q[:, 0] - bx) ** 2 + (q[:, 2] - bz) ** 2) - .022
            return np.maximum(d, np.abs(q[:, 1] - (y0 + y1) / 2) - H / 2)
        cap = [(0, y1), (rt * 1.05, y1), (rt * .9, y1 + .06), (rt * .4, y1 + .15), (.06, y1 + .17), (0, y1 + .17)]
        parts.append(Part(D(lambda q: np.minimum(bars(q), S.lathe(q, cap))), col, **mat))
        parts.append(Part(D(lambda q: S.cylinder(q, V(0, (y0 + y1) / 2, 0), rt * .8, H / 2)), (255, 214, 120), emit=.8 if P.glow else .4, spec=1, rough=.05))
        parts.append(Part(D(lambda q: np.maximum(S.torus(q[:, [0, 2, 1]], V(0, 0, y1 + .17), .09, .015), -(q[:, 1] - y1 - .17))), IRON, spec=.7, rough=.3))
    if P.top_loop:
        parts.append(Part(D(lambda q: S.torus(q[:, [0, 2, 1]], V(0, 0, top + .06), .055, .02)), col, **hmat))
    if P.crown:
        # rule: a crown is a ring whose top edge rises into P.crown points, each tipped with a ball
        n = int(P.crown)
        rt = prof[-1][0]
        base_h = top * .45
        def spikes(q):
            a = np.arctan2(q[:, 2], q[:, 0])
            w = np.abs(((a / (2 * math.pi) * n) % 1) - .5) * 2          # 1 at a point, 0 between
            ytop = base_h + (top - base_h) * w ** 1.5
            return np.maximum(body(q), (q[:, 1] - ytop) * .7)
        parts[0] = Part(D(spikes), col, pat=P.pat, **mat)
        def balls(q):
            d = 1e9
            for i in range(n):
                a = 2 * math.pi * (i + .5) / n
                d = np.minimum(d, S.sphere(q, V(rt * math.cos(a), top + .01, rt * math.sin(a)), .045))
            return d
        parts.append(Part(D(balls), col, **hmat))
    if P.jewels:
        jc = tuple(P.jewels) if isinstance(P.jewels, (tuple, list)) else (200, 30, 50)
        def jewels(q):
            d = 1e9
            for a in (-math.pi / 2, -math.pi / 2 - .9, -math.pi / 2 + .9):
                r0 = _r_at(prof, top * .25) * sx
                d = np.minimum(d, S.sphere(q, V(r0 * math.cos(a), top * .25, r0 * math.sin(a) * sz), .05))
            return d
        parts.append(Part(D(jewels), jc, spec=1.0, rough=.05))
    if P.visor:
        # rule: a modern helmet = a glossy shell with a dark visor window on the face side
        def visor(q):
            v = S.ellipsoid(q, V(0, top * .44, -_r_at(prof, top * .44) * .95), V(.36, top * .2, .22))
            return np.maximum(body(q) - .006, v)
        parts.append(Part(D(visor), (30, 32, 40), spec=1.0, rough=.05))
    if P.fish:
        def fish(q):
            d = 1e9
            rm = max(r for r, y in prof)
            zf = -rm * sz - .004                    # rule: fish drawn just on the glass front so they stay visible
            for (x, y, sc) in ((-.2, .45, 1.0), (.2, .62, .8), (.02, .28, .7))[:int(P.fish)]:
                c = V(x * sx, y * top, zf + .02 * sc)
                d = np.minimum(d, S.ellipsoid(q, c, V(.09 * sc, .05 * sc, .03 * sc)))
                d = np.minimum(d, S.ellipsoid(q, c + V(-.1 * sc, 0, 0), V(.03 * sc, .05 * sc, .012 * sc)))
            return d
        parts.append(Part(D(fish), (245, 130, 30), spec=.6, rough=.3))
    if P.nasal:
        r0 = _r_at(prof, top * .3)
        parts.append(Part(D(lambda q: S.rbox(q, V(0, top * .12, -r0 - .01), (.035, top * .22, .02), .012)), col, **hmat))
    if P.clapper:
        parts.append(Part(D(lambda q: S.sphere(q, V(0, .04, 0), .07)), darker(col, .6), spec=.6, rough=.3))
    return parts


# ---------------- taxonomy ----------------
_LATHE_KEYS = ("family", "profile", "handle", "spout", "hollow", "knob", "band", "band_y", "tex", "spec", "rough", "emit")


def Vt(*keys, **kw):
    """a vessel taxon. rule: this module owns these synsets: first drop the simple-lathe keys generic.py put there"""
    kw.setdefault("family", "vessel")
    kw.setdefault("animal", False)
    for k in keys:
        if k in TAXA and TAXA[k].get("family") == "lathe":
            for kk in _LATHE_KEYS:
                TAXA[k].pop(kk, None)
    taxon(*keys, **kw)


GLASSY = dict(glass=1, color=GLASS, spec=1.0, rough=.04)
CER = dict(spec=.75, rough=.12)
MET = dict(spec=.9, rough=.2)

# roots of the domain
Vt("container.n.01", profile="canister", lid="flat", height=.3, setting="table", color=(180, 120, 70), **CER)
Vt("vessel.n.03", profile="jar", hollow=0, height=.3, setting="table", color=(185, 110, 70), spec=.5, rough=.3)
Vt("utensil.n.01", "ceramic_ware.n.01", "pottery.n.01", "earthenware.n.01", "crockery.n.01", "tableware.n.01", "dinnerware.n.01",
   "chinaware.n.01", "porcelain.n.01", "stoneware.n.01", profile="vase", height=.28, setting="table", color=TERRACOTTA, spec=.4, rough=.4,
   bands=(.62,), color2=(60, 35, 25))
Vt("crockery.n.01", "tableware.n.01", "dinnerware.n.01", "chinaware.n.01", "porcelain.n.01", profile="teacup", hollow=.6, handles=1,
   handle_r=.12, handle_y=.45, saucer=.62, color=CERAMIC, bands=(), height=.1, **CER)
# drinking vessels
Vt("drinking_vessel.n.01", "cup.n.01", "coffee_cup.n.01", "mug.n.04", profile="cup", hollow=.85, handles=1, handle="loop", handle_r=.17,
   handle_y=.55, fill=COFFEE, fill_y=.85, color=CERAMIC, height=.1, setting="table", **CER)
Vt("mug.n.04", profile="mug")
Vt("teacup.n.02", "demitasse.n.02", profile="teacup", hollow=.6, handle_r=.12, handle_y=.45, saucer=.62, fill=(150, 85, 40), fill_y=.8,
   bands=(.68,), band_w=.018, color2=GOLD, height=.08)
Vt("tankard.n.01", "beer_mug.n.01", "seidel.n.01", "beer_mug.n.01", profile="mug", handle_r=.2, fill=(230, 170, 50), fill_y=.93,
   color=(200, 200, 195), hoops=(.15, .85), height=.18, spec=.8, rough=.2)
Vt("glass.n.02", "glass.n.02", "tumbler.n.02", "water_glass.n.02", "highball_glass.n.01", "old-fashioned.n.01", "shot_glass.n.01",
   profile="glass", hollow=.92, wall=.025, handles=0, fill=WATER, fill_y=.7, height=.12, setting="table", **GLASSY)
Vt("beer_glass.n.01", "schooner.n.01", profile="tumbler", fill=(235, 170, 45), fill_y=.92, height=.16)
Vt("goblet.n.01", "chalice.n.01", "wineglass.n.01", "snifter.n.01", "liqueur_glass.n.01", "rummer.n.01", "loving_cup.n.01",
   "grace_cup.n.01", profile="goblet", hollow=.48, wall=.025, handles=0, fill=(125, 20, 40), fill_y=.6, height=.2, **GLASSY)
Vt("chalice.n.01", "grail", profile="chalice", glass=0, color=GOLD, fill=None, spec=.95, rough=.12, bands=(.48,), color2=(160, 30, 40))
Vt("loving_cup.n.01", profile="trophy", glass=0, color=SILVER, handles=2, handle="ring", handle_y=.78, handle_r=.13, fill=None, spec=.95, rough=.12)
Vt("beaker.n.01", "beaker.n.02", profile="beaker", hollow=.88, wall=.02, fill=(120, 200, 140), fill_y=.5, height=.12, **GLASSY)
Vt("trophy.n.01", "trophy.n.02", profile="trophy", hollow=.4, handles=2, handle="ring", handle_y=.78, handle_r=.14,
   handle_t=.03, color=GOLD, color2=(60, 40, 25), bands=(.05,), band_w=.05, height=.35, spec=.95, rough=.1)
# bowls, plates, dishes
Vt("dish.n.01", "serving_dish.n.01", profile=((.3, 0), (.34, .03), (.6, .2), (.72, .3), (.75, .32)), hollow=.25, wall=.03,
   color=CERAMIC, bands=(.97,), band_w=.012, color2=(60, 90, 170), height=.07, setting="table", **CER)
Vt("plate.n.04", "platter.n.01", "dinner_plate.n.01", "saucer.n.02", profile="plate", hollow=.07, tiltx=40, bands=(.62, .97), band_w=.014,
   height=.2)
Vt("platter.n.01", profile="platter")
Vt("bowl.n.01", "bowl.n.03", "basin.n.01", "washbasin.n.01", "finger_bowl.n.01", "punch_bowl.n.01", "sugar_bowl.n.01",
   "soup_bowl.n.01", "mixing_bowl.n.01", "ramekin.n.02", profile="bowl", hollow=.62, wall=.035, color=CERAMIC,
   height=.08, bands=(.8,), band_w=.02, color2=(190, 60, 50), setting="table", **CER)
Vt("casserole.n.02", "tureen.n.01", "dutch_oven.n.02", "marmite.n.02", profile="pot", lid="dome", knob=1, handles=2, handle="lug",
   handle_y=.8, handle_r=.1, color=(200, 70, 50), color2=(200, 70, 50), height=.18, **CER)
Vt("gravy_boat.n.01", "gravy_boat.n.01", profile="bowl", sx=1.6, hollow=.62, handles=1, handle_r=.14, spout="lip", color=CERAMIC, height=.1)
Vt("petri_dish.n.01", "watch_glass.n.01", profile=((.5, 0), (.5, .12)), hollow=.1, wall=.015, height=.02, **GLASSY)
# bottles, jars, jugs, vases, urns
Vt("bottle.n.01", profile="bottle", lid="cap", color=(60, 130, 80), color2=(200, 40, 40), label=(.22, .5), height=.3, setting="table",
   spec=1.0, rough=.06)
Vt("wine_bottle.n.01", "magnum.n.01", "jeroboam.n.02", profile="wine_bottle", lid="cork", color=(40, 70, 45),
   label=(.2, .45), height=.32)
Vt("beer_bottle.n.01", "pop_bottle.n.01", "catsup_bottle.n.01", "whiskey_bottle.n.01", color=(120, 70, 30), height=.25)
Vt("water_bottle.n.01", "water_bottle.n.02", "canteen.n.01", "flask.n.01", "hip_flask.n.01", profile="bottle", color=(80, 150, 210),
   color2=(40, 80, 160), label=None, height=.25)
Vt("flask.n.01", "florence_flask.n.01", "erlenmeyer_flask.n.01", "retort.n.02", "phial.n.01", "phial.n.01", "carboy.n.01", "demijohn.n.01",
   profile="flask", lid="cork", label=None, height=.2, **GLASSY)
Vt("canteen.n.01", "hip_flask.n.01", profile=((.3, 0), (.36, .1), (.36, .8), (.2, .9), (.08, .92), (.08, 1.0)), sx=.55, glass=0,
   color=(110, 120, 80), lid="cap", color2=(50, 50, 50), spec=.4, rough=.5, height=.22)
Vt("jug.n.01", "pitcher.n.02", "pitcher.n.02", "creamer.n.02", "carafe.n.01", "carafe.n.01", "cruet.n.01", "cruse.n.01",
   profile="jug", handles=1, handle="tall", handle_y=.62, handle_r=.15, spout="lip", color=(215, 205, 190), height=.25,
   label=None, lid=None, **CER)
Vt("pitcher.n.02", "pitcher.n.02", "creamer.n.02", profile="pitcher", hollow=.3)
Vt("carafe.n.01", "carafe.n.01", "cruet.n.01", handles=0, spout=None, profile="flask", lid="cork", **GLASSY)
Vt("jar.n.01", "mason_jar.n.01", "cookie_jar.n.01", "jampot.n.01", "crock.n.03", "canopic_jar.n.01", "pickle_jar", profile="jar", lid="cap",
   color=(215, 230, 235), color2=(200, 50, 50), label=(.3, .6, (245, 235, 205)), fill=None, height=.2, setting="table", glass=1,
   spec=1.0, rough=.05)
Vt("crock.n.03", "canopic_jar.n.01", glass=0, color=(205, 185, 150), lid="dome", label=None, spec=.4, rough=.4)
Vt("vase.n.01", "jardiniere.n.01", profile="vase", glass=0, lid=None, label=None, color=(70, 110, 180), color2=(240, 235, 225),
   bands=(.3, .82), band_w=.025, height=.3, spec=.8, rough=.12)
Vt("urn.n.01", "urn.n.02", "amphora.n.01", "kylix.n.01", "krater.n.01", "hydria.n.01", "pithos.n.01", profile="urn", handles=2, handle="tall",
   handle_y=.72, handle_r=.1, handle_t=.03, color=TERRACOTTA, color2=(35, 28, 24), bands=(.45, .55), band_w=.03, height=.5,
   glass=0, label=None, lid=None, spec=.35, rough=.45, tex="pores")
Vt("urn.n.02", lid="dome", knob=1, color=(140, 145, 150), bands=(), spec=.9, rough=.2, tex=None, height=.45)
Vt("amphora.n.01", profile="amphora", handle_y=.8, handle_r=.12, height=.6)
Vt("gourd.n.01", "calabash.n.01", profile="gourd", color=(200, 160, 90), height=.25, spec=.3, rough=.5)
# pots, pans, kettles
Vt("pot.n.01", "stockpot.n.01", "saucepot.n.01", "caldron.n.01", "pottle.n.01", profile="pot", hollow=.9, handles=2, handle="lug",
   handle_y=.82, handle_r=.1, handle_t=.03, lid="dome", knob=1, color=(80, 82, 88), color2=(55, 55, 60), height=.22, setting="table", **MET)
Vt("caldron.n.01", "cauldron", profile="cauldron", lid=None, knob=0, hollow=.3, handles=1, handle="bail", bail_h=.9, legs=3,
   fill=(90, 160, 60), fill_y=.85, color=(45, 45, 50), height=.5, setting="room", spec=.5, rough=.4)
Vt("teapot.n.01", "coffeepot.n.01", "samovar.n.01", profile="teapot", hollow=0, handles=1, handle="loop", handle_y=.42, handle_r=.17,
   spout="tea", lid="dome", knob=1, color=(235, 232, 225), color2=(235, 232, 225), height=.2, **CER)
Vt("coffeepot.n.01", profile="coffeepot", spout="kettle", color=(190, 195, 205), color2=(40, 40, 45), **MET)
Vt("kettle.n.01", "teakettle.n.01", profile="kettle", hollow=0, handles=1, handle="bail", bail_h=.8, spout="kettle", lid="dome", knob=1,
   color=(190, 60, 50), color2=(40, 40, 45), height=.25, **MET)
Vt("pan.n.01", "frying_pan.n.01", "frying_pan.n.01", "omelet_pan.n.01", "saute_pan", "griddle.n.01", profile="pan", hollow=.17, wall=.03,
   handles=1, handle="long", handle_y=.15, handle_r=.75, handle_t=.04, color=(55, 55, 60), color2=(35, 30, 28), height=.06, setting="table",
   spec=.6, rough=.35)
Vt("saucepan.n.01", "double_boiler.n.01", "poacher.n.02", profile="saucepan", hollow=.9, handle_y=.85, handle_r=.65, color=(190, 195, 205), **MET)
Vt("wok.n.01", profile="wok", hollow=.36, handle_y=.36, handle_r=.6)
Vt("pan.n.03", "baking_pan", "roaster.n.04", "cake_pan", profile=((.55, 0), (.6, .3)), hollow=.25, handles=0, color=(150, 150, 155),
   height=.06, **MET)
Vt("pot.n.04", "pot.n.04", "planter.n.03", profile="flowerpot", hollow=.25, fill=SOIL, fill_y=.75, handles=0, lid=None,
   color=TERRACOTTA, height=.18, spec=.15, rough=.8, tex="pores")
# buckets, barrels, tubs, baskets, cans
Vt("bucket.n.01", "bucket.n.01", "dinner_pail.n.01", "wine_bucket.n.01", "slop_pail.n.01", "ice_bucket", profile="bucket", hollow=.9,
   handles=1, handle="bail", bail_h=.9, color=(160, 165, 172), color2=(70, 72, 78), bands=(.18, .82), band_w=.025, height=.3, setting="field",
   **MET)
Vt("barrel.n.02", "keg.n.02", "beer_barrel.n.01", "wine_cask.n.01", "pickle_barrel.n.01", "hogshead.n.02", "tun.n.01",
   "cooperage", profile="barrel", lid="flat", color=WOOD, color2=darker(WOOD, .8), hoops=(.12, .32, .68, .88), staves=18,
   height=.9, setting="room", spec=.25, rough=.6, tex="wood")
Vt("keg.n.02", hoops=(.1, .9), height=.5)
Vt("tub.n.02", "vat", "washtub.n.01", "bathtub.n.01", "hot_tub.n.01", profile="tub", sx=1.6, hollow=.5, fill=WATER, fill_y=.8,
   color=(240, 240, 238), height=.6, setting="room", **CER)
Vt("tub.n.02", "vat", "washtub.n.01", sx=1.0, staves=20, hoops=(.2, .8), color=WOOD, tex="wood", spec=.25, rough=.6, fill=None)
Vt("basket.n.01", "basket.n.01", "wicker_basket.n.01", "shopping_basket.n.01", "bushel_basket.n.01", "punnet.n.01",
   "creel.n.01", "skep.n.02", "workbasket.n.01", "wastepaper_basket.n.01", "hamper.n.02", "picnic_basket", profile="basket", hollow=.5,
   wall=.04, weave=1, handles=1, handle="bail", bail_h=1.0, color2=(170, 120, 60), color=(195, 145, 80), height=.3, setting="table",
   spec=.1, rough=.85)
Vt("hamper.n.02", "wastepaper_basket.n.01", profile="bucket", handles=0, handle="lug")
Vt("can.n.01", "tin.n.02", "beer_can.n.01", "soda_can.n.01", "coffee_can.n.01", "canister.n.02", "caddy.n.01", "milk_can.n.01", "oilcan.n.01",
   "cannikin.n.01", "tin_can", profile="can", hollow=0, label=(.12, .88, (200, 40, 40)), color=SILVER, height=.12, setting="table",
   lid=None, **MET)
Vt("canister.n.02", "caddy.n.01", profile="canister", lid="flat", label=(.3, .7, (230, 200, 120)))
Vt("milk_can.n.01", profile="urn", handles=2, handle="lug", lid="flat", label=None, height=.6)
Vt("oilcan.n.01", profile="kettle", spout="kettle", label=None, color=(200, 160, 60), handles=1, handle="loop")
Vt("watering_can.n.01", "watering_pot", profile="canister", spout="kettle", handles=1, handle="tall", handle_y=.6, color=(70, 150, 90),
   height=.3, setting="field", **MET)
Vt("thimble.n.02", profile="thimble", color=SILVER, ribs=0, height=.03, **MET)
Vt("mortar.n.03", "crucible.n.01", profile="bowl", hollow=.5, color=(150, 145, 140), height=.12, spec=.2, rough=.8, tex="stone", bands=())
Vt("churn.n.01", "butter_churn", profile="barrel", hoops=(.15, .85), staves=14, lid="flat", color=WOOD, tex="wood", height=.9)
Vt("censer.n.01", "censer.n.01", profile="lantern", cage=.4, color=BRASS, height=.3, **MET)
Vt("well.n.02", profile="bucket", hollow=.2, color=(150, 145, 140), tex="stone", height=1.0, setting="field")
Vt("tank.n.02", "tank.n.02", profile="canister", sx=1.0, color=(170, 175, 180), height=3.0, setting="field", **MET)
Vt("hourglass.n.01", "sandglass.n.01", profile="hourglass", color=(220, 205, 160), glass=1, height=.2)
Vt("egg_cup", "eggcup.n.01", profile="goblet", color=CERAMIC, glass=0, fill=None, height=.06)
Vt("piggy_bank.n.01", "savings_bank.n.02", profile="egg", sx=1.4, color=(240, 160, 180), height=.15)
Vt("shaker.n.03", "saltshaker.n.01", "pepper_shaker.n.01", "saltcellar.n.01", profile="canister", lid="dome", color=GLASS, glass=1,
   color2=SILVER, fill=None, height=.08)
Vt("salt_shaker", "saltshaker.n.01", fill=(245, 245, 245))
# bells
Vt("bell.n.01", "handbell.n.01", "cowbell.n.01", "sleigh_bell.n.01", "church_bell.n.01", "carillon.n.01",
   profile="bell", top_loop=1, clapper=1, color=GOLD, height=.3, setting="table", spec=.95, rough=.12)
# lights
Vt("source_of_illumination.n.01", "lamp.n.01", "lamp.n.02", "light.n.02", "electric_lamp.n.01", "table_lamp.n.01", "reading_lamp.n.01",
   profile="lamp", shade=(.42, .26, .55, 1.0), glow=.25, color=(200, 170, 110), color2=(245, 232, 200), height=.55, setting="room",
   spec=.6, rough=.3)
Vt("floor_lamp.n.01", "standing_lamp", profile="floor_lamp", shade=(.36, .24, .76, 1.0), height=1.6)
Vt("lantern.n.01", "hurricane_lamp.n.01", "gas_lamp.n.01", "oil_lamp.n.01", "jack-o'-lantern.n.02", "paper_lantern", profile="lantern",
   cage=.55, glow=1.0, shade=None, color=(45, 45, 50), height=.35, spec=.6, rough=.3)
Vt("oil_lamp.n.01", "aladdin's_lamp.n.01", "spirit_lamp.n.01", "rushlight.n.01", profile="oil_lamp", shade=None, sx=1.5, spout=None, flame=1,
   handles=1, handle="loop", handle_y=.35, handle_r=.12, color=BRASS, height=.15, **MET)
Vt("candle.n.01", "taper", "vigil_light.n.01", "dip.n.07", "tea_light", "votive", profile="candle", shade=None, flame=1, color=WAX,
   height=.2, setting="table", spec=.3, rough=.6)
Vt("candlestick.n.01", "candelabrum.n.01", "candlestand", "sconce.n.03", "menorah.n.01", profile="candlestick", shade=None, candle=(.06, .45),
   flame=1, color=BRASS, color2=WAX, height=.35, setting="table", **MET)
Vt("streetlight.n.01", "street_lamp", "lamppost.n.01", profile=((.12, 0), (.1, .05), (.04, .1), (.035, .8)), shade=(.2, .06, .78, .9),
   glow=1.0, color=(50, 55, 60), color2=(60, 60, 65), height=4.0, setting="street", **MET)
# bags and cases (soft containers): a sack is a lumpy solid of revolution tied at the neck; a handbag / case is a
# flattened one with a carrying handle
Vt("bag.n.01", "sack.n.01", "drawstring_bag.n.01", "gunnysack.n.01", "sandbag.n.01", "mailbag.n.01", "money_bag", profile="sack", lumpy=.05,
   bands=(.87,), band_w=.02, color=(190, 160, 110), color2=(120, 80, 45), spec=.05, rough=.95, height=.5, setting="room", lid=None)
Vt("duffel_bag.n.01", "sea_bag.n.01", "kit_bag", "gym_bag", profile="canister", lumpy=.02, sx=1.0, sz=1.0, handles=1, handle="bail",
   bail_h=.5, color=(60, 80, 120), color2=(30, 30, 35), bands=(), height=.35)
Vt("bag.n.04", "handbag", "purse.n.01", "clutch_bag.n.01", "tote_bag.n.01", "shoulder_bag.n.01", "satchel.n.01", "reticule.n.02",
   profile="handbag", sx=1.5, sz=.45, lumpy=0, handles=1, handle="bail", bail_h=.9, handle_t=.03, color=(150, 40, 45), color2=(150, 40, 45),
   bands=(.62,), band_w=.02, spec=.5, rough=.35, height=.25, setting="table", lid=None)
Vt("case.n.05", "briefcase.n.01", "suitcase.n.01", "bag.n.06", "attache_case.n.01", "kit.n.01", "portfolio.n.01", "carton.n.02", "toolbox",
   profile=((.42, 0), (.45, .04), (.45, .92), (.42, 1.0)), sx=1.6, sz=.25, boxy=1, handles=1, handle="bail", bail_h=.45, handle_t=.03,
   color=(90, 60, 40), color2=(40, 35, 30), bands=(.5,), band_w=.015, spec=.4, rough=.4, height=.4, setting="room", lid=None)
Vt("canteen.n.01", "hip_flask.n.01", profile=((.05, 0), (.25, .05), (.36, .2), (.4, .42), (.36, .64), (.25, .78), (.08, .84), (.07, .95)),
   sx=1.0, sz=.4, glass=0, color=(110, 120, 80), lid="cap", color2=(50, 50, 50), spec=.4, rough=.5, height=.22)
# headwear / regalia kept here because they are solids of revolution
Vt("crown", "crown.n.04", "diadem.n.01", "coronet.n.01", profile="crown", hollow=.95, wall=.03, crown=7, jewels=(200, 30, 50), color=GOLD,
   height=.2, setting="table", spec=.95, rough=.12, glass=0)
Vt("helmet", "helmet.n.02", "helmet.n.01", "hard_hat.n.02", "crash_helmet.n.01", "army_helmet", "pith_helmet", "spiked_helmet",
   profile="helmet", visor=1, bands=(.04,), band_w=.035, color=(205, 40, 40), color2=(30, 30, 34), height=.3, setting="table",
   spec=.9, rough=.12, glass=0)
Vt("helmet.n.01", "armet.n.01", "basinet.n.01", "burgonet.n.01", "casque.n.01", "morion.n.01", "sallet.n.01", "spiked_helmet", visor=0,
   nasal=1, color=(170, 175, 185), color2=(120, 90, 50))
Vt("crystal ball", "crystal_ball.n.01", profile="orb", glass=1, color=(175, 205, 245), label=(0, .17, (90, 55, 35)), height=.3, setting="table")
Vt("lightbulb", "light_bulb.n.01", "incandescent_lamp", profile="bulb", glass=1, color=(250, 245, 215), label=(.0, .26, (175, 175, 180)),
   shade=None, glow=0, height=.12, setting="table")
Vt("aquarium.n.01", "fish_tank", profile=((.42, 0), (.45, .02), (.45, .98)), boxy=1, sx=1.4, sz=.6, hollow=.95, wall=.03,
   fill=(120, 190, 220), fill_y=.85, fish=3, bands=(.02, .98), band_w=.03, color2=(30, 30, 34), glass=1, color=(200, 225, 235), height=.5, setting="room")
Vt("goldfish_bowl.n.01", profile=((.2, 0), (.3, .05), (.45, .4), (.4, .8), (.3, .95)), boxy=0, sx=1.0, sz=1.0, hollow=.85, fish=1)
Vt("ashtray.n.01", profile=((.3, 0), (.33, .05), (.4, .35)), hollow=.25, color=(180, 210, 225), glass=1, height=.04)
Vt("tray.n.01", "salver.n.01", "tea_tray", "serving_tray", profile=((.45, 0), (.48, .02), (.5, .14)), sx=1.5, boxy=1, hollow=.1, wall=.025,
   handles=2, handle="lug", handle_y=.1, handle_r=.06, tiltx=40, color=(190, 195, 205), height=.25, setting="table", spec=.9, rough=.2)
# concept names whose main WordNet sense is not the object (the 3D renderer borrows these word-level entries as-is)
Vt("barrel", profile="barrel", lid="flat", color=WOOD, color2=darker(WOOD, .8), hoops=(.12, .32, .68, .88), staves=18, height=.9,
   setting="room", spec=.25, rough=.6, tex="wood")
Vt("cooking pot", profile="pot", hollow=.9, handles=2, handle="lug", handle_y=.82, handle_r=.1, handle_t=.03, lid="dome", knob=1,
   color=(185, 190, 200), color2=(55, 55, 60), height=.24, setting="table", **MET)
Vt("pitcher", profile="pitcher", hollow=.3, handles=1, handle="tall", handle_y=.62, handle_r=.15, spout="lip", color=(80, 130, 200), height=.26,
   setting="table", **CER)
Vt("trophy", profile="trophy", hollow=.4, handles=2, handle="ring", handle_y=.78, handle_r=.14, handle_t=.03, color=GOLD, color2=(60, 40, 25),
   bands=(.05,), band_w=.05, height=.35, setting="table", spec=.95, rough=.1)
Vt("plate", profile="plate", hollow=.07, wall=.03, tiltx=40, base_col=CERAMIC, color=CERAMIC, bands=(.62, .97,), band_w=.014, color2=(60, 90, 170), height=.2,
   setting="table", **CER)
# words whose top WordNet sense is not the object: pin the sense (the word inherits that sense's ancestors)
for _w, _s in (("pitcher", "pitcher.n.02"), ("barrel", "barrel.n.02"), ("plate", "plate.n.04"), ("tumbler", "tumbler.n.02"),
               ("tub", "tub.n.02"), ("urn", "urn.n.01"), ("trophy", "trophy.n.02"), ("crown", "crown.n.04"), ("helmet", "helmet.n.02"),
               ("tray", "tray.n.01"), ("kettle", "kettle.n.01"), ("pot", "pot.n.01"), ("pan", "pan.n.01"), ("glass", "glass.n.02"),
               ("cup", "cup.n.01"), ("bowl", "bowl.n.01"), ("dish", "dish.n.01"), ("jug", "jug.n.01"), ("can", "can.n.01")):
    TAXA.setdefault(_w, {})["synset"] = _s
