"""figcritic CLI.

  python -m bench.figcritic.cli score DIR --style pixel|anime|ink|paint [--json OUT] [--no-sidecar]
      Tier 2 of every *.png in DIR (sorted) against the style's committed DEV ranges (tier2_dev.json); one row per
      image: IN/OUT per gated statistic, then the per-statistic table. A missing eye or mouth = FAIL row.
  python -m bench.figcritic.cli refstats [--split dev|heldout] [--private FILE]   (critic10: recompute ranges)
  python -m bench.figcritic.cli tier1 REF_ID IMG --style S [--private FILE]   copy-bench numbers vs one reference
  python -m bench.figcritic.cli detcheck [--split dev]       detector vs hand landmarks on the references

Landmarks of renders: IMG.lm.json (written by bench.figcritic.render from the portrait path's own layout = the
renderer's CLAIM; or hand marks by critic10 for old-path renders), else landmarks.detect (a heuristic: it finds both
eyes on only ~1/3 of the references, so detector-only rows are flagged and not used for verdicts). Every eye / mouth must
pass landmarks.verify (drawn there: relative darkness >= half the DEV median) or the image FAILS; a head under 25 % of
the frame FAILS as "not a portrait".
Run with PYTHONPATH=<tree>; references are read from /home/ubuntu/pydraw/out/refbench (never committed)."""
import argparse, glob, json, os, sys
import numpy as np
from . import landmarks as LM
from . import metrics as MT
from .imgio import load_rgb, alpha_of

HERE = os.path.dirname(os.path.abspath(__file__))
REFROOT = "/home/ubuntu/pydraw/out/refbench"
STYLES = {"pixel": "pixel", "anime": "anime", "ink": "ink", "paint": "painted", "painted": "painted"}

# the statistics that gate each style (Tier 2, copy_rules.md "measuring critic"); the rest are printed for information
GATES = {
    "pixel": ["colours", "colours95", "near_black_share", "L_p2", "L_p98", "orphan_rate", "clusters_le2px",
              "doubled_corner", "face_hair_dL", "eye_w_fw", "eye_dark_area_fw2", "eye_a_rel", "eye_b_rel",
              "mouth_rel", "skin_shadow_frac", "head_in_frame", "skin_texture"],
    "anime": ["L_p2", "L_p98", "colours95_q5", "near_black_share", "face_hair_dL", "eye_w_fw", "eye_dark_area_fw2",
              "eye_a_rel", "eye_b_rel", "mouth_rel", "iod_fw", "skin_shadow_frac", "skin_band_rel",
              "hard_edge_share", "line_face", "head_in_frame", "skin_texture"],
    "ink": ["L_p2", "ink_face", "ink_hair", "paper_face", "hair_face_width_ratio", "lit_shadow_ink_ratio", "comb_share",
            "isolated_accents", "eye_a_rel", "eye_b_rel", "mouth_rel", "line_face", "iod_fw"],
    "painted": ["L_p2", "L_p98", "face_share_top3", "face_ground_dL", "face_hair_dL", "dark3_in_face", "skin_band_rel",
                "skin_shadow_hue_shift", "hard_edge_share", "colours95_q5", "eye_a_rel", "eye_b_rel",
                "mouth_rel", "skin_chroma"],
}
MARGIN = 0.15     # a statistic is IN when inside [min - 15 % span, max + 15 % span] of the reference values


def load_refs(private=None):
    refs = json.load(open(os.path.join(HERE, "refs.json")))["refs"]
    for r in refs:
        r["split"] = "dev"
    if private and os.path.exists(private):
        ho = json.load(open(private))["refs"]
        for r in ho:
            r["split"] = "heldout"
        refs = refs + ho
    return refs


def ref_image(r):
    p = os.path.join(REFROOT, r["local"])
    return load_rgb(p, r.get("crop")), alpha_of(p, r.get("crop"))


def ranges(values):
    out = {}
    keys = sorted({k for v in values for k in v if isinstance(v[k], (int, float)) and not isinstance(v[k], bool)})
    for k in keys:
        xs = [v[k] for v in values if isinstance(v.get(k), (int, float)) and np.isfinite(v[k])]
        if len(xs) >= 3:
            out[k] = {"min": round(float(min(xs)), 4), "max": round(float(max(xs)), 4),
                      "p10": round(float(np.percentile(xs, 10)), 4), "p50": round(float(np.median(xs)), 4),
                      "p90": round(float(np.percentile(xs, 90)), 4), "n": len(xs)}
    return out


