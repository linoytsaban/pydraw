"""G-buffer: the scene as per-pixel buffers, for medium renderers (wave 15, gbuf lane).

Non-photorealistic rendering works from scene knowledge, not from finished pixels (Saito-Takahashi). gbuffer() runs the
same parse / vary / mood / director / layout / compose as plot(), drawn at full size with crisp ids (no half-res, no
palette snap, no outline, no dither, no upscale), lit with the one-light pass as continuous ramps, and returns:

    G = pydraw.gbuf.gbuffer("a fox in a snowy forest", seed=0, size=512)      # or pydraw.gbuffer(...)

  arrays (numpy, H = W = size; y down, x right):
    rgb      float32 HxWx3 0..255  the lit, graded scene (formlight smooth ramps + contact shadows), unsnapped
    albedo   float32 HxWx3 0..255  the drawn colour before the one-light pass (concept shading still in it)
    value    float32 HxW 0..1      luminance of rgb (.3 R + .59 G + .11 B)
    obj      int32   HxW           object id (G.objects); 0 = backdrop (sky, ground, scenery)
    part     int16   HxW           part inside an object (G.part_names; people: hair 1, top 2, ... skin 14, face 100)
    mat      int16   HxW           material id, MATERIALS[i] (objects from concept / part, backdrop from the region)
    layer    uint8   HxW           what drew a backdrop pixel: 0 object, 1 sky, 2 setting, 3 ground marks, 4 features,
                                   5 mid plane, 6 foreground plane, 7 weather, 8 other (LAYERS)
    depth    float32 HxW 0..1      0 near .. 1 far: ground rows by perspective (~1 / distance below the horizon),
                                   objects by their ground line, sky / far setting 1
    plane    uint8   HxW           0 sky, 1 far, 2 mid, 3 subject plane, 4 foreground
    normal   float32 HxWx3         unit pseudo-normal, +z toward the viewer (formlight: silhouette tubes / boxes /
                                   slabs, creatures from craft.construct, rig normals from cv.nbuf); ground tilts up
                                   (-y) more toward the horizon; sky (0, 0, 1)
    lightmap float32 HxW 0..1      key light N.L*.5+.5 (max with point lights) - the form light, no cast shadows
    shadow   float32 HxW 0..1      contact / footprint darkening the light pass added (0 = none)
    focal    float32 HxW 0..1      1 on and around the subject group, falling off with distance (craft's detail budget)
    edge     uint8   HxW           1 where obj / part differs from the right or lower neighbour (a cheap id contour)
  metadata:
    G.objects[id] = {concept, word, role (subject | figure | support | prop), material, color, pose, facing, bbox
                     (x0, y0, x1, y1), depth, plane, area, parts {k: name}, inst (the layout instance)}
    G.light = {dir (unit xyz), key (rgb 0..1), sky (rgb), ambient, time, sun (x, y)}; G.horizon (y px); G.size;
    G.focus (x, y, r); G.scene; G.trace; G.text; G.seed

Medium renderers (ink, paint, ...):
    from pydraw import gbuf
    @gbuf.register("watercolor", phrases=("watercolour", "aquarelle"))
    def paint(G, seed, trace):            # -> HxWx3 array (float 0..255 or uint8) at G.size
        ...
  plot(text, style=...) resolves the medium from the style= argument, then scene["art"], then scene["style"], then any
  registered phrase found in the text; when a renderer is registered for it, plot builds the G-buffer at `size` and
  returns the renderer's image. Modules named pydraw/media_*.py are imported on first use (they register on import).
  Knobs (PYDRAW_EXP): media=0 = never (old styles.py filters), media_<name>=0 = not for that medium.
Speed: 512 px ~ 4-8 s, 1024 px ~ 15-30 s on one core (npcanvas fill). Never above 1024.
"""
import os
import numpy as np

_EXP = dict(kv.split("=") for kv in os.environ.get("PYDRAW_EXP", "").split(",") if "=" in kv)
LUM = np.array([.3, .59, .11], np.float32)
MAX_SIZE = 1024

