"""One lighting model for every drawn object (wave 13, form lane).

Every concept still draws its own colours, but a picture should have ONE light. This pass runs once on the drawn
canvas (pixel ids + colours) and gives each object volume from its own silhouette, lit by the scene's key light:

  normals   pseudo-normals from the object's mask: distance to the edge + local thickness (the radius of the biggest
            disc inside the shape that covers the pixel) -> a tube / sphere profile; legs are thin tubes, a body a fat
            one. Per form kind: round (bodies, fruit, pots, trees), box (buildings, vehicles, furniture: flat front, a
            bevelled rim), flat (rugs, posters, paths: no volume), emissive / sky things (untouched).
  flatten   the concept's own per-primitive shading is partly flattened (big form first, small forms second)
  key       direction + colour from what the scene decided: the sun / moon side (ctx.L, already side-keyed for pixel art),
            time of day (white noon, orange sunset key with violet shadows, cool moon), and point lights - a lamp /
            lantern / fire / candle in the frame lights nearby objects from its own direction
  bands     4 cel bands: lit (key-tinted) / mid / core shadow (hue-shifted toward the sky colour, never grey) with a
            terminator line (darker, richer) / reflected light (down-facing shadow tinted by the ground colour)
  contact   ambient occlusion where an object stands on the ground and where a nearer object overlaps it

Interface for other lanes (world's materials, figures' rigs):
  light(cv, oid)  -> HxW float32, the key light 0..1 on that object's pixels (NaN outside); computed lazily, cached
  band(cv, oid)   -> HxW int8 band 0 shadow, 1 terminator, 2 mid, 3 lit (-1 outside)
  instance hints (optional): it.form_kind in round/box/flat/emissive, it.form_skip, it.form_gloss (0..1)
  cv.nbuf (HxWx3 float, zero = no hint): normals a concept / rig painted itself; used instead of the silhouette's
Knobs (PYDRAW_EXP): formlight=0 = master (old pixelcraft.form_shadow); fl_flat (flatten 0..1), fl_ao, fl_point,
fl_occ, fl_box, fl_bounce.
"""
import os
import numpy as np

_EXP = dict(kv.split("=") for kv in os.environ.get("PYDRAW_EXP", "").split(",") if "=" in kv)
LUM = np.array([.3, .59, .11])


OFF_BY_DEFAULT = {"fl_room"}   # critic5 16:03: the lamplit-room falloff read as a disc laid over the room


def on(name="formlight"):
    if _EXP.get("craft", "1") == "0" or _EXP.get("formlight", "1") == "0":
        return False
    return _EXP.get(name, "0" if name in OFF_BY_DEFAULT else "1") != "0"


def knob(name, default):
    return float(_EXP.get(name, default))


SKY_THINGS = {"cloud", "rainbow", "sun", "full moon", "crescent moon", "moon", "star", "planet", "spiral galaxy", "black hole",
              "solar system", "lightning bolt", "tornado", "musical note", "heart", "smiley", "peace sign", "yin yang",
              "infinity symbol", "swirl", "dashed line", "fireworks", "aurora", "wave"}
FLAT = {"rug", "picnic blanket", "puddle", "walkway", "poster", "picture frame", "chessboard", "envelope", "newspaper",
        "napkin", "diploma", "sign", "flag", "mirror", "window", "door", "wall", "towel", "open book", "paint palette",
        "chalkboard", "lily pad", "pizza", "pancake", "leaf", "feather", "cash", "coin", "playing card", "telephone wire",
        "stop sign", "dartboard", "clock", "tray", "plate", "skis", "snowboard", "surfboard", "fence", "bridge", "deck",
        "ladder", "marina", "boxing ring", "rectangle", "square", "triangle", "dashed line", "sleeping bag", "shadow"}
BLDG = {"house", "castle", "church", "red barn", "barn", "lighthouse", "tower", "skyscraper", "greek temple", "pyramid",
        "eiffel tower", "windmill", "water tower", "phone booth", "igloo", "gazebo", "treehouse", "birdhouse", "well",
        "obelisk", "shed", "cottage", "sandcastle", "tent", "fireplace", "carousel", "jungle gym", "slide", "seesaw",
        "swing", "ferris wheel", "wind turbine", "bridge", "fountain", "statue"}
SLAB = {"car", "bus", "truck", "pickup truck", "ambulance", "police cruiser", "train", "tractor", "bulldozer",
        "excavator", "forklift", "tank", "van", "taxi", "f1 car", "go kart", "golf cart", "crane", "bed", "couch",
        "sofa", "armchair", "refrigerator", "oven", "microwave", "toaster", "tv", "computer", "laptop",
        "vending machine", "piano", "grand piano", "crate", "box", "treasure chest", "suitcase", "toolbox", "gift",
        "cube", "book", "trash can", "sink", "toilet", "speaker", "radio", "typewriter", "calculator", "cell phone",
        "game controller", "submarine", "boat", "pirate ship", "rocket", "spaceship", "blimp", "airplane",
        "helicopter", "beach chair", "wheelbarrow", "shopping cart", "tv remote", "computer keyboard", "toaster",
        "blender", "aquarium"}
GLOSS = {"car", "bus", "truck", "pickup truck", "ambulance", "police cruiser", "f1 car", "go kart", "train", "kettle",
         "teapot", "trophy", "crown", "helmet", "bowling ball", "crystal ball", "apple", "cherry", "tomato", "bottle",
         "wine glass", "vase", "bell", "trumpet", "tuba", "saxophone", "spaceship", "rocket", "robot", "submarine",
         "sphere", "frying pan", "cooking pot", "soda can", "plum", "eggplant", "bell pepper", "ufo"}
