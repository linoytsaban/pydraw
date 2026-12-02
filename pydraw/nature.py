"""Nature lane (wave 19, rule R15 of docs/research19/SYNTHESIS.md): landscape subjects drawn the way landscape
painters simplify them. Every behaviour has its own knob, default OFF until the lead turns it on:
PYDRAW_EXP nt_ridge=1 turns one on, nature=0 turns the whole lane off.

nt_ridge   mountains are designed ranges, not a comb of equal teeth (nature.md M1, V4; copy_land L1, L5, L8, L13;
           compute R6): 2-3 ranges in stepped depth (far within ~10 L* of the sky, each nearer range darker and more
           contrasted), ONE dominant peak 1.3-2x the next on a third, irregular gaps (CV >= .35), asymmetric slopes,
           an fBm ridge, a lit and a shadow face split on a wandering spine, gully / rib planes running down the
           slope, snow above one world altitude with a jagged line and fingers down the gullies (blue in shadow), and
           mist at the base of every range. A low dark forested foothill band reserves the near dark.
nt_cloud   a fair-weather sky in perspective: one base altitude, size and h/w by height above the horizon, 1 big +
           2-3 medium + 3-5 small far clouds (nature.md S2, copy_land L9, compute R5) - skies.paint_clouds.
nt_clump   oak / apple crowns as 4-6 clumps on limbs with sky holes and three values (nature.md T1-T2, compute R6)
           - concepts/core.draw_tree.
nt_water   reflections: light things mirror darker, dark things lighter (nature.md W1-W2) - world.reflect.
nt_pine    conifers as 5-8 uneven drooping tiers with a spire, a dark shelf under each tier, snow on every tier (T3, N1)
           - concepts/core.draw_pine.
nt_surf    a storm coast: dark rock blocks under the subject, surf and spray as the light group (W6, V3) -
           skies.plan.
nt_treeline far-shore trees as 1-3 scalloped group masses with gaps, lit caps and a dark base (T4) - world.shore_trees.

Sources for every range of numbers are cited at the constant that uses them.
"""
import math
import os

import numpy as np

_EXP = dict(kv.split("=") for kv in os.environ.get("PYDRAW_EXP", "").split(",") if "=" in kv)

DEFAULTS = {"nt_ridge": "0", "nt_cloud": "0", "nt_clump": "0", "nt_water": "0", "nt_pine": "0", "nt_treeline": "0", "nt_surf": "0"}   # the lead flips a knob to "1" here once numbers and a look say better


def on(name):
    if _EXP.get("nature", "1") == "0":
        return False
    return _EXP.get(name, DEFAULTS.get(name, "0")) not in ("0", "")


# ------------------------------------------------------------------ small helpers
def _mix(a, b, t):
    a, b = np.asarray(a, float), np.asarray(b, float)
    return a + (b - a) * np.clip(t, 0, 1)


def _noise1(x, seed):
    """smooth 1D value noise (x float array), 0..1"""
    i = np.floor(x).astype(np.int64)
    f = x - i
    f = f * f * (3 - 2 * f)

    def h(a):
        n = (a * 374761393 + seed * 668265263) & 0xFFFFFFFF
        n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
        return (n & 0xFFFF) / 65535.0
    return h(i) + (h(i + 1) - h(i)) * f


def _fbm1(x, seed, oct=5, H=.7):
    """1D fBm with Hurst exponent H (nature.md M1: midpoint displacement / fBm, H 0.6-0.8, 4-6 octaves)"""
    t, amp, tot = 0.0, 1.0, 0.0
    for o in range(oct):
        t = t + (_noise1(x * 2 ** o, seed + 31 * o) - .5) * amp
        tot += amp
        amp *= 2 ** -H
    return t / tot   # about -0.5..0.5


def _gaps(rng, n, cv_min=.35):
    """n irregular positive gaps (normalised to sum 1) whose coefficient of variation is at least cv_min
    (nature.md rule 4 / M1: gap CV >= 0.35; copy_land L8: references 0.45 and 0.58)"""
    best = None
    for _ in range(40):
        g = np.array([rng.lognormvariate(0, .55) for _ in range(n)])
        cv = g.std() / g.mean()
        if best is None or cv > best[0]:
            best = (cv, g)
        if cv >= cv_min:
            break
    g = best[1]
    return g / g.sum()


def _paint(cv, mask, C, y_off=0):
    """write colours C (h, w, 3) where mask (h, w) is set, into rows y_off.. of the canvas backdrop (ids stay 0)"""
    ys, xs = np.nonzero(mask)
    if not len(ys):
        return
    vals = C[ys, xs].tolist()
    lay = cv.layer
    cl = cv.cur_layer
    px = cv.px
    for y, x, c in zip((ys + y_off).tolist(), xs.tolist(), vals):
        p = px[y][x]
        p[0], p[1], p[2] = c
        if lay is not None:
            lay[y, x] = cl


def _rgb_L(c):
    """CIELAB L* of an sRGB triple (for keeping value steps honest)"""
    c = np.asarray(c, float) / 255.0
    c = np.where(c > .04045, ((c + .055) / 1.055) ** 2.4, c / 12.92)
    Y = .2126 * c[..., 0] + .7152 * c[..., 1] + .0722 * c[..., 2]
    return np.where(Y > .008856, 116 * np.cbrt(Y) - 16, 903.3 * Y)


