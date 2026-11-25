"""Non-mammal animals, part 4: invertebrates.
arthropod : insects (beetles, butterflies, bees, ants, flies, dragonflies, grasshoppers, mantises), spiders, scorpions,
            crabs, lobsters / shrimps / crayfish, centipedes and millipedes (plan=...)
mollusc   : snail, slug, clam / scallop / oyster, octopus, squid, nautilus
radial    : jellyfish, starfish, sea urchin, anemone, coral, sea cucumber
worm      : earthworms, leeches, caterpillars / grubs (larvae)
"""
import numpy as np
from . import family, taxon
from ..models import Part, V, darker
from .. import sdf as S
from .animals_other import (rcone, chain, mirror_z, eyes, lighter, rotz, rotx, flat_fin, fit, hashable, make_aspect, like, mix,
                            is_flying)


def _turn(parts, ang):
    """turn a whole raw model about the vertical axis (so a crab / starfish faces the viewer)."""
    for pt in parts:
        pt.fn = (lambda f: (lambda p: f(S.rot_y(p, ang))))(pt.fn)
    return parts


def _tilt_x(parts, ang, c=(0, 0, 0)):
    for pt in parts:
        pt.fn = (lambda f: (lambda p: f(rotx(p, c, ang))))(pt.fn)
    return parts


def _wing(q, hinge, verts, ang, half=.006):
    """a flat wing: polygon `verts` in (x, out) coordinates hinged along x at `hinge`, raised by `ang` (0 = flat out
    along +z, pi/2 = straight up). q is mirrored in z by the caller."""
    r = rotx(q, hinge, -ang)
    return flat_fin(r, verts, half, c=hinge, plane="xz", round_=min(half * .8, .005))


def _wing_rim(q, hinge, verts, ang, w, half=.006):
    """the dark border band (width w) just inside a _wing outline, slightly proud of the wing surface."""
    r = rotx(q, hinge, -ang) - np.asarray(hinge, float)
    d2 = S.polygon2d(r[:, 0], r[:, 2], verts)
    slab = np.abs(r[:, 1]) - (half + .0015)
    return np.maximum(np.maximum(d2, slab), -(d2 + w))


# =====================================================================================================
# ARTHROPOD
# =====================================================================================================
ARTH_DEFAULTS = dict(
    plan="insect",       # insect | spider | scorpion | crab | lobster | shrimp | centipede | millipede | tick
    head=.1,             # head radius
    thorax=.1,           # thorax radius
    abdomen=(.2, .13),   # abdomen half-length, radius
    abd_shape="oval",    # oval | round | pointed | long (dragonfly) | segmented
    leg=.28,             # leg length
    leg_r=.014,
    jump=0,              # big folded hind legs (grasshopper, cricket, flea)
    raptorial=0,         # folded grabbing front legs (mantis)
    antennae="thin",     # thin | club (butterfly) | feather (moth) | elbow (ant) | long (cricket, lobster) | none
    ant_len=.25,
    wings="none",        # none | clear (fly, bee) | long (dragonfly) | butterfly | moth | elytra (beetle) | tegmina (grasshopper)
    wing_size=1.0,
    wing_col=None,       # wing colour (butterfly main colour = the animal colour; clear wings default pale glassy)
    wing_pat=None,       # pattern on the wings (spots = eyespots, bands, stripes)
    mandibles=0.0,       # pincer jaws (stag beetle, ant)
    horn=0.0,            # rhinoceros beetle horn
    stinger=0,
    proboscis=0.0,       # mosquito / butterfly tongue
    claws=1.0,           # crab / lobster / scorpion claw size
    color2=None,         # second colour (bee bands, belly, underside)
    pat=None,            # body / abdomen pattern
    eye=1.0,
    eye_col=(22, 18, 18),
    fuzzy=0,             # hairy body (bee, tarantula)
    segments=12,         # centipede / millipede segment count
    glow=0.0,            # firefly tail glow
)


def _legs_fn(roots, knees, feet, r):
    def fn(p):
        q = mirror_z(p)
        d = None
        for a, k, f in zip(roots, knees, feet):
            e = chain(q, [a, k, f], [r * 1.2, r, r * .8])
            d = e if d is None else np.minimum(d, e)
        return d
    return fn


