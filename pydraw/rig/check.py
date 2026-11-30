"""The in-renderer critic (wave 16, gesture lane; shared with the tetrapod lane). Pure code, measured on our own buffers,
the way an artist checks a sketch before inking it (docs/research16/figures.md rules F11, F17, F19):

  silhouette   (F19, Stanchfield "Learn to Cheat") fill the figure solid black at a small size: does each limb read
               as its own protrusion, or is it lost inside the trunk's shape? protrusion[g] = the fraction of limb g's
               visible pixels outside the trunk's own silhouette.
  tangents     (F17) a limb running along the trunk's edge within a pixel or two without crossing it merges the two
               contours and kills the depth: tangent[g] = limb pixels in the thin band just outside the trunk, over the
               figure height.
  balance      (F11) the centre of mass against the support hull (static: inside; moving: ahead).

search() is a small generic coordinate search: it perturbs named pose parameters one step at a time, rebuilds,
re-scores and keeps a change only when the score rises (an artist nudging an elbow off the body). refine_human() is the
human rig's use of it; a creature rig calls silhouette() + search() with its own tags and moves.
Knob gcheck (PYDRAW_EXP gcheck=0 off)."""
import copy
import numpy as np
from .core import raster


def _dilate(m, r):
    out = m.copy()
    for _ in range(r):
        o = out.copy()
        o[1:, :] |= out[:-1, :]
        o[:-1, :] |= out[1:, :]
        o[:, 1:] |= out[:, :-1]
        o[:, :-1] |= out[:, 1:]
        out = o
    return out


def _paste(R, frame):
    """a Raster's covered samples as a bool mask in the common frame (x0, y0, w, h)"""
    x0, y0, w, h = frame
    m = np.zeros((h, w), bool)
    if R is None:
        return m, None
    cov = R.P >= 0
    ox, oy = R.x0 - x0, R.y0 - y0
    hh, ww = cov.shape
    ys, xs = slice(max(0, oy), min(h, oy + hh)), slice(max(0, ox), min(w, ox + ww))
    m[ys, xs] = cov[ys.start - oy:ys.stop - oy, xs.start - ox:xs.stop - ox]
    P = np.full((h, w), -1, np.int32)
    P[ys, xs] = R.P[ys.start - oy:ys.stop - oy, xs.start - ox:xs.stop - ox]
    return m, P


def silhouette(prims, cam, trunk, limbs, px=72.0, height=1.0, no_tangent=("head",)):
    """score a posed figure's silhouette at ~px tall. trunk: tags of the body mass (torso, neck...); limbs: tags whose
    reading we test (arm1, arm-1, leg1, leg-1, head, tail ...). Returns dict(protrude={tag: frac}, tangent={tag: frac},
    reads=count of limbs that protrude, fill=silhouette px, h=figure px)."""
    c2 = copy.copy(cam)
    c2.scale = px / max(1e-6, height)
    c2.origin = (0.0, 0.0)
    Rall = raster(prims, c2, SS=1, pad=3)
    if Rall is None:
        return dict(protrude={}, tangent={}, reads=0, fill=0, h=0)
    frame = (Rall.x0, Rall.y0, Rall.W, Rall.H)
    allm, P = _paste(Rall, frame)
    tags = np.array([hash(p.tag) for p in prims] + [0], np.int64)
    T = np.where(P >= 0, tags[P], 0)
    tp = [p for p in prims if p.tag in trunk]
    Rt = raster(tp, c2, SS=1, pad=3) if tp else None
    trunk_m, _ = _paste(Rt, frame)
    band = _dilate(trunk_m, 2) & ~trunk_m
    ys = np.nonzero(allm.any(1))[0]
    fh = float(ys[-1] - ys[0] + 1) if len(ys) else 1.0
    pro, tan = {}, {}
    for g in limbs:
        lm = T == hash(g)
        n = int(lm.sum())
        if n == 0:
            continue
        pro[g] = float((lm & ~trunk_m).sum()) / n
        if g not in no_tangent:
            tan[g] = float((lm & band).sum()) / fh
    reads = sum(1 for g, v in pro.items() if v > .35)
    return dict(protrude=pro, tangent=tan, reads=reads, fill=int(allm.sum()), h=fh)


def score(sil, bal=0.0, w_tan=2.0, w_bal=4.0, allow=.12):
    """one number, larger = better: limbs that read, minus tangents (beyond `allow`: a limb's root always touches the
    trunk where it joins it), minus the balance error (model units)"""
    pr = sum(min(1.0, v / .5) for v in sil["protrude"].values())
    tg = sum(max(0.0, v - allow) for v in sil["tangent"].values())
    return pr - w_tan * tg - w_bal * bal


