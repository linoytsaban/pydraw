"""Non-mammal animals, part 2: swimmers. `fish` (bony fish, sharks, rays, eels, puffers) also draws cetaceans and
sea cows (tail="fluke" / "paddle"); `pinniped` draws seals, sea lions and walruses resting on a beach."""
import numpy as np
from . import family, taxon
from ..models import Part, V, darker
from .. import sdf as S
from .animals_other import (rcone, chain, mirror_z, eyes, lighter, rotz, rotx, flat_fin, fit, hashable, make_aspect, EYE, like)
from . import P as _PB
from ..pose import pose_of, pitch_parts, Model


# =====================================================================================================
# FISH (and whale-shaped swimmers)
# =====================================================================================================
FISH_DEFAULTS = dict(
    shape="fusiform",     # fusiform | deep (angelfish, discus) | eel | ray | round (puffer) | shark | whale | flat
    depth=.24,            # body half-height (body length = 1)
    width=.12,            # body half-thickness
    snout="round",        # round | pointy | bill (swordfish) | beak (dolphin) | blunt (sperm whale) | hammer | saw
    tail="fork",          # fork | round | lunate | heterocercal (shark) | fluke (whale) | paddle (manatee) | whip (ray) | none
    tail_size=1.3,
    dorsal="fin",         # fin | sail | shark | long (along the back) | small | tall (orca) | none
    dorsal_size=1.0,
    pectoral=1.0,         # pectoral fin size (0 none); cetaceans: flippers
    anal=1.0,             # belly fins (0 none)
    color2=None,          # belly colour (countershading)
    fin_col=None,
    pat=None,             # body pattern
    eye=1.0,
    mouth=0,              # 1 draws a dark mouth line (whales, sharks), 2 a big open mouth (angler)
    gills=0,              # shark gill slits
    spikes=0.0,           # puffer spikes
    barbels=0,            # catfish whiskers
    tusk=0.0,             # narwhal tusk length
    mask_col=None,        # eye patch colour (orca)
    lips=0,               # 1 thick lips (grouper, goldfish pout)
    arch=0.0,             # body bend (rad): a fish caught mid-swim / a leaping dolphin
)


def _fish_body_fn(P):
    D, W = P.depth, P.width
    shape = P.shape
    if shape == "eel":
        n = 9
        xs = np.linspace(.5, -.5, n)
        pts = [(x * 2.2, D * 1.2 + .18 * np.sin(x * 7.0) * 1.0, 0.0) for x in xs]
        rs = [D * (.7 if i == 0 else 1.0 if i < n - 3 else .7 - .2 * (i - n + 3)) for i in range(n)]

        def body(p):
            q = p.copy()
            q[:, 2] *= D / W
            return chain(q, pts, rs) * (W / D)
        return body, pts
    if shape == "ray":
        def body(p):
            q = p - V(0, D, 0)
            # rule: a ray is a flat diamond / rounded kite in the horizontal plane, thick in the middle
            dia = S.polygon2d(q[:, 0], q[:, 2], [(.4, 0), (.3, .25), (.1, .55), (-.02, .6), (-.3, .12), (-.3, -.12), (-.02, -.6),
                                                 (.1, -.55), (.3, -.25)])
            yy = np.abs(q[:, 1]) - D * (.25 + .75 * np.clip(-dia / .35, 0, 1))
            return np.maximum(dia - .03, yy) * .7
        return body, None
    if shape == "round":
        def body(p):
            c = V(0, .5, 0)
            d = S.ellipsoid(p, c, V(.5, .45, .42))
            if P.spikes > 0:
                q = (p - c)
                r = S.length(q) + 1e-6
                u = q / r[:, None]
                # rule: puffer spikes: sharp peaks on a lattice of directions (|sin| products give a spiky ball)
                s = np.abs(np.sin(u[:, 0] * 9) * np.sin(u[:, 1] * 9) * np.sin(u[:, 2] * 9 + .5)) ** 3
                d = (d - P.spikes * s) * .45
            return d
        return body, None
    # profile stations along x: (x, half-height factor)
    if shape == "deep":
        prof = [(.5, .15), (.35, .75), (.1, 1.0), (-.18, .8), (-.36, .25), (-.44, .14)]
    elif shape == "shark":
        prof = [(.62, .1), (.45, .55), (.15, 1.0), (-.15, .8), (-.42, .3), (-.55, .14)]
    elif shape == "whale":
        prof = [(.6, .62), (.42, .92), (.1, 1.0), (-.2, .78), (-.48, .32), (-.62, .14)]
    elif shape == "flat":
        prof = [(.5, .4), (.3, .9), (0, 1.0), (-.3, .7), (-.4, .3), (-.46, .15)]
    else:
        prof = [(.52, .2), (.44, .62), (.2, 1.0), (-.12, .8), (-.36, .28), (-.46, .13)]
    if P.snout == "blunt":
        prof[0] = (prof[0][0], .85)
    pts = [(x, D * 1.15 + P.arch * x * x * -1.2, 0.0) for x, h in prof]
    rs = [D * h for x, h in prof]

    def body(p):
        q = p.copy()
        q[:, 2] *= D / W
        d = chain(q, pts, rs) * (W / D)
        return d
    return body, pts


