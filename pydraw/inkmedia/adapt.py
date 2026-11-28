"""Interim G-buffer for the medium renderers, built from the drawn canvas (wave 15 ink lane).

The gbuf lane is building the real one (pydraw/gbuf.py). Until it lands, the medium renderers read the same keys from
this adapter, which takes compose()'s smooth canvas at R px (colours, object ids, material parts, the instances) and
lifts it to the output size S with smooth label boundaries, so lines and flat shapes are clean at S:

  rgb     SxSx3 float32 0..255      the finished smooth render (local colour + one light)
  obj     SxS int32                 object id (0 = background: sky / ground / scenery)
  part    SxS int32                 region id: object*1000 + material part; background split into planes (sky, far
                                    scenery, ground) by a graph segmentation of the backdrop's colours
  depth   SxS float32 0..1          0 = far, 1 = near (draw order for objects, height in frame for the ground)
  normal  SxSx3 float32             pseudo-normal (formlight.normals per object; ground faces up, sky faces the viewer)
  height  SxS float32 0..1          pseudo-height inside each object (0 at the silhouette, 1 on the ridge): a form field
  light   SxS float32 0..1          key light on the form (n . key), background = its lightness
  tone    SxS float32 0..1          value as an artist reads it (lightness of rgb, 1 = white)
  focal   SxS float32 0..1          1 on the subject the prompt named first, falling off with distance
  concept {obj id: concept name}
  key     (3,) light direction (x right, y down, z to the viewer)
  sky     SxS bool                  the sky region (above the horizon, not an object)
"""
import numpy as np
from scipy import ndimage
from .common import lum, oklab


def _relabel_smooth(L, f, S):
    """nearest-label upsample by f with anti-aliased (blurred-indicator argmax) boundaries"""
    labs = np.unique(L)
    best = np.full((S, S), -1.0, np.float32)
    out = np.zeros((S, S), np.int32)
    for v in labs:
        m = (L == v).astype(np.float32)
        if f > 1:
            m = ndimage.gaussian_filter(m, .55)
            m = ndimage.zoom(m, f, order=1)[:S, :S]
        win = m > best
        out[win] = v
        best[win] = m[win]
    return out


