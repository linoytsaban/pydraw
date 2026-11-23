import argparse, sys, time
from . import plot

ap = argparse.ArgumentParser(prog="pydraw", description="Text to image with rules only.")
ap.add_argument("text")
ap.add_argument("-o", "--out", default="out.png")
ap.add_argument("-s", "--seed", type=int, default=0)
ap.add_argument("--size", type=int, default=384)
ap.add_argument("-v", "--verbose", action="store_true", help="print every rule that fired")
a = ap.parse_args()
t = time.time()
img = plot(a.text, seed=a.seed, size=a.size)
img.save(a.out)
if a.verbose:
    print("\n".join(img.trace))
print("%s -> %s (%.1fs)" % (a.text, a.out, time.time() - t), file=sys.stderr)
