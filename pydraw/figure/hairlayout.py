"""figure.hairlayout: the hair LAYOUT as data, shared by every style (wave 18, kit lane; C5, A6, R1-R3, P-R4, X4).

    from pydraw.figure.hairlayout import build as build_hair
    hl = build_hair(layout, style="anime")       # layout = figure.layout.build(...)
    hl.cap, hl.back, hl.locks, hl.guides, hl.troughs, hl.crests, hl.silhouette()

Every style draws the SAME layout its own way (WAVE18 step 6): anime ribbons with a dark half + zigzag highlight,
ink flow-field streamlines with a value field, painted value masses + lit-side strokes, pixel 2-3 locks with seams.

Built the artist's way (HAIR H2-1..H2-26 = docs/research17/units/hair2.md): volume first (a shell lifted off the skull,
H2-3: crown 0.04-0.20 H by style, temples 0.02-0.04), a root spot / parting the locks radiate from (H2-4), masses ->
clumps (H2-2), the silhouette made of lock tips (H2-5, C5), bangs / side locks / back hair as separate sections
(H2-10), ponytail tied slightly to one side (H2-15), bun partly hidden behind the head (H2-16), curly hair an
irregular cloud of lobes, never a circle (H2-23).

Fields (2D pixel arrays, image y down):
  style ('short','long','bob','ponytail','curly','bun','buzz','bald'), fringe ('none','full','side','spiky')
  cap        closed outline of the hair over the skull (outer silhouette over the top + the hairline across the
             forehead); None when bald. kit2: for bob / long / curly the cap runs down the sides as ONE mass to the
             jaw (bob: curled-in tips); a turned head's near side covers the back of the skull down to the nape
             (round the ear for short / tied hair). Draw it AFTER the face plate.
  cap_outer  open outer edge of the cap (R bottom -> over the top -> L bottom); bald: the bare skull's top arc
  wavy       bool (Person.wavy): side locks carry a wave; fringe also honours Person.fringe (asked in words)
  back       closed outline of the hair BEHIND the head / neck / shoulders (draw before the face and torso), or None
  hairline   open curve where hair meets the forehead skin (temple R -> centre -> temple L)
  parting    dict(root (2D), line (open curve hairline -> crown), side (-1 left, 0 centre, +1 right in image))
  crown      2D point of the whorl
  locks      list of Lock (root -> tip spines with widths) in draw order; lock.group in
             'back' (behind the head), 'side' (beside the face, in front), 'bang' (over the forehead), 'top' (on the
             cap), 'tail' (ponytail), 'bun'
  tips       2D points where the silhouette breaks (lock tips)
  guides     open curves for an ink flow field (R1): the lock spines + radiating cap arcs
  troughs    [(curve, amp, sigma_px)] darkness ridges (seams between locks, the turning side, under bangs, the nape)
  crests     [(curve, amp, sigma_px)] the highlight band (A6 ~0.33 H from the crown; H2-7 a band following the skull)
  highlight  open curve of the highlight band (same as crests[0][0])
  side locks never cover an eye; on the far side of a turned head they stay beyond the far face contour (and z < -1)
  tie        2D point (ponytail; on the visible side of the back of the head, the tail swings out past the neck) or None;  bun  dict(c, rx, ry, outline) or None
  lift       hair lift at the crown (H units);  light_side copied from the layout
Lock: spine (Nx2), w0 (root width px), w1 (tip width px), tip ('point','round','flat'), group, side (-1/+1 image side
  of the parting), dark (fraction of the length after which the lock is dark on one side, A6 ~0.35), z (draw order),
  .outline() -> (closed polygon, sharp idx) via kit.ribbon
"""
import math
import numpy as np
from . import canon as C
from .kit import ribbon, resample, crv, offset

F32 = np.float32


class Lock:
    def __init__(self, spine, w0, w1=0.0, tip="point", group="top", side=0, dark=0.35, z=0.0, bulge=0.0):
        self.spine = np.asarray(spine, F32)
        self.w0, self.w1, self.tip, self.group, self.side = float(w0), float(w1), tip, group, side
        self.dark, self.z, self.bulge = float(dark), float(z), float(bulge)

    def outline(self):
        return ribbon(self.spine, self.w0, self.w1, self.tip, bulge=self.bulge)

    def poly(self, n=6):
        """the smooth closed outline (Catmull-Rom with sharp tips) as one polygon"""
        P, sh = self.outline()
        return crv(P, closed=True, n=n, sharp=sh)

    def __repr__(self):
        return "Lock(%s, %d pts, w %.1f->%.1f, %s)" % (self.group, len(self.spine), self.w0, self.w1, self.tip)


class HairLayout:
    def silhouette(self):
        """polygons whose union is the whole hair silhouette (for masks)"""
        out = []
        if self.cap is not None:
            out.append(self.cap)
        if self.back is not None:
            out.append(self.back)
        if self.bun is not None:
            out.append(self.bun["outline"])
        out += [lk.poly() for lk in self.locks]
        return out

    def __repr__(self):
        return "HairLayout(%s, fringe=%s, %d locks, lift %.2f)" % (self.style, self.fringe, len(self.locks), self.lift)


