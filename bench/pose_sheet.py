"""Contact sheet of 3D renders for a prompt list (parallel, CPU).
    python bench/pose_sheet.py prompts.txt out.png [--res 224] [--cols 6] [--jobs 24] [--only 3,5,9]"""
import sys
import time
from multiprocessing import Pool
from PIL import Image, ImageDraw


def _one(a):
    p, res = a
    from pydraw3d import plot3d
    t = time.time()
    try:
        im = plot3d(p, seed=0, res=res)
    except Exception as e:
        import traceback
        print("FAIL", p, traceback.format_exc(), flush=True)
        im = Image.new("RGB", (res, res), (255, 0, 0))
    print("%.1fs %s" % (time.time() - t, p), flush=True)
    return im.resize((res, res)).tobytes()


def main(argv):
    src, out = argv[0], argv[1]
    opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
    res, cols, jobs = int(opt("--res", 224)), int(opt("--cols", 6)), int(opt("--jobs", 24))
    prompts = [l.strip() for l in open(src) if l.strip() and not l.startswith("#")]
    only = opt("--only", None)
    if only:
        prompts = [prompts[int(i)] for i in only.split(",")]
    with Pool(jobs) as pool:
        ims = pool.map(_one, [(p, res) for p in prompts], chunksize=1)
    cols = min(cols, len(prompts))
    rows = (len(prompts) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * res, rows * (res + 16)), (255, 255, 255))
    dr = ImageDraw.Draw(sheet)
    for i, (p, b) in enumerate(zip(prompts, ims)):
        x, y = (i % cols) * res, (i // cols) * (res + 16)
        sheet.paste(Image.frombytes("RGB", (res, res), b), (x, y))
        dr.text((x + 2, y + res + 2), p[:38], fill=(0, 0, 0))
    sheet.save(out)


if __name__ == "__main__":
    main(sys.argv[1:])
