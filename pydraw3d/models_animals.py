"""Animal and people models: person, bird, horse, sheep, cow, elephant, bear, zebra, giraffe, teddy bear, dog, cat.
Toy / Pixar-like proportions: big heads, big glossy eyes, smooth unions. Local frame per MODELS.md (animals face +x)."""
import numpy as np
from pydraw3d.models import model, Part, V, darker
from pydraw3d import sdf as S

EYE_DARK = (22, 18, 18)
WHITE = (250, 250, 248)


# ---------------- helpers ----------------
def rcone(p, a, b, r1, r2):
    """tapered capsule from a (radius r1) to b (radius r2), exact SDF (iq's round cone)"""
    # rule (speed): stay in the points' float32, one einsum for the squared length (2x faster, same values)
    dt = p.dtype if p.dtype in (np.float32, np.float64) else np.float64
    a, b = np.asarray(a, dt), np.asarray(b, dt)
    ba = b - a
    l2 = float(ba @ ba)
    rr = r1 - r2
    a2 = l2 - rr * rr
    il2 = 1.0 / l2
    pa = p - a
    y = pa @ ba
    z = y - l2
    w = pa * l2 - y[:, None] * ba
    x2 = np.einsum("ij,ij->i", w, w)
    y2 = y * y * l2
    z2 = z * z * l2
    k = np.sign(rr) * rr * rr * x2
    d = (np.sqrt(np.maximum(x2 * (a2 * il2), 0)) + y * rr) * il2 - r1
    d = np.where(np.sign(y) * a2 * y2 < k, np.sqrt(x2 + y2) * il2 - r1, d)
    return np.where(np.sign(z) * a2 * z2 > k, np.sqrt(x2 + z2) * il2 - r2, d)


def chain(p, pts, rs):
    """smooth tube through points with per-point radii"""
    d = None
    for i in range(len(pts) - 1):
        e = rcone(p, pts[i], pts[i + 1], rs[i], rs[i + 1])
        d = e if d is None else np.minimum(d, e)
    return d


def mirror_z(p):
    q = p.copy()
    q[:, 2] = np.abs(q[:, 2])
    return q


def mirror_x(p):
    q = p.copy()
    q[:, 0] = np.abs(q[:, 0])
    return q


def cone_x(p, base, r, h):
    """cone lying along +x: base centre `base`, pointing to +x"""
    q = p[:, [1, 0, 2]]
    return S.cone(q, V(base[1], base[0], base[2]), r, h) * .8


def eyes(c, r, n, iris=EYE_DARK, both=True, white=True, sclera=WHITE, pupil=.62):
    """big cartoon eyes: optional white ball, dark pupil pushed outward along n, glossy highlight. Mirrored in z
    when `both`. Returns Parts."""
    c, n = np.asarray(c, float), np.asarray(n, float)
    n = n / np.linalg.norm(n)
    up = np.array([0, 1, 0.])
    pc = c + n * r * (.5 if white else 0)
    pr = r * (pupil if white else 1.0)
    hc = pc + n * pr * .85 + up * pr * .35 + np.cross(up, n) * pr * .2
    hr = max(pr * .3, .009)
    M = mirror_z if both else (lambda p: p)
    parts = []
    if white:
        parts.append(Part(lambda p: S.sphere(M(p), c, r), sclera, spec=.8, rough=.1))
    parts.append(Part(lambda p: S.sphere(M(p), pc, pr), iris, spec=1.0, rough=.05))
    parts.append(Part(lambda p: S.sphere(M(p), hc, hr), (255, 255, 255), spec=1.0, rough=.05))
    return parts


def xform(parts, scale, shift):
    """uniformly scale a whole model about the ground origin and shift it (keeps the SDF exact)"""
    sh = np.asarray(shift, float)
    for pt in parts:
        pt.fn = (lambda f: (lambda p: f((p - sh) / scale) * scale))(pt.fn)
    return parts


def stripes_on(body, f, coord, width=.42, lift=.003):
    """colour bands painted on `body`: a thin shell over body where |sin(f*coord)| < width"""
    def fn(p):
        s = (width - np.abs(np.sin(f * coord(p)))) / f
        return np.maximum(body(p) - lift, -s * .8)
    return fn


def voronoi_edge(p, scale, seed=3):
    """F2-F1 of a jittered 3D grid (in units of 1/scale): small near cell borders"""
    q = p * scale
    f = np.floor(q).astype(np.int64)
    d1 = np.full(len(p), 9.0)
    d2 = np.full(len(p), 9.0)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                c = f + np.array([dx, dy, dz])
                jit = np.stack([S._hash(c[:, 0], c[:, 1], c[:, 2], seed + k) for k in range(3)], -1)
                d = S.length(c + .15 + .7 * jit - q)
                d2 = np.where(d < d1, d1, np.minimum(d2, d))
                d1 = np.minimum(d1, d)
    return (d2 - d1) / scale


def _on(name):
    import os
    ev = dict(kv.split("=") for kv in os.environ.get("PYDRAW_EXP", "").split(",") if "=" in kv)
    return ev.get(name, "1") != "0"