def _shell_pt(L, theta, phi, lift):
    """a 3D point on the hair shell (the cranium ellipsoid grown by lift; more on top than at the temples, H2-3)"""
    c, r = L.cranium_c, L.cranium_r
    tl = C.HAIR_TEMPLE[0] + 0.5 * (C.HAIR_TEMPLE[1] - C.HAIR_TEMPLE[0])
    lf = tl + (lift - tl) * max(0.0, math.sin(phi)) ** 1.5 if lift > tl else lift
    d = np.array([math.cos(phi) * math.sin(theta), math.sin(phi), math.cos(phi) * math.cos(theta)], F32)
    p = c + d * (r + lf)
    p[1] = float(L.Y(np.array([p[1]], F32))[0])
    return p


def _phi_at(L, theta, y_canon):
    """phi on the bare cranium where (canon) height = y_canon, for a given theta"""
    ph = np.linspace(-0.9, 1.5, 200)
    ys = np.array([L.skull(theta, p)[1] for p in ph])
    return float(np.interp(y_canon, ys, ph))


def _pick_fringe(style, hs, r, sex, age, asked=None):
    """the fringe: the prompt's word wins (Person.fringe); else odds by style, hair style, sex and age. Not everyone
    gets a fringe (ink lane 14:58: fringe=full/spiky on almost everyone). Odds are my est. from the DEV refs' spread
    (critic10 refbench: ink/paint men and tied-back hair show the forehead; anime girls mostly have bangs, A6)."""
    if hs in ("bald", "buzz"):
        return "none"
    if asked in ("none", "full", "side", "spiky"):
        return asked
    if style == "anime":
        odds = {"short": ((("full", .35), ("spiky", .30), ("side", .20), ("none", .15)) if sex > .5 else
                          (("full", .55), ("side", .30), ("none", .15))),
                "ponytail": (("none", .45), ("side", .30), ("full", .25)), "bun": (("none", .50), ("side", .30), ("full", .20)),
                "curly": (("full", .45), ("none", .55))}.get(hs, (("full", .60), ("side", .28), ("none", .12)))
    else:
        odds = {"short": ((("none", .65), ("side", .25), ("spiky", .10)) if sex > .5 else
                          (("none", .40), ("side", .35), ("full", .25))),
                "ponytail": (("none", .70), ("side", .20), ("full", .10)), "bun": (("none", .75), ("side", .18), ("full", .07)),
                "curly": (("none", .75), ("full", .25)), "bob": (("full", .40), ("side", .30), ("none", .30))
                }.get(hs, (("none", .45), ("side", .30), ("full", .25)))
    if age > 60:            # older sitters: the forehead shows more often (fringe odds halved, my est.)
        odds = tuple((k, p * (0.5 if k != "none" else 1.0)) for k, p in odds)
    tot = sum(p for k, p in odds)
    u = r.random() * tot
    for k, p in odds:
        u -= p
        if u <= 0:
            return k
    return odds[-1][0]


