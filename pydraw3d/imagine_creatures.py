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


# ---------------------------------------------------------------- recipes
def r_griffin(c, inst=None):
    lion, la = _m("lion", c or (205, 160, 90))
    eagle, ea = _m("bald eagle")
    st = analyze(lion, la)
    body = head_swap(lion, st, eagle, analyze(eagle, ea), scale_k=1.15, keep_r=1.5)
    fn = union(lion)
    root = back_point(fn, st, .45) - np.array([0, .03, 0])
    return body + wings(root, .75, "feather", (120, 82, 50), (235, 230, 220), tilt=1.05, sweep=.55, z0=.08)


def r_hippogriff(c, inst=None):
    horse, ha = _m("horse", c or (150, 110, 75))
    eagle, ea = _m("bald eagle")
    st = analyze(horse, ha)
    body = head_swap(horse, st, eagle, analyze(eagle, ea), scale_k=1.1, keep_r=1.5)
    root = back_point(union(horse), st, .35) - np.array([0, .03, 0])
    return body + wings(root, .7, "feather", (120, 82, 50), (235, 230, 220), z0=.08)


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
    out = apply_skin(out, "sand", c or (215, 180, 120), la)
    st = analyze(lion, la)
    hc, hr = head_of(st)
    f = facing(st) or 1
    r = hr * 1.05
    cap_c = hc + np.array([-f * r * .15, r * .15, 0])

    def nemes(p):
        cap = S.ellipsoid(p, cap_c.astype(np.float32), np.array([r * 1.0, r * .95, r * 1.08], np.float32))
        cap = np.maximum(cap, -(f * (p[:, 0] - (hc[0] + f * r * .35))))   # open at the face
        q = _mirror_z(p)
        lap = S.rbox(q, np.array([hc[0] - f * r * .1, hc[1] - r * .9, r * .95], np.float32), np.array([r * .35, r * 1.0, r * .12], np.float32), r * .06)
        back = S.rbox(p, np.array([hc[0] - f * r * .7, hc[1] - r * .5, 0], np.float32), np.array([r * .4, r * .8, r * .8], np.float32), r * .2)
        return np.minimum(np.minimum(cap, lap), back)
    return out + [Part(nemes, (225, 185, 70), k=.0, spec=.5, rough=.35, pat=("bands", (40, 70, 150), 2.4))]


def r_dragon(c, inst=None):
    lz, la = _m("komodo dragon", c or (70, 150, 62))
    st = analyze(lz, la)
    body = lz
    g = [("wings", "bat", None), ("horns", None, None)]
    out = graft_onto(body, la, [("horns", None, None)])
    root = back_point(union(lz), st, .2)
    col = tuple(int(v) for v in lz[st["body"]].color)
    hgt = float(st["hi"][1] - st["lo"][1])
    w = float(st["hi"][0] - st["lo"][0])
    return out + wings(root, max(.9 * hgt, .38 * w), "membrane", tuple(np.clip(np.asarray(col) * .7, 0, 255)),
                       tuple(np.clip(np.asarray(col) * 1.3 + 20, 0, 255)), tilt=1.0, sweep=.5, z0=.06, facing_=facing(st) or 1)


def r_fairy(c, inst=None):
    pp, pa = person(c or (235, 140, 190), "girl", 1)
    return pp + wings(np.array([0, .7, .05]), .42, "fairy", (205, 235, 250), tilt=.75, sweep=-1.35, z0=.03, facing_=1)


def r_angel(c, inst=None):
    pp, pa = person(c or (248, 248, 250), "woman", 1)
    halo = Part(lambda p: S.torus(p, np.array([0, 1.03, 0], np.float32), .06, .009), (255, 215, 90), spec=.6, rough=.2, emit=.7)
    return pp + [halo] + wings(np.array([0, .72, .05]), .55, "feather", (250, 250, 252), (230, 232, 240), tilt=.85, sweep=-1.3, z0=.03)


def r_faun(c, inst=None):
    pp, pa = person(c or (90, 140, 80), "man", 2)
    st = analyze(pp, pa)
    fur = (120, 85, 55)
    out = [clone(pt, color=fur, tex="fur") if (st["parts"][j]["c"][1] < .5 and st["parts"][j]["n"]) else pt for j, pt in enumerate(pp)]
    hc, hr = head_of(st)
    return out + curved_horns(hc + np.array([0, hr * .8, .0]), .08, .015, (200, 185, 150))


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
    return head_swap(fur, analyze(pp, pa), wolf, analyze(wolf, wa), scale_k=1.6, keep_r=1.5)


def r_harpy(c, inst=None):
    eg, ea = _m("eagle", c)
    pp, pa = person(None, "woman", 1)
    return head_swap(eg, analyze(eg, ea), pp, analyze(pp, pa), scale_k=1.0, keep_r=1.6)


def r_phoenix(c, inst=None):
    eg, ea = _m("eagle")
    st = analyze(eg, ea)
    return apply_skin(eg, "fire", None, ea)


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
    "hydra": _r(r_hydra, "dragon", height=3.0, default_color=None),
    "werewolf": _r(r_werewolf, "person", height=2.0, default_color=None),
    "harpy": _r(r_harpy, "bird", height=1.4, default_color=None),
    "phoenix": _r(r_phoenix, "bird", height=1.2, flying=True, default_color=None),
    "kraken": _r(r_kraken, "octopus", height=6.0, setting="water", default_color=None),
    "mercat": _r(r_mercat, "cat", height=.5, setting="beach", default_color=None),
    "seaserpent": _r(r_seaserpent, "snake", height=2.0, setting="water", default_color=None),
    "naga": _r(r_naga, "person", height=1.8, default_color=None),
}