def _fish_raw(P, col):
    col = tuple(col or (120, 140, 160))
    belly = tuple(P.color2) if P.color2 else lighter(col, .55)
    finc = tuple(P.fin_col) if P.fin_col else darker(col, .82)
    D, W = P.depth, P.width
    body, pts = _fish_body_fn(P)
    shape = P.shape
    cet = P.tail in ("fluke", "paddle")
    parts = [Part(body, col, spec=.55 if not cet else .45, rough=.3, tex=None if cet else None, pat=P.pat)]
    yc = D * 1.15
    if pts is not None and shape != "eel":
        x_tail = pts[-1][0]
        y_tail = pts[-1][1]
        x_nose = pts[0][0]
        y_nose = pts[0][1]
    elif shape == "eel":
        x_tail, y_tail = pts[-1][0], pts[-1][1]
        x_nose, y_nose = pts[0][0], pts[0][1]
    elif shape == "ray":
        x_tail, y_tail, x_nose, y_nose = -.3, D, .42, D
    else:
        x_tail, y_tail, x_nose, y_nose = -.5, .5, .5, .5
        yc = .5
    # belly (countershading): lower part of the body painted lighter
    if shape not in ("ray",):
        def belly_fn(p):
            cy = (y_tail + y_nose) / 2 if shape != "round" else .5
            lim = (cy - D * .25) if shape != "round" else .38
            return np.maximum(body(p) - .004, (p[:, 1] - lim + .06 * np.sin(p[:, 0] * 6)) * .7)
        parts.append(Part(belly_fn, belly, spec=.5, rough=.35))
    ts = P.tail_size
    # tail
    tx = x_tail + .02
    if P.tail == "fork":
        v = [(0, .03), (-.12 * ts, .2 * ts), (-.2 * ts, .26 * ts), (-.13 * ts, .0), (-.2 * ts, -.26 * ts), (-.12 * ts, -.2 * ts), (0, -.03)]
        parts.append(Part(lambda p: flat_fin(p, v, .012, c=(tx, y_tail, 0)), finc, k=.03, spec=.5, rough=.3))
    elif P.tail == "lunate":
        v = [(0, .03), (-.1 * ts, .14 * ts), (-.16 * ts, .3 * ts), (-.12 * ts, .05), (-.12 * ts, -.05), (-.16 * ts, -.3 * ts), (-.1 * ts, -.14 * ts), (0, -.03)]
        parts.append(Part(lambda p: flat_fin(p, v, .012, c=(tx, y_tail, 0)), finc, k=.03, spec=.5, rough=.3))
    elif P.tail == "heterocercal":
        v = [(.02, .04), (-.14 * ts, .22 * ts), (-.24 * ts, .36 * ts), (-.14 * ts, .05), (-.12 * ts, -.06), (-.16 * ts, -.17 * ts), (-.04, -.06)]
        parts.append(Part(lambda p: flat_fin(p, v, .016, c=(tx, y_tail, 0)), col, k=.03, spec=.5, rough=.3))
    elif P.tail == "round":
        def rtail(p):
            q = p - V(tx - .1 * ts, y_tail, 0)
            d2 = np.sqrt(q[:, 0] ** 2 + q[:, 1] ** 2) - .14 * ts
            d2 = np.maximum(d2, q[:, 0] - .1 * ts)
            return np.maximum(d2, np.abs(q[:, 2]) - .012) - .004
        parts.append(Part(rtail, finc, k=.03, spec=.5, rough=.3))
    elif P.tail == "fluke":
        v = [(.04, 0), (-.1 * ts, .26 * ts), (-.2 * ts, .3 * ts), (-.13 * ts, .0), (-.2 * ts, -.3 * ts), (-.1 * ts, -.26 * ts)]
        parts.append(Part(lambda p: flat_fin(p, v, .022, c=(tx + .02, y_tail, 0), plane="xz", round_=.012), col, k=.04, spec=.45, rough=.3))
    elif P.tail == "paddle":
        def ptail(p):
            q = p - V(tx - .14 * ts, y_tail - .02, 0)
            return S.ellipsoid(q, V(0, 0, 0), V(.17 * ts, .035, .2 * ts))
        parts.append(Part(ptail, col, k=.05, spec=.3, rough=.6))
    elif P.tail == "whip":
        parts.append(Part(lambda p: rcone(p, (-.25, D * 1.0, 0), (-.95 * ts, D * .9, 0), .03, .006), col, k=.02, spec=.4, rough=.4))
    # dorsal fin
    ds = P.dorsal_size
    top = yc + D * .85
    if shape in ("fusiform", "deep", "shark", "whale", "flat", "eel") and P.dorsal != "none":
        if P.dorsal == "shark":
            v = [(.12, 0), (-.04 * ds, .24 * ds), (-.12 * ds, .25 * ds), (-.08, 0)]
            x0 = .06
        elif P.dorsal == "tall":
            v = [(.08, 0), (-.02, .4 * ds), (-.06, .4 * ds), (-.1, 0)]
            x0 = .02
        elif P.dorsal == "small":
            v = [(.06, 0), (-.06 * ds, .1 * ds), (-.1 * ds, .1 * ds), (-.08, 0)]
            x0 = -.12
        elif P.dorsal == "sail":
            v = [(.3, 0), (.2, .35 * ds), (-.1, .3 * ds), (-.3, .05), (-.3, 0)]
            x0 = 0
        elif P.dorsal == "long":
            v = [(.3, 0), (.2, .12 * ds), (-.25, .1 * ds), (-.36, 0)]
            x0 = 0
        else:
            v = [(.14, 0), (.08, .12 * ds), (0, .17 * ds), (-.1, .15 * ds), (-.18, .08 * ds), (-.2, 0)]
            x0 = 0
        if shape == "eel":
            v = [(.9, 0), (.8, .1 * ds), (-1.0, .1 * ds), (-1.1, 0)]
            top = yc + D * .8
        fcol = col if P.dorsal in ("shark", "tall", "small") or cet else finc
        parts.append(Part(lambda p: flat_fin(p, v, .012 if not cet else .02, c=(x0, top - .04, 0), round_=.008), fcol,
                          k=.04, spec=.5, rough=.3))
        if P.anal > 0 and not cet and shape != "eel":
            va = [(.05, 0), (-.02, -.12 * P.anal), (-.15, -.1 * P.anal), (-.15, 0)]
            parts.append(Part(lambda p: flat_fin(p, va, .01, c=(-.12, yc - D * .8 + .04, 0)), finc, k=.03, spec=.5, rough=.3))
    # pectoral fins / flippers (sides, angled back and down)
    if P.pectoral > 0 and shape not in ("ray", "eel"):
        pf = P.pectoral
        if cet:
            def pec(p):
                q = mirror_z(p)
                a = np.array([.25, yc - D * .45, W * .7])
                return rcone(q, a, a + np.array([-.08 * pf, -.12 * pf, .14 * pf]), .045 * pf, .02 * pf) * .9
            parts.append(Part(pec, col, k=.03, spec=.45, rough=.35))
        else:
            def pec(p):
                q = mirror_z(p)
                c = np.array([.2 if shape != "shark" else .25, yc - D * .3, W * .95])
                if shape == "shark":
                    return rcone(q, c, c + np.array([-.12 * pf, -.16 * pf, .1 * pf]), .05 * pf, .015) * .9
                return S.ellipsoid(rotz(q, c, -.5), c + np.array([-.07 * pf, 0, .01]), V(.09 * pf, .045 * pf, .012))
            parts.append(Part(pec, finc, k=.015, spec=.5, rough=.3))
    # snout extras
    if P.snout == "bill":
        parts.append(Part(lambda p: rcone(p, (x_nose - .05, y_nose, 0), (x_nose + .42, y_nose + .01, 0), .03, .006), darker(col, .7),
                          k=.02, spec=.6, rough=.25))
    elif P.snout == "beak":
        parts.append(Part(lambda p: S.ellipsoid(p, V(x_nose + .04, y_nose - D * .25, 0), V(.12, D * .22, W * .45)), col, k=.06,
                          spec=.45, rough=.3))
    elif P.snout == "hammer":
        parts.append(Part(lambda p: S.ellipsoid(p, V(x_nose - .05, y_nose, 0), V(.06, .035, .26)), col, k=.04, spec=.5, rough=.3))
    elif P.snout == "saw":
        def saw(p):
            d = S.rbox(p, V(x_nose + .2, y_nose, 0), (.22, .01, .035), .008)
            q = p.copy()
            q[:, 2] = np.abs(q[:, 2])
            xs = np.clip(np.round((q[:, 0] - x_nose) / .05) * .05, .05, .4) + x_nose
            teeth = S.capsule(q, (0, y_nose, .035), (0, y_nose, .06), .008) if False else \
                np.sqrt((q[:, 0] - xs) ** 2 + (q[:, 1] - y_nose) ** 2 + np.maximum(np.abs(q[:, 2] - .05) - .015, 0) ** 2) - .008
            return np.minimum(d, teeth)
        parts.append(Part(saw, darker(col, .85), k=.02, spec=.4, rough=.4))
    if P.tusk > 0:
        parts.append(Part(lambda p: rcone(p, (x_nose - .02, y_nose + .02, -.01), (x_nose + P.tusk, y_nose + .06, -.03), .018, .004),
                          (240, 235, 215), spec=.6, rough=.3))
    # eyes
    if shape == "ray":
        ec = (.12, D * 1.55, .12)
        parts += eyes(ec, .035 * P.eye, (.3, .8, .5))
    elif shape == "round":
        parts += eyes((.36, .62, .26), .09 * P.eye, (.6, .15, .78))
    elif shape == "eel":
        ex, ey = x_nose - .1, y_nose + D * .35
        parts += eyes((ex, ey, W * .55), .05 * P.eye, (.5, .3, .8))
    else:
        ex = x_nose - (.1 if not cet else .16)
        ey = y_nose + (D * .25 if not cet else -D * .2)
        hw = W * (.62 if not cet else .75)
        er = (.055 if not cet else .035) * P.eye
        if P.mask_col:
            parts.append(Part(lambda p: np.maximum(body(p) - .004, S.ellipsoid(mirror_z(p), V(ex - .07, ey + .04, hw), V(.08, .035, .08))),
                              tuple(P.mask_col), spec=.5, rough=.3))
        parts += eyes((ex, ey, hw), er, (.45, .2, .87))
    if P.mouth:
        mx = x_nose - .02
        my = y_nose - D * (.25 if not cet else .3)
        mw = .025 if P.mouth == 2 else .008

        def mouth(p):
            q = mirror_z(p)
            line = S.capsule(q, (mx + .02, my, W * .1), (mx - .14, my - .02, W * .55), mw)
            return np.maximum(body(p) - .003, line)
        parts.append(Part(mouth, (60, 30, 35), spec=.3, rough=.5))
    if P.lips:
        parts.append(Part(lambda p: S.torus(p[:, [1, 0, 2]], V(y_nose, x_nose - .01, 0), .03, .018), lighter(col, .2), k=.02, spec=.5, rough=.3))
    if P.gills:
        def gills(p):
            q = mirror_z(p)
            d = None
            for i in range(3):
                gx = x_nose - .2 - i * .035
                e = S.capsule(q, (gx, yc + D * .1, W * .7), (gx - .01, yc - D * .35, W * .7), .006)
                d = e if d is None else np.minimum(d, e)
            return np.maximum(body(p) - .002, d - .01)
        parts.append(Part(gills, darker(col, .6), spec=.3, rough=.5))
    if P.barbels:
        parts.append(Part(lambda p: chain(mirror_z(p), [(x_nose - .02, y_nose - .02, W * .3), (x_nose + .08, y_nose - .06, W * .9),
                                                         (x_nose + .1, y_nose - .16, W * 1.3)], [.01, .007, .004]), darker(col, .6),
                          spec=.3, rough=.5))
    return parts


