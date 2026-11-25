"""Materials of writing: how ink, paint, grooves, tubes, chalk, icing and thread look.

composite(material, f, base, ink, crisp) -> rgb
  f: dict of arrays per sample (pixel / texel), all distances in output pixels:
     sd   signed distance to the letter outline (negative inside)
     cd   distance to the stroke centre line
     ang  stroke direction (radians), rad = stroke half-width
     sdl  sd sampled one step TOWARD the light, sdd one step AWAY from it (for grooves and raised letters)
     x, y sample positions (for grain / stitches)
  base: (N,3) the surface colour underneath; ink: (r,g,b) the writing colour; crisp: hard pixel edges (pixel art)
"""
import numpy as np

MATERIALS = ("printed", "painted", "ink", "marker", "reflective", "gold", "carved", "engraved", "embossed", "neon",
             "chalk", "icing", "embroidered")


def _hash2(x, y, seed=0):
    h = np.sin(x * 127.1 + y * 311.7 + seed * 74.7) * 43758.5453
    return h - np.floor(h)


def _vnoise(x, y, seed=0):
    xi, yi = np.floor(x), np.floor(y)
    xf, yf = x - xi, y - yi
    u, v = xf * xf * (3 - 2 * xf), yf * yf * (3 - 2 * yf)
    a, b = _hash2(xi, yi, seed), _hash2(xi + 1, yi, seed)
    c, d = _hash2(xi, yi + 1, seed), _hash2(xi + 1, yi + 1, seed)
    return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v


def cover(sd, crisp):
    """ink coverage: hard threshold for pixel art, 1-px anti-aliasing otherwise"""
    if crisp:
        return (sd < 0).astype(float)
    return np.clip(.5 - sd, 0, 1)


def lum(c):
    c = np.asarray(c, float)
    return .3 * c[..., 0] + .59 * c[..., 1] + .11 * c[..., 2]