def from_canvas(cv, scene, S, seed=0):
    from .. import formlight as fl
    A = np.asarray(cv.px, np.float32)
    I = np.asarray(cv.ids, np.int32)
    R = I.shape[0]
    P = np.asarray(cv.part, np.int32) if getattr(cv, "part", None) is not None else np.zeros_like(I)
    f = S / R
    insts = getattr(cv, "id_inst", None) or {}
    # --- backdrop planes: a graph segmentation of the background colours (sky, hills, far trees, ground...)
    bg = I == 0
    try:
        from skimage.segmentation import felzenszwalb
        seg = felzenszwalb(np.clip(A, 0, 255).astype(np.uint8), scale=R * 1.2, sigma=1.0, min_size=int(R * R / 300))
    except Exception:
        seg = np.zeros_like(I)
    key = I * 1000 + np.where(bg, seg % 997, P)
    K = _relabel_smooth(key, f, S)
    obj = K // 1000
    rgb = ndimage.zoom(A, (f, f, 1), order=1)[:S, :S]
    y0 = float(getattr(cv, "y0", R * .5)) * f
    yy = np.arange(S, dtype=np.float32)[:, None] * np.ones((1, S), np.float32)
    # --- normals + height per object (at R, then lifted)
    N = np.zeros((R, R, 3), np.float32)
    N[..., 2] = 1
    Hh = np.zeros((R, R), np.float32)
    for oid in np.unique(I):
        if oid == 0:
            continue
        ys, xs = np.nonzero(I == oid)
        if len(ys) < 6:
            continue
        a, b, c, d = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        sub = I[a:b, c:d] == oid
        it = insts.get(int(oid))
        kind = fl.kind_of(it, sub)
        kind = {"emissive": "round", "keep": "box", "flat": "box"}.get(kind, kind)
        try:
            nx, ny, nz = fl.normals(sub, kind)
        except Exception:
            continue
        reg = N[a:b, c:d]
        reg[sub] = np.stack([nx, ny, nz], -1)[sub]
        D = ndimage.distance_transform_edt(np.pad(sub, 1))[1:-1, 1:-1]
        h = np.sqrt(np.clip(D / max(D.max(), 1), 0, 1))
        if kind not in ("box", "bldg", "slab"):   # flat planes: hatching stays straight
            Hh[a:b, c:d][sub] = h[sub]
    # ground faces up (toward the sky), sky toward the viewer
    gnd = bg & (np.arange(R)[:, None] >= getattr(cv, "y0", R * .5))
    N[gnd] = (0, -.8, .6)
    normal = ndimage.zoom(N, (f, f, 1), order=1)[:S, :S]
    normal /= np.linalg.norm(normal, axis=-1, keepdims=True) + 1e-6
    height = ndimage.zoom(Hh, f, order=1)[:S, :S]
    try:
        kd, _, _ = fl._key(cv)
    except Exception:
        kd = np.array([.5, -.6, .6])
    kd = np.asarray(kd, np.float32)
    tone = lum(rgb)
    light = np.clip(normal @ kd, 0, 1).astype(np.float32)
    light = np.where(obj == 0, tone, light)
    # depth: draw order for objects (near = drawn late), lower in frame = nearer for the ground
    ids = np.unique(I)
    rank = {int(v): (i + 1) / (len(ids) + 1) for i, v in enumerate(ids)}
    dep = np.vectorize(lambda v: rank.get(int(v), 0.0), otypes=[np.float32])(obj) if len(ids) < 400 else (obj > 0) * 1.0
    gdep = np.clip((yy - y0) / max(S - y0, 1), 0, 1) * .5
    depth = np.where(obj == 0, gdep, .5 + .5 * dep).astype(np.float32)
    sky = (obj == 0) & (yy < y0)
    # focal: the subject the prompt named first
    ents = scene.get("entities") or []
    focal_c = ents[0]["concept"] if ents else None
    concept = {int(k): getattr(v, "concept", None) for k, v in insts.items()}
    fm = np.isin(obj, [k for k, c in concept.items() if c == focal_c]) if focal_c else np.zeros_like(obj, bool)
    if not fm.any():
        fm = obj == (max(concept, key=lambda k: (obj == k).sum()) if concept else -1)
    if fm.any():
        dd = ndimage.distance_transform_edt(~fm)
        focal = np.exp(-(dd / (S * .18)) ** 2).astype(np.float32)
    else:
        cy, cx = S * .55, S * .5
        xx = np.arange(S)[None, :]
        focal = np.exp(-(((yy - cy) ** 2 + (xx - cx) ** 2) / (S * .35) ** 2)).astype(np.float32)
    return {"rgb": rgb, "obj": obj, "part": K, "depth": depth, "normal": normal.astype(np.float32), "height": height,
            "light": light, "tone": tone, "focal": focal, "concept": concept, "key": kd, "sky": sky, "size": S,
            "scene": scene, "horizon": y0}


def from_pixels(px, scene, S, seed=0):
    """no ids (the still-life painter's path): regions from a graph segmentation of the colours, every region an
    object, normals from each region's silhouette"""
    A = np.asarray(px, np.float32)
    R = A.shape[0]

    class _C:
        pass
    cv = _C()
    try:
        from skimage.segmentation import felzenszwalb
        seg = felzenszwalb(np.clip(A, 0, 255).astype(np.uint8), scale=R * 1.5, sigma=1.2, min_size=int(R * R / 600))
    except Exception:
        seg = np.zeros(A.shape[:2], np.int32)
    # the biggest region touching the top edge is the backdrop
    top = np.bincount(seg[0].ravel())
    bgv = int(top.argmax())
    ids = np.where(seg == bgv, 0, seg + 1).astype(np.int32)
    cv.px, cv.ids, cv.part, cv.id_inst, cv.y0 = A, ids, None, {}, R * .55
    return from_canvas(cv, scene, S, seed)


