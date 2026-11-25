"""Natural objects: rocks, crystals & gems, shells, wood (logs, stumps, branches), ice & snow, fossils.

rock    : a stone. shape enum (boulder / pebble / flat / jagged / slab / column), roughness, facets, speckle, pits.
crystal : a crystal cluster (hexagonal prisms with pointed tips on a rock base), a single point, a cut gem (brilliant /
          emerald cut / cabochon), an icicle cluster, or a snowflake.
shell   : sea shells and their stone casts: spiral (conch, whelk, snail), fan (scallop, cockle), clam (oval valve),
          cowrie, ammonite (flat spiral; fossil=1 sets it in a stone slab).
wood    : dead wood: log (lying, with end rings), stump (with root flare), branch / stick / twig, driftwood.
snow    : a snowball (fbm-lumpy white sphere).
"""
import math
import numpy as np
from . import family, taxon
from ..models import Part, V, darker
from .. import sdf as S
from .plants import rng_for, blobs, segs, lighter, smooth_prof


# ---------------------------------------------------------------- rock
@family("rock", aspect=lambda P: P.w, shape="boulder", w=1.4, rough=.08, facets=.0, speckle=0, pits=0, color2=None, gloss=.1,
        moss=None)
def f_rock(P, col, inst=None):
    """A stone: a noisy ellipsoid (boulder / pebble / flat) or worley-faceted chunk (jagged), slab, column."""
    rng = rng_for(P, inst)
    col = col or (135, 132, 125)
    w = P.w
    sh = P.shape
    seed = int(rng.integers(1000))
    if sh == "pebble":
        rad, c = V(w / 2, .5, w * .38), V(0, .5, 0)
    elif sh == "flat":
        rad, c = V(w / 2, .5, w * .45), V(0, .48, 0)
    elif sh == "slab":
        rad, c = None, None
    elif sh == "column":
        rad, c = V(w / 2, .5, w / 2), V(0, .5, 0)
    else:
        rad, c = V(w / 2, .55, w * .4), V(0, .45, 0)
    rough, fac = P.rough, P.facets

    def body(p):
        q = p + .0
        if sh == "slab":
            d = S.rbox(p, V(0, .5, 0), (w / 2, .5, .12), .04)
        elif sh == "column":
            d = S.rbox(p, V(0, .5, 0), (w / 2, .5, w / 2), .05)
        else:
            d = S.ellipsoid(p, c, rad)
        if fac > 0:
            # rule: broken rock has flat facets: the cellular (worley) cell walls become sharp planes
            f1, f2, _ = S.worley(p * 2.2 + seed)
            d = d + fac * (f2 - f1) * .35 - fac * .1
        d = d + rough * (S.fbm(p * 3 + seed, 3) - .5) * 1.4
        d = np.maximum(d, -p[:, 1])
        if P.pits:
            f1, f2, _ = S.worley(p * 7 + seed)
            d = d + .03 * np.clip(.35 - f1, 0, 1) * 3
        return d * .7
    parts = [Part(body, col, spec=P.gloss, rough=1 - P.gloss, tex="stone", pat=("spots", P.color2, 2.5) if P.speckle else None)]
    if P.moss:
        parts.append(Part(lambda p: np.maximum(body(p) - .012, .62 - p[:, 1] - .1 * S.noise3(p * 6)), P.moss, rough=.95, tex="leaves"))
    return parts


# ---------------------------------------------------------------- crystal / gem / ice
def _hexprism(p, a, b, r, n=6, tip=.35):
    """prism of n sides from a to b (radius r) ending in a pyramid point of length tip*|b-a|"""
    a, b = np.asarray(a, float), np.asarray(b, float)
    ax = b - a
    L = np.linalg.norm(ax)
    u = ax / L
    t1 = np.cross(u, (0, 0, 1.0)) if abs(u[2]) < .9 else np.cross(u, (1.0, 0, 0))
    t1 /= np.linalg.norm(t1)
    t2 = np.cross(u, t1)
    q = p - a
    h = q @ u
    x, z = q @ t1, q @ t2
    ang = np.arctan2(z, x)
    rr = np.sqrt(x * x + z * z)
    seg = 2 * math.pi / n
    # rule: distance to an n-gon: project onto the nearest face normal
    face = rr * np.cos(((ang + seg / 2) % seg) - seg / 2)
    Lb = L * (1 - tip)
    rad = np.where(h > Lb, r * np.clip(1 - (h - Lb) / (L * tip), 0, 1), r)
    d = np.maximum(face - rad, np.maximum(-h, h - L))
    return d * .7