LAYERS = ["object", "sky", "setting", "ground", "feature", "mid", "fore", "weather", "other"]
MATERIALS = ["none", "sky", "cloud", "ground", "grass", "soil", "sand", "snow", "water", "ice", "rock", "stone", "brick",
             "wood", "bark", "foliage", "plant", "flower", "fruit", "metal", "glass", "ceramic", "plastic", "paper", "cloth",
             "leather", "skin", "hair", "fur", "feather", "scales", "wall", "floor", "road", "flame", "light", "weather",
             "food", "rubber", "straw", "wax"]
MAT = {n: i for i, n in enumerate(MATERIALS)}
PLANES = ["sky", "far", "mid", "subject", "fore"]

# --------------------------------------------------------------------------------------------- materials
_CONCEPT_MAT = {
    "fur": "dog cat horse fox wolf bear lion tiger deer cow sheep goat rabbit squirrel mouse rat elephant giraffe zebra "
           "camel llama monkey gorilla panda koala kangaroo pig donkey moose hedgehog raccoon otter beaver bison yak "
           "cheetah leopard hippo rhino puppy kitten pony calf lamb antelope reindeer",
    "feather": "bird owl duck goose chicken rooster hen eagle parrot penguin swan flamingo pigeon crow peacock seagull "
               "songbird robin sparrow hummingbird turkey ostrich",
    "scales": "fish goldfish snake lizard crocodile alligator dragon turtle tortoise frog shark dolphin whale",
    "foliage": "tree pine oak palm tree bush hedge willow birch maple cactus potted plant bamboo vine ivy",
    "flower": "flower rose sunflower tulip daisy lily orchid bouquet lavender poppy",
    "fruit": "apple pear orange banana grapes lemon cherry strawberry peach watermelon pumpkin fruit melon plum",
    "food": "cake bread pizza sandwich cookie pie donut cupcake cheese croissant burger egg",
    "metal": "car bus truck pickup truck van taxi train tractor bicycle motorcycle robot airplane helicopter rocket "
             "anchor sword shield knight armor lantern lamp street lamp kettle pot pan frying pan key coin bell "
             "crown trophy spaceship submarine ambulance fire truck scooter wheelbarrow tank crane bulldozer excavator",
    "wood": "chair table bench boat sailboat canoe rowboat cabin barn red barn fence crate barrel rocking chair "
            "bookshelf wardrobe guitar violin piano dock pier ladder easel bed couch sofa armchair desk door "
            "birdhouse treehouse cart wagon log stump tree stump sled raft pirate ship ship",
    "stone": "castle tower church well bridge statue fountain lighthouse wall obelisk pyramid temple greek temple "
             "house cottage windmill skyscraper",
    "rock": "rock boulder cliff mountain stone",
    "ceramic": "vase jug teapot cup mug bowl plate jar pitcher",
    "glass": "bottle glass window mirror fishbowl wine glass light bulb",
    "paper": "book open book newspaper letter envelope poster map kite sign paper",
    "cloth": "umbrella tent flag rug blanket pillow scarf hat dress shirt sleeping bag picnic blanket curtain sail",
    "flame": "campfire fire bonfire torch fire pit",
    "brick": "fireplace chimney",
    "wax": "candle",
    "light": "sun moon full moon crescent moon star planet",
    "cloud": "cloud rainbow",
    "straw": "haystack hay bale scarecrow basket",
    "ice": "iceberg igloo snowman",
    "rubber": "ball soccer ball beach ball basketball balloon hot air balloon",
}   # multi-word names ("pickup truck") are matched greedily against the known concept names


def _build_mat_table():
    from .registry import CONCEPTS
    names = set(CONCEPTS)
    tbl = {}
    for m, s in _CONCEPT_MAT.items():
        toks = s.split(" ")
        i = 0
        while i < len(toks):   # longest known concept name starting at token i
            for L in (3, 2, 1):
                w = " ".join(toks[i:i + L])
                if L == 1 or w in names:
                    tbl.setdefault(w, m)
                    i += L
                    break
    return tbl


