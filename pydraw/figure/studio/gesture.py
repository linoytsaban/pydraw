"""A raised palm at the front of the portrait, with jointed fingers.

The hand uses a local orthographic camera. Lengths are fractions of the
frame width, y points down, and positive depth is towards the viewer.
The surface is merged with the sitter before the lens and medium passes.
"""

import numpy as np

from .field import F, ell, rcone, smin, normalize, sstep, vnoise

# Each ray of the fan starts at a knuckle and ends at a fingertip.
# The four pairs describe the little, ring, middle and index fingers.
NATURAL = (
    (0.115, 0.566, 0.050, 0.379),
    (0.177, 0.519, 0.142, 0.274),
    (0.245, 0.503, 0.257, 0.221),
    (0.308, 0.527, 0.396, 0.303),
)
# The deliberate extra digits are a visual joke in the investor demo.
EXTRA = (
    (0.105, 0.565, 0.047, 0.387),
    (0.150, 0.537, 0.108, 0.292),
    (0.194, 0.516, 0.180, 0.242),
    (0.240, 0.506, 0.264, 0.213),
    (0.287, 0.513, 0.346, 0.252),
    (0.331, 0.541, 0.423, 0.324),
)
WRIST = (0.181, 0.809, -0.030)
ELBOW = (0.085, 1.18, -0.171)
THUMB = ((0.270, 0.676, 0.007), (0.338, 0.662, 0.018), (0.391, 0.610, 0.044), (0.453, 0.586, 0.052))


def skeleton(digits, curl=0.0):
    """Three phalanges per finger with a slight bend towards the palm."""
    if digits not in (5, 7):
        raise ValueError("Use five digits, or seven for the pitch demo")
    fan = NATURAL if digits == 5 else EXTRA
    joints = []
    for i, (x, y, tip_x, tip_y) in enumerate(fan):
        base_r = (0.034 if digits == 5 else 0.026) * (0.86 if i == 0 else 1)
        side = 2 * i / (len(fan) - 1) - 1
        dx, dy = tip_x - x, tip_y - y
        root = (x, y, -0.005 - 0.016 * side**2)
        mid = (x + 0.461 * dx + 0.004, y + 0.454 * dy, 0.004)
        end = (x + 0.771 * dx + 0.003, y + 0.768 * dy, 0.011)
        tip = (tip_x, tip_y, 0.026 + 0.021 * side**2)
        bones = (root, mid, end, tip)
        if curl:
            # Flex forward at each joint. The little finger unfolds last.
            bent = [np.array(root)]
            for a, b, arc in zip(bones, bones[1:], (0.18, 0.78, 1.29)):
                x0, y0, z0 = np.subtract(b, a)
                angle = arc * curl * (0.94 - 0.20 * side)
                cs, sn = np.cos(angle), np.sin(angle)
                bent.append(bent[-1] + [x0, cs * y0 + sn * z0, -sn * y0 + cs * z0])
            bones = tuple(tuple(map(float, p)) for p in bent)
        joints.append((bones, np.array([1.04, 0.955, 0.810, 0.79]) * base_r))
    joints.append((THUMB, (0.060, 0.044, 0.034, 0.030)))
    return joints


def distance(x, y, z, joints):
    # The carpal arch flares out into a row of metacarpal heads. The
    # thumb has its own eminence, raised on the surface of the palm.
    palm = ell(x, y, z, (0.217, 0.651, -0.006), (0.136, 0.165, 0.058))
    palm = smin(palm, ell(x, y, z, (0.223, 0.577, -0.003), (0.136, 0.093, 0.063)), 0.039)
    palm = smin(palm, ell(x, y, z, (0.265, 0.707, 0.021), (0.069, 0.090, 0.063)), 0.036)
    palm = smin(palm, ell(x + 0.13 * (y - 0.7), y, z, (0.145, 0.691, 0.002), (0.060, 0.109, 0.067)), 0.035)
    palm = smin(palm, rcone(x, y, z, WRIST, ELBOW, 0.077, 0.110), 0.048)
    # A fluted sweater cuff sits above the forearm.
    sleeve = rcone(x, y, z, (0.139, 0.962, -0.079), ELBOW, 0.108, 0.141)
    sleeve = np.maximum(sleeve, 0.875 - y + 0.225 * (x - 0.150))
    sleeve = smin(sleeve, rcone(x, y, z, (0.126, 1.02, -0.105), ELBOW, 0.123, 0.135), 0.022)
    return fingers(x, y, z, palm, joints), sleeve