@family("crystal", aspect=lambda P: {"gem": 1.25, "icicle": .7, "flake": 1.0, "point": .45}.get(P.form, 1.1), form="cluster",
        points=7, base=(110, 100, 105), cut="brilliant", glow=0.0)
def f_crystal(P, col, inst=None):
    """Crystals: cluster of pointed hexagonal prisms on a rock, a single point, a cut gem, icicles, a snowflake."""
    rng = rng_for(P, inst)
    col = col or (200, 170, 230)
    if P.form == "gem":
        if P.cut == "sphere":
            return [Part(lambda p: S.sphere(p, V(0, .5, 0), .5), col, spec=1.0, rough=.08, emit=P.glow)]
        if P.cut == "cabochon":
            prof = smooth_prof([(0, 0), (.6, .02), (.62, .12), (.5, .4), (.25, .55), (0, .6)])
            return [Part(lambda p: S.lathe(p, prof), col, spec=1.0, rough=.05, emit=P.glow)]
        # rule: brilliant cut: pointed pavilion below, flat table on top, faceted (8-sided) crown
        prof = [(0.0, 0.0), (.6, .55), (.62, .62), (.36, .86), (0.0, .86)]
        n = 8
        seg = 2 * math.pi / n

        def gem(p):
            ang = np.arctan2(p[:, 2], p[:, 0])
            rr = np.sqrt(p[:, 0] ** 2 + p[:, 2] ** 2)
            face = rr * np.cos(((ang + seg / 2) % seg) - seg / 2)
            q = np.stack([face, p[:, 1], np.zeros(len(p))], -1)
            return S.lathe(q, prof) * .9
        return [Part(gem, col, spec=1.0, rough=.03, emit=P.glow)]
    if P.form == "icicle":
        tips = [(-.25, .55, .0, .07), (-.08, .2, .05, .1), (.1, .4, -.03, .085), (.27, .62, .02, .06)]
        def ice(p):
            d = S.rbox(p, V(0, .95, 0), (.38, .05, .1), .04)
            for x, ylow, z, r in tips:
                d = S.smin(d, S.cone(p * np.array([1, -1, 1]) - V(0, -1.0, 0), V(x, 0, z), r, 1.0 - ylow) * .8, .03)
            return d + .006 * (S.noise3(p * 30) - .5)
        return [Part(ice, col if col else (215, 235, 250), spec=1.0, rough=.05)]
    if P.form == "flake":
        def flake(p):
            q = p - V(0, .5, 0)
            d = 1e9
            for k in range(3):
                a = k * math.pi / 3
                ca, sa = math.cos(a), math.sin(a)
                x = ca * q[:, 0] + sa * q[:, 1]
                y = -sa * q[:, 0] + ca * q[:, 1]
                pts = np.stack([x, y, q[:, 2]], -1)
                d = np.minimum(d, S.rbox(pts, V(0, 0, 0), (.48, .03, .02), .01))
                for sx in (-1, 1):
                    for t in (.2, .34):
                        for sy in (-1, 1):
                            d = np.minimum(d, S.capsule(pts, (sx * t, 0, 0), (sx * (t + .1), sy * .1, 0), .02))
            return d
        return [Part(flake, col if col else (225, 240, 255), spec=.9, rough=.1, emit=.15)]
    parts = []
    pts = []
    n = 1 if P.form == "point" else P.points
    for i in range(n):
        if n == 1:
            a, b, r = (0, 0, 0), (0, 1, 0), .2
        else:
            ang = i * 2.39996
            lean = .15 + .55 * (i / n)
            L = .95 - .5 * (i / n) + .1 * rng.random()
            dvec = np.array([math.cos(ang) * math.sin(lean), math.cos(lean), math.sin(ang) * math.sin(lean) * .7])
            a = np.array([math.cos(ang) * .08, .1, math.sin(ang) * .06])
            b = a + dvec * L
            r = .1 - .04 * (i / n)
        pts.append((np.array(a, float), np.array(b, float), r))

    def cr(p):
        d = 1e9
        for a, b, r in pts:
            d = np.minimum(d, _hexprism(p, a, b, r))
        return d
    parts.append(Part(cr, col, spec=1.0, rough=.05, emit=P.glow))
    if n > 1:
        parts.append(Part(lambda p: (S.ellipsoid(p, V(0, .08, 0), V(.42, .14, .3)) + .03 * (S.fbm(p * 5, 2) - .5)) * .8, P.base,
                          rough=.9, tex="stone"))
    return parts


