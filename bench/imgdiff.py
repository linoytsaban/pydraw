"""compare two bench output dirs image by image: max / mean abs pixel diff, % pixels changed by > 8 levels.
    python bench/imgdiff.py DIR_A DIR_B [--sheet OUT.png]   (sheet: A | B | 4x diff, one row per image)"""
import os
import sys

import numpy as np
from PIL import Image


def main():
    a, b = sys.argv[1], sys.argv[2]
    sheet = sys.argv[sys.argv.index("--sheet") + 1] if "--sheet" in sys.argv else None
    rows = []
    for fn in sorted(os.listdir(a)):
        if not fn.endswith(".png") or not os.path.exists(os.path.join(b, fn)):
            continue
        A = np.asarray(Image.open(os.path.join(a, fn)).convert("RGB"), np.int16)
        B = np.asarray(Image.open(os.path.join(b, fn)).convert("RGB"), np.int16)
        if A.shape != B.shape:
            print(fn, "shape differs", A.shape, B.shape)
            continue
        d = np.abs(A - B).max(-1)
        print("%s  max %3d  mean %.3f  >8: %.3f%%" % (fn, d.max(), d.mean(), (d > 8).mean() * 100))
        if sheet:
            D = np.clip(d * 4, 0, 255).astype(np.uint8)
            rows.append(np.concatenate([A.astype(np.uint8), B.astype(np.uint8), np.stack([D] * 3, -1)], 1))
    if sheet and rows:
        w = max(r.shape[1] for r in rows)
        rows = [np.pad(r, ((0, 0), (0, w - r.shape[1]), (0, 0))) for r in rows]
        Image.fromarray(np.concatenate(rows, 0)).save(sheet)


if __name__ == "__main__":
    main()
