"""styles lane (wave 20) before/after sheets: 12+ people x the portrait styles, rendered through the fig2d path
(pydraw.figure.render_figure, the same call plot() makes). Pool(2) max.
PYTHONPATH=. python -m bench.styles20.sheet OUTDIR [--size 512] [--styles oil,watercolor] [--exp k=v,...] [--n 12]"""
import argparse, os, time
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw

PEOPLE = [
    "a young woman with long auburn hair, three-quarter view",
    "an old man with a grey beard and short white hair, front view",
    "a girl with a short black bob and dark skin, front view",
    "a middle-aged man with short brown hair, three-quarter view",
    "an elderly woman with white hair in a bun, front view",
    "a young man with curly black hair and brown skin, three-quarter view",
    "a teenage boy with messy blond hair and freckles, front view",
    "a woman with dark brown skin and long black braids, three-quarter view",
    "a bald man with a dark beard and tan skin, front view",
    "a smiling young woman with a blonde ponytail, three-quarter view",
    "a little boy with short red hair, front view",
    "an east asian woman with straight black shoulder-length hair, three-quarter view",
    "a middle-aged woman with grey curly hair and glasses, front view",
    "a young man with long wavy brown hair, front view",
]
STYLES = {
    "oil": "oil painting portrait of {}",
    "watercolor": "watercolor portrait of {}",
    "gouache": "gouache portrait of {}",
    "painted": "painted portrait of {}",
    "ink": "pen and ink portrait of {}",
    "pencil": "pencil portrait of {}",
    "charcoal": "charcoal portrait of {}",
    "anime": "anime portrait of {}, cel shaded",
    "pixel": "pixel art portrait of {}",
}


def one(a):
    style, i, size, out, seed = a
    from pydraw.figure import render_figure, style_for, portrait_framing
    prompt = STYLES[style].format(PEOPLE[i])
    t = time.time()
    st, var = style_for(prompt)
    fr = portrait_framing(prompt) or "portrait"
    img, fig = render_figure(prompt, st, size, seed, fr, var)
    p = os.path.join(out, "%s_%02d_%d.png" % (style, i, size))
    Image.fromarray(img).save(p)
    return p, time.time() - t


def sheet(paths, out, cols, cell=256):
    rows = (len(paths) + cols - 1) // cols
    S = Image.new("RGB", (cols * cell, rows * cell), (255, 255, 255))
    for k, p in enumerate(paths):
        im = Image.open(p).convert("RGB").resize((cell, cell), Image.LANCZOS)
        S.paste(im, ((k % cols) * cell, (k // cols) * cell))
    S.save(out, quality=88)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--size", type=int, default=512)
    ap.add_argument("--styles", default="oil,watercolor,gouache,ink,pencil,charcoal")
    ap.add_argument("--n", type=int, default=12)
    ap.add_argument("--sel", default="")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--cell", type=int, default=256)
    ap.add_argument("--np", type=int, default=2)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    idx = [int(x) for x in a.sel.split(",")] if a.sel else list(range(a.n))
    jobs = [(s, i, a.size, a.out, a.seed) for s in a.styles.split(",") for i in idx]
    with Pool(min(2, a.np)) as P:
        res = P.map(one, jobs, chunksize=1)
    for s in a.styles.split(","):
        ps = [p for p, _ in res if os.path.basename(p).startswith(s + "_")]
        sheet(ps, os.path.join(a.out, "sheet_%s_%d.webp" % (s, a.size)), cols=min(6, len(ps)), cell=a.cell)
    print("mean %.1fs/render" % np.mean([t for _, t in res]))