PERSON_PART_MAT = {"hair": "hair", "top": "cloth", "bottom": "cloth", "shoes": "leather", "metal": "metal",
                   "tabard": "cloth", "cape": "cloth", "coat": "cloth", "prop": "wood", "hat": "cloth", "vest": "cloth",
                   "skin": "skin", "arm": "skin", "face": "skin", "mark": "skin"}
_MADE_OF = {"wood": "wood", "wooden": "wood", "stone": "stone", "brick": "brick", "marble": "stone", "metal": "metal",
            "gold": "metal", "golden": "metal", "bronze": "metal", "silver": "metal", "steel": "metal", "iron": "metal",
            "glass": "glass", "ice": "ice", "paper": "paper", "plastic": "plastic", "leafy": "foliage",
            "clay": "ceramic", "porcelain": "ceramic", "wool": "cloth", "knitted": "cloth", "leather": "leather"}

# part names; rigs add theirs (people 1-99 + 100 marks, animals 200-299, still-life painter 300-399)
PART_NAMES = {}


def _part_names():
    if not PART_NAMES:
        try:
            from .concepts.people import PARTS
            for k, v in PARTS.items():
                PART_NAMES.setdefault(v, k)
        except Exception:
            pass
    return PART_NAMES


def material_of(it, tbl=None):
    """material name of a layout instance (made-of material, then the concept table, then animal / person defaults)"""
    if it is None:
        return "none"
    m = getattr(it, "material", None)
    if m and str(m) in _MADE_OF:
        return _MADE_OF[str(m)]
    c = it.concept
    tbl = tbl if tbl is not None else _mat_table()
    if c in tbl:
        return tbl[c]
    if c == "person":
        return "cloth"
    info = getattr(it, "info", None) or {}
    if info.get("animal"):
        return "fur"
    last = c.split(" ")[-1]
    if last in tbl:
        return tbl[last]
    return "plastic" if (getattr(it, "color", None) and getattr(it, "color_explicit", False)) else "none"


_TBL = [None]


def _mat_table():
    if _TBL[0] is None:
        _TBL[0] = _build_mat_table()
    return _TBL[0]


def _ground_mat(scene):
    p, se = scene.get("place"), scene.get("season")
    from .atmos import snowy
    if p == "snow" or snowy(scene):
        return "snow"
    return {"beach": "sand", "desert": "sand", "water": "water", "underwater": "water", "street": "road",
            "city": "road", "court": "floor", "studio": "floor", "table": "wood", "room": "floor", "kitchen": "floor",
            "bathroom": "floor", "bedroom": "floor", "office": "floor", "moon": "rock", "space": "none",
            "mountains": "grass", "volcanic": "rock", "savanna": "grass"}.get(p, "soil" if se == "autumn" else "grass")


def _far_mat(scene):
    p = scene.get("place")
    from .scenes import INDOOR
    if p in INDOOR or p == "studio":
        return "wall"
    return {"mountains": "rock", "forest": "foliage", "street": "brick", "city": "brick", "water": "water",
            "beach": "water", "desert": "sand", "snow": "snow", "moon": "rock", "space": "none",
            "underwater": "water"}.get(p, "foliage")


# --------------------------------------------------------------------------------------------- the buffer
class GBuffer(dict):
    """a dict of the arrays above, with the metadata as attributes"""

    def __getattr__(self, k):
        try:
            return self[k]
        except KeyError:
            raise AttributeError(k)

    def __setattr__(self, k, v):
        self[k] = v


def gbuffer(text, seed=0, size=512, variation=1.0, ss=1, still=True):
    """the scene for `text` as per-pixel buffers (module docstring). ss=2: anti-aliased drawing (ids at >= half
    coverage); still=False skips the still-life painter (the general path draws the table instead)"""
    from . import prepare
    trace = []
    scene, rng, _ps = prepare(text, seed, variation, trace)
    return _build(text, scene, rng, trace, seed, size, ss=ss, still=still)


