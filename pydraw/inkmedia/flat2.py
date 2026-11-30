"""Flat vector illustration the way the flat-design guides build it (wave 16 plan lane; illustration.md rule 13).

clip-studio 7258: break everything into basic shapes; the silhouette reads the action; start from 2-3 key colours and add
contrast; unify with a Color-mode overlay at 30-40% (warm or cool); shadows are ONE Multiply layer in a cool colour;
stylize the background props too. In code:
  shapes    every region (object part / backdrop region) is a flat shape with rounded, simplified edges (blurred one-hot
            argmax at a size that removes stair steps and specks but keeps eyes and windows)
  palette   ~5 hue families: k-means on the shapes' OKLab a/b (area weighted, neutrals apart), each shape's colour moved
            70% to its family; its value quantised to a few steps (values carry the read; similar neighbours merge -
            no ground bands)
  shadow    one Multiply shape per object from the thresholded light (the turned-away third), in one cool colour, plus
            the cast / contact shadow on the ground with the same Multiply colour (objects stand, never float)
  overlay   a Color-mode tint toward warm (day, sunset) or cool (night) at ~30%: hue and chroma pulled, lightness kept
  detail    drawn marks on objects (eyes, windows, doors) as small dark shapes of their own colour; no black outline
Knob (PYDRAW_EXP): flat2 (on via plan16=1), flat2_k (5), flat2_tint (.3).
"""
import numpy as np
from scipy import ndimage

from .common import oklab, from_oklab, noise
from .ink import regions, soft_regions, _rank, _skin, _kmeans
from .lines import field_lines


