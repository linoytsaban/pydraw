"""Structural fingerprint of a Part.fn closure, so a traced kernel is reused across images (and processes) for the same
model with the same parameters, without re-tracing.

The value a closure computes is fixed by: its code (bytecode, constants, names), its default arguments, the contents
of its closure cells, and the globals it reads. All of those are hashed recursively (numbers by repr, numpy arrays by
dtype/shape/bytes, containers and plain objects by their contents, nested functions by their own fingerprint).
Anything the hasher does not understand (an rng, an open file, an object with __slots__ only, a cycle deeper than
the limit) makes the fingerprint None: that closure is simply traced afresh, as before. Module-level functions and
modules hash by name plus code, so a changed source file changes the key."""
import hashlib, types
import numpy as np

_MAXDEPTH = 24
_FN_MEMO = {}   # id(function without closure) -> (function, digest): module-level helpers are stable in-process


class _Unhashable(Exception):
    pass


def _code(h, co, depth):
    h.update(b"C")
    h.update(co.co_code)
    h.update(repr(co.co_names).encode())
    h.update(repr(co.co_varnames).encode())
    h.update(repr(co.co_freevars).encode())
    for c in co.co_consts:
        if isinstance(c, types.CodeType):
            _code(h, c, depth + 1)
        else:
            h.update(repr(c).encode())
            h.update(b";")


def _fn_digest(f, depth, seen):
    if f.__closure__ is None and not f.__defaults__ and not f.__kwdefaults__:
        m = _FN_MEMO.get(id(f))
        if m is not None and m[0] is f:
            return m[1]
    h = hashlib.sha1()
    h.update(("%s.%s" % (f.__module__, f.__qualname__)).encode())
    _code(h, f.__code__, depth)
    _val(h, f.__defaults__, depth + 1, seen)
    _val(h, f.__kwdefaults__, depth + 1, seen)
    for c in (f.__closure__ or ()):
        try:
            v = c.cell_contents
        except ValueError:
            h.update(b"<emptycell>")
            continue
        _val(h, v, depth + 1, seen)
    # globals the code (and its nested code objects) reads
    names = set()

    def collect(co):
        names.update(co.co_names)
        for c in co.co_consts:
            if isinstance(c, types.CodeType):
                collect(c)
    collect(f.__code__)
    g = f.__globals__
    for n in sorted(names):
        if n in g:
            h.update(n.encode())
            _val(h, g[n], depth + 1, seen, glob=True)
    d = h.digest()
    if f.__closure__ is None and not f.__defaults__ and not f.__kwdefaults__:
        _FN_MEMO[id(f)] = (f, d)
    return d


def _val(h, v, depth, seen, glob=False):
    if depth > _MAXDEPTH:
        raise _Unhashable("too deep")
    if v is None or isinstance(v, (bool, int, float, complex, str, bytes, np.generic)):
        h.update(("%s:%r;" % (type(v).__name__, v)).encode())
        return
    if isinstance(v, np.ndarray):
        if v.dtype == object:
            h.update(b"objarr")
            for x in v.reshape(-1):
                _val(h, x, depth + 1, seen)
            return
        h.update(("nd:%s:%s;" % (v.dtype.str, v.shape)).encode())
        h.update(np.ascontiguousarray(v).tobytes())
        return
    if isinstance(v, types.ModuleType):
        h.update(("mod:%s;" % v.__name__).encode())
        return
    if isinstance(v, type):
        h.update(("type:%s.%s;" % (v.__module__, v.__qualname__)).encode())
        return
    if isinstance(v, (types.BuiltinFunctionType, np.ufunc)):
        h.update(("builtin:%s.%s;" % (getattr(v, "__module__", ""), getattr(v, "__name__", repr(v)))).encode())
        return
    if isinstance(v, types.FunctionType):
        if id(v) in seen:
            h.update(b"<rec>")
            return
        seen.add(id(v))
        h.update(_fn_digest(v, depth, seen))
        seen.discard(id(v))
        return
    if isinstance(v, types.MethodType):
        h.update(b"meth")
        _val(h, v.__func__, depth + 1, seen)
        _val(h, v.__self__, depth + 1, seen)
        return
    if isinstance(v, (list, tuple)):
        h.update(("%s%d[" % (type(v).__name__, len(v))).encode())
        for x in v:
            _val(h, x, depth + 1, seen)
        h.update(b"]")
        return
    if isinstance(v, (set, frozenset)):
        h.update(b"set[")
        for r in sorted(repr(x) for x in v):
            h.update(r.encode())
        h.update(b"]")
        return
    if isinstance(v, dict):
        if glob and len(v) > 64:
            raise _Unhashable("large global dict")
        h.update(("dict%d{" % len(v)).encode())
        for k in sorted(v, key=repr):
            h.update(repr(k).encode())
            _val(h, v[k], depth + 1, seen)
        h.update(b"}")
        return
    if isinstance(v, (types.GeneratorType, np.random.RandomState, np.random.Generator)):
        raise _Unhashable(type(v).__name__)
    if hasattr(v, "__dict__") and not isinstance(v, type):
        if id(v) in seen:
            h.update(b"<recobj>")
            return
        seen.add(id(v))
        h.update(("obj:%s.%s{" % (type(v).__module__, type(v).__qualname__)).encode())
        d = vars(v)
        for k in sorted(d):
            if k.startswith("_ck"):
                continue
            h.update(k.encode())
            _val(h, d[k], depth + 1, seen)
        if isinstance(v, dict):
            _val(h, dict(v), depth + 1, seen)
        h.update(b"}")
        seen.discard(id(v))
        return
    raise _Unhashable(type(v).__name__)


def fingerprint(fn, salt=""):
    """hex digest or None"""
    try:
        h = hashlib.sha1(salt.encode())
        _val(h, fn, 0, set())
        return h.hexdigest()
    except (_Unhashable, RecursionError, TypeError, ValueError):
        return None
