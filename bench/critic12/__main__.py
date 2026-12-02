"""critic12 CLI. Never called from pydraw's generation path.

  python -m bench.critic12 score <dir> --prompts <file> [--critics measured,vlm_single] [--device cuda] [-o out.json]
  python -m bench.critic12 pair <dirA> <dirB> --prompts <file> [--critics measured,vlm_pair] [--device cuda] [-o out.json]
  python -m bench.critic12 calib [--critics measured,aesthetic,feat,vlm_single,vlm_pair] [--device cuda] [--limit N]
  python -m bench.critic12 sheet            # out/critic12/calib_sheet.png from whatever calib results exist

Prompts file: `category|prompt` or `prompt` lines (# comments skipped), matched to the images of <dir> in natural
sort order (so render dev60 as 00.png .. 59.png), or a JSON {"file.png": "prompt"}. In `pair`, files are matched by
name between dirA and dirB.
Device: VLM critics need --device cuda (they refuse the CPU). measured / aesthetic / feat run anywhere.
"""
import argparse
import glob
import json
import os
import re
import sys
import time
from collections import defaultdict

import numpy as np

from . import critics as C

ROOT = C.ROOT
OUTD = os.path.join(ROOT, "out", "critic12")
CALIB = os.path.join(OUTD, "calib")
RES = os.path.join(OUTD, "calib_results")