@family("fish", aspect=lambda Pm: _fish_aspect(Pm), **FISH_DEFAULTS)
def f_fish(P, col, inst=None, _aspect_only=False):
    parts = _fish_raw(P, col)
    if P.shape == "ray":
        # rule: a ray seen edge-on is a line; bank it toward the viewer (-z) so its kite shape reads
        for pt in parts:
            pt.fn = (lambda f: (lambda p: f(rotx(p, (0, 0, 0), .9))))(pt.fn)
    deg = {"jump": 35, "graze": -25, "rear": 50, "upright": 50}.get(pose_of(inst), 0)
    parts, asp = fit(pitch_parts(parts, deg), key=("fish", hashable(dict(P)), deg))
    return asp if _aspect_only else parts


_fish_aspect = make_aspect("fish")

FISH = dict(family="fish", animal=True, setting="underwater", flying=False)
taxon("aquatic_vertebrate.n.01", "fish.n.01", **FISH, height=.3, color=(120, 140, 160))
taxon("teleost_fish.n.01", "bony_fish.n.01", color=(130, 150, 165), color2=(225, 230, 230))
taxon("food_fish.n.01", "game_fish.n.01", color=(130, 150, 160), color2=(225, 228, 225))
taxon("salmonid.n.01", "salmon.n.01", "trout.n.02", color=(140, 150, 160), color2=(235, 210, 200), pat=("spots", (60, 60, 70), 2.5),
      height=.7)