def _insect(P, col, flying):
    col = tuple(col or (70, 60, 50))
    c2 = tuple(P.color2) if P.color2 else darker(col, .5)
    hr, tr = P.head, P.thorax
    al, ar = P.abdomen
    L = P.leg
    y = max(L * .55, tr * 1.1) if not flying else .3
    T = np.array([0, y, 0])
    Hc = T + np.array([tr + hr * .8, hr * .2, 0])
    shape = P.abd_shape
    A = T + np.array([-tr - al * .85, (al * .1 if shape != "long" else 0), 0])
    parts = []

    def thorax(p):
        return S.ellipsoid(p, T, V(tr * 1.05, tr * .9, tr * .9))

    def head(p):
        return S.ellipsoid(p, Hc, V(hr * .95, hr, hr * .95))

    def abdomen(p):
        if shape == "long":
            return rcone(p, T - [tr * .8, 0, 0], T - [tr + al * 2, -al * .1, 0], ar, ar * .6)
        if shape == "pointed":
            return rcone(p, A + [al * .6, 0, 0], A - [al * .9, al * .15, 0], ar, ar * .15)
        if shape == "round":
            return S.ellipsoid(p, A, V(al, ar * 1.1, ar * 1.05))
        return S.ellipsoid(rotz(p, A, -.15), A, V(al, ar, ar))
    abd_pat = P.pat
    parts.append(Part(lambda p: S.smin(thorax(p), head(p), .02), col, spec=.6, rough=.3, tex="fur" if P.fuzzy else None))
    parts.append(Part(abdomen, col, k=.015 if shape != "pointed" else .03, spec=.65, rough=.25, tex="fur" if P.fuzzy else None, pat=abd_pat))
    # legs: 3 pairs, root under the thorax, knee up-out, foot on the ground
    if not flying or True:
        roots, knees, feet = [], [], []
        for i, dx in enumerate((tr * .6, 0, -tr * .6)):
            hind = i == 2
            spread = 1.0 + .25 * hind
            a = np.array([dx, y - tr * .5, tr * .5])
            fx = dx + (L * .45 if i == 0 else -L * .1 if i == 1 else -L * .6)
            fz = tr * .5 + L * .55 * spread
            fy = .01 if not flying else y - L * .55
            k = np.array([(dx + fx) / 2, y + L * .2 if not flying else y - L * .1, (tr * .5 + fz) / 2 + .02])
            if hind and P.jump:
                k = np.array([dx - L * .55, y + L * .5, tr * .9])
                f = np.array([dx - L * .95, .01, tr * .9])
            elif i == 0 and P.raptorial:
                k = np.array([dx + L * .5, y + L * .1, tr * .6])
                f = np.array([dx + L * .3, y - L * .1, tr * .6])
            else:
                f = np.array([fx, fy, fz])
            roots.append(a)
            knees.append(k)
            feet.append(f)
        lr = P.leg_r * (1.6 if P.jump else 1)
        parts.append(Part(_legs_fn(roots, knees, feet, P.leg_r), darker(col, .7), k=.01, spec=.5, rough=.35))
        if P.jump:
            jk = knees[2]
            parts.append(Part(lambda p: rcone(mirror_z(p), roots[2], jk, lr * 2.2, lr * 1.2), col, k=.02, spec=.55, rough=.3))
    # antennae
    if P.antennae != "none":
        al_ = P.ant_len
        b = Hc + np.array([hr * .6, hr * .7, hr * .35])
        if P.antennae == "elbow":
            m = b + np.array([0, al_ * .5, al_ * .1])
            e = m + np.array([al_ * .5, al_ * .1, al_ * .1])
        elif P.antennae == "long":
            m = b + np.array([al_ * .2, al_ * .4, al_ * .1])
            e = m + np.array([-al_ * .5, al_ * .5, al_ * .3])
        else:
            m = b + np.array([al_ * .4, al_ * .5, al_ * .12])
            e = m + np.array([al_ * .35, al_ * .35, al_ * .1])

        def ant(p):
            q = mirror_z(p)
            d = chain(q, [b, m, e], [.009, .007, .006])
            if P.antennae == "club":
                d = np.minimum(d, S.sphere(q, e, .022))
            elif P.antennae == "feather":
                d = np.minimum(d, S.ellipsoid(q, (m + e) / 2, V(.05, .05, .012)))
            return d
        parts.append(Part(ant, darker(col, .6), spec=.4, rough=.4))
    # wings
    ws = P.wing_size
    wk = P.wings
    if wk != "none":
        hinge = T + np.array([0, tr * .75, tr * .3])
        if wk in ("butterfly", "moth"):
            wcol = tuple(P.wing_col) if P.wing_col else col
            # rule: butterfly wings stand up in a V (folded upright when resting), moths spread them flat
            ang = (1.0 if wk == "butterfly" else .35) if not flying else (.8 if wk == "butterfly" else .5)
            # rounded fore wing (big, toward the head) and hind wing (smaller, behind)
            fore = [(.04, 0), (.13 * ws, .16 * ws), (.16 * ws, .3 * ws), (.12 * ws, .4 * ws), (.02 * ws, .44 * ws), (-.08 * ws, .38 * ws),
                    (-.06, .04)]
            hind = [(-.03, 0), (-.02 * ws, .2 * ws), (-.08 * ws, .3 * ws), (-.18 * ws, .3 * ws), (-.25 * ws, .2 * ws), (-.22 * ws, .08 * ws),
                    (-.12, 0)]
            if wk == "moth":
                fore = [(.06, 0), (.04 * ws, .2 * ws), (-.02 * ws, .4 * ws), (-.12 * ws, .42 * ws), (-.12, .05)]
                hind = [(-.04, 0), (-.1 * ws, .22 * ws), (-.2 * ws, .24 * ws), (-.24 * ws, .14 * ws), (-.18, 0)]

            def wings(p):
                q = mirror_z(p)
                hinge2 = hinge * np.array([1, 1, 0]) + np.array([0, 0, .005])
                return np.minimum(_wing(q, hinge2, fore, ang + (.05 if wk == "butterfly" else 0)), _wing(q, hinge2, hind, ang - .05))
            # rule: thin wings are lit from behind as often as from the front; a little glow keeps their colour vivid
            parts.append(Part(wings, wcol, spec=.3, rough=.5, pat=P.wing_pat, emit=.25 if wk == "butterfly" else 0))
            # dark wing border / veins: a darker rim inside the wing outline
            if wk == "butterfly":
                def rim(p):
                    q = mirror_z(p)
                    hinge2 = hinge * np.array([1, 1, 0]) + np.array([0, 0, .005])
                    return np.minimum(_wing_rim(q, hinge2, fore, ang + .05, .022 * ws), _wing_rim(q, hinge2, hind, ang - .05, .022 * ws))
                parts.append(Part(rim, c2 if P.color2 else (25, 22, 22), spec=.3, rough=.5))
        elif wk == "elytra":
            wcol = tuple(P.wing_col) if P.wing_col else col

            def ely(p):
                q = mirror_z(p)
                c = A + np.array([al * .1, ar * .25, ar * .48])
                d = S.ellipsoid(q, c, V(al * 1.08, ar * .9, ar * .62))
                return np.maximum(d, -(q[:, 2] - .004))
            parts.append(Part(ely, wcol, k=.0, spec=.85, rough=.12, pat=P.wing_pat))
        elif wk == "tegmina":
            wcol = tuple(P.wing_col) if P.wing_col else darker(col, .85)
            parts.append(Part(lambda p: S.ellipsoid(mirror_z(p), A + np.array([-al * .1, ar * .7, ar * .55]), V(al * 1.3, ar * .45, .015)),
                              wcol, k=.01, spec=.5, rough=.35))
        else:   # clear membranes: fly / bee (2 short), dragonfly (4 long, spread)
            wcol = tuple(P.wing_col) if P.wing_col else (190, 210, 222)
            if wk == "long":
                w1 = [(.03, 0), (.03, .3 * ws), (-.02, .36 * ws), (-.05, .3 * ws), (-.04, 0)]
                w2 = [(-.06, 0), (-.06, .28 * ws), (-.1, .33 * ws), (-.14, .27 * ws), (-.12, 0)]
                ang = .12
            else:
                w1 = [(.02, 0), (-.06 * ws, .1 * ws), (-.24 * ws, .16 * ws), (-.3 * ws, .1 * ws), (-.1, 0)]
                w2 = None
                ang = .55 if not flying else 1.0

            def wings(p):
                q = mirror_z(p)
                h2 = hinge * np.array([1, 1, 0]) + np.array([0, 0, tr * .2])
                d = _wing(q, h2, w1, ang if wk == "long" else ang, .004)
                if w2 is not None:
                    d = np.minimum(d, _wing(q, h2, w2, ang + .08, .004))
                return d
            parts.append(Part(wings, wcol, spec=1.0, rough=.06))
    # head details
    if P.mandibles > 0:
        mb = Hc + np.array([hr * .8, -hr * .35, 0])
        parts.append(Part(lambda p: chain(mirror_z(p), [mb + [0, 0, hr * .3], mb + [P.mandibles * .6, P.mandibles * .1, hr * .5],
                                                        mb + [P.mandibles, 0, hr * .1]], [.014, .011, .006]),
                          darker(col, .6), k=.01, spec=.6, rough=.3))
    if P.horn > 0:
        parts.append(Part(lambda p: chain(p, [Hc + [hr * .5, hr * .3, 0], Hc + [hr + P.horn * .5, hr + P.horn * .3, 0],
                                              Hc + [hr + P.horn * .6, hr + P.horn * .8, 0]], [hr * .35, hr * .2, .008]),
                          col, k=.02, spec=.7, rough=.2))
    if P.stinger:
        tip = A - np.array([al * 1.0, al * .1, 0])
        parts.append(Part(lambda p: rcone(p, tip, tip - [.05, .02, 0], .012, .002), (30, 25, 20), spec=.5, rough=.3))
    if P.proboscis > 0:
        pb = Hc + np.array([hr * .8, -hr * .4, 0])
        parts.append(Part(lambda p: rcone(p, pb, pb + [P.proboscis * .5, -P.proboscis, 0], .008, .004), darker(col, .5), spec=.4, rough=.4))
    if P.glow > 0:
        parts.append(Part(lambda p: np.maximum(abdomen(p) - .004, (p[:, 0] - (A[0] - al * .2))), (250, 245, 120), emit=P.glow, spec=.3,
                          rough=.4))
    ec = Hc + np.array([hr * .45, hr * .3, hr * .62])
    parts += eyes(tuple(ec), hr * .45 * P.eye, (.5, .25, .82), white=P.eye_col == (22, 18, 18), iris=tuple(P.eye_col), pupil=.7)
    return parts


def _spider(P, col):
    col = tuple(col or (45, 40, 38))
    c2 = tuple(P.color2) if P.color2 else lighter(col, .25)
    L = P.leg
    y = L * .45
    C = np.array([.05, y, 0])
    al, ar = P.abdomen
    A = C + np.array([-.08 - al * .8, al * .25, 0])
    hr = P.head
    roots, knees, feet = [], [], []
    for i, ang in enumerate((.55, .15, -.25, -.7)):
        dirv = np.array([np.sin(ang) * 1.1, 0, np.cos(ang)])
        a = C + np.array([np.sin(ang) * hr * .6, -hr * .2, hr * .5])
        k = a + dirv * L * .5 + np.array([0, L * .45, 0])
        f = a + dirv * L * 1.05
        f[1] = .01
        roots.append(a)
        knees.append(k)
        feet.append(f)
    parts = [Part(lambda p: S.smin(S.ellipsoid(p, C, V(hr * 1.1, hr * .85, hr)), S.ellipsoid(rotz(p, A, -.35), A, V(al, ar, ar * .95)), .03),
                  col, spec=.45, rough=.45, tex="fur" if P.fuzzy else None, pat=P.pat),
             Part(_legs_fn(roots, knees, feet, P.leg_r), darker(col, .85), k=.015, spec=.4, rough=.45, tex="fur" if P.fuzzy else None)]
    if P.color2:
        parts.append(Part(lambda p: np.maximum(S.ellipsoid(rotz(p, A, -.35), A, V(al, ar, ar * .95)) - .004,
                                                S.ellipsoid(p, A + [-.02, ar * .6, 0], V(al * .55, ar * .5, ar * .5))), c2, spec=.4, rough=.45))
    # fangs
    parts.append(Part(lambda p: rcone(mirror_z(p), C + [hr * .9, -hr * .3, hr * .25], C + [hr * 1.15, -hr * .8, hr * .2], .016, .005),
                      darker(col, .6), k=.01, spec=.5, rough=.3))
    parts += eyes(tuple(C + np.array([hr * .8, hr * .35, hr * .32])), hr * .3 * P.eye, (.75, .15, .6))
    parts += eyes(tuple(C + np.array([hr * .65, hr * .62, hr * .55])), hr * .14 * P.eye, (.6, .4, .6), white=False)
    return parts


