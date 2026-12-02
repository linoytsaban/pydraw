"""wave 19 plan lane: render a category|prompt list with Pool(2) (no subprocess per render).
usage: PYTHONPATH=. python bench/pp_render.py <prompts.txt> <outdir> [--seeds 0,1] [--exp k=v,k=v] [--claim] [--size 384]"""
import argparse, os, sys, time
from multiprocessing import Pool


def _init(exp, claim):
    os.environ["PYDRAW_EXP"] = exp
    if claim:
        os.environ["PYDRAW_CLAIM"] = "2"


def _one(job):
    i, prompt, seed, size, out = job
    import pydraw
    t = time.time()
    try:
        img = pydraw.plot(prompt, seed=seed, size=size)
        img.save(out)
        return out, time.time() - t, None
    except Exception as ex:
        return out, time.time() - t, repr(ex)[:200]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("prompts")
    ap.add_argument("outdir")
    ap.add_argument("--seeds", default="0,1")
    ap.add_argument("--exp", default="")
    ap.add_argument("--claim", action="store_true")
    ap.add_argument("--size", type=int, default=384)
    ap.add_argument("--only", default="", help="comma list of prompt indices")
    ap.add_argument("--workers", type=int, default=2)
    a = ap.parse_args()
    rows = [l.rstrip("\n").split("|", 1) for l in open(a.prompts) if l.strip() and not l.startswith("#")]
    rows = [r if len(r) == 2 else ["", r[0]] for r in rows]
    only = {int(x) for x in a.only.split(",") if x}
    os.makedirs(a.outdir, exist_ok=True)
    jobs = [(i, p, int(s), a.size, os.path.join(a.outdir, "%02d_s%s.png" % (i, s)))
            for i, (c, p) in enumerate(rows) if not only or i in only for s in a.seeds.split(",")]
    with Pool(min(2, a.workers), initializer=_init, initargs=(a.exp, a.claim)) as pool:
        for out, dt, err in pool.imap_unordered(_one, jobs):
            if err:
                print("FAIL", out, err, flush=True)
    print("done", len(jobs), file=sys.stderr)


if __name__ == "__main__":
    main()
