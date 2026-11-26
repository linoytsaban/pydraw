"""Structures: a small shape grammar for buildings + barriers (fences, walls, gates), bridges and monuments.

building : footprint w x d (metres), storeys, wall material, roof type (gable / hip / flat / dome / onion / cone /
           spire / pyramid / pagoda tiers / sawtooth / lantern / thatch), window grid (one repeated-domain SDF per
           facade, not a part per window), door, chimney, towers (corners / front / end steeple / minarets / centre),
           portico columns or a full colonnade, battlements, finials (cross / crescent / ball), windmill sails,
           shop awning, factory smokestacks, open post walls (gazebo). Presets via WordNet taxa.
barrier  : fence / railing / wall / gate / barricade (a run of posts with pickets, rails, bars or solid masonry)
bridge   : stone arches / beam on piers / suspension towers + cables
monument : plinth + column / obelisk / statue / arch / fountain / well / gravestone / cross

All geometry is built in metres, then scaled so the whole model is 1 unit tall, and turned a little toward the
camera (param `turn`) so two facades are visible.
"""
import math
import numpy as np
from . import family, taxon as _taxon
from ..models import Part, V, darker
from .. import sdf as S


# ---------------------------------------------------------------- helpers
def _lighter(c, k):
    return tuple(min(255, v + (255 - v) * k) for v in c)


MATERIALS = {   # name -> (default colour, tex, spec, rough)
    "brick": ((168, 82, 62), "tiles", .1, .85),
    "stone": ((182, 176, 164), "stone", .1, .85),
    "wood": ((150, 102, 62), "wood", .2, .7),
    "logs": ((132, 88, 52), "bark", .1, .85),
    "plaster": ((236, 226, 206), "plaster", .1, .85),
    "concrete": ((190, 190, 186), "stone", .1, .8),
    "glass": ((120, 165, 200), None, .95, .06),
    "metal": ((185, 190, 198), None, .7, .25),
    "canvas": ((226, 214, 184), "plaster", .05, .95),
    "snow": ((238, 244, 250), "tiles", .3, .5),
    "thatch": ((196, 164, 96), "bark", .05, .95),
    "mud": ((178, 134, 92), "plaster", .05, .9),
    "marble": ((240, 238, 232), "stone", .5, .3),
    "sandstone": ((214, 186, 136), "stone", .1, .85),
    "bronze": ((92, 140, 118), None, .6, .3),
    "gold": ((222, 180, 70), None, .9, .15),
}
GLASS = (140, 185, 220)
DARK = (55, 45, 40)


def _mat(name):
    return MATERIALS.get(name, MATERIALS["plaster"])


def _wrap(parts, H, turn):
    """metres -> model units (height 1) and a turn toward the camera."""
    out = []
    for fn, col, kw in parts:
        def f(p, fn=fn):
            q = S.rot_y(p, turn) * H if turn else p * H
            return fn(q) / H
        out.append(Part(f, col, **kw))
    return out


def _proj_aspect(ex, ez, H, turn):
    return (2 * (ex * abs(math.cos(turn)) + ez * abs(math.sin(turn)))) / H


def _rect2(u, v, hu, hv):
    """2D distance to a centred rectangle"""
    qx, qy = np.abs(u) - hu, np.abs(v) - hv
    return np.sqrt(np.maximum(qx, 0) ** 2 + np.maximum(qy, 0) ** 2) + np.minimum(np.maximum(qx, qy), 0)


def _win2(u, v, hu, hv, shape):
    d = _rect2(u, v, hu, hv)
    if shape == "arch":
        # rule: arched window = a rectangle whose top is a half disc
        d = np.minimum(_rect2(u, v + hu * .5, hu, hv - hu * .5), np.sqrt(u * u + (v - (hv - hu)) ** 2) - hu)
    elif shape == "round":
        d = np.sqrt(u * u + v * v) - min(hu, hv)
    return d


def _grid(u, v, u0, cw, n, v0, ch, m, hu, hv, shape="rect"):
    """repeated-domain window grid: n columns of width cw from u0, m rows of height ch from v0; window half size
    (hu, hv) centred in each cell (a little above the middle). Clamped cell ids so the grid is finite."""
    iu = np.clip(np.floor((u - u0) / cw), 0, n - 1)
    iv = np.clip(np.floor((v - v0) / ch), 0, m - 1)
    lu = u - (u0 + (iu + .5) * cw)
    lv = v - (v0 + (iv + .55) * ch)
    return _win2(lu, lv, hu, hv, shape)


def _xz_ext(d2, y, y0, y1):
    """vertical extrusion of a 2D (x,z) distance between heights y0..y1"""
    w = np.stack([d2, np.maximum(y0 - y, y - y1)], -1)
    return np.minimum(np.maximum(w[:, 0], w[:, 1]), 0) + S.length(np.maximum(w, 0))


def _prism(p, ridge, y0, half_span, h, half_len, cx=0.0, cz=0.0):
    """gable prism: triangle (half_span, h) in the cross-section, extruded along the ridge axis"""
    q = p - np.array([cx, y0, cz])
    if ridge == "x":
        q = q[:, [2, 1, 0]]
    return S.extrude2d(q, [(-half_span, 0), (half_span, 0), (0, h)], half_len)


def _roof_box(p, kind, y0, a, b, h, ridge="x", o=.4, cx=0.0, cz=0.0):
    """a roof on a rectangular top (half extents a along x, b along z) starting at y0, apex height h."""
    if kind in ("gable", "thatch"):
        hs, hl = (b + o, a + o * .6) if ridge == "x" else (a + o, b + o * .6)
        d = _prism(p, ridge, y0 - o * h / max(hs, 1e-3), hs, h + o * h / max(hs, 1e-3), hl, cx, cz)
        if kind == "thatch":
            d = d * .8 + .25 * (S.noise3(p * 1.7) - .5)
        return d
    if kind in ("hip", "pyramid", "spire", "pagoda"):
        k = h / max(min(a, b), 1e-3)
        ea, eb = a + o, b + o
        y_ = y0 - o * k
        d1 = _prism(p, "x", y_, eb, eb * k, ea, cx, cz)
        d2 = _prism(p, "z", y_, ea, ea * k, eb, cx, cz)
        d = np.maximum(d1, d2)
        if kind == "pagoda":
            # rule: a pagoda eave is a thin flared skirt, not a solid hip; hollow it and keep only the brim
            d = np.maximum(d, -(np.maximum(d1, d2) + h * .35))
        return d * .85
    if kind in ("flat", "crenel"):
        return S.rbox(p, np.array([cx, y0 + .25, cz]), (a + .25, .25, b + .25), .05)
    if kind == "sawtooth":
        n = max(2, int(round(a / 4)))
        tw = 2 * a / n
        verts = [(-a, 0)]
        for i in range(n):
            verts += [(-a + i * tw, h), (-a + (i + 1) * tw, 0)]
        verts += [(a, 0)]
        q = p - np.array([cx, y0, cz])
        return S.extrude2d(q, [(x, y) for x, y in verts[::-1]], b + .2)
    r = min(a, b)
    return _roof_round(p, kind, y0, r, h, o, cx, cz)


def _roof_round(p, kind, y0, r, h, o=.3, cx=0.0, cz=0.0):
    q = p - np.array([cx, y0, cz])
    if kind == "dome":
        d = S.ellipsoid(q, V(0, 0, 0), V(r, h, r))
        return np.maximum(d, -q[:, 1])
    if kind == "onion":
        prof = [(r * .92, 0), (r * 1.12, h * .28), (r * 1.05, h * .45), (r * .62, h * .7), (r * .18, h * .9), (r * .04, h)]
        return S.lathe(q, prof)
    if kind == "lantern":
        d = S.cylinder(q, V(0, .15, 0), r + .5, .15)                      # gallery
        d = np.minimum(d, S.cylinder(q, V(0, h * .45, 0), r * .72, h * .3))
        return d
    if kind in ("flat", "crenel"):
        return S.cylinder(q, V(0, .2, 0), r + .15, .2)
    if kind == "thatch":
        return S.cone(q - V(0, -o, 0), V(0, 0, 0), r + o * 1.6, h + o) * .7 + .25 * (S.noise3(p * 1.7) - .5) * .7
    # cone / spire / gable on a round body
    return S.cone(q - V(0, -o * .6, 0), V(0, 0, 0), r + o, h + o * .6) * .75


def _crenel_box(p, y0, a, b, t=.6, mh=1.0, per=1.6, cx=0.0, cz=0.0):
    q = p - np.array([cx, 0, cz])
    outer = _rect2(q[:, 0], q[:, 2], a + .1, b + .1)
    ring = np.maximum(outer, -(outer + t))
    tx = np.abs(np.mod(q[:, 0], per) - per / 2) - per / 4
    tz = np.abs(np.mod(q[:, 2], per) - per / 2) - per / 4
    tooth = np.where(np.abs(q[:, 2]) - b > np.abs(q[:, 0]) - a, tx, tz)
    y = q[:, 1]
    band = _xz_ext(ring, y, y0, y0 + mh * .5)
    merl = np.maximum(_xz_ext(ring, y, y0, y0 + mh), tooth)
    return np.minimum(band, merl) * .8


def _crenel_round(p, y0, r, t=.5, mh=1.0, per=1.4, cx=0.0, cz=0.0):
    q = p - np.array([cx, 0, cz])
    rad = np.sqrt(q[:, 0] ** 2 + q[:, 2] ** 2)
    ring = np.abs(rad - (r + .1 - t / 2)) - t / 2
    s = np.arctan2(q[:, 2], q[:, 0]) * (r + .1)
    tooth = np.abs(np.mod(s, per) - per / 2) - per / 4
    y = q[:, 1]
    band = _xz_ext(ring, y, y0, y0 + mh * .5)
    merl = np.maximum(_xz_ext(ring, y, y0, y0 + mh), tooth)
    return np.minimum(band, merl) * .75


