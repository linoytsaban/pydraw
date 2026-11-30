"""Rig core (wave 15, people + animals lanes): the shared machinery an animator's rig needs, in pure numpy.

  rotations    rx / ry / rz / euler(pitch, yaw, roll) 3x3 matrices (model frame: x = the body's LEFT, y up, z forward)
  ik2          analytic 2-bone IK with a pole vector (shoulder-elbow-wrist, hip-knee-ankle, any limb of any species)
  Prim         a mass hung on the skeleton: ellipsoid (centre, 3 axes, radii, optional clip plane) or tube (a tapered
               capsule a->b, radius ra->rb, swept as spheres). Each carries a part name, a base colour (or a colour
               function of the model-space point), and an order key for ties.
  Camera       orthographic view of the model: yaw (turn of the body toward screen side f), pitch (looking down),
               scale (px per model unit), origin (screen point of the model origin). view(p) -> (X right, Y up, Z to
               the viewer); project -> screen (x, y down).
  raster       z-buffer rasteriser of the prims at SS samples per canvas pixel inside the figure's bbox ->
               Raster(z, normal (screen convention: x right, y DOWN, z to the viewer), prim index, coverage)
  composite    writes a Raster into a pydraw Canvas: cv.px (lit by the scene's Light), cv.ids, cv.part, cv.nbuf (the
               true normals, which formlight / craft.construct read), plus depth-edge inner contours.
  to_sdf       the same prims as pydraw3d sdf Parts (one rig, three outputs).

Units are free (the human rig uses standing height = 1). Rules only: no learned models, no image files."""
import math
import numpy as np


# ------------------------------------------------------------------------------------------------ rotations
def rx(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]], np.float64)


def ry(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]], np.float64)


def rz(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]], np.float64)


def euler(pitch=0.0, yaw=0.0, roll=0.0):
    """degrees. pitch > 0 bends forward (the +y axis tips toward +z), yaw > 0 turns toward the body's left (+x),
    roll > 0 tips the +y axis toward the body's left side (+x)."""
    return ry(math.radians(yaw)) @ rx(math.radians(pitch)) @ rz(-math.radians(roll))


def V(*a):
    return np.array(a, np.float64)


def unit(v):
    n = float(np.linalg.norm(v))
    return v / n if n > 1e-12 else v * 0


def ik2(a, target, l1, l2, pole):
    """2-bone IK: root a, bone lengths l1, l2, end goal `target`, the middle joint bends toward `pole` (a direction).
    Returns (mid, end). A goal out of reach is pointed at (the limb straightens, end on the line a->target)."""
    a, target, pole = np.asarray(a, float), np.asarray(target, float), np.asarray(pole, float)
    d = target - a
    dist = float(np.linalg.norm(d))
    u = unit(d) if dist > 1e-9 else V(0, -1, 0)
    reach = (l1 + l2) * .9995
    dist = min(max(dist, abs(l1 - l2) + 1e-6), reach)
    end = a + u * dist
    x = (l1 * l1 - l2 * l2 + dist * dist) / (2 * dist)
    hgt = math.sqrt(max(0.0, l1 * l1 - x * x))
    p = pole - u * float(np.dot(pole, u))
    if np.linalg.norm(p) < 1e-6:
        p = np.cross(u, V(1, 0, 0))
        if np.linalg.norm(p) < 1e-6:
            p = np.cross(u, V(0, 0, 1))
    p = unit(p)
    return a + u * x + p * hgt, end


def bezier(p0, p1, p2, t):
    return (1 - t) ** 2 * p0 + 2 * (1 - t) * t * p1 + t * t * p2


