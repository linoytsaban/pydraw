"""The 3D person (wave 11): a posable skeleton dressed from the parser's attributes.

Skeleton: pelvis, a torso that can lean, a head that can pitch / turn, two arms and two legs solved with 3D 2-bone
IK toward hand / foot TARGETS given per pose (so one pose table serves every person: man, girl, old woman...).
Poses: stand, walk, run, jump, sit (on a seat or on the ground), ride (astride), lie / sleep, kneel, dance; hand
actions: wave, hold (one hand), hands (two hands: reading, carrying), mouth (drinking, eating), play (guitar /
drums / flute style by the instrument), point, cheer.
Dress: outfit items (top / outer / full / bottom) with their colours, hair colour + length (short, long, curly,
bald), beard, skin tone, child / old proportions, facial expressions (happy, laughing, sad, angry, surprised,
crying, shouting, scared) and closed eyes when asleep.
Model frame: standing height 1, faces -z (the camera), base y=0 (the seat when sitting on something).
Anchors (pydraw3d.pose.Model): hand, hands, hand_top, seat, head. Pure numpy SDFs, no learned anything."""
import math
import os
import numpy as np


BODY = [False]   # wave 14 (stage3d, knob p3body, set by plot3d): relaxed arms + sloping shoulders (see m_person)


def _night_on(name):
    ev = dict(kv.split("=") for kv in os.environ.get("PYDRAW_EXP", "").split(",") if "=" in kv)
    return ev.get(name, "1") != "0"
from .models import model, Part, V, darker
from . import sdf as S
from .models_animals import rcone, chain
from .pose import Rigid, rot_axis, about, posed, pose_of, Model
from pydraw.registry import CONCEPTS

SKIN = [(236, 192, 156), (198, 140, 100), (141, 92, 62), (246, 212, 184), (172, 116, 80)]
HAIRC = [(68, 44, 28), (32, 26, 22), (24, 20, 18), (172, 104, 50), (205, 170, 110)]
SHIRTS = [(60, 130, 210), (205, 70, 60), (70, 150, 90), (235, 190, 60), (150, 90, 170), (240, 240, 235)]
PANTS = [(48, 62, 102), (55, 55, 62), (120, 100, 75), (40, 40, 44)]
HAIR_NAMED = {"blonde": (226, 190, 110), "brown": (105, 66, 38), "red": (186, 78, 38), "gray": (170, 168, 165),
              "white": (236, 234, 230), "black": (28, 24, 22)}
CHILD = {"child", "kid", "boy", "girl", "children", "kids", "boys", "girls", "schoolboy", "schoolgirl", "toddler", "baby", "infant"}
FEMALE = {"woman", "girl", "lady", "mother", "bride", "princess", "women", "girls", "queen", "grandmother", "grandma", "nun",
          "ballerina", "mom", "sister", "daughter", "wife", "actress", "waitress", "witch", "fairy", "mermaid"}
MALE = {"man", "boy", "men", "boys", "king", "father", "grandfather", "grandpa", "dad", "brother", "son", "husband",
        "gentleman", "groom", "prince", "monk", "wizard", "santa", "cowboy", "pirate"}

# ---------------------------------------------------------------- pose table
# Targets in the torso frame (x: the person's left side is +x on screen... the person faces -z, so screen-right = +x;
# s = +1 for the left-of-screen-right arm). Hand target (x*s, y, z) and an elbow pole; foot target and knee pole.
# lean: torso pitch forward (deg); dy: pelvis shift (standing units); yaw: whole-body turn toward the heading.
ARM = {
    "down": ((.17, .47, -.03), (1, -.2, .6)),
    "swing_f": ((.15, .56, -.17), (1, -.6, .8)),
    "swing_b": ((.16, .52, .13), (1, -.3, .6)),
    "run_f": ((.13, .68, -.19), (.4, -1, .6)),
    "run_b": ((.16, .6, .17), (.4, -1, -.2)),
    "up": ((.27, 1.04, -.03), (1, -.8, .3)),
    "wave": ((.3, 1.0, -.06), (1, -1, .4)),
    "hold": ((.15, .58, -.22), (1, -1, .6)),
    "hands": ((.07, .64, -.24), (1, -1, .2)),
    "mouth": ((.04, .85, -.13), (1, -.9, .2)),
    "reins": ((.08, .6, -.22), (1, -1, .4)),
    "point": ((.36, .8, -.3), (1, -.3, .5)),
    "lap": ((.1, .5, -.18), (1, -.6, .6)),
    "guitar_neck": ((.26, .72, -.16), (1, -1, .3)),
    "guitar_body": ((-.02, .56, -.18), (1, -.8, .5)),
    "drum": ((.12, .52, -.27), (1, -.6, .4)),
    "flute": ((.0, .86, -.16), (1, -.8, .2)),
    "fiddle_neck": ((.3, .8, -.26), (1, -1, .2)),
    "bow": ((-.02, .74, -.2), (1, -.6, .4)),
    "hips": ((.19, .55, .02), (1, .3, .3)),
    "hug": ((.06, .76, -.34), (1, -.6, .3)),      # night: both arms forward at chest height, round the partner
    "give": ((.1, .68, -.36), (1, -1, .4)),       # night: the near hand held out to the partner
    "join": ((.27, .52, -.06), (1, -.4, .4)),
    "face": ((.05, .86, -.12), (1, -.9, .2)),       # night characters 3 (body): hands to the face (crying)
    "fend": ((.13, .84, -.26), (1, -1, .3)),        # night characters 3 (body): hands up in front, palms out (scared)
    "cheeks": ((.2, .98, -.1), (1, -.7, .3)),       # night characters 3 (body): hands flung up by the head (surprised)
    "join_high": ((.22, 1.08, -.08), (1, -.2, .4)),   # night characters 2: a high five, the inner hand up high      # night characters 2: the inner hand out to the side, holding the partner's
}
HANDS_SIGN = -1   # which model arm (right = +1) points to screen right for an unturned person
LEG = {
    "stand": ((.07, .045, -.01), (0, .2, -1)),
    "step_f": ((.065, .05, -.14), (0, .2, -1)),
    "step_b": ((.065, .06, .13), (0, .2, -1)),
    "run_f": ((.06, .2, -.21), (0, .3, -1)),
    "run_b": ((.065, .2, .27), (0, -.2, -1)),
    "tuck": ((.08, .22, .02), (0, .2, -1)),
    "seat": ((.09, .045 + .03, -.27), (0, 1, -.6)),      # thigh forward, shin hanging (relative: see dy)
    "ground": ((.11, .5, -.4), (0, 1, -.3)),
    "ride": ((.25, .19, -.06), (1, .3, -1)),
    "kneel_b": ((.07, .06, .2), (0, -1, -.3)),
    "kneel_f": ((.08, .045, -.2), (0, .5, -1)),
}
# name -> (right arm, left arm, right leg, left leg, lean, dy, yaw, head pitch)
POSES = {
    "stand": ("down", "down", "stand", "stand", 0, 0, 0, 0),
    "walk": ("swing_f", "swing_b", "step_b", "step_f", 3, -.012, 55, 0),
    "run": ("run_b", "run_f", "run_f", "run_b", 14, .02, 60, -5),
    "jump": ("up", "up", "tuck", "tuck", 0, .06, 0, -8),
    "dance": ("up", "hips", "stand", "step_f", -4, 0, 20, -5),
    "sit": ("lap", "lap", "seat", "seat", 0, -.45, 0, 0),
    "sit_ground": ("lap", "lap", "ground", "ground", 4, -.45, 0, 0),
    "ride": ("reins", "reins", "ride", "ride", 4, -.45, 0, 0),
    "cycle": ("reins", "reins", "seat", "seat", 18, -.45, 0, 0),
    "kneel": ("down", "down", "kneel_b", "kneel_f", 0, -.2, 0, 0),
    "lie": ("down", "down", "stand", "stand", 0, 0, 0, 0),
}
CANON_PERSON = {"stand": "stand", "walk": "walk", "run": "run", "jump": "jump", "dance": "dance", "sit": "sit", "ride": "ride",
                "kneel": "kneel", "lie": "lie", "sleep": "lie", "crawl": "kneel", "upright": "stand", "swim": "lie",
                "graze": "stand", "howl": "stand", "rear": "stand", "hang": "stand", "balance": "stand", "one_leg": "stand",
                "fly": "stand", "perch": "sit", "coil": "lie"}
