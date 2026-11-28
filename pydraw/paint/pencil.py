"""Graphite pencil and charcoal from the G-buffer (wave 15, paint lane).

How a draughtsman builds a tonal pencil drawing, and the rule for each step:
  1. light construction lines: the subject's contours drawn lightly twice, a little off each other (searching lines)
  2. the contour: silhouette lines darker and heavier where the eye goes and in shadow, lost where both sides are lit
  3. tone by hatching: a first layer of parallel strokes (the hand's natural diagonal) over everything darker than
     the light; a second layer crossed at ~35 deg in the half-tones; a third denser layer in the core shadows. Each
     object keeps its own hatch angle (a little off the others) so shapes separate; the ground is hatched flatter,
     the sky left as paper. Strokes are broken into dashes of varying length and pressure with tapered ends.
  4. graphite only marks the paper's tooth: a stroke's darkness is gated by the grain (peaks catch, valleys stay
     white), so tones look grainy, never like a digital grey
  5. blending stump in the darkest passages (soft smudged tone under the hatching); the lights stay paper
Charcoal = the same with broad soft strokes, a smudged tonal under-layer everywhere, deeper blacks, toned paper and
eraser-lifted highlights.
"""
import os
import numpy as np
from scipy import ndimage
from . import paper as PP
from .common import lum, smoothstep, region_blur, boundaries

_EXP = dict(kv.split("=") for kv in os.environ.get("PYDRAW_EXP", "").split(",") if "=" in kv)

PENCIL = dict(paper=(246, 243, 236), lead=(52, 54, 60), spacing=(4.0, 3.4, 2.6), thr=(.9, .68, .45), width=.5,
              dash=(14, 40), smudge=.35, grain=.55, contour=.85, charcoal=False)
CHARCOAL = dict(paper=(226, 218, 200), lead=(28, 26, 26), spacing=(6, 5, 4), thr=(.88, .66, .44), width=.5,
                dash=(10, 26), smudge=.85, grain=.7, contour=1.0, charcoal=True)


def _hash(a, b):
    v = np.sin(a * 12.9898 + b * 78.233) * 43758.5453
    return v - np.floor(v)


