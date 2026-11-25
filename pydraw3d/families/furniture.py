"""Furniture: one parametric generator for seats, tables, beds, storage and hammocks.

kind = seat    : seat w/d/h, back (none / slats / solid / spindles / tall / tufted), arms, legs (four / pedestal /
                 swivel star base / solid plinth / rockers / sled), upholstery + cushions, n seats (bench / sofa)
kind = table   : top w/d/h, round or rectangular, glass top, legs (four / pedestal / trestle / panel), drawer pedestal
                 (desk), lower shelf
kind = bed     : length w, width d, mattress, blanket, pillows, headboard / footboard, four posts, canopy, crib bars
kind = storage : w/h/d box with doors, drawers, open shelves with books, glass doors, short legs, crown, chest lid
kind = hammock : two posts + a sagging sling
All geometry is in metres; the model is scaled to height 1 and turned a little toward the camera.
"""
import math
import numpy as np
from . import family, taxon as _taxon
from ..models import Part, V, darker
from .. import sdf as S

MATS = {   # material -> (colour, tex, spec, rough)
    "wood": ((150, 98, 58), "wood", .45, .3),
    "darkwood": ((95, 60, 38), "wood", .5, .28),
    "pale": ((205, 170, 120), "wood", .4, .35),
    "metal": ((175, 180, 188), None, .85, .2),
    "black": ((40, 40, 44), None, .6, .25),
    "fabric": ((90, 120, 155), "plaster", .08, .9),
    "leather": ((110, 60, 35), None, .45, .35),
    "glass": ((175, 210, 225), None, .95, .05),
    "plastic": ((235, 235, 232), None, .5, .25),
    "wicker": ((200, 160, 100), "bark", .1, .85),
    "gold": ((222, 180, 70), None, .9, .15),
    "stone": ((190, 185, 175), "stone", .2, .7),
}
BOOKS = [(170, 50, 45), (50, 90, 150), (60, 130, 80), (220, 180, 70), (120, 60, 120), (230, 225, 210)]


def _m(name):
    return MATS.get(name, MATS["wood"])


def _wrap(parts, H, turn):
    out = []
    for fn, col, kw in parts:
        def f(p, fn=fn):
            return fn(S.rot_y(p, turn) * H) / H
        out.append(Part(f, col, **kw))
    return out


def _legs4(p, a, b, h, r, y0=0.0, round_=False, splay=0.0):
    """four legs at (+-a, +-b) from y0 up to h (repeated-domain: one evaluation for all four)"""
    q = np.stack([np.abs(p[:, 0]) - a, p[:, 1], np.abs(p[:, 2]) - b], -1)
    if splay:
        q[:, 0] += splay * (1 - (p[:, 1] - y0) / max(h - y0, 1e-3))
        q[:, 2] += splay * (1 - (p[:, 1] - y0) / max(h - y0, 1e-3))
    if round_:
        return S.cylinder(q, V(0, (h + y0) / 2, 0), r, (h - y0) / 2, r * .3) * (.8 if splay else 1)
    return S.rbox(q, V(0, (h + y0) / 2, 0), (r, (h - y0) / 2, r), r * .3) * (.8 if splay else 1)


def _rows(v, v0, ch, n):
    iv = np.clip(np.floor((v - v0) / ch), 0, n - 1)
    return v - (v0 + (iv + .5) * ch), iv