LAMPS = {"lamp", "lantern", "street lamp", "streetlight", "lamppost", "floor lamp", "oil lamp", "jack-o-lantern", "lightbulb",
         "light bulb"}   # things with a glass / paper body that lights up (not a fireplace's bricks)
ROUND = {"apple", "pear", "orange", "banana", "lemon", "peach", "plum", "cherry", "tomato", "pumpkin", "watermelon", "melon",
         "coconut", "avocado", "mango", "kiwi", "onion", "potato", "eggplant", "bell pepper", "garlic", "radish", "carrot",
         "broccoli", "lettuce", "cucumber", "corn", "egg", "bread", "croissant", "bagel", "donut", "cupcake", "muffin",
         "cake", "pie", "burger", "ball", "soccer ball", "beach ball", "basketball", "bowling ball", "golf ball", "sphere",
         "balloon", "snowman", "rock", "boulder", "mushroom", "acorn", "pinecone", "walnut", "peanut", "seashell", "cactus",
         "tree", "pine", "palm tree", "bush", "potted plant", "haystack", "teapot", "kettle", "vase", "jar", "pot",
         "cooking pot", "bowl", "cup", "barrel", "bucket", "bell", "globe", "crystal ball", "hot air balloon", "teddy bear",
         "robot", "astronaut", "alien", "ghost", "scarecrow", "statue", "bust", "skull", "cone", "cylinder", "igloo",
         "beehive", "bird nest", "pillow", "tree stump", "lantern", "drum", "helmet", "trophy"}
LIGHTS = {"lamp", "lantern", "candle", "campfire", "fire", "bonfire", "torch", "street lamp", "streetlight", "lamppost",
          "fireplace", "jack-o-lantern", "oil lamp", "fire pit", "floor lamp", "lightbulb", "light bulb"}


def _emissive(c):
    from .atmos import EMISSIVE
    return c in EMISSIVE or c in SKY_THINGS or c in LIGHTS


def kind_of(it, sub):
    """form kind of an instance: an explicit hint wins, then the name tables, then the silhouette's rectangularity"""
    k = getattr(it, "form_kind", None) if it is not None else None
    if k:
        return k
    if it is None:
        return "round"
    c = it.concept
    info = getattr(it, "info", None) or {}
    if getattr(it, "form_skip", False) or _emissive(c) or info.get("row") == "sky":
        return "emissive"
    if (getattr(it, "attrs", None) or {}).get("text"):
        return "flat"
    if info.get("animal") or c == "person":
        return "round"
    if c in FLAT:
        return "flat"
    if c in BLDG:
        return "bldg"
    if c in SLAB:
        return "slab"
    if c in ROUND or info.get("_organic"):
        return "round"
    return "keep"   # rule: anything not known to be a rounded form keeps its drawn planes (only contact + key tint)


# ------------------------------------------------------------------------------------------------ geometry
def local_thickness(D, step=1):
    """radius of the largest inscribed disc covering each pixel (Hildebrand local thickness) from the distance map"""
    from scipy import ndimage
    R = np.where(D > 0, 1.0, 0.0)
    rmax = int(np.ceil(D.max()))
    for r in range(2, rmax + 1, step):
        core = D >= r
        if not core.any():
            break
        reach = ndimage.distance_transform_edt(~core) <= r - .5
        R[reach & (D > 0)] = r
    return np.maximum(R, D)


def normals(sub, kind, bevel=2.5):
    """(nx, ny, nz) per pixel of the boolean mask `sub` (y down, z toward the viewer)"""
    from scipy import ndimage
    pad = 2
    M = np.pad(sub, pad)
    D = ndimage.distance_transform_edt(M)
    gy, gx = np.gradient(ndimage.gaussian_filter(D, .8))
    g = np.hypot(gx, gy) + 1e-6
    ox, oy = -gx / g, -gy / g      # outward direction (toward the nearest edge)
    if kind == "slab":
        # rule: a vehicle / sofa / bed body is a slab with a rounded top and underside: per column, the top rows face
        # up (lit), the bottom rows face down (shade), and a narrow bevel turns the two ends
        rows = np.arange(M.shape[0])[:, None]
        top = np.where(M.any(0), M.argmax(0), 0)
        bot = np.where(M.any(0), M.shape[0] - 1 - M[::-1].argmax(0), 1)
        v = np.clip((rows - top) / np.maximum(bot - top, 1), 0, 1)
        ny = (v - .45) * 1.3
        ny = np.clip(ny, -.75, .8)
        te = np.clip(1 - (D - .5) / bevel, 0, 1) * .6
        nx = ox * te
        nz = np.sqrt(np.maximum(0, 1 - nx * nx - ny * ny))
        s = (slice(pad, -pad), slice(pad, -pad))
        return nx[s], ny[s], nz[s]
    if kind in ("box", "bldg", "keep"):
        t = np.clip(1 - (D - .5) / bevel, 0, 1) * .8   # flat front, a rounded rim one or two pixels wide
    else:
        R = local_thickness(D)
        R = ndimage.gaussian_filter(R, 1.0)
        tl = np.clip(1 - (D - .5) / np.maximum(R, 1), 0, 1)
        # body-level: the whole silhouette as one form, so a head or a paw is not a separate little ball
        tg = np.clip(1 - (D - .5) / max(1.0, D.max() * .95), 0, 1)
        t = tl * knob("fl_local", .45) + tg * (1 - knob("fl_local", .45))
        t = np.sqrt(t) * .5 + t * .5            # sphere-ish: the rim turns fast, the middle faces the viewer
    t = np.clip(t, 0, .97)
    nx, ny = ox * t, oy * t
    nz = np.sqrt(np.maximum(0, 1 - nx * nx - ny * ny))
    s = (slice(pad, -pad), slice(pad, -pad))
    return nx[s], ny[s], nz[s]


