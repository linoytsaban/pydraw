"""figure.face_draw: the faces lane's expression / age marks drawn in each style's own primitives (wave 20).

Each style keeps its face model; the hooks (one guarded call per style, knob fx_face) hand this module the style's
canvas and frame, and the marks are drawn LAST over that style's features (WAVE20 method step 6-7):
  ink_extras(ip)        InkPortrait after its mouth(): open mouth (a designed black), teeth as paper, creases, tears
  (anime / pixel / paint adapters below)
Geometry comes from figure.face (ew units) and figure.face_apply (the kit layout).
"""
import math
import numpy as np
from . import face as F


def _ramp(a, b):
    return np.linspace(a, b, 2)


# ------------------------------------------------------------------------------------------------------------- ink
def ink_extras(ip):
    """ip = style_ink.InkPortrait (after eye/brows/nose/mouth). The opening of an open mouth is a spotted black (pen)
    or a dense tone (pencil / charcoal); upper teeth are paper with a soft lower edge (human-058: no lines between
    teeth, they stop short of the corners); the lower lip gets one shadow stroke; creases are thin, light strokes
    (human-061: delicate shadow lines, never the darkest marks)."""
    from .style_ink import poly_mask, spline
    L = ip.L
    sp = getattr(L, "fx", None)
    if sp is None:
        return
    pen, sc = ip.pen, ip.s
    ew = float(getattr(L, "fx_ew", 20.0))
    g = L.mouth.get("fx")
    if g is not None and g["kind"] == "open":
        op = np.asarray(g["open_poly"], float)
        pen.fill(op, 0.93 if ip.medium == "pen" else 0.8)
        m_open = poly_mask(op, ip.W, ip.H)
        pen.erase(m_open & ~ip.face_m, keep=0.0)          # the far corner tucks behind the far cheek (human-335)
        for key, keep in (("tongue", 0.55), ("teeth_up", 0.0), ("teeth_lo", 0.0)):
            P = g.get(key)
            if P is None:
                continue
            m = poly_mask(np.asarray(P, float), ip.W, ip.H) & m_open
            pen.erase(m, keep=keep)
            if key.startswith("teeth"):
                Q = np.asarray(P, float)
                half = len(Q) // 2
                edge = Q[half:] if key == "teeth_up" else Q[:half]
                pen.stroke(spline(edge, step=1.0), 0.6, "swell", 0.35)
        top, bot = np.asarray(g["top"], float), np.asarray(g["bot"], float)
        pen.stroke(spline(top, step=1.0), 1.6 * ip.acc, "ends", 0.95)
        pen.stroke(spline(bot, step=1.0)[2:-2], 1.0, "swell", 0.7)
        lo = np.asarray(g["lip_lo"], float)
        n = len(lo) // 2
        pen.stroke(spline(lo[n:][::-1], step=1.0)[3:-3] + np.array([0, 1.0 * sc]), 0.8, "swell", 0.5)
    for c in L.creases:
        _ink_crease(ip, c, ew)


def _ink_crease(ip, c, ew):
    from .style_ink import spline
    pen, sc = ip.pen, ip.s
    P = np.asarray(c["pts"], float)
    s = c["s"]
    if c["kind"] == "flush":
        return
    if c["kind"] == "tear":
        if len(P) < 2:
            return
        Q = spline(P, step=1.0)
        pen.stroke(Q, 0.7, "swell", 0.45 + 0.3 * s)
        e = Q[-1]
        r = 0.09 * ew
        a = np.linspace(0, 2 * np.pi, 14)
        drop = np.stack([e[0] + r * np.cos(a) * 0.8, e[1] + r * 0.4 + r * np.sin(a)], 1)
        drop[:3, 1] -= r * 0.6
        pen.stroke(drop, 0.8, "even", 0.6 + 0.3 * s)
        return
    if len(P) < 2:
        return
    Q = spline(P, step=1.0)
    w = (0.55 + 0.55 * s) if c["kind"] in ("nasolabial", "glabella", "nose_root", "dimple", "corner") else (0.45 + 0.4 * s)
    pen.stroke(Q, w, "swell", 0.35 + 0.45 * s)


