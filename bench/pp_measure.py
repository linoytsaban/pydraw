"""wave 19 plan lane: the numbers the plan rules target, per render and as means (model-free; recipes from
docs/research19/comp/critic.py notan(), value_light_colour.md section 4, copy_scene measure.py ring contrast).
Subject numbers are exact: they read the claim file + ids.png (PYDRAW_CLAIM=2).

usage: PYTHONPATH=. python bench/pp_measure.py <dir> [<dir2> ...] [--json out.json]
  notan_gap  squinted (sigma W/80) Otsu split: mean L* of light family - dark family (day >= 25, night >= 20)
  dark_share area of the dark family (good: .25-.40 or .60-.75; bad: .42-.58)
  p5, p95    L* percentiles (p5 <= 15, p95 >= 80 by day)
  c45        share of pixels with C* > 45 (<= .10-.15)
  medC       median C*
  sky_ground median L* of backdrop above the horizon minus below (> 0 under open sky, Carlson)
  ring       share of the subject outline with >= 60/255 luma difference across it (>= .6)
  comp       max squint contrast outside the subject / the subject's own (< .7)
"""
import glob, json, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pydraw.picplan import rgb2lab, _otsu  # noqa: E402

NIGHT = {"sunset", "dusk", "night_moon", "storm", "snow_night", "city_night_rain", "interior_practical", "interior_night"}


def measure(png):
    a = np.asarray(Image.open(png).convert("RGB")).astype(np.float64)
    H, W = a.shape[:2]
    if W != 512:   # every number at 512 px (lead 2026-12-02: sheets and measurements at 512)
        a = np.asarray(Image.open(png).convert("RGB").resize((512, 512), Image.BILINEAR)).astype(np.float64)
        H, W = 512, 512
    lab = rgb2lab(a)
    L = lab[..., 0]
    C = np.hypot(lab[..., 1], lab[..., 2])
    Ls = ndimage.gaussian_filter(L, W / 80.0)
    t = _otsu(Ls)
    dark = Ls < t
    r = {"notan_gap": float(Ls[~dark].mean() - Ls[dark].mean()) if 0 < dark.mean() < 1 else 0.0,
         "dark_share": float(dark.mean()), "p5": float(np.percentile(L, 5)), "p95": float(np.percentile(L, 95)),
         "c45": float((C > 45).mean()), "medC": float(np.median(C))}
    cj = png + ".claim.json"
    idp = png + ".ids.png"
    if os.path.exists(cj):
        c = json.load(open(cj))
        r["family"] = (c.get("light_key") or {}).get("family")
        r["renderer"] = c.get("renderer")
        if os.path.exists(idp):
            I = np.asarray(Image.open(idp).convert("L").resize((W, H), Image.NEAREST)).astype(int)
            hz = c.get("horizon")
            if hz is not None and r["family"] and not r["family"].startswith("interior"):
                rows = np.arange(H)[:, None] * np.ones((1, W))
                up, dn = (I == 0) & (rows < hz * H), (I == 0) & (rows > hz * H + 2)
                if up.sum() > 50 and dn.sum() > 50:
                    r["sky_ground"] = float(np.median(L[up]) - np.median(L[dn]))
            sub = c.get("subject")
            if sub:
                S = np.isin(I, sub["ids"])
                if S.sum() > 30:
                    Y = a @ np.array([.299, .587, .114])
                    Ys = ndimage.gaussian_filter(Y, 2.0)
                    rr = 6   # 6 px at 512
                    inner = S & ~ndimage.binary_erosion(S, iterations=rr)
                    outer = ndimage.binary_dilation(S, iterations=rr) & ~S
                    k = 2 * rr + 3
                    num = ndimage.uniform_filter(np.where(inner, Ys, 0.), k)
                    den = ndimage.uniform_filter(inner.astype(float), k)
                    ok = outer & (den > 1e-3)
                    if ok.sum() > 8:
                        d = np.abs(Ys[ok] - num[ok] / den[ok])
                        r["ring"] = float((d >= 60).mean())
                    Lq = ndimage.gaussian_filter(L, W / 40.0)
                    Lb = ndimage.gaussian_filter(L, W / 10.0)
                    Cn = np.abs(Lq - Lb)
                    near = ndimage.binary_dilation(S, iterations=16)
                    cs = np.percentile(Cn[near], 95)
                    if cs > 1:
                        r["comp"] = float(np.percentile(Cn[~near], 99.5) / cs) if (~near).sum() > 100 else 0.0
    return r


def summarize(rows):
    keys = ["notan_gap", "dark_share", "p5", "p95", "c45", "medC", "sky_ground", "ring", "comp"]
    out = {}
    for k in keys:
        v = [x[k] for x in rows if k in x]
        if v:
            out[k] = round(float(np.mean(v)), 3)
    gaps = [(x["notan_gap"] >= (20 if x.get("family") in NIGHT else 25)) for x in rows]
    out["gap_ok"] = round(float(np.mean(gaps)), 3) if gaps else None
    out["split_5050"] = round(float(np.mean([.42 <= x["dark_share"] <= .58 for x in rows])), 3)
    out["c45_ok"] = round(float(np.mean([x["c45"] <= .15 for x in rows])), 3)
    out["ring_ok"] = round(float(np.mean([x["ring"] >= .6 for x in rows if "ring" in x])), 3) if any("ring" in x for x in rows) else None
    out["comp_ok"] = round(float(np.mean([x["comp"] < .7 for x in rows if "comp" in x])), 3) if any("comp" in x for x in rows) else None
    sg = [x["sky_ground"] for x in rows if "sky_ground" in x]
    out["sky_lighter"] = round(float(np.mean([v > 0 for v in sg])), 3) if sg else None
    out["n"] = len(rows)
    return out


def main():
    args = sys.argv[1:]
    js = None
    if "--json" in args:
        i = args.index("--json")
        js = args[i + 1]
        args = args[:i] + args[i + 2:]
    allr = {}
    for d in args:
        rows = {}
        for p in sorted(glob.glob(os.path.join(d, "*.png"))):
            if p.endswith(".ids.png"):
                continue
            rows[os.path.basename(p)] = measure(p)
        allr[d] = rows
        print(d, json.dumps(summarize(list(rows.values()))))
    if js:
        json.dump(allr, open(js, "w"), indent=1)


if __name__ == "__main__":
    main()
