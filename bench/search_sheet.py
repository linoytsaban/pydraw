"""Contact sheets for bench/search_ab.py: per prompt, default | searched, with the critic's verdicts underneath.
    PYTHONPATH=. python bench/search_sheet.py [results.json] [--only-changed]"""
import sys, json, textwrap
from PIL import Image, ImageDraw

OUT = "out/wave11_search"
T = 256


def main():
    a = sys.argv[1:]
    path = next((x for x in a if x.endswith(".json")), OUT + "/results.json")
    res = [r for r in json.load(open(path)) if not r.get("fallback")]
    if "--only-changed" in a:
        res = [r for r in res if r["program"]]
    per = 6   # prompts per sheet (rows)
    cols = 2
    for si in range(0, len(res), per * cols):
        chunk = res[si:si + per * cols]
        W, H = cols * (2 * T + 20), per * (T + 70)
        sheet = Image.new("RGB", (W, H), "white")
        d = ImageDraw.Draw(sheet)
        for j, r in enumerate(chunk):
            cx, cy = (j % cols) * (2 * T + 20), (j // cols) * (T + 70)
            tag = "%02d_s%d" % (r["i"], r["seed"])
            for m, sub in enumerate(("base", "search")):
                im = Image.open("%s/%s/%s.png" % (OUT, sub, tag)).resize((T, T))
                sheet.paste(im, (cx + m * T, cy + 14))
            d.text((cx + 2, cy + 1), "%s   [default | search]" % r["prompt"], fill=(0, 0, 0))
            fb = [f for f in r["base_findings"] if f.startswith("!")] or r["base_findings"][:1]
            fs = [f for f in r["best_findings"] if f.startswith("!")] or r["best_findings"][:1]
            for m, (fl, sc, hd) in enumerate(((fb, r["base_score"], r["base_hard"]), (fs, r["best_score"], r["best_hard"]))):
                txt = "score %.2f hard %d: %s" % (sc, hd, "; ".join(fl))
                for li, line in enumerate(textwrap.wrap(txt, 44)[:3]):
                    d.text((cx + m * T + 2, cy + T + 16 + 12 * li), line, fill=(170, 0, 0) if hd else (60, 60, 60))
        sheet.save("%s/sheet_%d.png" % (OUT, si // (per * cols)))
        print("saved %s/sheet_%d.png" % (OUT, si // (per * cols)))


if __name__ == "__main__":
    main()
