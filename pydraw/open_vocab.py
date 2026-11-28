"""Open vocabulary: any concrete English noun becomes a drawable concept through WordNet + generator families.

rule: a noun with no hand-made concept is looked up in WordNet (a dictionary of "is-a" links, plain data). Its
hypernym path (wombat -> marsupial -> mammal -> animal -> organism) is matched against the taxonomy of generator
families (pydraw3d.families.TAXA); every taxon on the path contributes parameters, general first, specific last.
The resulting concept is registered on the fly: the 3D renderer builds the family model, the pixel renderer
draws the same model as a toon-lit sprite. Every use is logged in the trace.
"""
import re

_CACHE = {}
ENABLED = [True]

# words that are nouns in WordNet but in prompts are framing / layout / colour / abstract words
STOP = set("""
photo photograph picture image painting drawing illustration render rendering view front back side top bottom left
right middle center centre background foreground scene style day night time close closeup shot art artwork colour color
shape pair group lot bunch couple kind sort type piece set row line edge corner part half lots number one two three
four five six seven eight nine ten dozen detail details texture pattern light shadow sunlight sunset sunrise dawn dusk
morning evening afternoon noon midnight summer winter spring autumn fall weather sky ground floor wall air water land
world earth sea ocean field grass sand snow rain fog mist cloud clouds space distance way thing things object objects
stuff something someone anyone everyone nobody people person man woman boy girl child kid baby lady gentleman guy
camera lens angle perspective portrait landscape cartoon comic sketch watercolor watercolour oil pixel pixels anime
style realistic photorealistic high quality resolution 4k 8k hd hdr detailed beautiful cute
use while end start beginning middle surface inside outside top underside bit amount size height width length depth
patch patches stripe stripes face faces icon icons system portrayal quarters quarter shoulder band dive poker
diagram symbol logo emoji text word words letter letters sign mood feeling atmosphere theme concept idea design scenery setting environment place area region location spot
""".split())

PREFERRED_ROOTS = ("crystal.n.01", "remains.n.01", "beverage.n.01", "organism.n.01", "artifact.n.01", "food.n.02", "food.n.01", "natural_object.n.01",
                   "plant_part.n.01", "geological_formation.n.01", "imaginary_being.n.01", "solid.n.03")
BAD_PATH = ("geological_formation.n.01", "clothing.n.01", "jewelry.n.01", "adornment.n.01", "headdress.n.01",
            "animal_product.n.01", "abstraction.n.06", "body_part.n.01", "person.n.01", "fabric.n.01",
            "material.n.01", "substance.n.07", "piece_of_cloth.n.01", "garment.n.01")


def _bad(names):
    """rule: a path through a non-object node is rejected, except that food and drink (which WordNet files under
    substance / matter, and drinks under helping, a measure) stay drawable."""
    edible = "food.n.01" in names or "food.n.02" in names or "beverage.n.01" in names
    gem = "gem.n.02" in names or "crystal.n.01" in names or "gem.n.01" in names
    return any(b in names for b in BAD_PATH if not ((edible and b in ("substance.n.07", "material.n.01", "abstraction.n.06"))
                                                    or (gem and b in ("jewelry.n.01", "adornment.n.01", "material.n.01", "substance.n.07"))))


def _wn():
    try:
        from nltk.corpus import wordnet as wn
        wn.synsets("dog")
        return wn
    except Exception:
        return None


def _counts(wn, lemma):
    tot = {}
    for pos in ("n", "v", "a", "s", "r"):
        c = 0
        for s in wn.synsets(lemma, pos):
            for l in s.lemmas():
                if l.name().lower() == lemma:
                    c += l.count()
        tot[pos] = c
    return tot


