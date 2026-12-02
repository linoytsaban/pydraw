"""wave 20 body lane: standalone figure sheets (pose x style x size) and prompt sheets (before | after).

    python bench/body_sheet.py poses OUT.webp [--size 512] [--style paint]
    python bench/body_sheet.py ladder OUT.webp            figures 30..900 px tall (detail grows with size)
    python bench/body_sheet.py prompts LIST.txt OUTDIR [--size 512] [--seeds 0]   renders before (body2d=0) / after
"""
import os
import sys
import json
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))


def label(im, text):
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, im.width, 14], fill=(0, 0, 0))
    d.text((3, 1), text, fill=(255, 255, 255))
    return im


def grid(ims, cols, path, cell=None):
    cell = cell or ims[0].width
    rows = (len(ims) + cols - 1) // cols
    G = Image.new("RGB", (cols * cell, rows * cell), (255, 255, 255))
    for i, im in enumerate(ims):
        if im.width != cell:
            im = im.resize((cell, cell), Image.LANCZOS)
        G.paste(im, ((i % cols) * cell, (i // cols) * cell))
    G.save(path, quality=88)
    return G


def poses(out, size=512, styles=("paint",), seed=0):
    from pydraw.figure.body import figure_image
    from pydraw.figure.body_pose import POSES
    spec = [("stand", None, "m", 30), ("stand", None, "f", 30), ("walk", None, "f", 28), ("run", None, "m", 20),
            ("sit", "hands", "m", 70), ("sit_ground", None, "f", 9), ("cross_legged", None, "f", 30), ("kneel", None, "m", 40),
            ("kneel2", "pray", "f", 60), ("bend", None, "f", 45), ("wind", None, "m", 50), ("lie", None, "m", 30),
            ("sleep", None, "f", 30), ("jump", "cheer", "m", 10), ("stand", "wave", "f", 6), ("stand", "point", "m", 35),
            ("stand", "reach_up", "f", 25), ("stand", "carry", "m", 40), ("walk", "lead", "m", 30), ("stand", "paint", "f", 35),
            ("stand", "rod", "m", 60), ("stand", "dance", "f", 22), ("stand", "push", "m", 30), ("stand", "hands", "m", 72)]
    ims = []
    for st in styles:
        for i, (n, a, sx, age) in enumerate(spec):
            img, B = figure_image(n, a, st, size, seed=seed + i, sex=sx, age=age)
            ims.append(label(Image.fromarray(img), "%s %s %s %s%d" % (st, n, a or "", sx, age)))
    grid(ims, 6, out, cell=256 if size >= 512 else size)


def people(out, style="paint", size=512):
    """12 different people (age, sex, build) in one style, each with a different verb"""
    from pydraw.figure.body import figure_image
    spec = [(3, "f", "normal", "walk", None), (7, "m", "normal", "run", None), (10, "f", "slim", "stand", "wave"),
            (15, "m", "normal", "stand", "point"), (25, "f", "normal", "walk", None), (30, "m", "muscular", "stand", "carry"),
            (40, "m", "heavyset", "sit", "hands"), (45, "f", "chubby", "bend", None), (55, "m", "stocky", "kneel", None),
            (70, "f", "normal", "walk", "cane"), (78, "m", "slim", "sit", None), (35, "f", "normal", "stand", "dance")]
    ims = []
    for i, (age, sx, b, n, a) in enumerate(spec):
        img, B = figure_image(n, a, style, size, seed=100 + i, sex=sx, age=age, build=b)
        ims.append(label(Image.fromarray(img), "%s %s%d %s %s %s" % (style, sx, age, b, n, a or "")))
    grid(ims, 6, out, cell=256)


def ladder(out, style="paint"):
    from pydraw.figure.body import figure_image
    ims = []
    for st in ("paint", "anime", "ink", "pixel"):
        for px in (30, 60, 120, 240, 480, 900):
            sz = 1024 if px > 400 else 512
            img, B = figure_image("walk" if px < 200 else "stand", None, st, sz, stature=px, seed=px, sex="f" if px % 60 else "m")
            im = Image.fromarray(img)
            ys, xs = np.nonzero(np.asarray(img).std(-1) >= 0)
            # crop around the figure so small ones are visible at sheet scale
            cx, cy = B.J["pelvis"]
            k = 2 if st == "pixel" else 1
            half = max(40, px * .62)
            box = (int(cx * k - half), int(B.J["crown"][1] * k - half * .25), int(cx * k + half), int(B.J["crown"][1] * k + half * 1.75))
            im = im.crop(box).resize((256, 256), Image.NEAREST if px < 120 or st == "pixel" else Image.LANCZOS)
            ims.append(label(im, "%s %dpx" % (st, px)))
    grid(ims, 6, out, cell=256)


def prompts(listfile, outdir, size=512, seeds=(0,), tags=("before", "after")):
    import subprocess
    from multiprocessing import Pool
    P = [l.strip() for l in open(listfile) if l.strip() and not l.startswith("#")]
    os.makedirs(outdir, exist_ok=True)
    jobs = []
    for i, p in enumerate(P):
        for s in seeds:
            for tag, exp in (("before", "fig2d=1"), ("after", "fig2d=1,body2d=1")):
                if tag not in tags:
                    continue
                jobs.append((p, s, size, os.path.join(outdir, "%02d_s%d_%s.png" % (i, s, tag)), exp))
    with Pool(int(os.environ.get("BODY_POOL", "2"))) as pool:
        pool.map(_one, jobs)


def _one(job):
    import subprocess
    p, s, size, out, exp = job
    if os.path.exists(out):
        return
    env = dict(os.environ, PYDRAW_EXP=exp, PYTHONPATH=".", PYDRAW_BODY_CLAIMS=os.path.join(os.path.dirname(out), "claims.jsonl"))
    subprocess.run([sys.executable, "-m", "pydraw", p, "-o", out, "--size", str(size), "--seed", str(s)], env=env,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=900)


def pairs_sheet(listfile, outdir, out, size=512, seeds=(0,)):
    P = [l.strip() for l in open(listfile) if l.strip() and not l.startswith("#")]
    ims = []
    for i, p in enumerate(P):
        for s in seeds:
            for tag in ("before", "after"):
                f = os.path.join(outdir, "%02d_s%d_%s.png" % (i, s, tag))
                if os.path.exists(f):
                    ims.append(label(Image.open(f).convert("RGB").resize((384, 384), Image.LANCZOS), "%02d %s %s" % (i, tag, p[:48])))
    grid(ims, 4, out, cell=384)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "poses":
        poses(a[1], styles=tuple(a[2].split(",")) if len(a) > 2 else ("paint",))
    elif a[0] == "people":
        people(a[1], a[2] if len(a) > 2 else "paint")
    elif a[0] == "ladder":
        ladder(a[1])
    elif a[0] == "prompts":
        size = int(a[3]) if len(a) > 3 else 512
        tags = tuple(a[4].split(",")) if len(a) > 4 else ("before", "after")
        seeds = tuple(int(x) for x in a[5].split(",")) if len(a) > 5 else (0,)
        prompts(a[1], a[2], size, seeds, tags)
    elif a[0] == "pairs":
        pairs_sheet(a[1], a[2], a[3], int(a[4]) if len(a) > 4 else 512,
                    tuple(int(x) for x in a[5].split(",")) if len(a) > 5 else (0,))
