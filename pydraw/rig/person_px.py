"""The human rig in the pixel renderer (wave 15, people lane; knob prig).

concepts/people.draw_person decides WHO (role, age, sex, colours, garments, hair, hat, prop - all its existing rules)
and hands its locals here; this module decides HOW THE BODY IS BUILT: verb -> pose (rig.human), masses, the camera
turned toward the facing, a z-buffered raster written into the canvas with part ids, true normals (cv.nbuf, read by
formlight / craft / the G-buffer) and depth-edge inner contours, then the Loomis face, hats and hand props at the
projected anchors. Returns False for what it does not build yet (the old drawer then runs unchanged)."""
import math
import numpy as np
from . import knob, knobf
from .core import Camera, raster, resolve, inner_edges, V
from . import human, face as rface
from ..shading import scale, mix

SEATS = {"chair", "armchair", "bench", "sofa", "couch", "stool", "throne", "rocking chair", "park bench", "seat", "log",
         "rock", "wheelchair", "swing", "bed", "pew", "deck chair", "beach chair"}
LIE_ON = {"bed", "sofa", "couch", "hammock", "grass", "beach", "blanket", "sand", "floor", "lawn"}


def _verb(D, inst):
    """(pose name, arm action, opts) from draw_person's decisions; None = not built by the rig yet"""
    pose = D.get("pose")
    A = getattr(inst, "attrs", None) or {}
    act = A.get("action")
    hand_item, holding = D.get("hand_item"), D.get("holding")
    bc = D.get("bc") or ""
    opts = {}
    if D.get("shoulder_ride") or D.get("in_chair") or D.get("chibi"):
        return None
    if D.get("role_name") in ("knight", "ninja") or D.get("tabard") or D.get("steel"):
        return None
    if (D.get("R") or {}).get("face") in ("clown", "eyepatch", "goggles") or D.get("hat") in ("ninja", "clown", "helm"):
        return None
    if hand_item in ("guitar", "banjo", "jumprope", "lasso", "pillow", "bubbles", "paperplane"):
        return None
    if pose in ("climbing", "yoga", "kicking", "swimming", "hanging", "flying", "crawling"):
        return None
    if getattr(inst, "lean", None):
        return None
    if (A.get("inter") or {}).get("kind") not in (None, "dance", "walk", "hug"):
        return None
    name = "stand"
    if pose == "walking":
        name = "walk"
    elif pose == "running":
        name = "run"
    elif pose == "jumping":
        name = "jump"
    elif pose == "kneeling":
        name = "kneel"
    elif pose == "sleeping":
        name = "sleep"
    elif pose == "lying":
        name = "lie"
    elif pose == "sitting" or pose == "meditating" or (bc in SEATS and getattr(inst, "rel", None) == "on"):
        if D.get("astride"):
            name = "sit"
            opts["astride"] = True
        elif D.get("seated_on") or (bc in SEATS and getattr(inst, "rel", None) == "on"):
            name = "sit"
        elif (getattr(inst, "pose", None) == "meditating"):
            name = "cross_legged"
        else:
            name = "sit_ground"
    elif pose == "dancing":
        name = "stand"
        act = "dance"
    elif pose not in (None, "standing", "arms_up"):
        return None
    if pose == "arms_up" and act is None:
        act = "cheer"
    # what the hands do
    if A.get("action") == "work_at" and knob("gesture") and _wheel(D.get("ctx"), inst, WORK_AT) is not None and \
            pose in (None, "standing"):
        return "stand", "work_at", opts   # wave 16 F20: standing at the grill / easel, the lead hand on it
    if A.get("action") == "potter" and knob("gesture") and _wheel(D.get("ctx"), inst) is not None:
        return "sit", "potter", opts   # wave 16 F20: on a low stool at the potter's wheel, both hands on the clay
    if getattr(inst, "_rider", None) is not None and knob("shoulders2") and knob("gesture"):
        act = "shoulders"    # wave 16: the carrier of a shoulder rider holds the child's shins
    elif D.get("handlebar"):
        act = "handlebar"
    elif D.get("astride"):
        act = "reins"
    elif (A.get("inter") or {}).get("kind") == "hug":
        act = "hug"
    elif getattr(inst, "leash_to", None) is not None:
        act = "leash"
    elif act == "chop" or "chopping" in (A.get("verbs") or []) or _text_verb(D.get("ctx"), inst) == "chop":
        act = "chop"
    elif holding in ("umbrella", "kite", "balloon", "flag", "torch", "lantern"):
        act = "hold_up"
    elif holding in ("book", "newspaper", "map", "letter", "phone", "tablet") or act == "read":
        act = "hands"
    elif holding in ("violin", "fiddle", "viola") and knob("gextreme") and knob("gesture"):
        act = "violin"       # wave 16 F20: the instrument in playing position (not held like a bag)
    elif holding in ("cup", "mug", "tea", "coffee", "glass", "teacup") and knob("gextreme") and knob("gesture") and (
            act == "drink" or _text_has(D.get("ctx"), ("drinking", "sipping", "drinks", "sips"))):
        act = "drink"
    elif holding in ("basket", "laundry basket", "hamper") and knob("carryhip") and knob("gesture"):
        act = "carry_hip"    # wave 16 F22: a basket rides on the hip, the free arm out (both arms vanished behind it)
    elif holding in ("box", "basket", "crate", "package", "parcel", "present", "gift", "baby", "puppy", "cat", "bowl"):
        act = "carry"
    elif holding in ("bucket", "pail", "suitcase", "handbag", "toolbox", "watering can", "briefcase") and knob("gextreme"):
        act = "carry_side"   # wave 16 F22: a heavy thing hangs plumb from one hand at the side
    elif holding:
        act = "hold"
    elif hand_item == "knitting":
        act = "knit"
    elif hand_item == "rod":
        act = "rod"
    elif hand_item in ("staff", "pitchfork", "broom", "shovel", "rake"):
        act = "staff"
    elif hand_item == "cane":
        act = "cane" if act not in ("wave", "point") else act
    elif hand_item in ("sword", "cutlass", "sceptre", "flask", "ninja_sword", "torch", "ladle", "letter"):
        act = "prop_up"
    elif act in ("wave", "point", "cheer", "drink", "dance"):
        pass
    elif (A.get("inter") or {}).get("kind") == "hug":
        act = "hug"
    elif getattr(inst, "leash_to", None) is not None:
        act = "leash"
    elif act == "chop" or "chopping" in (A.get("verbs") or []) or getattr(inst, "chop", False):
        act = "chop"
    elif act == "feed" or "feeding" in (getattr(inst, "word", "") or "") or "feed" in (A.get("verbs") or []):
        act = "feed"
    elif act == "reach" or getattr(inst, "reach_up", False):
        act = "reach_up"
    else:
        act = None
    # verbs the parser leaves without a pose / action, read from the prompt when this is its only person
    tv = _text_verb(D.get("ctx"), inst)
    if tv:
        if tv in ("lie", "sleep") and (name in ("stand", "sit_ground") or (name == "sit" and bc not in
                                                                          ("chair", "armchair", "bench", "stool", "throne", "rocking chair", "wheelchair"))):
            name = tv
        elif tv == "kneel_garden":
            name, act = "kneel", (act if act and act != "reach_up" else "garden")
        elif tv == "pray":
            name, act = "kneel", "pray"
        elif act is None and name in ("stand", "walk", "kneel", "sit_ground"):
            act = tv
    body_ = D.get("body_")
    if act is None and name == "stand":
        ex = getattr(inst, "expression", None)
        ew = getattr(inst, "expr_word", None)
        if ex in ("sad", "crying"):
            act = "sad"
        elif ex == "angry":
            act = "akimbo"
        elif ex == "scared":
            act = "scared"
        elif ex == "surprised":
            act = "surprised"
        elif ex in ("happy", "laughing") and ew in _joy():
            act = "cheer"
        else:
            k_ = (getattr(inst, "k", 0) * 2654435761 + int(inst.x * 7)) % 100
            act = "hip" if k_ < 18 else "pockets" if k_ < 34 else None
    return name, act, opts


