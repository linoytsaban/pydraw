"""Thumbnail search (wave 19, compose lane): plan the frame before drawing it.

Rules R7-R11 of docs/research19/SYNTHESIS.md (composition.md A5/A6/E1/E2/H1/H2/T1/T2/G1/J1, copy_scene.md G1-G3/G7,
copy_room.md S3/S4, copy_land.md L7/L8, compute.md R4/R5). Runs at the end of layout(), after the wave-13 director.

R7  cmp_thumbs   generate 20-60 framings of the laid-out boxes (camera height x dolly x tilt x side), rasterise each as a
                 64 px flat value mask, score with the rules below + director.score's box terms (about 1-2 ms each),
                 keep the winner. Every move is a camera move, so perspective stays consistent:
                   camera height c: each grounded group's distance below the horizon x c, sizes kept (y - y0 = f cam / d)
                   dolly s:         everything scales about (cx, horizon), as director._xf (nearer / farther)
                   tilt dy:         everything and the horizon move together (the frame slides over the world)
                   pan dx:          the subject group (or everything) slides sideways
R8  cmp_horizon  horizon / floor line never in 0.42-0.58 H; sky-led prompts put it at 0.62-0.75 (the sky gets two thirds),
                 ground-led at 0.25-0.40 (composition H1; copy_scene G2: 0.39 and 0.69 measured in the two references).
R9  cmp_place    a scene with an animal / person in a named outdoor setting: subject group 0.20-0.32 H tall (composition
                 E1 0.18-0.35, copy_scene G1 0.13-0.25), width at most ~0.45 W, centroid at 0.33-0.45 W or its mirror
                 (copy_scene G3 0.38-0.41 measured; composition A6 thirds 0.28-0.40), lead room in front (E2 >= 1.5x),
                 the horizon above the subject's top by about 0.3 of its height (G2: -0.29 / -0.30 measured), a secondary
                 group on the other side as counterweight (G3 / Poore steelyard, A5). Landmarks (lighthouse, barn, cabin,
                 castle): 0.45-0.70 H (SYNTHESIS R9 50-80%; copy_graphic P10), off-centre.
R10 cmp_tangent  the horizon keeps >= 2.5% H from any object's top or bottom; boxes of different groups overlap or keep
                 >= 3% W; nothing ends within 3% W of a frame side unless cut by >= 8% (composition T1, T2, H2).
    cmp_repeat   count > 1 copies get a size chain (CV >= 0.15) stepped back in depth and clustered spacing (CV >= 0.2)
                 instead of +-6% jitter on one ground line (composition G1, copy_land L8, compute R5).
R11 cmp_contact  NOT IMPLEMENTED in round 1: the knob name is reserved. Contact shadows are drawn by formlight (plan lane)
                 and the pixel finish; the open gap is boats (a light hull stripe on water, copy_scene G7/G11).

Knobs (PYDRAW_EXP), all default OFF: cmp_thumbs=1 turns on the search AND every rule knob not set to 0;
cmp_horizon=1 / cmp_place=1 / cmp_tangent=1 alone apply that rule as one deterministic candidate (no search).
cmp_room=1 (separate, never implied by cmp_thumbs) lets the search move a room's floor line too.
Pure arithmetic on boxes and a 64 px numpy raster; no renders, no models.
"""
import math
import os

import numpy as np

KNOBS = ("cmp_thumbs", "cmp_horizon", "cmp_place", "cmp_tangent", "cmp_repeat", "cmp_contact")

# prompt words that make the sky the subject (composition H1: sunset, sunrise, storm, rainbow, moon, clouds)
SKY_WORDS = {"sunset", "sunrise", "dawn", "dusk", "storm", "stormy", "rainbow", "moon", "moonlit", "clouds", "cloudy",
             "sky", "stars", "starry", "aurora", "twilight", "thunderstorm", "lightning"}
LANDMARK_WORDS = ("lighthouse", "barn", "cabin", "castle", "house", "cottage", "windmill", "tower", "church", "temple",
                  "hut", "farmhouse", "mill", "chapel", "palace")
OUTDOOR = {"field", "park", "farm", "mountains", "forest", "snow", "desert", "savanna", "beach", "water", "street",
           "jungle", "swamp", "arctic", "volcanic", "meadow", "garden"}
SKY_BODIES = {"sun", "moon", "full moon", "crescent moon", "star", "stars", "cloud", "rainbow", "planet"}

# numeric ranges (each from the cited reports; first values to calibrate)
DEAD = (.42, .58)                 # composition H1 / SYNTHESIS R8
SKY_BAND = (.62, .75)             # composition H1 (sky is the subject)
GROUND_BAND = (.25, .40)          # composition H1 .25-.38, copy_scene G2 .39 (snow ref)
ROOM_BAND = (.60, .70)            # floor line: composition H1 / A-35 ".68", copy_room S4 table edge .62-.75
SCENE_H = (.20, .32)              # composition E1 .18-.35, copy_scene G1 .13-.25 (bbox height / H); upper part of
                                  # the union because a 192 px pixel grid needs ~45 px to read a figure (looked, round 1)