HAND_ACTIONS = {"wave": ("wave", None), "read": ("hands", "hands"), "carry": ("hold", None), "hold": ("hold", None),
                "drink": ("mouth", None), "eat": ("mouth", None), "point": ("point", None), "cheer": ("up", "up"),
                "sing": ("mouth", None), "balance": ("up", None)}
TWO_HANDED = {"newspaper", "book", "box", "laptop", "pizza", "cake", "baby", "basket", "tray", "map", "magazine",
              "present", "gift", "sign", "painting", "picture frame", "bowl", "letter", "envelope", "notebook", "kite"}


def ik3(a, f, l1, l2, pole):
    a, f, pole = np.asarray(a, float), np.asarray(f, float), np.asarray(pole, float)
    d = f - a
    L = float(np.linalg.norm(d))
    if L > (l1 + l2) * .995:
        f = a + d * ((l1 + l2) * .995 / L)
        d, L = f - a, (l1 + l2) * .995
    L = max(L, abs(l1 - l2) + 1e-4)
    u = d / L
    x = (l1 * l1 - l2 * l2 + L * L) / (2 * L)
    h = math.sqrt(max(l1 * l1 - x * x, 0.0))
    pp = pole - (pole @ u) * u
    n = np.linalg.norm(pp)
    pp = pp / n if n > 1e-6 else np.array([0, 0, -1.0])
    return a + u * x + pp * h, f


def _color(name, default):
    if not name:
        return default
    try:
        from pydraw.understanding import COLORS
        return tuple(COLORS[name]) if name in COLORS else default
    except Exception:
        return default


def _outfit(e, inst, col, k):
    """(top, sleeves 'short'/'long', bottom, bottom kind, full kind or None) from attrs['outfit'] + entity colour"""
    at = (e.get("attrs") if e else None) or getattr(inst, "attrs", None) or {}
    try:
        from pydraw.understanding import GARMENT_DEFAULT_COLOR
    except Exception:
        GARMENT_DEFAULT_COLOR = {}
    top, sleeves, bottom, bkind, full = None, "short", None, "pants", None
    outer = None
    for it in at.get("outfit") or []:
        c = _color(it.get("color") or GARMENT_DEFAULT_COLOR.get(it["kind"]), None)
        if it["slot"] == "top":
            top = c or top or SHIRTS[(k + 1) % len(SHIRTS)]
            sleeves = "long" if it["kind"] == "sweater" else sleeves
        elif it["slot"] == "outer":
            outer = c or (90, 80, 70)
        elif it["slot"] == "bottom":
            bottom = c or (48, 62, 102)
            bkind = it["kind"]
        elif it["slot"] == "full":
            full = it["kind"]
            c = c or col or SHIRTS[k % len(SHIRTS)]
            top = c
            if full in ("dress", "robe", "tutu", "costume", "apron"):
                bottom, bkind = c, ("robe" if full == "robe" else "skirt" if full in ("dress", "tutu", "apron") else "pants")
                if full == "dress" and "long" not in (it.get("adj") or []):
                    bkind = "dress"
            else:
                bottom, bkind = (c if full not in ("suit",) else darker(c, .9)), "pants"
            sleeves = "long" if full in ("suit", "robe", "uniform", "spacesuit", "armor", "costume", "labcoat") else sleeves
    if outer is not None:
        top, sleeves = outer, "long"
    if top is None:
        top = tuple(col) if col else SHIRTS[k % len(SHIRTS)]
    if bottom is None:
        bottom = PANTS[k % len(PANTS)]
        if sum(top) < 200 and sum(bottom) < 220:
            bottom = (120, 110, 95)
    return top, sleeves, bottom, bkind, full


