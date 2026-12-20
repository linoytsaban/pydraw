"""Scalp, guide locks, and growth direction in the rotating head frame."""

import numpy as np
from .field import F, ell, rcone, smin, smax, sstep, vnoise

# Centre and radii of the cranium. The cap is also constrained by the
# forehead, which extends just beyond this ellipsoid above the brow ridge.
CENTRE = (0.0, 0.126, -0.075)
RADII = (0.325, 0.427, 0.424)
TEMPLE = 1.14  # radians from the midline
KNOT = (0.039, 0.558, -0.236)  # top bun, above and behind the crown


def make_locks(head):
    """Let clumps leave the cap tangentially and fall under their own weight."""
    if head.hair == "braids":
        from .plaits import gather

        return gather(head)
    if head.hair == "ponytail":
        return ponytail(head)
    if head.hair not in ("long", "bob"):
        return []
    rng = np.random.default_rng(head.seed + 11)
    long = head.hair == "long"
    locks = []

    def root(theta, height, offset):
        fraction = (height - CENTRE[1]) / RADII[1]
        r = np.sqrt(1 - fraction * fraction)
        return np.array(
            [
                (RADII[0] + offset) * r * np.sin(theta),
                height,
                CENTRE[2] + (RADII[2] + offset) * r * np.cos(theta),
            ]
        )

    for side in (-1, 1):
        # Follow a curved part into the temples. The innermost lock sits
        # in front of the ear, then arcs back towards the jaw.
        count = 14
        for i in range(count):
            f = (i + rng.uniform(0.25, 0.75)) / count
            theta = side * (0.96 + f * (np.pi - 0.96))
            offset = rng.uniform(0.007, 0.031)
            p0 = root(theta, 0.345 + rng.uniform(-0.04, 0.038), 0.009)
            p1 = root(theta + side * 0.078, 0.148, offset)
            p2 = root(theta + side * 0.092, -0.035, offset + 0.018)
            pull = rng.uniform(-0.012, 0.022)
            # Let the lock over the ear stand clear of the outer helix.
            ear = np.exp(-(((abs(theta) - 1.48) / 0.255) ** 2))
            p2[0] += side * (pull + 0.024 * ear)
            p2[2] += 0.038
            length = rng.uniform(0.85, 1.12) if long else 0.316 + 0.065 * (1 - f) + rng.uniform(-0.037, 0.029)
            p3 = p2.copy()
            p3[1] = -length * (0.55 if long else 0.72)
            p3[0] += side * (rng.uniform(-0.021, 0.025) + (0.016 if i < 4 else 0))
            p3[2] += rng.uniform(-0.016, 0.067)
            end = p3.copy()
            end[1] = -length
            end[0] += side * (rng.uniform(0.016, 0.065) if long else rng.uniform(-0.065, 0.007))
            end[2] += rng.uniform(-0.017, 0.046)
            if not long:
                end[2] += 0.095 * f
            base = rng.uniform(0.84, 1.10)
            radius = (
                np.array([0.025, 0.042, 0.052, 0.060 if long else 0.040, 0.013 if long else 0.007], F) * base
            )
            locks.append((np.stack([p0, p1, p2, p3, end]).astype(F), radius))
        # Thin shorter layers frame the cheek. Use unequal lengths at the
        # two temples so a face is still legible through a moving silhouette.
        for i in range(3):
            fraction = i / 3
            theta = side * (0.897 + 0.12 * fraction + 0.22 * side * head.part)
            p0 = root(theta, 0.320, 0.025)
            p1 = root(theta + side * 0.080, 0.194, 0.042)
            p2 = root(theta + side * 0.13, 0.038, 0.041)
            end = p2.copy()
            end[0] -= side * rng.uniform(0.003, 0.045)
            end[1] = -0.16 - 0.17 * fraction - rng.uniform(0.015, 0.069)
            end[2] += rng.uniform(-0.021, 0.055)
            radius = np.array([0.011, 0.024, 0.021, 0.003], F)
            locks.append((np.stack([p0, p1, p2, end]).astype(F), radius))
    return locks


