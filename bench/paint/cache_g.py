"""dev: build + cache interim G-buffers for the paint lane's own prompt set (not critic7's frozen prompts)"""
import sys, os, time, pickle
from pydraw import gbuf
import numpy as np
PROMPTS = ["a red fox in a snowy forest", "a lighthouse on a cliff by the sea at sunset", "a girl reading a book under a tree",
           "a cottage with a flower garden in spring", "a sailboat on a calm lake in the morning", "two horses in a meadow",
           "a city street at night with lamps", "an old man fishing from a wooden dock", "a mountain village in autumn",
           "a dog sitting by a red barn", "a castle on a hill under a stormy sky", "a woman with an umbrella in the rain"]
out = sys.argv[1]
suf = sys.argv[2] if len(sys.argv) > 2 else ""
os.makedirs(out, exist_ok=True)
for i, p in enumerate(PROMPTS):
    f = os.path.join(out, "g%02d.pkl" % i)
    if os.path.exists(f):
        continue
    t = time.time()
    G0 = gbuf.gbuffer(p + suf, 0, 512)
    G = gbuf.GBuffer({k: v for k, v in G0.items() if isinstance(v, np.ndarray)})
    G.horizon, G.light, G.focus, G.size, G.text = G0.horizon, G0.light, G0.focus, G0.size, G0.text
    G.objects = {k: {a: b for a, b in v.items() if a != "inst"} for k, v in G0.objects.items()}
    pickle.dump((p + suf, G), open(f, "wb"))
    print(i, p, "%.1fs" % (time.time() - t), flush=True)
