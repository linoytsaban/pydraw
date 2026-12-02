"""figure.ink2: pen and ink, pencil and charcoal portraits on the shared shape stage (wave 20, styles lane).

knob st_ink (PYDRAW_EXP st_ink=1; default OFF): style_ink.render sends pen / pencil / charcoal portraits here instead
of the wave-18 ink drawer. Pure code, CPU only.

The design (design.py) decides the value plan, the designed shadow shapes and the feature symbols first; the line media
translate that decision into marks:
  darkness map = the design's values per material (skin normalised to its own light so ~60% of the face is paper, O2;
      things keep their local value, human-078), the casts darkest (human-028)
  HATCHING follows the form (H1, form-071, human-035): layer 1 = iso-lines of the distance to the region's own contour
      (cheek lines parallel to the jaw, rings round the neck, arcs round the chest), layer 2 crosses it at 50-70 deg
      only in the shadow family, layer 3 only in the darkest 5% (H2); never ruled (H3): every line wobbles, its spacing
      jitters ~15%, its ends stagger, and it lifts off (thins) toward the light (I3). Analytic per-pixel lines, so the
      marks stay anti-aliased at any size and more lines appear at 1024 (size-dependent detail).
  LINE HIERARCHY (I1, I2, human-001): three weights only (accents and hair darks, form contours, hatching); the shadow
      side contour firm, the lit side contour broken or omitted; the neck bottom fades (O1); features from the
      design's lines: the upper lid heaviest (F1), the mouth slit darkest at the corners (F2), nostrils, no bridge (F3).
  DESIGNED BLACKS (human-003, R2): the hair's dark masses solid with ragged edges from flow streamlines (R1), the lit
      hair left as paper with sparse streamlines, the silhouette broken by tips (R3); no isolated accents (O3).
  pencil: graphite grey, a smudged tone under the hatching in the shadow family, grain from the paper tooth, softer
      contours. charcoal: toned paper, big smudged darks, broad strokes along the flow, white chalk on the lights
      (human-078: four tones: paper, light chalk, mid smudge, dark).
"""
import math
import numpy as np
from scipy import ndimage as ndi

from . import design as DS
from . import kit as K
from .paint2 import vnoise, fbm

F32 = np.float32
R = DS.REG


def knob(name, default="0"):
    from . import knob as _k
    return _k(name, default)


def active():
    return knob("st_ink", "0") not in ("0", "", "off")


# --------------------------------------------------------------------------------------------- darkness plan
def darkness(D):
    """0 paper .. 1 solid black, from the design (values per family) and each material's local value"""
    S, H = D.S, D.H
    lab = DS.to_lab(D.base)[..., 0]
    P = D.P
    dk = np.zeros((S, S), F32)
    reg = D.reg
    # skin by FAMILY (O2: ~60% of the face is paper): light family .05 .. halftone ~.2, shadow family .5 .. core .8,
    # casts darkest (human-028); dark skin keeps its local value as one light layer (human-078)
    Ll = DS.Lof(P["skin_l"])
    local = np.clip((72 - Ll) / 110.0, 0, .3)
    v = D.val
    sk = np.where(D.fam > .5, .03 + (1 - v) * .45, .42 + np.clip(.35 - v, 0, .35) * .7)
    sk = sk + local + .3 * D.cast + .22 * D.neck_cast + .3 * D.hair_cast + .12 * D.sockets * (D.fam > .5)
    skin = np.isin(reg, [R["face"], R["neck"], R["chest"], R["ear"]])
    dk = np.where(skin, sk, dk)
    # hair: its own value masses on top of its local value (dark hair holds the darkest darks, C1)
    hl = DS.Lof(P["hair_m"])
    hv = D.hair_val
    hair_dk = np.clip((1 - hl / 100) * .75 + (.55 - hv) * .6, 0, 1)
    hair = np.isin(reg, [R["hair"], R["hair_back"]])
    dk = np.where(hair, hair_dk, dk)
    bl = DS.Lof(P["beard_l"])
    dk = np.where(reg == R["beard"], np.clip((1 - bl / 100) * .6 + (.3 if True else 0) * (D.fam < .5), 0, 1), dk)
    cl = DS.Lof(P["cloth_l"])
    cloth_dk = np.clip((1 - cl / 100) * .5 + (.8 - D.cloth_val) * .6, 0, 1)
    dk = np.where(reg == R["torso"], cloth_dk, dk)
    # the features' own tones (lips, iris, brows) where the design laid them, weighted down (the lines carry them)
    fl = DS.to_lab(D.feat[..., :3])[..., 0]
    fdk = np.clip((Ll - fl) / max(25.0, Ll - 12), 0, 1) * D.feat[..., 3]
    dk = np.maximum(dk, fdk * .9)
    return np.clip(dk, 0, 1).astype(F32)


