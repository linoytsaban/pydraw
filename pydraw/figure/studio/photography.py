"""Portrait lights, paper sweeps and an out-of-focus studio window."""

import re

import numpy as np

from ...language import COLOR_PLAIN, COLOR_NOUNY, COLOR_PAIRS
from ...understanding import COLORS
from .field import F, sstep, vnoise
from .optics import blur
from .cinema import screen, bokeh, visibility

# Use PyDraw's ordinary colour words. Resolve compounds before the last
# word of each pair, so "forest green" doesn't become simply "green".
PAPER = {
    **COLORS,
    **COLOR_PLAIN,
    **COLOR_NOUNY,
    "cream": (252, 239, 208),
    "burgundy": (109, 29, 48),
    "dark": (30, 31, 40),
    "light": (231, 225, 217),
    "terracotta": (182, 86, 62),
    "charcoal": (49, 51, 57),
    "midnight blue": (26, 39, 59),
    "mustard": (208, 148, 50),
    "sage": (143, 157, 135),
    "slate": (80, 99, 113),
}
for pair, name in COLOR_PAIRS.items():
    if name in PAPER:
        PAPER[" ".join(pair)] = PAPER[name]
SWATCH = "|".join(sorted(map(re.escape, PAPER), key=len, reverse=True))
BACKDROP = re.compile(
    rf"\b(?:(dark|deep|light|pale|muted) )?({SWATCH}) (?:background|backdrop|paper sweep|wall)\b", re.I
)
GARMENT = re.compile(
    rf"\b(?:(dark|deep|light|pale|muted) )?({SWATCH}) (?:knit(?:ted)? |wool(?:len)? |cotton |silk |linen )?"
    r"(?:blazer|jacket|coat|suit|sweater|cardigan|jumper|turtle[ -]?neck|roll[ -]?neck|shirt|t-shirt|top|hoodie|dress|blouse)\b",
    re.I,
)
NOIR = re.compile(r"\b(?:noir|black[ -]and[ -]white|black & white|monochrome|silver gelatin)\b", re.I)
DAY = re.compile(
    r"\b(?:window (?:light|lighting)|daylight|overcast|natural light|(?:by|beside|near) (?:a |the )?window)\b",
    re.I,
)
TIGHT = re.compile(
    r"\b(?:(?:tight|extreme) (?:crop|portrait|headshot|close[ -]?up)|face filling the frame)\b", re.I
)


# These describe the light on the subject. Only the whole phrase is
# special, so words like "Rembrandt painting" keep their usual medium.
PATTERN = re.compile(
    r"\b(rembrandt|split|butterfly|clamshell)(?:[ -]style)?(?: portrait)?[ -]light(?:ing)?\b", re.I
)

# Bearing from the bridge of the nose, elevation, relative key and
# fill intensities, room bounce and shadow hardness.
PORTRAIT_LIGHTS = {
    "rembrandt": (55, 32, 1.39, 0.39, 0.55, 7.6),
    "split": (85, 16, 1.73, 0.29, 0.41, 8.3),
    "butterfly": (0, 43, 1.16, 0.52, 0.693, 5.5),
    "clamshell": (0, 29, 1.02, 1.63, 1.11, 3.21),
}


def portrait_key(head):
    """Turn the key around the face. The cheek and nose cast real shadows."""
    bearing, elevation = PORTRAIT_LIGHTS[head.pattern][:2]
    pan = np.clip(head.yaw + head.light_side * np.radians(bearing), -2.08, 2.08)
    tilt = np.radians(elevation)
    return np.array([np.sin(pan) * np.cos(tilt), np.sin(tilt), np.cos(pan) * np.cos(tilt)], F)


def swatch(match):
    modifier, name = match.groups()
    swatch = np.array(PAPER[name.lower()], F) / 255
    if modifier:
        if modifier.lower() in ("dark", "deep"):
            swatch *= 0.58
        elif modifier.lower() == "muted":
            swatch = 0.48 * swatch + 0.52 * swatch.mean()
        else:
            swatch += (1 - swatch) * 0.45
    return swatch


def paper(text):
    match = BACKDROP.search(text)
    if match:
        return match[0].lower(), swatch(match) ** 2.2
    return None


def sweep(shape, side, seed, color=None):
    """A softly lit paper roll with fine pulp and a broad reflected patch."""
    x, y = screen(shape)
    x *= side
    broad = np.exp(-(((x + 0.195) / 0.412) ** 2 + ((y - 0.157) / 0.44) ** 2))
    soft = np.exp(-(((x - 0.317) / 0.26) ** 2 + ((y + 0.18) / 0.33) ** 2))
    uneven = vnoise(10 * x, 10 * y, seed % 137) - 0.5
    uneven += 0.62 * (vnoise(34 * x, 34 * y, seed % 91) - 0.5)
    uneven += 0.34 * (vnoise(137 * x, 137 * y, seed % 137) - 0.5)
    if color is not None:
        intensity = 0.34 + 0.71 * broad + 0.22 * soft + 0.056 * uneven
        return color * intensity[..., None]
    cool = np.array([0.017, 0.026, 0.042], F)
    return (cool + broad[..., None] * [0.107, 0.103, 0.091] + soft[..., None] * [0.061, 0.046, 0.039]) * (
        0.89 + 0.082 * uneven[..., None]
    )


