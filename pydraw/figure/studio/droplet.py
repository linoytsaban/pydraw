"""A pocket-sized python suspended in a single ruby drop.

All lengths are measured in radii of the lower bulb. The surface,
coils, face, bubbles, reflections and refraction are procedural.
"""

import numpy as np
from scipy.interpolate import CubicSpline
from pydraw.figure.studio.field import F, normalize, sstep, vnoise

# Tail, low coil, high coil and the rising neck. XYZ then section radius.
SPINE = [
    (-0.53, 0.082, -0.145, 0.006),
    (-0.674, 0.020, -0.179, 0.066),
    (-0.733, -0.175, -0.075, 0.111),
    (-0.510, -0.491, 0.161, 0.154),
    (-0.092, -0.633, 0.211, 0.165),
    (0.412, -0.538, 0.087, 0.171),
    (0.595, -0.277, -0.146, 0.151),
    (0.206, -0.283, -0.415, 0.156),
    (-0.366, -0.295, -0.270, 0.159),
    (-0.495, -0.348, 0.028, 0.155),
    (-0.179, -0.404, 0.424, 0.175),
    (0.309, -0.316, 0.366, 0.161),
    (0.408, -0.192, 0.132, 0.148),
    (0.095, -0.170, -0.115, 0.162),
    (-0.354, -0.123, -0.102, 0.148),
    (-0.426, 0.113, 0.002, 0.139),
    (-0.303, 0.301, 0.047, 0.126),
    (-0.071, 0.407, 0.077, 0.141),
]


def coil(x, y):
    """First surface of a swept sphere, plus coordinates along its skin."""
    # Densely sample inside a moving, bounded tile. The front sheet is
    # the upper envelope of the sphere depths along the spline.
    z = np.full(x.shape, -4.0, F)
    length = np.zeros_like(z)
    across = np.zeros_like(z)
    guide = CubicSpline(np.arange(len(SPINE)), SPINE, bc_type="natural")
    for t in np.linspace(0, len(SPINE) - 1, 218):
        cx, cy, cz, r = guide(t)
        x0, x1 = np.searchsorted(x[0], [cx - r, cx + r])
        y0, y1 = np.searchsorted(-y[:, 0], [-cy - r, -cy + r])
        sl = np.s_[y0:y1, x0:x1]
        u, v = x[sl] - cx, y[sl] - cy
        height = r * r - u * u - v * v
        d = cz + np.sqrt(np.maximum(0, height))
        hit = (d > z[sl]) & (height > 0)
        z[sl][hit] = d[hit]
        length[sl][hit] = t
    # Fit the continuous envelope between samples. Otherwise the spots
    # advance in little stair steps around every bend in the neck.
    visible = z > -3
    t = length[visible].astype(float)
    for _ in range(3):
        cx, cy, cz, r = guide(t).T
        dx, dy, dz, dr = guide(t, 1).T
        ax, ay, az, ar = guide(t, 2).T
        u, v = x[visible] - cx, y[visible] - cy
        depth = np.sqrt(np.maximum(1e-8, r * r - u * u - v * v))
        projection = r * dr + u * dx + v * dy
        curvature = ar * r + dr * dr + u * ax + v * ay - dx * dx - dy * dy
        slope = dz + projection / depth
        second = az + curvature / depth - projection**2 / depth**3
        move = np.clip(slope / np.maximum(1e-5, -second), -0.06, 0.06)
        t = np.clip(t + move, 0, len(SPINE) - 1)
    cx, cy, cz, r = guide(t).T
    dx, dy = guide(t, 1).T[:2]
    u, v = x[visible] - cx, y[visible] - cy
    z[visible] = np.maximum(z[visible], cz + np.sqrt(np.maximum(0, r * r - u * u - v * v)))
    length[visible] = t
    across[visible] = (dx * v - dy * u) / (np.hypot(dx, dy) * r)
    return z, length, across