def phalanx(x, y, z, a, b, ra, rb, pad):
    """Taper along a bone, with a narrow neck at the distal joint."""
    dx, dy, dz = np.subtract(b, a)
    px, py, pz = x - a[0], y - a[1], z - a[2]
    along = np.clip((px * dx + py * dy + pz * dz) / (dx * dx + dy * dy + dz * dz), 0, 1)
    across = (px - along * dx) ** 2 + (py - along * dy) ** 2 + (pz - along * dz) ** 2
    radius = ra + (rb - ra) * along
    # Soft tissue fills the centre of each segment. A slight waist
    # leads into the knuckle or the last pad beneath the nail.
    mid = 4 * along * (1 - along)
    fullness = mid * (pad - 0.19 * (along - 0.37) ** 2)
    return np.sqrt(across) - radius * (1 + fullness)


def fingers(x, y, z, palm, joints):
    # Only evaluate bones near an expanded projection of their capsule.
    for points, r in joints:
        a, b, c, d = points
        left, right = min(a[0], d[0]) - 0.082, max(a[0], d[0]) + 0.082
        box = np.maximum.reduce((left - x, x - right, d[1] - 0.085 - y, y - a[1] - 0.099))
        test = box < palm + 0.014
        if not test.any():
            continue
        q = (x[test], y[test], z[test])
        ray = phalanx(*q, a, b, r[0], r[1], -0.028)
        ray = smin(ray, phalanx(*q, b, c, r[1], r[2], 0.015), 0.005)
        ray = smin(ray, phalanx(*q, c, d, r[2], r[3], 0.066), 0.0048)
        palm[test] = smin(palm[test], ray, 0.015 if r[0] < 0.046 else 0.031)
    return palm


def trace(x, y, joints, field=distance):
    """Find visible points only. Missing rays fall through to the original depth."""
    z = np.full(x.size, max(0.21, max(p[-1][2] for p, _ in joints) + 0.042), F)
    active = np.arange(x.size)
    hit = np.zeros(x.size, bool)
    for _ in range(74):
        if not active.size:
            break
        d = np.minimum(*field(x[active], y[active], z[active], joints))
        z[active] -= 0.86 * d
        hit[active[d < 0.00028]] = True
        active = active[(d >= 0.00028) & (z[active] > -0.32)]
    return hit, z


