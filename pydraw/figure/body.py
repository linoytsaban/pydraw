"""pydraw.figure.body: full human figures drawn 2D-first (wave 20, body lane; knob body2d, default OFF).

Public API (for the contact lane and critic13):
    C = body.canon(style, age, sex, build, px, seed)            body_canon.canon (head units, ranges by seed)
    pose = body.pose_for(name, act, seed, **over)               body_pose: names = POSES, acts = ACTS
    B = body.pose_body(C, pose, x, y_feet, stature_px, facing, targets=None, seat=None)
        -> body_pose.Body: B.J landmarks in canvas px (crown head chin neck_top neck chest waist pelvis back
           sh_n/f el_n/f wr_n/f hand_n/f tip_n/f hip_n/f kn_n/f an_n/f heel_n/f toe_n/f), B.s px per head,
           B.claim() (verb, act, J, H, heads_tall, support, knee / elbow flexion, lean, bend, com)
        targets: {'hand_near': (x, y), 'hand_far': (x, y), 'foot_near'/'foot_far': (x, y)} solved by 2-bone IK
        with the bend signs kept (elbows down / back, knees forward); seat: (x, y) of the seat surface
    layer = body.draw(B, look, style, light=..., pixel=...)     body_draw.render -> Layer (C, A, P)
    body.figure_image(...)                                      a standalone figure on a plain ground (sheets, tests)
Scene hook: concepts/people.draw_person calls draw_scene_person(cv, ctx, inst, locals()) when PYDRAW_EXP body2d=1;
it returns False (old drawer) for what it does not build. When it draws it sets inst.hand / inst.hand2 (palms),
inst.head (as the old drawers expect), inst.body2d (the Body) and inst.body2d_claim (the claim dict).
"""
import math
import os
import numpy as np

from .body_canon import canon, age_years, srng
from .body_pose import pose_for, solve, screen_ik, verb_from_text, POSES, ACTS, Body
from . import body_draw

LAST = []          # claims of the figures drawn in this process (bench/body_measure.py, critic13)

__all__ = ["canon", "pose_for", "pose_body", "draw", "figure_image", "draw_scene_person", "POSES", "ACTS"]


def knob(name, default="0"):
    for kv in os.environ.get("PYDRAW_EXP", "").split(","):
        if "=" in kv:
            k, v = kv.split("=", 1)
            if k.strip() == name:
                return v.strip()
    return default


def pose_body(C, pose, x, y_feet, stature_px, facing=1, targets=None, seat=None, ground_y=None):
    B = solve(C, pose)
    B.facing = 1 if facing >= 0 else -1
    s = stature_px / C["N"]
    J3 = B.J3
    if seat is not None and pose.meta.get("ground") == "seat":
        # the ischia on the seat surface: the hip joints sit a quarter of the pelvis depth above it (phys-015)
        hip_u = J3["pelvis"][1]
        y0 = seat[1] + (hip_u - C["hip_d"] * .3) * s
        B.project(0, y0, s)
        dx = seat[0] - B.J["pelvis"][0]
        B.project(dx, y0, s)
        gy = ground_y if ground_y is not None else y_feet
        if gy is not None:
            for sd in ("n", "f"):
                an = B.J["an_" + sd]
                kn = B.J["kn_" + sd]
                reach = C["shin"] * s
                # a seat higher than the knee: the shin hangs plumb and the foot dangles (never a straight diagonal
                # leg reaching for a far floor); a low seat: the foot is planted on the ground (phys-015)
                tgt = (kn[0] + (an[0] - kn[0]) * .3, min(gy - C["ankle_h"] * s, kn[1] + reach * .98))
                if tgt[1] > kn[1] + reach * .3:
                    screen_ik(B, "f" + sd, tgt)
    else:
        B.project(0, y_feet, s)
        # centre: standing figures on the support (pelvis over the feet) at x
        if pose.meta.get("ground") in ("feet", "knee"):
            ref = (B.J["an_n"][0] + B.J["an_f"][0]) / 2 if pose.meta.get("support") != "far" else B.J["an_f"][0]
            ref = ref * .5 + B.J["pelvis"][0] * .5
        else:
            ref = B.J["pelvis"][0]
        B.project(x - ref, y_feet, s)
    for key, limb in (("hand_near", "n"), ("hand_far", "f"), ("foot_near", "fn"), ("foot_far", "ff")):
        t = (targets or {}).get(key)
        if t is not None:
            screen_ik(B, limb, t)
    return B


