"""Rigid eyeglass frames and a transparent lens pass for Studio.

The opaque rims, bridge and temples participate in shadow rays. Rays that
pass through an aperture are tinted at the lens in front of the face.
"""

import re
import numpy as np
from .field import F, rcone, smin, sstep, normalize


class Frames:
    def __init__(self, text, eye_spacing):
        wire = re.search(
            r"\b(?:wire|thin|gold|silver|metal)(?:[ -](?:round|wire|rimmed|frame|framed)){0,3} "
            r"(?:glasses|frames|spectacles|eyeglasses|sunglasses)\b",
            text,
            re.I,
        )
        self.sun = bool(re.search(r"\b(?:sunglasses|shades|sun glasses)\b", text, re.I))
        self.round = bool(
            re.search(
                r"\b(?:round|circular|oval)(?:[ -]\w+){0,2} (?:glasses|frames|spectacles|sunglasses)\b",
                text,
                re.I,
            )
        )
        self.wire = bool(wire)
        # Half-width and height of the lens opening in head units.
        self.x = float(eye_spacing) + 0.009
        self.y = 0.039
        self.width = min(0.105, self.x - 0.031)
        self.height = 0.089 if self.round else 0.074
        self.radius = 0.0043 if wire else 0.0078
        if re.search(
            r"\bgold(?:en)?[ -](?:wire |rimmed )?(?:glasses|frames|spectacles|sunglasses)\b", text, re.I
        ):
            color = [0.64, 0.35, 0.097]
        elif wire:
            color = [0.28, 0.27, 0.25]
        elif re.search(r"\btortoiseshell\b", text, re.I):
            color = [0.087, 0.026, 0.009]
        else:
            color = [0.010, 0.009, 0.013]
        self.color = np.array(color, F)

    def lens(self, ax, y):
        """Opening and bowed front plane of each lens."""
        u, v = (ax - self.x) / self.width, (y - self.y) / self.height
        if self.round:
            d = np.hypot(u, v)
        else:
            d = (u**4 + v**4) ** 0.25
        return (d - 1) * self.height, 0.406 - 0.63 * ax * ax + 0.065 * (y - self.y)

    def sdf(self, x, y, z, scene):
        # A loose box excludes most points far from a pair of glasses.
        ax = np.abs(x)
        bound = np.maximum.reduce((ax - 0.352, np.abs(y - 0.033) - 0.126, np.abs(z - 0.155) - 0.289))
        use = bound < scene + 0.021
        out = np.full_like(x, 9.0)
        if not use.any():
            return out
        u, v, w = ax[use], y[use], z[use]
        radial, front = self.lens(u, v)
        r = self.radius
        # Real thickness in both the viewing and side directions.
        rim = np.hypot(radial, w - front) - r
        span = self.x - self.width + 0.004
        bend = 0.065 - 0.014 * np.minimum(1, u / span) ** 2
        bridge = np.sqrt((v - bend) ** 2 + (w - 0.409) ** 2 + np.maximum(0, u - span) ** 2) - r
        d = smin(rim, bridge, 0.004)
        # Plastic hinge, long temple and the short bend behind the ear.
        outer = self.x + self.width
        a = (outer - 0.003, 0.061, 0.406 - 0.63 * outer * outer)
        b = (0.265, 0.063, 0.329)
        c = (0.323, 0.058, 0.005)
        e = (0.334, -0.042, -0.081)
        hinge = rcone(u, v, w, a, b, r * 1.16, r * 1.19)
        temple = rcone(u, v, w, b, c, r * 1.19, r * 0.70)
        hook = rcone(u, v, w, c, e, r * 0.70, r * 0.94)
        d = smin(d, smin(hinge, np.minimum(temple, hook), 0.006), 0.003)
        out[use] = d * 0.79
        return out

    def transmit(self, head, g, directions):
        """Intersect each camera ray with the curved lens in local space."""
        cam = g["camera"]
        ox, oy, oz = cam.origin
        dz = head.Rn[2] @ directions
        local_x = head.Rn[0] @ directions
        local_y = head.Rn[1] @ directions
        _, _, start = head.to_local(ox, oy, oz)
        # On a three-quarter head the lens depth varies across its width.
        # Four Newton steps also handle the slight identity width warp.
        t = np.clip((start - 0.39) / np.maximum(0.025, -dz), 0, 7)
        dx, dy, dz_world = directions
        for _ in range(4):
            x, y, z = head.to_local(ox + t * dx, oy + t * dy, oz + t * dz_world)
            _, plane = self.lens(np.abs(x), y)
            slope = dz + 1.26 * x * local_x - 0.065 * local_y
            t -= np.clip((z - plane) / np.minimum(-0.022, slope), -0.41, 0.41)
        x, y, z = head.to_local(ox + t * dx, oy + t * dy, oz + t * dz_world)
        radial, plane = self.lens(np.abs(x), y)
        hit = (
            (radial < 0)
            & (np.abs(plane - z) < 0.002)
            & (t > 0)
            & (t < g["depth"].ravel() - 0.003)
            & (g["mat"].ravel() != 5)
        )
        lens = hit.reshape(g["depth"].shape)
        if not hit.any():
            return
        # Cool skylight and a narrow reflection of the key. Keep enough
        # transmission for the expression to be legible through clear glass.
        nx, ny, nz = normalize(1.26 * x[hit], 1.47 * (y[hit] - self.y) - 0.065, np.ones(hit.sum(), F))
        nx, ny, nz = head.R @ np.stack((nx, ny, nz))
        vx, vy, vz = -directions[:, hit]
        dot = np.clip(nx * vx + ny * vy + nz * vz, 0, 1)
        rx, ry = 2 * dot * nx - vx, 2 * dot * ny - vy
        window = np.exp(-(((rx - 0.62 * head.light_side) / 0.192) ** 4) - ((ry - 0.10) / 0.134) ** 4)
        sky = sstep(-0.27, 0.28, ry)
        fresnel = 0.033 + 0.67 * (1 - dot) ** 5
        glare = (sky * 0.25 + window * 0.79) * fresnel
        if self.sun:
            through = np.array([0.038, 0.044, 0.060], F)
            glare += 0.041 * sky
        else:
            through = np.array([0.902, 0.944, 0.968], F)
        light = np.array([0.70, 0.85, 1.0], F)
        g["color"][lens] = g["color"][lens] * through + glare[:, None] * light
        g["albedo"][lens] = g["albedo"][lens] * through + glare[:, None] * light
        g["lens"] = lens