def _claw(q, base, d, size, open_=.35):
    """a crab / lobster pincer at `base` pointing along d (unit, in the xz/xy plane): palm + fixed finger + movable finger."""
    d = np.asarray(d, float)
    d /= np.linalg.norm(d)
    up = np.array([0, 1.0, 0])
    palm_c = base + d * size * .55
    palm = S.ellipsoid(q, palm_c, V(size * .55, size * .32, size * .32)) if abs(d[0]) > .9 else S.sphere(q, palm_c, size * .38)
    tip0 = palm_c + d * size * .4
    f1 = rcone(q, tip0 - up * size * .08, tip0 + d * size * .55 - up * size * .05, size * .17, size * .04)
    f2 = rcone(q, tip0 + up * size * .1, tip0 + d * size * .5 + up * size * (.08 + open_ * .3), size * .14, size * .035)
    return np.minimum(np.minimum(palm, f1), f2)


def _crab(P, col):
    col = tuple(col or (215, 80, 45))
    c2 = tuple(P.color2) if P.color2 else lighter(col, .4)
    cw = .32
    ch = .15
    y = P.leg * .45 + ch * .5
    C = np.array([0, y, 0])
    L = P.leg
    roots, knees, feet = [], [], []
    for ang in (.35, .05, -.25, -.55):
        dirv = np.array([np.sin(ang), 0, np.cos(ang)])
        a = C + np.array([np.sin(ang) * .12, -ch * .3, cw * .7 * np.cos(ang)])
        k = a + dirv * L * .55 + np.array([0, L * .35, 0])
        f = a + dirv * L * 1.0
        f[1] = .01
        roots.append(a)
        knees.append(k)
        feet.append(f)
    cs = .16 * P.claws

    def claws(p):
        q = mirror_z(p)
        arm0 = C + np.array([.14, -ch * .1, cw * .45])
        arm1 = arm0 + np.array([.1, .04, .12])
        d = chain(q, [arm0, arm1], [.035, .04])
        return np.minimum(d, _claw(q, arm1, (1, .25, .15), cs))

    parts = [Part(lambda p: S.ellipsoid(p, C, V(.24, ch, cw)) * .95, col, spec=.6, rough=.3, tex="speckle", pat=P.pat),
             Part(lambda p: np.maximum(S.ellipsoid(p, C, V(.24, ch, cw)) - .003, p[:, 1] - (C[1] - ch * .3)), c2, spec=.5, rough=.35),
             Part(_legs_fn(roots, knees, feet, P.leg_r * 1.3), col, k=.01, spec=.55, rough=.3),
             Part(claws, col, k=.02, spec=.6, rough=.28)]
    stalk = lambda p: rcone(mirror_z(p), C + [.18, ch * .5, .06], C + [.22, ch * 1.3, .08], .014, .012)
    parts.append(Part(stalk, col, k=.01, spec=.5, rough=.3))
    parts += eyes(tuple(C + np.array([.225, ch * 1.3 + .03, .08])), .032 * P.eye, (.6, .3, .5), pupil=.7)
    return parts


def _lobster(P, col, shrimp=False):
    col = tuple(col or (200, 60, 40))
    L = P.leg
    y = .12 if not shrimp else .2
    segs = 6
    pts = []
    for i in range(segs + 1):
        t = i / segs
        if shrimp:
            a = t * 2.4
            pts.append((.1 - .32 * np.sin(a) * .9, y + .18 * (1 - np.cos(a)) * .55 - .02 * t, 0))
        else:
            pts.append((.05 - t * .55, y + .02 - .05 * t * t, 0))
    rs = [.075 * (1 - .45 * i / segs) for i in range(segs + 1)]
    ceph = (np.array([.12, y + .03, 0]), np.array([.42, y + .02, 0]))

    def body(p):
        q = p.copy()
        q[:, 1] = (q[:, 1] - y) * 1.15 + y
        d = rcone(q, ceph[0], ceph[1], .09, .05)
        d = np.minimum(d, chain(q, pts, rs))
        return d * .85
    tail_end = np.array(pts[-1])
    tdir = tail_end - np.array(pts[-2])
    tdir /= np.linalg.norm(tdir)
    fan_ang = np.arctan2(tdir[1], -tdir[0])

    def fan(p):
        q = rotz(p, tail_end, -fan_ang)
        v = [(0, 0), (-.12, .12), (-.16, .05), (-.17, -.0), (-.16, -.05), (-.12, -.12)]
        return flat_fin(q, v, .012, c=tail_end + [.01, 0, 0], plane="xz", round_=.008)

    def segs_fn(p):
        # rule: darker rings between abdomen segments
        d = body(p) - .003
        best = None
        for i in range(1, segs):
            c = np.array(pts[i])
            e = S.sphere(p, c, rs[i] * 1.3)
            e = np.maximum(e, np.abs((p - c) @ (np.array(pts[i + 1]) - np.array(pts[i - 1])) / np.linalg.norm(np.array(pts[i + 1]) - np.array(pts[i - 1]))) - .007)
            best = e if best is None else np.minimum(best, e)
        return np.maximum(d, best)
    roots, knees, feet = [], [], []
    for i, dx in enumerate((.36, .3, .24, .18)):
        a = np.array([dx, y - .03, .04])
        k = a + np.array([-.02, L * .2, L * .45])
        f = np.array([dx - .04, .01, L * .65])
        roots.append(a)
        knees.append(k)
        feet.append(f)
    parts = [Part(body, col, spec=.65, rough=.25, tex="speckle", pat=P.pat),
             Part(segs_fn, darker(col, .7), spec=.5, rough=.3),
             Part(fan, col, k=.02, spec=.6, rough=.28),
             Part(_legs_fn(roots, knees, feet, P.leg_r), col, k=.01, spec=.5, rough=.3)]
    if P.claws > .2:
        cs = .2 * P.claws

        def claws(p):
            q = mirror_z(p)
            a0 = np.array([.4, y, .05])
            a1 = a0 + np.array([.1, .02, .14])
            return np.minimum(chain(q, [a0, a1, a1 + np.array([.1, .02, .0])], [.03, .03, .035]),
                              _claw(q, a1 + np.array([.1, .02, 0]), (1, .1, -.05), cs))
        parts.append(Part(claws, col, k=.02, spec=.6, rough=.28))
    H = ceph[1]
    parts.append(Part(lambda p: chain(mirror_z(p), [H + [0, .02, .02], H + [.25, .2, .08], H + [.15, .42, .18]], [.008, .006, .004]),
                      darker(col, .8), spec=.4, rough=.4))
    parts.append(Part(lambda p: rcone(p, H + [0, .03, 0], H + [.07, .04, 0], .025, .006), col, k=.02, spec=.6, rough=.3))
    parts += eyes(tuple(H + np.array([-.02, .06, .035])), .022 * P.eye, (.5, .3, .8), pupil=.7)
    return parts


def _centipede(P, col, milli=False):
    col = tuple(col or (150, 70, 40))
    n = max(5, int(P.segments))
    xs = np.linspace(.5, -.5, n)
    r = .05 if not milli else .055
    pts = np.array([(x, r * 1.1, .12 * np.sin(x * 5.5)) for x in xs])

    def body(p):
        d = chain(p, [tuple(q) for q in pts], [r * 1.05] + [r] * (n - 2) + [r * .6])
        return d

    def rings(p):
        # rule: segment rings = a darker band every segment
        ts = np.clip(np.round((p[:, 0] - xs[-1]) / (xs[0] - xs[-1]) * (n - 1)), 0, n - 1).astype(int)
        cx = xs[ts] + (xs[0] - xs[-1]) / (n - 1) * .5
        return np.maximum(body(p) - .003, np.abs(p[:, 0] - cx) - .012)

    def legs(p):
        # one pair of legs per segment, as short capsules (vectorised via nearest segment)
        q = p.copy()
        sl = (xs[0] - xs[-1]) / (n - 1)
        idx = np.clip(np.round((xs[0] - q[:, 0]) / sl), 1, n - 2).astype(int)
        c = pts[idx]
        rel = q - c
        side = np.sign(rel[:, 2])
        side[side == 0] = 1
        a = np.stack([np.zeros(len(q)), np.zeros(len(q)) - r * .3, side * r * .7], -1)
        ln = .09 if not milli else .045
        b = np.stack([np.zeros(len(q)) - ln * .2, -c[:, 1] + .01, side * (r + ln)], -1)
        pa, ba = rel - a, b - a
        h = np.clip((pa * ba).sum(-1) / (ba * ba).sum(-1), 0, 1)
        return S.length(pa - h[:, None] * ba) - .009
    parts = [Part(body, col, spec=.65, rough=.25, pat=P.pat), Part(rings, darker(col, .6), spec=.5, rough=.3),
             Part(legs, darker(col, .8) if not milli else lighter(col, .3), k=.0, spec=.4, rough=.4)]
    H = pts[0]
    parts.append(Part(lambda p: chain(mirror_z(p), [H + [r * .5, r * .5, r * .3], H + [.1, .08, .06], H + [.16, .06, .1]], [.008, .006, .004]),
                      darker(col, .7), spec=.4, rough=.4))
    parts += eyes(tuple(H + np.array([r * .6, r * .5, r * .55])), r * .35 * P.eye, (.6, .3, .7), pupil=.7)
    return parts


