"""Noun-breadth benchmark: the most frequent concrete English nouns (WordNet sense counts from SemCor), split into a
dev half (may be looked at while building families) and a FROZEN held-out half (only aggregate numbers are ever
read). Pure data selection; regenerate with `python bench/nouns.py` (deterministic)."""
import json, random, sys
from nltk.corpus import wordnet as wn

ROOTS = {"organism.n.01", "artifact.n.01", "food.n.02", "food.n.01", "natural_object.n.01", "plant_part.n.01"}
BAD = {"person.n.01", "body_part.n.01", "abstraction.n.06", "animal_product.n.01", "material.n.01", "substance.n.07",
       "microorganism.n.01", "structure.n.01" and "", "facility.n.01", "way.n.06", "area.n.05", "document.n.01",
       "medicine.n.02", "drug.n.01", "commodity.n.01", "fabric.n.01", "system.n.01", "measuring_instrument.n.01" and ""}


def main():
    seen, out = set(), []
    for s in wn.all_synsets("n"):
        lem = [l for l in s.lemmas() if "_" not in l.name() or l.name().count("_") == 1]
        if not lem:
            continue
        l0 = max(lem, key=lambda l: l.count())
        w = l0.name().replace("_", " ").lower()
        if not w.isascii() or not w.replace(" ", "").isalpha() or w in seen:
            continue
        if wn.synsets(l0.name(), "n")[0] != s:   # only a word's most common sense
            continue
        paths = s.hypernym_paths()
        names = {x.name() for p in paths for x in p}
        if not (names & ROOTS) or (names & BAD):
            continue
        cnt = sum(l.count() for l in s.lemmas())
        if cnt < 2:
            continue
        seen.add(w)
        out.append((cnt, w, s.name()))
    out.sort(reverse=True)
    out = out[:1200]
    rng = random.Random(1234)
    rng.shuffle(out)
    dev = sorted(out[:400], key=lambda x: -x[0])
    held = sorted(out[400:], key=lambda x: -x[0])
    json.dump({"dev": [[w, s] for c, w, s in dev], "heldout": [[w, s] for c, w, s in held]}, open("bench/nouns.json", "w"), indent=0)
    print(len(dev), len(held))
    print([w for c, w, s in dev[:80]])


if __name__ == "__main__":
    main()
