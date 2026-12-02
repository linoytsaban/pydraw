"""figure.paint2: painted portraits on the shared shape stage (wave 20, styles lane). Pure code, CPU only.

knob st_paint (PYDRAW_EXP st_paint=1 turns it on; default OFF): style_paint.render sends oil / watercolor / gouache /
painted / acrylic / pastel portraits here instead of the wave-18 painter.

Order (WAVE20 method): design.design(fig) decides masses, designed shadow shapes and feature symbols FIRST; each
medium below only adds marks to that decision, never invents new values (marks last).
  oil       underpainting = the design with lost shadow-side edges (P-R5), then three brush passes coarse -> fine that
            sample the design and follow the form (P-R10, human-035): the shadow family thin, quiet, few large strokes
            with little colour change; the lights get the visible broken colour and the impasto (form-070); features
            restated crisp on top (the eyes and mouth keep their found edges, C6), canvas grain last.
  watercolor  white paper; wash 1 = local colour in the light family over the whole figure (paper reserved for the
            lightest lights, the highlight is the paper), wash 2 = ONE shadow glaze per material, hard-edged on angular
            planes and bled wet-in-wet on round ones, pooled (darker) at its edge; wash 3 = darks (hair pocket, eyes,
            nostrils, mouth); granulation in the shadows; a loose background wash around the head; the torso fades to
            paper at the bottom (an unfinished vignette, the watercolour convention).
  gouache   the design as flat opaque shapes (4-5 values per material, human-104), matte and a little chalky, the
            edges dry-brushed (broken, not blurred), broad flat brush marks in the ground and the clothes.
Shared rules: human-003 lint list (state the blacks, no pecky marks, no consistent grey), P-R1 (face < 5% of the
picture's top-3% values: the lightest light is reserved, here the highlight dots and the paper), P-R9 (skin shadows
olive / brown), form-070.
"""
import math
import numpy as np
from scipy import ndimage as ndi

from . import design as DS
from . import kit as K

F32 = np.float32


def knob(name, default="0"):
    from . import knob as _k
    return _k(name, default)


def active():
    return knob("st_paint", "0") not in ("0", "", "off")


# --------------------------------------------------------------------------------------------- noise
def vnoise(H, W, cell, rng):
    gh, gw = int(H / cell) + 3, int(W / cell) + 3
    g = rng.random((gh, gw)).astype(F32)
    return ndi.map_coordinates(g, np.mgrid[0:H, 0:W].astype(F32) / cell, order=3, mode="nearest").astype(F32)


def fbm(H, W, cell, rng, oct=4):
    out = np.zeros((H, W), F32)
    a, tot = 1.0, 0.0
    for o in range(oct):
        out += a * vnoise(H, W, max(1.0, cell / 2 ** o), rng)
        tot += a
        a *= .5
    return out / tot


