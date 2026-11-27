"""pydraw3d.world: living, procedurally generated worlds around the prompt's subjects. Pure code (numpy maths + rules).

Instead of one object on a bare plane under a gradient sky, an outdoor scene gets a WORLD: eroded terrain (hills,
mountains, cliffs, valleys, canyons, dunes), water (lakes, rivers, sea, lagoons, harbours), vegetation and buildings
as distant impostors (forests, orchards, cornfields, villages), a lit cloud sky (sunsets, stars, moon, aurora),
weather (rain, snow, fog) and a real underwater world (caustics, god rays, sand ripples, kelp, coral, bubbles).

How it renders (fast on CPU):
- the camera sits at the origin looking along +z, so x/z is constant along every primary ray. The world is stored on a
  WARPED grid: column u = x/z (one column per pixel column), row v = log z (rows get longer with distance, like
  pixels do). A primary ray walks one column, so its first terrain hit is a binary search in the column's running
  maximum of terrain elevation angle (the "voxel space" trick, exact per column). Mirrored camera = water reflections.
- the terrain is: an eroded macro heightmap (Inigo Quilez's derivative-damped fbm + a stream-power incision pass with
  D8 flow accumulation + thermal slumping) sampled into the column grid, plus biome shaping (the subjects' flat
  stage, cliff drops, lake basins, river channels, dunes, strata) plus impostor bumps (tree crowns, corn rows,
  houses with gable roofs, rocks, coral, kelp).
- shadows and ambient occlusion of the world are baked on the grid; the subjects are still SDF ray-marched by the
  main renderer and cast soft shadows on the near ground.
- rule: dressing never duplicates a prompted concept (no trees if the prompt has a tree, no houses if it has a
  house...) and stays secondary: it starts behind the subjects, is small with distance and fades into haze."""
import math
import re
import numpy as np

# ------------------------------------------------------------------------------------------------ noise
_T = np.random.RandomState(20261125).rand(256, 256)


_VC = [None]   # night wave: C version of vnoise (same arithmetic, no fast-math), built once; knob wvc=0


_VSRC = r"""
#include <math.h>
#include <stdint.h>
void vn(int64_t n, const double *x, const double *z, double ox, double oz, const double *T, double *out) {
    #pragma omp parallel for if (n > 200000)
    for (int64_t i = 0; i < n; i++) {
        double xx = x[i] + ox, zz = z[i] + oz;
        double xf = floor(xx), zf = floor(zz);
        double fx = xx - xf, fz = zz - zf;
        int64_t xi = ((int64_t)xf) & 255, zi = ((int64_t)zf) & 255;
        int64_t x1 = (xi + 1) & 255, z1 = (zi + 1) & 255;
        double a = T[zi * 256 + xi], b = T[zi * 256 + x1], c = T[z1 * 256 + xi], d = T[z1 * 256 + x1];
        double ux = fx * fx * (3 - 2 * fx), uz = fz * fz * (3 - 2 * fz);
        double k = a - b - c + d;
        out[i] = a + (b - a) * ux + (c - a) * uz + k * ux * uz;
    }
}
"""


def _vc():
    if _VC[0] is None:
        _VC[0] = False
        try:
            import ctypes, hashlib, os, subprocess, tempfile
            if "wvc=0" in os.environ.get("PYDRAW3D_EXP", ""):
                return False
            d = os.environ.get("PYDRAW3D_KCACHE", os.path.expanduser("~/.cache/pydraw/kernels"))
            os.makedirs(d, exist_ok=True)
            so = os.path.join(d, "vn_%s.so" % hashlib.sha1(_VSRC.encode()).hexdigest()[:16])
            if not os.path.exists(so):
                with tempfile.TemporaryDirectory(dir=d) as td:
                    c = os.path.join(td, "v.c")
                    open(c, "w").write(_VSRC)
                    r = subprocess.run(["gcc", "-O2", "-ffp-contract=off", "-fopenmp", "-shared", "-fPIC", c, "-o", os.path.join(td, "v.so")],
                                       capture_output=True)
                    if r.returncode:
                        return False
                    os.replace(os.path.join(td, "v.so"), so)
            lib = ctypes.CDLL(so)
            V = ctypes.c_void_p
            lib.vn.argtypes = [ctypes.c_int64, V, V, ctypes.c_double, ctypes.c_double, V, V]
            _VC[0] = (lib, np.ascontiguousarray(_T, float))
        except Exception:
            _VC[0] = False
    return _VC[0]


def vnoise(x, z, seed=0, deriv=False):
    """2D value noise in [0, 1] (smoothstep-interpolated lattice table), optionally with its analytic gradient."""
    if not deriv and np.ndim(x) and np.size(x) > 4096 and np.result_type(x, z, 1.0) == np.float64:
        vc = _vc()
        if vc:
            xb, zb = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float))
            xc, zc = np.ascontiguousarray(xb), np.ascontiguousarray(zb)
            out = np.empty(xc.shape)
            p = lambda a: a.ctypes.data_as(__import__("ctypes").c_void_p)
            vc[0].vn(xc.size, p(xc), p(zc), (seed * 37.17) % 256, (seed * 91.31) % 256, p(vc[1]), p(out))
            return out
    x = x + (seed * 37.17) % 256
    z = z + (seed * 91.31) % 256
    xf, zf = np.floor(x), np.floor(z)
    fx, fz = x - xf, z - zf
    xi = xf.astype(np.int64) & 255
    zi = zf.astype(np.int64) & 255
    x1, z1 = (xi + 1) & 255, (zi + 1) & 255
    a, b, c, d = _T[zi, xi], _T[zi, x1], _T[z1, xi], _T[z1, x1]
    ux, uz = fx * fx * (3 - 2 * fx), fz * fz * (3 - 2 * fz)
    k = a - b - c + d
    n = a + (b - a) * ux + (c - a) * uz + k * ux * uz
    if not deriv:
        return n
    dux, duz = 6 * fx * (1 - fx), 6 * fz * (1 - fz)
    return n, dux * ((b - a) + k * uz), duz * ((c - a) + k * ux)


def fbm2(x, z, octaves=4, seed=0, gain=.5, lac=2.03):
    a, tot, s = .5, 0.0, 1.0
    for o in range(octaves):
        tot = tot + a * vnoise(x * s, z * s, seed + o)
        a *= gain
        s *= lac
    return tot


def eroded_fbm(x, z, octaves=7, seed=0):
    """Inigo Quilez's terrain: fbm whose octaves are damped where the accumulated slope is large, which carves
    ridges and smooth valleys that look eroded (returns roughly 0..1)."""
    a, b = 0.0, .5
    dx = np.zeros_like(x)
    dz = np.zeros_like(x)
    px, pz = x, z
    for o in range(octaves):
        n, gx, gz = vnoise(px, pz, seed + o, deriv=True)
        dx = dx + gx
        dz = dz + gz
        a = a + b * n / (1 + dx * dx + dz * dz)
        b *= .5
        # rotate + scale the domain each octave (decorrelates the lattice)
        px, pz = 1.6 * px - 1.2 * pz, 1.2 * px + 1.6 * pz
    return a


def ridged(x, z, octaves=5, seed=0):
    a, tot, s, w = .5, 0.0, 1.0, 1.0
    for o in range(octaves):
        n = 1 - np.abs(2 * vnoise(x * s, z * s, seed + o) - 1)
        n = n * n * w
        w = np.clip(n * 1.5, 0, 1)
        tot = tot + a * n
        a *= .5
        s *= 2.1
    return tot


def hash2(ix, iz, seed=0):
    n = (ix * 374761393 + iz * 668265263 + seed * 144665 + 1013904223) & 0xFFFFFFFF
    n = (n ^ (n >> 13)) * 1274126177 & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0


def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def lin(c):
    return (np.asarray(c, float) / 255.0) ** 2.2


def blur2(a, r):
    """separable box blur x3 (~gaussian) on a 2D grid, radius r cells, edge-clamped"""
    r = int(max(1, r))
    out = a
    for _ in range(3):
        for ax in (0, 1):
            pw = [(0, 0), (0, 0)]
            pw[ax] = (r + 1, r)
            p = np.pad(out, pw, mode="edge")
            c = np.cumsum(p, axis=ax)
            if ax == 0:
                out = (c[2 * r + 1:] - c[:-2 * r - 1]) / (2 * r + 1)
            else:
                out = (c[:, 2 * r + 1:] - c[:, :-2 * r - 1]) / (2 * r + 1)
    return out


# ------------------------------------------------------------------------------------------------ erosion
_MACRO_CACHE = {}


def macro_terrain(seed, n=160, extent=3200.0, style="alpine"):
    """Uniform heightmap in metres (n x n cells over extent x extent, centred on x=0, z from 0 to extent).
    eroded fbm, then a few rounds of stream-power incision (D8 flow accumulation: rivers cut valleys where much
    water collects) and thermal slumping (slopes steeper than the talus angle slide). Returns (H, flow)."""
    key = (seed, n, extent, style)
    if key in _MACRO_CACHE:
        return _MACRO_CACHE[key]
    cs = extent / n
    xs = (np.arange(n) - n / 2 + .5) * cs
    zs = (np.arange(n) + .5) * cs
    X, Z = np.meshgrid(xs, zs)
    sc = 1 / 1500.0
    if style == "mesa":
        h = eroded_fbm(X * sc, Z * sc, 5, seed)
        h = np.floor(h * 7) / 7 + .4 * (h * 7 % 1) ** 6 / 7   # rule: canyons/mesas = terraced rock strata
    else:
        h = eroded_fbm(X * sc, Z * sc, 5, seed) * .7 + .3 * ridged(X * sc * .6, Z * sc * .6, 4, seed + 11)
    h = (h - h.min()) / (np.ptp(h) + 1e-9)
    h = h * 1000.0
    flow = np.ones_like(h)
    # rule: stream-power erosion: dh = -K * A^0.5 * S (A = upstream area, S = downhill slope), a few passes
    nb = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]
    dist = np.array([math.hypot(a, b) * cs for a, b in nb])
    idx = np.arange(n * n).reshape(n, n)
    for it in range(5):
        hp = np.pad(h, 1, mode="edge")
        ip = np.pad(idx, 1, mode="edge")
        drops = np.stack([(h - hp[1 + a:n + 1 + a, 1 + b:n + 1 + b]) / dist[k] for k, (a, b) in enumerate(nb)], 0)
        best = drops.argmax(0)
        slope = np.maximum(drops.max(0), 0)
        rec = np.stack([ip[1 + a:n + 1 + a, 1 + b:n + 1 + b] for a, b in nb], 0)
        rec = np.take_along_axis(rec, best[None], 0)[0].ravel()
        rec = np.where(slope.ravel() > 0, rec, np.arange(n * n))
        order = np.argsort(-h.ravel(), kind="stable").tolist()
        area = [1.0] * (n * n)
        recl = rec.tolist()
        for i in order:
            r = recl[i]
            if r != i:
                area[r] += area[i]
        A = np.asarray(area).reshape(n, n)
        flow = A
        h = h - .5 * np.sqrt(A) * slope * cs * .01
        # thermal: talus ~ 38 degrees
        for _ in range(3):
            hp = np.pad(h, 1, mode="edge")
            lap = (hp[:-2, 1:-1] + hp[2:, 1:-1] + hp[1:-1, :-2] + hp[1:-1, 2:]) / 4 - h
            steep = np.abs(lap) > .8 * cs
            h = h + np.where(steep, .25 * lap, .05 * lap)
    h = (h - h.min()) / (np.ptp(h) + 1e-9)
    _MACRO_CACHE[key] = (h, flow)
    return h, flow


def sample_uniform(G, x, z, extent, n):
    """bilinear lookup of a macro grid (metres)"""
    cs = extent / n
    fx = np.clip(x / cs + n / 2 - .5, 0, n - 1.001)
    fz = np.clip(z / cs - .5, 0, n - 1.001)
    ix, iz = fx.astype(np.int64), fz.astype(np.int64)
    tx, tz = fx - ix, fz - iz
    return (G[iz, ix] * (1 - tx) * (1 - tz) + G[iz, ix + 1] * tx * (1 - tz) + G[iz + 1, ix] * (1 - tx) * tz
            + G[iz + 1, ix + 1] * tx * tz)


def worley2(x, z, seed=0):
    """2D cellular noise: (F1, F2, cell hash) with unit-sized cells"""
    xi, zi = np.floor(x).astype(np.int64), np.floor(z).astype(np.int64)
    b1 = np.full(x.shape, 9.0)
    b2 = np.full(x.shape, 9.0)
    cid = np.zeros(x.shape)
    for dx in (-1, 0, 1):
        for dz in (-1, 0, 1):
            cx, cz = xi + dx, zi + dz
            px = cx + hash2(cx, cz, seed)
            pz = cz + hash2(cx, cz, seed + 7)
            d = np.hypot(x - px, z - pz)
            closer = d < b1
            b2 = np.where(closer, b1, np.minimum(b2, d))
            cid = np.where(closer, hash2(cx, cz, seed + 29), cid)
            b1 = np.minimum(b1, d)
    return b1, b2, cid


