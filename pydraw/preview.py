"""Dev tool: render one concept in a standard set of prompts and tile them into a sheet.

    python -m pydraw.preview fork out/fork.png            # pixel style
    python -m pydraw.preview fork out/fork.png --smooth
    python -m pydraw.preview fork out/fork.png --prompts "a fork on a table" "three forks"
"""
import sys, argparse
from . import plot, CONCEPTS


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("concept")
    ap.add_argument("out")
    ap.add_argument("--smooth", action="store_true")
    ap.add_argument("--prompts", nargs="*")
    a = ap.parse_args()
    c = a.concept
    if c not in CONCEPTS:
        sys.exit("unknown concept %r; known: %s" % (c, ", ".join(sorted(CONCEPTS))))
    pl = c + ("es" if c.endswith(("s", "sh", "ch", "x")) else "s")
    prompts = a.prompts or ["a photo of a %s" % c, "a photo of a red %s" % c, "a photo of a blue %s" % c,
                            "a photo of three %s" % pl, "a %s at night" % c, "a photo of a dog left of a %s" % c,
                            "a photo of a purple %s and a yellow %s" % (c, "cup" if "cup" in CONCEPTS else "ball"),
                            "a photo of a %s above a %s" % (c, "car")]
    from PIL import Image
    ims = []
    for i, p in enumerate(prompts):
        img = plot(p, seed=i, size=256, style="smooth" if a.smooth else "pixel")
        im = Image.new("RGB", (img.width, img.height))
        im.putdata([px for row in img.pixels for px in row])
        ims.append(im)
        unk = img.scene.get("unknown")
        print("%-55s %s" % (p, ("UNKNOWN: %s" % unk) if unk else ""))
    cols = 4
    rows = (len(ims) + cols - 1) // cols
    sheet = Image.new("RGB", (256 * cols, 256 * rows), (255, 255, 255))
    for i, im in enumerate(ims):
        sheet.paste(im, ((i % cols) * 256, (i // cols) * 256))
    sheet.save(a.out)
    print("wrote", a.out)


if __name__ == "__main__":
    main()