# --------------------------------------------------------------------------------------------- brush strokes
class Brush:
    """a stroke painter: each stroke follows the flow field from its centre (a short curve), its colour is sampled
    from the reference at the centre (+ jitter in Lab), bristle streaks across its width, tapered ends, clipped to the
    region it starts in unless the edge there is designed lost (D.soft)."""

    def __init__(self, cv, ref, D, rng):
        self.cv, self.ref, self.D, self.rng = cv, ref, D, rng
        self.S = cv.shape[0]
        self.height = np.zeros(cv.shape[:2], F32)
        self.bristle = rng.random(256).astype(F32)

    def path(self, x, y, length, step):
        fl = self.D.flow
        S = self.S
        pts = [(x, y)]
        for sgn in (1, -1):
            px, py = x, y
            prev = None
            seq = []
            for _ in range(max(1, int(length / 2 / step))):
                a = fl[int(np.clip(py, 0, S - 1)), int(np.clip(px, 0, S - 1))]
                d = np.array([math.cos(a), math.sin(a)]) * sgn
                if prev is not None and d @ prev < 0:
                    d = -d
                px, py = px + d[0] * step, py + d[1] * step
                prev = d
                seq.append((px, py))
            pts = (seq[::-1] + pts) if sgn < 0 else (pts + seq)
        return np.asarray(pts, F32)

    def stroke(self, P, w, col, alpha, clip_reg=None, lost=0.0, impasto=0.0, bristle=.35, fam0=None):
        S = self.S
        r = w / 2
        x0, y0 = int(max(0, P[:, 0].min() - r - 2)), int(max(0, P[:, 1].min() - r - 2))
        x1, y1 = int(min(S, P[:, 0].max() + r + 3)), int(min(S, P[:, 1].max() + r + 3))
        if x1 <= x0 or y1 <= y0:
            return
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(F32) + .5
        if len(P) > 13:                       # at most 12 segments for the distance (vectorised over segments)
            P = P[np.unique(np.linspace(0, len(P) - 1, 13).round().astype(int))]
        A, Bp = P[:-1], P[1:]
        ba = Bp - A
        L2 = (ba ** 2).sum(1) + 1e-9
        seg = np.sqrt(L2)
        cum0 = np.concatenate([[0.0], np.cumsum(seg)[:-1]])
        tot = float(seg.sum()) + 1e-6
        px = xx[None] - A[:, 0, None, None]
        py = yy[None] - A[:, 1, None, None]
        h = np.clip((px * ba[:, 0, None, None] + py * ba[:, 1, None, None]) / L2[:, None, None], 0, 1)
        dx = px - h * ba[:, 0, None, None]
        dy = py - h * ba[:, 1, None, None]
        d = np.hypot(dx, dy)
        k = np.argmin(d, 0)
        ii = np.arange(d.shape[1])[:, None], np.arange(d.shape[2])[None, :]
        best = d[k, ii[0], ii[1]]
        tpar = (cum0[k] + h[k, ii[0], ii[1]] * seg[k]) / tot
        cross = (dx[k, ii[0], ii[1]] * -ba[k, 1] + dy[k, ii[0], ii[1]] * ba[k, 0]) / seg[k]
        taper = np.clip(np.minimum(tpar, 1 - tpar) / .18, 0, 1) ** .7
        rr = r * (.55 + .45 * taper)
        cov = np.clip(rr + .5 - best, 0, 1)
        if bristle:
            idx = ((cross / max(r, 1) * 22 + self.rng.integers(0, 200)) % 255).astype(int)
            br = self.bristle[idx]
            cov = cov * (1 - bristle + bristle * (.4 + .6 * br) * (.6 + .4 * (1 - tpar)))
        if clip_reg is not None:
            reg = self.D.reg[y0:y1, x0:x1]
            ok = (reg == clip_reg).astype(F32)
            if fam0 is not None:            # stay inside the designed family (shapes first, marks last)
                ok = ok * (np.abs(self.D.fam[y0:y1, x0:x1] - fam0) < .5)
            if lost > 0:
                ok = np.maximum(ok, np.clip(self.D.soft[y0:y1, x0:x1] * 2 * lost, 0, 1))
            cov = cov * ok
        a = (cov * alpha)[..., None]
        self.cv[y0:y1, x0:x1] = self.cv[y0:y1, x0:x1] * (1 - a) + np.asarray(col, F32) * a
        if impasto:
            self.height[y0:y1, x0:x1] = np.maximum(self.height[y0:y1, x0:x1] * (1 - cov * .5), cov * impasto)

    def layer(self, where, radius, length, alpha, jit, density=1.0, err=None, lost=.5, impasto=0.0, bristle=.35,
              dark_quiet=True, regs=None, keep_fam=True):
        """one pass: centres on a jittered grid of ~radius spacing inside `where`, shuffled (painters do not paint in
        raster order); optional error gate (Hertzmann): only where the canvas still differs from the reference"""
        S = self.S
        sp = max(1.5, radius * 1.1 / max(.3, density))
        ys, xs = np.mgrid[0:S:sp, 0:S:sp]
        xs = (xs + self.rng.uniform(0, sp, xs.shape)).ravel()
        ys = (ys + self.rng.uniform(0, sp, ys.shape)).ravel()
        keep = where[np.clip(ys.astype(int), 0, S - 1), np.clip(xs.astype(int), 0, S - 1)] > .5
        if regs is not None:
            keep &= np.isin(self.D.reg[np.clip(ys.astype(int), 0, S - 1), np.clip(xs.astype(int), 0, S - 1)], regs)
        xs, ys = xs[keep], ys[keep]
        if err is not None:
            e = np.abs(self.cv - self.ref).sum(-1)
            e = ndi.uniform_filter(e, max(1, int(radius)))
            ok = e[np.clip(ys.astype(int), 0, S - 1), np.clip(xs.astype(int), 0, S - 1)] > err
            xs, ys = xs[ok], ys[ok]
        o = self.rng.permutation(len(xs))
        fam = self.D.fam
        for i in o:
            x, y = float(xs[i]), float(ys[i])
            iy, ix = int(min(S - 1, y)), int(min(S - 1, x))
            f = fam[iy, ix]
            Ls = length * self.rng.uniform(.6, 1.3)
            wv = radius * 2 * self.rng.uniform(.75, 1.2)
            if dark_quiet and f < .5:           # form-070: shadows thin and quiet: bigger, smoother, less broken
                wv *= 1.25
                Ls *= 1.2
            P = self.path(x, y, Ls, max(1.0, radius * .6))
            c = self.ref[iy, ix]
            j = jit * (1.0 if f >= .5 or not dark_quiet else .35)
            if j:
                c = DS.tone(c, dL=self.rng.normal(0, 2.2 * j), kC=1 + self.rng.normal(0, .08 * j),
                            dh=self.rng.normal(0, 6 * j))
            al = alpha * (1.0 if f >= .5 else .8)
            self.stroke(P, wv, c, al, clip_reg=int(self.D.reg[iy, ix]), lost=lost,
                        impasto=impasto * (f >= .5), bristle=bristle, fam0=(float(f) if keep_fam else None))