SCENE_PREF = .27
PERSON_H = (.30, .44)             # a person (or a person doing a named action: walking a dog, flying a kite) never
PERSON_PREF = .36                 # below ~0.25 H visible: below that the action does not read at 384 px (lead, round 1)
SCENE_W = .45                     # copy_scene G1 width <= 0.4 W (+ a little for side views)
LANDMARK_H = (.45, .70)           # SYNTHESIS R9 hero building 50-80%; copy_graphic lighthouse .55-.6
SLOT = (.33, .45)                 # copy_scene G3 .33-.45 (refs .38-.41), composition A6 thirds .28-.40
EYE_ABOVE = (1.15, 1.30, 1.45)    # (feet - horizon) / subject height: horizon 0.15-0.45 subject heights above its top
                                  # (copy_scene G2 measured 0.29 / 0.30; 1.15 for standing people, Loomis heads rule)
EYE_LOW = (.12, .22)              # sky-led scene: a low camera puts the horizon on the legs, the figure against the sky
                                  # (composition H1/H3 "a low camera puts it at 0.65-0.80 on the legs")
C_MAX = 2.2
TAN_Y = .025                      # composition H2 / T2: 2.5% H
TAN_X = .03                       # composition T1 / T2: 3% W


def _ev():
    return dict(kv.split("=") for kv in os.environ.get("PYDRAW_EXP", "").split(",") if "=" in kv)


def on(name, ev=None):
    ev = _ev() if ev is None else ev
    v = ev.get(name)
    if v is not None:
        return v == "1"
    return name != "cmp_thumbs" and ev.get("cmp_thumbs", "0") == "1"


def any_on(ev=None):
    ev = _ev() if ev is None else ev
    return any(on(k, ev) for k in KNOBS)


# ---------------------------------------------------------------------------------------------------------------
# geometry
def _box(it):
    return (it.x - it.w / 2, it.y - it.h, it.x + it.w / 2, it.y)


def _alive(it):
    return bool(it.info.get("animal")) or it.concept == "person"


def _skybody(it):
    return it.concept in SKY_BODIES or (it.info.get("row") == "sky" and getattr(it, "bound", None) is None
                                        and it.pose == "flying" and not _alive(it))


def _landmark(it):
    return any(w in it.concept for w in LANDMARK_WORDS) and float(it.info.get("height", 1) or 1) >= 3.0


def _treey(it):
    return any(w in it.concept for w in ("tree", "pine", "palm", "oak", "willow", "birch", "maple", "bush"))


CHILD_WORDS = {"child", "kid", "boy", "girl", "children", "kids", "boys", "girls", "toddler", "schoolgirl", "schoolboy"}


def _vis(group, boxes):
    """drawn height / box height of a group: a child is drawn at ~0.64 of its person box (director._frame_under)"""
    tall = max(group, key=lambda it: boxes[id(it)][3])
    return .64 if tall.concept == "person" and getattr(tall, "word", "") in CHILD_WORDS else 1.0


def _size_range(rd):
    if rd["kind"] == "scene":
        return PERSON_H if rd["person"] else SCENE_H
    return LANDMARK_H if rd["kind"] == "landmark" else None


PERSON_FLOOR = .30   # a person's own visible height never below this (lead round 1: the action must read at 384 px)


def _person_h(group, boxes):
    ps = [it for it in group if it.concept == "person"]
    if not ps:
        return 0.0
    it = max(ps, key=lambda o: boxes[id(o)][3])
    return boxes[id(it)][3] * (.64 if getattr(it, "word", "") in CHILD_WORDS else 1.0)


class Frame:
    """one candidate: per-item (x, y, h, w) after the camera move + the horizon"""
    __slots__ = ("boxes", "y0", "desc")

    def __init__(self, boxes, y0, desc):
        self.boxes, self.y0, self.desc = boxes, y0, desc


def _state(placed):
    return {id(it): (it.x, it.y, it.w, it.h) for it in placed}


def _apply(placed, st, y0):
    """write a candidate's boxes back (with the side geometry: ground_y / cords / limbs) through director._xf"""
    from .director import _xf
    for it in placed:
        x, y, w, h = st[id(it)]
        s = h / max(it.h, 1e-6) if it.h else 1.0
        # _xf scales about (ax, ay) then translates: choose the anchor so the box lands exactly on (x, y, h)
        if abs(s - 1) < 1e-9:
            _xf(it, 1.0, 0, 0, dx=x - it.x, dy=y - it.y)
        else:
            ax = (x - s * it.x) / (1 - s)
            ay = (y - s * it.y) / (1 - s)
            _xf(it, s, ax, ay)
        it.x, it.y, it.w, it.h = x, y, w, h   # (exact, no float drift)
        if hasattr(it, "view"):
            it.view = None
    return y0


