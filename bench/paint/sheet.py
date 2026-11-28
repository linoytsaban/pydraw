"""dev sheet: rows = prompts, cols = old plot(style word) | new medium(s). usage: sheet.py out.png gdir medium[,medium] [old-style-word]"""
import sys, os, glob, pickle, time, numpy as np
from PIL import Image
from pydraw import gbuf as _g
_g._load_media()
out, gdir, meds = sys.argv[1], sys.argv[2], sys.argv[3].split(",")
oldw = sys.argv[4] if len(sys.argv) > 4 else None
only = os.environ.get("ONLY")
t = 256
rows = []
for f in sorted(glob.glob(os.path.join(gdir, "g*.pkl"))):
    if only and os.path.basename(f)[1:3] not in only.split(","):
        continue
    p, G = pickle.load(open(f, "rb"))
    cells = []
    if oldw:
        of = f.replace(".pkl", "_old_%s.png" % oldw.replace(" ", "_"))
        if not os.path.exists(of):
            from pydraw import plot, gbuf
            gbuf._EXP["media"] = "0"
            plot(p if oldw in p else p + ", " + oldw, seed=0, size=512).save(of)
        gbuf._EXP["media"] = "1" if "gbuf" in dir() else None
        cells.append(np.asarray(Image.open(of).convert("RGB").resize((t, t), Image.LANCZOS)))
    for m in meds:
        t0 = time.time()
        A = _g.RENDERERS[m][0](G, 0, [])
        print(os.path.basename(f), m, "%.2fs" % (time.time() - t0), flush=True)
        cells.append(np.asarray(Image.fromarray(np.clip(A, 0, 255).astype(np.uint8)).resize((t, t), Image.LANCZOS)))
    rows.append(np.concatenate(cells, 1))
Image.fromarray(np.concatenate(rows, 0)).save(out)
