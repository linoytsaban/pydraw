"""pydraw.anatomy.core (wave 17, depict lane): the shared foundation of the atelier.

Every part of a person (eye, nose, mouth, ear, head, hair, hand, foot, torso, limbs) is ONE signed distance function
built here from construction rules; every style (3D light, line art, cel, pixel) is drawn from its G-buffer
(pydraw.anatomy.render). Pure numpy, rules only, CPU only. Method learned from the procedural-human research
(docs/research17/units/procedural_humans.md); no shader code or constants were copied.

CONVENTIONS (all parts)
  units   metres. An adult head (crown to chin) is ~0.23 m. A part may model in its own unit and wrap itself in
          Placed(part, scale=s).
  axes    +y up, +z forward (the way the face / palm-normal-of-the-pose / body looks), +x = the subject's LEFT.
          So "_l" landmarks have x > 0 and appear on the viewer's right in the front view.
  points  numpy float arrays (N, 3); distances (N,). Never build an (N, steps, parts) array: the renderer traces
          in tiles of TILE rays.

SDF HELPERS (functions of p (N,3) unless noted)
  smin(a, b, k)              quadratic polynomial smooth-min; k = blend thickness in metres (0 = hard min)
  smin_h(a, b, k)            same, also returns the mix factor h in [0,1] (1 = all a) to blend materials
  smax(a, b, k)              smooth-max (intersection); carve(d, cut, k) = smax(d, -cut, k)
  sabs(x, k)                 soft |x|; mirror(p, k=0) -> p with x -> sabs(x) (a soft midline, no crease)
  sphere, ellipsoid(p, c, r, R=None), rbox(p, c, half, rr, R=None), plane(p, n, d)
  capsule(p, a, b, r), round_cone(p, a, b, ra, rb) (tapered capsule, exact)
  torus_arc(p, c, R, axis_u, axis_v, Rmaj, r, half_ang, r_end=None)  an arc of a torus (helix, lid rim, lip line)
  bezier_tube(p, a, b, c, r0, r1, rmid=None)  quadratic Bezier tube with radius tapering r0 -> rmid -> r1
  bezier_t(p, a, b, c)       (dist to the curve, curve parameter t) for painting along a curve
  rot(yaw, pitch, roll) / look(fwd, up) -> 3x3 rotation (rows = local x, y, z axes in world)

SCULPT (the usual way to write a part)
  S = Sculpt()
  S.add(fn, k=0.0, mat=SKIN, bound=(centre, radius))   smooth-union a primitive (fn(p) -> d) with blend k
  S.carve(fn, k=0.0, bound=..., mat=None)              smooth-max carve; mat = material of the carved wall (or keep)
  S.inter(fn, k=0.0)                                    smooth intersection (clip the whole so far)
  d, mat = S.eval(p, want_mat=True)
  Bounds make it fast: a primitive is evaluated exactly only where its bound could change the running result.
  Union order is fixed (quadratic smin is order dependent); add the big masses first, details after.

PART (interface every lane implements; subclass Part or duck-type it)
  name                        str
  eval(p, want_mat=False)     -> d  or  (d, mat int16 array)
  bounds()                    -> (lo, hi) AABB in metres, must contain the surface
  landmarks()                 -> {name: (3,) array}   named points (head: crown, brow_l, eye_l, nose_tip, chin ...)
  lines()                     -> {name: Line}   the drawn lines artists put on this part (lid_upper_l, lip_line,
                                 nostril_l, ear_rim_l, crease_*); line art and the pixel redraw use them
  albedo(P, N, mat)           -> (n,3) float 0..1 or None   colour painted in part space (face zones, iris, lips)
  face_frame()                -> None or dict(origin, x, y, z): face space for zones and the cel face threshold
  Helpers: Placed(part, R=None, t=(0,0,0), scale=1.0)  moves a part (landmarks, lines and bounds follow);
           Union([part, ...], k=..., joints={(i, j): k}) assembles parts with a per-joint blend.

MATERIALS  ids in MAT (skin 1, lip 2, sclera 3, iris 4, pupil 5, lid 6, nail 7, hair 8, brow 9, teeth 10,
           mouth 11, cloth 12, cloth2 13, shoe 14, lash 15, cornea 16); base colours in render.MAT_RGB.

Knob: PYDRAW_EXP anat=0 tells callers (the later wiring hooks) to ignore the anatomy package entirely.
"""
import os
import numpy as np

F32 = np.float32
_EXP = dict(kv.split("=") for kv in os.environ.get("PYDRAW_EXP", "").split(",") if "=" in kv)
ENABLED = _EXP.get("anat", "1") != "0"

MAT = dict(none=0, skin=1, lip=2, sclera=3, iris=4, pupil=5, lid=6, nail=7, hair=8, brow=9, teeth=10, mouth=11,
           cloth=12, cloth2=13, shoe=14, lash=15, cornea=16)
SKIN, LIP, SCLERA, IRIS, PUPIL, LID, NAIL, HAIR, BROW, TEETH, MOUTH, CLOTH, CLOTH2, SHOE, LASH, CORNEA = range(1, 17)
MAT_NAME = {v: k for k, v in MAT.items()}


# ------------------------------------------------------------------------------------------------ small math
def _v(x):
    return np.asarray(x, float)


def norm(v):
    v = _v(v)
    return v / (np.linalg.norm(v) + 1e-12)


def length(v):
    return np.sqrt(np.einsum("ij,ij->i", v, v))


