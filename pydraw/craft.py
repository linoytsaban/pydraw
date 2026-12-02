"""Craft (wave 14): the drawing method itself, as passes over the drawn canvas that every concept goes through.

An illustrator does not give every square inch of a picture the same attention. This module encodes three habits:

  focus     where the eye should land: the subject's centre of interest (a creature's head, a thing's centre; a lane may
            set it.focal = (x, y) on the instance) and the subject group's pixels (the subject with what it holds / wears /
            rides / stands next to).
  budget    a detail budget map, HxW 0..1: 1 on and around the subject, falling off with distance from the focus (and a
            little with depth toward the horizon) to a floor. Other lanes read it to gate fine marks: craft.budget(cv).
  simplify  (knob vplan_simp) away from the focus the background and secondary objects lose SMALL-scale contrast: each
            pixel moves toward an edge-preserving local median (speckles, 1px stripes, busy floor / rug patterns fade,
            big shapes and their edges stay). Near the focus nothing changes.
  value     (knob vplan_val) value plan: the subject owns its value against the mass right behind it. When the subject's
            median value is too close to its surroundings, the whole surrounding ground mass (not a halo - a halo bands
            into rings in the palette snap) steps away in value; secondary objects in the surroundings follow at half.

Knobs (PYDRAW_EXP): vplan=0 turns the pass off; vplan_simp=0 / vplan_val=0 each part; vplan_k (strength, default 1).
Hooks for other lanes: focus(cv) -> (x, y, r) | None, budget(cv) -> HxW float (after the pass ran, else None),
value_plan(A, I, subj_ids, focal, sky=None, k=1.0) -> A for plain arrays (stage3d buffers).
"""
import os
import numpy as np

_EXP = dict(kv.split("=") for kv in os.environ.get("PYDRAW_EXP", "").split(",") if "=" in kv)
LUM = np.array([.3, .59, .11])


OFF_BY_DEFAULT = {"vplan", "edges", "vplan_simp", "dapple", "th_windows"}   # round 1: speck simplification read flatter, not calmer; the ground-mass value step helped
# a boat on water / a fox in a forest but snapped desert sand onto a tan skin tone and erased the meadow texture
# (sheets out/wave14_craft/pair_a1_*); kept as a hook (value_plan, shade_ramp) for smooth / 3D buffers.
# edges: most pictures are ONE subject group (secondary things are drawn as setting), so it changed ~nothing (e1).


def on(name="vplan"):
    if _EXP.get("craft", "1") == "0":
        return False
    if name.startswith("vplan_") and not on("vplan"):
        return False
    if name.startswith("fur_") and not on("fur"):
        return False
    return _EXP.get(name, "0" if name in OFF_BY_DEFAULT else "1") != "0"


def knob(name, default):
    try:
        return float(_EXP.get(name, default))
    except ValueError:
        return default


# ------------------------------------------------------------------ focus
def _subject_ids(cv):
    """(oids of the subject group, the main subject instance)"""
    from .director import _root
    inst = getattr(cv, "id_inst", None) or {}
    if not inst:
        return set(), None
    items = sorted(inst.items())
    main = None
    for oid, it in items:
        if getattr(it, "ent", None) == 0 and hasattr(it, "x"):
            if main is None or getattr(it, "h", 0) * getattr(it, "w", 0) > main.h * main.w:
                main = it
    if main is None:
        return set(), None
    root = _root(main)
    ids = set()
    for oid, it in items:
        if it is main or _root(it) is root or getattr(it, "ent", None) == 0:
            ids.add(oid)
    return ids, main


def _interest(it):
    f = getattr(it, "focal", None)
    if f:
        return float(f[0]), float(f[1])
    from .director import _interest as di
    return di(it)


def focus(cv):
    return getattr(cv, "craft_focus", None)


def budget(cv):
    return getattr(cv, "craft_budget", None)


def _budget_map(H, W, fx, fy, r0, S, y0):
    """1 at the focus / on the subject, linear falloff to a floor at ~half a frame away; the far ground near the horizon
    gets a little less"""
    from scipy import ndimage
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    d = np.hypot(xx - fx, (yy - fy) * 1.15)
    span = H * knob("vplan_span", .55)
    B = np.clip(1 - (d - r0) / span, 0, 1)
    floor = knob("vplan_floor", .3)
    B = floor + (1 - floor) * B
    if y0 is not None and 0 < y0 < H:
        t = np.clip((yy - y0) / max(1.0, H - y0), 0, 1)   # 0 at the horizon, 1 at the bottom
        B = B * np.where(yy > y0, .8 + .2 * np.minimum(1, t * 3), 1)
    if S.any():
        near = ndimage.distance_transform_edt(~S) <= 2
        B[near] = 1.0
    return B


# ------------------------------------------------------------------ simplify
def _fill_from(A, M):
    """A with every pixel outside M replaced by its nearest pixel in M (so filters over M don't bleed other things in)"""
    from scipy import ndimage
    if M.all():
        return A
    _, (iy, ix) = ndimage.distance_transform_edt(~M, return_indices=True)
    return A[iy, ix]


def _median(A, size):
    from scipy import ndimage
    return np.stack([ndimage.median_filter(A[..., c], size=size, mode="nearest") for c in range(3)], -1)


def _specks(A, M, maxn):
    """pixels of M that belong to a small same-colour patch (<= maxn px): specks, dots, 1px dashes - noise-like detail.
    Drawn patterns (a rug's checker, plank seams, brick courses) are bigger connected runs and are not touched."""
    from scipy import ndimage
    Ai = np.round(A).astype(np.int64)
    key = (Ai[..., 0] << 16) | (Ai[..., 1] << 8) | Ai[..., 2]
    out = np.zeros(M.shape, bool)
    vals, inv, cnt = np.unique(key[M], return_inverse=True, return_counts=True)
    keyM = np.full(M.shape, -1, np.int64)
    keyM[M] = key[M]
    for j, v in enumerate(vals):
        if cnt[j] > M.sum() * .5:
            continue   # the dominant colour of the mass is not a speck
        lab, n = ndimage.label(keyM == v)
        if not n:
            continue
        sz = np.bincount(lab.ravel())
        small = sz <= maxn
        small[0] = False
        out |= small[lab]
    return out


def _simplify(A, I, B, S, sky, k, trace):
    """move SPECK pixels toward an edge-preserving local median by (1 - budget): small noise-like detail fades away from
    the focus, drawn patterns and big shapes stay"""
    out = A.copy()
    w = np.clip((1 - B) * k, 0, .85)
    ground = (I == 0) & ~sky
    n = 0
    if ground.sum() > 50:
        F = _fill_from(A, ground)
        Med = _median(F, 5)
        sp = _specks(A, ground, int(knob("vplan_speck", 4)))
        out[sp] = A[sp] + (Med[sp] - A[sp]) * w[sp][:, None]
        n += 1
    for oid in np.unique(I):
        if oid == 0 or oid in S:
            continue
        M = I == oid
        if M.sum() < 40:
            continue
        ys, xs = np.nonzero(M)
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        sub = A[y0:y1, x0:x1]
        m = M[y0:y1, x0:x1]
        Med = _median(_fill_from(sub, m), 3)
        sp = _specks(sub, m, 3)
        ww = (w[y0:y1, x0:x1] * .7)[sp][:, None]
        o = out[y0:y1, x0:x1]
        o[sp] = sub[sp] + (Med[sp] - sub[sp]) * ww
        n += 1
    return out, n


