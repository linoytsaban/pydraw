"""Ink lines from the G-buffer (wave 15 ink lane): where an inker puts a line and how heavy it is.

Method (Saito-Takahashi edges + inking practice):
  find      silhouette = object-id boundary, drawn on the NEARER object's side (an overlap line belongs to the thing in
            front); interior = material-part / backdrop-plane boundary; crease = a sharp turn of the pseudo-normal
  trace     the 1-px edge map is thinned and walked into chains (polylines); chains split at sharp corners (an inker lifts
            the pen there) and into strokes of 25-90 px (one hand movement), each with its own slight wobble
  weight    class (silhouette 1, overlap .85, part .5, backdrop plane .45, crease .35) x size of the thing (big forms get
            heavier lines) x shadow side (a line thickens where the form turns away from the light) x lost-and-found
            (a line on a brightly lit edge thins and breaks, away from the focal point it may vanish) x focal (crisper,
            heavier at the subject) x depth (far scenery thin)
  stroke    each stroke tapers in and out (pressure), rendered as anti-aliased stamped discs into an ink coverage map
"""
import math
import numpy as np
from scipy import ndimage
from .common import noise, smoothstep

DETAIL_T = .055   # OKLab change per px (at 512) that an inker reads as a drawn edge inside an object


def edge_maps(gb):
    obj, K, depth, N = gb["obj"], gb["part"], gb["depth"], gb["normal"]
    S = obj.shape[0]
    sil = np.zeros(obj.shape, np.float32)
    inner = np.zeros(obj.shape, np.float32)
    for dy, dx in ((0, 1), (1, 0), (0, -1), (-1, 0)):
        o2 = np.roll(obj, (-dy, -dx), (0, 1))
        k2 = np.roll(K, (-dy, -dx), (0, 1))
        d2 = np.roll(depth, (-dy, -dx), (0, 1))
        diff_o = (o2 != obj) & (depth >= d2)      # the nearer side carries the silhouette
        w = np.where(o2 == 0, 1.0, .85)            # against the backdrop vs overlapping another object
        sil = np.maximum(sil, np.where(diff_o & (obj > 0), w, 0))
        # backdrop planes: horizon, hills against sky, far trees (drawn on the lower / nearer plane)
        diff_k = (k2 != K) & (o2 == obj)
        if dy or dx:
            wk = np.where(obj == 0, .45, .5)
            inner = np.maximum(inner, np.where(diff_k & (depth >= d2), wk, 0))
    # creases: the normal turns sharply inside one region (box edges, folds)
    gxn = np.zeros(obj.shape, np.float32)
    for dy, dx in ((0, 1), (1, 0)):
        n2 = np.roll(N, (-dy, -dx), (0, 1))
        k2 = np.roll(K, (-dy, -dx), (0, 1))
        cosang = (N * n2).sum(-1)
        gxn = np.maximum(gxn, np.where((k2 == K) & (obj > 0), 1 - cosang, 0))
    crease = np.where(gxn > .045 * 512 / S, .35, 0).astype(np.float32)
    # a backdrop seam hugging an object is the render's halo, not a plane: drop it
    near = ndimage.distance_transform_edt(obj == 0) <= 10.0 * S / 512
    inner = np.where((obj == 0) & near, 0, inner)
    # drawn details inside an object (eyes, windows, planks, a collar): strong colour edges of the render itself,
    # thinned to one pixel; tiny specks dropped
    from skimage.morphology import skeletonize, remove_small_objects
    from .common import oklab
    lab = oklab(ndimage.gaussian_filter(gb["rgb"], (.8 * S / 512, .8 * S / 512, 0)))
    g = np.zeros(obj.shape, np.float32)
    for c, wc in ((0, 1.0), (1, 1.6), (2, 1.6)):
        gy, gx = np.gradient(lab[..., c])
        g += (gx * gx + gy * gy) * wc * wc
    g = np.sqrt(g) * S / 512
    inside = ndimage.binary_erosion(obj > 0, iterations=max(1, int(2 * S / 512)))
    det = (g > DETAIL_T) & inside & (sil == 0)
    # small faces: at a few pixels a face's colour edges are a tangle, not features - only big skin areas get them
    if gb.get("mat") is not None:
        from ..gbuf import MAT
        skin = gb["mat"] == MAT.get("skin", -1)
        if skin.any():
            lab_s, ns = ndimage.label(skin)
            big = np.zeros(ns + 1, bool)
            big[1:] = np.asarray(ndimage.sum(skin, lab_s, np.arange(1, ns + 1))) > (S * .07) ** 2
            det &= ~(skin & ~big[lab_s])
    det = remove_small_objects(skeletonize(det), max(3, int(6 * S / 512)), connectivity=2)
    detail = np.where(det, .3, 0).astype(np.float32)
    # the backdrop (sky, setting, hills, a rug, a window frame): plane seams + strong colour edges, thinned to ONE line
    # (a thin strip of trim is one line, not two parallel ones), away from the objects' halo
    bgm = (obj == 0) & ~near
    skyk = np.where(gb["sky"], 3.0, 1.15)   # the sky's own gradient steps are not lines (clouds, sun are)
    seam = (inner > 0) & ((g > DETAIL_T * .6) | ~gb.get("sky0", gb["sky"]))   # a seam in the sky needs a real colour step
    bline = (seam | (g > DETAIL_T * skyk)) & bgm
    bline = remove_small_objects(skeletonize(bline), max(4, int(10 * S / 512)), connectivity=2)
    inner = np.where(obj == 0, 0, inner)
    inner = np.maximum(inner, np.where(bline, .55, 0).astype(np.float32))
    sil[:, -1] = sil[-1, :] = 0
    inner[:, -1] = inner[-1, :] = 0
    inner = np.maximum(inner, detail)
    if _md("md_contour"):
        inner = tonal_off(gb, inner, K)
    return sil, inner, crease


