"""visual check of the G-buffer: python bench/gbuf_sheet.py OUT_PREFIX "prompt 1" "prompt 2" ... (4 prompts per sheet; one process)"""
import sys, time
import numpy as np
from pydraw import gbuf
from pydraw.canvas import png_bytes
pre, prompts = sys.argv[1], sys.argv[2:]
size = 512
rows = []
k = 0
for i, p in enumerate(prompts):
    t = time.time()
    G = gbuf.gbuffer(p, seed=0, size=size)
    print("%-60s %.1fs %d objs" % (p[:60], time.time() - t, len(G.objects)), flush=True)
    rows.append(np.concatenate([gbuf._down(t_, 160) for _, t_ in gbuf.tiles(G)], 1))
    del G
    if len(rows) == 4 or i == len(prompts) - 1:
        S = np.clip(np.concatenate(rows, 0), 0, 255)
        open("%s_%d.png" % (pre, k), "wb").write(png_bytes(S, S.shape[1], S.shape[0]))
        rows, k = [], k + 1