# ------------------------------------------------------------------ colour moves along a pixel-art ramp
def _rgb2hsv(X):
    X = X / 255.0
    mx, mn = X.max(-1), X.min(-1)
    d = mx - mn
    h = np.zeros(mx.shape)
    nz = d > 1e-6
    r, g, b = X[..., 0], X[..., 1], X[..., 2]
    i = nz & (mx == r)
    h[i] = ((g - b)[i] / d[i]) % 6
    i = nz & (mx == g) & (mx != r)
    h[i] = (b - r)[i] / d[i] + 2
    i = nz & (mx == b) & (mx != r) & (mx != g)
    h[i] = (r - g)[i] / d[i] + 4
    s = np.where(mx > 1e-6, d / np.maximum(mx, 1e-6), 0)
    return h * 60, s, mx


def _hsv2rgb(h, s, v):
    h = (h % 360) / 60
    c = v * s
    x = c * (1 - np.abs(h % 2 - 1))
    z = np.zeros_like(h)
    k = np.floor(h).astype(int) % 6
    r = np.choose(k, [c, x, z, z, x, c])
    g = np.choose(k, [x, c, c, x, z, z])
    b = np.choose(k, [z, z, x, c, c, x])
    m = v - c
    return np.stack([r + m, g + m, b + m], -1) * 255


def shade_ramp(X, t):
    """move colours X (N,3) along a hue-shifted ramp: t < 0 darker (value down, a little more saturated, hue toward
    blue-violet), t > 0 lighter (value up, less saturated, hue toward yellow) - how a pixel artist steps a ramp, so the
    palette snap keeps the colour family instead of falling onto a greyish tan. t is per pixel or scalar, -1..1."""
    t = np.broadcast_to(np.asarray(t, float), X.shape[:1]) if np.ndim(t) else np.full(X.shape[:1], float(t))
    h, s, v = _rgb2hsv(X)
    dn = np.clip(-t, 0, 1)
    up = np.clip(t, 0, 1)
    tgt = np.where(dn > 0, 245.0, 60.0)
    dh = ((tgt - h + 180) % 360) - 180
    amt = np.where(dn > 0, dn, up) * 28
    h2 = h + np.clip(dh, -amt, amt) * (s > .12)
    v2 = np.where(up > 0, v + (1 - v) * up, v * (1 - dn))
    s2 = np.clip(np.where(dn > 0, s * (1 + dn * .8), s * (1 - up * .5)), 0, 1)
    return _hsv2rgb(h2, s2, v2)


# ------------------------------------------------------------------ value plan
def value_plan(A, I, subj_ids, focal=None, sky=None, k=1.0, trace=None):
    """figure-ground by MASS: if the subject's median value is within GAP of the pixels right around it, the ground mass
    (background below the sky) and the secondary objects around the subject step away in value - darker behind a light
    subject, lighter behind a dark one. Whole masses move (no halo). Returns A (same array if nothing to do)."""
    from scipy import ndimage
    S = np.isin(I, list(subj_ids)) if subj_ids else np.zeros(I.shape, bool)
    H, W = I.shape
    if S.sum() < H * W * .006:
        return A
    sky = np.zeros(I.shape, bool) if sky is None else sky
    lum = A @ LUM
    dist = ndimage.distance_transform_edt(~S)
    ring = (dist > 1) & (dist < H * .05) & ~S
    if ring.sum() < 30:
        return A
    ls = float(np.median(lum[S]))
    lr = float(np.median(lum[ring & ~sky])) if (ring & ~sky).sum() > ring.sum() * .35 else None
    if lr is None:
        return A   # the subject stands against the sky: the skies lane owns that value
    gap = ls - lr
    GAP = knob("vplan_gap", 42.0)
    if abs(gap) >= GAP:
        return A
    need = (GAP - abs(gap)) * k
    ground = (I == 0) & ~sky
    others = (I != 0) & ~S
    # how much of the ring each mass covers decides whether it moves
    out = A.copy()
    # the move fades in below the horizon (the far ground keeps its aerial value) and is strongest near the subject's feet
    rows = np.nonzero(ground.any(1))[0]
    yh = rows.min() if len(rows) else 0
    ys = np.nonzero(S)[0]
    yb = max(yh + 4, int(ys.max()))
    ramp = np.clip((np.arange(H) - yh) / max(1, (yb - yh) * .8), 0, 1)[:, None] * np.ones((1, W))
    if knob("vplan_ramp", 0) == 0:
        ramp = np.ones((H, W))   # one step for the whole mass: a gradient bands into seams in the palette snap
    if gap >= 0:   # light subject -> darken the surroundings by `need` levels at their median value (multiplicative)
        f = max(.72, 1 - need / max(lr, 40))
        g = (1 - f) * ramp
        out[ground] = shade_ramp(A[ground], -g[ground])
        out[others] = shade_ramp(A[others], -.5 * g[others])
        how = "darker"
    else:          # dark subject -> lift the surroundings (toward a pale version of themselves, keeps their hue)
        f = min(.28, need / max(255 - lr, 40))
        g = f * ramp
        out[ground] = shade_ramp(A[ground], .6 * g[ground])
        out[others] = shade_ramp(A[others], .3 * g[others])
        how = "lighter"
    if knob("vplan_snap", 1):
        # palette-safe: a moved colour takes the nearest colour the picture already has when one is close (the object's own
        # shadow ramp, the ground's darker band) - so sand stays sand instead of snapping to a tan skin tone later
        ch = (out != A).any(-1)
        if ch.any():
            Ai = np.round(A.reshape(-1, 3))
            pal = np.unique(Ai, axis=0)
            X = out[ch]
            d = ((X[:, None, :] - pal[None]) ** 2).sum(-1)
            j = d.argmin(1)
            close = d[np.arange(len(j)), j] < knob("vplan_snapd", 20.0) ** 2
            X[close] = pal[j[close]]
            out[ch] = X
    if trace is not None:
        trace.append("craft: value plan - subject %.0f vs surroundings %.0f -> ground mass %s" % (ls, lr, how))
    return out


