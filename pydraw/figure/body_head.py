"""Big full figures borrow the portrait path's head (wave 20 body lane, knob body2d_head, default on under body2d).

At a head of >= 56 px (figures >= ~400 px tall) a symbol face is too thin: the figure takes the FACES lane's
2D-first head (figure.build_figure closeup + the style module) for the same person, cut out by its own masks
(face, ears, hair, beard; never the portrait's neck or torso) and laid on the body's crown -> chin axis. The body's
skin then takes the portrait's skin colour so neck and hands match. Returns None for anything it cannot do (pixel,
profile turns beyond the portrait path's range, no style module)."""
import math
import numpy as np
from PIL import Image


def _head_text(look, age, sex, text):
    hs = {"short": "short", "long": "long", "pony": "ponytail", "bun": "bun", "bald": "bald"}.get(look.get("style"), "short")
    who = ("old " if age >= 60 else "") + ({True: "girl" if age < 13 else "woman", False: "boy" if age < 13 else "man"}[sex == "f"])
    return "portrait of a %s with %s hair%s" % (who, hs, " and a beard" if look.get("beard") else "")


def portrait_head(B, look, style, text="", seed=0, hl_px=60):
    """(rgb HxWx3 float 0..255, alpha HxW, crown xy, chin xy) of the portrait path's head drawn so crown->chin is
    about hl_px, or None"""
    if style not in ("anime",):
        return None              # paint / ink portraits do not cut out cleanly yet (looked: hard block, paper halo)
    yaw_b = B.yaw
    if yaw_b > 66 and style not in ("pixel", "anime"):
        return None              # pixel / anime heads may turn toward the viewer on a walking body (look-at)
    try:
        from . import build_figure, style_module, fig_masks
        from .layout import Pose
    except Exception:
        return None
    mod = style_module(style)
    if mod is None:
        return None
    age, sex = B.C["age"], B.C["sex"]
    t = _head_text(look, age, sex, text)
    hyaw = B.facing * min(34.0, yaw_b * .75)
    pose = Pose(yaw=hyaw, pitch=-B.pose.P.get("hp", 0) * .4, roll=0.0)
    try:
        size = 384
        fig = build_figure(t, style, size, seed, framing="closeup", pose=pose)
        L = fig.layout
        cr, ch = L.proj(np.array([(0, .5, 0), (0, -.5, 0)], np.float32))
        hl0 = float(np.hypot(*(np.asarray(cr) - np.asarray(ch))))
        if hl0 < 8:
            return None
        size2 = int(max(160, min(1024, size * hl_px * 1.0 / hl0)))
        if hasattr(mod, "work_size"):
            pass
        fig = build_figure(t, style, size2, seed, framing="closeup", pose=pose)
        img = np.asarray(mod.render(fig, size2, seed, []))
        if img.dtype != np.uint8:
            img = (np.clip(img, 0, 1) * 255) if img.max() <= 1.0 else np.clip(img, 0, 255)
        img = np.asarray(img, np.float32)[..., :3]
        if img.shape[0] != size2:
            img = np.asarray(Image.fromarray(img.astype(np.uint8)).resize((size2, size2), Image.LANCZOS), np.float32)
        M = fig_masks(fig)
        L = fig.layout
        cr, ch = L.proj(np.array([(0, .5, 0), (0, -.5, 0)], np.float32))
        hh = float(ch[1] - cr[1])
        ys = np.arange(M["face"].shape[0])[:, None]
        z = 0 * M["face"]
        facey = np.maximum.reduce([M["face"], M.get("ear_L", z), M.get("ear_R", z), M.get("beard", z)]) * (ys < ch[1] + hh * .04)
        # the hair falls to the shoulders at most; the portrait's neck and collar never come along
        a = np.maximum(facey, M["hair"] * (ys < ch[1] + hh * .35))
        # the portrait's own background never comes along: alpha falls off where the pixel is close to the colour of
        # the frame's border (hair gaps in paint, paper between ink strokes)
        border = np.concatenate([img[:4].reshape(-1, 3), img[:, :4].reshape(-1, 3), img[:, -4:].reshape(-1, 3)])
        bgc = np.median(border, 0)
        d = np.abs(img - bgc).sum(-1)
        keep = np.clip((d - 18.0) / 40.0, 0, 1)
        if style == "ink":
            a = a * keep            # ink: the strokes only, laid over the body's own head mass
        else:
            a = a * np.maximum(keep, facey)
        # skin from the cheek (a small disc below the face centre), so the body's neck and hands match the face
        c = (np.asarray(cr) + np.asarray(ch)) / 2 + np.array([0, hh * .16])
        yy, xx = np.mgrid[0:img.shape[0], 0:img.shape[1]]
        disc = ((xx - c[0]) ** 2 + (yy - c[1]) ** 2 < (hh * .07) ** 2) & (M["face"] > .9)
        skin = img[disc]
        sk = tuple(np.median(skin, 0)) if len(skin) > 8 else None
        return img, a.astype(np.float32), np.asarray(cr, float), np.asarray(ch, float), sk
    except Exception:
        return None


def paste(Ly, head, crown, chin):
    """lay the portrait head on the layer: similarity transform crown/chin (portrait) -> crown/chin (body)"""
    img, a, pcr, pch = head[:4]
    v_src = pch - pcr
    v_dst = np.asarray(chin, float) - np.asarray(crown, float)
    ls, ld = np.hypot(*v_src), np.hypot(*v_dst)
    if ls < 1e-3 or ld < 1e-3:
        return
    k = ld / ls
    ang = math.atan2(v_dst[1], v_dst[0]) - math.atan2(v_src[1], v_src[0])
    ca, sa = math.cos(ang), math.sin(ang)
    # inverse map: dst (layer px) -> src
    ox, oy = Ly.x0, Ly.y0
    H, W = Ly.h, Ly.w
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    dx = xx + ox - crown[0]
    dy = yy + oy - crown[1]
    sx = (ca * dx + sa * dy) / k + pcr[0]
    sy = (-sa * dx + ca * dy) / k + pcr[1]
    hs, ws = a.shape
    ok = (sx >= 0) & (sy >= 0) & (sx < ws - 1) & (sy < hs - 1)
    if not ok.any():
        return
    ys_, xs_ = np.nonzero(ok)
    x0 = sx[ok]; y0 = sy[ok]
    xi, yi = x0.astype(int), y0.astype(int)
    fx, fy = x0 - xi, y0 - yi

    def samp(arr):
        return (arr[yi, xi] * ((1 - fx) * (1 - fy))[..., None] if arr.ndim == 3 else arr[yi, xi] * (1 - fx) * (1 - fy)) + \
               (arr[yi, xi + 1] * (fx * (1 - fy))[..., None] if arr.ndim == 3 else arr[yi, xi + 1] * fx * (1 - fy)) + \
               (arr[yi + 1, xi] * ((1 - fx) * fy)[..., None] if arr.ndim == 3 else arr[yi + 1, xi] * (1 - fx) * fy) + \
               (arr[yi + 1, xi + 1] * (fx * fy)[..., None] if arr.ndim == 3 else arr[yi + 1, xi + 1] * fx * fy)
    al = samp(a)
    col = samp(img)
    cur = Ly.C[ys_, xs_]
    Ly.C[ys_, xs_] = cur * (1 - al[:, None]) + col * al[:, None]
    Ly.A[ys_, xs_] = np.maximum(Ly.A[ys_, xs_], al)
    Ly.P[ys_[al > .5], xs_[al > .5]] = 100
