"""Dev helper (gesture lane, wave 16): pose the rig directly by (verb, act) and draw it alone, A | B over two PYDRAW_EXP
settings, with the line of action (red), the centre of mass plumb line (green) and the support hull (blue ticks).
usage: python bench/gesture_raw.py out.png "A_env" "B_env" "verb:act,verb:act,..." [age] [fem] [overlay]"""
import os, sys
sys.path.insert(0, os.getcwd())
from PIL import Image, ImageDraw
import numpy as np


def one(env, name, act, age="adult", fem=False, f=1, h=200, W=170, H=240, overlay=True):
    os.environ["PYDRAW_EXP"] = env + ",prig=1"
    from pydraw.canvas import Canvas
    from pydraw.shading import Light
    from pydraw.rig import human, person_px
    from pydraw.rig.core import Camera
    from pydraw.concepts.people import SKINS, HAIRS
    cv = Canvas(W, H, (235, 232, 225), ss=1)
    cv.cur_id = 1
    L = Light((-.5, -.6, .65))
    C = human.canon(age, fem, px=h)
    look = dict(skin=SKINS[1], top=(60, 110, 200), bottom=(55, 80, 135), shoes=(40, 34, 32), hair=HAIRS[2],
                style="long" if fem else "short", sleeves=True, fem=fem, px=h)
    from pydraw.rig import knob, check
    if knob("gcheck") and knob("gesture"):
        B, _ = check.refine_human(C, name, act or None, f, {}, look)
    else:
        B = human.solve(C, name, act or None, f, {})
    prims = human.masses(B, look)
    cam = Camera(B.view, f, B.pitch, h, (W / 2, H - 14))
    from pydraw.concepts.people import PARTS
    from pydraw.rig.core import composite
    composite(cv, L, prims, cam, PARTS, SS=2, blend=.06, soft_tags=("head",))
    from pydraw.rig import face as rface
    rface.draw(cv, cam, B, look, expr=None, L=L)
    im = Image.new("RGB", (W, H))
    im.putdata([tuple(int(max(0, min(255, v))) for v in p) for row in cv.px for p in row])
    if overlay and getattr(B, "com", None) is not None:
        d = ImageDraw.Draw(im)
        if B.loa:
            pts = [cam.to_screen(p)[:2] for p in B.loa]
            d.line(pts, fill=(220, 30, 30), width=1)
        c = cam.to_screen(B.com)
        g = cam.to_screen(np.array([B.com[0], 0, B.com[2]]))
        d.line([c[:2], g[:2]], fill=(20, 160, 40), width=1)
        d.ellipse([c[0] - 2, c[1] - 2, c[0] + 2, c[1] + 2], fill=(20, 160, 40))
        for p in B.support:
            q = cam.to_screen(p)
            d.point(q[:2], fill=(30, 60, 220))
    d = ImageDraw.Draw(im)
    d.text((2, 2), "%s:%s" % (name, act or ""), fill=(0, 0, 0))
    return im


if __name__ == "__main__":
    out, ea, eb, specs = sys.argv[1:5]
    age = sys.argv[5] if len(sys.argv) > 5 else "adult"
    fem = len(sys.argv) > 6 and sys.argv[6] == "1"
    ov = not (len(sys.argv) > 7 and sys.argv[7] == "0")
    pairs = [s.split(":") for s in specs.split(",")]
    ims = []
    for nm, ac in pairs:
        a = one(ea, nm, ac, age, fem, overlay=ov)
        b = one(eb, nm, ac, age, fem, overlay=ov)
        pair = Image.new("RGB", (a.width * 2 + 4, a.height), (255, 255, 255))
        pair.paste(a, (0, 0)); pair.paste(b, (a.width + 4, 0))
        ims.append(pair)
    cols = 3
    w, h = ims[0].size
    sh = Image.new("RGB", (cols * (w + 10), ((len(ims) + cols - 1) // cols) * (h + 6)), (255, 255, 255))
    for i, im in enumerate(ims):
        sh.paste(im, ((i % cols) * (w + 10), (i // cols) * (h + 6)))
    sh.save(out)
    print(out, sh.size)