# ------------------------------------------------------------------ the pass
def pass_px(cv, A, I, trace):
    """called by pixelart.finish after the cel bands / materials, before the background pop and the palette snap"""
    A = hue_family(cv, A, I, trace)
    if on("fur"):
        A = fur_strokes(cv, A, I, trace)
    A = wool_curls(cv, A, I, trace)
    A = cloud_shadows(cv, A, I, trace)
    if not on():
        return A
    H, W = I.shape
    S_ids, main = _subject_ids(cv)
    if main is None or getattr(cv, "_craft_skip", False):
        return A
    S = np.isin(I, list(S_ids))
    if S.sum() < 12:
        return A
    fx, fy = _interest(main)
    ys, xs = np.nonzero(S)
    r0 = max(H * .1, .5 * np.hypot(xs.max() - xs.min(), ys.max() - ys.min()) * .6)
    # the sky plane (everything behind the objects above the horizon: sky, clouds, sun, far peaks) is the skies
    # lane's; this pass works on the ground plane and the objects
    y0 = int(getattr(cv, "y0", 0) or 0)
    sky = np.zeros((H, W), bool)
    sky[:max(0, min(H, y0))] = True
    sky &= I == 0
    B = _budget_map(H, W, fx, fy, r0, S, getattr(cv, "y0", None))
    cv.craft_budget, cv.craft_focus = B, (fx, fy, r0)
    k = knob("vplan_k", 1.0)
    if on("vplan_simp"):
        A, n = _simplify(A, I, B, set(S_ids), sky, k, trace)
        trace.append("craft: detail budget - focus (%.0f, %.0f), %d masses simplified away from it" % (fx, fy, n))
    if on("vplan_val"):
        A = value_plan(A, I, S_ids, (fx, fy), sky, k, trace)
    return A



# ------------------------------------------------------------------ strokes: broken terminators on fur / feathers
SMOOTH_SKIN = {"frog", "toad", "fish", "goldfish", "shark", "dolphin", "whale", "snake", "turtle", "tortoise", "lizard",
               "crocodile", "alligator", "octopus", "jellyfish", "snail", "slug", "worm", "seal", "elephant", "hippo",
               "rhino", "pig", "person", "ladybug", "beetle", "ant", "bee", "butterfly", "dragonfly", "spider", "crab",
               "lobster", "shrimp", "starfish", "squid", "axolotl", "newt", "salamander", "dinosaur", "t-rex", "robot",
               "snowman", "dragon"}


