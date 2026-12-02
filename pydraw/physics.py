"""Physics and growth instead of hand placement (wave 12). A parser post-pass that recognises states that are easy
to simulate but hard to draw by hand, and turns them into SIMULATED COMPOSITES:

  "a pile of books", "a stack of plates", "a heap of oranges"   rigid bodies dropped and settled (pydraw3d/sim/rigid.py)
  "apples spilling out of a basket"                             a tipped container + rolling spheres
  "a towel draped over a chair", "a tablecloth on a table"      mass-spring cloth dropped on the host model
  "a flag waving in the wind"                                   pinned cloth in a gusty wind
  ... (see HANDLERS)

A composite is registered on the fly as a concept (layout facts copied from the host, real size from the
simulation) with a 3D model (pydraw3d.models.MODELS) and a pixel draw function (a toon sprite of the same parts),
so both renderers draw the same simulated geometry. Effects that are not solid (smoke, steam, lightning) are
attached to scene["sim_fx"] and drawn by the renderers' post passes.

rule: everything here is about sentence shape + what the simulation needs (round vs flat things, a host with a
model); nouns come from the parse, never from a list of prompts.
"""
import os
import re

from .registry import CONCEPTS

ENABLED = [os.environ.get("PYDRAW_SIM", "1") != "0"]
RENDERER = ["pixel"]   # set to "3d" by pydraw3d around its parse (some choices differ per renderer)

NUM = {"two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
       "eleven": 11, "twelve": 12, "dozen": 12, "fifteen": 15, "twenty": 20}
PILE_WORDS = {"pile": "pile", "piles": "pile", "heap": "pile", "heaps": "pile", "mound": "pile", "jumble": "pile",
              "stack": "stack", "stacks": "stack", "tower": "stack", "stacked": "stack"}


def _toks(text):
    return re.findall(r"[a-z]+|\d+", text.lower().replace("-", " "))


def _word_at(toks, e, start=0):
    w = (e.get("word") or e["concept"]).split()[-1]
    for i in range(start, len(toks)):
        if toks[i] == w or toks[i].rstrip("s") == w.rstrip("s") or toks[i][:-2] == w.rstrip("s"):
            return i
    return None


def _drop(scene, i):
    """remove entity i; relations that mention it go, later indices shift down"""
    scene["entities"].pop(i)
    rels = []
    for a, r, b in scene["relations"]:
        if a == i or b == i:
            continue
        rels.append((a - (a > i), r, b - (b > i)))
    scene["relations"] = rels
    for key in ("actions",):
        acts = []
        for act in scene.get(key, []):
            if act.get("subject") == i or act.get("object") == i:
                continue
            act = dict(act)
            for k in ("subject", "object"):
                if isinstance(act.get(k), int) and act[k] > i:
                    act[k] -= 1
            acts.append(act)
        if key in scene:
            scene[key] = acts


def composite(kind, spec, base, trace, setting=None, default_color=None, **over):
    """register a simulated composite concept; returns its name (or None if the simulation cannot run)"""
    spec = dict(spec, kind=kind)
    name = "sim %s" % ":".join("%s=%s" % (k, spec[k]) for k in sorted(spec))
    if name in CONCEPTS:
        return name
    try:
        from pydraw3d.sim.composites import KINDS
        from pydraw3d.models import MODELS
        K = KINDS[kind]
        P = K.prepare(spec)
    except Exception as ex:   # a simulation must never take the parse down
        trace.append("physics: %s simulation failed (%s)" % (kind, str(ex)[:80]))
        return None
    if P is None:
        return None
    aspect = float(P["aspect"])

    def model_fn(c, inst=None, _s=spec):
        return K.parts(_s, c, inst)

    def draw(cv, ctx, inst, _s=spec, _a=aspect):
        from pydraw3d.sprite import render_sprite, blit
        from .kit import color_of
        dc = CONCEPTS.get(inst.concept, {}).get("default_color")
        parts = K.parts(_s, color_of(inst) if (getattr(inst, "color", None) or dc) else None, inst)
        spr, base_row = render_sprite(parts, _a, inst.h, yaw=.35 * (-1 if getattr(inst, "facing", None) == "left" else 1))
        blit(cv, spr, base_row, inst.x, inst.y)
        if _s["kind"] == "fx":
            from .physics2 import draw_puffs
            draw_puffs(cv, ctx, inst, K.prepare(_s)["res"])

    b = CONCEPTS.get(base, {})
    CONCEPTS[name] = dict(name=name, height=float(P["height"]), aspect=aspect, row=b.get("row", "front"),
                          setting=setting or b.get("setting", "field"), draw=draw, animal=False,
                          on_top=b.get("on_top", 1.0), default_color=default_color, natural_colors={},
                          flying=False, shadow=True, plurals={}, sim=spec)
    CONCEPTS[name].update(over)
    CONCEPTS[name]["label"] = label(spec)   # night (scene): readable name for summaries ("ivy-covered wall")
    MODELS[name] = (model_fn, aspect)
    trace.append("physics: %s -> simulated %s (%.2f m tall, aspect %.2f)" % (base, kind, P["height"], aspect))
    return name


