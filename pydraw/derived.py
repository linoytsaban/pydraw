"""Derived concepts: new drawable concepts built from existing ones on the fly (morphs, chimeras, grafts, things
grown on top, floating islands, upside-down / melting things). The model is composed by pydraw3d/imagine.py from
other models; the pixel renderer draws it as a toon-lit sprite of the same model (like open-vocabulary nouns).
Facts (height, setting, animal...) come from the base concept unless the recipe says otherwise."""
from .registry import CONCEPTS


def _sprite_draw(aspect, animal):
    def draw(cv, ctx, inst):
        from pydraw3d.sprite import render_sprite, blit
        from pydraw3d.models import MODELS
        from .understanding import COLORS
        # rule: only a named colour recolours a derived model (its parts keep their own colours otherwise)
        c = COLORS.get(inst.color) if getattr(inst, "color", None) in COLORS else None
        fn, asp = MODELS[inst.concept]
        parts = fn(c, inst)
        side = asp > 1.05 and animal
        yaw = (.45 if side else .25) * (-1 if getattr(inst, "facing", None) == "left" else 1)
        if side and getattr(inst, "facing", None) == "left":
            yaw += 3.14159
        spr, base_row = render_sprite(parts, asp, inst.h, yaw=yaw)
        blit(cv, spr, base_row, inst.x, inst.y)
    return draw


def register(name, base, build, trace=None, **facts):
    """build(col, inst) -> parts in any frame; they are normalised once (base on y=0, height 1, centred) and the
    same normalisation is reused for every colour / instance."""
    if name in CONCEPTS:
        return name
    from pydraw3d.models import MODELS
    from pydraw3d import imagine_kit as I
    info = dict(CONCEPTS[base]) if base in CONCEPTS else dict(height=1.0, aspect=1.0, row="front", setting="field", animal=False,
                                                              on_top=1.0, default_color=None, natural_colors={}, flying=False, shadow=True)
    info.pop("open_vocab", None)
    col0 = facts.pop("default_color", info.get("default_color"))
    try:
        p0 = build(col0, None)
        _, aspect, xf = I.normalize(p0)
    except Exception as ex:
        if trace is not None:
            trace.append("imagine: could not build %s (%s)" % (name, ex))
        import os
        if os.environ.get("PYDRAW_IMAGINE_DEBUG"):
            import traceback
            traceback.print_exc()
        return None

    def model_fn(c, inst=None, _b=build, _x=xf):
        return I.moved(_b(c if c is not None else col0, inst), **_x)
    model_fn.family = "imagine"
    info.update(name=name, aspect=aspect, default_color=col0, plurals={name: name})
    info.update(facts)
    info["draw"] = _sprite_draw(aspect, info.get("animal", False))
    CONCEPTS[name] = info
    MODELS[name] = (model_fn, aspect)
    if trace is not None:
        trace.append("imagine: registered %s (aspect %.2f, %.1fm)" % (name, aspect, info["height"]))
    return name


def _base_of(concept):
    return concept if concept in CONCEPTS else None


def morph(x, y, trace):
    from pydraw3d import imagine_kit as I
    name = "%s shaped like %s" % (x, y)
    hx = CONCEPTS[x]["height"]
    return register(name, x, lambda c, inst: I.morph_parts(x, y, c), trace)


def creature(recipe, trace):
    from pydraw3d import imagine_kit as I
    from pydraw3d.imagine_creatures import RECIPES
    r = RECIPES.get(recipe)
    if not r:
        return None
    name = recipe if recipe not in CONCEPTS or CONCEPTS[recipe].get("imagine_recipe") else recipe + " (creature)"
    if name in CONCEPTS and CONCEPTS[name].get("imagine_recipe"):
        return name
    if recipe in CONCEPTS and not CONCEPTS[recipe].get("imagine_recipe"):
        # rule: an existing pixel concept of the same name keeps its facts; the 3D model comes from the recipe
        from pydraw3d.models import MODELS
        built = register("__tmp_" + recipe, r["base"], r["build"], trace, **r.get("facts", {}))
        if not built:
            return recipe
        MODELS[recipe] = MODELS[built]
        CONCEPTS[recipe]["imagine_recipe"] = True
        CONCEPTS[recipe]["aspect"] = CONCEPTS[built]["aspect"]
        return recipe
    return register(name, r["base"], r["build"], trace, imagine_recipe=True, **r.get("facts", {}))


def graft(x, grafts, trace):
    from pydraw3d import imagine_kit as I
    name = x + " with " + " and ".join("%s%s" % ((d + " ") if d else "", p) for p, d, c in grafts)
    facts = {}
    if any(p == "wings" for p, d, c in grafts):
        facts["flying"] = False
    return register(name, x, lambda c, inst: I.graft_parts(x, grafts, c), trace, **facts)


def on_top(x, top, trace):
    from pydraw3d import imagine_kit as I
    name = "%s with %s on top" % (x, top)
    return register(name, x, lambda c, inst: I.top_parts(x, top, c), trace)


def transform(x, op, trace):
    from pydraw3d import imagine_kit as I
    name = "%s %s" % ({"flip": "upside down", "melt": "melting"}[op], x)
    return register(name, x, lambda c, inst: I.transform_parts(x, op, c), trace)


def island(trace):
    from pydraw3d import imagine_kit as I
    return register("floating island", "island" if "island" in CONCEPTS else None, lambda c, inst: I.island_parts(c, tree=True),
                    trace, height=8.0, setting="field", row="sky", flying=True, on_top=.62, default_color=(95, 150, 60), animal=False)


def on_island(x, trace):
    from pydraw3d import imagine_kit as I
    h = CONCEPTS[x]["height"]
    return register("floating " + x, x, lambda c, inst: I.on_island_parts(x, c), trace, height=h * 1.9, flying=True, row="sky")