# ---------------------------------------------------------------------------------------------------------------
# the scene's reading: what is the subject group, what kind of shot, which horizon band
def read_scene(insts, scene, W, H, y0):
    from .director import _root, _groups
    placed = [it for it in insts if hasattr(it, "x") and hasattr(it, "h") and it.h > 0]
    main = [it for it in placed if not it.implicit]
    if not main:
        return None
    subj = main[0]
    groups = _groups(placed)
    sroot = _root(subj)
    sgroup = next((g for g in groups if any(it is subj for it in g)), [subj])
    # the body of the group: what stands (a kite or balloon held up in the sky does not count for size / placement)
    body = [it for it in sgroup if it is sroot or not (it.pose == "flying" or it.info.get("row") == "sky")] or sgroup
    if any(_alive(it) for it in body):
        # a backdrop bound to the creature ("in front of a castle", "under a big tree") is setting, not body
        body = [it for it in body if _alive(it) or not (it.info.get("row") == "back" and float(it.info.get("height", 1) or 1) > 3)
                or getattr(it, "held_by", None) is not None or getattr(it, "worn_by", None) is not None] or body
    place = scene.get("place")
    words = set(str(scene.get("text", "")).lower().replace(",", " ").split())
    sky_led = bool(words & SKY_WORDS) or scene.get("time") in ("sunset", "sunrise", "dawn", "dusk") and bool(
        words & {"sunset", "sunrise", "dawn", "dusk"})
    from .scenes import INDOOR
    indoor = place in INDOOR
    alive = any(_alive(it) for it in sgroup)
    if indoor:
        kind = "room"   # (the floor line moves whatever the subject hangs or sits on)
    elif sroot.pose == "flying" or getattr(sroot, "wall_hung", False):
        kind = "none"
    elif place in OUTDOOR and alive:
        kind = "scene"
    elif place in OUTDOOR and _landmark(sroot):
        kind = "landmark"
    elif place in OUTDOOR:
        kind = "land"
    else:
        kind = "none"
    # a named setting: the prompt's own place word, or a named feature (river, path, lake, hill...)
    setting_things = any(it.info.get("row") == "back" and not any(it is o for o in body) for it in placed)
    return dict(named=bool(scene.get("_place_named", True)) or bool(scene.get("features")) or setting_things,
                person=any(it.concept == "person" for it in body),
                placed=placed, subj=subj, sroot=sroot, sgroup=body, fullgroup=sgroup, groups=groups, place=place, sky_led=sky_led,
                kind=kind, alive=alive, features=list(scene.get("features") or ()))


def _gbox(boxes, items):
    bs = [boxes[id(it)] for it in items]
    x0 = min(b[0] - b[2] / 2 for b in bs)
    x1 = max(b[0] + b[2] / 2 for b in bs)
    y_0 = min(b[1] - b[3] for b in bs)
    y1 = max(b[1] for b in bs)
    return x0, y_0, x1, y1


# ---------------------------------------------------------------------------------------------------------------
# candidate generation: camera moves on the whole picture
def _grounded_roots(rd):
    from .director import _root
    out = []
    for g in rd["groups"]:
        r = _root(g[0])
        if r.pose == "flying" or getattr(r, "wall_hung", False) or _skybody(r):
            continue
        out.append((r, g))
    return out


def make(rd, st0, y0, W, H, c=1.0, s=1.0, yh=None, xt=None, pan_all=True):
    """one framing. c: camera height factor; s: dolly scale about (cx, y0); yh: horizon target (frac of H) by tilt;
    xt: subject-group centroid target (frac of W) by pan"""
    b = dict(st0)
    roots = _grounded_roots(rd)
    # camera height: each grounded group's distance below the horizon x c (sizes unchanged)
    if abs(c - 1) > 1e-6:
        # every thing that stands on the ground plane moves by its OWN depth (a castle behind the knight stays far);
        # riders, held, worn and on-top things follow the thing they stand on
        ids = {id(it) for r, g in roots for it in g}

        def anchor(it):
            seen = set()
            while id(it) not in seen:
                seen.add(id(it))
                up = None
                if getattr(it, "held_by", None) is not None or getattr(it, "worn_by", None) is not None \
                        or it.rel in ("on", "riding") or getattr(it, "_carrier", None) is not None:
                    up = getattr(it, "bound", None) or getattr(it, "_carrier", None)
                if up is None or not hasattr(up, "x"):
                    return it
                it = up
            return it
        dys = {}
        for it in rd["placed"]:
            if id(it) not in ids:
                continue
            a = anchor(it)
            if id(a) not in dys:
                dys[id(a)] = (st0[id(a)][1] - y0) * (c - 1) if id(a) in st0 else 0.0
            x, y, w, h = b[id(it)]
            b[id(it)] = (x, y + dys[id(a)], w, h)
    # dolly: scale about (cx, horizon); sky bodies keep their size and place in the sky
    if abs(s - 1) > 1e-6:
        gx0, _, gx1, _ = _gbox(b, rd["sgroup"])
        cx = (gx0 + gx1) / 2
        for it in rd["placed"]:
            if _skybody(it):
                continue
            x, y, w, h = b[id(it)]
            b[id(it)] = (cx + (x - cx) * s, y0 + (y - y0) * s, w * s, h * s)
    ny0 = y0
    if yh is not None:
        dy = yh * H - y0
        ny0 = y0 + dy
        for it in rd["placed"]:
            x, y, w, h = b[id(it)]
            if _skybody(it):
                # a sun / moon stays in the sky: keeps its frame position unless the horizon would cover it
                y = min(y, ny0 - H * .04)
                b[id(it)] = (x, y, w, h)
                continue
            b[id(it)] = (x, y + dy, w, h)
    if xt is not None:
        gx0, _, gx1, _ = _gbox(b, rd["sgroup"])
        dx = xt * W - (gx0 + gx1) / 2
        ids = {id(it) for it in rd["fullgroup"]}
        for it in rd["placed"]:
            if pan_all and _skybody(it):
                continue
            if pan_all or id(it) in ids:
                x, y, w, h = b[id(it)]
                b[id(it)] = (x + dx, y, w, h)
    return Frame(b, ny0, dict(c=c, s=s, yh=yh, xt=xt, pan_all=pan_all))


