"""Non-mammal animals, part 1: shared helpers + the `bird` family.

Other parts: animals_other_aquatic.py (fish / cetacean / pinniped), animals_other_reptiles.py (snake, lizard,
turtle, frog, dinosaur), animals_other_inverts.py (arthropod, mollusc, radial, worm).

rule: every family here builds its model in a convenient raw frame, then `fit` measures the raw model on a coarse
grid and scales it uniformly so it stands on y=0 with height 1, centred on x=z=0 (uniform scaling keeps the SDF
exact). The same measurement gives the family's aspect, so layout and model always agree.
"""
import numpy as np
from . import family, taxon, P as _PB
from ..models import Part, V, darker
from .. import sdf as S
from ..models_animals import rcone, chain, mirror_z, eyes
from ..pose import pose_of, eyelids, Model

EYE = (22, 18, 18)


# ---------------- shared helpers ----------------
def lighter(c, k):
    return tuple(min(255, v + (255 - v) * k) for v in c)


def mix(a, b, t):
    return tuple(x * (1 - t) + y * t for x, y in zip(a, b))


def rotz(p, c, ang):
    """points expressed in a frame rotated by +ang (radians, counter-clockwise in xy) about the z axis through c:
    evaluate a shape built upright at c and you get it tilted by ang (exact)."""
    q = p - np.asarray(c, float)
    cs, sn = np.cos(ang), np.sin(ang)
    out = q.copy()
    out[:, 0] = cs * q[:, 0] + sn * q[:, 1]
    out[:, 1] = -sn * q[:, 0] + cs * q[:, 1]
    return out + np.asarray(c, float)


def rotx(p, c, ang):
    """same as rotz about the x axis (rolls y toward z)"""
    q = p - np.asarray(c, float)
    cs, sn = np.cos(ang), np.sin(ang)
    out = q.copy()
    out[:, 1] = cs * q[:, 1] + sn * q[:, 2]
    out[:, 2] = -sn * q[:, 1] + cs * q[:, 2]
    return out + np.asarray(c, float)


def flat_fin(p, verts, half, c=(0, 0, 0), plane="xy", round_=.006):
    """a thin flat fin / wing: 2D polygon `verts` in the plane (xy: side fin, xz: horizontal fluke / wing),
    thickness 2*half, edges rounded."""
    q = p - np.asarray(c, float)
    if plane == "xz":
        q = q[:, [0, 2, 1]]
    return S.extrude2d(q, verts, max(half - round_, 1e-4)) - round_


def sq(p, c, sx=1.0, sy=1.0, sz=1.0):
    """anisotropic squash about c; returns (q, k): evaluate a shape on q and multiply its distance by k to stay an
    under-estimate."""
    s = np.array([sx, sy, sz], float)
    q = (p - np.asarray(c, float)) / s + np.asarray(c, float)
    return q, float(s.min())


def union(fs):
    def fn(p):
        return np.minimum.reduce([f(p) for f in fs])
    return fn


def hashable(v):
    if isinstance(v, dict):
        return tuple(sorted((k, hashable(x)) for k, x in v.items()))
    if isinstance(v, (list, tuple)):
        return tuple(hashable(x) for x in v)
    return v


_BOX = {}


def _measure(parts):
    """bounding box of the union of parts (raw frame) from a coarse grid then a fine one."""
    def dist(q):
        d = None
        for pt in parts:
            e = pt.fn(q)
            d = e if d is None else np.minimum(d, e)
        return d
    lo, hi = np.array([-4., -4., -4.]), np.array([4., 4., 4.])
    for n in (28, 44):
        ax = [np.linspace(lo[i], hi[i], n) for i in range(3)]
        g = np.stack(np.meshgrid(*ax, indexing="ij"), -1).reshape(-1, 3)
        step = (hi - lo) / (n - 1)
        inside = dist(g) < step.max() * .5
        if not inside.any():
            return np.array([-.5, 0, -.3]), np.array([.5, 1, .3])
        pts = g[inside]
        lo, hi = pts.min(0) - step, pts.max(0) + step
    return lo + step * .5, hi - step * .5


def _bend(parts, xc, zc, Rb, zh=.3):
    """curl a long straight model into a C in the ground plane (ends curving away from the viewer, +z), arc radius Rb
    about the vertical axis through (xc, Rb + zc). Distances along the arc are kept, so it stays a (scaled) SDF.
    zh: the model's half-depth (bounds the distance near the bending axis, where the arc scale goes to 0)."""
    for pt in parts:
        def fn(p, f=pt.fn):
            X = p[:, 0] - xc
            Zr = Rb - (p[:, 2] - zc)
            r = np.sqrt(X * X + Zr * Zr) + 1e-9
            th = np.arctan2(X, Zr)
            q = p.copy()
            q[:, 0] = xc + Rb * th
            q[:, 2] = zc + Rb - r
            d = f(q) * np.minimum(1.0, r / Rb) * .85
            # rule: near the axis the arc mapping squeezes distances to 0 (a false surface); there the true distance
            # is at least the gap to the inner side of the model
            return np.maximum(d, (Rb - zh) - r)
        pt.fn = fn
    return parts


def fit(parts, key=None, floor=None, max_aspect=3.0):
    """scale raw parts to the contract frame (base y=0, height 1, centred in x and z). Returns (parts, aspect).
    floor: raw y of the ground contact if known (feet), else the lowest point.
    rule: a model longer than max_aspect x its height (crocodile, eel, centipede, slithering snake) is curled into
    a C on the ground instead: a very wide box would make the subject tiny (and the renderer clips its bounds)."""
    if key is not None and key in _BOX:
        lo, hi, bend = _BOX[key]
        if bend is not None:
            _bend(parts, *bend)
    else:
        lo, hi = _measure(parts)
        bend = None
        L, h = hi[0] - lo[0], max(hi[1] - (lo[1] if floor is None else floor), 1e-3)
        if max_aspect and L / h > max_aspect * 1.05:
            want = max_aspect * h
            # arc angle t so that the chord 2 R sin(t/2) with R = L / t equals the wanted width
            t = 1e-3
            for t_ in np.linspace(.05, 4.4, 300):
                if 2 * (L / t_) * np.sin(t_ / 2) <= want:
                    t = t_
                    break
                t = t_
            zh = (hi[2] - lo[2]) / 2 + .02
            t = min(t, L / (1.6 * zh))      # rule: never curl so tight that the bending axis enters the model
            bend = ((lo[0] + hi[0]) / 2, (lo[2] + hi[2]) / 2, L / t, zh)
            _bend(parts, *bend)
            lo, hi = _measure(parts)
        if key is not None:
            _BOX[key] = (lo, hi, bend)
    y0 = lo[1] if floor is None else floor
    h = max(hi[1] - y0, 1e-3)
    sh = np.array([(lo[0] + hi[0]) / 2, y0, (lo[2] + hi[2]) / 2])
    for pt in parts:
        pt.fn = (lambda f: (lambda p: f(p * h + sh) / h))(pt.fn)
    fit.last = (h, sh)   # raw -> model frame: (raw - sh) / h (families map their anchors with it)
    return parts, (hi[0] - lo[0]) / h