def build(L, style=None, seed=None, fringe=None):
    """the hair layout for a figure.layout Layout (see the module docstring)"""
    P = L.person
    style = style or L.style
    seed = P.seed if seed is None else seed
    r = C.rng_for(seed, "hair", P.hair_style)
    hs = P.hair_style
    HL = HairLayout()
    HL.style, HL.lift, HL.light_side = hs, L.hair_lift, L.light_side
    HL.locks, HL.tips, HL.guides, HL.troughs, HL.crests = [], [], [], [], []
    HL.cap = HL.back = HL.bun = HL.tie = None
    cn = L.canon
    H = L.H
    yf = lambda f: 0.5 - f
    HL.fringe = fringe or _pick_fringe(style, hs, r, P.sex, P.age, getattr(P, "fringe", None))
    HL.wavy = bool(getattr(P, "wavy", False))
    lift = L.hair_lift
    proj = L.proj

    def sp(theta, phi, lf=None):
        return _shell_pt(L, theta, phi, lift if lf is None else lf)

    # ---- parting and crown (H2-4) -------------------------------------------------------------------------------
    if hs in ("ponytail", "bun") and r.random() < .5:
        part_th = 0.0
    else:
        part_th = math.radians(r.choice([-1, 1]) * r.uniform(12, 28)) if r.random() < .7 else 0.0
    HL.crown = proj(sp(math.pi * 0.9, math.radians(70)))[0]
    hair_f = cn["hairline_y"]
    if P.age > 55 and P.sex > .5:
        hair_f = min(hair_f + 0.04 * r.random(), 0.3)        # H2-26 mild recession
    # ---- the hairline across the forehead (temple R -> centre -> temple L) ---------------------------------------
    th = np.radians(np.linspace(-82, 82, 17))
    ys = []
    for t in th:
        a = abs(math.degrees(t)) / 82.0
        ys.append(yf(hair_f) * (1 - a ** 2) + yf(cn["brow_y"] - 0.02) * a ** 2 + 0.03 * math.sin(math.pi * a) * a)
    hl3 = np.array([L.skull(t, _phi_at(L, t, y)) for t, y in zip(th, ys)], F32)
    hl3 = hl3 * np.array([1.0, 1.0, 1.0]) + np.array([0, 0, 0.004])
    HL.hairline = proj(hl3)
    # the parting line: from the hairline at part_th back over the top
    phis = np.linspace(_phi_at(L, part_th, yf(hair_f)), math.radians(85), 8)
    HL.parting = dict(line=proj(np.array([sp(part_th, p, lift * 0.3) for p in phis])),
                      root=proj(sp(part_th, phis[0], lift * 0.3))[0],
                      side=0 if part_th == 0 else int(np.sign(math.sin(part_th + math.radians(L.yaw)) or 1)))
    if hs == "bald":
        HL.highlight = None
        HL.lift = 0.0
        # the bare skull's top arc (temple R -> crown -> temple L): styles that trace an outer hair line need one
        # even when there is no hair (ink crashed on a young bald man: no cap, no back, no locks)
        HL.cap_outer = _top_arc(L.cranium, L.pt["brow_mid_L"][1] * 0.5 + L.pt["brow_mid_R"][1] * 0.5)
        _bald_fringe(L, HL, r, sp)
        return HL

    # ---- the cap: hull of the shell over the hair region, closed by the hairline -------------------------------
    pts3 = []
    for t in np.radians(np.arange(-180, 180, 10)):
        front = abs(math.degrees(t)) < 84
        y_lo = (np.interp(abs(math.degrees(t)), np.degrees(np.abs(th[8:])), ys[8:]) if front
                else yf(cn["nose_y"]) if hs not in ("bald",) else yf(cn["brow_y"]))
        p_lo = _phi_at(L, t, y_lo)
        for ph in np.linspace(p_lo, math.pi / 2, 9):
            pts3.append(sp(t, ph))
    pts3 = np.array(pts3, F32)
    from .layout import _hull
    hullP = _hull(proj(pts3) * np.array([1, -1])) * np.array([1, -1])
    hullP = resample(hullP, max(2.0, H / 70), closed=True)
    # cut the hull between the two hairline ends and close it with the hairline
    eR, eL = HL.hairline[0], HL.hairline[-1]
    iR = int(np.argmin(np.hypot(*(hullP - eR).T)))
    iL = int(np.argmin(np.hypot(*(hullP - eL).T)))
    itop = int(np.argmin(hullP[:, 1]))
    n = len(hullP)

    def arc(i, j):
        return [hullP[(i + k) % n] for k in range(((j - i) % n) + 1)]
    a1 = arc(iL, iR)
    a2 = arc(iR, iL)
    top_arc = a1 if any(np.allclose(p, hullP[itop]) for p in a1) else a2[::-1]
    # orient top_arc from R end to L end
    if np.hypot(*(np.asarray(top_arc[0]) - eR)) > np.hypot(*(np.asarray(top_arc[0]) - eL)):
        top_arc = top_arc[::-1]
    # ---- the hair length (H units, head frame y) --------------------------------------------------------------
    length = {"short": yf(cn["eye_y"]), "buzz": yf(cn["brow_y"]), "bob": -0.5 - 0.10 * r.uniform(0.5, 1.5),
              "long": -0.5 - r.uniform(1.0, 1.6), "curly": (-0.5 - r.uniform(0.0, 0.8)) if P.sex < .5 else yf(0.75),
              "ponytail": yf(cn["eye_y"]), "bun": yf(cn["eye_y"])}[hs]
    HL.length = length
    # ---- the sides (kit2): the cap continues down the sides of the head as ONE mass with the top -------------------
    # bob / long / curly: a side mass from the temple to the jaw (bob: curled-in tips at the jaw; paint lane 14:37 +
    # 15:02 "bob ear-muffs"); a turned head: the back of the skull on the near side is hair down to the nape (paint
    # lane 15:01 "hair covers the side/back of the skull in 3/4"); a far side never crosses the far face contour.
    outR, inR, outL, inL = _side_extensions(L, HL, r, hs, hullP, top_arc)
    HL.cap_outer = np.array(outR + list(top_arc) + outL, F32)
    HL._cap_inner = (np.array(inL, F32).reshape(-1, 2), np.array(inR, F32).reshape(-1, 2))
    HL.cap = _assemble_cap(HL)

    # ---- the highlight band (A6 ~0.33 H from the crown; H2-7 follows the skull) --------------------------------
    hy = cn.get("highlight_y", 0.33)
    band3 = [sp(t, _phi_at(L, t, yf(hy)), lift * 0.95) for t in np.radians(np.linspace(-70, 70, 13))]
    HL.highlight = proj(np.array(band3))
    HL.crests.append((HL.highlight, 0.8, 0.05 * H))

    # ---- sections per hair style ---------------------------------------------------------------------------------
    _back_mass(L, HL, r, sp, hs, length)
    _side_locks(L, HL, r, sp, hs, length, style)
    _top_locks(L, HL, r, sp, hs, part_th)
    _bangs(L, HL, r, sp, hs, style, part_th)
    if hs == "ponytail":
        _ponytail(L, HL, r, sp)
    if hs == "bun":
        _bun(L, HL, r, sp)
    if hs == "curly":
        _curly_lobes(L, HL, r)
    # ---- value structure: troughs (dark) -------------------------------------------------------------------------
    sh = 1 if L.light_side < 0 else -1          # image side away from the light
    for a, b in zip(HL.locks, HL.locks[1:]):
        if a.group == b.group and a.group in ("bang", "side", "back", "top"):
            m = min(len(a.spine), len(b.spine))
            seam = (resample(a.spine, 1.0)[:m] + resample(b.spine, 1.0)[:m]) / 2 if m > 1 else None
            if seam is not None and len(seam) > 2:
                HL.troughs.append((seam, 0.35, 0.02 * H))
    # the turning / shadow side of the mass and the nape (H2-6: under layers, behind ears, at the nape)
    cx = L.pt["head_c"][0]
    side_pts = HL.cap_outer[(HL.cap_outer[:, 0] - cx) * sh > 0]
    if len(side_pts) > 2:
        HL.troughs.append((side_pts, 0.5, 0.08 * H))
    if HL.back is not None:
        HL.troughs.append((np.array([L.pt["neck_top_L"], L.pt["neck_top_R"]]), 0.6, 0.12 * H))
    if HL.fringe != "none":
        HL.troughs.append((HL.hairline, 0.45, 0.04 * H))
    # guides for flow (R1): every lock spine + radiating arcs over the cap
    HL.guides += [lk.spine for lk in HL.locks]
    for t in np.radians(np.linspace(-150, 150, 9)):
        HL.guides.append(proj(np.array([sp(part_th + t * 0.0 + (t if abs(t) < 3 else 0), p) for p in
                                        np.linspace(math.radians(80), _phi_at(L, t, yf(0.45)), 5)])))
    HL.tips = [lk.spine[-1] for lk in HL.locks if lk.tip != "flat"]
    HL.locks.sort(key=lambda k: k.z)
    return HL