def composite(material, f, base, ink, crisp=False, seed=0):
    sd, cd = f["sd"], f["cd"]
    base = np.asarray(base, float)
    ink = np.asarray(ink, float)
    a = cover(sd, crisp)
    out = base.copy()
    if material in ("printed", "ink", "reflective"):
        out = base * (1 - a[:, None]) + ink * a[:, None]
    elif material == "painted":
        # rule: brush paint - edges a little ragged, the coat slightly uneven
        rag = (_vnoise(f["x"] * .9, f["y"] * .9, seed) - .5) * .7
        a = cover(sd + rag, crisp)
        k = .92 + .12 * _vnoise(f["x"] * .35, f["y"] * .35, seed + 1)
        out = base * (1 - a[:, None]) + (ink * k[:, None]) * a[:, None]
    elif material == "marker":
        # rule: marker - flat but with faint streaks along the stroke, slightly transparent
        st = .85 + .15 * np.sin((f["x"] * np.sin(f["ang"]) - f["y"] * np.cos(f["ang"])) * 2.2)
        out = base * (1 - .92 * a[:, None]) + (ink * st[:, None]) * (.92 * a[:, None])
    elif material == "gold":
        # rule: gold leaf - a vertical metallic ramp (dark ochre to pale highlight) with a bright band and a dark rim
        t = np.clip(.5 + .5 * np.sin(f["y"] * .35 + f["x"] * .05), 0, 1)
        g = np.array([150, 105, 30]) * (1 - t[:, None]) + np.array([255, 228, 140]) * t[:, None]
        rim = (sd > -1.0) & (sd < 0)
        g[rim] *= .7
        out = base * (1 - a[:, None]) + g * a[:, None]
    elif material in ("carved", "engraved"):
        # rule: a V-groove cut into the surface: the wall nearest the light is in shadow, the far wall catches light,
        # the bottom is dark (carved wood is often filled darker still)
        deep = .38 if material == "carved" else .55
        groove = base * deep
        if material == "carved":
            groove = groove * .55 + ink * .45 * deep * 1.6
        lit = (f["sdd"] >= 0) & (sd < 0)       # near the edge away from the light -> wall facing the light
        shad = (f["sdl"] >= 0) & (sd < 0)      # near the edge toward the light -> wall in shadow
        col = groove.copy()
        col[lit] = np.minimum(255, base[lit] * 1.12 + 18)
        col[shad] = base[shad] * deep * .6
        out = base * (1 - a[:, None]) + col * a[:, None]
    elif material in ("embossed", "icing"):
        # rule: raised letters - a tube / ridge lit from the light side, shading on the far side, a soft drop shadow
        # on the surface, and (icing) a glossy highlight along the centre of the piping
        sh = (f["sdd"] < 0) & (sd >= 0)
        out[sh] = base[sh] * .72
        r = np.maximum(f["rad"], .6)
        h = np.sqrt(np.clip(1 - (cd / r) ** 2, 0, 1))
        col = ink * (.78 + .22 * h)[:, None]
        hl = (f["sdl"] >= 0) & (sd < 0)
        col[hl] = np.minimum(255, ink * 1.15 + 30)[None, :] if crisp else np.minimum(255, col[hl] * 1.12 + 24)
        dk = (f["sdd"] >= 0) & (sd < 0)
        col[dk] = ink * .7
        if material == "icing" and not crisp:
            spec = np.exp(-((cd - .25 * r) / (.25 * r)) ** 2) * (h > .3)
            col = np.minimum(255, col + 70 * spec[:, None])
        out = out * (1 - a[:, None]) + col * a[:, None]
    elif material == "neon":
        # rule: neon = a glass tube: a near-white hot core, saturated colour at the tube edge, and a wide soft glow
        # of the same colour added onto everything around it (the wall behind is lit by the tubes)
        r = np.maximum(f["rad"], .7)
        glow = np.exp(-np.maximum(cd - r, 0) / (2.2 + 1.2 * r)) * .55 + np.exp(-np.maximum(cd - r, 0) / (8 + 3 * r)) * .25
        out = np.minimum(255, base + ink[None, :] * glow[:, None] * (1 - a[:, None]))
        core = np.clip(1 - cd / r, 0, 1)
        tube = ink * (1 - core[:, None] * .75) + np.array([255, 250, 245]) * (core[:, None] * .75)
        tube = np.minimum(255, tube * 1.05 + 20)
        out = out * (1 - a[:, None]) + tube * a[:, None]
    elif material == "chalk":
        # rule: chalk - powder catches only the high points of the board: grainy coverage streaked along the stroke,
        # a faint dust haze around the letters
        gx = f["x"] * np.cos(f["ang"]) + f["y"] * np.sin(f["ang"])
        gy = -f["x"] * np.sin(f["ang"]) + f["y"] * np.cos(f["ang"])
        grain = _vnoise(gx * .45, gy * 2.2, seed) * .6 + _hash2(np.floor(f["x"]), np.floor(f["y"]), seed) * .4
        keep = grain > (.33 if crisp else .3)
        aa = a * np.where(keep, 1.0, .25)
        dust = np.exp(-np.maximum(sd, 0) / 1.5) * .12 * (sd > 0)
        out = base * (1 - aa[:, None]) + ink * aa[:, None]
        out = out * (1 - dust[:, None]) + ink * dust[:, None]
    elif material == "embroidered":
        # rule: satin stitch - parallel threads crossing the stroke at a slant; each thread is lit across its
        # round section; a dark gap at the outline; the fabric dimples around the stitching
        th = f["ang"] + 1.2
        ph = f["x"] * np.cos(th) + f["y"] * np.sin(th)
        s = .5 + .5 * np.sin(ph * (1.9 if not crisp else 1.6))
        col = ink * (.68 + .42 * s)[:, None]
        edge = (sd > -.8) & (sd < 0)
        col[edge] *= .72
        dim = (sd >= 0) & (sd < 1.2)
        out[dim] = base[dim] * .86
        out = out * (1 - a[:, None]) + np.minimum(255, col) * a[:, None]
    else:
        out = base * (1 - a[:, None]) + ink * a[:, None]
    return np.clip(out, 0, 255), a


def default_ink(material, surface, spec_color=None):
    """ink colour: the prompt's colour, else the material's own, else whichever of dark / light contrasts"""
    from ..understanding import COLORS
    if spec_color and spec_color in COLORS and material not in ("gold",):
        c = COLORS[spec_color]
        if material == "neon":
            c = tuple(min(255, v * 1.1 + 30) for v in c)
        return c
    if material == "chalk":
        return (238, 238, 226)
    if material == "neon":
        return (255, 70, 150)
    if material == "gold":
        return (235, 190, 80)
    if material == "reflective":
        return (250, 250, 245)
    if material in ("carved", "engraved"):
        return (60, 40, 28) if material == "carved" else (70, 70, 72)
    L = lum(np.asarray(surface, float))
    if material == "icing":
        return (255, 250, 250) if L < 170 else (225, 80, 140)
    if material == "embroidered":
        return (250, 245, 235) if L < 140 else (40, 60, 140)
    return (25, 22, 30) if L > 140 else (250, 248, 240)