# ------------------------------------------------------------------------------------------------ masses
class Prim:
    """kind 'ell': c, axes (3x3, rows = unit axes in model space), r (3 radii); kind 'tube': a, b, ra, rb.
    clip: optional (n, d) in model space - only points with n.p >= d are solid (a hair cap above the hairline,
    a sleeve ending at the elbow). part: material part name (hair, skin, top, ...). col: rgb or fn(model point)->rgb.
    bias: added to depth in the z-test so a garment shell wins over the body it wraps (in model units)."""
    __slots__ = ("kind", "c", "axes", "r", "a", "b", "ra", "rb", "clip", "part", "col", "bias", "tag", "mark", "fn", "sm")

    def __init__(self, kind, part, col, c=None, axes=None, r=None, a=None, b=None, ra=None, rb=None, clip=None, bias=0.0,
                 tag=None, mark=None):
        self.kind, self.part, self.col = kind, part, col
        self.c = None if c is None else np.asarray(c, float)
        self.axes = np.eye(3) if axes is None else np.asarray(axes, float)
        self.r = None if r is None else np.asarray(r, float)
        self.a = None if a is None else np.asarray(a, float)
        self.b = None if b is None else np.asarray(b, float)
        self.ra, self.rb, self.clip, self.bias, self.tag, self.mark = ra, rb, clip, bias, tag, mark
        self.fn = None
        self.sm = False      # (wave 16 form) a tube lit with its analytic round-cone normal (no swept-sphere rings)


def sdfprim(part, col, fn, c, rad, **kw):
    """(wave 16 form) a mass given by its signed distance fn(model points (n, 3)) -> (n,) model units, bounded by the
    sphere (c, rad): sphere-traced only inside its own screen bbox, so smooth unions (the torso bean) cost little."""
    p = Prim("sdf", part, col, c=c, r=(rad, rad, rad), **kw)
    p.fn = fn
    return p


def ell(part, col, c, r, R=None, **kw):
    """ellipsoid with radii r = (rx, ry, rz) along the columns of rotation R (default: model axes)"""
    axes = np.eye(3) if R is None else np.asarray(R, float).T
    return Prim("ell", part, col, c=c, axes=axes, r=r, **kw)


def tube(part, col, a, b, ra, rb=None, **kw):
    return Prim("tube", part, col, a=a, b=b, ra=ra, rb=ra if rb is None else rb, **kw)


# ------------------------------------------------------------------------------------------------ camera
class Camera:
    """orthographic camera. yaw (deg): 0 = the body faces the viewer, 90 = profile facing screen side f (+1 right,
    -1 left). pitch (deg): > 0 looks down on the figure. scale: px per model unit; origin: screen point of model 0."""

    def __init__(self, yaw, f, pitch, scale, origin):
        self.f, self.scale, self.origin = f, float(scale), (float(origin[0]), float(origin[1]))
        # model -> view: the body's forward (+z) goes to (f sin yaw, 0, cos yaw); its left (+x) to (cos yaw, 0, -f sin yaw)
        y_ = math.radians(yaw)
        Rm = np.array([[math.cos(y_), 0, f * math.sin(y_)], [0, 1, 0], [-f * math.sin(y_), 0, math.cos(y_)]], np.float64)
        Rp = rx(math.radians(pitch))    # tip the scene's top toward the viewer = looking down on it (animals 19:14)
        self.R = Rp @ Rm

    def view(self, p):
        return self.R @ np.asarray(p, float)

    def to_screen(self, p):
        v = self.view(p)
        return self.origin[0] + v[0] * self.scale, self.origin[1] - v[1] * self.scale, v[2] * self.scale

    def dir_screen(self, d):
        """a model-space direction -> screen convention (x right, y down, z to the viewer)"""
        v = self.R @ np.asarray(d, float)
        return v[0], -v[1], v[2]


# ------------------------------------------------------------------------------------------------ raster
class Raster:
    pass


def _spheres_of_tube(p, cam):
    a, b = cam.view(p.a) * cam.scale, cam.view(p.b) * cam.scale
    ra, rb = p.ra * cam.scale, p.rb * cam.scale
    ln = float(np.linalg.norm(b - a))
    step = max(.25, min(ra, rb) * .3)
    n = max(1, int(math.ceil(ln / step)))
    ts = np.linspace(0, 1, n + 1)
    if p.sm:
        return [(a + (b - a) * t, ra + (rb - ra) * t, (a, b, ra, rb)) for t in ts]
    return [(a + (b - a) * t, ra + (rb - ra) * t) for t in ts]


def _cone_normal(XX, YY, z, ax):
    """the outward normal of a round cone a->b (ra->rb) at view points: radial direction tilted by the taper"""
    a, b, ra, rb = ax
    d = b - a
    ln = float(np.linalg.norm(d)) or 1e-9
    u = d / ln
    px, py, pz = XX - a[0], YY - a[1], z - a[2]
    t = px * u[0] + py * u[1] + pz * u[2]
    wx, wy, wz = px - u[0] * t, py - u[1] * t, pz - u[2] * t
    wn = np.sqrt(wx * wx + wy * wy + wz * wz) + 1e-9
    k = (rb - ra) / ln
    nx, ny, nz = wx / wn - u[0] * k, wy / wn - u[1] * k, wz / wn - u[2] * k
    nn = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-9
    return nx / nn, ny / nn, nz / nn, t


