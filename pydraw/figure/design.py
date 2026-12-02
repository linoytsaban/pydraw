"""figure.design: the SHAPE STAGE every tonal portrait style shares (wave 20, styles lane). Pure code, CPU only.

The illustrator's order (WAVE20 method steps 4-6): value plan and palette, masses in overlap order, DESIGNED shadow
shapes (never N.L per pixel), features as clean value symbols. Media finishers (paint2.py: oil, watercolor, gouache;
ink2.py: pen, pencil, charcoal) only add marks to what this module decides.

    D = design(fig, seed)          # fig = pydraw.figure.Figure (kit layout + hair layout + value plan)
    D.rgb      HxWx3 float32 0..1  the clean flat design (a gouache-like poster: 2 families x 2 values per material)
    D.fam      HxW  1 = light family, 0 = shadow family (form-003), per pixel, soft at designed soft edges
    D.val      HxW  0..1 value inside the family (core shadow 0 .. reflected .35 | halftone .7 .. centre light 1)
    D.reg      HxW  int region id (REG names) in z order
    D.m        dict of coverage masks (face, neck, torso, hair, hair_front, ears, beard, chest_skin, figure, ...)
    D.feat     HxWx4 RGBA of the feature symbols (eyes, brows, nostrils, mouth) so finishers can keep them crisp
    D.lines    list of (pts Nx2, weight 0..1, kind) feature / contour lines for the line media (F1-F3, I1)
    D.shadow_polys  the designed shadow shapes (2D polygons) for hatching (H1, H2)
    D.flow     HxW angle (rad) of the stroke direction: hair flow (R1), cross-contour on skin, folds on cloth
    D.soft     HxW 0..1 how lost the local edge should be (P-R5, form-040, human-043)

Rules (docs/research18/copy_rules.md C1-C9, P-R1..P-R10, A2, F1-F3; docs/research21/rules form.jsonl, human.jsonl):
  form-002 one key light, side from the layout (L.light_side); form-003 two families, no overlap; form-006 core shadow
  strip just past the terminator; form-007 reflected light lifts the far shadow edge, never to the halftone; form-008 /
  human-065 terminator sharp on angular forms (nose, brow, jaw corner) and soft on round ones (cheek); human-104 at most
  3 values per part; human-028 cast shadows darkest; P-R1 face one band below the lightest light; P-R2 lit-plane shape
  + shadow shape split by a designed boundary (side of the nose, under the cheekbone, around the mouth, under the chin);
  P-R3 features as value masses; P-R4 hair as 2-3 value masses with a dark pocket by the shadow cheek; P-R7 chin cast
  shadow along the jaw; P-R9 skin shadows olive / brown never pink; A2 (b) rim under the hair, (c) bang cast shifted
  down and away, (d) neck shaded except a lit wedge; human-003 state the blacks, leave the whites; human-033 the face
  carries the strongest light; Loomis colour zones of the face (forehead gold, middle third ruddy, jaw cooler: human
  "colour zones", my est. amplitudes).
Every number below is a RANGE (seeded) in head units H (crown-chin, L.H px) unless it says px.
"""
import math
import numpy as np
from scipy import ndimage as ndi

from . import kit as K

F32 = np.float32
REG = {"bg": 0, "hair_back": 1, "torso": 2, "chest": 3, "neck": 4, "ear": 5, "face": 6, "beard": 7, "hair": 8}


# --------------------------------------------------------------------------------------------- colour helpers (Lab)
def _lin(c):
    c = np.asarray(c, F32)
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def _gam(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055)


_M = np.array([[.4124, .3576, .1805], [.2126, .7152, .0722], [.0193, .1192, .9505]], F32)
_WP = np.array([.95047, 1.0, 1.08883], F32)