def make_aspect(name):
    """aspect function for a family whose builder returns fitted parts: builds once per parameter set (cached)."""
    cache = {}

    def asp(Pm):
        key = hashable(dict(Pm))
        if key not in cache:
            from . import FAMILIES
            fn = FAMILIES[name][0]
            cache[key] = fn(_PB(Pm), None, None, _aspect_only=True)
        return max(.35, min(4.0, cache[key]))
    return asp


def is_flying(P, inst):
    pose = getattr(inst, "pose", None)
    return pose == "flying"


def like(word, synset, **kw):
    """teach a word as a kind of `synset`: every taxon on the synset's hypernym path is merged (as the resolver
    would), then the overrides. A WordNet word also pins that sense (its top sense may be a person / food / artifact:
    "whale" is first a big person); a word WordNet lacks ("koi", "snowy owl") just gets the merged entry."""
    from . import TAXA
    try:
        from nltk.corpus import wordnet as wn
        ps = wn.synset(synset).hypernym_paths()
        path = [x.name() for x in max(ps, key=lambda p: sum(x.name() in TAXA for x in p))]
        pin = bool(wn.synsets(word.replace(" ", "_"), "n"))
    except Exception:
        path, pin = [synset], False
    merged = {}
    for n in path:
        if n in TAXA:
            merged.update({k: v for k, v in TAXA[n].items() if k != "root"})
    merged.update(kw)
    if pin:
        merged["synset"] = synset
    taxon(word, **merged)


def glossy_eyes(c, r, n=(.45, .15, .88), both=True, pupil=.66, white=True):
    return eyes(c, r, n, both=both, pupil=pupil, white=white)


# =====================================================================================================
# BIRD
# =====================================================================================================
BIRD_DEFAULTS = dict(
    body=(.36, .24, .22),   # body ellipsoid half-sizes (x along the bird, y, z)
    tilt=.15,               # body pitch (rad): 0 horizontal (duck), .5 perching songbird, 1.1 upright (penguin, owl)
    neck=.12,               # neck length (head distance above the shoulders)
    neck_s=0.0,             # 0 straight neck, 1 S-curved (heron, swan)
    head=.17,               # head radius
    leg=.2,                 # visible leg length
    leg_r=.018,             # leg thickness
    feet="perch",           # perch | webbed | none
    beak=.16,               # beak length
    beak_w=.055,            # beak base radius
    beak_shape="cone",      # cone | hook | flat (duck bill) | long | pouch | big (toucan) | short
    droop=0.0,              # beak curves down by this angle (rad) toward the tip (ibis, curlew, hummingbird 0)
    tail=.22,               # tail length
    tail_up=-.1,            # tail angle vs horizontal (rad, + = cocked up like a wren)
    tail_w=.12,             # tail half-width
    tail_kind="wedge",      # wedge | fan (spread, vertical, turkey) | streamers (long thin) | fork (swallow) | none
    wing=1.0,               # folded wing size factor
    span=1.0,               # spread-wing length factor when flying
    crest=0.0,              # crest size (0 none)
    crest_col=None,         # crest colour (default: head / body colour; comb is red)
    crest_kind="tuft",      # tuft (feathers) | comb (red comb + wattle) | casque (knob, cassowary) | ears (owl tufts)
    face="side",            # side | front (owl: flat face disc, eyes face the viewer)
    eye=1.0,                # eye size factor
    belly=1.0,              # belly patch extent (smaller = a narrower front bib, penguin)
    color2=None,            # belly / breast colour
    head_col=None,          # head colour (bald eagle white, mallard green)
    wing_col=None,          # wing colour (default: darker main)
    tail_col=None,
    beak_col=(245, 170, 40),
    leg_col=(235, 150, 50),
    mask_col=None,          # eye-stripe / face mask colour
    pat=None,               # pattern on the body (kind, colour2, scale)
    fluffy=0.0,             # 0 sleek, 1 round fluffy chick
    can_fly=1,              # 0 for flightless birds (never draws spread wings)
)