def raster(prims, cam, SS=2, pad=2, blend=0.0):
    """z-buffer the prims (screen px units, SS samples per px). Returns a Raster with the canvas-pixel bbox x0, y0 and
    per-sample z (larger = nearer), normal (screen convention), prim index (-1 = empty)."""
    ox, oy, s = cam.origin[0], cam.origin[1], cam.scale
    shapes = []   # (prim index, kind, data, screen bbox)
    for i, p in enumerate(prims):
        if p.kind == "tube":
            for sp in _spheres_of_tube(p, cam):
                c, r = sp[0], sp[1]
                if r <= 0:
                    continue
                shapes.append((i, "sph", sp, (c[0] - r, -c[1] - r, c[0] + r, -c[1] + r)))
        elif p.kind == "cone":
            a, b = cam.view(p.a) * s, cam.view(p.b) * s
            ra, rb = p.ra * s, p.rb * s
            rr = max(ra, rb)
            lo, hi = np.minimum(a, b) - rr, np.maximum(a, b) + rr
            shapes.append((i, "cone", (a, b, ra, rb), (lo[0], -hi[1], hi[0], -lo[1])))
        elif p.kind == "sdf":
            c = cam.view(p.c) * s
            r = float(p.r[0]) * s
            shapes.append((i, "sdf", (c, r), (c[0] - r, -c[1] - r, c[0] + r, -c[1] + r)))
        else:
            c = cam.view(p.c) * s
            A = (cam.R @ p.axes.T).T            # rows = the ellipsoid's axes in view space
            r = p.r * s
            ext = np.sqrt(((A * r[:, None]) ** 2).sum(0))   # half extents along view x, y, z
            shapes.append((i, "ell", (c, A, r), (c[0] - ext[0], -c[1] - ext[1], c[0] + ext[0], -c[1] + ext[1])))
    if not shapes:
        return None
    bx0 = min(b[3][0] for b in shapes) + ox
    by0 = min(b[3][1] for b in shapes) + oy
    bx1 = max(b[3][2] for b in shapes) + ox
    by1 = max(b[3][3] for b in shapes) + oy
    x0, y0 = int(math.floor(bx0)) - pad, int(math.floor(by0)) - pad
    x1, y1 = int(math.ceil(bx1)) + pad, int(math.ceil(by1)) + pad
    W, H = (x1 - x0) * SS, (y1 - y0) * SS
    if W <= 0 or H <= 0 or W * H > 6e6:
        return None
    keep = []
    Z = np.full((H, W), -np.inf, np.float32)
    Zb = np.full((H, W), -np.inf, np.float32)   # biased depth used for the test
    N = np.zeros((H, W, 3), np.float32)
    P = np.full((H, W), -1, np.int32)
    # sample centres in VIEW units (view x = (sx - ox), view y = -(sy - oy))
    for i, kind, data, bb in shapes:
        prim = prims[i]
        sx0 = max(0, int(math.floor((bb[0] + ox - x0) * SS)))
        sx1 = min(W, int(math.ceil((bb[2] + ox - x0) * SS)) + 1)
        sy0 = max(0, int(math.floor((bb[1] + oy - y0) * SS)))
        sy1 = min(H, int(math.ceil((bb[3] + oy - y0) * SS)) + 1)
        if sx1 <= sx0 or sy1 <= sy0:
            continue
        X = (np.arange(sx0, sx1) + .5) / SS + x0 - ox
        Y = -((np.arange(sy0, sy1) + .5) / SS + y0 - oy)
        XX, YY = np.meshgrid(X, Y)
        if kind == "sph":
            c, r = data[0], data[1]
            dx, dy = XX - c[0], YY - c[1]
            q = r * r - dx * dx - dy * dy
            hit = q >= 0
            if not hit.any():
                continue
            dz = np.sqrt(np.maximum(q, 0))
            z = c[2] + dz
            nx, ny, nz = dx / r, dy / r, dz / r
            if len(data) > 2:
                ax_ = data[2]
                cx, cy, cz, tt = _cone_normal(XX, YY, z, ax_)
                lnx = float(np.linalg.norm(ax_[1] - ax_[0]))
                mid = (tt > 0) & (tt < lnx)    # the caps keep the sphere normal
                nx, ny, nz = np.where(mid, cx, nx), np.where(mid, cy, ny), np.where(mid, cz, nz)
            if prim.clip is not None:
                pts = _model_pts(cam, XX, YY, z)
                ok = (pts @ np.asarray(prim.clip[0], float)) >= prim.clip[1]
                hit &= ok
        elif kind == "sdf":
            z, nx, ny, nz, hit = _sdf_hit(prim, cam, XX, YY, *data)
            if not hit.any():
                continue
        elif kind == "cone":
            fo = prim.mark if isinstance(prim.mark, (int, float)) else 0
            z, nx, ny, nz, hit = _cone_hit(XX, YY, *data, folds=fo)
            if prim.clip is not None:
                cn = np.asarray(prim.clip[0], float)
                ok = hit & ((_model_pts(cam, XX, YY, z) @ cn) >= prim.clip[1])
                zf, fx, fy, fz, hf = _cone_hit(XX, YY, *data, far=True, folds=fo)
                okf = hf & ((_model_pts(cam, XX, YY, zf) @ cn) >= prim.clip[1]) & ~ok
                # where the near wall is clipped away the inside of the far wall shows (a cape's lining)
                z = np.where(ok, z, zf)
                nx, ny, nz = np.where(ok, nx, -fx), np.where(ok, ny, -fy), np.where(ok, nz, -fz)
                hit = ok | okf
            if not hit.any():
                continue
        else:
            c, A, r = data
            # ray (X, Y, t) along +z toward the viewer; in ellipsoid coords u = diag(1/r) A (p - c)
            M = A / r[:, None]
            pz = M[:, 2]
            p0x, p0y = XX - c[0], YY - c[1]
            u0 = M[:, 0][None, None, :] * p0x[..., None] + M[:, 1][None, None, :] * p0y[..., None] - pz[None, None, :] * c[2]
            aa = float(pz @ pz)
            bb_ = 2 * (u0 @ pz)
            cc = (u0 * u0).sum(-1) - 1
            disc = bb_ * bb_ - 4 * aa * cc
            hit = disc >= 0
            if not hit.any():
                continue
            sq = np.sqrt(np.maximum(disc, 0))
            z = (-bb_ + sq) / (2 * aa)
            if prim.clip is not None:
                pts = _model_pts(cam, XX, YY, z)
                ok = (pts @ np.asarray(prim.clip[0], float)) >= prim.clip[1]
                zf = (-bb_ - sq) / (2 * aa)   # the far wall shows where the near one is clipped away (inside of a shell)
                ptsf = _model_pts(cam, XX, YY, zf)
                okf = (ptsf @ np.asarray(prim.clip[0], float)) >= prim.clip[1]
                z = np.where(ok, z, zf)
                hit &= ok | okf
            u = u0 + pz[None, None, :] * z[..., None]
            g = u @ M                                # gradient direction (unnormalised) = M^T u
            gn = np.sqrt((g * g).sum(-1)) + 1e-9
            nx, ny, nz = g[..., 0] / gn, g[..., 1] / gn, g[..., 2] / gn
            if prim.clip is not None:
                back = ~ok
                nx, ny, nz = np.where(back, -nx, nx), np.where(back, -ny, ny), np.where(back, -nz, nz)
        zb = z + prim.bias * s
        if blend:
            keep.append((i, sy0, sy1, sx0, sx1, hit, z.astype(np.float32), nx.astype(np.float32), (-ny).astype(np.float32),
                         nz.astype(np.float32)))
        sub = Zb[sy0:sy1, sx0:sx1]
        win = hit & (zb > sub)
        if not win.any():
            continue
        sub[win] = zb[win]
        Z[sy0:sy1, sx0:sx1][win] = z[win]
        nsub = N[sy0:sy1, sx0:sx1]
        nsub[..., 0][win] = nx[win]
        nsub[..., 1][win] = -ny[win]     # screen convention: y down
        nsub[..., 2][win] = nz[win]
        P[sy0:sy1, sx0:sx1][win] = i
    if blend and keep:
        # soft union (an SDF smooth-min seen through a z-buffer): where masses of the same material meet, their normals
        # blend by depth proximity, so a deltoid flows into the arm and the rib cage into the waist - a crease, not a seam
        k = blend * s
        grp = [_group(p) for p in prims]
        G = np.full((H, W), -1, np.int32)
        G[P >= 0] = np.array(grp, np.int32)[P[P >= 0]]
        acc = np.zeros((H, W, 3), np.float32)
        wsum = np.zeros((H, W), np.float32)
        for i, sy0, sy1, sx0, sx1, hit, z, nx, ny, nz in keep:
            zt = Z[sy0:sy1, sx0:sx1]
            m = hit & (G[sy0:sy1, sx0:sx1] == grp[i]) & np.isfinite(zt)
            if not m.any():
                continue
            w = np.where(m, np.exp(-np.clip(zt - z, 0, None) / k), 0).astype(np.float32)
            acc[sy0:sy1, sx0:sx1, 0] += w * nx
            acc[sy0:sy1, sx0:sx1, 1] += w * ny
            acc[sy0:sy1, sx0:sx1, 2] += w * nz
            wsum[sy0:sy1, sx0:sx1] += w
        has = wsum > 0
        nn = np.sqrt((acc ** 2).sum(-1)) + 1e-6
        for c in range(3):
            N[..., c] = np.where(has, acc[..., c] / nn, N[..., c])
    R = Raster()
    R.x0, R.y0, R.SS, R.Z, R.N, R.P, R.W, R.H = x0, y0, SS, Z, N, P, x1 - x0, y1 - y0
    return R