# ------------------------------------------------------------------ nt_ridge: designed mountain ranges
def _peaks(rng, W, n, x_dom, h_dom, ratio):
    """peak list [(x, height)] for one range: the dominant one at x_dom, the others placed with irregular gaps on
    both sides, each at most h_dom / ratio (nature.md M1: dominant 1.3-2x the next; copy_land L8: 1.15-1.5x)"""
    out = [(x_dom, h_dom)]
    span_l, span_r = x_dom + W * .15, W * 1.15 - x_dom
    nl = max(1, int(round((n - 1) * span_l / (span_l + span_r))))
    nr = max(1, n - 1 - nl)
    for side, m, span in ((-1, nl, span_l), (1, nr, span_r)):
        g = _gaps(rng, m + 1)
        x = x_dom
        for k in range(m):
            x += side * span * g[k] * rng.uniform(.8, 1.0)
            # the first neighbour is the runner-up at exactly h_dom / ratio; the rest lower and varied
            out.append((x, h_dom / ratio * (1.0 if (k == 0 and side < 0) else rng.uniform(.55, .95))))
    return out


def _range_masks(W, top, rng, peaks, slope_lo, slope_hi, rough, seed):
    """silhouette per cone (front-most wins): returns owner (H, W) int (-1 = none), cones list with geometry"""
    ys = np.arange(top.shape[0], dtype=float)[:, None] + .5
    xs = np.arange(W, dtype=float)[None, :] + .5
    owner = np.full((top.shape[0], W), -1, int)
    cones = []
    # the tallest peak is furthest back; smaller spurs stand in front of its base and overlap it (nature.md M1:
    # ranges overlap; copy_land L8: at least one overlap, the middle peak sits behind the big one)
    order = sorted(range(len(peaks)), key=lambda i: -peaks[i][1])
    for rank, i in enumerate(order):
        px_, h = peaks[i]
        py = top.base - h
        # asymmetric slopes (nature.md M1: one side 25-40 deg, the other 40-60 deg; painters steepen them: dy/dx .55-1.4)
        sl, sr = rng.uniform(*slope_lo), rng.uniform(*slope_hi)
        if rng.random() < .5:
            sl, sr = sr, sl
        sil = py + np.where(xs < px_, (px_ - xs) * sl, (xs - px_) * sr)
        # rule: the ridge is fBm over the designed envelope (amplitude scales with the peak, M1)
        sil = sil + _fbm1(xs[0] / (W * .09), seed + i * 13)[None, :] * rough * h * 2
        m = ys >= sil
        owner[m] = i   # later (smaller, nearer) cones overwrite
        skew = rng.uniform(-.3, .3) + (.18 if sl > sr else -.18)   # the spine runs down toward the gentler side
        cones.append(dict(i=i, x=px_, y=py, h=h, sl=sl, sr=sr, skew=skew, rank=rank))
    return owner, {c["i"]: c for c in cones}


class _Top:
    def __init__(self, base, n):
        self.base, self.shape = base, (n,)