def _bird_raw(P, col, flying, pose=None, anchors=None):
    col = tuple(col or (120, 110, 100))
    belly = tuple(P.color2) if P.color2 else lighter(col, .45)
    headc = tuple(P.head_col) if P.head_col else col
    wingc = tuple(P.wing_col) if P.wing_col else darker(col, .78)
    tailc = tuple(P.tail_col) if P.tail_col else wingc
    beakc = tuple(P.beak_col)
    legc = tuple(P.leg_col)
    rx, ry, rz = P.body
    fly = flying and P.can_fly
    tilt = 0.08 if fly else P.tilt
    if pose == "graze" and not fly:
        tilt = min(tilt, .1) - .3          # rule: a bird pecking / drinking tips its body forward
    if pose == "swim":
        tilt = min(tilt, .12)
    leg = 0.0 if (fly or pose == "swim") else P.leg
    feet = "none" if (fly or pose == "swim") else P.feet
    # body centre: the legs leave the belly at ~ -0.75 ry (in the tilted frame)
    by = leg + ry * .82 * (1 + .25 * np.sin(abs(tilt)))
    B = np.array([0.0, by, 0.0])
    cs, sn = np.cos(tilt), np.sin(tilt)
    loc = lambda x, y: B + np.array([cs * x - sn * y, sn * x + cs * y, 0.0])   # body frame -> raw
    hr = P.head
    # neck / head
    N0 = loc(rx * .62, ry * .55)
    L = P.neck
    if tilt > .7:
        # rule: upright birds (owl, penguin, parrot) carry the head on top of the body axis
        N0 = loc(rx * .7, ry * .15)
        H = loc(rx + hr * (.35 if P.face == "front" else .5) + L, ry * .1 if P.face == "front" else ry * .25)
    elif P.face == "front":
        H = loc(rx * .25, ry * .95) + np.array([0, hr * .55 + L * .5, 0])
    else:
        H = N0 + np.array([hr * .45 + L * .25, L + hr * .35, 0])
    if pose == "sleep" and not fly:
        # rule: a sleeping bird pulls its head down into its shoulders (no neck shows)
        if tilt > .7:
            H = H - np.array([0, L * .6 + hr * .1, 0])   # upright birds (owl, penguin) just sink the head a little
        else:
            H = N0 + (H - N0) * .25 + np.array([hr * .1, -hr * .1, 0])
            L = 0.0
    elif pose == "graze" and not fly:
        # rule: pecking / drinking: the head goes down in front of the body until the beak touches the ground
        H = np.array([B[0] + rx * 1.0 + hr * .4 + L * .3, hr * .85 + P.beak * .55, 0.0])
    if P.neck_s > 0 and L > .15:
        # rule: an S-neck goes back over the body first, then forward to the head
        M1 = N0 + np.array([-L * .18 * P.neck_s, L * .45, 0])
        M2 = N0 + np.array([L * .12 * P.neck_s, L * .8, 0])
        neck_pts = [N0, M1, M2, H]
    else:
        neck_pts = [N0, (N0 + H) / 2, H]
    nr0, nr1 = max(hr * .62, min(rz, ry) * .55), hr * .6
    if L > .15:
        nr0 = max(nr0 * .75, hr * .5)
        nr1 = hr * .5
    neck_rs = list(np.linspace(nr0, nr1, len(neck_pts)))

    def body(p):
        q = rotz(p, B, tilt)
        d = S.ellipsoid(q, B, V(rx, ry, rz))
        if P.fluffy > 0:
            d = S.smin(d, S.sphere(q, B + np.array([rx * .1, ry * .1, 0]), ry * (1 + .2 * P.fluffy)), .1)
        d = S.smin(d, chain(p, neck_pts, neck_rs), .07)
        d = S.smin(d, S.sphere(p, H, hr), .05 if L < .15 else .03)
        return d

    def belly_fn(p):
        q = rotz(p, B, tilt)
        bc = B + np.array([rx * .35, -ry * (.45 + .5 * (1 - P.belly)), 0])
        # rule: the pale belly / breast is a front-lower patch painted on the body, ending at the neck
        sh = S.ellipsoid(q, bc, V(rx * .95, ry * .85 * P.belly, rz * 1.4 * P.belly ** 2.5))
        return np.maximum(body(p) - .004, sh)

    parts = [Part(body, col, spec=.25, rough=.55, tex="fur", pat=P.pat),
             Part(belly_fn, belly, spec=.2, rough=.6, tex="fur")]
    if P.head_col:
        parts.append(Part(lambda p: np.maximum(body(p) - .004, np.minimum(S.sphere(p, H, hr * 1.05),
                                                                            S.sphere(p, (N0 + H) / 2 + np.array([0, .02, 0]), hr * 1.0))),
                          headc, spec=.3, rough=.5, tex="fur"))
    # wings
    if fly:
        sp = (rx * 2.4) * P.span

        def wings(p):
            q = mirror_z(p)
            root = loc(rx * .05, ry * .45) + np.array([0, 0, rz * .5])
            tip = root + np.array([-sp * .15, sp * .55, sp * .55])
            mid = root + np.array([-sp * .02, sp * .25, sp * .3])
            d = chain(q, [root, mid, tip], [rz * .45, rz * .32, .02])
            # rule: a wing is a flat blade: chord along x, thin along its normal
            return np.minimum(d, flat_wing(q, root, mid, tip, rx * .55))
        parts.append(Part(wings, wingc, k=.03, spec=.25, rough=.55, tex="fur"))
    elif P.wing > 0:
        def wings(p):
            q = rotz(mirror_z(p), B, tilt)
            c = B + np.array([-rx * .12, ry * .12, rz * (.86 if tilt > .7 else .78)])
            d = S.ellipsoid(q, c, V(rx * .78 * P.wing, ry * .62 * min(P.wing, 1.0), rz * (.3 if P.wing <= 1 else .42)))
            return d
        parts.append(Part(wings, wingc, k=.02, spec=.3, rough=.5, tex="fur"))
    # tail
    T0 = loc(-rx * .82, ry * .1)
    tl = P.tail
    if P.tail_kind != "none" and tl > 0:
        ta = tilt + P.tail_up if P.tilt > .7 and P.tail_up >= 0 else P.tail_up
        if P.tilt > .7:
            ta = -1.2 + P.tail_up    # upright birds: tail points down behind
        dvec = np.array([-np.cos(ta), np.sin(ta), 0.0])
        if P.tail_kind == "fan":
            def tail(p):
                c = T0 + np.array([-rx * .1, ry * .4, 0])
                q = p - c
                rr = np.sqrt(q[:, 0] ** 2 + q[:, 1] ** 2)
                ang = np.arctan2(q[:, 1], -q[:, 0])
                disk = np.maximum(rr - tl, np.abs(q[:, 2] + .02) - .025)
                wedge = np.maximum(-ang - .2, ang - 2.2)
                return np.maximum(disk, wedge * tl * .5)
        elif P.tail_kind == "streamers":
            def tail(p):
                q = mirror_z(p)
                e = T0 + dvec * tl
                return np.minimum(rcone(q, T0, e + np.array([0, 0, .03]), P.tail_w * .5, .012),
                                  S.ellipsoid(p, T0 + dvec * tl * .25, V(tl * .3, .03, P.tail_w)))
        else:
            fork = P.tail_kind == "fork"

            def tail(p):
                q = p - T0
                u = q @ dvec
                v = q - u[:, None] * dvec
                # a flat feather wedge: widens toward the end
                t = np.clip(u / tl, 0, 1)
                w = P.tail_w * (.45 + .55 * t)
                d = np.maximum(np.abs(v[:, 2]) - w, np.maximum(-u, u - tl))
                if fork:
                    g = u - tl * .55 - np.abs(v[:, 2]) * 1.4
                    d = np.maximum(d, -g * .5)
                th = np.abs(v[:, 1] if abs(dvec[0]) > .5 else v[:, 0]) - .022
                return np.maximum(d, th) * .9 - .006
        parts.append(Part(tail, tailc, k=.03, spec=.3, rough=.5, tex="fur"))
    # beak
    eye_n = np.array([.42, .2, .88])
    bdir = np.array([np.cos(-.05), np.sin(-.05), 0])
    if pose == "graze" and not fly:
        bdir = np.array([.45, -1.0, 0]) / np.linalg.norm([.45, -1.0])
    elif pose == "sleep" and not fly and tilt <= .7:
        bdir = np.array([.85, -.5, 0]) / np.linalg.norm([.85, -.5])
    if P.face == "front":
        bdir = np.array([.6, -.35, -.72])
        bdir /= np.linalg.norm(bdir)
    b0 = H + bdir * hr * .72
    bl, bw = P.beak, P.beak_w
    tipdir = np.array([np.cos(-P.droop - .05), np.sin(-P.droop - .05), 0]) if P.face != "front" else bdir
    if pose in ("graze", "sleep") and not fly:
        tipdir = bdir
    if anchors is not None:
        anchors["beak"] = b0 + bdir * P.beak * .6
        anchors["mouth"] = anchors["beak"]
        anchors["saddle"] = loc(0, ry * .95)
        anchors["seat"] = np.array([B[0], .0 if leg > 0 else by - ry * .9, 0])
    if P.beak_shape == "flat":
        def beak(p):
            c = b0 + bdir * bl * .45 + np.array([0, -hr * .12, 0])
            return S.ellipsoid(p, c, V(bl * .55, bw * .5, bw * 1.0))
    elif P.beak_shape == "pouch":
        def beak(p):
            e = b0 + bdir * bl
            up = rcone(p, b0, e, bw, bw * .35)
            pouch = S.ellipsoid(p, b0 + bdir * bl * .45 + np.array([0, -bw * 1.2, 0]), V(bl * .45, bw * 1.3, bw * .9))
            return np.minimum(up, pouch)
    elif P.beak_shape == "big":
        def beak(p):
            e = b0 + bdir * bl + np.array([0, -bw * .4, 0])
            return np.minimum(rcone(p, b0 + np.array([-bw * .2, 0, 0]), e, bw, bw * .25),
                              S.ellipsoid(p, b0 + (e - b0) * .4, V(bl * .45, bw * 1.05, bw * .8)))
    elif P.beak_shape == "hook":
        def beak(p):
            m = b0 + bdir * bl * .6
            e = m + np.array([bl * .3, -bl * .45, 0])
            return np.minimum(rcone(p, b0, m, bw, bw * .6), rcone(p, m, e, bw * .6, .008))
    else:
        r_tip = .006 if P.beak_shape in ("cone", "long", "short") else .01

        def beak(p):
            if P.droop > 0:
                m = b0 + bdir * bl * .5
                e = m + tipdir * bl * .52
                return np.minimum(rcone(p, b0, m, bw, bw * .55), rcone(p, m, e, bw * .55, r_tip))
            return rcone(p, b0, b0 + bdir * bl, bw, r_tip)
    parts.append(Part(beak, beakc, k=.012, spec=.6, rough=.25))
    # legs + feet
    if leg > 0 and feet != "none":
        lx = loc(rx * .05, -ry * .6)[0]
        if P.tilt > .7:
            lx = B[0] + rx * .1
        knee = leg > .3

        one = pose == "one_leg"
        zl_ = 0.0 if one else rz * .32

        def legs(p):
            q = p if one else mirror_z(p)
            top = np.array([lx, by - ry * .55, zl_])
            foot = np.array([lx + (.0 if not knee else .02), .02, zl_])
            if knee:
                mid = np.array([lx - leg * .12, leg * .55, rz * .32])
                d = chain(q, [top, mid, foot], [P.leg_r * 1.6, P.leg_r, P.leg_r])
            else:
                d = rcone(q, top, foot, P.leg_r * 1.4, P.leg_r)
            tl_ = max(.06, P.leg_r * 4.5)
            d = np.minimum(d, S.capsule(q, foot, foot + np.array([tl_, -.004, -tl_ * .45]), P.leg_r * .8))
            d = np.minimum(d, S.capsule(q, foot, foot + np.array([tl_ * 1.1, -.004, 0]), P.leg_r * .8))
            d = np.minimum(d, S.capsule(q, foot, foot + np.array([tl_ * .9, -.004, tl_ * .45]), P.leg_r * .8))
            if feet == "webbed":
                d = np.minimum(d, flat_fin(q, [(0, 0), (tl_ * 1.1, -tl_ * .5), (tl_ * 1.15, tl_ * .5)], .006,
                                           c=foot - np.array([0, .012, 0]), plane="xz"))
            if one:
                # rule: standing on one leg = the other leg folded up under the belly (knee back, foot tucked)
                t2 = np.array([lx, by - ry * .55, -rz * .3])
                k2 = t2 + np.array([-leg * .3, -leg * .22, -rz * .1])
                f2 = k2 + np.array([leg * .28, leg * .06, 0])
                d = np.minimum(d, chain(p, [t2, k2, f2], [P.leg_r * 1.5, P.leg_r, P.leg_r * .9]))
            return d
        parts.append(Part(legs, legc, spec=.35, rough=.4))
    # crest / comb
    if P.crest > 0:
        cr = P.crest
        if P.crest_kind == "comb":
            def comb(p):
                d = None
                for i, a in enumerate((-.5, -.1, .3)):
                    c = H + np.array([np.sin(a) * hr * .8 + hr * .05, hr * .85 + cr * .35, 0])
                    e = S.ellipsoid(p, c, V(cr * .35, cr * .5, .025))
                    d = e if d is None else S.smin(d, e, .02)
                wat = S.ellipsoid(p, b0 + np.array([-hr * .1, -hr * .55, 0]), V(cr * .3, cr * .55, .03))
                return np.minimum(d, wat)
            parts.append(Part(comb, (215, 40, 40), k=.01, spec=.4, rough=.35))
        elif P.crest_kind == "casque":
            parts.append(Part(lambda p: S.ellipsoid(p, H + np.array([hr * .1, hr * .8 + cr * .3, 0]), V(cr * .4, cr * .6, .04)),
                              (120, 90, 50), k=.02, spec=.5, rough=.3))
        elif P.crest_kind == "ears":
            parts.append(Part(lambda p: rcone(mirror_z(p), H + np.array([0, hr * .6, hr * .45]),
                                              H + np.array([-cr * .2, hr * .7 + cr, hr * .6]), hr * .22, .01),
                              darker(headc, .85), k=.02, rough=.6, tex="fur"))
        else:
            def tuft(p):
                d = None
                for a, l in ((.35, 1.0), (.0, .8), (-.35, .6)):
                    s0 = H + np.array([hr * .1 * np.cos(a), hr * .85, 0])
                    e = s0 + np.array([-cr * .55 + a * cr * .3, cr, 0])
                    f = rcone(p, s0, e, hr * .18, .012)
                    d = f if d is None else np.minimum(d, f)
                return d
            parts.append(Part(tuft, tuple(P.crest_col) if P.crest_col else headc if P.head_col else darker(col, .85), k=.02, spec=.3, rough=.5, tex="fur"))
    # face disc (owl)
    if P.face == "front":
        fdir = np.array([.52, -.05, -.85])
        fdir /= np.linalg.norm(fdir)
        fc = H + fdir * hr * .55
        parts.append(Part(lambda p: np.maximum(S.sphere(p, H, hr + .006), S.sphere(p, fc + fdir * hr * .25, hr * .78)),
                          lighter(headc, .45), spec=.15, rough=.7, tex="fur"))
        side = np.cross(np.array([0, 1., 0]), fdir)
        side /= np.linalg.norm(side)
        for s in (-1, 1):
            ec = H + fdir * hr * .72 + side * s * hr * .38 + np.array([0, hr * .12, 0])
            if pose == "sleep" and not fly:
                parts += eyelids(ec, hr * .26 * P.eye, fdir, lighter(headc, .45), both=False)
            else:
                parts += eyes(ec, hr * .26 * P.eye, fdir, both=False, pupil=.6, iris=EYE, sclera=(250, 200, 60))
    else:
        if P.mask_col:
            mc = H + np.array([hr * .2, hr * .15, hr * .55])
            parts.append(Part(lambda p: np.maximum(S.sphere(p, H, hr + .004),
                                                   S.ellipsoid(mirror_z(p), mc, V(hr * .75, hr * .22, hr * .7))),
                              tuple(P.mask_col), spec=.3, rough=.5))
        ec = H + eye_n / np.linalg.norm(eye_n) * hr * .72
        if pose == "sleep" and not fly:
            parts += eyelids(ec, hr * .3 * P.eye, eye_n, headc, mirror=mirror_z)
        else:
            parts += eyes(tuple(ec), hr * .3 * P.eye, eye_n)
    return parts