taxon("trout.n.02", color=(130, 145, 110), color2=(240, 190, 170))
taxon("cyprinid.n.01", "carp.n.02", color=(200, 160, 70), color2=(240, 220, 160), depth=.27, height=.5, barbels=1)
taxon("goldfish.n.01", color=(250, 140, 30), color2=(252, 180, 80), tail="fork", tail_size=1.5, height=.12, lips=1, barbels=0,
      setting="water")
like("koi", "cyprinid.n.01", color=(250, 250, 245), pat=("patches", (240, 100, 30), 1.0), barbels=1, setting="water")
like("clownfish", "anemone_fish.n.01", color=(250, 120, 30), color2=(250, 130, 40), pat=("stripes", (250, 250, 248), .55),
     shape="fusiform", depth=.27, height=.1, tail="round", dorsal="fin", setting="underwater")
taxon("catfish.n.03", color=(110, 100, 85), barbels=1, snout="blunt", depth=.18, width=.15, tail="round", dorsal="small")
taxon("clupeid_fish.n.01", "herring.n.02", "sardine.n.01", "anchovy.n.02", color=(140, 165, 190), color2=(235, 240, 245), depth=.17,
      height=.25)
taxon("gadoid.n.01", "cod.n.03", color=(150, 140, 110), color2=(230, 225, 210), pat=("spots", (110, 100, 70), 2.5))
taxon("eel.n.02", "moray.n.01", "lamprey.n.01", "hagfish.n.01", "jawless_vertebrate.n.01", "electric_eel.n.01", shape="eel",
      depth=.08, width=.06, tail="none", dorsal="long", anal=0, pectoral=0, color=(110, 105, 70), color2=(170, 160, 110),
      height=.3)
