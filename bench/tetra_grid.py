"""wave 16 tetrapod: one-process grid of prompts under one env (PYDRAW_EXP), native canvas tiles.
    PYTHONPATH=. python bench/tetra_grid.py out.png "env" [--size 512] [--cols 4] prompt1 | prompt2 | ..."""
import os
import sys
import time
import numpy as np
from PIL import Image, ImageDraw


def main(a):
    out, env = a[0], a[1]
    size = int(a[a.index("--size") + 1]) if "--size" in a else 512
    cols = int(a[a.index("--cols") + 1]) if "--cols" in a else 4
    rest = [x for i, x in enumerate(a[2:], 2) if not x.startswith("--") and a[i - 1] not in ("--size", "--cols")]
    P = [p.strip() for p in " ".join(rest).split("|") if p.strip()]
    os.environ["PYDRAW_EXP"] = env
    from pydraw import plot
    t = size // 2
    sh = Image.new("RGB", (cols * t, ((len(P) + cols - 1) // cols) * (t + 12)), "white")
    d = ImageDraw.Draw(sh)
    for i, p in enumerate(P):
        t0 = time.time()
        im = Image.fromarray(np.asarray(plot(p, seed=0, size=size).pixels, dtype=np.uint8)).convert("RGB")
        print(f"{time.time() - t0:.1f}s {p}", flush=True)
        x, y = (i % cols) * t, (i // cols) * (t + 12)
        sh.paste(im.resize((t, t), Image.NEAREST), (x, y + 12))
        d.text((x + 2, y), p[:t // 6], fill="black")
    sh.save(out)


if __name__ == "__main__":
    main(sys.argv[1:])
