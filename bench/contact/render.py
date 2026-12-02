"""wave 20 contact lane: render the interaction set under a knob config (Pool(2) max), webp + trace logs.
usage: python bench/contact/render.py OUTDIR "EXP string" SIZE SEED [ids...]"""
import os, sys, subprocess
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.environ.get("PYDRAW_ROOT") or os.path.dirname(os.path.dirname(HERE))


def job(a):
    pid, prompt, out, exp, size, seed = a
    png = os.path.join(out, "%s_s%d_%d.png" % (pid, seed, size))
    env = dict(os.environ, PYTHONPATH=ROOT, PYDRAW_EXP=exp)
    r = subprocess.run([sys.executable, "-m", "pydraw", prompt, "-o", png, "--size", str(size), "--seed", str(seed), "-v"],
                       cwd=ROOT, env=env, capture_output=True, text=True, timeout=900)
    open(png[:-4] + ".log", "w").write(r.stdout + r.stderr)
    try:
        from PIL import Image
        Image.open(png).save(png[:-4] + ".webp", quality=88)
        os.remove(png)
    except Exception as ex:
        return "%s FAIL %s" % (pid, ex)
    return pid


if __name__ == "__main__":
    out, exp, size, seed = os.path.abspath(sys.argv[1]), sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
    ids = set(sys.argv[5:])
    os.makedirs(out, exist_ok=True)
    P = [l.strip().split("|", 1) for l in open(os.path.join(HERE, os.environ.get("CX_PROMPTS", "prompts.txt"))) if "|" in l]
    jobs = [(p, t, out, exp, size, seed) for p, t in P if not ids or p in ids]
    with Pool(2) as pool:
        for r in pool.imap_unordered(job, jobs):
            print(r, flush=True)