def _scorpion(P, col):
    col = tuple(col or (170, 130, 60))
    y = .08
    B = np.array([0, y, 0])

    def body(p):
        q = p.copy()
        d = S.ellipsoid(q, B, V(.2, .055, .1))
        # tail: segments arching up and over the back, ending in a bulb + sting
        tail = [B + [-.18, .0, 0], B + [-.3, .1, 0], B + [-.3, .26, 0], B + [-.2, .36, 0], B + [-.08, .35, 0]]
        d = np.minimum(d, chain(q, tail, [.04, .036, .033, .03, .035]))
        return d
    sting = B + np.array([-.08, .35, 0])
    roots, knees, feet = [], [], []
    for dx in (.06, .01, -.04, -.09):
        a = np.array([dx, y - .01, .07])
        roots.append(a)
        knees.append(a + np.array([-.02, .1, .1]))
        feet.append(np.array([dx - .05, .01, .22]))
    cs = .13 * P.claws

    def claws(p):
        q = mirror_z(p)
        a0 = B + np.array([.18, 0, .06])
        a1 = a0 + np.array([.1, .02, .1])
        return np.minimum(chain(q, [a0, a1, a1 + [.08, .0, -.02]], [.025, .022, .03]), _claw(q, a1 + [.08, 0, -.02], (1, .05, -.1), cs))
    parts = [Part(body, col, spec=.7, rough=.22),
             Part(lambda p: rcone(p, sting + [.0, .0, 0], sting + [.08, -.06, 0], .03, .004), darker(col, .45), k=.02, spec=.6, rough=.25),
             Part(_legs_fn(roots, knees, feet, P.leg_r), col, k=.01, spec=.6, rough=.25),
             Part(claws, col, k=.02, spec=.7, rough=.22)]
    parts += eyes(tuple(B + np.array([.17, .04, .03])), .02 * P.eye, (.6, .4, .6), pupil=.7)
    return parts


def _arth_raw(P, col, flying):
    pl = P.plan
    if pl == "spider" or pl == "tick":
        return _spider(P, col), -.75
    if pl == "crab":
        return _crab(P, col), -.95
    if pl in ("lobster", "shrimp"):
        return _lobster(P, col, shrimp=pl == "shrimp"), 0
    if pl in ("centipede", "millipede"):
        return _centipede(P, col, milli=pl == "millipede"), 0
    if pl == "scorpion":
        return _scorpion(P, col), 0
    return _insect(P, col, flying), 0


@family("arthropod", aspect=lambda Pm: _arth_aspect(Pm), **ARTH_DEFAULTS)
def f_arthropod(P, col, inst=None, _aspect_only=False):
    fly = is_flying(P, inst) and P.wings not in ("none", "elytra", "tegmina") and P.plan == "insect"
    parts, turn = _arth_raw(P, col, fly)
    if turn:
        # rule: crabs and spiders are drawn front-on (their iconic view): turn them toward the viewer
        _turn(parts, turn)
    parts, asp = fit(parts, key=("arthropod", hashable(dict(P)), fly))
    return asp if _aspect_only else parts


_arth_aspect = make_aspect("arthropod")


# =====================================================================================================
# MOLLUSC
# =====================================================================================================
MOL_DEFAULTS = dict(
    plan="snail",        # snail | slug | clam | scallop | oyster | mussel | octopus | squid | nautilus | conch | chiton
    shell_col=None,      # shell colour (snail, clam)
    color2=None,         # stripes on the shell / suckers
    pat=None,
    eye=1.0,
    arms=8,
    ribs=1,              # radial ribs on bivalves
    open_=.25,           # bivalve gape
    pearl=0,
)


def _spiral_shell(c, R, k=.28):
    """a coiled shell seen from the side: a sphere with a logarithmic spiral groove (colour handled by caller)."""
    def shell(p):
        return S.ellipsoid(p, c, V(R, R, R * .78))

    def groove(p):
        q = p - c
        r = np.sqrt(q[:, 0] ** 2 + q[:, 1] ** 2) + 1e-4
        th = np.arctan2(q[:, 1], q[:, 0])
        u = np.log(r / R) / k + th / (2 * np.pi) * 1.0
        f = np.abs(u - np.round(u))
        return np.maximum(shell(p) - .004, (f - .1) * R * .3)
    return shell, groove


