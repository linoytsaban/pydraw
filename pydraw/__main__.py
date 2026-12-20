import argparse
import sys
import time
from . import plot

ap = argparse.ArgumentParser(prog="pydraw", description="Text to image with rules only.")
ap.add_argument("text")
ap.add_argument("-o", "--out", default="out.png")
ap.add_argument("-s", "--seed", type=int, default=0)
ap.add_argument("--size", type=int, default=384)
studio = ap.add_mutually_exclusive_group()
studio.add_argument("--studio", action="store_true", help="use Studio for scenes or a single adult portrait")
studio.add_argument("--studio-hq", action="store_true", help="Studio with four camera samples per pixel")
ap.add_argument("-v", "--verbose", action="store_true", help="print every rule that fired")
a = ap.parse_args()
t = time.time()
style = "studio-hq" if a.studio_hq else "studio" if a.studio else "pixel"
img = plot(a.text, seed=a.seed, size=a.size, style=style)
img.save(a.out)
if a.verbose:
    print("\n".join(img.trace))
    if "studio_scene" in img.scene:
        from .studio_scenes import recipe_code

        print("\n" + recipe_code(img.scene["studio_scene"]["recipe"]))
    if "studio" in img.scene:
        from .figure.studio import recipe_code

        print("\n" + recipe_code(img.scene["studio"]["recipe"]))
print("%s -> %s (%.1fs)" % (a.text, a.out, time.time() - t), file=sys.stderr)