def _h(a, b, c=0):
    """deterministic hash of integer arrays -> [0, 1)"""
    x = ((np.asarray(a, np.int64) * 73856093) ^ (np.asarray(b, np.int64) * 19349663) ^ (np.int64(c) * 83492791)) & 0xFFFFFFFF
    x = ((x ^ (x >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((x ^ (x >> 16)) & 0xFFFF) / 65536.0


# coat classes: (length scale, density). Sleek short coats (horse, deer, cow) are drawn as clean muscle bands - strands
# there read as a shaggy pony (round 1 sheet f1); wool curls, not strands.
SLEEK = {"horse", "pony", "zebra", "deer", "cow", "bull", "ox", "calf", "goat", "donkey", "mule", "camel", "giraffe",
         "kangaroo", "moose", "elk", "antelope", "gazelle", "unicorn", "reindeer", "cheetah", "leopard", "panther",
         "jaguar", "greyhound", "dalmatian", "dachshund", "chihuahua", "pug", "boxer", "doberman", "bat", "mouse", "rat"}
WOOL = {"sheep", "lamb", "alpaca", "poodle"}
PLUSH = {"teddy bear"}
MOTION = {"running", "galloping", "jumping", "leaping", "chasing", "trotting", "racing", "sprinting", "pouncing"}
MANED = {"horse", "pony", "zebra", "donkey", "mule", "unicorn", "giraffe"}
SHAGGY = {"bear", "brown bear", "grizzly", "polar bear", "wolf", "husky", "yak", "bison", "buffalo", "llama",
          "mammoth", "gorilla", "orangutan", "monkey", "chimpanzee", "sloth", "koala", "panda", "raccoon", "badger",
          "beaver", "skunk", "hedgehog", "porcupine", "otter", "golden retriever", "collie", "sheepdog", "wolfhound",
          "musk ox", "highland cow", "owl", "eagle", "hawk", "chicken", "hen", "rooster", "turkey", "ostrich", "emu"}


def coat(it):
    """-> (length scale, density) of the fur strands for this instance, or None (no strands)"""
    if it is not None and it.concept in PLUSH:
        return .55, knob("fur_dens", .36) * .7   # rule: a teddy bear is plush - short fur strands like a medium coat
    if it is None or not it.info.get("animal") or it.concept in SMOOTH_SKIN or it.concept in WOOL:
        return None
    if (getattr(it, "attrs", None) or {}).get("char"):
        return None
    words = " ".join(str(getattr(it, a, "") or "") for a in ("concept", "breed", "word")).lower()
    if it.concept in SLEEK or any(w in words.split() for w in SLEEK):
        return None
    if it.concept in SHAGGY or any(w in words for w in ("retriever", "collie", "husky", "shaggy", "fluffy", "furry")):
        return 1.0, knob("fur_dens", .36)
    return .55, knob("fur_dens", .36) * .6   # medium: fox, cat, most dogs, squirrel, rabbit, tiger


def _head(it):
    """(x, y, r) of a creature's face: front-top of a side view, top-centre of a frontal / sitting one"""
    side = 1 if getattr(it, "facing", "right") == "right" else -1
    asp = float(it.info.get("aspect", 1) or 1)
    if asp > 1.05:
        return it.x + side * it.w * .38, it.y - it.h * .78, max(3.0, it.h * .22)
    return it.x, it.y - it.h * .8, max(3.0, it.w * .3)


def furry(it):
    return coat(it) is not None


DIRS8 = [(1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1)]


def fur_strokes(cv, A, I, trace):
    """rule (fur, knob fur): a pixel artist never paints a furry body's light / shadow border as a clean vector curve.
    The border is broken into strands: short runs of the lighter band pushed into the darker one (and a few dark ones
    back), 1 px wide, 1-3 px long, every 2-3 px along the border, lying the way fur lies - from the light into the
    shadow, combed down and back toward the tail. Only the object's OWN two band colours are used (no new colours, the
    palette snap keeps them), and a strand never crosses a third colour (eyes, markings, a collar stay intact)."""
    inst = getattr(cv, "id_inst", None) or {}
    H, W = I.shape
    fdir = getattr(cv, "fdir", None) if on("fur_fdir") else None
    if fdir is not None and fdir.shape[:2] != (H, W):
        fdir = None
    lum = A @ LUM
    Ai = np.round(A).astype(np.int64)
    key = (Ai[..., 0] << 16) | (Ai[..., 1] << 8) | Ai[..., 2]
    out = A.copy()
    n_obj = n_px = 0
    for oid, it in inst.items():
        cz = coat(it)
        if cz is None:
            continue
        clen, dens = cz
        M = I == oid
        area = int(M.sum())
        if area < knob("fur_min", 120):
            continue
        facing = 1 if getattr(it, "facing", "right") == "right" else -1
        bx, by = -facing * .55, .85   # fur lies back toward the tail and down
        span = max(1, int(round(knob("fur_len", 2.4) * clen * (1 + min(1.0, area / 3000.0)))))
        ys, xs = np.nonzero(M)
        y0, y1, x0, x1 = max(0, ys.min() - 1), min(H, ys.max() + 2), max(0, xs.min() - 1), min(W, xs.max() + 2)
        m = M[y0:y1, x0:x1]
        k = key[y0:y1, x0:x1]
        l = lum[y0:y1, x0:x1]
        o = out[y0:y1, x0:x1]
        kk = k.copy()   # strokes read the original colours so they don't chain
        # the face stays clean (eyes, muzzle): no strands within ~a head radius of the creature's centre of interest
        hx, hy, hr = _head(it)
        face = np.hypot(np.arange(y0, y1)[:, None] - hy, np.arange(x0, x1)[None, :] - hx) < hr
        if (getattr(it, "pose", None) or "") in MOTION:
            # a running body keeps clean legs and tail: strands only on the trunk
            gy_, gx_ = np.mgrid[y0:y1, x0:x1]
            rel = (gx_ - xs.min()) / max(1, xs.max() - xs.min())
            face |= (gy_ > ys.min() + .55 * (ys.max() - ys.min())) | ((rel < .2) if facing > 0 else (rel > .8))
        h, w = m.shape
        cnt = 0
        for dy, dx in ((0, 1), (1, 0)):
            a_m = m[:h - dy, :w - dx] & m[dy:, dx:]
            ka, kb = k[:h - dy, :w - dx], k[dy:, dx:]
            la, lb = l[:h - dy, :w - dx], l[dy:, dx:]
            diff = a_m & (ka != kb) & (np.abs(la - lb) > 6) & (np.abs(la - lb) < 90) & ~face[:h - dy, :w - dx]
            for yy, xx in zip(*np.nonzero(diff)):
                pa, pb = (yy, xx), (yy + dy, xx + dx)
                lit, dark = (pa, pb) if la[yy, xx] > lb[yy, xx] else (pb, pa)
                gy, gx = dark[0] - lit[0], dark[1] - lit[1]   # light -> dark across the border
                ay, ax = gy + by * .9, gx + bx * .9
                if fdir is not None:
                    # wave 15 (animals, knob fur_fdir): a rig-drawn creature knows how its fur lies (cv.fdir: along
                    # the bones, back along the body, down the legs, out along the tail): strands follow it
                    fv = fdir[lit[0] + y0, lit[1] + x0]
                    if fv[0] != 0 or fv[1] != 0:
                        ay, ax = gy * .35 + fv[1] * 1.3, gx * .35 + fv[0] * 1.3
                hv = _h(lit[0] + y0, lit[1] + x0, oid)
                if hv > dens:
                    continue
                # quantise the strand direction to 8 steps
                ang = np.arctan2(ay, ax)
                sy, sx = DIRS8[int(round(ang / (np.pi / 4))) % 8][1], DIRS8[int(round(ang / (np.pi / 4))) % 8][0]
                back = hv < dens * .3   # a third of the strands go the other way: dark into light
                src, start = (dark, lit) if back else (lit, dark)
                if back:
                    sy, sx = -sy, -sx
                col_src = kk[src]
                col_into = kk[start]
                L = 1 + int(_h(lit[1] + x0, lit[0] + y0, oid + 7) * (span if not back else max(1, span - 1)))
                cy, cx = start
                for _ in range(L):
                    if not (0 <= cy < h and 0 <= cx < w) or not m[cy, cx] or kk[cy, cx] != col_into:
                        break
                    o[cy, cx] = A[y0 + src[0], x0 + src[1]]
                    cnt += 1
                    cy, cx = cy + sy, cx + sx
        if cnt:
            n_obj += 1
            n_px += cnt
    if n_obj:
        trace.append("craft: fur strands on %d furry bodies (%d px)" % (n_obj, n_px))
    return out


def fur_tufts(cv, A, I, trace):
    """rule (fur_tuft): a furry silhouette is not a clean vector contour - along the back, belly, chest and tail the
    outline breaks into small tufts that point the way the fur lies (out of the body, combed back and down). Runs
    after the silhouette cleanup and before the outline, so the outline (and sel-out) wrap each tuft. Never on the
    feet / ground contact, never over another object in front, only into what is behind."""
    if not on("fur") or not on("fur_tuft"):
        return A, I
    inst = getattr(cv, "id_inst", None) or {}
    H, W = I.shape
    n_px = 0
    A = A.copy()
    I = I.copy()
    for oid, it in inst.items():
        cz = coat(it)
        hair_only = None
        if cz is None and on("mane") and it is not None and it.concept in MANED and it.info.get("animal"):
            # rule (mane, knob mane): a sleek horse keeps its clean coat, but its mane and tail are hair - the darkest
            # colour cluster of the body (where it is a distinct hair colour) gets the tufted silhouette
            M0 = I == oid
            if M0.sum() < 150:
                continue
            Ai = np.round(A[M0]).astype(np.int64)
            k0 = (Ai[:, 0] << 16) | (Ai[:, 1] << 8) | Ai[:, 2]
            lum0 = A[M0] @ LUM
            dark = lum0 < np.percentile(lum0, 18)
            if dark.sum() < 15 or np.median(lum0) < 70 or np.median(lum0) - np.median(lum0[dark]) < 35:
                continue   # a black horse's mane is its own colour: no way to tell it from the leg shadows
            hair_only = np.zeros(I.shape, bool)
            hair_only[M0] = dark
            # the mane is on the top of the neck, the tail at the rear - not the shadowed legs or belly
            ys0, xs0 = np.nonzero(M0)
            side = 1 if getattr(it, "facing", "right") == "right" else -1
            yy0, xx0 = np.mgrid[0:H, 0:W]
            rel_x = (xx0 - xs0.min()) / max(1, xs0.max() - xs0.min())
            rear = (rel_x < .22) if side > 0 else (rel_x > .78)
            top = yy0 < ys0.min() + .5 * (ys0.max() - ys0.min())
            hair_only &= top | rear
            cz = (1.0, knob("fur_dens", .36) * 1.4)
        if cz is None:
            continue
        clen, dens = cz
        M = I == oid
        area = int(M.sum())
        if area < knob("fur_min", 120) * 1.5:
            continue
        facing = 1 if getattr(it, "facing", "right") == "right" else -1
        b = np.array([-facing * .55, .85])
        b /= np.hypot(*b)
        ys, xs = np.nonzero(M)
        yfoot = ys.max() - max(2, (ys.max() - ys.min()) * .12)
        p_dens = dens * (.9 if clen >= 1 else .5)
        hx, hy, hr = _head(it)
        L = 2 if clen >= 1 else 1
        cand = []
        moving = (getattr(it, "pose", None) or "") in MOTION
        ylegs = ys.min() + .55 * (ys.max() - ys.min())
        xr0, xr1 = xs.min(), xs.max()
        for y, x in zip(ys.tolist(), xs.tolist()):
            if y >= yfoot or (hair_only is not None and not hair_only[y, x]):
                continue
            if moving and hair_only is None and (y > ylegs or ((x - xr0) / max(1, xr1 - xr0) < .2 if facing > 0
                                                               else (x - xr0) / max(1, xr1 - xr0) > .8)):
                continue   # critic6 q19: in a run the legs and tail keep a clean silhouette (tufts smeared the gesture)
            ny = nx = 0
            for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1)):
                yy, xx = y + dy, x + dx
                if 0 <= yy < H and 0 <= xx < W and I[yy, xx] < oid:
                    ny += dy
                    nx += dx
            if ny == 0 and nx == 0:
                continue
            nn = np.hypot(nx, ny)
            n = np.array([nx / nn, ny / nn])
            if (n[0] * facing > .75 and n[1] > -.3) or np.hypot(x - hx, y - hy) < hr:
                continue   # the face and the chest front stay a clean line
            if _h(y, x, oid + 31) > p_dens:
                continue
            d = n + b * .8
            ang = np.arctan2(d[1], d[0])
            sx, sy = DIRS8[int(round(ang / (np.pi / 4))) % 8]
            cand.append((y, x, sy, sx))
        for y, x, sy, sx in cand:
            cy, cx = y + sy, x + sx
            for step in range(L if _h(x, y, oid + 5) < .6 else 1):
                if not (0 <= cy < H and 0 <= cx < W) or I[cy, cx] >= oid:
                    break
                I[cy, cx] = oid
                A[cy, cx] = A[y, x]
                n_px += 1
                cy, cx = cy + sy, cx + sx
    if n_px:
        trace.append("craft: %d fur tuft pixels break furry silhouettes" % n_px)
    return A, I


# ------------------------------------------------------------------ edges: line weight by plane
def edges(cv, A, I, O, trace):
    """rule (edges, knob edges): lost and found edges by plane. The subject group keeps its found, darkest line. Every
    other object's outline is pulled toward a deep shade of its OWN colour (the pixel just inside the line, stepped down
    a hue-shifted ramp) - partly for things in the subject's plane, more for things behind it - so secondary things
    recede and the dark line, the strongest accent a pixel artist has, is spent where the eye should land. Where the
    line sits on another object of nearly the same value (tree against tree, book against book) it is lost further."""
    if not on("edges"):
        return A
    inst = getattr(cv, "id_inst", None) or {}
    S_ids, main = _subject_ids(cv)
    if main is None or not O.any():
        return A
    H, W = I.shape
    ds = float(getattr(main, "d", 1.0) or 1.0)
    out = A.copy()
    lum = A @ LUM
    # the inside neighbour of each outline pixel (the first non-outline pixel of the same object, 4-neighbourhood)
    inner = np.full((H, W, 3), np.nan)
    for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (-1, -1), (1, -1), (-1, 1)):
        ys = slice(max(0, dy), H + min(0, dy))
        yd = slice(max(0, -dy), H + min(0, -dy))
        xs = slice(max(0, dx), W + min(0, dx))
        xd = slice(max(0, -dx), W + min(0, -dx))
        ok = O[yd, xd] & (I[ys, xs] == I[yd, xd]) & ~O[ys, xs] & np.isnan(inner[yd, xd, 0])
        tgt = inner[yd, xd]
        tgt[ok] = A[ys, xs][ok]
        inner[yd, xd] = tgt
    # what is behind each outline pixel: the lowest-id neighbour (ids are drawn far -> near)
    behind_l = np.full((H, W), np.nan)
    for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        ys = slice(max(0, dy), H + min(0, dy))
        yd = slice(max(0, -dy), H + min(0, -dy))
        xs = slice(max(0, dx), W + min(0, dx))
        xd = slice(max(0, -dx), W + min(0, -dx))
        ok = O[yd, xd] & (I[ys, xs] < I[yd, xd]) & np.isnan(behind_l[yd, xd])
        b = behind_l[yd, xd]
        b[ok] = lum[ys, xs][ok]
        behind_l[yd, xd] = b
    k = knob("edges", 1.0)
    n = 0
    for oid in np.unique(I[O]):
        if oid == 0 or int(oid) in S_ids:
            continue
        it = inst.get(int(oid))
        m = O & (I == oid) & ~np.isnan(inner[..., 0])
        if not m.any():
            continue
        d = float(getattr(it, "d", ds) or ds) if it is not None else ds
        far = np.clip((d - ds) / max(ds, 1e-6), 0, 1)
        t = (.3 + .45 * far) * k
        X = inner[m]
        lost = shade_ramp(X, -.38)
        same = np.abs(behind_l[m] - (X @ LUM))
        t_px = np.clip(t + np.where(np.nan_to_num(same, nan=99) < 22, .2, 0), 0, .85)
        out[m] = A[m] + (lost - A[m]) * t_px[:, None]
        n += 1
    if n:
        trace.append("craft: lost / found edges - %d secondary objects get a softer line in their own colour" % n)
    return out