taxon("moray.n.01", color=(80, 110, 60), pat=("spots", (220, 210, 120), 2.0))
taxon("percoid_fish.n.01", "spiny-finned_fish.n.01", dorsal="sail", dorsal_size=.7, color=(120, 140, 110), color2=(220, 225, 200))
taxon("bass.n.08", "freshwater_bass.n.01", color=(100, 130, 80), pat=("patches", (70, 90, 55), 1.2))
taxon("perch.n.06", "perch.n.07", "perch.n.05", color=(170, 170, 80), pat=("stripes", (50, 70, 40), 1.6))
taxon("scombroid.n.01", "tuna.n.03", "tuna.n.04", "mackerel.n.02", color=(50, 70, 110), color2=(220, 225, 235), tail="lunate", dorsal="small",
      height=1.2)
taxon("mackerel.n.02", pat=("stripes", (30, 40, 60), 2.5), height=.35)
taxon("swordfish.n.02", "billfish.n.02", "sailfish.n.02", "marlin.n.01", snout="bill", tail="lunate", color=(60, 80, 120),
      color2=(220, 225, 235), dorsal="sail", depth=.18, height=1.5)
taxon("swordfish.n.02", dorsal="shark")
taxon("butterfly_fish.n.01", "angelfish.n.01", "angelfish.n.02", "damselfish.n.01", "surgeonfish.n.01", "spadefish.n.01",
      "sunfish.n.03", shape="deep", depth=.36, width=.08, color=(250, 210, 50), color2=(250, 230, 120),
      pat=("stripes", (30, 30, 35), 1.0), dorsal="sail", dorsal_size=.9, anal=2.0, height=.2, tail="round")
taxon("damselfish.n.01", "anemone_fish.n.01", color=(250, 120, 30), color2=(250, 130, 40), pat=("stripes", (250, 250, 248), .55),
      shape="fusiform", depth=.27, height=.1, tail="round", dorsal="fin")
taxon("surgeonfish.n.01", "tang.n.06", color=(40, 90, 210), color2=(60, 110, 220), pat=None, fin_col=(250, 210, 40))
taxon("parrotfish.n.01", "wrasse.n.01", color=(60, 190, 170), color2=(240, 140, 170), height=.5)
taxon("grouper.n.02", "sea_bass.n.02", lips=1, color=(120, 100, 80), pat=("spots", (70, 55, 40), 1.6), depth=.27, width=.16, height=1.0)
taxon("plectognath.n.01", "puffer.n.02", "spiny_puffer.n.01", shape="round", spikes=.07, color=(210, 190, 120), color2=(245, 240, 220),
      pat=("spots", (80, 70, 50), 1.8), tail="round", dorsal="none", anal=0, pectoral=.8, height=.25)
taxon("boxfish.n.01", "triggerfish.n.01", "filefish.n.01", spikes=0.0, color=(250, 215, 50), pat=("spots", (40, 40, 40), 1.8))
taxon("ocean_sunfish.n.01", shape="deep", depth=.48, width=.1, tail="round", tail_size=.6, dorsal="tall", anal=2.5, color=(150, 160, 170),
      height=2.0)
taxon("flatfish.n.02", "flounder.n.02", "halibut.n.02", "sole.n.04", shape="flat", depth=.3, width=.06, dorsal="long", dorsal_size=.6,
      anal=0, tail="round", color=(150, 125, 95), pat=("spots", (100, 80, 60), 2.0), setting="underwater")
