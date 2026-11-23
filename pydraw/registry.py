"""Concept registry. A concept = drawing function + real-world facts. Concept modules register with @concept.

Fields
  name        canonical name, may be multi-word ("hot dog")
  height      real-world height in metres of the drawn bounding box (as seen from the side)
  aspect      drawn width / drawn height
  row         "front" | "mid" | "back" | "sky"   default depth band
  setting     preferred setting when the prompt names none: "field" | "table" | "room" | "street" | "sky" | "water" | "snow" | "beach"
  synonyms    extra nouns that mean this concept (singular; plurals are derived)
  plurals     irregular plurals
  animal      True for creatures (grass rule, facing rule)
  on_top      fraction of height where something placed "on" it rests
  default_color  (r,g,b) used when the prompt gives no colour
  natural_colors dict word->(r,g,b) overriding literal colours for this concept (optional)
  flying      True if it is drawn in the sky by default (birds, kites, airplanes)
"""

CONCEPTS = {}
SYNONYMS = {}   # word (singular, may be multi-word) -> (concept name, implied colour or None)


def concept(name, height, aspect, row="front", setting="field", synonyms=(), plurals=None, animal=False,
            on_top=1.0, default_color=None, natural_colors=None, flying=False, implied_colors=None, shadow=True):
    def deco(fn):
        CONCEPTS[name] = dict(name=name, height=height, aspect=aspect, row=row, setting=setting, draw=fn,
                              animal=animal, on_top=on_top, default_color=default_color,
                              natural_colors=natural_colors or {}, flying=flying, shadow=shadow,
                              plurals=plurals or {})
        SYNONYMS[name] = (name, None)
        for s in synonyms:
            SYNONYMS[s] = (name, None)
        for s, c in (implied_colors or {}).items():
            SYNONYMS[s] = (name, c)
        return fn
    return deco


def load_all():
    """Import every concept module so they register themselves."""
    import importlib, pkgutil
    from . import concepts
    import sys, traceback
    for m in pkgutil.iter_modules(concepts.__path__):
        try:
            importlib.import_module("pydraw.concepts." + m.name)
        except Exception:
            # one broken concept module must not take the others down
            print("pydraw: failed to load concepts.%s\n%s" % (m.name, traceback.format_exc(limit=3)), file=sys.stderr)
    return CONCEPTS