def _mollusc_raw(P, col):
    pl = P.plan
    parts = []
    if pl in ("snail", "slug", "nautilus", "conch"):
        body_c = tuple(col or ((180, 160, 120) if pl == "snail" else (150, 110, 70)))
        shell_c = tuple(P.shell_col) if P.shell_col else ((175, 110, 60) if pl != "nautilus" else (245, 235, 215))
        stripe = tuple(P.color2) if P.color2 else (darker(shell_c, .55) if pl != "nautilus" else (190, 90, 50))
        if pl == "nautilus":
            body_c = tuple(col or (220, 180, 150))
            sc = np.array([-.05, .42, 0])
            R = .4
        else:
            sc = np.array([-.08, .38, 0])
            R = .3
        if pl in ("snail", "slug"):
            def foot(p):
                d = rcone(p, (-.45, .05, 0), (.28, .08, 0), .05, .1)
                d = S.smin(d, rcone(p, (.25, .08, 0), (.36, .25, 0), .1, .08), .06)
                return np.maximum(d, -p[:, 1])
            parts.append(Part(foot, body_c, spec=.85, rough=.12))
            stalks = lambda p: rcone(mirror_z(p), (.36, .28, .03), (.44, .5, .07), .022, .016)
            parts.append(Part(stalks, body_c, k=.03, spec=.85, rough=.12))
            parts += eyes((.445, .52, .075), .032 * P.eye, (.5, .4, .7), pupil=.7)
        else:
            def arms(p):
                d = None
                for i in range(6):
                    a = -.6 + i * .25
                    e = chain(mirror_z(p) if i % 2 else p, [(.3, .32, 0), (.42, .2 + .04 * i, .06), (.55, .06 + .03 * i, .1 + a * .05)], [.035, .025, .012])
                    d = e if d is None else np.minimum(d, e)
                return d
            parts.append(Part(arms, body_c, spec=.7, rough=.25))
            parts += eyes((.3, .45, .1), .04 * P.eye, (.5, .2, .8), pupil=.7)
        if pl != "slug":
            if pl == "conch":
                def shell(p):
                    return np.maximum(S.cone(rotz(p, sc, 1.2), sc - [0, .35, 0], .3, .75) * .8, -S.sphere(p, sc + [.32, -.05, 0], .1))
                parts.append(Part(shell, shell_c, spec=.8, rough=.15, pat=("bands", stripe, .7)))
                parts.append(Part(lambda p: np.maximum(shell(p) + .0, S.sphere(p, sc + [.3, -.05, -.05], .14)) - .006, (245, 175, 160),
                                  spec=.85, rough=.1))
            else:
                shell, groove = _spiral_shell(sc, R)
                parts.append(Part(shell, shell_c, spec=.8, rough=.15, pat=P.pat))
                parts.append(Part(groove, stripe, spec=.8, rough=.15))
    elif pl in ("clam", "scallop", "oyster", "mussel"):
        sc = tuple(P.shell_col) if P.shell_col else tuple(col or {"scallop": (240, 160, 110), "oyster": (170, 165, 150),
                                                                  "mussel": (40, 45, 70), "clam": (225, 210, 185)}[pl])
        rib_c = darker(sc, .8)
        oa = P.open_
        hinge = np.array([-.35, .1, 0])

        def valve(p, up):
            # rule: each valve is a flattened half-disc (fan) hinged at the back, ribbed radially
            q = rotz(p, hinge, (oa if up else -.05) * (1 if up else 1))
            c = hinge + np.array([.35, 0, 0])
            r = q - c
            fan = S.ellipsoid(q, c, V(.38, .12, .38 if pl != "mussel" else .2))
            fan = np.maximum(fan, -(r[:, 1]) if up else r[:, 1])
            if pl == "scallop":
                fan = np.maximum(fan, -(r[:, 0] + .3 - np.abs(r[:, 2]) * .9) * .7)
            if P.ribs and pl in ("scallop", "clam"):
                ang = np.arctan2(r[:, 2], r[:, 0] + .35)
                fan = fan - .012 * np.abs(np.sin(ang * (14 if pl == "scallop" else 26)))
            return fan * .85
        lift = .13
        parts.append(Part(lambda p: valve(p - [0, lift, 0], True), sc, spec=.6, rough=.3, tex="speckle"))
        parts.append(Part(lambda p: valve(p - [0, lift, 0], False), rib_c, spec=.6, rough=.3, tex="speckle"))
        # inner flesh / pearl
        parts.append(Part(lambda p: S.ellipsoid(p, V(.0, lift + .01, 0), V(.26, .04, .26)), (240, 200, 190), spec=.8, rough=.15))
        if P.pearl:
            parts.append(Part(lambda p: S.sphere(p, V(.05, lift + .07, 0), .06), (250, 248, 245), spec=1.0, rough=.05))
    elif pl == "octopus":
        c = tuple(col or (205, 85, 70))
        s2 = tuple(P.color2) if P.color2 else lighter(c, .45)
        Hc = np.array([0, .52, 0])
        n = int(P.arms)

        def mantle(p):
            return S.ellipsoid(rotz(p, Hc, .3), Hc, V(.24, .3, .24))

        def arms(p):
            d = None
            for i in range(n):
                a = (i + .5) / n * 2 * np.pi
                dv = np.array([np.cos(a), 0, np.sin(a)])
                sd = np.array([-np.sin(a), 0, np.cos(a)])
                pts = [Hc + [0, -.18, 0] + dv * .1, dv * .28 + [0, .12, 0], dv * .45 + [0, .04, 0], dv * .58 + sd * .06 + [0, .05, 0],
                       dv * .56 + sd * .14 + [0, .1, 0]]
                e = chain(p, pts, [.07, .055, .04, .025, .012])
                d = e if d is None else np.minimum(d, e)
            return d
        parts.append(Part(lambda p: S.smin(mantle(p), arms(p), .06), c, spec=.7, rough=.2, pat=P.pat))
        parts.append(Part(lambda p: np.maximum(arms(p) - .003, p[:, 1] - .05), s2, spec=.6, rough=.25))
        parts += eyes((.15, .46, .14), .065 * P.eye, (.6, .1, .8), pupil=.6)
    elif pl == "squid":
        c = tuple(col or (225, 150, 140))
        M0, M1 = np.array([-.55, .3, 0]), np.array([.05, .3, 0])

        def body(p):
            d = rcone(p, M0, M1, .03, .12)
            d = S.smin(d, S.ellipsoid(p, M1 + [.08, 0, 0], V(.1, .1, .1)), .04)
            q = mirror_z(p)
            fin = flat_fin(q, [(0, 0), (.1, .0), (-.02, .14), (-.12, .02)], .01, c=M0 + [.08, 0, .0], plane="xz", round_=.006)
            d = np.minimum(d, fin)
            for i, (ay, az) in enumerate(((.05, .03), (-.05, .03), (.02, .07), (-.03, .07))):
                e = chain(q, [M1 + [.15, ay * .5, az * .5], M1 + [.35, ay, az], M1 + [.5, ay * 1.6 - .02, az * 1.5]], [.03, .018, .008])
                d = np.minimum(d, e)
            d = np.minimum(d, chain(q, [M1 + [.15, 0, .02], M1 + [.5, -.05, .05], M1 + [.72, -.08, .06]], [.015, .01, .025]))
            return d
        parts.append(Part(body, c, spec=.75, rough=.2, pat=P.pat or ("spots", darker(c, .7), 2.5)))
        parts += eyes(tuple(M1 + np.array([.1, .03, .08])), .045 * P.eye, (.4, .2, .9), pupil=.7)
    else:   # chiton / generic
        c = tuple(col or (120, 100, 80))
        parts.append(Part(lambda p: np.maximum(S.ellipsoid(p, V(0, 0, 0), V(.4, .15, .22)), -p[:, 1]), c, spec=.6, rough=.3, pat=("bands", darker(c, .6), .9)))
    return parts


@family("mollusc", aspect=lambda Pm: _mol_aspect(Pm), **MOL_DEFAULTS)
def f_mollusc(P, col, inst=None, _aspect_only=False):
    parts = _mollusc_raw(P, col)
    if P.plan in ("clam", "scallop", "oyster", "mussel"):
        _turn(parts, -.9)
    parts, asp = fit(parts, key=("mollusc", hashable(dict(P))))
    return asp if _aspect_only else parts


_mol_aspect = make_aspect("mollusc")


# =====================================================================================================
# RADIAL (cnidarians, echinoderms, sponges)
# =====================================================================================================
RAD_DEFAULTS = dict(
    plan="jellyfish",    # jellyfish | starfish | urchin | anemone | coral | brain_coral | sea_cucumber | sand_dollar | sponge
    arms=5,
    color2=None,
    pat=None,
    spikes=.12,
    eye=0,               # cartoon eyes (starfish)
    glow=0.0,
)


