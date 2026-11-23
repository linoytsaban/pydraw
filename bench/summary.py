"""Collect all judged runs into one table (and JSON for the report page)."""
import json, os, glob
HERE = os.path.dirname(os.path.abspath(__file__))
rows = []
for d in sorted(glob.glob(os.path.join(HERE, "runs", "*"))):
    name = os.path.basename(d)
    sp, rp = os.path.join(d, "scores.json"), os.path.join(d, "render.json")
    if not os.path.exists(sp) or name.startswith(("aes_", "_code", "wip")):
        continue
    s = json.load(open(sp))
    r = json.load(open(rp)) if os.path.exists(rp) else {}
    g = s.get("geneval", {})
    dv = s.get("diverse", {})
    pa = s.get("parti", {})
    rows.append(dict(name=name, rules=r.get("rules"), loc=r.get("loc"), concepts=r.get("concepts"),
                     geneval=g.get("overall"), per_tag=g.get("per_tag"), fp=s.get("false_positive"),
                     diverse_dev=dv.get("dev", {}).get("align"), diverse_heldout=dv.get("heldout", {}).get("align"),
                     parti=pa.get("vqascore"), aes_geneval=s.get("geneval_aesthetic"),
                     aes_diverse=(dv.get("dev", {}).get("aesthetic", 0) + dv.get("heldout", {}).get("aesthetic", 0)) / 2 if dv else None,
                     aes_parti=pa.get("aesthetic"),
                     secs=(sum(x["secs"] for x in r.get("results", [])) / max(1, len(r.get("results", [])))) if r.get("results") else None))
json.dump(rows, open(os.path.join(HERE, "summary.json"), "w"), indent=1)
f = lambda v, p=3: ("%.*f" % (p, v)) if isinstance(v, (int, float)) else "-"
print("%-10s %6s %6s %5s | %7s %6s %6s %6s | %5s %5s %5s" % ("version", "rules", "loc", "conc", "geneval", "divDev", "divHO", "parti", "aesG", "aesD", "aesP"))
for r in rows:
    print("%-10s %6s %6s %5s | %7s %6s %6s %6s | %5s %5s %5s" % (r["name"], r["rules"], r["loc"], r["concepts"], f(r["geneval"]), f(r["diverse_dev"]),
          f(r["diverse_heldout"]), f(r["parti"]), f(r["aes_geneval"], 2), f(r["aes_diverse"], 2), f(r["aes_parti"], 2)))
