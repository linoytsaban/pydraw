"""Before / after sheet for language changes (dev helper; PIL only for the contact sheet).
    python bench/lang_sheet.py PROMPTS OUTDIR --before ROOT [--3d] [--procs 3] [--size 256]
PROMPTS: one per line (heldout/dev format "prompt || expectations" is fine). Before = the pydraw tree at ROOT (e.g. an
export of master), after = this tree. Same seed (0). Writes OUTDIR/NN_{before,after}_{px,3d}.png and sheet_px.png."""
import os, subprocess, sys, textwrap
from multiprocessing import Pool

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORKER = r'''
import sys, io, contextlib
p, out, r3, size = sys.argv[1], sys.argv[2], sys.argv[3] == "1", int(sys.argv[4])
with contextlib.redirect_stderr(io.StringIO()):
    from PIL import Image
    if r3:
        from pydraw3d import plot3d
        im = plot3d(p, seed=0, size=size)
        im.save(out)
    else:
        from pydraw import plot
        im = plot(p, seed=0, size=size)
        a = Image.new("RGB", (im.width, im.height)); a.putdata([px for row in im.pixels for px in row]); a.save(out)
'''


def job(a):
    root, p, out, r3, size = a
    if os.path.exists(out):
        return out
    env = dict(os.environ, PYTHONPATH=root)
    subprocess.run(["nice", "-n", "10", sys.executable, "-c", WORKER, p, out, "1" if r3 else "0", str(size)], env=env,
                   cwd=root, timeout=900, capture_output=True)
    return out


def sheet(prompts, outdir, tag, cell=256):
    from PIL import Image, ImageDraw
    cols = 2
    pad = 46
    W = cols * 2 * cell + (cols - 1) * 12
    rows = (len(prompts) + cols - 1) // cols
    S = Image.new("RGB", (W, rows * (cell + pad)), (250, 250, 248))
    d = ImageDraw.Draw(S)
    for k, p in enumerate(prompts):
        x = (k % cols) * (2 * cell + 12)
        y = (k // cols) * (cell + pad)
        for j, side in enumerate(("before", "after")):
            f = os.path.join(outdir, "%02d_%s_%s.png" % (k, side, tag))
            if os.path.exists(f):
                S.paste(Image.open(f).convert("RGB").resize((cell, cell), Image.NEAREST), (x + j * cell, y + pad))
        lines = textwrap.wrap("%d. %s" % (k, p), 2 * cell // 6)[:3]
        for i, l in enumerate(lines):
            d.text((x + 2, y + 2 + i * 13), l, fill=(20, 20, 20))
    S.save(os.path.join(outdir, "sheet_%s.png" % tag))
    per = 6   # pages of 12 prompts (a 60-prompt sheet is too tall to look at)
    for k in range(0, rows, per):
        S.crop((0, k * (cell + pad), W, min(S.height, (k + per) * (cell + pad)))).save(
            os.path.join(outdir, "page_%s_%02d.png" % (tag, k // per)))


if __name__ == "__main__":
    src, outdir = sys.argv[1], sys.argv[2]
    before = sys.argv[sys.argv.index("--before") + 1]
    procs = int(sys.argv[sys.argv.index("--procs") + 1]) if "--procs" in sys.argv else 3
    size = int(sys.argv[sys.argv.index("--size") + 1]) if "--size" in sys.argv else 256
    r3 = "--3d" in sys.argv
    os.makedirs(outdir, exist_ok=True)
    prompts = [l.split("||")[0].strip() for l in open(src) if l.strip() and not l.startswith("#")]
    tag = "3d" if r3 else "px"
    jobs = []
    for k, p in enumerate(prompts):
        jobs.append((before, p, os.path.join(outdir, "%02d_before_%s.png" % (k, tag)), r3, size))
        jobs.append((HERE, p, os.path.join(outdir, "%02d_after_%s.png" % (k, tag)), r3, size))
    with Pool(procs) as pool:
        for i, o in enumerate(pool.imap_unordered(job, jobs)):
            pass
    sheet(prompts, outdir, tag)
    print("sheet:", os.path.join(outdir, "sheet_%s.png" % tag))