def ponytail(head):
    """Tie on the occiput, lifted arc, gravity-drawn tail."""
    rng = np.random.default_rng(head.seed + 97)
    side = 1 if head.part < 0 else -1
    locks = []
    for i in range(11):
        angle = 2 * np.pi * i / 11
        dx, dz = np.sin(angle), np.cos(angle)
        end_y = rng.uniform(-0.85, -0.51)
        pts = np.array(
            [
                (0.036 * dx, 0.295, -0.469 + 0.031 * dz),
                (0.072 * dx, 0.365, -0.572 + 0.061 * dz),
                (0.074 * dx, 0.139, -0.626 + 0.069 * dz),
                (side * 0.083 + 0.061 * dx, -0.196, -0.542 + 0.070 * dz),
                (side * 0.175 + 0.047 * dx, end_y, -0.421 + 0.056 * dz),
            ],
            F,
        )
        locks.append((pts, np.array([0.043, 0.061, 0.070, 0.047, 0.006], F)))
    return locks


def locks_sdf(head, x, y, z):
    """Direct counterpart of the two-level volume used during tracing."""
    d = np.full_like(x, 9.0)
    for pts, r in head.locks:
        if x.ndim != 1 or x.size < 3840:
            for a, b, ra, rb in zip(pts, pts[1:], r, r[1:]):
                d = smin(d, rcone(x, y, z, a, b, ra, rb), 0.030)
            continue
        # Once a nearby lock has been found, an entire guide can miss
        # the smooth union. Every cone lies in its endpoint box padded
        # by the maximum radius. Distance only decreases as we merge.
        lo, hi = pts.min(axis=0), pts.max(axis=0)
        pad = d + (0.03001 + r.max())
        active = (x >= lo[0] - pad) & (x <= hi[0] + pad) & (z >= lo[2] - pad) & (z <= hi[2] + pad)
        idx = np.flatnonzero(active)
        if not idx.size:
            continue
        u, v, w, q = x[idx], y[idx], z[idx], d[idx]
        for a, b, ra, rb in zip(pts, pts[1:], r, r[1:]):
            q = smin(q, rcone(u, v, w, a, b, ra, rb), 0.030)
        d[idx] = q
    return d


def wave_phase(head, x, y, z):
    if head.curls:
        return 28 * y + 21 * z + 1.6 * np.sign(x) + head.seed % 7
    return 14 * y + 9 * z + 1.2 * np.sign(x) + 0.65 * np.sin(14 * x + 5 * y) + head.seed % 7


def hairline(head, x, y, z):
    """Recede at the temple, dip in front of the ear and round the nape."""
    turn = np.arctan2(x, z - CENTRE[2])
    az = np.abs(turn)
    high = head.sex == "m"
    v = np.sin(19 * x + 0.61 * (head.seed % 39))
    notch = 0.011 * np.exp(-(((x + 0.025 * v) / 0.052) ** 2))
    edge = 0.326 + 0.011 * high + 0.009 * v - notch
    edge += head.p["hairline"] * sstep(1.044, 0.485, az)
    edge += (0.012 * high + 0.033 * head.p["age"]) * sstep(0.15, 0.58, az)
    edge += head.p["age"] * (0.016 + 0.028 * high) * sstep(0.95, 0.64, az)
    edge -= (0.041 - 0.017 * high) * sstep(0.16, 0.63, az)
    edge -= (0.178 + 0.010 * high) * sstep(0.59, TEMPLE, az)
    # A narrow, tapered sideburn just before the ear.
    edge -= (0.091 + 0.016 * high) * np.exp(-(((az - 1.225) / 0.148) ** 2))
    edge -= 0.039 * sstep(1.23, 1.54, az)
    edge -= 0.247 * sstep(1.50, 2.27, az)
    # Break the outline into small groups of roots. Keep this smooth
    # enough that a grazing ray cannot skip a ridge near a temple.
    edge += 0.0058 * np.sin(12 * turn + 0.44 * (head.seed % 33)) + 0.003 * np.sin(34 * turn + 0.73 * turn**2)
    edge += 0.0016 * np.sin(91 * turn + 3 * np.sin(14 * turn))
    if head.fringe == "side" and head.hair in ("ponytail", "bun"):
        # The heavier bank of a side part crosses the forehead on a slant.
        across = (x - head.part) * (-1 if head.part > 0 else 1)
        long_bank = sstep(-0.018, 0.31, across)
        edge -= 0.043 * long_bank * sstep(1.04, 0.42, az)
        edge += (vnoise(39 * x, 21 * z, head.seed % 53) - 0.5) * 0.020
    if head.fringe == "full":
        # The curtain splits into narrow tapered pieces over the brow.
        comb = vnoise(x * 67, x * 7, head.seed % 109)
        fringe = 0.183 + 0.014 * np.cos(16 * x) + 0.028 * (comb - 0.5)
        fringe += 0.006 * np.sin(132 * x + 3 * np.sin(37 * x))
        edge += sstep(0.96, 0.68, az) * (fringe - edge)
    if head.curls:
        edge -= 0.011 + 0.013 * np.sin(76 * x + 24 * z)
    return edge