# ---------------------------------------------------------------- seat
def _seat(P, col):
    fm = _m(P.material)
    up = P.upholstered
    fab = _m(P.fabric)
    frame_c = col if (col and not up) else fm[0]
    fabric_c = col if (col and up) else (tuple(P.fabric_col) if P.fabric_col else fab[0])
    fkw = dict(spec=fm[2], rough=fm[3], tex=fm[1])
    ukw = dict(spec=fab[2], rough=fab[3], tex=fab[1])
    n = max(1, int(P.seats))
    w = P.seat_w * n
    a, b = w / 2, P.seat_d / 2
    sh = P.seat_h
    bh = P.back_h
    arm = P.arms
    parts = []
    lg = P.legs
    lr = P.leg_r
    st = .05 if not up else .12        # seat thickness
    sy = sh - st                       # underside of the seat
    top = sh + bh if bh else sh
    # ---- base / legs
    if up and lg == "solid":
        def base(p):
            dd = S.rbox(p, V(0, sy / 2 + .04, 0), (a + (.12 if arm else 0), sy / 2, b), .05)
            return dd
        parts.append((base, fabric_c, ukw))
        parts.append((lambda p: _legs4(p, a + (.06 if arm else -.05), b - .06, .06, .025, 0, True), _m("darkwood")[0], dict(spec=.5, rough=.3)))
    elif lg == "pedestal" or lg == "swivel":
        def ped(p):
            dd = S.cylinder(p, V(0, sy / 2, 0), .03, sy / 2)
            if lg == "swivel":   # rule: an office chair stands on a five-arm star with casters
                th = np.arctan2(p[:, 2], p[:, 0])
                cell = 2 * math.pi / 5
                thc = np.round(th / cell) * cell
                u = np.cos(thc) * p[:, 0] + np.sin(thc) * p[:, 2]
                v = -np.sin(thc) * p[:, 0] + np.cos(thc) * p[:, 2]
                q = np.stack([u, p[:, 1], v], -1)
                dd = np.minimum(dd, S.rbox(q, V(.16, .06, 0), (.16, .02, .022), .01))
                dd = np.minimum(dd, S.sphere(q, V(.3, .03, 0), .03))
            else:
                dd = np.minimum(dd, S.cylinder(p, V(0, .02, 0), max(a, b) * .8, .02, .01))
            return dd
        parts.append((ped, (50, 50, 55) if lg == "swivel" else frame_c, dict(spec=.7, rough=.25)))
    elif lg == "rockers":
        def rock(p):
            dd = _legs4(p, a - .04, b - .04, sy, lr, .06)
            # curved runners along z under each side
            R = 1.2
            for sx in (-1, 1):
                q = p - V(sx * (a - .04), R + .02, 0)
                ring = np.abs(np.sqrt(q[:, 1] ** 2 + q[:, 2] ** 2) - R) - .025
                dd = np.minimum(dd, np.maximum(np.maximum(ring, np.abs(q[:, 0]) - .02), np.abs(p[:, 2]) - b * 1.5))
            return dd
        parts.append((rock, frame_c, fkw))
    elif lg == "sled":
        def sled(p):
            dd = None
            for sx in (-1, 1):
                q = p - V(sx * (a - .03), 0, 0)
                frame = np.maximum(S.rbox(q, V(0, sy / 2, 0), (.015, sy / 2, b), .01), -S.rbox(q, V(0, sy / 2, 0), (.1, sy / 2 - .03, b - .03)))
                dd = frame if dd is None else np.minimum(dd, frame)
            return dd
        parts.append((sled, frame_c, fkw))
    else:
        nl = max(2, n + 1) if n > 1 else 2

        def legs(p):
            if n > 1:
                sp = 2 * (a - .05) / (nl - 1)
                cx = -(a - .05) + np.clip(np.round((p[:, 0] + a - .05) / sp), 0, nl - 1) * sp
                q = np.stack([p[:, 0] - cx, p[:, 1], np.abs(p[:, 2]) - (b - .05)], -1)
                return S.rbox(q, V(0, sy / 2, 0), (lr, sy / 2, lr), lr * .3)
            dd = _legs4(p, a - .04, b - .04, sy, lr, 0, P.round_legs, P.splay)
            if P.stretchers:
                dd = np.minimum(dd, S.rbox(p, V(0, sy * .3, 0), (a - .04, .012, b - .04)) if False else
                                np.maximum(S.rbox(p, V(0, sy * .3, 0), (a - .03, .012, b - .03)), -S.rbox(p, V(0, sy * .3, 0), (a - .06, .1, b - .06))))
            return dd
        parts.append((legs, frame_c if not (up and P.material == "fabric") else _m("darkwood")[0], fkw))
    # ---- seat
    if up:
        if P.cushions:
            nc = int(P.cushions)

            def cush(p):
                cw = (2 * a) / nc
                cx = -a + (np.clip(np.floor((p[:, 0] + a) / cw), 0, nc - 1) + .5) * cw
                q = np.stack([p[:, 0] - cx, p[:, 1], p[:, 2]], -1)
                return S.rbox(q, V(0, sh - st / 2, -.03), (cw / 2 - .01, st / 2 + .02, b - .02), .05)
            parts.append((cush, _lighter(fabric_c, .06), ukw))
        else:
            parts.append((lambda p: S.rbox(p, V(0, sh - st / 2, 0), (a, st / 2, b), .04), fabric_c, ukw))
    else:
        parts.append((lambda p: S.rbox(p, V(0, sh - st / 2, 0), (a, st / 2, b), .015), frame_c, fkw))
        if P.pad:
            parts.append((lambda p: S.rbox(p, V(0, sh + .01, -.01), (a - .03, .02, b - .04), .02), tuple(P.fabric_col) if P.fabric_col else darker(frame_c, .6),
                          dict(spec=.1, rough=.85)))
    # ---- back
    if bh > 0:
        bs = P.back_style
        bz = b - (.05 if up else .02)
        bt = .1 if up or bs in ("solid", "tall", "tufted") else .025
        tilt = P.back_tilt

        def back(p):
            q = p.copy()
            q[:, 2] = p[:, 2] - (p[:, 1] - sh) * tilt
            if bs in ("solid", "tall", "tufted") or up:
                dd = S.rbox(q, V(0, sh + bh / 2, bz), (a, bh / 2, bt / 2 + .01), .04 if up else .015)
                if bs == "tall":   # throne / wingback: shaped crest
                    dd = np.minimum(dd, S.cylinder(q[:, [0, 2, 1]], V(0, bz, sh + bh), a * .6, bt / 2, .02))
                if bs == "tufted":
                    dd = dd + .006 * (np.cos(q[:, 0] * 40) * np.cos(q[:, 1] * 40) > .7)
                return dd
            # posts + slats / spindles
            dd = S.rbox(np.stack([np.abs(q[:, 0]) - (a - .025), q[:, 1], q[:, 2]], -1), V(0, sh + bh / 2, bz), (.022, bh / 2, .022), .008)
            dd = np.minimum(dd, S.rbox(q, V(0, sh + bh - .05, bz), (a, .05, .022), .015))
            if bs == "spindles":
                sp = .07
                u = np.mod(q[:, 0] + sp / 2, sp) - sp / 2
                sd = np.maximum(S.length(np.stack([u, q[:, 2] - bz], -1)) - .012, np.abs(q[:, 1] - (sh + bh / 2 - .03)) - bh / 2 + .05)
                dd = np.minimum(dd, np.maximum(sd, np.abs(q[:, 0]) - a + .03))
            else:
                dd = np.minimum(dd, S.rbox(q, V(0, sh + bh * .45, bz), (a, .03, .015), .01))
            return dd
        parts.append((back, fabric_c if up else frame_c, ukw if up else fkw))
        if up and P.cushions and int(P.cushions) > 1:
            nc = int(P.cushions)

            def bcush(p):
                cw = (2 * a) / nc
                cx = -a + (np.clip(np.floor((p[:, 0] + a) / cw), 0, nc - 1) + .5) * cw
                q = np.stack([p[:, 0] - cx, p[:, 1], p[:, 2]], -1)
                return S.rbox(q, V(0, sh + bh * .42, bz - bt / 2 - .07), (cw / 2 - .02, bh * .36, .07), .06)
            parts.append((bcush, _lighter(fabric_c, .1), ukw))
    # ---- arms
    if arm:
        ah = P.arm_h
        if up:
            def arms(p):
                q = np.stack([np.abs(p[:, 0]) - (a + .06), p[:, 1], p[:, 2]], -1)
                dd = S.rbox(q, V(0, (sh + ah) / 2 + .02, 0), (.08, (sh + ah) / 2 - .02, b), .05)
                return S.smin(dd, S.cylinder(q[:, [0, 2, 1]], V(0, 0, sh + ah - .02), .09, b, .04), .03)
            parts.append((arms, fabric_c, ukw))
        else:
            def arms(p):
                q = np.stack([np.abs(p[:, 0]) - (a - .02), p[:, 1], p[:, 2]], -1)
                dd = S.rbox(q, V(0, sh + ah, .0), (.03, .02, b), .01)
                return np.minimum(dd, S.rbox(q, V(0, sh + ah / 2, -b + .04), (.02, ah / 2, .02), .008))
            parts.append((arms, frame_c, fkw))
    ex = a + (.16 if arm and up else .05)
    return parts, top + (.08 if P.back_style == "tall" else 0), ex, b + .05