def _build(text, scene, rng, trace, seed, size, ss=1, still=True):
    from .layout import layout
    from .compose import compose
    from . import canvas as _canvas
    from . import formlight as _fl
    size = int(min(MAX_SIZE, max(64, size)))
    R = size
    if still and _EXP.get("gb_still", "1") != "0":
        G = _still(text, scene, trace, seed, size)
        if G is not None:
            return G
    scene["_gbuf"] = True
    _canvas.CAPTURE[0] = True
    try:
        insts, y0 = layout(scene, R, R, rng, trace)
        if scene.get("abstract_comp"):   # same as plot(): abstract shapes float across the frame
            for it in insts:
                it.h = R * rng.uniform(.28, .5)
                it.w = it.h * it.info["aspect"]
                it.x = R * rng.uniform(.2, .8)
                it.y = R * rng.uniform(.4, .95)
                it.pose, it.bound, it.rel = "flying", None, None
        cv, outline_ids = compose(scene, insts, y0, R, R, rng, trace, ss=ss)
    finally:
        _canvas.CAPTURE[0] = False
        scene.pop("_gbuf", None)
    H = W = R
    I = np.asarray(cv.ids, np.int64)
    A0 = np.asarray(cv.px, np.float64)
    albedo = A0.astype(np.float32)
    NB = np.zeros((H, W, 3), np.float32)
    cv.form_normal = NB
    A = A0
    if _fl.on():
        try:
            from .craft import construct
            construct(cv, I, trace)
        except Exception as ex:   # a buffer pass must never take the picture down
            trace.append("gbuf: construct failed (%s)" % str(ex)[:60])
        if ss == 1 or not _fl.on("fl_smooth"):
            A = _fl.apply(A0, I, cv, trace, smooth=True)
        pre = A.copy()
        A = _fl.contact(A, I, cv, trace, smooth=True)
        shadow = np.clip(1 - (A @ LUM.astype(np.float64) + 1) / (pre @ LUM.astype(np.float64) + 1), 0, 1).astype(np.float32)
    else:
        shadow = np.zeros((H, W), np.float32)
    rgb = np.clip(A, 0, 255).astype(np.float32)
    G = GBuffer()
    G.text, G.seed, G.size, G.scene, G.trace = text, seed, R, scene, trace
    G.horizon = float(y0)
    G.rgb, G.albedo = rgb, albedo
    G.value = (rgb @ LUM) / 255.0
    G.obj = I.astype(np.int32)
    G.part = (np.asarray(cv.part, np.int16) if getattr(cv, "part", None) is not None else np.zeros((H, W), np.int16))
    G.part[G.obj == 0] = 0
    lay = cv.layer if getattr(cv, "layer", None) is not None else np.zeros((H, W), np.uint8)
    lay = lay.copy()
    lay[I > 0] = 0
    lay[(I == 0) & (lay == 0)] = 8
    G.layer = lay
    _light_meta(G, cv)
    _objects(G, cv, insts)
    _materials(G, scene)
    _depth_planes(G, cv)
    _normals_light(G, cv, NB)
    G.shadow = shadow
    _focal(G, cv)
    G.edge = edges(G.obj, G.part)
    trace.append("gbuf: %dx%d, %d objects, %d parts" % (W, H, len(G.objects), len(np.unique(G.part)) - 1))
    return G


def edges(obj, part=None):
    """1 where the id (or part) changes to the right or below"""
    e = np.zeros(obj.shape, np.uint8)
    e[:, :-1] |= (obj[:, :-1] != obj[:, 1:])
    e[:-1] |= (obj[:-1] != obj[1:])
    if part is not None:
        e[:, :-1] |= (part[:, :-1] != part[:, 1:])
        e[:-1] |= (part[:-1] != part[1:])
    return e