def _md(name):
    import os
    E = dict(kv.split("=") for kv in os.environ.get("PYDRAW_EXP", "").split(",") if "=" in kv)
    return E.get(name, "0") != "0"


def _md_v(name, d):
    import os
    E = dict(kv.split("=") for kv in os.environ.get("PYDRAW_EXP", "").split(",") if "=" in kv)
    try:
        return float(E.get(name, d))
    except ValueError:
        return d


def tonal_off(gb, inner, K):
    """(wave 19 media, knob md_contour; R17, media.md X1) contours are for form edges only. An inker draws silhouettes,
    occlusions and creases, never a line round an edge that exists only in the albedo or the light: snow on rock, a
    highlight, a cast shadow, a reflection in water (1905 Elements of Pen-and-Ink Rendering: "the pen is used simply to
    express masses of light and shade"). Silhouettes (object-id edges) are never touched; this only clears the interior /
    backdrop line map of:
      caps        a SMALL backdrop region (< 3% of the frame) lighter than the same-layer, same-material region around it
                  (a snowcap on a mountain is its own gbuf region): its border with that parent goes; its border with the
                  sky (a silhouette) stays
      water       colour edges inside water / ice (reflections, glitter, ripples): only the shoreline (a material or
                  layer change) keeps its line
      shadows     a line that runs along the cast-shadow map's edge with no material / layer change under it
      highlights  inside an object, the border of a small bright patch (the object's top 8% of tone, < 12% of it)"""
    from ..gbuf import MAT
    obj, mat, layer, tone = gb["obj"], gb["mat"], gb["layer"], gb["tone"]
    S = obj.shape[0]
    bg = obj == 0
    keep = np.ones(obj.shape, bool)
    r2 = max(1, int(round(2 * S / 512)))
    # material / layer change within 1 px: the backdrop's real plane seams
    ml = mat.astype(np.int64) * 64 + layer
    mchg = np.zeros(obj.shape, bool)
    for dy, dx in ((0, 1), (1, 0), (0, -1), (-1, 0)):
        mchg |= np.roll(ml, (dy, dx), (0, 1)) != ml
    mchg = ndimage.binary_dilation(mchg, iterations=r2 + 2)   # a seam line may sit 2-3 px off the material edge
    sky = ndimage.binary_dilation(gb["sky0"] | gb["sky"], iterations=r2 + 1)
    # caps
    Kb = np.where(bg, K, -1)
    u, inv, cnt = np.unique(Kb, return_inverse=True, return_counts=True)
    inv = inv.reshape(obj.shape)
    tsum = np.bincount(inv.ravel(), weights=tone.ravel(), minlength=len(u))
    tmean = tsum / np.maximum(cnt, 1)
    small = (cnt < .03 * S * S) & (u >= 0)
    capm = np.zeros(obj.shape, bool)
    boxes = ndimage.find_objects(inv + 1)
    pad = r2 + 2
    for j in np.nonzero(small & (cnt > 6))[0]:
        if j >= len(boxes) or boxes[j] is None:
            continue
        ys, xs = boxes[j]
        sl = (slice(max(0, ys.start - pad), ys.stop + pad), slice(max(0, xs.start - pad), xs.stop + pad))
        m = inv[sl] == j
        ring0 = ndimage.binary_dilation(m, iterations=r2 + 1) & ~m & ~sky[sl]
        ring = ring0 & bg[sl] & (ml[sl] == np.bincount(ml[sl][m].ravel()).argmax())
        if ring.sum() < 4 or ring.sum() < .75 * ring0.sum():
            continue   # enclosed by its parent (sky aside): a cap; a shore strip between water and grass is a plane
        if tmean[j] - float(tone[sl][ring].mean()) > .06:
            capm[sl] |= ndimage.binary_dilation(m, iterations=r2) & ~ndimage.binary_erosion(m, iterations=r2)
    keep &= ~(capm & ~sky)
    # water: reflections are tone
    wat = bg & np.isin(mat, [MAT["water"], MAT["ice"]])
    # a seam between two BIG backdrop regions inside the water material is a shore (gbuf paints a beach strip as water)
    bigr = (cnt >= .01 * S * S)[inv] & bg
    kbig = np.zeros(obj.shape, bool)
    for dy, dx in ((0, 1), (1, 0), (0, -1), (-1, 0)):
        kbig |= (np.roll(inv, (dy, dx), (0, 1)) != inv) & bigr & np.roll(bigr, (dy, dx), (0, 1))
    kbig = ndimage.binary_dilation(kbig, iterations=r2 + 5)
    keep &= ~(wat & ~mchg & ~kbig)
    # cast-shadow edges
    sh = gb.get("shadow")
    if sh is not None and np.ptp(sh) > 0:
        gy, gx = np.gradient(ndimage.gaussian_filter(sh.astype(np.float32), .7))
        she = np.hypot(gx, gy) > .12
        oid_chg = np.zeros(obj.shape, bool)
        for dy, dx in ((0, 1), (1, 0), (0, -1), (-1, 0)):
            oid_chg |= np.roll(obj, (dy, dx), (0, 1)) != obj
        keep &= ~(ndimage.binary_dilation(she, iterations=r2) & ~mchg & ~ndimage.binary_dilation(oid_chg, iterations=r2))
    # highlights inside objects
    hl = np.zeros(obj.shape, bool)
    oboxes = ndimage.find_objects(obj)
    for oid in np.unique(obj):
        if oid == 0 or oid - 1 >= len(oboxes) or oboxes[oid - 1] is None:
            continue
        ys, xs = oboxes[oid - 1]
        sl = (slice(max(0, ys.start - pad), ys.stop + pad), slice(max(0, xs.start - pad), xs.stop + pad))
        m = obj[sl] == oid
        n = int(m.sum())
        if n < 60:
            continue
        tl = tone[sl]
        t = tl[m]
        thr = np.quantile(t, .92)
        b = m & (tl >= thr) & (tl > np.median(t) + .12)
        if 0 < b.sum() < .12 * n:
            hl[sl] |= ndimage.binary_dilation(b, iterations=r2) & ~ndimage.binary_erosion(b, iterations=1) & m
    keep &= ~hl
    return np.where(keep, inner, 0).astype(np.float32)


