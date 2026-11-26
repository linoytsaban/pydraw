"""Meaning coverage: what fraction of a prompt's meaning reaches the scene (parse + mood), per hand-written expectations.
    PYTHONPATH=. python bench/lang_meaning.py bench/lang/dev.txt [--out out.json] [--show]
Expectation kinds (see bench/lang/heldout.txt header):
  ent N          some entity's concept / prompt word is N
  count N k|a-b  that entity's count is k (or within a..b)
  neg N          N is negated (scene["negated"] or an absent part) and no entity N is drawn
  mod N w        entity N carries w somewhere in its fields (colour, material, attrs, pose, imagine, actions, concept)
  shape/mat/part same check as mod (kept separate for per-kind recall)
  set V          V reaches the scene level (place, time, season, weather, room, features, mood words) or any entity
  rel A B        a relation or action links entities A and B (or B became part of A's derived concept)
Word match: a field token t matches w when t == w or t starts with w (w is written as a stem: glow, rust, stripe);
alternatives with "/" (harbor/harbour)."""
import json, re, sys


def toks(x):
    return re.findall(r"[a-z]+", json.dumps(x).lower()) if not isinstance(x, str) else re.findall(r"[a-z]+", x.lower())


def stem_ok(w, ts):
    for alt in w.split("/"):
        for t in ts:
            if t == alt or t.startswith(alt) or (len(alt) > 3 and alt.endswith("e") and t.startswith(alt[:-1])) \
                    or (alt.endswith("y") and t.startswith(alt[:-1] + "i")) or (len(t) > 3 and alt == t + "s"):
                return True
            if alt.endswith("f") and t.startswith(alt[:-1] + "v"):   # leaf -> leaves
                return True
    return False


def names(e):
    im = e.get("imagine") if isinstance(e.get("imagine"), dict) else {}
    return toks(e.get("concept", "")) + toks(e.get("word", "")) + toks(im.get("base", "")) + toks(im.get("skin_word", ""))


def props(scene, i):
    e = scene["entities"][i]
    ts = toks({k: v for k, v in e.items() if k not in ("word",) and v not in (None, False)})
    for a in scene.get("actions", []) or []:
        if a.get("subject") == i or a.get("object") == i:
            ts += toks(a.get("verb", ""))
    for w in scene.get("worn", []) or []:
        pass
    return ts


def scene_level(scene):
    keep = {k: scene.get(k) for k in ("place", "time", "season", "weather", "room", "style", "art", "features", "negated",
                                      "setting_words", "sim_fx")}
    ts = toks(keep)
    m = scene.get("mood") or {}
    for w in m.get("words", []):
        ts += toks(w[0]) + toks(w[1])
    return ts


def find(scene, n):
    return [i for i, e in enumerate(scene["entities"]) if stem_ok(n, names(e))]