@model("person", "man", "woman", "boy", "girl", "child", "people", aspect=.42)
def m_person(col, inst=None):
    e = getattr(inst, "entity", None) or {}
    word = (getattr(inst, "word", "") or e.get("word") or "").lower()
    words = set(word.split())
    k = getattr(inst, "k", 0) or 0
    attrs = (e.get("attrs") if e else None) or getattr(inst, "attrs", None) or {}
    child = bool(words & CHILD) or getattr(inst, "age_hint", None) == "child"
    old = bool(words & {"old", "elderly", "grandfather", "grandmother", "grandpa", "grandma", "aged"})
    female = bool(words & FEMALE) or (not (words & MALE) and k % 2 == 1)
    # ---- colours
    sk = {"dark": 2, "brown": 1, "light": 3, "pale": 3, "black": 2, "white": 3, "tan": 4}.get(attrs.get("skin"), None)
    skin = SKIN[sk if sk is not None else k % len(SKIN)]
    hair = HAIR_NAMED.get(e.get("hair")) if e.get("hair") else None
    hair = hair or _color(e.get("hair"), None) or ((206, 204, 200) if old else HAIRC[k % len(HAIRC)])
    hlen = attrs.get("hair_len") or ("long" if female else "short")
    bald = "bald" in words or (old and not female and k % 2 == 0 and not e.get("hair"))
    top, sleeves, bottom, bkind, full = _outfit(e, inst, col, k)
    shoes = (40, 34, 32) if full not in ("dress",) else darker(top, .6)
    role_hand = None
    if _night_on("props3d"):
        try:   # night characters 3 (props3d): the role's hand prop (knight / pirate sword, wizard staff, king sceptre)
            from pydraw.concepts.people import _role_age as _ra3, ROLES as _R3
            role_hand = (_R3.get(_ra3(word)[1] or attrs.get("role") or "") or {}).get("hand")
        except Exception:
            role_hand = None
    if _night_on("roles3d") and not attrs.get("outfit"):
        # rule (night, roles3d): a role word dresses the 3D person in the pixel renderer's role colours (a knight
        # was a blue t-shirt and jeans, a firefighter the same - critic C7 / R12)
        try:
            from pydraw.concepts.people import _role_age, ROLES
            role = _role_age(word)[1] or attrs.get("role")
            R_ = ROLES.get(role) if role else None
        except Exception:
            R_ = None
        if R_:
            if R_.get("top") is not None and not col:
                top = tuple(R_["top"])
            if R_.get("bottom") is not None:
                bottom = tuple(R_["bottom"])
            elif R_.get("dress"):
                bottom = top
            if R_.get("shoes") is not None:
                shoes = tuple(R_["shoes"])
            if R_.get("sleeves"):
                sleeves = "long"
            if R_.get("dress") in ("robe", "gown"):
                bkind = "robe" if R_["dress"] == "robe" else "dress"
                bottom = top
    # wave 12: worn things, chibi proportions, and anthropomorphic animals dressed on this skeleton
    look = getattr(inst, "char_look", None)
    wear = list(attrs.get("wear") or [])
    chibi = bool(attrs.get("chibi"))
    if look:
        from .characters import person_outfit
        skin = tuple(look["fur"])
        bald, female, child, old = True, False, False, False
        top, sleeves, bottom, bkind, full = person_outfit(look, wear, None)
        shoes = darker(skin, .8) if not look.get("hooves") else tuple(look["hooves"])
        if look.get("eye_patch") and not look.get("mask"):
            shoes = tuple(look["eye_patch"])

    # ---- pose
    p = pose_of(inst)
    on_seat = getattr(inst, "bound", None) is not None and getattr(inst, "rel", None) == "on" and not getattr(inst, "riding", False)
    name = CANON_PERSON.get(p, "stand") if p else "stand"
    if name == "sit" and not on_seat:
        name = "sit_ground"
    if getattr(inst, "riding", False) or p == "ride":
        b = getattr(getattr(inst, "bound", None), "concept", "")
        name = "ride" if b not in ("skateboard", "surfboard", "snowboard", "skis", "scooter") else "stand"
        if b in ("bicycle", "motorcycle", "bike", "tricycle", "unicycle") or \
                (CONCEPTS.get(b, {}).get("open_vocab") or {}).get("family") in ("cycle",):
            name = "cycle"   # rule: on a bike the legs go down to the pedals, hands forward on the handlebar
    if getattr(inst, "shoulder_ride", False) and _night_on("shoulders"):
        name = "ride"   # night characters 3 (shoulders): the child straddles the carrier's shoulders
    sleep = p in ("sleep",)
    ra, la, rl, ll_, lean, dy, yaw, hpitch = POSES[name]
    act = attrs.get("action")
    holding = getattr(inst, "holding", None)
    hc = CONCEPTS.get(holding, {}) if holding else {}
    fam = (hc.get("open_vocab") or {}).get("family")
    if holding:
        if holding in TWO_HANDED or fam in ("book", "sheet", "box", "framed") or act == "read":
            ra, la = "hands", "hands"
            if act == "read":
                hpitch = -14
        elif act in ("drink", "eat", "sing") or fam in ("drink",) or holding in ("cup", "wine glass", "microphone", "ice cream", "donut", "apple", "banana", "sandwich", "hot dog"):
            ra = "mouth" if act in ("drink", "eat", "sing") or holding in ("microphone",) else "hold"
        elif fam == "instrument" or holding in ("guitar", "violin", "drum", "flute", "trumpet", "saxophone", "piano"):
            kind = holding
            if holding in ("drum", "drums", "piano"):
                ra, la = "drum", "drum"
            elif holding in ("violin", "viola", "fiddle"):
                ra, la = "bow", "fiddle_neck"   # rule: a violin rests on the left shoulder, the right arm bows
            elif holding in ("flute", "trumpet", "saxophone", "clarinet"):
                ra, la = "flute", "flute"
            else:
                ra, la = "guitar_body", "guitar_neck"
        elif holding in ("umbrella", "kite", "balloon", "flag", "torch", "sword", "cane", "broom", "fishing rod"):
            ra = "hold" if holding not in ("umbrella", "torch", "flag") else "up"
        else:
            ra = "hold"
    if act in HAND_ACTIONS and not holding:
        ra = HAND_ACTIONS[act][0]
        if HAND_ACTIONS[act][1]:
            la = HAND_ACTIONS[act][1]
    prop = attrs.get("prop") if _night_on("props") else None
    if _night_on("props3d") and not holding and not prop and role_hand in ("sword", "cutlass", "ninja_sword", "staff",
                                                                           "sceptre", "broom", "pitchfork"):
        prop = role_hand   # night characters 3 (props3d): the role's own prop, as pixel draws it
    if prop in ("sword", "cutlass", "ninja_sword", "staff", "sceptre", "broom", "pitchfork") and not holding:
        ra = "hold"   # the hand forward at the chest, gripping it
    if prop and not holding:
        # night: the activity's tool in 3D too (pixel draws it as a hand item)
        ra = {"rod": "hold", "lasso": "up", "bubbles": "mouth", "pillow": "up", "letter": "hold", "ladle": "hold",
              "knitting": "hands"}.get(prop, ra)
        if prop == "knitting":
            la = "hands"
    inter = (attrs.get("inter") or {}) if _night_on("inter") else {}
    if inter.get("kind") == "hug":
        ra, la = "hug", "hug"   # rule (night): a hug in 3D = both arms forward round the partner (they face each other)
    elif inter.get("kind") == "whisper" and _night_on("whisper"):
        if inter.get("lead"):
            ra, hpitch = "mouth", hpitch - 4   # night characters 3: a hand cupped at the mouth, leaning to the ear
    elif inter.get("kind") == "give" and not (holding and holding in TWO_HANDED):
        ra = "give"
    elif inter.get("kind") == "hands" and _night_on("hands3d"):
        # rule (night characters 2, hands3d): holding hands in 3D - the inner arm reaches out to the side to the
        # partner's hand (both stood with their arms at their sides)
        side = 1 if getattr(inst, "facing", None) == "right" else -1
        jp = "join_high" if getattr(inst, "high_five", False) else "join"
        if side * HANDS_SIGN > 0:
            ra = jp
        else:
            la = jp
    if name in ("ride", "cycle") and not holding and act not in HAND_ACTIONS:
        ra, la = "reins", "reins"
    if name == "lie":
        ra, la = "down", "down"
    if _night_on("body") and name in ("stand", "sit", "sit_ground") and not holding and not inter and not prop \
            and act not in HAND_ACTIONS and not getattr(inst, "reach", None):
        # (night characters 3, body): the emotion in the whole body, as in pixel (people.py body_)
        from pydraw.concepts.people import JOY_WORDS
        ex_ = e.get("expression") or getattr(inst, "expression", None)
        ew_ = getattr(inst, "expr_word", None)
        if ex_ in ("sad", "sleepy"):
            hpitch, lean = hpitch - 20, lean + 5            # head hangs, shoulders slump
        elif ex_ == "crying":
            ra, la, hpitch, lean = "face", "face", hpitch - 14, lean + 4
        elif ex_ == "angry":
            ra, la, lean = "hips", "hips", lean + 3          # fists on the hips
        elif ex_ == "scared":
            ra, la, lean = "fend", "fend", lean - 7          # hands up in front, recoiling
        elif ex_ == "surprised":
            ra, la, hpitch = "cheeks", "cheeks", hpitch + 5  # hands flung up by the face
        elif ex_ in ("happy", "laughing") and ew_ in JOY_WORDS and name == "stand":
            ra, la, hpitch = "up", "up", hpitch + 8          # arms thrown up in joy

    if _night_on("p3rig") and os.environ.get("PYDRAW_EXP", "").find("p3rig=1") >= 0 and not look and not chibi and not prop:
        # (wave 15 people, p3rig: PYDRAW_EXP p3rig=1) the pixel figure's rig - canon, verb pose, IK contacts, masses -
        # exported as SDF parts; None = a pose / action it does not build yet (this model carries on)
        from pydraw.rig import person3d as _r3
        got = _r3.model(name, ra, la, skin, hair, top, bottom, shoes, sleeves, bkind, child, female, old, hlen, bald,
                        e.get("beard"), e.get("expression"), sleep, holding=holding)
        if got is not None:
            parts_, anchors_, aspect_, height_ = got
            Troot_ = Rigid()
            fac_ = getattr(inst, "facing", None)
            yaw_ = yaw or (20 if name in ("stand", "sit", "sit_ground", "kneel") else 0)
            if yaw_ and fac_ in ("left", "right") and name not in ("ride", "lie"):
                Troot_ = about((0, 0, 0), rot_axis("y", yaw_ if fac_ == "left" else -yaw_))
            for pt in parts_:
                pt.fn = posed(pt.fn, Troot_)
            out_ = Model.of(parts_, aspect=aspect_, height=height_, anchors={a: Troot_.pt(v) for a, v in anchors_.items()})
            out_.front = "-z"
            out_.grip = {"guitar": .5, "violin": .5, "drum": .0, "umbrella": .05, "cup": .4, "microphone": .55}
            return out_
    if os.environ.get("PYDRAW_EXP", "").find("anat3d=1") >= 0:
        # wave 17 wiring trial (depict, critic9 10:57; PYDRAW_EXP anat3d=1, default off): the accepted anatomy man
        from pydraw.anatomy import hooks as _anat
        got = _anat.p3_person(name, ra, la, skin, hair, top, bottom, shoes, female, child, old, bald, e.get("beard"),
                              e.get("expression"), look, chibi, prop, holding, inter, sleep, yaw,
                              getattr(inst, "facing", None))
        if got is not None:
            return got
    # ---- proportions (standing adult; children get a big head and a shorter body)
    hr = .066 if not female else .063
    HC = np.array([0, .895, 0])
    vs = 1.0
    if child:
        hr = .102
        vs = (1 - hr * 2.25) / (1 - .066 * 2.25)
        HC = np.array([0, 1 - hr * 1.25, 0])
    if look or chibi:
        # rule (wave 12): a character's head is big (chibi: about a third of the height); the body below it shrinks
        hr = (.17 if chibi else .125) if look else .15
        vs = (1 - hr * 2.25) / (1 - .066 * 2.25)
        HC = np.array([0, 1 - hr * 1.25, 0])
    sw = (.118 if not female else .105) * (.9 if child else 1)
    hw = .072 if not female else .08
    LT = 1.0   # limb thickness
    if look:
        sw, hw = sw * 1.12, hw * 1.4   # rule: an animal character is round-bellied, with plump limbs
        LT = 1.55 if chibi else 1.4
    elif chibi:
        LT = 1.2
    sv = lambda y: y * vs
    pel = np.array([0, sv(.52), 0])
    hipy = sv(.495)
    shy = sv(.772)
    neck0 = np.array([0, sv(.8), 0])
    la1, la2 = sv(.162), sv(.155)
    ll1, ll2 = sv(.235), sv(.232)
    if old:
        lean += 6
    # torso transform: lean about the pelvis (forward = -z: rotate +y toward -z = negative x-rotation)
    Tt = about(pel, rot_axis("x", -lean))
    Th = Tt @ about(neck0, rot_axis("x", hpitch))
    # wave 14 (stage3d, p3body): the arm hangs from a shoulder joint set a little inside the shoulder line, and a relaxed
    # hanging arm falls close to the thigh - the old A-pose (hands far out from the hips) read as a shop mannequin
    sh = {s: Tt.pt((s * sw * (.94 if BODY[0] else 1.0), shy, 0)) for s in (-1, 1)}
    arms = {}
    for s, nm in ((-1, ra), (1, la)):
        tgt, pole = ARM[nm]
        if BODY[0] and nm == "down":
            tgt = (.142, .47, -.02)
        t = Tt.pt((tgt[0] * s * (sw / .118), sv(tgt[1]) if tgt[1] < 1.0 else tgt[1] * vs, tgt[2]))
        el, hd = ik3(sh[s], t, la1, la2, Tt.vec((pole[0] * s, pole[1], pole[2])))
        arms[s] = (sh[s], el, hd)
    legs = {}
    for s, nm in ((-1, rl), (1, ll_)):
        tgt, pole = LEG[nm]
        hip = np.array([s * hw, hipy, 0])
        ty = hipy + (tgt[1] - .5) if nm in ("ground", "ride") else sv(tgt[1])
        t = np.array([tgt[0] * s, ty, tgt[2]])
        if nm == "seat":
            t = np.array([tgt[0] * s, hipy - ll1 * .08, -ll1 * .98])
        kn, an = ik3(hip, t, ll1, ll2, np.array([pole[0] * s, pole[1], pole[2]]))
        if nm == "seat":   # rule: on a seat the shins hang straight down from the knees
            kn = t
            an = kn + np.array([0, -ll2, .02])
        legs[s] = (hip, kn, an)

    # ---- body SDFs (built in the body frame; the torso / head pieces in their own frames, then posed)
    tw = sw * .86

    def torso_l(p):   # torso frame
        d = rcone(p, pel + np.array([0, .03, 0]), np.array([0, sv(.715), 0]), hw * 1.05, tw * .95)
        d = S.smin(d, S.ellipsoid(p, V(0, sv(.735), 0), V(sw + .012, sv(.055), .066 if not female else .07)), .045)
        if female and not child:
            d = S.smin(d, S.ellipsoid(p, V(0, sv(.68), -.03), V(tw * .8, .045, .055)), .03)
        if BODY[0]:
            # trapezius: the shoulder line slopes down from the neck to the shoulder point (not a flat yoke), and the
            # deltoid is a rounded cap that flows into the upper arm instead of a puffed ball
            for s_ in (-1, 1):
                d = S.smin(d, S.capsule(p, np.array([0, sv(.795), .005]), np.array([s_ * sw * .82, sv(.75), .0]), .028), .035)
        return d
    torso = posed(torso_l, Tt)

    def neck_l(p):
        return S.capsule(p, neck0 - np.array([0, .02, 0]), HC - np.array([0, hr * .6, 0]), .028 if not child else .032)

    def hips_fn(p):
        return S.rbox(p, V(0, hipy + .005, 0), (hw + .02, .055, .066), .05)

    def seg(p, a, b, r1, r2):
        return rcone(p, a, b, r1, r2)

    def arm_upper(p):
        d = None
        for s in (-1, 1):
            a, el, hd = arms[s]
            e_ = seg(p, a, el, .036 * LT, .03 * LT)
            d = e_ if d is None else np.minimum(d, e_)
        return d

    def arm_fore(p):
        d = None
        for s in (-1, 1):
            a, el, hd = arms[s]
            e_ = seg(p, el, hd, .029 * LT, .023 * LT)
            d = e_ if d is None else np.minimum(d, e_)
        return d

    def hands(p):
        d = None
        for s in (-1, 1):
            a, el, hd = arms[s]
            u = hd - el
            u /= np.linalg.norm(u)
            c = hd + u * .022
            e_ = S.ellipsoid(p, V(*c), V(.026, .03, .022) * LT)
            th = S.capsule(p, c, c + np.array([-s * .02, .012, -.012]), .009)
            e_ = np.minimum(e_, th)
            d = e_ if d is None else np.minimum(d, e_)
        return d

    def thighs(p):
        return np.minimum(seg(p, legs[-1][0], legs[-1][1], .058 * LT, .046 * LT), seg(p, legs[1][0], legs[1][1], .058 * LT, .046 * LT))

    def shins(p):
        return np.minimum(seg(p, legs[-1][1], legs[-1][2], .045 * LT, .036 * LT), seg(p, legs[1][1], legs[1][2], .045 * LT, .036 * LT))

    def shoes_fn(p):
        d = None
        for s in (-1, 1):
            kn, an = legs[s][1], legs[s][2]
            u = an - kn
            u /= np.linalg.norm(u)
            fwd = np.array([0, 0, -1.0]) - u * (u[2] * -1)
            fwd = fwd / max(np.linalg.norm(fwd), 1e-6)
            c = an + fwd * .03 - u * .0
            e_ = S.ellipsoid(p, V(*c), (V(.04, .034, .062) if abs(u[1]) > .7 else V(.04, .06, .04)) * LT)
            d = e_ if d is None else np.minimum(d, e_)
        return d

    # garment rules: short sleeves = sleeve to mid upper arm; shorts / skirts / dresses show the shins
    parts = []
    top_fn = [torso]
    if sleeves == "long":
        top_fn += [arm_upper, arm_fore]
    else:
        top_fn += [_sleeve(arms, .6)]
    skin_fns = [posed(neck_l, Tt), hands]
    if sleeves != "long":
        skin_fns += [arm_upper, arm_fore]
    bshow_shin = bkind in ("shorts", "skirt", "dress", "tutu")
    if bkind in ("skirt", "dress", "tutu", "robe"):
        knee_y = min(legs[-1][1][1], legs[1][1][1])
        flare = .09 if bkind != "tutu" else .16
        lo = (knee_y + .02) if bkind != "robe" else .06

        def skirt(p, lo=lo):
            q = p - np.array([0, hipy, 0])
            spread = max(np.linalg.norm(legs[-1][1][[0, 2]] - legs[1][1][[0, 2]]), .1)
            top_r, bot_r = hw + .03, max(hw + flare, spread * .55 + .05)
            h = max(hipy + .06 - lo, .05)
            t = np.clip((hipy + .06 - p[:, 1]) / h, 0, 1)
            r = top_r + (bot_r - top_r) * t
            zc = np.minimum(legs[-1][1][2], legs[1][1][2]) * t * .6
            rad = np.sqrt(p[:, 0] ** 2 + ((p[:, 2] - zc) * 1.15) ** 2)
            d = np.maximum(rad - r, np.maximum(p[:, 1] - (hipy + .06), lo - p[:, 1]))
            return d * .85
        bottom_fns = [hips_fn, skirt]
        if bkind == "robe":
            bottom_fns += [thighs, shins]
        else:
            skin_fns += [shins, thighs]
    elif bkind == "shorts":
        bottom_fns = [hips_fn, lambda p: np.minimum(seg(p, legs[-1][0], legs[-1][0] + (legs[-1][1] - legs[-1][0]) * .6, .062, .055),
                                                 seg(p, legs[1][0], legs[1][0] + (legs[1][1] - legs[1][0]) * .6, .062, .055))]
        skin_fns += [shins, thighs]
    else:
        bottom_fns = [hips_fn, thighs, shins]
    U = lambda fs: (lambda p: np.minimum.reduce([f(p) for f in fs]))
    if full == "dress" or bkind in ("dress",):
        parts.append(Part(U(top_fn + bottom_fns[:1]), top, k=.02, spec=.2, rough=.6))
        parts.append(Part(U(bottom_fns[1:]), top, k=.02, spec=.2, rough=.6))
    else:
        parts.append(Part(U(top_fn), top, k=.02, spec=.2, rough=.6,
                          pat=("stripes", look["stripes"], 3.2) if look and look.get("stripes") and tuple(top) == tuple(skin) else None))
        parts.append(Part(U(bottom_fns), bottom, k=.02, spec=.15, rough=.7))
    if full == "suit":   # rule: a suit shows a white shirt V and a tie
        def vee(p):
            q = Tt.inv_pts(p)
            d = S.ellipsoid(q, V(0, sv(.71), -.07), V(.035, .065, .03))
            return np.maximum(torso(p) - .004, d)
        parts.append(Part(vee, (240, 240, 236), spec=.2, rough=.5))
        parts.append(Part(lambda p: S.capsule(Tt.inv_pts(p), (0, sv(.755), -.072), (0, sv(.64), -.075), .011), (150, 30, 40), spec=.3, rough=.5))
    parts.append(Part(U(skin_fns), skin, k=.015, spec=.25, rough=.45))
    bw_ = next((w for w in wear if w.get("item") == "boots"), None)
    if bw_ is not None and _night_on("outfit2"):
        # rule (night, outfit2): worn boots = the shoes in the boot colour plus a shaft up the lower shin
        from pydraw.character2d import _boot_default
        shoes = tuple(bw_["color"]) if bw_.get("color") else _boot_default(tuple(look["fur"]) if look else top)

        def boots_fn(p):
            d = None
            for s_ in (-1, 1):
                kn, an = np.asarray(legs[s_][1], float), np.asarray(legs[s_][2], float)
                top_ = an + (kn - an) * .5
                q = seg(p, top_, an, .05 * LT, .046 * LT)
                d = q if d is None else np.minimum(d, q)
            return d
        parts.append(Part(boots_fn, shoes, k=.01, spec=.45, rough=.4))
    parts.append(Part(shoes_fn, shoes, k=.01, spec=.5, rough=.35))
    # belt line between top and trousers (not on dresses)
    if bkind in ("pants", "jeans", "shorts") and full in (None, "outfit", "uniform", "overalls"):
        parts.append(Part(lambda p: S.rbox(Tt.inv_pts(p), V(0, hipy + .052, 0), (hw + .021, .011, .067), .01), (58, 44, 34), spec=.5, rough=.3))

    # ---- head (head frame: centre HC, faces -z), posed by Th
    if look:
        from .characters import head3d
        head_parts, Hh = head3d(look, HC, hr, "sleepy" if sleep else (e.get("expression") or getattr(inst, "expression", None)), chibi or bool(look))
    else:
        head_parts = _head(hr, HC, skin, hair, hlen, bald, e.get("beard"), e.get("expression"), sleep, female, child, old, k)
        Hh = None
    if wear:
        from .characters import head_wear, body_wear, Head
        if Hh is None:
            Hh = Head()
            # rule: a person's hat sits on the hair, which is bigger than the skull
            Hh.c, Hh.r = HC + np.array([0, hr * .12, hr * .06]), hr
            Hh.a = np.array([hr * 1.14, hr * 1.12, hr * 1.16]) if not bald else np.array([hr * 1.06, hr * 1.02, hr * 1.06])
            Hh.top = Hh.c[1] + Hh.a[1]
            Hh.eyes = [HC + np.array([s * hr * .36, hr * .12, -hr * .98]) for s in (-1, 1)]
            Hh.er = hr * .13
        fs_ = -1 if getattr(inst, "facing", None) == "left" else 1
        head_parts += head_wear(wear, Hh, fs_, person=not look)
    for pt in head_parts:
        pt.fn = posed(pt.fn, Th)
    parts += head_parts

    if wear or look:
        # wave 12: neckwear / cape / backpack / apron on the torso anchors (torso frame, posed with the lean)
        from .characters import body_wear, tail3d
        zs = np.linspace(-.3, .3, 241)
        def _surf(y, front=True):
            q = np.stack([np.zeros_like(zs), np.full_like(zs, y), zs], -1)
            d = torso_l(q)
            ins = np.nonzero(d < 0)[0]
            return float(zs[ins[0]] if front else zs[ins[-1]]) if len(ins) else (-.07 if front else .07)
        B = dict(neck=np.array([0, sv(.79), _surf(sv(.74))]), neck_r=.035 if not look else .05, chest_z=_surf(sv(.66)),
                 back_z=_surf(sv(.66), False), sh_y=shy, sw=sw, hip_y=hipy, ground=-dy, torso=torso_l, skirt_z=_surf(hipy + .02) - .02)
        if look:
            B["fur"] = tuple(look["fur"])   # night: a cape with no colour picks a colour that is not the fur's
        bw_ = body_wear(wear, B, -1 if getattr(inst, "facing", None) == "left" else 1)
        for pt in bw_:
            pt.fn = posed(pt.fn, Tt)
        parts += bw_
        if look:
            parts += tail3d(look, np.array([0, hipy - .01, _surf(hipy + .02, False) - .01]), e.get("expression"), 1.0,
                            -1 if getattr(inst, "facing", None) == "left" else 1)

    # ---- held instruments: drumsticks in the hands
    if ra == "drum":
        sticks = [(arms[s][2], arms[s][2] + Tt.vec((0, .02, -.12))) for s in (-1, 1)]
        parts.append(Part(lambda p: np.minimum(S.capsule(p, *sticks[0], .007), S.capsule(p, *sticks[1], .007)), (210, 180, 130), spec=.4, rough=.4))

    # ---- whole-body placement: heading turn, lying down
    anchors = {"hand": arms[-1][2] + (arms[-1][2] - arms[-1][1]) / np.linalg.norm(arms[-1][2] - arms[-1][1]) * .02,
               "hands": (arms[-1][2] + arms[1][2]) * .5 + np.array([0, 0, -.03]),
               "head": Th.pt(HC + np.array([0, hr, 0]))}
    anchors["hand_top"] = anchors["hand"]
    if ra in ("guitar_body",):
        anchors["hand"] = anchors["hands"] = Tt.pt((.06, sv(.6), -.13))
    if ra == "drum":
        anchors["hand"] = anchors["hands"] = Tt.pt((0, sv(.36), -.3))
    if ra == "bow":
        anchors["hand"] = anchors["held"] = Tt.pt((.1, sv(.7), -.12))
    if ra == "flute":
        anchors["hand"] = anchors["hands"] = (arms[-1][2] + arms[1][2]) * .5
    two = ra == la and ra in ("hands", "drum", "flute")
    anchors["held"] = anchors["hands"] if two else anchors["hand"]
    if ra in ("guitar_body", "drum", "flute"):
        anchors["held"] = anchors["hand"]
    anchors["seat"] = np.array([0, hipy - .055, 0])
    if prop and not holding:
        hnd = np.asarray(anchors["hand"], float)
        if prop == "rod":
            tip = hnd + np.array([0, .5, -.55])
            parts.append(Part(lambda p, a=hnd, b=tip: S.capsule(p, a, b, .007), (110, 80, 55), spec=.3, rough=.5))
            low = np.array([tip[0], .02, tip[2] - .05])
            parts.append(Part(lambda p, a=tip, b=low: S.capsule(p, a, b, .0025), (235, 235, 235), spec=.2, rough=.6))
            parts.append(Part(lambda p, c=low + np.array([0, .03, 0]): S.sphere(p, c, .018), (220, 50, 50), spec=.5, rough=.3))
        elif prop == "lasso":
            loop = np.array([hnd[0], max(hnd[1] + .14, 1.1), hnd[2]])
            parts.append(Part(lambda p, c=loop: S.torus(p, c, .15, .008), (200, 170, 110), spec=.2, rough=.7))
            parts.append(Part(lambda p, a=hnd, b=loop + np.array([.15, 0, 0]): S.capsule(p, a, b, .006), (200, 170, 110), spec=.2, rough=.7))
        elif prop == "bubbles":
            for j, (dx, dy_, dz, r_) in enumerate(((.12, .1, -.15, .04), (.22, .2, -.2, .03), (.05, .28, -.25, .05), (.3, .32, -.1, .035))):
                c_ = hnd + np.array([dx, dy_, dz])
                parts.append(Part(lambda p, c=c_, r=r_: S.sphere(p, c, r), (190, 225, 250), spec=.95, rough=.05))
        elif prop == "pillow":
            c_ = hnd + np.array([0, .07, 0])
            parts.append(Part(lambda p, c=c_: S.rbox(p, c, (.11, .06, .04), .035), (246, 244, 240), spec=.1, rough=.9))
        elif prop == "letter":
            c_ = hnd + np.array([0, .04, -.02])
            parts.append(Part(lambda p, c=c_: S.rbox(p, c, (.05, .035, .004), .002), (246, 244, 236), spec=.1, rough=.8))
        elif prop == "ladle":
            low = hnd + np.array([0, -.3, -.15])
            parts.append(Part(lambda p, a=hnd, b=low: S.capsule(p, a, b, .008), (150, 105, 60), spec=.2, rough=.6))
        elif prop in ("sword", "cutlass", "ninja_sword"):
            # night characters 3 (props3d): a blade raised from the fist, a crossguard and a dark grip
            tip = hnd + np.array([0, .36, -.14])
            steel = (205, 210, 220)
            parts.append(Part(lambda p, a=hnd + np.array([0, .04, -.015]), b=tip: S.capsule(p, a, b, .011), steel, spec=.9, rough=.15))
            parts.append(Part(lambda p, a=hnd + np.array([-.045, .035, -.012]), b=hnd + np.array([.045, .035, -.012]):
                              S.capsule(p, a, b, .008), (190, 150, 60), spec=.7, rough=.3))
            parts.append(Part(lambda p, a=hnd + np.array([0, -.04, .015]), b=hnd + np.array([0, .03, -.01]): S.capsule(p, a, b, .01),
                              (60, 40, 30), spec=.2, rough=.7))
        elif prop in ("staff", "broom", "pitchfork", "sceptre"):
            # night characters 3 (props3d): a long pole held upright (a wizard's staff with a glowing orb, a gold sceptre)
            sc = prop == "sceptre"
            top_ = hnd + np.array([0, .14 if sc else .42, 0])
            bot_ = hnd + np.array([0, -.08, 0]) if sc else np.array([hnd[0], .01, hnd[2]])
            parts.append(Part(lambda p, a=bot_, b=top_: S.capsule(p, a, b, .01 if sc else .013),
                              (215, 175, 70) if sc else (120, 85, 55), spec=.6 if sc else .2, rough=.3 if sc else .7))
            if prop in ("staff", "sceptre"):
                parts.append(Part(lambda p, c=top_ + np.array([0, .03, 0]): S.sphere(p, c, .03 if sc else .04),
                                  (230, 60, 70) if sc else (150, 210, 255), spec=.9, rough=.1))
            elif prop == "broom":
                parts.append(Part(lambda p, c=bot_ + np.array([0, .06, 0]): S.rbox(p, c, (.05, .06, .02), .015), (200, 160, 80),
                                  spec=.1, rough=.9))
        elif prop == "knitting":
            parts.append(Part(lambda p, c=np.array([.12, .05, -.22]): S.sphere(p, c, .05), (205, 75, 95), spec=.05, rough=.95))
            hh = np.asarray(anchors.get("hands", hnd), float)
            parts.append(Part(lambda p, a=hh + np.array([-.06, .04, 0]), b=hh + np.array([.06, -.03, 0]): S.capsule(p, a, b, .004),
                              (205, 190, 150), spec=.3, rough=.5))
    Troot = Rigid(t=(0, dy, 0))
    fac = getattr(inst, "facing", None)
    if inter.get("kind") in ("hug", "give", "dance", "argue", "table") and not yaw:
        yaw = 60 if inter.get("kind") == "hug" else 40   # night: partners turn to each other (a hug nearly side-on)
    if getattr(inst, "turn_to", None) and not yaw:
        yaw = 38   # rule: people facing each other (talking, sharing, meeting) turn toward one another
    if yaw and fac in ("left", "right") and name != "ride":
        Troot = about((0, 0, 0), rot_axis("y", yaw if fac == "left" else -yaw)) @ Troot
    if name == "lie":
        # rule: lying = the standing body laid on its side along x (head to one end), resting on y=0
        Troot = Rigid(t=(0, -.29, 0)) @ about((0, .5, 0), rot_axis("z", 90 if k % 2 == 0 else -90))
    for pt in parts:
        pt.fn = posed(pt.fn, Troot)
    anchors = {a: Troot.pt(v) for a, v in anchors.items()}
    out = Model.of(parts, aspect=.42 if name != "lie" else 1.05, height=1.0 if name != "lie" else .36, anchors=anchors)
    out.front = "-z"
    out.grip = {"guitar": .5, "violin": .5, "drum": .0, "umbrella": .05, "cup": .4, "microphone": .55}
    return out