def flat_wing(q, root, mid, tip, chord):
    """a wing blade through root-mid-tip: an ellipsoid-ish slab whose chord runs along x (under-estimate)."""
    c = (root + mid + tip) / 3
    ax = tip - root
    L = np.linalg.norm(ax)
    ax = ax / L
    n = np.cross(ax, np.array([1.0, 0, 0]))
    n /= np.linalg.norm(n)
    w = np.cross(n, ax)
    r = q - c
    u = r @ ax
    v = r @ w
    t = r @ n
    rad = np.array([L * .62, chord, .025])
    k = np.stack([u, v - (u / (L * .62)) ** 2 * chord * .25, t], -1) / rad
    k0 = S.length(k)
    k1 = S.length(k / rad)
    return k0 * (k0 - 1.0) / np.maximum(k1, 1e-6) * .8


@family("bird", aspect=lambda Pm: _bird_aspect(Pm), **BIRD_DEFAULTS)
def f_bird(P, col, inst=None, _aspect_only=False):
    fly = is_flying(P, inst)
    pose = _bird_pose(inst)
    if pose == "fly" and P.can_fly:
        fly, pose = True, None
    anchors = {}
    parts = _bird_raw(P, col, fly, pose, anchors)
    floor = None
    if pose == "swim":
        # rule: a swimming bird floats: the water line is a little below the middle of its body
        rx, ry, rz = P.body
        floor = ry * .82 * (1 + .25 * np.sin(abs(min(P.tilt, .12)))) - ry * .3
    parts, asp = fit(parts, key=("bird", hashable(dict(P)), fly, pose), floor=floor)
    if _aspect_only:
        return asp
    h, sh = fit.last
    return Model.of(parts, aspect=asp, height=1.0, anchors={k: tuple((np.asarray(v) - sh) / h) for k, v in anchors.items()})