def _finial(p, kind, x, y, z, s=1.0):
    q = p - np.array([x, y, z])
    if kind == "cross":
        d = S.rbox(q, V(0, 1.1 * s, 0), (.12 * s, 1.1 * s, .12 * s))
        return np.minimum(d, S.rbox(q, V(0, 1.45 * s, 0), (.5 * s, .12 * s, .12 * s)))
    if kind == "crescent":
        d = S.capsule(q, (0, 0, 0), (0, .6 * s, 0), .07 * s)
        c = q - V(0, 1.1 * s, 0)
        ring = S.length(c[:, [0, 1]]) - .45 * s
        cut = S.length((c - V(.2 * s, .12 * s, 0))[:, [0, 1]]) - .4 * s
        cres = np.maximum(np.maximum(ring, -cut), np.abs(c[:, 2]) - .08 * s)
        return np.minimum(d, cres)
    if kind == "ball":
        return np.minimum(S.capsule(q, (0, 0, 0), (0, .5 * s, 0), .08 * s), S.sphere(q, V(0, .7 * s, 0), .3 * s))
    if kind == "flag":
        d = S.capsule(q, (0, 0, 0), (0, 2.6 * s, 0), .06 * s)
        return np.minimum(d, S.rbox(q, V(.65 * s, 2.15 * s, 0), (.6 * s, .38 * s, .04 * s)))
    # spike
    return S.capsule(q, (0, 0, 0), (0, 1.4 * s, 0), .09 * s)


def _post_row(x, z, x0, x1, zc, n, r):
    """n round posts evenly spaced on the line z=zc from x0 to x1 (repeated domain)"""
    if n <= 1:
        cx = np.full_like(x, (x0 + x1) / 2)
    else:
        sp = (x1 - x0) / (n - 1)
        cx = x0 + np.clip(np.round((x - x0) / sp), 0, n - 1) * sp
    return np.sqrt((x - cx) ** 2 + (z - zc) ** 2) - r


def _post_ring(x, z, R, n, r):
    th = np.arctan2(z, x)
    cell = 2 * math.pi / n
    thc = np.round(th / cell) * cell
    u = np.cos(thc) * x + np.sin(thc) * z
    v = -np.sin(thc) * x + np.cos(thc) * z
    return np.sqrt((u - R) ** 2 + v * v) - r