def _chains(mask):
    """walk a thinned edge mask into pixel chains (lists of (y, x))"""
    from skimage.morphology import skeletonize
    sk = skeletonize(mask)
    ys, xs = np.nonzero(sk)
    pts = set(zip(ys.tolist(), xs.tolist()))
    nb8 = ((-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1))

    def nbrs(p):
        y, x = p
        return [(y + a, x + b) for a, b in nb8 if (y + a, x + b) in pts]
    deg = {p: len(nbrs(p)) for p in pts}
    seen = set()
    chains = []

    def walk(start):
        ch = [start]
        seen.add(start)
        cur = start
        while True:
            nx_ = [q for q in nbrs(cur) if q not in seen]
            if not nx_:
                break
            # prefer the straightest continuation
            if len(ch) >= 2:
                vy, vx = cur[0] - ch[-2][0], cur[1] - ch[-2][1]
                nx_.sort(key=lambda q: -((q[0] - cur[0]) * vy + (q[1] - cur[1]) * vx))
            q = nx_[0]
            seen.add(q)
            ch.append(q)
            cur = q
            if deg[q] > 2:
                break
        return ch
    for p in sorted(pts):
        if deg[p] != 2 and p not in seen:
            for _ in range(8):
                if all(q in seen for q in nbrs(p)) and p in seen:
                    break
                ch = walk(p)
                if len(ch) > 1:
                    chains.append(ch)
                seen.add(p)
                if not [q for q in nbrs(p) if q not in seen]:
                    break
    for p in sorted(pts):   # closed loops
        if p not in seen:
            ch = walk(p)
            if len(ch) > 1:
                ch.append(ch[0])
                chains.append(ch)
    return chains