# ------------------------------------------------------------------------------------------------ lights
def _key(cv):
    """direction (unit, y down, z to viewer), key colour 0..1, shadow tint, strength"""
    L = getattr(cv, "light", None)
    t = getattr(cv, "time", "day")
    sx = 1.0 if getattr(cv, "light_dx", 0) >= 0 else -1.0
    zf = knob("fl_z", .62)   # rule: pixel-art key = upper front side: the shadow is the far third, not half the body
    if t == "sunset":
        d = np.array([sx * .8, -.3, zf * .8])
    elif t == "night":
        d = np.array([sx * .6, -.6, zf])
    else:
        d = np.array([sx * .6, -.62, zf])
    d = d / np.linalg.norm(d)
    key = np.array(L.key if L is not None else (1, 1, 1), float)
    sky = np.array(L.sky if L is not None else (150, 190, 240), float)
    return d, key, sky


def _point_lights(cv, I):
    """lamps / lanterns / fires in the frame at night or dusk: (x, y, radius, colour)"""
    t = getattr(cv, "time", "day")
    if t not in ("night", "sunset") or not on("fl_point"):
        return []
    out = []
    for oid, it in (getattr(cv, "id_concept", None) or {}).items():
        if it in LIGHTS:
            ys, xs = np.nonzero(I == oid)
            if len(ys) < 4:
                continue
            inst = cv.id_inst.get(oid)
            h = max(ys.max() - ys.min(), 4)
            # the flame / bulb sits in the upper part of the drawn thing
            cy = ys.min() + h * (.35 if it not in ("campfire", "fire", "bonfire", "fire pit") else .6)
            out.append((xs.mean(), cy, max(cv.h * .32, h * 3.0), np.array([1.0, .72, .42])))
    return out


def _gather(cv):
    I = np.asarray(cv.ids, np.int64)
    return I


# ------------------------------------------------------------------------------------------------ the pass
def _object_light(cv, I, oid, sub, y0, x0, it, kind, key_d, pts):
    """the light value (0..1, key dot normal, plus point lights) on the object's bounding box, and its normals"""
    nb = getattr(cv, "nbuf", None)
    nx, ny, nz = normals(sub, kind, bevel=knob("fl_box", 2.5))
    if nb is not None:
        h, w = sub.shape
        hint = nb[y0:y0 + h, x0:x0 + w]
        has = (np.abs(hint).sum(-1) > 0) & sub
        if has.any():   # a concept / rig painted its own normals: blend 60 / 40 with the body-level silhouette normal
            nx = np.where(has, hint[..., 0] * .6 + nx * .4, nx)
            ny = np.where(has, hint[..., 1] * .6 + ny * .4, ny)
            nz = np.where(has, hint[..., 2] * .6 + nz * .4, nz)
            n = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-6
            nx, ny, nz = nx / n, ny / n, nz / n
    s = nx * key_d[0] + ny * key_d[1] + nz * key_d[2]
    pl = np.zeros(sub.shape)
    for (px, py, rad, col) in pts:
        h, w = sub.shape
        yy, xx = np.mgrid[y0:y0 + h, x0:x0 + w]
        dx, dy = px - xx, py - yy
        dist = np.hypot(dx, dy) + 1e-6
        if dist[sub].min() > rad:
            continue
        lx, ly, lz = dx / dist, dy / dist, .45
        ln = np.sqrt(lx * lx + ly * ly + lz * lz)
        ss = (nx * lx + ny * ly + nz * lz) / ln
        fall = np.clip(1 - dist / rad, 0, 1) ** 1.5
        pl = np.maximum(pl, np.clip(ss, 0, 1) * fall)
    return s, pl, (nx, ny, nz)


