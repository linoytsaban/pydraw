"""figure sheet: render prompts through pydraw.figure (flat demo or a style module) and tile them with labels.
usage: PYTHONPATH=. python tools/figure_sheet.py OUT.png [--style pixel|anime|ink|paint|auto] [--flat] [--size 256]
       [--overlay] [--prompts file.txt]   (CPU, single process)"""
import sys, argparse, time
import numpy as np
from PIL import Image, ImageDraw

DEFAULT = [
    "portrait of an old woman with curly grey hair, three-quarter view",
    "close-up of a young man with short black hair, front view",
    "head-and-shoulders portrait of a girl with a blonde ponytail",
    "bust of a middle-aged black man with a beard, three-quarter view",
    "portrait of a woman with long red hair and green eyes",
    "portrait of a teenage boy with a brown bob, looking left",
    "headshot of an elderly bald man with glasses",
    "portrait of a young asian woman with a black bun, front view",
    "portrait of a little boy with curly brown hair",
    "half-body portrait of a woman with shoulder-length blonde hair in a blue sweater",
]


def overlay(img, fig):
    im = Image.fromarray(img).convert("RGB")
    d = ImageDraw.Draw(im)
    L = fig.layout
    for k, p in L.pt.items():
        d.ellipse([p[0] - 2, p[1] - 2, p[0] + 2, p[1] + 2], outline=(255, 0, 0))
    for e in L.eyes.values():
        d.line([tuple(q) for q in e["outline"]] + [tuple(e["outline"][0])], fill=(0, 160, 255))
    d.line([tuple(q) for q in L.midline], fill=(0, 200, 0))
    if fig.hair.highlight is not None:
        d.line([tuple(q) for q in fig.hair.highlight], fill=(255, 0, 255))
    d.line([tuple(q) for q in fig.hair.hairline], fill=(255, 140, 0))
    return np.asarray(im)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--style", default="auto")
    ap.add_argument("--flat", action="store_true")
    ap.add_argument("--size", type=int, default=256)
    ap.add_argument("--overlay", action="store_true")
    ap.add_argument("--prompts")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--cols", type=int, default=5)
    a = ap.parse_args()
    from pydraw import figure as FG
    from pydraw.figure import flat
    prompts = DEFAULT if not a.prompts else [l.strip() for l in open(a.prompts) if l.strip() and not l.startswith("#")]
    tiles = []
    for i, p in enumerate(prompts):
        t0 = time.time()
        st = a.style if a.style != "auto" else FG.style_for(p)[0]
        fr = FG.portrait_framing(p) or "portrait"
        if a.flat:
            fig = FG.build_figure(p, st, a.size, a.seed + i, framing=fr)
            img = flat.render(fig, a.size, a.seed + i, [])
        else:
            img, fig = FG.render_figure(p, st, a.size, a.seed + i, fr)
        if a.overlay:
            img = overlay(img, fig)
        dt = time.time() - t0
        im = Image.new("RGB", (a.size, a.size + 30), (245, 245, 245))
        im.paste(Image.fromarray(img), (0, 0))
        d = ImageDraw.Draw(im)
        d.text((3, a.size + 2), p[:48], fill=(0, 0, 0))
        d.text((3, a.size + 15), "%s %s %.1fs yaw%.0f" % (st, fig.person.hair_style, dt, fig.pose.yaw), fill=(90, 90, 90))
        tiles.append(im)
        print("%5.1fs %s | %r" % (dt, p, fig), flush=True)
    c = a.cols
    r = (len(tiles) + c - 1) // c
    W, H = tiles[0].size
    sheet = Image.new("RGB", (W * c, H * r), (255, 255, 255))
    for i, t in enumerate(tiles):
        sheet.paste(t, ((i % c) * W, (i // c) * H))
    sheet.save(a.out)
    print("saved", a.out)


if __name__ == "__main__":
    main()