def check(scene, ex):
    k, *a = ex.split()
    if k == "ent":
        return bool(find(scene, a[0]))
    if k == "count":
        lo, hi = (int(x) for x in a[1].split("-")) if "-" in a[1] else (int(a[1]), int(a[1]))
        return any(lo <= scene["entities"][i].get("count", 1) <= hi for i in find(scene, a[0]))
    if k == "neg":
        neg = toks(scene.get("negated", []))
        for i, e in enumerate(scene["entities"]):
            p = (e.get("attrs") or {}).get("parts") or {}
            neg += [t for q, v in p.items() if v is False or v == "none" for t in toks(q)]
            neg += toks((e.get("attrs") or {}).get("absent", []))
        return stem_ok(a[0], neg) and not find(scene, a[0])
    if k in ("mod", "shape", "mat", "part"):
        from pydraw.understanding import SIZES
        from pydraw.actions import VERBS
        for i in find(scene, a[0]):
            e = scene["entities"][i]
            if a[1] in SIZES and abs(e.get("size", 1.0) - 1.0) > .05 and (SIZES[a[1]] > 1) == (e["size"] > 1):
                return True   # size words reach the scene as a number
            for v in (a[1], a[1] + "ing", a[1] + "s"):   # verbs reach it as the pose / action they map to
                if v in VERBS and any(x and x in (e.get("pose"), (e.get("attrs") or {}).get("action")) for x in VERBS[v]):
                    return True
        return any(stem_ok(a[1], props(scene, i)) for i in find(scene, a[0]))
    if k == "set":
        from pydraw.understanding import SETTINGS
        for alt in a[0].split("/"):   # a setting word maps to a coarse place / time / weather (the world reads the word itself)
            for w in toks(scene.get("text", "")):
                if w.startswith(alt) and w in SETTINGS and scene.get(SETTINGS[w][0]) == SETTINGS[w][1]:
                    return True
            try:   # a place noun the language rules turned into a setting (hallway -> room, courtyard -> street)
                from pydraw.language import place_of, PHRASES
                if place_of(alt) and scene.get("place") == place_of(alt):
                    return True
                for a_, b_ in PHRASES:
                    if alt in a_ and stem_ok(" ".join(a_), [" ".join(toks(scene.get("text", "")))]) is not None \
                            and " ".join(a_) in " ".join(toks(scene.get("text", ""))) and b_[0] in SETTINGS \
                            and scene.get(SETTINGS[b_[0]][0]) == SETTINGS[b_[0]][1]:
                        return True
            except ImportError:
                pass
        ts = scene_level(scene)
        for e in scene["entities"]:
            ts += names(e)
        return stem_ok(a[0], ts)
    if k == "rel":
        A, B = find(scene, a[0]), find(scene, a[1])
        if A and not B and check(scene, "set " + a[1]):
            return True   # "a cabin by a frozen lake": the lake is the setting the thing stands in
        for r in scene.get("relations", []):
            if (r[0] in A and r[2] in B) or (r[0] in B and r[2] in A):
                return True
        for x in scene.get("actions", []) or []:
            s, o = x.get("subject"), x.get("object")
            if (s in A and o in B) or (s in B and o in A):
                return True
        for i in A:   # B grafted / carried as part of A's derived concept, or worn by A
            if stem_ok(a[1], toks(scene["entities"][i].get("concept", ""))):
                return True
        for j in B:
            w = scene["entities"][j].get("worn_on")
            if w is not None and w in A:
                return True
        return False
    raise ValueError(ex)


def load(path):
    out = []
    for line in open(path):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        p, ex = line.split("||")
        out.append((p.strip(), [x.strip() for x in ex.split(";") if x.strip()]))
    return out


def scene_of(p):
    import io, contextlib
    from pydraw.understanding import parse
    from pydraw import mood
    t = []
    with contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
        s = parse(p, t)
        mood.apply(s, p, t)
    return s, t


def run(path):
    rows = []
    for p, exs in load(path):
        s, t = scene_of(p)
        res = [(ex, check(s, ex)) for ex in exs]
        rows.append(dict(prompt=p, res=res, unknown=s.get("unknown", []),
                         ents=["%s x%d" % (e["concept"], e.get("count", 1)) for e in s["entities"]]))
    return rows


def summary(rows):
    kinds = {}
    for r in rows:
        for ex, ok in r["res"]:
            k = ex.split()[0]
            a, b = kinds.get(k, (0, 0))
            kinds[k] = (a + ok, b + 1)
    tot = sum(a for a, _ in kinds.values()), sum(b for _, b in kinds.values())
    unk = sum(len(r["unknown"]) for r in rows)
    return tot, kinds, unk


if __name__ == "__main__":
    rows = run(sys.argv[1])
    tot, kinds, unk = summary(rows)
    if "--show" in sys.argv:
        for r in rows:
            miss = [ex for ex, ok in r["res"] if not ok]
            print("%s\n    ents=%s unknown=%s\n    MISS: %s" % (r["prompt"], r["ents"], r["unknown"], "; ".join(miss) or "-"))
    print("meaning reached: %d/%d = %.1f%%   explicit unknown words: %d" % (tot[0], tot[1], 100 * tot[0] / tot[1], unk))
    print("  " + "  ".join("%s %d/%d" % (k, a, b) for k, (a, b) in sorted(kinds.items())))
    if "--out" in sys.argv:
        json.dump(dict(rows=rows, total=tot, kinds=kinds, unknown=unk), open(sys.argv[sys.argv.index("--out") + 1], "w"), indent=1)
