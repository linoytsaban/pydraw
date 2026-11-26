"""critic sheet renderer: PYTHONPATH=<tree> python render.py prompts.txt tag style [nproc]  (style pixel|3d)
env CRIT_SEL=0,3,5 picks prompt indices; CRIT_SIZE overrides tile size."""
import sys, os, time
from multiprocessing import Pool
from PIL import Image, ImageDraw
import numpy as np
OUT = "/home/ubuntu/pydraw/out/night/critic"


def one(args):
    i, p, style, tag, size = args
    t = time.time()
    try:
        if style == "3d":
            from pydraw3d import plot3d
            im = plot3d(p, seed=0, res=size).convert("RGB")
        else:
            from pydraw import plot
            r = plot(p, seed=0, size=size)
            im = Image.fromarray(np.asarray(r.pixels, dtype=np.uint8)).convert("RGB")
    except Exception as e:
        im = Image.new("RGB", (size, size), "red"); print("ERR", p, repr(e), flush=True)
    im = im.resize((size, size), Image.NEAREST)
    os.makedirs(f"{OUT}/{tag}", exist_ok=True)
    im.save(f"{OUT}/{tag}/{i:02d}.png")
    print(f"{i} {time.time()-t:.1f}s {p}", flush=True)
    return i


if __name__ == "__main__":
    pf, tag, style = sys.argv[1:4]
    n = int(sys.argv[4]) if len(sys.argv) > 4 else 3
    size = int(os.environ.get("CRIT_SIZE", 384 if style != "3d" else 256))
    P = [l.strip() for l in open(pf) if l.strip()]
    sel = os.environ.get("CRIT_SEL")
    idx = [int(x) for x in sel.split(",")] if sel else list(range(len(P)))
    with Pool(n) as pool:
        list(pool.imap_unordered(one, [(i, P[i], style, tag, size) for i in idx]))
    W = 4
    ims = [(i, Image.open(f"{OUT}/{tag}/{i:02d}.png")) for i in idx]
    H = (len(ims) + W - 1) // W
    sheet = Image.new("RGB", (W * size, H * (size + 24)), "white")
    d = ImageDraw.Draw(sheet)
    for k, (i, im) in enumerate(ims):
        x, y = (k % W) * size, (k // W) * (size + 24)
        sheet.paste(im, (x, y + 24))
        d.text((x + 4, y + 6), f"{i}: {P[i][:size // 6]}", fill="black")
    sheet.save(f"{OUT}/sheet_{tag}.png")
    print("sheet", f"{OUT}/sheet_{tag}.png")