def apply(A, I, cv, trace, smooth=False):
    """relight every object of the canvas (A: HxWx3 float, I: ids). Returns the new A. smooth=True (the anti-aliased
    renderer): the same light as continuous ramps instead of cel bands"""
    if not on() or (smooth and not on("fl_smooth")):
        return A
    from scipy import ndimage
    H, W = I.shape
    key_d, key, sky = _key(cv)
    t = getattr(cv, "time", "day")
    pts = _point_lights(cv, I)
    insts = getattr(cv, "id_inst", None) or {}
    flat_k = knob("fl_flat", 0)
    out = A.copy()
    LT = np.full((H, W), np.nan, np.float32)
    BD = np.full((H, W), -1, np.int8)
    AO = np.ones((H, W))
    SP = np.zeros((H, W), bool)
    cv.form_ao, cv.form_key, cv.form_spec = AO, key_d, SP
    cv.form_light, cv.form_band = LT, BD
    ids, cnt = np.unique(I, return_counts=True)
    n_obj = 0
    night = t == "night"
    indoor = getattr(cv, "place", None) in ("studio", "table", "room", "kitchen", "bathroom", "bedroom", "office")
    # colour of the light bands, by time of day: key tint on the lit side, sky-ward hue shift in the shadow
    keyc = np.clip(key / max(key.max(), 1e-3), 0, 1)
    warm = (keyc - keyc.mean()) * knob("fl_warm", .35)
    if t == "sunset":
        lit_g, sh_g = 1.08 + warm, np.array([.68, .64, .82])
    elif night:
        lit_g, sh_g = np.array([.98, 1.02, 1.1]), np.array([.64, .66, .82])
    elif indoor:
        lit_g, sh_g = np.array([1.1, 1.06, .98]), np.array([.72, .7, .8])
    else:
        lit_g, sh_g = np.array([1.1, 1.08, 1.0]), np.array([.7, .72, .86])
    sky_n = sky / max(sky.max(), 1)
    sh_g = sh_g * .8 + sh_g.mean() * sky_n * .2
    for oid, c in zip(ids, cnt):
        if oid == 0 or c < 40:
            continue
        it = insts.get(int(oid))
        ys, xs = np.nonzero(I == oid)
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        sub = I[y0:y1, x0:x1] == oid
        kind = kind_of(it, sub)
        if int(oid) in (getattr(cv, "glow_ids", None) or ()):
            kind = "emissive"   # a glowing thing is the brightest value around it: no shadow side
        if kind == "emissive" and it is not None and it.concept in LAMPS and pts and on("fl_glow"):
            # rule (lit lamp body): at night a lantern / lamp's own glass is lit - its light panes go warm and bright
            reg = out[y0:y1, x0:x1]
            X = reg[sub]
            lum = X @ LUM
            hi_ = lum >= np.percentile(lum, 60)
            X[hi_] = X[hi_] * .35 + np.array([255, 214, 140.]) * .65
            reg[sub] = X
            continue
        if kind in ("emissive", "flat"):
            continue
        s, pl, (nx, ny, nz) = _object_light(cv, I, oid, sub, y0, x0, it, kind, key_d, pts)
        _NB = getattr(cv, "form_normal", None)   # wave 15 (gbuf): the normals kept per pixel when a G-buffer asks
        if _NB is not None:
            _NB[y0:y1, x0:x1][sub] = np.stack([nx[sub], ny[sub], nz[sub]], -1)
        reg = out[y0:y1, x0:x1]
        X = reg[sub]
        # --- how far does the concept's own shading already agree with the key? (low-frequency luminance vs the light)
        lum = X @ LUM
        sv = s[sub]
        agree, low = 0.0, None
        if c > 80:
            Lm = np.zeros(sub.shape)
            Lm[sub] = lum
            sg = max(1.5, np.sqrt(c) * .12)
            num = ndimage.gaussian_filter(Lm, sg)
            den = ndimage.gaussian_filter(sub.astype(float), sg)
            low = (num / np.maximum(den, 1e-3))[sub]
            if low.std() > 2 and sv.std() > .02:
                agree = float(np.clip(np.corrcoef(low, sv)[0, 1], 0, 1))
        # --- flatten it where it disagrees (pillow shading, light from the front): big form first, small forms second.
        # rule: a concept whose drawn shading already follows the key keeps it (no double shading)
        fk = flat_k * float(np.clip((.65 - agree) / .65, 0, 1)) if kind == "round" else 0.0
        if fk > 0 and low is not None:
            tgt = np.percentile(lum, 70)
            f = np.clip((tgt / np.maximum(low, 8)) ** fk, .7, 1.5)
            X = X * f[:, None]
        # --- bands
        light = np.clip(sv * .5 + .5, 0, 1)   # 0..1 key light
        plv = pl[sub]
        hi, mid_lo, term = (knob("fl_hi", .55), knob("fl_mid", .14), knob("fl_term", .0)) if kind in ("round", "slab") \
            else (.5, .05, -.05)
        band = np.where(sv >= hi, 3, np.where(sv >= mid_lo, 2, np.where(sv >= term, 1, 0)))
        if kind in ("box", "bldg", "keep"):
            # rule: a building / box keeps its drawn planes (walls, roof, side face are the concept's): no bands
            band = np.full(len(sv), 2)
            if on("fl_plane") and t in ("sunset", "day") and c > 200 and not indoor:
                # rule (planes take the key colour): the planes the concept drew lighter are the ones facing the
                # light - at sunset they warm, the darker planes cool toward the sky; value unchanged, hue only
                med = np.median(lum)
                k_ = .07 if t == "sunset" else .03
                up = lum > med * 1.08
                dn = lum < med * .88
                warm_v = np.array([1 + k_, 1, 1 - 1.4 * k_])
                cool_v = np.array([1 - k_, 1 - .5 * k_, 1 + k_])
                X = X.copy()
                X[up] = X[up] * warm_v
                X[dn] = X[dn] * cool_v
        soft = 1 - .6 * agree    # agreeing shading: the bands only nudge it
        if night and not indoor:
            soft *= knob("fl_nightsoft", .45)   # rule: under the moon a subject keeps its value mass (owl went dark on navy)
        G = np.ones((len(sv), 3))
        G[band == 2] = 1 - knob("fl_midk", .07) * soft * (kind in ("round", "slab"))
        G[band == 1] = 1 + (sh_g * .92 - 1) * soft
        G[band == 0] = 1 + (sh_g - 1) * soft
        if smooth and kind in ("round", "slab"):
            # continuous: shadow weight ramps in across the terminator, mid darkening fades out toward the light
            wsh = np.clip((mid_lo - sv) / (mid_lo - term + .2), 0, 1)[:, None]
            G = (1 - knob("fl_midk", .07) * soft * np.clip((hi - sv) / (hi - mid_lo), 0, 1))[:, None] * np.ones((1, 3))
            G = G * (1 - wsh) + (1 + (sh_g - 1) * soft) * wsh
        # reflected light: the shadow side facing down / away picks up the ground colour
        if on("fl_bounce"):
            gcol = _ground_colour(A, I, x0, x1, y1, H)
            if gcol is not None:
                down = (band <= 1) & (ny[sub] > .3)
                gn = gcol / max(gcol.max(), 1)
                G[down] = G[down] * .78 + (.22 + .1 * gn) * gn * .9 + .05
        Y = X * G
        # lit band: lightened toward the key colour (a multiply does nothing on a saturated red already at 255)
        # value goes up, chroma is kept (lifting toward white turned a sunlit yellow coat grey-cream), then a key tint
        l3 = band == 3
        wl = np.ones(int(l3.sum()))
        if smooth and kind in ("round", "slab"):
            l3 = sv > hi - .25
            wl = np.clip((sv[l3] - (hi - .25)) / .3, 0, 1)
        if l3.any():
            Yl = Y[l3]
            top = Yl * (255 / np.maximum(Yl.max(1, keepdims=True), 1))
            Yl = Yl + (top - Yl) * (knob("fl_lift", .22) * soft * wl)[:, None]
            Y[l3] = Yl * (1 + (lit_g / lit_g.mean() - 1) * soft * wl[:, None])
        # terminator: richer colour (more saturated) on the edge of the shadow
        if (band == 1).any() and not smooth:
            Tl = Y[band == 1] @ LUM
            Y[band == 1] = Tl[:, None] + (Y[band == 1] - Tl[:, None]) * 1.25
        # point lights: a warm pool on the side facing the lamp
        if pts and plv.max() > 0:
            pv = np.where(plv > .55, .55, np.where(plv > .22, .3, 0.0))
            warm = np.array([255, 178, 96.])
            Y = Y + (np.maximum(Y, warm * .55) * np.array([1.25, 1.0, .7]) - Y) * pv[:, None]
            band = np.where(pv >= .55, 3, band)
            sk = getattr(cv, "moonlit_skip", None)
            if sk is not None:   # rule: lamp-lit pixels are not cooled to moonlight afterwards (atmos.moonlit_late)
                yy, xx = np.nonzero(sub)
                lit = pv >= .3
                sk.extend(zip((xx[lit] + x0).tolist(), (yy[lit] + y0).tolist()))
        # contact: ambient occlusion near the ground line
        if on("fl_ao") and it is not None and getattr(it, "pose", None) != "flying" and getattr(it, "rel", None) != "on":
            gy = float(getattr(it, "ground_y", getattr(it, "y", y1)))
            if abs(gy - y1) < max(4, (y1 - y0) * .2):
                hh = max(1.5, min(4.0 if kind in ("round", "slab") else 2.5, (y1 - y0) * .07))
                yy = np.nonzero(sub)[0] + y0
                ao = np.clip((yy - (gy - hh)) / hh, 0, 1)
                AO[y0:y1, x0:x1][sub] = 1 - .28 * knob("fl_ao", 1.0) * ao   # applied after the cel bands (contact())
        # small features (eyes, buttons, markings) that stand out from the body keep their drawn colour
        if low is not None:
            feat = np.abs(lum - low) > knob("fl_feat", 45)
            Y[feat] = X[feat]
        kp = getattr(it, "form_keep_parts", None) if it is not None else None
        if kp and getattr(cv, "part", None) is not None:   # wave 14 figures2: drawn parts that keep their own light (faces)
            kpm = np.isin(np.asarray(cv.part)[y0:y1, x0:x1][sub], kp)
            Y[kpm] = X[kpm]
        # specular: metal / glass / glazed things get one small sharp highlight where the surface mirrors the key
        if on("fl_gloss") and kind in ("round", "slab") and _glossy(it):
            hv = key_d + np.array([0, 0, 1.0])
            hv = hv / np.linalg.norm(hv)
            spec = (nx[sub] * hv[0] + ny[sub] * hv[1] + nz[sub] * hv[2])
            Xs = Y if it.concept != "person" else X
            mx_, mn_ = Xs.max(1), Xs.min(1)
            cand = spec > .8
            if it.concept == "person":   # armour: only on the grey metal, not the face or the tabard
                cand &= ((mx_ - mn_) < 75) & (Xs @ LUM > 80)
            if cand.sum() >= 1:
                # one clean mark at the brightest point: a short vertical streak on a big thing, a 2x2 dot on a small
                # one (the top-k pixel set came out as a tick / hook shape - read as a logo, critic5 16:52)
                yy_, xx_ = np.nonzero(sub)
                j = int(np.argmax(np.where(cand, spec, -9)))
                py_, px_ = yy_[j], xx_[j]
                shape = ((0, 0), (1, 0), (2, 0), (3, 0)) if c > 900 else ((0, 0), (1, 0), (0, 1), (1, 1))
                for dy_, dx_ in shape:
                    qy, qx = py_ + dy_, px_ + dx_
                    if 0 <= qy < sub.shape[0] and 0 <= qx < sub.shape[1] and sub[qy, qx]:
                        SP[qy + y0, qx + x0] = True
        reg[sub] = np.clip(Y, 0, 255)
        LT[y0:y1, x0:x1][sub] = np.maximum(light, plv)
        BD[y0:y1, x0:x1][sub] = band
        n_obj += 1
    if smooth:
        out = contact(out, I, cv, trace, smooth=True)
    trace.append("formlight: one key light on %d objects (%s%s)" % (n_obj, t, ", %d point lights" % len(pts) if pts else ""))
    return out


