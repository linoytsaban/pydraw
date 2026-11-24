"""Per-image look ratings for two runs on all GenEval prompts, grouped by the scene place each run used.
    python bench/look_cmp.py RUN_A RUN_B"""
import sys, os, json, collections
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from judge import Judge
from PIL import Image
A, B = sys.argv[1], sys.argv[2]
P = [json.loads(l)["prompt"] for l in open(os.path.join(HERE, "..", "bench_geneval.jsonl"))]
J = Judge()
res = {}
for run in (A, B):
    ims = [Image.open(os.path.join(HERE, "runs", run, "geneval", "%03d.png" % i)).convert("RGB") for i in range(len(P))]
    res[run] = J.rating(ims)
meta = json.load(open(os.path.join(HERE, "runs", B, "render.json")))
place = {}
for r in meta["results"]:
    i = int(os.path.basename(r["path"])[:3])
    place[i] = r.get("place", "?")
json.dump(res, open(os.path.join(HERE, "runs", B, "look_cmp_%s.json" % A), "w"))
print("mean", A, "%.2f" % (sum(res[A]) / len(P)), B, "%.2f" % (sum(res[B]) / len(P)))
d = sorted(range(len(P)), key=lambda i: res[B][i] - res[A][i])
print("worst for", B)
for i in d[:25]:
    print("%.1f vs %.1f  %03d %s" % (res[B][i], res[A][i], i, P[i]))
