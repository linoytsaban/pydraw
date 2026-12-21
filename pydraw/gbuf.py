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
    lightmap float32 HxW 0..1      key light N.L*.5+.5 (formlight; dimmed at night when a lamp is lit) screened with the
                                   point-light pools - the form light, no cast shadows
    shadow   float32 HxW 0..1      contact / footprint darkening the light pass added (0 = none)
    focal    float32 HxW 0..1      1 on and around the subject group, falling off with distance (craft's detail budget)
    marks    float32 HxW -1..1     material marks the pixel finish would paint (wood grain, stone / brick courses, foliage
                                   clumps, bark, straw, metal) as a value change: draw them as texture strokes / hatching
    zrel     float32 HxW           height toward the viewer inside an object (px) where a rig painted cv.zbuf, else 0
    fdir     float32 HxWx2         fur / feather / stroke direction (screen unit xy) where a rig painted cv.fdir, else 0
    pointlight float32 HxW 0..1    the pool lamps / fires / candles / day windows (pane, wall glow, floor patch) throw (also folded into lightmap); G.lights lists them
    region   int32   HxW           object id on objects; 100000 + k for the k-th backdrop region (wall, window, rug, hill:
                                   the setting split where its drawn colour jumps)
    bedge    uint8   HxW           1 on a backdrop colour edge / layer change (contours of the setting, for line media)
    seg      int32   HxW           flat colour shapes: connected areas of one object + part (or backdrop region) with no
                                   drawn-colour jump (a mane, a blaze, a window split; shading gradients do not)
    base     float32 HxWx3         each shape's median drawn colour (flat local colour, for flat illustration / first washes)
    edge     uint8   HxW           1 where obj / part differs from the right or lower neighbour (a cheap id contour)
  metadata:
    G.objects[id] = {concept, word, role (subject | figure | support | prop), material, color, pose, facing, bbox
                     (x0, y0, x1, y1), depth, plane, area, parts {k: name}, inst (the layout instance)}
    G.lights = [{pos (x, y), radius, color, concept, oid, strength}] point lights in the frame
    G.light = {dir (unit xyz), key (rgb 0..1), sky (rgb), ambient, time, sun (x, y)}; G.horizon (y px); G.size;
    G.focus (x, y, r); G.scene; G.trace; G.text; G.seed

Medium renderers (ink, paint, ...):
    from pydraw import gbuf
    @gbuf.register("watercolor", phrases=("watercolour", "aquarelle"))
    def paint(G, seed, trace):            # -> HxWx3 array (float 0..255 or uint8) at G.size
        ...
  plot(text, style=...) resolves the medium from the style= argument, then the longest registered phrase found in the
  text, then scene["art"], then scene["style"]; when a renderer is registered for it, plot builds the G-buffer at `size` and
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
             "food", "rubber", "straw", "wax", "horn"]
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
_PART_KEYS = (("feather", "feather"), ("wing", "feather"), ("tail_fan", "feather"), ("fur", "fur"), ("coat", "fur"),
              ("mane", "hair"), ("hair", "hair"), ("beard", "hair"), ("skin", "skin"), ("face", "skin"), ("hand", "skin"),
              ("arm", "skin"), ("hoof", "horn"), ("claw", "horn"), ("horn", "horn"), ("antler", "horn"), ("beak", "horn"),
              ("nail", "horn"), ("eye", "glass"), ("nose", "skin"), ("shoe", "leather"), ("boot", "leather"),
              ("scale", "scales"), ("fin", "scales"), ("metal", "metal"), ("armor", "metal"), ("hat", "cloth"))