def _lighter(c, k):
    return tuple(min(255, v + (255 - v) * k) for v in c)


# ---------------------------------------------------------------- table
def _table(P, col):
    fm = _m(P.material)
    c = col or fm[0]
    fkw = dict(spec=fm[2], rough=fm[3], tex=fm[1])
    a, b, h, t = P.top_w / 2, P.top_d / 2, P.top_h, P.top_t
    parts = []
    glass = P.top_mat == "glass"
    if P.round_top:
        top = lambda p: S.cylinder(p, V(0, h - t / 2, 0), a, t / 2, .01)
    else:
        top = lambda p: S.rbox(p, V(0, h - t / 2, 0), (a, t / 2, b), .012)
    tm = _m(P.top_mat) if P.top_mat else fm
    parts.append((top, tm[0] if (P.top_mat and not (col and not glass)) else c, dict(spec=tm[2], rough=tm[3], tex=tm[1])))
    lg = P.legs
    lc = c if not glass else _m("metal")[0]
    y1 = h - t
    if lg == "pedestal":
        parts.append((lambda p: np.minimum(S.lathe(p, [(.06, 0), (.05, y1)]), S.cylinder(p, V(0, .025, 0), min(a, b) * .55, .025, .01)), lc, fkw))
    elif lg == "trestle":
        def tr(p):
            q = np.stack([np.abs(p[:, 0]) - (a - .15), p[:, 1], p[:, 2]], -1)
            dd = S.rbox(q, V(0, y1 / 2, 0), (.04, y1 / 2, .05), .01)
            dd = np.minimum(dd, S.rbox(q, V(0, .03, 0), (.05, .03, b - .05), .01))
            return np.minimum(dd, S.rbox(p, V(0, y1 * .45, 0), (a - .15, .03, .025), .01))
        parts.append((tr, lc, fkw))
    elif lg == "panel":
        parts.append((lambda p: S.rbox(np.stack([np.abs(p[:, 0]) - (a - .03), p[:, 1], p[:, 2]], -1), V(0, y1 / 2, 0), (.025, y1 / 2, b - .03), .01), lc, fkw))
    else:
        lr = P.leg_r
        parts.append((lambda p: _legs4(p, a - .06, b - .06, y1, lr, 0, P.round_legs, P.splay), lc, fkw))
        if P.apron:
            parts.append((lambda p: np.maximum(S.rbox(p, V(0, y1 - .05, 0), (a - .05, .05, b - .05), .01),
                                               -S.rbox(p, V(0, y1 - .05, 0), (a - .08, .1, b - .08))), lc, fkw))
    if P.drawers:
        # rule: a desk has a pedestal of drawers on one side (the viewer sees its drawer fronts)
        pw = min(.22, a * .35)

        def ped(p):
            return S.rbox(p, V(a - pw - .02, y1 / 2, 0), (pw, y1 / 2, b - .04), .01)
        parts.append((ped, c, fkw))

        def fronts(p):
            v, _ = _rows(p[:, 1], .02, (y1 - .04) / 3, 3)
            dd = np.maximum(S.rbox(p, V(a - pw - .02, y1 / 2, -b + .03), (pw - .02, y1 / 2 - .02, .02)), np.abs(v) - (y1 / 6 - .02))
            return dd
        parts.append((fronts, darker(c, .85), fkw))

        def knobs(p):
            v, _ = _rows(p[:, 1], .02, (y1 - .04) / 3, 3)
            return S.length(np.stack([p[:, 0] - (a - pw - .02), v, p[:, 2] + b - .01], -1)) - .018
        parts.append((knobs, (200, 185, 120), dict(spec=.9, rough=.15)))
    if P.shelf:
        parts.append((lambda p: S.rbox(p, V(0, h * .25, 0), (a - .07, .015, b - .07), .005), c, fkw))
    return parts, h, a + .02, b + .02