def judge(stats, rng, style):
    """per gated statistic: (value, 'IN'|'OUT'|'n/a', how far outside in spans)"""
    rows = {}
    if "FAIL" in stats:
        return {"FAIL": stats["FAIL"]}
    for k in GATES[style]:
        v = stats.get(k)
        r = rng.get(k)
        if r is None:
            continue
        if v is None or (isinstance(v, float) and not np.isfinite(v)):
            rows[k] = (v, "OUT", None)
            continue
        span = max(r["max"] - r["min"], 1e-6)
        lo, hi = r["min"] - MARGIN * span, r["max"] + MARGIN * span
        d = 0.0 if lo <= v <= hi else ((lo - v) if v < lo else (v - hi)) / span
        rows[k] = (v, "IN" if d == 0 else "OUT", round(d, 2))
    return rows


MIN_HEAD = 0.25   # a portrait: crown -> chin at least a quarter of the frame height, else FAIL "not a portrait"


def score_image(path, style, sidecar=True, vmin=None):
    """landmarks: IMG.lm.json when present (the renderer's layout claim, or critic10's hand marks for renders that
    have no layout), else the detector. Either way the eyes and mouth must be DRAWN at the landmarks (verify)."""
    rgb, alpha = load_rgb(path), alpha_of(path)
    src = "detect"
    if sidecar and os.path.exists(path[:-4] + ".lm.json"):
        raw = json.load(open(path[:-4] + ".lm.json"))
        lm = {k: raw.get(k) for k in LM.KEYS}
        src = raw.get("_src", "sidecar")
    else:
        lm, info = LM.detect(rgb)
    if all(lm.get(k) is None for k in LM.CORE):
        return {"FAIL": "no face found (" + src + ")"}, lm, src, {}
    if lm.get("crown") and lm.get("chin") and (lm["chin"][1] - lm["crown"][1]) / rgb.shape[0] < MIN_HEAD:
        return {"FAIL": "not a portrait: head %.2f of the frame (< %.2f)" % (
            (lm["chin"][1] - lm["crown"][1]) / rgb.shape[0], MIN_HEAD)}, lm, src, {}
    ver = LM.verify(rgb, lm)
    if vmin is not None:
        bad = [k for k, c in ver.items() if c is None or c < vmin[k]]
        if bad:
            return {"FAIL": "feature not readable in value: " + ", ".join(
                "%s %s < %.2f" % (k, ver.get(k), vmin[k]) for k in bad)}, lm, src, ver
    st = MT.tier2(rgb, lm, alpha, style)
    return st, lm, src, ver


