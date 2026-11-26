"""Expression DAG (tracer.py) -> C source. One static function per traced part: double f(double x0, double x1, double x2).
Shared sub-expressions are emitted once (the DAG is hash-consed); only nodes reachable from the output are emitted."""
import math

_BIN_C = {"add": "+", "sub": "-", "mul": "*", "div": "/", "lt": "<", "le": "<=", "gt": ">", "ge": ">=", "eq": "==", "ne": "!=",
          "and": "&&", "or": "||", "band": "&", "bor": "|", "bxor": "^", "shl": "<<", "shr": ">>"}
_UN_C = {"sqrt": "sqrt", "exp": "exp", "log": "log", "sin": "sin", "cos": "cos", "tan": "tan", "atan": "atan", "asin": "asin",
         "acos": "acos", "tanh": "tanh", "sinh": "sinh", "cosh": "cosh", "floor": "floor", "ceil": "ceil", "rint": "nearbyint",
         "trunc": "trunc", "log1p": "log1p", "expm1": "expm1", "log2": "log2", "log10": "log10", "exp2": "exp2", "cbrt": "cbrt"}
_CT = {"f": "double", "i": "int64_t", "b": "int"}


def _lit(n):
    if n.dt == "f":
        v = n.val
        if math.isnan(v):
            return "NAN"
        if math.isinf(v):
            return "INFINITY" if v > 0 else "(-INFINITY)"
        return repr(float(v))
    if n.dt == "i":
        return "((int64_t)%dLL)" % n.val if abs(n.val) < 2 ** 63 else "((int64_t)%dULL)" % (n.val & (2 ** 64 - 1))
    return "1" if n.val else "0"


def reachable(out):
    seen = {}
    stack = [out]
    while stack:
        n = stack.pop()
        if n.id in seen:
            continue
        seen[n.id] = n
        stack.extend(n.args)
    return [seen[k] for k in sorted(seen)]


def emit_function(name, out):
    nodes = reachable(out)
    ref = {}
    lines = ["static double %s(double x0, double x1, double x2) {" % name]
    for n in nodes:
        if n.op == "c":
            ref[n.id] = _lit(n)
            continue
        if n.op == "x":
            ref[n.id] = "x%d" % n.val
            continue
        a = [ref[x.id] for x in n.args]
        op = n.op
        if op in _BIN_C:
            e = "(%s %s %s)" % (a[0], _BIN_C[op], a[1])
        elif op == "xor":
            e = "((%s) != (%s))" % (a[0], a[1])
        elif op in _UN_C:
            e = "%s(%s)" % (_UN_C[op], a[0])
        elif op == "neg":
            e = "(-%s)" % a[0]
        elif op == "abs":
            e = ("fabs(%s)" if n.dt == "f" else "llabs(%s)") % a[0]
        elif op == "max":
            e = ("pd_max(%s, %s)" if n.dt == "f" else "pd_imax(%s, %s)") % (a[0], a[1])
        elif op == "min":
            e = ("pd_min(%s, %s)" if n.dt == "f" else "pd_imin(%s, %s)") % (a[0], a[1])
        elif op == "where":
            e = "(%s ? %s : %s)" % (a[0], a[1], a[2])
        elif op == "tof":
            e = "((double)%s)" % a[0]
        elif op == "toi":
            e = "((int64_t)%s)" % a[0]
        elif op == "not":
            e = "(!%s)" % a[0]
        elif op == "binv":
            e = "(~%s)" % a[0]
        elif op == "mod":
            e = ("pd_mod(%s, %s)" if n.dt == "f" else "pd_imod(%s, %s)") % (a[0], a[1])
        elif op == "floordiv":
            e = ("floor(%s / %s)" if n.dt == "f" else "pd_ifloordiv(%s, %s)") % (a[0], a[1])
        elif op == "pow_f":
            e = "pow(%s, %s)" % (a[0], a[1])
        elif op == "pow":
            e = "pd_ipow(%s, %s)" % (a[0], a[1])
        elif op == "atan2":
            e = "atan2(%s, %s)" % (a[0], a[1])
        elif op == "hypot":
            e = "hypot(%s, %s)" % (a[0], a[1])
        elif op == "copysign":
            e = "copysign(%s, %s)" % (a[0], a[1])
        elif op == "fmod_f":
            e = "fmod(%s, %s)" % (a[0], a[1])
        elif op == "sign":
            e = ("pd_sign(%s)" if n.dt == "f" else "pd_isign(%s)") % a[0]
        elif op == "isfinite":
            e = "pd_isfinite(%s)" % a[0]
        elif op == "sim":   # night wave: a simulation field (runtime.c pd_sim); the key becomes a slot number per scene
            e = "pd_sim(%s, %s, %s, %s)" % (n.val, a[0], a[1], a[2])
        elif op == "isnan":
            e = "(%s != %s)" % (a[0], a[0])
        else:
            raise ValueError("no C for op %s" % op)
        v = "v%d" % n.id
        lines.append("  const %s %s = %s;" % (_CT[n.dt], v, e))
        ref[n.id] = v
    lines.append("  return %s;" % ref[out.id])
    lines.append("}")
    return "\n".join(lines), len(nodes)
