"""Dev helper (glyphs lane, wave 16): render prompts under PYDRAW_EXP envs A and B (pixel, size 384 = 192 native) and write
sheets of [tile | zoomed face | zoomed near hand] per env, so faces and hands are judged at the size they are drawn.
usage: python bench/glyph_zoom.py prompts.txt outprefix "A_env" ["B_env"] [seed]
Sequential, one process (WAVE16 resource limits). PIL only for the sheet."""
import os, sys, time
from PIL import Image, ImageDraw
sys.path.insert(0, os.getcwd())
import pydraw
from pydraw import plot

pf, outp = sys.argv[1:3]
envs = [e for e in sys.argv[3:5] if not e.isdigit()]
seed = int(sys.argv[-1]) if sys.argv[-1].isdigit() else 0
T, Z = 192, 8           # tile size; zoom factor for crops
CW = 18                 # crop window in native px
prompts = [l.strip() for l in open(pf) if l.strip() and not l.startswith("#")]
_lay = pydraw.layout
CAP = {}


def _layout(*a, **k):
    insts, y0 = _lay(*a, **k)
    CAP["insts"] = insts
    return insts, y0


pydraw.layout = _layout


def crop(im, cx, cy, w=CW):
    x0, y0 = int(cx - w / 2), int(cy - w / 2)
    return im.crop((x0, y0, x0 + w, y0 + w)).resize((w * Z, w * Z), Image.NEAREST)


rows = []
for p in prompts:
    os.environ["PYDRAW_EXP"] = envs[0]
    plot(p, seed=seed, size=384)   # warm-up: the first render of a prompt in a process differs from later ones (a cache)
    row = []
    for env in envs:
        os.environ["PYDRAW_EXP"] = env
        t0 = time.time()
        CAP.clear()
        try:
            r = plot(p, seed=seed, size=384)
            im = Image.new("RGB", (r.width, r.height))
            im.putdata([c for rr in r.pixels for c in rr])
            im = im.resize((T, T), Image.NEAREST)
        except Exception:
            import traceback; traceback.print_exc()
            im = Image.new("RGB", (T, T), (255, 0, 255))
        ppl = [i for i in CAP.get("insts", []) if getattr(i, "head", None)]
        ppl.sort(key=lambda i: -i.head[3])
        fc = hc = Image.new("RGB", (CW * Z, CW * Z), (128, 128, 128))
        info = ""
        if ppl:
            hd = ppl[0].head
            fc = crop(im, hd[0], hd[1] + hd[3] * .2, max(CW, int(hd[3] * 3)) if hd[3] > 12 else CW)
            fc = fc.resize((CW * Z, CW * Z), Image.NEAREST)
            info = "h=%d ry=%.1f" % (ppl[0].h, hd[3])
            hn = getattr(ppl[0], "hand", None)
            if hn:
                hc = crop(im, hn[0], hn[1])
        row.append((im, fc, hc, info))
        print("%.1fs" % (time.time() - t0), env, p, info, flush=True)
    rows.append((p, row))
per = 4
C = CW * Z
for si in range(0, len(rows), per):
    chunk = rows[si:si + per]
    n = len(envs)
    sh = Image.new("RGB", (n * T + 2 * n * (C + 4) + 8, len(chunk) * (max(T, C) + 16)), (255, 255, 255))
    d = ImageDraw.Draw(sh)
    for i, (p, row) in enumerate(chunk):
        y = i * (max(T, C) + 16)
        d.text((2, y), p[:90] + "   " + " | ".join(r[3] for r in row), fill=(0, 0, 0))
        for j, (im, fc, hc, info) in enumerate(row):
            sh.paste(im, (j * (T + 2), y + 14))
            sh.paste(fc, (n * (T + 2) + 6 + j * (C + 4), y + 14))
            sh.paste(hc, (n * (T + 2) + 6 + n * (C + 4) + 6 + j * (C + 4), y + 14))
    fn = "%s_%d.png" % (outp, si // per)
    sh.save(fn)
    print("sheet", fn)