def _group(p):
    """masses that blend into each other: the same material part (skin with skin, shirt with shirt)"""
    if p.part == "mark":
        return -2 - id(p) % 1000
    return sum(ord(c) * (i + 1) for i, c in enumerate({"arm": "top"}.get(p.part, p.part)))


def _cone_hit(XX, YY, a, b, ra, rb, far=False, folds=0):
    """orthographic rays (X, Y, s) along +z against a truncated cone a->b (radius ra->rb, the b end capped by a disc):
    a skirt / dress / sleeve flare. Returns nearest z, normal (view, y up), hit mask."""
    ax = b - a
    ln = float(np.linalg.norm(ax)) or 1e-9
    u = ax / ln
    k = (rb - ra) / ln
    eu = float(u[2])
    q0x, q0y, q0z = XX - a[0], YY - a[1], -a[2]
    t0 = q0x * u[0] + q0y * u[1] + q0z * u[2]
    qe = q0z                                   # q0 . e (e = +z)
    q2 = q0x * q0x + q0y * q0y + q0z * q0z
    r0 = ra + k * t0
    A_ = 1 - eu * eu - k * k * eu * eu
    B_ = 2 * (qe - t0 * eu) - 2 * k * eu * r0
    C_ = q2 - t0 * t0 - r0 * r0
    best = np.full(XX.shape, np.inf if far else -np.inf)
    better = (lambda sv, b: sv < b) if far else (lambda sv, b: sv > b)
    nxs, nys, nzs = np.zeros(XX.shape), np.zeros(XX.shape), np.zeros(XX.shape)
    if abs(A_) > 1e-9:
        disc = B_ * B_ - 4 * A_ * C_
        ok = disc >= 0
        sq = np.sqrt(np.maximum(disc, 0))
        for sgn in (1, -1):
            sv = (-B_ + sgn * sq) / (2 * A_)
            t = t0 + sv * eu
            good = ok & (t >= 0) & (t <= ln) & (ra + k * t > 0) & better(sv, best)
            if good.any():
                px, py, pz = q0x - t * u[0], q0y - t * u[1], q0z + sv - t * u[2]
                rn = np.sqrt(px * px + py * py + pz * pz) + 1e-9
                gx, gy, gz = px / rn - k * u[0], py / rn - k * u[1], pz / rn - k * u[2]
                if folds:
                    # drapery: the cloth breaks into vertical folds round the cone, deepening toward the hem - the
                    # normal swings across each fold, so the light alternates fold planes (craft's folds, in 3D)
                    e1 = np.cross(u, [0.0, 0.0, 1.0])
                    if np.linalg.norm(e1) < 1e-6:
                        e1 = np.cross(u, [1.0, 0.0, 0.0])
                    e1 = e1 / np.linalg.norm(e1)
                    e2 = np.cross(u, e1)
                    th = np.arctan2(px * e2[0] + py * e2[1] + pz * e2[2], px * e1[0] + py * e1[1] + pz * e1[2])
                    tx, ty, tz = (u[1] * pz - u[2] * py) / rn, (u[2] * px - u[0] * pz) / rn, (u[0] * py - u[1] * px) / rn
                    amp = .55 * np.clip(t / ln, 0, 1) ** .7 * np.sin(folds * th + .7 * np.sin(2.3 * th))
                    gx, gy, gz = gx + amp * tx, gy + amp * ty, gz + amp * tz
                gn = np.sqrt(gx * gx + gy * gy + gz * gz) + 1e-9
                best = np.where(good, sv, best)
                nxs, nys, nzs = np.where(good, gx / gn, nxs), np.where(good, gy / gn, nys), np.where(good, gz / gn, nzs)
    if abs(eu) > 1e-6:   # the hem disc at b
        sv = (ln - t0) / eu
        px, py, pz = q0x - ln * u[0], q0y - ln * u[1], q0z + sv - ln * u[2]
        good = (px * px + py * py + pz * pz <= rb * rb) & better(sv, best)
        sg = 1.0 if eu > 0 else -1.0
        best = np.where(good, sv, best)
        nxs, nys, nzs = np.where(good, u[0] * sg, nxs), np.where(good, u[1] * sg, nys), np.where(good, u[2] * sg, nzs)
    hit = np.isfinite(best)
    return np.where(hit, best, 0), nxs, nys, nzs, hit