# ---------------------------------------------------------------- bed
def _bed(P, col):
    fm = _m(P.material)
    wood = fm[0]
    fkw = dict(spec=fm[2], rough=fm[3], tex=fm[1])
    blanket = col or tuple(P.blanket)
    L, Wd = P.w / 2, P.d / 2
    mh = P.mattress_h
    parts = []
    hb, fb = P.headboard, P.footboard
    rail = .3
    parts.append((lambda p: S.rbox(p, V(0, rail, 0), (L, .08, Wd), .02), wood, fkw))
    parts.append((lambda p: _legs4(p, L - .04, Wd - .04, rail, .035), wood, fkw))
    if hb:
        parts.append((lambda p: S.rbox(p, V(-L, hb / 2, 0), (.04, hb / 2, Wd + .02), .03), wood, fkw))
    if fb:
        parts.append((lambda p: S.rbox(p, V(L, fb / 2, 0), (.04, fb / 2, Wd + .02), .03), wood, fkw))
    top = max(hb, fb, rail + mh + .2)
    if P.posts:
        ph = P.posts
        parts.append((lambda p: _legs4(p, L, Wd, ph, .035, 0, True), wood, fkw))
        top = max(top, ph)
        if P.canopy:
            cc = tuple(P.canopy_col)
            parts.append((lambda p: np.maximum(S.rbox(p, V(0, ph - .1, 0), (L + .05, .12, Wd + .05), .03),
                                               -S.rbox(p, V(0, ph - .2, 0), (L, .1, Wd))), cc, dict(rough=.9, tex="plaster")))
    if P.bars:   # crib / cot: slatted sides
        bh_ = P.bars

        def bars(p):
            sp = .08
            u = np.mod(p[:, 0] + sp / 2, sp) - sp / 2
            q = np.stack([u, p[:, 1], np.abs(p[:, 2]) - Wd], -1)
            dd = np.maximum(S.cylinder(q, V(0, (rail + bh_) / 2, 0), .012, (bh_ - rail) / 2), np.abs(p[:, 0]) - L)
            dd = np.minimum(dd, S.rbox(np.stack([p[:, 0], p[:, 1], np.abs(p[:, 2]) - Wd], -1), V(0, bh_, 0), (L, .025, .025), .01))
            ue = np.mod(p[:, 2] + sp / 2, sp) - sp / 2
            q2 = np.stack([np.abs(p[:, 0]) - L, p[:, 1], ue], -1)
            dd = np.minimum(dd, np.maximum(S.cylinder(q2, V(0, (rail + bh_) / 2, 0), .012, (bh_ - rail) / 2), np.abs(p[:, 2]) - Wd))
            dd = np.minimum(dd, S.rbox(np.stack([np.abs(p[:, 0]) - L, p[:, 1], p[:, 2]], -1), V(0, bh_, 0), (.025, .025, Wd), .01))
            return dd
        parts.append((bars, wood, fkw))
        top = max(top, bh_ + .03)
    my = rail + .08 + mh / 2
    parts.append((lambda p: S.rbox(p, V(0, my, 0), (L - .05, mh / 2, Wd - .03), .05), (245, 243, 236), dict(rough=.8)))
    ply = rail + .08 + mh
    if P.blanket_on:
        def cover(p):
            dd = S.rbox(p, V(L * .15, ply - .05, 0), (L * .85 - .04, .07, Wd + .01), .05)
            return dd + .01 * np.sin(p[:, 0] * 14) * (np.abs(p[:, 2]) > Wd * .6)
        parts.append((lambda p: cover(p) * .85, blanket, dict(spec=.08, rough=.9, tex="plaster")))
    npl = int(P.pillows)
    if npl:
        pz = [0.0] if npl == 1 else [-Wd * .45, Wd * .45]
        pw = Wd / npl * .85
        parts.append((lambda p: np.minimum.reduce([S.ellipsoid(p, V(-L + .25, ply + .06, z), V(.16, .08, pw)) for z in pz]),
                      (250, 250, 246), dict(rough=.8)))
    return parts, top, L + .05, Wd + .05


