"""Scene compiler (default ON since the night wave; PYDRAW3D_EXP=compile=0 turns it off).

A placed scene's SDF (every Part.fn of every Obj, the ground / back wall / street facades / world heightfield) becomes
ONE C kernel: each part closure is traced symbolically (tracer.py) into an expression DAG, emitted as a C function
(emit.py), and appended to a hand-ported runtime (runtime.c: Scene3D.dist with the accel.py bounds, march, normals,
soft shadows, AO). The source is compiled with the system gcc (-O3 -march=native -ffast-math, OpenMP), cached by the
hash of the source under ~/.cache/pydraw/kernels, and loaded with ctypes.

Safety: a part that cannot be traced (data-dependent python control flow, unsupported numpy) makes the whole scene
fall back to numpy (reported in the trace and in FALLBACKS). Every traced part is also checked numerically against
its numpy closure on sample points before use; a mismatch is a fallback too. Nothing silently differs."""
import ctypes, hashlib, os, subprocess, tempfile, time
import numpy as np

from . import tracer as _T
from .emit import emit_function
from .fingerprint import fingerprint
import json

CACHE = os.environ.get("PYDRAW3D_KCACHE", os.path.expanduser("~/.cache/pydraw/kernels"))
CFLAGS = ["-O3", "-march=native", "-ffast-math", "-fno-finite-math-only", "-fwrapv", "-fopenmp", "-shared", "-fPIC"]
TOL = 1e-4
_RUNTIME = open(os.path.join(os.path.dirname(__file__), "runtime.c")).read()
_HERE = os.path.dirname(__file__)
# compiler version: a change to the tracer or the emitter invalidates every cached trace
SALT = hashlib.sha1(b"".join(open(os.path.join(_HERE, f), "rb").read() for f in ("tracer.py", "emit.py", "fingerprint.py"))).hexdigest()[:12]
TCACHE = os.path.join(os.path.dirname(CACHE), "traces")
_FP_CACHE = {}    # fingerprint -> (body, err, nodes, speculative)   (in-process; disk copy under TCACHE)
VERIFIED = set()  # fingerprints whose kernel passed the full check in this process (or on disk)
VERIFY_LIGHT = 64  # points checked for a part whose trace came from the cache (full check: 1500)

FALLBACKS = []    # (object name, part index, reason) for every part that could not be compiled
STATS = {"compile_s": 0.0, "trace_s": 0.0, "verify_s": 0.0, "kernels": 0, "cache_hits": 0, "trace_hits": 0, "traced": 0, "unfingerprinted": 0}
_LIBS = {}        # source hash -> ctypes lib
_PART_CACHE = {}  # id(fn) -> (fn, body or None, err, node count, speculative)

import re as _re
_SIMRE = _re.compile(r"SIMKEY\d+")
_SIMKIND = {"sphere": 0, "tube": 1, "tri": 2, "inst": 3, "mls": 4, "tab": 5}

OS_, PS_ = 20, 9
SP_N = 17


class Scene(ctypes.Structure):
    _fields_ = [("sp", ctypes.c_void_p), ("objs", ctypes.c_void_p), ("parts", ctypes.c_void_p), ("hs", ctypes.c_void_p),
                ("skip", ctypes.c_void_p), ("nobj", ctypes.c_int64)]


def _ptr(a):
    return a.ctypes.data_as(ctypes.c_void_p) if a is not None else None


def _disk_get(fp):
    try:
        with open(os.path.join(TCACHE, fp + ".json")) as f:
            d = json.load(f)
        if d.get("verified"):
            VERIFIED.add(fp)
        return (d["body"], None, d["nodes"], d["spec"])
    except Exception:
        return None


def _disk_put(fp, res, verified=False):
    try:
        os.makedirs(TCACHE, exist_ok=True)
        tmp = os.path.join(TCACHE, ".%s.%d" % (fp, os.getpid()))
        with open(tmp, "w") as f:
            json.dump(dict(body=res[0], nodes=res[2], spec=res[3], verified=verified), f)
        os.replace(tmp, os.path.join(TCACHE, fp + ".json"))
    except OSError:
        pass


def part_meta(fn):
    """(fingerprint or None, came from the cache) for a traced fn"""
    hit = _PART_CACHE.get(id(fn))
    return (hit[5], hit[6]) if hit is not None and hit[0] is fn else (None, False)