def _sdf_hit(prim, cam, XX, YY, c, r, steps=48):
    """sphere-trace orthographic rays (view px X, Y, along -z from the bound's near side) against prim.fn; the clip
    half-space is intersected. Returns z (view px), the view normal (y up), hit."""
    s = cam.scale
    shp = XX.shape
    vx, vy = XX.ravel() / s, YY.ravel() / s
    zf, zb = (c[2] + r) / s, (c[2] - r) / s
    rad = r / s
    ok = (vx - c[0] / s) ** 2 + (vy - c[1] / s) ** 2 <= rad * rad
    n = vx.size
    t = np.zeros(n)
    hit = np.zeros(n, bool)
    alive = np.nonzero(ok)[0]
    Rt = cam.R
    fn = prim.fn
    if prim.clip is not None:
        cn, cd = np.asarray(prim.clip[0], float), float(prim.clip[1])
        f0 = fn
        fn = lambda q: np.maximum(f0(q), cd - q @ cn)
    eps = .25 / s
    for _ in range(steps):
        if not len(alive):
            break
        v = np.stack([vx[alive], vy[alive], zf - t[alive]], -1)
        d = fn(v @ Rt)
        h = d < eps
        hit[alive[h]] = True
        t[alive] += np.maximum(d * .9, eps * .5)
        alive = alive[~h & (zf - t[alive] > zb)]
    z = np.zeros(n)
    nx, ny, nz = np.zeros(n), np.zeros(n), np.ones(n)
    if hit.any():
        idx = np.nonzero(hit)[0]
        pm = np.stack([vx[idx], vy[idx], zf - t[idx]], -1) @ Rt
        e = max(.4 / s, 1e-4)
        g = np.stack([fn(pm + dd) - fn(pm - dd) for dd in np.eye(3) * e], -1)
        g /= np.linalg.norm(g, axis=-1, keepdims=True) + 1e-9
        gv = g @ cam.R.T
        z[idx] = (zf - t[idx]) * s
        nx[idx], ny[idx], nz[idx] = gv[:, 0], gv[:, 1], gv[:, 2]
    return z.reshape(shp), nx.reshape(shp), ny.reshape(shp), nz.reshape(shp), hit.reshape(shp)