def markings(x, y, joints):
    """Joint flexion creases, thenar fold and warm fingertip pads."""
    fold = np.zeros_like(x)
    heat = np.zeros_like(x)

    def line(y0, width):
        return np.exp(-(((y0 + 0.00034 * np.sin(427 * x)) / width) ** 2))

    for points, r in joints:
        tip = points[-1]
        heat += np.exp(-(((x - tip[0]) / r[-1]) ** 2) - ((y - tip[1]) / (r[-1] * 1.55)) ** 2)
        for i in (1, 2):
            p = points[i]
            dx, dy = points[i + 1][0] - p[0], points[i + 1][1] - p[1]
            angle = np.arctan2(dx, -dy)
            cs, sn = np.cos(angle), np.sin(angle)
            across = (x - p[0]) * cs + (y - p[1]) * sn
            high = (y - p[1]) * cs - (x - p[0]) * sn
            u = across / r[i]
            dist = high + 0.006 - 0.0027 * u * u
            fold += np.exp(-((u / 0.775) ** 4)) * (line(dist, 0.00144) + 0.39 * line(dist - 0.004, 0.00113))
    # Shallow satellite lines join the principal creases diagonally.
    fold += (
        0.29
        * line(y - 0.601 + 0.35 * (x - 0.18) + 1.39 * (x - 0.240) ** 2, 0.0011)
        * np.exp(-(((x - 0.17) / 0.079) ** 4))
    )
    fold += (
        0.24
        * line(y - 0.704 - 0.67 * (x - 0.158) + 2.0 * (x - 0.152) ** 2, 0.0014)
        * np.exp(-(((x - 0.142) / 0.060) ** 4))
    )
    fold += 0.36 * line(y - 0.821 - 0.20 * (x - 0.180), 0.0014) * np.exp(-(((x - 0.176) / 0.068) ** 4))
    fold += line(y - 0.583 + 0.19 * (x - 0.21) + 1.93 * (x - 0.217) ** 2, 0.0019) * np.exp(
        -(((x - 0.20) / 0.113) ** 4)
    )
    fold += line(y - 0.623 + 0.45 * (x - 0.242) + 1.66 * (x - 0.224) ** 2, 0.0022) * np.exp(
        -(((x - 0.231) / 0.103) ** 4)
    )
    fold += line(x - 0.220 - 8.1 * (y - 0.698) ** 2, 0.0020) * np.exp(-(((y - 0.69) / 0.080) ** 4))
    fold += 0.74 * line(y - 0.805 - 0.20 * (x - 0.180), 0.0022) * np.exp(-(((x - 0.181) / 0.069) ** 4))
    return np.clip(fold, 0, 1), np.clip(heat, 0, 1)


def raised(g, head, digits=5, *, lift=1.0, tilt=0.0, curl=0.0):
    """Merge the palm into a capture. Tilt rotates clockwise in radians.

    Lift 0 puts the hand below the frame. A small overshoot is allowed.
    Curl 1 bends the fingers towards the viewer, 0 holds them open.
    """
    joints = skeleton(digits, curl)
    height, width = g["depth"].shape
    g["hand"] = np.zeros_like(g["hit"])
    cs, sn = F(np.cos(tilt)), F(np.sin(tilt))
    # Map the rays into the wrist frame before evaluating the field.
    cx, cy = WRIST[:2]
    u = (np.arange(width, dtype=F) + 0.5) / width - cx - 0.056 * (1 - lift)
    v = (np.arange(height, dtype=F)[:, None] + 0.5) / height - cy - 0.904 * (1 - lift)
    x, y = cx + cs * u + sn * v, cy - sn * u + cs * v
    rows, cols = np.nonzero((x > -0.07) & (x < 0.5) & (y > 0.155) & (y < 1.34))
    if not rows.size:
        return
    paint(g, head, joints, x[rows, cols], y[rows, cols], rows, cols, cs=cs, sn=sn)


