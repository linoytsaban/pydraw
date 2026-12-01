"""critic5 QUALITY set tool (wave 13). Frozen prompts: bench/quality48.txt; rubric: bench/quality48_rubric.txt.

Render a tree (sequential by default, <= 2 workers, tiles 192 px):
  PYTHONPATH=<tree> python bench/quality48.py render TAG [--style pixel|3d] [--sel 0,3,7|3d] [--prompts F] [--seed N] [--np 2]
Contact sheets of 12 (4x3) from a tag:     python bench/quality48.py sheet TAG [--sel ...] [--prompts F]
A|B pair sheets (changed-only with --diff): python bench/quality48.py pair A B OUT [--diff] [--sel ...] [--prompts F]
Score table from bench/quality48_scores.csv: python bench/quality48.py score [--rev REV]
Wave 15 (critic7): --set anatomy | --set illus switches; wave 16 (critic8) adds --set hero | --set illusx;
wave 17 (critic9) adds --set human (HUMAN32) and --set people (HERO_PEOPLE12); prompts/scores/tile size (see SETS below).
Outputs go to $Q48_OUT (default /home/ubuntu/pydraw/out/wave14_critic6)/<tag>/NN.png and .../sheet_<tag>_<k>.png.
Pixel renders at size 384 (internal 192) and keeps the native pixel grid (nearest 2x down); 3D renders at res 192.
"""
import os, sys, time, csv
import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get("Q48_OUT", "/home/ubuntu/pydraw/out/wave14_critic6")
PROMPTS = os.path.join(HERE, "quality48.txt")
SCORES = os.path.join(HERE, "quality48_scores.csv")
SEL3D = [3, 7, 12, 14, 15, 22, 28, 30, 34, 37, 42, 44]   # the 12 prompts also scored in 3D (wave 13)
# critic6 (wave 14): 12 more 3D tiles so a 3D lane can see change; frozen at 2ab3a5b before anyone tuned. --sel 3d24 = both.
SEL3D_EXT = [0, 1, 6, 8, 11, 16, 17, 19, 21, 26, 29, 47]
DIMS = ["form", "light", "comp", "fig", "mat", "pal", "keep", "craft"]   # craft added wave 14 (critic6)
T = 192
# critic7 (wave 15): two more frozen sets, picked with --set (frozen at 292b17d = d4ee5d8 code, before anyone tuned).
#   --set anatomy: bench/anatomy24.txt (people + animals doing verbs), pixel default, 192 px tiles, scores bench/anatomy24_scores.csv
#   --set illus:   bench/illus96.txt = 16 QUALITY48 prompts (ILLUS_SEL) x 6 media (ILLUS_MED, row-major), rendered at 512 and
#                  downsampled to 256 px tiles (LANCZOS), scores bench/illus_scores.csv; sheets are prompt rows x medium columns.
ILLUS_SEL = [0, 1, 7, 9, 12, 14, 15, 16, 22, 28, 29, 34, 37, 40, 42, 44]
ILLUS_MED = ["watercolor painting", "ink and wash illustration", "oil painting", "flat vector illustration", "pencil drawing",
             "linocut print"]
SETS = {"anatomy": dict(prompts="anatomy24.txt", scores="anatomy24_scores.csv", T=192,
                        dims=["prop", "pose", "constr", "silh", "extr", "keep"]),
        "illus": dict(prompts="illus96.txt", scores="illus_scores.csv", T=256, dims=["medium", "read", "craft", "keep"]),
        # critic8 (wave 16), frozen at 313f83e (ea30a53 = same code) before any wave-16 lane tuned:
        #   --set hero:   bench/hero16.txt, people + animals at hero size (portraits, named emotions, hands using things,
        #                 child / toddler / elderly / heavyset, animal head close-ups, bird landing); pixel, 192 px tiles
        #   --set illusx: bench/illusx96.txt = the same 16 ILLUS prompts x 6 more media (ILLUSX_MED); same rubric as illus
        "hero": dict(prompts="hero16.txt", scores="hero16_scores.csv", T=192,
                     dims=["face", "hands", "mass", "pose", "keep"]),
        "illusx": dict(prompts="illusx96.txt", scores="illusx_scores.csv", T=256, dims=["medium", "read", "craft", "keep"]),
        # critic9 (wave 17), frozen at f4922c6 (= e4e498b code) before any wave-17 lane tuned:
        #   --set human: bench/human32.txt = 8 hands-using-things, 8 named emotions / ages, 8 postures, 8 figure-style words;
        #                pixel default (the style words pick their own medium), 192 px tiles. The held-out FRESH16 is private
        #                (out/night/critic9_private/, rendered with --prompts there and Q48_OUT pointing there; lanes never read it).
        "human": dict(prompts="human32.txt", scores="human32_scores.csv", T=192,
                      dims=["read", "face", "hands", "pose", "fstyle", "keep"]),
        # critic9 (wave 17 revised, the atelier), frozen at ead1b6f before any part lane coded:
        #   --set people: bench/hero_people12.txt = 12 BIG neutral people (5 portraits incl. profile / child / elderly, 2 hand
        #                 close-ups, 2 half-body, 3 standing full body). Rendered pixel AND --style 3d, 256 px tiles (512 render)
        #                 so the parts are visible. Dims: head (skull, jaw, neck, hair), feat (eye/nose/mouth/ear), hand, body
        #                 (torso, limbs, cloth), light (skin + form light), person (looks like a person drawn by someone who
        #                 learned to draw), keep. '-' where the part is not in frame.
        "people": dict(prompts="hero_people12.txt", scores="hero_people12_scores.csv", T=256,
                       dims=["head", "feat", "hand", "body", "light", "person", "keep"])}