def cone(part, col, a, b, ra, rb, **kw):
    return Prim("cone", part, col, a=a, b=b, ra=ra, rb=rb, **kw)


def _model_pts(cam, XX, YY, Zv):
    """view-space samples (px units) back to model space"""
    s = cam.scale
    v = np.stack([XX / s, YY / s, Zv / s], -1)
    return v @ cam.R          # R orthonormal: model = R^T view  -> row form v @ R


# ------------------------------------------------------------------------------------------------ composite
def resolve(R, prims, cam, crisp=True):
    """per canvas pixel: the prim covering most samples, its mean normal, coverage, depth, model-space point"""
    SS, h, w = R.SS, R.H, R.W
    P = R.P.reshape(h, SS, w, SS).transpose(0, 2, 1, 3).reshape(h, w, SS * SS)
    Z = R.Z.reshape(h, SS, w, SS).transpose(0, 2, 1, 3).reshape(h, w, SS * SS)
    N = R.N.reshape(h, SS, w, SS, 3).transpose(0, 2, 1, 3, 4).reshape(h, w, SS * SS, 3)
    cov = (P >= 0).mean(-1)
    # majority prim per pixel (ties -> nearest sample's prim)
    best = np.full((h, w), -1, np.int32)
    bestn = np.zeros((h, w), np.int32)
    for k in range(SS * SS):
        cand = P[..., k]
        cnt = (P == cand[..., None]).sum(-1)
        better = (cand >= 0) & (cnt > bestn)
        best = np.where(better, cand, best)
        bestn = np.where(better, cnt, bestn)
    sel = (P == best[..., None])
    wsel = sel[..., None].astype(np.float32)
    n = (N * wsel).sum(2) / np.maximum(1, sel.sum(-1))[..., None]
    nn = np.sqrt((n * n).sum(-1))[..., None] + 1e-6
    n = n / nn
    z = np.where(sel, Z, -np.inf).max(-1)
    return best, n, cov, z