def part_material(name):
    """material of a named part: the people table first, then keywords (animals' 'hind_hoof' -> horn, 'wing' -> feather);
    unknown body parts of a figure count as cloth for people-like names, else None (the object's material stays)"""
    if name in PERSON_PART_MAT:
        return PERSON_PART_MAT[name]
    n = str(name).lower()
    for k, m in _PART_KEYS:
        if k in n:
            return m
    return None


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
    if c.startswith("sim "):   # simulated composites ("sim item=book:kind=pile ...", "sim kind=reef"): their item / kind
        kv = dict(x.split("=", 1) for x in c[4:].split(":") if "=" in x)
        c = kv.get("item") or kv.get("kind") or c
        if c in ("reef", "coral"):
            return "plant"
    if c in tbl:
        return tbl[c]
    if c in ("person", "astronaut", "scarecrow"):
        return "cloth"
    info = getattr(it, "info", None) or {}
    if info.get("animal"):
        return "fur"
    last = c.split(" ")[-1]
    if last in tbl:
        return tbl[last]
    from .craft import SMOOTH_SKIN
    if c in SMOOTH_SKIN:
        return "skin" if c not in ("robot",) else "metal"
    from . import formlight as _fl
    k = _fl.kind_of(it, None) if not getattr(it, "form_kind", None) else it.form_kind
    if k in ("bldg",):
        return "stone"
    if k in ("slab",):
        return "metal"
    if k == "round":
        return "plastic"
    if k == "flat":
        return "paper"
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
    marks = np.zeros((H, W), np.float32)
    if ss == 1 and _EXP.get("gb_marks", "1") != "0":
        try:   # the pixel finish's material marks (wood grain, stone courses, foliage clumps, bark, straw) as a value map
            from .matpx import paint_all
            M_ = paint_all(cv, rgb.astype(np.float64).copy(), I, [])
            marks = ((np.asarray(M_) - rgb) @ LUM / 255.0).astype(np.float32)
        except Exception as ex:
            trace.append("gbuf: marks failed (%s)" % str(ex)[:60])
    G = GBuffer()
    G.marks = np.clip(marks, -1, 1)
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
    # rigs (people / animals) may paint cv.zbuf: HxW, height toward the viewer in pixels (NaN / 0 = none); it becomes
    # G.zrel and nudges depth inside the object so an arm in front of a body is nearer than the body
    zb = getattr(cv, "zbuf", None)
    Z = np.zeros((H, W), np.float32)
    if zb is not None and np.shape(zb) == (H, W):
        Z = np.nan_to_num(np.asarray(zb, np.float32))
        Z[G.obj == 0] = 0
        G.depth = np.clip(G.depth - Z / float(H) * .05, 0, 1).astype(np.float32)
    G.zrel = Z
    fd = getattr(cv, "fdir", None)
    G.fdir = np.asarray(fd, np.float32) if fd is not None and np.shape(fd) == (H, W, 2) else np.zeros((H, W, 2), np.float32)
    _focal(G, cv)
    G._windows = list(getattr(cv, "windows", ()))
    _point_lights(G)
    G.pop("_windows", None)
    G.edge = edges(G.obj, G.part)
    _regions(G)
    if on16("gb_water"):
        _water_refine(G, scene)
    _flat_shapes(G)
    trace.append("gbuf: %dx%d, %d objects, %d parts" % (W, H, len(G.objects), len(np.unique(G.part)) - 1))
    return G


# wave 16 plan-lane rules critic8 reviewed as BETTER (on by default; PYDRAW_EXP <name>=0 turns one off)
ON16 = {"wc_water", "gb_water", "charcoal2", "sumi2", "oil3", "pencil2", "ink_veil", "lino_lens"}   # critic8 17:24 + 17:34


def on16(name, default=None):
    """wave 16 plan lane knobs: each rule has its own knob (explicit value wins); plan16=1 / plan16=0 turns every
    plan-lane rule on / off at once; otherwise the rule's default (ON16)"""
    v = _EXP.get(name)
    if v is not None:
        return v != "0"
    if "plan16" in _EXP:
        return _EXP["plan16"] != "0"
    if default is not None:
        return default != "0"
    return name in ON16


_WATER_WORDS = ("lake", "pond", "river", "sea", "ocean", "reflect", "reflected", "reflection", "harbor", "harbour",
                "bay", "shore", "lagoon", "pool", "creek", "stream", "canal", "marina", "dock", "pier", "waterfall")


def _water_refine(G, scene):
    """wave 16: the backdrop's water by what water does - it repeats the sky's hue below the horizon - not by the place's
    single ground material (a lake's grass bank was 'water', an alpine lake 'grass')"""
    import re
    words = set(re.findall(r"[a-z]+", (G.text or "").lower()))
    if not (words & set(_WATER_WORDS) or scene.get("place") in ("water", "beach")):
        return
    from .inkmedia.common import oklab
    H, W = G.obj.shape
    y0 = float(G.horizon)
    lab = oklab(G.rgb)
    sky = G.layer == 1
    if sky.sum() < 50:
        return
    sh = np.arctan2(*np.median(lab[sky][:, 2:0:-1], 0)[:2])
    rows = np.arange(H)[:, None] * np.ones((1, W), int)
    for r in np.unique(G.region[(G.obj == 0) & (rows > y0)]):
        if r < 100000:
            continue
        m = (G.region == r) & (G.obj == 0)
        ys = np.nonzero(m)[0]
        if len(ys) < 30 or np.median(ys) <= y0:
            continue
        cur = MATERIALS[np.bincount(G.mat[m]).argmax()]
        if cur not in ("water", "grass", "soil", "ground", "sand", "plant", "foliage", "snow", "rock"):
            continue
        L, a, b = np.median(lab[m], 0)
        C = float(np.hypot(a, b))
        h = np.arctan2(b, a)
        dh = abs(np.angle(np.exp(1j * (h - sh))))
        greenish = (np.deg2rad(95) < (h % (2 * np.pi)) < np.deg2rad(170)) and C > .045
        earth = (np.deg2rad(40) < (h % (2 * np.pi)) < np.deg2rad(95)) and C > .05
        if (dh < np.deg2rad(45) or C < .05) and not greenish and not earth and cur != "snow":
            G.mat[m] = MAT["water"]
        elif cur == "water":
            G.mat[m] = MAT["grass"] if greenish else MAT["soil"] if earth else MAT["water"]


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
                pm = part_material(nm)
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