def _choose(wn, lemma, TAXA):
    """Best (sense, path, hits) for a lemma, or None."""
    syns = wn.synsets(lemma, "n")[:4]
    if not syns:
        return None
    def cnt(s):
        return sum(l.count() for l in s.lemmas() if l.name().lower() == lemma)
    order = sorted(range(len(syns)), key=lambda i: (-cnt(syns[i]), i))
    best = None
    for rank, i in enumerate(order):
        s = syns[i]
        if rank == 0 and cnt(s) > 0 and all(_bad([b.name() for b in path]) for path in s.hypernym_paths()):
            return None   # rule: the word's main sense is a landscape / garment / person / material: not an object
        if rank > 0 and i > 1 and cnt(s) == 0:
            break   # rule: never fall through to a rare sense ("hill" must not become an artificial mound)
        for path in s.hypernym_paths():
            names = [x.name() for x in path]
            if not any(r in names for r in PREFERRED_ROOTS):
                continue
            if _bad(names):
                continue
            hits = [n for n in names if n in TAXA]
            if not hits or "family" not in {k for n in hits for k in TAXA[n]}:
                continue
            depth = names.index(hits[-1])
            score = (depth - 3 * rank, -rank)
            if best is None or score > best[0]:
                best = (score, s, names, hits)
        if best is not None and rank >= 0 and best[1] is s:
            break   # rule: the most frequent sense that has any family wins; deeper paths only break ties within it
    return best and best[1:]


def _pinned(wn, lemma, TAXA):
    """rule: a word-level taxon may pin its WordNet sense (taxon("skunk", synset="skunk.n.04")); its path then
    supplies the ancestors' parameters."""
    e = TAXA.get(lemma)
    if not e or not e.get("synset"):
        return None
    try:
        s = wn.synset(e["synset"])
    except Exception:
        return None
    best = max(s.hypernym_paths(), key=lambda p: sum(x.name() in TAXA for x in p))
    names = [x.name() for x in best]
    return s, names, [n for n in names if n in TAXA]


def _plural(word):
    if word.endswith("y") and word[-2:-1] not in "aeiou":
        return word[:-1] + "ies"
    if word.endswith(("s", "x", "z", "ch", "sh")):
        return word + "es"
    return word + "s"