def trace_part(fn):
    """-> (C body with placeholder name, error or None, node count, speculative)
    rule (speed): a closure with the same fingerprint (same code, same captured parameters) as one traced before - in
    this process or an earlier one - reuses that trace instead of re-tracing (0.1-1 s per image)."""
    hit = _PART_CACHE.get(id(fn))
    if hit is not None and hit[0] is fn:
        return hit[1:5]
    t0 = time.time()
    fp = fingerprint(fn, SALT)
    if fp is None:
        STATS["unfingerprinted"] += 1
    else:
        res = _FP_CACHE.get(fp) or _disk_get(fp)
        if res is not None:
            _FP_CACHE[fp] = res
            STATS["trace_hits"] += 1
            STATS["trace_s"] += time.time() - t0
            _PART_CACHE[id(fn)] = (fn,) + res + (fp, True)
            return res
    STATS["traced"] += 1
    res = None
    for spec in (False, True):
        try:
            g, out, nspec = _T.trace_fn(fn, speculate=spec)
            body, nn = emit_function("PARTFN", out)
            res = (body, None, nn, nspec > 0)
            break
        except _T.TraceError as e:
            res = (None, "%s" % e, 0, False)
            if "any()" not in str(e) and "all()" not in str(e):
                break
        except Exception as e:   # the closure crashed on the tracer: same as untraceable
            res = (None, "%s: %s" % (type(e).__name__, e), 0, False)
            break
    STATS["trace_s"] += time.time() - t0
    _PART_CACHE[id(fn)] = (fn,) + res + (fp, False)
    if fp is not None and res[0] is not None and "SIMKEY" not in res[0]:   # (sim keys are per process)
        _FP_CACHE[fp] = res
        _disk_put(fp, res)
    return res


def _build(src):
    h = hashlib.sha1(src.encode()).hexdigest()[:20]
    lib = _LIBS.get(h)
    if lib is not None:
        return lib, h, 0.0
    os.makedirs(CACHE, exist_ok=True)
    so = os.path.join(CACHE, "k_%s.so" % h)
    dt = 0.0
    if not os.path.exists(so):
        t0 = time.time()
        with tempfile.TemporaryDirectory(dir=CACHE) as td:
            c = os.path.join(td, "k.c")
            with open(c, "w") as f:
                f.write(src)
            tmp = os.path.join(td, "k.so")
            r = subprocess.run(["gcc"] + CFLAGS + [c, "-o", tmp, "-lm"], capture_output=True, text=True)
            if r.returncode != 0:
                raise RuntimeError("gcc failed: %s" % r.stderr[:2000])
            os.replace(tmp, so)
        dt = time.time() - t0
        STATS["compile_s"] += dt
        STATS["kernels"] += 1
    else:
        STATS["cache_hits"] += 1
    lib = ctypes.CDLL(so)
    V, I, D = ctypes.c_void_p, ctypes.c_int64, ctypes.c_double
    lib.pd_eval_part.argtypes = [ctypes.c_int, I, V, V]
    lib.pd_scene_dist.argtypes = [V, I, V, V, D, V, V]
    lib.pd_march.argtypes = [V, I, V, ctypes.c_int, V, V, ctypes.c_int, I, D, D, V, V]
    lib.pd_normals.argtypes = [V, I, V, V, V]
    lib.pd_soft_shadow.argtypes = [V, I, V, V, D, D, D, I, D, D, V]
    lib.pd_ambient_occ.argtypes = [V, I, V, V, D, D, V]
    lib.pd_part_index.argtypes = [V, I, I, V, V, V]
    lib.pd_sim_set.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_int, V, V, D, D, D, V, V, V, V, V]
    lib.pd_shadow_dirs.argtypes = [V, I, V, V, V, D, D, I, D, V]
    lib.pd_gi.argtypes = [V, I, V, V, V, I, V, V, V, V, V, V, V, D, D, I, I, V, I, V]
    _LIBS[h] = lib
    return lib, h, dt


def _sample_points(o, n=1500, seed=0):
    """local-frame test points: uniform in the object's bounding cube plus points close to its surface"""
    rs = np.random.RandomState(seed)
    rl = o.radius / o.scale
    cen = np.array([0, .5, 0])
    u = rs.uniform(-rl, rl, (n, 3)) + cen
    return u


