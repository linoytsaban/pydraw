"""figcritic metrics: Tier 2 (reference-free style statistics) and Tier 1 (copy bench against one reference).

Built from the four out/copy17/*/code/measure.py scripts (wave 17 master-copy studies) with their blind spots fixed:
  * width-aware false ink: lines are found with a black top-hat (dark marks NARROWER than ~2 % of the head), so a drawn
    contour where the reference only has a tone step counts as false ink (anime/ink measure.py used a plain threshold),
    and false ink is weighted by the stroke's width;
  * feature windows (eyes, nose, mouth) are scored on their own and reported next to the global numbers, never averaged
    into an area-weighted mean (painted measure.py had one face box);
  * a missing core landmark (either eye, the mouth) is an automatic FAIL of the image, not a skipped term (anime
    measure.py silently dropped missing landmarks from the mean).
Everything is measured on the crop scaled to a fixed head size (HEAD_PX from crown to chin) so references at any
resolution and renders at any size share one scale; pixel art is first reduced to its native grid for the pixel stats.
"""
import numpy as np
from scipy import ndimage as ndi
from .imgio import lab, lum, resize, native, figure_mask, border_bg
from . import landmarks as LM

HEAD_PX = 256          # crown -> chin after normalisation


# ---------------------------------------------------------------- regions from landmarks
def regions(shape, lm):
    """boolean masks: face (ellipse through the cheek points, hairline to chin), hair (head box above / beside the face
    minus face), eye_a / eye_b / nose / mouth windows, and the lit / shadow halves of the face. None if core missing."""
    h, w = shape
    if any(lm.get(k) is None for k in LM.CORE):
        return None
    ea, eb, mo = np.array(lm["eye_a"]), np.array(lm["eye_b"]), np.array(lm["mouth"])
    iod = float(np.linalg.norm(eb - ea))
    em = (ea + eb) / 2
    chin = np.array(lm["chin"]) if lm.get("chin") else mo + (mo - em) * .55
    crown = np.array(lm["crown"]) if lm.get("crown") else em - (chin - em) * 1.05
    fa = np.array(lm["face_a"]) if lm.get("face_a") else np.array([ea[0] - .55 * iod, em[1] + .4 * iod])
    fb = np.array(lm["face_b"]) if lm.get("face_b") else np.array([eb[0] + .55 * iod, em[1] + .4 * iod])
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    cx = (fa[0] + fb[0]) / 2
    ax = max((fb[0] - fa[0]) / 2, .4 * iod)
    top = em[1] - .75 * (chin[1] - em[1])          # hairline estimate (eyes ~ halfway hairline -> chin in most canons)
    cy = (top + chin[1]) / 2
    by = max((chin[1] - top) / 2, iod * .5)
    face = ((xx - cx) / ax) ** 2 + ((yy - cy) / by) ** 2 <= 1.0
    head_w = max(ax * 2.6, iod * 2.5)
    box = (yy >= crown[1]) & (yy <= em[1] + .3 * (chin[1] - em[1])) & (np.abs(xx - cx) <= head_w / 2)
    R = {"face": face, "head_box": box}

    def win(p, sx, sy):
        return (np.abs(xx - p[0]) <= sx / 2) & (np.abs(yy - p[1]) <= sy / 2)
    R["eye_a"], R["eye_b"] = win(ea, .62 * iod, .42 * iod), win(eb, .62 * iod, .42 * iod)
    R["mouth"] = win(mo, .8 * iod, .38 * iod)
    nose = np.array(lm["nose"]) if lm.get("nose") else em + (mo - em) * .62
    R["nose"] = win(nose, .5 * iod, .45 * iod)
    feat = R["eye_a"] | R["eye_b"] | R["mouth"] | R["nose"]
    R["features"] = feat
    # skin = the INNER face (cheeks, under-eye, nose sides, upper lip): an ellipse between the eyes and the mouth, minus
    # the feature windows. Kept off the face contour so hair, beard edges and ground never set the face's value.
    mcy = (em[1] + mo[1]) / 2
    inner = ((xx - cx) / (.85 * iod)) ** 2 + ((yy - mcy) / max(.85 * (mo[1] - em[1]), .3 * iod)) ** 2 <= 1.0
    R["skin"] = inner & face & ~feat
    R["left_half"] = R["skin"] & (xx < cx)
    R["right_half"] = R["skin"] & (xx >= cx)
    R["geom"] = dict(iod=iod, cx=float(cx), face_w=float(fb[0] - fa[0]), head_h=float(chin[1] - crown[1]),
                     eye_y=float(em[1]), chin_y=float(chin[1]), crown_y=float(crown[1]))
    return R