taxon("goosefish.n.01", "frogfish.n.01", "anglerfish.n.01", shape="round", mouth=2, color=(90, 80, 70), spikes=.0, tail="round", height=.6)
taxon("seahorse.n.02", "pipefish.n.01", shape="eel", depth=.07, width=.06, color=(240, 170, 50), height=.15)
taxon("flying_fish.n.01", pectoral=3.0, color=(60, 90, 150), color2=(230, 235, 240))
taxon("barracuda.n.01", "pike.n.05", "pike.n.02", "gar.n.01", snout="pointy", depth=.13, width=.08, color=(130, 145, 150), pat=("stripes", (80, 90, 95), 2.0))
taxon("piranha.n.02", depth=.3, color=(140, 145, 150), color2=(220, 80, 60), mouth=1)
taxon("tetra.n.01", "characin.n.01", color=(60, 140, 220), color2=(230, 60, 60), height=.05)
taxon("cichlid.n.01", "tilapia.n.01", color=(80, 120, 180), depth=.3)
taxon("sturgeon.n.01", "paddlefish.n.01", snout="pointy", tail="heterocercal", depth=.15, width=.12, color=(110, 115, 110),
      pat=("scales", None, 1.0), height=1.2)
taxon("coelacanth.n.01", "lungfish.n.01", color=(70, 80, 110), pat=("spots", (220, 220, 210), 1.8), tail="round")
# cartilaginous
taxon("cartilaginous_fish.n.01", "elasmobranch.n.01", "shark.n.01", shape="shark", depth=.17, width=.14, snout="pointy",
      tail="heterocercal", dorsal="shark", pectoral=1.3, anal=.5, color=(115, 130, 145), color2=(235, 238, 240), gills=1,
      mouth=1, height=1.0, eye=.7)
taxon("mackerel_shark.n.01", "great_white_shark.n.01", "mako.n.01", tail="lunate", tail_size=1.3)
taxon("hammerhead.n.03", snout="hammer")
taxon("whale_shark.n.01", color=(70, 90, 120), pat=("spots", (235, 235, 230), 1.5), snout="blunt", height=3.0)
taxon("tiger_shark.n.01", pat=("stripes", (80, 90, 95), 1.2))
taxon("nurse_shark.n.01", "carpet_shark.n.01", color=(150, 130, 100), barbels=1)
taxon("ray.n.07", "skate.n.02", "stingray.n.01", "manta.n.02", "eagle_ray.n.01", "electric_ray.n.01", shape="ray", depth=.07, tail="whip",
      dorsal="none", pectoral=0, anal=0, color=(120, 115, 105), color2=(240, 238, 235), gills=0, mouth=0, height=.3)
taxon("manta.n.02", color=(45, 50, 60), height=1.2)
taxon("eagle_ray.n.01", color=(50, 55, 70), pat=("spots", (235, 235, 235), 1.6))
taxon("sawfish.n.01", "guitarfish.n.01", shape="shark", snout="saw", depth=.12, width=.16, tail="heterocercal", dorsal="shark",
      color=(150, 140, 110), height=1.0)
taxon("guitarfish.n.01", snout="pointy")
# food senses whose word almost always means the live animal in a prompt ("an eel", "a pufferfish")
taxon("eel.n.01", family="fish", animal=True, setting="underwater", height=.3, shape="eel", depth=.08, width=.06, tail="none",
      dorsal="long", anal=0, pectoral=0, color=(110, 105, 70), color2=(170, 160, 110))
taxon("swordfish.n.01", family="fish", animal=True, setting="underwater", snout="bill", tail="lunate", dorsal="shark", color=(60, 80, 120),
      color2=(220, 225, 235), depth=.18, height=1.5)
taxon("blowfish.n.01", family="fish", animal=True, setting="underwater", shape="round", spikes=.07, color=(210, 190, 120),
      pat=("spots", (80, 70, 50), 1.8), tail="round", dorsal="none", anal=0, pectoral=.8, height=.25)
# cetaceans + sea cows
CET = dict(family="fish", animal=True, setting="underwater", shape="whale", tail="fluke", dorsal="small", pectoral=1.0, anal=0,
           pat=None, gills=0, barbels=0, mouth=1, eye=1.0, snout="round", depth=.17, width=.16)
taxon("aquatic_mammal.n.01", "cetacean.n.01", "whale.n.02", **CET, height=4.0, color=(80, 95, 120), color2=(200, 205, 215))
taxon("baleen_whale.n.01", "rorqual.n.01", "blue_whale.n.01", "humpback.n.03", "grey_whale.n.01", "right_whale.n.01", "bowhead.n.01",
      depth=.18, width=.17, height=5.0)