# ---------------------------------------------------------------- storage
def _storage(P, col):
    fm = _m(P.material)
    c = col or fm[0]
    fkw = dict(spec=fm[2], rough=fm[3], tex=fm[1])
    a, h, b = P.w / 2, P.h, P.d / 2
    lh = P.leg_h
    parts = []
    y0, y1 = lh, h
    fz = -b
    if P.chest:
        def box(p):
            dd = S.rbox(p, V(0, h * .38 + lh / 2, 0), (a, h * .38 - lh / 2, b), .02)
            lid = S.cylinder(p[:, [1, 0, 2]], V(h * .74, 0, 0), b, a, .02) if P.chest == 2 else S.rbox(p, V(0, h * .82, 0), (a + .01, h * .08, b + .01), .02)
            return np.minimum(dd, np.maximum(lid, h * .74 - p[:, 1] - .01))
        parts.append((box, c, fkw))

        def bands(p):
            q = np.stack([np.abs(p[:, 0]) - a * .6, p[:, 1], p[:, 2]], -1)
            dd = S.rbox(q, V(0, h * .5, 0), (.03, h * .5, b + .012), .005)
            if P.chest == 2:
                dd = np.maximum(dd, S.cylinder(p[:, [1, 0, 2]], V(h * .74, 0, 0), b + .012, a + 1) * (p[:, 1] > h * .74) +
                                (p[:, 1] <= h * .74) * (-1))
            return np.maximum(dd, p[:, 1] - (h * .74 + b + .02) if P.chest == 2 else p[:, 1] - h * .91)
        parts.append((bands, (60, 55, 50), dict(spec=.8, rough=.3)))
        parts.append((lambda p: S.rbox(p, V(0, h * .72, -b - .01), (.05, .06, .02), .01), (210, 180, 80), dict(spec=.9, rough=.15)))
        return parts, h * .74 + (b if P.chest == 2 else h * .17), a + .02, b + .02

    def carcass(p):
        dd = S.rbox(p, V(0, (y0 + y1) / 2, 0), (a, (y1 - y0) / 2, b), .015)
        if P.shelves:   # open front: hollow the box, keep the shelf boards
            ns = int(P.shelves)
            ch = (y1 - y0 - .06) / ns
            v, _ = _rows(p[:, 1], y0 + .03, ch, ns)
            hole = np.maximum(S.rbox(p, V(0, (y0 + y1) / 2, -.03), (a - .03, (y1 - y0) / 2 - .03, b)), -(np.abs(v + ch / 2) - .015))
            dd = np.maximum(dd, -hole)
        return dd
    parts.append((carcass, c, fkw))
    if P.crown:
        parts.append((lambda p: S.rbox(p, V(0, h + .02, 0), (a + .03, .03, b + .03), .01), darker(c, .9), fkw))
    if lh > 0:
        parts.append((lambda p: _legs4(p, a - .05, b - .05, lh + .01, .025, 0, True), darker(c, .8), fkw))
    if P.shelves:
        ns = int(P.shelves)
        ch = (y1 - y0 - .06) / ns
        if P.books:
            def books(p):
                v, iv = _rows(p[:, 1], y0 + .03, ch, ns)
                bw = .035
                u = np.mod(p[:, 0] + iv * .013, bw) - bw / 2
                ht = ch * (.62 + .2 * np.sin(np.floor((p[:, 0] + iv * .013) / bw) * 2.7 + iv))
                q = np.stack([u, v + ch / 2 - .015 - ht / 2, p[:, 2] + .02], -1)
                dd = S.rbox(q, V(0, 0, 0), (bw / 2 - .004, 1, b - .06), .004)
                dd = np.maximum(dd, np.abs(q[:, 1]) - ht / 2)
                return np.maximum(dd, np.abs(p[:, 0]) - (a - .06))
            parts.append((books, BOOKS[0], dict(spec=.2, rough=.6, pat=("checker", BOOKS[1], 3.0))))
        return parts, h + (.05 if P.crown else 0), a + .03, b + .03
    nd, ndr = int(P.doors), int(P.drawers)
    dr_h = (y1 - y0) * (P.drawer_frac if nd else 1.0) if ndr else 0
    door_y0 = y0 + dr_h
    if ndr:
        dh = (dr_h - .02) / ndr

        def drawers(p):
            v, _ = _rows(p[:, 1], y0 + .01, dh, ndr)
            ncol = int(P.drawer_cols)
            cw = 2 * (a - .02) / ncol
            u = p[:, 0] + a - .02
            ul = u - (np.clip(np.floor(u / cw), 0, ncol - 1) + .5) * cw
            return np.maximum(S.length(np.maximum(np.stack([np.abs(ul) - (cw / 2 - .015), np.abs(v) - (dh / 2 - .012)], -1), 0)) +
                              np.minimum(np.maximum(np.abs(ul) - (cw / 2 - .015), np.abs(v) - (dh / 2 - .012)), 0),
                              np.abs(p[:, 2] - fz) - .012)
        parts.append((drawers, _lighter(c, .08), fkw))

        def knobs(p):
            v, _ = _rows(p[:, 1], y0 + .01, dh, ndr)
            ncol = int(P.drawer_cols)
            cw = 2 * (a - .02) / ncol
            u = p[:, 0] + a - .02
            ul = u - (np.clip(np.floor(u / cw), 0, ncol - 1) + .5) * cw
            return S.length(np.stack([ul, v, p[:, 2] - fz + .02], -1)) - .02
        parts.append((knobs, (205, 185, 120), dict(spec=.9, rough=.15)))
    if nd:
        dh2 = y1 - door_y0

        def doors(p):
            cw = 2 * (a - .02) / nd
            u = p[:, 0] + a - .02
            ul = u - (np.clip(np.floor(u / cw), 0, nd - 1) + .5) * cw
            v = p[:, 1] - (door_y0 + dh2 / 2)
            r2 = np.maximum(np.abs(ul) - (cw / 2 - .015), np.abs(v) - (dh2 / 2 - .02))
            return np.maximum(r2, np.abs(p[:, 2] - fz) - .012)
        dkw = dict(spec=.95, rough=.06) if P.glass else fkw
        parts.append((doors, (170, 205, 220) if P.glass else _lighter(c, .06), dkw))

        def handles(p):
            cw = 2 * (a - .02) / nd
            u = p[:, 0] + a - .02
            idx = np.clip(np.floor(u / cw), 0, nd - 1)
            ul = u - (idx + .5) * cw
            side = np.where(np.mod(idx, 2) == 0, 1, -1) if nd > 1 else 1
            hx = ul - side * (cw / 2 - .06)
            return S.rbox(np.stack([hx, p[:, 1] - (door_y0 + dh2 * .5), p[:, 2] - fz + .025], -1), V(0, 0, 0), (.012, .06, .012), .008)
        parts.append((handles, (205, 185, 120), dict(spec=.9, rough=.15)))
    return parts, h + (.05 if P.crown else 0), a + .03, b + .03