def normalise(rgb, lm, alpha=None):
    """scale the image so crown->chin = HEAD_PX (eye-chin based if crown is missing); returns rgb, lm, alpha, scale"""
    if lm.get("chin") and lm.get("crown"):
        hh = lm["chin"][1] - lm["crown"][1]
    elif lm.get("eye_a") and lm.get("mouth"):
        hh = 2.6 * (lm["mouth"][1] - lm["eye_a"][1])
    else:
        hh = rgb.shape[0] * .6
    s = HEAD_PX / max(hh, 8.0)
    s = min(s, 1024.0 / max(rgb.shape[:2]))
    out = resize(rgb, scale=s, nearest=False)
    lm2 = {k: (None if v is None else [v[0] * s, v[1] * s]) for k, v in lm.items()}
    a2 = None
    if alpha is not None:
        a2 = resize(np.repeat(alpha[..., None].astype(np.float32), 3, -1), scale=s, nearest=True)[..., 0]
    return out, lm2, a2, s


# ---------------------------------------------------------------- low-level measures
def ink_map(L):
    """darkness normalised by the image's own paper (p95) and ink (p1) levels, 0..1 (ink measure.py)"""
    paper, ink = np.percentile(L, 95), min(np.percentile(L, 1), 35.0)
    return np.clip((paper - L) / max(paper - ink, 1e-3), 0, 1)


def line_mask(L, scale_px):
    """WIDTH-AWARE line detector: black top-hat with a window of ~scale_px, so only dark marks narrower than the window
    count as lines (a tone step does not)."""
    r = max(1, int(scale_px))
    th = ndi.grey_closing(L, size=(2 * r + 1, 2 * r + 1)) - L
    return th > max(12.0, float(np.percentile(th, 90)) * .5)


def stroke_width(mask):
    from skimage.morphology import skeletonize
    if mask.sum() < 20:
        return 0.0
    sk = skeletonize(mask)
    return float(2 * ndi.distance_transform_edt(mask)[sk].mean()) if sk.any() else 0.0


def otsu(x):
    h, e = np.histogram(x, 128)
    c = (e[:-1] + e[1:]) / 2
    w0 = np.cumsum(h)
    w1 = w0[-1] - w0
    m0 = np.cumsum(h * c) / np.maximum(w0, 1)
    m1 = (np.sum(h * c) - np.cumsum(h * c)) / np.maximum(w1, 1)
    return float(c[np.argmax(w0 * w1 * (m0 - m1) ** 2)])


def hue_deg(a, b):
    return float(np.degrees(np.arctan2(b, a)) % 360)