def search(build, params, moves, evaluate, rounds=2, step_cost=.08, limits=None):
    """generic coordinate search. build(params) -> state; evaluate(state) -> score; moves = {name: [deltas]}.
    Each round tries every single move from the current best and keeps the best improvement (minus step_cost per unit
    of change, so the pose keeps its meaning). Returns (best params, best state, best score, evaluations)."""
    best_p = dict(params)
    best_s = build(best_p)
    best_v = evaluate(best_s)
    n = 1
    for _ in range(rounds):
        cand = None
        for k, ds in moves.items():
            for d in ds:
                p = dict(best_p)
                p[k] = p.get(k, 0.0) + d
                lim = (limits or {}).get(k)
                if lim is not None and not (lim[0] - 1e-9 <= p[k] <= lim[1] + 1e-9):
                    continue
                st = build(p)
                v = evaluate(st) - step_cost * abs(d) / max(abs(x) for x in ds)
                n += 1
                if v > best_v + 1e-6 and (cand is None or v > cand[2]):
                    cand = (p, st, v)
        if cand is None:
            break
        best_p, best_s, best_v = cand
    return best_p, best_s, best_v, n


# ------------------------------------------------------------------------------------------------ the human rig
HUMAN_TRUNK = ("torso", "neck", "skirt", "cape", "pack")
HUMAN_ARMS = ("arm1", "arm-1")


def _perturb_arm(spec, out, up):
    """move an arm spec outward (away from the trunk) / up, in the spec's own language"""
    if spec is None:
        return spec
    if spec[0] == "dir":
        v = spec[1]
        return (spec[0], (v[0] + out, v[1] + up, v[2])) + tuple(spec[2:])
    if spec[0] == "fk":
        return (spec[0], spec[1], spec[2] + out * 60) + tuple(spec[3:])
    if spec[0] == "at":
        v = spec[1]
        return (spec[0], (v[0] + out * .12, v[1] + up * .1, v[2])) + tuple(spec[2:])
    return spec


def refine_human(C, name, act, f, opts, look, px=72.0, locked=()):
    """pose -> silhouette check -> nudge -> keep the best (F19). Moves: each arm out / up a little (an elbow off the
    body), and the figure's turn toward the camera (+-10 deg). Arms the verb locks to a target (both hands on a box, a
    book, reins) only move with the turn. Returns (B, report)."""
    from . import human
    B0 = human.solve(C, name, act, f, opts)
    P0 = B0.P
    base_view = B0.view
    lead_key, other_key = "near_arm", "far_arm"
    # an arm the verb sends to a target ("at": a box, a book, reins, a hip) is a contact - only free arms move
    free = {k: P0.get(k) for k in (lead_key, other_key) if P0.get(k) is not None and P0[k][0] in ("dir", "fk")
            and k not in locked}

    def build(p):
        if sum(1 for k, v in p.items() if k.endswith(("_out", "_up")) and v) > 1:
            return None          # one arm moves per figure: two arms nudged alike make twins (F16)
        o = dict(opts)
        over = dict(o.get("over", {}))
        for k, spec in free.items():
            over[k] = _perturb_arm(spec, p.get(k + "_out", 0.0), p.get(k + "_up", 0.0))
        o["over"] = over
        B = human.solve(C, name, act, f, o)
        B.view = base_view + p.get("view", 0.0)
        return B

    def evaluate(B):
        from .core import Camera
        if B is None:
            return -1e9
        prims = human.masses(B, look)
        cam = Camera(B.view, f, B.pitch, px, (0, 0))
        sil = silhouette(prims, cam, HUMAN_TRUNK, HUMAN_ARMS + ("head",), px=px)
        B._sil = sil
        bal = 0.0
        g = getattr(B, "gesture", None)
        if g is not None and g.get("moving", 0) <= .35 and B.support and not (B.P.get("seat") or B.P.get("air") or B.P.get("lie")):
            from .pose import hull_offset, _hull2
            hull = _hull2([(q[0], q[2]) for q in B.support])
            bal = float(np.linalg.norm(hull_offset(hull, (B.com[0], B.com[2]))))
        return score(sil, bal)

    moves = {"view": [-10.0, 10.0]}
    for k, spec in free.items():
        if spec[0] in ("dir", "fk", "at"):
            moves[k + "_out"] = [.08, .16]
            if spec[0] == "dir":
                moves[k + "_up"] = [.15]
    limits = {"view": (-10.0, 10.0)}
    limits.update({k: (0.0, .16) for k in moves if k.endswith("_out")})
    limits.update({k: (0.0, .15) for k in moves if k.endswith("_up")})
    p, B, v, n = search(build, {}, moves, evaluate, rounds=2, limits=limits)
    B.check = dict(params=p, score=v, evals=n, sil=getattr(B, "_sil", None))
    return B, B.check
