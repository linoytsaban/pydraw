"""Dev helper (people lane): draw the rig alone on a plain canvas (no layout, no pixel finish) - poses x ages."""
import os, sys, random
sys.path.insert(0, os.getcwd())
os.environ["PYDRAW_EXP"] = os.environ.get("PYDRAW_EXP", "") + ",prig=1"
from PIL import Image
from pydraw.canvas import Canvas
from pydraw.shading import Light
from pydraw.rig import person_px
from pydraw.concepts.people import SKINS, HAIRS

class Ctx: pass
class Inst: pass

def one(pose, act=None, age="adult", fem=False, f=1, h=200, W=160, H=230, ss=1, extra=None):
    cv = Canvas(W, H, (235, 232, 225), ss=ss)
    cv.cur_id = 1
    ctx = Ctx(); ctx.L = Light((-.5, -.6, .65)); ctx.H = H
    inst = Inst(); inst.x, inst.y, inst.h, inst.w = W / 2, H - 12, h, h * .4
    inst.attrs = {"action": act} if act else {}; inst.k = 0; inst.word = "person"; inst.rel = None; inst.expression = None; inst.color = None
    D = dict(L=ctx.L, x=inst.x, y=inst.y, h=h, f=f, pose=pose, age=age, fem=fem, skin=SKINS[1], hair=HAIRS[2], shirt=(60, 110, 200),
             pants=(55, 80, 135), shoes=(40, 34, 32), style="long" if fem else "short", sleeves=True, eye_c=(70, 45, 30),
             R={}, rng=random.Random(0), base_id=1)
    D.update(extra or {})
    ok = person_px.draw(cv, ctx, inst, D)
    im = Image.new("RGB", (W, H)); im.putdata([tuple(int(max(0, min(255, v))) for v in p) for row in cv.px for p in row])
    return im

if __name__ == "__main__":
    out = sys.argv[1]
    specs = eval(sys.argv[2])
    ims = [one(**s) for s in specs]
    cols = min(6, len(ims))
    sh = Image.new("RGB", (ims[0].width * cols, ims[0].height * ((len(ims) + cols - 1) // cols)), (255, 255, 255))
    for i, im in enumerate(ims):
        sh.paste(im, ((i % cols) * im.width, (i // cols) * im.height))
    sh = sh.resize((sh.width * 2, sh.height * 2), Image.NEAREST)
    sh.save(out)