def render(G, seed=0, trace=None, preset="pencil"):
    trace = [] if trace is None else trace
    p = PENCIL if preset == "pencil" else CHARCOAL
    rng = np.random.default_rng(seed * 13 + 5)
    rgb = np.asarray(G["rgb"], np.float32)
    H, W = rgb.shape[:2]
    sc = W / 512.0
    obj = G["obj"]
    focal = np.clip(G["focal"] * 1.4, 0, 1).astype(np.float32)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    hor = float(G.get("horizon") or H / 2)
    # value plan: the drawing simplifies tone (region-wise blur), and a drawing is lighter than a photo
    V = lum(rgb) / 255.0
    night = float(np.clip((.42 - V.mean()) / .15, 0, 1))
    # a drawing has its own value range: stretch the scene's values to the sheet (a night scene is drawn as a
    # full-range drawing, darker overall, not as one flat dark tone)
    lo, hi = np.percentile(V, (2, 99.5))
    V = np.clip((V - lo) / max(hi - lo, .1), 0, 1) * (1 - .25 * night) + .0
    rmap = np.where(obj > 0, obj, -1 - (np.arange(H)[:, None] >= hor).repeat(W, 1))
    V = region_blur(V, rmap, 1.6 * sc)
    V = np.clip(V, 0, 1) ** .95
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    sky = (obj == 0) & (yy < hor)
    if "mat" in G:
        from ..gbuf import MAT
        sky |= np.isin(G["mat"], [MAT["sky"], MAT["cloud"]]) & (obj == 0)
    V = np.where(sky, 1 - (1 - V) * (.45 + .25 * night), V)          # the sky stays mostly paper (not at night)
    # a sketch is finished where the eye goes and fades out toward the edges of the sheet (vignetted study); the
    # subject is drawn a step darker than its surroundings so it separates
    edge_fade = np.clip(np.minimum(np.minimum(xx, W - xx), np.minimum(yy, H - yy)) / (W * .16), 0, 1)
    fo = np.clip(np.maximum(focal, .25) * (.4 + .6 * edge_fade), 0, 1)
    # a draughtsman shades the FORM, not the local colour: on objects the value is mostly the key light on the volume
    lm = np.clip(((G["lightmap"] if "lightmap" in G else np.full((H, W), .75)) - .5) * 2, 0, 1)
    Vf = np.clip(.42 + .58 * V, 0, 1) * (.3 + .85 * lm ** .8)   # lit side left near paper, the turn and core shadow hatched
    V = np.where(obj > 0, Vf * (.9 + .1 * (1 - focal)), 1 - (1 - V) * (.22 + .4 * fo))
    grain = PP.cold_press(H, W, rng, scale=.55 * sc) if not p["charcoal"] else PP.canvas_weave(H, W, rng, 2.6 * sc) * .5 + PP.cold_press(H, W, rng, .7 * sc) * .5
    tooth = smoothstep(.2, .75, grain)
    # per-region hatch angle: the hand's diagonal, each object a little different, the ground flatter
    base = np.deg2rad(rng.uniform(52, 62))
    ang = np.full((H, W), base, np.float32)
    for oid in np.unique(obj):
        if oid == 0:
            continue
        ang[obj == oid] = base + np.deg2rad(((oid * 37) % 29) - 14)
    ground = (obj == 0) & (yy >= hor)
    ang[ground] = np.deg2rad(rng.uniform(8, 16))
    nzv = PP.fbm(H, W, 40 * sc, rng, 3)
    # the form's bulge toward the viewer (pseudo-normal z) bends each object's hatch lines round it (Winkenbach-Salesin)
    nzf = G["normal"][..., 2] if "normal" in G else np.ones((H, W), np.float32)
    bow = np.where(obj > 0, ndimage.gaussian_filter(np.clip(nzf, 0, 1), 2 * sc), 0) * 7 * sc
    for oid in np.unique(obj):
        if oid:
            ys = np.nonzero(obj == oid)[0]
            bow[obj == oid] *= np.clip((ys.max() - ys.min()) / (60 * sc), .3, 1.5)
    D = np.zeros((H, W), np.float32)               # graphite darkness 0..1
    noise_t = (PP.fbm(H, W, 22 * sc, rng, 3) - .5) * .12
    for k, (sp, thr) in enumerate(zip(p["spacing"], p["thr"])):
        a = ang + np.deg2rad((0, -38, 52)[k])
        sp = sp * sc
        u = xx * np.cos(a) + yy * np.sin(a)          # along the stroke
        v = -xx * np.sin(a) + yy * np.cos(a)         # across: stroke index
        v = v + (nzv - .5) * 3 * sc                  # the hand wavers
        v = v + bow * (1.0 if k == 0 else -.7)       # cross-contour: the hatching bows over the volume
        li = np.floor(v / sp)
        fr = v / sp - li
        dl = rng.uniform(*p["dash"]) * sc
        off = _hash(li, k + 1.0) * dl
        si = np.floor((u + off) / dl)
        t = (u + off) / dl - si                       # position along the dash 0..1
        keep = _hash(li * 1.7 + k, si) > .12          # a few gaps
        press = .55 + .45 * _hash(li + 3.1, si * 1.3 + k)
        taper = np.clip(np.minimum(t, 1 - t) / .18, 0, 1)
        w = p["width"] * (.7 + .6 * press)
        line = np.clip(1 - np.abs(fr - .5) / (w * .5 + 1e-3), 0, 1)
        line = line * keep * press * (.35 + .65 * taper)
        tone = smoothstep(0, .18, thr - V + noise_t)   # how far below this layer's threshold
        D = np.maximum(D, line * tone * (.75 + .12 * k)) + line * tone * .18
    D = np.clip(D, 0, 1)
    if p["charcoal"]:
        # charcoal powder spreads: the strokes are rubbed half into a soft tone with the side of the hand
        D = .45 * D + .55 * ndimage.gaussian_filter(D, 1.6 * sc)
    # tonal under-layer: the side of the lead laid softly under the hatching so the values read at a distance
    # (a hatch-only drawing reads half as dark as its plan once reduced)
    ul = np.clip(1 - V - .12, 0, 1) * np.where(obj > 0, .55, .25)
    ul = ndimage.gaussian_filter(ul, 1.2 * sc)
    D = 1 - (1 - D) * (1 - ul * (.8 + .2 * tooth))
    # blending stump: soft graphite in the darks
    sm = ndimage.gaussian_filter(np.clip(.62 - V, 0, 1) * 1.4, 2.5 * sc)
    D = 1 - (1 - D) * (1 - p["smudge"] * sm)
    if p["charcoal"]:
        D = 1 - (1 - D) * (1 - .6 * ndimage.gaussian_filter(np.clip(.85 - V, 0, 1), 4 * sc))
    # contours: searching construction lines + the contour proper (silhouette, part edges)
    E = (G["edge"] > 0) if "edge" in G else np.zeros((H, W), bool)
    # backdrop shapes (hills, clouds, sun, far houses) have no ids: their contours come from value steps
    L0 = ndimage.gaussian_filter(lum(rgb) / 255.0, 1.2 * sc)
    gm = np.hypot(*np.gradient(L0)) / sc
    be = (gm > np.where(obj == 0, .02, .032)) & (gm >= ndimage.maximum_filter(gm, size=3) * .999)   # + windows, doors, markings inside objects
    E = E | be
    # the horizon: one confident structure line across the open backdrop (a draughtsman's first line)
    hy = int(round(hor))
    outdoor = False
    if "mat" in G and 4 < hy < H - 4:
        from ..gbuf import MAT as _M
        outdoor = np.isin(G["mat"][max(0, hy - 4)], [_M["sky"], _M["cloud"], _M["rock"]]).mean() > .3
    if outdoor:
        hl = np.zeros((H, W), bool)
        hl[hy, :] = True
        E = E | (hl & (obj == 0))
    Ed = ndimage.binary_dilation(E, iterations=1) & ~sky
    shadowside = smoothstep(.75, .35, V)
    for j, (amp, wgt) in enumerate(((2.2, .3), (1.0, .7))):
        dx = ((PP.fbm(H, W, 50 * sc, rng, 2) - .5) * amp * 2 * sc).astype(int)
        dy = ((PP.fbm(H, W, 50 * sc, rng, 2) - .5) * amp * 2 * sc).astype(int)
        Es = E[np.clip(yy.astype(int) + dy, 0, H - 1), np.clip(xx.astype(int) + dx, 0, W - 1)]
        Es = ndimage.gaussian_filter(Es.astype(np.float32), (.6 if not p["charcoal"] else 1.1) * sc)
        brk = PP.fbm(H, W, (30 if j else 14) * sc, rng, 2) > (.16 if j else .45)
        wl = wgt * p["contour"] * np.where(obj > 0, .95 + .5 * np.maximum(focal, shadowside), .55 + .4 * focal)
        if j == 1:
            # the contour proper is ONE confident line: continuous on the subject, broken only away from the eye
            brk = brk | ((obj > 0) & (focal > .35)) | ndimage.binary_dilation(obj > 0, iterations=2)
            Es = np.maximum(Es, ndimage.gaussian_filter(ndimage.binary_dilation(E & (focal > .3), iterations=1).astype(np.float32), .5 * sc) * .8)
        D = np.maximum(D, np.clip(Es * 3.4, 0, 1) * np.minimum(brk * wl, 1))
    del Ed
    # the contour proper on the subject: one solid line along every object silhouette (no wobble, no breaks), heavier
    # in focus and on the shadow side; small dark marks inside (eyes, mouths, window panes) drawn as dark touches
    sil = boundaries(obj, 1) & (obj > 0) & ~sky
    sil = ndimage.gaussian_filter(sil.astype(np.float32), .55 * sc)
    D = np.maximum(D, np.clip(sil * 2.4, 0, 1) * (.55 + .4 * np.maximum(focal, shadowside)))
    Lr = lum(rgb) / 255.0
    dark = ((ndimage.gaussian_filter(Lr, 2.5 * sc) - Lr) > .09) & (obj > 0) & (focal > .25)
    D = np.maximum(D, ndimage.gaussian_filter(dark.astype(np.float32), .5 * sc) * .85)
    # graphite marks only the tooth
    D = D * (1 - p["grain"] * (1 - .6 * D) + p["grain"] * (1 - .6 * D) * tooth)   # hard pressure fills the tooth
    if p["charcoal"]:
        # eraser-lifted lights on the subject's lit side
        lm = G["lightmap"] if "lightmap" in G else np.zeros((H, W))
        lift = smoothstep(.82, .95, lm) * (obj > 0) * focal
        D = D * (1 - .8 * lift)
    paper = np.array(p["paper"], np.float32) / 255
    lead = np.array(p["lead"], np.float32) / 255
    sheet = paper[None, None] * (1 + (grain[..., None] - .5) * .05)
    # graphite has a faint sheen: the darkest marks are a touch lighter and bluer than ink
    out = sheet * (1 - D[..., None]) + lead[None, None] * D[..., None]
    trace.append("paint: %s drawing (3 hatch layers by value, contours, tooth-gated graphite, stump in the darks)" % preset)
    return np.clip(out * 255, 0, 255)
