"""Composer rules: sky, light, ground, shadows, depth-sorted drawing, finishing passes."""
import math
from .canvas import Canvas
from .shading import Light, mix, scale, fbm, lit_ellipse
from .knowledge import CONCEPTS


class Ctx:
    pass


def make_light(scene, sun_x, sun_y, W, H, trace):
    t = scene["time"]
    dx = (sun_x - W / 2) / (W / 2)
    if t == "night":
        L = Light((dx * .6, -.6, .5), key=(170, 190, 255), strength=.42, ambient=.22, sky=(50, 60, 110), sky_amount=.15, rim=.3,
                  ground_tint=(.32, .36, .55))
    elif t == "sunset":
        L = Light((dx * .9, -.25, .45), key=(255, 165, 105), strength=.85, ambient=.36, sky=(190, 120, 150), sky_amount=.2, rim=.4,
                  ground_tint=(.95, .8, .7))
    else:
        L = Light((dx * .6, -.65, .52), key=(255, 250, 240), strength=.75, ambient=.45, sky=(150, 190, 240), sky_amount=.18, rim=.25)
    if scene["place"] == "snow" and t == "day":
        L.strength, L.ambient = .55, .6   # rule: snow = overcast, soft light, bright fill
    trace.append("compose: light=%s from %s" % (t, "right" if dx > 0 else "left"))
    return L


def sky_colors(scene):
    t, p = scene["time"], scene["place"]
    if t == "night":
        return (8, 12, 35), (38, 48, 88)
    if t == "sunset":
        return (60, 60, 125), (255, 170, 95)
    if p == "snow":
        return (150, 165, 185), (215, 222, 230)
    return (90, 145, 222), (205, 225, 240)


def background(cv, ctx, scene, rng, insts, trace):
    W, H, y0, L = cv.w, cv.h, ctx.y0, ctx.L
    top, hor = sky_colors(scene)
    if scene["time"] == "sunset":
        mid = (235, 120, 95)
        cv.rows(0, y0 + 2, lambda x, y: mix(top, mid, y / (y0 * .6)) if y < y0 * .6 else mix(mid, hor, (y - y0 * .6) / (y0 * .4)))
    else:
        cv.rows(0, y0 + 2, lambda x, y: mix(top, hor, y / y0))
    ctx.haze_color = hor
    sx, sy = ctx.sun
    if scene["time"] == "night":
        for _ in range(int(W * y0 / 900)):   # stars
            x, y = rng.uniform(0, W), rng.uniform(0, y0 * .85)
            r = rng.choice([.6, .7, .9, 1.2])
            cv.ellipse(x, y, r, r, (255, 255, 240), alpha=rng.uniform(.4, 1))
        cv.ellipse(sx, sy, H * .09, H * .09, (230, 235, 255), alpha=.12)
        lit_ellipse(cv, ctx.L, sx, sy, H * .045, H * .045, (245, 245, 230))
        cv.ellipse(sx + H * .02, sy - H * .012, H * .04, H * .04, top)   # crescent
        trace.append("compose: night sky -> stars + crescent moon")
    else:
        sun_c = (255, 246, 205) if scene["time"] == "day" else (255, 215, 140)
        if not (scene["place"] == "snow" and scene["time"] == "day"):
            cv.ellipse(sx, sy, H * .16, H * .16, sun_c, alpha=.18)
            cv.ellipse(sx, sy, H * .07, H * .07, sun_c)
        n_cl = 0 if scene["place"] == "snow" else rng.randint(2, 3)
        for _ in range(n_cl):   # clouds, lit by the same sun
            cx, cy, s = rng.uniform(.1, .9) * W, rng.uniform(.1, .45) * y0, rng.uniform(.5, 1.0) * H / 384
            ccol = (238, 242, 250) if scene["time"] == "day" else (250, 190, 170)
            for k in range(5):
                lit_ellipse(cv, ctx.L, cx + k * 14 * s - 28 * s, cy - (8 * s if k in (1, 2) else 0), 20 * s, 14 * s, ccol, alpha=.95)
    place = scene["place"]
    if place == "beach":
        sea_y = y0
        # rule: things standing on the beach stand on sand, so the waterline goes above the highest foot
        feet = [it.y for it in insts if it.pose != "flying" and it.rel != "on"]
        shore = y0 + (H - y0) * .28
        if feet:
            shore = max(y0 + (H - y0) * .05, min(y0 + (H - y0) * .2, min(feet) - (H - y0) * .12))
        cv.rows(sea_y, shore, lambda x, y: L.ground(mix((40, 110, 170), (70, 160, 190), (y - sea_y) / (shore - sea_y))))
        for _ in range(40):
            wy = rng.uniform(sea_y + 3, shore - 2)
            wx = rng.uniform(0, W)
            cv.capsule(wx, wy, wx + rng.uniform(6, 20), wy, .7, (240, 250, 255), alpha=.35)
        cv.rows(shore, H, lambda x, y: L.ground(mix((240, 220, 170), (215, 190, 140), fbm(x * .04, y * .1, 21) * .8 + (y - shore) / (H - shore) * .3)))
        foam = lambda x: shore + 3 * math.sin(x * .05) + 2
        cv.poly([(x, foam(x)) for x in range(0, W + 8, 8)] + [(W, shore - 4), (0, shore - 4)], (245, 250, 255), alpha=.7)
        trace.append("compose: beach -> sea band, foam line, sand texture")
    else:
        snow = place == "snow"
        far_c = (230, 236, 245) if snow else (95, 150, 80)
        hills = [(y0 - H * .05, H * .045, .55), (y0 - H * .012, H * .03, .3)]
        for li, (by, amp, hz) in enumerate(hills):
            col = L.ground(mix(far_c, ctx.haze_color, hz))
            ph = rng.uniform(0, 6)
            pts = [(x, by - amp * math.sin(x * .012 + ph) - amp * .5 * math.sin(x * .031 + 1 + ph)) for x in range(0, W + 8, 8)]
            cv.poly(pts + [(W, H), (0, H)], col)

        def gnd(x, y):
            t = (y - y0) / (H - y0)
            n = fbm(x * .05, y * .12, 9)
            if snow:
                c = mix((245, 248, 252), (205, 215, 232), t * .5 + n * .4)
            else:
                c = mix((120, 178, 82), (55, 110, 45), t * .8 + n * .35 - .1)
            return L.ground(c)
        cv.poly([(0, y0 + 4), (W, y0 - 2), (W, H), (0, H)], gnd)
        trace.append("compose: %s ground with %s" % ("snow" if snow else "grass", "rolling hills"))


