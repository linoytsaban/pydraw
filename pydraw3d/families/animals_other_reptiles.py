"""Non-mammal animals, part 3: reptiles and amphibians.
snake    : coiled / slithering / raised (cobra hood, rattle), banded or blotched skin
lizard   : sprawling four-legged reptiles and salamanders: lizards, geckos, iguanas, monitors, crocodilians, newts
turtle   : domed or flat shell, legs or flippers
frog     : squat jumper with bulging eyes and folded hind legs (frogs, toads)
dinosaur : theropod / sauropod / ceratopsian / stegosaur / ankylosaur / hadrosaur / pterosaur / plesiosaur
"""
import numpy as np
from . import family, taxon
from ..models import Part, V, darker
from .. import sdf as S
from .animals_other import (rcone, chain, mirror_z, eyes, lighter, rotz, rotx, flat_fin, fit, hashable, make_aspect, like, mix)
from . import P as _PB
from ..pose import pose_of, pitch_parts


def _tongue(tip, d=(1, 0, 0), L=.08, r=.008):
    d = np.asarray(d, float)
    d /= np.linalg.norm(d)
    a = np.asarray(tip, float)
    m = a + d * L
    side = np.array([0, 0, 1.0])

    def fn(p):
        e = rcone(p, a, m, r, r * .8)
        e = np.minimum(e, rcone(p, m, m + d * L * .35 + side * L * .18 - np.array([0, L * .1, 0]), r * .8, r * .4))
        return np.minimum(e, rcone(p, m, m + d * L * .35 - side * L * .18 - np.array([0, L * .1, 0]), r * .8, r * .4))
    return fn


# =====================================================================================================
# SNAKE
# =====================================================================================================
SNAKE_DEFAULTS = dict(
    pose="coil",      # coil (stacked coils, head up) | slither (S on the ground) | raised (cobra: front reared up)
    thick=.075,       # body radius
    head=1.0,         # head size factor
    hood=0.0,         # cobra hood width
    rattle=0,         # rattlesnake tail
    color2=None,      # belly colour
    pat=None,         # skin pattern (bands, patches, scales, spots, stripes)
    snout=1.0,        # head length factor
    eye=1.0,
)


def _snake_raw(P, col):
    col = tuple(col or (110, 140, 60))
    belly = tuple(P.color2) if P.color2 else lighter(col, .5)
    t = P.thick
    hs = P.head
    if P.pose == "slither":
        xs = np.linspace(-.9, .55, 10)
        pts = [(x, t, .22 * np.sin(x * 4.2 + .6)) for x in xs]
        rs = [t * (.25 + .75 * min(1, i / 3.0)) for i in range(len(xs))]
        rs[-1] = t * .8
        neck = [pts[-1], (.66, t * 1.6, pts[-1][2] * .5), (.74, t * 2.4, 0)]
        H = np.array([.8, t * 2.6, 0])

        def spine(p):
            return np.minimum(chain(p, pts, rs), chain(p, neck, [t * .8, t * .78, t * .75]))
    else:
        R1, R2 = .34, .22
        raised = P.pose == "raised"
        top_h = .75 if raised else .5

        def spine(p):
            d = S.torus(p, V(0, t, 0), R1, t)
            d = S.smin(d, S.torus(p, V(0, t * 2.7, 0), R2, t * .95), t * .4)
            tail = rcone(p, (R1 * .7, t * .8, -R1 * .75), (R1 * 1.35, t * .5, -R1 * .35), t * .85, t * .2)
            d = np.minimum(d, tail)
            # rule: the neck leaves the top coil and rises in an S toward the viewer's right (+x)
            nk = [(R2 * .2, t * 3.4, R2 * .9), (.0, top_h * .45, R2 * .5), (.1, top_h * .8, .0), (.26, top_h, -.03)]
            return np.minimum(d, chain(p, nk, [t * .95, t * .9, t * .82, t * .75]))
        H = np.array([.3, top_h + .02, -.03])
    hl = .11 * hs * P.snout
    hw = t * 1.25 * hs

    def head(p):
        q = p - H
        d = S.ellipsoid(p, H + np.array([hl * .35, 0, 0]), V(hl, hw * .72, hw))
        return d

    def body(p):
        return S.smin(spine(p), head(p), .03)

    def belly_fn(p):
        lim = p[:, 1] - t * .55
        if P.pose != "slither":
            lim = np.maximum(lim, -(S.length(p[:, [0, 2]]) - .15))
        return np.maximum(body(p) - .004, lim)

    parts = [Part(body, col, spec=.6, rough=.25, pat=P.pat or ("scales", None, 1.0)),
             Part(belly_fn, belly, spec=.5, rough=.3)]
    if P.hood > 0:
        hc = H + np.array([-.09, -.1, 0])
        parts.append(Part(lambda p: S.ellipsoid(p, hc, V(.04, .14 * P.hood, .13 * P.hood + t)), col, k=.04, spec=.6, rough=.25,
                          pat=P.pat))
    if P.rattle and P.pose != "slither":
        tip = np.array([R1 * 1.35, t * .5, -R1 * .35])
        parts.append(Part(lambda p: chain(p, [tip, tip + np.array([.04, .05, .01]), tip + np.array([.06, .11, .02])], [t * .5, t * .45, t * .3]),
                          (205, 180, 130), k=.01, spec=.4, rough=.5, tex="tiles"))
    ec = H + np.array([hl * .55, hw * .45, hw * .62])
    parts += eyes(tuple(ec), hw * .38 * P.eye, (.35, .35, .87), pupil=.62, sclera=(235, 210, 70))
    parts.append(Part(_tongue(H + np.array([hl * 1.3, -hw * .2, 0]), (1, -.15, 0), .07, .007), (215, 45, 60), spec=.5, rough=.3))
    return parts