def _radial_raw(P, col):
    pl = P.plan
    c = tuple(col or (240, 150, 200))
    c2 = tuple(P.color2) if P.color2 else lighter(c, .45)
    parts = []
    if pl == "jellyfish":
        def bell(p):
            q = p - V(0, .62, 0)
            d = S.ellipsoid(q, V(0, 0, 0), V(.36, .3, .36))
            d = np.maximum(d, -S.ellipsoid(q, V(0, -.12, 0), V(.32, .2, .32)))
            return np.maximum(d, -q[:, 1] - .04)

        def tent(p):
            d = None
            for i in range(8):
                a = i / 8 * 2 * np.pi
                r0 = .3
                x0, z0 = np.cos(a) * r0, np.sin(a) * r0
                pts = [(x0, .58, z0), (x0 * 1.05 + .04 * np.sin(a * 3), .38, z0 * 1.05), (x0 * .95 - .04, .2, z0), (x0 * 1.1 + .03, .03, z0 * 1.1)]
                e = chain(p, pts, [.012, .01, .008, .005])
                d = e if d is None else np.minimum(d, e)
            return d

        def oral(p):
            d = None
            for i in range(4):
                a = i / 4 * 2 * np.pi + .4
                dv = np.array([np.cos(a), 0, np.sin(a)])
                pts = [np.array([0, .55, 0]) + dv * .05, np.array([0, .4, 0]) + dv * .1, np.array([0, .25, 0]) + dv * .06, np.array([0, .12, 0]) + dv * .12]
                e = chain(p, pts, [.045, .04, .03, .015])
                d = e if d is None else np.minimum(d, e)
            return d - .008 * np.abs(np.sin(p[:, 1] * 60))
        parts = [Part(bell, c, spec=.9, rough=.08, emit=max(P.glow, .15)),
                 Part(lambda p: np.maximum(bell(p) - .004, np.abs(p[:, 1] - .56) - .025), c2, spec=.9, rough=.08, emit=.15),
                 Part(oral, c2, spec=.8, rough=.12, emit=.1),
                 Part(tent, c, spec=.8, rough=.12)]
        if P.eye:
            parts += eyes((.12, .75, -.3), .045, (.3, .1, -.95), both=False)
            parts += eyes((-.12, .75, -.3), .045, (-.3, .1, -.95), both=False)
    elif pl in ("starfish", "brittle_star", "sand_dollar"):
        n = int(P.arms)
        thin = pl == "brittle_star"

        def star(p):
            q = p - V(0, .0, 0)
            r = np.sqrt(q[:, 0] ** 2 + q[:, 2] ** 2) + 1e-6
            th = np.arctan2(q[:, 2], q[:, 0])
            if pl == "sand_dollar":
                return S.ellipsoid(p, V(0, .03, 0), V(.45, .05, .45))
            # rule: a star = a disc whose radius swells toward n arm directions (polar SDF, under-estimate)
            k = np.cos(n * th) * .5 + .5
            R = (.14 if not thin else .08) + (.36 if not thin else .42) * k ** (2.5 if not thin else 8)
            hgt = (.09 if not thin else .04) * np.clip(1 - r / (R + .02), .25, 1)
            d2 = r - R
            return np.maximum(d2, np.abs(q[:, 1] - hgt * .9) - hgt) * .55
        parts.append(Part(star, c, spec=.4, rough=.55, tex="speckle", pat=P.pat))
        parts.append(Part(lambda p: np.maximum(star(p) - .004, (np.abs(np.sin(p[:, 0] * 40) * np.sin(p[:, 2] * 40)) - .25) * .02), c2, spec=.4, rough=.5))
        if P.eye:
            parts += eyes((.05, .2, -.03), .04, (0, 1, -.2), both=False)
            parts += eyes((-.05, .2, -.03), .04, (0, 1, -.2), both=False)
    elif pl == "urchin":
        def urchin(p):
            q = p - V(0, .3, 0)
            r = S.length(q) + 1e-6
            u = q / r[:, None]
            s = np.abs(np.sin(u[:, 0] * 11) * np.sin(u[:, 1] * 11 + .7) * np.sin(u[:, 2] * 11 + .3)) ** 4
            return (np.maximum(r - .3, -q[:, 1] - .2) - P.spikes * 2.2 * s) * .35
        parts.append(Part(urchin, c, spec=.5, rough=.35))
    elif pl == "anemone":
        def col_fn(p):
            return S.cylinder(p, V(0, .22, 0), .17, .22, .05)

        def tents(p):
            d = None
            for i in range(14):
                a = i / 14 * 2 * np.pi
                dv = np.array([np.cos(a), 0, np.sin(a)])
                rr = .13 if i % 2 else .08
                pts = [np.array([0, .42, 0]) + dv * rr, np.array([0, .6, 0]) + dv * (rr + .08), np.array([0, .72, 0]) + dv * (rr + .2)]
                e = chain(p, pts, [.03, .025, .02])
                d = e if d is None else np.minimum(d, e)
            return d
        parts = [Part(col_fn, c2, spec=.6, rough=.3), Part(tents, c, k=.02, spec=.7, rough=.2)]
    elif pl in ("coral", "sponge"):
        def coral(p):
            br = [((0, 0, 0), (0, .35, 0), .07), ((0, .3, 0), (-.25, .6, .05), .05), ((0, .3, 0), (.22, .65, -.03), .05),
                  ((-.22, .55, .05), (-.35, .85, .08), .035), ((-.2, .55, .05), (-.08, .9, -.05), .035), ((.2, .6, -.03), (.3, .92, 0), .035),
                  ((.2, .6, -.03), (.08, .82, .08), .03), ((0, .2, 0), (.15, .4, .15), .04), ((0, .25, 0), (-.1, .45, -.18), .04)]
            if pl == "sponge":
                d = S.cylinder(p, V(0, .4, 0), .25, .4, .1)
                return np.maximum(d, -S.cylinder(p, V(0, .55, 0), .17, .4))
            d = None
            for a, b, r in br:
                e = rcone(p, a, b, r, r * .75)
                d = e if d is None else S.smin(d, e, .03)
            return d
        parts.append(Part(coral, c, spec=.35, rough=.6, tex="pores" if pl == "sponge" else "speckle"))
    elif pl == "brain_coral":
        def brain(p):
            return np.maximum(S.sphere(p, V(0, .1, 0), .5), -p[:, 1])

        def grooves(p):
            m = np.sin(p[:, 0] * 30 + 2 * np.sin(p[:, 2] * 18)) * np.sin(p[:, 2] * 24 + 2 * np.sin(p[:, 0] * 15))
            return np.maximum(brain(p) - .004, (np.abs(m) - .25) * .02)
        parts = [Part(brain, c, spec=.3, rough=.6), Part(grooves, darker(c, .6), spec=.3, rough=.6)]
    else:   # sea cucumber
        def cuc(p):
            return rcone(p, (-.4, .12, 0), (.4, .13, 0), .12, .1) * .9

        def bumps(p):
            q = p * 14
            f = np.floor(q)
            return np.maximum(cuc(p) - .015, (S.length(q - f - .5) - .3) / 14)
        parts = [Part(cuc, c, spec=.5, rough=.4), Part(bumps, c2, k=.01, spec=.5, rough=.4)]
    return parts


@family("radial", aspect=lambda Pm: _rad_aspect(Pm), **RAD_DEFAULTS)
def f_radial(P, col, inst=None, _aspect_only=False):
    parts = _radial_raw(P, col)
    if P.plan in ("starfish", "brittle_star", "sand_dollar"):
        # rule: a star lies flat; tilt it toward the viewer so its arms read (like a starfish on a rock)
        _tilt_x(parts, .9)
    parts, asp = fit(parts, key=("radial", hashable(dict(P))))
    return asp if _aspect_only else parts


_rad_aspect = make_aspect("radial")


# =====================================================================================================
# WORM (incl. larvae)
# =====================================================================================================
WORM_DEFAULTS = dict(
    kind="earthworm",    # earthworm | leech | caterpillar | grub | flatworm
    thick=.06,
    rings=1,
    color2=None,
    pat=None,
    eye=1.0,
    legs=0,
    hairs=0,
)


def _worm_raw(P, col):
    c = tuple(col or (215, 130, 130))
    k = P.kind
    t = P.thick
    if k == "grub":
        xs = np.linspace(.3, -.3, 7)
        pts = [(x, .12 + .18 * np.cos(x * 4.5), .0) for x in xs]
        pts = [(.25 * np.cos(a), .2 + .2 * np.sin(a), 0) for a in np.linspace(-.6, 3.6, 8)]
        rs = [t * 1.4] * 8
    elif k == "caterpillar":
        xs = np.linspace(.5, -.5, 9)
        pts = [(x, t + (.16 if x > .3 else 0) * (x - .3) / .2 + .08 * max(0, np.sin((x + .2) * 6)) * (x < .2), 0) for x in xs]
        rs = [t * 1.1] * 9
    else:
        xs = np.linspace(.55, -.55, 9)
        pts = [(x, t + (.05 if x > .4 else 0), .16 * np.sin(x * 5.5)) for x in xs]
        rs = [t * .95] + [t] * 6 + [t * .8, t * .5]
    pts = [np.array(q, float) for q in pts]

    def body(p):
        d = chain(p, pts, rs)
        if k == "flatworm":
            d = d * .6
        return d
    parts = [Part(body, c, spec=.8, rough=.15, pat=P.pat)]
    if P.rings:
        f = 70 if k != "caterpillar" else 22
        parts.append(Part(lambda p: np.maximum(body(p) - .003, (np.abs(np.sin(p[:, 0] * f + p[:, 2] * .0)) - .2) / f), darker(c, .8), spec=.7, rough=.2))
    if P.color2 and k == "caterpillar":
        parts.append(Part(lambda p: np.maximum(body(p) - .004, (np.abs(np.sin(p[:, 0] * 11)) - .35) * .05), tuple(P.color2), spec=.6, rough=.3))
    if P.legs:
        def legs(p):
            q = mirror_z(p)
            d = None
            for i in range(1, len(pts) - 1):
                a = pts[i] + np.array([0, -rs[i] * .4, rs[i] * .5])
                e = S.capsule(q, a, a + np.array([0, -a[1] + .012, .02]), .016)
                d = e if d is None else np.minimum(d, e)
            return d
        parts.append(Part(legs, darker(c, .7), spec=.5, rough=.35))
    H = pts[0]
    if k in ("caterpillar", "grub") or P.eye > 1:
        parts += eyes(tuple(H + np.array([rs[0] * .5, rs[0] * .35, rs[0] * .55])), rs[0] * .32 * P.eye, (.6, .3, .75), pupil=.7)
        if k == "caterpillar":
            parts.append(Part(lambda p: chain(mirror_z(p), [H + [0, rs[0] * .8, rs[0] * .3], H + [.03, rs[0] * 1.8, rs[0] * .6]], [.01, .008]),
                              darker(c, .5), spec=.4, rough=.4))
    return parts


@family("worm", aspect=lambda Pm: _worm_aspect(Pm), **WORM_DEFAULTS)
def f_worm(P, col, inst=None, _aspect_only=False):
    parts, asp = fit(_worm_raw(P, col), key=("worm", hashable(dict(P))))
    return asp if _aspect_only else parts


_worm_aspect = make_aspect("worm")


# ---------------- taxonomy ----------------
A_ = dict(animal=True, flying=False)
taxon("invertebrate.n.01", family="arthropod", **A_, height=.1, setting="field", color=(70, 60, 50))
taxon("arthropod.n.01", "insect.n.01", family="arthropod", plan="insect", height=.1, color=(70, 60, 50))
# beetles
taxon("beetle.n.01", wings="elytra", abd_shape="round", abdomen=(.24, .16), head=.08, thorax=.09, leg=.24,
      color=(40, 60, 45), height=.1, antennae="thin", ant_len=.15)