def ranges(cv, ctx, scene, rng, trace, snowy=False, lake=False):
    """nt_ridge: paint the mountain ranges between the sky and the ground (replaces scenes.mountains' comb loop).
    Returns True when it drew (the caller then skips its old loop)."""
    from .scenes import sky_colors, sky_at, _dawn
    W, H, y0 = cv.w, cv.h, int(ctx.y0)
    if y0 < H * .25:
        return False
    sx, sy = ctx.sun
    t = scene["time"]
    night, sunset = t == "night", t == "sunset"
    dawn = sunset and _dawn(scene)
    sun_right = sx >= W / 2
    top_c, hor_c = sky_colors(scene)
    hz = np.asarray(ctx.haze_color if getattr(ctx, "haze_color", None) is not None else hor_c, float)
    G = ctx.L.ground
    import zlib
    seed = (rng.randint(0, 99999) + zlib.crc32((scene.get("text") or "").encode())) % 99991
    base = y0 + 2
    rows = base + 1
    # --- the design: where the dominant peak stands and how tall (on a third, never the centre: nature.md M1
    # .25-.4 / .6-.75 W; C1 steelyard). Height: .26-.38 H above the base, clear of the frame top by >= 8% H (C2).
    left = rng.random() < .5
    if sunset and 0 <= sx < W and sy > y0 - H * .4:
        left = sx > W / 2   # a low sun in frame keeps its gap: the dominant peak stands on the other third (V3, C1)
    x_dom = W * (rng.uniform(.26, .4) if left else rng.uniform(.6, .74))
    h_dom = min(H * rng.uniform(.26, .38), base - H * .08)
    # --- palette by light family. day: rock, lit and shadow faces (Carlson slant planes: lit face +1 step, shadow
    # -1 step; nature.md V1); sunset/dawn: backlit ranges become silhouettes stepping toward the glow (V3);
    # night: dark violet silhouettes, the moon side barely lit (V3 night table: ground 12-28 L*)
    if night:
        rock_l, rock_s = np.array([40, 40, 66.]), np.array([24, 22, 42.])
        snow_l, snow_s = np.array([200, 212, 250.]), np.array([118, 128, 180.])   # after the night ground tint: L* 35-55 (V3)
        fol = np.array([14, 20, 26.])
    elif sunset and not dawn:
        rock_l, rock_s = np.array([150, 96, 120.]), np.array([96, 62, 104.])
        snow_l, snow_s = np.array([255, 206, 178.]), np.array([170, 140, 184.])
        fol = np.array([40, 32, 54.])
    elif dawn:
        rock_l, rock_s = np.array([132, 108, 136.]), np.array([84, 76, 120.])
        snow_l, snow_s = np.array([255, 232, 222.]), np.array([142, 138, 190.])   # shadowed snow stays a mid value
        fol = np.array([52, 58, 80.])
    else:
        rock_l, rock_s = np.array([132, 124, 140.]), np.array([84, 82, 112.])
        snow_l = np.array([250, 251, 255.])
        snow_s = _mix(top_c, (226, 234, 248), .45)   # snow in shadow is the colour of the sky (nature.md M1, N1)
        fol = np.array([44, 78, 56.])
    fol_snow = None
    # a colour the prompt gave the mountains ("green mountains"; content lane's scene["setting_colors"]) is their
    # local colour; the plan keeps owning the value: lit / shadow faces keep their light-family brightness
    named = (scene.get("setting_colors") or {}).get("mountains") or (scene.get("setting_colors") or {}).get("mountain")
    if named:
        from .understanding import COLORS
        nc = COLORS.get(named) if isinstance(named, str) else named
        if nc is not None:
            nc = np.asarray(nc, float)
            for nm in ("rock_l", "rock_s"):
                c = locals()[nm]
                c2 = nc * (_rgb_L(c) / max(1.0, float(_rgb_L(nc))))
                if nm == "rock_l":
                    rock_l = _mix(c, c2, .75)
                else:
                    rock_s = _mix(c, c2, .75)
    if snowy:
        # trees in snow stay dark masses with white on their upper edges (nature.md N1; Hiroshige snow prints)
        fol = np.array([30, 52, 50.]) if not night else np.array([12, 18, 28.])
        fol_snow = np.array([236, 242, 252.]) if not night else np.array([120, 132, 176.])
    # --- three planes (nature.md V4: each plane back moves 30-40% of the remaining way to the sky colour;
    # copy_land L1: far = sky +-12 L*, near 25-40 L* darker): haze share, peak count, roughness, snow, contrast
    planes = [dict(a=.62, n=rng.randint(5, 7), hmul=rng.uniform(.55, .72), rough=.05, ratio=rng.uniform(1.0, 1.25),
                   xd=rng.uniform(.1, .9) * W, ribs=0),
              dict(a=.2, n=rng.randint(3, 5), hmul=1.0, rough=.07, ratio=rng.uniform(1.4, 1.9), xd=x_dom, ribs=3)]
    drawn = 0
    snow_alt = None
    for k, P in enumerate(planes):
        hd = h_dom * P["hmul"]
        peaks = _peaks(rng, W, P["n"], P["xd"], hd, P["ratio"])
        owner, cones = _range_masks(W, _Top(base, rows), rng, peaks, (.55, .85), (.9, 1.4), P["rough"], seed + 101 * k)
        if snow_alt is None or k == 1:
            # rule: snow lies above ONE world altitude (not a cap per peak): big peaks carry big fields, small ones
            # none; on the dominant it covers the top 22-35% (nature.md M1: top 15-35%); snowy scenes go lower
            snow_alt = h_dom * (1 - (rng.uniform(.4, .55) if snowy else rng.uniform(.22, .35)))
        ys = np.arange(rows, dtype=float)[:, None] + .5
        xs = np.arange(W, dtype=float)[None, :] + .5
        face_lit = np.zeros((rows, W), bool)
        gully = np.zeros((rows, W), bool)
        rib = np.zeros((rows, W), bool)
        front = np.zeros((rows, W), float)
        for i, c in cones.items():
            m = owner == i
            if not m.any():
                continue
            # the spine wanders down from the summit (nature.md M1: split each mountain along the ridge spine)
            dy = np.clip(ys - c["y"], 0, None)
            spine = c["x"] + dy * c["skew"] + _fbm1(ys[:, 0] / (H * .05), seed + i * 7 + k)[:, None] * c["h"] * .12 * (dy / c["h"]).clip(0, 1)
            lit = (xs >= spine) if sun_right else (xs < spine)
            face_lit |= m & lit
            front[m] = c["rank"] / max(1, len(cones) - 1)
            if P["ribs"] and c["h"] > hd * .45:
                # rule: gullies and ribs run down the slope from the flank (copy_land L13: 2-4 stripes that follow
                # the slope, one shadow notch; nature.md M1: at least one spur divides a face)
                for j in range(rng.randint(2, 4)):
                    side = rng.choice((-1, 1))
                    s = c["sl"] if side < 0 else c["sr"]
                    f = rng.uniform(.12, .55)
                    gx = c["x"] + side * f * c["h"] / s * rng.uniform(.5, .95)
                    gy = c["y"] + f * c["h"] * rng.uniform(.55, .9)
                    ln = c["h"] * rng.uniform(.3, .6)
                    dxdy = side * rng.uniform(-.25, .35)
                    w0 = W * rng.uniform(.012, .026)
                    tt = ((ys - gy) / ln)
                    cx_ = gx + (ys - gy) * dxdy
                    wd = w0 * (1 - tt) * (tt > 0) * (tt < 1)
                    band = (np.abs(xs - cx_) < wd) & m
                    (gully if j % 2 == 0 else rib)[...] |= band
        rng_m = owner >= 0
        if not rng_m.any():
            continue
        a = P["a"] * (.65 if night else 1.0)   # night: the horizon glow is darker than moonlit snow
        # values: lit / shadow faces, gullies one step into shadow on the lit face, ribs one step lighter on the shadow
        # face (copy_land L13 pixel: a 1-px middle step between lit and base)
        Cl, Cs = rock_l.copy(), rock_s.copy()
        if not night and not sunset:
            Cl = _mix(Cl, (255, 240, 210), .12)   # warm light, cool shadow (value_light_colour 3)
            Cs = _mix(Cs, top_c, .18)
        mid_l = _mix(Cl, Cs, .45)
        mid_s = _mix(Cs, Cl, .3)
        C = np.where(face_lit[..., None], Cl, Cs).astype(float)
        C = np.where((face_lit & gully)[..., None], mid_l, C)
        C = np.where((~face_lit & rib)[..., None], mid_s, C)
        # snow: above the altitude with a jagged line (fBm, 4-8% of the mountain height) and fingers down the gullies
        sline = base - snow_alt + _fbm1(xs[0] / (W * .05), seed + 9 + k)[None, :] * h_dom * .14
        snow = rng_m & (ys < sline)
        snow |= rng_m & gully & (ys < sline + h_dom * .22) & ~face_lit
        snow |= rng_m & rib & (ys < sline + h_dom * .12) & face_lit
        if k == 0:
            snow = rng_m & (ys < sline + h_dom * .05)   # far: one flat snow tone per face, no fingers (V4: 2 tones)
        S = np.where(face_lit[..., None], snow_l, snow_s)
        C = np.where(snow[..., None], S, C)
        # nearer spurs a touch darker than the big peak behind them (separation by value, not outline: L10)
        C = C * (1 - .05 * front[..., None] * (k == 1))
        # aerial perspective toward the sky colour at each row + the far plane's lower contrast (V4)
        skyrow = np.array([sky_at(scene, min(y, y0), y0) for y in range(rows)], float)[:, None, :]
        C = C + (skyrow * .5 + hz * .5 - C) * a
        # mist at the range base: the bottom 15-25% of each range height fades toward the haze (nature.md M1, V5)
        mist_h = hd * rng.uniform(.18, .26)
        km = np.clip((ys - (base - mist_h)) / mist_h, 0, 1)[..., None] * (.55 if k == 0 else .45)
        C = C + (hz - C) * km
        Cg = np.array(G((1.0, 1.0, 1.0)), float)   # the ground tint of the light (multiplicative)
        C = np.clip(C * Cg, 0, 255)
        _paint(cv, rng_m, C)
        drawn += int(rng_m.sum())
    # near foothills: a low dark band of forest (pine tips with irregular heights) that reserves the near dark
    # (copy_land L2: p5 <= 15 L*, the darkest darks in the near layer; the ansimuz pixel reference forest is L* 11)
    if not lake:
        fh = H * rng.uniform(.035, .06)
        xs1 = np.arange(W, dtype=float) + .5
        env = base - fh * (.55 + .45 * (_fbm1(xs1 / (W * .25), seed + 77) + .5))
        tips = np.zeros(W)
        x = -rng.uniform(0, 4)
        while x < W + 4:   # pine tips: heights vary (CV >= .2, nature.md T3), spacing irregular
            th = fh * rng.uniform(.25, .7)
            wd = max(1.5, th * rng.uniform(.35, .5))
            d = np.abs(xs1 - x)
            tips = np.maximum(tips, np.clip(th * (1 - d / wd), 0, None))
            x += wd * rng.uniform(.9, 1.8)
        top = env - tips
        ys = np.arange(rows, dtype=float)[:, None] + .5
        m = ys >= top[None, :]
        lit = np.zeros_like(m)
        if not snowy:
            # a lit edge of the tips toward the light, one step (pixel guidance: lit cap, nature.md 2.10)
            sh = 1 if sun_right else -1
            top2 = np.roll(top, sh)
            lit = m & (ys < top2[None, :] + max(1.0, H / 128))
        if snowy:
            lit = m & (ys < top[None, :] + max(1.0, H / 160))   # snow on every tip (N1: every upward surface)
        Cf = np.zeros((rows, W, 3)) + _mix(fol, hz, .12)
        Cf = np.where(lit[..., None], _mix(fol * 1.35, hz, .1) if fol_snow is None else fol_snow, Cf)
        _paint(cv, m, np.clip(Cf, 0, 255))
    trace.append("nature: designed ranges (dominant peak at %.2f W, %d planes, snow above one altitude%s)"
                 % (x_dom / W, len(planes), "" if lake else ", dark foothill forest"))
    return True