def candidates(rd, st0, y0, W, H, ev, trace=None):
    """the R7 grid (or one deterministic candidate per enabled rule when the search is off)"""
    kind = rd["kind"]
    search = on("cmp_thumbs", ev)
    place_on, hor_on = on("cmp_place", ev), on("cmp_horizon", ev)
    sroot, sgroup = rd["sroot"], rd["sgroup"]
    gx0, gy0, gx1, gy1 = _gbox(st0, sgroup)
    gh = max(1.0, gy1 - gy0) * _vis(sgroup, st0)
    feet = st0[id(sroot)][1]
    r0 = (feet - y0) / gh   # how far below the horizon the subject's feet are, in subject heights

    # camera heights
    cs = [1.0]
    if place_on and kind == "scene" and r0 > .05:
        standing_person = any(it.concept == "person" and it.pose in (None, "standing", "walking") for it in sgroup)
        eyes = EYE_ABOVE[:2] if standing_person else EYE_ABOVE[1:]
        if r0 < eyes[0] - .05 or not search:
            cs = [e / r0 for e in (eyes if search else eyes[:1])]
        if search and r0 >= eyes[0] - .05:
            cs = [1.0] + [e / r0 for e in eyes if abs(e - r0) > .08]
        if search and rd["sky_led"]:
            cs += [e / r0 for e in EYE_LOW]
        if search and 1.0 not in cs:
            cs.append(1.0)
        # never a crane shot: past ~2x the camera height the ground becomes an empty field (looked, round 1: knight)
        cs = sorted({round(min(C_MAX, max(.12, c_)), 3) for c_ in cs})
    # dolly (subject size)
    rng_h = _size_range(rd)
    ss = [1.0]
    if place_on and kind == "land":
        # things without a creature (boats, trees): the camera may step back so a tilt does not cut them (T1)
        k = min(W * .88 / max(1.0, gx1 - gx0), 1.0)
        ss = sorted({1.0, round(k, 3), .85, .7}) if search else ([round(k, 3)] if (gx0 < 0 or gx1 > W) else [1.0])
    if place_on and rng_h:
        tgt = (rng_h[0] + rng_h[1]) / 2
        hs = [tgt] if not search else [rng_h[0] + .2 * (rng_h[1] - rng_h[0]), tgt, rng_h[1] - .15 * (rng_h[1] - rng_h[0])]
        if kind == "landmark":   # a wide landmark (castle, barn) is sized by width too: at most ~0.7 W
            asp = (gx1 - gx0) / gh
            hs = [min(h_, .6 * W / H / max(asp, 1e-6)) for h_ in hs]
        if kind == "scene":   # a side view as wide as the frame: also size by width (copy_scene G1 width <= .4 W)
            asp = (gx1 - gx0) / gh
            sw = SCENE_W if not rd["person"] else .62
            hs = [max(rng_h[0], min(h_, sw * W / H / max(asp, 1e-6))) if asp * h_ * H > sw * W * 1.15 else h_ for h_ in hs]
        if kind == "scene" and rd["person"]:
            # size by the person's own drawn height too (a man on a bench: the bench must not set the scale)
            ph = _person_h(sgroup, st0)
            hs_p = [p_ * gh / max(1.0, ph) for p_ in ((PERSON_FLOOR + .02, PERSON_PREF) if search else (PERSON_PREF,))]
            hs = sorted(set(hs) | set(hs_p))
        ss = sorted({round(max(.25, min(2.5, h_ * H / gh)), 3) for h_ in hs})
        if not rd["named"]:
            # no named setting (a generic ground): the camera never steps back, it may only move in
            ss = sorted({max(1.0, v) for v in ss})
    # horizon (tilt)
    if kind == "room":
        band = ROOM_BAND
    elif rd["sky_led"]:
        band = SKY_BAND
    else:
        band = GROUND_BAND
    yhs = [None]
    cur = y0 / H
    if hor_on and kind != "none":
        pts = [band[0] + .3 * (band[1] - band[0]), (band[0] + band[1]) / 2, band[1] - .2 * (band[1] - band[0])]
        if not search:
            # one rule: keep a good horizon, else the nearest point of the prompt's band
            yhs = [None] if not (DEAD[0] <= cur <= DEAD[1]) else [min(pts, key=lambda p: abs(p - cur))]
        else:
            yhs = [None] + pts
            if kind in ("scene", "landmark", "land"):   # the other band too: the score may prefer it
                ob = GROUND_BAND if band is SKY_BAND else SKY_BAND
                yhs.append((ob[0] + ob[1]) / 2)
    if kind == "room":
        # a room: no camera-height change; the camera may step back (x.85 / x.72) so a lower floor line does not cut
        # the furniture at the bottom of the frame
        cs, ss = [1.0], ([1.0, .85, .72] if search else [1.0])
    # pan (side): the facing side gets the room (lead room)
    xts = [None]
    if place_on and kind in ("scene", "landmark"):
        face = getattr(sroot, "facing", None) or getattr(rd["subj"], "facing", None)
        mid = (SLOT[0] + SLOT[1]) / 2
        left, right = mid, 1 - mid
        pref = [left, right] if face != "left" else [right, left]
        xts = pref if search else pref[:1]
    pans = [True, False] if (search and len(rd["groups"]) > 1) else [True]
    out = []
    for c in cs:
        for s in ss:
            for yh in yhs:
                for xt in xts:
                    for pa in pans:
                        if xt is None and not pa:
                            continue
                        out.append(make(rd, st0, y0, W, H, c, s, yh, xt, pa))
    return out