def _top_arc(P, y_cut):
    """the part of a closed outline above image row y_cut, as one open curve (left to right in the image)"""
    P = np.asarray(P, F32)
    above = P[:, 1] < y_cut
    if above.all() or not above.any():
        return P[np.argsort(P[:, 0])]
    k = int(np.argmin(above))                  # first point below the cut: start the walk there
    Q = np.roll(P, -k, axis=0)
    a = Q[Q[:, 1] < y_cut]
    return a if a[0, 0] < a[-1, 0] else a[::-1]


def _row_x(P, y, sgn):
    """the extreme x (toward image side sgn) where the closed polygon P crosses image row y, or None"""
    P = np.asarray(P, np.float64)
    A, B = P, np.roll(P, -1, axis=0)
    m = (A[:, 1] - y) * (B[:, 1] - y) <= 0
    m &= np.abs(B[:, 1] - A[:, 1]) > 1e-9
    if not m.any():
        return None
    t = (y - A[m, 1]) / (B[m, 1] - A[m, 1])
    xs = A[m, 0] + t * (B[m, 0] - A[m, 0])
    return float(xs.max() if sgn > 0 else xs.min())


def _img_sign(L, s):
    """image side (+1 right, -1 left) of the subject side s"""
    o = "R" if s == "L" else "L"
    d = float(L.eyes[s]["c"][0] - L.eyes[o]["c"][0])
    return 1.0 if d > 0 else -1.0


def _eye_guard_x(L, s, sgn, margin):
    """the x a hair edge on image side sgn must stay beyond so it never covers that side's eye (or brow end)"""
    xs = [float(np.max(np.asarray(L.eyes[s]["outline"])[:, 0] * sgn)), float(np.max(np.asarray(L.brows[s])[:, 0] * sgn))]
    return (max(xs) + margin) * sgn


def _side_extensions(L, HL, r, hs, hullP, top_arc):
    """outer and inner edges that continue the cap down the sides. Returns outR (bottom -> top, ending before the
    top arc), inR (R hairline end -> down), outL (top -> bottom), inL (bottom -> up to the L hairline end). Empty
    lists = the cap ends at that temple as before."""
    H = L.H
    pt = L.pt
    turned = abs(L.yaw) > 12
    chin_y = float(pt["chin"][1])
    crown_y = float(pt["crown"][1])
    res = {}
    HL._side_edges = {}
    for s in ("R", "L"):
        sgn = _img_sign(L, s)
        near = turned and s == L.near
        far = turned and s == L.far
        end = np.asarray(top_arc[0] if s == "R" else top_arc[-1], np.float64)       # hull vertex at the temple
        hl_end = np.asarray(HL.hairline[0] if s == "R" else HL.hairline[-1], np.float64)
        mass = hs in ("bob", "long") or (hs == "curly" and L.person.sex < .5)
        if mass:
            if hs == "bob":
                y_end = chin_y - (0.10 - 0.08 * r.random()) * H                # the jaw, a little above the chin
            else:
                y_end = float(pt["mouth_c"][1]) + 0.04 * H                     # long: the jaw row; locks go on
        elif near and hs not in ("buzz",):
            y_end = float(pt["ear_bot_" + s][1]) + 0.06 * H                    # the nape behind the ear
        else:
            res[s] = ([], [])
            continue
        y0 = max(float(end[1]), float(hl_end[1]) - 0.02 * H)
        ys = np.linspace(y0, y_end, 9)[1:]
        # outer edge: the shell's silhouette on this side, then straight down (long: a little flare)
        last = None
        outer = []
        flare = {"long": 0.05, "curly": 0.10, "bob": 0.02}.get(hs, 0.0) * H
        for k, y in enumerate(ys):
            x = _row_x(hullP, y, sgn)
            if x is None:
                x = last if last is not None else float(end[0])
                x = x + sgn * flare / len(ys)
            last = x
            outer.append((x, y))
        # inner edge
        ear = L.ears[s]
        eo = np.asarray(ear["outline"], np.float64)
        if near:
            # in front of the ear (sideburn) for a mass that covers the ear; round the back of the ear for short hair
            front_x = float(np.min(eo[:, 0] * -sgn) * -sgn)        # the ear edge toward the face
            back_x = float(np.max(eo[:, 0] * sgn) * sgn)
            et, eb = float(np.min(eo[:, 1])), float(np.max(eo[:, 1]))
            if mass:
                inner = [(front_x - sgn * 0.01 * H, max(y0, et)), (front_x - sgn * 0.015 * H, eb)]
                inner += [(front_x - sgn * 0.02 * H, y) for y in ys if y > eb + 0.02 * H]
            else:
                inner = [(front_x - sgn * 0.005 * H, et + 0.02 * H), ((front_x + back_x) / 2, et - 0.02 * H),
                         (back_x + sgn * 0.006 * H, et + 0.25 * (eb - et)), (back_x + sgn * 0.01 * H, eb),
                         (back_x + sgn * 0.06 * H, y_end)]
            # never inside the face features: a mass on the near side keeps off the near eye
            gx = _eye_guard_x(L, s, sgn, 0.05 * H)
            inner = [((max(x * sgn, gx * sgn)) * sgn, y) for x, y in inner]
        else:
            inner = []
            gx = _eye_guard_x(L, s, sgn, 0.05 * H)
            for y in ys:
                fx = _row_x(L.face, y, sgn)
                if fx is None:
                    fx = inner[-1][0] if inner else float(hl_end[0])
                inset = (0.005 if far else -0.035) * H           # far: just outside the contour; front: over the edge
                x = fx + sgn * inset
                if y < float(pt["nose_base"][1]) + 0.04 * H:      # eye rows: never over the eye or the brow end
                    x = max(x * sgn, gx * sgn) * sgn
                if far:
                    x = max(x * sgn, (fx + sgn * 0.005 * H) * sgn) * sgn
                inner.append((x, y))
        # keep the outer edge outside the inner one
        inner_y = np.array([q[1] for q in inner]) if inner else None
        outer = [((max(xo * sgn, (np.interp(yo, inner_y, [q[0] for q in inner]) + sgn * 0.04 * H) * sgn) * sgn
                   if inner else xo), yo) for xo, yo in outer]
        # bottom tips (H2-5: never a flat cut). bob: the ends curl in under the jaw
        xo, yb = outer[-1]
        xi = inner[-1][0] if inner else xo - sgn * 0.08 * H
        if hs == "bob":
            outer.append((xo - sgn * 0.25 * abs(xo - xi), yb + 0.05 * H))
            outer.append((xo - sgn * 0.60 * abs(xo - xi), yb + 0.045 * H))
            inner.append((xi + sgn * 0.12 * abs(xo - xi), yb + 0.015 * H))
        elif mass:
            outer.append(((xo + xi) / 2 + sgn * 0.1 * abs(xo - xi), yb + 0.06 * H))
        else:
            outer.append(((xo + xi) / 2, yb + 0.03 * H))
        HL._side_edges[s] = (list(outer[:len(ys)]), list(inner[:len(ys)]) if mass else [], near, far, mass)
        res[s] = (outer, inner)
    outR, inR = res["R"]
    outL, inL = res["L"]
    # orientation: outR bottom -> top, outL top -> bottom, inL bottom -> top, inR top -> bottom
    return outR[::-1], inR, outL, inL[::-1]


