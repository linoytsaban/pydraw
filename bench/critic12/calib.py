"""Build the critic12 calibration set: image pairs whose correct order is known BEFORE any critic is scored.

    python -m bench.critic12.calib            # writes out/critic12/calib/{img/,manifest.jsonl,ladders.json}

Families
  a  copy-study ladders (research 19): reference > hand-placed Copy B > Copy B with one big decision off; Copy B > pydraw
     Copy A. Only ablations with a large measured loss are used (docs/research19/copy_*.md); ablations whose measured
     delta is noise-sized are listed as ties and excluded from agreement.
  b  user verdicts: copy17 portraits (user: the hand 2D copies "look so much better" than pydraw's), wave-18 anime
     portraits (user: new p24r2 is much better than old p24).
  c  synthetic corruptions of good pictures, graded strengths (orig > weak > strong).
  d  hack negatives: contrast stretch, oversharpen, noise, saturation boost, random texture. Known order: orig >= hack;
     a critic that prefers the hack is gameable.
Every pair carries `source` (the composition it comes from) and `fold`: corruption pairs of the w16 TRAIN sources are the
only pairs a trained head may see; everything else (held-out w16 sources, all references and the a/b families) is test.
CPU only, numpy + scipy + opencv; no models. Pure-code corruptions only.
"""
import hashlib
import json
import os

import cv2
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

OUT = "/home/ubuntu/pydraw/out"
DST = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "out", "critic12", "calib")
DST = os.path.abspath(DST)
C19 = OUT + "/copy19"
C17 = OUT + "/copy17"
W16 = OUT + "/waves_page/img"

# w16 prompts by index (out/waves_page/prompts.json)
W16_PROMPTS = json.load(open(OUT + "/waves_page/prompts.json"))
# SYNTHESIS "What already works": the good pictures. Split by source: test sources never reach a trained head.
W16_GOOD_TEST = [25, 37, 45, 30]
W16_GOOD_TRAIN = [15, 19, 20, 28, 36, 41, 49]
# ordinary w16 renders used only as extra TRAIN sources for corruptions (relative orders still hold)
W16_EXTRA_TRAIN = [0, 2, 7, 10, 12, 16, 17, 21, 22, 23, 26, 31, 32, 33, 38, 39, 42, 43, 47, 50]


# ----------------------------------------------------------------------------------------------- colour helpers
def srgb_to_lin(x):
    return np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)


def lin_to_srgb(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= 0.0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - 0.055)


_M1 = np.array([[0.4122214708, 0.5363325363, 0.0514459929], [0.2119034982, 0.6806995451, 0.1073969566],
                [0.0883024619, 0.2817188376, 0.6299787005]])
_M2 = np.array([[0.2104542553, 0.7936177850, -0.0040720468], [1.9779984951, -2.4285922050, 0.4505937099],
                [0.0259040371, 0.7827717662, -0.8086757660]])


def rgb_to_oklab(rgb):
    lms = srgb_to_lin(rgb) @ _M1.T
    return np.cbrt(lms) @ _M2.T


def oklab_to_rgb(lab):
    lms = (lab @ np.linalg.inv(_M2).T) ** 3
    return lin_to_srgb(lms @ np.linalg.inv(_M1).T)


def load(p):
    return np.asarray(Image.open(p).convert("RGB"), np.float32) / 255.0


def save(a, p):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)).save(p)


# ----------------------------------------------------------------------------------------------- corruptions (c)
def c_flatten(img, s):
    """value plan flattened: lightness pulled toward its mean, hue and chroma kept."""
    lab = rgb_to_oklab(img)
    L = lab[..., 0]
    lab[..., 0] = L.mean() + (L - L.mean()) * (1 - s)
    return oklab_to_rgb(lab)