def legs4(p, xf, xb, zs, top, r_top, r_bot, bot=.06, knee=0.0):
    if _on("qrig3"):
        # rule (wave 13 figures, qrig3): the 3D quadruped legs get the same anatomy as the pixel rig - fore leg with the
        # elbow tucked back, knee (carpus) and a forward-sloping pastern; hind leg with the stifle forward, the HOCK
        # angled back and a straight cannon - instead of four straight posts. Feet stay where the hooves are.
        L = top - bot
        d = None
        for x, fore in ((xf, True), (xb, False)):
            if fore:
                pts = [(x, top), (x - .05 * L, top - .3 * L), (x - .02 * L, bot + .38 * L), (x - .015 * L, bot + .14 * L), (x, bot)]
                rs = [r_top, r_top * .9, r_bot * 1.12, r_bot * .92, r_bot]
            else:
                pts = [(x, top), (x + .08 * L, top - .32 * L), (x - .1 * L, bot + .4 * L), (x - .03 * L, bot + .14 * L), (x, bot)]
                rs = [r_top * 1.25, r_top * .95, r_bot * 1.12, r_bot * .92, r_bot]
            for z in (-zs, zs):
                e = chain(p, [(u, v, z) for u, v in pts], rs)
                d = e if d is None else np.minimum(d, e)
        return d
    d = None
    for x in (xf, xb):
        for z in (-zs, zs):
            e = chain(p, [(x, top, z), (x + knee, (top + bot) * .5, z), (x, bot, z)], [r_top, r_bot * 1.05, r_bot])
            d = e if d is None else np.minimum(d, e)
    return d


def hooves(xf, xb, zs, r, h=.045):
    return lambda p: np.minimum.reduce([S.cylinder(p, V(x, h, z), r, h, .012) for x in (xf, xb) for z in (-zs, zs)])


# ---------------- person ----------------
def m_person_v1(col, inst=None):   # superseded by models_person.py (wave 11, posable person)
    shirt = col or (60, 130, 210)
    word = getattr(inst, "word", "") or ""
    skin_tones = [(238, 196, 160), (205, 150, 110), (150, 100, 70), (245, 210, 180)]
    hair_tones = [(70, 45, 28), (35, 28, 24), (25, 22, 20), (175, 105, 50)]
    kidx = getattr(inst, "k", 0) or 0
    skin = skin_tones[kidx % len(skin_tones)]
    hair = hair_tones[kidx % len(hair_tones)]
    long_hair = word in ("woman", "girl", "lady", "mother", "bride", "princess", "women", "girls") or \
        (kidx % 2 == 1 and word not in ("man", "boy", "men", "boys"))
    pants = (50, 65, 105) if (shirt[2] < 150 or sum(shirt) > 600) else (55, 55, 62)
    shoes = (40, 34, 32)
    HY, HR = .875, .085          # head centre / radius (about 1/6 of the height: a stylised adult)

    def legs(p):
        q = mirror_x(p)
        return chain(q, [(.058, .49, 0), (.06, .27, -.005), (.06, .07, 0)], [.06, .05, .043])

    def hips(p):
        return S.rbox(p, V(0, .48, 0), (.105, .05, .062), .045)

    def torso(p):
        d = S.rbox(p, V(0, .625, 0), (.112, .12, .068), .055)
        d = S.smin(d, S.ellipsoid(p, V(0, .72, 0), V(.135, .05, .072)), .05)            # shoulders
        q = mirror_x(p)
        d = S.smin(d, rcone(q, (.125, .74, 0), (.148, .64, 0), .04, .036), .025)          # short sleeves
        return d

    def arms(p):
        q = mirror_x(p)
        d = chain(q, [(.148, .66, 0), (.16, .57, -.005), (.165, .46, -.012)], [.03, .028, .024])
        return np.minimum(d, S.ellipsoid(q, V(.166, .425, -.012), V(.026, .038, .024)))   # hand

    def head(p):
        d = S.sphere(p, V(0, HY, 0), HR)
        d = S.smin(d, S.ellipsoid(p, V(0, HY - .03, -.012), V(.062, .06, .065)), .03)    # jaw
        d = S.smin(d, S.capsule(p, (0, .75, 0), (0, .82, 0), .03), .02)                   # neck
        q = mirror_x(p)
        d = S.smin(d, S.ellipsoid(q, V(.078, HY - .005, .005), V(.012, .022, .014)), .01)  # ears
        return d

    def hair_fn(p):
        cap = S.ellipsoid(p, V(0, HY + .016, .008), V(HR + .01, HR + .012, HR + .012))
        q = p - V(0, HY, 0)
        # rule: hair is a cap over the head, cut by a fringe line at the front that rises at the temples
        fringe = .055 - 2.2 * np.maximum(np.abs(q[:, 0]) - .04, 0) + 8 * q[:, 0] ** 2 * (np.abs(q[:, 0]) < .04)
        cutp = -(q[:, 1] - np.where(q[:, 2] < -.01, fringe, -.045))
        d = np.maximum(cap, cutp)
        if long_hair:
            back = S.rbox(p, V(0, HY - .07, .025), (.092, .1, .07), .05)
            back = np.maximum(back, -p[:, 2] - .03)
            d = S.smin(d, back, .02)
        return d

    def shoe_fn(p):
        q = mirror_x(p)
        return S.ellipsoid(q, V(.062, .035, -.022), V(.045, .036, .07))

    def mouth(p):
        # rule: a smile is a short arc painted on the face (a thin shell over the head, inside an arc band)
        x, y = p[:, 0], p[:, 1] - (HY - .025)
        arc = np.abs(np.sqrt(x * x + y * y) - .024) - .0045
        arc = np.maximum(arc, y + .015)
        return np.maximum(head(p) - .0015, np.maximum(arc, p[:, 2] + .03))

    def belt(p):
        return S.rbox(p, V(0, .505, 0), (.108, .012, .066), .011)

    parts = [Part(legs, pants, spec=.1, rough=.8, tex="fur"),
             Part(hips, pants, k=.02, spec=.1, rough=.8),
             Part(belt, (60, 45, 35), spec=.5, rough=.3),
             Part(torso, shirt, k=.02, spec=.2, rough=.6),
             Part(arms, skin, k=.012, spec=.25, rough=.45),
             Part(head, skin, spec=.3, rough=.4),
             Part(hair_fn, hair, k=.008, spec=.4, rough=.35, tex="fur"),
             Part(shoe_fn, shoes, spec=.6, rough=.3),
             Part(mouth, (170, 70, 70), spec=.3, rough=.4),
             Part(lambda p: S.ellipsoid(p, V(0, HY - .008, -.086), V(.011, .016, .012)), skin, k=.008, spec=.3, rough=.4)]
    for x in (.028, -.028):
        parts += eyes((x, HY + .008, -.0815), .0125, (0, 0, -1), white=False, both=False)
    parts.append(Part(lambda p: S.capsule(mirror_x(p), (.015, HY + .033, -.083), (.038, HY + .036, -.078), .0045),
                      darker(hair, .9), spec=.2))   # eyebrows
    if getattr(inst, "pose", None) in ("sitting", "resting"):
        # rule: a sitting person drops the upper body onto the seat (local y=0 is the seat when on something, the
        # ground otherwise); thighs go forward, shins hang down from a seat or lie flat on the ground
        dy = -.43
        on_seat = getattr(inst, "bound", None) is not None
        knee_y, foot_y = (.05, -.36) if on_seat else (.07, .06)
        foot_z = -.25 if on_seat else -.42

        def legs_sit(p):
            q = mirror_x(p)
            return chain(q, [(.058, .07, 0), (.064, knee_y, -.24), (.064, foot_y + .05, foot_z)], [.06, .05, .043])

        def shoes_sit(p):
            q = mirror_x(p)
            if on_seat:
                return S.ellipsoid(q, V(.064, foot_y + .02, foot_z - .025), V(.045, .036, .07))
            return S.ellipsoid(q, V(.064, .08, foot_z - .03), V(.045, .07, .036))
        upper = parts[1:7] + parts[8:]
        xform(upper, 1.0, (0, dy, 0))
        parts[0].fn = legs_sit
        parts[7].fn = shoes_sit
    return parts