def _light_meta(G, cv):
    from .formlight import _key
    key_d, key, sky = _key(cv)
    L = getattr(cv, "light", None)
    G.light = {"dir": tuple(float(v) for v in key_d), "key": tuple(float(v) for v in np.clip(key / max(key.max(), 1e-3), 0, 1)),
               "sky": tuple(float(v) for v in sky), "ambient": float(getattr(L, "ambient", .45)),
               "time": getattr(cv, "time", "day"), "sun": tuple(float(v) for v in (getattr(cv, "sun", None) or (0, 0)))}


def _root(it):
    seen = 0
    while getattr(it, "bound", None) is not None and seen < 8:
        it = it.bound
        seen += 1
    return it


def _objects(G, cv, insts):
    from .craft import _subject_ids
    S_ids, main = _subject_ids(cv)
    inst = getattr(cv, "id_inst", None) or {}
    hosts = {id(getattr(it, "bound", None)) for it in insts if getattr(it, "bound", None) is not None
             and getattr(it, "rel", None) == "on" and getattr(it, "held_by", None) is None}
    I = G.obj
    tbl = _mat_table()
    pn = _part_names()
    objs = {}
    ids = [int(v) for v in np.unique(I) if v]
    for oid in ids:
        it = inst.get(oid)
        ys, xs = np.nonzero(I == oid)
        info = (getattr(it, "info", None) or {}) if it is not None else {}
        if oid in S_ids:
            role = "subject"
        elif it is not None and id(it) in hosts:
            role = "support"
        elif it is not None and (info.get("animal") or it.concept == "person"):
            role = "figure"
        else:
            role = "prop"
        parts = {int(k): pn.get(int(k), "part%d" % int(k)) for k in np.unique(G.part[ys, xs]) if k}
        objs[oid] = {"concept": getattr(it, "concept", "?"), "word": getattr(it, "word", ""), "role": role,
                     "material": material_of(it, tbl), "color": getattr(it, "color", None),
                     "pose": getattr(it, "pose", None), "facing": getattr(it, "facing", None),
                     "bbox": (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1),
                     "area": int(len(ys)), "parts": parts, "inst": it, "main": it is main}
    G.objects = objs


def _materials(G, scene):
    H, W = G.obj.shape
    M = np.zeros((H, W), np.int16)
    gm, fm = MAT[_ground_mat(scene)], MAT[_far_mat(scene)]
    y0 = int(G.horizon)
    rows = np.arange(H)[:, None] * np.ones((1, W), int)
    lay = G.layer
    M[lay == 1] = MAT["sky"]
    st = lay == 2
    M[st & (rows >= y0 + 1)] = gm
    M[st & (rows < y0 + 1)] = fm
    M[lay == 3] = gm if gm != MAT["snow"] else MAT["snow"]
    M[np.isin(lay, (4, 5))] = MAT["foliage"]
    M[lay == 6] = MAT["plant"]
    M[lay == 7] = MAT["weather"]
    M[lay == 8] = gm
    # bright, low-chroma sky blobs are clouds
    sk = lay == 1
    if sk.any():
        X = G.rgb[sk]
        sat = X.max(1) - X.min(1)
        cl = (X @ LUM > 175) & (sat < 45)
        idx = np.nonzero(sk)
        M[idx[0][cl], idx[1][cl]] = MAT["cloud"]
        sx, sy = G.light["sun"]   # the sun / moon disc drawn with the sky: the bright blob at the sun position
        if 0 <= sx < W and 0 <= sy < H and lay[int(sy), int(sx)] == 1:
            from scipy import ndimage
            br = np.zeros((H, W), bool)
            br[idx] = (X @ LUM) > max(150.0, float(G.rgb[int(sy), int(sx)] @ LUM) - 40)
            lab, _n = ndimage.label(br)
            k = lab[int(sy), int(sx)]
            if k and (lab == k).sum() < H * W * .05:
                M[lab == k] = MAT["light"]
    for oid, o in G.objects.items():
        m = I_mask = (G.obj == oid)
        M[I_mask] = MAT.get(o["material"], 0)
        if o["concept"] == "person" or o["parts"]:
            for k, nm in o["parts"].items():
                pm = PERSON_PART_MAT.get(nm)
                if pm:
                    M[m & (G.part == k)] = MAT[pm]
    G.mat = M