# ---------------------------------------------------------------- shells & fossils
@family("shell", aspect=lambda P: {"spiral": 1.5, "fan": 1.1, "clam": 1.25, "cowrie": 1.5, "ammonite": 1.1}.get(P.form, 1.2),
        form="fan", ribs=16, color2=None, fossil=0, gloss=.4)
def f_shell(P, col, inst=None):
    """Sea shells: spiral (conch / whelk, lying, aperture to the viewer), fan (scallop, ribbed, standing on its hinge),
    clam (smooth oval valve with growth bands), cowrie (glossy dome), ammonite (flat coiled spiral)."""
    col = col or (240, 215, 190)
    c2 = P.color2 or darker(col, .75)
    form = P.form
    parts = []
    if form == "fan":
        def fan(p):
            q = p - V(0, .05, 0)
            ang = np.arctan2(q[:, 0], q[:, 1])
            r = np.sqrt(q[:, 0] ** 2 + q[:, 1] ** 2)
            # rule: scallop: a fan of radial ribs, domed toward the viewer, with two hinge ears
            fanr = .9 * (1 - .1 * np.abs(ang))
            d2 = np.maximum(r - fanr, np.abs(ang) - 1.0)
            dome = .14 * np.clip(1 - (r / .9) ** 2, 0, 1)
            dz = np.abs(q[:, 2] + dome * .6) - (.03 + dome * .5)
            rib = .012 * np.abs(np.sin(ang * P.ribs))
            d = np.maximum(d2, dz) + rib
            ears = S.rbox(p, V(0, .1, 0), (.22, .08, .03), .02)
            return np.minimum(d * .8, ears)
        parts.append(Part(fan, col, spec=P.gloss, rough=.4, pat=("bands", c2, .5)))
    elif form == "clam":
        def clam(p):
            d = S.ellipsoid(p, V(0, .45, 0), V(.62, .45, .22))
            d = np.maximum(d, -p[:, 1] + .02)
            r = np.sqrt((p[:, 0]) ** 2 + (p[:, 1] - .02) ** 2)
            return d + .006 * np.abs(np.sin(r * 40))
        parts.append(Part(clam, col, spec=P.gloss, rough=.4, pat=("bands", c2, 1.4)))
    elif form == "cowrie":
        parts.append(Part(lambda p: S.ellipsoid(p, V(0, .42, 0), V(.72, .42, .45)), col, spec=.9, rough=.08, pat=("spots", c2, 1.3)))
    elif form == "spiral":
        # rule: conch / whelk: a spindle lying on its side - stepped pointed spire (+x), fat body whorl, tapering
        # siphonal canal (-x) - with a spiral suture groove and a flared glossy lip facing the viewer
        from .plants import lathe_mono
        prof = [(0, 0), (.05, .06), (.12, .18), (.33, .38), (.42, .52), (.36, .62), (.3, .66), (.27, .72), (.19, .78), (.16, .84),
                (.09, .9), (.06, .95), (0, 1.0)]
        prof = [(r * .95, y * 1.45) for r, y in smooth_prof(prof, 2)]

        def conch(p):
            q = np.stack([p[:, 1] - .42, p[:, 0] + .72, p[:, 2]], -1)
            d = lathe_mono(q, prof)
            ang = np.arctan2(q[:, 2], q[:, 0])
            groove = .02 * np.abs(np.sin(ang * .5 + q[:, 1] * 11)) ** 4 * (q[:, 1] > .85)
            knobs = .025 * np.clip(np.sin(ang * 4) * np.exp(-((q[:, 1] - .78) / .06) ** 2), 0, 1)
            return (d + groove - knobs) * .8
        parts.append(Part(conch, col, spec=P.gloss, rough=.35, pat=("bands", c2, .7)))
        parts.append(Part(lambda p: S.ellipsoid(p, V(-.05, .4, -.2), V(.32, .28, .07)), P.color2 and lighter(P.color2, .3) or lighter(col, .3),
                          k=.05, spec=.9, rough=.1))
    elif form == "ammonite":
        flat = True

        def spiral(p):
            # rule: a coiled shell is a log spiral of tube cross-sections; sampled as a chain of spheres growing
            # geometrically. Conch: the coil axis runs along x (lying), the spire tapering toward -x.
            d = 1e9
            k = .16
            m = 22
            for i in range(m):
                t = i / (m - 1) * 3.2 * math.pi
                g = math.exp(k * t)
                r = .055 * g
                if flat:
                    c = V(math.cos(t) * .12 * g, .5 + math.sin(t) * .12 * g, 0)
                else:
                    c = V(.2 - .65 * math.exp(-k * t * .9) + .0, .45 + math.sin(t) * .08 * g, math.cos(t) * .08 * g)
                d = S.smin(d, S.sphere(p, c * (np.array([1, 1, 1]) if flat else 1), r * (.55 if flat else 1.0) * (1 if flat else .8)), .04)
            return d
        sc = 1.0 / (1.0 if not flat else 1.0)
        f = spiral
        if flat:
            ff = f
            f = lambda p: np.maximum(ff(p / np.array([1.3, 1.3, 1])) * 1.0, np.abs(p[:, 2]) - .12)
        parts.append(Part(f, col, spec=P.gloss, rough=.35, pat=("bands", c2, .8) if not flat else ("stripes", c2, 2.0)))
        if not flat:
            # aperture: a lip toward the viewer
            parts.append(Part(lambda p: S.ellipsoid(p, V(.3, .38, -.18), V(.3, .22, .06)), lighter(col, .4), k=.04, spec=.9, rough=.1))
    if P.fossil:
        # rule: a fossil is the shell's stone cast lying in a rock slab
        slab = lambda p: S.rbox(p, V(0, .45, .14), (.6, .45, .08), .06) + .02 * (S.fbm(p * 5, 2) - .5)
        parts.append(Part(slab, (165, 155, 140), rough=.9, tex="stone"))
    return parts