# ---------------- dog ----------------
@model("dog", "puppy", aspect=1.25)
def m_dog(col, inst=None):
    fur = col or (205, 145, 80)
    ear = darker(fur, .6)
    light = tuple(min(255, c * .3 + 180) for c in fur)

    def body(p):
        d = S.ellipsoid(p, V(-.05, .5, 0), V(.36, .17, .16))
        d = S.smin(d, S.sphere(p, V(.2, .55, 0), .16), .08)                          # chest
        d = S.smin(d, rcone(p, (.2, .6, 0), (.34, .76, 0), .12, .11), .06)            # neck
        d = S.smin(d, S.sphere(p, V(.38, .84, 0), .175), .06)                         # head (big)
        d = S.smin(d, legs4(p, .2, -.28, .085, .5, .065, .05), .06)
        d = S.smin(d, chain(p, [(-.38, .55, 0), (-.5, .68, 0), (-.54, .82, 0)], [.045, .035, .025]), .04)  # tail up
        return d

    def muzzle(p):
        return S.ellipsoid(p, V(.54, .78, 0), V(.13, .085, .09))

    def ears(p):
        q = mirror_z(p)
        return chain(q, [(.36, .96, .12), (.33, .86, .18), (.33, .74, .19)], [.04, .05, .035])

    def collar(p):
        return S.torus(rcone_frame(p), V(0, 0, 0), .115, .022)

    def rcone_frame(p):
        # frame of the neck: origin at neck mid, y along the neck axis
        c = V(.27, .68, 0)
        ax = V(.14, .16, 0) / np.linalg.norm([.14, .16])
        q = p - c
        y = q @ ax
        x = q[:, 0] * ax[1] - q[:, 1] * ax[0]
        return np.stack([x, y, q[:, 2]], -1)

    parts = [Part(body, fur, spec=.1, rough=.8, tex="fur"),
             Part(muzzle, light, k=.05, spec=.15, rough=.7, tex="fur"),
             Part(ears, ear, k=.02, spec=.1, rough=.8, tex="fur"),
             Part(collar, (210, 40, 45), spec=.7, rough=.2),
             Part(lambda p: S.ellipsoid(p, V(.665, .815, 0), V(.04, .032, .045)), (25, 20, 20), spec=.9, rough=.1),
             Part(lambda p: S.ellipsoid(p, V(.6, .72, 0), V(.05, .02, .035)), (220, 100, 110), spec=.5, rough=.3)]
    parts += eyes((.48, .9, .085), .038, (.6, .1, .8))
    return parts