def cap(head, x, y, z, skin_d, edge=None):
    """Thicken the scalp from the hairline to the crown in head units."""
    skull = ell(x, y, z, CENTRE, RADII)
    # The pinna belongs to the skin but is not part of the scalp.
    margin = 0.016
    if head.hair == "buzz":
        # A short cut follows the brow and temple under the hairline.
        # The blended forehead lies in front of the cranial ellipsoid.
        margin += 0.057 * sstep(0.099, 0.249, y)
    scalp = smax(skin_d, skull - margin, 0.010)
    if edge is None:
        edge = y - hairline(head, x, y, z)
    top = sstep(0.102, 0.487, y)
    phase = head.seed % 91
    n = vnoise(34 * x, 8 * y, 24 * z + phase) - 0.5
    if head.curls:
        # Small compressed clumps stand out from a softer layer of curls.
        clump = vnoise(19 * x, 17 * y, 20 * z + phase)
        tuft = vnoise(49 * x, 42 * y, 49 * z + phase)
        bulk = 0.089 + 0.029 * top + 0.072 * (clump - 0.52) + 0.028 * (tuft - 0.5)
        thickness = bulk * (0.39 + 0.61 * sstep(-0.011, 0.138, edge))
        edge += 0.052 * (clump - 0.5)
    elif head.hair == "buzz":
        thickness = (0.006 + 0.010 * top + 0.004 * n) * (0.18 + 0.82 * sstep(-0.002, 0.072, edge))
    else:
        cropped = head.hair == "short"
        crown = 0.030 if cropped else 0.028
        part = x - head.part - 0.050 * (z - 0.085)
        division = np.exp(-((part / 0.031) ** 2)) * sstep(-0.23, 0.034, z)
        swept = -0.030 * np.tanh(8 * head.part) * np.tanh(6 * x) * sstep(-0.21, 0.13, z)
        shape = 0.024 * (vnoise(14 * x, 7 * y, 14 * z + phase) - 0.5) + 0.008 * n
        # A lifted wave above the brow rolls into the side of a crop.
        if cropped:
            u = x + 0.105 * np.sign(head.part)
            sweep = y - 0.395 + 0.83 * u * u + 0.34 * (z - 0.21)
            shape += 0.065 * np.exp(-((u / 0.234) ** 4) - (sweep / 0.105) ** 2) * sstep(0.06, 0.223, z)
            shape += 0.006 * np.sin(57 * sweep + 7 * x) * sstep(0.22, 0.38, y) * top
        elif head.fringe == "side" and head.hair in ("ponytail", "bun"):
            # A loose roll over the temple, high on the outside and
            # falling away towards the part. Keep the crown fairly smooth.
            u = x * (-1 if head.part > 0 else 1)
            wave = y - 0.359 + 0.69 * np.maximum(0, u) ** 2
            roll = np.exp(-((wave / 0.124) ** 2)) * sstep(-0.20, 0.19, z)
            shape += (0.019 + 0.043 * sstep(-0.05, 0.18, u)) * roll
            shape += 0.008 * np.sin(66 * wave + 13 * u) * roll
            shape += 0.009 * np.cos(24 * y + 8 * z) * sstep(0.37, 0.18, y)
        elif head.wavy:
            shape += 0.021 * np.sin(20 * y + 5 * z + 0.96 * np.sign(x)) * sstep(0.535, 0.28, y)
        thickness = (0.015 if cropped else 0.038) + (crown + swept - 0.017 * division) * top + shape
        thickness *= 0.19 + 0.81 * sstep(0.001, 0.115, edge)
        if head.fringe == "full":
            curtain = sstep(0.114, 0.298, z) * sstep(0.354, 0.184, y)
            thickness += curtain * (0.026 + 0.017 * sstep(0.0, 0.077, edge))
    # The outline at the nape follows the ears. A tapered crop leaves
    # soft sideburns rather than a hard horizontal shelf.
    if head.hair in ("short", "bun", "ponytail", "braids"):
        thickness *= 1 - 0.39 * sstep(0.035, -0.24, z) * sstep(0.16, -0.12, y)
    # The boundary is the intersection of the cap and an irregular cut.
    # Slow down the distance estimate where it crosses the steep temple.
    if head.hair == "buzz":
        # At the cut the shafts are shorter than the scalp offset used
        # for long hair. Preserve that taper through the intersection.
        return smax(scalp - thickness, -0.36 * edge + 0.003 * n, 0.005)
    base = smax(scalp - np.maximum(0.006, thickness), -0.52 * edge + 0.004 * n, 0.008)
    if head.hair == "bun":
        # Loops roll over the back of a gathered knot.
        knot = ell(x, y, z, KNOT, (0.170, 0.172, 0.164))
        phase = np.arctan2(y - KNOT[1], x - KNOT[0])
        loop = 0.008 * np.cos(12 * phase + 16 * z) + 0.013 * n
        base = smin(base, knot + loop, 0.033)
    return base


