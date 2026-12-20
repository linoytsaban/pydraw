"""Shared paper, lens, coordinates and independent seeded streams for scene studies."""

import re
import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates

from ..figure.studio.field import F, sstep
from ..figure.studio.optics import blur
from ..figure.studio.photography import PAPER

MEDIA = [
    ("watercolor", r"watercolou?r|aquarelle"),
    ("oil", r"oils?|oil painting|impasto"),
    ("engraving", r"engraving|woodcut|etching|linocut|ink"),
    ("monochrome", r"noir|black and white|black & white|monochrome"),
    ("pixel", r"pixel art|pixel|8-bit"),
]


def rgb(hex_code):
    return np.frombuffer(bytes.fromhex(hex_code), np.uint8).astype(F) / 255


def tint(name, fallback):
    return np.asarray(PAPER[name], F) / 255 if name in PAPER else rgb(fallback)


def mix(a, b, amount):
    return a + (b - a) * np.asarray(amount, F)[..., None]


def ramp(t, stops):
    positions, colors = zip(*stops)
    values = np.array([rgb(c) if isinstance(c, str) else c for c in colors], F)
    return np.stack([np.interp(t, positions, v) for v in values.T], -1).astype(F)


def pixels(a):
    return (np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)


def field(shape, rng, nx, ny=None, levels=1, gain=0.5):
    """Band-limited value noise. Independent of the output grid."""
    h, w = shape
    value = np.zeros((h, w), F)
    ny = ny if ny is not None else nx
    for k in range(levels):
        grid = rng.standard_normal((max(1, round(ny * 2**k)), max(1, round(nx * 2**k))), dtype=F)
        layer = Image.fromarray(grid).resize((w, h), Image.Resampling.BICUBIC)
        value += np.asarray(layer) * gain**k
    return value


def map_image(image, y, x):
    return np.stack(
        [map_coordinates(c, (y, x), order=1, mode="reflect") for c in image.transpose(2, 0, 1)], axis=2
    )


class Study:
    def __init__(self, words, seed, size, samples, scene):
        self.astra = False
        self.words, self.seed, self.size = words, seed, size
        self.entities = scene["entities"]
        self.relations = scene.get("relations", [])
        self.n = max(96, int(size) * (2 if samples == 4 else 1))
        self.shape = (self.n, self.n)
        self.y, self.x = (np.indices(self.shape, dtype=F) + 0.5) / self.n
        self.side = (
            1 if self.has(r"(?:lit|light(?:ing)?|sun|glow) (?:from |on )?(?:the )?right|right[- ]lit") else -1
        )
        self.medium = next((medium for medium, words in MEDIA if self.has(words)), "color")
        self.notes = {}

    def has(self, pattern):
        return bool(re.search(r"\b(?:" + pattern + r")\b", self.words))

    def rng(self, stream):
        # Editing the weather should leave the shape of a mountain alone.
        return np.random.default_rng([int(self.seed) % 2**64, stream])

    def items(self, *kinds):
        return [o for o in self.entities if o["concept"] in kinds]

    def noise(self, stream, *args, **kwargs):
        return field(self.shape, self.rng(stream), *args, **kwargs)


def watercolor(st, base):
    """Pigment gathers at drying edges and breaks up over the tooth of the paper."""
    n = st.n
    sc = n / 512
    grain = st.noise(504, 430, 290, 2)
    dry = st.noise(505, 52, 60, 4, 0.76)
    y = st.y * n - 0.5 + (0.55 * dry + 1.1 * st.noise(501, 13, 21, 3)) * sc
    x = st.x * n - 0.5 + (0.64 * st.noise(502, 61, 39, 3) + 0.9 * st.noise(503, 17, 13, 3)) * sc
    washed = map_image(base, y, x)
    diffuse = blur(washed, 2.6 * sc)
    edge = blur(washed, 0.8 * sc) - diffuse
    body = mix(washed, diffuse, 0.42 + 0.21 * np.tanh(dry))
    body += edge * 0.71
    body += np.minimum(edge, 0) * 0.35
    pigment = 1 - body
    pressure = 0.93 + dry * 0.035 + grain * 0.045 + 0.054 * st.noise(506, 6, 13, 4)
    return (1 - pigment * pressure[..., None]) * rgb("fff9ed") + grain[..., None] * 0.017


