"""3D renderer timing bench (night wave): per-stage wall time over a fixed set of varied prompts.

    PYTHONPATH=. python bench/speed3d.py OUTDIR [--jobs 3] [--only i,j] [--res 512] [--ab BASECODEDIR]

--ab: also render every prompt with the code in BASECODEDIR (e.g. an unpacked `git archive d9e8909`), interleaved
with the current code so both see the same box load; images go to OUTDIR/before and OUTDIR/after.

Each prompt runs in its own process (fresh caches, like one Space request). Stages are measured by wrapping the
top-level functions (inclusive times; sim fields are also counted inside march / shadow / AO / normals):
parse+layout (everything before the first ray), world.build, march, shadow, ao, normals, simfield (time inside
pydraw3d.sim.fields.safe_min, outermost calls only), sim (simulator runs from sim.build.TIMINGS), total.
Writes OUTDIR/NN.png and OUTDIR/timing.json; prints a table."""
import json
import os
import subprocess
import sys
import time

PROMPTS = [
    "a sign that says WET PAINT on a wall covered in ivy",
    "a red fox in an autumn forest",
    "a castle on a hill with a dragon flying above it at sunset",
    "four green apples and a banana on a table",
    "a cat sleeping on a bed in the bedroom",
    "a pile of oranges in a wooden bowl",
    "a spider web with dew drops",
    "a dog chasing a ball on the beach",
    "a lighthouse at night",
    "a wizard reading a book",
    "a neon city street with a car",
    "a cozy cabin in a snowy forest",
]

# --set sim: one prompt per simulation kind (pydraw3d/sim)
SIM_PROMPTS = [
    "a sign that says WET PAINT on a wall covered in ivy",
    "a spider web with dew drops",
    "a pile of books",
    "a towel draped over a chair",
    "apples spilling out of a basket",
    "a flag waving on a pole",
    "frost on a window",
    "a coral reef",
    "pouring milk into a glass",
    "a melting candle",
    "a crumpled piece of paper",
    "a stack of pancakes",
]
if "--set" in sys.argv and sys.argv[sys.argv.index("--set") + 1] == "sim":
    PROMPTS[:] = SIM_PROMPTS
elif "--set" in sys.argv and sys.argv[sys.argv.index("--set") + 1].endswith(".txt"):   # one prompt per line
    PROMPTS[:] = [l.strip() for l in open(sys.argv[sys.argv.index("--set") + 1]) if l.strip()]


def child(i, out, res):
    sys.path.insert(0, os.getcwd())
    import pydraw3d as P
    from pydraw3d.sim import fields as F
    from pydraw3d.sim import build as B
    T = {}
    depth = [0]

    def wrap(mod, name, key):
        f = getattr(mod, name)

        def g(*a, **k):
            t = time.time()
            try:
                return f(*a, **k)
            finally:
                T[key] = T.get(key, 0) + time.time() - t
        setattr(mod, name, g)
    for name, key in (("march", "march"), ("soft_shadow", "shadow"), ("ambient_occ", "ao"), ("normals", "normals")):
        wrap(P, name, key)
    sm = F.safe_min

    def sm2(*a, **k):
        depth[0] += 1
        t = time.time()
        try:
            return sm(*a, **k)
        finally:
            depth[0] -= 1
            if depth[0] == 0:
                T["simfield"] = T.get("simfield", 0) + time.time() - t
    F.safe_min = sm2
    try:
        from pydraw3d import world as W
        b = W.World.build

        def build(self):
            t = time.time()
            try:
                return b(self)
            finally:
                T["world"] = T.get("world", 0) + time.time() - t
        W.World.build = build
    except Exception:
        pass
    first = [None]
    m0 = P.march

    def mfirst(*a, **k):
        if first[0] is None:
            first[0] = time.time()
        return m0(*a, **k)
    P.march = mfirst
    t0 = time.time()
    im, tr = P.plot3d(PROMPTS[i], seed=0, return_trace=True, exp={"res": str(res)} if res else None)
    T["total"] = time.time() - t0
    T["setup"] = (first[0] or time.time()) - t0
    T["sim"] = sum(sum(v) for v in B.TIMINGS.values())
    T["pixel_fallback"] = any("pixel renderer" in s for s in tr)
    im.save(os.path.join(out, "%02d.png" % i))
    print("JSON" + json.dumps(T))


def main():
    a = sys.argv[1:]
    if a and a[0] == "--child":
        if a[4:5] == ["sim"]:
            PROMPTS[:] = SIM_PROMPTS
        elif a[4:5] and a[4].endswith(".txt"):
            PROMPTS[:] = [l.strip() for l in open(a[4]) if l.strip()]
        return child(int(a[1]), a[2], int(a[3]))
    out = a[0]
    jobs = int(a[a.index("--jobs") + 1]) if "--jobs" in a else 3
    res = int(a[a.index("--res") + 1]) if "--res" in a else 0
    only = [int(x) for x in a[a.index("--only") + 1].split(",")] if "--only" in a else range(len(PROMPTS))
    os.makedirs(out, exist_ok=True)
    base = a[a.index("--ab") + 1] if "--ab" in a else None
    here = os.getcwd()
    me = os.path.abspath(__file__)
    pend = [(i, v) for i in only for v in (("before", "after") if base else ("",))]
    run = {}
    RR = {}
    while pend or run:
        while pend and len(run) < jobs:
            i, v = pend.pop(0)
            od = os.path.join(out, v) if v else out
            os.makedirs(od, exist_ok=True)
            env = dict(os.environ, PYTHONPATH=base if v == "before" else here)
            run[(i, v)] = subprocess.Popen(["nice", "-n", "10", sys.executable, me, "--child", str(i), od, str(res),
                                            a[a.index("--set") + 1] if "--set" in a else "-"],
                                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                           cwd=base if v == "before" else here, env=env)
        for key, p in list(run.items()):
            if p.poll() is not None:
                txt = p.stdout.read()
                js = [l for l in txt.splitlines() if l.startswith("JSON")]
                RR[key] = json.loads(js[-1][4:]) if js else {"error": txt[-2000:]}
                del run[key]
        time.sleep(.2)
    for v in sorted({k[1] for k in RR}):
        R = {i: r for (i, v_), r in RR.items() if v_ == v}
        with open(os.path.join(out, v, "timing.json") if v else os.path.join(out, "timing.json"), "w") as f:
            json.dump({PROMPTS[i]: R[i] for i in sorted(R)}, f, indent=1)
        if v:
            print("==", v)
        table(R)


def table(R):
    keys = ["total", "setup", "world", "sim", "march", "shadow", "ao", "normals", "simfield"]
    print("%-58s " % "prompt" + " ".join("%8s" % k for k in keys))
    for i in sorted(R):
        r = R[i]
        if "error" in r:
            print("%-58s ERROR %s" % (PROMPTS[i][:58], r["error"][-300:]))
            continue
        print("%-58s " % (PROMPTS[i][:56] + (" *" if r.get("pixel_fallback") else "")) + " ".join("%8.1f" % r.get(k, 0) for k in keys))
    print("sum total %.1f s" % sum(r.get("total", 0) for r in R.values() if "total" in r))


if __name__ == "__main__":
    main()