def _pl(w, n=2):
    """plural of a concept name (concept facts first: CONCEPTS[...]['plurals'] = irregular singular -> plural)"""
    if n == 1 or not w:
        return w
    pl = (CONCEPTS.get(w, {}).get("plurals") or {}).get(w)
    if pl:
        return pl
    if w.endswith(("s", "sh", "ch", "x")):
        return w + "es"
    if w.endswith("y") and w[-2:-1] not in "aeiou":
        return w[:-1] + "ies"
    return w + "s"


def label(spec):
    """rule: a simulated composite's readable name, from its kind + the parameters that matter to a reader
    (the concept key "sim cover=0.95:host=wall:kind=ivy:..." stays the internal id)"""
    k = spec.get("kind")
    host = str(spec.get("host") or "").replace("_", " ")
    if k == "pile":
        item = spec.get("item", "thing")
        return "%s of %s" % ("stack" if spec.get("mode") == "stack" else "pile", _pl(item, spec.get("n", 2)))
    if k == "spill":
        return "%s spilling out of a %s" % (_pl(spec.get("item", "thing")), spec.get("container", "container"))
    if k == "drape":
        return "%s draped over a %s" % (spec.get("cloth", "cloth"), host or "thing")
    if k == "flag":
        return "flag waving in the wind"
    if k == "frost":
        return "frosted %s" % (host or "window")
    if k == "ivy":
        return "ivy-covered %s" % (host or "wall")
    if k == "web":
        return "spider web" + (" with a spider" if spec.get("spider") else "")
    if k == "melt":
        return "melting candle"
    if k == "rods":
        return "plate of spaghetti" + (" with sauce" if spec.get("sauce") else "")
    if k == "crumple":
        return "crumpled paper"
    if k == "reef":
        return "coral reef"
    if k == "pour":
        return "%s pouring" % (host or "liquid")
    if k == "splash":
        return "splash"
    if k == "fx":
        fx = spec.get("fx") or "smoke"
        if not host:
            return str(fx)
        return "steaming %s" % host if fx == "steam" else "%s with rising %s" % (host, fx)
    return str(k or "simulated thing")


def display_name(concept):
    """the name a person should read for a concept (simulated composites have an internal key)"""
    c = CONCEPTS.get(concept) or {}
    return c.get("label") or concept


# ------------------------------------------------------------------ handlers
def h_pile(scene, toks, text, trace):
    for i, e in enumerate(scene["entities"]):
        if e.get("concept", "").startswith("sim "):
            continue
        j = _word_at(toks, e)
        if j is None:
            continue
        # rule: "<pile word> of [number] [adjectives] <item>" within four words before the item
        mode, n = None, None
        for k in range(max(0, j - 5), j):
            if mode and toks[k] in ("and", ",", "with", "next", "beside", "near"):
                mode, n = None, None   # (w19 things, bug fix) "a stack of books and a candle": the pile word stops at "and"
            if toks[k] in PILE_WORDS and (k + 1 < len(toks) and toks[k + 1] == "of" or toks[k] == "stacked"):
                mode = PILE_WORDS[toks[k]]
            if mode and toks[k] in NUM:
                n = NUM[toks[k]]
            if mode and toks[k].isdigit():
                n = min(30, int(toks[k]))
        if j + 1 < len(toks) and toks[j + 1] == "stacked":
            mode = "stack"
        if not mode:
            continue
        item = e["concept"]
        from pydraw3d.sim.composites import DISCS
        if mode == "stack" and item in DISCS and RENDERER[0] == "pixel":
            # rule (combos): a neat stack of plates / pancakes is drawn better by the stacking rule (rims, top-down
            # ellipses, syrup); only a messy pile or heap of them needs the rigid-body drop. 3D has no stacking
            # rule (layout boxes become tilted discs), so there the simulated stack stays
            continue
        if n is None:
            n = 7 if item in ("book", "notebook") else 7 if item in DISCS else 6 if mode == "stack" else 13
        spec = dict(item=item, n=n, mode=mode, seed=0)
        name = composite("pile", spec, item, trace)
        if name:
            e.update(concept=name, count=1, stack=False)
            trace.append("physics: '%s of %s' -> %d settled %s" % (mode, e.get("word"), n, item))


CONTAINERS = {"basket", "bag", "box", "bowl", "crate", "barrel", "bucket", "sack", "cart", "jar", "pot", "cornucopia",
              "wheelbarrow", "backpack", "purse", "handbag", "tote bag", "cup", "vase", "chest", "suitcase", "pail"}
SPILL_VERBS = {"spilling", "spill", "spills", "spilled", "tumbling", "tumble", "rolling", "roll", "falling", "fall",
               "pouring", "overflowing", "spilt", "scattered", "scattering"}