def _ground_depth(H, y0):
    rows = np.arange(H, dtype=np.float32)
    eps = max(1.0, H * .02)
    d = np.clip(eps / np.maximum(rows - y0, eps), 0, 1)
    d[rows <= y0] = 1.0
    return d


def _depth_planes(G, cv):
    H, W = G.obj.shape
    y0 = G.horizon
    gd = _ground_depth(H, y0)
    D = np.repeat(gd[:, None], W, 1).astype(np.float32)
    lay = G.layer
    D[lay == 1] = 1.0
    D[(lay == 2) & (np.arange(H)[:, None] <= y0 + 1)] = 1.0
    D[lay == 6] = np.minimum(D[lay == 6], .02)
    for oid, o in G.objects.items():
        it = o["inst"]
        x0, yt, x1, yb = o["bbox"]
        r = _root(it) if it is not None else None
        gy = getattr(r, "ground_y", None) if r is not None else None
        if gy is None:
            gy = getattr(r, "y", yb) if r is not None else yb
        if it is not None and getattr(it, "pose", None) == "flying" and getattr(it, "bound", None) is None:
            dv = .5   # a flying thing: mid air, no ground line
        else:
            dv = float(gd[int(np.clip(gy, 0, H - 1))]) if gy > y0 else 1.0
        o["depth"] = dv
        D[G.obj == oid] = dv
    G.depth = D
    # planes: relative to the subject's depth
    subj = [o["depth"] for o in G.objects.values() if o["role"] == "subject"]
    sd = min(subj) if subj else .15
    P = np.full((H, W), 2, np.uint8)
    P[D >= .5] = 1
    P[lay == 1] = 0
    P[lay == 5] = 2
    near = D < sd * .6
    P[near & (D < .5)] = 4
    P[(D >= sd * .6) & (D <= sd * 1.6)] = 3
    P[lay == 6] = 4
    P[lay == 1] = 0
    for oid, o in G.objects.items():
        if o["role"] == "subject":
            P[G.obj == oid] = 3
        o["plane"] = PLANES[int(np.bincount(P[G.obj == oid].ravel(), minlength=5).argmax())]
    G.plane = P


def _normals_light(G, cv, NB):
    H, W = G.obj.shape
    N = NB.copy()
    has = np.abs(N).sum(-1) > 0
    # backdrop / unlit objects: sky faces the viewer, ground tilts up (toward -y) more toward the horizon
    y0 = G.horizon
    rows = np.arange(H, dtype=np.float32)
    t = np.clip((rows - y0) / max(1.0, H - y0), 0, 1)
    a = (.25 + .55 * t)[:, None] * np.ones((1, W), np.float32)   # angle of the normal from the image plane toward up
    gn = np.stack([np.zeros((H, W), np.float32), -np.cos(a), np.sin(a)], -1)
    lay = G.layer
    ground = (~has) & (G.obj == 0) & (rows[:, None] > y0) & ~np.isin(lay, (1,))
    N[ground] = gn[ground]
    rest = ~has & ~ground
    N[rest] = (0, 0, 1)
    nrm = np.linalg.norm(N, axis=-1, keepdims=True)
    N = (N / np.maximum(nrm, 1e-6)).astype(np.float32)
    G.normal = N
    d = np.array(G.light["dir"], np.float32)
    Lt = np.clip((N @ d) * .5 + .5, 0, 1)
    LT = getattr(cv, "form_light", None)
    if LT is not None:   # formlight's per-object light (key N.L, max with point lights) where it ran
        m = np.isfinite(LT)
        Lt[m] = LT[m]
    Lt[lay == 1] = 1.0
    G.lightmap = Lt.astype(np.float32)


