"""Mythical creatures as recipes over existing models (pure composition of SDF parts, no new hand-made animals):
each recipe names a base body, the donors it borrows from, and the kit operations (head swap, cut, graft wings /
horn / tail). See pydraw3d/imagine_kit.py."""
import math
import numpy as np

from . import sdf as S
from .models import Part, MODELS
from .imagine import clipped, moved, analyze, model_of, union, apply_skin, clone, lum
from .imagine_kit import (head_swap, head_of, facing, wings, horn, curved_horns, antlers, fish_tail, graft_onto,
                          plane_region, back_point, place_piece, sphere_region, _mirror_z)
from .models_animals import chain


class _Inst:
    def __init__(self, word="", k=0):
        self.word, self.k, self.pose, self.facing, self.count, self.attrs = word, k, None, None, 1, {}


def person(col=None, word="woman", k=1):
    fn, a = MODELS["person"]
    return fn(col, _Inst(word, k)), a


def _m(word, col=None):
    m = model_of(word, col)
    if not m:
        raise ValueError("no model for " + word)
    return m


def upper_body(col=None, word="woman", k=1, cut=.47):
    """A person from the hips up (the hip point (0, cut, 0) is returned as the attachment)."""
    pp, a = person(col, word, k)
    return clipped(pp, plane_region((0, cut, 0), (0, -1, 0)), keep="out"), np.array([0, cut, 0.0])


def horse_like(col, horse_col=None):
    return _m("horse", col or horse_col)


def recolor(parts, idx, col):
    out = list(parts)
    out[idx] = clone(out[idx], color=col)
    return out


def eagle_head(c, r, f=1, col=(250, 250, 245), beak=(245, 190, 40)):
    """A feathered raptor head at c (radius r) looking along +x (f=1) / -x: round crown, hooked yellow beak, eyes
    under a brow."""
    from .models_animals import rcone
    c = np.asarray(c, float)
    fx = np.array([f, 0, 0.0])
    b0 = c + fx * r * .75 + np.array([0, -.05 * r, 0])
    b1 = c + fx * r * 1.55 + np.array([0, -.25 * r, 0])
    b2 = c + fx * r * 1.45 + np.array([0, -.6 * r, 0])
    ec = c + fx * r * .45 + np.array([0, .2 * r, .62 * r])

    def head(p):
        d = S.ellipsoid(p, c.astype(np.float32), np.array([r * 1.05, r * .92, r * .85], np.float32))
        d = S.smin(d, S.ellipsoid(p, (c - fx * r * .55 - np.array([0, r * .5, 0])).astype(np.float32), np.array([r * .9, r * .9, r * .8], np.float32)), r * .3)
        return d * .9 - .006 * S.noise3(p * 40, 2)
    return [Part(head, col, spec=.15, rough=.8, tex="fur"),
            Part(lambda p: np.minimum(rcone(p, b0, b1, r * .32, r * .12), rcone(p, b1, b2, r * .12, r * .03)), beak, k=r * .1, spec=.6, rough=.25),
            Part(lambda p: S.sphere(_mirror_z(p), ec.astype(np.float32), r * .16), (25, 20, 15), spec=1.0, rough=.05),
            Part(lambda p: S.capsule(_mirror_z(p), ec + np.array([-f * r * .2, r * .2, .02 * r]), ec + np.array([f * r * .25, r * .14, .02 * r]), r * .07),
                 col, k=.0, spec=.15, rough=.8)]


def _raptor_front(body_parts, ba, scale=1.0):
    st = analyze(body_parts, ba)
    hc, hr = head_of(st)
    f = facing(st) or 1
    keep = [pt for j, pt in enumerate(body_parts) if j == st["body"] or st["parts"][j]["n"] == 0 or
            np.linalg.norm(np.asarray(st["parts"][j]["c"]) - hc) > hr * 1.6 or st["parts"][j]["vol"] > .35]
    body = clipped(keep, sphere_region(hc, hr * 1.0), keep="out")
    return body + eagle_head(hc + np.array([0, .02, 0]), hr * scale, f), st


# ---------------------------------------------------------------- recipes
def r_griffin(c, inst=None):
    # rule: griffin = lion body + eagle head + eagle wings
    lion, la = _m("lion", c or (205, 160, 90))
    out, st = _raptor_front(lion, la, 1.0)
    root = back_point(union(lion), st, .15) - np.array([0, .03, 0])
    return out + wings(root, .75, "feather", (120, 82, 50), (70, 50, 35), tilt=1.05, sweep=.55, z0=.08)


def r_hippogriff(c, inst=None):
    horse, ha = _m("horse", c or (150, 110, 75))
    out, st = _raptor_front(horse, ha, .95)
    root = back_point(union(horse), st, .2) - np.array([0, .03, 0])
    return out + wings(root, .75, "feather", (120, 82, 50), (70, 50, 35), z0=.08)


