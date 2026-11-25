"""Before/after sheets for the visual-rhetoric layer (pydraw/mood.py). CPU only.
    PYTHONPATH=. python bench/mood_sheet.py [--px] [--3d] [--out out/wave12_mood] [--prompts file]
Renders each prompt with PYDRAW_MOOD=0 (before) and with the mood layer (after), same seed, and writes
sheet_px.png / sheet_3d.png: one row per prompt: before | after, the mood words and what they did."""
import os, sys, json
from multiprocessing import Pool

PROMPTS = [
    "a lonely lighthouse",
    "a cozy cabin in the snow",
    "an eerie abandoned house",
    "a majestic eagle",
    "a peaceful morning by the lake",
    "a chaotic kitchen",
    "a tiny mouse in a huge library",
    "a triumphant knight",
    "a sad robot in the rain",
    "a mysterious old tree",
    "a romantic bench in the park",
    "a gloomy castle",
    "a cheerful red bicycle",
    "a dreamy hot air balloon",
    "a lonely dog on the beach",
    "a menacing wolf",
    "a nostalgic old car on a street",
    "a bustling street",
    "a serene swan on a pond",
    "a frightened rabbit",
    "a heroic horse at noon",
    "an ancient stone bridge",
    "a festive house",
    "an apocalyptic city street",
    "a whimsical teapot",
    "a very spooky castle",
    "a cozy and lonely cottage",
    "a not scary clown",
]


def job(a):
    prompt, mode, on, out, seed = a
    os.environ["PYDRAW_MOOD"] = "1" if on else "0"
    import time
    t0 = time.time()
    if mode == "px":
        from pydraw import plot
        im = plot(prompt, seed=seed)
        tr = im.trace
        from PIL import Image
        pil = Image.new("RGB", (im.width, im.height))
        pil.putdata([tuple(int(c) for c in p) for row in im.pixels for p in row])
    else:
        from pydraw3d import plot3d
        pil, tr = plot3d(prompt, seed=seed, return_trace=True)
    fn = os.path.join(out, "%s_%s_%s.png" % (mode, "on" if on else "off", prompt.replace(" ", "_")[:60]))
    pil.save(fn)
    mood = [t for t in tr if t.startswith("mood: ") and not t.startswith("mood: grade")]
    fb = any("pixel renderer" in t for t in tr)
    return prompt, mode, on, fn, mood, round(time.time() - t0, 1), fb


def sheet(rows, mode, out):
    from PIL import Image, ImageDraw
    T, TW = 256, 330
    W = 2 * T + TW
    S = Image.new("RGB", (W * 2, T * ((len(rows) + 1) // 2)), (24, 24, 28))
    d = ImageDraw.Draw(S)
    for i, (p, off, on, mood, fb) in enumerate(rows):
        X, Y = (i % 2) * W, (i // 2) * T
        S.paste(Image.open(off).resize((T, T)), (X, Y))
        S.paste(Image.open(on).resize((T, T)), (X + T, Y))
        d.text((X + 2 * T + 6, Y + 6), p, fill=(255, 255, 255))
        y = Y + 24
        txt = " | ".join(m[6:] for m in mood) + ("  [3D fell back to pixel]" if fb else "")
        import textwrap
        for line in textwrap.wrap(txt, 52)[:14]:
            d.text((X + 2 * T + 6, y), line, fill=(200, 200, 160))
            y += 14
        d.text((X + 4, Y + 4), "before", fill=(255, 255, 0))
        d.text((X + T + 4, Y + 4), "after", fill=(255, 255, 0))
    fn = os.path.join(out, "sheet_%s.png" % mode)
    S.save(fn)
    return fn


if __name__ == "__main__":
    out = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else "out/wave12_mood"
    prompts = PROMPTS
    if "--prompts" in sys.argv:
        prompts = [l.strip() for l in open(sys.argv[sys.argv.index("--prompts") + 1]) if l.strip() and not l.startswith("#")]
    modes = [m for m in ("px", "3d") if "--" + m in sys.argv] or ["px", "3d"]
    os.makedirs(out, exist_ok=True)
    jobs = [(p, m, on, out, 0) for m in modes for p in prompts for on in (False, True)]
    with Pool(int(os.environ.get("NPROC", 12))) as pool:
        res = pool.map(job, jobs, chunksize=1)
    log = {}
    for m in modes:
        rows = []
        for p in prompts:
            r_off = [r for r in res if r[0] == p and r[1] == m and not r[2]][0]
            r_on = [r for r in res if r[0] == p and r[1] == m and r[2]][0]
            rows.append((p, r_off[3], r_on[3], r_on[4], r_on[6]))
            log.setdefault(m, {})[p] = dict(mood=r_on[4], t_off=r_off[5], t_on=r_on[5], fallback=r_on[6])
        print(sheet(rows, m, out))
    json.dump(log, open(os.path.join(out, "sheet_log.json"), "w"), indent=1)
