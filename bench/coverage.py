"""CPU-only breadth check on bench/nouns.json: how each noun would be drawn.
  concept  = hand-made concept (or its synonym)      family = open-vocab generator family near the word
  generic  = only a root fallback (blob / creature)  standin = fallback lexicon stand-in    none = dropped
Usage: python bench/coverage.py [dev|heldout] [--list KIND]"""
import json, sys
from collections import Counter
from pydraw import CONCEPTS
from pydraw.understanding import match_noun


def kind_of(w):
    toks = w.split()
    hit, ln = match_noun(toks, 0, fallback=False)
    if hit and ln == len(toks):
        return "concept", hit[0]
    hit, ln = match_noun(toks, 0, fallback=True)
    if not hit or ln != len(toks):
        return "none", None
    c = CONCEPTS.get(hit[0], {})
    ov = c.get("open_vocab")
    if ov is None:
        return "standin", hit[0]
    if ov["family"] in ("blob", "creature") or not ov["specific"] and len(ov["path"]) <= 2:
        return "generic", hit[0]
    return "family:" + ov["family"], hit[0]


if __name__ == "__main__":
    split = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else "dev"
    nouns = json.load(open("bench/nouns.json"))[split]
    res = [(w, *kind_of(w)) for w, s in nouns]
    cnt = Counter(k.split(":")[0] for w, k, c in res)
    fam = Counter(k for w, k, c in res if k.startswith("family"))
    n = len(res)
    print(split, n, {k: "%.3f" % (v / n) for k, v in cnt.most_common()})
    print("families:", dict(fam.most_common()))
    if "--list" in sys.argv:
        want = sys.argv[sys.argv.index("--list") + 1]
        assert split == "dev", "held-out nouns are never listed"
        print([w for w, k, c in res if k == want or (want in ('generic', 'none', 'concept', 'standin') and k.startswith(want))])
