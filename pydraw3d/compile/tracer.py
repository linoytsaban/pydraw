"""Symbolic tracer for pydraw3d SDF closures.

A Part.fn is called with a TA ("traced array") standing in for the (N, 3) point array. A TA holds a numpy OBJECT array
of expression nodes for the per-point trailing shape (the N axis is symbolic): p is TA(tail=(3,)), p[:, 0] is
TA(tail=()), h[:, None] * ba is TA(tail=(3,)). Every numpy op sdf.py and the models use maps to per-point scalar
nodes, hash-consed into a DAG (so common sub-expressions are shared automatically).

Anything that depends on the DATA (python `if` on a traced value, reductions over the point axis, indexing the point
axis with something other than `:` or a traced mask, writing traced values into a plain numpy array) raises
TraceError, and the caller falls back to numpy for that part. Masked evaluation (`out[m] = f(q[m])`) is traced as
`where(m, f(q), out)`: identical values per point, f is just evaluated everywhere.
"""
import numpy as np


class TraceError(Exception):
    pass


# ---------------------------------------------------------------- DAG
class Node:
    __slots__ = ("op", "args", "val", "dt", "id")

    def __init__(self, op, args, val, dt, id_):
        self.op, self.args, self.val, self.dt, self.id = op, args, val, dt, id_


class Graph:
    """hash-consing node store (one per trace session)"""

    def __init__(self):
        self.nodes = []
        self.memo = {}

    def mk(self, op, args=(), val=None, dt="f"):
        key = (op, tuple(a.id for a in args), val, dt)
        n = self.memo.get(key)
        if n is None:
            n = Node(op, tuple(args), val, dt, len(self.nodes))
            self.nodes.append(n)
            self.memo[key] = n
        return n

    def const(self, v, dt=None):
        if dt is None:
            if isinstance(v, (bool, np.bool_)):
                dt = "b"
            elif isinstance(v, (int, np.integer)):
                dt = "i"
            else:
                dt = "f"
        if dt == "f":
            v = float(v)
        elif dt == "i":
            v = int(v)
        else:
            v = bool(v)
        return self.mk("c", (), v, dt)


G = None          # active graph
SPECULATE = False  # .any()/.all() on traced masks return True (only safe as guards of masked writes; verified numerically)
SPEC_USED = [0]


def _dt_of_kind(k):
    return {"b": "b", "i": "i", "u": "i", "f": "f"}.get(k)


# ---------------------------------------------------------------- conversion helpers
def _as_nodes(x, tail_nd):
    """x -> (object array of nodes, tail shape). Constants are aligned to the per-point trailing shape."""
    if isinstance(x, TA):
        return x.c, x.c.shape
    if isinstance(x, Node):
        a = np.empty((), object)
        a[()] = x
        return a, ()
    if isinstance(x, (list, tuple)):
        if any(isinstance(e, TA) for e in x):
            raise TraceError("list mixing traced arrays")
    a = np.asarray(x)
    k = _dt_of_kind(a.dtype.kind)
    if k is None:
        raise TraceError("unsupported constant dtype %s" % a.dtype)
    # leading dims beyond the trailing shape align with the point axis: must be 1 (broadcast)
    while a.ndim > tail_nd:
        if a.shape[0] != 1:
            raise TraceError("constant of shape %s cannot broadcast against the point axis" % (a.shape,))
        a = a[0]
    out = np.empty(a.shape, object)
    for idx in np.ndindex(a.shape):
        out[idx] = G.const(a[idx].item(), k)
    return out, a.shape


def _bcast(*xs):
    nd = max([x.c.ndim for x in xs if isinstance(x, TA)] + [0])
    arrs = [_as_nodes(x, nd)[0] for x in xs]
    try:
        return np.broadcast_arrays(*arrs)
    except ValueError:
        raise TraceError("trailing shapes do not broadcast")


def _wrap(objarr):
    return TA(objarr)


def _map(fn, *xs):
    arrs = _bcast(*xs)
    out = np.empty(arrs[0].shape, object)
    for idx in np.ndindex(out.shape):
        out[idx] = fn(*[a[idx] for a in arrs])
    return TA(out)


# ---------------------------------------------------------------- scalar node ops (with dtype rules)
def _promote(*ns):
    dts = [n.dt for n in ns]
    if "f" in dts:
        return "f"
    if "i" in dts:
        return "i"
    return "b"


def _tof(n):
    return n if n.dt == "f" else (G.const(float(n.val)) if n.op == "c" else G.mk("tof", (n,), dt="f"))


def _toi(n):
    return n if n.dt == "i" else G.mk("toi", (n,), dt="i")


def _fold(op, args, dt):
    """constant folding through numpy (float64 / int64 semantics)"""
    if all(a.op == "c" for a in args):
        vals = [a.val for a in args]
        try:
            with np.errstate(all="ignore"):
                r = _NP_EVAL[op](*[np.float64(v) if a.dt == "f" else (np.int64(v) if a.dt == "i" else np.bool_(v)) for v, a in zip(vals, args)])
            return G.const(r.item() if hasattr(r, "item") else r, dt)
        except KeyError:
            return None
    return None


