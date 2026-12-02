"""Composer rules: light, setting, shadows, depth-sorted drawing, finishing passes."""
import math
from .canvas import Canvas
from .shading import Light, mix, scale, fbm
from .registry import CONCEPTS
from .scenes import SCENES, weather, INDOOR, features
from .colorcheck import enforce
import os
EXP = dict(kv.split("=") for kv in os.environ.get("PYDRAW_EXP", "").split(",") if "=" in kv)


class Ctx:
    pass


def make_light(scene, sun_x, sun_y, W, H, trace):
    t = scene["time"]
    dx = (sun_x - W / 2) / (W / 2)
    if t == "night":
        L = Light((dx * .6, -.6, .5), key=(165, 185, 255), strength=.45, ambient=.25, sky=(50, 60, 110), sky_amount=.15, rim=.3,
                  ground_tint=(.44, .47, .66))
    elif t == "sunset":
        L = Light((dx * .9, -.25, .45), key=(255, 168, 108), strength=.85, ambient=.38, sky=(190, 120, 150), sky_amount=.2, rim=.4,
                  ground_tint=(.95, .8, .7))
    else:
        L = Light((dx * .6, -.65, .52), key=(255, 250, 240), strength=.72, ambient=.48, sky=(150, 190, 240), sky_amount=.18, rim=.25)
    if scene["place"] in INDOOR:
        L.sky, L.sky_amount, L.rim = (230, 220, 205), .12, .15   # rule: indoor fill light is warm, not sky blue
        if t == "night":
            L.key, L.strength, L.ambient, L.ground_tint = (1.0, .82, .59), .6, .35, (.75, .65, .5)  # lamp light (key is 0..1)
    if scene["place"] == "snow" and t == "day" or scene.get("weather") in ("rain", "fog"):
        L.strength, L.ambient = .5, .62   # rule: overcast = soft light, bright fill
    trace.append("compose: light=%s from %s" % (t, "right" if dx > 0 else "left"))
    return L


def shadow(cv, ctx, it):
    if not it.info.get("shadow", True) or getattr(it, "shadow_skip", False):
        return
    if cv.ss == 1 and EXP.get("formlight", "1") != "0" and EXP.get("craft", "1") != "0" and EXP.get("fl_foot", "1") != "0":
        return   # wave 13 (form): the pixel light pass draws a footprint contact shadow from the drawn silhouette instead
    if it.rel == "on" and it.bound is not None and it.bound.concept in ("tree", "pine"):
        return
    L = ctx.L
    alpha = {"day": .34, "sunset": .42, "night": .2}[ctx.time]
    if ctx.place in INDOOR:
        alpha *= .8
    if ctx.place == "water" and it.info.get("setting") == "water":
        return
    stretch = {"day": 1.0, "sunset": 2.0, "night": 1.0}[ctx.time]
    gy = getattr(it, "ground_y", it.y)
    w = it.w * (.52 if it.concept not in ("tree", "pine") else .45)
    off = -L.d[0] * it.w * .16 * stretch   # rule: shadows fall away from the light
    col = (25, 30, 45)
    if EXP.get("shcol", "sky") == "sky":   # rule: shadows are lit by the sky, so they take its hue instead of neutral grey
        col = (L.sky[0] * .22 + 8, L.sky[1] * .22 + 8, L.sky[2] * .26 + 14)
    cv.ellipse(it.x + off, gy, w * (1 + .3 * (stretch - 1)), max(1.0, it.h * .045), col, alpha=alpha)
    if EXP.get("ao", "1") != "0":
        # rule: contact shadow - a small, darker pool right under the object where sky light can't reach
        k = float(EXP.get("ao", "1"))
        cv.ellipse(it.x, gy, it.w * .3, max(.8, it.h * .025), (col[0] * .6, col[1] * .6, col[2] * .6), alpha=min(.9, alpha * 1.4 * k))