# ---------------- cat ----------------
@model("cat", "kitten", aspect=.85)
def m_cat(col, inst=None):
    """a sitting cat in side profile, head turned to the camera (the most iconic cat pose)"""
    fur = col or (232, 150, 70)
    stripe = darker(fur, .7)
    light = tuple(min(255, c * .25 + 195) for c in fur)
    up = V(0, 1, 0)
    H = V(.1, .7, 0)
    fdir = V(.3, 0, -.95)
    fdir /= np.linalg.norm(fdir)
    side = np.cross(up, fdir)            # points to the cat's left as seen by the camera
    F = lambda a, b, c: H + fdir * a + side * b + up * c

    def body(p):
        d = S.ellipsoid(p, V(-.12, .2, 0), V(.22, .2, .17))                                 # haunches
        d = S.smin(d, rcone(p, (-.04, .28, 0), (.08, .5, 0), .16, .11), .08)                 # upright chest
        d = S.smin(d, rcone(p, (.08, .5, 0), (.1, .62, 0), .1, .09), .05)                    # neck
        d = S.smin(d, S.ellipsoid(p, H, V(.16, .145, .16)), .05)                             # head
        q = mirror_z(p)
        d = S.smin(d, rcone(q, (.12, .42, .065), (.15, .04, .06), .05, .038), .04)           # front legs
        d = S.smin(d, S.ellipsoid(q, V(.17, .03, .065), V(.05, .03, .04)), .02)              # front paws
        d = S.smin(d, S.ellipsoid(q, V(.0, .04, .12), V(.1, .04, .045)), .04)                # hind feet
        d = S.smin(d, chain(p, [(-.3, .1, 0), (-.34, .05, -.08), (-.2, .035, -.2), (0, .035, -.22), (.12, .04, -.17)],
                            [.04, .038, .036, .033, .03]), .03)                                # tail wrapped round the paws
        return d

    def ears(p):
        d = None
        for sgn in (-1, 1):
            a = F(-.01, .085 * sgn, .1)
            b = F(-.02, .12 * sgn, .21)
            e = rcone(p, a, b, .055, .008)
            d = e if d is None else np.minimum(d, e)
        return d

    def inner_ears(p):
        d = None
        for sgn in (-1, 1):
            e = rcone(p, F(.02, .085 * sgn, .11), F(.0, .115 * sgn, .19), .032, .006)
            d = e if d is None else np.minimum(d, e)
        return np.maximum(d, ears(p) - .002)

    def stripes(p):
        coord = lambda q: q[:, 0] * 1.0 + q[:, 1] * .25
        body_only = lambda q: np.maximum(body(q), np.maximum(q[:, 1] - .6, q[:, 0] - .02))
        return stripes_on(body_only, 22, coord, width=.45)(p)

    def muzzle(p):
        return np.minimum(S.sphere(p, F(.135, .03, -.045), .045), S.sphere(p, F(.135, -.03, -.045), .045))

    def chest_bib(p):
        return np.maximum(body(p) - .003, S.ellipsoid(p, V(.14, .44, -.06), V(.07, .12, .09)))

    parts = [Part(body, fur, spec=.1, rough=.8, tex="fur"),
             Part(stripes, stripe, spec=.1, rough=.8, tex="fur"),
             Part(chest_bib, light, spec=.1, rough=.8, tex="fur"),
             Part(muzzle, light, k=.02, spec=.1, rough=.8, tex="fur"),
             Part(ears, fur, k=.015, spec=.1, rough=.8, tex="fur"),
             Part(inner_ears, (235, 165, 165), spec=.1, rough=.8),
             Part(lambda p: S.ellipsoid(p, F(.165, 0, -.005), V(.02, .016, .02)), (225, 115, 130), spec=.6, rough=.2)]
    for sgn in (-1, 1):
        parts += eyes(F(.118, .062 * sgn, .035), .038, fdir, both=False, sclera=(150, 200, 70), pupil=.55)
    return parts