def lost_edges(img, D, r):
    """P-R5: blur where the design says the edge is lost (shadow side, hair into ground, the low torso)"""
    b = np.stack([ndi.gaussian_filter(img[..., c], r / 2) for c in range(3)], -1)
    s = D.soft[..., None]
    return img * (1 - s) + b * s


def canvas_tex(S, rng, cell=3.0):
    yy, xx = np.mgrid[0:S, 0:S].astype(F32)
    weave = (np.sin(xx * math.pi / cell) * np.sin(yy * math.pi / cell)) * .5
    n = vnoise(S, S, 2.0, rng) - .5
    return (weave * .6 + n * .4).astype(F32)


def emboss(height, light=(-.6, -.8)):
    gy, gx = np.gradient(ndi.gaussian_filter(height, .8))
    return (gx * light[0] + gy * light[1]).astype(F32)


# --------------------------------------------------------------------------------------------- oil
R = DS.REG
SKIN_REGS = [R["face"], R["neck"], R["chest"], R["ear"]]
HAIR_REGS = [R["hair"], R["hair_back"]]


def restate_features(cv, D, a=.9, blur=.6):
    """the design's feature symbols on top of the marks (C6: the eyes and the mouth keep their found edges)"""
    fa0 = ndi.gaussian_filter(D.feat[..., 3], blur) if blur else D.feat[..., 3]
    fc = np.stack([(ndi.gaussian_filter(D.feat[..., c] * D.feat[..., 3], blur) if blur else D.feat[..., c] * D.feat[..., 3])
                   for c in range(3)], -1) / np.maximum(fa0, 1e-3)[..., None]
    fa = (fa0 * a)[..., None]
    return cv * (1 - fa) + np.clip(fc, 0, 1) * fa


def _unify_shadows(ref, D, k=.18):
    sh = ((1 - D.fam) * D.m["figure"])[..., None]
    if (D.fam < .5).any():
        mean = np.mean(ref[(D.fam < .5) & (D.m["figure"] > .5)], 0) if ((D.fam < .5) & (D.m["figure"] > .5)).any() else ref.mean((0, 1))
        ref = ref * (1 - k * sh) + DS.tone(mean, dL=-2) * k * sh
    return ref


