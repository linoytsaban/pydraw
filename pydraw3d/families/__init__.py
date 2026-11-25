"""Generator families: one parametric generator covers many nouns.

A FAMILY is a function (P, col, inst) -> [Part] that builds a model from numeric parameters P (leg length, neck,
ears, profile, ...). A TAXON maps a WordNet synset (e.g. "feline.n.01") or a plain word (e.g. "corgi") to a family
plus parameter overrides and real-world facts. Resolution walks the WordNet hypernym path from the root down to the
word and merges every taxon met on the way (general first, specific last), so a word nobody wrote an entry for still
inherits its ancestors' shape: "wombat" -> marsupial -> mammal -> quadruped defaults.

Pure code: the parameters and the taxonomy entries are hand-written; WordNet is used only as a dictionary of
"is-a" links. See FAMILIES.md for the contract.
"""
import importlib
import os
import pkgutil
import sys
import traceback

FAMILIES = {}   # name -> (fn, aspect) ; aspect = float or fn(P) -> float
TAXA = {}       # synset name ("canine.n.02") or word ("corgi") -> dict of params + meta (+ "family")

# keys that are facts about the concept (used by the parser / layout), not shape parameters
META = ("root", "synset", "alias", "implied", "height", "setting", "row", "animal", "flying", "color", "on_top", "shadow", "natural_colors")


class P(dict):
    """Parameter bag with attribute access; missing keys raise so typos are caught in testing.
    Parameters win over dict methods (a parameter may be called "keys" or "items")."""
    def __getattribute__(self, k):
        if not k.startswith("__") and dict.__contains__(self, k):
            return dict.__getitem__(self, k)
        return object.__getattribute__(self, k)

    def __getattr__(self, k):
        try:
            return self[k]
        except KeyError:
            raise AttributeError(k)

    def get(self, k, default=None):
        return dict.get(self, k, default)


def family(name, aspect=1.0, **defaults):
    """Register a generator family. `defaults` are the family's parameters (every parameter it reads must have one).
    aspect: width/height of the model, a float or a function of P."""
    def deco(fn):
        FAMILIES[name] = (fn, aspect, defaults)
        return fn
    return deco


def taxon(*keys, **kw):
    """Map WordNet synsets ("bovid.n.01") and/or words ("zebu") to a family + parameter overrides + facts.
    family="quadruped" selects the generator; any other key is a shape parameter or a META fact."""
    for k in keys:
        TAXA.setdefault(k, {}).update(kw)


_LOADED = [False]


def load_all():
    if _LOADED[0]:
        return
    _LOADED[0] = True
    from . import __path__ as pth
    for m in pkgutil.iter_modules(pth):
        try:
            importlib.import_module(__name__ + "." + m.name)
        except Exception:
            print("pydraw3d: failed to load families.%s\n%s" % (m.name, traceback.format_exc(limit=3)), file=sys.stderr)
    # rule: synset keys written with an alias name (kettledrum.n.01 -> kettle.n.04) are moved to the canonical name
    try:
        from nltk.corpus import wordnet as wn
        for k in [k for k in TAXA if ".n." in k]:
            try:
                c = wn.synset(k).name()
            except Exception:
                if os.environ.get("PYDRAW_TAXA_WARN"):
                    print("pydraw3d: taxon %r is not a WordNet synset" % k, file=sys.stderr)
                continue
            if c != k:
                TAXA.setdefault(c, {})
                merged = dict(TAXA.pop(k))
                merged.update(TAXA[c])
                TAXA[c] = merged
    except Exception:
        pass


def build(fam, params, col, inst=None):
    """Model parts for family `fam` with merged parameters."""
    fn, aspect, defaults = FAMILIES[fam]
    p = P(defaults)
    p.update({k: v for k, v in params.items() if k not in META and k != "family"})
    return fn(p, col, inst)


def aspect_of(fam, params):
    fn, aspect, defaults = FAMILIES[fam]
    if callable(aspect):
        p = P(defaults)
        p.update({k: v for k, v in params.items() if k not in META and k != "family"})
        return float(aspect(p))
    return float(aspect)