# ---------------- horse / zebra ----------------
def horse_parts(coat, mane, hoof, eye_r=.034, zebra=False):
    def body(p):
        d = S.ellipsoid(p, V(-.03, .6, 0), V(.36, .16, .14))
        d = S.smin(d, S.sphere(p, V(.22, .6, 0), .15), .1)                             # chest
        d = S.smin(d, S.sphere(p, V(-.27, .62, 0), .15), .1)                           # rump
        d = S.smin(d, rcone(p, (.27, .66, 0), (.42, .9, 0), .11, .075), .06)           # neck
        d = S.smin(d, rcone(p, (.44, .93, 0), (.6, .76, 0), .08, .052), .05)           # head
        d = S.smin(d, legs4(p, .24, -.28, .075, .58, .06, .036, knee=.012), .06)
        q = mirror_z(p)
        d = np.minimum(d, S.cone(q - V(0, 0, .035), V(.42, .97, 0), .025, .08) * .8)   # ears
        return d

    def mane_fn(p):
        q = p.copy()
        return chain(q, [(.24, .75, 0), (.34, .88, 0), (.43, 1.0, 0), (.5, .96, 0)], [.022, .035, .032, .025]) + \
            .006 * (S.noise3(p * 40) - .5)

    def tail_fn(p):
        if zebra:
            return np.minimum(chain(p, [(-.38, .68, 0), (-.46, .5, 0), (-.47, .36, 0)], [.022, .018, .014]),
                              S.ellipsoid(p, V(-.47, .33, 0), V(.03, .06, .03)))
        return chain(p, [(-.38, .7, 0), (-.47, .58, 0), (-.5, .42, 0), (-.48, .3, 0)], [.03, .05, .055, .035]) * .9 + \
            .008 * (S.noise3(p * 35) - .5)

    parts = [Part(body, coat, spec=.25 if not zebra else .1, rough=.55, tex="fur"),
             Part(mane_fn, mane, k=.01, spec=.2, rough=.6, tex="fur"),
             Part(tail_fn, mane, k=.02, spec=.2, rough=.6, tex="fur"),
             Part(hooves(.24, -.28, .075, .042), hoof, spec=.5, rough=.3),
             Part(lambda p: S.ellipsoid(p, V(.6, .76, 0), V(.06, .05, .055)), darker(coat, .55) if not zebra else (35, 32, 32),
                  k=.02, spec=.3, rough=.5)]
    parts += eyes((.5, .9, .056), eye_r, (.3, .2, .9), pupil=.7)
    return parts, body


@model("horse", "pony", "donkey", aspect=1.25)
def m_horse(col, inst=None):
    coat = col or (140, 84, 44)
    mane = (45, 32, 25) if sum(coat) > 150 else (90, 80, 75)
    parts, body = horse_parts(coat, mane, (40, 35, 32))
    # white blaze on the face
    parts.append(Part(lambda p: np.maximum(body(p) - .003, S.capsule(p, (.47, .92, 0), (.58, .8, 0), .02)), (240, 235, 225),
                      spec=.2, rough=.6))
    return parts


@model("zebra", aspect=1.25)
def m_zebra(col, inst=None):
    coat = (242, 240, 235)
    ink = (28, 26, 28) if not col or col == (240, 238, 232) else col
    parts, body = horse_parts(coat, ink, (30, 28, 28), zebra=True)

    def coord(p):
        x, y = p[:, 0], p[:, 1]
        leg = y < .45
        neck = (x > .28) & (y > .62)
        u = np.where(leg, y * 1.1, x + .3 * (y - .6))
        u = np.where(neck & ~leg, (y - .6) * .9 - (x - .28) * .4, u)
        return u
    parts.insert(1, Part(stripes_on(body, 42, coord, width=.5), ink, spec=.1, rough=.6, tex="fur"))
    return parts


# ---------------- giraffe ----------------
@model("giraffe", aspect=.85)
def m_giraffe(col, inst=None):
    patch = col or (190, 110, 45)
    cream = (245, 225, 180)

    def body(p):
        d = S.ellipsoid(p, V(-.1, .52, 0), V(.24, .12, .1))
        d = S.smin(d, S.sphere(p, V(.05, .54, 0), .11), .07)
        d = S.smin(d, rcone(p, (.08, .56, 0), (.26, .9, 0), .08, .042), .05)          # long neck
        d = S.smin(d, rcone(p, (.25, .93, 0), (.38, .89, 0), .055, .033), .03)         # head
        d = S.smin(d, legs4(p, .08, -.24, .06, .5, .042, .026), .04)
        return d

    def horns(p):
        q = mirror_z(p)
        return np.minimum(S.capsule(q, (.25, .95, .025), (.235, 1.02, .03), .012), S.sphere(q, V(.235, 1.02, .03), .02))

    def patches(p):
        e = voronoi_edge(p, 16)
        return np.maximum(body(p) - .003, (.012 - e) * .8)

    def mane(p):
        return chain(p, [(.05, .65, 0), (.16, .78, 0), (.24, .92, 0)], [.018, .016, .012])

    parts = [Part(body, cream, spec=.15, rough=.7, tex="fur"),
             Part(patches, patch, spec=.15, rough=.7, tex="fur"),
             Part(horns, (90, 60, 40), k=.01, spec=.2),
             Part(mane, darker(patch, .6), k=.01, rough=.8, tex="fur"),
             Part(hooves(.08, -.24, .06, .03, .03), (60, 45, 35)),
             Part(lambda p: chain(p, [(-.33, .55, 0), (-.37, .36, 0)], [.012, .01]), patch),
             Part(lambda p: S.ellipsoid(p, V(-.37, .33, 0), V(.02, .04, .02)), (50, 35, 30))]
    parts += eyes((.3, .94, .035), .018, (.3, .3, .9))
    return parts