def room(shape, side, seed):
    """Daylight beyond a tall window, seen through a wide aperture."""
    rng = np.random.default_rng(seed + 1739)
    x, y = screen(shape)
    u = x * side + 0.043 * y
    # The rear wall receives a narrow reflection of the bright pane.
    wall = np.array([0.012, 0.018, 0.019], F) + np.exp(
        -(((u + 0.276) / 0.342) ** 2 + ((y - 0.16) / 0.386) ** 2)
    )[..., None] * [0.044, 0.079, 0.092]
    wood = np.exp(-(((u + 0.366) / 0.084) ** 2 + ((y + 0.156) / 0.321) ** 2))
    wall += wood[..., None] * [0.138, 0.061, 0.025]
    sky = np.clip(0.54 + y, 0, 1)
    pane = np.array([0.056, 0.106, 0.120], F) + sky[..., None] ** 2 * [0.34, 0.48, 0.52]
    pane *= (0.58 + 0.76 * vnoise(6 * u, 6 * y, seed % 61))[..., None]
    for _ in range(58):
        power = rng.exponential(0.091)
        bokeh(
            pane,
            rng,
            side * rng.uniform(0.13, 0.60),
            rng.uniform(-0.54, 0.54),
            rng.uniform(0.014, 0.052),
            power * np.array([0.96, 1.06, 0.95], F),
        )
    rail = sstep(0.022, 0.003, np.abs(u - 0.38))
    rail = np.maximum(rail, sstep(0.026, 0.008, np.abs(y - 0.21 + u * 0.071)))
    window = sstep(0.225, 0.249, u) * (1 - 0.87 * rail)
    room = wall + window[..., None] * (pane - wall)
    for _ in range(9):
        bokeh(
            room,
            rng,
            -side * rng.uniform(0.26, 0.52),
            rng.uniform(-0.23, 0.31),
            rng.uniform(0.008, 0.033),
            rng.exponential(0.14) * np.array([1.0, 0.52, 0.19], F),
        )
    return blur(room, 0.010 * shape[1])


def negative(g, mode):
    """The key, fill and shadow rays have already been traced in the scene."""
    from .model import grade

    side, seed, color = g["light_side"], g["seed"], g.get("paper")
    exposure = g["color"].copy()
    shape = g["mat"].shape
    if mode == "daylight" and color is None:
        back = room(shape, side, seed)
    else:
        back = sweep(shape, side, seed, color)
    pattern = g.get("pattern")
    if pattern and color is None:
        # The key lights only a small portion of the sweep. Two large
        # reflectors in a clamshell setup send more light into the room.
        if pattern == "clamshell":
            back = 1.85 * back + np.array([0.286, 0.249, 0.235], F)
        elif pattern in ("rembrandt", "split"):
            back *= 0.266 if pattern == "rembrandt" else 0.157
        else:
            back *= 0.603
    if mode == "noir":
        back *= 0.49
    exposure[~g["hit"]] = back[~g["hit"]]
    # Light from the background scatters at the edge of hair, but it
    # cannot reach the far side of a nose through the sign of a normal.
    nx, ny, nz = g["normal"].transpose(2, 0, 1)
    hair = (g["mat"] == 2) & ~g["beard"]
    across = 0.853 * nx * side + 0.295 * ny - 0.53 * nz
    visible = visibility(g["depth"], side, 0.35, 0.25)
    edge = np.maximum(across, 0) ** 2 * visible
    glint = blur(edge * hair, 0.008 * shape[1])
    fibres = g.get("fibres", 0.0)
    intensity = {"noir": 0.52, "daylight": 0.36, "photo": 0.16}[mode]
    sheen = glint * hair * (0.8 + 0.36 * fibres) + 0.29 * edge * (g["mat"] == 0)
    exposure += (intensity * sheen)[..., None] * [0.88, 0.942, 1.0]
    if color is not None:
        bounce = np.maximum(0.0, 0.82 - nz) ** 2 * g["hit"]
        exposure += (0.087 * bounce)[..., None] * color
    if mode == "noir":
        # Panchromatic stock. The high red sensitivity smooths the skin
        # without erasing the pores in its geometric normal.
        value = exposure @ np.array([0.36, 0.49, 0.15], F)
        exposure = np.repeat(value[..., None], 3, axis=2)
    aperture = {"daylight": 0.047, "photo": 0.073, "noir": 0.061}[mode]
    gain = {"daylight": 0.929, "photo": 0.883, "noir": 0.977}[mode]
    pixels = grade(exposure, g["depth"], focus=4.25, expo=gain, aperture=aperture, seed=seed)
    if mode == "noir":
        grey = np.asarray(pixels, dtype=F).mean(axis=2)
        grain = np.random.default_rng(seed + 1017).standard_normal(shape)
        grey = grey + grain * (1.7 + 2.4 * np.sin(np.pi * grey / 255))
        return np.repeat(np.clip(grey + 0.5, 0, 255).astype(np.uint8)[..., None], 3, axis=2)
    return pixels
