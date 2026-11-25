"""Parse regression gate: GenEval + diverse prompts must parse to the same entity lists as the reference file.
    python bench/check_parse_regress.py --save   # write the reference (coordinator only)
    python bench/check_parse_regress.py          # compare"""
import json, sys
from pydraw.understanding import parse

P = [json.loads(l)["prompt"] for l in open("bench_geneval.jsonl")]
d = json.load(open("bench/diverse.json"))
P += [x if isinstance(x, str) else x.get("prompt") for x in (d if isinstance(d, list) else sum(d.values(), []))]
got = {p: [e["concept"] for e in parse(p, [])["entities"]] for p in P if p}
if "--save" in sys.argv:
    json.dump(got, open("bench/parse_ref.json", "w"), indent=0)
    print("saved", len(got))
else:
    ref = json.load(open("bench/parse_ref.json"))
    bad = [(p, ref[p], got[p]) for p in ref if got.get(p) != ref[p]]
    for p, a, b in bad[:30]:
        print("CHANGED:", p, a, "->", b)
    print("%d/%d prompts unchanged" % (len(ref) - len(bad), len(ref)))
    sys.exit(1 if bad else 0)
