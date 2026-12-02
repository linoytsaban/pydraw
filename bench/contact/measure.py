"""Contact numbers from the render traces (-v logs) of bench/contact/render.py.
usage: python bench/contact/measure.py DIR [DIR2 ...]
Per prompt: rider offset |rider.x - mount.x| / mount.w (phys-001: 0), held thing size / holder stature (phys-023 table),
ground-bound things lifted (phys-003), contact errors (fist -> grip / rope / handle, px at layout scale), person:animal
height ratio vs the true ratio (persp-033), max ground-line spread inside a group (comp-007)."""
import glob
import os
import re
import sys

ROW = re.compile(r"^layout: ([a-z ]+)#(\d+)\(x=(-?[\d.]+) y=(-?[\d.]+) h=([\d.]+) d=([\d.]+)(?: (\w+) ([a-z ]+))?\)")
REAL = {"dog": .62, "cat": .36, "horse": 1.75, "cow": 1.55, "sheep": .95, "elephant": 3.1, "person": 1.75}


def rows(log):
    out = []
    for l in open(log):
        m = ROW.match(l.strip())
        if m:
            c, k, x, y, h, d, rel, host = m.groups()
            out.append(dict(c=c, k=int(k), x=float(x), y=float(y), h=float(h), d=float(d), rel=rel, host=host))
    return out


def measure(log):
    R = rows(log)
    txt = open(log).read()
    m = {}
    for r in R:
        if r["c"] == "person" and r["rel"] == "on" and r["host"] in ("horse", "pony", "donkey", "camel", "elephant"):
            h = next((o for o in R if o["c"] == r["host"]), None)
            if h:
                m["rider_off"] = abs(r["x"] - h["x"]) / max(1, h["h"] * 1.25)
    errs = [float(e) for e in re.findall(r"err=([\d.]+)px", txt)]
    if errs:
        m["contact_err_max"] = max(errs)
    held = re.findall(r"held at true size \([\d.]+ -> [\d.]+ px, ([\d.]+) of stature\)", txt)
    if held:
        m["held_ratio"] = float(held[0])
    if "wagon held by" in txt or "-> holding" in txt and "wagon" in txt:
        m["wagon_lifted"] = 1
    elif "wagon" in txt:
        m["wagon_lifted"] = 0
    ps = [r for r in R if r["c"] == "person"]
    an = [r for r in R if r["c"] in REAL and r["c"] != "person"]
    if ps and an:
        p, a = ps[0], an[0]
        m["ratio_err"] = (a["h"] / p["h"]) / (REAL[a["c"]] / 1.75)
    if len(ps) >= 2:
        m["group_dy"] = max(r["y"] for r in ps) - min(r["y"] for r in ps)
    return m


def main(dirs):
    keys = ["rider_off", "contact_err_max", "held_ratio", "wagon_lifted", "ratio_err", "group_dy"]
    for d in dirs:
        print("==", d)
        print("%-6s " % "id" + " ".join("%15s" % k for k in keys))
        for log in sorted(glob.glob(os.path.join(d, "*.log"))):
            m = measure(log)
            print("%-6s " % os.path.basename(log)[:3] + " ".join("%15s" % ("%.3f" % m[k] if k in m else "-") for k in keys))


if __name__ == "__main__":
    main(sys.argv[1:])
