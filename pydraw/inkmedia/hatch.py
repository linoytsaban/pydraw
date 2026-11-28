"""Hatching whose direction follows form and whose density follows value (Winkenbach-Salesin 1994, prioritized stroke
textures; cross-contour hatching from life-drawing practice). wave 15 ink lane.

  direction  one consistent diagonal for the whole drawing (a right-handed pen hatches lower-left to upper-right),
             jittered per object; the ground is hatched level with the horizon, the sky (if dark) in long level lines
  form       hatch lines are level sets of  phi = (p . d_perp + bend * h(p)) / spacing,  h the object's pseudo-height
             (0 at the silhouette, 1 on the ridge) x its radius: straight lines curve round the volume like
             cross-contour lines on a drawn figure
  value      tone only by stroke density + width: layer 1 starts at darkness t1, layer 2 (crossed) at t2, layer 3 at t3;
             each layer fades in thin and thickens with darkness; lit areas stay the white of the paper
  hand       strokes break (gaps more frequent toward the light), taper at their ends, never perfectly regular
"""
import numpy as np
from scipy import ndimage
from .common import noise, smoothstep


def darkness(gb, white=78, black=3, flatten=.45, vignette=1.0, form_k=.62, local_k=.6, lit_clear=1.0, seed=0):
    """value as an inker reads it: 0 = paper white, 1 = solid black. The render's lightness is simplified toward each
    region's mean (value grouping: shapes of value, not pixel noise) and mapped by the scene's own percentiles (the
    lightest ~quarter stays paper). The sky stays paper by day. Vignette (the pen-and-ink illustrator's habit): the
    backdrop's tone is only stated near the things drawn and fades out toward the margins"""
    tone = gb["tone"]
    K, obj = gb["part"], gb["obj"]
    S = obj.shape[0]
    t = ndimage.gaussian_filter(tone, 1.2 * S / 512)
    labs, inv = np.unique(K, return_inverse=True)
    inv = inv.reshape(K.shape)
    mean = ndimage.mean(t, inv, np.arange(len(labs)))
    t = t * (1 - flatten) + np.asarray(mean, np.float32)[inv] * flatten
    sky = gb["sky"]
    ref = t[~sky] if (~sky).any() else t
    lw, lb = np.percentile(ref, white), np.percentile(ref, black)
    D = np.clip((lw - t) / max(lw - lb, .05), 0, 1) ** 1.1
    # form: every turned-away side gets at least a light hatch, so volumes read even on pale local colour, and the
    # side facing the light is cleared toward the paper (an inker states the light by leaving it white)
    # an artist's value plan per form: the light on each object is ranked within that object (top third = light,
    # middle = half-tone, bottom = shadow), so every volume gets a lit side and a shadow side whatever its local colour
    light = np.clip(gb["light"], 0, 1)
    rank = _rank_by_object(light, obj)
    form = 1 - rank
    D = np.where(obj > 0, np.clip(D * local_k + form * form_k - .12 - lit_clear * .2 * smoothstep(.6, .9, rank), 0, 1), D)
    night = (gb.get("scene") or {}).get("time") == "night"
    if not night:
        D = np.where(sky, 0, D)
    if vignette > 0:
        things = obj > 0
        if things.any():
            dd = ndimage.distance_transform_edt(~things)
            fade = np.exp(-(dd / (S * .2)) ** 2)
            fade = np.clip(fade + noise(S, S, seed + 31, S / 10, 2) * .5, 0, 1)
            # open ground / water / floor / walls fade toward the margins; scenery (far trees, hills, rocks) keeps
            # most of its tone so the setting still reads
            open_ = _open_mask(gb)
            vk = np.where(open_, vignette, vignette * .35)
            D = np.where(things | (sky & night), D, D * (1 - vk + vk * fade))
    return D.astype(np.float32)


def _rank_by_object(L, obj):
    """per object: the percentile rank of each pixel's light inside that object (0 darkest .. 1 brightest); objects
    with flat light (boxes) get .55"""
    R = np.full(L.shape, .55, np.float32)
    for oid in np.unique(obj):
        if oid == 0:
            continue
        m = obj == oid
        v = L[m]
        if v.size < 8 or v.std() < .02:
            continue
        o = np.argsort(v, kind="stable")
        r = np.empty(v.size, np.float32)
        r[o] = np.linspace(0, 1, v.size, dtype=np.float32)
        R[m] = r
    return R


