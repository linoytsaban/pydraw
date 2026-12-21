"""Separate a physical host from the procedural design on it or inside it."""

import re
from dataclasses import dataclass
import numpy as np
from scipy.ndimage import map_coordinates
from .fields import ramp, sat, mix


@dataclass(frozen=True)
class Pattern:
    host: str
    method: str
    design: str


_REL = re.compile(
    r"\b(painted with|printed with|decorated with|engraved with|embossed with|containing|encasing|enclosing|filled with|with a painting of|with a picture of)\b"
)


def miniature(words):
    return re.match(r"^(?:a |an )?miniature (?:scene of )?(.+)$", words)


def parse(phrase, *, inside=False):
    from .macro import subject_for

    m = _REL.search(phrase)
    if m and (
        inside or m[1] not in ("containing", "encasing", "enclosing", "filled with")
    ):
        body = phrase[: m.start()].strip()
        detail = phrase[m.end() :].strip()
        detail = re.sub(
            r"\b(butterflies|daisies|leaves|poppies|sunflowers|flowers|feathers|dahlias)\b",
            lambda match: {
                "butterflies": "butterfly",
                "daisies": "daisy",
                "leaves": "leaf",
                "poppies": "poppy",
            }.get(match[0], match[0][:-1]),
            detail,
        )
        if miniature(detail):
            return Pattern(body, m[1].split()[0], detail)
        if subject_for(detail) or re.search(
            r"\b(eye|iris|pupil|planet|saturn|gas giant)\b", detail
        ):
            return Pattern(body, m[1].split()[0], detail)
    return Pattern(phrase.strip(), "", "")


def sample(design, seed, n):
    """Synthesize a local pigment/coverage atlas from code, independent of the host."""
    from .macro import specimen, subject_for
    from .night import iris, planet

    axis = np.linspace(-1, 1, n, dtype="f")
    x, y = np.meshgrid(axis, axis)
    match = miniature(design)
    if match:
        # Explicit scene boundary. Only call the existing Studio or general
        # renderer and keep the inner scene independent of all study directives.
        from . import plot

        prompt = "studio scene of " + match[1]
        art = plot(prompt, seed=int(seed) % 2**32, size=min(640, n)).to_pil()
        pixels = np.asarray(art.resize((n, n)), dtype="f") / 255
        mask = ramp((1 - np.hypot(x, y)) * n * 0.4)
        return pixels * mask[..., None], mask, ["miniature"]
    if subject_for(design):
        return specimen(x, y, seed, design)
    rng = np.random.default_rng(seed % 2**64)
    disk = ramp((1 - np.hypot(x, y)) * n * 0.4)
    if re.search(r"\b(iris|eye|pupil)\b", design):
        return iris(x, y, rng, design + " matte") * disk[..., None], disk, ["iris"]
    if re.search(r"\b(planet|saturn|gas giant)\b", design):
        return planet(x, y, rng, design) * disk[..., None], disk, ["planet"]
    raise ValueError(design)


def lookup(atlas, u, v):
    rgb, alpha, _ = atlas
    coordinates = [(a + 1) * (0.5 * (len(alpha) - 1)) for a in (v, u)]

    def at(grid):
        return map_coordinates(grid, coordinates, order=1, mode="constant")

    return np.stack([at(ch) for ch in np.moveaxis(rgb, -1, 0)], -1), at(alpha)


def decorate(pattern, seed, dist, normal, coat):
    """Anchor the artwork at the widest solid patch. Compress at grazing angles."""
    cy, cx = np.unravel_index(dist.argmax(), dist.shape)
    radius = dist[cy, cx] * 0.88
    if radius < 4:
        return coat, None
    y, x = np.indices(dist.shape, dtype="f")
    u, v = (x - cx) / radius, (y - cy) / radius
    u = u * (1 + 0.18 * u * u)
    v = v * (1 + 0.09 * v * v)
    atlas = sample(pattern.design, seed, max(96, min(1024, round(radius * 3))))
    ink, a = lookup(atlas, u, v)
    if pattern.method in ("engraved", "embossed"):
        height = 0.65 * a + 0.35 * ink.mean(axis=-1)
        dy, dx = np.gradient(height)
        bevel = np.clip((dx + dy) * (0.18 * radius), -1, 1)
        if pattern.method == "engraved":
            bevel = -bevel
        out = coat * (1 - 0.49 * height)[..., None] + 0.53 * bevel[..., None]
    else:
        light = sat(
            0.4 - 0.27 * normal[..., 0] - 0.35 * normal[..., 1] + 0.55 * normal[..., 2]
        )
        glare = sat((coat.min(axis=2) - 0.75) * 3)
        out = coat * (1 - a[..., None]) + ink * (0.43 + 0.75 * light[..., None])
        out = mix(out, coat, glare * a)
    return out, atlas[2][0]