def binop(op, a, b):
    dt = _promote(a, b)
    if op in ("div", "pow_f", "atan2", "hypot", "fmod_f", "copysign"):
        dt = "f"
    if op in ("add", "sub", "mul") and dt == "b":
        op = {"add": "or", "mul": "and", "sub": "xor"}[op]
    if op in ("and_", "or_", "xor_"):
        if dt == "f":
            raise TraceError("bitwise op on floats")
        op = {"and_": "band", "or_": "bor", "xor_": "bxor"}[op] if dt == "i" else {"and_": "and", "or_": "or", "xor_": "xor"}[op]
    if op in ("shl", "shr") and dt != "i":
        a, b = _toi(a), _toi(b)
        dt = "i"
    if op in ("lt", "le", "gt", "ge", "eq", "ne"):
        r = _fold(op, (a, b), "b")
        return r if r is not None else G.mk(op, (a, b), dt="b")
    if op == "div":
        a, b = _tof(a), _tof(b)
    elif dt == "f":
        a, b = _tof(a), _tof(b)
    elif dt == "i" and op not in ("shl", "shr"):
        a, b = _toi(a), _toi(b)
    r = _fold(op, (a, b), dt)
    return r if r is not None else G.mk(op, (a, b), dt=dt)


def unop(op, a):
    if op in ("neg", "abs", "sign", "square") and a.dt == "i":
        r = _fold(op, (a,), "i")
        return r if r is not None else G.mk(op, (a,), dt="i")
    if op == "not":
        if a.dt == "b":
            r = _fold(op, (a,), "b")
            return r if r is not None else G.mk("not", (a,), dt="b")
        if a.dt == "i":
            return G.mk("binv", (a,), dt="i")
        raise TraceError("invert on floats")
    if op in ("isfinite", "isnan"):
        return G.mk(op, (_tof(a),), dt="b")
    if op in ("floor", "ceil", "rint", "trunc") and a.dt == "i":
        return _tof(a)
    a = _tof(a)
    r = _fold(op, (a,), "f")
    return r if r is not None else G.mk(op, (a,), dt="f")


def where_n(c, a, b):
    if c.dt != "b":
        c = binop("ne", c, G.const(0, c.dt))
    if c.op == "c":
        return a if c.val else b
    dt = _promote(a, b)
    if dt == "f":
        a, b = _tof(a), _tof(b)
    elif dt == "i":
        a, b = _toi(a), _toi(b)
    if a is b:
        return a
    return G.mk("where", (c, a, b), dt=dt)


_NP_EVAL = {
    "add": np.add, "sub": np.subtract, "mul": np.multiply, "div": np.true_divide, "floordiv": np.floor_divide,
    "mod": np.mod, "pow": np.power, "pow_f": np.power, "max": np.maximum, "min": np.minimum, "atan2": np.arctan2, "hypot": np.hypot,
    "lt": np.less, "le": np.less_equal, "gt": np.greater, "ge": np.greater_equal, "eq": np.equal, "ne": np.not_equal,
    "and": np.logical_and, "or": np.logical_or, "xor": np.logical_xor, "band": np.bitwise_and, "bor": np.bitwise_or,
    "bxor": np.bitwise_xor, "shl": np.left_shift, "shr": np.right_shift, "copysign": np.copysign,
    "neg": np.negative, "abs": np.abs, "sqrt": np.sqrt, "exp": np.exp, "log": np.log, "sin": np.sin, "cos": np.cos,
    "tan": np.tan, "atan": np.arctan, "asin": np.arcsin, "acos": np.arccos, "tanh": np.tanh, "sinh": np.sinh, "cosh": np.cosh,
    "floor": np.floor, "ceil": np.ceil, "rint": np.rint, "trunc": np.trunc, "sign": np.sign, "square": np.square,
    "log1p": np.log1p, "expm1": np.expm1, "log2": np.log2, "log10": np.log10, "exp2": np.exp2, "cbrt": np.cbrt,
    "not": np.logical_not,
}