def _hammock(P, col):
    c = col or (220, 90, 60)
    L = P.w / 2
    wood = _m("wood")
    parts = [(lambda p: np.minimum(S.cylinder(p, V(-L, .8, 0), .06, .8), S.cylinder(p, V(L, .8, 0), .06, .8)), wood[0], dict(tex="wood", rough=.6))]

    def sling(p):
        x = p[:, 0]
        yc = .55 + .55 * (x / (L - .1)) ** 2
        q = np.stack([(p[:, 1] - yc) * .8, p[:, 2]], -1)
        shell = np.abs(S.length(np.stack([q[:, 0] - .25, q[:, 1]], -1)) - .3) - .015
        dd = np.maximum(shell, q[:, 0] - .2)
        return np.maximum(dd * .7, np.abs(x) - (L - .1))
    parts.append((sling, c, dict(rough=.9, tex="plaster", pat=("bands", (240, 230, 200), .9))))
    return parts, 1.6, L + .1, .5


def _build(P, col):
    return dict(seat=_seat, table=_table, bed=_bed, storage=_storage, hammock=_hammock)[P.kind](P, col)


def _aspect(P):
    _, H, ex, ez = _build(P, None)
    t = P.turn
    return 2 * (ex * abs(math.cos(t)) + ez * abs(math.sin(t))) / H


@family("furniture", aspect=_aspect, kind="seat", material="wood", turn=.55,
        # seat
        seat_w=.46, seat_d=.46, seat_h=.46, back_h=.45, back_style="slats", back_tilt=.08, arms=0, arm_h=.22,
        legs="four", leg_r=.022, round_legs=0, splay=0.0, stretchers=1, upholstered=0, fabric="fabric", fabric_col=None,
        cushions=0, seats=1, pad=1,
        # table
        top_w=1.2, top_d=.8, top_h=.75, top_t=.04, top_mat=None, round_top=0, apron=1, drawers=0, shelf=0,
        # bed
        w=2.0, d=1.4, mattress_h=.2, headboard=1.0, footboard=.5, posts=0, canopy=0, canopy_col=(240, 236, 228), bars=0,
        blanket=(80, 125, 190), blanket_on=1, pillows=2,
        # storage
        h=1.0, doors=0, drawer_cols=1, drawer_frac=.3, shelves=0, books=0, glass=0, leg_h=.08, crown=1, chest=0)
def f_furniture(P, col, inst=None):
    parts, H, ex, ez = _build(P, col)
    return _wrap(parts, H, P.turn)


# ================================================================= taxonomy
def taxon(*keys, **kw):
    """rule: the default colour (a fact the pixel renderer also uses) follows the material / upholstery fabric, so a
    taxon that changes material also changes the colour its children inherit"""
    if "color" not in kw:
        if kw.get("fabric_col"):
            kw["color"] = kw["fabric_col"]
        elif kw.get("material") and kw.get("upholstered", 0) == 0:
            kw["color"] = _m(kw["material"])[0]
    _taxon(*keys, **kw)


# rule: furniture lives in a room; an unknown piece of furniture is a plain wooden cabinet
taxon("furniture.n.01", "furnishing.n.02", family="furniture", kind="storage", setting="room", height=.9, w=.9, h=.9, d=.45, doors=2,
      material="wood")