def oil(fig, seed=0):
    D = DS.design(fig, seed, "oil")
    S, H = D.S, D.H
    rng = np.random.default_rng(seed * 31 + 7)
    # the reference the brush samples: the design WITHOUT the feature symbols (they are restated last), shadows
    # unified into one thin warm family (form-070), shadow-side edges lost (P-R5)
    ref = _unify_shadows(D.base.copy(), D, .15)
    ref = lost_edges(ref, D, .025 * H)
    # imprimatura: a warm toned ground showing through between the first strokes
    ground = DS.tone(D.P["bg_b"], dL=-4, kC=1.2, dh=-10)
    cv = np.ones((S, S, 3), F32) * ground * .2 + lost_edges(ref, D, .05 * H) * .8
    B = Brush(cv, ref, D, rng)
    every = np.ones((S, S), F32)
    # pass 1: the ground and the clothes in big strokes (coarse, quiet)
    B.layer(every, .045 * H, .26 * H, .8, jit=.7, density=1.0, lost=.6, bristle=.45,
            regs=[R["bg"], R["torso"]])
    # pass 2: hair masses and the skin planes in medium strokes following the form
    B.layer(every, .02 * H, .15 * H, .8, jit=.6, density=1.0, lost=.35, impasto=.5, bristle=.45, regs=HAIR_REGS + [R["beard"]])
    B.layer(every, .016 * H, .08 * H, .75, jit=.55, density=1.0, lost=.25, impasto=.6, bristle=.35, regs=SKIN_REGS)
    # pass 3: small strokes where the canvas still differs from the design, in the lights (broken colour, impasto)
    B.layer(D.fam > .5, .009 * H, .045 * H, .75, jit=.8, density=1.0, err=.05, lost=.15, impasto=1.0, bristle=.3,
            regs=SKIN_REGS)
    B.layer(D.fam > .5, .007 * H, .12 * H, .65, jit=.9, density=.8, lost=.2, impasto=.8, bristle=.6, regs=HAIR_REGS)
    cv = restate_features(B.cv, D, .9, .7)
    rel = emboss(B.height) * .05
    tex = canvas_tex(S, rng, cell=max(1.5, S / 340)) * .03
    cv = cv + rel[..., None] + tex[..., None]
    yy, xx = np.mgrid[0:S, 0:S].astype(F32) / S
    c = np.asarray(fig.layout.pt["head_c"], F32) / S
    vg = np.clip(((xx - c[0]) ** 2 + (yy - c[1]) ** 2) ** .5 / .75, 0, 1) ** 2 * .2
    cv = cv * (1 - vg[..., None])
    return (np.clip(cv, 0, 1) * 255 + .5).astype(np.uint8), D


# --------------------------------------------------------------------------------------------- watercolor
def _ragged(m, rng, S, H, amp=.25, cell=.05, r=.004):
    """a wash edge: the softened mask thresholded with noise, then anti-aliased (paper takes paint unevenly)"""
    n = fbm(S, S, cell * H, rng, 3) - .5
    sm = DS.soft(m, max(1.0, r * H))
    out = np.clip((sm + n * amp - .5) * 5 + .5, 0, 1)
    return DS.soft(out, 1.0).astype(F32)


def _pool(w, r):
    """the pigment ring at the drying edge: 0..1, highest just inside the boundary (used to darken, never > 1)"""
    inner = ndi.gaussian_filter(w, r)
    return np.clip((w - inner) * 3, 0, 1) * w


