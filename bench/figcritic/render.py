"""render a style|prompt file into OUT/<style>/NN.png (+ a contact sheet per style). Pool(2) max (WAVE18 limits).
PYTHONPATH=<tree> OMP_NUM_THREADS=2 python -m bench.figcritic.render PROMPTS OUT [--seed 0] [--np 2] [--sel 0,3]"""
import argparse, os, time
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw


_CAPTURED = []


def _hook_figure():
    """capture the Figure the portrait path builds (same process, same call) so its layout landmarks can be written as
    the renderer's CLAIM (NN.lm.json). figcritic then verifies each claimed eye / mouth is actually drawn there."""
    try:
        import pydraw.figure as F
    except ImportError:
        return
    if getattr(F, "_figcritic_hooked", False):
        return
    orig = F.build_figure

    def wrapped(*a, **k):
        fig = orig(*a, **k)
        _CAPTURED.append(fig)
        return fig
    F.build_figure = wrapped
    F._figcritic_hooked = True


def claim_landmarks(fig, size):
    """layout points -> figcritic landmark dict in output pixels"""
    L = fig.layout
    s = size / float(L.size)
    pt = L.pt
    P = lambda k: [float(pt[k][0]) * s, float(pt[k][1]) * s] if k in pt else None
    eyes = sorted([P("eye_L"), P("eye_R")], key=lambda p: p[0])
    lm = {"eye_a": eyes[0], "eye_b": eyes[1], "nose": P("nose_base"), "mouth": P("mouth_c"), "chin": P("chin"),
          "crown": P("crown")}
    try:
        face = np.asarray(L.face, float) * s
        ny = lm["nose"][1]
        band = face[np.abs(face[:, 1] - ny) < .06 * L.H * s]
        if len(band) >= 2:
            lm["face_a"] = [float(band[:, 0].min()), ny]
            lm["face_b"] = [float(band[:, 0].max()), ny]
    except Exception:
        pass
    lm["_src"] = "renderer layout claim (pydraw.figure); figcritic verifies the eyes / mouth are drawn there"
    return lm


def one(args):
    i, style, prompt, out, seed = args
    t = time.time()
    _hook_figure()
    del _CAPTURED[:]
    size = 384 if style == "pixel" else 512
    lm = None
    try:
        from pydraw import plot
        r = plot(prompt, seed=seed, size=size)
        im = Image.fromarray(np.asarray(r.pixels, dtype=np.uint8)).convert("RGB")
        if _CAPTURED:                       # build_figure only runs on the portrait path
            lm = claim_landmarks(_CAPTURED[-1], im.size[0])
    except Exception as e:                                       # a crash is a result, not a stop
        im = Image.new("RGB", (size, size), (255, 0, 0))
        print("ERR", i, prompt, repr(e), flush=True)
    os.makedirs(os.path.join(out, style), exist_ok=True)
    im.save(os.path.join(out, style, f"{i:02d}.png"))
    if lm is not None:
        import json
        json.dump(lm, open(os.path.join(out, style, f"{i:02d}.lm.json"), "w"))
    print(f"{i:02d} {time.time() - t:5.1f}s {style} {prompt}", flush=True)
    return i, style, prompt


def read(path):
    rows = []
    for l in open(path):
        l = l.strip()
        if l and not l.startswith("#"):
            s, p = l.split("|", 1)
            rows.append((len(rows), s, p))
    return rows


def sheet(out, rows, T=256):
    for style in sorted({s for _, s, _ in rows}):
        rs = [(i, p) for i, s, p in rows if s == style and os.path.exists(os.path.join(out, style, f"{i:02d}.png"))]
        if not rs:
            continue
        W = 3
        S = Image.new("RGB", (W * T, ((len(rs) + W - 1) // W) * (T + 28)), "white")
        d = ImageDraw.Draw(S)
        for k, (i, p) in enumerate(rs):
            im = Image.open(os.path.join(out, style, f"{i:02d}.png")).convert("RGB")
            im = im.resize((T, T), Image.NEAREST if style == "pixel" else Image.LANCZOS)
            x, y = (k % W) * T, (k // W) * (T + 28)
            S.paste(im, (x, y + 28))
            d.text((x + 3, y + 2), f"{i:02d} {p[:42]}", fill="black")
            d.text((x + 3, y + 14), p[42:84], fill="black")
        S.save(os.path.join(out, f"sheet_{style}.png"))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("prompts"); ap.add_argument("out"); ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--np", type=int, default=2); ap.add_argument("--sel")
    a = ap.parse_args()
    rows = read(a.prompts)
    if a.sel:
        keep = {int(x) for x in a.sel.split(",")}
        rows_r = [r for r in rows if r[0] in keep]
    else:
        rows_r = rows
    with Pool(min(2, a.np)) as pool:
        list(pool.imap_unordered(one, [(i, s, p, a.out, a.seed) for i, s, p in rows_r]))
    sheet(a.out, rows)
    print("sheets in", a.out)