def distance(head, x, y, z, skin_d, surface_grid=None, limit=None):
    if head.hair == "none":
        return np.full_like(x, 9.0)
    if limit is None or head.hair == "bun":
        result = cap(head, x, y, z, skin_d)
    else:
        # The cap is the intersection of a thickened cranium and the
        # hairline cut. Bound the cut below the strongest clump noise.
        # Keep the full blend band when long locks meet the cap.
        edge = y - hairline(head, x, y, z)
        margin = 0.52 * (0.052 * 0.48 if head.curls else 0.0) + 0.002
        slope = 0.36 if head.hair == "buzz" else 0.52
        possible = (-slope * edge - margin) < limit + (0.027 if head.locks else 0.0)
        if possible.all():
            result = cap(head, x, y, z, skin_d, edge)
        elif possible.any():
            samples = cap(head, x[possible], y[possible], z[possible], skin_d[possible], edge[possible])
            # Preserve any promotion due to the part angle or hair colour.
            result = np.full(x.shape, 9.0, dtype=samples.dtype)
            result[possible] = samples
        else:
            result = np.full_like(x, 9.0)
    if not head.locks:
        return result
    # The guides begin below the crown. Skip the surrounding empty space.
    if head.hair == "braids":
        tree = head.weave[0]
        bound = (
            np.maximum.reduce(
                [
                    x - tree.maxes[0],
                    tree.mins[0] - x,
                    y - tree.maxes[1],
                    tree.mins[1] - y,
                    z - tree.maxes[2],
                    tree.mins[2] - z,
                ]
            )
            - 0.071
        )
    elif head.hair == "ponytail":
        bound = ell(x, y, z, (0, -0.20, -0.54), (0.43, 0.93, 0.35))
    else:
        bound = ell(x, y, z, (0, -0.27, -0.10), (0.61, 0.995, 0.61))
    use = bound < 0.072
    if not use.any():
        return result
    u, v, w = x[use], y[use], z[use]
    if head.wavy:
        # The angular phase changes between neighbouring clumps.
        phase = wave_phase(head, u, v, w)
        bend = sstep(0.29, -0.102, v)
        u = u - 0.035 * bend * np.sin(phase)
        w = w - 0.023 * bend * np.cos(phase)
    if head.grid is not None:
        locks = head.grid(u, v, w)
    elif surface_grid is not None:
        # For a point already on a surface the hair can only affect its
        # class or normal inside the blend band. Use the grid as a broad
        # phase and still evaluate every nearby cone analytically.
        locks = surface_grid(u, v, w)
        near = locks < 0.048
        if near.any():
            locks[near] = locks_sdf(head, u[near], v[near], w[near])
    else:
        locks = locks_sdf(head, u, v, w)
    if head.hair in ("long", "bob"):
        # Softer underlayer between separated locks above the ear.
        inner = ell(np.abs(x[use]), v, z[use], (0.329, 0.002, -0.038), (0.059, 0.182, 0.123))
        locks = smin(locks, inner, 0.031)
    locks += 0.006 * (vnoise(u * 51, v * 6, w * 64) - 0.5)
    result[use] = smin(result[use], locks, 0.027)
    return result