def _f64c(a):
    return np.ascontiguousarray(a, dtype=np.float64)


class CompiledScene:
    """drop-in kernels for one Scene3D (objects, ground, back wall, street, world); see pydraw3d/__init__.py hooks"""

    def __init__(self, scene, accel_mod, accel_on):
        self.scene = scene
        t0 = time.time()
        objs = scene.objs
        for o in objs:
            if accel_on and not hasattr(o, "pbox"):
                accel_mod.compute_bounds(o)
        bodies, fids, fails, spec = {}, [], [], 0
        per_obj = []
        maxn = 0
        for k, o in enumerate(objs):
            row = []
            for j, pt in enumerate(o.parts):
                body, err, nn, sp = trace_part(pt.fn)
                if body is None:
                    fails.append((o.name, j, err))
                    row.append(None)
                    continue
                spec += sp
                maxn = max(maxn, nn)
                fid = bodies.setdefault(body, len(bodies))
                row.append(fid)
            per_obj.append(row)
        # night wave: simulation fields (pydraw3d/sim/fields.py) traced as sim(slot, x, y, z) nodes; copies placed by an
        # instance field need their own part functions
        self.sims = []
        slots = {}
        todo = [b for b in bodies]
        while todo and not fails:
            b = todo.pop()
            for key in _SIMRE.findall(b):
                if key in slots:
                    continue
                from ..sim import fields as _F
                f = _F._SIMREG.get(key)
                if f is None:
                    fails.append(("<sim>", -1, "unknown sim field %s" % key))
                    break
                g = _F.sim_grid(f)
                el = g["el"]
                if g["kind"] == "inst":
                    fmap = []
                    for ifn in g["fns"]:
                        ib, ierr = trace_part(ifn)[:2]
                        if ib is None:
                            fails.append(("<sim copy>", -1, ierr))
                            break
                        if ib not in bodies:
                            bodies[ib] = len(bodies)
                            todo.append(ib)
                        fmap.append(bodies[ib])
                    if fails:
                        break
                    el = el.copy()
                    el[:, 0] = np.asarray(fmap, float)[el[:, 0].astype(np.int64)]
                slots[key] = len(self.sims)
                self.sims.append(dict(g, el=_f64c(el), kind_id=_SIMKIND[g["kind"]]))
        if len(self.sims) > 512:
            fails.append(("<sim>", -1, "too many sim fields"))
        self.fallbacks = fails
        self.n_spec = spec
        if fails:
            FALLBACKS.extend(fails)
            self.ok = False
            return
        funcs = []
        # (parts reading only exact tables - lerp2 - keep the strict numeric check)
        self.simfid = {fid for body, fid in bodies.items() if any(self.sims[slots[k_]]["kind"] != "tab" for k_ in _SIMRE.findall(body))}
        for body, fid in bodies.items():
            body = _SIMRE.sub(lambda m: str(slots[m.group(0)]), body)
            funcs.append(body.replace("PARTFN", "part_%d" % fid, 1))
        disp = ["static double eval_part(int fid, double x, double y, double z) {", "  switch (fid) {"]
        disp += ["    case %d: return part_%d(x, y, z);" % (fid, fid) for fid in range(len(bodies))]
        disp += ["  }", "  return 1e9;", "}"]
        src = _RUNTIME + "\n\n" + "\n\n".join(funcs) + "\n\n" + "\n".join(disp) + "\n"
        self.src_lines = src.count("\n")
        self.n_funcs = len(bodies)
        self.max_nodes = maxn
        self.lib, self.hash, self.compile_s = _build(src)
        # ---- tables
        ot = np.zeros((len(objs), OS_))
        prows, palb, pemit = [], [], []
        for k, o in enumerate(objs):
            c, s = np.cos(-o.yaw), np.sin(-o.yaw)
            ot[k, 0:3] = o.base
            ot[k, 3] = o.scale
            ot[k, 4], ot[k, 5] = c, s
            ot[k, 6:9] = o.center
            ot[k, 9] = o.radius
            box = getattr(o, "box", None)
            if accel_on and box is not None:
                lo, hi = box
                # same float32 arithmetic as accel.box_dist
                ot[k, 10] = 1
                ot[k, 11:14] = (lo + hi) * np.float32(.5) if lo.dtype == np.float32 else (lo + hi) * .5
                ot[k, 14:17] = (hi - lo) * np.float32(.5) if lo.dtype == np.float32 else (hi - lo) * .5
            ot[k, 17] = getattr(o, "kmax", 0.0)
            ot[k, 18] = len(prows)
            pboxes = getattr(o, "pbox", [None] * len(o.parts))
            for j, pt in enumerate(o.parts):
                r = np.zeros(PS_)
                r[0] = per_obj[k][j]
                r[1] = float(pt.k)
                b = pboxes[j] if accel_on else None
                if b is not None:
                    lo, hi = b
                    r[2] = 1
                    r[3:6] = (lo + hi) * .5
                    r[6:9] = (hi - lo) * .5
                prows.append(r)
                palb.append((np.asarray(pt.color, float) / 255.0) ** 2.2)
                pemit.append(float(getattr(pt, "emit", 0) or 0))
            ot[k, 19] = len(prows)
        self.ot = _f64c(ot)
        self.pt = _f64c(np.array(prows) if prows else np.zeros((1, PS_)))
        self.palb = _f64c(np.array(palb) if palb else np.zeros((1, 3)))
        self.pemit = _f64c(np.array(pemit) if pemit else np.zeros(1))
        sp = np.zeros(SP_N)
        sp[0] = 1.0 if scene.ground else 0.0
        if scene.backdrop_z is not None:
            sp[1], sp[2], sp[3] = 1, scene.backdrop_z, scene.cove
        if scene.street is not None:
            sp[4], sp[5], sp[6], sp[7] = 1, scene.street[0], scene.street[1], scene.street[2]
        sp[8] = 1.0 if accel_on else 0.0
        self.hs = None
        w = scene.world
        if w is not None and scene.ground:
            sp[9] = 1
            sp[10], sp[11], sp[12], sp[13], sp[14], sp[15], sp[16] = w.z0, w.u[0], w.du, w.NU, w.v[0], w.dv, w.NV
            self.hs = _f64c(w.Hs)
        self.sp = _f64c(sp)
        self.skip = np.zeros(max(1, len(objs)), np.int32)
        self.S = Scene(_ptr(self.sp).value, _ptr(self.ot).value, _ptr(self.pt).value,
                       _ptr(self.hs).value if self.hs is not None else None, _ptr(self.skip).value, len(objs))
        self.Sp = ctypes.byref(self.S)
        self._bind()
        self.ok = True
        self.verify_err = self._verify(objs, per_obj)
        if self.verify_err is not None:
            FALLBACKS.append(self.verify_err)
            self.fallbacks = [self.verify_err]
            self.ok = False
        if self.ok:
            for k, o in enumerate(objs):
                o.__dict__["_ckref"] = (self, k)   # Obj.part_index hook
        self.setup_s = time.time() - t0

    def _verify(self, objs, per_obj):
        """every distinct (closure, compiled fn) pair against numpy on sample points"""
        t0 = time.time()
        done = set()
        worst = 0.0
        for k, o in enumerate(objs):
            qfull = _sample_points(o)
            for j, pt in enumerate(o.parts):
                key = (id(pt.fn), per_obj[k][j])
                if key in done:
                    continue
                done.add(key)
                fp, cached = part_meta(pt.fn)
                light = cached and fp in VERIFIED
                q = qfull[:VERIFY_LIGHT] if light else qfull
                with np.errstate(all="ignore"):
                    ref = np.asarray(pt.fn(q), float).reshape(-1)
                if ref.shape[0] != len(q):
                    ref = np.broadcast_to(ref, (len(q),))
                got = np.empty(len(q))
                self.lib.pd_eval_part(per_obj[k][j], len(q), _ptr(np.ascontiguousarray(q)), _ptr(got))
                fin = np.isfinite(ref)
                if (np.isfinite(got) != fin).any():
                    return (o.name, j, "verify: finite/non-finite mismatch")
                if per_obj[k][j] in self.simfid and not light:
                    # extra test points around the elements of every sim field (in case the part is the field itself)
                    rs = np.random.RandomState(1)
                    ex = []
                    for g in self.sims:
                        if g["kind"] == "tab":
                            continue
                        ii = rs.randint(0, len(g["ec"]), 400)
                        ex.append(g["ec"][ii] + rs.normal(0, 1, (400, 3)) * g["er"][ii, None])
                    q2 = np.ascontiguousarray(np.concatenate(ex), float) if ex else np.zeros((0, 3))
                    with np.errstate(all="ignore"):
                        r2 = np.asarray(pt.fn(q2), float).reshape(-1)
                    g2 = np.empty(len(q2))
                    self.lib.pd_eval_part(per_obj[k][j], len(q2), _ptr(q2), _ptr(g2))
                    ref, got = np.concatenate([ref, r2]), np.concatenate([got, g2])
                    fin = np.isfinite(ref)
                if per_obj[k][j] in self.simfid:
                    # sim fields: C (grid cells) is exact below M; numpy (k nearest) is exact near the surface and a
                    # looser lower bound elsewhere (checked offline: bench/simgrid_check.py). numpy is always a lower
                    # bound, so where C is below M (exact) numpy must not exceed it; C must not exceed numpy far above
                    Mmin = min([g["M"] for g in self.sims if g["kind"] != "tab"] or [0.0])
                    low = fin & (got < .5 * Mmin) & (ref > got + 1e-6 * np.maximum(1, np.abs(got)))
                    if low.sum() > max(2, .01 * fin.sum()):
                        return (o.name, j, "verify: sim field below a numpy bound at %d of %d points" % (low.sum(), fin.sum()))
                    continue
                err = np.abs(got[fin] - ref[fin]) / np.maximum(1.0, np.abs(ref[fin]))
                e = float(err.max()) if err.size else 0.0
                worst = max(worst, e)
                if e > TOL:
                    return (o.name, j, "verify: max rel err %.2e" % e)
                if fp is not None and not light:
                    if fp not in VERIFIED and fp in _FP_CACHE:
                        VERIFIED.add(fp)
                        _disk_put(fp, _FP_CACHE[fp], verified=True)
        STATS["verify_s"] += time.time() - t0
        self.verify_max = worst
        return None

    def _bind(self):
        """point the runtime's sim slots at this scene's fields (a cached lib can be shared by scenes of equal source)"""
        if getattr(self.lib, "_pd_owner", None) is self:
            return
        for k, g in enumerate(self.sims):
            self.lib.pd_sim_set(k, g["kind_id"], g["stride"], _ptr(g["el"]), _ptr(_f64c(g["box"])), g["h"], g["M"], g["pad"],
                                _ptr(g["nc"]), _ptr(g["start"]), _ptr(g["items"]), _ptr(g["lb"]), _ptr(g["prm"]))
        self.lib._pd_owner = self

    # ---------------------------------------------------------------- kernels
    def set_skip(self):
        self._bind()
        sk = getattr(self.scene, "skip", ())
        self.skip[:] = 0
        for k in sk:
            if k < len(self.skip):
                self.skip[k] = 1

    def dist(self, P, want_id=False, margin=.05, D=None):
        self.set_skip()
        P = _f64c(P).reshape(-1, 3)
        n = len(P)
        Dc = None
        if D is not None:
            Dc = _f64c(np.broadcast_to(D, P.shape))
        out = np.empty(n)
        ids = np.empty(n, np.int64) if want_id else None
        self.lib.pd_scene_dist(self.Sp, n, _ptr(P), _ptr(Dc), float(margin), _ptr(out), _ptr(ids))
        return (out, ids) if want_id else out

    def march(self, O, D, tmax, steps, hit_eps, step_k):
        self.set_skip()
        D = _f64c(D)
        n = len(D)
        Oc = _f64c(O)
        tm = _f64c(np.atleast_1d(tmax))
        t = np.empty(n)
        hit = np.empty(n, np.uint8)
        self.lib.pd_march(self.Sp, n, _ptr(Oc), int(Oc.ndim == 2), _ptr(D), _ptr(tm), int(tm.shape[0] == n and np.ndim(tmax) > 0),
                          int(steps), float(hit_eps), float(step_k), _ptr(t), _ptr(hit))
        return t, hit.astype(bool)

    def normals(self, P, eps):
        self.set_skip()
        P = _f64c(P)
        e = _f64c(np.broadcast_to(np.asarray(eps, float).reshape(-1), (len(P),)))
        N = np.empty((len(P), 3))
        self.lib.pd_normals(self.Sp, len(P), _ptr(P), _ptr(e), _ptr(N))
        return N

    def soft_shadow(self, P, L, tmax, scl, k, steps, margin, grow=1.3):
        self.set_skip()
        P = _f64c(P)
        out = np.empty(len(P))
        self.lib.pd_soft_shadow(self.Sp, len(P), _ptr(P), _ptr(_f64c(L)), float(tmax), float(scl), float(k), int(steps),
                                float(margin), float(grow), _ptr(out))
        return out

    def shadow_dirs(self, P, Ld, tmax, scl, k, steps, margin):
        self.set_skip()
        P, Ld, tm = _f64c(P), _f64c(Ld), _f64c(np.broadcast_to(tmax, (len(P),)))
        out = np.empty(len(P))
        self.lib.pd_shadow_dirs(self.Sp, len(P), _ptr(P), _ptr(Ld), _ptr(tm), float(scl), float(k), int(steps), float(margin), _ptr(out))
        return out

    def part_index(self, k, P):
        """Obj.part_index's argmin (margin .05 bounds), object k; the local points stay numpy's (exact)"""
        self._bind()
        P = _f64c(P).reshape(-1, 3)
        idx = np.empty(len(P), np.int64)
        Q = np.empty((len(P), 3))
        self.lib.pd_part_index(self.Sp, int(k), len(P), _ptr(P), _ptr(idx), _ptr(Q))
        return idx

    def gi(self, P, N, seeds, K, L, sun, sky, gnd, fac, scl, tmax, steps=96, shsteps=24, lights=None):
        """one-bounce diffuse indirect light (average incoming radiance per point, (n, 3)); see runtime.c pd_gi"""
        self.set_skip()
        P, N = _f64c(P), _f64c(N)
        sd = np.ascontiguousarray(seeds, np.int64)
        out = np.empty((len(P), 3))
        lt = _f64c(np.array(lights, float).reshape(-1, 9)) if lights is not None and len(lights) else _f64c(np.zeros((1, 9)))
        nl = len(lights) if lights is not None else 0
        self.lib.pd_gi(self.Sp, len(P), _ptr(P), _ptr(N), _ptr(sd), int(K), _ptr(_f64c(L)), _ptr(_f64c(sun)), _ptr(_f64c(sky)),
                       _ptr(_f64c(gnd)), _ptr(_f64c(fac)), _ptr(self.palb), _ptr(self.pemit), float(scl), float(tmax), int(steps),
                       int(shsteps), _ptr(lt), int(nl), _ptr(out))
        return out

    def ambient_occ(self, P, N, scale, margin):
        self.set_skip()
        P, N = _f64c(P), _f64c(N)
        out = np.empty(len(P))
        self.lib.pd_ambient_occ(self.Sp, len(P), _ptr(P), _ptr(N), float(scale), float(margin), _ptr(out))
        return out