def comb_score(L, mask, tile=24):
    """comb detector (H3 'never ruled'): in tiles of coherent hatching, the spacing between parallel lines along the
    normal; returns the share of hatched tiles whose spacing CV < 0.12 with >= 4 lines (ruled = comb)."""
    g = ndi.gaussian_filter(L, 1.0)
    gx, gy = ndi.sobel(g, 1), ndi.sobel(g, 0)
    h, w = L.shape
    hatched = combs = 0
    for y in range(0, h - tile, tile):
        for x in range(0, w - tile, tile):
            if mask[y:y + tile, x:x + tile].mean() < .5:
                continue
            jx, jy = gx[y:y + tile, x:x + tile], gy[y:y + tile, x:x + tile]
            jxx, jyy, jxy = (jx * jx).sum(), (jy * jy).sum(), (jx * jy).sum()
            if jxx + jyy < 1e3:
                continue
            coh = np.sqrt((jxx - jyy) ** 2 + 4 * jxy ** 2) / (jxx + jyy)
            if coh < .55:
                continue
            th = .5 * np.arctan2(2 * jxy, jxx - jyy)           # gradient direction = across the lines
            c, s = np.cos(th), np.sin(th)
            t = np.linspace(-tile / 2 + 1, tile / 2 - 1, tile * 2)
            cy, cx = y + tile / 2, x + tile / 2
            prof = ndi.map_coordinates(g, [cy + t * s, cx + t * c], order=1)
            d = prof - ndi.uniform_filter1d(prof, 9)
            mins = np.nonzero((d[1:-1] < d[:-2]) & (d[1:-1] < d[2:]) & (d[1:-1] < -4))[0]
            if len(mins) >= 4:
                hatched += 1
                sp = np.diff(mins)
                if sp.mean() > 0 and sp.std() / sp.mean() < .12:
                    combs += 1
    return (combs / hatched if hatched else 0.0), hatched


def isolated_accents(ink, region, iod):
    """O3: dark spots (ink > .7, area >= (0.04 IOD)^2) inside `region` whose surrounding ring is mostly paper
    (mean ink < .12). Returns the count."""
    m = (ink > .7) & region
    lb, n = ndi.label(m)
    cnt = 0
    amin = max(4, (.04 * iod) ** 2)
    for k in range(1, n + 1):
        comp = lb == k
        if comp.sum() < amin:
            continue
        ring = ndi.binary_dilation(comp, iterations=max(2, int(.08 * iod))) & ~ndi.binary_dilation(comp, iterations=1)
        if ink[ring].mean() < .12:
            cnt += 1
    return cnt


# ---------------------------------------------------------------- pixel-craft stats (native grid)
def pixel_stats(rgb_native, fig):
    key = (rgb_native[..., 0].astype(np.int64) * 65536 + rgb_native[..., 1].astype(np.int64) * 256 +
           rgb_native[..., 2].astype(np.int64))
    keyf = np.where(fig, key, -1)
    vals, cnt = np.unique(keyf[fig], return_counts=True)
    cs = np.sort(cnt)[::-1].cumsum() / max(cnt.sum(), 1)
    same = np.zeros_like(fig)
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        same |= np.roll(np.roll(keyf, dy, 0), dx, 1) == keyf
    orphan = float((fig & ~same).sum() / max(fig.sum(), 1))
    sizes = []
    for v in vals[np.argsort(-cnt)][:64]:
        lb, n = ndi.label(keyf == v)
        if n:
            sizes += list(np.bincount(lb.ravel())[1:])
    sizes = np.array(sizes) if sizes else np.array([1])
    L = lum(rgb_native)
    # doubled corners (X10): an L-shaped 2x2 of near-black where a 1 px line turns (3 of 4 dark)
    K = (L < 22) & fig
    q = K[:-1, :-1].astype(int) + K[1:, :-1] + K[:-1, 1:] + K[1:, 1:]
    doubled = float((q == 3).sum() / max(K.sum(), 1))
    return dict(colours=int(len(vals)), colours95=int(np.searchsorted(cs, .95) + 1), orphan_rate=round(orphan, 3),
                mean_cluster_px=round(float(sizes.mean()), 1), clusters_le2px=round(float((sizes <= 2).mean()), 3),
                doubled_corner=round(doubled, 3), native_h=int(rgb_native.shape[0]))


