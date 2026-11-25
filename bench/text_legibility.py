"""Legibility bench for writing in pictures (pydraw/typography).

    PYTHONPATH=. python bench/text_legibility.py [prompts.txt] --out out/wave12_text/bench [--no3d] [-j 8]

For every prompt: render (pixel renderer and 3D), render again with PYDRAW_TEXT=0 (same picture without its
writing), read the writing back with pydraw/typography/read.py and score it against the prompt's text.
Writes results.json, a table, and contact sheets whose captions are typeset with our own pixel font."""
import json, os, sys, time
import numpy as np
from multiprocessing import Pool

DEFAULT = os.path.join(os.path.dirname(__file__), "text_prompts.txt")


def _pixel(p, on):
    os.environ["PYDRAW_TEXT"] = "1" if on else "0"
    from pydraw import plot
    a = plot(p)
    return np.array(a.pixels, float).clip(0, 255), a.scene, a.trace


def _3d(p, on):
    os.environ["PYDRAW_TEXT"] = "1" if on else "0"
    from pydraw3d import plot3d
    im, tr = plot3d(p, return_trace=True)
    return np.array(im, float), tr


def job(args):
    p, do3d = args
    from pydraw.typography.read import read_pair, accuracy
    out = {"prompt": p}
    t = time.time()
    A, scene, tr = _pixel(p, True)
    B, _, _ = _pixel(p, False)
    texts = scene.get("texts") or []
    if not texts:
        out["error"] = "no writing parsed"
        return out, A.astype(np.uint8), None
    spec = texts[0]
    truth = spec["text"].upper() if spec.get("case") == "upper" else spec["text"]
    out["truth"], out["kind"], out["material"], out["face"] = truth, spec.get("kind"), spec.get("material"), spec.get("face")
    note = " ".join(x for x in tr if "wrote" in x)
    pf = note.split("pixel font ")[1].split(",")[0] if "pixel font" in note else None
    out["pixel_font"] = pf
    r = read_pair(A, B, face=spec.get("face"), pixel_font=pf)
    out["pixel"] = {"read_diff": r["diff"], "read_image": r["image"], "acc_diff": accuracy(r["diff"], truth),
                    "acc_image": accuracy(r["image"], truth), "acc_diff_ci": accuracy(r["diff"], truth, False),
                    "acc_image_ci": accuracy(r["image"], truth, False), "secs": time.time() - t}
    im3 = None
    if do3d:
        t = time.time()
        A3, tr3 = _3d(p, True)
        B3, _ = _3d(p, False)
        fb = any("pixel renderer" in x for x in tr3)
        r3 = read_pair(A3, B3, face=spec.get("face"))
        out["3d"] = {"read_diff": r3["diff"], "read_image": r3["image"], "acc_diff": accuracy(r3["diff"], truth),
                     "acc_image": accuracy(r3["image"], truth), "acc_diff_ci": accuracy(r3["diff"], truth, False),
                     "acc_image_ci": accuracy(r3["image"], truth, False), "pixel_fallback": fb, "secs": time.time() - t}
        im3 = A3.astype(np.uint8)
    return out, A.astype(np.uint8), im3


def caption(img, lines, font="small", k=2, bg=(250, 250, 246)):
    """typeset caption lines under an image with our own pixel font"""
    from pydraw.typography.fonts import PIXEL_FONTS
    f = PIXEL_FONTS[font]
    lh = (f.rows + 2) * k
    H = lh * len(lines) + 2 * k
    strip = np.zeros((H, img.shape[1], 3), np.uint8) + np.array(bg, np.uint8)
    for li, (s, col) in enumerate(lines):
        x, y = 2 * k, k + li * lh
        for ch in s:
            g = f.glyph(ch)
            if g is None:
                x += (f.space + f.tracking) * k
                continue
            for gy, row in enumerate(g):
                for gx, b in enumerate(row):
                    if b:
                        yy, xx = y + gy * k, x + gx * k
                        if xx + k <= strip.shape[1] and yy + k <= strip.shape[0]:
                            strip[yy:yy + k, xx:xx + k] = col
            x += (len(g[0]) + f.tracking) * k
    return np.vstack([img, strip])