def draw(B, look, style="paint", light=(-.6, -.65), sky=(150, 190, 240), key=(255, 248, 235), night=False, pixel=False):
    return body_draw.render(B, look, style, light, sky, key, night, pixel)


DEFAULT_LOOK = dict(skin=(228, 184, 150), top=(70, 110, 170), bottom=(60, 58, 70), shoes=(60, 42, 34), hair=(70, 46, 32),
                    style="short", sleeves=True)


def look_for(seed, sex="m", age=30, **over):
    """a plausible look for standalone sheets (the scene hook takes draw_person's own WHO decisions instead)"""
    r = srng(seed, "look", sex, age)
    skins = [(244, 210, 182), (228, 184, 150), (198, 150, 112), (160, 112, 80), (112, 76, 54)]
    hairs = [(30, 24, 22), (70, 46, 32), (120, 80, 44), (200, 160, 100), (150, 60, 30)]
    tops = [(70, 110, 170), (170, 60, 55), (90, 130, 80), (220, 190, 120), (120, 90, 140), (230, 228, 220), (60, 70, 90)]
    bots = [(60, 58, 70), (70, 90, 130), (120, 100, 80), (40, 40, 46), (150, 130, 100)]
    L = dict(skin=r.choice(skins), hair=r.choice(hairs), top=r.choice(tops), bottom=r.choice(bots),
             shoes=r.choice([(60, 42, 34), (30, 28, 30), (120, 80, 50)]), sleeves=r.random() < .6,
             style=("short" if sex == "m" else r.choice(["long", "pony", "bun", "long"])))
    if sex == "f" and r.random() < .45:
        L["skirt"] = True
        L["bottom"] = r.choice([(150, 60, 70), (60, 80, 140), (90, 110, 70), (60, 58, 70)])
    if age >= 60:
        L["hair"] = r.choice([(200, 200, 205), (170, 170, 175), (235, 235, 235)])
    if sex == "m" and age >= 25 and r.random() < .3:
        L["beard"] = True
    L.update(over)
    return L


def figure_image(name="stand", act=None, style="paint", size=512, stature=None, seed=0, sex="m", age=30,
                 build="normal", look=None, facing=1, bg=(206, 214, 200), ground=(150, 160, 120), book=False, chibi=False):
    """a standalone figure on a plain two-tone ground (sheets / tests): HxWx3 uint8 and the Body"""
    pixel = style == "pixel"
    W = size // 2 if pixel else size
    from .body_canon import stature_k
    stature = (stature or size * .7 * stature_k(age)) / (2 if pixel else 1)
    C = canon(style, age, sex, build, stature, seed, chibi=chibi, book=book)
    pose = pose_for(name, act, seed)
    gy = W * .88
    seat = None
    if pose.meta.get("ground") == "seat":
        seat = (W * .5, gy - (C["ankle_h"] + C["shin"] + .1) * stature / C["N"])   # seat at knee height (human-090)
    B = pose_body(C, pose, W * .5, gy, stature, facing, seat=seat, ground_y=gy)
    lk = look or look_for(seed, sex, age)
    L = draw(B, lk, style, pixel=pixel)
    img = np.zeros((W, W, 3), np.float32)
    img[:] = bg
    img[int(gy) - 2:] = ground
    if seat is not None:
        # a plain stool under the seat so the sitter reads
        x0, x1 = int(seat[0] - stature * .12), int(seat[0] + stature * .12)
        img[int(seat[1]):int(seat[1] + stature * .03), max(0, x0):x1] = (110, 80, 55)
        for xx in (x0 + 2, x1 - 4):
            img[int(seat[1]):int(gy), max(0, xx):max(0, xx) + max(2, int(stature * .015))] = (95, 68, 48)
    # contact shadow (human-477 / scale.md G1)
    ys, xs = np.mgrid[0:W, 0:W]
    cx = B.J["pelvis"][0]
    rx, ry = stature * .16, max(1.5, stature * .022)
    sh = (((xs - cx) / rx) ** 2 + ((ys - gy) / ry) ** 2) < 1
    if pose.meta.get("support") != "air":
        img[sh] = img[sh] * .7
    xa, ya = max(0, L.x0), max(0, L.y0)
    xb, yb = min(W, L.x0 + L.w), min(W, L.y0 + L.h)
    a = L.A[ya - L.y0:yb - L.y0, xa - L.x0:xb - L.x0][..., None]
    c = L.C[ya - L.y0:yb - L.y0, xa - L.x0:xb - L.x0]
    if pixel:
        a = (a > .5).astype(np.float32)
    img[ya:yb, xa:xb] = img[ya:yb, xa:xb] * (1 - a) + c * a
    out = np.clip(img, 0, 255).astype(np.uint8)
    if pixel:
        out = np.repeat(np.repeat(out, 2, 0), 2, 1)
    return out, B