_UF_BIN = {
    np.add: "add", np.subtract: "sub", np.multiply: "mul", np.true_divide: "div", np.floor_divide: "floordiv",
    np.remainder: "mod", np.power: "pow", np.float_power: "pow_f", np.maximum: "max", np.minimum: "min", np.fmax: "max", np.fmin: "min",
    np.arctan2: "atan2", np.hypot: "hypot", np.less: "lt", np.less_equal: "le", np.greater: "gt", np.greater_equal: "ge",
    np.equal: "eq", np.not_equal: "ne", np.logical_and: "and_l", np.logical_or: "or_l", np.logical_xor: "xor_l",
    np.bitwise_and: "and_", np.bitwise_or: "or_", np.bitwise_xor: "xor_", np.left_shift: "shl", np.right_shift: "shr",
    np.copysign: "copysign", np.fmod: "fmod_f",
}
_UF_UN = {
    np.negative: "neg", np.positive: "pos", np.absolute: "abs", np.fabs: "abs", np.sqrt: "sqrt", np.exp: "exp", np.log: "log",
    np.sin: "sin", np.cos: "cos", np.tan: "tan", np.arctan: "atan", np.arcsin: "asin", np.arccos: "acos", np.tanh: "tanh",
    np.sinh: "sinh", np.cosh: "cosh", np.floor: "floor", np.ceil: "ceil", np.rint: "rint", np.trunc: "trunc", np.sign: "sign",
    np.square: "square", np.log1p: "log1p", np.expm1: "expm1", np.log2: "log2", np.log10: "log10", np.exp2: "exp2",
    np.cbrt: "cbrt", np.logical_not: "not", np.invert: "not", np.isfinite: "isfinite", np.isnan: "isnan",
    np.reciprocal: "recip", np.deg2rad: "deg2rad", np.radians: "deg2rad", np.rad2deg: "rad2deg", np.degrees: "rad2deg",
}


def _bin_scalar(op):
    def f(a, b):
        if op in ("and_l", "or_l", "xor_l"):
            a2 = a if a.dt == "b" else binop("ne", a, G.const(0, a.dt))
            b2 = b if b.dt == "b" else binop("ne", b, G.const(0, b.dt))
            return binop({"and_l": "and_", "or_l": "or_", "xor_l": "xor_"}[op], a2, b2)
        if op == "pow":
            if b.op == "c" and b.val == 2:
                return binop("mul", a, a)
            if b.op == "c" and b.val == 3:
                return binop("mul", binop("mul", a, a), a)
            if b.op == "c" and b.val == 1:
                return a if a.dt != "b" else _toi(a)
            if b.op == "c" and b.val == .5:
                return unop("sqrt", a)
            if a.dt == "i" and b.dt == "i":
                raise TraceError("int ** traced int")
            return binop("pow_f", a, b)
        return binop(op, a, b)
    return f


def _un_scalar(op):
    def f(a):
        if op == "pos":
            return a
        if op == "recip":
            return binop("div", G.const(1.0), a)
        if op == "deg2rad":
            return binop("mul", _tof(a), G.const(np.pi / 180))
        if op == "rad2deg":
            return binop("mul", _tof(a), G.const(180 / np.pi))
        if op == "square":
            return binop("mul", a, a)
        return unop(op, a)
    return f


# ---------------------------------------------------------------- traced array
_HANDLED = {}


def implements(*fns):
    def deco(f):
        for fn in fns:
            _HANDLED[fn] = f
        return f
    return deco