# ---------------- sheep ----------------
@model("sheep", "lamb", aspect=1.25)
def m_sheep(col, inst=None):
    wool = col or (242, 240, 232)
    face = (55, 50, 50)

    def fleece(p):
        d = S.ellipsoid(p, V(-.03, .58, 0), V(.38, .25, .24))
        for c, r in (((.2, .66, 0), .18), ((-.25, .64, 0), .19), ((0, .76, .0), .17), ((.0, .62, .17), .15), ((0, .62, -.17), .15),
                     ((.3, .58, .1), .13), ((.3, .58, -.1), .13), ((-.3, .52, .12), .14), ((-.3, .52, -.12), .14)):
            d = S.smin(d, S.sphere(p, V(*c), r), .05)
        d = S.smin(d, S.sphere(p, V(.4, .82, 0), .09), .04)                                # top-knot
        return d * .75 + .025 * (S.fbm(p * 22, 2) - .5)

    def head(p):
        d = rcone(p, (.38, .74, 0), (.55, .62, 0), .1, .07)
        q = mirror_z(p)
        d = np.minimum(d, S.ellipsoid(q, V(.36, .74, .12), V(.04, .025, .07)))        # ears stick out sideways
        return d

    legs = lambda p: legs4(p, .2, -.24, .1, .4, .04, .035)
    parts = [Part(fleece, wool, spec=.05, rough=.95, tex="fur"),
             Part(head, face, spec=.25, rough=.5),
             Part(legs, face, spec=.2, rough=.5),
             Part(hooves(.2, -.24, .1, .04, .03), (30, 28, 28)),
             Part(lambda p: S.ellipsoid(mirror_z(p), V(.55, .63, .025), V(.012, .01, .01)), (25, 20, 20))]
    parts += eyes((.47, .72, .065), .03, (.5, .15, .85))
    return parts


# ---------------- cow ----------------
@model("cow", "bull", "calf", "cattle", "ox", aspect=1.4)
def m_cow(col, inst=None):
    base = col or (245, 243, 236)
    spot = (35, 32, 32) if sum(base) > 450 else darker(base, .45)
    pink = (235, 160, 160)

    def body(p):
        d = S.rbox(p, V(-.05, .6, 0), (.44, .17, .17), .14)
        d = S.smin(d, S.sphere(p, V(.3, .6, 0), .17), .08)
        d = S.smin(d, rcone(p, (.35, .64, 0), (.52, .72, 0), .13, .11), .06)              # neck
        d = S.smin(d, rcone(p, (.52, .8, 0), (.63, .66, 0), .11, .09), .05)               # head
        d = S.smin(d, legs4(p, .3, -.35, .1, .5, .06, .045), .05)
        d = S.smin(d, chain(p, [(-.47, .72, 0), (-.52, .55, 0), (-.53, .4, 0)], [.022, .016, .014]), .03)
        return d

    def spots(p):
        n = S.fbm(p * np.array([4.5, 4.5, 4.5]) + 1.3, 3, seed=5)
        return np.maximum(np.maximum(body(p) - .003, (.5 - n) * .35), p[:, 0] - .5)

    def horns(p):
        q = mirror_z(p)
        return chain(q, [(.52, .88, .07), (.53, .92, .14), (.55, .99, .17)], [.025, .02, .012])

    def ears(p):
        q = mirror_z(p)
        return S.ellipsoid(q, V(.5, .84, .15), V(.04, .03, .08))

    parts = [Part(body, base, spec=.2, rough=.6, tex="fur"),
             Part(spots, spot, spec=.2, rough=.6, tex="fur"),
             Part(lambda p: S.ellipsoid(p, V(.67, .64, 0), V(.07, .07, .09)), pink, k=.03, spec=.4, rough=.35),
             Part(lambda p: S.ellipsoid(mirror_z(p), V(.73, .65, .035), V(.012, .015, .015)), (90, 50, 55)),
             Part(horns, (235, 225, 195), k=.01, spec=.4, rough=.3),
             Part(ears, base, k=.02, spec=.2, rough=.6, tex="fur"),
             Part(lambda p: S.ellipsoid(p, V(-.2, .42, 0), V(.09, .06, .08)), pink, k=.04, spec=.3, rough=.4),
             Part(lambda p: S.ellipsoid(p, V(-.53, .37, 0), V(.025, .05, .025)), (40, 35, 35)),
             Part(hooves(.3, -.35, .1, .05, .035), (45, 40, 38))]
    parts += eyes((.58, .82, .08), .03, (.4, .2, .85))
    return parts


