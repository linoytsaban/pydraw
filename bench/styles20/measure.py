"""styles lane numbers for a before / after pair of sheet folders (bench/styles20/sheet.py output).
Region masks come from the design stage rebuilt for the same prompt and seed (the kit layout is shared by both paths).
  pr1     share of the picture's top-3% luminance inside the face (P-R1: < 0.05 in painted; lower = better)
  fam_dL  L* of the face's light family minus its shadow family (two families read: ~15-35)
  peck    std of the Laplacian of L* inside the lit face (human-003 'many small fuzzy pecky strokes'; lower = calmer)
  paper   ink styles: fraction of the face left as paper (ink < .15; O2 ~0.6)
  litink  ink styles: mean ink on the lit face / on the shadow face (I1: < 0.5)
  fg      |L*(face) - L*(ground ring around the head)| (figure against ground)
PYTHONPATH=. python -m bench.styles20.measure OUT_BEFORE OUT_AFTER [--size 512]"""
import argparse, json, os
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

from bench.styles20.sheet import PEOPLE, STYLES


def lab_L(img):
    from pydraw.figure.design import to_lab
    return to_lab(img.astype(np.float32) / 255)[..., 0]


def masks(style, i, size):
    from pydraw.figure import build_figure, style_for, portrait_framing
    from pydraw.figure import design as DS
    prompt = STYLES[style].format(PEOPLE[i])
    st, var = style_for(prompt)
    fig = build_figure(prompt, st, size, 0, framing=portrait_framing(prompt) or "portrait", variant=var)
    D = DS.design(fig, 0)
    return D


def metrics(img, D, ink_style):
    from pydraw.figure.design import REG
    L = lab_L(img)
    face = D.reg == REG["face"]
    top = L >= np.quantile(L, .97)
    out = {"pr1": float((top & face).sum() / max(1, top.sum()))}
    lit, shd = face & (D.fam > .8), face & (D.fam < .2)
    out["fam_dL"] = float(L[lit].mean() - L[shd].mean()) if lit.any() and shd.any() else 0.0
    lap = ndi.laplace(ndi.gaussian_filter(L, .7))
    out["peck"] = float(lap[lit].std()) if lit.any() else 0.0
    ring = ndi.binary_dilation(D.m["figure"] > .5, iterations=int(.08 * D.H)) & (D.reg == REG["bg"])
    out["fg"] = float(abs(L[face].mean() - L[ring].mean())) if ring.any() else 0.0
    if ink_style:
        paper = np.quantile(L, .98)
        ink = np.clip((paper - L) / max(1.0, paper - 5), 0, 1)
        out["paper"] = float((ink[face] < .15).mean())
        out["litink"] = float(ink[lit].mean() / max(1e-3, ink[shd].mean())) if shd.any() else 0.0
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("before")
    ap.add_argument("after")
    ap.add_argument("--size", type=int, default=512)
    ap.add_argument("--styles", default="oil,watercolor,gouache,ink,pencil,charcoal")
    ap.add_argument("--n", type=int, default=12)
    a = ap.parse_args()
    res = {}
    for st in a.styles.split(","):
        ink = st in ("ink", "pencil", "charcoal")
        rows = {"before": [], "after": []}
        for i in range(a.n):
            D = None
            for tag, d in (("before", a.before), ("after", a.after)):
                p = os.path.join(d, "%s_%02d_%d.png" % (st, i, a.size))
                if not os.path.exists(p):
                    p = p[:-4] + ".webp"           # sheets are kept as lossless webp (disk limit)
                if not os.path.exists(p):
                    continue
                if D is None:
                    D = masks(st, i, a.size)
                rows[tag].append(metrics(np.asarray(Image.open(p).convert("RGB")), D, ink))
        agg = {}
        for tag, rr in rows.items():
            if rr:
                agg[tag] = {k: round(float(np.mean([r[k] for r in rr])), 3) for k in rr[0]}
        res[st] = agg
        print(st, json.dumps(agg))
    with open(os.path.join(a.after, "measure_%d.json" % a.size), "w") as f:
        json.dump(res, f, indent=1)