ILLUSX_MED = ["pen and ink drawing", "comic book illustration", "manga illustration", "sumi-e ink painting", "gouache painting",
              "charcoal drawing"]
SET = sys.argv[sys.argv.index("--set") + 1] if "--set" in sys.argv else None
if SET:
    PROMPTS = os.path.join(HERE, SETS[SET]["prompts"]); SCORES = os.path.join(HERE, SETS[SET]["scores"])
    T = SETS[SET]["T"]; DIMS = SETS[SET]["dims"]
MEDIA_SET = SET in ("illus", "illusx")
if SET == "illusx":
    ILLUS_MED = ILLUSX_MED


def _arg(name, default=None):
    a = sys.argv
    return a[a.index(name) + 1] if name in a else default


def _prompts():
    return [l.strip() for l in open(_arg("--prompts", PROMPTS)) if l.strip()]


def _sel(n):
    s = _arg("--sel")
    if s == "3d":
        return SEL3D
    if s == "3d24":
        return sorted(SEL3D + SEL3D_EXT)
    if s == "3dx":
        return SEL3D_EXT
    if s and s.startswith("med"):   # illus: one or more media columns, e.g. --sel med0,3
        cols = [int(x) for x in s[3:].split(",")]
        return [i for i in range(n) if i % len(ILLUS_MED) in cols]
    return [int(x) for x in s.split(",")] if s else list(range(n))


def _one(job):
    i, p, style, tag, seed = job
    t = time.time()
    try:
        if style == "3d":
            from pydraw3d import plot3d
            im = plot3d(p, seed=seed, res=T).convert("RGB")
        else:
            from pydraw import plot
            r = plot(p, seed=seed, size=2 * T)
            im = Image.fromarray(np.asarray(r.pixels, dtype=np.uint8)).convert("RGB")
            if MEDIA_SET:   # media: smooth downsample (pixel art keeps its grid with NEAREST)
                im = im.resize((T, T), Image.LANCZOS)
    except Exception as e:  # a crash shows as a red tile
        im = Image.new("RGB", (T, T), (200, 0, 0)); print("ERR", i, p, repr(e), flush=True)
    im = im.resize((T, T), Image.NEAREST)
    im.save(f"{OUT}/{tag}/{i:02d}.png")
    print(f"{i:02d} {time.time() - t:5.1f}s {p}", flush=True)


def render():
    tag = sys.argv[2]; style = _arg("--style", "pixel"); seed = int(_arg("--seed", 0)); n = min(2, int(_arg("--np", 1)))
    P = _prompts(); idx = _sel(len(P))
    os.makedirs(f"{OUT}/{tag}", exist_ok=True)
    jobs = [(i, P[i], style, tag, seed) for i in idx]
    if n > 1:
        from multiprocessing import Pool
        with Pool(n) as pool:
            list(pool.imap_unordered(_one, jobs))
    else:
        for j in jobs:
            _one(j)


def _tiles(tag, idx):
    return [(i, Image.open(f"{OUT}/{tag}/{i:02d}.png").convert("RGB").resize((T, T), Image.NEAREST))
            for i in idx if os.path.exists(f"{OUT}/{tag}/{i:02d}.png")]