def contact(A, I, cv, trace, smooth=False):
    """the contact passes, run AFTER the cel bands in the pixel finish (so a few darker pixels at the base cannot
    re-seed an object's k-means bands into blotches): ambient occlusion at the base, overlap occlusion, rider contact,
    footprint shadows on the ground"""
    if not on():
        return A
    AO = getattr(cv, "form_ao", None)
    if AO is not None:
        A = A * AO[..., None]
    BD = getattr(cv, "form_band", None)
    if on("fl_occ") and BD is not None:
        A = _occlusion(A, I, BD >= 0, cv.form_key, getattr(cv, "id_inst", None) or {})
    if not smooth:
        A = footprints(A, I, cv, trace)
    SP = getattr(cv, "form_spec", None)
    if SP is not None and SP.any():
        # the highlight goes on after the cel bands, so the k-means can't average it away
        L = getattr(cv, "light", None)
        kc = np.array(L.key if L is not None else (1, 1, 1)) * 255
        kc = np.clip(kc * .5 + 255 * .5, 0, 255)
        A = A.copy()
        A[SP] = A[SP] * .2 + kc * .8
        trace.append("formlight: %d px of specular highlight on metal / glass" % int(SP.sum()))
    A = sun_rim(A, I, cv, trace)
    return A


def _glossy(it):
    if it is None:
        return False
    mat = str(getattr(it, "material", None) or "")
    if mat in ("bronze", "gold", "golden", "silver", "steel", "iron", "copper", "metal", "metallic", "chrome", "glass",
               "brass", "tin", "aluminium", "aluminum", "porcelain", "ceramic", "crystal", "ice"):
        return True
    if it.concept in GLOSS:
        return True
    if it.concept == "person":
        for o in ((getattr(it, "attrs", None) or {}).get("outfit") or ()):
            if isinstance(o, dict) and o.get("kind") in ("armor", "armour", "spacesuit"):
                return True
    return False


