"""craft2: sequential renderer (one process, no pool): python bench/c2_render.py prompts.txt outdir [size] [seed]
PYDRAW_EXP from the environment applies (knobs are read at import)."""
import sys, os, time
import numpy as np
from PIL import Image
from pydraw import plot
pf, out = sys.argv[1], sys.argv[2]
size = int(sys.argv[3]) if len(sys.argv) > 3 else 384
seed = int(sys.argv[4]) if len(sys.argv) > 4 else 0
os.makedirs(out, exist_ok=True)
P = [l.strip() for l in open(pf) if l.strip() and not l.startswith("#")]
for i, p in enumerate(P):
    t = time.time()
    try:
        r = plot(p, seed=seed, size=size)
        im = Image.fromarray(np.asarray(r.pixels, dtype=np.uint8)).convert("RGB")
    except Exception as e:
        im = Image.new("RGB", (size, size), "red"); print("ERR", p, repr(e), flush=True)
    im.save(f"{out}/{i:02d}.png")
    print(f"{i} {time.time()-t:.1f}s {p}", flush=True)
