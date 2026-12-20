"""Set an arbitrary portrait in the source of the functions that drew it.

No font files or image inputs. The same surface buffers used for lighting
tell the typesetter which source stream to select for each printed cell.
"""

from functools import lru_cache
import inspect
from pathlib import Path
import textwrap

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter

from . import (
    droplet,
    ear,
    editorial,
    eyes,
    hair,
    lips,
    model,
    nose,
    presenting,
    skin,
    wardrobe,
)
from .cinema import screen
from ...typography.fonts import stroke_glyph, STROKE_GLYPHS

# Each entry names a function actually used by the still. A local position
# selects a representative function where several effects share the skin.
PARTS = {
    "Backdrop": editorial.press,
    "Skin": skin.pigment,
    "Hair": hair.cap,
    "Brows": eyes.brow_path,
    "Eyelids": model.Head.lids,
    "Eyes": eyes.color,
    "Nose": nose.relief,
    "Lips": lips.pigment,
    "Ears": ear.pinna,
    "Turtleneck": wardrobe.fabric,
    "Hand": presenting.palm,
    "Drop": droplet.draw,
    "Python": droplet.snake,
}
CELL = 12, 18
PAPER = np.array([5, 8, 18], np.float32)


def index(name):
    return tuple(PARTS).index(name)


def regions(head, g):
    """Label camera samples by anatomy using material and head coordinates."""
    mat = g["mat"]
    ids = np.zeros_like(mat, dtype=np.uint8)
    x, y, z = g["local"].transpose(2, 0, 1)
    ax = np.abs(x)
    ids[mat == 0] = index("Skin")
    ids[mat == 2] = index("Hair")
    ids[mat == 3] = index("Turtleneck")
    face = (mat == 0) & (z > 0.17)
    brow, r, t = eyes.brow_path(head, x)
    ids[face & (np.abs(brow - y) < r + 0.009) & (t > -0.06) & (t < 1.07)] = index("Brows")
    ids[face & (np.abs(ax - head.E[1][0]) < 0.076) & (np.abs(y - head.E[1][1]) < 0.043)] = index("Eyelids")
    ids[mat == 1] = index("Eyes")
    bridge = ax < 0.038 + 0.042 * np.exp(-(((y + 0.152) / 0.047) ** 2))
    ids[face & bridge & (y < 0.056) & (y > -0.194)] = index("Nose")
    ids[face & (g["lip"] > 0.045)] = index("Lips")
    ids[(mat == 0) & (ax > 0.30) & (z < 0.086) & (y > -0.25)] = index("Ears")
    ids[mat == 4] = index("Lips")
    ids[mat == 5] = len(PARTS)
    ids[mat == 7] = len(PARTS) + int(head.frames is not None)
    if "hand" in g:
        ids[g["hand"]] = index("Hand")
    drop = mat == 6
    if not np.any(drop):
        return Image.fromarray(ids)
    rows, cols = np.nonzero(drop)
    tile = np.s_[rows.min() : rows.max() + 1, cols.min() : cols.max() + 1]
    u, v = screen(mat.shape)
    dx = (u[tile] + 0.5 - editorial.BULB_X) / editorial.RADIUS
    dy = (v[tile] - 0.5 + editorial.BULB_Y) / editorial.RADIUS
    _, coil = droplet.snake(dx * (0.924 + 0.067 * dx**2), dy * (0.924 + 0.067 * dy**2))
    ids[drop] = np.where(coil[drop[tile]] > 0.5, index("Python"), index("Drop"))
    return Image.fromarray(ids)


def source(fn):
    fn = inspect.unwrap(fn)
    lines, start = inspect.getsourcelines(fn)
    code = textwrap.dedent("".join(lines)).rstrip().splitlines()
    return dict(file=Path(inspect.getfile(fn)).name, name=fn.__qualname__, start=start, lines=code)


def source_stream(lines):
    """A row of type can continue into the next line of a function."""
    return "".join(line.strip() + " " for line in lines if line.strip())


def word(ch):
    return ch.isalnum() or ch == "_"