def _sleeve(arms, frac):
    def fn(p):
        d = None
        for s in (-1, 1):
            a, el, hd = arms[s]
            e_ = rcone(p, a, a + (el - a) * frac, .041, .037)
            d = e_ if d is None else np.minimum(d, e_)
        return d
    return fn


def _head(hr, HC, skin, hair, hlen, bald, beard, expr, sleep, female, child, old, k):
    """head, hair, face; head frame (centre HC, looking along -z)"""
    c = HC
    parts = []

    def skull(p):
        d = S.sphere(p, V(*c), hr)
        d = S.smin(d, S.ellipsoid(p, V(*(c + np.array([0, -hr * .36, -hr * .1]))), V(hr * .74, hr * .64, hr * .8)), hr * .3)  # jaw
        q = p.copy()
        q[:, 0] = np.abs(q[:, 0])
        d = S.smin(d, S.ellipsoid(q, V(*(c + np.array([hr * 1.0, -hr * .05, hr * .05]))), V(hr * .16, hr * .28, hr * .2)), hr * .1)   # ears
        d = S.smin(d, S.ellipsoid(p, V(*(c + np.array([0, -hr * .12, -hr * .98]))), V(hr * .14, hr * .2, hr * .16)), hr * .1)   # nose
        return d
    parts.append(Part(skull, skin, spec=.3, rough=.4))
    # hair: a cap cut by a fringe line; long hair falls behind the shoulders; curly hair is bumpy and big
    if not bald:
        def hair_fn(p):
            q = p - c
            big = 1.3 if hlen == "curly" else 1.0
            cap = S.ellipsoid(p, V(*(c + np.array([0, hr * .16, hr * .1]))), V(hr * 1.1 * big, hr * 1.07 * big, hr * 1.1 * big))
            fr = hr * (.62 - 3.0 * np.maximum(np.abs(q[:, 0]) / hr - .35, 0) * .3) * (1.0 if hlen != "curly" else 1.05)
            cut = -(q[:, 1] - np.where(q[:, 2] < -hr * .15, fr, -hr * .25))
            d = np.maximum(cap, cut)
            if hlen == "long":
                back = S.rbox(p, V(*(c + np.array([0, -hr * 1.15, hr * .35]))), (hr * 1.08, hr * 1.25, hr * .65), hr * .5)
                back = np.maximum(back, -(q[:, 2] + hr * .05))
                d = S.smin(d, back, hr * .2)
            if hlen == "curly":
                d = d * .8 + hr * .12 * (S.noise3(p / hr * 2.2) - .5)
            return d
        parts.append(Part(hair_fn, hair, k=hr * .08, spec=.35, rough=.4, tex="fur"))
    if beard:
        bc = (206, 204, 200) if old else hair
        L = 1.5 if beard == "long" else .8

        def beard_fn(p):
            d = S.ellipsoid(p, V(*(c + np.array([0, -hr * (.55 + .2 * L), -hr * .55]))), V(hr * .78, hr * .45 * L + hr * .2, hr * .55))
            d = np.maximum(d, -(S.ellipsoid(p, V(*(c + np.array([0, -hr * .35, -hr * .9]))), V(hr * .3, hr * .12, hr * .4))))
            return np.maximum(d, (p[:, 1] - (c[1] - hr * .2)))
        parts.append(Part(beard_fn, bc, k=hr * .1, spec=.15, rough=.8, tex="fur"))
        parts.append(Part(lambda p: S.capsule(p, c + np.array([-hr * .35, -hr * .3, -hr * .95]), c + np.array([hr * .35, -hr * .3, -hr * .95]), hr * .1),
                          bc, spec=.15, rough=.8))
    # eyes / brows / mouth by expression
    ex = expr or ("happy" if k % 3 != 2 else None)
    if ex == "sleepy":
        sleep = True   # wave 12: sleepy = eyes shut (half-closed lids read as shut at this size)
    ey = c + np.array([0, hr * .12, -hr * .93])
    er = hr * (.13 if not child else .16)
    dx = hr * .36
    if sleep:
        parts.append(Part(lambda p: np.minimum(S.capsule(p, ey + np.array([-dx - er, -er * .2, 0]), ey + np.array([-dx + er, -er * .2, 0]), er * .28),
                                               S.capsule(p, ey + np.array([dx - er, -er * .2, 0]), ey + np.array([dx + er, -er * .2, 0]), er * .28)),
                          (50, 35, 30), spec=.2, rough=.5))
    else:
        big = 1.3 if ex in ("surprised", "scared") else 1.0
        if ex == "winking":   # wave 12: the screen-right eye winks (a closed arc), the other stays open
            parts.append(Part(lambda p: np.minimum(S.ellipsoid(p, V(*(ey + np.array([-dx, 0, 0]))), V(er * .8, er, er * .6)),
                                                   S.capsule(p, ey + np.array([dx - er, -er * .1, -er * .2]), ey + np.array([dx + er, -er * .1, -er * .2]), er * .28)),
                              (28, 22, 20), spec=1.0, rough=.06))
        else:
            parts.append(Part(lambda p: np.minimum(S.ellipsoid(p, V(*(ey + np.array([-dx, 0, 0]))), V(er * .8 * big, er * big, er * .6)),
                                                   S.ellipsoid(p, V(*(ey + np.array([dx, 0, 0]))), V(er * .8 * big, er * big, er * .6))),
                              (28, 22, 20), spec=1.0, rough=.06))
        hl = ey + np.array([er * .3, er * .35, -er * .55])
        parts.append(Part(lambda p: np.minimum(S.sphere(p, V(*(hl - np.array([dx, 0, 0]))), er * .28), S.sphere(p, V(*(hl + np.array([dx, 0, 0]))), er * .28)),
                          (255, 255, 255), spec=1.0, rough=.05))
    # brows: angle by expression (angry: inner ends down; sad / scared: inner ends up)
    tilt = {"angry": -.5, "sad": .5, "scared": .45, "crying": .5, "surprised": 0, "shouting": -.35}.get(ex, 0)
    by_ = ey[1] + er * (2.0 if ex in ("surprised", "scared") else 1.6)
    bcol = darker(hair, .8) if not bald else darker(skin, .7)
    bw_ = er * 1.25
    br = []
    for s in (-1, 1):
        inner = np.array([s * (dx - bw_ * .9), by_ + tilt * er * .9, ey[2] - er * .1])
        outer = np.array([s * (dx + bw_ * .9), by_ - tilt * er * .3, ey[2] + er * .35])
        br.append((inner, outer))
    parts.append(Part(lambda p: np.minimum(S.capsule(p, *br[0], er * .22), S.capsule(p, *br[1], er * .22)), bcol, spec=.2, rough=.6))
    # mouth
    my = c[1] - hr * .47
    mz = c[2] - hr * .9
    if ex == "winking":
        ex = "happy"
    if ex in ("laughing", "surprised", "shouting", "scared", "crying"):
        w_, h_ = {"laughing": (.32, .2), "surprised": (.16, .2), "shouting": (.26, .26), "scared": (.22, .12), "crying": (.26, .14)}[ex]
        parts.append(Part(lambda p: S.ellipsoid(p, V(0, my, mz), V(hr * w_, hr * h_, hr * .12)), (120, 40, 45), spec=.4, rough=.4))
    else:
        cur = {"happy": 1.0, "sad": -1.0, "angry": -.6}.get(ex, .25)
        R_ = hr * .34

        def mouth(p):
            x, y = p[:, 0], p[:, 1] - (my + cur * R_ * .62)
            ring = np.abs(np.sqrt(x * x + y * y) - R_ * (.85 if cur > 0 else .75)) - hr * .045
            side = (y * np.sign(cur) if cur != 0 else 0) + R_ * .25 if abs(cur) > .3 else np.abs(p[:, 1] - my) - hr * .03
            arc = np.maximum(ring, side) if abs(cur) > .3 else np.maximum(np.abs(x) - hr * .22, np.abs(p[:, 1] - my) - hr * .035)
            return np.maximum(arc, np.abs(p[:, 2] - mz) - hr * .14)
        parts.append(Part(mouth, (150, 60, 60), spec=.3, rough=.4))
    if ex == "crying":
        parts.append(Part(lambda p: np.minimum(S.capsule(p, ey + np.array([-dx, -er, -er * .3]), ey + np.array([-dx - er * .2, -hr * .55, -er * .1]), er * .2),
                                               S.capsule(p, ey + np.array([dx, -er, -er * .3]), ey + np.array([dx + er * .2, -hr * .55, -er * .1]), er * .2)),
                          (140, 200, 250), spec=1, rough=.05))
    if (female or child) and ex in ("happy", "laughing", None):
        parts.append(Part(lambda p: np.maximum(skull(p) - .0015, np.minimum(S.sphere(p, V(*(c + np.array([-hr * .55, -hr * .25, -hr * .75]))), hr * .2),
                                                                          S.sphere(p, V(*(c + np.array([hr * .55, -hr * .25, -hr * .75]))), hr * .2))),
                          (236, 150, 140), spec=.2, rough=.5))
    return parts