def resolve(word, CONCEPTS, trace=None, strict=False):
    """word: a lower-case noun (maybe plural, maybe two words). Returns (concept name, implied colour, plural) or None.
    strict: only when a taxon sits close to the word (the word itself or <= 2 links up), i.e. the family really
    knows this kind of thing; used before the stand-in lexicon so specific generators beat stand-ins."""
    if not ENABLED[0]:
        return None
    if strict:
        r = resolve(word, CONCEPTS, trace)
        if r is None or r[0] not in CONCEPTS or "open_vocab" not in CONCEPTS[r[0]]:
            return r if (r and r[0] in CONCEPTS and "open_vocab" not in CONCEPTS[r[0]]) else None
        return r if CONCEPTS[r[0]]["open_vocab"]["specific"] else None
    key = word
    if key in _CACHE:
        hit = _CACHE[key]
        return hit
    _CACHE[key] = None
    if not re.fullmatch(r"[a-z][a-z \-]{2,}", word) or word in STOP or word.split(" ")[-1] in STOP:
        return None
    if word.endswith("s") and word[:-1] in STOP and __import__("os").environ.get("PYDRAW_LANG_OFF", "").find("stopplural") < 0:
        return None   # rule (language shift 2): "wooden floors" / "walls" are framing words too, plural or not
    wn = _wn()
    if wn is None:
        return None
    from pydraw3d.families import TAXA, FAMILIES, load_all, aspect_of, build, META
    load_all()
    from pydraw3d.families import TAXA as _T
    w_ = word.replace(" ", "_")
    lemma = wn.morphy(w_, wn.NOUN)
    if lemma is None:
        # rule: words WordNet lacks (quokka, axolotl) can still be taught directly as word-level taxa
        sing = word[:-1] if word.endswith("s") and word[:-1] in _T else word
        if sing in _T and _T[sing].get("family") in FAMILIES:
            _register_word(sing, _T[sing], CONCEPTS)
            res = (sing, None, sing != word)
            _CACHE[key] = res
            return res
        return None
    lemma = lemma.replace("_", " ")
    if lemma == word and word.endswith("s") and (TAXA.get(word[:-1]) or {}).get("synset"):
        lemma = word[:-1]   # rule (shift 3): "marbles" is also the game; a word whose singular is pinned is its plural
    plural = lemma != word
    # rule: only words that are mostly nouns open a new concept ("has" -> have, "running", "red", "light" do not)
    n_ = _counts(wn, lemma.replace(" ", "_"))["n"]
    other = 0
    for pos in ("v", "a", "r"):
        lm = wn.morphy(w_, pos)
        if lm:
            other = max(other, sum(_counts(wn, lm)[q] for q in ((pos, "s") if pos == "a" else (pos,))))
    if other > max(2, 1.5 * n_) and lemma not in TAXA:
        return None
    ch = _pinned(wn, lemma, TAXA) or _choose(wn, lemma.replace(" ", "_"), TAXA)
    if ch is None:
        # rule: a word-level taxon with its own family is used even when WordNet's senses are unusable
        if lemma in TAXA and TAXA[lemma].get("family") in FAMILIES:
            _register_word(lemma, TAXA[lemma], CONCEPTS) if lemma not in CONCEPTS else None
            res = (lemma, None, plural)
            _CACHE[key] = res
            return res
        return None
    s, names, hits = ch
    merged = {}
    for n in names:
        if n in TAXA:
            merged.update(TAXA[n])
    if lemma in TAXA:
        merged.update(TAXA[lemma])
    if merged.get("alias"):
        a = merged["alias"]
        if a in CONCEPTS:
            res = (a, merged.get("implied"), plural)
            _CACHE[key] = res
            return res
    fam = merged.get("family")
    if fam not in FAMILIES:
        return None
    merged = _with_gloss(lemma, s, names, TAXA, fam, merged, FAMILIES)
    name = lemma
    if name not in CONCEPTS:
        _register(name, fam, merged, s, names, CONCEPTS, aspect_of, build)
    res = (name, None, plural)
    _CACHE[key] = res
    return res


def _with_gloss(lemma, s, names, TAXA, fam, merged, FAMILIES):
    """rule: between the ancestors' taxa and the word's own hand-written taxon sits what the dictionary itself says
    about the word (pydraw.gloss: gloss, lemma name, meronyms -> colours, pattern, parts, proportions, material,
    setting). Hand entries (the word's own synset or word taxon) still win, key by key."""
    from . import gloss
    if not gloss.ENABLED[0]:
        return merged
    own = (s.name(), lemma)
    base = {}
    for n in names:
        if n in TAXA and n not in own:
            base.update(TAXA[n])
    base["family"] = fam
    out, notes, _ = gloss.layer(lemma, s, names, TAXA, fam, base, FAMILIES[fam][2])
    if not out:
        return merged
    res = dict(base)
    res.update(out)
    for n in own:
        if n in TAXA:
            res.update(TAXA[n])
    res["family"] = fam
    res["_gloss"] = notes
    return res