# ---------------- elephant ----------------
@model("elephant", aspect=1.3)
def m_elephant(col, inst=None):
    skin = col or (140, 138, 145)

    def body(p):
        d = S.ellipsoid(p, V(-.08, .58, 0), V(.42, .3, .28))
        d = S.smin(d, S.sphere(p, V(.33, .74, 0), .23), .1)                                # big head
        d = S.smin(d, chain(p, [(.5, .7, 0), (.6, .56, 0), (.63, .4, 0), (.62, .28, 0), (.67, .2, 0), (.72, .24, 0)],
                            [.095, .075, .058, .048, .042, .04]), .06)                                     # trunk
        q = mirror_z(p)
        legs = np.minimum(rcone(q, (.22, .5, .15), (.22, .07, .15), .1, .09), rcone(q, (-.3, .5, .15), (-.3, .07, .15), .11, .095))
        d = S.smin(d, legs, .06)
        d = S.smin(d, chain(p, [(-.48, .7, 0), (-.55, .55, 0)], [.02, .015]), .02)
        return d

    def ears(p):
        q = mirror_z(p)
        e = S.ellipsoid(q, V(.12, .72, .2), V(.13, .19, .035))
        return e

    def tusks(p):
        q = mirror_z(p)
        return chain(q, [(.47, .54, .09), (.53, .47, .1), (.6, .46, .11)], [.028, .022, .012])

    def toenails(p):
        q = mirror_z(p)
        return np.minimum.reduce([S.sphere(q, V(x + .085, .04, z), .03) for x in (.22, -.3) for z in (.1, .17)])

    parts = [Part(body, skin, spec=.15, rough=.75, tex="stone"),
             Part(ears, darker(skin, .92), k=.03, spec=.15, rough=.75, tex="stone"),
             Part(tusks, (248, 244, 230), spec=.7, rough=.2),
             Part(toenails, (225, 220, 205), spec=.4, rough=.3)]
    parts += eyes((.48, .8, .15), .032, (.5, .2, .85), pupil=.7)
    return parts


# ---------------- bear ----------------
@model("bear", "grizzly", "polar bear", aspect=1.5)
def m_bear(col, inst=None):
    fur = col or (112, 70, 40)
    if getattr(inst, "word", "") == "polar bear" and not col:
        fur = (240, 236, 225)
    snout_c = tuple(min(255, c * .5 + 110) for c in fur)

    def body(p):
        d = S.ellipsoid(p, V(-.08, .55, 0), V(.48, .3, .28))
        d = S.smin(d, S.sphere(p, V(.18, .68, 0), .24), .12)                               # shoulder hump
        d = S.smin(d, S.sphere(p, V(.52, .68, 0), .22), .1)                                 # head
        q = mirror_z(p)
        legs = np.minimum(rcone(q, (.25, .5, .15), (.27, .08, .15), .12, .1), rcone(q, (-.36, .5, .15), (-.36, .08, .15), .13, .1))
        d = S.smin(d, legs, .06)
        return d * .95 + .012 * (S.noise3(p * 18) - .5)

    def snout(p):
        return S.ellipsoid(p, V(.7, .63, 0), V(.11, .085, .1))

    def ears(p):
        q = mirror_z(p)
        return S.ellipsoid(q, V(.47, .87, .13), V(.045, .065, .065))

    parts = [Part(body, fur, spec=.08, rough=.9, tex="fur"),
             Part(snout, snout_c, k=.04, spec=.1, rough=.8, tex="fur"),
             Part(ears, fur, k=.02, spec=.08, rough=.9, tex="fur"),
             Part(lambda p: S.ellipsoid(p, V(.805, .66, 0), V(.032, .03, .048)), (25, 20, 20), spec=.9, rough=.1),
             Part(lambda p: np.minimum.reduce([S.ellipsoid(mirror_z(p), V(x + .1, .03, .15), V(.05, .03, .08)) for x in (.27, -.36)]),
                  darker(fur, .7), k=.02, rough=.8)]
    parts += eyes((.62, .76, .15), .03, (.55, .3, .75), pupil=.7)
    return xform(parts, .88, (-.07, 0, 0))


# ---------------- bird ----------------
@model("bird", "robin", "sparrow", "songbird", aspect=1.1)
def m_bird(col, inst=None):
    plume = col or (60, 125, 210)
    belly = (245, 160, 70) if not col else tuple(min(255, c * .35 + 170) for c in col)
    beak = (250, 175, 40)
    flying = getattr(inst, "pose", None) == "flying"

    def body(p):
        d = S.ellipsoid(p, V(-.02, .45, 0), V(.3, .24, .22))
        d = S.smin(d, S.sphere(p, V(.22, .66, 0), .2), .1)                                 # head
        # tail: flat wedge out the back
        t = S.ellipsoid(p, V(-.38, .52, 0), V(.2, .03, .1))
        d = S.smin(d, t, .06)
        return d

    def belly_fn(p):
        return np.maximum(body(p) - .004, S.ellipsoid(p, V(.12, .4, 0), V(.25, .22, .3)))

    def wings(p):
        q = mirror_z(p)
        if flying:
            return S.ellipsoid(q, V(-.05, .62, .32), V(.16, .03, .25))
        return S.ellipsoid(q, V(-.1, .5, .19), V(.24, .14, .05))

    def legs(p):
        q = mirror_z(p)
        d = S.capsule(q, (.02, .26, .07), (.02, .04, .07), .016)
        d = np.minimum(d, S.capsule(q, (.02, .02, .07), (.1, .02, .07), .014))
        return d

    parts = [Part(body, plume, spec=.3, rough=.5, tex="fur"),
             Part(belly_fn, belly, spec=.2, rough=.6, tex="fur"),
             Part(wings, darker(plume, .75), k=.02, spec=.3, rough=.5, tex="fur"),
             Part(lambda p: cone_x(p, (.38, .64, 0), .06, .16), beak, k=.01, spec=.5, rough=.3)]
    if not flying:
        parts.append(Part(legs, beak, spec=.3, rough=.4))
    parts += eyes((.3, .72, .1), .042, (.55, .1, .8))
    return parts