def inner_edges(best, z, prims, thr):
    """depth-edge contours inside the figure: a pixel whose neighbour (4-conn) belongs to another prim GROUP and lies
    farther than thr (px of depth) is the near form's edge where it overlaps (an arm over the chest, a thigh over the
    far leg). Groups = prim.tag (masses of one limb share a tag)."""
    h, w = best.shape
    tags = np.array([hash(p.tag) if p.tag is not None else i for i, p in enumerate(prims)] + [0], np.int64)
    T = np.where(best >= 0, tags[best], 0)
    E = np.zeros((h, w), bool)
    z = np.where(np.isfinite(z), z, -1e9)
    for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        Tn = np.roll(np.roll(T, dy, 0), dx, 1)
        Zn = np.roll(np.roll(z, dy, 0), dx, 1)
        Bn = np.roll(np.roll(best, dy, 0), dx, 1)
        E |= (best >= 0) & (Bn >= 0) & (Tn != T) & (z - Zn > thr)
    E[0, :] = E[-1, :] = False
    E[:, 0] = E[:, -1] = False
    return E


def to_sdf(prims, scale=1.0, offset=(0, 0, 0)):
    """the rig's masses as pydraw3d Parts (sdf ellipsoid / round cone), in pydraw3d's frame (y up, the model faces -z)."""
    from pydraw3d.models import Part
    from pydraw3d import sdf as S
    from pydraw3d.models_animals import rcone
    off = np.asarray(offset, float)
    flip = np.diag([-1.0, 1.0, -1.0])   # the rig's body faces +z with +x its left; pydraw3d models face -z
    out = []
    for p in prims:
        col = p.col if not callable(p.col) else p.col(None)
        if p.kind == "sdf":
            def fn(q, f0=p.fn, off=off, scale=scale, clip=p.clip):
                m = ((q - off) / scale) @ flip      # flip is its own inverse
                d = f0(m)
                if clip is not None:
                    d = np.maximum(d, float(clip[1]) - m @ np.asarray(clip[0], float))
                return (d * scale).astype(np.float32)
            out.append(Part(fn, col))
            continue
        if p.kind in ("tube", "cone"):
            a = flip @ p.a * scale + off
            b = flip @ p.b * scale + off
            out.append(Part((lambda q, a=a.astype(np.float32), b=b.astype(np.float32), ra=p.ra * scale, rb=p.rb * scale:
                             rcone(q, a, b, ra, rb)), col))
        else:
            c = (flip @ p.c * scale + off).astype(np.float32)
            A = (p.axes @ flip).astype(np.float32)   # rows = axes in the flipped frame
            r = (p.r * scale).astype(np.float32)

            def fn(q, c=c, A=A, r=r):
                d = (q - c) @ A.T
                return S.ellipsoid(d, np.zeros(3, np.float32), r)
            if p.clip is not None:
                # the clip plane (hair cap above the hairline): intersect with the kept half-space n.p >= d
                n_ = (flip @ np.asarray(p.clip[0], float)).astype(np.float32)
                d0 = float(p.clip[1]) * scale + float(n_ @ off.astype(np.float32))

                def fn(q, f0=fn, n_=n_, d0=d0):
                    return np.maximum(f0(q), d0 - q @ n_)
            out.append(Part(fn, col))
    return out