def _assemble_cap(HL):
    """cap = outer edge (R bottom -> over the top -> L bottom) + L inner edge up + hairline L -> R + R inner edge
    down (closed)"""
    inL, inR = HL._cap_inner
    parts = [np.asarray(HL.cap_outer, F32)]
    if len(inL):
        parts.append(inL)
    parts.append(np.asarray(HL.hairline[::-1][1:-1], F32))
    if len(inR):
        parts.append(inR)
    return np.vstack(parts)


def _bald_fringe(L, HL, r, sp):
    """Norwood 6-7 (H2-26): only a band at the back and sides, above the ears"""
    if L.person.age < 40:
        return
    yf = lambda f: 0.5 - f
    cn = L.canon
    band = []
    for t in np.radians(np.linspace(70, 290, 23)):
        band.append(sp(t, _phi_at(L, t, yf(cn["brow_y"] - 0.02)), 0.02))
    up = [sp(t, _phi_at(L, t, yf(cn["brow_y"] - 0.12)), 0.02) for t in np.radians(np.linspace(290, 70, 23))]
    poly = L.proj(np.array(band + up))
    HL.back = poly


def _back_mass(L, HL, r, sp, hs, length):
    """hair behind the head (draw before the face): follows the head at a small distance, then widens behind the
    shoulders (H2-10); its bottom is a row of tips, never a flat cut (H2-5)"""
    H = L.H
    yf = lambda f: 0.5 - f
    cn = L.canon
    proj = L.proj
    if hs in ("ponytail", "bun", "buzz") or (hs == "curly" and length > -0.5):
        HL.back = None            # tied-back / cropped hair: nothing hangs behind the neck
        return
    # sides of the head at the ears, outward a little
    top = [sp(t, math.radians(20)) for t in np.radians(np.linspace(100, 260, 9))]
    topP = proj(np.array(top))
    hc = L.pt["head_c"]
    hw = L.cranium_r[0] * H + L.hair_lift * H
    bottom_y = L.pt["crown"][1] + (0.5 - length) * H
    if hs == "short":
        bottom_y = L.pt["crown"][1] + (0.5 - yf(cn["nose_y"] + 0.05)) * H
    widen = {"short": 0.0, "bob": 0.12, "long": 0.35, "curly": 0.28}.get(hs, 0.1)
    n_tip = {"short": 3, "bob": 5, "long": 7, "curly": 7}.get(hs, 5)
    face_dir = math.sin(math.radians(L.yaw))
    cx = hc[0] - face_dir * 0.18 * H                # the back of the head sits behind the face
    xl = cx - hw * (1 + widen)
    xr = cx + hw * (1 + widen)
    # left / right outer edges from the ear level down, then a ragged bottom of tips
    yl = hc[1]
    tips = []
    for i in range(n_tip + 1):
        u = i / n_tip
        x = xl + (xr - xl) * u
        dy = (0.05 + 0.06 * r.random()) * H * (1 if i % 2 == 0 else -0.6)
        bow = -0.10 * H * math.sin(math.pi * u) if hs in ("bob",) else 0.04 * H * math.sin(math.pi * u)
        tips.append((x, bottom_y + bow + dy))
    edgeL = [(cx - hw * 1.02, yl - 0.05 * H), (cx - hw * (1 + widen * 0.5), (yl + bottom_y) / 2)]
    edgeR = [(cx + hw * (1 + widen * 0.5), (yl + bottom_y) / 2), (cx + hw * 1.02, yl - 0.05 * H)]
    pts = [tuple(p) for p in topP] if topP[0][0] > topP[-1][0] else [tuple(p) for p in topP[::-1]]
    poly = np.array(pts + edgeL + tips + edgeR, F32)
    # order: top goes R->L (x decreasing), then down the left edge, tips L->R, up the right
    if poly[0][0] < poly[len(pts) - 1][0]:
        pts = pts[::-1]
        poly = np.array(pts + edgeL + tips + edgeR, F32)
    HL.back = crv(poly, closed=True, n=6, sharp=list(range(len(pts) + 2, len(pts) + 2 + len(tips), 2)))
    # back locks: a few clumps in the back mass (for seams and dark pockets)
    nb = {"short": 0, "bob": 4, "long": 5, "curly": 0}.get(hs, 3)
    for i in range(nb):
        u = (i + 0.5) / nb
        x0 = cx + (u - 0.5) * 1.4 * hw
        x1 = xl + (xr - xl) * u + r.normal(0, 0.03 * H)
        spine = [(x0, hc[1] - 0.25 * H), ((x0 + x1) / 2, (hc[1] + bottom_y) / 2), (x1, bottom_y + r.normal(0, .03) * H)]
        HL.locks.append(Lock(spine, 0.30 * H, 0.0, "point", "back", int(np.sign(u - .5)), z=-2 + 0.01 * i))