# ---- seats
taxon("seat.n.03", family="furniture", kind="seat", height=.9, setting="room")
taxon("chair.n.01", kind="seat", height=.92)
taxon("straight_chair.n.01", "side_chair.n.01", back_style="spindles")
taxon("armchair.n.01", "easy_chair.n.01", "club_chair.n.01", "wing_chair.n.01", "armchair", upholstered=1, arms=1, legs="solid",
      seat_w=.62, seat_d=.7, seat_h=.42, back_h=.5, back_style="solid", back_tilt=.15, cushions=1, height=.95, color=None,
      fabric_col=(150, 70, 55), turn=.6)
taxon("wing_chair.n.01", back_style="tall", back_h=.62)
taxon("rocking_chair.n.01", "rocker.n.02", legs="rockers", back_h=.6, back_style="spindles", arms=1, arm_h=.2, height=1.05)
taxon("swivel_chair.n.01", "office_chair", "desk chair", legs="swivel", upholstered=1, fabric_col=(45, 45, 50), back_h=.55,
      back_style="solid", arms=0, height=1.0, seat_d=.5, seat_w=.5)
taxon("chair_of_state.n.01", "throne.n.01", "throne", upholstered=1, fabric_col=(150, 30, 40), material="gold", legs="solid",
      back_style="tall", back_h=1.0, arms=1, arm_h=.3, seat_w=.7, seat_d=.65, height=1.7, cushions=1)
taxon("folding_chair.n.01", material="metal", legs="sled", back_style="slats", pad=0)
taxon("highchair.n.01", "high_chair", seat_h=.75, seat_w=.45, seat_d=.42, splay=.04, leg_r=.025, back_h=.4, back_style="solid", arms=1, material="pale", height=1.1)
taxon("lawn_chair.n.01", "deck_chair.n.01", "beach chair", material="pale", back_tilt=.45, seat_h=.3, back_h=.6, arms=1, pad=0,
      fabric_col=(60, 130, 180))
taxon("stool.n.01", "stool", back_h=0, arms=0, seat_w=.36, seat_d=.36, seat_h=.65, round_legs=1, splay=.05, pad=0, height=.65)
taxon("music_stool.n.01", "piano stool", seat_h=.5, upholstered=0, pad=1, fabric_col=(30, 30, 32), material="darkwood")
taxon("bar_stool", "barstool", seat_h=.78, material="metal", pad=1, fabric_col=(150, 40, 40), height=.8)
taxon("footstool.n.01", "ottoman.n.03", "hassock.n.01", "pouf", back_h=0, upholstered=1, legs="solid", seat_w=.5, seat_d=.5,
      seat_h=.4, height=.4, setting="room")
taxon("bench.n.01", "bench", "park_bench.n.01", "pew.n.01", seats=3, seat_w=.5, seat_d=.45, seat_h=.45, back_h=0, pad=0, height=.45,
      material="wood", setting="field")
taxon("park_bench.n.01", "park bench", back_h=.4, back_style="slats", arms=1, legs="sled", height=.85)
taxon("pew.n.01", "settle.n.01", back_h=.5, back_style="solid", setting="room", height=.95, seats=4, material="darkwood")
taxon("sofa.n.01", "sofa", "couch", "settee.n.01", "loveseat.n.01", "divan.n.01", "chesterfield.n.01", "sectional.n.01",
      upholstered=1, arms=1, legs="solid", seats=3, cushions=3, seat_w=.62, seat_d=.85, seat_h=.43, back_h=.45, back_style="solid",
      back_tilt=.12, height=.88, fabric_col=(90, 120, 155), turn=.35)
taxon("loveseat.n.01", "settee.n.01", seats=2, cushions=2)
taxon("chesterfield.n.01", back_style="tufted", fabric="leather", fabric_col=(110, 60, 35))
taxon("chaise_longue.n.01", "daybed.n.01", upholstered=1, seats=1, seat_w=.7, seat_d=1.7, back_h=.4, legs="four", cushions=0, height=.8)
# ---- tables
taxon("table.n.02", "table.n.03", family="furniture", kind="table", height=.75, setting="room", on_top=1.0)
taxon("desk.n.01", "secretary.n.02", drawers=1, top_w=1.4, top_d=.7, setting="room")
taxon("writing_desk.n.01", "writing desk", drawers=1, top_w=1.1)
taxon("worktable.n.01", "workbench.n.01", "workbench", top_w=1.8, top_d=.75, top_h=.9, top_t=.07, material="pale", shelf=1,
      leg_r=.04, apron=0, height=.9)