def compositor(labels, functions):
    """Fill each horizontal run with an excerpt. Prefer complete names
    between boundaries. Retain the actual source offset of every letter.
    """
    grid = np.empty(labels.shape, dtype=np.uint8)
    offsets = np.empty(labels.shape, dtype="<u2")
    texts = [source_stream(info["lines"]) for info in functions.values()]
    cursors = [0] * len(texts)
    for row, parts in enumerate(labels):
        boundary = np.r_[0, np.flatnonzero(parts[1:] != parts[:-1]) + 1, len(parts)]
        previous = " "
        for lo, hi in zip(boundary[:-1], boundary[1:]):
            k = parts[lo]
            text = texts[k]
            n, length = int(hi - lo), len(text)
            start = cursors[k]
            # Keep neighbouring variable names separate without outlining
            # every surface with an empty column.
            for j in range(start, start + min(length, 160)):
                first, last = text[j % length], text[(j + n - 1) % length]
                if word(first) and (word(text[(j - 1) % length]) or word(previous)):
                    continue
                if word(last) and word(text[(j + n) % length]):
                    continue
                if n <= 4 and first in " ." and last in " .":
                    continue
                start = j % length
                break
            slots = (np.arange(n) + start) % length
            grid[row, lo:hi] = np.frombuffer(text.encode("ascii"), np.uint8)[slots]
            offsets[row, lo:hi] = slots
            previous = text[slots[-1]]
            cursors[k] = (start + n) % length
    return grid, offsets


# Additional Python punctuation in the coordinate system of PyDraw's stroke font.
EXTRA = {
    "[": [[(5, 10), (1, 10), (1, -2), (5, -2)]],
    "\\": [[(0, 10), (6, -2)]],
    "|": [[(1, 10), (1, -2)]],
    "^": [[(0, 5), (3, 10), (6, 5)]],
    "~": [[(0, 4), (1, 5), (2, 5), (5, 3), (6, 3), (7, 4)]],
    "{": [[(5, 10), (3, 9), (3, 6), (1, 4), (3, 2), (3, -1), (5, -2)]],
}
for left, right in ("[]", "{}"):
    EXTRA[right] = [[(6 - x, y) for x, y in line] for line in EXTRA[left]]


@lru_cache(maxsize=1024)
def stencil(ch, weight):
    """Generate one small, optically centred lead type from stroke coordinates."""
    if ch not in STROKE_GLYPHS and ch not in EXTRA and ch != " ":
        raise ValueError(f"Missing glyph {ch!r}")
    strokes = EXTRA[ch] if ch in EXTRA else stroke_glyph(ch)[1]
    w, h = CELL
    samples = 5
    tile = Image.new("L", (w * samples, h * samples))
    if strokes:
        pen = ImageDraw.Draw(tile)
        xs = [x for line in strokes for x, _ in line]
        scale = min(1.23, (w - 3) / max(1, max(xs) - min(xs)))
        mid = 0.5 * (max(xs) + min(xs))
        thickness = round(samples * (1.13 + weight * 0.185))
        r = (thickness - 1) * 0.5
        for line in strokes:
            path = [
                (round((6 + scale * (x - mid)) * samples), round((12.66 - y * 1.116) * samples))
                for x, y in line
            ]
            pen.line(path, fill=255, width=thickness, joint="curve")
            for x, y in (path[0], path[-1]):
                pen.ellipse((x - r, y - r, x + r, y + r), fill=255)
    return np.asarray(tile.resize((w, h), Image.Resampling.LANCZOS), dtype=np.float32) / 255