class TA:
    __array_priority__ = 1000

    def __init__(self, c):
        self.c = c   # object array of Nodes, shape = trailing shape

    # -- shape-ish attributes (the point axis reports length 1: arrays built from len(p) broadcast along it)
    @property
    def shape(self):
        return (1,) + self.c.shape

    @property
    def ndim(self):
        return 1 + self.c.ndim

    @property
    def dtype(self):
        dts = {n.dt for n in self.c.flat}
        return np.dtype(np.float64 if ("f" in dts or not dts) else (np.int64 if "i" in dts else bool))

    @property
    def size(self):
        raise TraceError("size of the point axis")

    def __len__(self):
        return 1

    @property
    def T(self):
        raise TraceError(".T on traced array")

    def __bool__(self):
        raise TraceError("data-dependent python control flow (bool of a traced array)")

    def __float__(self):
        raise TraceError("float() of a traced array")

    __int__ = __index__ = __float__

    def __iter__(self):
        raise TraceError("iteration over the point axis")

    def __array__(self, *a, **k):
        raise TraceError("traced array converted to a plain numpy array")

    def __repr__(self):
        return "TA(tail=%s)" % (self.c.shape,)

    # -- numpy protocols
    def __array_ufunc__(self, uf, method, *inputs, **kw):
        out = kw.pop("out", None)
        if out is not None:
            raise TraceError("ufunc out= on traced array")
        if kw.get("where", True) is not True:
            raise TraceError("ufunc where=")
        if method == "__call__":
            if uf in _UF_BIN and len(inputs) == 2:
                return _map(_bin_scalar(_UF_BIN[uf]), *inputs)
            if uf in _UF_UN and len(inputs) == 1:
                return _map(_un_scalar(_UF_UN[uf]), inputs[0])
            if uf is np.matmul:
                return _matmul(*inputs)
            if uf.__name__ == "clip":
                return _clip(*inputs)
            raise TraceError("ufunc %s not supported" % uf.__name__)
        if method == "reduce" and uf in (np.maximum, np.minimum, np.add, np.multiply, np.logical_or, np.logical_and):
            ax = kw.get("axis", 0)
            return _reduce(inputs[0], {np.maximum: "max", np.minimum: "min", np.add: "add", np.multiply: "mul",
                                       np.logical_or: "or_l", np.logical_and: "and_l"}[uf], ax, kw.get("keepdims", False))
        raise TraceError("ufunc method %s.%s" % (uf.__name__, method))

    def __array_function__(self, func, types, args, kwargs):
        f = _HANDLED.get(func)
        if f is None:
            raise TraceError("numpy function %s not supported" % getattr(func, "__name__", func))
        return f(*args, **kwargs)

    # -- operators
    def _b(self, other, op, rev=False):
        return _map(_bin_scalar(op), other, self) if rev else _map(_bin_scalar(op), self, other)

    __add__ = lambda s, o: s._b(o, "add")
    __radd__ = lambda s, o: s._b(o, "add", True)
    __sub__ = lambda s, o: s._b(o, "sub")
    __rsub__ = lambda s, o: s._b(o, "sub", True)
    __mul__ = lambda s, o: s._b(o, "mul")
    __rmul__ = lambda s, o: s._b(o, "mul", True)
    __truediv__ = lambda s, o: s._b(o, "div")
    __rtruediv__ = lambda s, o: s._b(o, "div", True)
    __floordiv__ = lambda s, o: s._b(o, "floordiv")
    __rfloordiv__ = lambda s, o: s._b(o, "floordiv", True)
    __mod__ = lambda s, o: s._b(o, "mod")
    __rmod__ = lambda s, o: s._b(o, "mod", True)
    __pow__ = lambda s, o: s._b(o, "pow")
    __rpow__ = lambda s, o: s._b(o, "pow", True)
    __lt__ = lambda s, o: s._b(o, "lt")
    __le__ = lambda s, o: s._b(o, "le")
    __gt__ = lambda s, o: s._b(o, "gt")
    __ge__ = lambda s, o: s._b(o, "ge")
    __eq__ = lambda s, o: s._b(o, "eq")
    __ne__ = lambda s, o: s._b(o, "ne")
    __and__ = lambda s, o: s._b(o, "and_")
    __rand__ = lambda s, o: s._b(o, "and_", True)
    __or__ = lambda s, o: s._b(o, "or_")
    __ror__ = lambda s, o: s._b(o, "or_", True)
    __xor__ = lambda s, o: s._b(o, "xor_")
    __rxor__ = lambda s, o: s._b(o, "xor_", True)
    __lshift__ = lambda s, o: s._b(o, "shl")
    __rshift__ = lambda s, o: s._b(o, "shr")
    __neg__ = lambda s: _map(_un_scalar("neg"), s)
    __pos__ = lambda s: s
    __abs__ = lambda s: _map(_un_scalar("abs"), s)
    __invert__ = lambda s: _map(_un_scalar("not"), s)
    __hash__ = None

    def __matmul__(self, o):
        return _matmul(self, o)

    def __rmatmul__(self, o):
        return _matmul(o, self)

    # -- indexing
    def _tailkey(self, key):
        if not isinstance(key, tuple):
            key = (key,)
        if not key:
            return self, ()
        k0, rest = key[0], key[1:]
        if k0 is Ellipsis:
            return self, key   # ... covers the point axis (and maybe more): apply the whole key to the tail
        if isinstance(k0, slice) and k0 == slice(None):
            return self, rest
        if isinstance(k0, TA) and k0.c.shape == () and k0.c[()].dt == "b":
            return k0, rest   # boolean point mask
        raise TraceError("indexing the point axis with %r" % (k0,))

    def __getitem__(self, key):
        m, rest = self._tailkey(key)
        for k in (rest if isinstance(rest, tuple) else (rest,)):
            if isinstance(k, TA):
                raise TraceError("traced index into the trailing axes")
        if rest is not None and len(rest) and rest[0] is Ellipsis and m is self:
            # p[..., 0]: Ellipsis spans the point axis and leading tail axes
            sub = self.c[rest]
        else:
            sub = self.c[rest] if rest else self.c
        if isinstance(sub, Node):
            a = np.empty((), object)
            a[()] = sub
            sub = a
        return TA(np.array(sub, dtype=object, copy=True) if sub.shape else sub)

    def __setitem__(self, key, val):
        m, rest = self._tailkey(key)
        if isinstance(rest, tuple) and any(isinstance(k, TA) for k in rest):
            raise TraceError("traced index into the trailing axes")
        tgt = self.c[rest] if rest else self.c
        tshape = tgt.shape if isinstance(tgt, np.ndarray) else ()
        new = _bcast_to(val, tshape)
        if m is not self:
            mask = m.c[()]
            cur = tgt if isinstance(tgt, np.ndarray) else np.array(tgt, dtype=object)
            out = np.empty(tshape, object)
            for idx in np.ndindex(tshape):
                out[idx] = where_n(mask, new[idx], cur[idx])
            new = out
        if rest:
            if tshape == ():
                self.c[rest] = new[()]
            else:
                self.c[rest] = new
        else:
            self.c = np.array(new, dtype=object, copy=True)
            if self.c.shape != tshape:
                self.c = np.broadcast_to(self.c, tshape).copy()

    # -- methods
    def copy(self, *a, **k):
        return TA(self.c.copy())

    def astype(self, dtype, *a, **k):
        d = np.dtype(dtype)
        if d.kind == "f":
            return _map(_tof, self)
        if d.kind in "iu":
            return _map(lambda n: _toi(n) if n.dt != "f" else G.mk("toi", (n,), dt="i"), self)
        if d.kind == "b":
            return _map(lambda n: n if n.dt == "b" else binop("ne", n, G.const(0, n.dt)), self)
        raise TraceError("astype %s" % d)

    def reshape(self, *shape, **k):
        if len(shape) == 1 and isinstance(shape[0], tuple):
            shape = shape[0]
        if shape and shape[0] == -1 and tuple(shape[1:]) == self.c.shape:
            return self
        if tuple(shape) in ((-1,), (len(self), )) and self.c.shape in ((), (1,)):
            return TA(self.c.reshape(()))
        raise TraceError("reshape %s of tail %s" % (shape, self.c.shape))

    def ravel(self):
        return self.reshape(-1)

    def sum(self, axis=None, keepdims=False, **k):
        return _reduce(self, "add", axis, keepdims)

    def max(self, axis=None, keepdims=False, **k):
        return _reduce(self, "max", axis, keepdims)

    def min(self, axis=None, keepdims=False, **k):
        return _reduce(self, "min", axis, keepdims)

    def prod(self, axis=None, keepdims=False, **k):
        return _reduce(self, "mul", axis, keepdims)

    def mean(self, axis=None, keepdims=False, **k):
        s = _reduce(self, "add", axis, keepdims)
        ax = axis if axis >= 0 else axis + self.ndim
        return s / self.shape[ax]

    def clip(self, lo=None, hi=None, **k):
        return _clip(self, lo, hi)

    def any(self, axis=None, **k):
        if axis is None or axis == 0 or axis == -self.ndim:
            if SPECULATE:
                SPEC_USED[0] += 1
                return True
            raise TraceError("data-dependent .any() over the point axis")
        return _reduce(self.astype(bool), "or_l", axis, k.get("keepdims", False))

    def all(self, axis=None, **k):
        if axis is None or axis == 0 or axis == -self.ndim:
            if SPECULATE:
                SPEC_USED[0] += 1
                return True
            raise TraceError("data-dependent .all() over the point axis")
        return _reduce(self.astype(bool), "and_l", axis, k.get("keepdims", False))

    def __round__(self, nd=0):
        return _round(self, nd)

    def dot(self, o):
        return _matmul(self, o)