taxon("coffee_table.n.01", "cocktail_table.n.01", top_w=1.1, top_d=.6, top_h=.42, shelf=1, height=.42)
taxon("console_table.n.01", "console table", top_w=1.2, top_d=.35, top_h=.8, round_legs=1)
taxon("card_table.n.01", "kitchen_table.n.01", "breakfast_table.n.01", top_w=1.0, top_d=.9)
taxon("breakfast_table.n.01", round_top=1, legs="pedestal", top_w=1.0)
taxon("dressing_table.n.01", "dressing table", "vanity", drawers=1, top_w=1.1, top_d=.5)
taxon("operating_table.n.01", "operating table", material="metal", top_mat="metal", top_h=.9, apron=0)
taxon("glass table", "glass_table", top_mat="glass", material="metal", round_legs=1, apron=0)
taxon("picnic_table", "picnic table", legs="trestle", top_w=1.8, material="pale", setting="field")
taxon("nightstand.n.01", "night table", "bedside table", kind="storage", w=.45, h=.6, d=.4, drawers=2, doors=0, height=.6)
taxon("drafting_table.n.01", "drafting_board.n.01", "drawing table", family="furniture", kind="table", setting="room", top_w=1.2, top_d=.9, top_h=.95, material="pale")
# ---- beds
taxon("bedroom_furniture.n.01", "bed.n.01", "bedstead.n.01", family="furniture", kind="bed", height=1.0, setting="room", w=2.0, d=1.4)
taxon("four-poster.n.01", "four-poster", "canopy bed", posts=2.1, canopy=1, headboard=1.2, height=2.1)
taxon("bunk_bed.n.01", "bunk bed", posts=1.7, headboard=1.0, footboard=1.0, height=1.7)
taxon("baby_bed.n.01", "crib.n.01", "cot.n.03", "cradle.n.01", "bassinet.n.02", family="furniture", kind="bed", w=1.3, d=.7,
      headboard=0, footboard=0, bars=.95, pillows=1, mattress_h=.12, blanket=(245, 200, 210), material="pale", height=1.0, setting="room")
taxon("cot.n.02", "camp bed", "cot", headboard=0, footboard=0, pillows=1, material="metal", w=1.9, d=.75, height=.5)
taxon("sofa_bed", "futon.n.01", "futon", headboard=0, footboard=0, mattress_h=.25, height=.45)
taxon("hammock.n.02", "hammock", family="furniture", kind="hammock", w=3.0, height=1.6, setting="field")
# ---- storage
taxon("cabinet.n.01", "cabinet", family="furniture", kind="storage", w=.9, h=1.1, d=.45, doors=2, height=1.1)
taxon("chest_of_drawers.n.01", "dresser.n.01", "dresser", "bureau.n.01", "highboy.n.01", "lowboy.n.01", "commode.n.01",
      kind="storage", w=1.0, h=.95, d=.5, doors=0, drawers=4, drawer_cols=1, height=.95)
taxon("highboy.n.01", h=1.6, drawers=6, height=1.6)
taxon("sideboard.n.01", family="furniture", kind="storage", setting="room", height=.85)
taxon("futon.n.01", "mattress.n.01", family="furniture", kind="bed", setting="room", w=2.0, d=1.4, headboard=0, footboard=0,
      mattress_h=.25, height=.45)
taxon("lowboy.n.01", "sideboard.n.01", "buffet.n.01", "credenza.n.01", h=.85, w=1.6, drawers=1, drawer_cols=3, doors=3,
      drawer_frac=.22, height=.85)
taxon("wardrobe.n.01", "armoire.n.01", "closet", "wardrobe", kind="storage", w=1.2, h=2.0, d=.6, doors=2, drawers=1,
      drawer_frac=.15, drawer_cols=1, height=2.0)
taxon("bookcase.n.01", "bookshelf", "bookcase", "etagere.n.01", "wall_unit.n.01", kind="storage", w=.9, h=1.8, d=.32,
      shelves=5, books=1, leg_h=0, height=1.8)
taxon("etagere.n.01", books=0, material="metal")
taxon("shelf.n.01", "shelf", family="furniture", kind="storage", w=1.0, h=.9, d=.3, shelves=3, books=1, leg_h=0, crown=0, height=.9,
      setting="room")
taxon("china_cabinet.n.01", "china cabinet", "display_case", "showcase.n.03", "vitrine", glass=1, h=1.8, doors=2, drawers=1,
      drawer_frac=.25, height=1.8)
taxon("medicine_cabinet.n.01", "medicine cabinet", w=.6, h=.7, d=.18, doors=1, glass=0, leg_h=0, height=.7, color=(240, 240, 238))
taxon("filing_cabinet.n.01", "file.n.03", "file cabinet", "filing cabinet", w=.5, h=1.3, d=.6, doors=0, drawers=4, material="metal",
      leg_h=0, crown=0, height=1.3, setting="room")
taxon("cabinet.n.03", "locker.n.02", "locker", family="furniture", kind="storage", setting="room", w=.4, h=1.8, d=.45, doors=1, material="metal", leg_h=0, crown=0, color=(80, 120, 170), height=1.8)
taxon("cupboard.n.01", "cupboard", "pantry", w=1.0, h=1.9, doors=2, drawers=0, height=1.9)
taxon("chest.n.02", "chest", "trunk.n.02", "trunk", "hope_chest.n.01", "treasure chest", "toy_box.n.01", family="furniture",
      kind="storage", chest=1, w=.9, h=.6, d=.5, leg_h=0, height=.6, setting="room")
taxon("treasure chest", "trunk.n.02", "trunk", chest=2, material="darkwood", color=(120, 75, 40))
taxon("washstand.n.01", "washstand", w=.8, h=.85, drawers=1, doors=2, drawer_frac=.25)
taxon("hallstand.n.01", "hatrack.n.01", "coat_rack", kind="storage", w=.5, h=1.8, shelves=1, books=0)