def _bird_pose(inst):
    p = pose_of(inst)
    return {"sit": "perch", "lie": "sleep", "graze": "graze", "eat": "graze", "crawl": None, "run": None, "walk": None,
            "rear": None, "upright": None, "howl": None, "hang": None, "ride": "perch", "balance": None}.get(p, p)


_bird_aspect = make_aspect("bird")

# ---------------- bird taxonomy ----------------
B = dict(family="bird", animal=True, setting="field", flying=False)
taxon("bird.n.01", **B, height=.3, color=(150, 120, 90), natural_colors={})
taxon("passerine.n.01", "oscine.n.01", "dickeybird.n.01", "twitterer.n.01", height=.15, body=(.32, .23, .21), tilt=.45, neck=.05,
      head=.19, leg=.16, beak=.12, beak_w=.05, tail=.28, tail_up=.05, color=(140, 105, 75), color2=(225, 200, 165),
      beak_col=(80, 65, 50), leg_col=(120, 90, 70), flying=False, setting="field")
taxon("thrush.n.03", color=(140, 110, 80), color2=(240, 220, 190), pat=None)
taxon("robin.n.02", "robin.n.01", color=(110, 95, 85), color2=(225, 110, 45))
taxon("finch.n.01", color=(200, 170, 50), color2=(240, 215, 90), beak_w=.065, beak=.1)
taxon("goldfinch.n.01", "canary.n.04", color=(245, 210, 40), color2=(250, 230, 90), wing_col=(40, 35, 30), beak_col=(235, 160, 110))
taxon("cardinal.n.04", color=(205, 30, 35), color2=(215, 45, 45), crest=.18, mask_col=(25, 20, 20), beak_col=(240, 120, 60), beak_w=.07)
taxon("corvine_bird.n.01", color=(30, 30, 38), color2=(40, 40, 48), beak_col=(30, 28, 30), leg_col=(30, 28, 30),
      height=.4, beak=.2, beak_w=.065, body=(.38, .24, .22), tilt=.35)
