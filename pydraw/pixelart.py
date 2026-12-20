"""Pixel-art finishing rules: selective outlines, a hue-shifted palette, ordered dithering, nearest upscale."""
import colorsys, os
_EXP = dict(kv.split("=") for kv in os.environ.get("PYDRAW_EXP", "").split(",") if "=" in kv)

BAYER4 = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]


def build_palette():
    """rule: palette = hue ramps where darker steps shift toward blue/purple and lighter steps toward yellow,
    plus a neutral ramp and skin/earth tones. Generated, not copied."""
    pal = []
    hues = [0, 15, 28, 40, 52, 75, 110, 150, 180, 200, 220, 245, 270, 300, 330]
    values = [.18, .3, .44, .58, .72, .86, .97]
    sats = (.75, .42, .2)   # rule: tried 11x6 smaller and 4-sat richer palettes: both judged worse (-.03/-.04)
    for h in hues:
        for k, v in enumerate(values):
            shift = (k - 3) * 6            # darker -> toward 240 (blue), lighter -> toward 60 (yellow)
            hh = h
            target = 60 if shift > 0 else 245
            d = ((target - h + 180) % 360) - 180
            hh = (h + max(-abs(shift), min(abs(shift), d))) % 360
            for sat in sats:
                s = sat * (1 - .35 * (v > .9)) * (.85 if v < .25 else 1)
                r, g, b = colorsys.hsv_to_rgb(hh / 360, s, v)
                pal.append((r * 255, g * 255, b * 255))
    for v in (0.06, .14, .2, .24, .3, .36, .43, .5, .57, .64, .71, .78, .85, .9, .98):   # rule: a fine neutral ramp so greys stay grey
        pal.append((v * 252, v * 252, v * 255 if v < .9 else v * 252))
    for c in ((255, 220, 185), (235, 185, 150), (200, 140, 105), (150, 95, 70), (100, 62, 48), (245, 235, 210)):
        pal.append(c)
    return pal


PALETTE = build_palette()
_CACHE = {}


def nearest(c):
    key = (int(c[0]) >> 2, int(c[1]) >> 2, int(c[2]) >> 2)
    hit = _CACHE.get(key)
    if hit is not None:
        return hit
    # rule: match the bucket centre, not the first colour seen, so the snap is deterministic across processes
    r, g, b = key[0] * 4 + 2, key[1] * 4 + 2, key[2] * 4 + 2
    best, bd = None, 1e18
    for p in PALETTE:
        rm = (r + p[0]) * .5
        dr, dg, db = r - p[0], g - p[1], b - p[2]
        d = (2 + rm / 256) * dr * dr + 4 * dg * dg + (2 + (255 - rm) / 256) * db * db
        if d < bd:
            bd, best = d, p
    _CACHE[key] = best
    return best


LOOK = _EXP.get("look", "clean")   # "clean": flat cel bands, tight palette, no dither noise; "classic": the old finish