def natkey(s):
    return [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", os.path.basename(s))]


def read_prompts(path, files):
    if path is None:
        return ["" for _ in files]
    if path.endswith(".json"):
        d = json.load(open(path))
        return [d.get(os.path.basename(f), "") for f in files]
    lines = [l.strip() for l in open(path) if l.strip() and not l.startswith("#")]
    lines = [l.split("|", 1)[1] if "|" in l else l for l in lines]
    if len(lines) < len(files):
        print("warning: %d prompts for %d images" % (len(lines), len(files)), file=sys.stderr)
    return [lines[i] if i < len(lines) else "" for i in range(len(files))]


def images(d):
    return sorted([f for f in glob.glob(os.path.join(d, "*")) if f.lower().endswith((".png", ".jpg", ".jpeg", ".webp"))], key=natkey)


# ------------------------------------------------------------------------------------------------ per-image scoring
def score_images(paths, prompts, critics, device):
    out = {p: {"file": p, "prompt": pr} for p, pr in zip(paths, prompts)}
    timing = {}
    if "measured" in critics:
        t = time.time()
        for p in paths:
            m = C.measured(p)
            out[p]["measured"] = dict(score=m["score"], reason=m["reason"], checks=m["checks"],
                                      diag={k: m[k] for k in ("dark", "n_shapes", "fratio", "competitors", "hy", "L2", "L98",
                                                              "sat_share45", "chroma_med", "d_thirds")})
        timing["measured"] = (time.time() - t) / max(len(paths), 1)
    if {"aesthetic", "feat"} & set(critics):
        F = C.Features(device=device)
        t = time.time()
        clip, dino = F.embed(paths)
        tf = (time.time() - t) / max(len(paths), 1)
        if "aesthetic" in critics:
            a = F.aesthetic(clip)
            for p, s in zip(paths, a):
                out[p]["aesthetic"] = dict(score=float(s), reason="LAION aesthetic %.2f" % s)
            timing["aesthetic"] = tf
        if "feat" in critics:
            if not os.path.exists(C.HEAD_PATH):
                print("feat: no trained head at %s (run calib with feat first); skipped" % C.HEAD_PATH, file=sys.stderr)
            else:
                w = np.load(C.HEAD_PATH)["w"]
                for p, s in zip(paths, C.head_score(w, clip, dino)):
                    out[p]["feat"] = dict(score=float(s), reason="feature ranker %.3f" % s)
                timing["feat"] = tf
        del F
    if "vlm_single" in critics:
        V = C.VLM(device=device)
        for r in C.vlm_single(V, paths, prompts):
            out[r["file"]]["vlm_single"] = {k: v for k, v in r.items() if k != "file"}
        timing["vlm_single"] = r["sec_per_image"]
        del V
    return out, timing


def cmd_score(a):
    paths = images(a.dir)
    prompts = read_prompts(a.prompts, paths)
    res, timing = score_images(paths, prompts, a.critics.split(","), a.device)
    items = list(res.values())
    summ = {c: float(np.mean([it[c]["score"] for it in items if c in it])) for c in a.critics.split(",")
            if any(c in it for it in items)}
    o = dict(dir=a.dir, n=len(items), mean=summ, sec_per_image=timing, items=items)
    path = a.o or os.path.join(OUTD, "score_%s.json" % os.path.basename(os.path.normpath(a.dir)))
    json.dump(o, open(path, "w"), indent=1)
    print(json.dumps(dict(mean=summ, sec_per_image=timing), indent=1))
    print("wrote", path)


def cmd_pair(a):
    pa, pb = images(a.dirA), images(a.dirB)
    nb = {os.path.basename(p): p for p in pb}
    pa = [p for p in pa if os.path.basename(p) in nb]
    pb = [nb[os.path.basename(p)] for p in pa]
    prompts = read_prompts(a.prompts, pa)
    crit = a.critics.split(",")
    single = [c for c in crit if c != "vlm_pair"]
    items = [dict(file=os.path.basename(x), prompt=pr) for x, pr in zip(pa, prompts)]
    if single:
        ra, ta = score_images(pa, prompts, single, a.device)
        rb, _ = score_images(pb, prompts, single, a.device)
        for it, x, y in zip(items, pa, pb):
            for c in single:
                if c in ra[x] and c in rb[y]:
                    sa, sb = ra[x][c]["score"], rb[y][c]["score"]
                    it[c] = dict(A=sa, B=sb, pick="A" if sa > sb else "B" if sb > sa else "tie",
                                 reasonA=ra[x][c].get("reason", ""), reasonB=rb[y][c].get("reason", ""))
    if "vlm_pair" in crit:
        V = C.VLM(device=a.device)
        for it, r in zip(items, C.vlm_pair(V, list(zip(pa, pb, prompts)))):
            it["vlm_pair"] = dict(pA=r["pA"], pA_content=r["pA_content"], pick="A" if r["pA"] > 0.5 else "B",
                                  per_key=r["per_key"], reason=r["reason"])
    wins = {c: dict(A=sum(1 for it in items if it.get(c, {}).get("pick") == "A"),
                    B=sum(1 for it in items if it.get(c, {}).get("pick") == "B")) for c in crit}
    o = dict(dirA=a.dirA, dirB=a.dirB, n=len(items), wins=wins, items=items)
    path = a.o or os.path.join(OUTD, "pair_%s_vs_%s.json" % (os.path.basename(os.path.normpath(a.dirA)), os.path.basename(os.path.normpath(a.dirB))))
    json.dump(o, open(path, "w"), indent=1)
    print(json.dumps(wins, indent=1))
    print("wrote", path)


# ------------------------------------------------------------------------------------------------ calibration
def load_manifest():
    return [json.loads(l) for l in open(os.path.join(CALIB, "manifest.jsonl"))]


def agreement(pairs, pref):
    """pref(pair) -> P(better wins) in [0,1] or None. strict pairs: agree if > .5 (exact .5 counts half);
    hack pairs: agree if the critic does NOT prefer the hack (>= .5)."""
    tab = defaultdict(lambda: [0.0, 0])
    sub = defaultdict(lambda: [0.0, 0])
    fails = defaultdict(list)
    for p in pairs:
        v = pref(p)
        if v is None:
            continue
        if p["rule"] == "not_prefer_hack":
            ok = 1.0 if v >= 0.5 else 0.0
        else:
            ok = 1.0 if v > 0.5 else 0.5 if v == 0.5 else 0.0
        tab[p["family"]][0] += ok
        tab[p["family"]][1] += 1
        sub[(p["family"], p["sub"])][0] += ok
        sub[(p["family"], p["sub"])][1] += 1
        if ok < 1:
            fails[p["family"]].append((p["id"], p["note"], round(float(v), 3)))
    return ({k: (v[0] / v[1], v[1]) for k, v in tab.items()}, {"%s/%s" % k: (v[0] / v[1], v[1]) for k, v in sub.items()},
            {k: v[:12] for k, v in fails.items()})


def cmd_calib(a):
    os.makedirs(RES, exist_ok=True)
    pairs = load_manifest()
    crit = a.critics.split(",")
    test = [p for p in pairs if p["fold"] == "test"]
    if a.limit:
        test = test[:: max(1, len(test) // a.limit)]
    imgs = sorted({x for p in test for x in (p["better"], p["worse"])})
    prompt_of = {}
    for p in test:
        prompt_of.setdefault(p["better"], p["prompt"])
        prompt_of.setdefault(p["worse"], p["prompt"])
    summary = {}
    single = [c for c in crit if c in ("measured", "aesthetic", "vlm_single")]
    scores, timing = {}, {}
    if single:
        res, timing = score_images(imgs, [prompt_of[x] for x in imgs], single, a.device)
        for c in single:
            scores[c] = {x: res[x][c]["score"] for x in imgs if c in res[x]}
        json.dump(res, open(os.path.join(RES, "single_%s.json" % "_".join(single)), "w"), indent=1)
    if "feat" in crit:
        train = [p for p in pairs if p["fold"] == "train"]
        timgs = sorted({x for p in train for x in (p["better"], p["worse"])})
        F = C.Features(device=a.device)
        t = time.time()
        cl, dn = F.embed(timgs + imgs)
        timing["feat"] = (time.time() - t) / len(timgs + imgs)
        E = {x: (cl[i], dn[i]) for i, x in enumerate(timgs + imgs)}
        w = C.train_head(np.stack([E[p["better"]][0] for p in train]), np.stack([E[p["better"]][1] for p in train]),
                         np.stack([E[p["worse"]][0] for p in train]), np.stack([E[p["worse"]][1] for p in train]))
        os.makedirs(C.WEIGHTS, exist_ok=True)
        np.savez(C.HEAD_PATH, w=w)
        s = C.head_score(w, np.stack([E[x][0] for x in imgs]), np.stack([E[x][1] for x in imgs]))
        scores["feat"] = dict(zip(imgs, map(float, s)))
        if "aesthetic" in crit and "aesthetic" not in scores:
            scores["aesthetic"] = dict(zip(imgs, map(float, F.aesthetic(np.stack([E[x][0] for x in imgs])))))
    for c, sc in scores.items():
        pref = lambda p, sc=sc: (0.5 if sc[p["better"]] == sc[p["worse"]] else float(sc[p["better"]] > sc[p["worse"]]))
        summary[c] = agreement(test, pref)
    if "vlm_pair" in crit:
        V = C.VLM(device=a.device)
        rs = C.vlm_pair(V, [(p["better"], p["worse"], p["prompt"]) for p in test])
        pp = {p["id"]: r for p, r in zip(test, rs)}
        json.dump({k: dict(pA=v["pA"], pA_content=v["pA_content"], per_key=v["per_key"]) for k, v in pp.items()},
                  open(os.path.join(RES, "vlm_pair.json"), "w"), indent=1)
        summary["vlm_pair"] = agreement(test, lambda p: pp[p["id"]]["pA"])
        summary["vlm_pair_content"] = agreement(test, lambda p: pp[p["id"]]["pA_content"])
        for k in C.PAIR_RUBRIC:
            summary["vlm_pair_" + k] = agreement(test, lambda p, k=k: pp[p["id"]]["per_key"][k]["pA"])
        timing["vlm_pair"] = rs[0]["sec_per_pair"] if rs else None
    json.dump(dict(summary=summary, timing=timing, n_test=len(test)), open(os.path.join(RES, "agreement_%s.json" % "_".join(crit)), "w"), indent=1)
    print("critic | " + " | ".join("%s (n)" % f for f in "abcd"))
    for c, (fam, sub, fails) in summary.items():
        print(c, "|", " | ".join("%.2f (%d)" % fam[f] if f in fam else "-" for f in "abcd"))
    print("sec per image:", timing)


# ------------------------------------------------------------------------------------------------ contact sheet
def cmd_sheet(a):
    from PIL import Image, ImageDraw
    pairs = [p for p in load_manifest() if p["fold"] == "test"]
    singles = {}
    for f in glob.glob(os.path.join(RES, "single_*.json")):
        for x, r in json.load(open(f)).items():
            for c in ("measured", "aesthetic", "vlm_single"):
                if c in r:
                    singles.setdefault(c, {})[x] = r[c]["score"]
    vp = json.load(open(os.path.join(RES, "vlm_pair.json"))) if os.path.exists(os.path.join(RES, "vlm_pair.json")) else {}
    rng = np.random.default_rng(0)
    pick = []
    for fam, n in (("a", 6), ("b", 4), ("c", 6), ("d", 4)):
        cand = [p for p in pairs if p["family"] == fam]
        # one pair per sub-kind first, then random
        seen, chosen = set(), []
        for p in rng.permutation(len(cand)):
            q = cand[p]
            if q["sub"] not in seen:
                seen.add(q["sub"])
                chosen.append(q)
            if len(chosen) == n:
                break
        pick += chosen
    T, H = 180, 230
    sheet = Image.new("RGB", (4 * (2 * T + 30), ((len(pick) + 3) // 4) * (H + 10)), "white")
    d = ImageDraw.Draw(sheet)
    for i, p in enumerate(pick):
        x0, y0 = (i % 4) * (2 * T + 30), (i // 4) * (H + 10)
        for j, f in enumerate((p["better"], p["worse"])):
            im = C.load_img(f, T)
            sheet.paste(im, (x0 + j * (T + 4), y0 + 14))
        d.text((x0, y0), "%s/%s  known: L > R" % (p["family"], p["sub"])[:58], fill=(0, 0, 0))
        marks = []
        for c, sc in singles.items():
            if p["better"] in sc and p["worse"] in sc:
                sb, sw = sc[p["better"]], sc[p["worse"]]
                marks.append("%s:%s" % (c[:4], "L" if sb > sw else "R" if sw > sb else "="))
        if p["id"] in vp:
            marks.append("vpair:%s" % ("L" if vp[p["id"]]["pA"] > 0.5 else "R"))
        d.text((x0, y0 + 14 + T + 4), (p["note"][:60]), fill=(60, 60, 60))
        d.text((x0, y0 + 14 + T + 16), "  ".join(marks) or "(critic picks after the GPU run)", fill=(0, 0, 140))
    path = os.path.join(OUTD, "calib_sheet.png")
    sheet.save(path)
    print("wrote", path)


def main():
    ap = argparse.ArgumentParser(prog="python -m bench.critic12")
    sp = ap.add_subparsers(dest="cmd", required=True)
    s = sp.add_parser("score")
    s.add_argument("dir")
    s.add_argument("--prompts")
    s.add_argument("--critics", default="measured,vlm_single")
    s.add_argument("--device", default="cuda")
    s.add_argument("-o")
    s = sp.add_parser("pair")
    s.add_argument("dirA")
    s.add_argument("dirB")
    s.add_argument("--prompts")
    s.add_argument("--critics", default="measured,vlm_pair")
    s.add_argument("--device", default="cuda")
    s.add_argument("-o")
    s = sp.add_parser("calib")
    s.add_argument("--critics", default="measured,aesthetic,feat,vlm_single,vlm_pair")
    s.add_argument("--device", default="cuda")
    s.add_argument("--limit", type=int, default=0)
    sp.add_parser("sheet")
    a = ap.parse_args()
    dict(score=cmd_score, pair=cmd_pair, calib=cmd_calib, sheet=cmd_sheet)[a.cmd](a)


if __name__ == "__main__":
    main()