# ------------------------------------------------------------------------------------------------ scene hook
UNSUPPORTED_POSES = {"climbing", "yoga", "kicking", "swimming", "hanging", "flying", "crawling"}
RIG_NAME = {"stand": "stand", "walk": "walk", "run": "run", "jump": "jump", "kneel": "kneel", "sleep": "sleep",
            "lie": "lie", "sit": "sit", "sit_ground": "sit_ground", "cross_legged": "cross_legged"}
RIG_ACT = {"wave": "wave", "point": "point", "cheer": "cheer", "hold_up": "hold_up", "hands": "hands", "carry": "carry",
           "carry_hip": "carry_hip", "carry_side": "carry_side", "hold": "hold", "knit": "knit", "rod": "rod",
           "staff": "staff", "cane": "cane", "prop_up": "hold_up", "chop": "chop", "feed": "feed", "reach_up": "reach_up",
           "leash": "leash", "reins": "reins", "handlebar": "handlebar", "hug": "hug", "pray": "pray", "drink": "drink",
           "violin": "violin", "dance": "dance", "garden": "garden", "throw": "throw", "push": "push", "sad": "sad",
           "akimbo": "akimbo", "scared": "scared", "surprised": "surprised", "hip": "hip", "pockets": "pockets",
           "work_at": "work_at"}


def _style_of(cv, ctx):
    if getattr(cv, "ss", 2) == 1:
        return "pixel", False, False
    sc = getattr(ctx, "scene", None) or {}
    text = (sc.get("text") or "").lower()
    from . import style_for
    st, var = style_for(text, sc, None)
    if st == "pixel":
        st = "paint"
    book = any(w in text for w in ("children's book", "childrens book", "storybook", "picture book", "cartoon", "comic"))
    post = sc.get("style") in ("comic", "pop")      # a later pass inks colour edges itself (styles.comic)
    return st, book, post