def cmd_score(a):
    style = STYLES[a.style]
    d = json.load(open(a.ranges or os.path.join(HERE, "tier2_dev.json")))[style]
    rng = d.get("ranges") or d["dev"]["ranges"]
    vmin = None
    if "eye_a_rel" in rng:      # a core feature must be drawn: relative contrast >= half the references' median
        ve = .5 * min(rng["eye_a_rel"]["p50"], rng["eye_b_rel"]["p50"])
        vmin = {"eye_a": ve, "eye_b": ve, "mouth": .5 * rng["mouth_rel"]["p50"]}
    paths = sorted(glob.glob(os.path.join(a.dir, "*.png")))
    res = {}
    print(f"style {style}: {len(paths)} images; gated stats {len(GATES[style])}; ranges from "
          f"{a.ranges or 'DEV'} refs (n={max(v['n'] for v in rng.values())})")
    for p in paths:
        st, lm, src, ver = score_image(p, style, not a.no_sidecar, vmin)
        j = judge(st, rng, style)
        name = os.path.basename(p)
        if "FAIL" in j:
            print(f"{name:28s} FAIL  {j['FAIL']}")
            res[name] = {"FAIL": j["FAIL"], "lm": lm}
            continue
        n_in = sum(1 for v in j.values() if v[1] == "IN")
        outs = [f"{k}={v[0]}" for k, v in j.items() if v[1] != "IN"]
        tag = "" if src != "detect" else "  [DETECTOR landmarks: not usable for a verdict]"
        print(f"{name:28s} {n_in:2d}/{len(j):2d} IN  pose={st.get('pose')}  OUT: {' '.join(outs)}{tag}")
        res[name] = {"in": n_in, "n": len(j), "judge": j, "stats": st, "lm": lm, "lm_src": src, "verify": ver}
    # per-statistic table
    names = [n for n in res if "FAIL" not in res[n]]
    if names:
        print("\nstatistic".ljust(24) + "ref range".ljust(18) + " ".join(n[:6].rjust(7) for n in names))
        for k in GATES[style]:
            if k not in rng:
                continue
            r = rng[k]
            cells = []
            for n in names:
                v = res[n]["judge"].get(k)
                if v is None:
                    cells.append("-".rjust(7))
                else:
                    s = "None" if v[0] is None else (f"{v[0]:.3g}")
                    cells.append((s + ("*" if v[1] != "IN" else "")).rjust(7))
            print(k.ljust(23) + f"[{r['min']:.3g},{r['max']:.3g}]".ljust(18) + " ".join(cells))
        print("(* = OUT of the reference range +-15 % span)")
    fails = [n for n in res if "FAIL" in res[n]]
    tot = sum(res[n]["in"] for n in names)
    den = sum(res[n]["n"] for n in names) + sum(len(GATES[style]) for _ in fails)
    print(f"\nSUMMARY {style}: images {len(res)}, FAIL {len(fails)}, stats IN {tot}/{den} = {tot / max(den, 1):.2f}")
    if a.json:
        json.dump(res, open(a.json, "w"), indent=1, default=str)


def cmd_refstats(a):
    refs = load_refs(a.private)
    out = {}
    for style in ("pixel", "anime", "ink", "painted"):
        for split in (["dev"] if not a.private else ["dev", "heldout"]):
            vals = []
            per = {}
            for r in refs:
                if r["style"] != style or r["split"] != split:
                    continue
                rgb, al = ref_image(r)
                st = MT.tier2(rgb, r["lm"], al, style)
                vals.append(st)
                per[r["id"]] = st
            out.setdefault(style, {})[split] = {"n": len(vals), "ranges": ranges(vals), "per_ref": per}
            print(style, split, len(vals))
    if a.private:
        for style in out:
            allv = list(out[style]["dev"]["per_ref"].values()) + list(out[style]["heldout"]["per_ref"].values())
            out[style]["ranges"] = ranges(allv)
    json.dump(out, open(a.out, "w"), indent=1, default=str)
    print("wrote", a.out)


def cmd_detcheck(a):
    refs = load_refs(a.private)
    errs = {}
    for r in refs:
        if a.split and r["split"] != a.split:
            continue
        rgb, _ = ref_image(r)
        lm, info = LM.detect(rgb)
        hh = r["lm"]["chin"][1] - r["lm"]["crown"][1]
        e = {k: round(float(np.hypot(lm[k][0] - r["lm"][k][0], lm[k][1] - r["lm"][k][1]) / hh), 3)
             for k in LM.KEYS if lm.get(k) is not None and r["lm"].get(k) is not None}
        miss = [k for k in LM.CORE if lm.get(k) is None]
        ok = not miss and max(e.get("eye_a", 1), e.get("eye_b", 1)) < .06
        errs.setdefault(r["style"], []).append(ok)
        print(f"{r['id']:16s} {'OK ' if ok else 'BAD'} miss={miss} eyes={e.get('eye_a')},{e.get('eye_b')} "
              f"mouth={e.get('mouth')} chin={e.get('chin')}")
    for s, v in errs.items():
        print(f"{s}: detector finds both eyes within 0.06 H on {sum(v)}/{len(v)} refs")


def cmd_tier1(a):
    refs = {r["id"]: r for r in load_refs(a.private)}
    r = refs[a.ref]
    rgb, al = ref_image(r)
    cp = load_rgb(a.img)
    lm, _ = LM.detect(cp)
    out = MT.tier1(rgb, r["lm"], cp, lm, al)
    print(json.dumps(out, indent=1))


T1KEYS = ["val4_agree", "squint_L1", "sil_iou", "line_F3", "false_ink_w", "lit_false_ink_w", "feature_min_F3",
          "palette_dE", "landmark_err_H"]