@family("snake", aspect=lambda Pm: _snake_aspect(Pm), **SNAKE_DEFAULTS)
def f_snake(P, col, inst=None, _aspect_only=False):
    pz = pose_of(inst)
    # rule: a snake's poses are its body plans: crawling / swimming = slithering S, coiled / sleeping = coil,
    # rearing up / striking / "standing" = raised front (cobra)
    sp = {"crawl": "slither", "swim": "slither", "walk": "slither", "run": "slither", "coil": "coil", "sleep": "coil",
          "lie": "coil", "upright": "raised", "rear": "raised", "howl": "raised", "balance": "raised", "jump": "raised"}.get(pz)
    if sp and sp != P.pose:
        P = _PB(dict(P, pose=sp))
    parts, asp = fit(_snake_raw(P, col), key=("snake", hashable(dict(P))))
    if _aspect_only:
        return asp
    from ..pose import Model
    if not sp:
        return parts
    m = Model.of(parts, aspect=asp)
    m.fit_width = True   # a slithering snake is much wider than a coiled one: fit the layout box by width
    return m


_snake_aspect = make_aspect("snake")


# =====================================================================================================
# LIZARD (incl. crocodilians, salamanders)
# =====================================================================================================
LIZ_DEFAULTS = dict(
    body=.5,          # trunk length
    girth=.11,        # trunk radius
    flat=.75,         # trunk height / width
    head=.11,         # head radius
    snout=.1,         # snout length beyond the head
    leg=.13,          # leg length
    tail=.7,          # tail length
    tail_curl=0.0,    # 0 straight, 1 curled (chameleon)
    crest=0.0,        # spiky back crest height (iguana)
    scutes=0,         # crocodile back ridges
    teeth=0,          # crocodile teeth
    frill=0.0,        # neck frill radius
    dewlap=0.0,       # throat fan
    horns=0.0,        # head spikes (horned lizard)
    toe_pads=0,       # gecko sticky toe pads
    color2=None,
    pat=None,
    skin="scales",    # scales | smooth (amphibian)
    eye=1.0,
    casque=0.0,       # chameleon head casque
)


def _lizard_raw(P, col):
    col = tuple(col or (110, 150, 70))
    belly = tuple(P.color2) if P.color2 else lighter(col, .45)
    L, g, fl = P.body, P.girth, P.flat
    lg = P.leg
    y0 = lg * .75 + g * fl * .6
    hb = L / 2
    hr = P.head
    H = np.array([hb + hr * .7, y0 + g * .25, 0])
    sn = P.snout
    tl = P.tail
    curl = P.tail_curl
    if curl > 0:
        tp = [(-hb * .8, y0, 0), (-hb - tl * .3, y0 - g * .3, 0), (-hb - tl * .5, y0 * .6, 0), (-hb - tl * .55, y0 * .25 + .08, 0),
              (-hb - tl * .42, y0 * .2 + .04, 0), (-hb - tl * .37, y0 * .35 + .06, 0)]
    else:
        tp = [(-hb * .8, y0, 0), (-hb - tl * .35, y0 * .7, -.04), (-hb - tl * .7, g * .4, .03), (-hb - tl, g * .25, .1)]
    trs = list(np.linspace(g * .8, .012, len(tp)))

    def trunk(p):
        q = p.copy()
        q[:, 1] = (q[:, 1] - y0) / fl + y0
        d = S.ellipsoid(q, V(0, y0, 0), V(hb, g, g * 1.05)) * fl
        return d

    def body(p):
        d = trunk(p)
        d = S.smin(d, chain(p, tp, trs), g * .5)
        # head: wedge = sphere + snout
        hd = S.ellipsoid(p, H, V(hr * 1.1, hr * .8 * min(1.2, fl + .3), hr * .95))
        if sn > 0:
            hd = S.smin(hd, rcone(p, H + np.array([0, -hr * .1, 0]), H + np.array([hr * .5 + sn, -hr * .25, 0]), hr * .75, hr * .38 * (1 if sn < .2 else .75)),
                        .04)
        d = S.smin(d, hd, g * .6)
        # legs: upper leg out sideways, lower leg down to a foot (sprawling stance)
        q = mirror_z(p)
        for lx in (hb * .62, -hb * .62):
            a = np.array([lx, y0 - g * .2, g * .7])
            k = np.array([lx + .01, lg * .6, g * .7 + lg * .55])
            f = np.array([lx + .03, .025, g * .7 + lg * .6])
            d = S.smin(d, chain(q, [a, k, f], [g * .38, g * .3, g * .26]), .02)
        return d

    def belly_fn(p):
        return np.maximum(body(p) - .003, p[:, 1] - (y0 - g * fl * .45))

    parts = [Part(body, col, spec=.45 if P.skin == "scales" else .7, rough=.4 if P.skin == "scales" else .15,
                  pat=P.pat or (("scales", None, 1.3) if P.skin == "scales" else None)),
             Part(belly_fn, belly, spec=.4, rough=.4)]

    def feet(p):
        q = mirror_z(p)
        d = None
        for lx in (hb * .62, -hb * .62):
            f = np.array([lx + .03, .02, g * .7 + lg * .6])
            for a in (-.6, 0, .6):
                e = S.capsule(q, f, f + np.array([np.cos(a) * .05, -.005, np.sin(a) * .05 + .01]), .011 if not P.toe_pads else .009)
                d = e if d is None else np.minimum(d, e)
                if P.toe_pads:
                    d = np.minimum(d, S.sphere(q, f + np.array([np.cos(a) * .055, 0, np.sin(a) * .055 + .01]), .016))
        return d
    parts.append(Part(feet, darker(col, .9), k=.015, spec=.4, rough=.4))
    if P.crest > 0 or P.scutes:
        def crest(p):
            q = p.copy()
            xs = np.clip(np.round(q[:, 0] / .045) * .045, -hb - tl * .5, hb * .9)
            # rule: a row of small cones along the spine (iguana crest / crocodile scutes)
            top = y0 + g * fl * .95 - .3 * np.maximum(-xs - hb, 0) * (y0 / max(tl, .1)) * 1.2
            h = (P.crest if P.crest > 0 else .03) * np.where(xs > -hb, 1, .6)
            dx = q[:, 0] - xs
            r = np.sqrt(dx * dx + q[:, 2] ** 2)
            cone_d = np.maximum((r * h / .022 + (q[:, 1] - top) * .022 / .022) / np.sqrt(1 + (h / .022) ** 2) - h / np.sqrt(1 + (h / .022) ** 2),
                                top - .02 - q[:, 1])
            if P.scutes:
                qq = mirror_z(p)
                rr = np.sqrt(dx * dx + (qq[:, 2] - g * .45) ** 2)
                cone_d = np.minimum(cone_d, np.maximum(rr - .018, np.abs(q[:, 1] - top + .01) - .02))
            return cone_d * .7
        parts.append(Part(crest, darker(col, .8), k=.01, spec=.4, rough=.45))
    if P.frill > 0:
        fc = H + np.array([-hr * 1.1, 0, 0])
        parts.append(Part(lambda p: np.maximum(S.sphere(p, fc, P.frill), np.abs(p[:, 0] - fc[0] + (p[:, 1] - fc[1]) * .3) - .012) - .004,
                          (220, 120, 60), k=.02, spec=.4, rough=.4))
    if P.dewlap > 0:
        parts.append(Part(lambda p: np.maximum(S.sphere(p, H + np.array([-hr * .3, -hr * .9, 0]), P.dewlap), np.abs(p[:, 2]) - .012),
                          lighter(col, .2), k=.02, spec=.4, rough=.4))
    if P.horns > 0:
        parts.append(Part(lambda p: rcone(mirror_z(p), H + np.array([-hr * .6, hr * .5, hr * .5]), H + np.array([-hr * 1.4, hr * .8 + P.horns, hr * .8]),
                                          .02, .004), (200, 180, 140), k=.01, spec=.4, rough=.4))
    if P.casque > 0:
        parts.append(Part(lambda p: rcone(p, H + np.array([hr * .3, hr * .4, 0]), H + np.array([-hr * 1.2, hr * .6 + P.casque, 0]), hr * .6, hr * .3),
                          col, k=.03, spec=.45, rough=.4))
    if P.teeth:
        def teeth(p):
            q = mirror_z(p)
            x0, x1 = H[0], H[0] + hr * .5 + sn
            xs = np.clip(np.round((q[:, 0] - x0) / .04) * .04 + x0, x0, x1)
            ty = H[1] - hr * .45
            zz = hr * .5 * (1 - .4 * (xs - x0) / max(x1 - x0, 1e-3))
            dd = np.sqrt((q[:, 0] - xs) ** 2 + (q[:, 2] - zz) ** 2)
            return np.maximum(dd - .012 * (1 - np.clip((ty - q[:, 1]) / .03, 0, 1)), np.abs(q[:, 1] - ty + .012) - .016)
        parts.append(Part(teeth, (245, 240, 225), spec=.5, rough=.3))
    ec = H + np.array([hr * .25, hr * .5, hr * .62])
    parts += eyes(tuple(ec), hr * .36 * P.eye, (.3, .45, .85), pupil=.6, sclera=(235, 205, 80) if P.skin == "scales" else (250, 250, 245))
    return parts