def _verb(cv, ctx, inst, D):
    """(pose name, act) or None when the body path does not build this person yet"""
    if D.get("shoulder_ride") or D.get("in_chair") or D.get("chibi") or getattr(inst, "_rider", None) is not None:
        return None
    if D.get("role_name") == "ninja":
        return None
    pose = D.get("pose")
    if pose in UNSUPPORTED_POSES:
        return None
    try:
        from ..rig.person_px import _verb as _rv
        v = _rv(D, inst)
    except Exception:
        v = None
    sc = getattr(ctx, "scene", None) or {}
    people = [e for e in sc.get("entities", []) if e.get("concept") == "person"]
    single = len(people) == 1          # one person entity (a count of them shares the verb: "three women gleaning")
    tname, tact = verb_from_text(sc.get("text") or "") if single else (None, None)
    if v is None:
        if pose in (None, "standing", "arms_up", "dancing", "walking", "running", "sitting", "kneeling", "lying",
                    "sleeping", "jumping"):
            name = {"walking": "walk", "running": "run", "sitting": "sit", "kneeling": "kneel", "lying": "lie",
                    "sleeping": "sleep", "jumping": "jump"}.get(pose, "stand")
            act = "cheer" if pose == "arms_up" else ("dance" if pose == "dancing" else None)
        else:
            return None
        if D.get("hand_item") in ("guitar", "banjo", "jumprope", "lasso", "pillow", "bubbles", "paperplane"):
            return None
    else:
        name, act, opts = v
        name = RIG_NAME.get(name, "stand")
        if act == "potter" or act == "shoulders":
            return None
        act = RIG_ACT.get(act, None) if act else None
        if name == "sit" and opts.get("astride"):
            name = "ride"
    if tname in ("bend", "wind") and name in ("stand", "walk"):
        name = tname
    if tact and act is None and name not in ("lie", "sleep"):
        act = tact
    tx = " " + (sc.get("text") or "").lower() + " "
    if any(w in tx for w in (" on his shoulder", " on her shoulder", " on his back", " on her back", " over his shoulder",
                             " over her shoulder", " on their shoulders")) and act in (None, "carry", "hold", "carry_side"):
        act = "carry_back"                # a sack on the shoulder: trunk forward 18-32 deg under the load (copy P1 town)
    if tact == "lead" and act in (None, "staff", "hold", "cane"):
        name, act = "walk", "lead"            # leading an animal: walking, the lead hand forward (a tool rides in the far hand)
    if name == "kneel" and act == "pray":
        name = "kneel2"
    if act == "work_at":
        act = "paint"
    return name, act