# ------------------------------------------------------------------ nt_cloud: a fair-weather sky in perspective
def fair_clouds(rng, W, H, y0, sx, sy, place, spheres_fn, haze_fn, trace):
    """nt_cloud: cumulus are a ceiling seen in perspective. All bases sit at ONE altitude, so a cloud's screen size
    is proportional to its base's height above the horizon e (0 horizon .. 1 top): width = (.06 + .36 e) W
    (copy_land L9: 22-33% W high in the sky, 5-12% W near the horizon), height / width = .25 + .5 e (compute R5),
    and the count is 1 big + 2-3 medium + 3-5 small far ones (nature.md S2: never 2-4 equal stamps; size CV >= .5).
    Returns [(spheres, base_y, haze)] for skies.paint_clouds."""
    out, placed = [], []
    bands = [(.62, .86, 1)] + [(.32, .55, rng.randint(2, 3))] + [(.08, .26, rng.randint(3, 5))]
    if place == "sky":
        bands[1] = (.3, .6, rng.randint(3, 4))
    for lo, hi, n in bands:
        for _ in range(n):
            for _try in range(12):
                e = rng.uniform(lo, hi)
                by = y0 * (1 - e)
                wid = W * (.06 + .36 * e) * rng.uniform(.8, 1.2)
                cx = rng.uniform(-.05, 1.05) * W
                # clouds keep off the sun / moon disc, and do not sit squarely on each other (they may overlap a little)
                if abs(cx - sx) < wid * .6 + H * .08 and abs(by - wid * .2 - sy) < H * .14:
                    continue
                if any(abs(cx - a) < (wid + b) * .42 and abs(by - c) < H * .05 + (wid + b) * .06 for a, c, b in placed):
                    continue
                placed.append((cx, by, wid))
                tall = (.25 + .5 * e) / .44 * rng.uniform(.85, 1.15)
                out.append((spheres_fn(cx, by, wid, tall), by, haze_fn(by)))
                break
    trace.append("nature: fair sky in perspective (%d clouds, one base altitude, size by height above the horizon)" % len(out))
    return out


# ------------------------------------------------------------------ nt_clump: a broadleaf crown as clumps with sky holes
def _clump_r(phi, r, seed):
    """clump outline radius at angle phi: a run of small bumps (nature.md T1: bump radius .08-.15 of the clump,
    amplitude 8-15%)"""
    return r * (1 + .3 * _fbm1(phi * 2.2 + seed * .37, seed, 3, .6) + .07 * np.cos(phi * 9 + seed))