# ------------------------------------------------------------------ construction: forms as simple volumes
def _runs(M):
    """per pixel of M: (u, Lh, v, Lv) - position 0..1 along its horizontal run and the run length, same vertically"""
    H, W = M.shape
    out = []
    for X in (M, M.T):
        h, w = X.shape
        idx = np.arange(w)[None, :].repeat(h, 0)
        # start of the run: last index where the mask was off, +1
        off = np.where(~X, idx, -1)
        start = np.maximum.accumulate(off, axis=1) + 1
        offr = np.where(~X[:, ::-1], idx, -1)
        end = (w - 1) - (np.maximum.accumulate(offr, axis=1) + 1)[:, ::-1]
        L = (end - start + 1).astype(float)
        u = (idx - start + .5) / np.maximum(L, 1)
        out.append((u, L))
    (u, Lh), (v, Lv) = out[0], (out[1][0].T, out[1][1].T)
    return u, Lh, v, Lv


FACETED = {"rock", "boulder", "stone"}


def _facets(nb, M, oid):
    """rule (facets, knob facets): a rock is built from planes, not a pillow - the silhouette is split into a few
    Voronoi cells (about one per 120 px, seeded deterministically), each cell one flat plane whose normal is its cells'
    mean outward direction, tilted firmly; the plane edges become hard light / shadow steps like a chipped stone"""
    from scipy import ndimage
    if M.sum() < 80:
        return 0
    ys, xs = np.nonzero(M)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    m = M[y0:y1, x0:x1]
    h, w = m.shape
    D = ndimage.distance_transform_edt(np.pad(m, 1))[1:-1, 1:-1]
    gy, gx = np.gradient(ndimage.gaussian_filter(D, 1.5))
    k = int(np.clip(m.sum() / 120, 4, 14))
    py, px = np.nonzero(m)
    sel = np.argsort(_h(py, px, oid + 101))[:k]
    sy, sx = py[sel], px[sel]
    yy, xx = np.mgrid[0:h, 0:w]
    d = (yy[..., None] - sy) ** 2 + ((xx[..., None] - sx) * .8) ** 2
    lab = d.argmin(-1)
    sub = nb[y0:y1, x0:x1]
    cy, cx = (h - 1) / 2, (w - 1) * .5
    for j in range(k):
        c = m & (lab == j)
        if not c.any():
            continue
        ox, oy = -gx[c].mean(), -gy[c].mean()
        # plus where the cell sits on the body (a cell high on the rock faces up, one at the side faces out)
        ox += (sx[j] - cx) / max(w, 1) * 1.2
        oy += (sy[j] - cy) / max(h, 1) * 1.2 - .25
        nrm = np.hypot(ox, oy) + 1e-6
        t = .55 + .3 * _h(j, oid, 7)
        nx, ny = ox / nrm * t, oy / nrm * t
        sub[c] = (nx, ny, np.sqrt(max(0.0, 1 - nx * nx - ny * ny)))
    return 1