def watercolor(fig, seed=0):
    D = DS.design(fig, seed, "watercolor")
    S, H = D.S, D.H
    rng = np.random.default_rng(seed * 37 + 11)
    yy, xx = np.mgrid[0:S, 0:S].astype(F32)
    paper = np.array([.985, .978, .955], F32)
    gr = fbm(S, S, 2.2, rng, 2) - .5                 # granulation: pigment settles in the paper's valleys
    T = np.ones((S, S, 3), F32)

    def glaze(tcol, dens, gran=0.0, pool=None, pool_k=.3):
        """a transparent wash (transmittance tcol) at density dens 0..1; the drying edge pools darker"""
        nonlocal T
        tc = np.clip(np.asarray(tcol, F32), .02, 1)
        if tc.ndim == 1:
            tc = tc[None, None]
        d = np.clip(dens, 0, 1)
        if gran:
            d = np.clip(d * (1 + gran * gr * .7), 0, 1)
        f = 1 - d[..., None] * (1 - tc)
        if pool is not None:
            f = f * (1 - pool_k * pool[..., None] * (1 - tc))
        T = T * np.clip(f, 0, 1)

    def lighten(rgb, k):
        """watercolour lights are thin washes: lift the design toward the paper (lab L up, chroma kept)"""
        return DS.tone(rgb, dL=k)

    base = D.base
    fig_m = D.m["figure"]
    hc = np.asarray(fig.layout.pt["head_c"], F32)
    pit = np.asarray(fig.layout.pt["pit"], F32)
    low = fbm(S, S, .35 * H, rng, 2) - .5           # low-frequency noise: wash boundaries wander, no holes
    # the vignette: the painting stops down the chest with a ragged, pooled edge (unfinished, the convention)
    fade = np.clip((pit[1] + .3 * H + low * .6 * H - yy) / (.05 * H), 0, 1)
    fade = fade * np.clip((1.25 * H + low * .4 * H - np.abs(xx - hc[0])) / (.06 * H), 0, 1)
    fade = DS.soft(fade, 1.5)
    # background: one loose wash behind the head on the shadow side, gradated out to the paper
    blob = np.exp(-(((xx - hc[0] - D.sx * .35 * H) / (.85 * H)) ** 2 + ((yy - hc[1] + .1 * H) / (1.0 * H)) ** 2))
    bgw = np.clip((blob + low * .45 - .32) * 3, 0, 1) * (1 - DS.soft(fig_m, .015 * H))
    bgw = DS.soft(bgw, .01 * H)
    bgt = np.clip(DS.tone(D.P["bg_a"], dL=6, kC=1.6, dh=float(rng.uniform(-40, 40))) / paper, 0, 1)
    glaze(bgt, bgw * (.35 + .25 * blob), gran=.6, pool=_pool(bgw, .01 * H), pool_k=.6)
    # wash 1: the light-family local colour of each mass in ONE flat thin wash (the highlights stay paper)
    light_col = base.copy()
    for name in ("face", "neck", "chest", "ear"):
        m = (D.reg == R[name]) & (D.fam < .5)
        light_col[m] = D.P["skin_l"]
    light_col[np.isin(D.reg, HAIR_REGS) & (D.fam < .5)] = D.P["hair_m"]
    light_col[(D.reg == R["torso"]) & (D.fam < .5)] = D.P["cloth_l"]
    light_col[D.reg == R["beard"]] = D.P["beard_l"]
    light_col = lighten(light_col, 7)
    w1 = DS.soft(fig_m, 1.0) * fade
    # a thin white gap between neighbouring washes on the lit side (laid wet-beside-dry, the paper shows)
    rb = D.reg.astype(F32)
    edge = (np.abs(np.diff(rb, axis=1, append=rb[:, -1:])) + np.abs(np.diff(rb, axis=0, append=rb[-1:, :]))) > 0
    lit_gap = DS.soft(edge.astype(F32), .8) * D.fam * (rng.random() < 2) * .7
    hl = np.clip((D.val - .95) / .05, 0, 1) * (D.fam > .5) * np.isin(D.reg, SKIN_REGS)
    hl = np.maximum(hl, np.clip((D.hair_val - 1.0) * 3, 0, 1) * np.isin(D.reg, HAIR_REGS))
    w1 = w1 * (1 - lit_gap) * (1 - .8 * DS.soft(hl, .006 * H))
    glaze(np.clip(light_col / paper, 0, 1), w1, gran=.15, pool=_pool(w1, .008 * H), pool_k=.35)
    # wash 2: ONE shadow glaze over the shadow family: the ratio that turns wash 1 into the designed shadow,
    # a hard pooled edge on angular planes, bled (wet-in-wet) where the design loses the edge (D.soft)
    shadow = (1 - D.fam) * fig_m * fade
    cur = T * paper
    tgt = lighten(base, 3)
    ts = np.clip(tgt / np.maximum(cur, .04), 0, 1)
    sh = DS.soft(shadow, 1.0)
    bled = DS.soft(shadow, .03 * H)
    sh = sh * (1 - D.soft) + np.maximum(sh * .7, bled) * D.soft
    glaze(ts, sh, gran=.5, pool=_pool(sh, .006 * H), pool_k=.5)
    # halftones: a thin glaze where the light family is still lighter than the design (the turn of the form)
    cur = T * paper
    tgt = lighten(base, 4)
    ht = np.clip(Lab_diff(cur, tgt) * 6, 0, 1) * fig_m * fade * (D.fam > .5)
    glaze(np.clip(tgt / np.maximum(cur, .04), 0, 1), DS.soft(ht, .012 * H) * .85)
    # wash 3: darks last, small: the hair darks (dry-brush strokes along the locks), casts, features
    cur = T * paper
    dark = (np.isin(D.reg, HAIR_REGS) & (D.hair_val < .3)).astype(F32) * fade
    dark = np.maximum(dark, D.cast * .8 * (D.reg == R["face"]))
    glaze(np.clip(base / np.maximum(cur, .04), 0, 1), DS.soft(dark, 1.0) * .8, gran=.4, pool=_pool(dark, .005 * H),
          pool_k=.4)
    cv = T * paper
    B = Brush(cv, lighten(base, -6), D, rng)
    B.layer(fade > .5, .0045 * H, .14 * H, .35, jit=.4, density=.4, lost=.0, bristle=.8,
            regs=HAIR_REGS + [R["beard"]], keep_fam=False)
    cv = B.cv
    fa = D.feat[..., 3:4] * .85
    fc = lighten(D.feat[..., :3], 4)
    cv = cv * (1 - fa) + np.minimum(fc, cv) * fa
    # cold-press paper tooth over everything
    cv = cv * (1 + (vnoise(S, S, 1.3, rng)[..., None] - .5) * .05)
    return (np.clip(cv, 0, 1) * 255 + .5).astype(np.uint8), D


