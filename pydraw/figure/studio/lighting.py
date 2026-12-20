"""A movable softbox and four camera passes for any Studio portrait."""

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

from . import eyes, fibres
from .cinema import screen
from .field import F, normalize, sstep
from .optics import blur
from .hair import direction


PROBES = ("clay", "depth", "normal", "pigment")


def shadow(z, scale, direction):
    """Follow a ray toward the light in the depth map. Approximate the
    widening penumbra of a softbox by a cone, with a small surface bias.
    The map knows only the nearest visible surface at each camera pixel.
    """
    dx, dy, dz = direction
    width = z.shape[1]
    shadow = np.ones_like(z)
    # Screen y grows down. A lamp toward the camera shortens ray depth.
    for t in (0.004, 0.009, 0.016, 0.026, 0.04, 0.062, 0.093, 0.133, 0.18, 0.24, 0.33):
        offset = round(t * width * dx), -round(t * width * dy)
        if offset == (0, 0):
            continue

        def slices(n):
            return (
                (slice(abs(n), None), slice(None, n)) if n < 0 else (slice(None, -n or None), slice(n, None))
            )

        a, b = slices(offset[0])
        c, d = slices(offset[1])
        depth_gap = z[d, b] - z[c, a] + scale * t * dz
        edge = 0.0021 + scale * t * 0.186
        shadow[c, a] = np.minimum(shadow[c, a], sstep(-edge - 0.001, edge - 0.0025, depth_gap))
    return gaussian_filter(shadow, max(0.45, 0.0027 * width))


def srgb(linear):
    # Reflectance and data values use a straightforward display transfer
    # rather than the exposure curve used for the final lit photograph.
    return np.maximum(0.0, linear) ** (1.0 / 2.2)