taxon("magpie.n.01", color2=(245, 245, 245), tail=.45)
taxon("jay.n.02", "blue_jay.n.01", color=(70, 120, 200), color2=(225, 230, 235), crest=.2, mask_col=(25, 25, 30), beak_col=(35, 35, 40))
taxon("swallow.n.03", "martin.n.05", color=(35, 55, 110), color2=(240, 225, 205), tail_kind="fork", tail=.36, flying=True, setting="sky",
      beak=.07)
taxon("wren.n.02", tail_up=.9, tail=.2, color=(140, 100, 65), body=(.3, .25, .22))
taxon("titmouse.n.01", "chickadee.n.01", color=(120, 125, 120), color2=(240, 240, 225), head_col=(30, 30, 30), beak=.07)
taxon("bluebird.n.01", color=(70, 120, 210), color2=(220, 130, 70))
taxon("starling.n.01", "blackbird.n.02", color=(30, 30, 35), color2=(40, 38, 45), beak_col=(240, 190, 40))
taxon("lark.n.01", "sparrow.n.01", "pipit.n.01", color=(150, 115, 80), color2=(225, 205, 175), pat=("spots", (90, 65, 45), 2.0))
taxon("weaver.n.02", color=(240, 205, 40))
taxon("nightingale.n.01", "warbler.n.02", color=(150, 140, 90), color2=(225, 220, 170))
taxon("oriole.n.01", "new_world_oriole.n.01", color=(245, 150, 30), color2=(250, 170, 40), wing_col=(30, 28, 30), head_col=(30, 28, 30))
taxon("tanager.n.01", color=(225, 40, 40), wing_col=(25, 25, 25))
taxon("mockingbird.n.01", "shrike.n.01", color=(130, 130, 130), color2=(225, 225, 220))
# raptors
taxon("bird_of_prey.n.01", height=.6, body=(.38, .3, .26), tilt=.6, neck=.05, head=.17, leg=.12, leg_r=.03, beak=.11, beak_w=.06,
      beak_shape="hook", tail=.32, tail_up=-.3, color=(110, 75, 45), color2=(215, 190, 150), beak_col=(245, 190, 40),
      leg_col=(245, 190, 40), setting="sky", flying=True, span=1.3, eye=.9)
taxon("eagle.n.01", height=.9, color=(85, 55, 35), color2=(105, 70, 45))
taxon("bald_eagle.n.01", head_col=(250, 250, 248), tail_col=(250, 250, 248))
taxon("vulture.n.01", "old_world_vulture.n.01", "new_world_vulture.n.01", color=(55, 45, 40), color2=(70, 55, 45), head_col=(205, 120, 110),
      neck=.16, head=.13, beak_col=(220, 210, 190), tilt=.7)
taxon("condor.n.01", head_col=(200, 110, 100))
taxon("falcon.n.01", "kestrel.n.02", height=.4, color=(110, 115, 130), color2=(235, 225, 205), pat=("spots", (70, 60, 50), 2.2),
      mask_col=(40, 40, 50), span=1.2)
taxon("hawk.n.01", color=(130, 85, 50), color2=(235, 215, 185), tail_col=(180, 80, 50))
taxon("osprey.n.01", color=(80, 60, 45), color2=(245, 245, 240), head_col=(245, 245, 240), mask_col=(60, 45, 35))
taxon("owl.n.01", height=.45, body=(.38, .3, .3), tilt=1.25, neck=0.0, head=.25, face="front", leg=.06, beak=.06, beak_w=.04,
      beak_shape="hook", tail=.15, color=(150, 110, 70), color2=(215, 190, 150), beak_col=(70, 60, 50), leg_col=(200, 180, 150),
      pat=("spots", (90, 65, 40), 1.8), eye=1.2, flying=False, setting="field", crest=.12, crest_kind="ears", wing=.85)
taxon("barn_owl.n.01", color=(215, 170, 110), color2=(250, 245, 235), crest=0.0, pat=None)
# waterfowl
taxon("aquatic_bird.n.01", setting="water", flying=False)
taxon("anseriform_bird.n.01", "duck.n.01", height=.4, body=(.42, .24, .25), tilt=.0, neck=.1, head=.17, leg=.08, leg_r=.022,
      feet="webbed", beak=.17, beak_w=.07, beak_shape="flat", tail=.12, tail_up=.35, color=(140, 105, 70), color2=(180, 145, 105),
      beak_col=(240, 170, 40), leg_col=(240, 140, 40), setting="water")
taxon("mallard.n.01", color=(150, 140, 125), color2=(130, 95, 70), head_col=(30, 110, 60), beak_col=(235, 200, 60))
taxon("goose.n.01", height=.8, neck=.32, head=.14, color=(150, 145, 135), color2=(225, 220, 210), beak_col=(240, 140, 40))
taxon("canada_goose.n.01", color=(120, 95, 70), color2=(225, 215, 195), head_col=(25, 25, 25), beak_col=(30, 30, 30), leg_col=(40, 40, 40))
taxon("swan.n.01", height=1.0, neck=.52, neck_s=1.0, head=.12, color=(250, 250, 248), color2=(250, 250, 248), beak_col=(235, 110, 40),
      wing=1.2, leg=.02)
taxon("black_swan.n.01", color=(30, 30, 35), color2=(35, 35, 40), beak_col=(215, 40, 40))
# seabirds
taxon("seabird.n.01", "gull.n.02", "larid.n.01", height=.4, setting="beach", body=(.4, .25, .23), tilt=.25, neck=.08, beak=.17, beak_w=.05,
      beak_shape="cone", color=(245, 245, 245), color2=(250, 250, 250), wing_col=(150, 160, 170), beak_col=(245, 200, 40),
      leg_col=(240, 160, 80), feet="webbed", leg=.16, tail=.2, flying=True, span=1.6)