def sun_rim(A, I, cv, trace):
    """rule (sunset rim): at sunset / sunrise the low sun puts a warm rim of light on the sun side of every rounded
    thing standing against the sky glow - 1-2 px along its sun-side and top edges - so a bear or a couple reads as lit by
    THAT sky, not as a noon cut-out pasted on an orange backdrop"""
    if not on("fl_rim") or getattr(cv, "time", "day") != "sunset":
        return A
    place = getattr(cv, "place", None)
    if place in ("studio", "table", "room", "kitchen", "bathroom", "bedroom", "office", "underwater", "space"):
        return A
    BD = getattr(cv, "form_band", None)
    if BD is None:
        return A
    H, W = I.shape
    sun = getattr(cv, "sun", (W, 0))
    sd = 1 if sun[0] > W / 2 else -1
    lit = BD >= 0
    rim = np.zeros((H, W), bool)

    def nb(dy, dx):
        o = np.full((H, W), 1 << 30, np.int64)
        ys0, ys1 = max(0, -dy), min(H, H - dy)
        xs0, xs1 = max(0, -dx), min(W, W - dx)
        o[ys0:ys1, xs0:xs1] = I[ys0 + dy:ys1 + dy, xs0 + dx:xs1 + dx]
        return o
    # (wave 16 form, knob fl_rimthin) the 2-3 px deep rim only where the form is wide enough to hold it: on a 5-6 px
    # limb a 3 px rim lit more than half of it, and dark trousers read as bare tan legs (critic8 16:06 h11)
    deep = (nb(0, -6 * sd) == I) if on("fl_rimthin") else np.ones((H, W), bool)
    for dy, dx, w in ((0, sd, 1), (-1, sd, 1), (0, 2 * sd, 2), (0, 3 * sd, 3), (-1, 0, 1), (-2, sd, 2)):
        rim |= lit & (nb(dy, dx) < I) & (deep if w > 1 else True)
    warm = np.array(getattr(getattr(cv, "light", None), "rim_col", (255, 196, 128.)), float)   # wave 14 (skies): dawn rim
    A = A.copy()
    kr = knob("fl_rim", .6)
    if on("fl_rimalb"):
        # (wave 16 form) the rim reflects by the surface's albedo: dark cloth takes a dark warm rim, not a tan stripe
        alb = np.clip((A[rim] @ LUM) / 150.0, .3, 1.0)[:, None]
        A[rim] = A[rim] * (1 - kr) + warm * kr * alb
    else:
        A[rim] = A[rim] * (1 - kr) + warm * kr
    trace.append("formlight: warm sunset rim on %d px" % int(rim.sum()))
    return A


def _ground_colour(A, I, x0, x1, y1, H):
    ya, yb = min(H - 1, y1 + 1), min(H, y1 + 4)
    if ya >= yb:
        return None
    blk = A[ya:yb, x0:x1]
    m = I[ya:yb, x0:x1] == 0
    if m.sum() < 3:
        return None
    return blk[m].mean(0)