class TurnLight:
    """A fixed sitter, a cool bounce and a large key light on a circular track."""

    def __init__(self, head, g):
        self.g = g
        self.earrings = head.earrings
        n = g["depth"].shape[1]
        self.scale = 4.28 * n / g["camera"].focal
        x, y = screen(g["mat"].shape)
        self.x, self.y = x, y
        aperture = n / g["camera"].focal
        self.view = normalize(-x * aperture, -y * aperture, np.ones_like(x))
        self.z = g["depth"] * self.view[2]
        self.normal = g["normal"].transpose(2, 0, 1)
        self.eye = g["mat"] == 1
        self.hair = (g["mat"] == 2) & ~g["beard"]
        self.skin = g["mat"] == 0
        self.cloth = g["mat"] == 3
        roots = g["local"][self.hair].T
        normal = self.normal[:, self.hair]
        tangent = head.R @ direction(head, *roots)
        self.comb = normalize(*(tangent - normal * np.sum(tangent * normal, axis=0)))
        self.shine = 0.88 + 0.29 * g.get("fibres", np.zeros_like(self.z))[self.hair]
        self.sigma = 0.012 * n
        self.lock_area = blur(self.hair.astype(F), self.sigma)[self.hair]
        # Re-use the refracting dome with the same pupil and gaze.
        lx, ly, lz = g["local"][self.eye].T
        upper, lower = head.lids(np.abs(lx) - head.E[1][0], np.sign(lx))
        self.cornea = eyes.color(head, lx, ly, lz, upper, lower, camera_x=float(g["camera"].origin[0]))[-1]
        # A small stationary catchlight comes from the fill card. Stop
        # at the limbus so the dome cannot cast a spurious white patch
        # on the outer surface of the sclera at a grazing angle.
        self.iris = g["iris"][self.eye]
        self.glint = eyes.glass(head, self.iris, self.cornea, *(v[self.eye] for v in self.view))
        # A monochrome card on the far side and the soft blue ceiling.
        nx, ny, nz = self.normal
        diffuse = 0.59 + 0.35 * ny + 0.14 * nz
        self.fill = np.maximum(0.018, diffuse) * g["ao"]
        self.back = np.exp(-((x + 0.19) ** 2 / 0.36 + (y - 0.14) ** 2 / 0.41))
        self.grain = np.random.default_rng(139).normal(0, 0.0024, x.shape).astype(F)

    def finish(self, data, groom=False):
        rgb = np.clip(data * 255 + 0.5, 0, 255).astype("uint8")
        if groom:
            rgb = fibres.finish(rgb, self.g)
        image = Image.fromarray(rgb)
        size = self.g["size"]
        if size != image.width:
            image = image.resize((size, size), Image.Resampling.LANCZOS)
        return image

    def probe(self, name):
        """Read a geometric or material layer from the camera buffers."""
        g = self.g
        if name == "normal":
            rgb = 0.5 + 0.5 * g["normal"]
        elif name == "depth":
            level = np.clip((4.88 - self.z) / 0.69, 0.0, 1.0)
            rgb = level[..., None] * np.array([0.98, 0.95, 0.87], F)
        elif name == "pigment":
            rgb = srgb(g["albedo"])
        elif name == "clay":
            shade = np.clip(0.15 + 0.76 * g["light"] + 0.26 * self.normal[2], 0.092, 1.0) * (
                0.2 + 0.8 * g["ao"]
            )
            rgb = srgb(shade[..., None] * np.array([0.90, 0.77, 0.61], F))
        else:
            raise ValueError(f"Unknown data pass {name!r}")
        return self.finish(np.where(g["hit"][..., None], rgb, np.array([0.112, 0.119, 0.155], F)))

    def expose(self, angle):
        return self.photograph(self.illuminate(angle))

    def illuminate(self, angle):
        """Relight the skin, hair, eyes, clothing and studio backdrop together."""
        g = self.g
        a = np.radians(angle)
        key = np.array([np.sin(a) * 0.924, 0.38268, np.cos(a) * 0.924], F)
        lx, ly, lz = key
        nx, ny, nz = self.normal
        face = lx * nx + ly * ny + lz * nz
        wrap = np.clip((face + 0.24) / 1.24, 0.0, 1.0)
        visible = shadow(self.z, self.scale, key)
        diffuse = wrap * (0.14 + 0.86 * visible)
        diffuse[self.eye] = 0.28 + 0.72 * diffuse[self.eye]
        # Subsurface scatter softens the edge of a shadow on the cheek.
        shade = gaussian_filter(diffuse, self.z.shape[1] * 0.004)
        diffuse[self.skin] = 0.58 * diffuse[self.skin] + 0.42 * shade[self.skin]
        warmth = np.array([1.43, 1.117, 0.886], F)
        bounce = np.array([0.109, 0.148, 0.255], F)
        color = g["albedo"] * (diffuse[..., None] * warmth + self.fill[..., None] * bounce)
        # A narrow cool edge is visible on the side opposite the lamp.
        rim = np.maximum(0.0, -0.88 * lx * nx + 0.28 * ny - 0.31 * nz) ** 2.32
        color += rim[..., None] * [0.034, 0.083, 0.15]
        vx, vy, vz = self.view
        hx, hy, hz = normalize(lx + vx, ly + vy, lz + vz)
        highlight = np.clip(hx * nx + hy * ny + hz * nz, 0.0, 1.0)
        specular = 0.022 * highlight**26 + 0.032 * highlight**129
        specular *= visible
        specular[self.cloth] *= 0.14
        # Stretched highlights move across a lock according to its tangent.
        # Average over the width of a curl, then bring back the fine fibres.
        hair = self.hair
        if hair.any():
            tx, ty, tz = self.comb
            tangent_dot = tx * hx[hair] + ty * hy[hair] + tz * hz[hair]
            along = np.clip(1.0 - tangent_dot**2, 0.0, 1.0) ** 13
            specular[hair] = 0.045 * along * (0.128 + 0.87 * diffuse[hair])
            spread = blur(np.where(hair, specular, 0.0), self.sigma)[hair] / self.lock_area
            specular[hair] = (0.16 * specular[hair] + 0.84 * spread) * self.shine
            soft = blur(color * hair[..., None], self.sigma)[hair] / self.lock_area[:, None]
            color[hair] = (0.82 * soft + 0.18 * color[hair]) * self.shine[:, None]
        # Reflection of the softbox moves *across* the cornea with the key.
        e = self.eye
        cx, cy, cz = self.cornea
        dot = cx * hx[e] + cy * hy[e] + cz * hz[e]
        key_light = np.exp(-(((1 - np.minimum(dot, 1.0)) / 0.0057) ** 2)) * 1.65
        specular[e] = self.iris * key_light + 0.2 * self.glint
        if self.earrings:
            jewels = g["mat"] == 7
            specular[jewels] = 0
            color[jewels] += self.earrings.reflect(
                nx[jewels],
                ny[jewels],
                nz[jewels],
                vx[jewels],
                vy[jewels],
                vz[jewels],
                highlight[jewels],
                np.sign(lx),
                visible[jewels],
            )
        color += specular[..., None] * warmth
        # Warm pool on the wall behind the key.
        glow = np.exp(-(((self.x - 0.48 * lx) / 0.46) ** 2 + ((self.y - 0.18) / 0.41) ** 2))
        bg = (
            np.array([0.004, 0.007, 0.012], F)
            + self.back[..., None] * [0.015, 0.026, 0.047]
            + glow[..., None] * [0.069, 0.042, 0.025]
        )
        return np.where(g["hit"][..., None], color, bg)

    def photograph(self, color):
        vignette = 1.0 - 0.83 * (self.x * self.x + self.y * self.y)
        energy = color * vignette[..., None]
        # A shoulder on the response keeps the white softbox visible in the eyes.
        out = srgb(1.32 * energy / (0.713 + energy)) + self.grain[..., None]
        return self.finish(out, groom=True)
