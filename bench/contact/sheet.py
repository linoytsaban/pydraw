"""Side-by-side sheet: rows = prompts, columns = render dirs. usage: sheet.py OUT.webp SIZE SEED COLW dirA[:label] dirB[:label] ... [-- ids]"""
import os, sys
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))


def main(a):
    out, size, seed, colw = a[0], int(a[1]), int(a[2]), int(a[3])
    rest = a[4:]
    ids = []
    if "--" in rest:
        i = rest.index("--")
        rest, ids = rest[:i], rest[i + 1:]
    cols = [(c.split(":")[0], c.split(":")[1] if ":" in c else os.path.basename(c)) for c in rest]
    P = [l.strip().split("|", 1) for l in open(os.path.join(HERE, os.environ.get("CX_PROMPTS", "prompts.txt"))) if "|" in l]
    P = [p for p in P if not ids or p[0] in ids]
    lab = 18
    sheet = Image.new("RGB", (colw * len(cols), (colw + lab) * len(P) + lab), (255, 255, 255))
    d = ImageDraw.Draw(sheet)
    for j, (_, name) in enumerate(cols):
        d.text((j * colw + 4, 2), name, fill=(200, 0, 0))
    for i, (pid, txt) in enumerate(P):
        y = lab + i * (colw + lab)
        d.text((4, y + 2), "%s %s" % (pid, txt[:110]), fill=(0, 0, 0))
        for j, (dd, _) in enumerate(cols):
            f = os.path.join(dd, "%s_s%d_%d.webp" % (pid, seed, size))
            if os.path.exists(f):
                sheet.paste(Image.open(f).convert("RGB").resize((colw, colw), Image.LANCZOS), (j * colw, y + lab))
    sheet.save(out, quality=85)
    print(out, sheet.size)


if __name__ == "__main__":
    main(sys.argv[1:])