# ---------------- teddy bear ----------------
@model("teddy bear", "teddy", aspect=.95)
def m_teddy(col, inst=None):
    fur = col or (190, 128, 66)
    pad = tuple(min(255, c * .35 + 170) for c in fur)

    def body(p):
        d = S.ellipsoid(p, V(0, .32, 0), V(.25, .27, .21))
        d = S.smin(d, S.sphere(p, V(0, .72, 0), .22), .06)                                 # head
        q = mirror_x(p)
        d = S.smin(d, rcone(q, (.18, .48, 0), (.3, .28, -.08), .08, .07), .05)              # arms
        d = S.smin(d, rcone(q, (.12, .14, -.02), (.17, .1, -.26), .1, .09), .05)            # legs forward (sitting)
        d = S.smin(d, S.sphere(q, V(.165, .9, 0), .075), .03)                               # ears
        return d

    def details(p):
        q = mirror_x(p)
        muzzle = S.ellipsoid(p, V(0, .66, -.17), V(.1, .075, .07))
        belly = np.maximum(body(p) - .004, S.ellipsoid(p, V(0, .3, -.2), V(.16, .17, .1)))
        soles = S.ellipsoid(q, V(.175, .1, -.33), V(.075, .075, .03))
        inner_ear = np.maximum(body(p) - .004, S.sphere(q, V(.17, .9, -.07), .045))
        return np.minimum.reduce([muzzle, belly, soles, inner_ear])

    def bow(p):
        q = mirror_x(p)
        wing = S.ellipsoid(q, V(.06, .51, -.19), V(.06, .04, .025))
        return np.minimum(wing, S.sphere(p, V(0, .51, -.2), .03))

    parts = [Part(body, fur, spec=.05, rough=.95, tex="fur"),
             Part(details, pad, k=.02, spec=.05, rough=.95, tex="fur"),
             Part(bow, (210, 40, 50), spec=.6, rough=.25),
             Part(lambda p: S.ellipsoid(p, V(0, .7, -.235), V(.04, .028, .025)), (40, 28, 25), spec=.9, rough=.1)]
    parts += eyes((.08, .77, -.19), .028, (0, 0, -1), white=False, both=False)
    parts += eyes((-.08, .77, -.19), .028, (0, 0, -1), white=False, both=False)
    return parts


# ---------------- night wave (render3d) ----------------
@model("whale", aspect=2.3)
def m_whale(col, inst=None):
    """critic R24: the whale was a thin flat disc (generator family). A whale: a long tapered body (a smooth chain of
    ellipsoids), a pale grooved belly, long pectoral flippers, a small dorsal hump, wide horizontal flukes, a small
    eye; side view facing -x. "jumping" / "breaching" arches it nose-up out of the water."""
    c = col or (70, 96, 130)
    belly = (215, 220, 225)
    pose = getattr(inst, "pose", None) if inst is not None else None
    up = .45 if pose in ("jumping", "leaping", "breaching", "flying") else 0.0
    sink = 0.0   # (a whale also swims through skies: no built-in draft)

    def arc(x):
        return .45 - sink + up * (-x * .9) + .06 * np.cos(x * 2.2)

    def body(p):
        # one smooth tapered body along the arc: radius rises fast behind the blunt head, tapers to the tail stock
        x = p[:, 0]
        u = np.clip((x + .88) / 1.8, 0, 1)
        r = .3 * (1 - u) ** 1.1 * np.clip(u * 7, 0, 1) ** .45 + .035
        d = np.hypot(p[:, 1] - arc(x), p[:, 2] * 1.08) - r
        return np.maximum(d, np.abs(x - .02) - .9) * .7
    def bel(p):
        # the pale belly: the body's skin below a line under the arc
        return np.maximum(body(p) - .006, p[:, 1] - (arc(p[:, 0]) - .06))
    flip = lambda p: np.minimum(S.capsule(p, (-.35, arc(-.35) - .12, -.2), (-.05, arc(-.05) - .2, -.5), .035),
                                S.capsule(p, (-.35, arc(-.35) - .12, .2), (-.05, arc(-.05) - .2, .5), .035))
    hump = lambda p: S.ellipsoid(p, V(.3, arc(.3) + .11, 0), V(.07, .04, .025))
    fluke = lambda p: np.minimum(S.ellipsoid(p, V(.98, arc(.95), -.16), V(.12, .025, .17)),
                                 S.ellipsoid(p, V(.98, arc(.95), .16), V(.12, .025, .17)))
    eye = lambda p: S.sphere(p, V(-.6, arc(-.6) - .03, -.2), .018)
    return [Part(body, c, spec=.5, rough=.3), Part(bel, belly, spec=.4, rough=.35), Part(flip, c, spec=.5, rough=.3, k=.03),
            Part(hump, c, k=.04), Part(fluke, c, spec=.5, rough=.3, k=.05), Part(eye, (20, 20, 25), spec=.8, rough=.2)]


m_whale.own_poses = True
