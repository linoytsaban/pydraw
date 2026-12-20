"""Studs, drops and wire hoops anchored to the rotating earlobes."""

import re

import numpy as np

from .field import F, rcone, smin


# Consume only the local modifiers. "Silver hoops" cannot change the
# colour of the hair and "large pearl earrings" cannot change the build.
PIECES = re.compile(
    r"\b(?:(?:no|without) )?(?:a pair of |pair of |two |a single |a )?"
    r"(?:(?:large|big|small|tiny|delicate|long|left|right|gold|golden|silver|rose gold|"
    r"pearl|teardrop|drop|dangling|dangly|dangle|stud|hoop)[ -]){0,6}"
    r"(?:earrings?|hoops|(?:gold|silver|pearl) studs?)\b"
    r"(?: (?:in|on) (?:her |his |their |the )?(?:left|right) ear\b)?",
    re.I,
)


def from_text(head, text):
    match = PIECES.search(text)
    if not match or match[0].lower().startswith(("without ", "no ")):
        return None
    return Earrings(head, match[0].lower().replace("-", " "))


class Earrings:
    def __init__(self, head, phrase):
        self.shape = (
            "hoop" if "hoop" in phrase else "drop" if re.search("drop|dangl|long", phrase) else "stud"
        )
        self.size = (
            1.24
            if re.search("large|big|long", phrase)
            else 0.724
            if re.search("small|tiny|delicate", phrase)
            else 1.0
        )
        self.finish = "pearl" if "pearl" in phrase else "silver" if "silver" in phrase else "gold"
        self.color = np.array(
            {"gold": (0.72, 0.356, 0.069), "silver": (0.56, 0.587, 0.619), "pearl": (0.831, 0.757, 0.689)}[
                self.finish
            ],
            F,
        )
        sides = (-1, 1)
        if "right" in phrase:
            sides = (-1,)
        elif "left" in phrase:
            sides = (1,)
        elif phrase.endswith(("earring", "stud")):
            sides = (-1 if head.yaw >= 0 else 1,)
        # Invert ear.axes at the lobule, where the stud meets the skin.
        # After turning the head a hanging hoop still hangs vertically.
        age = head.p["age"]
        h = -0.115 - 0.016 * age
        y = (h + 0.044) * head.p["ear_size"] - 0.044
        anchors = []
        for side in sides:
            p = head.to_world(side * (0.348 + 0.063 * h), y, -0.019 - 0.226 * h)
            axis = head.R @ np.array([-0.565 * side, 0.0, 0.825], F)
            axis = axis[[0, 2]] / np.hypot(axis[0], axis[2])
            anchors.append((p, axis))
        self.anchors = anchors

    def sdf(self, x, y, z, scene):
        """Wire tori turn with the lobe. The hanging axis follows gravity."""
        best = np.full_like(x, 9.0)
        scale = self.size
        r = 0.059 * scale
        for anchor, (c, s) in self.anchors:
            px, py, pz = anchor
            reach = np.maximum(scene, 0) + 0.012
            extent = r + 0.011 if self.shape == "hoop" else 0.036
            use = (
                (np.abs(x - px) < extent + reach)
                & (np.abs(z - pz) < extent + reach)
                & (np.abs(y - py + r) < r + 0.035 + reach)
            )
            if not use.any():
                continue
            u, v, w = x[use] - px, y[use] - py, z[use] - pz
            if self.shape == "hoop":
                ring = np.hypot(c * u + s * w, v + r) - r
                distance = np.hypot(ring, c * w - s * u) - 0.0068 * np.sqrt(scale)
            elif self.shape == "drop":
                button = np.sqrt(u * u + v * v + w * w) - 0.0113
                link = np.hypot(np.hypot(u, w), v - np.clip(v, -0.086 * scale, 0)) - 0.0039
                stone = rcone(
                    u, v, w, (0, -0.106 * scale, 0), (0, -0.063 * scale, 0), 0.025 * scale, 0.0048 * scale
                )
                distance = smin(button, np.minimum(link, stone * 0.82), 0.003)
            else:
                distance = np.sqrt(u * u + v * v + w * w) - 0.0198 * scale
            best[use] = np.minimum(best[use], distance)
        return best

    def reflect(self, nx, ny, nz, vx, vy, vz, half, light, visible):
        """Two studio cards reflected in a curved metal or nacre surface."""
        nv = np.clip(nx * vx + ny * vy + nz * vz, 0, 1)
        rx, ry, rz = 2 * nv * nx - vx, 2 * nv * ny - vy, 2 * nv * nz - vz
        skylight = np.exp(-(((ry - 0.51) / 0.24) ** 2))
        strip = np.exp(-(((rx + light * 0.52) / 0.177) ** 4)) * np.clip(rz + 0.33, 0.0, 1.0)
        source = (half**73) * visible
        if self.finish == "pearl":
            return (0.39 * skylight + 1.33 * source)[:, None] * [1.0, 0.977, 0.961] + (1 - nv)[
                :, None
            ] ** 2 * [0.182, 0.182, 0.251]
        panel = 0.117 + 0.67 * strip + 0.81 * skylight + 3.419 * source + 0.83 * (1 - nv) ** 4
        return panel[:, None] * self.color + (0.16 * strip + 0.93 * source)[:, None]
