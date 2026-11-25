"""Coverage of the visual-rhetoric lexicon (pydraw/mood.py) over an independent list of mood words
(bench/mood_words.txt, written before the WordNet expansion), plus false-positive rate on GenEval prompts.
    PYTHONPATH=. python bench/mood_coverage.py"""
import json, re
from pydraw import mood
from pydraw.understanding import parse

import sys
src = sys.argv[1] if len(sys.argv) > 1 else "bench/mood_words.txt"
words = [l.strip() for l in open(src) if l.strip() and not l.startswith("#")]
words = list(dict.fromkeys(words))
res = {"hand": [], "wordnet": [], "context": [], "missed": []}
for w in words:
    h = mood.lookup(w)
    if not h:
        d = mood.detect("a %s" % w)   # hyphenated forms ("post-apocalyptic")
        h = (d[0][1], d[0][2], d[0][3]) if d and d[0][3] != "context" else None
    if h and h[2] == "hand":
        res["hand"].append((w, h[0]))
    elif h:
        res["wordnet"].append((w, h[0], h[2]))
    elif w in mood.CONTEXTUAL:
        res["context"].append((w, mood.CONTEXTUAL[w]))
    else:
        res["missed"].append(w)
n = len(words)
print("mood word list: %d words" % n)
for k in ("hand", "wordnet", "context", "missed"):
    print("  %-8s %3d (%.0f%%)" % (k, len(res[k]), 100 * len(res[k]) / n))
print("covered (any): %.0f%%" % (100 * (n - len(res["missed"])) / n))
print("wordnet-only hits:", ", ".join("%s->%s(%s)" % x for x in res["wordnet"]))
print("context-only (need a setting noun after them):", ", ".join("%s->%s" % x for x in res["context"]))
print("missed:", ", ".join(res["missed"]))

# how often did the parser drop these words before? (in a neutral frame)
dropped = sum(1 for w in words if w in parse("a %s house" % w, [])["unknown"])
print("parser dropped %d/%d of them in 'a <word> house'" % (dropped, n))

# false positives: GenEval prompts are neutral (objects, counts, colours, positions)
P = [json.loads(l)["prompt"] for l in open("bench_geneval.jsonl")]
fp = [(p, mood.compose_mood(p)["words"]) for p in P if mood.compose_mood(p)]
print("GenEval prompts with a mood: %d/%d" % (len(fp), len(P)))
for p, w in fp[:20]:
    print("   ", p, "->", w)
st = {k: len(v) for k, v in res.items()}
st["n"] = n
st["lexicon_hand"] = len(mood.LEX)
st["lexicon_wordnet"] = len(mood._wn_expand())
st["geneval_fp"] = len(fp)
json.dump(dict(stats=st, **res), open(src.replace(".txt", "_coverage.json"), "w"), indent=0)