def paint(g, head, joints, x, y, rows, cols, *, cs=1.0, sn=0.0, field=distance, detail=markings):
    """Trace and light any jointed hand in the foreground camera."""
    hit, z = trace(x, y, joints, field)
    if not hit.any():
        return
    x, y, z = (v[hit] for v in (x, y, z))
    index = (rows[hit], cols[hit])
    palm, cuff = field(x, y, z, joints)
    sleeve = cuff < palm
    # Differentiate the exact surface, including curved fingertip caps.
    eps = 0.00037
    nx = ny = nz = 0.0
    for a, b, c in ((1, -1, -1), (-1, -1, 1), (-1, 1, -1), (1, 1, 1)):
        d = np.minimum(*field(x + a * eps, y + b * eps, z + c * eps, joints))
        nx, ny, nz = nx + a * d, ny - b * d, nz + c * d
    nx, ny, nz = normalize(nx, ny, nz)
    # Sample the neighbouring field along the normal. The finger webs
    # and the hollow of a cupped hand receive less of the room's light.
    cavity = np.zeros_like(z)
    for h, weight in ((0.008, 0.25), (0.029, 0.21), (0.073, 0.18)):
        d = np.minimum(*field(x + nx * h, y - ny * h, z + nz * h, joints))
        cavity += weight * np.clip(1 - d / h, 0, 1.35)
    occlusion = np.clip(1 - cavity, 0.27, 1)
    # Perturb the surface normal with the slope of the flexion lines.
    # Creases stay in the wrist's frame as the palm lifts and rotates.
    fold, tips = detail(x, y, joints)
    fold[sleeve] = 0
    front = (0.291 * nz**2) * (~sleeve)
    dx = detail(x + 0.00065, y, joints)[0] - detail(x - 0.00065, y, joints)[0]
    dy = detail(x, y + 0.00065, joints)[0] - detail(x, y - 0.00065, joints)[0]
    nx, ny, nz = normalize(nx + front * dx, ny - front * dy, nz)
    nx, ny = cs * nx + sn * ny, -sn * nx + cs * ny
    side = head.light_side
    # Self-shadow between spread fingers and at the thumb-web.
    shadow = np.ones_like(z)
    dx, dy = cs * side * 0.71 - sn * 0.50, -sn * side * 0.71 - cs * 0.50
    for t in (0.009, 0.021, 0.042, 0.074, 0.135):
        dist = np.minimum(*field(x + dx * t, y + dy * t, z + 0.55 * t, joints))
        shadow = np.minimum(shadow, sstep(-0.02, 0.48, dist / t))
    grain = vnoise(x * 262, y * 261, z * 267) - 0.5
    grain += 0.86 * (vnoise(x * 34, y * 27, z * 42) - 0.5)
    warm = vnoise(x * 16, y * 18, z * 15 + head.seed % 167) - 0.5
    tint = 0.282 + 0.59 * tips + 0.141 * np.sin(17 * x + 3 * y) + 0.42 * warm
    # The palm and fingertip pads carry less pigment than the forearm.
    pad = sstep(0.814, 0.733, y) * (0.56 + 0.44 * nz)
    lift = sstep(0.34, 0.042, head.skin.mean()) * pad
    albedo = head.skin + lift[:, None] * [0.104, 0.046, 0.038]
    albedo *= 1 + tint[:, None] * np.array([0.107, -0.277, -0.198], F)
    albedo *= (1 - 0.32 * fold + 0.163 * grain + 0.079 * warm)[:, None]
    rib = np.sin(985 * (x + 0.248 * y))
    albedo[sleeve] = head.cloth * (1.0 + 0.14 * rib[sleeve] + 0.28 * grain[sleeve])[:, None]
    light = side * 0.682 * nx + 0.508 * ny + 0.576 * nz
    fill = -side * 0.838 * nx + 0.08 * ny + 0.49 * nz
    diffuse = (0.79 * shadow + 0.21) * np.clip((light + 0.26) / 1.26, 0, 1)
    wet = np.clip(0.395 * nx * side + 0.307 * ny + 0.87 * nz, 0, 1) ** 33
    sheen = wet * 0.030 * (1 + 0.61 * grain) * shadow * (1 - 0.56 * fold)
    color = albedo * (diffuse[:, None] * [1.20, 1.11, 1.0] + [0.079, 0.076, 0.092])
    color += albedo * (0.5 + 0.5 * fill[:, None]) * [0.143, 0.164, 0.214]
    color += albedo * np.maximum(0.2 - 0.5 * ny[:, None], 0) * [0.17, 0.11, 0.098]
    color *= (occlusion**1.11)[:, None]
    color += sheen[:, None]
    data = dict(
        color=color,
        albedo=albedo,
        normal=np.stack([nx, ny, nz], axis=1),
        mat=np.where(sleeve, 3.0, 0.0),
        features=0.74 * fold,
        hit=True,
        light=light * shadow,
        shadow=shadow,
        ao=occlusion * (0.87 + 0.13 * shadow),
        spec=sheen,
        depth=4.072 - z,
        local=0.0,
    )
    for key in ("fringe", "beard", "fibres", "lens", "lashes", "iris", "lip"):
        if key in g:
            g[key][index] = 0.0
    for key, value in data.items():
        g[key][index] = value
    g["hand"][index] = True