WORK_AT = {"grill", "barbecue", "oven", "sink", "easel", "chalkboard"}
WORK_PT = {"easel": (.62, .0), "chalkboard": (.55, .0)}   # fraction of the height up, x offset (else the top surface)


def _wheel(ctx, inst, kinds=("potter's wheel",)):
    """the potter's wheel (or work surface) this person works at (the nearest one in the scene)"""
    ws = [it for it in (getattr(ctx, "insts", None) or []) if getattr(it, "concept", None) in kinds and hasattr(it, "x")]
    return min(ws, key=lambda it: abs(it.x - inst.x)) if ws else None


def _text_has(ctx, words):
    sc = getattr(ctx, "scene", None) or {}
    t = set((sc.get("text") or "").lower().replace(",", " ").split())
    return bool(t & set(words))


TEXT_VERBS = [("pushing", "push"), ("pulling", "push"), ("kneels", "kneel_garden"), ("chopping", "chop"), ("splitting", "chop"), ("reaching", "reach_up"), ("reaches", "reach_up"), ("picking", "reach_up"), ("feeding", "feed"), ("feeds", "feed"),
              ("throwing", "throw"), ("tossing", "throw"), ("stretching", "cheer"), ("praying", "pray"),
              ("gardening", "kneel_garden"), ("planting", "kneel_garden"), ("weeding", "kneel_garden"),
              ("sunbathing", "lie"), ("lying", "lie"), ("lies", "lie"), ("resting", "lie"), ("asleep", "sleep"),
              ("sleeping", "sleep"), ("napping", "sleep"), ("dozing", "sleep")]