def _focal(G, cv):
    from .craft import _subject_ids, _interest, _budget_map
    H, W = G.obj.shape
    S_ids, main = _subject_ids(cv)
    S = np.isin(G.obj, list(S_ids)) if S_ids else np.zeros((H, W), bool)
    if main is None or S.sum() < 4:
        fx, fy, r0 = W / 2, H * .6, H * .15
        S = np.zeros((H, W), bool)
    else:
        f = getattr(main, "focal", None)
        hd = getattr(main, "head", None)
        if f is True and hd:   # people mark the hero with focal=True: the focus is the head
            fx, fy = float(hd[0]), float(hd[1])
        elif f is True:
            from .director import _interest as _di
            fx, fy = _di(main)
        else:
            fx, fy = _interest(main)
        ys, xs = np.nonzero(S)
        r0 = max(H * .1, .5 * np.hypot(xs.max() - xs.min(), ys.max() - ys.min()) * .6)
    B = _budget_map(H, W, fx, fy, r0, S, G.horizon)
    floor = B.min() if B.size else 0
    G.focal = np.clip((B - floor) / max(1e-6, 1 - floor), 0, 1).astype(np.float32)
    G.focus = (float(fx), float(fy), float(r0))


def _still(text, scene, trace, seed, size):
    """still lifes: the still-life painter already builds a real G-buffer (positions, normals, materials, ids); it
    hands it over through stilllife.CAPTURE when present"""
    try:
        from . import stilllife as _sl
    except Exception:
        return None
    if not hasattr(_sl, "CAPTURE"):
        return None
    _sl.CAPTURE.clear()
    _sl.CAPTURE["on"] = True
    try:
        A = _sl.paint(scene, text, size, seed, "smooth", trace)
    finally:
        _sl.CAPTURE.pop("on", None)
    if A is None or "GI" not in _sl.CAPTURE:
        return None
    return _from_still(text, scene, trace, seed, size, A, dict(_sl.CAPTURE))


def _from_still(text, scene, trace, seed, size, A, C):
    return None   # round 2


# --------------------------------------------------------------------------------------------- media registry
RENDERERS = {}
PHRASES = {}
_LOADED = [False]


def register(name, phrases=(), scale=1.0):
    """decorator: fn(G, seed, trace) -> HxWx3 image paints the medium `name`. phrases: extra words / phrases in a
    prompt that pick this medium (matched on word boundaries, lower case). scale: draw the G-buffer at size*scale and
    resize the result to size (e.g. .5 for a slow simulation)."""
    def deco(fn):
        RENDERERS[name] = (fn, float(scale))
        for p in phrases:
            PHRASES[p.lower()] = name
        return fn
    return deco


def _load_media():
    if _LOADED[0]:
        return
    _LOADED[0] = True
    import glob
    import importlib
    here = os.path.dirname(__file__)
    for f in sorted(glob.glob(os.path.join(here, "media_*.py"))):
        mod = os.path.basename(f)[:-3]
        try:
            importlib.import_module("." + mod, __package__)
        except Exception as ex:   # a broken medium falls back to the old filter, loudly in the trace
            _ERRORS.append("%s: %s" % (mod, str(ex)[:120]))


_ERRORS = []


def _on(name):
    if _EXP.get("media", "1") == "0":
        return False
    return _EXP.get("media_" + name, "1") != "0"


def medium_for(text, scene, style=None):
    """the registered medium a prompt / style argument asks for, or None"""
    if _EXP.get("media", "1") == "0":
        return None
    _load_media()
    if not RENDERERS:
        return None
    cands = []
    if style and style not in ("pixel", "smooth"):
        cands.append(style)
    for k in ("art", "style"):
        if scene.get(k):
            cands.append(scene[k])
    for c in cands:
        if c in RENDERERS and _on(c):
            return c
    if PHRASES:
        import re
        low = " " + " ".join(re.findall(r"[a-z0-9]+", text.lower())) + " "
        for p in sorted(PHRASES, key=len, reverse=True):
            if (" " + p + " ") in low and _on(PHRASES[p]) and PHRASES[p] in RENDERERS:
                return PHRASES[p]
    return None