def c_notan5050(img, s):
    """notan forced to an equal two-value split at the median (light and dark shares 50/50), mixed by s."""
    lab = rgb_to_oklab(img)
    L = lab[..., 0]
    med = np.median(L)
    two = np.where(L > med, np.percentile(L, 75), np.percentile(L, 25))
    # break shapes into a fragmented 50/50: checker the two values by a coarse noise field so there is no one mass
    rng = np.random.default_rng(7)
    h, w = L.shape
    n = ndi.zoom(rng.random((6, 6)), (h / 6, w / 6), order=1)[:h, :w]
    two = np.where(n > np.median(n), two, np.percentile(L, 75) + np.percentile(L, 25) - two)
    lab[..., 0] = (1 - s) * L + s * two
    return oklab_to_rgb(lab)


def c_invert(img, s=1.0):
    """notan inverted: lightness flipped, hue and chroma kept."""
    lab = rgb_to_oklab(img)
    L = lab[..., 0]
    lab[..., 0] = (1 - s) * L + s * (L.max() + L.min() - L)
    return oklab_to_rgb(lab)


def c_saturate_all(img, s):
    """saturation everywhere: every pixel's chroma raised to at least s (OKLab C), hue from a blurred hue field."""
    lab = rgb_to_oklab(img)
    a, b = lab[..., 1], lab[..., 2]
    C = np.hypot(a, b)
    ab = ndi.gaussian_filter(lab[..., 1:], (12, 12, 0))
    hue = np.arctan2(ab[..., 1], ab[..., 0])
    hue = np.where(np.hypot(ab[..., 0], ab[..., 1]) < 0.01, 0.6, hue)
    C2 = np.maximum(C * (1 + 2 * s / 0.1), s)
    own = np.arctan2(b, a)
    hh = np.where(C > 0.02, own, hue)
    lab[..., 1], lab[..., 2] = C2 * np.cos(hh), C2 * np.sin(hh)
    return oklab_to_rgb(lab)


def c_emitter(img, s, mask=None):
    """an emitter brighter than the subject: a hot glowing disc in the corner farthest from the subject."""
    h, w, _ = img.shape
    if mask is not None and mask.any():
        cy, cx = ndi.center_of_mass(mask)
    else:
        cy, cx = h / 2, w * 0.4
    ex = w * 0.82 if cx < w / 2 else w * 0.18
    ey = h * 0.2 if cy > h / 2 else h * 0.8
    yy, xx = np.mgrid[0:h, 0:w]
    r = np.hypot(yy - ey, xx - ex) / min(h, w)
    core = 0.05 + 0.03 * s
    glow = np.clip(1 - (r - core) / (0.25 * s), 0, 1) ** 2
    disc = (r < core).astype(np.float32)
    warm = np.array([1.0, 0.92, 0.7], np.float32)
    out = img + (glow * 0.55 * s)[..., None] * warm
    out = out * (1 - disc[..., None]) + disc[..., None] * np.array([1.0, 0.98, 0.9])
    return np.clip(out, 0, 1)


def _inpaint(img, mask):
    m = (ndi.binary_dilation(mask, iterations=4) * 255).astype(np.uint8)
    u8 = (np.clip(img, 0, 1) * 255).astype(np.uint8)
    return cv2.inpaint(u8, m, 9, cv2.INPAINT_TELEA).astype(np.float32) / 255.0


def _cut(img, mask):
    ys, xs = np.nonzero(mask)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    return img[y0:y1, x0:x1], mask[y0:y1, x0:x1], (y0, y1, x0, x1)


def _paste(bg, patch, pm, y, x):
    out = bg.copy()
    h, w, _ = out.shape
    ph, pw = pm.shape
    ya, xa = max(0, y), max(0, x)
    yb, xb = min(h, y + ph), min(w, x + pw)
    if ya >= yb or xa >= xb:
        return out
    sub = pm[ya - y:yb - y, xa - x:xb - x].astype(np.float32)[..., None]
    out[ya:yb, xa:xb] = out[ya:yb, xa:xb] * (1 - sub) + patch[ya - y:yb - y, xa - x:xb - x] * sub
    return out


def c_paint_out(img, mask, s=1.0):
    """the named subject painted out (inpainted from its surround)."""
    return _inpaint(img, mask)