def grade(cv, scene, skip=()):
    """Colour grade: warm highlights, cool shadows, gentle S-curve. Pixels of objects in `skip` are left alone."""
    t = scene["time"]
    warm = {"day": (1.06, 1.0, .9), "sunset": (1.1, .96, .85), "night": (.95, 1.0, 1.1)}[t]
    cool = (.85, .95, 1.12)
    mood = scene.get("vary", {}).get("mood", "neutral")
    if mood == "warm":     # rule (variation): colour moods shift the grade's highlight/shadow tints
        warm, cool = (1.1, 1.0, .84), (.92, .94, 1.04)
    elif mood == "cool":
        warm, cool = (1.0, 1.0, 1.0), (.82, .95, 1.18)
    sat = 1.15 if mood == "vivid" else 1.0
    keepw = t != "night" and EXP.get("formlight", "1") != "0" and EXP.get("fl_white", "1") != "0"
    for y, row in enumerate(cv.px):
        idr = cv.ids[y]
        for x, p in enumerate(row):
            if skip and idr[x] in skip:
                continue
            l = (.3 * p[0] + .59 * p[1] + .11 * p[2]) / 255
            s = l * l * (3 - 2 * l)
            m = [warm[i] * s + cool[i] * (1 - s) for i in range(3)]
            if keepw and l > .78 and max(p) - min(p) < 40:
                # wave 13 (form): near-white snow / ice / white fur keeps most of its white under a warm grade
                # (sunset snow turned peach sand, critic4 P3 / penguins)
                kw = min(1.0, (l - .78) / .14) * .7
                m = [m[i] + (1 - m[i]) * kw for i in range(3)]
            for i in range(3):
                v = p[i] * m[i]
                v = 255 * ((v / 255) * .85 + .15 * ((v / 255) ** 2 * (3 - 2 * v / 255)))
                p[i] = v
            if sat != 1.0:
                l2 = .3 * p[0] + .59 * p[1] + .11 * p[2]
                for i in range(3):
                    p[i] = min(255, max(0, l2 + (p[i] - l2) * sat))


NATURAL_SUPPORTS = {"rock", "boulder", "log", "stump", "tree stump", "haystack", "hay bale", "pumpkin", "mushroom", "hill",
                    "sand dune", "iceberg", "cloud", "car", "bus", "truck", "pickup truck", "van", "taxi", "train", "tractor",
                    "cake", "roof", "house", "barn", "red barn", "shed", "piano", "ball", "soccer ball", "beach ball", "basketball", "suitcase", "barrel", "crate", "chest", "trunk", "drum", "turtle", "tortoise"}   # night (scene): riders sit on the drawn top (pydraw/attach.snap_top)