def _unicorn(c, horn_on=True, wing_on=False):
    hp, ha = _m("horse", c or (246, 244, 248))
    st = analyze(hp, ha)
    # rule: a unicorn's mane and tail are pastel; the horn is a golden spiral on the forehead
    out = recolor(hp, 1, (215, 150, 235))
    out = recolor(out, 2, (170, 150, 240))
    hc, hr = head_of(st)
    f = facing(st) or 1
    if horn_on:
        base = hc + np.array([f * .05, hr * .55, 0])
        out += horn(base, (.75 * f, 1, 0), .3, .03)
    if wing_on:
        root = back_point(union(hp), st, .35) - np.array([0, .03, 0])
        out += wings(root, .7, "feather", (250, 250, 252), (225, 230, 245), z0=.08)
    return out


def r_unicorn(c, inst=None):
    return _unicorn(c)


def r_alicorn(c, inst=None):
    return _unicorn(c, True, True)


def r_pegasus(c, inst=None):
    return _unicorn(c, False, True)


def r_centaur(c, inst=None):
    hp, ha = _m("horse", (150, 95, 55))
    st = analyze(hp, ha)
    f = facing(st) or 1
    hc, hr = head_of(st)
    # rule: a centaur = a horse whose head and neck are replaced by a human torso rising from the withers
    wx = float(st["c"][0]) + .5 * (hc[0] - float(st["c"][0]))
    wy = .72
    body = clipped(hp, plane_region((wx, wy - .1, 0), (f * 1.0, 1.0, 0)), keep="out")
    body = [pt for j, pt in enumerate(body) if j != 1]   # no mane
    up, hip = upper_body(c or (205, 160, 120), "man", 0, cut=.5)
    up = recolor(up, 3, (238, 196, 160)) if len(up) > 3 else up
    return body + place_piece(up, hip, (wx + .02 * f, wy - .14, 0), 1.05, -1.0 * f)


def r_mermaid(c, inst=None):
    up, hip = upper_body((150, 90, 190), "woman", 1, cut=.47)
    tail_c = c or (40, 165, 150)
    tail = fish_tail(hip + np.array([0, .03, 0]), [(.02, -.3, -.02), (.12, -.44, -.04), (.35, -.46, -.02), (.55, -.36, 0), (.66, -.25, 0)],
                     1.0, .105, tail_c, tuple(np.clip(np.asarray(tail_c) * 1.25, 0, 255)))
    return up + tail


def r_minotaur(c, inst=None):
    pp, pa = person(c or (120, 80, 50), "man", 2)
    bull, ba = _m("bull", (110, 70, 45))
    out = head_swap(pp, analyze(pp, pa), bull, analyze(bull, ba), scale_k=1.6, keep_r=1.4)
    st = analyze(pp, pa)
    hc, hr = head_of(st)
    return out + curved_horns(hc + np.array([0, hr * .9, .0]), .17, .022)


def r_sphinx(c, inst=None):
    lion, la = _m("lion")
    pp, pa = person((200, 170, 110), "man", 1)
    out = head_swap(lion, analyze(lion, la), pp, analyze(pp, pa), scale_k=1.15, keep_r=1.6)
    # rule: the sphinx is a monument: one sandstone material over the whole body, and the striped nemes headdress
    # (a cap over the head with two lappets down the sides of the face) is what makes it read as the sphinx
    from .imagine import SKINS
    sk = dict(SKINS["sand"], eyes="keep")
    out = apply_skin(out, sk, c or (215, 180, 120), la)
    st = analyze(lion, la)
    hc, hr = head_of(st)
    f = facing(st) or 1
    r = hr * 1.05
    cap_c = hc + np.array([-f * r * .15, r * .15, 0])

    def nemes(p):
        cap = S.ellipsoid(p, cap_c.astype(np.float32), np.array([r * 1.2, r * 1.15, r * 1.25], np.float32))
        cap = np.maximum(cap, -(f * (p[:, 0] - (hc[0] + f * r * .35))))   # open at the face
        q = _mirror_z(p)
        lap = S.rbox(q, np.array([hc[0] - f * r * .1, hc[1] - r * .9, r * .95], np.float32), np.array([r * .35, r * 1.0, r * .12], np.float32), r * .06)
        back = S.rbox(p, np.array([hc[0] - f * r * .7, hc[1] - r * .5, 0], np.float32), np.array([r * .4, r * .8, r * .8], np.float32), r * .2)
        return np.minimum(np.minimum(cap, lap), back)
    return out + [Part(nemes, (225, 185, 70), k=.0, spec=.5, rough=.35, pat=("bands", (40, 70, 150), 2.4))]