taxon("tern.n.01", wing_col=(200, 205, 210), head_col=(30, 30, 30), tail_kind="fork", beak_col=(225, 70, 40))
taxon("pelecaniform_seabird.n.01", height=.9)
taxon("pelican.n.01", height=1.2, beak=.55, beak_w=.05, beak_shape="pouch", head=.13, neck=.25, color=(245, 245, 240),
      color2=(250, 250, 245), beak_col=(240, 180, 80), leg=.12, flying=False)
taxon("cormorant.n.01", "anhinga.n.01", color=(35, 35, 40), color2=(45, 45, 50), neck=.22, beak_shape="hook", beak_col=(220, 170, 60),
      tilt=.6, flying=False)
taxon("puffin.n.01", height=.3, color=(30, 30, 35), color2=(250, 250, 248), beak_shape="big", beak=.16, beak_w=.09,
      beak_col=(235, 90, 40), leg_col=(240, 110, 50), tilt=.9, flying=False, mask_col=(240, 240, 240))
taxon("albatross.n.02", height=.8, span=2.2, color=(245, 245, 245), wing_col=(60, 60, 65), beak_col=(240, 200, 150))
taxon("penguin.n.01", height=.7, body=(.46, .26, .27), tilt=1.35, neck=0.0, head=.17, leg=.04, feet="webbed",
      beak=.14, beak_w=.04, tail=.06, color=(30, 32, 40), color2=(250, 250, 248), beak_col=(240, 140, 40), leg_col=(240, 140, 40),
      setting="snow", flying=False, can_fly=0, wing=1.3, belly=.72)
# waders
taxon("wading_bird.n.01", height=1.0, body=(.32, .2, .18), tilt=.25, neck=.42, neck_s=.6, head=.1, leg=.75, leg_r=.016, beak=.3,
      beak_w=.035, beak_shape="long", tail=.12, color=(160, 170, 185), color2=(225, 228, 232), beak_col=(235, 190, 60),
      leg_col=(90, 80, 60), setting="water", flying=False)
taxon("heron.n.02", "egret.n.01", color=(150, 160, 175), crest=.12)
taxon("egret.n.01", color=(250, 250, 248), color2=(250, 250, 248), leg_col=(30, 30, 30))
taxon("stork.n.01", color=(250, 250, 248), wing_col=(30, 30, 30), beak_col=(220, 60, 40), leg_col=(220, 70, 50), neck_s=0.0, neck=.3)
taxon("crane.n.05", color=(200, 200, 205), head_col=(30, 30, 30), crest=.08, crest_kind="comb", neck_s=.2)
taxon("ibis.n.01", "curlew.n.01", droop=.6, color=(230, 60, 40), beak_col=(60, 50, 45), beak=.35)
taxon("flamingo.n.01", color=(245, 140, 155), color2=(248, 160, 170), neck_s=1.0, neck=.55, beak_shape="hook", beak=.13, beak_w=.05,
      beak_col=(40, 35, 35), leg_col=(240, 130, 140), height=1.3)
taxon("spoonbill.n.01", color=(240, 170, 185), beak_col=(150, 140, 120))
taxon("shorebird.n.01", "sandpiper.n.01", "plover.n.01", height=.25, neck=.06, leg=.3, beak=.18, color=(150, 125, 95), color2=(240, 235, 225),
      setting="beach")
# land birds
taxon("gallinaceous_bird.n.01", height=.5, body=(.38, .3, .26), tilt=.3, neck=.12, head=.15, leg=.18, leg_r=.025, beak=.08,
      beak_w=.05, tail=.25, tail_up=.6, color=(150, 100, 60), color2=(180, 130, 80), beak_col=(220, 180, 90), leg_col=(200, 160, 80),
      flying=False, setting="field")
taxon("chicken.n.02", "domestic_fowl.n.01", "hen.n.02", "cock.n.04", "cock.n.05", crest=.14, crest_kind="comb", color=(250, 248, 240),
      color2=(250, 248, 240), setting="farm")
taxon("turkey.n.01", tail_kind="fan", tail=.55, color=(95, 68, 48), color2=(110, 78, 55), head_col=(185, 120, 120), tail_col=(120, 88, 60),
      crest=.12, crest_kind="comb", height=1.0, pat=("spots", (60, 45, 35), 2.0))
taxon("peafowl.n.01", "peacock.n.02", color=(30, 80, 170), color2=(30, 90, 160), tail_kind="fan", tail=.9, crest=.1,
      tail_col=(40, 120, 80), height=1.1)
taxon("pheasant.n.01", "grouse.n.02", "quail.n.02", "partridge.n.03", color=(160, 100, 55), pat=("spots", (80, 50, 30), 2.0))
taxon("pheasant.n.01", tail_kind="streamers", tail=.6, tail_up=.15, head_col=(30, 110, 70), mask_col=(210, 40, 40))
taxon("columbiform_bird.n.01", "pigeon.n.01", "dove.n.01", height=.3, color=(150, 155, 170), color2=(175, 170, 185),
      head_col=(130, 140, 160), beak=.07, beak_w=.035, beak_col=(60, 55, 60), leg_col=(210, 100, 100), tilt=.3, setting="street")
taxon("dove.n.01", color=(235, 232, 228), color2=(245, 243, 240), head_col=None)
taxon("parrot.n.01", height=.4, body=(.3, .27, .23), tilt=.9, neck=.06, head=.2, beak=.13, beak_w=.08, beak_shape="hook",
      tail=.42, tail_up=0, tail_kind="streamers", color=(40, 175, 70), color2=(60, 190, 90), beak_col=(70, 65, 70),
      leg_col=(110, 110, 110), setting="forest", flying=False)
taxon("macaw.n.01", color=(225, 35, 35), color2=(230, 45, 40), wing_col=(40, 90, 200), tail_col=(40, 90, 200), beak_col=(240, 235, 220),
      height=.85, tail=.7, mask_col=(250, 250, 248))
