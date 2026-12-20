"""Three interlaced locks falling from the hairline onto the shoulders."""

import numpy as np
from scipy.interpolate import CubicSpline
from scipy.spatial import cKDTree
from .field import F, sstep


def gather(head):
    """Attach the root to the skull and let the ends settle on the coat."""
    sides = head.p["plaits"]
    rng = np.random.default_rng(head.seed + 6507)
    pieces = []
    for sign in sides:
        # The root follows the ear, but the bottom of a long braid is
        # carried by the shoulder. Interpolate in world coordinates.
        root = head.to_world(
            sign * np.array([0.287, 0.318, 0.323]),
            np.array([0.081, -0.035, -0.19]),
            np.array([-0.176, -0.189, -0.094]),
        )
        c, s = head.torso
        drift = rng.uniform(-0.037, 0.037)
        x = sign * np.array([0.316, 0.295 + drift, 0.282 + drift])
        z = np.array([0.058, 0.193, 0.239])
        shoulder = np.stack((c * x + s * z, [-0.424, -0.679, -0.886], -s * x + c * z), -1)
        points = np.vstack((root, shoulder))
        distance = np.cumsum(np.r_[0, np.linalg.norm(np.diff(points, axis=0), axis=1)])
        spline = CubicSpline(distance, points, bc_type="natural")
        t = np.linspace(0, 1, 75)
        arc = t * distance[-1]
        path = spline(arc)
        down = spline(arc, nu=1)
        down /= np.linalg.norm(down, axis=1, keepdims=True)
        across = np.cross(down, [-s, 0, -c])
        across /= np.maximum(1e-6, np.linalg.norm(across, axis=1, keepdims=True))
        normal = np.cross(down, across)
        start = sstep(0.08, 0.244, t)
        tie = sstep(0.759, 0.864, t)
        end = sstep(0.883, 1, t)
        aperture = (0.54 + 0.46 * start) * (1 - 0.768 * tie + 0.37 * end)
        taper = (1.285 - 0.258 * start) * (1 - 0.188 * t - 0.29 * tie - 0.31 * end)
        turns = 3.10 * distance[-1]
        phase = rng.uniform(0, 2 * np.pi)
        # Follow a figure eight across the moving frame. Three equal
        # phase offsets alternate which bundle lies over a crossing.
        for offset in range(3):
            angle = phase + offset * (2 * np.pi / 3) + 2 * np.pi * turns * np.maximum(0, t - 0.088)
            w = 0.058 * aperture * np.sin(angle)
            u = 0.036 * aperture * np.sin(2 * angle)
            strand = path + across * w[:, None] + normal * u[:, None]
            coords = np.stack(head.to_local(*strand.T), axis=-1)
            pieces.append((coords.astype(F), (0.031 * taper).astype(F)))

    # Keep tangent directions in the same coordinates as distance queries.
    # Dense samples give enough precision to comb across the crossings.
    knots, slopes, radii = [], [], []
    for pts, r in pieces:
        curve = CubicSpline(np.arange(len(pts)), pts)
        u = np.linspace(0, len(pts) - 1, (len(pts) - 1) * 4 + 1)
        knots.append(curve(u))
        slopes.append(curve(u, nu=1))
        radii.append(np.interp(u, np.arange(len(r)), r))
    slopes = np.vstack(slopes)
    slopes /= np.maximum(1e-8, np.linalg.norm(slopes, axis=1, keepdims=True))
    head.weave = (cKDTree(np.vstack(knots)), slopes.astype(F), np.concatenate(radii))
    return pieces


def direction(head, x, y, z, flow):
    tree, tangent, radii = head.weave
    mask = (np.abs(x) > 0.056) & (y < 0.156)
    if mask.any():
        q = np.stack([x[mask], y[mask], z[mask]], axis=-1)
        r, i = tree.query(q)
        blend = sstep(0.048, 0.001, r - radii[i]) * sstep(0.111, -0.024, y[mask])
        flow[:, mask] += blend * (tangent[i].T - flow[:, mask])
    return flow


def fibres(g, head):
    """Wrap fine hairs around each of the three moving bundles."""
    from .strands import tint

    rng = np.random.default_rng(head.seed + 8801)
    strokes = []
    for pts, r in head.locks:
        t = np.linspace(0, 1, len(pts))[None, :, None]
        n = 77
        theta = rng.uniform(0, 2 * np.pi, (n, 1, 1)) + rng.uniform(-3, 3, (n, 1, 1)) * t
        radial = np.concatenate((np.cos(theta), 0.18 * np.sin(theta), np.sin(theta)), axis=2)
        scale = rng.uniform(0.91, 1.128, (n, 1, 1))
        line = pts[None, :, :] + radial * r[None, :, None] * scale
        line += rng.normal(0, 0.0022, line.shape) * np.sin(np.pi * t)
        line += rng.uniform(-0.013, 0.013, (n, 1, 3)) * sstep(0.83, 1, t)
        strokes.append(line)
    return tint(g, head, np.concatenate(strokes), rng)
