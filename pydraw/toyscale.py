"""Toy scale (wave 16, form lane: the toddler hidden by the layout, critic7 wave-15 a19).

"a toddler playing with blocks": "blocks" parse as the cube concept, half a metre tall, and the layout's size
compression + the 11%-of-frame floor blew them up into crates drawn in front of the child, hiding it. A child's toy
blocks are a few cm: next to a toddler / child / baby they are toy-sized (~ 1/8 of the child's standing height so they
still read), several of them ("blocks" plural), kept at that scale (fixed_scale) and on the floor beside the child.
Knob: PYDRAW_EXP toyscale=0 turns it off. Rules only."""
import os

KIDS = ("toddler", "baby", "infant", "child", "kid", "little boy", "little girl", "boy", "girl", "children", "kids", "toddlers")
TOYS = {"block", "blocks", "toy blocks", "building blocks", "wooden blocks", "toy block"}


def _on():
    ev = dict(kv.split("=") for kv in os.environ.get("PYDRAW_EXP", "").split(",") if "=" in kv)
    return ev.get("toyscale", "1") != "0"


def pre(scene, trace):
    if not _on():
        return
    ents = scene.get("entities") or []
    kids = [i for i, e in enumerate(ents) if e.get("concept") == "person" and any(k in (e.get("word") or "") for k in KIDS)]
    if not kids:
        return
    for i, e in enumerate(ents):
        w = (e.get("word") or "").lower()
        if e.get("concept") != "cube" or not (w in TOYS or w.endswith(" blocks") or w.endswith(" block")):
            continue
        e["size"] = .2                        # cube height .5 m -> 10 cm (readable toy blocks)
        a = dict(e.get("attrs") or {})
        a["toy"] = True
        a["fixed_scale"] = True               # no size compression toward the child, no giant crate
        e["attrs"] = a
        if w.endswith("blocks") and (e.get("count") or 1) == 1:
            e["count"] = 3                    # "blocks": a few of them
        rels = scene.setdefault("relations", [])
        # "playing with blocks": the child sits on the floor with the blocks in front of it - not holding them up
        # (the layout's "person + small thing -> holding" made a standing child hold two blocks at its belt)
        k = kids[0]
        rels[:] = [(s, r, o) for s, r, o in rels if not ({s, o} == {i, k} and r in ("toward", "uses", "with", "next_to", "holding"))]
        if not any(s == i or o == i for s, rel, o in rels):
            rels.append((i, "in_front_of", k))      # on the floor in front of the child, spread in a row
        ek = ents[k]
        if ek.get("pose") in (None, "standing") and ((ek.get("attrs") or {}).get("action") == "play" or
                                                   " playing " in " %s " % (scene.get("text") or "").lower()):
            ek["pose"] = "sitting"
        trace.append("toyscale: %s -> toy blocks beside the %s" % (w or "cube", ents[kids[0]].get("word")))