def rot(yaw=0.0, pitch=0.0, roll=0.0):
    """rotation matrix (rows = the local x, y, z axes in world) from degrees: yaw about +y (positive turns +z toward
    +x), pitch about +x (positive tips +z up), roll about +z"""
    y, p, r = np.radians([yaw, pitch, roll])
    Ry = np.array([[np.cos(y), 0, -np.sin(y)], [0, 1, 0], [np.sin(y), 0, np.cos(y)]])
    Rx = np.array([[1, 0, 0], [0, np.cos(p), np.sin(p)], [0, -np.sin(p), np.cos(p)]])
    Rz = np.array([[np.cos(r), np.sin(r), 0], [-np.sin(r), np.cos(r), 0], [0, 0, 1]])
    return Rz @ Rx @ Ry


def look(fwd, up=(0, 1, 0)):
    """rotation whose local +z is fwd and local +y is as close to up as possible (rows = local axes in world)"""
    z = norm(fwd)
    x = np.cross(_v(up), z)
    if np.linalg.norm(x) < 1e-9:
        x = np.cross((1, 0, 0), z)
    x = norm(x)
    y = np.cross(z, x)
    return np.stack([x, y, z])


def to_local(p, c, R=None):
    q = p - _v(c)
    return q if R is None else q @ np.asarray(R, float).T