@family("lizard", aspect=lambda Pm: _lizard_aspect(Pm), **LIZ_DEFAULTS)
def f_lizard(P, col, inst=None, _aspect_only=False):
    pz = pose_of(inst)
    deg = {"jump": 22, "upright": 55, "rear": 40, "howl": 25, "graze": -12}.get(pz, 0)
    parts = pitch_parts(_lizard_raw(P, col), deg)
    parts, asp = fit(parts, key=("lizard", hashable(dict(P)), deg))
    return asp if _aspect_only else parts


_lizard_aspect = make_aspect("lizard")


# =====================================================================================================
# TURTLE
# =====================================================================================================
TURTLE_DEFAULTS = dict(
    dome=.6,          # shell height / length
    shell_len=.5,     # shell half-length
    flippers=0,       # sea turtle
    neck=.1,
    head=.09,
    leg=.08,
    shell_col=None,   # shell colour (default: the body colour)
    skin_col=(120, 135, 90),
    pat=("patches", None, .9),   # shell scute pattern (colour2 None = darker shell)
    beak=0,           # snapping-turtle hooked beak
    spikes=0,         # alligator snapping turtle ridges
    eye=1.0,
)


def _turtle_raw(P, col):
    shellc = tuple(P.shell_col) if P.shell_col else tuple(col or (120, 100, 60))
    skin = tuple(P.skin_col)
    if col is not None and P.shell_col is None:
        skin = mix(skin, col, .25)
    sl = P.shell_len
    sh = sl * P.dome * 1.2
    lift = P.leg * .7 if not P.flippers else .05
    sw = sl * .85

    def shell(p):
        q = p - V(0, lift, 0)
        d = S.ellipsoid(q, V(0, 0, 0), V(sl, sh, sw))
        return np.maximum(d, -q[:, 1])

    def rim(p):
        q = p - V(0, lift, 0)
        return S.ellipsoid(q, V(0, .01, 0), V(sl * 1.04, .035, sw * 1.04))
    pat = P.pat
    if pat and pat[1] is None:
        pat = (pat[0], darker(shellc, .6), pat[2])
    parts = [Part(shell, shellc, spec=.55, rough=.3, pat=pat),
             Part(rim, darker(shellc, .8), k=.015, spec=.5, rough=.35)]
    H = np.array([sl + P.neck + P.head * .5, lift + sh * .25 + (.0 if P.flippers else .04), 0])

    def skin_fn(p):
        d = rcone(p, (sl * .7, lift + .02, 0), H, P.head * .75, P.head * .8)
        d = S.smin(d, S.ellipsoid(p, H, V(P.head * 1.25, P.head * .9, P.head * .9)), .03)
        q = mirror_z(p)
        if P.flippers:
            fr = flat_fin(q, [(0, 0), (-.08, .06), (-.3, .34), (-.22, .36), (.04, .08)], .014, c=(sl * .55, lift + .03, sw * .6), plane="xz",
                          round_=.01)
            bk = flat_fin(q, [(0, 0), (-.05, .03), (-.14, .14), (-.08, .16), (.03, .04)], .012, c=(-sl * .65, lift + .02, sw * .55), plane="xz",
                          round_=.01)
            d = np.minimum(d, np.minimum(fr, bk))
        else:
            for lx in (sl * .55, -sl * .55):
                d = np.minimum(d, rcone(q, (lx, lift + .03, sw * .6), (lx + .01, .03, sw * .72), P.leg * .45, P.leg * .45))
        d = np.minimum(d, rcone(p, (-sl * .9, lift + .03, 0), (-sl - .08, lift - .01, 0), .03, .01))
        return d
    parts.append(Part(skin_fn, skin, k=.0, spec=.35, rough=.5, tex="pores"))
    if P.beak:
        parts.append(Part(lambda p: rcone(p, H + np.array([P.head * 1.0, 0, 0]), H + np.array([P.head * 1.45, -P.head * .5, 0]), P.head * .35, .008),
                          darker(skin, .7), k=.02, spec=.4, rough=.4))
    parts += eyes(tuple(H + np.array([P.head * .55, P.head * .35, P.head * .6])), P.head * .3 * P.eye, (.5, .25, .83), pupil=.75)
    return parts