def composite(cv, L, prims, cam, part_ids, SS=2, blend=0.06, edges=True, edge_thr=.03, edge_k=.62, soft_tags=(),
              normals=True, default_part=None, mark="mark", raster_fn=None):
    """raster the prims and write them into a pydraw Canvas: colour lit by L (L.shade(base, nx, ny, nz), screen normals),
    cv.ids (= cv.cur_id), cv.part (part_ids[prim.part]; depth-edge inner contours get part_ids[mark]), cv.nbuf normals.
    Pixel canvases (ss 1) take a pixel when >= half its samples are covered; smooth ones blend by coverage.
    soft_tags: prims lit with a flattened, frontal normal (faces). raster_fn: an alternative raster (sdf sphere tracing)."""
    R = (raster_fn or raster)(prims, cam, SS=SS, blend=blend)
    if R is None:
        return None
    best, n, cov, z = resolve(R, prims, cam)
    E = inner_edges(best, z, prims, thr=max(1.0, edge_thr * cam.scale)) if edges else None
    cid = cv.cur_id
    if getattr(cv, "part", None) is None:
        cv.set_part(1)
        cv.set_part(None)
    part = cv.part
    nb = getattr(cv, "nbuf", None)
    if nb is None and normals:
        nb = np.zeros((cv.h, cv.w, 3))
        cv.nbuf = nb
    zb = getattr(cv, "zbuf", None)
    if zb is None and normals:
        zb = np.full((cv.h, cv.w), np.nan, np.float32)   # gbuf 19:24: height toward the viewer in px (-> G.zrel / depth)
        cv.zbuf = zb
    zbase = cam.view(np.zeros(3))[2] * cam.scale
    crisp = cv.ss == 1
    h_, w_ = best.shape
    x0, y0 = R.x0, R.y0
    for j in range(h_):
        yy = y0 + j
        if yy < 0 or yy >= cv.h or (cv.clip_y is not None and yy >= cv.clip_y):
            continue
        row, idrow = cv.px[yy], cv.ids[yy]
        prow = part[yy] if part is not None else None
        for i in range(w_):
            b = best[j, i]
            if b < 0:
                continue
            c_ = cov[j, i]
            if crisp and c_ < .5:
                continue
            xx = x0 + i
            if xx < 0 or xx >= cv.w:
                continue
            p = prims[b]
            nx, ny, nz = float(n[j, i, 0]), float(n[j, i, 1]), float(n[j, i, 2])
            if p.tag in soft_tags and p.part == "skin":
                nx, ny, nz = nx * .75, ny * .75 - .04, nz + .18
                k = 1.0 / math.sqrt(nx * nx + ny * ny + nz * nz)
                nx, ny, nz = nx * k, ny * k, nz * k
            base = p.col(p) if callable(p.col) else p.col
            col = L.shade(base, nx, ny, nz)
            if E is not None and E[j, i]:
                col = (col[0] * edge_k, col[1] * edge_k, col[2] * edge_k)
                pk = part_ids.get(mark, default_part)
            else:
                pk = part_ids.get(p.part, default_part)
            a = 1.0 if crisp else float(c_)
            px_ = row[xx]
            if a >= .999:
                px_[0], px_[1], px_[2] = col[0], col[1], col[2]
            else:
                px_[0] += (col[0] - px_[0]) * a
                px_[1] += (col[1] - px_[1]) * a
                px_[2] += (col[2] - px_[2]) * a
            if cid is not None and a >= .5:
                idrow[xx] = cid
                if prow is not None and pk is not None:
                    prow[xx] = pk
                if nb is not None:
                    nb[yy, xx, 0], nb[yy, xx, 1], nb[yy, xx, 2] = nx, ny, nz
                if zb is not None and np.isfinite(z[j, i]):
                    zb[yy, xx] = z[j, i] - zbase
    return R