def compose(scene, insts, y0, W, H, rng, trace, ss=2):
    ctx = Ctx()
    ctx.time, ctx.place, ctx.season, ctx.y0 = scene["time"], scene["place"], scene["season"], y0
    ctx.W, ctx.H = W, H
    ctx.scene = scene   # wave 15 (people): figures read their prompt's verbs while drawn (cv.scene is set after drawing)
    from .tether import spread as _tether_gap   # language shift 3: a tied thing steps back so its rope shows
    _tether_gap(insts, W, trace)
    # rule: the sun goes on the side the subject faces, so the subject's face is lit
    facing = insts[0].facing if insts else ("right" if rng.random() < .5 else "left")
    side = 1 if facing == "right" else -1
    sx = W / 2 + side * W * (.33 if scene["time"] != "sunset" else .26)
    sy = y0 * (.22 if scene["time"] != "sunset" else .8)
    if scene["place"] == "sky":
        sy = y0 * .15
    ctx.sun = (sx, sy)
    ctx.L = make_light(scene, sx, sy, W, H, trace)
    from .world import light_hook as _wl; _wl(scene, ctx.L, trace)   # wave 13 (world): blue hour twilight light
    from .skies import light_hook as _skl; _skl(scene, ctx.L, trace)   # wave 14 (skies): dawn is its own light
    if EXP.get("light") == "drama":
        ctx.L.strength *= 1.25
        ctx.L.ambient *= .8
    if ss == 1:
        from .pixelcraft import pixel_light
        pixel_light(ctx.L, trace)
    ctx.haze_color = (200, 220, 240)
    cv = Canvas(W, H, ss=ss)
    cv.id_concept = {}
    cv.id_inst = {}
    cv.unit = H / 128.0
    ctx.insts = insts   # wave 14 (skies): the sky keeps a quiet zone behind the subject
    bg = SCENES.get(scene["place"], SCENES["field"])
    cv.cur_layer = 2   # wave 15 (gbuf): backdrop layer tags (only recorded while a G-buffer is captured): 2 = setting
    if scene["place"] in ("beach", "water"):
        bg(cv, ctx, scene, rng, trace, insts)
    else:
        bg(cv, ctx, scene, rng, trace)
    if EXP.get("bgsoft", "0") != "0":
        # rule: the background is a little softer (lower contrast, toward the haze colour) so subjects pop
        k = float(EXP.get("bgsoft"))
        hc = ctx.haze_color
        for row in cv.px:
            for p in row:
                l = .3 * p[0] + .59 * p[1] + .11 * p[2]
                for i in range(3):
                    v = l + (p[i] - l) * (1 - .35 * k)
                    p[i] = v + (hc[i] - v) * .18 * k
    cv.cur_layer = 4   # gbuf: named scenery features
    features(cv, ctx, scene, rng, trace)
    from .planes import midplane as _midplane   # wave 13 (director): small hazed bushes / rocks between subject and horizon
    cv.cur_layer = 5   # gbuf: mid plane
    _midplane(cv, ctx, scene, insts, trace)
    cv.cur_layer = 8   # gbuf: anything else drawn without an id (tethers, cords, effects)
    concepts_used = {it.concept for it in insts}
    ctx.deco_flowers = scene["place"] == "field" and "flower" not in concepts_used and scene["time"] != "night" and not scene.get("sparse")
    riders = [it for it in insts if it.rel == "on" and it.pose != "flying"]
    ground = [it for it in insts if it.pose != "flying" and it.rel != "on"]
    flying = [it for it in insts if it.pose == "flying"]
    oid = [0]
    outline_ids = set()
    ctx.colored_ids = set()
    ctx.organic_ids = set()

    def draw(it):
        oid[0] += 1
        cv.cur_id = oid[0]
        cv.id_concept[oid[0]] = it.concept   # wave 12 (mood): which object each id is
        cv.id_inst[oid[0]] = it   # night pixel round 3: post passes (cast shadow, reflection, fog depth) read the instance
        it._oid = oid[0]
        outline_ids.add(oid[0])
        if it.info.get("animal") or it.concept in ("person", "fruit", "apple", "pear", "orange", "banana"):
            ctx.organic_ids.add(oid[0])   # read by pixelcraft.form_shadow (organic forms only)
        _cond = (getattr(it, "attrs", None) or {}).get("cond")
        if _cond:
            from . import language as _lang
            _cond = _cond if _lang.on("condpx") else None
        _snap = None
        if _cond:   # night wave (language): conditions need what was behind the object (torn holes, bent shapes)
            from .condition_px import snapshot as _cond_snap
            _snap = _cond_snap(cv)
        sink = 0
        if it.info.get("animal") and it.concept not in ("person", "bird", "butterfly", "fish", "snake", "duck", "owl", "penguin") \
                and it.pose in ("lying", "sleeping", "sitting", "resting") and getattr(it, "worn_by", None) is None \
                and getattr(it, "clip_below", None) is None \
                and not (it.pose == "sitting" and it.concept in ("dog", "cat") and EXP.get("sit2", "1") != "0"):
            # rule: a lying / sitting animal is drawn sunk into the ground with everything below the ground clipped,
            # so the legs fold out of sight
            sink = it.h * (.3 if it.pose != "sitting" else .2)
            if (it.pose == "sleeping" or (it.pose in ("lying", "resting") and EXP.get("qlie2", "1") != "0")) \
                    and EXP.get("doze2", "1") != "0":   # wave 14 figures2 (qlie2): lying sinks to the belly too
                # rule (night characters 2, doze2): long-legged sleepers sink until the belly rests on the ground
                # (a sleeping deer / lion stood knee-deep in the grass)
                sink = it.h * {"deer": .4, "horse": .42, "zebra": .42, "cow": .4, "lion": .4, "tiger": .4, "wolf": .38,
                               "goat": .4, "sheep": .36, "giraffe": .3, "camel": .42, "llama": .42}.get(it.concept, .3)
            cv.clip_y = it.y
            it.y += sink
        if getattr(it, "clip_below", None) is not None:
            cv.clip_y = it.clip_below   # night (scene): a rider in a vehicle is hidden below the door line
        if getattr(it, "cord", None):
            from .attach import draw_cord   # night (scene): a hanging thing's cord, drawn under it
            draw_cord(cv, ctx, it)
        if getattr(it, "hollow", None):
            from .attach import draw_hollow   # language shift 3: an owl in a tree hole
            draw_hollow(cv, ctx, it)
        if getattr(it, "limb", None):
            from .attach import draw_limb   # night (scene): the branch an animal in a tree sits on
            draw_limb(cv, ctx, it)
        if getattr(it, "perch", False):
            from .perch import draw as draw_perch
            draw_perch(cv, ctx, it)   # rule: a perch is a limb under the animal (pydraw/perch.py)
        elif (getattr(it, "attrs", None) or {}).get("char") and _c2d_char(cv, ctx, it):
            pass   # wave 20 (quad, knob c2d): "a fox sitting" is a sitting animal, not the chibi sit character
        elif (getattr(it, "attrs", None) or {}).get("char"):
            from .character2d import draw as draw_char   # wave 12: animals drawn as characters (face, clothes, anthro)
            draw_char(cv, ctx, it)
        elif (getattr(it, "attrs", None) or {}).get("text"):   # rule (wave 12): carriers of writing (pydraw/typography)
            from .typography.draw2d import draw as _text_draw
            _text_draw(cv, ctx, it, CONCEPTS[it.concept]["draw"], trace)
        else:
            from .stilllife import sprite as _still_sprite   # wave 14 (stilllife): "a basket of apples in the grass"
            if not _still_sprite(cv, ctx, it, scene, trace):
                from .contact import draw_held as _cx_draw   # wave 20 (contact, cx_hold): a held prop rotates about its grip
                _cx_draw(CONCEPTS[it.concept]["draw"], cv, ctx, it)
            if (getattr(it, "attrs", None) or {}).get("wear") and getattr(it, "head", None):
                from .character2d import wear_person   # wave 12: hats / glasses / neckwear a person wears
                wear_person(cv, ctx, it)
        if sink:
            it.y -= sink
            cv.clip_y = None
        if getattr(it, "clip_below", None) is not None:
            cv.clip_y = None
        cv.cur_id = None
        if scene.get("style") == "silhouette":
            # rule: silhouette style = every object becomes one flat dark shape against the sky
            for yy in range(cv.h):
                idr, row = cv.ids[yy], cv.px[yy]
                for xx in range(cv.w):
                    if idr[xx] == oid[0]:
                        row[xx][0], row[xx][1], row[xx][2] = 22, 18, 30
            return
        if getattr(it, "material", None):   # rule: materials re-skin the object's pixels, keeping its shading
            from .materials import apply as apply_material
            apply_material(cv, oid[0], it.material, trace, it.concept, color=it.color)
        elif it.color and getattr(it, "color_explicit", True):   # rule: an explicitly requested colour must dominate the object
            # (colours implied by the noun, like "school bus" -> yellow, are left to the concept's own drawing)
            enforce(cv, oid[0], it.color, trace, it.concept)
            ctx.colored_ids.add(oid[0])
        if _snap is not None:   # rule: rare adjectives (tattered, rusty, gleaming, gnarled...) drawn on the object's pixels
            from .condition_px import apply as _cond_apply
            _cond_apply(cv, oid[0], _cond, _snap, it, trace, seed=getattr(it, "k", 0))
        if getattr(it, "surface", None) == "cracked":
            from .surface import draw_cracks   # night (scene): a cracked surface state
            draw_cracks(cv, ctx, it, oid[0])

    def draw_riders(host):
        for r in riders:
            if r.bound is host:
                hand = getattr(host, "hand", None)
                if getattr(r, "held_by", None) is not None and hand and r.concept not in ("kite", "balloon"):
                    # rule: a held thing is placed with its grip in the holder's actual hand (reported by the person concept);
                    # a second held thing goes in the other hand
                    nheld = getattr(host, "_held_n", 0)
                    host._held_n = nheld + 1
                    r.x = hand[0] if nheld == 0 else hand[0] - (hand[0] - host.x) * 1.6
                    r.y = hand[1] + (r.h * .06 if r.concept == "umbrella" else r.h * .45)
                    if nheld == 0 and host.concept == "person":
                        from .contact import on as _cx_on, place_held as _cx_place
                        if _cx_on("cx_hold"):   # wave 20 (contact, phys-020): the grip point in the fist, not beside it
                            _cx_place(host, r, hand, trace)
                if getattr(host, "c2d", None) is not None and getattr(r, "riding", False):
                    from .contact import on as _cx_on2, seat_on_mount as _cx_seat
                    if _cx_on2("cx_seat"):   # wave 20 (contact): the rider sits on the mount's DRAWN back (quad landmarks)
                        _cx_seat(host, r, trace)
                if getattr(r, "attach_kind", None) in ("back", "stuffed", "topper") or (
                        host.concept in NATURAL_SUPPORTS and r.rel == "on" and getattr(r, "held_by", None) is None
                        and not getattr(r, "attach_kind", None) and EXP.get("snapsup", "1") != "0"):
                    from .attach import snap_top   # night (scene): sits on the host's DRAWN top, not its box top
                    snap_top(cv, host, r)
                draw(r)
                draw_riders(r)
        fn = host.__dict__.pop("after_riders", None)   # night characters 2: e.g. a puddle's splash over the splasher
        if fn:
            fn()
    if scene["place"] in INDOOR:
        # rule: things resting on a flying / hung thing are drawn after it
        for it in sorted(flying, key=lambda i: (1 if i.bound is not None and i.bound in flying else 0, i.h)):
            draw(it)
    else:
        for it in sorted(flying, key=lambda i: i.h):
            if it.bound is None:
                draw(it)
    for it in sorted(ground, key=lambda i: (-i.d, i.y)):   # painter's algorithm: far to near
        shadow(cv, ctx, it)
        draw(it)
        draw_riders(it)
    for it in flying:
        if it.bound is not None and scene["place"] not in INDOOR:
            draw(it)
    from .tether import draw_px as _tethers   # language shift 3: "a boat tied to a dock with a rope" (rope line)
    _tethers(cv, ctx, insts, trace)
    from .contact import draw_lines as _cx_lines   # wave 20 (contact): lead rope, wagon handle, tug rope, fishing line
    _cx_lines(cv, ctx, insts, trace)
    trace.append("compose: drew %d objects far-to-near" % len(insts))
    cv.light_dx, cv.time, cv.place = ctx.L.d[0], ctx.time, ctx.place
    cv.light, cv.sun, cv.y0 = ctx.L, ctx.sun, y0   # wave 13 (form): the one key light, read by pydraw/formlight.py
    cv.scene = scene   # wave 14 (craft): pixel passes read the weather / mood words (cloud shadows only in clear sun)
    cv.organic_ids = ctx.organic_ids   # read by pixelart.finish (rim pixels, bloom)
    finish(cv, ctx, scene, rng, insts, trace)
    return cv, outline_ids


