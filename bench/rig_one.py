"""Dev helper (people lane): render prompts (one per arg) with PYDRAW_EXP=$ENV at size, save side by side crops."""
import os, sys
from PIL import Image
sys.path.insert(0, os.getcwd())
from pydraw import plot
out, size, envs = sys.argv[1], int(sys.argv[2]), sys.argv[3].split("|")
prompts = sys.argv[4:]
ims = []
for p in prompts:
    for e in envs:
        os.environ["PYDRAW_EXP"] = e
        im = plot(p, seed=0, size=size)
        pim = Image.new("RGB", (im.width, im.height)); pim.putdata([c for row in im.pixels for c in row])
        ims.append(pim)
W = sum(i.width for i in ims[:len(envs)])
sh = Image.new("RGB", (W, ims[0].height * len(prompts)))
for k, im in enumerate(ims):
    sh.paste(im, ((k % len(envs)) * im.width, (k // len(envs)) * im.height))
sh.save(out)