@family("turtle", aspect=lambda Pm: _turtle_aspect(Pm), **TURTLE_DEFAULTS)
def f_turtle(P, col, inst=None, _aspect_only=False):
    pz = pose_of(inst)
    if pz == "swim" and not P.flippers:
        P = _PB(dict(P, flippers=1))   # rule: a swimming turtle paddles with flippers
    floor = None
    parts, asp = fit(_turtle_raw(P, col), key=("turtle", hashable(dict(P))))
    return asp if _aspect_only else parts


_turtle_aspect = make_aspect("turtle")


# =====================================================================================================
# FROG
# =====================================================================================================
FROG_DEFAULTS = dict(
    warts=0,          # toad skin
    color2=None,      # belly / throat
    pat=None,
    eye_col=(230, 180, 40),   # iris ring
    toe_pads=0,       # tree frog sticky toes
    plump=1.0,
    eye=1.0,
)


def _frog_raw(P, col):
    col = tuple(col or (90, 160, 60))
    belly = tuple(P.color2) if P.color2 else lighter(col, .55)
    pl = P.plump

    def body(p):
        d = S.ellipsoid(rotz(p, (0, .24, 0), .3), V(0, .24, 0), V(.3 * pl, .17 * pl, .22 * pl))
        d = S.smin(d, S.ellipsoid(p, V(.2, .36, 0), V(.19, .13, .2)), .08)                      # head (wide)
        q = mirror_z(p)
        # hind legs folded flat along the sides: thigh forward, shin back, foot forward on the ground
        d = S.smin(d, chain(q, [(-.14, .18, .15), (.06, .11, .27), (-.17, .05, .28)], [.09, .06, .04]), .04)
        d = S.smin(d, chain(q, [(.16, .22, .13), (.22, .1, .17), (.24, .03, .18)], [.045, .036, .032]), .03)   # front legs
        d = S.smin(d, S.sphere(q, V(.24, .46, .12), .08), .04)                                   # eye bumps
        return d

    def belly_fn(p):
        return np.maximum(body(p) - .003, S.ellipsoid(p, V(.22, .2, 0), V(.22, .13, .19)))

    def feet(p):
        q = mirror_z(p)
        d = None
        for f, s in (((-.17, .02, .29), 1.0), ((.24, .02, .19), .7)):
            f = np.array(f)
            for a in (-.5, 0, .5):
                tip = f + np.array([np.cos(a) * .1 * s, 0, np.sin(a) * .08 * s + .02])
                e = S.capsule(q, f, tip, .014)
                if P.toe_pads:
                    e = np.minimum(e, S.sphere(q, tip, .022))
                d = e if d is None else np.minimum(d, e)
        return d
    tex = "speckle" if P.warts else None
    parts = [Part(body, col, spec=.75 if not P.warts else .3, rough=.15 if not P.warts else .6, tex=tex, pat=P.pat),
             Part(belly_fn, belly, spec=.6, rough=.25),
             Part(feet, col, k=.02, spec=.6, rough=.25)]
    if P.warts:
        def warts(p):
            q = p * 18
            f = np.floor(q)
            r = q - f - .5
            return np.maximum(body(p) - .002, (S.length(r) - .22) / 18)
        parts.append(Part(warts, darker(col, .75), k=0, spec=.3, rough=.6))
    # mouth: long smile line
    def mouth(p):
        q = mirror_z(p)
        return np.maximum(body(p) - .003, S.capsule(q, (.39, .32, .0), (.2, .3, .19), .008))
    parts.append(Part(mouth, darker(col, .45), spec=.3, rough=.5))
    parts += eyes((.26, .51, .12), .075 * P.eye, (.25, .45, .85), pupil=.62, sclera=tuple(P.eye_col))
    return parts


@family("frog", aspect=lambda Pm: _frog_aspect(Pm), **FROG_DEFAULTS)
def f_frog(P, col, inst=None, _aspect_only=False):
    deg = {"jump": 32, "swim": -8}.get(pose_of(inst), 0)
    parts, asp = fit(pitch_parts(_frog_raw(P, col), deg), key=("frog", hashable(dict(P)), deg))
    return asp if _aspect_only else parts


_frog_aspect = make_aspect("frog")


# =====================================================================================================
# DINOSAUR (and other extinct reptiles)
# =====================================================================================================
DINO_DEFAULTS = dict(
    kind="theropod",  # theropod | sauropod | ceratopsian | stegosaur | ankylosaur | hadrosaur | pterosaur | plesiosaur
    head=1.0,
    neck=1.0,
    tail=1.0,
    leg=1.0,
    color2=None,
    plate_col=(200, 110, 60),
    pat=None,
    horns=1.0,
    eye=1.0,
    feathers=0,
)


