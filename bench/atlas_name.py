"""Open-ended naming for an atlas run: the judge names the main subject without a hint.
    python bench/atlas_name.py atlas_v12   -> adds name_ok / answers to atlas.json"""
import json, os, sys, re
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from judge import Judge
d = os.path.join(HERE, "runs", sys.argv[1])
A = json.load(open(os.path.join(d, "atlas.json")))
meta = json.load(open(os.path.join(d, "render.json")))
jobs = meta["jobs"]
J = Judge()
q = "What is the main subject of this picture? Answer with the most specific common name, one to three words."
imgs = [Image.open(os.path.join(d, "img", "%s_%d.png" % (n.replace(" ", "_"), s))).convert("RGB") for n, s in jobs]
ans = J.short([(im, q) for im in imgs], max_new=8)

def stem(w):
    return re.sub(r"(es|s)$", "", w)

def match(name, a):
    a = re.sub(r"[^a-z ]", " ", a.lower())
    aw = {stem(w) for w in a.split()}
    nw = [stem(w) for w in name.replace("-", " ").split()]
    return all(w in aw for w in nw) or stem(name.replace(" ", "")) in {stem(x) for x in a.split()} or name.replace(" ", "") in a.replace(" ", "")

per = {}
for (n, s), a in zip(jobs, ans):
    per.setdefault(n, []).append(a)
for r in A["rows"]:
    r["answers"] = per[r["name"]]
    r["name_ok"] = sum(match(r["name"], a) for a in per[r["name"]]) / len(per[r["name"]])
A["summary"]["name_ok"] = sum(r["name_ok"] for r in A["rows"]) / len(A["rows"])
json.dump(A, open(os.path.join(d, "atlas.json"), "w"), indent=1)
print(json.dumps(A["summary"]))