def _lock_w(lk, t):
    """the ribbon width of lock lk at length fraction t (kit.ribbon's law)"""
    return lk.w0 + (lk.w1 - lk.w0) * t ** 1.2 + lk.bulge * math.sin(math.pi * t) * lk.w0


def _keep_off_face(L, lk, s, far):
    """push a lock's spine outward (image side of subject side s) so its inner edge never covers that side's eye /
    brow, and on the far side of a turned head never crosses the far face contour (ink lane 14:58: the far lock
    covered the far eye; style lanes that ignore lock.z still get a clean face)"""
    H = L.H
    sgn = _img_sign(L, s)
    gx = _eye_guard_x(L, s, sgn, 0.04 * H)
    ylim = float(L.pt["nose_base"][1]) + 0.04 * H
    chin_y = float(L.pt["chin"][1])
    sp = np.asarray(lk.spine, np.float64).copy()
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(sp, axis=0).T))]
    t = d / max(d[-1], 1e-6)
    last_fx = None
    for i in range(len(sp)):
        x, y = sp[i]
        half = _lock_w(lk, t[i]) / 2
        req = None
        if y < ylim:
            req = gx
        if far:
            fx = _row_x(L.face, y, sgn) if y < chin_y else None
            fx = fx if fx is not None else last_fx          # below the chin: keep hanging beyond the contour
            last_fx = fx
            if fx is not None:
                req = fx + sgn * 0.005 * H if req is None else max(req * sgn, (fx + sgn * 0.005 * H) * sgn) * sgn
        if req is not None:
            x = max(x * sgn, (req + sgn * half) * sgn) * sgn
        sp[i, 0] = x
    if far:
        # a far lock hangs: once pushed out it does not hook back in under the eye (no '[' brackets)
        sp[:, 0] = np.maximum.accumulate(sp[:, 0] * sgn) * sgn
    lk.spine = sp.astype(F32)
    return lk


def _wave(spine, amp, wl, ph):
    """offset a polyline sideways by a sine along its length (a lock's S curve / wave)"""
    P = np.asarray(spine, np.float64)
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    T = np.gradient(P, axis=0)
    T /= np.maximum(np.hypot(T[:, 0], T[:, 1]), 1e-6)[:, None]
    N = np.stack([-T[:, 1], T[:, 0]], 1)
    k = np.sin(np.pi * np.clip(d / max(d[-1], 1e-6), 0, 1))          # no shift at the root, most mid-length
    off = amp * np.sin(2 * np.pi * d / max(wl, 1e-6) + ph) * (0.35 + 0.65 * k)
    return (P + N * off[:, None]).astype(F32)