# ---------------------------------------------------------------- Tier 2
def tier2(rgb, lm, alpha=None, style=None):
    """reference-free statistics of one portrait crop. lm in the crop's pixels. Returns dict (FAIL entries if the core
    landmarks are missing)."""
    out = {}
    if any(lm.get(k) is None for k in LM.CORE):
        out["FAIL"] = "missing landmark: " + ",".join(k for k in LM.CORE if lm.get(k) is None)
        return out
    h0, w0 = rgb.shape[:2]
    # head-in-frame on the original crop
    if lm.get("crown") and lm.get("chin"):
        out["head_in_frame"] = round(float((lm["chin"][1] - lm["crown"][1]) / h0), 3)
    if style == "pixel":
        nat, k = native(rgb)
        fig_n = figure_mask(nat, None if alpha is None else alpha[::k, ::k] if k > 1 else alpha)
        out.update(pixel_stats(nat, fig_n))
        out["face_w_px"] = round(float((lm["face_b"][0] - lm["face_a"][0]) / k), 1) if lm.get("face_a") and lm.get("face_b") else None
    img, l2, a2, s = normalise(rgb, lm, alpha)
    h, w = img.shape[:2]
    R = regions((h, w), l2)
    g = R["geom"]
    LAB = lab(img)
    L = LAB[..., 0]
    fig = figure_mask(img, a2)
    out["L_p2"], out["L_p98"] = round(float(np.percentile(L[fig], 2)), 1), round(float(np.percentile(L[fig], 98)), 1)
    out["near_black_share"] = round(float((L[fig] < 20).mean()), 3)
    # face / skin are geometric (landmark ellipse) and NOT intersected with the figure mask: line art keeps a transparent
    # or paper-white face interior, which is the face's value
    skin = R["skin"]
    face = R["face"]
    hair = R["head_box"] & fig & ~R["face"]
    if hair.sum() < .15 * (R["head_box"] & ~R["face"]).sum():
        hair = R["head_box"] & ~R["face"]          # figure mask lost the hair in a dark ground: use the head ring
    fL = float(np.median(L[skin])) if skin.any() else float("nan")
    hL = float(np.median(L[hair])) if hair.sum() > 50 else float("nan")
    out["face_L"], out["hair_L"] = round(fL, 1), round(hL, 1)
    out["face_hair_dL"] = round(fL - hL, 1)
    bg = ~fig
    bgL = float(np.median(L[bg])) if bg.sum() > 100 else float(lab(border_bg(img)[None, None])[0, 0, 0])
    out["face_ground_dL"] = round(fL - bgL, 1)
    top3 = L >= np.percentile(L, 97)
    out["face_share_top3"] = round(float((top3 & face).sum() / max(top3.sum(), 1)), 3)
    dark3 = L <= np.percentile(L, 3)
    out["dark3_in_face"] = round(float((dark3 & face & ~R["features"]).sum() / max(dark3.sum(), 1)), 3)
    # eyes: window darkness (face median - window p10) and dark-mass size relative to face width
    fw = max(g["face_w"], g["iod"] * 1.6)
    for k in ("eye_a", "eye_b", "mouth", "nose"):
        wm = R[k]
        if not wm.any():
            continue
        dk_ = float(np.percentile(L[wm], 4))          # the darkest marks of the window (a thin mouth line is ~5 %)
        out[k + "_contrast"] = round(fL - dk_, 1)
        # relative to the face's own value (dark skin cannot hold 60 L* of eye contrast): 1 = black eye on any skin
        out[k + "_rel"] = round((fL - dk_) / max(fL, 5.0), 3)
    # eye dark mass: darker than the face by >= 35 % of the face's own value (relative, so deep skin with a dark iris
    # counts the same as light skin; anime lane report 14:48)
    dk = (((fL - L) / max(fL, 5.0) >= .35) & (R["eye_a"] | R["eye_b"]))
    out["eye_dark_area_fw2"] = round(float(dk.sum() / fw ** 2), 4)
    cols = np.nonzero(dk.any(0))[0]
    if len(cols):
        lb, n = ndi.label(dk)
        ws = [ (sl[1].stop - sl[1].start) for sl in ndi.find_objects(lb) if sl is not None]
        out["eye_w_fw"] = round(float(max(ws) / fw), 3)
    else:
        out["eye_w_fw"] = 0.0
    out["iod_fw"] = round(float(g["iod"] / fw), 3)
    # value: skin shadow fraction (Otsu split of skin L, counted only if the two bands differ by >= 8 L*)
    if skin.sum() > 50:
        sk = L[skin]
        lo_, hi_ = np.percentile(sk, [3, 97])
        sk = sk[(sk >= lo_) & (sk <= hi_)]              # eye whites / specks must not set the split (deep skin)
        t = otsu(sk)
        lo, hi = sk[sk < t], sk[sk >= t]
        if len(lo) >= .05 * len(sk) and len(hi) >= .05 * len(sk) and hi.mean() - lo.mean() >= 8:
            out["skin_shadow_frac"] = round(float(len(lo) / len(sk)), 3)
            out["skin_band_dL"] = round(float(hi.mean() - lo.mean()), 1)
            out["skin_band_rel"] = round(float((hi.mean() - lo.mean()) / max(hi.mean(), 5.0)), 3)   # skin-tone free
            Ls, A, B = L[skin], LAB[..., 1][skin], LAB[..., 2][skin]
            out["skin_shadow_hue_shift"] = round(((hue_deg(A[Ls < t].mean(), B[Ls < t].mean()) -
                                                   hue_deg(A[Ls >= t].mean(), B[Ls >= t].mean()) + 180) % 360) - 180, 1)
        else:
            out["skin_shadow_frac"] = 0.0
            out["skin_band_dL"] = round(float(hi.mean() - lo.mean()) if len(lo) and len(hi) else 0.0, 1)
            out["skin_band_rel"] = round(out["skin_band_dL"] / max(float(np.median(sk)), 5.0), 3)
        # face plate readable (not buried in hair / clutter): spread of the inner skin's value relative to its median
        out["skin_texture"] = round(float(np.std(L[skin]) / max(fL, 5.0)), 3)
        out["skin_chroma"] = round(float(np.hypot(LAB[..., 1][skin], LAB[..., 2][skin]).mean()), 1)
        out["skin_hue"] = round(hue_deg(float(LAB[..., 1][skin].mean()), float(LAB[..., 2][skin].mean())), 1)
    # ink / line statistics (width-aware lines)
    ink = ink_map(L)
    lines = line_mask(L, .02 * HEAD_PX)
    out["ink_face"] = round(float(ink[face].mean()), 3) if face.any() else None
    out["ink_hair"] = round(float(ink[hair].mean()), 3) if hair.any() else None
    out["paper_face"] = round(float((ink[face] < .1).mean()), 3) if face.any() else None
    out["line_face"] = round(float(lines[face & ~R["features"]].mean()), 3)
    wf, wh = stroke_width(lines & face), stroke_width(lines & hair)
    out["width_face"], out["width_hair"] = round(wf, 2), round(wh, 2)
    out["hair_face_width_ratio"] = round(wh / wf, 2) if wf > 0 else None
    # lit vs shadow side: the brighter skin half is lit; ink in a contour band on each side
    if R["left_half"].sum() > 30 and R["right_half"].sum() > 30:
        lit_left = np.median(L[R["left_half"]]) >= np.median(L[R["right_half"]])
        band = ndi.binary_dilation(R["face"], iterations=6) & ~ndi.binary_erosion(R["face"], iterations=6)
        yy, xx = np.mgrid[0:h, 0:w]
        bandv = band & (yy > g["eye_y"] - .2 * g["iod"]) & (yy < g["chin_y"])
        lb_ = bandv & (xx < g["cx"])
        rb_ = bandv & (xx >= g["cx"])
        il, ir = float((ink * lines)[lb_].mean()), float((ink * lines)[rb_].mean())
        lit, sh = (il, ir) if lit_left else (ir, il)
        out["lit_shadow_ink_ratio"] = round(lit / sh, 2) if sh > 1e-3 else (0.0 if lit < 1e-3 else 9.99)
        out["half_dL"] = round(float(abs(np.median(L[R["left_half"]]) - np.median(L[R["right_half"]]))), 1)
    cs, nh = comb_score(L, ndi.binary_dilation(lines, iterations=2) & (face | hair))
    out["comb_share"], out["hatched_tiles"] = round(cs, 3), nh
    out["isolated_accents"] = isolated_accents(ink, face & ~R["eye_a"] & ~R["eye_b"], g["iod"])
    # edges: hard-edge share (painted edge budget) = top-gradient pixels that are steps of >= 25 L* over 2 px
    gm = np.hypot(ndi.sobel(ndi.gaussian_filter(L, 1.0), 0), ndi.sobel(ndi.gaussian_filter(L, 1.0), 1)) / 8
    head = (R["head_box"] | R["face"])
    edges = gm > 4
    out["hard_edge_share"] = round(float((gm[head] > 12).sum() / max(edges[head].sum(), 1)), 3)
    # palette size in the head (5-bit quantised colours covering 95 %)
    q = (img[head] // 8).astype(np.int64)
    kq = q[:, 0] * 1024 + q[:, 1] * 32 + q[:, 2]
    _, cq = np.unique(kq, return_counts=True)
    out["colours95_q5"] = int(np.searchsorted(np.sort(cq)[::-1].cumsum() / cq.sum(), .95) + 1)
    out["pose"] = LM.pose(l2)
    return out


# ---------------------------------------------------------------- Tier 1
def _val4(L):
    return np.digitize(ndi.gaussian_filter(L, 2), [25, 50, 75])


def _f_at(a, b, tol=3):
    da, db = ndi.distance_transform_edt(~a), ndi.distance_transform_edt(~b)
    p = float((da[b] <= tol).mean()) if b.any() else 0.0
    r = float((db[a] <= tol).mean()) if a.any() else 0.0
    return p, r, 2 * p * r / max(p + r, 1e-9), da, db


def _chamfer(a, b, cap=30.0):
    if not a.any() or not b.any():
        return cap
    da, db = np.minimum(ndi.distance_transform_edt(~a), cap), np.minimum(ndi.distance_transform_edt(~b), cap)
    return float((db[a].mean() + da[b].mean()) / 2)


def _kmeans(X, K=8, seed=0):
    rng = np.random.default_rng(seed)
    X = X[rng.choice(len(X), min(len(X), 20000), replace=False)]
    C = X[rng.choice(len(X), K, replace=False)]
    for _ in range(20):
        l = ((X[:, None] - C[None]) ** 2).sum(-1).argmin(1)
        C = np.array([X[l == k].mean(0) if (l == k).any() else C[k] for k in range(K)])
    return C, np.bincount(l, minlength=K) / len(l)


def tier1(ref_rgb, ref_lm, cp_rgb, cp_lm, ref_alpha=None):
    """align the copy onto the reference by landmarks (similarity), then per-region numbers. Feature windows are
    reported separately. A missing core landmark in the copy = FAIL."""
    miss = [k for k in LM.CORE if cp_lm.get(k) is None]
    if miss:
        return {"FAIL": "missing landmark: " + ",".join(miss)}
    R_img, rl, ra, _ = normalise(ref_rgb, ref_lm, ref_alpha)
    h, w = R_img.shape[:2]
    M = LM.similarity(cp_lm, rl)
    C_img = LM.warp(cp_rgb, M, (h, w), fill=float(np.median(border_bg(cp_rgb))))
    cl = {k: (None if v is None else LM.apply_pt(M, v)) for k, v in cp_lm.items()}
    Rg = regions((h, w), rl)
    Lr, Lc = lum(R_img), lum(C_img)
    out = {}
    vr, vc = _val4(Lr), _val4(Lc)
    out["val4_agree"] = round(float((vr == vc).mean()), 3)
    out["squint_L1"] = round(float(np.abs(ndi.gaussian_filter(Lr, 8) - ndi.gaussian_filter(Lc, 8)).mean()), 2)
    fr, fc = figure_mask(R_img, ra), figure_mask(C_img)
    out["sil_iou"] = round(float((fr & fc).sum() / max((fr | fc).sum(), 1)), 3)
    lr_, lc_ = line_mask(Lr, .02 * HEAD_PX), line_mask(Lc, .02 * HEAD_PX)
    p, r, f, dr, dc = _f_at(lr_, lc_)
    out["line_F3"], out["line_P3"], out["line_R3"] = round(f, 3), round(p, 3), round(r, 3)
    out["chamfer"] = round(_chamfer(lr_, lc_), 2)
    # width-aware false ink: copy line pixels > 4 px from any reference line, weighted by local stroke width
    wmap = 2 * ndi.distance_transform_edt(lc_)
    false = lc_ & (dr > 4)
    out["false_ink_w"] = round(float((wmap * false).sum() / max((wmap * lc_).sum(), 1e-6)), 3)
    for k in ("eye_a", "eye_b", "nose", "mouth", "skin", "face"):
        m = Rg[k]
        if not m.any():
            continue
        row = {"val4": round(float((vr == vc)[m].mean()), 3),
               "dL": round(float(np.median(Lc[m]) - np.median(Lr[m])), 1)}
        a, b = lr_ & m, lc_ & m
        pa = float((dr[b] <= 3).mean()) if b.any() else (1.0 if not a.any() else 0.0)
        ra_ = float((dc[a] <= 3).mean()) if a.any() else (1.0 if not b.any() else 0.0)
        row["F3"] = round(2 * pa * ra_ / max(pa + ra_, 1e-9), 3)
        out["win_" + k] = row
    out["feature_min_F3"] = min(out["win_" + k]["F3"] for k in ("eye_a", "eye_b", "mouth") if "win_" + k in out)
    # lit-side false ink (I1/O1): the reference's brighter skin half
    if Rg["left_half"].any() and Rg["right_half"].any():
        lit = Rg["left_half"] if np.median(Lr[Rg["left_half"]]) >= np.median(Lr[Rg["right_half"]]) else Rg["right_half"]
        band = ndi.binary_dilation(Rg["face"], iterations=8) & ~ndi.binary_erosion(Rg["face"], iterations=8)
        yy, xx = np.mgrid[0:h, 0:w]
        side = (xx < Rg["geom"]["cx"]) if lit is Rg["left_half"] else (xx >= Rg["geom"]["cx"])
        litband = band & side
        out["lit_false_ink_w"] = round(float((wmap * (lc_ & (dr > 4)))[litband].sum() / max(litband.sum(), 1)), 3)
    # region relations
    face, feat = Rg["face"], Rg["features"]
    for nm, L_ in (("ref", Lr), ("copy", Lc)):
        t3 = L_ >= np.percentile(L_, 97)
        out["face_share_top3_" + nm] = round(float((t3 & face).sum() / max(t3.sum(), 1)), 3)
    Cr, wr = _kmeans(lab(R_img)[fr])
    Cc, wc = _kmeans(lab(C_img)[fc]) if fc.sum() > 100 else _kmeans(lab(C_img).reshape(-1, 3))
    D = np.sqrt(((Cr[:, None] - Cc[None]) ** 2).sum(-1))
    out["palette_dE"] = round(float(.5 * ((D.min(1) * wr).sum() + (D.min(0) * wc).sum())), 2)
    hh = max(Rg["geom"]["chin_y"] - Rg["geom"]["crown_y"], 1)
    errs = {k: float(np.hypot(cl[k][0] - rl[k][0], cl[k][1] - rl[k][1])) / hh for k in LM.KEYS
            if rl.get(k) is not None and cl.get(k) is not None}
    out["landmark_err_H"] = round(float(np.mean(list(errs.values()))), 3) if errs else None
    out["missing"] = [k for k in LM.KEYS if rl.get(k) is not None and cl.get(k) is None]
    return out