taxon("ladybug.n.01", wing_col=(220, 35, 30), wing_pat=("spots", (20, 20, 20), 1.3), color=(25, 25, 25), height=.09)
taxon("lamellicorn_beetle.n.01", "scarabaeid_beetle.n.01", "scarab.n.01", "dung_beetle.n.01", color=(40, 50, 40), wing_col=(40, 70, 50), antennae="club")
taxon("rhinoceros_beetle.n.01", horn=.18, color=(60, 35, 25), wing_col=(70, 40, 25), height=.12)
taxon("stag_beetle.n.01", mandibles=.2, color=(70, 40, 25), wing_col=(90, 50, 30), height=.12)
taxon("firefly.n.02", "glowworm.n.01", wings="elytra", glow=.9, color=(60, 50, 40), wing_col=(90, 70, 45), abd_shape="oval")
taxon("weevil.n.01", horn=.08, color=(110, 80, 55))
taxon("ground_beetle.n.01", "tiger_beetle.n.01", color=(30, 40, 60), wing_col=(30, 60, 110))
# lepidoptera
taxon("lepidopterous_insect.n.01", "butterfly.n.01", wings="butterfly", abd_shape="long", abdomen=(.12, .035), thorax=.05, head=.045,
      leg=.16, leg_r=.008, antennae="club", ant_len=.18, color=(245, 150, 40), color2=(30, 25, 25), height=.12, setting="garden",
      flying=True, proboscis=0.0, wing_size=1.25)
taxon("monarch.n.02", color=(240, 130, 30), color2=(25, 22, 20), wing_pat=("spots", (250, 250, 245), 4.0))
taxon("nymphalid.n.01", color=(250, 215, 60), color2=(30, 25, 25), wing_pat=("stripes", (35, 30, 30), 1.4))
taxon("lycaenid.n.01", "blue.n.07", color=(110, 160, 240))
taxon("cabbage_butterfly.n.01", "pierid.n.01", color=(245, 245, 235), color2=(80, 80, 80))
taxon("moth.n.01", wings="moth", antennae="feather", color=(170, 150, 120), color2=(120, 100, 80), wing_pat=("spots", (110, 90, 70), 2.0),
      setting="field", fuzzy=1, abd_shape="oval", abdomen=(.12, .05))
taxon("caterpillar.n.01", "larva.n.01", "silkworm.n.01", "inchworm.n.01", family="worm", kind="caterpillar", thick=.06, legs=1,
      color=(120, 190, 60), color2=(250, 220, 60), height=.1, setting="garden")
# hymenoptera
taxon("hymenopterous_insect.n.01", "bee.n.01", "wasp.n.02", abd_shape="pointed", abdomen=(.16, .1), head=.08, thorax=.09, wings="clear",
      antennae="elbow", ant_len=.12, stinger=1, color=(240, 190, 40), pat=("stripes", (30, 25, 20), 1.6), fuzzy=1, height=.15,
      flying=True, setting="garden")
taxon("wasp.n.02", "hornet.n.01", "yellow_jacket.n.02", fuzzy=0, color=(245, 210, 40), abdomen=(.17, .08), pat=("stripes", (20, 20, 20), 1.8))
taxon("bumblebee.n.01", abdomen=(.17, .14), fuzzy=1, height=.15)
taxon("ant.n.01", "worker.n.03", "social_insect.n.01", wings="none", stinger=0, fuzzy=0, abd_shape="oval", abdomen=(.12, .09), head=.085,
      thorax=.06, color=(30, 25, 25), pat=None, antennae="elbow", ant_len=.18, mandibles=.06, height=.08, flying=False, setting="field",
      leg=.28)
taxon("termite.n.01", color=(235, 215, 180), wings="none", abd_shape="oval", mandibles=.06, antennae="thin", height=.08, flying=False)
taxon("worker_bee.n.01", "honeybee.n.01", "drone.n.01", "queen_bee.n.01", wings="clear", stinger=1, abd_shape="pointed", color=(240, 180, 40),
      pat=("stripes", (30, 25, 20), 1.6), fuzzy=1, antennae="elbow", mandibles=0.0, flying=True, setting="garden")
# flies, mosquitoes
taxon("dipterous_insect.n.01", "fly.n.01", wings="clear", abd_shape="oval", abdomen=(.13, .09), head=.09, thorax=.1, eye=2.0,
      eye_col=(170, 30, 30), color=(50, 55, 60), antennae="none", height=.12, flying=True, setting="field", leg=.22)
taxon("mosquito.n.01", "gnat.n.02", "crane_fly.n.01", abd_shape="long", abdomen=(.14, .03), thorax=.06, head=.05, leg=.45, leg_r=.007,
      proboscis=.12, eye=1.2, eye_col=(22, 18, 18), antennae="feather", color=(110, 100, 90))
# dragonflies
taxon("odonate.n.01", "dragonfly.n.01", "damselfly.n.01", wings="long", abd_shape="long", abdomen=(.22, .03), thorax=.07, head=.07,
      eye=1.8, eye_col=(40, 110, 170), color=(40, 150, 190), antennae="none", leg=.15, height=.2, flying=True, setting="water")
taxon("damselfly.n.01", color=(60, 90, 220))
# orthoptera etc
taxon("orthopterous_insect.n.01", "grasshopper.n.01", "cricket.n.01", "locust.n.01", "katydid.n.01", jump=1, wings="tegmina",
      abd_shape="oval", abdomen=(.22, .08), head=.09, thorax=.09, color=(110, 170, 60), antennae="long", ant_len=.35, height=.12,
      setting="field", leg=.3)
taxon("cricket.n.01", color=(60, 45, 35))
taxon("dictyopterous_insect.n.01", "mantis.n.01", raptorial=1, wings="tegmina", abd_shape="long", abdomen=(.2, .04), thorax=.05, head=.06,
      color=(120, 190, 70), height=.15, leg=.3, leg_r=.01)
taxon("cockroach.n.01", wings="tegmina", abd_shape="oval", abdomen=(.24, .1), thorax=.09, head=.06, color=(110, 60, 35), antennae="long",
      ant_len=.4, height=.08, leg=.26)
taxon("phasmid.n.01", "walking_stick.n.02", abd_shape="long", abdomen=(.35, .025), thorax=.04, head=.045, leg=.45, leg_r=.007,
      color=(120, 100, 60), antennae="thin", height=.15)
taxon("hemipterous_insect.n.01", "bug.n.01", "heteropterous_insect.n.01", "homopterous_insect.n.01", wings="elytra", abd_shape="round",
      color=(70, 110, 60), height=.08)
taxon("cicada.n.01", wings="clear", wing_size=1.1, color=(60, 80, 50), abd_shape="oval", eye=1.6, eye_col=(160, 40, 30), height=.1)
taxon("aphid.n.01", color=(120, 190, 80), height=.06)
taxon("louse.n.01", "flea.n.01", "bird_louse.n.01", wings="none", abd_shape="round", color=(130, 95, 60), height=.06, jump=1)
taxon("earwig.n.01", abd_shape="long", mandibles=.08, color=(120, 70, 40))
taxon("ephemerid.n.01", "mayfly.n.01", wings="clear", abd_shape="long", color=(200, 190, 140))
# arachnids
taxon("arachnid.n.01", "spider.n.01", plan="spider", head=.1, abdomen=(.16, .15), leg=.4, leg_r=.012, color=(45, 40, 38), height=.25)
taxon("tarantula.n.01", "wolf_spider.n.01", fuzzy=1, color=(80, 55, 40), color2=(200, 120, 50), leg_r=.022, height=.3)
taxon("black_widow.n.01", color=(20, 20, 22), color2=(220, 30, 30), abdomen=(.17, .17))
taxon("garden_spider.n.01", "orb-weaving_spider.n.01", color=(210, 170, 60), pat=("stripes", (40, 35, 30), 1.6))
taxon("harvestman.n.01", leg=.6, leg_r=.007, abdomen=(.1, .09), color=(130, 100, 70))
taxon("acarine.n.01", "tick.n.02", "mite.n.02", plan="spider", leg=.18, abdomen=(.2, .17), head=.06, color=(110, 60, 40), height=.08)
taxon("scorpion.n.03", "whip-scorpion.n.01", "false_scorpion.n.01", plan="scorpion", leg=.2, leg_r=.012, color=(170, 130, 60), height=.15,
      setting="desert")