# ----------------------------------------------------------------------------------------------------------- pixel
def pixel_features(G, L, light, pal_keys=None):
    """style_pixel hook: the module's own draw_features runs first (nose, ears, freckles, sizes), then the eye, brow
    and mouth zones go back to the pre-feature skin / beard and are redrawn from the expression spec as glyphs sized
    for the pixel grid (human-305: inner brow, upper-lid arc and mouth corners survive to the last pixel)."""
    from . import style_pixel as X
    sp = getattr(L.get("kit"), "fx", None)
    before = G.a.copy()
    info = X.draw_features(G, L, light, pal_keys)
    if sp is None:
        return info
    p = sp.p if (F.active("fx_expr") and not sp.neutral) else dict(F._N)
    ap = sp.age_p if F.active("fx_age") else None
    row, eyes = info["row"], info["eyes"]
    if row in ("A", "B"):
        return info
    n = G.n
    K, W_, S0, S1, S2 = X.K, X.W, X.S0, X.S1, X.S2
    SK = X.SKIN_KEYS
    P, F_ = L["P"], L["feat"]
    masc = L["masc"]
    # ---- restore the zones
    for x0, y0, g, s, e in eyes:
        gw, gh = len(g[0]), len(g)
        ya, yb = max(0, y0 - 5), min(n, y0 + gh + 2)
        xa, xb = max(0, x0 - 1), min(n, x0 + gw + 1)
        zone = before[ya:yb, xa:xb]
        cur = G.a[ya:yb, xa:xb]
        keep = np.isin(zone, (X.H0, X.H1, X.H2, K)) & np.isin(cur, (X.H0, X.H1, X.H2, K)) & ~np.isin(zone, SK)
        cur[~keep] = zone[~keep]
    mo = F_["mouth"]
    wf = info["wf"]
    mw = {"C": 3}.get(row, max(4, int(round(0.30 * wf * mo["fore"]))))
    if masc < 0.5 and row in ("E", "F"):
        mw = max(4, mw - 1)
    mx0 = int(round(mo["x"] - mw / 2))
    my = int(round(mo["y"]))
    ya, yb, xa, xb = max(0, my - 2), min(n, my + 3), max(0, mx0 - 2), min(n, mx0 + mw + 2)
    G.a[ya:yb, xa:xb] = before[ya:yb, xa:xb]
    base_w = max(2.0, float(np.mean([len(g[0]) for _, _, g, _, _ in eyes])))
    lid = F.lid_offsets(p, ap)
    brow_key = X.K if X._lum(P["hair_rgb"]) < 0.45 else X.H0
    if P.get("hair_name") in ("white", "gray"):
        brow_key = X.H0
    if masc < 0.5 and brow_key == X.K:
        brow_key = X.H1
    child = L["child"]
    # ---- brows: inner / outer ends moved in whole pixels (sign kept even when the move is under 1 px: the read
    # is the slant, human-307 the knot, human-309 the inner end up)
    bo = F.brow_offsets(p, ap)

    def q(v, scale):
        d = v * scale
        if abs(d) < 0.35:
            return 0
        return int(np.sign(d) * max(1, round(abs(d))))
    for x0, y0, g, s, e in eyes:
        gw = len(g[0])
        by = y0 - (2 if row in ("C", "D") else 3) - (1 if (masc < 0.5 or child > 0.5) and row != "C" else 0)
        bl = max(2, int(round(gw * 1.05)))
        bx = x0 + (gw - bl) // 2
        inner_left = s > 0          # this eye is on the image right: its inner end is on the left
        din, dout = q(bo["din"], gw * 1.3), q(bo["dout"], gw * 1.3)
        sq = 1 if bo["squeeze"] >= 0.11 and row in ("E", "F") else 0
        thick = 2 if (row in ("E", "F") and masc >= 0.5) or row == "F" else 1
        pts = []
        for i in range(bl):
            t = i / max(1, bl - 1)
            tt = t if inner_left else 1 - t             # 0 at the inner end
            dy = din * (1 - tt) + dout * tt
            arch = (1 if 0.3 < tt < 0.8 else 0) * (1 if bo["arch"] > 1.2 else 0)
            neutral_tail = 1 if (tt >= 0.85 and abs(din) + abs(dout) == 0 and row != "C") else 0
            x = bx + i + (sq if inner_left else -sq) * (1 - tt > 0.7)
            pts.append((x, by + int(round(dy)) - arch + neutral_tail, tt))
        for x, y, tt in pts:
            G.px([(x, y)], brow_key, only=SK)
            if thick == 2 and tt < 0.75:
                G.px([(x, y + 1)], brow_key if tt < 0.5 else S0, only=SK)
    # ---- eyes
    for x0, y0, g, s, e in eyes:
        gw, gh = len(g[0]), len(g)
        if lid["closure"] > 0.4:
            yb = y0 + gh // 2
            if lid["kind"] == "smile":                  # ^ ^ : an arch, the lid line bent up
                for c in range(gw):
                    t = abs((c + 0.5) / gw - 0.5) * 2
                    G.px([(x0 + c, yb - (1 if t < 0.6 else 0))], K, only=SK + (K,))
                G.px([(x0 + (gw - 1 if s < 0 else 0), yb + 1)], S0, only=SK)
            else:                                        # squeezed: a level lid line, the ends pulled down
                for c in range(gw):
                    t = abs((c + 0.5) / gw - 0.5) * 2
                    G.px([(x0 + c, yb + (1 if t > 0.75 else 0))], K, only=SK + (K,))
                G.line([(x0, yb - 2), (x0 + gw - 1, yb - 2)], S1, only=(S2,))
            continue
        gg = [list(r) for r in g]
        lid_row = 1 if (gw >= 10 and any(k == X.S0 for k in gg[0] if k is not None) and gg[0][0] is None) else 0
        up = q(lid["up"], gw * 1.1)
        lo = q(lid["lo"], gw * 1.0)
        if up < 0:                                      # the lid lifts: sclera above the iris (white shows)
            for _ in range(min(2, -up)):
                ins = [(W_ if k is not None and k != X.S0 else k) for k in gg[lid_row + 1]]
                gg.insert(lid_row + 1, ins)
            y0 -= min(2, -up)
        elif up > 0:                                    # the lid drops over the iris top
            for r in range(lid_row + 1, min(len(gg) - 1, lid_row + 1 + up)):
                gg[r] = [(K if k is not None else None) for k in gg[r]]
        if lo < 0 and len(gg) > 2:                      # the lower lid rises: the bottom rows go
            for _ in range(min(-lo, len(gg) - 2)):
                gg.pop()
            last = gg[-1]
            gg.append([(S1 if (k is not None and ((c >= gw // 2) == (s > 0) or True)) else None)
                       for c, k in enumerate(last)])
            gg[-1] = [None if k is None else S1 for k in gg[-1]]
        elif lo > 0:                                    # surprise: the lower lid relaxed, a white row under the iris
            last = gg[-1]
            gg.append([(W_ if k is not None else None) for k in last])
        if sp.p.get("upper_lid", 0) < -0.1 and lo >= 0 and up < 0:   # fear / terror: small pupils, white all round
            pass
        G.stamp(x0, y0, gg, only=SK + (K,))
    # ---- mouth from the expression geometry
    ey = np.array([0.0, base_w])
    hw0 = max(0.3, mw / 2.0 / base_w)
    # the mouth stays inside the face plate (a turned head: the far corner must not cross the contour)
    hull_row = X.poly_mask(L["hull"], n)[min(n - 1, max(0, my))]
    xs_ = np.nonzero(hull_row)[0]
    k = 1.0
    if len(xs_):
        room = min(mo["x"] - xs_.min() - 1.5, xs_.max() - mo["x"] - 0.5)
        want = hw0 * base_w * float(p["mouth_w"])
        if want > room > 1:
            k = room / want
    ex = np.array([base_w * k, 0.0])
    if sp.emotion == "sad" and row != "F":
        p = dict(p, teeth="none")                       # a 2-3 row crying mouth with a tooth row reads as a grin
    g = F.mouth_px(p, (mo["x"], my + 0.5), ex, ey, hw0=hw0, age_p=ap)
    allow = SK + (X.H0, X.H1, X.H2)
    if L.get("beard") and getattr(L["kit"].beard, "get", None) and L["kit"].beard.get("kind") != "mustache":
        # the lips show through the beard (beard over the jaw, not the mouth): a skin-shadow hole round the mouth
        hm = X.ellipse_mask(mo["x"], my + 0.6 + p["open"] * base_w * 0.4, mw / 2.0 + 0.4, 1.2 + p["open"] * base_w * 0.6, n)
        hm &= X.poly_mask(L["hull"], n) & G.mask(K, X.H0, X.H1, X.H2)
        G.fill(hm, S1)
        allow = allow + (K,)
    if g["kind"] == "open":
        opm = X.poly_mask(g["open_poly"], n)
        if opm.sum() < 2:                                # keep at least a 2-row hole for a clearly open mouth
            cx, cy_ = int(round(mo["x"])), int(round(float(np.mean(g["open_poly"][:, 1]))))
            opm[cy_:cy_ + 2, max(0, cx - mw // 2):cx + (mw + 1) // 2] = True
        G.fill(opm, K, only=allow)
        for key, k in (("teeth_up", W_), ("teeth_lo", W_), ("tongue", S0)):
            if g.get(key) is not None:
                tm = X.poly_mask(g[key], n) & opm
                if key.startswith("teeth") and not tm.any() and row in ("E", "F"):
                    ys, xs = np.nonzero(opm)
                    if len(ys):
                        yy_ = ys.min() if key == "teeth_up" else ys.max()
                        sel = (ys == yy_)
                        xs_ = xs[sel]
                        xs_ = xs_[(xs_ > xs_.min()) & (xs_ < xs_.max())] if len(xs_) > 2 else xs_[:0]
                        for xq in xs_:
                            tm[yy_, xq] = True
                G.fill(tm, k)
        ys, xs = np.nonzero(opm)
        if len(ys) and row in ("D", "E", "F"):           # the lower lip: a lit shadow cap under the opening
            yl = ys.max() + 1
            xl = xs[ys == ys.max()]
            G.line([(xl.min(), yl), (xl.max(), yl)], S1, only=(S2,))
    else:
        sl = g["slit"]
        pts = [(x, y - 0.5) for x, y in sl]
        G.line(pts, K, only=allow)
        for (cx_, cy_) in (sl[0], sl[-1]):               # shadow caps outside the corners
            G.px([(int(round(cx_ + (-1 if cx_ < mo["x"] else 1))), int(round(cy_ - 0.5)))], S0, only=(S2, S1))
        if row in ("D", "E", "F"):
            lo_y = int(round(float(sl[:, 1].max()))) + 1 + (1 if g["press"] < .3 else 0)
            G.line([(mx0 + 1, lo_y), (mx0 + mw - 2, lo_y)], S1, only=(S2,))
    # ---- creases and tears (rows E, F only, never K: research17 faces 15)
    if row in ("E", "F") and getattr(L.get("kit"), "creases", None):
        KL = L["kit"]
        for c in _pixel_creases(sp, L, eyes, base_w, p):
            P_ = c["pts"]
            if c["kind"] == "tear":
                G.line(P_, W_, only=SK)
            elif c["kind"] in ("flush",):
                continue
            elif c["s"] > 0.35:
                G.line(P_, S1 if c["s"] < 0.8 else S0, only=(S2, S1))
    return info


def _pixel_creases(sp, L, eyes, ew, p):
    """face.creases on the pixel grid's own landmarks"""
    F_ = L["feat"]
    lm = {}
    for x0, y0, g, s, e in eyes:
        sd = "L" if s > 0 else "R"
        gw, gh = len(g[0]), len(g)
        lm["eye_" + sd] = np.array([x0 + gw / 2, y0 + gh / 2])
        o = s
        lm["eye_out_" + sd] = np.array([x0 + (gw - 1 if o > 0 else 0), y0 + 1])
        lm["eye_in_" + sd] = np.array([x0 + (0 if o > 0 else gw - 1), y0 + gh - 1])
        lm["brow_in_" + sd] = lm["eye_in_" + sd] - [0, 3]
        lm["brow_out_" + sd] = lm["eye_out_" + sd] - [0, 3]
        lm["vis_" + sd] = float(np.clip((e["fore"] - 0.35) / 0.45, 0, 1))
        nz = F_["nose"]
        lm["nose_wing_" + sd] = np.array([nz["x"] + s * max(1.5, ew * 0.4), nz["y"]])
    mo = F_["mouth"]
    mw = ew * 1.4
    lm["mouth_L"] = np.array([mo["x"] + mw / 2, mo["y"]])
    lm["mouth_R"] = np.array([mo["x"] - mw / 2, mo["y"]])
    lm["mouth_c"] = np.array([mo["x"], mo["y"]])
    lm["nose_root"] = np.array(F_["nose"]["top"])
    lm["chin"] = np.array(F_["chin"])
    lm["top"] = np.array([mo["x"], L["top"] + 0.18 * L["H"]])
    S = F.marks_for(sp, ew * 1.6) if p is sp.p else F.marks_for(F.Spec("neutral", 1, dict(F._N), sp.age, sp.sex), ew * 1.6)
    return F.creases(sp, lm, ew, S)


# ----------------------------------------------------------------------------------------------------------- anime
def anime_eye(cv, ctr, ew, eh, side, gaze, p, c, W, inkc, iris_col, skin_sh, smile, lightdir, deferred):
    """style_anime._eye with the expression's lids (same unit box: x toward the OUTER corner in ew, y down in half
    heights). Lid moves come from face.lid_offsets in ew and are converted to half heights; a lifted lid shrinks the
    iris (manga shock / fear: white all round), closed eyes become designed glyphs: laugh = an ink arch (^),
    crying = a squeezed arc bowed down."""
    from .style_anime import crv, taper, mix, _eye
    sp = p["fx"]
    pp = sp.p
    lid = F.lid_offsets(pp, sp.age_p)
    hh = eh / 2
    k = ew / max(hh, 1e-6)
    up = float(np.clip(lid["up"] * k * 0.9, -0.45, 0.6))
    lo = float(np.clip(lid["lo"] * k * 0.9, -0.55, 0.25))
    fem, age = p["sex"] == "f", p["age"]
    tilt = np.radians(-6 if fem else -3) * (1 if age != "elderly" else -.5)
    ca, sa = np.cos(tilt), np.sin(tilt)

    def T(pts):
        pts = np.asarray(pts, float)
        x = pts[:, 0] * ew
        y = pts[:, 1] * hh
        X = x * ca - y * sa
        Y = x * sa + y * ca
        return np.stack([ctr[0] + side * X, ctr[1] + Y], 1)
    lw = W * (3.6 if fem else 3.0)
    if lid["closure"] > 0.4:
        if lid["kind"] == "smile":
            P = crv(T([(-.52, .35), (-.25, -.25), (.1, -.42), (.38, -.2), (.55, .3)]), False, 8)
        else:
            P = crv(T([(-.52, -.1), (-.2, .3), (.15, .38), (.4, .25), (.55, -.05)]), False, 8)
        cv.line(P, np.interp(np.linspace(0, 1, len(P)), [0, .5, 1], [lw * .35, lw * .8, lw * .45]), inkc)
        if lid["kind"] != "smile":          # crying: the squeeze folds above and below the shut lid (AU6 + AU7)
            deferred.append(("ink", crv(T([(-.35, -.55), (0, -.75), (.35, -.6)]), False, 5), W * .55))
        return
    # a modified copy of the style's eye: lids moved, iris scaled when the lid lifts
    upper = [(-.5, .15), (-.38, -.55), (-.08, -.98), (.22, -.95), (.44, -.55), (.53, -.05)]
    prof = lambda x: max(0.0, 1 - (2 * x) ** 2) ** .6
    upper = [(x, y + up * prof(x)) for x, y in upper]
    lr = 1.0 + lo
    lower = [(.53, -.05), (.45, .45 * lr), (.2, .86 * lr), (-.12, .88 * lr), (-.38, .62 * lr)]
    sclera = (252, 252, 250)
    covS = cv.fill(crv(T(upper + lower), True, 6), sclera)
    Pu = crv(T(upper), False, 8)
    cv.line(Pu + np.array([0, hh * .16]), hh * .42, mix(sclera, (150, 150, 165), .6), covS)
    gx = gaze * side * .12 + float(sp.gaze[0]) * side * .18
    gy = float(sp.gaze[1]) * .25
    shrink = float(np.clip(1 + up * 1.2, 0.55, 1.0)) if up < -0.05 else 1.0
    irx = (.36 if age != "elderly" else .30) * shrink
    iry = (1.08 if age != "elderly" else .95) * shrink
    ang = np.linspace(0, 2 * np.pi, 36, endpoint=False)
    icx, icy = .02 + gx, .08 + gy + (0.0 if shrink == 1 else 0.1 * up)
    dark = mix(inkc, iris_col, .22)
    covI = cv.fill(T(np.stack([icx + irx * np.cos(ang), icy + iry * np.sin(ang)], 1)), dark, covS)
    cres1 = T(np.stack([icx + irx * .92 * np.cos(ang), icy + .38 * shrink + iry * .62 * np.sin(ang)], 1))
    cv.fill(cres1, iris_col, covI * (1 - cv.cover(T(np.stack([icx + irx * 1.2 * np.cos(ang), icy - .15 + iry * .62 * np.sin(ang)], 1)))))
    cv.fill(T(np.stack([icx + irx * .45 * np.cos(ang), icy - .1 * shrink + iry * .5 * np.sin(ang)], 1)), mix(inkc, (0, 0, 0), .3), covI)
    hl_side = lightdir * side
    hsz = (.12 if age != "elderly" else .08) * (0.8 + 0.2 * shrink)
    cv.fill(T(np.stack([icx + hl_side * irx * .35 + hsz * np.cos(ang), icy - .42 * shrink + hsz * 1.9 * np.sin(ang)], 1)), (255, 255, 255), covS)
    baby = c.get("baby", 0.0)
    lw = W * (4.0 if fem else 3.0) * (.85 if age == "elderly" else 1) * (1 - .55 * baby)
    wprof = np.array([.3, .6, .85, 1.0, 1.0, .85]) * lw
    lash = [(-.53, .22), (-.38, -.58), (-.08, -1.02), (.22, -.99), (.46, -.58), (.58, -.08)]
    lash = [(x, y + up * prof(x)) for x, y in lash]
    Pl = crv(T(lash), False, 8)
    cv.line(Pl, np.interp(np.linspace(0, 1, len(Pl)), np.linspace(0, 1, 6), wprof), inkc)
    Po = crv(T([(.56, -.06), (.55, .25 * lr), (.46, .52 * lr)]), False, 4)
    cv.line(Po, np.linspace(lw * .45, lw * .15, len(Po)), inkc)
    lo_ = crv(T([(-.22 + gx * .8, .86 * lr + .05), (.05 + gx * .8, .95 * lr + .05), (.32 + gx * .8, .80 * lr + .05)]), False, 5)
    cv.line(lo_, taper(len(lo_), W * (1.35 if fem else 1.15) * (1 - .4 * baby), ends=.35), inkc)
    if age in ("adult", "elderly") or (fem and age == "teen"):
        deferred.append(("ink", crv(T([(-.12, -1.12 + up), (.15, -1.24 + up), (.40, -1.0 + up)]), False, 5), W * .55))
    if age == "elderly":
        deferred.append(("ink", crv(T([(-.3, 1.25), (.05, 1.4), (.35, 1.2)]), False, 5), W * .55))
    if lo < -0.15:                      # cheek pushed up under the eye (AU6): a short arc
        deferred.append(("ink", crv(T([(-.2, 1.2 + lo), (.1, 1.32 + lo), (.38, 1.15 + lo)]), False, 5), W * .5))


def anime_mouth(cv, mc, mw, H, W, Wi, inkc, mouthc, skin, skin_sh, covF, p):
    """the expression mouth in anime marks: an open mouth is a dark warm cel shape with tongue and teeth shapes and
    an ink top edge (A7 extended); a closed one is the lip-brown line bent by the corners. Returns the mouth px
    geometry (for the marks pass)."""
    from .style_anime import crv, taper, mix
    sp = p["fx"]
    pp = dict(sp.p)
    # anime mouths are tiny when shut and big when open: the open size is measured in mouth widths
    big = 1.0 + 0.9 * min(1.0, pp["open"] / 0.6)          # manga: a shout / scream mouth is as wide as an eye
    ex = np.array([mw * big, 0.0])
    ey = np.array([0.0, mw * (1.5 * big if pp["open"] > 0.04 else 0.7)])
    # a turned head: slide the mouth toward the face centre until its far corner sits inside the face plate
    hw = 0.5 * big * mw * float(pp["mouth_w"])
    yy = int(np.clip(round(mc[1]), 0, covF.shape[0] - 1))
    xs = np.nonzero(covF[yy] > .5)[0]
    mc = np.asarray(mc, float).copy()
    if len(xs):
        m = 0.012 * H
        lo_, hi_ = xs.min() + m + hw, xs.max() - m - hw
        if lo_ <= hi_:
            mc[0] = float(np.clip(mc[0], lo_, hi_))
        else:
            mc[0] = (xs.min() + xs.max()) / 2
            ex = ex * max(0.5, (xs.max() - xs.min() - 2 * m) / (2 * hw))
    g = F.mouth_px(pp, mc, ex, ey, hw0=0.5, age_p=None)
    if g["kind"] == "open":
        Pm = crv(g["open_poly"], True, 3)
        cov = cv.fill(Pm, (110, 36, 40), covF)
        if g.get("tongue") is not None:
            cv.fill(crv(g["tongue"], True, 3), (228, 120, 118), cov)
        for key in ("teeth_up", "teeth_lo"):
            if g.get(key) is not None:
                cv.fill(crv(g[key], True, 2), (252, 250, 246), cov)
        cv.line(Pm, W * .9, inkc, closed=True)
        top = crv(g["top"], False, 4)
        cv.line(top, np.interp(np.linspace(0, 1, len(top)), [0, .5, 1], [W * .9, W * 1.5, W * .9]), inkc)
        bot = np.asarray(g["bot"], float)
        sh = crv(bot[3:-3] + np.array([0, .018 * H]), False, 4)
        if len(sh) > 2:
            cv.line(sh, taper(len(sh), Wi * 1.2), skin_sh, covF)
    else:
        sl = crv(g["slit"], False, 4)
        w = np.interp(np.linspace(0, 1, len(sl)), [0, .2, .5, .8, 1], np.array([.45, 1.0, 1.1, 1.0, .45]) * W * 1.35)
        cv.line(sl, w, mouthc)
        if g["press"] > 0.3:            # pressed lips: a short shadow tick above and below
            cv.line(crv(g["slit"][4:-4] + np.array([0, .018 * H]), False, 3), Wi * .8, skin_sh, covF)
        cv.fill(crv(np.array([mc + np.array([-mw * .2, .03 * H]), mc + np.array([mw * .25, .03 * H]),
                              mc + np.array([0, .042 * H])]), True, 4), skin_sh, covF)
        if g["dimple"] is not None:
            d = g["dimple"]
            cv.line(crv(np.array([d + [0, -.01 * H], d + [.006 * H, 0], d + [0, .01 * H]]), False, 3), Wi * .8, inkc)
    return g


def anime_marks(cv, p, eyes_px, nose_tip, mc, mw, H, W, ew_px, inkc, skin, skin_sh, covF, sgn):
    """creases, tears and flush for anime: few interior-weight lines (anime keeps the face clean: only the folds
    that carry the read: glabella knot, laugh / cry cheek folds, worry lines, nose-side snarl), tears as pale blue
    cel streams with an ink edge, flush as hatch ticks"""
    from .style_anime import crv, taper, mix
    sp = p["fx"]
    if sp is None:
        return
    S = F.marks_for(sp, ew_px)
    keep = {"glabella", "forehead_c", "nose_side", "nose_root", "tears", "flush", "nasolabial", "chin", "forehead"}
    if p["age"] == "elderly":
        keep |= {"crow", "lowerlid", "marionette"}
    S = {k: v for k, v in S.items() if k in keep}
    if not S:
        return
    eyes = {("L" if s > 0 else "R"): (ctr, ws) for s, ctr, ws in eyes_px}
    lm = {}
    for sd, (ctr, ws) in eyes.items():
        s = 1 if sd == "L" else -1
        e = ew_px * ws
        lm["eye_" + sd] = np.asarray(ctr, float)
        lm["eye_out_" + sd] = ctr + np.array([s * e * .55, -.0])
        lm["eye_in_" + sd] = ctr + np.array([-s * e * .5, .2 * e])
        lm["brow_in_" + sd] = ctr + np.array([-s * e * .45, -.9 * e])
        lm["brow_out_" + sd] = ctr + np.array([s * e * .55, -.85 * e])
        lm["nose_wing_" + sd] = nose_tip + np.array([s * .03 * H, 0])
        lm["vis_" + sd] = float(np.clip((ws - .5) / .4, 0, 1))
    lm["mouth_L"], lm["mouth_R"] = mc + np.array([mw * .55, 0]), mc - np.array([mw * .55, 0])
    lm["mouth_c"], lm["nose_root"] = np.asarray(mc, float), nose_tip - np.array([0, .12 * H])
    lm["chin"] = mc + np.array([0, .09 * H])
    lm["top"] = (lm["brow_in_L"] + lm["brow_in_R"]) / 2 - np.array([0, .22 * H])
    for cz in F.creases(sp, lm, ew_px * .55, S):
        P = np.asarray(cz["pts"], float)
        if cz["kind"] == "tear":
            sd = cz["side"]
            ctr, ws = eyes.get(sd, (None, 1))
            if ctr is None:
                continue
            s_ = 1 if sd == "L" else -1
            e = ew_px * ws
            st = np.asarray(ctr, float) + np.array([s_ * e * .12, e * .42])
            P = np.array([st, st + np.array([s_ * e * .04, .09 * H]), st + np.array([s_ * e * .02, .2 * H])])
            Q = crv(P, False, 4)
            w = np.linspace(.02, .045, len(Q)) * H
            cov = cv.line(Q, w, (176, 214, 240), covF)
            cv.line(Q + np.array([sgn * .006 * H, 0]), taper(len(Q), W * .55), mix(inkc, (90, 140, 190), .5), covF)
            e = Q[-1] + np.array([0, .025 * H])
            a = np.linspace(0, 2 * np.pi, 16)
            drop = np.stack([e[0] + .016 * H * np.cos(a), e[1] + .02 * H * np.sin(a) - .012 * H * (np.sin(a) < 0)], 1)
            cv.fill(drop, (196, 226, 246))
            cv.line(drop, W * .6, mix(inkc, (90, 140, 190), .5), closed=True)
        elif cz["kind"] == "flush":
            b = P[0]
            for k in (-1, 0, 1):
                x0 = b[0] + k * .022 * H
                cv.line(np.array([(x0, b[1] + .012 * H), (x0 + .012 * H, b[1] - .012 * H)]), taper(2, W * .8),
                        mix((200, 90, 90), skin, .2), covF)
            Y, X = np.mgrid[0:cv.img.shape[0], 0:cv.img.shape[1]].astype(np.float32) + .5
            g = np.exp(-(((X - b[0]) / (.075 * H)) ** 2 + ((Y - b[1]) / (.03 * H)) ** 2) * 1.6)
            cv.paint(g * covF, (240, 140, 140), .3 * cz["s"])
        else:
            if cz["s"] < 0.4:
                continue
            Q = crv(P, False, 4)
            cv.line(Q, taper(len(Q), W * (.5 + .3 * cz["s"]), ends=.35), mix(inkc, skin_sh, .35), covF)


# ----------------------------------------------------------------------------------------------------------- paint
def paint_features(cv, Lo, p, C, s, sc, m_face, rng, orig):
    """style_paint hook: the style's own _features paints nose, sockets and neutral masses first (orig), then the
    eyes and mouth are repainted as value masses from the kit geometry the expression moved (face_apply), and the
    folds go in as soft value strokes (human-061: delicate shadow lines, <= 15 L* below the skin, never black)."""
    from .style_paint import put, ell_mask, poly_mask, stroke, lch, mixc, shift
    KL = Lo.get("kit")
    sp = getattr(KL, "fx", None)
    orig(cv, Lo, p, C, s, sc, m_face, rng)
    if sp is None:
        return
    expr = F.active("fx_expr") and not sp.neutral
    ew = float(KL.fx_ew)
    xv, yv = KL.fx_frame
    skin_mid = C.get("skin_half", C["skin_sh"])
    if expr:
        for sname in ("L", "R"):
            e = KL.eyes[sname]
            if float(e.get("fs", 1)) < .12:
                continue
            U, D = np.asarray(e["upper"], float), np.asarray(e["lower"], float)
            c = np.asarray(e["c"], float)
            lid = e.get("lid", {})
            # paint the neutral eye back to skin-in-shadow (the socket tone), then the new opening on top
            box = np.vstack([U, D])
            put(cv, ell_mask(cv, c[0], c[1], ew * .62, ew * .42, 2 * sc) * m_face, mixc(C["socket"], skin_mid, .5), .9)
            if lid.get("closure", 0) > .4:
                Q = U if lid.get("kind") == "smile" else (U + D) / 2
                stroke(cv, Q, C["eye"], 2.6 * sc, .9, soft=.6 * sc, taper=(.15, .8))
                if lid.get("kind") == "smile":
                    stroke(cv, D + yv * ew * .18, C["skin_sh"], 2.2 * sc, .45, soft=1.2 * sc)
                continue
            m_eye = poly_mask(cv, np.vstack([U, D[::-1][1:-1]]), .7 * sc)
            put(cv, m_eye, C["sclera"], .9)
            hh = float(e["h"]) / 2
            shrink = 0.75 if lid.get("up", 0) < -0.1 else 1.0
            ir = min(float(e["w"]) * .24, hh * 1.25) * shrink
            g = np.asarray(sp.gaze) * ir * .8
            put(cv, ell_mask(cv, c[0] + g[0], c[1] + hh * .05 + g[1], ir, ir, .8 * sc) * m_eye, C["eye"])
            stroke(cv, U, C["eye"], 2.4 * sc, .9, soft=.6 * sc, taper=(.15, .85))
            stroke(cv, D[len(D) // 2:], C["socket"], 1.4 * sc, .4, soft=.9 * sc)
            put(cv, ell_mask(cv, c[0] + g[0] + s * ir * .35, c[1] - hh * .2, max(1., ir * .2), max(1., ir * .2), .4 * sc),
                lch(.86, .01, 90), .8)
        g = KL.mouth.get("fx")
        if g is not None:
            c = np.asarray(KL.pt["mouth_c"], float)
            put(cv, ell_mask(cv, c[0], c[1], ew * .95 * g["hw"] / .75, ew * .32, 3 * sc) * m_face, skin_mid, .85)
            mf = np.clip(m_face, 0, 1)        # the far mouth corner tucks behind the far cheek (human-335)
            put(cv, poly_mask(cv, g["lip_up"], 1.0 * sc) * mf, C["lip_up"], .9)
            put(cv, poly_mask(cv, g["lip_lo"], 1.6 * sc) * mf, C["lip_lo"], .7)
            if g["kind"] == "open":
                m_o = poly_mask(cv, g["open_poly"], .8 * sc) * mf
                put(cv, m_o, mixc(C["eye"], lch(.22, .08, 25), .5), .95)
                if g.get("tongue") is not None:
                    put(cv, poly_mask(cv, g["tongue"], 1.2 * sc) * m_o, mixc(C["lip_lo"], C["skin_warm"], .4), .8)
                for key in ("teeth_up", "teeth_lo"):
                    if g.get(key) is not None:
                        put(cv, poly_mask(cv, g[key], .7 * sc) * m_o, mixc(C["sclera"], lch(.84, .015, 85), .5), .95)
                stroke(cv, g["top"], C["eye"], 1.8 * sc, .6, soft=.6 * sc, taper=(.2, .8))
            else:
                stroke(cv, g["slit"], mixc(C["skin_deep"], C["eye"], .5), 2.6 * sc, .9, soft=.7 * sc, taper=(.2, .8))
    for cz in getattr(KL, "creases", []):
        P = np.asarray(cz["pts"], float)
        if cz["kind"] == "flush":
            put(cv, ell_mask(cv, P[0][0], P[0][1], ew * .7, ew * .4, 6 * sc) * m_face, C["skin_warm"], .35 * cz["s"])
        elif cz["kind"] == "tear":
            stroke(cv, P, C["skin_hi"], 2.4 * sc, .55, soft=.8 * sc)
            stroke(cv, P + np.array([1.2 * sc, 0]), C["skin_sh"], 1.2 * sc, .35, soft=.8 * sc)
        else:
            stroke(cv, P, C["skin_sh"], (1.6 + 1.4 * cz["s"]) * sc, .25 + .35 * cz["s"], soft=1.1 * sc, taper=(.2, .8))
            if cz["kind"] in ("nasolabial", "lowerlid", "forehead", "cheek"):      # the lit lip of a fold
                stroke(cv, P - yv * 1.6 * sc, C["skin_hi"], 1.4 * sc, .18 * cz["s"], soft=1.2 * sc, taper=(.2, .8))


def anime_beard(cv, lay, p, c, H, W, Wi, hair, hair_sh, inkc, lightdir, covF, mc, mw, sgn):
    """the beard over the JAW, never across the mouth (WAVE20 faces): the top edge runs from the sideburn down the
    cheek line to beside the mouth corners, a moustache rides above the upper lip, and the lips stay open as a
    hole (Loomis beard mass; research20 'beard over mouth' bug). Stubble = the same shape as a light tone."""
    from .style_anime import crv, taper, mix
    kind = p["beard"]
    ny, my = c["nose_y"], c["mouth_y"]
    mc = np.asarray(mc, float)
    if kind == "mustache":
        top = np.array([lay.P(-.13, my - .006), lay.P(-.07, ny + .045), lay.P(0, ny + .038), lay.P(.07, ny + .045),
                        lay.P(.13, my - .006)])
        bot = np.array([lay.P(.10, my - .004), lay.P(0, my - .016), lay.P(-.10, my - .004)])
        P = crv(np.vstack([top, bot]), True, 5)
        cov = cv.fill(P, hair, covF)
        cv.paint(cov * (1 - cv.cover(P + np.array([lightdir * .02 * H, -.012 * H]))), hair_sh)
        cv.line(P, Wi, inkc, closed=True)
        return
    drop = .06 if kind == "full" else .02
    vs = np.linspace(.56, 1.0, 12)
    Lc = lay.px(lay.contour_x(vs, -1) - .012, vs)
    Rc = lay.px(lay.contour_x(vs, 1) + .012, vs)
    chin = lay.px(np.array([(lay.contour_x(np.array([1.0]), -1) + lay.contour_x(np.array([1.0]), 1))[0] / 2]),
                  np.array([1.0 + drop]))
    sbL = lay.px(lay.contour_x(np.array([.58]), -1) + .05, np.array([.58]))[0]
    sbR = lay.px(lay.contour_x(np.array([.58]), 1) - .05, np.array([.58]))[0]
    ck = .035 * H
    inner = np.array([sbR, lay.P(.24, ny + .06), mc + np.array([mw * .8 + ck * .3, -.025 * H]),
                      lay.P(.07, ny + .04), lay.P(0, ny + .034), lay.P(-.07, ny + .04),
                      mc + np.array([-mw * .8 - ck * .3, -.025 * H]), lay.P(-.24, ny + .06), sbL])
    P = crv(np.vstack([Rc, chin, Lc[::-1], inner[::-1]]), True, 4)
    cov = cv.cover(P)
    a = np.linspace(0, 2 * np.pi, 24, endpoint=False)
    sp = p.get("fx")
    op = float(sp.p["open"]) if (sp is not None and not sp.neutral) else 0.0
    hole = np.stack([mc[0] + mw * (.55 + .4 * op) * np.cos(a), mc[1] + (.012 + .03 * op) * H + (.024 + .05 * op) * H * np.sin(a)], 1)
    hm = cv.cover(hole)
    cov = cov * (1 - hm)
    if kind == "short":
        cv.paint(cov * covF, hair_sh, .4)
        return
    cv.paint(cov, hair)
    sh = cv.cover(P + np.array([lightdir * .05 * H, -.02 * H]))
    cv.paint(cov * (1 - sh), hair_sh)
    cv.line(P, W, inkc, closed=True, clip=None)
    cv.line(hole, Wi * .8, inkc, closed=True, clip=cv.cover(P))
    for t in np.linspace(.15, .45, 4):
        i = int(t * (len(P) - 1))
        cv.line(np.array([P[i], P[i] + (np.mean(P, 0) - P[i]) * .1]), taper(2, Wi * .8), inkc, cov)