def _split(P, rng, S, smin=25, smax=90):
    """split a smoothed polyline at sharp corners and into hand-length strokes (slight overlap)"""
    n = len(P)
    if n < 3:
        return [P]
    d = np.diff(P, axis=0)
    ang = np.arctan2(d[:, 0], d[:, 1])
    turn = np.abs((np.diff(ang) + np.pi) % (2 * np.pi) - np.pi)
    cuts = [0]
    seg_len = 0
    lim = rng.uniform(smin, smax) * S / 512
    for i in range(1, n - 1):
        seg_len += 1
        # a corner: the turn over a few samples is sharp
        tw = turn[max(0, i - 3):i + 2].sum() if i - 1 < len(turn) else 0
        if (tw > 1.25 and seg_len > 4) or seg_len > lim:
            cuts.append(i)
            seg_len = 0
            lim = rng.uniform(smin, smax) * S / 512
    cuts.append(n - 1)
    out = []
    for a, b in zip(cuts[:-1], cuts[1:]):
        a2 = max(0, a - 1)
        if b - a2 >= 2:
            out.append(P[a2:b + 1])
    return out


def stamp(cov, pts, radii):
    """anti-aliased round-nib stamps: coverage = max over discs of clip(r - dist + .5, 0, 1)"""
    H, W = cov.shape
    for (y, x), r in zip(pts, radii):
        if r < .12:
            continue
        R = int(math.ceil(r + 1))
        yi, xi = int(round(y)), int(round(x))
        a, b, c, d = max(0, yi - R), min(H, yi + R + 1), max(0, xi - R), min(W, xi + R + 1)
        if a >= b or c >= d:
            continue
        gy = np.arange(a, b, dtype=np.float32)[:, None] - y
        gx = np.arange(c, d, dtype=np.float32)[None, :] - x
        dist = np.sqrt(gy * gy + gx * gx)
        rr = max(r, .5)
        v = np.clip(rr - dist + .5, 0, 1) * min(1.0, r / .5)
        np.maximum(cov[a:b, c:d], v, out=cov[a:b, c:d])
    return cov