def sheet(tiles, path, n=4):
    from PIL import Image
    h = max(t.shape[0] for t in tiles)
    w = tiles[0].shape[1]
    S = np.full((((len(tiles) + n - 1) // n) * (h + 6), n * (w + 6), 3), 255, np.uint8)
    for i, t in enumerate(tiles):
        y, x = (i // n) * (h + 6), (i % n) * (w + 6)
        S[y:y + t.shape[0], x:x + t.shape[1]] = t
    Image.fromarray(S).save(path)


def good(v):
    return (30, 120, 50) if v >= .9 else ((170, 120, 20) if v >= .5 else (170, 30, 30))


def tile(img, o, key):
    from PIL import Image
    sm = np.array(Image.fromarray(img).resize((320, 320), Image.LANCZOS))
    r = o[key]
    return caption(sm, [(o["prompt"][:46], (20, 20, 24)),
                        ("read: " + r["read_image"].replace("\n", " / ")[:38], good(r["acc_image"])),
                        ("image %.0f%%  shape %.0f%%" % (100 * r["acc_image"], 100 * r["acc_diff"]), good(r["acc_image"]))])


def main():
    args = sys.argv[1:]
    out_dir = args[args.index("--out") + 1] if "--out" in args else "out/wave12_text/bench"
    jn = int(args[args.index("-j") + 1]) if "-j" in args else 6
    do3d = "--no3d" not in args
    files = [a for a in args if a.endswith(".txt")]
    P = [l.strip() for l in open(files[0] if files else DEFAULT) if l.strip() and not l.startswith("#")]
    os.makedirs(out_dir, exist_ok=True)
    with Pool(jn) as pool:
        res = pool.map(job, [(p, do3d) for p in P])
    rows, t2, t3 = [], [], []
    for (o, a, a3) in res:
        rows.append(o)
        if "error" in o:
            continue
        t2.append(tile(a, o, "pixel"))
        if a3 is not None:
            t3.append(tile(a3, o, "3d"))
    if t2:
        sheet(t2, os.path.join(out_dir, "sheet_pixel.png"))
    if t3:
        sheet(t3, os.path.join(out_dir, "sheet_3d.png"))
    json.dump(rows, open(os.path.join(out_dir, "results.json"), "w"), indent=1)
    ok = [r for r in rows if "error" not in r]
    for key in ("pixel", "3d"):
        rr = [r[key] for r in ok if key in r]
        if not rr:
            continue
        print("%-6s n=%d  chars correct: image %.1f%% (case-insens %.1f%%)  shape %.1f%% (ci %.1f%%)  exact image %d/%d" % (
            key, len(rr), 100 * np.mean([x["acc_image"] for x in rr]), 100 * np.mean([x["acc_image_ci"] for x in rr]),
            100 * np.mean([x["acc_diff"] for x in rr]), 100 * np.mean([x["acc_diff_ci"] for x in rr]),
            sum(x["acc_image"] >= 1 for x in rr), len(rr)))
    for r in rows:
        if "error" in r:
            print("ERR", r["prompt"])
            continue
        print("%-58s px %3.0f/%3.0f  3d %s  | %r -> %r / %r" % (
            r["prompt"][:58], 100 * r["pixel"]["acc_image"], 100 * r["pixel"]["acc_diff"],
            ("%3.0f/%3.0f" % (100 * r["3d"]["acc_image"], 100 * r["3d"]["acc_diff"])) if "3d" in r else "  -    ",
            r["truth"], r["pixel"]["read_image"], r["3d"]["read_image"] if "3d" in r else ""))


if __name__ == "__main__":
    main()