taxon("humpback.n.03", pectoral=2.2, color=(55, 60, 70))
taxon("sperm_whale.n.01", snout="blunt", depth=.19, color=(90, 85, 85), dorsal="none")
taxon("dolphin.n.02", "common_dolphin.n.01", "bottlenose_dolphin.n.01", "porpoise.n.01", "river_dolphin.n.01", snout="beak",
      depth=.13, width=.12, dorsal="shark", dorsal_size=.8, color=(120, 135, 150), color2=(220, 225, 232), height=.8, arch=.3,
      mouth=1, eye=1.2)
taxon("porpoise.n.01", snout="round")
taxon("river_dolphin.n.01", color=(235, 160, 170), color2=(245, 190, 195))
taxon("killer_whale.n.01", "grampus.n.02", snout="round", dorsal="tall", color=(25, 25, 30), color2=(250, 250, 248), mask_col=(250, 250, 248),
      height=1.8, depth=.16, width=.15)
taxon("pilot_whale.n.01", snout="blunt", color=(35, 35, 40))
taxon("white_whale.n.01", "beluga.n.02", snout="blunt", dorsal="none", color=(240, 240, 238), color2=(250, 250, 248), height=1.4)
taxon("narwhal.n.01", tusk=.6, dorsal="none", color=(150, 150, 150), pat=("spots", (80, 80, 85), 1.8), height=1.4)
taxon("sea_cow.n.01", "manatee.n.01", "dugong.n.01", "steller's_sea_cow.n.01", tail="paddle", dorsal="none", snout="blunt",
      depth=.2, width=.2, color=(130, 130, 125), color2=(145, 145, 140), pectoral=.8, height=1.0, mouth=0, barbels=0)
taxon("dugong.n.01", tail="fluke")


# =====================================================================================================
# PINNIPED (seals, sea lions, walrus) - lying on the beach with the chest raised
# =====================================================================================================
PIN_DEFAULTS = dict(
    raise_=.55,       # how high the chest and head are raised (0 lying flat, 1 sea lion sitting up)
    fat=1.0,          # girth
    head=.15,         # head radius
    snout=.8,         # snout length factor
    tusks=0.0,        # walrus tusk length
    whiskers=1,
    ears=0,           # small ear flaps (sea lions)
    nose=0.0,         # elephant-seal trunk
    color2=None,
    pat=None,
    eye=1.0,
)


def _pin_raw(P, col):
    col = tuple(col or (110, 105, 100))
    belly = tuple(P.color2) if P.color2 else lighter(col, .3)
    f = P.fat
    r = P.raise_
    hr = P.head
    spine = [(-.62, .1, 0), (-.35, .17 * f, 0), (-.02, .24 * f, 0), (.22, .26 * f + .12 * r, 0), (.36, .38 + .3 * r, 0)]
    rs = [.07, .16 * f, .23 * f, .2 * f, .12 * f]
    H = np.array([.42 + .02 * (1 - r), .5 + .34 * r, 0])

    def body(p):
        d = chain(p, spine, rs)
        d = S.smin(d, S.sphere(p, H, hr), .06)
        d = S.smin(d, S.ellipsoid(p, H + np.array([hr * .8 * P.snout, -hr * .25, 0]), V(hr * .6 * P.snout, hr * .55, hr * .65)), .04)
        return np.maximum(d, -p[:, 1])

    def belly_fn(p):
        return np.maximum(body(p) - .004, S.ellipsoid(p, V(.12, .05, 0), V(.42, .25, .4)))

    def flippers(p):
        q = mirror_z(p)
        front = S.ellipsoid(rotz(q, (.22, .06, .2), -.5), V(.27, .06, .21), V(.12, .025, .07))
        hind = S.ellipsoid(q, V(-.72, .06, .07), V(.11, .02, .06))
        return np.minimum(front, hind)
    parts = [Part(body, col, spec=.6, rough=.25, pat=P.pat),
             Part(belly_fn, belly, spec=.55, rough=.3),
             Part(flippers, darker(col, .8), k=.04, spec=.55, rough=.3)]
    sn = H + np.array([hr * 1.3 * P.snout, -hr * .15, 0])
    parts.append(Part(lambda p: S.ellipsoid(p, sn + np.array([.0, .0, 0]), V(.03, .025, .035)), (30, 25, 25), spec=.8, rough=.15))
    if P.whiskers:
        def wh(p):
            q = mirror_z(p)
            d = None
            for a in (-.25, 0, .25):
                e = S.capsule(q, sn + np.array([-.04, -.03, .04]), sn + np.array([-.02, -.03 + a * .2, .15]), .004)
                d = e if d is None else np.minimum(d, e)
            return d
        parts.append(Part(wh, (235, 230, 215), spec=.3, rough=.5))
    if P.tusks > 0:
        parts.append(Part(lambda p: rcone(mirror_z(p), sn + np.array([-.04, -.06, .04]), sn + np.array([-.02, -.06 - P.tusks, .06]), .022, .008),
                          (245, 238, 215), spec=.6, rough=.3))
        parts.append(Part(lambda p: S.ellipsoid(mirror_z(p), sn + np.array([-.04, -.04, .045]), V(.05, .045, .05)), darker(col, .9), k=.03,
                          spec=.3, rough=.6))
    if P.ears:
        parts.append(Part(lambda p: rcone(mirror_z(p), H + np.array([-hr * .3, hr * .3, hr * .8]), H + np.array([-hr * .5, hr * .35, hr * 1.0]),
                                          .015, .008), darker(col, .8), k=.01, spec=.4, rough=.4))
    if P.nose > 0:
        parts.append(Part(lambda p: rcone(p, sn + np.array([-.05, .03, 0]), sn + np.array([.02, -.1 * P.nose, 0]), .05, .035), col,
                          k=.03, spec=.5, rough=.35))
    parts += eyes(tuple(H + np.array([hr * .45, hr * .3, hr * .62])), hr * .3 * P.eye, (.5, .15, .85), pupil=.8)
    return parts