# ------------------------------------------------------------------------------------------------ biomes
# Each biome is a few numbers + switches (metres). The fine biome comes from the prompt's own words when it names
# one (cliff, cornfield, lagoon, village...), else from the parser's coarse place.
BIOMES = {
    "meadow": dict(ground="grass", relief=5, far=150, far0=450, trees=("broad", .10, 45, 14), flowers=1, fields=1, hero=("oak", "maple")),
    "park": dict(ground="lawn", relief=3, far=80, far0=600, trees=("broad", .30, 25, 12), flowers=1, pond=1, hero=("oak", "maple", "birch")),
    "farm": dict(ground="grass", relief=4, far=110, far0=500, trees=("broad", .06, 60, 16), fields=1, barns=1, hero=("oak",)),
    "cornfield": dict(ground="dirt", relief=2, far=100, far0=600, trees=("broad", .05, 120, 16), corn=1, fields=1),
    "village": dict(ground="grass", relief=5, far=160, far0=500, trees=("broad", .12, 40, 13), houses=1, fields=1, hero=("oak",)),
    "forest": dict(ground="forest", relief=4, far=200, far0=450, trees=("mixed", .92, 9, 5.5), haze=1200, hero=("oak",)),
    "jungle": dict(ground="jungle", relief=3, far=260, far0=400, trees=("jungle", 1.0, 7, 6.0), haze=600, humid=1, hero=("palm", "palm", "palm")),
    "mountains": dict(ground="alpine", relief=10, far=360, far0=250, trees=("conifer", .3, 40, 7), snowline=230),
    "valley": dict(ground="alpine", relief=6, far=380, far0=300, trees=("conifer", .3, 40, 7), snowline=260, valley=1, water="river_z"),
    "cliff": dict(ground="rocky", relief=3, far=420, far0=600, trees=("conifer", .5, 30, 7), snowline=220, cliff=140, mist=1),
    "ledge": dict(ground="rock", relief=2, far=420, far0=600, trees=("conifer", .5, 30, 7), snowline=220, cliff=200, wall=1, mist=1),
    "canyon": dict(ground="redsand", relief=2, far=260, far0=180, style="mesa", trees=None, canyon=1, rocks=.06),
    "desert": dict(ground="sand", relief=0, far=130, far0=900, style="mesa", trees=None, dunes=26),
    "savanna": dict(ground="savanna", relief=3, far=160, far0=900, trees=("acacia", .05, 50, 24), haze=1600, hero=("acacia", "acacia")),
    "snow": dict(ground="snow", relief=6, far=380, far0=450, trees=("snowpine", .22, 40, 8), snowline=-1e9),
    "snowforest": dict(ground="snow", relief=4, far=200, far0=450, trees=("snowpine", .92, 9, 5.5), haze=1200, snowline=-1e9),
    "snowvillage": dict(ground="snow", relief=5, far=160, far0=500, trees=("snowpine", .12, 40, 13), houses=1, snowline=-1e9),
    "glacier": dict(ground="ice", relief=4, far=560, far0=300, trees=None, snowline=-1e9, crevasses=1),
    "arctic": dict(ground="snow", relief=1, far=220, far0=900, trees=None, snowline=-1e9, water="sea_ice"),
    "beach": dict(ground="sand", relief=0, far=170, far0=600, trees=None, water="sea", headlands=1),
    "opensea": dict(ground="sand", relief=0, far=170, far0=900, trees=None, water="sea", open=1),
    "lagoon": dict(ground="sand", relief=0, far=100, far0=900, trees=None, water="lagoon"),
    "lake": dict(ground="grass", relief=3, far=300, far0=500, trees=("mixed", .55, 25, 7), water="lake", hero=("birch",)),
    "river": dict(ground="grass", relief=3, far=160, far0=600, trees=("broad", .4, 20, 9), water="river", hero=("willow",)),
    "harbour": dict(ground="stone", relief=0, far=160, far0=800, trees=None, water="harbour"),
    "swamp": dict(ground="swamp", relief=1, far=60, far0=800, trees=None, water="swamp", haze=380, humid=1, mist=1),
    "volcanic": dict(ground="basalt", relief=6, far=300, far0=400, trees=None, volcano=1, haze=900, rocks=.08),
    "underwater": dict(ground="seabed", relief=1.5, far=0, far0=60, trees=None, underwater=1, rocks=.12),
}

PLACE2BIOME = {"field": "meadow", "park": "park", "farm": "farm", "mountains": "mountains", "forest": "forest",
               "jungle": "jungle", "savanna": "savanna", "desert": "desert", "snow": "snow", "arctic": "arctic",
               "beach": "beach", "water": "lake", "underwater": "underwater", "swamp": "swamp", "volcanic": "volcanic"}

# the prompt's own setting words pick a finer world (checked in this order: more specific first)
WORLD_WORDS = [
    ("underwater", ("underwater", "under water", "under the sea", "under the ocean", "seabed", "sea floor", "seafloor",
                    "ocean floor", "coral reef", "reef", "aquarium", "bottom of the ocean", "bottom of the sea")),
    ("ledge", ("ledge",)),
    ("cliff", ("cliff", "cliffs", "clifftop", "cliff top", "precipice", "summit", "mountaintop", "mountain top", "peak")),
    ("canyon", ("canyon", "gorge", "mesa", "badlands")),
    ("glacier", ("glacier", "ice field", "icefield", "ice cap")),
    ("lagoon", ("lagoon", "atoll", "tropical island", "tropical beach", "island")),
    ("harbour", ("harbour", "harbor", "port", "dock", "docks", "pier", "quay", "wharf", "marina")),
    ("cornfield", ("cornfield", "corn field", "maize field", "wheat field", "wheatfield", "farmland")),
    ("village", ("village", "hamlet")),
    ("valley", ("valley", "dale", "fjord")),
    ("river", ("river", "stream", "creek", "brook", "riverbank", "river bank")),
    ("lake", ("lake", "pond", "lakeside", "lakeshore", "loch")),
    ("forest", ("forest", "woods", "woodland", "grove")),
    ("meadow", ("meadow", "pasture", "prairie", "grassland", "hillside")),
]


WINTER = {"mountains": "snow", "forest": "snowforest", "meadow": "snow", "park": "snow", "farm": "snow", "village": "snowvillage", "cornfield": "snow"}


OPEN_SEA = ("ocean", "open sea", "at sea", "high seas", "middle of the sea", "middle of the ocean", "the sea")


def pick_biome(scene, text):
    b = _pick_biome(scene, text)
    import re as _re
    low_ = " " + _re.sub(r"[^a-z ]", " ", text.lower()) + " "
    if b in ("beach", "lake", None) and any(" %s " % w in low_ for w in OPEN_SEA + ("open ocean",)):
        # night wave rule (knob opensea via snowbiome switch): "a whale jumping out of the ocean", "a ship at sea":
        # nothing in the prompt stands on land -> open water to the horizon (was a sandy beach with dunes)
        from pydraw.registry import CONCEPTS
        ents = scene.get("entities", [])
        if not ents and _re.search(r"^\W*(the|a|an)? ?(sea|ocean|open sea|open ocean)\W*$", text.lower()):
            return "opensea"   # a bare "the sea" / "the ocean": the sea itself is the subject
        if ents and all(CONCEPTS.get(e["concept"], {}).get("setting") in ("water", "underwater", "sky")
                        or CONCEPTS.get(e["concept"], {}).get("flying")
                        or (e.get("pose") in ("swimming", "diving", "floating") or " open " in low_
                            or any(" %s " % v in low_ for v in ("gliding", "swimming", "swims", "diving", "surfacing"))) and CONCEPTS.get(e["concept"], {}).get("animal")
                        for e in ents):
            return "opensea"
    import re
    low = " " + re.sub(r"[^a-z ]", " ", text.lower()) + " "
    snowy_subject = any(e.get("concept") in ("snowman", "igloo", "sled", "sleigh", "snowflake") for e in scene.get("entities", []))
    if b in WINTER and (scene.get("place") in ("snow", "arctic") or scene.get("season") == "winter" or snowy_subject
                        or any(" %s " % w in low for w in ("snowy", "snow covered", "snowcovered", "winter", "wintry", "frosty"))):
        # night wave rule (knob via PYDRAW3D_EXP snowbiome=0 in make_world): "a snowy forest" was a green summer
        # forest (the word 'forest' picked the biome and the parser's place=snow was ignored)
        return WINTER[b]
    return b


def _pick_biome(scene, text):
    import re
    low = " " + re.sub(r"[^a-z ]", " ", text.lower()) + " "
    place = scene.get("place")
    for b, words in WORLD_WORDS:
        for w in words:
            if " %s " % w in low:
                if b == "underwater" and w in ("reef", "aquarium", "island") and place not in ("underwater", "beach", "water", None):
                    continue
                return b
    return PLACE2BIOME.get(place)


# ------------------------------------------------------------------------------------------------ conflicts
DRESS_SYNSETS = {
    "trees": ("tree.n.01", "shrub.n.01", "palm.n.03"),
    "houses": ("building.n.01", "house.n.01", "housing.n.01", "barn.n.01", "church.n.02", "tower.n.01"),
    "rocks": ("rock.n.01", "stone.n.02", "boulder.n.01"),
    "corn": ("corn.n.01", "corn.n.02", "corn.n.03", "cereal.n.01", "wheat.n.01", "wheat.n.02"),
    "flowers": ("flower.n.01", "flower.n.02"),
    "coral": ("coral.n.01", "coral.n.04", "anthozoan.n.01"),
    "kelp": ("seaweed.n.01", "alga.n.01", "kelp.n.01"),
}
DRESS_WORDS = {"trees": {"tree", "palm", "pine", "oak", "bush", "shrub", "forest", "birch", "willow", "acacia"},
               "houses": {"house", "building", "barn", "church", "castle", "cottage", "skyscraper", "hut", "cabin", "lighthouse",
                          "windmill", "tower", "temple", "farmhouse", "village"},
               "rocks": {"rock", "stone", "boulder"}, "corn": {"corn", "wheat"},
               "flowers": {"flower", "rose", "tulip", "sunflower", "daisy"},
               "coral": {"coral"}, "kelp": {"seaweed", "kelp"}}


def conflicts(scene):
    """rule: a world never adds another instance of something the prompt asked for (counts must stay right):
    the prompt's concepts are checked against each kind of dressing by name and by WordNet is-a links."""
    names = [e["concept"] for e in scene.get("entities", [])]
    out = set()
    for kind, words in DRESS_WORDS.items():
        if any(n in words or n.split()[-1] in words for n in names):
            out.add(kind)
    try:
        from nltk.corpus import wordnet as wn
        for n in names:
            for s in wn.synsets(n.replace(" ", "_"), "n")[:2]:
                anc = {a.name() for p in s.hypernym_paths() for a in p}
                for kind, syn in DRESS_SYNSETS.items():
                    if anc & set(syn):
                        out.add(kind)
    except Exception:
        pass
    return out


# ------------------------------------------------------------------------------------------------ materials
GRASS, ROCK, SNOW, SAND, CONIF, BROAD, WALL, PALM, CORN, CROP, HEDGE, CORAL, KELP, LAVA, ICE, PATH, QUAY, DEAD, ACACIA, PIER = range(20)
GROUND_PAL = {
    "grass": ((88, 148, 58), (64, 116, 42)), "lawn": ((92, 162, 62), (74, 140, 50)), "forest": ((72, 88, 46), (96, 78, 52)),
    "jungle": ((52, 100, 40), (40, 80, 32)), "alpine": ((100, 142, 64), (80, 116, 54)), "rocky": ((118, 128, 78), (120, 114, 104)),
    "rock": ((132, 126, 118), (104, 99, 94)), "redsand": ((206, 128, 78), (186, 104, 62)), "sand": ((218, 188, 138), (200, 168, 120)),
    "savanna": ((206, 176, 96), (176, 146, 76)), "snow": ((240, 244, 250), (226, 233, 246)), "ice": ((210, 232, 244), (184, 214, 236)),
    "stone": ((168, 162, 154), (142, 138, 132)), "swamp": ((78, 88, 46), (64, 60, 40)), "basalt": ((48, 45, 47), (66, 61, 58)),
    "seabed": ((214, 198, 158), (184, 168, 132)), "dirt": ((136, 110, 74), (112, 90, 62)),
}
SPEC = np.zeros(20); ROUGH = np.full(20, .9)
SPEC[SNOW], ROUGH[SNOW] = .25, .45
SPEC[ICE], ROUGH[ICE] = .6, .15
SPEC[WALL], ROUGH[WALL] = .08, .8
SPEC[LAVA] = 0