OPEN_MATS = ("ground", "grass", "soil", "sand", "snow", "water", "ice", "floor", "wall", "road", "sky", "cloud")


def _open_mask(gb):
    mat = gb.get("mat")
    if mat is None:
        return gb["obj"] == 0
    from ..gbuf import MAT
    ids = [MAT[m] for m in OPEN_MATS if m in MAT]
    skyish = np.isin(mat, [MAT["sky"], MAT["cloud"]])
    return (gb["obj"] == 0) & np.isin(mat, ids) & ~(skyish & ~gb["sky"])   # scenery drawn over the sky is not open


def _phase_lines(phi, hw, gapn, gap_thr, aa=1.0, gmax=1.0):
    """coverage of the level-set lines of phi (spacing 1 in phi units) with half-width hw (px)"""
    gy, gx = np.gradient(phi)
    g = np.clip(np.hypot(gx, gy), 1e-3, gmax)   # region seams: phi jumps, don't let them draw a line
    dist = np.abs((phi + .5) % 1.0 - .5) / g          # px to the nearest line centre
    # stroke breaks + tapered ends
    taper = smoothstep(gap_thr, gap_thr + .12, gapn)
    h = hw * (.35 + .65 * taper)
    return np.clip(h - dist + .5 * aa, 0, 1) * (taper > 0) * np.clip(hw / .45, 0, 1)


def hatch(gb, D, seed=0, spacing=4.2, angle=57.0, bend=.32, width=.62, layers=(.16, .42, .66), cross=(80.0, 32.0),
          ground_level=True, sky=True, max_layers=3, ground_layers=1):
    """ink coverage (SxS float32) of form-following hatching for darkness map D"""
    S = gb["obj"].shape[0]
    sc = S / 512.0
    sp = spacing * sc
    obj, height = gb["obj"], gb["height"]
    rng = np.random.default_rng(seed + 21)
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    # per object: direction jitter and radius (bend amount in px)
    ids = np.unique(obj)
    jit = np.zeros(int(ids.max()) + 1, np.float32)
    rad = np.zeros(int(ids.max()) + 1, np.float32)
    dist = ndimage.distance_transform_edt(np.pad(obj > 0, 1))[1:-1, 1:-1]
    mx = ndimage.maximum(dist, obj, ids)
    for i, v in enumerate(ids):
        jit[v] = rng.uniform(-14, 14)
        rad[v] = mx[i]
    a0 = np.deg2rad(angle + jit[obj])
    x_ = height * height                     # D / Dmax
    bendpx = bend * rad[obj] * (1 - (1 - x_) ** 2)   # a dome whose slope stays < 2 * bend: lines bend, never ring
    gnd = (obj == 0) & ~gb["sky"]
    skym = (obj == 0) & gb["sky"]
    gapn = noise(S, S, seed + 23, 9 * sc, 2) + .5
    cov = np.zeros((S, S), np.float32)
    hz = gb.get("horizon", S * .5)
    for li, t0 in enumerate(layers[:max_layers]):
        s = smoothstep(t0, t0 + .22, D)
        if not (s > 0).any():
            continue
        a = a0 + (np.deg2rad(cross[li - 1]) if li > 0 else 0)
        # the perpendicular coordinate (lines run along a)
        perp = -xx * np.sin(a) + yy * np.cos(a)
        phi = (perp + bendpx * (1 if li == 0 else -.6)) / (sp * (1 + .08 * li))
        if ground_level:
            # ground: level lines, closer toward the horizon (perspective)
            gy = np.clip(yy - hz, 1, None)
            gphi = np.log(gy) * (S * .055 / sp) / (1 + .25 * li) + (li * .5)
            if li == 0:
                phi = np.where(gnd, gphi, phi)
            else:   # crossing on the ground: a gentle diagonal, not a grid
                phi = np.where(gnd, (-xx * np.sin(np.deg2rad(angle + 15)) + yy * np.cos(np.deg2rad(angle + 15))) / (sp * 1.3), phi)
        if sky:
            phi = np.where(skym, yy / (sp * 1.15) + li * .5, phi)
        g = np.roll(gapn, (li * 37, li * 53), (0, 1))
        gap_thr = .02 + .38 * (1 - D) ** 1.5    # breaks in the light, none in the darks (no speckled blacks)
        hw = width * sc * (.35 + .9 * s) * (1 + 1.3 * smoothstep(.84, 1.0, D))   # the darkest darks close up
        c = _phase_lines(phi, hw, g, gap_thr, gmax=2.2 / sp) * (s > .02)
        if li >= ground_layers:   # the ground keeps level lines; only its darkest shadows are crossed
            c = np.where(gnd, c * smoothstep(.7, .85, D), c)
        np.maximum(cov, c, out=cov)
    return cov