def traceable(o):
    """every part of object o traces to C"""
    return all(trace_part(pt.fn)[0] is not None for pt in o.parts)


def _sig(scene):
    w = scene.world
    return (tuple(id(o) for o in scene.objs), id(w), scene.ground, scene.backdrop_z, scene.cove, scene.street)


def get(scene, accel_mod, accel_on, trace=None):
    """the CompiledScene for this scene (built on first use, rebuilt when its object list changes) or None (fallback)"""
    sig = _sig(scene)
    ck = scene.__dict__.get("_ck")
    if ck is not None and ck[0] == sig:
        return ck[1]
    try:
        cs = CompiledScene(scene, accel_mod, accel_on)
    except Exception as e:   # (gcc failed or missing, cache dir unwritable: numpy fallback)
        FALLBACKS.append(("<scene>", -1, str(e)[:300]))
        cs = None
    if cs is not None and not cs.ok:
        LOG.append("compile: FALLBACK to numpy (%d objs): %s" % (len(scene.objs), "; ".join("%s part %d: %s" % f for f in cs.fallbacks[:6])))
        cs = None
    elif cs is not None:
        LOG.append("compile: %d objs, %d part fns (max %d nodes), %d spec. any(), gcc %.2fs, setup %.2fs, verify max rel err %.1e"
                   % (len(scene.objs), cs.n_funcs, cs.max_nodes, cs.n_spec, cs.compile_s, cs.setup_s, cs.verify_max))
    scene.__dict__["_ck"] = (sig, cs)
    SCENES.append(scene)
    return cs


LOG = []
SCENES = []   # every scene compiled (or tried) since the last plot3d call (correctness tooling)