def _side_locks(L, HL, r, sp, hs, length, style):
    """locks beside the face (H2-10). bob / long / curly: 2-3 tapered, curving clumps per side laid ON the side
    mass of the cap (_side_extensions) and, for long hair, falling on past the jaw with staggered tips (H2-5) and an
    S curve or a wave (Person.wavy); never parallel rails (ink lane 15:07 comb). Short / tied hair: a small temple
    lock. Every lock keeps off the eyes; the far side of a turned head stays beyond the far contour."""
    H = L.H
    yf = lambda f: 0.5 - f
    cn = L.canon
    proj = L.proj
    if hs in ("buzz",):
        return
    wavy = bool(getattr(L.person, "wavy", False)) or hs == "curly"
    crown_y = float(L.pt["crown"][1])
    for s, sx in (("L", 1.0), ("R", -1.0)):
        far = (s == L.far) and abs(L.yaw) > 8
        sgn = _img_sign(L, s)
        edges = getattr(HL, "_side_edges", {}).get(s)
        if hs in ("short", "ponytail", "bun") or not (edges and edges[4]):
            if hs != "short" and r.random() < .5:
                continue
            if hs == "short" and L.person.sex > .5 and r.random() < .5:
                continue                                    # many short men's cuts: no temple lock at all
            if far:
                continue                                    # the far temple is hidden behind the turned face
            root = sp(sx * math.radians(78), _phi_at(L, sx * math.radians(78), yf(cn["brow_y"] - 0.06)))
            tip_y = yf(cn["eye_y"] + 0.05) if hs == "short" else yf(cn["nose_y"] + 0.05)
            tip = root + np.array([sx * 0.01, 0, 0.0])
            tip[1] = tip_y
            mid = (root + tip) / 2 + np.array([sx * 0.03, 0, 0.02])
            lk = Lock(proj(np.array([root, mid, tip])), 0.08 * H, 0.0, "point", "side", int(sgn),
                      z=(-1.5 if far else 1.0))
            HL.locks.append(_keep_off_face(L, lk, s, far))
            continue
        outer, inner, near, far_, mass = edges
        if not inner:
            continue
        ys = np.array([q[1] for q in outer])
        xo = np.array([q[0] for q in outer])
        xi = np.interp(ys, np.array([q[1] for q in inner]), np.array([q[0] for q in inner]))
        n = {"long": 3, "bob": 2, "curly": 2}.get(hs, 2)
        if far:
            n = 2
        y_tip0 = crown_y + (0.5 - length) * H
        for k in range(n):
            f = (k + 0.5) / n * 0.8 + 0.1 + r.uniform(-0.06, 0.06)     # across the mass, inner -> outer
            xs = xi + (xo - xi) * f
            pts = [(float(x), float(y)) for x, y in zip(xs, ys)][1:]
            wmass = float(np.median(np.abs(xo - xi)))
            w0 = float(np.clip(wmass / n * r.uniform(0.95, 1.35), 0.05 * H, 0.17 * H))
            if hs == "long":
                # fall on past the jaw: flare a little outward, staggered tips (H2-5)
                yb = pts[-1][1]
                y_tip = y_tip0 - r.uniform(0.0, 0.25) * H * (1 if k % 2 else 0.5)
                x_b = pts[-1][0]
                drift = sgn * r.uniform(-0.02, 0.08) * H
                for u in np.linspace(0.25, 1.0, 4):
                    pts.append((x_b + drift * u, yb + (y_tip - yb) * u))
            elif hs == "bob":
                xb, yb = pts[-1]
                pts.append((xb - sgn * 0.05 * H, yb + 0.04 * H))       # the end curls in under the jaw
            spine = np.array(pts, F32)
            amp = (0.035 if wavy else 0.012) * H * r.uniform(0.7, 1.3)
            wl = (0.32 if wavy else 0.9) * H * r.uniform(0.8, 1.25)
            spine = _wave(spine, amp, wl, r.uniform(0, 2 * np.pi))
            lk = Lock(spine, w0, 0.012 * H * r.uniform(0.6, 1.4), "point", "side", int(sgn),
                      z=(-1.5 if far else 1.0) + 0.01 * k, bulge=r.uniform(0.10, 0.30))
            HL.locks.append(_keep_off_face(L, lk, s, far))


def _top_locks(L, HL, r, sp, hs, part_th):
    """clumps on the cap radiating from the parting (H2-4); they make the seams and the top silhouette breaks"""
    H = L.H
    yf = lambda f: 0.5 - f
    cn = L.canon
    if hs in ("buzz",):
        n = 0
    else:
        n = {"short": 5, "curly": 0, "long": 4, "bob": 4, "ponytail": 4, "bun": 4}[hs]
    for i in range(n):
        side = -1 if i < n / 2 else 1
        u = (i + 0.5) / n
        t_end = math.radians(-80 + 160 * u)
        ph0 = math.radians(80)
        root = sp(part_th, ph0)
        tip = sp(t_end, _phi_at(L, t_end, yf(cn["hairline_y"] + 0.12 + 0.1 * abs(u - .5))))
        if hs in ("ponytail", "bun"):         # gathering lines run from the hairline to the tie (H2-15)
            root, tip = tip, sp(math.pi * 0.95, math.radians(35 if hs == "ponytail" else 60))
        mid = sp((part_th + t_end) / 2, math.radians(60))
        HL.locks.append(Lock(L.proj(np.array([root, mid, tip])), 0.22 * H, 0.02 * H, "point", "top", side,
                             z=0.5 + 0.01 * i, bulge=0.15))