def render_flat2(gb, seed=0, knobs=None):
    k = knobs or {}
    S = gb["obj"].shape[0]
    sc = S / 512
    obj = gb["obj"]
    if k.get("flat2_obj", "1") != "0":
        gb = dict(gb)
        gb["part"] = _object_shapes(gb, seed)
    inv, n, col, isobj, cnt = regions(gb, min_frac=float(k.get("flat_min", .00008)))
    inv = soft_regions(inv, S, 2.2 * sc, seed)               # rounded, simplified shapes
    lab = oklab(col)
    # -- palette: ~5 hue families (neutrals stay neutral), values in steps
    C = np.hypot(lab[:, 1], lab[:, 2])
    chrom = C > .035
    K = int(float(k.get("flat2_k", 5)))
    lab2 = lab.copy()
    if chrom.sum() >= 2:
        X = lab[chrom][:, 1:]
        foc = np.nan_to_num(np.asarray(ndimage.mean(gb["focal"], inv, np.arange(n))))[chrom]
        w = cnt[chrom].astype(np.float64) * (1 + 6 * foc) * C[chrom]    # the subject's colours make their own family
        # weighted k-means by repeating heavy shapes (cheap: sample rows by weight)
        rng = np.random.default_rng(seed + 3)
        w = np.nan_to_num(w) + 1e-9
        idx = rng.choice(len(X), size=min(4000, 40 * len(X)), p=w / w.sum())
        cen, _ = _kmeans(X[idx].astype(np.float32), min(K, len(X)), seed=seed)
        d = ((X[:, None, :] - cen[None]) ** 2).sum(-1)
        fam = cen[d.argmin(1)]
        # a shape joins its family only when it really is of that hue (within ~40 deg) and coloured enough: a white
        # beard is not pulled to the skin's family, a yellow coat not to the sand's
        hx, hf = np.arctan2(X[:, 1], X[:, 0]), np.arctan2(fam[:, 1], fam[:, 0])
        near = (np.abs(np.angle(np.exp(1j * (hx - hf)))) < np.deg2rad(40)) & (C[chrom] > .06)
        pull = np.where(near, .45, 0.0)[:, None]
        lab2[chrom, 1:] = (1 - pull) * X + pull * fam
    else:
        cen = np.zeros((0, 2), np.float32)
    lab2[~chrom, 1:] *= .5
    steps = 9.0
    lab2[:, 0] = np.round(lab[:, 0] * steps) / steps * .7 + lab[:, 0] * .3
    # a value step between each object and what is right behind it (the silhouette must read)
    reg_obj = np.asarray(ndimage.maximum(obj, inv, np.arange(n))).astype(np.int64)
    for oid in np.unique(obj):
        if oid == 0:
            continue
        m = obj == oid
        if m.sum() < 30:
            continue
        ring = ndimage.binary_dilation(m, iterations=max(2, int(6 * sc))) & ~m & (obj == 0)
        if ring.sum() < 10:
            continue
        Lo = float(np.median(lab2[inv[m], 0]))
        Lb = float(np.median(lab2[inv[ring], 0]))
        if abs(Lo - Lb) < .1:
            sel = (reg_obj == oid) & isobj
            lab2[sel, 0] = np.clip(lab2[sel, 0] + (.1 - abs(Lo - Lb)) * (1 if Lo >= Lb and Lb < .85 else -1), .05, .97)
    # -- Color-mode overlay: one warm or cool tint unifies the palette (lightness kept)
    G = gb.get("G")
    t = ((G.get("light") or {}).get("time") if G is not None else None) or "day"
    tint_h = np.deg2rad(255 if t in ("night", "midnight") else 60)
    a_t = float(k.get("flat2_tint", .18))
    Ct = np.hypot(lab2[:, 1], lab2[:, 2])
    tint = np.stack([np.cos(tint_h) * np.maximum(Ct, .04), np.sin(tint_h) * np.maximum(Ct, .04)], 1)
    lab2[:, 1:] = lab2[:, 1:] * (1 - a_t * .5) + tint * a_t * .5
    base = from_oklab(lab2)
    out = base[inv]
    # -- the sky: two flat bands (a lighter one toward the horizon), as a flat illustrator cuts it
    sky = gb["sky"]
    if sky.any():
        hz = gb.get("horizon", S * .5)
        yy = np.arange(S, dtype=np.float32)[:, None] * np.ones((1, S), np.float32)
        sl = oklab(np.median(gb["rgb"][sky & (yy < hz * .5)], 0)[None]) if (sky & (yy < hz * .5)).any() else oklab(np.median(gb["rgb"][sky], 0)[None])
        top = from_oklab(sl)[0]
        sl2 = sl.copy()
        sl2[0, 0] = min(.97, sl2[0, 0] + .07)
        sl2[0, 1:] *= .8
        low = from_oklab(sl2)[0]
        band = yy > hz * .6
        out = np.where((sky & band)[..., None], low, np.where(sky[..., None], top, out))
    # -- one Multiply shadow per object, in one cool colour; the same Multiply on cast / contact shadows
    mul = np.array([.7, .74, .9], np.float32) if t not in ("sunset", "dusk", "sunrise", "dawn") else np.array([.72, .66, .86], np.float32)
    rank = _rank(gb)
    sh = ndimage.gaussian_filter(((rank < np.where(_skin(gb), .18, .36)) & (obj > 0)).astype(np.float32), 3.2 * sc) > .5
    sh &= obj > 0
    shd = gb.get("shadow")
    cs = np.zeros_like(sh)
    if shd is not None:
        cs = (ndimage.gaussian_filter((shd > .1).astype(np.float32) * (obj == 0), 2.0 * sc) > .45) & ~gb["sky"]
    M = (sh | cs).astype(np.float32)
    out = out * (1 - M[..., None]) + out * mul * M[..., None]
    # a small light shape on the lit top of each object (one tint lighter, not a gradient)
    lt = (ndimage.gaussian_filter(((rank > .88) & (obj > 0)).astype(np.float32), 2.5 * sc) > .55) & (obj > 0)
    out = np.where(lt[..., None], np.clip(out * 1.08 + 6, 0, 255), out)
    # -- detail marks on objects as small dark shapes of their own colour (faces, windows, doors)
    marks, _ = field_lines(gb, seed, weight=.62, lost=0, wobble=0, pressure=0, classes=(0, 1, 0), light_side=False)
    marks = marks * (obj > 0) * np.clip(.45 + .8 * gb["focal"], 0, 1)
    # on skin only the strong marks (eyes, brows, mouth): a flat face is a few shapes, not a drawing (critic8: i3 busier)
    marks = np.where(_skin(gb), np.where(marks > .55, marks, 0), marks)
    if "mat" in gb:   # flat design does not draw every brick: material courses / grain stay as the flat fill
        from ..gbuf import MAT
        marks = marks * ~np.isin(gb["mat"], [MAT[n] for n in ("stone", "brick", "rock", "bark", "wood", "straw")])
    dark_m = from_oklab(np.c_[lab2[:, 0] * .45, lab2[:, 1:] * 1.1])[inv]
    out = out * (1 - marks[..., None]) + dark_m * marks[..., None]
    # small lit things (lit windows at night, lamps, a catchlight) keep their light: a flat illustrator cuts them as
    # their own bright shapes (critic8 17:34: i87 lit windows lost)
    tone = gb["tone"]
    spark = (tone - ndimage.gaussian_filter(tone, 5 * sc)) > .14
    spark &= ndimage.binary_opening(spark) | (ndimage.uniform_filter(spark.astype(np.float32), int(9 * sc) | 1) > .2)
    if spark.any():
        sc_col = np.asarray(gb["rgb"], np.float32)
        out = np.where(spark[..., None], np.maximum(out, sc_col), out)
    # a whisper of print grain (vector prints are clean: very low)
    g = noise(S, S, seed + 81, 1.2 * sc, 1) * 3
    return np.clip(out + g[..., None], 0, 255)