def h_spill(scene, toks, text, trace):
    ents = scene["entities"]
    if not any(t in SPILL_VERBS for t in toks):
        return
    for ci, c in enumerate(ents):
        if c["concept"] not in CONTAINERS and (c.get("word") or "") not in CONTAINERS:
            continue
        cj = _word_at(toks, c)
        for ii, it in enumerate(ents):
            if ii == ci or it["concept"].startswith("sim "):
                continue
            ij = _word_at(toks, it)
            if ij is None or cj is None:
                continue
            between = toks[min(ij, cj):max(ij, cj)]
            if not any(t in SPILL_VERBS for t in between) or abs(cj - ij) > 7:
                continue
            if any(t in ("next", "beside", "near", "by", "and", "behind", "says", "reads", "saying") for t in between):
                # rule (combos): "a mug next to spilled apples" - the two are side by side, nothing spills out of the mug
                continue
            spec = dict(item=it["concept"], container=c["concept"], n=12, seed=0)
            name = composite("spill", spec, c["concept"], trace)
            if name:
                col = it.get("color")
                ents[ci].update(concept=name, count=1, color=it.get("color"), color_explicit=it.get("color_explicit", False),
                                word=it.get("word"))
                if c.get("color"):
                    trace.append("physics: container colour %s not kept (item colour wins)" % c["color"])
                _drop(scene, ii)
                trace.append("physics: '%s ... out of %s' -> tipped %s, %s rolled out" % (it.get("word"), c.get("word"), c["concept"], it["concept"]))
                return


DRAPE_WORDS = {"draped", "hanging", "hung", "thrown", "slung", "folded", "laid", "spread", "lying", "drying", "flung", "tossed"}


def h_drape(scene, toks, text, trace):
    from pydraw3d.sim.composites import CLOTH
    from pydraw3d.sim.build import get_model
    ents = scene["entities"]
    for ci, c in enumerate(ents):
        w = (c.get("word") or c["concept"]).split()[-1].rstrip("s")
        cname = c["concept"] if c["concept"] in CLOTH else w if w in CLOTH else None
        if cname is None:
            continue
        cj = _word_at(toks, c)
        for hi, h in enumerate(ents):
            if hi == ci or h["concept"].startswith("sim ") or h["concept"] in CLOTH:
                continue
            hj = _word_at(toks, h)
            if cj is None or hj is None:
                continue
            between = toks[min(cj, hj) + 1:max(cj, hj)]
            ok = (cj < hj and any(t in ("over", "on", "across", "onto", "covering", "covers") for t in between)) or \
                 (hj < cj and any(t in ("with", "under", "beneath", "covered", "draped") for t in between))
            if not ok or abs(hj - cj) > 6:
                continue
            if any(t in DRAPE_WORDS for t in toks) is False and cname not in ("tablecloth", "blanket", "sheet", "towel", "cloth", "quilt", "throw"):
                continue
            if get_model(h["concept"]) is None:
                continue
            from .understanding import COLORS
            spec = dict(host=h["concept"], cloth=cname, seed=0, host_color=tuple(COLORS[h["color"]]) if h.get("color") in COLORS else None)
            name = composite("drape", spec, h["concept"], trace)
            if name:
                ents[hi].update(concept=name, count=1, color=c.get("color"), color_explicit=c.get("color_explicit", False))
                _drop(scene, ci)
                trace.append("physics: %s draped over %s (cloth simulation)" % (cname, h["concept"]))
                return


WIND = {"waving", "wave", "waves", "flapping", "flaps", "fluttering", "flutters", "wind", "windy", "breeze", "blowing", "billowing"}


def h_flag(scene, toks, text, trace):
    if not any(t in WIND for t in toks):
        return
    for e in scene["entities"]:
        if e["concept"] == "flag" and e["count"] <= 3:
            name = composite("flag", dict(wind=8 if "strong" in toks or "windy" in toks else 6, seed=0), "flag", trace)
            if name:
                e["concept"] = name
                trace.append("physics: flag in the wind (pinned cloth, gusts)")


HANDLERS = [h_drape, h_spill, h_pile, h_flag]


def _handlers():
    from .physics2 import HANDLERS as H2
    return HANDLERS + H2


def apply(scene, trace):
    if not ENABLED[0]:
        return
    text = scene.get("text", "")
    toks = _toks(text)
    n0 = len(trace)
    for h in _handlers():
        try:
            h(scene, toks, text, trace)
        except Exception as ex:   # rule: a failed simulation leaves the parse as it was
            import traceback
            trace.append("physics: %s skipped (%s)" % (h.__name__, traceback.format_exc(limit=2)[-200:]))
    for e in scene["entities"]:
        if e["concept"].startswith("sim ") and e.get("imagine"):
            # rule: the simulation already IS the state the adjective asked for ("crumpled", "melting"); the
            # imagination deformer would apply it a second time on top
            e.pop("imagine", None)
    if len(trace) > n0 and scene.get("unknown"):
        used = DRAPE_WORDS | SPILL_VERBS | WIND | set(PILE_WORDS) | {"melting", "pouring", "covering", "crumpled",
                                                                     "rising", "splash", "frosted", "steaming", "smoking", "cracked", "dunes"}

        scene["unknown"] = [u for u in scene["unknown"] if u not in used]