def ink_lines(gb, seed=0, weight=1.0, lost=1.0, wobble=1.0, classes=(1, 1, 1), min_len=4, smin=25, smax=90,
              light_side=True):
    """ink coverage map (SxS float32 0..1) of the drawing's lines, and the per-pixel line weight map used"""
    S = gb["obj"].shape[0]
    rng = np.random.default_rng(seed + 11)
    sil, inner, crease = edge_maps(gb)
    sil *= classes[0]
    inner *= classes[1]
    crease *= classes[2]
    Wt = np.maximum(np.maximum(sil, inner), crease)
    # size of the thing: big forms get heavier lines (the silhouette of a horse vs a pebble)
    obj = gb["obj"]
    cnt = np.bincount(obj.ravel())
    area = cnt[obj] / float(S * S)
    sizef = np.clip((area ** .25) * 2.2, .55, 1.25)
    sizef = np.where(obj == 0, .8, sizef)
    # shadow side: the line thickens where the form turns from the light (classic inking)
    shade = 1 - np.clip(gb["normal"] @ gb["key"], 0, 1)
    sidef = (.8 + .55 * shade) if light_side else 1.0
    focal = gb["focal"]
    depthf = np.where(obj == 0, .55 + .5 * gb["depth"], 1.0)
    wmap = Wt * sizef * sidef * (.78 + .45 * focal) * depthf
    # lost edges: a silhouette on a brightly lit, out-of-focus edge thins and may break
    lit = gb["tone"]
    lostf = 1 - lost * smoothstep(.78, .96, lit) * (1 - focal) * .75
    wmap = wmap * lostf
    mask = Wt > 0
    chains = _chains(mask)
    base = 1.55 * S / 512 * weight
    cov = np.zeros((S, S), np.float32)
    wob = noise(S, S, seed + 13, 40 * S / 512, 2) * 1.1 * wobble * S / 512
    allp, allr = [], []
    for ch in chains:
        if len(ch) < min_len:
            continue
        P = np.asarray(ch, np.float32)
        closed = len(ch) > 3 and ch[0] == ch[-1]
        sig = 1.4 * S / 512
        P = np.stack([ndimage.gaussian_filter1d(P[:, 0], sig, mode="wrap" if closed else "nearest"),
                      ndimage.gaussian_filter1d(P[:, 1], sig, mode="wrap" if closed else "nearest")], -1)
        for st in _split(P, rng, S, smin, smax):
            # resample at half-pixel spacing
            seg = np.sqrt((np.diff(st, axis=0) ** 2).sum(-1))
            L = seg.sum()
            if L < 1.5:
                continue
            s = np.concatenate([[0], np.cumsum(seg)])
            m = max(2, int(L * 2))
            t = np.linspace(0, L, m)
            y = np.interp(t, s, st[:, 0])
            x = np.interp(t, s, st[:, 1])
            # wobble: a slight perpendicular drift (the hand), plus each stroke's own pressure
            dy, dx = np.gradient(y), np.gradient(x)
            nrm = np.hypot(dy, dx) + 1e-6
            yi = np.clip(y.astype(int), 0, S - 1)
            xi = np.clip(x.astype(int), 0, S - 1)
            off = wob[yi, xi]
            y2, x2 = y + dx / nrm * off * .35, x - dy / nrm * off * .35
            w = wmap[yi, xi]
            # local max of weight nearby: the edge pixel may sit one off the weighted side
            w = ndimage.maximum_filter1d(w, 5)
            T = min(L * .38, 14 * S / 512)
            env = np.clip(np.minimum(t, L - t) / max(T, 1e-3), 0, 1) ** .6
            press = rng.uniform(.85, 1.12)
            r = base * w * (.25 + .75 * env) * press
            # broken lines where the weight collapsed (lost edges): keep them thin, drop dots
            r = np.where(w < .18, 0, r)
            allp.append(np.stack([y2, x2], -1))
            allr.append(r)
    if allp:
        stamp(cov, np.concatenate(allp), np.concatenate(allr))
    return cov, wmap


