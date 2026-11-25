"""wave 11 natural-image statistics A/B: render my prompt set with the natural stage off/on, time it, contact sheets.
    python bench/natural_ab.py render NAME "k=v,..."   -> out/wave11_natural/NAME/*.png + times.json
    python bench/natural_ab.py sheet A B [--crop]      -> out/wave11_natural/sheet_A_vs_B_*.png"""
import sys, os, json, time
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "out", "wave11_natural")
sys.path.insert(0, ROOT)
PROMPTS = [
    # outdoor
    "a photo of a tree in a field", "two horses in a field", "a house next to a tree", "a pine tree in the snow",
    "a boat on a lake", "a dog on the beach",
    # tabletop
    "three apples on a table", "a cup and a book on a table", "a banana and an orange on a table", "a vase on a table",
    # animals
    "a brown dog in a park", "a zebra in the savanna", "an elephant in the desert", "a sheep on a farm", "a cat on a sofa",
    # street
    "a red car on a street", "a bus on a city street", "a bicycle on a street", "a fire hydrant on a street",
    # close-up
    "a close-up photo of a teddy bear", "a close-up photo of an orange", "a close-up photo of a rock",
    "a photo of a dog at night on a street", "a cow at sunset",
]


def _job(a):
    i, d, exp = a
    os.environ["PYDRAW3D_EXP"] = exp
    import io, contextlib
    with contextlib.redirect_stderr(io.StringIO()):
        from pydraw3d import plot3d
    t = time.time()
    im = plot3d(PROMPTS[i], seed=0)
    dt = time.time() - t
    im.save(os.path.join(d, "%02d.png" % i))
    tr = im.info.get("trace", [])
    return i, dt, any("pixel renderer" in x for x in tr)


def _pair(a):
    i, da, db = a
    out = []
    for d, exp in ((da, "nat=0"), (db, "nat=1")):
        out.append(_job((i, d, exp))[1])
    return i, out


def pair(a, b):
    """fair timing: each worker renders the same prompt off then on back to back (same load, both processes warm
    after the first prompt; the first prompt per worker includes the one-off tile synthesis)"""
    os.environ.setdefault("OMP_NUM_THREADS", "2")
    os.environ.setdefault("OPENBLAS_NUM_THREADS", "2")
    from multiprocessing import Pool
    for nm in (a, b):
        os.makedirs(os.path.join(OUT, nm), exist_ok=True)
    with Pool(8) as p:
        res = p.map(_pair, [(i, os.path.join(OUT, a), os.path.join(OUT, b)) for i in range(len(PROMPTS))], chunksize=1)
    ta = sum(r[1][0] for r in res) / len(res)
    tb = sum(r[1][1] for r in res) / len(res)
    json.dump({PROMPTS[i]: t for i, t in res}, open(os.path.join(OUT, "times_%s_%s.json" % (a, b)), "w"), indent=1)
    print("%s mean %.2fs   %s mean %.2fs   ratio %.2f" % (a, ta, b, tb, tb / ta))


def render(name, exp):
    os.environ.setdefault("OMP_NUM_THREADS", "2")   # same thread budget per worker for fair timings
    os.environ.setdefault("OPENBLAS_NUM_THREADS", "2")
    from multiprocessing import Pool
    d = os.path.join(OUT, name)
    os.makedirs(d, exist_ok=True)
    with Pool(12) as p:
        res = p.map(_job, [(i, d, exp) for i in range(len(PROMPTS))], chunksize=1)
    json.dump({PROMPTS[i]: [dt, pix] for i, dt, pix in res}, open(os.path.join(d, "times.json"), "w"), indent=1)
    ts = [dt for _, dt, _ in res]
    print(name, "mean %.2fs" % (sum(ts) / len(ts)), "pixel fallbacks:", [PROMPTS[i] for i, _, p in res if p])


def sheet(a, b, crop=False):
    from PIL import Image, ImageDraw
    n = len(PROMPTS)
    per = 8
    for k in range(0, n, per):
        idx = list(range(k, min(n, k + per)))
        W = 384
        sh = Image.new("RGB", (2 * W + 10, len(idx) * (W + 22)), (255, 255, 255))
        dr = ImageDraw.Draw(sh)
        for r, i in enumerate(idx):
            for c, nm in enumerate((a, b)):
                im = Image.open(os.path.join(OUT, nm, "%02d.png" % i))
                if crop:   # 1:1 crop around the centre to see grain / texture
                    w, h = im.size
                    im = im.crop((w // 2 - W // 2, h // 2 - W // 2, w // 2 + W // 2, h // 2 + W // 2))
                else:
                    im = im.resize((W, W), Image.LANCZOS)
                sh.paste(im, (c * (W + 10), r * (W + 22) + 20))
            dr.text((4, r * (W + 22) + 4), "%s   [left: %s | right: %s]" % (PROMPTS[i], a, b), fill=(0, 0, 0))
        fn = os.path.join(OUT, "sheet_%s_vs_%s%s_%d.png" % (a, b, "_crop" if crop else "", k // per))
        sh.save(fn)
        print(fn)


if __name__ == "__main__":
    if sys.argv[1] == "pair":
        pair(sys.argv[2], sys.argv[3])
    elif sys.argv[1] == "render":
        render(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else "")
    else:
        sheet(sys.argv[2], sys.argv[3], crop="--crop" in sys.argv)