# ---------------------------------------------------------------------------------------------------------------
# the 64 px value thumbnail
def _plan_values(scene):
    """flat values (0 dark .. 1 light) for sky, ground and things until the plan lane's light key lands
    (value_light_colour 1 / Carlson: sky lightest, flat ground next, uprights darkest; night low key)"""
    key = scene.get("_light_key") if isinstance(scene.get("_light_key"), dict) else None
    if key and all(k in key for k in ("sky_v", "ground_v")):
        return float(key["sky_v"]), float(key["ground_v"]), float(key.get("thing_v", .3))
    t = scene.get("time") or "day"
    place = scene.get("place")
    sky = {"night": .15, "sunset": .62, "sunrise": .66, "dawn": .66, "dusk": .45}.get(t, .82)
    ground = {"night": .1, "sunset": .35, "sunrise": .4, "dawn": .42, "dusk": .25}.get(t, .5)
    if place in ("snow", "arctic"):
        ground = min(.92, ground + .4)
    elif place in ("beach", "desert"):
        ground = min(.85, ground + .2)
    elif place == "water":
        ground = sky * .85
    thing = .3 if t not in ("night", "dusk") else .06
    return sky, ground, thing


def _thing_value(it, base):
    from .understanding import COLORS
    c = COLORS.get(it.color) if isinstance(getattr(it, "color", None), str) else None
    if c is None:
        return base
    L = (.2126 * c[0] + .7152 * c[1] + .0722 * c[2]) / 255.0
    return .5 * base + .5 * L


def raster(fr, rd, scene, W, H, n=64):
    sky, ground, thing = _plan_values(scene)
    img = np.empty((n, n), np.float32)
    hy = int(round(fr.y0 / H * n))
    img[:max(0, min(n, hy))] = sky
    img[max(0, min(n, hy)):] = ground
    sub = np.zeros((n, n), bool)
    sids = {id(it) for it in rd["sgroup"]}
    # far things first (painter's order by depth, then by feet row)
    order = sorted(rd["placed"], key=lambda it: (-(getattr(it, "d", 0) or 0), fr.boxes[id(it)][1]))
    for it in order:
        x, y, w, h = fr.boxes[id(it)]
        x0, x1 = int(max(0, (x - w / 2) / W * n)), int(min(n, math.ceil((x + w / 2) / W * n)))
        y_0, y1 = int(max(0, (y - h) / H * n)), int(min(n, math.ceil(y / H * n)))
        if x1 <= x0 or y1 <= y_0:
            continue
        # an ellipse-ish silhouette proxy (boxes overstate area at the corners)
        yy, xx = np.mgrid[y_0:y1, x0:x1]
        cxp, cyp = x / W * n, (y - h / 2) / H * n
        rx, ry = max(.5, w / W * n / 2), max(.5, h / H * n / 2)
        m = ((xx + .5 - cxp) / rx) ** 2 + ((yy + .5 - cyp) / ry) ** 2 <= 1.15
        v = .9 if _skybody(it) else _thing_value(it, thing)
        img[y_0:y1, x0:x1][m] = v
        if id(it) in sids:
            sub[y_0:y1, x0:x1] |= m
    return img, sub


def thumb_terms(img, sub):
    """pixel terms on the thumbnail: notan dark share (composition B3), subject ring contrast (B2 / copy_scene G7),
    steelyard balance (A5)"""
    t = {}
    thr = .5 * (float(img.min()) + float(img.max()))
    dark = float((img < thr).mean())
    if .45 <= dark <= .55:
        t["notan50"] = .3 * (1 - abs(dark - .5) / .05)
    if sub.any():
        from scipy import ndimage as ndi
        ring = ndi.binary_dilation(sub, iterations=2) & ~sub
        if ring.any():
            d = abs(float(np.median(img[sub])) - float(np.median(img[ring])))
            if d < .2:
                t["ring"] = (.2 - d) * 2.0
    n = img.shape[0]
    w = np.abs(img - img.mean())
    xs = (np.arange(n) + .5) / n
    bx = float((w.sum(0) * xs).sum() / max(1e-6, w.sum())) - .5
    if abs(bx) > .08:
        t["balance"] = (abs(bx) - .08) * 2.0
    return t


