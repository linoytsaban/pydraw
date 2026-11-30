"""Dev helper (gesture lane, wave 16): A|B sheets where each side renders in its OWN process (a second in-process render
of the same prompt is not byte-identical: some parse state leaks between plot() calls, so rig_ab's L|R can differ for
reasons that are not the knob). usage: python bench/gesture_ab.py prompts.txt outprefix "A_env" "B_env" [size] [tile]"""
import os, sys, subprocess, tempfile
from PIL import Image, ImageDraw
pf, outp, ea, eb = sys.argv[1:5]
size = int(sys.argv[5]) if len(sys.argv) > 5 else 384
T = int(sys.argv[6]) if len(sys.argv) > 6 else 256
prompts = [l.strip() for l in open(pf) if l.strip() and not l.startswith("#")]
REN = r'''
import os, sys, time
sys.path.insert(0, os.getcwd())
from PIL import Image
from pydraw import plot
pf, od, size = sys.argv[1], sys.argv[2], int(sys.argv[3])
for i, p in enumerate([l.strip() for l in open(pf) if l.strip() and not l.startswith("#")]):
    t0 = time.time()
    try:
        im = plot(p, seed=0, size=size)
        pim = Image.new("RGB", (im.width, im.height)); pim.putdata([c for row in im.pixels for c in row])
    except Exception:
        import traceback; traceback.print_exc(); pim = Image.new("RGB", (size, size), (255, 0, 255))
    pim.save(os.path.join(od, "%03d.png" % i)); print("%.1fs" % (time.time() - t0), p, flush=True)
'''
dirs = []
for env in (ea, eb):
    d = tempfile.mkdtemp(prefix="gab_", dir=os.environ.get("GAB_TMP", "/tmp/claude-1000"))
    e = dict(os.environ, PYDRAW_EXP=env)
    subprocess.run([sys.executable, "-c", REN, pf, d, str(size)], env=e, check=True)   # one sequential process per side
    dirs.append(d)
per = 4
for si in range(0, len(prompts), per * 2):
    chunk = list(range(si, min(len(prompts), si + per * 2)))
    rows = (len(chunk) + 1) // 2
    sh = Image.new("RGB", (2 * (2 * T + 12), rows * (T + 14)), (255, 255, 255))
    d = ImageDraw.Draw(sh)
    for j, i in enumerate(chunk):
        cx, cy = (j % 2) * (2 * T + 12), (j // 2) * (T + 14)
        for k, dd in enumerate(dirs):
            sh.paste(Image.open(os.path.join(dd, "%03d.png" % i)).resize((T, T), Image.NEAREST), (cx + k * (T + 2), cy + 12))
        d.text((cx + 2, cy), prompts[i][:70], fill=(0, 0, 0))
    sh.save("%s_%d.png" % (outp, si // (per * 2)))
    print("sheet %s_%d.png" % (outp, si // (per * 2)))
for dd in dirs:
    for f in os.listdir(dd):
        os.remove(os.path.join(dd, f))
    os.rmdir(dd)
