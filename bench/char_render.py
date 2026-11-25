"""Dev helper (wave 12 characters): render a prompt list with BOTH renderers into a folder (parallel, CPU).
    python bench/char_render.py prompts.txt outdir [--res 320] [--jobs 24] [--only 0,3] [--mode pixel,3d]
Writes outdir/NN_pixel.png and outdir/NN_3d.png (+ NN.trace.txt)."""
import os
import sys
import time
from multiprocessing import Pool


def _one(a):
    i, p, res, outdir, mode = a
    from PIL import Image
    tr = []
    if "pixel" in mode:
        t = time.time()
        try:
            from pydraw import plot
            img = plot(p, seed=0, size=res)
            im = Image.new("RGB", (img.width, img.height))
            im.putdata([tuple(int(max(0, min(255, v))) for v in px) for row in img.pixels for px in row])
            im.save(os.path.join(outdir, "%02d_pixel.png" % i))
            tr += ["## pixel"] + list(img.trace)
        except Exception:
            import traceback
            tr += ["## pixel FAIL", traceback.format_exc()]
        print("%5.1fs pixel %s" % (time.time() - t, p), flush=True)
    if "3d" in mode:
        t = time.time()
        try:
            from pydraw3d import plot3d
            im, t3 = plot3d(p, seed=0, res=res, return_trace=True)
            im.save(os.path.join(outdir, "%02d_3d.png" % i))
            tr += ["## 3d"] + list(t3)
        except Exception:
            import traceback
            tr += ["## 3d FAIL", traceback.format_exc()]
        print("%5.1fs 3d    %s" % (time.time() - t, p), flush=True)
    open(os.path.join(outdir, "%02d.trace.txt" % i), "w").write(p + "\n" + "\n".join(map(str, tr)))


def main(argv):
    src, outdir = argv[0], argv[1]
    opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
    res, jobs, mode = int(opt("--res", 320)), int(opt("--jobs", 24)), opt("--mode", "pixel,3d")
    prompts = [l.strip() for l in open(src) if l.strip() and not l.startswith("#")]
    idx = list(range(len(prompts)))
    if opt("--only", None):
        idx = [int(i) for i in opt("--only", None).split(",")]
    os.makedirs(outdir, exist_ok=True)
    with Pool(jobs) as pool:
        pool.map(_one, [(i, prompts[i], res, outdir, mode) for i in idx], chunksize=1)


if __name__ == "__main__":
    main(sys.argv[1:])