# ---------------------------------------------------------------- wood
@family("wood", aspect=lambda P: {"log": 2.6, "stump": 1.2, "branch": 1.6, "driftwood": 2.8}.get(P.form, 1.5), form="log",
        bark=(110, 80, 55), core=(215, 180, 130), knots=2)
def f_wood(P, col, inst=None):
    """Dead wood: a log lying on its side with ring-marked ends, a stump with roots, a forked branch / stick."""
    rng = rng_for(P, inst)
    bark = col or P.bark
    form = P.form
    if form in ("log", "driftwood"):
        L, r = (1.25, .5) if form == "log" else (1.35, .3)
        ax = lambda p: p[:, [1, 0, 2]] - V(r, 0, 0)

        def logf(p):
            q = ax(p)
            d = S.cylinder(q, V(0, 0, 0), r, L, .04)
            if form == "driftwood":
                d = d + .04 * (S.fbm(p * np.array([1.5, 6, 6]), 2) - .5)
            return d + .012 * (S.noise3(p * np.array([3, 25, 25])) - .5)
        ends = lambda p: np.maximum(logf(p) + .004, np.abs(p[:, 0]) - L + .02) if form == "log" else logf(p) + 1
        parts = [Part(logf, bark if form == "log" else (190, 180, 165), rough=.9, tex="bark")]
        if form == "log":
            parts.append(Part(lambda p: np.maximum(logf(p) + .004, -(np.abs(p[:, 0]) - L + .015)), P.core, rough=.7, tex="wood"))
        return parts
    if form == "stump":
        def stump(p):
            d = S.cylinder(p, V(0, .4, 0), .4, .4, .02)
            for i in range(5):
                a = i * 2 * math.pi / 5 + .3
                d = S.smin(d, S.capsule(p, (math.cos(a) * .3, .2, math.sin(a) * .3), (math.cos(a) * .6, .0, math.sin(a) * .6), .08), .1)
            return d + .01 * (S.noise3(p * np.array([25, 3, 25])) - .5)
        top = lambda p: np.maximum(S.cylinder(p, V(0, .4, 0), .37, .41, .0), -(p[:, 1] - .78))
        return [Part(stump, bark, rough=.9, tex="bark"), Part(top, P.core, rough=.7, pat=("bands", darker(P.core, .8), .0))]
    # branch / stick / twig
    A = [(-.7, .05, 0), (-.05, .22, 0), (-.05, .22, 0), (.25, .32, 0)]
    B = [(-.05, .22, 0), (.75, .35, 0), (.25, .32, 0), (.45, .7, -.05)]
    A, B = np.array(A, float), np.array(B, float)
    return [Part(lambda p: segs(p, A, B, np.array([.06, .045, .035, .025]), np.array([.045, .025, .025, .012]), k=.02), bark, rough=.85,
                 tex="bark")]


