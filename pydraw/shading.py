"""Lighting rules shared by every object: one key light, sky fill, rim light. Plus noise."""
import math, os
_EXP = dict(kv.split("=") for kv in os.environ.get("PYDRAW_EXP", "").split(",") if "=" in kv)
_RAMP = float(_EXP.get("ramp", 1))


def mix(a, b, t):
    t = 0 if t < 0 else 1 if t > 1 else t
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)


def clamp(c):
    return tuple(0 if v < 0 else 255 if v > 255 else v for v in c)


def scale(c, k):
    return (c[0] * k, c[1] * k, c[2] * k)


class Light:
    def __init__(self, direction, key=(255, 255, 255), strength=.75, ambient=.45,
                 sky=(150, 190, 240), sky_amount=.18, rim=.25, ground_tint=(1, 1, 1)):
        n = math.sqrt(sum(v * v for v in direction))
        self.d = tuple(v / n for v in direction)
        self.key = tuple(v / 255 for v in key)
        self.strength, self.ambient = strength, ambient
        self.sky, self.sky_amount, self.rim = sky, sky_amount, rim
        self.ground_tint = ground_tint

    def shade(self, base, nx, ny, nz):
        d = nx * self.d[0] + ny * self.d[1] + nz * self.d[2]
        d = d if d > 0 else 0
        sky = (-ny if ny < 0 else 0) * self.sky_amount
        r = (1 - nz) ** 3 * self.rim * .5
        if _RAMP:
            # rule: hue-shifted ramp - the unlit side drifts toward cool violet, the lit side toward warm yellow,
            # keeping value roughly the same (classic pixel-art shading instead of plain darkening)
            k = _RAMP * (1 - d) * (1 - d)
            w = _RAMP * d * d
            base = (base[0] * (1 - .06 * k + .05 * w), base[1] * (1 - .1 * k + .02 * w), base[2] * (1 + .12 * k - .06 * w))
        return clamp(tuple(base[i] * (self.ambient + self.strength * d * self.key[i])
                           + self.sky[i] * sky + 255 * r * self.key[i] for i in range(3)))

    def flat(self, base, facing_light=.5):
        """For planar surfaces: facing_light in [0,1]."""
        return clamp(tuple(base[i] * (self.ambient + self.strength * facing_light * self.key[i]) for i in range(3)))

    def ground(self, c):
        return (c[0] * self.ground_tint[0], c[1] * self.ground_tint[1], c[2] * self.ground_tint[2])


def lit_ellipse(cv, L, cx, cy, rx, ry, base, rot=0.0, alpha=1.0, pattern=None):
    co, si = math.cos(rot), math.sin(rot)

    def color(x, y):
        dx, dy = x - cx, y - cy
        u, v = (dx * co + dy * si) / rx, (-dx * si + dy * co) / ry
        r2 = u * u + v * v
        nz = math.sqrt(1 - r2) if r2 < 1 else 0
        b = pattern(x, y, base) if pattern else base
        return L.shade(b, u * co - v * si, u * si + v * co, nz)
    cv.ellipse(cx, cy, rx, ry, color, rot, alpha)


def lit_capsule(cv, L, ax, ay, bx, by, r, base, pattern=None, alpha=1.0):
    dx, dy = bx - ax, by - ay
    ln = math.hypot(dx, dy) or 1e-6
    px, py = -dy / ln, dx / ln

    def color(x, y):
        t = ((x - ax) * dx + (y - ay) * dy) / (ln * ln)
        t = 0 if t < 0 else 1 if t > 1 else t
        ox, oy = x - (ax + t * dx), y - (ay + t * dy)
        s = (ox * px + oy * py) / r
        s = -1 if s < -1 else 1 if s > 1 else s
        b = pattern(x, y, base) if pattern else base
        return L.shade(b, px * s, py * s, math.sqrt(1 - s * s))
    cv.capsule(ax, ay, bx, by, r, color, alpha)


def _hash(i, j, seed):
    n = (i * 374761393 + j * 668265263 + seed * 1442695041) & 0xffffffff
    n = ((n ^ (n >> 13)) * 1274126177) & 0xffffffff
    return (n & 0xffff) / 65535.0


def noise(x, y, seed=0):
    i, j = math.floor(x), math.floor(y)
    fx, fy = x - i, y - j
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a, b, c, d = _hash(i, j, seed), _hash(i + 1, j, seed), _hash(i, j + 1, seed), _hash(i + 1, j + 1, seed)
    return a + (b - a) * fx + (c - a) * fy + (a - b - c + d) * fx * fy


def fbm(x, y, seed=0):
    return (noise(x, y, seed) + noise(x * 2, y * 2, seed + 1) * .5 + noise(x * 4, y * 4, seed + 2) * .25) / 1.75