def _dino_raw(P, col):
    col = tuple(col or (110, 140, 80))
    belly = tuple(P.color2) if P.color2 else lighter(col, .4)
    k = P.kind
    parts = []
    extra = []
    eye_at = None
    if k in ("theropod", "hadrosaur"):
        hip = np.array([0, .62 * P.leg, 0])
        hd = .2 * P.head if k == "theropod" else .12 * P.head
        H = hip + np.array([.48, .32, 0])
        tl = .8 * P.tail

        def body(p):
            d = S.ellipsoid(rotz(p, hip + [.15, .08, 0], .35), hip + V(.15, .08, 0), V(.34, .21, .19))
            d = S.smin(d, rcone(p, hip + [.3, .2, 0], H - [.05, .03, 0], .14, hd * .7), .07)
            d = S.smin(d, S.ellipsoid(p, H + [hd * .6, 0, 0], V(hd * 1.6, hd * .85, hd * .8)), .05)
            d = S.smin(d, chain(p, [hip + [-.12, .02, 0], hip + [-.12 - tl * .5, -.05, 0], hip + [-.12 - tl, -.12, .05]], [.15, .07, .012]), .06)
            q = mirror_z(p)
            # big hind legs: thigh, shin, foot
            d = S.smin(d, chain(q, [hip + [.05, -.02, .12], hip + [.12, -.32 * P.leg, .14], hip + [.02, -.55 * P.leg, .14],
                                    np.array([hip[0] + .02, .03, .14])], [.1, .07, .045, .04]), .04)
            d = np.minimum(d, S.ellipsoid(q, V(hip[0] + .09, .03, .14), V(.1, .03, .05)))
            # small arms
            arm = .1 if k == "theropod" else .18
            d = S.smin(d, chain(q, [hip + [.34, .1, .1], hip + [.38 + arm * .3, .0, .14], hip + [.42 + arm * .5, .02, .12]], [.035, .025, .02]), .02)
            return d
        eye_at = (H + np.array([hd * .55, hd * .45, hd * .6]), hd * .3)
        belly_c = (hip + np.array([.25, -.12, 0]), (.3, .14, .25))
        if k == "theropod":
            extra.append(Part(lambda p: np.maximum(S.ellipsoid(p, H + [hd * .75, -hd * .3, 0], V(hd * 1.25, hd * .12, hd * .85)) - .002,
                                                   -S.ellipsoid(p, H + [hd * .75, -hd * .3, 0], V(hd * 1.1, hd * .5, hd * .6))) * 1,
                              (245, 240, 225), spec=.5, rough=.3))
        else:
            extra.append(Part(lambda p: S.ellipsoid(p, H + [hd * 1.9, -hd * .2, 0], V(hd * .7, hd * .3, hd * .6)), lighter(col, .3), k=.02,
                              spec=.4, rough=.4))
            extra.append(Part(lambda p: rcone(p, H + [0, hd * .6, 0], H + [-hd * 1.5, hd * 1.6, 0], hd * .5, hd * .2), P.plate_col, k=.03,
                              spec=.4, rough=.4))
    elif k == "pterosaur":
        B = np.array([0, .45, 0])
        hd = .07 * P.head

        def body(p):
            d = S.ellipsoid(p, B, V(.14, .08, .08))
            d = S.smin(d, rcone(p, B + [.1, .04, 0], B + [.2, .1, 0], .05, .04), .03)
            d = S.smin(d, S.sphere(p, B + [.24, .12, 0], hd), .03)
            q = mirror_z(p)
            wing = flat_fin(q, [(0, 0), (.05, .05), (.02, .7), (-.08, .68), (-.18, .05)], .012, c=B + [0, .03, 0], plane="xz", round_=.008)
            d = np.minimum(d, wing)
            return d
        extra.append(Part(lambda p: rcone(p, B + [.28, .12, 0], B + [.5, .09, 0], .028, .006), (220, 190, 120), k=.02, spec=.5, rough=.3))
        extra.append(Part(lambda p: rcone(p, B + [.2, .15, 0], B + [.05, .24, 0], .03, .008), (210, 90, 60), k=.02, spec=.4, rough=.4))
        eye_at = (B + np.array([.27, .14, .04]), .022)
        belly_c = (B - np.array([0, .06, 0]), (.12, .04, .1))
    elif k == "plesiosaur":
        B = np.array([0, .2, 0])

        def body(p):
            d = S.ellipsoid(p, B, V(.3, .14, .2))
            d = S.smin(d, chain(p, [B + [.22, .05, 0], B + [.45, .3, 0], B + [.55, .6, 0], B + [.68, .72, 0]], [.08, .055, .045, .04]), .05)
            d = S.smin(d, S.ellipsoid(p, B + [.74, .73, 0], V(.08, .045, .05)), .03)
            d = S.smin(d, rcone(p, B + [-.25, 0, 0], B + [-.55, -.05, 0], .08, .01), .04)
            q = mirror_z(p)
            for x, s in ((.15, 1), (-.18, .8)):
                d = np.minimum(d, flat_fin(q, [(0, 0), (-.1 * s, .03), (-.3 * s, .3 * s), (-.2 * s, .32 * s), (.05, .05)], .015,
                                           c=B + [x, -.06, .15], plane="xz", round_=.01))
            return d
        eye_at = (B + np.array([.77, .76, .03]), .02)
        belly_c = (B - np.array([0, .1, 0]), (.32, .08, .25))
    else:
        # quadrupeds: sauropod, ceratopsian, stegosaur, ankylosaur
        lg = {"sauropod": .45, "ceratopsian": .25, "stegosaur": .28, "ankylosaur": .16}.get(k, .3) * P.leg
        bl = {"sauropod": .42, "ceratopsian": .38, "stegosaur": .4, "ankylosaur": .4}.get(k, .4)
        bh = {"sauropod": .25, "ceratopsian": .22, "stegosaur": .24, "ankylosaur": .16}.get(k, .2)
        bw = bh * (1.0 if k != "ankylosaur" else 1.6)
        B = np.array([0, lg + bh * .8, 0])
        if k == "sauropod":
            nk = [B + [bl * .7, bh * .3, 0], B + [bl + .2, bh + .25, 0], B + [bl + .3, bh + .65 * P.neck, 0]]
            hd = .07 * P.head
            H = nk[-1] + np.array([.06, .02, 0])
        elif k == "stegosaur":
            nk = [B + [bl * .8, -bh * .1, 0], B + [bl + .08, -bh * .3, 0]]
            hd = .07 * P.head
            H = nk[-1] + np.array([.08, -.02, 0])
        else:
            nk = [B + [bl * .8, 0, 0], B + [bl + .05, .02, 0]]
            hd = .13 * P.head if k == "ceratopsian" else .09
            H = nk[-1] + np.array([hd * .8, 0, 0])
        tl = {"sauropod": .9, "stegosaur": .55, "ankylosaur": .45}.get(k, .4) * P.tail

        def body(p):
            d = S.ellipsoid(p, B, V(bl, bh, bw))
            d = S.smin(d, chain(p, nk, list(np.linspace(bh * .55, hd * .6, len(nk)))), .06)
            d = S.smin(d, S.ellipsoid(p, H, V(hd * 1.4, hd * .85, hd * .8)), .04)
            d = S.smin(d, chain(p, [B + [-bl * .8, 0, 0], B + [-bl - tl * .5, -bh * .3, .02], B + [-bl - tl, -bh * .6 + (.1 if k == "sauropod" else 0), .08]],
                                [bh * .55, bh * .3, .015]), .06)
            q = mirror_z(p)
            for lx in (bl * .6, -bl * .6):
                d = S.smin(d, rcone(q, (lx, B[1] - bh * .3, bw * .55), (lx, .0, bw * .6), bh * .32, bh * .28), .05)
            return np.maximum(d, -p[:, 1])
        eye_at = (H + np.array([hd * .5, hd * .4, hd * .6]), hd * .3)
        belly_c = (B - np.array([0, bh * .75, 0]), (bl * .9, bh * .35, bw * 1.1))
        trunk_only = lambda p: S.ellipsoid(p, B, V(bl * 1.02, bh * 1.02, bw * 1.02))
        if k == "ceratopsian":
            fr = H + np.array([-hd * .9, hd * .5, 0])
            extra.append(Part(lambda p: np.maximum(S.sphere(p, fr, hd * 1.6 * P.horns ** .3), np.abs((p[:, 0] - fr[0]) + (p[:, 1] - fr[1]) * .6) - .02) - .005,
                              P.plate_col, k=.02, spec=.4, rough=.45))
            extra.append(Part(lambda p: np.minimum(rcone(mirror_z(p), H + [hd * .2, hd * .6, hd * .45], H + [hd * 1.3, hd * 1.6 * P.horns, hd * .55], hd * .18, .006),
                                                   rcone(p, H + [hd * 1.2, hd * .2, 0], H + [hd * 1.6, hd * .9, 0], hd * .15, .006)),
                              (240, 230, 200), spec=.5, rough=.3))
        elif k == "stegosaur":
            def plates(p):
                d = None
                for i, x in enumerate(np.linspace(-bl - tl * .3, bl * .7, 7)):
                    t_ = 1 - abs((x + bl * .1) / (bl * 1.2))
                    yb = B[1] + bh * (1 - (x / bl) ** 2) ** .5 * .95 if abs(x) < bl else B[1] - bh * .1
                    h = .06 + .14 * max(t_, .1)
                    e = flat_fin(p, [(-h * .45, 0), (0, h), (h * .45, 0)], .012, c=(x, yb - .02, (-.03 if i % 2 else .03)), round_=.008)
                    d = e if d is None else np.minimum(d, e)
                return d
            extra.append(Part(plates, P.plate_col, k=.01, spec=.4, rough=.45))
            tipx = -bl - tl
            extra.append(Part(lambda p: np.minimum.reduce([rcone(mirror_z(p), (tipx + dx, B[1] - bh * .55, .02), (tipx + dx - .05, B[1] - bh * .3, .1), .015, .004)
                                                           for dx in (.02, .09)]), (235, 225, 195), spec=.5, rough=.3))
        elif k == "ankylosaur":
            def armor(p):
                q = p * 14
                f = np.floor(q)
                r = q - f - .5
                return np.maximum(S.ellipsoid(p, B + [0, .02, 0], V(bl * 1.02, bh * 1.05, bw * 1.02)), (S.length(r) - .5) / 14 * .9 + .004)
            extra.append(Part(armor, darker(col, .75), k=.0, spec=.35, rough=.6))
            extra.append(Part(lambda p: S.ellipsoid(p, B + [-bl - tl - .02, -bh * .55, .08], V(.07, .05, .07)), darker(col, .7), k=.03, spec=.4,
                              rough=.5))
    parts = [Part(body, col, spec=.35, rough=.55, tex="pores", pat=P.pat)]

    bc = belly_c

    def belly_fn(p):
        d = np.maximum(body(p) - .003, S.ellipsoid(p, bc[0], V(*bc[1])))
        if k in ("sauropod", "ceratopsian", "stegosaur", "ankylosaur"):
            d = np.maximum(d, trunk_only(p) - .01)
        return d
    if k not in ("pterosaur",):
        parts.append(Part(belly_fn, belly, spec=.3, rough=.6))
    parts += extra
    c, r = eye_at
    parts += eyes(tuple(c), r * P.eye, (.5, .3, .8), pupil=.62, sclera=(240, 215, 90))
    return parts