def from_gbuf(G):
    """the gbuf lane's G-buffer (pydraw/gbuf.py) -> the dict the ink renderers read (keys as documented above)"""
    from .. import formlight as fl
    rgb = np.asarray(G.rgb, np.float32)
    obj = np.asarray(G.obj, np.int32)
    S = obj.shape[0]
    part = np.asarray(G.part, np.int64)
    layer = np.asarray(G.layer, np.int64)
    mat = np.asarray(G.mat, np.int64)
    bg = obj == 0
    # backdrop regions: what drew it (layer) x its material x a graph segmentation of its colours (hills, rug, far trees)
    try:
        from skimage.segmentation import felzenszwalb
        small = rgb[::2, ::2] if S >= 512 else rgb
        seg = felzenszwalb(np.clip(small, 0, 255).astype(np.uint8), scale=small.shape[0] * 1.2, sigma=1.0,
                           min_size=int(small.shape[0] ** 2 / 300))
        if small.shape[0] != S:
            seg = np.kron(seg, np.ones((2, 2), seg.dtype))[:S, :S]
    except Exception:
        seg = np.zeros_like(obj)
    # objects: id x part x colour segment (a red barn's wall and grey roof, a lighthouse's stripes are separate shapes
    # even when the concept drew no part ids)
    breg = G.get("region") if hasattr(G, "get") else None
    bkey = (np.asarray(breg, np.int64) % 100000) if breg is not None else seg % 1024   # gbuf's backdrop regions
    K = np.where(bg, 10 ** 9 + ((layer * 64 + mat) * 4096 + bkey % 4096),
                 (obj.astype(np.int64) * 1024 + part % 1024) * 1024 + seg % 1024)
    Gd = np.asarray(G.depth, np.float32)
    depth = np.where(bg, .5 * (1 - Gd), .5 + .5 * (1 - Gd)).astype(np.float32)
    normal = np.asarray(G.normal, np.float32)
    kd = np.asarray(G.light.get("dir", (.5, -.6, .6)), np.float32)
    kd = kd / (np.linalg.norm(kd) + 1e-6)
    light = np.clip(normal @ kd, 0, 1).astype(np.float32)
    tone = lum(rgb)
    light = np.where(bg, tone, light)
    Hh = np.zeros((S, S), np.float32)
    for oid, o in G.objects.items():
        m = obj == oid
        if m.sum() < 6:
            continue
        ys, xs = np.nonzero(m)
        a, b, c, d = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        sub = m[a:b, c:d]
        try:
            kind = fl.kind_of(o.get("inst"), sub)
        except Exception:
            kind = "round"
        if kind in ("box", "bldg", "slab", "keep", "flat"):
            continue
        D = ndimage.distance_transform_edt(np.pad(sub, 1))[1:-1, 1:-1]
        Hh[a:b, c:d][sub] = np.sqrt(np.clip(D / max(D.max(), 1), 0, 1))[sub]
    plane = np.asarray(G.plane)
    sky = bg & ((plane == 0) | (layer == 1))
    sky0 = sky
    sky = refine_sky(sky, rgb, tone)
    concept = {int(k): v.get("concept") for k, v in G.objects.items()}
    return {"rgb": rgb, "obj": obj, "part": K, "depth": depth, "normal": normal, "height": Hh, "light": light,
            "tone": tone, "focal": np.asarray(G.focal, np.float32), "concept": concept, "key": kd, "sky": sky,
            "size": S, "scene": G.scene, "horizon": float(G.horizon), "mat": mat, "sky0": sky0,
            "shadow": np.asarray(G.get("shadow", np.zeros((S, S))), np.float32),
            "marks": np.asarray(G.get("marks", np.zeros((S, S))), np.float32), "layer": layer, "G": G}


def refine_sky(sky, rgb, tone):
    """scenery the backdrop drew over the sky (a forest's trunks, a skyline) is not sky: keep only pixels near the sky's
    own colour"""
    if not sky.any():
        return sky
    lab = oklab(rgb)
    med = np.median(lab[sky], 0)
    dif = np.sqrt(((lab - med) ** 2 * np.array([1, 2, 2], np.float32)).sum(-1))
    s2 = sky & (dif < .16)          # clouds are not sky either (white shapes on it)
    return ndimage.binary_opening(s2, iterations=2)
