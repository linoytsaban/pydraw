"""Correctness + speed check of the scene compiler against the numpy renderer.

    PYTHONPATH=. python -m pydraw3d.compile.bench [--res 384,512] [prompt ...]

Per prompt: renders numpy (compile=0) and compiled (compile=1, kernel already in the gcc cache, so the timing excludes
the one-time compile), compares the distance fields on random points (default margin and exact), saves
out/compiler/<slug>_<res>.png = [numpy | compiled | |diff| x 8] and prints a table row."""
import json, os, re, sys, time
import numpy as np
from PIL import Image

import pydraw3d as P3
from pydraw3d import plot3d
from pydraw3d import compile as C

PROMPTS = ["a photo of a dog", "two red apples on a table", "a car on a street",
           "a wombat next to a cactus in the desert", "a teapot and a violin in a room",
           "a castle on a hill by a lake at sunset", "a heron and a tortoise by a pond"]
OUT = "out/compiler"


def load():
    return os.getloadavg()[0]


def field_check(scene, n=20000, seed=0):
    """max |compiled - numpy| of Scene3D.dist on random points near every object and across the scene"""
    rs = np.random.RandomState(seed)
    pts = []
    for o in scene.objs[:400]:
        k = max(1, n // max(1, min(len(scene.objs), 400)))
        u = rs.normal(size=(k, 3))
        u = u / np.linalg.norm(u, axis=1, keepdims=True) * (rs.uniform(0, 1.3, (k, 1)) ** (1 / 3)) * o.radius
        pts.append(o.center + u)
    if scene.objs:
        c = np.array([o.center for o in scene.objs])
        lo, hi = c.min(0) - 3 * max(o.radius for o in scene.objs), c.max(0) + 3 * max(o.radius for o in scene.objs)
        pts.append(rs.uniform(lo, hi, (n // 4, 3)))
    Pt = np.concatenate(pts)
    ck = C.get(scene, P3._accel, P3.ACCEL)
    out = {}
    for name, margin in (("default", .05), ("shadow", P3.SHADOW_MARGIN), ("exact", 1e9)):
        P3._COMPILE[0] = False
        try:
            ref, rid = scene.dist(Pt, want_id=True, margin=margin)
        finally:
            P3._COMPILE[0] = True
        got, gid = ck.dist(Pt, want_id=True, margin=margin)
        fin = np.isfinite(ref)
        e = np.abs(got[fin] - ref[fin])
        out[name] = (float(e.max()), float((gid != rid).mean()), len(Pt))
    return out


def render(p, res, compile_on, seed=0):
    t = time.time()
    im, tr = plot3d(p, seed=seed, return_trace=True, exp={"compile": "1" if compile_on else "0", "res": str(res)})
    return im, tr, time.time() - t


def main():
    args = sys.argv[1:]
    ress = [384, 512]
    if args and args[0] == "--res":
        ress = [int(x) for x in args[1].split(",")]
        args = args[2:]
    prompts = args or PROMPTS
    os.makedirs(OUT, exist_ok=True)
    rows = []
    for p in prompts:
        slug = re.sub(r"[^a-z0-9]+", "_", p.lower()).strip("_")[:40]
        # cold: first compiled render (traces, may run gcc)
        C.STATS["compile_s"] = 0.0
        _, trc, tcold = render(p, ress[0], True)
        gcc_s = C.STATS["compile_s"]
        info = [x for x in trc if x.startswith("compile")]
        fc = {}
        for sc in list(C.SCENES):
            if sc.__dict__.get("_ck", (None, None))[1] is not None:
                fc[len(fc)] = field_check(sc)
        for res in ress:
            l0 = load()
            a, _, tn = render(p, res, False)
            l1 = load()
            b, trb, tc = render(p, res, True)
            setup = sum(float(m.group(1)) for x in trb for m in [re.search(r"setup ([0-9.]+)s", x)] if m)
            A, B = np.asarray(a).astype(int), np.asarray(b).astype(int)
            d = np.abs(A - B)
            Image.fromarray(np.concatenate([A, B, np.clip(d * 8, 0, 255)], 1).astype(np.uint8)).save("%s/%s_%d.png" % (OUT, slug, res))
            row = dict(prompt=p, res=res, numpy_s=round(tn, 2), compiled_s=round(tc, 2), speedup=round(tn / tc, 2),
                       setup_s=round(setup, 2), gcc_cold_s=round(gcc_s, 2), cold_total_s=round(tcold, 2), load=round((l0 + l1) / 2, 1),
                       px_max=int(d.max()), px_mean=round(float(d.mean()), 4),
                       fallback=any("FALLBACK" in x for x in trb), info=info[:2],
                       field={k: v for k, v in fc.items()} if res == ress[0] else None)
            rows.append(row)
            print(json.dumps(row), flush=True)
    with open("%s/bench.jsonl" % OUT, "a") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")


if __name__ == "__main__":
    main()