@family("dinosaur", aspect=lambda Pm: _dino_aspect(Pm), **DINO_DEFAULTS)
def f_dinosaur(P, col, inst=None, _aspect_only=False):
    parts, asp = fit(_dino_raw(P, col), key=("dinosaur", hashable(dict(P))))
    return asp if _aspect_only else parts


_dino_aspect = make_aspect("dinosaur")


# ---------------- taxonomy ----------------
R = dict(animal=True, flying=False)
taxon("reptile.n.01", "diapsid.n.01", family="lizard", **R, setting="desert", height=.3, color=(110, 140, 70))
taxon("synapsid.n.01", "therapsid.n.01", "pelycosaur.n.01", family="lizard", body=.6, girth=.14, leg=.18, height=1.0, color=(140, 110, 80))
taxon("dimetrodon.n.01", "edaphosaurus.n.01", crest=.25, color=(150, 100, 70))
# snakes
taxon("snake.n.01", family="snake", **R, setting="field", height=.5, color=(100, 140, 60), color2=(220, 220, 160))
taxon("constrictor.n.01", "boa.n.02", "python.n.01", thick=.09, color=(150, 120, 70), pat=("patches", (80, 60, 35), 1.0), height=.8)
taxon("python.n.01", color=(190, 160, 90), pat=("patches", (90, 65, 35), 1.1))
taxon("anaconda.n.01", color=(100, 110, 60), pat=("spots", (35, 35, 25), 1.4), thick=.1)
taxon("boa_constrictor.n.01", color=(170, 140, 110), pat=("patches", (110, 55, 40), 1.0))
taxon("amethystine_python.n.01", color=(170, 150, 110), pat=("patches", (95, 80, 60), 1.4))
taxon("reticulated_python.n.01", color=(200, 170, 90), pat=("patches", (50, 40, 30), 1.4))
taxon("rock_python.n.01", "indian_python.n.01", color=(160, 130, 80), pat=("patches", (80, 60, 40), 1.1))
taxon("viper.n.01", "pit_viper.n.01", color=(150, 120, 80), pat=("patches", (80, 55, 35), 1.3), head=1.25)
taxon("rattlesnake.n.01", rattle=1, color=(185, 160, 110), pat=("patches", (100, 75, 45), 1.2), head=1.25)
taxon("elapid.n.01", color=(40, 40, 40))
taxon("cobra.n.01", pose="raised", hood=1.0, color=(145, 115, 70), color2=(225, 205, 150), pat=None, thick=.07)
taxon("coral_snake.n.01", "coral_snake.n.02", color=(220, 40, 30), pat=("bands", (25, 25, 25), 1.3), pose="slither")
taxon("mamba.n.01", "green_snake.n.01", "green_snake.n.02", color=(70, 170, 70), pat=None, thick=.06)
taxon("colubrid_snake.n.01", pose="slither", thick=.06)
taxon("garter_snake.n.01", "ribbon_snake.n.01", "lined_snake.n.01", color=(50, 60, 45), pat=("stripes", (230, 210, 90), .7), pose="slither")
taxon("king_snake.n.01", "milk_snake.n.01", color=(210, 50, 40), pat=("bands", (245, 240, 220), 1.4))
taxon("water_snake.n.01", "sea_snake.n.01", color=(70, 80, 90), pat=("bands", (200, 200, 190), 1.2), setting="water")
taxon("blind_snake.n.01", "caecilian.n.01", "legless_lizard.n.01", "worm_lizard.n.01", family="snake", pose="slither", thick=.05, color=(170, 130, 110), pat=None,
      head=.8, eye=.6)