def _bcast_to(val, shape):
    if isinstance(val, TA):
        arr = val.c
    else:
        arr, _ = _as_nodes(val, len(shape))
    try:
        return np.broadcast_to(arr, shape)
    except ValueError:
        raise TraceError("assignment shape mismatch")


def _norm_axis(x, axis):
    nd = x.ndim
    if axis is None:
        raise TraceError("reduction over the point axis")
    if isinstance(axis, tuple):
        raise TraceError("tuple axis")
    ax = axis + nd if axis < 0 else axis
    if ax == 0:
        raise TraceError("reduction over the point axis")
    return ax - 1   # tail axis


def _reduce(x, op, axis, keepdims=False):
    if not isinstance(x, TA):
        raise TraceError("reduce of non-traced")
    ax = _norm_axis(x, axis)
    f = _bin_scalar(op)
    c = np.moveaxis(x.c, ax, -1)
    out = np.empty(c.shape[:-1], object)
    for idx in np.ndindex(out.shape):
        row = c[idx]
        acc = row[0]
        for n in row[1:]:
            acc = f(acc, n)
        out[idx] = acc
    if keepdims:
        out = np.expand_dims(out, ax)
    return TA(out)


def _matmul(a, b):
    ta, tb = isinstance(a, TA), isinstance(b, TA)
    A = a.c if ta else _as_nodes(a, np.ndim(a))[0]
    B = b.c if tb else _as_nodes(b, np.ndim(b))[0]
    if not ta and A.ndim == 2 and tb:
        raise TraceError("const @ traced (row-vector side ambiguous)")
    if B.ndim == 1:
        if A.ndim != 1 or A.shape[0] != B.shape[0]:
            raise TraceError("matmul shapes %s @ %s" % (A.shape, B.shape))
        acc = binop("mul", A[0], B[0])
        for i in range(1, len(A)):
            acc = binop("add", acc, binop("mul", A[i], B[i]))
        o = np.empty((), object)
        o[()] = acc
        return TA(o)
    if B.ndim == 2 and A.ndim == 1:
        if A.shape[0] != B.shape[0]:
            raise TraceError("matmul shapes")
        out = np.empty((B.shape[1],), object)
        for j in range(B.shape[1]):
            acc = binop("mul", A[0], B[0, j])
            for i in range(1, len(A)):
                acc = binop("add", acc, binop("mul", A[i], B[i, j]))
            out[j] = acc
        return TA(out)
    raise TraceError("matmul shapes %s @ %s" % (A.shape, B.shape))