def snake(x, y):
    """A golden ball python. The little creature is just as surprised as we are."""
    z, along, across = coil(x, y)

    def mound(u, v, d, a, b, c):
        k = 1 - ((x - u) / a) ** 2 - ((y - v) / b) ** 2
        return np.where(k > 0, d + c * np.sqrt(np.clip(k, 0, 1)), -4.0)

    brow = mound(-0.068, 0.401, 0.136, 0.315, 0.286, 0.262)
    snout = mound(0.202, 0.309, 0.241, 0.254, 0.156, 0.153)
    cheeks = np.maximum(brow, snout)
    cheeks += 0.059 * np.maximum(0, 1 - abs(brow - snout) / 0.236) ** 2
    head = cheeks > z
    z = np.maximum(z, cheeks)
    # The eyes are separate glossy spheres with small amber irises.
    iris = np.full(x.shape, -4.0, F)
    eyes = [(0.220, 0.484, 0.258, 0.095), (-0.076, 0.479, 0.355, 0.134)]
    for u, v, d, r in eyes:
        iris = np.maximum(iris, mound(u, v, d, r, r, r))
    eye = iris > z
    z = np.maximum(z, iris)
    dy, dx = np.gradient(z, y[:, 0], x[0])
    nx, ny, nz = normalize(-dx, -dy, 1.0)
    key = np.clip(-0.475 * nx + 0.687 * ny + 0.583 * nz, 0, 1)
    rim = np.clip(0.704 * nx + 0.538 * ny - 0.328 * nz, 0, 1)
    # Irregular paired saddles. Reserve a light belly and an eye stripe.
    a = along * 1.82 + across * 0.52
    saddles = np.cos(np.pi * a) + 0.45 * np.sin(a * 4.83) - 2.7 * (across - 0.12) ** 2
    saddle = sstep(-0.13, 0.19, saddles) * sstep(0.69, 1.26, along)
    base = np.full((*x.shape, 3), [1.0, 0.526, 0.026], F)
    base += saddle[..., None] * [-0.57, -0.409, -0.009]
    cream = np.array([1.0, 0.864, 0.363], F)
    belly = sstep(-0.13, -0.61, across)
    base += belly[..., None] * (cream - base)
    base[head] = [1.0, 0.563, 0.033]
    smile = 0.224 + 0.077 * ((x - 0.323) / 0.481) ** 2
    jaw = head * (1 - sstep(smile - 0.008, smile + 0.008, y))
    base += jaw[..., None] * (cream - base)
    seam = np.exp(-(((y - smile) / 0.010) ** 2)) * head * sstep(-0.183, -0.110, x)
    base *= 1 - 0.94 * seam[..., None]
    for u, v in ((0.31, 0.34), (0.401, 0.35)):
        dot = np.exp(-(((x - u) / 0.019) ** 2 + ((y - v) / 0.012) ** 2))
        base *= 1 - 0.96 * dot[..., None]
    flecks = vnoise(87 * x, 83 * y, 94 * z)
    base *= (0.926 + 0.145 * flecks)[..., None]
    col = base * (0.26 + 0.859 * key)[..., None]
    # Contact shadow where the head leans across the neck and the raised
    # coil passes over the lower one.
    shadow = np.exp(-(((x + 0.21) / 0.253) ** 2) - ((y - 0.159) / 0.096) ** 2) * ~head
    shadow += np.exp(-(((y + 0.536 - 0.18 * x) / 0.09) ** 2) - (x / 0.56) ** 2) * (along < 6)
    col *= (1 - 0.52 * shadow)[..., None]
    col += base * rim[..., None] * [0.68, 0.31, 0.158]
    shine = np.maximum(0, -0.218 * nx + 0.359 * ny + 0.895 * nz) ** 63
    col += 0.22 * shine[..., None]
    col[eye] = [0.006, 0.003, 0.003]
    for u, v, d, r in eyes:
        ix, iy = (x - u) / r, (y - v) / r
        ir = np.hypot(ix - 0.181, iy - 0.150)
        iris = sstep(0.61, 0.86, ir) * sstep(1.01, 0.94, np.hypot(ix, iy)) * eye
        col += iris[..., None] * np.clip(0.68 - 0.47 * iy, 0, 1)[..., None] * [0.42, 0.25, 0.036]
        glint = np.exp(-(((ix + 0.21) / 0.225) ** 4 + ((iy - 0.39) / 0.255) ** 4))
        dot = np.exp(-(((ix - 0.18) / 0.085) ** 2 + ((iy - 0.22) / 0.091) ** 2))
        col += ((2.8 * glint + dot) * eye)[..., None]

    # A forked pink tongue traces three rounded segments.
    def line(a, b, r):
        ax, ay = a
        u, v = x - ax, y - ay
        vx, vy = b[0] - ax, b[1] - ay
        t = np.clip((u * vx + v * vy) / (vx * vx + vy * vy), 0, 1)
        return sstep(r + 0.007, r - 0.007, np.hypot(u - t * vx, v - t * vy))

    fork = (0.542, 0.177)
    tongue = np.maximum.reduce(
        (
            line((0.371, 0.229), fork, 0.018),
            line(fork, (0.669, 0.201), 0.011),
            line(fork, (0.644, 0.106), 0.010),
        )
    )
    col += tongue[..., None] * ([1.38, 0.139, 0.232] - col)
    return col, np.maximum((z > -3).astype(F), tongue)