# ---------------------------------------------------------------------------------------------------------------
# rule terms on the boxes
def rule_terms(fr, rd, W, H, ev):
    t = {}
    kind = rd["kind"]
    boxes = fr.boxes
    yh = fr.y0 / H
    sgroup, sroot = rd["sgroup"], rd["sroot"]
    gx0, gy0, gx1, gy1 = _gbox(boxes, sgroup)
    gh = gy1 - gy0
    if on("cmp_horizon", ev) and kind != "none":
        if DEAD[0] < yh < DEAD[1]:
            t["horizon_mid"] = 1.0 + (1 - abs(yh - .5) / .08)
        band = ROOM_BAND if kind == "room" else SKY_BAND if rd["sky_led"] else GROUND_BAND
        dist = max(0.0, band[0] - yh, yh - band[1])
        if kind == "scene":
            # a creature in a sunset may take either band (silhouette on the sky, or seen from above on the ground);
            # the prompt's own lead is only a preference
            ob = GROUND_BAND if band is SKY_BAND else SKY_BAND
            dist = min(dist, max(0.0, ob[0] - yh, yh - ob[1]) + .05)
        if dist:
            t["horizon_band"] = dist * 1.5
    if on("cmp_place", ev) and kind in ("scene", "landmark"):
        rng_h = _size_range(rd)
        hf = gh * _vis(sgroup, boxes) / H
        if not (rng_h[0] <= hf <= rng_h[1]):
            t["size"] = min(abs(hf - rng_h[0]), abs(hf - rng_h[1])) * 4.0
        sw = SCENE_W if not rd["person"] else .62   # (a person with a dog / cow: the pair may be wider)
        if kind == "scene" and (gx1 - gx0) / W > sw:
            t["width"] = ((gx1 - gx0) / W - sw) * 2.0
        if kind == "scene" and rd["person"]:
            ph = _person_h(sgroup, boxes) / H
            if ph < PERSON_FLOOR:
                t["person_small"] = (PERSON_FLOOR - ph) * 8.0
        if kind == "scene":
            t["size_pref"] = abs(hf - (PERSON_PREF if rd["person"] else SCENE_PREF)) * 1.0
        if gy0 < H * .06:
            t["headroom"] = (.06 - gy0 / H) * 6   # a roof or a head kissing the top edge (composition E3 / T1)
        if kind == "landmark" and (gx1 - gx0) / W > .75:
            t["width"] = ((gx1 - gx0) / W - .75) * 2.0
        cx = (gx0 + gx1) / 2 / W
        d = min(abs(cx - (SLOT[0] + SLOT[1]) / 2), abs(cx - (1 - (SLOT[0] + SLOT[1]) / 2)))
        if not (SLOT[0] <= cx <= SLOT[1] or 1 - SLOT[1] <= cx <= 1 - SLOT[0]):
            t["slot"] = d * 2.0
        face = sroot.facing if sroot.facing in ("left", "right") else (rd["subj"].facing if rd["subj"].facing in ("left", "right") else None)
        if face and rd["alive"]:
            front = (W - gx1) if face == "right" else gx0
            back = gx0 if face == "right" else (W - gx1)
            if front < 1.5 * back:
                t["leadroom"] = (1.5 * back - front) / W * 1.5
        if kind == "scene":
            # G2: the horizon above the subject's top (0.3 of its height), never inside its middle 80%
            top = gy0
            if gy0 + .1 * gh < fr.y0 < gy1 - .22 * gh:
                t["eye_through"] = .6
            elif fr.y0 > top and not rd["sky_led"]:
                t["eye_through"] = .2
            elif fr.y0 < top and rd["sky_led"]:
                t["sky_sil"] = .08   # the sky is what the prompt is about: the figure stands against it (H1 / H3)
            if "path" in (rd.get("features") or ()) and rd["alive"]:
                # the path (scenes.py: centre .55 - .1 sin(2.5 t), half width .005 + .16 t) runs under the walker
                tt = max(0.0, min(1.0, (gy1 - fr.y0) / max(1.0, H - fr.y0)))
                pcx, half = .55 - .1 * math.sin(2.5 * tt), .005 + .16 * tt
                gcx = (gx0 + gx1) / 2 / W
                off = max(0.0, abs(gcx - pcx) - half)
                if off:
                    t["off_path"] = off * 3
            if gy1 > H * .95:
                t["feet_low"] = (gy1 / H - .95) * 6
        # counterweight: another grounded group on the other side of the centre (G3 / A5)
        others = [(r, g) for r, g in _grounded_roots(rd) if not any(it is rd["subj"] for it in g)]
        if others:
            side = 1 if (gx0 + gx1) / 2 < W / 2 else -1
            ok = False
            for r, g in others:
                ox0, _, ox1, _ = _gbox(boxes, g)
                ocx = (ox0 + ox1) / 2
                if (ocx - W / 2) * side > W * .08:
                    ok = True
            if not ok:
                t["counterweight"] = .15
    if on("cmp_tangent", ev) or on("cmp_place", ev):
        # crops and frame tangents (T1): every grounded thing either keeps 3% W of air or is cut by >= 8%
        for it in rd["placed"]:
            if _skybody(it):
                continue
            x, y, w, h = boxes[id(it)]
            k = 3.0 if any(it is o for o in sgroup) else 1.0
            for e_in, size in (((x - w / 2), w), (W - (x + w / 2), w)):
                if e_in < 0:
                    cut = -e_in / max(1.0, size)
                    t["crop"] = t.get("crop", 0) + k * (cut if k > 1 else (.3 * cut if cut >= .08 else .08 - cut + .05))
                elif e_in < TAN_X * W and on("cmp_tangent", ev):
                    t["frame_tan"] = t.get("frame_tan", 0) + .15 * k
            if y - h < 0:
                t["crop"] = t.get("crop", 0) + k * 2 * (-(y - h)) / H
            lim = 1.03 if rd["kind"] == "room" else 1.0   # (furniture may run off the bottom a little in a room)
            if y > H * lim:
                t["crop"] = t.get("crop", 0) + (y / H - lim) * 4 * max(k, 2.0 if rd["kind"] == "room" else k)
    if on("cmp_tangent", ev):
        # H2: the horizon off every object's top and bottom by >= 2.5% H
        for it in rd["placed"]:
            if _skybody(it):
                continue
            x, y, w, h = boxes[id(it)]
            for e in (y - h, y):
                if abs(e - fr.y0) < TAN_Y * H:
                    t["hz_tan"] = t.get("hz_tan", 0) + .25
        # T2: groups either overlap by >= 3% W or keep a gap of >= 3% W
        from .director import _root
        roots = _grounded_roots(rd)
        for i, (ra, ga) in enumerate(roots):
            ax0, ay0, ax1, ay1 = _gbox(boxes, ga)
            for rb, gb in roots[i + 1:]:
                bx0, by0, bx1, by1 = _gbox(boxes, gb)
                if min(ay1, by1) < max(ay0, by0):
                    continue   # no vertical overlap: they can't kiss sideways
                gap = max(bx0 - ax1, ax0 - bx1)          # > 0 gap, < 0 overlap
                if -TAN_X * W < gap < TAN_X * W:
                    t["kiss"] = t.get("kiss", 0) + .2
    return t