def r_dragon(c, inst=None):
    # rule: a western dragon = an upright dinosaur body + bat-like membrane wings + horns
    dn, da = _m("dinosaur", c or (70, 150, 62))
    st = analyze(dn, da)
    out = graft_onto(dn, da, [("horns", None, None)])
    root = back_point(union(dn), st, .1) - np.array([0, .04, 0])
    col = tuple(int(v) for v in dn[st["body"]].color)
    hgt = float(st["hi"][1] - st["lo"][1])
    return out + wings(root, .95 * hgt, "membrane", tuple(np.clip(np.asarray(col) * .6, 0, 255)),
                       tuple(np.clip(np.asarray(col) * 1.25 + 25, 0, 255)), tilt=1.1, sweep=.6, z0=.05, facing_=facing(st) or 1)


def r_fairy(c, inst=None):
    pp, pa = person(c or (235, 140, 190), "girl", 1)
    return pp + wings(np.array([0, .7, .07]), .42, "fairy", (205, 235, 250), tilt=.6, sweep=.35, z0=.02, facing_=0)


def r_angel(c, inst=None):
    pp, pa = person(c or (248, 248, 250), "woman", 1)
    halo = Part(lambda p: S.torus(p, np.array([0, 1.03, 0], np.float32), .06, .009), (255, 215, 90), spec=.6, rough=.2, emit=.7)
    return pp + [halo] + wings(np.array([0, .72, .07]), .6, "feather", (250, 250, 252), (220, 225, 240), tilt=.8, sweep=.3, z0=.02, facing_=0)


def r_faun(c, inst=None):
    pp, pa = person(c or (90, 140, 80), "man", 2)
    st = analyze(pp, pa)
    fur = (120, 85, 55)
    out = [clone(pt, color=fur, tex="fur") if (st["parts"][j]["c"][1] < .5 and st["parts"][j]["n"]) else pt for j, pt in enumerate(pp)]
    hc, hr = head_of(st)
    return out + curved_horns(hc + np.array([0, hr * .6, 0]), .13, .02, (215, 200, 165), f=0)


def r_manticore(c, inst=None):
    lion, la = _m("lion", c or (190, 110, 70))
    pp, pa = person(None, "man", 3)
    st = analyze(lion, la)
    out = head_swap(lion, st, pp, analyze(pp, pa), scale_k=1.2, keep_r=1.6)
    f = facing(st) or 1
    s = np.array([float(st["c"][0]) - f * .55, .6, 0])
    pts = [s, s + np.array([-.15 * f, .25, 0]), s + np.array([0, .5, 0]), s + np.array([.2 * f, .55, 0])]
    tail = Part(lambda p: chain(p, pts, [.04, .035, .028, .02]), (60, 40, 35), k=.03, spec=.5, rough=.3)
    from .models_animals import rcone
    tip = pts[-1] + np.array([.1 * f, -.1, 0])
    sting = Part(lambda p: rcone(p, pts[-1], tip, .035, .004), (30, 25, 25), spec=.6, rough=.2)
    return out + [tail, sting]


def r_jackalope(c, inst=None):
    rb, ra = _m("rabbit", c)
    return graft_onto(rb, ra, [("antlers", None, None)])


def r_cerberus(c, inst=None):
    dg, da = _m("dog", c or (45, 40, 40))
    return graft_onto(dg, da, [("heads", None, 3)])


def r_hydra(c, inst=None):
    lz, la = _m("komodo dragon", c or (60, 120, 90))
    return graft_onto(lz, la, [("heads", None, 5)])


def r_werewolf(c, inst=None):
    pp, pa = person((90, 80, 75), "man", 2)
    wolf, wa = _m("wolf", c)
    fur = apply_skin(pp, "fur", tuple(int(v) for v in wolf[analyze(wolf, wa)["body"]].color), pa)
    return head_swap(fur, analyze(pp, pa), wolf, analyze(wolf, wa), scale_k=1.3, keep_r=1.2)


def r_harpy(c, inst=None):
    eg, ea = _m("eagle", c)
    pp, pa = person(None, "woman", 1)
    return head_swap(eg, analyze(eg, ea), pp, analyze(pp, pa), scale_k=1.25, keep_r=1.7)


def r_phoenix(c, inst=None):
    # rule: phoenix = a raptor with spread wings and a long trailing tail, all made of fire
    eg, ea = _m("eagle")
    st = analyze(eg, ea)
    f = facing(st) or 1
    root = back_point(union(eg), st, .1)
    out = eg + wings(root, .8, "feather", (240, 120, 40), z0=.1, tilt=.9, sweep=.6, facing_=f)
    s0 = np.array([float(st["c"][0]) - f * .3, .35, 0])
    pts = [s0, s0 + np.array([-f * .3, -.05, 0]), s0 + np.array([-f * .6, .05, .05]), s0 + np.array([-f * .85, -.05, -.05])]
    out.append(Part(lambda p: chain(p, pts, [.06, .07, .06, .02]), (240, 120, 40), k=.04, spec=.1, rough=.8))
    return apply_skin(out, "fire", None, ea)