def _object_shapes(gb, seed=0, maxk=5):
    """flat shapes inside each object from its DRAWN colour (G.albedo, before light): a few colour clusters per object,
    cleaned with a majority filter so fur strands / brush texture do not cut the object into slivers (break everything
    into basic shapes). Backdrop keys stay as they were."""
    G = gb.get("G")
    K = np.asarray(gb["part"], np.int64).copy()
    if G is None or "albedo" not in G:
        return K
    obj = gb["obj"]
    S = obj.shape[0]
    sc = S / 512
    alb = np.stack([ndimage.gaussian_filter(np.asarray(G["albedo"], np.float32)[..., c], 1.2 * sc) for c in range(3)], -1)
    lab = oklab(alb)
    part = np.asarray(G["part"], np.int64)
    op = obj.astype(np.int64) * 4096 + (part % 4096)
    units = [(op == opk, opk // 4096, opk) for opk in np.unique(op[obj > 0])]
    if "mat" in gb:   # a lake / sea: its reflections are shapes too (critic8 17:34: lakes became one slab)
        from ..gbuf import MAT
        wat = (obj == 0) & (np.asarray(gb["mat"]) == MAT["water"])
        if wat.sum() > 200:
            units.append((wat, 900000, 900000 * 4096 + 1))
    for m, oid, opk in units:      # each part of each object on its own (a beard never joins the hat)
        if m.sum() < 40:
            K[m] = (oid * 1024 + opk % 1024) * 1024
            continue
        X = lab[m]
        cen = _kmeans_fp(X[:: max(1, len(X) // 3000)].astype(np.float32), maxk)
        # merge clusters closer than a just-noticeable step for a flat palette
        keep = []
        for c in cen:
            if all(np.sqrt(((c - q) ** 2).sum()) > .04 for q in keep):
                keep.append(c)
        cen = np.array(keep, np.float32)
        lbl = ((X[:, None, :] - cen[None]) ** 2).sum(-1).argmin(1)
        # clusters under 3 % of the object that are not compact features are texture (fur strands, brush marks):
        # they join the nearest big cluster
        fr = np.bincount(lbl, minlength=len(cen)) / len(lbl)
        big = fr >= .03
        idx_m = np.nonzero(m)
        for j in np.nonzero(~big)[0]:      # a compact small cluster is a feature (a beard, an eye patch): keep it
            mj = np.zeros(obj.shape, bool)
            mj[idx_m[0][lbl == j], idx_m[1][lbl == j]] = True
            lj, nj = ndimage.label(mj)
            if nj and np.bincount(lj.ravel())[1:].max() > .6 * mj.sum() and mj.sum() > 30 * sc * sc:
                # ... and a solid shape, not a thin network (mortar lines, fur strands, wood grain)
                if ndimage.distance_transform_edt(mj).max() >= 2.5 * sc:
                    big[j] = True
        # any cluster that is only a thin network (mortar, grain, strands) is texture, whatever its size
        for j in np.nonzero(big)[0]:
            if j == fr.argmax():
                continue
            mj = np.zeros(obj.shape, bool)
            mj[idx_m[0][lbl == j], idx_m[1][lbl == j]] = True
            if ndimage.distance_transform_edt(ndimage.binary_opening(mj)).max() < 2.0 * sc:
                big[j] = False
        if big.any() and not big.all():
            cb = cen[big]
            remap = np.where(big, np.arange(len(cen)), np.nonzero(big)[0][((cen[:, None] - cb[None]) ** 2).sum(-1).argmin(1)])
            lbl = remap[lbl]
        L = np.full(obj.shape, -1, np.int64)
        L[m] = lbl
        # majority filter (mode in a window) via one-hot blur
        best = np.full(obj.shape, -1.0, np.float32)
        out = L.copy()
        for j in range(len(cen)):
            f = ndimage.uniform_filter((L == j).astype(np.float32), size=max(3, int(7 * sc)) | 1)
            w = (f > best) & m
            out[w] = j
            best[w] = f[w]
        # face / eye parts keep their own shapes (features must survive)
        K[m] = (oid * 1024 + opk % 1024) * 1024 + out[m] + 1
    return K


def _kmeans_fp(X, k, iters=12):
    """k-means with farthest-point seeding: a small distinct colour (a yellow cushion on a grey sofa) gets its own centre"""
    C = [X[np.argmin(((X - X.mean(0)) ** 2).sum(1))]]
    for _ in range(1, min(k, len(X))):
        d = np.min(((X[:, None] - np.array(C)[None]) ** 2).sum(-1), 1)
        # the farthest colour that is a real colour (>= 1.5 % of the pixels near it), not an outlier pixel
        order = np.argsort(-d)
        pick = None
        for i in order[:: max(1, len(order) // 400)]:
            if d[i] < .04 ** 2:
                break
            if (((X - X[i]) ** 2).sum(1) < .045 ** 2).mean() >= .015:
                pick = i
                break
        if pick is None:
            break
        C.append(X[pick])
    C = np.array(C, np.float32)
    for _ in range(iters):
        a = ((X[:, None] - C[None]) ** 2).sum(-1).argmin(1)
        for j in range(len(C)):
            if (a == j).any():
                C[j] = X[a == j].mean(0)
    return C