def score(fr, rd, scene, W, H, ev, base_score=None):
    terms = rule_terms(fr, rd, W, H, ev)
    if on("cmp_thumbs", ev):
        img, sub = raster(fr, rd, scene, W, H)
        terms.update(thumb_terms(img, sub))
    # small preference for the layout's own decision (stay close to it)
    d = fr.desc
    move = abs(math.log(d["s"])) * .15 + abs(math.log(d["c"])) * .03 + (.03 if d["yh"] is not None else 0)
    terms["move"] = move
    if base_score is not None:
        terms["director"] = .5 * base_score(fr)
    return sum(terms.values()), terms


# ---------------------------------------------------------------------------------------------------------------
def empty_horizon(scene, H, y0, trace):
    """(cmp_horizon) a picture with nothing placed (a lake, hills, a desert): the horizon alone carries the composition;
    move it out of the dead middle to the prompt's band (composition H1)"""
    if not on("cmp_horizon") or scene.get("camera") in ("high", "low"):
        return y0
    from .scenes import INDOOR
    place = scene.get("place")
    if place in INDOOR or place in ("sky", "space", "underwater", None):
        return y0
    cur = y0 / H
    if not (DEAD[0] <= cur <= DEAD[1]):
        return y0
    words = set(str(scene.get("text", "")).lower().replace(",", " ").split())
    band = SKY_BAND if words & SKY_WORDS else GROUND_BAND
    ny = band[1] - .2 * (band[1] - band[0]) if band is GROUND_BAND else band[0] + .3 * (band[1] - band[0])
    trace.append("thumbs: empty landscape - horizon %.2f -> %.2f (%s-led)" % (cur, ny, "sky" if band is SKY_BAND else "ground"))
    return ny * H


def search(insts, scene, W, H, y0, trace):
    """R7-R10 on the laid-out instances; returns the (maybe moved) horizon"""
    ev = _ev()
    if not any_on(ev):
        return y0
    if on("cmp_repeat", ev):
        try:
            repeat(insts, scene, W, H, y0, trace)
        except Exception as ex:   # a composition rule must never take the picture down
            trace.append("thumbs: repeat skipped (%s)" % str(ex)[:80])
    if not any(on(k, ev) for k in ("cmp_thumbs", "cmp_horizon", "cmp_place", "cmp_tangent")):
        return y0
    if scene.get("framing") == "close" or scene.get("camera") in ("high", "low") or scene.get("style") == "abstract" \
            or scene.get("abstract_comp") or scene.get("shot") in ("close", "still"):
        trace.append("thumbs: skipped (framing / camera asked)")
        return y0
    if any(getattr(it, "side", None) for it in insts) or scene.get("arrange") == "stack":
        trace.append("thumbs: skipped (the prompt placed things itself)")
        return y0
    rd = read_scene(insts, scene, W, H, y0)
    if rd is None or rd["kind"] == "none":
        return y0
    if rd["kind"] == "room" and ev.get("cmp_room", "0") != "1":
        # rooms (floor line .60-.70 + a camera step back) stay behind their own knob: round 1 looked mixed (a lower floor
        # line leaves a big empty wall; things lane owns interiors)
        return y0
    st0 = _state(rd["placed"])
    cands = candidates(rd, st0, y0, W, H, ev, trace)
    if not cands:
        return y0
    from .director import score as dscore

    def base(fr):
        # the director's box terms on this framing (crop, headroom, thirds, lead room, tangents, overlap, balance)
        _apply(rd["placed"], fr.boxes, fr.y0)
        s, _ = dscore(rd["placed"], rd["subj"], W, H, fr.y0, scene.get("shot") or "medium")
        return s
    keep = Frame(st0, y0, dict(c=1.0, s=1.0, yh=None, xt=None, pan_all=True))
    cands = [keep] + [c for c in cands if c.desc != keep.desc]
    scored = []
    for fr in cands:
        s, terms = score(fr, rd, scene, W, H, ev, base)
        scored.append((s, fr, terms))
    _apply(rd["placed"], st0, y0)
    scored.sort(key=lambda t: t[0])
    s, fr, terms = scored[0]
    s_keep = next(t for t in scored if t[1] is keep)
    _apply(rd["placed"], fr.boxes, fr.y0)
    for it in rd["placed"]:
        if hasattr(it, "view"):
            it.view = (W, H, fr.y0)
    d = fr.desc
    trace.append("thumbs: %s, %d candidates, best %.2f (layout's own %.2f): c=%.2f s=%.2f horizon %s x %s | %s" % (
        rd["kind"], len(cands), s, s_keep[0], d["c"], d["s"], "%.2f" % d["yh"] if d["yh"] is not None else "kept",
        "%.2f" % d["xt"] if d["xt"] is not None else "kept",
        " ".join("%s=%.2f" % kv for kv in sorted(terms.items()) if kv[1])))
    if os.environ.get("PYDRAW_THUMBS_LOG"):
        for s_, fr_, t_ in scored[:8]:
            trace.append("thumbs:   %.2f %s %s" % (s_, fr_.desc, " ".join("%s=%.2f" % kv for kv in sorted(t_.items()) if kv[1])))
    scene["_cmp"] = dict(kind=rd["kind"], y0=fr.y0 / H, cands=len(cands), score=s, keep=s_keep[0], desc=d)
    return fr.y0