# --------------------------------------------------------------------------------------------- analytic hatching
def hatch(coord, sp, w, dk, thr, rng, wob=.6, breaks=.3, lift=.18, S=None, along=None, seglen=None):
    """parallel lines = iso-lines of `coord` (px), spacing sp (+-15% per line, H3), width w px; a line is inked where
    the darkness dk > thr + a per-line offset (staggered ends), thinning toward the threshold (lifts off toward the
    light, I3); wob = wobble amplitude px along the line (never ruled); breaks = chance of a gap per line segment"""
    if along is None:
        along = coord * 0
    n = np.floor(coord / sp)
    nid = (n.astype(np.int64) % 997 + 997) % 997
    rnd = rng.random(1000).astype(F32)
    rnd2 = rng.random(1000).astype(F32)
    off = (rnd[nid] - .5) * .3 * sp
    ph = rnd2[nid] * 40
    wobble = wob * (np.sin(along / (23.0 + 30 * rnd[nid]) + ph) * .7 + np.sin(along / (9.0 + 5 * rnd2[nid]) + ph * 1.7) * .3)
    u = coord - n * sp - sp / 2 + off + wobble
    d = np.abs(u)
    t = thr + (rnd2[nid] - .5) * .12
    # segment breaks along each line (staggered ends, H3)
    sl = seglen or (sp * 9 + 25)
    pos = (along + ph * 7) / sl
    seg = np.floor(pos)
    if seglen:                                   # short strokes: each tapers at both ends (I3)
        fr = pos - seg
        w = w * np.clip(np.sin(np.pi * fr) * 1.6, .15, 1)
    sid = ((seg.astype(np.int64) * 131 + nid * 7) % 997 + 997) % 997
    gap = rnd[sid] < breaks * .3
    strength = np.clip((dk - t) / lift, 0, 1)
    ww = w * (.35 + .65 * strength)
    cov = np.clip(ww / 2 + .5 - d, 0, 1) * (strength > 0) * (~gap)
    return cov.astype(F32)


