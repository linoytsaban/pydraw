"""pydraw.anatomy.hooks (wave 17, depict lane): the adapters that carry an assembled anatomy person into the existing
renderers. Nothing here is called by the main drawing path until a lane's person is accepted by critic9 and the
one-line hooks in the hot files are claimed and switched on behind knobs (PYDRAW_EXP anat=0 turns all of it off).

  to_pydraw3d(part, height=1.0, colors=None) -> [pydraw3d.models.Part, ...]
      one pydraw3d Part per material, all sharing ONE cached evaluation of the sculpt, in pydraw3d's model frame
      (standing height 1, base y=0, faces -z). pydraw3d's tracer, light and media then see an ordinary model.
  sprite(part, size, yaw=0, pitch=0, oversample=8, style="pixel"|"cel"|"line"|"shade", skin=None)
      -> (rgb uint8 HxWx3, alpha bool HxW, landmarks {name: (x, y, visible)}) at the target size, for compositing
      into a pixel / 2D canvas (the pixel path renders at 4-8x and reduces, then redraws the features).
  gbuffer_arrays(part, size, yaw=0, pitch=0, skin=None) -> dict with the pydraw.gbuf field names (rgb, albedo,
      value, part, mat, depth, normal, lightmap, shadow) for the G-buffer media renderers.
"""
import numpy as np
from . import core as C
from . import render as R


def _frame(part, height):
    """Placed transform: anatomy (+z forward, metres or H units) -> pydraw3d model frame (faces -z, base y=0,
    height 1)"""
    lo, hi = part.bounds()
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    s = height / max(hi[1] - lo[1], 1e-9)
    Rm = C.rot(yaw=180)
    t = np.array([0.0, -lo[1] * s, 0.0])
    cx, cz = (lo[0] + hi[0]) / 2, (lo[2] + hi[2]) / 2
    t = t - (np.array([cx, 0, cz]) * s) @ Rm
    return C.Placed(part, R=Rm, t=t, scale=s)


