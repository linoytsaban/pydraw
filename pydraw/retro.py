"""Retro console palettes for the pixel renderer (night pixel round 3, knob retro=0 off; atmos=0 / craft=0 too).

"game boy", "pico-8", "nes / 8-bit / nintendo", "c64 / commodore", "cga" in the prompt: the finished picture is
re-snapped into that machine's fixed, published colour list (no model). Game Boy maps by brightness onto its 4
greens; the others by nearest colour (red-mean weighted); CGA gets a 2x2 ordered dither so 4 colours still show a
gradient.
"""
import re
import numpy as np

RETRO = {
    "gameboy": [(15, 56, 15), (48, 98, 48), (139, 172, 15), (155, 188, 15)],
    "pico8": [(0, 0, 0), (29, 43, 83), (126, 37, 83), (0, 135, 81), (171, 82, 54), (95, 87, 79), (194, 195, 199),
              (255, 241, 232), (255, 0, 77), (255, 163, 0), (255, 236, 39), (0, 228, 54), (41, 173, 255),
              (131, 118, 156), (255, 119, 168), (255, 204, 170)],
    "c64": [(0, 0, 0), (255, 255, 255), (136, 57, 50), (103, 182, 189), (139, 63, 150), (85, 160, 73), (64, 49, 141),
            (191, 206, 114), (139, 84, 41), (87, 66, 0), (184, 105, 98), (80, 80, 80), (120, 120, 120),
            (148, 224, 137), (120, 105, 196), (159, 159, 159)],
    "nes": [(0, 0, 0), (124, 124, 124), (188, 188, 188), (252, 252, 252), (0, 0, 252), (0, 88, 248), (60, 188, 252),
            (164, 228, 252), (104, 68, 252), (152, 120, 248), (216, 0, 204), (248, 120, 248), (168, 0, 32),
            (248, 56, 0), (248, 120, 88), (228, 92, 16), (252, 160, 68), (172, 124, 0), (248, 184, 0),
            (252, 224, 168), (0, 120, 0), (0, 184, 0), (88, 216, 84), (184, 248, 24), (0, 88, 0), (0, 168, 68),
            (0, 136, 136), (0, 232, 216), (80, 48, 0), (136, 20, 0)],
    "cga": [(0, 0, 0), (85, 255, 255), (255, 85, 255), (255, 255, 255)],
}


def key(scene):
    from .atmos import on
    if not on("retro"):
        return None
    t = (scene.get("text") or "").lower()
    if re.search(r"game ?boy", t):
        return "gameboy"
    if re.search(r"pico[- ]?8", t):
        return "pico8"
    if re.search(r"\bc64\b|commodore", t):
        return "c64"
    if re.search(r"\bcga\b", t):
        return "cga"
    if re.search(r"\bnes\b|\b8[- ]?bit\b|nintendo", t):
        return "nes"
    return None


def snap(A, k, trace):
    pal = np.array(RETRO[k], float)
    H, W, _ = A.shape
    if k == "gameboy":
        l = A @ np.array([.3, .59, .11])
        lo, hi = np.percentile(l, 3), np.percentile(l, 97)
        q = np.clip((l - lo) / max(1.0, hi - lo) * 4, 0, 3.999).astype(int)
        out = pal[q]
    else:
        X = A.reshape(-1, 3)
        # console palettes are saturated: boost saturation first, or every muted green / brown snaps to grey
        l = (X @ np.array([.3, .59, .11]))[:, None]
        X = np.clip(l + (X - l) * 1.7, 0, 255)
        if k == "cga":
            B = np.array([[0, 2], [3, 1]], float) / 4 - .375
            X = X + np.tile(B, (H // 2 + 1, W // 2 + 1))[:H, :W].reshape(-1, 1) * 70
        else:
            # a light 4x4 ordered dither: a gradient between two palette colours becomes a pattern instead of one
            # hard diagonal edge (critic: pico-8 forests turned into big green slashes)
            B4 = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], float) / 16 - .47
            X = X + np.tile(B4, (H // 4 + 1, W // 4 + 1))[:H, :W].reshape(-1, 1) * 26
        rm = (X[:, None, 0] + pal[None, :, 0]) / 2
        d = pal[None] - X[:, None]
        dist = (2 + rm / 256) * d[..., 0] ** 2 + 4 * d[..., 1] ** 2 + (2 + (255 - rm) / 256) * d[..., 2] ** 2
        out = pal[dist.argmin(1)].reshape(H, W, 3)
    trace.append("retro: %s palette (%d colours)" % (k, len(pal)))
    return out
