"""Light/material + speed A/B for the 3D renderer (wave 11 light).
    PYDRAW3D_EXP=k=v,... python bench/light_ab.py render NAME [--set main|glass|night] [--procs 16]
    python bench/light_ab.py sheet OUT.png NAME [NAME ...] [--set ...]    # rows = runs, cols = prompts
Each image's wall time is saved to times.json (renders run in parallel, one per process, single-threaded numpy)."""
import sys, os, json, time
os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "out", "wave11_light", "runs")
SETS = {
    "main": ["a photo of a dog", "two red apples on a table", "a car on a street", "a wine glass on a table",
             "a bottle and a vase", "a red car at sunset", "a cat on a sofa", "a house next to a tree at night",
             "a boat on a lake", "a person in a park", "a cake on a table", "a snowman in the snow",
             "a laptop on a desk", "a horse in a field", "a silver sphere and a gold cube", "a yellow bus on a street"],
    "glass": ["a wine glass on a table", "a glass of water", "a glass sphere", "a crystal ball on a table",
              "a bottle on a table", "two glass bottles", "a glass vase with flowers", "an ice cube",
              "a glass cube and a red sphere", "a diamond", "a fishbowl", "a jar on a table"],
    "show": ["a glass sphere on a table", "a crystal ball on a table", "a diamond", "a wine glass on a table",
             "an ice cube", "a chrome teapot", "a silver sphere and a gold cube", "a bronze horse",
             "a jade elephant", "a lamp on a table at night", "a campfire at night", "a lantern in the snow at night",
             "a birthday cake at night", "a house at night", "a tv in a room at night", "a tree at sunset"],
    "night": ["a house at night", "a lamp on a table at night", "a street at night", "a campfire at night",
              "a car on a street at night", "a candle on a table", "a lantern in the snow at night", "a tv in a room at night"],
}


def _job(a):
    i, s, d, prompts = a
    import io, contextlib
    with contextlib.redirect_stderr(io.StringIO()):
        from pydraw3d import plot3d
    t = time.process_time()   # CPU time: robust when other jobs load the box
    im = plot3d(prompts[i], seed=s)
    dt = time.process_time() - t
    im.save(os.path.join(d, "%02d_%d.png" % (i, s)))
    return "%02d_%d" % (i, s), dt


def render(name, sset, procs, seeds):
    from multiprocessing import Pool
    d = os.path.join(OUT, sset + "_" + name)
    os.makedirs(d, exist_ok=True)
    P = SETS[sset]
    jobs = [(i, s, d, P) for i in range(len(P)) for s in range(seeds)]
    with Pool(procs) as p:
        res = dict(p.map(_job, jobs, chunksize=1))
    json.dump(res, open(os.path.join(d, "times.json"), "w"), indent=0)
    v = sorted(res.values())
    print("%s/%s: mean %.2fs median %.2fs max %.2fs total %.1fs" % (sset, name, sum(v) / len(v), v[len(v) // 2], v[-1], sum(v)))


def sheet(out, names, sset, T=256):
    from PIL import Image, ImageDraw
    P = SETS[sset]
    W = len(P)
    S = Image.new("RGB", (T * W, (T + 14) * len(names) + 14), "white")
    dr = ImageDraw.Draw(S)
    for c, p in enumerate(P):
        dr.text((c * T + 3, 1), p[:40], fill=(0, 0, 0))
    for r, n in enumerate(names):
        d = os.path.join(OUT, sset + "_" + n)
        tm = json.load(open(os.path.join(d, "times.json")))
        for c in range(W):
            S.paste(Image.open(os.path.join(d, "%02d_0.png" % c)).resize((T, T)), (c * T, 14 + r * (T + 14)))
            dr.text((c * T + 3, 14 + r * (T + 14) + T), "%s %.1fs" % (n, tm["%02d_0" % c]), fill=(0, 0, 0))
    S.save(out)
    print("saved", out)


if __name__ == "__main__":
    a = sys.argv
    sset = a[a.index("--set") + 1] if "--set" in a else "main"
    if a[1] == "render":
        render(a[2], sset, int(a[a.index("--procs") + 1]) if "--procs" in a else 16, int(a[a.index("--seeds") + 1]) if "--seeds" in a else 1)
    else:
        sheet(a[2], [x for x in a[3:] if not x.startswith("--") and x != sset], sset)