def _clip(x, lo=None, hi=None, *a, **k):
    lo = k.pop("a_min", lo) if "a_min" in k else lo
    hi = k.pop("a_max", hi) if "a_max" in k else hi
    r = x
    if lo is not None:
        r = _map(_bin_scalar("max"), r, lo)
    if hi is not None:
        r = _map(_bin_scalar("min"), r, hi)
    return r if isinstance(r, TA) else TA(_as_nodes(r, 0)[0])


def _round(x, decimals=0, out=None):
    if decimals != 0:
        s = 10.0 ** decimals
        return _map(_un_scalar("rint"), x * s) / s
    return _map(_un_scalar("rint"), x)


# ---------------------------------------------------------------- numpy functions
@implements(np.clip)
def _f_clip(a, a_min=None, a_max=None, out=None, **k):
    if out is not None:
        raise TraceError("clip out=")
    return _clip(TA(_as_nodes(a, np.ndim(a))[0]) if not isinstance(a, TA) else a, k.get("min", a_min), k.get("max", a_max))


@implements(np.where)
def _f_where(c, *xy):
    if len(xy) != 2:
        raise TraceError("np.where with one argument (indices)")
    return _map(where_n, c, xy[0], xy[1])


@implements(np.select)
def _f_select(condlist, choicelist, default=0):
    r = default
    for c, v in reversed(list(zip(condlist, choicelist))):
        r = _map(where_n, c, v, r)
    return r


def _stack_like(arrs, axis, new):
    arrs = list(arrs)
    nd = max([x.c.ndim for x in arrs if isinstance(x, TA)] + [0])
    if new:
        nodes = [_as_nodes(x, nd)[0] for x in arrs]
        nodes = np.broadcast_arrays(*nodes)
        full_nd = nd + 1 + 1
        ax = axis + full_nd if axis < 0 else axis
        if ax == 0:
            raise TraceError("stack along the point axis")
        return TA(np.stack(nodes, ax - 1))
    nodes = [_as_nodes(x, nd)[0] for x in arrs]
    ax = axis + nd + 1 if axis < 0 else axis
    if ax == 0:
        raise TraceError("concatenate along the point axis")
    return TA(np.concatenate(nodes, ax - 1))


@implements(np.stack)
def _f_stack(arrays, axis=0, **k):
    return _stack_like(arrays, axis, True)


@implements(np.concatenate)
def _f_concat(arrays, axis=0, **k):
    return _stack_like(arrays, axis, False)


@implements(np.column_stack)
def _f_colstack(tup):
    nd = [x.c.ndim if isinstance(x, TA) else np.ndim(x) for x in tup]
    if all(n == 0 for n in nd):
        return _stack_like(tup, -1, True)
    return _stack_like(tup, -1, False)


@implements(np.einsum)
def _f_einsum(spec, *ops, **k):
    """general einsum: the first label of every traced operand is the point axis (it must lead the output too)"""
    s = spec.replace(" ", "")
    if "..." in s or "->" not in s or k.get("out") is not None:
        raise TraceError("einsum %s" % spec)
    ins, outl = s.split("->")
    ins = ins.split(",")
    if len(ins) != len(ops):
        raise TraceError("einsum operand count")
    plabel = None
    arrs, labs = [], []
    for lab, op in zip(ins, ops):
        if isinstance(op, TA):
            if len(lab) != op.ndim:
                raise TraceError("einsum rank")
            if plabel is None:
                plabel = lab[0]
            elif lab[0] != plabel:
                raise TraceError("einsum: traced operands disagree on the point axis")
            arrs.append(op.c)
            labs.append(lab[1:])
        else:
            a = np.asarray(op)
            if plabel is not None and plabel in lab:
                raise TraceError("einsum: constant spans the point axis")
            arrs.append(_as_nodes(a, a.ndim)[0])
            labs.append(lab)
    if plabel is None or not outl.startswith(plabel):
        raise TraceError("einsum %s: point axis not leading the output" % spec)
    outt = outl[1:]
    dims = {}
    for lab, a in zip(labs, arrs):
        for l_, n_ in zip(lab, a.shape):
            if dims.setdefault(l_, n_) != n_:
                raise TraceError("einsum dims")
    summed = sorted(set("".join(labs)) - set(outt))
    out = np.empty(tuple(dims[l_] for l_ in outt), object)
    mul, add = _bin_scalar("mul"), _bin_scalar("add")
    for oidx in np.ndindex(out.shape):
        env = dict(zip(outt, oidx))
        acc = None
        for sidx in np.ndindex(*[dims[l_] for l_ in summed]):
            env.update(zip(summed, sidx))
            term = None
            for lab, a in zip(labs, arrs):
                v = a[tuple(env[l_] for l_ in lab)]
                term = v if term is None else mul(term, v)
            acc = term if acc is None else add(acc, term)
        out[oidx] = acc
    return TA(out)