def render_medium(name, text, scene, rng, trace, seed, size):
    from .canvas import Image
    fn, scale = RENDERERS[name]
    gs = int(min(MAX_SIZE, max(64, round(size * scale))))
    G = _build(text, scene, rng, trace, seed, gs)
    trace.append("gbuf: medium '%s' paints from the G-buffer (%d px)" % (name, gs))
    out = np.asarray(fn(G, seed, trace), np.float64)
    if out.shape[0] != size:
        out = _resize(out, size)
    return Image(np.clip(out, 0, 255), scene, trace)


def _resize(A, n):
    H, W = A.shape[:2]
    ys = (np.arange(n) + .5) * H / n - .5
    xs = (np.arange(n) + .5) * W / n - .5
    y0 = np.clip(np.floor(ys).astype(int), 0, H - 1)
    x0 = np.clip(np.floor(xs).astype(int), 0, W - 1)
    y1, x1 = np.clip(y0 + 1, 0, H - 1), np.clip(x0 + 1, 0, W - 1)
    fy = np.clip(ys - y0, 0, 1)[:, None, None]
    fx = np.clip(xs - x0, 0, 1)[None, :, None]
    a = A[y0][:, x0] * (1 - fx) + A[y0][:, x1] * fx
    b = A[y1][:, x0] * (1 - fx) + A[y1][:, x1] * fx
    return a * (1 - fy) + b * fy


# --------------------------------------------------------------------------------------------- looking at it
def _idcolors(I, salt=0):
    k = (I.astype(np.int64) * 2654435761 + salt * 97) & 0xFFFFFF
    C = np.stack([(k >> 16) & 255, (k >> 8) & 255, k & 255], -1).astype(np.float32)
    C = C * .7 + 60
    C[I == 0] = 0
    return C


def tiles(G):
    """[(name, HxWx3 float 0..255)] - each buffer as a picture"""
    H, W = G.obj.shape
    gray = lambda X: np.repeat(np.clip(X, 0, 1)[..., None] * 255, 3, -1)
    mcol = _idcolors(G.mat.astype(np.int64) + 1000, 3)
    mcol[G.mat == 0] = 0
    lay = _idcolors(G.layer.astype(np.int64) + 50, 5)
    obj = _idcolors(G.obj)
    obj[G.obj == 0] = lay[G.obj == 0] * .35
    part = _idcolors(G.part.astype(np.int64) + 7, 11)
    part[G.part == 0] = gray(G.value)[G.part == 0] * .3
    N = G.normal
    ncol = np.stack([N[..., 0] * .5 + .5, -N[..., 1] * .5 + .5, N[..., 2] * .5 + .5], -1) * 255
    plane = np.array([[120, 170, 240], [90, 110, 140], [150, 140, 90], [240, 200, 60], [230, 90, 70]], np.float32)[G.plane]
    return [("rgb", G.rgb), ("obj", obj), ("part", part), ("mat", mcol), ("depth", gray(1 - G.depth)),
            ("plane", plane), ("normal", ncol), ("light", gray(G.lightmap)), ("focal", gray(G.focal)),
            ("edge", gray(1 - G.edge.astype(np.float32)))]


def visualize(G, path, tile=192, names=None):
    """one strip of the buffers (each tile `tile` px) saved as PNG; returns the path"""
    from .canvas import png_bytes
    ts = [(n, t) for n, t in tiles(G) if names is None or n in names]
    row = np.concatenate([_down(t, tile) for _, t in ts], 1)
    with open(path, "wb") as f:
        f.write(png_bytes(np.clip(row, 0, 255), row.shape[1], row.shape[0]))
    return path


def _down(A, n):
    H = A.shape[0]
    if H == n:
        return A
    if H % n == 0:
        k = H // n
        return A.reshape(n, k, n, k, 3).mean((1, 3))
    return _resize(A, n)
