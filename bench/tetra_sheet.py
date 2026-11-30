"""wave 16 tetrapod: before / after pair sheet in ONE process (no pool: WAVE16 resource limits).
    PYTHONPATH=. python bench/tetra_sheet.py prompts.txt out.png "envA" "envB" [--size 384] [--3d]
envA / envB are PYDRAW_EXP strings (knobs are read per call, so one process can render both sides).
Tiles are saved at the native pixel canvas (size / 2) so the sheet stays small."""
import os
import sys
import time
import numpy as np
from PIL import Image, ImageDraw


def render(p, env, size, three):
    os.environ["PYDRAW_EXP"] = env
    t = time.time()
    try:
        if three:
            from pydraw3d import plot3d
            im = plot3d(p, seed=0, res=size).convert("RGB")
        else:
            from pydraw import plot
            r = plot(p, seed=0, size=size)
            im = Image.fromarray(np.asarray(r.pixels, dtype=np.uint8)).convert("RGB")
    except Exception as e:
        print("ERR", p, repr(e), flush=True)
        im = Image.new("RGB", (size, size), "red")
    return im, time.time() - t


def main(a):
    pf, out, ea, eb = a[:4]
    size = int(a[a.index("--size") + 1]) if "--size" in a else 384
    three = "--3d" in a
    tile = size // 2 if not three else min(size, 192)
    P = [l.strip() for l in open(pf) if l.strip() and not l.startswith("#")]
    cols = 3
    ch = tile + 14
    W = cols * (2 * tile + 8)
    sheet = Image.new("RGB", (W, ((len(P) + cols - 1) // cols) * ch), "white")
    d = ImageDraw.Draw(sheet)
    ta = tb = 0.0
    for i, p in enumerate(P):
        A, t1 = render(p, ea, size, three)
        B, t2 = render(p, eb, size, three)
        ta, tb = ta + t1, tb + t2
        print(f"{i} {t1:.1f}s {t2:.1f}s {p}", flush=True)
        x, y = (i % cols) * (2 * tile + 8), (i // cols) * ch
        sheet.paste(A.resize((tile, tile), Image.NEAREST), (x, y + 14))
        sheet.paste(B.resize((tile, tile), Image.NEAREST), (x + tile, y + 14))
        d.text((x + 2, y + 1), f"{i}: {p[:2 * tile // 6]}", fill="black")
    sheet.save(out)
    print(f"total A {ta:.1f}s B {tb:.1f}s -> {out}")


if __name__ == "__main__":
    main(sys.argv[1:])