def field_lines(gb, seed=0, weight=1.0, lost=1.0, wobble=1.0, classes=(1, 1, 1), light_side=True, pressure=.3,
                hier=False):
    """the same weighted lines rendered as a distance field (robust, no chain fragments): every edge pixel carries a
    radius smoothed ALONG the edge (pressure changes slowly within a stroke); a pixel is inked when it lies within the
    radius of its nearest edge pixel. Lost edges fade to nothing and so taper by themselves."""
    S = gb["obj"].shape[0]
    sc = S / 512
    sil, inner, crease = edge_maps(gb)
    Wt = np.maximum(np.maximum(sil * classes[0], inner * classes[1]), crease * classes[2])
    obj = gb["obj"]
    cnt = np.bincount(obj.ravel())
    area = cnt[obj] / float(S * S)
    sizef = np.where(obj == 0, .8, np.clip((area ** .25) * 2.2, .55, 1.25))
    shade = 1 - np.clip(gb["normal"] @ gb["key"], 0, 1)
    sidef = (.75 + .6 * shade) if light_side else 1.0
    focal = gb["focal"]
    depthf = np.where(obj == 0, .75 + .5 * gb["depth"], 1.0)
    lostf = 1 - lost * smoothstep(.8, .97, gb["tone"]) * (1 - focal) * .8
    press = 1 + pressure * 2 * noise(S, S, seed + 17, 28 * sc, 2)
    wmap = Wt * sizef * sidef * (.78 + .45 * focal) * depthf * lostf * press
    if hier:
        # (wave 19 media, md_pen; R18 pen, media.md P2, copy_graphic P6-P7) a weight hierarchy: silhouettes of things
        # 2-4x the interior / backdrop lines (Booth p90 3.0 px vs our lake_pen 1.0), heaviest on the shadow side; the
        # interior and backdrop lines thin to hatch weight
        thing = (sil > 0) & (obj > 0)
        wmap = np.where(thing, wmap * float(_md_v("md_penk", 2.2)) * (.7 + .6 * shade), wmap * .8)
    E = Wt > 0
    if not E.any():
        return np.zeros((S, S), np.float32), wmap
    # smooth the weight along the edge: normalized convolution restricted to edge pixels
    sg = 2.5 * sc
    num = ndimage.gaussian_filter(np.where(E, wmap, 0).astype(np.float32), sg)
    den = ndimage.gaussian_filter(E.astype(np.float32), sg)
    ws = np.where(E, num / np.maximum(den, 1e-4), 0)
    r = 1.55 * sc * weight * ws
    # tapered stroke ends: near a free end of an edge (a line that stops, not one that closes) the pen lifts
    from skimage.morphology import skeletonize
    sk = skeletonize(E)
    nb = ndimage.convolve(sk.astype(np.int32), np.ones((3, 3), np.int32), mode="constant") - sk
    ends = sk & (nb == 1)
    if ends.any():
        de = ndimage.distance_transform_edt(~ends)
        r = r * np.clip(.25 + .75 * de / (9 * sc), .25, 1)
    r = np.where(r < .26 * sc, 0, r)           # lost: the line stops
    # wobble: shift the field a little (the hand)
    d, (iy, ix) = ndimage.distance_transform_edt(~(E & (r > 0)), return_indices=True)
    if wobble:
        wob = noise(S, S, seed + 13, 36 * sc, 2) * 1.2 * wobble * sc
        d = d + wob * .4
    R = r[iy, ix]
    cov = np.clip(R - d + .5, 0, 1) * np.clip(R / .5, 0, 1)
    return cov.astype(np.float32), wmap