def draw_scene_person(cv, ctx, inst, D):
    """the draw_person hook (knob body2d, default OFF). Returns True when it drew the person."""
    if knob("body2d", "0") == "0":
        return False
    if D.get("age") == "baby" and not D.get("toddler"):
        return False
    v = _verb(cv, ctx, inst, D)
    if v is None:
        return False
    name, act = v
    style, book, post = _style_of(cv, ctx)
    pixel = style == "pixel"
    age = age_years(D.get("age") or "adult")
    if D.get("toddler"):
        age = 2.5
    sex = "f" if D.get("fem") else "m"
    try:
        from ..rig.person_px import _build
        build = _build(D, inst)
    except Exception:
        build = "normal"
    x, y, h, f = D["x"], D["y"], D["h"], D["f"]
    if getattr(inst, "lean", None):
        return False                       # leaning on a post / tree: the old drawer rests the back on it (critic13 16:54)
    if pixel and h >= 60 and name in ("stand", "walk") and act in (None, "cane", "staff", "hip", "pockets", "hold", "akimbo",
                                                                    "sad", "carry_side") and knob("body2d_hero", "0") == "0":
        # pixel figures of 120+ output px standing or walking: the old drawer's capped face and clean figure read better
        # than this lane's (critic13 16:44 #12, 16:54 held-out); body2d keeps the verb poses there (bend, sit, kneel, dance...)
        return False
    if pixel and h > getattr(cv, "h", 1e9) * .85 and knob("body2d_hero", "0") == "0":
        # a pixel hero crop (the figure taller than the frame): the old drawer's big anime face reads better than this
        # lane's symbol face at that size (r1c 20 / r2t 05, looked); body2d_hero=1 draws it anyway
        return False
    astride = name == "ride"
    seed = int(abs(x) * 131 + abs(y) * 17 + getattr(inst, "k", 0) * 7919) & 0xffff
    C = canon(style, age, sex, build, h, seed, book=book)
    pname = "sit" if astride else name
    over = {}
    if astride:
        over = dict(hn=(44, 60), kn=(55, 80), an=(16, 24), hf=(44, 60), kf=(55, 80), af=(16, 24), lean=(-4, 6), yaw=(78, 88))
    if name in ("walk", "run", "bend", "wind", "kneel", "kneel2") or astride or D.get("handlebar"):
        over.setdefault("yaw", (66, 86))
    if age >= 60 and pname in ("stand", "walk") and act not in ("reach_up", "cheer", "wave"):
        # age reads from posture: head forward 0.1-0.25 H, knees 5-15 deg, upper back rounded (human-409, human-408)
        over.setdefault("lean", (2, 6))      # the upper back rounds; the trunk does not tip over the legs
        over.setdefault("bend", (10, 16))
        over.setdefault("hp", (6, 12))
        over.setdefault("kn", (8, 16))       # soft knees (human-409 knee flex 5-15)
    tl = getattr(inst, "tug_lean", None)
    if tl is not None and pname in ("stand", "walk"):
        # contact lane: a pull / tug leans the trunk (+ toward the facing) and braces the legs (phys-008/009)
        over["lean"] = (float(tl), float(tl))
        if tl < 0:
            act = act or "pull"
    pose = pose_for(pname, act, seed, **over)
    seat = None
    bound = D.get("bound")
    ground_y = y
    if pname == "sit":
        if D.get("seated_on") or astride or D.get("stool"):
            seat = (x - f * h * .02, y - h * .27 if D.get("stool") else y)
            gb = getattr(bound, "y", None)
            ground_y = gb if (gb is not None and gb > y) else (y + C["hip_h"] * .85 * h / C["N"])
            if astride:
                ground_y = None
        else:
            # "sitting" with nothing under: sit on the ground
            pose = pose_for("sit_ground", act, seed, **over)
    targets = {}
    rch = getattr(inst, "reach", None) or {}
    if rch:
        if rch.get("front") is not None:
            targets["hand_near"] = rch["front"]
        if rch.get("back") is not None:
            targets["hand_far"] = rch["back"]
    try:
        from ..rig.person_px import _wheel, WORK_AT, WORK_PT
        work = _wheel(ctx, inst, WORK_AT) if act == "paint" else None
    except Exception:
        work = None
    if work is not None:
        f = 1 if work.x >= x else -1
        inst.facing = "right" if f > 0 else "left"
        if abs(work.x - x) - (work.w * .5 + h * .12) > 0 or abs(work.x - x) < work.w * .3:
            x = inst.x = work.x - f * (work.w * .5 + h * .16)
        up_, _ = WORK_PT.get(work.concept, (1.0, .0))
        targets["hand_near"] = (work.x - f * work.w * .3, min(work.y - work.h * up_, y - h * .5))
    B = pose_body(C, pose, x, y, h, f, targets=targets, seat=seat, ground_y=ground_y)
    if os.environ.get("PYDRAW_BODY_DEBUG"):
        print("body2d", name, act, "x,y,h", round(x), round(y), round(h), "seat", seat, "ground", ground_y,
              "bound", getattr(bound, "concept", None), getattr(bound, "y", None), getattr(bound, "h", None),
              "pelvis", [round(v) for v in B.J["pelvis"]], "an", [round(v) for v in B.J["an_n"]], "build", build,
              "hand_item", D.get("hand_item"), "holding", D.get("holding"), "style", D.get("style"), "age", age, "N", round(C["N"], 2))
    look = _look(D)
    if astride:
        look["hide_far_leg"] = True       # the mount hides the far leg (drawn before the rider)
    L = getattr(ctx, "L", None)
    light = (L.d[0], L.d[1]) if L is not None else (-.6, -.65)
    sky = tuple(L.sky) if L is not None else (150, 190, 240)
    key = tuple(k * 255 for k in L.key) if L is not None else (255, 248, 235)
    night = getattr(ctx, "time", "day") == "night"
    Ly = body_draw.render(B, look, style, light, sky, key, night, pixel, post_lines=post)
    if astride:
        # the mount hides the far leg below the hip: drawn earlier by the render, so cut it here
        pass
    from ..concepts.people import _ground_shadow, _draw_hat, _draw_hand_item, _pp, PARTS
    pb = getattr(inst, "picnic_blanket", None)
    if pb is not None:
        # the picnic blanket under everyone (the old drawers' rule, kept): gingham in perspective
        bx0, bx1, by_, bd = pb
        top_, bot_ = by_ - bd * .5, by_ + bd * .5
        sk_ = (bx1 - bx0) * .08
        for i_ in range(8):
            for j_ in range(3):
                u0, u1, v0, v1 = i_ / 8, (i_ + 1) / 8, j_ / 3, (j_ + 1) / 3
                P_ = lambda u, v: (bx0 + sk_ * (1 - v) + (bx1 - bx0 - sk_ * (1 - v) * 2) * u, top_ + (bot_ - top_) * v)
                cv.poly([P_(u0, v0), P_(u1, v0), P_(u1, v1), P_(u0, v1)], (205, 50, 55) if (i_ + j_) % 2 == 0 else (246, 240, 232))
    if pose.meta.get("ground") in ("feet", "knee") and pose.meta.get("support") != "air":
        _ground_shadow(cv, B.J["pelvis"][0] + f * h * .01, y, h * .15, h * .022)
    body_draw.PART_IDS.update(PARTS)
    body_draw.stamp(cv, Ly, cv.cur_id, pixel=pixel)
    # anchors for worn and held things (the old drawers' contract)
    cr, ch = np.asarray(B.J["crown"]), np.asarray(B.J["chin"])
    hc = cr * .52 + ch * .48
    hl = float(np.hypot(*(cr - ch)))
    inst.head = (float(hc[0]), float(hc[1]), hl * .43, hl * .5, f)
    pn = B.J["hand_n"]
    pf = B.J["hand_f"]
    inst.hand = (float(pn[0]), float(pn[1]))
    inst.hand2 = (float(pf[0]), float(pf[1]))
    if act in ("hands", "carry", "knit", "pray", "chop", "rod", "reins"):
        inst.hand = ((pn[0] + pf[0]) * .5, (pn[1] + pf[1]) * .5)
    if act in ("hands", "knit") and not D.get("holding"):
        try:
            from ..rig.person_px import _grab
            _grab(cv, ctx, inst, inst.hand[0], inst.hand[1], h)   # the reader takes the book into the hands
        except Exception:
            pass
    if h >= cv.h * .3:
        inst.focal = True
    hat = D.get("hat")
    if hat and name not in ("lie", "sleep"):
        _pp(cv, "hat")
        _draw_hat(cv, D["L"], hat, inst.head[0], inst.head[1], inst.head[2], inst.head[3], f, D["shirt"], D["rng"])
    dog_ = getattr(inst, "leash_to", None)
    if dog_ is not None:
        side_ = 1 if dog_.x >= inst.hand[0] else -1
        cx_, cy_ = dog_.x + side_ * dog_.w * .3, dog_.y - dog_.h * .72
        hx, hy = inst.hand
        pts_ = [(hx + (cx_ - hx) * t, hy + (cy_ - hy) * t + math.sin(t * math.pi) * h * .05) for t in [k_ / 8 for k_ in range(9)]]
        _pp(cv, "prop")
        for a_, b_ in zip(pts_, pts_[1:]):
            cv.capsule(a_[0], a_[1], b_[0], b_[1], max(.5, h * .006), (190, 40, 45))
    hand_item = D.get("hand_item")
    if hand_item == "cane" and pname not in ("stand", "walk"):
        hand_item = None                  # no walking cane planted by a kneeling / seated / lying figure
    if hand_item and not D.get("holding") and hand_item not in ("cane",) or (hand_item == "cane" and act == "cane"):
        _pp(cv, "prop")
        cid = cv.cur_id
        hx_, hy_ = inst.hand2 if act in ("lead", "leash") else inst.hand
        _draw_hand_item(cv, D["L"], hand_item, hx_, hy_, h, f, y, D["shirt"])
        cv.cur_id = cid
    if act == "paint" and not D.get("holding"):
        # the brush: a short stick from the fist toward the canvas, a dark tip (critic13 16:44: the brush was gone)
        _pp(cv, "prop")
        wr_, hd_ = B.J["wr_n"], B.J["hand_n"]
        ux, uy = hd_[0] - wr_[0], hd_[1] - wr_[1]
        n_ = math.hypot(ux, uy) or 1.0
        ux, uy = ux / n_, uy / n_
        L_ = C["hand"] * B.s * 1.2
        bx, by = hd_[0] + ux * L_ * .2, hd_[1] + uy * L_ * .2
        cv.capsule(hd_[0] - ux * L_ * .3, hd_[1] - uy * L_ * .3, bx + ux * L_ * .5, by + uy * L_ * .5, max(.6, h * .006), (150, 100, 55))
        cv.capsule(bx + ux * L_ * .5, by + uy * L_ * .5, bx + ux * L_ * .7, by + uy * L_ * .7, max(.7, h * .008), (40, 34, 30))
    _pp(cv, None)
    if knob("body2d_fl", "0") == "0":
        inst.form_skip = True     # the designed shadow shapes replace the silhouette relight (copy P7)
    inst.body2d = B
    inst.body2d_claim = dict(B.claim(), ground_y=round(float(y), 2), res=[cv.w, cv.h], style=style)
    LAST.append(inst.body2d_claim)
    if os.environ.get("PYDRAW_BODY_CLAIMS"):
        import json
        sc = getattr(ctx, "scene", None) or {}
        with open(os.environ["PYDRAW_BODY_CLAIMS"], "a") as fh:
            fh.write(json.dumps(dict(inst.body2d_claim, prompt=sc.get("text")), default=float) + "\n")
    return True