def finish(cv, ctx, scene, rng, insts, trace):
    W, H, y0, L = cv.w, cv.h, ctx.y0, ctx.L
    u = H / 128.0
    animals = [it for it in insts if it.pose != "flying"]
    from . import pixeltex
    _tuft = pixeltex.active(cv, "tuft")
    cv.cur_layer = 3   # gbuf: grass tufts / field flowers belong to the ground
    if scene["place"] in ("field", "mountains", "forest") and scene.get("season") != "autumn":
        if _tuft:
            pixeltex.grass(cv, ctx, scene, rng, trace)
        for _ in range(0 if _tuft else int(W * H / (60 * u * u) * float(EXP.get("grass", .4)))):
            gx, gy = rng.uniform(0, W), rng.uniform(y0 + (H - y0) * .1, H)
            t = (gy - y0) / (H - y0)
            hgt = (1 + 4 * t) * u
            skip = False
            for a in animals:   # rule: grass never paints over things; only short tufts at their feet
                if abs(gx - a.x) < a.w * .55 and a.y - a.h < gy < a.y + 2 * u:
                    if gy < a.y - 2 * u:
                        skip = True
                    hgt *= .3
            if skip:
                continue
            g = L.ground(mix((75, 145, 58), (40, 95, 35), rng.random()))
            cv.capsule(gx, gy, gx + rng.uniform(-1, 1) * u, gy - rng.uniform(.5, 1) * hgt, .3 * u, g, alpha=.7)
        if scene.get("flower_field"):
            # rule: "tulip field" = rows of bigger flowers in the named colour (or mixed) over the whole ground
            from .understanding import COLORS
            fc = scene["flower_field"]
            pal = [COLORS[fc]] if fc in COLORS else [(235, 60, 80), (250, 200, 50), (240, 130, 170), (250, 245, 245), (150, 80, 200)]
            for _ in range(int(W * H / (45 * u * u))):
                fx, fy = rng.uniform(0, W), rng.uniform(y0 + (H - y0) * .05, H)
                if cv.ids[min(H - 1, int(fy))][min(W - 1, int(fx))]:
                    continue   # rule: field flowers never paint over objects
                t = (fy - y0) / (H - y0)
                r = (.4 + 1.3 * t) * u
                cv.capsule(fx, fy, fx, fy + r * 1.6, max(.4, r * .25), L.ground((60, 130, 50)))
                cv.ellipse(fx, fy, r, r * 1.2, L.ground(rng.choice(pal)))
            trace.append("compose: flower field (%s)" % fc)
        elif ctx.deco_flowers and pixeltex.active(cv, "bloom"):
            pixeltex.flowers(cv, ctx, scene, rng, trace, [(250, 245, 250), (252, 216, 70), (238, 120, 165)], int(14 * W / 384 * 2))
        elif ctx.deco_flowers:
            for _ in range(int(14 * W / 384 * 2)):
                fx, fy = rng.uniform(0, W), rng.uniform(y0 + (H - y0) * .3, H - 2 * u)
                col = L.ground(rng.choice([(250, 245, 250), (252, 216, 70), (238, 120, 165)]))
                cv.ellipse(fx, fy, .7 * u, .7 * u, col)
            trace.append("compose: decorative flowers (flower not in prompt)")
    if cv.ss > 1:   # wave 13 (form): the smooth renderer gets the same one-light pass, as continuous ramps
        from . import formlight as _fl
        if _fl.on() and _fl.on("fl_smooth"):
            import numpy as _np
            cv.light, cv.sun, cv.y0 = ctx.L, ctx.sun, ctx.y0
            cv.px = _fl.apply(_np.asarray(cv.px, float), _np.asarray(cv.ids, _np.int64), cv, trace, smooth=True).tolist()
    from .planes import foreground as _fgplane   # wave 13 (director): the nearest plane (grass / reeds / a branch)
    cv.cur_layer = 6   # gbuf: foreground plane
    _fgplane(cv, ctx, scene, insts, trace)
    cv.cur_layer = 7   # gbuf: weather (rain, snow, fog marks)
    weather(cv, ctx, scene, rng, trace)
    cv.cur_layer = 8
    if EXP.get("grade", "1") == "1":
        # rule: colour grade (warm highlights, cool shadows; +0.13 judge aesthetic), except on objects whose
        # colour the prompt named, which must stay exactly that colour
        grade(cv, scene, skip=ctx.colored_ids)
    if scene.get("mood"):
        from .mood import grade_px   # wave 12: mood palette, contrast, exposure, haze, vignette, dutch angle
        grade_px(cv, scene, skip=ctx.colored_ids, y0=y0)
    from .skies import plan as _skplan; _skplan(cv, scene, insts, trace)   # wave 14 (skies): fog / storm value plans
    from .planes import separate as _separate   # wave 13 (director): subject value vs the background right behind it
    _separate(cv, scene, insts, trace)
    # vignette (rule: darken corners to focus the subject; pixel art skips it because it bands into rings)
    if cv.ss == 1 or scene.get("_gbuf") or scene.get("style") in ("comic", "pop", "sketch"):
        return
    for y in range(H):
        row = cv.px[y]
        for x in range(W):
            d = ((x - W / 2) ** 2 + (y - H / 2) ** 2) / ((W / 2) ** 2 * 2)
            k = 1 - (.25 if cv.ss > 1 else .08) * d * d   # rule: pixel art gets a faint vignette (strong ones band)
            p = row[x]
            p[0] *= k; p[1] *= k; p[2] *= k


def _c2d_char(cv, ctx, it):
    """wave 20 (quad): False unless c2d=1 and the char is a plain 'sit' (no chibi / clothes) the prompt says sits"""
    if EXP.get("c2d", "0") == "0":
        return False
    from .concepts.zz_creature import _c2d
    return _c2d(cv, ctx, it)