def sheet():
    tag = sys.argv[2]; P = _prompts(); ims = _tiles(tag, _sel(len(P)))
    if MEDIA_SET and "--sel" not in sys.argv:   # 4 prompt rows x 6 media columns per sheet
        M = len(ILLUS_MED); d0 = dict(ims)
        for k in range(0, len(P) // M, 4):
            sh = Image.new("RGB", (M * (T + 4), 4 * (T + 18)), "white"); d = ImageDraw.Draw(sh)
            for r in range(4):
                for c in range(M):
                    i = (k + r) * M + c
                    if i not in d0:
                        continue
                    x, y = c * (T + 4), r * (T + 18)
                    sh.paste(d0[i], (x, y + 16)); d.text((x + 2, y + 3), f"{i}: {P[i][:40]}", fill="black")
            f = f"{OUT}/sheet_{tag}_{k // 4}.png"; sh.save(f); print(f)
        return
    for k in range(0, len(ims), 12):
        part = ims[k:k + 12]; W = 4; H = (len(part) + W - 1) // W
        sh = Image.new("RGB", (W * (T + 4), H * (T + 18)), "white"); d = ImageDraw.Draw(sh)
        for j, (i, im) in enumerate(part):
            x, y = (j % W) * (T + 4), (j // W) * (T + 18)
            sh.paste(im, (x, y + 16)); d.text((x + 2, y + 3), f"{i}: {P[i][:31]}", fill="black")
        f = f"{OUT}/sheet_{tag}_{k // 12}.png"; sh.save(f); print(f)


def pair():
    a, b, tag = sys.argv[2:5]; P = _prompts(); idx = _sel(len(P))
    A = dict(_tiles(a, idx)); B = dict(_tiles(b, idx))
    rows = []
    for i in idx:
        if i in A and i in B:
            if "--diff" in sys.argv and np.abs(np.asarray(A[i], int) - np.asarray(B[i], int)).mean() <= 1.0:
                continue
            rows.append(i)
    print("pairs", rows, "of", len(idx))
    C = 2
    for k in range(0, len(rows), 12):
        part = rows[k:k + 12]; R = (len(part) + C - 1) // C
        sh = Image.new("RGB", (C * (2 * T + 10), R * (T + 18)), "white"); d = ImageDraw.Draw(sh)
        for j, i in enumerate(part):
            x, y = (j % C) * (2 * T + 10), (j // C) * (T + 18)
            sh.paste(A[i], (x, y + 16)); sh.paste(B[i], (x + T, y + 16))
            d.text((x + 2, y + 3), f"{i}: {P[i][:62]}", fill="black")
        f = f"{OUT}/pair_{tag}_{k // 12}.png"; sh.save(f); print(f)


def score():
    rev = _arg("--rev")
    rows = [r for r in csv.DictReader(open(SCORES)) if not rev or r["rev"] == rev]
    if SET:   # anatomy / illus: rows are rev x (set or medium)
        for r in rows:
            r["style"] = r.get("style") or SET
    keys = sorted({(r["rev"], r["style"]) for r in rows}, key=lambda k: [r["rev"] for r in rows].index(k[0]))
    print("rev       style  n   " + "  ".join(f"{d:>5}" for d in DIMS) + "   mean7")   # mean7 = wave-13 dims, craft excluded so the trend stays comparable
    for rv, st in keys:
        rr = [r for r in rows if r["rev"] == rv and r["style"] == st]
        m = []
        for d in DIMS:
            v = [float(r[d]) for r in rr if r.get(d) not in (None, "", "-")]
            m.append(sum(v) / len(v) if v else float("nan"))
        print(f"{rv:9} {st:6} {len(rr):2}   " + "  ".join(f"{x:5.2f}" for x in m) + f"   {np.nanmean(m[:7]):.2f}")
    if MEDIA_SET:   # per-medium breakdown of the latest rev
        last = keys[-1][0] if keys else None
        for c, med in enumerate(ILLUS_MED):
            rr = [r for r in rows if r["rev"] == last and int(r["idx"]) % len(ILLUS_MED) == c]
            m = [np.mean([float(r[d]) for r in rr]) if rr else float("nan") for d in DIMS]
            print(f"  {last} {med[:14]:14} {len(rr):2}  " + "  ".join(f"{x:5.2f}" for x in m))


if __name__ == "__main__":
    {"render": render, "sheet": sheet, "pair": pair, "score": score}[sys.argv[1]]()