def typeset(photo, ids, columns=384, *, parts=None, stamp=None):
    """Light each glyph from a single sample. The paper has one solid colour."""
    w, h = CELL
    rows = columns * w // h
    size = (columns, rows)
    labels = np.array(ids.resize(size, Image.Resampling.NEAREST))
    stamp = stencil if stamp is None else stamp
    functions = {name: source(fn) for name, fn in (parts or PARTS).items()}
    grid, offsets = compositor(labels, functions)
    rgb = np.array(photo.resize(size, Image.Resampling.LANCZOS), np.float32) / 255
    # Preserve small pupils and bright edges when reducing the viewing distance.
    blur = gaussian_filter(rgb, (1.4, 2.1, 0))
    lum = rgb @ np.array([0.26, 0.67, 0.07], np.float32)
    ink = np.clip(rgb + 0.90 * (rgb - blur) + 0.28 * (rgb - lum[..., None]), 0, 1)
    level = np.max(ink, axis=2)
    weight = np.rint(6 * level).astype(int)
    table = np.zeros((7, 128, h, w), np.float32)
    for ch in np.unique(grid):
        for bold in range(7):
            table[bold, ch] = stamp(chr(ch), bold)
    # A patch of punctuation should carry as much light as a patch of capitals.
    fill = table.mean(axis=(2, 3))[weight, grid]
    density = gaussian_filter(fill, (1.3, 1.95))
    balance = np.clip((0.137 + 0.123 * level) / np.maximum(0.051, density), 0.76, 2.5)
    pen = np.clip(((ink**0.91) * 330 + 5) * balance[..., None] - PAPER, 0, 255 - PAPER)
    # Diffuse only the light actually emitted by the strokes. Equalise
    # for the different amount of ink in a dot and a capital letter.
    power = fill[..., None] * (ink**1.08) * (255 / np.maximum(density, 0.066))[..., None]
    glow = gaussian_filter(power, (0.81, 1.215, 0)) * 0.471
    glow += gaussian_filter(power, (1.83, 2.745, 0)) * 0.039
    glow = Image.fromarray(np.uint8(np.clip(glow, 0, 255))).resize(
        (columns * w, rows * h), Image.Resampling.BICUBIC
    )
    out = Image.new("RGB", (columns * w, rows * h))
    for y in range(rows):
        tiles = table[weight[y], grid[y]]
        row = tiles[..., None] * pen[y, :, None, None, :]
        emitted = row.transpose(1, 0, 2, 3).reshape(h, columns * w, 3)
        pool = np.array(glow.crop((0, y * h, columns * w, (y + 1) * h)), np.float32)
        rgb = PAPER + pool + emitted * (1 - pool / 255)
        out.paste(Image.fromarray(np.uint8(np.clip(rgb + 0.5, 0, 255))), (0, y * h))
    return out, labels, functions, offsets


def surfaces(plan):
    """Keep a stable label index while picking the appropriate background and hand."""
    from . import cinema, gesture, media, photography, sprite, stage, spectacles
    from .lighting import TurnLight, PROBES

    parts = dict(PARTS)
    parts["Backdrop"] = {
        "daylight": photography.room if not plan.head.paper else photography.sweep,
        "noir": photography.sweep,
        "editorial": editorial.press,
        "stage": stage.stage,
        "window": media.window,
        "cel": media.cel,
        "ink": media.ink,
        "neon": cinema.neon,
        "golden": cinema.golden,
        "pixel": sprite.paint,
        "paint": media.paint,
        "softbox": TurnLight.illuminate,
    }.get(plan.mode, photography.sweep)
    if plan.mode in PROBES:
        parts["Backdrop"] = TurnLight.probe
    if plan.head.garment != "roll":
        parts = {"Clothing" if label == "Turtleneck" else label: fn for label, fn in parts.items()}
    if not plan.palm:
        parts["Hand"] = gesture.raised
    if plan.head.frames:
        parts["Glasses"] = spectacles.Frames.sdf
    if plan.head.earrings:
        from .earrings import Earrings

        parts["Earrings"] = Earrings.sdf
    return parts


def plate(plan, columns, samples=1):
    """One master with a 2 by 2 source image footprint per column."""
    g = plan.expose(2 * columns, samples)
    photo = plan.develop(g)
    ids = regions(plan.head, g)
    return typeset(photo, ids, columns, parts=surfaces(plan))


def print_portrait(plan, size, samples):
    # Multiples of three keep the page square with 12 by 18 cells.
    # Small previews still need enough glyphs for the eyes and the mouth.
    columns = min(768, max(96, 3 * ((size + 35) // 36)))
    image, *_ = plate(plan, columns, samples)
    if image.width == size:
        return image
    return image.resize((size, size), Image.Resampling.LANCZOS)
