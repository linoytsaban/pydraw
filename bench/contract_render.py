"""render a category|prompt list at seeds 0,1 with Pool(2) (wave 19 content lane). usage: contract_render.py LIST OUTDIR [size]"""
import sys, os, multiprocessing as mp
def one(a):
    i, s, p, out, size = a
    from pydraw import plot
    from PIL import Image
    fn = os.path.join(out, "%02d_s%d.png" % (i, s))
    try:
        img = plot(p, seed=s, size=size)
        img.save(fn)
        return fn
    except Exception as e:
        return "FAIL %s %r" % (p, e)
if __name__ == "__main__":
    lst, out = sys.argv[1], sys.argv[2]
    size = int(sys.argv[3]) if len(sys.argv) > 3 else 512
    os.makedirs(out, exist_ok=True)
    ps = [l.strip().split("|", 1)[-1] for l in open(lst) if l.strip() and not l.startswith("#")]
    jobs = [(i, s, p, out, size) for i, p in enumerate(ps) for s in (0, 1)]
    with mp.Pool(2) as pool:
        for r in pool.imap(one, jobs):
            if r.startswith("FAIL"): print(r, flush=True)