def _nearest(refs, lm, k=1):
    yaw = (LM.pose(lm) or {}).get("yaw", 0.0)
    return sorted(refs, key=lambda r: abs(LM.pose(r["lm"])["yaw"] - yaw))[:k]


def cmd_tier1set(a):
    """Tier 1 of every render in DIR against the reference(s) of its style with the nearest yaw (matched pose), plus
    the calibration row: the style's DEV references scored the same way against those references (what a real
    illustration of a DIFFERENT person scores; renders should approach it, not exceed it)."""
    style = STYLES[a.style]
    refs = [r for r in load_refs(a.private) if r["style"] == style and (r["split"] == a.against)]
    if not refs:
        print("no references for", style, a.against); return
    cache = {}

    def ref_img(r):
        if r["id"] not in cache:
            cache[r["id"]] = ref_image(r)
        return cache[r["id"]]
    rows = {}
    for p in sorted(glob.glob(os.path.join(a.dir, "*.png"))):
        j = p[:-4] + ".lm.json"
        if not os.path.exists(j):
            continue
        raw = json.load(open(j))
        lm = {k: raw.get(k) for k in LM.KEYS}
        if any(lm.get(k) is None for k in LM.CORE):
            rows[os.path.basename(p)] = {"FAIL": "missing landmark"}
            continue
        cp = load_rgb(p)
        res = []
        for r in _nearest(refs, lm, a.k):
            rgb, al = ref_img(r)
            res.append(MT.tier1(rgb, r["lm"], cp, lm, al))
        rows[os.path.basename(p)] = {k: round(float(np.mean([x[k] for x in res if x.get(k) is not None])), 3)
                                     for k in T1KEYS if any(x.get(k) is not None for x in res)}
    calib = []
    others = [r for r in load_refs(a.private) if r["style"] == style and r["split"] == "dev"]
    for r0 in others:
        rgb0, _ = ref_img(r0)
        for r in _nearest([r for r in refs if r["id"] != r0["id"]], r0["lm"], a.k):
            rgb, al = ref_img(r)
            calib.append(MT.tier1(rgb, r["lm"], rgb0, r0["lm"], al))
    cal = {k: round(float(np.mean([x[k] for x in calib if x.get(k) is not None])), 3) for k in T1KEYS} if calib else {}
    print(f"Tier 1 {style}: each render vs the {a.k} {a.against.upper()} reference(s) at the nearest yaw")
    print("image".ljust(10) + "".join(k[:12].rjust(13) for k in T1KEYS))
    for n, v in rows.items():
        if "FAIL" in v:
            print(n.ljust(10) + "  FAIL " + v["FAIL"]); continue
        print(n.ljust(10) + "".join(str(v.get(k, "-")).rjust(13) for k in T1KEYS))
    if cal:
        print("REF-vs-REF".ljust(10) + "".join(str(cal.get(k, "-")).rjust(13) for k in T1KEYS) +
              "   (DEV refs vs the same references: a real illustration of another person)")
    if a.json:
        json.dump({"rows": rows, "calib": cal}, open(a.json, "w"), indent=1)


def main(argv=None):
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd")
    s = sp.add_parser("score"); s.add_argument("dir"); s.add_argument("--style", required=True)
    s.add_argument("--json"); s.add_argument("--no-sidecar", action="store_true")
    s.add_argument("--ranges", help="ranges JSON (default tier2_dev.json; critic10 uses its private DEV+HELD-OUT file)")
    s = sp.add_parser("refstats"); s.add_argument("--private"); s.add_argument("--out", default=os.path.join(HERE, "tier2_dev.json"))
    s = sp.add_parser("detcheck"); s.add_argument("--private"); s.add_argument("--split")
    s = sp.add_parser("tier1set"); s.add_argument("dir"); s.add_argument("--style", required=True)
    s.add_argument("--private"); s.add_argument("--against", default="heldout"); s.add_argument("--k", type=int, default=2)
    s.add_argument("--json")
    s = sp.add_parser("tier1"); s.add_argument("ref"); s.add_argument("img"); s.add_argument("--style"); s.add_argument("--private")
    a = ap.parse_args(argv)
    {"score": cmd_score, "refstats": cmd_refstats, "detcheck": cmd_detcheck, "tier1": cmd_tier1,
     "tier1set": cmd_tier1set}[a.cmd](a)


if __name__ == "__main__":
    main()
