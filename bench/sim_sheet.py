"""Before / after sheet for render_list.py folders: one row per prompt, columns before-px, after-px, before-3d, after-3d.
    python bench/sim_sheet.py out/before out/after out/sheet.png [--res 256] [--only 0,3,5] [--title "..."]"""
import json, os, sys
from PIL import Image, ImageDraw


def main(a):
    b, f, out = a[0], a[1], a[2]
    res = int(a[a.index("--res") + 1]) if "--res" in a else 256
    idx = json.load(open(os.path.join(f, "index.json")))
    if "--only" in a:
        keep = {int(x) for x in a[a.index("--only") + 1].split(",")}
        idx = [r for r in idx if r["k"] in keep]
    cols = [(b, "px", "before pixel"), (f, "px", "after pixel"), (b, "3d", "before 3D"), (f, "3d", "after 3D")]
    lab = 18
    W, H = 4 * res + 3 * 4, len(idx) * (res + lab) + 20
    sh = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(sh)
    for j, (_, _, t) in enumerate(cols):
        d.text((j * (res + 4) + 4, 4), t.upper(), fill=(150, 40, 40) if "before" in t else (30, 110, 30))
    for i, r in enumerate(idx):
        y = 20 + i * (res + lab)
        d.text((4, y + 2), "%d. %s   (3D %.1fs)" % (r["k"], r["prompt"], r.get("t3", 0)), fill=(0, 0, 0))
        for j, (src, kind, _) in enumerate(cols):
            p = os.path.join(src, "%03d_%s.png" % (r["k"], kind))
            if os.path.exists(p):
                sh.paste(Image.open(p).convert("RGB").resize((res, res), Image.LANCZOS), (j * (res + 4), y + lab))
    sh.save(out)


if __name__ == "__main__":
    main(sys.argv[1:])