@family("snowball", aspect=1.0)
def f_snowball(P, col, inst=None):
    col = col or (245, 248, 252)
    return [Part(lambda p: (S.sphere(p, V(0, .48, 0), .47) + .035 * (S.fbm(p * 6, 3) - .5)) * .8, col, spec=.35, rough=.6, tex="stone")]


# ---------------------------------------------------------------- taxonomy
NO = dict(animal=False)
taxon("natural_object.n.01", family="rock", shape="pebble", w=1.3, height=.1, setting="table", color=(150, 140, 130), **NO)
taxon("rock.n.01", "stone", family="rock", shape="boulder", w=1.4, height=.6, setting="field", color=(135, 132, 125), facets=.3, **NO)
taxon("boulder.n.01", height=2.0, facets=.5, w=1.5)
taxon("pebble.n.01", "cobble.n.01", "cobblestone.n.01", "gravel.n.01", shape="pebble", rough=.02, facets=0, height=.05, setting="beach",
      gloss=.3, color=(160, 150, 140))
taxon("crag.n.01", "outcrop.n.01", "tor.n.01", "monolith.n.01", "megalith.n.01", shape="jagged", facets=.8, height=6.0, w=1.2)
taxon("lodestone.n.01", "flint.n.01", "obsidian.n.01", "granite.n.01", "marble.n.01", "sandstone.n.01", "limestone.n.01",
      "basalt.n.01", family="rock", shape="jagged", facets=.7, w=1.3, height=.15, setting="table", **NO)
taxon("obsidian.n.01", "flint.n.01", color=(30, 28, 35), gloss=.8, rough=.02)
taxon("granite.n.01", color=(170, 160, 155), speckle=1, color2=(60, 55, 55))
taxon("marble.n.01", color=(235, 232, 225), gloss=.5)
taxon("sandstone.n.01", color=(205, 160, 110))
taxon("meteorite.n.01", "meteoroid.n.01", "meteor.n.01", "aerolite.n.01", family="rock", shape="boulder", pits=1, facets=.3,
      color=(70, 62, 58), height=.4, setting="desert", **NO)
taxon("nugget.n.01", "gold_nugget", family="rock", shape="pebble", facets=.5, color=(225, 180, 60), gloss=.9, height=.03, setting="table", **NO)
taxon("hunk.n.02", "nodule.n.04", "geode.n.01", family="rock", shape="pebble", rough=.05, height=.15, setting="table", **NO)
taxon("crystal.n.01", "crystal.n.03", "rock_crystal.n.01", "quartz.n.02", "mineral.n.01", family="crystal", form="cluster",
      color=(225, 225, 240), height=.2, setting="table", **NO)
taxon("amethyst.n.01", "amethyst.n.02", family="crystal", form="cluster", color=(165, 105, 200), height=.2, setting="table", **NO)
taxon("gem.n.02", "gem.n.01", "jewel.n.01", "transparent_gem.n.01", "precious_stone.n.01", "gemstone.n.01", family="crystal",
      form="gem", color=(80, 170, 220), height=.03, setting="table", **NO)
taxon("diamond.n.01", "diamond.n.02", color=(235, 245, 255))
taxon("ruby.n.01", "ruby.n.02", "garnet.n.01", color=(200, 20, 50))
taxon("emerald.n.01", "emerald.n.02", color=(30, 170, 90))
taxon("sapphire.n.01", "sapphire.n.02", color=(30, 60, 200))
taxon("topaz.n.01", "topaz.n.02", "citrine.n.01", color=(240, 170, 60))
taxon("opal.n.01", "opaque_gem.n.01", "pearl.n.01", "moonstone.n.01", "turquoise.n.01", "jade.n.01", "onyx.n.01", cut="cabochon",
      color=(230, 230, 240))
taxon("pearl.n.01", color=(245, 240, 232), cut="sphere")
taxon("turquoise.n.01", color=(80, 200, 190))
taxon("jade.n.01", color=(80, 165, 105))
taxon("ice.n.01", "icicle.n.01", family="crystal", form="icicle", color=(210, 232, 248), height=.5, setting="snow", **NO)
taxon("snowflake.n.01", "snow_crystal", family="crystal", form="flake", color=(225, 240, 255), height=.05, setting="snow", **NO)
taxon("snowball.n.01", "snowball", "snowball.n.03", family="snowball", height=.15, setting="snow", color=(245, 248, 252), **NO)
taxon("shell.n.05", "seashell.n.01", "clamshell.n.01", "shell.n.02", family="shell", form="fan", height=.08,
      setting="beach", color=(240, 215, 190), **NO)