def _occlusion(A, I, lit, key_d, insts=None):
    """rule (contact): where a nearer object overlaps a farther one, the far one is shaded in a 1-2 px band along the
    overlap edge, offset away from the light (the near thing blocks the sky and key light there). A thing resting ON
    another (a cup on a table, a rider) instead darkens the 1-2 rows of its host right under it (contact shadow)"""
    H, W = I.shape
    sx = -1 if key_d[0] >= 0 else 1
    out = A.copy()
    insts = insts or {}
    riders = np.zeros(int(I.max()) + 1, bool)
    for k, it in insts.items():
        if getattr(it, "rel", None) == "on" and getattr(it, "bound", None) is not None and k < len(riders):
            riders[k] = True

    def nb(arr, dy, dx, fill):
        o = np.full((H, W), fill, arr.dtype)
        ys0, ys1 = max(0, -dy), min(H, H - dy)
        xs0, xs1 = max(0, -dx), min(W, W - dx)
        o[ys0:ys1, xs0:xs1] = arr[ys0 + dy:ys1 + dy, xs0 + dx:xs1 + dx]
        return o
    hit = np.zeros((H, W), bool)
    for dy, dx in ((0, -sx), (-1, -sx), (-1, 0), (0, -2 * sx)):
        nbI = nb(I, dy, dx, -1)
        hit |= lit & nb(lit, dy, dx, False) & (nbI > I) & ~riders[np.clip(nbI, 0, None)]
    # contact under a rider: the host pixel one or two rows below the rider's bottom edge
    for dy in (-1, -2):
        nbI = nb(I, dy, 0, -1)
        hit |= (I > 0) & (nbI > I) & riders[np.clip(nbI, 0, None)] & (I != 0)
    out[hit] = A[hit] * np.array([.78, .78, .86])
    return out


# ------------------------------------------------------------------------------------------------ grounding
def footprints(A, I, cv, trace):
    """rule (contact shadow): every grounded thing gets its shadow from its own drawn silhouette, squashed onto the
    ground by the key light (high sun: a short pool right under the body, between the legs; low sun: longer, offset
    away from it), darkest where it touches - instead of one generic ellipse that made houses float on a blob"""
    if not on("fl_foot"):
        return A
    from .atmos import _groups
    H, W = I.shape
    t = getattr(cv, "time", "day")
    y0 = float(getattr(cv, "y0", 0) or 0)
    place = getattr(cv, "place", None)
    indoor = place in ("studio", "table", "room", "kitchen", "bathroom", "bedroom", "office")
    sun = getattr(cv, "sun", (W, 0))
    sd = -1 if sun[0] > W / 2 else 1   # shadows fall away from the sun
    back = .0 if t == "sunset" and not indoor else knob("fl_back", .07)
    if indoor:
        a_len, b, k = .08 * sd, .05, .55
    elif t == "sunset":
        a_len, b, k = .35 * sd, .09, .6
    elif t == "night":
        a_len, b, k = .12 * sd, .07, .45
    else:
        a_len, b, k = .22 * sd, .1, .6
    L = getattr(cv, "light", None)
    sky = np.array(L.sky if L is not None else (150, 190, 240), float)
    tint = np.clip(.22 + .3 * sky / max(sky.max(), 1), 0, 1)   # rule: a shadow is lit by the sky: darker AND bluer
    insts = getattr(cv, "id_inst", None) or {}
    flat_ids = [kk for kk, it in insts.items() if kind_of(it, np.ones((2, 2), bool)) == "flat"]
    recv = (I == 0) | np.isin(I, flat_ids)   # the ground, and flat things lying on it (a rug, a deck), receive it
    recv[:int(y0) + 1] = False
    S = np.zeros((H, W))
    n = 0
    pts = _point_lights(cv, I) if not indoor else []
    lights_ids = np.array([k for k, c in (getattr(cv, "id_concept", None) or {}).items() if c in LIGHTS], np.int64)
    for rk, (gy, ks) in _groups(cv, I).items():
        it = insts.get(rk)
        if it is None or not (it.info or {}).get("shadow", True) or getattr(it, "shadow_skip", False):
            continue
        if place == "water" and (it.info or {}).get("setting") == "water":
            continue
        if getattr(it, "rel", None) == "on" and getattr(it, "bound", None) is not None and it.bound.concept in ("tree", "pine"):
            continue
        if kind_of(it, np.ones((2, 2), bool)) in ("flat", "emissive"):
            continue
        m = np.isin(I, ks)
        ys, xs = np.nonzero(m)
        if len(ys) < 12:
            continue
        gyi = int(round(min(gy, ys.max() + 1)))
        if gyi <= y0 + 1 or gyi >= H + 2:
            continue
        hgt = gyi - ys
        al, bb = a_len, b
        cxg = xs.mean()
        for (px_, py_, rad, _c) in pts:
            # rule (point-light shadow): next to a campfire / lantern the shadow points AWAY from that light
            if abs(cxg - px_) < rad * .8 and abs(cxg - px_) > 2 and not np.isin(lights_ids, ks).any():
                al, bb = .55 * np.sign(cxg - px_), .06
                break
        # each drawn pixel lands at (x + a*h, ground + b*h): the silhouette squashed flat
        yd = np.clip(np.round(gyi - 1 + bb * hgt).astype(int), 0, H - 1)
        xd = np.clip(np.round(xs + al * hgt).astype(int), 0, W - 1)
        Sk = np.zeros((H, W))
        np.maximum.at(Sk, (yd, xd), 1.0)
        if back > 0:
            # a high light also puts shadow under the body, behind the contact line: it shows between the legs
            # of a table or a horse, where the floor is visible under the thing
            yb = np.clip(np.round(gyi - 1 - back * hgt).astype(int), 0, H - 1)
            np.maximum.at(Sk, (yb, xd), 1.0)
            for frac in (.33, .66):
                np.maximum.at(Sk, (np.clip(np.round(gyi - 1 - back * hgt * frac).astype(int), 0, H - 1), xd), 1.0)
        # close the little holes of the forward mapping; core darker near the contact line
        from scipy import ndimage
        Sk = ndimage.binary_closing(Sk > 0, np.ones((2, 3), bool)).astype(float)
        rows = np.arange(H)[:, None]
        near = np.clip(1.25 - (rows - gyi) / max(2.0, b * (gyi - ys.min()) * .6), .6, 1.25)
        S = np.maximum(S, Sk * near)
        n += 1
    S = np.where(recv, S, 0)
    if n:
        f = 1 - np.minimum(.8, k * S[..., None] * (1 - tint))
        A = A * f
        trace.append("formlight: %d footprint contact shadows (%s)" % (n, t))
    return A