def _text_verb(ctx, inst):
    sc = getattr(ctx, "scene", None) or {}
    text = (sc.get("text") or "").lower()
    if not text:
        return None
    people = [e for e in sc.get("entities", []) if e.get("concept") == "person"]
    if len(people) != 1 or (people[0].get("count") or 1) > 1:
        return None
    words = set(text.replace(",", " ").split())
    for w, v in TEXT_VERBS:
        if w in words:
            if v == "kneel_garden" and inst.pose not in ("kneeling", None, "standing"):
                continue
            return v
    if " on her knees" in text or " on his knees" in text or " on their knees" in text:
        return "kneel_garden"
    if "kneeling" in words and words & {"garden", "flower", "flowers", "bed", "vegetable", "soil", "weeds"}:
        return "kneel_garden"
    return None


READ = {"book", "newspaper", "magazine", "letter", "map", "notebook", "tablet", "laptop", "comic", "sketchbook", "menu"}


def _grab(cv, ctx, inst, hx, hy, h):
    """critic7 20:09: a reader's book / newspaper stood beside the figure as a separate object. A reading figure takes
    the prompt's not-yet-drawn readable thing into its hands (moved + resized to the hands before it is drawn)."""
    drawn = set(id(v) for v in (getattr(cv, "id_inst", None) or {}).values())
    for it in getattr(ctx, "insts", None) or []:
        if it is inst or id(it) in drawn or getattr(it, "concept", None) not in READ or getattr(it, "held_by", None) is not None:
            continue
        hh_ = h * (.2 if it.concept != "newspaper" else .26)
        it.h = hh_
        it.w = hh_ * it.info.get("aspect", 1.0)
        it.x, it.y = hx, hy + hh_ * .45
        it.bound, it.rel = inst, "on"
        it.held_by = inst
        return it
    return None


def _backpack(D):
    R = D.get("R") or {}
    if R.get("backpack") is None:
        return None
    pcol = D.get("pcol")
    b = R["backpack"] if R["backpack"] is not True else (pcol if pcol and D.get("main") != "top" else (60, 110, 190))
    return (230, 120, 40) if b == D.get("shirt") else b


def _joy():
    from ..concepts.people import JOY_WORDS
    return JOY_WORDS


def _reach_text(inst):
    w = " ".join(str(x) for x in ((getattr(inst, "attrs", None) or {}).get("verbs") or []))
    return w


POSED = {"run", "kneel", "lie", "sleep", "sit_ground", "cross_legged", "jump"}
STRONG_ACTS = {"carry_hip", "work_at", "potter", "shoulders", "violin", "drink", "carry", "carry_side", "chop", "reach_up", "dance", "pray", "garden", "feed", "throw", "push"}   # rig at any size (critic7 20:00 a)
POSED_ACTS = {"carry_hip", "work_at", "potter", "shoulders", "violin", "drink", "hug", "push", "reach_up", "carry", "carry_side", "dance", "pray", "garden", "chop", "feed", "point", "throw", "hands", "knit", "hold_up", "cheer"}


def _mode():
    import os
    ev = dict(kv.split("=") for kv in os.environ.get("PYDRAW_EXP", "").split(",") if "=" in kv)
    return ev.get("prig", "2")   # default 2 (critic7 20:00: BETTER, no regressions)


