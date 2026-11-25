"""CPU-only: how many WordNet noun leaves under animal / plant / artifact get at least one gloss-derived parameter
change from pydraw.gloss (the dictionary reader).
    python bench/gloss_coverage.py [--json out/wave11_gloss/coverage.json]
Counts per root: leaves, leaves drawable by a family (a family taxon on their hypernym path), leaves with >= 1 gloss
change, split by whether the leaf has its own hand taxon, and by kind of change (colour, pattern, size, parts / shape,
material, setting, resemblance)."""
import json, sys, random
from collections import Counter
from nltk.corpus import wordnet as wn
from pydraw3d.families import TAXA, FAMILIES, load_all
from pydraw import gloss, open_vocab as ov

load_all()
ROOTS = ["animal.n.01", "plant.n.02", "artifact.n.01"]


def kind_of(note):
    if "(colour of" in note:
        return "colour"
    if "(pattern" in note:
        return "pattern"
    if note.startswith("height"):
        return "size"
    if "(habitat)" in note:
        return "setting"
    if "(material" in note or "(not glass" in note or "(glass)" in note or "(woven)" in note:
        return "material"
    if "(like " in note:
        return "resemblance"
    return "parts/shape"


def path_for(s):
    best = None
    for path in s.hypernym_paths():
        names = [x.name() for x in path]
        if not any(r in names for r in ov.PREFERRED_ROOTS) or ov._bad(names):
            continue
        hits = [n for n in names if n in TAXA]
        if not hits:
            continue
        sc = (len(hits), names.index(hits[-1]))
        if best is None or sc > best[0]:
            best = (sc, names)
    return best and best[1]


def main():
    out, rows = {}, []
    for root in ROOTS:
        r = wn.synset(root)
        leaves = sorted({s for s in r.closure(lambda s: s.hyponyms()) if not s.hyponyms()}, key=lambda s: s.name())
        n_draw = n_chg = n_own = n_chg_noown = n_draw_noown = n_vis = n_vis_noown = 0
        kinds, fams = Counter(), Counter()
        for s in leaves:
            names = path_for(s)
            if not names:
                continue
            full = {}
            for n in names:
                full.update(TAXA.get(n, {}))
            fam = full.get("family")
            if fam not in FAMILIES:
                continue
            lemma = s.lemma_names()[0].lower()
            own = s.name() in TAXA or lemma in TAXA
            n_draw += 1
            n_own += own
            n_draw_noown += not own
            base = {}
            for n in names:
                if n in TAXA and n != s.name():
                    base.update(TAXA[n])
            base["family"] = fam
            o, notes, _ = gloss.layer(lemma, s, names, TAXA, fam, base, FAMILIES[fam][2])
            if o:
                n_chg += 1
                n_chg_noown += not own
                fams[fam] += 1
                ks = {kind_of(x) for x in notes}
                for k in ks:
                    kinds[k] += 1
                # visible in a single-object picture: anything but height alone (the camera frames the object)
                if ks - {"size"}:
                    n_vis += 1
                    n_vis_noown += not own
                rows.append((root, s.name(), fam, own, s.definition(), notes))
        out[root] = dict(leaves=len(leaves), drawable=n_draw, with_own_taxon=n_own, gloss_changed=n_chg,
                         changed_share_of_drawable=round(n_chg / max(n_draw, 1), 3),
                         no_own_taxon=n_draw_noown, gloss_changed_no_own_taxon=n_chg_noown,
                         changed_share_no_own_taxon=round(n_chg_noown / max(n_draw_noown, 1), 3),
                         non_size_changed=n_vis, non_size_changed_no_own_taxon=n_vis_noown,
                         non_size_share_no_own_taxon=round(n_vis_noown / max(n_draw_noown, 1), 3),
                         by_kind=dict(kinds.most_common()), by_family=dict(fams.most_common(12)))
        print(root, json.dumps(out[root]), flush=True)
    keys = ("leaves", "drawable", "gloss_changed", "no_own_taxon", "gloss_changed_no_own_taxon", "non_size_changed_no_own_taxon")
    tot = {k: sum(out[r][k] for r in ROOTS) for k in keys}
    tot["changed_share_of_drawable"] = round(tot["gloss_changed"] / tot["drawable"], 3)
    tot["changed_share_no_own_taxon"] = round(tot["gloss_changed_no_own_taxon"] / tot["no_own_taxon"], 3)
    tot["non_size_share_no_own_taxon"] = round(tot["non_size_changed_no_own_taxon"] / tot["no_own_taxon"], 3)
    out["total"] = tot
    print("total", json.dumps(tot))
    if "--json" in sys.argv:
        json.dump(dict(summary=out, sample=random.Random(0).sample(rows, min(400, len(rows)))),
                  open(sys.argv[sys.argv.index("--json") + 1], "w"), indent=1)


if __name__ == "__main__":
    main()