def _celband(px, ids, trace, k_obj=6, organic=None, parts=None):
    """rule (clean pixel-art look): inside each object, colours collapse to a few flat clusters (k-means in RGB, k<=6):
    shading becomes 3-4 clean bands and texture noise disappears, while real markings (stripes, spots, a rug's
    pattern) survive as their own clusters"""
    import numpy as np
    A = np.asarray(px, float)
    I = np.asarray(ids)
    out = A.copy()
    n = 0
    P = None
    if parts is not None and os.environ.get("PYDRAW_EXP", "").find("pparts=0") < 0:
        P = np.asarray(parts, np.int64)

    def band(m, kk, k, ramp_on=True):
        X = A[m]
        # deterministic init: spread over luminance
        lum = X @ np.array([.3, .59, .11])
        order = np.argsort(lum)
        C = X[order[np.linspace(0, len(X) - 1, kk).astype(int)]].copy()
        for _ in range(8):
            d = ((X[:, None, :] - C[None]) ** 2).sum(-1)
            a = d.argmin(1)
            for j in range(kk):
                if (a == j).any():
                    C[j] = X[a == j].mean(0)
        if _EXP.get("craft", "1") != "0" and ramp_on:
            from .pixelcraft import ramp
            # rule: the object's bands become a hue-shifted ramp (pixelcraft.ramp); the shadow keeps the local
            # colour only on organic one-material bodies (a house's grey roof must not turn wall-brown)
            C = ramp(C, np.bincount(a, minlength=kk) if (organic is None or int(k) in organic) else None)   # rule: the object's bands become a hue-shifted ramp (pixelcraft.ramp)
        out[m] = C[a]

    for k in np.unique(I):
        if k == 0:
            continue
        m = I == k
        if m.sum() < 30:
            continue
        if P is not None and P[m].any():
            # rule (wave 14 figures2, pparts): an object drawn in material parts (a person's hair, coat, trousers,
            # steel plate) bands EACH part with its own small ramp - the way a pixel artist gives every material its
            # own 3-4 colour ramp. One k-means over the whole figure gave a hero-size knight 6 colours in total and
            # tinted the grey steel's shadow bands with the tabard's blue (ramp localcol).
            for pk in np.unique(P[m]):
                mp = m & (P == pk)
                c = int(mp.sum())
                if c < 3 or pk >= 100:
                    continue   # parts >= 100 are drawn marks (eyes, lips, a cross, buttons): kept as drawn
                # skin (part 14) keeps its drawn warm light / cool shadow: the generic ramp pushed pale skin to yellow
                band(mp, min(4 if pk else k_obj, max(1 if c < 12 else 2, int(c ** .5 / 3))), k, ramp_on=pk != 14)
        else:
            band(m, min(k_obj, max(2, int(m.sum() ** .5 / 4))), k)
        n += 1
    trace.append("pixelart: flat cel bands inside %d objects" % n)
    return out