def ruby(x, y):
    """The silhouette and outward normal of a rounded falling drop."""
    u = x - 0.055 * np.maximum(0, y) ** 1.77
    t = np.clip((y - 0.22) / 1.91, 0, 1)
    bottom = np.sqrt(np.maximum(0, 1 - y * y))
    top = 0.9755 * (1 - t) ** 1.38 * (1 + 0.94 * t)
    radius = np.where(y < 0.22, bottom, top)
    z = np.sqrt(np.maximum(0, radius * radius - u * u))
    slope = 0.9755 / 1.91 * (1 - t) ** 0.38 * (1.38 * (1 + 0.94 * t) - 0.94 * (1 - t))
    normal_y = np.where(y < 0.22, y, radius * slope)
    nx, ny, nz = normalize(u, normal_y, z)
    mask = (abs(u) < radius) & (y >= -1) & (y <= 2.13)
    return mask, nx, ny, nz


def draw(x, y):
    """RGB and coverage in drop coordinates. Positive y points upwards."""
    mask, nx, ny, nz = ruby(x, y)
    # The red medium transmits more light near its circular edge.
    wall = (1 - nz) ** 1.68
    glaze = 0.49 + 0.48 * ny - 0.17 * nx
    col = np.full((*x.shape, 3), [0.124, 0.001, 0.008], F)
    col += glaze[..., None] * [0.286, 0.005, 0.011]
    col += wall[..., None] * [1.37, 0.025, 0.059]
    col += np.exp(-(((ny + 0.739) / 0.219) ** 2))[..., None] * [0.591, 0.029, 0.015]
    # Weak refraction magnifies the centre. Both screen axes stay monotone.
    body, coverage = snake(x * (0.924 + 0.067 * x * x), y * (0.924 + 0.067 * y * y))
    col += coverage[..., None] * (body * np.array([1.09, 0.935, 0.846], F) + [0.036, 0.004, 0.014] - col)
    for u, v, r in (
        (0.547, 0.37, 0.042),
        (0.493, 0.516, 0.067),
        (0.366, 0.739, 0.034),
        (0.333, 0.871, 0.047),
        (0.261, 1.154, 0.021),
        (-0.632, 0.231, 0.028),
        (-0.613, 0.357, 0.042),
        (-0.326, 0.829, 0.024),
    ):
        a, b = (x - u) / r, (y - v) / r
        edge = np.hypot(a, b)
        col *= 1 - 0.314 * sstep(1.04, 0.73, edge)[..., None]
        ring = np.exp(-(((edge - 0.838) / 0.126) ** 2)) * (0.334 + 0.229 * a)
        sparkle = np.exp(-(((a + 0.318) / 0.329) ** 2 + ((b - 0.425) / 0.255) ** 2))
        col += (ring + sparkle)[..., None] * [1.73, 0.821, 0.687]
    # Reflections of a long stripbox, a blue window and a white floor.
    rx, ry, rz = 2 * nx * nz, 2 * ny * nz, 2 * nz * nz - 1
    key = np.exp(-(((rx + 0.925) / 0.106) ** 4 + ((ry - 0.376) / 0.417) ** 4 + ((rz - 0.052) / 0.227) ** 4))
    col += key[..., None] * [1.67, 0.921, 0.82]
    kick = np.exp(-(((ry - 0.26) / 0.527) ** 4 + ((rz + 0.568) / 0.103) ** 2)) * sstep(0.3, 0.68, rx)
    col += kick[..., None] * [0.89, 0.828, 1.58]
    glint = np.exp(-(((nx + 0.371) / 0.079) ** 2) - ((ny - 0.541) / 0.053) ** 2)
    col += glint[..., None] * [2.12, 1.86, 1.68]
    floor = np.exp(-(((ry + 0.613) / 0.189) ** 2) - ((rx - 0.184) / 0.558) ** 2) * sstep(-0.278, -0.694, rz)
    col += floor[..., None] * [1.16, 0.592, 0.237]
    col += wall[..., None] * [0.338, 0.082, 0.051]
    return np.maximum(0, col), mask