def scale_(c, k):
    return tuple(min(255.0, v * k) for v in c)


def _look(D):
    R = D.get("R") or {}
    style = D.get("style") or "short"
    word = (D.get("word") or "") + " " + (D.get("role_name") or "")
    toks = set(word.lower().replace("_", " ").split())
    male = D.get("g") == "m" or D.get("gender") == "m" or bool(toks & {"grandfather", "grandpa", "father", "man", "boy",
                                                                       "king", "prince", "monk", "gentleman", "old man"})
    if male and not D.get("fem") and style in ("long", "pony", "bun"):
        # sex and age cues survive (critic13 16:54: a grandfather drawn with long hair read as a woman)
        style = "bald" if D.get("age") == "old" and (len(word) % 3 == 0) else "short"
    if style == "cap":
        style = "short"
    dress = D.get("dress")
    look = dict(skin=tuple(D["skin"]), top=tuple(D["shirt"]), bottom=tuple(D["pants"]), shoes=tuple(D["shoes"]),
                hair=tuple(D["hair"]), style=style, sleeves=D.get("sleeves"), skirt=bool(D.get("skirt")) and not dress,
                dress=tuple(D["shirt"]) if dress else None, coat=tuple(D["coat"]) if D.get("coat") else None,
                shorts=R.get("shorts"), boots=R.get("boots"), mittens=R.get("mittens"),
                eye=D.get("eye_c"), apron=(248, 246, 240) if R.get("apron") is True else (R.get("apron") or None))
    if dress in ("gown", "robe"):
        look["long_skirt"] = True
    if dress == "tutu":
        look["tutu"] = True
    if D.get("role_name") == "knight" or D.get("steel") or R.get("armour"):
        # plate armour: a metal plan (hard dark core, bright lit band, human-029 / form steel) + tabard + great helm
        mc = tuple(D.get("metal") or (150, 155, 166))
        look.update(top=mc, bottom=mc, shoes=scale_(mc, .8), armour=True, helm=True, sleeves=True, skirt=False, mittens=scale_(mc, .9),
                    dress=None, coat=None)
        if D.get("tabard"):
            look["tabard"] = tuple(D["tabard"])
    fk = R.get("face")
    if fk in ("beard", "beard_long", "beard_short"):
        look["beard"] = True
        if fk == "beard_long":
            look["beard_col"] = (238, 238, 240)
    return look