@implements(np.sort)
def _f_sort(a, axis=-1, kind=None, order=None, **k):
    """odd-even transposition sorting network along a trailing axis"""
    if not isinstance(a, TA):
        raise TraceError("sort of constant")
    ax = _norm_axis(a, axis)
    c = np.moveaxis(a.c, ax, -1).copy()
    n = c.shape[-1]
    mx, mn = _bin_scalar("max"), _bin_scalar("min")
    for idx in np.ndindex(c.shape[:-1]):
        row = list(c[idx])
        for r in range(n):
            for i in range(r % 2, n - 1, 2):
                lo, hi = mn(row[i], row[i + 1]), mx(row[i], row[i + 1])
                row[i], row[i + 1] = lo, hi
        for i in range(n):
            c[idx + (i,)] = row[i]
    return TA(np.moveaxis(c, -1, ax))


@implements(np.linalg.norm)
def _f_norm(x, ord=None, axis=None, keepdims=False):
    if ord not in (None, 2):
        raise TraceError("norm ord")
    return _map(_un_scalar("sqrt"), _reduce(x * x, "add", axis, keepdims))


@implements(np.sum)
def _f_sum(a, axis=None, keepdims=False, **k):
    return _reduce(a, "add", axis, keepdims)


@implements(np.max, np.amax)
def _f_max(a, axis=None, keepdims=False, **k):
    return _reduce(a, "max", axis, keepdims)


@implements(np.min, np.amin)
def _f_min(a, axis=None, keepdims=False, **k):
    return _reduce(a, "min", axis, keepdims)


@implements(np.prod)
def _f_prod(a, axis=None, keepdims=False, **k):
    return _reduce(a, "mul", axis, keepdims)


@implements(np.mean)
def _f_mean(a, axis=None, keepdims=False, **k):
    return a.mean(axis, keepdims)


@implements(np.round, np.around)
def _f_round(a, decimals=0, out=None):
    return _round(a, decimals)


@implements(np.abs)
def _f_abs(a):
    return abs(a)


@implements(np.ones_like, np.zeros_like, np.full_like, np.empty_like)
def _f_like(a, *args, **k):
    raise TraceError("_like constructors handled below")


def _like(val):
    def f(a, *args, dtype=None, **k):
        v = val if val is not None else args[0]
        if isinstance(v, TA):
            raise TraceError("full_like with traced fill")
        d = np.dtype(dtype) if dtype is not None else (a.dtype if isinstance(a, TA) else np.asarray(a).dtype)
        if val is None and dtype is None and d.kind in "iu":
            v = int(v)
        dt = _dt_of_kind(d.kind)
        tail = a.c.shape if isinstance(a, TA) else np.shape(a)
        out = np.empty(tail, object)
        for idx in np.ndindex(tail):
            out[idx] = G.const(v, dt)
        return TA(out)
    return f


_HANDLED[np.ones_like] = _like(1)
_HANDLED[np.zeros_like] = _like(0)
_HANDLED[np.empty_like] = _like(0)
_HANDLED[np.full_like] = _like(None)


@implements(np.broadcast_to)
def _f_bto(a, shape, subok=False):
    if not isinstance(a, TA):
        raise TraceError("broadcast_to")
    tail = tuple(shape[1:])
    try:
        return TA(np.broadcast_to(a.c, tail).copy())
    except ValueError:
        raise TraceError("broadcast_to shape")


@implements(np.copy)
def _f_copy(a, *x, **k):
    return a.copy()


@implements(np.asarray, np.asanyarray, np.array)
def _f_asarray(a, dtype=None, *x, **k):
    if dtype is not None and isinstance(a, TA):
        return a.astype(dtype)
    return a


@implements(np.squeeze)
def _f_squeeze(a, axis=None):
    if axis is None:
        return TA(np.squeeze(a.c))
    return TA(np.squeeze(a.c, _norm_axis(a, axis)))


@implements(np.expand_dims)
def _f_expand(a, axis):
    return TA(np.expand_dims(a.c, _norm_axis(a, axis) if axis != 1 and axis != -1 else (a.c.ndim if axis == -1 else 0)))


@implements(np.cross)
def _f_cross(a, b, axisa=-1, axisb=-1, axisc=-1, axis=None):
    nd = max([x.c.ndim for x in (a, b) if isinstance(x, TA)] + [1])
    A, B = _as_nodes(a, nd)[0], _as_nodes(b, nd)[0]
    if A.shape[-1:] != (3,) or B.shape[-1:] != (3,) or A.ndim != 1 or B.ndim != 1:
        raise TraceError("cross shapes")
    m, s = _bin_scalar("mul"), _bin_scalar("sub")
    out = np.empty((3,), object)
    out[0] = s(m(A[1], B[2]), m(A[2], B[1]))
    out[1] = s(m(A[2], B[0]), m(A[0], B[2]))
    out[2] = s(m(A[0], B[1]), m(A[1], B[0]))
    return TA(out)