def oil(st, base):
    """Use Studio's bristle stamps, steering the brush along local contours."""
    from ..figure.studio.oils import coat, value

    sc = st.n / 512
    u, v = np.gradient(blur(value(base), 1.6 * sc))
    detail = sstep(0.012, 0.11, np.hypot(u, v) * sc)
    bend = st.noise(507, 9, 9, 3)
    angles = np.arctan2(-v, u) + bend * (0.48 - 0.4 * detail)
    mat = np.zeros(st.shape, np.int8)
    canvas, impasto = blur(base, 5 * sc), np.zeros(st.shape, F)
    rng = st.rng(508)
    for length, width, density, coverage in [
        (46, 17, 4, 1),
        (22, 8, 4, 0.86),
        (10, 3.7, 4, 0.48),
        (5, 1.8, 3, 0),
    ]:
        mask = coverage + (1 - coverage) * detail
        coat(
            rng,
            canvas,
            impasto,
            base,
            angles,
            mat,
            sc,
            mask,
            detail,
            length=length,
            width=width,
            density=density,
            scatter=0.023,
            opacity=0.94,
        )
    dy, dx = np.gradient(blur(impasto, 0.56))
    return mix(canvas, base, 0.12 + 0.4 * detail) + (0.24 * dy + 0.17 * dx)[..., None]


def finish(st, color):
    if st.medium == "watercolor":
        color = watercolor(st, color)
    elif st.medium == "oil":
        color = oil(st, color)
    elif st.medium in ("engraving", "monochrome"):
        lum = color @ np.array([0.30, 0.60, 0.10], F)
        if st.medium == "monochrome":
            color = mix(rgb("07101a"), rgb("fff9ed"), sstep(0.03, 0.94, lum))
        else:
            y, x = st.y, st.x
            dry = st.noise(542, 185, 215, 2)
            wobble = blur(lum, st.n / 80) * 12 + st.noise(543, 10, 13, 3) * 0.9
            line = np.sin((x * 0.62 + y) * 700 + wobble)
            cross = np.sin((x * 0.38 - y) * 590 - wobble)
            white = sstep(
                0.35, 0.56, lum + line * 0.21 + cross * np.maximum(0, 0.44 - lum) * 0.5 + dry * 0.055
            )
            color = mix(rgb("14212e"), rgb("fff4da"), white)
    if st.medium == "pixel":
        grid = min(192, max(64, st.size // 2)) if st.astra else 112
        im = Image.fromarray(pixels(color)).resize((grid, grid), Image.Resampling.LANCZOS)
        im = im.quantize(colors=48 if st.astra else 36).convert("RGB").resize((st.size, st.size), Image.Resampling.NEAREST)
        return np.asarray(im)
    grain = st.rng(510).standard_normal(st.shape, dtype=F)
    color += grain[..., None] * (0.009 if st.medium == "color" else 0.012)
    image = Image.fromarray(pixels(color))
    if st.n != st.size:
        image = image.resize((st.size, st.size), Image.Resampling.LANCZOS)
    return np.asarray(image)


def left_to_right(indices, relations):
    """Stable topological ordering by entity, so counted groups stay intact."""
    original = list(dict.fromkeys(indices))
    needs = {i: set() for i in original}
    for a, rel, b in relations:
        if a not in needs or b not in needs or a == b:
            continue
        if rel == "right_of":
            needs[a].add(b)
        elif rel == "left_of":
            needs[b].add(a)
    result = []
    while needs:
        free = next((i for i in needs if not needs[i]), None)
        if free is None:
            return original  # inconsistent constraints
        result.append(free)
        del needs[free]
        for remaining in needs.values():
            remaining.discard(free)
    return result
