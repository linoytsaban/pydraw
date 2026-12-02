"""wave 20 body lane: pose statistics of the figures body2d draws for a prompt list, against the reference ranges
(research 20 copy_people.md pose_stats: 13 reference figures vs pydraw's 12 before).

    PYTHONPATH=. python bench/body_measure.py LIST.txt [--size 512] [--seeds 0,1]
Per figure, from inst.body2d_claim landmarks (canvas px): torso tilt (neck->pelvis vs vertical), elbow / knee bend
(180 - joint angle), near/far limb difference, heads tall (stature / head), head over feet, coverage (share of the
prompts' people drawn by body2d)."""
import json
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
REF = dict(tilt=34, elbow=30, knee=27, nf=18)      # copy_people.md pose_stats (references)
OLD = dict(tilt=0.7, elbow=15, knee=14, nf=7)      # pydraw before (same table)


def ang(a, b, c):
    v1 = (a[0] - b[0], a[1] - b[1])
    v2 = (c[0] - b[0], c[1] - b[1])
    n = math.hypot(*v1) * math.hypot(*v2) or 1.0
    return math.degrees(math.acos(max(-1, min(1, (v1[0] * v2[0] + v1[1] * v2[1]) / n))))


def stats(c):
    J = c["J"]
    tilt = math.degrees(math.atan2(abs(J["neck"][0] - J["pelvis"][0]), abs(J["pelvis"][1] - J["neck"][1]) + 1e-6))
    el = [180 - ang(J["sh_" + s], J["el_" + s], J["wr_" + s]) for s in "nf"]
    kn = [180 - ang(J["hip_" + s], J["kn_" + s], J["an_" + s]) for s in "nf"]
    nf = (abs(el[0] - el[1]) + abs(kn[0] - kn[1])) / 2
    hl = math.hypot(J["crown"][0] - J["chin"][0], J["crown"][1] - J["chin"][1])
    ys = [v[1] for v in J.values()]
    return dict(verb=c["verb"], act=c.get("act"), tilt=tilt, elbow=sum(el) / 2, knee=sum(kn) / 2, nf=nf,
                heads=(max(ys) - min(ys)) / max(hl, 1e-6), hpx=hl)


def from_claims(path):
    """stats from a claims.jsonl written by bench/body_sheet.py prompts (PYDRAW_BODY_CLAIMS)"""
    import statistics as st
    rows = [stats(json.loads(l)) for l in open(path) if l.strip()]
    m = lambda k: st.mean(r[k] for r in rows)
    print("figures: %d" % len(rows))
    for k in ("tilt", "elbow", "knee", "nf"):
        print("%-6s mean %5.1f   (references %s, pydraw before %s)" % (k, m(k), REF[k], OLD[k]))
    print("heads tall (bbox / head) median %.2f" % st.median(r["heads"] for r in rows))
    by = {}
    for r in rows:
        by.setdefault(r["verb"], []).append(r)
    for v, rs in sorted(by.items()):
        print("  %-12s n=%d tilt %5.1f knee %5.1f elbow %5.1f nf %5.1f" % (v, len(rs), st.mean(r["tilt"] for r in rs),
              st.mean(r["knee"] for r in rs), st.mean(r["elbow"] for r in rs), st.mean(r["nf"] for r in rs)))


def main():
    a = sys.argv[1:]
    if a[0] == "--claims":
        return from_claims(a[1])
    lst = a[0]
    size = int(a[a.index("--size") + 1]) if "--size" in a else 512
    seeds = [int(x) for x in a[a.index("--seeds") + 1].split(",")] if "--seeds" in a else [0]
    os.environ["PYDRAW_EXP"] = "fig2d=1,body2d=1"
    from pydraw import plot
    from pydraw.figure import body
    P = [l.strip() for l in open(lst) if l.strip() and not l.startswith("#")]
    rows, drawn, people = [], 0, 0
    for p in P:
        for s in seeds:
            body.LAST.clear()
            im = plot(p, seed=s, size=size)
            n_people = sum(1 for t in im.trace if t.startswith("compose: draw person") or "person" in t[:40]) or 1
            people += 1
            if body.LAST:
                drawn += 1
            for c in body.LAST:
                r = stats(c)
                r["prompt"] = p[:50]
                r["seed"] = s
                rows.append(r)
    out = os.path.join("out", "wave20_body", "measure_%s.json" % os.path.basename(lst).split(".")[0])
    json.dump(rows, open(out, "w"), indent=1)
    import statistics as st
    m = lambda k: st.mean(r[k] for r in rows) if rows else float("nan")
    print("prompts with a body2d figure: %d / %d (renders)" % (drawn, people))
    print("figures: %d" % len(rows))
    for k in ("tilt", "elbow", "knee", "nf"):
        print("%-6s mean %5.1f   (references %s, pydraw before %s)" % (k, m(k), REF[k], OLD[k]))
    print("heads tall (bbox / head) median %.2f, head px median %.1f" % (st.median(r["heads"] for r in rows), st.median(r["hpx"] for r in rows)))
    by = {}
    for r in rows:
        by.setdefault(r["verb"], []).append(r)
    for v, rs in sorted(by.items()):
        print("  %-12s n=%d tilt %5.1f knee %5.1f elbow %5.1f" % (v, len(rs), st.mean(r["tilt"] for r in rs),
                                                             st.mean(r["knee"] for r in rs), st.mean(r["elbow"] for r in rs)))


if __name__ == "__main__":
    main()