def draw(cv, ctx, inst, D):
    mode = _mode()
    if mode == "0":
        return False
    v = _verb(D, inst)
    if v is None:
        return False
    if knob("px_sprite", "0"):
        # wave 18 pixel lane: plain standing people as X1-X11 sprites (figure.style_pixel.sprite); default OFF
        from ..figure import style_pixel as _spx
        if _spx.px_scene_person(cv, ctx, inst, D, v):
            return True
    if knob("anatpx", "0"):
        # wave 17 (depict; critic9 10:57 trial, 11:39 ON after the scene-grade fix): the accepted anatomy man for one big
        # plain standing adult man (reach rules in pydraw.anatomy.hooks.px_eligible); PYDRAW_EXP anatpx=0 = old drawer
        from ..anatomy import hooks as _anat
        if _anat.px_person(cv, ctx, inst, D, v):
            return True
    name, act, opts = v
    formed = _formed(D, inst)
    if mode == "2" and not formed and (not (name in POSED or act in POSED_ACTS) or (D["h"] > cv.h * .7
                                                                     and act not in STRONG_ACTS and name not in POSED)):
        # prig=2 (critic7 19:49): the rig only where the verb has a pose the old drawer cannot make; plain standing /
        # walking / hero figures keep the old drawer until the rig beats it there
        return False
    if D["h"] > getattr(cv, "h", 1e9) * .92 and name in ("stand", "sit") and act not in STRONG_ACTS:
        # a bust / portrait crop (the figure far taller than the frame): the flat front-facing portrait drawer reads
        # better at that size than a turned body (round 1 sheets z4) - the rig builds full figures
        if not knob("prigbust", "0"):
            return False
    from ..concepts.people import PARTS, _pp, _ground_shadow, _draw_hat, _draw_hand_item, _hair_strands
    L, x, y, h, f = D["L"], D["x"], D["y"], D["h"], D["f"]
    age = D.get("age") or "adult"
    fem = bool(D.get("fem"))
    cage = {"baby": "toddler"}.get(age, age if age in human.AGES else "adult")
    if D.get("toddler"):
        cage = "toddler"
        h = D["h"] = D["h"] * .78   # a toddler stands well below the box the layout gave a sitting baby
        if knob("ftoyhold") and knob("form16"):
            # (wave 16 form) what the toddler holds was sized to the layout's box: shrink it with the child (a banana
            # as big as the toddler's torso, a teddy bear hiding the whole child)
            for it in getattr(ctx, "insts", None) or []:
                if getattr(it, "bound", None) is inst and getattr(it, "held_by", None) is not None and hasattr(it, "h"):
                    it.h *= .7
                    it.w *= .7
    C = human.canon(cage, fem, px=h, build=_build(D, inst))
    wheel = _wheel(D.get("ctx"), inst) if act == "potter" else None
    work = _wheel(D.get("ctx"), inst, WORK_AT) if act == "work_at" else None
    if work is not None:
        # stand at it, facing it, within arm's reach of its working point
        f = D["f"] = 1 if work.x >= x else -1
        inst.facing = "right" if f > 0 else "left"
        gap = abs(work.x - x) - (work.w * .5 + h * .1)
        if gap > 0 or abs(work.x - x) < work.w * .3:
            x = D["x"] = inst.x = work.x - f * (work.w * .5 + h * .1)
    if wheel is not None:
        # the potter faces the wheel, sits on a low stool just behind its pan, knees under its rim
        f = D["f"] = 1 if wheel.x >= x else -1
        inst.facing = "right" if f > 0 else "left"
        x = D["x"] = inst.x = wheel.x - f * (wheel.w * .44 + h * .14)
        y = D["y"] = inst.y = max(y, wheel.y)
        D["stool"] = True
    # seats: the layout puts the seat surface at inst.y (the old drawer's hip line)
    seat_px = None
    if name == "sit" and (D.get("seated_on") or opts.get("astride") or wheel is not None):
        stool = D.get("stool")
        seat_px = y - h * .27 if stool else y
        opts["seat_y"] = C["knee_y"] + .02 if not opts.get("astride") else .32
    if D.get("dress") in ("gown", "robe", "tutu"):
        opts["arm_out"] = .32   # the hands hang outside the flare of the skirt
    # ---- the look: draw_person's colours + garments
    style = D.get("style") or "short"
    hat = D.get("hat")
    if style == "cap" and not hat:
        style = "short"
    look = dict(skin=D["skin"], top=D["shirt"], bottom=D["pants"], shoes=D["shoes"], hair=D["hair"], style=style,
                sleeves=D.get("sleeves"), skirt=D.get("skirt") and not D.get("dress"), dress=D.get("dress"),
                coat=D.get("coat"), vest=D.get("vest"), shorts=(D.get("R") or {}).get("shorts"),
                boots=(D.get("R") or {}).get("boots"), mittens=(D.get("R") or {}).get("mittens"),
                belt=(40, 34, 32) if (D.get("R") or {}).get("belt") else None, fem=fem, old=age == "old",
                eye=D.get("eye_c"), apron=(D.get("R") or {}).get("apron"), neck=(D.get("R") or {}).get("neck"), cape=D.get("cape"), backpack=_backpack(D), overalls=(D.get("R") or {}).get("overalls"),
                tie_col=(180, 30, 40))
    if cage == "toddler" and knob("form16") and knob("ftodwear") and not D.get("dress") and not (D.get("R") or {}).get("role"):
        # (wave 16 form) a toddler's chubby legs are the read (figures.md 4): leggings / dungarees, not a long skirt that
        # turns the child into a short schoolgirl
        look["skirt"] = False
        if (int(inst.x * 13) + getattr(inst, "k", 0)) % 3 == 0:
            look["overalls"] = True
    if (D.get("R") or {}).get("apron") is True:
        look["apron"] = (248, 246, 240)
    face_kind = (D.get("R") or {}).get("face")
    if face_kind in ("beard", "beard_long", "beard_short"):
        look["beard"] = True
        if face_kind == "beard_long":
            look["beard_col"] = (238, 238, 240)
            look["beard_long"] = True
    if hat in ("chef", "wizard", "witch", "crown", "tricorn", "cowboy", "fire", "police", "top", "beanie", "sun", "party"):
        if style in ("short", "cap_hair"):
            look["style"] = "short"
    look["px"] = h
    from . import check as _chk
    if h >= 40 and knob("gcheck") and knob("gesture"):
        B, _ = _chk.refine_human(C, name, act, f, opts, look)   # wave 16 F19: draw, check the silhouette, nudge, keep
    else:
        B = human.solve(C, name, act, f, opts)
    prims = human.masses(B, look)
    if opts.get("astride"):
        # the mount hides the far leg below the hip (it is drawn first)
        far = -B.near_s
        prims = [p for p in prims if p.tag != "leg%d" % far]
    # ---- camera: turn toward the facing, scale = standing height in px
    pitch = B.pitch
    cam = Camera(B.view, f, pitch, h, (0, 0))
    if seat_px is not None:
        anchor = B.hip[B.near_s] * 0 + (B.hip[1] + B.hip[-1]) * .5 + V(0, -C["W"]["th"] * .9, 0)
        sx, sy, _ = cam.to_screen(anchor)
        cam.origin = (x - sx, seat_px - sy)
    else:
        cam.origin = (x, y)
        if B.P.get("lie") or name in ("sit_ground", "cross_legged", "kneel"):
            cam.origin = (x, y)
    rch = (getattr(inst, "reach", None) or {}) if knob("inter") and act != "shoulders" else {}
    if work is not None:
        up, dx_ = WORK_PT.get(work.concept, (1.0, .0))
        wy = work.y - work.h * up
        rch = {"front": (work.x - f * work.w * .22, min(wy, y - h * .42))}
        if work.concept not in WORK_PT:
            rch["back"] = (work.x - f * work.w * .38, min(wy, y - h * .42) + h * .01)
    if wheel is not None:
        # both hands on the clay lump (its sides, a little below its top)
        cyc = wheel.y - wheel.h * .55 - wheel.h * .3 * .55
        rch = {"front": (wheel.x + f * wheel.w * .02, cyc), "back": (wheel.x - f * wheel.w * .1, cyc + wheel.h * .04)}
    if rch:
        # a reach the layout gives in screen space (a partner's hand in a dance, round a friend / a dog in a hug): the
        # lead hand goes there by 2-bone IK - the target is lifted into the model at the shoulder's depth
        for key, sk in (("front", "hand_near"), ("back", "hand_far")):
            t = rch.get(key)
            if t is None:
                continue
            sho = B.sho[B.lead_s if key == "front" else -B.lead_s]
            vz = cam.view(sho)[2]
            v_ = V((t[0] - cam.origin[0]) / cam.scale, -(t[1] - cam.origin[1]) / cam.scale, vz)
            opts[sk] = cam.R.T @ v_
        B = human.solve(C, name, act, f, opts)
        prims = human.masses(B, look)
        if opts.get("astride"):
            prims = [p for p in prims if p.tag != "leg%d" % (-B.near_s)]
    pb = getattr(inst, "picnic_blanket", None)
    if pb is not None and knob("picnic"):
        # the picnic blanket under everyone (the old drawer's rule, kept)
        bx0, bx1, by_, bd = pb
        top_, bot_ = by_ - bd * .5, by_ + bd * .5
        sk_ = (bx1 - bx0) * .08
        for i_ in range(8):
            for j_ in range(3):
                u0, u1, v0, v1 = i_ / 8, (i_ + 1) / 8, j_ / 3, (j_ + 1) / 3
                P_ = lambda u, v: (bx0 + sk_ * (1 - v) + (bx1 - bx0 - sk_ * (1 - v) * 2) * u, top_ + (bot_ - top_) * v)
                cv.poly([P_(u0, v0), P_(u1, v0), P_(u1, v1), P_(u0, v1)], (205, 50, 55) if (i_ + j_) % 2 == 0 else (246, 240, 232))
    # ---- ground shadow, then the body
    if name not in ("lie", "sleep") and not opts.get("astride") and not D.get("handlebar"):
        gy = y if seat_px is None else seat_px + (C["knee_y"] + .02) * h * .98
        if D.get("stool"):
            gy = y
        _ground_shadow(cv, x + f * h * .02, gy, h * (.16 if name != "sit_ground" else .2), h * .024)
    if D.get("stool"):
        from ..shading import lit_ellipse
        wc = (150, 105, 65)
        for s_ in (-1, 1):
            cv.capsule(x + s_ * h * .055, seat_px + h * .02, x + s_ * h * .07, y - h * .005, max(.6, h * .011), scale(wc, .8))
        lit_ellipse(cv, L, x, seat_px + h * .015, h * .085, h * .018, wc)
    hand_prims = [i for i, p in enumerate(prims) if p.tag == "arm%d" % B.lead_s and p.part == "skin" and _is_hand(p, B)]
    _composite(cv, L, prims, cam, D)
    if wheel is not None and id(wheel) not in set(id(v) for v in (getattr(cv, "id_inst", None) or {}).values()):
        # the wheel is drawn after (nearer): the hands go back on over its clay
        hp_ = [p for p in prims if p.tag in ("arm1", "arm-1") and p.part == "skin" and _is_hand(p, B)]
        cid_ = cv.cur_id

        def _hands_on(hp_=hp_, cam=cam, cid_=cid_):
            old_ = cv.cur_id
            cv.cur_id = cid_
            _composite(cv, L, hp_, cam, D, edges=False)
            cv.cur_id = old_
        wheel.after_riders = _hands_on
    rl = getattr(getattr(inst, "_rider", None), "_ride_leg", None)
    if rl is not None and act == "shoulders":
        # the shoulder rider's near leg hangs over the carrier's chest (the old drawer's rule, kept for the rig)
        from ..concepts.people import _taper, _shoe
        hip_, knee_, foot_, lr_, col_, skc_, sc_, fu_, sho_, bt_ = rl
        hip_ = (hip_[0] + (knee_[0] - hip_[0]) * .35, hip_[1] + (knee_[1] - hip_[1]) * .35)
        _taper(cv, L, knee_[0], knee_[1], foot_[0], foot_[1], lr_ * (.8 if sho_ else .88), lr_ * (.62 if sho_ else .72),
               skc_ if sho_ else col_)
        _taper(cv, L, hip_[0], hip_[1], knee_[0], knee_[1], lr_ * 1.12, lr_ * .85, col_)
        _shoe(cv, L, foot_[0], foot_[1], fu_, f, sc_, 1.0)
        if hand_prims:
            _composite(cv, L, [prims[i] for i in hand_prims], cam, D, edges=False)   # the hands hold the shin, over it
    # ---- face (Loomis features on the head frame)
    _pp(cv, "face")
    rface.draw(cv, cam, B, look, expr=("asleep" if name == "sleep" else getattr(inst, "expression", None)), L=L)
    # anchors for worn things (hats / glasses / neckwear) and held things
    hc, Rh, hh = B.head_frame
    # the old drawers (hats, caps, hair strands, worn things) take the head centre .14 head-radii above the eye line
    hx, hy, _ = cam.to_screen(hc + Rh @ V(0, -.01 * hh, 0))
    ry_, rx_ = .5 * hh * h, .43 * hh * h
    inst.head = (hx, hy, rx_, ry_, f)
    if h >= cv.h * .3 and knob("pfocal"):
        inst.focal = True
    if ry_ >= 7 and knob("phair") and knob("pparts") and style not in ("cap", "bald") and not B.P.get("lie"):
        _hair_strands(cv, L, D.get("base_id"), hx, hy, rx_, ry_, f, D["hair"], (getattr(inst, "attrs", None) or {}).get("hair_len") == "curly",
                      hy + ry_ * (3.2 if style == "long" else 1.1))
    if hat and not B.P.get("lie"):
        _pp(cv, "hat")
        _draw_hat(cv, L, hat, hx, hy, rx_, ry_, f, D["shirt"], D["rng"])
    elif D.get("style") == "cap" and not B.P.get("lie"):
        _pp(cv, "hat")
        from ..concepts.people import SHIRTS
        capc = scale(D["shirt"], .8) if inst.color else D["rng"].choice(SHIRTS)
        from ..concepts.people import _arc
        cv.poly(_arc(hx - f * rx_ * .02, hy - ry_ * .2, rx_ * 1.08, ry_ * .9, math.pi, 2 * math.pi, 10),
                lambda px, py: L.shade(capc, (px - hx) / (rx_ * 1.3), -.6, .8))
        cv.capsule(hx + f * rx_ * .2, hy - ry_ * .22, hx + f * rx_ * 1.45, hy - ry_ * .15, max(.6, ry_ * .14), scale(capc, .7))
    from . import glyphs as _gly   # wave 16 (glyphs): hand symbols for the size row, restamped after the finish
    for s_ in (1, -1):
        if act in ("wave", "point") and s_ == B.lead_s or act == "pockets":
            continue
        pcs = B.wri[s_] + B.hand_dir[s_] * C["hand"] * .4
        hx_s, hy_s, _ = cam.to_screen(pcs)
        _gly.hand(cv, hx_s, hy_s, h, col=look.get("mittens"), front=f)
    # the near hand: palm centre
    wri = B.wri[B.lead_s]
    pc = wri + B.hand_dir[B.lead_s] * C["hand"] * .4
    hxp, hyp, _ = cam.to_screen(pc)
    if act in ("hands", "carry", "knit", "pray", "chop"):
        wf = B.wri[-B.lead_s] + B.hand_dir[-B.lead_s] * C["hand"] * .4
        x2, y2, _ = cam.to_screen(wf)
        hxp, hyp = (hxp + x2) * .5, (hyp + y2) * .5
        if act == "carry":
            hyp -= h * .02
    if act == "violin":
        # the held fiddle is centred between the chin and the fingering hand (compose hangs it at inst.hand)
        hc_, Rh_, hk_ = B.head_frame
        cx_, cy_, _ = cam.to_screen(hc_ + Rh_ @ V(0, -.55 * hk_, .2 * hk_))
        wx_, wy_, _ = cam.to_screen(B.wri[B.lead_s])
        hxp, hyp = cx_ * .55 + wx_ * .45, cy_ * .55 + wy_ * .45 + h * .03
    inst.hand = (hxp, hyp)
    if act in ("hands", "knit") and not D.get("holding") and knob("priggrab"):
        _grab(cv, ctx, inst, hxp, hyp, h)
    hp = getattr(inst, "hug_hand_on", None)
    if hp is not None and knob("inter"):
        # an arm round a friend drawn in front of this person: the hand shows on its far shoulder (old drawer's rule)
        from ..shading import lit_ellipse as _le
        hr_, base_, sk_ = h * .034 * 1.15, cv.cur_id, D["skin"]

        def _hand(p=hp[1], hr_=hr_, base_=base_, sk_=sk_):
            old_ = cv.cur_id
            cv.cur_id = base_
            _le(cv, L, p[0], p[1], hr_, hr_ * 1.1, sk_)
            cv.cur_id = old_
        hp[0].__dict__.setdefault("after_draw", []).append(_hand)
    dog_ = getattr(inst, "leash_to", None)
    if dog_ is not None and knob("leash"):
        # the leash: a slack line from the lead hand to the dog's collar (the old drawer's rule)
        side_ = 1 if dog_.x >= x else -1
        cx_, cy_ = dog_.x + side_ * dog_.w * .3, dog_.y - dog_.h * .72
        pts_ = [(hxp + (cx_ - hxp) * t, hyp + (cy_ - hyp) * t + math.sin(t * math.pi) * h * .05) for t in [k_ / 8 for k_ in range(9)]]
        _pp(cv, "prop")
        for a_, b_ in zip(pts_, pts_[1:]):
            cv.capsule(a_[0], a_[1], b_[0], b_[1], max(.5, h * .006), (190, 40, 45))
    hand_item = D.get("hand_item")
    if act == "chop" and D.get("holding") in (None, "wood", "log", "firewood", "tree"):
        # the axe: a haft from the joined hands up and back over the shoulder, a steel head at its end
        _pp(cv, "prop")
        hd = B.Rc @ V(0, .75, -.5)
        if knob("gextreme") and knob("gesture"):
            hd = B.Rc @ V(0, -.3, -.95)   # wave 16 F21: the top of the backswing - the axe hangs back behind the head
        a0 = cam.to_screen(pc - hd * .05)
        a1 = cam.to_screen(pc + hd * .62)
        cv.capsule(a0[0], a0[1], a1[0], a1[1], max(.6, h * .011), (150, 105, 60))
        bx = cam.to_screen(pc + hd * .62 + B.Rc @ V(0, 0, -.08))
        cv.poly([(a1[0], a1[1] - h * .02), (bx[0], bx[1] - h * .035), (bx[0], bx[1] + h * .03), (a1[0], a1[1] + h * .02)],
                lambda px_, py_: L.shade((170, 175, 185), 0, -.3, .9))
        hand_item = None
    if hand_item and not D.get("holding"):
        _pp(cv, "prop")
        cid = cv.cur_id
        _draw_hand_item(cv, L, hand_item, hxp, hyp, h, f, y, D["shirt"])
        cv.cur_id = cid
        if hand_prims:
            _composite(cv, L, [prims[i] for i in hand_prims], cam, D, edges=False)
    _pp(cv, None)
    inst.rig = dict(B=B, cam=cam, prims=prims)   # gbuf / pydraw3d / tests read the posed rig
    return True