taxon("cockatoo.n.01", color=(250, 250, 248), color2=(250, 250, 245), crest=.17, crest_col=(250, 220, 60), beak_col=(60, 60, 65), tail_kind="wedge")
taxon("budgerigar.n.01", "parakeet.n.01", color=(110, 200, 70), head_col=(245, 230, 80), height=.18)
taxon("apodiform_bird.n.01", "hummingbird.n.01", height=.09, body=(.28, .19, .17), tilt=.3, neck=.04, head=.15, beak=.38,
      beak_w=.025, beak_shape="long", leg=.04, color=(40, 170, 110), color2=(220, 235, 225), beak_col=(30, 30, 30),
      leg_col=(30, 30, 30), flying=True, setting="garden", span=.8, tail=.18)
taxon("swift.n.03", color=(60, 55, 55), tail_kind="fork", beak=.06, beak_shape="cone", span=1.5)
taxon("piciform_bird.n.01", "woodpecker.n.01", height=.25, tilt=.95, beak=.2, beak_w=.045, color=(40, 40, 45), color2=(240, 240, 235),
      head_col=None, crest=.13, crest_kind="tuft", crest_col=(215, 35, 35), pat=("spots", (245, 245, 245), 2.0), beak_col=(60, 60, 60), leg_col=(90, 90, 90),
      tail_up=-.9, flying=False, setting="forest")
taxon("toucan.n.01", "hornbill.n.01", height=.5, crest=0.0, beak_shape="big", beak=.42, beak_w=.12, color=(25, 25, 28), color2=(250, 220, 60),
      beak_col=(245, 150, 30), tilt=.6, head=.17, setting="forest")
taxon("hornbill.n.01", color2=(240, 240, 235), crest=.12, crest_kind="casque", beak_col=(240, 200, 60))
taxon("coraciiform_bird.n.01", "kingfisher.n.01", height=.2, tilt=.5, head=.21, beak=.24, beak_w=.05, color=(40, 140, 200),
      color2=(230, 130, 60), beak_col=(40, 35, 35), leg_col=(225, 90, 60), tail=.15)
taxon("cuculiform_bird.n.01", "cuckoo.n.02", height=.3, tail=.38, color=(120, 120, 125), color2=(230, 225, 215), pat=("stripes", (80, 80, 85), 2.5))
taxon("roadrunner.n.01", tail=.45, crest=.14, leg=.3, tilt=.1, color=(120, 95, 70), pat=("spots", (60, 45, 30), 2.5))
taxon("caprimulgiform_bird.n.01", "night_bird.n.01", color=(115, 95, 75), pat=("spots", (70, 55, 40), 2.2))
# flightless
taxon("ratite.n.01", height=2.0, body=(.38, .3, .28), tilt=.15, neck=.75, head=.1, leg=.95, leg_r=.035, beak=.13, beak_w=.04,
      beak_shape="cone", tail=.12, tail_up=.3, color=(70, 60, 55), color2=(80, 70, 62), beak_col=(200, 170, 130),
      leg_col=(200, 160, 140), flying=False, can_fly=0, setting="savanna", fluffy=.4, wing=.7)
taxon("ostrich.n.02", color=(35, 32, 32), tail_col=(245, 245, 240), wing_col=(245, 245, 240), head_col=(210, 170, 160))
taxon("emu.n.02", color=(110, 90, 70), color2=(120, 100, 80), height=1.7)
taxon("cassowary.n.01", color=(25, 25, 28), head_col=(40, 110, 200), crest=.16, crest_kind="casque", height=1.6)
taxon("kiwi.n.04", height=.35, neck=.02, leg=.12, head=.14, beak=.4, beak_w=.025, droop=.2, beak_shape="long", color=(130, 95, 60),
      color2=(140, 105, 70), tail=0, tail_kind="none", wing=.0, fluffy=1.0, body=(.36, .3, .3))
taxon("dodo.n.02", height=.7, neck=.12, head=.2, beak=.28, beak_w=.09, beak_shape="hook", leg=.16, color=(140, 135, 130),
      beak_col=(220, 200, 120), tail_kind="fan", tail=.15, flying=False, can_fly=0, body=(.4, .35, .32), tilt=.4)
taxon("archaeopteryx.n.01", tail=.45, color=(90, 85, 75), beak_col=(60, 50, 45))
# young / plain words
taxon("chick.n.01", "nestling.n.01", height=.1, fluffy=1.0, neck=0.0, head=.22, color=(250, 225, 80), color2=(252, 235, 120), tail=.06,
      beak=.06, beak_col=(245, 150, 40), leg_col=(245, 150, 40), wing=.6, can_fly=0, flying=False)
taxon("bird_of_passage.n.02", flying=True, setting="sky")
like("snowy owl", "owl.n.01", color=(248, 248, 245), color2=(250, 250, 250), crest=0.0, pat=("spots", (60, 60, 60), 2.5), setting="snow")
like("seagull", "gull.n.02")
like("bluebird", "bluebird.n.01")
like("turkey", "turkey.n.01")
like("quail", "quail.n.02")
like("grouse", "grouse.n.02")
like("partridge", "partridge.n.03")
like("pheasant", "pheasant.n.01")
# WordNet's top sense is a person / place for these birds
for w_, s_ in (("heron", "heron.n.02"), ("cardinal", "cardinal.n.04"), ("crow", "crow.n.01"), ("gull", "gull.n.02"),
               ("raven", "raven.n.01"), ("crane", "crane.n.05"), ("swallow", "swallow.n.03"), ("emu", "emu.n.02"),
               ("robin", "robin.n.02"), ("lark", "lark.n.01"), ("swift", "swift.n.03"), ("hawk", "hawk.n.01"),
               ("vulture", "vulture.n.01"), ("tit", "titmouse.n.01"), ("rook", "rook.n.02"), ("jay", "jay.n.02"),
               ("canary", "canary.n.04"), ("warbler", "warbler.n.02"), ("wren", "wren.n.02"), ("ostrich", "ostrich.n.02"),
               ("penguin", "penguin.n.01"), ("owl", "owl.n.01"), ("eagle", "eagle.n.01"), ("parrot", "parrot.n.01")):
    like(w_, s_)
taxon("kookaburra.n.01", color=(150, 120, 90), color2=(240, 235, 220), wing_col=(90, 110, 140), mask_col=(90, 70, 50), beak_col=(60, 55, 50),
      height=.4)
