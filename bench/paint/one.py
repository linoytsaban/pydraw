import sys, pickle, numpy as np
from PIL import Image
from pydraw import gbuf as _g
_g._load_media()
p, G = pickle.load(open(sys.argv[2], "rb"))
A = _g.RENDERERS[sys.argv[3]][0](G, 0, [])
im = Image.fromarray(np.clip(A, 0, 255).astype(np.uint8))
if len(sys.argv) > 4:
    x, y, s = map(int, sys.argv[4].split(","))
    im = im.crop((x, y, x + s, y + s)).resize((512, 512), Image.NEAREST)
im.save(sys.argv[1])