# lizards
taxon("saurian.n.01", "lizard.n.01", family="lizard", height=.15, setting="desert", color=(120, 160, 70))
taxon("gecko.n.01", toe_pads=1, color=(130, 190, 90), pat=("spots", (220, 120, 50), 1.6), head=.13, eye=1.4, height=.08)
taxon("iguanid.n.01", "common_iguana.n.01", crest=.06, dewlap=.07, color=(90, 160, 80), body=.55, height=.4)
taxon("marine_iguana.n.01", color=(50, 50, 50), setting="beach")
taxon("horned_lizard.n.01", horns=.08, flat=.55, girth=.14, tail=.35, color=(190, 160, 110), pat=("spots", (120, 90, 60), 1.4))
taxon("agamid.n.01", color=(170, 140, 90))
taxon("frilled_lizard.n.01", frill=.2, color=(160, 120, 80))
taxon("moloch.n.03", horns=.06, crest=.04, color=(200, 140, 60))
taxon("monitor.n.07", "komodo_dragon.n.01", body=.7, girth=.13, head=.11, snout=.12, tail=.9, color=(115, 105, 85), height=.7,
      pat=("spots", (90, 85, 70), 1.6))
taxon("chameleon.n.03", "american_chameleon.n.01", tail_curl=1.0, casque=.08, color=(110, 190, 70), crest=.03, eye=1.4, height=.25,
      setting="forest", flat=1.2)
taxon("skink.n.01", "lacertid_lizard.n.01", "teiid_lizard.n.01", color=(130, 120, 90), pat=("stripes", (80, 70, 50), 1.5), leg=.09)
taxon("venomous_lizard.n.01", "gila_monster.n.01", color=(230, 140, 80), pat=("patches", (40, 30, 30), 1.3), girth=.13)
taxon("basilisk.n.03", crest=.12, color=(90, 160, 70))
taxon("tuatara.n.01", crest=.05, color=(110, 115, 90))
# crocodilians
taxon("crocodilian_reptile.n.01", "crocodile.n.01", "alligator.n.02", family="lizard", body=.9, girth=.17, flat=.6, head=.14,
      snout=.4, leg=.1, tail=1.1, scutes=1, teeth=1, color=(85, 105, 60), color2=(190, 185, 140), setting="water", height=.6)
taxon("alligator.n.02", snout=.36, color=(55, 65, 45))
taxon("gavial.n.01", "false_gavial.n.01", snout=.6, color=(110, 115, 80))
taxon("caiman.n.01", snout=.32, color=(95, 100, 75))
# turtles
taxon("anapsid.n.01", "chelonian.n.01", "turtle.n.02", family="turtle", **R, height=.3, setting="field", color=(120, 100, 60))
taxon("tortoise.n.01", dome=.85, color=(140, 110, 65), skin_col=(150, 135, 105), leg=.1, height=.5)
taxon("giant_tortoise.n.01", height=1.0, dome=.75)
taxon("sea_turtle.n.01", flippers=1, dome=.38, color=(110, 115, 70), skin_col=(120, 140, 110), neck=.06, setting="underwater", height=1.0)
taxon("leatherback_turtle.n.01", color=(50, 55, 60), pat=("spots", (200, 200, 200), 2.0))
taxon("snapping_turtle.n.01", "alligator_snapping_turtle.n.01", "common_snapping_turtle.n.01", beak=1, dome=.45, color=(80, 75, 55), pat=None, head=.12)
taxon("box_turtle.n.01", "painted_turtle.n.01", "slider.n.03", "terrapin.n.01", "cooter.n.01", dome=.6, color=(70, 65, 40),
      pat=("patches", (220, 170, 60), .9), setting="water")