# ------------------------------------------------------------------------------------------------ blends
def smin(a, b, k):
    """quadratic polynomial smooth-min (blend thickness k in metres; never overshoots; order dependent)"""
    if k <= 0:
        return np.minimum(a, b)
    h = np.clip(.5 + .5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def smin_h(a, b, k):
    """smooth-min plus the mix factor h (1 = surface belongs to a, 0 = to b) for blending materials"""
    if k <= 0:
        return np.minimum(a, b), (a <= b).astype(float)
    h = np.clip(.5 + .5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h), h


def smax(a, b, k):
    return -smin(-a, -b, k)


def carve(d, cut, k=0.0):
    """remove the solid `cut` from `d`; a large k leaves a soft rim (a brow forms on a carved socket)"""
    return smax(d, -cut, k)


def sabs(x, k=0.0):
    """soft |x|: sqrt(x^2 + k^2) - k ... no crease on the midline (k in metres)"""
    return np.abs(x) if k <= 0 else np.sqrt(x * x + k * k) - k


def mirror(p, k=0.0):
    """mirrored coordinates: x -> |x| (sharp) or soft |x| with a midline blend of width k; model the +x (left) side"""
    q = p.copy()
    q[:, 0] = sabs(p[:, 0], k)
    return q


# ------------------------------------------------------------------------------------------------ primitives
def sphere(p, c, r):
    return length(p - _v(c)) - r


def ellipsoid(p, c, r, R=None):
    """ellipsoid with radii r (3,), optionally rotated by R (rows = its local axes); good-bound approximation"""
    q = to_local(p, c, R) / _v(r)
    k0 = length(q)
    k1 = length(q / _v(r))
    return k0 * (k0 - 1.0) / np.maximum(k1, 1e-9)


def rbox(p, c, half, rr=0.0, R=None):
    q = np.abs(to_local(p, c, R)) - (_v(half) - rr)
    return length(np.maximum(q, 0)) + np.minimum(q.max(-1), 0) - rr


def plane(p, n, d=0.0):
    """signed distance to the plane n.p = d (positive on the n side)"""
    return p @ norm(n) - d


def capsule(p, a, b, r):
    a, b = _v(a), _v(b)
    pa, ba = p - a, b - a
    h = np.clip((pa @ ba) / max(ba @ ba, 1e-12), 0, 1)
    return length(pa - h[:, None] * ba) - r


def round_cone(p, a, b, ra, rb):
    """tapered capsule from a (radius ra) to b (radius rb), exact; limbs, finger segments, the nose bridge"""
    a, b = _v(a), _v(b)
    ba = b - a
    l2 = float(ba @ ba)
    if l2 < 1e-14:
        return length(p - a) - max(ra, rb)
    rr = ra - rb
    a2 = l2 - rr * rr
    il2 = 1.0 / l2
    pa = p - a
    y = pa @ ba
    z = y - l2
    w = pa * l2 - y[:, None] * ba
    x2 = np.einsum("ij,ij->i", w, w)
    y2 = y * y * l2
    z2 = z * z * l2
    k = np.sign(rr) * rr * rr * x2
    return np.where(np.sign(z) * a2 * z2 > k, np.sqrt(x2 + z2) * il2 - rb,
                    np.where(np.sign(y) * a2 * y2 < k, np.sqrt(x2 + y2) * il2 - ra,
                             (np.sqrt(np.maximum(x2 * a2 * il2, 0)) + y * rr) * il2 - ra))


def torus_arc(p, c, u, v, Rmaj, r, half_ang, r_end=None):
    """an arc of a torus: circle of radius Rmaj in the plane spanned by unit vectors u, v around c, centred on the
    +u direction, spanning +-half_ang (radians); tube radius r at the middle tapering to r_end at the ends"""
    u, v = norm(u), norm(v)
    w = np.cross(u, v)
    q = p - _v(c)
    x, y, z = q @ u, q @ v, q @ w
    ang = np.arctan2(y, x)
    a = np.clip(ang, -half_ang, half_ang)
    cx, cy = Rmaj * np.cos(a), Rmaj * np.sin(a)
    d = np.sqrt((x - cx) ** 2 + (y - cy) ** 2 + z * z)
    if r_end is None:
        return d - r
    t = np.abs(a) / max(half_ang, 1e-9)
    return d - (r + (r_end - r) * t * t)


def bezier_t(p, a, b, c, iters=3):
    """distance from p to the quadratic Bezier a-b-c and the curve parameter t of the closest point
    (coarse samples then Newton steps on t; our own solver)"""
    a, b, c = _v(a), _v(b), _v(c)
    ts = np.linspace(0, 1, 9)
    best_d = np.full(len(p), np.inf)
    best_t = np.zeros(len(p))
    for t in ts:
        q = (1 - t) ** 2 * a + 2 * (1 - t) * t * b + t * t * c
        d = np.einsum("ij,ij->i", p - q, p - q)
        m = d < best_d
        best_d = np.where(m, d, best_d)
        best_t = np.where(m, t, best_t)
    t = best_t
    A, B = b - a, a - 2 * b + c        # C(t) = a + 2tA + t^2 B ; C' = 2A + 2tB ; C'' = 2B

    def dist2(t):
        q = a + 2 * t[:, None] * A + (t * t)[:, None] * B
        r = q - p
        return np.einsum("ij,ij->i", r, r)
    # refine: a finer local search around the best sample, then Newton steps kept only when they improve
    w = 1 / 8
    for _ in range(2):
        cand = [np.clip(t + w * s, 0, 1) for s in (-.75, -.5, -.25, .25, .5, .75)]
        for tc in cand:
            dc = dist2(tc)
            m = dc < best_d
            best_d = np.where(m, dc, best_d)
            t = np.where(m, tc, t)
        w /= 4
    for _ in range(iters):
        q = a + 2 * t[:, None] * A + (t * t)[:, None] * B
        d1 = 2 * A + 2 * t[:, None] * B
        r = q - p
        g = np.einsum("ij,ij->i", r, d1)
        h = np.einsum("ij,ij->i", d1, d1) + np.einsum("ij,j->i", r, 2 * B)
        tn = np.clip(t - g / np.where(np.abs(h) < 1e-12, 1e-12, h), 0, 1)
        dn = dist2(tn)
        m = dn < best_d
        best_d = np.where(m, dn, best_d)
        t = np.where(m, tn, t)
    q = a + 2 * t[:, None] * A + (t * t)[:, None] * B
    return length(p - q), t


def bezier_tube(p, a, b, c, r0, r1, rmid=None):
    """a tube along the quadratic Bezier a-b-c whose radius goes r0 -> rmid -> r1 (lips, brows, locks, toes)"""
    d, t = bezier_t(p, a, b, c)
    if rmid is None:
        r = r0 + (r1 - r0) * t
    else:
        r = (1 - t) ** 2 * r0 + 2 * (1 - t) * t * rmid + t * t * r1
    return d - r


def bezier_pts(a, b, c, n=16):
    t = np.linspace(0, 1, n)[:, None]
    return (1 - t) ** 2 * _v(a) + 2 * (1 - t) * t * _v(b) + t * t * _v(c)


# ------------------------------------------------------------------------------------------------ sculpt
class Sculpt:
    """an ordered list of smooth unions / carves / intersections with bounding spheres (see module doc)"""

    def __init__(self):
        self.ops = []      # (kind, fn, k, mat, (c, r) or None)

    def add(self, fn, k=0.0, mat=SKIN, bound=None):
        self.ops.append(("add", fn, float(k), mat, None if bound is None else (_v(bound[0]), float(bound[1]))))
        return self

    def carve(self, fn, k=0.0, mat=None, bound=None):
        self.ops.append(("carve", fn, float(k), mat, None if bound is None else (_v(bound[0]), float(bound[1]))))
        return self

    def inter(self, fn, k=0.0, mat=None, bound=None):
        self.ops.append(("inter", fn, float(k), mat, None))
        return self

    def bounds(self):
        lo, hi = np.full(3, np.inf), np.full(3, -np.inf)
        for kind, fn, k, mat, b in self.ops:
            if kind == "add" and b is not None:
                lo = np.minimum(lo, b[0] - b[1])
                hi = np.maximum(hi, b[0] + b[1])
        return lo, hi

    def eval(self, p, want_mat=False):
        n = len(p)
        d = np.full(n, 1e3)
        m = np.zeros(n, np.int16) if want_mat else None
        for kind, fn, k, mat, b in self.ops:
            if b is not None:
                lb = length(p - b[0]) - b[1]          # a lower bound of the primitive's distance
                if kind == "add":
                    need = lb < d + k
                else:
                    need = lb < k - d if kind == "carve" else np.ones(n, bool)
                if not need.any():
                    continue
                if need.all():
                    e = fn(p)
                else:
                    e = lb.copy()
                    e[need] = fn(p[need])
            else:
                e = fn(p)
            if kind == "add":
                if want_mat:
                    dn, h = smin_h(e, d, k)
                    m = np.where(h > .5, np.int16(mat), m)
                    d = dn
                else:
                    d = smin(e, d, k)
            elif kind == "carve":
                dn = smax(d, -e, k)
                if want_mat and mat is not None:
                    m = np.where(-e > d, np.int16(mat), m)   # the wall left by the carve
                d = dn
            else:
                dn = smax(d, e, k)
                if want_mat and mat is not None:
                    m = np.where(e > d, np.int16(mat), m)
                d = dn
        return (d, m) if want_mat else d


class Line:
    """a drawn line on a part: pts (K,3) in part space, kind ('lid', 'lip', 'brow', 'nostril', 'ear', 'crease',
    'contour', 'nail', 'knuckle'), weight (1 = a normal line, 2 = the darkest line like the lip line),
    redraw: True if the pixel path must redraw it at small sizes (eyes, brows, nose shadow, mouth)"""

    def __init__(self, pts, kind="crease", weight=1.0, redraw=False, closed=False):
        self.pts = np.asarray(pts, float).reshape(-1, 3)
        self.kind, self.weight, self.redraw, self.closed = kind, float(weight), bool(redraw), bool(closed)

    def moved(self, f):
        return Line(f(self.pts), self.kind, self.weight, self.redraw, self.closed)


class Part:
    """base class; subclasses set self.S = Sculpt() (or override eval) and fill _lm, _lines"""
    name = "part"

    def __init__(self):
        self.S = Sculpt()
        self._lm = {}
        self._lines = {}

    def eval(self, p, want_mat=False):
        return self.S.eval(p, want_mat)

    def bounds(self):
        return self.S.bounds()

    def landmarks(self):
        return dict(self._lm)

    def lines(self):
        return dict(self._lines)

    def albedo(self, P, N, mat):
        return None

    def face_frame(self):
        return None


class Placed(Part):
    """a part moved into a parent frame: world = t + scale * (local @ R) ... R rows = local axes in world"""

    def __init__(self, part, R=None, t=(0, 0, 0), scale=1.0, name=None):
        self.part, self.R = part, (np.eye(3) if R is None else np.asarray(R, float))
        self.t, self.s = _v(t), float(scale)
        self.name = name or part.name

    def _in(self, p):
        return ((p - self.t) @ self.R.T) / self.s

    def _out(self, q):
        return (np.asarray(q, float) * self.s) @ self.R + self.t

    def eval(self, p, want_mat=False):
        r = self.part.eval(self._in(p), want_mat)
        return (r[0] * self.s, r[1]) if want_mat else r * self.s

    def bounds(self):
        lo, hi = self.part.bounds()
        cs = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
        w = self._out(cs)
        return w.min(0), w.max(0)

    def landmarks(self):
        return {k: self._out(v) for k, v in self.part.landmarks().items() if np.ndim(v) == 1 and np.size(v) == 3}

    def lines(self):
        return {k: L.moved(self._out) for k, L in self.part.lines().items()}

    def albedo(self, P, N, mat):
        return self.part.albedo(self._in(P), N @ self.R.T, mat)

    def face_frame(self):
        f = self.part.face_frame()
        if f is None:
            return None
        return dict(origin=self._out(f["origin"]), x=_v(f["x"]) @ self.R, y=_v(f["y"]) @ self.R,
                    z=_v(f["z"]) @ self.R, scale=f.get("scale", 1.0) * self.s)


class Union(Part):
    """parts assembled in order; parts[i] melts into the union so far with k (default) or joints[(j, i)] / [(i, j)]
    which picks the blend at the joint between two named parts (the neck into the head: small; a lid: tiny)"""

    def __init__(self, parts, k=0.0, joints=None, name="union"):
        self.parts, self.k, self.joints, self.name = list(parts), float(k), dict(joints or {}), name
        self._b = [p.bounds() for p in self.parts]

    def _k(self, i):
        best = None
        for (a, b), k in self.joints.items():
            if i in (a, b) and max(a, b) == i:
                best = k if best is None else max(best, k)
        return self.k if best is None else best

    def eval(self, p, want_mat=False):
        d = np.full(len(p), 1e3)
        m = np.zeros(len(p), np.int16) if want_mat else None
        own = np.full(len(p), -1, np.int16) if want_mat else None
        for i, part in enumerate(self.parts):
            lo, hi = self._b[i]
            k = self._k(i)
            # bounded: the AABB distance is a lower bound; skip points it cannot reach
            q = np.maximum(np.maximum(lo - p, p - hi), 0)
            lb = length(q)
            need = lb < d + k
            if not need.any():
                continue
            e = lb.copy()
            if want_mat:
                ee, mm = part.eval(p[need], True)
                e[need] = ee
                mi = np.zeros(len(p), np.int16)
                mi[need] = mm
                dn, h = smin_h(e, d, k)
                take = h > .5
                m = np.where(take, mi, m)
                own = np.where(take, np.int16(i), own)
                d = dn
            else:
                e[need] = part.eval(p[need])
                d = smin(e, d, k)
        if want_mat:
            self._last_owner = own
            return d, m
        return d

    def owner(self, p):
        _, _ = self.eval(p, True)
        return self._last_owner

    def bounds(self):
        lo = np.min([b[0] for b in self._b], 0)
        hi = np.max([b[1] for b in self._b], 0)
        return lo, hi

    def landmarks(self):
        out = {}
        for part in self.parts:
            for k, v in part.landmarks().items():
                out[k if k not in out else part.name + "." + k] = v
        return out

    def lines(self):
        out = {}
        for part in self.parts:
            for k, v in part.lines().items():
                out[k if k not in out else part.name + "." + k] = v
        return out

    def albedo(self, P, N, mat):
        # rule: each part paints the pixels it owns; parts that paint nothing fall back to the material table
        own = self.owner(P)
        out = None
        for i, part in enumerate(self.parts):
            s = own == i
            if not s.any():
                continue
            a = part.albedo(P[s], N[s], mat[s])
            if a is None:
                continue
            if out is None:
                out = np.full((len(P), 3), np.nan, F32)
            out[s] = a
        return out

    def face_frame(self):
        for part in self.parts:
            f = part.face_frame()
            if f is not None:
                return f
        return None


class FnPart(Part):
    """adapter: wrap a plain function fn(p) -> (d, mat) (or -> d) as a Part, e.g. FnPart(lambda p: head.head_sdf(p, L),
    bounds=(lo, hi), landmarks=L, lines={...}, albedo=fn(P, N, mat), face_frame=dict(...))"""

    def __init__(self, fn, bounds, landmarks=None, lines=None, albedo=None, face_frame=None, name="fnpart"):
        self.fn, self._bnd, self.name = fn, (_v(bounds[0]), _v(bounds[1])), name
        self._lm = {k: _v(v) for k, v in (landmarks or {}).items() if np.ndim(v) == 1 and np.size(v) == 3}
        self._lines = dict(lines or {})
        self._alb, self._ff = albedo, face_frame

    def eval(self, p, want_mat=False):
        r = self.fn(p)
        if isinstance(r, tuple):
            d, m = r
        else:
            d, m = r, np.full(len(p), SKIN, np.int16)
        return (d, np.asarray(m, np.int16)) if want_mat else d

    def bounds(self):
        return self._bnd

    def albedo(self, P, N, mat):
        return None if self._alb is None else self._alb(P, N, mat)

    def face_frame(self):
        return self._ff


def lm_get(lm, *names):
    """landmark lookup that accepts either case of the side suffix (_l / _L) and the first of several aliases"""
    for n in names:
        for k in (n, n[:-1] + n[-1].upper() if n[-2:] in ("_l", "_r") else n,
                  n[:-1] + n[-1].lower() if n[-2:] in ("_L", "_R") else n):
            if k in lm and np.ndim(lm[k]) == 1 and np.size(lm[k]) == 3:
                return np.asarray(lm[k], float)
    return None


# ------------------------------------------------------------------------------------------------ test part
class EggHead(Part):
    """a test part for the study sheet: the Loomis ball + jaw as two ellipsoids, sockets carved with a soft rim, a
    round-cone nose, Bezier-tube lips, painted eyeballs. Only here to prove the core and the sheet; the head and
    features lanes build the real ones. Height (crown to chin) = H."""
    name = "egghead"

    def __init__(self, H=0.23, hair=False):
        super().__init__()
        u = H
        crown, chin = .5 * u, -.5 * u                      # origin at the head centre
        eye_y = 0.0                                        # rule: eyes at half the head height (Loomis R1)
        brow_y, nose_y = (1 - 1.5 / 3.5) * u - .5 * u, (1 - 2.5 / 3.5) * u - .5 * u
        mouth_y = (1 - .81) * u - .5 * u
        W = .571 * u                                       # skull width (Bridgman)
        ex = W / 5 * 1.0                                   # eye half-gap: one eye width between the eyes
        S = self.S
        S.add(lambda p: ellipsoid(p, (0, .06 * u, -.06 * u), (W / 2, .44 * u, .5 * u)), mat=SKIN,
              bound=((0, .06 * u, -.06 * u), .5 * u))
        jc = (0, -.2 * u, .04 * u)
        S.add(lambda p: ellipsoid(p, jc, (.38 * W, .3 * u, .36 * u)), k=.06 * u, bound=(jc, .36 * u))
        # sockets carved with a soft rim: the brow and cheek planes come from the carve
        sc = (ex, eye_y + .01 * u, .38 * u)
        S.carve(lambda p: ellipsoid(mirror(p), sc, (.13 * u, .085 * u, .1 * u)), k=.04 * u, bound=(sc, .2 * u))
        # eyeballs (painted, see albedo); the lid as an inflated shell would come from the features lane
        self.eyes = [(_v((ex, eye_y, .36 * u)), .052 * u), (_v((-ex, eye_y, .36 * u)), .052 * u)]
        for c, r in self.eyes:
            S.add(lambda p, c=c, r=r: sphere(p, c, r), k=0.0, mat=SCLERA, bound=(c, r))
        # lids: the eyeball inflated (lid thickness), kept only above a tilted cut (upper) or below one (lower),
        # so the upper lid clips the top of the iris and the lower lid tucks under it
        for c, r in self.eyes:
            S.add(lambda p, c=c, r=r: smax(sphere(p, c, r * 1.1), -plane(p - c, (0, 1, -.35), r * .22), r * .05),
                  k=.01 * u, mat=LID, bound=(c, r * 1.2))
            S.add(lambda p, c=c, r=r: smax(sphere(p, c, r * 1.06), plane(p - c, (0, 1, .2), -r * .62), r * .05),
                  k=.01 * u, mat=LID, bound=(c, r * 1.2))
        # nose: bridge as a round cone, ball and wings, underside carved nostrils
        nt = _v((0, nose_y + .03 * u, .47 * u))
        S.add(lambda p: round_cone(p, _v((0, brow_y - .02 * u, .38 * u)), nt, .028 * u, .04 * u), k=.03 * u,
              bound=(nt, .3 * u))
        S.add(lambda p: ellipsoid(mirror(p), (.04 * u, nose_y + .025 * u, .42 * u), (.035 * u, .03 * u, .035 * u)),
              k=.02 * u, bound=((0, nose_y, .42 * u), .1 * u))
        S.carve(lambda p: ellipsoid(mirror(p), (.028 * u, nose_y + .008 * u, .45 * u), (.014 * u, .008 * u, .02 * u)),
                k=.006 * u, mat=MOUTH, bound=((0, nose_y, .45 * u), .06 * u))
        # lips: upper and lower as tapered Bezier tubes; the mouth line carved between them
        ml, mr = _v((.1 * u, mouth_y, .33 * u)), _v((-.1 * u, mouth_y, .33 * u))
        S.add(lambda p: bezier_tube(p, mr + (0, .004 * u, 0), (0, mouth_y + .03 * u, .43 * u), ml + (0, .004 * u, 0),
                                    .006 * u, .006 * u, .03 * u), k=.012 * u, mat=LIP, bound=((0, mouth_y, .38 * u), .14 * u))
        S.add(lambda p: bezier_tube(p, mr - (0, .004 * u, 0), (0, mouth_y - .045 * u, .42 * u), ml - (0, .004 * u, 0),
                                    .006 * u, .006 * u, .034 * u), k=.012 * u, mat=LIP, bound=((0, mouth_y, .38 * u), .14 * u))
        S.carve(lambda p: bezier_tube(p, mr, (0, mouth_y - .004 * u, .45 * u), ml, .002 * u, .002 * u, .004 * u),
                k=.004 * u, mat=MOUTH, bound=((0, mouth_y, .38 * u), .14 * u))
        # ears: flattened ellipsoid with a carved bowl, between the brow and nose lines, set back
        for sx in (1, -1):
            ec = _v((sx * W * .5, (brow_y + nose_y) / 2, -.02 * u))
            Re = rot(yaw=sx * 70, pitch=-15)
            S.add(lambda p, ec=ec, Re=Re: ellipsoid(p, ec, (.06 * u, .14 * u, .02 * u), Re), k=.015 * u,
                  bound=(ec, .15 * u))
        if hair:
            # test hair: the cranium inflated into a shell, cut by a hairline plane tilted back from the brow, plus a
            # fringe lock (only to exercise the hair light and the cel fringe band)
            hc = (0, .06 * u, -.06 * u)
            S.add(lambda p: smax(ellipsoid(p, hc, (W / 2 + .05 * u, .5 * u, .56 * u)),
                                 -plane(p, (0, -.45, -1), -.12 * u - .045 * u), .02 * u),
                  k=.0, mat=HAIR, bound=(hc, .6 * u))
            S.add(lambda p: bezier_tube(p, (-.2 * u, .36 * u, .3 * u), (-.02 * u, .26 * u, .47 * u),
                                        (.16 * u, .2 * u, .42 * u), .06 * u, .015 * u, .045 * u),
                  k=.03 * u, mat=HAIR, bound=((0, .28 * u, .4 * u), .3 * u))
        self.H, self.u = H, u
        L = self._lm
        L.update(crown=_v((0, crown, 0)), chin=_v((0, chin + .02 * u, .38 * u)), brow_l=_v((ex, brow_y, .44 * u)),
                 brow_r=_v((-ex, brow_y, .44 * u)), eye_l=self.eyes[0][0] + (0, 0, self.eyes[0][1]),
                 eye_r=self.eyes[1][0] + (0, 0, self.eyes[1][1]), nose_tip=nt + (0, 0, .045 * u),
                 nose_base=_v((0, nose_y, .44 * u)), mouth_l=ml, mouth_r=mr, mouth_c=_v((0, mouth_y, .44 * u)),
                 cheekbone_l=_v((W * .38, nose_y + .06 * u, .3 * u)), cheekbone_r=_v((-W * .38, nose_y + .06 * u, .3 * u)))
        # drawn lines (line art + the pixel redraw)
        for sx, s in ((1, "l"), (-1, "r")):
            c, r = self.eyes[0 if sx > 0 else 1]
            ang = np.linspace(-1.1, 1.1, 9)
            up = np.stack([c[0] + sx * 0 + np.sin(ang) * r * 1.05, c[1] + np.cos(ang) * r * .55 + .004 * u,
                           c[2] + np.cos(ang) * r * .75], -1)
            self._lines["lid_upper_" + s] = Line(up, "lid", 1.6, redraw=True)
            self._lines["brow_" + s] = Line(bezier_pts((sx * .5 * ex, brow_y + .02 * u, .47 * u),
                                                       (sx * 1.0 * ex, brow_y + .05 * u, .45 * u),
                                                       (sx * 1.6 * ex, brow_y + .02 * u, .36 * u), 8), "brow", 1.4, True)
            self._lines["nostril_" + s] = Line(bezier_pts((sx * .012 * u, nose_y + .006 * u, .47 * u),
                                                          (sx * .032 * u, nose_y + .0 * u, .465 * u),
                                                          (sx * .05 * u, nose_y + .015 * u, .44 * u), 5), "nostril", 1.0, True)
        self._lines["lip_line"] = Line(bezier_pts(mr, (0, mouth_y - .004 * u, .45 * u), ml, 12), "lip", 2.0, True)

    def albedo(self, P, N, mat):
        out = np.zeros((len(P), 3), F32) + np.nan
        for c, r in self.eyes:
            s = mat == SCLERA
            if not s.any():
                continue
            q = P[s] - c
            near = np.einsum("ij,ij->i", q, q) < (r * 1.3) ** 2
            idx = np.nonzero(s)[0][near]
            q = q[near] / r
            a = np.degrees(np.arccos(np.clip(q[:, 2], -1, 1)))        # angle from the gaze axis (+z)
            col = np.where((a < 13)[:, None], (.08, .06, .05), np.where((a < 30)[:, None], (.36, .25, .14),
                                                                     (.86, .8, .76)))
            out[idx] = col
        return out

    def face_frame(self):
        return dict(origin=_v((0, 0, 0)), x=_v((1, 0, 0)), y=_v((0, 1, 0)), z=_v((0, 0, 1)), scale=self.H)


# ------------------------------------------------------------------------------------------------ G-buffer renderer
TILE = 32768      # rays per tile: keeps every temporary array a few MB


class View:
    """orthographic camera. yaw/pitch in degrees turn the PART (yaw 0 = front, 35 = three-quarter with the face
    turned toward the viewer's left, 90 = profile facing the viewer's left). Fits the part's bounds into size px
    with margin, unless scale (px per metre) and centre are given (several parts on one scale)."""

    def __init__(self, yaw=0.0, pitch=0.0, size=512, margin=.08, scale=None, centre=None, roll=0.0):
        self.yaw, self.pitch, self.roll, self.size, self.margin = yaw, pitch, roll, int(size), margin
        self.R = rot(yaw, -pitch, roll)      # world -> view rows; view: x right, y up, z toward the viewer
        self.scale, self.centre = scale, centre

    def fit(self, lo, hi):
        cs = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
        V = cs @ self.R.T
        vlo, vhi = V.min(0), V.max(0)
        if self.scale is None:
            span = max(vhi[0] - vlo[0], vhi[1] - vlo[1])
            self.scale = self.size * (1 - 2 * self.margin) / max(span, 1e-6)
        if self.centre is None:
            self.centre = (vlo + vhi) / 2
        self.zf, self.zb = vhi[2] + 1e-3, vlo[2] - 1e-3
        return self

    def to_view(self, P):
        return np.asarray(P, float) @ self.R.T

    def project(self, P):
        """world points (n,3) -> pixel x, y (y down) and view depth z (bigger = nearer)"""
        V = self.to_view(np.asarray(P, float).reshape(-1, 3))
        x = (V[:, 0] - self.centre[0]) * self.scale + self.size / 2
        y = -(V[:, 1] - self.centre[1]) * self.scale + self.size / 2
        return x, y, V[:, 2]


class GBuffer(dict):
    """hit (H,W) bool; depth (view z, metres, nearer = larger; -inf = miss); P world pos; N world normal; Nv view
    normal (x right, y up, z to viewer); mat int16; shadow (key light soft shadow 0..1, 1 = lit); ao 0..1; light =
    the key direction in view space; view; part; lm2d {name: (x, y, visible)}; lines2d [(name, Line, xy, vis)]"""
    __getattr__ = dict.__getitem__


KEY_VIEW = norm((-.55, .62, .56))    # default key light in VIEW space: upper left, in front (one key light)


def _normal(part, P, e):
    # tetrahedral central difference: 4 evaluations
    k = np.array([[1, -1, -1], [-1, -1, 1], [-1, 1, -1], [1, 1, 1]], float)
    g = np.zeros_like(P)
    for kk in k:
        g += kk * part.eval(P + kk * e)[:, None]
    return g / (np.linalg.norm(g, axis=1, keepdims=True) + 1e-12)


def _soft_shadow(part, P, L, eps, tmax, steps=28, k=10.0):
    res = np.ones(len(P))
    t = np.full(len(P), eps * 4)
    alive = np.arange(len(P))
    for _ in range(steps):
        if not len(alive):
            break
        d = part.eval(P[alive] + L * t[alive, None])
        res[alive] = np.minimum(res[alive], k * d / t[alive])
        t[alive] += np.clip(d, eps, tmax / 8)
        keep = (d > eps * .2) & (t[alive] < tmax)
        res[alive[d <= eps * .2]] = 0
        alive = alive[keep]
    r = np.clip(res, 0, 1)
    return r * r * (3 - 2 * r)


def _ao(part, P, N, span):
    occ = np.zeros(len(P))
    w = 1.0
    for i in range(1, 5):
        h = span * i / 4
        occ += w * (h - part.eval(P + N * h)) / span
        w *= .6
    return np.clip(1 - .9 * occ, 0, 1)


def trace(part, view=None, size=512, steps=110, light=None, shadows=True, ao=True):
    """sphere-trace a part (any object with eval / bounds) into a G-buffer. Bounded: only rays inside the part's
    projected box are traced, in tiles of TILE rays (memory stays tens of MB at 512 px)."""
    view = view or View(size=size)
    lo, hi = part.bounds()
    lo, hi = _v(lo), _v(hi)
    view.fit(lo, hi)
    S = view.size
    L_view = norm(KEY_VIEW if light is None else light)
    L_world = L_view @ view.R                # view -> world
    cs = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
    bx, by, _ = view.project(cs)
    x0, x1 = max(0, int(np.floor(bx.min())) - 1), min(S, int(np.ceil(bx.max())) + 1)
    y0, y1 = max(0, int(np.floor(by.min())) - 1), min(S, int(np.ceil(by.max())) + 1)
    depth = np.full((S, S), -np.inf, F32)
    P = np.zeros((S, S, 3), F32)
    N = np.zeros((S, S, 3), F32)
    mat = np.zeros((S, S), np.int16)
    sh = np.ones((S, S), F32)
    aoa = np.ones((S, S), F32)
    eps = .35 / view.scale
    span = (hi - lo).max()
    Rt = view.R                                # view row vector v -> world v @ R
    ys, xs = np.mgrid[y0:y1, x0:x1]
    ys, xs = ys.ravel(), xs.ravel()
    for s0 in range(0, len(xs), TILE):
        tx, ty = xs[s0:s0 + TILE], ys[s0:s0 + TILE]
        vx = (tx + .5 - S / 2) / view.scale + view.centre[0]
        vy = -(ty + .5 - S / 2) / view.scale + view.centre[1]
        n = len(tx)
        t = np.zeros(n)
        hit = np.zeros(n, bool)
        alive = np.arange(n)
        zlen = view.zf - view.zb
        for _ in range(steps):
            if not len(alive):
                break
            v = np.stack([vx[alive], vy[alive], view.zf - t[alive]], -1)
            d = part.eval(v @ Rt)
            h = d < eps
            hit[alive[h]] = True
            t[alive] += np.maximum(d * .9, eps * .3)
            alive = alive[~h & (t[alive] < zlen)]
        if not hit.any():
            continue
        idx = np.nonzero(hit)[0]
        vh = np.stack([vx[idx], vy[idx], view.zf - t[idx]], -1)
        pw = vh @ Rt
        nw = _normal(part, pw, max(.5 / view.scale, 1e-5))
        _, mm = part.eval(pw, True)
        py, px = ty[idx], tx[idx]
        depth[py, px] = vh[:, 2]
        P[py, px] = pw
        N[py, px] = nw
        mat[py, px] = mm
        if shadows:
            sh[py, px] = _soft_shadow(part, pw + nw * eps * 2, L_world, eps, span * 1.5)
        if ao:
            aoa[py, px] = _ao(part, pw, nw, span * .06)
    hitm = np.isfinite(depth)
    Nv = (N.reshape(-1, 3) @ view.R.T).reshape(S, S, 3).astype(F32)
    G = GBuffer(hit=hitm, depth=depth, P=P, N=N, Nv=Nv, mat=mat, shadow=sh, ao=aoa, light=L_view,
                light_world=L_world, view=view, part=part, size=S)
    lm = part.landmarks()
    G["lm2d"] = project_landmarks(G, lm)
    lines = part.lines()
    if _EXP.get("aautoline", "1") != "0":
        for k, v in auto_lines(lm, lines).items():
            lines.setdefault(k, v)
    G["lines2d"] = project_lines(G, lines)
    return G


def auto_lines(lm, have):
    """fallback drawn lines from landmarks when a part gives none of that kind: the lip line through the mouth corners
    and centre, a nostril shadow under the nose base. Features lanes replace these with their own lines."""
    kinds = {L.kind for L in have.values()}
    out = {}
    ml, mc, mr = lm_get(lm, "mouth_l"), lm_get(lm, "mouth_c"), lm_get(lm, "mouth_r")
    if "lip" not in kinds and ml is not None and mr is not None and mc is not None:
        mid = 2 * mc - (ml + mr) / 2                       # Bezier control so the curve passes through mouth_c
        out["lip_line"] = Line(bezier_pts(mr, mid, ml, 12), "lip", 2.0, redraw=True)
    nb = lm_get(lm, "nose_base")
    if "nostril" not in kinds and nb is not None:
        w = .03 * (np.linalg.norm(ml - mr) / .2 if ml is not None and mr is not None else 1)
        for sx, s in ((1, "l"), (-1, "r")):
            out["nostril_" + s] = Line([nb + (sx * w * .3, .004, 0), nb + (sx * w, .006, -.01)], "nostril", 1.0, True)
    return out


def _visible(G, x, y, z, tol=None):
    S = G["size"]
    tol = tol if tol is not None else 3.0 / G["view"].scale
    xi, yi = np.clip(np.round(x - .5).astype(int), 0, S - 1), np.clip(np.round(y - .5).astype(int), 0, S - 1)
    inb = (x >= 0) & (x < S) & (y >= 0) & (y < S)
    dz = G["depth"][yi, xi]
    return inb & (~np.isfinite(dz) | (z >= dz - tol))


def project_landmarks(G, lm):
    out = {}
    if not lm:
        return out
    names = [k for k in lm if np.ndim(lm[k]) == 1 and np.size(lm[k]) == 3]
    if not names:
        return out
    pts = np.array([lm[k] for k in names], float)
    x, y, z = G["view"].project(pts)
    vis = _visible(G, x, y, z)
    S = G["size"]
    xi, yi = np.clip(x.astype(int), 0, S - 1), np.clip(y.astype(int), 0, S - 1)
    on_eye = np.isin(G["mat"][yi, xi], (SCLERA, IRIS, PUPIL, CORNEA))
    for i, k in enumerate(names):
        if k.lower().startswith(("eye_", "pupil_", "iris_")) and on_eye[i]:
            vis[i] = True
        out[k] = (float(x[i]), float(y[i]), bool(vis[i]))
    return out


def project_lines(G, lines):
    out = []
    for name, L in lines.items():
        x, y, z = G["view"].project(L.pts)
        out.append((name, L, np.stack([x, y], -1), _visible(G, x, y, z)))
    return out