def region_coords(D, sx):
    """per-pixel iso-coordinates for form-following hatching (H1): the face shadow in lines parallel to the
    terminator (the plane the shadow lies on), bowed round the cheek; rings that sag round the neck cylinder; arcs
    round the chest barrel; 'along' runs along each line (for the wobble and the staggered breaks)"""
    S, H = D.S, D.H
    reg = D.reg
    yy, xx = np.mgrid[0:S, 0:S].astype(F32)
    tp = np.asarray(D.term, F32)
    v = tp[-1] - tp[0]
    a = math.atan2(float(v[1]), float(v[0]))                 # terminator direction (top -> chin)
    c = np.asarray(D.L.pt["head_c"], F32)
    nrm = np.array([-math.sin(a), math.cos(a)], F32)
    dirv = np.array([math.cos(a), math.sin(a)], F32)
    t = (xx - c[0]) * dirv[0] + (yy - c[1]) * dirv[1]
    co_face = (xx - c[0]) * nrm[0] + (yy - c[1]) * nrm[1] + .35 * (t / H) ** 2 * H * D.sx
    along_face = t
    pit = np.asarray(D.L.pt["pit"], F32)
    rn = np.hypot(xx - pit[0], yy - (pit[1] - 1.6 * H))
    rt = np.hypot(xx - pit[0], yy - (pit[1] - 1.2 * H))
    ang_n = np.arctan2(yy - (pit[1] - 1.6 * H), xx - pit[0]) * rn
    ang_t = np.arctan2(yy - (pit[1] - 1.2 * H), xx - pit[0]) * rt
    co = co_face.copy()
    along = along_face.copy()
    for r, cc, al in ((R["neck"], rn, ang_n), (R["torso"], rt, ang_t), (R["chest"], rt, ang_t)):
        m = reg == r
        co = np.where(m, cc, co)
        along = np.where(m, al, along)
    bgc = xx * .7 + yy * .7
    co = np.where(reg == R["bg"], bgc, co)
    along = np.where(reg == R["bg"], xx * .7 - yy * .7, along)
    return co.astype(F32), along.astype(F32)


# --------------------------------------------------------------------------------------------- lines
def contour_lines(D, sx, medium):
    """the figure's contours with weight by light (I1): firm on the shadow side, thin / broken on the lit side;
    the neck bottom fades (O1); the far-cheek and the jaw firm; seams between hair and face from the hair"""
    S, H = D.S, D.H
    reg = D.reg
    yy, xx = np.mgrid[0:S, 0:S].astype(F32)
    out = np.zeros((S, S), F32)
    c = np.asarray(D.L.pt["head_c"], F32)
    shadow_side = np.clip(.5 + (xx - c[0]) * sx / (.3 * H), 0, 1)
    pit = np.asarray(D.L.pt["pit"], F32)

    def edge_of(a, b_any):
        """pixels of region a bordering any region in b_any"""
        ma = a
        mb = ndi.binary_dilation(b_any, iterations=1)
        return ma & mb

    def ink_edge(e, w, fade=None):
        if not e.any():
            return
        d = ndi.distance_transform_edt(~e).astype(F32)
        cov = np.clip(w / 2 + .5 - d, 0, 1)
        if fade is not None:
            cov = cov * fade
        np.maximum(out, cov, out=out)

    wbase = max(1.0, .0075 * H)
    face = reg == R["face"]
    other = ~face & (reg != R["beard"])
    e = edge_of(face, other & ~np.isin(reg, [R["hair"]]))
    noise = vnoise(S, S, .06 * H, np.random.default_rng(5))
    lit_keep = (noise > .45).astype(F32) * .55                    # the lit contour broken, half weight (I1)
    ink_edge(e, wbase * 1.3, np.clip(shadow_side + (1 - shadow_side) * lit_keep, 0, 1))
    # ears, neck sides, chest, torso
    for r, k in ((R["ear"], .9), (R["neck"], 1.0), (R["torso"], .9)):
        m = reg == r
        e = edge_of(m, reg < r) if r != R["torso"] else edge_of(m, reg == R["bg"])
        fade = np.clip(1 - (yy - pit[1]) / (.9 * H), .15, 1) if r in (R["neck"], R["torso"]) else 1.0
        ink_edge(e, wbase * k, np.clip(shadow_side + (1 - shadow_side) * lit_keep * 1.2, 0, 1) * fade)
    # the neckline
    e = edge_of(reg == R["chest"], reg == R["torso"])
    ink_edge(e, wbase * .8, .8)
    return out