def _formed(D, inst):
    """(wave 16 form, knob fwin) bodies the old drawer cannot make go to the rig at prig=2 whatever the verb: toddlers
    (4.5 heads, chubby - the old drawer drew a thin 10-year-old) and non-normal builds (heavyset / chubby / muscular)"""
    from .body import on
    if not (on() and knob("fwin")):
        return False
    return bool(D.get("toddler")) or _build(D, inst) in ("heavyset", "chubby", "muscular")


def _build(D, inst):
    """(wave 16 form) the body build from the prompt's words (figures.md 23): chubby / heavyset / muscular / slim"""
    if D.get("build"):
        return D["build"]
    from .body import build_of
    A = getattr(inst, "attrs", None) or {}
    b = build_of(A.get("cond_words") or [])
    if b == "normal":
        sc = getattr(D.get("ctx"), "scene", None) or {}
        ppl = [e for e in sc.get("entities", []) if e.get("concept") == "person"]
        if len(ppl) == 1:
            b = build_of((sc.get("text") or "").lower().replace(",", " ").split())
    return b


def _is_hand(p, B):
    return p.kind == "tube" and p.ra < B.C["W"]["fa"] * .7 or (p.kind == "ell" and p.r is not None and max(p.r) < B.C["hand"] * .45)


class _ValueLight:
    """(wave 16 form, knob fvalue) cloth and hair keep their LOCAL value under a strong coloured light: dark trousers in a
    sunset stay dark (the lit side of a round rig limb took the light's tan and, after the palette, read as bare legs -
    critic8 16:06 h11). Loomis / Gurney: light modulates a local value within a band; it does not turn dark cloth light.
    Skin keeps the full light."""

    def __init__(self, L, skin):
        self.L, self.skin = L, skin

    def __getattr__(self, k):
        return getattr(self.L, k)

    def shade(self, base, nx, ny, nz):
        c = self.L.shade(base, nx, ny, nz)
        sk = self.skin
        if sk is not None and abs(base[0] - sk[0]) + abs(base[1] - sk[1]) + abs(base[2] - sk[2]) < 70 and \
                abs((base[0] - base[2]) / (sk[0] - sk[2] + 1e-6) - 1) < .5:
            return c
        lb = .3 * base[0] + .59 * base[1] + .11 * base[2]
        lc = .3 * c[0] + .59 * c[1] + .11 * c[2]
        hi = lb * 1.45 + 14
        if lc > hi and lc > 1:
            k = hi / lc
            return (c[0] * k, c[1] * k, c[2] * k)
        return c


def _composite(cv, L, prims, cam, D, edges=True):
    from ..concepts.people import PARTS
    from .core import composite
    if knob("fvalue", "0"):   # off: round 2 showed no change (the tan came from formlight.sun_rim)
        L = _ValueLight(L, D.get("skin"))
    composite(cv, L, prims, cam, PARTS, SS=2 if cv.ss == 1 else 3, blend=knobf("prigblend", .06),
              edges=edges and cam.scale >= 40 and knob("prigline"), soft_tags=("head",), normals=knob("prignorm"))