@family("pinniped", aspect=lambda Pm: _pin_aspect(Pm), **PIN_DEFAULTS)
def f_pinniped(P, col, inst=None, _aspect_only=False):
    pz = pose_of(inst)
    # rule: a balancing / begging / upright seal sits up tall; a lying / sleeping / swimming one lies flat
    r = {"balance": 1.0, "upright": 1.0, "sit": .9, "howl": 1.0, "lie": .1, "sleep": 0.0, "swim": .2, "crawl": .15}.get(pz)
    if r is not None:
        P = _PB(dict(P, raise_=r))
    raw = _pin_raw(P, col)
    hr = P.head
    H = np.array([.42 + .02 * (1 - P.raise_), .5 + .34 * P.raise_, 0])
    sn = H + np.array([hr * 1.3 * P.snout, -hr * .15, 0])
    parts, asp = fit(raw, key=("pinniped", hashable(dict(P))))
    if _aspect_only:
        return asp
    h, sh = fit.last
    an = {"nose": sn + np.array([-.01, .03, 0]), "mouth": sn - np.array([.02, .03, 0]), "saddle": np.array([-.05, .3 * P.fat, 0])}
    return Model.of(parts, aspect=asp, anchors={k: tuple((v - sh) / h) for k, v in an.items()})


_pin_aspect = make_aspect("pinniped")

taxon("pinniped_mammal.n.01", "seal.n.09", family="pinniped", animal=True, setting="beach", flying=False, height=.6,
      color=(120, 115, 110), color2=(170, 165, 155))
taxon("earless_seal.n.01", "harbor_seal.n.01", pat=("spots", (70, 65, 60), 2.2), color=(150, 145, 135))
taxon("eared_seal.n.01", "sea_lion.n.01", "fur_seal.n.01", raise_=1.0, ears=1, color=(120, 85, 55), color2=(140, 100, 65), fat=.85,
      snout=.9, height=1.0)
taxon("elephant_seal.n.01", nose=1.0, fat=1.3, color=(120, 110, 100), height=1.2)
taxon("harp_seal.n.01", color=(225, 225, 220), pat=("patches", (60, 60, 65), .5))
taxon("walrus.n.01", family="pinniped", tusks=.3, fat=1.35, head=.17, snout=.7, color=(170, 120, 95), color2=(185, 135, 105),
      height=1.2, whiskers=1, raise_=.65)
like("seal", "seal.n.09")
like("dolphin", "dolphin.n.02")
like("hammerhead", "hammerhead.n.03")
like("catfish", "catfish.n.03")
like("flounder", "flounder.n.02")
like("halibut", "halibut.n.02")
like("sole", "sole.n.04")
like("perch", "perch.n.07")
like("bass", "bass.n.08")
like("pike", "pike.n.05")
like("tuna", "tuna.n.03")
like("cod", "cod.n.03")
like("trout", "trout.n.02")
like("salmon", "salmon.n.01")
like("sardine", "sardine.n.02")
like("herring", "herring.n.02")
like("carp", "carp.n.02")
like("mackerel", "mackerel.n.02")
like("anchovy", "anchovy.n.02")
like("grouper", "grouper.n.02")
like("piranha", "piranha.n.02")
for w_, s_ in (("whale", "whale.n.02"), ("shark", "shark.n.01"), ("ray", "ray.n.07"), ("skate", "skate.n.02"),
               ("sole", "sole.n.04"), ("porpoise", "porpoise.n.01"), ("orca", "killer_whale.n.01"), ("walrus", "walrus.n.01")):
    like(w_, s_)