def clump_crown(cv, ctx, inst, F, rng, leaf, trunk, barkpat, autumn=False, snow=False, palette=None, fruit=None):
    """nt_clump: an oak / generic broadleaf as a painter designs it (nature.md T1-T2; compute R6; Carlson "sky holes";
    Oga clumps with a lit cap and a dark undercut):
      - trunk tapering from a root flare (base 1.3-1.6x the width at 1/3), splitting at .35-.5 of the height into 2-3
        limbs at +-20-45 deg; the crown starts at .3-.42 so 25-45% of the trunk shows;
      - 4-6 clumps (3-7 in the rule) with radii big-medium-small (1 : .7 : .45) on the limb tips, ragged outlines;
      - 2-5 sky holes (each 1-6% of the crown) in the upper half near the edge, where the limbs show through;
      - three values per clump (lit cap toward the light, mid body, dark cool undercut), a dark core where clumps
        overlap, lower clumps ~6 L* darker per tier, leaf-cluster breakup of the band edges."""
    L = ctx.L
    s = inst.h
    hw = min(inst.w / inst.h / 2 * .98, .55)
    vb = rng.uniform(.22, .3)                     # crown bottom (trunk visible 25-45%, T1)
    a, b = hw, (1 - vb) / 2                       # crown half-axes in tree-height units
    vc = vb + b
    # --- skeleton: split height and limb tips (T1)
    vs = rng.uniform(.35, .5)
    nl = rng.choice((2, 3, 3))
    angs = sorted(rng.uniform(20, 45) * (1 if i % 2 else -1) + (0 if nl == 2 else (i - 1) * 4) for i in range(nl))
    if nl == 3:
        angs[1] = rng.uniform(-8, 8)
    tips = []
    for ag in angs:
        t = math.radians(ag)
        d = rng.uniform(.42, .7)
        tips.append((math.sin(t) * a * d * 1.5, vc + math.cos(t) * b * d * .8 - b * .1))
    # --- clumps: limb tips + a top clump + 1-2 small edge clumps; radii big-medium-small (1 : .7 : .45), sized so
    # the union fills most of the crown ellipse (convexity .70-.88, T1)
    R0 = .56 * math.sqrt(a * b)
    cl = [(tu, tv) for tu, tv in tips] + [(rng.uniform(-.15, .15) * a, vc + b * rng.uniform(.3, .45))]
    for _ in range(rng.randint(1, 2)):
        side = rng.choice((-1, 1))
        cl.append((side * a * rng.uniform(.35, .5), vc - b * rng.uniform(.15, .4)))   # low shoulder clumps fill the crown base
    sizes = [1.0, .82, .72, .6, .5, .45, .42][:len(cl)]
    rng.shuffle(sizes)
    clumps = []
    for (cu, cv_), k in zip(cl, sizes):
        r = R0 * k * rng.uniform(.9, 1.1)
        # keep every clump inside the crown box
        cu = max(-a + r * .8, min(a - r * .8, cu))
        cv_ = max(vb + r * .7, min(1 - r * .9, cv_))
        clumps.append((cu, cv_, r, rng.randint(0, 999)))
    tw = rng.uniform(.05, .068)                   # trunk half-width at 1/3
    F.taper([(0, 0), (rng.uniform(-.01, .01), vs * .5), (0, vs)], tw * 1.0, tw * .8, trunk, barkpat)
    F.ell(0, .012, tw * rng.uniform(1.4, 1.6), .028, trunk, pattern=barkpat)   # root flare (T1: 1.3-1.6x)
    for (tu, tv, _r, _s) in clumps:               # every clump hangs on a limb that ends inside it (no floating clumps)
        F.taper([(0, vs), ((tu * .5), (vs + tv) / 2 + .02), (tu, tv)], tw * .62, tw * .3, trunk, barkpat)
    clumps.sort(key=lambda c: -c[1])              # upper clumps first: lower, nearer ones overlap them
    # --- raster in screen space over the crown box
    X0, Y0 = F.P(-a - R0 * .4, 1.02)
    X1, Y1 = F.P(a + R0 * .4, vb - R0 * .3)
    x0, y0_, x1, y1 = int(math.floor(min(X0, X1))), int(math.floor(min(Y0, Y1))), int(math.ceil(max(X0, X1))), int(math.ceil(max(Y0, Y1)))
    x0, y0_ = max(0, x0), max(0, y0_)
    x1, y1 = min(cv.w - 1, x1), min(cv.h - 1, y1)
    if x1 <= x0 or y1 <= y0_:
        return False
    gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + .5, np.arange(y0_, y1 + 1) + .5)
    U = (gx - F.x) * F.f / s
    V = (F.y - gy) / s
    owner = np.full(U.shape, -1, int)
    cover = np.zeros(U.shape, int)
    lu = np.zeros(U.shape); lv = np.zeros(U.shape)
    for i, (cu, cv_, r, sd) in enumerate(clumps):
        du, dv = U - cu, V - cv_
        phi = np.arctan2(dv, du)
        rr = _clump_r(phi, r, sd)
        m = np.hypot(du, dv) < rr
        cover += m
        owner[m] = i
        lu[m], lv[m] = du[m] / r, dv[m] / r
    inside = owner >= 0
    if not inside.any():
        return False
    crown = inside.copy()
    # --- sky holes: 2-5 small ellipses fully inside the crown, upper half, near the edge (T1: 1-6% of the crown each)
    area = inside.sum()
    nh = rng.randint(2, 4)
    holes = 0
    for _ in range(40):
        if holes >= nh:
            break
        th = rng.uniform(.15, .85) * math.pi
        rad = rng.uniform(.6, .85)
        hu, hv = math.cos(th) * a * rad, vc + math.sin(th) * b * rad
        hr = math.sqrt(area * rng.uniform(.006, .016) / math.pi) / s   # tree units
        hm = np.hypot((U - hu) / (hr * rng.uniform(.8, 1.4)), (V - hv) / hr) < 1
        hm |= np.hypot((U - hu - hr * rng.uniform(-.9, .9)), (V - hv - hr * rng.uniform(-.7, .2))) < hr * .7   # irregular
        ring = np.hypot(U - hu, V - hv) < hr * 2.2
        if hm.sum() < 2 or not (inside[ring].mean() > .97):
            continue
        inside &= ~hm
        holes += 1
    hole = crown & ~inside
    # --- three values per clump (T2)
    sun_r = 1.0 if L.d[0] > 0 else -1.0
    lx, ly = .55 * sun_r, .83
    n = _fbm1(gx[0] * .9 + gy[:, :1] * 1.7, inst.k * 13 + 5, 3, .5)   # leaf-cluster breakup of the band edges
    sdot = lu * lx * F.f + lv * ly + n * .9
    tier = np.zeros(U.shape)
    order = {i: k for k, i in enumerate(sorted(range(len(clumps)), key=lambda i: -clumps[i][1]))}
    for i in range(len(clumps)):
        tier[owner == i] = order[i] / max(1, len(clumps) - 1)
    band = np.where(sdot > .38, 0, np.where((lv < -.35 + n * .5) | ((cover >= 2) & (sdot < .05)), 2, 1))
    pal = palette or [leaf]
    base = np.zeros(U.shape + (3,)) + np.asarray(leaf, float)
    if len(pal) > 1:
        for i in range(len(clumps)):
            base[owner == i] = pal[i % len(pal)]
    C = np.zeros(U.shape + (3,))
    for bi, (face, toward) in enumerate(((.98, (255, 236, 160)), (.6, None), (.26, (40, 58, 110)))):
        m = band == bi
        if not m.any():
            continue
        cols = {}
        for key in map(tuple, np.unique(base[m].round(), axis=0)):
            c = np.asarray(L.flat(key, face), float)
            if toward is not None:
                c = _mix(c, toward, .16 if bi == 0 else .22)
            cols[key] = c
        bb = base[m].round()
        out = np.zeros((m.sum(), 3))
        for key, c in cols.items():
            out[(bb == key).all(-1)] = c
        C[m] = out
    C = C * (1 - .14 * tier[..., None])           # lower clumps ~6 L* darker per tier (T2)
    if snow:
        capm = inside & (lv > .55 - n * .3) & (band == 0) | inside & (lv > .78)
        C[capm] = (242, 246, 252)
    # a sky hole is the backdrop (and the limbs behind) one step darker, never pure sky (T1: -3 to -8 L*); painting it
    # as part of the tree keeps the pixel outline from ringing it like an eye
    ys_, xs_ = np.nonzero(hole)
    for yy, xx in zip(ys_.tolist(), xs_.tolist()):
        C[yy, xx] = np.asarray(cv.px[yy + y0_][xx + x0], float) * .84
    if fruit is not None:
        # fruit hangs inside the clumps, mostly on the lower half (apple tree)
        cand = np.argwhere(inside & (lv < .3) & (lv > -.8))
        for _ in range(min(9, len(cand) // 6)):
            yy, xx = cand[rng.randrange(len(cand))]
            for dy in (0, 1):
                for dx in (0, 1):
                    if 0 <= yy + dy < C.shape[0] and 0 <= xx + dx < C.shape[1] and inside[yy + dy, xx + dx]:
                        C[yy + dy, xx + dx] = fruit if (dx + dy) else _mix(fruit, (255, 255, 255), .3)
    C = np.clip(C, 0, 255)
    inside = crown

    def ins(x, y):
        xi, yi = int(x) - x0, int(y) - y0_
        return 0 <= yi < inside.shape[0] and 0 <= xi < inside.shape[1] and bool(inside[yi, xi])

    def col(x, y):
        return tuple(C[min(C.shape[0] - 1, int(y) - y0_), min(C.shape[1] - 1, int(x) - x0)])
    cv.fill(ins, (x0, y0_, x1 + 1, y1 + 1), col)
    inst._nt_crown = dict(clumps=len(clumps), holes=holes)
    return True


# ------------------------------------------------------------------ nt_pine: a conifer as stacked, uneven, drooping tiers
def pine(cv, ctx, inst, green, trunk, snow=False):
    """nt_pine (nature.md T3; Bob Ross fan-brush pine; Slynyrd / BJG pixel pines): a bare spire tip (.05-.12 of the
    height), then 5-8 tiers whose width grows downward with jitter (w_i = W (i/n)^.8 U(.85, 1.15)), each tier a drooping
    saw (tips 10-25 deg below horizontal) with left and right half-widths 5-20% different, the trunk showing in some
    gaps; three values: the lit side toward the light, the shade side, and a dark shelf under each tier's overhang.
    Snow lies on the upper edge of every tier (N1)."""
    L, h, x, y, rng = ctx.L, inst.h, inst.x, inst.y, inst.rng
    sun_r = L.d[0] > 0
    lite, shade, deep = L.flat(green, .95), L.flat(green, .42), L.flat(green, .2)
    lite = tuple(_mix(lite, (255, 236, 170), .1))
    deep = tuple(_mix(deep, (30, 40, 90), .2))
    from .shading import lit_capsule
    lit_capsule(cv, L, x, y, x, y - h * .3, h * .04, trunk)
    n = rng.randint(5, 8)
    spire = h * rng.uniform(.05, .12)
    top_y = y - h
    bot_y = y - h * rng.uniform(.12, .2)
    span = bot_y - (top_y + spire)
    Wmax = h * rng.uniform(.26, .34)
    tiers = []
    for i in range(1, n + 1):
        yb = top_y + spire + span * i / n + rng.uniform(-.15, .15) * span / n
        w = Wmax * (i / n) ** .8 * rng.uniform(.85, 1.15)
        asym = rng.uniform(.05, .2) * rng.choice((-1, 1))
        tiers.append((yb, w * (1 - asym), w * (1 + asym)))
    # spire
    cv.poly([(x, top_y), (x + h * .012, top_y + spire * 1.2), (x - h * .012, top_y + spire * 1.2)], shade)
    prev_yb = top_y + spire * .6
    for k, (yb, wl, wr) in enumerate(tiers):
        ytop = prev_yb - (yb - prev_yb) * rng.uniform(.25, .6)   # each tier starts up inside the one above (overlap)
        droop = math.tan(math.radians(rng.uniform(10, 25)))
        teeth = 2 + int((wl + wr) / (h * .09))
        pts_l, pts_r = [], []
        for side, wd, pts in ((-1, wl, pts_l), (1, wr, pts_r)):
            for j in range(teeth + 1):
                f = j / teeth
                tip = (j % 2 == 0)
                pts.append((x + side * wd * f, yb + (wd * f * droop * .5 if tip else -h * .02 * f) + (h * .01 if tip else 0)))
        left = [(x, ytop)] + pts_l[::-1][:-1] + [(x, yb)]
        right = [(x, ytop)] + pts_r[::-1][:-1] + [(x, yb)]
        cv.poly(left, shade if sun_r else lite)
        cv.poly(right, lite if sun_r else shade)
        # the dark shelf: the next tier's top part sits in this tier's shadow (drawn as this tier's lower band)
        band = max(1.0, (yb - ytop) * .22)
        cv.poly([(x - wl * .85, yb - band * .2), (x + wr * .85, yb - band * .2), (x + wr * .6, yb + band), (x - wl * .6, yb + band)],
                deep, alpha=.55)
        if snow:
            # snow on the upper face of each tier: a white wedge from the tip along both slopes, thicker near the trunk
            sw = (yb - ytop) * .28
            cv.poly([(x, ytop - .5), (x + wr * .55, ytop + (yb - ytop) * .55), (x + wr * .45, ytop + (yb - ytop) * .55 + sw * .4),
                     (x, ytop + sw), (x - wl * .45, ytop + (yb - ytop) * .55 + sw * .4), (x - wl * .55, ytop + (yb - ytop) * .55)],
                    (240, 244, 252), alpha=.95)
        prev_yb = yb
    return True


# ------------------------------------------------------------------ nt_treeline: far trees as group masses
def treeline_groups(cv, ctx, scene, rng, keep, colors, night=False):
    """nt_treeline (nature.md T4; Carlson "a group of trees is one mass", Payne group mass): the far shore's trees merge
    into 1-3 group masses with a scalloped top (bump widths varied, CV >= .3) and a straight soft bottom on the
    waterline, with one or two gaps across the line; each bump has a lit cap toward the sun, the mass a darker base
    band (self-shadow), the whole line pulled toward the haze (V4). Returns the number of groups."""
    W, H, y0 = cv.w, cv.h, int(ctx.y0)
    u = H / 128.0
    sun_right = ctx.sun[0] >= W / 2
    hz = np.asarray(ctx.haze_color, float)
    ng = rng.choice((1, 2, 2, 3))
    g = _gaps(rng, ng + 1, .3)
    gap_w = W * rng.uniform(.06, .16)
    segs, x = [], -W * .05
    total = W * 1.1 - gap_w * (ng - 1)
    for k in range(ng):
        w = total * (g[k] + g[-1] / ng)
        segs.append((x, x + w))
        x += w + gap_w * rng.uniform(.6, 1.4)
    xs = np.arange(W) + .5
    top = np.full(W, np.inf)
    lit = np.zeros(W, bool)
    bumps = 0
    for a, b in segs:
        hmax = rng.uniform(6, 11) * u
        x = a
        while x < b:
            r = rng.uniform(2.2, 5.5) * u
            hb = hmax * rng.uniform(.55, 1.0) * (.6 + .4 * math.sin(math.pi * min(1, max(0, (x - a) / max(1, b - a)))))
            d = (xs - x) / r
            prof = np.where(np.abs(d) < 1, y0 - hb + r * (1 - np.sqrt(np.clip(1 - d * d, 0, 1))), np.inf)
            top = np.minimum(top, prof)
            x += r * rng.uniform(.9, 1.5)
            bumps += 1
    base_c = np.asarray(colors[0], float)
    if night:
        base_c = base_c * .45
    base_c = _mix(base_c, hz, .3)
    lit_c = _mix(base_c * 1.25, (250, 240, 190), .15)
    dark_c = _mix(base_c * .72, (40, 50, 90), .1)
    G = ctx.L.ground
    sh = 1 if sun_right else -1
    for xi in range(W):
        t = top[xi]
        if not np.isfinite(t):
            continue
        y_top = int(max(0, math.floor(t)))
        # the lit cap: the bump's upper edge on the sun side (the profile rises toward the sun)
        nb = top[min(W - 1, max(0, xi + sh))]
        sunward = np.isfinite(nb) and nb <= t
        for y in range(y_top, y0 + 1):
            if y >= H or cv.ids[y][xi]:
                continue
            k = (y - t) / max(1.0, y0 - t)
            if y - t < 1.6 * u and sunward:
                c = lit_c
            elif k > .72:
                c = dark_c
            else:
                c = base_c
            p = cv.px[y][xi]
            p[0], p[1], p[2] = G(tuple(c))
            keep.add((y, xi))
    return ng, bumps


# ------------------------------------------------------------------ nt_surf: a storm coast is dark rock + white surf
SEA_PLACES = {"beach", "sea", "ocean", "coast", "harbor", "harbour", "water", "lake"}


def storm_coast(cv, ctx, scene, insts, trace):
    """nt_surf (nature.md W6, V3 storm table, N2; copy diagnosis w16_52): in a storm on the coast the brightest values
    are surf and spray, never the sand. The standing subject (lighthouse, tower, house) gets a mass of dark rock under
    it - 3-5 blocks, each a flattened 5-8 sided polygon (w/h 1.3-2.5) with a lit top plane, a mid front and a dark
    shadow plane (R1 rock planes) - and surf bursting against the rock: white spray clusters 5-15% H tall on the
    windward side plus broken foam lines at the rock foot. Drawn after the storm sea and the weather (skies.plan), in
    front of the subject's foot (the subject stands ON the rock; those pixels become backdrop). Runs only when the
    prompt names a storm (or rough sea) on the coast / sea."""
    from .atmos import stormy, toks
    tk = toks(scene)
    if not (stormy(scene) or tk & {"waves", "rough", "crashing", "surf", "gale"}):
        return False
    if scene.get("place") not in SEA_PLACES and not tk & {"coast", "sea", "ocean", "shore", "cliff", "cliffs"}:
        return False
    subj = [it for it in insts if getattr(it, "ent", None) == 0 and hasattr(it, "x") and getattr(it, "pose", None) != "flying"]
    if not subj:
        return False
    it = subj[0]
    W, H = cv.w, cv.h
    import random as _r
    import zlib
    rng = _r.Random(zlib.crc32((scene.get("text") or "").encode()) + 17)
    night = scene.get("time") == "night"
    sun_r = ctx.L.d[0] > 0
    sd = 1 if sun_r else -1
    G = ctx.L.ground
    top_c = np.array((92, 90, 98.)) if not night else np.array((44, 46, 60.))
    face = top_c * .62
    shade = top_c * .34
    span = max(it.w * rng.uniform(2.0, 2.8), W * .26)
    cx = it.x + rng.uniform(-.12, .12) * span
    yb = it.y + H * rng.uniform(.03, .06)        # the rocks' foot in the water, below the subject's base
    prev = cv.cur_id
    # the coast itself: storm sea from the horizon to the frame bottom (no bright sand under a storm, V3); the subject
    # stands on its own rock (Brehat / Hiroshige coast pictures); rain re-laid over the sea (N2: thin slanted
    # streaks, 2-4% cover, a step above the water)
    A = np.asarray(cv.px, float)
    I = np.asarray(cv.ids, np.int64)
    y0 = int(ctx.y0)
    if H - y0 > 3:
        from .atmos import storm_sea
        storm_sea(A, I, cv, ctx, scene, [], (y0 + 1, H), rng)
        k = int(W * (H - y0) * .02 / max(1, H * .05))
        for _ in range(k):
            x, y = rng.uniform(0, W), rng.uniform(y0, H)
            ln = H * rng.uniform(.03, .07)
            for j in range(int(ln)):
                xx, yy = int(x + j * .18), int(y + j)
                if 0 <= xx < W and 0 <= yy < H and I[yy, xx] == 0:
                    A[yy, xx] = A[yy, xx] * .55 + np.array((190, 198, 210.)) * .45
        cv.px = A.tolist()
    cv.cur_id = 0
    blocks = []
    nb = rng.randint(3, 5)
    for k in range(nb):
        bw = span * (rng.uniform(.4, .6) if k == 0 else rng.uniform(.18, .34))   # 1 big + smaller ones leaning on it
        bh = bw / rng.uniform(1.3, 2.5)
        bx = cx + (0 if k == 0 else rng.uniform(-.5, .5) * span)
        by = yb + (0 if k == 0 else rng.uniform(-.2, .6) * bh * .4)
        blocks.append((bx, by, bw, bh))
    blocks.sort(key=lambda b: b[1])
    for bx, by, bw, bh in blocks:
        n = rng.randint(5, 8)
        pts = []
        for j in range(n):
            a = math.pi + math.pi * j / (n - 1)
            pts.append((bx + math.cos(a) * bw * .5 * rng.uniform(.85, 1.05), by + math.sin(a) * bh * rng.uniform(.8, 1.0)))
        pts += [(bx + bw * .5, by + 1), (bx - bw * .5, by + 1)]
        cv.poly(pts, G(tuple(face)))
        # shadow plane on the side away from the light, the lit top plane as a flat cap
        cv.poly([(bx, by - bh * .9), (bx - sd * bw * .5, by - bh * .2), (bx - sd * bw * .5, by + 1), (bx - sd * bw * .05, by + 1)], G(tuple(shade)))
        cv.poly([(bx - bw * .32, by - bh * .78), (bx + bw * .05 * sd, by - bh * 1.0), (bx + bw * .36, by - bh * .7),
                 (bx + bw * .02, by - bh * .62)], G(tuple(top_c)))
        cv.capsule(bx - bw * .5, by, bx + bw * .5, by, max(.6, H / 200), G(tuple(shade * .6)))   # darkest at the contact
    # surf: spray bursting up the windward side and a broken foam line at the foot (the light group of a storm)
    foam = np.array((236, 240, 242.)) if not night else np.array((170, 182, 200.))
    foam2 = foam * .84
    side = -sd if rng.random() < .7 else sd
    ftop = H * rng.uniform(.06, .13)
    for k in range(rng.randint(9, 15)):
        t = rng.random()
        x = cx + side * span * rng.uniform(.15, .65)
        y = yb - ftop * t ** .7
        r = H * rng.uniform(.012, .028) * (1.2 - .6 * t)
        cv.ellipse(x, y, r * rng.uniform(1.0, 1.6), r, tuple(foam if rng.random() < .65 else foam2))
    x = cx - span * .7
    while x < cx + span * .7:
        ln = W * rng.uniform(.02, .06)
        cv.capsule(x, yb + H * .006, x + ln, yb + H * .006 + rng.uniform(-1, 1), max(.6, H / 160), tuple(foam))
        x += ln + W * rng.uniform(.01, .04)
    cv.cur_id = prev
    trace.append("nature: storm coast - %d dark rock blocks under the subject, surf and spray as the light group" % nb)
    return True
