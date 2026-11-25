"""Contact sheet for open-vocabulary nouns: each word alone, 3D render (left) + pixel sprite render (right),
with the family / WordNet path printed under it.
    python -m pydraw3d.famview out/fam_x/sheet.png wombat amphora "fire truck" ... [--res 192] [--prompt "a photo of a {}"]
CPU only."""
import sys
from PIL import Image, ImageDraw


def main(argv):
    out = argv[0]
    words = [a for a in argv[1:] if not a.startswith("--")]
    res = int(argv[argv.index("--res") + 1]) if "--res" in argv else 192
    tmpl = argv[argv.index("--prompt") + 1] if "--prompt" in argv else "a photo of a {}"
    words = [w for w in words if w != str(res) and w != tmpl]
    from pydraw import plot, CONCEPTS
    from pydraw3d import plot3d
    cell = res
    sheet = Image.new("RGB", (cell * 2 * 3, (cell + 28) * ((len(words) + 2) // 3)), (255, 255, 255))
    dr = ImageDraw.Draw(sheet)
    for i, w in enumerate(words):
        p = tmpl.format(w)
        im3, tr = plot3d(p, seed=0, res=res, return_trace=True)
        im2 = plot(p, seed=0)
        a = Image.new("RGB", (im2.width, im2.height))
        a.putdata([px for row in im2.pixels for px in row])
        x, y = (i % 3) * cell * 2, (i // 3) * (cell + 28)
        sheet.paste(im3.resize((cell, cell)), (x, y))
        sheet.paste(a.resize((cell, cell)), (x + cell, y))
        ents = [e["concept"] for e in im2.scene["entities"]] if hasattr(im2, "scene") and im2.scene else []
        info = []
        for c in ents:
            ov = CONCEPTS.get(c, {}).get("open_vocab")
            info.append("%s:%s" % (c, ov["family"] if ov else "concept"))
        dr.text((x + 3, y + cell + 2), (w + " -> " + ", ".join(info))[:60], fill=(0, 0, 0))
        if ents:
            ov = CONCEPTS.get(ents[0], {}).get("open_vocab")
            if ov:
                dr.text((x + 3, y + cell + 14), " > ".join(n.split(".")[0] for n in ov["path"][-4:])[:60], fill=(90, 90, 90))
        print(w, info, flush=True)
    sheet.save(out)


if __name__ == "__main__":
    main(sys.argv[1:])