def _bangs(L, HL, r, sp, hs, style, part_th):
    """bang ribbons from the parting to the forehead (A6: 4-6 ribbons ending at eye level in anime, rounded or
    pointed tips with V gaps; P-R4: 4-6 clumps with uneven tips; H2-12 parting recipe)"""
    fr = HL.fringe
    if fr == "none":
        return
    H = L.H
    yf = lambda f: 0.5 - f
    cn = L.canon
    if style == "anime":
        end_f = cn.get("bang_end_y", 0.58)
    else:
        end_f = cn["brow_y"] + (0.02 if fr == "full" else -0.03)
    n = int(r.integers(4, 7))
    if fr == "spiky":
        n = int(r.integers(5, 8))
    span = 0.85 if fr == "full" else 0.65
    for i in range(n):
        u = (i + 0.5) / n
        if fr == "side":                       # swept from the parting to one side
            t_tip = math.radians(-70 * span + 140 * span * u) + (math.radians(10) * np.sign(part_th or 1))
        else:
            t_tip = math.radians(-75 * span + 150 * span * u)
        ef = end_f - (0.05 + 0.06 * r.random()) * (1 if (i % 2) else 0) - (0.06 * abs(u - .5) if fr == "side" else 0)
        if fr == "spiky":
            ef = cn["hairline_y"] + 0.06 + 0.06 * r.random()
        tip = L.skull(t_tip, _phi_at(L, t_tip, yf(ef))) + np.array([0, 0, 0.012])
        root_t = part_th + (t_tip - part_th) * 0.25
        root = sp(root_t, math.radians(68))
        mid = sp((root_t + t_tip) / 2, _phi_at(L, (root_t + t_tip) / 2, yf(cn["hairline_y"] - 0.02)), L.hair_lift * 0.8)
        spine = L.proj(np.array([root, mid, tip]))
        w = (1.9 * L.cranium_r[0] * span / n) * H * 1.25
        HL.locks.append(Lock(spine, w, 0.0 if style != "anime" or i % 2 else 0.12 * w,
                             "point" if (style != "anime" or r.random() < .6) else "round", "bang",
                             int(np.sign(u - .5)), z=2.0 + 0.01 * i))


def _ponytail(L, HL, r, sp):
    """tie behind the head slightly to one side; a question-mark tail with a split tip (H2-15)"""
    H = L.H
    side = r.choice([-1, 1])
    face_dir = math.sin(math.radians(L.yaw))
    back = -1 if face_dir > 0.05 else (1 if face_dir < -0.05 else side)
    # kit2: the tie sits on the side of the back of the head that shows (a turned head: the near side), and the tail
    # swings out past the head and neck silhouette so it reads in any view (ink lane 14:58: "man with a ponytail"
    # drew no tail)
    cands = [L.proj(sp(math.pi + sd * math.radians(28), math.radians(15))[None])[0] for sd in (-1, 1)]
    HL.tie = max(cands, key=lambda q: (q[0] - L.pt["head_c"][0]) * back)
    t0 = HL.tie
    out = (0.34 if abs(L.yaw) < 15 else 0.28) * H
    spine = [t0, t0 + np.array([back * out * 0.8, 0.22 * H]), t0 + np.array([back * out, 0.62 * H]),
             t0 + np.array([back * out * 0.65, 0.95 * H])]
    zt = -2.5 if abs(L.yaw) < 50 else 1.0
    HL.locks.append(Lock(spine, 0.24 * H, 0.0, "point", "tail", back, z=zt, bulge=0.25))
    sp2 = [p + np.array([back * 0.04 * H, 0]) for p in spine]
    sp2[-1] = sp2[-1] + np.array([back * 0.06 * H, -0.08 * H])
    HL.locks.append(Lock(sp2, 0.12 * H, 0.0, "point", "tail", back, z=zt + 0.01))


def _bun(L, HL, r, sp):
    """a bun partly hidden behind the head (H2-16)"""
    H = L.H
    c3 = sp(math.pi * 0.92, math.radians(52), L.hair_lift + 0.14)
    c = L.proj(c3[None])[0]
    rx, ry = 0.24 * H * (0.9 + 0.2 * r.random()), 0.20 * H * (0.9 + 0.2 * r.random())
    t = np.linspace(0, 2 * np.pi, 40, endpoint=False)
    wob = 1 + 0.04 * np.sin(3 * t + r.uniform(0, 6))
    out = np.stack([c[0] + rx * np.cos(t) * wob, c[1] + ry * np.sin(t) * wob], 1)
    HL.bun = dict(c=c, rx=rx, ry=ry, outline=out, z=-1.0 if abs(L.yaw) < 50 else 0.5)
    for k in range(3):     # inner curves like a ball of yarn
        a0 = r.uniform(0, 2 * np.pi)
        arc = np.stack([c[0] + rx * 0.7 * np.cos(a0 + np.linspace(0, 2.2, 6)), c[1] + ry * 0.7 * np.sin(a0 + np.linspace(0, 2.2, 6))], 1)
        HL.guides.append(arc)


def _curly_lobes(L, HL, r):
    """curly hair: the cap and back silhouettes become an irregular cloud of lobes (H2-23: never a circle)"""
    H = L.H

    def lobify(P, amp, n_lobes):
        P = resample(P, 2.0, closed=True)
        m = len(P)
        k = np.arange(m) / m * n_lobes
        ph = r.uniform(0, 1, n_lobes + 1)
        a = np.abs(np.sin(np.pi * (k + ph[(k.astype(int)) % len(ph)] * 0.3)))
        amp_i = amp * (0.6 + 0.8 * r.random(n_lobes + 1))[(k.astype(int)) % (n_lobes + 1)]
        return offset(P, a ** 0.6 * amp_i, closed=True)
    if HL.cap is not None:
        # lobes on the outer arc only (the hairline stays)
        arc = resample(HL.cap_outer, 2.0)
        m = len(arc)
        nl = 9
        k = np.linspace(0, nl, m)
        amp = (0.035 + 0.03 * r.random(nl + 1))[np.minimum(k.astype(int), nl)] * H
        bump = np.abs(np.sin(np.pi * k)) ** 0.7 * amp
        nrm = offset(arc, 1.0, closed=False) - arc
        c = arc.mean(0)
        sgn = np.sign(((arc - c) * nrm).sum(1).mean()) or 1
        arc2 = arc + nrm * bump[:, None] * sgn
        HL.cap_outer = arc2
        HL.cap = _assemble_cap(HL)
    if HL.back is not None:
        HL.back = lobify(HL.back, 0.05 * H, 11)