def window_patches(A, I, cv, hits):
    """rule (window light): a lit window throws its own light onto the ground in front of the wall - one warm patch per
    window, as wide as the window, reaching further the higher the window sits, fading with distance (the old single
    ellipse under the whole house read as a plate the house floated on)"""
    from scipy import ndimage
    from .atmos import _ground_y, _root
    H, W = I.shape
    M = np.zeros((H, W), bool)
    for x, y in hits:
        M[y, x] = True
    lab, n = ndimage.label(ndimage.binary_dilation(M, np.ones((3, 3), bool)))
    insts = getattr(cv, "id_inst", None) or {}
    warm = np.array([255, 190, 110.])
    done = 0
    for j, sl in enumerate(ndimage.find_objects(lab)):
        if sl is None:
            continue
        ys, xs = sl
        k = int(np.bincount(I[sl][lab[sl] == j + 1]).argmax())
        it = insts.get(k)
        if it is None:
            continue
        gy = int(round(_ground_y(_root(it))))
        hgt = gy - (ys.start + ys.stop) / 2
        if hgt <= 0 or gy >= H:
            continue
        if hgt > max(30, (gy - getattr(it, "y", gy) + getattr(it, "h", 0)) * .6):
            continue   # a high window (castle tower, upper floor) lights the air, not the ground at the wall's foot
        depth = max(2, min(6, int(hgt * .18)))
        for r in range(depth):
            y = gy + 1 + r
            if y >= H:
                break
            grow = r * .35
            a = .34 * (1 - r / depth) + .06
            for x in range(max(0, int(xs.start - grow)), min(W, int(xs.stop + grow))):
                if I[y, x] == 0:
                    A[y, x] = A[y, x] * (1 - a) + warm * a
        done += 1
    return done



# ------------------------------------------------------------------------------------------------ interface
def light(cv, oid):
    """the key light 0..1 on object `oid`'s pixels (NaN elsewhere), or None before the pass ran / with formlight=0"""
    L = getattr(cv, "form_light", None)
    if L is None:
        return None
    I = np.asarray(cv.ids)
    return np.where(I == oid, L, np.nan).astype(np.float32)


def band(cv, oid):
    """band per pixel of object `oid`: 0 core shadow, 1 terminator, 2 mid, 3 lit (-1 elsewhere), or None"""
    B = getattr(cv, "form_band", None)
    if B is None:
        return None
    I = np.asarray(cv.ids)
    return np.where(I == oid, B, -1).astype(np.int8)


def room_falloff(A, I, cv, trace):
    """rule (lamplit room): a room at night lit by a lamp / fire / candle is bright only near it - walls and floor fall
    off in three flat steps (warm near the light, dimmer, dark and cool in the far corners); far objects dim with them.
    The steps are wide (half the room), so they read as light falling off, not as a halo round the lamp"""
    from .atmos import FIRES
    idc = getattr(cv, "id_concept", None) or {}
    H, W = I.shape
    best = None
    for k, c in idc.items():
        if c not in FIRES:
            continue
        ys, xs = np.nonzero(I == k)
        if len(ys) < 4:
            continue
        big = c in ("fireplace", "campfire", "fire", "bonfire", "fire pit")
        r = (.62 if big else .5) * W
        if best is None or r > best[2]:
            best = (xs.mean(), ys.min() + (ys.max() - ys.min()) * .4, r)
    if best is None:
        return
    cx, cy, r = best
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    d = np.hypot((xx - cx) / r, (yy - cy) / (r * .85))
    warm = np.array([255, 176, 100.])
    k1, k2 = knob("fl_room1", .45), knob("fl_room2", .85)
    near, midr = d < k1, (d >= k1) & (d < k2)
    far = d >= k2
    em = np.isin(I, [k for k, c in idc.items() if c in FIRES])
    obj = (I > 0) & ~em
    bg = I == 0
    A[near & bg] = A[near & bg] * .9 + warm * .1
    A[midr & bg] = A[midr & bg] * .8 + warm * .03
    A[far & bg] = A[far & bg] * np.array([.58, .58, .7])
    A[midr & obj] = A[midr & obj] * .92
    A[far & obj] = A[far & obj] * np.array([.72, .72, .82])
    trace.append("formlight: lamplit room falls off from the light")