class _Cache:
    """one evaluation of the sculpt per point array, shared by the per-material parts"""

    def __init__(self, part):
        self.part, self.key, self.val = part, None, None

    def get(self, p):
        # keyed on the CONTENT (pydraw3d poses each part's points into a new array, so the pointer differs between
        # the material parts of one evaluation)
        r = p.ravel()
        key = (p.shape, float(r[0]) if r.size else 0.0, float(r[-1]) if r.size else 0.0,
               float(r[r.size // 2]) if r.size else 0.0, float(r.sum()) if r.size else 0.0)
        if key != self.key:
            self.val = self.part.eval(np.asarray(p, float), True)
            self.key = key
        return self.val


def to_pydraw3d(part, height=1.0, colors=None, spec=None):
    from pydraw3d.models import Part as P3
    placed = _frame(part, height)
    cache = _Cache(placed)
    lo, hi = placed.bounds()
    mats = _materials(placed, lo, hi)
    colors = colors or {}
    out = []
    big = 1.0

    def fn_for(m):
        def fn(p):
            d, mm = cache.get(p)
            # rule: the material's own surface is the sculpt where it owns the point; elsewhere a value that never
            # wins the nearest-part test at the surface but keeps min() over all materials == the sculpt
            return np.where(mm == m, d, d + big * .02).astype(np.float32)
        return fn
    for m in mats:
        c = colors.get(m, tuple(int(v * 255) for v in R.MAT_RGB.get(m, (.8, .8, .8))))
        sp = (spec or {}).get(m, .35 if m in (C.LIP, C.SCLERA, C.IRIS, C.CORNEA) else .15)
        out.append(P3(fn_for(m), c, spec=sp, rough=.5, sss=1 if m in (C.SKIN, C.LID, C.LIP) else 0))
    return out


def _materials(part, lo, hi, n=24):
    g = np.linspace(0, 1, n)
    X, Y, Z = np.meshgrid(g, g, g, indexing="ij")
    p = lo + np.stack([X.ravel(), Y.ravel(), Z.ravel()], -1) * (hi - lo)
    d, m = part.eval(p, True)
    step = float((hi - lo).max()) / n
    ms = set(int(v) for v in np.unique(m[np.abs(d) < step * 1.5]))
    # small materials (iris, pupil, nails) can fall between samples: ask the part's own draw list too
    ms |= {C.SKIN}
    return sorted(x for x in ms if x > 0) or [C.SKIN]


def sprite(part, size, yaw=0.0, pitch=0.0, oversample=8, style="pixel", skin=None, light=None, min_px=48):
    """None below min_px (D12: under ~48 px of figure the sculpt cannot keep head / neck / legs apart; the caller
    keeps the wave-16 glyph table there, byte-identical)"""
    if size < min_px:
        return None
    over = max(4, min(8, int(oversample)))
    S = size * over
    while S > 1024:                      # rule (resource limit): never trace above 1024 px
        over -= 1
        S = size * over
    G = C.trace(part, C.View(yaw=yaw, pitch=pitch, size=S, margin=.02), size=S, light=light)
    if style == "pixel":
        rgb = R.pixel(G, size, skin=skin)
        alpha = G["hit"].reshape(size, over, size, over).mean((1, 3)) >= .4
    else:
        img = {"cel": R.cel, "shade": R.shade}.get(style, None)
        img = img(G, skin=skin) if img is not None else R.lineart(G)
        rgb = (np.clip(img.reshape(size, over, size, over, 3).mean((1, 3)), 0, 1) * 255 + .5).astype(np.uint8)
        alpha = G["hit"].reshape(size, over, size, over).mean((1, 3)) >= .5
    lm = {k: (x / over, y / over, v) for k, (x, y, v) in G["lm2d"].items()}
    return rgb, alpha, lm


def gbuffer_arrays(part, size, yaw=0.0, pitch=0.0, skin=None, light=None):
    G = C.trace(part, C.View(yaw=yaw, pitch=pitch, size=size), size=size, light=light)
    rgb = R.shade(G, skin) * 255
    alb = R.albedo(G, skin) * 255
    Nv = G["Nv"].copy()
    Nv[..., 1] *= -1                     # pydraw.gbuf normals: y down
    d = np.where(G["hit"], G["depth"], np.nan)
    if np.isfinite(d).any():
        lo, hi = np.nanmin(d), np.nanmax(d)
        dn = np.where(G["hit"], .5 - .1 * (d - lo) / max(hi - lo, 1e-6), 1.0)
    else:
        dn = np.ones_like(G["depth"])
    L = np.asarray(G["light"], float)
    lightmap = np.clip((G["Nv"] * L).sum(-1) * .5 + .5, 0, 1) * G["hit"]
    return dict(rgb=rgb.astype(np.float32), albedo=alb.astype(np.float32),
                value=(rgb @ np.array((.3, .59, .11))).astype(np.float32) / 255,
                mat=G["mat"], part=G["mat"].astype(np.int16), hit=G["hit"], depth=dn.astype(np.float32),
                normal=Nv.astype(np.float32), lightmap=lightmap.astype(np.float32),
                shadow=(1 - G["shadow"]).astype(np.float32) * G["hit"], lm2d=G["lm2d"])


# material -> the pixel renderer's people part ids (pydraw.concepts.people.PARTS), so formlight / gbuf / outlines see
# the same parts the old drawer wrote
_PX_PART = {C.SKIN: 14, C.LID: 100, C.LIP: 100, C.SCLERA: 100, C.IRIS: 100, C.PUPIL: 100, C.CORNEA: 100, C.LASH: 100,
            C.BROW: 100, C.TEETH: 100, C.MOUTH: 100, C.NAIL: 14, C.HAIR: 1, C.CLOTH: 2, C.CLOTH2: 3, C.SHOE: 4}


def paste(cv, rgb, alpha, x0, y0, obj_id=None, mats=None, ids=None):
    """write a sprite (from sprite()) into a pydraw Canvas at its top-left (x0, y0): colour, object id and the
    people part per pixel (mats = the reduced material map, optional). Not called by the main path until wired."""
    H, W = alpha.shape
    oid = obj_id if obj_id is not None else getattr(cv, "cur_id", None)
    for j in range(H):
        y = y0 + j
        if y < 0 or y >= cv.h or (getattr(cv, "clip_y", None) is not None and y >= cv.clip_y):
            continue
        row = cv.px[y]
        for i in range(W):
            x = x0 + i
            if x < 0 or x >= cv.w or not alpha[j, i]:
                continue
            row[x] = [int(v) for v in rgb[j, i]]
            if ids is not None:
                cv.ids[y][x] = ids[j, i]
            elif oid is not None:
                cv.ids[y][x] = oid
            if cv.part is not None and mats is not None:
                cv.part[y][x] = _PX_PART.get(int(mats[j, i]), 14)


# ------------------------------------------------------------------------------------------------ wiring trial (pixel)
_PERSON = {}


def _person(sex):
    if sex not in _PERSON:
        from . import person as _p
        _PERSON[sex] = _p.build(sex=sex, cloth="tshirt+trousers", hair="short", lanes="all")
    return _PERSON[sex]


def px_eligible(cv, D, verb, text=""):
    """critic9 10:57 trial scope: ONE big plain standing adult man (the accepted part), full figure in frame, >= 48 px tall,
    nothing the anatomy person cannot draw yet (hats, props, coats, dresses, capes, roles, children, women)"""
    name, act, opts = verb
    if name != "stand" or act is not None:
        return False
    h = float(D.get("h") or 0)
    if h < 48 or h > getattr(cv, "h", 1e9) * 1.25:
        return False                          # D12: small figures keep the glyph table; close busts are not this trial
    text = (text or "").lower()
    if any(w in text for w in ("hat", "cap", "beard", "helmet", "hood", "bald", "glasses", "mustache", "moustache")):
        return False                          # asked-for head wear / facial hair the anatomy man does not draw yet
    if D.get("fem") or (D.get("age") or "adult") != "adult" or D.get("toddler") or D.get("chibi"):
        return False
    for k in ("hat", "hand_item", "holding", "dress", "coat", "cape", "vest", "skirt", "tabard", "steel", "seated_on",
              "shoulder_ride", "in_chair", "role_name"):
        if D.get(k):
            return False
    R_ = D.get("R") or {}
    if (R_.get("face") or "").split("_")[0] not in ("", "beard"):
        return False                          # clown / eyepatch / goggles faces (a random beard is dropped: not asked for)
    if any(R_.get(k) for k in ("apron", "overalls", "shorts", "boots", "mittens", "neck", "belt", "role")):
        return False
    return True


def _scene_grade(rgb, L):
    """critic9 11:39 (night tile): the sprite is lit by depict's studio light; the scene's own Light (time of day,
    night, dusk tint) is applied on top as a per-channel ratio to a neutral day light, measured on a grey card
    turned toward the viewer - so a white T-shirt is a dim blue-grey on a night street like everything else"""
    if L is None or not hasattr(L, "shade"):
        return rgb
    try:
        from pydraw.shading import Light
        day = Light((-.5, -.6, .6))
        ns = [(x, y, np.sqrt(max(0.0, 1 - x * x - y * y))) for x in (-.6, 0, .6) for y in (-.6, 0, .6)]
        a = np.mean([L.shade((180, 180, 180), *n) for n in ns], 0)
        b = np.mean([day.shade((180, 180, 180), *n) for n in ns], 0)
        k = np.clip(a / np.maximum(b, 1.0), .2, 1.15)
    except Exception:
        return rgb
    if np.allclose(k, 1, atol=.03):
        return rgb
    return np.clip(rgb.astype(float) * k, 0, 255).astype(np.uint8)


def px_person(cv, ctx, inst, D, verb):
    """draw the accepted anatomy man into the pixel canvas: rendered at 2-4x (trace <= 768 px), reduced, features
    redrawn, then pasted with the object id and people part ids. Returns True when drawn."""
    text = ((getattr(ctx, "scene", None) or {}).get("text") or "") if isinstance(getattr(ctx, "scene", None), dict) else ""
    if not px_eligible(cv, D, verb, text):
        return False
    rgb01 = lambda c: tuple(float(v) / 255 for v in c)
    colors = {C.CLOTH: rgb01(D["shirt"]), C.CLOTH2: rgb01(D["pants"]), C.SHOE: rgb01(D["shoes"]),
              C.HAIR: rgb01(D["hair"])}
    h, x, y, f = float(D["h"]), float(D["x"]), float(D["y"]), D.get("f") or 1
    part = _person("m")
    lo, hi = part.bounds()
    fh = (hi[1] - lo[1]) / max(hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2])
    # the sprite square holds the figure's bounds at 96% (View margin .02 each side) - its side so the figure is h tall
    S = int(np.ceil(h / (.96 * fh)))
    over = max(2, min(8, 512 // max(S, 1)))      # trace <= ~512 px (speed); 2x at the largest figures
    T = S * over
    yaw = 20.0 * (1 if f > 0 else -1)
    G = C.trace(part, C.View(yaw=yaw, size=T, margin=.02), size=T)
    G["colors"] = colors
    rgb = R.pixel(G, S, skin=rgb01(D["skin"]))
    rgb = _scene_grade(rgb, D.get("L"))
    hitc = G["hit"].reshape(S, over, S, over).mean((1, 3))
    alpha = hitc >= .4
    mats = G["mat"].reshape(S, over, S, over)[:, over // 2, :, over // 2]
    # place: the lowest figure row on the ground line y, centred on x
    rows = np.nonzero(alpha.any(1))[0]
    cols = np.nonzero(alpha.any(0))[0]
    if not len(rows):
        return False
    x0 = int(round(x - (cols[0] + cols[-1] + 1) / 2))
    y0 = int(round(y - (rows[-1] + 1)))
    # ids: skin pixels take draw_person's skin id (the prompt-colour pass recolours the clothes, never the skin)
    ids = None
    sid, bid = D.get("skin_id"), D.get("base_id", getattr(cv, "cur_id", None))
    if bid is not None and (sid is None or sid == bid):
        sid = bid - .5          # as draw_person does for big figures: skin is its own id, never recoloured by the prompt
    if sid is not None and bid is not None:
        ids = np.where(np.isin(mats, (C.SKIN, C.LID, C.LIP, C.NAIL, C.SCLERA, C.IRIS, C.PUPIL, C.BROW, C.MOUTH,
                                      C.TEETH, C.LASH, C.CORNEA, C.HAIR)), sid, bid)
    paste(cv, rgb, alpha, x0, y0, mats=mats, ids=ids)
    return True


# ------------------------------------------------------------------------------------------------ wiring trial (3D)
def p3_person(name, ra, la, skin, hair, top, bottom, shoes, female, child, old, bald, beard, expr, look, chibi, prop,
              holding, inter, sleep, yaw, facing):
    """pydraw3d: the accepted anatomy man as a pydraw3d Model (one Part per material over one cached sculpt), for a
    plain standing adult man with nothing in his hands; None = not this trial's case (the old model carries on)"""
    if name != "stand" or female or child or old or bald or beard or look or chibi or prop or holding or inter or sleep:
        return None
    if expr not in (None, "", "neutral") or (ra not in (None, "down", "rest") or la not in (None, "down", "rest")):
        return None
    from pydraw3d.pose import Model, Rigid, about, rot_axis, posed
    rgb = lambda c: tuple(int(v) for v in c)
    part = _person("m")
    parts = to_pydraw3d(part, 1.0, colors={C.SKIN: rgb(skin), C.LID: rgb(skin), C.HAIR: rgb(hair), C.CLOTH: rgb(top),
                                           C.CLOTH2: rgb(bottom), C.SHOE: rgb(shoes)})
    placed = _frame(part, 1.0)
    lm = placed.landmarks()
    g = lambda *ns: next((np.asarray(lm[n], float) for n in ns if n in lm), None)
    wr, wl, crown = g("wrist_R", "wrist_r"), g("wrist_L", "wrist_l"), g("crown")
    hip = g("pubis")
    anchors = {}
    if wr is not None and wl is not None:
        anchors = {"hand": wr, "hands": (wr + wl) / 2, "hand_top": wr, "held": wr}
    if crown is not None:
        anchors["head"] = crown
    if hip is not None:
        anchors["seat"] = hip
    T = Rigid()
    yaw_ = yaw or 20
    if facing in ("left", "right"):
        T = about((0, 0, 0), rot_axis("y", yaw_ if facing == "left" else -yaw_))
    for pt in parts:
        pt.fn = posed(pt.fn, T)
    m = Model.of(parts, aspect=.42, height=1.0, anchors={a: T.pt(v) for a, v in anchors.items()})
    m.front = "-z"
    return m