def _orphans(A, ids):
    """rule: a lone pixel whose colour none of its 4 neighbours share, inside a run where 5+ of its 8 neighbours
    agree, takes that colour (noise, not a feature; features are 2+ pixels or a different object)"""
    import numpy as np
    H, W, _ = A.shape
    key = (A[..., 0].astype(np.int64) << 16) | (A[..., 1].astype(np.int64) << 8) | A[..., 2].astype(np.int64)
    out = A.copy()
    n = 0
    # Evaluate the cheap rejection test on all inner pixels together.
    # Keep the original tie order and id-aware vote on the sparse candidates.
    from .astra import enabled
    fast = enabled()
    if fast:
        center = key[1:-1, 1:-1]
        possible = ((center != key[:-2, 1:-1]) & (center != key[2:, 1:-1]) &
                    (center != key[1:-1, :-2]) & (center != key[1:-1, 2:]))
    for y in range(1, H - 1):
        for x in (np.flatnonzero(possible[y - 1]) + 1 if fast else range(1, W - 1)):
            c = key[y, x]
            if c == key[y - 1, x] or c == key[y + 1, x] or c == key[y, x - 1] or c == key[y, x + 1]:
                continue
            blk = key[y - 1:y + 2, x - 1:x + 2].ravel()
            iblk = ids[y - 1:y + 2, x - 1:x + 2].ravel()
            same = blk[iblk == ids[y, x]]
            same = same[same != c]
            if len(same) < 5:
                continue
            v, cnt = np.unique(same, return_counts=True)
            if cnt.max() >= 5:
                j = int(np.nonzero(blk == v[cnt.argmax()])[0][0])
                out[y, x] = A[y - 1 + j // 3, x - 1 + j % 3]
                n += 1
    return out, n


def _tight_palette(A, colors):
    """rule: the whole picture uses one small palette (median cut, no dithering) - every pixel is one of ~48 colours"""
    import numpy as np
    from PIL import Image as _I
    im = _I.fromarray(np.clip(A, 0, 255).astype(np.uint8))
    q = np.asarray(im.quantize(colors=colors, method=_I.Quantize.MEDIANCUT, dither=_I.Dither.NONE).convert("RGB"), float)
    # rule: near-identical shades (a wall's faint noise) merge into one colour - otherwise they posterize into
    # blotches; the more common colour absorbs the rarer one
    thr = float(_EXP.get("pmerge", 13.0))
    flat = q.reshape(-1, 3)
    cols, inv, cnt = np.unique(flat, axis=0, return_inverse=True, return_counts=True)
    inv = inv.ravel()
    order = np.argsort(-cnt)
    target = np.arange(len(cols))
    kept = []
    for j in order:
        for i in kept:
            d = cols[j] - cols[i]
            if (2 * d[0] ** 2 + 4 * d[1] ** 2 + 3 * d[2] ** 2) ** .5 / 3 < thr:
                target[j] = i
                break
        else:
            kept.append(j)
    return cols[target[inv]].reshape(q.shape)


def finish(cv, outline_ids, trace, dither=6.0):
    W, H = cv.w, cv.h
    if getattr(cv, "sky_mask", None) is not None:
        from .atmos import sky_ramp_pre
        sky_ramp_pre(cv)   # night pixel2 (skyramp): the graded sky colours before the palette snap
    if LOOK == "clean":
        import numpy as np
        from . import formlight as _fl
        if _fl.on():   # wave 13 (form): one light model for every object (pydraw/formlight.py), replaces form_shadow
            from .craft import construct as _construct   # wave 14 (craft): creatures built from cylinders / balls
            _construct(cv, np.asarray(cv.ids, np.int64), trace)
            cv.px = _fl.apply(np.asarray(cv.px, float), np.asarray(cv.ids, np.int64), cv, trace).tolist()
        elif _EXP.get("craft", "1") != "0":
            from . import pixelcraft as _pc
            cv.px = _pc.form_shadow(np.asarray(cv.px, float), np.asarray(cv.ids), getattr(cv, "light_dx", 0), trace,
                                     only=getattr(cv, "organic_ids", None)).tolist()
        cv.px = [[list(p) for p in row] for row in _celband(cv.px, cv.ids, trace, organic=getattr(cv, "organic_ids", None), parts=getattr(cv, "part", None))]
        if _fl.on():   # wave 13 (form): contact shadows / occlusion after the bands
            cv.px = _fl.contact(np.asarray(cv.px, float), np.asarray(cv.ids, np.int64), cv, trace).tolist()
        if getattr(cv, "moonlit_skip", None) is not None:
            from .atmos import moonlit_late
            moonlit_late(cv, trace)   # night pixel round 3: objects cooled to moonlight, band by band
        dither = float(_EXP.get("cdither", 0.0))   # rule: no screen-door dither; gradients become clean bands
    craft = LOOK == "clean" and _EXP.get("craft", "1") != "0"
    if craft:
        # pixel-art craft rules (pydraw/pixelcraft.py): background pop, silhouette cleanup, 1px lines, sel-out
        import numpy as np
        from . import pixelcraft as pc
        A = np.asarray(cv.px, float)
        I = np.asarray(cv.ids, np.int64)
        A = pc.smooth_bands(A, I, trace)
        from .matpx import paint_all as _mat   # wave 13 (world): material marks in each object's own ramp
        A = _mat(cv, A, I, trace)
        from .craft import pass_px as _craft   # wave 14 (craft): detail budget + value plan around the focus
        A = _craft(cv, A, I, trace)
        A = pc.bgpop(A, I, trace)
        A, I = pc.silhouette(A, I, trace)
        from .craft import fur_tufts as _tufts   # wave 14 (craft): furry silhouettes break into tufts
        A, I = _tufts(cv, A, I, trace)
        O = pc.outline_mask(I, outline_ids)
        A, I, O = pc.thin_lines(A, I, O, trace)
        A = pc.selout_colors(A, I, O, getattr(cv, "light_dx", 0), getattr(cv, "time", "day") == "night")
        A = pc.dark_rim(A, I, O, getattr(cv, "light_dx", 0), getattr(cv, "time", "day") == "night", trace)
        from .craft import edges as _edges   # wave 14 (craft): line weight by plane (lost / found edges)
        A = _edges(cv, A, I, O, trace)
        cv.px = A.tolist()   # nested lists of [r, g, b] lists, as the canvas expects
        cv.ids = I.tolist()
        ys, xs = np.nonzero(O)
        out = list(zip(xs.tolist(), ys.tolist()))
        trace.append("pixelart: outlined %d silhouette pixels (sel-out)" % len(out))
    px, ids = cv.px, cv.ids
    # rule: selective outline - an object's silhouette pixels darken where it borders something behind it
    area = {}
    for row in (() if craft else ids):
        for v in row:
            if v:
                area[v] = area.get(v, 0) + 1
    if not craft:
        out = []
    for y in (() if craft else range(H)):
        for x in range(W):
            k = ids[y][x]
            if not k or area.get(k, 0) < 40 or k not in outline_ids:
                continue
            edge = False
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                xx, yy = x + dx, y + dy
                if 0 <= xx < W and 0 <= yy < H:
                    j = ids[yy][xx]
                    if j < k:
                        edge = True
                        break
            if edge:
                out.append((x, y))
    olmode = _EXP.get("ol", "dark")
    for x, y in (() if craft else out):
        p = px[y][x]
        if olmode == "dark":
            # rule: outline = deep, slightly blue-violet version of the pixel (keeps a hint of its hue);
            # +.03 judge vs the old 42% darken, while pure near-black lost (-.06) and saturated-hue lost (-.01)
            p[0], p[1], p[2] = p[0] * .2 + 14, p[1] * .2 + 12, p[2] * .22 + 24
        else:
            p[0], p[1], p[2] = p[0] * .42 + 8, p[1] * .40 + 6, p[2] * .48 + 18
    if not craft:
        trace.append("pixelart: outlined %d silhouette pixels" % len(out))
    if _EXP.get("rimpx", "1") != "0":
        # rule: one-pixel inner highlight just inside the silhouette on the side facing the light (and the top)
        k = float(_EXP.get("rimpx", "1"))
        sx = 1 if getattr(cv, "light_dx", 0) >= 0 else -1
        key = (255, 240, 215) if getattr(cv, "time", "day") != "night" else (190, 205, 255)
        if getattr(cv, "time", "day") == "sunset" and _EXP.get("goldrim", "1") != "0" and _EXP.get("atmos", "1") != "0":
            # rule (night pixel round 3): golden hour = a strong warm rim on the sun side of everything
            key, k = (255, 186, 112), k * 1.8
        oset = set(out)
        hits = []
        for x, y in out:
            kk = ids[y][x]
            for dx, dy in ((sx, 0), (0, -1)):
                xx, yy = x + dx, y + dy
                if 0 <= xx < W and 0 <= yy < H and ids[yy][xx] < kk:
                    ix, iy = x - dx, y - dy
                    if 0 <= ix < W and 0 <= iy < H and ids[iy][ix] == kk and (ix, iy) not in oset:
                        hits.append((ix, iy))
        for x, y in set(hits):
            p = px[y][x]
            for i in range(3):
                p[i] += (key[i] - p[i]) * .28 * k
    # rule: ordered dithering before palette snap, so gradients become pixel patterns instead of bands
    dbg = float(_EXP.get("dsky", dither))   # background dither strength
    dob = float(_EXP.get("dobj", dither * .5))   # rule: objects get half-strength dither so they read clean against a dithered backdrop
    _mr = LOOK == "clean" and craft and _EXP.get("mramp", "1") != "0"
    if _mr:
        # wave 14 (craft2, knob mramp): each material snaps to its own ramp by value (pydraw/ramps.py), not to the
        # nearest entry of the generated chart - hue families and the value plan survive the snap
        import numpy as np
        from . import ramps as _ramps
        A = _ramps.snap(np.asarray(px, float), np.asarray(ids, np.int64), cv, trace, int(_EXP.get("ncol", 48)))
        for y in range(H):
            for x in range(W):
                px[y][x][0], px[y][x][1], px[y][x][2] = A[y, x]
    for y in (() if _mr else range(H)):
        row = px[y]
        idr = ids[y]
        brow = BAYER4[y & 3]
        for x in range(W):
            t = (brow[x & 3] / 16.0 - .47) * (dob if idr[x] else dbg)
            p = row[x]
            q = nearest((p[0] + t, p[1] + t, p[2] + t))
            p[0], p[1], p[2] = q
    if not _mr:
        trace.append("pixelart: snapped to %d-colour palette with 4x4 ordered dither" % len(PALETTE))
    if LOOK == "clean":
        import numpy as np
        A = np.asarray(px, float)
        keep = getattr(cv, "tex_keep", None)
        if keep:
            A0 = A.copy()
        A, n = _orphans(A, np.asarray(ids))
        if keep:
            ky, kx = np.array(list(keep)).T
            A[ky, kx] = A0[ky, kx]   # drawn texture marks (pydraw/pixeltex.py) are not noise
        if _mr:
            pass   # the ramps already are the picture's limited palette
        elif craft and _EXP.get("split", "1") != "0":
            A = pc.split_palette(A, np.asarray(ids, np.int64), int(_EXP.get("ncol", 48)), float(_EXP.get("pmerge", 13.0)), trace)
        else:
            A = _tight_palette(A, int(_EXP.get("ncol", 48)))
        if craft:
            # rules: cluster cleanup on the final colours, then hand anti-aliasing snapped back into the palette
            I = np.asarray(ids, np.int64)
            A = pc.clusters(A, I, trace, keep=keep)
            Ai = A.reshape(-1, 3).astype(np.int64)
            pk = np.unique((Ai[:, 0] << 16) | (Ai[:, 1] << 8) | Ai[:, 2])
            pal = np.stack([(pk >> 16) & 255, (pk >> 8) & 255, pk & 255], -1).astype(float)
            A2, naa = pc.hand_aa(A, I, O, trace)
            if naa:
                A = pc.snap_to(A2, (A2 != A).any(-1), pal)
        if getattr(cv, "sky_y0", None) is not None and _EXP.get("skydither", "1") != "0" and _EXP.get("atmos", "1") != "0" and craft:
            from .atmos import sky_dither, sky_ramp
            A = sky_ramp(A, cv, trace)
            A = sky_dither(A, np.asarray(ids, np.int64), cv.sky_y0, trace)
        if _mr and not getattr(cv, "retro", None):
            from . import ramps as _ramps
            if _ramps.on("mr_cap"):
                _st = {tuple(int(v) for v in c) for _x, _y, c, _cid in (getattr(cv, "text_stamps", None) or ())}
                # (craft2 r3) the 48-colour cap holds after the late passes; writing re-stamped later keeps its own colours
                A = _ramps.cap(A, max(32, int(_EXP.get("ncol", 48)) - len(_st)), trace)
        if getattr(cv, "retro", None):
            from .retro import snap as _retro_snap
            A = _retro_snap(A, cv.retro, trace)   # night pixel round 3: console palettes (game boy, pico-8, nes...)
        for y in range(H):
            for x in range(W):
                px[y][x][0], px[y][x][1], px[y][x][2] = A[y, x]
        trace.append("pixelart: %d orphan pixels cleaned; tight %d-colour palette" % (n, int(_EXP.get("ncol", 48))))


def upscale(px, k):
    out = []
    for row in px:
        big = []
        for p in row:
            t = tuple(p)
            big.extend([t] * k)
        for _ in range(k):
            out.append(big)
    return out


def resize_rgb(px, size):
    """Nearest-neighbour export, including non-integral ratios and odd sizes."""
    import numpy as np
    from PIL import Image
    array = np.clip(np.asarray(px), 0, 255).astype(np.uint8)
    if array.shape[:2] == (size, size):
        return array
    return np.asarray(Image.fromarray(array).resize((size, size), Image.Resampling.NEAREST))
