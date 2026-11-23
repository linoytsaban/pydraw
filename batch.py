"""Render many prompts at once into a folder + an HTML contact sheet.
    python batch.py prompts.txt out/mybatch [--seeds 2] [--style pixel]"""
import sys, os, argparse, html, base64
from multiprocessing import Pool


def job(a):
    i, s, p, out, style = a
    from pydraw import plot
    img = plot(p, seed=s, style=style)
    path = os.path.join(out, "%03d_s%d.png" % (i, s))
    img.save(path)
    return i, s, p, path, img.scene.get("unknown", []), img.scene["place"]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("prompts")
    ap.add_argument("out")
    ap.add_argument("--seeds", type=int, default=1)
    ap.add_argument("--style", default="pixel")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    prompts = [l.strip() for l in open(a.prompts) if l.strip() and not l.startswith("#")]
    jobs = [(i, s, p, a.out, a.style) for i, p in enumerate(prompts) for s in range(a.seeds)]
    with Pool(min(22, len(jobs))) as pool:
        res = pool.map(job, jobs)
    cells = []
    for i, s, p, path, unk, place in res:
        cells.append('<figure><img src="%s"><figcaption>%s<br><small>seed %d · %s%s</small></figcaption></figure>' % (
            os.path.basename(path), html.escape(p), s, place, (" · unknown: " + ", ".join(unk)) if unk else ""))
    open(os.path.join(a.out, "index.html"), "w").write(
        "<style>body{font:14px sans-serif;background:#111;color:#ddd}div{display:grid;grid-template-columns:repeat(auto-fill,minmax(256px,1fr));gap:12px}"
        "img{width:100%%;image-rendering:pixelated}figure{margin:0}</style><div>%s</div>" % "".join(cells))
    print("wrote", len(res), "images +", os.path.join(a.out, "index.html"))