class World:
    NU, NV = 608, 720
    U0 = .62

    def __init__(self, biome, scene, text, objs, upm, cam, seed, tod, L, trace, KX):
        # rule (counts): a prompted moon is the only moon; the night sky does not add its own
        self.moon_prompted = any('moon' in str(e.get('concept', '')) for e in scene.get('entities', []))
        if KX.get("preview") and KX.get("wprev", "1") == "1":
            # night wave rule (speed, wprev=0 off): a search preview (72 px) builds the world on a 1/3-size column grid
            self.NU, self.NV = 208, 240
        self.biome, self.b = biome, dict(BIOMES[biome])
        self.text = text.lower()
        self.m, self.cam, self.seed, self.tod = max(upm, 1e-3), cam, seed, tod
        self.L = np.asarray(L, float)
        self.trace = trace
        self.KX = KX
        self.skip = conflicts(scene)
        self.season = scene.get("season")
        self.simfx = scene.get("sim_fx") or []   # wave 12: simulated dunes / cracks (pydraw3d/sim/worldfx.py)
        w = scene.get("weather")
        t = self.text
        self.snowing = any(k in t for k in ("snowing", "snowfall", "blizzard", "snowstorm", "falling snow", "snowflakes"))
        self.rain = w == "rain" or any(k in t for k in ("rain", "storm"))
        self.fog_w = w == "fog" or any(k in t for k in ("fog", "mist", "haze"))
        self.overcast = self.rain or "overcast" in t or "cloudy" in t or self.snowing or bool(scene.get("overcast"))   # wave 12: mood
        self.aurora = "aurora" in t or "northern lights" in t or "southern lights" in t
        # wave 14 (stage3d, knob p3storm=0 off): a storm is a dark value key, not a grey day
        self.storm = w == "storm" or any(k in t for k in ("storm", "thunder", "tempest", "gale", "hurricane"))
        self.storm = self.storm and KX.get("p3storm", "1") == "1" and "snowstorm" not in t
        self.uw = bool(self.b.get("underwater"))
        if self.uw:
            self.rain = self.snowing = self.overcast = self.aurora = self.storm = False
        if self.season == "autumn" and biome in ("meadow", "park"):
            pass
        # ---- the stage: where the subjects stand (metres behind the camera plane)
        m = self.m
        grounded = [o for o in objs if o.base[1] < .1 * o.scale + 1e-6 and not getattr(o, "dressing", False)]
        flo = [o for o in grounded if getattr(o, "floats", False)]
        land = [o for o in grounded if not getattr(o, "floats", False)]
        allg = grounded or objs
        self.zb = max([o.base[2] + .5 * o.radius for o in allg] or [3 * cam])
        self.zbm = self.zb / m
        self.xext = max([abs(o.base[0]) + .5 * o.radius for o in allg] or [cam]) / m
        if flo and land:
            zw = .5 * (max(o.base[2] + .3 * o.radius for o in land) + min(o.base[2] - .3 * o.radius for o in flo))
        elif flo:
            zw = 0.0
        else:
            zw = self.zb + 1.2 * m
        self.zwm = zw / m
        self.floaters = bool(flo)
        self.float_back = max([o.base[2] + .6 * o.radius for o in flo] or [0]) / m
        self.lift = getattr(self, "lift", 0.0)
        self.wl = 0.0 if self.b.get("water") or self.b.get("pond") else -1e9   # water level (m)
        if self.b.get("water") == "harbour" and not flo:
            self.wl = -1.6   # rule: a harbour without boats in it: we stand on the quay, the water is lower
        if self.uw:
            self.wl = -1e9
        self.objs = objs
        self.usub = []
        for o in grounded:
            a_ = math.sqrt(max(((o.radius / o.scale - .15) / .5) ** 2 - 1, 0) / 2)
            hw_ = .55 * o.scale * max(a_, .6)
            zc = max(o.base[2], .3)
            self.usub.append(((o.base[0] - hw_) / zc, (o.base[0] + hw_) / zc))

    # ------------------------------------------------------------------ grid helpers
    def _grid(self):
        m = self.m
        self.u = np.linspace(-self.U0, self.U0, self.NU)
        self.du = self.u[1] - self.u[0]
        self.z0 = .5 * self.cam
        self.zmax = 3600.0 * m
        self.v = np.linspace(math.log(self.z0), math.log(self.zmax), self.NV)
        self.dv = self.v[1] - self.v[0]
        Z = np.exp(self.v)[:, None] * np.ones((1, self.NU))
        X = self.u[None, :] * Z
        return X, Z

    def _coords(self, x, z):
        """world (units) -> fractional grid indices (iv, iu)"""
        zc = np.maximum(z, self.z0)
        fu = np.clip((x / zc - self.u[0]) / self.du, 0, self.NU - 1.001)
        fv = np.clip((np.log(zc) - self.v[0]) / self.dv, 0, self.NV - 1.001)
        return fv, fu

    def lookup(self, G, x, z, nearest=False):
        fv, fu = self._coords(x, z)
        iv, iu = fv.astype(np.int64), fu.astype(np.int64)
        if nearest:
            return G[np.minimum((fv + .5).astype(np.int64), self.NV - 1), np.minimum((fu + .5).astype(np.int64), self.NU - 1)]
        tv, tu = fv - iv, fu - iu
        if G.ndim == 3:
            tv, tu = tv[:, None], tu[:, None]
        return (G[iv, iu] * (1 - tu) * (1 - tv) + G[iv, iu + 1] * tu * (1 - tv) + G[iv + 1, iu] * (1 - tu) * tv
                + G[iv + 1, iu + 1] * tu * tv)

    # ------------------------------------------------------------------ terrain
    def _scatter(self, xm, zm, Hb, sel, cell, dens, seed, kind, hrange, rrange, densfn=None):
        """impostor instances on a jittered grid (3x3 neighbour cells): returns (bump top height in m, instance hash)
        for the selected points. kind decides the crown profile."""
        # rule (anti-aliasing): an instance must span >= ~2.5 grid rows in depth (rows lengthen with distance), or
        # it becomes a one-row pillar; farther instances are dropped (dense covers continue as a canopy LOD)
        zlim = rrange[0] / (1.25 * self.dv)
        inner = zm[sel] < zlim
        x, z = xm[sel][inner], zm[sel][inner]
        ix, iz = np.floor(x / cell).astype(np.int64), np.floor(z / cell).astype(np.int64)
        best = np.full(len(x), -1e9)
        hid = np.zeros(len(x))
        m = self.m
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1):
                cx, cz = ix + dx, iz + dz
                h0 = hash2(cx, cz, seed)
                px = (cx + .5 + .7 * (hash2(cx, cz, seed + 1) - .5)) * cell
                pz = (cz + .5 + .7 * (hash2(cx, cz, seed + 2) - .5)) * cell
                dd = dens if densfn is None else dens * densfn(px, pz)
                if getattr(self, "usub", None):
                    # rule: near dressing never stands right behind a subject (keeps silhouettes clear)
                    uu = px / np.maximum(pz, 1.0)
                    for a_, b_ in self.usub:
                        dd = np.where((pz < self.zbm + 70) & (uu > a_ - .06) & (uu < b_ + .06), 0.0, dd)
                s = hash2(cx, cz, seed + 3)
                r = rrange[0] + (rrange[1] - rrange[0]) * s
                d = np.hypot(x - px, z - pz) / r
                ok = (h0 < dd) & (d < 1)
                if not ok.any():
                    continue
                hh = hrange[0] + (hrange[1] - hrange[0]) * hash2(cx, cz, seed + 4)
                base = self.lookup(Hb, px * m, pz * m) / m
                ok &= base > self.wl + .25
                dk = d
                if kind == "conifer":
                    b = hh * np.clip(1 - dk, 0, None) ** 1.1 * (1 + .07 * np.sin(dk * 18))
                elif kind == "broad":
                    # lumpy crown: irregular outline + cauliflower top
                    dk = d * (.8 + .4 * vnoise(x / 1.7, z / 1.7, seed + 5))
                    ok &= dk < 1
                    b = hh * (.3 + .7 * np.sqrt(np.clip(1 - dk * dk, 0, 1)) ** .7) * (.82 + .3 * vnoise(x / 1.3, z / 1.3, seed))
                elif kind == "palm":
                    ang = np.arctan2(z - pz, x - px)
                    star = .35 + .65 * np.abs(np.cos(ang * 3.5))
                    b = np.where(dk < .08, hh, np.where(dk < star, hh * (1 - .25 * dk), -1e9))
                elif kind == "acacia":
                    b = np.where(dk < .1, hh * .7, hh * (.75 + .25 * np.sqrt(np.clip(1 - dk * dk, 0, 1))))
                elif kind == "dead":
                    b = np.where(dk < .12, hh, np.where(dk < .5, hh * .4 * (1 - dk), -1e9))
                elif kind == "rock":
                    b = hh * np.sqrt(np.clip(1 - dk * dk, 0, 1)) * (.75 + .5 * vnoise(x * 1.3, z * 1.3, seed))
                elif kind == "coral":
                    b = hh * np.sqrt(np.clip(1 - dk * dk, 0, 1)) * (.6 + .8 * vnoise(x * 3, z * 3, seed))
                elif kind == "kelp":
                    b = np.where(dk < .4, hh * (.8 + .2 * vnoise(x * 2, z * 2, seed)), -1e9)
                else:
                    b = hh * (1 - dk)
                top = base + b
                better = ok & (top > best)
                best = np.where(better, top, best)
                hid = np.where(better, s * .999 + 1e-4, hid)
        B_ = np.full(len(inner), -1e9)
        I_ = np.zeros(len(inner))
        B_[inner], I_[inner] = best, hid
        return B_, I_

    def build(self):
        t0 = __import__("time").time()
        B, sd, m = self.b, self.seed, self.m
        X, Z = self._grid()
        xm, zm = X / m, Z / m
        zs = zm - self.zbm
        H = np.zeros_like(xm)
        mat = np.zeros(xm.shape, np.int16)
        aux = np.zeros_like(xm)
        top = np.zeros_like(xm)
        ext, NM = 4800.0, 256
        style = B.get("style", "alpine")
        mh, flow = macro_terrain(sd, NM, ext, style)
        mh_s = sample_uniform(mh, xm, zm, ext, NM)
        fl_s = sample_uniform(np.log1p(flow), xm, zm, ext, NM)
        self.flow = fl_s
        if B.get("far"):
            # rule: distant mountains / hills rise only far behind the subjects (the foreground stays a stage)
            H += B["far"] * mh_s ** 1.4 * smooth(B["far0"], B["far0"] * 4, zs)
        if B.get("relief"):
            H += B["relief"] * (fbm2(xm / 80, zm / 80, 4, sd + 3) - .42) * 2 * smooth(12, 80, zs)
        if B.get("dunes"):
            # rule: dunes are asymmetric ridges (gentle windward side, steep slip face) that grow with distance
            d1 = ridged((xm * .85 + zm * .35) / 130, (zm - .3 * xm) / 75, 3, sd + 8)
            if "dunes" in self.simfx:
                # wave 12: the dune relief comes from the Werner slab simulation, and starts close to the camera
                from .sim.worldfx import dunes as _wdunes
                H += B["dunes"] * .75 * _wdunes(xm, zm, 70.0) * smooth(4, 45, zs)
            else:
                H += B["dunes"] * d1 ** 1.6 * smooth(3, 60, zs)
        if B.get("canyon"):
            # rule: a canyon floor between stepped red rock walls (horizontal strata) that close in with distance
            xr = 25 * np.sin(zm / 230 + sd)
            side = smooth(35, 150, np.abs(xm - xr) - .08 * np.maximum(zs, 0))
            H += 190 * side * (.55 + .6 * mh_s) * smooth(-5, 30, zs)
        if style == "mesa" and (B.get("canyon") or B.get("dunes")):
            Hq = np.floor(H / 16) * 16 + 16 * ((H / 16) % 1) ** 5
            H = np.where(H > 6, Hq, H)
        if B.get("valley"):
            xr = 18 * np.sin(zm / 190 + 1 + sd)
            H += 340 * (.45 + .75 * mh_s) * smooth(60, 520, np.abs(xm - xr)) * smooth(0, 120, zs)
        if B.get("volcano"):
            xv, zv = (-1) ** sd * 380.0, 2400.0
            r = np.hypot(xm - xv, zm - zv)
            cone = 820 * np.clip(1 - r / 2300, 0, 1) ** 1.25 - 160 * smooth(300, 120, r)
            H = np.maximum(H, cone)
            self.volc = (xv, zv)
        if self.biome in ("mountains", "snow", "valley", "glacier", "snowforest", "lake", "river", "meadow", "forest", "farm", "village",
                          "snowvillage") and re.search(r"\bmountains?\b(?! goat| lion| bike| bik)", self.text) \
                and self.KX.get("massif", "1") == "1":
            # night wave rule (massif=0 off): a prompt that names a mountain gets ONE: a big ridged massif centred a
            # little off-axis far behind the subjects (critic3: "a mountain" was a meadow with a row of pines);
            # ridges come from ridged noise, the snow line from the biome
            xv, zv = ((-1) ** sd) * 260.0, 2000.0
            r = np.hypot((xm - xv) / 1.15, zm - zv)
            ridge = ridged(xm / 420, zm / 420, 4, sd + 41)
            peak = 1050 * np.clip(1 - r / 1900, 0, 1) ** 1.5 * (.75 + .45 * ridge)
            H = np.maximum(H, peak)
        H = np.where(zs < 0, 0.0, H)   # the stage itself is flat
        if B.get("cliff"):
            # rule: on a cliff / ledge the ground ends just behind the subjects and drops into a valley far below
            edge = .8 + 2.4 * fbm2(xm / 7, xm * 0 + 3.3, 3, sd + 5)
            drop = smooth(edge, edge + .5, zs)
            valley = -B["cliff"] + 10 * (fbm2(xm / 90, zm / 90, 4, sd + 6) - .45) * 2 + H * 1.35
            H = H * (1 - drop) + valley * drop + .15 * fbm2(xm * 2, zm * 2, 2, sd) * (1 - drop)
            mat = np.where((drop > .02) & (drop < .98), ROCK, mat)
            self.mist_y = -B["cliff"] * .8
            if B.get("wall"):
                # rule: a ledge clings to a rock face: a wall of rock rises on one side, close to the subjects
                sg = 1 if sd % 2 == 0 else -1
                wx = self.xext + 1.2 + .8 * fbm2(zm / 3, zm * 0, 2, sd + 9)
                wall = (70 + 25 * fbm2(xm / 15, zm / 15, 3, sd + 10)) * smooth(wx, wx + 1.0, sg * xm) * smooth(80, 30, zs)
                H = np.maximum(H, wall)
        water = B.get("water")
        wl = self.wl
        if water or B.get("pond"):
            H = np.maximum(H, 0.0) if wl == 0 else H
        if water == "lake":
            near = self.zwm + (.6 * (fbm2(xm / 9, xm * 0, 3, sd + 11) - .45) if not self.floaters else -1e3)
            far = max(self.zwm, self.float_back) + 240 + 220 * fbm2(xm / 300, xm * 0 + 7, 3, sd + 12)
            lake = smooth(near, near + .5, zm) * (1 - smooth(far, far + 50, zm))
            H = H * (1 - lake) + (-2.5) * lake
            H = np.where((lake < .5) & (zm > near + 1), H + 2.0 * smooth(far, far + 60, zm), H)
        elif water == "river":
            zc = self.zwm + 5 + 2 * np.sin(xm / 23 + sd) + 6 * (fbm2(xm / 70, xm * 0, 3, sd + 13) - .45)
            w = 5.0 + 1.5 * fbm2(xm / 30, xm * 0 + 2, 2, sd)
            if self.floaters:
                zc = np.full_like(xm, .5 * self.float_back + 1)
                w = zc + 3
            d = np.abs(zm - zc)
            riv = 1 - smooth(w * .75, w, d)
            H = H * (1 - riv) - 1.6 * riv * (1 - (d / w) ** 2)
            H = np.where(zm > zc + w, H + .6 * smooth(zc + w, zc + w + 6, zm), H)
        elif water == "river_z":
            xr = 18 * np.sin(zm / 190 + 1 + sd) + 8
            w = 4 + .012 * np.maximum(zs, 0)
            riv = (1 - smooth(w * .7, w, np.abs(xm - xr))) * smooth(4, 12, zs)
            H = H * (1 - riv) - 1.5 * riv
        elif water in ("sea", "lagoon", "sea_ice"):
            shore = self.zwm + .5 * np.sin(xm / 9 + sd) + .6 * (fbm2(xm / 25, xm * 0, 3, sd + 14) - .45) + (30 if water == "sea_ice" else 0)
            if self.floaters or B.get("open"):
                shore = np.full_like(xm, -1e3)
            sea = smooth(shore - .2, shore + .4, zm)
            if water == "sea":
                depth = -(.15 + .05 * np.maximum(zm - shore, 0)) - .3 * fbm2(xm / 15, zm / 15, 2, sd)
                depth = np.maximum(depth, -40)
            elif water == "lagoon":
                f = fbm2(xm / 70, zm / 70, 4, sd + 15)
                depth = -(.25 + 2.2 * f) + 2.6 * smooth(.62, .7, f) * smooth(40, 120, zm - shore)
                reef = smooth(650, 700, zm)
                depth = depth * (1 - reef) - 25 * reef + 1.0 * smooth(15, 0, np.abs(zm - 660)) * (fbm2(xm / 8, xm * 0, 2, sd) > .5)
            else:
                f = fbm2(xm / 25, zm / 25, 3, sd + 16)
                depth = np.where(f > .52, .35, -1.5)
            H = H * (1 - sea) + depth * sea
            if B.get("headlands"):
                # rule: a coast has rocky headlands at the sides, so the sea is framed
                u = np.abs(xm / np.maximum(zm, 1))
                hl = 160 * mh_s ** 1.2 * smooth(.2, .45, u) * smooth(80, 300, zs)
                # night wave fix (knob seafix=0): max(H, 0) where there is no headland flattened the whole sea to the
                # water level -> no water at all, the beach read as a desert. Raise only where a headland stands.
                H = np.where(hl > 1e-6, np.maximum(H, hl), H) if self.KX.get("seafix", "1") == "1" else np.maximum(H, hl)
                if self.KX.get("rockhead", "1") == "1":
                    # night wave rule: the headlands are rock with a grassy top (they read as sand dunes - critic R26),
                    # the sand stays on the beach
                    mat = np.where(hl > 3.0, ROCK, mat)
        elif water == "harbour":
            zq = max(self.zwm, self.float_back) + 38 + 4 * fbm2(xm / 40, xm * 0, 2, sd)
            Hw = -4.0
            if self.wl < 0:
                # we stand on the near quay: water starts just behind the subjects
                near = self.zwm + 1.0
                harb = smooth(near, near + .2, zm) * (1 - smooth(zq, zq + .2, zm))
            else:
                harb = 1 - smooth(zq, zq + .2, zm)
            H = np.where(harb > .5, Hw, np.where(zm >= zq, 1.5 if self.wl == 0 else 0.0, H))
            mat = np.where((harb <= .5), QUAY, mat)
            # pier: a wooden deck from the far quay toward us at one side
            sg = 1 if sd % 2 == 0 else -1
            xp = sg * (self.xext + 7)
            pier = (np.abs(xm - xp) < 1.6) & (zm > zq - 22) & (zm < zq) & (harb > .5)
            H = np.where(pier, (1.5 if self.wl == 0 else 0.0) - .2, H)
            mat = np.where(pier, PIER, mat)
            self.quay = zq
        elif water == "swamp":
            f = fbm2(xm / 14, zm / 14, 3, sd + 17)
            pool = smooth(.5, .54, f) * smooth(1, 4, zs)
            if self.floaters:
                pool = np.maximum(pool, smooth(self.float_back + 4, self.float_back + 2, zm))
            H = H * (1 - pool) - .4 * pool + .08 * smooth(0, 6, zs)
            H = np.where(zs < 0, np.where(pool > .5, -.4, 0.0), H)
        if B.get("pond"):
            sg = 1 if sd % 2 == 0 else -1
            r = np.hypot((xm - sg * (self.xext + 14)) / 1.6, zm - self.zbm - 28) + 3 * fbm2(xm / 6, zm / 6, 2, sd)
            pond = 1 - smooth(9, 10, r)
            H = H * (1 - pond) - 1.0 * pond
        if self.uw:
            # rule: the seabed: sand dunes and ripples under the subjects, sloping away into the blue
            H = -self.lift / m + 1.2 * (fbm2(xm / 9, zm / 9, 3, sd + 18) - .45) * smooth(2, 12, zs) \
                - .12 * np.maximum(zs - 25, 0) + 6 * mh_s * smooth(30, 120, zs)
        if water in ("lake", "river", "river_z", "sea", "lagoon", "sea_ice", "harbour", "swamp") or B.get("pond"):
            self.wetH = H.copy()
        Hb = H.copy()
        self.Hb_units = Hb * m
        # ---- impostor dressing (secondary, never a prompted concept, starts behind the subjects)
        skip = self.skip
        tr = B.get("trees")
        lod = 700.0
        if tr and "trees" not in skip:
            kind, dens, start, cell = tr
            cover = lambda px, pz: smooth(.32, .5, vnoise(px / 160, pz / 160, sd + 21)) if dens < .6 else 1.0
            if self.biome == "lagoon":
                cover = lambda px, pz: 1.0
            hmax = 600 if self.b.get("snowline") is None or self.b["snowline"] < -1e8 else self.b["snowline"] - 20
            sel = (zs > start) & (zm < lod) & (np.abs(xm) < zm * .7 + 20)
            if self.b.get("cliff"):
                sel &= zs > 5
            kinds = {"mixed": [("conifer", (13, 24), (2.0, 3.2)), ("broad", (8, 13), (4.5, 6.5))],
                     "conifer": [("conifer", (12, 22), (1.8, 3.0))], "snowpine": [("conifer", (10, 18), (1.8, 2.8))],
                     "broad": [("broad", (7, 11), (4.5, 6.5))], "jungle": [],
                     "palm": [("palm", (7, 12), (2.2, 3.2))], "acacia": [("acacia", (5, 8), (4, 6))],
                     "dead": [("dead", (5, 9), (1.5, 2.5))]}[kind]
            for j, (kk, hr, rr) in enumerate(kinds):
                cl = cell * (1.0 if len(kinds) == 1 else 1.3)
                # rule: round-crowned impostors only far away (near, a heightfield crown reads as a green wall);
                # near trees are conifers (cones read fine) or real SDF hero trees
                nearlim = {"broad": 70.0 if self.biome != "jungle" else 45.0, "acacia": 250.0, "palm": 60.0}.get(kk, 0.0)
                sel_k = sel & (zs > nearlim) if nearlim else sel
                if not sel_k.any():
                    continue
                sel_ = sel
                sel = sel_k
                best, hid = self._scatter(xm, zm, Hb, sel, cl, dens / (1 if len(kinds) == 1 else 1.4), sd + 31 + 7 * j, kk, hr, rr, cover)
                up = best > H[sel]
                ii = np.nonzero(sel)
                Hs = H[sel]
                Hs[up] = best[up]
                H[sel] = Hs
                ms = mat[sel]
                ms[up] = {"conifer": CONIF, "broad": BROAD, "palm": PALM, "acacia": ACACIA, "dead": DEAD}[kk]
                mat[sel] = ms
                ax = aux[sel]
                ax[up] = hid[up]
                aux[sel] = ax
                tp = top[sel]
                tp[up] = best[up] - Hb[sel][up]
                top[sel] = tp
                sel = sel_
            lod = min(700.0, max(r_[0] for _, _, r_ in kinds) / (1.25 * self.dv)) if kinds else start
            if dens >= .3:
                # rule (LOD): far forests are a continuous lumpy canopy (single trees would be sub-pixel noise)
                far = (zm >= lod) & (np.abs(xm) < zm * .7)
                if self.biome == "lagoon":
                    far &= Hb > .3
                cov = smooth(.3, .45, fbm2(xm / 260, zm / 260, 3, sd + 22)) if dens < .8 else np.ones_like(xm)
                ok = far & (Hb > self.wl + .3) & (cov > .05)
                if self.b.get("snowline") is not None and self.b["snowline"] > -1e8:
                    ok &= Hb < self.b["snowline"] - 30
                lump = fbm2(xm / 9, zm / 9, 2, sd + 23) if self.biome != "jungle" else fbm2(xm / 16, zm / 16, 3, sd + 23)
                can = (16 if self.biome != "jungle" else 24) * cov * (.75 + .5 * lump) * smooth(lod, lod + 60, zm)
                H = np.where(ok, Hb + can, H)
                mat = np.where(ok & (can > 1), CONIF if kind in ("conifer", "snowpine", "mixed") else BROAD, mat)
                aux = np.where(ok & (can > 1), fbm2(xm / 7, zm / 7, 1, sd), aux)
                self.canopy = ok & (can > 1)
        if B.get("rocks") and "rocks" not in skip:
            sel = (zs > 6) & (zm < 500)
            best, hid = self._scatter(xm, zm, Hb, sel, 9.0, B["rocks"], sd + 41, "rock", (.5, 2.2), (1.0, 2.6))
            up = best > H[sel]
            Hs = H[sel]; Hs[up] = best[up]; H[sel] = Hs
            ms = mat[sel]; ms[up] = ROCK; mat[sel] = ms
        if self.uw:
            if "coral" not in skip:
                sel = ((zs > 2.5) | (np.abs(xm) > self.xext + 1.5)) & (zm < 120)
                best, hid = self._scatter(xm, zm, Hb, sel, 2.2, .55, sd + 51, "coral", (.3, 1.3), (.5, 1.1))
                up = best > H[sel]
                Hs = H[sel]; Hs[up] = best[up]; H[sel] = Hs
                ms = mat[sel]; ms[up] = CORAL; mat[sel] = ms
                ax = aux[sel]; ax[up] = hid[up]; aux[sel] = ax
            if "kelp" not in skip:
                sel = ((zs > 4) | (np.abs(xm) > self.xext + 2)) & (zm < 150)
                best, hid = self._scatter(xm, zm, Hb, sel, 2.6, .22, sd + 53, "kelp", (2.0, 6.5), (.25, .4))
                up = best > H[sel]
                Hs = H[sel]; Hs[up] = best[up]; H[sel] = Hs
                ms = mat[sel]; ms[up] = KELP; mat[sel] = ms
                ax = aux[sel]; ax[up] = hid[up]; aux[sel] = ax
        if B.get("corn") and "corn" not in skip:
            # rule: a cornfield = rows of tall stalks running away from the camera (strong perspective lines),
            # starting behind the subjects and at the frame sides; a stubble clearing where the subjects stand
            region = ((zs > 4) | ((np.abs(xm) > self.xext + .9) & (zs > -8))) & (zm < 420)
            fx = (xm / .76) % 1.0 - .5
            fz = (zm / .34) % 1.0 - .5
            plant = np.clip(1 - (np.abs(fz) / .5) ** 2, 0, 1) ** .25 * (.8 + .2 * vnoise(xm * 3, np.floor(zm / .34) * 7.3, sd + 62))
            stalk = np.clip(1 - (np.abs(fx) / .4) ** 2, 0, 1) ** .35 * np.where(zm < 150, plant, 1.0)
            ch = (2.1 + .35 * vnoise(xm * 3, zm / 1.3, sd + 61)) * stalk * (1 - .25 * smooth(150, 420, zm)) \
                + .35 * smooth(150, 420, zm)
            H = np.where(region, Hb + ch, H)
            mat = np.where(region & (ch > .2), CORN, mat)
            self.corn_end = 420
        if B.get("fields") and "corn" not in skip:
            # rule: farmland is a patchwork of fields (wheat, pasture, ploughed earth, rapeseed) with hedgerows
            fsel = (zs > (30 if not B.get("corn") else 0)) & (mat == GRASS) & (Hb > self.wl + .2) & (zm > (420 if B.get("corn") else 0))
            if self.b.get("snowline") is None:
                f1, f2, cid = worley2(xm[fsel] / 85, zm[fsel] / 55, sd + 71)
                mat_f = np.full(len(f1), CROP, np.int16)
                hedge = (f2 - f1) < .05
                Hs = H[fsel]
                Hs = np.where(hedge, Hs + 2.4 * (.8 + .4 * vnoise(xm[fsel] / 2, zm[fsel] / 2, sd)), Hs + np.where(cid < .3, .8, 0))
                mat_f[hedge] = HEDGE
                H[fsel] = Hs
                mat[fsel] = mat_f
                aux[fsel] = cid
        if (B.get("houses") or B.get("barns")) and "houses" not in skip:
            self._houses(xm, zm, zs, Hb, H, mat, aux, top)
        if water == "harbour" and "houses" not in skip:
            self._harbour_row(xm, zm, H, mat, aux, top)
        # ---- surface + maps
        self.H = H * m
        self.mat, self.aux, self.top = mat, aux, top * m
        self.Hm = H
        self.water = (H < self.wl) if self.wl > -1e8 else np.zeros(H.shape, bool)
        self.Hs = np.where(self.water, self.wl * m, self.H)
        self._maps(X, Z)
        self.trace.append("world: %s (%s%s) built in %.2fs" % (self.biome, self.tod, ", " + ",".join(sorted(self.skip)) + " skipped" if self.skip else "",
                                                             __import__("time").time() - t0))

    def _houses(self, xm, zm, zs, Hb, H, mat, aux, top):
        """village grammar: a road winds from the foreground to a village centre; houses (box + gable roof, one or two
        storeys) cluster around the centre and along the road, turned to face it; a church tower in the middle."""
        sd = self.seed
        sg = 1 if sd % 2 == 0 else -1
        vx, vz = sg * 60.0, self.zbm + 170.0
        if self.b.get("barns"):
            vx, vz = -sg * 90.0, self.zbm + 220.0
        self.village = (vx, vz)
        roadx = lambda z: vx * smooth(self.zbm + 20, vz, z) + 6 * np.sin(z / 40.0)
        sel = (zs > 25) & (zm < 900)
        x, z = xm[sel], zm[sel]
        cell = 20.0 if not self.b.get("barns") else 60.0
        ix, iz = np.floor(x / cell).astype(np.int64), np.floor(z / cell).astype(np.int64)
        best = np.full(len(x), -1e9)
        hid = np.zeros(len(x))
        tp = np.zeros(len(x))
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1):
                cx, cz = ix + dx, iz + dz
                px = (cx + .5 + .4 * (hash2(cx, cz, sd + 81) - .5)) * cell
                pz = (cz + .5 + .4 * (hash2(cx, cz, sd + 82) - .5)) * cell
                rd = np.abs(px - roadx(pz))
                dens = np.exp(-((px - vx) ** 2 + (pz - vz) ** 2) / (2 * 110.0 ** 2)) * .95 + .5 * smooth(30, 8, rd) * smooth(self.zbm + 40, self.zbm + 80, pz)
                if self.b.get("barns"):
                    dens = .25 * np.ones_like(px)
                ok = (hash2(cx, cz, sd + 83) < dens) & (rd > 7)
                ang = np.where(hash2(cx, cz, sd + 84) < .5, 0.0, math.pi / 2) + .15 * (hash2(cx, cz, sd + 85) - .5)
                a = 4.0 + 3.0 * hash2(cx, cz, sd + 86)
                bb = 2.8 + 1.4 * hash2(cx, cz, sd + 87)
                hw = np.where(hash2(cx, cz, sd + 88) < .5, 3.4, 6.2)
                if self.b.get("barns"):
                    a, bb, hw = a * 1.8, bb * 1.8, hw * 1.2
                lx = (x - px) * np.cos(ang) + (z - pz) * np.sin(ang)
                lz = -(x - px) * np.sin(ang) + (z - pz) * np.cos(ang)
                inside = ok & (np.abs(lx) < a) & (np.abs(lz) < bb)
                base = self.lookup(self.Hb_units, px * self.m, pz * self.m) / self.m
                inside &= base > self.wl + .3
                roof = .75 * bb * (1 - np.abs(lz) / bb)
                b = base + hw + roof
                better = inside & (b > best)
                best = np.where(better, b, best)
                hid = np.where(better, hash2(cx, cz, sd + 89) * .999 + 1e-4, hid)
                tp = np.where(better, base + hw, tp)
        # church: a tower with a spire at the centre (unless a building is prompted - already excluded by caller)
        if not self.b.get("barns"):
            dch = np.maximum(np.abs(x - vx), np.abs(z - vz))
            base_c = float(self.lookup(self.Hb_units, np.array([vx * self.m]), np.array([vz * self.m]))[0] / self.m)
            tower = np.where(dch < 3.2, base_c + 20 + np.where(dch < 3.2, 11 * (1 - dch / 3.2), 0), -1e9)
            better = tower > best
            best = np.where(better, tower, best)
            hid = np.where(better, .5, hid)
            tp = np.where(better, base_c + 20, tp)
        up = best > H[sel]
        Hs = H[sel]; Hs[up] = best[up]; H[sel] = Hs
        ms = mat[sel]; ms[up] = WALL; mat[sel] = ms
        ax = aux[sel]; ax[up] = hid[up]; aux[sel] = ax
        t_ = top[sel]; t_[up] = tp[up]; top[sel] = t_
        # the road itself (dirt / gravel)
        road = (np.abs(xm - roadx(zm)) < 2.6) & (zs > 3) & (mat != WALL) & (Hb > self.wl + .1)
        mat[road] = PATH
        H[road] = Hb[road]

    def _harbour_row(self, xm, zm, H, mat, aux, top):
        """a harbour front: a continuous row of tall narrow coloured houses with gables facing the water"""
        zq = self.quay
        q0 = 1.5 if self.wl == 0 else 0.0
        sel = (zm > zq + 5) & (zm < zq + 17)
        w = 6.5
        cx = np.floor(xm[sel] / w)
        lx = xm[sel] / w - cx - .5
        hw = 9 + 6 * hash2(cx.astype(np.int64), cx.astype(np.int64) * 0 + 1, self.seed + 91)
        roof = 4.5 * (1 - 2 * np.abs(lx))
        b = q0 + hw + roof
        Hs = H[sel]
        Hs = np.maximum(Hs, b)
        H[sel] = Hs
        mat[sel] = WALL
        aux[sel] = hash2(cx.astype(np.int64), cx.astype(np.int64) * 0 + 2, self.seed + 92) * .999 + 1e-4
        top[sel] = q0 + hw

    # ------------------------------------------------------------------ baked maps
    def _maps(self, X, Z):
        H = self.Hs
        NV, NU = H.shape
        # normals from the warped grid: x = u e^v, z = e^v
        dHu = np.gradient(H, axis=1) / self.du
        dHv = np.gradient(H, axis=0) / self.dv
        zz = Z
        uu = X / Z
        # tangents: Pu = (z, dHu, 0), Pv = (u z, dHv, z) ; normal = Pv x Pu (pointing up)
        Pu = np.stack([zz, dHu, np.zeros_like(zz)], -1)
        Pv = np.stack([uu * zz, dHv, zz], -1)
        N = np.cross(Pv, Pu)
        N /= np.linalg.norm(N, axis=-1, keepdims=True) + 1e-12
        N[N[..., 1] < 0] *= -1
        self.N = N
        # ambient occlusion from height minus local average (anisotropic: rows are longer than columns)
        rr = max(1, int(round(self.du / self.dv * 6)))
        bl1 = blur2(H, 3)
        bl2 = blur2(H, 14)
        cw = zz * self.du
        ao = 1 - .9 * np.clip((bl1 - H) / (cw * 6), 0, 1) - .5 * np.clip((bl2 - H) / (cw * 30), 0, 1)
        self.AO = np.clip(ao, .25, 1)
        # sun shadows: march the heightfield toward the sun from every (half-res) cell
        L = self.L
        lh = math.hypot(L[0], L[2]) + 1e-9
        lx, lz, tanv = L[0] / lh, L[2] / lh, L[1] / lh
        Hh = H[::2, ::2]
        Xh, Zh = X[::2, ::2], Z[::2, ::2]
        res = np.ones_like(Hh)
        dd = .05 * self.m
        while dd < 1500 * self.m:
            hx, hz = Xh + lx * dd, Zh + lz * dd
            hs = self.lookup(H, hx, hz)
            hs = np.where(hz < self.z0 * 2, 0.0 if not self.uw else hs, hs)
            res = np.minimum(res, np.clip(1 + 6 * (Hh + tanv * dd - hs) / dd, 0, 1))
            dd *= 1.4
        from scipy.ndimage import zoom
        sh = zoom(res, (NV / res.shape[0], NU / res.shape[1]), order=1)[:NV, :NU]
        self.SH = np.clip(sh, 0, 1)
        self.ALB = self._albedo(X / self.m, Z / self.m)
        # primary-ray tables: elevation slope of each grid point seen from the camera, running max per column
        A = np.clip((self.Hs - self.cam) / Z, -8, 8)
        self.A = A
        M = np.maximum.accumulate(A, axis=0)
        self.Mflat = (M.T + np.arange(NU)[:, None] * 32.0).ravel()

    def _albedo(self, xm, zm):
        B, sd = self.b, self.seed
        mat, aux, Hm, N = self.mat, self.aux, self.Hm, self.N
        c1, c2 = GROUND_PAL.get(B["ground"], GROUND_PAL["grass"])
        if self.season == "autumn" and B["ground"] in ("grass", "lawn", "alpine"):
            c1, c2 = (150, 145, 66), (122, 104, 50)
        f = fbm2(xm / 25, zm / 25, 4, sd + 100)[..., None]
        alb = lin(c1) * (1 - f) + lin(c2) * f
        if B["ground"] in ("grass", "alpine", "savanna", "lawn"):
            dry = smooth(.55, .7, fbm2(xm / 120, zm / 120, 3, sd + 101))[..., None]
            alb = alb * (1 - .45 * dry) + lin((158, 150, 82)) * .45 * dry
            # rule: valleys where water gathers are lusher
            lush = smooth(3.5, 6, self.flow)[..., None]
            alb = alb * (1 - .3 * lush) + lin((60, 110, 45)) * .3 * lush
        ny = N[..., 1]
        # rule: steep ground is bare rock; above the snow line (and on flat-enough slopes) lies snow
        rock = smooth(.82, .68, ny) if B["ground"] not in ("snow", "ice") else smooth(.6, .45, ny)
        if self.uw:
            rock = smooth(.6, .45, ny)
        rockc = lin((128, 122, 114)) if B["ground"] != "redsand" else lin((178, 96, 60))
        if B["ground"] == "basalt":
            rockc = lin((40, 38, 40))
        rr = rockc * (.75 + .5 * fbm2(xm / 6, zm / 6, 3, sd + 102))[..., None]
        if B.get("canyon") or B.get("style") == "mesa":
            # rule: sedimentary strata: horizontal colour bands in the rock
            band = np.sin(Hm * 1.3 + 2 * fbm2(xm / 40, zm / 40, 2, sd)) * .5 + .5
            rr = rr * (.8 + .35 * band[..., None]) * np.array([1, .95 - .1 * 0, .9])
        isg = (mat == GRASS)
        alb = np.where((isg | (mat == ROCK))[..., None], alb * (1 - rock[..., None]) + rr * rock[..., None], alb)
        alb[mat == ROCK] = rr[mat == ROCK]
        sl = B.get("snowline")
        if sl is not None:
            snow = smooth(sl - 30, sl + 30, Hm + 60 * (fbm2(xm / 80, zm / 80, 3, sd + 103) - .5)) * smooth(.45, .7, ny)
            if sl < -1e8:
                snow = smooth(.35, .55, ny) * np.ones_like(Hm)
            snowc = lin((242, 246, 252)) if B["ground"] != "ice" else lin((214, 234, 246))
            alb = alb * (1 - snow[..., None]) + snowc * snow[..., None]
            self.snowmap = snow
        else:
            self.snowmap = np.zeros_like(Hm)
        if B.get("crevasses"):
            f1, f2, _ = worley2(xm / 30, zm / 12, sd + 104)
            crev = smooth(.06, .02, f2 - f1) * smooth(5, 15, zm - self.zbm)
            alb = alb * (1 - crev[..., None]) + lin((40, 110, 170)) * crev[..., None]
        # vegetation impostors: per-instance hue variation, darker toward the bottom of each crown
        h = aux[..., None]
        tree_pal = {CONIF: ((38, 72, 42), (28, 58, 36)), BROAD: ((70, 118, 46), (98, 132, 52)), PALM: ((70, 130, 50), (90, 140, 55)),
                    ACACIA: ((96, 116, 52), (120, 128, 60)), DEAD: ((92, 80, 66), (70, 62, 52)), HEDGE: ((52, 92, 40), (62, 104, 44))}
        if self.season == "autumn":
            tree_pal[BROAD] = ((200, 110, 40), (215, 170, 60))
            tree_pal[HEDGE] = ((150, 110, 50), (120, 95, 45))
        if self.biome == "jungle":
            tree_pal[BROAD] = ((44, 104, 42), (70, 126, 44))
        for code, (a, b) in tree_pal.items():
            mk = mat == code
            if mk.any():
                cc = lin(a) * (1 - h[mk]) + lin(b) * h[mk]
                leaf = (.7 + .6 * vnoise(xm[mk] * 1.7, zm[mk] * 1.7, sd + 105))[:, None]
                alb[mk] = cc * leaf
        if getattr(self, "canopy", None) is not None:
            # canopy LOD: crown-sized light/dark clumps so a far forest is not a smooth green hill
            ck = self.canopy
            alb[ck] *= (.45 + .9 * fbm2(xm[ck] / 4, zm[ck] / 4, 3, sd + 109))[:, None]
        if self.season == "autumn":
            mk = mat == BROAD
            red = aux[mk] > .7
            tmp = alb[mk]
            tmp[red] = lin((170, 60, 35)) * (.7 + .6 * vnoise(xm[mk][red] * 1.7, zm[mk][red] * 1.7, sd))[:, None]
            alb[mk] = tmp
        if sl is not None and sl < -1e8:
            # rule: in snow, tree crowns carry snow on their upward-facing parts
            for code in (CONIF, BROAD, DEAD):
                mk = (mat == code)
                s = smooth(.55, .8, ny[mk]) * (vnoise(xm[mk] * 2, zm[mk] * 2, sd) > .35)
                alb[mk] = alb[mk] * (1 - s[:, None]) + lin((235, 240, 248)) * s[:, None]
        mk = mat == CORN
        if mk.any():
            ht = (Hm[mk] - self.Hb_units.reshape(Hm.shape)[mk] / self.m)
            tip = smooth(1.9, 2.3, ht)[:, None]
            cc = lin((96, 132, 52)) * (.7 + .6 * vnoise(xm[mk] * 4, zm[mk] * 2, sd + 106))[:, None]
            if self.season == "autumn":
                cc = lin((190, 165, 90)) * (.75 + .5 * vnoise(xm[mk] * 4, zm[mk] * 2, sd + 106))[:, None]
            alb[mk] = cc * (1 - tip) + lin((215, 190, 110)) * tip
        mk = mat == CROP
        if mk.any():
            pal = np.array([lin(c) for c in ((214, 182, 92), (110, 152, 62), (124, 96, 66), (230, 210, 70), (150, 170, 80), (96, 140, 58))])
            k = (aux[mk] * 6).astype(int) % 6
            cc = pal[k]
            plough = k == 2
            stripe = (np.sin(xm[mk] * 2.0 + zm[mk] * .3) > 0)
            cc[plough & stripe] *= .75
            alb[mk] = cc * (.85 + .3 * vnoise(xm[mk] / 6, zm[mk] / 6, sd + 107))[:, None]
        mk = mat == WALL
        if mk.any():
            alb[mk] = lin((220, 210, 190))   # actual wall / roof colours are decided per hit (needs the 3D position)
        mk = mat == PATH
        alb[mk] = lin((165, 145, 112)) * (.85 + .3 * vnoise(xm[mk] * 2, zm[mk] * 2, sd))[:, None]
        mk = mat == QUAY
        alb[mk] = lin((150, 146, 140)) * (.85 + .3 * vnoise(xm[mk] * 3, zm[mk] * 3, sd))[:, None]
        mk = mat == PIER
        alb[mk] = lin((120, 90, 62)) * (.8 + .4 * (np.sin(zm[mk] * 12) > -.8))[:, None]
        mk = mat == CORAL
        if mk.any():
            pal = np.array([lin(c) for c in ((236, 110, 90), (250, 170, 60), (180, 90, 200), (240, 200, 210), (90, 200, 190), (230, 80, 120))])
            alb[mk] = pal[(aux[mk] * 6).astype(int) % 6] * (.7 + .6 * vnoise(xm[mk] * 8, zm[mk] * 8, sd))[:, None]
        mk = mat == KELP
        if mk.any():
            alb[mk] = lin((96, 118, 36)) * (.6 + .6 * aux[mk])[:, None]
        if B.get("volcano") or B["ground"] == "basalt":
            # rule: volcanic ground: black basalt with glowing lava cracks
            f1, f2, _ = worley2(xm / 7, zm / 7, sd + 108)
            crack = smooth(.05, .015, f2 - f1) * smooth(4, 10, zm - self.zbm) * (fbm2(xm / 60, zm / 60, 2, sd) > .45)
            self.lava = crack
        else:
            self.lava = None
        return alb

    # ------------------------------------------------------------------ rendering hooks
    def cast(self, D):
        """first terrain hit along primary rays from the camera (0, cam, 0); exact per grid column"""
        Dz = np.maximum(D[:, 2], 1e-4)
        u = D[:, 0] / Dz
        s = D[:, 1] / Dz
        iu = np.clip(np.round((u - self.u[0]) / self.du).astype(np.int64), 0, self.NU - 1)
        k = np.searchsorted(self.Mflat, s + iu * 32.0) - iu * self.NV
        hit = (k < self.NV) & (D[:, 2] > 1e-4)
        k = np.clip(k, 1, self.NV - 1)
        A1, A2 = self.A[k - 1, iu], self.A[k, iu]
        fr = np.clip((s - A1) / np.maximum(A2 - A1, 1e-9), 0, 1)
        z = np.exp(self.v[k - 1] + fr * self.dv)
        return z / Dz, hit

    def sdf(self, P):
        """ground term for shadow / AO / normal rays near the subjects (a bound, not exact)"""
        h = self.lookup(self.Hs, P[:, 0], P[:, 2])
        h = np.where(P[:, 2] < self.z0, self.lookup(self.Hs, P[:, 0] * 0, P[:, 2] * 0 + self.z0), h)
        return (P[:, 1] - h) * .6

    def height_at(self, x, z):
        return self.lookup(self.Hb_units, np.asarray(x, float), np.asarray(z, float))

    def surface(self, P, D, t):
        """materials at terrain hits: (normal, albedo, spec, rough, water mask, baked shadow, baked ao, emission)"""
        m, sd = self.m, self.seed
        # rule: a hit on a near-vertical heightfield wall lies between two grid rows; look the material up half a
        # row further along the ray (inside the wall), not in the ground cell in front of it
        P = P.copy()
        Pin = P + D * (.5 * self.dv * np.maximum(P[:, 2], self.z0))[:, None]
        x, z = Pin[:, 0], Pin[:, 2]
        N = self.lookup(self.N, P[:, 0], P[:, 2])
        N /= np.linalg.norm(N, axis=-1, keepdims=True) + 1e-9
        alb = self.lookup(self.ALB, x, z)
        sh = self.lookup(self.SH, x, z)
        ao = self.lookup(self.AO, x, z)
        mat = self.lookup(self.mat, x, z, nearest=True)
        aux = self.lookup(self.aux, x, z, nearest=True)
        xm, zm, ym = x / m, z / m, P[:, 1] / m
        dist = t / m
        near = dist < 40
        em = np.zeros(len(P))
        spec, rough = SPEC[mat].copy(), ROUGH[mat].copy()
        g = self.b["ground"]
        if near.any():
            # rule: near ground shows fine texture (grass blades, sand grain, pebbles); it fades out with distance
            k = np.clip(1 - dist[near] / 40, 0, 1)[:, None]
            xn, zn = xm[near], zm[near]
            if g in ("grass", "lawn", "alpine", "savanna", "forest", "jungle", "swamp", "rocky"):
                bl = vnoise(xn * 38, zn * 9, sd + 120) * .6 + vnoise(xn * 9, zn * 38, sd + 121) * .4
                tex = .72 + .5 * bl
            elif g in ("sand", "redsand", "seabed", "dirt"):
                tex = .9 + .2 * vnoise(xn * 30, zn * 30, sd + 122)
            else:
                tex = .88 + .25 * vnoise(xn * 12, zn * 12, sd + 123)
            gm = (mat[near] == GRASS)
            a = alb[near]
            a[gm] = a[gm] * (1 - k[gm]) + a[gm] * tex[gm, None] * k[gm]
            alb[near] = a
            if self.b.get("flowers") and "flowers" not in self.skip and self.tod != "night":
                cs = .09
                ci = np.floor(np.stack([xn, zn], -1) / cs).astype(np.int64)
                hh = hash2(ci[:, 0], ci[:, 1], sd + 124)
                fr = np.stack([xn, zn], -1) / cs - ci - .5
                dot = gm & (hh > .94) & ((fr ** 2).sum(-1) < .1) & (k[:, 0] > .2)
                pal = np.array([lin((250, 250, 245)), lin((245, 215, 70)), lin((235, 120, 150)), lin((180, 140, 230))])
                pick = (hash2(ci[:, 0], ci[:, 1], sd + 125) * 4).astype(int) % 4
                a = alb[near]
                a[dot] = pal[pick[dot]]
                alb[near] = a
            if "cracks" in self.simfx:
                from .sim.worldfx import cracks as _wcracks
                a_, n_ = _wcracks(alb[near], N[near], xn, zn, k)
                alb[near], N[near] = a_, n_
            elif g in ("sand", "seabed", "redsand") or self.b.get("dunes"):

                # rule: wind / wave ripples in sand: a sine ridge pattern bent by noise, as a normal perturbation
                ph = xn * 5.5 + zn * 2.2 + 3 * vnoise(xn / 2, zn / 2, sd + 126)
                amp = .22 * k[:, 0]
                Nn = N[near]
                Nn[:, 0] += amp * np.cos(ph) * .9
                Nn[:, 2] += amp * np.cos(ph) * .35
                N[near] = Nn / np.linalg.norm(Nn, axis=-1, keepdims=True)
        # houses: walls with windows and a door band, roofs with tile rows
        rk = ((mat == GRASS) | (mat == ROCK)) & (N[:, 1] < .6) & (dist < 400)
        if rk.any():
            # rule: steep rock faces: cracked, layered stone (3D texture on the face), lichen-dark streaks
            lat = np.where(np.abs(N[rk][:, 0]) > np.abs(N[rk][:, 2]), zm[rk], xm[rk])
            yy = ym[rk]
            rc = lin((118, 110, 100)) if self.b["ground"] not in ("redsand",) else lin((170, 95, 60))
            if self.b["ground"] == "basalt":
                rc = lin((52, 50, 52))
            f = fbm2(lat / 2.5, yy / 1.2, 4, sd + 131)
            crack = smooth(.04, 0, np.abs(vnoise(lat / 1.4, yy / 3, sd + 132) - .5))
            strata = .5 + .5 * np.sin(yy * 2.2 + 2 * f)
            a = rc * (.35 + .9 * f + .15 * strata)[:, None] * (1 - .6 * crack)[:, None]
            streak = smooth(.55, .75, vnoise(lat * 1.5, yy / 8, sd + 133))
            alb[rk] = a * (1 - .35 * streak)[:, None]
        cm = mat == CORN
        if cm.any():
            # corn plants: green leaves with dark gaps, drier leaves low down, pale yellow tassels on top
            lat = np.where(np.abs(N[cm][:, 0]) > np.abs(N[cm][:, 2]), zm[cm], xm[cm])
            hy = ym[cm] - self.lookup(self.Hb_units, x[cm], z[cm]) / m
            lf = vnoise(lat * 11 + hy * 3, hy * 6, sd + 128) * .6 + vnoise(lat * 27, hy * 2.5, sd + 129) * .4
            base = lin((88, 128, 46)) if self.season != "autumn" else lin((190, 165, 90))
            a = base * (.45 + .9 * lf)[:, None]
            a = np.where((lf < .33)[:, None], a * .35, a)
            dry = smooth(.9, .2, hy)[:, None] * .5
            a = a * (1 - dry) + lin((150, 130, 80)) * dry * (.6 + .5 * lf)[:, None]
            tip = smooth(1.95, 2.15, hy)[:, None]
            a = a * (1 - tip) + lin((222, 200, 120)) * tip
            alb[cm] = a
        km = mat == KELP
        if km.any():
            # kelp: long blades, banded, translucent-looking (brighter toward the light)
            hy = ym[km] - self.lookup(self.Hb_units, x[km], z[km]) / m
            band = .65 + .5 * vnoise(xm[km] * 6, hy * 2.5, sd + 134)
            alb[km] = alb[km] * band[:, None] * (.7 + .15 * hy)[:, None]
            em[km] = .08
        wm = mat == WALL
        if wm.any():
            hsh = aux[wm]
            topy = self.lookup(self.top, x[wm], z[wm], nearest=True) / m
            roof = (ym[wm] > topy - .05) & (N[wm][:, 1] > .25)
            wpal = np.array([lin(c) for c in ((236, 226, 206), (226, 200, 150), (210, 170, 130), (240, 240, 235), (190, 120, 90), (160, 180, 200), (225, 190, 110))])
            rpal = np.array([lin(c) for c in ((168, 72, 52), (120, 60, 48), (90, 90, 100), (150, 90, 60))])
            wc = wpal[(hsh * 7).astype(int) % 7]
            if self.b.get("barns"):
                wc = np.where((hsh < .6)[:, None], lin((160, 50, 40)), wc)
            rc = rpal[(hsh * 13).astype(int) % 4] * (.85 + .2 * (np.sin(ym[wm] * 25) > 0))[:, None]
            if self.b.get("ground") == "snow":
                # night wave rule: in a snowy world the roofs carry snow (slopes facing up), eaves keep a dark edge
                sn = np.clip(smooth(.35, .6, N[wm][:, 1]), 0, 1)[:, None]
                rc = rc * (1 - sn) + lin((235, 240, 248)) * sn
            lat = np.where(np.abs(N[wm][:, 0]) > np.abs(N[wm][:, 2]), zm[wm], xm[wm])
            wx = (lat / 2.4) % 1.0
            wy = ((ym[wm] - (topy - 6.2)) / 2.9) % 1.0
            win = (~roof) & (wx > .3) & (wx < .7) & (wy > .35) & (wy < .8) & (N[wm][:, 1] < .5)
            col = np.where(roof[:, None], rc, wc)
            lit = (hash2(np.floor(lat / 2.4).astype(np.int64), np.floor(ym[wm] / 2.9).astype(np.int64), sd + 127) > .45)
            col[win] = lin((50, 60, 72)) if self.tod != "night" else np.where(lit[win, None], lin((255, 200, 120)), lin((30, 30, 40)))
            a = alb[wm]
            alb[wm] = col
            if self.tod == "night":
                e = em[wm]
                e[win & lit] = .9
                em[wm] = e
            s_, r_ = spec[wm], rough[wm]
            s_[win], r_[win] = .7, .15
            spec[wm], rough[wm] = s_, r_
        # rule: impostor trees: below the crown is the dark shaded trunk zone (so crowns read as crowns, not hedges)
        tm_ = np.isin(mat, (BROAD, ACACIA, CONIF, DEAD, PALM))
        if tm_.any():
            th = np.maximum(self.lookup(self.top, x[tm_], z[tm_], nearest=True), 1e-6)
            rel = (P[tm_, 1] - self.lookup(self.Hb_units, x[tm_], z[tm_])) / th
            cut = np.select([mat[tm_] == BROAD, mat[tm_] == ACACIA, mat[tm_] == PALM, mat[tm_] == DEAD], [.26, .7, .8, 1.1], .06)
            under = rel < cut
            a = alb[tm_]
            trunk = lin((52, 40, 30)) * (.6 + .5 * (np.sin(xm[tm_] * 9) > .3))[:, None]
            a[under] = a[under] * .25 * 0 + trunk[under] * (.35 + .65 * np.clip(rel[under] / np.maximum(cut[under], 1e-6), 0, 1))[:, None] ** 2
            alb[tm_] = a
            # crowns are darker toward their lower edge (self-shadowing)
            a = alb[tm_]
            a[~under] *= (.55 + .45 * np.clip((rel[~under] - cut[~under]) / .4, 0, 1))[:, None]
            alb[tm_] = a
        water = self.water_mask(P)
        if self.lava is not None:
            lv = self.lookup(self.lava, x, z)
            em = np.maximum(em, lv * 1.6)
            alb = alb * (1 - lv[:, None]) + lin((255, 110, 30)) * lv[:, None]
        if self.rain:
            # rule: rain makes the ground darker and glossy
            alb *= .75
            spec = np.maximum(spec, .35)
            rough = np.minimum(rough, .3)
        return N, alb, spec, rough, water, sh, ao, em

    @property
    def refl_k(self):
        return {"lagoon": .45, "swamp": .25, "harbour": .6}.get(self.b.get("water"), .85)

    def water_mask(self, P):
        if self.wl < -1e8:
            return np.zeros(len(P), bool)
        return (self.lookup(self.H, P[:, 0], P[:, 2]) < self.wl * self.m) & (np.abs(P[:, 1] - self.wl * self.m) < .02 * self.m + 1e-3)

    def water_color(self, P, base_light):
        """rule: water colour = the bottom seen through the water (red absorbed first, so shallow sand turns
        turquoise and depth turns blue-green) + scattered light; foam where it is very shallow"""
        m = self.m
        depth = np.maximum(self.wl - self.lookup(self.H, P[:, 0], P[:, 2]) / m, 0)
        clar = {"lagoon": .55, "sea": .5, "swamp": .15}.get(self.b.get("water"), .35)
        sig = np.array([.45, .11, .07]) / clar
        bot = self.lookup(self.ALB, P[:, 0], P[:, 2]) * .45
        tr = np.exp(-depth[:, None] * sig * 2)
        scat = np.array([.02, .09, .11]) if self.b.get("water") != "swamp" else np.array([.04, .05, .025])
        c = bot * tr + scat * (1 - tr)
        foam = (depth < .12) & (vnoise(P[:, 0] / m * 3, P[:, 2] / m * 3, self.seed + 130) > .45)
        c[foam] = lin((235, 240, 240))
        if self.b.get("water") == "swamp":
            # rule: swamp water is covered in patches of duckweed / algae
            xm, zm = P[:, 0] / m, P[:, 2] / m
            pt = smooth(.42, .55, fbm2(xm * 1.2, zm * 1.2, 3, self.seed + 135)) * (.7 + .3 * vnoise(xm * 9, zm * 9, self.seed))
            c = c * (1 - pt[:, None]) + lin((80, 112, 40)) * pt[:, None] * 1.4
        return c * base_light

    def reflect(self, P, R, sky_fn):
        """mirror rays from water. A reflected camera ray stays (almost) in its grid column, so it is scanned row
        by row from the water point: blocks of rows whose max height is below the ray are skipped; inside a
        candidate block every row is tested (exact per row, no stride aliasing)."""
        n = len(P)
        out = sky_fn(R)
        if not hasattr(self, "_bmax"):
            BS = 16
            nb = (self.NV + BS - 1) // BS
            pad = np.full((nb * BS, self.NU), -1e9)
            pad[:self.NV] = self.Hs
            self._bmax = pad.reshape(nb, BS, self.NU).max(1)
            self._BS, self._nb = BS, nb
        BS, nb = self._BS, self._nb
        zc = np.maximum(P[:, 2], self.z0)
        iu = np.clip(np.round((P[:, 0] / zc - self.u[0]) / self.du).astype(np.int64), 0, self.NU - 1)
        kw = np.clip(((np.log(zc) - self.v[0]) / self.dv).astype(np.int64) + 1, 0, self.NV - 1)
        sl = R[:, 1] / np.maximum(R[:, 2], 1e-4)
        y0 = P[:, 1]
        zrow = np.exp(self.v)
        hitk = np.full(n, -1)
        alive = (R[:, 2] > 1e-4)
        for b in range(kw.min() // BS, nb):
            k0 = b * BS
            cand = alive & (b >= kw // BS)
            if not cand.any():
                continue
            zk0 = zrow[min(k0, self.NV - 1)]
            ci = np.nonzero(cand)[0]
            yr = y0[ci] + sl[ci] * (np.maximum(zk0, zc[ci]) - zc[ci])
            ci = ci[self._bmax[b, iu[ci]] >= yr]
            if not len(ci):
                continue
            for j in range(BS):
                k = k0 + j
                if k >= self.NV:
                    break
                ok = (k >= kw[ci]) & (hitk[ci] < 0)
                if not ok.any():
                    continue
                cj = ci[ok]
                hrow = self.Hs[k, iu[cj]]
                h = hrow >= y0[cj] + sl[cj] * (zrow[k] - zc[cj])
                hitk[cj[h]] = k
            alive &= hitk < 0
            if not alive.any():
                break
        hi = hitk >= 0
        if hi.any():
            k, u_ = hitk[hi], iu[hi]
            zz = zrow[k]
            Q = np.stack([self.u[u_] * zz, self.Hs[k, u_], zz], -1)
            a = self.ALB[k, u_]
            Nq = self.N[k, u_]
            dif = np.clip(Nq @ self.L, 0, 1) * self.SH[k, u_]
            c = a * (self.sunc * self.sun_i * dif[:, None] + (self.zen * .6 + self.hor * .4) * self.amb * self.AO[k, u_][:, None])
            tt = np.linalg.norm(Q - P[hi], axis=-1) + np.linalg.norm(P[hi] - np.array([0, self.cam, 0]), axis=-1)
            out[hi] = self.fog(c, tt, R[hi], Q)
        return out

    # ------------------------------------------------------------------ light, sky, fog
    def light(self, zen, hor, sunc, sun_i, amb):
        """the world may change the light: overcast / rain / snow dim the sun and grey the sky, underwater is blue"""
        if self.uw:
            zen, hor = lin((40, 150, 190)), lin((12, 70, 105))
            sunc = lin((200, 240, 255))
            sun_i, amb = 2.2, .9
        elif self.overcast:
            g = .8 if self.tod == "day" else .35
            zen, hor = lin((128, 134, 146)) * g, lin((178, 182, 190)) * g
            sunc = lin((235, 238, 245))
            sun_i, amb = sun_i * .3, amb * 1.35
        if self.storm and self.tod != "night":
            # the value plan of a storm painting: the sky is the darkest big mass (slate, heavier at the top), the land and
            # sea under it fall into low values, the sun is nearly gone - so anything lit (a lighthouse lamp, a white
            # wave crest, a window) becomes the lightest note in the picture
            zen, hor = lin((50, 56, 68)), lin((132, 138, 148))   # (a lighter break low on the horizon)
            sunc = lin((220, 226, 236))
            sun_i, amb = sun_i * .3, amb * .75
        if self.fog_w and not self.uw:
            g = 1 if self.tod == "day" else .3 if self.tod == "night" else .7
            hor = lin((196, 200, 206)) * g
            zen = zen * .35 + hor * .65
            sun_i, amb = sun_i * .55, amb * 1.2
            self.overcast = True
        if self.aurora and self.tod == "night":
            amb *= 1.4
            zen = zen * .6 + lin((20, 60, 50)) * .4
        if self.b.get("volcano"):
            hor = hor * .7 + lin((200, 120, 90)) * .3
        self.zen, self.hor, self.sunc, self.sun_i, self.amb = zen, hor, sunc, sun_i, amb
        return zen, hor, sunc, sun_i, amb

    def sky(self, D):
        zen, hor, sunc, L = self.zen, self.hor, self.sunc, self.L
        sd, m = self.seed, self.m
        up = np.clip(D[:, 1], -1, 1)
        if self.uw:
            # rule: under water the "sky" is the water column: bright toward the surface, deep blue below
            k = np.clip(up * 1.6 + .25, 0, 1)[:, None]
            col = hor * (1 - k) + zen * k
            col = col * (1 + 1.5 * np.clip(up - .55, 0, 1)[:, None] ** 1.5 * 4)
            return col * np.clip(1 + up * .6, .35, 2)[:, None]
        sky = hor + (zen - hor) * np.clip(up * 2.2, 0, 1)[:, None] ** .8
        sd_ = np.clip(D @ L, 0, 1)
        if self.tod == "sunset":
            # rule: at sunset the band near the horizon glows warm, most strongly on the sun's side
            Lh = np.array([L[0], 0, L[2]]) / (math.hypot(L[0], L[2]) + 1e-9)
            side = np.clip(D @ Lh, -1, 1) * .5 + .5
            band = np.exp(-np.maximum(up, 0) / .12)[:, None]
            sky = sky + lin((255, 140, 80)) * .55 * band * (.35 + .65 * side[:, None]) - lin((60, 30, 0)) * .1 * (1 - band)
        if not self.overcast:
            sky = sky + sunc * (sd_ ** 400 * 6 + sd_ ** 8 * .25)[:, None] * (0 if self.tod == "night" else 1)
        if self.tod == "night":
            # stars: hashed cells on the direction sphere, a faint milky-way band, a moon with maria, a halo
            az = np.arctan2(D[:, 0], D[:, 2])
            el = np.arcsin(np.clip(up, -1, 1))
            ci, cj = np.floor(az * 260).astype(np.int64), np.floor(el * 260).astype(np.int64)
            hs = hash2(ci, cj, sd + 140)
            fx, fy = az * 260 - ci - .5, el * 260 - cj - .5
            star = (hs > .985) * np.exp(-(fx * fx + fy * fy) * 14) * (hash2(ci, cj, sd + 141) * 1.5 + .2)
            nrm = np.array([.35, .75, .56])
            mw = np.exp(-(D @ nrm) ** 2 / .02) * fbm2(az * 6, el * 6, 4, sd + 142)
            sky = sky + (star[:, None] * .9 + mw[:, None] * .06 * lin((200, 200, 230))) * np.clip(up * 5, 0, 1)[:, None] * (0 if self.overcast else 1)
            # (wave 14 stage3d, p3moon: the moon sits well inside the frame - at .28 it was sliced by the side edge)
            Mv = np.array([-(.19 if self.KX.get("p3moon", "1") == "1" else .28) * (1 if L[0] > 0 else -1), .32, 1.0])
            Mv /= np.linalg.norm(Mv)
            md = D @ Mv
            ang = np.arccos(np.clip(md, -1, 1))
            disc = smooth(.036, .032, ang)
            mt = .8 + .25 * fbm2(D[:, 0] * 90, D[:, 1] * 90, 3, sd + 143)
            if not self.overcast and not self.moon_prompted:
                sky = sky + lin((250, 245, 225)) * (disc * mt * 1.8)[:, None] + lin((140, 150, 190)) * (np.exp(-ang / .12) * .12)[:, None]
            if self.aurora:
                # rule: aurora = folded curtains just above the horizon: green at the lower edge, fading to violet
                # upward, with fine vertical rays
                base = .06 + .1 * fbm2(az * 1.3, az * 0 + 5, 3, sd + 144)
                h = el - base
                curtain = np.where(h > -.01, np.exp(-np.maximum(h, 0) / .14), 0) * smooth(-.01, .005, h)
                rays = (.35 + .65 * vnoise(az * 160, az * 0 + 1, sd + 145)) ** 2
                fold = .5 + .5 * np.sin(az * 5 + 4 * fbm2(az, az * 0, 2, sd + 146))
                col = lin((60, 255, 140)) * (1 - smooth(.02, .25, h))[:, None] + lin((170, 70, 230)) * smooth(.02, .25, h)[:, None]
                sky = sky + col * (curtain * rays * (.4 + .9 * fold) * 1.1)[:, None]
        # clouds: a layer at ~1.8 km; density from fbm, self-shadowing toward the sun (darker bases, bright edges)
        ku = up > .004
        if ku.any():
            Dk = D[ku]
            tt = 1800.0 / Dk[:, 1]
            cx, cz = Dk[:, 0] * tt / 2600, Dk[:, 2] * tt / 2600
            cov = .44 if not self.overcast else .18
            if self.tod == "night" and not self.overcast:
                cov = .6
            den = fbm2(cx, cz, 5, sd + 150)
            a = smooth(cov, cov + .22, den)
            den2 = fbm2(cx + L[0] * .06, cz + L[2] * .06, 4, sd + 150)
            shade = 1 - .6 * smooth(cov, cov + .35, den2)
            if self.tod == "sunset":
                lit = lin((255, 170, 120)) * 1.3
                dark = lin((110, 80, 120))
            elif self.tod == "night":
                lit, dark = lin((90, 100, 130)) * .5, lin((20, 24, 40))
            elif self.overcast:
                lit, dark = hor * 1.15, hor * .55
            else:
                lit, dark = lin((255, 252, 245)) * 1.15, lin((150, 160, 180))
            cc = dark * (1 - shade[:, None]) + lit * shade[:, None]
            fade = smooth(.004, .09, Dk[:, 1]) * (1 - .4 * np.exp(-tt / 9000))
            al = (a * fade * (.95 if not self.overcast else 1.0))[:, None]
            cir = smooth(.55, .8, fbm2(cx * .4, cz * 3.5, 4, sd + 151)) * smooth(.05, .3, Dk[:, 1]) * (.35 if self.tod != "night" else .1) * (not self.overcast)
            s_ = sky[ku] * (1 - al) + cc * al
            s_ = s_ + (lit * .5 - s_ * .3) * cir[:, None]
            sky[ku] = s_
        if self.b.get("volcano"):
            # a smoke plume rising from the crater, drifting sideways
            xv, zv = self.volc
            Pv = np.array([xv, 760.0, zv])
            dirv = Pv / np.linalg.norm(Pv)
            az0 = math.atan2(dirv[0], dirv[2])
            az = np.arctan2(D[:, 0], D[:, 2])
            el0 = math.asin(dirv[1])
            el = np.arcsin(np.clip(up, -1, 1))
            hh = el - el0
            wdt = .015 + .5 * np.maximum(hh, 0)
            off = az - az0 - .6 * np.maximum(hh, 0) ** 1.3
            plume = smooth(1, .3, np.abs(off) / wdt) * smooth(-.002, .01, hh) * (.55 + .45 * fbm2(az * 30, el * 30, 4, sd + 152))
            sky = sky * (1 - .85 * plume[:, None]) + lin((95, 88, 86)) * .85 * plume[:, None]
        return sky

    def fog(self, c, t, D, P):
        """aerial perspective: exponential haze thinning with altitude, tinted toward the sun; humid worlds and
        foggy weather are thicker; valleys below a cliff hold a layer of mist; under water light is absorbed
        (red first) and scattered blue-green"""
        m = self.m
        tm = t / m
        if self.uw:
            sig = np.array([.11, .045, .032]) * 1.4
            tr = np.exp(-tm[:, None] * sig)
            depthk = np.clip(1 + D[:, 1] * .8, .3, 1.6)[:, None]
            wc = self.hor * depthk * 1.1
            return c * tr + wc * (1 - tr)
        vis = self.b.get("haze", 2600)
        air = float(self.KX.get("p3air", ".6"))
        if air > 0 and not (self.fog_w or self.rain or self.snowing):
            # wave 14 (stage3d, knob p3air=0 off): aerial perspective as a painter's value plan - the land behind the
            # subject steps back in planes: hills a few hundred metres off already lose a third of their contrast to
            # the sky colour, far ranges keep only their silhouette (the haze was so thin that a range 500 m away
            # was as dark and saturated as the foreground: a murky brown wall)
            air_k = 1.6 * air
        else:
            air_k = 0.0
        if self.fog_w:
            vis = 90
        elif self.rain or self.snowing:
            vis = 700
        k = np.clip(D[:, 1] * tm / 400, -30, 30)
        avg = np.where(np.abs(k) > 1e-4, (1 - np.exp(-k)) / np.where(np.abs(k) > 1e-4, k, 1), 1)
        od = tm / vis * np.clip(avg, 0, 5)
        if air_k:
            # (capped: a far range keeps at least ~55% of its contrast - the silhouette stays, it never dissolves)
            od = od + np.minimum(od * air_k, .6)
        if self.b.get("mist") or self.b.get("humid") or self.fog_w:
            # low mist: dense near the ground level of the far land (valley floor) and thin above
            my = getattr(self, "mist_y", 0.0)
            yy = P[:, 1] / m
            patchy = .5 + .7 * fbm2(P[:, 0] / m / 60, P[:, 2] / m / 60, 3, self.seed + 136)
            od = od + smooth(my + 40, my, yy) * smooth(20, 200, tm) * (.9 if self.b.get("cliff") else .18) * patchy
        f = 1 - np.exp(-od)
        sd_ = np.clip(D @ self.L, 0, 1)
        hz = self.hor[None, :] * (1 + .0 * sd_[:, None]) + self.sunc[None, :] * (sd_ ** 6 * (.6 if self.tod == "sunset" else .25))[:, None] * (0 if self.overcast else 1)
        if self.tod == "night":
            hz = self.hor[None, :] * np.ones((len(t), 1))
        return c * (1 - f[:, None]) + hz * f[:, None]

    def light_mod(self, P):
        """direct-light modulation at surface points: underwater caustics (focused ripple light)"""
        if not self.uw:
            return 1.0
        m = self.m
        x, z = P[:, 0] / m, P[:, 2] / m
        wx = x + .6 * vnoise(x * .7, z * .7, self.seed + 160)
        wz = z + .6 * vnoise(x * .7 + 9, z * .7, self.seed + 161)
        r1 = 1 - np.abs(2 * vnoise(wx * 1.6, wz * 1.6, self.seed + 162) - 1)
        r2 = 1 - np.abs(2 * vnoise(wx * 2.3 + 3, wz * 2.3, self.seed + 163) - 1)
        ca = r1 ** 8 + r2 ** 8
        return .45 + 1.8 * ca

    def godrays(self, D, t):
        """under water: light shafts from the surface (volumetric: sample the shaft pattern along each ray)"""
        m = self.m
        n = len(D)
        acc = np.zeros(n)
        tmax = np.minimum(np.where(np.isfinite(t), t, 1e9), 30 * m)
        Ls = np.array([self.L[0] * .3, 1.0, self.L[2] * .3])
        Ls /= np.linalg.norm(Ls)
        for i in range(8):
            tt = tmax * (i + .5) / 8
            P = np.array([0, self.cam, 0]) + D * tt[:, None]
            ys = 12 * m
            k = (ys - P[:, 1]) / Ls[1]
            sx, sz = (P[:, 0] + Ls[0] * k) / m, (P[:, 2] + Ls[2] * k) / m
            pat = vnoise(sx * .55, sz * .55, self.seed + 170)
            pat = smooth(.55, .85, pat) * (.5 + .5 * vnoise(sx * 2, sz * 2, self.seed + 171))
            acc += pat * np.exp(-tt / m * .08) * smooth(-14 * m, 6 * m, P[:, 1])
        return acc / 8 * (tmax / (30 * m))

    def post(self, img, depth, ids, D):
        """screen-space weather and water particles on the final (linear-ish, 0..1) image (n, n, 3)"""
        from PIL import Image, ImageDraw, ImageFilter
        n = img.shape[0]
        rng = np.random.RandomState(self.seed + 7)
        if self.uw:
            # bubbles: a few rising columns of small spheres with a bright rim
            ov = Image.new("RGBA", (n, n), (0, 0, 0, 0))
            dr = ImageDraw.Draw(ov)
            for col in range(rng.randint(2, 5)):
                x0 = rng.uniform(.05, .95) * n
                y = n * rng.uniform(.6, 1.0)
                r0 = n * .004
                while y > 0:
                    r = r0 * rng.uniform(.6, 1.6) * (1 + (n - y) / n)
                    x = x0 + np.sin(y / n * 20 + col) * n * .01
                    dr.ellipse([x - r, y - r, x + r, y + r], outline=(220, 245, 255, 150), width=max(1, int(r / 3)))
                    dr.ellipse([x - r * .5, y - r * .6, x - r * .1, y - r * .2], fill=(255, 255, 255, 170))
                    y -= r * rng.uniform(3, 8)
            a = np.asarray(ov).astype(float) / 255
            img = img * (1 - a[..., 3:]) + a[..., :3] * a[..., 3:]
            yy, xx = np.mgrid[0:n, 0:n] / n - .5
            img = img * (1 - .35 * (xx ** 2 + yy ** 2))[..., None]
        if self.rain:
            # rain: thin bright slanted streaks (longer near), plus a cool desaturating veil
            ov = Image.new("L", (n, n), 0)
            dr = ImageDraw.Draw(ov)
            ang = rng.uniform(-.25, .1)
            for _ in range(int(n * 1.6)):
                x, y = rng.uniform(-.1, 1.1) * n, rng.uniform(0, 1) * n
                ln = rng.uniform(.02, .07) * n
                dr.line([x, y, x + ang * ln, y + ln], fill=int(rng.uniform(40, 110)), width=1)
            a = np.asarray(ov.filter(ImageFilter.GaussianBlur(.6))).astype(float)[..., None] / 255
            lum = img.mean(-1, keepdims=True)
            img = img * .82 + lum * .18
            img = img * (1 - a) + .85 * a
        if self.snowing:
            ov = Image.new("L", (n, n), 0)
            dr = ImageDraw.Draw(ov)
            for _ in range(int(n * .9)):
                x, y = rng.uniform(0, 1) * n, rng.uniform(0, 1) * n
                r = rng.uniform(.6, 1.0) ** 6 * n * .008 + .6
                dr.ellipse([x - r, y - r, x + r, y + r], fill=int(rng.uniform(150, 255)))
            a = np.asarray(ov.filter(ImageFilter.GaussianBlur(.8))).astype(float)[..., None] / 255
            img = img * (1 - a) + .97 * a
        return img

    # ------------------------------------------------------------------ hero dressing objects
    def hero_objects(self, Obj, objs):
        """a few real SDF trees (generator family models) at the sides, 22-70 m away, never covering a subject.
        rule (speed): only round-crowned trees / palms / acacias (their overhangs need real geometry); conifers stay
        impostor cones (a hero conifer's needle SDF costs more than the whole rest of the picture)"""
        names = self.b.get("hero")
        if not names or "trees" in self.skip or self.KX.get("hero", "1") != "1":
            return []
        from pydraw.open_vocab import family_model
        rng = np.random.RandomState(self.seed + 11)
        m = self.m
        subs = []
        for o in objs:
            zc = max(o.base[2], .3)
            a_ = math.sqrt(max(((o.radius / o.scale - .15) / .5) ** 2 - 1, 0) / 2)   # aspect back from the bound radius
            hw_ = .55 * o.scale * max(a_, .6)
            subs.append(((o.base[0] - hw_) / zc, (o.base[0] + hw_) / zc))
        out = []
        sides = [-1, 1] if rng.rand() < .5 else [1, -1]
        for i, nm in enumerate(names[:3]):
            fm = family_model(nm)
            if fm is None:
                continue
            fn, asp = fm
            for _ in range(12):
                zm_ = self.zbm + rng.uniform(22, 70) * (1.6 if self.biome == "savanna" else 1.0)
                hh = rng.uniform(.75, 1.15) * {"acacia": 8, "coconut palm": 11, "palm": 12, "willow": 10, "birch": 13, "spruce": 16}.get(nm, 12)
                # rule: hero trees frame the picture near its edges, whole (crown inside the frame), never covering a subject
                if (hh - self.cam / m) / zm_ > .4 and not ("palm" in nm and self.b.get("water")):
                    zm_ = (hh - self.cam / m) / .4
                uc = sides[i % 2] * rng.uniform(.28, .46)
                half = .5 * hh * asp / zm_
                core = .35 * half
                if any(not (uc + core < a - .03 or uc - core > b + .03) for a, b in subs):
                    continue
                if any(abs(uc - u2) < half + h2 for u2, h2 in [(q[0], q[1]) for q in out]):
                    continue
                x, z = uc * zm_ * m, zm_ * m
                yb = float(self.height_at(np.array([x]), np.array([z]))[0])
                if self.wl > -1e8 and float(self.lookup(self.H, np.array([x]), np.array([z]))[0]) < self.wl * m - 1e-6:
                    continue
                parts = fn(None, None)
                if self.season in ("autumn", "winter") and self.KX.get("herofall", "1") == "1":
                    # night wave rule: hero trees follow the season (critic3: "autumn" kept green trees in 3D):
                    # green foliage parts turn orange / red / gold in autumn, frosted pale in winter
                    pal = [(214, 120, 40), (190, 60, 35), (225, 175, 50)]
                    for pt in parts:
                        c_ = np.asarray(pt.color, float)
                        if c_[1] > c_[0] * 1.1 and c_[1] > c_[2] * 1.1:
                            nc = pal[int(np.random.RandomState(self.seed + 17 + i + len(out)).randint(0, 3))] if self.season == "autumn" else (225, 232, 238)
                            pt.color = np.asarray(nc, float) * (.85 + .3 * (c_[1] / 255.0))
                ob = Obj(parts, (x, yb, z), hh * m, rng.uniform(0, 6.28), "_world_" + nm, asp)
                ob.col, ob.target, ob.cname, ob.dressing = None, None, None, True
                out.append((uc, half, ob))
                break
        self.trace.append("world: hero trees %s" % [o.name for _, _, o in out])
        return [o for _, _, o in out]


# ------------------------------------------------------------------------------------------------ entry point
NO_WORLD = ("studio", "table", "room", "kitchen", "bedroom", "bathroom", "office", "street", "space", "moon", "sky",
            "restaurant", "cafe", "library", "classroom", "supermarket", "garage", "cave", "throne room", "stadium",
            "station", "airport", "court", "rooftop", "alley")
AMPHIBIOUS = {"frog", "toad", "turtle", "tortoise", "crocodile", "alligator", "hippo", "hippopotamus", "otter", "beaver",
              "platypus", "crab", "newt", "salamander", "capybara", "seal", "walrus", "sea lion", "penguin"}
NOT_SWIMMERS = {"duck", "swan", "goose", "pelican", "penguin", "seagull", "gull", "flamingo", "heron"}


def make_world(scene, text, objs, upm, cam, seed, tod, L, trace, KX):
    """build the world for this scene, or None (indoor / street / space / sky keep their own settings)"""
    if KX.get("world", "1") != "1":
        return None
    from pydraw.registry import CONCEPTS
    place = scene.get("place")
    if place in NO_WORLD:
        return None
    biome = pick_biome(scene, text) if KX.get("snowbiome", "1") == "1" else _pick_biome(scene, text)
    ents = scene.get("entities", [])
    if biome in ("lake", "beach") and ents and all(CONCEPTS[e["concept"]]["setting"] == "underwater" or
                                                   e["concept"].endswith("fish") for e in ents):
        biome = "underwater"   # rule: fish alone in 'water' are seen under the surface
    if biome is None or biome not in BIOMES:
        return None
    if biome == "harbour":
        # rule: 'harbour' / 'pier' resolve to the marina concept; the harbour world already is the marina
        drop = [o for o in objs if o.name == "marina"]
        if drop and len(drop) < len(objs):
            for o in drop:
                objs.remove(o)
            trace.append("world: harbour world replaces the marina object")
    for o in objs:
        c = CONCEPTS.get(o.name, {})
        # rule: amphibious animals (frogs, turtles, crocodiles...) stand on the bank; boats, birds on water and
        # sea animals are in the water
        o.floats = c.get("setting") in ("water", "underwater") and o.base[1] < .1 * o.scale + 1e-6 and o.name not in AMPHIBIOUS
    if biome == "opensea" and KX.get("seadraft", "1") == "1":
        # night wave rule: in the open sea an animal (not flying, not a bird on the water) swims IN it - lowered by a
        # third of its height (a sea turtle hovered above the water)
        for o in objs:
            c = CONCEPTS.get(o.name, {})
            if c.get("animal") and not c.get("flying") and o.base[1] < .1 * o.scale + 1e-6 and o.name not in ("duck", "swan", "goose", "whale"):
                dy = o.base[1] + .33 * o.scale
                o.base = o.base - np.array([0, dy, 0])
                o.center = o.center - np.array([0, dy, 0])
                o.floats = True
    lift = 0.0
    if biome == "underwater":
        # rule: swimmers hover above the seabed (the seabed is lowered under them); things that live on the bottom
        # (crabs, starfish, shells, divers' gear...) are set down onto it
        sw = [o for o in objs if CONCEPTS.get(o.name, {}).get("animal") and CONCEPTS[o.name]["setting"] in ("water", "underwater")
              and o.name not in NOT_SWIMMERS and o.name not in ("crab", "starfish", "lobster", "sea urchin")]
        if sw:
            lift = .45 * float(np.median([o.scale for o in sw]))
            for o in objs:
                if o not in sw and o.base[1] < .1 * o.scale:
                    o.base = o.base - np.array([0, lift, 0])
                    o.center = o.center - np.array([0, lift, 0])
                o.floats = False
    w = World.__new__(World)
    w.lift = lift
    World.__init__(w, biome, scene, text, objs, upm, cam, seed, tod, L, trace, KX)
    return w
