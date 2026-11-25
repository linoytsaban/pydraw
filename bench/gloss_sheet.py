"""Before / after contact sheet for the dictionary reader (pydraw.gloss): each word rendered in 3D with the gloss
layer off (left) and on (right), the gloss-derived changes printed under the pair. CPU only, multiprocess.
    python bench/gloss_sheet.py out/wave11_gloss/sheet.png word1 "two words" ... [--res 160] [--jobs 20]
    python bench/gloss_sheet.py out/wave11_gloss/sheet.png --words-file list.txt
Words with a hand taxon of their own are skipped (printed), so the sheet shows only what the dictionary adds."""
import os, sys, textwrap
from multiprocessing import Pool
from PIL import Image, ImageDraw

TMPL = "a photo of a {}"


def _init(on):
    from pydraw import gloss
    gloss.ENABLED[0] = on


def _render(args):
    w, on, res, cell_dir = args
    path = os.path.join(cell_dir, "%s_%s.png" % ("on" if on else "off", w.replace(" ", "_")))
    if os.path.exists(path):
        return path
    from pydraw import gloss
    gloss.ENABLED[0] = on
    from pydraw3d import plot3d
    try:
        im = plot3d(TMPL.format(w), seed=0, res=res)
        im.save(path)
    except Exception as e:
        print("render failed", w, on, e, file=sys.stderr)
        Image.new("RGB", (res, res), (255, 0, 255)).save(path)
    return path


def info(words):
    """(word, family, own_taxon, notes, gloss) for each word, from the gloss-on resolution"""
    from nltk.corpus import wordnet as wn
    from pydraw import CONCEPTS
    from pydraw.understanding import match_noun
    from pydraw3d.families import TAXA
    rows = []
    for w in words:
        toks = w.split()
        hit, ln = match_noun(toks, 0, fallback=True)
        c = CONCEPTS.get(hit[0], {}) if hit and ln == len(toks) else {}
        ov = c.get("open_vocab")
        if not ov:
            rows.append((w, "concept" if c else "none", True, [], ""))
            continue
        syn = ov["synset"]
        own = syn in TAXA or hit[0] in TAXA or w in TAXA
        try:
            d = wn.synset(syn).definition()
        except Exception:
            d = ""
        rows.append((w, ov["family"], own, ov.get("gloss", []), d))
    return rows


def main(argv):
    out = argv[0]
    res = int(argv[argv.index("--res") + 1]) if "--res" in argv else 160
    jobs = int(argv[argv.index("--jobs") + 1]) if "--jobs" in argv else 20
    words = []
    if "--words-file" in argv:
        words = [l.strip() for l in open(argv[argv.index("--words-file") + 1]) if l.strip() and not l.startswith("#")]
    skip = {argv[argv.index(k) + 1] for k in ("--res", "--jobs", "--words-file") if k in argv}
    words += [a for a in argv[1:] if not a.startswith("--") and a not in skip]
    rows = info(words)
    keep = []
    for r in rows:
        if r[2]:
            print("skip (own taxon / hand concept / none):", r[0], r[1])
        else:
            keep.append(r)
    cell_dir = os.path.join(os.path.dirname(out) or ".", "cells")
    os.makedirs(cell_dir, exist_ok=True)
    tasks = [(r[0], on, res, cell_dir) for r in keep for on in (False, True)]
    import multiprocessing as mp
    # spawn + one task per process: no gloss-on caches and no state from an earlier word leak into a render
    with mp.get_context("spawn").Pool(jobs, maxtasksperchild=1) as pool:
        pool.map(_render, tasks, chunksize=1)
    cols, txt_h = 3, 64
    W, H = res * 2 + 8, res + txt_h
    sheet = Image.new("RGB", (W * cols, H * ((len(keep) + cols - 1) // cols)), (255, 255, 255))
    dr = ImageDraw.Draw(sheet)
    for i, (w, fam, own, notes, d) in enumerate(keep):
        x, y = (i % cols) * W, (i // cols) * H
        for j, on in enumerate((False, True)):
            p = os.path.join(cell_dir, "%s_%s.png" % ("on" if on else "off", w.replace(" ", "_")))
            sheet.paste(Image.open(p).convert("RGB").resize((res, res)), (x + j * res, y))
        dr.text((x + 3, y + res + 1), "%s [%s] %s" % (w, fam, "" if notes else "(no gloss change)"), fill=(0, 0, 0))
        short = "; ".join(n.split(" (")[0] for n in notes)
        for k, line in enumerate(textwrap.wrap(short, 52)[:2]):
            dr.text((x + 3, y + res + 13 + 11 * k), line, fill=(30, 90, 30))
        dr.text((x + 3, y + res + 37), d[:52], fill=(110, 110, 110))
        dr.text((x + 3, y + res + 48), d[52:104], fill=(110, 110, 110))
    sheet.save(out)
    n_chg = sum(1 for r in keep if r[3])
    print("sheet:", out, "words:", len(keep), "changed:", n_chg)


if __name__ == "__main__":
    main(sys.argv[1:])