def _bust(cv, it, H):
    """(craft2, knob bustgate) a head-and-shoulders / bust framing, not a full figure cut at the shins: the director's
    close-up framing (scene['framing'] == 'close'), or the figure's box shows less than ~60% of its height (a close-up
    person is 2.1x the frame tall; the American shot shows ~85%). Without the knob: every bottom-cut person (old rule)."""
    if not on("bustgate"):
        return True
    sc = getattr(cv, "scene", None) or {}
    if sc.get("framing") == "close":
        return True
    h, y = float(getattr(it, "h", 0) or 0), getattr(it, "y", None)
    if h > 0 and isinstance(y, (int, float)):
        return (H - (y - h)) / h < .6
    return False


def construct(cv, I, trace):
    """rule (construct, knob construct): an illustrator builds a creature from simple volumes before shading it - the
    body a horizontal cylinder (lit back, shadowed belly band), legs / neck / arms vertical cylinders (lit on the key
    side, shadow on the far side), the head a ball. The silhouette's distance field shades every shape as one pillow
    (a camel's hump got its own dark crater). Here each pixel reads the run of its own body across it: a short vertical
    run inside a long horizontal one = a horizontal limb, and the reverse; similar runs = a ball. The resulting normals
    go to formlight through cv.nbuf (blended with its silhouette normals), so light, bands and every lane's hooks are
    unchanged - only the shape of the light / shadow pattern becomes constructed."""
    if not on("construct"):
        return
    from scipy import ndimage
    inst = getattr(cv, "id_inst", None) or {}
    H, W = I.shape
    nb = getattr(cv, "nbuf", None)
    if nb is None:
        nb = np.zeros((H, W, 3))
    n = 0
    for oid, it in inst.items():
        if it is not None and it.concept in FACETED and on("facets") and not getattr(it, "form_skip", False):
            n += _facets(nb, I == oid, oid)
            continue
        if it is None or not (it.info.get("animal") or it.concept == "person"):
            continue
        if (getattr(it, "attrs", None) or {}).get("char") or getattr(it, "form_skip", False):
            continue
        M = I == oid
        if M.sum() < 60:
            continue
        ys, xs = np.nonzero(M)
        if it.concept == "person" and ys.max() >= H - 2 and (ys.max() - ys.min()) > H * .45 and _bust(cv, it, H):
            continue   # a bust / portrait crop: the figure's own face + clothing light rules (critic6 q0: jaggy blotches)
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        m = M[y0:y1, x0:x1]
        m2 = ndimage.binary_opening(m, iterations=1) | (m & ~ndimage.binary_erosion(m))   # ignore 1px whiskers
        u, Lh, v, Lv = _runs(m2)
        Lh = ndimage.gaussian_filter(Lh, 1.2)
        Lv = ndimage.gaussian_filter(Lv, 1.2)
        r = np.log(np.maximum(Lv, 1) / np.maximum(Lh, 1))   # > 0: vertical limb, < 0: horizontal limb
        wv = np.clip(r / .7, 0, 1)        # weight of the vertical-cylinder reading
        wh = np.clip(-r / .7, 0, 1)
        wb = 1 - wv - wh                  # ball
        cu = np.clip((2 * u - 1) * 1.15, -1, 1)
        cv_ = np.clip((2 * v - 1) * 1.15, -1, 1)
        nx = wv * cu + wb * cu * .8
        ny = wh * cv_ + wb * cv_ * .8
        if it.concept == "person" and on("folds"):
            # rule (folds, knob folds): cloth hangs in folds - a wide garment (dress, robe, coat skirt) breaks into
            # vertical folds that start below the waist and deepen toward the hem, 4-6 px apart, fanning out with the
            # flare; the fold planes turn toward / away from the key light like a painter's drapery
            hh = m.shape[0]
            rel = (np.arange(hh)[:, None] / max(1, hh - 1)) * np.ones((1, m.shape[1]))
            wide = m & (Lh >= max(7.0, .3 * m.shape[1])) & (rel > .42)
            if wide.any():
                amp = np.clip((rel - .42) / .5, 0, 1) * knob("folds", .9)
                kf = np.maximum(2, np.round(Lh / 5.0))
                nx = nx + np.where(wide, amp * np.sin(2 * np.pi * u * kf), 0)
        nx = ndimage.gaussian_filter(nx, .9)
        ny = ndimage.gaussian_filter(ny, .9)
        k = np.sqrt(np.clip(nx * nx + ny * ny, 0, .94))
        s = np.where(k > 0, np.sqrt(np.clip(nx * nx + ny * ny, 0, .94)) / np.maximum(np.hypot(nx, ny), 1e-6), 0)
        tilt = knob("construct", 1.0) * .75
        nx, ny = nx * s * tilt, ny * s * tilt
        nz = np.sqrt(np.maximum(0, 1 - nx * nx - ny * ny))
        sub = nb[y0:y1, x0:x1]
        free = m & (np.abs(sub).sum(-1) == 0)
        sub[free] = np.stack([nx, ny, nz], -1)[free]
        n += 1
    if n:
        cv.nbuf = nb
        trace.append("craft: %d creatures constructed from cylinders / balls (normals to formlight)" % n)


# ------------------------------------------------------------------ cloud shadows: a value plan the landscape paints itself
def _vnoise(H, W, sy, sx, seed):
    """smooth value noise on a grid with per-axis scale (px per cell), deterministic"""
    gy = int(H / sy) + 3
    gx = int(W / sx) + 3
    g = _h(np.arange(gy)[:, None] * 7 + seed, np.arange(gx)[None, :] * 13 + seed * 3, seed)
    yy = np.arange(H) / sy
    xx = np.arange(W) / sx
    y0 = np.floor(yy).astype(int)
    x0 = np.floor(xx).astype(int)
    fy = (yy - y0)[:, None]
    fx = (xx - x0)[None, :]
    fy = fy * fy * (3 - 2 * fy)
    fx = fx * fx * (3 - 2 * fx)
    a = g[y0][:, x0]
    b = g[y0][:, x0 + 1]
    c = g[y0 + 1][:, x0]
    d = g[y0 + 1][:, x0 + 1]
    return a * (1 - fx) * (1 - fy) + b * fx * (1 - fy) + c * (1 - fx) * fy + d * fx * fy