def _register(name, fam, merged, s, names, CONCEPTS, aspect_of, build):
    from pydraw3d.models import MODELS
    height = float(merged.get("height", 1.0))
    aspect = aspect_of(fam, merged)
    flying = bool(merged.get("flying", False))
    animal = bool(merged.get("animal", "organism.n.01" in names and "plant.n.02" not in names))
    setting = merged.get("setting") or ("table" if height < .45 and not animal else "field")
    row = merged.get("row") or ("sky" if flying else "back" if height > 8 else "mid" if height > 1.4 else "front")
    col = merged.get("color")
    params = dict(merged)
    params["_word"] = name
    params["_synset"] = s.name()

    def model_fn(c, inst=None, _p=params, _f=fam):
        return build(_f, _p, c, inst)
    model_fn.family = fam

    def draw(cv, ctx, inst, _p=params, _f=fam, _a=aspect):
        if animal:
            # wave 15 (animals, knob crig): an open-vocabulary creature the creature rig knows ("robin", "stallion",
            # "crow", "puppy") is drawn by the rig instead of the 3D family sprite
            from .concepts.zz_creature import rig_draw
            if rig_draw(cv, ctx, inst):
                return
        from pydraw3d.sprite import render_sprite, blit
        from .kit import color_of
        c = color_of(inst)
        parts = build(_f, _p, c, inst)
        side = _a > 1.05 and animal
        yaw = (.45 if side else .25) * (-1 if getattr(inst, "facing", None) == "left" else 1)
        if side and getattr(inst, "facing", None) == "left":
            yaw += 3.14159
        spr, base_row = render_sprite(parts, _a, inst.h, yaw=yaw)
        blit(cv, spr, base_row, inst.x, inst.y)

    CONCEPTS[name] = dict(name=name, height=height, aspect=aspect, row=row, setting=setting, draw=draw, animal=animal,
                          on_top=float(merged.get("on_top", 1.0)), default_color=tuple(col) if col else None,
                          natural_colors=merged.get("natural_colors") or {}, flying=flying,
                          shadow=bool(merged.get("shadow", True)), plurals={name: _plural(name)},
                          open_vocab=dict(family=fam, synset=s.name(), path=[n for n in names if n in _taxa()], gloss=merged.get("_gloss", []),
                                          specific=name in _taxa() or any(n in _taxa() and not _taxa()[n].get("root") for n in names[-3:])))
    MODELS[name] = (model_fn, aspect)


def _register_word(name, entry, CONCEPTS):
    """A word-level taxon with no WordNet entry."""
    from pydraw3d.families import aspect_of, build

    class _S:
        def name(self):
            return name
    _register(name, entry["family"], dict(entry), _S(), [name], CONCEPTS, aspect_of, build)


def _taxa():
    from pydraw3d.families import TAXA
    return TAXA


def family_params(name):
    """(family name, merged taxon parameters) for a concept / word, or None (the WordNet is-a merge family_model uses)."""
    if not ENABLED[0]:
        return None
    wn = _wn()
    if wn is None:
        return None
    from pydraw3d.families import TAXA, FAMILIES, load_all
    load_all()
    if name in TAXA and TAXA[name].get("family") in FAMILIES:
        merged = dict(TAXA[name])
    else:
        lemma = name.replace(" ", "_")
        if not wn.synsets(lemma, "n"):
            return None
        ch = _pinned(wn, name, TAXA) or _choose(wn, lemma, TAXA)
        if ch is None:
            return None
        s, names, hits = ch
        if not any(n in TAXA and not TAXA[n].get("root") for n in names[-4:]) and name not in TAXA:
            return None   # rule: only a family that really knows this kind of thing (no root blobs for named concepts)
        merged = {}
        for n in names:
            if n in TAXA:
                merged.update(TAXA[n])
        if name in TAXA:
            merged.update(TAXA[name])
    fam = merged.get("family")
    if fam not in FAMILIES:
        return None
    return fam, merged


def family_model(name):
    """(model_fn, aspect) from the generator families for an existing hand-made concept that has no 3D model,
    or None. rule: the 3D renderer borrows a family model instead of falling back to pixel art."""
    fp = family_params(name)
    if fp is None:
        return None
    from pydraw3d.families import aspect_of, build
    fam, merged = fp
    asp = aspect_of(fam, merged)

    def model_fn(c, inst=None, _p=merged, _f=fam):
        # rule: a concept with no default colour takes its taxon's colour (not the family's generic default)
        return build(_f, _p, c if c is not None else _p.get("color"), inst)
    model_fn.family = fam
    return model_fn, asp