ORGANIC_MATS = {"fur", "feather", "scales", "skin", "fruit", "foliage", "plant", "flower", "food", "cloth", "hair",
                "rubber", "ceramic", "wax", "ice"}


def _normals_light(G, cv, NB):
    H, W = G.obj.shape
    N = NB.copy()
    # objects formlight left flat (unknown kinds keep their drawn planes) but whose material is a rounded form get the
    # silhouette's round normals (a dragon, an astronaut, a snowman), so media can model them
    from .formlight import normals as _nrm, kind_of as _kind
    flat_ids = []
    for oid, o in G.objects.items():
        kd = _kind(o["inst"], None) if o["inst"] is not None else "keep"
        if kd == "flat":
            flat_ids.append(oid)
            continue
        if o["material"] not in ORGANIC_MATS or o["area"] < 30:
            continue
        x0, y0, x1, y1 = o["bbox"]
        sub = G.obj[y0:y1, x0:x1] == oid
        cur = NB[y0:y1, x0:x1][sub]
        flat = (np.abs(cur).sum(-1) == 0) | (cur[:, 2] > .97)
        if flat.mean() < .7:
            continue
        nx, ny, nz = _nrm(sub, "round")
        reg = N[y0:y1, x0:x1]
        reg[sub] = np.stack([nx[sub], ny[sub], nz[sub]], -1)
        if getattr(cv, "form_light", None) is not None:
            cv.form_light[y0:y1, x0:x1][sub] = np.nan   # recomputed from the new normals below
    has = np.abs(N).sum(-1) > 0
    # backdrop / unlit objects: sky faces the viewer, ground tilts up (toward -y) more toward the horizon
    y0 = G.horizon
    rows = np.arange(H, dtype=np.float32)
    t = np.clip((rows - y0) / max(1.0, H - y0), 0, 1)
    a = (.25 + .55 * t)[:, None] * np.ones((1, W), np.float32)   # angle of the normal from the image plane toward up
    gn = np.stack([np.zeros((H, W), np.float32), -np.cos(a), np.sin(a)], -1)
    lay = G.layer
    # flat things below the horizon (rugs, blankets, paths, puddles) lie on the ground: they take its normal
    lying = np.isin(G.obj, flat_ids) & (rows[:, None] > y0) if flat_ids else np.zeros((H, W), bool)
    has = has & ~lying
    ground = (~has) & ((G.obj == 0) | lying) & (rows[:, None] > y0) & ~np.isin(lay, (1,))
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


def _bound_to(it, main):
    k = 0
    while it is not None and k < 8:
        it = getattr(it, "bound", None)
        if it is main:
            return True
        k += 1
    return False


def _focal(G, cv):
    from .craft import _subject_ids, _interest, _budget_map
    H, W = G.obj.shape
    S_ids, main = _subject_ids(cv)
    inst = getattr(cv, "id_inst", None) or {}
    own = {oid for oid in S_ids if inst.get(oid) is main or _bound_to(inst.get(oid), main)}
    S = np.isin(G.obj, list(own)) if own else np.zeros((H, W), bool)   # not the tree it sleeps under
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