def _mat_mask(gb, names):
    from ..gbuf import MAT
    mat = gb.get("mat")
    if mat is None:
        return np.zeros(gb["obj"].shape, bool)
    return (gb["obj"] == 0) & ~gb["sky"] & np.isin(mat, [MAT[n] for n in names if n in MAT])


def ground_marks(gb, D, seed=0, amount=1.0):
    """the ground as an illustrator suggests it (critic6 agenda item 4, routed to ink): grass = tufts of three short
    strokes fanning up, bigger toward the viewer; sand / soil / road = stipple; water = the level hatching keeps a
    minimum of broken ripple lines. Density follows value and the vignette (more near the things drawn, fading out)."""
    from .lines import stamp
    S = gb["obj"].shape[0]
    sc = S / 512
    rng = np.random.default_rng(seed + 41)
    cov = np.zeros((S, S), np.float32)
    hz = gb.get("horizon", S * .5)
    things = gb["obj"] > 0
    if things.any():
        dd = ndimage.distance_transform_edt(~things)
        near = np.exp(-(dd / (S * .22)) ** 2)
    else:
        near = np.ones((S, S), np.float32)
    yy = np.arange(S, dtype=np.float32)[:, None] * np.ones((1, S), np.float32)
    persp = np.clip((yy - hz) / max(S - hz, 1), 0, 1)
    grass = _mat_mask(gb, ("grass",))
    if grass.any():
        dens = (.25 + D) * (.25 + .75 * near) * (.3 + persp) * grass
        n = int(dens.sum() / (55 * sc * sc) * amount)
        ys, xs = np.nonzero(grass)
        if n and len(ys):
            p = dens[ys, xs].astype(np.float64)
            p /= p.sum()
            pick = rng.choice(len(ys), size=min(n, 6000), p=p)
            pts, rad = [], []
            for i in pick:
                y, x = ys[i] + rng.uniform(-.5, .5), xs[i] + rng.uniform(-.5, .5)
                L = (2.5 + 7 * persp[ys[i], xs[i]]) * sc * rng.uniform(.7, 1.3)
                for a in (-.45, -.1, .3):
                    a += rng.uniform(-.15, .15)
                    m = max(3, int(L * 2))
                    t = np.linspace(0, 1, m)
                    pts.append(np.stack([y - t * L * np.cos(a), x + t * L * np.sin(a)], -1))
                    rad.append((.55 * sc) * (1 - t) + .1)
            stamp(cov, np.concatenate(pts), np.concatenate(rad))
    dots = _mat_mask(gb, ("sand", "soil", "ground", "road", "stone", "rock"))
    if dots.any():
        dens = (.15 + D) * (.2 + .8 * near) * dots
        n = int(dens.sum() / (22 * sc * sc) * amount)
        ys, xs = np.nonzero(dots)
        if n and len(ys):
            p = dens[ys, xs].astype(np.float64)
            p /= p.sum()
            pick = rng.choice(len(ys), size=min(n, 12000), p=p)
            P = np.stack([ys[pick] + rng.uniform(-.5, .5, len(pick)), xs[pick] + rng.uniform(-.5, .5, len(pick))], -1)
            stamp(cov, P, rng.uniform(.45, .8, len(pick)) * sc)
    return cov