# ---------------------------------------------------------------------------------------------------------------
# R10 repetition with variation
CHAIN = (1.0, .66, .86, .74, .6, .8, .7, .56)   # ratio chain: CV ~0.17-0.2 for 2-8 copies (composition G1 "1, .8, .65")


def _indoor():
    from .scenes import INDOOR
    return INDOOR


def repeat(insts, scene, W, H, y0, trace):
    """copies of one thing standing on one line (two sailboats, three houses, ducks) get unequal sizes, stepped back
    in depth (scaled about the horizon, like director._xf: smaller = farther = higher), and clustered spacing
    (gaps alternate tight / wide: spacing CV >= 0.2) instead of one size on one ground line"""
    from .director import _root, _xf
    import random
    seed = (scene.get("_director") or {}).get("seed", 0) if isinstance(scene.get("_director"), dict) else 0
    rng = random.Random(seed * 31 + 7)
    by_ent = {}
    for it in insts:
        if not hasattr(it, "x") or it.implicit or it.pose == "flying" or _skybody(it):
            continue
        if _root(it) is not it or getattr(it, "stacked", False) or getattr(it, "side", None):
            continue
        if scene.get("place") in _indoor():
            continue   # (furniture is made in standard sizes: bookshelves and chairs in a room do not vary)
        by_ent.setdefault(it.ent, []).append(it)
    for ent, its in by_ent.items():
        if len(its) < 2 or len(its) > 8:
            continue
        e = (scene.get("entities") or [{}] * (ent + 1))[ent] if ent < len(scene.get("entities") or []) else {}
        if e.get("family") or e.get("stack"):
            continue
        ys = [it.y for it in its]
        if max(ys) - min(ys) > H * .12:
            continue   # already staged in depth
        its = sorted(its, key=lambda it: it.x)
        n = len(its)
        cx0 = sum(it.x for it in its) / n
        span0 = (its[-1].x + its[-1].w / 2) - (its[0].x - its[0].w / 2)
        chain = list(CHAIN[:n])
        rest = chain[1:]
        rng.shuffle(rest)
        # the biggest goes on an off-centre slot (not the middle of a row: a centred big copy makes a symmetric pyramid)
        slot = rng.choice([0, n - 1]) if n > 2 else rng.choice([0, 1])
        fac = rest[:slot] + [chain[0]] + rest[slot:]
        hmax = max(it.h for it in its)
        for it, f0 in zip(its, fac):
            f = hmax * f0 / max(1e-6, it.h)   # the chain sets the final heights (copies may come pre-staggered)
            for o in insts:
                if hasattr(o, "x") and _root(o) is it:
                    _xf(o, f, it.x, y0)
        # clustered spacing: gaps alternate tight (a little overlap) and wide
        gaps = []
        for i in range(n - 1):
            mw = min(its[i].w, its[i + 1].w)
            gaps.append((-.12 if i % 2 == (slot % 2) else rng.uniform(.5, 1.0)) * mw)
        tot = sum(it.w for it in its) + sum(gaps)
        x = cx0 - tot / 2
        newx = []
        for i, it in enumerate(its):
            newx.append(x + it.w / 2)
            x += it.w + (gaps[i] if i < n - 1 else 0)
        # keep inside the frame
        lo = min(nx - it.w / 2 for nx, it in zip(newx, its))
        hi = max(nx + it.w / 2 for nx, it in zip(newx, its))
        sh = max(W * .04 - lo, 0) - max(hi - W * .96, 0)
        for it, nx in zip(its, newx):
            dx = nx + sh - it.x
            for o in insts:
                if hasattr(o, "x") and _root(o) is it:
                    o.x += dx
                    for k in ("cord",):
                        pass
        sizes = [it.h for it in its]
        mu = sum(sizes) / n
        cv = (sum((v - mu) ** 2 for v in sizes) / n) ** .5 / mu
        trace.append("thumbs: %d %s varied (size CV %.2f, clustered spacing; was one size on one line, span %.0f)" % (
            n, its[0].concept, cv, span0))


# ---------------------------------------------------------------------------------------------------------------
def geom_line(insts, scene, W, H, y0):
    """a trace line for the measuring scripts (no behaviour): horizon and subject-group box as fractions"""
    try:
        rd = read_scene(insts, scene, W, H, y0)
        if rd is None:
            return "geom: y0=%.3f none" % (y0 / H)
        b = _state(rd["placed"])
        x0, y_0, x1, y1 = _gbox(b, rd["sgroup"])
        xs = ";".join("%s:%.3f,%.3f,%.3f,%.3f" % (it.concept.replace(" ", "_"), (it.x - it.w / 2) / W, (it.y - it.h) / H,
                                                  (it.x + it.w / 2) / W, it.y / H) for it in rd["placed"])
        return "geom: y0=%.3f kind=%s subj=%.3f,%.3f,%.3f,%.3f items=%s" % (y0 / H, rd["kind"], x0 / W, y_0 / H, x1 / W, y1 / H, xs)
    except Exception as ex:
        return "geom: failed %s" % str(ex)[:60]