LIGHT_SOURCES = {"lamp": (.42, (1.0, .78, .5)), "lantern": (.38, (1.0, .74, .45)), "candle": (.3, (1.0, .72, .42)),
                 "campfire": (.6, (1.0, .62, .32)), "fire": (.6, (1.0, .62, .32)), "bonfire": (.7, (1.0, .6, .3)),
                 "torch": (.35, (1.0, .66, .36)), "street lamp": (.4, (1.0, .82, .56)), "streetlight": (.4, (1.0, .82, .56)),
                 "lamppost": (.4, (1.0, .82, .56)), "fireplace": (.62, (1.0, .64, .36)), "jack-o-lantern": (.3, (1.0, .6, .25)),
                 "oil lamp": (.36, (1.0, .74, .45)), "fire pit": (.55, (1.0, .62, .32)), "floor lamp": (.45, (1.0, .8, .52)),
                 "lightbulb": (.36, (1.0, .9, .7)), "light bulb": (.36, (1.0, .9, .7))}


def _point_lights(G):
    """lamps / fires / candles in the frame light the room: G.lights (pos, radius, colour, oid) and G.pointlight (HxW
    0..1, the pool each throws on walls, floor and nearby objects; folded into G.lightmap with max). Fires are always
    lit, lamps from dusk on (a day lamp throws a faint pool)."""
    H, W = G.obj.shape
    t = G.light.get("time", "day")
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    PL = np.zeros((H, W), np.float32)
    lights = []
    y0 = G.horizon
    for oid, o in G.objects.items():
        c = o["concept"]
        if c not in LIGHT_SOURCES:
            continue
        rk, col = LIGHT_SOURCES[c]
        fire = c in ("campfire", "fire", "bonfire", "fireplace", "fire pit", "candle", "torch")
        k = 1.0 if (t in ("night", "sunset") or fire) else .35
        x0, yt, x1, yb = o["bbox"]
        lx = (x0 + x1) / 2
        ly = yt + (yb - yt) * (.35 if not fire else .6)
        r = W * rk
        # on the floor (below the horizon) a pool is flattened by perspective; on a wall it is round
        sy = np.where(yy > y0, 2.2, 1.0)
        d = np.hypot(xx - lx, (yy - ly) * sy) / r
        pool = np.clip(1 - d, 0, 1) ** 1.6 * k
        PL = np.maximum(PL, pool)
        lights.append({"pos": (float(lx), float(ly)), "radius": float(r), "color": col, "concept": c, "oid": oid,
                       "strength": float(k)})
    # windows in a room's back wall (scenes.window) are the day's light: the pane is bright, the wall glows round it and a
    # patch of light falls on the floor in front of it, widening toward the viewer
    for (wx, wy, ww, wh) in getattr(G, "_windows", ()):
        if t == "night":
            continue
        kw = 1.0 if t == "day" else .8
        cxw, cyw = wx + ww / 2, wy + wh / 2
        pane = (xx >= wx) & (xx <= wx + ww) & (yy >= wy) & (yy <= wy + wh)
        glow = np.clip(1 - np.hypot((xx - cxw) / (ww * 1.3), (yy - cyw) / (wh * 1.3)), 0, 1) ** 1.5 * .6
        fl = yy > y0
        tt = np.clip((yy - y0) / max(1.0, H - y0), 0, 1)
        half = ww * (.6 + 1.2 * tt)
        sx = cxw + (xx * 0 + (cxw - W / 2) * .5 * tt)   # the patch slants away from the window side
        # soft-sided, and only on the floor and what lies on it (not up the sofa's front)
        flatm = (G.obj == 0) | np.isin(G.obj, [o_ for o_, ob in G.objects.items() if ob["inst"] is not None
                                               and getattr(ob["inst"], "concept", "") in ("rug", "picnic blanket", "towel")])
        side = np.clip((half - np.abs(xx - sx)) / (ww * .35), 0, 1)
        pf = np.where(fl & flatm, side * np.clip(1 - tt / .85, 0, 1) ** .7 * .75, 0)
        pool = np.maximum(np.maximum(glow, pf), pane.astype(np.float32)) * kw
        PL = np.maximum(PL, pool)
        lights.append({"pos": (float(cxw), float(cyw)), "radius": float(max(ww, wh) * 1.3), "color": (1.0, .97, .9),
                       "concept": "window", "oid": 0, "strength": float(kw), "rect": (float(wx), float(wy), float(ww), float(wh))})
    G.lights = lights
    G.pointlight = PL
    if lights:
        # at night / dusk the key (moon, dim sky) is weak next to the lamp: the key map is dimmed, the pools screened on
        kk = {"night": .55, "sunset": .8}.get(t, 1.0) if any(L_["concept"] != "window" for L_ in lights) else .85
        Lk = G.lightmap * kk
        G.lightmap = np.clip(Lk + PL * (1 - Lk), 0, 1).astype(np.float32)


