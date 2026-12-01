"""ink lane sheet: render prompts with pydraw.figure.style_ink and tile them (Pool(2) max, WAVE18 limits)"""
import sys
import time
from multiprocessing import Pool

import numpy as np
from PIL import Image, ImageDraw

from pydraw.figure import style_ink
import os
USE_KIT = os.environ.get("INK_STANDIN", "0") != "1"


def one(a):
    pr, seed = a
    t = time.time()
    img = style_ink.render_prompt(pr, seed, use_kit=USE_KIT)
    st = style_ink.stats(style_ink.draw.last)
    return img, time.time() - t, st


def sheet(prompts, out, seed=0, cols=4, scale=0.5):
    with Pool(2) as pool:
        res = pool.map(one, [(p, seed + i) for i, p in enumerate(prompts)])
    h, w = res[0][0].shape[:2]
    tw, th = int(w * scale), int(h * scale)
    rows = (len(res) + cols - 1) // cols
    S = Image.new("RGB", (cols * tw, rows * (th + 30)), (255, 255, 255))
    d = ImageDraw.Draw(S)
    for k, ((img, dt, st), pr) in enumerate(zip(res, prompts)):
        x, y = (k % cols) * tw, (k // cols) * (th + 30)
        S.paste(Image.fromarray(img).resize((tw, th), Image.LANCZOS), (x, y + 30))
        words = pr.replace("a pen and ink portrait of ", "").replace("portrait of ", "")
        d.text((x + 4, y + 2), words[:52], fill=(0, 0, 0))
        d.text((x + 4, y + 15), words[52:100] + "  %.1fs" % dt, fill=(0, 0, 0))
        print("%-90s face %.3f paper %.2f hair %.3f lit/shd %.2f" % (pr[:90], st["ink_face"], st["paper_face"], st["ink_hair"], st["lit_shadow"]))
    S.save(out)
    for (img, _, _), k in zip(res, range(len(res))):
        Image.fromarray(img).save(out.replace(".png", "_%02d.png" % k))
    print("saved", out)


if __name__ == "__main__":
    prompts = [l.strip() for l in open(sys.argv[1]) if l.strip() and not l.startswith("#")]
    sheet(prompts, sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 0)
