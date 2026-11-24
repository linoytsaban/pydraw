"""Concept atlas: draw every registered concept alone ("a <name>"), 2 seeds, and score each with the judge:
  recog  = P(yes) to "Is the main subject of this image a <name>?"
  decoy  = P(yes) for a random other concept (false-positive control; margin = recog - decoy)
  look   = 1-10 aesthetic rating
    python bench/atlas.py --code /path/to/tree --name atlas_v12 [--seeds 2] [--procs 24]
    python bench/atlas.py --name atlas_v12 --judge
Writes bench/runs/<name>/img/<concept>_<seed>.png and atlas.json (sorted worst first by recog)."""
import argparse, json, os, sys, random, contextlib, io
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
_plot = None


def init(code):
    global _plot
    sys.path.insert(0, code)
    with contextlib.redirect_stderr(io.StringIO()):
        from pydraw import plot
    _plot = plot


def article(n):
    return "an" if n[0] in "aeiou" else "a"


def job(a):
    path, name, seed = a
    try:
        img = _plot("%s %s" % (article(name), name), seed=seed, size=512)
        img.save(path)
        return dict(path=path, ok=True, ents=[e["concept"] for e in img.scene.get("entities", [])])
    except Exception as e:
        return dict(path=path, ok=False, err=repr(e)[:200])


def names(code):
    sys.path.insert(0, code)
    with contextlib.redirect_stderr(io.StringIO()):
        from pydraw import CONCEPTS
    return sorted(CONCEPTS)


def render(args):
    out = os.path.join(HERE, "runs", args.name, "img")
    os.makedirs(out, exist_ok=True)
    jobs = [(os.path.join(out, "%s_%d.png" % (n.replace(" ", "_"), s)), n, s) for n in names(args.code) for s in range(args.seeds)]
    with Pool(args.procs, initializer=init, initargs=(args.code,)) as p:
        res = p.map(job, jobs, chunksize=4)
    bad = [r for r in res if not r["ok"]]
    json.dump(dict(code=args.code, seeds=args.seeds, jobs=[(j[1], j[2]) for j in jobs], errors=bad),
              open(os.path.join(HERE, "runs", args.name, "render.json"), "w"))
    print("rendered", len(jobs), "errors", len(bad))


def judge(args):
    sys.path.insert(0, HERE)
    from judge import Judge
    from PIL import Image
    d = os.path.join(HERE, "runs", args.name)
    meta = json.load(open(os.path.join(d, "render.json")))
    jobs = meta["jobs"]
    allnames = sorted({n for n, _ in jobs})
    rng = random.Random(0)
    imgs = [Image.open(os.path.join(d, "img", "%s_%d.png" % (n.replace(" ", "_"), s))).convert("RGB") for n, s in jobs]
    decoys = [rng.choice([m for m in allnames if m != n]) for n, _ in jobs]
    J = Judge()
    q = "Is the main subject of this image %s %s?"
    rec = J.yesno([(im, q % (article(n), n)) for im, (n, _) in zip(imgs, jobs)])
    dec = J.yesno([(im, q % (article(m), m)) for im, m in zip(imgs, decoys)])
    look = J.rating(imgs)
    per = {}
    for (n, s), r, dc, lk in zip(jobs, rec, dec, look):
        e = per.setdefault(n, dict(name=n, recog=[], decoy=[], look=[]))
        e["recog"].append(round(r, 3)); e["decoy"].append(round(dc, 3)); e["look"].append(round(lk, 2))
    rows = []
    for e in per.values():
        k = len(e["recog"])
        rows.append(dict(e, recog_m=sum(e["recog"]) / k, decoy_m=sum(e["decoy"]) / k, look_m=sum(e["look"]) / k))
    rows.sort(key=lambda r: r["recog_m"])
    summ = dict(n=len(rows), recog=sum(r["recog_m"] for r in rows) / len(rows), recog_pass=sum(r["recog_m"] > .5 for r in rows) / len(rows),
                decoy=sum(r["decoy_m"] for r in rows) / len(rows), look=sum(r["look_m"] for r in rows) / len(rows))
    json.dump(dict(summary=summ, rows=rows), open(os.path.join(d, "atlas.json"), "w"), indent=1)
    print(json.dumps(summ))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--code", default=os.path.dirname(HERE))
    ap.add_argument("--name", required=True)
    ap.add_argument("--seeds", type=int, default=2)
    ap.add_argument("--procs", type=int, default=24)
    ap.add_argument("--judge", action="store_true")
    a = ap.parse_args()
    judge(a) if a.judge else render(a)