def _flat_shapes(G):
    """the picture as flat colour shapes (what a flat / vector illustrator or a first wash works from): G.seg (int32,
    connected areas of one object + part whose drawn colour has no jump > gb_seg) and G.base (HxWx3, each shape's
    median drawn colour). Shading gradients stay inside one shape; drawn markings (a blaze, a window, a mane) split."""
    from scipy import ndimage
    H, W = G.obj.shape
    A = G.albedo
    key = G.obj.astype(np.int64) * 1024 + G.part.astype(np.int64)
    key = np.where(G.obj == 0, G.region.astype(np.int64) * 1024 + 7, key)
    T = float(_EXP.get("gb_seg", 30))
    cut = np.zeros((H, W), bool)
    dx = (np.abs(A[:, 1:] - A[:, :-1]).max(-1) > T) | (key[:, 1:] != key[:, :-1])
    dy = (np.abs(A[1:] - A[:-1]).max(-1) > T) | (key[1:] != key[:-1])
    cut[:, :-1] |= dx
    cut[:-1] |= dy
    lab, n = ndimage.label(~cut)
    if n:
        sizes = ndimage.sum(np.ones((H, W)), lab, np.arange(1, n + 1))
        lab[np.isin(lab, np.nonzero(sizes < 4)[0] + 1)] = 0
        miss = lab == 0
        if miss.any() and (~miss).any():
            _, (iy, ix) = ndimage.distance_transform_edt(miss, return_indices=True)
            lab[miss] = lab[iy[miss], ix[miss]]
    idx = np.unique(lab)
    B = np.zeros((H, W, 3), np.float32)
    for c in range(3):
        med = ndimage.median(A[..., c], lab, idx)
        lut = np.zeros(int(idx.max()) + 1, np.float32)
        lut[idx] = med
        B[..., c] = lut[lab]
    G.seg = lab.astype(np.int32)
    G.base = B


