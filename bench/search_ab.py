"""Before/after for pydraw3d search: default one-shot render vs search=budget, critic flags on both.
    PYTHONPATH=. python bench/search_ab.py [--quick] [--budget 6] [--jobs 6] [--seeds 0]
--evals N: stop after N previews instead of the wall-clock budget (fair on a shared, loaded machine).
--quick: only critic the default previews (no search, no full renders).
Writes out/wave11_search/{base,search}/NN.png, results.json, sheet_*.png."""
import sys, os, json, time
os.environ.setdefault("OMP_NUM_THREADS", "2")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "2")
from multiprocessing import Pool

OUT = "out/wave11_search"


def critic_only(p):
    from pydraw3d.search import Searcher
    S = Searcher(p)
    r = S.evaluate({})
    if r is None:
        return p, None
    return p, (r["score"], [repr(f) for f in r["findings"]], S.timing[-1])


def full(args):
    i, p, budget, seed, evals = args
    from pydraw3d import plot3d
    from pydraw3d.search import search_plot3d
    t0 = time.time()
    base = plot3d(p, seed=seed)
    tb = time.time() - t0
    t0 = time.time()
    im = search_plot3d(p, seed=seed, budget=budget, evals=evals)
    ts = time.time() - t0
    tag = "%02d_s%d" % (i, seed)
    base.save("%s/base/%s.png" % (OUT, tag))
    im.save("%s/search/%s.png" % (OUT, tag))
    info = im.info.get("search")
    if info is None:
        return dict(i=i, prompt=p, seed=seed, fallback=True)
    return dict(i=i, prompt=p, seed=seed, base_score=info["base_score"], best_score=info["best_score"],
                base_hard=sum(f.hard for f in info["base_findings"]), best_hard=sum(f.hard for f in info["best_findings"]),
                base_findings=[repr(f) for f in info["base_findings"]], best_findings=[repr(f) for f in info["best_findings"]],
                program={k: (str(v) if not isinstance(v, (int, float)) else v) for k, v in info["program"].items()},
                previews=info["previews"], t_base=tb, t_search=ts)


def main():
    a = sys.argv[1:]
    budget = float(a[a.index("--budget") + 1]) if "--budget" in a else 6.0
    jobs = int(a[a.index("--jobs") + 1]) if "--jobs" in a else 6
    evals = int(a[a.index("--evals") + 1]) if "--evals" in a else None
    seeds = [int(x) for x in a[a.index("--seeds") + 1].split(",")] if "--seeds" in a else [0]
    prompts = [l.strip() for l in open("bench/search_prompts.txt") if l.strip()]
    os.makedirs(OUT + "/base", exist_ok=True)
    os.makedirs(OUT + "/search", exist_ok=True)
    if "--quick" in a:
        with Pool(jobs) as pool:
            for p, r in pool.imap(critic_only, prompts):
                print("%-45s %s" % (p, "FALLBACK" if r is None else "%5.2f %.2fs %s" % (r[0], r[2], "; ".join(r[1]))), flush=True)
        return
    work = [(i, p, budget, s, evals) for s in seeds for i, p in enumerate(prompts)]
    res = []
    with Pool(jobs) as pool:
        for r in pool.imap_unordered(full, work):
            res.append(r)
            if r.get("fallback"):
                print("FALLBACK", r["prompt"], flush=True)
            else:
                print("%02d %-42s hard %d->%d score %.2f->%.2f (%d previews) %s" % (r["i"], r["prompt"], r["base_hard"], r["best_hard"], r["base_score"],
                      r["best_score"], r["previews"], " | ".join(r["best_findings"])), flush=True)
    res.sort(key=lambda r: (r["seed"], r["i"]))
    json.dump(res, open(OUT + "/results.json", "w"), indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o))
    ok = [r for r in res if not r.get("fallback")]
    fb = sum(1 for r in ok if r["base_hard"]); fs = sum(1 for r in ok if r["best_hard"])
    print("images with a hard critic flag: default %d / %d -> search %d / %d" % (fb, len(ok), fs, len(ok)))
    print("mean critic score %.2f -> %.2f" % (sum(r["base_score"] for r in ok) / len(ok), sum(r["best_score"] for r in ok) / len(ok)))


if __name__ == "__main__":
    main()