taxon("soft-shelled_turtle.n.01", dome=.3, pat=("spots", (90, 90, 70), 1.5), neck=.18)
# amphibians
taxon("amphibian.n.03", family="frog", **R, height=.1, setting="water", color=(90, 160, 60))
taxon("frog.n.01", family="frog")
taxon("true_toad.n.01", "toad", "spadefoot.n.01", "midwife_toad.n.01", "natterjack.n.01", warts=1, color=(140, 120, 80),
      color2=(215, 205, 170), plump=1.1, setting="field")
taxon("tree_frog.n.02", toe_pads=1, color=(90, 200, 70), eye_col=(225, 45, 35), color2=(240, 240, 220), setting="forest")
like("poison dart frog", "frog.n.01", color=(40, 120, 230), pat=("spots", (20, 20, 25), 1.6), height=.03, setting="forest")
taxon("bullfrog.n.01", color=(80, 110, 50), color2=(230, 225, 170), plump=1.15, height=.15)
taxon("fire-bellied_toad.n.01", color=(60, 80, 50), color2=(240, 110, 30), warts=1)
taxon("salamander.n.01", "urodele.n.01", "newt.n.01", "caecilian.n.01", family="lizard", skin="smooth", head=.12, snout=.02, leg=.09,
      girth=.1, flat=.8, tail=.6, color=(40, 40, 45), pat=("spots", (245, 200, 40), 1.6), color2=(200, 180, 140), setting="forest")
taxon("newt.n.01", "eft.n.01", "red_eft.n.01", color=(230, 110, 40), pat=("spots", (40, 30, 25), 2.2))
taxon("mud_puppy.n.01", "axolotl.n.01", "ambystomid.n.01", color=(240, 175, 180), pat=None, head=.14, eye=1.1)
taxon("caecilian.n.01", family="snake", pose="slither", thick=.05, color=(90, 80, 90), pat=("bands", (70, 60, 70), 2.5))
taxon("labyrinthodont.n.01", "ichyostega.n.01", family="lizard", skin="smooth", body=.7, girth=.15, head=.16, snout=.05, height=1.0)
# extinct reptiles
taxon("archosaur.n.01", "dinosaur.n.01", family="dinosaur", **R, kind="theropod", setting="field", height=3.0, color=(110, 140, 80))
taxon("saurischian.n.01", "theropod.n.01", kind="theropod")
taxon("tyrannosaur.n.01", height=4.5, color=(105, 120, 80), head=1.15)
taxon("maniraptor.n.01", "velociraptor.n.01", "deinonychus.n.01", "oviraptorid.n.01", "compsognathus.n.01", "eoraptor.n.01", height=1.0,
      head=.8, color=(150, 120, 80), pat=("stripes", (100, 80, 55), 1.4))
taxon("ornithomimid.n.01", height=2.0, head=.7, color=(170, 150, 110))
taxon("sauropod.n.01", "apatosaur.n.01", "barosaur.n.01", "diplodocus.n.01", "titanosaur.n.01", "argentinosaur.n.01",
      "ground-shaker.n.01", kind="sauropod", height=8.0, color=(120, 130, 120), color2=(170, 170, 150))
taxon("ornithischian.n.01", kind="hadrosaur", color=(120, 135, 90))
taxon("ornithopod.n.01", "iguanodon.n.01", kind="hadrosaur", plate_col=(120, 135, 90))
taxon("hadrosaur.n.01", "corythosaur.n.01", "anatotitan.n.01", "edmontosaurus.n.01", "trachodon.n.01", kind="hadrosaur", height=4.0,
      color=(130, 140, 90), plate_col=(200, 110, 60))
taxon("ceratopsian.n.01", "triceratops.n.01", "styracosaur.n.01", "protoceratops.n.01", kind="ceratopsian", height=2.5, color=(140, 120, 90),
      plate_col=(190, 120, 70))
taxon("protoceratops.n.01", "psittacosaur.n.01", horns=.4, height=.8)
taxon("stegosaur.n.01", "stegosaurus.n.01", kind="stegosaur", height=3.5, color=(110, 130, 80), plate_col=(200, 110, 60))
taxon("armored_dinosaur.n.01", "ankylosaur.n.01", "edmontonia.n.01", kind="ankylosaur", height=1.7, color=(140, 120, 80))
taxon("bone-headed_dinosaur.n.01", "pachycephalosaur.n.01", kind="hadrosaur", height=2.0)
taxon("pterosaur.n.01", "pterodactyl.n.01", kind="pterosaur", flying=True, setting="sky", height=1.0, color=(150, 120, 90))
taxon("plesiosaur.n.01", "ichthyosaur.n.01", "nothosaur.n.01", kind="plesiosaur", setting="underwater", height=3.0, color=(80, 100, 120),
      color2=(200, 205, 210))
like("t-rex", "tyrannosaur.n.01")
like("brontosaurus", "apatosaur.n.01")
like("komodo", "komodo_dragon.n.01")
like("axolotl", "mud_puppy.n.01", color=(245, 175, 185), height=.2)
like("alligator", "alligator.n.02")
like("turtle", "turtle.n.02")
like("frog", "frog.n.01")
like("snake", "snake.n.01")
like("lizard", "lizard.n.01")
like("brachiosaurus", "sauropod.n.01", neck=1.3, leg=1.2)
for w_, s_ in (("adder", "adder.n.03"), ("asp", "asp.n.02"), ("viper", "viper.n.01"), ("toad", "true_toad.n.01"),
               ("dinosaur", "dinosaur.n.01"), ("tortoise", "tortoise.n.01"), ("terrapin", "terrapin.n.01")):
    like(w_, s_)