# crustaceans
taxon("crustacean.n.01", "decapod_crustacean.n.01", plan="lobster", leg=.2, leg_r=.01, color=(200, 70, 45), setting="beach", height=.2)
taxon("crab.n.01", "brachyuran.n.01", plan="crab", leg=.3, leg_r=.014, color=(215, 80, 45), height=.18)
taxon("hermit_crab.n.01", color=(220, 110, 60))
taxon("fiddler_crab.n.01", claws=1.4, color=(80, 100, 160))
taxon("lobster.n.02", "true_lobster.n.01", "spiny_lobster.n.02", "crayfish.n.03", plan="lobster", claws=1.0, color=(190, 50, 35), height=.25)
taxon("spiny_lobster.n.02", claws=.0, color=(200, 110, 60))
taxon("crayfish.n.03", color=(150, 60, 40), height=.15)
taxon("shrimp.n.03", "prawn.n.02", "malacostracan_crustacean.n.01", plan="shrimp", claws=0.0, color=(240, 130, 100), height=.12,
      setting="underwater")
taxon("isopod.n.01", "woodlouse.n.01", "pill_bug.n.01", plan="millipede", segments=7, color=(110, 110, 115), height=.06, setting="field")
taxon("barnacle.n.01", "copepod.n.01", "branchiopod_crustacean.n.01", plan="shrimp", color=(200, 190, 170))
taxon("horseshoe_crab.n.01", "asian_horseshoe_crab.n.01", "trilobite.n.01", plan="crab", claws=0.0, color=(120, 100, 70))
taxon("myriapod.n.01", "centipede.n.01", "garden_centipede.n.01", plan="centipede", color=(160, 75, 40), height=.1, segments=13)
taxon("millipede.n.01", plan="millipede", color=(60, 45, 40), segments=15, height=.1)
# molluscs
taxon("mollusk.n.01", family="mollusc", **A_, plan="snail", height=.12, setting="garden", color=(180, 160, 120))
taxon("gastropod.n.01", "snail.n.01", plan="snail")
taxon("slug.n.07", "sea_slug.n.01", plan="slug", color=(160, 120, 70))
taxon("sea_slug.n.01", "nudibranch.n.01", color=(150, 80, 200), setting="underwater")
taxon("conch.n.01", "whelk.n.02", "periwinkle.n.04", "cowrie.n.01", "abalone.n.01", "limpet.n.02", plan="conch", shell_col=(240, 200, 160),
      color2=(200, 120, 80), setting="beach", height=.2)
taxon("bivalve.n.01", "clam.n.01", plan="clam", setting="beach", height=.1)
taxon("scallop.n.04", plan="scallop")
taxon("oyster.n.01", "pearl_oyster.n.01", plan="oyster", pearl=1, ribs=0)
taxon("mussel.n.02", plan="mussel", ribs=0)
taxon("cockle.n.02", plan="clam", shell_col=(230, 200, 170))
taxon("cephalopod.n.01", "octopus.n.02", plan="octopus", setting="underwater", height=.6, color=(205, 85, 70))
taxon("decapod.n.02", "squid.n.02", "cuttlefish.n.01", plan="squid", height=.5, color=(225, 150, 140))
taxon("cuttlefish.n.01", color=(200, 160, 120))
taxon("chambered_nautilus.n.01", "paper_nautilus.n.01", "ammonite.n.01", plan="nautilus", height=.25)
taxon("chiton.n.02", "scaphopod.n.01", plan="chiton")
# food senses that mean the animal in a prompt ("a squid", "an octopus", "a lobster")
taxon("squid.n.01", family="mollusc", **A_, plan="squid", height=.5, color=(225, 150, 140), setting="underwater", root=False)
taxon("octopus.n.01", family="mollusc", **A_, plan="octopus", height=.6, color=(205, 85, 70), setting="underwater", root=False)
taxon("lobster.n.01", family="arthropod", **A_, plan="lobster", claws=1.0, color=(190, 50, 35), height=.25, setting="beach", root=False,
      leg=.2, leg_r=.01)
taxon("crab.n.05", family="arthropod", **A_, plan="crab", leg=.3, leg_r=.014, color=(215, 80, 45), height=.1, setting="beach", root=False)
taxon("snail.n.02", family="mollusc", **A_, plan="snail", height=.12, setting="garden", color=(180, 160, 120), root=False)
# cnidarians, echinoderms, sponges
taxon("coelenterate.n.01", "cnidarian.n.01", family="radial", **A_, plan="jellyfish", setting="underwater", height=.4, color=(240, 150, 200))
taxon("jellyfish.n.02", "scyphozoan.n.01", "medusa.n.02", "hydrozoan.n.01", "ctenophore.n.01", plan="jellyfish")
taxon("portuguese_man-of-war.n.01", color=(150, 130, 230))
taxon("anthozoan.n.01", "sea_anemone.n.01", "polyp.n.02", plan="anemone", color=(240, 110, 90), color2=(250, 200, 170), height=.15)
taxon("coral.n.04", "stony_coral.n.01", "gorgonian.n.01", "madrepore.n.01", plan="coral", color=(240, 120, 110), height=.4)
taxon("brain_coral.n.01", plan="brain_coral", color=(215, 180, 120))
taxon("echinoderm.n.01", family="radial", **A_, plan="starfish", setting="beach", height=.2, color=(240, 120, 60), color2=(250, 200, 150))
taxon("starfish.n.01", "basket_star.n.01", plan="starfish", eye=0)
taxon("brittle_star.n.01", plan="brittle_star", color=(180, 120, 160))
taxon("sea_urchin.n.01", plan="urchin", color=(70, 40, 80), setting="underwater", height=.1)
taxon("sand_dollar.n.01", plan="sand_dollar", color=(220, 205, 180))
taxon("sea_cucumber.n.01", "holothurian.n.01", plan="sea_cucumber", color=(120, 70, 50), setting="underwater")
taxon("crinoid.n.01", "sea_lily.n.01", plan="anemone", color=(200, 80, 120))
taxon("sponge.n.04", family="radial", **A_, plan="sponge", color=(230, 200, 70), setting="underwater", height=.3)
# worms
taxon("worm.n.01", "annelid.n.01", "earthworm.n.01", "oligochaete.n.01", family="worm", **A_, kind="earthworm", setting="field",
      height=.08, color=(215, 130, 130))
taxon("leech.n.01", "hirudinean.n.01", kind="leech", color=(50, 45, 40), rings=1, thick=.07)
taxon("flatworm.n.01", "planarian.n.01", "tapeworm.n.01", "fluke.n.05", kind="flatworm", color=(230, 220, 200))
taxon("nematode.n.01", "helminth.n.01", "ribbon_worm.n.01", color=(235, 225, 210), thick=.04, rings=0)
taxon("polychaete.n.01", "lugworm.n.01", "sea_mouse.n.01", color=(200, 120, 90), legs=1, setting="beach")
taxon("woodworm.n.01", "mealworm.n.01", "grub.n.02", "maggot.n.01", "wireworm.n.01", family="worm", kind="grub", color=(240, 225, 190),
      thick=.07)
taxon("parasite.n.01", family="worm", **A_, kind="earthworm", color=(225, 205, 185), height=.08, rings=1)
like("pillbug", "pill_bug.n.01")
like("sea star", "starfish.n.01")
like("stick bug", "walking_stick.n.02")
# words whose most frequent WordNet sense is not the animal (the resolver picks that sense's path; the word entry
# then re-teaches the animal): "a coral" is the animal, "a sea star" the echinoderm
like("coral", "coral.n.04")
like("scallop", "scallop.n.04")
like("mussel", "mussel.n.02")
like("prawn", "prawn.n.02")
like("octopus", "octopus.n.02")
like("squid", "squid.n.02")
like("spider", "spider.n.01")
like("clam", "clam.n.01")
like("oyster", "oyster.n.01")
like("nautilus", "chambered_nautilus.n.01")
like("worm", "worm.n.01")
for w_, s_ in (("shrimp", "shrimp.n.03"), ("scorpion", "scorpion.n.03"), ("monarch", "monarch.n.02"), ("fly", "fly.n.01"),
               ("slug", "slug.n.07"), ("anemone", "sea_anemone.n.01"), ("sea cucumber", "sea_cucumber.n.01"),
               ("crab", "crab.n.01"), ("lobster", "lobster.n.02"), ("cricket", "cricket.n.01"), ("tick", "tick.n.02"),
               ("drone", "drone.n.01"), ("bee", "bee.n.01"), ("ant", "ant.n.01"), ("mite", "mite.n.02")):
    like(w_, s_)
