"""dev: cache G-buffers for an explicit prompt list (argv: outdir, then prompts)"""
import sys, os, pickle, numpy as np
from pydraw import gbuf
out = sys.argv[1]; os.makedirs(out, exist_ok=True)
for i, p in enumerate(sys.argv[2:]):
    f = os.path.join(out, "g%02d.pkl" % i)
    if os.path.exists(f):
        continue
    G0 = gbuf.gbuffer(p, 0, 512)
    G = gbuf.GBuffer({k: v for k, v in G0.items() if isinstance(v, np.ndarray)})
    G.horizon, G.light, G.focus, G.size, G.text = G0.horizon, G0.light, G0.focus, G0.size, G0.text
    pickle.dump((p, G), open(f, "wb"))