taxon("clamshell.n.01", form="clam", color=(220, 205, 190))
taxon("cockleshell.n.02", "scallop.n.04", "scallop_shell", "scallop shell", form="fan", color=(240, 190, 150))
taxon("conch.n.01", "conch.n.02", "whelk.n.01", "whelk.n.02", "triton.n.03", "periwinkle.n.04", "snail_shell", "conch shell",
      family="shell", form="spiral", color=(245, 205, 180), color2=(215, 140, 110), height=.15, setting="beach", **NO)
taxon("cowrie.n.01", family="shell", form="cowrie", color=(235, 215, 185), color2=(150, 110, 70), height=.04, setting="beach", **NO)
taxon("fossil.n.02", family="shell", form="ammonite", fossil=1, color=(190, 175, 150), color2=(150, 135, 115),
      height=.2, setting="table", **NO)
taxon("ammonite.n.01", fossil=1)
taxon("stump.n.01", "tree_stump", family="wood", form="stump", color=(110, 80, 55), height=.5, setting="forest", **NO)
taxon("branch.n.02", "limb.n.02", "stick.n.02", "branchlet.n.01", "twig", family="wood", form="branch", color=(110, 85, 60), height=.3, setting="forest", **NO)
taxon("log", "firelog", family="wood", form="log", color=(110, 80, 55), height=.5, setting="forest", **NO)
taxon("driftwood", family="wood", form="driftwood", color=(195, 185, 170), height=.3, setting="beach", **NO)
taxon("plant_part.n.01", "plant_organ.n.01", family="leaf", shape="oval", height=.12, setting="table", color=(90, 150, 55), **NO)
taxon("stalk.n.02", "stem.n.02", family="wood", form="branch", color=(110, 140, 70), height=.3, **NO)

# rule: words whose main WordNet sense is a material / jewel / landform / abstraction, but which in a prompt name a
# natural object: pin the sense (open_vocab honours taxon(word, synset=...))
for _w, _s in (("diamond", "diamond.n.02"), ("ruby", "ruby.n.02"), ("sapphire", "sapphire.n.01"), ("emerald", "emerald.n.01"),
               ("amethyst", "amethyst.n.01"), ("topaz", "topaz.n.02"), ("opal", "opal.n.01"), ("jade", "jade.n.01"),
               ("gem", "gem.n.02"), ("gemstone", "gem.n.02"), ("pearl", "pearl.n.01"), ("quartz", "rock_crystal.n.01"),
               ("icicle", "icicle.n.01"), ("snowflake", "snowflake.n.01"), ("crag", "crag.n.01"), ("granite", "granite.n.01"),
               ("marble", "marble.n.01"), ("obsidian", "obsidian.n.01"), ("flint", "flint.n.01"), ("nugget", "nugget.n.01"),
               ("geode", "geode.n.01"), ("fossil", "fossil.n.02"), ("ammonite", "ammonite.n.01"), ("branch", "branch.n.02"),
               ("twig", "branchlet.n.01"), ("log", "log.n.01"), ("driftwood", "driftwood.n.01"), ("stump", "stump.n.01")):
    taxon(_w, synset=_s)
taxon("granite", "marble", "obsidian", "flint", family="rock", shape="jagged", facets=.7, w=1.3, height=.15, setting="table", animal=False)
taxon("marble", color=(235, 232, 225), gloss=.5)
taxon("obsidian", "flint", color=(30, 28, 35), gloss=.8, rough=.02)
taxon("granite", color=(170, 160, 155), speckle=1, color2=(60, 55, 55))
taxon("crag", family="rock", shape="jagged", facets=.8, height=6.0, w=1.2, setting="field", animal=False)
taxon("geode", "nugget", family="rock", shape="pebble", rough=.05, height=.15, setting="table", animal=False)
taxon("nugget", facets=.5, color=(225, 180, 60), gloss=.9, height=.03)
taxon("pearl", family="crystal", form="gem", cut="sphere", color=(245, 240, 232), height=.015, setting="table", animal=False)
