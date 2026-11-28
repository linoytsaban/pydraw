"""pixel-identity check for canvas changes: md5 of plot() pixels over bench/gbuf_prompts.txt (sequential, one process)."""
import sys, hashlib, json, time
from pydraw import plot
size = int(sys.argv[2]) if len(sys.argv) > 2 else 512
out = {}
t0 = time.time()
for p in open("bench/gbuf_prompts.txt").read().split("\n"):
    if not p.strip():
        continue
    im = plot(p, seed=0, size=size)
    out[p] = hashlib.md5(repr(im.pixels).encode()).hexdigest()
json.dump(out, open(sys.argv[1], "w"), indent=0)
print("done %d in %.1fs" % (len(out), time.time() - t0))