def _regions(G):
    """backdrop regions: the setting drawn without ids (walls, windows, hills, rugs) split where the drawn colour
    jumps. G.bedge (uint8, 1 = a colour edge in the backdrop or a layer change) and G.region (int32: object id for
    object pixels, 100000 + k for the k-th backdrop region)"""
    from scipy import ndimage
    H, W = G.obj.shape
    A = G.albedo
    bg = G.obj == 0
    d = np.zeros((H, W), np.float32)
    dx = np.abs(A[:, 1:] - A[:, :-1]).max(-1)
    dy = np.abs(A[1:] - A[:-1]).max(-1)
    d[:, :-1] = np.maximum(d[:, :-1], dx)
    d[:-1] = np.maximum(d[:-1], dy)
    lay = G.layer
    lc = np.zeros((H, W), bool)
    lc[:, :-1] |= lay[:, :-1] != lay[:, 1:]
    lc[:-1] |= lay[:-1] != lay[1:]
    E = bg & ((d > float(_EXP.get("gb_edge", 28))) | lc)
    lab, n = ndimage.label(bg & ~E)
    if n:   # edge pixels and specks (< 6 px) join their nearest region
        sizes = ndimage.sum(np.ones((H, W)), lab, np.arange(1, n + 1))
        small = np.isin(lab, np.nonzero(sizes < 6)[0] + 1)
        lab[small] = 0
        miss = bg & (lab == 0)
        if miss.any() and (lab > 0).any():
            _, (iy, ix) = ndimage.distance_transform_edt(lab == 0, return_indices=True)
            lab[miss] = lab[iy[miss], ix[miss]]
    R = np.where(bg, np.where(lab > 0, lab + 100000, 100000), G.obj).astype(np.int32)
    G.region = R
    G.bedge = (E & bg).astype(np.uint8)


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
        # the painter supersamples 2x internally: asking for size/2 gives its buffers at exactly `size` (and the same
        # memory as plot() at this size - at R = size it held ~17 GB at 1024)
        A = _sl.paint(scene, text, max(32, (size + 1) // 2), seed, "smooth", trace)
    finally:
        _sl.CAPTURE.pop("on", None)
    if A is None or "GI" not in _sl.CAPTURE:
        return None
    return _from_still(text, scene, trace, seed, size, A, dict(_sl.CAPTURE))


# the still-life painter's materials (stilllife.MATTE ... WOOD) -> ours
_STILL_MAT = ["none", "fruit", "ceramic", "glass", "metal", "cloth", "paper", "flame", "water", "glass", "wax", "straw",
              "wood"]


def _from_still(text, scene, trace, seed, size, A, C):
    """the still-life painter's world-space G-buffer (y up, z toward the front of the table) -> ours"""
    H = W = size
    # The still-life painter emits even sides. Crop the extra border consistently
    # across colour, object IDs, materials and normals at odd output sizes.
    if np.shape(C["GI"]) == (size + 1, size + 1):
        for key in ("GI", "GM", "GN", "A", "on_table", "on_wall", "GC", "GD"):
            C[key] = np.asarray(C[key])[:size, :size]
    SS = max(1, int(np.asarray(C["GI"]).shape[0]) // size)
    sl = (slice(SS // 2, None, SS), slice(SS // 2, None, SS))

    def down(X):
        X = np.asarray(X)
        return X.reshape(H, SS, W, SS, *X.shape[2:]).mean((1, 3)) if SS > 1 else X
    GI = np.asarray(C["GI"])[sl].astype(np.int32)
    GM = np.asarray(C["GM"])[sl]
    sphi, cphi = C["sphi"], C["cphi"]

    def to_screen(N):   # world (x right, y up, z to the table front) -> screen (x right, y down, z to the viewer)
        return np.stack([N[..., 0], -(N[..., 1] * cphi - N[..., 2] * sphi), N[..., 1] * sphi + N[..., 2] * cphi], -1)
    N = to_screen(down(np.asarray(C["GN"], np.float64)))
    nn = np.linalg.norm(N, axis=-1, keepdims=True)
    N = np.where(nn > 1e-6, N / np.maximum(nn, 1e-6), np.array([0, 0, 1.0]))
    rgb = np.clip(down(np.asarray(C["A"], np.float64)), 0, 255).astype(np.float32)
    G = GBuffer()
    G.text, G.seed, G.size, G.scene, G.trace = text, seed, size, scene, trace
    ot = np.asarray(C["on_table"])[sl]
    rows = np.nonzero(ot.any(1))[0]
    G.horizon = float(rows.min()) if len(rows) else H * .45
    G.rgb = rgb
    G.albedo = np.clip(down(np.asarray(C["GC"], np.float64)), 0, 255).astype(np.float32)
    G.value = (rgb @ LUM) / 255.0
    G.obj = GI
    G.part = np.zeros((H, W), np.int16)
    lay = np.full((H, W), 2, np.uint8)
    lay[GI > 0] = 0
    G.layer = lay
    G.normal = N.astype(np.float32)
    Ld = to_screen(np.asarray(C["Ld"], np.float64))
    Ld = Ld / max(np.linalg.norm(Ld), 1e-6)
    key = np.asarray(C.get("key", (1, 1, 1)), float)
    G.light = {"dir": tuple(float(v) for v in Ld), "key": tuple(float(v) for v in key), "sky": (230.0, 220.0, 205.0),
               "ambient": .45, "time": C.get("time", "day"), "sun": (W * (.1 if C.get("light_side", -1) < 0 else .9), 0.0)}
    G.lightmap = np.clip((G.normal @ Ld.astype(np.float32)) * .5 + .5, 0, 1).astype(np.float32)
    G.shadow = np.zeros((H, W), np.float32)
    fl = C.get("flame")
    if fl is not None and len(fl):   # every candle flame is a point light: its pool goes into the light map
        cx_, cy_, s_, sp_, cp_ = C["proj"]
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        for X_, Y_, Z_ in np.asarray(fl, float):
            fx_ = (cx_ + s_ * X_) / SS
            fy_ = (cy_ - s_ * (Y_ * cp_ - Z_ * sp_)) / SS
            rr = np.hypot(xx - fx_, yy - fy_) / (W * .45)
            G.lightmap = np.maximum(G.lightmap, np.clip(1 - rr, 0, 1) ** 1.5)
    # depth: the painter's view depth (bigger = nearer) -> 0 near .. 1 far over the picture's range
    D = np.asarray(C["GD"])[sl].astype(np.float64)
    ok = D > -1e8
    lo, hi = (np.percentile(D[ok], 1), np.percentile(D[ok], 99)) if ok.any() else (0, 1)
    G.depth = np.where(ok, np.clip((hi - D) / max(hi - lo, 1e-6), 0, 1), 1.0).astype(np.float32)
    M = np.zeros((H, W), np.int16)
    for k, nm in enumerate(_STILL_MAT):
        M[GM == k] = MAT[nm]
    M[(GI == 0) & ot] = MAT["wood"] if not (C["plan"] or {}).get("sill") else MAT["stone"]
    M[(GI == 0) & ~ot] = MAT["wood"]   # the table's front face and below
    M[(GI == 0) & np.asarray(C["on_wall"])[sl]] = MAT["wall"]
    G.mat = M
    kinds = dict(C["objs"])
    plan_objs = (C["plan"] or {}).get("objects", [])
    contents = {o.get("kind"): (o.get("contents") or {}).get("kind") for o in plan_objs}
    objs = {}
    big = 0
    for oid in [int(v) for v in np.unique(GI) if v]:
        ys, xs = np.nonzero(GI == oid)
        if oid in kinds:
            concept, role = kinds[oid], "prop"
        elif oid == 1:
            concept, role = "tablecloth", "support"
        elif oid == 5:
            concept, role = "pan", "prop"
        else:
            base = max([k for k in kinds if k <= oid] or [0])
            concept, role = (contents.get(kinds.get(base)) or "%s item" % kinds.get(base, "thing")), "prop"
        cm = _mat_table().get(concept) or _mat_table().get(concept.split(" ")[-1])
        if cm:   # the concept's material where the painter only said "matte"
            M[ys[M[ys, xs] == 0], xs[M[ys, xs] == 0]] = MAT[cm]
        mm = np.bincount(M[ys, xs].astype(np.int64), minlength=len(MATERIALS)).argmax()
        objs[oid] = {"concept": concept, "word": concept, "role": role, "material": MATERIALS[int(mm)], "color": None,
                     "pose": None, "facing": None, "bbox": (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1),
                     "area": int(len(ys)), "parts": {}, "inst": None, "main": False,
                     "depth": float(np.median(G.depth[ys, xs]))}
        if role != "support" and len(ys) > big:
            big = len(ys)
    # the subject: the biggest thing (and what is in / on it); everything on the table is the subject plane
    first = plan_objs[0].get("kind") if plan_objs else None   # the first thing the prompt names, else the biggest
    cand = [o for o in objs if o in kinds and kinds[o] == first] or [o for o in objs if objs[o]["role"] != "support"]
    subj = max(cand, key=lambda o: objs[o]["area"], default=None)
    if subj is not None:
        objs[subj]["role"], objs[subj]["main"] = "subject", True
        for o in objs:
            same = o in kinds and kinds[o] == kinds.get(subj)   # "three candles": all three
            inside = o not in kinds and o >= 10 and (o - 10) // 100 == (subj - 10) // 100   # the bowl's pears
            if o != subj and (same or inside):
                objs[o]["role"] = "subject"
    P = np.full((H, W), 2, np.uint8)
    P[GI > 0] = 3
    P[(GI == 0) & np.asarray(C["on_wall"])[sl]] = 1
    for o in objs.values():
        o["plane"] = "subject" if o["role"] != "support" else "mid"
    G.plane = P
    G.objects = objs
    S = np.isin(GI, [o for o in objs if objs[o]["role"] == "subject"])
    if S.any():
        ys, xs = np.nonzero(S)
        fx, fy = xs.mean(), ys.mean()
        r0 = max(H * .1, .3 * np.hypot(np.ptp(xs), np.ptp(ys)))
    else:
        fx, fy, r0 = W / 2, H * .6, H * .15
    from .craft import _budget_map
    B = _budget_map(H, W, fx, fy, r0, S, None)
    G.focal = np.clip((B - B.min()) / max(1e-6, 1 - B.min()), 0, 1).astype(np.float32)
    G.focus = (float(fx), float(fy), float(r0))
    G.fdir = np.zeros((H, W, 2), np.float32)
    G.zrel = np.zeros((H, W), np.float32)
    G.marks = np.zeros((H, W), np.float32)
    G.pointlight = np.zeros((H, W), np.float32)
    G.lights = []
    if fl is not None and len(fl):
        G.pointlight = np.clip(G.lightmap - np.clip((G.normal @ Ld.astype(np.float32)) * .5 + .5, 0, 1), 0, 1)
        G.lights = [{"pos": (float((cx_ + s_ * X_) / SS), float((cy_ - s_ * (Y_ * cp_ - Z_ * sp_)) / SS)),
                     "radius": W * .45, "color": (1.0, .72, .42), "concept": "candle", "oid": 0}
                    for X_, Y_, Z_ in np.asarray(fl, float)]
    G.edge = edges(G.obj, G.part)
    _regions(G)
    _flat_shapes(G)
    trace.append("gbuf: still-life painter's G-buffer, %d objects" % len(objs))
    return G


# --------------------------------------------------------------------------------------------- media registry
RENDERERS = {}
PHRASES = {}
_LOADED = [False]


OFF_BY_DEFAULT = set()   # media registered with default=False: only with PYDRAW_EXP media_<name>=1 (or style=<name>)


def register(name, phrases=(), scale=1.0, default=True):
    """decorator: fn(G, seed, trace) -> HxWx3 image paints the medium `name`. phrases: extra words / phrases in a
    prompt that pick this medium (matched on word boundaries, lower case). scale: draw the G-buffer at size*scale and
    resize the result to size (e.g. .5 for a slow simulation). default=False: the medium is registered but off
    (the old filter keeps the word) until PYDRAW_EXP media_<name>=1, or plot(style=<name>) asks for it by name."""
    def deco(fn):
        RENDERERS[name] = (fn, float(scale))
        if not default:
            OFF_BY_DEFAULT.add(name)
        else:
            OFF_BY_DEFAULT.discard(name)
        for p in phrases:
            PHRASES[p.lower()] = name
        return fn
    return deco


def _load_media():
    if _LOADED[0]:
        return
    _LOADED[0] = True
    import importlib
    from pkgutil import iter_modules
    # The portable renderer imports PyDraw directly from a source ZIP.
    # Filesystem globbing would skip both paint and ink in that case.
    paths = importlib.import_module(__package__).__path__
    for mod in sorted(m.name for m in iter_modules(paths) if not m.ispkg and m.name.startswith("media_")):
        try:
            importlib.import_module("." + mod, __package__)
        except Exception as ex:   # a broken medium falls back to the old filter, loudly in the trace
            _ERRORS.append("%s: %s" % (mod, str(ex)[:120]))


_ERRORS = []


def _on(name):
    if _EXP.get("media", "1") == "0":
        return False
    return _EXP.get("media_" + name, "0" if name in OFF_BY_DEFAULT else "1") != "0"


def medium_for(text, scene, style=None):
    """the registered medium a prompt / style argument asks for, or None"""
    if _EXP.get("media", "1") == "0":
        return None
    _load_media()
    if not RENDERERS:
        return None
    if style and style not in ("pixel", "smooth") and style in RENDERERS and _EXP.get("media_" + style, "1") != "0":
        return style
    if PHRASES:   # a lane's own phrases are more specific than the parser's coarse style ("ink and wash" -> watercolor)
        import re
        low = " " + " ".join(re.findall(r"[a-z0-9]+", text.lower())) + " "
        for p in sorted(PHRASES, key=len, reverse=True):
            if (" " + p + " ") in low and _on(PHRASES[p]) and PHRASES[p] in RENDERERS:
                return PHRASES[p]
    for k in ("art", "style"):
        c = scene.get(k)
        if c and c in RENDERERS and _on(c):
            return c
    return None


def render_medium(name, text, scene, rng, trace, seed, size):
    from .canvas import Image
    fn, scale = RENDERERS[name]
    gs = int(min(MAX_SIZE, max(64, round(size * scale))))
    G = _build(text, scene, rng, trace, seed, gs)
    trace.append("gbuf: medium '%s' paints from the G-buffer (%d px)" % (name, gs))
    from . import picplan as _pp   # wave 19 (plan): the picture's value plan before the medium (knobs pp_*, default off)
    _pp.run_gbuf(G, trace)
    plan_hook(G, name, trace)
    out = np.asarray(fn(G, seed, trace), np.float64)
    if out.shape[0] != size:
        out = _resize(out, size)
    img = Image(np.clip(out, 0, 255), scene, trace)
    if _pp.claim_level():
        try:
            inst = {k: o.get("inst") for k, o in (getattr(G, "objects", None) or {}).items()}
            img.claim = _pp.claim(scene, "medium:" + name, ids=G.obj, inst=inst, y0=G.horizon, size=size, seed=seed)
            img.claim["_ids"] = G.obj
        except Exception as ex:
            trace.append("picplan: claim failed (%s)" % str(ex)[:80])
    return img


def plan_hook(G, name, trace):
    """wave 16 plan lane: the picture-level value plan / veil / edges / gamut (pydraw/plan.py) before the medium paints"""
    if _EXP.get("plan", "1") == "0":
        return G
    try:
        from . import plan
        return plan.apply(G, name, trace)
    except Exception as ex:   # a planning pass must never take the picture down
        trace.append("plan: failed (%s)" % str(ex)[:80])
        return G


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
            ("marks", gray(.5 + G.marks * 2)), ("region", _idcolors(G.region.astype(np.int64) + 3, 13)), ("base", G.base),
            ("edge", gray(1 - np.maximum(G.edge, G.get("bedge", G.edge) * .5).astype(np.float32)))]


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
