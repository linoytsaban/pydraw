"""Containers with contents in 3D (night wave, knob PYDRAW3D_EXP=...,contents=0).

"a vase of flowers", "a basket of oranges", "a bowl of cherries", "a cup of coffee": the parser keeps the container
and drops "of Y", so the 3D container was drawn EMPTY. Here the prompt text is read once more for "<container> (full)
of <thing>" right after the container word; the thing is drawn inside the container's own model frame (so it moves,
turns and scales with it):
- liquids (coffee, tea, milk, water, juice, soup, wine...): a liquid surface just below the rim, its colour;
- flowers in a vase / jar / pot: a fanned bouquet of the flower model, stems in the neck;
- anything else with a model: a small heap of copies resting on the container's inner floor (a ring + one on top),
  as one instanced field (compiles to C).
Rules only; the thing's size comes from the concept heights (clamped to fit the opening)."""
import math
import re

import numpy as np

CONTAINERS = {"vase", "basket", "bowl", "bucket", "jar", "crate", "box", "cup", "mug", "glass", "pot", "tray", "pail", "barrel",
              "cart", "wheelbarrow", "plate", "dish", "pitcher", "jug", "teapot", "kettle", "sack", "bag"}
LIQUIDS = {"coffee": (70, 42, 25), "tea": (150, 85, 35), "milk": (246, 244, 236), "water": (150, 195, 225),
           "juice": (245, 160, 40), "orange juice": (245, 160, 40), "soup": (200, 110, 50), "wine": (110, 20, 40),
           "lemonade": (245, 235, 150), "hot chocolate": (95, 55, 35), "cocoa": (95, 55, 35), "beer": (220, 160, 50),
           "cereal": (215, 175, 100), "porridge": (225, 205, 160), "oatmeal": (225, 205, 160), "honey": (230, 160, 40),
           "paint": (60, 110, 200), "ink": (25, 25, 45)}
FLOWERS = {"flower", "flowers", "rose", "roses", "tulip", "tulips", "daisy", "daisies", "sunflower", "sunflowers", "lily",
           "lilies", "poppy", "poppies", "bouquet"}
FLOWER_COLS = {"rose": (200, 30, 50), "tulip": (235, 80, 90), "daisy": (250, 250, 245), "sunflower": (250, 200, 30),
               "lily": (250, 240, 235), "poppy": (220, 40, 30)}
STOP = r"(?:on|in|at|next|beside|by|with|near|under|and|,|$)"


def find(text, container_word):
    """-> the thing phrase after '<container> (full) of', or None"""
    low = " " + re.sub(r"[^a-z, ]", " ", text.lower()) + " "
    m = re.search(r"\b%ss? (?:full of|filled with|of) ((?:[a-z]+ ?){1,3}?) ?%s" % (re.escape(container_word), STOP), low)
    if not m:
        return None
    w = m.group(1).strip()
    w = re.sub(r"^(?:fresh|hot|cold|red|green|yellow|white|pink|ripe|wild|some|many|a few|lots of|delicious) ", "", w)
    return w or None


def _concept(word):
    from pydraw.registry import CONCEPTS
    for c in (word, word.rstrip("s"), re.sub(r"ies$", "y", word), re.sub(r"es$", "", word), word.split()[-1],
              word.split()[-1].rstrip("s")):
        if c in CONCEPTS:
            return c
    return None


def _col(word, default):
    from pydraw.understanding import COLORS
    for w in word.split():
        if w in COLORS:
            return tuple(COLORS[w])
    return default


def contents_parts(container, word, text, parts, aspect, rng, trace):
    """extra Parts (container model frame) for the container's contents, or []"""
    from .models import Part
    from . import sdf as S
    from .sim.build import model_parts, instanced, union
    from .imagine import top_at
    from pydraw.registry import CONCEPTS
    thing = find(text, word.split()[-1]) or (find(text, container) if container != word else None)
    if not thing:
        return []
    hit = union(parts)
    # the container's opening height and inner floor at the middle (probe straight down from above)
    rim = top_at(hit, aspect * .3, 0.0, 2.0)
    floor = top_at(hit, 0.0, 0.0, 2.0)
    rim = 1.0 if rim is None else rim
    floor = .1 if floor is None or floor > rim else floor
    key = next((k for k in sorted(LIQUIDS, key=len, reverse=True) if k in thing), None)
    if key:
        lc = LIQUIDS[key]
        y = floor + (rim - floor) * .78
        r = aspect * .5 * .92

        def liquid(p, y=y, r=r):
            # a thin disc, cut away wherever the container itself is solid (its walls hold the liquid's edge)
            return np.maximum(S.cylinder(p, np.array([0, y - .02, 0], np.float32), r, .02), -hit(p) - .006)
        trace.append("3d: %s filled with %s" % (container, key))
        return [Part(liquid, lc, spec=.9 if key not in ("cereal", "porridge", "oatmeal") else .2, rough=.08)]
    words = thing.split()
    if words[-1] in FLOWERS or (container in ("vase", "jar", "pitcher", "jug") and words[-1] in ("flower", "flowers")):
        kind = words[-1].rstrip("s").replace("daisie", "daisy").replace("lilie", "lily").replace("poppie", "poppy")
        fc = _col(thing, FLOWER_COLS.get(kind))
        fp, fa = model_parts("flower", fc)
        if not fp:
            return []
        n = 5
        items = []
        for i in range(n):
            a = (i - (n - 1) / 2) * .32 + rng.uniform(-.06, .06)
            tilt = abs(a) * .5
            Rm = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
            Rx = np.array([[1, 0, 0], [0, math.cos(tilt * (1 if i % 2 else -1)), -math.sin(tilt * (1 if i % 2 else -1))],
                           [0, math.sin(tilt * (1 if i % 2 else -1)), math.cos(tilt * (1 if i % 2 else -1))]])
            s = (1.0 if container == "vase" else .8) * rng.uniform(.85, 1.05)
            t = np.array([0, rim - .35 * s, 0.0])
            items.append((fp, Rm @ Rx, t, s))
        trace.append("3d: %d %s stand in the %s" % (n, kind, container))
        return instanced(items)
    c = _concept(thing)
    if c is None or c in CONTAINERS:
        return []
    ip, ia = model_parts(c, _col(thing, None))
    if not ip:
        return []
    h_c = CONCEPTS.get(container, {}).get("height", .3)
    s = float(np.clip(CONCEPTS[c]["height"] / max(h_c, 1e-3), .12, .42))
    open_r = aspect * .5 * .8
    items = []
    ring = max(3, min(7, int(2 * math.pi * open_r / max(s * ia, .05) * .8)))
    for i in range(ring):
        a = 2 * math.pi * i / ring + rng.uniform(-.2, .2)
        rr = max(open_r - .55 * s * ia, 0)
        Ry = np.array([[math.cos(a * 3), 0, math.sin(a * 3)], [0, 1, 0], [-math.sin(a * 3), 0, math.cos(a * 3)]])
        items.append((ip, Ry, np.array([rr * math.cos(a), floor + .05 * s, rr * math.sin(a)]), s))
    items.append((ip, np.eye(3), np.array([0, floor + .55 * s, 0]), s))
    # rule: the heap shows above the rim (a basket "of oranges" reads only if the oranges peek out)
    lift = max(0.0, (rim - .35 * s) - (floor + .55 * s))
    items = [(p_, R_, t_ + np.array([0, lift, 0]), s_) for p_, R_, t_, s_ in items]
    trace.append("3d: %d %s heaped in the %s" % (len(items), c, container))
    return instanced(items)