@implements(np.interp)
def _f_interp(x, xp, fp, left=None, right=None, period=None):
    if isinstance(xp, TA) or isinstance(fp, TA) or period is not None:
        raise TraceError("interp with traced knots")
    xp, fp = np.asarray(xp, float), np.asarray(fp, float)
    left = fp[0] if left is None else float(left)
    right = fp[-1] if right is None else float(right)

    def one(xn):
        xn = _tof(xn)
        # piecewise linear; knots ascending (numpy requires it)
        r = G.const(right)
        for i in range(len(xp) - 2, -1, -1):
            x0, x1, f0, f1 = xp[i], xp[i + 1], fp[i], fp[i + 1]
            if x1 == x0:
                seg = G.const(f1)
            else:
                seg = binop("add", G.const(f0), binop("mul", binop("sub", xn, G.const(x0)), G.const((f1 - f0) / (x1 - x0))))
            r = where_n(binop("le", xn, G.const(x1)), seg, r)
        r = where_n(binop("lt", xn, G.const(xp[0])), G.const(left), r)
        if len(xp) == 1:
            r = where_n(binop("lt", xn, G.const(xp[0])), G.const(left), where_n(binop("gt", xn, G.const(xp[0])), G.const(right), G.const(fp[0])))
        return r
    return _map(one, x)


@implements(np.sign)
def _f_sign(x):
    return _map(_un_scalar("sign"), x)


@implements(np.isin)
def _f_isin(*a, **k):
    raise TraceError("isin")


@implements(np.mod, np.remainder)
def _f_mod(a, b):
    return _map(_bin_scalar("mod"), a, b)


@implements(np.diff)
def _f_diff(a, n=1, axis=-1, **k):
    ax = _norm_axis(a, axis)
    c = np.moveaxis(a.c, ax, -1)
    out = np.empty(c.shape[:-1] + (c.shape[-1] - 1,), object)
    for idx in np.ndindex(out.shape):
        out[idx] = binop("sub", c[idx[:-1] + (idx[-1] + 1,)], c[idx])
    return TA(np.moveaxis(out, -1, ax))


# ---------------------------------------------------------------- ufunc.reduce over python lists (np.minimum.reduce([...]))
class _UfuncProxy:
    def __init__(self, uf):
        self._uf = uf

    def __call__(self, *a, **k):
        return self._uf(*a, **k)

    def reduce(self, arr, *a, **k):
        if isinstance(arr, (list, tuple)) and any(isinstance(x, TA) for x in arr):
            axis = a[0] if a else k.get("axis", 0)
            if axis not in (0, None) or len(a) > 1 or set(k) - {"axis"}:
                raise TraceError("%s.reduce over list with extra arguments" % self._uf.__name__)
            acc = arr[0]
            for x in arr[1:]:
                acc = self._uf(acc, x)
            return acc
        return self._uf.reduce(arr, *a, **k)

    def __getattr__(self, n):
        return getattr(self._uf, n)


_PATCHED = ("minimum", "maximum", "add", "multiply", "logical_or", "logical_and", "fmin", "fmax")


class tracing:
    """context manager: fresh graph, ufunc proxies installed on numpy for list reductions"""

    def __init__(self, speculate=False):
        self.speculate = speculate

    def __enter__(self):
        global G, SPECULATE
        G = Graph()
        SPECULATE = self.speculate
        SPEC_USED[0] = 0
        self._saved = {n: getattr(np, n) for n in _PATCHED}
        for n in _PATCHED:
            setattr(np, n, _UfuncProxy(self._saved[n]))
        return G

    def __exit__(self, *exc):
        global SPECULATE
        for n, v in self._saved.items():
            setattr(np, n, v)
        SPECULATE = False
        return False


def trace_fn(fn, speculate=False):
    """trace fn(p) for p (N,3) -> (graph, output node, speculation count). Raises TraceError."""
    with tracing(speculate) as g:
        p = TA(np.array([g.mk("x", (), 0), g.mk("x", (), 1), g.mk("x", (), 2)], dtype=object))
        with np.errstate(all="ignore"):
            r = fn(p)
        if isinstance(r, TA):
            c = r.c
            if c.shape not in ((), (1,)):
                raise TraceError("part returned trailing shape %s" % (c.shape,))
            out = c.reshape(())[()]
        else:
            a = np.asarray(r)
            if a.size != 1:
                raise TraceError("part returned a constant array of shape %s" % (a.shape,))
            out = g.const(float(a.reshape(-1)[0]))
        out = _tof(out)
        return g, out, SPEC_USED[0]