def direction(head, x, y, z):
    """Smooth growth direction, shared between highlights and fine fibres."""
    crown = sstep(0.025, 0.465, y)
    part = x - head.part - 0.050 * (z - 0.085)
    side = np.tanh(part / 0.032)
    # The main sweep crosses the brow, rolls over each temple and falls.
    dx = side * crown * 1.36 + 0.079 * np.cos(19 * y + 12 * x)
    dy = -0.998 + 0.79 * crown
    dz = -0.84 * crown
    if head.hair in ("short", "buzz"):
        dz -= 0.22
        dy += 0.60 * crown
    if head.hair == "braids":
        dy -= 0.38 * crown
        dz -= 0.69
    if head.hair in ("bun", "ponytail"):
        dy += 1.4 * sstep(-0.36, 0.034, z)
        if head.fringe == "side":
            # Follow the part along the brow before curving up into the tie.
            fall = sstep(0.555, 0.270, y) * sstep(-0.027, 0.158, z)
            dy -= (0.765 + 0.525 * np.sin(8 * x) * side) * fall
            dy += 0.19 * np.sin(39 * y - 14 * z + 9 * x) * crown
        dz -= 0.56
        if head.hair == "bun":
            knot = sstep(-0.015, -0.092, z) * sstep(0.375, 0.543, y)
            dx += knot * ((y - KNOT[1]) * 6 - dx)
            dy += knot * (-x * 6 - dy)
    if head.fringe == "full":
        bangs = sstep(0.082, 0.295, z) * sstep(0.464, 0.285, y)
        dx += bangs * (0.24 * np.sin(22 * x) - dx)
        dy += bangs * (-1.0 - dy)
    if head.curls:
        twist = 73 * y + 21 * x + 53 * z
        dx += 0.87 * np.sin(twist)
        dy += 0.64 * np.cos(twist)
        dz += 0.65 * np.sin(twist + 1.27)
    if head.hair in ("long", "bob"):
        # Vary the angle of the hanging ends. Aim the bob under the jaw.
        ends = sstep(0.03, -0.36, y)
        if head.hair == "bob":
            dx -= 0.25 * np.sign(x) * sstep(-0.143, -0.377, y)
            dz += 0.21 * ends
        dx += 0.135 * ends * np.sin(14 * y + 28 * x + 16 * z)
    if head.wavy:
        fall = sstep(0.29, -0.102, y)
        phase = wave_phase(head, x, y, z)
        dx -= 0.49 * fall * np.cos(phase)
        dz += 0.32 * fall * np.sin(phase)
    # Neighbouring bundles drift apart and come back together down
    # a lock. The longitudinal frequencies are low enough to follow its
    # overall sweep. This same field controls pigment and reflection.
    if not head.curls:
        phase = head.seed % 37
        group = 0.58 * np.sin(43 * x + 19 * z + 2.0 * np.sin(12 * y + phase))
        group += 0.42 * np.sin(118 * x + 61 * z + 2.4 * np.sin(16 * y + phase))
        dx += 0.15 * group * (1 - 0.73 * crown)
        dy += 0.21 * crown * np.sin(41 * y + 18 * z + 1.6 * np.sin(17 * x + phase))
        dz += 0.17 * group + 0.108 * np.sin(19 * y - 24 * x + 31 * z)
    flow = np.stack([dx, dy, dz])
    if head.hair == "braids":
        from .plaits import direction as weave

        return weave(head, x, y, z, flow)
    return flow