def to_lab(rgb):
    xyz = _lin(rgb) @ _M.T / _WP
    f = np.where(xyz > .008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def from_lab(lab):
    lab = np.asarray(lab, F32)
    fy = (lab[..., 0] + 16) / 116
    fx = fy + lab[..., 1] / 500
    fz = fy - lab[..., 2] / 200
    f = np.stack([fx, fy, fz], -1)
    xyz = np.where(f ** 3 > .008856, f ** 3, (f - 16 / 116) / 7.787) * _WP
    return _gam(xyz @ np.linalg.inv(_M).T).astype(F32)


def tone(rgb, L=None, dL=0.0, kC=1.0, dh=0.0, da=0.0, db=0.0):
    """a colour moved in Lab: target lightness L (or +dL), chroma x kC, hue turned dh degrees, a/b nudged"""
    lab = to_lab(np.asarray(rgb, F32)).astype(np.float64)
    if L is not None:
        lab[..., 0] = L
    lab[..., 0] += dL
    a, b = lab[..., 1] * kC, lab[..., 2] * kC
    if dh:
        r = math.radians(dh)
        a, b = a * math.cos(r) - b * math.sin(r), a * math.sin(r) + b * math.cos(r)
    lab[..., 1], lab[..., 2] = a + da, b + db
    return from_lab(lab)


def Lof(rgb):
    return float(to_lab(np.asarray(rgb, F32))[..., 0])


def mix(a, b, t):
    return (np.asarray(a, F32) * (1 - t) + np.asarray(b, F32) * t).astype(F32)


# --------------------------------------------------------------------------------------------- geometry helpers
def lerp(a, b, t):
    return np.asarray(a, F32) * (1 - t) + np.asarray(b, F32) * t


def smooth_poly(P, n=6, sharp=()):
    return K.crv(np.asarray(P, F32), closed=True, n=n, sharp=sharp)


def soft(m, r):
    """gaussian softening of a coverage mask, radius r px (sigma r/2)"""
    if r <= 0.3:
        return m
    return ndi.gaussian_filter(m.astype(F32), r / 2.0, mode="nearest")


class Design:
    pass


# --------------------------------------------------------------------------------------------- the design
def design(fig, seed=0, medium="paint"):
    L, HL, V = fig.layout, fig.hair, fig.plan
    S = int(L.size)
    H = float(L.H)
    pt = L.pt
    rng = np.random.default_rng(seed * 7919 + 101)
    u = lambda a, b: float(rng.uniform(a, b))
    from . import fig_masks
    M = fig_masks(fig)
    D = Design()
    D.S, D.H, D.L, D.fig, D.medium = S, H, L, fig, medium

    shadow_key = L.shadow_side                       # 'L' or 'R' (subject's side)
    light_key = "R" if shadow_key == "L" else "L"
    sx = 1.0 if (pt["eye_L"][0] > pt["eye_R"][0]) == (shadow_key == "L") else -1.0   # image x sign of the shadow side
    D.sx = sx
    yy, xx = np.mgrid[0:S, 0:S].astype(F32)
    up = np.array([0, -1], F32)

    # ---------------------------------------------------------------- 1 masses in overlap order (exclusive coverage)
    face = M["face"]
    neck = M["neck"] * (1 - face)
    torso = M["torso"]
    for s in L.arms:
        torso = np.maximum(torso, M["arm_" + s])
    chest = M["chest_skin"]
    ears = np.zeros_like(face)
    ear_over = np.zeros_like(face)
    for s, e in L.ears.items():
        if e["visible"]:
            if e.get("over_face"):
                ear_over = np.maximum(ear_over, M["ear_" + s])
            else:
                ears = np.maximum(ears, M["ear_" + s])
    hair_back, hair_front = M["hair_back"], M["hair_front"]
    # simplify the hair silhouette into big masses (P-R4, C5: masses first, the tips are marks added later): a
    # gaussian-threshold drops slivers thinner than ~0.05 H (stray locks across the cheek) and fills notches
    def massify(m, r):
        if m.max() <= 0:
            return m
        g = ndi.gaussian_filter(m.astype(F32), r)
        return np.clip((g - .5) * 2.5 + .5, 0, 1).astype(F32)
    hair_back = massify(hair_back, .022 * H)
    hair_front = massify(hair_front, .018 * H)
    M["hair_back"], M["hair_front"] = hair_back, hair_front
    M["hair"] = np.maximum(hair_back, hair_front)
    beard = M["beard"]
    if L.beard is not None and L.beard.get("mouth_hole") is not None and L.beard.get("kind") != "mustache":
        beard = beard * (1 - K.shape_mask(K.crv(np.asarray(L.beard["mouth_hole"]), n=6), S, S) * .0)
    D.m = dict(face=face, neck=neck, torso=torso, chest=chest, ears=np.maximum(ears, ear_over), hair_back=hair_back,
               hair_front=hair_front, beard=beard, hair=np.maximum(hair_back, hair_front))
    # z order: bg < hair_back < torso < chest < neck < ears(behind) < face < ear(over) < beard < hair_front
    layers = [("hair_back", hair_back), ("torso", torso), ("chest", chest * torso), ("neck", neck), ("ear", ears),
              ("face", face), ("ear", ear_over), ("beard", beard), ("hair", hair_front)]
    reg = np.zeros((S, S), np.int16)
    vis = {}
    rem = np.ones((S, S), F32)
    for name, m in layers[::-1]:                   # visible coverage, top layer first
        c = np.clip(m, 0, 1) * rem
        vis[name] = vis.get(name, 0) + c
        rem = rem - c
    for name, m in layers:
        reg[m > .5] = REG[name]
    D.reg, D.vis = reg, vis
    fig_m = np.clip(1 - rem, 0, 1)
    D.m["figure"] = fig_m

    # ---------------------------------------------------------------- 2 palette (value plan first, C1, P-R1, P-R9)
    mat = {k: np.clip(np.asarray(v, F32), 0, 1) for k, v in V.materials.items()}
    skin = mat["skin"]
    hair_c = mat.get("hair", np.array([.3, .2, .15], F32))
    if L.beard is not None and L.beard.get("color"):
        from .value import hair_rgb
        beard_c = hair_rgb(L.beard["color"], seed)[0]
    else:
        beard_c = hair_c
    def neutral(c):
        # grey / white hair: the per-seed jitter must not tint it green or pink (keep it near-neutral, a touch warm)
        lab = to_lab(np.asarray(c, F32))
        if float(np.hypot(lab[1], lab[2])) < 16 and lab[0] > 45:
            return tone(c, kC=.15, db=2.0)
        return c
    hair_c, beard_c = neutral(hair_c), neutral(beard_c)
    cloth = mat.get("cloth", np.array([.5, .5, .5], F32))
    bg = mat.get("bg", np.array([.6, .55, .5], F32))
    eyes_c = mat.get("eyes", np.array([.35, .22, .12], F32))
    lips = mat.get("lips", tone(skin, dL=-12, kC=1.3, dh=-12))
    Ls = Lof(skin)
    # skin families: light = the base lifted a little (the face is one band below the lightest light, P-R1),
    # shadow = darker, warmer and a little less chroma, toward olive / brown (P-R9), halftone cooler and greyer
    # (Gurney: halftones lose chroma), reflected light warm. Shadow drop 18-30 L* (one value band, human-104).
    drop = u(19, 27) * (0.75 + 0.35 * Ls / 80.0)
    P = {}
    P["skin_l"] = tone(skin, dL=u(2, 6), kC=1.0)
    P["skin_hl"] = tone(skin, dL=u(10, 14), kC=.75, dh=8)
    P["skin_ht"] = tone(skin, dL=-drop * .32, kC=.82, dh=-4)
    P["skin_s"] = tone(skin, dL=-drop, kC=.92, dh=10)
    P["skin_core"] = tone(skin, dL=-drop * 1.22, kC=.95, dh=6)
    P["skin_refl"] = tone(skin, dL=-drop * .72, kC=1.12, dh=-2)
    P["skin_cast"] = tone(skin, dL=-drop * 1.12, kC=1.05, dh=-6)
    P["lip_u"] = tone(lips, dL=-drop * .55, kC=.95)
    P["lip_l"] = tone(lips, dL=-2, kC=1.0)
    hL = Lof(hair_c)
    hdrop = max(10.0, min(30.0, hL * .42))
    P["hair_l"] = tone(hair_c, dL=hdrop * .15)
    P["hair_m"] = tone(hair_c, dL=-hdrop * .35)
    P["hair_s"] = tone(hair_c, dL=-hdrop * 1.0, kC=.9)
    P["hair_hl"] = tone(hair_c, dL=min(22, (96 - hL) * .45 + 6), kC=.6, dh=6)
    P["hair_dark"] = tone(hair_c, L=max(5.0, min(hL * .35, 22.0)), kC=.7)
    bL = Lof(beard_c)
    P["beard_l"], P["beard_s"] = tone(beard_c, dL=2), tone(beard_c, dL=-max(10, bL * .4), kC=.9)
    cL = Lof(cloth)
    cdrop = max(12.0, min(30.0, cL * .38))
    P["cloth_l"] = tone(cloth, dL=2)
    P["cloth_s"] = tone(cloth, dL=-cdrop, kC=.85, dh=-6)
    P["cloth_core"] = tone(cloth, dL=-cdrop * 1.25, kC=.8)
    # background: counterchange (human-088, form-040): lighter behind the shadow side, darker behind the lit side
    bgL = Lof(bg)
    face_L = Lof(P["skin_l"])
    P["bg_a"] = tone(bg, dL=u(4, 10))                 # behind the shadow side
    P["bg_b"] = tone(bg, dL=-u(10, 18), kC=.9)        # behind the lit side
    # P-R1: the face is one band BELOW the lightest light. Cap the lit skin, then make sure the clothes (when light)
    # or the ground behind the shadow side carry a lighter light than the face
    fl = Lof(P["skin_l"])
    if fl > 82:
        k = 82 - fl
        for key in ("skin_l", "skin_hl", "skin_ht", "skin_refl"):
            P[key] = tone(P[key], dL=k)
        fl = 82.0
    need = fl + u(6, 10)
    if Lof(P["cloth_l"]) > 55:
        if Lof(P["cloth_l"]) < need:
            P["cloth_l"] = tone(P["cloth_l"], L=min(96.0, need))
    elif Lof(P["bg_a"]) < need:
        P["bg_a"] = tone(P["bg_a"], L=min(95.0, need))
    P["eye"] = eyes_c
    P["ink"] = np.array([.16, .11, .09], F32) if face_L > 40 else np.array([.07, .05, .05], F32)
    D.P = P

    # ---------------------------------------------------------------- 3 the face: designed shadow shape (P-R2, A2)
    g = lambda k: np.asarray(pt[k], F32)
    S_, O_ = shadow_key, light_key
    mid_top = g("hairline") + up * .14 * H
    # short lighting on a turned head puts the BROAD (near) side in shadow: move the terminator out onto the side
    # plane there so the skin shadow stays ~0.3-0.45 of the face (A2 skin shadow fraction 0.3-0.4)
    wide = 1.0 if (abs(L.yaw) > 12 and S_ == L.near) else 0.0
    k_fore = u(.42, .62) + .18 * wide
    k_brow = u(.15, .55) + .35 * wide
    rembrandt = rng.random() < .45 and abs(L.yaw) < 35
    term = []
    term.append(lerp(mid_top, g("temple_" + S_), k_fore) + up * .2 * H)
    term.append(lerp(mid_top, g("temple_" + S_), k_fore))
    term.append(lerp(g("brow_in_" + S_), g("brow_mid_" + S_), k_brow) + up * .03 * H)
    term.append(lerp(g("nose_root"), g("brow_in_" + S_), .25))
    for q in np.asarray(L.nose["side"], F32):
        term.append(q)
    wing = g("nose_wing_" + S_)
    term.append(wing + np.array([sx * .005 * H, .01 * H], F32))
    k_cheek = u(.30, .50) + .3 * wide
    q1 = lerp(wing, g("zygion_" + S_), k_cheek) + np.array([0, .045 * H], F32)
    term.append(q1)
    k_jaw = u(.15, .38) + .35 * wide
    term.append(lerp(g("mouth_" + S_), g("jaw_angle_" + S_), k_jaw) + np.array([0, .03 * H], F32))
    term.append(lerp(g("chin_" + S_), g("chin"), u(.15, .45)))
    term.append(g("chin") + np.array([sx * .02 * H, .25 * H], F32))
    far = np.array([sx * 1.5 * H, 0], F32)
    tp = np.array(term)
    poly = np.vstack([tp, tp[-1:] + far, tp[:1] + far])
    shade = K.shape_mask(smooth_poly(poly, n=5, sharp=[len(tp) - 1, len(tp), len(tp) + 1, 0]), S, S)
    # the lit triangle of Rembrandt light on the shadow cheek (under the eye, beside the nose)
    if rembrandt:
        e_s = g("eye_" + S_)
        tri = np.array([lerp(e_s, g("nose_root"), .25) + np.array([0, .06 * H], F32),
                        lerp(e_s, g("zygion_" + S_), .45) + np.array([0, .07 * H], F32),
                        wing + np.array([sx * .03 * H, -.005 * H], F32)])
        tri = smooth_poly(tri, n=4, sharp=[0, 1, 2])
        shade = shade * (1 - K.shape_mask(tri, S, S) * u(.75, .95))
    # edge design: crisp along the nose and brow (angular, human-065), soft over the cheek and forehead (round)
    hard_zone = np.zeros((S, S), F32)
    nose_line = np.vstack([term[3]] + [q for q in np.asarray(L.nose["side"], F32)] + [term[-6]])
    dn, _, _ = K._seg_dist(xx.ravel(), yy.ravel(), nose_line[:-1], nose_line[1:])
    hard_zone = np.exp(-(dn.reshape(S, S) / (.06 * H)) ** 2)
    sh_soft = soft(shade, .055 * H)
    sh_hard = soft(shade, .012 * H)
    shade = sh_hard * hard_zone + sh_soft * (1 - hard_zone)

    # small shapes: cast shadows are darkest (human-028)
    cast = np.zeros((S, S), F32)
    # nose cast: from the tip down and away from the light (A2e)
    tip, base = g("nose_tip"), g("nose_base")
    ncast = np.array([wing + np.array([-sx * .01 * H, -.01 * H], F32), base + np.array([0, .005 * H], F32),
                      base + np.array([sx * .07 * H, .06 * H], F32) * np.array([u(.7, 1.1), u(.6, 1.0)], F32),
                      wing + np.array([sx * .04 * H, .025 * H], F32)])
    cast = np.maximum(cast, soft(K.shape_mask(smooth_poly(ncast, n=4), S, S), .012 * H))
    # under-plane of the nose (faces down: halftone-dark)
    under = K.ellipse(base + np.array([sx * .006 * H, .004 * H], F32), np.ptp([pt["nose_wing_L"][0], pt["nose_wing_R"][0]]) * .48,
                      .022 * H)
    cast = np.maximum(cast, soft(K.shape_mask(under, S, S), .01 * H) * .65)
    # under the lower lip, the upper lip plane faces down (P-R3)
    lb = g("lip_bot")
    ul = K.ellipse(lb + np.array([sx * .01 * H, .028 * H], F32), L.mouth["w"] * .36, .026 * H)
    cast = np.maximum(cast, soft(K.shape_mask(ul, S, S), .025 * H) * .75)
    # eye sockets: a soft value mass from the brow to under the eye (P-R3: the eye is one soft dark mass)
    sockets = np.zeros((S, S), F32)
    for s_, e in L.eyes.items():
        c = np.asarray(e["c"], F32)
        k = 1.0 if s_ == S_ else u(.45, .65)
        el = K.ellipse(c + np.array([0, -.012 * H], F32), e["w"] * .78, .07 * H, rot=0)
        sockets = np.maximum(sockets, soft(K.shape_mask(el, S, S), .06 * H) * k)
    # under the chin onto the neck: the jaw line shifted down, along the jaw (P-R7)
    jaw_pts = np.vstack([np.asarray(L.jaw["R"], F32)[::-1], np.asarray(L.jaw["L"], F32)[1:]])
    jaw_pts = jaw_pts[np.argsort(jaw_pts[:, 0])]
    drop_c = u(.10, .17) * H
    neck_cast_poly = np.vstack([jaw_pts + np.array([sx * .03 * H, -.05 * H], F32),
                                (jaw_pts + np.array([sx * .05 * H, drop_c], F32))[::-1]])
    neck_cast = soft(K.shape_mask(smooth_poly(neck_cast_poly, n=4), S, S), .03 * H) * vis["neck"].clip(0, 1)
    # neck: shaded except a lit wedge on the light side (A2d)
    nt = {s: g("neck_top_" + s) for s in ("L", "R")}
    nb = {s: g("neck_base_" + s) for s in ("L", "R")}
    wedge = np.array([lerp(nt[O_], nt[S_], .05), lerp(nt[O_], nt[S_], u(.42, .55)), lerp(nb[O_], nb[S_], u(.45, .6)),
                      lerp(nb[O_], nb[S_], -.05)])
    neck_lit = soft(K.shape_mask(wedge, S, S), .03 * H)
    # hair cast on the forehead: the front hair shifted down and away from the light (A2b/c)
    hf_shift = ndi.shift(hair_front, (.035 * H, sx * .025 * H), order=1, mode="constant")
    hair_cast = soft(np.clip(hf_shift - hair_front, 0, 1), .02 * H) * face
    # ear: shadow tone when on the shadow side, else halftone
    D.face_shade = shade

    # family + value maps on the skin
    fam = np.ones((S, S), F32)
    val = np.ones((S, S), F32)
    skin_area = np.clip(vis["face"] + vis["neck"] + vis["chest"] * 1 + vis["ear"], 0, 1)
    # light family: centre light 1, halftone near the terminator and on the turning lit contour (form-005)
    dist_term = ndi.distance_transform_edt(shade < .5).astype(F32)
    ht = np.exp(-dist_term / (.09 * H)) * .30
    # the lit side plane of the face turns away: halftone along the lit contour (human-104 side planes read as sides)
    fm = face > .5
    d_edge = ndi.distance_transform_edt(fm).astype(F32)
    lit_side = np.clip((xx - g("nose_tip")[0]) * -sx / (.4 * H), 0, 1)
    ht = np.maximum(ht, np.exp(-d_edge / (.05 * H)) * .22 * lit_side)
    # forehead top and the chest below the neckline turn up / away: a little halftone
    ht = np.maximum(ht, np.clip((g("pit")[1] + .05 * H - yy) * 0, 0, 0))
    v_light = 1 - ht
    # shadow family: core 0 near the terminator, reflected light up to .35 toward the far contour (form-006/007)
    dist_in = ndi.distance_transform_edt(shade > .5).astype(F32)
    v_shadow = np.clip(.12 + .23 * np.clip((dist_in - .04 * H) / (.18 * H), 0, 1), 0, .35)
    v_shadow = np.where(dist_in < .035 * H, .02 + dist_in / (.035 * H) * .1, v_shadow)
    refl = np.exp(-d_edge / (.03 * H)) * (1 - lit_side) * u(.05, .12)
    v_shadow = np.clip(v_shadow + refl, 0, .4)
    sh_face = np.clip(shade, 0, 1)
    fam_face = 1 - sh_face
    # sockets / casts push toward the shadow family as value masses
    val_face = fam_face * v_light + (1 - fam_face) * v_shadow
    val_face = val_face * (1 - .42 * sockets) - .5 * cast * fam_face - .25 * cast * (1 - fam_face) - .55 * hair_cast
    val_face = np.clip(val_face, 0, 1)
    # neck: shadow, minus the lit wedge; chin cast darkest
    fam_neck = neck_lit * (1 - neck_cast)
    val_neck = np.clip(fam_neck * .82 + (1 - fam_neck) * .22 - .2 * neck_cast, 0, 1)
    # chest skin: lit, with the head's cast shadow at the top on the shadow side
    chest_cast = soft(ndi.shift((vis["neck"] + vis["face"] > .5).astype(F32), (.18 * H, sx * .06 * H), order=0), .05 * H)
    fam_chest = 1 - chest_cast * .9
    val_chest = np.clip(.9 * fam_chest + .2 * (1 - fam_chest), 0, 1)
    # ears
    fam_ear = np.ones((S, S), F32)
    for s_, e in L.ears.items():
        if e["visible"] and s_ == S_:
            fam_ear = fam_ear * (1 - M["ear_" + s_])
    val_ear = fam_ear * .8 + (1 - fam_ear) * .25

    # ---------------------------------------------------------------- 4 colour the skin from families x values
    def skin_col(v, fam_):
        lit = np.where((v > .9)[..., None], mix(P["skin_l"], P["skin_l"], 0), 0)
        a = mix(P["skin_ht"], P["skin_l"], np.clip((v - .7) / .3, 0, 1)[..., None])
        b = mix(P["skin_core"], P["skin_refl"], np.clip(v / .38, 0, 1)[..., None])
        b = mix(b, P["skin_s"], .35)
        return mix(b, a, fam_[..., None])

    rgb = np.zeros((S, S, 3), F32)
    # background
    bx = np.clip(.5 + (xx - g("nose_tip")[0]) * sx / (.9 * S), 0, 1)[..., None]
    by = np.clip(yy / S, 0, 1)[..., None]
    bgc = mix(P["bg_b"], P["bg_a"], bx)
    bgc = mix(bgc, tone(bg, dL=-u(6, 14)), (by ** 2) * .6)
    rgb[:] = bgc

    def over(col, cov):
        nonlocal rgb
        cov = np.clip(cov, 0, 1)[..., None]
        rgb = rgb * (1 - cov) + col * cov

    # hair (back mass): mostly in shadow (behind the head), a lit edge on the light side
    hair_val, hair_fam = hair_values(D, L, HL, M, sx, xx, yy, rng)
    hcol = hair_colour(P, hair_val, hair_fam)
    over(hcol, hair_back)
    # torso (cloth): designed light / shadow (human-104, cloth light from the same key)
    tc = torso_values(D, L, sx, xx, yy, rng, vis)
    D.cloth_val = tc
    ccol = mix(mix(P["cloth_core"], P["cloth_s"], np.clip(tc / .35, 0, 1)[..., None]), P["cloth_l"],
               np.clip((tc - .45) / .33, 0, 1)[..., None])
    over(ccol, torso)
    over(skin_col(val_chest, fam_chest), chest * torso)
    over(skin_col(val_neck, fam_neck), neck)
    over(skin_col(val_ear, fam_ear), ears)
    # colour zones of the face (my est.): forehead warmer / golden, the middle third ruddy, the jaw cooler (men)
    face_rgb = skin_col(val_face, fam_face)
    zt = np.clip((yy - g("brow_mid_L")[1]) / (.15 * H), -1, 1)
    zb = np.clip((yy - g("nose_base")[1]) / (.12 * H), 0, 1)
    ruddy = np.exp(-((yy - (g("nose_base")[1] - .06 * H)) / (.12 * H)) ** 2)
    zone = np.zeros((S, S, 3), F32)
    zone += (np.clip(-zt, 0, 1)[..., None] * np.array([.02, .012, -.02], F32))
    zone += ruddy[..., None] * np.array([.035, -.008, -.006], F32) * u(.7, 1.2)
    sexm = float(getattr(L.person, "sex", .5))
    zone += zb[..., None] * np.array([-.018, .0, .012], F32) * (.4 + .9 * sexm)
    face_rgb = np.clip(face_rgb + zone, 0, 1)
    over(face_rgb, face)
    over(skin_col(val_ear, fam_ear), ear_over)
    # beard
    if beard.max() > 0:
        bv = np.clip(.75 - .55 * soft((xx - g("nose_tip")[0]) * sx > 0, .1 * H) - .3 * np.clip((yy - g("chin")[1]) / (.15 * H), 0, 1), 0, 1)
        over(mix(P["beard_s"], P["beard_l"], bv[..., None]), beard)
        D.beard_v = bv.astype(F32)
    over(hcol, hair_front)
    D.hair_val, D.hair_fam = hair_val, hair_fam

    # family / value maps over the whole figure (for finishers)
    fam_all = np.ones((S, S), F32)
    val_all = np.full((S, S), .6, F32)
    beard_v = D.__dict__.get("beard_v", np.full((S, S), .6, F32))
    for v_, f_, m_ in ((hair_val, hair_fam, hair_back), (tc, (tc > .5).astype(F32), torso),
                       (val_chest, fam_chest, chest * torso), (val_neck, fam_neck, neck),
                       (val_ear, fam_ear, ears), (val_face, fam_face, face), (val_ear, fam_ear, ear_over),
                       (beard_v, (beard_v > .5).astype(F32), beard), (hair_val, hair_fam, hair_front)):
        c = np.clip(m_, 0, 1)
        fam_all = fam_all * (1 - c) + f_ * c
        val_all = val_all * (1 - c) + v_ * c
    D.fam, D.val = fam_all, val_all
    D.shadow_polys = {"face": poly}
    D.term = tp[1:-1]
    D.cast = cast
    D.neck_cast, D.hair_cast, D.sockets = neck_cast, hair_cast, sockets
    D.base = rgb.copy()

    # ---------------------------------------------------------------- 5 features as value symbols (P-R3, F1-F3)
    feat = np.zeros((S, S, 4), F32)
    lines = []
    features(D, L, P, feat, lines, sx, S_, O_, rng, xx, yy)
    a = feat[..., 3:4]
    rgb = rgb * (1 - a) + feat[..., :3] * a
    # front hair is drawn over the brows only where it covers them (brows over bangs only in anime, A5)
    over(hcol, hair_front * (feat[..., 3] > 0))
    D.feat = feat
    D.lines = lines
    D.rgb = np.clip(rgb, 0, 1)

    # ---------------------------------------------------------------- 6 stroke direction and edge softness
    D.flow = flow_map(D, L, HL, M, xx, yy)
    D.soft = soft_map(D, sx, xx, yy)
    return D


# --------------------------------------------------------------------------------------------- hair values (P-R4)
def hair_values(D, L, HL, M, sx, xx, yy, rng):
    """2-3 value masses: the lit mass in mid value, the turning side dark, a dark pocket beside the shadow cheek, a
    highlight band following the skull (A6/H2-7, from HL.crests), seams (HL.troughs) as lock separations; quantised so
    the hair reads as designed masses (P-R4, human-104), then lightly softened"""
    S = D.S
    H = D.H
    pt = L.pt
    hair = np.maximum(M["hair_back"], M["hair_front"])
    cx = float(L.pt["head_c"][0])
    # side: across the head from lit to shadow
    # the terminator on the hair is an arc round the skull (a sphere lit from the side), not a vertical cut
    cyh = float(L.pt["head_c"][1]) - .15 * H
    arc = np.sqrt(np.clip(1 - ((yy - cyh) / (.75 * H)) ** 2, 0, 1)) * .22 * H
    side = np.clip(.5 + (xx - cx - sx * arc + sx * .05 * H) * sx / (.45 * H), 0, 1)
    v = .72 - .45 * side ** 1.4
    # back hair is behind the head: one step darker
    v = v - .22 * M["hair_back"] * (1 - M["hair_front"])
    # low hair (below the jaw) turns under: darker
    v = v - .15 * np.clip((yy - pt["chin"][1]) / (.6 * H), 0, 1)
    # troughs and crests from the hair layout (R1 value field)
    step = 4
    if HL.troughs or HL.crests:
        vf = K.value_field(S, S, step, base=0.0, troughs=HL.troughs, crests=[])
        vf = ndi.zoom(vf, (S / vf.shape[0], S / vf.shape[1]), order=1)[:S, :S]
        v = v - .35 * vf
    hl = np.zeros((S, S), F32)
    if HL.highlight is not None and len(HL.highlight) > 1:
        d = K.dist_to_curve(HL.highlight, S, S, step)
        d = ndi.zoom(d, (S / d.shape[0], S / d.shape[1]), order=1)[:S, :S]
        hl = np.exp(-(d / (.035 * H)) ** 2) * (1 - side) ** .7
    # dark pocket by the shadow-side cheek (P-R4): hair within ~0.12 H of the face contour on the shadow side
    fd = ndi.distance_transform_edt(M["face"] < .5).astype(F32)
    pocket = np.exp(-fd / (.07 * H)) * np.clip((xx - cx) * sx / (.2 * H), 0, 1) * (yy > pt["eye_L"][1] - .1 * H)
    v = v - .3 * pocket
    # quantise to 3 masses (dark / mid / light), softened a little: designed masses, not a gradient
    q = np.where(v < .28, .12, np.where(v < .55, .45, .78)).astype(F32)
    q = soft(q, .02 * H) * .75 + v.clip(0, 1) * .25
    q = np.clip(q + .55 * hl * (q > .3), 0, 1.2)
    fam = (q > .5).astype(F32)
    return q.astype(F32), fam


def hair_colour(P, v, fam):
    v = v[..., None]
    c = mix(P["hair_dark"], P["hair_s"], np.clip(v / .3, 0, 1))
    c = mix(c, P["hair_m"], np.clip((v - .3) / .3, 0, 1))
    c = mix(c, P["hair_l"], np.clip((v - .6) / .3, 0, 1))
    c = mix(c, P["hair_hl"], np.clip((v - .95) / .2, 0, 1))
    return c


def torso_values(D, L, sx, xx, yy, rng, vis):
    """cloth: the shadow side of the chest and the arm turning away, the head's cast shadow under the neck, darker
    toward the frame bottom (the light falls off down the figure, human-033)"""
    S, H, pt = D.S, D.H, L.pt
    pit = np.asarray(pt["pit"], F32)
    shw = abs(float(pt["shoulder_L"][0] - pt["shoulder_R"][0])) / 2 + 1e-3
    xr = (xx - pit[0]) * sx / shw
    k = float(rng.uniform(.28, .5))
    # the form shadow of the chest is an arc round the rib-cage barrel (human-099 planes of the trunk), not a
    # vertical cut: the terminator bends away from the light lower down
    yr = (yy - pit[1]) / H
    shade = soft((xr > k - .1 * yr + .45 * yr ** 2).astype(F32), .14 * H)
    v = .85 - .62 * shade
    # side planes on the lit side turn away too (a softer halftone)
    v = v - .18 * np.clip((-xr - .75) / .3, 0, 1)
    # head / neck cast on the chest
    cast = soft(ndi.shift((vis["neck"] + vis["face"] > .5).astype(F32), (.2 * H, sx * .1 * H), order=0), .06 * H)
    v = v - .35 * cast
    v = v - .15 * np.clip((yy - pit[1]) / (1.3 * H), 0, 1)
    return np.clip(v, 0, 1).astype(F32)


# --------------------------------------------------------------------------------------------- features
def _fill(feat, P_, col, a=1.0, n=6, sharp=()):
    S = feat.shape[0]
    m = K.shape_mask(K.crv(np.asarray(P_, F32), closed=True, n=n, sharp=sharp), S, S) * a
    _paint(feat, m, col)
    return m


def _paint(feat, m, col, a=1.0):
    m = np.clip(m * a, 0, 1)[..., None]
    feat[..., :3] = feat[..., :3] * (1 - m) + np.asarray(col, F32) * m
    feat[..., 3:4] = feat[..., 3:4] * (1 - m) + m


def _stroke(feat, pts, w, col, kind="swell", a=1.0, clip=None):
    S = feat.shape[0]
    m = K.stroke_mask(np.asarray(pts, F32), w, S, S, kind=kind)
    if clip is not None:
        m = m * clip
    _paint(feat, m, col, a)
    return m


def features(D, L, P, feat, lines, sx, S_, O_, rng, xx, yy):
    S, H = D.S, D.H
    pt = L.pt
    base = D.base
    ink = P["ink"]
    # ---- eyes (F1: the eye is the upper lid; P-R3 the lower white dimmed to the skin halftone)
    wmax = max(e["w"] for e in L.eyes.values())
    for s_, e in L.eyes.items():
        U, Dn = np.asarray(e["upper"], F32), np.asarray(e["lower"], F32)
        w, h = float(e["w"]), float(e["h"])
        if w < 2:
            continue
        shadow_eye = s_ == S_
        c = np.asarray(e["c"], F32)
        out = np.vstack([U, Dn[::-1][1:-1]])
        eye_m = K.shape_mask(K.crv(out, n=6, sharp=[0, len(U) - 1]), S, S)
        loc = base[int(np.clip(c[1], 0, S - 1)), int(np.clip(c[0], 0, S - 1))]
        white = mix(loc, np.array([.93, .91, .88], F32), .45 if not shadow_eye else .25)
        _paint(feat, eye_m, white)
        # iris: ~0.42 of the eye width, cut by the upper lid (F1: iris partly under the lid)
        r = .215 * wmax * float(rng.uniform(.95, 1.05))
        rx = r * min(1.0, w / wmax * 1.05)
        ic = c + np.array([0, .12 * h], F32)
        iris = K.shape_mask(K.ellipse(ic, rx, r), S, S) * eye_m
        ecol = P["eye"] if not shadow_eye else tone(P["eye"], dL=-8)
        _paint(feat, iris, tone(ecol, dL=-6))
        inner = K.shape_mask(K.ellipse(ic + np.array([0, .15 * r], F32), rx * .72, r * .7), S, S) * eye_m
        _paint(feat, inner, tone(ecol, dL=4, kC=1.1), .6)
        pup = K.shape_mask(K.ellipse(ic, rx * .42, r * .42), S, S) * eye_m
        _paint(feat, pup, np.array([.05, .04, .04], F32))
        # the upper lid casts a band onto the eyeball (A4 grey lid band; paint: one soft dark mass)
        band = np.clip(K.shape_mask(np.vstack([U, (U + np.array([0, .45 * h], F32))[::-1]]), S, S) * eye_m, 0, 1)
        _paint(feat, soft(band, .15 * h) * eye_m, tone(loc, dL=-28, kC=.6), .55)
        # catchlight: one small dot on the iris toward the light, upper side
        cl = ic + np.array([-sx * .35 * rx, -.4 * r], F32)
        _paint(feat, soft(K.shape_mask(K.ellipse(cl, max(.7, .16 * r), max(.7, .16 * r)), S, S), .5), np.array([.97, .96, .93], F32),
               .9 if not shadow_eye else .55)
        # upper lid line: heavy, arched, thickest at the outer corner, runs into the lashes (F1)
        outer_first = np.linalg.norm(U[0] - np.asarray(e["outer"], F32)) < 1e-3
        lw = max(1.2, .14 * h + .012 * H)
        prof = np.linspace(.45, 1.0, len(U)) if not outer_first else np.linspace(1.0, .45, len(U))
        Uc = K.crv(U, closed=False, n=6)
        _stroke(feat, Uc, lw, mix(ink, P["hair_dark"], .3), kind="swell", a=.95)
        lines.append((Uc, 1.0, "lid"))
        # lid crease: a thin halftone arc above (the lid mass)
        crease = K.crv(U + np.array([0, -.42 * h], F32) + (U - c) * np.array([.12, 0], F32), closed=False, n=6)
        crease = crease[int(len(crease) * .15):int(len(crease) * .92)]
        _stroke(feat, crease, max(.8, .05 * h + .004 * H), tone(loc, dL=-22, kC=.8), kind="swell", a=.55)
        lines.append((crease, .35, "crease"))
        # lower lid: only the outer half, light (O1)
        Dc = K.crv(Dn, closed=False, n=6)
        oi = np.argmin(np.linalg.norm(Dc - np.asarray(e["outer"], F32), axis=1))
        half = Dc[len(Dc) // 2:] if oi > len(Dc) // 2 else Dc[:len(Dc) // 2 + 1]
        _stroke(feat, half, max(.7, .05 * h + .003 * H), tone(loc, dL=-16, kC=.8), kind="swell", a=.5)
        lines.append((half, .3, "lower"))
        # tear duct: a warm dot at the inner corner
        ic_ = np.asarray(e["inner"], F32)
        _paint(feat, soft(K.shape_mask(K.ellipse(ic_ + (c - ic_) * .08, .06 * w, .07 * w), S, S), .5) * (1 - eye_m * 0),
               tone(P["lip_l"], dL=6, kC=.6), .45)
    # ---- brows: tapered masses in hair colour mixed with skin, heavier inner-middle (Loomis brows)
    bc = mix(P["hair_s"] if Lof(P["hair_m"]) < 60 else tone(P["hair_m"], dL=-25), D.P["skin_s"], .3)
    for s_, b in L.brows.items():
        bpts = np.asarray(b, F32)
        bcrv = K.crv(bpts, closed=False, n=8)
        w = (.024 + .012 * float(getattr(L.person, "sex", .5))) * H
        _stroke(feat, bcrv, w, bc, kind="flick" if np.linalg.norm(bpts[0] - pt["nose_root"]) < np.linalg.norm(bpts[-1] - pt["nose_root"]) else "rflick",
                a=.8 if s_ == O_ else .9)
        lines.append((bcrv, .5, "brow"))
    # ---- nose: nostrils (dark, F3), a light stroke on the lit side of the tip, the wing on the lit side as halftone
    base_n = np.asarray(pt["nose_base"], F32)
    for s_ in ("L", "R"):
        wg = np.asarray(pt["nose_wing_" + s_], F32)
        nc = lerp(base_n, wg, .52) + np.array([0, -.008 * H], F32)
        rr = (.016 if s_ == S_ else .013) * H * (.6 if (s_ == L.far and abs(L.yaw) > 12) else 1.0)
        nm = K.shape_mask(K.ellipse(nc, rr, rr * .55, rot=math.atan2(float(wg[1] - base_n[1]), float(wg[0] - base_n[0]))), S, S)
        _paint(feat, soft(nm, .006 * H), tone(D.P["skin_core"], dL=-14, kC=.9), .9)
        lines.append((K.ellipse(nc, rr, rr * .55)[:12], .6, "nostril"))
    tipp = np.asarray(pt["nose_tip"], F32)
    if abs(L.yaw) > 12:                        # 3/4: the nose's far contour against the far cheek (a found edge)
        fs = 1.0 if pt["eye_" + L.far][0] > pt["eye_" + L.near][0] else -1.0
        root = np.asarray(pt["nose_root"], F32)
        wf = np.asarray(pt["nose_wing_" + L.far], F32)
        prof = np.array([lerp(root, tipp, .35) + np.array([fs * .004 * H, 0], F32), lerp(root, tipp, .8),
                         tipp + np.array([fs * .01 * H, .008 * H], F32), lerp(tipp, wf, .5) + np.array([0, .01 * H], F32)])
        pc = K.crv(prof, closed=False, n=6)
        col = D.P["skin_core"] if L.far == S_ else D.P["skin_s"]
        _stroke(feat, pc, max(1.0, .011 * H), col, kind="swell", a=.7)
        lines.append((pc, .55, "nose"))
    _paint(feat, soft(K.shape_mask(K.ellipse(tipp + np.array([-sx * .02 * H, -.012 * H], F32), .014 * H, .01 * H), S, S), .01 * H),
           D.P["skin_hl"], .75)
    lw_ = np.asarray(pt["nose_wing_" + O_], F32)
    wing_arc = np.array([lw_ + np.array([0, -.035 * H], F32), lw_ + np.array([-sx * .012 * H, -.01 * H], F32),
                         lw_ + np.array([-sx * .004 * H, .012 * H], F32), lerp(lw_, base_n, .45) + np.array([0, .016 * H], F32)])
    wa = K.crv(wing_arc, closed=False, n=6)
    _stroke(feat, wa, .012 * H, D.P["skin_ht"], kind="swell", a=.55)
    lines.append((wa, .3, "wing"))
    # ---- mouth: dark upper lip (faces down), slit darkest at the corners, lit lower lip with one light (F2, P-R3)
    mo = L.mouth
    if mo.get("open") is not None:              # faces lane expression hook (optional)
        _fill(feat, mo["open"], np.array([.18, .07, .07], F32))
        if mo.get("teeth") is not None:
            _fill(feat, mo["teeth"], np.array([.92, .9, .85], F32), .95)
    up_ = np.asarray(mo["upper"], F32)
    lo_ = np.asarray(mo["lower"], F32)
    _fill(feat, up_, P["lip_u"], .92, n=5, sharp=[0, 2])
    _fill(feat, lo_, P["lip_l"], .85, n=5, sharp=[0, 2])
    lb = np.asarray(pt["lip_bot"], F32)
    _paint(feat, soft(K.shape_mask(K.ellipse(lb + np.array([-sx * .012 * H, -.018 * H], F32), mo["w"] * .14, .008 * H), S, S), .008 * H),
           tone(P["lip_l"], dL=12, kC=.6), .55)
    ml = K.crv(np.asarray(mo["line"], F32), closed=False, n=8)
    _stroke(feat, ml, max(1.0, .011 * H), tone(P["lip_u"], dL=-26, kC=.8), kind="ends", a=.9)
    lines.append((ml, .8, "mouth"))
    for cpt in (mo["line"][0], mo["line"][-1]):
        _paint(feat, soft(K.shape_mask(K.ellipse(np.asarray(cpt, F32), .012 * H, .009 * H), S, S), .006 * H),
               tone(D.P["skin_core"], dL=-8), .6)
    # ---- ears: the inner C in shadow tone
    for s_, e in L.ears.items():
        if not e["visible"]:
            continue
        ol = np.asarray(e["outline"], F32)
        c = np.asarray(e["c"], F32)
        inner = c + (ol - c) * .55
        inner = inner[: int(len(inner) * .7)]
        ic = K.crv(inner, closed=False, n=6)
        _stroke(feat, ic, .018 * H, D.P["skin_s"] if s_ != S_ else D.P["skin_core"], kind="swell", a=.75)
        lines.append((ic, .5, "ear"))
    # ---- glasses
    gl = getattr(L, "glasses", None)
    if gl:
        fc = np.array([.12, .1, .1], F32)
        for s_, ln in gl["lens"].items():
            lc = K.crv(np.asarray(ln, F32), closed=True, n=4)
            lens_m = K.shape_mask(lc, S, S)
            _paint(feat, lens_m, np.array([.85, .9, .95], F32), .1)
            _stroke(feat, np.vstack([lc, lc[:1]]), max(1.2, .012 * H), fc, kind=None, a=.95)
            lines.append((np.vstack([lc, lc[:1]]), .9, "glasses"))
        _stroke(feat, np.asarray(gl["bridge"], F32), max(1.2, .011 * H), fc, kind=None, a=.95)
        for s_, a in gl["arms"].items():
            _stroke(feat, np.asarray(a, F32), max(1.2, .011 * H), fc, kind=None, a=.9)


# --------------------------------------------------------------------------------------------- flow + edges
def flow_map(D, L, HL, M, xx, yy):
    """stroke direction per pixel: hair from the hair layout's guides (R1), skin cross-contour (perpendicular to the
    direction to the face centre: cheek lines parallel to the jaw, H1), neck rings, cloth along the body diagonally"""
    S, H = D.S, D.H
    c = np.asarray(L.pt["head_c"], F32)
    ang_skin = np.arctan2(yy - c[1], xx - c[0]) + np.pi / 2
    pit = np.asarray(L.pt["pit"], F32)
    # cloth: cross-contour arcs round the chest cylinder (centre above the pit), a little wobble
    ang_cloth = np.arctan2(yy - (pit[1] - 1.4 * H), xx - pit[0]) + np.pi / 2 + .15 * np.sin(xx / (.3 * H) + yy / (.5 * H))
    ang = np.where(D.reg >= REG["neck"], ang_skin, ang_cloth)
    ang = np.where(D.reg == REG["neck"], np.arctan2(yy - (pit[1] + .5 * H), xx - pit[0]) + np.pi / 2, ang)
    hair = np.maximum(M["hair_back"], M["hair_front"])
    if HL.guides:
        step = 4
        th = K.flow_field(HL.guides, S, S, step)
        th = ndi.zoom(np.cos(2 * th), (S / th.shape[0], S / th.shape[1]), order=1)[:S, :S], \
            ndi.zoom(np.sin(2 * th), (S / th.shape[0], S / th.shape[1]), order=1)[:S, :S]
        th = .5 * np.arctan2(th[1], th[0])
        ang = np.where(hair > .5, th, ang)
    if L.beard is not None:
        ang = np.where(M["beard"] > .5, np.pi / 2 + .3 * np.sign(xx - c[0]), ang)
    bgang = np.radians(60) + .4 * np.sin(yy / (.4 * H)) + .3 * np.cos(xx / (.5 * H))
    ang = np.where(D.m["figure"] > .5, ang, bgang)
    return ang.astype(F32)


def soft_map(D, sx, xx, yy):
    """how lost each region boundary should be (P-R5: 3-4 hard edges; shadow-side and hair-to-ground edges soft;
    a light garment may lose its edge into a light ground; form-040 lost where values match)"""
    S, H = D.S, D.H
    reg = D.reg.astype(F32)
    gx = np.abs(np.diff(reg, axis=1, append=reg[:, -1:])) + np.abs(np.diff(reg, axis=0, append=reg[-1:, :]))
    edge = soft((gx > 0).astype(F32), 2.0)
    shadow_side = np.clip(.5 + (xx - float(D.L.pt["nose_tip"][0])) * sx / (.5 * H), 0, 1)
    low = np.clip((yy - float(D.L.pt["pit"][1])) / (.8 * H), 0, 1)
    hairedge = soft(np.clip(D.m["hair"], 0, 1), 3.0)
    hairedge = np.clip(hairedge * (1 - hairedge) * 4, 0, 1)
    s = np.clip(edge * (.25 + .6 * shadow_side) + .5 * low * edge + .6 * hairedge * (.4 + .6 * shadow_side), 0, 1)
    # the feature zone stays found
    s = s * (1 - D.feat[..., 3] * .8)
    return s.astype(F32)


def flat(fig, seed=0):
    """the design itself as the picture (a clean poster: masses, designed shadows, features)"""
    D = design(fig, seed)
    return (np.clip(D.rgb, 0, 1) * 255 + .5).astype(np.uint8), D