def cloud_shadows(cv, A, I, trace):
    """rule (dapple, knob dapple): a landscape painter's value plan on a sunny day - big cloud shadows drift over the
    land: a few large organic patches of the ground in its own shadow colour (stepped down its ramp, cooled toward the
    sky), flattened by perspective toward the horizon. The subject stands in a patch of sun (the patch shape is chosen so
    the ground under and right around it stays lit), so it is lit against a darker surround without a halo."""
    if not on("dapple"):
        return A
    if getattr(cv, "time", "day") != "day" or getattr(cv, "place", "") not in DAPPLE_PLACES:
        return A
    sc = getattr(cv, "scene", None) or {}
    words = " ".join(str(sc.get(k) or "") for k in ("weather", "mood", "text", "season")).lower()
    if sc.get("weather") or sc.get("style") or any(w in words for w in (
            "fog", "mist", "haze", "overcast", "cloudy", "grey", "gray", "rain", "storm", "snow", "drizzle", "dusk",
            "dawn", "night", "gloom", "winter")):
        return A   # critic6 20:37: cloud shadows need a sun to cast them - never in fog / overcast / rain / snow
    if sc.get("season") == "winter" or getattr(cv, "place", "") == "snow":
        return A
    H, W = I.shape
    y0 = int(getattr(cv, "y0", 0) or 0)
    if not (H * .2 < y0 < H * .75):
        return A
    ground = I == 0
    ground[:y0 + 2] = False
    if ground.sum() < H * W * .2:
        return A
    S_ids, main = _subject_ids(cv)
    seed = int(_h(H, W, (len(getattr(cv, "id_inst", {}) or {}) * 31 + y0)) * 1000)
    yy = np.arange(H)[:, None] * np.ones((1, W))
    t = np.clip((yy - y0) / max(1, H - y0), 0, 1)
    # perspective: patches are wide and flat near the horizon, bigger toward the viewer
    v = np.zeros((H, W))
    for k, (sy, sx, w) in enumerate(((12, 46, .6), (6, 20, .28), (3, 9, .12))):
        rows = np.arange(H)
        # warp rows so cells shrink toward the horizon
        depth = (rows - y0).clip(1) / max(1, H - y0)
        ywarp = np.cumsum(1.0 / (0.25 + depth))   # more noise rows per pixel near the horizon
        ywarp = ywarp / ywarp[-1] * H
        n = _vnoise(H, W, sy, sx * (H / 192), seed + k * 17)
        v += w * n[np.clip(ywarp.astype(int), 0, H - 1)]
    shade = (v > knob("dapple_thr", .6)) & ground & (t > knob("dapple_far", .14))
    if main is not None:
        S = np.isin(I, list(S_ids))
        ys, xs = np.nonzero(S)
        if len(ys):
            cx, cy = xs.mean(), ys.max()
            rx = max(H * .12, (xs.max() - xs.min()) * 1.2)
            ry = max(H * .05, rx * .35)
            lit = ((np.arange(W)[None, :] - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 < 1
            shade &= ~lit
    # (t > dapple_far above: no thin dark slivers along the horizon, they read as stripes)
    # shape design: a few big simple shapes, not a rash of blotches - round off, drop the small ones, keep at most 3
    from scipy import ndimage as _nd
    shade = _nd.binary_closing(_nd.binary_opening(shade, iterations=2), iterations=2) & ground
    lab, nl = _nd.label(shade)
    if nl:
        sz = np.bincount(lab.ravel())
        sz[0] = 0
        keep = np.argsort(-sz)[:3]
        keep = keep[sz[keep] >= ground.sum() * .03]
        shade = np.isin(lab, keep)
    if shade.sum() < 40 or shade.sum() > ground.sum() * .7:
        return A
    # the patch edge is a broken, dithered band (a drifting shadow has no hard rim; critic6: "boxy rectangles")
    edge = shade & ~_nd.binary_erosion(shade, iterations=2)
    yy_, xx_ = np.nonzero(edge)
    drop = _h(yy_, xx_, 77) < .5
    shade[yy_[drop], xx_[drop]] = False
    out = A.copy()
    X0 = A[shade]
    X = shade_ramp(X0, -knob("dapple", .26))
    g = (X @ LUM)[:, None]
    X = g + (X - g) * .85   # cloud shade is a little greyer than the ramp's own shadow step
    sky = np.array(getattr(getattr(cv, "light", None), "sky", (150, 190, 240)), float)
    X = X + (sky - X) * .1
    out[shade] = X
    trace.append("craft: cloud shadows over %d%% of the ground, subject left in the sun" % (100 * shade.sum() / ground.sum()))
    return out


DAPPLE_PLACES = {"field", "park", "farm", "mountains", "savanna", "meadow", "hills", "countryside"}


def wool_curls(cv, A, I, trace):
    """rule (wool, knob wool): a fleece is not a smooth pillow - it is a field of small curls. On the lit and mid bands
    of a woolly body, every ~4 px (staggered rows, jittered) a 3-pixel hook in the body's next darker band colour; on
    the shadow band the curls are the next lighter colour, sparser. Only inside flat runs of one colour (markings and
    the face stay clean)."""
    if not on("wool"):
        return A
    inst = getattr(cv, "id_inst", None) or {}
    out = A.copy()
    H, W = I.shape
    n = 0
    for oid, it in inst.items():
        if it is None or not it.info.get("animal") or not (it.concept in WOOL or "wool" in (getattr(it, "word", "") or "")):
            continue
        M = I == oid
        if M.sum() < 80:
            continue
        hx, hy, hr = _head(it)
        ys, xs = np.nonzero(M)
        Ai = np.round(A).astype(np.int64)
        key = (Ai[..., 0] << 16) | (Ai[..., 1] << 8) | Ai[..., 2]
        cols, cnt = np.unique(key[M], return_counts=True)
        big = cols[cnt >= max(12, M.sum() * .04)]
        if len(big) < 2:
            continue
        lumc = {int(c): (((c >> 16) & 255) * .3 + ((c >> 8) & 255) * .59 + (c & 255) * .11) for c in big}
        order = sorted(lumc, key=lumc.get)
        step = 6
        for y in range(ys.min() + 2, ys.max() - 2, 4):
            off = (y // 4) % 2 * 3
            for x in range(xs.min() + 2 + off, xs.max() - 2, step):
                jx = x + int(_h(y, x, oid) * 3) - 1
                jy = y + int(_h(x, y, oid + 9) * 2)
                y_ = jy
                if not (1 < y_ < H - 2 and 1 < jx < W - 3):
                    continue
                c = int(key[y_, jx])
                if c not in lumc or np.hypot(jx - hx, y_ - hy) < hr:
                    continue
                blk = key[y_ - 1:y_ + 2, jx - 2:jx + 3]
                if (blk != c).any() or (I[y_ - 1:y_ + 2, jx - 2:jx + 3] != oid).any():
                    continue
                j = order.index(c)
                if j > 0:
                    tc = order[j - 1]
                elif _h(jx, y_, oid + 3) < .5 and len(order) > 1:
                    tc = order[1]
                else:
                    continue
                col = np.array([(tc >> 16) & 255, (tc >> 8) & 255, tc & 255], float)
                # a bump: a dark crescent under it (the curl's shadow side), its own colour on top
                for dy, dx in ((0, -2), (1, -1), (1, 0), (1, 1), (0, 2)):
                    out[y_ + dy, jx + dx] = col
                n += 1
    if n:
        trace.append("craft: %d wool curls" % n)
    return out


def hue_family(cv, A, I, trace):
    """rule (huefam, knob huefam = max hue step in degrees, default 12): a creature's lit band stays in its own colour
    family. The ramp's warm shift plus a narrow constructed highlight turned a chestnut horse's back olive / mustard and a
    lion peach (critic6 q15). For each creature, bands lighter than its main (most common) band may move at most
    `huefam` degrees of hue away from it; the value and saturation of the band are kept."""
    if not on("huefam"):
        return A
    from . import ramps as _ramps
    if _ramps.on() and _ramps.LOOK_CLEAN():
        return A   # (craft2) material ramps snap each band inside its own hue family: nothing to predict / undo
    inst = getattr(cv, "id_inst", None) or {}
    lim = knob("huefam", 12.0)
    out = A
    n = 0
    for oid, it in inst.items():
        if it is None or not (it.info.get("animal") or it.concept in PLUSH):
            continue
        M = I == oid
        if M.sum() < 60:
            continue
        X = A[M]
        Xi = np.round(X).astype(np.int64)
        key = (Xi[:, 0] << 16) | (Xi[:, 1] << 8) | Xi[:, 2]
        u, inv, cnt = np.unique(key, return_inverse=True, return_counts=True)
        inv = inv.ravel()
        cols = np.stack([(u >> 16) & 255, (u >> 8) & 255, u & 255], -1).astype(float)
        h, s, v = _rgb2hsv(cols)
        big = cnt >= max(8, M.sum() * .05)
        cand = np.nonzero(big & (s > .25))[0]
        if not len(cand):
            continue
        # the body's local colour = the big saturated band nearest the body's median value (its mid tone), not the
        # most common one (a lion's mane outnumbers its body band)
        lum = cols @ LUM
        med = float(np.median((X @ LUM)))
        main = cand[np.argmin(np.abs(lum[cand] - med))]
        dh = ((h - h[main] + 180) % 360) - 180
        # the drift happens in the palette snap (pixelart.nearest): the generated palette's lighter steps lean toward
        # yellow, so a light chestnut lands on an olive entry. Predict each lit band's snap; while the snapped hue sits
        # more than `huefam` degrees from the body's local colour, step the band's hue back toward it (4 deg at a time,
        # at most 20)
        from .pixelart import nearest
        h2 = h.copy()
        fixed = np.zeros(len(h), bool)
        for j in np.nonzero((v > v[main]) & (s > .2) & big)[0]:
            for _ in range(5):
                q = np.asarray(nearest(_hsv2rgb(h2[j:j + 1], s[j:j + 1], v[j:j + 1])[0]), float)[None]
                hq = _rgb2hsv(q)[0][0]
                d = ((hq - h[main] + 180) % 360) - 180
                if abs(d) <= lim or abs(d) > 80:
                    break
                h2[j] -= np.sign(d) * 4
                fixed[j] = True
        fix = fixed
        if not fix.any():
            continue
        new = _hsv2rgb(h2, s, v)
        if out is A:
            out = A.copy()
        Y = out[M]
        Y[fix[inv]] = new[inv][fix[inv]]
        out[M] = Y
        n += 1
    if n:
        trace.append("craft: lit bands kept in their colour family on %d creatures" % n)
    return out


# ------------------------------------------------------------------------------------------------ night windows
# wave 19 (things lane, knob th_windows, default OFF; rule R16 / things.md BU3): at night a building lights SOME of its
# windows, 40-70% (Kautzky, Slynyrd pixelblog 14 cityscapes: "not every window lit"), in 2-3 different warmths from
# amber to pale lamp yellow and deep fire orange; the others are dark glass. atmos finds every glass pixel and lights it
# one amber (w16_7: three identical yellow blocks); these two hooks run round atmos' glow_paint.
WIN_TONES = (np.array((255, 196, 100.)), np.array((255, 228, 160.)), np.array((246, 168, 92.)))
WIN_DARK = np.array((34, 40, 56.))


def _blobs(pts):
    """8-connected components of a pixel list -> list of lists"""
    S = set(pts)
    out = []
    while S:
        st = [S.pop()]
        comp = []
        while st:
            x, y = st.pop()
            comp.append((x, y))
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    q = (x + dx, y + dy)
                    if q in S:
                        S.remove(q)
                        st.append(q)
        out.append(comp)
    return out


def night_windows(cv, hits, trace):
    """before glow_paint: per building, keep 40-70% of its window blobs lit (each with a tone), paint the rest dark glass;
    returns the lit hits. A building with 1-2 windows keeps them all (one lit window is the story)."""
    if not on("th_windows") or not hits:
        return hits
    import random
    by = {}
    for x, y in hits:
        by.setdefault(cv.ids[y][x], []).append((x, y))
    keep, tones, ndark, nlit = [], [], 0, 0
    for bid, pts in sorted(by.items()):
        bl = [b for b in _blobs(pts) if len(b) >= 2]
        tiny = [p for b in _blobs(pts) if len(b) < 2 for p in b]
        keep += tiny
        if len(bl) < 3:
            keep += [p for b in bl for p in b]
            tones += [(b, 0) for b in bl]
            continue
        rr = random.Random(bid * 7919 + len(pts))
        n = len(bl)
        k = max(2, min(n - 1, int(round(n * rr.uniform(.4, .7)))))
        order = list(range(n))
        rr.shuffle(order)
        lit = set(order[:k])
        for j, b in enumerate(bl):
            if j in lit:
                keep += b
                tones.append((b, (len(tones) + rr.randrange(3)) % 3))
                nlit += 1
            else:
                ndark += 1
                top, bot = min(y for _, y in b), max(y for _, y in b)
                hr = max(1, int(round((bot - top + 1) * .25)))
                for x, y in b:
                    # dark glass with the night sky reflected in its top quarter, so the window still reads as a window
                    c = WIN_DARK + (np.array((50., 58, 76)) if y < top + hr else 0)
                    cv.px[y][x] = [float(c[0]), float(c[1]), float(c[2])]
    cv._th_win_tones = tones
    if ndark:
        trace.append("craft: night windows %d lit / %d dark (th_windows, 40-70%% lit, 3 warmths)" % (nlit, ndark))
    return keep


def night_windows_tone(cv):
    """after glow_paint: tint each lit window blob to its own warmth (glow_paint makes them all one amber)"""
    if not on("th_windows"):
        return
    for b, t in getattr(cv, "_th_win_tones", ()):
        if t == 0:
            continue
        c = WIN_TONES[t]
        for x, y in b:
            cv.px[y][x] = [float(c[0]), float(c[1]), float(c[2])]