def Lab_diff(a, b):
    """lightness excess of a over b in 0..1 (L* / 100): where the wash is still lighter than the design"""
    return np.clip((DS.to_lab(a)[..., 0] - DS.to_lab(b)[..., 0]) / 100.0, 0, 1)


# --------------------------------------------------------------------------------------------- gouache
def gouache(fig, seed=0):
    D = DS.design(fig, seed, "gouache")
    S, H = D.S, D.H
    rng = np.random.default_rng(seed * 41 + 13)
    ref = D.base.copy()
    # gouache dries lighter and chalkier: a little white in the lights, matte
    ref = ref * (1 - .06 * D.fam[..., None]) + .06 * D.fam[..., None] * np.array([.96, .95, .92], F32)
    # flat opaque shapes: the halftone steps posterised (human-104: at most 3 values per part)
    lab = DS.to_lab(ref)
    q = 7.0
    lab[..., 0] = np.round(lab[..., 0] / q) * q * .7 + lab[..., 0] * .3
    ref = DS.from_lab(lab)
    # dry-brush edges: broken by a noise threshold instead of a blur where the design loses the edge
    n = fbm(S, S, 1.4, rng, 2) - .5
    b = np.stack([ndi.gaussian_filter(ref[..., c], 1.5) for c in range(3)], -1)
    e = np.clip(D.soft * 1.5, 0, 1)[..., None]
    pick = (n[..., None] > 0).astype(F32)
    ref = ref * (1 - e) + (b * pick + ref * (1 - pick)) * e
    B = Brush(ref.copy(), ref, D, rng)
    every = np.ones((S, S), F32)
    # broad flat brush marks in the ground; clothes and hair in a few flat strokes of their own colours
    B.layer(every, .04 * H, .22 * H, .85, jit=.6, density=.8, lost=.0, bristle=.25, regs=[R["bg"]])
    B.layer(every, .025 * H, .16 * H, .8, jit=.3, density=.6, lost=.0, bristle=.2, regs=[R["torso"]])
    B.layer(every, .012 * H, .12 * H, .75, jit=.5, density=.7, lost=.0, bristle=.35, regs=HAIR_REGS)
    cv = restate_features(B.cv, D, .95, 0)
    cv = cv * (1 + (vnoise(S, S, 1.5, rng)[..., None] - .5) * .04)
    return (np.clip(cv, 0, 1) * 255 + .5).astype(np.uint8), D


MEDIA = {"oil": oil, "watercolor": watercolor, "gouache": gouache}


def medium_for(fig):
    t = ((getattr(fig, "variant", "") or "") + " " + (getattr(fig, "text", "") or "")).lower()
    if "watercol" in t:
        return "watercolor"
    if "gouache" in t or "tempera" in t or "poster" in t:
        return "gouache"
    return "oil"


def render(fig, size, seed, trace=None):
    m = medium_for(fig)
    img, D = MEDIA[m](fig, seed)
    if trace is not None:
        trace.append("paint2: %s on the design stage (masses, designed shadows, features, marks last)" % m)
    return img