def r_kraken(c, inst=None):
    return _m("octopus", c or (150, 50, 60))[0]


def r_mercat(c, inst=None):
    cat, ca = _m("cat", c)
    st = analyze(cat, ca)
    top = clipped(cat, plane_region((0, .32, 0), (0, -1, 0)), keep="out")
    return top + fish_tail(np.array([float(st["c"][0]) - .05, .36, 0]), [(-.05, -.25, 0), (-.3, -.33, 0), (-.55, -.2, 0)], 1.0, .12,
                           (40, 165, 150), (70, 200, 180))


def r_seaserpent(c, inst=None):
    return _m("snake", c or (40, 120, 110))[0]


def r_naga(c, inst=None):
    up, hip = upper_body((200, 170, 60), "woman", 1, cut=.47)
    tc = c or (60, 140, 70)
    pts = [hip, hip + np.array([.0, -.3, 0]), hip + np.array([.2, -.45, .05]), hip + np.array([.45, -.43, -.05]),
           hip + np.array([.4, -.42, -.3]), hip + np.array([.1, -.44, -.3])]
    tail = Part(lambda p: chain(p, pts, [.1, .09, .075, .06, .045, .02]), tc, k=.03, spec=.5, rough=.3, pat=("scales", (0, 0, 0), 1.6))
    return up + [tail]


def r_chimera(c, inst=None):
    lion, la = _m("lion", c)
    out = graft_onto(lion, la, [("horns", None, None)])
    st = analyze(lion, la)
    f = facing(st) or 1
    s = np.array([float(st["c"][0]) - f * .55, .55, 0])
    pts = [s, s + np.array([-.15 * f, .1, 0]), s + np.array([-.25 * f, .3, 0]), s + np.array([-.15 * f, .42, 0])]
    snake = Part(lambda p: chain(p, pts, [.05, .045, .04, .045]), (70, 120, 60), k=.03, spec=.5, rough=.3, pat=("scales", (0, 0, 0), 1.6))
    return out + [snake]


def _r(build, base, **facts):
    facts.setdefault("animal", True)
    return dict(build=build, base=base, facts=facts)


RECIPES = {
    "griffin": _r(r_griffin, "lion", height=2.0, setting="mountains", default_color=None),
    "hippogriff": _r(r_hippogriff, "horse", height=2.2),
    "unicorn": _r(r_unicorn, "horse", height=1.9, default_color=(246, 244, 248)),
    "alicorn": _r(r_alicorn, "horse", height=2.2, default_color=(246, 244, 248)),
    "pegasus": _r(r_pegasus, "horse", height=2.2, default_color=(246, 244, 248)),
    "centaur": _r(r_centaur, "horse", height=2.4, default_color=None),
    "mermaid": _r(r_mermaid, "person", height=1.5, setting="beach", default_color=None),
    "minotaur": _r(r_minotaur, "person", height=2.4, default_color=None),
    "sphinx": _r(r_sphinx, "lion", height=6.0, setting="desert", animal=False, default_color=None),
    "dragon": _r(r_dragon, "dragon", height=3.0, default_color=(70, 150, 62)),
    "fairy": _r(r_fairy, "person", height=.6, default_color=None),
    "angel": _r(r_angel, "person", height=1.9, default_color=None),
    "faun": _r(r_faun, "person", height=1.7, setting="forest", default_color=None),
    "manticore": _r(r_manticore, "lion", height=1.6, default_color=None),
    "chimera": _r(r_chimera, "lion", height=1.6, default_color=None),
    "jackalope": _r(r_jackalope, "rabbit", height=.5, default_color=None),
    "cerberus": _r(r_cerberus, "dog", height=1.4, default_color=None),
    "werewolf": _r(r_werewolf, "person", height=2.0, default_color=None),
    "harpy": _r(r_harpy, "bird", height=1.4, default_color=None),
    "phoenix": _r(r_phoenix, "bird", height=1.2, flying=True, default_color=None),
    "kraken": _r(r_kraken, "octopus", height=6.0, setting="water", default_color=None),
    "mercat": _r(r_mercat, "cat", height=.5, setting="beach", default_color=None),
    "seaserpent": _r(r_seaserpent, "snake", height=2.0, setting="water", default_color=None),
    "naga": _r(r_naga, "person", height=1.8, default_color=None),
}