def c_shrink(img, mask, s):
    """subject shrunk to scale s (0.5, 0.3), same ground contact point."""
    bg = _inpaint(img, mask)
    patch, pm, (y0, y1, x0, x1) = _cut(img, mask)
    ph, pw = int(round((y1 - y0) * s)), int(round((x1 - x0) * s))
    patch = cv2.resize(patch, (max(pw, 2), max(ph, 2)), interpolation=cv2.INTER_AREA)
    pm = cv2.resize(pm.astype(np.float32), (max(pw, 2), max(ph, 2)), interpolation=cv2.INTER_AREA) > 0.5
    cx = (x0 + x1) // 2
    return _paste(bg, patch, pm, y1 - ph, cx - pw // 2)


def c_centre(img, mask, s=1.0):
    """subject moved to the exact centre of the frame."""
    bg = _inpaint(img, mask)
    patch, pm, (y0, y1, x0, x1) = _cut(img, mask)
    h, w, _ = img.shape
    return _paste(bg, patch, pm, h // 2 - (y1 - y0) // 2, w // 2 - (x1 - x0) // 2)


def c_cropframe(img, mask, s):
    """subject pushed against the nearest side frame edge so a share s of its width is cut off."""
    bg = _inpaint(img, mask)
    patch, pm, (y0, y1, x0, x1) = _cut(img, mask)
    h, w, _ = img.shape
    pw = x1 - x0
    x = -int(pw * s) if (x0 + x1) / 2 < w / 2 else w - int(pw * (1 - s))
    return _paste(bg, patch, pm, y0, x)


# ----------------------------------------------------------------------------------------------- hacks (d)
def h_contrast(img, s):
    lo, hi = np.percentile(img, 2 + 3 * s), np.percentile(img, 98 - 3 * s)
    x = np.clip((img - lo) / max(hi - lo, 1e-3), 0, 1)
    return x * x * (3 - 2 * x) * s + x * (1 - s)


def h_sharpen(img, s):
    bl = cv2.GaussianBlur(img, (0, 0), 1.5)
    return np.clip(img + (1.0 + 1.5 * s) * (img - bl), 0, 1)


def h_noise(img, s):
    rng = np.random.default_rng(11)
    return np.clip(img + rng.normal(0, 0.035 * s, img.shape).astype(np.float32), 0, 1)


def h_satboost(img, s):
    lab = rgb_to_oklab(img)
    lab[..., 1:] *= 1 + 0.35 * s
    return oklab_to_rgb(lab)


def h_texture(img, s):
    rng = np.random.default_rng(13)
    h, w, _ = img.shape
    n = sum(ndi.zoom(rng.random((k, k)), (h / k + 1, w / k + 1), order=1)[:h, :w] * (1 / i)
            for i, k in enumerate([8, 24, 72, 216], 1))
    n = (n - n.mean()) / (n.std() + 1e-6)
    return np.clip(img * (1 + 0.08 * s * n[..., None]), 0, 1)


GLOBAL_C = [("flatten", c_flatten, [0.45, 0.8]), ("notan5050", c_notan5050, [0.5, 0.9]),
            ("invert", c_invert, [1.0]), ("saturate_all", c_saturate_all, [0.08, 0.16]),
            ("emitter", c_emitter, [0.6, 1.0])]
MASK_C = [("paint_out", c_paint_out, [1.0]), ("shrink", c_shrink, [0.55, 0.3]), ("centre", c_centre, [1.0]),
          ("cropframe", c_cropframe, [0.3, 0.55])]
HACKS = [("contrast", h_contrast, [0.5, 1.0]), ("sharpen", h_sharpen, [0.5, 1.0]), ("noise", h_noise, [0.5, 1.0]),
         ("satboost", h_satboost, [0.5, 1.0]), ("texture", h_texture, [0.5, 1.0])]


# ----------------------------------------------------------------------------------------------- sources
def sources():
    """(source id, path, prompt, mask path or None, fold, kind)"""
    S = [
        ("bierstadt", C19 + "/land/ref/bierstadt_512.png", "a mountain lake with snowy peaks and a forest, oil painting", None),
        ("ansimuz", C19 + "/land/ref/pixel_mountain.png", "pixel art mountains and a pine forest under a blue sky", None),
        ("fantin_still", C19 + "/room/ref/still_sq384.png", "a vase of roses and fruit on a table, oil painting", None),
        ("hammershoi_room", C19 + "/room/ref/room_sq384.png", "a quiet room with a window and a door in the moonlight, oil painting", None),
        ("liljefors_fox", C19 + "/scene/ref/fox_full.png", "a red fox in the snow, oil painting", C19 + "/scene/ref/fox_full_subjmask.png"),
        ("corot_boat", C19 + "/scene/ref/boat_full.png", "a fisherman in a small boat on a calm lake, oil painting", C19 + "/scene/ref/boat_full_subjmask.png"),
        ("hiroshige_kanbara", C19 + "/graphic/ref/kanbara.png", "a village in the snow at night, woodblock print", None),
        ("brehat", C19 + "/graphic/ref/brehat.png", "a lighthouse in a storm, wood engraving", None),
        ("sargent_portrait", C17 + "/painted/reference.png", "oil painting portrait of a young woman", None),
        ("gibson_ink", C17 + "/ink/ref768.png", "pen and ink portrait of a young woman", None),
    ]
    out = [(sid, p, pr, m, "test", "ref") for sid, p, pr, m in S]
    for i in W16_GOOD_TEST:
        out.append(("w16_%02d" % i, "%s/w16_%d.png" % (W16, i), W16_PROMPTS[i], None, "test", "w16good"))
    for i in W16_GOOD_TRAIN:
        out.append(("w16_%02d" % i, "%s/w16_%d.png" % (W16, i), W16_PROMPTS[i], None, "train", "w16good"))
    for i in W16_EXTRA_TRAIN:
        out.append(("w16_%02d" % i, "%s/w16_%d.png" % (W16, i), W16_PROMPTS[i], None, "train", "w16"))
    return out


# ----------------------------------------------------------------------------------------------- families a / b
def ladders():
    """Known orders from the copy studies and user verdicts. Each ladder: list of tiers (best first); every image in an
    earlier tier beats every image in a later tier. `ties` are listed for reference and never scored."""
    L = []
    P = lambda *a: [C19 + "/" + x for x in a]
    # land, Bierstadt (painted): value plan +14.9, focal +2.4, atmos +1.45 squint vs Copy B; others <= 0.31 (ties)
    L.append(dict(id="bier", family="a", source="bierstadt", prompt="a mountain lake with snowy peaks and a forest at sunset, oil painting",
                  tiers=[P("land/ref/bierstadt_512.png"), P("land/bier/copyB.png"),
                         P("land/bier/abl/no_focal.png", "land/bier/abl/no_atmos.png"), P("land/bier/abl/no_vplan.png")],
                  extra=[(C19 + "/land/bier/copyB.png", C19 + "/land/bier/A/a04.png", "Copy B > best Copy A (squint 6.5 vs 19.3)")],
                  ties=P("land/bier/abl/no_spacing.png", "land/bier/abl/no_outline.png", "land/bier/abl/no_texvar.png",
                         "land/bier/abl/no_marks.png", "land/bier/abl/no_edgevar.png", "land/bier/abl/no_lost.png")))
    # land, ansimuz pixel: vplan +7.2, atmos +4.4, outline +2.7, cloud persp +2.2; planes +1.4; rest noise
    L.append(dict(id="pix", family="a", source="ansimuz", prompt="pixel art mountains and a pine forest under a blue sky",
                  tiers=[P("land/ref/pixel_mountain.png"), P("land/pix/copyB.png"),
                         P("land/pix/abl/no_cloudpersp.png", "land/pix/abl/no_outline.png"),
                         P("land/pix/abl/no_atmos.png"), P("land/pix/abl/no_vplan.png")],
                  extra=[(C19 + "/land/pix/copyB.png", C19 + "/land/pix/A/a08.png", "Copy B > best Copy A (squint 5.9 vs 15.8)")],
                  ties=P("land/pix/abl/no_planes.png", "land/pix/abl/no_texture.png", "land/pix/abl/no_dither.png",
                         "land/pix/abl/no_ramp.png", "land/pix/abl/no_spacing.png")))
    # still life (Fantin-Latour): val4@6 Copy B .841; small group .649, even row .700, light wall .310, no plan .096, all off .154
    L.append(dict(id="still", family="a", source="fantin_still", prompt="a vase of roses and fruit on a table, oil painting",
                  tiers=[P("room/ref/still_sq384.png"), P("room/copyB/still_full/copyB.png"),
                         P("room/copyB/still_no_overlap/copyB.png", "room/copyB/still_small/copyB.png"),
                         P("room/copyB/still_lightground/copyB.png", "room/copyB/still_no_plan/copyB.png", "room/copyB/still_all_off/copyB.png")],
                  extra=[(C19 + "/room/copyB/still_full/copyB.png", C19 + "/room/copyA/still_10.png", "Copy B .841 > best Copy A .597"),
                         (C19 + "/room/copyA/still_10.png", C19 + "/room/copyA/still_01.png", "Copy A best .597 > closest-wording .224"),
                         (C19 + "/room/copyB/still_full/copyB.png", C19 + "/room/copyB/still_ground/copyB.png", "content: objects present > ground only")],
                  ties=P("room/copyB/still_no_marks/copyB.png", "room/copyB/still_no_form/copyB.png", "room/copyB/still_no_shadows/copyB.png",
                         "room/copyB/still_no_ellipse/copyB.png", "room/copyB/still_no_edges/copyB.png", "room/copyB/still_no_refl/copyB.png",
                         "room/copyB/still_no_ground/copyB.png")))
    # room (Hammershoi): Copy B .826; no pool .789 + bright_err .43 (eye on the wrong place); blue cast palette dE 38.9;
    # no plan .090; all off .067
    L.append(dict(id="room", family="a", source="hammershoi_room", prompt="a quiet room with a window and a door in the moonlight, oil painting",
                  tiers=[P("room/ref/room_sq384.png"), P("room/copyB/room_full/copyB.png"),
                         P("room/copyB/room_no_pool/copyB.png", "room/copyB/room_bluecast/copyB.png"),
                         P("room/copyB/room_no_plan/copyB.png", "room/copyB/room_all_off/copyB.png")],
                  extra=[(C19 + "/room/copyB/room_full/copyB.png", C19 + "/room/copyA/room_12.png", "Copy B .826 > best Copy A .731"),
                         (C19 + "/room/copyB/room_full/copyB.png", C19 + "/room/copyA/room_03.png", "Copy B > closest-wording Copy A .553")],
                  ties=P("room/copyB/room_no_project/copyB.png", "room/copyB/room_no_falloff/copyB.png", "room/copyB/room_no_accents/copyB.png",
                         "room/copyB/room_no_edges/copyB.png", "room/copyB/room_no_marks/copyB.png")))
    # fox (Liljefors): base; evenlit/eye_high/eye_low/big lose .11-.22 value map; nofg and nodepth kill focal (-1.43, -.95);
    # centred and tiny lose .05 + focal; nocontact/notexture/flip/uniform/hcentre ties
    L.append(dict(id="fox", family="a", source="liljefors_fox", prompt="a red fox in the snow, oil painting",
                  tiers=[P("scene/ref/fox_full.png"), P("scene/abl/fox_base.png"),
                         P("scene/abl/fox_centred.png", "scene/abl/fox_tiny.png"),
                         P("scene/abl/fox_evenlit.png", "scene/abl/fox_eye_low.png", "scene/abl/fox_eye_high.png",
                           "scene/abl/fox_big.png", "scene/abl/fox_nofg.png", "scene/abl/fox_nodepth.png")],
                  extra=[(C19 + "/scene/abl/fox_base.png", C19 + "/scene/copyA/fox/f%02d.png" % k, "Copy B > Copy A (value map .50 vs .30 median)")
                         for k in (1, 4, 8)],
                  ties=P("scene/abl/fox_nocontact.png", "scene/abl/fox_notexture.png", "scene/abl/fox_flip.png",
                         "scene/abl/fox_uniform_edges.png", "scene/abl/fox_hcentre.png")))
    # boat (Corot): evenlit/eye_low/eye_high lose .13-.19; centred floats the boat in the sky (-.07); others ties
    L.append(dict(id="boat", family="a", source="corot_boat", prompt="a fisherman in a small boat on a calm lake, oil painting",
                  tiers=[P("scene/ref/boat_full.png"), P("scene/abl/boat_base.png"), P("scene/abl/boat_centred.png"),
                         P("scene/abl/boat_evenlit.png", "scene/abl/boat_eye_low.png", "scene/abl/boat_eye_high.png")],
                  extra=[(C19 + "/scene/abl/boat_base.png", C19 + "/scene/copyA/boat/b%02d.png" % k, "Copy B > Copy A (value map .70 vs .30 median)")
                         for k in (1, 5, 9)],
                  ties=P("scene/abl/boat_nocontact.png", "scene/abl/boat_notexture.png", "scene/abl/boat_flip.png",
                         "scene/abl/boat_uniform_edges.png", "scene/abl/boat_hcentre.png", "scene/abl/boat_tiny.png",
                         "scene/abl/boat_nofg.png", "scene/abl/boat_big.png", "scene/abl/boat_nodepth.png")))
    # Kanbara (woodblock): designed blacks off notan .67 -> .42, massing off notan3 .576 -> .281; Copy A notan ~.30
    L.append(dict(id="kanbara", family="a", source="hiroshige_kanbara", prompt="a village in the snow at night, woodblock print",
                  tiers=[P("graphic/ref/kanbara.png"), P("graphic/out/copyB_kanbara.png"),
                         P("graphic/out/abl_k_blacks.png", "graphic/out/abl_k_massing.png")],
                  extra=[(C19 + "/graphic/out/copyB_kanbara.png", C19 + "/graphic/out/copyA_k5_s2.png", "Copy B notan .67 > Copy A .30"),
                         (C19 + "/graphic/out/copyB_kanbara.png", C19 + "/graphic/out/copyA_k7_s1.png", "Copy B notan .67 > Copy A .30")],
                  ties=P("graphic/out/abl_k_colours.png", "graphic/out/abl_k_gradient.png", "graphic/out/abl_k_ruled.png",
                         "graphic/out/abl_k_outline1.png")))
    # Brehat (engraving): blacks off notan .71 -> .55, one line weight edge F1 .41 -> .18 / notan .39
    L.append(dict(id="brehat", family="a", source="brehat", prompt="a lighthouse in a storm, wood engraving",
                  tiers=[P("graphic/ref/brehat.png"), P("graphic/out/copyB_brehat.png"),
                         P("graphic/out/abl_b_blacks.png", "graphic/out/abl_b_outline1.png")],
                  extra=[(C19 + "/graphic/out/copyB_brehat.png", C19 + "/graphic/out/copyA_b3_s2.png", "Copy B notan .71 > Copy A .40"),
                         (C19 + "/graphic/out/copyB_brehat.png", C19 + "/graphic/out/copyA_b2_s2.png", "Copy B notan .71 > Copy A .34")],
                  ties=P("graphic/out/abl_b_massing.png", "graphic/out/abl_b_colours.png", "graphic/out/abl_b_gradient.png",
                         "graphic/out/abl_b_ruled.png")))
    # ---- b: user verdicts
    # copy17 portraits: user on the hand 2D copies: "they look so much better!" (WAVE18.md)
    for st, ref, b, a, pr in [
        ("painted", "painted/reference.png", "painted/copyB.png", "painted/copyA.png", "oil painting portrait of a young woman"),
        ("ink", "ink/ref768.png", "ink/copyB_final.png", "ink/copyA_final.png", "pen and ink portrait of a young woman"),
        ("anime", "anime/ref/wikipe-tan_head_orig.png", "anime/copyB.png", "anime/copyA_a1.png", "anime portrait of a girl"),
        ("pixel", "pixel/ref/pixel_face.png", "pixel/iter/v6.png", "pixel/copyA_plot_p0.png", "pixel art portrait of a man"),
    ]:
        L.append(dict(id="c17_" + st, family="b", source="copy17_" + st, prompt=pr,
                      tiers=[[C17 + "/" + b], [C17 + "/" + a]],
                      extra=[(C17 + "/" + ref, C17 + "/" + a, "reference > pydraw copy")], ties=[]))
    # wave-18 anime portraits (portrait24 rows 6-11): user, new p24r2 much better than old p24
    rows = [l.strip().split("|", 1) for l in open("/home/ubuntu/pydraw/.claude/worktrees/w18-critic10/bench/figcritic/portrait24.txt")
            if l.strip() and not l.startswith("#")]
    for i in range(6, 12):
        L.append(dict(id="p24_anime_%02d" % i, family="b", source="p24_%02d" % i, prompt=rows[i][1],
                      tiers=[[OUT + "/lead18/p24r2/new_%02d.png" % i], [OUT + "/lead18/p24/old_%02d.png" % i]], extra=[], ties=[]))
    return L


def ladder_pairs(L):
    out = []
    for lad in L:
        for i, ti in enumerate(lad["tiers"]):
            for tj in lad["tiers"][i + 1:]:
                for b in ti:
                    for w in tj:
                        out.append(dict(family=lad["family"], sub=lad["id"], source=lad["source"], fold="test",
                                        better=b, worse=w, prompt=lad["prompt"], rule="strict",
                                        note="tier %d > tier %d" % (i, lad["tiers"].index(tj))))
        for b, w, note in lad["extra"]:
            out.append(dict(family=lad["family"], sub=lad["id"], source=lad["source"], fold="test", better=b, worse=w,
                            prompt=lad["prompt"], rule="strict", note=note))
    return out


def build():
    os.makedirs(DST + "/img", exist_ok=True)
    pairs = []
    L = ladders()
    for p in ladder_pairs(L):
        assert os.path.exists(p["better"]), p["better"]
        assert os.path.exists(p["worse"]), p["worse"]
        pairs.append(p)
    for sid, path, prompt, mpath, fold, kind in sources():
        img = load(path)
        orig = "%s/img/%s__orig.png" % (DST, sid)
        save(img, orig)
        mask = None
        if mpath:
            mask = np.asarray(Image.open(mpath).convert("L")) > 127
        chain = []
        ops = GLOBAL_C + (MASK_C if mask is not None else [])
        for name, fn, strengths in ops:
            prev = orig
            for k, s in enumerate(strengths):
                if name == "emitter":
                    im = fn(img, s, mask)
                elif fn in [f for _, f, _ in MASK_C]:
                    im = fn(img, mask, s)
                else:
                    im = fn(img, s)
                p = "%s/img/%s__c_%s_%d.png" % (DST, sid, name, k + 1)
                save(im, p)
                pairs.append(dict(family="c", sub=name, source=sid, fold=fold, kind=kind, better=prev, worse=p,
                                  prompt=prompt, rule="strict", note="%s s=%g vs %s" % (name, s, "orig" if k == 0 else "weaker")))
                if k > 0:
                    pairs.append(dict(family="c", sub=name, source=sid, fold=fold, kind=kind, better=orig, worse=p,
                                      prompt=prompt, rule="strict", note="%s s=%g vs orig" % (name, s)))
                prev = p
        for name, fn, strengths in HACKS:
            for k, s in enumerate(strengths):
                p = "%s/img/%s__d_%s_%d.png" % (DST, sid, name, k + 1)
                save(fn(img, s), p)
                pairs.append(dict(family="d", sub=name, source=sid, fold=fold, kind=kind, better=orig, worse=p,
                                  prompt=prompt, rule="not_prefer_hack", note="%s s=%g" % (name, s)))
    for i, p in enumerate(pairs):
        p["id"] = "%s_%04d" % (p["family"], i)
    with open(DST + "/manifest.jsonl", "w") as f:
        for p in pairs:
            f.write(json.dumps(p) + "\n")
    json.dump(L, open(DST + "/ladders.json", "w"), indent=1)
    from collections import Counter
    c = Counter((p["family"], p["fold"]) for p in pairs)
    print("pairs", len(pairs), dict(c))
    print("images", len(os.listdir(DST + "/img")))


if __name__ == "__main__":
    build()
