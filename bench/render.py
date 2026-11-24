"""Render the benchmark prompt sets with a given pydraw code tree.
    python bench/render.py --code /path/to/tree --name v2 [--style pixel] [--procs 24]"""
import argparse, json, os, sys, time, re, glob
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
_plot = None


def init(code):
    global _plot
    sys.path.insert(0, code)
    import io, contextlib
    with contextlib.redirect_stderr(io.StringIO()):
        from pydraw import plot
    _plot = plot
    if os.environ.get("RENDERER") == "3d":
        # 3D renderer: adapt the PIL result to the pydraw Image interface used below
        from pydraw3d import plot3d

        class _Img:
            def __init__(self, im):
                self.im, self.scene, self.trace = im, im.info.get("scene", {}), im.info.get("trace", [])

            def save(self, path):
                self.im.save(path)
        _plot = lambda prompt, seed=0, size=512, style=None: _Img(plot3d(prompt, seed=seed, size=size))


def job(args):
    path, prompt, seed, style, size = args
    t = time.time()
    try:
        try:
            img = _plot(prompt, seed=seed, size=size, style=style)
        except TypeError:
            img = _plot(prompt, seed=seed, size=size)   # v1 API
        img.save(path)
        unk = img.scene.get("unknown", [])
        ents = [e["concept"] for e in img.scene.get("entities", [])]
        return dict(path=path, secs=time.time() - t, unknown=unk, entities=ents, rules_fired=len(img.trace), ok=True)
    except Exception as e:
        return dict(path=path, secs=time.time() - t, ok=False, err=repr(e)[:300])


def count_rules(code):
    files = glob.glob(os.path.join(code, "pydraw", "**", "*.py"), recursive=True)
    rules = loc = 0
    for f in files:
        if f.endswith(("preview.py", "__main__.py")):
            continue
        for line in open(f):
            if re.search(r"#\s*rule:|\"\"\"rule:|rule: ", line):
                rules += 1
            if line.strip() and not line.strip().startswith("#"):
                loc += 1
    return rules, loc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--code", required=True)
    ap.add_argument("--name", required=True)
    ap.add_argument("--style", default="pixel")
    ap.add_argument("--size", type=int, default=512)
    ap.add_argument("--procs", type=int, default=22)
    ap.add_argument("--sets", default="geneval,diverse,parti")
    ap.add_argument("--seed_offset", type=int, default=0, help="add to every seed (for multi-seed evaluation)")
    a = ap.parse_args()
    out = os.path.join(HERE, "runs", a.name)
    jobs = []
    sets = a.sets.split(",")
    if "geneval" in sets:
        os.makedirs(os.path.join(out, "geneval"), exist_ok=True)
        for i, l in enumerate(open(os.path.join(HERE, "..", "bench_geneval.jsonl"))):
            jobs.append((os.path.join(out, "geneval", "%03d.png" % i), json.loads(l)["prompt"], i + a.seed_offset * 1000, a.style, a.size))
    if "diverse" in sets:
        os.makedirs(os.path.join(out, "diverse"), exist_ok=True)
        for d in json.load(open(os.path.join(HERE, "diverse.json"))):
            jobs.append((os.path.join(out, "diverse", "%03d.png" % d["id"]), d["prompt"], d["id"] + a.seed_offset * 1000, a.style, a.size))
    if "partidev" in sets:
        os.makedirs(os.path.join(out, "partidev"), exist_ok=True)
        for d in json.load(open(os.path.join(HERE, "parti_dev150.json"))):
            jobs.append((os.path.join(out, "partidev", "%03d.png" % d["id"]), d["prompt"], d["id"], a.style, a.size))
    if "parti" in sets:
        os.makedirs(os.path.join(out, "parti"), exist_ok=True)
        for d in json.load(open(os.path.join(HERE, "parti100.json"))):
            jobs.append((os.path.join(out, "parti", "%03d.png" % d["id"]), d["prompt"], d["id"] + a.seed_offset * 1000, a.style, a.size))
    t = time.time()
    with Pool(a.procs, initializer=init, initargs=(os.path.abspath(a.code),)) as p:
        res = p.map(job, jobs, chunksize=2)
    rules, loc = count_rules(a.code)
    sys.path.insert(0, os.path.abspath(a.code))
    try:
        import io, contextlib
        with contextlib.redirect_stderr(io.StringIO()):
            import pydraw
        n_concepts = len(getattr(pydraw, "CONCEPTS", {})) or 9
    except Exception:
        n_concepts = -1
    meta = dict(name=a.name, style=a.style, code=a.code, rules=rules, loc=loc, concepts=n_concepts,
                wall=time.time() - t, results=res)
    json.dump(meta, open(os.path.join(out, "render.json"), "w"), indent=0)
    bad = [r for r in res if not r["ok"]]
    print("%s: %d images, %d failed, %.0fs wall, mean %.2fs/img, rules=%d loc=%d concepts=%d" % (
        a.name, len(res), len(bad), time.time() - t, sum(r["secs"] for r in res) / len(res), rules, loc, n_concepts))
    for b in bad[:5]:
        print("  FAIL", b["path"], b["err"])


if __name__ == "__main__":
    main()