def feature_lines(D, medium, scale=1.0):
    S, H = D.S, D.H
    out = np.zeros((S, S), F32)
    w0 = max(1.0, .0075 * H) * scale
    for pts, wt, kind in D.lines:
        w = {"lid": 2.2, "crease": .8, "lower": .7, "brow": 0, "nostril": 1.1, "wing": .8, "mouth": 1.6, "ear": 1.0,
             "glasses": 1.2, "nose": .9}.get(kind, 1.0) * w0
        if w <= 0:
            continue
        prof = {"lid": "swell", "mouth": "ends", "crease": "swell", "lower": "swell", "wing": "swell", "ear": "swell",
                "nose": "swell", "nostril": None, "glasses": None}.get(kind, "swell")
        m = K.stroke_mask(np.asarray(pts, F32), w, S, S, kind=prof)
        np.maximum(out, m * min(1.0, .45 + wt * .6), out=out)
    return out


def brows(D, rng, scale=1.0):
    """brows as short strokes in the hair direction, denser at the inner-middle, lighter at the tail"""
    S, H = D.S, D.H
    out = np.zeros((S, S), F32)
    for s_, b in D.L.brows.items():
        c = K.resample(K.crv(np.asarray(b, F32), closed=False, n=8), max(1.0, .006 * H))
        if len(c) < 3:
            continue
        nose = np.asarray(D.L.pt["nose_root"], F32)
        if np.linalg.norm(c[0] - nose) > np.linalg.norm(c[-1] - nose):
            c = c[::-1]
        tan = np.gradient(c, axis=0)
        tan /= np.linalg.norm(tan, axis=1, keepdims=True) + 1e-6
        nrm = np.stack([-tan[:, 1], tan[:, 0]], 1)
        if nrm[len(nrm) // 2, 1] > 0:
            nrm = -nrm
        for i in range(0, len(c), 1):
            t = i / max(1, len(c) - 1)
            hgt = .03 * H * (1.0 - .6 * t)
            p0 = c[i] - nrm[i] * hgt * .45 + rng.normal(0, .002 * H, 2)
            p1 = p0 + (tan[i] * (.9 + .5 * t) + nrm[i] * (.9 - .7 * t)) * hgt * .9
            m = K.stroke_mask(np.array([p0, (p0 + p1) / 2 + nrm[i] * .002 * H, p1]), max(.8, .004 * H) * scale, S, S,
                              kind="flick")
            np.maximum(out, m * (.85 - .35 * t), out=out)
    return out


def iris_marks(D):
    """the iris a dark disc under the lid with a paper catchlight, the pupil solid (F1)"""
    S = D.S
    out = np.zeros((S, S), F32)
    lab = DS.to_lab(D.feat[..., :3])[..., 0]
    a = D.feat[..., 3]
    eyes = np.zeros((S, S), F32)
    for s_, e in D.L.eyes.items():
        eyes = np.maximum(eyes, K.shape_mask(K.crv(np.asarray(e["outline"], F32), n=6), S, S))
    dk = np.clip((70 - lab) / 60, 0, 1) * a * eyes
    return np.clip(dk * 1.1, 0, 1)


# --------------------------------------------------------------------------------------------- hair streamlines
def hair_marks(D, dk, rng, medium, scale=1.0):
    """designed blacks (R2): solid where the hair is darkest, ragged by streamlines; lit hair sparse streamlines; tips
    break the silhouette (R3)"""
    S, H = D.S, D.H
    hair = np.isin(D.reg, [R["hair"], R["hair_back"]])
    out = np.zeros((S, S), F32)
    if not hair.any():
        return out
    hd = np.where(hair, dk, 0)
    solid_thr = .86 if medium == "pen" else .88
    solid = DS.soft((hd > solid_thr).astype(F32), .01 * H)
    out = np.maximum(out, np.clip((solid - .5) * 2.2 + .35, 0, 1) * hair * (hd > solid_thr - .1))
    step = 4
    th = D.flow[::step, ::step]
    val = ndi.zoom(hd, 1 / step, order=1)[:th.shape[0], :th.shape[1]]
    ins = ndi.binary_dilation(hair, iterations=int(.01 * H))
    lines = K.streamlines(th, val, ins.astype(F32), step, rng, min_space=max(2.2, .014 * H / scale),
                          length=(.15 * H, .5 * H), seed_step=max(3, int(.012 * H)), vmin=.08, h=max(1.5, .004 * H))
    for P, V in lines:
        if len(P) < 4:
            continue
        w = (.35 + 3.6 * np.clip(V, 0, 1) ** 1.6) * max(.55, .003 * H) * scale
        m = K.stroke_mask(P, w, S, S, kind="swell")
        np.maximum(out, m * float(np.clip(.4 + V.mean(), 0, 1)), out=out)
    return out


# --------------------------------------------------------------------------------------------- media
def pen(fig, seed=0, medium="pen"):
    D = DS.design(fig, seed, medium)
    S, H = D.S, D.H
    rng = np.random.default_rng(seed * 53 + 3)
    sx = D.sx
    dk = darkness(D)
    co, along = region_coords(D, sx)
    # size-dependent detail: spacing in px grows slower than the head (more lines at 1024)
    sp = max(3.0, .021 * H) * (1.0 if medium == "pen" else .85)
    w = max(.6, .0028 * H) if medium == "pen" else max(.8, .0045 * H)
    ink = np.zeros((S, S), F32)
    fig_m = D.m["figure"] > .5
    skin = np.isin(D.reg, [R["face"], R["neck"], R["chest"], R["ear"], R["torso"], R["beard"]])
    l1 = hatch(co, sp, w, dk, .26, rng, wob=.4 + .003 * H, lift=.2, along=along, seglen=.16 * H, breaks=.5) * skin
    co2 = (np.mgrid[0:S, 0:S][1] * math.cos(1.1) + np.mgrid[0:S, 0:S][0] * math.sin(1.1) * sx).astype(F32)
    l2 = hatch(co2, sp * 1.05, w * .9, dk, .62, rng, wob=.4, lift=.2, along=co, seglen=.12 * H, breaks=.5) * skin * (D.fam < .5)
    co3 = (np.mgrid[0:S, 0:S][1] * math.cos(2.3) + np.mgrid[0:S, 0:S][0] * math.sin(2.3) * sx).astype(F32)
    l3 = hatch(co3, sp * 1.1, w * .85, dk, .82, rng, wob=.4, lift=.15, along=co) * skin
    for l in (l1, l2, l3):
        np.maximum(ink, l, out=ink)
    # the background: a loose hatched patch behind the LIT side of the head (counterchange defines the lit contour
    # we left out, I1 / human-043)
    yy, xx = np.mgrid[0:S, 0:S].astype(F32)
    c = np.asarray(D.L.pt["head_c"], F32)
    blob = np.exp(-(((xx - c[0] + sx * .62 * H) / (.32 * H)) ** 2 + ((yy - c[1] + .05 * H) / (.55 * H)) ** 2))
    blob = blob * (1 - DS.soft(D.m["figure"], .01 * H)) + (fbm(S, S, .15 * H, rng, 3) - .5) * .5
    bgd = np.clip(blob * .75, 0, 1) * (D.reg == R["bg"])
    co_bg = (xx * math.cos(.9) + yy * math.sin(.9)).astype(F32)
    np.maximum(ink, hatch(co_bg, sp * 1.15, w, bgd, .3, rng, wob=.5, lift=.3, breaks=.5) * (D.reg == R["bg"]), out=ink)
    # hair: designed blacks + streamlines
    np.maximum(ink, hair_marks(D, dk, rng, medium), out=ink)
    # contours and features last (in z order the features sit on top)
    np.maximum(ink, contour_lines(D, sx, medium) * .95, out=ink)
    np.maximum(ink, feature_lines(D, medium), out=ink)
    np.maximum(ink, brows(D, rng), out=ink)
    np.maximum(ink, iris_marks(D), out=ink)
    # catchlights stay paper
    cl = (D.feat[..., 3] > .5) & (DS.to_lab(D.feat[..., :3])[..., 0] > 90)
    ink = np.where(cl, 0, ink)
    paper = np.array([.97, .955, .925], F32)
    inkc = np.array([.08, .07, .07], F32)
    img = paper * (1 - ink[..., None]) + inkc * ink[..., None]
    img = img * (1 + (vnoise(S, S, 1.6, rng)[..., None] - .5) * .03)
    return (np.clip(img, 0, 1) * 255 + .5).astype(np.uint8), D


def pencil(fig, seed=0):
    D = DS.design(fig, seed, "pencil")
    S, H = D.S, D.H
    rng = np.random.default_rng(seed * 59 + 5)
    sx = D.sx
    dk = darkness(D)
    co, along = region_coords(D, sx)
    tooth = np.clip(.55 + (fbm(S, S, 1.3, rng, 2) - .5) * 1.4, 0, 1)      # paper tooth: graphite catches the peaks
    sp = max(2.2, .012 * H)
    w = max(.8, .0045 * H)
    g = np.zeros((S, S), F32)
    skin = np.isin(D.reg, [R["face"], R["neck"], R["chest"], R["ear"], R["torso"], R["beard"]])
    # a smudged tone under the hatching in the shadow family (graphite rubbed with a stump)
    tonev = DS.soft(np.clip(dk - .15, 0, 1), .02 * H) * D.m["figure"] * .55
    g = g + tonev * (.6 + .4 * tooth)
    co2 = (np.mgrid[0:S, 0:S][1] * math.cos(1.05) + np.mgrid[0:S, 0:S][0] * math.sin(1.05) * sx).astype(F32)
    for cc, thr, a in ((co, .2, .45), (co2, .45, .45), (co, .7, .4)):
        l = hatch(cc + (thr * 37 % sp), sp, w, dk, thr, rng, wob=.6 + .002 * H, lift=.25, breaks=.9, along=along, seglen=.09 * H) * skin
        g = g + l * a * (.55 + .45 * tooth)
    # hair strokes (graphite, not solid black)
    hm = hair_marks(D, dk, rng, "pencil", scale=.9)
    g = g + hm * .55 * (.6 + .4 * tooth)
    lines = np.maximum(contour_lines(D, sx, "pencil") * .55, feature_lines(D, "pencil", .9) * .8)
    lines = np.maximum(lines, brows(D, rng, .9) * .7)
    lines = np.maximum(lines, iris_marks(D) * .9)
    g = g + lines * (.75 + .25 * tooth)
    cl = (D.feat[..., 3] > .5) & (DS.to_lab(D.feat[..., :3])[..., 0] > 90)
    g = np.where(cl, 0, g)
    dens = 1 - np.exp(-g * 1.6)
    paper = np.array([.96, .955, .94], F32)
    lead = np.array([.20, .20, .22], F32)
    img = paper * (1 - dens[..., None]) + lead * dens[..., None]
    # graphite sheen: the darkest areas a touch lighter and cooler than ink
    img = img * (1 + (vnoise(S, S, 1.4, rng)[..., None] - .5) * .03)
    return (np.clip(img, 0, 1) * 255 + .5).astype(np.uint8), D


def charcoal(fig, seed=0):
    D = DS.design(fig, seed, "charcoal")
    S, H = D.S, D.H
    rng = np.random.default_rng(seed * 61 + 9)
    sx = D.sx
    dk = darkness(D)
    tooth = np.clip(.5 + (fbm(S, S, 1.5, rng, 2) - .5) * 1.8, 0, 1)
    streak = np.clip(.5 + (vnoise(S, S, 1.0, rng) - .5) * 1.5, 0, 1)
    yy, xx = np.mgrid[0:S, 0:S].astype(F32)
    c = np.asarray(D.L.pt["head_c"], F32)
    # human-078 four tones: paper, chalk light, a mid smudge, the dark. The darks are DESIGNED masses (quantised),
    # then smudged a little: big shapes, not a rendered gradient
    q = np.where(dk < .28, dk * .4, np.where(dk < .55, .3, np.where(dk < .78, .58, .88))).astype(F32)
    q = DS.soft((q * .55 + dk * .45) * D.m["figure"], .02 * H)
    # the ground: a smudged dark behind the lit side (counterchange), rubbed out toward the edges
    blob = np.exp(-(((xx - c[0] + sx * .55 * H) / (.5 * H)) ** 2 + ((yy - c[1] + .05 * H) / (.85 * H)) ** 2))
    bgd = np.clip(blob * .7 + (fbm(S, S, .18 * H, rng, 3) - .5) * .4, 0, 1) * (1 - DS.soft(D.m["figure"], .02 * H))
    bgd = DS.soft(bgd, .04 * H) * .55
    g = np.maximum(q, bgd)
    # broad strokes of the stick on its side along the flow, in the mid and dark masses (the marks, last)
    from .paint2 import Brush
    cv = np.zeros((S, S, 3), F32)
    ref = np.repeat(np.clip(q + .1, 0, 1)[..., None], 3, -1)
    B = Brush(cv, ref, D, rng)
    B.layer((q > .3) & (D.m["figure"] > .5), .014 * H, .16 * H, .7, jit=0, density=.55, lost=.5, bristle=.8,
            dark_quiet=False, keep_fam=False)
    st = B.cv[..., 0]
    g = g * .55 + np.maximum(g, st) * .45
    # tooth: charcoal sits on the paper's peaks; dense darks fill the valleys too
    g = g * (.5 + .5 * tooth) + (g ** 2.2) * .5 * (1 - tooth)
    g = g * (.85 + .15 * streak)
    # lines: soft, a little broad, grainy (the stick's edge)
    ln = np.maximum(contour_lines(D, sx, "charcoal") * .8, feature_lines(D, "charcoal", 1.2))
    ln = np.maximum(ln, brows(D, rng, 1.3))
    ln = np.maximum(ln, iris_marks(D))
    ln = DS.soft(ln, 1.2) * 1.15
    g = np.maximum(g, np.clip(ln, 0, 1) * (.6 + .4 * tooth))
    g = np.clip(g, 0, 1)
    paper = np.array([.83, .80, .74], F32)
    char = np.array([.08, .075, .07], F32)
    img = paper * (1 - g[..., None]) + char * g[..., None]
    # white chalk lifts the lights: the centre light of the skin, the hair highlight, catchlights
    skin = np.isin(D.reg, [R["face"], R["neck"], R["chest"], R["ear"]])
    chalk = ((D.fam > .5) & skin).astype(F32) * np.clip((D.val - .78) / .2, 0, 1)
    chalk = DS.soft(chalk, .015 * H)
    chalk = np.maximum(chalk, np.clip((D.hair_val - .85) * 3, 0, 1) * np.isin(D.reg, [R["hair"]]) * .8)
    cl = (D.feat[..., 3] > .5) & (DS.to_lab(D.feat[..., :3])[..., 0] > 90)
    chalk = np.maximum(chalk, cl.astype(F32))
    chalk = chalk * (.35 + .65 * tooth) * .9
    img = img * (1 - chalk[..., None]) + np.array([.97, .96, .93], F32) * chalk[..., None]
    return (np.clip(img, 0, 1) * 255 + .5).astype(np.uint8), D


MEDIA = {"pen": pen, "pencil": pencil, "charcoal": charcoal}


def medium_for(fig):
    t = ((getattr(fig, "variant", "") or "") + " " + (getattr(fig, "text", "") or "")).lower()
    if "charcoal" in t:
        return "charcoal"
    if "pencil" in t or "graphite" in t:
        return "pencil"
    return "pen"


def render(fig, size, seed, trace=None):
    m = medium_for(fig)
    img, D = MEDIA[m](fig, seed)
    if trace is not None:
        trace.append("ink2: %s on the design stage (designed blacks, form hatching, line hierarchy)" % m)
    return img