# ---------------------------------------------------------------- building
def _build(P, col):
    """Returns (parts in metres, total height, half extents x, z)."""
    mname = P.material
    mcol, mtex, mspec, mrough = _mat(mname)
    roof_kind = P.roof
    rmat = _mat(P.roof_mat) if P.roof_mat else None
    if P.col_to == "roof":
        wall = tuple(P.wall_col) if P.wall_col else mcol
        roofc = col or (tuple(P.roof_col) if P.roof_col else (rmat[0] if rmat else mcol))
    else:
        wall = col or (tuple(P.wall_col) if P.wall_col else mcol)
        roofc = tuple(P.roof_col) if P.roof_col else (rmat[0] if rmat else (150, 62, 48))
    rtex = rmat[1] if rmat else ("tiles" if roof_kind in ("gable", "hip", "pyramid", "cone", "spire", "pagoda") else None)
    rspec, rrough = (rmat[2], rmat[3]) if rmat else (.25, .6)
    trim = tuple(P.trim_col) if P.trim_col else _lighter(wall, .55) if sum(wall) < 450 else darker(wall, .75)
    round_ = P.shape == "round"
    w, d = float(P.w), float(P.d if not round_ else P.w)
    a, b = w / 2, d / 2
    sh = float(P.storey_h)
    ns = int(P.storeys)
    yb = float(P.plinth)
    Hw = ns * sh
    ytop = yb + Hw
    ex, ez = a, b
    tops = [ytop]
    parts = []
    wkw = dict(spec=mspec, rough=mrough, tex=mtex)
    band = P.bands
    if band:
        wkw["pat"] = ("bands", tuple(band), P.band_scale)
    tiers = int(P.tiers) if roof_kind == "pagoda" else 1

    # ---- plinth / steps / platform
    if yb > 0:
        pa, pb = a + P.plinth_out, b + P.plinth_out
        pc = tuple(P.plinth_col) if P.plinth_col else _mat("stone")[0]
        if round_:
            parts.append((lambda p, pa=pa: S.cylinder(p, V(0, yb / 2, 0), pa, yb / 2, .05), pc, dict(rough=.8, tex="stone")))
        else:
            def plinth(p, pa=pa, pb=pb):
                dd = S.rbox(p, V(0, yb / 2, 0), (pa, yb / 2, pb), .05)
                if P.columns and yb > .6:   # rule: a temple stylobate is stepped
                    dd = np.minimum(dd, S.rbox(p, V(0, yb * .33, 0), (pa + .5, yb * .33, pb + .5), .05))
                return dd
            parts.append((plinth, pc, dict(rough=.8, tex="stone")))
        ex, ez = max(ex, pa + .5), max(ez, pb + .5)

    # ---- walls
    wa, wb = a, b
    if P.columns and P.colonnade == "around":
        wa, wb = a * .72, b * .72
    if ns > 0 and not P.open:
        if round_:
            prof = [(a, 0), (a * (1 - P.taper), Hw)]
            parts.append((lambda p, prof=prof: S.lathe(p, prof, (0, yb, 0)), wall, wkw))
        elif tiers > 1:
            def walls_t(p):
                dd = None
                for i in range(tiers):
                    f = 1 - .16 * i
                    e = S.rbox(p, V(0, yb + (i + .5) * sh, 0), (wa * f, sh / 2, wb * f), .08)
                    dd = e if dd is None else np.minimum(dd, e)
                return dd
            parts.append((walls_t, wall, wkw))
        else:
            parts.append((lambda p: S.rbox(p, V(0, yb + Hw / 2, 0), (wa, Hw / 2, wb), .08), wall, wkw))
    elif ns > 0 and P.open:
        n = int(P.open)
        pr = max(.12, .035 * w)

        def posts(p):
            if round_:
                dd = _post_ring(p[:, 0], p[:, 2], a * .92, n, pr)
            else:
                k = max(2, n // 4 + 1)
                dd = np.minimum(_post_row(p[:, 0], p[:, 2], -a * .92, a * .92, -b * .92, k, pr),
                                _post_row(p[:, 0], p[:, 2], -a * .92, a * .92, b * .92, k, pr))
            dd = _xz_ext(dd, p[:, 1], yb, ytop)
            # low railing between the posts
            if round_:
                rail = np.abs(np.sqrt(p[:, 0] ** 2 + p[:, 2] ** 2) - a * .92) - pr * .5
            else:
                rail = np.abs(_rect2(p[:, 0], p[:, 2], a * .92, b * .92)) - pr * .5
            rail = np.maximum(rail, np.abs(p[:, 1] - (yb + .95)) - .07)
            return np.minimum(dd, rail)
        parts.append((posts, wall, dict(spec=.3, rough=.5, tex=mtex)))

    if P.balcony and ns > 0:
        by_ = yb + Hw * P.balcony
        rb_ = a * (1 - P.taper * P.balcony) + max(.5, a * .45)
        parts.append((lambda p: S.cylinder(p, V(0, by_, 0), rb_, .25, .08), trim, dict(spec=.3, rough=.6)))
        ex, ez = max(ex, rb_), max(ez, rb_)

    # ---- windows (one repeated-domain part per facade pair)
    nc = int(P.win_cols)
    if nc > 0 and ns > 0 and not P.open:
        e = .12
        rows = ns
        ch = sh
        if ns > 24:   # rule: tiny windows alias; tall towers group floors into bigger cells
            rows = int(math.ceil(ns / 2))
            ch = Hw / rows
        wshape = P.win_shape
        r0 = 1 if P.shop else 0     # shop fronts: the ground floor is one big display window

        def wins(p):
            x, y, z = p[:, 0], p[:, 1], p[:, 2]
            out = None
            for i in range(tiers):
                f = 1 - .16 * i if tiers > 1 else 1.0
                aa, bb = wa * f, wb * f
                yy0 = yb + (i * sh if tiers > 1 else 0)
                mm = 1 if tiers > 1 else rows
                if round_:
                    cw = 2 * a * .7 / nc
                    g = _grid(x, y, -nc * cw / 2, cw, nc, yy0 + ch * r0, ch, mm - r0, cw * P.win_w / 2, ch * P.win_h / 2, wshape)
                    rr = a * (1 - P.taper * np.clip((y - yb) / max(Hw, 1e-3), 0, 1))
                    shell = np.sqrt(x * x + z * z) - (rr + e)
                    dd = np.maximum(np.maximum(shell, g), z)
                    dd = np.maximum(dd, yy0 - y)
                else:
                    cw = 2 * aa * .9 / nc
                    g = _grid(x, y, -nc * cw / 2, cw, nc, yy0 + ch * r0, ch, mm - r0, cw * P.win_w / 2, ch * P.win_h / 2, wshape)
                    dd = np.maximum(S.rbox(p, V(0, yy0 + mm * ch / 2, 0), (aa - .3, mm * ch / 2, bb + e)), g)
                    if P.side_windows:
                        ncs = max(1, int(round(nc * bb / aa)))
                        cws = 2 * bb * .85 / ncs
                        gs = _grid(z, y, -ncs * cws / 2, cws, ncs, yy0 + ch * r0, ch, mm - r0, cws * P.win_w / 2, ch * P.win_h / 2, wshape)
                        dd = np.minimum(dd, np.maximum(S.rbox(p, V(0, yy0 + mm * ch / 2, 0), (aa + e, mm * ch / 2, bb - .3)), gs))
                    if r0:
                        dd = np.minimum(dd, S.rbox(p, V(-aa * .25, yb + sh * .5, -bb), (aa * .55, sh * .32, e)))
                out = dd if out is None else np.minimum(out, dd)
            return out
        wc = tuple(P.win_col)
        parts.append((wins, wc, dict(spec=.95, rough=.06, emit=P.win_emit)))

    # ---- door
    if P.door and (ns > 0 or P.door_any):
        dw, dh = P.door_w / 2, min(P.door_h, max(Hw * .8, 1.0)) if ns > 0 else P.door_h
        fz = -(wb if not round_ else a) - (.0 if not round_ else -.25)
        dx = P.door_x * wa

        def door(p, dw=dw, dh=dh):
            q = p - np.array([dx, yb, fz])
            dd = S.rbox(q, V(0, dh / 2, 0), (dw, dh / 2, .2), .03)
            if P.door_shape == "arch":
                dd = np.minimum(S.rbox(q, V(0, (dh - dw) / 2, 0), (dw, (dh - dw) / 2, .2), .03),
                                S.cylinder(q[:, [0, 2, 1]], V(0, 0, dh - dw), dw, .2))
            elif P.door_shape == "flap":    # tent flap: a dark triangle
                dd = S.extrude2d(q, [(-dw, 0), (dw, 0), (0, dh)], .25)
            return dd
        parts.append((door, tuple(P.door_col), dict(spec=.3, rough=.5, tex="wood" if P.door_shape != "flap" else None)))

    # ---- portico / colonnade
    if P.columns:
        n = int(P.columns)
        cr = max(.22, w / n * .13)
        ch_ = Hw
        if P.colonnade == "around":
            ca, cb = a - cr * 1.5, b - cr * 1.5
            zrow, xs = (-cb, cb), (-ca, ca)
        else:
            depth = P.portico_d
            ca = min(a * .85, n * cr * 4.5 / 2)
            cb = b + depth
            zrow, xs = (-cb,), ()
        nb = max(2, int(round(n * cb / max(ca, 1e-3))))

        def cols(p):
            x, y, z = p[:, 0], p[:, 1], p[:, 2]
            dd = None
            for zc in zrow:
                e_ = _post_row(x, z, -ca, ca, zc, n, cr)
                dd = e_ if dd is None else np.minimum(dd, e_)
            for xc in xs:
                dd = np.minimum(dd, _post_row(z, x, -cb, cb, xc, nb, cr))
            body = _xz_ext(dd, y, yb, yb + ch_)
            cap = _xz_ext(dd - cr * .35, y, yb + ch_ - .35, yb + ch_)
            base = _xz_ext(dd - cr * .3, y, yb, yb + .3)
            return np.minimum(body, np.minimum(cap, base))
        ccol = _lighter(wall, .3) if P.colonnade == "around" else _lighter(wall, .5)
        parts.append((cols, ccol, dict(spec=.3, rough=.5, tex="stone")))
        if P.colonnade != "around":
            ent_c = (0, ytop + .4, -(b + P.portico_d / 2))
            hl = (ca + cr * 1.6, .4, P.portico_d / 2 + cr * 1.6)

            def ent(p, ent_c=ent_c, hl=hl):
                dd = S.rbox(p, V(*ent_c), hl, .05)
                if P.pediment:
                    dd = np.minimum(dd, _prism(p, "z", ytop + .8, hl[0] + .1, hl[0] * .32, hl[2], 0, ent_c[2]))
                return dd
            parts.append((ent, ccol, dict(spec=.3, rough=.5, tex="stone")))
            tops.append(ytop + .8 + hl[0] * .32)
            ez = max(ez, cb + cr)
        else:
            # entablature ring of the peristyle
            parts.append((lambda p: S.rbox(p, V(0, ytop + .4, 0), (a, .4, b), .05), ccol, dict(spec=.3, rough=.5, tex="stone")))

    # ---- main roof
    ry0 = ytop + (.8 if (P.columns and P.colonnade == "around") else 0)
    ra, rb = (a, b)
    if tiers > 1:
        pass
    pitch = P.pitch if P.pitch is not None else dict(gable=.75, thatch=.9, hip=.6, pyramid=1.0, spire=3.5, cone=1.1,
                                                    dome=.85, onion=1.9, pagoda=.35, sawtooth=.45, lantern=1.2,
                                                    flat=0, crenel=0).get(roof_kind, .7)
    half_span = (rb if P.ridge == "x" else ra) if roof_kind in ("gable", "thatch") else min(ra, rb)
    rh = pitch * half_span if roof_kind not in ("sawtooth",) else pitch * 4
    if roof_kind == "pyramid" and ns == 0:
        rh = pitch * min(ra, rb)
    o = P.overhang
    rkw = dict(spec=rspec, rough=rrough, tex=rtex)
    apex = None
    if roof_kind == "pagoda":
        def proof(p):
            dd = None
            for i in range(tiers):
                f = 1 - .16 * i
                y0_ = yb + (i + 1) * sh
                e_ = _roof_box(p, "pagoda", y0_, wa * f, wb * f, wa * f * .55, "x", wa * f * .32)
                dd = e_ if dd is None else np.minimum(dd, e_)
            top = yb + tiers * sh
            ft = 1 - .16 * (tiers - 1)
            dd = np.minimum(dd, _roof_box(p, "pyramid", top, wa * ft * .7, wb * ft * .7, wa * ft * .6, "x", .1))
            return dd
        parts.append((proof, roofc, rkw))
        apex = yb + tiers * sh + (1 - .16 * (tiers - 1)) * wa * .6
        tops.append(apex)
        ex, ez = max(ex, wa * 1.35), max(ez, wb * 1.35)
    elif roof_kind != "none":
        if roof_kind in ("dome", "onion") and not round_ and P.drum:
            # rule: a dome on a box sits on a short round drum
            dr = min(wa, wb) * P.dome_r
            parts.append((lambda p: S.cylinder(p, V(0, ry0 + P.drum / 2, 0), dr * .95, P.drum / 2), wall, wkw))
            ry0d = ry0 + P.drum
            hh = pitch * dr
            parts.append((lambda p: _roof_round(p, roof_kind, ry0d, dr, hh), roofc, rkw))
            parts.append((lambda p: S.rbox(p, V(0, ry0 + .2, 0), (wa + .2, .2, wb + .2), .05), trim, dict(rough=.6)))
            apex = ry0d + hh
        elif round_:
            r_top = a * (1 - P.taper)
            parts.append((lambda p: _roof_round(p, roof_kind, ry0, r_top, rh, o), roofc, rkw))
            apex = ry0 + rh
            if roof_kind == "lantern":
                parts.append((lambda p: S.cylinder(p, V(0, ry0 + rh * .45, 0), r_top * .7, rh * .28), (255, 225, 140), dict(spec=.9, rough=.08, emit=.55)))
                parts.append((lambda p: S.ellipsoid(p - V(0, ry0 + rh * .75, 0), V(0, 0, 0), V(r_top * .8, rh * .3, r_top * .8)) * .9,
                              roofc, dict(spec=.5, rough=.3)))
                apex = ry0 + rh * 1.05
            if roof_kind == "crenel":
                parts.append((lambda p: _crenel_round(p, ry0, a), wall, wkw))
        else:
            if roof_kind == "dome":
                rh = pitch * min(ra, rb)
            parts.append((lambda p: _roof_box(p, roof_kind, ry0, ra, rb, rh, P.ridge, o), roofc, rkw))
            apex = ry0 + rh if roof_kind not in ("flat", "crenel") else ry0 + .5
            if roof_kind == "crenel":
                parts.append((lambda p: _crenel_box(p, ry0, wa, wb), wall, wkw))
                apex = ry0 + 1.0
        if apex is not None:
            tops.append(apex)
        ex, ez = max(ex, ra + o), max(ez, rb + o)

    # ---- chimney
    if P.chimney and roof_kind in ("gable", "hip", "thatch", "flat"):
        cx_, cz_ = a * .55, b * .25
        cy1 = ry0 + rh * .75 + 1.0
        parts.append((lambda p: S.rbox(p, V(cx_, (ry0 + cy1) / 2, cz_), (.4, (cy1 - ry0) / 2, .4), .04),
                      (150, 85, 65), dict(rough=.8, tex="tiles")))
        tops.append(cy1)

    # ---- towers
    tw = P.towers
    if tw:
        tr = float(P.tower_r)
        T = yb + Hw * P.tower_h if ns > 0 else P.tower_h
        if tw == "corners":
            pos = [(sx * wa, sz * wb) for sx in (-1, 1) for sz in (-1, 1)]
        elif tw == "front":
            pos = [(-wa, -wb), (wa, -wb)]
        elif tw == "center":
            pos = [(0.0, 0.0)]
        elif tw == "end":
            pos = [(-wa - tr * .9, 0.0)]
        elif tw == "side":
            pos = [(wa * .6, -wb * .3)]
        elif tw == "minarets":
            pos = [(-wa - tr * 3, -wb * .6), (wa + tr * 3, -wb * .6)]
        elif tw == "minarets4":
            pos = [(sx * (wa + tr * 2), sz * (wb + tr * 2)) for sx in (-1, 1) for sz in (-1, 1)]
        else:
            pos = []
        sq = P.tower_shape == "square"
        trk = P.tower_roof
        trh = (P.tower_roof_h if P.tower_roof_h is not None else
               dict(cone=2.2, spire=4.5, pyramid=1.4, dome=1.0, onion=2.2, flat=.4, crenel=.4, lantern=2.0).get(trk, 2.0)) * tr
        tcol = tuple(P.tower_col) if P.tower_col else wall

        def towers(p):
            dd = None
            for cx, cz in pos:
                if sq:
                    e_ = S.rbox(p, V(cx, T / 2, cz), (tr, T / 2, tr), .05)
                else:
                    e_ = S.cylinder(p, V(cx, T / 2, cz), tr, T / 2, .05)
                if P.tower_balcony:
                    e_ = np.minimum(e_, S.cylinder(p, V(cx, T * .78, cz), tr * 1.6, .18, .05))
                dd = e_ if dd is None else np.minimum(dd, e_)
            return dd

        def troofs(p):
            dd = None
            for cx, cz in pos:
                if trk in ("crenel",):
                    e_ = (_crenel_box(p, T, tr, tr, .4, .8, 1.0, cx, cz) if sq else _crenel_round(p, T, tr, .4, .8, 1.0, cx, cz))
                elif sq and trk in ("spire", "pyramid", "cone"):
                    e_ = _roof_box(p, "pyramid", T, tr, tr, trh, "x", .25, cx, cz)
                else:
                    e_ = _roof_round(p, trk, T, tr, trh, .3 if trk in ("cone", "spire") else 0.0, cx, cz)
                dd = e_ if dd is None else np.minimum(dd, e_)
            return dd

        def twin(p):   # rule: one dark slit / arched window high on each tower's visible face
            dd = None
            for cx, cz in pos:
                q = p - np.array([cx, T * .72, cz - tr])
                e_ = np.maximum(_win2(q[:, 0], q[:, 1], tr * .25, tr * .55, "arch"), np.abs(q[:, 2]) - .15 - (0 if sq else tr * .1))
                dd = e_ if dd is None else np.minimum(dd, e_)
            return dd
        if pos:
            parts.append((towers, tcol, wkw))
            trc = tuple(P.tower_roof_col) if P.tower_roof_col else roofc
            parts.append((troofs, trc if trk != "crenel" else tcol, rkw if trk != "crenel" else wkw))
            if T > 4:
                parts.append((twin, DARK if not P.win_emit else tuple(P.win_col), dict(spec=.6, rough=.2)))
            ttop = T + (trh if trk not in ("crenel", "flat") else .8)
            tops.append(ttop)
            ex = max(ex, max(abs(c[0]) for c in pos) + tr * (1.6 if P.tower_balcony else 1.1))
            ez = max(ez, max(abs(c[1]) for c in pos) + tr * 1.1)
            if P.finial:
                fs = max(.5, tr * .45)
                parts.append((lambda p: np.minimum.reduce([_finial(p, P.finial, cx, ttop - .1, cz, fs) for cx, cz in pos]),
                              tuple(P.finial_col), dict(spec=.8, rough=.2)))
                tops.append(ttop + 1.7 * fs)

    # ---- finial on the main roof apex
    if P.finial and apex is not None and roof_kind in ("dome", "onion", "cone", "spire", "pyramid", "lantern", "pagoda", "hip") \
            and (not tw or P.finial_main):
        fs = max(.5, min(a, 6) * .22)
        parts.append((lambda p: _finial(p, P.finial, 0, apex - .1, 0, fs), tuple(P.finial_col), dict(spec=.8, rough=.2)))
        tops.append(apex + 1.7 * fs)

    # ---- windmill sails
    if P.sails:
        L = P.sails
        hub = np.array([0, ytop - sh * .1 if ns else ytop, -(a + .6)])

        def sails(p):
            q = p - hub
            dd = None
            for k in range(4):
                ang = math.pi / 4 + k * math.pi / 2
                c, s = math.cos(ang), math.sin(ang)
                u = c * q[:, 0] + s * q[:, 1]
                v = -s * q[:, 0] + c * q[:, 1]
                qq = np.stack([u, v, q[:, 2]], -1)
                blade = S.rbox(qq, V(L * .58, L * .07, 0), (L * .42, L * .1, .08), .02)
                lat = np.abs(np.mod(u, L * .1) - L * .05) - L * .012   # lattice gaps
                blade = np.maximum(blade, -np.maximum(np.maximum(-lat, np.abs(v - L * .07) - L * .085), u < L * .2))
                spar = S.capsule(qq, (0, 0, 0), (L, 0, 0), .12)
                e_ = np.minimum(blade, spar)
                dd = e_ if dd is None else np.minimum(dd, e_)
            return np.minimum(dd, S.sphere(q, V(0, 0, 0), .45))
        parts.append((sails, tuple(P.sails_col), dict(spec=.2, rough=.7, tex="wood")))
        tops.append(hub[1] + L)
        ex = max(ex, L * .75)
        ez = max(ez, a + 1)

    # ---- shop awning
    if P.awning:
        aw = tuple(P.awning)
        yA = yb + sh * .92

        def awning(p):
            q = p - np.array([0, yA, -wb])
            sl = S.rbox(np.stack([q[:, 0], q[:, 1] * .9 + q[:, 2] * .45, q[:, 2] * .9 - q[:, 1] * .45], -1),
                        V(0, 0, -.7), (wa * .92, .08, .75), .03)
            return sl * .9
        parts.append((awning, aw, dict(spec=.15, rough=.8, pat=("stripes", (245, 245, 240), 2.0))))

    # ---- smokestacks
    if P.stacks:
        sh_ = ytop * P.stack_h

        def stacks(p):
            dd = None
            for i in range(int(P.stacks)):
                cx = wa * (.55 - i * .38)
                e_ = S.lathe(p, [(.9, 0), (.65, sh_)], (cx, 0, wb * .4))
                dd = e_ if dd is None else np.minimum(dd, e_)
            return dd
        parts.append((stacks, (160, 80, 62), dict(rough=.8, tex="tiles", pat=("bands", (235, 235, 230), .35))))
        tops.append(sh_)

    Ht = max(tops) if tops else 1.0
    return parts, Ht, ex, ez


def _b_aspect(P):
    _, H, ex, ez = _build(P, None)
    return _proj_aspect(ex, ez, H, P.turn)


@family("building", aspect=_b_aspect,
        w=10.0, d=8.0, shape="box", storeys=2, storey_h=3.0, taper=0.0, plinth=0.0, plinth_out=.6, plinth_col=None,
        material="plaster", wall_col=None, col_to="walls", bands=None, band_scale=.35, trim_col=None,
        roof="gable", ridge="x", pitch=None, overhang=.5, roof_col=None, roof_mat=None, tiers=3,
        drum=0.0, dome_r=.75,
        win_cols=4, win_w=.45, win_h=.5, win_shape="rect", win_col=GLASS, win_emit=0.0, side_windows=1, shop=0,
        door=1, door_w=1.3, door_h=2.3, door_x=0.0, door_shape="rect", door_col=(110, 72, 45), door_any=0,
        chimney=0, open=0, balcony=0.0,
        towers=None, tower_r=1.6, tower_h=1.6, tower_shape="round", tower_roof="cone", tower_roof_h=None,
        tower_col=None, tower_roof_col=None, tower_balcony=0,
        columns=0, colonnade="front", portico_d=2.5, pediment=1,
        finial=None, finial_col=(215, 180, 70), finial_main=1,
        sails=0.0, sails_col=(235, 228, 210), awning=None, stacks=0, stack_h=1.9,
        turn=.5)
def f_building(P, col, inst=None):
    parts, H, ex, ez = _build(P, col)
    return _wrap(parts, H, P.turn)


# ---------------------------------------------------------------- barrier: fence / wall / gate / railing
def _bar_aspect(P):
    return P.length / P.height


@family("barrier", aspect=_bar_aspect, kind="picket", length=4.0, height=1.2, posts=5, material="wood",
        pointed=1, gate=0, rails=2, top=None, turn=.35)
def f_barrier(P, col, inst=None):
    """A run of fence / wall along x. kind: picket | rail | bars | solid | lattice | gate (two pillars + bars panel)."""
    mcol, mtex, mspec, mrough = _mat(P.material)
    c = col or mcol
    L, Hh = P.length / 2, P.height
    kind = P.kind
    npst = max(2, int(P.posts))
    pr = Hh * .06
    parts = []
    if kind == "solid":
        def wall(p):
            dd = S.rbox(p, V(0, Hh * .46, 0), (L, Hh * .46, Hh * .14), .02)
            return np.minimum(dd, S.rbox(p, V(0, Hh * .96, 0), (L + .04, Hh * .04, Hh * .18), .02))
        parts.append((wall, c, dict(spec=mspec, rough=mrough, tex=mtex)))
        if P.gate:
            parts.append((lambda p: S.rbox(p, V(0, Hh * .4, -Hh * .1), (Hh * .3, Hh * .4, Hh * .07), .02), (90, 60, 40), dict(tex="wood")))
        return _wrap(parts, Hh, P.turn)
    pil = kind == "gate"
    pw = Hh * (.11 if pil else .045)

    def posts(p):
        sp = 2 * L / (npst - 1)
        cx = -L + np.clip(np.round((p[:, 0] + L) / sp), 0, npst - 1) * sp
        q = p.copy()
        q[:, 0] -= cx
        top = Hh * (1.0 if pil else .98)
        dd = S.rbox(q, V(0, top / 2, 0), (pw, top / 2, pw), pw * .3)
        if pil:
            dd = np.minimum(dd, S.rbox(q, V(0, top + Hh * .04, 0), (pw * 1.3, Hh * .04, pw * 1.3), .02))
            dd = np.minimum(dd, S.sphere(q, V(0, top + Hh * .13, 0), pw * .8))
        return dd
    pc = c if not pil else _mat("stone")[0] if not col else darker(c, .8)
    parts.append((posts, pc, dict(spec=mspec, rough=mrough, tex=mtex if not pil else "stone")))
    a_ = L - (pw if pil else 0)
    r0, r1 = Hh * .25, Hh * .78

    def rails(p):
        y = p[:, 1]
        dd = None
        nr = max(1, int(P.rails))
        for i in range(nr):
            yy = r0 + (r1 - r0) * (i / max(nr - 1, 1)) if nr > 1 else (r0 + r1) / 2
            e_ = S.rbox(p, V(0, yy, -pw * .3), (a_, Hh * .035, Hh * .025), .01)
            dd = e_ if dd is None else np.minimum(dd, e_)
        return dd
    if kind in ("picket", "rail", "bars", "gate", "lattice"):
        parts.append((rails, c if not pil else (40, 40, 45), dict(spec=mspec, rough=mrough, tex=mtex if not pil else None)))
    if kind in ("picket", "bars", "gate"):
        bw = Hh * (.045 if kind == "picket" else .018)
        sp = Hh * (.16 if kind == "picket" else .12)
        ph = Hh * (.9 if kind == "picket" else .95)
        metal = kind != "picket"

        def pickets(p):
            q = p.copy()
            q[:, 0] = np.mod(p[:, 0] + sp / 2, sp) - sp / 2
            q[:, 2] = p[:, 2] + pw * .6
            if kind == "gate":   # rule: gate bars rise to an arch in the middle
                top = Hh * .03 + ph * (.75 + .3 * np.cos(np.clip(p[:, 0] / a_, -1, 1) * math.pi / 2))
                dd = np.maximum(np.maximum(np.abs(q[:, 0]) - bw, np.abs(q[:, 2]) - bw), np.maximum(q[:, 1] - top, Hh * .03 - q[:, 1])) * .8
                arc = np.maximum(np.abs(p[:, 1] - (top - Hh * .03)) * .8 - Hh * .02, np.abs(q[:, 2]) - bw)
                dd = np.minimum(dd, arc)
                return np.maximum(dd, np.abs(p[:, 0]) - a_)
            dd = S.rbox(q, V(0, ph / 2 + Hh * .03, 0), (bw, ph / 2, bw * (.4 if not metal else 1)), bw * .2)
            if P.pointed:
                tip = S.extrude2d(q, [(-bw, ph), (bw, ph), (0, ph + bw * 2.2)], bw * .4)
                dd = np.minimum(dd, tip if not metal else S.sphere(q, V(0, ph + Hh * .04, 0), bw * 1.8))
            return np.maximum(dd, np.abs(p[:, 0]) - a_)
        parts.append((pickets, c if not metal else (35, 35, 40), dict(spec=.6 if metal else mspec, rough=.3 if metal else mrough,
                                                                       tex=None if metal else mtex)))
    if kind == "lattice":
        def lat(p):
            u, v = p[:, 0] + p[:, 1], p[:, 0] - p[:, 1]
            s = Hh * .22
            d1 = np.abs(np.mod(u, s) - s / 2) - Hh * .02
            d2 = np.abs(np.mod(v, s) - s / 2) - Hh * .02
            dd = np.maximum(np.minimum(d1, d2), np.abs(p[:, 2] + pw * .4) - Hh * .015)
            return np.maximum(dd, _rect2(p[:, 0], p[:, 1] - Hh * .5, a_, Hh * .45)) * .7
        parts.append((lat, c, dict(spec=mspec, rough=mrough, tex=mtex)))
    return _wrap(parts, Hh * (1.18 if pil else 1.02), P.turn)


# ---------------------------------------------------------------- bridge
@family("bridge", aspect=lambda P: P.length / P.height, style="arch", length=40.0, height=10.0, spans=3, width=6.0,
        material="stone", turn=.35)
def f_bridge(P, col, inst=None):
    kind = (getattr(inst, "attrs", None) or {}).get("bridge_kind")   # language shift 2: rope / plank bridges
    if kind == "rope":
        return _rope_bridge(P, col)
    if kind == "plank":
        P = type(P)(P)
        P.update(style="beam", material="wood")
    mcol, mtex, mspec, mrough = _mat(P.material)
    c = col or mcol
    L, Hh, W = P.length / 2, P.height, P.width / 2
    n = max(1, int(P.spans))
    parts = []
    deck_y = Hh * (.55 if P.style == "suspension" else .78)
    if P.style == "arch":
        def body(p):
            dd = S.rbox(p, V(0, deck_y / 2 + .3, 0), (L, deck_y / 2 + .3, W), .1)
            sp = 2 * L / n
            cx = -L + (np.clip(np.floor((p[:, 0] + L) / sp), 0, n - 1) + .5) * sp
            r = sp * .4
            arch = np.sqrt((p[:, 0] - cx) ** 2 + (p[:, 1] - 0) ** 2) - r
            arch = np.minimum(arch, np.maximum(np.abs(p[:, 0] - cx) - r, p[:, 1]))
            return np.maximum(dd, -np.maximum(arch, np.abs(p[:, 2]) - W - 1))
        parts.append((body, c, dict(spec=mspec, rough=mrough, tex=mtex)))
        par = lambda p: S.rbox(p, V(0, deck_y + .9, 0), (L, .5, W), .05) if False else np.maximum(
            S.rbox(p, V(0, deck_y + 1.0, 0), (L, .5, W), .05), -S.rbox(p, V(0, deck_y + 1.0, 0), (L + 1, .6, W - .4)))
        parts.append((par, darker(c, .85), dict(spec=mspec, rough=mrough, tex=mtex)))
        top = deck_y + 1.6
    else:
        dc = col or ((170, 60, 45) if P.style == "suspension" else (150, 150, 150))
        parts.append((lambda p: S.rbox(p, V(0, deck_y, 0), (L, .6, W), .1), (120, 120, 125), dict(spec=.3, rough=.6)))
        if P.style == "beam":
            def piers(p):
                sp = 2 * L / n
                cx = -L + np.clip(np.round((p[:, 0] + L) / sp), 1, n - 1) * sp if n > 1 else 0 * p[:, 0]
                return S.rbox(np.stack([p[:, 0] - cx, p[:, 1], p[:, 2]], -1), V(0, deck_y / 2, 0), (.8, deck_y / 2, W * .8), .1)
            parts.append((piers, c, dict(spec=mspec, rough=mrough, tex=mtex)))
            parts.append((lambda p: np.maximum(S.rbox(p, V(0, deck_y + 1.0, 0), (L, .45, W), .05),
                                               -S.rbox(p, V(0, deck_y + 1.0, 0), (L + 1, .55, W - .2))), dc, dict(spec=.5, rough=.3)))
            top = deck_y + 1.5
        else:
            tx = L * .55
            th = Hh

            def towers(p):
                dd = None
                for sx in (-1, 1):
                    for sz in (-1, 1):
                        e_ = S.rbox(p, V(sx * tx, th / 2, sz * W), (.6, th / 2, .6), .1)
                        dd = e_ if dd is None else np.minimum(dd, e_)
                    dd = np.minimum(dd, S.rbox(p, V(sx * tx, th * .85, 0), (.5, .4, W), .1))
                    dd = np.minimum(dd, S.rbox(p, V(sx * tx, deck_y * .5, 0), (.5, .35, W), .1))
                return dd
            parts.append((towers, dc, dict(spec=.5, rough=.3)))

            def cables(p):
                x = p[:, 0]
                ax = np.abs(x)
                # main cable: parabola between tower tops, down to the deck mid-span; side spans run to the anchors
                yc = np.where(ax < tx, deck_y + 1 + (th - deck_y - 1) * (x / tx) ** 2,
                              th - (th - deck_y) * np.clip((ax - tx) / (L - tx), 0, 1))
                dd = None
                for sz in (-1, 1):
                    e_ = np.sqrt(((p[:, 1] - yc) * .7) ** 2 + (p[:, 2] - sz * W) ** 2) - .18
                    # hangers every 3 m
                    hx = np.abs(np.mod(x, 3.0) - 1.5) - .06
                    hang = np.maximum(np.maximum(hx, np.abs(p[:, 2] - sz * W) - .06), np.maximum(p[:, 1] - yc, deck_y - p[:, 1]))
                    e_ = np.minimum(e_, np.maximum(hang, ax - L))
                    dd = e_ if dd is None else np.minimum(dd, e_)
                return np.maximum(dd * .7, ax - L)
            parts.append((cables, dc, dict(spec=.5, rough=.3)))
            top = th
    return _wrap(parts, top, P.turn)


def _rope_bridge(P, col):
    """rule (language shift 2): a rope bridge = slats hung on a sagging curve between two post pairs, two hand ropes
    above sagging less, thin hangers from hand rope to deck. Open under the deck (nothing below but the gap)."""
    L, Hh, W = P.length / 2, P.height, 1.0
    wood = col or (150, 108, 66)
    rope = (196, 168, 118)
    deck0, sag = Hh * .7, Hh * .3
    rail = deck0 + 1.4

    def dy(x):
        return deck0 - sag * (1 - (x / L) ** 2)

    def slats(p):
        x = np.clip(p[:, 0], -L, L)
        q = np.stack([np.mod(p[:, 0] + .35, .7) - .35, p[:, 1] - dy(x), p[:, 2]], -1)
        return np.maximum(S.rbox(q, V(0, 0, 0), (.26, .06, W), .02), np.abs(p[:, 0]) - L)

    def ropes(p):
        x = np.clip(p[:, 0], -L, L)
        ry = rail - sag * .7 * (1 - (x / L) ** 2)
        dd = None
        for sz in (-1, 1):
            hand = np.sqrt((p[:, 1] - ry) ** 2 + (p[:, 2] - sz * W) ** 2) - .07
            low = np.sqrt((p[:, 1] - dy(x)) ** 2 + (p[:, 2] - sz * W) ** 2) - .06
            hx = np.abs(np.mod(p[:, 0], 2.5) - 1.25) - .03
            hang = np.maximum(np.maximum(hx, np.abs(p[:, 2] - sz * W) - .03), np.maximum(p[:, 1] - ry, dy(x) - p[:, 1]))
            e_ = np.minimum(np.minimum(hand, low), hang)
            dd = e_ if dd is None else np.minimum(dd, e_)
        return np.maximum(dd * .8, np.abs(p[:, 0]) - L)

    def posts(p):
        dd = None
        for sx in (-1, 1):
            for sz in (-1, 1):
                e_ = S.rbox(p, V(sx * L, (rail + .3) / 2, sz * W), (.18, (rail + .3) / 2, .18), .05)
                dd = e_ if dd is None else np.minimum(dd, e_)
        return dd
    parts = [(slats, wood, dict(spec=.2, rough=.7, tex="wood")), (ropes, rope, dict(spec=.1, rough=.9)),
             (posts, darker(wood, .8), dict(spec=.2, rough=.7, tex="wood"))]
    return _wrap(parts, Hh, P.turn)


# ---------------------------------------------------------------- monument
def _mon_aspect(P):
    return dict(arch=1.15, fountain=1.6, well=1.0, column=.32, obelisk=.24, statue=.45, slab=.75, cross=.6,
                bust=.6, pillar=.32, totem=.3).get(P.kind, .5) * P.wide


@family("monument", aspect=_mon_aspect, kind="column", material="stone", plinth=.12, wide=1.0, figure_col=None, turn=.4)
def f_monument(P, col, inst=None):
    """Height-1 model units directly. kind: column | obelisk | statue | bust | arch | fountain | well | slab | cross | totem"""
    mcol, mtex, mspec, mrough = _mat(P.material)
    c = col or mcol
    k = P.kind
    pl = P.plinth
    st = dict(spec=mspec, rough=mrough, tex=mtex)
    parts = []
    if k in ("column", "pillar"):
        prof = [(.15, 0), (.15, pl), (.1, pl + .02), (.085, pl + .04), (.075, .9), (.1, .92), (.13, .95), (.13, 1.0)]

        def col_(p):
            th = np.arctan2(p[:, 2], p[:, 0])
            return S.lathe(p, prof) + .006 * np.cos(th * 16) * ((p[:, 1] > pl + .05) & (p[:, 1] < .89))
        parts.append((col_, c, st))
        parts.append((lambda p: S.rbox(p, V(0, pl / 2, 0), (.16, pl / 2, .16), .01), darker(c, .9), st))
    elif k == "obelisk":
        def ob(p):
            y = p[:, 1] - pl
            hw = .085 - .03 * np.clip(y / .82, 0, 1)
            dd = np.maximum(np.maximum(np.abs(p[:, 0]), np.abs(p[:, 2])) - hw, np.maximum(-y, y - .82)) * .9
            q = p - V(0, pl + .82, 0)
            pyr = (np.maximum(np.abs(q[:, 0]), np.abs(q[:, 2])) * .055 / .055 + q[:, 1] * .055 / .08 - .055) * .55
            return np.minimum(dd, np.maximum(pyr, -q[:, 1]))
        parts.append((ob, c, st))
        parts.append((lambda p: S.rbox(p, V(0, pl / 2, 0), (.12, pl / 2, .12), .01), darker(c, .85), st))
    elif k in ("statue", "bust"):
        fc = tuple(P.figure_col) if P.figure_col else (col or _mat("bronze")[0])
        pc = _mat("stone")[0] if P.figure_col or not col else darker(col, .8)
        ph = .3 if k == "statue" else .45
        parts.append((lambda p: np.minimum(S.rbox(p, V(0, ph / 2, 0), (.17, ph / 2, .17), .01),
                                           S.rbox(p, V(0, ph - .02, 0), (.2, .025, .2), .01)), pc, dict(rough=.7, tex="stone")))
        y0 = ph
        if k == "statue":
            s = (1 - y0) / 1.0

            def fig(p):
                q = p - V(0, y0, 0)
                dd = S.capsule(q, (-.04 * s, .02 * s, 0), (-.035 * s, .4 * s, 0), .045 * s)        # legs
                dd = np.minimum(dd, S.capsule(q, (.04 * s, .02 * s, 0), (.035 * s, .4 * s, 0), .045 * s))
                dd = S.smin(dd, S.ellipsoid(q, V(0, .55 * s, 0), V(.1 * s, .17 * s, .07 * s)), .03 * s)   # torso
                dd = S.smin(dd, S.sphere(q, V(0, .8 * s, 0), .07 * s), .02 * s)                       # head
                dd = np.minimum(dd, S.capsule(q, (-.1 * s, .66 * s, 0), (-.14 * s, .42 * s, 0), .032 * s))   # arm down
                dd = np.minimum(dd, S.capsule(q, (.1 * s, .66 * s, 0), (.17 * s, .9 * s, 0), .032 * s))       # arm raised
                dd = np.minimum(dd, S.lathe(q, [(.13 * s, 0), (.13 * s, .025 * s)]))                         # base disc
                return dd
            parts.append((fig, fc, dict(spec=.6, rough=.3)))
        else:
            def bust(p):
                q = p - V(0, y0, 0)
                dd = S.ellipsoid(q, V(0, .12, 0), V(.17, .13, .1))
                dd = S.smin(dd, S.capsule(q, (0, .22, 0), (0, .3, 0), .055), .03)
                return S.smin(dd, S.ellipsoid(q, V(0, .4, -.01), V(.1, .13, .11)), .03)
            parts.append((bust, fc, dict(spec=.5, rough=.35)))
    elif k == "arch":
        W = .5 * P.wide

        def arch(p):
            dd = S.rbox(p, V(0, .45, 0), (W, .45, .12), .01)
            dd = np.minimum(dd, S.rbox(p, V(0, .95, 0), (W + .02, .05, .14), .01))
            hole = np.minimum(S.rbox(p, V(0, .25, 0), (.17, .25, .3)), S.cylinder(p[:, [0, 2, 1]], V(0, 0, .5), .17, .3))
            return np.maximum(dd, -hole)
        parts.append((arch, c, st))
        parts.append((lambda p: np.minimum.reduce([S.cylinder(p, V(sx, .4, -.13), .03, .4) for sx in (-.36 * W / .5, .36 * W / .5)]),
                      _lighter(c, .2), st))
    elif k == "fountain":
        st2 = dict(rough=.6, tex="stone")
        parts.append((lambda p: S.lathe(p, [(.78, 0), (.8, .14), (.72, .16), (.72, .1), (0, .1)]), c, st2))
        parts.append((lambda p: S.lathe(p, [(.07, 0), (.06, .55), (.36, .58), (.38, .64), (.33, .64), (.0, .6)]), c, st2))
        parts.append((lambda p: np.minimum(S.lathe(p, [(.05, .6), (.04, .82), (.17, .84), (.18, .88), (0, .87)]),
                                           S.sphere(p, V(0, .95, 0), .05)), c, st2))
        water = (120, 175, 215)
        parts.append((lambda p: np.minimum(S.cylinder(p, V(0, .12, 0), .72, .015),
                                           np.minimum(S.cylinder(p, V(0, .615, 0), .33, .012),
                                                      S.lathe(p, [(.025, .88), (.012, 1.0), (.0, 1.0)]))), water, dict(spec=.95, rough=.05)))
    elif k == "well":
        st2 = dict(rough=.8, tex="stone")
        parts.append((lambda p: np.maximum(S.cylinder(p, V(0, .17, 0), .36, .17, .02), -S.cylinder(p, V(0, .2, 0), .29, .2)), c, st2))
        wood = (130, 88, 55)
        parts.append((lambda p: np.minimum(np.minimum(S.rbox(p, V(-.33, .45, 0), (.03, .45, .03)), S.rbox(p, V(.33, .45, 0), (.03, .45, .03))),
                                           S.capsule(p, (-.33, .62, 0), (.33, .62, 0), .025)), wood, dict(tex="wood")))
        parts.append((lambda p: np.maximum(_prism(p, "x", .78, .32, .24, .44), -_prism(p, "x", .74, .28, .22, .5)), (150, 65, 50), dict(tex="tiles", rough=.7)))
        parts.append((lambda p: S.lathe(p, [(.055, .4), (.07, .52), (0, .52)], (.0, 0, -.0)), (110, 80, 55), dict(tex="wood")))
        parts.append((lambda p: S.cylinder(p, V(0, .55, 0), .008, .07), (60, 60, 60), {}))
    elif k == "slab":
        def slab(p):
            dd = np.minimum(S.rbox(p, V(0, .35, 0), (.32, .35, .07), .02),
                            S.cylinder(p[:, [0, 2, 1]], V(0, 0, .7), .32, .07, .02))
            return dd
        parts.append((slab, c, st))
        parts.append((lambda p: S.rbox(p, V(0, .04, 0), (.37, .04, .12), .01), darker(c, .85), st))
    elif k == "cross":
        parts.append((lambda p: np.minimum(S.rbox(p, V(0, .5, 0), (.07, .5, .07), .01), S.rbox(p, V(0, .7, 0), (.3, .07, .07), .01)), c, st))
    elif k == "totem":
        cols = [(180, 60, 45), (40, 90, 120), (220, 180, 70)]

        def tot(p):
            return S.cylinder(p, V(0, .5, 0), .13, .5, .02)
        parts.append((tot, col or (150, 100, 60), dict(tex="wood", pat=("bands", cols[0], .5))))
        parts.append((lambda p: np.minimum(S.ellipsoid(p, V(0, .82, -.05), V(.3, .05, .1)), S.ellipsoid(p, V(0, .35, -.12), V(.06, .06, .06))),
                      cols[1], dict(rough=.6)))
    return _wrap(parts, 1.0, P.turn)


# ================================================================= taxonomy
def taxon(*keys, **kw):
    """rule: the default colour (a fact the pixel renderer also uses) follows the material (or the roof material for
    wall-less things like tents and pyramids), so a taxon that changes material changes what its children inherit"""
    if "color" not in kw:
        if kw.get("col_to") == "roof" and kw.get("roof_col"):
            kw["color"] = kw["roof_col"]
        elif kw.get("material") and kw.get("col_to") != "roof":
            kw["color"] = _mat(kw["material"])[0]
    _taxon(*keys, **kw)


# rule: everything under structure.n.01 is drawn as a building unless a deeper branch says otherwise
taxon("structure.n.01", family="building", height=8.0, setting="field", w=9, d=7, storeys=2, roof="gable")
taxon("building.n.01", family="building", height=10.0, setting="street", w=14, d=10, storeys=3, roof="flat", win_cols=5,
      material="concrete", door_shape="rect", turn=.0)
taxon("house.n.01", "dwelling.n.01", "housing.n.01", height=7.0, setting="field", w=10, d=8, storeys=2, roof="gable",
      material="plaster", win_cols=3, chimney=1, turn=.5)
taxon("mansion.n.02", height=14, w=22, d=12, storeys=3, roof="hip", win_cols=7, columns=4, plinth=.8, material="stone", chimney=1)
taxon("palace.n.01", height=20, w=34, d=16, storeys=3, storey_h=4, roof="hip", pitch=.35, win_cols=11, win_shape="arch",
      columns=6, plinth=1.2, drum=2.0, material="sandstone", roof_col=(90, 120, 130), chimney=0, setting="field")
taxon("castle", "castle.n.02", family="building", height=22, setting="field", w=20, d=16, storeys=3, storey_h=4,
      material="stone", roof="crenel", towers="corners", tower_r=2.6, tower_h=1.5, tower_roof="cone", tower_roof_col=(70, 80, 120),
      win_cols=3, win_shape="arch", win_w=.25, win_col=DARK, side_windows=1, door_shape="arch", door_w=2.5, door_h=4,
      chimney=0, finial="flag", finial_col=(200, 40, 40), turn=.5)
taxon("bungalow.n.01", "cottage.n.01", "cottage", height=5.5, w=9, d=7, storeys=1, roof="gable", pitch=.9, win_cols=2,
      material="plaster", chimney=1)
taxon("cottage", roof="thatch", roof_mat="thatch", overhang=.8)
taxon("cabin", "log_cabin.n.01", "cabin.n.01", family="building", height=4.5, setting="field", w=8, d=6, storeys=1,
      roof="gable", material="logs", roof_col=(95, 70, 50), roof_mat="wood", win_cols=2, chimney=1, turn=.5)
taxon("hut.n.01", "hovel.n.01", "shanty.n.01", "hut", height=3.2, setting="field", shape="round", w=5, storeys=1,
      storey_h=2.0, roof="thatch", roof_mat="thatch", material="mud", win_cols=0, door_w=.9, door_h=1.6, chimney=0, overhang=.6, turn=.4)
taxon("shelter.n.01", height=3.5, w=6, d=5, storeys=1, roof="gable", material="wood", win_cols=1, chimney=0, setting="field", turn=.5)
taxon("tent.n.01", "tent", family="building", height=2.4, setting="field", w=3.2, d=4.0, storeys=0, roof="gable", ridge="z",
      pitch=1.3, overhang=0, col_to="roof", roof_mat="canvas", roof_col=(220, 120, 50), door_any=1, door_shape="flap",
      door_w=1.2, door_h=1.7, door_col=(60, 45, 35), win_cols=0, chimney=0, turn=.6)
taxon("tepee.n.01", "wigwam.n.01", "yurt.n.01", shape="round", w=4, storeys=0, roof="cone", pitch=1.6, roof_col=(215, 195, 160), height=4)
taxon("yurt.n.01", storeys=1, storey_h=1.8, roof="dome", pitch=.45, material="canvas", col_to="walls", win_cols=0, height=3)
taxon("igloo.n.01", "igloo", family="building", height=2.2, setting="snow", shape="round", w=4.4, storeys=0, roof="dome",
      pitch=1.0, overhang=0, col_to="roof", roof_mat="snow", roof_col=(238, 244, 250), door_any=1, door_shape="arch",
      door_w=1.1, door_h=1.3, door_col=(70, 90, 110), win_cols=0, turn=.4)
taxon("barn.n.01", "barn", family="building", height=9, setting="field", w=12, d=16, storeys=2, storey_h=3.4, roof="gable",
      ridge="z", pitch=.85, material="wood", color=(165, 42, 36), roof_col=(70, 70, 75), win_cols=1, win_w=.35, win_col=(240, 236, 225),
      side_windows=0, door_w=4.5, door_h=4.5, door_col=(240, 236, 225), chimney=0, turn=.55)
taxon("farm_building.n.01", "outbuilding.n.01", height=5, setting="field", w=8, d=10, storeys=1, storey_h=3.2, roof="gable",
      material="wood", win_cols=1, chimney=0, turn=.5)
taxon("shed.n.01", "shed", height=2.8, w=3.5, d=3, storeys=1, storey_h=2.2, roof="gable", pitch=.5, material="wood",
      win_cols=1, chimney=0, door_w=1.0, door_h=1.9)
taxon("garage.n.01", height=3.5, setting="street", w=6, d=6, storeys=1, storey_h=2.8, roof="gable", pitch=.4, material="plaster",
      win_cols=0, door_w=4.6, door_h=2.3, door_col=(225, 225, 228), turn=.5)
taxon("greenhouse.n.01", "greenhouse", family="building", height=4, setting="field", w=10, d=6, storeys=1, storey_h=2.8,
      roof="gable", pitch=.55, material="metal", color=(235, 238, 240), roof_mat="glass", roof_col=(170, 210, 225),
      win_cols=8, win_w=.88, win_h=.88, win_col=(175, 215, 228), door_w=1.2, door_col=(175, 215, 228), overhang=.05, turn=.5)
taxon("smokehouse.n.01", "house.n.12", setting="field", turn=.5, height=4, w=4, d=4, storeys=1, roof="gable", material="wood", chimney=1, win_cols=0)
taxon("place_of_worship.n.01", family="building", height=22, setting="field", material="stone", w=12, d=24, storeys=3, storey_h=4,
      roof="gable", ridge="z", pitch=1.1, win_cols=1, win_shape="arch", win_w=.5, win_h=.7, win_col=(120, 150, 200),
      side_windows=1, door_shape="arch", door_w=2.2, door_h=4, chimney=0, turn=.6)
taxon("church.n.02", "church", "chapel.n.01", towers="end", tower_shape="square", tower_r=2.2, tower_h=1.9, tower_roof="spire",
      finial="cross", finial_col=(210, 180, 80), ridge="x", w=22, d=11, win_cols=4, door_x=0.0, height=26)
taxon("chapel.n.01", w=12, d=8, storeys=2, height=14, tower_h=1.6)
taxon("cathedral.n.01", "cathedral", w=30, d=16, storeys=4, storey_h=5, ridge="z", towers="front", tower_shape="square", tower_r=3.0,
      tower_h=2.0, tower_roof="spire", win_cols=1, win_shape="round", win_w=.6, win_h=.6, finial="cross", height=55)
taxon("mosque.n.01", "mosque", family="building", material="plaster", color=(240, 232, 215), w=18, d=18, storeys=2, storey_h=4,
      roof="dome", drum=2.5, dome_r=.7, pitch=1.15, roof_col=(70, 140, 130), towers="minarets", tower_r=1.0, tower_h=3.0,
      tower_roof="cone", tower_balcony=1, finial="crescent", finial_col=(220, 185, 70), win_cols=4, win_shape="arch",
      door_shape="arch", side_windows=1, height=35, ridge="x", turn=.4)
taxon("synagogue.n.01", roof="dome", drum=2.0, ridge="x", w=18, d=14, storeys=3, win_cols=4, pitch=.9, roof_col=(90, 120, 150),
      finial="ball", towers="front", tower_shape="square", tower_r=1.8, tower_h=1.25, tower_roof="dome", height=22)
taxon("temple.n.01", "temple.n.03", "temple", family="building", material="marble", w=18, d=26, storeys=2, storey_h=4.5,
      plinth=1.5, columns=6, colonnade="around", roof="gable", ridge="z", pitch=.32, overhang=.3, roof_mat="marble", win_cols=0,
      door=0, towers=None, finial=None, height=14, turn=.55)
taxon("pagoda.n.01", "pagoda", family="building", material="plaster", color=(200, 60, 45), w=10, d=10, storeys=5, storey_h=3.2,
      roof="pagoda", tiers=5, roof_col=(60, 70, 65), win_cols=1, win_w=.4, win_col=DARK, side_windows=1, door=1, towers=None,
      finial="spike", finial_col=(210, 170, 70), height=30, ridge="x", turn=.4, columns=0, plinth=.8, door_shape="rect")
taxon("shrine.n.01", w=6, d=6, storeys=1, roof="hip", pitch=.6, height=5)
taxon("tower.n.01", "tower", family="building", setting="field", shape="round", w=6, storeys=7, storey_h=3, material="stone",
      roof="crenel", win_cols=1, win_w=.3, win_shape="arch", win_col=DARK, door_shape="arch", height=24, turn=.3)
taxon("minaret.n.01", "minaret", shape="round", w=4, storeys=10, storey_h=3, taper=.15, material="plaster", color=(240, 234, 220),
      roof="cone", pitch=2.2, roof_col=(70, 140, 130), balcony=.82, win_cols=1, win_w=.25, win_shape="arch", win_col=DARK,
      finial="crescent", finial_col=(220, 185, 70), door=1, door_w=.9, height=32)
taxon("bell_tower.n.01", "campanile.n.01", "clock_tower.n.01", "steeple.n.01", "belfry", "spire.n.01", shape="box", w=8, d=8,
      storeys=7, storey_h=3.5, material="brick", roof="pyramid", pitch=1.6, roof_col=(70, 80, 95), win_cols=1, win_w=.45,
      win_shape="arch", win_col=DARK, side_windows=1, door_shape="arch", height=30, finial="cross")
taxon("clock_tower.n.01", "clock tower", material="stone", finial="spike", roof_col=(60, 100, 90))
taxon("steeple.n.01", "spire.n.01", roof="spire", pitch=4, material="plaster", color=(240, 238, 232), storeys=5, height=28)
taxon("beacon.n.03", "lighthouse", family="building", shape="round", w=6, storeys=8, storey_h=3, taper=.3, material="plaster",
      color=(245, 245, 240), bands=(200, 40, 40), band_scale=.35, roof="lantern", roof_col=(200, 40, 40), win_cols=1,
      win_w=.3, win_h=.4, plinth=1.2, plinth_out=1.0, door_w=1.0, height=30, setting="beach", turn=.3)
taxon("water_tower.n.01", shape="round", w=8, storeys=1, storey_h=5, roof="cone", pitch=.45, material="metal", win_cols=0, door=0,
      plinth=0, open=4, height=20)
taxon("silo.n.01", family="building", shape="round", w=6, storeys=6, storey_h=3, material="metal", roof="dome", pitch=.6,
      win_cols=0, door=0, height=20, setting="field")
taxon("skyscraper.n.01", "skyscraper", family="building", setting="street", w=24, d=24, storeys=36, storey_h=3.6, roof="flat",
      material="glass", color=(105, 140, 170), win_cols=8, win_w=.6, win_h=.55, win_col=(190, 215, 235), side_windows=1,
      door=1, door_w=3, height=130, turn=.45, row="back")
taxon("office_building.n.01", "apartment_building.n.01", "tower_block.n.01", "office", "headquarters.n.01", family="building",
      setting="street", w=20, d=14, storeys=8, storey_h=3.4, roof="flat", material="concrete", win_cols=7, win_w=.62, height=28, turn=.45)
taxon("apartment_building.n.01", "tower_block.n.01", material="brick", win_cols=6, win_w=.45)
taxon("medical_building.n.01", "hospital.n.01", "hospital", "institution.n.02", "school.n.02", "school", "government_building.n.01",
      family="building", setting="street", w=30, d=14, storeys=4, storey_h=3.5, roof="flat", material="concrete",
      color=(232, 230, 224), win_cols=9, win_w=.55, door_w=3, height=15, turn=.45)
taxon("hospital.n.01", "hospital", finial="cross", finial_col=(210, 35, 35), finial_main=1, roof="flat")
taxon("school.n.02", "school", "schoolhouse.n.01", material="brick", storeys=2, w=26, roof="hip", pitch=.25, towers="center",
      tower_shape="square", tower_r=1.6, tower_h=1.35, tower_roof="pyramid", height=12)
taxon("schoolhouse.n.01", w=12, d=8, storeys=1, storey_h=3.6, roof="gable", towers="center", tower_h=1.6, height=9)
taxon("station.n.01", "train_station.n.01", "railway_station", family="building", setting="street", w=34, d=14, storeys=2, storey_h=5,
      roof="gable", pitch=.35, material="brick", win_cols=7, win_shape="arch", win_w=.55, towers="side", tower_shape="square",
      tower_r=2.2, tower_h=1.9, tower_roof="pyramid", finial="ball", height=22, turn=.45)
taxon("facility.n.01", "depository.n.01", "storehouse.n.01", "warehouse.n.01", family="building", setting="field", w=24, d=14,
      storeys=2, storey_h=4, roof="gable", pitch=.3, material="metal", color=(170, 175, 180), win_cols=4, win_h=.3, door_w=4.5,
      door_h=4, door_col=(200, 200, 205), height=9, turn=.45)
taxon("establishment.n.04", "place_of_business.n.01", "mercantile_establishment.n.01", "restaurant.n.01", "tavern.n.01",
      "shop.n.01", "store", "cafe.n.01", family="building", setting="street", w=10, d=10, storeys=2, storey_h=3.3, roof="flat",
      material="brick", win_cols=3, shop=1, awning=(40, 120, 80), door_x=.55, height=8, turn=.0)
taxon("tavern.n.01", "inn.n.01", "pub", roof="gable", material="plaster", awning=None, shop=0, chimney=1, win_cols=3)
taxon("country_store.n.01", roof="gable", ridge="z", material="wood", awning=(160, 40, 40))
taxon("prison.n.01", "correctional_institution.n.01", w=28, d=20, storeys=3, material="stone", roof="crenel", towers="corners",
      tower_shape="square", tower_r=1.8, tower_h=1.35, tower_roof="flat", shop=0, awning=None, win_cols=10, win_w=.2, win_h=.4,
      win_col=DARK, door_x=0.0, height=14, setting="field")
taxon("hotel.n.01", "hotel", w=22, d=14, storeys=7, roof="flat", win_cols=8, material="plaster", awning=(150, 30, 40), shop=0, height=25)
taxon("library.n.05", "museum.n.01", "museum", "courthouse.n.01", "capitol.n.01", "bank.n.09", "theater.n.01", "roman_building.n.01",
      family="building", setting="street", material="marble", w=30, d=18, storeys=2, storey_h=5, plinth=1.6, columns=6,
      roof="flat", win_cols=6, win_w=.4, win_h=.6, door_w=2.5, door_h=4, height=16, turn=.4, shop=0, awning=None)
taxon("capitol.n.01", roof="dome", drum=4, dome_r=.55, pitch=1.2, finial="spike", height=40, roof_col=(235, 235, 230))
taxon("observatory.n.01", "planetarium.n.01", "observation_dome.n.01", shape="round", w=12, storeys=2, roof="dome", pitch=.95,
      roof_col=(215, 220, 225), roof_mat="metal", material="plaster", win_cols=2, height=12)
taxon("rotunda.n.01", shape="round", w=16, storeys=2, roof="dome", pitch=.7, columns=0, material="marble", height=16)
taxon("stadium.n.01", "arena.n.03", family="building", shape="round", w=80, storeys=4, storey_h=5, taper=-.08, roof="flat",
      material="concrete", win_cols=10, win_w=.85, win_h=.35, win_col=(70, 75, 85), door=0, height=25, setting="field")
taxon("building_complex.n.01", "plant.n.01", "factory.n.01", "factory", "works.n.01", family="building", setting="field",
      w=28, d=16, storeys=2, storey_h=4, roof="sawtooth", pitch=.5, material="brick", win_cols=6, win_w=.6, stacks=2,
      chimney=0, door_w=4, door_h=4, height=22, turn=.45)
taxon("mill.n.04", "windmill.n.01", "windmill", family="building", setting="field", shape="round", w=6, storeys=4, storey_h=3,
      taper=.28, material="plaster", color=(235, 228, 215), roof="cone", pitch=1.0, roof_col=(110, 80, 60), win_cols=1,
      win_w=.25, win_col=DARK, door_w=1.1, sails=10.0, height=20, turn=.15)
taxon("gazebo.n.01", "gazebo", "bandstand.n.01", "pavilion.n.02", "pergola.n.01", family="building", setting="field", shape="round",
      w=6, storeys=1, storey_h=2.6, plinth=.5, material="wood", color=(242, 240, 235), roof="cone", pitch=.7, roof_col=(120, 70, 55),
      open=8, win_cols=0, door=0, finial="ball", finial_col=(240, 240, 235), height=5.5, turn=.3)
taxon("cabana.n.01", shape="box", open=4, w=4, d=4, storeys=1, storey_h=2.2, plinth=0, roof="gable", ridge="z", pitch=.6,
      roof_mat="canvas", roof_col=(240, 240, 235), finial=None, height=3.5, color=(150, 110, 70), door=0, door_any=0)
taxon("carport.n.01", shape="box", open=4, w=6, d=6, storeys=1, storey_h=2.4, roof="flat", win_cols=0, door=0, height=3)
taxon("pyramid.n.01", "pyramid", family="building", setting="field", storeys=0, w=24, d=24, roof="pyramid", pitch=.95,
      col_to="roof", roof_mat="sandstone", roof_col=(214, 186, 136), overhang=0, win_cols=0, door=0, height=20, turn=.6)
taxon("defensive_structure.n.01", "fortress.n.01", "fort.n.01", "stronghold.n.01", family="building", setting="field",
      material="stone", w=24, d=20, storeys=2, storey_h=4, roof="crenel", towers="corners", tower_shape="round", tower_r=3,
      tower_h=1.45, tower_roof="crenel", win_cols=3, win_w=.15, win_col=DARK, door_shape="arch", door_w=3, door_h=4.5, height=14, turn=.5)
taxon("keep.n.02", "dungeon", w=12, d=12, storeys=5, roof="crenel", towers="corners", tower_shape="square", tower_r=1.5,
      tower_h=1.12, tower_roof="crenel", height=22)
taxon("area.n.05", "room.n.01", family="building", setting="field", w=6, d=6, storeys=1, roof="flat", material="plaster",
      win_cols=2, height=4, turn=.5)
taxon("cookhouse.n.02", "bathhouse.n.01", "clubhouse.n.01", "rest_house.n.01", height=5, w=10, d=8, storeys=1, storey_h=3.4,
      roof="gable", material="wood", win_cols=3)
taxon("feedlot.n.01", "abattoir.n.01", "packinghouse.n.01", height=6, w=20, d=10, storeys=1, storey_h=4, roof="gable", pitch=.35,
      material="metal", color=(190, 190, 185), win_cols=4, setting="field", turn=.5)
taxon("hall.n.12", "hall.n.13", "center.n.03", "conference_center.n.01", "dormitory.n.01", "student_union.n.01",
      material="brick", storeys=3, roof="hip", pitch=.3, win_cols=7, w=24)
taxon("mausoleum.n.01", "tomb.n.01", "mausoleum", family="building", setting="field", material="marble", w=8, d=10, storeys=1,
      storey_h=4, plinth=1.0, columns=4, colonnade="front", portico_d=2.0, roof="gable", ridge="z", pitch=.3, win_cols=0,
      door_shape="rect", door_col=(60, 60, 65), chimney=0, height=7, turn=.5)
taxon("ruin.n.02", "ruins", material="stone", roof="none", storeys=2, win_cols=3, win_col=DARK, win_shape="arch", columns=0)
taxon("aviary.n.01", shape="round", w=6, storeys=1, open=10, roof="dome", pitch=.8, material="metal", height=5)

# small structures / barriers
taxon("barrier.n.01", "obstruction.n.01", "fence.n.01", "fence", family="barrier", height=1.2, setting="field", kind="picket",
      material="wood", color=(240, 238, 230), length=4, posts=4)
taxon("picket_fence.n.01", "picket fence", kind="picket", color=(245, 245, 240))
taxon("rail_fence.n.01", "split-rail_fence.n.01", "rail fence", kind="rail", rails=2, color=(130, 92, 60), material="logs", posts=4)
taxon("railing.n.01", "railing", "banister.n.02", "balustrade.n.01", kind="bars", rails=2, pointed=0, color=(40, 40, 45),
      material="metal", height=1.0)
taxon("barricade", "roadblock.n.02", kind="rail", rails=3, color=(230, 120, 40), material="wood", height=1.1, length=3, posts=2,
      setting="street")
taxon("movable_barrier.n.01", "gate.n.01", "gate", family="barrier", kind="gate", posts=2, length=4, height=2.4, material="metal",
      color=(35, 35, 40))
taxon("wall.n.01", "partition.n.01", "wall", family="barrier", kind="solid", material="brick", height=2.0, length=6)
taxon("stone_wall.n.01", "stone wall", "rampart.n.01", "bulwark.n.02", "seawall.n.01", "breakwater.n.01", "dam.n.01", "dike.n.01",
      "embankment.n.01", kind="solid", material="stone", length=8, height=2.5)
taxon("dam.n.01", "dam", material="concrete", height=30, length=60, setting="water", row="back")
taxon("framework.n.03", "supporting_structure.n.01", "trellis.n.01", "clotheshorse.n.01", "grate.n.03", "grating.n.01",
      family="barrier", kind="lattice", material="wood", height=1.6, length=2.4, posts=2, color=(185, 150, 110), setting="field")
taxon("screen.n.04", "screen.n.03", family="barrier", kind="lattice", height=1.7, length=2, posts=3, setting="room")
taxon("bridge.n.01", "bridge", family="bridge", style="arch", height=10, setting="water", row="back", spans=3, length=40)
taxon("suspension_bridge.n.01", "suspension bridge", "golden gate bridge", style="suspension", height=30, length=120, spans=1, width=8,
      color=(190, 70, 50))
taxon("viaduct.n.01", "aqueduct.n.01", style="arch", spans=5, length=60, height=18)
taxon("overpass.n.01", "trestle_bridge.n.01", "footbridge.n.01", "drawbridge.n.01", style="beam", spans=3, height=8, material="concrete")
taxon("footbridge.n.01", "footbridge", style="arch", spans=1, length=12, height=4, material="wood", width=2)

taxon("memorial.n.03", "monument", "monument.n.01", family="monument", kind="obelisk", material="stone", height=12, setting="field")
taxon("column.n.06", "column.n.07", "pillar.n.01", "column", "pillar", family="monument", kind="column", material="marble", height=6,
      setting="field")
taxon("obelisk.n.01", "obelisk", "needle", kind="obelisk", material="sandstone", height=20)
taxon("statue.n.01", "statue", "sculpture.n.01", "figurine.n.01", "statuette.n.01", "bronze.n.02", family="monument", kind="statue",
      height=4, setting="field")
taxon("figurine.n.01", "statuette.n.01", height=.25, setting="table")
taxon("bust.n.03", "bust", kind="bust", height=.7, setting="room", material="marble", figure_col=(238, 236, 230))
taxon("triumphal_arch.n.01", "arch.n.04", "arch", "archway.n.01", "gateway.n.01", family="monument", kind="arch", material="stone",
      height=12, setting="field", wide=1.0)
taxon("fountain.n.01", "fountain", family="monument", kind="fountain", material="stone", height=2.5, setting="field")
taxon("well.n.01", "wellhead.n.02", "well", family="monument", kind="well", material="stone", height=2.6, setting="field")
taxon("gravestone.n.01", "headstone.n.01", "tombstone", "memorial_stone", "plaque", "brass.n.07", family="monument", kind="slab",
      material="stone", height=1.0, setting="field")
taxon("cross.n.01", "crucifix.n.01", family="monument", kind="cross", material="wood", height=2.5, setting="field")
taxon("totem_pole.n.01", "totem pole", family="monument", kind="totem", height=8, setting="field")
taxon("stele.n.02", "megalith.n.01", "menhir.n.01", family="monument", kind="slab", material="stone", height=3)
taxon("pedestal.n.01", "plinth.n.01", family="monument", kind="column", height=1.5)
taxon("roof.n.01", "roof", family="building", setting="field", storeys=0, w=8, d=6, roof="gable", pitch=.7, col_to="roof",
      roof_col=(170, 70, 55), win_cols=0, door=0, chimney=1, overhang=.3, height=3, turn=.5)
taxon("post.n.04", "gatepost.n.01", "fencepost", "newel_post.n.01", family="monument", kind="pillar", material="wood", plinth=0.0,
      height=1.5, setting="field")