def shadow(cv, ctx, it):
    L = ctx.L
    alpha = {"day": .38, "sunset": .45, "night": .2}[ctx.time]
    stretch = {"day": 1.0, "sunset": 2.2, "night": 1.0}[ctx.time]
    w = it.w * (.55 if it.concept not in ("tree", "pine") else .45)
    off = -L.d[0] * it.w * .18 * stretch   # rule: shadows fall away from the light
    cv.ellipse(it.x + off, it.y, w * (1 + .3 * (stretch - 1)), max(1.5, it.h * .05), (20, 35, 25), alpha=alpha)


def compose(scene, insts, y0, W, H, rng, trace):
    ctx = Ctx()
    ctx.time, ctx.place, ctx.season, ctx.y0 = scene["time"], scene["place"], scene["season"], y0
    # rule: the sun goes on the side the subject faces, so the subject's face is lit
    facing = insts[0].facing if insts else "right"
    side = 1 if facing == "right" else -1
    sx = W / 2 + side * W * (.33 if scene["time"] != "sunset" else .28)
    sy = y0 * (.22 if scene["time"] != "sunset" else .82)
    ctx.sun = (sx, sy)
    ctx.L = make_light(scene, sx, sy, W, H, trace)
    cv = Canvas(W, H)
    background(cv, ctx, scene, rng, insts, trace)
    concepts_used = {it.concept for it in insts}
    # decoration rule: never add instances of a concept the prompt counts (counting fidelity)
    if scene["place"] == "field" and "flower" not in concepts_used:
        ctx.deco_flowers = True
    else:
        ctx.deco_flowers = False
    hosts = {id(it.bound) for it in insts if it.rel == "on" and it.bound is not None}
    ground = [it for it in insts if it.pose != "flying" and it.rel != "on"]
    riders = [it for it in insts if it.rel == "on" and it.pose != "flying"]
    flying = [it for it in insts if it.pose == "flying"]
    for it in sorted(flying, key=lambda i: i.h):
        CONCEPTS[it.concept]["draw"](cv, ctx, it)
    for it in sorted(ground, key=lambda i: (-i.d, i.y)):   # painter's algorithm: far to near
        shadow(cv, ctx, it)
        CONCEPTS[it.concept]["draw"](cv, ctx, it)
        for r in riders:
            if r.bound is it:
                CONCEPTS[r.concept]["draw"](cv, ctx, r)
    trace.append("compose: drew %d objects far-to-near" % len(insts))
    finish(cv, ctx, scene, rng, insts, trace)
    return cv


def finish(cv, ctx, scene, rng, insts, trace):
    W, H, y0, L = cv.w, cv.h, ctx.y0, ctx.L
    animals = [it for it in insts if it.info.get("animal") and it.pose != "flying"]
    if scene["place"] == "field":
        for _ in range(int(W * H / 160)):
            gx, gy = rng.uniform(0, W), rng.uniform(y0 + (H - y0) * .1, H)
            t = (gy - y0) / (H - y0)
            hgt = (2 + 12 * t) * H / 384
            for a in animals:   # rule: grass never buries an animal's legs
                if abs(gx - a.x) < a.w * .55 and a.y - a.h * .5 < gy < a.y + 4:
                    hgt *= .25
            g = L.ground(mix((70, 140, 55), (40, 95, 35), rng.random()))
            cv.capsule(gx, gy, gx + rng.uniform(-3, 3), gy - rng.uniform(.5, 1) * hgt, .5 + .5 * t, g, alpha=.65)
        if ctx.deco_flowers:
            for _ in range(int(18 * W / 384)):
                fx, fy = rng.uniform(0, W), rng.uniform(y0 + (H - y0) * .3, H - 4)
                col = rng.choice([(245, 240, 245), (250, 215, 70), (235, 120, 160)])
                col = L.ground(col)
                for k in range(5):
                    a = k * 2 * math.pi / 5
                    cv.ellipse(fx + math.cos(a) * 2.2, fy + math.sin(a) * 2.2, 1.8, 1.8, col)
                cv.ellipse(fx, fy, 1.2, 1.2, L.ground((240, 180, 40)))
            trace.append("compose: decorative flowers (flower not in prompt)")
    if scene["place"] == "snow":
        for _ in range(int(W * H / 700)):
            r = rng.choice([.8, 1.0, 1.4, 1.8])
            cv.ellipse(rng.uniform(0, W), rng.uniform(0, H), r, r, (255, 255, 255), alpha=rng.uniform(.5, .9))
        trace.append("compose: falling snow")
    # vignette
    for y in range(H):
        row = cv.px[y]
        for x in range(W):
            d = ((x - W / 2) ** 2 + (y - H / 2) ** 2) / ((W / 2) ** 2 * 2)
            k = 1 - .3 * d * d
            p = row[x]
            p[0] *= k; p[1] *= k; p[2] *= k
